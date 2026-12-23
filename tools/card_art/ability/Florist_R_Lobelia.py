# -*- coding: utf-8 -*-
"""로벨리아 — 사슬에 매단 화분에서 넘쳐 늘어진 잔꽃"""
import numpy as np
from bloom import flower, sheet
from gear import links
from greenery import field, greens, stem
from lib import ball, lathe, mat, spline, tube, unit
from props import A, iron, red


def build():
    field(el=8, side=0.64, fill=0.95)
    g = greens()
    fe = iron("Chain", 0.24)
    m = mat("Basin", 0.44, 0.7, axis=(0, 0, 1), sep=0.95)
    lathe("Pot", [(0.001, -0.62), (0.30, -0.60), (0.62, -0.42), (0.86, -0.08), (0.95, 0.30), (1.02, 0.32), (1.02, 0.48), (0.94, 0.50), (0.001, 0.42)], m, n=120)
    lathe("Bd", [(0.955, 0.335), (1.055, 0.35), (1.055, 0.455), (0.955, 0.465)], red("Bd"), n=110)
    ball("Kb", A(0, 0, -0.68), 0.10, m, 14)
    H = A(0, 0, 2.65)
    for i in range(3):
        a = np.radians(-90 + 60 + 120 * i)
        links("Ch%d" % i, np.linspace(A(0.98 * np.cos(a), 0.98 * np.sin(a), 0.48), H, 30), fe, L=0.21, W=0.13, r=0.024)
    a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    tube("Rg", H + np.stack([0.14 * np.cos(a), 0 * a, 0.12 + 0.14 * np.sin(a)], -1), 0.036, fe, closed=True, n=10)
    tube("Hk", spline([H + A(0.0, 0, 0.22), H + A(0.20, 0, 0.42), H + A(0.02, 0, 0.66), H + A(-0.20, 0, 0.52)], 30), 0.045, fe, n=12)
    LN = [(0.02, 0.0), (0.12, 0.05), (0.25, 0.04)]
    k = 0
    rng = np.random.default_rng(5)
    # 늘어진 줄기: 끝 자리와 길이는 손으로
    for i, (ang, L, out) in enumerate(((-176, 1.40, 0.34), (-158, 1.80, 0.40), (-140, 1.25, 0.34), (150, 1.0, 0.30), (30, 1.0, 0.30), (-42, 1.30, 0.34), (-22, 1.75, 0.40), (-4, 1.35, 0.34))):
        w = np.radians(ang)
        d = A(np.cos(w), np.sin(w), 0)
        c = stem("Tr%d" % i, [d * 0.72 + A(0, 0, 0.46), d * 0.98 + A(0, 0, 0.66), d * (1.02 + out * 0.6) + A(0, 0, 0.45), d * (1.02 + out) + A(0, 0, 0.46 - L * 0.5), d * (1.0 + out * 0.9) + A(0.06 * np.sin(i * 2), 0, 0.46 - L)], [0.024, 0.014], g.st, n=60)
        for j in range(10, 60, 11):
            p = c[j]
            s = 1 if (j // 11) % 2 else -1
            o = unit(d * 0.5 + A(s * 0.45, -0.75, 0.10))
            q = p + o * 0.10
            f = 1.75 - 0.6 * j / 60
            m_ = g.w if (i + j // 11) % 4 else g.g
            for t, (an, wd) in enumerate(((-90, 0.085), (-38, 0.08), (-142, 0.08), (62, 0.038), (118, 0.038))):      # 아래 셋은 넓고 위 둘은 가늘다
                from bloom import frame
                R = frame(o, ref=(1, 0, 0))
                R = np.stack([unit(np.cross(A(0, 0, 1), o)), unit(np.cross(o, np.cross(A(0, 0, 1), o))), o], 1)
                b = np.radians(an)
                e = R @ A(np.cos(b), np.sin(b), 0)
                sheet("Fl%d_%d" % (k, t), [q, q + (e * 0.12 + o * 0.045) * f, q + (e * 0.26 + o * 0.02) * f], o, np.array([0.02, wd, wd * 1.1, wd * 0.5]) * f, m_, blunt=0.3, cup=-0.15, ridge=0.006, ns=14, nt=9, solid=0.012)
            ball("Fe%d" % k, q + o * 0.03, 0.028 * f, g.eye, 8)
            if s > 0:
                e = unit(A(-s * 0.8, -0.3, 0.1))
                sheet("Lf%d" % k, [p, p + e * 0.12, p + e * 0.27], o, [0.01, 0.05, 0.04, 0.004], g.lf, ridge=0.006, ns=14, nt=9)
            k += 1
    # 위로 부푼 덤불
    for i in range(22):
        w, q = i * 2.39996, 0.92 * np.sqrt((i + 0.5) / 22)
        z = 0.62 + 0.52 * (1 - q ** 2) + rng.uniform(-0.04, 0.05)
        p = A(q * np.cos(w), q * np.sin(w), z)
        o = unit(p * A(0.6, 0.6, 0.5) + A(0, -0.8, 0.1))
        if i % 3 == 2:
            for s in (-1, 1):
                e = unit(A(s * 0.7, -0.2, 0.7))
                sheet("Tl%d%d" % (i, s), [p, p + e * 0.15, p + e * 0.33], o, [0.01, 0.065, 0.055, 0.004], g.lf, ridge=0.006, ns=16, nt=9)
        flower("Tf%d_" % i, p + o * 0.05, o, 5, LN, [0.03, 0.075, 0.09, 0.045], g.w if i % 3 else g.g, phase=i * 30, jit=0.3, seed=i, cup=-0.15, blunt=0.3, ridge=0.006, ns=20, nt=11, k=1.55)
        ball("Te%d" % i, p + o * 0.09, 0.046, g.eye, 8)
    ball("Core", A(0, 0.1, 0.45), 0.72, mat("Core", 0.05, 1.0, axis=(0, 0, 1)), 24, sq=(1.1, 1, 0.75))
