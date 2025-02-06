from typing import Any
from instrlib.cmd import parse_cmd
from instrlib.enforcer import EnfPal
from instrlib.logger import Logger
from instrlib.mapping import Mapping

from instrlib.django.handlers import default_handler

from instrlib.schema import Schema
from instrlib.event import Generic
from twitt.handlers import delete_handler, none_handler, output_sup_handler, url_handler

# Enforcer

exe, sig, formula, log = parse_cmd()
enfpal = EnfPal(exe, sig, formula, log_file = log)

# Mapping

sup_event_map : dict[str | tuple[str, ...], Any] = {    
    ('create', 'execute', 'write') : url_handler,
    ('create', 'execute')          : url_handler,
    ('create')                     : url_handler,
    ('delete')                     : url_handler,
    ('execute')                    : url_handler,
    ('read')                       : none_handler,
    ('write')                      : url_handler,
    ('input')                      : default_handler,
    ('output')                     : output_sup_handler,
}
cau_event_map : dict[str | tuple[str, ...], Any] = {
    ('create')                     : url_handler,
    ('delete')                     : delete_handler,
    ('execute')                    : url_handler,
    ('read')                       : url_handler,
    ('write')                      : url_handler,
    ('input')                      : default_handler,
    ('output')                     : default_handler,
}

mp = Mapping(sup_event_map = sup_event_map, cau_event_map = cau_event_map)

# Logger

logger = Logger(mp, Schema(), enfpal)