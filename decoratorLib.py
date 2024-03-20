from typing import Any


class DecoratorClass: 
    #initialize
    def __init__(self, mapping):
        pass
    def __call__(self, target):
        #traverse through target, check what is in mapping
        # depending on mapping, replace it with own def using qual_name
        #@property
        pass

    
    def init_dec(init_func):
        def __init_wrapper__(cls, *args, **kwargs):
            print("Initialize ")
            x = init_func(cls, args, kwargs)
            print("initialize completed")
            return x
        return __init_wrapper__
         
    #adding argument to function
    def add_arg(cls, func):
        def wrapper(*args, arg=False, **kwargs):
            if arg:
                print('adding argument')
            return func(*args, **kwargs)
        cls.func = wrapper
        return wrapper           
    
    # add attr
    def new_attr(args):
        print('adding attribute')
        def new_attr_dec(cls):
            for arg in args:
                def get_attr(self, arg):
                    return getattr(self, arg)
                def set_attr(self, val, arg):
                    setattr(self, arg, set_attr)
                prop = property(get_attr, set_attr)
                setattr(cls, arg, prop)
                setattr(cls, arg, None)
            print('added function')
            return cls
        return new_attr_dec 

  
# update function call
    def func_dec(func):
        def func_wrapper(cls, *args, **kwargs):
            print("function called")
            res = func(cls, *args, **kwargs)
            print("func call completed")
            return res
        return func_wrapper
        
# add function
    def new_method(cls):
        print('adding function')
        def new_method_dec(func):
            def method_wrapper(*args, **kwargs):
                return func(*args, **kwargs)
            setattr(cls, func.__name__, method_wrapper)
            print('added function')
            return func
        return new_method_dec   
