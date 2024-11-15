import threading
from instrlib.enforcerRW import WhyEnfRW

class Timer:
    def __init__(self):
        self.current_time = 0
        self.current_time_lock = threading.Lock()
        self.timerflag = threading.Event()
        self.enf = WhyEnfRW('WhyEnf')
