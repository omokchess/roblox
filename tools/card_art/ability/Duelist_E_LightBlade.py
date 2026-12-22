# -*- coding: utf-8 -*-
"""광검 — 어둠 속에서 날 전체가 빛나는 레이피어 한 자루(온 길이, 게임 비율). 날 둘레만 하얗게 비어 빛무리가 된다"""
import numpy as np
from gear import back, px, ragged, shot, sky
from lib import RH, RW, noise3, seg_dist, sstep
from props import A, look, toward, true_rapier, unit


def build():
    look(el=8, lens=100, ground=False, side=0.66, fill=0.86, sky=1.0, amb=0.7)
    d = unit(A(0.70, -0.05, 0.71))
    true_rapier(toward(d, A(0.72, -0.35, -0.62)))
    f = shot()
    Y, X = np.mgrid[0:RH, 0:RW].astype(np.float64)
    a, b = px(d * 0.95)[0], px(d * 4.75)[0]
    r, t = seg_dist(np.stack([X, Y], -1), [a, b])
    r = r + 7 * noise3(np.stack([X / 40, Y / 40, 0 * X], -1), 1, 5)
    glow = 46 + 74 * np.sin(np.pi * np.clip(t, 0, 1)) ** 0.7
    B = sky(0.60 * ragged(3, r=(0.375, 0.47)) * sstep(glow * 0.72, glow * 1.7, r), seed=2)
    f["black"] = B * back(f)
    return f
