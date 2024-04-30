#event to function mappping 
from typing import Any
from foo import Foo


class Func:
    def __init__(self, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs
    def __call__(self, orig, *args, **kwargs):
        return orig(args)
       
    def __str__(self):
        # return f'{self.args}'
        args = [arg if (not callable(arg)) 
                     else arg.__name__ for arg in self.args]
        args_str = ', '.join(map(str, args))
        kwargs_str = ', '.join([f'{k}={v}' for k, v in self.kwargs.items()])
        if kwargs_str and args_str:
            return f"({args_str}, {kwargs_str})"
        elif kwargs_str and not args_str:
            return f"({kwargs_str})"
        else:
            return f"the following function was called: {args_str}"

class Ignore(Func):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    def __call__(self, *args, **kwargs):
        return
class CallOther(Func):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    def __call__(self, orig, *args, **kwargs):
        return args
    
    
class ReverseMapping:
    def __init__(self):
        self.cause_event = {}
        self.supr_event= {}
    
    def create_cause(self):
        self.cause_event = {
            ('p(0)'): Func(Foo().func())
        }
        return self.cause_event
        
    def get_cause(self):
        return self.cause_event
        
    def create_supr(self):
        self.supr_event = {
            ('use(ACCOUNT, 14a-178, 14a-178)'):Func(Foo().func()),
            ('use(ACCOUNT, 14a-211, 14a-211)'):Ignore()
            # ('p(0)'): Func(Foo().SubclassFoo.func2())
        }
    def get_surp(self):
        return self.supr_event
    

   