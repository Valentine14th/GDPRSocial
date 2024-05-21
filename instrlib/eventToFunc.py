#event to function mappping 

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
supr_event_map = {
    # ('use', 'use', 'use'): lambda a,b,c: print(a,b) if a==b else ('use','use'), 
    # ('use', 'use'): lambda a,b: (print(a)),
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
cause_event_map = {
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
    'delete': {},
    'search':{}
}

def calc_max_of_graph(graph):
    all_v = set(graph.keys())
    # for neighbors in graph.values():
    #     all_v.update(neighbors)
    incoming_edge = set()
    for neighbors in graph.values():
        incoming_edge.update(neighbors)
    max = all_v - incoming_edge
    return max
    
def max_element(graph, element):
    res = set()
    seen = set()
    res_set = set()
    max_of_graph = calc_max_of_graph(graph)
    print(max_of_graph)
    list_max = list(max_of_graph)
    # print('list', list_max)
    while not len(list_max) == 0:
        p = list_max.pop(0)
        tuple_p = p
        if not isinstance(p, tuple):
            tuple_p = (p,)
        # print('p;', tuple_p)
        conv_p = set(tuple_p)
        if p in seen:
            continue
        seen.add(p)
        if conv_p.issubset(element) and not conv_p.issubset(res_set):
            res.add(p)
            res_set = res_set.union(conv_p)
        elif len(conv_p.intersection(element))>0:
            # print('neioghbors', graph.get(p))
            for neigh in graph.get(p):
                list_max.append(neigh)
            # print('after adding', list_max)
    # print(res)
    final_res = {elem[0] if len(elem) == 1 else elem for elem in res}
    print('res', final_res)
    return final_res