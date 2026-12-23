# -*- coding: utf-8 -*-
"""메아리 — 귀에 대면 소리가 되돌아오는 커다란 소라 껍데기"""
from workshop import *


def build():
    look(el=13, az=0, side=0.70, fill=0.94)
    sh, inn = mat("Sh", 0.92, 0.5, 0.1, hd=True, sep=1.05, crease=False), mat("In", 0.20, 0.8, axis=(1, 0.2, 0.2), sep=0.85, crease=False)
    lip, rd = mat("Lp", 1.0, 0.5, hd=True, sep=1.2, crease=False), red()
    # 나선으로 감기며 커지는 관: 축은 -x(뾰족한 끝) → +x
    k = np.linspace(0, 1, 520)
    turns = 5.2
    a = 2 * np.pi * turns * k + np.radians(-58)
    s = np.exp(3.0 * (k - 1))                      # 1 → 끝
    ax = 2.55 * (1 - s) ** 1.0                     # 끝에서 뾰족점까지
    R = 0.62 * s
    r = 0.60 * s
    C = np.stack([-ax, R * np.cos(a), R * np.sin(a)], -1)
    T = unit(np.gradient(C, axis=0))
    rad = np.stack([0 * a, np.cos(a), np.sin(a)], -1)
    e1 = unit(rad - T * (rad * T).sum(-1, keepdims=True))
    e2 = np.cross(T, e1)
    u = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    # 어깨의 혹과 자란 금
    knob = 0.24 * np.exp(-((np.angle(np.exp(1j * (u - np.radians(52))))) / 0.36) ** 2)[None] * np.clip(np.cos(a * 4.0), 0, 1)[:, None] ** 2
    rib = 0.016 * np.sin(a * 26)[:, None] + 0.022 * np.cos(u * 9)[None]
    flare = 1 + 0.30 * np.exp(-((k - 1) / 0.022) ** 2)
    rr = (r * flare)[:, None] * (1 + knob + rib)
    P = C[:, None] + rr[..., None] * (np.cos(u)[None, :, None] * e1[:, None] + 1.22 * np.sin(u)[None, :, None] * e2[:, None])
    M = rot((0, 0, 1), -14) @ rot((0, 1, 0), 10)
    at = A(0.62, 0, 1.02)
    V = P @ M.T + at
    V[..., 2] = np.maximum(V[..., 2], 0.01)
    grid("Sh", V, sh, cu=True, hd="u")
    # 아가리: 안으로 말려 들어가는 어두운 속과 두꺼운 입술
    E = V[-1]
    m = E.mean(0)
    n_ = unit(T[-1] @ M.T)
    v = np.linspace(0, 1, 30)[:, None, None]
    grid("In", E[None] * (1 - v) + (m - n_ * 0.75)[None, None] * v * 0.0 + ((E - m) * 0.25 + m - n_ * 0.70)[None] * v, inn, cu=True)
    lathe("Ic", [(0.001, 0), (0.22, 0)], black("Ic"), n=30, at=m - n_ * 0.60, R=toward(n_))
    tube("Lp", E + n_ * 0.01, 0.062, lip, closed=True, n=12)
    # 매어 둔 붉은 끈과 모래, 조약돌
    i = 372
    tube("Rb", V[i] + unit(V[i] - V[i].mean(0)) * 0.025, 0.042, rd, closed=True, n=8)
    tube("Rc", V[i + 8] + unit(V[i + 8] - V[i + 8].mean(0)) * 0.025, 0.042, red("Rc"), closed=True, n=8)
    rubble("Pb", ((-1.15, -0.95, 0.06, 0.11), (0.05, -1.12, 0.05, 0.09), (1.75, -0.85, 0.06, 0.10)), stone("Pb"), 4)

    def draw(B):
        o = m
        for q, w, g in ((0.95, 10, 34), (1.25, 10, 34), (1.55, 8, 32)):
            t = np.radians(np.linspace(-g, g, 30) + 22)
            stroke(B, px(o + q * np.stack([np.cos(t), 0 * t, np.sin(t)], -1)), (1, w, 1))
    room(m + A(1.6, 0, 0.6), m + A(1.0, 0, 1.5))
    return marks(draw)
