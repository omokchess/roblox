# -*- coding: utf-8 -*-
"""마지막까지 빛나는 점을 향해… — 어두운 하늘의 마지막 별 하나에 닿은 칼끝, 별에서 번지는 빛살"""
import numpy as np
from gear import A, basis, px, ragged, shot, sky, true_rapier
from lib import OPT, RH, RW, noise3, sstep


def build():
    OPT.update(el=0, az=0, lens=110, sep=11.0, ground=False, gamma=1.05, sky=0.85, amb=0.5, zj=0.02,
               frame=[(-2.98, 0, -2.00), (3.02, 0, 2.22)])
    # 칼 한 자루가 온전히 대각선으로(게임 비율 그대로)
    star = A(1.70, 0, 0.98)
    R = basis(A(0.835, -0.04, 0.55), A(-0.55, -0.42, 0.80))
    true_rapier(R, star - R[:, 2] * (4.62 + 0.13))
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
    s = np.minimum(np.minimum(spike(tilt, 250, 34), spike(tilt + np.pi / 2, 250, 34)), np.minimum(spike(tilt + np.pi / 4, 115, 24), spike(tilt - np.pi / 4, 115, 24)))
    s = np.minimum(s, r - 34)
    # 하늘: 별 둘레는 밝게 비우고 멀수록 짙은 가로 빗금, 가까이는 빛살이 빗금을 가른다
    n = 64
    ph = (th - tilt) / (2 * np.pi) * n
    beam = np.abs(ph - np.round(ph)) * 2                                            # 0 = 빛살 가운데
    far = 220 + 80 * np.cos(4 * (th - tilt)) + 45 * noise3(np.stack([np.cos(th) * 4, np.sin(th) * 4, 0 * th], -1), 1, 5)
    dark = 0.16 + 0.46 * sstep(far * 0.55, far * 1.35, r)
    S = sky(dark * ragged(3, (0.505, 0.5), (0.465, 0.47)) * (r > far * 0.62), 12.5, 2)
    rayl = (beam > 1 - 0.34 * sstep(48, 150, r) * (1 - sstep(far * 0.72, far * 0.98, r))) & (r > 72) & (s > 16)
    S = np.maximum(S * (s > 12), rayl)
    edge = np.abs(s) < 4.0                                                        # 별 윤곽
    near = f["ob"] > 0
    halo = near.copy()
    for a_, b_ in ((9, 0), (-9, 0), (0, 9), (0, -9), (6, 6), (-6, 6), (6, -6), (-6, -6)):
        halo |= np.roll(np.roll(near, a_, 0), b_, 1)                                 # 칼 둘레를 한 겹 비워 또렷하게
    f["black"] = np.where(halo, 0, np.maximum(S, edge)).astype(np.float64)
    return f
