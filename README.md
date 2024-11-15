# WhyEnf instrumentation library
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

### evaluation of case study
To run the MiniTwitter application case study, see ```MiniTwitter_case_study```



