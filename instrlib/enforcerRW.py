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
    def write(self, stm, tsp = None):
        if tsp==None:
            tsp = str(int(time.time()*1000))
        if stm=='':
            return b'@' + tsp.encode()
        return b'@' + str(tsp).encode() + b' ' + stm.encode()
