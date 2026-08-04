@echo off
set PYTHONHOME=
cd /d "Standalone-Backend-API-with-Auth-Tests-and-Docs"
rmdir /s /q .venv 2>nul
"C:\Users\zakir\AppData\Local\Python\pythoncore-3.14-64\python.exe" -m venv .venv
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -e ".[dev]"
echo === DONE ===
