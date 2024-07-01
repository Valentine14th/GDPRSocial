from event import Event

class create(Event):
    def __init__(self, name, *args, **kwargs):
        super().__init__(name, *args, **kwargs)