# -*- coding: utf-8 -*-
"""찔러찔러또찔러 — 못에 걸린 흰 결투 장갑, 손바닥에 세 구멍, 구멍마다 핏방울 하나"""
import numpy as np
from gear import A, bend, black, caster, glove, put, stitches
from lib import MATS, OPT, lathe, mat, mesh, noise3, rot, spline, tube

HOLES = ((-0.22, 0.14, 20), (0.16, 0.02, -14), (-0.06, -0.25, 6))          # 국소 x, z, 기울기


def build():
    OPT.update(el=4, az=-16, lens=80, sep=11.5, ground=False, fill=0.95, gamma=1.15, amb=0.55, sky=0.6, shadow=1.3, zj=0.03, crease=0.07)
    R = rot((0, 1, 0), 180 - 9)
    white = mat("Kid", 0.86, 0.75, axis=R @ A(0.12, 0.2, 1))
    ink = black()
    iron = mat("Iron", 0.40, 0.4, 0.7, axis=(0, 1, 0), sep=0.8)
    head = mat("IronHead", 0.62, 0.4, 0.6, axis=(1, 0, 0.4), sep=0.8)
    red = mat("Blood", 0.10, 0.25, red=True, sep=0.7, axis=(0, 0, 1), crease=False)

    def cut(P):
        d = None
        for x, z, a in HOLES:
            c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
            u, v = (P[:, 0] - x) * c + (P[:, 2] - z) * s, -(P[:, 0] - x) * s + (P[:, 2] - z) * c
            u = u + 0.010 * noise3(P * 16, 1, 5)
            g = np.maximum((np.abs(u) / 0.056 + np.abs(v) / 0.115 - 1) * 0.045, P[:, 1] + 0.02)     # 세모날이 낸 마름모 구멍(앞쪽만)
            d = g if d is None else np.minimum(d, g)
        return d

    at = A(0, 0, 0)
    ob = glove(white, seed=3, cut=cut)
    NX = 0.20                                                                       # 못에 걸린 소매 자리(국소 x)

    def shape(V):
        x, y, z = V.T.copy()
        k = np.clip((-0.62 - z) / 0.58, 0, 1) ** 1.5
        peak = np.exp(-((x - NX) / 0.26) ** 2)
        z = z - k * (0.30 * peak - 0.10)                                            # 걸린 자리만 뾰족하게 당겨 올라감
        y = y * (1 - 0.45 * k * peak) + 0.02 * k
        x = NX + (x - NX) * (1 - 0.16 * k)
        return put(R, at)(np.stack([x, y, z], -1))
    bend(ob, shape)
    hit = caster(ob)
    w = put(R, at)
    front = A(0, 1.0, 0)
    # 엄지 뿌리를 도는 솔기, 소매 단의 땀
    sm = spline([(0.40, 0, 0.22), (0.24, 0, 0.16), (0.12, 0, 0.0), (0.10, 0, -0.18), (0.18, 0, -0.36)], 60)
    stitches("Se", hit(w(sm), front, 0.004), ink, r=0.012)
    hem = hit(shape(np.stack([np.linspace(-0.50, 0.50, 80), 0 * np.linspace(0, 1, 80), 0 * np.linspace(0, 1, 80) - 1.06], -1)), front, 0.004)
    stitches("He", hem, ink, r=0.011)
    # 구멍 속 먹 + 핏방울
    for k, (x, z, a) in enumerate(HOLES):
        c = w(A(x, 0.02, z))
        mesh("Dark%d" % k, [c + v for v in (A(-0.10, 0, -0.14), A(0.10, 0, -0.14), A(0.10, 0, 0.14), A(-0.10, 0, 0.14))], [(0, 1, 2, 3)], ink, smooth=False)
        s = w(A(x, 0, z + 0.085))
        ln = (0.15, 0.20, 0.13)[k]
        p = hit(np.array([s + A(0.0, 0, -ln * u) for u in np.linspace(0, 1, 14)]), front, 0.016)
        tube("Run%d" % k, p, np.linspace(0.020, 0.026, len(p)), red, n=12)
        h = np.linspace(0, 1, 36)
        e = p[-1] + A(0, -0.05, 0.05)
        tube("Drop%d" % k, e + np.stack([0 * h, 0 * h, -0.25 * h], -1), np.interp(h, [0, 0.3, 0.58, 0.8, 0.93, 1], [0.016, 0.034, 0.066, 0.076, 0.055, 0.012]), red, n=28)
    # 벽과 못(네모 몸통, 망치 자국 난 납작 머리)
    nz = shape(A(NX, 0.0, -1.2)[None])[0]
    q = A(nz[0], 0, nz[2] - 0.055)
    d = A(-0.10, -1.0, 0.20) / np.linalg.norm(A(-0.10, -1.0, 0.20))
    tube("Shank", np.array([q - d * 0.42, q, q + d * 0.36]), [0.060, 0.055, 0.050], iron, n=4)
    z = d
    x = np.cross(A(0, 0, 1.0), z)
    x /= np.linalg.norm(x)
    B = np.stack([x, np.cross(z, x), z], 1)
    lathe("Head", [(0.05, 0.33), (0.135, 0.345), (0.150, 0.375), (0.125, 0.415), (0.06, 0.440), (0.001, 0.446)], head, n=7, at=q, R=B, smooth=False)
    g = mat("Ground", 0.9, 0.9, axis=(1, 0, 0.6))
    MATS[-1]["ground"] = True
    o = mesh("Ground", [(-9, 0.36, -9), (9, 0.36, -9), (9, 0.36, 9), (-9, 0.36, 9)], [(0, 1, 2, 3)], g, smooth=False)
    o.pass_index = 30000
