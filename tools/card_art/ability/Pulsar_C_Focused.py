# -*- coding: utf-8 -*-
"""집속 — 흩어지는 빛을 한 줄기로 모아 벽의 한 자리만 환히 비추는 손전등"""
import numpy as np
from gear import px, stroke
from lib import grid, lathe, mat, unit
from props import A, basis, board, iron, look, marks, pen, red, room


def build():
    look(el=8, side=0.74, fill=0.93, ground=False, violet=True)
    d = unit(A(-0.80, -0.34, 0.52))                # 왼쪽 위 앞을 비춘다
    R = basis(d, A(0, 0, 1))
    C = A(0.95, 0, 0.6)
    st = mat("Case", 0.66, 0.3, 0.7, axis=d, sep=0.85)
    dk = iron("Dk", 0.26, axis=d)
    lens = mat("Lens", 1.0, 0.3, hatch=False, glow=2.0, line=0.9)
    a = np.linspace(0, 2 * np.pi, 220, endpoint=False)[None]
    z = np.linspace(-1.60, 0.25, 50)[:, None]
    r = 0.44 * (1 - 0.05 * (np.sin(a * 16) > 0.3) * ((z > -1.30) & (z < -0.35)))
    grid("Body", np.stack([r * np.cos(a), r * np.sin(a), z + 0 * a], -1) @ R.T + C, st, cu=True, hd=None)
    k = lambda nm, p, m: lathe(nm, p, m, n=120, at=C, R=R)
    k("Cap", [(0.001, -1.86), (0.38, -1.84), (0.50, -1.72), (0.50, -1.50), (0.44, -1.46)], dk)
    k("Rg", [(0.44, 0.05), (0.51, 0.08), (0.51, 0.24), (0.46, 0.27)], red("Rg"))
    k("Head", [(0.46, 0.22), (0.54, 0.40), (0.86, 0.90), (0.88, 1.12)], st)
    k("Rim", [(0.88, 1.02), (0.98, 1.05), (0.99, 1.30), (0.88, 1.34), (0.82, 1.28)], dk)
    k("Lens", [(0.84, 1.24), (0.46, 1.31), (0.001, 1.34)], lens)
    up = unit(A(0, -0.55, 1) - d * (A(0, -0.55, 1) @ d))
    board("Sw", (0.24, 0.52, 0.14), red("Sw", hd=False, axis=(1, 0, 0)), np.stack([np.cross(d, up), d, up], 1), at=C + up * 0.47 - d * 0.40, grain=0, r=0.05)
    L = C + d * 1.36
    n = unit(np.cross(d, A(0, 1, 0)))
    n = n if n[2] > 0 else -n
    e = unit(np.cross(n, d))
    F = L + d * 2.55                               # 빛이 닿은 둥근 자리
    disc = lambda q, t: F + (n * np.sin(t)[:, None] + e * np.cos(t)[:, None]) * q
    room(F + n * 0.75 - d * 0.1, F - n * 0.75, F - d * -0.35)

    def draw(B):
        for h in (0.80, -0.80):                    # 곧고 좁은 빛기둥의 두 가장자리
            pen(B, [L + n * h + d * 0.06, L + n * h * 0.78 + d * 1.2, F + n * h * 0.56], (13, 13, 11), 40)
        for h, a0, a1 in ((0.40, 0.35, 0.95), (0.40, 1.35, 1.75), (0.0, 0.25, 0.60), (0.0, 0.95, 1.85), (-0.38, 0.30, 0.80), (-0.38, 1.15, 1.70)):
            pen(B, [L + n * h * (1 - 0.17 * t) + d * t for t in (a0, (a0 + a1) / 2, a1)], (1, 7, 1), 20)
        t = np.linspace(0, 2 * np.pi, 80)
        stroke(B, px(disc(0.45, t)), [14] * 2)
        for g in np.radians(np.arange(0, 360, 30)):
            if np.cos(g - np.pi) > -2:
                p = [px(disc(q, np.array([g])))[0] for q in (0.56, 0.66, 0.80)]
                stroke(B, np.array(p), (6, 11, 2))
    return marks(draw)
