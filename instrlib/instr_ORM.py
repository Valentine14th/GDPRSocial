from instrumentorThread import Instrument
from schema import Schema
from event import *
from instrMapping import InstrMapping
from instrumentorThread import Instrument
from loggerThread import Logger#, run_ocaml_program


schema_ORM = Schema()
schema_ORM.add('create', [[str, str]])
schema_ORM.add('delete', [[str, str, str, str]])
schema_ORM.add('execute', [[str, str, str, str]])
schema_ORM.add('read', [[str, str, str, str]])
schema_ORM.add('write', [[str, str, str, str, str]])
def generate_full_map(cls,  set=None):
    mapping = InstrMapping()
    print(dir(cls))
    if set is None:
        for expr in (dir(cls)):
            key = (cls.__qualname__, expr)
            x = getattr(cls, expr)
            if expr == '__init__':
                mapping.populate(key, Generic('create',lambda *l : l[0], 'caller'))
            elif expr == '__del__':
                mapping.populate(key, Generic('delete', lambda *l : l[0], lambda *l :l[1]))

            elif callable(x):
                mapping.populate(key, Generic('execute', lambda *l : l[0], lambda *l:l))

            else:
                key_r = (cls.__qualname__, expr, 'read')
                key_w = (cls.__qualname__, expr, 'write')
                mapping.populate(key_r, Generic('read', lambda *l : l[0], lambda *l:l))
                mapping.populate(key_w, Generic('write', lambda *l : l[0], lambda *l:l))
                

    
    else:
        for expr in (dir(cls)):
            if cls.__qualname__ in set:
                mapping.populate((cls.__qualname__, '__init__'), Generic('create', lambda *l : l[0], lambda *l :'caller'))
                mapping.populate((cls.__qualname__, '__del__'), Generic('delete', lambda *l : l[0], lambda *l :l[1]))
            if cls.__qualname__ + '.' + expr not in set:
                continue
            key = (cls.__qualname__, expr)
            x = getattr(cls, expr)
            if callable(x):
                mapping.populate(key, Generic('execute', lambda *l : l[0], lambda *l:l))
            else:
                key_r = (cls.__qualname__, expr, 'read')
                key_w = (cls.__qualname__, expr, 'write')
                mapping.populate(key_r, Generic('read', lambda *l : l[0], lambda *l:l))
                mapping.populate(key_w, Generic('write', lambda *l : l[0], lambda *l:l))
    return mapping

# mappingORM = generate_full_map(Twit(), schema_ORM)
# print((mappingORM))

class Instr_ORM(Instrument):
    def __init__(self, cls, mapping, supr_events, cause_events):
        mappings = generate_full_map(cls, mapping)
        logger = Logger(mappings, schema_ORM)
        super().__init__(mappings, logger, supr_events, cause_events)
        
    def __call__(self, target):
        return super().__call__(target)

