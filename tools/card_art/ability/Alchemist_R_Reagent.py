# -*- coding: utf-8 -*-
"""독성 강화 — 점박이 독버섯 한 무더기. 큰 갓은 어둡고, 앞의 작은 갓에만 붉은 테가 돈다"""
import numpy as np
from bloom import sheet
from lib import ball, fbm3, lathe, mat, spline, tube, unit
from props import A, basis, look, red, rot


def cap_prof(r, h, k=1.0):
    return spline([(0.10 * r, 0.04 * h, 0), (0.55 * r, 0.10 * h, 0), (0.92 * r, 0.0, 0), (1.0 * r, 0.08 * h, 0), (0.94 * r, 0.34 * h, 0), (0.70 * r, 0.70 * h, 0), (0.36 * r, 0.93 * h, 0), (0.001, h, 0)], 80)[:, :2]


def build():
    look(el=7, side=0.68, fill=0.94)
    cap = mat("Cap", 0.20, 0.35, 0.05, axis=(0, 0, 1), sep=0.95, crease=False)
    gill = mat("Gill", 0.80, 0.8, hd=True, sep=0.65, crease=False)
    st = mat("Stalk", 0.95, 0.8, hd=True, sep=1.1, crease=False)
    sp = mat("Spot", 1.0, 0.9, axis=(0, 0, 1), sep=1.3, line=0.75)
    moss = mat("Moss", 0.34, 0.9, hd=True, sep=0.85, crease=False)
    rng = np.random.default_rng(3)

    def shroom(n, x, y, h, r, ch, tilt, m, bend=0.0, band=False):
        R = rot((0, 1, 0), tilt)
        top = A(x + bend, y, h)
        c = spline([(x, y, 0.0), (x + bend * 0.15, y, h * 0.35), (x + bend * 0.6, y, h * 0.72), top + R @ A(0, 0, 0.12 * ch)], 60)
        tube(n + "S", c, r * np.interp(np.linspace(0, 1, 60), [0, 0.10, 0.25, 0.7, 1], [0.36, 0.40, 0.25, 0.19, 0.17]), st, n=30, hd="v")
        # 자루의 치마(턱받이)
        p = c[40]
        lathe(n + "K", [(r * 0.19, 0.06), (r * 0.30, 0.0), (r * 0.46, -0.20 * r), (r * 0.44, -0.24 * r), (r * 0.20, -0.04)], st, n=60, at=p, R=R)
        P = cap_prof(r, ch)
        lathe(n + "C", P[6:], m, n=130, at=top, R=R)
        a = np.linspace(0, 2 * np.pi, 130, endpoint=False)
        t = np.linspace(0.12, 0.97, 24)[:, None]
        from lib import grid
        grid(n + "G", np.stack([r * t * np.cos(a), r * t * np.sin(a), 0.07 * ch * np.sin(np.pi * t) + 0.012 * np.cos(65 * a) * t + 0 * a], -1) @ R.T + top, gill, cu=True, hd="v")
        if band:
            lathe(n + "B", [(r * 1.0, 0.05 * ch), (r * 1.035, 0.13 * ch), (r * 1.01, 0.27 * ch), (r * 0.96, 0.30 * ch)], red(n + "B"), n=110, at=top, R=R)
        for i in range(17):                        # 흰 사마귀 점
            w, q = i * 2.39996 + x, np.sqrt((i + 0.4) / 17) * 0.90
            k = np.argmin(np.abs(P[20:, 0] - q * r)) + 20
            g = P[min(k + 1, 79)] - P[k - 1]
            nn = unit(A(g[1] * np.cos(w), g[1] * np.sin(w), -g[0]))
            s = r * rng.uniform(0.075, 0.125) * (1.1 - 0.3 * q)
            if band and P[k, 1] < 0.36 * ch:
                continue
            from lib import ball as _b
            o = basis(R @ nn, A(1, 0.2, 0))
            v = np.linspace(0, np.pi / 2, 10)
            lathe("%sW%d" % (n, i), np.stack([s * np.cos(v) * 1.1, s * 0.55 * np.sin(v)], -1)[:, :], sp, n=16, at=top + R @ A(P[k, 0] * np.cos(w), P[k, 0] * np.sin(w), P[k, 1]) - R @ nn * 0.01, R=o)
    shroom("A", 0.0, 0.1, 2.35, 1.22, 0.95, 4, cap)
    shroom("B", -0.72, -0.45, 1.02, 0.62, 0.62, -12, cap, bend=-0.55)
    shroom("C", 0.80, -0.55, 0.78, 0.58, 0.66, 12, mat("CapC", 0.62, 0.4, axis=(0, 0, 1), sep=1.0, crease=False), bend=0.42, band=True)
    for i in range(26):                            # 풀잎
        x = -1.55 + 3.1 * i / 25
        h = 0.34 + 0.16 * np.sin(i * 2.7)
        l = 0.22 * np.sin(i * 1.9)
        y = -0.75 + 0.25 * np.cos(i * 1.3)
        sheet("Gr%d" % i, [(x, y, 0), (x + l * 0.3, y, h * 0.5), (x + l, y, h)], (0.1, -1, 0.2), [0.05, 0.045, 0.002], moss, ns=16, nt=7)
