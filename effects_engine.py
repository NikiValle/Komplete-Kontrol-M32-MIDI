import random, requests, time, colorsys, math
import config

def hsv_to_bgr(h, s, v):
    """ Conversione sicura HSV -> BGR per Razer """
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    # Razer vuole Interi BGR: (B*255 << 16) | (G*255 << 8) | (R*255)
    return (int(b * 255) << 16) | (int(g * 255) << 8) | int(r * 255)

def send_to_chroma(grid):
    if not config.razer_uri: 
        return
    try:
        # Usa l'URI aggiornato dal config
        requests.put(f"{config.razer_uri}/keyboard", json={"effect": "CHROMA_CUSTOM", "param": grid}, timeout=0.1)
    except:
        pass

def starlight_vibrant_effect():
    rows, cols = 6, 22
    grid = [[0] * cols for _ in range(rows)]
    # La densità dipende dal volume globale in config
    vol = getattr(config, 'current_volume_level', 50)
    num_stars = int((vol / 100) * 20) + 2
    
    for _ in range(num_stars):
        r, c = random.randint(0, 5), random.randint(0, 21)
        grid[r][c] = hsv_to_bgr(random.random(), 1.0, 1.0)
    send_to_chroma(grid)

def rainbow_wave_effect():
    rows, cols = 6, 22
    grid = [[0] * cols for _ in range(rows)]
    t = time.time() * 0.6
    
    for c in range(cols):
        hue = (t + c / cols) % 1.0
        color = hsv_to_bgr(hue, 1.0, 1.0)
        for r in range(rows):
            grid[r][c] = color
    send_to_chroma(grid)

prev_heights = [0] * 22

def visualizer_effect():
    global prev_heights
    rows, cols = 6, 22
    grid = [[0] * cols for _ in range(rows)]
    vol = getattr(config, 'current_volume_level', 50)
    
    target_h = int((vol / 100) * rows)
    
    for c in range(cols):
        # Smoothing: l'altezza attuale insegue quella target ma non cala bruscamente
        h = max(0, min(rows, target_h + random.randint(-1, 1)))
        
        # Effetto "caduta lenta"
        if h < prev_heights[c]:
            h = prev_heights[c] - 1
        prev_heights[c] = h

        for r in range(rows):
            if r >= (rows - h):
                # Colore arcobaleno basato sulla colonna + tempo
                hue = (time.time() * 0.1 + c / cols) % 1.0
                grid[r][c] = hsv_to_bgr(hue, 1.0, 1.0)
    
    send_to_chroma(grid)

def animation_loop():
    print("🚀 Chroma Animation Loop Avviato...")
    while True:
        try:
            eid = getattr(config, 'current_effect_id', 0)
            
            if eid == 0: # OFF
                send_to_chroma([[0]*22 for _ in range(6)])
                time.sleep(0.5)
            elif eid == 1: # STARLIGHT
                starlight_vibrant_effect()
                time.sleep(0.08)
            elif eid == 2: # VISUALIZER
                visualizer_effect()
                time.sleep(0.06)
            elif eid == 3: # RAINBOW
                rainbow_wave_effect()
                time.sleep(0.04)
            else:
                time.sleep(0.5)
        except Exception as e:
            print(f"❌ Errore critico animazione: {e}")
            time.sleep(1)