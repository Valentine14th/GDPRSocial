import queue
import threading
from enforcerRW import *

def send(proc, write_prio, read_queue, time_limit, flag):
    """potential issue: if time_limit stops before every func to be instrumented was called"""
    tsp = 0
    while tsp < time_limit-1:# or not flag.is_set():
        stm = ''
        event = write_prio.get()
        tsp = event.tsp
        (id, innerqueue, stm) = event.event_tuple
        print('got ', stm)
        proc.stdin.write(stm)
        proc.stdin.flush()
        read_queue.put(TimedEvent(tsp, (tsp, innerqueue, stm)))
    proc.stdin.close()  
    return
    
def monitoring(proc, finished, order, timer_flag):
    # print("Output from OCaml program:")
    def getstm(proc, msg):
        while 'OK' not in msg and 'nothing to do proactively' not in msg:
            curr = proc.stdout.readline()
            msg = msg + curr.decode()
        return msg
    while True: 
        output = proc.stdout.readline()
        if output:
            msg = output.decode()
            msg = getstm(proc, msg)
            order_msg = ''
            innerqueue = queue.Queue()
            # if not order.empty():
            #     print(f"msg: {msg} first el in queue order {order.get()}")
            if not order.empty() and ('Cause' not in msg):
                event = order.get()
                (id, innerqueue, order_msg) = event.event_tuple
                order_msg = order_msg if type(order_msg)==str else order_msg.decode()
            if 'tick' in order_msg and 'proactively' in msg:
                print('proactive \n', msg)
                continue
            else:
                while 'tick' in order_msg and not order.empty():
                    event = order.get()
                    (id, innerqueue, order_msg) = event.event_tuple
                    order_msg = order_msg if type(order_msg)==str else order_msg.decode()
            small_queue = queue.Queue()
            start_index = msg.find("[Enforcer]")
            if start_index != -1:
                msg = msg[start_index:]
            small_queue.put(msg)
            innerqueue.put(small_queue)
            if 'reactive' in msg:
                print('put into queue reac: ', msg, end = '')
            # '''new thread for proactive stuff'''
            elif 'proactively commands:' in msg:
                 #""" is it possibel to have both proactive and reactive?"""
                print('proactive2 \n', msg)
                if 'proactively commands' in msg: 
                    proac_thread = threading.Thread(target=spawn_proac_thread, args=(msg,))
                    proac_thread.start()
                    proac_thread.join()
            else:
                print(msg, end = '')
        else:
            print('finished writing everything')
            finished.set()
            break
    return
def spawn_proac_thread(msg):
    print('from newly spawned thread', msg)

def timing(logger, order, duration, timer_flag):
    while logger.current_time<duration:
        with logger.current_time_lock:
            tsp = logger.current_time
            stm = 'tick()'
            stm = logger.enf.write('tick()', tsp)
            # print('put into whyenf: ', stm)
        order.put(TimedEvent(tsp, (tsp, queue.Queue(), stm)))
        time.sleep(0.1)
        logger.current_time+=1

    # timer_flag.set()
    print('everything counted')
    return    

def spawn_proac_thread(msg):
    print('from newly spawned thread', msg)