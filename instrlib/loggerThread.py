import subprocess
from schema import Schema
from instrMapping import InstrMapping
from event import *
from enforcerRW import *
import types
import queue
from enforcerRunnerThreading import monitoring, timing, send
from eventToFunc import supr_event_map, cause_event_map
import threading
import sys

#mapping used to generate events
'''mapping should be able to differantiate between read/write accesses for properties and attributes(include it to the tuple)
also for class deletion and creation
'''
def generateMapping(num):
    if num==1:
        mapping = InstrMapping(
            {
                ('Foo', 'func'): Args('Func'),
                ('Foo', 'name'): getAttrTarget('Name', 'x', ),
                ('Foo', 'triv'): multipleEvents('setEvents', lambda *lists, **dic: lists[0].x, lambda *lists, **dic:lists[1]),
                #('Foo', 'name'): Simple('Name', lambda x, y: x),
                #('Foo.SubclassFoo', 'func2'): Generic('Func 2', lambda *lists: lists[0].y, lambda *lists:lists[1]),
                ('Foo.SubclassFoo', 'func2'): PosArg('Func 2', 1,3),
                #('Foo.SubclassFoo', 'func2'): SearchArg('Func 2', 5, k=3),
                #('Foo.SubclassFoo', 'func2'): SearchKwarg('Func 2', 'k'),
                #('Foo.SubclassFoo', 'func2'): Args('Func 2', lambda *lists: lists[0].y, lambda *lists:lists[1]),
                #('Foo', 'name'): Args('Name', 'arg2',),
                ('Foo', 'x'): Simple(5),
                # ('Foo.SubclassFoo', 'func2'): Args('Func 2','arg', k=5),
            }
        )
        return mapping 
    elif num == 3:
         mapping = InstrMapping(
            {
                # for collect you can collect multiple events
                # if wanting to change formular: use unicode and change formula 
                # '''
                # for alle use impliziert information
                # mehrere collects verwenden-> im nachsten zeitpunkt mussten mnehrere informs dann entstehen
                # '''
                #this creates multiple events 
                ('Foo.SubclassFoo', 'func2'): multipleEvents('collect', lambda *lists: [(lists[1],sublist,sublist) for sublist in lists[2:]]),
                ('Foo', 'func'): Args('use', '14a-211', '14a-211'),
                ('Foo', 'triv'): Simple('tick', lambda *lists, **dic: lists[0].x, lambda *lists, **dic:lists[1]),
                ('Foo', 'name', 'read'): Generic('delete', lambda *lists: ('ACCOUNT', '14a-211', '14a-211')),
                ('Foo', 'name', 'write'): Generic('delete', lambda *lists: ('ACCOUNT', '14a-155', '14a-155')),

                ('Foo', 'x', 'read'): Generic('delete', lambda *lists: ('ACCOUNT', '14a-200', '14a-200')),
                ('Foo', 'x', 'write'): Generic('delete', lambda *lists: ('ACCOUNT', '14a-201', '14a-201')),
                ('Foo', '__del__'):Generic('delete', lambda *lists: ('ACCOUNT', '14a-255', '14a-255')), #notice that __del__ has to be explicitly created as otherwise its not in the dir of the instance
                ('Foo', '__init__'):  Generic('delete', lambda *lists: ('ACCOUNT', '14a-212', '14a-212')),
            }
        )
    return mapping 
mapping = generateMapping(3)
map_attrs = InstrMapping({
    
})
#schema for defining which types should be checked for 
def generateSchema(schema, num):
    if (num==1): 
        schema.add(('Func'), [[int, int]])
        schema.add(('Name'), [[types.MethodType, int]])
        schema.add(('setEvents'), [[int, int, int], [int]])
        schema.add(('x'), [[]])
        schema.add(('Func 2'), [[int, int ]])
        #schema.add(('Func 2'), [int])
        schema.add(('y'), [[]])
        schema.add(('Subclass'), [[types.LambdaType, int]])
    else:
        schema.add('collect', [[str, str, str], [str, str, str]])
        schema.add('use', [[str, str, str]])
        schema.add('tick' , [[]])
        schema.add('delete', [[str, str, str]])
        schema.add('x', [[]])
schema = Schema()
generateSchema(schema, 3)

obs = {
    ('Foo.SubclassFoo', 'func2'): multipleEvents('collect', lambda *lists: [(lists[1],sublist,sublist) for sublist in lists[2:]]),
    ('Foo', 'func'): Args('use', '14a-211', '14a-211'),
    ('Foo', 'triv'): Simple('tick', lambda *lists, **dic: lists[0].x, lambda *lists, **dic:lists[1]),
    ('Foo', 'name'): Generic('delete', lambda *lists: ('ACCOUNT', '14a-211', '14a-211')),
}

class Logger:
    def __init__(self, mapping, schema):#, proc, queue):
        #check that each event in mapping corresponds to event in schema 
        #number of args is correct
        self.mapping = mapping 
        self.schema = schema
        self.obs = obs
        for name, event in self.mapping.mapping.items():            
            if event.name not in schema.mapping:
                print(f"Event {event} is not defined in the schema.")
            # schema_types = schema.get_types(event.name)
            # num_expected_args = len(schema_types)
            # num_actual_args = event.get_num_args() + event.get_num_kwargs()
            # if num_expected_args != num_actual_args:
            #    print(f"Event {name} has a different number of args than in the schema.")       
        self.proc = None
        self.enf = WhyEnfRW('whyenf')
        self.supr_events = []
        self.cause_events = []
        self.supr_enc = {}
        self.cause_enc = {}
        self.write_prio = queue.PriorityQueue()
        self.read_queue = queue.Queue()
        self.time_limit = 12
        self.current_time = 0
        self.current_time_lock = threading.Lock()  # Lock for accessing current_time
        self.finished = threading.Event()
        self.monitor = None
        self.timerflag = threading.Event()

    def initialize(self, cmd, run_foo_methods):
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.timer = threading.Thread(target=timing, args=(self, self.write_prio, self.time_limit, self.timerflag))
        self.monitor = threading.Thread(target=monitoring, args=(self.proc, self.finished, self.read_queue, self.timerflag))
        self.sender = threading.Thread(target=send, args=(self.proc, self.write_prio, self.read_queue, self.time_limit, self.timerflag))
        self.foo_thread = threading.Thread(target=run_foo_methods)
        # self.foo_thread2 = threading.Thread(target=run_foo_methods)

        self.timer.start()
        self.sender.start()
        self.monitor.start()
        self.foo_thread.start()
        # self.foo_thread2.start()

        # print("Subprocess created:", self.proc)
        self.timer.join()
        self.sender.join()

        self.monitor.join()
        self.foo_thread.join()
        # self.foo_thread2.join()
                
    def log(self, events, qualname, event, flag_q):
        if not self.checkType(events):
           return 
        allEvents = ' '.join(map(str, events))        
        cause_flag = False
        supr_flag = False
        singleQueue = queue.Queue()
        with self.current_time_lock:
            stm = self.enf.write((allEvents), self.current_time, flag_q)
            # print('stm: ', event)
            tsp = self.current_time
            item = TimedEvent(tsp+0.1,(tsp, singleQueue, stm))
            # print('put into whyenf: ', stm)
        self.write_prio.put(item)
        # while not singleQueue.empty():
        #     cause_flag, supr_flag = await self.get_command(qualname, cause_flag, supr_flag, singleQueue) 
        while True:
            if not singleQueue.empty():
                while not singleQueue.empty():
                    cause_flag, supr_flag = self.get_command(qualname, cause_flag, supr_flag, singleQueue)    
                break
            elif self.finished.is_set():
                break
            else: 
                maxinterval = 1
                time.sleep(0.1)
        event.set()
        return cause_flag, supr_flag, self.cause_events, self.supr_events
                    
                
    def logattr(x, self, events, attr, target, event, flag_q):
        stm = ''
        tsp = self.current_time
        cause_flag = False
        supr_flag = False
        if not self.checkType(events):
           return cause_flag, supr_flag, self.cause_events, self.supr_events
        if attr in self.schema:
            allEvents = ' '.join(map(str, events))        
            cause_flag = False
            supr_flag = False
            singleQueue = queue.Queue()
            with self.current_time_lock:
                stm = self.enf.write((allEvents), self.current_time, flag_q = flag_q)
                print('stm: ', stm)
                tsp = self.current_time
                item = TimedEvent(tsp+0.1,(tsp, singleQueue, stm))
                # print('put attr into whyenf: ', stm)
            self.write_prio.put(item)
            
            while True:
                qualname = attr
                if not singleQueue.empty():
                    while not singleQueue.empty():
                        cause_flag, supr_flag = self.get_command(qualname, cause_flag, supr_flag, singleQueue)    
                    break
                elif self.finished.is_set():
                    break
                else: 
                    maxinterval = 1
                    time.sleep(0.1)   
            event.set()
  
        else:
            print(f'attribute is not defined in schema, no logging')
        return cause_flag, supr_flag, self.cause_events, self.supr_events
    
    def get_command(self,qualname, cause_flag, supr_flag, singleQueue):
        while True:
            stms = singleQueue.get()
            # print('got from queue:\n ', stm)
            while not stms.empty():
                stm = stms.get()
                lines = stm.splitlines()
                idx = 0
                while idx < len(lines):
                    line = lines[idx]
                    if 'Cause'  in line:
                        cause_flag = True
                        # print(line)
                        idx, _ = self.parse_event(lines, idx , qualname)
                    if 'Suppress' in line:
                        supr_flag=True
                        # print(line)
                        idx, _ = self.parse_event(lines, idx, qualname)
                    else:
                        # print(line)
                        idx+=1
            if singleQueue.empty():
                break
        return cause_flag, supr_flag
    
    def parse_event(self, lines, idx, qualname):
            idx+=1
            causes = []
            while idx < len(lines):
                line = lines[idx]
                if 'OK' in line:
                    break
                causes.append(line)
                idx += 1
            print('case: \n', causes)
            names = []    
            for arg in causes:
                start_index = arg.find('(')
                end_index = arg.find(')')
            name = arg[:start_index].strip()
            args = arg[start_index:end_index+1]
            
            names.append((name,args))
            for name, arg in names:
                # print('name: ' , name, 'qualnanem', qualname)
                # if (qualname, name) in supr_event_map:
                #     print('supress specific function', supr_event_map.get(name)(orig_func))
                #     continue
                if name in cause_event_map:
                    if name not in self.supr_enc:
                        self.supr_enc[name] = (arg)
                    else:
                        self.supr_enc[name] = self.supr_enc[name], (arg)
                    self.cause_events.append(name)
                    # print('causables: \n' , name)
                if name in supr_event_map:
                    if name not in self.cause_enc:
                        self.cause_enc[name] = (arg)
                    else:
                        self.cause_enc[name] = self.cause_enc[name], (arg)
                    self.supr_events.append(name)
                    # print('suppressables:\n ' , name)
            return idx, names
    
    def checkType(self, events):
         for idx, event in enumerate(events):
            # print('current event', event)
            if event.name not in self.schema: 
                print(f'event {event} in not defined in the schema')
                return False
            num_actual_args = event.get_num_args() + event.get_num_kwargs()
            schema_types = schema.get_types(event.name)
            num_expected_args = len(schema_types[idx])
            if num_expected_args != num_actual_args:
                print(f"Event {event.name} has a different number of args than in the schema.")
                return False
            mapped_event = list(event.args)
            mapped_event.extend(event.kwargs.values())
            schema_types = self.schema.get_types(event.name)[idx]
            #check that each argument has correct type
            for arg, arg_type in zip(mapped_event, schema_types):
                if type(arg) is not arg_type:
                    print(f"Type mismatch for event {event}. Expected {arg_type}, got {type(arg)}.")
                    return False
            # print(f'Logged eventing: {event.name}')# with args {events.args} and kwargs {events.kwargs}")
            return True
    def get_current_time(self):
        with self.current_time_lock:
            return self.current_time

