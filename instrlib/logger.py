from schema import Schema
from instrMapping import InstrMapping
from event import *
import types
import asyncio
import os 
#mapping used to generate events
mapping = InstrMapping(
    {
        ('Foo', 'func'): Args('Func'),
        ('Foo', 'name'): getAttrTarget('Name', 'x'),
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
        # ('Foo.SubclassFoo', 'name2'): FilterArgs('Subclass', lambda x: x if x == 'k' else None, 'arkg,', k=5, j=6)
    }
)

#schema for defining which types should be checked for 
schema = Schema()
schema.add(('Func'), [[int, int]])
schema.add(('Name'), [[types.MethodType, int]])
schema.add(('setEvents'), [[int, int, int], [int]])
schema.add(('x'), [[]])
schema.add(('Func 2'), [[int, int ]])
#schema.add(('Func 2'), [int])
schema.add(('y'), [[]])
schema.add(('Subclass'), [[types.LambdaType, int]])


class Logger:
    def __init__(self, mapping, schema):
        #check that each event in mapping corresponds to event in schema 
        #number of args is correct
        self.mapping = mapping 
        self.schema = schema
        for name, event in self.mapping.mapping.items():            
            if event.name not in schema.mapping:
                print(f"Event {event} is not defined in the schema.")
            schema_types = schema.get_types(event.name)
            num_expected_args = len(schema_types)
            num_actual_args = event.get_num_args() + event.get_num_kwargs()
            if num_expected_args != num_actual_args:
               print(f"Event {name} has a different number of args than in the schema.")       

    def log (self, events, target):
        for idx, event in enumerate(events):
            # if event not in self.mapping:
            #     print(f"Event {event} is not mapped.")
            #     continue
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
                #feed printing onto process 
                #spawn whymon onto asyncio
                print(f'Logged event: {event.name}')# with args {events.args} and kwargs {events.kwargs}")
                path = '//wsl.localhost/Ubuntu/home/lh/whyenf'
                checker = os.path.exists(path)
                #print(os.listdir(path))
                #proc = await asyncio.create_subprocess_exec('//wsl.localhost/Ubuntu/home/lh/whyenf', stdin = asyncio.subprocess.PIPE, stdout = asyncio.subprocess.PIPE)
        
    
    def logattr(self, attr):
        if attr in self.schema:
            print(f"Logged event: {attr}")
        else:
            print(f'attribute is not defined in schema or mapping, no logging')
