"""Navidad (ASCII). R: reiniciar | Esc: salir | Requiere numpy."""
import math as m
import time
import tkinter as tk

import numpy as np

SIZE, CW, CH = 8, 8, 14
ROWS, COLS = 44, 120
FPS = 60
ASPECT = (COLS * CW) / (ROWS * CH)
BG = "#050713"
RAMP = np.array(list(" ..::-=+*#%@"))

T_ZOOM, T_ZOOM_D = 2.0, 7.0   # la cámara se aleja desde la estrella
T_LIGHTS = 8.0                # se encienden las luces
T_GIFTS = 10.0                # caen los regalos
T_SLED = 13.0                 # pasa el trineo
T_TEXT = 16.0                 # mensaje final

# Coordenadas de pantalla: y de -0.5 (arriba) a 0.5 (abajo)
XS = ((np.arange(COLS) + 0.5) / COLS - 0.5) * ASPECT
YS = (np.arange(ROWS) + 0.5) / ROWS - 0.5
X, Y = np.meshgrid(XS, YS)

rng = np.random.RandomState(25)
NOISE = rng.rand(ROWS, COLS)

NSTAR = 130
STX = rng.randint(0, COLS, NSTAR)
STY = rng.randint(0, int(ROWS * 0.65), NSTAR)
STP = rng.uniform(0, 6.28, NSTAR)

NSNOW = 230
SNX = rng.uniform(0, COLS, NSNOW)
SNY = rng.uniform(0, ROWS, NSNOW)
SND = rng.uniform(0.3, 1.0, NSNOW)   # profundidad

STAR_Y = -0.33
LIGHT_COLORS = np.array(
    [[1.0, 0.15, 0.15], [1.0, 0.82, 0.15], [0.25, 0.55, 1.0], [1.0, 0.35, 0.85]]
)
LIGHTS = []
for row in range(7):
    y = -0.22 + row * 0.077
    half = 0.04 + row * 0.042
    n = 2 + row
    for i in range(n):
        x = -half + 2 * half * i / (n - 1)
        LIGHTS.append((x, y + 0.022 * m.sin(m.pi * i / (n - 1)), (i + row) % 4))

# (x, ancho, alto, color caja, color cinta)
GIFTS = [
    (-0.37, 0.12, 0.09, (0.85, 0.10, 0.12), (1.0, 0.85, 0.2)),
    (-0.22, 0.11, 0.09, (0.05, 0.20, 0.85), (1.0, 0.50, 0.05)),
    (0.25, 0.09, 0.11, (0.10, 0.65, 0.30), (0.95, 0.15, 0.2)),
    (0.39, 0.12, 0.07, (0.60, 0.20, 0.80), (1.0, 0.85, 0.2)),
]

SLED = [
    r"                              __  ",
    r" *\/     *\/     *\/    _o_  |##| ",
    r"  (\__.   (\__.   (\__.-(_)__|##|_",
    r"  /  \    /  \    /  \  \________/",
    r"                        ~~~~~~~~~~~",
]

FONT = {
    "F": ("####", "#   ", "### ", "#   ", "#   "),
    "E": ("####", "#   ", "### ", "#   ", "####"),
    "L": ("#   ", "#   ", "#   ", "#   ", "####"),
    "I": ("###", " # ", " # ", " # ", "###"),
    "Z": ("####", "  # ", " #  ", "#   ", "####"),
    "N": ("#   #", "##  #", "# # #", "#  ##", "#   #"),
    "A": (" ## ", "#  #", "####", "#  #", "#  #"),
    "V": ("#   #", "#   #", "#   #", " # # ", "  #  "),
    "D": ("### ", "#  #", "#  #", "#  #", "### "),
    " ": ("  ",) * 5,
}


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def paint(rgb, mask, color):
    rgb[mask] = color


def scene(t):
    """Fondo, árbol, luces y regalos, vistos por la cámara."""
    k = ease((t - T_ZOOM) / T_ZOOM_D)
    zoom = m.exp((1 - k) * m.log(7.0))
    x = X / zoom
    y = Y / zoom + STAR_Y * (1 - k)

    # cielo y aurora
    rgb = np.zeros((ROWS, COLS, 3))
    rgb[:] = (0.03, 0.05, 0.20)
    wave = -0.30 + 0.06 * np.sin(x * 5 + t * 0.5) + 0.03 * np.sin(x * 11 - t * 0.8)
    aur = np.exp(-((y - wave) / 0.07) ** 2)
    rgb += aur[..., None] * np.array([0.02, 0.22, 0.17])

    # luna
    moon = (np.hypot(x - 0.55, y + 0.32) < 0.075) & (np.hypot(x - 0.58, y + 0.34) > 0.065)
    paint(rgb, moon, (1.0, 0.95, 0.70))

    # colinas de nieve
    ground = y > 0.34 + 0.025 * np.sin(x * 4.5) + 0.012 * np.sin(x * 13)
    shade = 0.55 + 0.25 * NOISE - np.clip(y - 0.34, 0, 1)
    rgb[ground] = shade[ground][:, None] * np.array([0.82, 0.90, 1.0])

    # tronco
    paint(rgb, (np.abs(x) < 0.045) & (y > 0.27) & (y < 0.39), (0.45, 0.25, 0.10))

    # árbol: tres niveles
    for top, bottom, half in ((-0.30, -0.06, 0.17), (-0.18, 0.12, 0.24), (-0.04, 0.30, 0.31)):
        f = (y - top) / (bottom - top)
        edge = half * f + 0.012 * np.sin(y * 150)
        tree = (f >= 0) & (f <= 1) & (np.abs(x) < edge)
        green = 0.30 + 0.35 * NOISE + 0.20 * np.clip(-x / half, -1, 1)
        rgb[tree] = green[tree][:, None] * np.array([0.12, 1.0, 0.35])
        paint(rgb, tree & (f > 0.90) & (NOISE > 0.45), (0.88, 0.94, 1.0))

    # luces: se encienden de abajo hacia arriba
    for lx, ly, ci in LIGHTS:
        on = ease((t - T_LIGHTS - (0.25 - ly) * 3.0) / 0.5)
        if on <= 0:
            continue
        pulse = on * (0.65 + 0.35 * m.sin(t * 4 + ci * 1.7 + lx * 9))
        d = np.hypot(x - lx, y - ly)
        color = LIGHT_COLORS[ci]
        rgb += (np.exp(-(d / 0.025) ** 2) * 0.5 * pulse)[..., None] * color
        paint(rgb, d < 0.015, color * (0.4 + 0.6 * pulse))

    # estrella de cinco puntas
    dx, dy = x, y - STAR_Y
    r = np.hypot(dx, dy)
    a = np.arctan2(dx, -dy)
    sector = 2 * m.pi / 5
    q = np.abs((a % sector) / sector - 0.5) * 2   # 1 en las puntas
    glow = np.exp(-(r / 0.09) ** 2) * (0.5 + 0.2 * m.sin(t * 3))
    rgb += glow[..., None] * np.array([0.9, 0.65, 0.15])
    paint(rgb, r < 0.030 + 0.045 * q ** 2, (1.0, 0.90, 0.30))

    # regalos que caen y rebotan
    for i, (gx, w, h, box, ribbon) in enumerate(GIFTS):
        p = (t - T_GIFTS - i * 0.6) / 1.0
        if p <= 0:
            continue
        fall = (1 - min(p, 1.0) ** 2) * 1.0
        bounce = 0.05 * abs(m.sin((p - 1) * 8)) * m.exp(-(p - 1) * 4) if p > 1 else 0.0
        base = 0.42 - fall - bounce
        inside = (np.abs(x - gx) < w / 2) & (y < base) & (y > base - h)
        paint(rgb, inside, box)
        paint(rgb, inside & ((np.abs(x - gx) < 0.012) | (np.abs(y - base + h / 2) < 0.012)), ribbon)
        bow = np.hypot(np.abs(x - gx) - 0.018, y - (base - h - 0.012)) < 0.017
        paint(rgb, bow, ribbon)

    return np.clip(rgb, 0, 1), k


# Glifos 5x7 (cada fila es un número de 5 bits)
BITS = {
    " ": (0,0,0,0,0,0,0), ".": (0,0,0,0,0,12,12), ":": (0,12,12,0,12,12,0),
    "-": (0,0,0,31,0,0,0), "=": (0,0,31,0,31,0,0), "+": (0,4,4,31,4,4,0),
    "*": (0,21,14,31,14,21,0), "#": (10,10,31,10,31,10,10), "%": (24,25,2,4,8,19,3),
    "@": (14,17,23,21,23,16,14), "\\": (0,16,8,4,2,1,0), "/": (0,1,2,4,8,16,0),
    "(": (2,4,8,8,8,4,2), ")": (8,4,2,2,2,4,8), "_": (0,0,0,0,0,0,31),
    "o": (0,0,14,17,17,17,14), "|": (4,4,4,4,4,4,4), "~": (0,0,8,21,2,0,0),
}


def glyph(ch):
    a = np.array([[(row >> (4 - i)) & 1 for i in range(5)] for row in BITS[ch]], bool)
    cell = np.zeros((CH, CW), bool)
    cell[:, 1:6] = a.repeat(2, axis=0)
    cell[:, 2:7] |= cell[:, 1:6].copy()   # negrita
    return cell


KEYS = list(BITS)
ATLAS = np.array([glyph(c) for c in KEYS])
MASKS = dict(zip(KEYS, ATLAS))
RAMP_IDX = np.array([KEYS.index(c) for c in RAMP])
W, H = COLS * CW, ROWS * CH


def put(img, px, py, ch, color):
    """Estampa un carácter en cualquier pixel (movimiento suave)."""
    px, py = int(round(px)), int(round(py))
    if 0 <= px <= W - CW and 0 <= py <= H - CH:
        img[py:py + CH, px:px + CW][MASKS[ch]] = color


def grade(rgb):
    """Más saturación y contraste."""
    lum = (rgb @ np.array([0.2126, 0.7152, 0.0722]))[..., None]
    return np.clip(lum + (rgb - lum) * 1.35, 0, 1) ** 0.85


def render(t):
    rgb, k = scene(t)
    gray = np.clip(rgb @ np.array([0.2126, 0.7152, 0.0722]), 0, 1)
    idx = RAMP_IDX[(np.sqrt(gray) * (len(RAMP) - 1)).astype(int)]
    color = grade(rgb)
    mask = ATLAS[idx].transpose(0, 2, 1, 3).reshape(H, W)
    back = (color * 0.45).repeat(CH, 0).repeat(CW, 1)
    fore = np.clip(color * 1.25 + 0.04, 0, 1).repeat(CH, 0).repeat(CW, 1)
    img = (np.where(mask[..., None], fore, back) * 255).astype(np.uint8)

    if k > 0.5:
        fade = ease((k - 0.5) * 2)
        for c, r, p in zip(STX, STY, STP):
            if gray[r, c] < 0.14:
                b = 0.5 + 0.5 * m.sin(t * 2 + p)
                v = int((90 + 165 * b) * fade)
                put(img, c * CW, r * CH, "+" if b > 0.8 else ".", (v, v, v))

    if t > T_SLED:
        pos = (t - T_SLED) % 14.0
        left = -40 * CW + pos * 24 * CW
        top = (5 + 2 * m.sin(pos * 1.6)) * CH
        flip = str.maketrans("\\/()", "/\\)(")
        for j, line in enumerate(SLED):
            for i, ch in enumerate(line.ljust(36)[::-1].translate(flip)):
                if ch != " ":
                    col = (255, 55, 60) if ch in "#_|o" else (255, 190, 100)
                    put(img, left + i * CW, top + j * CH, ch, col)
        for i in range(1, 22):
            f = 1 - i / 24
            put(img, left - i * 13, top + (3 + 1.5 * m.sin(t * 6 + i * 0.6)) * CH,
                "*" if i % 3 == 0 else ".", (int(255 * f), int(215 * f), int(80 * f)))

    for x0, y0, d in zip(SNX, SNY, SND):
        py = ((y0 + t * (2 + 5 * d)) % ROWS) * CH
        px = ((x0 + 3 * d * m.sin(t * 0.9 + y0)) % COLS) * CW
        v = int(120 + 135 * d)
        put(img, px, py, "*" if d > 0.8 else ".", (v, v, 255))

    if t > T_TEXT:
        text = "FELIZ NAVIDAD"
        width = sum(len(FONT[c][0]) + 1 for c in text) - 1
        left = (COLS - width) // 2
        for n, letter in enumerate(text):
            g = FONT[letter]
            a = ease((t - T_TEXT - n * 0.15) / 0.6)
            if a > 0:
                w = 0.5 + 0.5 * m.sin(t * 2.5 - n * 0.5)   # onda rojo-dorado
                col = (255, int(50 + 180 * w), int(55 + 40 * w))
                for j, line in enumerate(g):
                    for i, ch in enumerate(line):
                        if ch == "#":
                            put(img, (left + i) * CW, (1 + j - (1 - a) * 6) * CH, "#", col)
            left += len(g[0]) + 1

    return img


class NavidadApp:
    def __init__(self, root):
        self.root = root
        root.title("Navidad (ASCII)")
        root.configure(bg=BG)
        self.label = tk.Label(root, bg=BG, bd=0)
        self.label.pack()
        self.t0 = time.perf_counter()
        root.bind("<Escape>", lambda _e: root.destroy())
        root.bind("r", self.reset)
        root.bind("R", self.reset)
        self.tick()

    def reset(self, _event=None):
        self.t0 = time.perf_counter()

    def tick(self):
        now = time.perf_counter()
        data = b"P6 %d %d 255\n" % (W, H) + render(now - self.t0).tobytes()
        self.photo = tk.PhotoImage(data=data, format="PPM")
        self.label.configure(image=self.photo)
        spent = (time.perf_counter() - now) * 1000
        self.root.after(max(1, int(1000 / FPS - spent)), self.tick)


if __name__ == "__main__":
    root = tk.Tk()
    NavidadApp(root)
    root.mainloop()