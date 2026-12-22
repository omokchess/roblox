# -*- coding: utf-8 -*-
"""강착 — 천연 자석돌 하나에 못이 고슴도치처럼 달라붙어 덩치를 키운다. 붉게 칠한 못대가리 셋"""
import numpy as np
from lib import lathe, mat, rock, tube, unit
from props import A, basis, look, red


def build():
    look(el=12, side=0.70, fill=0.92)
    ston = mat("Stone", 0.30, 0.9, axis=(0.3, 0.3, 1), sep=0.92)
    ir = mat("Nail", 0.80, 0.35, 0.6, hd=True, sep=0.8, line=0.9)
    hd = mat("Head", 0.95, 0.5, 0.3, axis=(0.3, 0.2, 1), sep=1.0)
    rd = red(hd=False, axis=(0.3, 0.2, 1))
    C = A(0, 0, 1.55)
    rock("Stone", C, 1.50, ston, 5, cuts=22, sq=(1.05, 0.95, 0.95))
    # 못: 뾰족한 끝으로 돌을 물고 대가리가 밖으로. (둘레 각, 앞으로 기운 각, 밖으로 나온 길이)
    for i, (g, f, L) in enumerate((
            (2, 8, 0.80), (24, -6, 0.62), (43, 12, 0.88), (62, 0, 0.66), (84, 10, 0.92), (107, -4, 0.68), (126, 12, 0.86), (147, 2, 0.64), (168, 10, 0.90),
            (190, 0, 0.66), (208, 14, 0.80), (331, 12, 0.84), (347, -4, 0.60), (232, 24, 0.62), (308, 26, 0.60),
            (14, 40, 0.66), (52, 44, 0.60), (98, 42, 0.66), (140, 42, 0.60), (182, 40, 0.68), (222, 48, 0.55), (322, 48, 0.58))):
        g, f = np.radians(g), np.radians(f)
        d = unit(A(np.cos(g) * np.cos(f), -np.sin(f), np.sin(g) * np.cos(f)))
        d = unit(d + A(0.16 * np.sin(i * 2.3), 0, 0.16 * np.cos(i * 1.7)))
        q = C + d * (1.10 + L)
        tube("N%d" % i, np.array([C + d * 0.80, C + d * 1.05, q]), [0.020, 0.052, 0.052], ir, n=12)
        lathe("H%d" % i, [(0.001, 0.05), (0.14, 0.04), (0.15, 0.0), (0.06, -0.05)], rd if i in (2, 8, 11) else hd, n=26, at=q, R=basis(d, A(0, 0, 1) if abs(d[2]) < 0.9 else A(1, 0, 0)))
