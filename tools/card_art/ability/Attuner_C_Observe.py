# -*- coding: utf-8 -*-
"""관측 — 모서리에서 추를 드리워 별의 높이를 읽는 나무 사분의"""
import numpy as np
from lib import ball, lathe, mat, rot, tube
from props import A, STAND, brass, cutout, look, marks, arcs, red, wood, board
from gear import px
from stars import pen_star


def build():
    look(el=5, az=-8, side=0.68, fill=0.94, ground=False)
    oak = mat("Board", 0.24, 0.7, axis=(0.9, 0.2, 0.6), sep=0.85)
    lt = mat("Band", 1.0, 0.9, axis=(0.3, 0.2, 1), sep=1.3, crease=False)
    br = brass("Sight", 0.55)
    ink = mat("Ink", 0.02, 1.0, hatch=False, line=0.4)
    t = 24                                         # 별을 겨눠 기운 각
    M = STAND @ rot((0, 0, 1), t)
    O = A(-0.85, 0, 1.2)                           # 추가 달린 모서리(국소 0,0) — 판은 오른쪽 아래로 펼친다
    P = lambda x, y, z=0.0: O + M @ A(x, y, z)
    R = 2.75
    from stars import flat_star
    flat_star("Em", P(0.85, -0.85, 0.09), 0.50, lt, M, half=0.03)
    k = np.radians(np.linspace(-1, -89, 50))       # 눈금이 앉는 밝은 띠
    cutout("Band", [(2.68 * np.cos(a), 2.68 * np.sin(a)) for a in k[::-1]] + [(1.98 * np.cos(a), 1.98 * np.sin(a)) for a in k], 0.02, lt, M, at=P(0, 0, 0.09), vox=0.014)
    g = np.radians(np.linspace(0, -90, 50))
    cutout("Board", [(-0.16, 0.16)] + [(R * np.cos(a) + (0.16 if k == 0 else 0) * 0, R * np.sin(a)) for k, a in enumerate(g)] + [(-0.16, -R)], 0.09, oak, M, at=O, vox=0.016)
    for r, w in ((2.62, 0.018), (2.36, 0.014), (2.02, 0.014)):
        tube("Ac%g" % r, np.array([P(r * np.cos(a), r * np.sin(a), 0.115) for a in np.radians(np.linspace(-3, -87, 60))]), w, ink, n=6)
    for i in range(19):
        a = np.radians(-3 - 84 * i / 18)
        r0 = 2.04 if i % 3 == 0 else 2.38
        tube("Tk%d" % i, np.array([P(r0 * np.cos(a), r0 * np.sin(a), 0.115), P(2.60 * np.cos(a), 2.60 * np.sin(a), 0.115)]), 0.013, ink, n=6)
    for x in (0.35, 2.35):                         # 윗변의 가늠쇠 둘
        board("Sg%g" % x, (0.12, 0.34, 0.22), br, M, at=P(x, 0.20, 0), grain=0)
        ball("Sh%g" % x, P(x, 0.26, 0.11), 0.05, ink, n=10)
    lathe("Pin", [(0.09, 0.08), (0.09, 0.16), (0.001, 0.19)], br, n=30, at=O, R=M)
    q = O + A(0, -0.17, 0)
    tube("Line", np.array([q, q + A(0, 0, -1.6), q + A(0, 0, -3.0)]), 0.040, red(), n=8)
    lathe("Bob", [(0.001, -0.62), (0.05, -0.50), (0.24, -0.16), (0.22, -0.04), (0.09, 0.02), (0.07, 0.12), (0.001, 0.13)], br, n=50, at=q + A(0, 0, -3.05))
