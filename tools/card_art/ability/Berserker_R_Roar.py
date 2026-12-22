# -*- coding: utf-8 -*-
"""넘치는 분노 — 꼭대기로 불길이 넘쳐 오르는 벽돌 용광로"""
import numpy as np
from bloom import tongue
from carve import box, sdf
from gear import black
from lib import mat, noise3, sstep
from props import room, pen, marks, iron, look, A, hoop


def build():
    look(el=7, side=0.60, fill=0.95)
    br = mat("Brick", 0.62, 0.9, axis=(0, 0, 1), sep=1.05)
    ink = black("In", 0.4)
    fl = mat("Fl", 1.0, 1.0, hatch=False, glow=2.0, line=1.5)
    rf = mat("Rf", 0.5, 0.8, hd=True, red=True, sep=0.85, crease=False)
    ir = iron("Band", 0.24)
    H = 2.75
    R = lambda z: np.interp(z, [0, 0.22, 0.24, 1.6, H - 0.35, H - 0.33, H], [1.42, 1.40, 1.30, 0.98, 0.74, 0.86, 0.86])

    def body(P):
        x, y, z = P.T
        d = np.maximum(np.maximum((np.hypot(x, y) - R(z)) * 0.95, z - H), -z)
        d = np.maximum(d, -np.maximum(np.hypot(x, y) - 0.56, 1.9 - z))
        arch = np.maximum(np.minimum(np.maximum(np.abs(x) - 0.40, z - 0.72), np.hypot(x, z - 0.72) - 0.40), 0.12 - z)
        return np.maximum(d, -np.maximum(arch, y + 0.35))

    def joint(V):
        a, z = np.arctan2(V[:, 0], -V[:, 1]), V[:, 2]
        row = np.floor(z / 0.20)
        b = np.abs((a / 0.42 + 0.5 * (row % 2)) % 1 - 0.5) * 0.42
        d = np.minimum(0.10 - np.abs((z / 0.20) % 1 - 0.5) * 0.20, 0.21 - b)
        return 0.028 * (1 - sstep(0.010, 0.030, d)) + 0.012 * noise3(V, 5.0, 2)
    sdf("Kiln", body, A(-1.5, -1.5, 0), A(1.5, 1.5, H + 0.05), 0.0165, br, disp=joint)
    sdf("Dk", lambda P: box(P, A(0.44, 0.03, 0.60), 0, at=(0, -0.42, 0.62)), A(-0.5, -0.5, 0), A(0.5, -0.3, 1.3), 0.02, ink)
    hoop("Bd", (0, 0, 1.62), np.eye(3), 0.985, 0.05, ir)
    for i, (x, h, b) in enumerate(((-0.20, 0.46, 0.06), (0.02, 0.62, -0.06), (0.22, 0.42, 0.06))):
        tongue("Rf%d" % i, [(x, -0.62, 0.13), (x - b, -0.64, 0.13 + h * 0.5), (x + b, -0.64, 0.13 + h)], [0.06, 0.12, 0.004], rf)
    for i, (x, y, w, h, b) in enumerate(((0.0, 0.1, 0.52, 1.85, 0.24), (-0.42, -0.15, 0.38, 1.30, -0.30), (0.46, -0.12, 0.38, 1.42, 0.16), (-0.12, -0.35, 0.28, 0.92, 0.12), (0.24, -0.38, 0.24, 0.78, -0.12), (-0.78, -0.2, 0.26, 0.72, -0.34), (0.80, -0.2, 0.26, 0.80, 0.34))):
        z = H - 0.22
        tongue("Fl%d" % i, [(x * 0.75, y, z), (x - b * 0.5, y, z + h * 0.38), (x + b * 0.7, y, z + h * 0.72), (x + b * 0.6, y, z + h)], [0.12, w, w * 0.62, 0.004], fl)
    for i, (x, h, w) in enumerate(((0.05, 1.0, 0.20), (-0.36, 0.66, 0.14), (0.40, 0.72, 0.14))):
        tongue("Co%d" % i, [(x, -0.62, H - 0.05), (x - 0.07, -0.64, H + h * 0.4), (x + 0.06, -0.64, H + h * 0.7), (x + 0.02, -0.64, H + h)], [0.05, w, w * 0.6, 0.004], rf)

    room((0, 0, 5.0))

    def draw(B):
        for x, z, k in ((-1.05, 3.75, 0.22), (1.12, 3.95, 0.22), (-0.66, 4.05, 0.16), (0.72, 4.18, 0.15), (-1.30, 3.15, 0.15), (1.38, 3.25, 0.15)):
            pen(B, [(x, 0, z), (x + 0.05, 0, z + k * 0.5), (x - 0.02, 0, z + k)], (3, 14, 3))
    return marks(draw)
