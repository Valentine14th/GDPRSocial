from abc import ABC, abstractmethod
from decimal import Decimal
from queue import Queue, PriorityQueue
from subprocess import Popen, PIPE, STDOUT
from threading import Thread, Event
from time import time, sleep
import datetime
import re

from instrlib.timer import Timer
from instrlib.mapping import Mapping
from instrlib.handler_graph import max_element
from instrlib.event import TimedTuple

class Enforcer(ABC):

    def __init__(self, log_file : str | None = None):
        self.log_file         : str     | None = log_file
        self.ocaml_proc       : Popen   | None = None
        self.timer_thread     : Thread  | None = None
        self.writer_thread    : Thread  | None = None
        self.reader_thread    : Thread  | None = None
        self.mp               : Mapping | None = None
        self.write_prio       : PriorityQueue  = PriorityQueue()
        self.timer            : Timer          = Timer()
        self.termination_flag : Event          = Event()
        self.read_queue       : Queue          = Queue()
        
    @abstractmethod
    def ts_bytes(self, stm : str, tsp : float | None = None, flag_q : bool = False) -> bytes:
        pass

    @abstractmethod
    def command(self) -> list[str]:
        pass 

    @abstractmethod
    def parse_events(self, input_string : str) -> dict[str, set[tuple[str, ...]]]:
        pass
        
    @abstractmethod
    def is_cau_line(self, input_string : str) -> bool:
        pass

    @abstractmethod
    def is_sup_line(self, input_string : str) -> bool:
        pass

    @abstractmethod
    def is_last_line(self, input_string : str) -> bool:
        pass

    @abstractmethod
    def is_tick_line(self, input_string : str) -> bool:
        pass

    @abstractmethod
    def is_latency_line(self, input_string : str) -> bool:
        pass

    @abstractmethod
    def is_nothing_to_do_proactively_line(self, input_string : str) -> bool:
        pass
    
    @abstractmethod
    def is_proactive_command_line(self, input_string : str) -> bool:
        pass

    @abstractmethod
    def is_skippable_line(self, input_string : str) -> bool:
        pass

    @abstractmethod
    def latency_line(self, tsp : float) -> str:
        pass

    @abstractmethod
    def tick(self) -> str:
        pass

    @abstractmethod
    def parse_message(self, str : str) -> str:
        pass
    
    @abstractmethod
    def parse_latency(self, str : str) -> Decimal | None:
        pass

    def run_timer_thread(self) -> None:
        timer(self, self.write_prio, 1)

    def run_writer_thread(self) -> None:
        if self.ocaml_proc is not None:
            writer(self, self.log_file)
        else:
            _print("writer", "Failed to start writer thread: no process specified")

    def run_reader_thread(self) -> None:
        if self.ocaml_proc is not None and self.mp is not None:
            reader(self)
        else:
            _print("reader", "Failed to start reader thread: no process or no cau_graph specified")

    """
    start all threads and the enforcer
    """
    def start_threads(self) -> None:
        cmd = self.command()

        print(' '.join(cmd))
        self.ocaml_proc    = Popen(cmd, stdin=PIPE, stdout=PIPE, stderr=STDOUT)

        self.timer_thread  = Thread(target=self.run_timer_thread)
        self.writer_thread = Thread(target=self.run_writer_thread)
        self.reader_thread = Thread(target=self.run_reader_thread)

        self.timer_thread.start()
        self.writer_thread.start()
        self.reader_thread.start()
    

class EnfPal(Enforcer):

    def __init__(self, exe : str, sig : str, formula : str, *args, **kwargs):
        super(EnfPal, self).__init__(*args, **kwargs)
        self.exe     : str = exe
        self.sig     : str = sig
        self.formula : str = formula

    def ts_bytes(self, stm : str, tsp : float | None = None, flag_q : bool = False) -> bytes:
        tsp = tsp if tsp is not None else time() * 1000
        tsp2 = str(int(tsp))
        if stm == '':
            return b'@' + tsp2.encode()
        elif flag_q:
            return b'@' + tsp2.encode() + b' ' + stm.encode() + b'?'
        else:
            return b'@' + tsp2.encode() + b' ' + str(stm).encode() + b';'
    
    def command(self):
        return [
            self.exe,
            '-sig',     self.sig,
            '-formula', self.formula,
        ]
    
    def parse_events(self, input_string : str) -> dict[str, set[tuple[str, ...]]]:
        event_pattern = r'(\w+)\(((?:[^()"]|"(?:[^"\\]|\\.)*")*)\)' #r'(\w+)\((.*?)\)'
        matches = re.findall(event_pattern, input_string)
        event_args: dict[str, set[tuple[str, ...]]] = {}
        for event_name, args in matches:
            arg_tuple = tuple(arg.strip() for arg in args.split(','))
            if event_name in event_args:
                event_args[event_name].add(arg_tuple)
            else:
                event_args[event_name] = {arg_tuple}
        return event_args
    
    def is_cau_line(self, input_string : str) -> bool:
        return "Cause: " in input_string
    
    def is_sup_line(self, input_string : str) -> bool:
        return "Suppress: " in input_string

    def is_last_line(self, input_string : str) -> bool:
        return input_string.strip().endswith("OK.")
    
    def is_tick_line(self, input_string : str) -> bool:
        return "tick" in input_string
    
    def is_latency_line(self, input_string : str) -> bool:
        return "LATENCY" in input_string
    
    def is_nothing_to_do_proactively_line(self, input_string : str) -> bool:
        return "nothing to do proactively" in input_string
    
    def is_proactive_command_line(self, input_string : str) -> bool:
        return 'proactively commands:' in input_string
    
    def is_skippable_line(self, input_string : str) -> bool:
        return "formula" in input_string
    
    def latency_line(self, tsp : float) -> str:
        return f"> LATENCY {int(time()*1000)} {tsp} <"
    
    def tick(self) -> str:
        return "tick()"
    
    def parse_message(self, msg : str) -> str:
        start_index = msg.find("[Enforcer]")
        if start_index != -1:
            msg = msg[start_index:]
        return msg
    
    def parse_latency(self, str : str) -> Decimal | None:
        lines = str.split('\n')
        latency_line = next((line for line in lines if self.is_latency_line(line)), None)
        if latency_line:
            clean = latency_line[1:-1]
        parts = clean.split()
        decimal1 = Decimal(parts[1])
        decimal2 = Decimal(parts[-1])
        return decimal2 - decimal1 if parts else None 
    

def _print(agent : str, msg : str) -> None:
    colors = {
        "black": "\033[30m",
        "red": "\033[31m",
        "green": "\033[32m",
        "yellow": "\033[33m",
        "blue": "\033[34m",
        "magenta": "\033[35m",
        "cyan": "\033[36m",
        "white": "\033[37m",
        "reset": "\033[0m",
    }
    color = {
        "writer":    "green",
        "reader":    "yellow",
        "timer" :    "blue",
        "proactive": "magenta",
    }.get(agent, "black")
    current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")
    agent = agent + (10 - len(agent)) * ' '
    formatted_msg = f"[{current_time}] [{agent}]: {msg}"
    color_code = colors.get(color.lower(), colors["reset"])
    print(f"{color_code}{formatted_msg}{colors['reset']}", flush=True)


"""
writer thread reads events from write_prio and writes statements to enforcer and read_queue
additionally, latency statements are sent to whyenf 
"""
def writer(enforcer : Enforcer, log_file : str | None) -> None:
    _print("writer", "Starting")
    while True:
        stm = b''
        event = enforcer.write_prio.get()
        tsp = event.tsp
        (flag, innerqueue, stm) = event.event_tuple
        enforcer.read_queue.put(TimedTuple(tsp, (flag, innerqueue, stm)))
        assert enforcer.ocaml_proc is not None
        if enforcer.ocaml_proc.poll() is None:
            try:
                if log_file is not None:
                    with open(log_file, 'a') as log:
                        log.write(stm.decode() + "\n")
                assert enforcer.ocaml_proc.stdin is not None
                enforcer.ocaml_proc.stdin.write(stm)
                enforcer.ocaml_proc.stdin.flush()
                #lat = enforcer.latency_line(tsp)
                #if not enforcer.is_tick_line(stm.decode()):
                #    enforcer.ocaml_proc.stdin.write(lat.encode())
                #    enforcer.ocaml_proc.stdin.flush()
                _print("writer", f"Sent to enforcer: {stm.decode()}")
            except Exception as e:
                _print("writer", f"Error: {e}")
    _print("writer", "Terminated")


"""
reader thread matches response of enforcer with statments from read_queue;
used to create a proactive thread or wake up worker thread
"""            
def reader(enforcer : Enforcer) -> None:
    _print("reader", "Starting")

    def getstm(proc, msg):
        while not (enforcer.is_last_line(msg) \
                   or enforcer.is_nothing_to_do_proactively_line(msg) \
                   or enforcer.is_tick_line(msg)):# \
                   #or enforcer.is_latency_line(msg)):
            curr = proc.stdout.readline()
            msg = msg + curr.decode()
        return msg

    assert enforcer.ocaml_proc is not None
    while enforcer.ocaml_proc.poll() is None: 
        try:
            assert enforcer.ocaml_proc.stdout is not None
            output = enforcer.ocaml_proc.stdout.readline()
            if output:
                msg = output.decode()
                msg = getstm(enforcer.ocaml_proc, msg)
                _print("reader", f"Received from enforcer: {msg[:-1]}")
                order_msg : str = ""
                if enforcer.is_skippable_line(msg):
                    event = enforcer.read_queue.get()
                #if enforcer.is_latency_line(msg):
                #    t = enforcer.parse_latency(msg)
                #    _print("reader", f"Enforcer response time: {t} ms")
                #    continue
                if not enforcer.read_queue.empty() and not enforcer.is_cau_line(msg):
                    event = enforcer.read_queue.get()
                    (flag, innerqueue, order_msg_bytes) = event.event_tuple
                    order_msg = order_msg_bytes.decode()
                if enforcer.is_tick_line(order_msg) and enforcer.is_nothing_to_do_proactively_line(msg):
                    continue
                else:
                    while enforcer.is_tick_line(order_msg) and not enforcer.read_queue.empty():
                        event = enforcer.read_queue.get()
                        (flag, innerqueue, order_msg_bytes) = event.event_tuple
                        order_msg = order_msg_bytes.decode()
                        flag.set()
                small_queue : Queue = Queue()
                msg = enforcer.parse_message(msg)
                small_queue.put(msg)
                innerqueue.put(small_queue)
                if enforcer.is_proactive_command_line(msg):
                    handle_proactive_commands(msg, enforcer)
                flag.set()
        except Exception as e:
            _print("reader", f"Error: {e}")
    assert enforcer.ocaml_proc.stdout is not None
    enforcer.ocaml_proc.stdout.close()

    _print("reader", "Terminated")


"""
timer thread providing timestamps to enforcer
"""
def timer(enforcer : Enforcer, order : PriorityQueue, unit : float = 1):
    _print("timer", "Starting")
    timer = enforcer.timer
    while True:
        with timer.current_time_lock:
            tsp = timer.current_time
            stm = enforcer.ts_bytes(enforcer.tick(), tsp)
            event = Event()
            _print("timer", f"tick({tsp})")
            order.put(TimedTuple(tsp, (event, Queue(), stm)))
        sleep(unit)
        timer.current_time += 1
    _print("timer", "Terminated")


"""Handle proactive commands by spawning a new thread and measure its performance"""
def handle_proactive_commands(msg : str, enforcer : Enforcer):
    start = time()
    proac_thread = Thread(target=spawn_proactive_thread, args=(msg, enforcer))
    proac_thread.start()
    proac_thread.join()
    end = time()
    _print("proactive", f'Terminated. Time thread spawned: {end - start}, current time {time()}')


"""
newly spawned proactive worker thread used to proactively cause events
"""
def spawn_proactive_thread(msg : str, enforcer : Enforcer) -> None:
    _print("proactive", f"Starting newly spawned proactive thread: {msg}")
    args = enforcer.parse_events(msg) 
    # print(f"proactive cmds {events} with args {args}")
    for name, arg in args.items():
        _print("proactive", f'Event to be proactively caused: {name} with arguments {arg}')
    event_names = tuple(set(args.keys()))
    assert enforcer.mp is not None
    max = max_element(enforcer.mp.cau_graph, event_names)
    _print("proactive", f'Max element: {max}')
    for h_key in max:
        handler = enforcer.mp.cau_event_map.get(h_key)
        if handler is None:
            _print("proactive", f"Failed to find a handler for {h_key}")
        else:
            # used for function composition in case events as a whole are not in the mapping 
            handler({k: v for (k, v) in args.items() if k in h_key})