# -*- coding: utf-8 -*-
"""쉬지 않는 축조 — 비계를 두른 채 한 단씩 올라가는 둥근 탑"""
from workshop import *


def build():
    look(el=11, az=-14, side=0.64, fill=0.96)
    m, oak, pl = stone(tone=0.90), wood("Oak", 0.34, hd=True), wood("Pl", 0.62, axis=(0.1, 0.3, 1))
    ink, rd = black("In"), red()

    def top(a):                                    # 뒤로 갈수록 높이 쌓인 윗단(돌 한 켜씩 계단)
        return 2.30 + 0.21 * np.round((0.5 + 0.5 * np.sin(a * 1.0 - 0.4)) * 5)

    def f(P):
        x, y, z = P.T
        q = np.hypot(x, y)
        r = 0.86 - 0.035 * z + 0.10 * np.clip(0.3 - z, 0, 0.3)
        d = np.maximum(np.maximum(np.abs(q - r + 0.13) - 0.13, z - top(np.arctan2(y, x))), -z)
        w = np.maximum(np.hypot(x, np.maximum(z - 0.52, 0)) - 0.23, y + 0.2)                      # 문
        d = np.maximum(d, -w)
        for a0, z0 in ((-62, 1.45), (-128, 1.95)):                                               # 살창
            u = A(np.cos(np.radians(a0)), np.sin(np.radians(a0)), 0)
            t = np.abs(x * u[1] - y * u[0]) - 0.065
            d = np.maximum(d, -np.maximum(np.maximum(t, np.abs(z - z0) - 0.20), 0.2 - (x * u[0] + y * u[1])))
        return d

    def disp(V):
        x, y, z = V.T
        h = 0.21
        row = np.floor(z / h)
        a = np.arctan2(y, x) * 0.82
        w = 0.368
        d = np.minimum(h / 2 - np.abs((z / h) % 1 - 0.5) * h, w / 2 - np.abs((a / w + 0.5 * (row % 2)) % 1 - 0.5) * w)
        return 0.024 * (1 - sstep(0.008, 0.022, d)) + 0.012 * noise3(V, 4, 3)
    sdf("Tw", f, A(-1.1, -1.1, 0), A(1.1, 1.1, 3.6), 0.0155, m, disp=disp)
    lathe("Dk", [(0.001, 0.02), (0.56, 0.02), (0.56, 1.9), (0.001, 1.9)], ink, n=40)
    # 비계: 앞 넷·뒤 둘 기둥, 가로대, 발판 셋
    X, Y = 1.42, 1.18
    for x in (-X, X):
        for y in (-Y, 0.9):
            tube("Po%g%g" % (x, y), np.array([(x, y, 0), (x, y, 3.25)]), 0.050, oak, n=8)
    for j, z in enumerate((1.05, 2.15, 3.05)):
        tube("Hf%d" % j, np.array([(-X - 0.16, -Y, z), (X + 0.16, -Y, z)]), 0.042, oak, n=8)
        for s in (-1, 1):
            tube("Hs%d%d" % (j, s), np.array([(s * X, -Y - 0.14, z), (s * X, 1.0, z)]), 0.042, oak, n=8)
            tube("Ti%d%d" % (j, s), coil(np.eye(3), A(s * X, -Y, 0), 0.075, z - 0.07, z + 0.07, 3), 0.026, rd, n=6)
        if j < 2:
            for s in (-1, 1):
                board("Pl%d%d" % (j, s), (2.0, 0.34, 0.06), pl, rot((0, 0, 1), 90), at=(s * 1.20, -0.12, z + 0.07), seed=j * 3 + s)
    tube("Br0", np.array([(-X, -Y - 0.05, 1.05), (-0.45, -Y - 0.05, 2.15)]), 0.034, oak, n=8)
    tube("Br1", np.array([(X, -Y - 0.05, 1.05), (0.45, -Y - 0.05, 2.15)]), 0.034, oak, n=8)
    # 사다리와 올려 둔 돌
    a, b = A(1.05, -1.75, 0), A(1.05, -1.22, 2.45)
    for s in (-1, 1):
        tube("Ld%d" % s, np.array([a + A(s * 0.16, 0, 0), b + A(s * 0.14, 0, 0)]), 0.034, oak, n=8)
    for i in range(8):
        q = a + (b - a) * (0.08 + 0.12 * i)
        tube("Lr%d" % i, np.array([q - A(0.17, 0, 0), q + A(0.17, 0, 0)]), 0.024, oak, n=6)
    for i, (x, y, z, g) in enumerate(((-1.20, -0.45, 2.36, 12), (-1.22, -0.05, 2.36, -8), (-1.20, -0.25, 2.60, 20), (1.22, 0.1, 2.36, 5))):
        brick("Bk%d" % i, (x, y, z), (0.36, 0.28, 0.23), m, 80 + i, R=rot((0, 0, 1), g), chip=0.03, r=0.015)
    for i, (x, y, z, g) in enumerate(((-1.55, -1.6, 0.11, 15), (-1.18, -1.72, 0.11, -12), (-1.38, -1.64, 0.33, 4))):
        brick("Bg%d" % i, (x, y, z), (0.36, 0.28, 0.22), m, 90 + i, R=rot((0, 0, 1), g), chip=0.03, r=0.015)
