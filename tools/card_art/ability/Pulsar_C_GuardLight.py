# -*- coding: utf-8 -*-
"""수호광 — 두꺼운 철망을 씌운 비상등. 급할 때 스스로 켜진다"""
import numpy as np
from gear import px, rays
from lib import ball, grid, lathe, mat, spline, tube
from props import A, STAND, board, iron, look, marks, red, room


def build():
    look(el=8, side=0.64, fill=0.93, violet=True)
    ir = iron("Base", 0.42, sep=0.9)
    dk = iron("Cage", 0.22, hd=True)
    gl = mat("Glass", 1.0, 0.6, axis=(0, 0, 1), sep=1.3, crease=False, glow=0.35)
    co = red("Core", hd=False, axis=(0, 0, 1))
    lathe("Base", [(0.001, 0), (1.18, 0), (1.22, 0.06), (1.22, 0.24), (1.12, 0.30), (0.92, 0.36), (0.88, 0.60), (0.98, 0.64), (0.98, 0.80), (0.86, 0.84), (0.001, 0.84)], ir, n=130)
    for g in range(0, 360, 60):
        a = np.radians(g + 30)
        ball("Bt%d" % g, A(1.05 * np.cos(a), 1.05 * np.sin(a), 0.33), 0.085, dk, n=12)
    lathe("Gl", [(0.74, 0.84), (0.76, 1.6), (0.72, 2.05), (0.54, 2.40), (0.26, 2.58), (0.001, 2.62)], gl, n=110, smooth_prof=60)
    q = spline([(0.92, 0, 0.80), (0.93, 0, 1.6), (0.90, 0, 2.10), (0.68, 0, 2.55), (0.32, 0, 2.80), (0.0, 0, 2.85)], 60)
    for k in range(8):
        a = np.radians(22.5 + 45 * k)
        tube("Cg%d" % k, np.stack([q[:, 0] * np.cos(a), q[:, 0] * np.sin(a), q[:, 2]], -1), 0.055, dk, n=10)
    a = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    for z, r in ((1.30, 0.94), (1.86, 0.935), (2.40, 0.80)):
        tube("Hp%g" % z, np.stack([r * np.cos(a), r * np.sin(a), 0 * a + z], -1), 0.050, dk, closed=True, n=10)
    ball("Top", A(0, 0, 2.88), 0.13, dk, n=16)
    lathe("Bd", [(0.975, 0.66), (1.01, 0.68), (1.01, 0.76), (0.975, 0.78)], red(), n=120)
    c = A(0, 0, 1.75)
    room(c + A(-1.95, 0, 0), c + A(1.95, 0, 0), c + A(0, 0, 1.75))

    def draw(B):
        o = px(c)[0]
        r0 = px(c + A(1.10, 0, 0))[0][0] - o[0]
        rays(B, o, [(b, 0, L) for b, L in ((0, 150), (20, 95), (40, 130), (60, 80), (120, 80), (140, 130), (160, 95), (180, 150))], r0 + 14, 13)
        rays(B, o, [(90, 0, 60), (75, 0, 42), (105, 0, 42)], r0 * 1.16, 11)
    return marks(draw)
