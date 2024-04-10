from schema import Schema
from instrMapping import InstrMapping
from event import *
import types
#mapping used to generate events
mapping = InstrMapping(
    {
        ('Foo', 'func'): Simple('Func'),
        ('Foo', 'name'): MapArgs('Name', lambda x: x + ' 1', 'arg2'),
        #('Foo', 'name'): Args('Name', 'arg2',),
        ('Foo', 'x'): Simple(5),
        ('Foo.SubclassFoo', 'func2'): Args('Func 2','arg', k=5),
        ('Foo.SubclassFoo', 'name2'): FilterArgs('Subclass', lambda x: x if x == 'k' else None, 'arkg,', k=5, j=6)
    }
)

#shouldnt be needed 
def create_event_mapping():
    e1 = Simple('Func')
    e2 = MapArgs('Name', lambda x: x + ' 1', 'arg2')
    #e2 = Args('Name', 'arg2')
    e3 = Simple('x')
    e4 = FilterArgs('Subclass', lambda x: x if x == 'k' else None, 'arkg,', k=5, j=6)
    e5 = Args('Func 2','arg', k=5)

    #mapping for event to its arguments
    eventmapping = {
        e1.name: [(e1.args), (e1.kwargs)],    
        e2.name:[(e2.args), (e2.kwargs)],
        e3.name:[],
        e4.name:[(e4.args), (e4.kwargs)],
        e5.name:[e5.args, e5.kwargs]
    }
    return eventmapping
#schema for defining which types should be checked for 
schema = Schema()
schema.add(('Func'), [])
schema.add(('Name'), [types.LambdaType, str])
schema.add(('x'), [])
schema.add(('Subclass'), [types.LambdaType, int])

class Logger:
    def __init__(self, mapping, schema):
        #check that each event in mapping corresponds to event in schema 
        #number of args is correct
        self.mapping = mapping 
        self.schema = schema
        for name, event in self.mapping.items():
            if name not in schema.mapping:
                print(f"Event {name} is not defined in the schema.")
            schema_types = schema.get_types(name)
            num_expected_args = len(schema_types)
            num_actual_args = len(event)
            if num_expected_args != num_actual_args:
               print(f"Event {name} has a different number of args than in the schema.")       

    def log (self, events, target):
        for event in events:
            if event not in self.mapping:
                print(f"Event {event} is not mapped.")
                continue
            if event not in self.schema: 
                print(f'event {event} in not defined in the schema')
                continue
            mapped_event = list(events.args)
            mapped_event.extend(events.kwargs.values())
            schema_types = self.schema.get_types(event)
            #check that each argument has correct type
            for arg, arg_type in zip(mapped_event, schema_types):
                # type(arg) is arg_type
                if type(arg) is not arg_type:
                    print(f"Type mismatch for event {event}. Expected {arg_type}, got {type(arg)}.")
                    break
            else:
                #feed printing onto process 
                #spawn whymon onto asyncio
                print(f'Logged event: {event}')# with args {events.args} and kwargs {events.kwargs}")            
    
    def logattr(self, attr):
        if attr in self.mapping and attr in self.schema:
            print(f"Logged event: {attr}")
        else:
            print(f'attribute is not defined in schema or mapping, no logging')
            
# event_mapping = create_event_mapping()
logger = Logger(mapping, schema)
