import asyncio
import random
from eventToFunc import  cause_event, supr_event
from foo import Foo, logger
import queue
from enforcerRW import *
import time
from itertools import combinations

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
    order = asyncio.PriorityQueue()
    sent_queue = asyncio.PriorityQueue()

    timer_flag = asyncio.Event()
    smth_written = asyncio.Event()
    all_supressed_events = []
    tsp = [0]
    finished = asyncio.Event()
    id_to_func = {}
    id=0
    limit = 5
    monitor = asyncio.create_task(monitoring(proc, finished, sent_queue, timer_flag))
    timer = asyncio.create_task(timer_thread(proc, order, limit, tsp, timer_flag, smth_written)) #each sec tick will be written for a total of 10 sec
    single = queue.Queue()
    
    while not logger.write.empty():
        statements = logger.write.get()
        while not statements.empty():
            stm = statements.get()
            single.put(stm)
    print(single)
    send_command = asyncio.create_task(send_command_single(proc, logger, cause_event, supr_event, finished, order, single, id, id_to_func, tsp, all_supressed_events, smth_written))
    sender = asyncio.create_task(send(proc, order, sent_queue, timer_flag, smth_written, limit))
    await logger.initialize(proc)
    send_command_tasks = []
    statements = queue.Queue()
    '''if one wants to spawn each function call to a thread'''
    # while not logger.write.empty():
    #     statements = logger.write.get()
    #     send_command_task = asyncio.create_task(send_command(proc, logger, cause_event, supr_event, finished, order, statements, id, id_to_func, tsp, all_supressed_events))
    #     send_command_tasks.append(send_command_task)
    #     id+=1
    print(statements)
    await timer 
    await sender
    await monitor 
    # await asyncio.gather(*send_command_tasks)  
    await send_command
    await proc.wait()
    
    print(f'supressed events {all_supressed_events}')
    if len(all_supressed_events)==0:
        print('as nothing was supressed, printing all original functions')
        for (name, func) in logger.loggedEvents:
            print(func)
    else:
        pass
        res = check_tuple_in_mapping(supr_event, all_supressed_events)
        print(res)

def check_tuple_in_mapping(supr_event, given_tuple):
    # Iterate through lengths of the given tuple
    for length in range(len(given_tuple), 0, -1):
        res=''
        for subset in combinations(given_tuple, length):
            if res==None:
                return res
            extracted_tuples = tuple(item[0][0] for item in subset)
            if extracted_tuples in supr_event:
                args = [[item[0][1:]] for item in subset]
                print('aegs ', args)
                res = supr_event.get(extracted_tuples)(*args)
    return None

    
async def send_command_single(proc, logger, cause_event, supr_event, finished, order, statements, id, id_to_func, time, all_supressed_events, smth_written):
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
            all_supressed_events.append(((name, arg), orig_func))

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
        while True:
            stms = await singleQueue.get()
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
            if singleQueue.empty():
                break
        return cause_flag, supr_flag
    orig_func = None
    qualname= None
    cause_flag = False
    supr_flag = False
    read_flag = asyncio.Event()
    while not statements.empty():
        event, orig_func, qualname = statements.get()
        id_to_func[id] = (orig_func, qualname)
        # print('queue ' , event)
        if 'collect' in event.name:
            print('sleeping for 12 sec ')
            await asyncio.sleep(1)
        tsp = time[0]
        stm = logger.enf.write(str(event), tsp)
        # print('put into whyenf: ', stm, 'thread id: ', id)
        # print('orig_func ' , orig_func)
        '''another thread should write into stdin'''
        # proc.stdin.write(stm)
        # await proc.stdin.drain()
        await order.put((tsp+0.1, (id, singleQueue, stm)))
        smth_written.set()
        
    while True:
        if not singleQueue.empty():
            while not singleQueue.empty():
                cause_flag, supr_flag = await get_command(qualname, cause_flag, supr_flag)
                break
        elif finished.is_set():
            break
        else: 
            maxinterval = 1
            await asyncio.sleep(0.1)
            # await asyncio.sleep(random.uniform(0,min(curr, maxinterval)))
    await finished.wait()
    if not (cause_flag) and not (supr_flag):
        print('nothing was put into the queue, orig func: ', qualname, '\n')
    else:
        print("finished processing queue.: origional func return value:", qualname, '\n')        
    return

async def send_command(proc, logger, cause_event, supr_event, finished, order, statements, id, id_to_func, time, all_supressed_events, smth_written):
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
            all_supressed_events.append(((name, arg), orig_func))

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
        while True:
            stms = await singleQueue.get()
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
            if singleQueue.empty():
                break
        return cause_flag, supr_flag
    orig_func = None
    qualname= None
    cause_flag = False
    supr_flag = False
    read_flag = asyncio.Event()
    # for every single function type write to whyenf 
    while not statements.empty():
        event, orig_func, qualname = statements.get()
        id_to_func[id] = (orig_func, qualname)
        print('queue ' , event)
        if 'collect' in event.name:
            print('sleeping for 12 sec ')
            await asyncio.sleep(1)
        tsp = time[0]
        stm = logger.enf.write(str(event), tsp)
        # print('put into whyenf: ', stm, 'thread id: ', id)
        # proc.stdin.write(stm)
        # await proc.stdin.drain()
        await order.put((tsp+0.1, (id, singleQueue, stm)))

    while True:
        if not singleQueue.empty():
            cause_flag, supr_flag = await get_command(qualname, cause_flag, supr_flag)
            break
        elif finished.is_set():
            break
        else: 
            maxinterval = 1
            await asyncio.sleep(0.1)
            # await asyncio.sleep(random.uniform(0,min(curr, maxinterval)))
    await finished.wait()
    if not (cause_flag) and not (supr_flag):
        print('nothing was put into the queue, orig func: ', qualname, '\n')
    else:
        print("finished processing queue.: origional func return value:", qualname, '\n')        
    return

async def timer_thread(proc, order, duration, time, timer_flag, smth_written):
    tsp = time[0]
    while tsp<duration:
        tsp = time[0]
        stm = 'tick()'
        stm = logger.enf.write('tick()', tsp)
        # print('put into whyenf: ', stm)
        await order.put((tsp, (tsp, queue.Queue(), stm)))
        '''another thread should write to stdin'''
        # proc.stdin.write(stm)
        # await proc.stdin.drain()
        await asyncio.sleep(1)
        time[0]= time[0]+1
    timer_flag.set()
    print('everything counted')
    # proc.stdin.close()
    return

async def send(proc, prio_queue, sent_queue, timer_flag, smth_written, limit):
    count = 0
    while count< limit:
        tsp, (id, innerqueue, stm) = await prio_queue.get()
        print('putting into queue: ' , stm)
        proc.stdin.write(stm)
        await proc.stdin.drain()
        await sent_queue.put((tsp, (id, innerqueue, stm)))
        count = tsp
    proc.stdin.close()  
async def monitoring(proc, finished, order, timer_flag):
    print("Output from OCaml program:")
    async def getstm(proc, msg):
        curr = ''
        while 'OK' not in msg and 'nothing to do proactively' not in msg:
            curr = await proc.stdout.readline()
            msg = msg + curr.decode()
        return msg
    send_queue = asyncio.Queue()
    reac = False
    '''consider reading first from queue instead of whyenf'''
    while True: 
        output = await proc.stdout.readline()
        if output:
            line = output.decode()
            msg = line
            msg = await getstm(proc, msg)
            # await timer_flag.wait()
            order_msg = ''
            if not order.empty() and ('Cause' not in msg):
                _, (id, send_queue, order_msg) = await order.get()
                order_msg = order_msg if type(order_msg)==str else order_msg.decode()
            if 'tick' in order_msg and 'proactively' in msg:
                print('proactive \n', msg)
                continue
            else:
                while 'tick' in order_msg and not order.empty():
                    _, (id, send_queue, order_msg) = await order.get()
                    order_msg = order_msg if type(order_msg)==str else order_msg.decode()
            if 'reactive' in msg:
                innerqueue = queue.Queue()
                innerqueue.put(msg)
                print('put into queue: ', msg, end = '')
                print(id)
                await send_queue.put(innerqueue)
            # '''new thread for proactive stuff'''
            elif 'proactively commands:' in msg:
                 #""" is it possibel to have both proactive and reactive?"""
                print('proactive \n', msg)
            else:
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
    print(c.func2('ACCOUNT', '14a-178', '14a-179'), '\n')
    print(b.x, '\n')
    # print(c.name2, '\n')
    print(c.y)
    print(b.func('ACCOUNT','14a-211', '14a-211'), '\n')
    print(b.func('ACCOUNT','14a-210', '14a-210'), '\n')
    print(b.func('ACCOUNT','14a-212', '14a-212'), '\n')
    # print(b.func('ACCOUNT','14a-213', '14a-213'), '\n')
    # print(b.func('ACCOUNT','14a-214', '14a-214'), '\n')
    # print(b.triv('ACCOUNT', '14a-178', '14a-178'), '\n')
    # print(b.triv('ACCOUNT', '14a-178', '14a-178'), '\n')
    #rev.create_supr()    
    print('--------------')            
    asyncio.run(run_ocaml_program(logger, cause_event, supr_event))




