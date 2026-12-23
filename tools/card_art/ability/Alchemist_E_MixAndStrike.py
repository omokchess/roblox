# -*- coding: utf-8 -*-
"""때리면서 섞기 — 젓개를 내리찧는 나무 교반통. 찧는 것이 곧 섞는 것이라 뚜껑 위로 튄다"""
import numpy as np
from lib import ball, lathe, mat, tube
from props import A, board, iron, look, marks, pen, red, room, wood


def build():
    look(el=13, az=-8, side=0.60, fill=0.94)
    fe = iron("Hoop", 0.24)
    oak2 = wood("Lid", 0.46, axis=(0, 0, 1))
    st = wood("Staff", 0.66, axis=(0, 0, 1))
    # 통: 널을 둥글게 세운 고깔(위가 좁다)
    n = 14
    a = np.linspace(0, 2 * np.pi, 420, endpoint=False)
    for i in range(n):
        m = wood("St%d" % i, 0.42 + 0.10 * ((i * 5) % 3), axis=(0.0, 0.15, 1), sep=0.95)
        w = np.linspace(2 * np.pi * i / n + 0.012, 2 * np.pi * (i + 1) / n - 0.012, 14)
        z = np.linspace(0, 2.35, 24)[:, None]
        r = 1.02 - 0.32 * z / 2.35
        P = np.stack([r * np.cos(w), r * np.sin(w), z + 0 * w], -1)
        from lib import grid
        grid("Sv%d" % i, P, m, solid=0.07)
    rz = lambda z: 1.02 - 0.32 * z / 2.35
    for z in (0.22, 0.42, 1.95):
        lathe("Hp%g" % z, [(rz(z - 0.07) + 0.005, z - 0.07), (rz(z - 0.07) + 0.045, z - 0.07), (rz(z + 0.07) + 0.045, z + 0.07), (rz(z + 0.07) + 0.005, z + 0.07)], red("Rh") if z == 1.95 else fe, n=120)
    lathe("Lid", [(0.12, 2.30), (0.80, 2.30), (0.83, 2.36), (0.80, 2.44), (0.34, 2.46), (0.30, 2.62), (0.20, 2.64), (0.12, 2.62)], oak2, n=110)
    tube("Staff", np.linspace(A(0, 0, 2.2), A(0, 0, 4.75), 30), 0.088, st, n=20)
    tube("Bar", np.linspace(A(-0.52, 0, 4.52), A(0.52, 0, 4.52), 30), np.interp(np.linspace(0, 1, 30), [0, 0.1, 0.5, 0.9, 1], [0.08, 0.11, 0.09, 0.11, 0.08]), st, n=18)
    dr = mat("Drop", 0.98, 0.2, axis=(0, 0, 1), sep=1.2)
    for i, (x, z, r) in enumerate(((-0.52, 3.05, 0.085), (-0.86, 3.30, 0.065), (0.55, 3.10, 0.08), (0.92, 3.22, 0.06), (0.36, 3.45, 0.055), (-0.34, 3.50, 0.05))):
        ball("Dp%d" % i, A(x, -0.2, z), r, dr, 14)
    room(A(-1.35, 0, 3), A(1.35, 0, 3), A(0, 0, 4.9))

    def draw(B):
        for s in (-1, 1):
            for x, z0, z1, w in ((0.72, 4.05, 4.70, 9), (0.88, 4.20, 4.60, 7)):                      # 내리찧는 결
                pen(B, [A(s * x, 0, z1), A(s * x, 0, (z0 + z1) / 2), A(s * x, 0, z0)], (1, w, 2))
            for x0, x1, z1, w in ((0.42, 0.72, 2.95, 8), (0.62, 1.12, 2.90, 9), (0.80, 1.30, 2.66, 7)):  # 튀는 결
                pen(B, [A(s * x0, 0, 2.55), A(s * (x0 + x1) / 2, 0, 2.55 + (z1 - 2.55) * 0.75), A(s * x1, 0, z1)], (2, w, 1))
    return marks(draw)
