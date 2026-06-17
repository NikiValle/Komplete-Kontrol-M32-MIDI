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
import json

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

def check_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

# --- DPI AWARENESS ---
# Forza Windows a calcolare correttamente le coordinate dell'OSD su schermi 4K/Scaling
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    try: ctypes.windll.user32.SetProcessDPIAware()
    except: pass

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
    import tkinter as tk
    from tkinter import ttk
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
    import config
    import effects_engine
    from pycaw.pycaw import AudioUtilities # This is a module, not a function
    from app_toggle import toggle_discord, toggle_yt_music, super_toggle, toggle_fxsound, toggle_system_app, open_web_link, kill_all_apps, get_system_apps, play_closing_sequence, _is_process_running, _kill_process_by_name, _find_exe, play_audio, toggle_application
    from audio_utils import set_global_volume # Import set_global_volume from audio_utils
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

# --- CONFIGURAZIONE PYAUTOGUI ---
# Disabilita il fail-safe (il crash quando il mouse tocca gli angoli dello schermo)
pyautogui.FAILSAFE = False

ICON_PATH = os.path.join(BASE_DIR, "ni_logo.png")
last_knob_14_val = -1
last_knob_16_val = -1
last_knob_19_val = -1
last_wp_time = 0
current_wp_idx = 0
tray_icon = None
def _start_overlay():
    try:
        overlay_path = os.path.join(BASE_DIR, "overlay.py")
        if os.path.exists(overlay_path):
            subprocess.Popen([sys.executable, overlay_path], cwd=BASE_DIR, creationflags=subprocess.DETACHED_PROCESS)
    except Exception as e:
        print("⚠️ Overlay non avviato:", repr(e))
def launch_r2modman_profile(profile_name: str = "Default", game: str | None = None) -> bool:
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
    try:
        subprocess.Popen([exe_path], creationflags=subprocess.DETACHED_PROCESS)
        return True
    except Exception:
        return False
def _close_windows_by_title_keywords(keywords: list[str]) -> int:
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

M32_VENDOR_SYSEX = [0x00, 0x20, 0x29]


def _find_m32_ports() -> tuple[str | None, str | None]:
    try:
        all_inputs = mido.get_input_names()
        all_outputs = mido.get_output_names()
    except Exception:
        return None, None

    if not all_inputs and not all_outputs:
        return None, None

    # Port names can be either the DAW-specific one or the generic MIDI 0 port.
    input_name = next((p for p in all_inputs if "m32" in p.lower() and "midi" in p.lower()), None)
    if not input_name:
        input_name = next((p for p in all_inputs if "m32" in p.lower()), None)
    if not input_name:
        input_name = next((p for p in all_inputs if "komplete" in p.lower()), None)

    output_name = next((p for p in all_outputs if "m32" in p.lower() and "daw" in p.lower()), None)
    if not output_name:
        output_name = next((p for p in all_outputs if "m32" in p.lower()), None)
    if not output_name:
        output_name = next((p for p in all_outputs if "komplete" in p.lower()), None)

    # Some setups expose only a single MIDI port for KOMPLETE KONTROL M32.
    # In that case, allow the same port to be used for output if it is also visible.
    if not output_name and input_name and input_name in all_outputs:
        output_name = input_name

    return input_name, output_name


def _send_m32_display_message(outport, title: str, subtitle: str = "", detail: str = "") -> None:
    if not outport:
        return
    try:
        title_clean = str(title or "")[:16].strip()
        subtitle_clean = str(subtitle or "")[:16].strip()
        detail_clean = str(detail or "")[:16].strip()
        payload = " ".join(p for p in [title_clean, subtitle_clean, detail_clean] if p)
        if not payload:
            return
        data = M32_VENDOR_SYSEX + [0x02, 0x00] + [ord(c) & 0x7F for c in payload]
        outport.send(mido.Message("sysex", data=data))
    except Exception as e:
        print(f"⚠️ Errore invio display M32: {e}")


IDLE_STATUS_INTERVAL = 10.0


def _get_media_playback_summary() -> str | None:
    try:
        sessions = AudioUtilities.GetAllSessions()
        for session in sessions:
            if getattr(session, "State", None) != 1:
                continue
            proc = getattr(session, "Process", None)
            if not proc:
                continue
            try:
                name = proc.name()
            except Exception:
                continue
            if not name:
                continue
            return name.replace(".exe", "").upper()
    except Exception as e:
        print(f"⚠️ Errore media status: {e}")
    return None


def _get_system_idle_summary() -> str:
    try:
        cpu = psutil.cpu_percent(interval=0.2)
        ram = psutil.virtual_memory().percent
        gpus = GPUtil.getGPUs()
        gpu_part = "GPU N/A"
        if gpus:
            gpu = gpus[0]
            gpu_part = f"GPU {int(gpu.temperature)}C {int(gpu.load * 100)}%"
        volume = getattr(config, "current_volume_level", None)
        volume_part = f"VOL {int(volume)}%" if volume is not None else ""
        pieces = [f"CPU {int(cpu)}%", f"RAM {int(ram)}%", gpu_part]
        if volume_part:
            pieces.append(volume_part)
        return " | ".join(pieces)[:56]
    except Exception as e:
        print(f"⚠️ Errore sistema idle: {e}")
        return "SYSTEM INFO UNAVAILABLE"


def _display_idle_status(outport) -> None:
    if not outport:
        return
    media_label = _get_media_playback_summary()
    if media_label:
        _notify_m32_status(outport, "MUSIC", "PLAYING", media_label)
        return
    sys_msg = _get_system_idle_summary()
    _notify_m32_status(outport, "SYSTEM", "MONITOR", sys_msg)


def _notify_m32_status(outport, ctrl: str, func: str, val: str = "") -> None:
    if not outport:
        return
    subtitle = func if func else ctrl
    _send_m32_display_message(outport, ctrl, subtitle, val)


def restart_keyboard_process() -> None:
    try:
        if os.path.exists(os.path.join(BASE_DIR, "FAAH.mp3")):
            play_audio("FAAH.mp3")
    except Exception:
        pass
    task_name = "M32Admin" 
    try:
        subprocess.run(f'schtasks /end /tn "{task_name}"', shell=True, capture_output=True)
        proc = subprocess.Popen(
            f'schtasks /run /tn "{task_name}"', 
            shell=True, 
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE
        )
        time.sleep(0.5)
        print(f"✅ Comando riavvio '{task_name}' inviato.")
        time.sleep(1)
        os._exit(0)
    except Exception as e:
        print(f"🔄 Fallback: Riavvio diretto del processo... Errore: {e}")
        entry = os.path.join(BASE_DIR, "main.pyw")
        if os.path.exists(entry):
            subprocess.Popen([sys.executable, entry], cwd=BASE_DIR, creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
            time.sleep(1)
            os._exit(0)
def toggle_repo_direct(osd: OSD | None = None) -> str:
    repo_proc = "repo" 
    if _is_process_running(repo_proc):
        try:
            play_audio("FAAH.mp3")
        except Exception:
            pass
        _kill_process_by_name("repo")
        return "CLOSED"
    env_path = os.getenv("REPO_EXE")
    candidates = []
    if env_path:
        candidates.append(env_path)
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
        subprocess.Popen([exe_path], creationflags=subprocess.DETACHED_PROCESS)
        return "OPENED"
    except Exception as e:
        print("⚠️ Errore avvio Repo:", repr(e))
        print(traceback.format_exc())
        return "OPEN_FAILED"
def toggle_opera_gx() -> str:
    proc_names = ["opera.exe", "opera_gx.exe", "launcher.exe"]
    if any(_is_process_running(p) for p in proc_names): 
        try:
            play_audio("FAAH.mp3")
        except Exception:
            pass
        for p in proc_names:
            _kill_process_by_name(p)
        return "CLOSED"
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
        subprocess.Popen([exe_path], creationflags=subprocess.DETACHED_PROCESS)
        return "OPENED"
    except Exception as e:
        print("⚠️ Errore avvio Opera:", repr(e))
        print(traceback.format_exc())
        return "OPEN_FAILED"
def toggle_repo_mods_headless(profile_name: str = "Mods") -> str:
    repo_proc = "repo"
    if _is_process_running(repo_proc):
        try:
            play_audio("FAAH.mp3")
        except Exception:
            pass
        _kill_process_by_name("repo")
        return "CLOSED"
    exe_path = getattr(config, "REPO_EXE_PATH", None) or os.getenv("REPO_EXE")
    if not exe_path or not os.path.exists(exe_path):
        return "NOT_FOUND"
    raw_args = getattr(config, "REPO_R2_LAUNCH_ARGS", None) or os.getenv("REPO_R2_LAUNCH_ARGS")
    if not raw_args:
        return "ARGS_MISSING"
    if isinstance(raw_args, str):
        try:
            args = shlex.split(raw_args, posix=False)
        except Exception:
            args = raw_args.split()
    else:
        args = [str(a) for a in raw_args]
    low = " ".join(a.lower() for a in args)
    if "--r2profile" not in low and "--r2_profile" not in low:
        args.extend(["--r2profile", profile_name])

    cwd = getattr(config, "REPO_WORKING_DIR", None) or os.path.dirname(exe_path)
    try:
        subprocess.Popen([exe_path, *args], cwd=cwd, creationflags=subprocess.DETACHED_PROCESS)
        return "OPENED"
    except Exception as e:
        print("⚠️ Errore avvio Repo (Mods):", repr(e))
        print(traceback.format_exc())
        return "OPEN_FAILED"
def get_current_wallpaper_name() -> str:
    """ Scansiona a tappeto il file di configurazione per trovare il wallpaper attivo corrente """
    wp_dir = r"C:\Program Files (x86)\Steam\steamapps\common\wallpaper_engine"
    config_path = os.path.join(wp_dir, "config.json")
    
    if not os.path.exists(config_path):
        return "WALLPAPER"
        
    try:
        with open(config_path, "r", encoding="utf-8", errors="ignore") as f:
            data = json.load(f)
            
        def cerca_percorso_wallpaper(dizionario):
            """ Funzione ricorsiva che scava nel JSON cercando percorsi di file validi """
            for k, v in dizionario.items():
                if k == "file" and isinstance(v, str) and v:
                    # Controlliamo che sia un file di sfondo e non un file interno dell'applicazione
                    v_clean = v.replace("\\\\", "/").replace("\\", "/")
                    if "projects" in v_clean or "workshop/content" in v_clean:
                        return v_clean
                elif isinstance(v, dict):
                    res = cerca_percorso_wallpaper(v)
                    if res: return res
            return None

        # Cerchiamo prima nei profili dei monitor (general -> subprofiles o general -> browser)
        general_data = data.get("general", {})
        file_path = cerca_percorso_wallpaper(general_data)
        
        # Fallback sull'intero file se non trovato nelle impostazioni generali
        if not file_path:
            file_path = cerca_percorso_wallpaper(data)
            
        if file_path:
            parts = file_path.split("/")
            if len(parts) >= 2:
                # Se l'ultimo frammento è scene.pkg o index.html, prendiamo il nome della cartella superiore
                folder_name = parts[-2] if any(ext in parts[-1] for ext in [".pkg", ".html", ".json"]) else parts[-1]
                folder_name = os.path.splitext(folder_name)[0]
                
                # SE È UN ID DEL WORKSHOP (SOLO NUMERI)
                if folder_name.isdigit():
                    # Cerchiamo il file project.json nella stessa cartella del file per estrarre il titolo reale
                    base_dir = "/".join(parts[:-1])
                    project_path = os.path.join(base_dir, "project.json")
                    if os.path.exists(project_path):
                        try:
                            with open(project_path, "r", encoding="utf-8", errors="ignore") as pf:
                                proj_data = json.load(pf)
                                title = proj_data.get("title")
                                if title:
                                    return title.strip().replace("_", " ").title()
                        except:
                            pass
                
                # Ritorna il nome della cartella pulito se non è un numero
                clean_name = folder_name.replace("_", " ").replace("-", " ").strip().title()
                if clean_name:
                    return clean_name
                    
    except Exception as e:
        print(f"⚠️ Errore durante la scansione universale del wallpaper: {e}")
        
    return "WALLPAPER"
def _steam_default_path() -> str:
    try:
        p = getattr(config, "APPS", {}).get("STEAM")
        if p:
            return os.path.dirname(p)
    except Exception:
        pass
    return r"C:\Program Files (x86)\Steam"
def _steam_library_paths(steam_root: str) -> list[str]:
    libs = [steam_root]
    vdf = os.path.join(steam_root, "steamapps", "libraryfolders.vdf")
    try:
        if os.path.exists(vdf):
            txt = open(vdf, "r", encoding="utf-8", errors="ignore").read()
            for m in re.finditer(r'"path"\s*"([^"]+)"', txt):
                p = m.group(1).replace("\\\\", "\\")
                if p and p not in libs:
                    libs.append(p)
    except Exception:
        pass
    return libs
def _find_repo_steam_appid() -> str | None:
    appid = getattr(config, "REPO_STEAM_APPID", "") or os.getenv("REPO_STEAM_APPID", "")
    if str(appid).strip():
        return str(appid).strip()
    steam_root = _steam_default_path()
    libs = _steam_library_paths(steam_root)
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
                    m = re.match(r"appmanifest_(\d+)\.acf", fn)
                    if m:
                        return m.group(1)
        except Exception:
            continue
    return None
def toggle_repo_via_steam() -> str:
    repo_proc = "repo"
    if _is_process_running(repo_proc):
        try:
            play_audio("FAAH.mp3")
        except Exception:
            pass
        _kill_process_by_name("repo")
        return "CLOSED"
    appid = _find_repo_steam_appid()
    if not appid:
        return "APPID_NOT_FOUND"
    steam_exe = getattr(config, "APPS", {}).get("STEAM") or os.path.join(_steam_default_path(), "steam.exe")
    if not steam_exe or not os.path.exists(steam_exe):
        return "STEAM_NOT_FOUND"
    try:
        subprocess.Popen([steam_exe, "-applaunch", str(appid)], creationflags=subprocess.DETACHED_PROCESS)
        return "OPENED"
    except Exception as e:
        print("⚠️ Errore avvio Steam applaunch:", repr(e))
        print(traceback.format_exc())
        return "OPEN_FAILED"
def get_system_info():
    cpu_usage = psutil.cpu_percent()
    ram = psutil.virtual_memory()
    ram_usage = ram.percent
    gpus = GPUtil.getGPUs()
    gpu_info = ""
    if gpus:
        gpu = gpus[0]
        gpu_info = f"GPU: {gpu.temperature}°C | Load: {int(gpu.load*100)}%"
    else:
        gpu_info = "GPU: N/A"
    menu_text = (
        f"--- SYSTEM MONITOR ---\n"
        f"CPU USAGE: {cpu_usage}%\n"
        f"RAM USAGE: {ram_usage}%\n"
        f"{gpu_info}\n"
        f"----------------------"
    )
    return menu_text
def connect_to_razer():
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
    if len(config.active_ripples) > 10:
        config.active_ripples.pop(0)
def on_release(key):
    config.is_pressing = False
listener = pynput_keyboard.Listener(on_press=on_press, on_release=on_release)
listener.daemon = True
listener.start()
def show_fullscreen_image(image_path, duration_sec=2.5):
    abs_path = os.path.abspath(image_path)
    duration_ms = duration_sec * 1000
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
        "$timer = New-Object Windows.Forms.Timer; "
        f"$timer.Interval = {duration_ms}; "
        "$timer.add_Tick({ $form.Close(); $timer.Stop() }); "
        "$timer.Start(); "
        "$form.ShowDialog()"
    )
    try:
        subprocess.Popen(
            ["powershell", "-WindowStyle", "Hidden", "-ExecutionPolicy", "Bypass", "-Command", ps_image_cmd],
            creationflags=subprocess.DETACHED_PROCESS
        )
        print(f"🖼️ Immagine con Auto-Kill avviata ({duration_sec}s)")
    except Exception as e:
        print(f"❌ Errore: {e}")
def set_glass_effect(hwnd, mode):
    try:
        attribute = 38 
        value = ctypes.c_int(mode)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)
        )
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
        # Supporto fuzzy match: aggiunge o rimuove .exe automaticamente per la ricerca
        name = str(app_name).lower()
        if name.endswith(".exe"):
            match_names = {name, name[:-4]}
        else:
            match_names = {name, name + ".exe"}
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
        
        if found:
            return nuovo_vol_int
            
    except Exception as e:
        print(f"Errore Audio: {e}")
        
    return None

def show_config_window(osd_ref):
    """ Apre una finestra GUI per mappare i nomi dei processi ai Knob """
    # Verifica se la finestra esiste già
    if hasattr(osd_ref, "config_window") and osd_ref.config_window.winfo_exists():
        osd_ref.config_window.lift()
        return

    osd_ref.config_window = tk.Toplevel(osd_ref.root)
    osd_ref.config_window.title("M32 Commander - Pannello di Configurazione")
    osd_ref.config_window.geometry("550x700")
    osd_ref.config_window.configure(bg="#1a1a1a")
    osd_ref.config_window.attributes("-topmost", True)

    main_frame = tk.Frame(osd_ref.config_window, bg="#1a1a1a")
    main_frame.pack(fill="both", expand=True, padx=20, pady=20)

    tk.Label(main_frame, text="M32 WORKFLOW MANAGER", font=("Segoe UI", 16, "bold"), fg=config.OSD_ACCENT, bg="#1a1a1a").pack(pady=(0, 20))

    # Notebook per le schede
    style = ttk.Style()
    style.configure("TNotebook", background="#1a1a1a", borderwidth=0)
    style.configure("TNotebook.Tab", background="#2a2a2a", foreground="white", padding=[10, 5])
    style.map("TNotebook.Tab", background=[("selected", config.OSD_ACCENT)], foreground=[("selected", "black")])

    notebook = ttk.Notebook(main_frame)
    notebook.pack(fill="both", expand=True)

    # Funzione Helper per creare scrollable frame
    def create_scrollable_tab(parent):
        canvas = tk.Canvas(parent, bg="#1a1a1a", highlightthickness=0)
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        scroll_frame = tk.Frame(canvas, bg="#1a1a1a")
        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw", width=480)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        return scroll_frame
    knob_tab = tk.Frame(notebook, bg="#1a1a1a")
    notebook.add(knob_tab, text=" Volume Knobs ")
    knob_scroll = create_scrollable_tab(knob_tab)
    knob_entries = {}
    target_knobs = sorted([1] + list(range(14, 30)) + list(range(102, 118)))
    for k in target_knobs:
        row = tk.Frame(knob_scroll, bg="#1a1a1a", pady=2)
        row.pack(fill="x")
        lbl = f"KNOB {k}"
        if k in [14, 15, 16, 18, 19]: lbl += " (*)"
        tk.Label(row, text=lbl, font=("Consolas", 10), fg="#eee", bg="#1a1a1a", width=12, anchor="w").pack(side="left")
        ent = tk.Entry(row, bg="#2a2a2a", fg="white", insertbackground="white", borderwidth=1, relief="flat", font=("Consolas", 10))
        ent.insert(0, config.KNOB_MAPPINGS.get(k, "Nessuna"))
        ent.pack(side="right", fill="x", expand=True, padx=(10, 5))
        knob_entries[k] = ent

    def save_knobs_only():
        """ Salva specificamente la mappatura dei Knob """
        for k, e in knob_entries.items():
            val = e.get().strip()
            config.KNOB_MAPPINGS[k] = val if val else "Nessuna"
        config.save_config()
        osd_ref.update("CONFIG", "KNOBS SALVATI 🎛️", "Mappature audio aggiornate")

    tk.Button(knob_tab, text="SALVA CONFIGURAZIONE AUDIO/KNOB", command=save_knobs_only, 
              bg=config.OSD_ACCENT, fg="black", font=("Segoe UI", 9, "bold"), 
              relief="flat", pady=5).pack(side="bottom", fill="x", padx=15, pady=10)

    # SCHEDA 2: APP ACTIONS (NOTE 41-100) - RICERCA AVANZATA
    app_tab = tk.Frame(notebook, bg="#1a1a1a")
    notebook.add(app_tab, text=" App Actions ")

    # --- PARTE ALTA: RICERCA ---
    search_frame = tk.Frame(app_tab, bg="#1a1a1a", pady=10)
    search_frame.pack(fill="x", padx=15)
    tk.Label(search_frame, text="🔍 CERCA APP O FUNZIONE NEUROSYNC:", font=("Segoe UI", 9, "bold"), bg="#1a1a1a", fg=config.OSD_ACCENT).pack(anchor="w")

    search_var = tk.StringVar()
    search_ent = tk.Entry(search_frame, textvariable=search_var, bg="#2a2a2a", fg="white", insertbackground="white", font=("Segoe UI", 11), relief="flat")
    search_ent.pack(fill="x", pady=5)

    # --- PARTE CENTRALE: LISTA ---
    lb_frame = tk.Frame(app_tab, bg="#1a1a1a")
    lb_frame.pack(fill="both", expand=True, padx=15)

    app_lb = tk.Listbox(lb_frame, bg="#2a2a2a", fg="white", font=("Consolas", 10), 
                        selectbackground=config.OSD_ACCENT, selectforeground="black", height=10, borderwidth=0)
    app_lb.pack(side="left", fill="both", expand=True)
    sb_lb = ttk.Scrollbar(lb_frame, command=app_lb.yview); sb_lb.pack(side="right", fill="y")
    app_lb.config(yscrollcommand=sb_lb.set)

    # Solo funzioni speciali NeuroSync (le app verranno trovate tramite scansione Windows)
    internal_ops = [
        "Nessuna", "FXSound", "Nuclear Kill", "Restart M32",
        "Musica: Play/Pause", "Musica: Avanti", "Musica: Indietro", "Forza Horizon 6"
    ]

    try:
        scanned = get_system_apps() if 'get_system_apps' in globals() else {}
        # Uniamo le funzioni speciali a TUTTE le app trovate sul PC
        all_available = internal_ops + sorted(list(scanned.keys()))
    except Exception:
        all_available = internal_ops

    def filter_list(*args):
        query = search_var.get().lower()
        app_lb.delete(0, tk.END)
        for item in all_available:
            if query in item.lower():
                app_lb.insert(tk.END, item)
    
    search_var.trace_add("write", filter_list); filter_list() # Aggiornato a trace_add

    # --- PARTE BASSA: ASSEGNAZIONE ---
    assign_ctrl = tk.Frame(app_tab, bg="#1a1a1a", pady=15)
    assign_ctrl.pack(fill="x", padx=15)
    tk.Label(assign_ctrl, text="ASSEGNA ALLA NOTA:", bg="#1a1a1a", fg="white", font=("Segoe UI", 9, "bold")).pack(side="left")

    note_v = tk.StringVar(value="45")
    note_sel = ttk.Combobox(assign_ctrl, textvariable=note_v, values=[str(n) for n in range(41, 101)], width=5); note_sel.pack(side="left", padx=10)

    def assign_now():
        sel = app_lb.curselection()
        if sel:
            app_name = app_lb.get(sel[0])
            config.NOTE_MAPPINGS[int(note_v.get())] = app_name
            refresh_labels()
            config.save_config()  # Salva immediatamente nel file JSON
            osd_ref.update("CONFIG", f"Nota {note_v.get()} -> {app_name}", duration=2000)

    tk.Button(assign_ctrl, text="CONFERMA ASSEGNAZIONE", command=assign_now, bg=config.OSD_ACCENT, fg="black", font=("Segoe UI", 9, "bold"), relief="flat").pack(side="left", fill="x", expand=True)

    # --- RIEPILOGO MAPPATURE ---
    tk.Label(app_tab, text="MAPPATURE ATTUALI (SCORRI):", bg="#1a1a1a", fg="#666", font=("Segoe UI", 8, "bold")).pack(pady=(5,0))
    map_frame = tk.Frame(app_tab, bg="#1a1a1a"); map_frame.pack(fill="both", expand=True, padx=15, pady=5)
    map_scroll = create_scrollable_tab(map_frame)
    labels = {}

    def refresh_labels():
        for n in range(41, 101):
            val = config.NOTE_MAPPINGS.get(n, "Nessuna")
            labels[n].config(text=f"Nota {n}: {val}", fg=config.OSD_ACCENT if val != "Nessuna" else "#444")

    for n in range(41, 101):
        lbl = tk.Label(map_scroll, text="", bg="#1a1a1a", font=("Consolas", 10), anchor="w")
        lbl.pack(fill="x", padx=5); labels[n] = lbl
    refresh_labels()

    def trigger_full_save():
        """ Salva sia i Knob che le Note correnti nel file JSON """
        for k, e in knob_entries.items():
            val = e.get().strip()
            config.KNOB_MAPPINGS[k] = val if val else "Nessuna"
        
        config.save_config()
        osd_ref.update("CONFIG", "TUTTO SALVATO ✅", "Impostazioni persistenti")
    
    tk.Button(main_frame, text="APPLICA E SALVA TUTTO", command=trigger_full_save, bg=config.OSD_ACCENT, fg="black", font=("Segoe UI", 11, "bold"), relief="flat", pady=12).pack(fill="x", pady=(20, 0))


def _generate_menu(osd_ref):
    """ Genera il menu della tray in modo dinamico. """
    try:
        return pystray.Menu(
            pystray.MenuItem("M32 Commander: ONLINE", lambda: None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Apri Pannello Workflow (GUI)", lambda: osd_ref.root.after(0, show_config_window, osd_ref)),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Esci", lambda icon, item: [icon.stop(), os._exit(0)])
        )
    except Exception as e:
        print(f"❌ Errore generazione menu Tray: {e}")
        return None
def setup_tray(osd_ref):
    global tray_icon
    while True:
        try:
            pythoncom.CoInitialize()
            if os.path.exists(ICON_PATH):
                image = Image.open(ICON_PATH).convert("RGBA").resize((32, 32), Image.Resampling.LANCZOS)
            else:
                image = Image.new('RGB', (64, 64), (0, 255, 144))
            if tray_icon is not None: # Aggiunto controllo per evitare NameError al primo avvio
                try: tray_icon.stop()
                except: pass
            tray_icon = pystray.Icon("M32_Commander_V3", image, "M32 Commander", _generate_menu(osd_ref)) # Corretto _generate_tray_menu a _generate_menu
            print("✅ Icona Tray (re)avviata.")
            tray_icon.run()
        except Exception as e:
            print(f"⚠️ Tray crashata, riavvio in 5s... Errore: {e}")
            time.sleep(5)
def midi_worker(osd):
    global last_knob_14_val, last_knob_16_val, last_knob_19_val, last_wp_time

    # Rilevamento stabile del percorso Wallpaper Engine
    wp_candidates = [
        r"C:\Program Files (x86)\Steam\steamapps\common\wallpaper_engine\wallpaper64.exe",
        r"C:\Program Files\Steam\steamapps\common\wallpaper_engine\wallpaper64.exe"
    ]
    active_wp_exe = next((p for p in wp_candidates if os.path.exists(p)), None)

    ACTION_REGISTRY = {
        "Discord": lambda: toggle_discord(),
        "YouTube Music": lambda: toggle_yt_music(),
        "Zenless Zone Zero": lambda: super_toggle("ZenlessZoneZero.exe", "AvviaZZMIAdmin"),
        "Forza Horizon 6": lambda: toggle_application(r"C:\Program Files\ForzaHorizon6\forzahorizon6.exe", "forzahorizon6.exe"),
        "Repo (Steam)": lambda: toggle_repo_via_steam(),
        "Opera GX": lambda: toggle_opera_gx(),
        "FXSound": lambda: toggle_fxsound(),
        "Musica: Play/Pause": lambda: (pyautogui.press("playpause"), "PLAY/PAUSE")[1],
        "Musica: Avanti": lambda: (pyautogui.press("nexttrack"), "NEXT ⏭️")[1],
        "Musica: Indietro": lambda: (pyautogui.press("prevtrack"), "PREV ⏮️")[1],
        "Nuclear Kill": lambda: (
            show_fullscreen_image(os.path.join(BASE_DIR, "jesus_cross.png")),
            play_audio(os.path.join(BASE_DIR, "MI BOMBO.wav")),
            time.sleep(3),
            f"KILLED {kill_all_apps()} APPS"
        )[-1],
        "Restart M32": lambda: restart_keyboard_process()
    }
    while True:
        pythoncom.CoInitialize()
        print("📡 MIDI Worker: Ricerca tastiera...")
        osd.update("SYSTEM", "STARTING", "Ricerca tastiera M32...", duration=2000)
        try:
            port_name, output_name = _find_m32_ports()
            print(f"🔎 MIDI porta input trovata: {port_name}, output trovata: {output_name}")
            if not port_name:
                osd.update("SYSTEM", "M32 NON TROVATA", "Verifica cavo USB", duration=3000)
                print("⚠️ Porta M32 non trovata. Verifica cavo USB.")
                time.sleep(5)
                continue

            m32_out = None
            use_ioport = False
            if output_name:
                if output_name == port_name:
                    try:
                        m32_out = mido.open_ioport(output_name)
                        use_ioport = True
                        print(f"✅ Porta M32 aperta con ioport: {output_name}")
                    except Exception as io_err:
                        print(f"⚠️ open_ioport M32 fallita: {io_err}")
                        m32_out = None
                if m32_out is None:
                    try:
                        m32_out = mido.open_output(output_name)
                        print(f"✅ Porta DAW M32 trovata: {output_name}")
                    except Exception as out_err:
                        print(f"⚠️ Impossibile aprire porta DAW M32: {out_err}")
                        m32_out = None

            try:
                if use_ioport and m32_out is not None:
                    inport = m32_out
                else:
                    inport = mido.open_input(port_name)
            except Exception as midi_err:
                if m32_out:
                    try: m32_out.close()
                    except: pass
                osd.update("MIDI ERROR", "OCCUPATA", "Chiudi DAW", duration=5000)
                if m32_out:
                    _notify_m32_status(m32_out, "MIDI ERROR", "OCCUPATA", "Chiudi DAW")
                print(f"❌ Errore MIDI: {midi_err}")
                time.sleep(5)
                continue

            last_action_time = time.time()
            last_idle_shown = 0.0
            idle_stop = threading.Event()

            if m32_out:
                def _idle_loop():
                    nonlocal last_idle_shown
                    while not idle_stop.wait(1.0):
                        now = time.time()
                        if now - last_action_time >= IDLE_STATUS_INTERVAL and now - last_idle_shown >= IDLE_STATUS_INTERVAL:
                            _display_idle_status(m32_out)
                            last_idle_shown = now
                threading.Thread(target=_idle_loop, daemon=True).start()

            try:
                with inport:
                    def update_status(ctrl, func, val="", duration=3000):
                        nonlocal last_action_time, last_idle_shown
                        last_action_time = time.time()
                        last_idle_shown = 0.0
                        osd.update(ctrl, func, val, duration=duration)
                        if m32_out:
                            _notify_m32_status(m32_out, ctrl, func, val)

                    if m32_out:
                        _notify_m32_status(m32_out, "M32 COMMANDER", "ONLINE", "DAW PORT READY")
                    osd.update("M32 COMMANDER", "SYSTEM ONLINE", "Pronto al controllo", duration=3000)
                    update_status("M32 COMMANDER", "SYSTEM ONLINE", "Pronto al controllo")
                    for msg in inport:
                        try:
                            if msg.type == "control_change":
                                mapped_app = config.KNOB_MAPPINGS.get(msg.control)
                                if mapped_app and mapped_app != "Nessuna":
                                    vol = set_specific_app_volume(mapped_app, msg.value)
                                    if vol is not None:
                                        # Gestione nome display
                                        if isinstance(mapped_app, (list, tuple, set)):
                                            display_name = str(list(mapped_app)[0]).split(".")[0]
                                        else:
                                            display_name = str(mapped_app).split(".")[0]
                                        update_status(display_name.upper(), f"Vol: {vol}%")
                                    continue
                                if msg.control == 1:
                                    val = round((msg.value / 127.0) * 100) # val is 0-100
                                    set_global_volume(val) # Chiamata diretta alla funzione importata
                                    config.current_volume_level = val
                                    update_status("VOLUME", f"{val}%")
                                elif msg.control == 14:
                                    wp_path = r"C:\Program Files (x86)\Steam\steamapps\common\wallpaper_engine\wallpaper64.exe"
                                    if last_knob_14_val == -1:
                                        last_knob_14_val = msg.value
                                        continue

                                    if abs(msg.value - last_knob_14_val) >= 12:
                                        if os.path.exists(wp_path):
                                            # Invia l'input a Wallpaper Engine per passare al prossimo sfondo
                                            subprocess.Popen([wp_path, "-control", "nextWallpaper"], creationflags=0x08000000)

                                            # Aspetta che il processo asincrono scriva i nuovi dati su disco
                                            time.sleep(0.5) 

                                            # Recupera il nome aggiornato tramite la scansione universale
                                            name = get_current_wallpaper_name()
                                            update_status("WALLPAPER", name.upper())

                                        last_knob_14_val = msg.value
                                elif msg.control == 15:
                                    num_effetti = 13
                                    new_id = int((msg.value / 128) * num_effetti)
                                    if new_id >= num_effetti:
                                        new_id = num_effetti - 1
                                    config.current_effect_id = new_id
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
                                    ]
                                    update_status("CHROMA FX", f"MODE: {names[new_id]}")
                                elif msg.control == 16:
                                    if last_knob_16_val == -1:
                                        last_knob_16_val = msg.value
                                        continue
                                    diff = msg.value - last_knob_16_val
                                    if abs(diff) >= 15:
                                        if diff > 0:
                                            pyautogui.hotkey("ctrl", "win", "right")
                                            update_status("DESKTOP", "NEXT ➡️")
                                        else:
                                            pyautogui.hotkey("ctrl", "win", "left")
                                            update_status("DESKTOP", "PREV ⬅️")
                                        last_knob_16_val = msg.value
                                elif msg.control == 18:
                                    hwnd = win32gui.GetForegroundWindow()
                                    mode = 4 - int((msg.value / 128) * 3)
                                    if mode < 2:
                                        mode = 2
                                    set_glass_effect(hwnd, mode)
                                    alpha = int(150 + (msg.value / 127) * 105)
                                    style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
                                    win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE, style | win32con.WS_EX_LAYERED)
                                    win32gui.SetLayeredWindowAttributes(hwnd, 0, alpha, win32con.LWA_ALPHA)
                                    names = {2: "Mica", 3: "Acrylic", 4: "Tabbed"}
                                    update_status("GLASS ENGINE", f"{names.get(mode)} | {alpha}")
                                elif msg.control == 19:
                                    if last_knob_19_val == -1:
                                        last_knob_19_val = msg.value
                                        continue
                                    if msg.value > last_knob_19_val:
                                        pyautogui.hotkey("ctrl", "up")
                                    else:
                                        pyautogui.hotkey("ctrl", "down")
                                    last_knob_19_val = msg.value
                            elif msg.type == "note_on":
                                if msg.note == 72:
                                    update_status("SYSTEM", "RESTARTING...", "M32Admin Task")
                                    restart_keyboard_process()
                                    continue
                                if msg.note == 71:
                                    kill_msg = ACTION_REGISTRY["Nuclear Kill"]()
                                    update_status("NUCLEAR KILL", kill_msg, duration=5000)
                                    continue
                                action_name = config.NOTE_MAPPINGS.get(msg.note)
                                if action_name and action_name != "Nessuna":
                                    try:
                                        if action_name in ACTION_REGISTRY:
                                            res = ACTION_REGISTRY[action_name]()
                                            status = res if isinstance(res, str) else "DONE"
                                        else:
                                            status = toggle_system_app(action_name)
                                        display_name = action_name.split(".")[0].upper()[:18]
                                        if status in ["CLOSED", "TERMINATED 🛑"]:
                                            update_status("APP CHIUSA", display_name)
                                            play_closing_sequence()
                                        else:
                                            update_status(display_name, status)
                                    except Exception as e:
                                        update_status("ERROR", f"Nota {msg.note} fallita")
                                        print(f"Errore azione {action_name}: {e}")
                                    continue
                                elif msg.note in [68, 69, 70]:
                                    idx = msg.note - 68
                                    open_web_link(f"https://mail.google.com/mail/u/{idx}/#inbox")
                                    update_status("BROWSER", f"Apro Gmail profilo {idx}")
                                    continue
                        except Exception as inner_e:
                            print(f"⚠️ Errore comando MIDI: {inner_e}")
            finally:
                if 'idle_stop' in locals() and idle_stop is not None:
                    try:
                        idle_stop.set()
                    except: pass
                if m32_out:
                    try: m32_out.close()
                    except: pass
        except Exception as e:
            print("⚠️ MIDI worker riavvio:", repr(e))
            print(traceback.format_exc())
            try: pythoncom.CoUninitialize()
            except: pass
            time.sleep(2)
    try: pythoncom.CoUninitialize()
    except: pass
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
        print(f"DEBUG: [{time.strftime('%H:%M:%S')}] Oggetto OSD instanziato con successo.")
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
        
        threading.Thread(target=_start_razer_heartbeat, daemon=True).start()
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