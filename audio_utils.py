import subprocess
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
NIRCMD = os.path.join(BASE_DIR, "nircmd.exe")
def set_global_volume(target_percent):
    try:
        nircmd_value = int((target_percent / 100) * 65535)
        subprocess.Popen([NIRCMD, "setsysvolume", str(nircmd_value)], 
                         creationflags=0x08000000)
        return target_percent
    except:
        return target_percent
def set_app_volume(target_percent, app_process="ZenlessZoneZero.exe"):
    try:
        decimal_volume = target_percent / 100.0
        subprocess.Popen([NIRCMD, "setappvolume", app_process, str(decimal_volume)], 
                         creationflags=0x08000000)
    except Exception as e:
        print(f"Errore impostazione volume app: {e}")
def get_windows_volume():
    import config
    return getattr(config, 'current_volume_level', 0)
def toggle_fxsound():
    import pyautogui
    pyautogui.hotkey('ctrl', 'shift', 'q')