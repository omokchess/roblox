# -*- coding: utf-8 -*-
"""깊은 상처 — 가시가 굵은 장미 한 송이. 꽃은 먹으로만 그리고, 붉은 것은 줄기에 맨 리본뿐"""
import numpy as np
from bloom import flower, frame, sheet
from lib import OPT, lathe, mat, spline, tube, unit
from props import A, basis, bow, look


def build():
    look(el=8, side=0.70, fill=0.94, ground=False, crease=0.2)
    pet = mat("Petal", 0.72, 0.7, hd=True, sep=0.85, crease=False)
    pet2 = mat("PetalIn", 0.48, 0.7, hd=True, sep=0.8, crease=False)
    grn = mat("Green", 0.40, 0.7, hd=True, sep=0.8, crease=False)
    stem = mat("Stem", 0.50, 0.7, hd=True, sep=0.85, crease=False)
    thorn = mat("Thorn", 0.26, 0.5, hd=True, sep=0.75)
    red = mat("Ribbon", 0.36, 0.7, hd=True, red=True, sep=0.75, crease=False)
    c = spline([(0.62, 0, -2.75), (0.40, 0, -1.9), (0.02, 0, -1.0), (-0.16, 0, -0.2), (-0.02, -0.04, 0.55), (0.10, -0.10, 0.92)], 160)
    tube("Stem", c, np.interp(np.linspace(0, 1, 160), [0, 0.02, 0.9, 1], [0.105, 0.095, 0.080, 0.10]), stem, n=18)
    lathe("Cut", [(0.10, -0.02), (0.11, 0.02), (0.001, 0.03)], pet, n=24, at=c[0], R=basis(c[0] - c[4], A(1, 0, 0)))
    # 가시: 밑이 넓고 끝이 아래로 굽은 갈고리(손 자리)
    for i, (k, s, L) in enumerate(((22, -1, 0.40), (40, 1, 0.44), (62, -1, 0.46), (84, 1, 0.42), (103, -1, 0.38), (122, 1, 0.34))):
        t = unit(c[k + 1] - c[k - 1])
        n = unit(A(-t[2], 0, t[0])) * (1 if A(-t[2], 0, t[0])[0] * s > 0 else -1)
        q = spline([c[k] + n * 0.03, c[k] + n * (0.10 + L * 0.35) + t * 0.05, c[k] + n * (0.08 + L * 0.8) + t * 0.0, c[k] + n * (0.06 + L) - t * 0.13], 30)
        tube("Th%d" % i, q, np.interp(np.linspace(0, 1, 30), [0, 0.3, 1], [0.155, 0.075, 0.002]), thorn, n=14, flat=0.7)
    # 잎 두 자루(잎 셋씩, 톱니)
    for i, (k, s) in enumerate(((52, 1), (74, -1))):
        p = c[k]
        a = [p, p + A(s * 0.35, -0.08, 0.14), p + A(s * 0.68, -0.14, 0.20)]
        tube("Pet%d" % i, spline(a, 30), 0.032, stem, n=8)
        for j, (o, d, L) in enumerate(((2, A(s * 1, -0.10, 0.10), 0.86), (1, A(s * 0.45, -0.15, 0.90), 0.62), (1, A(s * 0.75, -0.20, -0.72), 0.62))):
            d = unit(d)
            q = a[o]
            sheet("Lf%d%d" % (i, j), [q, q + d * L * 0.35 + A(0, -0.03, 0.03), q + d * L * 0.7 + A(0, -0.03, 0.02), q + d * L + A(0, 0, -0.06)], (0, -1, 0.35), [0.02, 0.25, 0.26, 0.15, 0.01], grn if j else pet2, vein=42, ridge=0.014, saw=0.13, nsaw=11, cup=0.2, seed=3 * i + j)
    # 꽃: 안쪽부터 말린 봉오리 → 벌어진 바깥 잎
    H = c[-1]
    ax = A(0.10, -0.62, 0.78)
    flower("Sep", H, ax, 5, [(0.05, 0.0), (0.30, -0.02), (0.55, -0.14), (0.78, -0.36)], [0.10, 0.13, 0.10, 0.01], grn, phase=20, jit=0.4, seed=2, vein=30)
    flower("P4", H, ax, 5, [(0.08, 0.0), (0.46, 0.10), (0.78, 0.36), (0.98, 0.60), (1.22, 0.62)], [0.16, 0.48, 0.66, 0.62, 0.34], pet, phase=10, jit=0.5, seed=5, cup=-0.10, wave=0.08, blunt=0.35, vein=14)
    flower("P3", H, ax, 5, [(0.06, 0.02), (0.36, 0.16), (0.58, 0.46), (0.68, 0.76), (0.86, 0.90)], [0.14, 0.40, 0.54, 0.50, 0.28], pet, phase=46, jit=0.5, seed=8, cup=-0.18, wave=0.06, blunt=0.35, vein=14)
    flower("P2", H, ax, 4, [(0.05, 0.05), (0.24, 0.22), (0.38, 0.56), (0.42, 0.86), (0.52, 1.02)], [0.12, 0.32, 0.42, 0.38, 0.20], pet, phase=15, jit=0.5, seed=12, cup=-0.35, wave=0.04, blunt=0.35, vein=14)
    flower("P1", H, ax, 3, [(0.04, 0.10), (0.14, 0.30), (0.21, 0.64), (0.22, 0.96), (0.27, 1.10)], [0.10, 0.22, 0.28, 0.26, 0.14], pet2, phase=60, jit=0.4, seed=15, cup=-0.55, blunt=0.35, vein=14)
    flower("P0", H, ax, 3, [(0.02, 0.2), (0.07, 0.5), (0.09, 0.9), (0.08, 1.12)], [0.08, 0.14, 0.16, 0.08], pet2, phase=0, jit=0.3, seed=18, cup=-0.7, blunt=0.35, vein=14)
    bow("Bow", c[31] + A(0, -0.16, 0), 0.62, red, tails=((-0.62, -0.80), (0.60, -0.62)))
