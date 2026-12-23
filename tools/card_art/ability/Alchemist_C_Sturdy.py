# -*- coding: utf-8 -*-
"""두꺼운 유리 — 눕혀서 피라미드로 쌓은 두꺼운 병 여섯. 바닥 유리가 겹겹이 두껍다"""
import numpy as np
from lib import ball, grid, lathe, mat, tube
from props import A, beam, look, red, wood


def build():
    look(el=12, az=24, side=0.68, fill=0.92)
    gl = [mat("Gl%d" % i, t, 0.14, 0.1, hd=True, sep=0.95, crease=False) for i, t in enumerate((0.30, 0.52, 0.22))]
    rm = mat("Rim", 0.94, 0.2, hd=True, sep=1.1)
    ey = mat("Eye", 0.06, 0.4, axis=(0, 1, 0), crease=False)
    ck = mat("Cork", 0.5, 0.9, hd=True, sep=0.8)
    r = 0.52
    R = np.stack([A(1, 0, 0), A(0, 0, -1), A(0, 1, 0)], 1)       # 병 바닥이 앞(-y)을 본다
    R[:, 1] = np.cross(R[:, 2], R[:, 0])
    P = [(r * 0.94, 0.0), (r, 0.07), (r, 1.45), (r * 0.80, 1.75), (0.18, 2.05), (0.16, 2.45), (0.21, 2.47), (0.21, 2.56), (0.001, 2.56)]
    d = 2 * r * 1.02
    C = [(x * d, r + 0.10) for x in (-1, 0, 1)] + [(x * d, r + 0.10 + d * 0.866) for x in (-0.5, 0.5)] + [(0, r + 0.10 + 2 * d * 0.866)]
    for i, (x, z) in enumerate(C):
        at = A(x, 0.05 * ((i * 2) % 3), z)
        lathe("B%d" % i, P, gl[(i * 2 + i // 3) % 3], n=110, at=at, R=R)
        # 바닥: 두꺼운 테 → 골 → 안으로 솟은 밑
        lathe("F%d" % i, [(r * 0.94, 0.0), (r * 0.90, -0.03), (r * 0.72, -0.03), (r * 0.68, 0.01)], rm, n=110, at=at, R=R)
        lathe("G%d" % i, [(r * 0.68, 0.01), (r * 0.60, 0.05), (r * 0.40, 0.14), (r * 0.20, 0.19)], gl[(i + 1) % 3], n=110, at=at, R=R)
        lathe("H%d" % i, [(r * 0.20, 0.19), (0.001, 0.20)], ey, n=40, at=at, R=R)
    lathe("Rb", [(r + 0.004, 0.50), (r + 0.03, 0.51), (r + 0.03, 0.72), (r + 0.004, 0.73)], red("Rb"), n=110, at=A(C[5][0], 0.05 * (10 % 3), C[5][1]), R=R)
    oak = wood("Oak", 0.5, axis=(0.2, 0.2, 1))
    for y in (0.35, 1.55):                         # 받침 각재와 굄목
        beam("Bm%g" % y, A(-1.75, y, 0.05), A(1.75, y, 0.05), (0.20, 0.10), oak, face=(0, 0, 1))
    from props import cutout, basis
    for s in (-1, 1):
        cutout("Wg%d" % s, [(s * 1.36, 0.09), (s * 1.74, 0.09), (s * 1.66, 0.46)][::s], 0.10, oak, R=np.stack([A(1, 0, 0), A(0, 0, 1), A(0, -1, 0)], 1), at=(0, 0.30, 0), r=0.015)
