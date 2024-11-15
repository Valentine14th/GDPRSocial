from instrlib.event_to_func import max_element, graph_sup, graph_cau
from instrlib.instrumentor_class import Instrument
from instrlib.event import Event, Generic
from instrlib.instr_mapping import InstrMapping
from instrlib.logger import Logger
from django.db import models
from ambient_toolbox.models import CommonInfo

from instrlib.global_vars import globals
from instrlib.schema_ORM import schema_ORM


class Instr_ORM(Instrument):
    def __init__(self, cls, mapping=None):
        self.target = None
        mappings = self.generate_full_map(cls, mapping)
        logger = Logger(mappings, schema_ORM)
        super().__init__(logger)

    def __call__(self, target):
        self.target = target
        self.overwrite_getattribute(self, target)
        return self.instrument_cls(target)

    def __str__(self): 
        def wrapper(*args, **kwargs):
            return self.target.pk.fget(*args, **kwargs)
        return wrapper

    """
    wrapper for function calls, with special handling of the save method to represent writes to the database
    """
    def decorate_function(self, x, f, target, qualname):
        def wrapper(inst, *args, **kwargs):
            # print('event: ', f(target, qualname, str(inst)))
            events = f(target, qualname, str(inst))
            cause_flag, supr_flag, cause_events, supr_events = self.check_round_trip_time( events, qualname, 1,  target.__qualname__, False, *args, **kwargs)
            if qualname == 'save':
                # TODO: other actions of saving: bulk_create, bulk_update, update, etc.
                print(f"inside of save methods")
                field_names = kwargs['update_fields'] if 'update_fields' in kwargs.keys() else inst._meta.fields
                for field_name in field_names:
                    field_value = getattr(inst, field_name) if isinstance(field_name, str) else object.__getattribute__(inst, field_name.name)
                    field_name = field_name if isinstance(field_name, str) else field_name.name
                    if (inst.__class__.__name__, field_name, 'write') in  self.logger.mapping:
                        event = {Event('write', inst.__class__.__name__, field_name, f'"{str(inst)}"', str(CommonInfo.get_current_user()), f'"{str(field_value)}"')}
                        cause_flag, supr_flag, cause_events, supr_events = self.check_round_trip_time_attr(self, event, 'write', field_name, 1)
                        if supr_flag:
                            print(f"suppression for save method detected, rollback/deletion of transaction needed")
            if cause_flag:
                return self.invoke_handler(graph_cau, cause_events, self.logger.cause_enc, globals.cause_event_map, x(inst, *args, **kwargs), *args, **kwargs)
            if supr_flag:
                return self.invoke_handler(graph_sup, supr_events, self.logger.supr_enc, globals.supr_event_map, x(inst, *args, **kwargs), *args, **kwargs)
            return x(inst, *args, **kwargs)
        return wrapper
    """
    overwrites __getattribute__ method
    """
    def overwrite_getattribute(self, instr, cls):
        def custom_getattribute(self, name):
            if name.startswith('_'): # prevent name mangeling (properties and subclasses)
                return object.__getattribute__(self, name)
            if hasattr(cls, name) and not isinstance(getattr(cls, name), property) and not callable(getattr(cls, name)):
                qualname = cls.__qualname__
                if (qualname, name, 'read') in instr.logger.mapping:
                    # print(f"Custom __getattribute__ called for attribute '{name}'")
                    f = instr.logger.mapping[(qualname, name, 'read')]
                    self_str = str(object.__getattribute__(self, 'pk'))
                    events = f(qualname, name, self_str)
                    if self_str is not None and self_str!="None":
                        cause_flag, supr_flag, cause_events, supr_events = instr.check_round_trip_time_attr(instr, events, 'read', name, 1)
                        if cause_flag:
                            instr.invoke_handler(graph_cau, cause_events, instr.logger.cause_enc, globals.cause_event_map, object.__getattribute__(self, name))
                        if supr_flag:
                            instr.invoke_handler(
                                graph_sup, supr_events, instr.logger.supr_enc, globals.supr_event_map, object.__getattribute__(self, name))
            return object.__getattribute__(self, name)
        cls.__getattribute__ = custom_getattribute


    """
    generates fToEvent
    """    
    def generate_full_map(self, cls,  set=None):
        mapping = InstrMapping()
        if not (issubclass(cls, models.Model)):
            raise Exception("this instrumentation should only be used for ORM models")
        if not hasattr(cls, "_instrumented"):
            print(f"Instrumenting class {cls.__qualname__}" )
            for expr in (dir(cls)):
                qualname = cls.__qualname__
                key = (cls.__qualname__, expr)
                x = getattr(cls, expr)
                if expr == '__init__':
                    if set is not None and cls.__qualname__ not in set:
                        continue
                    mapping.populate(key, Generic('create', lambda *l, **kw : l[0], lambda *l , **kw:CommonInfo.get_current_user()))
                    mapping.populate(key, Generic('delete', lambda *l, **kw : l[0],  lambda *l, **kw: f'"{str(l[2])}"', lambda *l , **kw:CommonInfo.get_current_user()))

                else:
                    if expr.startswith("__"):
                        continue
                    if set is not None and cls.__qualname__ + '.' + expr not in set:
                        continue
                    elif callable(x): #function call
                        mapping.populate(key, Generic('execute', lambda *l, **kw : f'"{l[0].__qualname__}"', lambda *l, **kw :f'"{l[1]}"', lambda *l, **kw : f'"{str(l[2])}"', lambda *l, **kw:f'"{str(CommonInfo.get_current_user())}"'))
                    else: #attribute
                        key_r = (cls.__qualname__, expr, 'read')
                        key_w = (cls.__qualname__, expr, 'write')
                        mapping.populate(key_r, Generic('read', lambda *l, **kw : f'"{l[0]}"', lambda *l, **kw:f'"{l[1]}"', lambda *l, **kw: f'"{str(l[2])}"', lambda *l, **kw: f'"{str(CommonInfo.get_current_user())}"'))
                        # l[2] clsname, l[3] attr name, l[1] instance self, l[4] value
                        mapping.populate(key_w, Generic('write', lambda *l, **kw : f'"{l[0]}"', lambda *l, **kw:f'"{l[1]}"', lambda *l, **kw: f'"{str(l[2])}"', lambda *l, **kw: f'"{str(CommonInfo.get_current_user())}"',  lambda *l, **kw:l[3]))
            cls._instrumented = True
        return mapping
