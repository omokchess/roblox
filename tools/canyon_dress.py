# -*- coding: utf-8 -*-
"""canyon_dress.py — 사막 협곡 꾸밈 배치표(손으로 놓는다). 틀 = models/canyon_kit.py (Z_이름), canyon_build.py 가 부른다. (2026-12-26)

자리는 설계 단위(canyon_plan_draw.py), 돌림 = 앞이 보는 쪽: N 북(-z) · E 동 · S 남 · W 서. 크기·높이는 스터드.
벽에 붙는 것(WALL)은 벽 바위가 들쭉날쭉하므로 그 자리에 곧은 바위 하나를 덧세워(바닥에서 벽 꼭대기까지) 그 앞면에 붙인다."""
import math

import numpy as np

import canyon_plan_draw as G

YAW = {"N": 0, "E": -90, "S": 180, "W": 90}
pole = lambda r, h: (-r, r, -.5, h, -r, r)  # noqa: E731
HIT = {   # 안 보이는 부딪힘 상자(x0, x1, y0, y1, z0, z1) — 앞 = -z
    "Z_Lantern_Post": [(-1.6, 1.6, -.5, 1.4, -1.6, 1.6), pole(.45, 12)], "Z_Lantern_Floor": [(-2.2, 1, 0, 3, -1, 1)], "Z_Jar_Stand": [(-5.8, 5.8, -.3, 5.8, -1.8, 1.8)], "Z_Jar_Big": [(-1.8, 1.8, 0, 5.2, -1.8, 1.8), (-3.6, -1.8, 0, 2.7, -1.6, .4)],
    "Z_Jars_Row": [(-6.6, 6.6, 0, 4, -1.2, 2)], "Z_Canopy": [(x - .4, x + .4, -.5, 10, z - .4, z + .4) for x in (-10.6, 10.6) for z in (-7.6, 7.6)], "Z_Mat_Set": [(-2, 2, 0, 1.5, -2, 2)], "Z_Bedroll": [(-5.1, -2.2, 0, 1.5, -3.6, 3.5)],
    "Z_Pack_Pile": [(-5.9, 4.6, 0, 3.6, -2.4, 1.7)], "Z_Hearth": [(-3, 3, -.2, 1.2, -3, 3), (-1.3, 1.3, 1.2, 4.2, -1.3, 1.3)], "Z_Tent_Low": [(-12, 12, -.4, 6, 5.6, 8), *((x - .3, x + .3, -.4, 7, -6.4, -5.8) for x in (-11.6, 11.6))],
    "Z_Waystone": [(-3.2, 3.2, -1, 3, -2.7, 2.7), (-1.7, 1.7, 3, 12, -1.7, 1.7)], "Z_Cairn": [(-1.5, 1.5, -.4, 4.6, -1.5, 1.5)], "Z_Pylon_High": [(-4.3, 4.3, -3, 3, -4.3, 4.3), (-3.5, 3.5, 3, 26.8, -3.5, 3.5)], "Z_Pylon_Mid": [(-4.3, 4.3, -3, 3, -4.3, 4.3), (-3.5, 3.5, 3, 15, -3.5, 3.5)],
    "Z_Pylon_Low": [(-4.3, 4.3, -3, 3, -4.3, 4.3), (-3.4, 3.4, 3, 8, -3.4, 3.4)], "Z_Guide": [(-17.5, 17.5, -1, 19, -1.3, 2)], "Z_Niche": [(-5.8, 5.8, -1, 2.6, -3.3, 1.2), (-5, 5, 2.6, 14, -1.2, 1.2)], "Z_Gate": [(-20, 20, -1, 2.2, -8, 0), (-29, 29, -1, 50, -2.2, 1.8)],
}
# ================================================================ 바닥에 놓는 것: (틀, x, z, 앞, 크기, 기울여 돌림°)
FLOOR = [
    # 순례자의 휴식처 — 서쪽 반: 그늘막 아래 찻자리 · 화덕 · 물독, 동쪽 반: 천막과 짐 · 등을 놓은 감실
    ("Z_Lantern_Post", 1924, -1311, "E", 1, 0), ("Z_Lantern_Post", 1966, -1309, "W", 1, 6),
    ("Z_Canopy", 1911, -1287, "E", 1, 0), ("Z_Mat_Set", 1911, -1287, "E", 1, 0), ("Z_Hearth", 1927, -1262, "N", 1, 20), ("Z_Jar_Stand", 1899, -1262, "E", 1, 0), ("Z_Jar_Big", 1913, -1258, "S", 1, 30), ("Z_Bedroll", 1903, -1310, "S", 1, 4), ("Z_Lantern_Floor", 1921, -1276, "S", 1, 0),
    ("Z_Tent_Low", 1987, -1297, "W", 1, 0), ("Z_Bedroll", 1988, -1300, "W", .9, 0), ("Z_Pack_Pile", 1982, -1277, "W", 1, 14), ("Z_Jars_Row", 1996, -1280, "W", 1, 0), ("Z_Hearth", 1968, -1284, "N", .9, 0), ("Z_Cairn", 1966, -1262, "N", 1, 0), ("Z_Lantern_Floor", 1994, -1262, "W", 1, 0),
    ("Z_Pylon_Mid", 1930, -1246, "S", 1, 0), ("Z_Pylon_Low", 1971, -1243, "S", 1, 0),
    # 서북 비탈
    ("Z_Lantern_Post", 1935, -1196, "E", 1, 0), ("Z_Lantern_Post", 1978, -1147, "W", 1, 0), ("Z_Lantern_Post", 1940, -1096, "E", 1, 0), ("Z_Lantern_Post", 1968, -1026, "W", 1, 0), ("Z_Lantern_Post", 1932, -962, "E", 1, 0),
    ("Z_Cairn", 1930, -1213, "N", 1.2, 10), ("Z_Cairn", 1938, -1068, "N", 1, 40), ("Z_Jar_Big", 1936, -1140, "E", 1, 0), ("Z_Bush", 1984, -1156, "N", 1.2, 0), ("Z_Bush", 1931, -1010, "N", 1.1, 60), ("Z_Bush", 1981, -1028, "N", .9, 120), ("Z_Pack_Pile", 1984, -1099, "W", 1, 0),
    # 북쪽 길: 들머리의 표지석, 벽 밑 야영지, 싸움터(2258~2362)는 비운다
    ("Z_Waystone", 2018, -1214, "W", 1.1, 8), ("Z_Lantern_Post", 2070, -1204, "S", 1, 0), ("Z_Tent_Low", 2170, -1229, "S", 1, 0), ("Z_Bedroll", 2170, -1231, "S", .9, 0), ("Z_Hearth", 2170, -1210, "N", 1, 0), ("Z_Pack_Pile", 2190, -1230, "S", 1, -10), ("Z_Jar_Big", 2151, -1236, "S", 1, 20),
    ("Z_Lantern_Post", 2206, -1204, "S", 1, 0), ("Z_Lantern_Post", 2388, -1204, "N", 1, 0), ("Z_Lantern_Post", 2478, -1206, "N", 1, 0), ("Z_Cairn", 2124, -1212, "N", 1.2, 0), ("Z_Cairn", 2522, -1238, "N", 1.1, 30), ("Z_Bush", 2042, -1167, "N", 1, 0), ("Z_Bush", 2232, -1168, "N", 1.2, 70), ("Z_Bush", 2436, -1200, "N", 1, 30), ("Z_Bush", 2392, -1244, "N", 1.1, 200),
    # 뒷길: 서쪽 끝은 막힌 문
    ("Z_Lantern_Floor", 1806, -921, "E", 1.2, 0), ("Z_Lantern_Post", 1866, -888, "N", 1, 0), ("Z_Lantern_Post", 2098, -917, "S", 1, 0), ("Z_Lantern_Post", 2210, -926, "S", 1, 0), ("Z_Lantern_Post", 2350, -895, "N", 1, 0), ("Z_Lantern_Post", 2476, -889, "N", 1, 0),
    ("Z_Cairn", 2128, -918, "N", 1.1, 0), ("Z_Bush", 1908, -885, "N", 1, 20), ("Z_Bush", 2292, -926, "N", 1.1, 90), ("Z_Bush", 2496, -886, "N", 1, 160), ("Z_Jars_Row", 1922, -884, "N", 1, 0), ("Z_Waystone", 1977, -887, "N", 1, 0),
    # 가운데 내림길
    ("Z_Lantern_Post", 2530, -1158, "E", 1, 0), ("Z_Lantern_Post", 2562, -990, "W", 1, 0), ("Z_Lantern_Post", 2560, -924, "W", 1, 0), ("Z_Lantern_Post", 2552, -818, "W", 1, 0), ("Z_Waystone", 2590, -1010, "N", 1.1, -8), ("Z_Cairn", 2532, -1098, "N", 1.1, 0), ("Z_Bush", 2521, -1090, "N", 1.2, 0), ("Z_Bush", 2562, -878, "N", 1.1, 50),
    # 네거리: 높은 탑돌 하나가 갈래 가운데, 이정표 벽, 쉬어 가는 그늘막
    ("Z_Pylon_High", 2529, -737, "N", 1.15, 0), ("Z_Guide", 2556, -702, "N", 1, 0), ("Z_Canopy", 2468, -741, "S", 1, 0), ("Z_Mat_Set", 2468, -741, "S", 1, 0), ("Z_Lantern_Post", 2479, -712, "E", 1, 0), ("Z_Lantern_Post", 2546, -790, "S", 1, 0), ("Z_Lantern_Post", 2596, -751, "W", 1, 200), ("Z_Lantern_Floor", 2537, -714, "N", 1, 0),
    ("Z_Jar_Big", 2449, -757, "E", 1, 0), ("Z_Pylon_Low", 2478, -795, "S", 1, 0), ("Z_Cairn", 2582, -790, "N", 1.1, 0), ("Z_Bush", 2443, -723, "N", 1.1, 0), ("Z_Bush", 2598, -790, "N", 1, 0),
]
# ================================================================ 벽에 붙는 것: (틀, 벽을 따라간 자리, 벽 자리, 앞, 바닥 위 높이, 크기, 덧세울 바위 폭). 앞이 N·S 면 (x, z), E·W 면 (z, x)
WALL = [
    ("Z_Niche", -1268, 2010, "W", 0, 1, 16), ("Z_Banner", 1916, -1320, "S", 34, 1.1, 14), ("Z_Banner", 1981, -1320, "S", 40, 1.3, 17),                              # 휴식처
    ("Z_Cliff_A", -1172, 1890, "E", 12, 1, 36), ("Z_Cliff_B", -1068, 1890, "E", 20, 1, 34), ("Z_Banner", -1088, 2000, "W", 48, 1.4, 18),                          # 서북 비탈
    ("Z_Cliff_B", 2130, -1250, "S", 16, 1, 34), ("Z_Cliff_A", 2188, -1160, "N", 26, 1, 36), ("Z_Banner", 2320, -1160, "N", 52, 1.5, 20),                          # 북쪽 길
    ("Z_Gate", -905, 1770, "E", 0, 1, 0), ("Z_Niche", 2030, -880, "N", 0, 1, 16), ("Z_Cliff_A", 2082, -930, "S", 24, 1, 36), ("Z_Cliff_B", 2392, -930, "S", 18, 1, 34),  # 뒷길
    ("Z_Cliff_B", -962, 2570, "W", 22, 1, 34), ("Z_Banner", -1100, 2510, "E", 46, 1.4, 18),                                                                     # 가운데 내림길
    ("Z_Banner", 2496, -790, "S", 44, 1.5, 20), ("Z_Cliff_A", 2618, -710, "N", 22, 1, 36),                                                                        # 네거리
]
# ================================================================ 벽과 벽 사이에 건 것: (틀, x, z, 뻗는 축, 바닥 위 높이, 길이 스터드)
SPAN = [
    ("Z_Cloth_Span", 1945, -1342, "x", 40, 40), ("Z_Rope_Bridge", 1945, -1018, "x", 74, 136), ("Z_Rope_Bridge", 2064, -1205, "z", 82, 112),
    ("Z_Cloth_Span", 1956, -905, "z", 46, 62), ("Z_Cloth_Span", 2110, -905, "z", 58, 62), ("Z_Cloth_Span", 2262, -905, "z", 48, 62), ("Z_Cloth_Span", 2458, -905, "z", 60, 62), ("Z_Rope_Bridge", 2545, -980, "x", 78, 88),
]
LONG = {"Z_Cloth_Span": 60, "Z_Rope_Bridge": 110}
FLAT = [(400, "mesa", 0)]                                                                                  # 덧세운 바위는 색 띠 없이 하나로


def put(P, name, X, y, Z, yaw, s):
    P.kit(name, X, y, Z, yaw, round(s, 3))
    P.push(X, y, Z, yaw)
    for b in HIT.get(name, ()):
        P.box("막이", *(v * s for v in b), "stone", "SmoothPlastic", t=1.0)
    P.pop()


def dress(P, L, banded, top):
    P.zone, P.group = "꾸밈", "바닥 물건"
    bad = []
    prop = lambda *a: put(P, *a)  # noqa: E731
    for name, x, z, f, s, turn in FLOOR:
        X, Z = G.real(x, z)
        r = 2.5 if name not in ("Z_Canopy", "Z_Tent_Low", "Z_Mat_Set") else 7
        ys = [L.at(X + a * r, Z + b * r) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))]
        if max(ys) - min(ys) > 2:
            bad.append("꾸밈 %s (%d, %d) 바닥이 %.1f 만큼 고르지 않다" % (name, x, z, max(ys) - min(ys)))
        prop(name, X, max(ys) if name in ("Z_Mat_Set", "Z_Bedroll") else sorted(ys)[2] - .1, Z, YAW[f] + turn, s)
    P.group = "벽 물건"
    rock = [r for r in P.rows if r[0].startswith("벽 ") and not r[0].startswith("벽 속")]
    for name, u, w, f, h, s, wide in WALL:
        ax, out = (0, -1 if f == "N" else 1) if f in "NS" else (1, -1 if f == "W" else 1)
        X, Z = G.real(u, w) if ax == 0 else G.real(w, u)
        c0, m = (Z, X) if ax == 0 else (X, Z)
        fl = L.base(*((m, c0 + out * 9) if ax == 0 else (c0 + out * 9, m)))
        half, tall = (wide or 58) / 2, h + 44 if name.startswith("Z_Cliff") else 62
        i, k = (0, 2) if ax == 0 else (2, 0)
        face = max([out * (r[6][k] + out * r[5][k] / 2) for r in rock if abs(r[6][i] - m) < r[5][i] / 2 + half and abs(r[6][k] - c0) < 16 and r[6][1] + r[5][1] / 2 > fl and r[6][1] - r[5][1] / 2 < fl + tall] or [out * c0]) * out
        if wide:
            face += out * .5
            e = sorted((c0 - out * 6, face))
            banded(P, "기둥", *((m - half, m + half, fl - 8, top - 2.6 - len(P.rows) * .37 % .7, *e) if ax == 0 else (*e, fl - 8, top - 2.6 - len(P.rows) * .37 % .7, m - half, m + half)), strata=FLAT)
        at = (m, face) if ax == 0 else (face, m)
        prop(name, at[0], fl + h, at[1], YAW[f], s)
    P.group = "머리 위"
    for name, x, z, ax, h, n in SPAN:
        X, Z = G.real(x, z)
        prop(name, X, L.base(X, Z) + h, Z, 0 if ax == "x" else 90, n / LONG[name])
    return bad


# ################################################################ 지상(협곡 위) ################################################################
# 2026-12-26 사용자: "협곡 윗 지형에 커다란 구조물들 놓은 건 취소" → 통바위·폐허·탑돌을 없앴다. 낮은 바위(canyon_build.OUTCROP)·야영지·표지석만
# 모래 언덕(canyon_sand.dune): (x0, x1, z0, z1, 높이, 가파른 쪽). 짓는 높이는 HEAP 배
SAND = [
    (1800, 1876, -1210, -1130, 6, "E"), (1720, 1800, -1060, -960, 7, "S"), (2016, 2070, -1316, -1264, 5, "E"), (2200, 2320, -1340, -1300, 6, "N"), (2480, 2560, -1312, -1262, 4, "W"), (2592, 2656, -1180, -1136, 4, "E"), (2800, 2862, -1180, -1110, 6, "S"),
    (2980, 3080, -1170, -1080, 7, "W"), (3226, 3300, -1110, -1020, 6, "E"), (3270, 3340, -700, -560, 6, "N"), (3272, 3340, -240, -130, 6, "E"), (2200, 2330, -1010, -942, 7, "S"), (2010, 2060, -1150, -1100, 5, "E"), (2210, 2320, -1150, -1090, 6, "N"),
    (1950, 2050, -870, -800, 7, "E"), (2080, 2150, -830, -762, 6, "S"), (2440, 2500, -866, -804, 4, "W"), (2590, 2636, -960, -880, 5, "W"), (2900, 3000, -920, -840, 7, "S"), (3190, 3252, -910, -830, 6, "W"), (2800, 2900, -698, -664, 4, "N"),
    (2300, 2350, -650, -560, 6, "W"), (2210, 2300, -420, -350, 6, "S"), (2546, 2630, -480, -390, 7, "E"), (2700, 2776, -540, -430, 6, "S"), (2560, 2636, -270, -212, 5, "N"), (2220, 2330, -60, 40, 7, "E"), (2420, 2496, 10, 84, 5, "N"), (2700, 2820, -90, -26, 6, "E"), (2980, 3060, -70, 20, 6, "W"),
    (1708, 1780, -380, -270, 6, "E"), (1710, 1780, -60, 30, 5, "S"), (2120, 2176, -696, -656, 4, "E"), (1960, 2060, -696, -656, 4, "W"), (1946, 2060, 112, 186, 6, "N"),
]
HEAP = 1.7
# 지상 길(판돌이 띄엄띄엄 남은 자취): 북쪽 모랫골에서 돌다리를 건너 대상 모랫골까지
ROADS = [
    [(2556, -1346), (2540, -1312), (2480, -1282), (2351, -1272), (2351, -1140), (2372, -1000), (2410, -945), (2410, -865), (2383, -805), (2383, -685), (2372, -560), (2346, -420), (2346, -240), (2390, -100), (2520, 24), (2800, 10), (2960, 14), (3036, 60), (3026, 104), (2984, 108)],
    [(2351, -1140), (2498, -1122), (2640, -1122), (2722, -1090), (2722, -980), (2651, -820), (2651, -690), (2664, -540), (2661, -190), (2661, -90), (2690, 22)],
]
ABOVE = [   # 지상 물건: FLOOR 와 같은 꼴
    ("Z_Waystone", 2562, -1312, "W", 1.2, 0), ("Z_Lantern_Post", 2520, -1296, "E", 1, 0), ("Z_Waystone", 3022, 126, "W", 1.2, 0), ("Z_Lantern_Post", 3050, 96, "E", 1, 0),
    ("Z_Lantern_Post", 2334, -1262, "E", 1, 0), ("Z_Lantern_Post", 2368, -1148, "W", 1, 0), ("Z_Lantern_Post", 2392, -956, "E", 1, 0), ("Z_Lantern_Post", 2427, -868, "W", 1, 0), ("Z_Lantern_Post", 2366, -802, "E", 1, 0), ("Z_Lantern_Post", 2400, -688, "W", 1, 0),
    ("Z_Lantern_Post", 2330, -332, "E", 1, 0), ("Z_Lantern_Post", 2363, -248, "W", 1, 0), ("Z_Lantern_Post", 2498, -1138, "S", 1, 0), ("Z_Lantern_Post", 2592, -1106, "N", 1, 0), ("Z_Lantern_Post", 2704, -1072, "E", 1, 0), ("Z_Lantern_Post", 2738, -988, "W", 1, 0),
    ("Z_Lantern_Post", 2634, -812, "E", 1, 0), ("Z_Lantern_Post", 2668, -698, "W", 1, 0), ("Z_Lantern_Post", 2644, -210, "E", 1, 0), ("Z_Lantern_Post", 2678, -96, "W", 1, 0),
    
    ("Z_Tent_Low", 2430, -1046, "W", 1, 0), ("Z_Bedroll", 2431, -1046, "W", .9, 0), ("Z_Hearth", 2410, -1044, "N", 1, 0), ("Z_Pack_Pile", 2430, -1024, "W", 1, 10), ("Z_Jar_Big", 2414, -1064, "W", 1, 0),
    ("Z_Canopy", 2622, -340, "E", 1, 0), ("Z_Mat_Set", 2622, -340, "E", 1, 0), ("Z_Jar_Stand", 2602, -340, "E", 1, 0), ("Z_Lantern_Floor", 2634, -318, "E", 1, 0),
    ("Z_Tent_Low", 2320, -90, "E", 1, 0), ("Z_Hearth", 2342, -88, "N", 1, 0), ("Z_Jars_Row", 2318, -112, "E", 1, 0),
    ("Z_Cairn", 2456, -1280, "N", 1.4, 0), ("Z_Cairn", 2398, -620, "N", 1.3, 30), ("Z_Cairn", 2330, -462, "N", 1.2, 0), ("Z_Cairn", 2440, -80, "N", 1.4, 60), ("Z_Cairn", 2760, 36, "N", 1.3, 0), ("Z_Cairn", 2684, -400, "N", 1.3, 0), ("Z_Cairn", 2702, -900, "N", 1.3, 0), ("Z_Cairn", 3030, 74, "N", 1.4, 20),
    ("Z_Bush", 2390, -1286, "N", 1.3, 0), ("Z_Bush", 2300, -1284, "N", 1.2, 80), ("Z_Bush", 2196, -1086, "N", 1.4, 20), ("Z_Bush", 2340, -1072, "N", 1.2, 140), ("Z_Bush", 2440, -960, "N", 1.3, 0), ("Z_Bush", 2310, -830, "N", 1.3, 60), ("Z_Bush", 2370, -640, "N", 1.1, 200), ("Z_Bush", 2310, -520, "N", 1.4, 0),
    ("Z_Bush", 2392, -512, "N", 1.2, 90), ("Z_Bush", 2690, -612, "N", 1.2, 0), ("Z_Bush", 2676, -1128, "N", 1.3, 40), ("Z_Bush", 2750, -860, "N", 1.3, 0), ("Z_Bush", 2650, -60, "N", 1.2, 120), ("Z_Bush", 2858, 34, "N", 1.3, 0), ("Z_Bush", 2954, 34, "N", 1.2, 70), ("Z_Bush", 2330, -210, "N", 1.3, 0), ("Z_Bush", 1820, -1100, "N", 1.3, 0), ("Z_Bush", 1930, -790, "N", 1.3, 30),
]


def surface(P, top, L, N, world_boxes, STONES, swells):
    """지상: 협곡 벽 위와 지하 유적 위를 한 장으로 덮는 모래. 벼랑 끝은 모래가 바위 밑으로 꺼져 맨 바위 테가 남는다"""
    bad, s0 = [], top - 1.4
    prop = lambda *a: put(P, *a)  # noqa: E731
    mask = L.land & ~L.walk
    roof = mask & False
    for i in range(L.nx):
        for j in range(L.nz):
            x, z = G.X0 + (i + .5) * 10, G.Z0 + (j + .5) * 10
            roof[i, j] = L.walk[i, j] and any(b[0] < x < b[1] and b[2] < z < b[3] for b in G.ROOF)
    mask |= roof
    M, high = np.array(L.four(mask)), np.any(L.four(L.high), 0)
    rim = M.any(0) & ~M.all(0)
    base = np.full(rim.shape, s0)
    SW = [N.swell(*v) for v in swells]
    for i, j in np.argwhere(M.any(0)):
        x, z = G.X0 + i * 10, G.Z0 + j * 10
        base[i, j] += sum(f(x, z) for f, b, _ in SW if b[0] < x < b[1] and b[2] < z < b[3])
        e = math.sin(i * 12.9898 + j * 78.233) * 43758.5453 % 1
        if high[i, j]:
            base[i, j] = L.sand.node(2 * i, 2 * j)[1]                                            # 골 끝과 꼭 맞물린다
        elif rim[i, j]:
            base[i, j] = top - 5.2 + 1.2 * e
        elif rim[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any() and not high[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any():
            base[i, j] = s0 + (base[i, j] - s0) * .35 - 2.4 * e * e
    S = N.Sheet(mask, base, [N.dune(*v[:4], v[4] * HEAP, v[5]) for v in SAND], rim, .55, fine=False)
    P.zone, P.group = "지상", "모래"
    S.build(P, top - 5)
    lo, hi, _ = world_boxes([r for r in P.rows if r[1] != "모래" and r[7] < 1])
    k = (hi[:, 1] > top - 6) & (hi[:, 1] < top + 3)
    lo, hi = lo[k], hi[k]

    def at(X, Z, r=.6):
        on = (lo[:, 0] <= X + r) & (hi[:, 0] >= X - r) & (lo[:, 2] <= Z + r) & (hi[:, 2] >= Z - r)
        v = [q for q in (S.at(X, Z), hi[on, 1].max() if on.any() else None) if q is not None]
        return max(v) if v else None
    P.group = "길돌"
    for r in ROADS:
        i = 0
        for (ax, az), (bx, bz) in zip(r, r[1:]):
            (ax, az), (bx, bz) = G.real(ax, az), G.real(bx, bz)
            n = max(1, ((bx - ax) ** 2 + (bz - az) ** 2) ** .5)
            t, yaw = 6.0, math.degrees(math.atan2(bx - ax, bz - az))
            while t < n - 4:
                for l, q, ln in STONES[(i * 5 + 2) % len(STONES)]:
                    m = (l + q) / 2
                    X, Z = ax + (bx - ax) * t / n + (bz - az) / n * m, az + (bz - az) * t / n - (bx - ax) / n * m
                    lay, y = S.tilt(X, Z, yaw, q - l, ln), at(X, Z)
                    if lay and lay[3] < .25 and abs(lay[1]) + abs(lay[2]) < 9 and y - lay[0] < .05:
                        P.put("길돌", (q - l, 1.4, ln), (X, lay[0] - .7 + .22 + .1 * (i % 3), Z), ("flag", "flagD", "flagL")[(i + int(l)) % 3], "Slate", (lay[1], yaw + (i * 7 % 9 - 4) * 1.3, lay[2]))
                t += 7.6
                i += 1
    P.group = "물건"
    for name, x, z, f, s, turn in ABOVE:
        X, Z = G.real(x, z)
        r = 2.4 if name not in ("Z_Canopy", "Z_Tent_Low", "Z_Mat_Set") else 7
        ys = [at(X + a * r, Z + b * r) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))]
        if None in ys or max(ys) - min(ys) > 2.6:
            bad.append("지상 %s (%d, %d) 자리가 고르지 않다 %s" % (name, x, z, [v and round(v - s0, 1) for v in ys]))
            continue
        prop(name, X, max(ys) if name in ("Z_Mat_Set", "Z_Bedroll") else sorted(ys)[1] - .1, Z, YAW[f] + turn, s)
    return S, bad
