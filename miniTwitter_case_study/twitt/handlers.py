from django.shortcuts import get_object_or_404
from django.contrib.auth.decorators import login_required
from instrlib.custom_http import render
from instrlib.views import error_page_view
from instrlib.global_vars import globals
from twitt.application_globals import app_global

def handler_delete(*args):
    for arg in args[0]:
        twit = get_object_or_404(app_global.twit, pk=arg[0])
        print(f"deleting twit {twit}")
        twit.delete()
        print('delted twit')
    return    

@login_required
def handler_output_sup(request, response, *args, **kwargs):
    for item in args[0]:
        elements = item.strip('()').split(', ')
    if elements[1] == 'twit_found':
        response.context_data.update({
            'error_args': args,
            'error_details': kwargs, 
            'suppress_target_ad':True
        })
        return render(request, 'indexSup.html', response.context_data)
    else:
        return error_page_view(request, *args, **kwargs)

def handler_ORM(orig, event_args, response, *args, **kwargs):
    print(f"args: {event_args}, kwargs: {kwargs}")
    return orig