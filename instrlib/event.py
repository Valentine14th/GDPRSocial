"""
An event consists of a name and some potential arguments
"""
class Event:
    def __init__(self, name, *args, **kwargs):
        self.name = name
        self.args = args
        self.kwargs = kwargs      
    def get_num_args(self):
        return len(self.args)
    def get_num_kwargs(self):
        return len(self.kwargs)       
    def __str__(self):
        args = [arg if (not callable(arg)) 
                     else arg.__name__ for arg in self.args]
        args_str = ', '.join(map(str, args))
        kwargs_str = ', '.join([f'{k}={v}' for k, v in self.kwargs.items()])
        if kwargs_str and args_str:
            return f"{self.name}({args_str}, {kwargs_str})"
        elif kwargs_str and not args_str:
            return f"{self.name}({kwargs_str})"
        else:
            return f"{self.name}({args_str})"
    def __repr__(self):
        return self.__str__()

"""
returns event with a specified name and a list of events, 
with the specified functions applied to its arguments
"""
class Generic(Event):
    def __init__(self, name, *args, **kwargs):
        super().__init__(name, *args, **kwargs)
    def __call__(self, *args, **kwargs):
        list = [f(*args, **kwargs) for f in self.args]
        dic = {n:f(*args, **kwargs) for (n,f) in self.kwargs.items()}
        if len(list)==1:
            return [Event(self.name, *list[0], **dic)]
        return [Event(self.name, *list, **dic)]
                
"""returns Event with no arguments, only the name"""
class Simple(Generic):
    def __init__(self, name, *args, **kwargs):
        super().__init__(name, *args, **kwargs)
        
    def __call__(self, *args, **kwargs):
        return [Event(self.name)]
    
#returns all arguments (without target class)    
class Args(Generic):
    def __init__(self, name, *args, **kwargs):
        super().__init__(name, *args, **kwargs)
    def __call__(self, *args, **kwargs):
        if len(self.args) == 1:  
            return Event(self.name, **self.kwargs)
        return [Event(self.name, *args[1:], **kwargs)]

class InputEvent(Event):
    def __init__(self, name, *args, **kwargs):
        super().__init__(name, *args, **kwargs)
    
    def __call__(self, *args, **kwargs):
        return self.args[0](*args, **kwargs)
    