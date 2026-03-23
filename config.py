import ctypes

# Stato Globale (Condiviso tra i file)
current_effect_id = 0 
razer_uri = None
current_volume_level = 0 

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