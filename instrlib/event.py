from typing import Any


class Event:
    #kwargs not needed
    def __init__(self, name, *args, **kwargs):
        self.name = name
        self.args = args
        self.kwargs = kwargs
        
    def __str__(self):
        self.args = [arg for arg in self.args if not callable(arg) and not isinstance(arg, type(lambda: None))]
        args_str = ', '.join(map(str, self.args))
        kwargs_str = ', '.join([f'{k}={v}' for k, v in self.kwargs.items()])
        if kwargs_str and args_str:
            return f"{self.name}({args_str}, {kwargs_str})"
        elif kwargs_str and not args_str:
            return f"{self.name}({kwargs_str})"
        else:
            return f"{self.name}({args_str})"
        # return f"{self.name}({', '.join(list(map(str, self.args)))})"

    def __iter__(self):
        #return iter([self.name])
        yield self.name            
    # should return logger class: 


class Generic(Event):
    
    def __init__(self, name, *args, **kwargs):
        super().__init__(name, *args, **kwargs)
    
    def get_num_args(self):
        return len(self.args)
    
    def get_num_kargs(self):
        return len(self.kwargs)
    
    #apply every function 
    #args are diff than init 
    def __call__(self, name, *args, **kwargs):
        #return Event(self.name)
        return Event(self.name, [f(args, kwargs) for f in self.args], {n:f(args,kwargs) for (n,f) in self.kwargs.items()})
                
''' differnet version for call '''
class Simple(Generic):
    def __init__(self, name, *args, **kwargs):
        super().__init__(name, *args, **kwargs)
        
    def __call__(self, name, *args, **kwargs):
        #return Event(self.name)
        return Event(self.name)
    
class Args(Generic):
    def __init__(self, name, *args, **kwargs):
        super().__init__(name, *args, **kwargs)
    def __call__(self, name, *args, **kwargs):
        if len(self.args) == 1:  
            if self.kwargs:  
                return Event(self.name, self.args[0], **self.kwargs)
            else:
                return Event(self.name, self.args[0])
        return Event(self.name, self.args, **self.kwargs)
    
    
class MapArgs(Event): 
    def __init__(self, name, func, *args, **kwargs):
        super().__init__(name, *args, **kwargs)
        self.func = func
    def __call__(self, name,  *args, **kwargs):
        mapped = [self.func(arg) for arg in self.args]
        return Event(self.name, self.func, *mapped, **self.kwargs)

# filter on args and maybe keys
class FilterArgs(Event):
    def __init__(self, name, func, *args, **kwargs):
        super().__init__(name, *args, **kwargs)
        self.func = func 
    def __call__(self, name, *args, **kwargs):
        filter_arg = [arg for arg in self.args if self.func(arg)]
        filter_kwarg = {key: value for key, value in self.kwargs.items() if self.func(value)}
        return Event(self.name, self.func, *filter_arg, **filter_kwarg)      
   
   