import random, requests, time, colorsys, math
import config

matrix_heads = [-random.randint(0, 10) for _ in range(22)]
matrix_speeds = [random.uniform(0.1, 0.5) for _ in range(22)]
neural_nodes = [{"r": random.randint(0, 5), "c": random.randint(0, 21), "t": 0} for _ in range(5)]
volcanic_heatmap = [[0.0 for _ in range(22)] for _ in range(6)]
void_rings = []

def hsv_to_bgr(h, s, v):
    """ Conversione sicura HSV -> BGR per Razer """
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    # Razer vuole Interi BGR: (B*255 << 16) | (G*255 << 8) | (R*255)
    return (int(b * 255) << 16) | (int(g * 255) << 8) | int(r * 255)

def send_to_chroma(kb_grid, mouse_grid=None, mouse_static_color=None):
    if not config.razer_uri: return
    try:
        # Invia alla Tastiera
        requests.put(f"{config.razer_uri}/keyboard", json={"effect": "CHROMA_CUSTOM", "param": kb_grid}, timeout=0.1)
        
        # Invia al Mouse
        if mouse_grid:
            requests.put(f"{config.razer_uri}/mouse", json={"effect": "CHROMA_CUSTOM", "param": mouse_grid}, timeout=0.1)
        elif mouse_static_color is not None:
            # Se non vogliamo mappare ogni LED del mouse, usiamo un colore statico sincronizzato
            requests.put(f"{config.razer_uri}/mouse", json={"effect": "CHROMA_STATIC", "param": {"color": mouse_static_color}}, timeout=0.1)
    except:
        pass

def rainbow_wave_effect():
    rows, cols = 6, 22
    grid = [[0] * cols for _ in range(rows)]
    t = time.time() * 0.6
    
    # 1. Calcolo dell'onda per la Tastiera
    for c in range(cols):
        hue = (t + c / cols) % 1.0
        color = hsv_to_bgr(hue, 1.0, 1.0)
        for r in range(rows):
            grid[r][c] = color

    # 2. Calcolo del colore per il Mouse
    # Usiamo 'cols + 2' per simulare che il mouse si trovi fisicamente dopo la tastiera
    mouse_hue = (t + (cols + 2) / cols) % 1.0
    mouse_color = hsv_to_bgr(mouse_hue, 1.0, 1.0)

    # 3. Invio combinato (usando la funzione send_to_chroma aggiornata)
    send_to_chroma(grid, mouse_static_color=mouse_color)

# Rimane invariato per il visualizer
prev_heights = [0] * 22
if 'starlight_burst_time' not in globals():
    starlight_burst_time = 0
    starlight_burst_pos = (3, 11)
def starlight_reactive_effect():
    rows, cols = 6, 22
    grid = [[0] * cols for _ in range(rows)]
    t = time.time()

    # 1. Stelle di sfondo (Sempre presenti)
    for _ in range(4):
        grid[random.randint(0,5)][random.randint(0,21)] = hsv_to_bgr(random.random(), 0.7, 0.2)

    # 2. Gestione Ripple attivi
    remaining = []
    for ripple in config.active_ripples:
        dt = t - ripple["start_t"]
        if dt < 1.0:
            pr, pc = ripple["pos"]
            # Genera 5 stelle intorno al punto di pressione per ogni ripple
            for _ in range(5):
                r = max(0, min(5, pr + random.randint(-1, 1)))
                c = max(0, min(21, pc + random.randint(-2, 2)))
                grid[r][c] |= hsv_to_bgr(ripple["hue"], 0.4, 1.0 - dt)
            remaining.append(ripple)
    
    config.active_ripples = remaining
    send_to_chroma(grid, mouse_static_color=hsv_to_bgr(0.1, 0.8, 0.3))
def plasma_vortex_effect():
    rows, cols = 6, 22
    grid = [[0] * cols for _ in range(rows)]
    t = time.time() * 2.0
    
    # Centro della tastiera
    cx, cy = 11, 3 
    
    for r in range(rows):
        for c in range(cols):
            # Calcolo distanza dal centro per creare un vortice
            dx, dy = c - cx, r - cy
            dist = math.sqrt(dx*dx + dy*dy)
            angle = math.atan2(dy, dx)
            
            hue = (math.sin(dist * 0.5 - t) + math.cos(angle + t)) / 2.0
            grid[r][c] = hsv_to_bgr(hue % 1.0, 1.0, 1.0)
            
    # Il mouse segue il colore del "cuore" del vortice
    mouse_hue = (math.sin(-t)) / 2.0
    send_to_chroma(grid, mouse_static_color=hsv_to_bgr(mouse_hue % 1.0, 1.0, 1.0))
def electric_reactive_effect():
    rows, cols = 6, 22
    grid = [[0] * cols for _ in range(rows)]
    t = time.time()

    # --- 1. SFONDO DINAMICO (Blu Notte Pulsante) ---
    # Invece di un blu statico, creiamo un'onda lentissima che simula l'oscurità
    for r in range(rows):
        for c in range(cols):
            # Pulsazione lenta del blu (0.05 a 0.15 di luminosità)
            bg_pulse = 0.1 + (math.sin(t * 0.5 + c * 0.1) * 0.05)
            grid[r][c] = hsv_to_bgr(0.65, 1.0, bg_pulse)

    # --- 2. GESTIONE SCARICHE (Ripples) ---
    # Aggiungiamo fulmini passivi se la tempesta è troppo calma
    if len(config.active_ripples) < 2 and random.random() > 0.94:
        config.active_ripples.append({
            "pos": (random.randint(0, 5), random.randint(0, 21)),
            "start_t": t,
            "hue": 0.55, # Ciano elettrico
            "type": "bolt"
        })

    remaining = []
    for bolt in config.active_ripples:
        dt = t - bolt["start_t"]
        
        # Vita del fulmine: 0.4s (molto nervoso)
        if dt < 0.4:
            pr, pc = bolt["pos"]
            # Il Flicker rende il flash "instabile"
            flicker = random.uniform(0.6, 1.0) if random.random() > 0.15 else 0.1
            
            # Generiamo 4 o 5 direzioni per la scarica
            for i in range(5):
                angle = (math.pi * 2 / 5) * i + (math.sin(dt * 30) * 0.4)
                length = dt * 55.0 # Velocità della scarica
                
                for step in range(int(length)):
                    r = int(pr + math.sin(angle) * step)
                    c = int(pc + math.cos(angle) * step)
                    
                    if 0 <= r < rows and 0 <= c < cols:
                        # Dissolvenza basata sulla distanza dal centro e dal tempo
                        alpha = max(0, (1.0 - (step / length)) * (1.0 - dt/0.4))
                        
                        # Il fulmine è quasi bianco (sat 0.2)
                        bolt_color = hsv_to_bgr(bolt["hue"], 0.2, alpha * flicker)
                        
                        # Sovrapposizione "Luminosa" (Somma i canali)
                        grid[r][c] |= bolt_color 
            remaining.append(bolt)
    config.active_ripples = remaining
    m_flicker = random.uniform(0.4, 1.0) if config.is_pressing else 0.15
    send_to_chroma(grid, mouse_static_color=hsv_to_bgr(0.6, 0.9, m_flicker))
def visualizer_fire_ice_effect():
    global prev_heights
    rows, cols = 6, 22
    grid = [[0] * cols for _ in range(rows)]
    vol = getattr(config, 'current_volume_level', 50)
    target_h = int((vol / 100) * rows)
    
    avg_h = 0
    for c in range(cols):
        h = max(0, min(rows, target_h + random.randint(-1, 1)))
        if h < prev_heights[c]: h = prev_heights[c] - 1
        prev_heights[c] = h
        avg_h += h

        for r in range(rows):
            if r >= (rows - h):
                # r=5 (base) -> Blu | r=0 (top) -> Rosso
                hue = 0.66 - (0.66 * ( (rows-r) / rows))
                grid[r][c] = hsv_to_bgr(hue, 1.0, 1.0)
    
    # Il mouse diventa rosso se il volume è alto, blu se è basso
    mouse_hue = 0.66 - (0.66 * ((avg_h/cols) / rows))
    send_to_chroma(grid, mouse_static_color=hsv_to_bgr(mouse_hue, 1.0, 1.0))
def razer_dna_helix_effect():
    rows, cols = 6, 22
    grid = [[0] * cols for _ in range(rows)]
    t = time.time() * 3.0 # Velocità dell'animazione
    
    # Parametri dell'elica
    amplitude = 2.5 # Altezza dell'onda
    frequency = 0.4 # Frequenza dell'onda
    center_y = 2.5 # Centro verticale

    for c in range(cols):
        # Calcolo posizione verticale per la prima elica (Ciano)
        y1 = int(center_y + amplitude * math.sin(t + c * frequency))
        # Calcolo posizione verticale per la seconda elica (Viola)
        y2 = int(center_y + amplitude * math.sin(t + c * frequency + math.pi)) # Sfalsata di 180 gradi
        
        if 0 <= y1 < rows:
            grid[y1][c] = 0xFFFF00 # Ciano BGR
        if 0 <= y2 < rows:
            grid[y2][c] = 0xFF00FF # Viola BGR
            
    # Il mouse segue il colore dell'elica più vicina al centro orizzontale
    incrocio = center_y + amplitude * math.sin(t + 11 * frequency)
    mouse_color = 0xFFFF00 if incrocio > center_y else 0xFF00FF
    send_to_chroma(grid, mouse_static_color=mouse_color)

def razer_supernova_burst_effect():
    rows, cols = 6, 22
    grid = [[0] * cols for _ in range(rows)]
    
    # Il volume influenza la frequenza delle esplosioni
    vol = getattr(config, 'current_volume_level', 50)
    burst_speed = 1.0 + (vol / 50.0) # Più veloce con più volume
    
    t = (time.time() * burst_speed) % 2.0 # Ciclo di 2 secondi
    cx, cy = 10.5, 2.5 # Centro esatto della tastiera
    
    # Fase di espansione
    if t < 1.0:
        radius = t * 15 # Espansione del raggio
        brightness = 1.0 - t # Dissolvenza luminosa
        for r in range(rows):
            for c in range(cols):
                dist = math.sqrt((c - cx)**2 + (r - cy)**2)
                if abs(dist - radius) < 1.0:
                    # Giallo -> Bianco -> Rosso sfumato
                    hue = 0.1 - (dist / 20.0)
                    grid[r][c] = hsv_to_bgr(hue % 1.0, 1.0 -brightness, brightness)
        # Il mouse brilla in sincrono
        mouse_color = hsv_to_bgr(0.1, 0.5, brightness)
    else:
        # Fase di raffreddamento (quasi spento)
        mouse_color = 0
        
    send_to_chroma(grid, mouse_static_color=mouse_color)
def razer_matrix_rain_effect():
    global matrix_heads, matrix_speeds
    rows, cols = 6, 22
    grid = [[0] * cols for _ in range(rows)]
    
    for c in range(cols):
        # Aggiorna posizione della testa
        matrix_heads[c] += matrix_speeds[c]
        head_pos = int(matrix_heads[c])
        
        # Resetta se la goccia è caduta oltre il bordo
        if head_pos > rows + 5:
            matrix_heads[c] = -random.randint(0, 10)
            matrix_speeds[c] = random.uniform(0.1, 0.5)
            
        # Disegna la coda della goccia
        for r in range(rows):
            if r == head_pos:
                grid[r][c] = 0xFFFFFF # Testa bianca
            elif head_pos - 4 < r < head_pos:
                # Coda verde sfumata
                fade = (head_pos - r) / 4
                grid[r][c] = hsv_to_bgr(0.33, 1.0, 1.0 - fade)
                
    # Mouse: Verde Matrix statico
    send_to_chroma(grid, mouse_static_color=0x004400)
def razer_neural_network_effect():
    rows, cols = 6, 22
    grid = [[0] * cols for _ in range(rows)]
    t = time.time()
    
    # --- 1. GENERAZIONE PASSIVA CONTINUA ---
    # Se ci sono meno di 3 impulsi, ne aggiungiamo uno a prescindere
    if len(config.active_ripples) < 3:
        config.active_ripples.append({
            "pos": (random.randint(0, 5), random.randint(0, 21)),
            "start_t": t - 0.2, # Lo facciamo partire già un po' avviato
            "hue": random.uniform(0.5, 0.6) # Toni freddi costanti
        })

    remaining_ripples = []
    
    # --- 2. ELABORAZIONE IMPULSI (REATTIVI + PASSIVI) ---
    for ripple in config.active_ripples:
        dt = t - ripple["start_t"]
        
        # Ridotto a 0.8s per eliminare il senso di "trascinamento"
        if dt < 0.8:
            pr, pc = ripple["pos"]
            # Velocità dell'impulso aumentata
            wave_r = dt * 18.0 
            
            for r in range(rows):
                for c in range(cols):
                    dist = math.sqrt((r - pr)**2 + (c - pc)**2)
                    
                    # Spessore dell'impulso più sottile per essere più "elettrico"
                    if abs(dist - wave_r) < 1.2:
                        # Dissolvenza più rapida: (1.0 - dt/0.8)
                        bright = max(0, 1.0 - (dt / 0.8))
                        
                        # Usiamo l'operatore OR per miscelare i colori senza scatti
                        current_color = hsv_to_bgr(ripple["hue"], 0.8, bright)
                        grid[r][c] |= current_color
            
            remaining_ripples.append(ripple)
            
    config.active_ripples = remaining_ripples
    
    # Mouse: Luce soffusa costante + flash al tocco
    m_val = 0.6 if config.is_pressing else 0.2
    send_to_chroma(grid, mouse_static_color=hsv_to_bgr(0.6, 1.0, m_val))
def glacial_reactive_effect():
    rows, cols = 6, 22
    grid = [[0] * cols for _ in range(rows)]
    t = time.time()
    
    # Sfondo ghiaccio base
    for r in range(rows):
        for c in range(cols):
            grid[r][c] = hsv_to_bgr(0.6, 0.8, 0.15)

    remaining = []
    for ripple in config.active_ripples:
        dt = t - ripple["start_t"]
        if dt < 0.8:
            pr, pc = ripple["pos"]
            wave_r = dt * 20.0
            for r in range(rows):
                for c in range(cols):
                    dist = math.sqrt((r-pr)**2 + (c-pc)**2)
                    if abs(dist - wave_r) < 1.8:
                        # Colore bianco ghiaccio che si somma allo sfondo
                        grid[r][c] |= hsv_to_bgr(0.5, 0.2, 0.8 - dt)
            remaining.append(ripple)
            
    config.active_ripples = remaining
    send_to_chroma(grid, mouse_static_color=hsv_to_bgr(0.6, 1.0, 0.3))
def binary_rain_dynamic():
    global matrix_heads, matrix_speeds
    rows, cols = 6, 22
    grid = [[0] * cols for _ in range(rows)]
    
    # Velocity media per influenzare l'intero sistema
    vel = getattr(config, 'last_midi_velocity', 64)
    intensity = vel / 127.0

    for c in range(cols):
        # La velocità fluttua leggermente (jitter)
        jitter = random.uniform(-0.1, 0.1) if intensity > 0.7 else 0
        matrix_heads[c] += matrix_speeds[c] + (intensity * 0.5) + jitter
        
        head_pos = int(matrix_heads[c])
        if head_pos > rows + 5:
            matrix_heads[c] = -random.randint(0, 5)
            # Se l'intensità è alta, le gocce cambiano velocità casualmente al reset
            matrix_speeds[c] = random.uniform(0.2, 0.6) * (1 + intensity)

        for r in range(rows):
            if r == head_pos:
                # Se premi forte, la testa diventa Ciano invece di Bianca
                grid[r][c] = hsv_to_bgr(0.5, intensity, 1.0) 
            elif head_pos - 4 < r < head_pos:
                fade = (head_pos - r) / 4
                # Coda con "glitch" (cambio colore casuale se intensity è alta)
                h = 0.33 if random.random() > (intensity * 0.2) else 0.5
                grid[r][c] = hsv_to_bgr(h, 1.0, 0.7 - fade)
                
    send_to_chroma(grid, mouse_static_color=hsv_to_bgr(0.33, 1.0, intensity))
def aurora_borealis_effect():
    rows, cols = 6, 22
    grid = [[0] * cols for _ in range(rows)]
    t = time.time()
    
    # Intensità basata su quanto velocemente stai suonando (frequenza note)
    activity = min(1.0, len(config.active_ripples) * 0.2)

    for r in range(rows):
        for c in range(cols):
            # Interferenza di due onde
            noise = math.sin(c * 0.2 + t * 1.5) + math.cos(r * 0.5 + t * 2.0)
            hue = (0.5 + noise * 0.15 + activity * 0.2) % 1.0
            
            # La luminosità "pulsa" con l'attività MIDI
            bright = 0.3 + (noise + 1) * 0.2 + (activity * 0.3)
            grid[r][c] = hsv_to_bgr(hue, 0.8, bright)
            
    send_to_chroma(grid, mouse_static_color=hsv_to_bgr(0.6, 0.8, 0.2 + activity))
def volcanic_rift_effect():
    global volcanic_heatmap
    rows, cols = 6, 22
    grid = [[0] * cols for _ in range(rows)]
    
    # 1. Diffusione del calore (propaga il calore lateralmente)
    for _ in range(2): # Due passaggi di diffusione per fluidità
        r_idx = random.randint(0, 5)
        c_idx = random.randint(1, 20)
        volcanic_heatmap[r_idx][c_idx] = (volcanic_heatmap[r_idx][c_idx-1] + volcanic_heatmap[r_idx][c_idx+1]) / 2.1

    # 2. Input MIDI
    for rip in config.active_ripples:
        r, c = rip["pos"]
        # Più colpisci forte, più l'esplosione è "profonda" (raggio 2)
        volcanic_heatmap[r][c] = 2.5
        if c > 0: volcanic_heatmap[r][c-1] += 0.5
        if c < 21: volcanic_heatmap[r][c+1] += 0.5

    # 3. Rendering con Flickering (Effetto Fuoco)
    for r in range(rows):
        for c in range(cols):
            volcanic_heatmap[r][c] *= 0.94 # Decadimento
            v = volcanic_heatmap[r][c]
            flicker = random.uniform(0.8, 1.0)
            
            if v > 0.1:
                # Transizione colore dinamica
                h = max(0, 0.15 - (v * 0.05))
                s = 1.0 if v < 1.5 else (2.0 - v) # Diventa bianco al centro se caldissimo
                grid[r][c] = hsv_to_bgr(h, max(0, s), min(1.0, v * flicker))
            else:
                grid[r][c] = 0x050000 # Rosso scurissimo di base

    send_to_chroma(grid, mouse_static_color=0x0000AA)
def quantum_entanglement_effect():
    rows, cols = 6, 22
    grid = [[0] * cols for _ in range(rows)]
    t = time.time()

    remaining = []
    for rip in config.active_ripples:
        dt = t - rip["start_t"]
        if dt < 0.5:
            r, c = rip["pos"]
            tr, tc = (5 - r), (21 - c) # Target
            
            bright = math.pow(1.0 - (dt / 0.5), 2) # Decadimento esponenziale
            
            # Disegna una linea di particelle tra i due punti
            step = dt * 2 # La linea si completa in 0.5s
            curr_c = int(c + (tc - c) * step)
            curr_r = int(r + (tr - r) * step)
            
            if 0 <= curr_r < 6 and 0 <= curr_c < 22:
                grid[curr_r][curr_c] = hsv_to_bgr(0.5, 0.5, bright)
            
            # Punti principali stroboscopici
            strobe = 1.0 if random.random() > 0.2 else 0.2
            grid[r][c] = hsv_to_bgr(0.6, 1.0, bright * strobe)
            grid[tr][tc] = hsv_to_bgr(0.1, 1.0, bright * strobe)
            remaining.append(rip)
            
    config.active_ripples = remaining
    send_to_chroma(grid, mouse_static_color=0xFFFFFF if config.is_pressing else 0)
def void_echo_effect():
    rows, cols = 6, 22
    grid = [[0] * cols for _ in range(rows)]
    t = time.time()
    
    # Sfondo ciano/bianco con leggero rumore
    for r in range(rows):
        for c in range(cols):
            bg = 0.8 + (math.sin(t*3 + c*0.5)*0.2)
            grid[r][c] = hsv_to_bgr(0.55, 0.2, bg)

    remaining = []
    for rip in config.active_ripples:
        dt = t - rip["start_t"]
        if dt < 1.2:
            pr, pc = rip["pos"]
            # L'onda non è costante ma accelera
            radius = math.pow(dt * 5, 2) 
            
            for r in range(rows):
                for c in range(cols):
                    dist = math.sqrt((r-pr)**2 + (c-pc)**2)
                    # Effetto "Orizzonte degli eventi": distorsione colore vicino al bordo
                    if abs(dist - radius) < 2.0:
                        grid[r][c] = hsv_to_bgr(0.55, 1.0, 0.1) # Bordo scuro saturato
                    elif dist < radius:
                        grid[r][c] = 0 # Centro nero assoluto
            remaining.append(rip)
            
    config.active_ripples = remaining
    send_to_chroma(grid, mouse_static_color=0x444444)
def animation_loop():
    print("🚀 Chroma Animation Loop Avviato (Keyboard + Mouse)...")
    
    # Inizializziamo le altezze per il visualizer se non esistono
    global prev_heights
    prev_heights = [0] * 22

    while True:
        try:
            # Recuperiamo l'ID dell'effetto dal file di configurazione
            eid = getattr(config, 'current_effect_id', 0)
            
            if eid == 0: # --- OFF ---
                # Spegne tutto: tastiera e mouse
                send_to_chroma([[0]*22 for _ in range(6)], mouse_static_color=0)
                time.sleep(0.5)

            elif eid == 1: # --- STARLIGHT ---
                starlight_reactive_effect()
                time.sleep(0.08)

            elif eid == 2: # --- VISUALIZER (FIRE & ICE) ---
                visualizer_fire_ice_effect()
                time.sleep(0.05)

            elif eid == 3: # --- RAINBOW WAVE ---
                rainbow_wave_effect()
                time.sleep(0.04)

            elif eid == 4: # --- PLASMA VORTEX ---
                plasma_vortex_effect()
                time.sleep(0.03)

            elif eid == 5: # --- ELECTRIC PULSE ---
                electric_reactive_effect()
                time.sleep(0.02)

            elif eid == 6: # --- DNA HELIX ---
                razer_dna_helix_effect()
                time.sleep(0.04)

            elif eid == 7: # --- SUPERNOVA BURST ---
                razer_supernova_burst_effect()
                time.sleep(0.03)

            elif eid == 8: # --- MATRIX RAIN ---
                razer_matrix_rain_effect()
                time.sleep(0.05)

            elif eid == 9: # --- NEURAL NETWORK ---
                razer_neural_network_effect()
                time.sleep(0.02)
            elif eid == 10: # GLACIAL REATTIVO
                glacial_reactive_effect()
                time.sleep(0.03) # Leggermente più veloce per fluidità onda
            elif eid == 11: # --- BINARY RAIN ---
                binary_rain_effect()
                time.sleep(0.04)
            elif eid == 12: # --- AURORA BOREALIS ---
                aurora_borealis_effect()
                time.sleep(0.05)
            elif eid == 13: # --- VOLCANIC RIFT ---
                volcanic_rift_effect()
                time.sleep(0.03)
            elif eid == 14: # --- QUANTUM ENTANGLEMENT ---
                quantum_entanglement_effect()
                time.sleep(0.02)
            elif eid == 15: # --- VOID ECHO ---
                void_echo_effect()
                time.sleep(0.03)
            else:
                # Se l'ID non è riconosciuto, aspetta e resetta
                time.sleep(0.5)
        except Exception as e:
            # Log dell'errore senza bloccare il loop infinito
            print(f"❌ Errore nel loop animazione: {e}")
            time.sleep(1)