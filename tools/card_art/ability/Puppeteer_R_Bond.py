# -*- coding: utf-8 -*-
"""끊을 수 없는 인연 — 서로 꿰인 채 떨어지지 않는 두 쇠고리(고리 마술), 붉은 리본으로 맺었다"""
from workshop import *


def build():
    look(el=8, side=0.74, fill=0.93, ground=False)
    s1 = mat("S1", 0.90, 0.25, 0.7, hd=True, sep=0.85, crease=False)
    s2 = mat("S2", 0.34, 0.25, 0.7, hd=True, sep=0.8, crease=False)
    a, b = A(-0.72, 0, 1.4), A(0.72, 0, 1.4)
    hoop("Ra", a, rot((1, 0, 0), 24) @ rot((0, 0, 1), 0) @ STAND, 1.18, 0.135, s1, 160)
    hoop("Rb", b, rot((1, 0, 0), -24) @ STAND, 1.18, 0.135, s2, 160)
    bow("Bw", (0.0, -0.62, 0.42), 0.72, red(), tails=((-0.55, -0.75), (0.60, -0.70)))
    c = A(0, 0, 1.4)

    def draw(B):
        for x, s in ((-2.12, -1), (2.12, 1)):
            for z, w in ((0.55, 8), (0.25, 10), (-0.05, 8)):
                pen(B, [A(x, 0, 1.5 + z), A(x + s * 0.18, 0, 1.5 + z * 1.15), A(x + s * 0.34, 0, 1.5 + z * 1.3)], (w, w, 1))
    room((-2.45, 0, 1.4), (2.45, 0, 1.4))
    return marks(draw)
