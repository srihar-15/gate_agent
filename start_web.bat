@echo off
echo Starting StudyControlAgent Web System...
call .\.venv\Scripts\activate.bat
python -m uvicorn server:app --reload --port 8000
pause
