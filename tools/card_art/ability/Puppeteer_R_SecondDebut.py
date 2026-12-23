# -*- coding: utf-8 -*-
"""두 번째 첫 무대 — 막을 활짝 열고 배우를 기다리는 꼬마 인형극장"""
from workshop import *


def build():
    look(el=7, az=-16, side=0.62, fill=0.95)
    wh, st, oak = wood("Wh", 0.92, axis=(0.1, 0.3, 1)), wood("St", 0.24, axis=(0.1, 0.3, 1)), wood("Oak", 0.56, axis=(1, 0.2, 0.3))
    ink, br = black("In"), brass("Br", 0.8)
    rd = red(hd=True)
    cl = mat("Cl", 0.90, 0.85, hd=True, sep=0.95, crease=False)
    W, D = 1.05, 0.55
    for i in range(7):                             # 아래 칸: 줄무늬 널
        x = -W + 2 * W * (i + 0.5) / 7
        board("Lo%d" % i, (2 * W / 7 - 0.01, 0.06, 1.18), (st, wh)[i % 2], at=(x, -D, 0.62), grain=0.004)
    board("LoS", (0.06, 2 * D, 1.18), wh, at=(-W + 0.03, 0, 0.62), grain=0.004)
    board("Bk", (2 * W, 0.05, 2.75), ink, at=(0, D, 1.40), grain=0)
    board("BkS", (0.06, 2 * D, 2.7), oak, at=(-W - 0.02, 0.02, 1.40), grain=0.004)
    board("BkR", (0.06, 2 * D, 2.7), oak, at=(W + 0.02, 0.02, 1.40), grain=0.004)
    board("Sh", (2 * W + 0.44, 0.50, 0.10), oak, at=(0, -D - 0.10, 1.27), seed=2)
    board("Bs", (2 * W + 0.30, 2 * D + 0.26, 0.12), oak, at=(0, 0, 0.06), seed=3)
    for s in (-1, 1):                              # 앞 기둥
        shaft("Co%d" % s, [(0.001, 0), (0.12, 0), (0.12, 0.08), (0.075, 0.14), (0.085, 0.60), (0.070, 1.10), (0.12, 1.16), (0.12, 1.26), (0.001, 1.26)], wh, at=(s * (W + 0.02), -D - 0.04, 1.32), n=40, smooth=0)
        # 양옆으로 걷은 막
        q = np.linspace(0, 1, 50)[:, None]
        k = np.linspace(0, 1, 50)[None]
        wd = np.interp(q, [0, 0.45, 0.62, 0.72, 1.0], [0.92, 0.55, 0.22, 0.24, 0.40])
        x = s * (W - 0.06 - wd * k)
        y = -D + 0.10 + 0.07 * np.sin(k * np.pi * 7) + 0 * q
        grid("Dp%d" % s, np.stack([x, y, 2.56 - 1.24 * q + 0 * k], -1), cl, hd="v", solid=0.02)
        tube("Ti%d" % s, spline([(s * (W - 0.02), -D - 0.02, 1.86), (s * (W - 0.16), -D - 0.06, 1.76), (s * (W - 0.34), -D - 0.02, 1.84)], 20), 0.045, red("Ti%d" % s), n=10)
        tassel("Tz%d" % s, (s * (W - 0.17), -D - 0.10, 1.76), 0.30, red("Tz%d" % s))
    # 물결 처마와 박공
    n = 7
    for i in range(n):
        x = -W - 0.06 + (2 * W + 0.12) * (i + 0.5) / n
        w = (2 * W + 0.12) / n
        cutout("Sc%d" % i, np.vstack([[(w / 2, 0.12), (-w / 2, 0.12)], oval((0, -0.12), w / 2, 0.16, 16, 180, 360)]), 0.035, rd if i % 2 == 0 and False else (red("Rs%d" % i, hd=False, axis=(1, 0, 0)) if i % 2 == 0 else wh), STAND, (x, -D - 0.14, 2.52), r=0.01, vox=0.01)
    board("Ar", (2 * W + 0.40, 0.34, 0.12), oak, at=(0, -D - 0.02, 2.70), seed=5)
    ped = np.vstack([[(-W - 0.12, 0), (W + 0.12, 0)], oval((0, 0.0), W * 0.86, 0.72, 24, 6, 174)])
    cutout("Pd", ped, 0.05, st, STAND, (0, -D + 0.02, 2.76), r=0.02)
    flat_star("Sr", (0, -D - 0.06, 3.07), 0.27, br, half=0.03)
    for s in (-1, 1):
        ball("Fb%d" % s, (s * (W + 0.10), -D, 2.88), 0.11, br, 16)
    ball("Ft", (0, -D + 0.02, 3.56), 0.10, br, 16)
