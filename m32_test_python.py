import mido
import time
# 1. Scansione di tutte le porte disponibili nel sistema
porte_input = mido.get_input_names()
porte_output = mido.get_output_names()

# Cerchiamo la stringa "DAW" che abbiamo visto attivarsi nelle preferenze
nome_porta_in = next((p for p in porte_input if "DAW" in p or "M DAW" in p), None)
nome_porta_out = next((p for p in porte_output if "DAW" in p or "M DAW" in p), None)

if not nome_porta_in:
    print("[-] ERRORE: Canale DAW non trovato tra gli ingressi di Windows.")
    print("    Chiudi il software Komplete Kontrol (se è aperto) per liberare la porta!")
    exit()

print(f"[✓] Porta Ingressi DAW Rilevata:  '{nome_porta_in}'")
if nome_porta_out:
    print(f"[✓] Porta Uscite DAW Rilevata:    '{nome_porta_out}'")
print("-" * 50)

# 2. Funzione di Callback che si attiva quando premi i tasti DAW (Play, Rec, Stop, ecc.)
def ricevi_da_canale_daw(message):
    print(f"[DAW IN] Ricevuto: {message}")
    
    # Se la M32 comunica in formato Mackie Control (MCU), i tasti DAW inviano Note_On/Note_Off
    if message.type == 'note_on':
        print(f"   ↳ Tasto DAW Premuto -> ID Tasto: {message.note} | Pressione: {message.velocity}")
    elif message.type == 'note_off':
        print(f"   ↳ Tasto DAW Rilasciato -> ID Tasto: {message.note}")
    elif message.type == 'control_change':
        print(f"   ↳ Encoder/Manopola DAW -> CC: {message.control} | Valore: {message.value}")

# 3. Apertura delle porte in modalità esclusiva per il tuo script
try:
    # Apriamo l'input per ascoltare i tasti
    in_port = mido.open_input(nome_porta_in, callback=ricevi_da_canale_daw)
    print("[✓] Ascolto avviato con successo sul canale DAW.")
    
    # Se presente, apriamo l'output per poter inviare comandi/accendere LED alla tastiera
    out_port = mido.open_output(nome_porta_out) if nome_porta_out else None
    if out_port:
        print("[*] Canale di output pronto. Invio segnale di handshake (MCU Start)...")
        # Invia un classico messaggio Mackie Control per dire alla tastiera che la DAW è attiva
        # Molte tastiere accendono i LED stabili quando ricevono questo segnale di Host Ready
        out_port.send(mido.Message('note_on', note=0, velocity=127)) 
    
    print("\n[*] Premi i tasti di trasporto (Play, Stop, Rec, Loop) sulla M32.")
    print("[*] Premi CTRL+C per arrestare il programma.\n")
    
    # Mantiene il processo attivo
    while True:
        time.sleep(0.1)

except IOError:
    print(f"\n[-] ERRORE CRITICO: Impossibile agganciare la porta.")
    print("    La porta è bloccata da un'applicazione aperta. Chiudi Komplete Kontrol o la tua DAW.")
except KeyboardInterrupt:
    print("\n[-] Chiusura del programma e rilascio delle porte.")
finally:
    # Assicura la chiusura pulita delle porte altrimenti Windows le blocca
    if 'in_port' in locals(): in_port.close()
    if 'out_port' in locals() and out_port: out_port.close()