# -*- coding: utf-8 -*-
"""페르마타 — 방석 위에 멈춘 지휘봉. 다시 들어 올릴 때까지 소리가 머문다"""
import numpy as np
from carve import sdf
from lib import ball, lathe, mat, noise3, tube
from props import red, rope, look, basis, A, unit


def build():
    look(el=33, side=0.72, fill=0.92)
    cu = mat("Cush", 0.88, 0.9, axis=(0.3, 1, 0.2), sep=1.1, crease=False)
    wh = mat("Bat", 1.0, 0.5, hd=True, sep=0.9)
    ck = mat("Cork", 0.46, 0.8, axis=(1, 0.3, 0.1), sep=0.8)
    rd = red()
    a, b = 1.62, 1.20

    def pil(P):
        x, y = np.abs(P[:, 0]) / a, np.abs(P[:, 1]) / b
        e = np.maximum(1 - x ** 2.4, 0) * np.maximum(1 - y ** 2.4, 0)
        h = 0.62 * e ** 0.42 + 0.03
        ed = np.maximum(np.abs(P[:, 0]) - a * (1 - 0.10 * (1 - np.clip(y, 0, 1) ** 2)), np.abs(P[:, 1]) - b * (1 - 0.10 * (1 - np.clip(x, 0, 1) ** 2)))
        dent = 0.10 * np.exp(-((P[:, 1] - 0.36 * P[:, 0]) / 0.16) ** 2) * (P[:, 2] > 0.62)
        return np.maximum((np.abs(P[:, 2] - 0.62) - h + dent) * 0.55, ed)
    wr = lambda V: 0.02 * noise3(V, 2.4, 3) + 0.03 * np.abs(noise3(V * A(1, 1, 0.4), 1.8, 5)) * np.clip(np.hypot(V[:, 0] / a, V[:, 1] / b) - 0.5, 0, 1)
    sdf("Pil", pil, A(-1.8, -1.4, -0.1), A(1.8, 1.4, 1.4), 0.018, cu, disp=wr)
    q = []
    for i in range(4):                             # 둘레의 붉은 끈
        c = [(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]
        for t in np.linspace(0, 1, 40, endpoint=False):
            x, y = (c[i][j] + (c[i + 1][j] - c[i][j]) * t for j in (0, 1))
            q.append((x * a * (1 - 0.10 * (1 - y * y)), y * b * (1 - 0.10 * (1 - x * x)), 0.62))
    rope("Cd", np.array(q + q[:2]), 0.060, mat("Hemp", 0.55, 0.8, hd=True, sep=0.8))
    for i, (x, y) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):         # 귀마다 술
        p = A(x * a, y * b, 0.60)
        o = unit(A(x, y * 0.8, -0.9))
        ball("Kb%d" % i, p + o * 0.10, 0.105, rd, 14)
        lathe("Ts%d" % i, [(0.05, 0.10), (0.10, 0.16), (0.09, 0.22), (0.16, 0.58), (0.001, 0.60)], rd, n=26, at=p, R=basis(o, A(0, 0, 1) if abs(o[2]) < 0.9 else A(1, 0, 0)))
    g = np.radians(20)
    d = unit(A(np.cos(g), np.sin(g), 0.045))
    o = A(0.02, 0.0, 1.20)
    tube("Bat", np.linspace(o - d * 1.10, o + d * 1.98, 40), np.linspace(0.058, 0.022, 40), wh, n=12)
    lathe("Cork", [(0.001, -0.42), (0.13, -0.38), (0.19, -0.22), (0.17, 0.02), (0.09, 0.26), (0.055, 0.34)], ck, n=50, at=o - d * 1.10, R=basis(d, A(0, 0, 1)), smooth_prof=40)
