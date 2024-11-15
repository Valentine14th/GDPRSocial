
import threading
from instrlib.event_to_func import max_element, graph_sup, graph_cau
from instrlib.enforcerRW import *
from instrlib.global_vars import globals
import time 

class Instrument:
    def __init__(self, logger, supr_events = None, cause_events = None):
        self.mp = logger.mapping
        self.logger = logger
        self.supr_events = [] if supr_events is None else supr_events
        self.cause_events = [] if cause_events is None else supr_events

    def __call__(self, target):
        if isinstance(target, type):
            self.overwrite_getattribute(self, target)
            self.overwrite_setattribute(self, target)
            return self.instrument_cls(target)
    
    def instrument_cls(self, target):
        qualname = target.__qualname__
        """
        x: to be decorated action, 
        f: function(s) applied onto event args
        """
        def instr(x):
            if callable(x):
                f = self.mp[(qualname,x.__name__)]
                return self.decorate_function(x, f, target,  x.__name__)
            elif isinstance(x, property):
                return self.decorate_property(x, target,  x.fget.__name__)
            return x
        
        for expr in dir(target):
            if (target.__qualname__, expr) not in self.mp:
                continue
            x = getattr(target, expr)
            if not hasattr(target, '_is_decorated'):
                instrumented_x = instr(x)
            setattr(target, expr, instrumented_x) 
            setattr(target, '_is_decorated', True)
               
        for attr_name, attr_value in target.__dict__.items():
            if isinstance(attr_value, type): #decoration of subclasses
                decorated_cls = Instrument(self.logger, self.supr_events, self.cause_events)(attr_value)
                setattr(target, attr_name, decorated_cls)
        
        return target
    
    def decorate_function(self, x, f, target, qualname):
        def wrapper(inst, *args, **kwargs):
            events = f(*args, **kwargs)
            cause_flag, supr_flag, cause_events, supr_events = self.check_round_trip_time(events, qualname, 1,  target.__qualname__, False, *args, **kwargs)
            if cause_flag:
                return self.invoke_handler(graph_cau, cause_events, self.logger.cause_enc, globals.cause_event_map, x(inst, *args, **kwargs))
            if supr_flag:
                return self.invoke_handler(graph_sup, supr_events, self.logger.supr_enc, globals.supr_event_map, x(inst, *args, **kwargs))
            return x(inst, *args, **kwargs)
        return wrapper
    
    def decorate_property(self, x, target, qualname):
        def getter_wrapper(*args, **kwargs):
            f = self.mp[target.__qualname__, qualname, 'read']
            events = f(*args, **kwargs)
            cause_flag, supr_flag, cause_events, supr_events = self.check_round_trip_time(events, qualname, 1,target.__qualname__, False, *args, **kwargs)
            return x.fget(*args, **kwargs)
        def setter_wrapper(*args, **kwargs):
            f = self.mp[target.__qualname__, qualname, 'write']
            events = f(*args, **kwargs)
            cause_flag, supr_flag, cause_events, supr_events = self.check_round_trip_time(events, qualname, 1, target.__qualname__, False, *args, **kwargs)
            return x.fset(*args, **kwargs)
        def delete_wrapper(*args, **kwargs):
            f = self.mp[target.__qualname__, qualname, 'delete']
            events = f(*args, **kwargs)
            print('event deleter:', f(*args, **kwargs))
            cause_flag, supr_flag, cause_events, supr_events = self.check_round_trip_time(events, qualname, 1, target.__qualname__, False,*args, **kwargs)
            return x.fdel(*args, **kwargs)
        return property(fget=getter_wrapper, fset=setter_wrapper, fdel=delete_wrapper)
   
    def overwrite_getattribute(self, instr, cls):
        def custom_getattribute(self, name):
            if name.startswith('_'):
                return object.__getattribute__(self, name)
            if hasattr(cls, name) and not isinstance(getattr(cls, name), property) and not callable(getattr(cls, name)):
                qualname = cls.__qualname__
                if (qualname, name, 'read') in instr.logger.mapping:
                    # print(f"Custom __getattribute__ called for attribute '{name}'")
                    f = instr.logger.mapping[(qualname, name, 'read')]
                    events = f(qualname, name)
                    cause_flag, supr_flag, cause_events, supr_events = instr.check_round_trip_time_attr(instr, events, 'read', name, 1)
            return object.__getattribute__(self, name)
        cls.__getattribute__ = custom_getattribute
              
    def overwrite_setattribute(self, instr, cls):
        def custom_setattribute(self, name, val):
            if name.startswith('_') :
                return object.__setattr__(self, name, val) 
            if hasattr(cls, name) and not isinstance(getattr(cls, name), property) and not callable(getattr(cls, name)):
                qualname = cls.__qualname__
                if (qualname, name, 'write') in instr.logger.mapping:
                    # print(f"Custom __setattribute__ called for attribute '{name}'")
                    f = instr.logger.mapping[(qualname, name, 'write')]
                    events = f(qualname, name)
                    cause_flag, supr_flag, cause_events, supr_events = instr.check_round_trip_time_attr(self, events, qualname, name, 1, val)
            return object.__setattr__(self, name, val)              
        cls.__setattr__ = custom_setattribute
    
    def check_round_trip_time(self, events, qualname, eps, cls_name, flag_q = False, *args, **kwargs):
        start = time.time()
        event = threading.Event()
        cause_flag, supr_flag, cause_events, supr_events = self.logger.log(events, qualname, event, flag_q)
        event.wait()
        end = time.time()
        print(f"time passed {end-start} for func {qualname}, current time {time.time()}" )
        if (end-start > eps):
            print(f"consider increasing the time unit, thr roundtrip time is more than {eps} currently")
        return cause_flag, supr_flag, cause_events, supr_events
    
    def check_round_trip_time_attr(self, instr, events, event_name, cls_name, eps, val=(), flag_q = False):
        start = time.time()
        event = threading.Event()
        cause_flag, supr_flag, cause_events, supr_events = instr.logger.log(events, event_name, event, flag_q)
        event.wait()
        end = time.time()
        print(f"time passed {end-start}for attr {cls_name} with start {start}, current time {time.time()}" )
        if (end-start > eps):
            print(f"consider increasing the time unit, the roundtrip time is more than {eps} currently")
        return cause_flag, supr_flag, cause_events, supr_events
    
    def invoke_handler(self, graph, event_names, event_args, mp, orig, *args, **kwargs):
        max = max_element(graph, event_names)
        response = None 
        for el in max:
            response = "" if None else response # for function composition of handlers
            handler = mp.get(el)
            response = handler(orig, event_args, response, *args, **kwargs)
        return response 
    
    """
    queries enforcer's decision and returns true if any reactive or proactive command was returned
    TODO: integrate with rest of system
    """
    def check_func_top_level(self, events, cls_name, func_name, *args, **kwargs):
        cause_flag, supr_flag, cause_events, supr_events = self.check_round_trip_time(events, cls_name, 1, True, *args, **kwargs)
        return not cause_flag and not supr_flag

        