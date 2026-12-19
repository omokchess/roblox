# -*- coding: utf-8 -*-
"""수렴 — 돋보기를 지나 한 점에 모여 종이를 태우는 빛줄기"""
import numpy as np
from gear import A, back, basis, black, px, shot, stroke
from lib import OPT, RH, RW, grid, lathe, mat, noise3, spline, tube, unit


def build():
    OPT.update(el=27, az=0, lens=70, sep=11.5, gamma=1.15, sky=0.8, amb=0.5, sun=2.6, shadow=1.2, zj=0.03, violet=True, crease=0.12,
               frame=[(-2.05, 0, 0.0), (2.0, 0, 0.0), (0, -1.30, 0), (0, 0.2, 3.0)])
    brass = mat("Brass", 0.62, 0.28, 0.8, hd=True, sep=0.85)
    horn = mat("Horn", 0.24, 0.3, 0.2, hd=True, sep=0.9)
    paper = mat("Paper", 0.90, 0.9, axis=(0.35, 1, 0.2), sep=1.05)
    char = mat("Char", 0.10, 1.0, axis=(1, 0.2, 0.3), sep=0.8, crease=False)
    ink = black("Hole", 0.6)
    flame = mat("Flame", 1.0, 1.0, hatch=False, glow=2.0, line=0.9)

    foc = A(0.30, -0.10, 0.06)                                           # 타는 자리
    ax = unit(A(-0.42, -0.34, 0.84))                                     # 빛이 오는 쪽(렌즈 축)
    cen = foc + ax * 1.80
    R = basis(ax, A(0.90, -0.15, 0.39))
    Rl = 0.92                                                            # 렌즈 반지름
    # 테: 안팎으로 턱이 진 놋쇠 고리
    prof = [(0.00, -0.10), (0.05, -0.12), (0.10, -0.085), (0.135, -0.03), (0.135, 0.03), (0.10, 0.085), (0.05, 0.12), (0.00, 0.10), (-0.03, 0.05), (-0.03, -0.05)]
    pr = spline(prof, 60, closed=True)
    a = np.linspace(0, 2 * np.pi, 220, endpoint=False)
    P = np.stack([np.stack([(Rl + r) * np.cos(a), (Rl + r) * np.sin(a), 0 * a + z], -1) for r, z in pr]) @ R.T + cen
    grid("Rim", P, brass, cu=True, cv=True, hd="v")
    # 자루: 테에서 오른쪽으로, 놋쇠 목 + 배부른 뿔 손잡이 + 끝 단추
    h = R @ unit(A(0.93, -0.36, 0))
    Rh = basis(h, ax)
    lathe("Neck", [(0.05, Rl + 0.08), (0.085, Rl + 0.12), (0.10, Rl + 0.17), (0.07, Rl + 0.21), (0.07, Rl + 0.30), (0.12, Rl + 0.33), (0.135, Rl + 0.37), (0.12, Rl + 0.41)], brass, n=40, at=cen, R=Rh)
    lathe("Handle", [(0.10, Rl + 0.40), (0.125, Rl + 0.46), (0.155, Rl + 0.66), (0.165, Rl + 0.85), (0.15, Rl + 1.02), (0.115, Rl + 1.14), (0.10, Rl + 1.18)], horn, n=48, at=cen, R=Rh, smooth_prof=60)
    lathe("Cap", [(0.10, Rl + 1.17), (0.13, Rl + 1.19), (0.13, Rl + 1.24), (0.08, Rl + 1.28), (0.06, Rl + 1.31), (0.085, Rl + 1.35), (0.05, Rl + 1.40), (0.001, Rl + 1.41)], brass, n=40, at=cen, R=Rh)

    # 종이: 귀가 말린 한 장, 초점 둘레가 타서 뚫림
    u, v = np.meshgrid(np.linspace(-1, 1, 420), np.linspace(-1, 1, 320))
    W, H = 1.50, 0.92
    g = np.radians(-9)
    X, Y = W * u * np.cos(g) - H * v * np.sin(g) + foc[0] - 0.12, W * u * np.sin(g) + H * v * np.cos(g) + foc[1] + 0.02
    X, Y = X + 0.008 * noise3(np.dstack([v * 14, u * 0, u * 0]), 1, 2) * (np.abs(u) > 0.98), Y + 0.008 * noise3(np.dstack([u * 20, u * 0, u * 0]), 1, 3) * (np.abs(v) > 0.98)
    Z = 0.015 + 0.30 * np.clip((u * 0.8 + v * 0.6 - 0.92) / 0.5, 0, 1) ** 1.6 + 0.24 * np.clip((-u * 0.85 - v * 0.5 - 0.90) / 0.5, 0, 1) ** 1.6 + 0.018 * np.sin(u * 3 + v * 2)
    r = np.hypot(X - foc[0], (Y - foc[1]))
    th = np.arctan2(Y - foc[1], X - foc[0])
    jag = noise3(np.dstack([np.cos(th) * 3.2, np.sin(th) * 3.2, 0 * th]), 1, 5) + 0.5 * noise3(np.dstack([np.cos(th) * 8, np.sin(th) * 8, 0 * th]), 1, 6)
    rh, rc = 0.19 + 0.045 * jag, 0.31 + 0.055 * jag
    Z = Z + 0.07 * np.exp(-((r - rh) / 0.07) ** 2)                       # 탄 가장자리가 말려 오름
    S = np.dstack([X, Y, Z])
    grid("Paper", S, paper, keep=r > rc - 0.012, solid=0.012)
    grid("Char", S + A(0, 0, 0.002), char, keep=(r > rh) & (r < rc), solid=0.012)
    e = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    grid("Hole", np.stack([np.stack([foc[0] + q * np.cos(e), foc[1] + q * np.sin(e), 0.006 + 0 * e], -1) for q in (0.01, 0.27)]), ink, cu=True)
    # 막 붙은 작은 불꽃 둘(구멍 가장자리)
    for k, (dx, dy, s, tl) in enumerate(((0.17, 0.10, 0.36, 0.10), (-0.18, 0.06, 0.25, -0.06))):
        q = np.linspace(0, 1, 40)
        p = np.stack([foc[0] + dx + tl * q ** 2 - 0.03 * np.sin(q * 5), foc[1] + dy + 0 * q, 0.05 + s * q], -1)
        tube("Fl%d" % k, p, np.interp(q, [0, 0.12, 0.32, 0.6, 0.85, 1], [0.02, 0.055, 0.075, 0.05, 0.018, 0.002]) * s / 0.30, flame, n=24)

    f = shot()
    B, Vi = np.zeros((RH, RW)), np.zeros((RH, RW))
    # 빛줄기: 렌즈까지 나란히, 렌즈를 지나 한 점으로(모이는 쪽이 보라)
    bx, by = R[:, 0], R[:, 1]
    rays = [(x, y) for y in (-0.60, -0.30, 0.0, 0.30, 0.60) for x in ((-0.5, 0.0, 0.5) if abs(y) > 0.5 else (-0.74, -0.37, 0.0, 0.37, 0.74))]
    foc2 = foc + A(0, 0, 0.0)
    for i, (x, y) in enumerate(rays):
        q = cen + bx * x * Rl + by * y * Rl
        if i % 2 == 0:
            stroke(B, px(np.array([q + ax * 1.5, q + ax * 0.8, q + ax * 0.02])), [1, 7, 8])
        stroke(Vi, px(np.array([q, q * 0.5 + foc2 * 0.5, foc2])), [4.0, 4.2, 4.6])
    # 렌즈의 번들거림 두 획
    for a0, a1, rr, w in ((112, 168, 0.80, 8), (120, 150, 0.68, 5)):
        g = np.radians(np.linspace(a0, a1, 24))
        stroke(B, px(cen + Rl * rr * (np.cos(g)[:, None] * bx + np.sin(g)[:, None] * by)), [1, w, 1])
    # 연기: 탄 자리에서 오른쪽 위로 감기는 두 올
    o = foc + A(0.10, 0.12, 0.40)
    for pts, w in (([(0, 0, 0), (0.12, 0, 0.18), (0.02, 0, 0.40), (0.20, 0, 0.62), (0.44, 0, 0.66), (0.52, 0, 0.50), (0.40, 0, 0.42)], 6),
                   ([(0.16, 0, -0.04), (0.30, 0, 0.12), (0.26, 0, 0.30), (0.46, 0, 0.36), (0.70, 0, 0.48), (0.80, 0, 0.70), (0.68, 0, 0.82)], 5)):
        stroke(B, spline(px(o + np.array(pts)), 70), [1, w, w * 0.8, w, 1])
    free = back(f)
    onpaper = np.isin(f["ma"], (3, 4, 5))                                # 종이 앞에서는 빛이 위로 지나간다
    cone = Vi * (free | onpaper)
    glare = np.hypot(*(np.stack(np.meshgrid(np.arange(RW), np.arange(RH)), 0) - px(foc2)[0][:, None, None]))
    f["black"] = np.maximum(B * free, cone * (glare > 16))
    f["white"] = ((glare < 15) | ((np.roll(cone, 4, 1) + np.roll(cone, -4, 1) > 0) & (cone == 0) & onpaper & (glare < 130))).astype(np.float64)
    f["accent"] = cone
    return f
