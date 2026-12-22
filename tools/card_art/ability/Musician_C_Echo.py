# -*- coding: utf-8 -*-
"""카덴차 — 빛을 쏟는 무대 조명등. 혼자 남은 악기를 비춘다"""
import numpy as np
from lib import lathe, mat, spline, tube
from props import pen, marks, room, red, iron, look, cutout, basis, A, brass, unit


def build():
    look(el=7, az=0, side=0.71, fill=0.93)
    ir = iron("Can", 0.34, axis=(1, 0, -0.42))
    dk = iron("Dk", 0.24, hd=True)
    br = brass("Rim", 0.80, axis=(1, 0, -0.42))
    lens = mat("Lens", 1.0, 0.3, hatch=False, glow=1.5, line=0.8)
    rd = red()
    d = unit(A(-0.88, -0.42, -0.30))               # 왼쪽 아래 앞을 비춘다
    R = basis(d, A(0, 0, 1))
    C = A(0.85, 0, 2.62)
    lathe("Can", [(0.001, -0.95), (0.30, -0.93), (0.58, -0.78), (0.70, -0.52), (0.70, 0.62), (0.76, 0.64)], ir, n=120, at=C, R=R)
    for k in range(4):                             # 식힘 골
        z = -0.42 + 0.17 * k
        lathe("Fn%d" % k, [(0.70, z - 0.035), (0.765, z), (0.70, z + 0.035)], ir, n=110, at=C, R=R)
    lathe("Rim", [(0.70, 0.58), (0.84, 0.60), (0.86, 0.80), (0.76, 0.84), (0.72, 0.76)], br, n=120, at=C, R=R)
    lathe("Lens", [(0.74, 0.74), (0.40, 0.84), (0.001, 0.88)], lens, n=80, at=C, R=R)
    hood = [(-0.62, 0), (0.62, 0), (0.86, 0.66), (-0.86, 0.66)]
    for i, g in enumerate((0, 90, 180, 270)):      # 네 날개 문
        t = np.radians(g)
        e = R @ A(np.cos(t), np.sin(t), 0)
        s = R @ A(-np.sin(t), np.cos(t), 0)
        v = unit(d * 0.80 + e * 0.60)
        cutout("Dr%d" % i, hood, 0.02, dk if False else ir, np.stack([s, v, np.cross(s, v)], 1), at=C + d * 0.80 + e * 0.80, r=0.01)
    y = unit(np.cross(d, A(0, 0, 1)))
    U = [C + y * 0.86, C + y * 0.92 + A(0, 0, -0.50), C + y * 0.62 + A(0, 0, -1.02), C + A(0, 0, -1.12), C - y * 0.62 + A(0, 0, -1.02), C - y * 0.92 + A(0, 0, -0.50), C - y * 0.86]
    tube("Yk", spline(U, 60), 0.065, dk, n=14)
    for s in (-1, 1):
        lathe("Kb%d" % s, [(0.001, 0.16), (0.12, 0.14), (0.14, 0.04), (0.10, -0.06)], red("Kb", hd=False, axis=(1, 0, 0)), n=30, at=C + y * s * 0.92, R=basis(y * s, A(0, 0, 1)))
    o = C * A(1, 1, 0)
    tube("Pole", np.array([o + A(0, 0, 0.50), o + A(0, 0, C[2] - 1.10)]), 0.070, dk, n=14)
    lathe("Clp", [(0.075, 0.92), (0.14, 0.94), (0.14, 1.10), (0.075, 1.12)], br, n=40, at=o)
    for k in range(3):
        a = np.radians(210 + 120 * k)
        e = A(np.cos(a), np.sin(a), 0)
        tube("Lg%d" % k, np.array([o + A(0, 0, 1.0), o + e * 0.45 + A(0, 0, 0.48), o + e * 0.92 + A(0, 0, 0.05)]), 0.055, dk, n=12)
    q = C + d * 0.9
    room(q + A(-2.45, 0, -1.55), q + A(-2.45, 0, 0.65))

    def draw(B):
        for k, (x0, z0, x1, z1, w) in enumerate(((-0.62, 0.55, -2.40, 0.62, 9), (-0.72, 0.28, -2.05, 0.12, 6), (-0.80, 0.0, -2.42, -0.42, 9), (-0.78, -0.26, -2.0, -0.82, 6), (-0.66, -0.52, -2.20, -1.45, 9))):
            pen(B, [q + A(x0, 0, z0), q + A((x0 + x1) / 2, 0, (z0 + z1) / 2), q + A(x1, 0, z1)], (w, w, 1))
    return marks(draw)
