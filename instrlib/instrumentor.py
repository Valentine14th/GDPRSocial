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

            self.overwrite_getattribute(self, target)
            self.overwrite_setattribute(target, self.logger)
        start_instrumentation()
        return target
    
    def decorate_function(self, x, f, target, qualname):
        print('x in func is :' , x)
        print('f in func is: ', f ,' \n')
        async def wrapper(*args, **kwargs):
            cause_flag, supr_flag, cause_events, supr_events = await self.logger.log(f(*args, **kwargs), qualname)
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
        def finish(task):
            res = task.result()
            # if (flag):
            print('taskprop finsihed, ', task.result())
        def getter_wrapper(*args, **kwargs):
            print('event getter:', f(*args, **kwargs))
            async def async_wrapper():
                cause_flag, supr_flag, cause_events, supr_events =  await (self.logger.log(f(*args, **kwargs), qualname))
                res = self.check_supr_or_cause(cause_flag, supr_flag, cause_events, supr_events, x.fget(*args, **kwargs))
                return res
            tsk = asyncio.create_task(async_wrapper())
            # tsk.add_done_callback(finish)

            return x.fget(*args, **kwargs)
        
        def setter_wrapper(*args, **kwargs):
            print('event setter:', f(*args, **kwargs))
            async def async_wrapper():
                cause_flag, supr_flag, cause_events, supr_events =  await (self.logger.log(f(*args, **kwargs), qualname))
                res = self.check_supr_or_cause(cause_flag, supr_flag, cause_events, supr_events, x.fset(*args, **kwargs))
                return res
            tsk = asyncio.create_task(async_wrapper())
            # tsk.add_done_callback(finish)

            return x.fset(*args, **kwargs)

        def delete_wrapper(*args, **kwargs):
            print('event deleter:', f(*args, **kwargs))
            async def async_wrapper():
                cause_flag, supr_flag, cause_events, supr_events =  await (self.logger.log(f(*args, **kwargs), qualname))
                res = self.check_supr_or_cause(cause_flag, supr_flag, cause_events, supr_events, x.fdel(*args, **kwargs))
                return res
            tsk = asyncio.create_task(async_wrapper())
            # tsk.add_done_callback(finish)
            return x.fdel(*args, **kwargs)
        return property(fget=getter_wrapper, fset=setter_wrapper, fdel=delete_wrapper)

    def overwrite_getattribute(self, instr, target):
        original_getattribute = target.__getattribute__

        def custom_getattribute(self, name):
            flag = False
            y = (target.__qualname__)
            if name.startswith('_'):
                # return super(target, self).__getattribute__(name)
                return original_getattribute(self, name)

            async def wrapper(): 
                if hasattr(target, name) and not isinstance(getattr(target, name), property) and not callable(getattr(target, name)):
                    print(f"Custom __getattribute__ called for attribute '{name}'")
                    qualname = target.__qualname__
                    if (qualname, name) in instr.logger.mapping:
                        f = instr.logger.mapping[(qualname,name)]
                        cause_flag, supr_flag, cause_events, supr_events = await instr.logger.logattr(instr.logger, f(name), name, self, loop)
                        res = instr.check_supr_or_cause(cause_flag, supr_flag, cause_events, supr_events, original_getattribute(self, name))
                        return res
                elif hasattr(target,name):
                    return original_getattribute(self, name)
                
                return
                return original_getattribute(self, name)

            loop = asyncio.get_running_loop()
            #region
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
            #endregion
            tsk = asyncio.create_task(wrapper())
            flag = [False]
            res = ['']
            def finish(task):
                result = task.result()
                # if (flag):
                print('task finsihed, ', task.result())
                flag[0]=True
                res[0] = result
                return result
            tsk.add_done_callback(finish)
            # res = finish(tsk)
            # return res
            return original_getattribute(self, name)
            # return super(target, self).__getattribute__(name)
        target.__getattribute__ = custom_getattribute
        return target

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