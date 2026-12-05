@echo off
cd /d "%~dp0backend"
"%~dp0venv\Scripts\python.exe" auto_student.py > "%~dp0auto_student.log" 2>&1
