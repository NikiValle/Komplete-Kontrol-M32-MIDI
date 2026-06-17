import sys
import random
import ctypes
from PyQt6.QtWidgets import QApplication, QWidget, QLabel, QHBoxLayout, QVBoxLayout, QFrame

# --- DPI AWARENESS PER PYQT6 ---
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except:
    ctypes.windll.user32.SetProcessDPIAware()

from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QFont, QLinearGradient, QColor, QPalette, QBrush
import pygetwindow as gw

class VisualizerBar(QFrame):
    """Singola barra dell'equalizzatore animata"""
    def __init__(self, color):
        super().__init__()
        self.setFixedWidth(4)
        self.setStyleSheet(f"background-color: {color}; border-radius: 2px;")
        self.setFixedHeight(10)
        
    def animate(self):
        target = random.randint(10, 40)
        self.anim = QPropertyAnimation(self, b"minimumHeight")
        self.anim.setDuration(300)
        self.anim.setStartValue(self.height())
        self.anim.setEndValue(target)
        self.anim.setEasingCurve(QEasingCurve.Type.InOutSine)
        self.anim.start()

class ModernOSD(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # --- STILE E LAYOUT ---
        self.main_layout = QVBoxLayout()
        self.container = QFrame()
        # Gradiente Rosso YouTube
        self.container.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #ff0000, stop:1 #8b0000);
                border: 2px solid rgba(255, 255, 255, 40);
                border-radius: 20px;
            }
        """)
        
        self.inner_layout = QHBoxLayout(self.container)
        
        # Icona e Testo
        self.label = QLabel("In attesa di YouTube Music...")
        self.label.setFont(QFont("Segoe UI Variable", 16, QFont.Weight.Bold))
        self.label.setStyleSheet("color: white; background: transparent; padding: 5px;")
        
        # Barre Equalizzatore (Bass, Mid, High simulati)
        self.bars_layout = QHBoxLayout()
        self.bars = [VisualizerBar("#ffffff") for _ in range(8)]
        for bar in self.bars: self.bars_layout.addWidget(bar)
        
        self.inner_layout.addLayout(self.bars_layout)
        self.inner_layout.addWidget(self.label)
        
        self.main_layout.addWidget(self.container)
        self.setLayout(self.main_layout)
        
        self.move(30, 30)
        self.resize(500, 100) # Più grande

        # Timer
        self.check_timer = QTimer()
        self.check_timer.timeout.connect(self.update_logic)
        self.check_timer.start(800)
        
        self.anim_timer = QTimer()
        self.anim_timer.timeout.connect(self.animate_bars)
        self.anim_timer.start(150)

        self.hide_counter = 0 # Per evitare che scompaia subito

    def animate_bars(self):
        if not self.isHidden():
            for bar in self.bars: bar.animate()

    def update_logic(self):
        windows = [w for w in gw.getAllTitles() if "YouTube Music" in w]
        
        playing = False
        if windows:
            title = windows[0]
            if " - " in title or "•" in title:
                clean_title = title.replace(" - YouTube Music", "")
                self.label.setText(clean_title)
                playing = True
        
        if playing:
            self.hide_counter = 0 # Reset counter
            self.show()
        else:
            self.hide_counter += 1
            if self.hide_counter > 3: # Aspetta ~2.5 secondi prima di sparire
                self.hide()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    osd = ModernOSD()
    sys.exit(app.exec())