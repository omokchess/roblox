# -*- coding: utf-8 -*-
"""브릴란테 — 촛불이 모두 켜진 수정 샹들리에"""
import numpy as np
from lib import OPT, ball, lathe, mat, rot, spline, tube


def drop(name, at, L, r, m, seed=0):
    """면을 깎은 수정 방울(위 작은 구슬 + 아래 길쭉한 육각)"""
    at = np.asarray(at, np.float64)
    ball(name + "b", at - [0, 0, 0.035], 0.036, m, 10)
    lathe(name, [(0.004, 0), (r * 0.5, -L * 0.22), (r, -L * 0.60), (r * 0.55, -L * 0.85), (0.004, -L)], m, n=6, at=at - [0, 0, 0.06],
          R=rot((0, 0, 1), 15 + seed * 23), smooth=False)


def chain(name, a, b, sag, m, r=0.048, gap=0.112):
    """구슬 줄(늘어짐 sag)"""
    t = np.linspace(0, 1, 200)
    p = np.asarray(a) + np.outer(t, np.asarray(b) - np.asarray(a))
    p[:, 2] -= sag * 4 * t * (1 - t)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    n = max(3, int(s[-1] / gap))
    for i in range(1, n):
        q = [np.interp(s[-1] * i / n, s, p[:, k]) for k in range(3)]
        ball("%s%d" % (name, i), q, r, m, 12)
    return p[100]


def build():
    OPT.update(el=13, az=0, lens=75, sep=10.5, ground=False, fill=0.95, gamma=1.25, sky=0.9, amb=0.45, zj=0.03, line=0.82, crease=0.2)
    brass = mat("Brass", 0.55, 0.28, 0.8, hd=True, sep=0.85)
    glass = mat("Glass", 0.85, 0.15, 0.35, axis=(0, 0, 1), sep=0.8)
    bead = mat("Bead", 0.95, 0.3, axis=(0, 0, 1), sep=0.75, line=0.85)
    wax = mat("Wax", 0.95, 0.8, hd=True, sep=0.8)
    flame = mat("Flame", 1.0, 1.0, hatch=False, glow=2.0, line=1.1)
    ray = mat("Ray", 0.0, 1.0, hatch=False, line=0.30)
    ruby = mat("Ruby", 0.16, 0.2, axis=(0, 0, 1), red=True, sep=0.8)

    # 고리·가운데 기둥(위에서 아래로)
    tube("Ring", np.array([(0.15 * np.cos(a), 0, 2.50 + 0.15 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 40, endpoint=False)]), 0.036, brass, closed=True)
    lathe("Canopy", [(0.03, 2.36), (0.07, 2.32), (0.06, 2.26), (0.16, 2.20), (0.30, 2.08), (0.33, 2.03), (0.10, 2.00), (0.05, 1.96)], brass)
    lathe("Crown", [(0.05, 2.0), (0.05, 1.80), (0.12, 1.74), (0.07, 1.68), (0.30, 1.60), (0.56, 1.60), (0.60, 1.56), (0.55, 1.51), (0.20, 1.47), (0.08, 1.40)], brass)
    lathe("Orb", [(0.07, 1.42), (0.25, 1.30), (0.36, 1.10), (0.36, 0.98), (0.25, 0.78), (0.08, 0.68)], glass, n=10, smooth=False)
    lathe("Neck", [(0.08, 0.70), (0.20, 0.64), (0.22, 0.58), (0.10, 0.52), (0.09, 0.42)], brass)
    lathe("Urn", [(0.09, 0.44), (0.30, 0.34), (0.38, 0.18), (0.28, -0.02), (0.14, -0.12)], glass, n=12, smooth=False)
    lathe("Hub", [(0.14, -0.08), (0.44, -0.12), (0.50, -0.20), (0.46, -0.30), (0.36, -0.42), (0.18, -0.54), (0.10, -0.58), (0.14, -0.66), (0.06, -0.72)], brass)
    ball("Ball", (0, 0, -0.80), 0.10, brass, 20)
    lathe("Ruby", [(0.01, -0.90), (0.10, -1.00), (0.17, -1.18), (0.10, -1.34), (0.004, -1.46)], ruby, n=7, smooth=False)

    n = 6
    tips = []
    for k in range(n):
        a = np.radians(13 + 60 * k)
        R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
        g = lambda r, z: R @ np.array([r, 0, z])
        arm = spline([(0.42, 0, -0.22), (0.85, 0, -0.50), (1.40, 0, -0.52), (1.90, 0, -0.26), (2.16, 0, 0.10), (2.18, 0, 0.30)], 70)
        tube("Arm%d" % k, arm @ R.T, np.interp(np.linspace(0, 1, 70), [0, 0.5, 1], [0.072, 0.058, 0.05]), brass, n=14)
        curl = spline([(1.62, 0, -0.44), (1.50, 0, -0.16), (1.24, 0, -0.06), (1.10, 0, -0.22), (1.24, 0, -0.32), (1.33, 0, -0.22)], 50)
        tube("Curl%d" % k, curl @ R.T, np.linspace(0.042, 0.026, 50), brass, n=10)
        c = g(2.18, 0)
        lathe("Dish%d" % k, [(0.05, 0.28), (0.14, 0.31), (0.30, 0.40), (0.32, 0.43), (0.29, 0.43), (0.12, 0.37), (0.02, 0.36)], brass, at=c, n=48)
        lathe("Cup%d" % k, [(0.06, 0.36), (0.12, 0.42), (0.13, 0.50), (0.10, 0.52)], brass, at=c, n=32)
        lathe("Wax%d" % k, [(0.001, 0.50), (0.082, 0.50), (0.080, 0.98), (0.062, 1.01), (0.001, 1.00)], wax, at=c, n=28)
        fl = [(0.002, 1.01), (0.060, 1.06), (0.098, 1.15), (0.088, 1.25), (0.045, 1.38), (0.002, 1.52)]
        lathe("Flame%d" % k, fl, flame, at=c, n=28, smooth_prof=40)
        for j, w in enumerate((-70, -35, 0, 35, 70)):
            if (k, j) in ((0, 0), (4, 0), (5, 4), (1, 0), (1, 1), (4, 3), (4, 4), (3, 4), (2, 4)):
                continue                                 # 다른 초·기둥과 겹치는 빛살은 뺀다
            w = np.radians(w)
            d = np.array([np.sin(w), 0, np.cos(w)])
            o = c + np.array([0, 0, 1.22])
            tube("Ray%d_%d" % (k, j), np.array([o + d * 0.37, o + d * 0.46, o + d * 0.56]), [0.004, 0.006, 0.003], ray, n=6)
        for j in range(5):
            b = np.radians(72 * j + 20)
            drop("Dr%d_%d" % (k, j), c + [0.27 * np.cos(b), 0.27 * np.sin(b), 0.39], 0.30, 0.068, glass, j)
        tips.append(c)
        chain("Up%d_" % k, g(0.56, 1.54), g(2.02, 0.42), 0.34, bead)
    for k in range(n):
        a, b = tips[k], tips[(k + 1) % n]
        mid = chain("Sw%d_" % k, a * 0.93 + [0, 0, 0.30], b * 0.93 + [0, 0, 0.30], 0.46, bead)
        drop("Big%d" % k, mid - [0, 0, 0.04], 0.44, 0.10, glass, k)
