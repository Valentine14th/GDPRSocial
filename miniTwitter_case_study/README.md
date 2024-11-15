# WhyEnf case study
This repository contains the instrumentation library used to evaluate the enforcer WhyEnf. 
### Setup
1. download the WhyEnf enforcer from the following repository: https://github.com/runtime-enforcement/whyenf.git 
2. specify the handlers and the mappings that invoke the handlers in the application
3. import mappings of handlers to the file ```runThreads.py``` 
4. instrument the models and urlpatterns by specifying which actions you want to intercept 
5. specify the enforcer, formula and signature when running ```manage.py```

example run:
```
manage.py runserver --noreload -exe=whyenf2/bin/whyenf.exe -sig=examples/example_sig.sig -formula=examples/consent.mfotl
```
### Data 
The data for the data of the paper can be found in the folders [logs](https://gitlab.inf.ethz.ch/skrstic/proactive-enforcement-library/-/tree/main/miniTwitter_case_study/logs?ref_type=heads) and [plots]()





