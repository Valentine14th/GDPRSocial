from schema import Schema
from instrMapping import InstrMapping
from event import *
from enforcerRW import *
import types
import asyncio
import queue
import threading 
import concurrent
#mapping used to generate events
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
    elif num ==2 :
        mapping = InstrMapping(
            {
                ('Foo', 'func'): Simple(b'@4'),
                ('Foo', 'name'): Simple(b'@1', 'x', ),
                ('Foo', 'triv'): Simple(b'@2 p(1) p(2) p(6)', lambda *lists, **dic: lists[0].x, lambda *lists, **dic:lists[1]),
                ('Foo.SubclassFoo', 'func2'): Simple(b'@3', 1,3),
                ('Foo', 'x'): Simple(b'@4 p(3)'),
            }
        )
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
                ('Foo', 'triv'): Simple('tick', lambda *lists, **dic: lists[0].x, lambda *lists, **dic:lists[1])
                
            }
        )
    return mapping 
mapping = generateMapping(3)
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
    elif num==2:
        schema.add((b'@0'), [[]])
        schema.add((b'@1'), [[]])
        schema.add((b'@2 p(1) p(2) p(6)'), [[]])
        schema.add((b'@4 p(3)'), [[]])
        schema.add((b'@4'), [[]])
        schema.add(('y'), [[]])
        schema.add(('x'), [[]])

        schema.add(('Subclass'), [[types.LambdaType, int]])
    else:
        # schema.add('collect', [[str, str, str]]),
        schema.add('collect', [[str, str, str], [str, str, str]])

        schema.add('use', [[str, str, str]])
        schema.add('tick' , [[]])
        schema.add('x', [[]])
schema = Schema()
generateSchema(schema, 3)


class Logger:
    def __init__(self, mapping, schema):#, proc, queue):
        #check that each event in mapping corresponds to event in schema 
        #number of args is correct
        self.mapping = mapping 
        self.schema = schema
        for name, event in self.mapping.mapping.items():            
            if event.name not in schema.mapping:
                print(f"Event {event} is not defined in the schema.")
            # schema_types = schema.get_types(event.name)
            # num_expected_args = len(schema_types)
            # num_actual_args = event.get_num_args() + event.get_num_kwargs()
            # if num_expected_args != num_actual_args:
            #    print(f"Event {name} has a different number of args than in the schema.")       
        self.proc = None
        self.write = queue.Queue()
        self.enf = WhyEnfRW('whyenf')
        self.loggedEvents = []
        
    async def initialize(self, proc):
        self.proc = proc
        
    def log (self, events, target, orig_func, qualname):
        for idx, event in enumerate(events):
            if event.name not in self.schema: 
                print(f'event {event} in not defined in the schema')
                continue
            num_actual_args = event.get_num_args() + event.get_num_kwargs()
            schema_types = schema.get_types(event.name)
            num_expected_args = len(schema_types[idx])
            if num_expected_args != num_actual_args:
               print(f"Event {event.name} has a different number of args than in the schema.")
               continue       
            mapped_event = list(event.args)
            mapped_event.extend(event.kwargs.values())
            schema_types = self.schema.get_types(event.name)[idx]
            #check that each argument has correct type
            for arg, arg_type in zip(mapped_event, schema_types):
                # type(arg) is arg_type
                if type(arg) is not arg_type:
                    print(f"Type mismatch for event {event}. Expected {arg_type}, got {type(arg)}.")
                    break
            else:
                print(f'Logged event: {event.name}')# with args {events.args} and kwargs {events.kwargs}")
                stm = self.enf.write(str(event))
                print('stm: ', event)
                function_queue = queue.Queue()
                function_queue.put((event, orig_func, qualname))
                self.write.put(function_queue)
                self.loggedEvents.append((qualname, orig_func))
                
    def logattr(self, attr, target):
        if attr in self.schema:
            print(f"Logged event: {attr}")
            #self.write.put()
        else:
            print(f'attribute is not defined in schema or mapping, no logging')
        
        
        
       
# reverse_cau = ReverseMapping.get_cause(rev)
    