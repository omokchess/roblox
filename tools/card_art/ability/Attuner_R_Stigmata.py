# -*- coding: utf-8 -*-
"""별의 상흔 — 별 모양 낙인 쇠와, 막 찍혀 별이 까맣게 남은 널판"""
import numpy as np
from gear import black
from lib import mat, rot, tube, unit
from props import A, FLAT, basis, board, hoop, iron, look, marks, pen, red, wood, coil
from stars import flat_star


def build():
    look(el=30, side=0.73, fill=0.92)
    oak = wood("Plank", 0.42, axis=(0.1, 1, 0.3))
    ir = iron("Iron", 0.36, hd=True)
    ink = black("Burn", 0.8)
    M = rot((0, 0, 1), -12)
    board("Plank", (3.7, 1.9, 0.26), oak, M, at=(0, 0, 0.13), seed=4)
    for s in (-1, 1):
        board("Bat%d" % s, (0.26, 2.0, 0.14), wood("Bt%d" % s, 0.26, axis=(1, 0, 0.3)), M, at=M @ A(s * 1.45, 0, 0.32), seed=6)
    c = M @ A(-0.62, -0.08, 0)
    flat_star("Burn", c + A(0, 0, 0.28), 0.68, ink, M @ rot((0, 0, 1), 8), half=0.02)
    # 낙인 쇠: 막 들려 비스듬히 뜬 별 머리와 긴 자루
    e = A(0.75, -0.10, 1.20)
    d = unit(A(0.58, -0.36, 0.76))        # 별꼴이 보이게 자루를 앞으로 기울인다
    R = basis(d, A(0.2, -1, 0.0))
    flat_star("Head", e, 0.72, mat("Hd", 0.40, 0.5, 0.5, axis=(0.3, 0.2, 1), sep=0.85), R, half=0.11)
    tube("Rod", np.linspace(e + d * 0.08, e + d * 2.35, 20), 0.115, ir, n=14)
    tube("Grip", coil(R, e, 0.15, 1.40, 2.20, 6), 0.080, red(), n=10)
    hoop("Loop", e + d * 2.62, np.stack([d, unit(np.cross(A(0, 1, 0), d)), A(0, 1, 0)], 1), 0.27, 0.085, ir)

    def draw(B):
        pass

    def over(O):
        b = c + A(0, 0, 0.35)
        for x, w in ((-0.55, 8), (-0.18, 10), (0.16, 7)):
            pen(O, [b + A(x, 0, 0.35), b + A(x - 0.12, 0, 0.62), b + A(x + 0.10, 0, 0.92), b + A(x - 0.05, 0, 1.25)], (1, w, w, 1))
        for k in range(5):                         # 별 둘레로 그을린 짧은 획
            a = np.radians(98 + 72 * k + 36 - 12)
            q = c + A(0, 0, 0.27)
            pen(O, [q + A(np.cos(a), np.sin(a), 0) * 0.52, q + A(np.cos(a), np.sin(a), 0) * 0.78], (8, 5, 1), 12)
    return marks(draw, over)
