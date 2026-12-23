# -*- coding: utf-8 -*-
"""동백 — 윤나는 잎 사이의 동백 한 송이와 전정가위"""
import numpy as np
from bloom import flower
from greenery import field, greens, leaf, stamens, stem
from lib import ball, lathe, mat, spline, tube, unit
from props import A, cutout, iron, red, rope


def build():
    field(el=40, side=0.70, fill=0.94, ground=True)
    g = greens()
    C, ax = A(-0.10, 0.72, 0.62), unit(A(0.0, -0.62, 0.80))
    bark = mat("Bark", 0.28, 0.9, hd=True, sep=0.85, crease=False)
    stem("Tw", [(1.75, 1.15, 0.12), (1.05, 1.05, 0.20), (0.40, 0.85, 0.30), C - ax * 0.2], [0.085, 0.075], bark)
    W = [0.06, 0.28, 0.34, 0.22, 0.010]
    for i, (a, L, z, m) in enumerate(((100, 1.40, 0.22, g.lf), (152, 1.42, 0.12, g.lf), (196, 1.36, 0.06, g.lt), (242, 1.32, 0.05, g.lf), (296, 1.30, 0.05, g.lf), (48, 1.34, 0.25, g.lt), (12, 1.42, 0.10, g.lf))):
        t = np.radians(a)
        d = A(np.cos(t), np.sin(t), 0)
        b = A(C[0], C[1], 0.30) + d * 0.35
        leaf("Lf%d" % i, [b, b + d * L * 0.35 + A(0, 0, 0.12), b + d * L * 0.7 + A(0, 0, 0.02 + z * 0.3), A(*(b + d * L)[:2], 0.06 + z * 0.3)], (0, -0.1, 1), W, m, g.mid, k=1.05, saw=0.05, nsaw=16)
    for j, (n, r, z, w, m, ph) in enumerate(((6, 0.98, 0.0, 0.50, g.w, 0), (6, 0.80, 0.14, 0.43, g.w, 30), (5, 0.60, 0.26, 0.36, g.w, 8))):
        flower("P%d_" % j, C, ax, n, [(0.06, z), (r * 0.45, z + 0.04), (r * 0.82, z + 0.18), (r, z + 0.30)], [w * 0.4, w * 0.9, w, w * 0.7], m, phase=ph, jit=0.4, seed=j, cup=0.30, blunt=0.30, notch=0.05, vein=7, ridge=0.008, ns=46, nt=27)
    lathe("Tb", [(0.001, 0.20), (0.15, 0.22), (0.19, 0.50), (0.001, 0.44)], g.st, n=40, at=C, R=np.stack([A(1, 0, 0), np.cross(ax, A(1, 0, 0)), ax], 1))
    stamens("Sm", C + ax * 0.30, ax, 24, 0.22, 0.34, g.st, g.dot, th=0.014, tip=0.036)
    # 전정가위: 앞에 가로로 누웠다. 날은 오른쪽, 손잡이 끝에 붉은 고리끈
    K, P0, th = 1.30, A(0.42, -1.02, 0.12), 8
    st = iron("Steel", 0.96, axis=(1, 0.5, 0), sep=1.15)
    hd = iron("Grip", 0.46, axis=(1, 1, 0), sep=0.95)
    R = lambda a: np.array([[np.cos(np.radians(a)), -np.sin(np.radians(a)), 0], [np.sin(np.radians(a)), np.cos(np.radians(a)), 0], [0, 0, 1.0]])
    k = lambda P: [(x * K, y * K) for x, y in P]
    cutout("Bl", k([(-0.10, -0.14), (0.20, -0.17), (0.62, -0.12), (1.02, 0.12), (0.60, 0.13), (0.15, 0.15), (-0.10, 0.12)]), 0.035, st, R=R(th + 20), at=P0 + A(0, 0, 0.09))
    cutout("Hk", k([(-0.10, -0.12), (0.15, -0.15), (0.46, -0.04), (0.74, -0.10), (0.90, -0.24), (0.96, -0.04), (0.74, 0.12), (0.40, 0.17), (0.10, 0.15), (-0.10, 0.12)]), 0.04, st, R=R(th - 20), at=P0)
    ball("Pv", P0 + A(0, 0, 0.16), 0.11, hd, 18, sq=(1, 1, 0.6))
    E = []
    for s in (1, -1):
        r = R(th + 180 - 20 * s)
        c = spline([P0 + r @ A(x, y * s, 0) * K for x, y in ((-0.05, 0.0), (0.40, -0.02), (0.92, 0.06), (1.36, 0.02), (1.56, -0.08))], 60)
        tube("Gr%d" % s, c, np.interp(np.linspace(0, 1, 60), [0, 0.2, 0.8, 1], [0.085, 0.10, 0.125, 0.09]), hd, n=18)
        E.append(c[-3])
    rope("Lp", spline([E[0] + A(0.10, 0.14, 0.02), E[0] + A(-0.12, 0.08, 0.10), (E[0] + E[1]) / 2 + A(-0.42, 0, -0.02), E[1] + A(-0.12, -0.04, 0.10), E[1] + A(0.10, -0.14, 0.02)], 80), 0.050, red("Lp"))
