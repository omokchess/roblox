# -*- coding: utf-8 -*-
"""신앙의 실 — 십자 나무살에 실을 감아 짠 '신의 눈'. 기도하며 한 바퀴씩 감는다"""
from workshop import *


def build():
    look(el=4, az=-6, side=0.60, fill=0.95, ground=False)
    oak = wood("Oak", 0.45, hd=True)
    wh, md, dk = (mat(n, t, 0.8, hd=True, sep=0.75, crease=False, line=0.75) for n, t in (("Wh", 0.95), ("Md", 0.55), ("Dk", 0.16)))
    rd = red(line=0.75)
    C = A(0, 0, 0)
    tube("V", np.array([(0, 0, -1.52), (0, 0, 1.52)]), 0.060, oak, n=14)
    tube("H", np.array([(-1.52, 0.03, 0), (1.52, 0.03, 0)]), 0.060, oak, n=14)
    for i, p in enumerate((A(0, 0, 1.55), A(1.55, 0.03, 0), A(-1.55, 0.03, 0), A(0, 0, -1.55))):
        ball("Kn%d" % i, p, 0.10, oak, 16)
    band = [wh] * 4 + [dk] * 2 + [wh] * 1 + [rd] * 2 + [wh] * 3 + [dk] * 3 + [md] * 2 + [wh] * 2
    r = 0.10
    for i, m in enumerate(band):
        r += 0.064
        q = A((r, -0.05, 0), (0, -0.08, r), (-r, -0.05, 0), (0, -0.08, -r))
        P = []
        for k in range(4):                         # 살마다 한 번 감아 넘긴다
            a, b = q[k], q[(k + 1) % 4]
            P += [a + A(0, -0.03, 0), a * 0.72 + b * 0.28, a * 0.5 + b * 0.5 + A(0, 0.05, 0), a * 0.28 + b * 0.72]
        tube("Y%d" % i, spline(P, 160, closed=True), 0.034, m, closed=True, n=8)
    ball("Eye", (0, -0.10, 0), 0.13, dk, 18, sq=(1, 0.5, 1))
    for i, (p, m) in enumerate(((A(-1.52, 0, -0.06), dk), (A(1.52, 0, -0.06), dk), (A(0, 0, -1.60), rd))):
        tassel("Ts%d" % i, p, 0.62, m)
