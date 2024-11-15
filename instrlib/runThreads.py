import subprocess
import sys
import threading
from instrlib.global_vars import globals

from twitt.eventToFunc import supr_event_map, cause_event_map
"""
define the mappings CauToFunc and SupToFunc from the paper
"""
globals.cause_event_map = cause_event_map
globals.supr_event_map = supr_event_map

from instrlib.enforcer_runner import reader, timer, send

def run_timer_thread():
    timer(globals.timer, globals.write_prio, 1)

def run_writer_thread():
    send(globals.ocaml_proc, globals.write_prio, globals.read_queue)

def run_reader_thread():
    reader(globals.ocaml_proc, globals.read_queue)

"""
start all threads and whyenf
"""
def start_threads():
    exe, signature, formula = parse_cmd_line()
    cmd =  [exe,
        # '-mode', 'enforce',
        '-sig', signature,
        '-formula', formula,
        ]
    
    globals.ocaml_proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    globals.timer_thread = threading.Thread(target=run_timer_thread)
    globals.writer_thread = threading.Thread(target=run_writer_thread)
    globals.reader_thread = threading.Thread(target=run_reader_thread)

    globals.timer_thread.start()
    globals.writer_thread.start()
    globals.reader_thread.start()
    
    return globals.timer_thread, globals.writer_thread, globals.reader_thread

def parse_cmd_line():
    i=0
    formula = ""
    signature = ""
    exe = ""
    while i < len(sys.argv):
        arg = sys.argv[i]
        # if arg.startswith('-policy='):
        #     policy = arg.split('=')[1]
        #     sys.argv.pop(i)  
        #     continue 
        if arg.startswith('-exe='):
            exe = arg.split('=')[1]
            sys.argv.pop(i)
            continue
        elif arg.startswith('-formula='):
            formula = arg.split('=')[1]
            sys.argv.pop(i) 
            continue 
        elif arg.startswith('-sig='):
            signature = arg.split('=')[1]
            sys.argv.pop(i)  
            continue
        i += 1
    return exe, signature, formula 