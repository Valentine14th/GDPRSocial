from .views import error_page_view

def handler_default_WF(request, *args, **kwargs):
    return error_page_view(request, *args, **kwargs)
