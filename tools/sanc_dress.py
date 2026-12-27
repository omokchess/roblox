# -*- coding: utf-8 -*-
"""sanc_dress.py — 탑의 성역 3판: 문 · 열주 · 떨어진 탑 토막 · 새 탑 · 고리 마을 일곱 채 · 순례단 야영지 · 등 (2026-12-28). sanc_build.py 가 부른다: build(P, at, D).

전부 손으로 적은 자리 표. 좌표 = 설계도 (p, q). 틀 = models/sanc_kit.py (V_*), 옛 폐허 틀 = ServerStorage.RuinsKit (models/build_ruins.py)."""
import math

import numpy as np

import geo_build as B
import geo_shops as SH
import mine_town as TOWN
import sanc_plan as M
from geo_props import street
from mire_town import furn

LI, SL = "Limestone", "Slate"
YAW = {"N": 0, "S": 180, "E": -90, "W": 90}
WARM = (255, 206, 144)
HIT = {   # 새 틀의 안 보이는 부딪힘 상자 (x0, x1, 밑, 위, z0, z1), 앞 = -z
    "V_Pier_A": [(-8, 8, -1, 3, -8, 8), (-5.6, 5.6, 3, 58, -5.6, 5.6)], "V_Pier_B": [(-8, 8, -1, 3, -8, 8), (-5.6, 5.6, 3, 36, -5.6, 5.6)], "V_Pier_C": [(-8, 8, -1, 3, -8, 8), (-5.6, 5.6, 3, 16, -5.6, 5.6)],
    "V_Pier_Beam": [(-20, 20, 0, 8.8, -6, 6)], "V_Beam_Fallen": [(-1.6, 19, -1, 6.6, -5, 5), (-20, -5, -1, 6.6, -4, 9)],
    "V_Gate_West": [(-56, -18, -1, 92, -16, 16), (18, 56, -1, 78, -16, 16), (-24, 24, 58, 74, -8, 8)], "V_Gate_Small": [(-31, -12.4, -1, 42, -10, 10), (12.4, 31, -1, 42, -10, 10), (-21, 21, 38, 48, -9, 9)],
    "V_Monument": [(-15, 15, -1, 3, -7.4, 7.4), (-8.6, 8.6, 3, 34, -3, 3)], "V_SLamp": [(-1.6, 1.6, 0, 12, -1.6, 1.6)], "V_SBench": [(-4.5, 4.5, 0, 2.5, -1.5, 1.5)],
    "V_Sled": [(-5.4, 5.4, 0, 9, -7, 7)], "V_Blocks_A": [(-10.5, 17, 0, 6, -6.6, 7)], "V_Blocks_B": [(-7, 7, 0, 15, -4.6, 4.6), (7, 15, 0, 6, 0, 8)], "V_Nail": [(-2, 2, 0, 22, -7, 1)], "V_SBanner": [(-1.6, 1.6, 0, 22, -1.6, 1.6)], "V_Porch": [(-1.8, 1.8, 0, 13, -1.8, 1.8)],
    "V_SCrane": [(-10, -6, 0, 8, -8, 7), (6, 10, 0, 8, -8, 7), (-6, 6, 4, 10, 3.6, 7), (-4, 4, 6, 13, -22, -15)],
    "V_Scaffold": [*((-17, 17, z + 1.2, z + 1.8, -6.2, 6.2) for z in (41.2,)), (-9.6, 16.6, 14.6, 15.2, -6.2, 6.2), (-16.6, 9.6, 28.6, 29.2, -6.2, 6.2), *((x - .8, x + .8, 0, 44, z - .8, z + .8) for x in (-15, -5, 5, 15) for z in (-5, 5))],
}
OLD = {"Col_Big", "Col_Big_B", "Col_Big_C", "Col_Drums", "Lintel_Big", "Gate_A", "Gate_B", "Arcade_A", "Arcade_B", "Arcade_C", "Arcade_Pier", "Shrine_Pavilion", "Shrine_Tower", "Stele_Big", "Altar_Big", "Brazier_Big", "Ruin_Room_A", "Ruin_Room_B", "Edge_Wall_A", "Edge_Wall_B", "Edge_Tower", "Chunk_Tower_A", "Chunk_Tower_B"}

# ================================================================ 자리 표: (틀, p, q, 돌림[, 배율, 땅에서 더한 높이])
GATES = [("V_Gate_West", 203, 700, 90), ("V_Gate_Small", 600, 166, 0), ("V_Gate_Small", 1226, 700, 90), ("V_Gate_Small", 700, 1226, 180)]
# 서문 참배로의 네모 기둥: 북쪽 줄은 거의 성하고, 남쪽 줄은 하나가 부러져 들보가 떨어졌다
WAYS = [
    ("V_Pier_A", 258, 660, 0), ("V_Pier_A", 298, 660, 0), ("V_Pier_A", 338, 660, 0), ("V_Pier_B", 378, 660, 0), ("V_Pier_Beam", 278, 660, 0, 1, 57.8), ("V_Pier_Beam", 318, 660, 0, 1, 57.8),
    ("V_Pier_A", 258, 740, 0), ("V_Pier_C", 298, 740, 90), ("V_Pier_A", 338, 740, 0), ("V_Pier_A", 378, 740, 0), ("V_Pier_Beam", 358, 740, 0, 1, 57.8), ("V_Beam_Fallen", 292, 768, 12),
    # 북문 길: 큰 기둥 두 줄
    ("V_Pier_A", 572, 206, 90), ("V_Pier_A", 572, 246, 90), ("V_Pier_B", 572, 286, 180), ("V_Pier_Beam", 572, 226, 90, 1, 57.8), ("V_Pier_C", 628, 206, 0), ("V_Pier_A", 628, 246, 90), ("V_Pier_A", 628, 286, 90), ("V_Pier_Beam", 628, 266, 90, 1, 57.8), ("V_Pier_A", 628, 350, 0), ("V_Pier_B", 572, 350, 90),
    # 동문 길
    ("V_Pier_A", 1190, 664, 0), ("V_Pier_B", 1104, 664, 90), ("V_Pier_A", 1064, 664, 0), ("V_Pier_C", 1190, 736, 0), ("V_Pier_A", 1104, 736, 0), ("V_Pier_A", 1064, 736, 0), ("V_Pier_Beam", 1084, 736, 0, 1, 57.8),
    # 남문 길
    ("V_Pier_A", 664, 1190, 90), ("V_Pier_B", 664, 1110, 0), ("V_Pier_A", 664, 1070, 90), ("V_Pier_A", 736, 1190, 0), ("V_Pier_A", 736, 1110, 90), ("V_Pier_A", 736, 1070, 90), ("V_Pier_Beam", 736, 1090, 90, 1, 57.8),
]
# 회랑(칸 24, 줄 끝에는 끝 기둥): (줄 방향, 처음 p, q, 칸 상태)
ARCADES = [("p", 214, 181, "AABA"), ("q", 211, 196, "ABA"), ("p", 196, 418, "AABCAAB"), ("q", 183, 316, "BAAC"), ("p", 520, 164, "."), ("q", 828, 176, "AACAAB"), ("p", 664, 366, "ABAAC"), ("q", 1228, 560, "CAB"), ("p", 1042, 832, "AAC"), ("q", 574, 1016, "AAB"), ("p", 758, 1014, "BA"), ("q", 172, 976, "ABC")]
COURT = [
    # 부러진 회랑
    ("Col_Big", 344, 184, 0), ("Col_Big_B", 344, 286, 40), ("Col_Big", 396, 178, 0), ("Col_Big_C", 396, 274, 20), ("Col_Drums", 366, 394, 80), ("Stele_Big", 330, 322, 0), ("Col_Big_B", 344, 346, 90), ("Brazier_Big", 372, 346, 0), ("Altar_Big", 364, 232, 90),
    # 북쪽 앞마당: 신전 하나와 비석들
    ("Shrine_Pavilion", 742, 236, 90), ("Stele_Big", 666, 190, 60), ("Stele_Big", 668, 292, 100), ("Brazier_Big", 690, 204, 0), ("Brazier_Big", 690, 268, 0), ("Ruin_Room_A", 536, 200, 90), ("Col_Big_B", 526, 356, 0), ("Col_Big_C", 770, 324, 30),
    # 떨어진 탑 곁
    ("Chunk_Tower_B", 1140, 226, 8), ("Stele_Big", 1236, 268, 90), ("Col_Drums", 1150, 408, 24), ("Col_Big_B", 1236, 400, 0),
    # 동쪽 앞마당
    ("Shrine_Tower", 1080, 596, 90), ("Ruin_Room_A", 1062, 788, 0), ("Stele_Big", 1016, 640, 90), ("Brazier_Big", 1036, 790, 0), ("Col_Big_C", 1216, 824, 0), ("Col_Drums", 1170, 580, 60),
    # 남쪽 앞마당
    ("Ruin_Room_B", 796, 1088, 90), ("Ruin_Room_A", 800, 1206, 0), ("Stele_Big", 604, 1200, 180), ("Col_Drums", 596, 1172, 10), ("Col_Big_C", 576, 1226, 0), ("Brazier_Big", 676, 1212, 0), ("Brazier_Big", 724, 1212, 0),
    # 야영지: 떨어진 탑 조각을 허문다
    ("Chunk_Tower_A", 372, 1198, 0), ("Col_Big_C", 176, 1220, 0),
    # 둘레 길의 무너진 담
    ("Edge_Wall_A", 150, 560, 0), ("Edge_Wall_B", 1254, 420, 4), ("Edge_Tower", 1256, 610, 90), ("Edge_Wall_B", 1286, 700, 90, .01), ("Edge_Wall_A", 560, 1262, 90), ("Edge_Wall_B", 156, 880, 0), ("Edge_Wall_A", 744, 142, 88), ("Edge_Tower", 1246, 180, 180),
]
COURT = [c for c in COURT if len(c) < 5]
# 가라앉은 열주: 물 밑 바닥(6)에 선 옛 기둥들. 들보는 성한 기둥 둘 위에만
POOL = [
    ("Col_Big", 996, 1002, 0), ("Col_Big", 1026, 1002, 0), ("Lintel_Big", 1011, 1002, 0, 1, 45.6), ("Col_Big_B", 1056, 1000, 30), ("Col_Big_C", 996, 1032, 0), ("Col_Big", 1166, 1000, 0), ("Col_Big", 1196, 1000, 0), ("Lintel_Big", 1181, 1000, 0, 1, 45.6), ("Col_Big_B", 1224, 1000, 80), ("Col_Big", 1224, 1034, 0),
    ("Col_Big", 1000, 1116, 0), ("Col_Big", 1000, 1146, 0), ("Lintel_Big", 1000, 1131, 90, 1, 45.6), ("Col_Big_B", 1000, 1180, 0), ("Col_Big", 1030, 1146, 0), ("Col_Big_C", 1030, 1180, 50), ("Col_Big", 1066, 1190, 0), ("Col_Big_B", 1034, 1214, 10), ("Col_Drums", 1068, 1216, 4),
    ("Col_Big", 1170, 1190, 0), ("Col_Big", 1200, 1190, 0), ("Lintel_Big", 1185, 1190, 0, 1, 45.6), ("Col_Big_B", 1226, 1124, 0), ("Col_Big", 1196, 1134, 0), ("Col_Big_C", 1226, 1160, 0), ("Col_Big_C", 1172, 1218, 0), ("Col_Drums", 1214, 1212, 86), ("Col_Big_B", 1160, 1040, 0), ("Col_Big_C", 1070, 1016, 0),
]
CAMP = [
    ("V_SBanner", 384, 1030, 90), ("V_SBanner", 306, 1098, -90), ("V_SBanner", 190, 1080, 180), ("V_SBanner", 290, 1200, 0), ("V_SBanner", 356, 956, 180), ("V_SBanner", 420, 1112, -90), ("V_Scaffold", 392, 1174, 180), ("V_SCrane", 324, 1186, -90), ("V_Sled", 400, 1090, 100), ("V_Sled", 366, 1068, 80), ("V_Blocks_A", 412, 1040, 90), ("V_Blocks_B", 324, 1222, 0), ("V_Blocks_A", 410, 1216, 0),
    ("V_Nail", 182, 1100, 200), ("V_Nail", 180, 1140, 260), ("V_Nail", 182, 1184, 300), ("V_Nail", 240, 1204, 0), ("V_Nail", 280, 1078, 160), ("O_Camp_Fire", 236, 1010, 0, 1.2), ("O_Camp_Tent", 200, 990, 60), ("O_Camp_Tent", 270, 984, -40), ("O_Camp_Tent", 206, 1036, 120), ("Z_Tent_Low", 270, 1040, -70, 1.1), ("Z_Pack_Pile", 252, 978, 20, 1.1), ("Z_Bedroll", 220, 1012, 90), ("Z_Bedroll", 252, 1020, 60),
    ("S_Crate_Stack", 300, 1010, 12), ("S_Barrel", 294, 1000, 0), ("S_Barrel", 290, 1016, 0, 1.1), ("S_Woodpile", 230, 972, 0, 1.1), ("S_Crate", 188, 1012, 20),
]
# 허무는 자리: 탑 밑동 북동쪽(기단 높이 13)
BREAK = [("V_Scaffold", 800.5, 599.5, -45), ("V_SCrane", 838, 646, 90), ("V_Blocks_A", 836, 612, 90), ("V_Blocks_B", 776, 556, 0), ("V_Nail", 800, 566, 215), ("V_Nail", 838, 584, 235), ("V_Nail", 848, 556, 225), ("V_SBanner", 850, 632, -90), ("V_Sled", 750, 554, 90), ("S_Crate_Stack", 846, 600, 10)]
# 등 (p, q)
LAMPS = [(40, 676), (40, 724), (96, 676), (96, 724), (582, 40), (582, 84), (1078, 50), (1078, 110), (1040, 150), (1370, 684), (1310, 716), (1280, 684), (716, 1370), (684, 1310), (716, 1286),
         (438, 480), (438, 520), (438, 610), (438, 650), (438, 750), (438, 800), (438, 900), (486, 962), (590, 962), (660, 962), (740, 962), (800, 962), (900, 962), (962, 910), (962, 800), (962, 740), (962, 660), (962, 600), (962, 500), (900, 438), (730, 438), (660, 438), (560, 438), (480, 438),
         (410, 340), (420, 306), (480, 306), (540, 326), (590, 300), (1046, 216), (1074, 446), (1050, 484), (1126, 560), (1156, 640), (1130, 760), (1130, 826), (1160, 880), (1100, 936), (1160, 940), (1270, 960), (1270, 1040), (1254, 1100), (954, 1040), (944, 1120), (926, 1174), (880, 1132), (770, 1132), (620, 1152), (520, 1132), (450, 1168), (350, 1120), (330, 1020), (400, 976), (236, 672), (236, 728), (416, 672), (416, 728)]
BENCH = [(464, 566, 90), (464, 660, 90), (464, 850, 90), (560, 936, 0), (650, 936, 0), (756, 936, 0), (936, 840, -90), (936, 560, -90), (840, 464, 180), (650, 464, 180), (560, 464, 180), (228, 690, -90), (412, 690, 90), (700, 186, 0), (1176, 684, 0), (560, 1160, 90)]
# 밀려 올라온 판: (p, q, 가로, 세로, 두께, 앞뒤 기울기, 좌우 기울기, 빛깔)
SHARD = [(806, 336, 26, 18, 4, 24, 8, "st1"), (784, 350, 18, 14, 3.4, -18, 12, "st2"), (512, 262, 16, 22, 3.6, 8, 26, "st0"), (1006, 224, 18, 26, 4, 10, -28, "st1"), (1216, 214, 24, 16, 4, 22, 10, "st2"), (1200, 398, 20, 16, 3.6, -24, 6, "st0"),
         (1238, 744, 16, 26, 4, -6, 26, "st2"), (606, 1018, 18, 14, 3.2, 20, -8, "st1"), (850, 1184, 22, 16, 3.6, -8, 22, "st0"), (180, 1196, 14, 20, 3.4, 6, -24, "st1"), (404, 560, 20, 14, 3.2, 0, 0, "st1"), (322, 374, 14, 18, 3.2, -8, 20, "st0"), (420, 392, 16, 20, 3.4, 12, 18, "st1"),
         (180, 790, 22, 16, 4, -20, 12, "st1"), (188, 612, 18, 20, 3.6, 16, -16, "st2"), (930, 1260, 16, 18, 3, 14, 12, "st2"), (1270, 1250, 20, 18, 3.4, -14, -14, "st0")]
SHARD = [s for s in SHARD if s[5] or s[6]]
REST = [("Z_Canopy", 272, 622, 90, 1.1), ("Z_Mat_Set", 272, 622, 100, 1.0), ("Z_Hearth", 252, 634, 0, 1.1), ("Z_Bedroll", 290, 612, 90), ("Z_Bedroll", 292, 632, 80), ("Z_Pack_Pile", 240, 612, 20, 1.0), ("Z_Waystone", 232, 642, 0, 1.2)]


# ================================================================ 집
def tiers(P, x0, x1, z0, z1, y0, y1, seed, front=(), side=(), light=True):
    """돌로 쌓은 윗덩이: 줄눈 쌓기 + 처마돌. front = 앞창 x, side = 옆창 [(-1|1, z)]"""
    cx, cz, w, d = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2
    P.box("윗덩이", x0, x1, y0 - .2, y1, z0, z1, "mr3", LI)
    P.push(cx, y0 - .3, cz)
    for k, (yaw, half, dep) in enumerate(((0, w, d), (180, w, d), (90, d, w), (-90, d, w))):
        P.push(0, 0, 0, yaw)
        TOWN.clad(P, half, dep, [], y1 - y0 + .2, y1 - y0 + .2, seed + k)
        P.pop()
    P.pop()
    P.box("처마돌", x0 - 1.8, x1 + 1.8, y1 - .1, y1 + 1.3, z0 - 1.8, z1 + 1.8, "st0", LI)
    P.box("처마돌", x0 - .9, x1 + .9, y1 + 1.3, y1 + 2.4, z0 - .9, z1 + .9, "st2", LI)
    for x in front:
        P.kit("V_SWindow", x, y0 + 2, z0 - .5, 0, 1)
    for s, z in side:
        P.kit("V_SWindow", x0 - .5 if s < 0 else x1 + .5, y0 + 2, z, 90 if s < 0 else -90, 1)
    return y1 + 2.4


def house(P, label, door, W, D, H, front, sides, cols, seed, beams):
    """고리 마을 집: 떨어진 탑 돌로 쌓은 벽, 앞에는 네모 기둥과 들보, 지붕은 넓은 돌판. 앞 = -z"""
    n = len(P.rows)
    top = TOWN.shell(P, label, door, W, D, H, front, sides, stone=H, beams=beams, band=("st3", "st4"), over=1.4, seed=seed)
    out = []
    for r in P.rows[n:]:
        if r[1] in ("집_지붕", "집_지붕 턱", "집_도리"):
            r[4], r[3] = list(B.C[{"집_지붕": ("st2", "st3", "st4", "st3")[len(out) % 4], "집_지붕 턱": "st1", "집_도리": "st0"}[r[1]]]), LI
        if r[1] in ("집_문 처마", "집_까치발", "집_들보 끝"):
            continue
        out.append(r)
    P.rows[n:] = out
    P.kits[:] = [k for k in P.kits if k[1] != "V_Lamp_Bracket"]
    z = -D - 4.6                                                                              # 앞 기둥 줄
    a, b = cols[0], cols[-1]
    P.box("집_기단 앞", a - 3, b + 3, -1, .44, -D - 7.4, -D - 1.2, "st1", LI)
    for x in cols:
        P.kit("V_Porch", x, .44, z, 0, round((H - .6) / 13, 3))
        P.box("막이", x - 1.8, x + 1.8, .4, H, z - 1.8, z + 1.8, "ir", "SmoothPlastic", t=1.0)
    P.box("앞 들보", a - 2.6, b + 2.6, H - .2, H + 1.9, -D - 6.8, -D - .6, "st1", LI)
    P.box("앞 들보 갓", a - 3.4, b + 3.4, H + 1.9, H + 3.2, -D - 7.6, -D + .4, "st0", LI)
    for i, x in enumerate(np.arange(a, b + .1, 3.4)):
        P.box("들보 새김", x - .7, x + .7, H + .2, H + 1.6, -D - 7.04, -D - 6.7, "st3", LI, hit=False)
    for c, w, lo, hi, k in front:
        if k == "door":
            for s in (-1, 1):
                P.kit("V_SLamp_Wall", c + s * 6.8, 9.2, -D - .55, 0, 1)
                TOWN.glow(P, c + s * 6.8, 9.6, -D - 5, 16, .4, WARM)
    return top


def mark(P, name, x, y, z, s, yaw=0):
    P.kit("V_Mark_" + name, x, y, z, yaw, s)
    P.box("막이", x - 5 * s, x + 5 * s, y, y + 9 * s, z - 2 * s, z + 2 * s, "ir", "SmoothPlastic", t=1.0)
    TOWN.glow(P, x, y + 6 * s, z - 7 * s, 30, .8, WARM)


def lights(P, H, *at):
    for x, z in at:
        P.kit("V_Lamp_Hang", x, H - .85, z, 0, .9)
        TOWN.glow(P, x, H - 5, z, 26, .85, WARM)


def inn(P):
    W, D, H = 34, 24, 15
    top = house(P, "순례 여관", "Inn", W, D, H, [(0, 8, .5, 11, "door"), (-14, 7, 4.8, 10.8, "win"), (14, 7, 4.8, 10.8, "win"), (-26, 6, 4.8, 10.8, "win"), (26, 6, 4.8, 10.8, "win")], (((0, 6, 4.8, 10.8, "win"),), ((-8, 6, 4.8, 10.8, "win"),)), (-30, -18, -7, 7, 18, 30), 1, (-24, -12, 0, 12, 24))
    t = tiers(P, -31, 31, -14, 22, top, top + 13, 2, (-24, -12, 12, 24), ((-1, 4), (1, 4)))
    mark(P, "Kettle", 0, top + .7, -19, 1.5)
    tiers(P, 18, 27, 8, 17, t, t + 8, 3)
    P.box("굴뚝 구멍", 20, 25, t + 9.6, t + 10.7, 10, 15, "stK", SL, steam=1)
    SH.shelf(P, -31, -8, D - 2.4, "Shelf_Inn", "Shelf_Pantry", "Shelf_Inn")
    furn(P, ("Counter", -25, 10, 0, 1.1), ("Counter", -13, 10, 0, 1), ("Cask_Row", 0, 21.4), ("Fireplace", 32, 4, 90, 1.25), ("Hearth_Seats", 22, 4, -100), ("Table_Long", -18, -8, 0, 1), ("Table_Long", 14, -12, 0, 1), ("Table_Round", -28, -2, 0, .9), ("Table_Round", 5, 4, 0, .95), ("Bed", 13, 17.6, 0, 1), ("Bed", 22, 17.6, 0, 1), ("Wardrobe", 30, 20, 0, .9),
         ("Key_Board", -32, 12, -90, .8, 1.8), ("Pack_Heap", -28, -18.6, -40), ("Wait_Bench", 26, -20, 180), ("Wall_Pegs", 9, -22, 180, 1.0), ("Tapestry", -32, -12, -90, 1, 2.4), ("Tapestry", 6, 22, 0, .9, 2.6), ("Sconce", -8, -22, 180, .9, 7.6), ("Sconce", 8, -22, 180, .9, 7.6), ("Sconce", 32, -16, 90, .9, 7.6), ("Sconce", -5.4, 22, 0, .9, 7.6), ("Rug", 0, -15, 90, 1.2), ("Mat", 0, -19, 0, 1.2), ("Sill_Candle", -14, -21.8, 0, 1, 5), ("Sill_Herbs", 14, -21.8, 0, 1, 5), ("Floor_Wear_A", -2, 0, 0, 1.1))
    P.box("난로불", 29.4, 30.4, 2.4, 2.7, 3, 5, "lavaH", "Neon", hit=False, light=[255, 170, 96, 34, 1.5], fire=[4, 6])
    lights(P, H, (-20, -6), (0, -8), (18, -8), (-19, 13), (7, 11), (20, 14))


def store(P):
    W, D, H = 21, 24, 14
    top = house(P, "잡화점", "Store", W, D, H, [(-8, 8, .5, 11, "door"), (4, 6, 4.8, 10.4, "Show_Store"), (14, 6, 4.8, 10.4, "win")], (((4, 6, 4.8, 10.4, "win"),), ((-2, 6, 4.8, 10.4, "win"),)), (-18, -6 - 8, 0, 9, 18), 4, (-14, -5, 5, 14))
    tiers(P, -17, 17, -8, 20, top, top + 9, 5, (-9, 9), ((-1, 6), (1, 6)))
    mark(P, "Pack", 0, top + .7, -15, 1.6)
    street(P, "O_Stall_Ware", 13, -.25, -D - 10.6)
    SH.shelf(P, -19, 19, D - 2.4, "Shelf_Goods", "Shelf_Ware", "Shelf_Store", "Shelf_Cloth")
    furn(P, ("Counter", -9, 11, 0, 1.15), ("Counter", 4.4, 11, 0, 1.1), ("Stall_Goods", 9, -4), ("Stall_Food", -10, -2), ("Shelf_Cloth", 19, 8, 90, .9), ("Shelf_Store", -19, 7, -90, .9), ("Grain_Barrels", 13, -18, 180), ("Cargo_Pile", 14, 5, 90, .9), ("Pack_Heap", -16, -18, 30), ("Tool_Barrel", 1.4, -19.6), ("Beam_Scale", 13, 12.4, 0, .9), ("Broom_Corner", 17.6, 20.6, 90, .8),
         ("Sconce", 1, -22, 180, .9, 7.4), ("Sconce", 19, -12, 90, .9, 7.4), ("Sconce", -19, -8, -90, .9, 7.4), ("Rug", -8, -11, 90, .8), ("Mat", -8, -19, 0, 1.1), ("Sill_Bottles", 14, -21.8, 0, 1, 5), ("Floor_Wear_B", -2, 4, 0, 1))
    lights(P, H, (-9, -9), (9, -9), (-10, 15), (9, 15), (0, 3))


def herb(P):
    W, D, H = 22, 22, 14
    top = house(P, "약방", "Herb", W, D, H, [(0, 8, .5, 11, "door"), (-13, 6, 4.8, 10.4, "Show_Herb"), (13, 6, 4.8, 10.4, "win")], (((-4, 6, 4.8, 10.4, "win"),), ((2, 6, 4.8, 10.4, "win"),)), (-19, -7, 7, 19), 6, (-15, -5, 5, 15))
    tiers(P, -13, 13, -4, 18, top, top + 11, 7, (-6, 6), ((-1, 8), (1, 8)))
    mark(P, "Flask", 0, top + .7, -13, 1.6)
    P.kit("F_Counter", 9, 1.1, 6, 0, 1.15)
    SH.shelf(P, -19.6, 6, D - 2.4, "Herb_Cabinet", "Shelf_Herb", "Herb_Cabinet")
    furn(P, ("Still", -14.6, 4, 40), ("Alchemy_Table", -17, -10, -90), ("Herb_Bench", 3, -4), ("Shelf_Herb", 20, 12, 90, .9), ("Shelf_Herb", 14, 19.6, 0, .9), ("Scroll_Rack", 20, -7, 90, .85), ("Foot_Tub", 15, -15, 0, .9), ("Table_Round", 11, -9, 0, .85), ("Herb_Rack", -4, 4, 0, 1, H - 2.1), ("Herb_Rack", 8, -4, 0, 1, H - 2.1), ("Wall_Map", 7, 20, 0, .7, 3),
         ("Sconce", -6.6, -20, 180, .9, 7.4), ("Sconce", 20, -2.4, 90, .9, 7.4), ("Sconce", -20, 10, -90, .9, 7.4), ("Rug", 0, -11, 90, .9), ("Mat", 0, -17, 0, 1.1), ("Sill_Herbs", 13, -19.8, 0, 1, 5), ("Basin", -17.6, 13, 0, .7))
    lights(P, H, (-9, -9), (9, -9), (-9, 11), (10, 12))


def bank(P):
    W, D, H = 26, 22, 18
    top = house(P, "금고", "Bank", W, D, H, [(0, 8, .5, 11, "door")], ((), ()), (-23, -14, -6.4, 6.4, 14, 23), 8, (-18, -6, 6, 18))
    t = tiers(P, -20, 20, -12, 19, top, top + 12, 9)
    tiers(P, -13, 13, -6, 15, t, t + 8, 10)
    P.kit("V_Mark_Vault", 0, top - .1, -12.8, 0, 1.0)
    TOWN.glow(P, 0, top + 8, -23, 26, .7, WARM)
    for x in (-15, 15):
        for i in range(4):
            P.box("쇠살 구멍 살", x - 2.1 + i * 1.3, x - 1.7 + i * 1.3, top + 3, top + 9, -13, -12.4, "ir", "Metal", hit=False)
        P.box("쇠살 구멍", x - 2.6, x + 2.6, top + 2.8, top + 9.2, -12.75, -12.2, "stK", SL, hit=False)
    P.box("금고방 벽", -24, 24, 1, H - 1, 15, 20, "st3", LI)
    furn(P, ("Vault_Door", 0, 15, 0, 1.15), ("Counter", -14, 0, 0, 1.25), ("Counter", 14, 0, 0, 1.25), ("Desk", -14, 9.4, 0), ("Desk", 14, 9.4, 0), ("Strongbox", -21, 12.4), ("Strongbox", 21, 12.4), ("Shelf_Ledger", -24, -9, -90, .95), ("Shelf_Ledger", 24, -9, 90, .95), ("Books_Desk", -12, 1, 180, 1, 4.6), ("Rope_Posts", -9.6, -6.4), ("Rope_Posts", 9.6, -6.4), ("Coin_Table", 19, -15.4, 90, .9),
         ("Wait_Bench", -21, -17.6, 180), ("Rug", 0, -9, 90, 1.2), ("Mat", 0, -17.4, 0, 1.2), ("Sconce", -8.6, 14.9, 0, 1, 8.4), ("Sconce", 8.6, 14.9, 0, 1, 8.4), ("Sconce", -24, 3, -90, 1, 8.4), ("Sconce", 24, 3, 90, 1, 8.4))
    P.box("안_카운터 문", -6.2, 6.2, 1.1, 4.4, -.6, .2, "wd", "Wood")
    lights(P, H, (-13, -11), (13, -11), (-14, 7), (14, 7), (0, 5))


def smithy(P):
    W, D, H = 27, 24, 16
    top = house(P, "대장간", "Smithy", W, D, H, [(12, 8, .5, 11, "door"), (0, 6, 4.8, 10.4, "Show_Iron"), (-11, 6, 4.8, 10.4, "Show_Smith"), (-21, 5, 4.8, 10.4, "win")], (((-6, 6, 4.8, 10.4, "win"),), ((6, 6, 4.8, 10.4, "win"),)), (-24, -16, -5.4, 5.6, 18.4, 25), 11, (-18, -9, 0, 9, 18))
    t = tiers(P, -24, -4, 0, 22, top, top + 12, 12, (), ((-1, 11),))
    t = tiers(P, -21, -7, 4, 19, t, t + 12, 13)
    t = tiers(P, -18.6, -9.4, 7, 16, t, t + 14, 14)
    P.box("굴뚝 구멍", -17, -11, t - 1, t + .2, 8.6, 14.4, "stK", SL, steam=1.6)
    mark(P, "Anvil", 10, top + .7, -12, 1.8)
    furn(P, ("Forge", -14, 16.6, 0, 1.3), ("Anvil", -4, 5, 20, 1.3), ("Quench_Tub", -13, 5, 8), ("Grindstone", 22, 14, 90, 1.1), ("Coal_Bin", -22.6, 7, -90), ("Smith_Bench", 6, 19.6, 0, 1.1), ("Tool_Wall", 17, 22.4, 0, 1.1, 1.6), ("Tool_Barrel", 13.4, 19), ("Weapon_Rack", 25, 2, 90, 1), ("Weapon_Rack", 25, -9, 90, 1), ("Armor_Stand", 21.4, -18, 200), ("Blade_Stand", -20.6, -10, -90), ("Counter", 6, -4, 0, 1.15),
         ("Shelf_Smith", -25, -3, -90, .9), ("Sacks", -22.6, 18, -90, .8), ("Sconce", 6.2, -22, 180, .9, 7.6), ("Sconce", 25, 9, 90, 1, 7.6), ("Sconce", -25, -13, -90, 1, 7.6), ("Sconce", 1, 22, 0, 1, 7.6), ("Floor_Ash", -12, 9, 0, 1.3), ("Mat", 12, -19, 0, 1.1), ("Floor_Wear_A", 10, 6, 0, 1))
    P.box("화덕숯", -14.6, -13.4, 4.8, 5.1, 13.2, 14.4, "lava", "Neon", hit=False, light=[255, 160, 90, 42, 2.0], fire=[7, 8])
    lights(P, H, (12, -10), (-10, -10), (10, 10), (-6, 0))


def chapel(P):
    """벽의 순례자들: 탑을 '벽'이라 부르는 이들의 교당. 뒷벽 앞에 탑에서 떼어 온 벽 토막과 큰 못"""
    W, D, H = 36, 24, 20
    top = house(P, "순례단 교당", "Shelter", W, D, H, [(0, 8, .5, 11, "door"), (-15, 5, 5.4, 15, "win"), (15, 5, 5.4, 15, "win"), (-27, 5, 5.4, 15, "win"), (27, 5, 5.4, 15, "win")], ((), ()), (-32, -21, -8, 8, 21, 32), 15, (-24, -12, 0, 12, 24))
    t = tiers(P, -26, 26, -10, 21, top, top + 12, 16, (-18, 18), ((-1, 6), (1, 6)))
    tiers(P, -14, 14, -5, 17, t, t + 10, 17, (-7, 7))
    mark(P, "Chapel", 0, top + .7, -17, 1.35)
    P.box("단", -14, 14, 1, 2.2, 9, 22, "st1", LI)
    P.box("단", -10, 10, 2.2, 3.4, 13, 22, "st0", LI)
    P.kit("V_Mark_Chapel", 0, 3.4, 18, 0, .62)
    P.box("막이", -5, 5, 3.4, 13, 15.6, 20.6, "ir", "SmoothPlastic", t=1.0)
    for z in (-12, -5, 2):
        for x in (-17, 17):
            P.kit("V_SBench", x - 5, 1.1, z, 0, 1.05)
            P.kit("V_SBench", x + 5, 1.1, z, 0, 1.05)
            P.box("막이", x - 10, x + 10, 1.1, 3.6, z - 1.6, z + 1.6, "ir", "SmoothPlastic", t=1.0)
    furn(P, ("Oil_Lamp", -12, 11.4, 0, 1.25, 2.2), ("Oil_Lamp", 12, 11.4, 0, 1.25, 2.2), ("Tapestry", -20, 22, 0, 1.4, 4), ("Tapestry", 20, 22, 0, 1.4, 4), ("Tapestry", -34, -4, -90, 1.2, 4), ("Tapestry", 34, -4, 90, 1.2, 4), ("Scroll_Rack", -29, 21.4, 0, 1), ("Scroll_Rack", 29, 21.4, 0, 1), ("Desk", 28, 13, 0), ("Chest", -30, 14, -90, .9), ("Pack_Heap", -30, -18, 30), ("Wait_Bench", 30, -20, 180),
         ("Rug", 0, -4, 90, 1.5), ("Rug", 0, 6, 90, 1.1), ("Mat", 0, -19, 0, 1.2), ("Sconce", -8.6, -22, 180, 1, 9), ("Sconce", 8.6, -22, 180, 1, 9), ("Sconce", -34, 9, -90, 1, 9), ("Sconce", 34, 9, 90, 1, 9), ("Sconce", -11, 22, 0, 1, 9.6), ("Sconce", 11, 22, 0, 1, 9.6))
    TOWN.glow(P, 0, 12, 9, 34, 1.4, WARM)
    lights(P, H, (-18, -8), (18, -8), (0, -12), (-22, 12), (22, 12))


def record(P):
    """등반 기록소: 탑에 오를 사람이 이름을 적고 나서는 곳. 가운데에 탑 모형과 층 지도"""
    W, D, H = 36, 24, 18
    top = house(P, "등반 기록소", "Shelter", W, D, H, [(0, 10, .5, 11, "door"), (-14, 6, 5, 13, "win"), (14, 6, 5, 13, "win"), (-26, 6, 5, 13, "win"), (26, 6, 5, 13, "win")], (((-4, 6, 5, 13, "win"),), ((-4, 6, 5, 13, "win"),)), (-32, -20, -8.6, 8.6, 20, 32), 18, (-24, -12, 0, 12, 24))
    t = tiers(P, -30, 30, -12, 21, top, top + 11, 19, (-22, -11, 11, 22), ((-1, 4), (1, 4)))
    t = tiers(P, -15, 15, -8, 16, t, t + 10, 20, (-8, 8))
    P.kit("V_Mark_Record", 0, t, 3, 0, 1.7)
    TOWN.glow(P, 0, t + 39, -8, 26, .5, (140, 206, 255))
    P.box("모형 받침", -7, 7, 1, 3.2, -6, 8, "st1", LI)
    P.box("모형 받침", -6, 6, 3.2, 4.2, -5, 7, "st0", LI)
    P.kit("V_Mark_Record", 0, 4.6, 1, 0, .48)
    P.box("막이", -3, 3, 4.2, 15, -2, 4, "ir", "SmoothPlastic", t=1.0)
    TOWN.glow(P, 0, 15, -3, 24, 1.0, (140, 206, 255))
    SH.shelf(P, -32, -12, D - 2.4, "Shelf_Ledger", "Shelf_Ledger", "Shelf_Ledger")
    SH.shelf(P, 12, 32, D - 2.4, "Shelf_Ledger", "Shelf_Ledger", "Shelf_Goods")
    furn(P, ("Counter", -24, 13, 0, 1.2), ("Counter", 24, 13, 0, 1.2), ("Counter", 0, 17, 0, 1.25), ("Books_Desk", -22, 14, 180, 1, 4.6), ("Books_Desk", 2, 18, 180, 1, 4.6), ("Wall_Map", 0, 22, 0, 1.5, 4.6), ("Chart_Table", -21, -6, 0, 1.1), ("Chart_Table", 21, -6, 0, 1.1), ("Notice", -34, 7, -90, .95), ("Notice", 34, 7, 90, .95), ("Wait_Bench", -20, -20, 180), ("Wait_Bench", 20, -20, 180), ("Pack_Heap", -31, -18, 30), ("Pack_Heap", 31, -18, -30), ("Weapon_Rack", 34, -14, 90, .9),
         ("Tapestry", -9.4, 22, 0, 1, 4), ("Tapestry", 9.4, 22, 0, 1, 4), ("Sconce", -8, -22, 180, 1, 8.6), ("Sconce", 8, -22, 180, 1, 8.6), ("Sconce", -34, -12, -90, 1, 8.6), ("Rug", 0, -14, 90, 1.2), ("Mat", 0, -19, 0, 1.2), ("Floor_Wear_A", -13, 4, 0, 1), ("Floor_Wear_B", 13, 4, 0, 1))
    lights(P, H, (-20, -10), (20, -10), (-22, 9), (22, 9), (0, -14), (0, 12))


HOUSES = {"순례 여관": inn, "잡화점": store, "약방": herb, "금고": bank, "대장간": smithy, "순례단 교당": chapel, "등반 기록소": record}


# ================================================================ 놓기
def build(P, at, D):
    X, Z = D.X, D.Z
    bad = []

    def kit(n, p, q, yaw=0, s=1, dy=0.0, y=None):
        g = at(p, q) if y is None else y
        if g is None:
            return bad.append("바다 위 물건 %s %s" % (n, (p, q)))
        if n[0] == "Z":
            import canyon_town as T
            P.push(X(p), g + dy, Z(q))
            T.jars(P, (n, 0, 0, yaw, s))
            return P.pop()
        if n in OLD or n[0] == "V":
            P.kit(n, X(p), round(g + dy, 3), Z(q), yaw, s)
            P.kits[-1] += [False, P.group]
            P.push(X(p), g + dy, Z(q), yaw)
            for b in HIT.get(n, ()):
                P.box("막이", *(v * s for v in b), "ir", "SmoothPlastic", t=1.0)
            return P.pop()
        street(P, n, X(p), g + dy, Z(q), yaw, s)

    P.zone = "폐허"
    for name, rows in (("문", GATES), ("큰 기둥", WAYS), ("마당", COURT), ("야영지", CAMP), ("허무는 자리", BREAK), ("휴식처", REST)):
        P.group = name
        for r in rows:
            kit(*r)
    P.group = "가라앉은 열주"
    for r in POOL:
        kit(*r, **{"y": 6}) if len(r) < 5 else kit(*r, y=6)
    P.group = "회랑"
    for ax, p, q, row in ARCADES:                                                            # 칸의 기둥은 처음 쪽에 있다
        for i, c in enumerate(row + "E"):
            a, b = (p + 24 * i + 12, q) if ax == "p" else (p, q + 24 * i + 12)
            yaw = 180 if ax == "p" else 90
            if c == "." or row == ".":
                continue
            if c == "E":
                if row[-1] == "A":
                    a, b = (a - 12, b) if ax == "p" else (a, b - 12)
                    kit("Arcade_Pier", a, b, yaw)
            else:
                kit("Arcade_" + c, a, b, yaw)
    P.group = "떨어진 탑"
    for n, q in (("S", 251), ("A", 301), ("B", 351), ("N", 401)):
        P.kit("V_Shell_" + n, X(1060), 26.35, Z(q), 0, 1)
        P.kits[-1] += [False, P.group]
    P.box("막이", X(1060 - 23), X(1060 + 23), 25, 26.45, Z(226), Z(426), "ir", "SmoothPlastic", t=1.0)
    for i in range(6):                                                                       # 둥근 벽: 층마다 안쪽 폭에 맞춘 상자
        h = 6 * i + 3
        r = math.sqrt(max(0, 34 ** 2 - (h - 25) ** 2))
        for s in (-1, 1):
            P.box("막이", *sorted((X(1060 + s * (r - .5)), X(1060 + s * 48))), 26 + 6 * i, 32 + 6 * i, Z(226), Z(426), "ir", "SmoothPlastic", t=1.0)
    for q in (262, 392):
        kit("V_SLamp", 1041, q, 0, .9, .4)
        P.put("등빛", (.3, .3, .3), (X(1041), 37, Z(q)), "amber", "SmoothPlastic", t=1.0, hit=False, light=[*WARM, 32, .7])

    tower(P, D)
    P.zone = "마을"
    P.group = "비석"
    kit("V_Monument", 480, 654, 90)
    P.push(X(480), 38, Z(654), 90)
    P.put("비석 글", (12.4, 15, .1), (0, 17.2, -2.98), "st0", LI, hit=False, t=1.0, text="신의 자리는\n결코\n비워지지\n않는다.")
    TOWN.glow(P, 0, 15, -12, 26, 1.2, WARM)
    P.pop()
    P.group = "해자 난간"
    parapet(P, D)
    P.group = "등"
    for p, q in LAMPS:
        kit("V_SLamp", p, q)
        P.put("등빛", (.3, .3, .3), (X(p), at(p, q) + 13.4, Z(q)), "amber", "SmoothPlastic", t=1.0, hit=False, light=[*WARM, 24, .4])
    for p, q, yaw in BENCH:
        kit("V_SBench", p, q, yaw)
    P.group = "밀려 올라온 판"
    for i, (p, q, w, d, h, rx, rz, c) in enumerate(SHARD):
        g = at(p, q)
        k = (abs(math.sin(math.radians(rx))) * d + abs(math.sin(math.radians(rz))) * w) / 2
        P.put("솟은 판", (w, h, d), (X(p), g + k * .55 - h / 2 + .6, Z(q)), c, LI, (rx, 0, rz))
        P.put("솟은 판 밑", (w - 1.4, h, d - 1.2), (X(p) + .3, g + k * .55 - h * 1.35, Z(q) - .3), "st4", SL, (rx, 0, rz))
    for name, p, q, w, d, s, _ in M.BUILD:
        P.group = name
        P.push(X(p), 38.3, Z(q), YAW[s])
        n0 = len(P.rows)
        HOUSES[name](P)
        for r in P.rows[n0:]:
            r[3] = LI if r[3] == "Sandstone" else r[3]
        P.pop()
    for k in P.kits:                                                                         # 집 틀은 그 집 무리에
        if len(k) == 7:
            k += [False, "집"]
    return bad


def tower(P, D):
    """새 탑(models/sanc_tower_kit.py): 틀은 모두 원점이 같다. 여기서는 안 보이는 부딪힘과 속 불빛. 도는 고리와 코어 = tools/sanc_tower.py"""
    P.zone, P.group = "탑", "탑"
    x, z, y = D.X(700), D.Z(700), 13
    for n in ("Base", "Hall", "Fins_A", "Fins_B", "1", "2", "3", "4", "5", "Head_A", "Head_B", "Stair_A", "Stair_B", "Rise"):
        P.kit("V_Tw_" + n, x, y, z, 0, 1)
        P.kits[-1] += [False, P.group]
    wall = lambda *b: P.box("막이", *b, "ir", "SmoothPlastic", t=1.0)                            # noqa: E731
    for k in range(8):
        P.push(x, y, z, 45 * k)
        if k % 2:
            wall(-36, 36, -1, 62, -89, -72)
            wall(-12, 12, -1, 26, -134, -80)
            wall(-10, 10, 26, 90, -125, -80)
        else:
            for s in (-1, 1):
                wall(*sorted((s * 14, s * 36)), -1, 62, -89, -72)
                wall(*sorted((s * 14.4, s * 27.6)), -1, 48, -95, -86)
                wall(*sorted((s * 27.8, s * 34.2)), -1, 16, -94, -87)
                TOWN.glow(P, s * 31, 15, -95, 26, .5, WARM)
            wall(-14, 14, 46, 62, -95, -72)
            TOWN.glow(P, 0, 34, -64, 46, .8, WARM)                                              # 문간 안
        P.pop()
        P.push(x, y, z, 45 * k + 22.5)
        wall(-8.4, 8.4, -1, 4, -75.4, -58.6)
        wall(-6.2, 6.2, 4, 56, -73.2, -60.8)
        P.pop()
    for k in range(4):                                                                       # 가운데 단: 한 뼘씩 세 층
        P.push(x, y, z, 45 * k)
        for r, h in ((25, 1.1), (20.5, 2.2), (16, 3.3)):
            wall(-r * .414, r * .414, -1, h, -r, r)
        P.pop()
    TOWN.glow(P, x, y + 12, z, 50, 1.6, (140, 206, 255))
    TOWN.glow(P, x, y + 110, z, 60, 1.2, (140, 206, 255))
    TOWN.glow(P, x, y + 262, z, 60, 1.6, (140, 206, 255))                                    # 구멍과 끊긴 허리 사이로 새는 푸른빛
    TOWN.glow(P, x, y + 418, z, 60, 2.2, (140, 206, 255))
    TOWN.glow(P, x + 8, y + 560, z - 8, 60, 2.2, (140, 206, 255))


def parapet(P, D):
    """해자 가장자리 난간: 낮은 돌담. 계단 자리는 비우고, 몇 군데는 무너져 물가까지 트였다"""
    run = [(499, 574, 0), (580, 604, 1), (610, 672, 0), (728, 760, 0), (766, 786, 1), (792, 850, 0), (856, 901, 0)]
    for f, d, ax in ((498, 1, "p"), (902, -1, "p"), (498, 1, "q"), (902, -1, "q")):
        for i, (a, b, low) in enumerate(run):
            s, j = a, i
            while s < b - .5:
                e = min(b, s + (9, 12.4, 7.2, 10.6)[j % 4])
                e = b if b - e < 3 else e
                h = (1.4, 2.2)[j % 2] if low else 3.6 + .16 * (j % 3)
                for n, y0, y1, w, c in (("난간 돌", -.3, h, 1.5, ("st1", "st2", "st0", "st2")[j % 4]), ("난간 갓", h, h + .8, 2.0, ("st0", "stW")[j % 2])):
                    if n == "난간 갓" and (low or j % 6 == 4):
                        continue
                    q = (f - w, f + w)
                    P.box(n, *((D.X(s) + .06, D.X(e) - .06, 38 + y0, 38 + y1, D.Z(q[0]), D.Z(q[1])) if ax == "q" else (D.X(q[0]), D.X(q[1]), 38 + y0, 38 + y1, D.Z(s) + .06, D.Z(e) - .06)), c, LI)
                s, j = e, j + 1
