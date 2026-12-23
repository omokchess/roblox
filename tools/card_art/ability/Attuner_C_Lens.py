# -*- coding: utf-8 -*-
"""중력 렌즈 — 받침에 세운 둥근 렌즈. 별빛이 그 둘레에서 꺾여 뒤의 별 하나에 모인다"""
import numpy as np
from lib import lathe, mat, unit
from props import A, basis, brass, look, marks, pen, red, room, shaft
from stars import pen_star


def build():
    look(el=9, side=0.74, fill=0.93)
    br = brass("Rim", 0.55, axis=(1, 0.2, 0.1))
    gl = mat("Glass", 0.96, 0.25, 0.1, axis=(1, 0.3, 0.2), sep=1.15, crease=False)
    n = unit(A(0.52, -0.85, 0))
    R = basis(n, A(0, 0, 1))
    C = A(0, 0, 2.05)
    lathe("Glass", [(0.001, 0.26), (0.5, 0.22), (0.95, 0.06), (0.95, -0.06), (0.5, -0.22), (0.001, -0.26)], gl, n=120, at=C, R=R, smooth_prof=50)
    lathe("Rim", [(0.92, -0.13), (1.06, -0.13), (1.10, 0), (1.06, 0.13), (0.92, 0.13), (0.92, -0.13)], br, n=140, at=C, R=R, smooth=False)
    lathe("Rb", [(1.09, -0.045), (1.125, 0), (1.09, 0.045)], red(), n=140, at=C, R=R)
    shaft("St", [(0.001, 0), (0.72, 0), (0.76, 0.07), (0.62, 0.17), (0.22, 0.27), (0.12, 0.45), (0.10, 0.72), (0.17, 0.80), (0.17, 0.92), (0.001, 0.98)], br, n=80, smooth=0)
    S, F = A(-2.35, 0, 2.05), A(2.25, 0, 2.05)
    room(S + A(-0.22, 0, 0), F + A(0.45, 0, 0), C + A(0, 0, 1.72), C - A(0, 0, 1.72))

    def draw(B):                                   # 나란히 오던 빛이 렌즈 둘레에서 꺾여 한 점으로(눈꼴이 되지 않게 왼쪽은 곧게)
        for h, w in ((1.30, 13), (1.62, 9)):
            for s in (-1, 1):
                z = 2.05 + s * h
                pen(B, [A(-2.45, 0, z), A(-1.4, 0, z), A(-0.55, 0, z)], (2, w, w))
                pen(B, [A(-0.55, 0, z), A(0.0, 0, z - s * 0.05), A(0.45, 0, z - s * 0.24), A(1.35, 0, 2.05 + s * h * 0.48), F + A(-0.12, 0, s * 0.05)], (w, w, w, w, w * 0.6), 60)
        pen_star(B, F, 84, 11)
    return marks(draw)
