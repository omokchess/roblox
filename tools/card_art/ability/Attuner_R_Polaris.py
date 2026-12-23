# -*- coding: utf-8 -*-
"""북극성 — 움직이지 않는 별의 높이를 재는 육분의. 가운데 팔이 눈금 활 위에 멎어 있다"""
import numpy as np
from gear import px
from lib import lathe, mat, tube, unit
from props import A, STAND, basis, board, brass, cutout, iron, look, marks, plate, red, shaft
from stars import pen_star


def build():
    look(el=5, az=-10, side=0.70, fill=0.95, ground=False)
    br = brass("Frame", 0.66, axis=(0.3, 0.2, 1), sep=0.85)
    lt = brass("Arc", 0.92, axis=(0.3, 0.2, 1), sep=0.95)
    ir = iron("Dark", 0.24, axis=(0.3, 0.2, 1))
    gl = mat("Mirror", 0.98, 0.3, axis=(0.3, 0.2, 1), sep=1.2)
    O = A(0, 0, 3.0)
    D = lambda g, r, y=0.0: O + A(np.sin(np.radians(g)) * r, y, -np.cos(np.radians(g)) * r)
    g = np.linspace(-38, 38, 50)
    ring = lambda r0, r1: [(np.sin(np.radians(t)) * r1, -np.cos(np.radians(t)) * r1) for t in g] + [(np.sin(np.radians(t)) * r0, -np.cos(np.radians(t)) * r0) for t in g[::-1]]
    cutout("Limb", ring(2.62, 3.02), 0.07, lt, STAND, at=O, r=0.02, vox=0.017)
    for i in range(25):
        t = -36 + 3 * i
        tube("Tk%d" % i, np.array([D(t, 2.84 if i % 4 else 2.74, -0.08), D(t, 2.98, -0.08)]), 0.020 if i % 4 == 0 else 0.012, ir, n=6)
    for s in (-1, 1):
        plate("Sd%d" % s, [(0, 0), (np.sin(np.radians(s * 36)) * 2.7, -np.cos(np.radians(36)) * 2.7)], [0.10, 0.09], 0.07, br, at=O)
    plate("Cross", [(np.sin(np.radians(-36)) * 1.5, -np.cos(np.radians(36)) * 1.5), (np.sin(np.radians(36)) * 1.5, -np.cos(np.radians(36)) * 1.5)], [0.08, 0.08], 0.06, br, at=O)
    plate("Cross2", [(0, -1.22), (np.sin(np.radians(-20)) * 2.7, -np.cos(np.radians(20)) * 2.7)], [0.06, 0.06], 0.05, br, at=O)
    # 붉은 팔(지표간)
    e = 13
    plate("Arm", [(0, 0.25), (np.sin(np.radians(e)) * 3.15, -np.cos(np.radians(e)) * 3.15)], [0.13, 0.085, 0.10], 0.05, red("Arm", hd=False, axis=(0.3, 0.2, 1)), at=O + A(0, -0.16, 0))
    board("Clamp", (0.42, 0.34, 0.14), ir, STAND, at=D(e, 2.92, -0.22), grain=0)
    shaft("Pin", [(0.24, -0.1), (0.24, 0.26), (0.14, 0.34), (0.001, 0.35)], br, at=O, R=basis(A(0, -1, 0), A(1, 0, 0)), smooth=0)
    W = basis(unit(A(-0.7, -0.6, 0.1)), A(0.5, -0.7, 0))
    board("Mf", (0.52, 0.56, 0.10), ir, W, at=O + A(0.0, -0.42, 0.26), grain=0)
    board("Mir", (0.36, 0.40, 0.06), gl, W, at=O + A(0.0, -0.42, 0.26) + W[:, 2] * 0.05, grain=0)
    # 옆으로 문 작은 망원경
    d = unit(A(1, 0, 0.0))
    T = basis(d, A(0, 0, 1))
    c = D(-26, 1.55, -0.34)
    for nm, p, m in (("Tb", [(0.15, -0.95), (0.17, 0.75), (0.21, 0.80), (0.21, 1.05), (0.17, 1.07), (0.001, 1.07)], br), ("Ey", [(0.001, -1.25), (0.16, -1.25), (0.19, -1.18), (0.12, -1.05), (0.12, -0.92)], ir), ("Bd", [(0.17, -0.1), (0.21, -0.08), (0.21, 0.12), (0.17, 0.14)], ir)):
        lathe(nm, p, m, n=60, at=c, R=T)
    from props import room
    room(A(1.75, 0, 3.6), A(1.75, 0, 2.7))
    return marks(lambda B: pen_star(B, A(1.35, 0, 3.05), 95, 10))
