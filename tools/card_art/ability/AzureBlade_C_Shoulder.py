# -*- coding: utf-8 -*-
"""막아 낸 여유 — 한판을 막아 내고 벗어 둔 검도 호면. 쇠살 얼굴창, 누빈 어깨자락, 뒤로 풀린 붉은 끈"""
import numpy as np
from lib import grid, lathe, mat, spline, tube, unit
from props import A, brass, look, red


def build():
    look(el=9, az=-24, side=0.68, fill=0.92)
    pad = mat("Pad", 0.34, 0.9, axis=(0, 0, 1), sep=0.9)
    lea = mat("Leather", 0.66, 0.6, hd=True, sep=0.9)
    st = mat("Steel", 0.92, 0.3, 0.6, hd=True, sep=0.75, line=0.8)
    ink = mat("In", 0.02, 1.0, axis=(0, 0, 1), crease=False, sep=0.8)
    Z = 2.05
    # 머리덮개: 뒤로 둥근 달걀꼴, 앞은 얼굴창 자리로 트였다
    v = np.linspace(0, np.pi, 90)[:, None]
    u = np.linspace(-np.pi, np.pi, 180, endpoint=False)[None]
    X = 0.98 * np.sin(v) * np.sin(u)
    Y = -1.12 * np.sin(v) * np.cos(u)
    zz = Z + 1.28 * np.cos(v) + 0 * u
    q = 0.016 * np.abs(np.sin(X * 17)) ** 6 + 0.016 * np.abs(np.sin(zz * 15)) ** 6
    k = 1 - q
    grid("Hood", np.stack([X * k, Y * k + 0.12, zz], -1), pad, cu=True, keep=~((np.abs(np.repeat(u, 90, 0)) < 0.98) & (zz < Z + 1.02) & (zz > Z - 1.1)))
    grid("In", np.stack([X * 0.9, Y * 0.9 + 0.16, zz], -1)[::3, ::3], ink, cu=True)
    # 얼굴창 테와 쇠살(가로 열하나, 세로 하나)
    f = lambda x, z: A(x, -1.02 - 0.24 * np.cos(np.clip(x / 0.86, -1, 1) * np.pi / 2) + 0.10 * ((z - Z) / 1.1) ** 2, z)
    a = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    ring = np.array([f(0.84 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 0.75, Z - 0.06 + 1.10 * np.sin(t)) for t in a])
    tube("Rim", ring, 0.105, lea, closed=True, n=14)
    for i in range(11):
        z = Z - 0.96 + i * 0.178
        w = 0.80 * np.sqrt(max(0.05, 1 - ((z - Z + 0.06) / 1.08) ** 2)) ** 0.75
        tube("Bar%d" % i, np.array([f(x, z) + A(0, -0.02, 0) for x in np.linspace(-w, w, 24)]), 0.040, st, n=8)
    tube("Mid", np.array([f(0, z) + A(0, -0.06, 0) for z in np.linspace(Z - 1.1, Z + 0.98, 30)]), 0.055, st, n=10)
    # 어깨자락: 양옆으로 펼친 누빔 천
    s, t = np.meshgrid(np.linspace(-1, 1, 200), np.linspace(0, 1, 90))
    g = s * np.radians(112)
    R = 0.98 + 0.98 * t
    qu = 0.018 * np.abs(np.sin(s * 30)) ** 6 + 0.018 * np.abs(np.sin(t * 16)) ** 6
    fx = R * np.sin(g) * 1.02
    fy = R * np.cos(g) * 0.72 * 1.0 + 0.10
    fz = Z - 0.55 - 1.38 * t ** 1.15 + 0.10 * np.cos(g * 2) * t - qu
    grid("Skirt", np.stack([fx, fy, fz], -1), pad, solid=0.07)
    lathe("Throat", [(0.001, 0.0), (0.30, 0.0), (0.42, 0.42), (0.44, 0.72), (0.40, 0.76)], lea, n=60, at=(0, -0.72, 0.28))
    rd = red()
    for sg in (-1, 1):                             # 붉은 끈: 이마 옆에서 뒤로 묶여 풀려 내린다
        e = f(sg * 0.66, Z + 0.42)
        tube("St%d" % sg, spline([e, A(sg * 1.05, -0.55, Z + 0.55), A(sg * 1.10, 0.2, Z + 0.62), A(sg * 0.6, 1.02, Z + 0.62)], 50), 0.060, rd, n=10)
        tube("Dn%d" % sg, spline([f(sg * 0.66, Z - 0.42), A(sg * 1.08, -0.75, Z - 0.75), A(sg * 1.35, -0.85, Z - 1.30), A(sg * 1.22, -0.95, Z - 1.85)], 50), 0.060, rd, n=10)
