# -*- coding: utf-8 -*-
"""절박함 — 유리문 비상함 속의 약병과 매달린 작은 망치. 정말 급할 때 단 한 번 깬다. 약병은 게임 플라스크 1:1(무기)"""
import numpy as np
from glassware import flask_main
from lib import ball, lathe, mat, spline, tube
from props import A, board, brass, iron, look, marks, pen, red, rot, wood


def build():
    look(el=7, az=-12, side=0.66, fill=0.94, ground=False)
    oak = wood("Oak", 0.44, axis=(0.1, 0.1, 1))
    bk = mat("Back", 0.52, 0.9, axis=(1, 0.2, 0), sep=1.05)
    br = brass("Brass", 0.75, sep=0.75)
    F = np.stack([A(1, 0, 0), A(0, 0, 1), A(0, -1, 0)], 1)
    W, H = 2.2, 2.75
    board("Back", (W, H, 0.06), bk, R=F, at=(0, 0.42, H / 2), seed=1)
    for s in (-1, 1):
        board("Sd%d" % s, (H, 0.78, 0.12), oak, R=np.stack([A(0, 0, 1), A(0, 1, 0), A(-1, 0, 0)], 1), at=(s * W / 2, 0.06, H / 2), seed=2 + s)
        board("St%d" % s, (H + 0.16, 0.26, 0.10), oak, R=np.stack([A(0, 0, 1), A(1, 0, 0), A(0, -1, 0)], 1) * A(1, 1, 1), at=(s * (W / 2 - 0.05), -0.36, H / 2), seed=6 + s)
    for z in (0.0, H):
        board("Tb%g" % z, (W + 0.12, 0.78, 0.12), oak, at=(0, 0.06, z), seed=int(z) + 9)
        board("Rl%g" % z, (W - 0.2, 0.26, 0.10), oak, R=F, at=(0, -0.36, z + (0.05 if z == 0 else -0.05)), seed=int(z) + 12)
    board("Cap", (W + 0.42, 1.0, 0.11), oak, at=(0, 0.02, H + 0.14), seed=20)
    flask_main(rot((0, 0, 1), -24), A(0, 0.02, 0.19), 1.36)
    lathe("Kn", [(0.001, 0.12), (0.075, 0.10), (0.085, 0.04), (0.04, 0.0)], br, n=30, at=(W / 2 - 0.06, -0.42, 1.38), R=np.stack([A(1, 0, 0), A(0, 0, 1), A(0, -1, 0)], 1))
    # 옆에 매달린 작은 망치(끈은 붉다)
    fe = iron("Head", 0.26)
    X = W / 2 + 0.52
    tube("Hk", np.linspace(A(W / 2, -0.1, H - 0.12), A(X, -0.18, H - 0.10), 8), 0.040, br, n=10)
    tube("Cd", spline([(X, -0.18, H - 0.06), (X - 0.07, -0.19, H - 0.45), (X, -0.2, H - 0.86), (X + 0.07, -0.19, H - 0.45), (X, -0.18, H - 0.06)], 40), 0.032, red("Cd"), n=10)
    z0 = H - 0.80
    tube("Hn", np.linspace(A(X, -0.2, z0), A(X, -0.2, z0 - 1.12), 20), np.interp(np.linspace(0, 1, 20), [0, 0.2, 1], [0.075, 0.068, 0.045]), wood("Hn", 0.62, axis=(0, 0, 1)), n=16)
    zz = z0 - 1.18
    lathe("Hh", [(0.001, -0.30), (0.12, -0.30), (0.135, -0.26), (0.10, -0.12), (0.12, 0.0), (0.10, 0.12), (0.135, 0.26), (0.12, 0.30), (0.001, 0.30)], fe, n=40, at=(X, -0.2, zz), R=np.stack([A(0, 0, 1), A(0, 1, 0), A(-1, 0, 0)], 1))

    def over(O):                                   # 유리문의 비스듬한 창빛
        y = -0.40
        for x0, z1, L, w in ((-0.66, 2.05, 0.62, 10), (-0.62, 1.66, 0.86, 8), (0.34, 0.92, 0.40, 9), (0.50, 0.92, 0.24, 7)):
            pen(O, [A(x0, y, z1), A(x0 + L * 0.27, y, z1 + L * 0.27), A(x0 + L * 0.55, y, z1 + L * 0.55)], (1, w, 1))
    return marks(lambda B: None, over)
