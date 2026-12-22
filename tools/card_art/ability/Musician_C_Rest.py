# -*- coding: utf-8 -*-
"""온쉼표 — 뚜껑을 닫은 바이올린 가방. 오늘은 쉰다"""
import numpy as np
from lib import ball, mat, spline, tube
from props import red, look, cutout, board, strip, A, brass, rot


def build():
    look(el=30, side=0.67, fill=0.90)
    ca = mat("Case", 0.30, 0.6, 0.05, axis=(0.8, 0.4, 0.35), sep=0.95, crease=False)
    br = brass("Br", 0.85, sep=0.8)
    lea = mat("Lea", 0.55, 0.6, hd=True, sep=0.8)
    rd = red()
    half = spline([(-2.35, 0.0, 0), (-2.28, 0.46, 0), (-1.90, 0.80, 0), (-1.35, 0.86, 0), (-0.82, 0.66, 0), (-0.45, 0.58, 0), (-0.02, 0.62, 0), (0.42, 0.54, 0), (0.85, 0.40, 0), (1.55, 0.34, 0), (2.10, 0.33, 0), (2.36, 0.22, 0), (2.42, 0.0, 0)], 90)[:, :2]
    out = np.vstack([half, half[1:-1][::-1] * [1, -1]])
    Rz = rot((0, 0, 1), 20)
    cutout("Bot", out, 0.23, ca, Rz, at=(0, 0, 0.24), r=0.10)
    cutout("Lid", out, 0.20, ca, Rz, at=(0, 0, 0.72), r=0.17)
    seam = np.column_stack([out * 1.015, np.full(len(out), 0.50)]) @ Rz.T
    tube("Seam", seam, 0.040, lea, closed=True, n=10)
    P = lambda x, y, z: Rz @ A(x, y, z)
    for x, y in ((-1.60, -0.88), (1.55, -0.37)):   # 걸쇠
        board("La%g" % x, (0.22, 0.07, 0.34), br, R=Rz, at=P(x, y, 0.50), grain=0.0, r=0.02)
        ball("Lb%g" % x, P(x, y - 0.07, 0.42), 0.055, br, 12)
    tube("Hn", spline([P(-0.72, -0.72, 0.42), P(-0.68, -1.02, 0.44), P(-0.30, -1.14, 0.44), P(0.08, -1.02, 0.44), P(0.14, -0.68, 0.42)], 40), np.interp(np.linspace(0, 1, 40), [0, 0.3, 0.7, 1], [0.055, 0.095, 0.095, 0.055]), lea, n=14)
    for x, w in ((-1.05, 0.80), (0.95, 0.43)):     # 붉은 끈 둘
        pts = [P(x, -w, 0.15), P(x, -w - 0.05, 0.60), P(x, -w + 0.10, 0.93), P(x, 0, 0.97), P(x, w - 0.10, 0.93), P(x, w + 0.05, 0.60), P(x, w, 0.15)]
        strip("Sr%g" % x, pts, P(1, 0, 0), 0.12, rd, solid=0.035)
        p = [(-0.19, -0.16), (0.19, -0.16), (0.19, 0.16), (-0.19, 0.16)]
        cutout("Bk%g" % x, p, 0.03, br, Rz, at=P(x, -w * 0.45, 1.00), r=0.02, holes=([(u * 0.62, v * 0.55) for u, v in p],))
