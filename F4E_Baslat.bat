@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo F4E Masaustu Uygulamasi (PyQt5) baslatiliyor...
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" desktop\main.py
) else (
    python desktop\main.py
)
