# -*- coding: utf-8 -*-
"""칼끝 감각 — 버스터 소드(온 길이, 게임 비율)의 칼끝에 깃털 하나가 내려앉았다. 그 무게까지 느낀다"""
import numpy as np
from bloom import sheet
from buster import buster
from lib import mat, spline, tube
from props import pen, marks, room, look, A


def build():
    look(el=4, lens=100, side=0.72, fill=0.95, ground=False)
    g = np.radians(39)
    d = A(np.cos(g), 0, np.sin(g))
    n = A(-d[2], 0, d[0])
    at = A(0, 0, 0)
    buster(d, -n, at, tone=0.50, metal=0.35)
    fe = mat("Feather", 0.96, 0.8, hd=True, sep=0.8, crease=False, line=0.8)
    q = mat("Quill", 0.30, 0.5, hd=True, sep=0.8)
    t = at + d * 5.30 + n * 0.10
    ln = [t + A(0.55, -0.1, 0.05), t + A(0.15, -0.1, 0.10), t + A(-0.55, -0.1, 0.32), t + A(-1.25, -0.1, 0.72), t + A(-1.75, -0.1, 1.28)]
    sheet("Fe", ln[1:], (0.12, -1, 0.25), [0.05, 0.30, 0.36, 0.33, 0.03], fe, vein=34, ridge=0.012, saw=0.20, nsaw=13, wave=0.05, seed=2, solid=0.015)
    c = spline(ln, 60)
    tube("Qu", c + A(0, -0.03, 0), np.linspace(0.034, 0.010, 60), q, n=8)
    room(t + A(0.6, 0, 1.2))

    def draw(B):                                   # 살랑이며 내려온 자취
        for x, z, k in ((-0.35, 1.30, 0.55), (0.35, 0.95, 0.45), (0.05, 1.75, 0.40)):
            pen(B, [t + A(x - k, 0, z + 0.12), t + A(x, 0, z), t + A(x + k * 0.8, 0, z + 0.16)], (1, 8, 1))
    return marks(draw)
