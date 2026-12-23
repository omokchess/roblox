# -*- coding: utf-8 -*-
"""미끌미끌 — 밟으면 미끄러질 바나나 껍질. 꼭지에 붉은 딱지 띠"""
import numpy as np
from bloom import sheet
from gear import px, stroke
from lib import ball, mat, spline, tube
from props import A, look, marks, pen, red, room


def build():
    look(el=17, side=0.74, fill=0.90, crease=0.2)
    out = mat("Peel", 0.74, 0.6, hd=True, sep=1.05, crease=False)
    inn = mat("Pith", 0.99, 0.9, hd=True, sep=1.4, crease=False)
    tip = mat("Tip", 0.10, 0.8, axis=(0, 0, 1), sep=0.8, crease=False)
    stm = mat("Stm", 0.62, 0.6, hd=True, sep=0.8, crease=False)
    # 갈래 넷: 꼭대기에서 벌어져 바닥에 눕고 끝이 들린다. (방위, 길이, 끝 들림)
    for i, (g, L, up) in enumerate(((92, 1.6, 0.05), (174, 2.35, 0.16), (6, 2.35, 0.12), (236, 2.15, 0.05), (304, 2.2, 0.06))):
        d = A(np.cos(np.radians(g)), np.sin(np.radians(g)), 0)
        e = A(-d[1], d[0], 0)
        line = [A(0, 0, 1.46), d * 0.34 + A(0, 0, 1.26), d * 0.70 + A(0, 0, 0.74), d * L * 0.56 + A(0, 0, 0.24), d * L * 0.80 + e * 0.10 + A(0, 0, 0.12), d * L + e * 0.34 + A(0, 0, 0.10 + up)]
        wd = [0.13, 0.32, 0.44, 0.44, 0.27, 0.035]
        nrm = d + A(0, 0, 0.9)
        sheet("Pl%d" % i, line, nrm, wd, out, cup=-0.34, vein=0, ridge=0.05, ns=80, nt=31, solid=0.05, seed=i)
        sheet("In%d" % i, [p - unit_(nrm) * 0.075 for p in line], nrm, [w * 0.97 for w in wd], inn, cup=-0.34, vein=0, ns=80, nt=31, solid=0.03, seed=i)
        ball("Tp%d" % i, line[-1], 0.055, tip, 12)
    c = spline([(0, 0, 1.40), (0.02, 0, 1.68), (0.14, 0, 1.98), (0.42, 0, 2.26)], 40)
    tube("Stem", c, np.interp(np.linspace(0, 1, 40), [0, 0.3, 0.8, 1], [0.24, 0.155, 0.12, 0.15]), stm, n=20, hd="v")
    tube("Cut", spline([(0.42, 0, 2.26), (0.47, 0, 2.30)], 6), 0.155, tip, n=20)
    tube("Bd", c[16:26], 0.165, red("Bd"), n=24)
    room(A(-2.45, 0, 0.3), A(2.45, 0, 0.3))

    def over(O):                                    # 익은 껍질의 갈색 점과 짧은 줄
        rng = np.random.default_rng(5)
        for x, y, z in ((-0.42, -0.62, 0.86), (-0.62, -0.98, 0.44), (0.52, -0.70, 0.78), (0.72, -1.06, 0.40), (-1.05, -0.12, 0.42), (1.08, -0.12, 0.44), (-0.80, -1.22, 0.30), (0.28, -0.52, 1.10)):
            for _ in range(2):
                p = A(x, y, z) + rng.uniform(-0.07, 0.07, 3)
                q = px(np.array([p, p + (p - A(0, 0, 1.6)) * 0.06]))
                stroke(O, q, [5, rng.uniform(8, 14), 4])

    def draw(B):                                    # 미끄러진 자국
        for y, a, b, w in ((-1.75, 0.55, 1.75, 10), (-1.98, 0.85, 1.95, 7)):
            pen(B, [A(a, y - 0.5, 0), A((a + b) / 2, y - 0.47, 0), A(b, y - 0.36, 0)], (1, w, 1))
    return marks(draw, over)


def unit_(v):
    return v / np.linalg.norm(v)
