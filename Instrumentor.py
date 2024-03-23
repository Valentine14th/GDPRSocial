import types
class Instrument:
    def __init__(self, mapping):
        self.mp = mapping
        
    def __call__(self, target):
        def instr(x):
            #print("under construction")
            if isinstance(x, types.MethodType):
                print('it is a instance method')
                #implement logic for instance method
                
            elif isinstance(x, classmethod):
                print('it is a class method')
                #implement logic for class method

            elif isinstance(x, property):
                print('it is a property')
                #implement logic for property

            elif hasattr(target, str(x)):
                print('it is an attribute')
                #implement logic for attribute
                
            else:
                print('it is none of the above')
                    
            return x
        
        def __getattribute__(self, name):
            #log
            object.__getattribute__(self, name)
        
        def __setattribute__(self, name, val):
            #setattr logic
            object.__setattribute__(self, name, val)
        
        for e in (dir(target) and self.mp):
            x = getattr(target, e)
            instr_x = instr(x)
            setattr(target, e, instr_x)
            
    