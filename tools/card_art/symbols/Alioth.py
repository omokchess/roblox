# -*- coding: utf-8 -*-
"""알리오스 — 불꼬리를 끄는 혜성(바위 머리를 감싸고 뒤로 흐르는 불길)"""
import numpy as np
from bloom import A, star, tongue
from lib import OPT, fbm3, grid, mat, mesh, sstep, unit


def build():
    OPT.update(el=0, az=0, lens=90, sep=11.5, ground=False, fill=0.95, gamma=1.05, sky=0.9, amb=0.42, zj=0.03, crease=0.16)
    stone = mat("Stone", 0.34, 0.9, axis=unit([0.5, 0.3, 1]), sep=0.85)
    fire = mat("Fire", 0.90, 0.9, hd=True, sep=1.0, crease=False, glow=0.2)
    core = mat("Core", 1.0, 0.9, hatch=False, line=0.7, crease=False, glow=1.0)
    red = mat("Red", 0.34, 0.9, hd=True, sep=0.8, red=True, crease=False)
    star_m = mat("Star", 1.0, 0.9, hatch=False, line=0.8)
    e, f = unit([0.83, 0, 0.56]), unit([-0.56, 0, 0.83])                              # 꼬리 쪽, 그 옆
    at = lambda u, v, y: e * u + f * v + A(0, y, 0)
    # 머리: 얽은 바위
    v = np.linspace(0, np.pi, 160)[:, None]
    u = np.linspace(0, 2 * np.pi, 320, endpoint=False)[None]
    D = np.stack([np.sin(v) * np.cos(u), np.sin(v) * np.sin(u), np.cos(v) + 0 * u], -1)
    r = 1.0 + 0.10 * fbm3(D, 1.5, 3) + 0.03 * fbm3(D, 5.0, 8)
    for c, s, d in (((-0.5, -0.8, 0.35), 0.36, 0.15), ((0.25, -0.95, -0.15), 0.26, 0.12), ((-0.35, -0.85, -0.45), 0.22, 0.10), ((0.45, -0.75, 0.5), 0.20, 0.09), ((-0.05, -0.8, 0.75), 0.15, 0.07), ((0.05, -0.75, -0.72), 0.16, 0.08), ((-0.85, -0.5, -0.05), 0.15, 0.07)):
        q = np.linalg.norm(D - unit(c), axis=-1) / s
        r -= d * (1 - sstep(0.5, 1.0, q)) - 0.35 * d * np.exp(-((q - 1.08) / 0.16) ** 2)
    grid("Head", D * r[..., None], stone, cu=True)
    W = [0.06, 0.24, 0.34, 0.30, 0.30, 0.22, 0.12, 0.004]
    # 감싸는 불길: 앞머리에서 갈라져 옆을 타고 뒤로(위쪽 +, 아래쪽 -)
    def wrap(nm, sg, a0, gap, L, k, y, m, wob=1.0, off=0.0, wd=W):
        R = 1.0 + gap
        a = np.radians(np.linspace(a0, 92, 4))
        p = [at(-R * np.cos(q), sg * R * np.sin(q), y) for q in a]
        n = 5
        for j in range(1, n + 1):
            t = j / n
            p.append(at(0.15 + L * t, sg * (R * (1 - 0.55 * t) + off * t + 0.20 * wob * np.sin(t * 7.5 + (0 if sg > 0 else 1.4)) * t ** 0.5), y))
        tongue(nm, p, wd, m, k=k, ns=150)
    wrap("Up2", 1, 10, 0.42, 4.6, 1.00, 0.55, fire, off=0.75)
    wrap("Dn2", -1, 14, 0.42, 4.0, 1.00, 0.60, fire, off=-0.80)
    wrap("Up1", 1, 4, 0.16, 3.1, 0.80, 0.30, fire, 0.8, off=0.10)
    wrap("Dn1", -1, 4, 0.16, 2.7, 0.80, 0.34, fire, 0.8, off=-0.15)
    wrap("RdU", 1, -6, 0.02, 1.25, 0.46, -0.10, red, 0.4, off=-0.15, wd=[0.05, 0.30, 0.42, 0.36, 0.24, 0.14, 0.06, 0.004])
    # 뒤로 곧게 흐르는 긴 혀
    def back(nm, v0, v1, L, k, y, m, ph, u0=0.2):
        t = np.linspace(0, 1, 8)
        tongue(nm, [at(u0 + L * q, v0 + (v1 - v0) * q + 0.24 * np.sin(q * 8 + ph) * q ** 0.6, y) for q in t], [0.30, 0.36, 0.34, 0.30, 0.24, 0.17, 0.09, 0.004], m, k=k, ns=150)
    back("B0", 0.05, 0.35, 6.6, 1.25, 0.80, fire, 0.3)
    back("B1", 0.55, 1.25, 5.2, 1.05, 0.95, fire, 2.0)
    back("B2", -0.50, -0.55, 5.4, 1.05, 0.98, fire, 3.6)
    back("B3", -0.85, -1.45, 3.6, 0.85, 1.10, fire, 5.0)
    back("B4", 0.90, 1.75, 3.5, 0.80, 1.10, fire, 0.9)
    back("C0", 0.02, 0.22, 4.2, 0.48, 0.66, core, 0.3, 0.6)
    back("C1", 0.42, 0.75, 2.9, 0.34, 0.70, core, 2.0, 0.7)
    back("C2", -0.42, -0.50, 3.0, 0.34, 0.72, core, 3.6, 0.7)
    # 떨어져 나온 불똥
    for k, (a, b, r) in enumerate(((5.2, 1.75, 0.15), (6.1, 0.95, 0.12), (4.6, -1.55, 0.14), (5.9, -0.85, 0.11), (3.6, 2.15, 0.10), (3.4, -2.05, 0.10), (6.9, 0.10, 0.10), (-1.55, 1.05, 0.07), (-1.5, -0.9, 0.08))):
        tongue("Sp%d" % k, [at(a - r * 2, b, 0), at(a, b + r * 0.35, 0), at(a + r * 3.4, b - r * 0.5, 0)], [0.2, 1.0, 0.02], fire, k=r, ns=24, nt=11)
    for k, (x, z, r) in enumerate(((-0.75, 2.75, 0.30), (3.55, -0.55, 0.24), (-1.55, 1.95, 0.15))):
        p = star(4, r, r * 0.24)
        mesh("St%d" % k, np.column_stack([p[:, 0] + x, 0 * p[:, 0], p[:, 1] + z]), [tuple(range(8))], star_m, smooth=False, solid=0.03)
