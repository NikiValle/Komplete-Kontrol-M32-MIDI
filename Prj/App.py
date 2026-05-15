import os
import sys

# --- LOGICA DI CONNESSIONE AGGRESSIVA ---
def get_razer_session():
    # Porte standard + porte dinamiche Windows
    ports = [54235, 54236, 54237, 49336, 49337, 50001]
    headers = {"Content-Type": "application/json"}
    payload = {
        "title": "M32_Commander_V27",
        "description": "MIDI Interface",
        "author": {"name": "DJ"},
        "device_supported": ["keyboard"],
        "category": "application"
    }

    print("\n--- 🔍 SCANSIONE PORTA SDK ---")
    for p in ports:
        url = f"http://127.0.0.1:{p}/razer/chromasdk"
        try:
            print(f"Tentativo su porta {p}...", end=" ", flush=True)
            r = requests.post(url, json=payload, timeout=1.5)
            if r.status_code == 200:
                uri = r.json().get("uri")
                print(f"✅ TROVATA!")
                return uri
            else:
                print(f"❌ (Stato: {r.status_code})")
        except requests.exceptions.ConnectionError:
            print("🚫 Chiusa")
        except Exception as e:
            print(f"⚠️ Errore: {e}")
    return None

if __name__ == "__main__":
    app = OSD()
    razer_uri = get_razer_session()

    if razer_uri:
        print(f"🔗 Sessione Attiva: {razer_uri}")
        
        # Avvio dei thread
        threading.Thread(target=midi_worker, args=(app,), daemon=True).start()
        threading.Thread(target=animation_loop, daemon=True).start()
        
        # Heartbeat dedicato
        def hb():
            while True:
                try: requests.put(f"{razer_uri}/heartbeat", timeout=1)
                except: break
                time.sleep(5)
        threading.Thread(target=hb, daemon=True).start()
        
        app.root.mainloop()
    else:
        print("\n" + "!"*40)
        print("ERRORE: IMPOSSIBILE STABILIRE UNA SESSIONE.")
        print("Assicurati che:")
        print("1. Razer Synapse 3 sia AGGIORNATO.")
        print("2. 'Chroma Connect' sia installato e attivo.")
        print("3. Il Firewall non blocchi le porte 54235-54237.")
        print("!"*40)
        os.system("pause")