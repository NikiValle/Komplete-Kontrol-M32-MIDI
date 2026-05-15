import tkinter as tk
import os

def debug_image(image_path):
    print(f"--- DEBUG IMMAGINE AVVIATO ---")
    
    # 1. Controllo Esistenza File
    if not os.path.exists(image_path):
        print(f"❌ ERRORE: Il file non esiste al percorso: {image_path}")
        return
    else:
        print(f"✅ File trovato. Dimensione: {os.path.getsize(image_path)} bytes")

    # 2. Controllo Estensione
    ext = os.path.splitext(image_path)[1].lower()
    if ext not in ['.png', '.gif']:
        print(f"⚠️ ATTENZIONE: Tkinter potrebbe non leggere i file {ext}. Usa .png o .gif")

    try:
        print("🛠️ Inizializzazione Tkinter...")
        root = tk.Tk()
        root.attributes("-fullscreen", True)
        root.attributes("-topmost", True)
        root.config(bg='red') # Sfondo rosso per capire se la finestra si apre ma l'immagine è trasparente
        
        print("🖼️ Caricamento PhotoImage...")
        img = tk.PhotoImage(file=image_path)
        
        print("🏷️ Creazione Label...")
        label = tk.Label(root, image=img, bg='black')
        label.pack(expand=True)
        
        # Salvataggio referenza (Garbage Collection fix)
        label.image = img 
        
        print("🚀 Avvio mainloop (Premi Alt+F4 per chiudere)...")
        # Chiudi dopo 5 secondi automaticamente per il test
        root.after(5000, lambda: [print("⏱️ Timeout raggiunto, chiusura..."), root.destroy()])
        root.mainloop()
        print("✅ Test completato con successo.")
        
    except Exception as e:
        print(f"❌ CRASH DURANTE L'ESECUZIONE: {e}")
debug_image(r"C:\Users\Nicola Valle\Desktop\Yes\jesus_cross.png")