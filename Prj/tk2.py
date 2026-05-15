import mido
import requests
import time
import sys
import threading

# --- CONFIGURAZIONE ---
RAZER_URL = "http://localhost:54235/razer/chromasdk"

def setup_razer():
    payload = {
        "title": "Traktor Bridge",
        "description": "MIDI to RGB",
        "author": {"name": "Nicola", "contact": "mail@mail.com"},
        "device_supported": ["keyboard", "mouse", "mousepad"],
        "category": "application"
    }
    try:
        resp = requests.post(RAZER_URL, json=payload, timeout=2)
        if resp.status_code == 200:
            return resp.json().get("uri")
    except:
        return None
    return None

def set_color(uri, r, g, b):
    if not uri: return
    # Formato colore Razer: BGR espresso in numero intero
    color_int = (b << 16) + (g << 8) + r
    requests.put(f"{uri}/keyboard", json={
        "effect": "CHROMA_STATIC",
        "param": {"color": color_int}
    })

# --- AVVIO ---
print("Inizializzazione...")
uri = setup_razer()

if not uri:
    print("ERRORE: Impossibile connettersi a Razer. Verifica Synapse.")
    sys.exit()

print(f"Connesso! Sessione: {uri}")

try:
    # Cerca il controller MIDI (Traktor)
    input_names = mido.get_input_names()
    print(f"Dispositivi trovati: {input_names}")
    
    # Sostituisci con una parte del nome del tuo controller
    name = ['KOMPLETE KONTROL M32 MIDI 0']
    if not name:
        print("Controller Traktor non trovato!")
        sys.exit()

    with mido.open_input(name[0]) as inport:
        print(f"Ascolto su: {name[0]}")
        r, g, b = 0, 0, 0
        for msg in inport:
            if msg.type == 'control_change':
                # Esempio: Knob 10=R, 11=G, 12=B
                if msg.control == 14: r = msg.value * 2
                if msg.control == 15: g = msg.value * 2
                if msg.control == 16: b = msg.value * 2
                set_color(uri, r, g, b)
                print(f"RGB: {r},{g},{b}")

except KeyboardInterrupt:
    print("\nChiusura pulita...")
    if uri:
        requests.delete(uri) # Chiude la sessione Razer correttamente
        def heartbeat_loop(uri): """Invia un segnale ogni 5 secondi per mantenere viva la sessione."""
    # L'endpoint corretto per il battito è l'URI della sessione stessa + /heartbeat
    heartbeat_url = f"{uri}/heartbeat"
    print(f"[Heartbeat] Avviato su {heartbeat_url}")
    
    while True:
        try:
            # Una PUT vuota basta a resettare il timer di inattività di Razer
            response = requests.put(heartbeat_url, timeout=2)
            if response.status_code != 200:
                print("[Heartbeat] Errore: Sessione scaduta?")
                break
        except Exception as e:
            print(f"[Heartbeat] Connessione persa: {e}")
            break
        
        time.sleep(5) # Razer scade dopo 10-15s, 5s è un margine sicuro

def start_application():
    # 1. Setup Razer (come abbiamo fatto prima)
    # uri = setup_razer() 
    uri = "http://localhost:54235/razer/chromasdk/tuo_id_sessione" # Esempio
    
    if uri:
        # 2. Avvia il battito cardiaco in un Thread separato (Daemon)
        # Il flag 'daemon=True' fa sì che il thread muoia quando chiudi lo script principale
        hb_thread = threading.Thread(target=heartbeat_loop, args=(uri,), daemon=True)
        hb_thread.start()

        # 3. Loop MIDI Principale
        print("Loop MIDI attivo...")
        # ... tuo codice mido ...