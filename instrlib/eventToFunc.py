#event to function mappping 
from foo import Foo

class Func:
    def __init__(self, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs
    def __call__(self, orig, *args, **kwargs):
        return orig
       
    def __str__(self):
        # return f'{self.args}'
        args = [arg if (not callable(arg)) 
                     else arg.__name__ for arg in self.args]
        args_str = ', '.join(map(str, args))
        kwargs_str = ', '.join([f'{k}={v}' for k, v in self.kwargs.items()])
        if kwargs_str and args_str:
            return f"({args_str}, {kwargs_str})"
        elif kwargs_str and not args_str:
            return f"({kwargs_str})"
        else:
            return f"the following function was called: {args_str}"

class Ignore(Func):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    def __call__(self, *args, **kwargs):
        return
class CallOther(Func):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    def __call__(self, orig, *args, **kwargs):
        return args

names = ['use', 'ds_deletion_request', 'ds_access_request', 'ds_consent', 'ds_restrict', 'ds_repeal', 'ds_object', 'legal_grounds', 'ds_revoke',
         'delete', 'grant_access', 'share_with', 'inform', 'notify_proc', 'collect']
#just return original function
def handler_default(*args):
    return (args)

def handler_func(*args):
    return args

def function1(*args):
    print('passed args \n' , args)        
supr_event = {
    # ('use'): handler_default(),
    # ('ds_deletion_request'):handler_default(),
    ('func','use'): handler_default,
    ('use'): handler_default,
    ('ds_access_request'):Ignore(),
    ('ds_consent'):Ignore(),
    ('ds_restirct'):Ignore(),
    ('ds_repeal'):Ignore(),
    ('ds_object'):Ignore(),
    ('legal_grounds'):Ignore(),
    ('ds_revoke'):Ignore(),
    ('delete'):Ignore(),
    ('grant_access'):Ignore(),
    ('share_with'):Ignore(),
    ('inform'):Ignore(),
    ('notify_proc'):Ignore(),
    ('collect'):Ignore(),
    
}
cause_event = {
    ('use'):handler_default(),
    ('delete'):handler_default(),
    ('ds_deletion_request'):handler_default(),
    ('ds_access_request'):handler_default(),
    ('ds_consent'):handler_default(),
    ('ds_restirct'):handler_default(),
    ('ds_repeal'):handler_default(),
    ('ds_object'):handler_default(),
    ('legal_grounds'):handler_default(),
    ('ds_revoke'):handler_default(),
    ('delete'):handler_default(),
    ('grant_access'):handler_default(),
    ('share_with'):handler_default(),
    ('inform'):handler_default(),
    ('notify_proc'):handler_default(),
    ('collect'):handler_default(),
}

# class ReverseMapping:
#     def __init__(self):
#         self.cause_event = {}
#         self.supr_event= {}
    
#     def create_cause(self):
#         '''
#         same as supress
#         add. handler (for general as proactive) default 
#         handler for queue: each 
#         '''
#         self.cause_event = {
#             ('p(0)'): Func(Foo().func())
#         }
#         return self.cause_event
        
#     def get_cause(self):
#         return self.cause_event
        
#     def create_supr(self):
#         self.supr_event = {
#         '''
#         event name should be fixed (use, delete etc.) instead of with parameters, 
#         for each function generate events
#         generate for each funtion own mapping 
#         (could also general mapping for all functions)
#         '''
#             ('use(ACCOUNT, 14a-178, 14a-178)'):Func(Foo().func(), 3),
#             ('use(ACCOUNT, 14a-211, 14a-211)'):Ignore(),
#             ('use(ACCOUNT, 14a-210, 14a-210)'):CallOther(Foo().func(), Foo().x)
#             # ('p(0)'): Func(Foo().SubclassFoo.func2())
#         }
#     def get_surp(self):
#         return self.supr_event
    

   