import types
class Instrument:
    def __init__(self, mapping):
        self.mp = mapping
        
    def __call__(self, target):
        def instr(x):
            #print("under construction")
            if isinstance(x, types.MethodType):
                print('instance method')
                #implement logic for instance method
                
            elif isinstance(x, classmethod):
                print('class method')
                #implement logic for class method

            elif isinstance(x, property):
                print('property')
                #implement logic for property

            elif hasattr(target, str(x)):
                print('attribute')
                #implement logic for attribute
                
            else:
                print('none of the above')
                    
            return x
        
        def __getattribute__(self, name):
            #logic
            object.__getattribute__(self, name)
        
        def __setattr__(self, name, val):
            #setattr logic - no setattribute 
            object.__setattr__(self, name, val)
        
        for expr in dir(target) and (target.__class__ + '.' + expr ) in self.mp:
            x = getattr(target, expr)
            instrument_x = instr(x)
            setattr(target, expr, instrument_x)
            
    