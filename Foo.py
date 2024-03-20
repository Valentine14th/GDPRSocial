from decoratorLib import DecoratorClass
# class Foo:
#     def __init__(self):
#         self.name = 'hello'
#     def foos():
#         print ('method')
#     x = 5
#     @property
#     def name(self):
#         return self.__name
#     @name.setter
#     def name(self, value):
#         self``.__name = value

@DecoratorClass('Enforcer')
class MyClass:
    def __init__(self, *args):
        if len(args) == 1:
            self.name = args[0]
        else:
            print("more tjam pme ", args)
            self.name = args[0]
            #raise ValueError("MyClass.__init__() takes 1 positional argument but {} were given".format(len(args)))
    def func_decs(self):
        print("Tets")
        return "HI"
    
a = MyClass("EF")
def f():
    print('in function')
    return ('function returned')
a.new_method(f())
print(a.__dict__)
a.func_decs()
#a.func_dec(lambda x:print x) (10)

#a.new_method()