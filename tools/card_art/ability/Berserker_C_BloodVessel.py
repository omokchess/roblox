# -*- coding: utf-8 -*-
"""고쳐 쥔 칼 — 나무 받침대 둘에 걸친 버스터 소드(온 길이, 게임 비율)와 자루를 맞추던 나무망치"""
import numpy as np
from buster import buster
from lib import lathe, spline, tube
from props import red, look, beam, basis, A, wood, unit


def build():
    look(el=12, lens=95, side=0.74, fill=0.86, gamma=1.0)
    oak = wood("Oak", 0.52, axis=(0.3, 0.3, 1))
    mal = wood("Mal", 0.70, axis=(1, 0.2, 0.1))
    hd = wood("Hd", 0.40, hd=True)
    rd = red()
    H = 1.75
    for x in (-0.75, 1.75):                        # 톱질 받침대 둘
        beam("Tp%g" % x, A(x, -0.95, H), A(x, 0.95, H), (0.26, 0.24), oak, face=(0, 0, 1))
        for y in (-0.72, 0.72):
            for s in (-1, 1):
                beam("Lg%g%g%d" % (x, y, s), A(x + s * 0.05, y, H - 0.05), A(x + s * 0.50, y * 1.12, 0), (0.16, 0.15), oak)
        beam("Cr%g" % x, A(x - 0.30, -0.78, 0.80), A(x + 0.30, -0.78, 0.80), (0.13, 0.10), oak)
    n = unit(A(0, -0.72, 0.70))                    # 날의 넓은 면이 보이게 기울였다
    e = np.cross(A(1, 0, 0), n)
    buster(A(1, 0, 0), e if e[2] < 0 else -e, A(-2.30, 0.0, H + 0.52), tone=0.5, metal=0.35)
    # 나무망치: 받침대 앞 바닥에
    d = unit(A(0.95, -0.30, 0.0))
    c = A(-1.95, -1.05, 0.36)
    R = basis(np.cross(d, A(0, 0, 1)), A(0, 0, 1))
    lathe("MH", [(0.001, -0.52), (0.31, -0.50), (0.35, -0.44), (0.36, 0), (0.35, 0.44), (0.31, 0.50), (0.001, 0.52)], mal, n=70, at=c, R=R)
    tube("MS", np.linspace(c - d * 0.42, c + d * 1.75 + A(0, 0, -0.26), 20), 0.085, hd, n=14)
    # 풀어 둔 붉은 자루 끈 한 타래
    t = np.linspace(0, 1, 300)
    a = 2 * np.pi * 3.2 * t
    rr = 0.16 + 0.24 * t
    o = A(0.65, -1.25, 0.06)
    tube("Cl", o + np.stack([rr * np.cos(a), rr * np.sin(a), 0.03 * np.sin(a * 0.5)], -1), 0.045, rd, n=8)
    tube("Cl2", spline([o + A(rr[-1] * np.cos(a[-1]), rr[-1] * np.sin(a[-1]), 0), o + A(0.45, 0.42, 0), o + A(0.95, 0.12, 0), o + A(1.35, 0.32, 0), o + A(1.65, 0.05, 0)], 60), 0.045, rd, n=8)
