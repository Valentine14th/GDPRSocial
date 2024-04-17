class Event:
    #kwargs not needed
    def __init__(self, name, *args, **kwargs):
        self.name = name
        self.args = args
        self.kwargs = kwargs      
    def get_num_args(self):
        return len(self.args)
    def get_num_kwargs(self):
        return len(self.kwargs)       
    def __str__(self):
        
        args = [arg if (not callable(arg)) 
                     else arg.__name__ for arg in self.args]
        args_str = ', '.join(map(str, args))
        kwargs_str = ', '.join([f'{k}={v}' for k, v in self.kwargs.items()])
        if kwargs_str and args_str:
            return f"{self.name}({args_str}, {kwargs_str})"
        elif kwargs_str and not args_str:
            return f"{self.name}({kwargs_str})"
        else:
            return f"{self.name}({args_str})"
    def __repr__(self):
        return self.__str__()
        
    # def __iter__(self):
    #     #return iter([self.name])
    #     yield self.name            
    # should return logger class: 

class Generic(Event):
    def __init__(self, name, *args, **kwargs):
        super().__init__(name, *args, **kwargs)
    def __call__(self, *args, **kwargs):
        list = [f(*args, **kwargs) for f in self.args]
        dic = {n:f(*args, **kwargs) for (n,f) in self.kwargs.items()}
        return [Event(self.name, *list, **dic)]
                
''' differnet version for call '''
class Simple(Generic):
    def __init__(self, name, *args, **kwargs):
        super().__init__(name, *args, **kwargs)
        
    def __call__(self, *args, **kwargs):
        return [Event(self.name)]
#returns all arguments (without target class)    
class Args(Generic):
    def __init__(self, name, *args, **kwargs):
        super().__init__(name, *args, **kwargs)
    def __call__(self, *args, **kwargs):
        if len(self.args) == 1:  
            return Event(self.name, **self.kwargs)
        return [Event(self.name, *args[1:], **kwargs)]

#returns positional arguments through a list of indices that are specified as ints 
class PosArg(Event):
    def __init__(self, name, *args, **kwargs):
        for arg in args:
            if type(arg) is not int:
                raise TypeError(f'arg {arg} must be of type int to specify the positional arg')
        search = [lambda *list, arg=arg, **dic: list[arg] for arg in args]
        super().__init__(name, *search, **kwargs)
    def __call__(self, *args, **kwargs):
        list = [f(*args, **kwargs) for f in self.args]
        return [Event(self.name, *list)]
#returns all kwargs specified through a list of keys     
class SearchKwarg(Event):
    def __init__(self, name, *args, **kwargs):
        search = [lambda *list, **dic: (key, dic[key]) if key in dic else None for key in args]
        super().__init__(name, *search, **kwargs)
    def __call__(self, *args, **kwargs):
        x= [f(*args, **kwargs) for f in self.args]
        res = {f(*args, **kwargs) for f in self.args}
        return [Event(self.name, **{item[0]: item[1] for item in res if item is not None})]
#returns all args specified through a list      
class SearchArg(Event):
    def  __init__(self, name, *args, **kwargs):
        search = [lambda *list, arg=arg, **kwargs: arg if arg in list else None for arg in args]
        #searchkwargs = [lambda kwargs =kwargs, arg=arg: (arg,kwargs[arg]) if arg in kwargs else None for arg in args]
        super().__init__(name, *search, **kwargs)
    def __call__(self, *args, **kwargs):
        lists = [f(*args, **kwargs) for f in self.args]
        return [Event(self.name, *lists, **kwargs)]        

#returns specific attributes (not callable) of target class
class getAttrTarget(Event):
    def __init__(self, name, *args, **kwargs):
        search = [lambda *list, arg=arg, **dic: getattr(list[0], arg) for arg in args]
        super().__init__(name, *search, **kwargs)
    def __call__(self, *args, **kwargs):
        lists = [f(*args, **kwargs) for f in self.args]
        return [Event(self.name, *lists, **kwargs)]
    
class multipleEvents(Event):
    def __init__(self, name, *args, **kwargs):
        super().__init__(name, *args, **kwargs)
    def __call__(self, *args, **kwargs):
        list = [f(*args, **kwargs) for f in self.args]
        dic = {n:f(*args, **kwargs) for (n,f) in self.kwargs.items()}
        return [Event(self.name, *list, **kwargs), Event(self.name, *args[1:], **dic)]
                 
# filter on args and maybe keys
# class FilterArgs(Event):
#     def __init__(self, name, func, *args, **kwargs):
#         super().__init__(name, *args, **kwargs)
#         self.func = func 
#     def __call__(self, name, *args, **kwargs):
#         filter_arg = [arg for arg in self.args if self.func(arg)]
#         filter_kwarg = {key: value for key, value in self.kwargs.items() if self.func(value)}
#         return Event(self.name, self.func, *filter_arg, **filter_kwarg)      
   


'''
how event is supposed to look like:
1. start with @
2. after @ timestamp is needed
3. after that 
'''   