import mido
import requests
import time
import threading
import keyboard
import win32gui
import win32con
import ctypes
import tkinter as tk
import random
import numpy as np

# --- COSTANTI DWM ---
DWMWA_SYSTEMBACKDROP_TYPE = 38
dwmapi = ctypes.windll.dwmapi

# --- STATO GLOBALE ---
current_effect_id = 0 
razer_uri = None
current_volume_level = 0 

# --- FUNZIONI DI RESET ---
def reset_transparency():
    try:
        hwnd = win32gui.GetForegroundWindow()
        dwmapi.DwmSetWindowAttribute(hwnd, DWMWA_SYSTEMBACKDROP_TYPE, ctypes.byref(ctypes.c_int(1)), 4)
        style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
        win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE, style & ~win32con.WS_EX_LAYERED)
        win32gui.RedrawWindow(hwnd, None, None, win32con.RDW_INVALIDATE | win32con.RDW_ERASE)
    except: pass

# --- CLASSE OSD ---
class OSD:
    def __init__(self):
        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True, "-alpha", 0.0)
        self.root.geometry("450x250+735+750")
        self.root.configure(bg="#00FF90")
        self.frame = tk.Frame(self.root, bg="#111", padx=20, pady=15)
        self.frame.pack(expand=True, fill="both", padx=2, pady=2)
        self.lbl_func = tk.Label(self.frame, text="", font=("Segoe UI", 18, "bold"), fg="#00FF90", bg="#111")
        self.lbl_func.pack()
        self.lbl_val = tk.Label(self.frame, text="", font=("Consolas", 13), fg="#EEE", bg="#111", justify="left")
        self.lbl_val.pack(pady=10)
        self.hide_job = None

    def update(self, func, val="", duration=1500):
        self.root.after(0, lambda: self._process_update(func, val, duration))

    def _process_update(self, func, val, duration):
        if self.hide_job: self.root.after_cancel(self.hide_job)
        self.lbl_func.config(text=str(func).upper())
        self.lbl_val.config(text=str(val))
        self.root.attributes("-alpha", 1.0)
        self.hide_job = self.root.after(duration, self._hide)

    def _hide(self):
        self.root.attributes("-alpha", 0.0)
        self.hide_job = None

# --- ENGINE ANIMAZIONE ---
def animation_loop():
    global current_effect_id, razer_uri, current_volume_level
    frame = 0
    while True:
        if not razer_uri or current_effect_id == 0:
            time.sleep(0.1)
            continue
            
        matrix = [[0 for _ in range(22)] for _ in range(6)]
        
        if current_effect_id == 1: # MUSIC STARLIGHT (REATTIVO)
            density = (current_volume_level / 127) * 0.35
            for r in range(6):
                for c in range(22):
                    if random.random() < density:
                        matrix[r][c] = random.randint(0, 0xFFFFFF)

        elif current_effect_id == 2: # CYBER WAVE
            for c in range(22):
                r_wave = int(3 + 2 * np.sin(frame * 0.2 + c * 0.4))
                if 0 <= r_wave < 6: matrix[r_wave][c] = 16711935 

        elif current_effect_id == 3: # MATRIX RAIN
            for c in range(22):
                r_head = (frame + (c * 7)) % 20
                if r_head < 6: matrix[r_head][c] = 65280
                if 0 <= r_head - 1 < 6: matrix[r_head-1][c] = 32768

        try:
            requests.put(f"{razer_uri}/keyboard", json={"effect": "CHROMA_CUSTOM", "param": matrix}, timeout=0.05)
        except: pass
        frame += 1
        time.sleep(0.04)

# --- MIDI WORKER ---
def midi_worker(osd):
    global current_effect_id, razer_uri, current_volume_level
    last_vol_val = 0
    vol_counter = 0
    port_name = next((p for p in mido.get_input_names() if 'M32' in p), None)
    if not port_name: return

    with mido.open_input(port_name) as inport:
        osd.update("SISTEMA", "V28 STABLE ONLINE")
        for msg in inport:
            if msg.type == 'control_change':
                if msg.control == 1: # VOLUME
                    current_volume_level = msg.value
                    vol_counter += 1
                    if vol_counter >= 2:
                        if msg.value > last_vol_val: keyboard.press_and_release('volume up')
                        elif msg.value < last_vol_val: keyboard.press_and_release('volume down')
                        vol_counter = 0
                    last_vol_val = msg.value
                    osd.update("VOLUME", f"{int(msg.value/1.27)}%")

                elif msg.control == 18: # VETRO
                    hwnd = win32gui.GetForegroundWindow()
                    inv_val = 127 - msg.value
                    mode = int((inv_val / 128) * 3) + 2 
                    dwmapi.DwmSetWindowAttribute(hwnd, DWMWA_SYSTEMBACKDROP_TYPE, ctypes.byref(ctypes.c_int(mode)), 4)
                    alpha = int(180 + (inv_val / 127) * 75) 
                    style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
                    win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE, style | win32con.WS_EX_LAYERED)
                    win32gui.SetLayeredWindowAttributes(hwnd, 0, alpha, win32con.LWA_ALPHA)
                    osd.update("VETRO", "ACRYLIC" if inv_val > 80 else "MICA")

                elif msg.control == 15: # CHROMA
                    names = ["OFF", "MUSIC STARLIGHT", "CYBER WAVE", "MATRIX RAIN"]
                    new_id = int((msg.value / 128) * len(names))
                    if new_id != current_effect_id:
                        current_effect_id = new_id
                        if new_id == 0 and razer_uri:
                            requests.put(f"{razer_uri}/keyboard", json={"effect": "CHROMA_NONE"})
                        osd.update("MODALITÀ", names[new_id])

            elif msg.type == 'note_on' and msg.note == 127: reset_transparency()

# --- MAIN (RIPRISTINO CONNESSIONE V23) ---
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
            razer_uri = res.get("uri")
            print(f"✅ RAZER CONNESSO: {razer_uri}")
        else:
            print(f"❌ Risposta Razer incompleta: {res}")
    except Exception as e:
        print(f"⚠️ Errore critico Razer: {e}")

    if razer_uri:
        # Heartbeat Thread
        def hb():
            while True:
                try: requests.put(f"{razer_uri}/heartbeat", timeout=1)
                except: break
                time.sleep(5)
        
        threading.Thread(target=midi_worker, args=(app,), daemon=True).start()
        threading.Thread(target=animation_loop, daemon=True).start()
        threading.Thread(target=hb, daemon=True).start()
        
        app.root.mainloop()
    else:
        print("Impossibile avviare senza sessione Razer.")
        time.sleep(5)