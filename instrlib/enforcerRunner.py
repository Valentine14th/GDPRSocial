import asyncio
from eventToFunc import Func, ReverseMapping
from foo import Foo, logger
import queue
# print(reverse_cau)

async def run_ocaml_program(logger, cause_event, supr_event):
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
    command_reac3 = [
        '/home/lh/whyenf/bin/whymon.exe',
        '-mode', 'enforce',
        '-sig', '/home/lh/whyenf/examples/enforcement/paper/case_study/arfelt.sig',
        '-formula', '/home/lh/whyenf/examples/enforcement/paper/case_study/formulae_whyenf/arfelt_3_lawfulness.mfotl',
    ]
    proc = await asyncio.create_subprocess_exec(
        *command_reac3,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    queue = asyncio.Queue()
    monitor = asyncio.create_task(monitoring(proc, queue))
    await logger.initialize(proc, queue)
    appl = asyncio.create_task(send_command(proc, queue, logger, cause_event, supr_event))
    await appl
    await monitor 
    await proc.wait()



async def send_command(proc, queues, logger, cause_event, supr_event):
    statements = [b"@16069 ds_consent(\"14a-027\", \"APPL\") collect(\"APPL\", \"14a-027\", \"14a-027\")", 
                  b'@16069 ds_consent("14a-028", "APPL") collect("APPL", "14a-028", "14a-028")',
                  b'@16069 ds_consent("14a-030", "APPL") collect("APPL", "14a-030", "14a-030")',
                  b'@16069 use("APPL","14a-027","14a-027") share_with("ARCHITECT","14a-027")',
                  b'@16069 use("APPL","14a-027","14a-027") share_with("ARCHITECT","14a-027")',
                  b'@16070 ds_consent("14a-029", "APPL") collect("APPL", "14a-029", "14a-029")',
                  b'@16071 tick()',
                  b'@16072 tick()',
                  b'@16073 tick()']  
    statements2 = [b'@16106 use("ACCOUNT","14a-178","14a-178")', b'@16106 use("ACCOUNT","14a-211","14a-211")']
    
    def parse_event(lines, idx):
        # print('cause line reached : ', lines[idx])
        idx+=1
        causes = []
        while idx < len(lines):
            line = lines[idx]
            if 'OK' in line:
                break
            causes.append(line)
            idx += 1
        print('causes: \n', causes)
        for arg in causes:
            if arg in cause_event:
                print('causables: \n' , arg)
                print(cause_event.get(arg))
        for arg in causes:
            if arg in supr_event:
                print('suppressables:\n ' , arg)
                print(supr_event.get(arg))
        return idx
    # logger.write = queue.Queue()
    # file = open('/home/lh/whyenf/testfile/own_lawfulness.log' , 'r')
    # for line in file.readlines():
    #     logger.write.put(line.encode())
    # for statement in statements:
    #     logger.write.put(statement)
    
    while not logger.write.empty():
        statement = logger.write.get()
        print('queue ' ,statement)
        proc.stdin.write(statement)
        await proc.stdin.drain()
    proc.stdin.close()
    # stm = await queues.get()
    while True:
        try: # use timeout to avoid blocking of the thread in case there is no reactive command ever entered
            # Wait for an item from the queue with a timeout
            stm = await asyncio.wait_for(queues.get(), timeout=5)
            # print('got from queue:\n ', stm)
            lines = stm.splitlines()
            cause_f = False
            idx = 0
            while idx < len(lines):
                line = lines[idx]
                if 'Cause'  in line:
                    idx = parse_event(lines, idx)
                if 'Suppress' in line:
                    idx = parse_event(lines, idx)
                else:
                    print(line)
                    idx+=1
        except asyncio.TimeoutError:
            print("Timeout: finished processing queue.")
            break          
        while not queues.empty():
            stm = await queues.get()
            lines = stm.splitlines()
            cause_f = False
            idx = 0
            while idx < len(lines):
                line = lines[idx]
                if 'Cause'  in line:
                    idx = parse_event(lines, idx)
                if 'Suppress' in line:
                    idx = parse_event(lines, idx)
                else:
                    print(line)
                    idx+=1
        
async def monitoring(proc, queue):
    print("Output from OCaml program:")
    async def getstm(proc, msg):
        while 'OK' not in msg:
            curr = await proc.stdout.readline()
            msg = msg + curr.decode()
        return msg
    
    while True: 
        output = await proc.stdout.readline()
        if output:
            line = output.decode()
            if 'reactive' in line:
                msg = line
                msg = await getstm(proc, msg)
                await queue.put(msg)
                # print('put into queue: ', msg)
            elif 'proactively commands:' in line:
                msg = line
                msg = await getstm(proc, msg)
                print('proactive \n', msg)
            else:
                print(line, end = '')
        elif not queue.empty():
            await asyncio.sleep(0.1)
        else:
            break

if __name__ == "__main__":
    print('--------------')            
    b = Foo()
    c= Foo().SubclassFoo()
    print('--------------')            
    print(b.name, '\n')
    print()
    # b.name = 'newname'
    # print()
    # print(b.name, '\n')
    # del b.name
    print()
    print(b.triv('ACCOUNT', '14a-178', '14a-178'), '\n')
    print(c.func2('ACCOUNT', '14a-178', '14a-178'), '\n')
    print(b.x, '\n')
    # print(c.name2, '\n')
    print(c.y)
    print(b.func('ACCOUNT','14a-211', '14a-211'), '\n')
    print(b.func('ACCOUNT','14a-210', '14a-210'), '\n')

    rev = ReverseMapping()
    rev.create_cause()
    rev.create_supr()    
    print('--------------')            
    asyncio.run(run_ocaml_program(logger, rev.cause_event, rev.supr_event))




