@echo off
cd /d "%~dp0backend"
"%~dp0venv\Scripts\python.exe" auto_login.py > "%~dp0auto_login.log" 2>&1
