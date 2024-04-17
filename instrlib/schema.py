class Schema: 
    #schema: mappping of event name to list of types
    # event can have optinal args (causable/surpressable)
    #names unique
    #schema should have 2 mappings: event to types, event to optional args
    def __init__(self):
        self.mapping = {}
        self.optional_mapping = {}
    
    def add(self, name, types_list, opt_args = None):
        if name in self.mapping:
            print(f'there already is a event with this {name} in the schema')
        self.mapping[name] = types_list
        if opt_args:
            self.optional_mapping[name] = opt_args
    
    def remove(self, name):
        if name in self.mapping:
            del self.mapping[name]
            if name in self.optional_mapping:
                del self.optional_mapping[name]
    
    def get_types(self, name):
        if name in self.mapping:
            return self.mapping[name]
        else :
            print(f'event name {name} is not in schema')
            return ''
    
    def get_opt_args(self,name):
        if name in self.optional_mapping:
            return self.optional_mapping[name]
        else:
            print(f'event name {name} is not in optional mapping')
            
    def __iter__(self):
        return iter(self.mapping)
