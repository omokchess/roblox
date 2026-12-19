# -*- coding: utf-8 -*-
"""중독 — 넘쳐 흐르는 잔 옆에서 시들어 고개 꺾인 꽃"""
import numpy as np
from carve import A, cap, chain, ell, sdf, smin
from lib import OPT, ball, fbm3, grid, lathe, mat, noise3, spline, sstep, tube, unit


def petal(name, base, d, L, w, m, droop=0.5, curl=0.35, twist=0.0, seed=0):
    """시든 꽃잎: base 에서 d 쪽으로 나가 아래로 처지고 가장자리가 말린다"""
    d = unit(d)
    n = 90
    s = np.linspace(0, 1, n)[:, None]
    side0 = unit(np.cross(d, [0, 0, 1.0]) + A(1e-3, 0, 0))
    c = np.asarray(base) + d * L * s + A(0, 0, -1) * droop * L * s ** 2
    T = unit(np.gradient(c, axis=0))
    S = unit(np.cross(T, np.cross(side0, T)))
    S = np.where((S @ side0)[:, None] < 0, -S, S)
    N = np.cross(S, T)
    a = twist * s
    S, N = S * np.cos(a) + N * np.sin(a), N * np.cos(a) - S * np.sin(a)
    ww = w * np.interp(s, [0, 0.12, 0.45, 0.75, 0.92, 1], [0.22, 0.40, 0.90, 1.0, 0.62, 0.05])
    t = np.linspace(-1, 1, 51)[None]
    ww = ww * (1 + 0.16 * noise3(np.stack([s * 6 + 0 * t, np.sign(t) * 2 + 0 * s, 0 * s * t + seed], -1), 1, 4))
    h = curl * ww * np.abs(t) ** 2 + 0.035 * noise3(np.stack([s * 3 + 0 * t, t * 3 + 0 * s, 0 * s * t + seed], -1), 1, 8) + 0.016 * np.sin(t * 11) * np.sin(np.pi * s)
    P = c[:, None] + (t * ww)[..., None] * S[:, None] + h[..., None] * N[:, None]
    return grid(name, P, m, hd="v", solid=0.014)


def build():
    OPT.update(el=12, az=0, lens=80, sep=11, fill=0.97, gamma=1.0, sky=0.85, amb=0.42, crease=0.14)
    silver = mat("Silver", 0.66, 0.30, 0.7, hd=True, sep=0.9)
    liq = mat("Liquid", 0.14, 0.18, 0.2, axis=unit([0.1, 0.2, 1]), sep=0.9, crease=False)
    stem = mat("Stem", 0.46, 0.7, hd=True, sep=0.8, crease=False)
    leafm = mat("Leaf", 0.40, 0.8, hd=True, sep=0.85, crease=False)
    pet = mat("Petal", 0.78, 0.8, hd=True, sep=0.9, crease=False)
    core = mat("Core", 0.25, 0.9, axis=(0, 0, 1), sep=0.7)
    red = mat("RedPetal", 0.32, 0.7, hd=True, red=True, sep=0.8, crease=False)

    # 잔: 마디 있는 대, 배에 아칸서스 홈
    G = A(-1.30, 0, 0)
    prof = [(0.02, 0.0), (0.82, 0.0), (0.86, 0.05), (0.80, 0.12), (0.48, 0.22), (0.22, 0.38), (0.14, 0.60), (0.13, 0.82), (0.26, 0.92), (0.31, 1.02), (0.26, 1.12), (0.14, 1.20), (0.15, 1.36), (0.26, 1.50),
            (0.62, 1.66), (0.92, 1.96), (1.04, 2.36), (1.05, 2.78), (1.13, 2.98), (1.12, 3.03), (1.04, 3.01), (0.98, 2.80)]
    p = np.asarray(prof)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    q = np.stack([np.interp(np.linspace(0, s[-1], 360), s, p[:, k]) for k in (0, 1)], -1)
    for _ in range(6):
        q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    a = np.linspace(0, 2 * np.pi, 360, endpoint=False)[None]
    flute = 0.055 * np.abs(np.sin(a * 7)) * sstep(1.50, 1.66, q[:, 1:]) * sstep(2.34, 2.16, q[:, 1:]) + 0.05 * np.abs(np.sin(a * 6)) * sstep(0.40, 0.20, q[:, 1:]) * sstep(0.10, 0.16, q[:, 1:])
    r = q[:, :1] + flute
    grid("Cup", np.stack([r * np.cos(a), r * np.sin(a), q[:, 1:] + 0 * a], -1) + G, silver, cu=True, hd="u")
    t = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    tube("Belt", np.stack([1.07 * np.cos(t), 1.07 * np.sin(t), 0 * t + 2.42], -1) + G, 0.04, silver, closed=True, n=12)

    # 넘치는 액: 볼록한 윗면, 테를 넘어 흘러내린 굵은 줄기들과 발치에 고인 웅덩이
    rp, zp = p[:, 0], p[:, 1]

    def skin(deg, z, off):
        w = np.radians(deg)
        rr = np.interp(z, zp[14:20], rp[14:20]) + off
        return G + A(rr * np.sin(w), -rr * np.cos(w), z)

    runs = []
    for deg, zend, w in ((-58, 1.95, 0.13), (-22, 2.30, 0.10), (8, 1.62, 0.16), (40, 2.12, 0.12), (74, 1.80, 0.13)):
        pts = [G + A(0.93 * np.sin(np.radians(deg)), -0.93 * np.cos(np.radians(deg)), 3.06), G + A(1.10 * np.sin(np.radians(deg)), -1.10 * np.cos(np.radians(deg)), 3.08), G + A(1.19 * np.sin(np.radians(deg)), -1.19 * np.cos(np.radians(deg)), 2.95)]
        pts += [skin(deg + 2.5 * np.sin(k * 1.7), z, 0.05) for k, z in enumerate(np.linspace(2.72, zend, 6))]
        rs = [w * 1.2, w * 1.1, w] + list(np.interp(np.linspace(0, 1, 6), [0, 0.55, 0.85, 1], [w * 0.85, w * 0.62, w * 1.05, w * 1.25]))
        runs.append((pts, rs))

    def f(P):
        g = ell(P, G + A(0, 0, 2.98), (1.10, 1.10, 0.17))
        for pts, rs in runs:
            g = smin(g, chain(P, pts, rs), 0.07)
        return g

    sdf("Over", f, (-2.75, -1.5, 1.2), (0.15, 1.3, 3.3), 0.019, liq)

    def pool(P):
        x, y = P[:, 0] + 0.97, P[:, 1] + 0.50
        ang = np.arctan2(y, x)
        edge = 1 + 0.12 * np.sin(ang * 3 + 0.6) + 0.07 * np.sin(ang * 5 + 2)
        return np.maximum((np.hypot(x / 1.75, y / 0.95) - edge) * 0.8, np.abs(P[:, 2] - 0.02) - 0.055)

    sdf("Pool", pool, (-3.35, -1.9, -0.05), (1.45, 0.9, 0.15), 0.024, liq)
    for k, (x, y, z, rr) in enumerate(((-1.15, -1.22, 1.18, 0.10), (-0.41, -0.75, 1.30, 0.085))):
        tube("Dr%d" % k, np.array([(x, y, z + rr * v) for v in np.linspace(-1, 2.3, 18)]), np.interp(np.linspace(0, 1, 18), [0, 0.1, 0.3, 0.6, 1], [0.05, 0.7, 1.0, 0.5, 0.02]) * rr, liq, n=20)

    # 꽃: 오른쪽에서 올라와 목이 꺾여 잔 쪽으로 고개를 떨군다
    st = spline([(1.85, 0.35, 0.0), (1.98, 0.35, 0.9), (2.22, 0.35, 1.9), (2.30, 0.34, 2.9), (2.10, 0.30, 3.65), (1.70, 0.22, 3.98), (1.36, 0.12, 3.72), (1.24, 0.00, 3.22)], 160)
    tube("Stem", st, np.interp(np.linspace(0, 1, 160), [0, 0.5, 0.70, 0.78, 0.9, 1], [0.095, 0.080, 0.070, 0.058, 0.070, 0.085]), stem, n=20)
    H = A(1.18, -0.30, 3.02)
    n = unit([-0.30, -0.88, -0.42])                                                # 고개가 보는 쪽(앞 아래)
    e1 = unit(np.cross(n, [0, 0, 1.0]))
    e2 = np.cross(e1, n)
    e2 = e2 * np.sign(e2[2])
    lathe("Calyx", [(0.07, 0.40), (0.16, 0.30), (0.30, 0.16), (0.36, 0.04), (0.30, -0.04), (0.01, -0.06)], stem, n=48, at=H, R=np.stack([e1, np.cross(-n, e1), -n], 1))
    ball("Disc", H + n * 0.02, 0.36, core, 40, noise=0.10, seed=3)
    for k in range(34):                                                            # 씨방의 알갱이
        w, rr = k * 2.39996, 0.30 * np.sqrt((k + 0.5) / 34)
        ball("Seed%d" % k, H + n * np.sqrt(0.38 ** 2 - rr ** 2) + rr * (np.cos(w) * e1 + np.sin(w) * e2), 0.042, core, 8)
    for k in range(13):
        if k in (3, 9):
            continue                                                               # 떨어져 나간 꽃잎 자리
        w = 2 * np.pi * (k + 0.2) / 13
        d = np.cos(w) * e1 + np.sin(w) * e2
        up = max(0, np.sin(w))
        petal("Pet%d" % k, H + d * 0.28 - n * 0.03, d + n * (0.12 + 0.35 * up), (1.10 - 0.30 * up) * (0.92, 1.05, 1.0)[k % 3], 0.205, pet, droop=0.34 + 0.40 * up, curl=0.40, twist=(0.35, -0.3, 0.1)[k % 3], seed=k)
    # 말라 처진 잎 셋
    petal("Lf0", (2.26, 0.33, 2.35), (0.9, -0.35, 0.30), 1.20, 0.26, leafm, droop=1.05, curl=0.6, twist=0.7, seed=21)
    petal("Lf1", (2.08, 0.33, 1.35), (-0.75, -0.65, 0.35), 0.95, 0.22, leafm, droop=1.0, curl=0.6, twist=-0.6, seed=23)
    petal("Lf2", (1.96, 0.33, 0.75), (0.95, -0.40, 0.35), 1.05, 0.23, leafm, droop=0.75, curl=0.5, twist=0.5, seed=25)
    # 떨어지는 붉은 꽃잎 하나(한 곳만)와 바닥의 마른 꽃잎
    petal("Red", (0.22, -0.95, 1.42), (0.80, -0.15, -0.50), 0.92, 0.30, red, droop=-0.35, curl=0.55, twist=0.8, seed=31)
    petal("Fl0", (1.05, -1.25, 0.10), (0.9, -0.2, 0.10), 0.75, 0.25, pet, droop=0.12, curl=0.45, seed=33)
    petal("Fl1", (2.45, -0.75, 0.10), (0.7, -0.5, 0.12), 0.62, 0.22, pet, droop=0.14, curl=0.45, seed=35)
