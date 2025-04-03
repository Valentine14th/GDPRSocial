from typing import Any

from instrlib.enforcer import EnfPal
from instrlib.logger import Logger
from instrlib.mapping import Mapping
from instrlib.schema import Schema

from analytics.handlers import none_handler

from shynet.settings import INSTRLIB_EXE, INSTRLIB_FORMULA, INSTRLIB_LOG, INSTRLIB_SIG

# Enforcer

enfpal = EnfPal(INSTRLIB_EXE, INSTRLIB_SIG, INSTRLIB_FORMULA, log_file = INSTRLIB_LOG)

# Mapping

sup_event_map = {    
    ('read')  : none_handler,
    ('write') : none_handler,
}
cau_event_map = {}

mp = Mapping(sup_event_map = sup_event_map, cau_event_map = cau_event_map)

# Logger

logger = Logger(mp, Schema(), enfpal)