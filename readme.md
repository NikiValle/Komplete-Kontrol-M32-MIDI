# 🎹 MidiOS-Commander

Trasforma la tua **Komplete Kontrol M32** in una centrale di comando per Windows. Gestisci volume, effetti Razer Chroma e trasparenze Windows 11 (Mica) tramite i knob MIDI.

## ✨ Caratteristiche
- **Volume Control**: Mapping fluido tramite Knob 1.
- **Mica Styling**: Applica l'effetto Mica alle finestre attive (Knob 18).
- **Chroma Selector**: Switch tra i profili RGB Razer (Knob 15).
- **System Check**: Diagnostica istantanea sulla Nota 127.

## 🚀 Installazione
1. Collega la tua M32.
2. Installa le dipendenze: `pip install -r requirements.txt`
3. Esegui: `python src/main.py`

## 🛠️ Tecnologie
- Python 3.x
- Mido (MIDI Objects)
- Win32 API