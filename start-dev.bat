@echo off
echo ========================================
echo  Email Agent Assistant - Development
echo ========================================
echo.

echo Starting Backend Server...
start "Email Agent Backend" cmd /k "cd backend && .venv\Scripts\activate && uvicorn app.main:app --reload --port 8000"

echo Waiting for backend to initialize...
timeout /t 3 /nobreak > nul

echo Starting Frontend Server...
start "Email Agent Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo ========================================
echo  Services Starting...
echo ========================================
echo.
echo  Backend:  http://localhost:8000
echo  Frontend: http://localhost:3000
echo  API Docs: http://localhost:8000/docs
echo.
echo  Close this window or press any key to exit.
echo  (Services will continue running in their windows)
echo ========================================
pause > nul
