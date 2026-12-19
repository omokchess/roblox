# -*- coding: utf-8 -*-
"""집중 베기 — 물결 하나 없는 찻잔 위, 공중에서 반으로 잘린 찻잎(잔물에 그대로 비친다)"""
import numpy as np
from bloom import A, sheet
from lib import OPT, grid, grid_faces, lathe, mat, mesh, noise3, rot, spline, sstep, tube, unit


def build():
    OPT.update(el=27, az=0, lens=80, sep=11.5, fill=0.96, gamma=1.0, sky=0.75, amb=0.45, zj=0.02, crease=0.14, shadow=1.2)
    clay = mat("Clay", 0.62, 0.55, hd=True)
    glaze = mat("Glaze", 0.20, 0.25, 0.3, hd=True, sep=0.9, crease=False)
    tea = mat("Tea", 0.10, 0.6, axis=(0, 1, 0.0), sep=0.85, crease=False)
    mirror = mat("Mirror", 1.0, 0.9, hatch=False, line=0.35, crease=False)
    leaf = mat("Leaf", 0.50, 0.6, hd=True, sep=0.85, crease=False)
    vein = mat("Vein", 0.95, 0.8, hatch=False, line=0.5)
    red = mat("Lacquer", 0.36, 0.5, hd=True, red=True, sep=0.85, crease=False)

    # 다완: 손으로 빚어 조금 일그러진 사발, 물레 자국, 위쪽만 검은 유약이 흘러내림
    a = np.linspace(0, 2 * np.pi, 300, endpoint=False)[None]
    prof = spline([(0.62, 0.0, 0), (0.66, 0.02, 0), (0.66, 0.20, 0), (0.74, 0.27, 0), (1.22, 0.46, 0), (1.62, 0.86, 0), (1.80, 1.36, 0), (1.82, 1.80, 0), (1.84, 1.98, 0), (1.80, 2.05, 0), (1.73, 1.98, 0), (1.70, 1.72, 0), (1.66, 1.5, 0)], 300)
    s = np.linspace(0, 1, 300)[:, None]
    body = sstep(0.18, 0.4, s)
    wob = 1 + (0.012 * np.sin(2 * a + 0.5) + 0.010 * np.sin(3 * a)) * body
    r = prof[:, :1] * wob + 0.018 * np.sin(prof[:, 1:2] * 26 + 1.2 * np.sin(a)) * body * (s < 0.72)
    z = prof[:, 1:2] + 0.03 * np.sin(2 * a + 1) * sstep(0.5, 0.7, s)
    drip = 1.12 + 0.30 * noise3(np.stack([np.cos(a) * 2.6, np.sin(a) * 2.6, 0 * a], -1), 1, 12) + 0.10 * noise3(np.stack([np.cos(a) * 7, np.sin(a) * 7, 0 * a], -1), 1, 14)
    P = np.stack([r * np.cos(a), r * np.sin(a), z + 0 * a], -1)
    ob = grid("Bowl", P, clay, cu=True, hd="u")
    F = grid_faces(300, 300, True)
    ob.data.materials.append(glaze)
    ob.data.materials.append(red)
    band = ((z > 1.62) & (z < 1.80) & (s < 0.64)) + 0 * a > 0
    ob.data.polygons.foreach_set("material_index", np.where(band.ravel()[F].sum(1) >= 2, 2, ((z + 0 * a > drip).ravel()[F].sum(1) >= 2)).astype(np.int32))
    ZT = 1.74
    lathe("Tea", [(0.001, ZT), (0.9, ZT), (1.69, ZT)], tea, n=120)

    # 찻잎: 톱니 가장자리, 가운데맥과 옆맥. 오른쪽 위로 기운 칼금에 둘로 나뉘어 조금 어긋난다
    wd = [0.03, 0.30, 0.56, 0.64, 0.56, 0.34, 0.01]
    line = [(-1.62, -0.35, 3.10), (-0.85, -0.40, 3.46), (0.0, -0.45, 3.62), (0.85, -0.40, 3.58), (1.66, -0.35, 3.34)]
    up = unit([0.0, -0.80, 0.62])
    L = 3.45
    k = 0.62                                                                          # 칼금 기울기(잎 안에서)
    g = lambda u, v: (u - 0.50) * L - k * v
    mv = {1: A(0.24, 0, 0.20), -1: A(-0.20, 0, -0.16)}
    ns, nt = 420, 121
    piv = A(0, -0.45, 3.62)
    for sg, nm in ((1, "R"), (-1, "L")):
        R = rot((0, 1, 0), -7 * sg)
        mv_ = lambda P, R=R, sg=sg: (P - piv) @ R.T + piv + mv[sg]
        sheet("Leaf" + nm, line, up, wd, leaf, cup=0.28, vein=52, ridge=0.012, saw=0.085, nsaw=34, ns=ns, nt=nt, solid=0.03, keep=lambda u, v, sg=sg: sg * g(u, v) > 0, after=mv_)
        # 맥(밝은 줄)과 칼금 가장자리(흰 속살)
        c = spline(line, ns)
        T = unit(np.gradient(c, axis=0))
        S = unit(np.cross(T, np.broadcast_to(up, T.shape)))
        N = np.cross(S, T)
        uu = np.linspace(0, 1, ns)
        w = np.interp(uu, np.linspace(0, 1, 7), wd)

        def at(u, v):
            i = np.clip((np.asarray(u) * (ns - 1)).astype(int), 0, ns - 1)
            v = np.asarray(v, np.float64)
            h = 0.28 * v ** 2 / np.maximum(w[i], 0.02) + 0.028
            return mv_(c[i] + v[:, None] * S[i] + h[:, None] * N[i])
        ok = uu[sg * g(uu, 0 * uu) > 0.02]
        tube("Mid" + nm, at(ok, 0 * ok), np.interp(ok, [0, 0.5, 1], [0.030, 0.024, 0.008]), vein, n=8)
        for j in range(8):
            for q in (1, -1):
                u0 = 0.13 + j * 0.095
                t = np.linspace(0, 1, 30)
                ue = u0 + 0.10 * t + 0.02 * t ** 2
                v = q * t * 0.86 * np.interp(ue, uu, w)
                m_ = sg * g(ue, v) > 0.03
                if m_.sum() > 5:
                    tube("V%s%d%d" % (nm, j, q), at(ue[m_], v[m_]), np.linspace(0.013, 0.005, m_.sum()), vein, n=6)
        v = np.linspace(-0.615, 0.615, 40)
        tube("Cut" + nm, at(0.50 + k * v / L, v), 0.034, vein, n=8)
        # 잔물에 비친 그림자(흔들림 없이 또렷한 두 조각)
        th = np.linspace(0, 1, 120)
        wv = spline(np.stack([np.linspace(0, 1, 7), wd, 0 * np.array(wd)], -1), 120)[:, 1]
        top, bot = [], []
        for u_, w_ in zip(th, wv):
            for side, out in ((1, top), (-1, bot)):
                v_ = side * w_
                # 칼금 안쪽으로 자르기
                if sg * g(u_, v_) > 0.0:
                    out.append((u_, v_))
        cut = [(0.50 + k * v_ / L, v_) for v_ in (np.linspace(-0.63, 0.63, 12) if sg > 0 else np.linspace(0.63, -0.63, 12))]
        poly = (top + bot[::-1] + cut) if sg > 0 else (bot[::-1] + top + cut)
        xy = np.array([((u_ - 0.5) * L * 0.64 + mv[sg][0] * 0.8, 0.22 - v_ * 0.72 - 0.10 * ((u_ - 0.5) * 2) ** 2 - mv[sg][2] * 0.3) for u_, v_ in poly])
        mesh("Ref" + nm, np.column_stack([xy, np.full(len(xy), ZT + 0.004)]), [tuple(range(len(xy)))], mirror, smooth=False)
