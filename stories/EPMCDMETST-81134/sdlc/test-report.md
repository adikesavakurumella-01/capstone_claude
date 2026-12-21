Result: PASSED
Tested SHA: dff6e60e92a8347b3500d9a5102706ff0f53bb89
Command: pytest stories/ --cov=src --cov-report=term-missing --html=playwright-report/index.html --self-contained-html -v --tb=short
Counts: passed 211, failed 0
Coverage: 96%
Playwright report: playwright-report/index.html

=============================== tests coverage ================================
_______________ coverage: platform win32, python 3.11.9-final-0 _______________

Name                  Stmts   Miss  Cover   Missing
---------------------------------------------------
src\__init__.py           0      0   100%
src\api.py              108      2    98%   58-59
src\db.py                37      0   100%
src\generator.py         44      2    95%   72-73
src\ingestion.py         86      7    92%   38, 66, 68-69, 71, 85, 132
src\lh_extractor.py     117      0   100%
src\models.py            60      3    95%   39, 53, 67
src\transformer.py       33      2    94%   59-60
src\validator.py        127      9    93%   70, 74, 85, 151, 155, 166-167, 211, 219
---------------------------------------------------
TOTAL                   612     25    96%
- Generated html report: file:///C:/Users/adikesava_gangadhark/claude_capstone/playwright-report/index.html -
============================ 211 passed in 28.31s =============================
