class DecoratorClass:
    def __init__(self, enforcer):
        self.enforcer = enforcer
    
    def __call__(self, cls):
        #initialize
        def init_dec(init_func):
            def __init_wrapper__(self, *args, **kwargs):
                print("Initialize ")
                init_func(self, args, kwargs)
                print("initialize completed")
            return __init_wrapper__
        
        # function call
        def func_dec(func):
            def func_wrapper(self, *args, **kwargs):
                print("function called")
                res = func(self, *args, **kwargs)
                print("func call completed")
                return res
            return func_wrapper
        
        # add function
        def new_method(self, func_new):
            print('adding function')
            def wrapper_method(self, *args, **kwargs):
                return func_new(*args, **kwargs)
            setattr(cls, func_new.__name__, wrapper_method)
            print('added function')
            return func_new
        
        #add attribute
        def add_attr(self, attr_new):
            print('adding attribute')
            setattr(cls, 'new_attr', attr_new)
            print('added attribute')
            return attr_new
        
        #delete 
        def __del_wrapper__(self):
            print('deleting instance')
            cls.__del__(self)
            print('deleted instance')
            
        cls.__init__ = init_dec(cls.__init__)
        cls.func_dec = func_dec(cls.func_dec)
        cls.new_method = new_method
        cls.add_attr = add_attr
        return cls