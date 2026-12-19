# -*- coding: utf-8 -*-
"""신경을 곤두세우고… — 흔들림 없이 곧게 선 촛불, 실처럼 똑바로 오르는 연기"""
import numpy as np
from gear import A, back, black, px, rays, shot, stroke
from lib import OPT, RH, RW, grid, lathe, mat, noise3, spline, sstep, tube


def build():
    OPT.update(el=14, az=0, lens=75, sep=11.5, fill=0.95, gamma=1.1, sky=0.8, amb=0.5, shadow=1.4, zj=0.025,
               frame=[(-1.25, 0, 0), (1.4, 0, 0), (0, -1.1, 0), (0, 0, 4.25)])
    brass = mat("Brass", 0.50, 0.3, 0.8, hd=True, sep=0.85)
    wax = mat("Wax", 0.95, 0.75, axis=(0, 0, 1), sep=0.9, crease=False)
    flame = mat("Flame", 1.0, 1.0, hatch=False, glow=2.0, line=1.15)
    core = mat("Core", 1.0, 1.0, hatch=False, glow=2.0, red=True, line=1.0)
    wick = black("Wick", 0.4)
    # 받침 접시(테를 말아 올림)·꽂이·고리 손잡이
    lathe("Dish", [(0.001, 0.10), (0.55, 0.08), (0.95, 0.10), (1.12, 0.18), (1.22, 0.30), (1.27, 0.31), (1.29, 0.27), (1.20, 0.13), (1.02, 0.02), (0.60, 0.0), (0.001, 0.0)], brass, n=140)
    lathe("Stem", [(0.62, 0.085), (0.60, 0.14), (0.46, 0.18), (0.42, 0.26), (0.47, 0.32), (0.50, 0.38), (0.47, 0.44), (0.44, 0.50), (0.46, 0.60), (0.54, 0.66), (0.55, 0.70), (0.50, 0.72), (0.40, 0.70)], brass, n=110)
    tube("Loop", spline([(1.08, -0.2, 0.14), (1.36, -0.26, 0.10), (1.66, -0.3, 0.14), (1.80, -0.3, 0.36), (1.68, -0.3, 0.58), (1.44, -0.27, 0.60), (1.24, -0.22, 0.44), (1.22, -0.2, 0.30)], 80),
         np.interp(np.linspace(0, 1, 80), [0, 0.5, 1], [0.075, 0.062, 0.045]), brass, n=18, flat=1.6)
    # 초: 녹은 촛농이 한쪽으로 흘러 굳음
    na, nz = 300, 260
    th = np.linspace(0, 2 * np.pi, na, endpoint=False)
    t = np.linspace(0, 1, nz)[:, None]
    z = 0.68 + t * 1.42
    r = 0.375 + 0.012 * noise3(np.stack([np.cos(th) * 2 + 0 * t, np.sin(th) * 2 + 0 * t, t * 4 + 0 * th], -1), 1, 2)
    for th0, zb, w in ((-1.95, 1.05, 0.15), (-1.12, 1.42, 0.12), (-1.55, 1.72, 0.10), (-2.55, 1.50, 0.12), (-0.45, 1.16, 0.14)):
        d = np.abs((th - th0 + np.pi) % (2 * np.pi) - np.pi) * 0.375
        ww = w * (0.62 + 0.38 * np.exp(-((z - zb - 0.06) / 0.10) ** 2))
        on = np.sqrt(np.clip(1 - (d / ww) ** 2, 0, 1)) * sstep(zb - 0.05, zb + 0.06, z)
        r = r + on * (0.050 + 0.045 * np.exp(-((z - zb - 0.07) / 0.09) ** 2))
    r = r * (1 - 0.10 * sstep(0.965, 1.0, t))
    z = z + 0.05 * np.sin(th * 2 + 0.6) * t ** 8
    P = np.dstack([r * np.cos(th), r * np.sin(th), z + 0 * th])
    top = P[-1]
    k = np.linspace(0, 1, 16)[1:, None, None]
    bowl = top[None] * (1 - k) + A(0, 0, 1.98) * k
    bowl[..., 2] = 1.98 + (top[None, :, 2] - 1.98) * (1 - k[..., 0]) ** 2.5
    grid("Wax", np.concatenate([P, bowl]), wax, cu=True)
    tube("Wick", np.array([(0, 0, 1.96), (0, 0, 2.1), (0.0, 0, 2.28)]), [0.030, 0.028, 0.022], wick, n=10)
    # 불꽃: 좌우 똑같은 곧은 물방울, 가운데 붉은 심
    fl = [(0.002, 2.14), (0.11, 2.19), (0.185, 2.34), (0.195, 2.50), (0.150, 2.72), (0.085, 2.95), (0.030, 3.16), (0.002, 3.30)]
    lathe("Flame", [(a_, b) for a_, b in fl], flame, n=48, smooth_prof=90)
    co = [(0.002, 2.24), (0.060, 2.30), (0.085, 2.42), (0.066, 2.58), (0.028, 2.74), (0.002, 2.84)]
    lathe("Core", co, core, n=32, at=(0, -0.30, 0), smooth_prof=50)
    f = shot()
    B = np.zeros((RH, RW))
    o = px(A(0, 0, 2.52))[0]
    s = px(A(0, 0, 3.52))[0][1] - o[1]
    # 빛무리: 흔들림 없는 곧은 빛살(위쪽은 연기 자리라 비움)
    rays(B, o, [(g, 0, e) for g, e in ((0, 120), (18, 66), (36, 108), (54, 62), (126, 62), (144, 108), (162, 66), (180, 120), (198, 62), (-18, 62))], -s * 0.50, 7)
    # 연기 한 올: 자로 그은 듯 곧은 두 줄
    p0, p1 = px(A(0, 0, 3.42))[0], px(A(0, 0, 4.2))[0]
    x = p0[0]
    stroke(B, [(x - 5, p0[1]), (x - 5, p1[1])], [2, 5, 5, 4.5, 1])
    stroke(B, [(x + 6, p0[1] - 22), (x + 6, p1[1] + 40)], [1, 3.5, 4, 3, 1])
    f["black"] = B * back(f)
    return f
