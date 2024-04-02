class Event:
    def __init__(self, name, args=[], kwargs = {}):
        self.name = name
        self.args = args
        self.kwargs = kwargs
    
    def __call__(self, *args, **kwargs):
        return f"{self.name}({', '.join(list(map(str, self.args)))})"
        
    def __str__(self):
        return f"{self.name}({', '.join(list(map(str, self.args)))})"

class Simple:
    def __init__(self, name, args=[], kwargs = {}):
        self.name = name
        self.args = args
        self.kwargs = kwargs
        
    def __call__(self, *args, **kw):
        return Event(self.name)

    def with_args(self, *args, **kwargs):
        return Event(self.name, args)
    
    def with_kargs(self, *args, **kwargs):
        return Event(self.name, args, kwargs)
    
    def filter_args(self, func, *args):
        filtered = [arg for arg in args if func(arg)]
        return Event(self.name, filtered)
    
    def filter_kargs(self, func, *args,  **kwargs):
        filtered = {key: value for key, value in kwargs.items() if func(key)}
        return Event(self.name, filtered)
    
    def map_args(self, func, *args):
        mapped = [func(arg) for arg in args]
        return Event(self.name, mapped)
# add variant of printign (add args, kw etc.)
# filter args,kw (only parts printed)
