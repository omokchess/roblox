# -*- coding: utf-8 -*-
"""흐름 — 점점 커지며 차례로 기우는 도미노 넷(막아 낸 힘이 다음 것으로 불어난다)"""
import numpy as np
from gear import back, px, shot, stroke
from lib import RH, RW, ball, lathe, mat, rot, tube
from props import A, basis, board, look


def build():
    look(el=17, az=-34, side=0.72, fill=0.80)
    bone = mat("Bone", 0.88, 0.5, axis=(0.1, 0.3, 1), sep=1.05)
    ink = mat("Pip", 0.0, 1.0, crease=False)
    red = mat("Bar", 0.36, 0.6, axis=(0, 1, 0), red=True, sep=0.75)
    X, prev = 0.0, None
    pips = {1: [(0, 0)], 2: [(-1, 1), (1, -1)], 3: [(-1, 1), (0, 0), (1, -1)], 4: [(-1, -1), (-1, 1), (1, -1), (1, 1)], 5: [(-1, -1), (-1, 1), (1, -1), (1, 1), (0, 0)]}
    for i, (h, th, up, lo) in enumerate(((1.25, 66, 1, 1), (1.75, 47, 2, 1), (2.35, 27, 3, 2), (3.05, 8, 5, 3))):
        t, g = 0.17 * h ** 0.75, np.radians(th)
        if prev:                                                         # 앞 말의 윗모서리가 이 말의 왼 면에 닿게
            x, z = prev
            X = x - z * np.tan(g) + t / np.cos(g) + 0.01
        prev = (X + h * np.sin(g), h * np.cos(g))
        # 국소: x 두께(왼쪽으로 -t), y 폭, z 높이. 오른쪽 아래 모서리를 딛고 기운다
        R = rot((0, 1, 0), th)
        F = np.stack([R @ A(0, 0, 1), R @ A(0, 1, 0), R @ A(-1, 0, 0)], 1)          # 판자의 길이·폭·두께 쪽
        at = A(X, 0, 0)
        w = h * 0.50
        o = lambda *q: R @ A(*q) + at
        board("D%d" % i, (h, w, t), bone, R=F, at=o(-t / 2, 0, h / 2), r=0.04 * h ** 0.5, grain=0.0)
        f = -t - 0.004
        tube("Bar%d" % i, np.array([o(f, -w * 0.40, h / 2), o(f, 0, h / 2), o(f, w * 0.40, h / 2)]), 0.028 * h ** 0.6, red, n=10, flat=1.0)
        for n, zc in ((up, 0.75), (lo, 0.25)):
            for k, (a, b) in enumerate(pips[n]):
                r = 0.050 * h
                lathe("P%d%g%d" % (i, zc, k), [(r, 0), (r * 0.9, 0.012), (0.001, 0.014)], ink, n=24, at=o(-t + 0.004, a * w * 0.26, h * (zc + b * 0.125)), R=F)
    f = shot()
    B = np.zeros((RH, RW))
    h, g = 3.05, np.radians(8)
    for r, a0, a1, w in ((h + 0.24, 9, 24, 8), (h + 0.46, 10, 20, 6), (h * 0.80, 13, 21, 5)):         # 마지막 말이 넘어가는 쪽
        q = np.radians(np.linspace(a0, a1, 24))
        stroke(B, px(np.stack([X + r * np.sin(q), 0 * q - 0.4, r * np.cos(q)], -1)), [1, w, w])
    f["black"] = B * back(f)
    return f
