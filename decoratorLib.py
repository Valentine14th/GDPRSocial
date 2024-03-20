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
        
        
        
        #adding argument to function
        def add_arg(func):
            def wrapper(*args, arg=False, **kwargs):
                if arg:
                    print('adding argument')
                return func(*args, **kwargs)
            return wrapper
        
        #  update function call
        # def prop_dec(func):
        #     def prop_wrapper(self, *args, **kwargs):
        #         print("function called")
        #         res = func(self, *args, **kwargs)
        #         print("func call completed")
        #         return res
        #     return prop_wrapper
        
        # add function
        def new_method(self, func_new):
            print('adding function')
            def method_wrapper(*args, **kwargs):
                return func_new(*args, **kwargs)
            setattr(cls, 'added function', method_wrapper)
            print('added function')
            return method_wrapper
            #return cls
        
        #add attribute
        def add_attr(name, attr_new):
            print('adding attribute')
            setattr(cls, name, attr_new)
            print('added attribute')
            return attr_new  
        
        ''' #change getattribute
        def change_get_attr(self, name):
            orig = cls.__getattribute__
            def wrapper(self, name):
                print('getattribute change')
                return orig(self,name)
            return wrapper'''
        
        #add property
        def add_prop(prop_getter, prop_setter):
            # def prop_getter(self):
            #     return self.property
            # def prop_setter(self, f):
            #     self.property = f
            setattr(cls, 'new_prop', property(prop_getter, prop_setter))
        
        #delete 
        def __del_wrapper__(self):
            print('deleting instance')
            cls.__del__(self)
            print('deleted instance')
            
        cls.__init__ = init_dec(cls.__init__)
        #cls.func_dec = func_dec(cls.func_dec)
        for func in dir(cls):
            print('inf ucntion')
            if func.startswith('__'):
                continue
            cls.func = func_dec(func)
        cls.new_method = new_method
        
       # cls.__getattribute__ = change_get_attr
        cls.add_attr = add_attr
        return cls
    
    # update function call
        def func_dec(func):
            def func_wrapper(self, *args, **kwargs):
                print("function called")
                res = func(self, *args, **kwargs)
                print("func call completed")
                return res
            return func_wrapper
        
    