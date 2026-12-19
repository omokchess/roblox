# -*- coding: utf-8 -*-
"""Iris — 붓꽃 한 송이(바깥 꽃잎 셋은 젖혀 늘어지고 안쪽 셋은 곧게 선다)"""
import numpy as np
from lib import OPT, fbm3, grid, mat, spline, sstep, tube, unit


def petal(name, phi, line, width, m, cup=0.0, ruf=0.0, seed=0, side_tw=0.0, base=(0, 0, 0), nt=90, ns=150, tip=0.0):
    """line: (밖으로, 위로) 손 좌표를 잇는 가운뎃선, width: 길이 자리마다 반폭"""
    c = spline([(a, 0, b) for a, b in line], ns)
    c[:, 1] += side_tw * np.linspace(0, 1, ns) ** 2
    T = unit(np.gradient(c, axis=0))
    S = np.tile([0.0, 1.0, 0.0], (ns, 1))
    Nn = np.cross(T, S)
    s = np.linspace(0, 1, ns)
    w = np.interp(s, np.linspace(0, 1, 400), np.interp(np.linspace(0, 1, 400), np.linspace(0, 1, len(width)), width))
    w = np.convolve(np.pad(w, 8, mode="edge"), np.ones(17) / 17, "valid")
    w *= np.sqrt(np.clip((1 - s) / 0.10, 0, 1) * (2 - np.clip((1 - s) / 0.10, 0, 1)))    # 둥근 끝
    t = np.linspace(-1, 1, nt)[None]
    w = np.maximum(w, 0.004)[:, None]
    edge = np.abs(t) ** 2.2
    wave = fbm3(np.stack([s[:, None] * 5.5 + 0 * t, np.sign(t) * 3.0 + 0 * s[:, None], s[:, None] * 0 + 0 * t], -1), 1.7, seed, 2)
    nn = cup * w * t ** 2 + ruf * edge * wave * sstep(0.25, 0.6, s)[:, None] + 0.030 * np.exp(-(t * w / 0.05) ** 2)
    nn = nn + 0.010 * np.sin(t * 13) * np.sin(np.pi * s)[:, None]                      # 잎맥 골
    P = c[:, None] + (t * w)[..., None] * S[:, None] + nn[..., None] * Nn[:, None]
    P[..., 0] += tip * edge * s[:, None] ** 3
    a = np.radians(phi)
    R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    return grid(name, P @ R.T + np.asarray(base), m, hd="v", solid=0.014), R


def build():
    OPT.update(el=12, az=0, lens=70, sep=11.5, ground=False, fill=0.96, sun=2.2, amb=0.75, sky=0.5, gamma=1.25, zj=0.02)
    fall = mat("Fall", 0.46, 0.8, hd=True, crease=False)
    stand = mat("Stand", 0.80, 0.8, hd=True, crease=False)
    arm = mat("Arm", 0.9, 0.8, hd=True, crease=False, sep=0.85)
    stem = mat("Stem", 0.62, 0.7, hd=True, sep=0.85, crease=False)
    leaf = mat("Leaf", 0.62, 0.6, hd=True, crease=False)
    beard = mat("Beard", 0.5, 0.9, hd=True, red=True, hatch=False, line=0.4)
    beard2 = mat("Beard2", 0.9, 0.9, hd=True, hatch=False, line=0.35)

    F = [(0.06, -0.10), (0.42, 0.22), (0.90, 0.36), (1.38, 0.18), (1.72, -0.30), (1.82, -0.90), (1.66, -1.42)]
    FW = [0.10, 0.17, 0.28, 0.56, 0.86, 0.96, 0.76, 0.40]
    S = [(0.06, -0.05), (0.34, 0.35), (0.62, 0.90), (0.66, 1.45), (0.40, 1.92), (0.02, 2.12)]
    SW = [0.09, 0.16, 0.42, 0.70, 0.78, 0.62, 0.40]
    for k, (phi, f) in enumerate(((-32, 0), (-142, 1), (92, 2))):
        line = [(a * 1.20, b * 0.98) for a, b in F]
        _, R = petal("Fall%d" % k, phi, line, FW, fall, cup=-0.28, ruf=0.17, seed=5 + k)
        petal("Arm%d" % k, phi, [(0.05, 0.0), (0.34, 0.42), (0.70, 0.62), (1.02, 0.60), (1.22, 0.74)], [0.08, 0.16, 0.22, 0.24, 0.16], arm, cup=-0.5, seed=9 + k)
        # 수염: 바깥 꽃잎 가운뎃줄의 짧은 털
        c = spline([(a, 0, b) for a, b in line], 100)
        rng = np.random.default_rng(k)
        for j in range(44):
            i = 28 + int(j * 0.62)
            p = c[i] + np.array([0, rng.uniform(-0.07, 0.07), 0.02])
            d = np.array([rng.uniform(-0.01, 0.08), rng.uniform(-0.05, 0.05), rng.uniform(0.09, 0.16)])
            tube("Hair%d_%d" % (k, j), np.array([p, p + d * 0.6, p + d + [0.03, 0, 0]]) @ R.T, [0.013, 0.012, 0.005], beard if k == 1 else beard2, n=6)
    for k, phi in enumerate((-84, 34, 156)):
        petal("Stand%d" % k, phi, S, SW, stand, cup=-0.42, ruf=0.15, seed=15 + k, tip=-0.2)

    # 씨방과 줄기, 종이 같은 포, 옆 봉오리, 칼 모양 잎 셋
    st = spline([(0, 0, -0.02), (0.0, 0, -0.45), (0.03, 0, -1.0), (0.09, 0, -1.6), (0.10, 0, -2.15)], 80)
    tube("Stem", st, np.interp(np.linspace(0, 1, 80), [0, 0.08, 0.22, 0.36, 1], [0.10, 0.11, 0.17, 0.10, 0.115]), stem, n=24)
    bs = spline([(0.10, 0, -1.95), (0.55, -0.1, -1.72), (1.35, -0.15, -1.40), (1.95, -0.15, -0.92)], 60)
    tube("BudStem", bs, 0.075, stem, n=18)
    bd = spline([(1.93, -0.15, -0.94), (2.10, -0.15, -0.72), (2.30, -0.15, -0.36), (2.42, -0.15, 0.12), (2.46, -0.15, 0.42)], 70)
    tube("BudCup", bd[:30], np.interp(np.linspace(0, 1, 30), [0, 0.3, 0.7, 1], [0.08, 0.17, 0.20, 0.215]), stem, n=40, hd="v")
    w = np.interp(np.linspace(0, 1, 48), [0, 0.25, 0.5, 0.8, 1], [0.17, 0.235, 0.20, 0.09, 0.015])
    a = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    c = bd[22:]
    T = unit(np.gradient(c, axis=0))
    A = unit(np.cross(T, [0, 1.0, 0]))
    B = np.cross(T, A)
    tw = a[None] + np.linspace(0, 2.6, 48)[:, None]                                    # 비틀려 말린 꽃잎
    lob = (1 + 0.16 * np.abs(np.sin(1.5 * a)))[None] * w[:, None]
    grid("Bud", c[:, None] + (lob * np.cos(tw))[..., None] * A[:, None] + (lob * np.sin(tw))[..., None] * B[:, None], stand, cu=True, hd="v")
    for k, (pts, wd, y) in enumerate((([(-0.06, -2.15), (-0.62, -1.30), (-1.35, -0.10), (-2.02, 1.10), (-2.52, 2.10)], [0.15, 0.22, 0.25, 0.21, 0.12, 0.01], 0.75),
                                      ([(0.10, -2.15), (0.70, -1.20), (1.30, 0.00), (1.75, 1.05), (2.02, 1.85)], [0.14, 0.20, 0.23, 0.19, 0.11, 0.01], 0.85))):
        # 잎: 가운데가 접힌 칼날. 넓은 면이 앞을 보게 세운다
        n = 140
        c = spline([(a_, y, b_) for a_, b_ in pts], n)
        T = unit(np.gradient(c, axis=0))
        S = unit(np.cross(T, [0.25, 1.0, 0.3]))
        N_ = np.cross(S, T)
        w = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(wd)), wd)
        t = np.linspace(-1, 1, 41)[None]
        P = c[:, None] + (t * w[:, None])[..., None] * S[:, None] + (0.45 * np.abs(t) * w[:, None])[..., None] * N_[:, None]
        grid("Leaf%d" % k, P, leaf, hd="v", solid=0.012)
