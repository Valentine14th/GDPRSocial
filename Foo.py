from instrlib.instrumentor import Instrument
from instrMapping import InstrMapping
from event import Simple

mapping = InstrMapping(
    {
        ('Foo', 'func'): Simple('Func'),
        #('Foo', 'name'): Simple('Name'),
        ('Foo', 'name'): Simple('Name').map_args((lambda x : ('1', x)), 'arg'),
        ('Foo.SubclassFoo', 'func2'): Simple('Subclass').with_kargs('arg', {'k':5}),
        ('Foo', 'x'):Simple(5),
        ('Foo.SubclassFoo', 'name2'):Simple('Subclass').filter_kargs(lambda x: {x} if x == 'k' else None, k=5, j=6)

    }
)

@Instrument(mapping)
#example class to be decorated
class Foo:
    def __init__(self):
        self.name = 'hello'
    def func(self):
        print ('method')
        def inner():
            print('inner')
        inner()
        return inner
    x = 5
    @property
    def name(self):
        return self.__name
    @name.setter
    def name(self, value):
        self.__name = value
    
    @name.deleter
    def name(self):
        print(self.__name, "is deleted.")
        del self.__name 
    
    class SubclassFoo:
        def __init__(self):
            self.__name2 = 'hello2'
        def func2(self):
            print('func2')
            return '3'
        @property
        def name2(self):
            return self.__name2
        @name2.setter
        def name2(self, value):
            self.__name2 = value
        
        @name2.deleter
        def name2(self):
            print(self.__name2, "is deleted.")
            del self.__name2 
#example 
print('--------------')            
b = Foo()
c= Foo().SubclassFoo()
#print(dir(mapping))
# print(dir(b))
print('--------------')            
print(b.func(), '\n')
print(b.name, '\n')
print()
b.name = 'newname'
print()
print(b.name, '\n')
del b.name
print()
print(c.func2(), '\n')
print(b.x, '\n')
print(c.name2, '\n')
