# -*- coding: utf-8 -*-
"""
symbols/bloom.py — 꽃·잎 정물과 별 그림이 같이 쓰는 것. (2026-12-18)
잎 한 장(sheet), 꽃 한 송이(flower: 꽃잎 단면 줄을 축 둘레로 돌려 단다), 찍은 화면에 얹는 별 다각형.
"""
import numpy as np
from lib import RH, RW, grid_faces, mesh, noise3, spline, sstep, unit


def A(*v):
    return np.array(v, np.float64)


def frame(ax, ref=(0.13, -1.0, 0.21)):
    """ax 를 국소 z 로 하는 회전(열 = 국소 x, y, z)"""
    z = unit(ax)
    r = np.asarray(ref, np.float64)
    if abs(unit(r) @ z) > 0.95:
        r = A(1.0, 0.1, 0)
    x = unit(r - z * (r @ z))
    return np.stack([x, np.cross(z, x), z], 1)


def sheet(name, line, up, wd, m, cup=0.0, wave=0.0, vein=0.0, ridge=0.0, saw=0.0, nsaw=20, notch=0.0, twist=0.0, seed=0, nt=41, ns=90, solid=0.012,
          keep=None, after=None, blunt=0.0):
    """잎·꽃잎 한 장. line 가운뎃줄(손 좌표), up 앞면 쪽, wd 길이 자리마다 반폭, cup 오목함, wave 가장자리 물결,
    vein 옆맥이 벌어지는 각(빗금이 그 결을 탄다), ridge 가운데맥 높이, saw 톱니, notch 끝의 패임, twist 끝까지 비틀리는 각(도),
    keep(u, v) 남길 자리, after(P) 다 빚은 뒤 옮기기"""
    c = spline(line, ns)
    T = unit(np.gradient(c, axis=0))
    S = unit(np.cross(T, np.broadcast_to(np.asarray(up, np.float64), T.shape)))
    s = np.linspace(0, 1, ns)
    if twist:
        N0 = np.cross(S, T)
        a = np.radians(twist) * s[:, None]
        S = S * np.cos(a) + N0 * np.sin(a)
    N = np.cross(S, T)
    w = spline(np.stack([np.linspace(0, 1, len(wd)), wd, 0 * np.asarray(wd)], -1), 400)
    w = np.maximum(np.interp(s, w[:, 0], w[:, 1]), 0.003)
    if blunt:
        q = np.clip((1 - s) / blunt, 0, 1)
        w = np.maximum(w * np.sqrt(q * (2 - q)), 0.003)
    if saw:
        w = w * (1 - saw * ((s * nsaw) % 1) * np.sin(np.pi * s) ** 0.3)
    t = np.linspace(-1, 1, nt)[None]
    w = w[:, None]
    e = np.abs(t)
    n = noise3(np.stack([s[:, None] * 5 + 0 * t, np.sign(t) * 3 + 0 * s[:, None], 0 * s[:, None] * t + seed * 1.7], -1), 1, seed)
    h = cup * w * e ** 2 + wave * e ** 2 * n * sstep(0.1, 0.5, s)[:, None] + ridge * np.exp(-(t * w / 0.05) ** 2)
    if vein:
        h = h + ridge * 0.5 * np.cos((s[:, None] * 9 - e * w * 3.2) * 2 * np.pi) * sstep(0.1, 0.4, e) * np.sin(np.pi * s)[:, None]
    back = notch * (1 - e) ** 1.5 * sstep(0.8, 1.0, s)[:, None]
    P = c[:, None] + (t * w)[..., None] * S[:, None] + h[..., None] * N[:, None] - back[..., None] * T[:, None]
    v = np.radians(vein)
    H = T[:, None] * np.cos(v) + (np.sign(t) * np.sin(v))[..., None] * S[:, None] + 0 * P
    F = grid_faces(ns, nt)
    if keep is not None:
        ok = keep(s[:, None] + 0 * t, t * w)
        F = F[ok.ravel()[F].all(1)]
    if after is not None:
        P = after(P)
    return mesh(name, P, F, m, hd=H, solid=solid)


def flower(name, at, ax, n, line, wd, m, phase=0.0, jit=0.0, seed=0, k=1.0, ref=(0.13, -1.0, 0.21), **kw):
    """꽃잎 n 장. line = (축에서 밖으로, 축 따라 위로) 손 좌표"""
    R = frame(ax, ref)
    rng = np.random.default_rng(seed + 100)
    at = np.asarray(at, np.float64)
    for i in range(n):
        a = np.radians(phase + 360.0 * i / n + rng.uniform(-1, 1) * jit * 12)
        d, b = A(np.cos(a), np.sin(a), 0), 1 + rng.uniform(-1, 1) * jit * 0.10
        L = np.array([d * r * b + A(0, 0, z * (1 + rng.uniform(-1, 1) * jit * 0.35)) for r, z in line]) * k
        sheet("%s%d" % (name, i), L @ R.T + at, R @ (A(0, 0, 1.0) - 0.15 * d), np.asarray(wd) * k, m, seed=seed * 7 + i, **kw)


# ── 화면에 얹는 별 ────────────────────────────────


def star(n, R, r, turn=0.0):
    """n 갈래 별 다각형(가운데 0, 위로 한 갈래)"""
    a = np.radians(90 + turn) + np.pi * np.arange(2 * n) / n
    q = np.where(np.arange(2 * n) % 2 == 0, R, r)
    return np.stack([q * np.cos(a), q * np.sin(a)], -1)


def fill(polys):
    """픽셀 다각형들 → 0/1 판(짝홀 규칙)"""
    M = np.zeros((RH, RW))
    for p in polys:
        p = np.asarray(p, np.float64)
        x0, y0 = np.maximum(np.floor(p.min(0)), 0).astype(int)
        x1, y1 = np.minimum(np.ceil(p.max(0)) + 1, (RW, RH)).astype(int)
        if x1 <= x0 or y1 <= y0:
            continue
        Y, X = np.mgrid[y0:y1, x0:x1] + 0.5
        c = np.zeros(X.shape, bool)
        for a, b in zip(p, np.roll(p, -1, 0)):
            if a[1] != b[1]:
                c ^= ((a[1] > Y) != (b[1] > Y)) & (X < a[0] + (Y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]))
        M[y0:y1, x0:x1] = np.maximum(M[y0:y1, x0:x1], c)
    return M


def grow(M, r):
    """판을 r 픽셀 부풀리기"""
    out = M.copy()
    for a in np.linspace(0, 2 * np.pi, 16, endpoint=False):
        out = np.maximum(out, np.roll(np.roll(M, int(round(r * np.sin(a))), 0), int(round(r * np.cos(a))), 1))
    return out


def tongue(name, pts, wd, m, n=None, up=(0, -1.0, 0), k=1.0, **kw):
    """불꽃 혀 한 가닥: 뿌리가 통통하고 끝이 휘어 사라진다(결은 흐르는 쪽)"""
    kw = dict(dict(cup=-0.35, ns=90, nt=31, solid=0.02), **kw)
    return sheet(name, np.asarray(pts, np.float64), up, np.asarray(wd) * k, m, **kw)
