# -*- coding: utf-8 -*-
"""역습 표식 — 막 찍어 낸 붉은 도장 무늬(네모 테 안의 동그라미와 네 귀)와 돌 도장, 뚜껑 닫은 인주함. 글자는 없다"""
import numpy as np
from lib import ball, lathe, mat, rot
from carve import box, sdf, smin
from props import A, board, cutout, look, oval, paper, red


def build():
    look(el=36, side=0.67, fill=0.84)
    pap = paper("Paper", 1.0, axis=(0.3, 1, 0), sep=1.2)
    st = mat("Jade", 0.52, 0.35, axis=(0.2, 0.25, 1), sep=0.92)
    por = mat("Porcelain", 0.90, 0.25, axis=(0, 0, 1), sep=1.0)
    rd = red("Print", hd=False, axis=(1, 0.4, 0.1), line=0.8)
    R = rot((0, 0, 1), 12)
    board("Paper", (3.5, 2.6, 0.05), pap, R, at=(-0.1, 0, 0.025), grain=0, r=0.01)
    C = A(-0.72, -0.28, 0.055)
    s = 0.66                                      # 찍힌 무늬: 네모 테 + 고리 + 점 + 네 귀의 세모
    cutout("Fr", [(-s, -s), (s, -s), (s, s), (-s, s)], 0.012, rd, R, C, r=0.004, vox=0.011, holes=[[(-s + .11, -s + .11), (s - .11, -s + .11), (s - .11, s - .11), (-s + .11, s - .11)]])
    cutout("Ring", oval((0, 0), 0.40), 0.012, rd, R, C, r=0.004, vox=0.010, holes=[oval((0, 0), 0.29)])
    cutout("Dot", oval((0, 0), 0.13), 0.012, rd, R, C, r=0.004, vox=0.008)
    for i, (x, y) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        cutout("Tr%d" % i, [(x * 0.49, y * 0.49), (x * 0.49, y * 0.27), (x * 0.27, y * 0.49)], 0.012, rd, R, C, r=0.004, vox=0.008)
    # 돌 도장: 네모 기둥 위에 웅크린 둥근 손잡이
    B = A(0.75, 0.42, 0.05)
    def seal(P):
        d = box(P, A(0.44, 0.44, 0.52), 0.05, at=(0, 0, 0.52))
        k = np.linalg.norm((P - A(0, 0, 1.40)) / A(1, 0.8, 1.05), axis=-1) - 0.34
        n = np.maximum(np.hypot(P[:, 0], P[:, 1]) - 0.22, np.abs(P[:, 2] - 1.12) - 0.12)
        d = smin(d, smin(n, k * 0.8, 0.10), 0.05)
        return np.maximum(d, -(np.hypot(P[:, 0], P[:, 2] - 1.42) - 0.10))        # 끈 구멍
    sdf("Seal", seal, A(-0.5, -0.5, -0.02), A(0.5, 0.5, 1.8), 0.014, st, R=rot((0, 0, 1), -20), at=B)
    # 인주함
    D = A(1.15, -0.85, 0.0)
    lathe("Pot", [(0.40, 0.05), (0.50, 0.08), (0.56, 0.22), (0.54, 0.36), (0.48, 0.38), (0.46, 0.30)], por, n=90, at=D, smooth_prof=40)
    lathe("Lid", [(0.52, 0.0), (0.57, 0.05), (0.55, 0.13), (0.30, 0.20), (0.10, 0.22), (0.10, 0.28), (0.001, 0.30)], por, n=90, at=D + A(0, 0, 0.36))
