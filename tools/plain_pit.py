# -*- coding: utf-8 -*-
"""plain_pit.py — 「가라앉은 도성」 절화(2026-12-28): 들판을 네모나게 파고 네 층으로 내려가는 도읍. plain_dress.py 가 부른다: build(P, S, G, kit, views, spots).
사용자: "성이 위에 나와있으면 안될듯" · "층을 나눠가지고". 들에서는 꽃나무 우듬지와 낮은 난간만 보인다. 깊을수록 신분이 높다: 저자 → 장인 골목 → 척수관 → 궁(뒤에 표본고).

  python tools/plain_pit.py      → C:/claude/절화_설계도.png (위에서 본 그림)
전부 손 표. 좌표 = 평원 설계도 (p 동, q 남). 층 사이 길은 벽을 따라 놓은 넓은 돌(stones), 바깥 벽은 흙벽(cliff), 층 벽은 쌓은 돌(sanc_build.wall)."""
import math

import geo_build as B
import sanc_build as SB
from mire_town import furn

LI, SL = "Limestone", "Slate"
RIM, T1, T2, T3, BT = 22, -20, -60, -100, -140
YAW = {"N": 0, "S": 180, "E": -90, "W": 90}
WARM = (255, 206, 144)
PIT = (500, 1040, 160, 810)
# 들에서 파 내려가는 길: (이름, 네모, 올라가는 쪽) · 남쪽은 길 끝에 마당이 있고 거기서 문으로 꺾인다
CUTS = [("서문 길", 390, 500, 580, 620, "W"), ("동문 길", 1040, 1150, 480, 520, "E"), ("남문 길", 630, 740, 830, 870, "W")]
YARD0 = (740, 780, 810, 870)
HOLES = [PIT, *(c[1:5] for c in CUTS), YARD0]
# 층: (네모, 높이, 이름) — 뒤에 적은 것이 이긴다
AREA = [(500, 575, 160, 810, T1, "저자"), (500, 1040, 735, 810, T1, "저자"), (965, 1040, 440, 810, T1, "저자"), (965, 1040, 160, 440, T2, "안뜰"), (575, 965, 650, 735, T2, "장인 골목"), (575, 965, 565, 650, T3, "척수관"), (575, 965, 160, 565, BT, "궁"), (*YARD0, T1, "저자")]
# 층을 잇는 돌길: (이름, 네모, 올라가는 쪽, 아래, 위)
RAMPS = [("저자 → 장인 골목", 585, 690, 713, 735, "E", T2, T1), ("장인 골목 → 척수관", 840, 945, 628, 650, "E", T3, T2), ("척수관 → 궁", 599, 704, 543, 565, "W", BT, T3), ("저자 → 안뜰", 1018, 1040, 335, 440, "S", T2, T1),
         *((n, a, b, c, d, w, T1, RIM) for n, a, b, c, d, w in CUTS)]
# 돌길 꼭대기에서 층 밖으로 내민 참: (네모, 높이, 드러난 면)
LANDS = [(690, 714, 713, 735, T1, "NE"), (945, 965, 628, 650, T2, "N"), (575, 599, 543, 565, T3, "N"), (575, 602, 517, 531, T1, "")]
# 바깥 흙벽: (축, 어디서, 어디까지, 줄 자리, 트인 쪽, 아래)
CLIFF = [("p", 500, 575, 160, 1, T1), ("p", 575, 965, 160, 1, BT), ("p", 965, 1040, 160, 1, T2), ("q", 160, 580, 500, 1, T1), ("q", 620, 810, 500, 1, T1), ("q", 160, 440, 1040, -1, T2), ("q", 440, 480, 1040, -1, T1), ("q", 520, 810, 1040, -1, T1),
         ("p", 500, 740, 810, -1, T1), ("p", 780, 1040, 810, -1, T1), ("p", 390, 500, 580, 1, T1), ("p", 390, 500, 620, -1, T1), ("p", 1040, 1150, 480, 1, T1), ("p", 1040, 1150, 520, -1, T1),
         ("p", 630, 740, 830, 1, T1), ("p", 630, 780, 870, -1, T1), ("q", 810, 870, 780, -1, T1), ("q", 810, 830, 740, 1, T1)]
DOOR = (194, 206)                                                                                                  # 궁 서쪽 벽의 표본고 굴 문
# 층 벽(축대): (축, 어디서, 어디까지, 줄 자리, 낮은 쪽, 아래, 위)
WALLS = [("q", 160, DOOR[0], 575, 1, BT, T1), ("q", *DOOR, 575, 1, BT + 12.5, T1), ("q", DOOR[1], 565, 575, 1, BT, T1), ("q", 565, 650, 575, 1, T3, T1), ("q", 650, 735, 575, 1, T2, T1), ("q", 160, 440, 965, -1, BT, T2), ("q", 440, 565, 965, -1, BT, T1),
         ("q", 565, 650, 965, -1, T3, T1), ("q", 650, 735, 965, -1, T2, T1), ("p", 575, 965, 735, -1, T2, T1), ("p", 575, 965, 650, -1, T3, T2), ("p", 575, 965, 565, -1, BT, T3), ("p", 965, 1040, 440, -1, T2, T1)]
# 난간: (축, 어디서, 어디까지, 줄 자리(난간 가운데), 높이)
RAILS = [("q", 156, 516, 573, T1), ("q", 532, 734, 573, T1), ("p", 575, 690, 737, T1), ("p", 714, 965, 737, T1), ("q", 442, 737, 967, T1), ("p", 967, 1016, 442, T1), ("q", 164, 440, 967, T2), ("p", 577, 944, 652, T2), ("p", 600, 963, 567, T3),
         ("p", 691, 712.8, 714.4, T1), ("q", 714, 735, 712.6, T1), ("p", 945.6, 963, 629.4, T2), ("p", 577, 598, 544.4, T3), ("q", 518, 530, 600.8, T1),
         ("p", 497, 1043, 157, RIM), ("q", 158, 577, 497, RIM), ("q", 623, 812, 497, RIM), ("q", 158, 477, 1043, RIM), ("q", 523, 812, 1043, RIM), ("p", 498, 737, 813, RIM), ("p", 783, 1042, 813, RIM), ("p", 392, 498, 577, RIM), ("p", 392, 498, 623, RIM), ("p", 1042, 1148, 477, RIM), ("p", 1042, 1148, 523, RIM),
         ("p", 632, 737, 827, RIM), ("p", 632, 783, 873, RIM), ("q", 814, 872, 783, RIM), ("q", 814, 826, 737, RIM)]
GATES = [("Gate_Hall", 508, 600, 90, T1), ("Gate_Hall", 1032, 500, -90, T1), ("Gate_Hall", 760, 802, 180, T1), ("Gate_Palace", 770, 424, 0, BT)]
PALACE_WALL = [("p", 427, 578, 740, BT), ("p", 427, 800, 962, BT)]
TREE = (770, 497, 1.85)
LIFT = (588.6, 504)                                                                                                # 두레 승강기 가운데. 남쪽으로 연다
PALACE = [("Palace_Main", 770, 300, 180), ("Pavilion_Nugak", 650, 374, -90, 1, 0), ("Tower_Bell", 890, 372, 90), ("Sundial", 836, 356, 180),
          *(("Corridor", p, 262, 180) for p in (604, 624, 644, 664, 684, 704, 836, 856, 876, 896, 916, 936)), ("Pavilion_Jeongja", 770, 206, 180),
          *(("V_Stone_Lamp", p, q, 0) for p, q in ((746, 352), (794, 352), (746, 398), (794, 398), (708, 290), (836, 290), (586, 420), (586, 340), (586, 270), (584, 214), (954, 340), (954, 250), (720, 214), (820, 214)))]
HOUSE = ("V_Lattice_S", -8.5, 6.4, 8.3, (-14, 14, 1.4, 20, -9, 9))
HALL = ("V_Lattice_M", -13.2, 5.8, 11.6, (-20, 20, 3.4, 30, -13.6, 13.6))
# 기능 건물: (이름, 틀, p, q, 보는 쪽, 표지, 표지 자리, 바닥 높이, 문)
SHOPS = [
    ("주막", "Building_HouseLM", 514, 706, "E", "Inn", 548, 666, 1.8, ("V_Lattice_S", -7.6, 6.4, 8.3, (-14, 17, 1.4, 20, -27, 8))),
    ("약방", "Building_House", 640, 786, "N", "Herb", 670, 768, 1.8, HOUSE),
    ("잡화 저자", "Shop_Row5", 1020, 620, "W", "Store", 998, 582, 1.1, None),
    ("대장간", "Building_House", 790, 715, "N", "Smith", 760, 694, 1.8, HOUSE),
    ("전장", "Granary", 890, 718, "N", "Bank", 862, 694, 2.7, ("V_Lattice_S", -6.6, 6.0, 8.3, (-12.6, 12.6, 2.3, 19, -7.6, 7.6))),
    ("척수관", "Building_Hall", 700, 621, "N", "Spine", 660, 592, 3.9, HALL),
    ("플레인 지부", "Building_Hall", 1008, 250, "W", "Guild", 978, 292, 3.9, HALL),
]
# 마당 물건: (틀, p, q[, 돌림, 배율, 더한 높이]) — 층마다
YARD = [
    # 저자: 가장 말끔한 층
    ("Pavilion_Jeongja", 538, 184, 180), ("V_Board", 800, 772, 0), ("Yard_Jangdok", 506, 742, 90), ("Yard_Jangdok", 506, 754, 90), ("Pyeongsang", 546, 744, 0), ("Pyeongsang", 556, 752, 90), ("Soban", 546, 744, 0, 1, 1.32), ("Prop_Well", 526, 776, 0),
    ("Stall_Baskets", 852, 786, 0), ("Stall_Crates", 866, 787, 0), ("Stall_Baskets", 880, 786, 0), ("Stall_Crates", 1024, 660, 90), ("V_Rack", 600, 790, 0), ("V_Rack", 600, 798, 0), ("V_Rack", 548, 462, 0), ("V_Rack", 548, 474, 0), ("V_Rack", 548, 486, 0), ("V_Rack", 524, 468, 0), ("V_Rack", 524, 480, 0),
    ("Pyeongsang", 1022, 740, 90), ("Pyeongsang", 1022, 752, 90), ("Soban", 1022, 740, 0, 1, 1.32),
    # 장인 골목
    *(("Corridor", p, 723, 0) for p in (736, 756, 830, 850, 928, 948)), ("Suldok", 824, 727, 0), ("Suldok", 830, 728, 40), ("Suldok", 836, 727, 80), ("Stall_Crates", 848, 727, 0), ("Stall_Baskets", 856, 727, 0), ("Stall_Crates", 924, 727, 0), ("Stall_Crates", 932, 727, 0), ("Stall_Baskets", 950, 727, 0), ("V_Rack", 736, 727, 0), ("Stall_Crates", 752, 727, 0),
    ("Yard_Well", 936, 676, 0), ("Pyeongsang", 846, 676, 0), ("Pyeongsang", 857, 676, 0), ("Soban", 846, 676, 0, 1, 1.32), ("V_Rack", 690, 666, 0), ("V_Rack", 710, 666, 0), ("V_Rack", 730, 666, 0),
    # 안뜰
    ("Pyeongsang", 976, 204, 90), ("Prop_Well", 1028, 300, 0),
    # 척수관: 창살과 검은 돌
    ("V_Cage", 588, 634, 180), ("V_Cage", 601, 636, 180), ("V_Cage", 614, 635, 180), ("V_Cage", 627, 636, 180), ("V_Cage", 750, 634, 180), ("V_Cage", 763, 636, 180), ("V_Vat", 640, 640, 0), ("V_Vat", 648, 638, 60, .85), ("V_Vat", 738, 640, 30), ("V_Rack", 794, 578, 0), ("V_Rack", 794, 590, 0),
    ("Wall_GateTile", 812, 606, 90), ("Wall_Segment", 812, 586, 90), ("Wall_Segment", 812, 578, 90), ("Wall_Segment", 812, 626, 90), ("Wall_Segment", 812, 639, 90), ("V_Board", 834, 628, 90), ("V_Cage", 900, 580, 0), ("V_Cage", 914, 582, 0), ("V_Cage", 928, 580, 0), ("V_Vat", 944, 582, 0), ("V_Vat", 952, 590, 90, .8),
]
LAMPS = [(560, 566), (560, 634), (540, 640), (560, 330), (560, 440), (744, 760), (776, 760), (700, 750), (900, 750), (980, 470), (980, 530), (984, 600), (984, 700), (560, 720), (560, 230),                    # 저자
         (600, 700), (724, 690), (764, 706), (816, 706), (862, 668), (940, 690), (976, 320), (976, 230), (1010, 200),                                                                                      # 장인 골목 · 안뜰
         (600, 580), (660, 604), (740, 604), (780, 580), (830, 616), (880, 600), (950, 612), (620, 600),                                                                                                   # 척수관
         (720, 446), (820, 446), (724, 534), (816, 534), (604, 470), (936, 470), (936, 540), (716, 540), (640, 446), (900, 446), (604, 534)]                                                                 # 궁 앞마당
# 깔판: (네모, 높이, 무늬, 색 벌)
CLEAN, WORN, DARK = ("pv1", "pv2", "pv0", "pv1", "pv3", "pv2"), ("pv3", "st3", "pv2", "pv3", "st4", "st3"), ("st4", "dk0", "st4", "dk1", "st3", "dk0")
FLOOR = [((500, 575, 160, 735), T1, "큰", CLEAN), ((500, 1040, 735, 810), T1, "큰", CLEAN), ((965, 1040, 440, 735), T1, "큰", CLEAN), (YARD0, T1, "잔", CLEAN), ((965, 1040, 160, 440), T2, "큰", CLEAN), ((575, 965, 650, 735), T2, "잔", WORN), ((575, 965, 565, 650), T3, "잔", DARK), ((575, 965, 160, 565), BT, "큰", CLEAN)]
# 잔디 마당
LAWN = [(503, 556, 204, 436), (584, 626, 744, 766), (806, 960, 742, 764), (1000, 1036, 676, 730), (1000, 1036, 772, 806), (970, 1000, 742, 766), (503, 538, 638, 686), (542, 570, 770, 806), (1006, 1036, 526, 590), (1002, 1036, 166, 206), (984, 1014, 300, 430),
        (592, 716, 172, 250), (824, 948, 172, 250), (716, 758, 172, 230), (782, 824, 172, 230), (842, 946, 282, 344), (842, 872, 390, 418), (910, 946, 390, 418), (592, 712, 282, 318), (733, 807, 462, 532), (640, 706, 456, 524), (834, 920, 456, 524)]
# 꽃 그림(plain_dress.KEYS): 왼쪽 위, 칸, 줄
BLOOM = [
    (504, 206, 9.6, ["AP.BQ", "BBCCA", "CADDB", "YAABQ", "DDCAA", "AABBC", "PCCAB", "BADDA", "ACQCB", "BBAAC", "AACBB", "CYDDA"]), (504, 326, 9.6, ["ABBCQ", "PAADD", "CCBBA", "DAAPC", "AACCB", "QDDAY", "BBCCA", "AAPBB", "CCAAD", "ADDBB"]),
    (585, 745, 10, ["AABB", "PCAQ"]), (807, 744, 10, ["AACCBBDDAABBCCA", "Q..BB.PAA..CC.P"]), (1002, 680, 10, ["ABC", "PCA", "BAD", "CQB", "AAC"]), (1002, 774, 10, ["AQB", "CCA", "BPD"]), (971, 744, 10, ["ABC", "PDA"]),
    (504, 639, 9.6, ["ABP", "CCA", "DAB", "QBC", "AAD"]), (543, 771, 9, ["ABC", "PCA", "DDB", "AQC"]), (1007, 527, 9.6, ["AAB", "PCC", "BDA", "CQB", "AAD", "DBC"]),
    (1003, 167, 10, ["AAB", "PCQ", "BBA", "CDC"]), (985, 302, 9.6, ["AAP", "CCD", "BBQ", "DAA", "YCC", "ABB", "CAP", "DDB", "AAQ", "BBC", "CCD", "AAB", "PBA"]),
    # 갇힌 꽃밭(궁 뒤뜰): 온 나라의 꽃을 여기 모아 가뒀다
    (596, 176, 9.4, ["PACABDAQ.CAB.", "AACCABBAADDCA", "CBBAPDDCCAABC", "DAABBCCDAYBBA", "ACQDDAABBCCDD", "BBCCAADDCCAAB", "A.CBBA.CDDA.C", "CAABDDCAABBCA"]),
    (720, 176, 9.4, ["AABC", "CDAB", "BBCA", "DAAB", "ACDC", "BBAA"]), (786, 176, 9.4, ["BCAA", "ADDB", "CAAC", "BBDA", "ACCB", "DAAB"]), (828, 176, 9.4, ["BA.CAQABDCCAP", "CDDAABBCCAADB", "AABBYDDAACBBC", "BCCAADDBBCPAA", "DAABBCCAADDCB", "CADDAABBCCAAD", "A.BCCA.DDAB.C", "BAADDCBAACDBA"]),
    (846, 288, 10, ["AACCBBDDAA", "Q.BB.PAA.Q", "CCAADDBBCC", "AABBCCAADD", "P.DDAA.BBP", "BBCCAABBCC"]), (846, 396, 10, ["ABC", "PCA", "BBA"]), (914, 396, 10, ["CAB", "AQC", "DBA"]), (596, 288, 10, ["ABBCCAADDBBA", "P.AAQ.CCP.BB", "CCDDAABBCCAA"]),
    # 큰 꽃나무 둘레와 앞마당
    (735, 464, 10, ["AB...CD", "C.....A", ".......", ".......", ".......", "D.....B", "BA...CC"]), (642, 458, 10, ["AABBCC", "CDDAAB", "BB..CC", "AAD.BB", "CCBBAA", "DDAACC"]), (836, 458, 10, ["AACCBBDD", "BBAACCAA", "DD.BB.CC", "AACC..BB", "CCDDAABB", "BBAADDCC"]),
]
# 흙벽 켜: (두께, 색, 재질). 위에서 아래로. 아래로 갈수록 바위가 된다
STRATA = [(5, "so0", LI), (9, "so1", SL), (15, "lo0", LI), (12, "lo1", SL), (19, "lo2", LI), (13, "lo0", SL), (22, "lo3", LI), (16, "ro0", SL), (24, "ro1", SL), (18, "ro0", SL), (30, "ro2", SL)]
SPLIT = [(148, [(0, 31, 1.2), (31, 52, 3.4), (52, 95, .6), (95, 117, 4.4), (117, 148, 2.0)]), (171, [(0, 44, 2.6), (44, 63, .4), (63, 104, 3.8), (104, 149, 1.4), (149, 171, 4.8)]), (133, [(0, 24, 4.0), (24, 71, 1.8), (71, 92, 5.0), (92, 133, .8)]),
         (159, [(0, 52, .9), (52, 79, 4.2), (79, 118, 2.2), (118, 159, 3.2)])]


def level(p, q):
    """(높이, 층 이름). 도성 밖이면 None. 돌길 위는 그 자리 높이"""
    for n, a, b, c, d, w, lo, hi in RAMPS:
        if a <= p < b and c <= q < d:
            t = {"E": (p - a) / (b - a), "W": (b - p) / (b - a), "S": (q - c) / (d - c), "N": (d - q) / (d - c)}[w]
            return lo + (hi - lo) * t, "돌길"
    for a, b, c, d, y, _ in LANDS[:3]:
        if a <= p < b and c <= q < d:
            return y, "참"
    return next(((y, n) for a, b, c, d, y, n in reversed(AREA) if a <= p < b and c <= q < d), None)


def cliff(P, X, Z, ax, a, b, f, d, lo, seed):
    """흙벽: 켜마다 두께와 내민 정도가 다른 큰 덩이. 켜가 벽 하나로 이어져 보이게 이웃 벽도 같은 높이에서 갈린다"""
    n = max(1, math.ceil((b - a) / 200))                                                       # 뒷판: 덩이 사이로 하늘빛이 새지 않게
    for k in range(n):
        q = sorted((f - d * (6.6 + .05 * (k % 2)), f - d * 2))
        c = (a + (b - a) * k / n, a + (b - a) * (k + 1) / n, *q) if ax == "p" else (*q, a + (b - a) * k / n, a + (b - a) * (k + 1) / n)
        P.box("흙벽 속", X(c[0]) - .06, X(c[1]) + .06, lo - 2, RIM - .8, Z(c[2]), Z(c[3]), "ro1", SL)
    y = RIM + .2
    for i in range(40):
        h, col, mat = STRATA[min(i, len(STRATA) - 1)]
        y0 = max(lo - 2, y - h)
        L, row = SPLIT[(i + seed) % 4]
        u = a - (seed * 37 + i * 53) % L
        while u < b:
            for k, (s, e, o) in enumerate(row):
                s, e = max(a, u + s), min(b, u + e)
                if e - s < .5:
                    continue
                o = min(o, 1.6) if i == 0 else o * (.55 if b - a < 60 else 1)
                m = .35 * ((k + i) % 3 - 1) if i else 0                                      # 켜 줄이 자로 그은 듯하지 않게
                q = sorted((f - d * 6, f + d * o))
                c = (s, e, *q) if ax == "p" else (*q, s, e)
                P.box("흙벽", X(c[0]), X(c[1]), y0 - (.6 if y0 > lo - 2 else 0), y + m, Z(c[2]), Z(c[3]), col, mat)
            u += L
        y = y0
        if y <= lo - 2:
            break


def rail(P, X, Z, ax, a, b, f, y, n):
    """낮은 돌난간: 기둥 사이 간격 10쯤"""
    def box(nm, s, e, w, y0, y1, c):
        q = (s, e, f - w, f + w) if ax == "p" else (f - w, f + w, s, e)
        P.box(nm, X(q[0]), X(q[1]), y0, y1, Z(q[2]), Z(q[3]), c, LI)
    m = max(1, round((b - a) / 10.4))
    box("난간 밑돌", a, b, 1.15, y - 1, y + .8, "st2")
    for i in range(m + 1):
        s = a + .9 + (b - a - 1.8) * i / m
        box("난간 기둥", s - .8, s + .8, .85, y + .7, y + 3.7, "st1")
        box("난간 갓", s - 1.05, s + 1.05, 1.1, y + 3.7, y + 4.4 + .02 * (i % 3), "st0")
        if i < m:
            box("난간 돌대", s + .7, s + (b - a - 1.8) / m - .7, .45, y + 2.3, y + 3.1, ("st0", "stW")[(i + n) % 2])


SLAB = [((0, .36, 0), (.36, .7, .42), (.7, 1, -.3)), ((0, .24, -.25), (.24, .66, .3), (.66, 1, 0)), ((0, .45, .35), (.45, 1, -.2)), ((0, .3, .1), (.3, .58, -.35), (.58, 1, .4)), ((0, .62, -.1), (.62, 1, .35))]


def stones(P, X, Z, n, a, b, c, d, way, lo, hi, tone):
    """벽을 따라 오르는 넓은 돌: 한 단 1.25, 줄마다 앞뒤로 어긋나고 폭이 다르다"""
    along, wide = ((a, b), (c, d)) if way in "EW" else ((c, d), (a, b))
    run, w = along[1] - along[0], wide[1] - wide[0]
    k = round((hi - lo) / 1.25)
    t = run / k
    for i in range(k):
        y = lo + (hi - lo) * (i + 1) / k
        for j, (u, v, o) in enumerate(SLAB[(i * 2 + n) % 5]):
            if (i + n) % 3 == 1:
                u, v = 1 - v, 1 - u
            s, e = max(0, (i + o) * t), min(run, (i + 3.2 + o * .5) * t)
            s = 0 if i == 0 else s
            g = (along[0] + s, along[0] + e) if way in "ES" else (along[1] - e, along[1] - s)
            x = (wide[0] + w * u + .05, wide[0] + w * v - .05)
            q = (*g, *x) if way in "EW" else (*x, *g)
            P.box("넓은 돌", X(q[0]), X(q[1]), max(lo - 2, y - 7), y + .05 * ((i + j) % 3) - (.12 if i == k - 1 else 0), Z(q[2]), Z(q[3]), tone[(i * 2 + j * 3) % len(tone)], LI if (i + j) % 3 else SL)
    y, i = lo - 1, 0                                                                           # 속: 드러난 옆면이 맨 판으로 보이지 않게 켜켜이 쌓은 돌
    while y < hi - 5:
        h = SB.COURSE[(i + n) % 5]
        s, m = run * min(1, (y + h + .6 - lo) / (hi - lo)), i * 3 + n
        while s < run - .5:
            e = s + SB.BLOCK[m % 7]
            e = run if run - e < 4 else e
            g = (along[0] + s, along[0] + e) if way in "ES" else (along[1] - e, along[1] - s)
            u = (wide[0] + .9 - .3 * (m * 5 % 4), wide[1] - .2)
            q = (*g, *u) if way in "EW" else (*u, *g)
            P.box("돌길 속", X(q[0]) + .05, X(q[1]) - .05, y + .05, y + h - .05, Z(q[2]) + .05, Z(q[3]) - .05, ("st3", "st2", "st4", "st3", "st1")[(m * 2 + i) % 5], LI if m % 2 else SL)
            s, m = e, m + 1
        y, i = y + h, i + 1


def lift(P, X, Z):
    """두레 승강기: 저자 ↔ 궁 앞마당. 칸은 위에 놓여 있고 아래에서 처음 부를 때까지 위에서는 못 탄다(StartTop)"""
    W0, lo, hi, head = "Wood", BT + .2, T1 + .2, 28
    P.push(X(LIFT[0]), 0, Z(LIFT[1]), 180)                                                     # 여는 쪽(-z) = 남
    P.group = "두레 틀"
    for s in (-1, 1):
        x = s * 9.4
        for i in range(6):
            a, b = lo - 3 + (hi + head + 11 - lo) * i / 6, lo - 3 + (hi + head + 11 - lo) * (i + 1) / 6
            P.box("두레 기둥", x - 1.4 + i % 2 * .1, x + 1.4 - i % 2 * .1, a, b, 11.4 + i % 2 * .08, 14.2 - i % 2 * .08, ("beam", "beamD")[i % 2], W0)
            if i:
                P.box("기둥 밧줄 감개", x - 1.7, x + 1.7, a - 1.2, a + 1.4, 11.1, 14.5, "pv3", "Fabric", hit=False)
        P.box("기둥 밑돌", x - 2.6, x + 2.6, BT - 1, BT + 1.8, 10.8, 15.6, "st2", LI)
    for y in (-112, -82, -52):
        P.box("두레 가로대", -10.6, 10.6, y - .4, y + 1.4, 12, 13.6, "beamD", W0, hit=False)
    top = hi + head
    P.box("두레 머리", -11, 12, top + 8.6, top + 11, 11.5, 14.1, "beam", W0)
    for z in (-3.6, 3.6):
        P.box("두레 머리", -2.6, 11, top + 5, top + 7, z - .9, z + .9, "beamD", W0)
    for x in (-1.8, 10):
        P.box("머리 도리", x - .9, x + .9, top + 6.8, top + 8.8, -5.6, 13.9, "beam", W0)
    P.kit("V_Pulley", 5.4, top, 0, 0, .44)
    P.kits[-1] += [False, "두레 틀"]
    for z in (-3.3, 3.3):
        P.box("바퀴 달대", 4.8, 6, top, top + 6, z - .3, z + .3, "beamD", W0, hit=False)
    P.box("두레줄", -.35, .35, lo + 25, top, -.35, .35, "pv3", "Fabric", hit=False)
    P.model("두레 승강기", ["SnowMastLift"], Rise=round(hi - lo, 2), Speed=20, Title="두레 승강기", StartTop=True, Persistent=True)
    P.put("Call_Bottom", (1, 1, 1), (0, lo + 4, -16), "beam", t=1, hit=False)
    P.put("Call_Top", (1, 1, 1), (4, hi + 4, -18), "beam", t=1, hit=False)
    P.model("두레 승강기/Sn3_MastLift")
    g = "두레 승강기/Sn3_MastLift"
    P.kit("V_Tub", 0, hi, 0)
    P.kits[-1] += [False, g]
    for a, b, c, d, e, f in ((-10, 10, -.3, .8, -10, 10), (-10, -9, .8, 6, -10, 10), (9, 10, .8, 6, -10, 10), (-10, 10, .8, 6, 9, 10)):
        P.box("막이", a, b, hi + c, hi + d, e, f, "beam", W0, t=1.0)
    P.put("칸등", (.5, .5, .5), (0, hi + 9, 0), "amber", "SmoothPlastic", t=1.0, hit=False, light=[*WARM, 26, .9])
    P.pop()


def pond(P, X, Z):
    P.group = "궁 못"
    a, b, c, d, y = 602, 698, 326, 418, BT
    for i, (p0, p1, q0, q1) in enumerate(((a, b, c, c + 3), (a, b, d - 3, d), (a, a + 3, c + 3, d - 3), (b - 3, b, c + 3, 366), (b - 3, b, 382, d - 3))):
        P.box("못 돌 테", X(p0), X(p1), y - 1, y + 1.7 + .03 * i, Z(q0), Z(q1), ("st1", "st2")[i % 2], LI)
    P.box("못 바닥", X(a + 3), X(b - 3), y - .5, y + .28, Z(c + 3), Z(d - 3), "bedD", SL)
    P.box("늪물", X(a + 3), X(b - 3), y + .5, y + 1.0, Z(c + 3), Z(d - 3), "pool", "Glass", t=.28, hit=False)
    for i, (p0, p1) in enumerate(((672, 681), (681, 690), (690, 699))):
        P.box("못 다리", X(p0), X(p1), y + .2, y + 1.9 + .04 * i, Z(367), Z(381), ("pv0", "pv1", "pv2")[i], LI)
    P.box("못 다리", X(699), X(703), y - .5, y + .95, Z(367), Z(381), "pv1", LI)


def smith_yard(P, X, Z):
    P.push(X(790), T2, Z(715), YAW["N"])
    for w, y0, y1, c in ((7, 0, 9, "st3"), (6, 9, 16, "st2"), (5, 16, 23, "st3"), (4.2, 23, 29, "st2"), (5.2, 29, 30.4, "st1")):
        P.box("굴뚝", 7 - w / 2, 7 + w / 2, y0 - .5, y1, 12.6 - w / 2, 12.6 + w / 2, c, LI)
    P.box("굴뚝 구멍", 5.8, 8.2, 30.3, 30.5, 11.4, 13.8, "bedD", SL, steam=1.2)
    furn(P, ("Forge", 7, 5.6, 0, .92, 1.8), ("Anvil", 1.4, .6, 20, 1.0, 1.8), ("Quench_Tub", 11, 1.4, 0, .9, 1.8), ("Tool_Wall", -6, 7.6, 0, .95, 3), ("Smith_Bench", -6, 5.6, 0, .9, 1.8), ("Weapon_Rack", -11.8, .4, -90, .95, 1.8), ("Coal_Bin", 11.4, -4.6, 90, .9, 1.8),
         ("Grindstone", -10, -13.5, 0, 1, 0), ("Sacks", -13.4, -12, 30, .8, 0))
    P.box("화덕숯", 6.4, 7.6, 5.1, 5.4, 3.4, 4.4, "lava", "Neon", hit=False, light=[255, 160, 90, 26, 1.4])
    P.pop()


def vault(P, G, kit):
    """표본고: 방 다섯(plain_under)을 궁 뒤뜰 서쪽 벽 속으로 옮기고 굴로 잇는다"""
    import plain_under as U
    P.push(-520, BT, -557)                                                                     # 방 표의 좌표 → 궁 서쪽 벽 속
    under = U.build(P, G, kit)
    P.zone, P.group = "표본고", "굴"
    a, b, c, d = 984, 1096, 751, 763
    SB.pave(P, a - 1, b, c, d, 0, "잔", 9, ("pv3", "st4", "pv2", "st4", "pv3", "st3"))
    P.box("바닥 밑", G.X(a), G.X(b), -2.9, -1.55, G.Z(c - 3), G.Z(d + 3), "st4", SL)
    for f, s in ((c, 1), (d, -1)):
        SB.wall(P, "p", a + 3, b - 3, f, s, 0, 13, 80 + s)
    for i in range(9):
        p = a + 3 + (b - a - 6) * i / 9
        P.box("천장 널", G.X(p) + .05, G.X(p + (b - a - 6) / 9) - .05, 12.6 + .1 * (i % 2), 14.2, G.Z(c - 2), G.Z(d + 2), ("beam", "beamD")[i % 2], "WoodPlanks")
        P.box("들보", G.X(p) - .8, G.X(p) + .8, 11.2, 12.7, G.Z(c), G.Z(d), "beamD", "Wood")
    for f in (c - .4, d - 1.6):                                                                # 굴 문틀
        P.box("문틀", G.X(b - 3.4), G.X(b + 1.6), -.5, 12, G.Z(f), G.Z(f + 2), "beam", "Wood")
    P.box("문틀", G.X(b - 3.4), G.X(b + 1.8), 11, 13.2, G.Z(c - 1.4), G.Z(d + 1.4), "beamD", "Wood")
    for p in (1010, 1046, 1080):
        P.put("등빛", (.3, .3, .3), (G.X(p), 9, G.Z(757)), "amber", "SmoothPlastic", t=1.0, hit=False, light=[*WARM, 22, .6])
    P.pop()
    return [("표본고 굴", (572, 200, BT + 5), (470, 200, BT + 5)), *((n, (p - 520, q - 557, y + BT), (r - 520, s - 557, z + BT)) for n, (p, q, y), (r, s, z) in under)]


def build(P, S, G, kit0, views, spots):
    X, Z, bad = G.X, G.Z, []
    B.C.update(so0=(112, 90, 62), so1=(138, 112, 76), lo0=(190, 160, 114), lo1=(170, 140, 98), lo2=(178, 150, 108), lo3=(150, 126, 92), ro0=(136, 120, 96), ro1=(126, 112, 92), ro2=(116, 105, 88), dk0=(120, 118, 112), dk1=(106, 105, 101))
    P.rows[:] = [r for r in P.rows if not (r[0] == "땅/물가" and any(X(a) - 14 < r[6][0] < X(b) + 14 and Z(c) - 14 < r[6][2] < Z(d) + 14 for a, b, c, d in HOLES))]      # 구멍 둘레에 난 물가 바위
    lev = lambda p, q: (level(p, q) or (None,))[0]                                             # noqa: E731

    def kit(n, p, q, yaw=0, s=1, dy=0.0, y=None):
        kit0(n, p, q, yaw, s, dy, lev(p, q) if y is None else y)
    P.zone, P.group = "도성", "흙벽"
    for i, v in enumerate(CLIFF):
        cliff(P, X, Z, *v, i)
    P.group = "층 벽"
    SB.X, SB.Z = X, Z
    first = len(P.rows)
    for i, v in enumerate(WALLS):
        SB.wall(P, *v, 100 + i)
    P.group = "층 바닥"
    SB.on_road = lambda p, q, grow=0: False
    for i, ((a, b, c, d), y, k, tone) in enumerate(FLOOR):
        SB.pave(P, a, b, c, d, y, k, i + 3, tone)
        n, m = max(1, round((b - a) / 200)), max(1, round((d - c) / 200))
        for u in range(n):
            for v in range(m):
                P.box("층 속", X(a + (b - a) * u / n), X(a + (b - a) * (u + 1) / n), y - 5, y - 1.3 - .05 * ((u + v) % 2), Z(c + (d - c) * v / m), Z(c + (d - c) * (v + 1) / m), "st4", SL)
    P.group = "돌길"
    for i, (n, *v) in enumerate(RAMPS):
        stones(P, X, Z, i, *v, ("st1", "st2", "pv1", "st0", "pv2", "st2") if v[5] > T3 else ("st3", "st4", "dk0", "st3", "pv3", "st4"))
    P.group = "참"
    for i, (a, b, c, d, y, open_) in enumerate(LANDS):
        lo = {T1: T2, T2: T3, T3: BT}[y]
        if open_:
            P.box("참 속", X(a + .5), X(b), lo - 2, y - 1.3, Z(c + .5), Z(d), "st4", SL)
            SB.pave(P, a, b, c, d, y, "잔", i, CLEAN)
            if "N" in open_:
                SB.wall(P, "p", a, b, c, -1, lo, y, 140 + i)
            if "E" in open_:
                SB.wall(P, "q", c, d, b, 1, lo, y, 144 + i)
        else:                                                                                  # 승강기를 타는 널판: 벽에서 내민 들보 둘이 받친다
            for q in range(5):
                P.box("널판", X(a - 1), X(b), y - 1.2, y + .25 + .04 * (q % 2), Z(c + (d - c) * q / 5) + .06, Z(c + (d - c) * (q + 1) / 5) - .06, ("beam", "beamD")[q % 2], "WoodPlanks")
            for q in (c + 2.4, d - 2.4):
                P.box("받침 들보", X(a - 2), X(b - .6), y - 3.2, y - 1.2, Z(q - 1), Z(q + 1), "beamD", "Wood")
                P.put("받침 버팀", (1.6, 24, 1.6), (X(a + 8), y - 11, Z(q)), "beamD", "Wood", (0, 0, -47), hit=False)
    for w in P.rows[first:]:                                                                   # 돌빛: 위는 밝은 황토, 깊을수록 어두운 돌
        if w[1] in ("축대", "축대 속", "갓돌", "갓돌 빠진 자리", "돌길 속"):
            t = max(0, min(1, (T1 - w[6][1]) / (T1 - BT)))
            w[4] = [round(c * (a + (b - a) * t)) for c, a, b in zip(w[4], (1.1, 1.0, .82), (.74, .7, .64))]
    P.group = "난간"
    for i, v in enumerate(RAILS):
        rail(P, X, Z, *v, i)
    P.zone = "절화"
    P.group = "문"
    for n, p, q, yaw, y in GATES:
        kit(n, p, q, yaw, y=y)
    P.group = "담"
    for ax, f, a, b, y in PALACE_WALL:
        n = math.ceil((b - a) / 19.7 - .1)
        for i in range(n):
            kit("Wall_Segment", a + 10 + (b - a - 20) * i / (n - 1), f, 0, y=y)
    P.group = "궁"
    for r in PALACE:
        kit(*r[:5], y=BT)
        if r[0] == "V_Stone_Lamp":
            P.put("등빛", (.3, .3, .3), (X(r[1]), BT + 7, Z(r[2])), "amber", "SmoothPlastic", t=1.0, hit=False, light=[*WARM, 24, .6])
    P.push(X(770), BT, Z(300), 180)
    P.kit("V_Lattice_L", 0, 6.9, -18.5)
    P.kits[-1] += [False, "궁"]
    P.pop()
    pond(P, X, Z)
    P.group = "큰 꽃나무"
    p, q, s = TREE
    P.kit("V_Blossom", X(p), BT, Z(q), 200, s)
    P.kits[-1] += [False, P.group]
    P.box("막이", X(p) - 15, X(p) + 15, BT, BT + 50, Z(q) - 15, Z(q) + 15, "st3", "SmoothPlastic", t=1.0)
    for name, model, p, q, face, sign, sp, sq, fl, door in SHOPS:
        P.group = name
        y = lev(p, q)
        kit(model, p, q, YAW[face], y=y)
        kit("V_Sign_" + sign, sp, sq, YAW[face], y=y)
        if door:
            leaf, z, w, h, room = door
            P.push(X(p), y, Z(q), YAW[face])
            P.kit(leaf, 0, fl, z)
            P.kits[-1] += [False, name]
            R, o = P.frames[-1]
            w3 = lambda *v: [round(float(k), 3) for k in R @ v + o]                             # noqa: E731,B023
            P.doors.append([name, *w3(0, fl, z), YAW[face], w, h, 1.6, [*w3(*((room[i] + room[i + 1]) / 2 for i in (0, 2, 4))), *(room[i + 1] - room[i] for i in (0, 2, 4)), YAW[face]]])
            P.pop()
    P.group = "대장간"
    smith_yard(P, X, Z)
    P.group = "마당"
    for r in YARD:
        kit(*r)
    for p, q in LAMPS:
        kit("V_Stone_Lamp", p, q)
        P.put("등빛", (.3, .3, .3), (X(p), lev(p, q) + 7, Z(q)), "amber", "SmoothPlastic", t=1.0, hit=False, light=[*WARM, 24, .5 if lev(p, q) == T1 else .75])
    P.group = "바닥"
    for i, (a, b, c, d) in enumerate(LAWN):
        y = lev((a + b) / 2, (c + d) / 2)
        for j, (e, f) in enumerate(((a, (a * 3 + b * 2) / 5), ((a * 3 + b * 2) / 5, b))):
            P.box("마당 풀", X(e), X(f), y - .8, y + .52 + .06 * ((i + j) % 4), Z(c), Z(d), ("gr2", "gr3", "gr1", "gr4")[(i * 2 + j) % 4], "Grass")
    P.group = "꽃"
    import plain_dress as D
    n = 0
    for p0, q0, step, rows in BLOOM:
        for j, row in enumerate(rows):
            for i, k in enumerate(row):
                n += 1
                if k != ".":
                    u, v = D.JIT[n * 4 % 9]
                    kit(D.KEYS[k], p0 + (i + .5 + u) * step, q0 + (j + .5 + v) * step, n * 77 % 360, (.92, 1.08, 1, 1.15, .86)[n % 5], .45)
    lift(P, X, Z)
    for name, p, q, yaw in (("절화 서문 밖", 370, 600, -90), ("절화 저자", 540, 610, -90), ("장인 골목", 740, 676, 0), ("척수관", 700, 584, 0), ("궁", 770, 452, 0)):
        y = lev(p, q)
        spots.append(dict(zone="들", name=name, tag="TeleportSpot", at=[X(p), (RIM if y is None else y) + 3.4, Z(q)], yaw=yaw, attributes=dict(SpotName=name, Region="평원")))
    for name, a, b in vault(P, G, kit0):
        views.append((name, X(a[0]), Z(a[1]), a[2] - 4.5, X(b[0]), Z(b[1]), b[2], False))
    for v in VIEWS:
        y = lev(v[0], v[1])
        views.append(("도성 %d" % (len(views) + 1), X(v[0]), Z(v[1]), RIM if y is None else y, X(v[2]), Z(v[3]), v[4], True))
    return bad


VIEWS = [(300, 600, 600, 560, 40), (400, 600, 520, 600, 0), (486, 540, 770, 480, -60), (540, 600, 800, 500, -60), (560, 320, 770, 320, -110), (560, 760, 900, 700, -30), (760, 760, 770, 480, -40), (990, 560, 760, 480, -60), (640, 725, 760, 690, -55), (700, 676, 900, 700, -50), (900, 670, 800, 600, -80), (900, 600, 700, 610, -85), (640, 580, 800, 480, -80), (660, 553, 770, 480, -100),
         (770, 552, 770, 300, -90), (770, 415, 770, 300, -115), (600, 230, 800, 200, -120), (970, 300, 770, 480, -80), (860, 540, 590, 505, -60), (590, 400, 590, 200, -132)]


def draw():
    from PIL import Image, ImageDraw, ImageFont
    K, a0, c0 = 2.2, 340, 120
    im = Image.new("RGB", (int(860 * K) + 560, int(790 * K) + 70), (96, 124, 66))
    d = ImageDraw.Draw(im)
    F = lambda s: ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", s)                       # noqa: E731
    R = lambda a, b, c, e: [(a - a0) * K, (c - c0) * K + 60, (b - a0) * K, (e - c0) * K + 60]  # noqa: E731
    COL = {T1: (222, 210, 180), T2: (190, 172, 140), T3: (132, 128, 122), BT: (204, 188, 164)}
    for a, b, c, e, y, n in AREA:
        d.rectangle(R(a, b, c, e), fill=COL[y])
    for a, b, c, e in LAWN:
        d.rectangle(R(a, b, c, e), fill=(126, 156, 92) if lev0(a, c) > BT else (116, 146, 96))
    for v in WALLS:
        ax, a, b, f = v[:4]
        d.line(R(a, b, f, f) if ax == "p" else R(f, f, a, b), fill=(60, 52, 46), width=6)
    for n, a, b, c, e, w, lo, hi in RAMPS:
        d.rectangle(R(a, b, c, e), fill=(238, 200, 96), outline=(90, 70, 30), width=2)
        t = {"E": "◀ 내려감", "W": "내려감 ▶", "S": "▲", "N": "▼"}[w]
        r = R(a, b, c, e)
        d.text(((r[0] + r[2]) / 2, (r[1] + r[3]) / 2), t, font=F(18), fill=(70, 50, 20), anchor="mm")
    for a, b, c, e, y, _ in LANDS:
        d.rectangle(R(a, b, c, e), fill=COL[y], outline=(90, 70, 30), width=2)
    d.rectangle(R(*PIT), outline=(70, 50, 34), width=7)
    r = TREE[2] * 64
    d.ellipse(R(TREE[0] - r, TREE[0] + r, TREE[1] - r, TREE[1] + r), outline=(226, 120, 164), width=6)
    d.ellipse(R(TREE[0] - 14, TREE[0] + 14, TREE[1] - 14, TREE[1] + 14), fill=(226, 140, 176))
    d.rectangle(R(LIFT[0] - 10, LIFT[0] + 10, LIFT[1] - 10, LIFT[1] + 10), fill=(90, 130, 190))
    SZ = {"Building_HouseLM": (17, 30, 11), "Building_House": (17, 13, 12), "Shop_Row5": (26, 11, 10), "Granary": (15, 11, 11), "Building_Hall": (24, 22, 18), "Palace_Main": (46, 43, 32), "Pavilion_Nugak": (28, 23, 23)}
    for n, m, p, q, f in [s[:5] for s in SHOPS] + [("궁 정전", "Palace_Main", 770, 300, "S"), ("누각", "Pavilion_Nugak", 650, 374, "E")]:
        w, fr, bk = SZ[m]
        b = {"N": (p - w, p + w, q - fr, q + bk), "S": (p - w, p + w, q - bk, q + fr), "E": (p - bk, p + fr, q - w, q + w), "W": (p - fr, p + bk, q - w, q + w)}[f]
        d.rectangle(R(*b), fill=(150, 66, 54), outline=(60, 24, 20), width=3)
        g = R(*b)
        d.text(((g[0] + g[2]) / 2, (g[1] + g[3]) / 2), n, font=F(20), fill=(255, 240, 224), anchor="mm")
    d.rectangle(R(464, 575, 194, 206), fill=(80, 70, 80))
    d.text((R(380, 0, 200, 0)[0], R(380, 0, 200, 0)[1]), "◀ 표본고(땅속 방 다섯)", font=F(22), fill=(40, 30, 40), anchor="lm")
    for t, p, q in (("꽃나무", 770, 520), ("승강기", 625, 504), ("서문", 512, 562), ("동문", 1018, 462), ("남문", 800, 822), ("정자", 538, 184), ("궁문", 770, 440)):
        d.text((R(p, 0, q, 0)[0], R(p, 0, q, 0)[1]), t, font=F(20), fill=(40, 30, 40), anchor="mm")
    x = int(860 * K) + 20
    d.rectangle([x - 20, 0, im.width, im.height], fill=(246, 243, 236))
    d.text((x, 30), "가라앉은 도성 절화", font=F(34), fill=(30, 26, 30))
    for i, (c, t, u) in enumerate(((COL[T1], "1층 저자  -20", "주막 · 약방 · 잡화. 문 셋이 모두 여기로 온다"), (COL[T2], "2층 장인 골목 · 안뜰  -60", "대장간 · 전장 / 동쪽 안뜰에 플레인 지부"), (COL[T3], "3층 척수관  -100", "검문과 우리, 사냥 도구"), (COL[BT], "바닥 궁  -140", "궁, 갇힌 꽃밭, 큰 꽃나무, 표본고 굴"), ((238, 200, 96), "층을 잇는 넓은 돌길", "층마다 끝에서 끝으로 엇갈려 내려간다"), ((90, 130, 190), "두레 승강기", "저자 ↔ 궁. 아래에서 처음 열어야 위에서 탄다"), ((226, 140, 176), "큰 꽃나무", "둥근 테 = 꽃이 퍼지는 폭. 우듬지만 땅 위로 65쯤 솟는다"))):
        y = 110 + i * 92
        d.rectangle([x, y, x + 40, y + 40], fill=c, outline=(60, 50, 40), width=2)
        d.text((x + 54, y - 4), t, font=F(23), fill=(30, 26, 30))
        d.text((x + 54, y + 30), u, font=F(17), fill=(90, 84, 80))
    d.text((x, 800), "들판 높이 = +22", font=F(20), fill=(90, 84, 80))
    im.save("C:/claude/절화_설계도.png")


def lev0(p, q):
    return (level(p + .5, q + .5) or (0,))[0]


if __name__ == "__main__":
    draw()
