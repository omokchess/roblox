# -*- coding: utf-8 -*-
"""광증 — 받침에 세워 돌리는 소용돌이 원판. 오래 볼수록 정신이 빨려든다"""
from workshop import *


def build():
    look(el=6, side=0.62, fill=0.95)
    wh = mat("Wh", 1.0, 0.6, hatch=False, line=0.9)
    dk = mat("Dk", 0.04, 0.6, axis=(0, 0, 1), crease=False, line=0.5)
    br, ir, oak = brass("Br", 0.62), iron("Ir", 0.28), wood("Oak", 0.45)
    c = A(0, 0, 2.05)
    n = unit(A(-0.10, -1, 0.06))
    R = toward(n, A(1, 0, 0))
    r = 1.30
    lathe("Ds", [(0.001, 0.05), (r, 0.05), (r, -0.05), (0.001, -0.05)], wh, n=140, at=c, R=R)
    lathe("Rm", [(r - 0.02, 0.09), (r + 0.08, 0.09), (r + 0.10, 0), (r + 0.08, -0.09), (r - 0.02, -0.09), (r - 0.02, 0.09)], br, n=160, at=c, R=R, smooth=False)
    # 소용돌이 두 가닥(안으로 갈수록 가늘다)
    for k in range(2):
        t = np.linspace(0.02, 1, 420)
        a = k * np.pi + t ** 0.92 * 2 * np.pi * 2.35
        q = r * 0.985 * t
        w = 0.020 + 0.058 * t ** 0.9
        e, u = np.stack([np.cos(a), np.sin(a), 0 * a], -1), np.stack([-np.sin(a), np.cos(a), 0 * a], -1)
        T = unit(np.gradient(e * q[:, None], axis=0))
        N = np.stack([-T[:, 1], T[:, 0], 0 * a], -1)
        s = np.linspace(-1, 1, 7)
        P = (e * q[:, None])[:, None] + (s[None] * w[:, None])[..., None] * N[:, None]
        d = np.linalg.norm(P[..., :2], axis=-1, keepdims=True)
        P = P * np.minimum(1, (r - 0.02) / np.maximum(d, 1e-6))
        P[..., 2] = 0.058
        grid("Sp%d" % k, P @ R.T + c, dk, hd="v", solid=-0.006)
    ball("Ct", c + n * 0.10, 0.13, red("Ct", hd=False, axis=(1, 0, 0)), 20)
    # 받침: 굴대 기둥, 손잡이, 발판
    for s in (-1, 1):
        beam("Ps%d" % s, A(s * 0.52, 0.30, 0.10), A(s * 0.06, 0.22, 2.05), (0.15, 0.12), oak, face=(0, -1, 0))
    board("Bs", (1.9, 1.05, 0.16), oak, at=(0, 0.05, 0.08), seed=3)
    tube("Ax", np.array([c, c + A(0, 0.5, 0)]), 0.07, ir, n=12)
    room((-1.85, 0, 2.0), (1.85, 0, 2.0))

    def draw(B):
        x, z = R[:, 0], np.cross(R[:, 2], R[:, 0])
        arcs(B, c, x, z, [(1.60, 28, 72, 10), (1.78, 36, 64, 7), (1.60, 208, 246, 10), (1.60, 118, 150, 9), (1.60, -52, -26, 8)])
    return marks(draw)
