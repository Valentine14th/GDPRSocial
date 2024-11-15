from decimal import Decimal
import queue
import re
import threading
from instrlib.enforcerRW import *
from instrlib.event_to_func import max_element, graph_cau
from instrlib.global_vars import globals
from instrlib.timed_event import TimedEvent

"""
writer thread reads events from write_prio and writes statements to enforcer and read_queue
additionally, latency statements are sent to whyenf 
"""
def send(proc, write_prio, read_queue):
    while True:
        stm = ''
        event = write_prio.get()
        tsp = event.tsp
        (flag, innerqueue, stm) = event.event_tuple
        read_queue.put(TimedEvent(tsp, (flag, innerqueue, stm)))
        if proc.poll() is None:
            try:
                proc.stdin.write(stm)
                proc.stdin.flush()
                lat = f"> LATENCY {int(time.time()*1000)} {tsp} <"
                if 'tick' not in stm.decode():
                    proc.stdin.write(lat.encode())
                    proc.stdin.flush()
                print(f"written to whyenf {stm}, {lat}")
            except Exception as e:
                print(f"Error writing to process: {e}")
        else:
            print("proces is terminated")

"""
reader thread matches response of enforcer with statments from read_queue;
used to create a proactive thread or wake up worker thread
"""            
def reader(proc, read_queue):
    print("Output from OCaml program:")
    def getstm(proc, msg):
        while 'OK' not in msg and 'nothing to do proactively' not in msg and 'LATENCY' not in msg:
            curr = proc.stdout.readline()
            msg = msg + curr.decode()
        return msg

    while proc.poll() is None: 
        try:
            output = proc.stdout.readline()
            if output:
                msg = output.decode()
                msg = getstm(proc, msg)
                order_msg = ''
                if 'formula' in msg: # skip statement about enforceability of formula
                    event = read_queue.get()
                if '>' in msg: # get latency of WhyEnf
                    t = extract_latency_whyenf(msg)
                    print(f"time taken for enforcer in ms: {t}, current time {time.time()} , message of enforcer: {msg}")
                    continue
                if not read_queue.empty() and ('Cause' not in msg):
                    event = read_queue.get()
                    (flag, innerqueue, order_msg) = event.event_tuple
                    order_msg = order_msg if type(order_msg)==str else order_msg.decode()
                if 'tick' in order_msg and 'nothing to do proactively' in msg:
                    print(msg)
                    continue
                else:
                    while 'tick' in order_msg and not read_queue.empty():
                        event = read_queue.get()
                        (flag, innerqueue, order_msg) = event.event_tuple
                        order_msg = order_msg if type(order_msg)==str else order_msg.decode()
                        flag.set()
                small_queue = queue.Queue()
                start_index = msg.find("[Enforcer]")
                if start_index != -1:
                    msg = msg[start_index:]
                small_queue.put(msg)
                innerqueue.put(small_queue)
                if 'proactively commands:' in msg:
                   handle_proactive_commands(msg)
                else:
                    print(msg, end = '')
                flag.set()
        except Exception as e:
            print(f"Error reading from whyenf: {e}")
    proc.stdout.close()
    return

"""
timer thread providing timestamps to enforcer
"""
def timer(timer, order, unit=1):
    while True:
        with globals.timer.current_time_lock:
            tsp = timer.current_time
            stm = 'tick()'
            stm = timer.enf.write('tick()', tsp)
            event = threading.Event()
            order.put(TimedEvent(tsp, (event, queue.Queue(), stm)))
        time.sleep(unit)
        timer.current_time+=1

"""Handle proactive commands by spawning a new thread and measure its performance"""
def handle_proactive_commands(msg):
    start = time.time()
    event_flag = threading.Event()
    proac_thread = threading.Thread(target=spawn_proac_thread, args=(msg, event_flag))
    proac_thread.start()
    proac_thread.join()
    end = time.time()
    print(f'spawned thread time: {end - start}, current time {time.time()}')

"""
newly spawned proactive worker thread used to proactively cause events
"""
def spawn_proac_thread(msg, event_flag):
    print('from newly spawned thread', msg)
    events, args = parse_events(msg) 
    # print(f"proactive cmds {events} with args {args}")
    for name, val in args.items():
        print(f'event to be proactively caused {name} with vals {val}')
    max = max_element(graph_cau, events)
    print(f'max element {max}')
    res = None 
    for h_key in max:
        res = args[h_key] if res is None else res # used for function composition in case events as a whole are not in the mapping 
        handler = globals.cause_event_map.get(h_key)
        res = handler(res) 
    
# determine latency of enforcer
def extract_latency_whyenf(str):
    lines = str.split('\n')
    latency_line = next((line for line in lines if line.strip().startswith('> LATENCY') and line.strip().endswith('<')), None)
    if latency_line:
        clean = latency_line[1:-1]
    parts = clean.split()
    decimal1 = Decimal(parts[1])
    decimal2 = Decimal(parts[-1])
    return decimal2-decimal1 if parts else None 

"""
parse answer of enforcer (reactive or proactive cmd) for handler selection
returns the set of events to be caused or suppressed and a dictinary of the events with their corresponding arguments  
"""
def parse_events(input_string):
    event_pattern = r'(\w+)\((.*?)\)'
    matches = re.findall(event_pattern, input_string)
    event_names = set()
    event_args = {}
    for event_name, args in matches:
        event_names.add(event_name) 
        arg_tuple = tuple(arg.strip() for arg in args.split(','))
        if event_name in event_args:
            event_args[event_name].add(arg_tuple)
        else:
            event_args[event_name] = {arg_tuple}
    return event_names, event_args