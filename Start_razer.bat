@echo off
title Razer Commander - Bootloader
echo [1/3] Verifica installazione Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERRORE: Python non e installato o non e nel PATH.
    pause
    exit
)
echo [2/3] Controllo moduli...
python -m pip install --upgrade pip
python -m pip install mido python-rtmidi requests pyautogui psutil GPUtil pycaw comtypes Pillow pynput pywin32 keyboard numpy pystray sounddevice
if %errorlevel% neq 0 (
    echo [!] Errore durante l'installazione dei moduli. Controlla la connessione internet.
    pause
)
echo [3/3] Avvio...
cls
python main.pyw
pause