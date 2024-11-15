# WhyEnf instrumentation library
This repository contains the instrumentation library used to evaluate the enforcer WhyEnf. 
### Setup
1. download the WhyEnf enforcer from the following repository: https://github.com/runtime-enforcement/whyenf.git 
2. specify the handlers and the mappings that invoke the handlers in the application
3. import the mappings of handlers to the file ```runThreads.py``` 
4. instrument the models and urlpatterns by specifying which actions you want to intercept 
5. specify the enforcer, formula and signature when running ```manage.py```

### evaluation of case study
To run the MiniTwitter application case study example, see [MiniTwitter_case_study](https://gitlab.inf.ethz.ch/skrstic/proactive-enforcement-library/-/tree/main/miniTwitter_case_study?ref_type=heads)



