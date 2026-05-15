import tkinter as tk
from winsdk.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as SessionManager
import asyncio

class ModernOSD:
    def __init__(self):
        self.root = tk.Tk()
        self.root.withdraw() # Nascondi finestra principale
        
        # 1. Overlay FISSO (Razer Status) - Angolo Alto DX
        self.fixed = tk.Toplevel(self.root)
        self.fixed.geometry("250x100+1650+50") # Regola in base alla tua risoluzione
        self.setup_window(self.fixed)
        self.razer_label = tk.Label(self.fixed, text="RAZER: ACTIVE\nProfile: DEFAULT", 
                                    fg="#00FF90", bg="#111111", font=("Segoe UI", 10, "bold"))
        self.razer_label.pack(expand=True, fill="both")

        # 2. Overlay DINAMICO (Volume/System) - Centro Basso
        self.popup = tk.Toplevel(self.root)
        self.popup.geometry("400x80+760+800")
        self.setup_window(self.popup)
        self.popup.attributes("-alpha", 0.0) # Parte invisibile
        self.pop_label = tk.Label(self.popup, text="", fg="white", bg="#222222", font=("Segoe UI", 14))
        self.pop_label.pack(expand=True, fill="both")

    def setup_window(self, win):
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.config(bg="#111111")

    def show_popup(self, title, value):
        self.pop_label.config(text=f"{title}\n{value}")
        self.fade_in(self.popup)
        # Chiudi dopo 2 secondi
        if hasattr(self, 'after_id'): self.root.after_cancel(self.after_id)
        self.after_id = self.root.after(2000, lambda: self.fade_out(self.popup))

    def fade_in(self, win, alpha=0.0):
        if alpha < 0.9:
            alpha += 0.1
            win.attributes("-alpha", alpha)
            self.root.after(20, lambda: self.fade_in(win, alpha))

    def fade_out(self, win, alpha=0.9):
        if alpha > 0.0:
            alpha -= 0.1
            win.attributes("-alpha", alpha)
            self.root.after(20, lambda: self.fade_out(win, alpha))

# Funzione asincrona per YouTube Music (Windows Media Session)
async def get_yt_music_info():
    manager = await SessionManager.request_async()
    session = manager.get_current_session()
    if session:
        info = await session.try_get_media_properties_async()
        return f"🎵 {info.title} - {info.artist}"
    return "YouTube Music: Inattivo"