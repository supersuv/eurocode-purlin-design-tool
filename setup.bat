@echo off
cd /d "%~dp0"
title Purlin Design Tool
echo.
echo ============================================
echo   Eurocode Purlin Design Tool - Starting...
echo ============================================
echo.
start http://localhost:8501
python -m streamlit run app.py --server.port 8501
echo.
pause