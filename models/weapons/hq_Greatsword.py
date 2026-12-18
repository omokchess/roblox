# -*- coding: utf-8 -*-
"""
hq_Greatsword — 퀘이사 '사건의 지평 대검' 고급판(2026-12-16, 아트). 옛 build_weapons.greatsword() 치수·방향 그대로
(옛 것은 Turn 90 으로 지어 내보냈다 → 여기서는 처음부터 그 방향: 날 넓이·날밑 = ±Z, 두께 = X, 앞날 -Z):
  폼멜 y -0.8 ~ -1.44(8면 향수병 마개 + 보라 보석 + 끝 별) · 손잡이 y -0.86 ~ 0.64(감은 가죽 두 칸 + 가운데 고리 y -0.28)
  · 날밑 y 0.77: 가운데 덩어리(양면 '사건의 지평' — 검은 구 + 보라 강착 원반 + 흰 광자 고리) + 끝이 처진 팔 ±1.22 + 끝 혹 (±1.25, 0.46)
  · 가죽 감은 리카소 y 0.9 ~ 1.82(Z ±0.22) + 패링 훅 둘(끝 ±0.58) · 날 1.82 ~ 끝 6.92(반나비 0.45 → 0, 반두께 0.1 → 0)
  · 날 가운데 홈 속 보라 빛줄기(제트, y 2.3 ~ 6.1)와 밑동 별 + 홈 양옆 작은 별들.
묶음: GsVoid(검보라 쇠 — 날밑·폼멜·훅) · GsBlade(검은 날 몸·사건의 지평 구) · GsEdge(날 세운 띠·테) · GsLeather(가죽)
      · GsCore(보라 빛 — Neon) · GsStar(흰 푸른 별빛 — Neon)
"""
import math

import numpy as np
from mathutils import Vector

from hq_Scythe import skin, spline
from hq_Rapier import jewel

WY = [1.82, 3.0, 4.6, 5.8, 6.45, 6.75, 6.92]
WW = [0.45, 0.44, 0.41, 0.37, 0.25, 0.12, 0.004]
WT = [0.1, 0.095, 0.088, 0.078, 0.06, 0.034, 0.003]


def rrect(w, u, r, n=3):
    """둥근 모서리 네모 단면(w = 나비 방향 반, u = 두께 방향 반)."""
    r = min(r, w * 0.99, u * 0.99)
    pts = []
    for cw, cu, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cw * (w - r) + r * math.cos(a), cu * (u - r) + r * math.sin(a)))
    return pts


def strip(p):
    """감은 가죽 띠 한 칸의 두께(0~1): 천천히 두꺼워지다 띠 끝에서 뚝 떨어진다(다음 띠가 덮은 자리)."""
    p %= 1.0
    return (p / 0.84) ** 0.7 if p < 0.84 else 1.0 - (p - 0.84) / 0.16


def spiral_wrap(H, name, mat, y0, y1, ring, pitch, bump, dy=0.008):
    """나선으로 감은 가죽(한 가닥): ring(y) → [(점 무기 공간 Vector, 바깥 법선, 둘레 몫 0~1)] 한 바퀴. 띠 경계가 비스듬히 돈다."""
    rows = []
    for y in H.lin(y0, y1, max(2, int((y1 - y0) / dy))):
        rows.append([H.R(*(p + nrm * bump * strip((y - y0) / pitch + ph))) for p, nrm, ph in ring(y)])
    return H.mesh(name, mat, rows, True, None, None, sub=0)


def star_pts(R_, r_, n=4, rot=0.0):
    return [((R_ if k % 2 == 0 else r_) * math.cos(rot + k * math.pi / n), (R_ if k % 2 == 0 else r_) * math.sin(rot + k * math.pi / n)) for k in range(2 * n)]


def flat_star(H, name, mat, x, y, z, R_, sx):
    """날 면(x = 면 높이, sx = 면 쪽) 위 납작한 네 꼭지 별."""
    out = star_pts(R_, R_ * 0.26)
    rows = [[H.R(x - sx * 0.003, y + b, z + a) for a, b in out], [H.R(x + sx * 0.0025, y + b * 0.96, z + a * 0.96) for a, b in out]]
    H.mesh(name, mat, rows, True, H.R(x - sx * 0.003, y, z), H.R(x + sx * 0.003, y, z), sub=0)


def fuller_d(y):
    a = min(max((y - 2.32) / 0.18, 0.0), 1.0)
    b = min(max((6.2 - y) / 0.2, 0.0), 1.0)
    return 0.028 * math.sin(a * math.pi / 2) * math.sin(b * math.pi / 2)


def blade(H):
    R = H.R
    ys = sorted(set(H.lin(1.8, 2.6, 9) + H.lin(2.7, 5.6, 20) + H.lin(5.65, 6.25, 13) + H.lin(6.3, 6.6, 4) + [6.7, 6.78, 6.85, 6.9]))
    body, edges, core = [], {1: [], -1: []}, []
    for y in ys:
        w, t = float(np.interp(y, WY, WW)), float(np.interp(y, WY, WT))
        d = fuller_d(y)
        s = 0.8 * w                                # 날 세운 띠가 시작하는 곳
        fw = 0.115 * min(1.0, w / 0.37) * max(0.03, min(1.0, (6.2 - y) / 0.6)) ** 0.8   # 홈 반나비 — 끝은 창끝처럼 모인다
        top = [(w, 0.0), (0.95 * w, 0.12 * t), (s, 0.86 * t), (s - 0.015, t), (fw + 0.025, t), (fw, t - 0.4 * d), (0.55 * fw, t - d),
               (0.0, t - d), (-0.55 * fw, t - d), (-fw, t - 0.4 * d), (-fw - 0.025, t), (-s + 0.015, t), (-s, 0.86 * t), (-0.95 * w, 0.12 * t)]
        sec = top + [(-w, 0.0)] + [(a, -b) for a, b in reversed(top[1:])]
        c = R(0, y, 0)
        body.append((c, (0, 0, 1), (1, 0, 0), sec))
        for sg in (1, -1):
            e = 0.0025
            band = [(s - 0.03, 0.62 * t), (s, 0.86 * t + e), (0.95 * w, 0.12 * t + e), (w + 0.004, 0.0), (0.95 * w, -0.12 * t - e), (s, -0.86 * t - e), (s - 0.03, -0.62 * t)]
            edges[sg].append((c, (0, 0, sg), (1, 0, 0), band))
        if d > 0.002 and y < 6.17:
            g, hw = t - d * 0.55, fw * 0.42 * min(1.0, d / 0.012)
            core.append((c, (0, 0, 1), (1, 0, 0), [(hw, g), (0.0, g + 0.003), (-hw, g), (-hw * 1.05, 0.0), (-hw, -g), (0.0, -g - 0.003), (hw, -g), (hw * 1.05, 0.0)]))
    body.append((R(0, 6.925, 0), (0, 0, 1), (1, 0, 0), [(a * 0.1, b * 0.1) for a, b in sec]))
    H.sweep("Blade", "GsBlade", body)
    for sg in (1, -1):
        H.sweep("Edge", "GsEdge", edges[sg], sub=0)
    H.sweep("Jet", "GsCore", core, sub=0)

    # 밑동: 제트가 나오는 별(흰 푸른) + 보라 고리 · 홈 양옆 별자리(작은 별) — 양면
    stars = ((2.62, 0.2, 0.034), (2.95, -0.23, 0.026), (3.3, 0.17, 0.042), (3.72, -0.19, 0.03), (4.1, 0.22, 0.024), (4.45, -0.16, 0.038),
             (4.85, 0.18, 0.028), (5.25, -0.2, 0.034), (5.6, 0.15, 0.024), (6.05, -0.12, 0.03))
    for sx in (1, -1):
        t0 = float(np.interp(2.14, WY, WT))
        flat_star(H, "RootStar", "GsStar", sx * t0, 2.14, 0.0, 0.13, sx)
        H.ring("RootHalo", "GsCore", 0.0, 0.088, 0.012, 24, (sx * t0, 2.14, 0), (sx, 0, 0))
        H.ring("RootRim", "GsEdge", 0.0, 0.19, 0.012, 20, (sx * t0, 2.14, 0), (sx, 0, 0))
        for y, z, r in stars:
            t = float(np.interp(y, WY, WT))
            flat_star(H, "Star", "GsStar", sx * t, y, z * (1 if sx > 0 else -1), r, sx)


def ricasso(H):
    R = H.R
    # 가죽 감은 리카소: 한 바퀴마다 겹친 결(앞 띠가 뒤 띠를 덮는 톱니)
    rr = []
    for cw, cu, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(8):
            a = math.radians(a0 + 90 * i / 7)
            w, u = cw * 0.17 + 0.05 * math.cos(a), cu * 0.075 + 0.05 * math.sin(a)
            rr.append((Vector((u, 0, w)), Vector((math.sin(a), 0, math.cos(a)))))
    per = [0.0]
    for i in range(1, len(rr)):
        per.append(per[-1] + (rr[i][0] - rr[i - 1][0]).length)
    tot = per[-1] + (rr[0][0] - rr[-1][0]).length
    ring = lambda y: [(p + Vector((0, y, 0)), nrm, per[i] / tot) for i, (p, nrm) in enumerate(rr)]
    spiral_wrap(H, "RicassoWrap", "GsLeather", 0.9, 1.82, ring, 0.07, 0.013)
    # 위·아래 쇠 띠(검보라 + 테)
    for y0, y1 in ((0.88, 0.95), (1.76, 1.86)):
        band = [(R(0, y, 0), (0, 0, 1), (1, 0, 0), rrect(0.235 + g, 0.14 + g, 0.055, 3)) for y, g in
                ((y0, 0.0), (y0 + 0.012, 0.012), (y1 - 0.012, 0.012), (y1, 0.0))]
        H.sweep("RicassoBand", "GsVoid", band)
    H.sweep("RicassoTrim", "GsEdge", [(R(0, y, 0), (0, 0, 1), (1, 0, 0), rrect(0.25 + g, 0.155 + g, 0.06, 3)) for y, g in
                                      ((1.79, 0.0), (1.795, 0.006), (1.825, 0.006), (1.83, 0.0))])
    # 패링 훅(뿔처럼 가늘어지며 손잡이 쪽으로 말림) + 끝 구슬
    for sz in (1, -1):
        path = spline([(0, 1.81, sz * 0.2), (0, 1.88, sz * 0.38), (0, 1.85, sz * 0.5), (0, 1.75, sz * 0.565), (0, 1.64, sz * 0.54)], 28)
        H.tube("Hook", "GsVoid", [R(*p) for p in path], lambda t: 0.075 * (1 - t) ** 0.9 + 0.016, 12, 0)
        H.lathe("HookTip", "GsEdge", [(0.0, -0.028), (0.022, -0.022), (0.03, 0.0), (0.022, 0.022), (0.0, 0.028)], 12, 1, tuple(path[-1]))
        H.ring("HookRing", "GsEdge", 0.0, 0.085, 0.03, 16, tuple(path[5]), tuple((path[6] - path[4]).normalized()))


def guard(H):
    R = H.R
    GYc = 0.77

    def oval(x, s, hz=0.3, hy=0.19, n=2.6, seg=40):
        out = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            ca, sa = math.cos(a), math.sin(a)
            out.append(R(x, GYc + math.copysign(abs(sa) ** (2 / n), sa) * hy * s, math.copysign(abs(ca) ** (2 / n), ca) * hz * s))
        return out
    rows = [oval(x, s) for x, s in ((-0.18, 0.86), (-0.172, 0.95), (-0.15, 1.0), (0.15, 1.0), (0.172, 0.95), (0.18, 0.86))]
    H.mesh("Boss", "GsVoid", rows, True, R(-0.18, GYc, 0), R(0.18, GYc, 0), sub=1)
    H.mesh("BossRim", "GsEdge", [oval(x, s) for x, s in ((-0.05, 1.0), (-0.04, 1.045), (0.04, 1.045), (0.05, 1.0))], True, None, None, sub=1)
    # 양면 '사건의 지평': 강착 원반(보라) · 검은 구 · 흰 광자 고리 · 테
    for sx in (1, -1):
        F = sx * 0.168                                   # 덩어리 면
        base = (F, GYc, 0)
        H.lathe("Dish", "GsBlade", [(0.0, -0.01), (0.152, -0.01), (0.154, 0.006), (0.0, 0.006)], 32, 0, base, (sx, 0, 0))
        H.ring("Bezel", "GsEdge", 0.006, 0.172, 0.026, 20, base, (sx, 0, 0))
        H.lathe("Horizon", "GsBlade", [(0.0, 0.0), (0.092, 0.0), (0.094, 0.024), (0.078, 0.056), (0.046, 0.076), (0.0, 0.082)], 24, 1, base, (sx, 0, 0))
        H.ring("PhotonRing", "GsStar", 0.012, 0.1, 0.012, 28, base, (sx, 0, 0))
        # 강착 원반: 거의 옆으로 누운 납작한 고리 — 앞 반쪽이 검은 구 앞을 가로지르고 뒤 반쪽은 덩어리 속에 묻힌다
        rows = []
        for rr, du in ((0.112, 0.0), (0.15, 0.006), (0.192, 0.0), (0.15, -0.006)):
            row = []
            for k in range(48):
                th = 2 * math.pi * k / 48
                c, s_ = math.cos(th), math.sin(th)
                row.append(R(F + sx * (0.105 * s_ * rr / 0.205 + du), GYc - 0.055 * s_ * rr / 0.205 + du * 2, 0.0 + rr * c))
            rows.append(row)
        rows.append(rows[0])
        H.mesh("Accretion", "GsCore", rows, True, sub=0)
    # 처진 팔(마름모 단면, 가운데 굵고 끝으로 가늘게) + 끝 혹
    for sz in (1, -1):
        path = spline([(0, 0.79, sz * 0.22), (0, 0.79, sz * 0.5), (0, 0.765, sz * 0.8), (0, 0.69, sz * 1.02), (0, 0.6, sz * 1.14), (0, 0.53, sz * 1.19)], 30)
        st = []
        for i, p in enumerate(path):
            t = i / (len(path) - 1)
            tan = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            nrm = (0.0, tan.z, -tan.y)                     # Y-Z 판 안에서 길에 수직
            hw, hu = 0.125 - 0.035 * t, 0.105 - 0.03 * t
            sec = [(hw, 0.0), (hw * 0.82, hu * 0.55), (hw * 0.45, hu), (0.0, hu * 1.02), (-hw * 0.45, hu), (-hw * 0.82, hu * 0.55),
                   (-hw, 0.0), (-hw * 0.82, -hu * 0.55), (-hw * 0.45, -hu), (0.0, -hu * 1.02), (hw * 0.45, -hu), (hw * 0.82, -hu * 0.55)]
            st.append((R(*p), nrm, (1, 0, 0), sec))
        H.sweep("Quillon", "GsVoid", st)
        # 팔 양면 가운데 도드라진 테 줄
        for sx in (1, -1):
            ridge = [R(sx * ((0.105 - 0.03 * i / 29) * 1.02 + 0.002), p.y, p.z) for i, p in enumerate(path) if 3 <= i <= 27]
            H.tube("ArmRidge", "GsEdge", ridge, 0.012, 6, 0)
        ax = (path[-1] - path[-3]).normalized()
        end = path[-1]
        H.ring("QuillonRing", "GsEdge", 0.0, 0.1, 0.035, 18, tuple(end), tuple(ax))
        H.lathe("Terminal", "GsVoid", [(0.0, -0.02), (0.07, -0.02), (0.1, 0.03), (0.13, 0.1), (0.135, 0.15), (0.115, 0.21), (0.07, 0.25), (0.0, 0.265)],
                16, 1, tuple(end), tuple(ax))
        H.ring("TerminalBand", "GsEdge", 0.15, 0.137, 0.022, 20, tuple(end), tuple(ax))
        tip = end + ax * 0.262
        H.lathe("TerminalStar", "GsStar", [(0.0, -0.01), (0.028, 0.0), (0.02, 0.02), (0.0, 0.03)], 10, 1, tuple(tip), tuple(ax))
        # 팔 뿌리 고리
        i = 4
        H.ring("ArmRing", "GsEdge", 0.0, 0.13, 0.03, 18, tuple(path[i]), tuple((path[i + 1] - path[i - 1]).normalized()))


def grip(H):
    R = H.R
    H.lathe("GripCore", "GsLeather", [(0.0, -0.87), (0.13, -0.87), (0.142, -0.6), (0.148, -0.1), (0.14, 0.4), (0.13, 0.64), (0.0, 0.64)], 16, 1)

    def ring(y):
        r = float(np.interp(y, [-0.87, -0.6, -0.1, 0.4, 0.64], [0.13, 0.142, 0.148, 0.14, 0.13])) + 0.002
        return [(Vector((r * math.cos(a), y, r * math.sin(a))), Vector((math.cos(a), 0, math.sin(a))), k / 24) for k, a in
                ((k, 2 * math.pi * k / 24) for k in range(24))]
    spiral_wrap(H, "GripWrap", "GsLeather", -0.85, -0.35, ring, 0.075, 0.012)
    spiral_wrap(H, "GripWrap", "GsLeather", -0.21, 0.57, ring, 0.075, 0.012)
    # 가운데 고리(검보라 + 테 + 양옆 보라 보석)
    H.lathe("CenterRing", "GsVoid", [(0.14, -0.36), (0.165, -0.345), (0.18, -0.315), (0.18, -0.245), (0.165, -0.215), (0.14, -0.2)], 20, 1)
    for y in (-0.33, -0.23):
        H.ring("CenterTrim", "GsEdge", y, 0.186, 0.016, 20)
    for sx in (1, -1):
        jewel(H, "CenterGem", (sx * 0.176, -0.28, 0), 0.03, (sx, 0, 0), "GsCore", "GsEdge")
    # 손잡이 위·아래 쇠 고리
    H.lathe("GripTop", "GsVoid", [(0.13, 0.55), (0.16, 0.57), (0.17, 0.61), (0.16, 0.64), (0.0, 0.645)], 18, 1)
    H.ring("GripTopTrim", "GsEdge", 0.585, 0.168, 0.016, 18)
    H.lathe("GripBottom", "GsVoid", [(0.0, -0.9), (0.16, -0.9), (0.165, -0.875), (0.148, -0.85), (0.13, -0.84)], 18, 1)


def pommel(H):
    R = H.R
    H.lathe("Pommel", "GsVoid", [(0.13, -0.86), (0.15, -0.89), (0.2, -0.93), (0.245, -0.99), (0.26, -1.06), (0.245, -1.13), (0.2, -1.2),
                                 (0.14, -1.255), (0.11, -1.28), (0.12, -1.3), (0.14, -1.33), (0.13, -1.37), (0.09, -1.405), (0.0, -1.42)], 8, 0, twist=math.pi / 8)
    H.ring("PommelBand", "GsEdge", -1.0, 0.262, 0.026, 16)
    H.ring("PommelNeck", "GsEdge", -1.28, 0.125, 0.02, 16)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        jewel(H, "PommelGem", (0.232 * math.cos(a), -1.1, 0.232 * math.sin(a)), 0.036, (math.cos(a), 0, math.sin(a)), "GsCore", "GsEdge")
    H.lathe("PommelStar", "GsStar", [(0.0, -1.44), (0.045, -1.43), (0.06, -1.41), (0.05, -1.395), (0.0, -1.39)], 12, 1)


def build(H):
    H.piece("Greatsword", "Main")
    skin(H, "GsVoid", "DarkSteel", (46, 40, 66), 1.0, 0.3, 0.4)
    skin(H, "GsBlade", "DarkSteel", (24, 24, 38), 1.0, 0.22, 0.2)
    skin(H, "GsEdge", "Steel", (150, 156, 200), 1.0, 0.18, 0.15)
    skin(H, "GsLeather", "Leather", (58, 38, 56), 0.0, 0.6, 0.45)
    H.flat("GsCore", (136, 92, 255), 0.4, 0.0, 1.3)
    H.flat("GsStar", (200, 230, 255), 0.4, 0.0, 3.0)
    blade(H)
    ricasso(H)
    guard(H)
    grip(H)
    pommel(H)
