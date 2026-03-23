import subprocess, os, sys, threading
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)
sys.path.append(BASE_DIR)
import mido, requests, time, keyboard, win32gui, win32con, ctypes, pyautogui, pystray, threading
import config, audio_utils, effects_engine
from PIL import Image, ImageDraw
from ui_module import OSD
ICON_PATH = os.path.join(BASE_DIR, "ni_logo.png")
# Se il programma crasha, scriverà il motivo in 'errore_log.txt' nella tua cartella
sys.stderr = open(os.path.join(BASE_DIR, "errore_log.txt"), "w")
last_knob_14_val = -1
last_knob_16_val = -1
ICON_PATH = os.path.join(os.path.dirname(__file__), "ni_logo.png")
def connect_to_razer():
    """ Tenta la connessione UNICA a Razer Synapse """
    url = "http://localhost:54235/razer/chromasdk"
    payload = {
        "title": "M32_Commander_V3",
        "description": "MIDI Interface",
        "author": {"name": "Valle"},
        "device_supported": ["keyboard"],
        "category": "application"
    }
    try:
        response = requests.post(url, json=payload, timeout=2)
        if response.status_code == 200:
            config.razer_uri = response.json().get('uri')
            return True
        return False
    except Exception as e:
        print(f"❌ Errore critico Razer: {e}")
        return False

def set_glass_effect(hwnd, mode):
    """ 
    Applica l'effetto Mica (2), Acrylic (3) o Tabbed (4) su Windows 11.
    Richiede dwmapi.dll (config.dwmapi).
    """
    try:
        # 1. Imposta il tipo di sfondo (DWMWA_SYSTEMBACKDROP_TYPE = 38)
        attribute = 38 
        value = ctypes.c_int(mode)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)
        )
        
        # 2. Forza la Dark Mode per far risaltare l'effetto (DWMWA_USE_IMMERSIVE_DARK_MODE = 20)
        dark_mode = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, 20, ctypes.byref(dark_mode), ctypes.sizeof(dark_mode)
        )
    except Exception as e:
        print(f"⚠️ Errore DWM: {e}")

def setup_tray(osd):
    """ Crea l'icona nella System Tray con il logo NI """
    try:
        if os.path.exists(ICON_PATH):
            image = Image.open(ICON_PATH)
        else:
            # Crea un'icona quadrata nera di emergenza se manca il file
            image = Image.new('RGB', (64, 64), (0, 0, 0))
        
        def quit_action(icon, item):
            icon.stop()
            os._exit(0) # Chiude tutto il processo

        menu = pystray.Menu(
            pystray.MenuItem("M32 Commander: ONLINE", lambda: None, enabled=False),
            pystray.MenuItem("Esci", quit_action)
        )

        icon = pystray.Icon("M32_Commander", image, "M32 Commander", menu)
        icon.run()
    except Exception as e:
        print(f"Errore Tray: {e}")
# --- LOGICA MIDI ---
def midi_worker(osd):
    # Dichiariamo l'uso delle variabili globali per permettere l'aggiornamento dei valori
    global last_knob_14_val, last_knob_16_val
    
    port_name = next((p for p in mido.get_input_names() if 'M32' in p), None)
    if not port_name: 
        print("❌ Tastiera M32 non trovata!")
        return

    with mido.open_input(port_name) as inport:
        osd.update("M32 COMMANDER", "SYSTEM ONLINE")
        
        for msg in inport:
            if msg.type == 'control_change':
                
                # --- KNOB 1: VOLUME MASTER ---
                if msg.control == 1:
                    val = round((msg.value / 127.0) * 100)
                    audio_utils.set_and_get_volume(val)
                    config.current_volume_level = val
                    osd.update("VOLUME", f"{val}%")

                # --- KNOB 14: CYCLE WALLPAPER (Sempre Next) ---
                elif msg.control == 14:
                    wp_path = r"C:\Program Files (x86)\Steam\steamapps\common\wallpaper_engine\wallpaper64.exe"
                    if last_knob_14_val == -1:
                        last_knob_14_val = msg.value
                        continue
                    
                    if abs(msg.value - last_knob_14_val) >= 12: # Tolleranza alta
                        if os.path.exists(wp_path):
                            subprocess.Popen([wp_path, "-control", "nextWallpaper"], creationflags=0x08000000)
                            osd.update("WALLPAPER", "CYCLING... 🔄")
                        last_knob_14_val = msg.value

                # --- KNOB 15: CHROMA FX SELECTOR ---
                elif msg.control == 15:
                    # Divide lo slider in 4 zone (0-3)
                    new_id = int((msg.value / 128) * 4) 
                    config.current_effect_id = new_id
                    names = ["OFF", "STARLIGHT", "VISUALIZER", "RAINBOW"]
                    osd.update("CHROMA FX", f"MODE: {names[new_id]}")

                # --- KNOB 16: DESKTOP SWITCHER ---
                elif msg.control == 16:
                    if last_knob_16_val == -1:
                        last_knob_16_val = msg.value
                        continue

                    diff = msg.value - last_knob_16_val
                    if abs(diff) >= 15: # Soglia per cambio desktop
                        if diff > 0:
                            pyautogui.hotkey('ctrl', 'win', 'right')
                            osd.update("DESKTOP", "NEXT ➡️")
                        else:
                            pyautogui.hotkey('ctrl', 'win', 'left')
                            osd.update("DESKTOP", "PREV ⬅️")
                        last_knob_16_val = msg.value

                # --- KNOB 18: GLASS ENGINE (Invertito) ---
                elif msg.control == 18:
                    hwnd = win32gui.GetForegroundWindow()
                    # 0=Tabbed(4), 127=Mica(2)
                    mode = 4 - int((msg.value / 128) * 3)
                    if mode < 2: mode = 2
                    
                    set_glass_effect(hwnd, mode) # Assicurati che sia definita nel tuo script
                    
                    alpha = int(150 + (msg.value / 127) * 105)
                    style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
                    win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE, style | win32con.WS_EX_LAYERED)
                    win32gui.SetLayeredWindowAttributes(hwnd, 0, alpha, win32con.LWA_ALPHA)
                    
                    names = {2: "Mica", 3: "Acrylic", 4: "Tabbed"}
                    osd.update("GLASS ENGINE", f"{names.get(mode)} | {alpha}")

            # --- GESTIONE NOTE (MUSICA E STATUS) ---
            elif msg.type == 'note_on':
                # Nota 42, 43, 44 per la musica
                if msg.note == 42: pyautogui.press('prevtrack'); osd.update("MUSIC", "⏮️ PREV")
                elif msg.note == 43: pyautogui.press('playpause'); osd.update("MUSIC", "⏯️ PLAY/PAUSE")
                elif msg.note == 44: pyautogui.press('nexttrack'); osd.update("MUSIC", "⏭️ NEXT")
                # Nota 41 per FXSound
                elif msg.note == 41: 
                    import keyboard
                    keyboard.press_and_release('ctrl+shift+q')
                    osd.update("FXSOUND", "TOGGLE")
                elif msg.note == 72:
                    v = config.current_volume_level
                    sdk = "READY" if config.razer_uri else "OFFLINE"
                    osd.update("M32 STATUS", f"SDK: {sdk} | VOL: {v}%", duration=4000)

def on_closing():
        print("🧹 Pulizia sistema in corso...")
        try:
            # 1. Reset dell'ultima finestra attiva (opzionale, resetta quella sotto il mouse)
            hwnd = win32gui.GetForegroundWindow()
            # Ripristina Modo 1 (Default) e Alpha 255
            set_glass_effect(hwnd, 1)
            win32gui.SetLayeredWindowAttributes(hwnd, 0, 255, win32con.LWA_ALPHA)
            
            # 2. Spegni i LED Razer
            if config.razer_uri:
                requests.delete(config.razer_uri, timeout=1)
        except:
            pass
        app.root.destroy()

    # Imposta il comando di chiusura sulla finestra OSD
        app.root.protocol("WM_DELETE_WINDOW", on_closing)
        
        threading.Thread(target=setup_tray, args=(app,), daemon=True).start()
        print("🚀 Sistema avviato correttamente.")
        app.root.mainloop()

if __name__ == "__main__":
    app = OSD()
    
    print("--- Tentativo Connessione Razer (Porta 54235) ---")
    try:
        r = requests.post("http://localhost:54235/razer/chromasdk", 
            json={
                "title": "M32_Commander",
                "description": "MIDI Engine",
                "author": {"name": "DJ", "contact": "dj@mail.com"},
                "device_supported": ["keyboard"],
                "category": "application"
            }, timeout=2)
        
        res = r.json()
        if "uri" in res:
            # PUNTO CRITICO: Salviamo nel config globale
            config.razer_uri = res.get("uri")
            print(f"✅ RAZER CONNESSO: {config.razer_uri}")
        else:
            print(f"❌ Risposta Razer incompleta: {res}")
    except Exception as e:
        print(f"⚠️ Errore critico Razer: {e}")

    # Controlliamo se la connessione è avvenuta con successo tramite il config
    if config.razer_uri:
        # Funzione Heartbeat interna
        # Heartbeat Intelligente con Auto-Riconnessione
        def hb():
            while True:
                if config.razer_uri:
                    try:
                        # Tenta di mantenere viva la sessione
                        r = requests.put(f"{config.razer_uri}/heartbeat", timeout=1)
                        if r.status_code != 200:
                            raise Exception("Sessione scaduta")
                    except:
                        print("🔄 Connessione Razer persa. Tentativo di ripristino...")
                        # Se fallisce, prova a chiedere un nuovo URI
                        if connect_to_razer():
                            print(f"✨ Riconnesso! Nuovo URI: {config.razer_uri}")
                        else:
                            config.razer_uri = None # Segnala offline finché non riesce
                else:
                    # Se siamo offline, riprova a connetterti ogni 10 secondi
                    connect_to_razer()
                
                time.sleep(5)
        
        threading.Thread(target=hb, daemon=True).start()
        
        # Avviamo i thread passandogli l'app OSD dove serve
        threading.Thread(target=midi_worker, args=(app,), daemon=True).start()
        threading.Thread(target=effects_engine.animation_loop, daemon=True).start()
        threading.Thread(target=hb, daemon=True).start()
        
        print("🚀 Sistema avviato correttamente.")
        app.root.mainloop()
    else:
        print("❌ Impossibile avviare senza sessione Razer. Verifica che Synapse sia aperto.")
        time.sleep(5)
    threading.Thread(target=setup_tray, args=(app,), daemon=True).start()
    
    # Avviamo i tuoi thread soliti
    threading.Thread(target=midi_worker, args=(app,), daemon=True).start()
    threading.Thread(target=effects_engine.animation_loop, daemon=True).start()
    
    print("🚀 Sistema avviato in Tray Mode.")
    app.root.mainloop()