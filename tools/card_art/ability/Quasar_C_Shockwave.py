# -*- coding: utf-8 -*-
"""충격파 — 울림을 종이 원통에 받아 적는 지진계. 바늘이 큰 봉우리를 막 그었다"""
import numpy as np
from gear import px, stroke
from lib import ball, lathe, mat, spline, tube, unit
from props import A, basis, board, brass, iron, look, marks, red, shaft, wood


def build():
    look(el=16, az=-10, side=0.69, fill=0.82)
    oak = wood("Base", 0.40, axis=(0.1, 1, 0.3))
    pap = mat("Drum", 1.0, 0.9, axis=(1, 0, 0), sep=1.15, crease=False)
    br = brass("Brass", 0.66)
    ir = iron("Iron", 0.32)
    st = mat("Arm", 0.55, 0.35, 0.7, hd=True, sep=0.75)
    board("Base", (4.4, 1.9, 0.28), oak, at=(0, 0, 0.14), seed=5)
    X = basis(A(1, 0, 0), A(0, 0, 1))
    C, r, w = A(-0.42, 0.05, 1.42), 0.92, 1.30
    lathe("Drum", [(r, -w), (r, w)], pap, n=140, at=C, R=X)
    for s in (-1, 1):
        lathe("Cap%d" % s, [(0.001, s * (w + 0.05)), (r + 0.05, s * (w + 0.05)), (r + 0.06, s * w), (r, s * (w - 0.03))], br, n=130, at=C, R=X)
        shaft("Post%d" % s, [(0.24, 0.26), (0.20, 0.36), (0.10, 0.48), (0.09, 1.30), (0.17, 1.42), (0.13, 1.56), (0.001, 1.60)], ir, at=(C[0] + s * (w + 0.24), 0.05, 0), n=36, smooth=0)
    tube("Ax", np.array([C - A(w + 0.35, 0, 0), C, C + A(w + 0.35, 0, 0)]), 0.06, ir, n=12)
    # 바늘 팔: 오른쪽 기둥의 추에서 원통 앞으로 뻗는다
    K = A(1.85, -0.62, 0)
    shaft("Kp", [(0.22, 0.26), (0.18, 0.34), (0.08, 0.44), (0.075, 2.05), (0.12, 2.12), (0.001, 2.2)], br, at=K, n=36, smooth=0)
    tip = C + A(0.50, -r * np.cos(np.radians(24)) - 0.03, r * np.sin(np.radians(24)))
    j = K + A(0, 0, 1.72)
    tube("Arm", spline([j + (j - tip) * 0.12, j, (j + tip) / 2 + A(0, -0.10, 0.04), tip], 40), np.linspace(0.055, 0.018, 40), st, n=10)
    ball("Bob", j + A(0.02, -0.02, 0), 0.19, red("Red", hd=False, axis=(0, 0, 1)), n=24)

    def over(O):
        # 원통에 그어진 기록: 잔물결 → 큰 봉우리(바늘 자리에서 끝난다)
        f = lambda x, g: C + A(x, -r * np.cos(np.radians(g)), r * np.sin(np.radians(g)))
        seg = [(-1.22, 24), (-1.05, 26), (-0.95, 22), (-0.84, 27), (-0.74, 20), (-0.64, 32), (-0.52, 10), (-0.38, 56), (-0.22, -18), (-0.06, 62), (0.08, -10), (0.20, 44), (0.30, 10), (0.40, 32), (0.50, 24)]
        stroke(O, px(np.array([f(x, g) for x, g in seg])), [9] * 3)
        for g, a, b in ((-34, -1.2, 1.2), (72, -1.2, 1.2)):
            stroke(O, px(np.array([f(x, g + 2.0 * np.sin(x * 23)) for x in np.linspace(a, b, 60)])), [4, 5, 4])
    return marks(lambda B: None, over)
