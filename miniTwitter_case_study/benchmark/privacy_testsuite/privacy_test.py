import sys
import os

from tester import Tester
from reporter import Reporter

if __name__ == '__main__':

    assert(len(sys.argv) > 3)
    
    baseline = __import__(f'drivers.{sys.argv[1]}', globals(), locals(), [sys.argv[1]])

    will_test = True
    will_generate = True
    folder = None
    bs = None
    policy = None
    sig = None
    exe = None

    for i in range(2, len(sys.argv), 2):
        if sys.argv[i] == '-o':
            if sys.argv[i+1] == 'test':
                will_generate = False
            elif sys.argv[i+1] == 'generate':
                will_test = False
        if sys.argv[i] == '-f':
            folder = sys.argv[i+1]
        if sys.argv[i] == '-b':
            bs = sys.argv[i+1]
        # if sys.argv[i] == '-p':
        #     policy = sys.argv[i+1]
        if sys.argv[i]=='-formula':
            policy = sys.argv[i+1]
        if sys.argv[i]=='-sig':
            sig = sys.argv[i+1]
        if sys.argv[i]=='-exe':
            exe = sys.argv[i+1]
            
            
    t = Tester(sys.argv[1], baseline.Application, Reporter, folder, policy, sig, exe)

    if will_test:
        print(f"starting to will_test with folder {folder}")

        t.test(folder=folder)
        print(f"ending to will_test with folder {folder}")

    # if will_generate:
    #     print(f"generating called for tester")
    #     if t.reporter is None:
    #         print(f"reporter is none, trying to load")
    #         t.load()
    #         print(f"loaded reporter")
    #     print(f"generating called with bs {bs}")
    #     t.generate(baseline=bs)
    #     print(f"generating ended")
