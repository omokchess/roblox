# -*- coding: utf-8 -*-
"""mine_land.py — 광산 섬 겉땅 꾸밈(2026-12-27): 바위 켜 빛깔 · 드러난 광맥 · 폐석 더미 · 잘라 둔 돌 · 채석장 선로 · 베어 낸 숲 · 길가 등 · 휴식처.
mine_build.ground() 이 부른다: build(P, S, D). 전부 손으로 적은 표. 좌표 = 섬 설계도 (p, q)(mine_plan_draw)."""
import math

import mine_plan_draw as M
import mine_skin as SKIN

X, Z = (lambda p: M.AT[0] + p), (lambda q: M.AT[1] + q)
YAW = {"N": 0, "S": 180, "E": -90, "W": 90}
# (FACE 의 부호는 바위 안쪽) 드러난 광맥: (몇째 바위, 보는 쪽, 그 면을 따라 어디, 구리 C · 금 A, 크기)
VEINS = [(35, "N", 474, "C", 1.0), (36, "N", 790, "A", 1.15), (36, "N", 722, "C", .7), (32, "S", 392, "C", 1.0), (37, "W", 936, "A", .9), (24, "E", 1006, "C", 1.2), (20, "E", 962, "A", .8), (11, "W", 566, "C", 1.1), (10, "W", 392, "A", .9),
         (27, "E", 588, "C", .9), (28, "N", 620, "A", 1.0), (29, "N", 966, "C", 1.1), (12, "E", 296, "C", .9), (31, "E", 440, "A", 1.0), (13, "E", 636, "C", 1.2), (23, "N", 808, "A", 1.0), (39, "E", 1130, "C", .9), (38, "W", 1136, "A", .9),
         (3, "S", 846, "C", 1.0), (4, "S", 1030, "A", 1.1), (1, "S", 440, "C", .9), (18, "E", 1096, "C", 1.0), (6, "W", 126, "A", .8)]
# 폐석 더미 세 꼴: 넓은 널돌을 되는대로 부려 놓은 모양 (x0, x1, z0, z1, 위) — 단은 3.2 이하라 걸어 오를 수 있다
HEAP = [[(-24, 20, -16, 15, 2.6), (-17, 23, -11, 18, 4.9), (-19, 9, -9, 11, 7.4), (-8, 15, -6, 9, 9.8), (-10, 3, -4, 6, 12.2)],
        [(-19, 22, -19, 14, 2.9), (-14, 17, -13, 19, 5.3), (-4, 19, -10, 9, 8.1), (-1, 12, -12, 3, 10.6)],
        [(-27, 25, -12, 12, 2.4), (-21, 13, -14, 8, 4.8), (0, 24, -7, 14, 5.6), (-15, 4, -9, 5, 7.7), (4, 16, -3, 9, 8.6)]]
HEAPS = [(792, 786, 0, 0, 1.0), (980, 776, 2, 0, 1.0), (560, 800, 1, 1, .9), (1010, 1222, 0, 1, .9), (548, 912, 1, 0, .8), (680, 1080, 0, 1, .8), (1300, 1146, 1, 0, .9), (1096, 1160, 0, 0, .8), (1180, 300, 1, 1, .9), (250, 640, 2, 1, .8), (330, 1234, 1, 0, .9)]
SPOIL = ("ochreD", "du3", "ochJ", "grv", "ochre", "rkW", "ochI")
# 채석장에서 네모나게 떠 놓은 돌: (p, q, 가로, 세로, 단 수, 돌림)
CUTS = [(1200, 1124, 18, 12, 2, 0), (1222, 1127, 14, 10, 1, 90), (1258, 1122, 20, 12, 3, 0), (1344, 1070, 12, 18, 2, 0), (1346, 1044, 12, 16, 1, 0), (1092, 1000, 14, 11, 1, 0), (1090, 1108, 12, 16, 2, 0), (1390, 1000, 12, 18, 1, 0), (1392, 1024, 12, 14, 2, 0), (1300, 952, 18, 11, 1, 0), (1266, 950, 16, 12, 2, 0), (940, 806, 14, 11, 1, 0)]
STUMPS = [(196, 706, 2.2), (232, 742, 1.7), (176, 734, 2.6), (252, 716, 1.9), (322, 660, 2.1), (262, 508, 1.8), (240, 480, 2.4), (320, 306, 2.0), (352, 178, 2.3), (420, 176, 1.7), (510, 160, 2.2), (650, 146, 2.0), (700, 216, 1.8), (880, 142, 2.3), (1130, 146, 1.9), (1230, 166, 2.2), (1290, 206, 1.8), (170, 786, 2.0), (500, 1120, 2.1), (560, 1010, 1.8), (466, 1190, 2.3), (820, 1196, 1.9), (740, 1214, 2.2), (1120, 1300, 2.0), (1220, 1310, 1.8), (470, 1360, 2.1), (340, 1370, 1.8)]
DEAD = [(206, 678, 0, 24), (330, 480, 1, 26), (356, 226, 2, 22), (664, 162, 0, 25), (1060, 146, 1, 27), (1300, 340, 2, 23), (1276, 540, 0, 24), (530, 1040, 1, 24), (690, 1210, 2, 20), (1080, 1286, 0, 26), (350, 1310, 1, 22), (134, 866, 2, 24)]
# 아직 안 베인 솔: (p, q, 높이)
PINES = [(196, 224, 40), (214, 208, 32), (170, 250, 44), (150, 236, 34), (148, 274, 38), (176, 290, 30), (156, 310, 42), (150, 336, 34), (300, 262, 36), (316, 280, 44), (308, 314, 32), (336, 296, 38), (338, 238, 42), (290, 338, 34), (140, 440, 38), (178, 446, 32), (310, 420, 40), (300, 446, 30)]
LAMPS = [(60, 812), (190, 812), (300, 846), (410, 862), (520, 838), (630, 838), (660, 760), (760, 838), (884, 862), (1000, 834), (1082, 760), (1084, 854), (622, 906), (552, 988), (480, 1090), (384, 1206), (386, 1310), (954, 940), (974, 1030), (908, 1092), (1020, 1032), (1080, 1052), (930, 1220), (1080, 1274), (1194, 1330), (1254, 798), (1358, 784), (1360, 610), (1340, 480), (1330, 300), (1250, 218), (1010, 190), (800, 188), (600, 208), (330, 190), (212, 330), (268, 460), (278, 580), (262, 680), (600, 1252), (800, 1200)]
WORK = [("S_Woodpile", 722, 768, 90, 1.2), ("S_Woodpile", 738, 770, 90, 1.2), ("S_Woodpile", 730, 784, 0, 1.1), ("S_Crate_Stack", 700, 772, 10, 1.2), ("V_Ore_Heap", 870, 766, 20, 2.0), ("V_Ore_Heap", 886, 774, 110, 1.5), ("V_Ore_Heap", 860, 778, 70, 1.3), ("D_Barrow", 878, 786, 40, 1.3), ("S_Woodpile", 1300, 480, 0, 1.2), ("S_Crate_Stack", 1306, 496, 80, 1.1), ("V_Ore_Heap", 238, 912, 0, 1.6), ("V_Ore_Heap", 254, 918, 60, 1.2), ("D_Barrow", 266, 922, -30, 1.2), ("S_Crate_Stack", 192, 916, 0, 1.2), ("S_Woodpile", 460, 1350, 90, 1.1), ("S_Crate_Stack", 1230, 1340, 30, 1.2), ("S_Crate_Stack", 1132, 1346, -20, 1.2)]
REST = [("Z_Canopy", 268, 270, 90, 1.2), ("Z_Mat_Set", 268, 270, 100, 1.1), ("Z_Hearth", 250, 288, 0, 1.2), ("Z_Bedroll", 286, 254, 90, 1), ("Z_Bedroll", 288, 286, 80, 1), ("Z_Tent_Low", 206, 254, 90, 1.1), ("Z_Pack_Pile", 206, 282, 20, 1.1), ("Z_Lantern_Post", 274, 236, 0, 1.2), ("Z_Lantern_Post", 214, 306, 0, 1.2),
        ("Z_Waystone", 300, 226, 0, 1.2), ("Z_Waystone", 184, 776, 0, 1.2), ("Z_Waystone", 438, 1184, 0, 1.2), ("Z_Waystone", 884, 832, 0, 1.1), ("Z_Waystone", 1086, 818, 0, 1.1), ("Z_Waystone", 886, 1156, 0, 1.1)]


def strata(P, D):
    """바위를 산과 같은 높이의 켜로 나눠 칠한다: 섬 전체가 한 산에서 깎여 나온 땅으로 보이게"""
    bands = sorted({(a, b, c, m) for n, _, a, b, c, m in D.strata() if "지하" not in n})
    out = []
    for r in P.rows:
        if r[0] != "바위/바위" or r[1] not in ("바위", "바위 밑동"):
            out.append(r)
            continue
        lo, hi = r[6][1] - r[5][1] / 2, r[6][1] + r[5][1] / 2
        y = lo
        while y < hi - .01:
            _, b, c, m = SKIN.tone(bands, 0, 0, max(y, 8))
            t = hi if hi - b < 2 else min(hi, b)
            out.append([*r[:3], m, list(D.B.C[c]), [r[5][0], round(t - y, 3), r[5][2]], [r[6][0], round((y + t) / 2, 3), *r[6][2:]], *r[7:]])
            y = t
    P.rows[:] = out


def face(P, n, side, a):
    """n 째 바위의 그 면에서 a 자리의 겉벽 (p 또는 q)"""
    x0, x1, z0, z1, _ = M.ROCK[n]
    i, s = SKIN.FACE[side]
    best = None
    for r in P.rows:
        if r[0] != "바위/바위" or r[1] == "바위 흙":
            continue
        x, y, z = r[6][:3]
        w, h, d = (v / 2 for v in r[5])
        if not (X(x0) - 2 < x - w and x + w < X(x1) + 2 and Z(z0) - 2 < z - d and z + d < Z(z1) + 2) or y + h < 20:
            continue
        b = (x - w - M.AT[0], x + w - M.AT[0], z - d - M.AT[1], z + d - M.AT[1])
        o = 2 if side in "WE" else 0
        if b[o] < a < b[o + 1] and (best is None or (b[i] - best) * s < 0):
            best = b[i]
    return best


def build(P, S, D):
    at = lambda p, q: S.at(X(p), Z(q))  # noqa: E731
    strata(P, D)
    bad = []

    def kit(name, p, q, yaw, s, y=None, hit=()):
        g = at(p, q) if y is None else y
        if g is None:
            return bad.append("바다 위 물건 %s %s" % (name, (p, q)))
        if name[0] == "V":
            P.kit(name, X(p), g, Z(q), yaw, s)
            P.kits[-1] += [False, P.group]
            P.push(X(p), g, Z(q), yaw)
            for b in hit:
                P.box("막이", *(v * s for v in b), "ir", "SmoothPlastic", t=1.0)
            P.pop()
        elif name[0] == "Z":
            import canyon_town as T
            P.push(X(p), g, Z(q))
            T.jars(P, (name, 0, 0, yaw, s))
            P.pop()
        else:
            from geo_props import street
            street(P, name, X(p), g, Z(q), yaw, s)

    P.zone, P.group = "바위", "광맥"
    for n, side, a, k, s in VEINS:
        f = face(P, n, side, a)
        if f is None:
            bad.append("광맥 붙일 벽 없음 %d %s %s" % (n, side, a))
            continue
        d = SKIN.FACE[side][1]
        p, q = (f - d * 4.5 * s, a) if side in "WE" else (a, f - d * 4.5 * s)
        g = [at(*v) for v in ((p - d * 8, a) if side in "WE" else (a, q - d * 8), (p, q))]
        kit("V_Lode_Cu" if k == "C" else "V_Lode_Au", p, q, YAW[side], s, min(v for v in g if v is not None), [(-10, 10, 0, 12, -6, 5)])
    P.group = "폐석 더미"
    for i, (p, q, k, turn, s) in enumerate(HEAPS):
        for j, (a, b, c, d, h) in enumerate(HEAP[k]):
            a, b, c, d = (c * s, d * s, a * s, b * s) if turn else (a * s, b * s, c * s, d * s)
            g = [at(p + u, q + v) for u in (a, 0, b) for v in (c, 0, d)]
            if None in g:
                bad.append("바다 위 더미 %s" % ((p, q),))
                break
            P.box("폐석", X(p + a), X(p + b), min(g) - 3, sorted(g)[4] + h * s, Z(q + c), Z(q + d), SPOIL[(i * 2 + j * 3) % 7], "Sandstone")
    P.group = "떠 놓은 돌"
    for i, (p, q, w, d, n, yaw) in enumerate(CUTS):
        w, d = (d, w) if yaw else (w, d)
        g = min(v for v in (at(p + a, q + b) for a in (-w / 2, w / 2) for b in (-d / 2, d / 2)) if v is not None)
        for j in range(n):
            o = ((0, 0), (1.6, -.9), (-1.1, 1.3))[j]
            P.box("떠 놓은 돌", X(p - w / 2 + o[0] + j), X(p + w / 2 + o[0] - j * 1.4), g + 7.4 * j - (3 if j == 0 else 0), g + 7.4 * (j + 1) - .06, Z(q - d / 2 + o[1] + j * .8), Z(q + d / 2 + o[1] - j), ("mr1", "mr2", "mr0")[(i + j) % 3], "Limestone")
    P.group = "선로"
    y = max(at(p, 990) for p in range(1144, 1348, 6))
    P.box("선로 자갈", X(1138), X(1350), y - 3, y + .35, Z(984), Z(996), "grv", "Slate")
    for i in range(13):
        kit("V_Track", 1142 + 16 * i + 2, 990, 0, 1, y + .6)
    for p, yaw in ((1140, 180), (1348, 0)):
        kit("V_Buffer", p, 990, yaw, 1, y + .35, [(-2, 5, 0, 4, -4.6, 4.6)])
    for p, load in ((1168, 1), (1180, 1), (1192, 0), (1300, 1)):
        kit("V_Cart", p, 990, 0, 1.15, y + 1.4, [(-4.6, 4.6, 0, 6, -3.4, 3.4)])
        if load:
            kit("V_Cart_Load", p, 990, 0, 1.15, y + 1.4)
    P.group = "베어 낸 숲"
    for i, (p, q, r) in enumerate(STUMPS):
        g = at(p, q)
        P.push(X(p), g, Z(q), i * 37 % 90)
        P.box("그루터기 뿌리", -r * 1.35, r * 1.2, -1.5, .7, -r * 1.1, r * 1.4, "wdD", "Wood")
        P.box("그루터기", -r, r, -1.2, 2.2 + i % 3 * .7, -r * .94, r * .94, "wd", "Wood")
        P.box("그루터기 나이테", -r * .82, r * .82, 2 + i % 3 * .7, 2.34 + i % 3 * .7, -r * .78, r * .78, "wdL", "Wood")
        P.pop()
    for p, q, k, h in DEAD:
        kit("S_Tree_" + "ABC"[k], p, q, (p * 7 + q) % 360, h / 22)
    for i, (p, q, h) in enumerate(PINES):
        g = at(p, q)
        P.push(X(p), g, Z(q), i * 29 % 90 - 45)
        P.box("솔 줄기", -1.3, 1.3, -2, h * .82, -1.3, 1.3, "wdD", "Wood")
        for j, (y0, y1, w) in enumerate(((.24, .4, .17), (.42, .56, .145), (.58, .71, .115), (.73, .84, .085), (.86, 1.0, .05))):
            o = ((.5, -.3), (-.6, .4), (.3, .6), (-.3, -.4), (0, 0))[j]
            P.box("솔잎", o[0] - w * h, o[0] + w * h, y0 * h, y1 * h, o[1] - w * h * .94, o[1] + w * h * .94, ("pine0", "pine1", "pine2")[(i + j) % 3], "Grass", hit=False)
        P.pop()
    P.group = "길가 등"
    for p, q in LAMPS:
        road = min(((math.dist((p, q), v), v) for _, w, pts in M.ROADS for v in ((a[0] + (b[0] - a[0]) * t / 20, a[1] + (b[1] - a[1]) * t / 20) for a, b in zip(pts, pts[1:]) for t in range(21))))[1]
        yaw = round(math.degrees(math.atan2(-(road[0] - p), -(road[1] - q))) / 90) * 90
        kit("V_Lamp_Post", p, q, yaw, 1.15, None, [(-1, 1, 0, 11, -1, 1)])
        g = at(p, q)
        r = math.radians(yaw)
        P.put("등_불", (.4, .4, .4), (X(p) - math.sin(r) * 3, g + 9.6, Z(q) - math.cos(r) * 3), "amber", "SmoothPlastic", t=1.0, hit=False, light=[255, 190, 116, 30, 1.0])
    P.group = "일터"
    for n, p, q, yaw, s in WORK:
        kit(n, p, q, yaw, s, None, [(-4, 4, 0, 3, -3.4, 3.4)] if n == "V_Ore_Heap" else ())
    P.group = "순례자의 휴식처"
    for n, p, q, yaw, s in REST:
        kit(n, p, q, yaw, s)
    return bad
