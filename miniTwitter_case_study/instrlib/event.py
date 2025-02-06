"""
An event consists of a name and some potential arguments
"""
from typing import Any, Callable

class Event:

    def __init__(self, name : str, *args : Any):
        self.name : str             = name
        self.args : tuple[Any, ...] = args

    def get_num_args(self) -> int:
        return len(self.args)
    
    def format(self, s : Any) -> str:
        s = str(s)
        if not s.isnumeric():
            return '"' + s.replace('"', '\\"') + '"'
        else:
            return s
        
    def __str__(self) -> str:
        args = [arg if not callable(arg) else arg.__name__ for arg in self.args]
        args_str = ', '.join(map(self.format, args))
        return f"{self.name}({args_str})"
        
    def __repr__(self) -> str:
        return self.__str__()

"""
returns event with a specified name and a list of events, 
with the specified functions applied to its arguments
"""
class Generic(Event):

    def __init__(self, name : str, *args : Callable[..., Any]):
        super().__init__(name, *args)

    def __call__(self, *args : list[Any]) -> list[Event]:
        list = [f(*args) for f in self.args]
        return [Event(self.name, *list)]
                
"""returns Event with no arguments, only the name"""
class Simple(Generic):

    def __init__(self, name : str):
        super().__init__(name)
        
    def __call__(self, *args : Any) -> list[Event]:
        return [Event(self.name)]

class Functional(Event):

    def __init__(self, name : str, f : Callable[..., list[Event]]):
        super().__init__(name, f)
    
    def __call__(self, *args : Any, **kwargs : Any) -> list[Event]:
        return self.args[0](*args, **kwargs)
    
class TimedTuple:

    def __init__(self, tsp : float, event_tuple : tuple[Any, ...], expects_response : bool = True):
        self.tsp              = tsp
        self.event_tuple      = event_tuple
        self.expects_response = expects_response

    def __lt__(self, other : "TimedTuple") -> bool:
        return self.tsp < other.tsp