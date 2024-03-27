import types 
class InstrMapping:
    def __init__(self):
        self.mapping = {}    
    
    def createMap(self, cls, *args, **kwargs):
        if hasattr(cls, '__qualname__'):
            self.mapping = {cls.__qualname__: [args, kwargs]}
        else: # seems to be case for property and attributes not methods
            print('no qualified name')
            
    def getMap(self):
        return self.mapping

class Foo:
    def __init__(self):
        self.name = 'hello'
    def func():
        print ('method')
        def inner():
            print('inner')
        return inner
    x = 5
    @property
    def name(self):
        return self.__name
    @name.setter
    def name(self, value):
        self.__name = value
    class Subclass:
        def __init__(self):
            self.name2 = 'hello2'
        def func2():
            print('func2')
a = InstrMapping()
b = Foo()
c= Foo().Subclass.func2
print(b.func)
print(dir(b))
print(b.__class__)
a.createMap(b,'x', 1,2,'st', {'key':6})
print(a.mapping)