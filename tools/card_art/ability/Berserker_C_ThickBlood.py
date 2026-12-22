# -*- coding: utf-8 -*-
"""짙은 피 — 검은 역청이 담긴 통. 어찌나 짙은지 노가 꼿꼿이 선다"""
import numpy as np
from gear import px, stroke
from lib import grid, lathe, mat, rock
from props import marks, red, iron, STAND, look, cutout, wood, rot


def build():
    look(el=24, side=0.56, fill=0.95)
    hp = iron("Hoop", 0.28)
    pit = mat("Pitch", 0.02, 0.12, 0.0, axis=(0.2, 1, 0.1), sep=1.0, crease=False)
    pale = wood("Oar", 0.80, axis=(0.1, 0.2, 1))
    oak = mat("Stave", 0.66, 0.85, axis=(0, 0, 1), sep=0.95)
    H = 1.95
    a = np.linspace(0, 2 * np.pi, 360, endpoint=False)
    n = 18
    zz = np.linspace(0, H, 40)
    rr = 1.12 + 0.20 * np.sin(np.pi * zz / H)
    gv = 0.035 * np.exp(-((((a * n / (2 * np.pi)) % 1) - 0.5) / 0.06) ** 2)               # 널 사이 골
    P = np.stack([(rr[:, None] - gv) * np.cos(a), (rr[:, None] - gv) * np.sin(a), np.repeat(zz[:, None], 360, 1)], -1)
    grid("Keg", P, oak, cu=True, solid=0.10)
    for z, r in ((0.10, 1.17), (0.52, 1.275), (1.40, 1.285), (1.80, 1.18)):
        m = red("Rh", hd=False, axis=(0, 0, 1)) if z == 1.40 else hp
        lathe("Hp%g" % z, [(r, z - 0.075), (r + 0.045, z - 0.075), (r + 0.045, z + 0.075), (r, z + 0.075)], m, n=150)
    q = np.linspace(0, 1, 40)
    lathe("Pit", np.stack([np.maximum(1.03 * (1 - q), 0.001), H - 0.20 + 0.05 * q + 0.10 * np.exp(-((q - 0.86) / 0.10) ** 2)], -1), pit, n=130)
    R = rot((0, 1, 0), 5) @ rot((0, 0, 1), 20)
    w = np.array([(0.085, -0.3), (0.085, 1.45), (0.12, 1.62), (0.30, 1.85), (0.34, 2.20), (0.30, 2.62), (0.0, 2.74)])
    pts = np.vstack([w, w[:-1][::-1] * [-1, 1]])
    cutout("Oar", pts, 0.055, pale, R @ STAND, at=(0.02, 0, H - 0.15), r=0.03)
    for i, (x, y, r) in enumerate(((-1.62, -0.6, 0.20), (-1.36, -1.0, 0.12), (1.55, -0.75, 0.15))):            # 떨어진 굳은 역청 덩이
        rock("Lp%d" % i, (x, y, r * 0.5), r, mat("Lp", 0.06, 0.3, sep=0.9), 3 + i)
    f = marks(lambda B: None)
    W = np.zeros_like(f["black"])
    for r, a0, a1, wd in ((0.86, 195, 250, 12), (0.66, 205, 240, 7), (0.80, 20, 62, 8)):          # 번들거림
        t = np.radians(np.linspace(a0, a1, 30))
        stroke(W, px(np.stack([r * np.cos(t), r * np.sin(t), 0 * t + H - 0.18], -1)), [2, wd, wd, 2])
    f["white"] = W
    return f
