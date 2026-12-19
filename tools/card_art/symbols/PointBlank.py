# -*- coding: utf-8 -*-
"""마지막까지 빛나는 점을 향해… — 어두운 하늘의 마지막 별 하나에 닿은 칼끝, 별에서 번지는 빛살"""
import numpy as np
from gear import A, basis, px, ragged, shot, sky, weapon
from lib import OPT, RH, RW, mat, noise3, sstep


def build():
    OPT.update(el=0, az=0, lens=80, sep=11.5, ground=False, gamma=1.05, sky=0.85, amb=0.5, zj=0.02, line=1.1,
               frame=[(-2.0, 0, -1.40), (2.0, 0, 1.40)])
    d = A(0.80, -0.16, 0.50)
    R = basis(d, A(0.30, -0.85, -0.55))
    steel = mat("Steel", 0.95, 0.25, 0.6, axis=R @ A(0, 0.4, 1), sep=0.9)
    blued = mat("Blued", 0.16, 0.3, 0.8, axis=R[:, 2], sep=0.8)
    gold = mat("Gold", 0.70, 0.28, 0.75, axis=R[:, 2], sep=0.75)
    grip = mat("Grip", 0.42, 0.6, axis=R[:, 2], sep=0.75, red=True)
    wire = mat("Wire", 0.9, 0.3, 0.6, axis=R[:, 2], sep=0.7, line=0.6)

    def warp(V, key):
        if key in ("RapierSteel", "RapierBlued"):
            V[:, :2] *= 2.5
            V[:, 2] = np.where(V[:, 2] > 0.78, 0.78 + (V[:, 2] - 0.78) * 0.40, V[:, 2])
        else:
            V[:, :2] *= 1.15
        return V
    star = A(0.50, 0, 0.28)
    tip = 0.78 + 3.84 * 0.40
    weapon("Rapier_Main", dict(RapierSteel=steel, RapierBlued=blued, RapierGold=gold, RapierGrip=grip, RapierWire=wire, RapierRuby=gold), R,
           at=star - R[:, 2] * (tip + 0.10), warp=warp)
    f = shot()
    c = px(star)[0]
    y, x = np.mgrid[0:RH, 0:RW].astype(np.float64)
    dx, dy = x - c[0], c[1] - y
    r, th = np.hypot(dx, dy), np.arctan2(dy, dx)
    # 네 갈래 큰 빛 + 그 사이 네 갈래 작은 빛(별 모양은 종이 빛깔 그대로 남긴다)
    tilt = np.radians(8)
    def spike(a0, L, w):
        u, v = dx * np.cos(a0) + dy * np.sin(a0), -dx * np.sin(a0) + dy * np.cos(a0)
        return np.where(np.abs(u) < L, np.abs(v) - w * np.clip(1 - np.abs(u) / L, 0, 1) ** 1.6, 99)
    s = np.minimum(np.minimum(spike(tilt, 330, 44), spike(tilt + np.pi / 2, 330, 44)), np.minimum(spike(tilt + np.pi / 4, 150, 30), spike(tilt - np.pi / 4, 150, 30)))
    s = np.minimum(s, r - 46)
    # 하늘: 별 둘레는 밝게 비우고 멀수록 짙은 가로 빗금, 가까이는 빛살이 빗금을 가른다
    n = 64
    ph = (th - tilt) / (2 * np.pi) * n
    beam = np.abs(ph - np.round(ph)) * 2                                            # 0 = 빛살 가운데
    far = 300 + 130 * np.cos(4 * (th - tilt)) + 60 * noise3(np.stack([np.cos(th) * 4, np.sin(th) * 4, 0 * th], -1), 1, 5)
    dark = 0.16 + 0.46 * sstep(far * 0.55, far * 1.35, r)
    S = sky(dark * ragged(3, (0.52, 0.5), (0.49, 0.47)) * (r > far * 0.62), 12.5, 2)
    rayl = (beam > 1 - 0.34 * sstep(60, 190, r) * (1 - sstep(far * 0.72, far * 0.98, r))) & (r > 92) & (s > 16)
    S = np.maximum(S * (s > 12), rayl)
    edge = np.abs(s) < 4.0                                                        # 별 윤곽
    near = f["ob"] > 0
    halo = near.copy()
    for a_, b_ in ((9, 0), (-9, 0), (0, 9), (0, -9), (6, 6), (-6, 6), (6, -6), (-6, -6)):
        halo |= np.roll(np.roll(near, a_, 0), b_, 1)                                 # 칼 둘레를 한 겹 비워 또렷하게
    f["black"] = np.where(halo, 0, np.maximum(S, edge)).astype(np.float64)
    return f
