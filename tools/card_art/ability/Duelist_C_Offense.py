# -*- coding: utf-8 -*-
"""공세 — 앞으로 나선 체스 말(나이트)과 그 앞에 넘어진 졸"""
import numpy as np
from lib import ball, lathe, mat, noise3, rot, sstep, tube
from props import A, STAND, basis, cutout, look, unit, wood
from chess import base, pawn


def build():
    look(el=13, az=-14, side=0.70, fill=0.93)
    ebony = wood("Ebony", 0.34, axis=(0.1, 0.2, 1), sep=0.9)
    box_ = wood("Boxwood", 0.80, axis=(0.1, 0.2, 1), sep=0.95)
    red = mat("Felt", 0.36, 0.8, axis=(0, 0, 1), red=True, sep=0.75)
    ink = mat("In", 0.0, 1.0, crease=False)
    base("K", A(0.45, 0.15, 0), 1.0, ebony, red)
    # 말 머리(왼쪽을 본다): 손으로 찍은 옆얼굴
    H = np.array([(0.66, -0.02), (0.84, 0.42), (0.86, 0.95), (0.72, 1.45), (0.48, 1.84), (0.24, 2.05), (0.20, 2.40), (0.02, 2.10), (-0.22, 1.98), (-0.44, 1.72), (-0.72, 1.36), (-1.00, 1.10), (-1.09, 0.90), (-1.02, 0.74), (-0.88, 0.70),
                  (-0.74, 0.80), (-0.70, 0.68), (-0.56, 0.70), (-0.36, 0.92), (-0.12, 1.02), (0.02, 0.92), (-0.04, 0.68), (-0.34, 0.36), (-0.52, 0.12), (-0.56, -0.02)])
    spine = A(0.42, 0.95)

    def face(P, d):
        x, y, z = P.T
        w = np.interp(x, [-1.1, -0.7, -0.2, 0.4, 0.9], [0.20, 0.25, 0.34, 0.33, 0.16]) * np.interp(y, [0, 0.8, 1.7, 2.1, 2.4], [1.25, 1.0, 0.95, 0.7, 0.35])
        return np.maximum(d, (np.hypot(np.abs(z) / w, np.clip((d + 0.30) / 0.30, 0, 1)) - 1) * w * 0.7)

    def carve(V):
        x, y, z = V.T
        a = np.arctan2(y - spine[1], x - spine[0])
        r = np.hypot(x - spine[0], y - spine[1])
        mane = sstep(0.10, 0.24, r - 0.10 * np.sin(a * 2)) * sstep(-1.35, -1.15, a) * (1 - sstep(1.75, 1.95, a)) * sstep(0.22, 0.32, x + 0.12 * (y - 1))
        g = 0.055 * np.clip(np.sin(a * 13 + 2.5 * r), 0, 1) ** 2 * mane                    # 갈기 골
        jaw = 0.05 * np.exp(-((np.hypot((x + 0.02) / 1.0, (y - 1.28) / 1.0) - 0.36) / 0.035) ** 2) * (x < 0.10) * (y < 1.45)
        nos = 0.05 * np.exp(-(((x + 0.93) / 0.06) ** 2 + ((y - 0.96) / 0.045) ** 2))
        mouth = 0.05 * np.exp(-((y - 0.86 - 0.12 * (x + 0.8)) / 0.022) ** 2) * (x < -0.66)
        brow = -0.045 * np.exp(-(((x + 0.26) / 0.16) ** 2 + ((y - 1.74 + 0.3 * (x + 0.26)) / 0.05) ** 2))
        return g + jaw + nos + mouth + brow
    R = rot((0, 0, 1), -8) @ STAND
    at = A(0.45, 0.15, 1.08)
    cutout("Head", H * 1.02, 0.36, ebony, R, at=at, r=0.03, vox=0.0125, extra=face, disp=carve)
    for s in (1, -1):
        ball("Eye%d" % s, at + R @ A(-0.27, 1.62, s * 0.285), 0.062, ink, n=14)
    # 넘어진 졸
    d = unit(A(-0.92, -0.36, 0.0))
    pawn("P", A(-0.62, -1.15, 0.36), 0.78, box_, None, R=basis(d + A(0, 0, -0.10), A(0, 0, 1)))
