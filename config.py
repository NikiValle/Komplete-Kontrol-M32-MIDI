import ctypes, subprocess, os

# Stato Globale (Condiviso tra i file)
current_effect_id = 0 
razer_uri = None
current_volume_level = 0 
# In config.py
show_monitor_menu = False
last_monitor_update = 0
# UI Settings (Angolo alto a destra)
OSD_BG = "#111"
OSD_ACCENT = "#00FF90"
OSD_GEOMETRY = "400x180+1450+50" 

# Costanti Windows
DWMWA_SYSTEMBACKDROP_TYPE = 38
dwmapi = ctypes.windll.dwmapi
# Aggiungi o aggiorna queste righe in config.py
current_volume_level = 50  # Valore 0-100
current_effect_id = 0      # 0: OFF, 1: STARLIGHT, ecc.
razer_uri = None
# In config.py
last_press_time = 0
last_press_pos = (3, 11) # Centro di default (riga, colonna)
is_pressing = False
active_ripples = []

# --- Repo / r2modman headless launch ---
# Percorso completo a repo.exe (se vuoto, può usare env REPO_EXE)
REPO_EXE_PATH = r"C:\Program Files (x86)\Steam\steamapps\common\REPO\REPO.exe"
# Argomenti di avvio generati da r2modman per "Launching the game from outside the mod manager"
# Può essere stringa incollata (consigliato) o lista di stringhe.
# Se vuoto, può usare env REPO_R2_LAUNCH_ARGS
REPO_R2_LAUNCH_ARGS = r'--doorstop-enabled true --doorstop-target-assembly "C:\Users\Nicola Valle\AppData\Roaming\r2modmanPlus-local\REPO\profiles\Mods\BepInEx\core\BepInEx.Preloader.dll"'
# Cartella di lavoro per Repo (se vuoto usa la cartella dell'exe)
REPO_WORKING_DIR = r""

# Se auto-detect appmanifest fallisce, imposta qui l'AppID Steam di REPO
REPO_STEAM_APPID = "3241660"
APPS = {
    "STEAM": r"C:\Program Files (x86)\Steam\steam.exe",
    "OPERA": r"C:\Users\IL_TUO_UTENTE\AppData\Local\Programs\Opera\launcher.exe", # Esempio tipico
    "VS_CODE": r"C:\Users\IL_TUO_UTENTE\AppData\Local\Programs\Microsoft VS Code\Code.exe"
}

def launch_app(app_name):
    path = APPS.get(app_name)
    if path and os.path.exists(path):
        subprocess.Popen(path) # Popen apre il programma senza bloccare lo script Python
        return True
    return False