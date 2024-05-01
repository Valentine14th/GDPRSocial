#event to function mappping 
from typing import Any
from foo import Foo


class Func:
    def __init__(self, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs
    def __call__(self, orig, *args, **kwargs):
        return orig(args)
       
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
    
    
'''
generate 2 mappings directly instead of class
model allows surpression as well as causation - ordering: priorities 
handlers for each event should be able to see whole set of supressed stuff 
fold for mem what has been done already 
'''
supr_event = {
    ('use'):Ignore(),
    ('ds_deletion_request'):Ignore(),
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
    ('use'):Ignore(),
    ('ds_deletion_request'):Ignore(),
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
class ReverseMapping:
    def __init__(self):
        self.cause_event = {}
        self.supr_event= {}
    
    def create_cause(self):
        '''
        same as supress
        add. handler (for general as proactive) default 
        handler for queue: each 
        '''
        self.cause_event = {
            ('p(0)'): Func(Foo().func())
        }
        return self.cause_event
        
    def get_cause(self):
        return self.cause_event
        
    def create_supr(self):
        self.supr_event = {
        '''
        event name should be fixed (use, delete etc.) instead of with parameters, 
        for each function generate events
        generate for each funtion own mapping 
        (could also general mapping for all functions)
        '''
            ('use(ACCOUNT, 14a-178, 14a-178)'):Func(Foo().func(), 3),
            ('use(ACCOUNT, 14a-211, 14a-211)'):Ignore(),
            ('use(ACCOUNT, 14a-210, 14a-210)'):CallOther(Foo().func(), Foo().x)
            # ('p(0)'): Func(Foo().SubclassFoo.func2())
        }
    def get_surp(self):
        return self.supr_event
    

   