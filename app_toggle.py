import os, time
import subprocess

import psutil, pyautogui
from pycaw.pycaw import AudioUtilities
NOME_PROCESSO_YT = "YouTube Music.exe"
DETACHED_FLAGS = 0x00000008 | 0x08000000
def toggle_application(exe_path, process_name):
    if process_name is None:
        process_name = os.path.basename(exe_path)

    # 1. CONTROLLO CHIUSURA (Aggressivo)
    running_processes = [p for p in psutil.process_iter(['name']) if p.info['name'] and p.info['name'].lower() == process_name.lower()]
    
    if running_processes:
        # Usiamo taskkill con /F (force) e /T (tree) per chiudere tutto, anche i sottoprocessi
        subprocess.run(f'taskkill /f /im "{process_name}" /t', shell=True, capture_output=True)
        return "CLOSED"

    # 2. APERTURA (Indipendente dallo schermo intero)
    if os.path.exists(exe_path):
        # DETACHED_PROCESS: l'app nasce slegata da Python
        # HIGH_PRIORITY_CLASS: dà un piccolo boost per "bucare" il focus del gioco
        CREATE_NO_WINDOW = 0x08000000
        DETACHED_PROCESS = 0x00000008
        
        # Per Discord usiamo il comando specifico, per le altre l'exe diretto
        if "Discord" in exe_path:
            comando = f'"{exe_path}" --processStart Discord.exe'
        else:
            comando = f'"{exe_path}"'

        subprocess.Popen(
            comando, 
            shell=True, 
            creationflags=DETACHED_PROCESS | CREATE_NO_WINDOW
        )
        return "OPENED"
    
    return "NOT_FOUND"
def super_toggle(process_name, task_name):
    # Usiamo nomi generici per beccare tutto il pacchetto HoYoverse
    targets = ["ZenlessZoneZero", "HoYoPlay", "acebase"]
    
    # Controllo se il gioco è effettivamente in esecuzione
    is_running = False
    for proc in psutil.process_iter(['name']):
        try:
            if any(t.lower() in (proc.info['name'] or "").lower() for t in targets):
                is_running = True
                break
        except (psutil.AccessDenied, psutil.NoSuchProcess):
            continue

    if is_running:
        # --- LOGICA DI CHIUSURA FORZATA ---
        # Costruiamo il comando PowerShell che hai testato con successo
        # -WindowStyle Hidden evita che compaia la finestra nera che hai visto prima
        ps_command = (
            "Stop-Process -Name 'ZenlessZoneZero' -Force -ErrorAction SilentlyContinue; "
            "Stop-Process -Name 'HoYoPlay' -Force -ErrorAction SilentlyContinue"
        )
        
        subprocess.run([
            "powershell", 
            "-NoProfile", 
            "-WindowStyle", "Hidden", 
            "-Command", ps_command
        ], capture_output=True)

        # Piccolo delay per permettere all'anti-cheat di scaricarsi dai driver
        time.sleep(1)
        return "TERMINATED 🛑"

    else:
        # --- LOGICA DI AVVIO ---
        # Lancio tramite Task Scheduler per mantenere i privilegi Admin del gioco
        subprocess.Popen(f'schtasks /run /tn "{task_name}"', shell=True)
        return "LAUNCHED 🚀"
def toggle_yt_music():
    """ Toggle specifico per YT Music (senza pyautogui) """
    is_running = False
    for proc in psutil.process_iter(['name']):
        try:
            if proc.info['name'] and NOME_PROCESSO_YT.lower() in proc.info['name'].lower():
                is_running = True
                break
        except: continue
            
    if is_running:
        subprocess.run(f'taskkill /f /im "{NOME_PROCESSO_YT}" /t', shell=True, capture_output=True)
    else:
        # Sostituito pyautogui con apertura diretta per evitare blocchi fullscreen
        # NOTA: Assicurati di avere il percorso corretto qui sotto
        user_home = os.path.expanduser("~")
        path_yt = os.path.join(user_home, r"AppData\Local\Programs\youtube-music\YouTube Music.exe")
        subprocess.Popen(f'"{path_yt}"', shell=True, creationflags=DETACHED_FLAGS)
def set_app_volume(volume_level, app_name="YouTube Music.exe"):
    """
    Imposta il volume di un'app specifica.
    volume_level: da 0 a 100
    app_name: "YouTube Music.exe" o "chrome.exe" se lo usi da browser
    """
    sessions = AudioUtilities.GetAllSessions()
    for session in sessions:
        interface = session.SimpleAudioVolume
        if session.Process and session.Process.name().lower() == app_name.lower():
            # Trasforma 0-100 in 0.0-1.0
            interface.SetMasterVolume(volume_level / 100, None)
            return True
    return False
def toggle_app_advanced(exe_path, process_name=None):
    """
    Apre tramite percorso, ma chiude cercando un nome processo specifico.
    Se process_name è None, usa il nome del file nell'exe_path.
    """
    # Se non specifichiamo il processo, prendiamolo dal percorso (es. Discord.exe)
    if process_name is None:
        process_name = os.path.basename(exe_path)
    
    is_running = False
    
    # 1. CONTROLLO CHIUSURA (Cerca "Discord.exe")
    for proc in psutil.process_iter(['name']):
        try:
            if proc.info['name'] and proc.info['name'].lower() == process_name.lower():
                # Chiude l'albero dei processi (Discord ne apre molti)
                subprocess.run(f'taskkill /f /im "{process_name}" /t', shell=True, capture_output=True)
                is_running = True
                # Non facciamo break subito perché Discord ha spesso 3-4 processi attivi
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    if is_running:
        return "CLOSED"

    # 2. CONTROLLO APERTURA (Lancia "Update.exe")
    if os.path.exists(exe_path):
        # Lancia l'app senza bloccare Python e senza finestre nere
        subprocess.Popen(exe_path, shell=False, creationflags=subprocess.DETACHED_PROCESS)
        return "OPENED"
    else:
        return "NOT_FOUND"
def toggle_discord():
    # 1. Configurazione Percorsi
    local_appdata = os.getenv('LOCALAPPDATA')
    # Il percorso dell'updater (il launcher ufficiale)
    update_exe = os.path.join(local_appdata, "Discord", "Update.exe")
    # Il nome del processo da KILLARE
    process_to_kill = "Discord.exe"

    # 2. Controllo se è già aperto
    is_running = False
    for proc in psutil.process_iter(['name']):
        try:
            if proc.info['name'] and proc.info['name'].lower() == process_to_kill.lower():
                is_running = True
                break
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    if is_running:
        # CHIUSURA: Killiamo tutti i processi "Discord.exe"
        subprocess.run(f'taskkill /f /im "{process_to_kill}" /t', shell=True, capture_output=True)
        return "CLOSED"
    else:
        # APERTURA: Questo è il comando "magico" che usa il collegamento sul Desktop
        # Comando: "C:\...\Update.exe" --processStart Discord.exe
        comando = f'"{update_exe}" --processStart Discord.exe'
        
        try:
            subprocess.Popen(comando, shell=True)
            return "OPENED"
        except Exception as e:
            print(f"Errore apertura: {e}")
            return "ERROR"
def open_web_link(url):
    try:
        subprocess.Popen(f'start "" "{url}"', shell=True, creationflags=0x08000000)
        return True
    except Exception as e:
        print(f"Errore apertura link: {e}")
        return False
def kill_all_apps():
    # Lista dei processi da chiudere (aggiungi qui quelli che usi)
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
            # Verifichiamo se il processo esiste prima di provare a killarlo
            # per evitare messaggi d'errore inutili in console
            for proc in psutil.process_iter(['name']):
                if proc.info['name'] and proc.info['name'].lower() == app.lower():
                    subprocess.run(f'taskkill /f /im "{app}" /t', shell=True, capture_output=True)
                    chiusi += 1
                    break # Passa alla prossima app della lista
        except Exception as e:
            print(f"Errore durante la chiusura di {app}: {e}")
    return chiusi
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