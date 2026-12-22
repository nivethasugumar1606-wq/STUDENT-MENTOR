@echo off
TITLE SIET-LMS + InternHub Launcher
cd /d "%~dp0"

echo [1/2] Starting InternHub backend (Node, port 5001)...
cd internhub_backend
if not exist node_modules ( call npm install )
start "InternHub Backend (5001)" cmd /k node src/server.js
cd ..

echo [2/2] Starting SIET-LMS backend (Flask, port 5000 and port 8080)...
cd backend
pip install -r requirements.txt
start "Port 8080 Proxy" /min cmd /c python proxy_8080.py
start "" cmd /c "timeout /t 3 /nobreak >nul & start http://localhost:5000"
python app.py
