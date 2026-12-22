# -*- coding: utf-8 -*-
"""자랑 — 붉은 띠에 매단 무공 훈장. 볼 사람이 곁에 있어야 빛난다"""
import numpy as np
from lib import ball, lathe, mat
from props import pen, marks, room, STAND, look, cutout, board, basis, A, brass, hoop


def build():
    look(el=2, side=0.52, fill=0.95, ground=False)
    go = brass("Gold", 0.80, axis=(0.3, 1, 0.3), sep=0.9)
    dk = brass("Dark", 0.42, axis=(0.3, 1, 0.3), sep=0.85)
    rd = mat("Rib", 0.40, 0.8, axis=(1, 0, 0.0), red=True, sep=1.0, crease=False)
    pale = mat("Pale", 0.97, 0.8, axis=(1, 0, 0), sep=1.1, crease=False)
    C = A(0, 0, 0)

    def rays_(n, R, r, half, m, nm, ph=0.0, y=0.0):
        q = []
        for i in range(n):
            for a, rr in ((0, R), (0.5, r)):
                t = np.pi / 2 + 2 * np.pi * (i + a + ph) / n
                q.append((rr * np.cos(t), rr * np.sin(t)))
        bev = lambda P, d: np.maximum(d, np.abs(P[:, 2]) - half * np.clip(-d / 0.22, 0.12, 1))        # 가운데가 솟은 살
        cutout(nm, q, half, m, STAND, at=C + A(0, y, 0), r=0.01, extra=bev)
    rays_(8, 1.38, 0.62, 0.20, go, "S0")
    rays_(8, 1.12, 0.60, 0.16, dk, "S1", ph=0.5, y=0.05)
    lathe("Boss", [(0.62, 0.10), (0.62, 0.24), (0.56, 0.30), (0.50, 0.26), (0.46, 0.25), (0.001, 0.27)], go, n=110, at=C, R=STAND)
    q = []
    for i in range(10):
        b = np.pi / 2 + np.pi * i / 5
        q.append(((0.36, 0.15)[i % 2] * np.cos(b), (0.36, 0.15)[i % 2] * np.sin(b)))
    cutout("Star", q, 0.035, dk, STAND, at=C + A(0, -0.29, 0), r=0.008)
    hoop("Rg", C + A(0, 0, 1.50), basis(A(0.6, -1, 0), A(0, 0, 1)), 0.17, 0.045, go)
    # 띠: 위 막대에서 내려와 고리를 지나는 뾰족한 다섯모 띠
    y = 0.0
    for nm, m, w0, w1, dy in (("A", rd, -0.62, 0.62, 0), ("B", pale, -0.36, -0.22, -0.03), ("D", pale, 0.22, 0.36, -0.03)):
        cl = lambda x: 1.62 + 0.44 * abs(x) / 0.62
        cutout("Rb" + nm, [(w0, 3.05), (w0, cl(w0)), (0, 1.62), (w1, cl(w1)), (w1, 3.05)] if nm == "A" else [(w0, 3.05), (w0, cl(w0) + 0.0), (w1, cl(w1)), (w1, 3.05)], 0.03, m, STAND, at=(0, y + dy, 0), r=0.008)
    board("Bar", (1.42, 0.24, 0.12), go, R=STAND, at=(0, -0.02, 3.08), grain=0.0, r=0.04)
    for s in (-1, 1):
        ball("Bl%d" % s, (s * 0.76, -0.02, 3.08), 0.12, go, 18)
    room((-1.8, 0, 0), (1.8, 0, 0), (0, 0, -2.0), (0, 0, 3.4))

    def draw(B):
        for g in (-60, -30, 0, 30, 150, 180, 210, 240, 270):
            u = A(np.cos(np.radians(g)), 0, np.sin(np.radians(g)))
            pen(B, [C + u * 1.50, C + u * 1.62, C + u * 1.76], (8, 8, 1))
    return marks(draw)
