from django.http import HttpRequest
from django.urls import URLPattern, URLResolver

from instrlib.custom_http import Wrapped_Http_Reponse, Wrapped_Http_Response_Redirect
from instrlib.event_to_func import max_element, graph_sup, graph_cau
from django.template.response import TemplateResponse
from collections.abc import Iterable
import uuid
from instrlib.instr_mapping import InstrMapping
from instrlib.instrumentor_class import Instrument
from instrlib.logger import Logger
from instrlib.event import *
from instrlib.global_vars import globals
from instrlib.schema_WF import schema_WF

class Instr_WF(Instrument):
    def __init__(self, url_list,  mapping=None):
        mp = self.generate_wf_map(url_list, mapping)
        self.logger = Logger(mp, schema_WF)
        super().__init__(self.logger, [], [])
   
    """
    generate mapping of input and output events for the specified views in mappings/all 
    """
    def generate_wf_map(self, urlpatterns, mp, mapping= InstrMapping()):
        for pattern in urlpatterns:
            if isinstance(pattern, URLPattern):
                view = pattern.callback.view_class if hasattr(pattern.callback, 'view_class') else pattern.callback
                qualname = view.__qualname__ if hasattr(view, '__qualname__') else view.__class__.__name__
                if mp is not None and pattern.lookup_str not in mp:
                    continue
                def f(view, request, *args, **kwargs):
                    qualname = view.__qualname__ if hasattr(view, '__qualname__') else view.__class__.__name__
                    events = [Generic('input', qualname, key, self.enclose_quotes(self.escape_quotes(val)),  self.enclose_quotes(str(self.get_caller(request)))) for key, val in kwargs.items()]
                    return events
                mapping.populate((qualname, 'input'), InputEvent('input', f))
                mapping.populate((qualname, 'output'), InputEvent('output', f))
            elif isinstance(pattern, URLResolver):
                self.generate_wf_map(pattern.url_patterns, mp, mapping)
        return mapping    
    
    def __call__(self, target):
        return self.decorate_all_views(target)
    
    """
    return current caller of request
    """
    def get_caller(self, request):
        if request.user.is_authenticated:
            return request.user.id
        else:
            if not request.session.session_key:
                request.session.create()
            anonymous_id_key = 'anonymous_user_id'
            anonymous_id = request.session.get(anonymous_id_key)
            if not anonymous_id:
                anonymous_id = str(uuid.uuid4())  # Generate a unique identifier
                request.session[anonymous_id_key] = anonymous_id
            return anonymous_id
    
    """
    for all url patterns decorate the view
    """
    def decorate_all_views(self, urlpatterns):
        for pattern in urlpatterns:
            if isinstance(pattern, URLPattern):
                pattern.callback = self.decorate_view(pattern.callback)
            elif isinstance(pattern, URLResolver):
                self.decorate_all_views(pattern.url_patterns)
        return urlpatterns
    
    """
    decorate class based view by overwriting dispatch method 
    """
    def decorate_view_class(self, instr):
        def class_decorator(view_dispatch):
            def wrapper(self, request, *args, **kwargs):
                if not isinstance(request, HttpRequest):
                    raise Exception("only request objects are allowed")
                # print(f"Class-based view dispatch method called for {self.__class__.__name__}")
                response = view_dispatch(self, request, *args, **kwargs)
                res = instr.generate_input(self.__class__.__name__, 'input', self, request, **kwargs)
                response = instr.generate_output(self.__class__.__name__, response, request, *args, **kwargs)
                response = response.get_response(request) if isinstance(response, Wrapped_Http_Reponse) else response
                return response
            return wrapper
        return class_decorator
    
    """
    decorate function based view
    """
    def decorate_view_func(self, view):
        def dec_func(request, *args, **kwargs):
            if not isinstance(request, HttpRequest):
                raise Exception("only request object are allowed")
            qualname = view.__qualname__ if hasattr(view, '__qualname__') else view.__class__.__name__
            res = self.generate_input(qualname, 'input', view, request, **kwargs)
            response = view(request, *args, **kwargs)
            response = self.generate_output(qualname, response, request, *args, **kwargs)
            response = response.get_response(request) if isinstance(response, Wrapped_Http_Reponse) else response
            return response
        ans = dec_func
        return dec_func
    
    """
    decorate all views
    """
    def decorate_view(self, view):
        if hasattr(view, 'view_class'):
            # print(f"Inside a class based view named {view.view_class.__class__.__name__}")
            view_class = view.view_class
            if not getattr(view_class, '_is_dispatch_decorated', False):
                dispatch_method = getattr(view_class, 'dispatch', None)
                if callable(dispatch_method):
                    setattr(view_class, 'dispatch', self.decorate_view_class(self)(dispatch_method))
            setattr(view_class, '_is_dispatch_decorated', True)
            return view
        else:      
            return self.decorate_view_func(view)
    
    """
    generate input events and invoke handler for suppression/causation of events
    """
    def generate_input(self, qualname, io, view, request, **kwargs):
        events = []
        if (qualname, 'input') in self.mp and (request.method == "GET" or request.method == "POST"):
            x = self.mp[(qualname, io)]
            updated_kwargs = {**kwargs, **request.GET, **request.POST}
            events = x(view, request, **(updated_kwargs))
        cause_flag, supr_flag, self.cause_events, self.supr_events = self.send_events(events, qualname)
        if supr_flag:
            response = self.invoke_handler(graph_sup, self.supr_events, self.logger.supr_enc, globals.supr_event_map, qualname, **kwargs)
        elif cause_flag:
            response = self.invoke_handler(graph_cau, self.cause_events, self.logger.cause_enc, globals.cause_event_map, qualname, **kwargs)
    def send_events(self, events, qualname):
        cause_flag, supr_flag = False, False
        if events:
            cause_flag, supr_flag, self.cause_events, self.supr_events = super().check_round_trip_time(events, qualname, 1, qualname)
        return cause_flag, supr_flag, self.cause_events, self.supr_events
    
    def generate_output(self, qualname, response, request, *args, **kwargs):
        events = []
        if (qualname, 'output') in self.mp:
            if isinstance(response, Wrapped_Http_Reponse):
                keys = response.additional_info['context_keys']
                name = response.additional_info['template']
                if keys:
                    for key, val in keys.items():
                        events.append(Event('output', self.enclose_quotes(name) ,self.enclose_quotes(key), self.enclose_quotes(val),self.enclose_quotes(str(self.get_caller(request)))))
            elif isinstance(response, TemplateResponse):
                context = {}
                if hasattr(response, 'get_context_data'):
                    context = response.get_context_data(**kwargs)
                elif hasattr(response, 'context_data'):
                    context = response.context_data
                template_names = response.template_name if isinstance(response.template_name, Iterable) and not isinstance(response.template_name, str) else [response.template_name]
                for template in template_names:
                    for key, val in context.items():
                        val = self.escape_quotes(val)
                        events.append(Event('output', template, key, self.enclose_quotes(val),self.enclose_quotes(str(self.get_caller(request)))))
            elif hasattr(response, 'rendered_content'):
                events = {Event('output',  qualname, 'response', self.enclose_quotes(self.escape_quotes(response.rendered_content)), self.enclose_quotes(str(self.get_caller(request))))}
            elif isinstance(response, Wrapped_Http_Response_Redirect):
                events = []
                if response.additional_info['context_keys']:
                    for k, v in response.additional_info['context_keys']:
                        events.append(Event('output', f'"{(response.redirect)}"', k, v, self.enclose_quotes(str(self.get_caller(request)))))
                else:
                    events.append(Event('output', f'"{"redirect"}"', f'"{(response.redirect)}"',  f'"{response.additional_info["func"]}"', self.enclose_quotes(str(self.get_caller(request)))))
            elif self.escape_quotes(request.body.decode()) !='':
                events = {Event('output', qualname, 'response', f'"{self.escape_quotes(request.body.decode())}"', self.enclose_quotes(str(self.get_caller(request))))}
            cause_flag, supr_flag, self.cause_events, self.supr_events = self.send_events(events, qualname)
            if supr_flag:
                response = self.handler_output(self.supr_events, globals.supr_event_map, request, response, qualname, *args, **kwargs)
            elif cause_flag:
                response = self.handler_output(self.cause_events, globals.cause_event_map, request, response, qualname, *args, **kwargs)
        return response
    def handler_output(self, events, mp, request, response, qualname, *args, **kwargs):
        max = max_element(graph_sup, events)
        for el in max:
            handler = mp.get(el) 
            print(self.logger.supr_enc.get(el))
            response = handler(request, response, self.logger.supr_enc.get(el), *args, **kwargs)
            response = self.generate_output(qualname, response, request, *args, **kwargs)
        return response  
          
    def escape_quotes(self, s):
        s = str(s)  # Ensure s is a string
        s = s.replace('\\', '')  
        s = s.replace('"', '') 
        s = s.replace('\'', '') 
        s = s.replace('[', '') 
        s = s.replace(']', '')
        s = s.replace('<', '')  
        s = s.replace('>', '')
        s = s.replace(' ', '_')
        return s
  
    def enclose_quotes(self, s):
        return f'"{s}"'    
