# -*- coding: utf-8 -*-
"""별자리 지도 — 겉판을 돌려 오늘의 하늘을 타원 창에 맞추는 성좌판"""
import numpy as np
from gear import px, stroke
from lib import lathe, mat, rot, tube, ball
from props import A, STAND, brass, cutout, look, oval, red, marks
from stars import flat_star


def build():
    look(el=6, az=0, side=0.66, fill=0.95, ground=False)
    pl = mat("Disc", 0.95, 0.8, axis=(0.2, 0.2, 1), sep=1.15, crease=False)
    br = brass("Top", 0.60, axis=(0.3, 0.2, 1), sep=0.9)
    sky = mat("Sky", 0.10, 0.9, axis=(0.3, 0.2, 1), sep=1.0, crease=False)
    st = mat("Star", 1.0, 0.6, hatch=False, glow=0.6, line=0.7)
    R = rot((0, 0, 1), 14) @ rot((1, 0, 0), -4) @ STAND
    P = lambda x, y, z=0.0: R @ A(x, y, z)
    disc = lambda nm, r, z0, z1, m: lathe(nm, [(0.001, z0), (r - 0.03, z0), (r, z0 + 0.02), (r, z1 - 0.02), (r - 0.03, z1), (0.001, z1)], m, n=170, R=R)
    disc("Base", 1.62, -0.08, 0.02, pl)
    disc("Sky", 1.30, 0.02, 0.05, sky)
    for i in range(48):                            # 바깥 테의 날짜 눈금(글자 없음)
        a = 2 * np.pi * i / 48
        d = A(np.cos(a), np.sin(a))
        r0 = 1.42 if i % 4 == 0 else 1.51
        tube("Tk%d" % i, np.array([P(*(d * r0), 0.03), P(*(d * 1.59), 0.03)]), 0.018 if i % 4 == 0 else 0.010, mat("Ink%d" % i, 0.02, 1, hatch=False, line=0.4), n=6)
    cutout("Top", oval((0, 0), 1.36, n=140), 0.035, br, R, at=P(0, 0, 0.12), r=0.012, vox=0.012, holes=[oval((0, 0.22), 1.02, 0.80, n=90)])
    q = oval((0, 0.22), 1.02, 0.80, n=120)
    tube("Lip", np.column_stack([q, 0 * q[:, 0] + 0.17]) @ R.T, 0.035, br, closed=True, n=8)
    S = [(-0.78, 0.28), (-0.50, 0.50), (-0.20, 0.46), (0.08, 0.32), (0.16, -0.02), (0.60, -0.04), (0.66, 0.36)]
    for i, j in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 3)):
        tube("L%d%d" % (i, j), np.array([P(*S[i], 0.07), P(*S[j], 0.07)]), 0.014, st, n=6)
    for i, (x, y) in enumerate(S):
        flat_star("S%d" % i, P(x, y, 0.09), 0.135, st, R, half=0.02)
    for i, (x, y) in enumerate(((-0.42, -0.12), (0.30, 0.78), (-0.15, 0.82), (-0.10, -0.32), (0.40, -0.35))):
        ball("D%d" % i, P(x, y, 0.07), 0.035, st, n=10)
    cutout("Tab", [(-0.16, -1.28), (0.16, -1.28), (0.24, -1.86), (0, -2.0), (-0.24, -1.86)], 0.035, br, R, at=P(0, 0, 0.12), r=0.012, vox=0.012)
    lathe("Rivet", [(0.13, 0.12), (0.13, 0.20), (0.06, 0.26), (0.001, 0.27)], red("Rivet", hd=False, axis=(0.3, 0.2, 1)), n=40, at=P(0, -0.76), R=R)
    cutout("Ptr", [(-0.10, 1.30), (0.10, 1.30), (0, 1.62)], 0.02, red("Ptr", hd=False, axis=(1, 0, 0)), R, at=P(0, 0, 0.15), r=0.005, vox=0.009)
