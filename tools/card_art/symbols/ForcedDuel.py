# -*- coding: utf-8 -*-
"""강제 결투 응수 — 한 사슬에 자루가 묶인, 엇갈린 레이피어 두 자루(가운데 자물쇠)"""
import numpy as np
from gear import A, basis, black, links, weapon
from lib import OPT, grid, mat, spline, tube


def slab(name, out, y0, y1, m, at, bev=0.03):
    """닫힌 윤곽(x, z)을 두께로 민 판(모서리 깎음)"""
    c = out.mean(0)
    rows = [np.stack([c[0] + (out[:, 0] - c[0]) * s, 0 * out[:, 0] + y, c[1] + (out[:, 1] - c[1]) * s], -1)
            for y, s in ((y0, 0.01), (y0, 1 - 2.2 * bev), (y0 + bev, 1), (y1 - bev, 1), (y1, 1 - 2.2 * bev), (y1, 0.01))]
    return grid(name, np.array(rows) + np.asarray(at), m, cu=True, smooth=False)


def build():
    OPT.update(el=8, az=0, lens=80, sep=11.0, ground=False, fill=0.95, gamma=1.1, sky=0.85, amb=0.5, zj=0.02, line=0.9)
    cr = 1.06                                          # 자루에서 엇갈리는 자리까지
    for k, (a, y) in enumerate(((47, -0.13), (-47, 0.13))):
        d = A(np.sin(np.radians(a)), 0, np.cos(np.radians(a)))
        R = basis(d, A(np.cos(np.radians(a)), -0.25, -np.sin(np.radians(a))))
        steel = mat("Steel%d" % k, 0.88, 0.25, 0.8, axis=R @ A(0, 0.4, 1), sep=0.9)
        blued = mat("Blued%d" % k, 0.16, 0.3, 0.8, axis=R[:, 2], sep=0.8)
        gold = mat("Gold%d" % k, 0.92, 0.28, 0.75, axis=R[:, 2], sep=0.75, line=0.9)
        grip = mat("Grip%d" % k, 0.60, 0.6, axis=R[:, 2], sep=0.75)
        wire = mat("Wire%d" % k, 0.9, 0.3, 0.6, axis=R[:, 2], sep=0.7, line=0.6)

        def warp(V, key):
            if key in ("RapierSteel", "RapierBlued"):
                V[:, :2] *= 2.1
                V[:, 2] = np.where(V[:, 2] > 0.78, 0.78 + (V[:, 2] - 0.78) * 0.66, V[:, 2])
            else:
                V[:, :2] *= 1.28
            return V
        weapon("Rapier_Main", dict(RapierSteel=steel, RapierBlued=blued, RapierGold=gold, RapierGrip=grip, RapierWire=wire, RapierRuby=gold),
               R, at=A(0, y, 0) - d * cr, warp=warp, name="S%d" % k)

    iron = mat("Iron", 0.40, 0.35, 0.7, axis=(1, 0, 0.3), sep=0.75, line=0.95)
    body = mat("Lock", 0.50, 0.4, 0.6, axis=(0.15, 0, 1), sep=0.9)
    red = mat("Key", 0.12, 0.4, red=True, axis=(1, 0, 0), sep=0.7)
    hole = black("Hole")
    # 사슬: 왼 자루 두 바퀴 반 → 가운데로 처져 자물쇠 → 오른 자루 두 바퀴 반 → 양 끝이 늘어짐
    s_, c_ = np.sin(np.radians(47)), np.cos(np.radians(47))
    coil = {}
    for sx, y in ((-1, -0.13), (1, 0.13)):
        d = A(s_, 0, c_) if sx < 0 else A(-s_, 0, c_)                                       # 왼 자루는 오른쪽 위로 뻗은 칼
        o = A(0, y, 0) - d * cr
        u = A(0, -1.0, 0)
        v = np.cross(d, u)
        t = np.linspace(0, 1, 120)
        th = 2 * np.pi * 1.5 * t
        r = 0.225
        coil[sx] = o + np.outer(-0.14 + 0.32 * t, d) + r * (np.cos(th)[:, None] * u + np.sin(th)[:, None] * v)
    L, Rr = coil[-1], coil[1]
    low = A(0, -0.36, -1.02)
    mid = spline([L[-1], L[-1] + A(0.22, -0.12, -0.16), low + A(-0.22, 0, 0.10), low, low + A(0.22, 0, 0.10), Rr[-1] + A(-0.22, -0.22, -0.16), Rr[-1]], 160)
    tail = lambda p, sx: spline([p + A(sx * 0.16, -0.10, -0.92), p + A(sx * 0.10, -0.12, -0.5), p + A(sx * 0.03, -0.08, -0.15), p], 60)
    path = np.vstack([tail(L[0], -1)[:-1], L, mid[1:-1], Rr[::-1], tail(Rr[0], 1)[::-1][1:]])
    links("Ch", path, iron, L=0.235, W=0.165, r=0.030)
    # 자물쇠
    a = np.linspace(0, np.pi, 40)
    sh = np.stack([0.155 * np.cos(a), 0 * a, 0.155 * np.sin(a)], -1) + A(0, 0, 0.16)
    sh = np.vstack([[0.155, 0, -0.06], sh, [-0.155, 0, -0.06]]) + low + A(0, 0, -0.165)
    tube("Shackle", sh, 0.044, iron, n=16)
    q = spline([(-0.27, 0.20), (0.0, 0.225), (0.27, 0.20), (0.31, 0.0), (0.20, -0.25), (0.0, -0.33), (-0.20, -0.25), (-0.31, 0.0)], 90, closed=True)
    at = low + A(0, 0, -0.42)
    slab("Body", q, -0.11, 0.11, body, at)
    e = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    slab("Plate", np.stack([0.135 * np.cos(e), 0.165 * np.sin(e) - 0.03], -1), -0.135, -0.10, red, at, 0.012)
    kh = np.array([(0.035 * np.cos(x), 0.035 * np.sin(x) + 0.03) for x in np.linspace(-0.9, np.pi + 0.9, 24)] + [(-0.042, -0.12), (0.042, -0.12)])
    slab("KeyH", kh, -0.142, -0.12, hole, at, 0.001)
