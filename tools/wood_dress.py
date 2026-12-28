# -*- coding: utf-8 -*-
"""wood_dress.py — 숲 2판의 꾸밈(2026-12-28): 하이우드(wood_town.py) · 쓰러진 나무 · 맥동 · 동굴 도서관(wood_cave.py) · 뿌리 능선 · 나무 배치. green_build.py 가 부른다

전부 손으로 적은 자리 표. 좌표 = 설계도 (p, q). 틀 = ServerStorage.WoodKit(V_*, models/wood_kit.py) · ForestKit(나무) · GreenKit(풀)."""
import math

import fallen_tree as F
import geo_build as B
import wood_cave
import wood_town
from plain_dress import BOULDER, JIT

W0, WP, SL = "Wood", "WoodPlanks", "Slate"
WARM = (255, 198, 122)
YAW = {"N": 0, "S": 180, "E": -90, "W": 90}

# ================================================================ 나무 배치: 한 글자 = 50 스터드 네모(서→동 57칸, 북→남 58줄)
LANDS = """
                   uGvHu.uGuvHu
                   Gu        uG
                   vG        Hv
                   uH        Gu
   HuGvOuKuGuHvGuKuGu        vG    QuPvQuPuPvQuPuQvPuP
   GvKuHvGuO..GuHvuGuH      uHv   uPvQuP   vPuQvPuQuPvQu
   uGuOvGuHu..uKuGvHuGv     G     PuQvPu     u   u PuQvP
   HuGv.  vG..GuOuG.v.  G u...uOuGvPuQvPu     u   u vPuQu
   GuHu      .uGvKuH.uG u    uGuKv.v.uQvP     u   u uQvP
   vKuG   .  GuHuGvu.GuHv. .G u.u    PuQvP.uPuQ     PuQu
  .GuHvu . uGvKuHu ..uGv.u.   .  .KuGv.   .vPu.PvQu. uPvQ
  .uGuKu .uH  #.GuG..vHu.. u.u.uOuG...uGuHu.   .uPu.PuQvP
  .GvHuG . u .  .v..Gu.Gv.. .uGuKvHu...GvKuGu .
  .uKuGu     .  .G..uHvuG. .......KuGuHvGuOuGvKuHu   uGuv
  .Gv  vG u uG u KuGuv.uH. .......GvKuOuGuKu..uGuHv  Gu.v
  .uH  Gu    u GuHu.Gu.vG. .......uHuGvHuGuG..GvKuG  uH.u
  .GvKuHv.GuKuHvGv..Hu.uH. .......vGuKuGvOuH..uGuOu  Gv.v
  .uGvGuO.uHuGvGuG..uGvuG. .GuHvGuyt..t.y.t.yt.uHvG. uH.u
 uGuHu.   .GuHuGvuHuv..Gu.v.uKuyt.y..tl.ty..t.yt.y.  vyt.y
 G##uGvKu .uGvH..uGuGuGv.    ut.t.ytr    .t.y.tl.. t.y.ty
 u##GuHuG .     ..Huu.vuH.uGut.y.t.y    t.yt. .t.yt.ryt.t
 G##uKuGv .  .  #uGG  Guv.vHul  .tr.    y.t. y.t.ytl.t.yt
 v##GuGuH .uG. .#Gvu  uHuG.uGt  y.t.    .t .t.yr.t.y.tyt.
 uGuHuvGu .vuHvu.uHu  Gvu.GuH
 GuHv.uvG uG   vG  uGuHuGuvG
 uGuGvHuv KuvG uG  GvGuv.Gu
 vHuGuvKu uGvH Gu  uGu   . t
 GuGvHuGv .uKv uH  Gvu .    .  .t.y.t.y. t.yt.y.tl.y.ty
 uHvGuKuu .Gvu.vG      .t.y.t          t.  .t.yt.r.t.y
 GuuvGu v .uvGuGu      .y.tl.y.ty.t    y.t .y.t.yt.t.yty
 vGuHvu.v .Guv.uGuHvGuG.Gu.uKvu.t.y    .yt .t.ytl.y.t.y
.uGv         Guv.uGuKvHu.uGuHvGuKt.yty.t.t ..yt.y.tyt.yt
.   v.uGuv.v            uGvKuHuGvuGuHuKuG   uGuOuGvKuGuH
  .GuGu    Gu      .GuG  .GuGuv###u.GvGuHu.uGvGuHvGuGuKu
 .Gu   u     uGuHuvG.uH u .vHuG###G=uGvu###.vuGuKvGuHvGu
.uv     G     GuKu  uG. G .Gu.Gu.v .uGuHv###.. .GuGvu.vG
 Gu   u     vuGuv  u.G.u.GuvGuvG .vKuGvGuH...Gu......GuH
 vH     u   GuG  #uGvHu.      GuGv      GuHu.uKuG  uGvKuH
 uG.uvuGuHuGuvGu  #GuGuHvG u##uGuHuG      v u.l . l u . l
 Gu.GuHvG   uGuG  #uG       .##GuHuGvKu  l. .u. l.u.l. u.
 vuvGu.uv    GuH  #vu       u##vGu##uGv  .u l. .u . . l .
 uGu     uvGuHuG u.Gu       vGuHuGu##v.. u . .l .u.l u .u
 Gvu     Gu GvG#  uGv       GuvuGuG   .u.l. u. . u .l. .
 uGu     uvGuGuGu GuG       u.GuKuHu  .l.  u.l .l . . u
   vuGuvGuGu.uGuGu##uGvHuG. .uH#.uGvHu.. u     u..
  uGuHu      ##uG#vHuGuGvu. .Gv#.GuHuGv .u. l    .. u l .u
         uGu ##GuGuGuKuHuGv ..uG.uGvuKuG u..l    l.u ..l.
         GuH   uHvGuKuGvu.. .. .GuHuGuv l. u.   . l u. .
         uGuHvuGuHuGuv   GuP...PuQvPuP
                        Pu.uP.....vPuQ
                       Q         v..PuP
                       #         u.u.#
                       #         Qv..#Q
                       #         u.P.#u
                       #         P.u..v
                       #         vQ..uP
                       #         u.v..Q
                       Q         Pu...uP
""".strip("\n").split("\n")
CLUMP = {   # (틀, 동, 남, 배율)
    "G": [("Giant_A", -4, 2, 2.0), ("V_Fern_A", 17, -12, 1.3), ("V_Shroom", -16, 18, .9)],
    "H": [("Giant_A", 5, -4, 1.65), ("Bush_A", -17, 14, 1.3), ("V_Fern_B", 18, 15, 1.4)],
    "O": [("Oak_A", 2, -3, 2.1), ("V_Fern_A", -17, 15, 1.2), ("Bush_B", 18, 12, 1.2)],
    "K": [("Oak_B", -3, 4, 2.3), ("V_Fern_A", 16, -15, 1.3), ("V_Tuft_B", -18, -14, 1.4)],
    "P": [("Pine_A", 3, 2, 2.2), ("V_Fern_B", -16, -14, 1.5), ("V_Shroom", 17, 16, .8)],
    "Q": [("Pine_B", -10, -8, 2.4), ("Pine_B", 12, 10, 2.0), ("V_Fern_A", -13, 16, 1.2)],
    "u": [("V_Fern_A", -13, -8, 1.4), ("V_Fern_B", 9, 12, 1.6), ("V_Fern_A", 16, -14, 1.1)],
    "v": [("바위", -6, 6, 1.5), ("V_Fern_A", 14, -10, 1.3), ("V_Tuft_B", -16, -14, 1.4)],
    "r": [("바위", 0, 0, 1.7), ("V_Tuft_A", 18, 10, 1.5)],
    "l": [("Log_A", -8, 5, 1.7), ("V_Shroom", 12, -10, .8), ("V_Tuft_B", 14, 14, 1.4)],
    "t": [("V_Tuft_A", -13, -10, 1.5), ("V_Tuft_C", 10, 13, 1.4), ("V_Flower_W", 14, -9, 1), ("V_Tuft_B", -11, 14, 1.5)],
    "y": [("Birch_A", -6, -5, .8), ("Bush_B", 11, 9, 1), ("V_Tuft_C", 13, -12, 1.3), ("Birch_A", 9, 14, .55)],
}
THIN = ("Giant_A", "Oak_A", "Oak_B", "Pine_A", "Pine_B", "Birch_A")

REST = [("Z_Canopy", 305, 372, 0, 1.2), ("Z_Mat_Set", 305, 372, 10, 1.0), ("Z_Hearth", 305, 398, 0, 1.1), ("Z_Bedroll", 281, 370, 0), ("Z_Bedroll", 330, 374, 12), ("Z_Pack_Pile", 288, 402, 20, 1), ("Z_Waystone", 344, 398, 0, 1),
        ("V_Bough_Lamp", 352, 416, 40, 1.1), ("V_Bough_Lamp", 270, 356, 200, 1.1), ("Log_A", 324, 410, 70, 1)]
# 가지 무덤: 쓰러진 나무에서 떨어져 나온 가지들. 잎이 다 졌다 (틀, p, q, 돌림, 배율, 더한 높이)
GRAVE = [("V_Root_A", 2130, 2130, 24, 1.5, -4), ("V_Root_B", 2290, 2010, 100, 1.7, -3), ("V_Root_A", 2420, 2120, 150, 1.7, -4), ("V_Root_C", 2370, 2200, 60, 1.6, -2), ("V_Root_A", 2640, 2030, 70, 1.6, -4), ("V_Root_B", 2700, 2300, 30, 1.8, -3),
         ("V_Root_A", 2410, 2370, 5, 1.8, -4), ("V_Root_B", 2120, 2380, 130, 1.6, -3), ("V_Root_C", 2590, 2360, 100, 1.8, -2), ("V_Root_A", 2240, 2376, 160, 1.3, -4), ("V_Root_C", 2050, 2260, 20, 1.6, -2), ("V_Root_B", 2560, 1960, 10, 1.4, -3)]
# 이끼 못과 뿌리골의 큰 버섯·썩은 통나무
WET = [("Y_Toadstools", 1200, 2050, 20, 1.6), ("Y_Toadstools", 1430, 2130, 140, 1.3), ("Y_Toadstools", 1390, 1980, 80, 1.1), ("Y_Log_A", 1230, 2160, 30, 1.6), ("Y_Log_A", 1410, 2030, 100, 1.3), ("Y_Fungi", 1192, 1990, 40, 1.4), ("Y_Fungi", 1446, 2184, 250, 1.4),
       ("Y_Toadstools", 1030, 1190, 0, 1.4), ("Y_Toadstools", 1130, 1080, 200, 1.2), ("Y_Toadstools", 880, 980, 60, 1.5), ("Y_Log_A", 1090, 1300, 60, 1.5), ("Y_Fungi", 1030, 1380, 10, 1.3), ("Y_Toadstools", 1120, 1880, 90, 1.5), ("Y_Log_A", 1080, 1980, 140, 1.4),
       ("Y_Toadstools", 1500, 2230, 30, 1.2), ("Y_Fungi", 1700, 2130, 100, 1.5), ("Y_Toadstools", 1960, 1960, 10, 1.4), ("Y_Toadstools", 620, 760, 40, 1.4), ("Y_Log_A", 380, 820, 70, 1.5), ("Y_Toadstools", 2020, 330, 0, 1.2), ("Y_Log_A", 2620, 560, 20, 1.5)]


def ramp(P, G, ax, f, a, b, lo, hi, w=14.0, tone=("wd0", "wd1", "wd2", "bk0"), foot=None):
    """부러진 속살을 디뎌 오르는 길: 어긋난 넓은 나무 턱. ax = 가는 쪽(p/q), f = 가운데 줄, foot(진행, x, z) = 받침이 닿는 높이"""
    s, L, n = (1 if b > a else -1), abs(b - a), round(abs(hi - lo) / 1.25)

    def box(nm, u0, u1, v0, v1, y0, y1, c, m, **k):
        u0, u1 = sorted((u0, u1))
        P.box(nm, *((G.X(u0), G.X(u1), y0, y1, G.Z(v0), G.Z(v1)) if ax == "p" else (G.X(v0), G.X(v1), y0, y1, G.Z(u0), G.Z(u1))), c, m, **k)
    for i in range(n):
        y = lo + (hi - lo) * (i + 1) / n
        u0, u1 = a + s * L * i / n, a + s * L * (i + 1.7) / n
        cut = (-.12, .2, .04, -.26, .3)[i % 5] * w
        for k, (v0, v1) in enumerate(((-w / 2 - i * 3 % 4 * .4, cut), (cut, w / 2 + i * 5 % 4 * .4))):
            box("속살 턱", u0 - s * (.4 + (i + k) % 3 * .5), u1, f + v0 + .04, f + v1 - .04, y - 2.6 - (i + k) % 2 * .5, y - .04 * ((i + k) % 3), tone[(i * 3 + k) % 4], W0)
    for i in range(1, int(L // 17)):
        u = a + s * 17 * i
        y = lo + (hi - lo) * abs(u - a) / L - 1.8
        for k in (-1, 1):
            v = f + k * (w / 2 - 2.2)
            g = foot(*((u, v) if ax == "p" else (v, u)))
            if y - g > 1.5:
                r = 1.6 + (i + k) % 3 * .3
                box("속살 기둥", u - r, u + r, v - r, v + r, g - 1, y, ("bk0", "bk1", "wdD")[(i + k) % 3], W0)


# ================================================================ 쓰러진 나무
LOG = dict(q=1255, y=-6, segs=[("A", 1653, 0), ("Hole", 1809, 0), ("B", 1965, 180), ("Gate", 2121, 180), ("Top", 2277, 0), ("A", 2433, 180)], end=2511)
OPEN = {"Hole": (7,), "Gate": (3, 5), "Top": (0,)}
# 몸통 속 칸막이: 무너진 속살 덩이가 길을 꺾는다 (어디서, 어디까지, 북쪽 끝, 남쪽 끝, 높이) — 몸통 가운데에서 잰 거리
INNER = [(1604, 1622, -40, 4, 34), (1622, 1630, -44, -6, 22), (1676, 1692, -6, 42, 40), (1692, 1704, 6, 46, 26), (1748, 1764, -46, 2, 38), (1740, 1748, -44, -10, 20), (1850, 1868, -8, 14, 30), (1868, 1876, -4, 40, 18),
         (1990, 2006, -48, -4, 36), (2006, 2016, -44, -12, 24), (2196, 2212, -48, -6, 42), (2212, 2222, -44, -14, 26), (2330, 2348, -4, 46, 40), (2348, 2358, 4, 44, 28), (2404, 2420, -48, 0, 34)]


def fallen(P, S, G, kit):
    X, Z, q0, y0 = G.X, G.Z, LOG["q"], LOG["y"]
    P.zone, P.group = "쓰러진 나무", "몸통"
    for n in ("Trunk_A", "Trunk_B", "Trunk_C", "Trunk_D", "Soil", "Limb_A", "Limb_B", "Limb_C", "Crown", "Green"):
        kit("V_Fw_" + n, *F.AT, 0, y=y0)
    for rows in F.LIMBS + F.CROWN:                                                               # 가지의 부딪힘
        for (p0, v0, h0, w0), (p1, v1, h1, w1) in zip(rows, rows[1:]):
            d, w = math.dist((p0, v0, h0), (p1, v1, h1)), (w0 + w1) / 2 * .8
            P.put("막이", (w, w, d + w * .2), (X((p0 + p1) / 2), y0 + (h0 + h1) / 2, Z(q0 + (v0 + v1) / 2)), "bk0", W0, (math.degrees(math.asin((h0 - h1) / d)), math.degrees(math.atan2(p1 - p0, v1 - v0)), 0), t=1.0)
    side = 2 * 75 * math.tan(math.pi / 8)

    def shell(p0, p1, k):
        t = math.radians(45 * k)
        P.put("막이", (p1 - p0, 14, side - .6), (X((p0 + p1) / 2), y0 + 75 + math.cos(t) * 68.4, Z(q0) - math.sin(t) * 68.4), "bk0", W0, (-45 * k, 0, 0), t=1.0)
    for name, c, yaw in LOG["segs"]:
        kit("V_Fw_In_" + name, c, q0, yaw, y=y0)
        for k in range(8):
            real = k if yaw == 0 else -k % 8                                                   # 반 바퀴 돌리면 남북이 바뀐다
            if k in OPEN.get(name, ()):
                a, b = (-.26, .2) if yaw == 0 else (-.2, .26)
                shell(c - 78, c + a * 156, real)
                shell(c + b * 156, c + 78, real)
            else:
                shell(c - 78, c + 78, real)
    for k in range(8):
        shell(1514, 1576, k)
    for k in (3, 4, 5):
        shell(2511, 2590, k)
    P.group = "몸통 속"
    wide = lambda h: 26 + h if h < 34 else 60.0                                                # noqa: E731  (바닥에서 h 높이의 안쪽 반 폭)
    fl = y0 + 13.6
    for i, (a, b, c, d, h) in enumerate(INNER):                                                  # 칸막이: 세로결 널 덩이, 위가 들쭉날쭉
        n = max(2, round((d - c) / 9))
        for j in range(n):
            u, v = c + (d - c) * j / n, c + (d - c) * (j + 1) / n
            m = max(abs(u), abs(v))
            lo = fl - 3 + max(0, m - 26)
            top = fl + h * (.72, 1, .86, .64, .94, .78)[(i * 2 + j) % 6]
            if top - lo > 3:
                P.box("속살 벽", X(a + (j + i) % 3), X(b - (j * 2 + i) % 3), lo, top, Z(q0 + u) + .05, Z(q0 + v) - .05, ("wd0", "wd1", "wd2", "bk0", "wd1")[(i + j * 2) % 5], W0)
    ramp(P, G, "p", q0 + 15, 1896, 2300, fl, y0 + 150.4, 14, foot=lambda p, q: fl)
    for i, (a, b, u, v) in enumerate(((2232, 2262, -31, 5), (2262, 2290, -31, 5), (2290, 2314, -31, 5))):          # 구멍 옆으로 놓은 껍질 다리
        for j in range(3):
            w = (v - u) / 3
            P.box("껍질 다리", X(a), X(b), y0 + 146.4, y0 + 150 + .1 * ((i + j) % 3), Z(q0 + u + w * j) + .05, Z(q0 + u + w * (j + 1)) - .05, ("bk0", "bk1", "wdD")[(i + j) % 3], W0)
    for a, b, k in ((2230, 2316, 5.6), (2230, 2316, 23.6)):                                      # 오름 옆 난간
        wood_town.rail(P, "p", Z(q0 + k), X(a + (16 if k > 9 else 0)), X(b - 6), y0 + 150)
    P.group = "몸통 속 물건"
    for n, p, v, yaw, s, dy in (("Y_Toadstools", 1660, -16, 20, .9, 0), ("Y_Fungi", 1716, 20, 200, 1, 0), ("Y_Toadstools", 1800, -14, 90, 1.2, 0), ("V_Fern_A", 1820, 10, 0, 1.6, 0), ("V_Fern_A", 1796, 14, 50, 1.4, 0), ("V_Fern_B", 1812, -4, 90, 1.8, 0), ("V_Fern_A", 1838, -14, 120, 1.5, 0),
                                ("Y_Toadstools", 1950, -18, 0, 1, 0), ("Y_Fungi", 2040, -18, 300, 1, 0), ("Y_Toadstools", 2250, -18, 40, 1.1, 0), ("Y_Fungi", 2290, 14, 120, 1.2, 0), ("Y_Toadstools", 2380, 16, 80, 1.2, 0), ("Y_Log_A", 2460, -4, 80, 1, 0), ("Y_Toadstools", 2486, 14, 10, 1.3, 0)):
        kit(n, p, q0 + v, yaw, s, y=fl + dy)
    for i, (p, v, h) in enumerate(((1580, 0, 40), (1650, 10, 40), (1720, -8, 42), (1900, -14, 40), (1980, 10, 38), (2060, -10, 40), (2180, -12, 40), (2260, -14, 42), (2370, 0, 40), (2450, 6, 38))):
        kit("V_Hang_Lamp", p, q0 + v, i * 40, 1.1, y=fl + h - 18)
        P.box("등 줄", X(p) - .12, X(p) + .12, fl + h - 18, y0 + 137, Z(q0 + v) - .12, Z(q0 + v) + .12, "rp1", "Fabric", hit=False)
        P.put("등빛", (.3, .3, .3), (X(p), fl + h - 26, Z(q0 + v)), "amber", "SmoothPlastic", t=1.0, hit=False, light=[*WARM, 46, 1])
    for i, (p, v) in enumerate(((1600, -20), (1700, 22), (1780, 0), (1930, -24), (2030, 26), (2090, -20), (2170, 22), (2330, -24), (2400, 20), (2480, 0))):
        kit("V_Ceil_Root_" + "AB"[i % 2], p, q0 + v, i * 70, 1.7, y=y0 + 136 - max(0, abs(v) - 24))
    P.group = "몸통 등"
    top = y0 + 150
    for n, p, v, yaw, s in (("Birch_A", 1620, -12, 0, .9), ("Birch_A", 1640, 14, 80, .7), ("Oak_B", 1716, -14, 30, 1.1), ("Bush_A", 1740, 12, 0, 1), ("V_Fern_A", 1690, 10, 40, 1.5), ("V_Fern_A", 1770, -14, 90, 1.6), ("Birch_A", 1880, 16, 20, 1), ("V_Fern_B", 1860, -10, 0, 1.8), ("Bush_B", 1910, -18, 50, 1.1),
                            ("Oak_A", 1990, -16, 100, 1), ("V_Fern_A", 2010, 12, 10, 1.6), ("Birch_A", 2090, 16, 40, .9), ("V_Fern_A", 2070, -14, 200, 1.5), ("Bush_A", 2150, -16, 90, 1), ("V_Shroom", 2130, 16, 0, 1.3), ("V_Fern_A", 2190, 14, 0, 1.6), ("Birch_A", 2350, -18, 10, 1.1), ("Bush_B", 2372, 14, 30, 1.2), ("V_Fern_A", 2400, -12, 60, 1.7),
                            ("Birch_A", 2450, 18, 90, .8), ("V_Bough_Lamp", 2486, -14, 200, 1.2), ("V_Bough_Lamp", 2322, 26, 0, 1.2), ("V_Bough_Lamp", 1560, -16, 0, 1.2), ("Log_A", 2492, 8, 0, 1.2), ("Log_A", 1566, 14, 100, 1.1)):
        kit(n, p, q0 + v, yaw, s, y=top - .6 if n[0] != "V" or n == "V_Bough_Lamp" else top - .2)
        if n == "V_Bough_Lamp":
            P.put("등빛", (.3, .3, .3), (X(p), top + 8, Z(q0 + v)), "amber", "SmoothPlastic", t=1.0, hit=False, light=[*WARM, 40, 1])
    P.group = "몸통 어귀"
    for i, (a, b, c, d, y) in enumerate(((2094, 2126, 1300, 1312, 6.9), (2120, 2150, 1304, 1318, 6.5), (2098, 2122, 1196, 1211, 6.9), (2118, 2148, 1190, 1206, 6.5), (1484, 1514, 1238, 1262, 6.6), (1498, 1520, 1246, 1276, 7.2))):
        P.box("껍질 디딤", X(a), X(b), y - 3, y, Z(c), Z(d), ("bk0", "bk1", "wdD")[i % 3], W0)
    for p, q in ((2086, 1326), (2164, 1326), (2086, 1184), (2164, 1184), (1476, 1228), (1474, 1284)):
        kit("V_Bough_Lamp", p, q, 0, 1.3)
        P.put("등빛", (.3, .3, .3), (X(p), S.at(X(p), Z(q)) + 9, Z(q)), "amber", "SmoothPlastic", t=1.0, hit=False, light=[*WARM, 40, 1])


# ================================================================ 맥동
def pulse(P, S, G, kit):
    """뿌리 구덩이와 그 밑의 방. 뚜껑은 뿌리와 흙이고 가운데가 뚫려 하늘이 보인다. 우두머리 자리는 비워 둔다"""
    X, Z = G.X, G.Z
    a, b, c, d = G.D["hole"][0]
    lo, hi = -38.0, 10.0
    P.zone, P.group = "맥동", "지하 방"
    for i, (p, n) in enumerate(((a - 4, 40), (a + 36, 46), (a + 82, 38), (a + 120, 44), (a + 164, 42), (a + 206, 38))):
        for j, (q, m) in enumerate(((c - 4, 44), (c + 40, 38), (c + 78, 50), (c + 128, 46))):
            P.box("굴 바닥", X(p) + .05, X(p + n) - .05, lo - 4, lo + ((i * 3 + j * 5) % 4) * .06, Z(q) + .05, Z(q + m) - .05, ("dirtD", "bed", "dirt", "bedD")[(i + j * 2) % 4], SL)
    WALL = [(0, 22, 0, 1), (22, 51, 3, .8), (51, 70, 1.2, 1), (70, 104, 4.4, .55), (104, 129, 0, 1), (129, 150, 2.6, .9), (150, 188, 5, .42), (188, 214, 1, 1), (214, 252, 3.4, .7)]
    for k, (ax, f, s, u0, u1) in enumerate((("p", c, 1, a, b), ("p", d, -1, a, b), ("q", a, 1, c, d), ("q", b, -1, c, d))):
        for i, (e, g, o, h) in enumerate(WALL):
            e, g = u0 + e, min(u1, u0 + g)
            if g - e < 3:
                break
            for t0, t1, z, c0 in ((lo - 2, lo + 46 * h, o, "rk"), (lo + 46 * h - .5, hi - 3.6, o * .3 - .8, "dirt")):
                if t1 - t0 < 2:
                    continue
                r = sorted((f - s * 9, f + s * z))
                P.box("굴 벽", *((X(e), X(g), t0, t1, Z(r[0]), Z(r[1])) if ax == "p" else (X(r[0]), X(r[1]), t0, t1, Z(e), Z(g))), ("rk3", "rk0", "rkW")[(i + k) % 3] if c0 == "rk" else ("dirtD", "dirt")[(i + k) % 2], SL)
    P.group = "뿌리 지붕"
    for i, (p0, p1, q0, q1, y, e) in enumerate(((a - 2, 1150, 168, d + 2, 10, -2), (1150, 1236, 172, d + 2, 9.8, -3), (1236, b + 2, 166, d + 2, 10.1, -1.6), (a - 2, 1098, c - 2, 168, 10.05, -2.4), (1098, 1180, c - 2, 98, 9.9, -1.8), (1180, b + 2, c - 2, 100, 10.1, -2.6), (1290, b + 2, 100, 166, 9.85, -2))):
        P.box("구덩이 바닥", X(p0), X(p1), e + 4, y, Z(q0), Z(q1), ("dirt", "dirtD", "bed")[i % 3], SL)
        P.box("뿌리 층", X(p0) + .3, X(p1) - .3, e, e + 4, Z(q0) + .3, Z(q1) - .3, ("bk0", "bk1")[i % 2], W0)
    ramp(P, G, "p", 107, 1100, 1232, hi, lo, 14, tone=("bk0", "wdD", "bk1", "wdD"), foot=lambda p, q: lo)
    P.group = "뿌리"
    for n, p, q, yaw, s, y in (("Root_Dive_V", 1290, 134, 90, 1.1, 8), ("Root_Dive", 1262, 170, 0, 1.0, 9), ("Root_Dive_V", 1206, 174, 8, 1.3, 9), ("Root_Dive", 1140, 170, -12, 1.1, 9), ("Root_Dive_V", 1264, 98, 180, 1.2, 9), ("Root_Dive", 1210, 98, 172, .9, 9),
                               ("Root_Dive_V", 1098, 152, -90, .95, 9)):
        kit("V_" + n, p, q, yaw, s, y=y)
    for n, p, q, yaw, s in (("Root_V", 1044, 180, 90, 1.1), ("Root_A", 1050, 110, 60, 1), ("Root_V", 1350, 200, 80, 1.1), ("Root_A", 1360, 110, 110, 1), ("Root_V", 1210, 276, 10, .9), ("Root_A", 1290, 274, -10, .8), ("Root_B", 1110, 274, 8, 1), ("Root_V", 1160, 72, 0, .6), ("Root_B", 1260, 72, 0, .8)):
        kit("V_" + n, p, q, yaw, s, -3)
    for n, p, q, yaw, s in (("Root_B", 1096, 200, 80, 1), ("Root_V", 1300, 210, 100, .8), ("Root_C", 1120, 238, 0, 1.1), ("Root_V", 1230, 242, 0, .7), ("Root_B", 1302, 120, 90, .9), ("Root_C", 1270, 90, 0, 1.2)):
        kit("V_" + n, p, q, yaw, s, y=lo - 2)
    for i, (p, q) in enumerate(((1100, 190), (1130, 215), (1165, 238), (1240, 236), (1280, 200), (1300, 236), (1092, 236), (1306, 180))):
        kit("V_Ceil_Root_" + "AB"[i % 2], p, q, i * 55, 1.2, y=-2)
    kit("V_Pulse_Heart", 1198, 210, 0, .82, y=-1)
    for p, q, y, r, k in ((1198, 210, -26, 60, 2.8), (1110, 200, -24, 54, 2.2), (1290, 210, -24, 54, 2.2), (1290, 130, -14, 54, 2), (1200, 112, -6, 54, 1.8), (1050, 180, 22, 46, .8), (1350, 200, 22, 46, .8)):
        P.put("맥 빛", (.3, .3, .3), (X(p), y, Z(q)), "amber", "SmoothPlastic", t=1.0, hit=False, light=[120, 236, 190, r, k])


# ================================================================ 능선·다리·나무
def ridges(P, S, G, kit):
    """뿌리 능선: 바위 덩이 위로 큰 뿌리가 넘어간다"""
    rows = [r for r in P.rows if r[1] in ("바위", "바위 이끼")]
    lo, hi, _ = B.world_boxes(rows)

    def top(p, q):
        x, z = G.X(p), G.Z(q)
        h = hi[(lo[:, 0] < x) & (hi[:, 0] > x) & (lo[:, 2] < z) & (hi[:, 2] > z), 1]
        return float(h.max()) if len(h) else None
    P.zone, P.group = "뿌리 능선", "뿌리"
    for n, (a, b, c, d, h) in enumerate(G.D["rock"]):
        we = b - a > d - c
        L, W, m = (b - a, d - c, (c + d) / 2) if we else (d - c, b - a, (a + b) / 2)
        for i, u in enumerate((.3, .72) if L > 150 else (.5,)):                                  # 등을 타고 눕는 뿌리
            t = (a + L * u, m + (-1) ** (i + n) * W * .12) if we else (m + (-1) ** (i + n) * W * .12, c + L * u)
            y = [top(*((t[0] + e, t[1]) if we else (t[0], t[1] + e))) for e in (-30, 0, 30)]
            y = [v for v in y if v]
            if y:
                kit("V_Root_" + "AB"[(n + i) % 2], *t, (0 if we else 90) + (n * 37 + i * 50) % 24 - 12, .9 + n % 3 * .1, y=min(y) - 5)
        for s, k in ((-1, (n * 2) % 3), (1, (n * 2 + 1) % 3)):                                   # 양 끝에서 땅으로 내리꽂히는 뿌리
            if k == 2:
                continue
            e = 14
            t = ((a + e if s < 0 else b - e), m) if we else (m, (c + e if s < 0 else d - e))
            y = top(*t)
            g = S.at(G.X(t[0] + s * (e + 40) * we), G.Z(t[1] + s * (e + 40) * (not we)))
            if y is None or g is None:
                continue
            kit("V_Root_Dive", *t, (90 if s < 0 else -90) if we else (0 if s < 0 else 180), max(1, (y - g) / 34), y=y - 4)
        for i, u in enumerate((.12, .5, .88)):                                                   # 옆구리로 드리운 덩굴
            e = 1 if (i + n) % 2 else -1
            for v in range(0, 60):                                                                # 진짜 바위 면까지 들어간다
                w = (c if e > 0 else d) + e * v * .5 if we else (a if e > 0 else b) + e * v * .5
                t = (a + L * u, w) if we else (w, c + L * u)
                y = top(*t)
                if y:
                    break
            if y and y - (S.at(G.X(t[0]), G.Z(t[1])) or 99) > 30:
                kit("V_Vine_A", *t, (0 if (i + n) % 2 else 180) if we else (90 if (i + n) % 2 else -90), 1.6, y=y - .4)


def bridges(P, S, G, kit):
    P.zone, P.group = "숲", "다리"
    for n, (_, a, b, c, d, y) in enumerate(G.D["decks"]):
        k = 4 if n else 5
        w = (d - c - 4) / k
        for i in range(k):                                                                       # 통나무를 반으로 켜서 나란히
            q = c + 2 + w * i
            P.box("통나무 상판", G.X(a - 3), G.X(b + 3), y - 3.4, y + .1 + .07 * (i * 2 % 3), G.Z(q) + .15, G.Z(q + w) - .15, ("bk0", "wdD", "bk1", "wd1", "wdD")[(i + n) % 5], W0)
        for p in (a + 14, b - 14):
            P.box("통나무 귀틀", G.X(p) - 2.4, G.X(p) + 2.4, y - 6.4, y - 3.3, G.Z(c - 1), G.Z(d + 1), "bk1", W0)
            for q in (c + 4, d - 4):
                P.box("다리 기둥", G.X(p) - 2, G.X(p) + 2, -4, y - 6.3, G.Z(q) - 2, G.Z(q) + 2, "bk0", W0)
        for q in (c + .8, d - .8):
            wood_town.rail(P, "p", G.Z(q), G.X(a - 2), G.X(b + 2), y)


def plant(P, S, G, kit):
    P.zone = "숲"
    X, Z = G.X, G.Z
    at = lambda p, q: S.at(X(p), Z(q))                                                           # noqa: E731
    busy = [(u - w / 2 - 6, u + w / 2 + 6, v - d / 2 - 6, v + d / 2 + 6) for _, u, v, w, d, _ in G.D["fights"]] + [G.D["rest"], (1390, 2690, 1166, 1344), (1380, 1530, 1050, 1470), (1970, 2070, 1450, 1570), (2620, 2800, 1030, 1300), (2390, 2490, 1000, 1166), (1230, 1710, 2470, 2910), (1000, 1400, 50, 310)]

    def free(p, q, r, flat):
        h = [at(p + a * r, q + b * r) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7))]
        if None in h or max(h) - min(h) > flat or any(G.ins(s[1:5], p, q) for s in G.D["ups"]) or any(b[0] - r < p < b[1] + r and b[2] - r < q < b[3] + r for b in G.D["rock"]) or any(G.ins(b, p, q) for b in busy):
            return False
        return not any(S.kind[int((X(p + a * r) - G.Land.X0) // 5), int((Z(q + b * r) - G.Land.Z0) // 5)] in (1, 4, 5) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)))
    way = lambda p, q, r: any(S.kind[int((X(p + a * r) - G.Land.X0) // 5), int((Z(q + b * r) - G.Land.Z0) // 5)] in (1, 4, 5) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7)))        # noqa: E731
    big = []
    for j, row in enumerate(LANDS):
        for i, k in enumerate(row):
            for m, (name, dp, dq, s) in enumerate(CLUMP.get(k, ())):
                n = i * 7 + j * 11 + m * 5
                dp, dq = -dp if n % 4 in (1, 3) else dp, -dq if n % 4 > 1 else dq
                p, q = 50 * i + 25 + dp + JIT[n % 9][0] * 16, 50 * j + 25 + dq + JIT[n % 9][1] * 16
                tree = name in THIN
                P.group = "나무" if tree else "풀숲"
                if wood_town.busy(p, q, 12 if tree else 3) or (tree and s > 1.2 and math.dist((p, q), wood_town.W.AT) < 250):    # 세계수 발치는 낮은 것만
                    continue
                if not free(p, q, 12 if tree else 9 if name == "바위" else 5, .9) or any(math.dist((p, q), t[:2]) < (34 if tree and s > 1 and t[2] > 1 else 9) for t in big):
                    continue
                if name == "Giant_A" and (way(p, q, 13 * s) or way(p, q, 20)):                      # 밑동이 굵다: 길에서 그만큼 떨어뜨린다
                    continue
                if name == "바위":
                    g = at(p, q)
                    for e, (x0, x1, z0, z1, h, cap) in enumerate(BOULDER[n % 4]):
                        r = (X(p) + x0 * s, X(p) + x1 * s, Z(q) + z0 * s, Z(q) + z1 * s)
                        P.box("숲 바위", r[0], r[1], g - 3, g + h * s - (.9 if cap else 0), r[2], r[3], ("rk0", "rk1", "rk3", "rk2")[(n + e) % 4], SL)
                        if cap:
                            P.box("숲 바위 풀", r[0] - .3, r[1] + .3, g + h * s - .9, g + h * s, r[2] - .3, r[3] + .3, ("moss", "mossL", "mossD")[(n + e) % 3], "Grass")
                    continue
                if tree:
                    big.append((p, q, s))
                kit(name, p, q, n * 67 % 360, s * (.94, 1.06, 1.0, 1.12)[n % 4], -.4 if tree else -.1)


def build(P, S, G, views, spots):
    X, Z, bad = G.X, G.Z, []

    def kit(n, p, q, yaw=0, s=1, dy=0.0, y=None):
        g = S.at(X(p), Z(q)) if y is None else y
        if g is None:
            return bad.append("바다 위 물건 %s (%d, %d)" % (n, p, q))
        if n[0] == "Z":
            import canyon_town as T
            P.push(X(p), g + dy, Z(q))
            T.jars(P, (n, 0, 0, yaw, s))
            return P.pop()
        P.kit(n, X(p), round(g + dy, 3), Z(q), yaw, s)
        P.kits[-1] += [False, P.group]
    bad += wood_town.build(P, G, kit, S)
    fallen(P, S, G, kit)
    pulse(P, S, G, kit)
    under = wood_cave.build(P, S, G, kit)
    ridges(P, S, G, kit)
    bridges(P, S, G, kit)
    plant(P, S, G, kit)
    P.zone = "숲"
    for group, rows in (("휴식처", REST), ("가지 무덤", GRAVE), ("버섯", WET)):
        P.group = group
        for r in rows:
            kit(*r)
    P.put("등빛", (.3, .3, .3), (X(305), 66, Z(398)), "amber", "SmoothPlastic", t=1.0, hit=False, light=[*WARM, 40, 1])
    for n, p, q, y, yaw in (("서문", 40, 1790, None, -90), ("하이우드", 474, 1604, None, 180), ("휴식처", 326, 420, None, 0), ("맥동", 1200, 352, None, 0), ("빈터", 1500, 1396, None, -90), ("솔르헨 도서관", 1520, 2440, None, 180), ("동쪽 포구", 2810, 2200, None, 90)):
        spots.append(dict(zone="숲", name=n, tag="TeleportSpot", at=[X(p), (S.at(X(p), Z(q)) if y is None else y) + 3.2, Z(q)], yaw=yaw, attributes=dict(SpotName=n, Region="숲")))
    for i, v in enumerate(VIEWS):
        p, q, r, s, ty, *y = v
        views.append(("숲 %d" % (i + 1), X(p), Z(q), y[0] if y else S.at(X(p), Z(q)), X(r), Z(s), ty, True))
    for n, a, b in under:
        views.append((n, X(a[0]), Z(a[1]), a[2] - 4.5, X(b[0]), Z(b[1]), b[2], False))
    return bad


VIEWS = [(30, 1800, 470, 1900, 300), (250, 1668, 470, 1720, 60), (474, 1596, 470, 1900, 200), (560, 1700, 420, 1540, 40), (420, 1650, 146, 1630, 40), (700, 1650, 806, 1550, 40), (240, 1700, 122, 1792, 34), (780, 1980, 470, 1880, 160), (474, 1610, 424, 1722, 34),
         (1400, 1256, 1700, 1256, 60), (1600, 1270, 1760, 1250, 20, 7.6), (1900, 1250, 2100, 1262, 40, 7.6), (2125, 1420, 2121, 1255, 40), (2330, 1250, 1700, 1250, 150, 144), (1200, 356, 1200, 180, 14), (1110, 107, 1240, 150, -10, 10), (1290, 236, 1150, 170, -24, -38), (1100, 1600, 1240, 1860, 40), (480, 900, 480, 700, 60),
         (420, 420, 305, 372, 62), (2380, 640, 2380, 380, 90), (2160, 1480, 1700, 1500, 40), (2500, 2220, 2240, 2200, 40), (1320, 2140, 1300, 2000, 20), (1550, 2420, 1520, 2560, 60), (1000, 640, 1250, 520, 30)]
