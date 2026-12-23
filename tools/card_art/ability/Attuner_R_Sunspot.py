# -*- coding: utf-8 -*-
"""흑점 — 벽에 거는 놋쇠 해. 둥근 얼굴에 검은 돌이 박혔고 붉은 끈으로 매달렸다"""
import numpy as np
from lib import ball, lathe, mat, spline, tube
from props import A, STAND, brass, cutout, look, plate, red


def build():
    look(el=4, az=-14, side=0.70, fill=0.96, ground=False)
    br = brass("Face", 0.74, axis=(0.3, 0.2, 1), sep=0.95)
    ray = brass("Ray", 0.60, axis=(0.2, 1, 0.2), sep=0.85)
    dk = mat("Onyx", 0.03, 0.15, 0.2, axis=(0.3, 0.2, 1), sep=0.9)
    C = A(0, 0, 0)
    P = lambda x, y, z=0.0: C + STAND @ A(x, y, z)
    lathe("Face", [(1.02, -0.06), (1.05, 0.02), (1.02, 0.12), (0.94, 0.14), (0.90, 0.10), (0.84, 0.12), (0.62, 0.24), (0.34, 0.32), (0.001, 0.35)], br, n=150, R=STAND, at=C)
    for i in range(16):
        a = 2 * np.pi * i / 16 + np.pi / 2
        d, n = A(np.cos(a), np.sin(a)), A(-np.sin(a), np.cos(a))
        if i % 2 == 0:
            cutout("Ry%d" % i, [d * 0.98 - n * 0.20, d * 1.92, d * 0.98 + n * 0.20], 0.05, ray, STAND, at=C, r=0.01, vox=0.013)
        else:                                      # 물결 햇살
            plate("Rw%d" % i, [d * 0.98, d * 1.20 + n * 0.08, d * 1.42 - n * 0.07, d * 1.68 + n * 0.03], [0.15, 0.12, 0.08, 0.008], 0.045, ray, at=C, vox=0.012)
    for i, (x, y, k) in enumerate(((0.24, 0.20, 0.33), (-0.22, -0.12, 0.15), (-0.46, -0.30, 0.10), (-0.24, -0.42, 0.08), (0.62, -0.06, 0.08))):
        z = 0.36 - 0.30 * (x * x + y * y)
        lathe("Sp%d" % i, [(k * 1.22, -0.04), (k * 1.2, 0.03), (k * 1.02, 0.05), (k * 0.98, 0.02)], br, n=50, at=P(x, y, z), R=STAND)
        ball("St%d" % i, P(x, y, z - 0.01), k, dk, n=30, sq=(1, 0.42, 0.92))
    top = P(0, 1.86, 0.02)
    ball("Nail", top + A(0, -0.02, 0.62), 0.09, dk, n=16)
    for s in (-1, 1):
        tube("Cd%d" % s, spline([P(s * 0.52, 1.02, -0.02), P(s * 0.34, 1.62, 0.0), top + A(0, 0, 0.62)], 30), 0.040, red("Cd%d" % s), n=8)
