# -*- coding: utf-8 -*-
"""
hq_Claymore — 전쟁광 '질서' 의 츠바이핸더 2판(2026-12-24, Id 는 Claymore 그대로).
  사용자: "버스터소드 비슷한 느낌을 내면서, 몰락한 왕의 검이랑 비슷한 형태로" → 구조만 따온다(색·문양·깨진 자리는 우리 것):
    자루끝 도끼날 — **감은 아래 자루(왼손)** — 큰 십자 날밑 — **감은 짧은 손잡이(오른손)** — 작은 날밑(가시 갈고리) — 뿌리가 넓다가 한 단 좁아지는 긴 양날.
    사용자: "큰 손잡이랑 날 사이의 작은 손잡이를 잡아야 하니까 알아둬" → 오른손은 큰 십자와 날 사이.
    사용자: "중앙부분 손잡이가 너무 긴데, 1/2정도만 떼어다가 아래쪽 손잡이에 붙이자" · "위쪽을 오른손으로, 아래쪽을 왼손으로" → 십자를 0.55 올려 가운데를 반으로, 그만큼 아래 자루를 늘리고 끈을 감아 왼손 자리로.
  버스터(hq_Bloodsword)와 짝: 검은 쇠 · 이 빠진 간 날 · 새긴 룬과 홈 바닥의 빛 · 마름모 끈 감기 · 날밑 가운데 보석. 저쪽이 핏빛이면 이쪽은 서리빛.
  치수(모션이 이 숫자로 만들어진다 — tools/combat/design/war_poses.py SWORDS): 자루끝 y -2.25 · 큰 십자 y -0.67, z ±1.13 · 위 손잡이 -0.27 ~ 0.28(오른손 0) · 아래 자루 -1.07 ~ -1.85(왼손 -1.4)
    · 작은 날밑 y 0.55, z ±0.7 · 날 0.5 ~ 6.1(반폭 0.40 → y 2.6 에서 0.30).
  판은 모두 z-y 평면의 2D 윤곽(손 조절점) → 제약 들로네 → 점마다 반두께(plate). 날 넓이 = Z, 앞날 -Z(양날), 두께 = X.
묶음: ClayIron(검은 쇠) · ClayBlade(날 몸) · ClayEdge(간 날) · ClayLeather(검은 가죽) · ClayCord(바랜 푸른 끈) · ClayRune(서리빛 — Neon)
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

from hq_Bloodsword import capsule
from hq_Scythe import curve, inside, left_normals, nearest, poly, skin

A = np.array

# ═════════════════════════════ 날 (z = 반폭, y) ═════════════════════════════
SIDE = [[(0.20, 0.5), (0.235, 0.63), (0.33, 0.77), (0.475, 0.85)], [(0.475, 0.85), (0.415, 0.97), (0.395, 1.15), (0.39, 1.8), (0.4, 2.3), (0.44, 2.52)],
        [(0.44, 2.52), (0.345, 2.6), (0.312, 2.72)], [(0.312, 2.72), (0.304, 3.7), (0.284, 4.9), (0.24, 5.42), (0.138, 5.84), (0.0, 6.1)]]
# 이 빠진 자리: (쪽, y, [(날을 따라 어긋남, 깊이)]) — 손으로 고른 깨진 꼴. 앞날이 더 상했다
CHIPS = [(-1, 1.42, [(-0.09, 0), (-0.04, 0.05), (0.01, 0.085), (0.05, 0.03), (0.08, 0)]), (-1, 2.06, [(-0.05, 0), (0.0, 0.045), (0.04, 0)]),
         (-1, 3.5, [(-0.11, 0), (-0.06, 0.055), (-0.02, 0.09), (0.03, 0.06), (0.09, 0)]), (-1, 3.78, [(-0.04, 0), (0.0, 0.035), (0.03, 0)]),
         (-1, 5.06, [(-0.06, 0), (0.0, 0.055), (0.05, 0)]), (1, 1.7, [(-0.05, 0), (0.01, 0.05), (0.05, 0)]),
         (1, 3.16, [(-0.05, 0), (0.0, 0.04), (0.03, 0)]), (1, 4.72, [(-0.1, 0), (-0.05, 0.05), (0.0, 0.075), (0.07, 0)])]
# 룬(버스터의 ᛉᛏᚦ 와 다른 셋): ᛟ 물려받은 땅 · ᛞ 낮 · ᛃ 한 해 — (y, 획들), 반높이 0.17
GLYPHS = [(1.24, [[(-0.8, -1), (0.62, 0.36), (0, 1), (-0.62, 0.36), (0.8, -1)]]),
          (1.76, [[(-0.75, -0.9), (-0.75, 0.9), (0.75, -0.9), (0.75, 0.9), (-0.75, -0.9)]]),
          (2.24, [[(-0.1, 0.95), (-0.72, 0.3), (-0.1, -0.35)], [(0.1, 0.35), (0.72, -0.3), (0.1, -0.95)]])]
# ═════════════════════════════ 장식 (u = 바깥쪽, v = 가로) ═════════════════════════════
AXE = [[(-0.34, 0.052), (-0.2, 0.06), (-0.1, 0.1), (-0.05, 0.18), (-0.085, 0.31)], [(-0.085, 0.31), (0.02, 0.25), (0.09, 0.14), (0.125, 0.0)]]    # 도끼날 끝(반쪽) — 턱이 자루 쪽으로 굽는다
ARM = [[(0.05, 0.12), (0.24, 0.1), (0.34, 0.125), (0.4, 0.235)], [(0.4, 0.235), (0.445, 0.115), (0.52, 0.07), (0.84, 0.058)],                    # 날밑 팔 윗줄(가시 하나)
       [(0.84, -0.058), (0.68, -0.062), (0.6, -0.085), (0.54, -0.17)], [(0.54, -0.17), (0.49, -0.09), (0.36, -0.085), (0.05, -0.12)]]            # 아랫줄(어긋난 가시)
HOOK = [[(0.02, 0.12), (0.2, 0.1), (0.36, 0.115), (0.5, 0.2), (0.6, 0.37)], [(0.6, 0.37), (0.635, 0.2), (0.6, 0.04), (0.625, -0.1), (0.7, -0.24)],  # 작은 날밑: 위아래로 벌어진 가시 갈고리
        [(0.7, -0.24), (0.55, -0.2), (0.42, -0.09), (0.2, -0.085), (0.02, -0.11)]]


def chain(parts):
    out = [curve(p) for p in parts]
    return np.concatenate([out[0]] + [p[1:] for p in out[1:]])


def plate(H, name, loop, t, bevel, thin, mats, cuts=(), step=0.085):
    """2D 윤곽(z, y) → 두께 있는 판. t = 반두께(수 또는 f(점들)), bevel = 가장자리를 간 폭, thin = 날 끝 반두께,
    mats = (몸, 간 띠, 빛), cuts = [(꺾은 선, 바닥 반폭, 벽 폭, 깊이, 빛나는가)]"""
    loop = np.asarray(loop, float)
    if np.linalg.norm(loop[0] - loop[-1]) < 1e-6:
        loop = loop[:-1]
    nxt = np.roll(loop, -1, 0)
    if (loop[:, 0] * nxt[:, 1] - nxt[:, 0] * loop[:, 1]).sum() < 0:
        loop = loop[::-1]
        nxt = np.roll(loop, -1, 0)
    pts, cons = [], []

    def add(P):
        k = len(pts)
        pts.extend(P)
        cons.extend((k + i, k + (i + 1) % len(P)) for i in range(len(P)))
    add(loop)
    q = loop + left_normals(loop) * bevel
    q = q[inside(q, [loop]) & (nearest(q, loop, nxt)[0] > 0.96 * bevel)]
    if len(q) > 3:
        add(q)
    for line, w, s, _d, _g in cuts:
        for r in (w, w + s):
            for c in capsule(np.asarray(line, float), r):
                add(c)
    ca, cb = A(pts)[[a for a, _ in cons]], A(pts)[[b for _, b in cons]]
    lo, hi = loop.min(0), loop.max(0)
    zz, yy = np.meshgrid(np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step))
    zz = zz + (np.arange(zz.shape[0]) % 2)[:, None] * step / 2
    g = np.stack([zz.ravel(), yy.ravel()], 1)
    g = g[inside(g, [loop])]
    pts.extend(g[nearest(g, ca, cb)[0] > step / 3])
    ov, _, of, _, _, _ = delaunay_2d_cdt([Vector((float(a), float(b))) for a, b in pts], cons, [], 0, 1e-6)
    V = A([(v.x, v.y) for v in ov])
    F = A([(f[0], f[i], f[i + 1]) for f in of for i in range(1, len(f) - 1)])
    F = F[inside(V[F].mean(1), [loop])]

    def carve(Q):
        dep, lit = np.zeros(len(Q)), np.zeros(len(Q), bool)
        for line, w, s, d, glow in cuts:
            L = np.asarray(line, float)
            r = nearest(Q, L[:-1], L[1:])[0]
            dep = np.maximum(dep, d * np.clip((w + s - r) / s, 0, 1))
            lit |= glow & (r < w)
        return dep, lit
    full = t(V) if callable(t) else np.full(len(V), float(t))
    half = np.minimum(full - carve(V)[0], thin + (full - thin) * np.clip(nearest(V, loop, nxt)[0] / bevel, 0, 1))
    mid = V[F].mean(1)
    kind = np.where(carve(mid)[1], 2, np.where(nearest(mid, loop, nxt)[0] < bevel * 0.97, 1, 0))
    bm = bmesh.new()
    top = [bm.verts.new(H.R(float(h), float(p[1]), float(p[0]))) for p, h in zip(V, half)]
    bot = [bm.verts.new(H.R(-float(h), float(p[1]), float(p[0]))) for p, h in zip(V, half)]
    count = {}
    for (a, b, c), m in zip(F, kind):
        bm.faces.new((top[a], top[b], top[c])).material_index = m
        bm.faces.new((bot[c], bot[b], bot[a])).material_index = m
        for e in ((a, b), (b, c), (c, a)):
            count.setdefault(tuple(sorted(e)), []).append((e, m))
    for es in count.values():
        if len(es) == 1:
            (a, b), m = es[0]
            bm.faces.new((top[b], top[a], bot[a], bot[b])).material_index = m
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for mi, mat in enumerate(mats):  # 재질 무리마다 따로 잘라 그 사이 모서리가 또렷하다
        b2 = bm.copy()
        bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.material_index != mi], context="FACES")
        if len(b2.faces):
            me = bpy.data.meshes.new(name)
            b2.to_mesh(me)
            ob = bpy.data.objects.new(name, me)
            H.O.scol().objects.link(ob)
            H.O.finish(ob, H.HOST, mat, 0)
        b2.free()
    bm.free()


def side(sg):
    """날 한쪽 선(아래 → 위) + 이 빠진 자리"""
    S = chain(SIDE)
    for s, yc, bite in CHIPS:
        if s != sg:
            continue
        a, b = yc + bite[0][0], yc + bite[-1][0]
        new = [(np.interp(yc + dy, S[:, 1], S[:, 0]) - d, yc + dy) for dy, d in bite]
        S = np.concatenate([S[S[:, 1] < a], A(new), S[S[:, 1] > b]])
    return S * A([sg, 1.0])


def blade(H):
    loop = np.concatenate([side(1), side(-1)[::-1][1:]])
    base = lambda Q: np.interp(Q[:, 1], [0.5, 2.45, 2.8, 5.2, 6.1], [0.105, 0.1, 0.082, 0.066, 0.03])  # noqa: E731
    cuts = [([(a * 0.19, yc + b * 0.17) for a, b in st], 0.02, 0.014, 0.022, True) for yc, g in GLYPHS for st in g]
    cuts += [([(0, 2.74), (0, 5.36)], 0.024, 0.024, 0.032, True)]                                                    # 가운데 홈: 바닥이 빛난다
    cuts += [([(z * 0.105, 2.86), (z * 0.092, 5.1)], 0.008, 0.012, 0.014, False) for z in (1, -1)]                  # 곁 홈 둘
    cuts += [([(z * 0.265, 1.08), (z * 0.262, 2.36)], 0.007, 0.01, 0.014, False) for z in (1, -1)]                    # 넓은 뿌리의 테 선
    plate(H, "Blade", loop, base, 0.088, 0.004, ("ClayBlade", "ClayEdge", "ClayRune"), cuts)


def turned(P, c, d):
    """(u, v) → (z, y): u = 바깥 방향 d, v = 그 왼쪽"""
    d = A(d, float) / np.linalg.norm(d)
    return A(c) + np.asarray(P)[:, :1] * d + np.asarray(P)[:, 1:] * A([-d[1], d[0]])


def axe(H, c, d, k=1.0):
    half = chain(AXE) * k
    loop = turned(np.concatenate([half, (half * A([1, -1]))[::-1][1:]]), c, d)
    arc = curve([(-0.035, 0.15), (0.012, 0.08), (0.03, 0.0), (0.012, -0.08), (-0.035, -0.15)])[::3] * k
    plate(H, "Axe", loop, 0.1, 0.045, 0.006, ("ClayIron", "ClayEdge", "ClayRune"), [(turned(arc, c, d), 0.008, 0.012, 0.022, False)], 0.06)


GY, NY = -0.67, 0.55  # 큰 십자 · 작은 날밑의 y


def guards(H):
    R = H.R
    for sg in (1, -1):
        d = (sg, 0)
        arm = chain(ARM[:2])
        arm = np.concatenate([arm, chain(ARM[2:])]) * A([1, sg])
        # 금 간 자리: 뒤쪽 팔이 한 번 부러졌다 이어졌다 — 틈으로 빛이 샌다
        crack = [([(0.63, 0.05), (0.665, 0.012), (0.64, -0.012), (0.68, -0.055)], 0.007, 0.01, 0.035, True)] if sg > 0 else []
        plate(H, "Arm", turned(arm, (0, GY), d), 0.1, 0.035, 0.05, ("ClayIron", "ClayIron", "ClayRune"), [(turned(l, (0, GY), d), w, s, e, g) for l, w, s, e, g in crack], 0.07)
        axe(H, turned([(1.02, 0)], (0, GY), d)[0], d)
        # 팔과 도끼날을 묶은 쇠 고리
        c = turned([(0.76, 0)], (0, GY), d)[0]
        H.ring("Collar", "ClayIron", 0, 0.122, 0.07, 14, (0, float(c[1]), float(c[0])), (0, 0, sg))
        plate(H, "Hook", turned(chain(HOOK) * A([1, sg]), (0, NY), (sg, 0)), 0.085, 0.045, 0.012, ("ClayIron", "ClayEdge", "ClayRune"), (), 0.06)
    # 가운데 마름모 덩어리(두 겹) + 보석
    dia = lambda a, b: poly([(0, -b), (a * 0.55, -b * 0.42), (a, 0), (a * 0.55, b * 0.42), (0, b), (-a * 0.55, b * 0.42), (-a, 0), (-a * 0.55, -b * 0.42), (0, -b)])  # noqa: E731
    plate(H, "Boss", dia(0.36, 0.4) + A([0, GY]), 0.155, 0.05, 0.09, ("ClayIron", "ClayIron", "ClayRune"), (), 0.07)
    plate(H, "Boss2", dia(0.21, 0.24) + A([0, GY]), 0.19, 0.03, 0.14, ("ClayIron", "ClayEdge", "ClayRune"), (), 0.06)
    plate(H, "Neck", dia(0.25, 0.27) + A([0, NY]), 0.135, 0.045, 0.07, ("ClayIron", "ClayIron", "ClayRune"), (), 0.06)
    for sx in (1, -1):
        H.gem("GuardGem", R(sx * 0.188, GY, 0), 0.066, (sx, 0, 0), "ClayRune", "ClayIron", 14, 8)
        H.lathe("Rivet", "ClayEdge", [(0, -0.012), (0.042, -0.006), (0.034, 0.02), (0, 0.03)], 12, 0, (sx * 0.135, NY, 0), (sx, 0, 0))


def grips(H):
    R = H.R
    # 검은 가죽 심 + 푸른 끈 마름모 감기 + 쇠 띠(버스터와 같은 짜임). 위 = 십자와 날 사이의 짧은 손잡이(오른손), 아래 = 십자 밑의 긴 자루(왼손)
    H.lathe("GripCore", "ClayLeather", [(0, -0.6), (0.112, -0.6), (0.118, -0.05), (0.108, 0.42), (0, 0.42)], 16)
    H.lathe("GripCore", "ClayLeather", [(0, -1.9), (0.1, -1.9), (0.114, -1.72), (0.122, -1.4), (0.114, -1.05), (0.112, -0.9), (0, -0.9)], 16)
    for y0, y1, turns in ((-0.24, 0.25, 4), (-1.8, -1.08, 6)):
        for hand in (1, -1):
            for ph in (0.0, math.pi):
                H.tube("Cord", "ClayCord", [R(0.121 * math.cos(ph + hand * turns * math.pi * u), y0 + (y1 - y0) * u, 0.121 * math.sin(ph + hand * turns * math.pi * u)) for u in np.linspace(0, 1, 10 * turns)], 0.017, 6, 0)
    for y, h in ((-0.27, 0.05), (0.29, 0.06), (-1.05, 0.07), (-1.83, 0.07)):
        H.ring("Band", "ClayIron", y, 0.14, h, 18)
    H.ring("Collar", "ClayIron", -1.95, 0.15, 0.08, 14)
    axe(H, (0, -2.09), (0, -1), 1.3)


def build(H):
    H.piece("Claymore", "Main")
    skin(H, "ClayIron", "Iron", (64, 66, 72), 1.0, 0.42, 0.3)
    skin(H, "ClayBlade", "DarkSteel", (78, 83, 93), 1.0, 0.38, 0.25)
    H.flat("ClayEdge", (206, 211, 218), 0.28, 1.0)
    skin(H, "ClayLeather", "Leather", (44, 44, 50), 0.0, 0.6)
    skin(H, "ClayCord", "Rope", (92, 108, 130), 0.0, 0.8)
    H.flat("ClayRune", (150, 214, 240), 0.4, 0.0, 5.0)
    blade(H)
    guards(H)
    grips(H)
