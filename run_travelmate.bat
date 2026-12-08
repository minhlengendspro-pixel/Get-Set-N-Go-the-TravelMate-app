@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"

echo =====================================================
echo    TravelMate AI (Get-Set-N-Go) - Khoi chay 1-Click
echo =====================================================

if not exist "backend\.venv\Scripts\python.exe" (
    echo [LOI] Chua tim thay backend\.venv\Scripts\python.exe
    echo Vui long chay lenh sau truoc:
    echo   powershell -ExecutionPolicy Bypass -File setup.ps1
    pause
    exit /b 1
)

if not exist "frontend\.venv\Scripts\python.exe" (
    echo [LOI] Chua tim thay frontend\.venv\Scripts\python.exe
    echo Vui long chay lenh sau truoc:
    echo   powershell -ExecutionPolicy Bypass -File setup.ps1
    pause
    exit /b 1
)

if not exist "backend\.env" (
    if exist ".env" (
        echo [INFO] Dang sao chep .env sang backend\.env...
        copy /Y ".env" "backend\.env" >nul
    ) else (
        echo [LOI] Chua tim thay backend\.env hoac .env!
        echo Hay sao chep .env.example thanh backend\.env va dien MONGO_URI MongoDB Atlas.
        pause
        exit /b 1
    )
)

set "APP_ENV=production"
set "BACKEND_BASE_URL=http://127.0.0.1:8000"

echo [1/3] Dang khoi dong Backend FastAPI (Port 8000)...
start "TravelMate Backend" cmd /k ""%CD%\backend\.venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000"

echo [2/3] Dang cho Backend san sang...
set "READY=0"
for /L %%i in (1,1,20) do (
    if "!READY!"=="0" (
        "backend\.venv\Scripts\python.exe" -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/', timeout=1)" >nul 2>&1
        if not errorlevel 1 (
            set "READY=1"
        ) else (
            timeout /t 1 /nobreak >nul
        )
    )
)

if "!READY!"=="0" (
    echo [CANH BAO] Backend chua phan hoi sau 20 giay. Hay kiem tra cua so "TravelMate Backend" xem co loi ket noi MongoDB Atlas hay khong.
) else (
    echo [OK] Backend da san sang!
)

echo [3/3] Dang khoi dong Frontend Streamlit (Port 8501)...
start "TravelMate Frontend" cmd /k ""%CD%\frontend\.venv\Scripts\python.exe" -m streamlit run frontend\app.py --server.port 8501"

echo.
echo -----------------------------------------------------
echo   Frontend UI : http://localhost:8501
echo   Backend Docs: http://127.0.0.1:8000/docs
echo   Health Check: http://127.0.0.1:8000/health
echo -----------------------------------------------------
echo Dong 2 cua so "TravelMate Backend" va "TravelMate Frontend" de dung ung dung.
endlocal
