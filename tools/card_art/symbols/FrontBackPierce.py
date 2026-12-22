# -*- coding: utf-8 -*-
"""앞뒤관통 — 낡은 주화 두 닢을 한 번에 꿴 레이피어(게임 비율 그대로, 칼끝이 앞으로 나오는 원근)"""
import numpy as np
from gear import A, basis, true_rapier
from lib import OPT, grid, mat, noise3, seg_dist, sstep


def coin(name, c, R, rad, m, seed, spin, cracks):
    """망치로 찍은 옛 은화: 들쭉날쭉한 둘레, 구슬 테, 끝이 벌어진 십자와 네 귀의 구슬 셋씩"""
    na, nr = 720, 260
    a = np.linspace(0, 2 * np.pi, na, endpoint=False)
    e = np.stack([np.cos(a), np.sin(a), 0 * a], -1)
    edge = 1 + 0.035 * noise3(e * 1.6, 1, seed) + 0.015 * noise3(e * 6, 1, seed + 1)
    edge -= 0.07 * np.exp(-(((a - 4.1 + np.pi) % (2 * np.pi) - np.pi) / 0.10) ** 2)               # 이 빠진 자리
    t = np.linspace(0.05, 1, nr)[:, None]
    r = t * edge
    X, Y = r * np.cos(a), r * np.sin(a)
    s = np.radians(spin)
    u, v = X * np.cos(s) + Y * np.sin(s), -X * np.sin(s) + Y * np.cos(s)
    step = lambda d, w: 1 - sstep(w - 0.02, w + 0.02, d)
    h = 0.9 * step(np.abs(r - 0.645), 0.022)                                                         # 안쪽 원
    h = np.maximum(h, np.clip(0.3 + 1.3 * np.cos(a * 20), 0, 1) * step(np.abs(r - 0.83), 0.085))    # 구슬 테
    for p, q in ((u, v), (v, u)):
        arm = np.abs(p) - (0.065 + 0.10 * sstep(0.36, 0.56, np.abs(q)))
        h = np.maximum(h, step(arm, 0.0) * (np.abs(q) < 0.57))
    for sx in (1, -1):
        for sy in (1, -1):
            for dx, dy in ((0.22, 0.22), (0.37, 0.22), (0.22, 0.37)):
                d = np.hypot(u - sx * dx, v - sy * dy)
                h = np.maximum(h, np.sqrt(np.clip(1 - (d / 0.062) ** 2, 0, 1)))
    P0 = np.stack([X, Y, 0 * X], -1)
    wear = 0.75 + 0.35 * noise3(P0, 2.2, seed + 4)
    z = 0.055 + 0.050 * h * np.clip(wear, 0.35, 1.1) + 0.05 * noise3(P0, 1.1, seed + 6) - 0.05 * sstep(0.95, 1.0, t)
    z += 0.10 * np.exp(-(r / 0.20) ** 2)                                                             # 뚫리며 밀려 솟은 입
    keep = np.ones(r.shape, bool)
    for pts, w in cracks:
        d, at = seg_dist(np.stack([X, Y], -1), pts)
        keep &= d > w * (1 - 0.85 * at)
    top = np.dstack([X, Y, z])
    M = np.asarray(R).T * rad
    grid(name, top @ M + c, m, cu=True, keep=keep)
    rim = top[-1]
    k = np.linspace(0, 1, 10)[:, None, None]
    side = rim[None] * (1 - k) + (rim * A(1, 1, 0) - A(0, 0, 0.075))[None] * k
    side[..., :2] *= 1 + 0.03 * np.sin(np.pi * k)
    grid(name + "S", side @ M + c, m, cu=True)
    under = np.dstack([X, Y, 0 * X - 0.075])
    grid(name + "U", under[::8] @ M + c, m, cu=True)


def build():
    # 가까운 카메라: 칼끝 쪽이 크게 보인다. 칼은 늘이거나 굵히지 않는다
    OPT.update(el=10, az=0, lens=27, sep=11.0, ground=False, fill=0.95, gamma=1.2, sky=0.8, amb=0.5, zj=0.02)
    d = A(0.66, -0.56, 0.50)
    R = basis(d, A(0.40, 0.25, -0.75))
    true_rapier(R)
    silver = mat("Silver", 0.92, 0.7, 0.0, axis=R @ A(1, 0.4, 0.25), sep=0.85, line=0.8, crease=False)
    silver2 = mat("Silver2", 0.60, 0.7, 0.0, axis=R @ A(0.4, 1, 0.25), sep=0.85, line=0.8, crease=False)
    ax = R[:, 2]
    R1 = basis(ax + A(-0.05, -0.25, 0.10), A(1, 0, 0))
    R2 = basis(ax + A(-0.30, -0.20, -0.12), A(1, 0, 0))
    coin("Front", ax * 3.50, R1, 0.42, silver, 3, 14, [([(0.05, 0.02), (0.22, 0.10), (0.30, 0.04), (0.52, 0.16)], 0.05), ([(-0.03, -0.05), (-0.10, -0.20), (-0.02, -0.34), (-0.10, -0.50)], 0.045)])
    coin("Back", ax * 2.75, R2, 0.44, silver2, 11, 40, [])
