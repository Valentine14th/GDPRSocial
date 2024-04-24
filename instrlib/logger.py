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
    else:
        mapping = InstrMapping(
            {
                ('Foo', 'func'): Args(b'@0'),
                ('Foo', 'name'): Simple(b'@1', 'x', ),
                ('Foo', 'triv'): Simple(b'@2 p(1) p(2) p(6)', lambda *lists, **dic: lists[0].x, lambda *lists, **dic:lists[1]),
                ('Foo.SubclassFoo', 'func2'): Simple(b'@3', 1,3),
                ('Foo', 'x'): Simple(b'@4 p(3)'),
            }
        )
        return mapping
mapping = generateMapping(2)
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
        schema.add((b'@0'), [[]])
        schema.add((b'@1'), [[]])
        schema.add((b'@2 p(1) p(2) p(6)'), [[]])
        schema.add((b'@4 p(3)'), [[]])
        schema.add((b'@3'), [[]])
        schema.add(('y'), [[]])
        schema.add(('Subclass'), [[types.LambdaType, int]])
schema = Schema()
generateSchema(schema, 2)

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
        self.queue = None
        self.write =queue.Queue()
        self.enf = WhyEnfRW('whyenf')
        
    async def initialize(self, proc, queues):
        self.proc = proc
        self.queue = queues   
        
    def log (self, events, target):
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
                stm = self.enf.write('', '2')
                print('stameent: ', stm)
                self.write.put(event.name)
                
    async def send_command(self, command):
        await self.queue.put(command)
    def logattr(self, attr):
        if attr in self.schema:
            print(f"Logged event: {attr}")
        else:
            print(f'attribute is not defined in schema or mapping, no logging')
        
# Define the command
async def run_ocaml_program(logger):
    command_reac = [
        '/home/lh/whyenf/bin/whymon.exe',
        '-mode', 'enforce',
        '-sig', '/home/lh/whyenf/examples/enforcement/misc/ex.sig',
        '-formula', '/home/lh/whyenf/examples/enforcement/misc/ex.mfotl',
        #-log examples/enforcement/misc/ex.log
    ]
    command_reac2 = [
        '/home/lh/whyenf/bin/whymon.exe',
        '-mode', 'enforce',
        '-sig', '/home/lh/whyenf/examples/enforcement/paper/case_study/arfelt.sig',
        '-formula', '/home/lh/whyenf/examples/enforcement/paper/case_study/formulae_whyenf/arfelt_5_information.mfotl',
    ]
   
    proc = await asyncio.create_subprocess_exec(
        *command_reac2,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    
    queue = asyncio.Queue()
    monitor = asyncio.create_task(monitoring(proc, queue))
    await logger.initialize(proc, queue)
    appl = asyncio.create_task(send_command(proc, queue, logger))
    await appl
    await monitor 
    await proc.wait()

async def send_command(proc, queues, logger):
    statements = [b"@16069 ds_consent(\"14a-027\", \"APPL\") collect(\"APPL\", \"14a-027\", \"14a-027\")", 
                  b'@16069 ds_consent("14a-028", "APPL") collect("APPL", "14a-028", "14a-028")',
                  b'@16069 ds_consent("14a-030", "APPL") collect("APPL", "14a-030", "14a-030")',
                  b'@16069 use("APPL","14a-027","14a-027") share_with("ARCHITECT","14a-027")',
                  b'@16069 use("APPL","14a-027","14a-027") share_with("ARCHITECT","14a-027")',
                  b'@16070 ds_consent("14a-029", "APPL") collect("APPL", "14a-029", "14a-029")',
                  b"@16071 tick()"]  
    statements2 = [b"@0", b"@1", b"@2 p(1) p(2) p(6)", b"@3", b"@4 p(3)", b"@5", b"@6",
                   b"@7",b"@8"]
    logger.write = queue.Queue()
    for statement in statements:
        logger.write.put(statement)
    # logger.write.put(b'@4 p(7)')
    # logger.write.put(b'@5')
    while not logger.write.empty():
        statement = logger.write.get()
        print('queue ' ,statement)
        proc.stdin.write(statement)
        await proc.stdin.drain()
    proc.stdin.close()
    stm = await queues.get()
    print('got from queue:\n ', stm)
    while not queues.empty():
        stm = await queues.get()
        print('got from queue:\n ', stm)
        
'''
reverse mapping of events to things to do (function)
for reactive: surpress or cause 
supresabble events have flag: continue regular execution or not 
standard reations: do nothing 
                    call other function
                    call function with diff args 
--> 2 mapppings: subset of surpressed events to function (1) to call
                functio should have at least original function that was supposed to be called (be passed original function)
                subset causeable events to function to call: create function that needs to, used for proactive thread too 

(synchronize on proactive and application(reactive) thread: STM for python)

instrument ORM classes on top of Django
'''
        
async def monitoring(proc, queue):
    print("Output from OCaml program:")
    while True: 
        output = await proc.stdout.readline()
        if output:
            line = output.decode()
            if 'reactive' in line:
                msg = line
                while 'OK' not in msg:
                    curr = await proc.stdout.readline()
                    msg = msg + curr.decode()
                # print('reactive:\n', msg)
                await queue.put(msg)
                print('put into queue')
            else:
                print(line, end = '')
        else:
            break
