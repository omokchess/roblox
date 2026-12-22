# -*- coding: utf-8 -*-
"""강제 결투 응수 — 한 사슬에 자루가 묶인, 엇갈린 레이피어 두 자루(가운데 자물쇠)"""
import numpy as np
from gear import A, basis, black, links, true_rapier
from lib import OPT, grid, mat, spline, tube


def slab(name, out, y0, y1, m, at, bev=0.03):
    """닫힌 윤곽(x, z)을 두께로 민 판(모서리 깎음)"""
    c = out.mean(0)
    rows = [np.stack([c[0] + (out[:, 0] - c[0]) * s, 0 * out[:, 0] + y, c[1] + (out[:, 1] - c[1]) * s], -1)
            for y, s in ((y0, 0.01), (y0, 1 - 2.2 * bev), (y0 + bev, 1), (y1 - bev, 1), (y1, 1 - 2.2 * bev), (y1, 0.01))]
    return grid(name, np.array(rows) + np.asarray(at), m, cu=True, smooth=False)


def build():
    OPT.update(el=6, az=0, lens=110, sep=10.5, ground=False, fill=0.95, gamma=1.1, sky=0.85, amb=0.5, zj=0.02, line=0.9)
    ANG, CR, Y = 56, 2.05, 0.10                          # 세운 각, 자루에서 엇갈리는 자리까지, 앞뒤로 비킨 만큼
    s_, c_ = np.sin(np.radians(ANG)), np.cos(np.radians(ANG))
    for sx in (-1, 1):                                    # 왼 자루 칼(오른쪽 위로 뻗음), 오른 자루 칼
        d = A(-sx * s_, 0, c_)
        true_rapier(basis(d, A(c_, -0.22 * sx, sx * s_)), A(0, sx * Y, 0) - d * CR, tag="LR"[sx > 0], grip_red=False)

    iron = mat("Iron", 0.40, 0.35, 0.7, axis=(1, 0, 0.3), sep=0.75, line=0.95)
    body = mat("Lock", 0.50, 0.4, 0.6, axis=(0.15, 0, 1), sep=0.9)
    red = mat("Key", 0.12, 0.4, red=True, axis=(1, 0, 0), sep=0.7)
    hole = black("Hole")
    # 사슬: 왼 자루 한 바퀴 반 → 가운데로 처져 자물쇠 → 오른 자루 한 바퀴 반 → 양 끝이 늘어짐
    coil = {}
    for sx in (-1, 1):
        d = A(-sx * s_, 0, c_)
        u = A(0, -1.0, 0)
        v = np.cross(d, u)
        t = np.linspace(0, 1, 120)
        th = 2 * np.pi * 1.5 * t
        coil[sx] = A(0, sx * Y, 0) - d * CR + np.outer(-0.16 + 0.34 * t, d) + 0.135 * (np.cos(th)[:, None] * u + np.sin(th)[:, None] * v)
    L, Rr = coil[-1], coil[1]
    low = A(0, -0.20, -1.36)
    mid = spline([L[-1], L[-1] + A(0.20, -0.10, -0.14), low + A(-0.75, 0, 0.10), low, low + A(0.75, 0, 0.10), Rr[-1] + A(-0.20, -0.20, -0.14), Rr[-1]], 200)
    tail = lambda p, sx: spline([p + A(sx * 0.10, -0.06, -0.62), p + A(sx * 0.08, -0.08, -0.34), p + A(sx * 0.02, -0.05, -0.10), p], 60)
    path = np.vstack([tail(L[0], -1)[:-1], L, mid[1:-1], Rr[::-1], tail(Rr[0], 1)[::-1][1:]])
    links("Ch", path, iron, L=0.165, W=0.115, r=0.021)
    # 자물쇠(손바닥만 한 것)
    k = 0.66
    a = np.linspace(0, np.pi, 40)
    sh = np.stack([0.155 * np.cos(a), 0 * a, 0.155 * np.sin(a)], -1) + A(0, 0, 0.16)
    sh = np.vstack([[0.155, 0, -0.06], sh, [-0.155, 0, -0.06]]) * k + low + A(0, 0, -0.165) * k
    tube("Shackle", sh, 0.044 * k, iron, n=16)
    q = spline([(-0.27, 0.20), (0.0, 0.225), (0.27, 0.20), (0.31, 0.0), (0.20, -0.25), (0.0, -0.33), (-0.20, -0.25), (-0.31, 0.0)], 90, closed=True) * k
    at = low + A(0, 0, -0.42) * k
    slab("Body", q, -0.11 * k, 0.11 * k, body, at, 0.02)
    e = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    slab("Plate", np.stack([0.135 * np.cos(e), 0.165 * np.sin(e) - 0.03], -1) * k, -0.135 * k, -0.10 * k, red, at, 0.008)
    kh = np.array([(0.035 * np.cos(x), 0.035 * np.sin(x) + 0.03) for x in np.linspace(-0.9, np.pi + 0.9, 24)] + [(-0.042, -0.12), (0.042, -0.12)]) * k
    slab("KeyH", kh, -0.142 * k, -0.12 * k, hole, at, 0.001)
