import functools

import asyncio, concurrent.futures
from eventToFunc import *
pool = concurrent.futures.ThreadPoolExecutor()

class Instrument:
    def __init__(self, mapping, logger, supr_events, cause_events, loop):
        self.mp = logger.mapping
        self.logger = logger
        self.supr_events = logger.supr_events
        self.cause_events =logger.cause_events
        self.loop = loop
    # def init(self):
    #     tsk = asyncio.create_task(start_instrumentation())

    def __call__(self, target):
        qualname = target.__qualname__
        
        def instr(x):
            if callable(x):
                f = self.mp[(qualname,x.__name__)]
                return self.decorate_function(x, f, target,  x.__name__)
            elif isinstance(x, property):
                f = self.mp[(qualname, x.fget.__name__)]
                return self.decorate_property(x, f, target,  x.fget.__name__)
            else:
                print('attribute called')
            return x
        
        def start_instrumentation():
            for expr in dir(target):
                if (target.__qualname__, expr) not in self.mp:
                    continue
                x = getattr(target, expr)
                instrumented_x = instr(x)
                setattr(target, expr, instrumented_x)                
            for attr_name, attr_value in target.__dict__.items():
                if isinstance(attr_value, type):
                    decorated_cls = Instrument(self.mp, self.logger, self.supr_events, self.cause_events, self.loop)(attr_value)
                    setattr(target, attr_name, decorated_cls)

            self.overwrite_getattribute(target, self.logger, self.loop)
            self.overwrite_setattribute(target, self.logger)
        start_instrumentation()
        return target
    
    def decorate_function(self, x, f, target, qualname):
        print('x in func is :' , x)
        print('f in func is: ', f ,' \n')
        async def wrapper(*args, **kwargs):
            cause_flag, supr_flag, cause_events, supr_events = await self.logger.log(f(*args, **kwargs), target, x(*args, **kwargs), qualname)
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
    
    def decorate_property(self, x, f, target, qualname):
        print('x is :' , x)
        print('f_get is: ', f)

        def getter_wrapper(*args, **kwargs):
            print('event getter:', f(*args, **kwargs))
            async def async_wrapper():
                task = await (self.logger.log(f(*args, **kwargs), target, x.fget(*args, **kwargs), qualname))
                return x.fget(*args, **kwargs)
            # def curr(async_func):
            #     @functools.wraps(async_func)
            #     def wrapper(*args, **kwargs):
            #         res = async_func(*args, **kwargs)
            #         if asyncio.iscoroutine(res):
            #             return asyncio.get_event_loop().run_until_complete(res)
            #         return res
            #     return wrapper
            # return (async_wrapper)
            tsk = asyncio.create_task(async_wrapper())
            tsk.add_done_callback(
                lambda t: print(f''))
            # result = pool.submit(asyncio.run, async_wrapper()).result()
            # loop = asyncio.get_event_loop()
            # task = asyncio.run_coroutine_threadsafe(result, loop).result()
            # asyncio.create_task(self.logger.log(f(*args, **kwargs), target, x.fget(*args, **kwargs), qualname))
            return x.fget(*args, **kwargs)
        
        def setter_wrapper(*args, **kwargs):
            print('event setter:', f(*args, **kwargs))
            # async def async_wrapper():
            #     await (self.logger.log(f(*args, **kwargs), target, x.fget(*args, **kwargs), qualname))
            # result = pool.submit(asyncio.run, async_wrapper()).result()
            # asyncio.create_task(self.logger.log(f(*args, **kwargs), target, x.fget(*args, **kwargs), qualname))
            return x.fset(*args, **kwargs)

        def delete_wrapper(*args, **kwargs):
            print('event deleter:', f(*args, **kwargs))
            # async def async_wrapper():
            #     await (self.logger.log(f(*args, **kwargs), target, x.fget(*args, **kwargs), qualname))
            # result = pool.submit(asyncio.run, async_wrapper()).result()
            return x.fdel(*args, **kwargs)
        return property(fget=getter_wrapper, fset=setter_wrapper, fdel=delete_wrapper)

    def overwrite_getattribute(self, cls, logger, loop):
        def custom_getattribute(self, name):
            async def wrapper(): 
                if name.startswith('_'):
                    return super(cls, self).__getattribute__(name)
                if hasattr(cls, name) and not isinstance(getattr(cls, name), property) and not callable(getattr(cls, name)):
                    print(f"Custom __getattribute__ called for attribute '{name}'")
                    await logger.logattr(logger, name, self, loop)
                    # asyncio.create_task(wrapper)  # Ensure this coroutine is awaited
                return super(cls, self).__getattribute__(name)
            loop = asyncio.get_running_loop()
            
            # coro = wrapper()
            # loop.run_until_complete(coro)
            # loop.run_in_executor(None, wrapper)
            # try:
            #     loop = asyncio.get_running_loop()
            # except RuntimeError:
            #     return asyncio.run(coro)
            # else:
            #     return loop.run_until_complete(coro)            
            # task.result()         
            # loop = asyncio.new_event_loop()
            # coroutine = wrapper()
            # # task = asyncio.run_coroutine_threadsafe(wrapper(), loop)  
            # # return task.result()
            # try:
            #     loop.run_until_complete(couroutine)
            # except RuntimeError:
            #     print('in event loop already')
            # try:
            #     # Try to get the current running loop
            #     loop = asyncio.get_running_loop()
            # except RuntimeError:
            #     # If no event loop is running, start a new one
            #     return asyncio.run(coroutine)
            # else:
            #     # If an event loop is already running, create a task and run it
            #     return loop.run_until_complete(coroutine)
            
            
            
            # result = pool.submit(asyncio.run, wrapper()).result()
            tsk = asyncio.create_task(wrapper())
            def finish(task):
                print('task finsihed, ', task.result())
            tsk.add_done_callback(finish)
            # tsk.add_done_callback(
            #     lambda t: print(f'tsk {tsk.result()}'))
            return super(cls, self).__getattribute__(name)

        cls.__getattribute__ = custom_getattribute


    def overwrite_setattribute(self, cls, logger):
        def custom_setattribute(self, name, val):
            async def wrapper(): 
                if name.startswith('_'):
                    return super(cls, self).__setattr__(name, val)
                if hasattr(cls, name) and not isinstance(getattr(cls, name), property) and not callable(getattr(cls, name)):
                    print(f"Custom __setattribute__ called for attribute '{name}'")
                    await logger.logattr(name, self)
                    # asyncio.create_task(self.logger.logattr(name))  # Ensure this coroutine is awaited
                return super(cls, self).__setattr__(name, val)
            result = pool.submit(asyncio.run, wrapper()).result()
            return super(cls, self).__getattribute__(name)
        cls.__setattr__ = custom_setattribute
