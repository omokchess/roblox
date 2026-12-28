# -*- coding: utf-8 -*-
"""wood_town.py — 하이우드(2026-12-28): 큰 나무 다섯에 매달린 마을. wood_dress.py 가 부른다: build(P, G, kit). 틀 = models/wood_kit.py

높이 살수록 귀하다고 믿는 마을이라 집마다 높이가 다르다: 여관 150 → 대장간 175 → 잡화·약방 195 → 길드 225 → 금고 255. 흔들다리 다섯이 고리로 잇는다.
오르는 길 둘: 여관 나무를 감아 오르는 「뿌리 길」(걷기)과 장터 나무의 「두레 승강기」. 집은 줄기에 등을 대고 서서 앞마루가 마을 한가운데를 본다."""
import math
import random

import canyon_town as T
import geo_build as B
import geo_shops as SH
import mire_deep as DP
import mire_town as MT
from geo_props import FIRE

B.C.update({"wd0": (134, 106, 76), "wd1": (114, 88, 63), "wd2": (152, 122, 87), "wdD": (86, 66, 50), "wdL": (174, 141, 101), "bk0": (98, 76, 58), "bk1": (80, 61, 47), "rp0": (186, 160, 112), "rp1": (150, 126, 88),
            "hrG": (74, 98, 58), "hrG1": (62, 84, 50), "hrG2": (88, 112, 66), "hrR": (142, 76, 52), "hrR1": (122, 64, 45), "hrR2": (160, 90, 60), "hrY": (166, 124, 66), "hrY1": (144, 106, 57), "hrB": (74, 88, 92), "hrB1": (62, 74, 79), "brass": (186, 148, 80)})
W0, WP = "Wood", "WoodPlanks"
YAW = {"N": 0, "S": 180, "E": -90, "W": 90}
BROWN = ("wd0", "wd1", "wd2", "wd1")

# 큰 나무: 이름 → (p, q, 반 폭, 꼭대기, 땅, 줄기 씨앗, 마루 높이)
TREES = {"여관": (300, 1390, 42, 500, 20, 0, 150), "장터": (640, 1310, 45, 560, 20, 1, 195), "대장": (310, 1800, 40, 460, 20, 1, 175), "왕관": (650, 1740, 52, 660, 20, 0, 255), "길드": (540, 2120, 42, 520, 20, 1, 225)}
# 나무마다 옆 가지: (땅에서 높이, 어느 쪽(도: 0 = 남, 90 = 동), 틀, 배율). 마루·다리·계단을 비켜 손으로 골랐다
LIMBS = {
    "여관": [(236, 250, "A", .9), (262, 20, "B", 1), (300, 130, "A", .85), (330, 320, "B", 1), (118, 285, "C", .9)],
    "장터": [(284, 60, "A", 1), (312, 200, "A", .95), (350, 300, "B", 1.1), (376, 120, "B", 1.1), (120, 150, "B", .8), (92, 200, "C", 1)],
    "대장": [(250, 280, "A", .95), (278, 170, "B", 1.1), (300, 30, "A", .85), (110, 250, "B", .9), (128, 330, "C", 1)],
    "왕관": [(350, 80, "A", 1.15), (376, 210, "A", 1.1), (420, 320, "A", 1), (446, 140, "B", 1.2), (170, 70, "B", 1), (130, 130, "C", 1.2), (196, 330, "C", 1)],
    "길드": [(306, 90, "A", 1), (332, 230, "A", .9), (368, 340, "B", 1.1), (140, 100, "B", .9), (110, 220, "B", .8), (164, 300, "C", 1)],
}
CROWN = [(10, 118, 96), (72, 106, 118), (128, 126, 88), (190, 112, 112), (246, 120, 92), (305, 104, 124)]            # wood_kit.gi_top 의 가지 끝


def half(n, y=None):
    """줄기 반 폭(껍질 포함)"""
    _, _, r, H, g, _, d = TREES[n]
    return r * (1.06 - .2 * ((d if y is None else y) - g) / (H - g))


def giant(P, G, kit, n):
    """큰 나무 하나: 밑동 + 줄기 토막 + 우듬지 + 잎 지붕"""
    p, q, r, H, g, seed, deck = TREES[n]
    P.zone, P.group = "하이우드", n + " 나무"
    s = r / 50
    kit("V_Gi_Base_" + "AB"[seed], p, q, 0, s, y=g)
    P.box("막이", G.X(p - r * 1.06), G.X(p + r * 1.06), g - 6, g + 176 * s, G.Z(q - r * 1.06), G.Z(q + r * 1.06), "bk0", W0, t=1.0)
    rnd = random.Random(seed + 1 + 40)                                                            # gi_base 와 같은 차례로 뽑아 뿌리마다 부딪힘을 맞춘다
    for i in range(12):
        a = math.radians(i * 30 + rnd.uniform(-7, 7) + (seed + 1) * 11)
        l, h, w = rnd.uniform(94, 142), rnd.uniform(46, 96), rnd.uniform(19, 31)
        b = 50 / max(abs(math.cos(a)), abs(math.sin(a)))
        pts = [(b * .95, h * .72, w), (b + (l - 50) * .34, h * .3, w * .92), (b + (l - 50) * .7, h * .1, w * .74), (b + l - 50, -5, w * .5)]
        for (u0, z0, w0), (u1, z1, w1) in zip(pts, pts[1:]):
            th = (w0 + w1) / 2 * s * .84
            L = math.hypot(u1 - u0, z1 - z0) * s
            u, z = (u0 + u1) / 2 * s, (z0 + z1) / 2 * s
            P.put("막이", (th, th, L), (G.X(p) - u * math.cos(a), g + z, G.Z(q) + u * math.sin(a)), "bk0", W0, (math.degrees(math.atan2(z0 - z1, u1 - u0)), math.degrees(math.atan2(-math.cos(a), math.sin(a))), 0), t=1.0)
    y, st = g + 176 * s, s * .8
    top = H - 250 * st
    m = max(1, math.ceil((top - y) / (116 * s * .92)))
    for i in range(m):
        k = s * (.965 - .165 * (i + .5) / m)
        kit("V_Gi_Mid_" + "ABC"[(i + seed) % 3], p, q, 90 * ((i * 2 + seed) % 4), k, y=y + (top - y) * i / m - 1)
        P.box("막이", G.X(p - 51 * k), G.X(p + 51 * k), y + (top - y) * i / m, y + (top - y) * (i + 1) / m, G.Z(q - 51 * k), G.Z(q + 51 * k), "bk0", W0, t=1.0)
    kit("V_Gi_Top", p, q, 0, st, y=top - 2)
    for i, (a, l, h) in enumerate(CROWN):
        a = math.radians(a + 8)
        kit("V_Crown_" + "BBBBCB"[i], p - l * st * math.cos(a), q + l * st * math.sin(a), i * 60, st * (1.15, 1, 1.2, 1.05, 1.5, 1.1)[i], y=top + (44 + h) * st)
    kit("V_Crown_A", p, q, seed * 90, st * 1.12, y=top + 196 * st)
    kit("V_Crown_B", p + 12, q - 8, 45, st * .9, y=top + 238 * st)
    for h, a, k, big in LIMBS[n]:
        t = math.radians(a)
        d = half(n, g + h) - 4
        kit("V_Gi_Branch_" + k, p + d * math.sin(t), q + d * math.cos(t), a + 180, big * s, y=g + h)


# ================================================================ 마루 · 다리 · 계단
def rail(P, ax, f, a, b, y):
    """밧줄 난간(설계도 → 이미 세계 좌표). 기둥은 손으로 깎은 통나무, 위아래 두 줄"""
    n = max(1, round((b - a) / 9))
    box = lambda nm, u0, u1, w, y0, y1, c, m, **k: P.box(nm, *((u0, u1, y0, y1, f - w, f + w) if ax == "p" else (f - w, f + w, y0, y1, u0, u1)), c, m, **k)       # noqa: E731
    for i in range(n + 1):
        u = a + (b - a) * i / n
        box("난간 기둥", u - .5, u + .5, .5, y - .6, y + 4.5 + i % 3 * .2, ("wdD", "wd1")[i % 2], W0)
    for k, (h, w) in enumerate(((3.7, .24), (2.1, .18))):
        box("난간 밧줄", a, b, w, y + h, y + h + w * 2, ("rp0", "rp1")[k], "Fabric", hit=False)
    box("막이", a, b, .25, y, y + 5, "wd0", W0, t=1.0)


def deck(P, G, n, out, extra=(), gaps=()):
    """나무를 두른 널마루. out = (서, 동, 북, 남) 으로 줄기 가운데에서 뻗은 거리, extra = 덧댄 네모, gaps = 난간을 비울 자리(설계도 네모)"""
    p, q, *_, y = TREES[n]
    P.group = n + " 마루"
    h = half(n) - 1.5
    w, e, no, so = p - out[0], p + out[1], q - out[2], q + out[3]
    R = [(w, e, no, q - h), (w, e, q + h, so), (w, p - h, q - h, q + h), (p + h, e, q - h, q + h), *extra]
    X, Z = G.X, G.Z
    for k, (a, b, c, d) in enumerate(R):
        v, i = c, 0
        while v < d - .05:                                                                         # 널: 동서로 길게, 이음매 어긋나게
            t = min((3.4, 4.2, 3.0, 3.8)[(i + k) % 4], d - v)
            L, u = b - a, a
            for s in ((.37, .74, 1), (.55, 1), (.28, .66, 1))[(i + k) % 3] if L > 26 else (1,):
                P.box("마루 널", X(u) + .05, X(a + L * s) - .05, y - .9, y - (i * 7 + k) % 4 * .03, Z(v) + .05, Z(v + t) - .05, BROWN[(i * 3 + int(s * 10)) % 4], WP)
                u = a + L * s
            v, i = v + t, i + 1
        m = max(1, round((b - a) / 15))
        for i in range(m + 1):
            u = a + 1.2 + (b - a - 2.4) * i / m
            P.box("마루 장선", X(u) - .8, X(u) + .8, y - 2.6, y - .9, Z(c) + .3, Z(d) - .3, "wdD", W0)
    for i, (a, b, c, d) in enumerate(((w, e, no, no + 2), (w, e, so - 2, so), (w, w + 2, no + 2, so - 2), (e - 2, e, no + 2, so - 2))):
        P.box("마루 도리", X(a), X(b), y - 3.9, y - 2.5, Z(c), Z(d), "wd1", W0)
    for dx, dz, reach in ((-1, 0, out[0]), (1, 0, out[1]), (0, -1, out[2]), (0, 1, out[3])):       # 줄기에서 뻗친 버팀대
        for s in (-.62, 0, .62):
            L = (reach - h) * 1.25
            a = math.atan2(reach - h - 2, L)
            cx, cz = X(p) + dx * (h + (reach - h) / 2 - 1) + dz * s * h, Z(q) + dz * (h + (reach - h) / 2 - 1) + dx * s * h
            P.put("마루 버팀", (2.2, math.hypot(reach - h, L), 2.2), (cx, y - 3 - L / 2, cz), ("bk0", "bk1")[int(s != 0)], W0, (math.degrees(a) * dz, 0, -math.degrees(a) * dx), hit=False)
    ins = lambda b, u, v: b[0] < u < b[1] and b[2] < v < b[3]                                    # noqa: E731
    for a, b, c, d in R[:4] + list(extra):
        for ax, f, s, u0, u1 in (("p", c, -1, a, b), ("p", d, 1, a, b), ("q", a, -1, c, d), ("q", b, 1, c, d)):
            run = None
            k = u0
            while k < u1 + 1.01:                                                                 # 끝이 반듯한 수가 아니어도 마지막 토막을 닫는다
                at = (min(k + .5, u1 - .1), f + s * 1.2) if ax == "p" else (f + s * 1.2, min(k + .5, u1 - .1))
                on = k < u1 - .01 and not any(ins(o, *at) for o in R) and not any(ins(o, *at) for o in gaps) and not (abs(at[0] - p) < h + 2 and abs(at[1] - q) < h + 2)
                if on and run is None:
                    run = k
                if not on and run is not None:
                    if k - run > 2:
                        rail(P, ax, (Z if ax == "p" else X)(f - s * .8), (X if ax == "p" else Z)(run + .3), (X if ax == "p" else Z)(min(k, u1) - .3), y)
                    run = None
                k += 1


def bridge(P, G, name, a, b, w=11.0, sag=.045):
    """흔들다리: a, b = (p, q, 높이)"""
    P.group = name
    A, Q = (G.X(a[0]), a[2], G.Z(a[1])), (G.X(b[0]), b[2], G.Z(b[1]))
    L = math.dist(A, Q)
    yaw = math.atan2(Q[0] - A[0], Q[2] - A[2])
    sx, sz = math.cos(yaw), -math.sin(yaw)

    def at(t, o=0.0, h=0.0):
        return (A[0] + (Q[0] - A[0]) * t + sx * o, A[1] + (Q[1] - A[1]) * t - L * sag * 4 * t * (1 - t) + h, A[2] + (Q[2] - A[2]) * t + sz * o)

    def bar(nm, s, e, wide, tall, c, m, **k):
        l = math.dist(s, e)
        P.put(nm, (wide, tall, l + .15), tuple((u + v) / 2 for u, v in zip(s, e)), c, m, (-math.degrees(math.asin((e[1] - s[1]) / l)), math.degrees(yaw), 0), **k)
    n = round(L / 2.7)
    for i in range(n):
        s, e = at(i / n), at((i + 1) / n)
        bar("다리 널", tuple(v - (.45 if j == 1 else 0) for j, v in enumerate(s)), tuple(v - (.45 if j == 1 else 0) for j, v in enumerate(e)), w - (.2, .9, .5)[i % 3], .8, BROWN[i * 3 % 4], WP)
    m = max(4, round(L / 14))
    for i in range(m):
        t0, t1 = i / m, (i + 1) / m
        for o in (-w / 2, w / 2):
            for h, k, c in ((-.9, .55, "rp1"), (4, .5, "rp0"), (2.2, .3, "rp1")):
                bar("다리 밧줄", at(t0, o, h), at(t1, o, h), k, k, c, "Fabric", hit=False)
            bar("막이", at(t0, o, 2.4), at(t1, o, 2.4), .3, 5.6, "wd0", W0, t=1.0)
            if i:
                x, y, z = at(t0, o)
                P.box("다리 세로줄", x - .16, x + .16, y - .9, y + 4.2, z - .16, z + .16, "rp0", "Fabric", hit=False)
    for t, c in ((0, a), (1, b)):
        for o in (-w / 2 - .6, w / 2 + .6):
            x, y, z = at(t, o)
            P.kit("V_Rope_Post", x, c[2], z)
            P.kits[-1] += [False, name]
            P.box("막이", x - 1.2, x + 1.2, c[2], c[2] + 11, z - 1.2, z + 1.2, "wd0", W0, t=1.0)
        x, y, z = at(t, 0)
    for t in (.33, .67) if L > 200 else (.5,):                                                    # 다리 밑에 매단 등
        x, y, z = at(t, 0, -1)
        P.kit("V_Hang_Lamp", x, y, z)
        P.kits[-1] += [False, name]
        P.put("등빛", (.3, .3, .3), (x, y - 7.6, z), "amber", "SmoothPlastic", t=1.0, hit=False, light=[255, 198, 122, 44, 1])


def climb(P, G, S):
    """뿌리 길: 여관 나무를 감아 오르는 널계단(폭 12)"""
    P.group = "뿌리 길"
    X, Z = G.X, G.Z
    p, q, *_ = TREES["여관"]
    path = [("N", 388, 1502, 1308, 20, 79), ("W", 1302, 382, 218, 79, 133), ("S", 212, 1308, 1360, 133, 150)]          # (쪽, 고정 자리, 어디서, 어디까지, 낮은 곳, 높은 곳)
    seq = 0
    for d, f, a, b, lo, hi in path:
        n = round((hi - lo) / 1.18)
        s = 1 if b > a else -1
        L = abs(b - a) - (0 if d == "S" else 0)
        for i in range(n):
            u0, u1 = a + s * L * i / n, a + s * L * (i + 1) / n
            y = lo + (hi - lo) * (i + 1) / n
            c0, c1 = sorted((u0 - s * .5, u1 + s * .3))
            seq += 1
            for k, (e, g) in enumerate(((-6, -.6), (-.6, 6)) if seq % 2 else ((-6, 1.4), (1.4, 6))):
                r = (X(f + e), X(f + g), y - 1.1, y - .03 * ((seq + k) % 3), Z(c0), Z(c1)) if d in "NS" else (X(c0), X(c1), y - 1.1, y - .03 * ((seq + k) % 3), Z(f + e), Z(f + g))
                P.box("계단 널", *r, BROWN[(seq * 3 + k) % 4], WP)
        for e in (-5.2, 5.2):                                                                      # 계단 옆 귀틀과 난간
            A, E = ((f + e, a), (f + e, b)) if d in "NS" else ((a, f + e), (b, f + e))
            l = math.hypot(L, hi - lo)
            yaw = 0 if d in "NS" else 90
            pitch = math.degrees(math.atan2(hi - lo, L)) * (-1 if s > 0 else 1)
            mid = (X((A[0] + E[0]) / 2), (lo + hi) / 2, Z((A[1] + E[1]) / 2))
            for h, k, c, m, hit in ((-1.6, 1.2, "wdD", W0, True), (4.2, .5, "rp0", "Fabric", False), (2.6, .34, "rp1", "Fabric", False)):
                P.put("계단 귀틀" if hit else "난간 밧줄", (k, k, l), (mid[0], mid[1] + h, mid[2]), c, m, (pitch, yaw, 0), hit=hit)
            P.put("막이", (.4, 5, l), (mid[0], mid[1] + 2.8, mid[2]), "wd0", W0, (pitch, yaw, 0), t=1.0)
            for i in range(int(L // 11) + 1):
                u = a + s * (L - 1) * i / (L // 11) + s * .5
                y = lo + (hi - lo) * abs(u - a) / L
                x, z = (X(f + e), Z(u)) if d in "NS" else (X(u), Z(f + e))
                P.box("난간 기둥", x - .45, x + .45, y - 1.4, y + 5, z - .45, z + .45, "wd1", W0)
        for i in range(1, int(L // 26) + 1):                                                       # 받침: 땅까지 내린 기둥, 높은 데는 줄기로 뻗은 들보
            u = a + s * L * i / (L // 26 + .3)
            y = lo + (hi - lo) * abs(u - a) / L - 2
            for e in (-4.6, 4.6):
                x, z = (X(f + e), Z(u)) if d in "NS" else (X(u), Z(f + e))
                g = S.at(x, z)
                P.box("계단 기둥", x - 1.1, x + 1.1, g - 2, y, z - 1.1, z + 1.1, ("bk0", "bk1")[(i + (e > 0)) % 2], W0)
            x0, x1 = sorted((f, p + (half("여관") if f > p else -half("여관")))) if d in "NS" else (u - 1.2, u + 1.2)
            z0, z1 = (u - 1.2, u + 1.2) if d in "NS" else sorted((f, q - half("여관")))
            P.box("계단 들보", X(x0), X(x1), y - 2.6, y - .4, Z(z0), Z(z1), "wdD", W0, hit=False)
    for i, (a, b, c, d, y) in enumerate(((382, 394, 1290, 1302, 79), (206, 218, 1290, 1302, 133), (206, 236, 1360, 1378, 150))):                           # 모퉁이 참
        if i < 2:
            a, b, c, d = a - .2, b + .2, c + 5.8, d + 6.2
        for k in range(3):
            w = (b - a) / 3
            P.box("계단참", X(a + w * k) + .05, X(a + w * (k + 1)) - .05, y - 1.3, y - .02 - .03 * k, Z(c), Z(d), BROWN[k + 1], WP)
        if i < 2:
            for x in (a + 1.4, b - 1.4):
                P.box("계단 기둥", X(x) - 1.2, X(x) + 1.2, S.at(X(x), Z((c + d) / 2)) - 2, y - 1.2, Z((c + d) / 2) - 1.2, Z((c + d) / 2) + 1.2, "bk0", W0)
    for y, e, w in ((79, 393.6, (382, 394)), (133, 206.4, (206, 218))):
        rail(P, "q", X(e), Z(1296), Z(1308), y)
        rail(P, "p", Z(1296.4), X(w[0]), X(w[1]), y)
    x, z = X(206.8), Z(1369)
    rail(P, "q", x, Z(1360), Z(1378), 150)
    rail(P, "p", Z(1377.4), X(207), X(232), 150)
    for u, v, y in ((400, 1498, 20), (376, 1498, 20)):
        P.kit("V_Bough_Lamp", X(u), y, Z(v), 0, 1.15)
        P.kits[-1] += [False, "뿌리 길"]
        P.put("등빛", (.3, .3, .3), (X(u), y + 8, Z(v) - 2.6), "amber", "SmoothPlastic", t=1.0, hit=False, light=[255, 198, 122, 40, 1.1])


def lift(P, G):
    """두레 승강기: 장터 나무 동쪽. 큰 두레박이 도르래에 매달려 오르내린다(움직임 = MastLiftService)"""
    cx, cz, X, Z = G.X(722), G.Z(1340), 0.0, 0.0                                                  # 뿌리 사이 빈 골. 여는 쪽(-z) = 동쪽
    P.push(cx, 0, cz, YAW["E"])
    lo, hi = 20.2, 195.0
    P.group = "두레 틀"
    for s in (-1, 1):                                                                             # 땅에서 솟은 두 기둥과 머리 들보
        x = X + s * 12.6
        for i in range(8):
            a, b = lo - 3 + (hi + 47 - lo) * i / 8, lo - 3 + (hi + 47 - lo) * (i + 1) / 8
            P.box("두레 기둥", x - 1.5 + i % 2 * .1, x + 1.5 - i % 2 * .1, a, b, Z + 11.4 + i % 2 * .08, Z + 14.4 - i % 2 * .08, ("bk0", "bk1")[i % 2], W0)
            if i:
                P.box("기둥 밧줄 감개", x - 1.8, x + 1.8, a - 1.2, a + 1.4, Z + 11.1, Z + 14.7, "rp1", "Fabric", hit=False)
        P.box("기둥 밑돌", x - 3, x + 3, lo - 4, lo + 1.6, Z + 10.9, Z + 15.9, "rk1", "Slate")
        P.box("두레 버팀", x - 1, x + 1, hi + 28, hi + 30, Z - 2, Z + 13, "wdD", W0, hit=False)
    for i, y in enumerate((70, 122, 172)):                                                         # 줄기에 묶은 들보
        for s in (-1, 1):
            P.box("두레 들보", X + s * 12.6 - 1, X + s * 12.6 + 1, y + s, y + 2 + s, Z + 14, Z + 82 - half("장터", y) + 3, "wdD", W0, hit=False)
        P.box("두레 가로대", X - 14, X + 14, y - .4, y + 1.4, Z + 12, Z + 13.8, "wd1", W0, hit=False)
    P.box("두레 머리", X - 15, X + 15, hi + 44, hi + 46.6, Z + 11.6, Z + 14.2, "wd1", W0)
    for z in (-3.6, 3.6):
        P.box("두레 머리", X - 3, X + 16, hi + 40, hi + 42.4, Z + z - .9, Z + z + .9, "wdD", W0)
    for s in (-1, 1):
        P.box("머리 도리", X + s * 13.6 - 1, X + s * 13.6 + 1, hi + 42.2, hi + 44.4, Z - 6, Z + 14, "wd1", W0) if s > 0 else P.box("머리 도리", X - 3.4, X - 1.4, hi + 42.2, hi + 44.4, Z - 6, Z + 14, "wd1", W0)
    P.kit("V_Pulley", X + 5.4, hi + 34, Z, 0, .44)
    P.kits[-1] += [False, "두레 틀"]
    P.box("바퀴 달대", X + 4.8, X + 6, hi + 34, hi + 41, Z - 3.6, Z - 3, "wdD", W0, hit=False)
    P.box("바퀴 달대", X + 4.8, X + 6, hi + 34, hi + 41, Z + 3, Z + 3.6, "wdD", W0, hit=False)
    P.box("두레줄", X - .35, X + .35, lo + 25, hi + 34, Z - .35, Z + .35, "rp0", "Fabric", hit=False)
    P.box("두레줄", X + 11.2, X + 11.8, lo + 3, hi + 34, Z - .35, Z + .35, "rp0", "Fabric", hit=False)
    P.box("줄 매는 돌", X + 10.9, X + 15, lo - 2, lo + 3.4, Z - 2.2, Z + 2.2, "rk2", "Slate")
    for i, (a, b, c, d) in enumerate(((-13, -2, -21, -11.4), (-1.6, 10, -20, -11.4), (-8, 4, -29, -21.4))):          # 아래 타는 곳
        P.box("디딤 돌", X + a, X + b, lo - 2, lo + .5 + .04 * i, Z + c, Z + d, ("rk1", "rk2", "rk0")[i], "Slate")
    P.model("두레 승강기", ["SnowMastLift"], Rise=round(hi - lo - .8, 2), Speed=22, Title="두레 승강기", Persistent=True)
    P.put("Call_Bottom", (1, 1, 1), (X - 11, lo + 4, Z - 14), "wd0", t=1, hit=False)
    P.put("Call_Top", (1, 1, 1), (X - 11, hi + 4, Z - 14), "wd0", t=1, hit=False)
    P.model("두레 승강기/Sn3_MastLift")
    g = "두레 승강기/Sn3_MastLift"
    P.kit("V_Tub", X, lo, Z)
    P.kits[-1] += [False, g]
    for a, b, c, d, e, f in ((-10, 10, -.3, .8, -10, 10), (-10, -9, .8, 6, -10, 10), (9, 10, .8, 6, -10, 10), (-10, 10, .8, 6, 9, 10)):
        P.box("막이", X + a, X + b, lo + c, lo + d, Z + e, Z + f, "wd0", W0, t=1.0)
    P.put("칸등", (.5, .5, .5), (X, lo + 9, Z), "amber", "SmoothPlastic", t=1.0, hit=False, light=[255, 198, 122, 30, 1.2])
    P.pop()
    x0, x1, z0, z1 = cx - 10.45, cx + 10.45, cz - 10.45, cz + 10.45                                    # 두레박이 지나는 기둥 속에 걸리는 것이 없어야 한다
    rows = [r for r in P.rows if r[8] and not r[0].endswith(g)]
    a, b, _ = B.world_boxes(rows)
    bad = (a[:, 0] < x1) & (b[:, 0] > x0) & (a[:, 2] < z1) & (b[:, 2] > z0) & (b[:, 1] > lo + .1) & (a[:, 1] < hi + 25)
    return ["두레박이 걸린다 %s %s %.0f" % (r[0], r[1], lo_) for r, k, lo_ in zip(rows, bad, a[:, 1]) if k]


# ================================================================ 집
DROP = ("집_마루", "마루 도리", "말뚝", "난간", "난간 기둥", "집_디딤")


def shell(P, *a, **k):
    """늪 마을의 널벽 집(mire_town.shell)을 마루 위에: 말뚝·앞마루는 빼고 지붕을 높고 가파르게"""
    n = len(P.rows)
    top = MT.shell(P, *a, **k)
    P.rows[n:] = [r for r in P.rows[n:] if r[1] not in DROP]
    return top


def lamp(P, x, z, y=9, r=30):
    P.kit("V_Hang_Lamp", x, y + 6, z, 0, .8)
    P.kits[-1] += [False, P.group]
    P.put("등빛", (.3, .3, .3), (x, y, z), "amber", "SmoothPlastic", t=1.0, hit=False, light=[255, 198, 122, r, 1.1])


def mark(P, name, x, y, z, yaw=0, s=1.0, hit=None):
    P.kit("V_Mk_" + name, x, y, z, yaw, s)
    P.kits[-1] += [False, P.group]
    if hit:
        P.box("막이", x - hit[0], x + hit[0], y, y + hit[1], z - hit[0], z + hit[0], "wd0", W0, t=1.0)


def arm(P, x, y, z0, z1, drop=0):
    """처마 위로 내민 굵은 들보(표시를 매단다)"""
    P.box("내민 들보", x - .9, x + .9, y, y + 1.8, z0, z1, "wdD", W0, hit=False)
    P.put("들보 버팀", (1.2, abs(z1 - z0) * .8, 1.2), (x, y - abs(z1 - z0) * .22, z1 - abs(z1 - z0) * .3), "bk0", W0, (-52, 0, 0), hit=False)


def inn(P):
    W, D, H = 24, 20, 15
    top = shell(P, "여관", "Inn", W, D, H, [(-6, 8, .5, 11, "door"), (8, 7, 4.6, 10.2, "win"), (18, 5, 4.6, 10.2, "win"), (-17, 6, 4.6, 10.2, "win")], (((-6, 6, 4.6, 10.2, "win"),), ((4, 6, 4.6, 10.2, "win"),)),
                ("wd2", "wd0", "wdL", "wd0"), ("hrR", "hrR1", "hrR2", "hrR", "wdD"), 50, 4.2, porch=2, back=1, band=("wdD", "greenC"), beams=(-16, -8, 0, 8, 16))
    P.kit("F_Counter", 11, 1.1, 9, 0, 1.15)
    SH.shelf(P, 2, 21, D - 2.4, "Shelf_Pantry", "Shelf_Inn", "Shelf_Inn")
    MT.furn(P, ("Fireplace", -18.6, 6, -90), ("Hearth_Seats", -9.8, 6, 110), ("Table_Round", 12, -8, 0, .95), ("Table_Round", 3, -1, 0, .85), ("Cask_Row", -5, 17.6, 0, .9), ("Food_Hang", 6, 5, 0, .9, H - 1.8), ("Key_Board", 22.4, 8, 90, .8, 1.8), ("Tapestry", 22, -10, 90, 1, 3), ("Sconce", -22, -3, -90, .9, 7.4), ("Sconce", 22, 0, 90, .9, 7.4),
            ("Mat", -6, -15.4, 0, 1.2), ("Broom_Corner", -21, 16, -90, .9), ("Sill_Candle", 8, -17.7, 0, 1, 4.8), ("Sill_Herbs", 18, -17.7, 0, .9, 4.8), ("Wall_Pegs", -13, 18.7, 0, .7, 3), ("Wait_Bench", 0, -17.2, 180, .8))
    P.box("난로불", -17.4, -16.4, 2.2, 2.5, 5.2, 6.8, "lavaH", "Neon", hit=False, light=FIRE + [32, 1.5], fire=[4, 6])
    T.mats(P, (12, -8, 13, 10, "greenC", "linen"), (-11, 5, 10, 8, "red0", "herbY", 90))
    MT.lamps(P, H, (12, -7), (3, -2), (10, 11), (-9, 5))
    lamp(P, -11.4, -D - 2.6)
    arm(P, 13, H + 6, 0, -D - 9)
    mark(P, "Inn", 13, H + 6, -D - 7.6, 0, .78)
    P.put("등빛", (.3, .3, .3), (13, H - 3, -D - 7.6), "amber", "SmoothPlastic", t=1.0, hit=False, light=[255, 190, 110, 56, 1.8])


def store(P):
    W, D, H = 20, 18, 14
    top = shell(P, "잡화점", "Store", W, D, H, [(8, 8, .5, 11, "door"), (-4, 6, 4.6, 10.2, "Show_Store"), (-13, 6, 4.6, 10.2, "win")], (((-4, 6, 4.6, 10.2, "win"),), ((2, 6, 4.6, 10.2, "win"),)),
                ("wdL", "wd2", "wd0", "wd2"), ("hrY", "hrY1", "hrY", "wd1", "hrY1"), 46, 4.2, porch=2, back=1, band=("wdD", "ochreD"), beams=(-13, -4, 5, 13))
    P.kit("F_Counter", -9.6, 1.1, 5, 0, 1.1)
    SH.shelf(P, -17.6, 8.4, D - 2.4, "Shelf_Goods", "Shelf_Ware", "Shelf_Store")
    MT.furn(P, ("Stall_Goods", 7, 3, 0), ("Stall_Food", -9, -6, -90), ("Grain_Barrels", -2, -14.4, 180), ("Shelf_Cloth", -18, 5.6, -90, .9), ("Cargo_Pile", 13.8, 12.6, 0, .95), ("Chest", 16.4, -13, 90, .9), ("Sacks", 15.8, -6, 90, .8), ("Tool_Barrel", 16.4, 4), ("Food_Hang", -4, 3, 0, 1, H - 2.1), ("Wall_Shelf", -18, -11, -90, 1, 2),
            ("Sconce", 18, 9, 90, .9, 7), ("Sconce", -18, 0, -90, .9, 7), ("Sconce", 2, -16, 180, .9, 7.2), ("Mat", 8, -13.4, 0, 1.1), ("Broom_Corner", -17, -14.4, 180, .9))
    T.mats(P, (6, -6, 8, 6, "herbY", "red0", 90))
    MT.lamps(P, H, (8, -8), (-8, -9), (6, 9), (-10, 9))
    lamp(P, 2.6, -D - 2.6)
    arm(P, -13, H + 6, 0, -D - 9)
    mark(P, "Store", -13, H + 6, -D - 7.4, 20, .8)


def herb(P):
    W, D, H = 20, 18, 14
    top = shell(P, "약방", "Herb", W, D, H, [(-6, 8, .5, 11, "door"), (5, 6, 4.6, 10.2, "Show_Herb"), (14, 5, 4.6, 10.2, "win")], (((4, 6, 4.6, 10.2, "win"),), ((0, 6, 4.6, 10.2, "win"),)),
                ("wd0", "wd2", "wd1", "wdL"), ("hrG", "hrG2", "hrG1", "hrG", "hrG2"), 54, 4.2, porch=2, back=1, band=("wdD", "herbG"), beams=(-12, -4, 4, 12))
    P.kit("F_Counter", 9, 1.1, 4, 0, 1.1)
    SH.shelf(P, -8, 17.6, D - 2.4, "Shelf_Herb", "Herb_Cabinet", "Shelf_Goods")
    MT.furn(P, ("Still", -13.6, 13, 0), ("Alchemy_Table", -15.6, 2, -90), ("Scroll_Rack", 18, 7, 90, .85), ("Herb_Bench", -5, 2, 0), ("Herb_Rack", -6, -5, 0, 1, H - 2.1), ("Herb_Rack", 10, -4, 0, 1, H - 2.1), ("Herb_Bundles", -9, 9, 0, 1, H - 2.1), ("Herb_Bundles", 3, 8, 0, 1, H - 2.1), ("Foot_Tub", 15, -12.6, 0, .9), ("Wall_Shelf", 18, -8, 90, .9, 2.2),
            ("Sconce", 0, -15.9, 180, .9, 7.2), ("Sconce", -18, 8, -90, .9, 7.2), ("Sconce", 18, 12, 90, .9, 7.2), ("Mat", -6, -13.2, 0, 1.1), ("Broom_Corner", -17, -14, 180, .9), ("Sill_Herbs", 14, -15.7, 0, .9, 4.8))
    T.mats(P, (-5, -7, 9, 7, "herbG", "linen", 90))
    MT.lamps(P, H, (-4, -8), (9, -8), (-10, 8), (10, 9))
    lamp(P, -11.4, -D - 2.6)
    mark(P, "Herb", 15, 0, -D - 5.6, 0, .75, (4, 7))


def smithy(P):
    W, D, H = 23, 20, 14
    top = shell(P, "대장간", "Smithy", W, D, H, [(12, 8, .5, 11, "door"), (-2, 6, 4.6, 10.2, "Show_Smith"), (-12, 6, 4.6, 10.2, "Show_Iron")], (((-3, 6, 4.6, 10.2, "win"),), ()),
                ("wd1", "wdD", "wd0", "wd1"), ("wdD", "hrB1", "wdD", "hrB", "hrB1"), 44, 4.2, porch=2, back=1, cross=True, band=("rk3", "rust"), beams=(-15, -5, 5, 15))
    P.box("화덕 바닥 돌", -22, -4, 1.0, 1.5, 0, 18, "rk1", "Slate")
    MT.furn(P, ("Forge", -13, 9.4, 0, 1.2, 1.4), ("Anvil", -2, 0, -20, 1.2), ("Grindstone", -18.6, -7, -90, 1.1), ("Weapon_Rack", 21, 6, 90), ("Weapon_Rack", 21, -4, 90), ("Armor_Stand", 19.6, 14, 90), ("Smith_Bench", 4, 15.6, 0), ("Coal_Bin", -19, 0, -90), ("Tool_Barrel", 12, 16.4), ("Quench_Tub", -5, 5, 0, 1), ("Blade_Stand", -6, -16.4, 180, .9),
            ("Shelf_Smith", 13, 17.4, 0, .9), ("Sconce", -21, -3, -90, 1, 7.2), ("Sconce", 21, 1, 90, 1, 7.2), ("Sconce", 4, -18, 180, .9, 7.4), ("Mat", 12, -15.4))
    P.box("화덕숯", -14, -13, 5.0, 5.3, 6, 7, "lava", "Neon", hit=False, light=FIRE + [40, 2.2], fire=[7, 8])
    MT.lamps(P, H, (10, -8), (-4, -6), (9, 9))
    lamp(P, 17.6, -D - 2.6)
    mark(P, "Smith", -W - 5.4, 0, 6, 0, .92, (4, 40))
    P.box("굴뚝 김", -W - 6.4, -W - 4.4, 44, 45, 5, 7, "rk3", "Slate", t=1.0, hit=False, steam=1.3)
    P.put("굴뚝 이음", (7, 3.4, 3.4), (-W - 1.6, 8, 6), "copper" if "copper" in B.C else "rust", "Metal", hit=False)


def bank(P):
    W, D, H = 20, 20, 17
    top = shell(P, "금고", "Bank", W, D, H, [(0, 8, .5, 11, "door")], ((), ()), ("bk0", "wdD", "bk1", "wdD"), ("hrB", "hrB1", "wdD", "hrB", "hrB1"), 40, 3.6, porch=2, back=1, cross=True, band=("rk3", "iron2"), beams=(-13, -4.4, 4.4, 13))
    for y in (3.2, 12.6):
        for a, b, c, d in ((-W - .9, W + .9, -D - .95, -D - .5), (-W - .9, W + .9, D + .5, D + .95), (-W - .95, -W - .5, -D - .5, D + .5), (W + .5, W + .95, -D - .5, D + .5)):
            for p, q in ((a, -5.2), (5.2, b)) if c == -D - .95 else ((a, b),):
                P.box("쇠 띠", p, q, y, y + 1.2, c, d, "iron2", "Metal", hit=False)
    P.box("안_카운터", -17.8, 12, 1, 4.4, 0, 2.8, "wdD", W0)
    P.box("안_카운터 판", -17.8, 12.6, 4.1, 4.6, -.6, 3.2, "wdL", WP, hit=False)
    for x in range(-17, 12, 4):
        P.box("안_쇠살", x - .25, x + .25, 4.4, 10, 1.2, 1.7, "iron2", "Metal")
    P.box("안_쇠살대", -17.8, 12, 10, 10.7, .9, 2, "iron2", "Metal")
    P.box("금고방 벽", -18, 18, 1, H - 1, 13, 18, "bk1", W0)
    MT.furn(P, ("Vault_Door", 0, 13, 0, 1.15), ("Desk", -9, 11, 0), ("Strongbox", 14.6, 11.4), ("Strongbox", -14.9, 11.4), ("Rug", 0, -9, 90, 1.1), ("Shelf_Ledger", 18, -8, 90, .95), ("Scroll_Rack", -18, -8, -90), ("Coin_Table", -9.4, -8, -90), ("Wait_Bench", 9.2, -16.9, 180), ("Chest", -13.2, -16.6, 180, .95), ("Sconce", 18, 0, 90, 1, 7.6), ("Sconce", -18, -2, -90, 1, 7.6),
            ("Sconce", -9, 12.9, 0, 1, 8.4), ("Sconce", 9, 12.9, 0, 1, 8.4), ("Mat", 0, -15.4, 0, 1.2), ("Books_Desk", -6, 1.3, 180, 1, 4.6))
    MT.lamps(P, H, (-9, -9), (9, -9), (-7, 7), (10, 7))
    lamp(P, -6.6, -D - 2.6, 11.4)
    lamp(P, 6.6, -D - 2.6, 11.4)
    mark(P, "Bank", 14, 0, -D - 6.4, 0, .64, (5, 14))


def guild(P):
    W, D, H = 28, 21, 17
    top = shell(P, "숲 길드", "Inn", W, D, H, [(0, 8, .5, 11, "door"), (-12, 7, 4.6, 11.2, "win"), (12, 7, 4.6, 11.2, "win"), (21, 5, 4.6, 11.2, "win"), (-21, 5, 4.6, 11.2, "win")], (((0, 7, 4.6, 11.2, "win"),), ((0, 7, 4.6, 11.2, "win"),)),
                ("wd0", "wd1", "wd2", "wd0"), ("hrG1", "hrG", "hrG1", "wdD", "hrG"), 48, 4.4, porch=2, back=1, band=("wdD", "greenC"), beams=(-20, -10, 0, 10, 20))
    P.kit("F_Counter", -13, 1.1, 11, 0, 1.2)
    SH.shelf(P, -24, -4, D - 2.4, "Shelf_Ledger", "Shelf_Goods", "Shelf_Ledger")
    P.box("임무판", 4, 20, 4, 13, D - 2.5, D - 2, "wdD", WP, hit=False)
    for i, (x, y, w, h, t) in enumerate(((6.4, 10.6, 2.4, 3, 3), (9.8, 10.2, 3, 3.4, -4), (13.4, 10.8, 2.2, 2.6, 2), (17, 10.3, 3.2, 3.6, -2), (7, 6.4, 3, 3.4, -5), (11.2, 6.2, 2.4, 2.8, 4), (14.6, 6.6, 2.6, 3.2, 1), (18, 6.2, 2, 2.6, -6))):
        P.put("임무 쪽지", (w, h, .12), (x, y, D - 2.6), ("linen", "pale2", "linenD")[i % 3], "Fabric", (0, 0, t), hit=False)
    P.box("그루터기 상", 5, 19, 1.1, 4.1, -6, 6, "bk0", W0)                                          # 통나무를 켠 큰 상과 나이테
    for i, r in enumerate((6.2, 4.8, 3.2, 1.6)):
        P.box("나이테", 12 - r * 1.1, 12 + r * 1.1, 4.1, 4.16 + i * .04, -r * .9, r * .9, ("wdL", "wd0", "wdL", "wd1")[i], W0, hit=False)
    MT.furn(P, ("Weapon_Rack", -26, -8, -90), ("Weapon_Rack", -26, 6, -90), ("Armor_Stand", -24, -16, -90), ("Desk", 22, 13, 90), ("Scroll_Rack", 26, 6, 90), ("Wall_Map", 26, -9, 90, 1.1, 3), ("Chest", 22, -17, 180), ("Wait_Bench", -12, -17.8, 180), ("Table_Round", -13, -6, 0, .9), ("Mat", 0, -16.4, 0, 1.3), ("Sconce", 26, -15, 90, 1, 8), ("Sconce", -26, 14, -90, 1, 8),
            ("Sconce", -6, -19, 180, 1, 8), ("Sconce", 6, -19, 180, 1, 8))
    T.mats(P, (-13, -6, 12, 9, "greenC", "linen", 90))
    MT.lamps(P, H, (12, 0), (-13, -5), (-13, 8), (20, 11), (0, -11))
    lamp(P, -6.4, -D - 2.6)
    lamp(P, 6.4, -D - 2.6)
    mark(P, "Guild", -W + 2, 0, -D - 17.6, 0, .95, (1.6, 30))


# (집, 나무, 앞이 보는 쪽, 반 깊이)
HOUSES = [(inn, "여관", "S", 20), (store, "장터", "S", 18), (herb, "장터", "W", 18), (smithy, "대장", "E", 20), (bank, "왕관", "W", 20), (guild, "길드", "N", 21)]
STEP = {"N": (0, -1), "S": (0, 1), "E": (1, 0), "W": (-1, 0)}


def build(P, G, kit, S):
    P.zone = "하이우드"
    for n in TREES:
        giant(P, G, kit, n)
    h = {n: half(n) for n in TREES}
    deck(P, G, "여관", (68, 68, 68, h["여관"] + 62), gaps=[(230, 236, 1358, 1380), (366, 372, 1383.5, 1396.5), (268, 282, 1490, 1500)])
    deck(P, G, "장터", (h["장터"] + 58, 70, 70, h["장터"] + 58), extra=[(710, 752, 1312, 1329.4), (732.6, 752, 1329.4, 1352)], gaps=[(530, 540, 1328, 1344), (640, 656, 1408, 1420), (729, 733, 1330, 1350)])
    deck(P, G, "대장", (64, h["대장"] + 62, 64, 64), gaps=[(268, 282, 1730, 1738), (330, 346, 1862, 1870)])
    deck(P, G, "왕관", (h["왕관"] + 62, 78, 78, 78), gaps=[(640, 656, 1656, 1664), (632, 648, 1816, 1824)])
    deck(P, G, "길드", (68, 68, h["길드"] + 64, 66), gaps=[(480, 496, 2006, 2020), (582, 598, 2006, 2020)])
    y = {n: TREES[n][6] for n in TREES}
    e = {"여관": h["여관"] + 62, "장터": h["장터"] + 58, "대장": h["대장"] + 62, "왕관": h["왕관"] + 62, "길드": h["길드"] + 64}
    bridge(P, G, "다리 여관-장터", (368, 1390, y["여관"]), (640 - e["장터"], 1336, y["장터"]))
    bridge(P, G, "다리 여관-대장", (275, 1390 + e["여관"], y["여관"]), (275, 1736, y["대장"]))
    bridge(P, G, "다리 장터-왕관", (648, 1310 + e["장터"], y["장터"]), (648, 1662, y["왕관"]))
    bridge(P, G, "다리 대장-길드", (338, 1864, y["대장"]), (488, 2120 - e["길드"], y["길드"]))
    bridge(P, G, "다리 길드-왕관", (590, 2120 - e["길드"], y["길드"]), (640, 1818, y["왕관"]))
    climb(P, G, S)
    P.group = "두레 틀"
    for i, (u, v) in enumerate(((749, 1315), (749, 1349))):                                      # 두레 마루를 받치는 긴 기둥
        for k in range(7):
            P.box("두레 기둥", G.X(u) - 1.6 + k % 2 * .1, G.X(u) + 1.6 - k % 2 * .1, 16 + k * 25, min(191.4, 41 + k * 25), G.Z(v) - 1.6 + k % 2 * .1, G.Z(v) + 1.6 - k % 2 * .1, ("bk0", "bk1")[(k + i) % 2], W0)
    jam = lift(P, G)
    for f, n, face, d in HOUSES:
        P.group = f.__name__ + "_" + n
        P.group = {"inn": "여관", "store": "잡화점", "herb": "약방", "smithy": "대장간", "bank": "금고", "guild": "숲 길드"}[f.__name__]
        dx, dz = STEP[face]
        r = h[n] + d + .8
        P.push(G.X(TREES[n][0] + dx * r), TREES[n][6], G.Z(TREES[n][1] + dz * r), YAW[face])
        f(P)
        P.pop()
    return jam
