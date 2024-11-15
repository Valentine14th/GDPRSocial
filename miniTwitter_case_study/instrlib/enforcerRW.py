import time
class EnforcerRW:
    def __init__(self, enforcer):
        self.enforcer = enforcer

class WhyEnfRW(EnforcerRW):
    def __init__(self, enforcer):
        super().__init__(enforcer)
    
    def write(self, stm, tsp = None, flag_q=False):
        if tsp==None:
            tsp = str(int(time.time()*1000))
        if stm=='':
            return b'@' + tsp.encode()
        if flag_q:
            return b'@' + str(tsp).encode() + b' ' + stm.encode() + b'?'
        return b'@' + str(tsp).encode() + b' ' + str(stm).encode() + b';'
    