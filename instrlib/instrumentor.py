import types

class Instrument:
    def __init__(self, mapping):
        self.mp = mapping
        
    def __call__(self, target):
        
        qualname = target.__qualname__
        #print('qualname: ', qualname)

        def instr(x):
            if callable(x):#types.MethodType):
                #print('x_name: ', x.__name__)
                f = self.mp[(qualname,x.__name__)]
                print(f'decorating callable {x}')    
                return decorate_function(x, f)
            elif isinstance(x, property):
                #print('getter : ',self.mp[(qualname, x.fget.__name__)])
                f = self.mp[(qualname, x.fget.__name__)]
                print(f'Decorating property {x}')
                return decorate_property(x, f)
            else:
                print('attribute called \n')
            return x
        
        #look for any attribute that can be decorated specified through the mapping 
        for expr in dir(target):
            if (target.__qualname__, expr) not in self.mp:
                continue
            print('expr: ', expr , '  targetQualname: ', target.__qualname__)
            x = getattr(target, expr)
            instrument_x = instr(x)    
            setattr(target, expr, instrument_x)          
            # todo: setattr(target, '__getattribute__', ....)
        
        #decorate subclasses 
        for attr_name, attr_value in target.__dict__.items():
            if isinstance(attr_value, type):
                print('subclass: ', attr_name)
                decorated_cls = Instrument(self.mp)(attr_value)
                setattr(target, attr_name, decorated_cls)
        
        #overwrite getter and setter of target class
        overwrite_getattribute(target)
        overwrite_setattribute(target)
        
        return target
def decorate_function(x, f):
    # print('x in func is :' , x)
    # print('f in func is: ', f ,' \n')
    def wrapper(*args, **kw):
        print('event: ', f(args, kw))
        return x(*args, **kw)
    return wrapper

def decorate_property(x, f):
    # print('x is :' , x)
    # print('f_get is: ', f)
    def getter_wrapper(*args, **kw):
        print('event getter:'  , f(*args, **kw))
        return x.fget(*args, **kw)
    def setter_wrapper(*args, **kwargs):
        print('event setter:'  , f(*args, **kwargs))
        return x.fset(*args, **kwargs)    
    def delete_wrapper(*args, **kwargs):
        print('event deleter:'  , f(*args, **kwargs))
        return x.fdel(*args, **kwargs)
    return property(fget=getter_wrapper, fset=setter_wrapper, fdel=delete_wrapper)
            
def overwrite_getattribute(cls):
    def custom_getattribute(self, name):
            #logic to override __getattribute__
            print(f"Custom __getattribute__ called for attribute '{name}'")
            return super(cls, self).__getattribute__(name)
    cls.__getattribute__ = custom_getattribute
    return cls

def overwrite_setattribute(cls):
    def custom_setattribute(self, name, val=()):
            #logic to override __getattribute__
            print(f"Custom __setattribute__ called for attribute '{name}'")
            return super(cls, self).__setattr__(name, val)
    cls.__setattr__ = custom_setattribute
    return cls

