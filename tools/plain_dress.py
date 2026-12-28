# -*- coding: utf-8 -*-
"""plain_dress.py — 평원 2판의 꾸밈(2026-12-28): 절화 성벽·궁·기능 건물 일곱·갇힌 꽃밭·빈 들·꽃 웅덩이·활 언덕 꽃나무. green_build.py 가 부른다: build(P, S, G, views, spots).

전부 손으로 적은 자리 표. 좌표 = 설계도 (p, q). 틀 = ServerStorage.JeolhwaKit(기와집·담·문) · GreenKit(V_*, models/green_kit.py) · ForestKit(나무).
절화 집과 그 안은 plain_pit.py → pit_rooms.py · region_rooms.py."""
import math
from types import SimpleNamespace

import geo_build as B
import mine_town as TOWN

YAW = {"N": 0, "S": 180, "E": -90, "W": 90}
WARM = (255, 206, 144)
LI, SL = "Limestone", "Slate"
HIT = {   # 새 틀의 안 보이는 부딪힘 상자 (x0, x1, 밑, 위, z0, z1), 앞 = -z
    "V_Blossom": [(-9, 9, -2, 26, -9, 9), (-4, 14, 26, 66, -7, 6)], **{"V_Bloom_" + k: [(-1.8, 1.8, -1, 17, -1.8, 1.8)] for k in "ABC"},
    **{"V_Sign_" + k: [(-6.6, -4.2, -1, 16, -1.2, 1.2), (4.2, 6.6, -1, 16, -1.2, 1.2), (-3.4, 3.4, 2, 11, -2.4, 2.4)] for k in ("Store", "Herb", "Bank", "Smith", "Inn", "Spine", "Guild")},
    **{"V_Bed_" + k: [(-9, 9, -1, 1.4, -4, 4)] for k in "ABC"}, "V_Rack": [(-8, 8, 0, 9, -1.2, 1.2)], "V_Stone_Lamp": [(-1.4, 1.4, 0, 9, -1.4, 1.4)], "V_Board": [(-5.6, 5.6, 0, 9, -.6, .6)],
    "V_Vat": [(-3.2, 3.2, -1, 10, -3.2, 3.2)], "V_Vat_Big": [(-7.6, 7.6, -1, 20, -7.6, 7.6)], "V_Cage": [(-5.4, -4.6, 0, 9, -5.4, 5.4), (4.6, 5.4, 0, 9, -5.4, 5.4), (-5.4, 5.4, 0, 9, 4.6, 5.4), (-5.4, .2, 0, 9, -5.4, -4.6), (-5.4, 5.4, -.3, .5, -5.4, 5.4)], "V_Jar_Shelf": [(-4.7, 4.7, 0, 9.2, -1.1, 1.1)], "V_Cage_Broken": [(-5.4, 5.4, 0, 9, -5.4, 5.4)],
}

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
    ("Bush_A", 286, 652, 0, 1), ("Bush_B", 330, 576, 40, 1), ("Bush_A", 420, 640, 90, 1), ("Bush_B", 478, 560, 10, 1.1), ("Bush_A", 610, 836, 0, 1.1), ("Bush_B", 806, 836, 60, 1), ("Bush_A", 1090, 460, 30, 1), ("Bush_B", 1108, 536, 0, 1.1), ("Bush_A", 1240, 340, 70, 1), ("Bush_B", 720, 130, 15, 1),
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
        tall, legs = y > 50, 2 + (y > 50 and u1 - u0 > 130)
        for i in range(legs):
            s = u0 + (u1 - u0) * (i + 1) / (legs + 1)
            w = 5.5 if tall else 1.6
            box("다리 기둥", s - w, s + w, v0 + 2, v1 - 2, -2, y - 1.8, "st3")
            for k, (o, a_, b_) in enumerate(((5, 0, 26), (2.4, 26, 58), (3.6, y - 13, y - 7.5), (8, y - 7.5, y - 2.5)) if tall else ()):           # 골짜기를 건너는 높은 다리: 발치는 굵고 판 밑은 어깨를 벌린다
                box("다리 기둥", s - w - o, s + w + o, v0 + 2 - min(o, 4) * (k < 2), v1 - 2 + min(o, 4) * (k < 2), a_ - 4 * (k == 0), b_, ("st3", "st2", "st1", "st2")[k])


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

    import plain_pit
    bad += plain_pit.build(P, S, G, kit, views, spots)
    n = 0
    for zone, group, table in (("들", "들풀", FIELD),):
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

    for n, p, q, yaw in (("나루", 60, 612, -90), ("활 언덕", 1240, 170, -45), ("휴식처", 232, 846, 180)):
        spots.append(dict(zone="들", name=n, tag="TeleportSpot", at=[X(p), at(p, q) + 3.2, Z(q)], yaw=yaw, attributes=dict(SpotName=n, Region="평원")))
    eye = lambda p, q, r, s, y: views.append(("평원 %d" % (len(views) + 1), X(p), Z(q), at(p, q), X(r), Z(s), y, True))                    # noqa: E731
    for v in VIEWS:
        eye(*v)
    return bad


VIEWS = [(60, 610, 770, 497, 50), (340, 600, 770, 497, 50), (300, 260, 340, 420, 14), (430, 660, 330, 720, 34), (590, 880, 600, 970, 14), (1180, 440, 1270, 120, 120), (1270, 200, 1270, 100, 120), (1240, 180, 770, 497, 60), (236, 850, 232, 806, 46), (880, 860, 770, 497, 40), (1100, 300, 770, 497, 44), (1290, 900, 770, 497, 50)]
