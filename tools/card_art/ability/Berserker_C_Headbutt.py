# -*- coding: utf-8 -*-
"""손목 베기 — 쇠 살을 대고 붉은 띠로 조인 가죽 팔목 보호대. 손목은 여기서 지킨다"""
import numpy as np
from gear import black
from lib import ball, lathe, mat, tube
from props import red, look, cutout, strip, basis, A, hoop, unit


def build():
    look(el=20, side=0.70, fill=0.92)
    lea = mat("Lea", 0.34, 0.6, 0.05, axis=(1, 0.1, 0.35), sep=0.9)
    trim = mat("Trim", 0.22, 0.6, hd=True, sep=0.8)
    st = mat("Splint", 0.82, 0.3, 0.7, axis=(0.3, 1, 0.3), sep=0.9)
    rv = mat("Rv", 0.95, 0.3, 0.5, sep=0.75)
    ink = black("In", 0.5)
    rd = red()
    d = unit(A(1, -0.16, 0.34))
    R = basis(d, A(0, -1, 0))                      # 국소 z 길이, x 앞
    C = A(-1.65, 0, 0.72)
    L = 3.5
    rad = lambda z: np.interp(z, [0, 0.35, 1.2, 2.6, L], [0.68, 0.62, 0.70, 0.98, 1.10])
    z = np.linspace(0, L, 60)
    lathe("Br", np.stack([rad(z), z], -1), lea, n=130, at=C, R=R, solid=0.06)
    lathe("Dk", [(rad(L - 0.4) - 0.06, L - 0.4), (0.001, L - 0.4)], ink, n=60, at=C, R=R)
    lathe("Dk2", [(rad(0.3) - 0.06, 0.3), (0.001, 0.3)], ink, n=60, at=C, R=R)
    for h in (0, L):
        hoop("Tr%g" % h, C + d * h, R, rad(h), 0.060, trim)
    for i in range(9):                             # 길이로 댄 쇠 살
        a = 2 * np.pi * i / 9 + 0.12
        n = R @ A(np.cos(a), np.sin(a), 0)
        s = R @ A(-np.sin(a), np.cos(a), 0)
        zz = np.linspace(0.22, L - 0.22, 40)
        pts = C + np.outer(zz, d) + (rad(zz) + 0.035)[:, None] * n
        strip("Sp%d" % i, pts, s, np.interp(np.linspace(0, 1, 6), [0, 0.12, 1], [0.05, 0.13, 0.19]) * np.array([0.6, 1, 1, 1, 1, 0.6]), st, solid=-0.04)
        for h in (0.42, L - 0.45):
            ball("Rv%d%g" % (i, h), C + d * h + (rad(h) + 0.09) * n, 0.055, rv, 12)
    for h in (0.98, 2.42):                         # 붉은 띠와 버클
        a = np.linspace(0, 2 * np.pi, 120)
        strip("St%g" % h, C + d * h + np.stack([(rad(h) + 0.12) * np.cos(a), (rad(h) + 0.12) * np.sin(a), 0 * a], -1) @ R.T, d, 0.16, rd, n=160, solid=0.05)
        t = np.radians(28)
        n = R @ A(np.cos(t), np.sin(t), 0)
        p = [(-0.20, -0.25), (0.20, -0.25), (0.20, 0.25), (-0.20, 0.25)]
        cutout("Bk%g" % h, p, 0.045, rv, basis(n, np.cross(n, d)), at=C + d * h + (rad(h) + 0.17) * n, r=0.03, holes=([(x * 0.55, y * 0.62) for x, y in p],))
        tube("Pn%g" % h, np.array([C + d * h + (rad(h) + 0.20) * n - np.cross(n, d) * 0.18, C + d * h + (rad(h) + 0.20) * n + np.cross(n, d) * 0.18]), 0.030, rv, n=8)
