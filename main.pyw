import os
import sys
import time
import random
import ctypes
import threading
import subprocess
import traceback
import shlex
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

def check_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

if not check_admin():
    # Se non è admin, riapre se stesso chiedendo i privilegi
    print("Richiesta privilegi amministratore...")
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1)
    sys.exit()
# Se il programma crasha, scriverà il motivo in 'errore_log.txt' nella tua cartella
_LOG_PATH = os.path.join(BASE_DIR, "errore_log.txt")


def _setup_logging():
    try:
        # append + line-buffering: non perdi i log se crasha presto
        log_f = open(_LOG_PATH, "a", buffering=1, encoding="utf-8", errors="replace")
        sys.stdout = log_f
        sys.stderr = log_f
        print("\n" + "=" * 80)
        print(time.strftime("START %Y-%m-%d %H:%M:%S"))
        print(f"Python: {sys.executable}")
        print(f"CWD: {os.getcwd()}")
    except Exception:
        # Se non riusciamo a loggare, non blocchiamo l'avvio.
        pass


def _show_fatal_dialog(title: str, message: str):
    # In .pyw non c'è console: usiamo una messagebox best-effort
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(title, message)
        root.destroy()
    except Exception:
        pass


_setup_logging()

try:
    import mido
    import requests
    import win32gui
    import win32con
    import pyautogui
    import pystray
    import psutil
    import pythoncom
    import GPUtil
    from PIL import Image
    from pynput import keyboard as pynput_keyboard
    from pycaw.pycaw import AudioUtilities

    import config
    import audio_utils
    import effects_engine
    from app_toggle import *  # noqa: F403
    from ui_module import OSD
except Exception as e:
    print("❌ Errore import iniziali:", repr(e))
    print(traceback.format_exc())
    _show_fatal_dialog(
        "M32 Commander - Errore avvio",
        "Errore durante gli import.\n"
        "Apri 'errore_log.txt' nella cartella del programma per i dettagli.",
    )
    raise


ICON_PATH = os.path.join(BASE_DIR, "ni_logo.png")
last_knob_14_val = -1
last_knob_16_val = -1
NOME_PROCESSO_YT = "YouTube Music.exe"
def _start_overlay():
    # Overlay è opzionale: se fallisce non deve far crashare main
    try:
        overlay_path = os.path.join(BASE_DIR, "overlay.py")
        if os.path.exists(overlay_path):
            subprocess.Popen([sys.executable, overlay_path], cwd=BASE_DIR, creationflags=0x08000000)
    except Exception as e:
        print("⚠️ Overlay non avviato:", repr(e))


def launch_r2modman_profile(profile_name: str = "Default", game: str | None = None) -> bool:
    """
    Avvia r2modman con un profilo specifico.
    Nota: r2modman supporta in alcune build argomenti tipo --profile <name>.
    Se l'argomento non è supportato, r2modman si aprirà comunque (profilo ultimo usato).
    """
    candidates: list[str] = []
    try:
        local = os.getenv("LOCALAPPDATA") or ""
        roaming = os.getenv("APPDATA") or ""
        program_files = os.getenv("ProgramFiles") or r"C:\Program Files"
        program_files_x86 = os.getenv("ProgramFiles(x86)") or r"C:\Program Files (x86)"

        candidates.extend(
            [
                os.path.join(local, "Programs", "r2modman", "r2modman.exe"),
                os.path.join(local, "Programs", "r2modmanPlus", "r2modmanPlus.exe"),
                os.path.join(local, "Programs", "r2modmanPlus", "r2modmanPlus-local.exe"),
                os.path.join(roaming, "r2modmanPlus", "r2modmanPlus.exe"),
                os.path.join(program_files, "r2modman", "r2modman.exe"),
                os.path.join(program_files_x86, "r2modman", "r2modman.exe"),
            ]
        )
    except Exception:
        pass

    exe_path = next((p for p in candidates if p and os.path.exists(p)), None)
    if not exe_path:
        return False


def _find_exe(candidates: list[str]) -> str | None:
    return next((p for p in candidates if p and os.path.exists(p)), None)


def _is_process_running(process_name: str) -> bool:
    pname = (process_name or "").lower()
    for proc in psutil.process_iter(["name"]):
        try:
            if proc.info["name"] and proc.info["name"].lower() == pname:
                return True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return False


def _kill_process_tree(process_name: str) -> bool:
    try:
        res = subprocess.run(
            f'taskkill /f /im "{process_name}" /t',
            shell=True,
            capture_output=True,
            text=True,
        )
        return res.returncode == 0
    except Exception as e:
        print("⚠️ taskkill error:", repr(e))
        return False


def _close_windows_by_title_keywords(keywords: list[str]) -> int:
    """Chiude finestre top-level il cui titolo contiene una delle keyword."""
    if not keywords:
        return 0
    kws = [k.lower() for k in keywords if k]
    closed = 0

    def _cb(hwnd, _):
        nonlocal closed
        try:
            if not win32gui.IsWindowVisible(hwnd):
                return True
            title = win32gui.GetWindowText(hwnd) or ""
            if not title:
                return True
            tl = title.lower()
            if any(k in tl for k in kws):
                # WM_CLOSE
                win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
                closed += 1
        except Exception:
            pass
        return True

    try:
        win32gui.EnumWindows(_cb, None)
    except Exception:
        return 0
    return closed


def restart_keyboard_process() -> None:
    """
    Riavvia il programma utilizzando il Task Scheduler per mantenere i privilegi Admin.
    Assicurarsi che il nome del task in schtasks corrisponda a quello creato.
    """
    try:
        play_audio("FAAH.mp3")
    except Exception:
        pass
        
    try:
        # Nome della task che hai creato nell'Utilità di Pianificazione
        # Se l'hai chiamata diversamente (es. "NeuroSync"), cambia questa stringa
        task_name = "M32Admin" 

        # Comando per forzare l'esecuzione della task immediatamente
        # /Run avvia il task, /TN è il nome del task
        subprocess.Popen(
            f'schtasks /run /tn "{task_name}"', 
            shell=True,
            stdout=subprocess.DEVNULL, 
            stderr=subprocess.DEVNULL
        )
        
    except Exception as e:
        print(f"Errore durante il riavvio via Scheduler: {e}")
        # Fallback nel caso lo scheduler fallisca (opzionale)
        entry = os.path.join(BASE_DIR, os.path.basename(sys.argv[0] or "main.pyw"))
        subprocess.Popen([sys.executable, entry], cwd=BASE_DIR)
        
    finally:
        # Uscita brutale per garantire che i thread MIDI/Razer vengano abbattuti
        os._exit(0)
def toggle_repo_direct(osd: OSD | None = None) -> str:
    """
    Prova ad aprire/chiudere Repo direttamente (senza r2modman).
    - Se il processo è attivo -> chiude + suono.
    - Se non è attivo -> prova a lanciarlo da percorsi tipici (Steam) o da env REPO_EXE.
    """
    repo_proc = "repo.exe"
    if _is_process_running(repo_proc):
        try:
            play_audio("FAAH.mp3")
        except Exception:
            pass
        ok = _kill_process_tree(repo_proc)
        return "CLOSED" if ok else "CLOSE_FAILED"

    env_path = os.getenv("REPO_EXE")
    candidates = []
    if env_path:
        candidates.append(env_path)

    # Percorsi tipici Steam (best-effort)
    candidates.extend(
        [
            r"C:\Program Files (x86)\Steam\steamapps\common\REPO\repo.exe",
            r"C:\Program Files (x86)\Steam\steamapps\common\Repo\repo.exe",
            r"C:\Program Files (x86)\Steam\steamapps\common\REPO\REPO.exe",
            r"C:\Program Files (x86)\Steam\steamapps\common\Repo\REPO.exe",
        ]
    )

    exe_path = _find_exe(candidates)
    if not exe_path:
        return "NOT_FOUND"

    try:
        subprocess.Popen([exe_path], creationflags=0x00000008 | 0x08000000)
        return "OPENED"
    except Exception as e:
        print("⚠️ Errore avvio Repo:", repr(e))
        print(traceback.format_exc())
        return "OPEN_FAILED"


def toggle_opera_gx() -> str:
    proc_names = ["opera.exe", "opera_gx.exe"]
    if any(_is_process_running(p) for p in proc_names):
        try:
            play_audio("FAAH.mp3")
        except Exception:
            pass
        ok = False
        for p in proc_names:
            ok = _kill_process_tree(p) or ok
        return "CLOSED" if ok else "CLOSE_FAILED"

    local = os.getenv("LOCALAPPDATA") or ""
    candidates = [
        os.path.join(local, "Programs", "Opera GX", "launcher.exe"),
        os.path.join(local, "Programs", "Opera GX", "opera.exe"),
        os.path.join(local, "Programs", "Opera", "launcher.exe"),
    ]
    exe_path = _find_exe(candidates)
    if not exe_path:
        return "NOT_FOUND"
    try:
        subprocess.Popen([exe_path], creationflags=0x00000008 | 0x08000000)
        return "OPENED"
    except Exception as e:
        print("⚠️ Errore avvio Opera:", repr(e))
        print(traceback.format_exc())
        return "OPEN_FAILED"


def toggle_repo_mods_headless(profile_name: str = "Mods") -> str:
    """
    Avvia Repo col profilo r2modman (senza aprire r2modman).
    Funziona SOLO se in config/env sono presenti i launch args generati da r2modman.
    """
    repo_proc = "repo.exe"
    if _is_process_running(repo_proc):
        try:
            play_audio("FAAH.mp3")
        except Exception:
            pass
        ok = _kill_process_tree(repo_proc)
        return "CLOSED" if ok else "CLOSE_FAILED"

    exe_path = getattr(config, "REPO_EXE_PATH", None) or os.getenv("REPO_EXE")
    if not exe_path or not os.path.exists(exe_path):
        return "NOT_FOUND"

    # Launch args come stringa (da incollare da r2modman) o lista
    raw_args = getattr(config, "REPO_R2_LAUNCH_ARGS", None) or os.getenv("REPO_R2_LAUNCH_ARGS")
    if not raw_args:
        return "ARGS_MISSING"

    if isinstance(raw_args, str):
        try:
            args = shlex.split(raw_args, posix=False)
        except Exception:
            # fallback naive
            args = raw_args.split()
    else:
        args = [str(a) for a in raw_args]

    # assicura profilo: se l'utente non l'ha già messo negli args, lo aggiungiamo
    low = " ".join(a.lower() for a in args)
    if "--r2profile" not in low and "--r2_profile" not in low:
        args.extend(["--r2profile", profile_name])

    cwd = getattr(config, "REPO_WORKING_DIR", None) or os.path.dirname(exe_path)
    try:
        subprocess.Popen([exe_path, *args], cwd=cwd, creationflags=0x00000008 | 0x08000000)
        return "OPENED"
    except Exception as e:
        print("⚠️ Errore avvio Repo (Mods):", repr(e))
        print(traceback.format_exc())
        return "OPEN_FAILED"


def _steam_default_path() -> str:
    # prova dal config prima
    try:
        p = getattr(config, "APPS", {}).get("STEAM")
        if p:
            return os.path.dirname(p)
    except Exception:
        pass
    return r"C:\Program Files (x86)\Steam"


def _steam_library_paths(steam_root: str) -> list[str]:
    """
    Ritorna i percorsi delle librerie Steam (root cartella libreria).
    Include sempre steam_root.
    """
    libs = [steam_root]
    vdf = os.path.join(steam_root, "steamapps", "libraryfolders.vdf")
    try:
        if os.path.exists(vdf):
            txt = open(vdf, "r", encoding="utf-8", errors="ignore").read()
            # match di: "path"  "D:\\SteamLibrary"
            for m in re.finditer(r'"path"\s*"([^"]+)"', txt):
                p = m.group(1).replace("\\\\", "\\")
                if p and p not in libs:
                    libs.append(p)
    except Exception:
        pass
    return libs


def _find_repo_steam_appid() -> str | None:
    """
    Trova l'appid di REPO leggendo i manifest Steam (appmanifest_*.acf).
    """
    # se impostato a mano, usa quello
    appid = getattr(config, "REPO_STEAM_APPID", "") or os.getenv("REPO_STEAM_APPID", "")
    if str(appid).strip():
        return str(appid).strip()

    steam_root = _steam_default_path()
    libs = _steam_library_paths(steam_root)

    # prima passata: match nome esatto REPO
    for lib in libs:
        steamapps = os.path.join(lib, "steamapps")
        if not os.path.isdir(steamapps):
            continue
        try:
            for fn in os.listdir(steamapps):
                if not (fn.startswith("appmanifest_") and fn.endswith(".acf")):
                    continue
                path = os.path.join(steamapps, fn)
                try:
                    content = open(path, "r", encoding="utf-8", errors="ignore").read().lower()
                except Exception:
                    continue
                if '"name"' in content and '"repo"' in content:
                    # estrai appid dal filename appmanifest_<id>.acf
                    m = re.match(r"appmanifest_(\d+)\.acf", fn)
                    if m:
                        return m.group(1)
        except Exception:
            continue
    return None


def toggle_repo_via_steam() -> str:
    """
    Avvia/chiude REPO passando da Steam (così Steam applica le launch options r2modman già configurate).
    """
    repo_proc = "repo.exe"
    if _is_process_running(repo_proc):
        try:
            play_audio("FAAH.mp3")
        except Exception:
            pass
        ok = _kill_process_tree(repo_proc)
        return "CLOSED" if ok else "CLOSE_FAILED"

    appid = _find_repo_steam_appid()
    if not appid:
        return "APPID_NOT_FOUND"

    steam_exe = getattr(config, "APPS", {}).get("STEAM") or os.path.join(_steam_default_path(), "steam.exe")
    if not steam_exe or not os.path.exists(steam_exe):
        return "STEAM_NOT_FOUND"

    try:
        subprocess.Popen([steam_exe, "-applaunch", str(appid)], creationflags=0x00000008 | 0x08000000)
        return "OPENED"
    except Exception as e:
        print("⚠️ Errore avvio Steam applaunch:", repr(e))
        print(traceback.format_exc())
        return "OPEN_FAILED"
def get_system_info():
    # 1. CPU: Media di tutti i core
    cpu_usage = psutil.cpu_percent()
    
    # 2. RAM: Percentuale utilizzata
    ram = psutil.virtual_memory()
    ram_usage = ram.percent
    
    # 3. GPU: Prendiamo la prima scheda video disponibile
    gpus = GPUtil.getGPUs()
    gpu_info = ""
    if gpus:
        gpu = gpus[0]
        gpu_info = f"GPU: {gpu.temperature}°C | Load: {int(gpu.load*100)}%"
    else:
        gpu_info = "GPU: N/A"

    # Formattazione per l'OSD
    menu_text = (
        f"--- SYSTEM MONITOR ---\n"
        f"CPU USAGE: {cpu_usage}%\n"
        f"RAM USAGE: {ram_usage}%\n"
        f"{gpu_info}\n"
        f"----------------------"
    )
    return menu_text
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
def on_press(key):
    # Invece di sovrascrivere, AGGIUNGIAMO alla lista
    new_ripple = {
        "pos": (random.randint(0, 5), random.randint(0, 21)),
        "start_t": time.time(),
        "hue": random.random()
    }
    config.active_ripples.append(new_ripple)
    # Teniamo la lista pulita (max 10 effetti simultanei per non laggare)
    if len(config.active_ripples) > 10:
        config.active_ripples.pop(0)
def on_release(key):
    config.is_pressing = False

# Avvio del Listener (deve stare nel tuo script principale)
listener = pynput_keyboard.Listener(on_press=on_press, on_release=on_release)
listener.daemon = True # Importante per non bloccare la chiusura del programma
listener.start()
def play_audio(file_path):
    abs_path = os.path.abspath(file_path)
    
    # Comando con caricamento manuale della libreria PresentationCore
    ps_command = (
        "[void][System.Reflection.Assembly]::LoadWithPartialName('PresentationCore'); "
        f"$m = New-Object System.Windows.Media.MediaPlayer; "
        f"$m.Open('{abs_path}'); "
        f"$m.Play(); "
        "Start-Sleep -s 5; "
        "$m.Close()"
    )

    try:
        # Usiamo Popen così non blocca lo script mentre suona
        subprocess.Popen(
            ["powershell", "-ExecutionPolicy", "Bypass", "-Command", ps_command],
            creationflags=0x08000000 # Completamente invisibile
        )
        print("🔊 Suono forzato avviato con caricamento librerie.")
    except Exception as e:
        print(f"❌ Errore: {e}")
def show_fullscreen_image(image_path, duration_sec=2.5):
    abs_path = os.path.abspath(image_path)
    duration_ms = duration_sec * 1000  # PowerShell Timer usa i millisecondi

    # Script PowerShell con Timer integrato
    ps_image_cmd = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "Add-Type -AssemblyName System.Drawing; "
        "$form = New-Object Windows.Forms.Form; "
        "$form.FormBorderStyle = 'None'; "
        "$form.WindowState = 'Maximized'; "
        "$form.BackColor = 'Black'; "
        "$form.TopMost = $true; "
        "$img = [Drawing.Image]::FromFile('" + abs_path + "'); "
        "$pb = New-Object Windows.Forms.PictureBox; "
        "$pb.Dock = 'Fill'; "
        "$pb.Image = $img; "
        "$pb.SizeMode = 'CenterImage'; "
        "$form.Controls.Add($pb); "
        # --- LOGICA DEL TIMER ---
        "$timer = New-Object Windows.Forms.Timer; "
        f"$timer.Interval = {duration_ms}; "
        "$timer.add_Tick({ $form.Close(); $timer.Stop() }); "
        "$timer.Start(); "
        # ------------------------
        "$form.ShowDialog()" # ShowDialog è necessario per far funzionare il Timer
    )

    try:
        subprocess.Popen(
            ["powershell", "-ExecutionPolicy", "Bypass", "-Command", ps_image_cmd],
            creationflags=0x08000000 
        )
        print(f"🖼️ Immagine con Auto-Kill avviata ({duration_sec}s)")
    except Exception as e:
        print(f"❌ Errore: {e}")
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
ultimi_volumi = {}
ultimo_aggiornamento = 0


def set_specific_app_volume(app_name, midi_value):
    global ultimi_volumi, ultimo_aggiornamento
    # Supporta anche più nomi processo (es. Opera GX può essere opera.exe / opera_gx.exe)
    if isinstance(app_name, (list, tuple, set)):
        app_names = [str(x) for x in app_name if x]
        if not app_names:
            return None
        match_names = {n.lower() for n in app_names}
        cache_key = "|".join(sorted(match_names))
    else:
        app_names = [str(app_name)]
        match_names = {str(app_name).lower()}
        cache_key = str(app_name)
    
    # 1. Limitatore di frequenza (Debounce)
    ora = time.time()
    if ora - ultimo_aggiornamento < 0.05:
        return None
    
    # 2. MAPPATURA PRECISA (0-127 -> 0.0-1.0)
    # Usiamo la funzione min/max per assicurarci di non sforare e di arrivare al top
    volume_float = max(0.0, min(1.0, midi_value / 127.0))
    
    # Per l'OSD e il controllo soglia usiamo l'intero 0-100
    nuovo_vol_int = int(round(volume_float * 100))
    
    # 3. Filtro soglia (evita micro-oscillazioni del knob)
    ultimo_noto = ultimi_volumi.get(cache_key, -1)
    if abs(nuovo_vol_int - ultimo_noto) < 1: # Ridotto a 1 per massima precisione
        return None
        
    try:
        pythoncom.CoInitialize() 
        ultimo_aggiornamento = ora
        sessions = AudioUtilities.GetAllSessions()
        
        found = False
        for session in sessions:
            if session.Process and session.Process.name().lower() in match_names:
                volume_interface = session.SimpleAudioVolume
                # Passiamo il float preciso a Windows
                volume_interface.SetMasterVolume(volume_float, None)
                ultimi_volumi[cache_key] = nuovo_vol_int
                found = True
                break 
        
        pythoncom.CoUninitialize() 
        if found:
            return nuovo_vol_int
            
    except Exception as e:
        print(f"Errore Audio: {e}")
        try: pythoncom.CoUninitialize()
        except: pass
        
    return None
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
    
    while True:
        try:
            port_name = next((p for p in mido.get_input_names() if "M32" in p), None)
            if not port_name:
                osd.update("M32 COMMANDER", "M32 NON TROVATA", "Collega la tastiera…", duration=2500)
                time.sleep(5)
                continue

            with mido.open_input(port_name) as inport:
                osd.update("M32 COMMANDER", "SYSTEM ONLINE")

                for msg in inport:
                    try:
                        if msg.type == "control_change":
                
                # --- KNOB 1: VOLUME MASTER ---
                            if msg.control == 1:
                                val = round((msg.value / 127.0) * 100)
                                audio_utils.set_global_volume(val)
                                config.current_volume_level = val
                                osd.update("VOLUME", f"{val}%")

                # --- KNOB 14: CYCLE WALLPAPER (Sempre Next) ---
                            elif msg.control == 14:
                                wp_path = r"C:\Program Files (x86)\Steam\steamapps\common\wallpaper_engine\wallpaper64.exe"
                                if last_knob_14_val == -1:
                                    last_knob_14_val = msg.value
                                    continue

                                if abs(msg.value - last_knob_14_val) >= 12:  # Tolleranza alta
                                    if os.path.exists(wp_path):
                                        subprocess.Popen(
                                            [wp_path, "-control", "nextWallpaper"],
                                            creationflags=0x08000000,
                                        )
                                        osd.update("WALLPAPER", "CYCLING... 🔄")
                                    last_knob_14_val = msg.value

                # --- KNOB 15: CHROMA FX SELECTOR ---
                            elif msg.control == 15:
                                num_effetti = 16
                                new_id = int((msg.value / 128) * num_effetti)

                                # Protezione per evitare che il valore 127 sfori l'indice della lista
                                if new_id >= num_effetti:
                                    new_id = num_effetti - 1

                                config.current_effect_id = new_id

                                # Nomi aggiornati per riflettere le nuove animazioni
                                names = [
                                    "OFF 🌑",
                                    "STARLIGHT ✨",
                                    "FIRE & ICE 🔥🧊",
                                    "RAINBOW 🌈",
                                    "PLASMA VORTEX 🌀",
                                    "ELECTRIC ⚡",
                                    "DNA HELIX 🧬",
                                    "SUPERNOVA 🎆",
                                    "MATRIX 🔌",
                                    "NEURAL NET 🧠",
                                    "GLACIAL ❄️",
                                    "BINARY RAIN 💾",
                                    "AURORA 🌌",
                                    "VOLCANIC RIFT 🌋",
                                    "QUANTUM ⚛️",
                                    "VOID ECHO 🕳️"
                                ]
                                osd.update("CHROMA FX", f"MODE: {names[new_id]}")
                # --- KNOB 16: DESKTOP SWITCHER ---
                            elif msg.control == 16:
                                if last_knob_16_val == -1:
                                    last_knob_16_val = msg.value
                                    continue

                                diff = msg.value - last_knob_16_val
                                if abs(diff) >= 15:  # Soglia per cambio desktop
                                    if diff > 0:
                                        pyautogui.hotkey("ctrl", "win", "right")
                                        osd.update("DESKTOP", "NEXT ➡️")
                                    else:
                                        pyautogui.hotkey("ctrl", "win", "left")
                                        osd.update("DESKTOP", "PREV ⬅️")
                                    last_knob_16_val = msg.value

                # --- KNOB 18: GLASS ENGINE (Invertito) ---
                            elif msg.control == 18:
                                hwnd = win32gui.GetForegroundWindow()
                                # 0=Tabbed(4), 127=Mica(2)
                                mode = 4 - int((msg.value / 128) * 3)
                                if mode < 2:
                                    mode = 2

                                set_glass_effect(hwnd, mode)

                                alpha = int(150 + (msg.value / 127) * 105)
                                style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
                                win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE, style | win32con.WS_EX_LAYERED)
                                win32gui.SetLayeredWindowAttributes(hwnd, 0, alpha, win32con.LWA_ALPHA)

                                names = {2: "Mica", 3: "Acrylic", 4: "Tabbed"}
                                osd.update("GLASS ENGINE", f"{names.get(mode)} | {alpha}")

                            elif msg.control == 19:
                                if msg.value > last_knob_16_val:
                                    pyautogui.hotkey("ctrl", "up")
                                else:
                                    pyautogui.hotkey("ctrl", "down")
                                last_knob_16_val = msg.value

                            elif msg.control == 22:
                                vol = set_specific_app_volume("YouTube Music.exe", msg.value)
                                if vol is not None:
                                    osd.update("YT MUSIC", f"Vol: {vol}%")

                            elif msg.control == 23:
                                vol = set_specific_app_volume("Discord.exe", msg.value)
                                if vol is not None:
                                    osd.update("Discord", f"{vol}%")

                            elif msg.control == 24:
                                vol = set_specific_app_volume(["opera.exe", "opera_gx.exe"], msg.value)
                                if vol is not None:
                                    osd.update("OPERA GX", f"{vol}%")

                            elif msg.control == 26:
                                vol = set_specific_app_volume("ZenlessZoneZero.exe", msg.value)
                                if vol is not None:
                                    osd.update("ZZZ", f"{vol}%")
            # --- GESTIONE NOTE (MUSICA E STATUS) ---
                        elif msg.type == "note_on":
                            if msg.note == 41:
                                import keyboard as kb_mod  # modulo "keyboard" (non pynput)

                                kb_mod.press_and_release("ctrl+shift+q")
                                osd.update("FXSOUND", "TOGGLE")
                            elif msg.note == 42:
                                pyautogui.press("prevtrack")
                                osd.update("MUSIC", "⏮️ PREV")
                            elif msg.note == 43:
                                pyautogui.press("playpause")
                                osd.update("MUSIC", "⏯️ PLAY/PAUSE")
                            elif msg.note == 44:
                                pyautogui.press("nexttrack")
                                osd.update("MUSIC", "⏭️ NEXT")
                            elif msg.note == 45:
                                res = super_toggle("ZenlessZoneZero.exe", "AvviaZZMIAdmin")  # noqa: F405
                                if res == "LAUNCHED 🚀":
                                    osd.update("SYSTEM", "ZZZ: ON ✅")
                                else:
                                    osd.update("SYSTEM", "ZZZ: OFF ❌")
                                    play_audio("FAAH.mp3")
                            elif msg.note == 46:
                                play_audio("FAAH.mp3")
                                toggle_yt_music()  # noqa: F405
                            elif msg.note == 47:
                                stato = toggle_discord()  # noqa: F405
                                if stato == "OPENED":
                                    osd.update("DISCORD", "STARTING... 🎧")
                                elif stato == "CLOSED":
                                    play_audio("FAAH.mp3")
                                    osd.update("DISCORD", "QUIT 🔴")
                                else:
                                    osd.update("DISCORD", "NOT FOUND ⚠️")
                            elif msg.note == 48:
                                stato = toggle_repo_via_steam()
                                if stato == "OPENED":
                                    osd.update("REPO", "OPENED ✅", "Steam (Mods)")
                                elif stato == "CLOSED":
                                    osd.update("REPO", "CLOSED 🛑", "Steam (Mods)")
                                elif stato == "NOT_FOUND":
                                    osd.update("REPO", "PATH NON TROVATO", "Set REPO_EXE_PATH / REPO_EXE")
                                elif stato == "APPID_NOT_FOUND":
                                    osd.update("REPO", "STEAM APPID?", "Set REPO_STEAM_APPID")
                                elif stato == "STEAM_NOT_FOUND":
                                    osd.update("REPO", "STEAM NON TROVATO", "Set config.APPS['STEAM']")
                                else:
                                    osd.update("REPO", f"ERRORE: {stato}", "Vedi errore_log.txt")
                            elif msg.note == 49:
                                stato = toggle_opera_gx()
                                if stato == "OPENED":
                                    osd.update("OPERA GX", "OPENED ✅")
                                elif stato == "CLOSED":
                                    osd.update("OPERA GX", "CLOSED 🛑")
                                elif stato == "NOT_FOUND":
                                    osd.update("OPERA GX", "NON TROVATO", "Controlla installazione")
                                else:
                                    osd.update("OPERA GX", f"ERRORE: {stato}")
                            elif msg.note == 68:
                                closed = _close_windows_by_title_keywords(["gmail", "inbox", "google mail"])
                                if closed > 0:
                                    try:
                                        play_audio("FAAH.mp3")
                                    except Exception:
                                        pass
                                    osd.update("MAIL", f"CHIUSE: {closed}", "Gmail windows")
                                else:
                                    open_web_link("https://mail.google.com/mail/u/0/#inbox")  # noqa: F405
                                    osd.update("BROWSER", "Apro Email nicola07valle")
                            elif msg.note == 69:
                                closed = _close_windows_by_title_keywords(["gmail", "inbox", "google mail"])
                                if closed > 0:
                                    try:
                                        play_audio("FAAH.mp3")
                                    except Exception:
                                        pass
                                    osd.update("MAIL", f"CHIUSE: {closed}", "Gmail windows")
                                else:
                                    open_web_link("https://mail.google.com/mail/u/1/#inbox")  # noqa: F405
                                    osd.update("BROWSER", "Apro Email studente")
                            elif msg.note == 70:
                                closed = _close_windows_by_title_keywords(["gmail", "inbox", "google mail"])
                                if closed > 0:
                                    try:
                                        play_audio("FAAH.mp3")
                                    except Exception:
                                        pass
                                    osd.update("MAIL", f"CHIUSE: {closed}", "Gmail windows")
                                else:
                                    open_web_link("https://mail.google.com/mail/u/2/#inbox")  # noqa: F405
                                    osd.update("BROWSER", "Apro Email nicolavalle11")
                            elif msg.note == 71:
                                show_fullscreen_image(os.path.join(BASE_DIR, "jesus_cross.png"))
                                play_audio(os.path.join(BASE_DIR, "MI BOMBO.wav"))
                                time.sleep(3)
                                num = kill_all_apps()  # noqa: F405
                                osd.update(f"SISTEMA PULITO ({num} APPS)", "MI BOMBOO")
                            elif msg.note == 72:
                                osd.update("SYSTEM", "RESTARTING…", "Keyboard process")
                                restart_keyboard_process()
                    except Exception as e:
                        print("⚠️ Errore gestione MIDI msg:", repr(e))
                        print(traceback.format_exc())
        except Exception as e:
            print("⚠️ MIDI worker riavvio:", repr(e))
            print(traceback.format_exc())
            time.sleep(2)


def _cleanup_and_exit(osd: OSD):
    print("🧹 Pulizia sistema in corso...")
    try:
        hwnd = win32gui.GetForegroundWindow()
        try:
            set_glass_effect(hwnd, 1)
            win32gui.SetLayeredWindowAttributes(hwnd, 0, 255, win32con.LWA_ALPHA)
        except Exception:
            pass

        if config.razer_uri:
            try:
                requests.delete(config.razer_uri, timeout=1)
            except Exception:
                pass
    finally:
        try:
            osd.root.destroy()
        except Exception:
            pass


def _start_razer_heartbeat():
    def hb():
        while True:
            try:
                if config.razer_uri:
                    try:
                        r = requests.put(f"{config.razer_uri}/heartbeat", timeout=1)
                        if r.status_code != 200:
                            raise Exception("Sessione scaduta")
                    except Exception:
                        print("🔄 Connessione Razer persa. Tentativo di ripristino...")
                        if connect_to_razer():
                            print(f"✨ Riconnesso! Nuovo URI: {config.razer_uri}")
                        else:
                            config.razer_uri = None
                else:
                    connect_to_razer()
            except Exception as e:
                print("⚠️ Heartbeat error:", repr(e))
            time.sleep(5)

    threading.Thread(target=hb, daemon=True).start()

if __name__ == "__main__":
    try:
        _start_overlay()

        app = OSD()

        # Gestione chiusura pulita
        app.root.protocol("WM_DELETE_WINDOW", lambda: _cleanup_and_exit(app))

        print("--- Tentativo Connessione Razer (Porta 54235) ---")
        try:
            r = requests.post(
                "http://localhost:54235/razer/chromasdk",
                json={
                    "title": "M32_Commander",
                    "description": "MIDI Engine",
                    "author": {"name": "DJ", "contact": "dj@mail.com"},
                    "device_supported": ["keyboard"],
                    "category": "application",
                },
                timeout=2,
            )
            res = r.json()
            config.razer_uri = res.get("uri")
            if config.razer_uri:
                print(f"✅ RAZER CONNESSO: {config.razer_uri}")
            else:
                print(f"⚠️ Razer offline (risposta): {res}")
        except Exception as e:
            print(f"⚠️ Razer offline: {e}")
            config.razer_uri = None

        # Heartbeat + auto-reconnect (non blocca se offline)
        _start_razer_heartbeat()

        # Thread principali
        threading.Thread(target=setup_tray, args=(app,), daemon=True).start()
        threading.Thread(target=midi_worker, args=(app,), daemon=True).start()
        threading.Thread(target=effects_engine.animation_loop, daemon=True).start()

        print("🚀 Sistema avviato (tray + threads).")
        app.root.mainloop()
    except Exception as e:
        print("❌ CRASH FATALE:", repr(e))
        print(traceback.format_exc())
        _show_fatal_dialog(
            "M32 Commander - Crash",
            "Si è verificato un crash.\n"
            "Apri 'errore_log.txt' nella cartella del programma per i dettagli.",
        )
        raise