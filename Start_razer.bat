@echo off
title Razer Commander - Bootloader
echo [1/3] Verifica installazione Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERRORE: Python non e installato o non e nel PATH.
    pause
    exit
)

echo [2/3] Controllo e installazione moduli necessari...
python -m pip install --upgrade pip
python -m pip install mido python-rtmidi requests pyautogui psutil GPUtil pycaw comtypes Pillow pynput pywin32 keyboard numpy ctypes pystray Pillow PyQt6.QtCore playsound pyautogui pystray threading psutil pythoncom random GPutil

echo [3/3] Avvio del programma...
cls
python main.pyw
pause