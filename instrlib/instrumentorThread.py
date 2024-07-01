import functools

import concurrent.futures
import threading
from eventToFunc import *
from enforcerRW import *
import time 


'''
allow instrumentor to instrument upon creation of class and deletion of class
'''
pool = concurrent.futures.ThreadPoolExecutor()

class Instrument:
    def __init__(self, mapping, logger, supr_events, cause_events):
        self.mp = logger.mapping
        self.logger = logger
        self.supr_events = logger.supr_events
        self.cause_events =logger.cause_events
        self.lock = threading.Lock()  # Lock for thread safety

    def __call__(self, target):
        qualname = target.__qualname__
        """
        x: to be decorated action, 
        f: function applied for event args
        """
        def instr(x):
            if callable(x):
                f = self.mp[(qualname,x.__name__)]
                return self.decorate_function(x, f, target,  x.__name__)
            elif isinstance(x, property):
                # f = self.mp[(qualname, x.fget.__name__)]
                return self.decorate_property(x, target,  x.fget.__name__)
            else:
                print('attribute called')
            return x
        
        for expr in dir(target):
            if (target.__qualname__, expr) not in self.mp:
                continue
            x = getattr(target, expr)
            instrumented_x = instr(x)
            setattr(target, expr, instrumented_x)                
        for attr_name, attr_value in target.__dict__.items():
            if isinstance(attr_value, type):
                decorated_cls = Instrument(self.mp, self.logger, self.supr_events, self.cause_events)(attr_value)
                setattr(target, attr_name, decorated_cls)

        self.overwrite_getattribute(self, target)
        self.overwrite_setattribute(target, self.logger)
        return target
    
    def decorate_function(self, x, f, target, qualname):
        print('x in func is :' , x)
        print('f in func is: ', f ,' \n')
        def wrapper(*args, **kwargs):
            if f in self.logger.obs:
                x(*args, **kwargs)
                cause_flag, supr_flag, cause_events, supr_events = self.checkRoundTripTime(x, f, qualname, 1, *args, **kwargs)
                if supr_flag:
                    raise Exception(f"event {f(*args, **kwargs)} was marked as observable, however a suppression was returned")
                if cause_flag:
                    print('causing ' ,cause_events)
                    handlers = max_element(graph, self.supr_events)
                    for handler in handlers:
                        extracted_args = ','.join(handler) if isinstance(handler, tuple) else handler
                        print(supr_event_map.get(handler)(self.logger.cause_enc.get(extracted_args)))
                    return
            cause_flag, supr_flag, cause_events, supr_events = self.checkRoundTripTime(x, f, qualname, 1,  target.__qualname__, False,*args, **kwargs)
            print('event: ', f(*args, **kwargs))
            # all_args = {event.args for event in f(*args, **kwargs)}
            if supr_flag:
                print('supressing ' ,supr_events)
                handlers = max_element(graph, self.supr_events)
                for handler in handlers:
                    extracted_args = ','.join(handler) if isinstance(handler, tuple) else handler
                    print('handler gives: ', supr_event_map.get(handler)(self.logger.supr_enc.get(extracted_args)))
                return
            if cause_flag:
                print('causing ' ,cause_events)
                handlers = max_element(graph, self.supr_events)
                for handler in handlers:
                    extracted_args = ','.join(handler) if isinstance(handler, tuple) else handler
                    print(supr_event_map.get(handler)(self.logger.cause_enc.get(extracted_args)))
                return
            return x(*args, **kwargs)
        return wrapper
    
    def decorate_property(self, x, target, qualname):
        print('x is :' , x)
        # print('f_get is: ', f)
        def getter_wrapper(*args, **kwargs):
            f = self.mp[target.__qualname__, qualname, 'read']
            print('event getter:', f(*args, **kwargs))
            cause_flag, supr_flag, cause_events, supr_events = self.checkRoundTripTime(x, f, qualname, 1,target.__qualname__, False, *args, **kwargs)
            # event = threading.Event()
            # cause_flag, supr_flag, cause_events, supr_events = (self.logger.log(f(*args, **kwargs), qualname))
            # event.wait() 
            res = self.check_supr_or_cause(cause_flag, supr_flag, cause_events, supr_events, x.fget(*args, **kwargs))
            print('result prop get', res)
            return x.fget(*args, **kwargs)
        
        def setter_wrapper(*args, **kwargs):
            f = self.mp[target.__qualname__, qualname, 'write']

            print('event setter:', f(*args, **kwargs))
            def async_wrapper():
                cause_flag, supr_flag, cause_events, supr_events = self.checkRoundTripTime(x, f, qualname, 1, target.__qualname__, False, *args, **kwargs)
                res = self.check_supr_or_cause(cause_flag, supr_flag, cause_events, supr_events, x.fset(*args, **kwargs))
                print('result prop set', res)
                return res
            # tsk.add_done_callback(finish)
            res = async_wrapper()
            return x.fset(*args, **kwargs)

        def delete_wrapper(*args, **kwargs):
            f = self.mp[target.__qualname__, qualname, 'delete']
            print('event deleter:', f(*args, **kwargs))
            cause_flag, supr_flag, cause_events, supr_events = self.checkRoundTripTime(x, f, qualname, 1, target.__qualname__, False,*args, **kwargs)
            res = self.check_supr_or_cause(cause_flag, supr_flag, cause_events, supr_events, x.fdel(*args, **kwargs))
            # tsk.add_done_callback(finish)
            return x.fdel(*args, **kwargs)
        return property(fget=getter_wrapper, fset=setter_wrapper, fdel=delete_wrapper)

    """
    self:instance 
    """
    def overwrite_getattribute(self, instr, cls):
        original_getattribute = cls.__getattribute__
        def custom_getattribute(self, name):
            if name.startswith('_'): # prevent name mangeling (properties and subclasses)
                    return super(cls, self).__getattribute__(name)
            if hasattr(cls, name) and not isinstance(getattr(cls, name), property) and not callable(getattr(cls, name)):
                qualname = cls.__qualname__
                if (qualname, name, 'read') in instr.logger.mapping:
                    print(f"Custom __getattribute__ called for attribute '{name}'")
                    f = instr.logger.mapping[(qualname, name, 'read')]
                    cause_flag, supr_flag, cause_events, supr_events = instr.checkRoundTripTimeAttr(instr, f, qualname, name, 1)
                    res = instr.check_supr_or_cause(cause_flag, supr_flag, cause_events, supr_events, original_getattribute(self, name))
                    print('resulting', res)
                    return res
                # Check for whether property and function: if yes just return 
                # Else check for in mapping if yes: return log, later getattr
            return super(cls, self).__getattribute__(name)  # Use object.__getattribute__ to avoid potential infinite recursion
        cls.__getattribute__ = custom_getattribute
              
    #logic to override __setattribute__
    def overwrite_setattribute(self, instr, cls):
        original_getattribute = cls.__getattribute__
        def custom_setattribute(self, name, val=()):
            if name.startswith('_'): # prevent name mangeling (properties and subclasses)
                return super(cls, self).__setattr__(name, val)
            if hasattr(cls, name) and not isinstance(getattr(cls, name), property) and not callable(getattr(cls, name)):
                qualname = cls.__qualname__
                if (qualname, name, 'write') in instr.logger.mapping:
                    print(f"Custom __getattribute__ called for attribute '{name}'")
                    f = instr.logger.mapping[(qualname,name, 'write')]
                    cause_flag, supr_flag, cause_events, supr_events = instr.checkRoundTripTimeAttr(instr, f, qualname, name, 1)
                    res = instr.check_supr_or_cause(cause_flag, supr_flag, cause_events, supr_events, original_getattribute(self, name))
                    print('resulting', res)
                    return res
            return super(cls, self).__setattr__(name, val)                
        cls.__setattr__ = custom_setattribute

    def check_supr_or_cause(self, cause_flag, supr_flag, cause_events, supr_events, orig):
        if supr_flag:
            print('supressing ' ,supr_events)
            handlers = max_element(graph, self.supr_events)
            for handler in handlers:
                extracted_args = ','.join(handler) if isinstance(handler, tuple) else handler
                print('handler gives: ', supr_event_map.get(handler)(self.logger.supr_enc.get(extracted_args)))
            return
        if cause_flag:
            print('causing ' ,cause_events)
            handlers = max_element(graph, self.supr_events)
            for handler in handlers:
                extracted_args = ','.join(handler) if isinstance(handler, tuple) else handler
                print(supr_event_map.get(handler)(self.logger.cause_enc.get(extracted_args)))
            return
        return orig
    
    def checkRoundTripTime(self, x, f, qualname, eps, cls_name, flag_q = False, *args, **kwargs):
        start = time.time()
        event = threading.Event()
        cause_flag, supr_flag, cause_events, supr_events = self.logger.log(f(cls_name, *args, **kwargs), qualname, event, flag_q)
        event.wait()
        end = time.time()
        print(f"time passed {end-start}" )
        if (end-start > eps):
            print(f"consider increasing the time unit, thr roundtrip time is more than {eps} currently")
        return cause_flag, supr_flag, cause_events, supr_events
    
    def checkRoundTripTimeAttr(self, instr, f, cls_name, name, eps, flag_q = False):
        start = time.time()
        event = threading.Event()
        # before: 
        # cause_flag, supr_flag, cause_events, supr_events = instr.logger.logattr(instr.logger, f(name), name, self, event, flag_q)
        cause_flag, supr_flag, cause_events, supr_events = instr.logger.logattr(instr.logger, f(self, cls_name, name), name, self, event, flag_q)
        event.wait()
        end = time.time()
        print(f"time passed {end-start}" )
        if (end-start > eps):
            print(f"consider increasing the time unit, thr roundtrip time is more than {eps} currently")
        return cause_flag, supr_flag, cause_events, supr_events
    
# TODO: 
#     append ? in statement for function check with signature class, attribute , read/write 

    def check_attr(self, cls_name, attr_name, action):
        if action == 'read' or action == 'write':
            f = self.logger.mapping[(cls_name, attr_name, action)]
            cause_flag, supr_flag, cause_events, supr_events = self.checkRoundTripTimeAttr(self, f, attr_name, 1, True)
            return not cause_flag and not supr_flag
        else:
            raise Exception(f"only read/write argument allowed for action,please specify action to \"read\" if you want to read the attribute, else to \"write\" if you want to write to the attribute")
    
    def check_func_top_level(self, cls_name, func_name, *args, **kwargs):
        f = self.logger.mapping[(cls_name, func_name)]
        cause_flag, supr_flag, cause_events, supr_events = self.checkRoundTripTime(self, cls_name, f, cls_name, 1, True, *args, **kwargs)
        return not cause_flag and not supr_flag

