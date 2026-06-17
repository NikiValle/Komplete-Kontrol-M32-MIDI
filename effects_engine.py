import random
import requests
import time
import colorsys
import math
import threading
from requests.adapters import HTTPAdapter
import config

ROWS = 6
COLS = 22
TARGET_FPS = 120
FRAME_TIME = 1.0 / TARGET_FPS
CHROMA_FPS = 120
CHROMA_FRAME_TIME = 1.0 / CHROMA_FPS

http_session = requests.Session()
adapter = HTTPAdapter(pool_connections=1, pool_maxsize=1, max_retries=0, pool_block=False)
http_session.mount("http://", adapter)
HEADERS = {"Connection": "keep-alive", "Content-Type": "application/json"}
HSV_CACHE = {}

def hsv_to_bgr(h, s, v):
    h = h % 1.0
    key = (round(h, 3), round(s, 3), round(v, 15))
    cached = HSV_CACHE.get(key)
    if cached is not None:
        return cached
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    color = ((int(b * 255) << 16) | (int(g * 255) << 8) | int(r * 255))
    HSV_CACHE[key] = color
    return color

matrix_heads = [-random.uniform(0, 10) for _ in range(COLS)]
matrix_speeds = [random.uniform(1.5, 5.0) for _ in range(COLS)]
prev_heights = [0.0] * COLS
last_keyboard_frame = None
last_mouse_color = None
last_send_time = 0.0
frame_lock = threading.Lock()
shared_keyboard_frame = [[0] * COLS for _ in range(ROWS)]
shared_mouse_color = 0

def blank_grid():
    return [[0] * COLS for _ in range(ROWS)]

def chroma_sender_loop():
    global last_keyboard_frame, last_mouse_color, last_send_time
    print("✅ Chroma Sender Thread Avviato")
    while True:
        if not getattr(config, 'razer_uri', None):
            time.sleep(1)
            continue
        now = time.perf_counter()
        if now - last_send_time < CHROMA_FRAME_TIME:
            time.sleep(0.001)
            continue
        last_send_time = now
        try:
            with frame_lock:
                kb_grid = [[int(cell) & 0xFFFFFF for cell in row] for row in shared_keyboard_frame]
                mouse_color = int(shared_mouse_color) & 0xFFFFFF
            sanitized_kb = tuple(tuple(r) for r in kb_grid)
            last_keyboard_frame = sanitized_kb
            last_mouse_color = mouse_color
            keyboard_payload = {"effect": "CHROMA_CUSTOM", "param": kb_grid}
            mouse_payload = {"effect": "CHROMA_STATIC", "param": {"color": mouse_color}}
            http_session.put(f"{config.razer_uri}/keyboard", json=keyboard_payload, headers=HEADERS, timeout=0.015)
            http_session.put(f"{config.razer_uri}/mouse", json=mouse_payload, headers=HEADERS, timeout=0.015)
        except:
            pass

def push_frame(grid, mouse_color):
    global shared_keyboard_frame, shared_mouse_color
    with frame_lock:
        shared_keyboard_frame = grid
        shared_mouse_color = mouse_color

def starlight_vibrant_effect(dt):
    grid = blank_grid()
    vol = getattr(config, 'current_volume_level', 50)
    num_stars = int((vol / 100.0) * 18) + 2
    for _ in range(num_stars):
        r = random.randint(0, ROWS - 1)
        c = random.randint(0, COLS - 1)
        hue = (time.perf_counter() * 0.1 + c / COLS) % 1.0
        grid[r][c] = hsv_to_bgr(hue, 1.0, 1.0)
    push_frame(grid, 0)

def visualizer_fire_ice_effect(dt):
    global prev_heights
    grid = blank_grid()
    vol = getattr(config, 'current_volume_level', 50)
    target_h = (vol / 100.0) * ROWS
    avg_h = 0
    smooth_factor = 0.18
    for c in range(COLS):
        prev_heights[c] += (target_h - prev_heights[c]) * smooth_factor
        noise = math.sin(time.perf_counter() * 3.0 + c * 0.7) * 0.5
        h = int(max(0, min(ROWS, prev_heights[c] + noise)))
        avg_h += h
        for r in range(ROWS):
            if r >= (ROWS - h):
                hue = 0.66 - (0.66 * ((ROWS - r) / ROWS))
                grid[r][c] = hsv_to_bgr(hue, 1.0, 1.0)
    mouse_hue = 0.66 - (0.66 * ((avg_h / COLS) / ROWS))
    push_frame(grid, hsv_to_bgr(mouse_hue, 1.0, 1.0))

def rainbow_wave_effect(dt):
    grid = blank_grid()
    t = time.perf_counter() * 0.25
    for c in range(COLS):
        hue = (t + c / COLS) % 1.0
        color = hsv_to_bgr(hue, 1.0, 1.0)
        for r in range(ROWS):
            grid[r][c] = color
    mouse_hue = (t + 0.2) % 1.0
    push_frame(grid, hsv_to_bgr(mouse_hue, 1.0, 1.0))

def plasma_vortex_effect(dt):
    grid = blank_grid()
    t = time.perf_counter() * 1.8
    cx, cy = 10.5, 2.5
    for r in range(ROWS):
        for c in range(COLS):
            dx, dy = c - cx, r - cy
            dist = math.sqrt(dx * dx + dy * dy)
            angle = math.atan2(dy, dx)
            hue = (math.sin(dist * 0.55 - t) + math.cos(angle + t)) * 0.5
            val = 0.6 + (math.sin(t + dist) * 0.4)
            grid[r][c] = hsv_to_bgr(hue, 1.0, val)
    push_frame(grid, hsv_to_bgr((t * 0.1) % 1.0, 1.0, 1.0))

def electric_reactive_effect(dt):
    grid = blank_grid()
    t = time.perf_counter()
    for r in range(ROWS):
        for c in range(COLS):
            pulse = 0.08 + (math.sin(t * 1.5 + c * 0.15) * 0.05)
            grid[r][c] = hsv_to_bgr(0.63, 1.0, pulse)
    if len(config.active_ripples) < 2 and random.random() > 0.97:
        config.active_ripples.append({"pos": (random.randint(0, ROWS - 1), random.randint(0, COLS - 1)), "start_t": t, "hue": 0.55})
    remaining = []
    for bolt in config.active_ripples:
        dt_bolt = t - bolt["start_t"]
        if dt_bolt < 0.35:
            pr, pc = bolt["pos"]
            for i in range(6):
                angle = ((math.pi * 2 / 6) * i)
                length = dt_bolt * 40.0
                for step in range(int(length)):
                    rr = int(pr + math.sin(angle) * step)
                    cc = int(pc + math.cos(angle) * step)
                    if 0 <= rr < ROWS and 0 <= cc < COLS:
                        alpha = (1.0 - (step / max(length, 1)))
                        grid[rr][cc] = hsv_to_bgr(bolt["hue"], 0.2, alpha)
            remaining.append(bolt)
    config.active_ripples = remaining
    push_frame(grid, hsv_to_bgr(0.6, 1.0, 0.35 + (math.sin(t * 5.0) * 0.15)))

def razer_dna_helix_effect(dt):
    grid = blank_grid()
    t = time.perf_counter() * 2.5
    amplitude, frequency, center_y = 2.4, 0.38, 2.5
    for c in range(COLS):
        y1 = int(center_y + amplitude * math.sin(t + c * frequency))
        y2 = int(center_y + amplitude * math.sin(t + c * frequency + math.pi))
        if 0 <= y1 < ROWS: grid[y1][c] = 0xFFFF00
        if 0 <= y2 < ROWS: grid[y2][c] = 0xFF00FF
    mouse_color = 0xFFFF00 if math.sin(t) > 0 else 0xFF00FF
    push_frame(grid, mouse_color)

def razer_supernova_burst_effect(dt):
    grid = blank_grid()
    vol = getattr(config, 'current_volume_level', 50)
    speed = 1.0 + (vol / 70.0)
    t = (time.perf_counter() * speed) % 2.0
    cx, cy = 10.5, 2.5
    if t < 1.0:
        radius = t * 14.0
        brightness = 1.0 - t
        for r in range(ROWS):
            for c in range(COLS):
                dist = math.sqrt((c - cx) ** 2 + (r - cy) ** 2)
                if abs(dist - radius) < 1.0:
                    hue = (0.08 - (dist / 25.0)) % 1.0
                    grid[r][c] = hsv_to_bgr(hue, 1.0, brightness)
        mouse_color = hsv_to_bgr(0.08, 1.0, brightness)
    else:
        mouse_color = 0
    push_frame(grid, mouse_color)

def razer_matrix_rain_effect(dt):
    global matrix_heads, matrix_speeds
    grid = blank_grid()
    t = time.perf_counter()
    for c in range(COLS):
        matrix_heads[c] += (matrix_speeds[c] * dt * 8.0)
        pos = matrix_heads[c]
        if pos > ROWS + 6:
            matrix_heads[c] = -random.uniform(2, 12)
            matrix_speeds[c] = random.uniform(1.5, 4.0)
            pos = matrix_heads[c]
        base = math.floor(pos)
        frac = pos - base
        for r in range(ROWS):
            dist = pos - r
            if -0.5 <= dist <= 0.5:
                brightness = 1.0 - abs(dist)
                grid[r][c] = hsv_to_bgr(0.33, 0.2, 0.6 + brightness * 0.4)
            elif 0.5 < dist < 5.0:
                fade = 1.0 - (dist / 5.0)
                wave = (math.sin(t * 6.0 + r * 0.8 + c * 0.3) * 0.08)
                fade += wave
                fade = max(0.0, min(1.0, fade))
                grid[r][c] = hsv_to_bgr(0.33, 1.0, fade)
    mouse_brightness = (0.25 + math.sin(t * 2.0) * 0.08)
    push_frame(grid, hsv_to_bgr(0.33, 1.0, mouse_brightness))

def razer_neural_network_effect(dt):
    grid = blank_grid()
    t = time.perf_counter()
    if len(config.active_ripples) < 3:
        config.active_ripples.append({"pos": (random.randint(0, ROWS - 1), random.randint(0, COLS - 1)), "start_t": t, "hue": random.uniform(0.5, 0.65)})
    remaining = []
    for ripple in config.active_ripples:
        dt_r = t - ripple["start_t"]
        if dt_r < 0.8:
            pr, pc = ripple["pos"]
            wave_r = dt_r * 18.0
            for r in range(ROWS):
                for c in range(COLS):
                    dist = math.sqrt((r - pr) ** 2 + (c - pc) ** 2)
                    if abs(dist - wave_r) < 1.0:
                        bright = (1.0 - (dt_r / 0.8))
                        grid[r][c] = hsv_to_bgr(ripple["hue"], 0.9, bright)
            remaining.append(ripple)
    config.active_ripples = remaining
    push_frame(grid, hsv_to_bgr(0.6, 1.0, 0.3))

def glacial_reactive_effect(dt):
    grid = blank_grid()
    t = time.perf_counter()
    for r in range(ROWS):
        for c in range(COLS):
            wave1 = math.sin(t * 0.8 + c * 0.4 + r * 0.7)
            wave2 = math.cos(t * 1.5 - c * 0.25 + r * 0.5)
            shimmer = math.sin(t * 7.0 + c * 1.5 + r * 2.2) * 0.07
            pulse = math.sin(t * 0.35) * 0.12
            brightness = max(0.02, min(0.55, 0.08 + wave1 * 0.05 + wave2 * 0.04 + shimmer + pulse))
            grid[r][c] = hsv_to_bgr(0.56 + (math.sin(t * 0.4 + c * 0.2) * 0.025), 0.82 + math.sin(t * 0.6 + r * 0.5) * 0.12, brightness)
    cx, cy = 10.5, 2.5
    for r in range(ROWS):
        for c in range(COLS):
            glow = (max(0.0, 1.0 - (math.sqrt((c - cx)**2 + (r - cy)**2) / 7.0))) ** 2.4 * (0.18 + math.sin(t * 1.8) * 0.06)
            if glow > 0.01: grid[r][c] |= hsv_to_bgr(0.53, 0.25, glow)
    if not hasattr(config, "ice_fractures"): config.ice_fractures = []
    while len(config.ice_fractures) < 4:
        side = random.randint(0, 3)
        if side == 0: start = (random.randint(0, ROWS - 1), 0)
        elif side == 1: start = (random.randint(0, ROWS - 1), COLS - 1)
        elif side == 2: start = (0, random.randint(0, COLS - 1))
        else: start = (ROWS - 1, random.randint(0, COLS - 1))
        config.ice_fractures.append({"start": start, "angle": random.uniform(0, math.pi * 2), "speed": random.uniform(4.0, 8.0), "offset": random.uniform(0, 999), "birth": t, "branches": [random.uniform(-0.7, 0.7) for _ in range(random.randint(2, 5))]})
    remaining = []
    for fracture in config.ice_fractures:
        age = t - fracture["birth"]
        if age > 5.5:
            fracture["birth"], fracture["offset"], age = t, random.uniform(0, 999), 0
        sr, sc = fracture["start"]
        main_len = age * fracture["speed"]
        points = []
        for step in range(int(main_len)):
            angle = fracture["angle"] + math.sin(step * 0.7 + t * 5.0 + fracture["offset"]) * 0.35
            rr, cc = int(sr + math.sin(angle) * step), int(sc + math.cos(angle) * step)
            if 0 <= rr < ROWS and 0 <= cc < COLS:
                points.append((rr, cc))
                grid[rr][cc] |= hsv_to_bgr(0.52, 0.08, 0.45 + math.sin(t * 14.0 + step) * 0.2)
                for ar in range(-1, 2):
                    for ac in range(-1, 2):
                        nr, nc = rr + ar, cc + ac
                        if 0 <= nr < ROWS and 0 <= nc < COLS: grid[nr][nc] |= hsv_to_bgr(0.55, 0.15, 0.06 / (abs(ar) + abs(ac) + 1))
        for branch in fracture["branches"]:
            branch_start = int(len(points) * random.uniform(0.2, 0.8))
            for i in range(branch_start, len(points)):
                rr, cc = points[i]
                angle = fracture["angle"] + branch
                branch_len = i - branch_start
                br, bc = int(rr + math.sin(angle) * branch_len * 0.5), int(cc + math.cos(angle) * branch_len * 0.5)
                if 0 <= br < ROWS and 0 <= bc < COLS: grid[br][bc] |= hsv_to_bgr(0.54, 0.1, 0.25 + math.sin(t * 10.0 + i) * 0.15)
        remaining.append(fracture)
    config.ice_fractures = remaining
    for _ in range(3):
        rr, cc = random.randint(0, ROWS - 1), random.randint(0, COLS - 1)
        sparkle = math.sin(t * 20.0 + rr * 5 + cc) * 0.5 + 0.5
        if sparkle > 0.85: grid[rr][cc] |= hsv_to_bgr(0.5, 0.1, sparkle)
    push_frame(grid, hsv_to_bgr(0.55, 0.85, 0.35 + math.sin(t * 1.8) * 0.12 + math.sin(t * 7.0) * 0.04))

def binary_rain_effect(dt):
    global matrix_heads, matrix_speeds
    grid = blank_grid()
    t = time.perf_counter()
    intensity = getattr(config, 'last_midi_velocity', 64) / 127.0
    for c in range(COLS):
        matrix_heads[c] += ((matrix_speeds[c] + intensity * 2.5) * dt * 8.0)
        pos = matrix_heads[c]
        if pos > ROWS + 6:
            matrix_heads[c], matrix_speeds[c] = -random.uniform(1, 8), random.uniform(1.5, 5.0)
            pos = matrix_heads[c]
        for r in range(ROWS):
            dist = pos - r
            if -0.5 <= dist <= 0.5:
                grid[r][c] = hsv_to_bgr(0.5 if intensity > 0.7 else 0.33, intensity, 0.7 + (1.0 - abs(dist)) * 0.3)
            elif 0.5 < dist < 5.0:
                fade = max(0.0, min(1.0, 1.0 - (dist / 5.0) + (math.sin(t * 8.0 + c * 0.5 + r) * 0.1)))
                grid[r][c] = hsv_to_bgr(0.5 if intensity > 0.75 else 0.33, 1.0, fade)
    push_frame(grid, hsv_to_bgr(0.33, 1.0, 0.3 + math.sin(t * 3.0) * 0.1))

def animation_loop():
    print("🚀 Chroma Animation Engine Ultra Fluido Avviato")
    sender_thread = threading.Thread(target=chroma_sender_loop, daemon=True)
    sender_thread.start()
    global prev_heights
    prev_heights = [0.0] * COLS
    last_eid = -1
    last_frame = time.perf_counter()
    while True:
        frame_start = time.perf_counter()
        dt = frame_start - last_frame
        last_frame = frame_start
        try:
            eid = getattr(config, 'current_effect_id', 0)
            if eid != last_eid:
                config.active_ripples = []
                prev_heights = [0.0] * COLS
                last_eid = eid
            if eid == 0: push_frame(blank_grid(), 0)
            elif eid == 1: starlight_vibrant_effect(dt)
            elif eid == 2: visualizer_fire_ice_effect(dt)
            elif eid == 3: rainbow_wave_effect(dt)
            elif eid == 4: plasma_vortex_effect(dt)
            elif eid == 5: electric_reactive_effect(dt)
            elif eid == 6: razer_dna_helix_effect(dt)
            elif eid == 7: razer_supernova_burst_effect(dt)
            elif eid == 8: razer_matrix_rain_effect(dt)
            elif eid == 9: razer_neural_network_effect(dt)
            elif eid == 10: glacial_reactive_effect(dt)
            elif eid == 11: binary_rain_effect(dt)
        except:
            pass
        sleep_time = FRAME_TIME - (time.perf_counter() - frame_start)
        if sleep_time > 0:
            time.sleep(sleep_time)