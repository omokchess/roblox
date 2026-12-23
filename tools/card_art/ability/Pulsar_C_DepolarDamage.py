# -*- coding: utf-8 -*-
"""감극 활용 — 한 손잡이로 칼날 셋을 한꺼번에 내리는 개폐기. 닿는 자리마다 불꽃이 튄다"""
import numpy as np
from gear import px, rays
from lib import ball, lathe, mat, rot, tube
from props import A, basis, board, brass, iron, look, marks, red, wood


def build():
    look(el=20, az=-30, side=0.72, fill=0.93, violet=True)
    sl = mat("Slab", 0.90, 0.6, axis=(0.1, 1, 0.3), sep=1.25)
    cu = brass("Copper", 0.60, axis=(0.3, 1, 0.3), sep=0.85)
    dk = iron("Dark", 0.24)
    oak = wood("Oak", 0.42)
    board("Bs", (3.3, 2.9, 0.16), oak, at=(0, 0, 0.08), seed=2)
    board("Slab", (3.0, 2.6, 0.20), sl, at=(0, 0, 0.26), grain=0, r=0.04)
    a = np.radians(62)                             # 날이 들린 각
    d, n = A(0, -np.cos(a), np.sin(a)), A(0, np.sin(a), np.cos(a))
    H = 0.86
    tips = []
    for i, x in enumerate((-0.95, 0.0, 0.95)):
        for y in (0.95, -0.85):                    # 뒤 굴대 집게, 앞 물림 집게
            board("Pd%d%g" % (i, y), (0.46, 0.46, 0.10), cu, at=(x, y, 0.40), grain=0)
            for s in (-1, 1):
                board("Jw%d%g%d" % (i, y, s), (0.07, 0.34, 0.52), cu, at=(x + s * 0.12, y, 0.68), grain=0, r=0.015)
        o = A(x, 0.95, H - 0.04)
        board("Bl%d" % i, (0.09, 2.25, 0.30), cu, basis(n, A(1, 0, 0)), at=o + d * 1.02, grain=0, r=0.02)
        tube("Pv%d" % i, np.array([o - A(0.20, 0, 0), o, o + A(0.20, 0, 0)]), 0.075, dk, n=14)
        tips.append(A(x, -0.85, 1.02))
    b = A(0, 0.95, H - 0.04) + d * 2.20
    board("Bar", (2.45, 0.24, 0.30), dk, basis(n, A(1, 0, 0)), at=b, grain=0, r=0.05)
    X = basis(d, A(1, 0, 0))
    lathe("Grip", [(0.07, 0.0), (0.07, 0.30), (0.15, 0.34), (0.22, 0.55), (0.22, 0.90), (0.15, 1.12), (0.001, 1.18)], red("Grip", hd=False, axis=d), n=40, at=b + d * 0.10, R=X)

    def over(O):
        for t in tips:
            rays(O, px(t)[0], [(g, 0, L) for g, L in ((-60, 40), (-15, 40), (195, 40), (240, 40), (270, 46))], 16, 9)

    return marks(lambda B: None, over)
