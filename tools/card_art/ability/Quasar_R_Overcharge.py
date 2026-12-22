# -*- coding: utf-8 -*-
"""과충전 — 바늘이 붉은 끝 눈금을 넘어선 압력계. 유리에 금이 가고 이음매가 떨린다"""
import numpy as np
from gear import px, stroke
from lib import ball, lathe, mat, rot, tube
from props import A, STAND, arcs, brass, cutout, iron, look, marks, red, shaft, basis


def build():
    look(el=6, az=-14, side=0.60, fill=0.92, ground=False)
    br = brass("Case", 0.62, axis=(0, 1, 0), sep=0.9)
    fc = mat("Face", 1.0, 0.9, axis=(0.2, 0.2, 1), sep=1.2, crease=False)
    ink = mat("Ink", 0.02, 1.0, axis=(0, 1, 0), line=0.6, crease=False)
    dk = iron("Pipe", 0.34)
    C = A(0, 0, 1.0)
    R = basis(A(0, -1, 0), A(1, 0, 0))
    lathe("Case", [(0.001, -0.42), (1.20, -0.42), (1.32, -0.34), (1.34, 0.10), (1.46, 0.14), (1.48, 0.24), (1.40, 0.31), (1.28, 0.28), (1.24, 0.14)], br, n=170, at=C, R=R)
    lathe("Face", [(0.001, 0.13), (1.26, 0.13)], fc, n=130, at=C, R=R)
    for k in range(8):
        a = np.radians(22.5 + 45 * k)
        ball("Sc%d" % k, C + R @ A(1.38 * np.cos(a), 1.38 * np.sin(a), 0.30), 0.065, dk, n=12)
    P = lambda r, g, d=0.15: C + R @ A(r * np.cos(np.radians(g)), r * np.sin(np.radians(g)), d)
    # 눈금: 왼쪽 아래(230)에서 오른쪽 아래(-50)까지, 마지막 다섯째는 붉은 띠
    sgn = 1 if (R @ A(0, 1, 0))[2] > 0 else -1
    for i in range(21):
        g = sgn * (230 - 14 * i)
        r0 = 0.86 if i % 5 == 0 else 0.98
        tube("Tk%d" % i, np.array([P(r0, g), P(1.10, g)]), 0.026 if i % 5 == 0 else 0.015, ink, n=6)
    g = np.linspace(20, -50, 40)
    arc = np.concatenate([np.stack([1.10 * np.cos(np.radians(g)), sgn * 1.10 * np.sin(np.radians(g))], -1), np.stack([0.90 * np.cos(np.radians(g[::-1])), sgn * 0.90 * np.sin(np.radians(g[::-1]))], -1)])
    cutout("Zone", arc, 0.012, red("Zone", hd=False, axis=(0.3, 0.2, 1)), R, C + R @ A(0, 0, 0.145), r=0.004, vox=0.010)
    n = np.radians(sgn * -66)                      # 끝 눈금을 넘어간 바늘
    u, v = A(np.cos(n), np.sin(n)), A(-np.sin(n), np.cos(n))
    cutout("Needle", [u * -0.34 - v * 0.07, u * -0.34 + v * 0.07, u * 0.10 + v * 0.085, u * 1.02, u * 0.10 - v * 0.085], 0.018, ink, R, C + R @ A(0, 0, 0.20), r=0.006, vox=0.009)
    lathe("Hub", [(0.17, 0.18), (0.17, 0.26), (0.10, 0.30), (0.001, 0.30)], br, n=50, at=C, R=R)
    shaft("Nip", [(0.16, 0.36), (0.16, 0.50), (0.001, 0.50)], dk, at=(0, 0.12, -0.92))
    lathe("Nut", [(0.34, -0.62), (0.34, -0.36), (0.001, -0.36)], br, n=6, at=(0, 0.12, 0), smooth=False)
    shaft("Pipe", [(0.20, -1.35), (0.20, -0.60), (0.001, -0.60)], dk, at=(0, 0.12, 0), smooth=0)
    lathe("Coll", [(0.30, -1.35), (0.34, -1.30), (0.34, -1.18), (0.28, -1.12)], br, n=60, at=(0, 0.12, 0))

    def draw(B):
        arcs(B, C, A(1, 0, 0), A(0, 0, 1), [(1.68, 20, 62, 10), (1.68, 118, 160, 10), (1.90, 28, 54, 7), (1.90, 126, 152, 7), (1.68, -38, -8, 8), (1.68, 188, 218, 8)])

    def over(O):                                   # 유리의 금: 왼쪽 위에서 갈라진다(손 자리)
        for q, w in (([(1.22, 128), (0.86, 122), (0.70, 135), (0.36, 118)], (13, 9, 7, 3)), ([(0.86, 122), (0.74, 98), (0.52, 90)], (8, 6, 2)), ([(0.70, 135), (0.74, 158), (0.98, 168)], (7, 5, 2)), ([(1.24, 142), (1.0, 146)], (9, 2))):
            stroke(O, px(np.array([P(r, sgn * a, 0.24) for r, a in q])), w)
    return marks(draw, over)
