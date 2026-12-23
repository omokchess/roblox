# -*- coding: utf-8 -*-
"""덧대기 — 겹겹이 덮어 오르는 지붕널. 이미 덮인 자리 위로 한 장을 더 얹는다"""
from workshop import *


def build():
    look(el=20, az=-27, side=0.68, fill=0.95)
    sh = [mat("Sh%d" % i, t, 0.8, axis=(1, 0.1, 0.1), sep=0.95) for i, t in enumerate((0.90, 0.62, 0.76))]
    oak, rd = wood("Oak", 0.45, axis=(0.1, 0.3, 1)), red(hd=False, axis=(1, 0.1, 0.1), tone=0.5)
    g = 42
    sl = A(0, -np.cos(np.radians(g)), -np.sin(np.radians(g)))      # 처마 쪽
    nr = A(0, -np.sin(np.radians(g)), np.cos(np.radians(g)))
    R = np.stack([A(1, 0, 0), -sl, np.cross(A(1, 0, 0), -sl)], 1)
    top = A(0, 0.72, 2.55)
    W, L = 1.55, 2.55
    # 서까래와 널
    for x in (-1.40, 0, 1.40):
        beam("Rf%g" % x, top + A(x, 0, 0) - nr * 0.20, top + A(x, 0, 0) + sl * L - nr * 0.20, (0.16, 0.18), oak, face=nr)
    for k in range(6):
        q = top + sl * (0.15 + k * 0.45) - nr * 0.07
        beam("Lt%d" % k, q + A(-W, 0, 0), q + A(W, 0, 0), (0.16, 0.06), oak, face=nr)
    rng = np.random.default_rng(3)
    n = 6
    w = 2 * W / n
    for j in range(5):                             # 아래 줄부터 다섯 줄, 맨 윗줄은 왼쪽만
        for i in range(n + (j % 2)):
            x = -W + w * (i + (0.5 if j % 2 == 0 else 0.0))
            if j == 4 and i > 2:
                continue
            ww = w / 2 * 0.95
            c = top + sl * (L - 0.02 - 0.42 * j) + nr * (0.045 + rng.uniform(0, 0.012)) + A(x, 0, 0)
            p = np.vstack([[(ww, 0.62), (-ww, 0.62), (-ww, 0.10)], oval((0, 0.10), ww, 0.13, 14, 180, 360), [(ww, 0.10)]])
            cutout("S%d_%d" % (j, i), p, 0.032, sh[(i * 2 + j) % 3], R @ rot((1, 0, 0), 4.5) @ rot((0, 0, 1), rng.uniform(-1.5, 1.5)), c, r=0.012, vox=0.013)
    ww = w / 2
    p = np.vstack([[(ww, 0.62), (-ww, 0.62), (-ww, 0.10)], oval((0, 0.10), ww, 0.13, 14, 180, 360), [(ww, 0.10)]]) * 1.12
    cutout("New", p, 0.038, rd, R @ rot((1, 0, 0), 12) @ rot((0, 0, 1), -12), top + sl * (L - 1.38) + nr * 0.42 + A(0.80, 0, 0), r=0.012, vox=0.012)
    for x in (-1.40, 1.40):                        # 받치는 기둥
        beam("Pf%g" % x, A(x, -1.0, 0), A(x, -1.0, 0.70), (0.16, 0.16), oak)
        beam("Pb%g" % x, A(x, 0.60, 0), A(x, 0.60, 2.30), (0.16, 0.16), oak)
    beam("Sil", A(-1.55, -1.0, 0.72), A(1.55, -1.0, 0.72), (0.14, 0.16), oak)
