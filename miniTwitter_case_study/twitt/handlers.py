from django.shortcuts import get_object_or_404
from django.contrib.auth.decorators import login_required

from instrlib.django.custom_http import render
from instrlib.django.views import error_page_view
from twitt.application_globals import app_global

def delete_handler(*args):
    for arg in args[0]:
        twit = get_object_or_404(app_global.twit, pk=arg[0])
        print(f"deleting twit {twit}")
        twit.delete()
        print('deleted twit')
    return    

@login_required
def output_sup_handler(request, response, *args, **kwargs):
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

def url_handler(orig, event_args, response, *args, **kwargs):
    print(f"URL handler -- args: {event_args}, kwargs: {kwargs}")
    return orig

def none_handler(orig, event_args, response, *args, **kwargs):
    print(f"None handler -- args: {event_args}, kwargs: {kwargs}")
    return None