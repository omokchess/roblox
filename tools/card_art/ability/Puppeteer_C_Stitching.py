# -*- coding: utf-8 -*-
"""바늘땀 — 수틀에 팽팽히 맨 천, 붉은 실로 반쯤 수놓은 꽃과 긴 은바늘(게임 무기 1:1)"""
from workshop import *


def build():
    look(el=6, side=0.74, fill=0.95, ground=False)
    oak, br = mat("Oak", 0.52, 0.7, hd=True, sep=0.85), brass("Br", 0.75)
    cl = mat("Cl", 0.98, 0.9, axis=(0.3, 1, 0.2), sep=1.3, crease=False)
    th, dk = red("Th"), mat("Dt", 0.10, 0.8, hd=True, sep=0.7, crease=False, line=0.7)
    M = rot((0, 0, 1), -6) @ rot((1, 0, 0), -8) @ STAND
    c = A(-0.55, 0.2, 0.0)
    P = lambda x, y, z=0.0: c + M @ A(x, y, z)
    lathe("Cl", [(0.001, 0.0), (1.60, 0.0), (1.60, -0.03), (0.001, -0.03)], cl, n=100, at=c, R=M)
    lathe("H1", [(1.56, -0.09), (1.56, 0.11), (1.66, 0.11), (1.66, -0.09), (1.56, -0.09)], oak, n=150, at=c, R=M, smooth=False)
    lathe("H2", [(1.68, -0.10), (1.68, 0.09), (1.80, 0.09), (1.80, -0.10), (1.68, -0.10)], oak, n=150, at=c, R=M, smooth=False)
    for s in (-1, 1):
        board("Lg%d" % s, (0.12, 0.26, 0.18), br, M, P(s * 0.11, 1.90, 0), grain=0, r=0.02)
    tube("Sc", np.array([P(-0.32, 1.92), P(0.34, 1.92)]), 0.045, br, n=12)
    ball("Sn", P(0.38, 1.92), 0.085, br, 14)
    # 땀으로 놓은 꽃: 둘레 여섯 꽃잎(마지막 둘은 아직 밑그림), 가운데 점, 줄기
    o = A(-0.15, 0.25)
    k = 0
    for j in range(6):
        g = np.radians(90 + 60 * j)
        d, n = A(np.cos(g), np.sin(g)), A(-np.sin(g), np.cos(g))
        t = np.linspace(0, 2 * np.pi, 60)
        r = 0.55 + 0.30 * -np.cos(t)
        pt = np.array([o + d * q + n * 0.22 * np.sin(u) * (0.7 + 0.3 * q) for q, u in zip(r, t)])
        L = np.array([P(x, y, 0.025) for x, y in pt])
        if j in (4, 5):
            stitches("Sk%d" % j, L, dk, r=0.013, on=0.05, off=0.075)
        else:
            stitches("Pt%d" % j, L, th, r=0.036, on=0.105, off=0.030)
            for q in (0.42, 0.58, 0.72):
                a = o + d * q
                tube("Fl%d%g" % (j, q), np.array([P(*(a - n * 0.09), 0.02), P(*a, 0.045), P(*(a + n * 0.09), 0.02)]), 0.026, red("Rf%d%g" % (j, q)), n=6)
        k += 1
    for i in range(7):
        g = 2 * np.pi * i / 6
        q = o + (A(np.cos(g), np.sin(g)) * 0.11 if i < 6 else A(0, 0))
        ball("Kn%d" % i, P(*q, 0.03), 0.055, mat("Kn%d" % i, 0.15, 0.7, line=0.6), 10)
    stem = np.array([P(x, y, 0.025) for x, y in spline(np.array([(-0.12, -0.62, 0), (-0.02, -0.95, 0), (0.02, -1.35, 0)]), 30)[:, :2]])
    stitches("Stm", stem, dk, r=0.030, on=0.11, off=0.03, taper=0.8)
    for s in (-1, 1):
        lf = np.array([P(x, y, 0.025) for x, y in spline(np.array([(-0.02, -1.0, 0), (s * 0.25, -0.86, 0), (s * 0.50, -0.94, 0), (s * 0.28, -1.10, 0), (0.0, -1.06, 0)]), 40)[:, :2]])
        stitches("Lf%d" % s, lf, dk, r=0.022, on=0.08, off=0.03)
    # 게임 바늘: 앞에서 대각선으로 — 끝이 막 다음 꽃잎 자리에 닿는다
    tip = P(0.42, 0.10, 0.10)
    d = unit(A(-0.72, 0.16, 0.62))                 # 자루 → 끝(왼쪽 위)
    R = aim(d, (0.6, -0.95, 0.7))
    ax = R[:, 2]
    at = tip - d * 4.55
    mm = lambda n, t, r=0.3, me=0.5, **kw: mat(n, t, r, me, axis=ax, **dict(dict(sep=0.75), **kw))
    whole("Needle_Main", dict(Silver=mm("Steel", 0.92, crease=False), Brass=mm("Brass", 0.75, line=0.6), DarkWood=mm("DarkWood", 0.45, 0.6, 0, line=0.7), Gem=mm("Gem", 0.9, line=0.6), Thread=mm("Bind", 0.85, 0.8, 0, line=0.4)), R, at,
          keep=lambda V, q: np.hypot(V[:, 0], V[:, 1]) < 0.16 if q == "Thread" else np.ones(len(V), bool))
    N = lambda *p: R @ A(*p) + at
    E = 0.89
    tube("Rd", spline([P(0.30, 0.42, 0.03), P(0.55, 0.62, 0.25), P(1.25, 0.55, 0.55), P(1.75, -0.15, 0.6), N(0.55, 0.25, 1.5), N(0.30, 0.10, E), N(0.10, 0, E), N(-0.12, 0, E), N(-0.35, -0.1, E + 0.25), N(-0.62, -0.1, E + 0.05)], 160), 0.034, red("Rd"), n=8)
