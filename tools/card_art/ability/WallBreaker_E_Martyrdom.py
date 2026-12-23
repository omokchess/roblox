# -*- coding: utf-8 -*-
"""순교 — 방석 위에 놓인 관과 그 앞에 엇갈린 종려 가지 둘. 쓰러진 이의 몫은 사라지지 않는다"""
from workshop import *


def build():
    look(el=13, side=0.70, fill=0.94)
    br, br2 = brass("Br", 0.85, crease=False), brass("Br2", 0.5)
    lf = mat("Leaf", 0.44, 0.6, hd=True, sep=0.8, crease=False)
    vel = mat("Vel", 0.24, 0.9, hd=True, sep=0.85, crease=False)
    gem = mat("Gem", 0.98, 0.2, hatch=False, glow=0.6, line=0.8)
    pillow("Pw", (0, 0.35, 0.42), rot((1, 0, 0), 4), 2.7, 2.0, 0.80, vel, mat("Cd", 0.85, 0.7, hd=True), seed=3)
    for s in (-1, 1):
        tassel("Ts%d" % s, (s * 1.34, -0.62, 0.38), 0.50, red("Ts%d" % s), (s * 0.7, -0.4, -0.5))
    # 관: 테와 여섯 봉우리
    o = A(0, 0.30, 0.86)
    n = 160
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    k = 7
    top = 0.50 + 0.56 * np.abs(np.cos(a * k / 2 + np.pi / 2 * 0 + np.pi * k / 4)) ** 2.2
    t = np.linspace(0, 1, 24)[:, None]
    r = 0.80 + 0.14 * t
    z = t * top[None]
    for i, d in enumerate((0.0, -0.05)):
        grid("Cw%d" % i, np.stack([(r + d) * np.cos(a), (r + d) * np.sin(a), z], -1) + o, br if i == 0 else br2, cu=True, hd="u")
    for z0 in (0.05, 0.40):
        hoop("Rg%g" % z0, o + A(0, 0, z0), FLAT, 0.815 + 0.10 * z0, 0.050, br2, 120)
    for i in range(k):                             # 봉우리 구슬과 테의 보석
        g = 2 * np.pi * i / k - np.pi * 0.5
        e = A(np.cos(g), np.sin(g), 0)
        ball("Tp%d" % i, o + e * 0.95 + A(0, 0, 1.13), 0.088, br, 16)
    for i in range(14):
        g = 2 * np.pi * i / 14 - np.pi * 0.5
        ball("Gm%d" % i, o + A(np.cos(g), np.sin(g), 0) * 0.86 + A(0, 0, 0.22), 0.078, gem if i % 2 else red("Gm%d" % i, hd=False, axis=(1, 0, 0)), 14)
    # 종려 가지 둘: 깃꼴로 갈라진 잎
    for s in (-1, 1):
        line = spline([(s * -0.55, -1.02 - 0.10 * (s > 0), 0.10), (s * 0.10, -1.10 - 0.10 * (s > 0), 0.24), (s * 0.95, -1.00, 0.52), (s * 1.62, -0.85, 1.05), (s * 1.92, -0.75, 1.62)], 80)
        tube("Rb%d" % s, line, np.linspace(0.055, 0.022, 80), lf, n=8)
        T = np.gradient(line, axis=0)
        for j in range(17):
            i = 20 + int(56 * j / 16)
            p, d = line[i], unit(T[i])
            u = unit(np.cross(A(0, -1, 0), d))
            L = 0.62 * np.sin(np.pi * (0.22 + 0.70 * j / 16)) + 0.10
            for q in (-1, 1):
                v = unit(d * 1.0 + u * q * 0.95)
                e = p + v * L + A(0, -0.03, -0.05)
                strip("Lf%d_%d_%d" % (s, j, q), [p, p + v * L * 0.5 + A(0, -0.05, 0.02), e], np.cross(v, A(0, -1, 0.15)), [0.02, 0.048, 0.004], lf, n=24, solid=0.012)
    bow("Bw", (0, -1.30, 0.26), 0.44, red("Bw"), tails=((-0.55, -0.42), (0.55, -0.40)))
