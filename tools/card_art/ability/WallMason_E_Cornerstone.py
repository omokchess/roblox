# -*- coding: utf-8 -*-
"""초석 — 사슬에 매달려 제자리로 내려오는 별 새긴 첫 돌. 비워 둔 모서리 하나만을 위한 돌이다"""
from workshop import *


def build():
    look(el=13, az=-24, side=0.64, fill=0.96)
    m, dk, ir = stone(tone=0.90), stone("Dk", 0.62), iron("Ir", 0.24, axis=(1, 0, 0.2))
    C = A(0, 0, 1.52)
    block("Cs", C, (1.62, 1.15, 0.98), m, 3, margin=0.11)
    flat_star("St", C + A(0, -0.585, 0.0), 0.36, mat("St", 0.10, 0.8, axis=(1, 0, 0), sep=0.8), half=0.03)
    hoop("Rs", C + A(0, -0.585, 0), STAND, 0.44, 0.022, mat("Rs", 0.2, 0.8, sep=0.8), 60)
    # 붉은 멜빵 두 줄과 고리, 위로 오르는 사슬
    rd = red()
    e = C + A(0, 0, 1.12)
    for s in (-1, 1):
        x = s * 0.56
        strip("Sl%d" % s, [e, C + A(x, -0.30, 0.53), C + A(x, -0.60, 0.46), C + A(x, -0.60, 0), C + A(x, -0.60, -0.52)], (1, 0, 0.0), 0.062, rd, solid=0.03)
        strip("Sb%d" % s, [e, C + A(x, 0.30, 0.53), C + A(x, 0.60, 0.46), C + A(x, 0.60, 0)], (1, 0, 0.0), 0.062, rd, solid=0.03)
    hoop("Hk", e + A(0, 0, 0.12), STAND, 0.15, 0.05, ir, 40)
    links("Ch", np.array([e + A(0, 0, 0.26), e + A(0, 0, 1.20)]), ir, L=0.34, W=0.22, r=0.042)
    # 밑에 깔린 바닥돌: 가운데가 이 돌의 자리
    for i, (x, y, w, dp) in enumerate(((-1.52, 0, 0.98, 1.2), (1.52, 0, 0.98, 1.2))):
        block("Fd%d" % i, (x, y, 0.40), (w, dp, 0.80), dk, 11 + i, margin=0.09)
    block("Bt", (0, 0, 0.11), (2.02, 1.3, 0.22), dk, 15, margin=0.04)

    def draw(B):
        for x in (-0.62, -0.30, 0.30, 0.62):
            pen(B, [C + A(x * 2.1, 0, 0.95 if abs(x) > 0.5 else 1.15), C + A(x * 2.1, 0, 0.62 if abs(x) > 0.5 else 1.32)], (1, 8), 8)
    return marks(lambda B: None, lambda O: [pen(O, [A(x, -0.62, 0.88), A(x, -0.62, 0.66)], (9, 1), 8) for x in (-0.55, 0, 0.55)] and None)
