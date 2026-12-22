# -*- coding: utf-8 -*-
"""혼신의 도발 — 밤을 새워 타는 쇠바구니 화톳불(가가리비). 장작이 가득하고 불길이 높다"""
import numpy as np
from bloom import tongue
from lib import mat, spline, tube
from props import A, hoop, iron, look, marks, pen, room, red, rope, wood


def build():
    look(el=12, side=0.66, fill=0.93)
    ir = iron("Iron", 0.26, axis=(0, 0, 1))
    fl = mat("Fl", 1.0, 1.0, hatch=False, glow=2.0, line=1.5)
    log = wood("Log", 0.40, hd=True)
    end = wood("End", 0.85, axis=(0, 0, 1))
    pole = wood("Pole", 0.46, hd=True)
    T = A(0, 0, 1.15)
    for i, a in enumerate((215, 325, 90)):        # 세 다리: 위에서 묶이고 바구니를 떠받친다
        g = np.radians(a)
        d = A(np.cos(g), np.sin(g), 0)
        tube("Pole%d" % i, np.linspace(d * 1.15, T - d * 0.42 + A(0, 0, 0.42), 30), 0.085, pole, n=16)
    t = np.linspace(0, 2 * np.pi * 3, 160)
    rope("Lash", np.stack([0.26 * np.cos(t), 0.26 * np.sin(t), 0.80 + 0.14 * t / t[-1]], -1), 0.055, red())
    Z = 1.28
    prof = spline([(0.30, 0, 0), (0.62, 0.22, 0), (0.82, 0.55, 0), (0.95, 0.98, 0)], 30)[:, :2]
    for i in range(10):
        a = 2 * np.pi * (i + 0.5) / 10
        tube("Rib%d" % i, np.stack([prof[:, 0] * np.cos(a), prof[:, 0] * np.sin(a), Z + prof[:, 1]], -1), 0.042, ir, n=10)
    for z, r in ((0.0, 0.31), (0.42, 0.75), (0.98, 0.96)):
        hoop("H%g" % z, A(0, 0, Z + z), np.eye(3), r, 0.052, ir)
    for i, (p, q) in enumerate(((A(-0.75, -0.25, 0.50), A(0.70, -0.40, 0.82)), (A(-0.55, 0.3, 0.9), A(0.75, -0.1, 0.55)), (A(-0.95, -0.2, 1.15), A(0.35, -0.55, 0.72)), (A(0.95, 0.1, 1.2), A(-0.2, -0.5, 0.95)))):
        p, q = p + A(0, 0, Z), q + A(0, 0, Z)
        tube("Log%d" % i, np.linspace(p, q, 12), 0.13, log, n=16)
    for i, (x, y, w, h, b) in enumerate(((0.0, -0.10, 0.56, 2.15, 0.22), (-0.45, -0.25, 0.42, 1.55, -0.26), (0.48, -0.25, 0.42, 1.70, 0.10), (-0.16, -0.50, 0.26, 1.0, 0.16), (0.24, -0.52, 0.24, 0.85, -0.12), (-0.78, 0.0, 0.26, 0.95, -0.10), (0.80, 0.0, 0.26, 1.0, 0.16))):
        z = Z + 0.85
        tongue("Fl%d" % i, [(x, y, z), (x - b * 0.8, y, z + h * 0.38), (x + b * 0.7, y, z + h * 0.72), (x + b * 0.5, y, z + h)], [0.10, w, w * 0.62, 0.004], fl)

    inner = mat("Core", 0.55, 1.0, hd=True, sep=0.9, line=0.8, crease=False)
    for i, (x, w, h) in enumerate(((0.05, 0.22, 1.05), (-0.42, 0.15, 0.72), (0.46, 0.16, 0.80))):
        tongue("Co%d" % i, [(x, -0.62, Z + 0.95), (x - 0.08, -0.64, Z + 0.95 + h * 0.4), (x + 0.07, -0.64, Z + 0.95 + h * 0.75), (x + 0.02, -0.64, Z + 0.95 + h)], [0.05, w, w * 0.6, 0.004], inner)
    room((0, 0, 4.35))

    def draw(B):
        for x, z, k in ((-0.85, 3.75, 0.20), (0.92, 3.85, 0.22), (-0.42, 4.15, 0.16), (0.62, 4.22, 0.14), (-1.12, 3.2, 0.14), (1.18, 3.3, 0.14)):
            pen(B, [(x, 0, z), (x + 0.05, 0, z + k * 0.5), (x - 0.02, 0, z + k)], (3, 13, 3))
    return marks(draw)
