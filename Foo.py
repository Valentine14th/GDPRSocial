from decoratorLib import DecoratorClass
class Foo:
    def __init__(self):
        self.name = 'hello'
    def foos():
        print ('method')
    x = 5
    @property
    def name(self):
        return self.__name
    @name.setter
    def name(self, value):
        self.__name = value

@DecoratorClass('Enforcer')
class MyClass:
    def __init__(self, *args):
        if len(args) == 1:
            self.name = args[0]
        else:
            pass
            #raise ValueError("MyClass.__init__() takes 1 positional argument but {} were given".format(len(args)))
    def func_dec(self):
        print("Tets")