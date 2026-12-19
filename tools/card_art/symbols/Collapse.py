# -*- coding: utf-8 -*-
"""붕괴 — 껍질이 갈라져 가운데 한 점으로 무너져 드는 행성"""
import numpy as np
from gear import A, black, compact, px, shot, stroke
from lib import OPT, RH, RW, fbm3, grid, grid_faces, mat, mesh, rot, sstep, unit


def build():
    OPT.update(el=10, az=0, lens=80, sep=11.5, ground=False, fill=0.95, gamma=1.1, sky=0.7, amb=0.45, sun=3.2, zj=0.03, violet=True, crease=0.12)
    sea = mat("Sea", 0.86, 0.8, axis=unit([0.35, 0.1, 1]), sep=1.0)
    land = mat("Land", 0.46, 0.9, axis=unit([0.35, 0.1, 1]), sep=0.95)
    wall = mat("Wall", 0.42, 0.9, axis=unit([0.2, 1, 0.3]), sep=0.9)
    void = black("Void", 1.0)
    hole = unit(A(0.10, -1.0, 0.06))                                      # 무너지는 자리(보는 쪽, 조금 오른위)

    # 겉껍질 판: 둥글게 퍼뜨린 씨를 몇 번 고르게 다듬은 보로노이
    rng = np.random.default_rng(9)
    n = 58
    g = np.arange(n) + 0.5
    ph, th = np.arccos(1 - 2 * g / n), np.pi * (1 + 5 ** 0.5) * g
    C = unit(np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], -1) + rng.normal(0, 0.10, (n, 3)))
    nv, nu = 560, 1120
    v, u = np.linspace(0.002, np.pi - 0.002, nv)[:, None], np.linspace(0, 2 * np.pi, nu, endpoint=False)[None]
    D = np.stack([np.sin(v) * np.cos(u), np.sin(v) * np.sin(u), np.cos(v) + 0 * u], -1)
    W = D + 0.045 * np.stack([fbm3(D, 3.2, s, 4) for s in (1, 2, 3)], -1)                  # 가장자리가 들쭉날쭉하게
    dot = unit(W.reshape(-1, 3)) @ C.T
    o = np.argsort(-dot, 1)[:, :2]
    d1, d2 = (np.arccos(np.clip(np.take_along_axis(dot, o[:, k:k + 1], 1)[:, 0], -1, 1)) for k in (0, 1))
    cid, gap = o[:, 0], d2 - d1
    # 땅 모양: 산맥과 골, 얕은 구덩이 몇
    Q = D.reshape(-1, 3)
    # 뭍과 바다: 뭍은 한 턱 솟아 해안선이 먹선으로 잡힌다
    cont = fbm3(Q + A(0.4, 0.0, 0.2), 1.45, 24, 4)
    ld = sstep(0.015, 0.045, cont)
    h = 0.026 * ld + 0.014 * ld * fbm3(Q, 4.0, 11, 4)
    V0 = Q * (1 + h)[:, None]
    F = grid_faces(nv, nu, True)
    ang = np.degrees(np.arccos(np.clip(C @ hole, -1, 1)))
    for i in range(n):
        a = ang[i]
        near = 1 - sstep(34, 66, a)                                        # 1 = 빨려드는 한가운데, 0 = 성한 겉
        ok = (cid == i) & (gap > 0.012 + 0.040 * near)
        Fi = F[ok[F].all(1)][:, ::-1]                                       # 면이 바깥을 보게
        V, G = compact(V0, Fi)
        if not len(G):
            continue
        c = C[i]
        t = unit(hole - c * (hole @ c))
        k = np.cross(c, t)
        fall = a < 38
        r, sc = (np.interp(a, [0, 38], [0.34, 0.80]), np.interp(a, [0, 38], [0.34, 0.62])) if fall else (1 - 0.10 * near, 1 - 0.06 * near)
        tw = (rng.uniform(-38, 38), rng.uniform(-50, 50)) if fall else (-26 * near, 0)       # 떨어지는 조각은 제멋대로, 가장자리는 안으로 꺾인다
        V = (V - c) @ (rot(c, tw[1]) @ rot(k, tw[0])).T * sc + c * r
        ob = mesh("Plate%d" % i, V, G, sea, solid=0.10 * sc)
        for q in (land, void, void, wall, wall):
            ob.data.materials.append(q)
        ob.data.polygons.foreach_set("material_index", (ld[Fi].mean(1) > 0.5).astype(np.int32))
        m = ob.modifiers["S"]
        m.material_offset, m.material_offset_rim = 2, 4
    # 속은 텅 빈 어둠(뒤쪽 반만 있는 먹 사발)
    B0 = D[::6, ::6]
    grid("Deep", B0 * 0.86, void, cu=True, keep=B0 @ hole < 0.55)
    f = shot()
    # 한가운데의 점: 조각들을 끌어당기는 빛. 어두운 속을 가르는 흰 살, 점 둘레만 보라
    c = px(A(0, 0, 0) + hole * 0.15)[0]
    y, x = np.mgrid[0:RH, 0:RW].astype(np.float64)
    r = np.hypot(x - c[0], y - c[1])
    L = np.zeros((RH, RW))
    rg = np.random.default_rng(2)
    for k in range(34):
        a = k * 360 / 34 + rg.uniform(-3, 3)
        d = A(np.cos(np.radians(a)), np.sin(np.radians(a)))
        stroke(L, [c + d * 44, c + d * rg.uniform(100, 130), c + d * (170 + 110 * rg.random())], [8, 6, 0.8])
    dark = f["ma"] == 4
    L *= dark
    B = (r < 47) & (r > 33)
    f["black"] = B.astype(np.float64)
    f["white"] = np.maximum(L, ((r <= 33) | ((r >= 47) & (r < 56)))).astype(np.float64)
    f["accent"] = ((r > 30) & (r < 50)).astype(np.float64)
    return f
