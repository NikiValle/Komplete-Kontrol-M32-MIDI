import tkinter as tk
import time
import config

class OSD:
    def __init__(self):
        self.master = tk.Tk()
        self.master.withdraw() # Nasconde la finestra root per evitare la presenza nella Taskbar
        self.root = tk.Toplevel(self.master) # L'OSD diventa una Toplevel del master nascosto
        self.root.overrideredirect(True)
        self.root.attributes("-toolwindow", True) # Rimuove ulteriormente l'icona dalla Taskbar
        self.root.attributes("-topmost", True)
        self.root.withdraw() # Inizia nascosto per evitare flickering
        self.root.configure(bg=config.OSD_ACCENT)
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.frame = tk.Frame(self.root, bg=config.OSD_BG, padx=25, pady=20)
        self.frame.pack(expand=True, fill="both", padx=2, pady=2)
        
        # Label Controllo (KNOB/BUTTON)
        self.lbl_ctrl = tk.Label(self.frame, text="", font=("Segoe UI", 10, "bold"), fg="#888", bg=config.OSD_BG)
        self.lbl_ctrl.pack(anchor="w")
        
        # Label Funzione (MICA/CHROMA)
        self.lbl_func = tk.Label(self.frame, text="", font=("Segoe UI", 18, "bold"), fg=config.OSD_ACCENT, bg=config.OSD_BG)
        self.lbl_func.pack(anchor="w")
        
        # Label Valore (DETTAGLI)
        self.lbl_val = tk.Label(self.frame, text="", font=("Consolas", 11), fg="#EEE", bg=config.OSD_BG, justify="left")
        self.lbl_val.pack(anchor="w", pady=(10, 0))
        
        self.hide_job, self.is_legend_open = None, False
        print(f"DEBUG: [{time.strftime('%H:%M:%S')}] Root Tkinter inizializzato (Hidden)")

    # Aggiunto 'duration' con valore di default a 3000ms
    def update(self, ctrl, func, val="", duration=3000):
        if self.is_legend_open: return
        self.root.after(0, lambda: self._process_update(ctrl, func, val, duration))

    def _process_update(self, ctrl, func, val, duration):
        if self.hide_job: 
            self.root.after_cancel(self.hide_job)
        
        self.lbl_ctrl.config(text=ctrl.upper())
        self.lbl_func.config(text=func.upper())
        self.lbl_val.config(text=val)
        
        # Forza il calcolo delle dimensioni (importante per il primo avvio)
        self.root.update()
        
        try:
            width, height = 400, 180
            # winfo_screenwidth a volte mente, usiamo winfo_vrootwidth
            sw = self.root.winfo_screenwidth() or 1920
            x = int(sw - width - 50)
            y = 50
            self.root.geometry(f"{width}x{height}+{x}+{y}")
        except:
            self.root.geometry("400x180+1450+50")

        # Rende visibile e porta in primo piano "sopra tutto"
        self.root.attributes("-alpha", 0.98)
        self.root.attributes("-topmost", True)
        self.root.deiconify()
        self.root.lift()
        
        # FIX: Porta la finestra in foreground su Windows (senza questo, Windows la lascia in background)
        hwnd = self.root.winfo_id()
        try:
            # Rendi la finestra Always on Top SENZA rubare il focus (NOACTIVATE)
            import win32gui, win32con
            win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, x, y, width, height, 
                                 win32con.SWP_NOACTIVATE | win32con.SWP_SHOWWINDOW)
        except Exception as e:
            print(f"⚠️ Errore SetForegroundWindow: {e}")
        
        print(f"DEBUG: [{time.strftime('%H:%M:%S')}] OSD Visualizzato -> {ctrl}:{func} ({width}x{height} at {x},{y})")
        
        self.hide_job = self.root.after(duration, self._hide)

    def _hide(self): 
        self.root.withdraw() # Nasconde completamente invece di renderlo solo trasparente
        print(f"DEBUG: [{time.strftime('%H:%M:%S')}] OSD Nascosto (withdraw)")
        self.hide_job = None
    
    def on_closing(self):
        self.root.destroy()
        self.master.destroy()