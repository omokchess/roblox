# -*- coding: utf-8 -*-
"""반사 강화 — 당구대 모서리 쿠션에 부딪혀 더 세게 튕겨 나오는 공"""
import numpy as np
from gear import black
from lib import ball, lathe, mat, rot, tube
from props import A, board, brass, look, marks, pen, red, wood, room, cutout


def build():
    look(el=44, az=0, side=0.73, fill=0.92, ground=False, violet=True)
    oak = wood("Rail", 0.42, axis=(0.1, 1, 0.3))
    felt = mat("Felt", 0.26, 1.0, axis=(0.7, 0.7, 0.1), sep=0.9, crease=False)
    cu = mat("Cushion", 0.24, 0.9, axis=(0.1, 1, 0.3), sep=0.9)
    bl = mat("Ball", 0.98, 0.15, 0.1, axis=(0.3, 0.2, 1), sep=1.0)
    br = brass("Dot", 0.95)
    M = rot((0, 0, 1), 45)                         # 모서리가 위쪽 가운데에 오는 마름모
    P = lambda x, y, z=0.0: M @ A(x, y, z)
    board("Bed", (3.2, 3.2, 0.30), felt, M, at=P(0, 0, -0.15), grain=0)
    w = 1.6
    for nm, c, s in (("a", (0.10, w + 0.16), (3.6, 0.46, 0.52)), ("b", (w + 0.16, -0.10), (0.46, 3.6, 0.52))):
        R = M if nm == "a" else M @ rot((0, 0, 1), 90)
        L = (3.55, 0.44, 0.54)
        board("Rl" + nm, L, oak, R, at=P(c[0], c[1], 0.02), seed=3, r=0.05)
        q = (-0.12, w - 0.17) if nm == "a" else (w - 0.17, -0.12)
        board("Cu" + nm, (2.95, 0.24, 0.30), cu, R, at=P(q[0], q[1], 0.16), grain=0, r=0.06)
        for t in (-0.9, 0.0, 0.9):
            d = (t, w + 0.18) if nm == "a" else (w + 0.18, t)
            lathe("Dt%s%g" % (nm, t), [(0.001, 0.02), (0.065, 0.02), (0.065, 0.0)], br, n=20, at=P(d[0], d[1], 0.29))
    lathe("Pk", [(0.001, 0.335), (0.34, 0.335), (0.34, 0.30)], black("Pk", 0.8), n=60, at=P(w + 0.02, w + 0.02))
    lathe("Pr", [(0.32, 0.30), (0.34, 0.38), (0.42, 0.38), (0.44, 0.30)], brass("Pr", 0.7), n=60, at=P(w + 0.02, w + 0.02))
    hit = A(-1.08, 0.50, 0)
    c = A(0.62, 0.02, 0.36)
    ball("Ball", c, 0.36, bl, n=50)
    a = np.linspace(0, 2 * np.pi, 80, endpoint=False)
    K = rot((1, 0, 0), 40) @ rot((0, 1, 0), 20)
    tube("St", c + np.stack([0.364 * np.cos(a), 0.364 * np.sin(a), 0 * a], -1) @ K.T, 0.055, red(), closed=True, n=8)

    def over(O):
        z = A(0, 0, 0.03)
        s = A(-0.62, -1.32, 0)                       # 들어온 길(점선) → 부딪힌 자리 → 튀어나온 길(굵은 줄)
        for t in np.linspace(0, 0.86, 6):
            pen(O, [s + (hit - s) * t + z, s + (hit - s) * (t + 0.05) + z, s + (hit - s) * (t + 0.10) + z], (17, 18, 17), 8)
        e = c * A(1, 1, 0)
        u = (hit - e) / np.linalg.norm(hit - e)
        n = A(-u[1], u[0], 0)
        for k, l0, w_ in ((-0.20, 0.46, 15), (0.0, 0.42, 21), (0.20, 0.46, 15)):
            pen(O, [e + u * l0 + n * k + z, e + u * 0.85 + n * k * 0.8 + z, e + u * (1.10 if k else 1.50) + n * k * 0.6 + z], (w_, w_, 1), 16)
        for g in (150, 185, 220, 255):
            d = A(np.cos(np.radians(g)), np.sin(np.radians(g)), 0)
            pen(O, [hit + d * 0.12 + z, hit + d * 0.2 + z, hit + d * 0.36 + z], (18, 15, 5), 8)
    f = marks(lambda B: None)
    W = np.zeros_like(f["black"])                  # 어두운 천 위의 흰 줄
    over(W)
    f["white"] = W
    return f
