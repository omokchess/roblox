# -*- coding: utf-8 -*-
"""덧대는 솜 — 배에 헝겊을 덧대 꿰맨 통통한 곰 인형"""
from workshop import *


def build():
    look(el=8, az=-10, side=0.66, fill=0.95)
    fur = mat("Fur", 0.74, 0.95, axis=(0.15, 0.3, 1), sep=0.95, crease=False)
    pale = mat("Pale", 0.96, 0.9, axis=(0.15, 0.3, 1), sep=1.1, crease=False)
    dk = black("Dk", 0.5)
    rd = red(hd=False, axis=(1, 0.2, 0.3))

    def f(P):
        S = P * A(1, 1, 1)
        S[:, 0] = np.abs(S[:, 0])
        d = ell(P, (0, 0.04, 0.98), (0.74, 0.62, 0.86))                                   # 몸통
        d = smin(d, ell(P, (0, -0.04, 2.18), (0.66, 0.58, 0.58)), 0.10)                   # 머리
        d = smin(d, ell(S, (0.50, 0.04, 2.66), (0.24, 0.14, 0.24)), 0.05)                 # 귀
        d = np.maximum(d, -ell(S, (0.50, -0.12, 2.66), (0.14, 0.08, 0.14)))
        d = smin(d, chain(S, [(0.56, 0, 1.52), (0.88, -0.18, 1.14), (0.98, -0.40, 0.84)], [0.22, 0.23, 0.22]), 0.06)
        d = smin(d, chain(S, [(0.44, -0.20, 0.40), (0.74, -0.78, 0.34), (0.80, -0.98, 0.36)], [0.30, 0.29, 0.31]), 0.06)
        return d + 0.016 * fbm3(P * A(1, 1, 0.6), 7.0, 3, 3) * 1.0
    b = sdf("Bear", f, A(-1.35, -1.45, 0), A(1.35, 0.85, 3.05), 0.021, fur)
    sdf("Muz", lambda P: ell(P, (0, -0.58, 2.04), (0.27, 0.20, 0.21)), A(-0.4, -0.9, 1.7), A(0.4, -0.3, 2.4), 0.014, pale)
    for s in (-1, 1):
        ball("Ey%d" % s, (s * 0.235, -0.555, 2.32), 0.072, dk, 14)
        ball("Ft%d" % s, (s * 0.80, -1.235, 0.36), 0.20, pale, 24, sq=(1, 0.28, 1))
    ball("Ns", (0, -0.785, 2.10), 0.085, dk, 14, sq=(1.25, 0.7, 0.85))
    hit = caster(b)
    # 덧댄 헝겊(네모, 몸에 붙음)과 땀
    c, h = A(0.10, 0, 1.02), 0.36
    u, v = np.meshgrid(np.linspace(-1, 1, 22), np.linspace(-1, 1, 22))
    G = rot((0, 1, 0), 9)
    pts = np.stack([u * h, 0 * u, v * h], -1).reshape(-1, 3) @ G.T + c
    Q = hit(pts, (0, 1, 0), 0.03)
    if len(Q) == len(pts):
        grid("Pt", Q.reshape(22, 22, 3), mat("Patch", 0.30, 0.9, axis=(1, 0.2, 0.3), sep=0.8, crease=False), solid=-0.03)
    k = 0
    for ax in (0, 1):
        for s in (-1, 1):
            for t in np.linspace(-0.80, 0.80, 6):
                e = [A(t, 0, s * q) if ax else A(s * q, 0, t) for q in (0.82, 1.0, 1.18)]
                q = hit(np.array(e) * h @ G.T + c, (0, 1, 0), 0.05)
                if len(q) == 3:
                    tube("St%d" % k, q, 0.020, dk, n=6)
                k += 1
    bow("Bw", (0, -0.62, 1.66), 0.40, red("Bw"), tails=((-0.5, -0.62), (0.5, -0.6)))

    def over(O):
        pen(O, [A(0, -0.80, 2.03), A(0, -0.80, 1.96)], (7, 7), 8)
        for s in (-1, 1):
            pen(O, [A(0, -0.80, 1.96), A(s * 0.08, -0.79, 1.91), A(s * 0.16, -0.75, 1.95)], (7, 7, 2), 12)
        pen(O, [A(0.0, -0.61, 2.74), A(0, -0.63, 2.55), A(0, -0.62, 2.38)], (1, 5, 1), 16)
    return marks(lambda B: None, over)
