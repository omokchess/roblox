# -*- coding: utf-8 -*-
"""바람의 검 — 칼날처럼 접은 종이 바람개비가 바람을 받아 돈다. 막대에 붉은 끈"""
import numpy as np
from lib import ball, grid, mat, rot, tube
from props import A, STAND, arcs, bow, brass, look, marks, paper, red, wood


def build():
    look(el=6, side=0.66, fill=0.86, ground=False)
    out = paper("Out", 0.97, axis=(0.1, 0.2, 1), sep=1.1, hd=True)
    back = mat("Back", 0.34, 0.8, hd=True, sep=0.85, crease=False)
    R = rot((0, 0, 1), 12) @ rot((0, 1, 0), 10) @ STAND
    C = A(0, 0, 0)
    n = 40
    for i in range(4):                            # 네 귀를 가운데로 접은 날개: 반쪽은 판, 반쪽은 말려 가운데 못으로
        Rz = rot((0, 0, 1), 90 * i)
        c, e, tip = A(0, 0, 0.02), A(1.55, 0, 0.0), A(1.45, 1.45, 0.05)
        s, t = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n))
        flat = (c * (1 - t[..., None]) + e * t[..., None]) * (1 - s[..., None]) + (c * (1 - t[..., None]) + tip * t[..., None]) * s[..., None]
        grid("Flat%d" % i, flat @ (R @ Rz).T + C, back, hd="v", solid=0.012)
        # 말린 쪽: e 모서리 → 불룩하게 말려 가운데로
        a = A(1.55, 0, 0) * (1 - s[..., None]) + tip * s[..., None]                        # 바깥 가장자리
        b = A(0.05, 0.05, 0.36)
        k = t[..., None]
        P = a * (1 - k) + b * k
        P[..., 2] += 0.55 * np.sin(np.pi * t * 0.92) * (1 - 0.35 * s)
        P[..., :2] += (np.sin(np.pi * t) * 0.20)[..., None] * A(0.5, -0.5)
        grid("Curl%d" % i, P @ (R @ Rz).T + C, out, hd="u", solid=0.012)
    ball("Pin", C + R @ A(0, 0, 0.44), 0.13, brass("Pin", 0.75), n=20)
    tube("Pole", np.array([C + R @ A(0, 0, -0.14), C + A(0.03, 0.12, -1.6), C + A(0.05, 0.12, -3.1)]), 0.07, wood("Pole", 0.45, hd=True), n=14)
    bow("Bow", A(0.03, -0.02, -1.95), 0.46, red())
    return marks(lambda B: arcs(B, C, R @ A(1, 0, 0), R @ A(0, 1, 0), [(1.98, 152, 198, 9), (1.98, 152, 198, 9), (1.98, -28, 18, 9), (2.2, 162, 190, 6), (2.2, -18, 10, 6)]))
