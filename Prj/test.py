import requests
import json

url = "http://localhost:54235/razer/chromasdk"

# Payload semplificato al massimo (senza nested dictionaries)
payload = {
    "title": "M32_Controller",
    "description": "MIDI_Interface",
    "author": {
        "name": "Nicola",
        "contact": "nicola@mail.com" # Non lasciare nulla a None/null
    },
    "device_supported": ["keyboard", "mouse", "mousepad"],
    "category": "application"
}

headers = {
    "Content-Type": "application/json"
}

try:
    # Usiamo json=payload che gestisce automaticamente la conversione
    r = requests.post(url, json=payload, headers=headers, timeout=5)
    print(f"Status: {r.status_code}")
    print(f"Risposta: {r.text}")
    
    # Se ricevi un link (URI), la sessione è partita!
    data = r.json()
    if "uri" in data:
        print(f"SUCCESS! Session URI: {data['uri']}")
    else:
        print("Ancora un errore nei parametri, ma ci siamo quasi.")
except Exception as e:
    print(f"Errore: {e}")