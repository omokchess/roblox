# -*- coding: utf-8 -*-
"""물어뜯기 — 입을 쩍 벌리고 기다리는 빈 쇠덫. 한 번 물면 놓지 않는다"""
import numpy as np
from gear import links
from lib import lathe, mat, spline, tube
from props import iron, look, board, strip, basis, A, hoop


def build():
    look(el=46, az=-14, side=0.70, fill=0.92)
    ir = mat("Iron", 0.42, 0.4, 0.7, hd=True, sep=0.85)
    th = iron("Teeth", 0.80)
    dk = iron("Dk", 0.26, axis=(0.2, 1, 0.1))
    ch = mat("Ch", 0.6, 0.35, 0.7, hd=True, sep=0.75)
    rd = mat("Pan", 0.36, 0.6, axis=(0.2, 1, 0.1), red=True, sep=0.8)
    r, Z = 1.50, 0.40
    a = np.linspace(0, np.pi, 90)
    for s in (-1, 1):                              # 벌어진 두 턱: 바닥에서 조금 들렸다
        t = np.radians(16)
        v, n = A(0, s * np.cos(t), np.sin(t)), A(0, -s * np.sin(t), np.cos(t))
        P = np.outer(r * np.cos(a), A(1, 0, 0)) + np.outer(r * np.sin(a), v) + A(0, 0, Z)
        tube("Jaw%d" % s, P, 0.10, ir, n=14, flat=1.2)
        for k in range(9):                         # 이빨: 안쪽으로 기울어 섰다
            b = np.pi * (k + 0.9) / 9.8
            e = np.sin(b) * v + np.cos(b) * A(1, 0, 0)
            p = r * e + A(0, 0, Z) + n * 0.05
            lathe("Th%d%d" % (s, k), [(0.13, -0.02), (0.14, 0.02), (0.07, 0.30), (0.001, 0.52)], th, n=20, at=p, R=basis(n - 0.75 * e, A(1, 0, 0)))
    board("Bar", (3.2, 0.30, 0.10), dk, at=(0, 0, 0.14), grain=0.0)
    lathe("PanS", [(0.10, 0.18), (0.10, 0.36)], dk, n=24)
    lathe("Pan", [(0.001, 0.46), (0.42, 0.46), (0.46, 0.43), (0.42, 0.38), (0.001, 0.38)], rd, n=60)
    for s in (-1, 1):                              # 양옆 판용수철(접힌 U)
        strip("Sp%d" % s, [(s * 1.30, 0, 0.62), (s * 1.70, 0, 0.60), (s * 2.10, 0, 0.44), (s * 2.24, 0, 0.27), (s * 2.10, 0, 0.12), (s * 1.70, 0, 0.09), (s * 1.30, 0, 0.09)], (0, 1, 0), [0.22, 0.22, 0.19, 0.16, 0.19, 0.22, 0.22], ir, solid=0.06)
        lathe("Hg%d" % s, [(0.001, 0.82), (0.12, 0.80), (0.14, 0.70), (0.14, 0.2)], dk, n=24, at=(s * 1.50, 0, 0))
    links("Ch", spline([(2.20, -0.20, 0.10), (2.35, -0.85, 0.08), (1.95, -1.65, 0.08), (1.05, -2.10, 0.08), (0.10, -2.15, 0.08)], 80), ch, L=0.38, W=0.27, r=0.050)
    hoop("End", (-0.22, -2.13, 0.09), np.eye(3), 0.26, 0.055, ch)
