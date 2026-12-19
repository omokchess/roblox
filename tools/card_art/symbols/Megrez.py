# -*- coding: utf-8 -*-
"""메그레즈 — 불씨를 담은 국자(자루에 별 못 셋)"""
import numpy as np
from bloom import A, star, tongue
from lib import OPT, ball, grid, mat, mesh, rock, rot, spline, sstep, tube, unit


def build():
    OPT.update(el=17, az=0, lens=80, sep=11.5, ground=False, fill=0.95, gamma=1.05, sky=0.95, amb=0.42, zj=0.02, crease=0.14)
    iron = mat("Iron", 0.34, 0.32, 0.7, hd=True)
    rimm = mat("Rim", 0.75, 0.3, 0.7, hd=True, sep=0.8)
    coal = mat("Coal", 0.14, 0.8, axis=(0.3, 0.4, 1), sep=0.85)
    hot = mat("Hot", 0.30, 0.8, axis=(0.3, 0.4, 1), sep=0.8, red=True)
    fire = mat("Fire", 0.92, 0.9, hd=True, sep=1.0, crease=False, glow=0.25)
    core = mat("Core", 1.0, 0.9, hatch=False, line=0.6, crease=False, glow=1.0)
    star_m = mat("Star", 1.0, 0.5, hatch=False, line=0.9)
    # 바가지: 두드려 만든 쇠(망치 자국), 말린 테, 왼쪽에 따르는 부리
    a = np.linspace(0, 2 * np.pi, 280, endpoint=False)[None]
    prof = spline([(0.02, 0.0, 0), (0.42, 0.03, 0), (0.86, 0.24, 0), (1.16, 0.66, 0), (1.28, 1.15, 0), (1.31, 1.62, 0), (1.25, 1.63, 0), (1.16, 1.25, 0), (1.00, 0.80, 0)], 240)
    s = np.linspace(0, 1, 240)[:, None]
    lipp = np.exp(-((np.angle(np.exp(1j * (a - np.pi * 1.06)))) / 0.30) ** 2) * sstep(0.35, 0.62, s)
    r = prof[:, :1] + 0.10 * lipp
    P = np.stack([r * np.cos(a), r * np.sin(a), prof[:, 1:2] + 0.05 * lipp], -1)
    dent = np.cos(a * 14 + np.round(prof[:, 1:2] * 5.5) * 1.6) * np.cos(prof[:, 1:2] * 5.5 * 2 * np.pi)
    P *= 1 + 0.010 * (dent * (s < 0.6))[..., None] * A(1, 1, 0)
    tilt = rot((1, 0, 0), 5)
    grid("Bowl", P @ tilt.T, iron, cu=True, hd="u")
    i = 148
    rim = np.stack([(r[i] + 0.02) * np.cos(a[0]), (r[i] + 0.02) * np.sin(a[0]), 0 * a[0] + 1.63 + 0.05 * lipp[i]], -1)
    tube("RimT", rim @ tilt.T, 0.055, rimm, closed=True, n=14)
    # 자루: 납작한 쇠띠가 북두 자루처럼 꺾여 오르다 끝에서 고리로 말린다
    hp = [(1.16, 0.05, 0.85), (1.38, 0.02, 1.55), (1.60, 0.0, 2.45), (1.98, 0.0, 3.30), (2.58, 0.0, 3.95), (3.10, 0.0, 4.12)]
    c = spline(hp, 160)
    T = unit(np.gradient(c, axis=0))
    Y = np.tile(A(0.22, -1.0, 0.10), (160, 1))
    S = unit(np.cross(T, Y))
    N = np.cross(S, T)
    w = np.interp(np.linspace(0, 1, 160), [0, 0.12, 0.3, 0.75, 0.95, 1], [0.27, 0.22, 0.135, 0.165, 0.21, 0.19])
    ring = [(-1, -0.5), (-0.8, -1), (0, -1.25), (0.8, -1), (1, -0.5), (1, 0.6), (-1, 0.6)]
    G = np.array([[c[k] + S[k] * w[k] * p + N[k] * -0.05 * q for p, q in ring] for k in range(160)])
    grid("Handle", G, iron, cu=True, hd="v", smooth=False)
    q = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    tube("Loop", np.stack([3.35 + 0.25 * np.cos(q), 0 * q, 4.15 + 0.25 * np.sin(q)], -1), 0.075, rimm, closed=True, n=14)
    for k, t in enumerate((0.36, 0.58, 0.82)):                                         # 별 못(자루 별 셋)
        j = int(t * 159)
        p = star(4, 0.26, 0.085, 10)
        V = c[j] + p[:, :1] * A(1, 0, 0) + p[:, 1:] * A(0, 0, 1) + A(0.0, -0.20, 0)
        mesh("St%d" % k, V, [tuple(range(len(V)))], star_m, smooth=False, solid=0.05)
    for k, (x, z) in enumerate(((1.28, 1.16), (1.36, 1.46))):
        ball("Riv%d" % k, (x, -0.16, z), 0.055, rimm, 12)
    # 불씨: 숯덩이들, 앞의 몇은 벌겋다
    rng = np.random.default_rng(4)
    for k in range(17):
        an, rr = k * 2.4, 0.96 * np.sqrt((k + 0.4) / 17)
        p = A(rr * np.cos(an), rr * np.sin(an), 1.60 + 0.24 * (1 - rr) + rng.uniform(-0.03, 0.06))
        front = p[1] < -0.30
        rock("Coal%d" % k, p, 0.34 + rng.uniform(-0.03, 0.06), hot if front and abs(p[0]) < 0.75 else coal, 50 + k, sq=(1, 1, 0.85))
    # 불길: 뒤는 크고 앞은 작다. 모두 한 바람에 왼쪽으로 쏠렸다 끝이 되감긴다
    W = [0.16, 0.30, 0.34, 0.25, 0.15, 0.07, 0.004]
    def lick(nm, x, y, h, k, sw, m, z0=1.58):
        tongue(nm, [(x, y, z0), (x - 0.10 * sw, y, z0 + 0.22 * h), (x - 0.02 * sw, y, z0 + 0.45 * h), (x + 0.26 * sw, y, z0 + 0.68 * h), (x + 0.16 * sw, y, z0 + 0.86 * h), (x - 0.16 * sw, y, z0 + h)], W, m, k=k)
    for k, (x, y, h, wk, sw) in enumerate(((-0.15, 0.55, 2.60, 1.45, 1.3), (-0.72, 0.50, 1.75, 1.15, 1.0), (0.58, 0.52, 1.55, 1.15, -1.1), (0.22, 0.15, 1.60, 1.15, -1.0), (-0.42, 0.10, 1.30, 1.0, 1.0), (0.85, 0.2, 0.95, 0.75, 0.8), (-0.90, 0.2, 0.95, 0.75, -0.8))):
        lick("Fl%d" % k, x, y, h, wk, sw, fire)
    for k, (x, y, h, wk, sw) in enumerate(((-0.02, 0.45, 1.75, 0.62, 1.1), (-0.40, 0.02, 0.72, 0.5, 0.8), (0.22, 0.06, 0.95, 0.55, -0.8))):
        lick("Co%d" % k, x, y, h, wk, sw, core)
    for k, (x, z, r) in enumerate(((-0.95, 3.55, 0.06), (0.45, 4.00, 0.05), (-1.30, 2.95, 0.045), (0.85, 3.55, 0.04), (-0.75, 4.15, 0.045))):
        tongue("Sp%d" % k, [(x, 0, z - r * 2), (x + r * 0.3, 0, z), (x - r * 0.4, 0, z + r * 2.6)], [0.3, 1.0, 0.02], core, k=r, ns=20, nt=9)
