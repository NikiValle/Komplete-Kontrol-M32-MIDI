import tkinter as tk
import os
def debug_image(image_path):
    print(f"--- DEBUG IMMAGINE AVVIATO ---")
    if not os.path.exists(image_path):
        print(f"❌ ERRORE: Il file non esiste al percorso: {image_path}")
        return
    else:
        print(f"✅ File trovato. Dimensione: {os.path.getsize(image_path)} bytes")
    ext = os.path.splitext(image_path)[1].lower()
    if ext not in ['.png', '.gif']:
        print(f"⚠️ ATTENZIONE: Tkinter potrebbe non leggere i file {ext}. Usa .png o .gif")
    try:
        print("🛠️ Inizializzazione Tkinter...")
        root = tk.Tk()
        root.attributes("-fullscreen", True)
        root.attributes("-topmost", True)
        root.config(bg='red')
        print("🖼️ Caricamento PhotoImage...")
        img = tk.PhotoImage(file=image_path)
        print("🏷️ Creazione Label...")
        label = tk.Label(root, image=img, bg='black')
        label.pack(expand=True)
        label.image = img 
        print("🚀 Avvio mainloop (Premi Alt+F4 per chiudere)...")
        root.after(5000, lambda: [print("⏱️ Timeout raggiunto, chiusura..."), root.destroy()])
        root.mainloop()
        print("✅ Test completato con successo.")
    except Exception as e:
        print(f"❌ CRASH DURANTE L'ESECUZIONE: {e}")
debug_image(r"C:\Users\Nicola Valle\Desktop\Yes\jesus_cross.png")