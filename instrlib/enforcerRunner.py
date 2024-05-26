import asyncio
import random
import queue
from enforcerRW import *

async def send(proc, write_prio, read_queue, time_limit, flag):
    tsp = 0
    while tsp < time_limit-1:# or not flag.is_set():
        stm = ''
        event = await write_prio.get()
        tsp = event.tsp
        (id, innerqueue, stm) = event.event_tuple
        print('got ', stm)
        proc.stdin.write(stm)
        await proc.stdin.drain()
        await read_queue.put(TimedEvent(tsp, (tsp, innerqueue, stm)))
    proc.stdin.close()  
    return
    
async def monitoring(proc, finished, order, timer_flag):
    print("Output from OCaml program:")
    async def getstm(proc, msg):
        while 'OK' not in msg and 'nothing to do proactively' not in msg:
            curr = await proc.stdout.readline()
            msg = msg + curr.decode()
        return msg
    while True: 
        output = await proc.stdout.readline()
        if output:
            msg = output.decode()
            msg = await getstm(proc, msg)
            order_msg = ''
            innerqueue = asyncio.Queue()
            if not order.empty() and ('Cause' not in msg):
                event = await order.get()
                (id, innerqueue, order_msg) = event.event_tuple
                order_msg = order_msg if type(order_msg)==str else order_msg.decode()
            if 'tick' in order_msg and 'proactively' in msg:
                print('proactive \n', msg)
                continue
            else:
                while 'tick' in order_msg and not order.empty():
                    event = await order.get()
                    (id, innerqueue, order_msg) = event.event_tuple
                    order_msg = order_msg if type(order_msg)==str else order_msg.decode()
            small_queue = queue.Queue()
            start_index = msg.find("[Enforcer]")
            if start_index != -1:
                msg = msg[start_index:]
            small_queue.put(msg)
            await innerqueue.put(small_queue)
            if 'reactive' in msg:
                print('put into queue reac: ', msg, end = '')
                print(id)
            # '''new thread for proactive stuff'''
            elif 'proactively commands:' in msg:
                 #""" is it possibel to have both proactive and reactive?"""
                print('proactive2 \n', msg)
                if 'proactively commands' in msg: 
                    proac_thread = asyncio.create_task(spawn_proac_thread(msg))
                    await proac_thread
            else:
                print(msg, end = '')
        else:
            # print('finished writing everything')
            finished.set()
            break
    return


async def timing(logger, order, duration, timer_flag):
    while logger.current_time<duration:
        # async with time_lock:
        tsp = logger.current_time
        stm = 'tick()'
        stm = logger.enf.write('tick()', tsp)
        print('put into whyenf: ', stm)
        await order.put(TimedEvent(tsp, (tsp, asyncio.Queue(), stm)))
        await asyncio.sleep(1)
        logger.current_time+=1

    # timer_flag.set()
    print('everything counted')
    return    

async def spawn_proac_thread(msg):
    print('from newly spawned thread', msg)