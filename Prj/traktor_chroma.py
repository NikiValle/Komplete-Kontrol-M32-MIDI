import mido
import requests
import time
import threading

# --- CLASSE COLOR ---
class Color:
    def __init__(self, r=0, g=0, b=0):
        self.r = max(0, min(255, int(r)))
        self.g = max(0, min(255, int(g)))
        self.b = max(0, min(255, int(b)))
    def to_bgr_int(self):
        return (self.b << 16) + (self.g << 8) + self.r

# --- CONFIGURAZIONE ---
RAZER_BASE_URL = "http://localhost:54235/razer/chromasdk"

def setup_razer():
    payload = {
        "title": "Traktor Pro Bridge",
        "description": "Keyboard BG + Reactive Mouse",
        "author": {"name": "Nicola", "contact": "mail@mail.com"},
        "device_supported": ["keyboard", "mouse"],
        "category": "application"
    }
    try:
        resp = requests.post(RAZER_BASE_URL, json=payload, timeout=3)
        return resp.json().get("uri") if resp.status_code == 200 else None
    except: return None

def heartbeat(uri):
    while True:
        try: requests.put(f"{uri}/heartbeat", timeout=2)
        except: break
        time.sleep(5)

# --- FUNZIONI DI AGGIORNAMENTO ---

def update_all(uri, r_bg, g_bg, b_bg, r_wasd, g_wasd, b_wasd, reactive_color=None):
    bg_bgr = Color(r_bg, g_bg, b_bg).to_bgr_int()
    wasd_bgr = Color(r_wasd, g_wasd, b_wasd).to_bgr_int()

    # 1. Update Tastiera (Sfondo + WASD)
    grid = [[bg_bgr for _ in range(22)] for _ in range(6)]
    grid[2][3], grid[3][2], grid[3][3], grid[3][4] = wasd_bgr, wasd_bgr, wasd_bgr, wasd_bgr
    
    # 2. Update Mouse (Se reactive_color è presente, usa quello, altrimenti usa BG)
    mouse_bgr = reactive_color.to_bgr_int() if reactive_color else bg_bgr

    try:
        requests.put(f"{uri}/keyboard", json={"effect": "CHROMA_CUSTOM", "param": grid})
        requests.put(f"{uri}/mouse", json={"effect": "CHROMA_STATIC", "param": {"color": mouse_bgr}})
    except:
        pass

# --- MAIN ---
def main():
    uri = setup_razer()
    if not uri: return print("Razer Synapse non trovato.")
    threading.Thread(target=heartbeat, args=(uri,), daemon=True).start()

    try:
        device_name = 'KOMPLETE KONTROL M32 MIDI 0'
        with mido.open_input(device_name) as inport:
            print("Sistema Reattivo Pronto.")
            r, g, b, rw, gw, bw = 0, 0, 0, 0, 0, 0
            
            for msg in inport:
                # GESTIONE KNOB (Colori continui)
                if msg.type == 'control_change':
                    if msg.control == 14: r = msg.value * 2
                    if msg.control == 15: g = msg.value * 2
                    if msg.control == 16: b = msg.value * 2
                    if msg.control == 18: rw = msg.value * 2
                    if msg.control == 19: gw = msg.value * 2
                    if msg.control == 20: bw = msg.value * 2
                    update_all(uri, r, g, b, rw, gw, bw)

                # GESTIONE NOTE (Reattività istantanea)
                elif msg.type == 'note_on':
                    # Esempio: Se premi un tasto (nota 60), il mouse diventa Bianco per un istante
                    if msg.note == 60: 
                        update_all(uri, r, g, b, rw, gw, bw, reactive_color=Color(255, 255, 255))
                        time.sleep(0.1) # Breve flash
                        update_all(uri, r, g, b, rw, gw, bw) # Torna al colore BG
                
                print(f"BG: {r},{g},{b} | WASD: {rw},{gw},{bw}", end='\r')

    except KeyboardInterrupt:
        requests.delete(uri)

if __name__ == "__main__":
    main()