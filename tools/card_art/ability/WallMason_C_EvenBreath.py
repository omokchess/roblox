# -*- coding: utf-8 -*-
"""고른 숨 — 돌 위에 얹은 긴 수평자. 물방울이 두 금 한가운데 멎었다"""
from workshop import *


def build():
    look(el=20, az=-16, side=0.71, fill=0.80)
    oak, br = wood("Oak", 0.52, axis=(0.1, 0.4, 1)), brass("Br", 0.78, axis=(1, 0, 0))
    st = stone(tone=0.90)
    gl = mat("Gl", 1.0, 0.3, hatch=False, crease=False)
    block("Bs", (0, 0, 0.36), (2.5, 1.15, 0.72), st, 6, margin=0.10)
    C = A(0, -0.04, 0.72 + 0.27)
    # 몸: 가운데 위가 파여 유리관이 보인다. 양 끝 놋 마구리
    def f(P):
        d = box(P, A(1.95, 0.24, 0.27), 0.02)
        w = np.maximum(np.abs(P[:, 0]) - 0.66, np.maximum(np.abs(P[:, 2] - 0.02) - 0.145, P[:, 1] + 0.09))     # 앞면 창
        return np.maximum(d, -w)
    g = lambda V: 0.012 * np.abs(noise3(V * A(0.8, 6, 6), 1, 3)) ** 0.6
    sdf("Bd", f, A(-2.0, -0.3, -0.32), A(2.0, 0.3, 0.32), 0.014, oak, disp=g, at=C)
    for s in (-1, 1):
        board("Cp%d" % s, (0.24, 0.53, 0.59), br, at=C + A(s * 1.86, 0, 0), grain=0)
        cutout("Hl%d" % s, oval((0, 0), 0.115, n=40), 0.012, black("Hl%d" % s), STAND, C + A(s * 1.28, -0.245, 0), r=0.003, vox=0.008)
        hoop("Hr%d" % s, C + A(s * 1.28, -0.25, 0), STAND, 0.135, 0.025, br, 40)
    for a, b in (((-0.70, -0.18), (0.70, -0.18)), ((0.70, -0.18), (0.70, 0.20)), ((0.70, 0.20), (-0.70, 0.20)), ((-0.70, 0.20), (-0.70, -0.18))):
        tube("Fr%g%g" % a, np.array([C + A(a[0], -0.25, a[1]), C + A(b[0], -0.25, b[1])]), 0.032, br, n=8)
    X = toward(A(1, 0, 0), A(0, 0, 1))
    lathe("Tb", [(0.001, -0.64), (0.13, -0.62), (0.135, 0), (0.13, 0.62), (0.001, 0.64)], mat("Lq", 0.62, 0.3, axis=(0, 0.3, 1), sep=0.9, crease=False), n=50, at=C + A(0, -0.17, 0.015), R=X)
    ball("Bb", C + A(0, -0.255, 0.055), 0.19, gl, 24, sq=(1, 0.4, 0.42))
    for s in (-1, 1):
        hoop("Mk%d" % s, C + A(s * 0.25, -0.17, 0.015), X, 0.142, 0.020, red("Mk%d" % s), 40)

    def draw(B):
        pen(B, [A(-1.75, 0, 1.62), A(-0.35, 0, 1.62)], (1, 7, 7), 10)
        pen(B, [A(0.35, 0, 1.62), A(1.75, 0, 1.62)], (7, 7, 1), 10)
        pen(B, [A(0, 0, 1.52), A(0, 0, 1.72)], (7, 7), 6)
    room((0, 0, 1.75))
    return marks(draw)
