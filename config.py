import ctypes, subprocess, os, json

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

# Valori di default (devono essere definiti prima di load_config)
NOTE_MAPPINGS = {
    45: "Zenless Zone Zero", 46: "YouTube Music", 47: "Discord", 
    48: "Repo (Steam)", 49: "Opera GX",
    41: "FXSound", 42: "Musica: Indietro", 43: "Musica: Play/Pause", 44: "Musica: Avanti", 51: "Forza Horizon 6",
}

KNOB_MAPPINGS = {22: "YouTube Music.exe", 23: "Discord.exe", 24: "opera.exe", 26: "ZenlessZoneZero.exe"}

# --- MAPPATURE DINAMICHE ---
# Note MIDI (Tasti fisici) -> Funzione
SETTINGS_FILE = os.path.join(os.path.dirname(__file__), "config.json")

def load_config():
    """Carica le mappature da file JSON"""
    if not os.path.exists(SETTINGS_FILE): 
        return
    try:
        with open(SETTINGS_FILE, "r") as f:
            data = json.load(f)
            # Convertiamo le chiavi da stringa a intero
            if "NOTE_MAPPINGS" in data:
                NOTE_MAPPINGS.update({int(k): v for k, v in data["NOTE_MAPPINGS"].items()})
            if "KNOB_MAPPINGS" in data:
                KNOB_MAPPINGS.update({int(k): v for k, v in data["KNOB_MAPPINGS"].items()})
        print("✅ Configurazioni caricate correttamente.")
    except Exception as e:
        print(f"Errore caricamento settings: {e}")

def save_config():
    """Salva le mappature attuali su file JSON"""
    data = {
        "NOTE_MAPPINGS": {str(k): v for k, v in NOTE_MAPPINGS.items()},
        "KNOB_MAPPINGS": {str(k): v for k, v in KNOB_MAPPINGS.items()}
    }
    try:
        with open(SETTINGS_FILE, "w") as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        print(f"Errore salvataggio settings: {e}")

# Espansione range richiesti (14-29 e 102-117) per i knobs se non mappati
for _k in sorted([1] + list(range(14, 30)) + list(range(102, 118))):
    if _k not in KNOB_MAPPINGS:
        KNOB_MAPPINGS[_k] = "Nessuna"

# Carica salvataggi all'avvio
load_config()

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