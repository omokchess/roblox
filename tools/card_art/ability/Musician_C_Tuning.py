# -*- coding: utf-8 -*-
"""조율 — 조율 열쇠를 줄조리개에 꽂은 하프. 무대 뒤편에서 소리를 맞춘다"""
import numpy as np
from carve import sdf
from gear import black
from lib import ball, lathe, mat, spline, tube
from props import marks, arcs, red, look, board, A, brass, wood, unit


def build():
    look(el=7, az=-14, side=0.62, fill=0.95)
    gd = brass("Gd", 0.74, axis=(0.2, 0.3, 1), sep=0.92)
    wd = wood("Wd", 0.38, axis=(0.5, 0.3, 1), sep=0.9)
    ink = black("St", 0.3)
    rs = mat("RSt", 0.3, 0.8, red=True, line=0.35, crease=False)
    pin = mat("Pin", 0.92, 0.3, 0.6, sep=0.75)
    # 기둥(왼쪽), 울림통(오른쪽으로 기운 것), 목(위의 S 곡선)
    a = A(-1.12, 0, 0.42)
    lathe("Pl", [(0.17, 0), (0.22, 0.10), (0.13, 0.24), (0.105, 0.5), (0.10, 2.8), (0.14, 2.95), (0.22, 3.08), (0.24, 3.22), (0.16, 3.36), (0.001, 3.40)], gd, n=60, at=a)
    b0, b1 = A(-0.95, 0, 0.46), A(1.20, 0, 2.92)
    d = unit(b1 - b0)
    n = A(d[2], 0, -d[0])
    X = np.stack([d, n, np.cross(d, n)], 1)
    L = np.linalg.norm(b1 - b0)
    sdf("Snd", lambda P: (np.hypot(P[:, 1] / np.interp(P[:, 0], [0, L], [0.36, 0.20]), P[:, 2] / np.interp(P[:, 0], [0, L], [0.50, 0.24])) - 1) * 0.2 if False else np.maximum(np.maximum((np.hypot(P[:, 1] / np.interp(P[:, 0], [0, L], [0.40, 0.20]), P[:, 2] / np.interp(P[:, 0], [0, L], [0.52, 0.24])) - 1) * 0.22, -P[:, 1]), np.abs(P[:, 0] - L / 2) - L / 2),
        A(-0.05, -0.05, -0.6), A(L + 0.05, 0.5, 0.6), 0.018, wd, R=X, at=b0)
    nk = spline([(1.20, 0, 2.86), (1.32, 0, 3.12), (1.12, 0, 3.36), (0.72, 0, 3.34), (0.30, 0, 3.10), (-0.12, 0, 3.02), (-0.62, 0, 3.30), (-1.12, 0, 3.72)], 120)
    tube("Nk", nk, np.interp(np.linspace(0, 1, 120), [0, 0.3, 0.7, 1], [0.13, 0.17, 0.15, 0.17]), gd, n=20)
    t = np.linspace(0, 2 * np.pi * 1.4, 60)        # 기둥머리의 소용돌이
    r = 0.30 * (1 - 0.75 * t / t[-1])
    tube("Vl", A(-1.12, 0, 3.98) + np.stack([-r * np.sin(t), 0 * t, -r * np.cos(t)], -1), np.linspace(0.15, 0.07, 60), gd, n=16)
    for i in range(13):                            # 줄(하나 걸러 넷마다 붉다)
        x = -0.80 + 0.145 * i
        zb = b0[2] + (x - b0[0]) * d[2] / d[0] + 0.02
        k = np.argmin(np.abs(nk[20:, 0] - x)) + 20
        zt = nk[k, 2]
        tube("S%d" % i, np.array([(x, -0.03, zb), (x, -0.16, zt)]), 0.014, rs if i in (2, 6, 10) else ink, n=6)
        ball("Pn%d" % i, (x, -0.20, zt + 0.02), 0.048, pin, 10)
    board("Bs", (1.35, 1.0, 0.20), gd, at=(-0.80, 0, 0.32), grain=0.0, r=0.05)
    for s in (-1, 1):
        for x in (-1.35, -0.25):
            ball("Ft%g%d" % (x, s), (x, s * 0.42, 0.12), 0.13, gd, 16)
    k = 20 + np.argmin(np.abs(nk[20:, 0] - 0.36))  # 꽂힌 조율 열쇠
    p = A(0.36, -0.22, nk[k, 2] + 0.02)
    tube("Ky", np.array([p, p + A(0.05, -0.34, 0.12)]), 0.050, pin, n=12)
    q = p + A(0.05, -0.36, 0.13)
    tube("Kt", np.array([q - A(0.34, 0, -0.16), q, q + A(0.34, 0, -0.16)]), [0.095, 0.07, 0.095], red("Kt"), n=16)
    return marks(lambda B: arcs(B, q, A(1, 0, 0), A(0, 0, 1), [(0.72, 20, 80, 8), (0.72, 110, 150, 8)]))
