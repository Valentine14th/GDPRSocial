
import asyncio
from eventToFunc import *
class Instrument:
    def __init__(self, mapping, logger, supr_events, cause_events):
        self.mp = logger.mapping
        self.logger = logger
        self.supr_events = logger.supr_events
        self.cause_events =logger.cause_events
    # def init(self):
    #     tsk = asyncio.create_task(start_instrumentation())

    async def __call__(self, target):
        qualname = target.__qualname__
        
        async def instr(x):
            if callable(x):
                f = self.mp[(qualname,x.__name__)]
                return await self.decorate_function(x, f, target,  x.__name__)
            elif isinstance(x, property):
                f = self.mp[(qualname, x.fget.__name__)]
                return await self.decorate_property(x, f, target,  x.fget.__name__)
            else:
                print('attribute called')
            return x
        
        async def start_instrumentation():
            for expr in dir(target):
                if (target.__qualname__, expr) not in self.mp:
                    continue
                x = getattr(target, expr)
                instrumented_x = await instr(x)
                setattr(target, expr, instrumented_x)                
            for attr_name, attr_value in target.__dict__.items():
                if isinstance(attr_value, type):
                    decorated_cls = await Instrument(self.mp, self.logger, self.supr_events, self.cause_events)(attr_value)
                    setattr(target, attr_name, decorated_cls)

            self.overwrite_getattribute(target)
            self.overwrite_setattribute(target)
        await start_instrumentation()
        return target
    
    async def decorate_function(self, x, f, target, qualname):
        print('x in func is :' , x)
        print('f in func is: ', f ,' \n')
        async def wrapper(*args, **kwargs):
            cause_flag, supr_flag, cause_events, supr_events = await self.logger.log(f(*args, **kwargs), target, x(*args, **kwargs), qualname)
            print('event: ', f(*args, **kwargs))
            if supr_flag:
                print('supressing ' ,supr_events)
                handlers = max_element(graph, self.supr_events)
                for handler in handlers:
                    print('handler gives: ', supr_event_map.get(handler))
                return
                pass  # TODO: implement logic 
            if cause_flag:
                print('causing ' ,cause_events)
                handlers = max_element(graph, self.supr_events)
                for handler in handlers:
                    print(supr_event_map.get(handler))
                return
                pass  # TODO: implement logic 
            return  x(*args, **kwargs)
        return wrapper
    
    async def decorate_property(self, x, f, target, qualname):
        print('x is :' , x)
        print('f_get is: ', f)

        def getter_wrapper(*args, **kwargs):
            print('event getter:', f(*args, **kwargs))
            # await (self.logger.log(f(*args, **kwargs), target, x.fget(*args, **kwargs), qualname))
            # asyncio.create_task(self.logger.log(f(*args, **kwargs), target, x.fget(*args, **kwargs), qualname))
            return x.fget(*args, **kwargs)

        def setter_wrapper(*args, **kwargs):
            print('event setter:', f(*args, **kwargs))
            # await (self.logger.log(f(*args, **kwargs), target, x.fset(*args, **kwargs), qualname))
            # asyncio.create_task(self.logger.log(f(*args, **kwargs), target, x.fget(*args, **kwargs), qualname))
            return x.fset(*args, **kwargs)

        def delete_wrapper(*args, **kwargs):
            print('event deleter:', f(*args, **kwargs))
            # await (self.logger.log(f(*args, **kwargs), target, x.fdel(*args, **kwargs), qualname))
            # asyncio.create_task(self.logger.log(f(*args, **kwargs), target, x.fdel(*args, **kwargs), qualname))
            return x.fdel(*args, **kwargs)
        return property(fget=getter_wrapper, fset=setter_wrapper, fdel=delete_wrapper)

    def overwrite_getattribute(self, cls):
        def custom_getattribute(self, name):
            if name.startswith('_'):
                return super(cls, self).__getattribute__(name)
            if hasattr(cls, name) and not isinstance(getattr(cls, name), property) and not callable(getattr(cls, name)):
                print(f"Custom __getattribute__ called for attribute '{name}'")
                # asyncio.create_task(self.logger.logattr(name, self))  # Ensure this coroutine is awaited
            return super(cls, self).__getattribute__(name)

        cls.__getattribute__ = custom_getattribute

    def overwrite_setattribute(self, cls):
        def custom_setattribute(self, name, val=()):
            if name.startswith('_'):
                return super(cls, self).__setattr__(name, val)
            if hasattr(cls, name) and not isinstance(getattr(cls, name), property) and not callable(getattr(cls, name)):
                print(f"Custom __setattribute__ called for attribute '{name}'")
                # asyncio.create_task(self.logger.logattr(name))  # Ensure this coroutine is awaited
            return super(cls, self).__setattr__(name, val)

        cls.__setattr__ = custom_setattribute
