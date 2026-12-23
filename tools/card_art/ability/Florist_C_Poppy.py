# -*- coding: utf-8 -*-
"""양귀비 — 종잇장 같은 꽃잎의 들양귀비와 고개 숙인 봉오리. 씨방 꼬투리는 그리지 않는다"""
import numpy as np
from bloom import flower, frame, sheet
from greenery import field, greens, stamens, stem
from lib import ball, tube, unit
from props import A, bow, red


def build():
    field(el=6, side=0.68, fill=0.96)
    g = greens()
    p, ax = A(-0.30, -0.25, 1.15), unit(A(-0.10, -0.95, 0.42))
    c = stem("St", [(0.18, 0, -2.45), (0.0, 0, -1.2), (0.05, 0, 0.1), p - ax * 0.10], [0.055, 0.045], g.st)
    # 넓은 구긴 꽃잎 넷(뒤 둘, 앞 둘)
    flower("Pa", p, ax, 2, [(0.06, 0.0), (0.50, 0.10), (1.02, 0.30), (1.32, 0.36)], [0.14, 0.72, 0.98, 0.72], g.w, phase=88, jit=0.2, seed=1, cup=0.16, wave=0.26, blunt=0.36, vein=14, ridge=0.022, ns=80, nt=51)
    flower("Pb", p + ax * 0.06, ax, 2, [(0.06, 0.0), (0.46, 0.14), (0.92, 0.40), (1.16, 0.56)], [0.14, 0.66, 0.90, 0.66], g.w, phase=2, jit=0.2, seed=4, cup=0.18, wave=0.28, blunt=0.36, vein=14, ridge=0.022, ns=80, nt=51)
    for i, a in enumerate((88, 268, 2, 182)):      # 밑동의 먹색 얼룩
        F = frame(ax)
        t = np.radians(a)
        d = A(np.cos(t), np.sin(t), 0)
        z = 0.10 if i > 1 else 0.04
        sheet("Bl%d" % i, [p + F @ (d * 0.10 + A(0, 0, z + 0.03)), p + F @ (d * 0.30 + A(0, 0, z + 0.09)), p + F @ (d * 0.50 + A(0, 0, z + 0.16))], ax, [0.10, 0.21, 0.18], g.eye, blunt=0.4, cup=0.15, ns=26, nt=17)
    stamens("Sm", p + ax * 0.10, ax, 34, 0.36, 0.30, g.eye, g.eye, th=0.012, tip=0.040, curve=0.05)
    stamens("Sn", p + ax * 0.10, ax, 20, 0.22, 0.36, g.eye, g.eye, th=0.012, tip=0.040, curve=0.05, seed=3)
    ball("Ct", p + ax * 0.30, 0.13, g.lt, 18, sq=(1, 1, 0.8))
    # 고개 숙인 봉오리(솜털)
    b = stem("Sb", [c[22], (0.55, -0.05, -0.75), (0.92, -0.10, 0.55), (1.12, -0.12, 0.92), (1.36, -0.14, 0.80), (1.42, -0.15, 0.52)], [0.042, 0.032], g.st, n=100)
    q = b[-1] + A(0.02, 0, -0.26)
    ball("Bd", q, 0.23, g.lf, 30, sq=(0.86, 0.86, 1.35))
    sheet("Bs", [q + A(0.02, -0.215, 0.24), q + A(0.03, -0.24, 0.0), q + A(0.03, -0.17, -0.27)], (0, -1, 0), [0.01, 0.065, 0.02], g.w, ns=24, nt=11)
    rng = np.random.default_rng(1)
    for i in range(46):
        a, z = rng.uniform(0, 2 * np.pi), rng.uniform(-0.9, 0.9)
        d = A(np.cos(a) * np.sqrt(1 - z * z), np.sin(a) * np.sqrt(1 - z * z), z)
        s = q + d * A(0.195, 0.195, 0.31)
        tube("Hr%d" % i, np.array([s, s + d * 0.055, s + d * 0.10]), 0.009, g.st, n=5)
    # 깃꼴로 갈라진 잎
    for i, (k, s, L, z) in enumerate(((30, -1, 1.30, 0.32), (12, 1, 1.30, 0.20), (14, -1, 1.05, -0.05), (46, -1, 0.80, 0.30))):
        e = c[k]
        t = e + A(s * L, -0.15, z)
        m = g.lf if i % 2 == 0 else g.lt
        sheet("Lf%d" % i, [e, (e + t) / 2 + A(0, -0.05, 0.12), t], (0.1 * s, -0.8, 0.6), [0.03, 0.075, 0.07, 0.005], m, vein=30, ridge=0.012, ns=40, nt=13)
        for j in range(1, 5):
            u = j / 5.2
            f = e * (1 - u) + t * u + A(0, -0.05, 0.12 * 4 * u * (1 - u))
            for w in (-1, 1):
                h = unit(A(s * 0.75, 0, w * 0.75 + 0.1))
                l = 0.42 * L * (1 - 0.55 * u) * (0.75 + 0.25 * (j % 2))
                sheet("Lb%d%d%d" % (i, j, w), [f, f + h * l * 0.5, f + h * l], (0.1 * s, -0.8, 0.6), [0.045, 0.075, 0.05, 0.004], m, vein=30, ridge=0.008, saw=0.15, nsaw=5, ns=26, nt=11)
    bow("Bow", c[20] + A(0, -0.14, 0), 0.62, red("Bow"), tails=((-0.42, -0.85), (0.52, -0.78)))
