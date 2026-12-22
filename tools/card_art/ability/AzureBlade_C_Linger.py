# -*- coding: utf-8 -*-
"""집중 유지 — 받침에 끼워 세운 나선 향. 바깥 끝이 타 들어가지만 감긴 바퀴가 아직 한참 남았다"""
import numpy as np
from lib import lathe, mat, rot, spline, tube
from props import A, STAND, brass, look, marks, pen, red, room


def build():
    look(el=13, side=0.62, fill=0.94)
    inc = mat("Incense", 0.42, 0.85, hd=True, sep=0.85, crease=False)
    br = brass("Plate", 0.72)
    R = rot((0, 0, 1), 24) @ rot((1, 0, 0), 8) @ STAND
    C = A(0, 0, 1.95)
    a = np.linspace(0.5, 2 * np.pi * 4.12, 700)
    r = 0.16 + 1.32 * (a - a[0]) / (a[-1] - a[0])
    c = np.stack([r * np.cos(a), r * np.sin(a), 0 * a], -1) @ R.T + C
    tube("Coil", c, 0.105, inc, n=14, flat=1.0)
    e = c[-1]
    d = (c[-1] - c[-4]) / np.linalg.norm(c[-1] - c[-4])
    tube("Ember", np.linspace(e, e + d * 0.17, 8), 0.112, red("Ember"), n=14)
    # 받침: 접시와 향을 문 뾰족한 다리
    lathe("Dish", [(0.001, 0.0), (0.95, 0.0), (1.20, 0.10), (1.30, 0.26), (1.24, 0.27), (1.10, 0.14), (0.90, 0.08), (0.001, 0.08)], br, n=130)
    tube("Leg", spline([A(0, 0.25, 0.06), A(0, 0.30, 0.9), A(0, 0.24, 1.6), R @ A(0.12, 0.05, -0.02) + C], 40), np.linspace(0.075, 0.04, 40), br, n=12)
    lathe("Foot", [(0.32, 0.06), (0.26, 0.14), (0.10, 0.22), (0.08, 0.30)], br, n=50, at=(0, 0.25, 0))
    room(e + A(0, 0, 1.75))

    def draw(B):
        o = e + d * 0.22
        pen(B, [o, o + A(0.12, 0, 0.32), o + A(-0.06, 0, 0.72), o + A(0.16, 0, 1.12), o + A(0.02, 0, 1.55)], (3, 12, 10, 8, 1), 80)
        pen(B, [o + A(0.14, 0, 0.12), o + A(0.27, 0, 0.45), o + A(0.10, 0, 0.82), o + A(0.30, 0, 1.2)], (1, 7, 6, 1), 60)
    return marks(draw)
