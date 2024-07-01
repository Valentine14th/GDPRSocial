from instrumentorThread import Instrument
from loggerThread import Logger, mapping, schema#, run_ocaml_program
from enforcerRunnerThreading import monitoring, timing, send
from enforcerRW import *
from ex_ORM import Twit
command_reac2 = [
        '/home/lh/whyenf/bin/whymon.exe',
        '-mode', 'enforce',
        '-sig', '/home/lh/whyenf/examples/enforcement/paper/case_study/arfelt.sig',
        '-formula', '/home/lh/whyenf/examples/enforcement/paper/case_study/formulae_whyenf/arfelt_5_information.mfotl',
    ]
command_reac3 = [
    '/home/lh/whyenf/bin/whymon.exe',
    '-mode', 'enforce',
    '-sig', '/home/lh/whyenf/examples/enforcement/paper/case_study/arfelt.sig',
    '-formula', '/home/lh/whyenf/examples/enforcement/paper/case_study/formulae_whyenf/arfelt_3_lawfulness.mfotl',
]
command_limitation = [
    '/home/lh/whyenf/bin/whymon.exe',
    '-mode', 'enforce',
    '-sig', '/home/lh/whyenf/examples/enforcement/paper/case_study/arfelt.sig',
    '-formula', '/home/lh/whyenf/examples/enforcement/paper/case_study/formulae_whyenf/arfelt_2_limitation.mfotl',
]
caused = []
supressed = []
logger = Logger(mapping, schema)
instr_dec = Instrument(mapping, logger, supressed, caused)
@instr_dec
# @Instrument(mapping, logger, supressed, caused, '')
#example class to be decorated
class Foo:
    def __init__(self):
        self.name = 'hello'
    # def __del__(self):
    #     print('deleting instance of Foo')
    def func(self, *arg, **kwargs):
        print ('method')
        def inner():
            print('inner')
        inner()
        self.triv()
        return 'inner'
    def triv(self, *args, **kwargs):
        print(args)
        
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
        def func2(self, *arg, **kwargs):
            print('func2')
            return 'func2'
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

def main():
    # logger.initialize(command_reac3, run_foo_methods)
    logger.initialize(command_reac3, run_ORM)
    # instr = Instrument(mapping, logger, supressed, caused, '')
    # decorated_foo = instr(Foo)
    # await run_foo_methods(decorated_foo)
def run_ORM():
    a = Twit()
    print(a.author)
    print(a.save)
    print('--------------')
    logger.timerflag.set()
    
def run_foo_methods():
    # print('--------------')
    print('--------------')
    # instance = decorated_foo()
    # subclass_instance = instance.SubclassFoo()
    b = Foo()
    c = Foo().SubclassFoo 
    # await subclass_instance.func2('ACCOUNT', '14a-212', '14a-214')
    # await instance.func('ACCOUNT', '14a-211', '14a-211')
    # print(await instance.func('ACCOUNT','14a-210', '14a-210'), '\n')
    # print(await instance.func('ACCOUNT','14a-213', '14a-213'), '\n')
    # logger.written.set()
    # print(instance.x)
    # print(instance.name)
    # x = await 
    # print(await isntance.func('ACCOUNT','14a-211', '14a-211'), '\n')    # c = Foo.SubclassFoo()
    # print('--------------')
    # print(b.name, '\n')
    # # b.name = 'newname'
    # # print()
    # # print(b.name, '\n')
    # # del b.name
    
    print(b.x)
    print(c.func2('ACCOUNT', '14a-178', '14a-179'), '\n')
    print(b.func('ACCOUNT','14a-211', '14a-211'), '\n')
    print(b.func('ACCOUNT','14a-210', '14a-210'), '\n')
    print('--------------')
    del b
    # instr_dec.check_attr('Foo', 'x', 'read')
    
    # print(b.func('ACCOUNT','14a-212', '14a-212'), '\n')
    # print(b.name)
    # print(b.func('ACCOUNT','14a-213', '14a-213'), '\n')
    # print(b.func('ACCOUNT','14a-214', '14a-214'), '\n')
    print('--------------')
    logger.timerflag.set()

if __name__ == "__main__":
    main()    
