# -*- coding: utf-8 -*-
"""무아 — 걸이에 얹힌 빈 안장. 탄 사람이 없다"""
import numpy as np
from lib import grid, lathe, mat, spline, tube
from props import red, iron, look, cutout, board, beam, strip, A, wood, rot


def build():
    look(el=17, az=-26, side=0.68, fill=0.93)
    lea = mat("Lea", 0.40, 0.45, 0.1, axis=(1, 0.1, 0.2), sep=0.9)
    seat = mat("Seat", 0.66, 0.5, 0.1, axis=(1, 0.1, 0.2), sep=0.95, crease=False)
    st = mat("Iron", 0.75, 0.3, 0.7, hd=True, sep=0.8)
    oak = wood("Oak", 0.62, axis=(0.3, 0.3, 1))
    rd = red()
    Z = 2.05
    xs = np.linspace(-1.12, 1.12, 90)
    v = np.linspace(-1, 1, 60)
    h = spline([(-1.12, 0.62, 0), (-0.98, 0.70, 0), (-0.80, 0.42, 0), (-0.45, 0.08, 0), (0.10, 0.02, 0), (0.55, 0.16, 0), (0.88, 0.52, 0), (1.05, 0.66, 0), (1.14, 0.50, 0)], 300)
    hh = np.interp(xs, h[:, 0], h[:, 1])
    w = np.interp(xs, [-1.12, -0.8, -0.3, 0.3, 0.8, 1.12], [0.34, 0.42, 0.50, 0.66, 0.74, 0.62])
    P = np.stack([np.repeat(xs[:, None], 60, 1), v * w[:, None], Z + hh[:, None] * (1 - 0.35 * np.abs(v) ** 2) - 0.40 * np.abs(v) ** 2.4], -1)
    grid("Seat", P, seat, hd="u", solid=0.09)
    tube("Edge", np.vstack([P[:, 0], P[-1, 1:-1], P[::-1, -1], P[0, ::-1][1:-1]]), 0.045, lea, closed=True, n=10)
    lathe("Horn", [(0.10, 0), (0.09, 0.14), (0.17, 0.22), (0.19, 0.28), (0.12, 0.34), (0.001, 0.35)], lea, n=40, at=(-1.02, 0, Z + 0.62), R=rot((0, 1, 0), -14))
    for s in (-1, 1):                              # 옆 자락과 등자
        t = np.radians(9)
        R = np.stack([A(1, 0, 0), A(0, -s * np.sin(t), np.cos(t)), A(0, -np.cos(t), -s * np.sin(t)) if s < 0 else A(0, -np.cos(t), -s * np.sin(t))], 1)
        cutout("Flap%d" % s, [(-0.72, 0.42), (0.92, 0.42), (0.98, 0.0), (0.86, -0.72), (0.55, -1.02), (0.0, -1.06), (-0.52, -0.80), (-0.74, -0.20)], 0.04, lea, R, at=(0.0, s * 0.70, Z - 0.62), r=0.03)
        x0, y0 = 0.12, s * 0.86
        strip("Sl%d" % s, [(x0, s * 0.62, Z - 0.16), (x0, y0, Z - 0.50), (x0, y0 + s * 0.10, Z - 1.0), (x0, y0 + s * 0.10, Z - 1.34)], (1, 0, 0), 0.095, rd, solid=0.03)
        c = A(x0, y0 + s * 0.10, Z - 1.62)
        tube("Stp%d" % s, c + np.array([(q[0], 0, q[1]) for q in spline([(-0.30, -0.28, 0), (-0.29, 0.0, 0), (-0.16, 0.24, 0), (0, 0.31, 0), (0.16, 0.24, 0), (0.29, 0.0, 0), (0.30, -0.28, 0)], 60)[:, :2]]), 0.050, st, n=12)
        board("Std%d" % s, (0.66, 0.24, 0.07), iron("Tread"), at=c + A(0, 0, -0.29), grain=0.0)
    beam("Rail", A(-1.35, 0, Z - 0.42), A(1.45, 0, Z - 0.42), (0.26, 0.26), oak)     # 걸이
    for x in (-1.05, 1.15):
        for s in (-1, 1):
            beam("Lg%g%d" % (x, s), A(x, s * 0.05, Z - 0.40), A(x * 1.12, s * 0.62, 0), (0.17, 0.15), oak, face=(1, 0, 0))
        beam("Cr%g" % x, A(x * 1.08, -0.42, 0.55), A(x * 1.08, 0.42, 0.55), (0.12, 0.12), oak, face=(1, 0, 0))
