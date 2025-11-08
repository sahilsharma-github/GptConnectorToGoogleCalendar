REM create virtual env
call python3 -m venv testenv

REM activate
call testenv\Scripts\activate


call python3 -m pip install --upgrade pip
REM version frozen in requirements.txt file
pip install -r scripts\requirements.txt
