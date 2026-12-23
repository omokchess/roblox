# -*- coding: utf-8 -*-
"""불완전한 빛 — 갓이 깨진 탁상 전등. 빛이 한쪽으로 새고 군데군데 끊긴다"""
import numpy as np
from gear import px, stroke
from lib import ball, grid, lathe, mat, spline, tube, unit
from props import A, cutout, rot, basis, brass, iron, look, marks, pen, red, room, shaft


def build():
    look(el=8, side=0.70, fill=0.94, violet=True)
    sh = mat("Shade", 0.80, 0.4, 0.3, hd=True, sep=0.95)
    inn = mat("Inner", 0.02, 0.9, hd=True, sep=0.8, crease=False)
    br = brass("Brass", 0.62)
    dk = iron("Iron", 0.28, hd=True)
    bl = mat("Bulb", 1.0, 1.0, hatch=False, glow=2.0, line=1.0)
    shaft("Base", [(0.001, 0), (0.92, 0), (0.98, 0.07), (0.92, 0.20), (0.50, 0.32), (0.22, 0.42), (0.16, 0.60), (0.001, 0.62)], br, at=(0.65, 0, 0), n=100, smooth=0)
    d = unit(A(-0.46, -0.06, -0.88))               # 갓이 보는 쪽
    R = basis(d, A(0, -1, 0.3))
    C = A(-0.35, 0, 3.0)
    neck = spline([(0.65, 0, 0.5), (0.80, 0, 1.4), (1.02, 0, 2.4), (0.75, 0, 3.35), (0.15, 0, 3.55), C - d * 0.42], 90)
    tube("Neck", neck, 0.075, dk, n=14)
    for i in range(6, 84, 6):
        tube("Nk%d" % i, neck[i:i + 2], 0.10, dk, n=12)
    t = np.linspace(0, 1, 90)[:, None]
    a = np.linspace(0, 2 * np.pi, 300, endpoint=False)[None]
    r = 0.24 + 0.98 * t ** 0.75
    z = -0.30 + 1.22 * t
    P = np.stack([r * np.cos(a), r * np.sin(a), z + 0 * a], -1)
    # 깨진 자리: 손으로 찍은 톱날 테(각도, 남은 길이)
    k = np.array([(-180, 1.01), (-62, 1.01), (-58, 0.74), (-44, 0.80), (-34, 0.56), (-20, 0.72), (-6, 0.40), (8, 0.68), (20, 0.54), (32, 0.82), (40, 0.76), (46, 1.01), (180, 1.01)])
    g = np.degrees(np.angle(np.exp(1j * (a - np.radians(-4)))))
    keep = t + 0 * a < np.interp(g, k[:, 0], k[:, 1])
    grid("Shade", P @ R.T + C, sh, cu=True, hd="u", keep=keep, solid=0.035)
    grid("In", (P * A(0.965, 0.965, 1) + A(0, 0, 0.02)) @ R.T + C, inn, cu=True, hd="u", keep=keep)
    lathe("Cap", [(0.001, -0.48), (0.20, -0.46), (0.27, -0.34), (0.27, -0.24)], br, n=50, at=C, R=R)
    lathe("Sock", [(0.15, -0.2), (0.15, 0.22), (0.001, 0.22)], br, n=40, at=C, R=R)
    ball("Bulb", C + d * 0.52, 0.33, bl, n=30)
    tube("Sw", np.array([(0.20, -0.62, 0.24), (0.20, -0.66, 0.36)]), 0.10, red("Sw"), n=16)
    for i, (x, y, g, k) in enumerate(((-1.45, -0.35, 20, 0.30), (-0.85, -0.75, 95, 0.24), (-2.0, -0.1, 160, 0.18))):   # 떨어진 갓 조각
        cutout("Sd%d" % i, [(-k, -k * 0.6), (k * 0.9, -k * 0.8), (k * 0.5, k * 0.3), (-k * 0.2, k)], 0.03, mat("Sd%d" % i, 0.45, 0.5, axis=(1, 0.2, 0), sep=0.9), rot((0, 0, 1), g), at=(x, y, 0.04), vox=0.012)
    e = C + d * 0.95
    room(e + A(-1.35, 0, -1.7), A(-2.35, 0, 1.2))

    def draw(B):                                   # 어떤 살은 길고 어떤 살은 끊겼다
        for dx, dz, w, gaps in ((-1.42, -0.62, 11, ((0.25, 0.55),)), (-1.30, -1.10, 11, ((0.25, 1.0),)), (-0.98, -1.50, 11, ((0.25, 0.42), (0.55, 0.68), (0.84, 0.92))), (-0.52, -1.75, 11, ((0.25, 0.98),)), (-0.05, -1.70, 11, ((0.25, 0.40), (0.56, 0.66)))):
            u = A(dx, 0, dz)
            for g0, g1 in gaps:
                pen(B, [e + u * g0 * 1.15, e + u * (g0 + g1) / 2 * 1.15, e + u * g1 * 1.15], (w, w, 4), 20)
    return marks(draw)
