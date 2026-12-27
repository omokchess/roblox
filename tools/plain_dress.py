# -*- coding: utf-8 -*-
"""plain_dress.py — 평원 2판의 꾸밈(2026-12-28): 절화 성벽·궁·기능 건물 일곱·갇힌 꽃밭·빈 들·꽃 웅덩이·활 언덕 꽃나무. green_build.py 가 부른다: build(P, S, G, views, spots).

전부 손으로 적은 자리 표. 좌표 = 설계도 (p, q). 틀 = ServerStorage.JeolhwaKit(기와집·담·문) · GreenKit(V_*, models/green_kit.py) · ForestKit(나무).
집 안 물건은 tools/Jeolhwa_Interiors.luau 가 지은 뒤에 놓는다(집마다 표가 따로 있다)."""
import math
from types import SimpleNamespace

import geo_build as B
import mine_town as TOWN
import sanc_build as SB
from mire_town import furn

YAW = {"N": 0, "S": 180, "E": -90, "W": 90}
WARM = (255, 206, 144)
LI, SL = "Limestone", "Slate"
HIT = {   # 새 틀의 안 보이는 부딪힘 상자 (x0, x1, 밑, 위, z0, z1), 앞 = -z
    "V_Blossom": [(-9, 9, -2, 26, -9, 9), (-4, 14, 26, 66, -7, 6)], **{"V_Bloom_" + k: [(-1.8, 1.8, -1, 17, -1.8, 1.8)] for k in "ABC"},
    **{"V_Sign_" + k: [(-6.6, -4.2, -1, 16, -1.2, 1.2), (4.2, 6.6, -1, 16, -1.2, 1.2), (-3.4, 3.4, 2, 11, -2.4, 2.4)] for k in ("Store", "Herb", "Bank", "Smith", "Inn", "Spine", "Guild")},
    **{"V_Bed_" + k: [(-9, 9, -1, 1.4, -4, 4)] for k in "ABC"}, "V_Rack": [(-8, 8, 0, 9, -1.2, 1.2)], "V_Stone_Lamp": [(-1.4, 1.4, 0, 9, -1.4, 1.4)], "V_Board": [(-5.6, 5.6, 0, 9, -.6, .6)],
    "V_Vat": [(-3.2, 3.2, -1, 10, -3.2, 3.2)], "V_Vat_Big": [(-7.6, 7.6, -1, 20, -7.6, 7.6)], "V_Cage": [(-5.4, -4.6, 0, 9, -5.4, 5.4), (4.6, 5.4, 0, 9, -5.4, 5.4), (-5.4, 5.4, 0, 9, 4.6, 5.4), (-5.4, .2, 0, 9, -5.4, -4.6), (-5.4, 5.4, -.3, .5, -5.4, 5.4)], "V_Jar_Shelf": [(-4.7, 4.7, 0, 9.2, -1.1, 1.1)], "V_Cage_Broken": [(-5.4, 5.4, 0, 9, -5.4, 5.4)],
}

# ================================================================ 절화
# 담: (북서 끝에서 p 또는 q 쪽으로, 줄 자리, 어디서, 어디까지, 바닥 높이). 문 자리는 비운다
WALLS = [("p", 164, 504, 580, 34), ("p", 164, 582, 958, 48), ("p", 164, 960, 1036, 34), ("q", 504, 166, 580, 34), ("q", 504, 620, 776, 34), ("q", 1036, 166, 480, 34), ("q", 1036, 520, 558, 34), ("q", 1036, 562, 718, 40), ("q", 1036, 722, 776, 34),
         ("p", 776, 506, 740, 34), ("p", 776, 800, 1034, 34), ("p", 427, 582, 740, 48), ("p", 427, 800, 958, 48), ("q", 583, 166, 425, 48), ("q", 957, 166, 425, 48)]
GATES = [("Gate_Palace", 770, 770, 0, 34), ("Gate_Palace", 770, 424, 0, 48), ("Gate_Hall", 1032, 500, 90, 34), ("Gate_Hall", 508, 600, -90, 34)]
PALACE = [("Palace_Main", 770, 300, 180), ("Pavilion_Nugak", 650, 374, -90, 1, 0), ("Tower_Bell", 890, 372, 90), ("Sundial", 836, 356, 180),
          *(("Corridor", p, 262, 180) for p in (604, 624, 644, 664, 684, 704, 836, 856, 876, 896, 916, 936)), ("Pavilion_Jeongja", 770, 206, 180),
          ("V_Stone_Lamp", 746, 352, 0), ("V_Stone_Lamp", 794, 352, 0), ("V_Stone_Lamp", 746, 398, 0), ("V_Stone_Lamp", 794, 398, 0), ("V_Stone_Lamp", 716, 280, 0), ("V_Stone_Lamp", 824, 280, 0)]
# 기능 건물: (무리 이름, 틀, p, q, 보는 쪽, 표지, 표지 자리, 바닥 높이, 문 틀, 문 z, 문 폭·높이, 방(벽 바깥 면 x0 x1 y0 y1 z0 z1))
HOUSE = ("V_Lattice_S", -8.5, 6.4, 8.3, (-14, 14, 1.4, 20, -9, 9))
SHOPS = [
    ("잡화 저자", "Shop_Row5", 646, 594, "E", "Store", 668, 562, 1.1, None),
    ("약방", "Building_House", 648, 676, "E", "Herb", 670, 700, 1.8, HOUSE),
    ("전장", "Granary", 896, 592, "W", "Bank", 872, 570, 2.7, ("V_Lattice_S", -6.6, 6.0, 8.3, (-12.6, 12.6, 2.3, 19, -7.6, 7.6))),
    ("대장간", "Building_House", 894, 676, "W", "Smith", 870, 700, 1.8, HOUSE),
    ("주막", "Building_HouseLM", 684, 748, "N", "Inn", 660, 726, 1.8, ("V_Lattice_S", -7.6, 6.4, 8.3, (-14, 17, 1.4, 20, -27, 8))),
    ("척수관", "Building_Hall", 1008, 640, "W", "Spine", 966, 612, 3.9, ("V_Lattice_M", -13.2, 5.8, 11.6, (-20, 20, 3.4, 30, -13.6, 13.6))),
    ("플레인 지부", "Building_Hall", 858, 746, "N", "Guild", 828, 724, 3.9, ("V_Lattice_M", -13.2, 5.8, 11.6, (-20, 20, 3.4, 30, -13.6, 13.6))),
]
# 마당 물건: (틀, p, q[, 돌림, 배율, 더한 높이])
YARD = [
    ("V_Board", 704, 566, 180), ("Yard_Jangdok", 622, 706, 90), ("Yard_Jangdok", 668, 768, 0), ("Yard_Jangdok", 1008, 700, 0),
    ("Pyeongsang", 716, 726, 0), ("Pyeongsang", 728, 736, 90), ("Soban", 716, 726, 0, 1, 1.32),
    ("V_Rack", 652, 650, 90), ("V_Rack", 662, 654, 90), ("V_Rack", 548, 500, 0), ("V_Rack", 548, 512, 0), ("V_Rack", 548, 524, 0), ("V_Rack", 572, 506, 0), ("V_Rack", 572, 518, 0), ("V_Rack", 572, 530, 0),
    ("Stall_Baskets", 594, 512, 90), ("Stall_Crates", 594, 524, 90), ("Yard_Well", 604, 484, 0),
    # 광장 네 귀의 꽃나무 자리
    ("V_Bed_A", 716, 590, 90), ("V_Bed_B", 733, 581, 0), ("V_Bloom_A", 732, 594, 40, 1.05), ("V_Bed_C", 824, 590, 90), ("V_Bed_A", 807, 581, 0), ("V_Bloom_C", 808, 594, 200, 1.05),
    ("V_Bed_B", 716, 694, 90), ("V_Bed_C", 733, 703, 0), ("V_Bloom_B", 732, 690, 120, 1.05), ("V_Bed_A", 824, 694, 90), ("V_Bed_B", 807, 703, 0), ("V_Bloom_A", 808, 690, 300, 1.05),
    # 주막 뒷마당
    ("Pyeongsang", 640, 744, 90), ("Pyeongsang", 650, 744, 90), ("Soban", 645, 744, 0), ("Prop_Well", 722, 762, 0), ("Suldok", 706, 766, 0), ("Suldok", 700, 768, 40),
    # 돌담길: 낮은 돌담이 골목을 만든다
    ("Wall_Stone", 556, 556, 0), ("Wall_Stone", 576, 556, 0), ("Wall_Stone", 616, 540, 90), ("Wall_Stone", 616, 520, 90), ("Wall_Stone", 560, 650, 90), ("Wall_Stone", 560, 670, 90), ("Wall_Stone", 560, 690, 90),
    ("Wall_Stone", 596, 734, 0), ("Wall_Stone", 576, 734, 0), ("Wall_Stone", 912, 540, 0), ("Wall_Stone", 932, 540, 0), ("Wall_Stone", 952, 540, 0), ("Wall_Stone", 936, 700, 90), ("Wall_Stone", 936, 720, 90), ("Wall_Stone", 960, 740, 0), ("Wall_Stone", 980, 740, 0),
    ("Wall_Stone", 830, 452, 0), ("Wall_Stone", 850, 452, 0), ("Wall_Stone", 870, 452, 0), ("Wall_Stone", 700, 452, 0), ("Wall_Stone", 680, 452, 0),
]
LAMPS = [(748, 480), (792, 480), (748, 524), (792, 524), (748, 736), (792, 736), (560, 582), (560, 618), (620, 582), (620, 624), (690, 640), (850, 612), (850, 668), (900, 628), (900, 652), (840, 484), (840, 516), (920, 484), (920, 516), (700, 700), (838, 700)]
# 깔판: (a, b, c, d, 바닥 높이, 무늬)
PAVE = [(752, 788, 470, 571, 34, 0), (690, 850, 571, 713, 34, 1), (752, 788, 713, 758, 34, 0), (530, 690, 587, 613, 34, 0), (788, 1012, 487, 513, 34, 0), (850, 930, 632, 648, 34, 0), (964, 984, 632, 648, 40, 0),
        (752, 788, 343, 412, 48, 0), (712, 752, 344, 410, 48, 1), (788, 828, 344, 410, 48, 1), (764, 776, 222, 262, 48, 0), (660, 690, 668, 684, 34, 0), (852, 880, 668, 684, 34, 0)]
# 잔디 마당(판보다 살짝 높다)
LAWN = [(512, 570, 176, 300), (512, 574, 316, 420), (512, 620, 440, 486), (640, 740, 440, 560), (512, 546, 536, 580), (512, 552, 626, 764), (572, 624, 626, 726), (572, 640, 740, 768), (800, 902, 440, 482), (930, 1028, 440, 482), (800, 880, 518, 562), (906, 1026, 548, 556), (944, 1026, 726, 768), (890, 926, 700, 768),
        (968, 1028, 176, 300), (968, 1028, 316, 430), (592, 716, 172, 250), (824, 948, 172, 250), (716, 758, 172, 230), (782, 824, 172, 230), (842, 946, 282, 344), (842, 872, 390, 418), (910, 946, 390, 418), (592, 712, 282, 318)]
# 꽃 그림: 왼쪽 위 (p, q), 칸 크기, 줄. A~D 꽃 무더기, W 흰 꽃 드문드문, 1~3 돌 테 꽃밭(가로), 4~6 꽃밭(세로), P·Q 분홍 꽃나무, Y 흰 꽃나무, . 빈 자리
BLOOM = [
    # 갇힌 꽃밭(궁 뒤뜰): 온 나라의 꽃을 여기 모아 가뒀다
    (596, 176, 9.4, ["PACABDAQ.CAB.", "AACCABBAADDCA", "CBBAPDDCCAABC", "DAABBCCDAYBBA", "ACQDDAABBCCDD", "BBCCAADDCCAAB", "A.CBBA.CDDA.C", "CAABDDCAABBCA"]),
    (720, 176, 9.4, ["AABC", "CDAB", "BBCA", "DAAB", "ACDC", "BBAA"]), (786, 176, 9.4, ["BCAA", "ADDB", "CAAC", "BBDA", "ACCB", "DAAB"]),
    (828, 176, 9.4, ["BA.CAQABDCCAP", "CDDAABBCCAADB", "AABBYDDAACBBC", "BCCAADDBBCPAA", "DAABBCCAADDCB", "CADDAABBCCAAD", "A.BCCA.DDAB.C", "BAADDCBAACDBA"]),
    # 저자와 큰길의 꽃밭
    (736, 480, 19, ["4", "5", "6", "4"]), (804, 480, 19, ["5", "6", "4", "5"]), (736, 722, 19, ["6", "4"]), (804, 722, 19, ["5", "6"]),
    (646, 446, 10, ["AABBCCAAB", "P.....Q..", "CCAA..BBC", "AAB..P.CA", "..Q...AAB", "DDAACCDD.", "AABB..CCA", "BBCC.YAAB", "CAAB..BBA", "ABBCCAADD"]),
    (804, 444, 10, ["AACCBBDDAA", "..P...Q..C", "BBAACC..AA", "DDAABBCCAA"]), (932, 444, 10, ["AACCBBDDA", "P..Q...YB", "CCAABBDDA", "AABBCCAAD"]), (804, 524, 10, ["AABBCCDD", "..Q...P.", "CCDDAABB"]),
    (516, 180, 9.6, ["AP.BQ", "BBCCA", "CADDB", "YAABQ", "DDCAA", "AABBC", "PCCAB", "BADDA", "ACQCB", "BBAAC", "AACBB", "CYDDA"]), (516, 322, 9.6, ["ABBCQC", "PAADDA", "CCBBAA", "DAAPCC", "AACCBB", "QDDAAY", "BBCCAA", "AAPBBC", "CCAADD", "ADDBBA"]),
    (972, 180, 9.6, ["BAPCC", "AADDB", "CQBBA", "DDAAC", "ABBYD", "CCAAB", "PDDCA", "AABBC", "BCCAQ", "DAABB", "ACPDD", "BBCAA"]), (972, 320, 9.6, ["AAPBBC", "CCDDAA", "BBAAQC", "DAACCB", "YCCAAD", "ABBDDA", "CAPACC", "DDBBAA", "AACQBB", "BBAADC", "CCDDAA"]),
    (516, 444, 10, ["AABCCDDAAB", "P..Q...P.C", "CCDDAABBCC", "AABB......"]), (516, 632, 10, ["A.C", "PB.", "CAA", ".DB", "BYC", "AA.", "CDP", "BBA", "Q.C", "AAB", "CCD", "PAA", "ABB"]),
    (576, 634, 10, ["AABBC", "CQ.PA", "DDAAB", "BBCCA", "A.Q.D", "CCBAA", "YDDPB", "AACCB", "BBAAC"]), (576, 746, 10, ["AABBCC", "BBAAQD"]), (948, 744, 10, ["AABBCCDD", "P.CAA.QB"]), (894, 706, 10, ["ABC", "PCA", "BAD", "CQB", "AAC", "DBA"]),
    (846, 288, 10, ["AACCBBDDAA", "Q.BB.PAA.Q", "CCAADDBBCC", "AABBCCAADD", "P.DDAA.BBP", "BBCCAABBCC"]), (846, 396, 10, ["ABC", "PCA", "BBA"]), (914, 396, 10, ["CAB", "AQC", "DBA"]), (596, 288, 10, ["ABBCCAADDBBA", "P.AAQ.CCP.BB", "CCDDAABBCCAA"]),
]

# ================================================================ 담 밖
# 빈 들: s 꽃을 꺾어 간 그루터기 밭, w 겨우 남은 흰 꽃, g·h 억새
FIELD = [
    (270, 380, 11, ["g.hg.....", "hgg..g...", ".g..hgg..", "..g...hg.", "hg.g...gh", "ggh..hg..", ".hg...ggh", "g..gh..g."]), (380, 640, 11, ["sssssss", "ssswsss", "sssssss", "sssssws", "swsssss"]),
    (260, 640, 11, ["g..hgg.h", "hgg...gg", ".gh.gg..", "gg..hggh"]), (520, 100, 11, ["g.hgg...hg..g.h", ".gg..hg...ggh..", "h..gg..hg...g.g", "gg.h..gg..hgg.."]), (720, 40, 11, ["hg..ggh..g", ".ggh..gg.h", "g..gg.h..g"]),
    (60, 300, 11, ["g.h.g..h", ".gg..hg.", "h..gg..g", "gg.h..gg", ".hg.gg.."]), (60, 700, 11, ["hg.g", ".ggh", "g.hg", "ghg.", ".gg."]), (150, 520, 11, ["g.h..g.", ".gg.hg."]), (180, 660, 11, ["ghg", ".gg"]),
    (820, 850, 11, ["sssssss", "swsssss", "sssssss", "ssssssw", "sssswss", "sssssss"]), (1020, 850, 11, ["g.hgg.", "hgg..g", ".g.ghg", "gg.h.g", "h.gg.."]), (1160, 440, 11, ["sssss..ssssss", "sswss..sssssw", "sssss..ssssss", "ssssw..swssss"]),
    (1190, 500, 11, ["ghg..hg", ".g.gg.h", "hgg..gg"]), (1300, 620, 11, ["g.hgg", ".gg.h", "hg.gg", "gghg.", ".g.hg", "hgg.g"]), (1060, 560, 11, ["gh", "gg", "hg", ".g", "gh", "hg", "gg"]), (1060, 330, 11, ["g.h", "hgg", ".gg", "gh.", "ggh", "h.g", "ggh"]),
    (920, 60, 11, ["g.hgg.hg", ".gg.hg.g", "h.gg..gh"]), (1210, 60, 11, ["ghg.....gh", "gg.......g", "h.........", "..........", "..........", "..........", "..........", "..........", "h.........", "gg......hg", "ghg...ghgg"]),
    (1160, 340, 11, ["hg.gg.h.", "gghg.gg.", ".gg.hg.g"]), (1240, 780, 11, ["gh.......g", "g.........", "h.........", "..........", "..........", "..........", ".........h", "g.......gg", "hg.....ghg"]), (1160, 960, 11, ["g.hgg.gh.g", ".gg.hgg.hg"]),
    (130, 710, 11, ["hg.g", "g.gh"]), (176, 930, 11, ["ghg.hgg.g", ".gghg.ghg", "hg.gg.hgg"]), (310, 750, 11, ["g.", "hg", ".g"]),
    # 꽃 웅덩이: 낮은 데라 못 보고 지나간 마지막 들꽃
    (492, 900, 9.6, ["AABBCWAACCBBAADDCCAAB", "CCDDAABBWAACCBBDDAACC", "BBAAWCCDDAABBCCAABBDA", "WAACCBBAADDCCAAWBBCCA", "DDCCAABB..CC..BBAADDW", "AAWBBCC.......AACCBBA", "CCAADDB......BBWAADDC", "BBCCAAWDDAACCBBAACCAA", "AADDBBCCAAWBBDDCCAABB"]),
]
# 들 전체 그림: 한 글자 = 25 스터드 네모 하나(서→동 56 칸, 북→남 40 줄). 글자마다 손으로 짠 무더기(CLUMP)
LANDS = """
.....bgbgd.ge...gbabgdg...bgb.bgagb.dgb.gaebgb....dgbgbe
.....gdebgab.e..bcgbagbcgb.g...agbgb.agfgbgag.gbbagb.gbd
.....bcgfgbg.g..dgbgaebgbag.bg.....................gbagb
...gbgabgbdg.gbbg.abgbcgbfg.gb.....................bggab
.gebgdbcgagb.........gbagbg.ebgdgb...gbgbag.agb....gbcgb
.bgagbgb.gdg.g........bgdbbg.gb.agbg.gdbgfb.bgb....gabgb
.dbgcgbagbgb..ebgd..................gb....bgab.....gbgdb
.gabgbdgbebg..gbabg.......................abdb.....bgabg
.bgfgbgagcbg..bgcgb.......................gbgb.gbagbagfb
.gbagdbgbgbd..abgbg.......................bgeb.dbgcbgbgb
.bgbgbcgagbg..bdgag.......................agbg.bggagbdgb
.bcgabgbdgeb..gbgba.......................bgab.gbgbagbcg
.dgbgbagbgbg..gagbd.......................gbdb.agbgdgbga
.gbagebgbcgb..bgcbg.......................bgcgbgbgagb.gb
.bgcgbgdgbag..bggab.......................abgbgbfgbcg.bg
.agbdgbagbgb..gebgb.......................gbabgdbgbgabgb
.gbgbagcgdgb..bgbag.......................bfgbagb.gbgagb
...bgbgbagbe..agcgb.......................gbgbgbg.agbdbg
...................gb.....................bagb...bgbgcgb
...................bg...........................gbabgbag
..gbgbgbgbg..gbbgdbgb...........................bgbgdgbg
gbdgagcgbabgbgagbbcgb.......................gbgb.gbabgbe
bgagbgbgdgbgbdgbgagbb.....................gbcgbagdgbgbgb
......................bg..................bgbdgb.bg...ag
.....................gb...................gebgbgagb...bg
bcgbg.gbg.gbgb.gbgbgb.....................bgagfgbcb...gb
gbagb.bcgbagbdgbagbgb.....................abgbgbgbg...bg
..gb...gbgabgbgb.sss......................gbcbgag.gbgbgb
.......bggbgbgag..........................bgbgabgbagbdgb
.....gbgbdbagb.gb.bg......................agbdgbgbgbgagb
.....bgagbgb.gb.gdgb......................bgbgbgdgbcgbgb
..bg.gb.....g.b.gbgag..gbgbagb..gbagbgb..gbbgagb.....gbg
..gb.bd.....b.g.bgbcgbgbgdgbg....bgbdgbgbgagbgbg.....bga
..bg.gb.....g.b..................................ggb.gbb
..gbgbg.....b.bg..gb.....g....gb.......gbgbbg.bgagb..bgb
..bdbgabgb.gbagbg.bg...........bgdg....bgbgdgbgbagb..gbg
..gbgbgdgbgb.gbgb.g............gbgagb..gabgbgbg.gbgb.gbb
..bgbgbgbgagbdgb..b............bagbgbgbgbgbdbgb.bgab.bgg
.....gbagbgbgbag...............gbgdgbagbbgbgbag.gbgbgagb
.....bgbcgbdgbgb...............bgbgbgbcgbgagbdg.bgbgbgbe
""".strip("\n").split("\n")
CLUMP = {   # (틀, 동, 남, 배율)
    "a": [("V_Pampas_A", -7, -6, 1), ("V_Pampas_B", 1, -8, 1.1), ("V_Pampas_A", 6, 1, .9), ("V_Pampas_B", -4, 5, 1), ("V_Tuft_C", 8, 9, 1), ("V_Tuft_A", -9, 9, 1)],
    "b": [("V_Tuft_C", -6, -7, 1), ("V_Tuft_A", 5, -5, 1.1), ("V_Tuft_C", 8, 7, 1.1), ("V_Tuft_B", -7, 6, 1), ("V_Tuft_A", 0, 2, .9)],
    "c": [("V_Tuft_C", -7, 2, 1), ("V_Flower_W", 4, -5, 1), ("V_Tuft_A", 7, 7, 1), ("V_Flower_W", -5, 8, .8), ("V_Tuft_B", -3, -8, 1)],
    "d": [("바위", -4, -3, 1), ("V_Tuft_B", 6, 4, 1), ("V_Tuft_A", -8, 7, 1), ("V_Tuft_C", 7, -8, 1)],
    "e": [("Birch_A", -6, -5, 1), ("Birch_A", 6, 1, .86), ("Birch_A", -3, 8, 1.1), ("V_Tuft_A", 3, -8, 1), ("V_Tuft_C", 8, 9, 1)],
    "f": [("Oak_A", 0, -2, 1), ("Bush_A", 8, 7, .9), ("V_Tuft_B", -8, 7, 1.1), ("V_Tuft_A", -9, -6, 1)],
    "g": [("V_Tuft_C", 2, -7, 1.1), ("V_Pampas_B", -7, 1, .9), ("V_Tuft_A", 7, 3, 1), ("V_Tuft_C", -3, 8, 1)],
    "s": [("V_Stubble", -6, -6, 1), ("V_Stubble", 6, -5, 1), ("V_Stubble", -5, 6, 1), ("V_Stubble", 6, 6, 1)],
}
BOULDER = [   # 들 바위: 땅에 묻힌 넓은 덩이 둘셋 (x0, x1, z0, z1, 높이, 풀)
    [(-9, 5, -5, 6, 3.4, 1), (2, 10, -8, 2, 5.6, 0), (-6, 1, 4, 10, 1.6, 1)], [(-6, 8, -7, 4, 4.6, 1), (-11, -3, -2, 8, 2.4, 0), (5, 11, 1, 9, 1.4, 1)],
    [(-10, 1, -7, 3, 2.6, 0), (-2, 9, -4, 8, 4.0, 1)], [(-4, 10, -6, 6, 2.8, 1), (-8, 0, -9, -1, 6.4, 1), (3, 8, 4, 11, 1.2, 0)],
]
TREES = [   # 들 나무(ForestKit): (틀, p, q, 돌림, 배율)
    ("Oak_A", 176, 176, 20, 1.1), ("Birch_A", 222, 160, 70, 1), ("Oak_B", 84, 160, 130, 1), ("Birch_A", 70, 380, 10, 1.05), ("Oak_A", 214, 424, 200, 1), ("Birch_A", 236, 404, 40, .9), ("Oak_B", 296, 176, 60, 1.1), ("Birch_A", 270, 220, 140, 1), ("Oak_A", 470, 122, 30, 1.15), ("Birch_A", 452, 160, 80, 1),
    ("Oak_B", 640, 126, 10, 1), ("Birch_A", 612, 80, 90, 1.05), ("Oak_A", 806, 60, 160, 1), ("Birch_A", 836, 90, 15, .95), ("Oak_B", 454, 350, 220, 1.1), ("Birch_A", 468, 392, 45, 1), ("Oak_A", 446, 520, 100, 1), ("Birch_A", 292, 540, 65, 1), ("Oak_B", 250, 700, 25, .95),
    ("Oak_A", 440, 740, 310, 1.2), ("Birch_A", 416, 716, 20, 1), ("Birch_A", 456, 776, 95, 1.05), ("Oak_B", 1078, 250, 50, 1.15), ("Birch_A", 1090, 216, 120, 1), ("Birch_A", 1104, 284, 5, .95), ("Oak_A", 1118, 626, 80, 1.15), ("Birch_A", 1096, 600, 35, 1), ("Birch_A", 1140, 664, 150, 1),
    ("Oak_B", 1354, 582, 15, 1.1), ("Birch_A", 1328, 548, 75, 1), ("Oak_A", 1364, 688, 240, 1), ("Birch_A", 1184, 396, 60, 1), ("Oak_A", 1076, 780, 190, 1.05), ("Birch_A", 1062, 818, 30, 1), ("Oak_B", 850, 894, 70, 1.1), ("Birch_A", 878, 860, 110, 1), ("Oak_A", 1056, 968, 20, 1.1), ("Birch_A", 1090, 950, 85, 1),
    ("Oak_B", 1190, 740, 40, 1), ("Birch_A", 1172, 720, 100, 1), ("Oak_A", 1190, 968, 5, 1.1), ("Oak_B", 186, 950, 60, 1), ("Birch_A", 336, 940, 130, 1.05), ("Oak_A", 334, 720, 20, 1), ("Birch_A", 140, 740, 0, 1), ("Oak_B", 176, 880, 200, .9), ("Birch_A", 760, 960, 45, 1), ("Oak_A", 740, 990, 0, 1),
    ("Birch_A", 1226, 780, 30, .95), ("Oak_A", 1340, 916, 100, 1), ("Birch_A", 1210, 62, 15, 1), ("Birch_A", 1336, 206, 60, 1),
    ("Bush_A", 262, 598, 0, 1), ("Bush_B", 330, 576, 40, 1), ("Bush_A", 420, 624, 90, 1), ("Bush_B", 478, 560, 10, 1.1), ("Bush_A", 684, 836, 0, 1.1), ("Bush_B", 816, 836, 60, 1), ("Bush_A", 1090, 460, 30, 1), ("Bush_B", 1108, 536, 0, 1.1), ("Bush_A", 1240, 340, 70, 1), ("Bush_B", 720, 130, 15, 1),
    ("Bush_A", 366, 260, 45, 1.1), ("Bush_B", 298, 330, 0, 1), ("Bush_A", 368, 440, 80, 1), ("Bush_B", 86, 560, 20, 1), ("Bush_A", 200, 590, 100, 1), ("Bush_B", 150, 640, 0, 1.1), ("Bush_A", 1000, 100, 0, 1.1), ("Bush_B", 930, 40, 50, 1), ("Bush_A", 1180, 280, 20, 1), ("Bush_B", 1250, 700, 0, 1),
]
REST = [("Z_Canopy", 216, 808, 0, 1.1), ("Z_Mat_Set", 216, 808, 10, 1.0), ("Z_Hearth", 216, 830, 0, 1.1), ("Z_Bedroll", 196, 804, 0), ("Z_Bedroll", 238, 806, 10), ("Z_Pack_Pile", 206, 840, 20, 1.0), ("Z_Waystone", 262, 848, 0, 1.2)]
KEYS = {**{k: "V_Flower_" + k for k in "ABCD"}, "W": "V_Flower_W", "w": "V_Flower_W", "s": "V_Stubble", "g": "V_Pampas_A", "h": "V_Pampas_B", "P": "V_Bloom_A", "Q": "V_Bloom_B", "Y": "V_Bloom_C", **{str(i + 1): "V_Bed_" + "ABC"[i % 3] for i in range(6)}}
JIT = ((.3, -.2), (-.25, .3), (.1, .35), (-.35, -.1), (.35, .15), (0, -.35), (-.15, .1), (.2, .3), (-.3, -.3))      # 줄이 반듯해 보이지 않게 칸 안에서 비켜 놓는 몫


def bridge(P, G, S):
    """개울의 돌다리 둘: 물에 선 기둥 위에 긴 돌판, 양옆 낮은 돌난간"""
    P.group = "돌다리"
    for n, (_, a, b, c, d, y) in enumerate(G.D["decks"]):
        we = b - a > d - c                                                                    # 동서로 건너나
        u0, u1, v0, v1 = (a, b, c, d) if we else (c, d, a, b)

        def box(nm, s, e, f, g, y0, y1, col):
            P.box(nm, *((G.X(s), G.X(e), y0, y1, G.Z(f), G.Z(g)) if we else (G.X(f), G.X(g), y0, y1, G.Z(s), G.Z(e))), col, LI)
        w = (v1 - v0 - 3) / 3
        for k in range(3):
            for i, (s, e) in enumerate(((0, .38), (.38, .7), (.7, 1)) if k % 2 else ((0, .27), (.27, .66), (.66, 1))):
                box("다리 판", u0 - 2 + (u1 - u0 + 4) * s + .05, u0 - 2 + (u1 - u0 + 4) * e - .05, v0 + 1.5 + w * k + .05, v0 + 1.5 + w * (k + 1) - .05, y - 1.8, y + .12 + .05 * ((i + k) % 3), ("pv0", "pv1", "pv2")[(i * 2 + k) % 3])
        for f in (v0, v1 - 1.6):
            box("다리 귀틀", u0 - 2, u1 + 2, f, f + 1.6, y - 2.4, y + .5, "st2")
            m = max(3, round((u1 - u0) / 9))
            for i in range(m + 1):
                s = u0 + (u1 - u0) * i / m
                box("난간 기둥", s - .8, s + .8, f - .05, f + 1.65, y + .5, y + 4.2, "st1")
                box("난간 갓", s - 1.05, s + 1.05, f - .3, f + 1.9, y + 4.2, y + 5, "st0")
                if i < m:
                    box("난간 돌대", s + .8, s + (u1 - u0) / m - .8, f + .35, f + 1.25, y + 2.6, y + 3.5, "st0")
        for i in range(2):
            s = u0 + (u1 - u0) * (i + 1) / 3
            box("다리 기둥", s - 1.6, s + 1.6, v0 + 2, v1 - 2, -2, y - 1.8, "st3")


def pond(P, G):
    """누각이 선 네모 못: 땅 위로 두른 돌 테 안에 물"""
    P.group = "궁 못"
    a, b, c, d, y = 602, 698, 326, 418, 48
    X, Z = G.X, G.Z
    for i, (p0, p1, q0, q1) in enumerate(((a, b, c, c + 3), (a, b, d - 3, d), (a, a + 3, c + 3, d - 3), (b - 3, b, c + 3, 366), (b - 3, b, 382, d - 3))):
        P.box("못 돌 테", X(p0), X(p1), y - 1, y + 1.7 + .03 * i, Z(q0), Z(q1), ("st1", "st2")[i % 2], LI)
    P.box("못 바닥", X(a + 3), X(b - 3), y - .5, y + .18, Z(c + 3), Z(d - 3), "bedD", SL)
    P.box("늪물", X(a + 3), X(b - 3), y + .5, y + 1.0, Z(c + 3), Z(d - 3), "pool", "Glass", t=.28, hit=False)
    for i, (p0, p1) in enumerate(((672, 681), (681, 690), (690, 699))):
        P.box("못 다리", X(p0), X(p1), y + .2, y + 1.9 + .04 * i, Z(367), Z(381), ("pv0", "pv1", "pv2")[i], LI)
    P.box("못 다리", X(699), X(703), y - .5, y + .95, Z(367), Z(381), "pv1", LI)


def smith_yard(P, G, S):
    """대장간: 뒤 벽 화덕의 굴뚝과 앞마당 일감"""
    P.push(G.X(894), 34, G.Z(676), YAW["W"])
    for i, (w, y0, y1, c) in enumerate(((7, 0, 9, "st3"), (6, 9, 16, "st2"), (5, 16, 23, "st3"), (4.2, 23, 29, "st2"), (5.2, 29, 30.4, "st1"))):
        P.box("굴뚝", 7 - w / 2, 7 + w / 2, y0 - .5, y1, 12.6 - w / 2, 12.6 + w / 2, c, LI)
    P.box("굴뚝 구멍", 5.8, 8.2, 30.3, 30.5, 11.4, 13.8, "bedD", SL, steam=1.2)
    furn(P, ("Forge", 7, 5.6, 0, .92, 1.8), ("Anvil", 1.4, .6, 20, 1.0, 1.8), ("Quench_Tub", 11, 1.4, 0, .9, 1.8), ("Tool_Wall", -6, 7.6, 0, .95, 3), ("Smith_Bench", -6, 5.6, 0, .9, 1.8), ("Weapon_Rack", -11.8, .4, -90, .95, 1.8), ("Coal_Bin", 11.4, -4.6, 90, .9, 1.8),
         ("Grindstone", -10, -13.5, 0, 1, 0), ("Sacks", -13.4, -12, 30, .8, 0))
    P.box("화덕숯", 6.4, 7.6, 5.1, 5.4, 3.4, 4.4, "lava", "Neon", hit=False, light=[255, 160, 90, 26, 1.4])
    P.pop()


def build(P, S, G, views, spots):
    X, Z, bad = G.X, G.Z, []
    B.C.update(beam=(94, 72, 56), beamD=(76, 58, 47), st0=(206, 203, 190), st1=(193, 190, 176), st2=(178, 175, 161), st3=(164, 161, 148), st4=(146, 144, 132), stW=(214, 211, 199), pv0=(192, 187, 170), pv1=(180, 175, 158), pv2=(170, 165, 149), pv3=(159, 155, 140))
    at = lambda p, q: S.at(X(p), Z(q))  # noqa: E731

    def kit(n, p, q, yaw=0, s=1, dy=0.0, y=None):
        g = at(p, q) if y is None else y
        if g is None:
            return bad.append("바다 위 물건 %s (%d, %d)" % (n, p, q))
        if n[0] == "Z":
            import canyon_town as T
            P.push(X(p), g + dy, Z(q))
            T.jars(P, (n, 0, 0, yaw, s))
            return P.pop()
        P.kit(n, X(p), round(g + dy, 3), Z(q), yaw, s)
        P.kits[-1] += [False, P.group]
        P.push(X(p), g + dy, Z(q), yaw)
        for b in HIT.get(n, ()):
            P.box("막이", *(v * s for v in b), "st3", "SmoothPlastic", t=1.0)
        P.pop()

    P.zone = "절화"
    P.group = "담"
    for ax, f, a, b, y in WALLS:
        n = max(1, math.ceil((b - a) / 19.7 - .1))
        for i in range(n):
            u = a + 10 + (b - a - 20) * i / max(1, n - 1) if n > 1 else (a + b) / 2
            kit("Wall_Segment", *((u, f) if ax == "p" else (f, u)), 0 if ax == "p" else 90, y=y)
    for p, q, yaw, y in ((504, 164, 0, 34), (1036, 164, 90, 34), (504, 776, 0, 34), (1036, 776, 0, 34)):
        kit("Wall_Corner", p, q, yaw, y=y)
    P.group = "문"
    for n, p, q, yaw, y in GATES:
        kit(n, p, q, yaw, y=y)
    P.group = "궁"
    for r in PALACE:
        kit(*r[:5], y=48)
    pond(P, G)
    P.push(X(770), 48, Z(300), 180)
    P.kit("V_Lattice_L", 0, 6.9, -18.5)
    P.kits[-1] += [False, "궁"]
    P.pop()
    for name, model, p, q, face, sign, sp, sq, fl, door in SHOPS:
        P.group = name
        y = 40 if name == "척수관" else 34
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
    smith_yard(P, G, S)
    P.group = "마당"
    for r in YARD:
        kit(*r)
    for p, q in LAMPS:
        kit("V_Stone_Lamp", p, q)
        P.put("등빛", (.3, .3, .3), (X(p), at(p, q) + 7, Z(q)), "amber", "SmoothPlastic", t=1.0, hit=False, light=[*WARM, 22, .5])
    P.group = "바닥"
    SB.on_road = lambda p, q, grow=0: False
    for i, (a, b, c, d, y, k) in enumerate(PAVE):
        SB.pave(P, a, b, c, d, y, ("큰", "잔")[k], i + 3)
    for i, (a, b, c, d) in enumerate(LAWN):
        y = at((a + b) / 2, (c + d) / 2)
        for j, (e, f) in enumerate(((a, (a * 3 + b * 2) / 5), ((a * 3 + b * 2) / 5, b))):
            P.box("마당 풀", X(e), X(f), y - .8, y + .3 + .06 * ((i + j) % 4), Z(c), Z(d), ("gr2", "gr3", "gr1", "gr4")[(i * 2 + j) % 4], "Grass")
    n = 0
    for zone, group, table in (("절화", "꽃", BLOOM), ("들", "들풀", FIELD)):
        P.zone, P.group = zone, group
        for p0, q0, step, rows in table:
            for j, row in enumerate(rows):
                for i, k in enumerate(row):
                    n += 1
                    if k == ".":
                        continue
                    u, v = JIT[n * 4 % 9]
                    bed = k.isdigit()
                    p, q = p0 + (i + .5 + (0 if bed else u)) * step, q0 + (j + .5 + (0 if bed else v)) * step
                    g = at(p, q)
                    if g is None:
                        continue
                    if not bed and k not in "PQY":                                              # 둘레가 고른 데만(턱에 걸치면 뜬다)
                        r = [at(p + a, q + b) for a, b in ((4, 0), (-4, 0), (0, 4), (0, -4))]
                        if None in r or max(r) - min(r) > .6 or any(G.ins(s[1:5], p, q) for s in G.D["ups"]):
                            continue
                    kit(KEYS[k], p, q, 90 if k in "456" else 0 if bed else n * 77 % 360, 1 if bed else (.92, 1.08, 1, 1.15, .86)[n % 5], .25 if zone == "절화" and not bed else 0)
    P.zone, P.group = "들", "들 무더기"
    busy = [(u - w / 2 - 4, u + w / 2 + 4, v - d / 2 - 4, v + d / 2 + 4) for _, u, v, w, d, _ in G.D["fights"]] + [(*G.D["rest"],), (478, 702, 886, 1000)]
    big = [(p, q) for _, p, q, *_ in TREES] + [(1270, 112)]

    def free(p, q, r, flat=.5):
        h = [at(p + a * r, q + b * r) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7))]
        if None in h or max(h) - min(h) > flat or any(G.ins(s[1:5], p, q) for s in G.D["ups"]) or any(b[0] - r < p < b[1] + r and b[2] - r < q < b[3] + r for b in G.D["rock"]):
            return False
        return not any(S.kind[int((X(p + a * r) - G.Land.X0) // 5), int((Z(q + b * r) - G.Land.Z0) // 5)] in (1, 4, 5) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)))
    for j, row in enumerate(LANDS):
        for i, k in enumerate(row):
            for m, (name, dp, dq, s) in enumerate(CLUMP.get(k, ())):
                n = i * 7 + j * 11 + m * 5
                if n % 4 in (1, 3):
                    dp = -dp
                if n % 4 > 1:
                    dq = -dq
                p, q = 25 * i + 12.5 + dp + JIT[n % 9][0] * 6, 25 * j + 12.5 + dq + JIT[n % 9][1] * 6
                soft = name[:3] == "V_T"
                if not free(p, q, 4 if soft else 7, .7) or (not soft and (any(G.ins(b, p, q) for b in busy) or any(math.dist((p, q), t) < 16 for t in big))):
                    continue
                if name == "바위":
                    g = at(p, q)
                    for e, (x0, x1, z0, z1, h, cap) in enumerate(BOULDER[n % 4]):
                        b = (X(p) + x0, X(p) + x1, Z(q) + z0, Z(q) + z1)
                        P.box("들 바위", b[0], b[1], g - 2.6, g + h - (.7 if cap else 0), b[2], b[3], ("rk0", "rk1", "rk3", "rk2")[(n + e) % 4], SL)
                        if cap:
                            P.box("들 바위 풀", b[0] - .25, b[1] + .25, g + h - .7, g + h, b[2] - .25, b[3] + .25, ("moss", "mossL", "mossD")[(n + e) % 3], "Grass")
                    continue
                kit(name, p, q, n * 67 % 360 if name[2:4] != "Pa" else n * 13 % 50 - 25, s * (.94, 1.06, 1.0)[n % 3], -.1 if name[0] == "V" else 0)
    P.group = "나무"
    for r in TREES:
        kit(*r)
    P.group = "활 언덕"
    kit("V_Blossom", 1270, 112, 200)
    P.group = "휴식처"
    for r in REST:
        kit(*r)
    P.put("등빛", (.3, .3, .3), (X(216), 44, Z(830)), "amber", "SmoothPlastic", t=1.0, hit=False, light=[*WARM, 34, .9])
    bridge(P, G, S)
    P.group = "나루"
    kit("Y_Pier", 6, 610, 90, 1, y=6.5)
    kit("Y_Boat", -26, 634, 70, 1.2, y=.4)

    for n, p, q, yaw in (("나루", 60, 612, -90), ("절화 정문", 770, 836, 0), ("절화 저자", 770, 664, 0), ("궁", 770, 404, 0), ("활 언덕", 1240, 170, -45), ("휴식처", 232, 846, 180)):
        spots.append(dict(zone="들", name=n, tag="TeleportSpot", at=[X(p), at(p, q) + 3.2, Z(q)], yaw=yaw, attributes=dict(SpotName=n, Region="평원")))
    import plain_under
    under = plain_under.build(P, G, kit)
    eye = lambda p, q, r, s, y: views.append(("평원 %d" % (len(views) + 1), X(p), Z(q), at(p, q), X(r), Z(s), y, True))                    # noqa: E731
    for v in VIEWS:
        eye(*v)
    for n, a, b in under:
        views.append((n, X(a[0]), Z(a[1]), a[2] - 4.5, X(b[0]), Z(b[1]), b[2], False))
    return bad


VIEWS = [(60, 610, 400, 596, 44), (340, 600, 560, 600, 46), (560, 600, 770, 620, 44), (770, 850, 770, 700, 48), (770, 690, 770, 520, 48), (720, 640, 640, 600, 42), (820, 640, 900, 640, 42), (770, 540, 770, 300, 70), (770, 400, 770, 300, 66), (640, 220, 800, 200, 56), (700, 440, 640, 380, 60), (560, 470, 600, 540, 40),
         (720, 720, 690, 750, 42), (930, 640, 1008, 640, 56), (300, 260, 340, 420, 14), (430, 600, 330, 720, 34), (590, 880, 600, 970, 14), (1180, 440, 1270, 120, 120), (1270, 200, 1270, 100, 120), (1240, 180, 770, 400, 60), (236, 850, 232, 806, 46), (880, 860, 600, 780, 40), (1100, 300, 900, 480, 44), (1290, 900, 900, 700, 50)]
