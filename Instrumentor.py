class Instrument:
    def __init__(self, mapping):
        self.mp = mapping
        
    def __call__(self, target):
        def instr(x):
            print("under construction")
            return x
        
        for e in (dir(target) and self.mp):
            x = getattr(target, e)
            instr_x = instr(x)
            setattr(target, e, instr_x)
            
    