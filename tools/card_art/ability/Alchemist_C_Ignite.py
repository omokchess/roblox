# -*- coding: utf-8 -*-
"""점화 — 불붙은 성냥 하나와 열린 성냥갑"""
import numpy as np
from bloom import tongue
from gear import px, rays
from lib import ball, mat, tube
from props import A, board, look, marks, paper, red, room, rot, wood


def build():
    look(el=22, az=-12, side=0.70, fill=0.93)
    cd = mat("Card", 0.90, 0.9, axis=(0.1, 1, 0.2), sep=1.15)
    sr = mat("Strike", 0.12, 0.9, axis=(0, 0, 1), sep=0.7)
    st = wood("Stick", 0.86, hd=True, sep=0.9)
    hd = mat("Head", 0.14, 0.8, axis=(0, 0, 1), sep=0.7)
    Rz = rot((0, 0, 1), 14)
    B = lambda n, size, m, at: board(n, size, m, R=Rz, at=Rz @ A(*at) + A(-0.35, 0.1, 0), seed=len(n), grain=0.004)
    # 겉갑(위·아래·옆) — 속갑이 왼쪽으로 반쯤 나왔다
    B("Ot", (2.0, 1.35, 0.05), cd, (0.55, 0, 0.66))
    B("Ob", (2.0, 1.35, 0.05), cd, (0.55, 0, 0.03))
    B("Of", (2.0, 0.05, 0.62), sr, (0.55, -0.66, 0.35))
    B("Oh", (2.0, 0.05, 0.62), sr, (0.55, 0.66, 0.35))
    B("Oi", (0.03, 1.26, 0.56), mat("Dk", 0.02, 1.0, crease=False), (0.1, 0, 0.34))
    B("Ov", (0.62, 1.37, 0.055), red("Ov", hd=False, axis=(0.1, 1, 0.2)), (0.55, 0, 0.668))
    B("Ib", (1.35, 1.20, 0.04), cd, (-0.85, 0, 0.09))
    B("If", (1.35, 0.04, 0.46), cd, (-0.85, -0.60, 0.32))
    B("Ih", (1.35, 0.04, 0.46), cd, (-0.85, 0.60, 0.32))
    B("Ie", (0.04, 1.22, 0.46), cd, (-1.52, 0, 0.32))
    for i in range(9):
        y = -0.50 + 0.125 * i
        z = 0.36 + 0.07 * ((i * 2) % 3)
        p, q = Rz @ A(-1.40 + 0.03 * (i % 3), y, z) + A(-0.35, 0.1, 0), Rz @ A(-0.35, y, z - 0.02) + A(-0.35, 0.1, 0)
        tube("Mt%d" % i, np.linspace(p, q, 6), 0.045, st, n=8)
        ball("Mh%d" % i, p, 0.075, hd, 12, sq=(1.35, 1, 1))
    # 불붙은 성냥: 비스듬히 선 한 개비
    a, b = A(1.75, -0.95, 0.12), A(0.45, -0.85, 2.18)
    tube("Lit", np.linspace(a, b, 40), np.interp(np.linspace(0, 1, 40), [0, 0.8, 1], [0.072, 0.066, 0.05]), st, n=14)
    ball("Lh", b, 0.12, hd, 18, sq=(1, 1, 1.15))
    fl = mat("Flame", 1.0, 0.9, hatch=False, glow=0.6)
    f2 = mat("Flame2", 1.0, 0.9, hatch=False, glow=0.6, line=0.65)
    tongue("Fa", [b + A(0.02, 0.05, -0.20), b + A(-0.04, 0.05, 0.22), b + A(0.06, 0.05, 0.78), b + A(-0.02, 0.05, 1.42)], [0.10, 0.38, 0.27, 0.004], fl)
    tongue("Fb", [b + A(0.0, -0.12, -0.05), b + A(-0.02, -0.12, 0.18), b + A(0.03, -0.12, 0.48), b + A(0.0, -0.12, 0.80)], [0.06, 0.19, 0.13, 0.004], f2)
    c = b + A(0, 0, 0.42)
    room(c + A(-1.35, 0, 0), c + A(1.35, 0, 0), c + A(0, 0, 1.35))
    return marks(lambda B_: rays(B_, px(c)[0], [(t, 0, L) for t, L in ((8, 90), (32, 120), (56, 80), (124, 80), (148, 120), (172, 90), (-16, 70), (196, 70))], 190, 9))
