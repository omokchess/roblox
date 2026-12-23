# -*- coding: utf-8 -*-
"""해독제 — 뱀이 감긴 약사의 지팡이. 독을 다스리는 오랜 표식"""
import numpy as np
from gear import black
from lib import ball, fbm3, grid, mat, noise3, spline, tube, unit
from props import A, bow, look, red, wood


def build():
    look(el=5, side=0.60, fill=0.95, ground=False)
    oak = wood("Staff", 0.40, axis=(0.1, 0.1, 1), sep=0.9)
    sn = mat("Snake", 0.86, 0.45, 0.05, hd=True, sep=0.8, crease=False)
    z = np.linspace(-0.1, 4.05, 160)
    r = 0.15 + 0.035 * (z / 4.05) + 0.018 * noise3(np.stack([z * 2, 0 * z, 0 * z], -1), 1, 3) + 0.17 * np.exp(-((z - 3.92) / 0.16) ** 2)
    tube("Staff", np.stack([0.03 * np.sin(z * 1.3), 0 * z, z], -1), r, oak, n=30)
    # 뱀: 꼬리는 아래, 세 바퀴 반 감고 올라 머리를 왼쪽 앞으로 내민다
    n = 420
    s = np.linspace(0, 1, n)
    a = 2 * np.pi * (2.4 * s) + np.radians(200)
    zz = 0.92 + 2.20 * s
    rr = np.interp(s, [0, 0.1, 0.4, 0.8, 1], [0.40, 0.62, 0.86, 0.74, 0.55])
    q = np.stack([rr * np.cos(a), rr * np.sin(a), zz], -1)
    e = q[-1]
    t = unit(q[-1] - q[-4])
    head = spline([e, e + t * 0.30 + A(0, -0.05, 0.08), A(0.12, -0.80, 3.55), A(-0.42, -0.84, 3.74), A(-0.92, -0.84, 3.58), A(-1.32, -0.84, 3.28)], 90)
    p = np.vstack([q, head[1:]])
    p = np.vstack([spline([A(-1.22, -0.10, 0.52), A(-0.92, -0.12, 0.58), q[0]], 30)[:-1], p])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    m = 700
    p = np.stack([np.interp(np.linspace(0, L[-1], m), L, p[:, k]) for k in range(3)], -1)
    u = np.linspace(0, 1, m)
    w = np.interp(u, [0, 0.12, 0.4, 0.75, 0.90, 0.935, 0.965, 0.99, 1], [0.012, 0.12, 0.235, 0.215, 0.145, 0.15, 0.215, 0.15, 0.07])
    tube("Snake", p, w, sn, n=28)
    # 등의 마름모 무늬: 앞에서 보이는 쪽에 얹은 어두운 비늘
    bk = black("Ink", 0.2)
    T = unit(np.gradient(p, axis=0))
    for i in range(60, m - 70, 22):
        v = A(0, -1, 0.10)
        o = unit(v - T[i] * (v @ T[i]))
        sd = np.cross(T[i], o)
        if o[1] > -0.35:
            continue
        c = p[i] + o * w[i] * 1.0
        k = w[i]
        P = np.array([c + T[i] * k * 0.42, c + sd * k * 0.40 - o * 0.10 * k, c - T[i] * k * 0.42, c - sd * k * 0.40 - o * 0.10 * k])
        g = np.array([[P[0], P[0]], [P[1], P[3]], [P[2], P[2]]])
        g += o * 0.012
        grid("Dm%d" % i, g, bk, solid=0.012)
    hd = p[-24]
    for s_ in (-1, 1):
        ball("Eye%d" % s_, hd + A(0.0, -0.20 * s_ * -1 if s_ < 0 else -0.185, 0.075), 0.042, bk, 12)
    d = unit(p[-1] - p[-8])
    for s_ in (-1, 1):                             # 갈라진 혀(먹)
        tube("Tg%d" % s_, spline([p[-1] - d * 0.03, p[-1] + d * 0.16, p[-1] + d * 0.27 + A(0, 0, 0.07 * s_)], 16), 0.013, bk, n=6)
    tube("Tie", np.array([A(0.02, 0, 0.38), A(0.02, 0, 0.54)]), 0.20, red("Tie"), n=24)
    bow("Bow", A(0.05, -0.26, 0.46), 0.66, red("Bow"), tails=((-0.45, -0.75), (0.55, -0.70)))
