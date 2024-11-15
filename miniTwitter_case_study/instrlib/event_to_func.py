#event to function mappping
from collections import defaultdict, deque
from instrlib.global_vars import globals

"""
generate graph representation of the poset based on a dictionary
""" 
def generate_graph(dic):
    subset_relations = {}
    if dic:
        keys = [key if isinstance(key, tuple) else (key,) for key in dic.keys()]
        for key in keys:
            subset_relations[key] = []
            for key2 in keys:
                if key != key2 and is_subset(key2, key):
                    subset_relations[key].append(key2)
        for key in subset_relations:
            subset_relations[key] = [
                subset for subset in subset_relations[key]
                if not any(is_subset(subset, other) and subset != other for other in subset_relations[key])
            ]
    print(subset_relations)
    return subset_relations

def generate_graph2(dic):
    hasse_diagram = defaultdict(list)
    ranks = defaultdict(list) 

    if dic:
        for key in dic.keys():
            key_set = set(key) if isinstance(key, tuple) else {key}
            rank = len(key_set)
            ranks[rank].append(key_set)

        # Step 2: Populate the Hasse diagram
        for rank in sorted(ranks.keys()):
            current_keys = ranks[rank]
            for key in current_keys:
                hasse_diagram[tuple(key)] = []
                # Check against all shorter keys
                for shorter_rank in range(rank):
                    if shorter_rank in ranks:
                        for subset_key in ranks[shorter_rank]:
                            if is_subset(subset_key, key):
                                hasse_diagram[tuple(key)].append(tuple(subset_key))

    directed_graph = defaultdict(list)
    directed_graph = filter_maximal_subsets(hasse_diagram)
    
    return dict(directed_graph)

"""
Filters out non-maximal subsets from a given dictionary of subset relations
"""
def filter_maximal_subsets(subset_relations):
    maximal_subsets = defaultdict(list)

    for key in subset_relations:
        current_subsets = subset_relations[key]
        current_set = set(map(tuple, current_subsets)) 
        filtered_subsets = []
        for subset in current_subsets:
            if not any(is_subset(subset, other) and subset != other for other in current_set):
                filtered_subsets.append(subset)
        maximal_subsets[key] = filtered_subsets

    return maximal_subsets

    
def is_subset(smaller, larger):
    if isinstance(smaller, tuple) and isinstance(larger, tuple):
        return set(smaller).issubset(set(larger))
    elif isinstance(smaller, set) and isinstance(larger, set):
        return all(elem in larger for elem in smaller)
    return False        

"""
return maximal elements of graph
"""  
def calc_max_of_graph(graph):
    all_v = set(graph.keys())
    incoming_edge = set()
    for neighbors in graph.values():
        incoming_edge.update(neighbors)
    max = all_v - incoming_edge
    return max

"""
selects handler from graph providing most coverage of the element
"""      
def max_element(graph, element):
    res = set()
    seen = set()
    res_set = set()
    max_of_graph = calc_max_of_graph(graph)
    print(f"max_of_graph {max_of_graph}")
    list_max = deque(max_of_graph)
    # print('list', list_max)
    while not len(list_max) == 0:
        p = list_max.pop()
        tuple_p = p
        if not isinstance(p, tuple):
            tuple_p = (p,)
        conv_p = set(tuple_p)
        if p in seen:
            continue
        seen.add(p)
        if conv_p.issubset(element) and not conv_p.issubset(res_set):
            res.add(p)
            res_set = res_set.union(conv_p)
        elif len(conv_p.intersection(element))>0:
            for neigh in graph.get(p):
                list_max.append(neigh)
    final_res = {elem[0] if len(elem) == 1 else elem for elem in res}
    print('res', final_res)
    return final_res
# max_element(graph, {'use', 'delete'})
graph_sup = generate_graph2(globals.supr_event_map)
print(f"graph 1 {graph_sup}")
graph_cau = generate_graph2(globals.supr_event_map)
print(f"graph 2 {graph_cau}")
