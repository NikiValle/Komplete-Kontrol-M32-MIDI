import sys
import time
import mido

def monitor_midi():
    print("=" * 60)
    print("        MONITOR CONTROLLER MIDI - IDENTIFICATORE NOTE        ")
    print("=" * 60)

    # 1. Elenca i dispositivi MIDI disponibili
    input_devices = mido.get_input_names()
    
    if not input_devices:
        print("❌ Nessun controller MIDI rilevato. Controlla la connessione USB!")
        sys.exit()

    print("Dispositivi trovati:")
    for i, name in enumerate(input_devices):
        print(f"  [{i}] {name}")
    print("-" * 60)

    # 2. Selezione del dispositivo (usa il primo se ce n'è solo uno)
    if len(input_devices) == 1:
        device_index = 0
        print(f"Connessione automatica a: {input_devices[0]}")
    else:
        try:
            device_index = int(input("Inserisci il numero del dispositivo da monitorare: "))
        except ValueError:
            device_index = 0
            print(f"Selezione non valida. Uso il primo dispositivo: {input_devices[0]}")

    selected_device = input_devices[device_index]

    # 3. Mappa per convertire il numero MIDI in nome della nota musicale
    NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

    def get_note_name(midi_number):
        # Calcola l'ottava e il nome della nota
        octave = (midi_number // 12) - 1
        note_index = midi_number % 12
        return f"{NOTE_NAMES[note_index]}{octave}"

    # 4. Apertura della porta e ascolto dei messaggi
    print(f"\n🚀 Ascolto attivo su: '{selected_device}'")
    print("Premi i tasti o muovi i fader sul tuo controller... (Ctrl+C per uscire)\n")
    print(f"{'TIPO MSG':<12} | {'CANALE':<6} | {'NOTA/CC':<7} | {'NOME NOTA':<10} | {'VALORE/VELOCITY'}")
    print("-" * 60)

    try:
        with mido.open_input(selected_device) as inport:
            for msg in inport:
                # Intercettiamo i messaggi di nota premuta (note_on) e rilasciata (note_off)
                if msg.type in ['note_on', 'note_off']:
                    note_name = get_note_name(msg.note)
                    # Un note_on con velocity 0 viene spesso usato come note_off
                    msg_type = "NOTE ON" if msg.type == 'note_on' and msg.velocity > 0 else "NOTE OFF"
                    
                    print(f"{msg_type:<12} | {msg.channel:<6} | {msg.note:<7} | {note_name:<10} | {msg.velocity}")
                
                # Intercettiamo anche manopole, fader o pitch bend (Control Change)
                elif msg.type == 'control_change':
                    print(f"{'CTRL CHG':<12} | {msg.channel:<6} | {msg.control:<7} | {'-':<10} | {msg.value}")
                
                else:
                    # Altri tipi di messaggi (Pitch bend, Aftertouch, ecc.)
                    print(f"{msg.type.upper():<12} | {getattr(msg, 'channel', 0):<6} | {'-':<7} | {'-':<10} | {repr(msg)}")

    except KeyboardInterrupt:
        print("\n\n🛑 Monitoraggio interrotto dall'utente. Monitor chiuso.")

if __name__ == "__main__":
    monitor_midi()