import os, time
import subprocess
import traceback

import psutil, pyautogui
import win32gui, win32con
from ctypes import cast, POINTER
from pycaw.pycaw import AudioUtilities
NOME_PROCESSO_YT = "YouTube Music.exe"
DETACHED_FLAGS = 0x00000008
def _find_exe(candidates: list[str]) -> str | None:
    return next((p for p in candidates if p and os.path.exists(p)), None)
def _is_process_running(process_name: str) -> bool:
    target = (process_name or "").lower()
    if target.endswith(".exe"): 
        target = target[:-4]
    for proc in psutil.process_iter(["name"]):
        try:
            pname = (proc.info["name"] or "").lower()
            if target in pname:
                return True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return False
def _kill_process_by_name(process_name: str) -> bool:
    target = (process_name or "").lower()
    if target.endswith(".exe"): 
        target = target[:-4]
    try:
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                pname = (proc.info['name'] or "").lower()
                if target in pname:
                    p = psutil.Process(proc.info['pid'])
                    for child in p.children(recursive=True):
                        child.kill()
                    p.kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return True
    except Exception as e:
        print(f"⚠️ Errore kill fuzzy {process_name}: {e}")
        return False
def play_closing_sequence():
    try:
        play_audio("FAAH.mp3")
    except Exception as e:
        print(f"⚠️ Errore audio chiusura: {e}")
def play_audio(file_path):
    abs_path = os.path.abspath(file_path)
    ps_command = (
        "[void][System.Reflection.Assembly]::LoadWithPartialName('PresentationCore'); "
        f"$m = New-Object System.Windows.Media.MediaPlayer; "
        f"$m.Open('{abs_path}'); "
        f"$m.Play(); "
        "Start-Sleep -s 5; "
        "$m.Close()"
    )
    try:
        subprocess.Popen(
            ["powershell", "-WindowStyle", "Hidden", "-ExecutionPolicy", "Bypass", "-Command", ps_command], 
            creationflags=0x00000008
        )
        print("🔊 Suono forzato avviato con caricamento librerie.")
    except Exception as e:
        print(f"❌ Errore: {e}")
def toggle_application(exe_path, process_name):
    if process_name is None:
        process_name = os.path.basename(exe_path)
    if _is_process_running(process_name):
        _kill_process_by_name(process_name)
        return "CLOSED"
    if os.path.exists(exe_path):
        DETACHED_PROCESS = 0x00000008
        if "Discord" in exe_path:
            comando = f'"{exe_path}" --processStart Discord.exe'
        else:
            comando = f'"{exe_path}"'
        subprocess.Popen(
            comando, 
            shell=True, 
            creationflags=DETACHED_PROCESS
        )
        return "OPENED"
    return "NOT_FOUND"
def super_toggle(process_name, task_name):
    targets = ["ZenlessZoneZero", "HoYoPlay", "acebase"]
    is_running = any(_is_process_running(t) for t in targets)
    if is_running:
        all_killed = True
        for target_proc_name in targets:
            if not _kill_process_by_name(target_proc_name):
                all_killed = False
        return "TERMINATED 🛑" if all_killed else "CLOSE_FAILED"
    else:
        subprocess.Popen(f'schtasks /run /tn "{task_name}"', shell=True)
        return "LAUNCHED 🚀"
def toggle_yt_music():
    if _is_process_running(NOME_PROCESSO_YT):
        _kill_process_by_name(NOME_PROCESSO_YT)
        return "CLOSED"
    else:
        user_home = os.path.expanduser("~")
        path_yt = os.path.join(user_home, r"AppData\Local\Programs\youtube-music\YouTube Music.exe")
        if os.path.exists(path_yt):
            subprocess.Popen(f'"{path_yt}"', shell=True, creationflags=DETACHED_FLAGS)
            return "OPENED"
        return "NOT_FOUND"
def set_app_volume(volume_level, app_name="YouTube Music.exe"):
    sessions = AudioUtilities.GetAllSessions()
    for session in sessions:
        interface = session.SimpleAudioVolume
        if session.Process and session.Process.name().lower() == app_name.lower():
            interface.SetMasterVolume(volume_level / 100, None)
            return True
    return False
def toggle_app_advanced(exe_path, process_name=None):
    if process_name is None:
        process_name = os.path.basename(exe_path)
    if _is_process_running(process_name):
        _kill_process_by_name(process_name)
        return "CLOSED"
    if os.path.exists(exe_path):
        subprocess.Popen(exe_path, shell=False, creationflags=subprocess.DETACHED_PROCESS)
        return "OPENED"
    else:
        return "NOT_FOUND"
def toggle_discord():
    local_appdata = os.getenv('LOCALAPPDATA')
    update_exe = os.path.join(local_appdata, "Discord", "Update.exe")
    process_to_kill = "Discord.exe"
    if _is_process_running(process_to_kill):
        _kill_process_by_name(process_to_kill)
        return "CLOSED"
    else:
        comando = f'"{update_exe}" --processStart Discord.exe'
        try:
            subprocess.Popen(comando, shell=True, creationflags=0x00000008)
            return "OPENED"
        except Exception as e:
            print(f"Errore apertura: {e}")
            return "ERROR"
def open_web_link(url):
    try:
        subprocess.Popen(f'start "" "{url}"', shell=True)
        return True
    except Exception as e:
        print(f"Errore apertura link: {e}")
        return False
def get_system_apps():
    apps = {}
    search_paths = [
        os.path.join(os.environ.get("ProgramData", "C:\\ProgramData"), "Microsoft\\Windows\\Start Menu\\Programs"),
        os.path.join(os.environ.get("AppData", ""), "Microsoft\\Windows\\Start Menu\\Programs"),
    ]
    for path in search_paths:
        if not os.path.exists(path): continue
        for root, dirs, files in os.walk(path):
            for file in files:
                if file.lower().endswith((".lnk", ".url")):
                    name = os.path.splitext(file)[0]
                    if name not in apps and "uninstall" not in name.lower() and "manual" not in name.lower():
                        apps[name] = os.path.join(root, file)
    return apps
def toggle_system_app(app_name):
    name_low = app_name.lower()
    if _is_process_running(name_low):
        _kill_process_by_name(name_low)
        return "CLOSED"
    apps = get_system_apps()
    if app_name in apps:
        lnk_path = apps[app_name]
        try:
            import pythoncom
            from win32com.client import Dispatch
            pythoncom.CoInitialize()
            shell = Dispatch("WScript.Shell")
            shortcut = shell.CreateShortCut(lnk_path)
            target_path = shortcut.Targetpath
            if target_path and target_path.lower().endswith(".exe"):
                exe_name = os.path.basename(target_path)
                if _is_process_running(exe_name):
                    _kill_process_by_name(exe_name)
                    return "CLOSED"
        except Exception:
            pass
        finally:
            try: pythoncom.CoUninitialize()
            except: pass
        try:
            subprocess.Popen(f'start "" "{lnk_path}"', shell=True)
            return "OPENED"
        except Exception as e:
            print(f"Errore toggle system app: {e}")
            return "ERROR"
    return "NOT_FOUND"
def _is_process_running_simple(name):
    for proc in psutil.process_iter(['name']):
        try:
            if proc.info['name'] and name.lower() in proc.info['name'].lower():
                return True
        except: continue
    return False
def set_global_volume(val):
    try:
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import IAudioEndpointVolume
        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        volume = cast(interface, POINTER(IAudioEndpointVolume))
        volume.SetMasterVolumeLevelScalar(val / 100, None)
    except Exception as e:
        print(f"Errore impostazione volume globale: {e}")
def toggle_fxsound():
    try:
        pyautogui.hotkey("ctrl", "shift", "q")
        return "TOGGLED"
    except: return "ERROR"
def kill_all_apps():
    apps_to_kill = [
        "Discord.exe", 
        "YouTube Music.exe", 
        "opera.exe", 
        "msedge.exe",
        "Taskmgr.exe",
        "code.exe",
        "Microsoft.Media.Player.exe",
        "Microsoft.Photos.exe",
        "powershell.exe",
        "cmd.exe",
        "ZenlessZoneZero.exe",
        "RobloxPlayerBeta.exe",
    ]
    subprocess.run('powershell -Command "(New-Object -ComObject Shell.Application).Windows() | foreach {$_.Quit()}"', shell=True)
    chiusi = 0
    for app in apps_to_kill:
        try:
            if _is_process_running(app):
                if _kill_process_by_name(app):
                    chiusi += 1
        except Exception as e:
            print(f"Errore durante la chiusura di {app}: {e}")
    return chiusi