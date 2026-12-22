@echo off
title RAG Chatbot Launcher

cd /d "C:\Users\hp\OneDrive\Desktop\RAG Chatbot"

echo ==========================================
echo        RAG CHATBOT STARTING...
echo ==========================================
echo.

if not exist "venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found!
    echo.
    echo Expected:
    echo C:\Users\hp\OneDrive\Desktop\RAG Chatbot\venv
    echo.
    pause
    exit /b 1
)

echo Starting FastAPI...
start "RAG Chatbot - FastAPI" cmd /k ""venv\Scripts\python.exe" -m uvicorn api:app --reload"

timeout /t 5 /nobreak >nul

echo Starting Streamlit...
start "RAG Chatbot - Streamlit" cmd /k ""venv\Scripts\python.exe" -m streamlit run streamlit_app.py"

echo.
echo ==========================================
echo        RAG CHATBOT STARTED
echo ==========================================
echo.
echo FastAPI:
echo http://127.0.0.1:8000
echo.
echo FastAPI Docs:
echo http://127.0.0.1:8000/docs
echo.
echo Streamlit:
echo http://localhost:8501
echo.
echo Keep the two command windows open.
echo ==========================================

exit