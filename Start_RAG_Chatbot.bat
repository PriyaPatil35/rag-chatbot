@echo off
cd /d "C:\Users\hp\OneDrive\Desktop\RAG Chatbot"

call venv\Scripts\activate

start "FastAPI Server" cmd /k "uvicorn api:app --reload"

timeout /t 5 /nobreak > nul

start "Streamlit App" cmd /k "streamlit run streamlit_app.py"

exit