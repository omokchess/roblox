# -*- coding: utf-8 -*-
"""앞뒤관통 — 낡은 주화 두 닢을 한 번에 꿴 레이피어 칼끝"""
import numpy as np
from gear import A, basis, weapon
from lib import OPT, grid, mat, noise3, seg_dist, sstep, tube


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
    h = np.maximum(h, np.clip(0.3 + 1.3 * np.cos(a * 30), 0, 1) * step(np.abs(r - 0.83), 0.055))    # 구슬 테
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
    OPT.update(el=12, az=0, lens=70, sep=11.5, ground=False, fill=0.95, gamma=1.3, sky=0.8, amb=0.5, zj=0.02)
    d = A(0.66, -0.66, 0.36)
    R = basis(d, A(0.30, 0.85, 0.35))
    steel = mat("Steel", 0.85, 0.22, 0.9, axis=R @ A(0, 0.35, 1), sep=0.9)
    blued = mat("Blued", 0.16, 0.3, 0.8, axis=R[:, 2], sep=0.8)
    gold = mat("Gold", 0.62, 0.28, 0.8, axis=R[:, 2], sep=0.75, line=0.85)
    grip = mat("Grip", 0.22, 0.6, axis=R[:, 2], sep=0.75)
    wire = mat("Wire", 0.9, 0.3, 0.6, axis=R[:, 2], sep=0.7, line=0.6)
    silver = mat("Silver", 0.92, 0.7, 0.0, axis=R @ A(1, 0.4, 0.25), sep=0.95, line=0.95)
    silver2 = mat("Silver2", 0.60, 0.7, 0.0, axis=R @ A(0.4, 1, 0.25), sep=0.95, line=0.95)
    red = mat("Blood", 0.12, 0.25, red=True, sep=0.8, axis=(0, 0, 1))

    def warp(V, key):
        if key in ("RapierSteel", "RapierBlued"):
            V[:, :2] *= 2.3
            V[:, 2] = np.where(V[:, 2] > 0.78, 0.78 + (V[:, 2] - 0.78) * 0.56, V[:, 2])
        else:
            V[:, :2] *= 1.15
        return V
    weapon("Rapier_Main", dict(RapierSteel=steel, RapierBlued=blued, RapierGold=gold, RapierGrip=grip, RapierWire=wire, RapierRuby=gold), R, warp=warp)
    ax = R[:, 2]
    R1 = basis(ax + A(0.10, 0, 0.16), A(1, 0, 0))
    R2 = basis(ax + A(-0.16, 0.0, -0.10), A(1, 0, 0))
    coin("Front", ax * 2.02, R1, 0.78, silver, 3, 14, [([(0.05, 0.02), (0.22, 0.10), (0.30, 0.04), (0.52, 0.16)], 0.045), ([(-0.03, -0.05), (-0.10, -0.20), (-0.02, -0.34), (-0.10, -0.50)], 0.04),
                                                         ([(-0.05, 0.03), (-0.16, 0.14), (-0.22, 0.12), (-0.33, 0.26)], 0.035)])
    coin("Back", ax * 1.52 + A(-0.06, 0, 0.05), R2, 0.80, silver2, 11, 40, [])
    # 칼끝에 맺힌 방울
    tip = ax * (0.78 + 3.84 * 0.56)
    h = np.linspace(0, 1, 40)
    tube("Drop", tip + np.stack([0.01 + 0 * h, 0 * h, 0.01 - 0.34 * h], -1), np.interp(h, [0, 0.35, 0.6, 0.8, 0.93, 1], [0.012, 0.035, 0.078, 0.092, 0.066, 0.015]), red, n=32)
