# -*- coding: utf-8 -*-
"""중독 — 마개 닫힌 약병과 그 곁에서 시들어 고개 꺾인 꽃(흐르는 액은 그리지 않는다)"""
import numpy as np
from carve import A
from gear import whole
from lib import OPT, ball, grid, lathe, mat, noise3, rot, spline, tube, unit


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
    stem = mat("Stem", 0.46, 0.7, hd=True, sep=0.8, crease=False)
    leafm = mat("Leaf", 0.40, 0.8, hd=True, sep=0.85, crease=False)
    pet = mat("Petal", 0.78, 0.8, hd=True, sep=0.9, crease=False)
    core = mat("Core", 0.25, 0.9, axis=(0, 0, 1), sep=0.7)

    # 약병: 연금술사의 게임 플라스크 그대로(마개까지 막혀 있다). 안의 약은 유리 너머 짙은 면으로만 보인다
    z = (0, 0, 1)
    M = dict(FlaskGlass=mat("Glass", 0.95, 0.15, axis=z, sep=1.1, crease=False), FlaskPotion=mat("Potion", 0.16, 0.2, 0.1, axis=z, sep=0.85, crease=False),
             FlaskCork=mat("Cork", 0.52, 0.9, axis=z, sep=0.8), FlaskTwine=mat("Twine", 0.36, 0.8, axis=z, sep=0.7, line=0.7, red=True),
             FlaskBrass=mat("Brass", 0.86, 0.3, 0.5, axis=z, sep=0.8, line=0.8), FlaskLabel=mat("Label", 0.95, 0.9, axis=z, sep=0.8, line=0.7))
    whole("Flask_Main", M, rot(z, -24), at=A(-1.30, 0, 0.16), k=2.25, keep=lambda V, k: V[:, 2] > 0.80 if k == "FlaskGlass" else np.ones(len(V), bool))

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
    # 떨어지는 꽃잎 하나와 바닥의 마른 꽃잎
    petal("Red", (0.22, -0.95, 1.42), (0.80, -0.15, -0.50), 0.92, 0.30, pet, droop=-0.35, curl=0.55, twist=0.8, seed=31)
    petal("Fl0", (1.05, -1.25, 0.10), (0.9, -0.2, 0.10), 0.75, 0.25, pet, droop=0.12, curl=0.45, seed=33)
    petal("Fl1", (2.45, -0.75, 0.10), (0.7, -0.5, 0.12), 0.62, 0.22, pet, droop=0.14, curl=0.45, seed=35)
