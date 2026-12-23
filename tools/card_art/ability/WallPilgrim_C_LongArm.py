# -*- coding: utf-8 -*-
"""긴 팔 — 마름모 살을 펴면 한 칸 더 멀리 닿는 신축 집게"""
from workshop import *


def build():
    look(el=3, side=0.73, fill=0.92, ground=False)
    ir, br, rd = mat("Ir", 0.62, 0.4, 0.5, hd=True, sep=0.9), brass("Br", 0.9), red()
    dk = iron("Dk", 0.28)
    d = unit(A(0.86, 0, 0.50))
    w = A(-d[2], 0, d[0])
    o = A(-2.1, 0, -1.2)
    P = lambda x, y, q=0.0: o + d * x + w * y + A(0, q, 0)
    n, s, h = 4, 0.84, 0.46                        # 마름모 수, 한 칸 길이, 반높이

    def bar(nm, a, b, m, r=0.100):
        tube(nm, np.array([a, a * 0.75 + b * 0.25, (a + b) / 2, b]), r, m, n=4 if False else 10, flat=0.45)
    for i in range(n):
        x0, x1 = 0.72 + s * i, 0.72 + s * (i + 1)
        for k in (-1, 1):
            bar("B%d%d" % (i, k), P(x0, k * h, 0.045 * k), P(x1, -k * h, 0.045 * k), ir)
        ball("Pc%d" % i, P((x0 + x1) / 2, 0, -0.08), 0.105, br, 12)
        for k in (-1, 1):
            ball("Pe%d%d" % (i, k), P(x1, k * h, -0.06), 0.100, br, 12)
    # 손잡이: 가위처럼 엇갈린 고리 둘
    for k in (-1, 1):
        bar("Hb%d" % k, P(0.72, k * h, 0.045 * k), P(0.05, -k * 0.30, 0.045 * k), dk, 0.105)
        hoop("Hr%d" % k, P(-0.20, -k * 0.52, 0.045 * k), STAND, 0.30, 0.085, rd, 60)
        ball("Ph%d" % k, P(0.72, k * h, -0.06), 0.100, br, 12)
    ball("Px", P(0.40, 0, -0.08), 0.110, br, 12)
    # 끝의 집게 턱과 물린 못(살림 못)
    x1 = 0.72 + s * n
    for k in (-1, 1):
        q = spline([P(x1, k * h, 0.03 * k), P(x1 + 0.30, k * 0.10 * -1 + k * 0.42, 0.03 * k), P(x1 + 0.62, k * 0.40, 0.03 * k), P(x1 + 0.90, k * 0.10, 0.03 * k)], 40)
        tube("Jw%d" % k, q, np.interp(np.linspace(0, 1, 40), [0, 0.8, 1], [0.095, 0.115, 0.13]), dk, n=12, flat=0.8)
    e = P(x1 + 0.92, 0)
    ball("Nb", e, 0.20, mat("Nb", 0.95, 0.4, axis=(0.3, 0.3, 1), sep=1.1), 24)
    ball("Nc", e + A(0, -0.02, 0), 0.001, br, 4)

    def draw(B):
        for k in (-1, 1):
            for x in (1.6, 2.6):
                a, b = P(x, k * 0.80), P(x + 0.62, k * 0.80)
                pen(B, [a, b], (1, 8), 8)
        a, b = P(3.25, 0.70), P(3.80, 0.70)
        for u in (30, -10, 70):
            v = np.cos(np.radians(u)) * d + np.sin(np.radians(u)) * w
            pen(B, [e + v * 0.32, e + v * 0.54], (9, 1), 8)
    room(e + d * 0.55)
    return marks(draw)
