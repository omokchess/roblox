# -*- coding: utf-8 -*-
"""
hq_Claymore — 전쟁광 '질서' 의 스코틀랜드 클레이모어(2026-12-23, 모션·이펙트 — 회사/지시/전쟁광_모션_1.md 2번).
  버스터(hq_Bloodsword)보다 가늘고 길다. 색은 단색: 검은 쇠 · 회색 날 · 빛바랜 가죽(룬·해골·보석 없음).
  치수(모션이 이 숫자로 만들어진다 — 바꾸지 말 것): 바퀴꼴 폼멜 y -1.42 ~ -1.0 · 긴 가죽 손잡이 ~0.45(오른손 y 0 · 왼손 y -0.7)
    · 날밑 y 0.52, 날 쪽으로 처진 팔 끝(y 0.93, z ±0.8)에 네잎 고리 · 날 y 0.6 ~ 6.1, 폭 0.55 → 끝, 가운데 짧은 홈 y 0.75 ~ 2.5.
  날 넓이 = Z, 앞날 -Z(양날), 두께 = X.
묶음: ClayIron(검은 쇠) · ClayBlade(회색 날 몸) · ClayEdge(간 날·닳은 테) · ClayLeather(빛바랜 가죽)
"""
import math

import numpy as np
from mathutils import Vector

from hq_Greatsword import spiral_wrap
from hq_Scythe import skin, spline

WY = [0.5, 0.6, 2.5, 4.6, 5.5, 5.85, 6.02, 6.1]
WW = [0.275, 0.275, 0.245, 0.205, 0.175, 0.12, 0.055, 0.003]
WT = [0.072, 0.072, 0.062, 0.05, 0.042, 0.034, 0.02, 0.003]


def fuller(y):
    """가운데 짧은 홈의 깊이(두 끝이 얕게 모인다)"""
    a, b = min(max((y - 0.7) / 0.12, 0), 1), min(max((2.55 - y) / 0.4, 0), 1)
    return 0.026 * math.sin(a * math.pi / 2) * math.sin(b * math.pi / 2)


def blade(H):
    ys = H.lin(0.5, 0.9, 7) + H.lin(1.0, 2.0, 8) + H.lin(2.1, 2.6, 8) + H.lin(2.8, 5.4, 12) + [5.55, 5.7, 5.82, 5.92, 6.0, 6.05, 6.09]
    body, edges = [], {1: [], -1: []}
    for y in ys:
        w, t, d = float(np.interp(y, WY, WW)), float(np.interp(y, WY, WT)), fuller(y)
        s, fw = 0.74 * w, 0.062 * max(0.15, min(1.0, (2.62 - y) / 0.5)) if y < 2.6 else 0.004
        top = [(w, 0.0), (0.95 * w, 0.14 * t), (s, 0.62 * t), (0.45 * w, 0.88 * t), (fw + 0.018, t), (fw, t - 0.35 * d), (0.5 * fw, t - d), (0.0, t - d)]
        top += [(-a, b) for a, b in reversed(top[:-1])]
        sec = top + [(a, -b) for a, b in reversed(top[1:-1])]
        c = H.R(0, y, 0)
        body.append((c, (0, 0, 1), (1, 0, 0), sec))
        for sg in (1, -1):  # 간 날: 몸보다 밝은 띠
            e = 0.002
            edges[sg].append((c, (0, 0, sg), (1, 0, 0), [(s - 0.02, 0.4 * t), (s, 0.62 * t + e), (0.95 * w, 0.14 * t + e), (w + 0.003, 0), (0.95 * w, -0.14 * t - e), (s, -0.62 * t - e), (s - 0.02, -0.4 * t)]))
    H.sweep("Blade", "ClayBlade", body, sub=0)
    for sg in (1, -1):
        H.sweep("Edge", "ClayEdge", edges[sg], sub=0)


def guard(H):
    R = H.R
    # 가운데 덩어리: 손잡이에서 날로 이어지는 납작한 여덟모 + 날을 무는 혀(langet)
    def lump(y, hx, hz):
        return [R(hx * a, y, hz * b) for a, b in ((1, .45), (.6, 1), (-.6, 1), (-1, .45), (-1, -.45), (-.6, -1), (.6, -1), (1, -.45))]
    H.mesh("Boss", "ClayIron", [lump(y, x, z) for y, x, z in ((0.42, .1, .13), (0.45, .15, .2), (0.5, .165, .235), (0.6, .165, .235), (0.65, .145, .2), (0.68, .1, .15))], True, R(0, .42, 0), R(0, .68, 0), sub=0)
    for sx in (1, -1):
        rows = [[R(sx * x, y, z) for x, z in ((0.04, -w), (h, -w * .8), (h + .012, 0), (h, w * .8), (0.04, w))] for y, w, h in
                ((0.6, .11, .13), (0.75, .1, .112), (0.95, .085, .098), (1.1, .07, .088), (1.2, .035, .078), (1.24, .006, .07))]
        H.mesh("Langet", "ClayIron", rows, True, R(sx * .08, .6, 0), R(sx * .06, 1.245, 0), sub=0)
    for sz in (1, -1):
        # 날 쪽으로 처진 팔: 뿌리는 두껍고 끝으로 가늘어지는 모 난 단면
        path = spline([(0, 0.53, sz * 0.16), (0, 0.6, sz * 0.36), (0, 0.72, sz * 0.57), (0, 0.85, sz * 0.74)], 14)
        st = []
        for i, p in enumerate(path):
            k = i / 13
            tan = (path[min(i + 1, 13)] - path[max(i - 1, 0)]).normalized()
            hw, hu = 0.095 - 0.035 * k, 0.1 - 0.045 * k
            st.append((R(*p), (0, tan.z, -tan.y), (1, 0, 0), [(hw, 0), (hw * .7, hu * .8), (0, hu), (-hw * .7, hu * .8), (-hw, 0), (-hw * .7, -hu * .8), (0, -hu), (hw * .7, -hu * .8)]))
        H.sweep("Arm", "ClayIron", st, sub=0)
        # 팔 등의 닳은 능선
        for sx in (1, -1):
            H.tube("Ridge", "ClayEdge", [R(sx * (0.1 - 0.045 * i / 13 + 0.001), p.y, p.z) for i, p in enumerate(path) if i > 0], 0.009, 6, 0)
        # 네잎 고리: 팔 끝 방향으로 하나, 양옆 둘, 안쪽 하나 + 가운데 못
        ax = (path[-1] - path[-2]).normalized()
        nm = Vector((0, ax.z, -ax.y))
        c = path[-1] + ax * 0.1
        for d in (ax, -ax, nm, -nm):
            o = c + d * 0.073
            H.tube("Quatrefoil", "ClayIron", [R(0, o.y + 0.052 * math.cos(a), o.z + 0.052 * math.sin(a)) for a in [2 * math.pi * k / 20 for k in range(21)]], 0.024, 8, 0)
        H.lathe("Rivet", "ClayEdge", [(0, -0.045), (0.026, -0.04), (0.032, 0), (0.026, 0.04), (0, 0.045)], 12, 0, tuple(c), (1, 0, 0))


def grip(H):
    # 가운데가 조금 부른 긴 손잡이: 나무 심에 가죽을 나선으로 감고 쇠 고리 둘로 묶었다
    ys, rs = [-1.02, -0.8, -0.35, 0.1, 0.45], [0.098, 0.11, 0.128, 0.122, 0.112]
    H.lathe("GripCore", "ClayLeather", [(0.0, -1.03)] + [(r, y) for y, r in zip(ys, rs)] + [(0.0, 0.46)], 16, 0)

    def ring(y):
        r = float(np.interp(y, ys, rs)) + 0.002
        return [(Vector((r * math.cos(a), y, r * math.sin(a))), Vector((math.cos(a), 0, math.sin(a))), k / 20) for k, a in ((k, 2 * math.pi * k / 20) for k in range(20))]
    spiral_wrap(H, "GripWrap", "ClayLeather", -1.0, -0.36, ring, 0.07, 0.011, 0.01)
    spiral_wrap(H, "GripWrap", "ClayLeather", -0.29, 0.42, ring, 0.07, 0.011, 0.01)
    H.ring("GripRing", "ClayIron", -0.325, 0.15, 0.06, 20)
    H.ring("GripRing", "ClayIron", 0.425, 0.138, 0.045, 20)
    H.ring("GripRing", "ClayIron", -1.0, 0.13, 0.05, 20)


def pommel(H):
    # 바퀴꼴(납작한 원판, 넓은 면 = ±X — 날 면과 나란히): 테 · 움푹한 면 · 가운데 도드라진 단추 · 자루끝 못
    c = (0, -1.21, 0)
    H.lathe("Wheel", "ClayIron", [(0, -0.085), (0.1, -0.085), (0.125, -0.06), (0.15, -0.085), (0.185, -0.075), (0.205, -0.045), (0.205, 0.045), (0.185, 0.075), (0.15, 0.085), (0.125, 0.06), (0.1, 0.085), (0, 0.085)], 28, 0, c, (1, 0, 0))
    for sx in (1, -1):
        H.lathe("Button", "ClayEdge", [(0, 0), (0.06, 0), (0.055, 0.018), (0.035, 0.03), (0, 0.034)], 18, 0, (sx * 0.083, -1.21, 0), (sx, 0, 0))
    H.lathe("Peen", "ClayEdge", [(0, -1.43), (0.03, -1.425), (0.04, -1.405), (0.045, -1.4), (0, -1.39)], 12, 0)


def build(H):
    H.piece("Claymore", "Main")
    skin(H, "ClayIron", "DarkSteel", (54, 54, 58), 1.0, 0.45, 0.5)
    skin(H, "ClayBlade", "Steel", (142, 146, 152), 1.0, 0.32, 0.25)
    H.flat("ClayEdge", (204, 208, 214), 0.28, 1.0)
    skin(H, "ClayLeather", "Leather", (112, 98, 82), 0.0, 0.7, 0.5)
    blade(H)
    guard(H)
    grip(H)
    pommel(H)
