# -*- coding: utf-8 -*-
"""wood_town.py — 하이우드(2026-12-28 3판): 세계수 발치의 마을. wood_dress.py 가 부른다: build(P, G, kit, S). 틀 = models/wood_kit.py · world_kit.py
사용자: "커다란 나무 여러개에 집을 짓지 말고, 그냥 바닥에다 집을 짓되, 세계수 짱 커다란걸 하나 숲에 박아놓자 그냥."
세계수(높이 900, 손 표 = world_tree.py)가 남쪽에 서고 그 앞이 마당이다. 서문 길은 아치처럼 솟은 두 뿌리 밑을 지난다. 기능 건물 여섯은 모두 땅에 선다."""
import json
import math
import os

import canyon_town as T
import geo_build as B
import geo_shops as SH
import mire_deep as DP
import mire_town as MT
import world_tree as W
from geo_props import FIRE

B.C.update({"wd0": (134, 106, 76), "wd1": (114, 88, 63), "wd2": (152, 122, 87), "wdD": (86, 66, 50), "wdL": (174, 141, 101), "bk0": (98, 76, 58), "bk1": (80, 61, 47), "rp0": (186, 160, 112), "rp1": (150, 126, 88),
            "hrG": (74, 98, 58), "hrG1": (62, 84, 50), "hrG2": (88, 112, 66), "hrR": (142, 76, 52), "hrR1": (122, 64, 45), "hrR2": (160, 90, 60), "hrY": (166, 124, 66), "hrY1": (144, 106, 57), "hrB": (74, 88, 92), "hrB1": (62, 74, 79), "brass": (186, 148, 80)})
W0, WP = "Wood", "WoodPlanks"
T_WARM = (255, 198, 122)
YAW = {"N": 0, "S": 180, "E": -90, "W": 90}
BROWN = ("wd0", "wd1", "wd2", "wd1")


def curve(pts, n=4):
    """뿌리 틀(models/wood_kit.py 의 sq)과 같은 캣멀롬 곡선"""
    p, out = [pts[0], *pts, pts[-1]], []
    for i in range(1, len(p) - 2):
        for k in range(n):
            t = k / n
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(*p[i - 1:i + 3])))
    return out + [pts[-1]]


def world(P, G, kit):
    """세계수: 틀 열넷을 한자리에 놓고, 줄기와 뿌리에 부딪힘을 맞춘다(아치 뿌리는 땅에 닿은 끝에서 걸어 오를 수 있다)"""
    p, q = W.AT
    P.zone, P.group = "하이우드", "세계수"
    for n in [k for k in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "WorldKit.json"), encoding="utf-8")) if k[0] == "V"]:
        kit(n, p, q, 0, 1, y=W.G0)
    for (a, r), (b, _) in zip(W.TRUNK, W.TRUNK[1:]):
        for yaw in (0, 45):
            P.put("막이", (r * 1.72, b - a, r * 1.72), (G.X(p), W.G0 + (a + b) / 2, G.Z(q)), "bk0", W0, (0, yaw, 0), t=1.0)
    for n in range(len(W.ROOTS)):
        rows = curve([r[:4] for r in W.root(n)])
        for (x0, z0, h0, w0), (x1, z1, h1, w1) in zip(rows[2:], rows[3:]):
            L, w = math.dist((x0, z0, h0), (x1, z1, h1)), (w0 + w1) / 2 * .8
            P.put("막이", (w, w, L + w * .2), (G.X(p) + (x0 + x1) / 2, W.G0 + (h0 + h1) / 2, G.Z(q) + (z0 + z1) / 2), "bk0", W0, (math.degrees(math.asin((h0 - h1) / L)), math.degrees(math.atan2(x1 - x0, z1 - z0)), 0), t=1.0)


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


# ================================================================ 집
DROP = ("집_마루", "마루 도리", "말뚝", "난간", "난간 기둥", "집_디딤")


def shell(P, *a, **k):
    """늪 마을의 널벽 집(mire_town.shell)을 땅에: 말뚝·앞마루는 빼고 막돌 굽 위에 앉힌다. 지붕은 높고 가파르게"""
    n = len(P.rows)
    top = MT.shell(P, *a, **k)
    P.rows[n:] = [r for r in P.rows[n:] if r[1] not in DROP]
    _, _, w, d = a[:4]
    u = -w - 1.6
    for i in range(99):                                                                           # 굽돌: 크기가 다른 막돌을 앞뒤로 두른다
        if u > w + 1.4:
            break
        e = min(w + 1.8, u + (7, 5.2, 8.6, 6)[i % 4])
        for z in (-d - 1.7 - i % 2 * .5, d - 1.6):
            P.box("굽돌", u + .06, e - .06, -3, .15 - i % 3 * .12, z, z + 3.4 + i % 2 * .4, ("rk1", "rk0", "rk2", "rk3")[(i + int(z > 0)) % 4], "Slate")
        u = e
    for x in (-w - 1.7, w - 1.5):
        for i in range(4):
            z = -d + 1.7 + (2 * d - 3.4) * i / 4
            P.box("굽돌", x, x + 3.2 + i % 2 * .3, -3, .1 - i % 2 * .1, z + .05, z + (2 * d - 3.4) / 4 - .05, ("rk2", "rk3", "rk0", "rk1")[i], "Slate")
    for o in a[5]:                                                                                # 문 앞 넓은 디딤돌
        if o[4] == "door":
            P.box("디딤 돌", o[0] - 6, o[0] + 5.4, -3, .55, -d - 6.4, -d - 1.6, "rk2", "Slate")
            P.box("디딤 돌", o[0] - 4, o[0] + 7, -3, .3, -d - 11, -d - 6, "rk1", "Slate")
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


# (집, 이름, 앞이 보는 쪽, 가운데 p, q)
HOUSES = [(guild, "숲 길드", "S", 405, 1528), (inn, "여관", "S", 562, 1532), (smithy, "대장간", "S", 146, 1626), (herb, "약방", "N", 122, 1792), (bank, "금고", "N", 424, 1722), (store, "잡화점", "S", 806, 1562)]
# 등: 길가의 가지등 (p, q, 돌림) · 아치 뿌리에 매단 등 (p, q, 불 높이)
LAMPS = [(72, 1768, 0), (212, 1700, 0), (268, 1640, 180), (372, 1628, 180), (520, 1688, 0), (604, 1636, 180), (716, 1666, 0), (742, 1610, 180), (868, 1660, 0), (462, 1590, 90), (500, 1470, 90)]
HANG = [(330, 1622, 30), (300, 1664, 34), (640, 1640, 30), (664, 1684, 34)]


# 마당 둘레 (틀, p, q, 돌림, 배율)
YARD = [("Log_A", 520, 1606, 20, 1.3), ("Log_A", 366, 1662, 80, 1.2), ("Bush_A", 352, 1590, 0, 1.1), ("Bush_B", 610, 1600, 40, 1.1), ("V_Fern_A", 536, 1670, 0, 1.5), ("V_Fern_A", 392, 1694, 60, 1.4), ("V_Fern_B", 384, 1592, 30, 1.5), ("V_Flower_W", 520, 1584, 0, 1.2),
        ("V_Flower_W", 446, 1586, 50, 1.2), ("V_Flower_B", 580, 1614, 0, 1.2), ("V_Tuft_C", 548, 1618, 10, 1.4), ("V_Tuft_A", 414, 1606, 0, 1.5), ("V_Tuft_B", 560, 1694, 70, 1.4), ("Y_Toadstools", 512, 1712, 20, 1.2), ("Y_Toadstools", 356, 1730, 100, 1.4), ("Y_Toadstools", 596, 1740, 60, 1.5),
        ("Y_Fungi", 548, 1758, 0, 1.4), ("V_Fern_A", 576, 1722, 120, 1.8), ("V_Fern_A", 332, 1760, 200, 1.8), ("V_Fern_B", 300, 1712, 10, 1.6), ("Bush_A", 224, 1660, 70, 1.1), ("V_Tuft_C", 196, 1666, 0, 1.4), ("V_Flower_W", 246, 1690, 30, 1.2), ("Bush_B", 700, 1690, 0, 1.2),
        ("V_Fern_A", 736, 1648, 40, 1.5), ("V_Tuft_B", 690, 1626, 20, 1.4), ("V_Flower_B", 756, 1596, 0, 1.2), ("Log_A", 700, 1590, 130, 1.1), ("Oak_B", 640, 1580, 0, .9), ("Birch_A", 340, 1500, 40, 1), ("Birch_A", 622, 1500, 90, .9), ("Oak_A", 316, 1560, 10, .9), ("Birch_A", 90, 1660, 0, .9), ("Oak_B", 206, 1812, 0, .9), ("Birch_A", 880, 1530, 0, 1)]


def busy(p, q, r=0):
    """마을 · 세계수 자리인가(나무와 풀을 비켜 심는다)"""
    if any(abs(p - x) < 46 + r and abs(q - z) < 42 + r for *_, x, z in HOUSES) or math.dist((p, q), W.AT) < 135 + r or (340 < p < 610 and 1584 < q < 1716):
        return True
    return any(h < 34 and math.dist((p, q), (W.AT[0] + x, W.AT[1] + z)) < w * .6 + r for n in range(len(W.ROOTS)) for x, z, h, w in curve([t[:4] for t in W.root(n)]))


def build(P, G, kit, S):
    world(P, G, kit)
    P.zone, P.group = "하이우드", "마당"
    for i, (p, q, w, d) in enumerate(((452, 1640, 26, 20), (478, 1652, 22, 24), (430, 1654, 20, 16), (500, 1636, 18, 18), (458, 1666, 30, 14), (484, 1626, 24, 12), (438, 1628, 16, 14), (508, 1660, 14, 20), (470, 1684, 20, 12))):      # 넓은 막돌을 깐 마당
        P.box("마당 돌", G.X(p - w / 2), G.X(p + w / 2), W.G0 - 2, W.G0 + .34 + i % 4 * .05, G.Z(q - d / 2), G.Z(q + d / 2), ("rk1", "rk2", "rk0", "rk2", "rk3")[i % 5], "Slate")
    for p, q, yaw in LAMPS:
        kit("V_Bough_Lamp", p, q, yaw, 1.15)
        P.put("등빛", (.3, .3, .3), (G.X(p), W.G0 + 9, G.Z(q)), "amber", "SmoothPlastic", t=1.0, hit=False, light=[*T_WARM, 40, 1.1])
    for p, q, h in HANG:
        kit("V_Hang_Lamp", p, q, p % 90, 1.2, y=W.G0 + h)
        P.box("등 줄", G.X(p) - .14, G.X(p) + .14, W.G0 + h, W.G0 + 58, G.Z(q) - .14, G.Z(q) + .14, "rp1", "Fabric", hit=False)
        P.put("등빛", (.3, .3, .3), (G.X(p), W.G0 + h - 9, G.Z(q)), "amber", "SmoothPlastic", t=1.0, hit=False, light=[*T_WARM, 46, 1.1])
    P.group = "마당 풀"
    for r in YARD:
        kit(*r, -.2)
    for f, n, face, p, q in HOUSES:
        P.group = n
        P.push(G.X(p), W.G0 + .3, G.Z(q), YAW[face])
        f(P)
        P.pop()
    return []
