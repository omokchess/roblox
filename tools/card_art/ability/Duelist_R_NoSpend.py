# -*- coding: utf-8 -*-
"""불소모 — 윗칸이 가득한 채 목이 놋쇠 핀으로 막혀 한 알도 떨어지지 않는 모래시계. 유리는 찍은 뒤 펜 선으로만 긋는다"""
import numpy as np
from gear import px, shot, stroke
from lib import RH, RW, lathe, mat, spline, tube
from props import A, brass, look, shaft, strip, wood

GLASS = [(0.10, 0.0), (0.24, 0.17), (0.62, 0.48), (0.82, 0.88), (0.80, 1.22), (0.62, 1.46)]   # 목(z 0) → 윗칸 끝


def build():
    look(el=9, side=0.70, fill=0.92)
    oak = wood("Oak", 0.45, axis=(0, 0, 1), sep=0.9)
    dark = wood("Dark", 0.28, axis=(0, 0, 1), sep=0.85)
    sand = mat("Sand", 0.62, 0.95, axis=(0.1, 0.2, 1), sep=0.8, crease=False)
    pin = brass("Pin", 0.72, axis=(1, 0, 0))
    red = mat("Ribbon", 0.35, 0.7, hd=True, red=True, sep=0.75, crease=False, line=0.85)
    C = 1.86                                                      # 목 높이
    disc = [(0.001, 0), (1.10, 0), (1.18, 0.05), (1.18, 0.13), (1.08, 0.18), (1.02, 0.20), (0.98, 0.27), (0.001, 0.27)]
    lathe("Low", disc, oak, n=120)
    lathe("Top", [(r, 2 * C - z) for r, z in disc], oak, n=120)
    post = [(0.10, 0.25), (0.13, 0.32), (0.08, 0.42), (0.075, 0.6), (0.12, 1.15), (0.09, 1.55), (0.14, 1.72), (0.15, C), (0.14, 2.0), (0.09, 2.17), (0.12, 2.57), (0.075, 3.12), (0.08, 3.30), (0.13, 3.40), (0.10, 3.47)]
    for i, a in enumerate((90, 208, 332)):
        g = np.radians(a)
        shaft("Post%d" % i, post, dark, at=(0.96 * np.cos(g), 0.96 * np.sin(g), 0), n=40, smooth=160)
    g = spline([(r, z, 0) for r, z in GLASS], 90)[:, :2]
    # 모래: 윗칸을 거의 채우고, 위는 조금 볼록
    k = g[g[:, 1] < 1.28]
    prof = [(0.001, 0.02)] + [(max(r - 0.05, 0.02), z + 0.02) for r, z in k] + [(0.60, 1.36), (0.30, 1.43), (0.001, 1.45)]
    lathe("Sand", prof, sand, n=110, at=(0, 0, C))
    # 목을 가로막은 핀과 붉은 띠
    tube("Pin", np.array([(-0.52, -0.05, C), (0, -0.05, C), (0.52, -0.05, C)]), 0.055, pin, n=16)
    for s in (-1, 1):
        lathe("Knob%d" % s, [(0.001, -0.10), (0.10, -0.06), (0.12, 0), (0.10, 0.06), (0.001, 0.10)], pin, n=24, at=(s * 0.56, -0.05, C))
    strip("Tag", [(0.50, -0.10, C - 0.06), (0.60, -0.22, C - 0.30), (0.50, -0.24, C - 0.60), (0.64, -0.24, C - 0.92)], (1, 0, 0.2), 0.075, red, fork=0.08)
    f = shot()
    B = np.zeros((RH, RW))
    for up in (1, -1):
        for s in (1, -1):
            stroke(B, px(np.stack([s * g[:, 0], 0 * g[:, 0], C + up * g[:, 1]], -1)), [7, 9, 10 if s > 0 else 7, 8, 6])
    # 유리의 번들거림: 빈 아랫칸 왼쪽 두 획, 오른쪽 한 획
    q = g[(g[:, 1] > 0.45) & (g[:, 1] < 1.25)]
    for m, w, cut in ((-0.80, 7, 1.0), (-0.62, 5, 0.6), (0.82, 5, 0.7)):
        n = max(4, int(len(q) * cut))
        stroke(B, px(np.stack([m * q[:n, 0], 0 * q[:n, 0], C - q[:n, 1]], -1)), [1, w, w, 1])
    ob = f["ob"]
    posts = np.isin(f["ma"], (2,)) & (ob > 0)
    f["black"] = B * ~posts
    return f
