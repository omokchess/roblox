# -*- coding: utf-8 -*-
"""돌 고르기 — 좋은 돌만 남기는 둥근 체. 잔 부스러기는 그물 밑으로 떨어진다"""
from workshop import *


def build():
    look(el=26, side=0.66, fill=0.94)
    wd, ne, st = mat("Wd", 0.66, 0.8, hd=True, sep=0.95), mat("Ne", 0.26, 0.6, 0.3, hd=True, line=0.5, crease=False), stone(tone=0.94)
    M = rot((0, 1, 0), -7) @ rot((1, 0, 0), 6)
    o = A(0, 0, 1.32)
    r, h = 1.42, 0.46
    lathe("Rm", [(r - 0.07, 0), (r, 0), (r, h), (r - 0.07, h), (r - 0.07, 0)], wd, n=170, at=o, R=M, smooth=False)
    for z in (0.05, h - 0.05):
        hoop("Hp%g" % z, o + M @ A(0, 0, z), M, r + 0.012, 0.045, wd, 150)
    lathe("Rd", [(r + 0.005, 0.17), (r + 0.025, 0.18), (r + 0.025, 0.28), (r + 0.005, 0.29)], red(), n=170, at=o, R=M)
    k = np.arange(-1.25, 1.26, 0.18)
    for i, t in enumerate(k):                      # 그물
        L = np.sqrt((r - 0.07) ** 2 - t * t)
        for ax in (0, 1):
            q = np.array([(t, s * L, 0.05) if ax else (s * L, t, 0.05) for s in np.linspace(-1, 1, 12)])
            tube("N%d%d" % (ax, i), o + q @ M.T, 0.017, ne, n=5)
    # 남은 돌
    for i, (x, y, z, s) in enumerate(((-0.55, 0.12, 0.30, 0.33), (0.12, 0.38, 0.30, 0.34), (0.62, -0.10, 0.27, 0.30), (-0.02, -0.36, 0.26, 0.28), (-0.72, -0.48, 0.20, 0.20), (0.20, 0.0, 0.60, 0.25), (0.92, 0.42, 0.22, 0.20), (-0.45, 0.72, 0.24, 0.24), (0.48, -0.72, 0.18, 0.17))):
        rock("Rk%d" % i, o + M @ A(x, y, z), s * 1.25, st, 20 + i, cuts=14, sq=(1, 0.9, 0.8))
    # 떨어지는 부스러기와 쌓인 가루
    rng = np.random.default_rng(6)
    for i in range(20):
        x, z = rng.uniform(-0.75, 0.75), rng.uniform(0.40, 1.02)
        shard("Fl%d" % i, A(x, rng.uniform(-0.5, 0.2), z), rng.uniform(0.045, 0.075), st, 60 + i)
    a = np.linspace(0, 2 * np.pi, 160, endpoint=False)[None]
    q = np.linspace(0, 1, 50)[:, None]
    E = np.stack([1.05 * q * np.cos(a), 0.75 * q * np.sin(a), 0 * a + 0 * q], -1)
    E[..., 2] = 0.34 * (1 - q) ** 1.2 * (1 + 0.5 * fbm3(E, 5, 2, 3)) + 0.004
    grid("Pl", E, stone("Pl", 0.80), cu=True)
    rubble("Rb", ((-0.75, -0.62, 0.04, 0.08), (0.82, -0.55, 0.05, 0.09), (0.25, -0.85, 0.04, 0.07), (-1.15, -0.2, 0.04, 0.07)), st, 90)

    def draw(B):
        for s in (-1, 1):
            for x, w in ((1.62, 10), (1.86, 7)):
                pen(B, [(s * x, -0.2, 1.22 - 0.17 * s), (s * (x + 0.07), -0.2, 1.52 - 0.17 * s), (s * x, -0.2, 1.80 - 0.17 * s)], (1, w, 1))
    room((-1.95, -0.2, 1.6), (1.95, -0.2, 1.4))
    return marks(draw)
