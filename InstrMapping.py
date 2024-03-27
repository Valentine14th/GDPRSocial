import types

from Instrumentor import Instrument

class InstrMapping:
    
    def __init__(self, mapping=None):
        self.mapping = {}
        if isinstance(mapping, dict):
            for ((qualname, argname), f) in mapping.items():
                self.populate(qualname, argname, f)

    def populate(self, qualname, argname, f):
        self.mapping[(qualname, argname)] = f
            
    def __getitem__(self, key):
        return self.mapping[key]

    def __iter__(self):
        return iter(self.mapping)

class Event:

    def __init__(self, name, args=[]):
        self.name = name
        self.args = args

    def __str__(self):
        return f"{self.name}({', '.join(list(map(str, self.args)))})"

class Simple:

    def __init__(self, name):
        self.name = name
        
    def __call__(self, args, kw):
        return Event(self.name)

mapping = InstrMapping(
    {
        ('Foo', 'func'): Simple('Func'),
        ('Foo', 'name'): Simple('Name'),
    }
)

#mapping.populate('Foo', 'func', Simple("Func"))
#mapping.populate('Foo', 'name', Simple("Name"))

@Instrument(mapping)
class Foo:
    def __init__(self):
        self.name = 'hello'
    def func(self):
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
print(b.func())
print(b.name)
print(dir(b))
print(b.__class__)
#a.createMap(b,'x', 1,2,'st', {'key':6})
print(a.mapping)
