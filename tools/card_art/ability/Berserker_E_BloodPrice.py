# -*- coding: utf-8 -*-
"""피의 대가 — 제 말을 다그치는 박차. 별 톱니바퀴와 붉은 가죽끈"""
import numpy as np
from lib import ball, lathe, mat, spline, tube
from props import marks, arcs, red, iron, STAND, look, cutout, strip, basis, A, toward


def build():
    look(el=24, az=-12, side=0.69, fill=0.88)
    st = mat("Steel", 0.72, 0.3, 0.8, hd=True, sep=0.85)
    dk = iron("Dk", 0.30, axis=(0, 1, 0.2))
    Z = 1.0
    # 뒤꿈치를 감싸는 U 자 테: 왼쪽으로 열렸다
    u = spline([(-1.85, -0.80, Z), (-0.9, -0.84, Z), (-0.15, -0.70, Z), (0.28, -0.32, Z), (0.36, 0, Z), (0.28, 0.32, Z), (-0.15, 0.70, Z), (-0.9, 0.84, Z), (-1.85, 0.80, Z)], 160)
    strip("Heel", u, (0, 0, 1), [0.17, 0.15, 0.17, 0.22, 0.24, 0.22, 0.17, 0.15, 0.17], st, solid=0.10)
    # 목: 뒤로 뻗어 내리며 두 갈래로 바퀴를 문다
    e = A(2.02, 0, 0.94)
    tube("Neck", spline([(0.40, 0, Z), (0.80, 0, Z + 0.20), (1.20, 0, Z + 0.18), (1.42, 0, Z + 0.08)], 40), np.linspace(0.16, 0.12, 40), st, n=18)
    for s in (-1, 1):
        tube("Fork%d" % s, spline([(1.36, s * 0.05, Z + 0.10), (1.62, s * 0.16, Z + 0.02), (2.08, s * 0.16, 0.93)], 30), 0.070, st, n=12)
        lathe("Pin%d" % s, [(0.001, 0.08), (0.10, 0.06), (0.11, 0)], dk, n=26, at=e + A(0, s * 0.20, 0), R=basis(A(0, s, 0), A(1, 0, 0)))
    n = 10
    q = []
    for i in range(n):
        for a, r in ((0, 0.84), (0.5, 0.42)):
            t = 2 * np.pi * (i + a + 0.3) / n
            q.append((r * np.cos(t), r * np.sin(t)))
    cutout("Rowel", q, 0.055, dk, STAND, at=e, r=0.012)
    # 붉은 발등 끈과 버클
    rd = red()
    strip("Strap", [(-1.70, -0.90, Z), (-2.0, -0.94, Z + 0.42), (-2.02, -0.72, Z + 1.02), (-1.86, 0, Z + 1.34), (-2.02, 0.72, Z + 1.02), (-2.0, 0.92, Z + 0.42), (-1.70, 0.88, Z)], (1, 0, 0.35), 0.17, rd, solid=0.05)
    B = A(-2.04, -0.86, Z + 0.82)
    p = [(-0.27, -0.21), (0.27, -0.21), (0.27, 0.21), (-0.27, 0.21)]
    cutout("Buckle", p, 0.045, st, toward(A(-0.1, -1, 0.45), A(1, 0, 0.1)), at=B, r=0.03, holes=([(x * 0.66, y * 0.58) for x, y in p],))
    for s in (-1, 1):
        ball("Stud%d" % s, (-1.68, s * 0.93, Z), 0.12, dk, 16)

    def draw(B):
        arcs(B, e, A(1, 0, 0), A(0, 0, 1), [(1.02, 20, 80, 8), (1.02, -60, -5, 8)])
    return marks(draw)
