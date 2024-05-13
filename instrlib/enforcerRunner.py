import asyncio
import random
from eventToFunc import  cause_event, supr_event
from foo import Foo, logger
import queue
from enforcerRW import *
import time

async def run_ocaml_program(logger, cause_event, supr_event):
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
        *command_reac3,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    queued = asyncio.Queue()
    #flag is used ot check whether queue was ever filled 
    flag = {'value': False}
    order = asyncio.PriorityQueue()
    timer_flag = asyncio.Event()
    # order = queue.PriorityQueue()
    tsp = 0
    finished = asyncio.Event()
    read = asyncio.Event()
    print('set of flags: \n', logger.flags)
    monitor = asyncio.create_task(monitoring(proc, flag, finished, order, read, timer_flag))
    timer = asyncio.create_task(timer_thread(proc, order, 5, tsp, timer_flag)) #each sec tick will be written for a total of 10 sec
    await logger.initialize(proc, queued)
    send_command_tasks = []
    #region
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
    #endregion
    id_to_func = {}
    id=0
    #for every function call spawn a task
    statements = queue.Queue()
    while not logger.write.empty():
        statements = logger.write.get()
        send_command_task = asyncio.create_task(send_command(proc, logger, cause_event, supr_event, finished, order, statements, id, read, id_to_func, tsp))
        send_command_tasks.append(send_command_task)
        id+=1
    # print(statements)
    await timer 
    await monitor 

    await asyncio.gather(*send_command_tasks)  

    # send_command_tasks = asyncio.create_task(send_command(proc, logger, cause_event, supr_event, finished, order, logger.write, id, read, id_to_func, tsp))
    # await send_command_tasks
    await proc.wait()

async def send_command(proc, logger, cause_event, supr_event, finished, order, statements, id, read, id_to_func, tsp):
    def parse_event(lines, idx, qualname):
        # print('cause line reached : ', lines[idx])
        idx+=1
        causes = []
        orig_func, _ = id_to_func[id]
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
        for name, arg in names:
            print('name: ' , name, 'qualnanem', qualname)
            if (qualname, name) in supr_event:
                print('supress specific function', supr_event.get(name)(orig_func))
                continue
            if name in cause_event:
                print('causables: \n' , name)
                print(cause_event.get(name)(orig_func))
            if name in supr_event:
                print('suppressables:\n ' , name)
                print(supr_event.get(name)(orig_func))
        return idx, names
    singleQueue = asyncio.Queue()
    async def get_command(qualname, cause_flag, supr_flag):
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
                    idx, _ = parse_event(lines, idx , qualname)
                if 'Suppress' in line:
                    supr_flag=True
                    # print(line)
                    idx, _ = parse_event(lines, idx, qualname)
                else:
                    # print(line)
                    idx+=1
        return cause_flag, supr_flag

    orig_func = None
    qualname= None
    cause_flag = False
    supr_flag = False
    read_flag = asyncio.Event()
        # for every single function type write to whyenf 
    while not statements.empty():
        # q =statements.get()
        # event, orig_func, qualname = q.get()
        event, orig_func, qualname = statements.get()
        id_to_func[id] = (orig_func, qualname)
        print('queue ' , event)
        stm = logger.enf.write(str(event), tsp)
        # if 'collect' in event:
        #     print('sleeping for 12 sec ')
            # await asyncio.sleep(1)
        print('put into whyenf: ', stm, 'thread id: ', id)
        # print('orig_func ' , orig_func)
        proc.stdin.write(stm)
        await proc.stdin.drain()
        #priority 2 as tick will have prio 1
        
        await order.put((tsp+0.1, (id, singleQueue, stm)))
        # order.put((tsp+1, (id, singleQueue, stm)))
    # await proc.stdin.drain()
    # await asyncio.sleep(0)    
    # await read.wait()
    # await read_flag.wait()
    # if not singleQueue.empty():
    #     cause_flag, supr_flag = await get_command(qualname, cause_flag, supr_flag)
    while True:
        # if flag['value']==id:
        if not singleQueue.empty():
            cause_flag, supr_flag = await get_command(qualname, cause_flag, supr_flag)
            break
        elif finished.is_set():
            break
        else: 
            maxinterval = 1
            # curr = 2*curr
            await asyncio.sleep(0.1)
            # await asyncio.sleep(random.uniform(0,min(curr, maxinterval)))
    await finished.wait()
    if not (cause_flag) and not (supr_flag):
        print('nothing was put into the queue, orig func: ', qualname, '\n')
    else:
        print("finished processing queue.: origional func return value:", qualname, '\n')        
    return

async def timer_thread(proc, order, duration, tsp:int, timer_flag):
    while tsp<duration:
        stm = 'tick()'
        stm = logger.enf.write('tick()', tsp)
        print('put into whyenf: ', stm)
        await order.put((tsp, (tsp, queue.Queue(), 'tick()')))
        # order.put((tsp, ('tick', 'no queue', 'tick()')))
        proc.stdin.write(stm)
        await asyncio.sleep(1)
        tsp+=1
    await proc.stdin.drain()
    timer_flag.set()
    print('everything counted')
    proc.stdin.close()

    return
    # await proc.stdin.drain()


            
async def monitoring(proc, flag, finished, order, read, timer_flag):
    print("Output from OCaml program:")
    async def getstm(proc, msg):
        curr = ''
        while 'OK' not in msg and 'nothing to do proactively' not in msg:
            curr = await proc.stdout.readline()
            msg = msg + curr.decode()
        return msg
    send_queue = asyncio.Queue()
    read_flag = asyncio.Event()
    reac = False
    while True: 
        output = await proc.stdout.readline()
        if output:
            line = output.decode()
            msg = line
            msg = await getstm(proc, msg)
            await timer_flag.wait()
            order_msg = ''
          
            if not order.empty() and ('Cause' not in msg or 'proactively' in msg ):
                _, (id, send_queue, order_msg) = await order.get()
                read_flag.set()
                order_msg = order_msg if type(order_msg)==str else order_msg.decode()
                # _, (id, send_queue, order_msg) = order.get()
            if 'tick' in order_msg and 'proactively' in msg:
                read.set()
                finished.set() #""" is it possibel to have both proactive and reactive?"""
                print('proactive \n', msg)
                continue

            while 'tick' in order_msg and not order.empty():
                _, (id, send_queue, order_msg) = await order.get()
                order_msg = order_msg if type(order_msg)==str else order_msg.decode()

            # tsp_order = int(order_msg.decode().split('@')[1].split()[0])
            # if(tsp==tsp_order):
            #     flag['value'], send_queue, _ = order.pop(0)
            if 'reactive' in msg:
                innerqueue = queue.Queue()
                innerqueue.put(msg)
                print('put into queue: ', msg, end = '')
                flag['value'] = id
                print(flag['value'])
                read_flag.set()
                await send_queue.put(innerqueue)
                # await asyncio.sleep(0)
            elif 'proactively commands:' in msg:
                read.set()
                finished.set() #""" is it possibel to have both proactive and reactive?"""
                print('proactive \n', msg)
            else:
                # continue
                print(msg, end = '')
       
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
    # print(b.triv('ACCOUNT', '14a-178', '14a-178'), '\n')
    print(c.func2('ACCOUNT', '14a-178', '14a-178'), '\n')
    print(b.x, '\n')
    # print(c.name2, '\n')
    print(c.y)
    print(b.func('ACCOUNT','14a-211', '14a-211'), '\n')
    print(b.func('ACCOUNT','14a-210', '14a-210'), '\n')
    # print(b.func('ACCOUNT','14a-212', '14a-212'), '\n')
    # print(b.func('ACCOUNT','14a-213', '14a-213'), '\n')
    # print(b.func('ACCOUNT','14a-214', '14a-214'), '\n')

    # print(b.triv('ACCOUNT', '14a-178', '14a-178'), '\n')
    # print(b.triv('ACCOUNT', '14a-178', '14a-178'), '\n')

    #rev.create_supr()    
    print('--------------')            
    asyncio.run(run_ocaml_program(logger, cause_event, supr_event))




