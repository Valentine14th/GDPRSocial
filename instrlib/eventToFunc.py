#event to function mappping 
from typing import Any
from foo import Foo

'''
reverse mapping of parametrized events to things to do (function)
system returns prevent something or call something
for reactive: surpress or cause 
supresabble events have flag: continue regular execution or not 
after getting ouput from whyenf, get surpessed events, 
    call new mapping and get new function from it, 
    call new funtion and pass self as parameter to new function
    decide whether to call function again or not again
--37:21
standard reactions: do nothing 
                    call everything
                    as soon as smth supressed -> call other function
                    call function with diff args 
--> 2 mapppings: subset of surpressed events to function (1) to call
                    supressable events that have a reaction vs surpressable events that have reaction as well as prevent 
                function should have at least original function that is instrumented as parameter that was supposed to be called (be passed original function)
                subset causeable events to function to call: create function that needs to, used for proactive thread too 
                proactive only gets causable events
(synchronize on proactive and application(reactive) thread: STM for python)

instrument ORM classes on top of Django

'''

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
            return f"{args_str}"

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
            # ('p(0)'): Func(Foo().SubclassFoo.func2())
        }
    def get_surp(self):
        return self.supr_event
    

   