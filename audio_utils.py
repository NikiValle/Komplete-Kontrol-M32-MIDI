import subprocess, keyboard
import os

# Ottieni il percorso di nircmd.exe nella stessa cartella dello script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
NIRCMD = os.path.join(BASE_DIR, "nircmd.exe")

def set_and_get_volume(target_percent):
    """ Imposta il volume (0-100) """
    try:
        nircmd_value = int((target_percent / 100) * 65535)
        # Cambia il volume in modo asincrono
        subprocess.Popen([NIRCMD, "setsysvolume", str(nircmd_value)], 
                         creationflags=0x08000000) # CREATE_NO_WINDOW
        return target_percent
    except:
        return target_percent

def get_windows_volume():
    """ 
    Ritorna il volume attuale. 
    Nota: NirCmd non legge facilmente il volume in output testuale, 
    quindi usiamo il valore salvato nel config per coerenza 100%.
    """
    import config
    return getattr(config, 'current_volume_level', 0)
def toggle_fxsound():
    """ Invia la scorciatoia Ctrl+Shift+Q per FXSound """
    keyboard.press_and_release('ctrl+shift+q')