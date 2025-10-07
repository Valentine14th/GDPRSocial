from typing import Any

from instrlib.event import Event
from instrlib.pdp import EnfGuard
from instrlib.logger import Logger
from instrlib.pep import InstrumentationMapping, PEP
from instrlib.schema import Schema

from Twitter.settings import INSTRLIB_EXE, INSTRLIB_FORMULA, INSTRLIB_LOG, INSTRLIB_SIG

# Handlers

def none_handler(event_name, event_args, response, *args, **kwargs):
    return None

# Schema

schema = Schema()
schema.add('Read', [str, str, str])
schema.add('Write', [str, str, str])
schema.add('Collect', [str])
schema.add('AcceptDataUsage', [str])

# PDP

pdp = EnfGuard(INSTRLIB_EXE, INSTRLIB_SIG, INSTRLIB_FORMULA, log_file = INSTRLIB_LOG)

# PEP

suppression_handlers : dict[str | tuple[str, ...], Any] = {    
    ('Read')  : none_handler,
    ('Write') : none_handler,
}

def read_mapping(action):
    return Event('Read', action.args[2], action.args[4], action.args[5])

def write_mapping(action):
    return Event('Write', action.args[2], action.args[5], action.args[6])

def input_mapping(action):
    if action.args[:3] == ('SetCookieConsentView', 'accept', 'true'):
        return [Event('AcceptDataUsage', action.args[3]), Event('Collect', action.args[0])]
    else:
        return Event('Collect', action.args[0])

instrumentation_mapping = InstrumentationMapping({
    'read':    read_mapping,
    'write':   write_mapping,
    'input':   input_mapping,
})

pep = PEP(
    suppression_handlers    = suppression_handlers, 
    instrumentation_mapping = instrumentation_mapping
)

# Logger

logger = Logger(pep, schema, pdp)