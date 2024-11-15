from instrlib.handlers_WF import handler_default_WF
from instrlib.views import error_redirect_view
from twitt.handlers import handler_delete, handler_output_sup, handler_ORM
supr_event_map = {    
    ('create', 'execute', 'write'):handler_ORM,
    ('create', 'execute'):handler_ORM,
    ('create'):handler_ORM,
    ('delete'):handler_ORM,
    ('execute'):handler_ORM,
    ('read'):handler_ORM,
    ('write'):handler_ORM,
    ('input'):handler_default_WF,
    ('output'):handler_output_sup,
}
cause_event_map = {
    ('create'):handler_ORM,
    ('delete'):handler_delete,
    ('execute'):handler_ORM,
    ('read'):handler_ORM,
    ('write'):handler_ORM,
    ('input'):handler_default_WF,
    ('output'):handler_default_WF,
}
