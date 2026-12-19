# -*- coding: utf-8 -*-
"""Flos - Floresco — 여러 꽃을 엮은 화관(장미·들국화·바람꽃·서향·물망초와 잎, 꼰 잔가지 고리)"""
import numpy as np
from bloom import A, flower, frame, sheet
from lib import OPT, ball, mat, tube, unit

R0 = 1.80


def build():
    OPT.update(el=4, az=0, lens=90, sep=10.5, ground=False, fill=0.96, sun=2.5, amb=0.65, sky=0.6, gamma=1.1, zj=0.02)
    white = mat("White", 0.95, 0.8, hd=True, sep=0.95, crease=False)
    grey = mat("Grey", 0.66, 0.8, hd=True, sep=0.9, crease=False)
    rose = mat("Rose", 0.72, 0.7, hd=True, sep=0.8, red=True, crease=False)
    leaf = mat("Leaf", 0.28, 0.5, 0.1, hd=True, sep=0.85, crease=False)
    leaf2 = mat("Leaf2", 0.50, 0.7, hd=True, sep=0.9, crease=False)
    twig = mat("Twig", 0.42, 0.8, hd=True, sep=0.75)
    disc = mat("Disc", 0.30, 0.9, axis=(0, 1, 0.2), sep=0.65)
    dark = mat("Dark", 0.02, 1.0, hatch=False, line=0.45)
    dot = mat("Dot", 1.0, 0.9, hatch=False, line=0.45)
    ring = lambda deg, r=R0, y=0.0: A(r * np.cos(np.radians(deg)), y, r * np.sin(np.radians(deg)))
    # 고리: 잔가지 세 가닥을 꼬았다
    a = np.linspace(0, 2 * np.pi, 400, endpoint=False)
    for k in range(3):
        w = a * 9 + 2 * np.pi * k / 3
        rr = R0 + 0.12 * np.cos(w)
        tube("Tw%d" % k, np.stack([rr * np.cos(a), 0.12 + 0.12 * np.sin(w), rr * np.sin(a)], -1), 0.072, twig, closed=True, n=12, hd="v")
    # 잎: 고리를 따라 시계 방향으로 눕고 안팎으로 번갈아 뻗는다
    LW = [0.04, 0.16, 0.25, 0.25, 0.16, 0.005]
    for k in range(30):
        g = k * 12 + 4 * np.sin(k * 2.3)
        out = k % 3 != 2
        t = A(np.sin(np.radians(g)), 0, -np.cos(np.radians(g)))
        o = unit(ring(g))
        d = unit(t * 0.75 + o * (0.85 if out else -0.75))
        L = (0.98 if out else 0.62) * (1 + 0.10 * np.sin(k * 1.9))
        p = ring(g, R0 + (0.06 if out else -0.06), 0.02 * (k % 4))
        sheet("Lf%d" % k, [p, p + d * L * 0.4 + A(0, -0.16, 0), p + d * L * 0.75 + A(0, -0.16, 0) + t * 0.05, p + d * L + A(0, 0.02, 0) + t * 0.14], unit(A(0.25 * np.sin(k), -1, 0.35)), np.array(LW) * (1.0 if out else 0.75),
              leaf if k % 2 else leaf2, cup=0.35, vein=38, ridge=0.012, seed=k, ns=60, nt=31, solid=0.02)
    face = lambda g, lean=0.30: unit(A(0, -1.0, 0.10) + ring(g, 1.0) * lean)

    def daisy(nm, g, s, r=R0, seed=0):
        p, ax = ring(g, r, -0.34), face(g)
        flower(nm, p, ax, 17, [(0.16, 0.0), (0.32, 0.05), (0.56, 0.06), (0.76, 0.0)], [0.045, 0.068, 0.078, 0.070, 0.035], white, jit=0.6, seed=seed, k=s, cup=0.25, ridge=0.012, notch=0.03, ns=34, nt=13)
        R = frame(ax)
        for j in range(40):
            w, q = j * 2.39996, 0.205 * np.sqrt((j + 0.5) / 40)
            ball("%sS%d" % (nm, j), p + R @ A(q * np.cos(w), q * np.sin(w), 0.09 + 0.08 * (1 - (q / 0.205) ** 2)) * s, 0.032 * s, disc, 8)
        ball(nm + "C", p + ax * 0.03 * s, 0.19 * s, disc, 20)

    def anemone(nm, g, s, seed=0):
        p, ax = ring(g, R0, -0.36), face(g)
        ln = [(0.05, 0.0), (0.25, 0.06), (0.52, 0.14), (0.74, 0.12)]
        wd = [0.08, 0.22, 0.34, 0.36, 0.24]
        flower(nm + "a", p, ax, 4, ln, wd, grey, phase=20, jit=0.4, seed=seed, k=s, cup=-0.22, wave=0.06, ridge=0.015, blunt=0.15, ns=50, nt=31)
        flower(nm + "b", p + ax * 0.04, ax, 4, ln, wd, white, phase=65, jit=0.4, seed=seed + 5, k=s * 0.92, cup=-0.22, wave=0.06, ridge=0.015, blunt=0.15, ns=50, nt=31)
        R = frame(ax)
        ball(nm + "C", p + ax * 0.10 * s, 0.135 * s, dark, 20)
        for j in range(16):
            w = 2 * np.pi * j / 16
            q = (0.215 if j % 2 else 0.265) * s
            c = p + R @ A(q * np.cos(w), q * np.sin(w), 0.13 * s)
            tube("%sT%d" % (nm, j), np.array([p + ax * 0.08 * s, (p + c) / 2 + ax * 0.05 * s, c]), 0.010, dark, n=6)
            ball("%sD%d" % (nm, j), c, 0.028 * s, dark, 8)

    def small(nm, g, r, s, n, seed=0, m=white, y=-0.30):
        p, ax = ring(g, r, y), unit(face(g, 0.5) + A(0.1 * np.sin(seed), 0, 0.1 * np.cos(seed)))
        if n == 4:
            ln, wd, kw = [(0.04, 0.0), (0.16, 0.06), (0.34, 0.06), (0.50, 0.0)], [0.05, 0.12, 0.16, 0.12, 0.008], dict(cup=-0.22, ridge=0.015)
        else:
            ln, wd, kw = [(0.04, 0.0), (0.14, 0.05), (0.28, 0.07), (0.38, 0.04)], [0.05, 0.12, 0.175, 0.165, 0.10], dict(cup=-0.2, blunt=0.2)
        flower(nm, p, ax, n, ln, wd, m, phase=seed * 31, jit=0.4, seed=seed, k=s, ns=30, nt=19, **kw)
        ball(nm + "E", p + ax * 0.05 * s, 0.075 * s, dark if n == 4 else dot, 12)

    def rosa(nm, g, s):
        """장미: 말린 속 → 겹겹이 벌어지는 꽃잎 → 뒤로 젖혀진 겉잎"""
        p, ax = ring(g, R0, -0.34), face(g, 0.10)
        for j, (n_, k_, ln, wd, ph) in enumerate(((5, 1.0, [(0.10, -0.05), (0.40, 0.04), (0.66, 0.16), (0.80, 0.08)], [0.12, 0.34, 0.44, 0.42, 0.26], 10),
                                                  (5, 1.0, [(0.08, 0.0), (0.30, 0.10), (0.50, 0.28), (0.60, 0.30)], [0.12, 0.28, 0.36, 0.34, 0.22], 46),
                                                  (4, 1.0, [(0.06, 0.05), (0.22, 0.16), (0.33, 0.36), (0.37, 0.44)], [0.10, 0.22, 0.27, 0.26, 0.18], 20),
                                                  (3, 1.0, [(0.05, 0.10), (0.13, 0.22), (0.18, 0.42), (0.17, 0.52)], [0.08, 0.16, 0.19, 0.18, 0.12], 70),
                                                  (2, 1.0, [(0.02, 0.15), (0.055, 0.28), (0.07, 0.46), (0.04, 0.56)], [0.06, 0.09, 0.10, 0.09, 0.06], 15))):
            flower("%s%d_" % (nm, j), p, ax, n_, ln, wd, rose, phase=ph, jit=0.5, seed=60 + j, k=s * k_, cup=0.55 if j else 0.30, wave=0.03, blunt=0.22, ns=50, nt=31)
    rosa("Ro", -90, 0.80)
    daisy("Da", 28, 0.96, seed=1)
    anemone("An", 146, 0.92, seed=2)
    daisy("Db", 212, 0.80, seed=3)
    anemone("Am", -34, 0.74, seed=7)
    for k, (g, r, s) in enumerate(((84, 1.98, 0.80), (97, 1.72, 0.80), (71, 1.66, 0.76), (90, 1.60, 0.55))):
        small("Dp%d" % k, g, r, s, 4, seed=k + 1, y=-0.32 - 0.03 * k)
    for k, (g, r, s) in enumerate(((116, 1.95, 0.72), (110, 1.60, 0.60), (178, 1.98, 0.74), (184, 1.62, 0.64), (-2, 1.98, 0.78), (4, 1.62, 0.60), (52, 2.00, 0.62), (240, 1.96, 0.66), (246, 1.62, 0.58), (-60, 1.98, 0.66), (-62, 1.60, 0.55))):
        small("Fg%d" % k, g, r, s, 5, seed=k + 11, m=white if k % 3 else grey)
