# -*- coding: utf-8 -*-
"""셉텐트리오네스 — 북두칠성 자리에 불꽃이 놓이도록 키를 달리한 일곱 촛불"""
import numpy as np
from bloom import A
from gear import px, rays, shot, stroke
from lib import MATS, OPT, RH, RW, fbm3, grid, lathe, mat, noise3, spline, tube

# 불꽃 자리(x, z)와 앞뒤 y: 자루 끝 → 자루 → 바가지 네 모서리
SEVEN = [(-3.10, 2.45, 0.0), (-2.28, 3.45, 0.3), (-1.38, 3.42, 0.1), (-0.42, 2.98, 0.45), (0.38, 1.50, -0.45), (1.92, 1.30, -0.40), (2.48, 3.18, 0.40)]


def candle(k, x, y, top, r, wax, drip):
    rng = np.random.default_rng(20 + k)
    a = np.linspace(0, 2 * np.pi, 120, endpoint=False)[None]
    z = np.linspace(0, 1, 90)[:, None]
    melt = 0.10 * noise3(np.stack([np.cos(a) * 1.6, np.sin(a) * 1.6, 0 * a], -1), 1, 30 + k)             # 녹아 기운 윗테
    rr = r * (1 + 0.05 * fbm3(np.stack([np.cos(a) * 1.2 + 0 * z, np.sin(a) * 1.2 + 0 * z, z * 3 + 0 * a], -1), 1, 40 + k) + 0.10 * np.exp(-z * top / 0.12))
    rr = np.vstack([rr, rr[-1:] * 0.90, rr[-1:] * 0.80, rr[-1:] * 0.30])
    zz = np.vstack([z * (top + melt), top + melt + 0.02, top + melt * 0.4 - 0.07, 0 * a + top - 0.10])
    P = np.stack([rr * np.cos(a), rr * np.sin(a), zz], -1) + A(x, y, 0)
    grid("Wax%d" % k, P, wax, cu=True, hd="u")
    for j in range(5):                                                                   # 흘러내린 촛농
        w = np.radians(-90 + (j - 2) * 34 + rng.uniform(-9, 9))
        L = rng.uniform(0.35, 0.85) * min(top * 0.55, 1.1) * (1.25 if j == 2 else 1)
        e = r * 1.02
        p = [(x + e * 0.86 * np.cos(w), y + e * 0.86 * np.sin(w), top - 0.0)] + [(x + e * np.cos(w + 0.05 * np.sin(q * 9 + j)), y + e * np.sin(w), top - 0.04 - L * q) for q in (0, 0.3, 0.6, 1)]
        tube("Dr%d_%d" % (k, j), spline(p, 40), np.interp(np.linspace(0, 1, 40), [0, 0.3, 0.8, 0.94, 1], [0.05, 0.048, 0.042, 0.068, 0.05]) * r / 0.27, drip if (k, j) in ((4, 1), (4, 2), (4, 3)) else wax, n=14)


def build():
    OPT.update(el=7, az=0, lens=90, sep=11.5, fill=0.95, gamma=1.7, sky=0.7, amb=0.75, sun=2.2, zj=0.02, crease=0.16, shadow=1.1, frame=[(-3.75, 0, -0.05), (3.15, 0, -0.05), (0, 0, 4.25)])
    wax = mat("Wax", 0.97, 0.9, hd=True, sep=1.1, crease=False)
    drip = mat("Drip", 0.34, 0.6, hd=True, red=True, sep=0.8, crease=False)
    wick = mat("Wick", 0.0, 1.0, hatch=False, line=0.6)
    flame = mat("Flame", 1.0, 1.0, hatch=False, glow=2.0, line=1.1)
    inner = mat("Inner", 0.6, 1.0, axis=(0, 0, 1), sep=0.6, line=0.45, crease=False)
    pts = []
    for k, (x, z, y) in enumerate(SEVEN):
        r = 0.31 if k in (4, 5) else 0.27
        top = z - 0.42
        candle(k, x, y, top, r, wax, drip)
        tube("Wk%d" % k, spline([(x, y, top - 0.12), (x + 0.01, y, top + 0.06), (x + 0.04, y, top + 0.16)], 12), 0.022, wick, n=8)
        fl = spline([(0.004, 0.05, 0), (0.075, 0.12, 0), (0.135, 0.28, 0), (0.12, 0.44, 0), (0.06, 0.64, 0), (0.004, 0.88, 0)], 50)
        lathe("Fl%d" % k, fl[:, :2], flame, at=(x, y, top), n=28)
        lathe("In%d" % k, [(0.002, 0.08), (0.045, 0.14), (0.055, 0.24), (0.002, 0.40)], inner, at=(x, y - 0.14, top), n=20)
        t = np.linspace(0, 2 * np.pi, 60, endpoint=False)                                # 발치에 굳은 촛농
        rg = r * (1.45 + 0.22 * noise3(np.stack([np.cos(t) * 1.5, np.sin(t) * 1.5, 0 * t + k], -1), 1, 6))
        grid("Pd%d" % k, np.stack([np.stack([x + rg * c * np.cos(t), y + rg * c * np.sin(t), 0 * t + h], -1) for c, h in ((1.0, 0.0), (0.98, 0.05), (0.85, 0.08), (0.5, 0.09))]), wax, cu=True, hd="u")
        pts.append(A(x, y, top + 0.32))
    f = shot()
    P = px(np.array(pts))
    B, line, gap = (np.zeros((RH, RW)) for _ in range(3))
    for i, j in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 3)):              # 별자리 줄: 초 몸통 위로도 흰 틈을 두고 이어진다
        u = (P[j] - P[i]) / np.hypot(*(P[j] - P[i]))
        q = np.array([P[i] + u * 50, (P[i] + P[j]) / 2, P[j] - u * 50])
        stroke(line, q, [10, 15, 10])
        stroke(gap, q, [26, 31, 26])
    for k, c in enumerate(P):
        rays(B, c - [0, 8], [(w, 0, 22 if w % 2 else 34) for w in (60, 90, 120)], 100, 6.5)
    solid = f["ob"] % 30000 > 0
    fire = np.isin(f["ma"], [m + 1 for m, v in enumerate(MATS) if v["name"] in ("Flame", "Inner", "Wick")])
    line, gap = line * ~fire, gap * ~fire
    f["black"] = np.maximum(B * ~solid * (gap == 0), line)
    f["white"] = gap * (line == 0)
    return f
