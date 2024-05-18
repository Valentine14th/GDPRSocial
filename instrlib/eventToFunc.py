#event to function mappping 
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

graph = {
    ('use', 'delete', 'collect'): [('use', 'collect') ,('collect', 'delete')],
    ('use', 'collect'): ['use', 'collect'],
    ('collect', 'delete'): ['collect', 'delete'],
    'use': {},
    'collect': {},
    'delete': {}
}

def calc_max_of_graph(graph):
    all_v = set(graph.keys())
    for neighbors in graph.values():
        all_v.update(neighbors)
    incoming_dge = set()
    for neighbors in graph.values():
        incoming_dge.update(neighbors)
    max = all_v - incoming_dge
    print(max)
    return max
    
def max_element(graph, element):
    res = set()
    seen = set()
    res_set = set()
    max_of_graph = calc_max_of_graph(graph)
    print(max_of_graph)
    list_max = list(max_of_graph)
    print('list', list_max)
    while not len(list_max) == 0:
        p = list_max.pop(0)
        tuple_p = p
        if not isinstance(p, tuple):
            tuple_p = (p,)
        print('p;', tuple_p)
        conv_p = set(tuple_p)
        if p in seen:
            continue
        seen.add(p)
        if conv_p.issubset(element) and not conv_p.issubset(res_set):
            res.add(p)
            res_set = res_set.union(conv_p)
        elif len(conv_p.intersection(element))>0:
            print('neioghbors', graph.get(p))
            for neigh in graph.get(p):
                list_max.append(neigh)
            print('after adding', list_max)
    print(res)
    final_res = {elem[0] if len(elem) == 1 else elem for elem in res}
    print('res', final_res)
        
max_element(graph, {'collect', 'use'})