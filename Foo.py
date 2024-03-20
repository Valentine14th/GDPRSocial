from decoratorLib import DecoratorClass as dc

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

#@DecoratorClass('Enforcer')

#@dc.new_method(func)

@dc.new_attr(['x', 'yyy'])
class MyClass:
    def __init__(self, *args):
        if(len(args)) == 0:
            self.name = 'Name'
        else:
            self.name = args[0]
            #raise ValueError("MyClass.__init__() takes 1 positional argument but {} were given".format(len(args)))
    
    def func_decs(self):
        print("Tets")
        return "HI"

@dc.new_method(MyClass)
def func(self):
    return '3'


a = MyClass("EF")
print(a.func())
print(a.x)
a.x =5
print(a.x)
def f():
    print('in function')
    return ('function returned')
print(a.__dict__)
# a.new_method(f())
# print(a.__dict__)
# a.func_decs()
#a.func_dec(lambda x:print x) (10)

#a.new_method()