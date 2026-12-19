# -*- coding: utf-8 -*-
"""결투 신청 — 돌바닥에 내던져진 장갑(손등이 위, 소매 입이 벌어짐), 튀는 먼지"""
import numpy as np
from carve import sdf, smin
from gear import A, back, basis, bend, black, caster, glove, put, px, rays, shot, stitches
from lib import OPT, RH, RW, lathe, mat, noise3, rock, spline, sstep, tube

SPLAY = [[(0.31, 0.0, 0.36), (0.52, 0.10, 0.78), (0.64, -0.05, 1.22)], [(0.11, 0.0, 0.40), (0.18, 0.16, 0.90), (0.21, -0.06, 1.36)],
         [(-0.11, 0.0, 0.40), (-0.20, 0.10, 0.86), (-0.30, -0.06, 1.28)], [(-0.31, 0.0, 0.32), (-0.52, 0.12, 0.66), (-0.72, -0.04, 0.96)]]
THUMB = [(0.24, -0.02, -0.22), (0.56, 0.02, -0.02), (0.74, 0.0, 0.22), (0.80, -0.05, 0.52)]


def build():
    OPT.update(el=50, az=0, lens=65, sep=11.5, fill=0.95, frame=[(-1.95, 0, 0), (1.90, 0, 0), (0, -1.30, 0), (0, 1.45, 0)], gamma=1.15, amb=0.5, sky=0.6, shadow=1.7, zj=0.03, crease=0.07)
    R = basis(A(-0.86, 0.46, 0.0), A(0.46, 0.86, 0.0))
    R = R if R[2, 1] > 0 else basis(A(-0.86, 0.46, 0.0), -A(0.46, 0.86, 0.0))      # 손등(국소 y)이 위로
    white = mat("Kid", 0.86, 0.75, axis=R @ A(0.12, 0.1, 1))
    ink = black()
    horn = mat("Horn", 0.9, 0.4, sep=0.75, axis=R[:, 2])
    red = mat("Ribbon", 0.16, 0.5, red=True, sep=0.75, axis=R[:, 2])
    ob = glove(white, fingers=SPLAY, thumb=THUMB, seed=12, cuff=(0.34, 0.58), deep=0.8)

    def shape(V):
        x, y, z = V.T.copy()
        y = y + 0.13 + 0.13 * np.exp(-((z - 0.20) / 0.45) ** 2) * np.exp(-(x / 0.5) ** 2)          # 손등이 솟고
        k = np.clip((-0.55 - z) / 0.65, 0, 1)
        y = y + 0.20 * k * (1 + 0.5 * np.sign(y - 0.15) * k) + 0.10 * k * noise3(V * 3, 1, 4)        # 소매는 들려 입을 벌림
        x = x + 0.10 * k ** 2
        return put(R, (0, 0, 0.02))(np.stack([x, y, z], -1))
    bend(ob, shape)
    V = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", V)
    lift = V.reshape(-1, 3)[:, 2].min()
    bend(ob, lambda q: q - A(0, 0, lift))
    hit = caster(ob)
    w = lambda q: shape(np.asarray(q, np.float64)) - A(0, 0, lift)
    down = A(0, 0, -1.0)
    # 손등 세 줄(도드라진 바느질), 손가락 옆 솔기, 소매 단
    for k, (x0, x1) in enumerate(((0.21, 0.12), (0.0, 0.0), (-0.21, -0.12))):
        q = np.stack([np.linspace(x0, x1, 40), 0 * np.linspace(0, 1, 40), np.linspace(0.36, -0.22, 40)], -1)
        tube("Pt%d" % k, hit(w(q), down, 0.004), np.interp(np.linspace(0, 1, 40), [0, 0.1, 0.8, 1], [0.008, 0.019, 0.015, 0.004]), ink, n=8)
    hem = hit(w(np.stack([np.linspace(-0.5, 0.5, 80), 0.2 + 0 * np.linspace(0, 1, 80), -1.07 + 0 * np.linspace(0, 1, 80)], -1)), down, 0.004)
    stitches("He", hem, ink, r=0.012)
    for k, p in enumerate(SPLAY):
        p = spline(p, 60)[12:50]
        stitches("Fi%d" % k, hit(w(p + A(-0.055, 0, 0)), down, 0.004), ink, r=0.009, on=0.05, off=0.05)
    # 손목 단추, 소매 끝의 붉은 단
    b = hit(w(A(0.10, 0.2, -0.70)), down, 0.0)[0]
    lathe("Button", [(0.10, -0.02), (0.112, 0.01), (0.10, 0.042), (0.066, 0.05), (0.052, 0.036), (0.001, 0.034)], horn, n=40, at=b, R=basis(A(0.1, -0.25, 1), A(1, 0, 0)))

    trim = hit(w(np.stack([np.linspace(-0.56, 0.56, 90), 0.2 + 0 * np.linspace(0, 1, 90), -1.165 + 0 * np.linspace(0, 1, 90)], -1)), down, 0.0)
    tube("Trim", trim, 0.036, red, n=10)

    # 바닥 판돌의 이음(굵기가 변하는 펜 선)과 잔금. 장갑 밑은 자연히 가려진다
    rng = np.random.default_rng(4)
    for k, p in enumerate(([(-1.70, 0.98), (-0.9, 1.04), (0.2, 0.98), (1.1, 1.06), (1.62, 1.02)], [(-1.62, -0.62), (-0.8, -0.56), (0.3, -0.66), (1.0, -0.58), (1.65, -0.62)],
                           [(-0.62, 1.02), (-0.66, 1.25), (-0.60, 1.42)], [(1.10, 1.04), (1.14, 0.3), (1.08, -0.58)], [(-1.28, 1.0), (-1.32, 0.2), (-1.26, -0.58)],
                           [(-0.42, -0.60), (-0.46, -0.9), (-0.40, -1.22)])):
        c = spline([(a, b, 0) for a, b in p], 70)
        c[:, :2] += 0.03 * noise3(c * 5, 1, k)[:, None] + rng.uniform(-0.01, 0.01, (70, 2))
        fade = np.minimum(1, np.minimum(np.arange(70), np.arange(70)[::-1]) / 12)
        o = tube("Joint%d" % k, c, np.maximum(0.013 * fade * (1 + 0.4 * noise3(c * 4, 1, 30 + k)), 0.001), ink, n=6, flat=0.3)
        o["noframe"] = 1
    # 먼지: 부딪힌 자리에서 낮게 밀려난 뭉게구름 넷(장갑 뒤와 옆), 튀는 모래알
    dust = mat("Dust", 1.0, 1.0, axis=(0.3, 0.2, 1), line=0.55, sep=1.2, glow=0.30, crease=True)
    for k, (x, y, s, a) in enumerate(((-1.30, -0.42, 0.92, 215), (0.10, -0.92, 0.80, 265), (1.36, -0.55, 0.90, 320), (0.95, 1.02, 0.80, 60))):
        d = A(np.cos(np.radians(a)), np.sin(np.radians(a)), 0)
        n = A(-d[1], d[0], 0)
        balls = [(n * t + d * e + A(0, 0, h), r) for t, e, h, r in ((-0.42, 0.02, 0.08, 0.13), (-0.22, 0.10, 0.17, 0.17), (0.04, 0.06, 0.24, 0.21),
                                                                    (0.28, 0.12, 0.15, 0.16), (0.46, 0.00, 0.07, 0.11), (0.10, 0.24, 0.08, 0.13), (-0.14, 0.25, 0.07, 0.11))]

        def f(P, balls=balls):
            q = None
            for c, r in balls:
                e = np.linalg.norm(P - c, axis=-1) - r
                q = e if q is None else smin(q, e, 0.035)
            return np.maximum(q, -P[:, 2])
        sdf("Puff%d" % k, f, A(-0.65, -0.65, -0.05), A(0.65, 0.65, 0.62), 0.014, dust, R=np.eye(3) * s, at=(x, y, 0))
    chip = mat("Chip", 0.8, 0.9, axis=(0.3, 0.4, 1), sep=0.8)
    for k, (x, y, z, r) in enumerate(((-1.58, -0.60, 0.46, 0.060), (-1.15, -0.95, 0.30, 0.048), (-0.45, -1.02, 0.42, 0.055), (0.62, -1.08, 0.40, 0.066),
                                      (1.52, -0.30, 0.62, 0.055), (1.45, 0.62, 0.60, 0.060), (0.30, 1.05, 0.40, 0.050))):
        rock("Chip%d" % k, (x, y, z), r, chip, 60 + k)
    # 내던져진 기세: 닿은 자리에서 사방으로 튄 짧은 획
    f = shot()
    c = px(A(0, 0.05, 0))[0]
    B = np.zeros((RH, RW))
    for a, i, o in ((158, 640, 700), (172, 655, 725), (186, 660, 700), (203, 600, 680), (232, 470, 530), (252, 440, 490), (290, 440, 500), (310, 500, 560), (352, 610, 690), (8, 600, 660), (28, 560, 640), (62, 440, 490), (112, 400, 470), (132, 450, 500)):
        rays(B, c, [(a, i, o)], 0, 8)
    f["black"] = B * back(f)
    return f
