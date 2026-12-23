# -*- coding: utf-8 -*-
"""무방비 — 벗어서 나무 걸이에 걸어 둔 흉갑. 막을 것을 내려놓은 자리"""
from workshop import *


def build():
    look(el=8, az=-20, side=0.60, fill=0.95)
    st = mat("Plate", 0.62, 0.25, 0.7, axis=(0.1, 0.2, 1), sep=0.9, crease=False)
    dk, oak, br = mat("Dk", 0.24, 0.3, 0.7, hd=True, sep=0.8), wood("Oak", 0.52, hd=True), brass("Br", 0.85)
    ink = black("In")
    Z = lambda *p: np.array(p, float)
    # 흉갑: 가운데 능선이 선 통. 목·팔 구멍은 윗선을 파서 만든다
    a = np.linspace(-np.pi, np.pi, 220, endpoint=False)
    v = np.linspace(0, 1, 110)[:, None]
    zb = 1.02
    f_ = np.abs((a + np.pi / 2 + np.pi) % (2 * np.pi) - np.pi)                                 # 앞 한가운데에서 잰 각
    zt = np.interp(f_, np.radians([0, 26, 40, 48, 60, 68, 90, 118, 128, 140, 180]), [2.26, 2.36, 2.62, 2.72, 2.72, 2.52, 2.02, 2.52, 2.72, 2.72, 2.45])
    z = zb + (zt[None] - zb) * v
    wx = np.interp(z, [1.0, 1.25, 1.7, 2.15, 2.8], [0.70, 0.66, 0.88, 0.98, 0.72])
    wy = np.interp(z, [1.0, 1.25, 1.7, 2.15, 2.8], [0.48, 0.46, 0.66, 0.64, 0.34])
    ridge = 0.10 * np.exp(-((a + np.pi / 2) / 0.16) ** 2)[None] * np.interp(z, [1.0, 1.5, 2.5], [1.2, 1, 0.3])
    P = np.stack([wx * np.cos(a), (wy + ridge) * np.sin(a), z], -1)
    grid("Pl", P, st, cu=True, hd="u")
    grid("In", P * A(0.95, 0.94, 1), ink, cu=True, hd="u")
    tube("Ed", P[-1], 0.045, br, closed=True, n=10)
    tube("Wb", P[0], 0.055, dk, closed=True, n=10)
    # 허리 아래 치마판 셋
    for j in range(3):
        t = np.linspace(0, 1, 10)[:, None]
        k = 1.02 + 0.10 * j
        w = np.stack([(0.70 * k + 0.10 * t) * np.cos(a), (0.50 * k + 0.08 * t) * np.sin(a), 1.02 - 0.19 * j - 0.22 * t + 0 * a], -1)
        grid("Fl%d" % j, w, st, cu=True, hd="u", solid=0.02)
    lathe("Bt", [(1.0, 0.98), (1.05, 1.0), (1.05, 1.12), (1.0, 1.14)] * A(1, 1), red("Bt"), n=140, R=np.diag([0.70, 0.50, 1.0]))
    board("Bk", (0.24, 0.06, 0.20), br, at=(0, -0.575, 1.06), grain=0, r=0.02)
    for s in (-1, 1):                              # 어깨끈(풀려 늘어짐)
        for i in range(4):
            g = -np.pi / 2 + s * (0.55 + 0.0 * i)
            y = 1.35 + 0.24 * i
            q = A(np.interp(y, [1.0, 1.25, 1.7, 2.15, 2.8], [0.70, 0.66, 0.88, 0.98, 0.72]) * np.cos(g), np.interp(y, [1.0, 1.25, 1.7, 2.15, 2.8], [0.48, 0.46, 0.66, 0.64, 0.34]) * np.sin(g), y)
            ball("Rv%d%d" % (s, i), q, 0.045, br, 12)
    # 어깨받이: 겹친 쇠판 셋이 팔 구멍 위로 늘어진다
    for s in (-1, 1):
        for j in (2, 1, 0):
            u, v_ = np.meshgrid(np.linspace(-1, 1, 40), np.linspace(0, 1, 16))
            g = np.radians(78 - 34 * j - 40 * v_)
            r = 0.44 + 0.03 * (3 - j)
            q = np.stack([s * (0.74 + r * np.cos(g) * np.cos(u * 1.05)), 0.02 - (r + 0.02) * np.sin(u * 1.35), 2.30 + r * np.sin(g) * (0.75 + 0.25 * np.cos(u * 1.3))], -1)
            grid("Pd%d%d" % (s, j), q, dk if j == 1 else st, hd="u", solid=0.03)
        ball("Pr%d" % s, (s * 0.80, -0.40, 2.62), 0.06, br, 12)
    # 나무 걸이: 기둥, 어깨 가로대, 십자 발
    shaft("Po", [(0.001, -0.62), (0.085, -0.62), (0.085, 0.0), (0.085, 2.75), (0.13, 2.80), (0.16, 2.95), (0.11, 3.08), (0.001, 3.11)], oak, n=30, smooth=0)
    beam("Sh", A(-0.80, 0, 2.46), A(0.80, 0, 2.46), (0.13, 0.14), wood("O2", 0.5), face=(0, -1, 0))
    for g in (25, 115):
        e = A(np.cos(np.radians(g)), np.sin(np.radians(g)), 0) * 0.85
        beam("Ft%d" % g, -e + A(0, 0, -0.55), e + A(0, 0, -0.55), (0.17, 0.16), wood("O3%d" % g, 0.45), face=(0, 0, 1))
    import bpy
    from mathutils import Matrix
    for me in bpy.data.meshes:                     # 걸이 발이 땅에 닿게 통째로 올린다
        me.transform(Matrix.Translation((0, 0, 0.64)))
