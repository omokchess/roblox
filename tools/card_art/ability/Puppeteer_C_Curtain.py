# -*- coding: utf-8 -*-
"""커튼콜 — 가운데를 갈라 붉은 끈으로 묶어 걷은 무대 막"""
from workshop import *


def build():
    look(el=5, side=0.70, fill=0.94)
    cl = mat("Cl", 0.66, 0.8, hd=True, sep=0.9, crease=False)
    vl = mat("Vl", 0.30, 0.8, hd=True, sep=0.85, crease=False)
    br, oak = brass("Br", 0.8), wood("Oak", 0.42, axis=(0, 0, 1))
    X = toward(A(1, 0, 0), A(0, 0, 1))
    zt, W = 3.05, 1.75
    lathe("Rod", [(0.001, -W - 0.22), (0.075, -W - 0.2), (0.075, W + 0.2), (0.001, W + 0.22)], br, n=30, at=(0, 0, zt), R=X)
    for s in (-1, 1):
        ball("Fn%d" % s, (s * (W + 0.32), 0, zt), 0.17, br, 20)
        q = np.linspace(0, 1, 90)[:, None]
        k = np.linspace(0, 1, 130)[None]
        wd = np.interp(q, [0, 0.2, 0.45, 0.60, 0.66, 0.74, 1.0], [1.72, 1.62, 1.12, 0.52, 0.42, 0.56, 0.92])
        ease = np.interp(q, [0, 0.62, 1], [1.0, 1.0, 1.0])
        x = s * (W - 0.02 - wd * k)
        am = np.interp(q, [0, 0.62, 0.66, 1], [0.10, 0.05, 0.045, 0.11])
        y = am * np.sin(k * np.pi * 15 + 0.8 * np.sin(q * 3)) - 0.10 * np.sin(np.pi * np.clip(q, 0, 1))
        z = zt - 0.06 - 2.92 * q - 0.42 * k * np.sin(np.pi * np.clip(q / 0.66, 0, 1)) * (q < 0.66)
        grid("Dp%d" % s, np.stack([x + 0 * y, y, z + 0 * x], -1), cl, hd="v", solid=0.02)
        # 묶은 끈과 술
        zc = zt - 0.06 - 2.92 * 0.655
        tube("Ti%d" % s, spline([(s * (W + 0.08), 0.02, zc + 0.12), (s * (W - 0.02), -0.20, zc + 0.03), (s * (W - 0.24), -0.26, zc - 0.03), (s * (W - 0.46), -0.12, zc + 0.05), (s * (W - 0.44), 0.10, zc + 0.10)], 40), 0.075, red("Ti%d" % s), n=12)
        tassel("Ts%d" % s, (s * (W - 0.20), -0.32, zc - 0.05), 0.62, red("Tz%d" % s))
        ball("Hk%d" % s, (s * (W + 0.12), 0, zc + 0.13), 0.085, br, 14)
    # 위의 물결 처마
    n = 5
    u = np.linspace(0, 1, 260)[None]
    v = np.linspace(0, 1, 30)[:, None]
    x = -W + 2 * W * u
    drop = 0.34 + 0.24 * np.abs(np.sin(np.pi * n * u))
    y = -0.20 - 0.035 * np.sin(2 * np.pi * n * 4 * u) * v
    grid("Vl", np.stack([x + 0 * v, y + 0 * u, zt + 0.10 - drop * v], -1), vl, hd="v", solid=0.02)
    e = np.stack([x[0], 0 * x[0] - 0.22, zt + 0.10 - drop[0]], -1)
    tube("Fr", e, 0.035, br, n=8)
