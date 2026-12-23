# -*- coding: utf-8 -*-
"""커다란 약병 — 고리버들을 두른 커다란 유리 항아리. 곁의 조그만 병이 크기를 말해 준다"""
import numpy as np
from glassware import clear, glass, glint, lip, liquid, plug
from lib import lathe, mat, spline, tube
from props import A, look, marks, red, rope


def build():
    look(el=11, side=0.66, fill=0.94)
    wk = mat("Wicker", 0.56, 0.8, hd=True, sep=0.7)
    ws = mat("Stake", 0.44, 0.8, hd=True, sep=0.7)
    ck = mat("Cork", 0.48, 0.9, axis=(0, 0, 1), sep=0.8)
    P = [(0.02, 0.06), (0.95, 0.06), (1.28, 0.40), (1.42, 1.05), (1.32, 1.70), (0.98, 2.25), (0.50, 2.62), (0.30, 2.80), (0.28, 3.18)]
    at = A(-0.42, 0.15, 0)
    glass("G", P, clear(), at=at)
    liquid("L", P, 2.02, mat("Liq", 0.16, 0.25, axis=(0, 0, 1), sep=0.95, crease=False), at=at, top=mat("LT", 0.8, 0.3, axis=(0.1, 1, 0.1), sep=1.0))
    lip("Lp", 0.29, 3.18, mat("Rim", 0.95, 0.3, hd=True), at=at, th=0.06)
    plug("Pl", 0.26, 3.02, 0.46, ck, at=at)
    # 고리버들: 아래 반을 가로로 엮고, 세로 살 위에 두꺼운 테
    r = lambda z: np.interp(z, [0.06, 0.40, 1.05, 1.70], [0.98, 1.28, 1.42, 1.32]) + 0.06
    n = 26
    a = np.linspace(0, 2 * np.pi, 520, endpoint=False)
    for i, z in enumerate(np.arange(0.10, 1.34, 0.098)):
        rr = r(z) + 0.045 * np.sin(a * n / 2 + np.pi * (i % 2))
        tube("Wv%d" % i, at + np.stack([rr * np.cos(a), rr * np.sin(a), 0 * a + z], -1), 0.052, wk, closed=True, n=8)
    for i in range(n):
        w = 2 * np.pi * (i + 0.5) / n
        z = np.linspace(0.08, 1.40, 24)
        tube("Sk%d" % i, at + np.stack([r(z) * np.cos(w), r(z) * np.sin(w), z], -1), 0.034, ws, n=8)
    q = np.stack([(r(1.40) + 0.01) * np.cos(a), (r(1.40) + 0.01) * np.sin(a), 0 * a + 1.42], -1) + at
    rope("Rm", np.vstack([q, q[:2]]), 0.075, wk)
    rope("Hdl", spline([at + A(-1.36, -0.40, 1.42), at + A(-1.72, -0.45, 1.68), at + A(-1.66, -0.40, 2.02), at + A(-1.30, -0.35, 1.90), at + A(-1.26, -0.42, 1.45)], 60), 0.07, red("Hdl"))
    # 조그만 병
    Q = [(0.02, 0), (0.22, 0), (0.25, 0.04), (0.25, 0.42), (0.18, 0.54), (0.09, 0.62), (0.085, 0.78)]
    b = A(1.42, -0.55, 0)
    glass("S", Q, clear("Cs"), at=b)
    liquid("Sl", Q, 0.32, mat("Lq2", 0.16, 0.25, axis=(0, 0, 1), sep=0.9, crease=False), at=b, top=mat("LT2", 0.8, 0.3, axis=(0.1, 1, 0.1), sep=1.0), inset=0.035)
    plug("Sp", 0.075, 0.72, 0.17, ck, at=b)

    def over(O):
        glint(O, P, [(-0.78, 1.72, 2.45, 11), (-0.60, 1.9, 2.4, 7), (0.84, 1.8, 2.35, 8)], at=at)
        glint(O, Q, [(-0.65, 0.12, 0.44, 6)], at=b)
    return marks(lambda B: None, over)
