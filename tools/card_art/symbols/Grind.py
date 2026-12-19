# -*- coding: utf-8 -*-
"""다지기 — 약초가 담긴 막자사발과 막자"""
import numpy as np
from carve import A, ink_mat
from lib import OPT, ball, fbm3, grid, mat, noise3, rot, spline, sstep, tube, unit


def leaf(name, pts, w, m, face=(0, -1, 0.4), curl=0.25, notch=0.0, seed=0):
    """잎 하나: 가운뎃줄 pts, 반폭 w, face 앞면이 보는 쪽. 잎맥 따라 빗금이 비스듬히"""
    n = 110
    c = spline(pts, n)
    s = np.linspace(0, 1, n)[:, None]
    T = unit(np.gradient(c, axis=0))
    S = unit(np.cross(T, face))
    N = np.cross(S, T)
    ww = w * np.sin(np.pi * s ** 0.75) ** 0.85 * (1 - 0.25 * s) + 0.004
    t = np.linspace(-1, 1, 61)[None]
    ww = ww * (1 + notch * (np.abs((s * 9 - np.abs(t) * 0.9) % 1 - 0.5) - 0.25) * np.abs(t))            # 톱니
    vein = np.abs(((s * 8 - np.abs(t) * 1.2) % 1) - 0.5)
    h = curl * ww * np.abs(t) ** 1.5 - 0.035 * np.exp(-(t / 0.07) ** 2) - 0.030 * w * 4 * sstep(0.10, 0.0, vein) * (np.abs(t) > 0.06) + 0.03 * noise3(np.stack([s * 4 + 0 * t, t * 1.5 + 0 * s, 0 * s * t + seed], -1), 1, 3)
    P = c[:, None] + (t * ww)[..., None] * S[:, None] + h[..., None] * N[:, None]
    hd = T[:, None] * 0.75 + np.sign(t)[..., None] * S[:, None] * 0.65
    grid(name, P, m, hd=None, solid=0.012)
    ob = __import__("bpy").data.objects[name]
    a = ob.data.attributes.new("hd", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", unit(hd).reshape(-1, 3).astype(np.float32).ravel())


def build():
    OPT.update(el=23, az=0, lens=75, sep=11.5, fill=0.97, gamma=1.0, sky=0.75, amb=0.42, crease=0.12)
    stone = mat("Stone", 0.72, 0.8, hd=True)
    inner = mat("Inner", 0.50, 0.9, hd=True)
    pest = mat("Pestle", 0.82, 0.6, hd=True, sep=0.95)
    green = mat("Leaf", 0.52, 0.7, hd=True, sep=0.85, crease=False)
    dark = mat("LeafD", 0.30, 0.8, hd=True, sep=0.85, crease=False)
    stem = mat("Stem", 0.55, 0.7, hd=True, sep=0.8)
    berry = mat("Berry", 0.16, 0.25, red=True, sep=0.7)
    black = ink_mat()

    # 사발: 두꺼운 벽, 굽, 허리띠 둘, 앞 왼쪽으로 빠진 귀때(붓는 주둥이)
    prof = [(0.02, 0.0), (0.98, 0.0), (1.06, 0.05), (1.05, 0.16), (0.90, 0.27), (0.84, 0.36), (0.93, 0.46), (1.24, 0.72), (1.45, 1.10), (1.53, 1.48), (1.55, 1.62), (1.64, 1.66), (1.66, 1.80),
            (1.58, 1.86), (1.57, 1.98), (1.70, 2.05), (1.73, 2.16), (1.66, 2.24), (1.50, 2.25), (1.40, 2.19), (1.34, 2.02), (1.26, 1.60), (1.05, 1.12), (0.65, 0.78), (0.02, 0.68)]
    p = np.asarray(prof)
    seg = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    u = np.linspace(0, seg[-1], 420)
    q = np.stack([np.interp(u, seg, p[:, k]) for k in (0, 1)], -1)
    for _ in range(10):
        q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    a = np.linspace(0, 2 * np.pi, 400, endpoint=False)[None]
    r, z = q[:, :1], q[:, 1:]
    lip = sstep(1.75, 2.2, z) * np.exp(-((a - np.radians(212)) / 0.20) ** 2)                          # 귀때
    r = r + 0.30 * lip
    z = z - 0.10 * lip + 0 * a
    P = np.stack([r * np.cos(a), r * np.sin(a), z], -1)
    P = P + 0.020 * fbm3(P, 2.4, 4, 3)[..., None] * A(1, 1, 0.3)                                         # 손으로 쪼아 낸 겉
    k = int(np.argmax(q[:, 1]))
    grid("Bowl", P[:k + 6], stone, cu=True, hd="u")
    grid("BowlIn", P[k + 5:], inner, cu=True, hd="u")
    for j in range(22):                                                                                  # 허리띠 위 새김(세로 홈)
        w = 2 * np.pi * (j + 0.5) / 22
        tube("Gr%d" % j, np.array([(1.00 * np.cos(w), 1.00 * np.sin(w), 0.50), (1.30 * np.cos(w), 1.30 * np.sin(w), 0.76), (1.49 * np.cos(w), 1.49 * np.sin(w), 1.12), (1.565 * np.cos(w), 1.565 * np.sin(w), 1.50)]),
             [0.012, 0.030, 0.034, 0.012], stone, n=8)
    # 다져진 약초 바닥
    rr = np.linspace(0.001, 1.34, 120)[:, None]
    th = np.linspace(0, 2 * np.pi, 200, endpoint=False)[None]
    X, Y = rr * np.cos(th), rr * np.sin(th)
    H = 1.82 + 0.16 * fbm3(np.stack([X, Y, 0 * X], -1), 2.4, 3, 3) + 0.10 * (1 - rr)
    grid("Mash", np.stack([X, Y, H], -1), dark, cu=True, hd="u")

    # 막자: 오른쪽 위로 비스듬히. 아래는 둥근 머리, 위는 손잡이 매듭
    d = unit([0.60, -0.10, 1.0])
    b = A(0.05, -0.20, 1.45)
    v = np.linspace(0, 3.15, 160)
    rp = np.interp(v, [0, 0.10, 0.35, 0.75, 1.1, 1.7, 2.35, 2.55, 2.75, 2.98, 3.10, 3.15], [0.12, 0.30, 0.43, 0.40, 0.27, 0.21, 0.20, 0.23, 0.31, 0.30, 0.18, 0.03])
    for _ in range(4):
        rp[1:-1] = (rp[:-2] + 2 * rp[1:-1] + rp[2:]) / 4
    tube("Pestle", b + np.outer(v, d), rp, pest, n=80)

    # 약초: 사발 둘레에서 삐져나온 잎(손 좌표)
    L = [([(-0.55, 0.45, 1.85), (-0.95, 0.40, 2.75), (-1.15, 0.30, 3.45), (-1.05, 0.10, 4.05)], 0.34, (0.2, -1, 0.1), green),
         ([(-0.25, 0.60, 1.9), (-0.30, 0.62, 2.9), (-0.10, 0.55, 3.7), (0.10, 0.45, 4.25)], 0.33, (-0.15, -1, 0.15), green),
         ([(-0.75, 0.0, 1.85), (-1.35, -0.10, 2.65), (-1.95, -0.25, 3.05), (-2.45, -0.40, 2.95)], 0.31, (0.1, -0.8, 0.9), green),
         ([(-0.75, -0.65, 1.9), (-1.10, -1.15, 2.42), (-1.40, -1.60, 2.35), (-1.62, -1.85, 1.85)], 0.28, (-0.2, -0.6, 1), green),
         ([(0.55, 0.70, 1.9), (0.95, 0.80, 2.6), (1.55, 0.75, 3.05), (2.15, 0.60, 3.0)], 0.28, (-0.1, -0.8, 0.7), dark),
         ([(0.85, -0.55, 1.95), (1.25, -0.95, 2.45), (1.70, -1.30, 2.35), (1.95, -1.50, 1.85)], 0.27, (0.2, -0.6, 1), green),
         ([(0.10, -0.95, 1.95), (0.15, -1.45, 2.42), (0.22, -1.85, 2.30), (0.25, -2.02, 1.75)], 0.25, (0, -0.7, 0.8), green)]
    for k, (pts, w, f, m) in enumerate(L):
        leaf("Leaf%d" % k, pts, w, m, f, notch=0.55, seed=k)
    # 붉은 열매 한 송이(한 곳만)
    tube("Sprig", spline([(-0.45, -0.75, 1.95), (-0.55, -1.15, 2.50), (-0.52, -1.45, 2.62)], 30), 0.030, stem, n=10)
    for k, (x, y, zc, rb) in enumerate(((-0.52, -1.58, 2.50, 0.165), (-0.27, -1.48, 2.60, 0.150), (-0.42, -1.45, 2.80, 0.140))):
        ball("Berry%d" % k, (x, y, zc), rb, berry, 24)
        tube("Bs%d" % k, np.array([(x, y, zc + rb * 0.8), (x * 0.5 - 0.27, -1.40, 2.66)]), 0.018, stem, n=8)
    # 바닥에 떨어진 잎 하나와 열매 꼭지
    leaf("Fallen", [(1.55, -1.45, 0.05), (2.00, -1.60, 0.16), (2.45, -1.55, 0.18), (2.80, -1.40, 0.05)], 0.26, green, (0, -0.3, 1), notch=0.55, seed=12)
    leaf("Fallen2", [(-2.55, -0.95, 0.05), (-2.20, -1.20, 0.14), (-1.80, -1.32, 0.13), (-1.50, -1.30, 0.05)], 0.22, green, (0, -0.3, 1), notch=0.55, seed=14)
