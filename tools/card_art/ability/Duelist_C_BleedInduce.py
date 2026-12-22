# -*- coding: utf-8 -*-
"""깊은 상처 — 활짝 핀 흰 찔레꽃 한 송이와 굵은 가시. 꽃은 밝게 비우고, 붉은 것은 줄기에 맨 리본뿐"""
import numpy as np
from bloom import flower, sheet
from lib import ball, mat, spline, tube, unit
from props import A, basis, bow, look, red


def build():
    look(el=6, side=0.70, fill=0.94, ground=False, crease=0.2, gamma=1.5, hi=80)
    pet = mat("Petal", 1.0, 0.9, hd=True, sep=1.1, crease=False)
    grn = mat("Green", 0.42, 0.7, hd=True, sep=0.8, crease=False)
    stem = mat("Stem", 0.60, 0.7, hd=True, sep=0.85, crease=False)
    thorn = mat("Thorn", 0.16, 0.5, hd=True, sep=0.75)
    eye = mat("Eye", 0.20, 0.8, axis=(0, 0, 1), sep=0.75)
    c = spline([(0.75, 0, -2.85), (0.50, 0, -1.9), (0.05, 0, -1.0), (-0.12, 0, -0.2), (0.02, -0.04, 0.55), (0.05, -0.06, 0.95)], 160)
    tube("Stem", c, np.interp(np.linspace(0, 1, 160), [0, 0.02, 0.9, 1], [0.125, 0.115, 0.095, 0.11]), stem, n=18)
    for i, (k, s, L) in enumerate(((14, -1, 0.52), (30, 1, 0.56), (50, -1, 0.58), (68, 1, 0.56), (88, -1, 0.52), (106, 1, 0.46))):   # 가시: 밑이 넓고 끝이 아래로 굽은 갈고리
        t = unit(c[k + 1] - c[k - 1])
        n = unit(A(-t[2], 0, t[0]))
        n = n if n[0] * s > 0 else -n
        q = spline([c[k] + n * 0.03, c[k] + n * (0.10 + L * 0.35) + t * 0.05, c[k] + n * (0.08 + L * 0.8), c[k] + n * (0.06 + L) - t * 0.16], 30)
        tube("Th%d" % i, q, np.interp(np.linspace(0, 1, 30), [0, 0.3, 1], [0.20, 0.10, 0.002]), thorn, n=14, flat=0.7)
    for i, (k, s, up) in enumerate(((60, -1, 0.35), (98, 1, 0.30))):
        p, d = c[k], unit(A(s, -0.15, up))
        sheet("Lf%d" % i, [p, p + d * 0.42 + A(0, -0.03, 0.08), p + d * 0.85 + A(0, -0.03, 0.06), p + d * 1.25 + A(0, 0, -0.06)], (0, -1, 0.35), [0.02, 0.30, 0.30, 0.16, 0.01], grn, vein=42, ridge=0.014, saw=0.13, nsaw=11, cup=0.2, seed=i)
    H, ax = c[-1] + A(0, -0.05, 0.25), A(0.10, -0.90, 0.32)
    flower("Sep", H + A(0, 0.06, 0), ax, 5, [(0.05, 0.0), (0.45, 0.02), (0.90, -0.02), (1.30, -0.10)], [0.10, 0.14, 0.11, 0.01], grn, phase=36, vein=30)
    flower("Pt", H, ax, 5, [(0.06, 0.0), (0.46, 0.12), (0.86, 0.20), (1.22, 0.16)], [0.10, 0.44, 0.66, 0.60], pet, phase=0, jit=0.3, seed=5, cup=0.10, wave=0.07, blunt=0.35, notch=0.16, vein=12)
    R = basis(ax, A(1, 0, 0))
    ball("Eye", H + R @ A(0, 0, 0.10), 0.17, eye, sq=(1, 1, 1))
    for i in range(18):
        a = 2 * np.pi * i / 18
        r = 0.42 + 0.08 * (i % 3)
        e = H + R @ A(r * np.cos(a), r * np.sin(a), 0.36)
        tube("St%d" % i, np.array([H + R @ A(0.1 * np.cos(a), 0.1 * np.sin(a), 0.1), (H + e) / 2 + R @ A(0, 0, 0.10), e]), 0.014, eye, n=6)
        ball("An%d" % i, e, 0.042, eye, n=8)
    bow("Bow", c[40] + A(0, -0.18, 0), 0.62, red("Ribbon"), tails=((-0.62, -0.80), (0.60, -0.62)))
