# -*- coding: utf-8 -*-
"""지키기 위한 별 — 잔가지로 엮은 둥지에 고이 놓인 별 하나(게임의 별 1:1, 통째 배율). 둥지에 붉은 끈이 섞여 있다"""
import numpy as np
from lib import lathe, mat, rot, spline, tube
from props import A, STAND, look, marks, red
from gear import px, rays
from stars import game_star


def build():
    look(el=24, side=0.72, fill=0.92)
    st = mat("Star", 0.96, 0.35, 0.2, axis=(0.4, 0.2, 1), sep=0.95)
    tw = [mat("Twig%d" % i, t, 0.8, hd=True, sep=0.8, line=0.8) for i, t in enumerate((0.62, 0.40, 0.24))]
    lathe("In", [(0.001, 0.12), (0.80, 0.20), (1.12, 0.52), (1.30, 0.80), (1.42, 0.50), (1.20, 0.12), (0.9, 0.02)], mat("In", 0.10, 0.9, sep=0.8, crease=False), n=90)
    rng = np.random.default_rng(3)
    for i in range(190):                           # 테두리를 감아 도는 잔가지
        a0, sp, g = rng.uniform(0, 2 * np.pi), rng.uniform(0.5, 1.15), rng.uniform(-0.9, 3.3)
        q = np.linspace(0, 1, 12)
        a, h = a0 + sp * (q - 0.5), g + rng.uniform(-0.7, 0.7) * (q - 0.5)
        r = 1.30 + 0.34 * np.cos(h) + rng.uniform(-0.03, 0.05)
        tube("T%d" % i, np.stack([r * np.cos(a), r * np.sin(a), 0.48 + 0.40 * np.sin(h) + 0.02 * q], -1), np.linspace(0.040, 0.022, 12), tw[i % 3], n=7)
    for i, (a, t, u) in enumerate(((200, 1.95, 0.75), (232, 1.80, 0.35), (318, 1.92, 0.50), (345, 2.0, 0.95), (268, 1.75, 0.18))):   # 삐져나온 끝
        g = np.radians(a)
        d = A(np.cos(g), np.sin(g), 0)
        tube("E%d" % i, np.linspace(d * 1.35 + A(0, 0, 0.6), d * t + A(0, 0, u), 8), np.linspace(0.04, 0.015, 8), tw[i % 2], n=7)
    a = np.radians(np.linspace(205, 330, 60))
    tube("Red", np.stack([1.66 * np.cos(a), 1.66 * np.sin(a), 0.55 + 0.14 * np.sin(a * 6)], -1), 0.05, red(), n=10)
    R = STAND @ rot((0, 0, 1), -9) @ rot((1, 0, 0), -20)
    C = A(0.02, -0.05, 1.42)
    game_star("Star", C, R, st, 2.9)
    return marks(lambda B: rays(B, px(C)[0], [(b, 0, L) for b, L in ((14, 60), (38, 90), (64, 60), (90, 90), (116, 60), (142, 90), (166, 60))], 330, 10))
