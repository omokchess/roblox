# -*- coding: utf-8 -*-
"""4분 강조 — 붉은 리본을 단 탬버린. 한 번 치면 모두가 박을 느낀다"""
import numpy as np
from gear import black
from lib import ball, lathe, mat
from props import marks, arcs, red, look, board, strip, bow, basis, A, brass, wood, unit


def build():
    look(el=14, side=0.62, fill=0.93)
    oak = wood("Rim", 0.60, axis=(0, 0, 1), hd=True, sep=0.95)
    skin = mat("Skin", 0.98, 0.8, axis=(0.3, 0.2, 1), sep=1.2, crease=False)
    ji = brass("Ji", 0.82, axis=(0.3, 1, 0.3), sep=0.85)
    ink = black("Slot", 0.5)
    rd = red()
    d = unit(A(-0.85, -1, 0.30))
    R = basis(d, A(0, 0, 1))                       # 국소 z 가죽 쪽, x 위
    C = A(0, 0, 1.62)
    r = 1.45
    P = lambda a, q, z: C + R @ A(q * np.cos(a), q * np.sin(a), z)
    lathe("Rim", [(r - 0.10, -0.32), (r, -0.32), (r + 0.02, 0.30), (r - 0.04, 0.34), (r - 0.10, 0.32), (r - 0.10, -0.32)], oak, n=170, at=C, R=R)
    lathe("Skin", [(r - 0.02, 0.33), (r - 0.10, 0.36), (0.001, 0.35)], skin, n=150, at=C, R=R)
    for i in range(18):                            # 가죽을 문 놋쇠 못
        ball("Nl%d" % i, P(2 * np.pi * (i + 0.5) / 18, r + 0.01, 0.26), 0.045, ji, 10)
    for i in range(7):                             # 징글: 홈마다 두 닢
        a = 2 * np.pi * i / 7 + 0.35
        t = R @ A(-np.sin(a), np.cos(a), 0)
        n = R @ A(np.cos(a), np.sin(a), 0)
        board("Sl%d" % i, (0.56, 0.20, 0.03), ink, R=np.stack([t, d, np.cross(t, d)], 1), at=P(a, r + 0.012, -0.06), grain=0.0)
        for s in (-1, 1):
            lathe("Ji%d%d" % (i, s), [(0.001, 0.05), (0.08, 0.045), (0.12, 0.01), (0.25, -0.01), (0.25, -0.03)], ji, n=50, at=P(a, r + 0.10, -0.06 + s * 0.055), R=basis(d * s, n))
    p = P(np.radians(205), r + 0.05, 0.0)
    for i, (x, z) in enumerate(((0.35, -1.0), (0.80, -0.75), (0.02, -1.15))):
        strip("Rb%d" % i, [p, p + A(x * 0.3 + 0.08, -0.12, z * 0.35), p + A(x * 0.6 - 0.06, -0.10, z * 0.7), p + A(x, -0.14, z)], (1, -0.2, 0.3), [0.06, 0.10, 0.10, 0.10], rd, solid=0.02, fork=0.11) if p[2] + z > 0.05 else None
    bow("Bw", p + A(0, -0.10, 0), 0.62, rd, tails=((-0.5, -0.65), (0.5, -0.60)))

    def draw(B):
        arcs(B, C, R[:, 1], R[:, 0], [(1.85, 20, 52, 9), (2.08, 26, 46, 7), (1.85, 128, 160, 9), (2.08, 134, 154, 7)])

    def over(O):
        arcs(O, C + d * 0.36, R[:, 1], R[:, 0], [(0.30, 0, 350, 7), (0.58, 20, 150, 6), (0.58, 200, 320, 6)])
    return marks(draw, over)
