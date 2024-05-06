import asyncio
import random
from eventToFunc import  cause_event, supr_event
from foo import Foo, logger
import queue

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
    command_limitation = [
        '/home/lh/whyenf/bin/whymon.exe',
        '-mode', 'enforce',
        '-sig', '/home/lh/whyenf/examples/enforcement/paper/case_study/arfelt.sig',
        '-formula', '/home/lh/whyenf/examples/enforcement/paper/case_study/formulae_whyenf/arfelt_2_limitation.mfotl',
    ]
    
    proc = await asyncio.create_subprocess_exec(
        *command_reac3 ,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    queued = asyncio.Queue()
    #flag is used ot check whether queue was ever filled 
    flag = {'value': False}
    order = []

    finished = asyncio.Event()
    read = asyncio.Event()
    print('set of flags: \n', logger.flags)
    monitor = asyncio.create_task(monitoring(proc, queued, flag, finished, order, read))
    await logger.initialize(proc, queued)
    send_command_tasks = []
    # logger.write = queue.Queue()
    #causable case
    # file = open('/home/lh/whyenf/testfile/mini_lawfulness.log' , 'r')
    # for line in file.readlines():
    #     log_q = queue.Queue()
    #     log_q.put(line.encode())
    #     logger.write.put(log_q)
    
    #proactive case:
    # file = open('/home/lh/whyenf/testfile/own_limitation.log' , 'r')
    # for line in file.readlines():
    #     log_q = queue.Queue()
    #     log_q.put(line.encode())
    #     logger.write.put(log_q)
    id=0
    while not logger.write.empty():
        # for every single function type write to whyenf 
        statements = logger.write.get()
        send_command_task = asyncio.create_task(send_command(proc, queued, logger, cause_event, supr_event, flag, finished, order, statements, id, read))
        # Add the task to the list
        send_command_tasks.append(send_command_task)
        id+=1
 
    await asyncio.gather(*send_command_tasks)    
    # appl = asyncio.create_task(send_command(proc, queue, logger, cause_event, supr_event, flag, finished, order))
    # await appl
    await monitor 
    await proc.wait()

    print('flag: ' , flag['value'])

'''chagne send_command such that it will be spawned n times
to determine qhehter ansewr from whyenf is from own thread: check for function name in im_writing 
'''

async def send_command(proc, queues, logger, cause_event, supr_event, flag, finished, order, statements, id, read):
    def parse_event(lines, idx, orig_func, qualname):
        # print('cause line reached : ', lines[idx])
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
        args = arg[start_index+1:end_index].strip()
        
        names.append((name,args))
        # print('names ', names)
        for name, arg in names:
            print('name: ' , name, 'qualnanem', qualname)
            # print('arg: ' , arg)
            if (qualname, name) in supr_event:
                print('supress specific function', supr_event.get(name)(orig_func))
                continue
            if name in cause_event:
                print('causables: \n' , name)
                # print(cause_event.get(name)(orig_func))
            if name in supr_event:
                print('suppressables:\n ' , name)
                # print(supr_event.get(name)(orig_func))
        return idx, names
    singleQueue = asyncio.Queue()
    async def get_command(qualname,orig_func, cause_flag, supr_flag):
        
        stms = await singleQueue.get()
        logger.flags[qualname]=True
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
                    idx, _ = parse_event(lines, idx, orig_func, qualname)
                if 'Suppress' in line:
                    supr_flag=True
                    # print(line)
                    idx, supressed_stuff = parse_event(lines, idx, orig_func, qualname)
                else:
                    print(line)
                    idx+=1
        return cause_flag, supr_flag
    
    orig_func = None
    qualname= None
    cause_flag = False
    supr_flag = False
        # for every single function type write to whyenf 
    while not statements.empty():
        stm, orig_func, qualname = statements.get()
        print('queue ' , stm)
        # print('orig_func ' , orig_func)
        proc.stdin.write(stm)
        # if 'tick' not in stm.decode():
        order.append((id, singleQueue))
    await proc.stdin.drain()
    # await asyncio.sleep(0)
    curr=0.1
    
    await read.wait()
    while True:
        # if flag['value']==id:
        if not singleQueue.empty():
            cause_flag, supr_flag = await get_command(qualname,orig_func, cause_flag, supr_flag)
            break
        elif finished.is_set():
            break
        else: 
            #region
            maxinterval = 1
            curr = 2*curr
            # sleep_interval = next(backoff_generator)
            # await asyncio.sleep(sleep_interval)
            await asyncio.sleep(0.1)
            # await asyncio.sleep(random.uniform(0,min(curr, maxinterval)))
            # await asyncio.sleep(0.1)
            #endregion
            # await asyncio.sleep(0)
    # await finished.wait()
    if not (cause_flag) and not (supr_flag):
        print('nothing was put into the queue, orig func: ', qualname, '\n')
    else:
        print("finished processing queue.: orgif func", qualname, '\n')        
    proc.stdin.close()
    return
# while True:


          
'''
enfocer kriegt queue von queues ubergeben, fur jede einzelne funktion hat func eine queue in die geschribren wird, 
enforcer arbeitet queue von quques dann ab und schickt hjeweils einzelne queue zu funktionen (1:10:00)
caller thread ubergibt eigenge queuediese wird dann befullt und ok geschkct
'''

            
async def monitoring(proc, queued, flag, finished, order, read):
    print("Output from OCaml program:")
    async def getstm(proc, msg):
        curr = ''
        while 'OK' not in msg and 'nothing to do proactively' not in msg:
            curr = await proc.stdout.readline()
            msg = msg + curr.decode()
        return msg
    
    while True: 
        output = await proc.stdout.readline()
        if output:
            line = output.decode()
            msg = line
            msg = await getstm(proc, msg)
            flag['value'], send_queue = order.pop(0)
            if 'reactive' in msg:
                # msg = line
                # msg = await getstm(proc, msg)
                innerqueue = queue.Queue()
                innerqueue.put(msg)
                print('put into queue: ', msg)
                print(flag['value'])
                await send_queue.put(innerqueue)
                read.set()
                # await queued.put(innerqueue)
                # await asyncio.sleep(0)
            elif 'proactively commands:' in msg:
                read.set()
                finished.set() #""" is it possibel to have both proactive and reactive?"""
                # msg = line
                # msg = await getstm(proc, msg)
                print('proactive \n', msg)
            else:
                # continue
                print(msg, end = '')
        # elif not queue.empty():
        #     await asyncio.sleep(0.1)
        else:
            print('finished writing everything')
            finished.set()
            break
    return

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
    print(b.triv('ACCOUNT', '14a-178', '14a-178'), '\n')
    print(b.triv('ACCOUNT', '14a-178', '14a-178'), '\n')

    #rev.create_supr()    
    print('--------------')            
    asyncio.run(run_ocaml_program(logger, cause_event, supr_event))




