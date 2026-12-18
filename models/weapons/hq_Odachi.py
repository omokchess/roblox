# -*- coding: utf-8 -*-
"""
hq_Odachi — 청의 검사 푸른 대태도 + 검집 고급판(2026-12-16, 아트). 옛 build_weapons.odachi() 치수를 설계 단위로 짓고
마지막에 통째로 ×1.3(ODACHI — WeaponDefinitions 와 같다). 아래 수는 모두 설계 단위(×1.3 전).
  칼(Main, 원점 = 오른손): 손잡이 y -1.05 ~ 0.3(상어 가죽 심 + 엇감은 쪽빛 끈 마름모 + 메누키 · 후치 0.25~0.33 · 가시라 -1.1~-0.97)
    · 셋파 둘(0.335·0.425) · 둥근 코등이 0.345~0.415(반지름 0.305, X 0.9배, 테 + 구름 무늬) · 하바키 0.42~0.56
    · 날 0.44 ~ 끝 4.45: 등(+Z) 쪽으로 휨 z = 0.34·s², 나비 0.27 → 0.22, 두께 0.068 → 0.05, 긴 칼끝(4.05~4.45),
      시노기즈쿠리 단면(이오리 등 · 시노기 · 볼록한 히라) · 물결 하몬(날 쪽 밝은 띠) · 시노기지 홈(히, 0.5~3.7, 짙은 쪽빛).
  검집(Off, 원점 = 입 바로 아래 왼손 자리): 입 -0.37 ~ 끝 3.8, 칼과 같은 휨(칼 y = 검집 y + 0.79)
    · 고이구치 · 구리카타(+X, y 0.34) · 사게오(구리카타를 지나 엇감고 매듭 + 두 가닥 늘어짐) · 쇠 띠 둘 · 고지리.
묶음 — 칼: OdachiBlade(날 몸) · OdachiEdge(하몬 띠) · OdachiIron(코등이 판·히 홈 — 짙은 쪽빛 쇠) · OdachiFittings(은빛 쇠붙이)
           · OdachiWrap(쪽빛 끈) · OdachiSame(상어 가죽)
       검집: OdachiSaya(푸른 옻칠) · OdachiFittings · OdachiSageo(하늘빛 끈)
"""
import math

import numpy as np
from mathutils import Matrix, Vector

from hq_Scythe import skin

K = 1.3                     # ODACHI 배율(마지막에 곱한다)
Y0, BL, SORI = 0.44, 4.01, 0.34
YK, TIP = 4.05, 4.45        # 칼끝(요코테) 시작 · 끝
SAYA_AT = 0.79


def sori(y):
    s = max(0.0, (y - Y0) / BL)
    return SORI * s * s


def blade_dims(y):
    """(등 마루 z, 날선 z, 두께) — 설계 단위."""
    f = min(max((y - Y0) / (YK - Y0), 0.0), 1.0)
    w, th = 0.27 - 0.05 * f, 0.068 - 0.018 * f
    spine = sori(y) + w / 2 + 0.01
    if y <= YK:
        return spine, sori(y) - w / 2, th
    q = min((y - YK) / (TIP - YK), 1.0)
    w0 = 0.22 + 0.01
    spine -= 0.03 * q * q
    return spine, spine - w0 * (1 - q ** 1.7), th * (1 - 0.9 * q ** 1.3)


def hamon(y):
    """날선에서 하몬까지 몫(나비 대비) — 굽이치는 물결(구노메 섞인 노타레)."""
    base = 0.24 + 0.035 * math.sin(2 * math.pi * y / 0.23) + 0.02 * math.sin(2 * math.pi * y / 0.097 + 1.3) + 0.012 * math.sin(2 * math.pi * y / 0.051 + 0.4)
    if y < 0.62:
        base = 0.2 + (base - 0.2) * max(0.0, (y - 0.5) / 0.12)            # 하바키 밑은 곧게
    return base


def hi_shape(y):
    """히(홈) (깊이, 나비 몫) — 아래는 하바키 속으로 빠지고 위 끝(3.7)은 둥글게 닫힌다."""
    a = min(max((y - 0.5) / 0.05, 0.0), 1.0)
    b = min(max((3.7 - y) / 0.07, 0.0), 1.0)
    wf = math.sqrt(max(0.0, 1 - (1 - b) ** 2))
    return 0.0085 * math.sqrt(a) * wf, wf


def oval_loft(H, name, mat, st, seg=24, n=2.0, sub=1, cap=True):
    """타원(초타원 n) 단면 줄: st = [(y, rx, rz, cz)] — rx/rz 0 이면 막음 점."""
    rows, c0, c1 = [], None, None
    for i, (y, rx, rz, cz) in enumerate(st):
        if rx < 1e-6:
            if i == 0:
                c0 = H.R(0, y, cz)
            else:
                c1 = H.R(0, y, cz)
            continue
        row = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            s, c = math.sin(a), math.cos(a)
            row.append(H.R(rx * math.copysign(abs(s) ** (2 / n), s), y, cz + rz * math.copysign(abs(c) ** (2 / n), c)))
        rows.append(row)
    return H.mesh(name, mat, rows, True, c0 if cap else None, c1 if cap else None, sub)


def ribbon(H, name, mat, path, normals, hw, ht):
    """곡면 위 납작한 끈: path·normals = 무기 공간 Vector 줄."""
    st = []
    for i, (p, nrm) in enumerate(zip(path, normals)):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        w = t.cross(nrm).normalized()
        st.append((H.R(*p), tuple(w), tuple(nrm), [(hw, 0.0), (hw * 0.88, ht), (0.0, ht * 1.15), (-hw * 0.88, ht), (-hw, 0.0), (-hw * 0.88, -ht), (0.0, -ht), (hw * 0.88, -ht)]))
    H.sweep(name, mat, st, sub=0)


def cross_wrap(H, name, mat, y0, y1, rx, rz, cz, turns, hw, ht, lift=0.009, swing=0.01, dy=0.012):
    """엇감은 끈 두 가닥(히시마키) — 엇갈림은 양 옆면(±X) 가운데, 그 사이 옆면에 마름모 창. 넘는 가닥이 번갈아 바뀐다. rx/rz/cz = y 의 함수."""
    n = max(8, int((y1 - y0) / dy))
    for hand in (1, -1):
        path, nrms = [], []
        for i in range(n + 1):
            y = y0 + (y1 - y0) * i / n
            a = math.pi / 2 + hand * 2 * math.pi * turns * i / n
            s, c = math.sin(a), math.cos(a)
            nrm = Vector((s / rx(y), 0.0, c / rz(y))).normalized()
            off = lift + hand * swing * s
            path.append(Vector((rx(y) * s, y, cz(y) + rz(y) * c)) + nrm * off)
            nrms.append(nrm)
        ribbon(H, name, mat, path, nrms, hw, ht)


# ═════════════════════════════ 칼 ═════════════════════════════

def blade(H):
    R = H.R
    ys = sorted(set([round(v, 4) for v in H.lin(0.42, YK, 190) + H.lin(YK, TIP - 0.004, 26)[1:] + H.lin(3.6, 3.7, 13)]))
    body, edge, hi = [], [], {1: [], -1: []}
    for y in ys:
        S, E, th = blade_dims(y)
        Wt = S - E
        t = th / 2
        a_s = 0.3 * (Wt - 0.01) + 0.01           # 시노기(등에서)
        d, wf = hi_shape(y) if y < YK else (0.0, 0.0)
        m = min(0.012, a_s * 0.5)                # 등 모서리
        ah, hw = m + (a_s - m) * 0.52, (a_s - m) * 0.28 * max(wf, 0.02)

        def u_sj(a):                             # 시노기지 두께(등 모서리 0.38th → 시노기 0.5th)
            return t * (0.76 + 0.24 * min(max((a - m) / (a_s - m), 0.0), 1.0))

        def u_hira(q):                           # 히라(볼록, 니쿠)
            return t * (1 - q) * (1 + 0.38 * q)

        def a_q(q):
            return a_s + (Wt - a_s) * q
        top = [(m, t * 0.76), (ah - hw - 0.006, u_sj(ah - hw - 0.006)), (ah - hw, u_sj(ah - hw) - d * 0.6), (ah, u_sj(ah) - d),
               (ah + hw, u_sj(ah + hw) - d * 0.6), (ah + hw + 0.006, u_sj(ah + hw + 0.006)), (a_s, t)]
        top += [(a_q(q), u_hira(q)) for q in (0.3, 0.55, 0.78, 0.93)]
        sec = [(0.0, 0.0)] + top + [(Wt, 0.0)] + [(a, -u) for a, u in reversed(top)]
        c = R(0, y, S)
        body.append((c, (0, 0, -1), (1, 0, 0), sec))
        # 하몬 띠: 히라 위에 살짝 떠서 날선까지
        qh = 1 - hamon(y) * Wt / (Wt - a_s) if Wt - a_s > 1e-4 else 0.0
        qh = min(max(qh, 0.05), 0.9)
        e = 0.0012
        qs = [qh + (1 - qh) * k for k in (0.0, 0.3, 0.6, 0.85)]
        band = [(a_q(qh - 0.04), u_hira(qh - 0.04) * 0.5)] + [(a_q(q), u_hira(q) + e) for q in qs] + [(Wt + 0.003, 0.0)] + \
               [(a_q(q), -u_hira(q) - e) for q in reversed(qs)] + [(a_q(qh - 0.04), -u_hira(qh - 0.04) * 0.5)]
        edge.append((c, (0, 0, -1), (1, 0, 0), band))
        if wf > 0.05 and d > 0.002:
            for sx in (1, -1):
                g = u_sj(ah) - d * 0.55
                ww = hw * 0.8
                hi[sx].append((c, (0, 0, -1), (sx, 0, 0), [(ah - ww, g), (ah, g + 0.0015), (ah + ww, g), (ah + ww, g - 0.004), (ah - ww, g - 0.004)]))
    S, E, th = blade_dims(TIP)
    body.append((R(0, TIP, S), (0, 0, -1), (1, 0, 0), [(a * 0.05, u * 0.05) for a, u in sec]))
    H.sweep("Blade", "OdachiBlade", body, sub=0)
    H.sweep("Hamon", "OdachiEdge", edge, sub=0)
    for sx in (1, -1):
        H.sweep("Hi", "OdachiIron", hi[sx], sub=0)


def habaki_tsuba(H):
    R = H.R
    # 하바키: 날 밑동을 감싼 소매(아래가 두껍다) + 가는 줄 둘
    S0, E0, _ = blade_dims(0.42)
    cz = (S0 + E0) / 2
    oval_loft(H, "Habaki", "OdachiFittings", [(0.415, 0.0, 0.0, cz), (0.415, 0.05, 0.152, cz), (0.425, 0.054, 0.158, cz), (0.505, 0.05, 0.156, cz),
                                              (0.555, 0.044, 0.152, cz), (0.565, 0.0, 0.0, cz)], 28, 3.0, 1)
    for y in (0.47, 0.49):
        oval_loft(H, "HabakiLine", "OdachiIron", [(y - 0.004, 0.052, 0.157, cz), (y, 0.054, 0.159, cz), (y + 0.004, 0.052, 0.157, cz)], 28, 3.0, 0, cap=False)
    # 셋파 둘
    for y in (0.335, 0.425):
        oval_loft(H, "Seppa", "OdachiFittings", [(y - 0.013, 0.0, 0.0, 0.0), (y - 0.013, 0.095, 0.165, 0.0), (y - 0.006, 0.1, 0.17, 0.0),
                                                 (y + 0.006, 0.1, 0.17, 0.0), (y + 0.013, 0.095, 0.165, 0.0), (y + 0.013, 0.0, 0.0, 0.0)], 28, 2.6, 1)
    # 코등이: 짙은 쪽빛 판(가운데 낮고 테가 도드라짐) + 은 테 + 양면 구름 무늬
    prof = [(0.0, 0.352), (0.25, 0.352), (0.27, 0.349), (0.285, 0.346), (0.3, 0.348), (0.305, 0.36), (0.305, 0.4), (0.3, 0.412),
            (0.285, 0.414), (0.27, 0.411), (0.25, 0.408), (0.0, 0.408)]
    oval_loft(H, "Tsuba", "OdachiIron", [(y, 0.9 * r, r, 0.0) for r, y in prof], 56, 2.0, 1)
    oval_loft(H, "TsubaRim", "OdachiFittings", [(y, 0.9 * r, r, 0.0) for r, y in
                                                ((0.276, 0.3485), (0.29, 0.3445), (0.307, 0.351), (0.309, 0.38), (0.307, 0.409), (0.29, 0.4155), (0.276, 0.4115))],
              56, 2.0, 1, cap=False)
    for yy, sy in ((0.409, 1), (0.351, -1)):
        for k in range(6):
            ph = math.pi / 6 + k * math.pi / 3
            cx, cz2 = 0.9 * 0.212 * math.sin(ph), 0.212 * math.cos(ph)
            pts = []
            for i in range(36):
                u = i / 35
                a = ph + (1 if k % 2 else -1) * (u * 3.6 * math.pi)
                rr = 0.052 * (1 - 0.8 * u)
                pts.append(R(cx + 0.9 * rr * math.sin(a), yy + sy * 0.002, cz2 + rr * math.cos(a)))
            H.tube("Cloud", "OdachiFittings", pts, lambda t: 0.0085 * (1 - 0.4 * t), 6, 0)


def tsuka(H):
    R = H.R
    Y_A, Y_B = -0.98, 0.27

    def pinch(y):
        return 1.0 - 0.06 * math.sin(math.pi * min(max((y - Y_A) / (Y_B - Y_A), 0.0), 1.0))
    rx = lambda y: 0.08 * pinch(y)
    rz = lambda y: 0.112 * pinch(y)
    oval_loft(H, "Same", "OdachiSame", [(Y_A - 0.01, 0.0, 0.0, 0.0)] + [(y, rx(y), rz(y), 0.0) for y in H.lin(Y_A, Y_B, 11)] + [(Y_B + 0.01, 0.0, 0.0, 0.0)],
              24, 2.3, 1)
    # 메누키(양면, 끈 아래) — 구름 덩어리 은
    for sx, y in ((1, -0.36), (-1, -0.481)):
        H.box("Menuki", "OdachiFittings", (sx * 0.08, y, 0.0), (0.03, 0.17, 0.075), sub=2)
        for dy, turn in ((-0.04, 1), (0.04, -1)):                  # 구름 소용돌이 둘
            pts = []
            for i in range(24):
                u = i / 23
                a = turn * u * 3.0 * math.pi
                rr = 0.03 * (1 - 0.75 * u)
                pts.append(H.R(sx * (0.094 - 0.004 * u), y + dy + rr * math.sin(a), rr * math.cos(a)))
            H.tube("MenukiCloud", "OdachiFittings", pts, lambda t: 0.007 * (1 - 0.4 * t), 6, 0)
    # 메쿠기(대나무 못, +X 창 속)
    H.lathe("Mekugi", "OdachiSame", [(0.0, -0.01), (0.02, -0.01), (0.021, 0.006), (0.016, 0.012), (0.0, 0.013)], 10, 1, (0.079, 0.124, 0.0), (1, 0, 0))
    # 엇감은 쪽빛 끈(마름모 창)
    cross_wrap(H, "Ito", "OdachiWrap", -0.965, 0.245, rx, rz, lambda y: 0.0, 5.0, 0.052, 0.0075, dy=0.006)
    # 후치 · 가시라(+ 시토도메 고리)
    oval_loft(H, "Fuchi", "OdachiFittings", [(0.245, 0.086, 0.118, 0.0), (0.25, 0.091, 0.123, 0.0), (0.315, 0.095, 0.127, 0.0), (0.322, 0.1, 0.132, 0.0),
                                             (0.33, 0.1, 0.132, 0.0), (0.335, 0.0, 0.0, 0.0)], 28, 2.6, 1)
    H.ring("FuchiLine", "OdachiIron", 0.28, 0.096, 0.006, 28)
    oval_loft(H, "Kashira", "OdachiFittings", [(-1.1, 0.0, 0.0, 0.0), (-1.1, 0.06, 0.09, 0.0), (-1.093, 0.082, 0.114, 0.0), (-1.075, 0.092, 0.124, 0.0),
                                               (-1.03, 0.093, 0.125, 0.0), (-0.975, 0.088, 0.12, 0.0), (-0.968, 0.082, 0.114, 0.0)], 28, 2.6, 1, cap=False)
    for sx in (1, -1):
        H.ring("Shitodome", "OdachiFittings", 0.0, 0.022, 0.012, 12, (sx * 0.092, -1.045, 0.0), (sx, 0, 0))
    # 가시라 위를 지나는 끈 고리(양 시토도메를 잇는다)
    path = [Vector((0.092 * math.cos(a), -1.045 - 0.065 * math.sin(a), 0.0)) for a in H.lin(0, math.pi, 16)]
    nrms = [Vector((math.cos(a), -math.sin(a), 0.0)) for a in H.lin(0, math.pi, 16)]
    ribbon(H, "ItoKashira", "OdachiWrap", path, nrms, 0.03, 0.007)


# ═════════════════════════════ 검집 ═════════════════════════════

def saya(H):
    R = H.R
    sz = lambda y: sori(y + SAYA_AT) - sori(SAYA_AT)
    k = lambda y: 1.0 - 0.12 * (y + 0.3) / 4.01
    st = [(y, 0.075 * k(y), 0.17 * k(y), sz(y)) for y in H.lin(-0.3, 3.71, 34)]
    oval_loft(H, "Saya", "OdachiSaya", st, 28, 2.4, 1, cap=False)
    # 고이구치(입) — 테 둘
    oval_loft(H, "Koiguchi", "OdachiFittings", [(-0.375, 0.0, 0.0, 0.0), (-0.375, 0.07, 0.165, 0.0), (-0.37, 0.08, 0.176, 0.0), (-0.34, 0.082, 0.178, 0.0),
                                                (-0.33, 0.079, 0.174, 0.0), (-0.3, 0.078, 0.172, 0.0), (-0.29, 0.0752, 0.1702, 0.0)], 28, 2.4, 1, cap=False)
    # 쇠 띠 둘
    for yb in (2.2, 3.25):
        oval_loft(H, "SemeGane", "OdachiFittings", [(yb - 0.02, 0.075 * k(yb), 0.17 * k(yb), sz(yb)), (yb - 0.012, 0.079 * k(yb), 0.175 * k(yb), sz(yb)),
                                                    (yb + 0.012, 0.079 * k(yb), 0.175 * k(yb), sz(yb)), (yb + 0.02, 0.075 * k(yb), 0.17 * k(yb), sz(yb))], 28, 2.4, 1, cap=False)
    # 고지리(끝 덮개)
    kk = k(3.71)
    oval_loft(H, "Kojiri", "OdachiFittings", [(3.64, 0.074 * kk, 0.168 * kk, sz(3.64)), (3.655, 0.078 * kk, 0.173 * kk, sz(3.655)), (3.73, 0.075 * kk, 0.168 * kk, sz(3.73)),
                                              (3.77, 0.062 * kk, 0.14 * kk, sz(3.77)), (3.795, 0.038 * kk, 0.09 * kk, sz(3.795)), (3.8, 0.0, 0.0, sz(3.8))], 28, 2.4, 1)
    # 구리카타(+X 쪽 고리 혹) + 시토도메
    H.box("Kurikata", "OdachiFittings", (0.09, 0.34, sz(0.34) + 0.02), (0.05, 0.14, 0.085), sub=2)
    # 사게오: 구리카타 → 검집을 엇감고(1.5바퀴) → 매듭 → 두 가닥이 끝 쪽으로 늘어짐
    rx = lambda y: 0.075 * k(y)
    rz = lambda y: 0.17 * k(y)
    cross_wrap(H, "Sageo", "OdachiSageo", 0.46, 0.96, rx, rz, sz, 3.0, 0.03, 0.0065, 0.008, 0.008, dy=0.006)
    lead = [Vector((0.1, 0.36, sz(0.36) + 0.02)), Vector((0.092, 0.41, sz(0.41) + 0.05)), Vector((0.08, 0.45, sz(0.45) + 0.12)), Vector((0.07, 0.47, sz(0.47) + 0.168))]
    H.tube("SageoLead", "OdachiSageo", [R(*p) for p in lead], 0.011, 8, 0)
    # 매듭(+X 면): 가운데 혹 + 양옆 작은 고리 둘 · 두 가닥이 검집 면을 따라 끝 쪽으로 물결치며 늘어짐
    knot = Vector((rx(0.99) + 0.012, 0.99, sz(0.99)))
    H.lathe("SageoKnot", "OdachiSageo", [(0.0, -0.012), (0.03, -0.006), (0.034, 0.012), (0.024, 0.026), (0.0, 0.03)], 12, 1, tuple(knot), (1, 0, 0))
    for sgn in (1, -1):
        loop = [knot + Vector((0.004 + 0.012 * math.sin(a), 0.035 * math.sin(2 * a) * 0.6, sgn * (0.02 + 0.07 * math.sin(a)))) for a in H.lin(0.0, math.pi, 14)]
        H.tube("SageoLoop", "OdachiSageo", [R(*p) for p in loop], 0.011, 8, 0)
    for dz0, dz1, ln in ((0.025, 0.06, 0.52), (-0.025, -0.045, 0.44)):
        path, nrms = [], []
        for i in range(31):
            u = i / 30
            y = 0.99 + ln * u
            th = 0.5 * math.pi - (dz0 + (dz1 - dz0) * u + 0.02 * math.sin(u * 2 * math.pi)) / rz(y)
            s_, c_ = math.sin(th), math.cos(th)
            nrm = Vector((s_ / rx(y), 0.0, c_ / rz(y))).normalized()
            path.append(Vector((rx(y) * s_, y, sz(y) + rz(y) * c_)) + nrm * 0.008)
            nrms.append(nrm)
        ribbon(H, "SageoTail", "OdachiSageo", path, nrms, 0.024, 0.006)
        end = path[-1]
        H.lathe("SageoTip", "OdachiSageo", [(0.0, -0.01), (0.022, 0.0), (0.026, 0.02), (0.0, 0.032)], 10, 1, tuple(end), (0, 1, 0))


def build(H):
    skin(H, "OdachiBlade", "Steel", (196, 204, 218), 1.0, 0.26, 0.12)
    skin(H, "OdachiEdge", "Steel", (226, 238, 255), 1.0, 0.1, 0.08)
    skin(H, "OdachiIron", "BluedSteel", (40, 46, 70), 1.0, 0.35, 0.4)
    skin(H, "OdachiFittings", "Steel", (176, 184, 204), 1.0, 0.24, 0.35)
    skin(H, "OdachiWrap", "Silk", (30, 44, 92), 0.0, 0.62, 1.0)
    skin(H, "OdachiSame", "Bone", (226, 222, 208), 0.0, 0.55, 1.5)
    skin(H, "OdachiSaya", "Porcelain", (34, 74, 168), 0.0, 0.18, 0.15)
    skin(H, "OdachiSageo", "Silk", (96, 176, 255), 0.0, 0.6, 1.0)
    H.piece("Odachi", "Main")
    blade(H)
    habaki_tsuba(H)
    tsuka(H)
    H.piece("Odachi", "Off")
    saya(H)
    # 설계 단위 → ×1.3 (쥔 점 = 원점 기준)
    M = Matrix.Scale(K, 4)
    for (host, _mat), parts in H.O.PIECES.items():
        if host.startswith("Odachi_"):
            for ob in parts:
                ob.data.transform(M)
