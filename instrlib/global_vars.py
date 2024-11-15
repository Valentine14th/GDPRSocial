import queue
import threading
from instrlib.timer import Timer

class GlobalVars:
    _instance = None
    def __init__(self):
        self.timer_thread = None
        self.writer_thread = None
        self.reader_thread = None
        self.django = None
        self.logger = None
        self.supr_event_map = None
        self.cause_event_map = None
        
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(GlobalVars, cls).__new__(cls)
            cls._instance.write_prio = queue.PriorityQueue()
            cls._instance.timer = Timer()
            cls._instance.termination_flag = threading.Event()
            cls._instance.read_queue = queue.Queue()
            cls._instance.ocaml_proc = None  # This will be set later
        return cls._instance

globals = GlobalVars()
