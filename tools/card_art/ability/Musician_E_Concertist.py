# -*- coding: utf-8 -*-
"""협주자 — 무대 위 독주자의 의자에 기대 세운 바이올린과 활(온 길이, 게임 비율). 자리는 하나뿐이다"""
import numpy as np
from carve import box, sdf
from gear import aim
from lib import ball, mat, spline, tube
from props import true_violin, true_bow, plate, STAND, look, beam, A, wood, shaft, unit


def build():
    look(el=9, az=-20, side=0.60, fill=0.95)
    oak = wood("Oak", 0.38, axis=(0.2, 0.2, 1), sep=0.9)
    vel = mat("Vel", 0.40, 0.9, axis=(0.3, 1, 0.1), red=True, sep=1.0, crease=False)
    H, w, d = 1.70, 0.86, 0.80
    for x in (-w, w):                              # 뒷기둥과 앞다리
        tube("Bk%g" % x, spline([(x * 1.02, d + 0.28, 0), (x, d + 0.02, H * 0.6), (x, d, H), (x * 0.98, d + 0.12, H + 1.1), (x * 0.96, d + 0.34, H + 2.05)], 50), 0.085, oak, n=14)
        ball("Fn%g" % x, (x * 0.96, d + 0.35, H + 2.12), 0.13, oak, 18)
        shaft("Fr%g" % x, [(0.10, H - 0.1), (0.11, H - 0.35), (0.07, H - 0.42), (0.11, H - 0.55), (0.08, 0.5), (0.05, 0.12), (0.08, 0.06), (0.06, 0)], oak, at=(x * 0.98, -d, 0), n=40, smooth=0)
    for z, dy in ((H + 1.86, 0.29), (H + 1.42, 0.20)):
        plate("Tp%g" % z, [(-w, 0), (0, 0.10), (w, 0)], [0.10, 0.16, 0.10], 0.05, oak, STAND, at=(0, d + dy, z), r=0.02)
    for y in (-d, d):
        beam("Ap%g" % y, A(-w, y, H - 0.14), A(w, y, H - 0.14), (0.22, 0.09), oak)
    for x in (-w, w):
        beam("As%g" % x, A(x, -d, H - 0.14), A(x, d, H - 0.14), (0.22, 0.09), oak, face=(1, 0, 0))
        beam("St%g" % x, A(x, -d, 0.62), A(x, d + 0.1, 0.62), (0.09, 0.09), oak, face=(1, 0, 0))
    sdf("Seat", lambda P: box(P, A(w + 0.04, d + 0.02, 0.15), 0.13, at=(0, 0, H + 0.08)) - 0.07 * np.clip(1 - (P[:, 0] / 0.9) ** 2, 0, 1) * np.clip(1 - (P[:, 1] / 0.85) ** 2, 0, 1) * (P[:, 2] > H),
        A(-1.05, -1.0, H - 0.15), A(1.05, 1.0, H + 0.4), 0.016, vel)
    z = unit(A(-0.10, 0.36, 1))
    true_violin(aim(z, A(-0.12, -1, 0.30)), A(-0.10, -0.12, H + 0.30) + z * 1.60)
    z = unit(A(0.10, 0.34, 1))
    true_bow(aim(z, A(0.6, 0.6, 0)), A(0.66, -0.35, H + 0.26) + z * 0.43)
