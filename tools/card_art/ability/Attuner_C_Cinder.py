# -*- coding: utf-8 -*-
"""남은 불티 — 타다 남은 장작 셋. 불은 잦아들었는데 불티가 바람을 타고 옮겨 간다"""
import numpy as np
from lib import grid, mat, noise3, lathe, unit
from props import A, basis, look, marks, pen, room
from stars import flame


def build():
    look(el=16, side=0.73, fill=0.93)
    bark = mat("Bark", 0.34, 0.9, hd=True, sep=0.9)
    char = mat("Char", 0.10, 0.9, axis=(0.3, 0.4, 1), sep=0.9)
    end = mat("End", 0.80, 0.9, hd=True, sep=0.95)
    fl = mat("Fl", 1.0, 1.0, hatch=False, glow=2.0, line=1.2)
    rf = mat("Rf", 0.5, 0.8, hd=True, red=True, sep=0.85, crease=False)

    def log(nm, a, b, r, seed):
        a, b = A(*a), A(*b)
        d = unit(b - a)
        L, R = np.linalg.norm(b - a), basis(d, A(0.1, -0.3, 1))
        u = np.linspace(0, 2 * np.pi, 150, endpoint=False)[None]
        for k, (t0, t1, m) in enumerate(((0, 0.62, bark), (0.60, 1.0, char))):   # 끝쪽은 숯
            t = np.linspace(t0, t1, 60)[:, None]
            c = np.stack([np.cos(u) + 0 * t, np.sin(u) + 0 * t, t * L * 0.6 + 0 * u], -1)
            rr = r * (1 + 0.05 * noise3(c * (2.6, 2.6, 0.7), 1, seed) + 0.05 * np.abs(noise3(c * (5, 5, 0.6), 1, seed + 1)) - (0.10 * np.abs(noise3(c * (2, 2, 6), 1, seed + 2)) + 0.05 if k else 0))
            if k:
                rr = rr * np.sqrt(np.clip(1.02 - np.clip((t - 0.9) / 0.1, 0, 1) ** 2, 0.02, 1))
            grid("%s%d" % (nm, k), np.stack([rr * np.cos(u), rr * np.sin(u), t * L + 0 * u], -1) @ R.T + a, m, cu=True, hd="v")
        q = np.linspace(0.01, 1.0, 30)[:, None]
        grid(nm + "E", np.stack([q * r * 0.99 * np.cos(u), q * r * 0.99 * np.sin(u), 0.02 * np.cos(q * 26) + 0 * u], -1) @ R.T + a, end, cu=True, hd="u")
    log("La", (-1.75, -0.35, 0.32), (0.55, 0.35, 0.62), 0.32, 1)
    log("Lb", (1.80, -0.40, 0.30), (-0.45, 0.25, 0.80), 0.30, 5)
    log("Lc", (0.05, -1.30, 0.26), (0.10, 0.75, 0.95), 0.27, 9)
    for x, y, h, w, b in ((-0.22, -0.1, 0.85, 0.22, -0.1), (0.12, 0.1, 1.15, 0.27, 0.12), (0.46, 0.0, 0.70, 0.20, 0.1)):
        flame("F%g" % x, (x, y, 0.85), h, w, fl, rf, b)
    room((1.55, 0, 3.25), (-0.2, 0, 3.2))

    def draw(B):                                   # 오른쪽으로 불려 가는 불티(손 자리)
        for x, z, k, w in ((0.05, 2.25, 0.20, 15), (0.42, 2.05, 0.16, 13), (0.60, 2.55, 0.20, 15), (0.95, 2.28, 0.15, 12), (1.08, 2.85, 0.18, 14), (1.45, 2.60, 0.14, 11), (1.52, 3.10, 0.14, 11), (0.35, 2.92, 0.13, 10), (-0.30, 2.05, 0.13, 10)):
            pen(B, [(x, 0, z), (x + k * 0.45, 0, z + k * 0.5), (x + k * 0.6, 0, z + k)], (2, w, 2), 14)
        for q, w in (([(0.30, 2.30), (0.55, 2.38), (0.78, 2.62), (1.02, 2.70)], 6), ([(0.72, 2.06), (1.02, 2.12), (1.25, 2.38), (1.52, 2.44)], 6)):
            pen(B, [(x, 0, z) for x, z in q], (1, w, 1))
    return marks(draw)
