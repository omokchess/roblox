# -*- coding: utf-8 -*-
"""천지개벽 — 둘로 쪼개진 바위산, 틈에서 솟는 빛과 양쪽으로 갈라진 구름, 그 사이로 내리꽂힌 번개"""
import numpy as np
from carve import sdf, shard, smin
from gear import A, back, px, rays, shot, stroke
from lib import OPT, RH, RW, ball, fbm3, mat, noise3, sstep, unit
from props import STAND, cutout


def build():
    OPT.update(el=13, az=0, lens=80, sep=11.5, fill=0.95, gamma=1.05, sky=0.75, amb=0.45, zj=0.03, crease=0.11)
    rockm = mat("Rock", 0.70, 0.95, axis=unit(A(0.5, 0.3, 1)), sep=1.0)
    inner = mat("Inner", 0.34, 0.95, axis=unit(A(0.9, 0.2, 0.35)), sep=0.9)
    cloud = mat("Cloud", 1.0, 1.0, axis=(0.3, 0.2, 1), line=0.75, sep=1.2, glow=0.25)
    red = mat("Bolt", 0.36, 0.8, axis=(1, 0, 0.3), red=True, sep=0.8, crease=False)
    # 봉우리: 손으로 정한 모난 뿔 여섯(자리, 높이, 밑 반지름, 모 수, 돌림)
    peaks = ((-0.42, 0.10, 3.35, 1.95, 7, 0.3), (0.50, 0.15, 3.15, 1.90, 6, 1.1), (-1.55, -0.15, 1.95, 1.35, 6, 0.7), (1.62, -0.10, 1.80, 1.35, 7, 0.2), (-2.55, 0.1, 0.95, 0.95, 5, 0.5), (2.60, 0.0, 0.90, 0.95, 6, 0.9),
             (-0.75, -0.85, 1.35, 0.95, 6, 0.1), (0.85, -0.90, 1.25, 0.95, 5, 0.6))
    zig = np.array([(-0.2, 0.02), (0.35, -0.10), (0.80, 0.12), (1.30, -0.06), (1.80, 0.16), (2.35, 0.0), (2.9, 0.12), (3.6, 0.06)])

    def land(x, y):
        h = np.full(x.shape, -9.0)
        for cx, cy, H, r, k, ph in peaks:
            a = np.arctan2(y - cy, x - cx) + ph
            q = np.hypot(x - cx, y - cy)
            s = 2 * np.pi / k
            j = np.floor(a / s)
            m = q * np.cos((a - (j + 0.5) * s))                       # 모난 뿔
            t = np.clip(m / r, 0, 1.6)
            h = np.maximum(h, H * (1 - t * (1.25 - 0.25 * t)) - np.maximum(m / r - 1, 0) * H)
        return h

    def f(P):
        x, y, z = P.T
        n = 0.10 * noise3(P * A(1, 1, 0.45), 2.2, 3) + 0.05 * noise3(P * A(1, 1, 0.5), 5.0, 5)
        d = (z - land(x + n, y + n)) * 0.48
        c = np.interp(z, zig[:, 0], zig[:, 1]) + 0.10 * y
        gap = 0.05 + 0.115 * np.clip(z, 0, 4) ** 1.15
        d = np.maximum(d, gap - np.abs(x - c) + 0.03 * noise3(P, 6.0, 8))
        return np.maximum(d, -z)
    sdf("Mount", f, A(-3.6, -2.0, -0.05), A(3.6, 2.0, 3.6), 0.021, rockm, disp=lambda V: 0.022 * fbm3(V, 3.2, 6, 3), m2=inner,
        pick=lambda V: (np.abs(V[:, 0] - np.interp(V[:, 2], zig[:, 0], zig[:, 1]) - 0.10 * V[:, 1]) < 0.11 + 0.115 * np.clip(V[:, 2], 0, 4) ** 1.15) & (V[:, 2] > 0.02), smooth=False)
    # 갈라진 구름: 좌우로 밀려난 두 덩이(손 자리)
    left = ((-1.05, 4.05, 0.30), (-1.38, 4.30, 0.42), (-1.85, 4.42, 0.50), (-2.38, 4.28, 0.44), (-2.82, 4.10, 0.34), (-1.60, 4.02, 0.34), (-2.12, 3.98, 0.36), (-3.12, 3.98, 0.20))
    right = ((1.15, 4.10, 0.28), (1.46, 4.32, 0.40), (1.92, 4.46, 0.48), (2.42, 4.30, 0.46), (2.88, 4.10, 0.32), (1.70, 4.02, 0.32), (2.22, 4.00, 0.36), (3.16, 3.99, 0.19))
    for nm, q in (("L", left), ("R", right)):
        def g(P, q=q):
            d = None
            for x, z, r in q:
                e = np.linalg.norm(P - A(x, 0.1 * np.sin(x * 9), z), axis=-1) - r
                d = e if d is None else smin(d, e, 0.045)
            return np.maximum(d, 3.86 + 0.03 * np.sin(P[:, 0] * 7) - P[:, 2])
        xs = [v[0] for v in q]
        sdf("Cl" + nm, g, A(min(xs) - 0.6, -0.7, 3.75), A(max(xs) + 0.6, 0.7, 5.05), 0.018, cloud)
    # 번개: 구름 사이에서 틈으로
    bolt = np.array([(0.10, 5.05), (0.34, 5.05), (0.06, 4.42), (0.30, 4.46), (-0.02, 3.78), (0.20, 3.82), (0.03, 2.72), (-0.16, 3.62), (-0.24, 3.60), (-0.10, 4.20), (-0.32, 4.16)])
    cutout("Bolt", bolt, 0.03, red, STAND, at=(0.08, -0.25, 0), r=0.008, vox=0.011)
    for i, (x, y, z, r) in enumerate(((-0.62, -0.6, 3.62, 0.12), (0.86, -0.6, 3.55, 0.13), (-0.95, -0.7, 3.20, 0.08), (1.18, -0.7, 3.12, 0.09), (-1.25, -1.6, 0.09, 0.15), (0.35, -1.75, 0.08, 0.13), (1.75, -1.5, 0.09, 0.16), (-0.35, -1.85, 0.06, 0.09), (2.5, -1.2, 0.07, 0.11))):
        shard("S%d" % i, (x, y, z), r, rockm, 50 + i)
    fr = shot()
    B = np.zeros((RH, RW))
    o = px(A(0.08, -0.2, 2.6))[0]
    s = px(A(1.08, -0.2, 2.6))[0][0] - o[0]
    rays(B, o, [(g, a * s, b * s) for g, a, b in ((66, 0, 0.55), (56, 0.05, 0.40), (76, 0.05, 0.45), (112, 0, 0.55), (122, 0.05, 0.40), (103, 0.05, 0.45))], s * 1.35, 8)
    # 틈 아래로 갈라져 나간 땅의 금
    for q in ([(0.02, -1.0), (0.14, -1.35), (-0.05, -1.65), (0.10, -2.05)], [(0.12, -1.38), (0.52, -1.55), (0.80, -1.50)], [(-0.04, -1.62), (-0.42, -1.78), (-0.72, -1.74)]):
        stroke(B, px(np.array([(x, y, 0.0) for x, y in q])), [13, 9, 1] if q[0][1] == -1.0 else [8, 5, 1])
    fr["black"] = B * back(fr)
    return fr
