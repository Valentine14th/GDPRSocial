import types

def decorate_function(x, f):
    def wrapper(*args, **kw):
        print('event: ', f(args, kw))
        return x(*args, **kw)
    return wrapper

def decorate_property(x, f):
    pass

class Instrument:
    def __init__(self, mapping):
        self.mp = mapping
        
    def __call__(self, target):
        
        qualname = target.__qualname__
        
        def instr(x):
            
            #print("under construction")
            if callable(x):#types.MethodType):
                f = self.mp[(qualname,x.__name__)]
                print(f'decorating callable {x}')
                return decorate_function(x, f)
                #implement logic for instance method
                
            elif isinstance(x, property):
                print('property', x)
                #return decorate_property(x, f)
                #implement logic for property

            elif hasattr(target, str(x)):
                print('attribute')
                #implement logic for attribute
                
            else:
                print('none of the above')


            return None
        
        def __getattribute__(self, name):
            #logic
            object.__getattribute__(self, name)
        
        def __setattr__(self, name, val):
            #setattr logic - no setattribute 
            object.__setattr__(self, name, val)
        
        for expr in dir(target):
            if (target.__qualname__, expr) not in self.mp:
                continue
            x = getattr(target, expr)
            instrument_x = instr(x)
            setattr(target, expr, instrument_x)
            # todo: setattr(target, '__getattribute__', ....)
            
        return target
            
    
