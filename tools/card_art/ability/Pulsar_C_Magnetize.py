# -*- coding: utf-8 -*-
"""자화 — 자석이 된 나사돌리개. 끝에 나사 하나가 저절로 달라붙는다"""
import numpy as np
from lib import ball, grid, lathe, mat, tube, unit
from props import A, basis, board, iron, look, marks, pen, red, arcs, room


def build():
    look(el=6, side=0.72, fill=0.95, ground=False, violet=True)
    st = mat("Steel", 0.92, 0.25, 0.6, axis=(1, 0, 0.8), sep=0.85)
    dk = mat("Screw", 0.55, 0.35, 0.6, axis=(1, 0, 0.8), sep=0.8)
    d = unit(A(-0.80, 0, -0.60))                   # 자루 → 끝
    R = basis(d, A(0, -1, 0))
    O = A(1.55, 0, 3.15)
    a = np.linspace(0, 2 * np.pi, 240, endpoint=False)[None]
    z = np.linspace(0, 1.55, 60)[:, None]          # 골이 팬 자루
    r = np.interp(z, [0, 0.06, 0.25, 0.9, 1.25, 1.42, 1.55], [0.10, 0.30, 0.42, 0.40, 0.27, 0.26, 0.20])
    k = 1 - 0.10 * np.clip(np.cos(a * 8), -0.2, 1) * np.clip(np.sin(np.pi * np.clip(z / 1.35, 0, 1)), 0, 1) ** 0.5
    grid("Hd", np.stack([r * k * np.cos(a), r * k * np.sin(a), z + 0 * a], -1) @ R.T + O, mat("Hd", 0.40, 0.4, hd=True, sep=0.9), cu=True, hd="v")
    lathe("Cap", [(0.001, -0.02), (0.12, 0.0)], red("Cp"), n=30, at=O, R=R)
    lathe("Fer", [(0.20, 1.50), (0.24, 1.54), (0.24, 1.72), (0.12, 1.76)], red("Fe", hd=False, axis=(1, 0, 0.8)), n=40, at=O, R=R)
    tube("Sh", np.array([O + d * 1.7, O + d * 2.6, O + d * 3.32]), 0.105, st, n=20)
    board("Tp", (0.24, 0.085, 0.36), st, R, at=O + d * 3.44, grain=0, r=0.02)
    # 나사: 둥근 머리, 나선 몸, 뾰족한 끝
    S = O + d * 3.60
    lathe("Sc", [(0.001, 0.03), (0.12, 0.0), (0.30, 0.08), (0.34, 0.18), (0.32, 0.25), (0.14, 0.30)], dk, n=50, at=S, R=R)
    t = np.linspace(0, 1, 420)
    rr = 0.145 * np.clip((1 - t) / 0.28, 0, 1) ** 0.7 + 0.012
    lathe("Cr", np.stack([rr[::12] * 0.86, 0.26 + 1.15 * t[::12]], -1), dk, n=30, at=S, R=R)
    g = 2 * np.pi * 9 * t
    tube("Th", np.stack([rr * 1.12 * np.cos(g), rr * 1.12 * np.sin(g), 0.32 + 1.05 * t], -1) @ R.T + S, np.interp(t, [0, 0.85, 1], [0.045, 0.040, 0.010]), dk, n=7)
    n = A(-d[2], 0, d[0])
    room(S + n * 1.0, S - n * 1.0)

    def draw(B):                                   # 끝을 감싸는 자기력
        for s in (-1, 1):
            for q, w in ((0.52, 11), (0.80, 9), (1.06, 7)):
                L = 0.35 + q * 0.55
                pen(B, [S - d * L + n * s * 0.20 * (1 + q), S - d * L * 0.4 + n * s * q * 0.96, S + d * 0.12 + n * s * q * 1.05, S + d * (0.12 + L * 0.6) + n * s * q * 0.90], (1, w, w, 1), 40)
    return marks(draw)
