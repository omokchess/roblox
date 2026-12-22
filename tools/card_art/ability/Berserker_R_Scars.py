# -*- coding: utf-8 -*-
"""엇박 — 행군 작은북과 어긋나게 뜬 북채 둘. 하나는 치고 하나는 아직 위에 있다"""
import numpy as np
from lib import ball, lathe, mat, tube
from props import marks, arcs, red, look, A, wood, unit


def build():
    look(el=21, side=0.68, fill=0.94)
    shell = mat("Shell", 0.66, 0.5, 0.2, axis=(0, 0, 1), sep=0.95)
    hp = wood("Hoop", 0.32, axis=(0, 0, 1), sep=0.85)
    skin = mat("Skin", 0.98, 0.8, axis=(0.3, 1, 0.2), sep=1.15, crease=False)
    pale = wood("Stick", 0.74, hd=True)
    rd = red()
    r, h = 1.32, 1.42
    lathe("Sh", [(r, 0.05), (r, h)], shell, n=150, solid=0.03)
    for z in (0.0, h - 0.10):
        lathe("Hp%g" % z, [(r + 0.02, z), (r + 0.11, z + 0.02), (r + 0.11, z + 0.22), (r + 0.02, z + 0.24)], hp, n=150)
    lathe("Skin", [(r + 0.03, h + 0.10), (r - 0.05, h + 0.13), (0.001, h + 0.13)], skin, n=150)
    n = 9
    for i in range(n):                             # 갈지자 조임줄
        a0, a1, a2 = (2 * np.pi * (i + q) / n - np.pi / 2 for q in (0, 0.5, 1))
        e = lambda a, z: A((r + 0.10) * np.cos(a), (r + 0.10) * np.sin(a), z)
        for j, (p, q, z0, z1) in enumerate(((a0, a1, h - 0.06, 0.20), (a1, a2, 0.20, h - 0.06))):
            s = np.linspace(0, 1, 10)
            tube("Co%d%d" % (i, j), np.array([e(p + (q - p) * u, z0 + (z1 - z0) * u) for u in s]), 0.034, rd, n=8)
        q = e(a1, 0.42)
        tube("Tab%d" % i, np.array([q + A(0, 0, -0.10), q, q + A(0, 0, 0.13)]) * A(1.02, 1.02, 1), [0.10, 0.09, 0.055], hp, n=12)
    Z = h + 0.13
    for i, (tip, d) in enumerate(((A(-0.30, -0.35, Z + 0.09), A(-0.90, -0.42, 0.62)), (A(0.36, -0.30, Z + 0.92), A(0.82, -0.42, 0.72)))):
        d = unit(d)
        tube("St%d" % i, np.linspace(tip, tip + d * 2.1, 30), np.interp(np.linspace(0, 1, 30), [0, 0.1, 0.85, 1], [0.050, 0.055, 0.092, 0.092]), pale, n=14)
        ball("Tp%d" % i, tip, 0.095, pale, 16, sq=(1, 1, 1))

    def draw(B):
        arcs(B, A(0.36, -0.30, Z + 0.92) + unit(A(0.82, -0.42, 0.72)) * 2.0, A(1, 0, 0), A(0, 0, 1), [(1.95, 192, 214, 8), (1.72, 194, 212, 6)])

    def over(O):
        arcs(O, A(-0.30, -0.35, Z), A(1, 0, 0), A(0, 1, 0), [(0.26, 0, 350, 7), (0.50, 20, 160, 6), (0.50, 200, 330, 6)])
    return marks(draw, over)
