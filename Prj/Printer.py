import mido

# Stampa i nomi dei dispositivi per trovare quello giusto
print(mido.get_input_names())

# Sostituisci 'Nome del tuo Traktor' con quello che leggi sopra
with mido.open_input('KOMPLETE KONTROL M32 MIDI 0') as inport:
    print("Muovi un knob...")
    for msg in inport:
        print(msg)