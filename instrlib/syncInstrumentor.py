
#instead of printing, call logger 
import asyncio
class Instrument:
    def __init__(self, mapping, logger, supr_events, cause_events):
        #mapping should be included into logger
        self.mp = logger.mapping
        self.logger = logger
        self.supr_events = logger.supr_events
        self.cause_events =logger.cause_events
        
    def __call__(self, target):
        qualname = target.__qualname__
        #print('qualname: ', qualname)
        
        def instr(x):
            if callable(x):#types.MethodType):
                #print('x_name: ', x.__name__)
                f = self.mp[(qualname,x.__name__)]
                #print(f'decorating callable {x}')    
                return self.decorate_function(x, f, target,  x.__name__)
            elif isinstance(x, property):
                #print('getter : ',self.mp[(qualname, x.fget.__name__)])
                f = self.mp[(qualname, x.fget.__name__)]
                #print(f'Decorating property {x}')
                return self.decorate_property(x, f, target,  x.fget.__name__)
            else:
                print('attribute called')
            return x
        
        #look for any attribute that can be decorated specified through the mapping 
        for expr in dir(target):
            if (target.__qualname__, expr) not in self.mp:
                continue
            #print('expr: ', expr , '  targetQualname: ', target.__qualname__)
            x = getattr(target, expr)
            instrument_x = instr(x)    
            setattr(target, expr, instrument_x)          
        
        #decorate subclasses 
        for attr_name, attr_value in target.__dict__.items():
            if isinstance(attr_value, type):
                #print('subclass: ', attr_name)
                decorated_cls = Instrument(self.mp,self.logger,self.supr_events, self.cause_events)(attr_value)
                setattr(target, attr_name, decorated_cls)
        
        #overwrite getter and setter of target class
        self.overwrite_getattribute(self, target)
        self.overwrite_setattribute(self,target)
        
        return target
    '''
    if something is supr, logic should be done in decorator 
    '''
    def decorate_function(self, x, f, target, qualname):
        print('x in func is :' , x)
        print('f in func is: ', f ,' \n')
        
        def wrapper(*args, **kwargs):
            #logger should know whether it returns event or set of events
            loop = asyncio.get_event_loop()
            coro = self.logger.log(f(*args, **kwargs), target, x(*args, **kwargs), qualname)
            if loop.is_running():
                asyncio.ensure_future(coro)
            else:
                loop.run_until_complete(coro)
            # asyncio.get_event_loop().run_until_complete(self.logger.log(f(*args, **kwargs), target, x(*args, **kwargs), qualname))
            print('event: ', f(*args, **kwargs))
            if len(self.supr_events)!=0:
                pass #TODO: implement logic 
            if len(self.cause_events)!=0:
                pass #TODO: implement logic 
            return x(*args, **kwargs)
        return wrapper
    
    def decorate_property(self, x, f, target, qualname):
        # print('x is :' , x)
        # print('f_get is: ', f)
        def getter_wrapper(*args, **kwargs):
            print('event getter:'  , f(*args, **kwargs))
            # self.logger.log(f(*args, **kwargs), target, x.fget(*args, **kwargs), qualname)
            return x.fget(*args, **kwargs)
        def setter_wrapper(*args, **kwargs):
            print('event setter:'  , f(*args, **kwargs))
            # self.logger.log(f(*args, **kwargs), target, x.fset(*args, **kwargs), qualname  )
            return x.fset(*args, **kwargs)    
        def delete_wrapper(*args, **kwargs):            
            print('event deleter:'  , f(*args, **kwargs))
            # self.logger.log(f(*args, **kwargs), target, x.fdel(*args, **kwargs), qualname)
            return x.fdel(*args, **kwargs)
        return property(fget=getter_wrapper, fset=setter_wrapper, fdel=delete_wrapper)
    
    # Logic to override __getattribute__
    def overwrite_getattribute(self, instr, cls):
        def custom_getattribute(self, name):
            if name.startswith('_'): # prevent name mangeling (properties and subclasses)
                    return super(cls, self).__getattribute__(name)
            if hasattr(cls, name):
                if hasattr(cls, name) and not isinstance(getattr(cls, name), property) and not callable(getattr(cls, name)):
                    print(f"Custom __getattribute__ called for attribute '{name}'")
                    instr.logger.logattr(name, self)
                # Check for whether property and function: if yes just return 
                # Else check for in mapping if yes: return log, later getattr
            return super(cls, self).__getattribute__(name)  # Use object.__getattribute__ to avoid potential infinite recursion
        cls.__getattribute__ = custom_getattribute
        return cls  
              
    #logic to override __setattribute__
    def overwrite_setattribute(self, instr, cls):
            def custom_setattribute(self, name, val=()):
                if name.startswith('_'): # prevent name mangeling (properties and subclasses)
                    return super(cls, self).__setattr__(name, val)
                if hasattr(cls, name) and not isinstance(getattr(cls, name), property) and not callable(getattr(cls, name)):
                    print(f"Custom __getattribute__ called for attribute '{name}'")
                    instr.logger.logattr(name)
                return super(cls, self).__setattr__(name, val)                
            cls.__setattr__ = custom_setattribute
            return cls
