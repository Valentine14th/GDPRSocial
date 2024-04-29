from instrumentor import Instrument
from logger import Logger, mapping, schema#, run_ocaml_program
logger = Logger(mapping, schema)  
@Instrument(mapping, logger)
#example class to be decorated
class Foo:
    def __init__(self):
        self.name = 'hello'
    def func(self, *arg, **kwargs):
        print ('method')
        def inner():
            print('inner')
        inner()
        return 'inner'
    def triv(self, *args, **kwargs):
        print(args)
    x = 5
    # @property
    # def name(self):
    #     return self.__name
    # @name.setter
    # def name(self, value):
    #     self.__name = value
    
    # @name.deleter
    # def name(self):
    #     print(self.__name, "is deleted.")
    #     del self.__name 
    
    class SubclassFoo:
        def __init__(self):
            self.__name2 = 'hello2'
        def func2(self, *arg, **kwargs):
            print('func2')
            return '3'
        y = 1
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

# example 
