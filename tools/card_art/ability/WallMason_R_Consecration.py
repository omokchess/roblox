# -*- coding: utf-8 -*-
"""성별 — 별과 보석을 박은 높은 잔, 갓 축성되어 둘레로 번지는 빛살"""
from workshop import *


def build():
    look(el=9, side=0.68, fill=0.95)
    br, b2 = brass("Br", 0.82, crease=False), brass("B2", 0.42)
    prof = [(0.001, 0.0), (0.86, 0.0), (0.90, 0.06), (0.84, 0.13), (0.58, 0.20), (0.30, 0.34), (0.17, 0.52), (0.14, 0.72)]
    lathe("Ft", spline(np.array([(r, z, 0) for r, z in prof]), 70)[:, :2], br, n=130)
    ball("Kn", (0, 0, 0.92), 0.27, b2, 24, sq=(1, 1, 0.78))
    for i in range(8):
        g = np.radians(-90 + 45 * i)
        ball("Kg%d" % i, (0.265 * np.cos(g), 0.265 * np.sin(g), 0.92), 0.075, red("Kg%d" % i, hd=False, axis=(1, 0, 0)) if i % 2 == 0 else br, 12)
    lathe("St", [(0.14, 1.08), (0.13, 1.20), (0.22, 1.32)], br, n=60)
    cup = [(0.001, 1.26), (0.34, 1.30), (0.62, 1.48), (0.76, 1.80), (0.78, 2.15), (0.84, 2.45), (0.86, 2.47), (0.80, 2.47), (0.72, 2.12), (0.66, 1.8), (0.001, 1.6)]
    lathe("Cp", cup, br, n=150)
    lathe("Bd", [(0.775, 1.90), (0.80, 1.92), (0.80, 2.18), (0.79, 2.20)], b2, n=150)
    for i in range(12):
        g = np.radians(-90 + 30 * i)
        e = A(np.cos(g), np.sin(g), 0)
        flat_star("S%d" % i, e * 0.81 + A(0, 0, 2.05), 0.10, mat("S%d" % i, 0.98, 0.4, hatch=False, glow=0.4, line=0.6), np.stack([A(-np.sin(g), np.cos(g), 0), A(0, 0, 1), e], 1), half=0.015) if i % 2 == 0 else ball("S%d" % i, e * 0.81 + A(0, 0, 2.05), 0.05, br, 10)
    # 잔 아랫배를 감싼 잎
    for i in range(9):
        g = np.radians(-90 + 40 * i)
        e = A(np.cos(g), np.sin(g), 0)
        sheet_ = [e * 0.30 + A(0, 0, 1.26), e * 0.68 + A(0, 0, 1.46), e * 0.80 + A(0, 0, 1.72), e * 0.86 + A(0, 0, 1.86)]
        strip("Lf%d" % i, sheet_, (-np.sin(g), np.cos(g), 0), [0.05, 0.15, 0.11, 0.01], b2, n=40, solid=0.02)
    c = A(0, 0, 2.05)

    def draw(B):
        for i, a in enumerate(np.arange(-20, 201, 20)):
            u = A(np.cos(np.radians(a)), 0, np.sin(np.radians(a)))
            long = i % 2 == 0
            pen(B, [c + u * 1.14, c + u * (1.72 if long else 1.42)], (11, 1) if long else (8, 1), 8)
    room(c + A(-1.75, 0, 0), c + A(1.75, 0, 0), c + A(0, 0, 1.75))
    return marks(draw)
