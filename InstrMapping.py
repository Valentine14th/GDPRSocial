from instrlib.instrumentor import Instrument

class InstrMapping:
    
    def __init__(self, mapping=None):
        self.mapping = {}
        if isinstance(mapping, dict):
            for ((qualname, argname), f) in mapping.items():
                #print((qualname, argname), f)
                self.populate(qualname, argname, f)
    
    def populate(self, qualname, argname, f):
        self.mapping[(qualname, argname)] = f
    
    def __getitem__(self, key):
        return self.mapping[key]

    def __iter__(self):
        return iter(self.mapping)
    
