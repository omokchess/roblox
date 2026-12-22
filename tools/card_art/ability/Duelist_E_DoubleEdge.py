# -*- coding: utf-8 -*-
"""양날의 검 — 머리와 끝을 엇바꿔 묶은 레이피어 두 자루(온 길이, 게임 비율). 한쪽은 붉은 끈 자루, 한쪽은 검은 자루"""
import numpy as np
from lib import mat, tube
from props import A, look, toward, true_rapier, unit


def build():
    look(el=6, lens=100, ground=False, sky=0.9, fill=0.95)
    C = 1.96                                            # 온 길이의 가운데
    for s, base, tag, red in ((1, 40, "A", True), (-1, 58, "B", False)):
        g = np.radians(base)
        d = s * A(np.cos(g), 0, np.sin(g))
        n = A(-np.sin(g), -0.30, np.cos(g))
        true_rapier(toward(d, n), A(0, -0.06 * s, 0) - d * C, tag=tag, grip_red=red)
    cord = mat("Cord", 0.35, 0.7, hd=True, red=True, sep=0.7, line=0.8)
    # 엇갈린 자리를 X 로 묶은 끈과 짧은 꼬리 둘
    m = np.radians(49)
    ax, nn = A(np.cos(m), 0, np.sin(m)), A(-np.sin(m), 0, np.cos(m))
    t = np.linspace(0, 2 * np.pi * 3, 160)
    p = np.outer(0.17 * np.cos(t), nn) + np.outer(0.16 * np.sin(t), A(0, 1, 0)) + np.outer(np.linspace(-0.17, 0.17, 160), ax)
    tube("Coil", p, 0.036, cord, n=10)
    for k, q in enumerate(([(0, -0.2, 0), (0.20, -0.26, -0.18), (0.24, -0.24, -0.46), (0.42, -0.24, -0.66)], [(0, -0.2, 0), (-0.02, -0.28, -0.26), (0.10, -0.26, -0.52), (0.02, -0.26, -0.82)])):
        from lib import spline
        tube("Tail%d" % k, spline(q, 50), 0.034, cord, n=10)
