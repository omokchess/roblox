# -*- coding: utf-8 -*-
"""두 자루의 검 — 엇갈려 붉은 끈으로 묶인 버스터 소드 두 자루(온 길이, 게임 비율). 하나는 밝고(질서) 하나는 어둡다(폭동)"""
import numpy as np
from buster import buster
from props import red, look, bow, A


def build():
    look(el=3, lens=100, side=0.72, fill=0.94, ground=False)
    C = A(0, 0, 0)
    for s, tone, metal in ((-1, 0.16, 0.6), (1, 0.95, 0.1)):
        g = np.radians(41)
        d = A(s * np.sin(g), 0, np.cos(g))
        buster(d, A(-s * np.cos(g), 0, np.sin(g)), C + A(0, -0.34 * s, 0) - d * 1.75, tone=tone, metal=metal)
    bow("Bow", C + A(0, -0.72, -0.05), 0.72, red(), tails=((-0.42, -1.30), (0.50, -1.15)))
