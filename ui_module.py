import tkinter as tk
import config

class OSD:
    def __init__(self):
        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True, "-alpha", 0.0)
        
        # Geometria e stile
        self.root.geometry(config.OSD_GEOMETRY)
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
        
        self.root.attributes("-alpha", 0.95)
        
        # Usa la durata passata come argomento
        self.hide_job = self.root.after(duration, self._hide)

    def _hide(self): 
        self.root.attributes("-alpha", 0.0)
        self.hide_job = None
    
    def on_closing(self):
        self.root.destroy()