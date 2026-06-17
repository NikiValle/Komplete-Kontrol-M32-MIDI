# NeuroSync v2.0.0 🧠🎹
**Advanced Windows & Razer Integration via Komplete Kontrol M32**

NeuroSync è un framework di automazione avanzata che trasforma la tastiera MIDI Native Instruments M32 in una postazione di comando totale per Windows 11. Grazie all'integrazione con Razer Chroma e privilegi di amministrazione, permette il controllo granulare di processi, estetica del sistema e monitoraggio hardware.

## 🚀 Novità della Versione 2.0.0
Rispetto alla versione precedente, sono state introdotte funzionalità critiche di gestione sistema e integrazione kernel:

### 🛡️ Core & System Management (New)
- **Admin Auto-Elevation**: Il sistema rileva la mancanza di privilegi e si auto-rilancia come Amministratore per interagire con i driver di sistema.
- **Task Scheduler Integration**: Funzione `restart_keyboard_process` riscritta per usare `schtasks /run /tn "M32Admin"`, garantendo riavvii senza interruzioni UAC.
- **Nuclear App Killer**: Nuova logica `kill_all_apps` e `super_toggle` (PowerShell forzato) per terminare processi protetti da Anti-Cheat (es. Zenless Zone Zero).
- **Robust Logging**: Sistema di logging migliorato con buffer in tempo reale per il debug dei crash silenziosi.

### 📊 System Monitoring & OSD (New)
- **Hardware Telemetry**: Integrazione di `psutil` e `GPUtil` per monitorare in tempo reale Carico CPU, RAM e Temperature/Carico GPU direttamente sul display OSD.
- **Visual Feedback**: Visualizzazione di immagini a tutto schermo tramite form trasparenti PowerShell per segnalare azioni critiche (es. Nuclear Kill).

### 🎨 Visual & Aesthetics (Enhanced)
- **Glass Engine Pro**: Controllo avanzato di `dwmapi.dll` per applicare effetti Mica, Acrylic e Tabbed sulle finestre attive, con gestione dinamica dell'Alpha channel (0-255).
- **Chroma FX Engine**: Espansione del selettore effetti a 16 modalità dinamiche (Binary Rain, Aurora, Plasma, Matrix, ecc.).
- **Dynamic Ripples**: Listener di tastiera che genera effetti di luce reattivi (Ripples) sui dispositivi Razer alla pressione dei tasti fisici.

### 🎵 Workflow & Apps (New)
- **Steam & Mod Management**: Funzioni per il lancio di profili `r2modman` e scansione dei manifest di Steam per il controllo dei mod-manager.
- **Multi-Account Browser Control**: Apertura e chiusura mirata di finestre Chrome/Opera per profili Gmail multipli.
- **Audio Precision**: Sistema di controllo volume per singole app (Discord, Music, Game) con filtri anti-oscillazione per i knob MIDI.

---

## 🛠️ Requisiti Tecnici
- **Hardware**: Native Instruments Komplete Kontrol M32, Dispositivi Razer Chroma.
- **OS**: Windows 11 (consigliato per gli effetti Glass/Mica).
- **Setup Obbligatorio**: Creare una Task nell'Utilità di Pianificazione chiamata `M32Admin` con privilegi massimi.

## 🎹 Mappatura Knob & Note (Update)
| Input | Funzione |
| :--- | :--- |
| **Knob 1** | Volume Master (Precision Mapping) |
| **Knob 15** | Selettore 16 Modalità Razer Chroma |
| **Knob 18** | Glass Engine (Mica/Acrylic/Tabbed + Alpha) |
| **Note 68-70** | Gestione Profili Gmail (Work/Personal/Social) |
| **Note 71** | **NUCLEAR KILL** (Chiude tutto il sistema) |
| **Note 72** | Status Check (Volume & SDK Razer) |

---
*Developed by Valle - Neural MIDI Workflow*
