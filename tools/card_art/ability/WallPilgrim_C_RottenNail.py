# -*- coding: utf-8 -*-
"""부패한 못 — 못이 박힌 채 썩어 들어간 말뚝. 옆구리마다 선반 버섯이 돋았다"""
from workshop import *


def build():
    look(el=12, az=-8, side=0.60, fill=0.96)
    oak, end, ink = wood("Oak", 0.58, hd=True), wood("En", 0.86, axis=(1, 0.3, 0.3)), black("In")
    fg, fu = mat("Fg", 0.95, 0.85, hd=True, sep=1.05, crease=False), mat("Fu", 0.36, 0.9, axis=(0, 0, 1), sep=0.8)
    a = np.linspace(0, 2 * np.pi, 420, endpoint=False)[None]
    t = np.linspace(0, 1, 200)[:, None]
    C = np.stack([np.cos(a), np.sin(a), 0 * a], -1)
    top = 2.75 + 0.42 * noise3(C * 1.6, 1, 3) + 0.24 * noise3(C * 6, 1, 5) + 0.30 * np.cos(a - np.radians(130))
    z = t * top
    g = np.stack([np.cos(a) * 5 + 0 * t, np.sin(a) * 5 + 0 * t, 0.35 * z], -1)
    r = 0.72 + 0.10 * np.exp(-z / 0.18) - 0.06 * np.abs(noise3(g, 1.2, 4)) - 0.03 * np.abs(noise3(g, 3, 6)) + 0.03 * np.sin(a * 2 + 1)
    P = np.stack([r * np.cos(a), r * np.sin(a), z], -1)
    A0 = (np.degrees(a) + 360) % 360
    hole = (np.hypot((A0 - 268) / 17, (z - 1.62) / 0.40) + 0.16 * noise3(g, 2.0, 9)) < 1          # 썩어 뚫린 구멍
    grid("Ps", P, oak, cu=True, hd="v", keep=~np.broadcast_to(hole, P.shape[:2]))
    grid("Ik", P[::6, ::6] * A(0.86, 0.86, 0.99), ink, cu=True)
    q = np.linspace(0.001, 1, 50)[:, None]
    zt = P[-1:, :, 2]
    m = zt.mean() - 0.18
    grid("Tp", np.stack([P[-1:, :, 0] * q, P[-1:, :, 1] * q, zt * q ** 1.4 + m * (1 - q ** 1.4) + 0.02 * np.sin(q * 34)], -1), end, cu=True, hd="u")
    # 선반 버섯: 반원 갓이 층층이
    for i, (ang, zz, w) in enumerate(((325, 0.80, 0.46), (338, 1.18, 0.36), (318, 1.50, 0.26), (222, 1.12, 0.40), (208, 0.74, 0.30), (232, 2.10, 0.30), (330, 2.15, 0.22))):
        e = A(np.cos(np.radians(ang)), np.sin(np.radians(ang)), 0)
        s = A(-e[1], e[0], 0)
        u = np.linspace(-np.pi / 2 - 0.25, np.pi / 2 + 0.25, 70)[None]
        v = np.linspace(0, 1, 26)[:, None]
        R_ = w * v * (1 + 0.05 * np.sin(u * 7))
        hgt = 0.13 * w / 0.4 * (1 - v ** 2) + 0.018 * np.cos(v * 20)
        T = A(0, 0, zz) + e * 0.60 + (R_ * np.cos(u) * 1.15)[..., None] * e + (R_ * np.sin(u) * 1.2)[..., None] * s + hgt[..., None] * np.ones(1) * A(0, 0, 1)
        grid("Fg%d" % i, T, fg, hd="u")
        grid("Fu%d" % i, T * A(1, 1, 0) + A(0, 0, zz) - (0.10 * (1 - v ** 3) * w / 0.4 + 0.012)[..., None] * A(0, 0, 1), fu, hd=None)
    # 비스듬히 박힌 굽은 살림 못 둘, 밑동의 붉은 끈
    ir = iron("Ir", 0.18)
    small_nail("N0", (-0.48, -0.42, 2.42), (-0.93, -0.20, 0.36), 0.80, ir, r=0.060, crook=0.10, side=(0, 0, 1))
    small_nail("N1", (0.50, -0.40, 1.78), (0.94, -0.18, 0.28), 0.72, ir, r=0.060, crook=-0.12, side=(0, 0, 1))
    b = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    for zz in (0.24, 0.32):
        tube("Rd%g" % zz, np.stack([(0.80 + 0.02 * np.sin(b * 3)) * np.cos(b), (0.80 + 0.02 * np.sin(b * 3)) * np.sin(b), 0 * b + zz], -1), 0.045, red("Rd%g" % zz), closed=True, n=8)
    for i, (x, y) in enumerate(((-1.05, -0.45), (1.10, -0.52), (0.55, -0.98))):
        for s in (-1, 0, 1):
            tube("Gs%d%d" % (i, s), spline([(x + 0.03 * s, y, 0), (x + 0.07 * s, y, 0.18), (x + 0.18 * s, y, 0.34)], 14), np.linspace(0.028, 0.004, 14), ink, n=5)
