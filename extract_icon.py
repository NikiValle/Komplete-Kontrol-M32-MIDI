import icoextract
import os

# 1. Installa la libreria necessaria se non l'hai: pip install icoextract
# 2. Percorso dell'eseguibile NI
exe_path = r"C:\Program Files\Native Instruments\Native Access\Native Access.exe"
output_path = r"C:\Users\Nicola Valle\Desktop\Yes\ni_logo.png"

if os.path.exists(exe_path):
    from icoextract import IconExtractor
    extractor = IconExtractor(exe_path)
    extractor.export_icon(output_path)
    print(f"✅ Icona estratta con successo in: {output_path}")
else:
    print("❌ Non trovo Native Access. Controlla il percorso!")