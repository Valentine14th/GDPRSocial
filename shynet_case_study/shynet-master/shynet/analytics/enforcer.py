from typing import Any, Dict, Union

from instrlib.event import Event
from instrlib.pdp import EnfGuard
from instrlib.logger import Logger
from instrlib.pep import InstrumentationMapping, PEP
from instrlib.schema import Schema

from shynet.settings import INSTRLIB_EXE, INSTRLIB_FORMULA, INSTRLIB_LOG, INSTRLIB_SIG

# Handlers

def none_handler(event_name, event_args, response, *args, **kwargs):
    return None

# Schema

schema = Schema()
schema.add('ReadData', [str, str, str])
schema.add('WriteData', [str, str, str])
schema.add('ReceiveConsentOwner', [str])
schema.add('ReceiveConsent', [str])

# PDP

pdp = EnfGuard(INSTRLIB_EXE, INSTRLIB_SIG, INSTRLIB_FORMULA, log_file = INSTRLIB_LOG)

# PEP

suppression_handlers : Dict[Union[str, tuple[str, ...]], Any] = {    
    ('ReadData')  : none_handler,
    ('WriteData') : none_handler,
}

def read_mapping(action):
    return Event('ReadData', action.args[5], action.args[1], action.args[2])

def write_mapping(action):
    return Event('WriteData', action.args[6], action.args[1], action.args[2])

def input_mapping(action):
    print(action)
    if action.args[0] == 'ConsentView' and action.args[2] == "true":
        return Event('ReceiveConsentOwner', action.args[3])
    elif action.args[0] == 'ConsentView' and action.args[1] == "session":
        return Event('ReceiveConsent', action.args[3])
    else:
        return None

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