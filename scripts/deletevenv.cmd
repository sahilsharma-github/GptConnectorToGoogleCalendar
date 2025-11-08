REM Deactivate if active
if exist testenv\Scripts\deactivate.bat (
    call testenv\Scripts\deactivate.bat
)

REM Delete the virtual environment directory
if exist testenv (
    rmdir /s /q testenv
    echo Virtual environment 'testenv' deleted successfully.
) else (
    echo Virtual environment 'testenv' does not exist.
)