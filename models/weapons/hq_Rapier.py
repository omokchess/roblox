# -*- coding: utf-8 -*-
"""
hq_Rapier — 결투사 스웹트 힐트 레이피어 고급판(2026-12-16, 아트). 옛 build_weapons.rapier() 치수 그대로:
  날 넓이 X · 두께 Z(옛 것과 같은 방향), 리카소 y 0.46~0.78(푸른 강철) · 날 0.78 ~ 끝 4.62(밑동 홈 0.86~1.95)
  날밑 덩어리 y 0.44 · S 로 휜 날밑 ±X(끝 장식 (-0.6, 0.53)·(0.6, 0.35)) · 너클 보우 -Z(가운데 z -0.325, 가운데 매듭)
  · 너클 쪽 스웹트 가지 둘(±X, 보우에 합류) · 리카소 옆 파스 다느 고리 둘(±X) — 컵 가드(동그란 손 보호대)는 없음(2026-10-02 사용자)
  · 손잡이 y -0.33~0.345(진홍 가죽 + 은 철사 띠 나선(민·꼰·민) + 양 끝 금 터크스 헤드) · 골 진 배 모양 폼멜 y -0.335 ~ -0.69(루비 둘).
묶음: RapierSteel(날) · RapierBlued(리카소·홈 상감) · RapierGold(손잡이 쇠붙이) · RapierGrip(진홍 가죽) · RapierWire(은 철사·테) · RapierRuby(루비 — Neon)
"""
import math

import numpy as np
from mathutils import Matrix, Vector

from hq_Scythe import skin, spline


def chamfer(w, t, c):
    """모서리 깎은 네모 단면(w = X 반나비, t = Z 반두께, c = 깎은 몫)."""
    return [(w, 0.0), (w, t - c), (w - c, t), (0.0, t), (-w + c, t), (-w, t - c), (-w, 0.0), (-w, -t + c), (-w + c, -t), (0.0, -t), (w - c, -t), (w, -t + c)]


def fluted(H, name, mat, profile, seg, flutes, depth, base=(0, 0, 0), axis=(0, 1, 0), sub=1):
    """골 진 돌림체: 반지름이 둘레를 따라 flutes 번 오목해진다(depth = 몫). profile = [(반지름, 축 위치)], 반지름 0 끝 = 막음."""
    M = Matrix.Translation(H.R(*base)) @ H.orient(H.R(*axis))
    rows, c0, c1 = [], None, None
    for i, (r, z) in enumerate(profile):
        if r < 1e-6:
            if i == 0:
                c0 = M @ Vector((0, 0, z))
            else:
                c1 = M @ Vector((0, 0, z))
            continue
        row = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            rr = r * (1 - depth * (0.5 - 0.5 * math.cos(flutes * a)))
            row.append(M @ Vector((rr * math.cos(a), rr * math.sin(a), z)))
        rows.append(row)
    return H.mesh(name, mat, rows, True, c0, c1, sub)


def jewel(H, name, c, r, n, gem="RapierRuby", setting="RapierGold"):
    """깎은 보석(8면 둥근 돔) + 금 테 받침(컵) + 발톱 넷. c = 무기 공간 가운데(받침 바닥), n = 보는 쪽."""
    H.lathe(name + "Bezel", setting, [(0.0, -0.012), (r * 1.3, -0.012), (r * 1.4, 0.0), (r * 1.34, r * 0.3), (r * 1.14, r * 0.4),
                                       (r * 1.04, r * 0.22), (0.0, r * 0.22)], 16, 0, c, n)
    H.lathe(name, gem, [(0.0, r * 0.1), (r, r * 0.2), (r * 0.9, r * 0.62), (r * 0.56, r * 0.92), (0.0, r * 1.02)], 8, 0, c, n)
    N = Vector(n).normalized()
    a = N.orthogonal().normalized()
    b = N.cross(a)
    C = Vector(c)
    for k in range(4):
        ang = math.pi / 4 + k * math.pi / 2
        d = a * math.cos(ang) + b * math.sin(ang)
        pts = [C + d * r * 1.22 + N * r * 0.3, C + d * r * 1.08 + N * r * 0.62, C + d * r * 0.8 + N * r * 0.8]
        H.tube(name + "Claw", setting, [H.R(*p) for p in pts], lambda t: r * (0.2 - 0.08 * t), 6, 0)


BY = [0.78, 1.6, 2.6, 3.5, 4.2, 4.5, 4.62]
BW = [0.05, 0.047, 0.042, 0.035, 0.024, 0.012, 0.0015]
BT = [0.026, 0.024, 0.021, 0.018, 0.013, 0.008, 0.0012]


def fuller(y):
    a = min(max((y - 0.86) / 0.1, 0.0), 1.0)
    b = min(max((1.95 - y) / 0.16, 0.0), 1.0)
    return math.sin(a * math.pi / 2) * math.sin(b * math.pi / 2)


def blade(H):
    R = H.R
    ys = H.lin(0.78, 1.0, 6) + H.lin(1.04, 2.0, 14) + H.lin(2.1, 4.5, 18) + [4.56, 4.6]
    body, inlay = [], []
    for y in ys:
        w, t = float(np.interp(y, BY, BW)), float(np.interp(y, BY, BT))
        f = fuller(y)
        d, fw, sw = 0.009 * f, 0.3 * w, 0.48 * w
        top = [(w, 0.0), (0.9 * w, 0.22 * t), (sw, t), (fw * 1.2, t), (fw * 0.6, t - d), (-fw * 0.6, t - d), (-fw * 1.2, t), (-sw, t), (-0.9 * w, 0.22 * t)]
        sec = top + [(-w, 0.0)] + [(a, -b) for a, b in reversed(top[1:])]
        body.append((R(0, y, 0), (1, 0, 0), (0, 0, 1), sec))
        if f > 0.05:
            g, hw = t - d * 0.6, fw * 0.75 * f
            inlay.append((R(0, y, 0), (1, 0, 0), (0, 0, 1), [(hw, g), (0.0, g + 0.001), (-hw, g), (-hw * 1.05, 0.0), (-hw, -g), (0.0, -g - 0.001), (hw, -g), (hw * 1.05, 0.0)]))
    body.append((R(0, 4.62, 0), (1, 0, 0), (0, 0, 1), [(p[0] * 0.02, p[1] * 0.02) for p in sec]))
    H.sweep("Blade", "RapierSteel", body)
    H.sweep("FullerInlay", "RapierBlued", inlay, sub=0)
    # 리카소(모서리 깎은 네모, 푸른 강철) — 날 밑동으로 어깨 지며 넘어간다
    ric = [(R(0, y, 0), (1, 0, 0), (0, 0, 1), chamfer(w, t, 0.012)) for y, w, t in
           ((0.455, 0.05, 0.03), (0.47, 0.058, 0.034), (0.76, 0.054, 0.031), (0.8, 0.05, 0.028), (0.83, 0.044, 0.022))]
    H.sweep("Ricasso", "RapierBlued", ric)
    # 리카소 앞뒤(±Z) 금 상감 띠 둘
    for sz in (1, -1):
        for y in (0.52, 0.71):
            H.box("RicassoBand", "RapierGold", (0, y, sz * 0.033), (0.1, 0.018, 0.006), sub=0)


def quillons(H):
    R = H.R
    ctrl = [(-0.55, 0.52, 0), (-0.44, 0.488, 0), (-0.28, 0.458, 0), (-0.12, 0.444, 0), (0.0, 0.44, 0),
            (0.12, 0.436, 0), (0.28, 0.422, 0), (0.44, 0.392, 0), (0.55, 0.36, 0)]
    path = spline(ctrl, 48)

    def rq(t):
        u = abs(2 * t - 1)                                  # 0 = 가운데, 1 = 끝 — 매끈한 발루스터(가운데 굵고 끝 목으로)
        return 0.034 - 0.016 * u ** 1.4 + 0.004 * math.exp(-((u - 0.55) / 0.18) ** 2)
    H.tube("Quillon", "RapierGold", [R(*p) for p in path], rq, 12, 0)
    # 날밑 목 고리(덩어리 옆) — 은 테
    for i in (13, 34):
        ax = (path[i + 1] - path[i - 1]).normalized()
        H.ring("QuillonCollar", "RapierWire", 0.0, rq(i / 47) + 0.008, 0.02, 14, tuple(path[i]), tuple(ax))
    # 끝 장식(골 진 도토리 — 목 고리 + 알 + 꼭지), 날밑 끝 접선 방향으로
    for a, b in ((path[1], path[0]), (path[-2], path[-1])):
        ax = (b - a).normalized()
        base = b - ax * 0.012
        H.ring("FinialRing", "RapierWire", 0.012, 0.03, 0.018, 14, tuple(base), tuple(ax))
        fluted(H, "Finial", "RapierGold", [(0.0, 0.0), (0.022, 0.0), (0.03, 0.02), (0.05, 0.036), (0.064, 0.062),
                                           (0.066, 0.084), (0.056, 0.108), (0.034, 0.124), (0.0, 0.13)], 24, 8, 0.12, tuple(base), tuple(ax))
        H.lathe("FinialTip", "RapierGold", [(0.0, 0.122), (0.016, 0.124), (0.012, 0.142), (0.0, 0.146)], 10, 1, tuple(base), tuple(ax))
    # 날밑 덩어리(돌린 통 + 구슬 테) + 앞뒤(±Z) 루비
    H.lathe("Block", "RapierGold", [(0.0, 0.38), (0.052, 0.38), (0.064, 0.392), (0.06, 0.408), (0.078, 0.425), (0.08, 0.455),
                                    (0.062, 0.475), (0.064, 0.488), (0.05, 0.498), (0.0, 0.498)], 16, 1)
    for sz in (1, -1):
        jewel(H, "BlockRuby", (0, 0.44, sz * 0.074), 0.026, (0, 0, sz))


def guard(H):
    R = H.R
    # 너클 보우(-Z): 날밑 덩어리 앞 → 폼멜 목, 가운데 매듭
    bow = spline([(0, 0.43, -0.06), (0, 0.37, -0.2), (0, 0.22, -0.3), (0, 0.0, -0.325), (0, -0.22, -0.3), (0, -0.35, -0.2), (0, -0.405, -0.08)], 44)

    def rb(t):
        return 0.023 + 0.004 * math.sin(math.pi * t) + 0.017 * math.exp(-((t - 0.5) / 0.04) ** 2)
    H.tube("Bow", "RapierGold", [R(*p) for p in bow], rb, 12, 0)
    for t in (0.41, 0.59):
        i = int(t * 43)
        ax = (bow[i + 1] - bow[i - 1]).normalized()
        H.ring("BowRing", "RapierWire", 0.0, rb(t) + 0.008, 0.016, 14, tuple(bow[i]), tuple(ax))
    # 스웹트 가지 둘(±X): 날밑 덩어리 옆 → 바깥으로 부풀어 → 보우 아래쪽에 합류
    for sx in (1, -1):
        sw = spline([(sx * 0.05, 0.43, -0.03), (sx * 0.15, 0.34, -0.11), (sx * 0.19, 0.19, -0.21), (sx * 0.155, 0.02, -0.285),
                     (sx * 0.07, -0.12, -0.315), (sx * 0.0, -0.19, -0.31)], 30)
        H.tube("Sweep", "RapierGold", [R(*p) for p in sw], lambda t: 0.016 - 0.003 * t, 12, 0)
        p = sw[13]
        H.lathe("SweepKnob", "RapierGold", [(0.0, -0.024), (0.018, -0.02), (0.026, 0.0), (0.018, 0.02), (0.0, 0.024)], 10, 1, tuple(p),
                tuple((sw[14] - sw[12]).normalized()))
    # 파스 다느(리카소 옆 ±X 작은 물방울 고리): 날밑 덩어리에서 솟아 리카소 어깨로
    for sx in (1, -1):
        pa = spline([(sx * 0.05, 0.47, 0), (sx * 0.1, 0.52, 0), (sx * 0.118, 0.6, 0), (sx * 0.095, 0.655, 0), (sx * 0.058, 0.68, 0)], 18)
        H.tube("PasDane", "RapierGold", [R(*p) for p in pa], 0.0145, 12, 0)


def grip(H):
    R = H.R
    GY = [-0.33, -0.22, 0.0, 0.22, 0.345]
    GR = [0.062, 0.078, 0.086, 0.078, 0.062]
    H.lathe("Grip", "RapierGrip", [(0.0, -0.335)] + [(r, y) for y, r in zip(GY, GR)] + [(0.0, 0.35)], 18, 1)
    # 은 철사 띠 나선(민 철사 · 꼰 철사 · 민 철사 셋이 한 띠) — 띠 사이로 진홍 가죽이 보인다
    turns, y0, y1 = 7.0, -0.318, 0.335
    for ph, beaded in ((-0.2, False), (0.0, True), (0.2, False)):
        n = 420 if beaded else 150
        pts = []
        for i in range(n + 1):
            u = i / n
            y = y0 + (y1 - y0) * u
            a = ph + 2 * math.pi * turns * u
            rr = float(np.interp(y, GY, GR)) + 0.004
            pts.append(R(rr * math.cos(a), y, rr * math.sin(a)))
        if beaded:
            H.tube("WireTwist", "RapierWire", pts, lambda t: 0.0068 + 0.003 * abs(math.sin(math.pi * 105 * t)), 6, 0)
        else:
            H.tube("WirePlain", "RapierWire", pts, 0.0045, 5, 0)
    # 터크스 헤드(세 가닥 땋은 금 고리) — 손잡이 양 끝
    for yc, r0 in ((-0.335, 0.07), (0.35, 0.068)):
        for k in range(3):
            ph = 2 * math.pi * k / 3
            pts = []
            for i in range(49):
                a = 2 * math.pi * i / 48
                rr = r0 + 0.006 * math.cos(4 * a + ph)
                pts.append(R(rr * math.cos(a), yc + 0.013 * math.sin(4 * a + ph), rr * math.sin(a)))
            H.tube("TurksHead", "RapierGold", pts, 0.0085, 6, 0, round_start=False)


def pommel(H):
    R = H.R
    prof = spline([(0.04, -0.652), (0.07, -0.634), (0.112, -0.606), (0.142, -0.566), (0.152, -0.52), (0.147, -0.47), (0.124, -0.426),
                   (0.09, -0.392), (0.066, -0.37)], 22)
    fluted(H, "Pommel", "RapierGold", [(0.0, -0.655)] + [tuple(q) for q in prof] + [(0.0, -0.37)], 60, 10, 0.12, sub=0)
    H.ring("PommelBand", "RapierWire", -0.43, 0.13, 0.022, 20)
    H.lathe("PommelNeck", "RapierGold", [(0.058, -0.39), (0.072, -0.385), (0.074, -0.365), (0.064, -0.35), (0.056, -0.338), (0.0, -0.336)], 16, 1)
    # 꼭지(자루 끝 단추) — 옛 끝 -0.69
    H.lathe("Button", "RapierGold", [(0.0, -0.69), (0.024, -0.688), (0.032, -0.676), (0.026, -0.664), (0.044, -0.656), (0.03, -0.645), (0.0, -0.64)], 12, 1)
    for sx in (1, -1):
        jewel(H, "PommelRuby", (sx * 0.144, -0.52, 0), 0.036, (sx, 0, 0))


def build(H):
    H.piece("Rapier", "Main")
    skin(H, "RapierSteel", "Steel", (214, 220, 230), 1.0, 0.16, 0.15)
    skin(H, "RapierBlued", "BluedSteel", (48, 58, 88), 1.0, 0.3, 0.3)
    skin(H, "RapierGold", "Gold", (216, 172, 84), 1.0, 0.26, 0.45)
    skin(H, "RapierGrip", "Leather", (112, 26, 38), 0.0, 0.48)
    skin(H, "RapierWire", "Steel", (226, 230, 238), 1.0, 0.22, 0.2)
    H.flat("RapierRuby", (196, 18, 40), 0.12, 0.0, 1.2)
    blade(H)
    quillons(H)
    guard(H)
    grip(H)
    pommel(H)
