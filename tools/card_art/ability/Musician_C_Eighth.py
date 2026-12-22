# -*- coding: utf-8 -*-
"""8분 강조 — 붉은 끈으로 이은 캐스터네츠 한 쌍. 두 번 잇달아 딱딱"""
import numpy as np
from carve import smin, sdf
from lib import spline, tube
from props import pen, marks, red, rope, look, A, wood, rot


def build():
    look(el=24, side=0.66, fill=0.92)
    w1, w2 = wood("Wa", 0.34, axis=(0.3, 1, 0.2), sep=0.88), wood("Wb", 0.62, axis=(0.3, 1, 0.2), sep=0.95)
    rd = red()

    def shell(nm, R, at, m):                       # 조가비: 둥근 등, 파인 속, 위에 끈 구멍 귀
        def f(P):
            x, y, z = P.T
            q = np.hypot(x, y * np.where(y > 0, 0.90, 1.0))
            ear = np.maximum(np.maximum(np.abs(x) - 0.36, np.abs(y - 0.98) - 0.24), np.abs(z - 0.12) - 0.13)
            dome = np.maximum((np.sqrt((q / 1.0) ** 2 + (z / 0.46) ** 2) - 1) * 0.46, -z)
            hol = (np.sqrt((q / 0.62) ** 2 + (z / 0.22) ** 2) - 1) * 0.2
            d = np.maximum(smin(dome, ear, 0.08), -hol)
            for s in (-1, 1):
                d = np.maximum(d, 0.065 - np.hypot(x - s * 0.17, y - 1.02))
            return d
        sdf(nm, f, A(-1.1, -1.1, -0.05), A(1.1, 1.35, 0.55), 0.0145, m, R=R, at=at)
    sets = ((A(-1.10, -0.10, 0.0), 24, 34, w1), (A(1.05, 0.30, 0.0), -20, 26, w2))
    ears = []
    for i, (o, yaw, op, m) in enumerate(sets):
        Rz = rot((0, 0, 1), yaw)
        flip = rot((1, 0, 0), 180) @ np.eye(3)
        lo = Rz @ rot((0, 1, 0), 180)
        at = o + A(0, 0, 0.47)
        shell("Lo%d" % i, lo, at, m)
        hg = at + Rz @ A(0, 1.0, 0.02)             # 귀를 축으로 열렸다
        T = Rz @ rot((1, 0, 0), -op)
        shell("Up%d" % i, T, hg + T @ A(0, -1.0, 0.04), m)
        e = hg + Rz @ A(0, 0.12, 0.10)
        ears.append(e)
        for s in (-1, 1):
            x = Rz @ A(s * 0.17, 0, 0)
            tube("Lp%d%d" % (i, s), spline([hg + x + Rz @ A(0, 0.02, -0.34), hg + x + Rz @ A(0, 0.34, -0.20), hg + x + Rz @ A(0, 0.36, 0.22), hg + x + T @ A(0, 0.02, 0.34)], 30), 0.048, rd, n=10)
    a, b = ears
    rope("Cd", spline([a + A(0.0, 0.15, 0.20), a + A(0.30, 0.45, 0.55), (a + b) / 2 + A(-0.05, 0.4, 0.75), b + A(-0.45, 0.40, 0.45), b + A(0.0, 0.15, 0.20)], 160), 0.055, rd)
    tube("T1", spline([b + A(0, 0.15, 0.2), b + A(0.45, 0.2, 0.32), b + A(0.72, 0.0, 0.05), b + A(1.0, 0.0, -0.18)], 24), 0.050, rd, n=10)

    def draw(B):
        for i, (o, yaw, op, m) in enumerate(sets):
            Rz = rot((0, 0, 1), yaw)
            q = o + Rz @ A(0, -1.0, 0) + A(0, 0, 0.85)
            for g, r0, r1, w in ((235, 0.30, 0.62, 10), (262, 0.30, 0.66, 10), (290, 0.30, 0.62, 10)):
                pass
        for x, z, dx, dz in ((-2.15, 1.35, -0.30, 0.12), (-2.05, 1.62, -0.24, 0.24), (2.15, 1.35, 0.30, 0.12), (2.05, 1.62, 0.24, 0.24)):
            pen(B, [(x, 0, z), (x + dx / 2, 0, z + dz / 2), (x + dx, 0, z + dz)], (9, 9, 1))
    return marks(draw)
