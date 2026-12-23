# -*- coding: utf-8 -*-
"""빗겨내기 — 화살 하나가 비스듬히 튕겨 나가는 둥근 손방패"""
from workshop import *


def build():
    look(el=6, side=0.68, fill=0.95, ground=False)
    wd, ir = mat("Wd", 0.82, 0.6, hd=True, sep=1.0, crease=False), iron("Ir", 0.28, axis=(1, 0, 0))
    br, sh, rd = brass("Br", 0.85, axis=(1, 0, 0)), wood("Sf", 0.72, hd=True), red()
    n = unit(A(0.55, -0.80, 0.16))
    R = toward(n, A(0, 0, 1))
    c = A(-0.45, 0, 0)
    lathe("Fc", [(1.32, 0.0), (1.10, 0.13), (0.80, 0.23), (0.42, 0.30), (0.001, 0.32)], wd, n=170, at=c, R=R, smooth_prof=60)
    lathe("Rm", [(1.24, -0.06), (1.40, -0.06), (1.45, 0.0), (1.42, 0.09), (1.28, 0.12), (1.22, 0.10)], ir, n=170, at=c, R=R)
    lathe("Bn", [(0.80, 0.21), (0.82, 0.27), (0.92, 0.24), (0.94, 0.17)], ir, n=150, at=c, R=R)
    lathe("Bs", [(0.50, 0.26), (0.52, 0.33), (0.42, 0.36), (0.38, 0.48), (0.24, 0.62), (0.001, 0.68)], ir, n=100, at=c, R=R, smooth_prof=0)
    for i in range(12):
        g = 2 * np.pi * i / 12
        ball("Rv%d" % i, c + R @ A(1.34 * np.cos(g), 1.34 * np.sin(g), 0.10), 0.062, br, 10)
    for i in range(6):
        g = 2 * np.pi * i / 6 + 0.4
        ball("Rw%d" % i, c + R @ A(0.87 * np.cos(g), 0.87 * np.sin(g), 0.25), 0.055, br, 10)
    # 튕겨 나가는 화살: 방패에 스치고 오른쪽 위로 빙글
    hit = c + R @ A(0.35, -0.98, 0.18)
    hit = c + A(0.95, -0.55, 0.55)
    d = unit(A(0.62, -0.18, 0.78))                 # 촉이 가는 쪽
    p0 = hit + A(0.42, -0.1, -0.52)
    tube("Sf", np.linspace(p0, p0 + d * 1.75, 10), 0.040, sh, n=10)
    e = p0 + d * 1.72
    Q = np.stack([unit(np.cross(d, n)), d, np.cross(unit(np.cross(d, n)), d)], 1)
    cutout("Hd", [(0, 0.44), (0.15, 0.02), (0.04, 0.07), (-0.04, 0.07), (-0.15, 0.02)], 0.030, ir, Q, e, r=0.008, vox=0.008)
    for k in range(3):
        g = 2 * np.pi * k / 3 + 0.5
        u = Q[:, 0] * np.cos(g) + Q[:, 2] * np.sin(g)
        X = np.stack([u, d, np.cross(u, d)], 1)
        cutout("Ft%d" % k, [(0.03, 0.04), (0.17, -0.06), (0.17, 0.32), (0.03, 0.50)], 0.012, rd if k else red("F%d" % k), X, p0, r=0.004, vox=0.009)

    def draw(B):
        o = A(hit[0] - 0.02, -1.2, hit[2] - 0.55)
        for a in (150, 178, -70, -40, 120):
            u = A(np.cos(np.radians(a)), 0, np.sin(np.radians(a)))
            pen(B, [o + u * 0.10, o + u * 0.40], (9, 1), 8)
        s = unit(np.cross(d, A(0, 1, 0)))
        for k, L in ((-0.26, 0.7), (0.26, 0.55)):
            pen(B, [p0 + s * k - d * (L + 0.05), p0 + s * k - d * 0.05], (1, 8), 8)

    def over(O):
        o = c + R @ A(0.05, -1.02, 0.17)
        o = A(hit[0] - 0.10, -1.2, hit[2] - 0.62)
        for a in (100, 135, 170, 205, 240):
            u = A(np.cos(np.radians(a)), 0, np.sin(np.radians(a)))
            pen(O, [o + u * 0.10, o + u * (0.34 if a % 2 else 0.42)], (10, 2), 8)
    def hop(B):                                    # 스친 자리의 불똥과 튀어 오른 길
        o = p0 - d * 0.10
        for a in (-75, -45, -15, 15):
            u = A(np.cos(np.radians(a)), 0, np.sin(np.radians(a)))
            pen(B, [o + u * 0.20, o + u * (0.62 if a in (-45, 15) else 0.46)], (11, 1), 8)
        s = unit(np.cross(d, A(0, 1, 0)))
        for k, a, b in ((-0.30, 0.55, 1.25), (0.30, 0.30, 0.95)):
            pen(B, [p0 + s * k + d * a, p0 + s * k + d * b], (1, 8), 8)
        arcs(B, p0 + d * 0.9, unit(A(d[0], 0, d[2])), A(-d[2], 0, d[0]), [(1.05, 22, 48, 9), (1.05, -48, -22, 9)])
    return marks(hop)
