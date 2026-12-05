@echo off
cd /d "%~dp0backend"
set FLASK_ENV=production
set FLASK_DEBUG=0
"%~dp0venv\Scripts\python.exe" -c "from app import create_app; app = create_app(); app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)" > "%~dp0server.log" 2>&1
