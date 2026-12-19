# -*- coding: utf-8 -*-
"""갈라진 신도 — 한가운데로 쩍 갈라진 양 머리 석상"""
import numpy as np
from carve import A, box, cap, cells, chain, ell, scoops, sdf, shard, smax, smin, stone_mats
from Chorale import ribbon
from lib import OPT, fbm3, mat, noise3, rot, spline, tube


def ram(P):
    """양 머리(앞 = -y, 좌우 대칭): 이마에서 주둥이로 좁아지는 긴 얼굴, 처진 귀"""
    Q = np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], -1)
    f = ell(Q, (0, 0.15, 2.62), (0.78, 0.82, 0.80))                                                # 뒤통수·이마
    f = smin(f, chain(P, [A(0, -0.35, 2.72), A(0, -0.95, 1.95), A(0, -1.22, 1.34)], (0.84, 0.64, 0.50), 0.1), 0.20)
    f = smin(f, cap(P, (0, -0.80, 2.80), (0, -1.52, 1.62), 0.20, 0.19), 0.12)                       # 콧등
    f = smin(f, ell(Q, (0.27, -1.42, 1.34), (0.24, 0.26, 0.20)), 0.08)                              # 콧방울
    f = smin(f, ell(P, (0, -1.22, 0.90), (0.30, 0.30, 0.16)), 0.06)                                 # 아랫입술
    f = smax(f, -cap(Q, (0.20, -1.72, 1.30), (0.40, -1.56, 1.46), 0.085, 0.05), 0.03)              # 콧구멍
    f = smax(f, -chain(Q, [A(0, -1.66, 1.02), A(0.28, -1.50, 1.03), A(0.50, -1.02, 1.20)], (0.055, 0.05, 0.03)), 0.03)
    f = smin(f, cap(Q, (0.34, -1.10, 2.70), (0.90, -0.46, 2.66), 0.15, 0.13), 0.07)                 # 눈두덩
    f = smax(f, -ell(Q, (0.68, -1.00, 2.34), (0.32, 0.30, 0.22)), 0.05)
    eye = np.maximum(ell(Q, (0.66, -0.80, 2.36), (0.25, 0.22, 0.17)), -cap(Q, (0.56, -1.04, 2.36), (0.82, -0.90, 2.36), 0.065, 0.065))
    f = np.minimum(f, eye)                                                                           # 가로로 긴 눈동자가 파인 눈알
    return smin(f, ell((Q - A(1.06, -0.20, 2.02)) @ rot((0, 1, 0), 38) @ rot((1, 0, 0), 10), (0, 0, 0), (0.46, 0.11, 0.20)), 0.06)   # 귀


def stand(P):
    """머리 뒤를 받친 가는 기둥과 이마 위 곱슬 털"""
    d = cells(P, 3.6, 3)[0]
    curl = ell(P, (0, -0.10, 3.06), (0.52, 0.52, 0.34)) - 0.16 * np.sqrt(np.clip(1 - (d / 0.80) ** 2, 0, 1))
    return np.minimum(curl, chain(P, [A(0, 0.55, 2.3), A(0, 0.55, 1.0), A(0, 0.45, 0.35)], (0.46, 0.34, 0.60), 0.1))


def jag(P):
    """깨진 금의 좌우 자리"""
    y, z, o = P[:, 1], P[:, 2], P[:, 1] * 0
    return 0.09 * noise3(np.stack([o, y, z * 1.9], -1), 1, 5) + 0.07 * noise3(np.stack([o, y * 2.2, z * 5.2], -1), 1, 8) + 0.16 * (np.abs((z * 1.35 + 0.2) % 1 - 0.5) - 0.25)


HORN = spline([(0.34, 0.10, 3.14), (0.72, 0.26, 3.44), (1.22, 0.32, 3.36), (1.60, 0.24, 2.90), (1.66, 0.02, 2.28), (1.38, -0.26, 1.82), (1.02, -0.42, 1.86), (0.92, -0.52, 2.20), (1.10, -0.60, 2.46)], 420)


def build():
    OPT.update(el=8, az=0, lens=80, sep=11.5, fill=0.97, gamma=0.8, sky=0.6, amb=0.42, light=(-0.40, -0.45, 0.85), crease=0.12)
    stone, broken, black = stone_mats()
    hornm = mat("Horn", 0.60, 0.8, hd=True, sep=0.9)
    band = mat("Band", 0.34, 0.8, hd=True, red=True, sep=0.8, crease=False)
    t = np.linspace(0, 1, 420)
    hr = np.interp(t, [0, 0.25, 0.6, 0.85, 1], [0.36, 0.37, 0.27, 0.15, 0.05]) * (0.95 + 0.10 * np.abs(np.sin(t * np.pi * 17)) ** 0.6)   # 마디진 뿔

    def pick(V):
        return np.abs(V[:, 0] - jag(V)) < 0.03

    def disp(V):
        return np.where(pick(V), scoops(V, 0.34, 0.07, 4), scoops(V, 0.30, 0.014, 2)) + 0.008 * fbm3(V, 5, 3, 3)

    place = {}
    for s, nm, tilt, dx in ((-1, "L", -2.6, -0.045), (1, "R", 3.6, 0.06)):
        def f(P):
            b = np.minimum(np.minimum(ram(P), stand(P)), box(P, (1.02, 0.95, 0.22), 0.04, at=(0, 0.25, 0.14)))
            return np.maximum(b, -s * (P[:, 0] - jag(P)))

        R = rot((0, 1, 0), tilt)
        piv = A(s * 0.95, 0, 0)                                                # 바깥 아래 모서리를 딛고 벌어진다
        at = piv - R @ piv + A(dx, 0, 0)
        place[s] = R, at
        lo, hi = ((-1.75, -1.9, -0.15), (0.45, 1.6, 3.7)) if s < 0 else ((-0.45, -1.9, -0.15), (1.75, 1.6, 3.7))
        sdf("Half" + nm, f, lo, hi, 0.019, stone, disp=disp, m2=broken, pick=pick, R=R, at=at)
        k = 420 if s < 0 else 335                                             # 오른 뿔은 끝이 부러졌다
        tube("Horn" + nm, (HORN * A(s, 1, 1))[:k] @ R.T + at, hr[:k], hornm, n=48)
    # 한쪽 뿔에만 맨 붉은 띠
    R, at = place[-1]
    k0, k1 = 205, 232
    tube("Band", (HORN * A(-1, 1, 1))[k0:k1] @ R.T + at, hr[k0:k1] + 0.05, band, n=40)
    e = (HORN * A(-1, 1, 1))[218] @ R.T + at + A(0.02, -0.30, -0.10)
    for k, p in enumerate((((-0.16, -0.10, -0.40), (-0.02, -0.12, -0.80), (-0.20, -0.10, -1.18)), ((0.20, -0.12, -0.34), (0.16, -0.14, -0.66), (0.34, -0.12, -0.92)))):
        ribbon("Tail%d" % k, [e] + [e + A(*q) for q in p], 0.095, band, tw=0.9 - 1.9 * k)
    for k, (x, y, z, r) in enumerate(((0.02, -1.15, 0.12, 0.20), (-0.28, -1.70, 0.09, 0.14), (0.42, -1.75, 0.08, 0.13), (1.45, -0.8, 0.12, 0.20), (1.80, -0.4, 0.08, 0.13),
                                      (-1.55, -0.6, 0.10, 0.16), (0.10, -0.6, 3.75, 0.11), (-0.12, -0.6, 4.0, 0.07))):
        shard("Chip%d" % k, (x, y, z), r, stone, 60 + k)
