# -*- coding: utf-8 -*-
"""합창 — 입을 벌린 석고 가면 셋(높이가 다르게)"""
import numpy as np
from carve import A, cap, chain, ell, ink_mat, planes, scoops, sdf, smax, smin
from lib import OPT, fbm3, mat, rot, seg_dist, spline, sstep, tube, unit


def face(P, mw, mh, sad):
    """얼굴 겉(앞 = -y). mw·mh 입 반폭·반높이"""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    Q = np.stack([x, y, z], -1)
    k = np.interp(z, [-1.6, -1.1, -0.5, 0.1, 0.8, 1.4], [0.60, 0.70, 0.88, 1.0, 1.0, 0.92])       # 턱은 좁고 광대·이마는 넓다
    f = ell(np.stack([x / k, y, z], -1), (0, 0.05, -0.05), (1.0, 0.72, 1.50)) * 0.8
    f = smin(f, ell(Q, (0.50, -0.42, -0.18), (0.30, 0.22, 0.24)), 0.22)                            # 광대
    f = smin(f, ell(Q, (0, -0.42, -1.22), (0.30, 0.22, 0.20)), 0.16)                               # 턱 끝
    f = smax(f, -ell(Q, (0.42, -0.80, 0.22), (0.30, 0.24, 0.20)), 0.14)                            # 눈구멍 둘레
    brow = chain(Q, [A(0.13, -0.69, 0.50 + sad * 0.05), A(0.42, -0.68, 0.53), A(0.74, -0.46, 0.44 - sad * 0.13)], (0.06, 0.065, 0.04), 0.06)
    f = smin(f, brow, 0.13)
    nose = cap(Q, (0, -0.68, 0.40), (0, -0.98, -0.20), 0.085, 0.125)
    nose = smin(nose, ell(Q, (0.11, -0.80, -0.24), (0.085, 0.10, 0.075)), 0.05)
    f = smin(f, nose, 0.07)
    # 벌린 입: 입술 고리
    mz = -0.78
    a = np.arctan2((z - mz) / mh, x / mw)
    ring = np.stack([(mw + 0.055) * np.cos(a), np.interp(np.sin(a), [-1, 0, 1], [-0.60, -0.66, -0.72]), mz + (mh + 0.055) * np.sin(a)], -1)
    lip = np.linalg.norm(Q - ring, axis=-1) - (0.085 + 0.02 * np.sin(a) ** 2)
    return smin(f, lip, 0.055), lip


def eye_d(P, sad):
    x, z = np.abs(P[:, 0]) - 0.42, P[:, 2] - 0.20
    z = z + sad * 0.30 * x + 0.9 * x * x                                                           # 처진 아몬드
    return np.maximum(np.hypot(x / 1.9, z) - 0.105, P[:, 1])


def mask(name, at, s, R, m, black, mw, mh, sad, seed, red=None, crack=(), chip=()):
    def f(P):
        g, lip = face(P, mw, mh, sad)
        x, y, z = P.T
        inner = ell(P, (0, 0.10, -0.05), (0.84, 0.60, 1.36))
        mouth = np.maximum(np.hypot(x / mw, (z + 0.78) / mh) * 0.0 + (np.hypot(x / mw, (z + 0.78) / mh) - 1) * min(mw, mh), y)
        g = np.maximum(g, -np.maximum(inner, -0.02 + 0 * x))
        g = np.maximum(g, -mouth)
        g = np.maximum(g, -eye_d(P, sad))
        g = np.maximum(g, y - 0.10 - 0.04 * fbm3(P, 2.2, seed, 2))                                 # 뒤는 잘린 테
        for n, d in chip:
            g = np.maximum(g, P @ unit(n) - d + 0.10 * fbm3(P, 3.0, seed + 5, 3))
        for pts, w in crack:
            dd, t = seg_dist(P[:, [0, 2]], pts)
            g = np.maximum(g, -np.maximum(dd - w * (1 - 0.85 * t), y + 0.1))
        return g

    def disp(V):
        return 0.012 * fbm3(V, 3.0, seed, 3) + scoops(V, 0.5, 0.010, seed)

    def pick(V):
        return face(V, mw, mh, sad)[1] < 0.02

    sdf(name, f, (-1.25, -1.25, -1.75), (1.25, 0.3, 1.6), 0.0175, m, disp=disp, R=R * s, at=at, m2=red, pick=pick if red else None)
    # 속의 어둠
    sdf(name + "In", lambda P: np.maximum(ell(P, (0, 0.10, -0.05), (0.80, 0.50, 1.28)), P[:, 1] - 0.05), (-1, -1, -1.6), (1, 0.3, 1.5), 0.05, black, R=R * s, at=at)


def ribbon(name, pts, w, m, n=90, tw=0.0):
    """납작한 끈"""
    c = spline(pts, n)
    T = unit(np.gradient(c, axis=0))
    a = np.linspace(0, tw, n)
    S0 = unit(np.cross(T, [0, 1.0, 0]))
    N = np.cross(S0, T)
    S = S0 * np.cos(a)[:, None] + N * np.sin(a)[:, None]
    t = np.linspace(-1, 1, 13)
    ww = np.full(n, w)
    from lib import grid
    P = c[:, None] + (t[None] * ww[:, None])[..., None] * S[:, None]
    P[-1] += (np.abs(t)[:, None] * 0.10 - 0.05) * T[-1]                                             # 제비 꼬리
    grid(name, P, m, hd="v", solid=0.02)


def build():
    OPT.update(el=4, az=0, lens=80, sep=11.5, ground=False, fill=0.97, gamma=1.05, sky=0.7, amb=0.45, crease=0.14)
    plaster = mat("Plaster", 0.80, 0.85, axis=unit([0.10, 0.35, 1]))
    back = mat("PlasterB", 0.66, 0.85, axis=unit([0.10, 0.35, 1]))
    black = ink_mat()
    red = mat("Red", 0.30, 0.7, hd=True, red=True, sep=0.8, crease=False)
    tape = mat("Tape", 0.75, 0.7, hd=True, sep=0.8, crease=False)

    R0 = rot((1, 0, 0), -6)
    mask("Mid", A(0, -0.35, 0.50), 1.18, R0, plaster, black, 0.27, 0.40, 1.0, 2,
         crack=[([(0.30, 1.50), (0.22, 1.18), (0.36, 1.00), (0.26, 0.74), (0.38, 0.62)], 0.030)])
    mask("Left", A(-1.62, 0.55, -0.42), 1.0, rot((0, 0, 1), -20) @ rot((0, 1, 0), 9) @ R0, back, black, 0.30, 0.27, 1.6, 5,
         chip=[((-0.75, 0, 1), 1.22)])
    mask("Right", A(1.64, 0.50, 0.02), 1.0, rot((0, 0, 1), 20) @ rot((0, 1, 0), -8) @ R0, back, black, 0.20, 0.30, 0.6, 8,
         crack=[([(0.85, -0.62), (0.62, -0.50), (0.56, -0.32), (0.40, -0.26)], 0.035)])
    # 가운데 가면만 붉은 끈: 관자놀이에서 바깥 위로 날린다(눈가로 흘리지 않는다)
    ribbon("R1", [(-0.98, -0.10, 1.15), (-1.45, -0.35, 1.62), (-1.95, -0.40, 1.42), (-2.45, -0.40, 1.86), (-2.95, -0.40, 1.62)], 0.10, red, tw=1.2)
    ribbon("R2", [(0.98, -0.10, 1.15), (1.48, -0.35, 1.50), (2.00, -0.40, 1.80), (2.50, -0.40, 1.52), (3.00, -0.40, 1.90)], 0.10, red, tw=-1.4)
