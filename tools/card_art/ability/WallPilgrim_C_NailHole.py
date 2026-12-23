# -*- coding: utf-8 -*-
"""넓어진 못 자국 — 굽은 못을 뽑아 문 못뽑이 집게와, 널판에 남은 커다란 구멍"""
from workshop import *


def build():
    look(el=27, az=-10, side=0.70, fill=0.93)
    oak, ir, ink = wood("Oak", 0.86, axis=(0.1, 1, 0.3)), iron("Ir", 0.24), black("In")
    nl, rd = mat("Nl", 0.55, 0.35, 0.6, axis=(1, 0, 0), sep=0.8), red()
    h0 = A(-0.75, -0.30)

    def hole(P, d):                                # 너덜너덜 넓어진 구멍
        q = P[:, :2] - h0
        a = np.arctan2(q[:, 1], q[:, 0])
        r = 0.27 + 0.05 * np.sin(a * 5) + 0.035 * np.sin(a * 9 + 1)
        return np.maximum(d, -(np.hypot(q[:, 0] / 1.45, q[:, 1]) - r * 1.25))
    H = 0.34
    f = lambda P: hole(P, box(P, A(1.85, 0.85, H / 2), 0.03))

    def gr(V):
        q = V[:, :2] - h0
        b = 0.30 * np.exp(-(np.hypot(q[:, 0] / 1.6, q[:, 1]) / 0.45) ** 2) * np.sign(q[:, 1])      # 결이 구멍을 돌아 나간다
        return 0.030 * np.abs(noise3(np.stack([V[:, 0] * 0.6, (V[:, 1] - b) * 6.5, V[:, 2] * 5], -1), 1, 4)) ** 0.6
    sdf("Bd", f, A(-1.95, -0.95, -0.25), A(1.95, 0.95, 0.25), 0.015, oak, disp=gr, at=(0, 0, H / 2))
    board("Ik", (1.25, 0.95, 0.02), ink, at=(h0[0], h0[1], 0.06), grain=0)
    # 집게: 둥근 부리 둘이 못을 물고 자루 둘이 오른쪽 위로 벌어진다
    d = unit(A(0.80, 0.10, 0.60))
    n = unit(A(-0.25, -0.90, 0.36))
    n = unit(n - d * (n @ d))
    w = np.cross(n, d)
    J = A(0.10, -0.26, 1.72)
    P = lambda x, y, z=0.0: J + d * x + w * y + n * z
    for s in (-1, 1):
        q = spline([P(-0.72, s * 0.02), P(-0.70, s * 0.20), P(-0.46, s * 0.40), P(-0.16, s * 0.26), P(0, 0.0), P(0.25, -s * 0.12), P(0.9, -s * 0.24), P(1.6, -s * 0.36), P(2.05, -s * 0.34)], 120)
        t = np.linspace(0, 1, 120)
        tube("Jw%d" % s, q + n * s * 0.03, np.interp(t, [0, 0.10, 0.28, 0.42, 0.5, 0.75, 1], [0.05, 0.10, 0.125, 0.15, 0.10, 0.075, 0.085]), ir, n=14)
        i = t > 0.70
        tube("Gr%d" % s, (q + n * s * 0.03)[i], 0.108, rd, n=14)
    lathe("Rv", [(0.001, 0.20), (0.12, 0.19), (0.16, 0.12), (0.16, -0.12)], mat("Rv", 0.8, 0.3, 0.6, sep=0.8), n=40, at=J, R=toward(n, d))
    # 물린 못: 머리는 부리 속, 굽은 몸이 구멍 쪽으로
    a = P(-0.80, 0, 0)
    q = spline([a + d * 0.05, a - d * 0.12, a + A(-0.30, 0, -0.32), a + A(-0.24, 0, -0.68)], 50)
    tube("Nl", q, np.interp(np.linspace(0, 1, 50), [0, 0.8, 1], [0.062, 0.062, 0.006]), nl, n=12)
    lathe("Nh", [(0.001, 0), (0.16, 0), (0.16, 0.06), (0.001, 0.07)], nl, n=30, at=a + d * 0.05, R=toward(d))
    for i, (x, y, g, L) in enumerate(((-1.55, -0.70, 25, 0.2), (0.10, -0.70, -30, 0.18), (-0.2, -1.12, 10, 0.2), (0.45, -0.55, 40, 0.15))):
        u = A(np.cos(np.radians(g)), np.sin(np.radians(g)), 0)
        z = 0.38 if y > -0.8 else 0.04
        tube("Sp%d" % i, np.array([A(x, y, z) - u * L, A(x, y, z + 0.03), A(x, y, z) + u * L]), [0.006, 0.032, 0.006], oak, n=5)

    def draw(B):
        pass

    def over(O):
        for g in (150, 185, 220):
            u = A(np.cos(np.radians(g)), 0, np.sin(np.radians(g)))
            pen(O, [a + A(-0.24, 0, -0.2) + u * 0.34, a + A(-0.24, 0, -0.2) + u * 0.58], (9, 1), 8)
    return marks(draw)
