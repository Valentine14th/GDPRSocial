import queue
import threading

from instrlib.event import *
from instrlib.enforcerRW import *
from instrlib.global_vars import globals
from instrlib.timed_event import TimedEvent

class Logger:
    def __init__(self, mapping, schema):
        self.mapping = mapping 
        self.schema = schema
        for name, event in self.mapping.mapping.items():            
            if event.name not in schema.mapping:
                Exception(f"Event {event} is not defined in the schema.") 
        self.proc = globals.ocaml_proc
        self.enf = WhyEnfRW('WhyEnf')
        self.supr_events = set() #used to store suppressed event names 
        self.cause_events =  set() #used to store caused event names
        self.supr_enc = {} #used to store suppressible cmds returned by WhyEnf
        self.cause_enc = {} #used to store causable cmds returned by WhyEnf
        self.write_prio = globals.write_prio #priority queue
        self.timer = globals.timer
        self.current_time_lock = globals.timer.current_time_lock # Lock for accessing current_time
                
    """
    generate events to be sent to the priority queue and returns result of their processing: 
    cause_flag, supr_flag :if causation or suppression was triggered 
    cause_events, supr_events: the event names of the triggered events (args stored in self.supr_enc/self.cause_enc)
    """
    def log(self, events, qualname, event, flag_q):
        if not self.checkType(events):
           return 
        allEvents = ' '.join(map(str, events))        
        cause_flag = False
        supr_flag = False
        singleQueue = queue.Queue()
        with self.timer.current_time_lock:
            stm = self.enf.write((allEvents), self.timer.current_time, flag_q)
            tsp = self.timer.current_time
            event_flag = threading.Event()
            item = TimedEvent(tsp+0.1,(event_flag, singleQueue, stm))
            # print(f"put into whyenf {stm} by worker thread at tsp {tsp} with current time being {time.time()}")
            self.write_prio.put(item)
        event_flag.wait()
        cause_flag, supr_flag = self.get_command(qualname, cause_flag, supr_flag, singleQueue)    
        event.set()
        return cause_flag, supr_flag, self.cause_events, self.supr_events
    
    def get_command(self,qualname, cause_flag, supr_flag, singleQueue):
        while not singleQueue.empty():
            stms = singleQueue.get()
            while not stms.empty():
                stm = stms.get()
                lines = stm.splitlines()
                idx = 0
                while idx < len(lines):
                    line = lines[idx]
                    if 'Cause'  in line:
                        cause_flag = True
                        idx, _ = self.parse_event(lines, idx , qualname, 'Cause')
                    if 'Suppress' in line:
                        supr_flag=True
                        idx, _ = self.parse_event(lines, idx, qualname, 'Suppress')
                    else:
                        idx+=1
        return cause_flag, supr_flag
    
    def parse_event(self, lines, idx, qualname, cmd):
            idx+=1
            causes = []
            while idx < len(lines):
                line = lines[idx]
                if 'OK' in line:
                    break
                causes.append(line)
                idx += 1
            names = []    
            for arg in causes:
                start_index = arg.find('(')
                end_index = arg.find(')')
            name = arg[:start_index].strip()
            args = arg[start_index:end_index+1]
            
            names.append((name,args))
            for name, arg in names:
                if name in globals.cause_event_map and cmd == 'Suppress':
                    if name not in self.supr_enc:
                        self.supr_enc[name] = [arg]
                    else:
                        self.supr_enc[name].append(arg)
                    self.supr_events.add(name)
                if name in globals.supr_event_map and cmd == 'Cause':
                    if name not in self.cause_enc:
                        self.cause_enc[name] = [arg]
                    else:
                        self.cause_enc[name].append(arg)
                    self.cause_events.add(name)
            return idx, names
    
    """
    check for each event that the event is defined through the schema and 
    has the same numer and type as defined in the schema 
    """
    def checkType(self, events):
         for idx, event in enumerate(events):
            # print('current event', event)
            if event.name not in self.schema: 
                raise Exception(f'the event {event.name} is not defined in the schema')
            num_actual_args = event.get_num_args() + event.get_num_kwargs()
            schema_types = self.schema.get_types(event.name)
            num_expected_args = len(schema_types)
            if num_expected_args != num_actual_args:
                raise Exception(f'the event {event.name} has a different number of args than specified in the schema')
            mapped_event = list(event.args)
            mapped_event.extend(event.kwargs.values())
            for arg, arg_type in zip(mapped_event, schema_types):
                if type(arg) is not arg_type:
                    raise Exception(f'Type mismatch for event {event.name}. Expected {arg_type} for arg {arg}, got {type(arg)}.')
            return True

  