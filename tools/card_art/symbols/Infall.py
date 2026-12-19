# -*- coding: utf-8 -*-
"""낙하 — 금 간 달이 땅으로 떨어지며 남긴 꼬리, 아래는 작은 마을이 있는 언덕"""
import numpy as np
from gear import A, back, black, px, shot, stroke
from lib import OPT, RH, RW, fbm3, grid, lathe, mat, noise3, seg_dist, sstep, unit


def build():
    OPT.update(el=2, az=0, lens=90, sep=11.5, ground=False, gamma=1.15, sky=0.45, amb=0.40, sun=3.4, zj=0.03, violet=True, crease=0.10,
               frame=[(-2.06, 0, -1.50), (2.06, 0, 1.39)])
    moon = mat("Moon", 0.82, 0.9, axis=unit([0.55, 0.15, 1]), sep=1.0)
    ink = black("Crack", 0.5)
    c0, R0 = A(-0.22, 0, 0.12), 0.94
    # 달: 구덩이(테가 솟고 바닥은 평평, 큰 것은 가운데 봉우리)
    nv, nu = 620, 1240
    v, u = np.linspace(0.002, np.pi - 0.002, nv)[:, None], np.linspace(0, 2 * np.pi, nu, endpoint=False)[None]
    D = np.stack([np.sin(v) * np.cos(u), np.sin(v) * np.sin(u), np.cos(v) + 0 * u], -1)
    h = 0.010 * fbm3(D, 3.0, 4, 4)
    big = [(-0.42, 0.42, 0.25), (0.38, 0.62, 0.17), (0.20, -0.62, 0.20), (-0.72, -0.18, 0.15), (0.70, 0.10, 0.15), (-0.12, 0.80, 0.10), (0.55, -0.36, 0.10), (-0.40, -0.64, 0.13),
           (0.10, 0.34, 0.08), (-0.74, 0.22, 0.08), (0.44, 0.28, 0.07), (-0.16, -0.36, 0.09), (0.86, -0.24, 0.08), (-0.55, 0.74, 0.08), (0.02, -0.88, 0.09), (0.66, 0.46, 0.07)]
    for x, z, r in big:
        c = A(x, -np.sqrt(max(0.02, 1 - x * x - z * z)), z)
        e = np.arccos(np.clip(D @ unit(c), -1, 1)) / r * (1 + 0.06 * noise3(D * 5, 1, int(r * 1000)))
        h += r * (0.16 * np.exp(-((e - 1) / 0.17) ** 2) - 0.20 * (1 - sstep(0.62, 0.98, e)) + (0.14 * np.exp(-(e / 0.16) ** 2) if r > 0.14 else 0))
    # 금: 떨어지는 앞쪽(왼아래)에서 벌어져 달을 가로지르는 갈래(화면 자리 손 좌표)
    keep = np.ones((nv, nu), bool)
    X = np.stack([D[..., 0], D[..., 2]], -1)
    front = D[..., 1] < 0.12
    for pts, w in (([(-0.80, -0.64), (-0.56, -0.46), (-0.50, -0.26), (-0.28, -0.14), (-0.20, 0.08), (0.04, 0.14), (0.14, 0.38), (0.36, 0.44), (0.46, 0.70)], 0.075),
                   ([(-0.50, -0.26), (-0.62, -0.06), (-0.84, 0.02), (-1.0, 0.10)], 0.040), ([(-0.28, -0.14), (-0.02, -0.20), (0.10, -0.38), (0.34, -0.46), (0.40, -0.72)], 0.042),
                   ([(-0.20, 0.08), (-0.34, 0.24), (-0.30, 0.46)], 0.026), ([(0.04, 0.14), (0.28, 0.08), (0.42, -0.06), (0.66, -0.08)], 0.030)):
        d, t = seg_dist(X + 0.022 * np.stack([noise3(D * 9, 1, 5), noise3(D * 9, 1, 6)], -1), pts)
        keep &= ~((d < w * (1 - 0.82 * t)) & front)
    P = D * (1 + h)[..., None] * R0 + c0
    ob = grid("Moon", P, moon, cu=True, keep=keep, solid=0.05)
    grid("Core", D[::8, ::8] * R0 * 0.93 + c0, ink, cu=True)

    # 땅: 활처럼 굽은 언덕과 먹으로 찍은 작은 마을(크기 견줌)
    earth = mat("Earth", 0.62, 0.95, axis=(0.15, 1, 0.6), sep=1.0, line=0.95)
    x = np.linspace(-1.75, 1.75, 220)
    y = np.linspace(0, 1, 40)[:, None]
    prof = lambda a: -1.10 - 0.085 * a ** 2 + 0.030 * noise3(np.stack([a * 2.2, 0 * a, 0 * a], -1), 1, 3)
    taper = 1 - (np.abs(x) / 1.75) ** 4
    E = np.dstack([x + 0 * y, -0.9 * y + 0 * x, prof(x) - 0.24 * y ** 1.4 * taper - 0.02 * noise3(np.dstack([x * 3 + 0 * y, y * 4 + 0 * x, 0 * (x + y)]), 1, 8) * y])
    grid("Hill", E, earth)
    sil = black("Town", 0.6)
    for k, (a, w, hh, roof) in enumerate(((0.52, 0.055, 0.12, 0.07), (0.64, 0.070, 0.09, 0.07), (0.80, 0.045, 0.22, 0.17), (0.93, 0.075, 0.10, 0.08), (1.08, 0.055, 0.08, 0.06), (0.40, 0.050, 0.07, 0.06))):
        b = float(prof(np.array([a]))[0]) - 0.04
        q = A((a - w, b), (a + w, b), (a + w, b + hh), (a + w * 1.15, b + hh), (a, b + hh + roof), (a - w * 1.15, b + hh), (a - w, b + hh))
        c = q.mean(0)
        grid("House%d" % k, np.stack([np.stack([c[0] + (q[:, 0] - c[0]) * s, 0 * q[:, 0] - 0.05, c[1] + (q[:, 1] - c[1]) * s], -1) for s in (0.01, 1)]), sil, cu=True, smooth=False, solid=0.02)
    for k, (a, s) in enumerate(((-1.35, 0.10), (-1.22, 0.13), (-1.08, 0.09), (1.28, 0.11), (1.40, 0.08))):
        b = float(prof(np.array([a]))[0])
        lathe("Tree%d" % k, [(0.001, 1.7), (0.35, 0.9), (0.22, 0.85), (0.5, 0.2), (0.12, 0.15), (0.1, -0.3), (0.001, -0.3)], sil, n=7, at=(a, -0.05, b + 0.0), R=np.eye(3) * s)

    f = shot()
    # 꼬리: 달 둘레에서 떨어져 온 쪽(오른위)으로 나란히 뻗는 획. 가운데가 길고 달에 가까울수록 굵다
    B, Vi = np.zeros((RH, RW)), np.zeros((RH, RW))
    c, e = px(c0)[0], px(c0 + A(R0, 0, 0))[0]
    rad = e[0] - c[0]
    d = A(np.cos(np.radians(36)), -np.sin(np.radians(36)))
    m = A(-d[1], d[0])
    rng = np.random.default_rng(7)
    L = np.linspace(-1.0, 1.0, 37)
    for k, s in enumerate(L):
        if k % 2 and abs(s) > 0.94:
            continue
        s1 = s + rng.uniform(-0.012, 0.012)
        st = np.sqrt(max(0.0, 1 - s1 * s1)) * rad + (10 if k % 2 == 0 else rng.uniform(26, 120))
        ln = (180 + 290 * (1 - abs(s1) ** 1.4)) * (1.0 if k % 2 == 0 else 0.62) * rng.uniform(0.86, 1.08)
        u = np.linspace(0, 1, 12)
        p = c + m * (s1 * rad * (1 - 0.30 * u ** 1.5))[:, None] + d * (st + ln * u)[:, None]
        w = [2, 8, 6.5, 4.5, 0.8] if k % 2 == 0 else [1, 4.5, 4, 2.5, 0.6]
        stroke(Vi if k in (12, 16, 20, 24) else B, p, w)
    # 앞서 떨어지는 부스러기 자국(왼아래로 밀린 공기)
    for s, g in ((-0.55, 26), (-0.2, 34), (0.15, 34), (0.5, 26)):
        a0 = np.radians(180 + 36)
        t = np.radians(np.linspace(-9, 9, 10))
        ang = np.arctan2(d[1], d[0]) + np.pi + s * 0.95 + t
        stroke(B, c + (rad + g) * np.stack([np.cos(ang), np.sin(ang)], -1), [1, 6, 6, 1])
    M = np.maximum(B, Vi) * back(f)
    f["black"] = M
    W = np.zeros((RH, RW))                                                 # 언덕 아래는 윤곽 없이 종이로 사라진다
    bx = np.linspace(-1.80, 1.80, 60)
    by = np.interp(bx, x, E[-1, :, 2])
    stroke(W, px(np.stack([bx, 0 * bx - 0.9, by], -1)), [34, 34])
    f["white"] = W
    f["accent"] = np.maximum(Vi, 0)
    return f
