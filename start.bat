@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem ---- Optional email OTP (see SETUP.md): remove "rem" and fill in ----
rem set SMTP_USER=yourname@gmail.com
rem set SMTP_PASS=your-16-letter-app-password
rem ---- Test mode: payments are simulated on this PC. REMOVE these 2 lines (DEMO_PAYMENTS, SHOW_OTP) when you go live. ----
set DEMO_PAYMENTS=1
set SHOW_OTP=1
rem set ADMIN_CONTACTS=your-email@gmail.com
set PY=python
where python >nul 2>nul || set PY=py
%PY% --version >nul 2>nul
if errorlevel 1 (
  echo Python sapadla nahi. Python install kara - "Add python.exe to PATH" tick karun.
  pause
  exit /b
)
if not exist .venv\ok.txt (
  echo Pahilyandach setup hot aahe, 2-3 minute lagtil. Internet chalu pahije...
  %PY% -m venv .venv
  .venv\Scripts\python -m pip install -r requirements.txt
  if errorlevel 1 (
    echo Setup fail zala. Internet tapasa ani parat start.bat chalva.
    pause
    exit /b
  )
  echo ok> .venv\ok.txt
)
echo.
echo ==== TableQR suru zala ====
echo PC var:   http://localhost:3000
echo Phone var (same WiFi): http://PC-IP:3000   [PC-IP = khali dilela IPv4]
ipconfig | findstr /i "IPv4"
echo Ha window band karu naka. Band kelyavar site band hoil.
start "" http://localhost:3000
.venv\Scripts\python app.py
pause
