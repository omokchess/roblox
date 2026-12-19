# -*- coding: utf-8 -*-
"""Lythrum — 길게 선 부처꽃 이삭(마디마다 둘러 핀 여섯 잎 꽃), 줄기를 감아 오른 붉은 덩굴"""
import numpy as np
from bloom import A, flower, sheet
from lib import OPT, ball, mat, spline, tube, unit


def build():
    OPT.update(el=8, az=0, lens=90, sep=11, ground=False, fill=0.96, sun=2.4, amb=0.68, sky=0.55, gamma=1.1, zj=0.02)
    pet = mat("Petal", 0.95, 0.8, hd=True, sep=0.9, crease=False)
    cal = mat("Calyx", 0.62, 0.8, hd=True, sep=0.8, crease=False)
    eye = mat("Eye", 0.05, 1.0, hatch=False, line=0.5)
    stem = mat("Stem", 0.50, 0.7, hd=True, sep=0.8)
    leaf = mat("Leaf", 0.36, 0.6, hd=True, sep=0.9, crease=False)
    mid = mat("Mid", 0.95, 0.8, hatch=False, line=0.5)
    vine = mat("Vine", 0.34, 0.6, hd=True, red=True, sep=0.75, crease=False)
    ax = spline([(0.0, 0, -0.35), (-0.05, 0, 1.2), (0.02, 0, 2.6), (0.10, 0, 4.0), (0.04, 0, 5.55)], 300)
    zof = lambda z: A(np.interp(z, ax[:, 2], ax[:, 0]), 0, z)
    tube("Stem", ax, np.interp(np.linspace(0, 1, 300), [0, 0.5, 1], [0.12, 0.085, 0.03]), stem, n=24, hd="v")
    line = [(0.04, 0.0), (0.17, 0.07), (0.36, 0.07), (0.50, 0.0)]
    wd = [0.03, 0.065, 0.10, 0.125, 0.10, 0.035]
    # 꽃마디(손 배치): 앞 꽃은 앞을 보고 셋·둘 엇갈려 놓이고, 양옆 꽃은 옆을 본다. 위로 갈수록 작다
    for k, (z, s, xs) in enumerate(((1.50, 1.16, (-0.30, 0.34)), (2.04, 1.16, (-0.52, 0.02, 0.54)), (2.62, 1.12, (-0.28, 0.32)), (3.14, 1.04, (-0.46, 0.0, 0.46)), (3.64, 0.95, (-0.24, 0.28)), (4.08, 0.82, (-0.30, 0.02, 0.32)))):
        b = zof(z)
        for i, x in enumerate(xs):
            p = b + A(x, -0.62 * s + 0.35 * abs(x), 0.06 * np.sin(i * 2 + k))
            d = unit(A(x * 0.75, -1.0, 0.10 + 0.10 * np.sin(k + i * 1.7)))
            flower("Fl%d_%d_" % (k, i), p, d, 6, line, wd, pet, phase=13 + i * 23 + k * 17, jit=0.6, seed=k * 10 + i, k=s * 0.86, cup=-0.2, wave=0.09, ridge=0.014, ns=34, nt=17)
            ball("Ey%d_%d" % (k, i), p + d * 0.05 * s, 0.075 * s, eye, 12)
        w = 0.52 * s if len(xs) == 2 else 0.56 * s
        for sg in (-1, 1):
            d = unit(A(sg, -0.25, 0.25))
            p = b + A(sg * w, 0.10, 0.10)
            tube("Ca%d_%d" % (k, sg), np.array([b, b + d * 0.25 * s, p]), [0.05 * s, 0.08 * s, 0.09 * s], cal, n=12, hd="v")
            flower("Fs%d_%d_" % (k, sg), p, d, 6, line, wd, cal, phase=k * 17, jit=0.6, seed=k * 10 + 7, k=s * 0.80, cup=-0.2, wave=0.09, ridge=0.014, ns=34, nt=17)
    # 끝의 봉오리
    rng = np.random.default_rng(3)
    for j in range(26):
        q = j / 25
        zz = 4.30 + 1.20 * q
        a = j * 2.39996
        d = unit([np.cos(a), np.sin(a), 0.55 + 0.9 * q])
        b = zof(zz)
        r = 0.145 * (1 - 0.50 * q)
        L = 0.50 * (1 - 0.50 * q)
        tube("Bd%d" % j, b + np.outer(np.linspace(0.03, L, 12), d), np.interp(np.linspace(0, 1, 12), [0, 0.4, 0.75, 1], [0.35, 0.8, 1.0, 0.15]) * r, pet, n=12, hd="v")
    # 마주난 잎(갸름하고 줄기를 안는다)
    LW = [0.16, 0.22, 0.24, 0.20, 0.13, 0.06, 0.004]
    for k, (zz, sg, L, dr) in enumerate(((0.98, 1, 1.75, 0.20), (0.98, -1, 1.80, 0.30), (0.20, 1, 2.1, 0.05), (0.20, -1, 2.05, 0.15))):
        b = zof(zz)
        pts = [b + A(0.04 * sg, -0.05, 0), b + A(0.34 * L * sg, -0.20, 0.36 * L), b + A(0.70 * L * sg, -0.28, 0.50 * L - 0.1 * dr), b + A(L * sg, -0.25, 0.42 * L - dr)]
        n = unit(A(-0.30 * sg, -0.85, 0.65))
        sheet("Lf%d" % k, pts, n, LW, leaf, cup=0.35, vein=30, ridge=0.012, seed=k, ns=100, nt=41, solid=0.02)
        c = spline(pts, 50)
        T = unit(np.gradient(c, axis=0))
        N = np.cross(unit(np.cross(T, np.broadcast_to(n, T.shape))), T)
        tube("Md%d" % k, c + N * 0.025, np.linspace(0.026, 0.006, 50), mid, n=8)
    # 덩굴: 맨줄기에 바짝 감기다 꽃이삭 바깥을 크게 돌아 오른다
    zz = np.linspace(-0.30, 4.30, 520)
    turn = np.cumsum(np.interp(zz, [-0.3, 1.1, 1.7, 4.3], [8.0, 7.0, 3.6, 3.4])) * (zz[1] - zz[0])
    rr = np.interp(zz, [-0.3, 1.1, 1.75, 3.0, 4.3], [0.17, 0.155, 1.10, 1.02, 0.60])
    V = np.stack([np.interp(zz, ax[:, 2], ax[:, 0]) + rr * np.cos(turn), rr * np.sin(turn), zz], -1)
    tube("Vine", V, np.interp(zz, [-0.3, 3.0, 4.1, 4.3], [0.062, 0.052, 0.038, 0.012]), vine, n=12)
    H = [0.02, 0.26, 0.30, 0.22, 0.10, 0.005]
    for k, i in enumerate((60, 150, 345)):                            # 덩굴의 심장꼴 잎
        o = unit(V[i] - zof(V[i, 2]))
        if o[1] > 0.3:
            i += 22
            o = unit(V[i] - zof(V[i, 2]))
        e = unit(o + A(0.35 * np.sign(o[0] + 1e-3), -0.35, -0.15))
        sheet("Vl%d" % k, [V[i], V[i] + e * 0.18 + A(0, 0, 0.05), V[i] + e * 0.36, V[i] + e * 0.56 - A(0, 0, 0.12)], unit(A(0.1, -1, 0.4)), np.array(H) * 1.0, leaf, cup=0.2, vein=45, ridge=0.01, ns=50, nt=25)
