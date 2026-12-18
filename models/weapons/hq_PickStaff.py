# -*- coding: utf-8 -*-
"""
hq_PickStaff — 월 브레이커 '허무는 곡괭이 지팡이' 고급판(2026-12-16, 아트). 옛 build_weapons.pickstaff() 치수·방향 그대로.
  지팡이(그을린 검은 나무, 손으로 깎은 8면 결) y -1.3 ~ 3.9 · 손 감개 둘 -0.25~0.35 · 1.1~1.6(나선 가죽 + 엇감은 가죽끈 + 쇠 고리)
  · 쇠 랑겟 넷 3.03~3.98(리벳) 위로 감은 밧줄 3.18~3.42(매듭 + 늘어진 끝) · 쇠 소켓 3.72~4.28(±0.23, 아래 테 · 옆 굵은 핀)
  · 앞(-Z) 곡괭이 날: 두드려 편 8각 단면이 뿌리(±0.15 × ±0.18)에서 아래로 휘며 가늘어져 끝 (0, 3.78, -2.3) — 등 줄 · 뿌리 고리 · 강철 끝
  · 뒤(+Z) 망치: 목 고리 + 뭉개진 테 + 3×3 이 박힌 강철 면(z ≈ 1.0) · 꼭대기 쇠 발톱 넷이 문 호박빛 수정 무리(4.26~4.84)
  · 쇠 물미 -1.44~-1.1 + 네모 끝 가시 -1.76.
묶음: PickWood(검은 나무) · PickLeather(가죽) · PickRope(밧줄) · PickIron(두드린 쇠) · PickSteel(벼린 강철 끝·면) · PickAmber(호박빛 수정 — Neon)
"""
import math

import numpy as np
from mathutils import Vector

from hq_Scythe import skin, spline
from hq_Greatsword import spiral_wrap
from hq_Rapier import fluted
from hq_MasonHammer import grain, turn_uv, chamfer_sec, dome

HY = 4.02            # 뒤 망치 가운데 높이
TIP = (3.78, -2.3)   # 곡괭이 끝 (y, z)


def se_rows(H, table, axis, cy=0.0, n=4.0, seg=28):
    """초타원 단면 줄 — axis "Y"(지팡이 축, 단면 X·Z) 또는 "Z"(망치 축, 단면 X·Y, 가운데 높이 cy). table = [(축 위치, 반폭)]."""
    rows = []
    for t, h in table:
        row = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            c, s = math.cos(a), math.sin(a)
            u, v = math.copysign(abs(c) ** (2 / n), c) * h, math.copysign(abs(s) ** (2 / n), s) * h
            row.append(H.R(u, t, v) if axis == "Y" else H.R(u, cy + v, t))
        rows.append(row)
    return rows


def staff(H):
    R = H.R
    fluted(H, "Staff", "PickWood", [(0.0, -1.3), (0.125, -1.3), (0.13, -1.15), (0.137, -0.6), (0.142, 0.4), (0.139, 1.4), (0.134, 2.4),
                                    (0.13, 3.2), (0.126, 3.9), (0.0, 3.9)], 24, 8, 0.05)
    # 손 감개 둘: 나선 가죽 + 엇감은 가죽끈 + 위아래 쇠 고리
    ring = lambda y: [(Vector((0.15 * math.cos(a), y, 0.15 * math.sin(a))), Vector((math.cos(a), 0, math.sin(a))), k / 24) for k, a in
                      ((k, 2 * math.pi * k / 24) for k in range(24))]
    for y0, y1 in ((-0.25, 0.35), (1.1, 1.6)):
        spiral_wrap(H, "Wrap", "PickLeather", y0, y1, ring, 0.066, 0.012)
        for ph, hand in ((0.0, 1), (math.pi, -1)):
            pts = [R(0.172 * math.cos(ph + hand * 2.0 * 2 * math.pi * t), y0 + 0.04 + (y1 - y0 - 0.08) * t, 0.172 * math.sin(ph + hand * 2.0 * 2 * math.pi * t))
                   for t in H.lin(0, 1, 44)]
            H.tube("Thong", "PickLeather", pts, 0.011, 6, 0)
        H.ring("WrapRing", "PickIron", y0 - 0.025, 0.168, 0.05)
        H.ring("WrapRing", "PickIron", y1 + 0.025, 0.168, 0.05)

    # 랑겟 넷(지팡이를 문 쇠띠, 아래 끝 뾰족) + 리벳
    for sx, sz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        rows = []
        for y in H.lin(3.03, 3.98, 10):
            off = 0.14
            w = 0.04 if y > 3.1 else 0.006 + 0.034 * (y - 3.03) / 0.07
            if sx:
                rows.append([R(sx * off, y, -w * sx), R(sx * off, y, w * sx)])
            else:
                rows.append([R(w * sz, y, sz * off), R(-w * sz, y, sz * off)])
        H.mesh("Langet", "PickIron", rows, closed=False, sub=1, solid=0.022)
        for y in (3.12, 3.52, 3.64):
            dome(H, "LangetRivet", "PickSteel", (sx * 0.151, y, sz * 0.151), 0.022, (sx, 0, sz))

    # 밧줄(랑겟 위로 감음) + 매듭 + 늘어진 두 끝
    coil = [R(0.168 * math.cos(2 * math.pi * 5 * t), 3.19 + 0.22 * t, 0.168 * math.sin(2 * math.pi * 5 * t)) for t in H.lin(0, 1, 120)]
    H.tube("Rope", "PickRope", coil, 0.023, 8, 0)
    H.lathe("Knot", "PickRope", [(0.0, -0.04), (0.03, -0.035), (0.042, 0.0), (0.03, 0.035), (0.0, 0.04)], 10, 1, (0.19, 3.3, 0.03), (1, 0.3, 0))
    for tail in (spline([(0.2, 3.29, 0.04), (0.215, 3.18, 0.07), (0.205, 3.06, 0.075), (0.2, 2.97, 0.06)], 12),
                 spline([(0.2, 3.29, 0.0), (0.21, 3.2, -0.04), (0.2, 3.1, -0.06), (0.19, 3.03, -0.055)], 12)):
        H.tube("RopeTail", "PickRope", [R(*p) for p in tail], lambda t: 0.019 - 0.007 * t, 8, 0)

    # 물미(쇠) + 네모 끝 가시
    H.lathe("Ferrule", "PickIron", [(0.128, -1.1), (0.15, -1.115), (0.162, -1.15), (0.158, -1.24), (0.15, -1.29), (0.162, -1.33),
                                    (0.168, -1.39), (0.155, -1.43), (0.12, -1.445), (0.0, -1.445)], 16)
    H.ring("FerruleBand", "PickIron", -1.19, 0.17, 0.04)
    H.lathe("ButtSpike", "PickSteel", [(0.0, -1.43), (0.115, -1.44), (0.1, -1.5), (0.05, -1.64), (0.0, -1.76)], 4, 0, twist=math.pi / 4)


def socket(H):
    R = H.R
    S = [(3.7, 0.14), (3.725, 0.2), (3.76, 0.226), (3.8, 0.214), (3.9, 0.208), (4.1, 0.208), (4.2, 0.214), (4.245, 0.226),
         (4.272, 0.2), (4.28, 0.13)]
    H.mesh("Socket", "PickIron", se_rows(H, S, "Y"), True, R(0, 3.7, 0), R(0, 4.282, 0), sub=1)
    H.ring("SocketLip", "PickIron", 3.745, 0.238, 0.045, 24)
    # 옆 굵은 핀(머리를 꿴 쇠못) — 양옆
    for sx in (1, -1):
        dome(H, "Pin", "PickSteel", (sx * 0.2, 3.98, 0.0), 0.045, (sx, 0, 0))
        H.ring("PinWasher", "PickIron", 0.0, 0.06, 0.014, 14, (sx * 0.212, 3.98, 0.0), (sx, 0, 0))


def pick(H):
    R = H.R
    path = spline([(4.07, -0.12), (4.09, -0.6), (4.05, -1.15), (3.95, -1.7), TIP], 34)
    N = len(path)

    def frame(i):
        tan = (path[min(i + 1, N - 1)] - path[max(i - 1, 0)]).normalized()
        up = Vector((-tan.y, tan.x))               # 둘 다 (y, z) — 길에 수직, 위(+Y) 쪽
        if up.x < 0:
            up = -up
        return tan, up

    def W(s):
        return float(np.interp(s, [0, 0.06, 0.3, 0.6, 0.85, 1.0], [0.16, 0.155, 0.136, 0.102, 0.058, 0.004]))

    def U(s):
        return float(np.interp(s, [0, 0.06, 0.3, 0.6, 0.85, 1.0], [0.2, 0.19, 0.162, 0.118, 0.064, 0.004]))

    def st(i, grow=0.0):
        s = i / (N - 1)
        tan, up = frame(i)
        w, u = W(s) + grow, U(s) + grow
        p = path[i]
        return (R(0, p.x, p.y), (1, 0, 0), (0, up.x, up.y), chamfer_sec(w, u, 0.48 * min(w, u), min(0.01, 0.25 * min(w, u))))
    body = [st(i) for i in range(N) if i / (N - 1) <= 0.84]
    H.sweep("Pick", "PickIron", body, sub=0)
    tip = [st(i, 0.005) for i in range(N) if i / (N - 1) >= 0.78]
    tip[0] = st(int(0.775 * (N - 1)) + 1, -0.004)
    H.sweep("PickTip", "PickSteel", tip, sub=0)
    # 등 줄(두드려 세운 마루) · 뿌리 고리 둘
    ridge = []
    for i in range(2, int(0.72 * (N - 1))):
        s = i / (N - 1)
        tan, up = frame(i)
        p = path[i] + up * (U(s) * 0.98)
        ridge.append(R(0, p.x, p.y))
    H.tube("Ridge", "PickIron", ridge, lambda t: 0.022 * (1 - t) + 0.008, 8, 1)
    for i in (3, 6):
        tan, up = frame(i)
        p = path[i]
        H.ring("PickCollar", "PickIron", 0.0, 0.232 if i == 3 else 0.222, 0.05, 20, (0, p.x, p.y), (0, tan.x, tan.y))


def hammer_back(H):
    R = H.R
    body = [(0.15, 0.15), (0.22, 0.17), (0.27, 0.158), (0.5, 0.162), (0.74, 0.168), (0.8, 0.176), (0.84, 0.194), (0.86, 0.204), (0.862, 0.14)]
    H.mesh("Hammer", "PickIron", se_rows(H, body, "Z", HY, 4.0), True, R(0, HY, 0.15), R(0, HY, 0.863), sub=1)
    H.ring("HammerCollar", "PickIron", 0.3, 0.198, 0.05, 20, (0, HY, 0), (0, 0, 1))
    face = [(0.85, 0.198), (0.865, 0.212), (0.9, 0.222), (0.945, 0.22), (0.97, 0.205), (0.982, 0.17), (0.985, 0.1)]
    rows = se_rows(H, face, "Z", HY, 4.0)
    for r_i, (z, h) in enumerate(face):           # 뭉개진 테: 둘레가 고르지 않게
        if 1 <= r_i <= 4:
            for k, p in enumerate(rows[r_i]):
                a = 2 * math.pi * k / 28
                f = 1 + 0.03 * (0.6 * math.sin(5 * a + 1.1) + 0.4 * math.sin(9 * a + 0.3))
                c = R(0, HY, z)
                rows[r_i][k] = c + (p - c) * f
    H.mesh("HammerFace", "PickSteel", rows, True, None, R(0, HY, 0.986), sub=1)
    for i in range(3):
        for j in range(3):
            cx, cy = -0.11 + 0.11 * i, -0.11 + 0.11 * j
            sq = lambda s, z: [R(cx + s * u, HY + cy + s * v, z) for u, v in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
            H.mesh("FaceTooth", "PickSteel", [sq(0.05, 0.98), sq(0.012, 1.008)], True, R(cx, HY + cy, 0.98), R(cx, HY + cy, 1.01), sub=0)


def crystal(H):
    R = H.R
    H.lathe("Cup", "PickIron", [(0.1, 4.26), (0.165, 4.285), (0.172, 4.305), (0.15, 4.33), (0.09, 4.345), (0.0, 4.35)], 20)
    H.lathe("Crystal", "PickAmber", [(0.0, 4.3), (0.11, 4.38), (0.13, 4.5), (0.122, 4.64), (0.0, 4.84)], 6, 0, twist=math.pi / 4)
    for sx, tz in ((1, 0.15), (-1, -0.2)):
        H.lathe("Shard", "PickAmber", [(0.0, 0.0), (0.045, 0.04), (0.05, 0.13), (0.0, 0.22)], 6, 0, (sx * 0.07, 4.32, tz * 0.4), (sx * 0.5, 1.0, tz))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        pts = [R(r * c, y, r * s) for r, y in ((0.15, 4.29), (0.168, 4.38), (0.14, 4.48), (0.108, 4.535))]
        H.tube("Claw", "PickIron", pts, lambda t: 0.026 - 0.014 * t, 8, 1)


def build(H):
    grain(H, "PickWood", "DarkWood", (48, 34, 26), 0.0, 0.62, 0.8, 0.6, True)
    skin(H, "PickLeather", "Leather", (78, 48, 32), 0.0, 0.6, 0.6)
    grain(H, "PickRope", "Rope", (156, 136, 98), 0.0, 0.9, 1.0, 0.7)
    grain(H, "PickIron", "Iron", (70, 66, 64), 0.85, 0.5, 0.55, 0.35)
    skin(H, "PickSteel", "Steel", (184, 186, 192), 1.0, 0.24, 0.3)
    turn_uv(H, "PickSteel")
    H.flat("PickAmber", (255, 150, 60), 0.3, 0.0, 1.2)
    H.piece("PickStaff", "Main")
    staff(H)
    socket(H)
    pick(H)
    hammer_back(H)
    crystal(H)
