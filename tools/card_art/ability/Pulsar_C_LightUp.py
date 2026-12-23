# -*- coding: utf-8 -*-
"""점등 — 막 불을 켠 거리의 가로등"""
import numpy as np
from gear import px, rays
from lib import ball, lathe, mat, rot, tube
from props import A, bow, hoop, iron, look, marks, red, room, shaft, spline, brass
from stars import flame


def build():
    look(el=6, side=0.70, fill=0.96, violet=True)
    ir = iron("Post", 0.32, sep=0.9)
    dk = iron("Cage", 0.22, axis=(0.3, 0.2, 1))
    fl = mat("Fl", 1.0, 1.0, hatch=False, glow=2.0, line=1.2)
    rf = mat("Rf", 0.5, 0.8, hd=True, red=True, sep=0.85, crease=False)
    shaft("Post", [(0.001, 0), (0.50, 0), (0.54, 0.08), (0.46, 0.18), (0.34, 0.26), (0.28, 0.52), (0.34, 0.60), (0.20, 0.72), (0.13, 0.95), (0.11, 1.62), (0.20, 1.70), (0.20, 1.78), (0.11, 1.86), (0.12, 1.98), (0.30, 2.10), (0.001, 2.12)], ir, n=70, smooth=0)
    tube("Arm", np.array([(-0.62, 0, 1.74), (0, 0, 1.74), (0.62, 0, 1.74)]), 0.055, ir, n=12)   # 사다리를 거는 가로대
    for s in (-1, 1):
        ball("Ak%d" % s, A(s * 0.66, 0, 1.74), 0.10, ir, n=16)
    sq = lambda nm, p, m: lathe(nm, p, m, n=4, R=rot((0, 0, 1), 20 + 45), smooth=False)
    sq("Fl", [(0.001, 2.10), (0.60, 2.10), (0.62, 2.20), (0.001, 2.20)], dk)
    sq("Ev", [(0.001, 3.34), (1.12, 3.34), (1.16, 3.42), (0.62, 3.80), (0.34, 3.92), (0.34, 4.06), (0.44, 4.10), (0.16, 4.30), (0.001, 4.32)], ir)
    for k in range(4):
        g = np.radians(20 + 45 + 90 * k)
        u = A(np.cos(g), np.sin(g), 0)
        tube("Pt%d" % k, np.array([u * 0.60 + A(0, 0, 2.16), u * 1.04 + A(0, 0, 3.38)]), 0.055, dk, n=10)
    ball("Fin", A(0, 0, 4.40), 0.11, ir, n=16)
    lathe("Bn", [(0.10, 2.20), (0.13, 2.24), (0.13, 2.40), (0.001, 2.40)], brass("Bn", 0.6), n=30)
    flame("F", A(0, 0, 2.42), 0.80, 0.20, fl, rf, 0.05)
    bow("Bw", A(0, -0.18, 1.52), 0.42, red("Bow"))
    c = A(0, 0, 2.80)
    room(c + A(-1.75, 0, 0), c + A(1.75, 0, 0))

    def draw(B):
        o = px(c)[0]
        r0 = px(c + A(1.02, 0, 0))[0][0] - o[0]
        rays(B, o, [(s + b, 0, L) for s in (0, 180) for b, L in ((0, 120), (18, 80), (-18, 80), (-36, 100))], r0, 11)
        rays(B, o, [(g, 0, 26) for g in range(-30, 211, 40)], (px(c + A(0.36, 0, 0))[0][0] - o[0]), 6)
    return marks(draw)
