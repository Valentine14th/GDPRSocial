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
    return None

def handler_func(*args):
    return args

def function1(*args):
    print('passed args \n' , args)     
'''
pattern match:
at least the n event names should be specified in each mapping 
for args pattern matching another lambda to return subset of args
look up ORM 
'''   
supr_event = {

    # '''
    # valid subset: remove the subset from stuff to do -> repeat until set of stuff to do is empty
    # no multiple events of same name needed 
    # '''
    ('use', 'use', 'use'): lambda a,b,c: print(a,b) if a==b else ('use','use'), 
    ('use', 'use'): lambda a,b: (print(a)),
    ('use, collect'):handler_default,
    ('func','use'): handler_default,
    ('use'): handler_default,
    ('ds_access_request'):handler_default,
    ('ds_consent'):handler_default,
    ('ds_restirct'):handler_default,
    ('ds_repeal'):handler_default,
    ('ds_object'):handler_default,
    ('legal_grounds'):handler_default,
    ('ds_revoke'):handler_default,
    ('delete'):handler_default,
    ('grant_access'):handler_default,
    ('share_with'):handler_default,
    ('inform'):handler_default,
    ('notify_proc'):handler_default,
    ('collect'):handler_default,
    
}
cause_event = {
    ('use'):handler_default,
    ('delete'):handler_default,
    ('ds_deletion_request'):handler_default,
    ('ds_access_request'):handler_default,
    ('ds_consent'):handler_default,
    ('ds_restirct'):handler_default,
    ('ds_repeal'):handler_default,
    ('ds_object'):handler_default,
    ('legal_grounds'):handler_default,
    ('ds_revoke'):handler_default,
    ('delete'):handler_default,
    ('grant_access'):handler_default,
    ('share_with'):handler_default,
    ('inform'):handler_default,
    ('notify_proc'):handler_default,
    ('collect'):handler_default,
}

   