import time
class EnforcerRW:
    def __init__(self, enforcer):
        self.enforcer = enforcer
    def read(self):
        pass
    def write(self):
        pass

class WhyEnfRW(EnforcerRW):
    def __init__(self, enforcer):
        super().__init__(enforcer)
    def read(self, stm):
        print(stm)
    def write(self, stm, tsp = None, flag_q=False):
        if tsp==None:
            tsp = str(int(time.time()*1000))
        if stm=='':
            return b'@' + tsp.encode()
        if flag_q:
            return b'@' + str(tsp).encode() + b' ' + stm.encode() + b'?'
        return b'@' + str(tsp).encode() + b' ' + stm.encode()
class TimedEvent:
    def __init__(self, timestamp, event_tuple):
        self.tsp = timestamp
        self.event_tuple = event_tuple  # (tsp, asyncio.Queue(), stm)

    def __lt__(self, other):
        return self.tsp < other.tsp
    # def __iter__(self):
    #     yield self.tsp
    #     yield self.event_tuple
    
    
import sys
import threading

# print_lock = threading.Lock()

# def safe_print(*args, **kwargs):
#     with print_lock:
#         print(*args, **kwargs)

# sys.stdout.write = safe_print