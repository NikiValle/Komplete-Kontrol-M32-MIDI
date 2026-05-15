import mido
import requests
import time
import threading
import subprocess
import os
import pyautogui
import psutil
from PIL import ImageGrab
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
import tkinter as tk

# --- 1. CONFIGURAZIONE PERCORSI ---
WE_PATH = r"C:\Program Files (x86)\Steam\steamapps\common\wallpaper_engine\wallpaper32.exe"
WALLPAPER_SLOTS = {
    41: r"C:\Percorso\Wallpaper1.json", # Nota 41
    42: r"C:\Percorso\Wallpaper2.json", # Nota 42
    43: r"C:\Percorso\Wallpaper3.json", # Nota 43
    44: r"C:\Percorso\Wallpaper4.json", # Nota 44
    45: r"C:\Percorso\Wallpaper5.json"  # Nota 45
}

# --- 2. CLASSI DI SUPPORTO ---
class Color:
    def __init__(self, r=0, g=0, b=0):
        self.r, self.g, self.b = max(0, min(255, int(r))), max(0, min(255, int(g))), max(0, min(255, int(b)))
    def to_bgr(self): return (self.b << 16) + (self.g << 8) + self.r

class OSD:
    def __init__(self):
        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True, "-alpha", 0.0)
        self.root.geometry("400x120+760+800")
        self.label = tk.Label(self.root, text="", font=("Segoe UI", 12, "bold"), bg="#111", fg="#00FF90", bd=2, relief="flat")
        self.label.pack(expand=True, fill="both")
    def popup(self, text):
        self.label.config(text=text)
        self.fade(0.1)
        threading.Timer(2.5, lambda: self.fade(-0.1)).start()
    def fade(self, delta):
        alpha = self.root.attributes("-alpha") + delta
        if 0 <= alpha <= 0.9:
            self.root.attributes("-alpha", alpha)
            self.root.after(30, lambda: self.fade(delta))

# --- 3. LOGICA HARDWARE E RAZER ---
def setup_razer():
    url = "http://localhost:54235/razer/chromasdk"
    payload = {
        "title": "New M32 Controller v2", # Cambia questo nome ogni volta che testi se fallisce
        "description": "Custom MIDI Interface",
        "author": {"name": "Nicola"},
        "device_supported": ["keyboard", "mouse", "mousepad"],
        "category": "application"
    }
    try:
        resp = requests.post(url, json=payload, timeout=2)
        return resp.json().get("uri")
    except: return None

def set_volume(val):
    try:
        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        volume = cast(interface, POINTER(IAudioEndpointVolume))
        volume.SetMasterVolumeLevelScalar(val / 127, None)
    except: pass

# --- 4. GHOST WRITER & AMBILIGHT ---
GHOST_PHRASES = ["Ciao! Sto mixando.", "Email: info@example.com", "GG WP!", "Sudo apt update"]
current_phrase_idx = 0

def get_ambilight_color():
    img = ImageGrab.grab().resize((1, 1))
    return img.getpixel((0, 0))

# --- 5. IL CUORE DEL PROGRAMMA ---
def main():
    uri = setup_razer()
    if not uri:
        print("Errore: Razer Synapse non rilevato.")
        return

    osd = OSD()
    threading.Thread(target=osd.root.mainloop, daemon=True).start()
    
    # Heartbeat per tenere attiva la connessione Razer
    threading.Thread(target=lambda: [requests.put(f"{uri}/heartbeat") or time.sleep(5) for _ in iter(int, 1)], daemon=True).start()

    # Variabili stato luci
    bg_color, wasd_color = Color(20, 20, 20), Color(255, 0, 0)

    try:
        with mido.open_input('KOMPLETE KONTROL M32 MIDI 0') as inport:
            osd.popup("SISTEMA PRONTO 🚀\nUsa i Knob per iniziare")
            
            for msg in inport:
                # --- GESTIONE KNOB (Colori e Ghost Select) ---
                if msg.type == 'control_change':
                    if 14 <= msg.control <= 16: # Background
                        if msg.control == 14: bg_color.r = msg.value * 2
                        if msg.control == 15: bg_color.g = msg.value * 2
                        if msg.control == 16: bg_color.b = msg.value * 2
                    
                    if msg.control == 1: # Volume
                        set_volume(msg.value)
                        osd.popup(f"VOLUME: {int(msg.value/127*100)}%")

                    if msg.control == 31: # Ghost Writer Selector
                        global current_phrase_idx
                        current_phrase_idx = int((msg.value/127) * (len(GHOST_PHRASES)-1))
                        osd.popup(f"GHOST READY:\n{GHOST_PHRASES[current_phrase_idx]}")

                # --- GESTIONE NOTE (Macro, Wallpaper, Screenshot) ---
                if msg.type == 'note_on':
                    # Screenshot (Nota 126)
                    if msg.note == 126:
                        if not os.path.exists("Screenshots"): os.makedirs("Screenshots")
                        path = f"Screenshots/Shot_{int(time.time())}.png"
                        ImageGrab.grab().save(path)
                        osd.popup("📸 SCREENSHOT SALVATO")
                    
                    # Ghost Writer Type (Nota 110)
                    if msg.note == 110:
                        pyautogui.write(GHOST_PHRASES[current_phrase_idx])
                    
                    # Wallpaper Engine Slots (41-45)
                    if msg.note in WALLPAPER_SLOTS:
                        subprocess.Popen([WE_PATH, "-control", "openWallpaper", "-file", WALLPAPER_SLOTS[msg.note]])
                        osd.popup(f"WALLPAPER SLOT {msg.note-40} 🌌")

                    # Ambilight Toggle (Esempio Nota 60)
                    if msg.note == 60:
                        r, g, b = get_ambilight_color()
                        bg_color = Color(r, g, b)
                        osd.popup("AMBILIGHT SYNC 🌈")

                # --- AGGIORNAMENTO LUCI RAZER ---
                # Costruisci griglia tastiera
                grid = [[bg_color.to_bgr() for _ in range(22)] for _ in range(6)]
                # WASD fissi
                for r, c in [(2,3), (3,2), (3,3), (3,4)]: grid[r][c] = wasd_color.to_bgr()
                
                # Update Hardware
                requests.put(f"{uri}/keyboard", json={"effect": "CHROMA_CUSTOM", "param": grid})
                
                # PC Health sul Goliathus (Stress test colore)
                cpu_usage = psutil.cpu_percent()
                health_color = Color(int((cpu_usage/100)*255), int(255-((cpu_usage/100)*255)), 0)
                requests.put(f"{uri}/mousepad", json={"effect": "CHROMA_STATIC", "param": {"color": health_color.to_bgr()}})

    except KeyboardInterrupt:
        requests.delete(uri)

if __name__ == "__main__":
    main()