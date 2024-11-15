
class InstrMapping:
    def __init__(self, mapping=None):
        self.mapping = {}
        if isinstance(mapping, dict):
            for ((qualname, *argname), f) in mapping.items():
                self.populate((qualname, *argname), f)
    
    def populate(self, tuple, f):
        self.mapping[tuple] = f
    
    def __getitem__(self, key):
        if key not in self.mapping:
            Exception(f'key {key} is not in InstrMapping')
        return self.mapping[key]

    def __iter__(self):
        return iter(self.mapping)
    
