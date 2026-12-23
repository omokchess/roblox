# -*- coding: utf-8 -*-
"""알리오스의 섬광 — 접시 위의 가루가 확 타오르는 마그네슘 섬광등(옛 사진사의 플래시)"""
import numpy as np
from gear import px, rays
from lib import lathe, mat, tube
from props import A, brass, board, look, marks, red, room, shaft, wood, coil, iron
from stars import flat_star


def build():
    look(el=7, side=0.72, fill=0.95, ground=False)
    oak = wood("Haft", 0.40, axis=(0, 0, 1))
    br = brass("Tray", 0.62, axis=(1, 0.1, 0.1))
    dk = iron("Iron", 0.26)
    fl = mat("Fl", 1.0, 1.0, hatch=False, glow=2.0, line=1.5)
    core = mat("Core", 1.0, 1.0, hatch=False, glow=2.0, red=True, line=1.3)
    shaft("Haft", [(0.001, -1.9), (0.20, -1.9), (0.23, -1.8), (0.17, -1.6), (0.19, -0.9), (0.15, -0.5), (0.001, -0.5)], oak, smooth=0)
    shaft("Rod", [(0.12, -0.55), (0.16, -0.5), (0.16, -0.36), (0.08, -0.30), (0.08, 0.32), (0.16, 0.40), (0.001, 0.42)], br, smooth=0)
    tube("Rd", coil(np.eye(3), (0, 0, 0), 0.20, -1.55, -1.0, 6), 0.05, red(), n=10)
    board("Tray", (2.5, 0.75, 0.10), br, at=(0, 0, 0.46), grain=0)
    for s in (-1, 1):
        board("Ty%d" % s, (2.5, 0.09, 0.26), br, at=(0, s * 0.36, 0.56), grain=0)
        board("Tx%d" % s, (0.09, 0.78, 0.26), dk, at=(s * 1.22, 0, 0.56), grain=0)
    tube("Trig", np.array([A(0.10, -0.1, -0.42), A(0.42, -0.1, -0.52), A(0.50, -0.1, -0.85)]), 0.045, dk, n=10)
    C = A(0, 0, 1.55)
    flat_star("Burst", C + A(0, 0.12, 0), 1.22, fl, n=13, inner=0.58, half=0.03)
    flat_star("In", C + A(0, -0.10, -0.05), 0.62, core, n=11, inner=0.55, half=0.02, turn=9)
    room(C + A(-1.75, 0, 0), C + A(1.75, 0, 0), C + A(0, 0, 1.75))
    return marks(lambda B: rays(B, px(C)[0], [(b, 0, L) for b, L in ((2, 60), (20, 95), (40, 60), (58, 95), (76, 60), (90, 80), (104, 60), (122, 95), (140, 60), (160, 95), (178, 60))], np.linalg.norm(px(C + A(1.22, 0, 0))[0] - px(C)[0]) + 22, 11))
