# -*- coding: utf-8 -*-
"""room_kit.py — 지역마다 다른 집 안 물건(2026-12-29 사용자: "건물별로 인테리어를 다 다르게 해줘. 지금은 지역이 다른데 건물 안에 조명도 똑같고, 인테리어 배치, 소품도 똑같아")
  blender -b -P models/room_kit.py · -- look <W|M|N|S|T|J> <폴더>
W 숲 = 통나무·그루터기·빛버섯 · M 늪 = 배·그물·반딧불 병 · N 광산 = 쇠관·톱니·갓등 · S 사막 = 흙벽감·양탄자·뚫은 놋등 · T 성역 = 흰 돌·촛대·새긴 판 · J 절화 = 흙 가마·쇠창살.
원점 = 바닥 가운데, 앞 = -y, 벽에 붙는 것은 등이 y = 0 이고 앞으로 나온다. 등(Lamp)의 원점 = 천장에 닿는 고리, 벽등(Wall)의 원점 = 벽에 닿는 자리."""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "tools")]
import mine_kit as A  # noqa: E402
import pit_kit as P  # noqa: E402
from mine_kit import AT, C, PI, RX, RY, RZ, V, slab  # noqa: E402
from peak_kit import I4, lathe_at as lathe  # noqa: E402
from pit_kit import bx  # noqa: E402

A.SKIN.update({
    "Bark": ((92, 70, 52), "Wood"), "BarkD": ((68, 52, 40), "Wood"), "Cut": ((186, 150, 104), "Wood"), "CutD": ((150, 116, 78), "Wood"), "Moss": ((92, 122, 62), "Grass"), "MossL": ((124, 150, 76), "Grass"), "Cap": ((172, 78, 56), "SmoothPlastic"), "CapW": ((224, 208, 176), "SmoothPlastic"), "Shr": ((136, 236, 196), "Neon"), "ShrB": ((112, 176, 224), "Neon"), "LeafF": ((104, 136, 70), "Fabric"), "LeafD": ((74, 102, 58), "Fabric"),
    "Drift": ((142, 132, 116), "Wood"), "DriftD": ((104, 98, 88), "Wood"), "Boat": ((88, 106, 98), "WoodPlanks"), "BoatD": ((66, 78, 72), "WoodPlanks"), "Net": ((150, 142, 116), "Fabric"), "Float": ((196, 112, 66), "SmoothPlastic"), "Reed": ((168, 154, 98), "Fabric"), "ReedD": ((130, 120, 78), "Fabric"), "Fly": ((206, 240, 112), "Neon"), "Gl": ((116, 158, 132), "Glass"), "GlP": ((146, 110, 160), "Glass"), "Mud": ((112, 92, 70), "Slate"), "Brew": ((132, 214, 96), "Neon"),
    "Stl": ((104, 108, 112), "Metal"), "StlD": ((70, 74, 78), "Metal"), "Rst": ((136, 82, 56), "CorrodedMetal"), "Haz": ((214, 170, 62), "Metal"), "Cop": ((184, 112, 74), "Metal"), "Bulb": ((255, 226, 160), "Neon"), "Ore": ((92, 150, 172), "Slate"), "OreY": ((196, 160, 84), "Slate"), "Wht2": ((226, 222, 208), "SmoothPlastic"), "Canv": ((122, 112, 88), "Fabric"),
    "Clay": ((196, 142, 100), "Sandstone"), "ClayD": ((160, 108, 76), "Sandstone"), "ClayL": ((222, 182, 136), "Sandstone"), "TilB": ((54, 116, 130), "SmoothPlastic"), "TilW": ((228, 218, 194), "SmoothPlastic"), "Rug1": ((150, 48, 44), "Fabric"), "Rug2": ((38, 62, 96), "Fabric"), "Rug3": ((214, 168, 92), "Fabric"), "Prp": ((112, 62, 100), "Fabric"), "Bra": ((206, 160, 78), "Metal"), "BraD": ((150, 110, 54), "Metal"), "Emb": ((255, 158, 74), "Neon"),
    "Mar": ((214, 212, 204), "Marble"), "MarD": ((174, 174, 170), "Limestone"), "MarL": ((232, 230, 222), "Marble"), "Sil": ((172, 178, 186), "Metal"), "Wax": ((238, 230, 208), "SmoothPlastic"), "Fl": ((255, 238, 206), "Neon"), "Rune": ((150, 206, 240), "Neon"), "Blu": ((74, 98, 142), "Fabric"), "BluL": ((206, 214, 226), "Fabric"), "Parch": ((222, 206, 166), "Fabric"),
})
A.R.PALETTE.update({k: "#%02X%02X%02X" % c for k, (c, _) in A.SKIN.items()})
rad, cos, sin = math.radians, math.cos, math.sin


def tube(g, m, pts, r, r1=None, seg=7, M=I4):
    C.tube(g, m, M, [V(p) for p in pts], r, r if r1 is None else r1, seg)


def logx(g, x0, x1, y, z, r, bark="Bark", cut="Cut", half=False, seg=12):
    """가로 통나무(half = 위를 켠 반쪽)"""
    a0, a1 = (PI, 2 * PI) if half else (0, 2 * PI)
    k = [a0 + (a1 - a0) * i / seg for i in range(seg + (1 if half else 0))]
    ring = lambda x, q: [V((x, y + cos(a) * r * q * (1 + .05 * sin(a * 5)), z + sin(a) * r * q * (1 + .04 * cos(a * 7)))) for a in k]      # noqa: E731
    C.loft(g, bark, I4, [ring(x0, .97), ring(x0 + .3, 1), ring((x0 + x1) / 2, .96), ring(x1 - .3, 1.02), ring(x1, .98)])
    for x, d in ((x0, -1), (x1, 1)):
        for q, o, m in ((.86, .05, cut), (.6, .09, "CutD"), (.34, .13, cut)):
            C.loft(g, m, I4, [ring(x - d * .2, q), ring(x + d * o, q)])
    if half:
        slab(g, cut, AT((x0 + x1) / 2, y, z - .02), x1 - x0 + .4, r * 2 * .98, .26, .06)


def stump(g, x, y, r, h, z=0, roots=5):
    lathe(g, "Bark", AT(x, y, z), [(r * 1.22, 0), (r * 1.04, h * .22), (r * .96, h * .6), (r, h * .97)], 13)
    lathe(g, "Cut", AT(x, y, z + h * .94), [(r * .93, 0), (r * .93, h * .08 + .05), (r * .6, h * .08 + .06)], 13)
    lathe(g, "CutD", AT(x, y, z + h * .94 + h * .08 + .04), [(r * .55, 0), (r * .5, .04), (r * .2, .05)], 11)
    for i in range(roots):
        a = i * 6.283 / roots + r
        tube(g, "BarkD", [(x + cos(a) * r * .9, y + sin(a) * r * .9, z + h * .36), (x + cos(a) * r * 1.3, y + sin(a) * r * 1.3, z + h * .1), (x + cos(a + .3) * r * 1.7, y + sin(a + .3) * r * 1.7, z)], r * .26, r * .1, 6)


def shroom(g, M, h, r, cap="Cap", glow=False, spots=True):
    lathe(g, "CapW", M, [(r * .3, 0), (r * .22, h * .5), (r * .26, h)], 9)
    lathe(g, cap, M @ AT(0, 0, h - r * .15), [(r * .5, .02), (r, 0), (r * .98, r * .18), (r * .74, r * .5), (r * .3, r * .7), (0.02, r * .74)], 12)
    if spots:
        for i in range(5):
            a = i * 1.4
            q = .62 if i else 0
            lathe(g, "CapW", M @ AT(cos(a) * r * q, sin(a) * r * q, h - r * .15 + r * (.52 if i else .72)), [(r * .13, 0), (r * .1, r * .08), (0.01, r * .1)], 7)


def cloth(g, m, x0, x1, y0, y1, z, sag=.3, t=.16, n=8):
    C.loft(g, m, I4, [[V((x, y, z - sag * sin(PI * i / n) + dz)) for y, dz in ((y0, 0), (y1, 0), (y1, t), (y0, t))] for i, x in enumerate([x0 + (x1 - x0) * k / n for k in range(n + 1)])])


def pillow(g, m, x, y, z, w, d, h, turn=0):
    M = AT(x, y, z) @ RZ(turn)
    C.loft(g, m, M, [[V((a * w / 2 * q, b * d / 2 * q, hh)) for a, b in ((-1, -1), (0, -1.06), (1, -1), (1.05, 0), (1, 1), (0, 1.06), (-1, 1), (-1.05, 0))] for q, hh in ((.6, 0), (.96, h * .28), (1, h * .5), (.92, h * .78), (.5, h))])


def bottle(g, x, y, z, m, r=.34, h=1.3, cork="Cut"):
    lathe(g, m, AT(x, y, z), [(r * .9, 0), (r, h * .1), (r, h * .55), (r * .35, h * .75), (r * .35, h * .95)], 9)
    lathe(g, cork, AT(x, y, z + h * .9), [(r * .3, 0), (r * .36, h * .14)], 7)


def bowl(g, x, y, z, m, r=.5):
    lathe(g, m, AT(x, y, z), [(r * .45, 0), (r * .9, r * .4), (r, r * .62), (r * .86, r * .6), (r * .4, r * .2)], 10)


def candle(g, x, y, z, h=1.0, r=.2, m="Wax", f="Fl"):
    lathe(g, m, AT(x, y, z), [(r * 1.15, 0), (r, h * .3), (r * .95, h)], 8)
    lathe(g, f, AT(x, y, z + h), [(.03, 0), (r * .55, r * 1.1), (r * .4, r * 2), (.01, r * 3.2)], 6)


def anvil(g, z, m="Fe", d="FeD", s=1.0, turn=0):
    M = AT(0, 0, z) @ RZ(turn)
    C.loft(g, m, M, [[V((a * w * s, b * q * s, h * s)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, q, h in ((1.1, .75, 0), (1.0, .66, .25), (.52, .4, .6), (.52, .4, .85), (1.2, .55, 1.2), (1.25, .6, 1.3), (1.25, .6, 1.8))])
    C.loft(g, m, M, [[V((e * s, b * q * s, (1.5 + a * h) * s)) for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))] for e, q, h in ((1.2, .55, .3), (1.9, .38, .25), (2.7, .05, .06))])


def hammer(g, M, s=1.0):
    C.tube(g, "TimL", M, [V((0, 0, 0)), V((0, 0, 2.2 * s))], .11 * s, .13 * s, 6)
    slab(g, "FeD", M @ AT(0, 0, 2.0 * s), 1.1 * s, .5 * s, .5 * s, .08)


# ================================================================ 숲: 통나무와 빛버섯
def w_counter(g):
    for x in (-4.2, 4.2):
        stump(g, x, 0, 1.25, 2.3, 0, 4)
    logx(g, -6, 6, 0, 3.5, 1.5, half=True)
    slab(g, "Moss", AT(-3.6, -1.35, 2.5), 3.2, .5, 1.0, .3)
    slab(g, "MossL", AT(3.9, -1.3, 2.9), 2.0, .4, .6, .2)
    for x, s in ((-5.2, .8), (-4.4, .5), (5.3, .6)):
        shroom(g, AT(x, -1.5, 2.6) @ RX(.9), .7 * s + .3, .75 * s)
    tube(g, "BarkD", [(5.2, 0, 3.7), (5.7, -.2, 5), (5.2, .1, 6.2), (5.9, .2, 7.2)], .24, .1)
    for a, z in ((0, 5.4), (2, 6.2), (4, 7.1), (1, 7.3)):
        slab(g, "LeafF", AT(5.5 + cos(a) * .7, sin(a) * .7, z) @ RZ(a) @ RY(.5), 1.3, .7, .1, .04)
    bowl(g, -1.6, -.3, 3.78, "CutD", .7)
    for i in range(3):
        bottle(g, .6 + i * .8, .5, 3.78, ("Gl", "HbB", "Cap")[i], .3, 1.0 + i * .2)


def w_shelf(g):
    for x, k in ((-3.6, .3), (3.6, -.25)):
        tube(g, "Bark", [(x * 1.05, -.8, 0), (x, -.8, 3), (x + k, -.9, 6), (x - k, -.8, 9.2)], .42, .28, 8)
        tube(g, "BarkD", [(x, -.8, 6.6), (x - x / 3.6 * 1.1, -.8, 8), (x - x / 3.6 * 1.7, -.7, 9.6)], .22, .1)
        slab(g, "Moss", AT(x, -1, 0), 1.6, 1.3, .5, .2)
    rnd = random.Random(4)
    for j, z in enumerate((1.6, 3.7, 5.8, 7.7)):
        slab(g, ("Cut", "CutD")[j % 2], AT(.1 * (-1) ** j, -.85, z) @ RY(.02 * (-1) ** j), 7.8 - j * .3, 1.6, .28, .1)
        x = -3
        while x < 2.8:
            k = rnd.randrange(5)
            if k == 0:
                shroom(g, AT(x, -.9, z + .26), .7, .55, ("Cap", "Och")[j % 2])
            elif k == 1:
                P.jar(g, x, -.85, z + .26, .5, 1.1, "Clay" if j % 2 else "Ong")
            elif k == 2:
                lathe(g, "Reed", AT(x, -.85, z + .26), [(.5, 0), (.68, .6), (.7, .7)], 10)
                for q in range(4):
                    lathe(g, ("HbC", "HbA", "Och")[q % 3], AT(x + cos(q * 1.6) * .3, -.85 + sin(q * 1.6) * .3, z + .75), [(.08, 0), (.27, .2), (.06, .42)], 6)
            elif k == 3:
                logx(g, x - .5, x + .5, -.85, z + .62, .34, seg=8)
            else:
                bottle(g, x, -.9, z + .26, "Gl", .36, 1.3)
            x += 1.15 + rnd.random() * .5


def w_table(g):
    stump(g, 0, 0, 2.5, 2.7, 0, 7)
    slab(g, "Moss", AT(1.6, 1.7, 0), 1.4, 1, .5, .2)
    for i, (a, m) in enumerate(((.4, "Cap"), (2.0, "Och"), (3.6, "Cap"), (5.1, "HbC"))):
        shroom(g, AT(cos(a) * 4.5, sin(a) * 4.5, 0), 1.35, 1.15, m)
    bowl(g, -.8, -.6, 2.98, "Cut", .7)
    shroom(g, AT(.7, .6, 2.95), .7, .5, "Shr", spots=False)
    bowl(g, 1.0, -.9, 2.98, "CutD", .5)


def w_bed(g):
    for x in (-2.5, 2.5):
        logy = [(x, -7.8, 1), (x, 0, 1)]
        tube(g, "Bark", logy, .5, .5, 9)
        for y, h in ((-7.4, 3), (-.5, 6.4)):
            tube(g, "Bark", [(x, y, 0), (x, y, h)], .42, .34, 9)
            lathe(g, "Cut", AT(x, y, h), [(.32, 0), (.3, .1)], 9)
    for i in range(5):
        tube(g, "BarkD", [(-2.5, -.5, 1.6 + i * .95), (0, -.4, 1.8 + i * 1.0), (2.5, -.5, 1.6 + i * .95)], .24, .24, 7)
    slab(g, "Reed", AT(0, -4, 1), 4.6, 7, .8, .3)
    slab(g, "LeafF", AT(0, -4.9, 1.6), 5, 5.2, .6, .25)
    for i in range(6):
        for j in range(3):
            slab(g, ("LeafD", "HbB", "LeafF")[(i + j) % 3], AT(-1.7 + j * 1.7, -7.1 + i * .85, 2.16) @ RZ(.4), 1.2, .7, .1, .04)
    pillow(g, "CWht", 0, -1.4, 1.7, 3.4, 1.5, .8)
    tube(g, "BarkD", [(-2.5, -.5, 6.2), (-1.4, -2, 7.6), (.6, -3.6, 8)], .26, .1)
    for i in range(6):
        slab(g, "LeafD", AT(-1.6 + i * .42, -1.7 - i * .4, 7.2 + .1 * i) @ RZ(i) @ RY(.4), 1.6, .8, .1, .04)


def w_lamp(g):
    """뿌리 매듭에 거꾸로 핀 빛버섯"""
    for i in range(4):
        a = i * 1.57
        tube(g, "BarkD", [(cos(a) * .3, sin(a) * .3, 0), (cos(a + .5) * .7, sin(a + .5) * .7, -1.2), (cos(a + 1.2) * .5, sin(a + 1.2) * .5, -2.4), (cos(a + 2) * 1.3, sin(a + 2) * 1.3, -3.3)], .17, .1, 6)
    for a, r, z, k in ((.3, 0, -3.1, 1.25), (0, 1.25, -3.2, .8), (2, 1.3, -2.7, .7), (4.1, 1.2, -3.5, .85), (5.3, 1.7, -2.4, .5)):
        shroom(g, AT(cos(a) * r, sin(a) * r, z + .8) @ RX(PI), .8, .95 * k, "Shr" if k != .7 else "ShrB", spots=False)
    lathe(g, "Moss", AT(0, 0, -.5), [(.4, 0), (.9, .2), (.6, .5)], 9)


def w_wall(g):
    for i, (x, z, r) in enumerate(((0, 0, 1.0), (.7, .8, .7), (-.6, -.7, .75), (.4, 1.6, .45))):
        lathe(g, ("Och", "Cap")[i % 2], AT(x, 0, z), [(r * .3, -.1), (r, 0), (r * .8, .24), (.02, .3)], 11)
        lathe(g, "Shr", AT(x, 0, z - .14), [(r * .84, 0), (r * .86, .1)], 11)
    slab(g, "Moss", AT(0, .05, -1.2), 1.2, .4, 3.2, .16)


def w_rug(g):
    pts = [(-5, 0), (-3.4, -2.2), (-.6, -3), (2.4, -2.3), (5.6, 0), (2.4, 2.3), (-.6, 3), (-3.4, 2.2)]
    for q, z, m in ((1, .1, "LeafD"), (.84, .14, "LeafF")):
        C.loft(g, m, I4, [[V((x * q, y * q, h)) for x, y in pts] for h in (0, z)])
    tube(g, "HbB", [(-5.6, 0, .1), (5.2, 0, .1)], .1, .05, 5)
    for i in range(5):
        for s in (-1, 1):
            tube(g, "HbB", [(-3.4 + i * 1.7, 0, .11), (-2.4 + i * 1.7, s * (1.7 - abs(i - 2) * .4), .11)], .07, .04, 5)


def w_hearth(g):
    """돌 굴 아궁이와 뿌리 굴뚝"""
    for i in range(9):
        a = PI * i / 8
        slab(g, ("StD", "St", "Bri")[i % 3], AT(cos(a) * 3, -1.5, sin(a) * 3.4) @ RY(PI / 2 - a), 1.7, 3, 1.5, .25)
    bx(g, "BriD", -2.6, 2.6, -.9, 0, 0, 3.6)
    slab(g, "StD", AT(0, -2.6, -.1), 8, 3.4, .5, .14)
    for i in range(3):
        logx(g, -1.5, 1.5, -1.5 - i * .5 + .5, .8 + (i == 1) * .5, .36, seg=8)
    for x, h, r in ((-.7, 1.7, .5), (.2, 2.3, .6), (.9, 1.5, .42)):
        lathe(g, "Hot" if x < 0 else "Glow", AT(x, -1.5, .9), [(r * .5, 0), (r, h * .25), (r * .55, h * .6), (.02, h)], 7)
    for s in (-1, 0, 1):
        tube(g, ("Bark", "BarkD")[abs(s)], [(s * 1.7, -.9, 3.8), (s * .8, -.7, 6), (s * 1.3, -.6, 8), (s * .4, -.5, 11)], .95 - abs(s) * .25, .6, 9)
    slab(g, "Moss", AT(-1.8, -1.6, 4.3), 2, 2, .5, .2)
    shroom(g, AT(2.2, -1.6, 4.1), .8, .6)


def w_tree(g):
    """방 한가운데 산 나무: 줄기를 감은 선반과 천장까지 뻗은 가지"""
    for i in range(6):
        a = i * 1.047
        tube(g, ("Bark", "BarkD")[i % 2], [(cos(a) * 2.7, sin(a) * 2.7, 0), (cos(a + .3) * 1.3, sin(a + .3) * 1.3, 1.6), (cos(a + 1) * .9, sin(a + 1) * .9, 6), (cos(a + 1.6) * 1.0, sin(a + 1.6) * 1.0, 10), (cos(a + 1.8) * 4.2, sin(a + 1.8) * 4.2, 13)], .75, .28, 8)
    for i in range(12):
        a, z = i * .56, 2.4 + i * .52
        slab(g, ("Cut", "CutD")[i % 2], RZ(a) @ AT(2, 0, z), 2.2, 1.25, .24, .08)
        if i % 3 == 0:
            shroom(g, RZ(a) @ AT(2.3, 0, z + .22), .7, .5, "Shr" if i % 2 else "Cap", spots=i % 2 == 0)
        elif i % 3 == 1:
            P.jar(g, cos(a) * 2.3, sin(a) * 2.3, z + .22, .42, .9, "Cer")
    for i in range(16):
        a = i * 2.4
        r = 2.4 + i % 4 * .8
        slab(g, ("LeafF", "LeafD", "HbA")[i % 3], AT(cos(a) * r, sin(a) * r, 11.6 + i % 3 * .6) @ RZ(a) @ RY(.3 * (-1) ** i), 2.4, 1.3, .16, .06)


def w_anvil(g):
    stump(g, 0, 0, 1.5, 1.9, 0, 6)
    anvil(g, 2.05, turn=.2)
    hammer(g, AT(1.9, -1.2, .1) @ RY(-.5) @ RZ(.3))


def w_safe(g):
    """뿌리가 움켜쥔 궤"""
    slab(g, "Pl", AT(0, 0, .4), 4.4, 3, 2.4, .1)
    C.loft(g, "Tim", I4, [[V((x, cos(a) * 1.55, 2.8 + sin(a) * 1.1)) for a in [PI * k / 8 for k in range(9)]] for x in (-2.25, 2.25)])
    for x in (-1.5, 1.5):
        slab(g, "Fe", AT(x, 0, .4), .4, 3.1, 2.5, .04)
    lathe(g, "Br", AT(0, -1.6, 2.4) @ RX(PI / 2), [(.5, 0), (.5, .2), (.2, .3)], 12)
    for i, (x, y) in enumerate(((-2.6, -1.7), (2.7, -1.5), (-2.4, 1.7), (2.5, 1.8), (0, 2))):
        tube(g, ("Bark", "BarkD")[i % 2], [(x * 1.6, y * 1.6, 0), (x * 1.05, y * 1.1, 1.8), (x * .7, y * .9, 3.7), (x * .1, -y * .4, 4.2)], .42, .2, 7)
    slab(g, "Moss", AT(.4, .4, 3.7), 1.6, 1.4, .4, .16)


def w_still(g):
    """나뭇진과 버섯을 달이는 상: 뿌리 다리, 유리 방울 셋이 덩굴로 이어졌다"""
    slab(g, "Cut", AT(0, -1.4, 2.8), 7, 2.6, .35, .12)
    for x, y in ((-3, -2.3), (3, -2.3), (-3, -.5), (3, -.5)):
        tube(g, "Bark", [(x * 1.12, y, 0), (x * .9, y, 1.4), (x, y, 2.8)], .3, .26, 7)
    for i, (x, z, r, m) in enumerate(((-2.2, 4.4, .85, "Shr"), (.1, 5.3, .7, "HbB"), (2.1, 4.1, .6, "Cap"))):
        lathe(g, "Gl", AT(x, -1.3, z - r), [(.1, 0), (r * .8, r * .4), (r, r), (r * .7, r * 1.7), (.2, r * 2.1), (.2, r * 2.7)], 12)
        lathe(g, m, AT(x, -1.3, z - r + .1), [(.08, 0), (r * .76, r * .4), (r * .9, r * .85)], 12)
        for a in range(3):
            tube(g, "BarkD", [(x + cos(a * 2.1) * .9, -1.3 + sin(a * 2.1) * .7, 3.1), (x + cos(a * 2.1) * r * .7, -1.3 + sin(a * 2.1) * r * .7, z - r * .4)], .1, .08, 5)
    for (a, b), (c, d) in (((-2.2, 5.7), (.1, 6.5)), ((.1, 6.5), (2.1, 5.1))):
        tube(g, "HbA", [(a, -1.3, b), ((a + c) / 2, -1.3, max(b, d) + .7), (c, -1.3, d)], .12, .12, 6)
    shroom(g, AT(3, -2, 3.15), .6, .5)


# ================================================================ 늪: 배와 그물
def m_counter(g):
    """뒤집지 않은 납작배를 잘라 만든 판매대"""
    rings = []
    for x in [-6 + 12 * i / 12 for i in range(13)]:
        t = abs(x) / 6
        w, lo = 1.5 * (1 - t ** 3 * .75), .5 + 1.6 * t ** 3
        rings.append([V((x, -w, 3.6 + t * t * .7)), V((x, -w * .8, lo + .6)), V((x, 0, lo)), V((x, w * .8, lo + .6)), V((x, w, 3.6 + t * t * .7))])
    C.loft(g, "Boat", I4, rings)
    for s in (-1, 1):
        tube(g, "DriftD", [tuple(r[0 if s < 0 else 4] + V((0, s * .06, .08))) for r in rings], .2, .2, 6)
        for k in (.34, .66):
            tube(g, "BoatD", [tuple(r[0 if s < 0 else 4].lerp(r[1 if s < 0 else 3], k * 1.4 if k < .5 else .98) + V((0, s * .05, 0))) for r in rings], .09, .09, 5)
    for i in range(5):
        slab(g, ("Drift", "DriftD")[i % 2], AT(-4 + 2 * i, 0, 3.75), 1.9, 2.7, .26, .06)
    for x in (-3.4, 3.4):
        slab(g, "DriftD", AT(x, 0, 0), .8, 2.6, 1.2, .1)
    for i in range(7):
        tube(g, "Net", [(-5.2 + i * .7, -1.4, 3.7), (-5 + i * .66, -1.75, 2.4), (-4.9 + i * .6, -1.5, 1.3)], .06, .06, 4)
        if i < 4:
            tube(g, "Net", [(-5.2, -1.66 - i % 2 * .05, 3.2 - i * .5), (-.9, -1.66, 3.1 - i * .5)], .06, .06, 4)
    for i in range(3):
        lathe(g, "Float", AT(-4.4 + i * 1.6, -1.9, 1.5 + i % 2 * .5), [(.05, 0), (.36, .2), (.36, .5), (.05, .7)], 8)
    bottle(g, 2.4, 0, 4, "Gl", .4, 1.4)
    bottle(g, 3.2, .3, 4, "GlP", .34, 1.1)


def m_shelf(g):
    """밧줄에 매단 뜬나무 선반"""
    for x in (-3.4, 3.4):
        tube(g, "Rope", [(x, -.8, 9.6), (x * 1.02, -.8, 5), (x, -.8, .4)], .13, .13, 6)
    tube(g, "Drift", [(-4.2, -.8, 9.5), (0, -.7, 9.8), (4.2, -.9, 9.4)], .32, .24, 8)
    rnd = random.Random(8)
    for j, z in enumerate((.8, 2.9, 5.0, 7.1)):
        k = (-1) ** j
        C.loft(g, ("Drift", "DriftD")[j % 2], I4, [[V((x, -.8 + y * (1 - .2 * abs(x) / 4), z + .1 * sin(x + j) + h)) for y, h in ((-.8, 0), (.8, 0), (.75, .3), (-.75, .3))] for x in (-4 + .2 * k, -2, 0, 2, 4 + .2 * k)])
        for s in (-1, 1):
            lathe(g, "Rope", AT(s * 3.4, -.8, z - .3), [(.12, 0), (.28, .15), (.12, .34)], 7)
        x = -2.8
        while x < 2.8:
            m = rnd.choice(("Gl", "GlP", "Gl", "Brew", "Float"))
            if m == "Float":
                P.jar(g, x, -.8, z + .34, .5, 1.0, "Mud")
            else:
                bottle(g, x, -.8, z + .34, m, .3 + rnd.random() * .16, 1 + rnd.random() * .5)
            x += .9 + rnd.random() * .4


def m_table(g):
    lathe(g, "DriftD", I4, [(1.6, 0), (1.9, 1.3), (1.6, 2.6)], 12)
    for z in (.5, 2):
        lathe(g, "Rope", AT(0, 0, z), [(1.8, 0), (1.95, .16), (1.8, .32)], 14)
    for i in range(6):
        w = math.sqrt(9.6 - ((i - 2.5) * 1.02) ** 2) * 2
        slab(g, ("Drift", "Boat", "DriftD")[i % 3], AT((i % 2) * .15, -2.55 + i * 1.02, 2.6), w, .98, .3, .06)
    for i, a in enumerate((.5, 1.9, 3.4, 4.9)):
        x, y = cos(a) * 4.5, sin(a) * 4.5
        for z in (0, .5):
            lathe(g, ("Reed", "ReedD")[(i + (z > 0)) % 2], AT(x, y, z), [(1.0, 0), (1.2, .25), (1.0, .5)], 13)
        lathe(g, "ReedD", AT(x, y, .98), [(.7, 0), (.5, .08)], 11)
    lathe(g, "Fly", AT(.3, .4, 3.0), [(.3, 0), (.34, .5), (.2, .7)], 9)
    bowl(g, -1.2, -.6, 2.92, "Mud", .6)


def m_bed(g):
    """기둥 둘 사이의 그물 침대"""
    for y in (-8.4, -.6):
        tube(g, "Drift", [(0, y, 0), (.1, y, 3), (-.1, y, 6.6)], .46, .3, 9)
        for x in (-1.6, 1.6):
            tube(g, "DriftD", [(x, y, 0), (0, y, 2.6)], .22, .2, 6)
        lathe(g, "Rope", AT(0, y, 4.6), [(.4, 0), (.5, .2), (.4, .5)], 8)
    for q, m, w in ((0, "Net", 2.1), (.1, "ReedD", 1.5)):
        C.loft(g, m, I4, [[V((x * w * sin(PI * t) ** .5 / 2 * 2, -8.2 + 7.4 * t, 4.8 - 2.7 * sin(PI * t) + abs(x) * .5 + q + h)) for x, h in ((-1, 0), (-.5, -.1), (0, -.16), (.5, -.1), (1, 0), (1, .1), (0, -.04), (-1, .1))] for t in [.02 + .96 * i / 10 for i in range(11)]])
    pillow(g, "CWht", 0, -2.6, 2.7, 2.2, 1.2, .7)
    lathe(g, "Reed", AT(0, -4.5, 0), [(1.9, 0), (2.0, .12), (1.7, .14)], 16)


def m_lamp(g):
    """그물에 담아 매단 반딧불 병들"""
    tube(g, "Rope", [(0, 0, 0), (.05, 0, -1.6)], .09, .09, 5)
    for i, (x, y, z, r) in enumerate(((-.7, .1, -3.3, .6), (.6, -.4, -3.6, .7), (.1, .7, -3.0, .55))):
        lathe(g, "Gl", AT(x, y, z), [(r * .8, 0), (r, .2), (r, 1.0), (r * .6, 1.3), (r * .64, 1.5)], 11)
        lathe(g, "Fly", AT(x, y, z + .2), [(r * .3, 0), (r * .62, .3), (r * .4, .8), (.05, 1)], 8)
        lathe(g, "DriftD", AT(x, y, z + 1.45), [(r * .66, 0), (r * .66, .2)], 9)
        tube(g, "Rope", [(x, y, z + 1.6), (0, 0, -1.5)], .06, .06, 4)
    for i in range(10):
        a = i * .628
        tube(g, "Net", [(0, 0, -1.5), (cos(a) * 1.35, sin(a) * 1.35, -2.6), (cos(a + .5) * 1.2, sin(a + .5) * 1.2, -3.6), (0, 0, -4.4)], .05, .05, 4)
    lathe(g, "Float", AT(0, 0, -5), [(.05, 0), (.3, .2), (.3, .45), (.05, .65)], 8)


def m_wall(g):
    tube(g, "Drift", [(0, 0, .9), (0, -.9, 1.3), (0, -1.5, 1)], .2, .12, 6)
    tube(g, "Rope", [(0, -1.4, 1), (0, -1.4, .3)], .06, .06, 4)
    lathe(g, "Gl", AT(0, -1.4, -1.0), [(.4, 0), (.52, .2), (.5, .9), (.3, 1.2)], 10)
    lathe(g, "Fly", AT(0, -1.4, -.85), [(.14, 0), (.32, .3), (.05, .8)], 8)
    slab(g, "DriftD", AT(0, -.08, .2), .9, .2, 1.6, .06)


def m_rug(g):
    for i, r in enumerate((3.6, 3.0, 2.4, 1.8, 1.2, .6)):
        lathe(g, ("Reed", "ReedD", "LeafD")[i % 3], AT(0, 0, 0), [(r, 0), (r, .08 + i * .012), (r - .1, .1 + i * .014)], 24)
    for i in range(24):
        a = i * PI / 12
        tube(g, "Reed", [(cos(a) * 3.5, sin(a) * 3.5, .05), (cos(a) * 4.1, sin(a) * 4.1, .03)], .07, .03, 4)


def m_hearth(g):
    """진흙 화덕에 건 가마솥"""
    for i in range(11):
        a = PI * .12 + PI * 1.76 * i / 10 - PI * .38 + PI
        slab(g, ("Mud", "StD", "Mud")[i % 3], AT(cos(a + PI / 2) * 2.6, -3 + sin(a + PI / 2) * 2.4, -.1), 1.7, 1.5, 1.5 + (i % 3) * .2, .35)
    for a in (0, 2.09, 4.19):
        tube(g, "DriftD", [(cos(a) * 3.3, -3 + sin(a) * 2.7, 0), (0, -3, 7.4)], .2, .16, 6)
    lathe(g, "Rope", AT(0, -3, 6.8), [(.3, 0), (.46, .2), (.3, .5)], 8)
    tube(g, "FeD", [(0, -3, 6.9), (0, -3, 4.5)], .1, .1, 5)
    lathe(g, "FeD", AT(0, -3, 1.7), [(.5, 0), (1.5, .4), (1.95, 1.3), (1.7, 2.1), (1.9, 2.3), (1.6, 2.3), (1.5, 1.9)], 16)
    lathe(g, "Brew", AT(0, -3, 3.5), [(1.55, 0), (1.5, .1), (.3, .14)], 14)
    for i in range(4):
        lathe(g, "Brew", AT(cos(i * 1.7) * .8, -3 + sin(i * 1.7) * .8, 3.55), [(.05, 0), (.3 - i * .04, .14), (.02, .34)], 7)
    for x, h in ((-.8, 1.3), (.1, 1.7), (.8, 1.2)):
        lathe(g, "Hot", AT(x, -3, .2), [(.3, 0), (.46, h * .3), (.02, h)], 6)
    tube(g, "TimL", [(.6, -3.3, 3.2), (1.9, -3.9, 5.4)], .1, .12, 5)


def m_trap(g):
    """통발 더미: 버들로 엮은 원통과 노"""
    for i, (x, y, z, t) in enumerate(((-1.3, -1.4, 1.0, .1), (1.2, -1.5, 1.0, -.15), (0, -1.4, 2.7, .05))):
        M = AT(x, y, z) @ RZ(t)
        for k in range(8):
            a = k * PI / 4
            C.tube(g, "Reed", M, [V((cos(a) * .9, -1.7, sin(a) * .9)), V((cos(a) * 1.0, 0, sin(a) * 1.0)), V((cos(a) * .7, 1.3, sin(a) * .7))], .08, .08, 4)
        for y2, r in ((-1.7, .92), (-.8, 1.0), (.2, 1.0), (1.2, .74)):
            C.tube(g, "ReedD", M, [V((cos(k * PI / 6) * r, y2, sin(k * PI / 6) * r)) for k in range(13)], .1, .1, 5)
    for x, k in ((-2.9, .12), (2.8, -.1)):
        tube(g, "Drift", [(x, -.6, 0), (x + k * 6, -.4, 7)], .2, .18, 7)
        slab(g, "Boat", AT(x + k * 6, -.4, 6.4) @ RY(k), 1.2, .24, 2.8, .1)
    for i in range(3):
        lathe(g, "Float", AT(-2.2 + i * .9, -3.2, 0), [(.05, 0), (.45, .3), (.45, .6), (.05, .9)], 9)


def m_anvil(g):
    for i in range(3):
        slab(g, ("StD", "Mud", "Bri")[i], AT(0, 0, i * .66) @ RZ(.2 * i), 3 - i * .3, 2.4 - i * .25, .66, .2)
    anvil(g, 1.98, "Rst", s=1.05, turn=-.25)
    tube(g, "Rope", [(cos(a * .5) * 1.4, sin(a * .5) * 1.15, 1.3) for a in range(14)], .12, .12, 5)
    hammer(g, AT(-1.9, -1, .1) @ RY(.6), 1)


def m_safe(g):
    """사슬로 감아 묶은 통 금고"""
    lathe(g, "BoatD", AT(0, 0, 0), [(1.6, 0), (2.1, 1.6), (2.1, 2.8), (1.6, 4.4)], 14)
    for z, r in ((.5, 1.82), (1.8, 2.14), (3.0, 2.12), (4.1, 1.74)):
        lathe(g, "Rst", AT(0, 0, z), [(r, 0), (r + .08, .05), (r + .08, .4), (r, .45)], 16)
    lathe(g, "FeD", AT(0, 0, 4.4), [(1.5, 0), (1.5, .3), (.5, .4), (.5, .8), (.2, .9)], 14)
    for s in (-1, 1):
        n = 11
        for i in range(n):
            a = -PI / 2 - s * (1.4 - 2.8 * i / (n - 1))
            lathe(g, "Fe", AT(cos(a) * 2.35, sin(a) * 2.35, .9 + 2.6 * i / (n - 1)) @ RZ(a) @ RY(PI / 2) @ RZ(i % 2 * 1.57), [(.16, -.1), (.34, -.08), (.34, .08), (.16, .1)], 8)
    slab(g, "Br", AT(0, -2.6, 1.7), 1.1, .5, 1.1, .14)
    tube(g, "Br", [(-.34, -2.6, 2.7), (-.3, -2.6, 3.4), (.3, -2.6, 3.4), (.34, -2.6, 2.7)], .12, .12, 6)


def m_still(g):
    """조개·이끼를 우리는 병 시렁: 물레방아처럼 기운 관"""
    for x in (-2.8, 2.8):
        tube(g, "Drift", [(x, -1.3, 0), (x * 1.04, -1.2, 6.8)], .3, .22, 7)
    slab(g, "Drift", AT(0, -1.4, 2.6), 6.8, 2.5, .3, .1)
    tube(g, "DriftD", [(-3.4, -1.2, 6.5), (3.4, -1.2, 6.7)], .2, .2, 6)
    for i, x in enumerate((-2, -.6, .8, 2.1)):
        z = 4.6 - i * .34
        tube(g, "Rope", [(x, -1.2, 6.6), (x, -1.2, z + 1.2)], .05, .05, 4)
        lathe(g, "Gl", AT(x, -1.2, z - .3), [(.12, 0), (.62, .4), (.62, .9), (.2, 1.4)], 10)
        lathe(g, ("Brew", "GlP", "Fly", "Brew")[i], AT(x, -1.2, z - .2), [(.1, 0), (.54, .36), (.54, .6)], 10)
        if i:
            tube(g, "Cop", [(x - 1.4, -1.2, z + .6), (x - .7, -1.5, z + .7), (x, -1.2, z + .3)], .08, .08, 5)
    for i in range(4):
        bottle(g, -2.2 + i * 1.4, -2, 2.9, ("GlP", "Gl")[i % 2], .3, .9)


# ================================================================ 광산: 쇠관과 톱니
def gear(g, m, M, r, t, n=12, hub="StlD"):
    C.loft(g, m, M, [[V((cos(a) * r * k, sin(a) * r * k, z)) for i in range(n) for a, k in ((2 * PI * (i - .28) / n, .86), (2 * PI * (i - .18) / n, 1), (2 * PI * (i + .18) / n, 1), (2 * PI * (i + .28) / n, .86))] for z in (0, t)])
    lathe(g, hub, M @ AT(0, 0, t), [(r * .3, 0), (r * .26, t * .5), (.05, t * .5)], 10)
    for i in range(5):
        a = i * 1.257
        lathe(g, hub, M @ AT(cos(a) * r * .56, sin(a) * r * .56, t), [(r * .13, 0), (r * .12, .03)], 9)


def riv(g, M, w, n, m="StlD"):
    for i in range(n):
        lathe(g, m, M @ AT(-w / 2 + w * i / (n - 1), 0, 0) @ RX(PI / 2), [(.13, 0), (.1, .08), (.02, .12)], 7)


def n_counter(g):
    slab(g, "StlD", AT(0, 0, 0), 11.4, 2.2, .5, .05)
    slab(g, "Stl", AT(0, -.05, .5), 11, 2, 3.1, .06)
    for x in (-3.7, 0, 3.7):
        slab(g, "Rst", AT(x, -1.1, .8), 3.3, .14, 2.5, .06)
        for z in (1.0, 3.1):
            riv(g, AT(x, -1.18, z), 2.9, 5)
    slab(g, "Haz", AT(0, -1.12, 3.4), 11, .16, .3, .03)
    slab(g, "Stl", AT(0, 0, 3.6), 12, 2.8, .3, .08)
    tube(g, "Cop", [(-5.9, -1.3, .3), (-5.9, -1.3, 3), (-5.9, -.8, 4.6), (-5.9, .4, 4.6)], .26, .26, 9)
    lathe(g, "Wht2", AT(-4.9, .5, 4.6) @ RX(PI / 2.4), [(.75, 0), (.75, .3)], 14)
    lathe(g, "Br", AT(-4.9, .5, 4.6) @ RX(PI / 2.4), [(.85, -.1), (.9, .1), (.85, .34), (.72, .34)], 14)
    slab(g, "CRed", AT(-4.9, .1, 4.8) @ RY(.5), .08, .08, .55, .01)
    for i, m in enumerate(("Ore", "OreY", "Ore")):
        slab(g, m, AT(2 + i * 1.1, .1, 3.9) @ RZ(i), .9, .8, .7, .28)
    slab(g, "StlD", AT(4.9, .2, 3.9), 1.3, 1, .8, .08)


def n_shelf(g):
    for x in (-3.8, 3.8):
        for y in (-1.5, -.2):
            tube(g, "StlD", [(x, y, 0), (x, y, 8.8)], .17, .17, 8)
            lathe(g, "Stl", AT(x, y, 0), [(.4, 0), (.4, .14), (.2, .2)], 9)
        tube(g, "Haz", [(x, -1.5, 8), (x, -.2, 8)], .13, .13, 7)
    tube(g, "Rst", [(-3.8, -.2, 1), (3.8, -.2, 8)], .09, .09, 6)
    rnd = random.Random(3)
    for j, z in enumerate((1.2, 3.6, 6.0, 8.2)):
        slab(g, "Stl", AT(0, -.85, z), 7.8, 1.7, .16, .04)
        slab(g, "StlD", AT(0, -1.72, z - .2), 7.8, .1, .5, .03)
        x = -2.9
        while x < 3.1 and j < 3:
            k = rnd.randrange(4)
            if k == 0:
                slab(g, "Rst", AT(x, -.9, z + .16), 1.5, 1.2, .9, .05)
                for q in range(3):
                    slab(g, ("Ore", "OreY")[j % 2], AT(x - .4 + q * .4, -.9, z + .9) @ RZ(q), .6, .6, .5, .2)
            elif k == 1:
                gear(g, "Br", AT(x, -.6, z + .95) @ RX(PI / 2), .8, .2, 10)
            elif k == 2:
                lathe(g, "Stl", AT(x, -.9, z + .16), [(.5, 0), (.5, 1.2), (.4, 1.3)], 10)
                lathe(g, "Haz", AT(x, -.9, z + .6), [(.52, 0), (.52, .3)], 10)
            else:
                for q in range(3):
                    tube(g, "Cop", [(x - .4 + q * .4, -1.4, z + .36), (x - .4 + q * .4, -.3, z + .36)], .18, .18, 7)
            x += 1.7


def n_table(g):
    tube(g, "StlD", [(0, 0, 0), (0, 0, 2.6)], .5, .4, 10)
    for i in range(4):
        slab(g, "StlD", RZ(i * PI / 2) @ AT(1.1, 0, 0), 2, .5, .4, .06)
    gear(g, "Rst", AT(0, 0, 2.6), 3.3, .4, 16, "Stl")
    lathe(g, "Stl", AT(0, 0, 3.0), [(2.6, 0), (2.6, .08)], 24)
    for i, a in enumerate((.6, 2.2, 3.7, 5.3)):
        x, y = cos(a) * 4.7, sin(a) * 4.7
        lathe(g, ("Rst", "Stl")[i % 2], AT(x, y, 0), [(.95, 0), (1.05, .2), (.95, .9), (1.05, 1.5), (.95, 1.7)], 13)
        lathe(g, "Canv", AT(x, y, 1.68), [(.95, 0), (.9, .3), (.3, .36)], 13)
    lathe(g, "Stl", AT(-.9, .5, 3.06), [(.3, 0), (.34, .7), (.28, .7)], 9)
    lathe(g, "Bulb", AT(.7, .3, 3.06), [(.2, .2), (.3, .5), (.1, .8)], 8)
    lathe(g, "StlD", AT(.7, .3, 3.06), [(.45, 0), (.4, .2)], 9)


def n_bed(g):
    """이층 쇠 침대"""
    for x in (-2.3, 2.3):
        for y in (-7.6, -.4):
            tube(g, "StlD", [(x, y, 0), (x, y, 8.4)], .2, .2, 8)
            lathe(g, "Haz", AT(x, y, 8.3), [(.28, 0), (.2, .3), (.03, .4)], 8)
    for z in (1.5, 5.2):
        for x in (-2.3, 2.3):
            tube(g, "Stl", [(x, -7.6, z), (x, -.4, z)], .17, .17, 7)
        for i in range(6):
            tube(g, "Stl", [(-2.3, -7 + i * 1.2, z), (2.3, -7 + i * 1.2, z)], .1, .1, 6)
        slab(g, "Canv", AT(0, -4, z + .1), 4.4, 7, .7, .2)
        slab(g, ("CBlu", "Rst")[z > 4] if z < 4 else "CRed", AT(0, -5.2, z + .5), 4.6, 4, .5, .2)
        pillow(g, "Wht2", 0, -1.4, z + .7, 3, 1.3, .6)
    for i in range(5):
        tube(g, "Haz", [(2.5, -6.4, 1.2 + i * 1.1), (2.5, -5, 1.2 + i * 1.1)], .1, .1, 6)
    for y in (-6.4, -5):
        tube(g, "Haz", [(2.5, y, 0), (2.5, y, 6.4)], .12, .12, 6)


def n_lamp(g):
    """쇠그물 갓 작업등"""
    for i in range(6):
        lathe(g, "StlD", AT(0, 0, -.3 - i * .42) @ RZ(i % 2 * 1.57) @ RX(PI / 2), [(.12, -.07), (.24, -.06), (.24, .06), (.12, .07)], 8)
    lathe(g, "Stl", AT(0, 0, -4.0), [(1.7, 0), (1.6, .14), (.7, .9), (.4, 1.2), (.3, 1.5)], 16)
    lathe(g, "Haz", AT(0, 0, -4.06), [(1.72, 0), (1.76, .1), (1.72, .2)], 16)
    lathe(g, "Bulb", AT(0, 0, -4.7), [(.05, 0), (.5, .3), (.5, .7), (.25, 1.1)], 11)
    for i in range(8):
        a = i * PI / 4
        tube(g, "StlD", [(cos(a) * 1.3, sin(a) * 1.3, -3.9), (cos(a) * 1.05, sin(a) * 1.05, -4.7), (0, 0, -5.3)], .05, .05, 4)
    lathe(g, "StlD", AT(0, 0, -4.7), [(1.02, 0), (1.1, .05), (1.02, .1)], 14)


def n_wall(g):
    tube(g, "Cop", [(-1.6, -.4, 1.2), (.2, -.4, 1.2), (.2, -.4, .3)], .18, .18, 8)
    for x in (-1.6, -.5):
        lathe(g, "Br", AT(x, -.4, 1.2) @ RY(PI / 2), [(.3, -.12), (.3, .12)], 9)
    lathe(g, "CRed", AT(-1.05, -.75, 1.2) @ RX(PI / 2), [(.5, 0), (.55, .06), (.5, .12), (.36, .12), (.36, 0)], 12)
    lathe(g, "StlD", AT(.2, -.4, 0), [(.3, 0), (.44, .3)], 9)
    lathe(g, "Bulb", AT(.2, -.4, -.9), [(.05, 0), (.34, .24), (.34, .6), (.2, .9)], 9)
    for i in range(5):
        a = i * 1.257
        tube(g, "StlD", [(.2 + cos(a) * .4, -.4 + sin(a) * .36, .1), (.2 + cos(a) * .44, -.4 + sin(a) * .36, -.6), (.2, -.4, -1.1)], .045, .045, 4)


def n_rug(g):
    slab(g, "StlD", AT(0, 0, 0), 9, 5, .06, .02)
    for i in range(17):
        slab(g, "Stl", AT(-4 + i * .5, 0, .05), .14, 4.6, .1, .02)
    for i in range(4):
        slab(g, "Stl", AT(0, -1.8 + i * 1.2, .06), 8.6, .14, .1, .02)
    for s in (-1, 1):
        for i in range(9):
            slab(g, ("Haz", "BlkD")[i % 2], AT(-4 + i, s * 2.45, .04), 1, .3, .14, .02)


def n_hearth(g):
    """보일러 난로: 배불뚝이 몸, 압력계, 굽은 연통"""
    for a in range(4):
        slab(g, "StlD", RZ(a * PI / 2 + PI / 4) @ AT(1.7, 0, 0), .8, .5, .9, .1) if 0 else slab(g, "StlD", AT(cos(a * PI / 2 + PI / 4) * 1.6, -2.3 + sin(a * PI / 2 + PI / 4) * 1.6, 0), .6, .6, .9, .1)
    lathe(g, "Rst", AT(0, -2.3, .8), [(1.7, 0), (2.2, .5), (2.4, 1.8), (2.1, 3.2), (1.3, 4.1), (.9, 4.4)], 18)
    for z, r in ((1.2, 2.36), (3.4, 2.24)):
        lathe(g, "Stl", AT(0, -2.3, z), [(r, 0), (r + .12, .06), (r + .12, .34), (r, .4)], 18)
    slab(g, "StlD", AT(0, -4.6, 1.6), 1.9, .4, 1.6, .1)
    for i in range(4):
        slab(g, "Hot", AT(-.6 + i * .4, -4.82, 1.9), .22, .1, 1.0, .03)
    lathe(g, "Wht2", AT(1.1, -4.0, 4.2) @ RX(PI / 2), [(.5, 0), (.5, .2)], 12)
    lathe(g, "Br", AT(1.1, -4.0, 4.2) @ RX(PI / 2), [(.6, -.4), (.6, .22), (.48, .24)], 12)
    tube(g, "StlD", [(0, -2.3, 5), (0, -2.3, 7.6), (0, -1.6, 8.6), (0, .1, 8.7)], .8, .8, 12)
    for z in (5.6, 7.2):
        lathe(g, "Haz", AT(0, -2.3, z), [(.8, 0), (.92, .05), (.92, .3), (.8, .35)], 12)
    tube(g, "Cop", [(2.1, -2.3, 3), (3, -2.3, 3), (3, -2.3, .1)], .2, .2, 8)


def n_cart(g):
    """광차를 잘라 만든 긴 의자"""
    C.loft(g, "Rst", I4, [[V((x * a, y * b - 1.6, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for a, b, z in ((2.6, 1.0, .9), (3.3, 1.5, 3.4), (3.4, 1.6, 3.4), (3.4, 1.6, 3.6), (3.2, 1.4, 3.6), (2.8, 1.2, 2.2))])
    bx(g, "Canv", -2.7, 2.7, -2.8, -.4, 1.8, 2.4)
    slab(g, "CRed", AT(-1.4, -1.6, 2.4), 2.5, 2.3, .4, .16)
    slab(g, "CBlu", AT(1.4, -1.6, 2.4), 2.5, 2.3, .4, .16)
    slab(g, "Rst", AT(0, -3.05, .9), 5, .3, 1.1, .06)
    for x in (-1.8, 1.8):
        for y in (-2.9, -.3):
            lathe(g, "StlD", AT(x, y, .8) @ RX(PI / 2), [(.8, -.16), (.8, .1), (.92, .12), (.92, .2), (.2, .24)], 14)
        tube(g, "Stl", [(x, -3, .8), (x, -.2, .8)], .16, .16, 7)
    for x in (-2.8, 2.8):
        riv(g, AT(0, -3.24, 3.0), 5.4, 7)


def n_anvil(g):
    for s in (-1, 1):
        for y in (-.8, .8):
            slab(g, "TimD", AT(s * 1.2, y, 0), .8, .8, 1.8, .05)
    slab(g, "Tim", AT(0, 0, 1.5), 3.8, 2.6, .4, .06)
    slab(g, "Stl", AT(0, 0, 1.9), 2.6, 1.6, .2, .04)                                                     # 레일 토막 모루
    slab(g, "Stl", AT(0, 0, 2.1), 3.8, .5, .8, .05)
    slab(g, "Stl", AT(0, 0, 2.8), 3.8, 1.2, .5, .1)
    hammer(g, AT(1, -.9, 3.3) @ RY(1.4), 1)
    gear(g, "Rst", AT(-2.6, .6, .1), 1.1, .3, 10)


def n_safe(g):
    """둥근 강철 금고 문(벽에 붙는다)"""
    slab(g, "StlD", AT(0, -.4, 0), 9, .9, 9.4, .1)
    for a in range(16):
        q = a * PI / 8
        slab(g, "Stl", AT(cos(q) * 3.9, -.9, 4.7 + sin(q) * 3.9) @ RY(PI / 2 - q), 1.45, .8, .9, .06)
    lathe(g, "Stl", AT(0, -.8, 4.7) @ RX(PI / 2), [(3.5, 0), (3.5, .7), (3.1, .9), (3.1, 1.1), (.9, 1.3)], 28)
    lathe(g, "Haz", AT(0, -1.75, 4.7) @ RX(PI / 2), [(2.6, 0), (2.7, .1), (2.6, .2), (2.3, .2), (2.3, 0)], 26)
    for i in range(6):
        q = i * PI / 3
        tube(g, "Br", [(0, -2.4, 4.7), (cos(q) * 1.8, -2.4, 4.7 + sin(q) * 1.8)], .16, .14, 7)
        lathe(g, "Br", AT(cos(q) * 1.9, -2.4, 4.7 + sin(q) * 1.9), [(.05, -.3), (.3, -.1), (.3, .1), (.05, .3)], 8)
        slab(g, "StlD", AT(cos(q + .5) * 2.9, -1.8, 4.7 + sin(q + .5) * 2.9) @ RY(-q - .5), 1.2, .4, .5, .06)
    lathe(g, "Br", AT(0, -1.9, 4.7) @ RX(PI / 2), [(.7, 0), (.7, .6), (.3, .8)], 14)


def n_still(g):
    """구리 솥 증류기: 관과 밸브"""
    slab(g, "StlD", AT(0, -1.5, 0), 7, 2.8, .6, .06)
    lathe(g, "Cop", AT(-2, -1.5, .6), [(1.2, 0), (1.4, 1.2), (1.3, 2.4), (.6, 3.2), (.45, 4.2)], 16)
    for z in (1.0, 2.6):
        lathe(g, "Br", AT(-2, -1.5, z), [(1.38, 0), (1.46, .06), (1.46, .24), (1.38, .3)], 16)
    tube(g, "Cop", [(-2, -1.5, 4.6), (-1.6, -1.5, 5.8), (0, -1.5, 6), (1.4, -1.5, 5.4), (1.6, -1.5, 4)], .3, .22, 9)
    lathe(g, "Stl", AT(1.7, -1.5, .6), [(1.2, 0), (1.2, 3.2), (.9, 3.4)], 14)
    lathe(g, "Gl", AT(1.7, -1.5, 1.2), [(1.24, 0), (1.24, 1.2)], 14)
    lathe(g, "Brew", AT(1.7, -1.5, 1.25), [(1.22, 0), (1.22, .6)], 14)
    lathe(g, "CRed", AT(.2, -2.1, 3.2) @ RX(PI / 2), [(.5, 0), (.56, .07), (.5, .14), (.34, .14), (.34, 0)], 12)
    tube(g, "Stl", [(-.9, -1.9, 2), (.2, -1.9, 2.4), (.2, -1.9, 3.2)], .13, .13, 6)
    for i in range(3):
        bottle(g, 2.9, -2.4 + i * .9, .6, ("Ore", "Haz", "Gl")[i], .3, 1.2, "StlD")


# ================================================================ 사막: 흙벽감과 놋등
def star8(g, m, M, r, t):
    C.loft(g, m, M, [[V((cos(i * PI / 8) * r * (1 if i % 2 == 0 else .7), sin(i * PI / 8) * r * (1 if i % 2 == 0 else .7), z)) for i in range(16)] for z in (0, t)])


def s_counter(g):
    C.loft(g, "Clay", I4, [[V((a * w, b * d, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, d, z in ((6, 1.5, 0), (5.7, 1.3, .8), (5.7, 1.3, 3.2), (5.9, 1.45, 3.6), (5.9, 1.45, 3.9))])
    for i in range(9):
        M = AT(-4.8 + i * 1.2, -1.34, 1.9)
        slab(g, ("TilB", "TilW")[i % 2], M @ AT(0, 0, -.55), 1.1, .12, 1.1, .03)
        star8(g, ("TilW", "TilB")[i % 2], M @ RX(PI / 2), .42, .12)
    for z in (1.0, 2.65):
        slab(g, "Bra", AT(0, -1.36, z), 11, .1, .16, .02)
    cloth(g, "Rug1", -2.4, 2.4, -1.5, 1.4, 4.02, 0, .1, 2)
    slab(g, "Rug1", AT(0, -1.52, 2.6), 4.8, .1, 1.5, .02)
    for i in range(12):
        tube(g, "Rug3", [(-2.3 + i * .42, -1.56, 2.6), (-2.3 + i * .42, -1.56, 2.2)], .05, .03, 4)
    lathe(g, "Bra", AT(-4.2, 0, 3.9), [(.5, 0), (.7, .5), (.55, 1.1), (.2, 1.5), (.3, 1.8)], 12)
    tube(g, "Bra", [(-3.6, 0, 4.4), (-3, 0, 4.9), (-2.8, 0, 5.4)], .12, .06, 6)
    for i in range(4):
        lathe(g, ("HbC", "Och", "HbA", "Rug1")[i], AT(2.8 + i * .85, .2, 3.9), [(.4, 0), (.4, .3), (.02, .9)], 10)


def s_shelf(g):
    """벽에 판 아치 벽감 여섯"""
    bx(g, "Clay", -4.4, 4.4, -.35, 0, 0, 9.6)
    bx(g, "ClayD", -4.6, 4.6, -1.7, 0, 0, .7)
    for x in (-4.3, -1.45, 1.45, 4.3):
        bx(g, "ClayL", x - .3, x + .3, -1.6, 0, .7, 9.4)
    rnd = random.Random(6)
    for j, z in enumerate((.7, 3.6, 6.5)):
        for i in range(3):
            x = -2.88 + i * 2.88
            for k in range(7):                                                                        # 아치
                a = PI * (k + .5) / 7
                slab(g, "ClayL", AT(x + cos(a) * 1.35, -.95, z + 1.45 + sin(a) * .95) @ RY(PI / 2 - a), .75, 1.3, .5, .05)
            bx(g, ("Clay", "TilB")[(i + j) % 2], x - 1.4, x + 1.4, -.42, -.3, z, z + 2.6)
            k = rnd.randrange(4)
            if k == 0:
                P.jar(g, x, -.95, z, .7, 1.7, "ClayD")
            elif k == 1:
                for q in range(3):
                    lathe(g, ("Rug1", "Rug2", "Rug3")[q], AT(x - .7 + q * .7, -1.5, z + .34) @ RX(-PI / 2), [(.32, 0), (.32, 1.1)], 9)
            elif k == 2:
                lathe(g, "Bra", AT(x, -.95, z), [(.45, 0), (.7, .5), (.3, 1.1), (.14, 1.5), (.24, 1.7)], 12)
            else:
                for q in range(3):
                    bottle(g, x - .6 + q * .6, -1, z, ("GlP", "TilB", "Och")[q], .26, 1.0 + q * .2)
        bx(g, "ClayD", -4.5, 4.5, -1.65, 0, z + 2.6, z + 2.9)


def s_table(g):
    for a in range(6):
        q = a * PI / 3
        tube(g, "TimD", [(cos(q) * 1.4, sin(q) * 1.4, 0), (cos(q + .6) * 1.1, sin(q + .6) * 1.1, 1.4)], .14, .14, 6)
    lathe(g, "Bra", AT(0, 0, 1.4), [(2.0, 0), (2.4, .1), (2.45, .26), (2.3, .26), (2.2, .16)], 26)
    star8(g, "BraD", AT(0, 0, 1.56), 1.4, .03)
    lathe(g, "Bra", AT(0, 0, 1.6), [(.4, 0), (.7, .5), (.4, 1), (.14, 1.3), (.2, 1.6), (.03, 1.8)], 12)
    tube(g, "Bra", [(.6, 0, 2), (1.2, 0, 2.4), (1.4, 0, 2.9)], .1, .05, 6)
    for i in range(3):
        bowl(g, cos(i * 2.1 + 1) * 1.5, sin(i * 2.1 + 1) * 1.5, 1.6, "TilB", .3)
    for i in range(6):
        a = i * PI / 3 + .3
        pillow(g, ("Rug1", "Rug2", "Prp", "Rug3")[i % 4], cos(a) * 4.2, sin(a) * 4.2, 0, 2.3, 2.3, .95, a)
        lathe(g, "Rug3", AT(cos(a) * 4.2, sin(a) * 4.2, .9), [(.2, 0), (.05, .12)], 8)


def s_bed(g):
    """휘장 드리운 낮은 평상"""
    slab(g, "ClayD", AT(0, -4, 0), 6.4, 8, .8, .1)
    slab(g, "Rug2", AT(0, -4, .8), 5.8, 7.4, .7, .24)
    slab(g, "Rug1", AT(0, -5.4, 1.4), 6, 4, .3, .1)
    for i in range(4):
        star8(g, "Rug3", AT(-2.1 + 1.4 * i, -5.4, 1.68), .5, .05)
    for x, m in ((-1.9, "Rug3"), (0, "Prp"), (1.9, "Rug3")):
        pillow(g, m, x, -1, 1.4, 1.7, 1.2, 1.2)
    for x in (-3, 3):
        for y in (-7.7, -.3):
            tube(g, "Bra", [(x, y, .7), (x, y, 8)], .14, .14, 8)
            lathe(g, "Bra", AT(x, y, 8), [(.14, 0), (.34, .3), (.1, .6), (.02, 1)], 8)
    for y in (-7.7, -.3):
        cloth(g, "Prp", -3, 3, y - .3, y + .3, 8, .7, .12)
    cloth(g, "CWht", -3, 3, -7.6, -.4, 8.1, .9, .08)
    for x in (-3, 3):
        C.loft(g, "Prp", I4, [[V((x + a * w, -.6 + b * w, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, z in ((.5, .8), (.34, 2.6), (.18, 4), (.4, 6), (.5, 7.9))])
        lathe(g, "Bra", AT(x, -.6, 3.9), [(.26, 0), (.3, .12), (.26, .24)], 9)


def s_lamp(g):
    """뚫은 놋등 셋"""
    lathe(g, "Bra", AT(0, 0, -.3), [(.7, 0), (.5, .3)], 14)
    for i, (x, y, z, k) in enumerate(((-.9, .2, -2.6, 1), (.9, .4, -3.6, 1.15), (.1, -.9, -4.4, .8))):
        tube(g, "BraD", [(x * .4, y * .4, -.2), (x, y, z + 1.3 * k)], .05, .05, 4)
        lathe(g, "Bra", AT(x, y, z), [(.05, -1.5 * k), (.12, -1.2 * k), (.5 * k, -.9 * k), (.3 * k, -.85 * k)], 12)
        lathe(g, "Emb", AT(x, y, z - .85 * k), [(.4 * k, 0), (.78 * k, .7 * k), (.74 * k, 1.1 * k), (.3 * k, 1.6 * k)], 12)
        for j in range(8):
            a = j * PI / 4
            tube(g, "Bra", [(x + cos(a) * .46 * k, y + sin(a) * .46 * k, z - .9 * k), (x + cos(a + .2) * .86 * k, y + sin(a + .2) * .86 * k, z - .1 * k), (x + cos(a + .5) * .8 * k, y + sin(a + .5) * .8 * k, z + .3 * k), (x + cos(a + .8) * .3 * k, y + sin(a + .8) * .3 * k, z + .85 * k)], .08 * k, .06 * k, 4)
        for h, r in ((-.2, .88), (.3, .84)):
            lathe(g, "Bra", AT(x, y, z + h * k), [(r * k - .06, 0), (r * k + .03, .05), (r * k - .06, .12)], 14)
        lathe(g, "Bra", AT(x, y, z + .8 * k), [(.4 * k, 0), (.2 * k, .3 * k), (.06, .6 * k)], 10)


def s_wall(g):
    star8(g, "Bra", AT(0, -.02, 0) @ RX(PI / 2), 1.0, .12)
    star8(g, "BraD", AT(0, -.12, 0) @ RX(PI / 2), .66, .06)
    tube(g, "Bra", [(0, -.1, -.3), (0, -.8, -.5), (0, -.9, .1)], .1, .1, 6)
    lathe(g, "Emb", AT(0, -.9, .1), [(.2, 0), (.42, .4), (.34, .9), (.1, 1.2)], 10)
    for i in range(6):
        a = i * PI / 3
        tube(g, "Bra", [(cos(a) * .24, -.9 + sin(a) * .24, .1), (cos(a) * .48, -.9 + sin(a) * .48, .6), (0, -.9, 1.5)], .05, .04, 4)


def s_rug(g):
    slab(g, "Rug1", AT(0, 0, 0), 11, 6.6, .08, .02)
    slab(g, "Rug2", AT(0, 0, .02), 10, 5.6, .08, .02)
    slab(g, "Rug1", AT(0, 0, .04), 8.8, 4.4, .08, .02)
    for i in range(3):
        star8(g, "Rug3", AT(-2.8 + 2.8 * i, 0, .11), 1.25, .03)
        star8(g, "Rug2", AT(-2.8 + 2.8 * i, 0, .13), .8, .03)
    for i in range(20):
        for s in (-1, 1):
            tube(g, "Rug3", [(s * 5.5, -3.1 + i * .326, .04), (s * 6.1, -3.1 + i * .326, .03)], .05, .03, 4)
    for i in range(9):
        for s in (-1, 1):
            slab(g, "Rug3", AT(-4.4 + i * 1.1, s * 2.5, .09) @ RZ(PI / 4), .4, .4, .03, .01)


def s_hearth(g):
    """항아리 화덕(탄누르)"""
    C.loft(g, "ClayD", I4, [[V((a * w, -2.4 + b * w * .8, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, z in ((3.3, 0), (3.2, 1.2), (3.0, 1.4))])
    lathe(g, "Clay", AT(0, -2.4, 1.3), [(2.1, 0), (2.4, .8), (2.1, 2.2), (1.4, 3.2), (1.5, 3.5), (1.1, 3.5), (1.0, 2.8)], 18)
    lathe(g, "Emb", AT(0, -2.4, 4.2), [(1.1, 0), (.3, .1)], 14)
    for k in range(7):
        a = PI * (k + .5) / 7
        slab(g, "TilB" if k % 2 else "TilW", AT(cos(a) * 1.05, -4.4, 1.4 + sin(a) * 1.3) @ RY(PI / 2 - a), .5, .6, .4, .04)
    slab(g, "Hot", AT(0, -4.42, 1.3), 1.5, .3, 1.0, .3)
    lathe(g, "ClayL", AT(0, -2.4, 3.0), [(1.98, 0), (2.06, .1), (1.92, .3)], 18)
    C.loft(g, "Clay", I4, [[V((a * w, -.8 + b * d, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, d, z in ((2.6, .8, 1.3), (1.8, .75, 5.4), (1.1, .7, 7.6), (1.1, .7, 12))])
    for i in range(4):
        lathe(g, "Och", AT(2.2, -3.4 + i * .1, 1.5 + i * .16), [(.55, 0), (.6, .06), (.3, .15)], 10)


def s_jars(g):
    """물항아리 받침과 종려 잎"""
    slab(g, "TimD", AT(0, -1.6, 0), 6.4, 2.8, .9, .1)
    for i, (x, r, h, m) in enumerate(((-2, 1.2, 3.6, "Clay"), (.3, 1.35, 4.2, "ClayD"), (2.3, .95, 2.8, "ClayL"))):
        P.jar(g, x, -1.6, .8, r, h, m, i != 1)
        lathe(g, ("TilB", "TilW", "Rug1")[i], AT(x, -1.6, .8 + h * .42), [(r * .98, 0), (r * 1.02, .1), (r * 1.0, .4)], 16)
    for i in range(7):
        a = -1.2 + i * .42
        for k in (0, 1):
            pts = [(.3, -1.6, 4.8), (.3 + sin(a) * 1.6, -1.5 - k * .5, 7.4), (.3 + sin(a) * 3.6, -1.4 - k, 8 - abs(a) * 1.4)]
        tube(g, "HbA", pts, .07, .04, 4)
        for q in range(5):
            t = .3 + q * .15
            x, y, z = [pts[1][n] + (pts[2][n] - pts[1][n]) * (t * 1.4 - .4) for n in range(3)]
            slab(g, ("HbA", "LeafD")[q % 2], AT(x, y, z) @ RY(a + .5) @ RX(.4), .5, .06, 1.3, .02)


def s_anvil(g):
    C.loft(g, "ClayD", I4, [[V((a * w, b * w, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, z in ((1.7, 0), (1.35, .4), (1.35, 1.6), (1.6, 1.9))])
    for a in range(4):
        slab(g, "TilB", RZ(a * PI / 2) @ AT(0, -1.36, .6), 1.4, .1, .8, .03)
    anvil(g, 1.9, "BraD", s=1, turn=.3)
    hammer(g, AT(0, -.3, 3.9) @ RY(1.35) @ RZ(.5), .9)


def s_safe(g):
    """층층 타일 돈궤"""
    for i, (w, h, m) in enumerate(((5, 1.6, "Clay"), (4, 1.6, "ClayD"), (3, 1.7, "Clay"))):
        z = (0, 1.6, 3.2)[i]
        slab(g, m, AT(0, 0, z), w, w * .7, h, .06)
        n = 5 - i
        for k in range(n):
            star8(g, ("TilB", "Bra")[(k + i) % 2], AT(-w / 2 + w * (k + .5) / n, -w * .35 - .02, z + h / 2) @ RX(PI / 2), .36, .08)
        for s in (-1, 1):
            slab(g, "Bra", AT(s * (w / 2 - .12), 0, z), .3, w * .7 + .1, h, .03)
    lathe(g, "Bra", AT(0, 0, 4.9), [(1.2, 0), (1.3, .3), (.9, 1), (.2, 1.4), (.24, 1.7), (.02, 2.1)], 14)
    slab(g, "FeD", AT(0, -1.2, 3.6), .9, .3, 1.1, .08)


def s_still(g):
    """향료 절구와 놋 증류기"""
    slab(g, "Clay", AT(0, -1.5, 0), 7, 2.6, 2.4, .1)
    slab(g, "TilW", AT(0, -1.5, 2.4), 7.3, 2.9, .2, .05)
    for i in range(6):
        slab(g, ("TilB", "TilW")[i % 2], AT(-2.9 + i * 1.16, -2.84, .8), 1.06, .1, 1.1, .03)
    lathe(g, "Bra", AT(-1.8, -1.4, 2.6), [(.8, 0), (1.0, .6), (.7, 1.5), (.3, 2), (.5, 2.3), (.7, 2.8), (.4, 3.4), (.05, 3.7)], 14)
    tube(g, "Bra", [(-1.4, -1.4, 5.4), (0, -1.4, 5), (1, -1.4, 3.8)], .16, .1, 7)
    lathe(g, "GlP", AT(1.1, -1.4, 2.6), [(.3, 0), (.6, .4), (.5, .9), (.2, 1.2)], 11)
    for i in range(5):
        lathe(g, ("HbC", "Och", "HbA", "Rug1", "Rug3")[i], AT(2.1 + (i % 3) * .55, -2.2 + (i // 3) * 1.0, 2.6), [(.26, 0), (.26, .24), (.02, .66)], 9)
    lathe(g, "BraD", AT(-3, -2.1, 2.6), [(.3, 0), (.5, .7), (.42, .7), (.2, .2)], 10)
    tube(g, "Bra", [(-3, -2.1, 2.8), (-2.7, -2.3, 4)], .1, .13, 6)


# ================================================================ 성역: 흰 돌과 촛불
def rune(g, M, w, h, n, seed=1):
    r = random.Random(seed)
    for i in range(n):
        x = -w / 2 + w * (i + .5) / n
        for k in range(3):
            q = r.random()
            slab(g, "Rune", M @ AT(x + (q - .5) * w / n * .4, 0, h * (k + .15) / 3) @ RY((q - .5) * 1.6), .09, .06, h / 3.6, .01)


def t_counter(g):
    for x in (-4.4, 0, 4.4):
        C.loft(g, "MarD", I4, [[V((x + a * w, b * w * 1.05, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, z in ((1.2, 0), (1.2, .4), (.8, .8), (.8, 2.6), (1.2, 3.1))])
    for x in (-2.2, 2.2):
        slab(g, "Mar", AT(x, .1, .4), 3, 1.1, 2.6, .05)
        rune(g, AT(x, -.48, .9), 2.4, 1.5, 6, int(x * 3 + 9))
    slab(g, "MarL", AT(0, 0, 3.1), 11.8, 2.9, .5, .14)
    slab(g, "Mar", AT(0, 0, 3.6), 11, 2.4, .3, .06)
    cloth(g, "Blu", -1.6, 1.6, -1.5, 1.4, 3.94, 0, .06, 2)
    slab(g, "Blu", AT(0, -1.5, 2.2), 3.2, .08, 1.74, .02)
    slab(g, "Parch", AT(0, 0, 4.0) @ RX(.1), 1.9, 1.3, .12, .03)
    for x, h in ((-4.6, 1.2), (-4.0, .8), (4.7, 1.4)):
        candle(g, x, .3, 3.9, h)


def t_shelf(g):
    bx(g, "MarD", -4, 4, -.4, 0, 0, 9)
    for x in (-3.9, 0, 3.9):
        slab(g, "Mar", AT(x, -.85, 0), .7, 1.7, 9, .08)
        slab(g, "MarL", AT(x, -.9, 8.7), 1.1, 2, .6, .1)
    rnd = random.Random(2)
    for j, z in enumerate((.3, 2.3, 4.3, 6.3)):
        slab(g, "MarL", AT(0, -.85, z), 7.6, 1.6, .24, .04)
        for i in (-1, 1):
            k = (j + (i > 0)) % 3
            if k == 0:                                                                                # 두루마리
                for q in range(7):
                    lathe(g, ("Parch", "CWht")[q % 2], AT(i * 1.95 - 1.2 + (q % 4) * .72 + (q > 3) * .36, -1.5, z + .56 + (q > 3) * .6) @ RX(-PI / 2), [(.32, 0), (.32, 1.2)], 9)
            elif k == 1:                                                                              # 책
                x = i * 1.95 - 1.3
                while x < i * 1.95 + 1.2:
                    w = .26 + rnd.random() * .2
                    slab(g, rnd.choice(("Blu", "BluL", "Parch", "StD")), AT(x, -.9, z + .24), w, 1, 1.0 + rnd.random() * .5, .03)
                    x += w + .03
            else:
                slab(g, "Mar", AT(i * 1.95, -.8, z + .24) @ RX(-.12), 1.8, .24, 1.5, .06)
                rune(g, AT(i * 1.95, -.98, z + .5) @ RX(-.12), 1.2, .9, 3, j * 5 + i)


def t_table(g):
    lathe(g, "MarD", I4, [(1.5, 0), (1.5, .3), (.7, .8), (.7, 2), (1.4, 2.6)], 14)
    lathe(g, "MarL", AT(0, 0, 2.5), [(2.9, 0), (3.1, .14), (3.1, .4), (2.9, .5)], 26)
    lathe(g, "Rune", AT(0, 0, 2.98), [(2.2, 0), (2.24, .04), (2.04, .04), (2.04, 0)], 30)
    for i in range(8):
        a = i * PI / 4
        slab(g, "Rune", AT(cos(a) * 1.7, sin(a) * 1.7, 2.98) @ RZ(a), .5, .1, .04, .01)
    for k in range(3):                                                                               # 둥글게 휜 돌 걸상
        for i in range(5):
            a = k * 2.094 + .3 + i * .27
            slab(g, ("Mar", "MarL")[i % 2], AT(cos(a) * 4.9, sin(a) * 4.9, 1.2) @ RZ(a), 1.5, 1.36, .4, .06)
            if i in (0, 4):
                slab(g, "MarD", AT(cos(a) * 4.9, sin(a) * 4.9, 0) @ RZ(a), 1.1, .7, 1.2, .06)
    candle(g, .2, .1, 3.0, 1.2, .26)
    candle(g, -.4, .5, 3.0, .7, .2)


def t_bed(g):
    slab(g, "MarD", AT(0, -4, 0), 5.4, 8, .9, .1)
    slab(g, "Mar", AT(0, -4, .9), 5, 7.6, .4, .08)
    slab(g, "CWht", AT(0, -4, 1.3), 4.6, 7.2, .7, .28)
    slab(g, "BluL", AT(0, -5.4, 1.8), 4.9, 4.4, .4, .16)
    slab(g, "Blu", AT(0, -3.5, 2.06), 4.9, .9, .2, .06)
    pillow(g, "CWht", 0, -1.4, 1.9, 3.2, 1.4, .7)
    for i in range(9):
        a = PI * (i + .5) / 9
        slab(g, ("MarL", "Mar")[i % 2], AT(cos(a) * 2.4, -.35, 3 + sin(a) * 2.6) @ RY(PI / 2 - a), 1.05, .7, .7, .08)
    bx(g, "MarD", -2.3, 2.3, -.35, -.1, .9, 4.4)
    for s in (-1, 1):
        slab(g, "Mar", AT(s * 2.4, -.35, 0), .7, .7, 3.1, .08)
    rune(g, AT(0, -.42, 3.2), 2.6, 1.2, 5, 4)


def t_lamp(g):
    """촛불을 얹은 은 고리 두 겹"""
    for i in range(3):
        a = i * 2.094
        tube(g, "Sil", [(0, 0, 0), (cos(a) * 2.3, sin(a) * 2.3, -3.2)], .05, .05, 4)
        tube(g, "Sil", [(cos(a) * 1.2, sin(a) * 1.2, -1.7), (cos(a) * 1.2, sin(a) * 1.2, -2.2)], .05, .05, 4)
    for r, z, n in ((2.3, -3.4, 9), (1.2, -2.3, 5)):
        lathe(g, "Sil", AT(0, 0, z), [(r - .14, 0), (r + .1, 0), (r + .14, .3), (r - .1, .3)], 28)
        for i in range(n):
            a = i * 2 * PI / n
            lathe(g, "Sil", AT(cos(a) * r, sin(a) * r, z + .3), [(.12, 0), (.34, .14), (.3, .16)], 9)
            candle(g, cos(a) * r, sin(a) * r, z + .42, .6 + i % 3 * .16, .16)


def t_wall(g):
    for i in range(7):
        a = PI * (i + .5) / 7
        slab(g, "MarL", AT(cos(a) * .95, -.25, .6 + sin(a) * 1.1) @ RY(PI / 2 - a), .56, .5, .4, .04)
    bx(g, "MarD", -.85, .85, -.12, 0, -.7, 1.5)
    slab(g, "Mar", AT(0, -.5, -.9), 2.2, 1.1, .3, .06)
    candle(g, 0, -.55, -.6, 1.0, .22)
    candle(g, .5, -.6, -.6, .6, .16)


def t_rug(g):
    slab(g, "Blu", AT(0, 0, 0), 14, 4.4, .08, .02)
    slab(g, "BluL", AT(0, 0, .02), 13.4, 3.6, .08, .02)
    slab(g, "Blu", AT(0, 0, .04), 13.0, 3.0, .08, .02)
    for i in range(5):
        M = AT(-5 + i * 2.5, 0, .12)
        star8(g, "BluL", M, .8, .03)
        slab(g, "Sil", M @ AT(1.25, 0, 0) @ RZ(PI / 4), .4, .4, .03, .01)


def t_hearth(g):
    """기둥 위 넓은 그릇에 이는 흰 불"""
    lathe(g, "MarD", AT(0, -2.4, 0), [(1.7, 0), (1.7, .5), (.8, 1), (.7, 2.4), (1.2, 3)], 16)
    lathe(g, "MarL", AT(0, -2.4, 3), [(.8, 0), (2, .5), (2.5, 1.2), (2.5, 1.5), (2.2, 1.5), (1.6, .9)], 22)
    lathe(g, "Sil", AT(0, -2.4, 3.8), [(2.3, 0), (2.44, .1), (2.4, .3)], 22)
    for i, (x, y, h, r) in enumerate(((0, 0, 3.2, .9), (.9, .3, 2, .6), (-.8, .5, 2.2, .6), (.1, -.9, 1.8, .6))):
        lathe(g, "Rune" if i % 2 else "Fl", AT(x, -2.4 + y, 4), [(r * .5, 0), (r, h * .24), (r * .5, h * .6), (.02, h)], 8)
    for i in range(3):
        slab(g, ("MarD", "Mar", "MarL")[i], AT(0, -2.4, -.05), 6 - i * .8, 4.6 - i * .6, .2 + i * .18, .06)


def t_stele(g):
    """새긴 판: 푸른 글이 스민 돌"""
    slab(g, "MarD", AT(0, -1, 0), 5, 2, .7, .12)
    C.loft(g, "Mar", I4, [[V((x, -1 + y, z)) for x, z in ((-1.9, .7), (-2.1, 5), (-1.6, 8.2), (.4, 9), (1.8, 7.8), (2.1, 4.6), (1.9, .7))] for y in (-.4, .4)])
    for r in range(5):
        rune(g, AT(0, -1.44, 1.5 + r * 1.3), 3.0 - (r > 3) * .8, .9, 6, r * 7 + 2)
    for s in (-1, 1):
        candle(g, s * 2.1, -1.5, .7, .8 + (s > 0) * .4)


def t_bench(g):
    """무릎 꿇는 긴 의자"""
    slab(g, "Mar", AT(0, -1, 2.0), 8, 1.7, .4, .08)
    for x in (-3.4, 0, 3.4):
        C.loft(g, "MarD", I4, [[V((x + a * .5, -1 + b * w, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, z in ((.8, 0), (.5, .6), (.5, 1.5), (.8, 2))])
    slab(g, "Mar", AT(0, -.15, 2.3) @ RX(-.1), 8, .4, 2.6, .08)
    slab(g, "MarL", AT(0, -.0, 4.8), 8.4, .7, .3, .08)
    slab(g, "MarD", AT(0, -2.9, 0), 8, .9, .7, .1)
    slab(g, "Blu", AT(0, -2.9, .68), 7.6, .84, .24, .1)
    for x in (-2, 2):
        slab(g, "BluL", AT(x, -1, 2.36), 3.4, 1.4, .16, .06)


def t_anvil(g):
    lathe(g, "MarD", I4, [(1.6, 0), (1.6, .3), (1.1, .6), (1.1, 1.6), (1.5, 2)], 12)
    lathe(g, "Rune", AT(0, 0, 1.0), [(1.12, 0), (1.16, .05), (1.12, .1)], 18)
    anvil(g, 2, "Sil", s=1.05, turn=.15)
    hammer(g, AT(-1.7, -1.1, .05) @ RY(.5), 1)


def t_safe(g):
    """봉인된 정육면체: 띠 사이로 푸른 금"""
    slab(g, "MarD", AT(0, 0, 0), 5, 5, .7, .12)
    slab(g, "MarL", AT(0, 0, .7), 4.2, 4.2, .4, .08)
    slab(g, "Mar", AT(0, 0, 1.3), 3.8, 3.8, 3.8, .2)
    for sd in range(4):
        M = RZ(sd * PI / 2)
        slab(g, "Rune", M @ AT(0, -1.92, 1.6), .14, .08, 3.2, .02)
        slab(g, "Rune", M @ AT(0, -1.92, 3.1), 3.2, .08, .14, .02)
        lathe(g, "Sil", M @ AT(0, -1.94, 3.17) @ RX(PI / 2), [(.8, 0), (.8, .16), (.5, .24), (.1, .26)], 16)
        rune(g, M @ AT(0, -2.14, 2.7), .7, .9, 3, sd)
        slab(g, "Sil", M @ AT(-1.8, -1.8, 1.2) @ RZ(PI / 4), .5, .5, 4, .06)


def t_still(g):
    """성수반: 물이 고인 흰 그릇과 은 주전자"""
    lathe(g, "MarD", AT(0, -1.8, 0), [(1.5, 0), (1.5, .4), (.7, .9), (.7, 2), (1.3, 2.7)], 14)
    lathe(g, "MarL", AT(0, -1.8, 2.6), [(1, 0), (2.2, .5), (2.4, 1), (2.1, 1), (1.6, .6)], 20)
    lathe(g, "Rune", AT(0, -1.8, 3.4), [(2.02, 0), (1.9, .04), (.2, .05)], 20)
    for x in (-3.4, 3.4):
        slab(g, "Mar", AT(x, -1.2, 0), 1.7, 1.7, 3, .08)
        slab(g, "MarL", AT(x, -1.2, 3), 2.1, 2.1, .3, .06)
    lathe(g, "Sil", AT(-3.4, -1.2, 3.3), [(.45, 0), (.7, .6), (.3, 1.3), (.22, 1.6), (.4, 1.9)], 12)
    tube(g, "Sil", [(-2.8, -1.2, 3.9), (-2.3, -1.2, 4.6)], .12, .06, 6)
    for i in range(3):
        bottle(g, 2.9 + i * .5, -1.3 + i % 2 * .4, 3.3, ("Rune", "BluL", "Sil")[i], .24, .9 + i * .16)


# ================================================================ 절화: 있는 소품에 없는 것만
def j_forge(g):
    """황토 가마 화덕과 손풀무"""
    slab(g, "StD", AT(0, -2.4, -.05), 9, 5, .7, .14)
    C.loft(g, "Mud", I4, [[V((-1.2 + a * w, -2.3 + b * d, z)) for a, b in ((-1, -1), (-.4, -1.12), (.4, -1.12), (1, -1), (1.1, 0), (1, 1), (-1, 1), (-1.1, 0))] for w, d, z in ((2.8, 2.1, .5), (2.6, 2, 2.8), (2.0, 1.6, 4.4), (1.3, 1.1, 5.6), (1.1, .9, 11.5))])
    for k in range(7):
        a = PI * (k + .5) / 7
        slab(g, ("BriR", "Bri")[k % 2], AT(-1.2 + cos(a) * 1.3, -4.4, 1.2 + sin(a) * 1.4) @ RY(PI / 2 - a), .7, .8, .5, .06)
    slab(g, "Hot", AT(-1.2, -4.42, .7), 1.9, .5, 1.6, .5)
    slab(g, "Pl", AT(3, -2.4, .7), 2.4, 3.6, 2.2, .06)                                                 # 풀무 궤
    for z in (1.1, 2.4):
        slab(g, "FeD", AT(3, -2.4, z), 2.5, 3.7, .2, .02)
    tube(g, "TimL", [(3, -4.2, 1.9), (3, -5.4, 1.9)], .12, .12, 6)
    slab(g, "TimD", AT(3, -5.4, 1.4), 1.4, .3, 1.0, .06)
    tube(g, "Ong", [(1.8, -2.4, 1.4), (1.0, -2.4, 1.3)], .4, .4, 8)


def j_anvil(g):
    lathe(g, "TimD", I4, [(1.5, 0), (1.35, .4), (1.3, 1.8)], 13)
    lathe(g, "FeD", AT(0, 0, 1.3), [(1.32, 0), (1.38, .05), (1.32, .3)], 13)
    slab(g, "Fe", AT(0, 0, 1.8), 2.1, 1.5, 1.3, .12)
    slab(g, "Hot", AT(.2, -.1, 3.1) @ RZ(.5), 2.6, .3, .16, .04)
    hammer(g, AT(-2, -.6, .1) @ RY(.55), 1)


def j_vault(g):
    """돈궤 방의 쇠창살 벽(벽에 붙이지 않고 방을 가른다). 폭 12"""
    slab(g, "ChrD", AT(0, 0, 0), 12, .9, .6, .06)
    slab(g, "ChrD", AT(0, 0, 9.4), 12, .9, .7, .06)
    slab(g, "Chr", AT(0, 0, 4.2), 12, 1.8, .4, .08)
    for i in range(6):
        slab(g, ("Pl", "PlD")[i % 2], AT(-5 + i * 2, 0, .6), 2.02, .6 - i % 2 * .08, 3.6, .04)
    for i in range(17):
        x = -5.8 + i * .725
        if abs(x) > 1.1:
            tube(g, "Fe", [(x, 0, 4.6), (x, 0, 9.4)], .13, .13, 6)
    for x in (-1.3, 1.3):
        slab(g, "ChrD", AT(x, 0, 4.6), .4, .8, 4.8, .05)
    slab(g, "ChrD", AT(0, 0, 7), 2.4, .8, .4, .05)
    for i in range(3):
        tube(g, "Fe", [(-.7 + i * .7, 0, 7.4), (-.7 + i * .7, 0, 9.4)], .13, .13, 6)
    for i in range(4):
        for k in range(4 - i % 3):
            lathe(g, ("Br", "BrD")[k % 2], AT(-4.6 + i * .9, -.5, 4.6 + k * .16), [(.36, 0), (.36, .14)], 12)
    slab(g, "Pap", AT(3.4, -.4, 4.62), 1.5, .9, .14, .03)


def j_map(g):
    """지부의 큰 지도 상: 낮은 다리, 산과 물을 새긴 판, 깃발 핀"""
    slab(g, "TimD", AT(0, 0, 2.2), 9, 6, .5, .08)
    for x in (-4, 4):
        for y in (-2.5, 2.5):
            slab(g, "TimD", AT(x, y, 0), .7, .7, 2.2, .06)
    slab(g, "Parch", AT(0, 0, 2.7), 8.2, 5.2, .1, .02)
    r = random.Random(5)
    for i in range(14):
        x, y = r.uniform(-3.6, 3.6), r.uniform(-2.1, 2.1)
        C.loft(g, ("Grn", "HbA", "StD")[i % 3], AT(x, y, 2.78) @ RZ(i), [[V((a * w, b * w, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, z in ((.5, 0), (.24, .3 + i % 4 * .12), (.04, .5 + i % 4 * .16))])
    tube(g, "CBlu", [(-3.8, -1, 2.83), (-1.5, .3, 2.83), (.8, -.4, 2.83), (3.9, .9, 2.83)], .12, .16, 5)
    for i, (x, y) in enumerate(((-2.4, 1.2), (.4, 1.5), (2.2, -1.3), (3, 1.6))):
        tube(g, "Br", [(x, y, 2.8), (x, y, 4)], .05, .05, 5)
        slab(g, ("CRed", "CBlu")[i % 2], AT(x + .35, y, 3.5), .7, .06, .5, .01)


def j_lamp(g):
    """여섯 모 종이등"""
    tube(g, "Rope", [(0, 0, 0), (0, 0, -1.6)], .07, .07, 5)
    for z, r in ((-1.7, .4), (-2.0, 1.25), (-4.4, 1.15)):
        lathe(g, "TimD", AT(0, 0, z), [(r, 0), (r, .22), (r * .8, .28)], 6)
    lathe(g, "Pap", AT(0, 0, -4.2), [(1.0, 0), (1.12, 1.1), (1.05, 2.2)], 6)
    lathe(g, "Glow", AT(0, 0, -3.6), [(.4, 0), (.5, .5), (.2, 1)], 6)
    for i in range(6):
        a = i * PI / 3
        tube(g, "TimD", [(cos(a) * 1.02, sin(a) * 1.02, -4.3), (cos(a) * 1.14, sin(a) * 1.14, -3.1), (cos(a) * 1.07, sin(a) * 1.07, -2)], .07, .07, 4)
        tube(g, "CRed", [(cos(a) * 1.15, sin(a) * 1.15, -4.4), (cos(a) * 1.15, sin(a) * 1.15, -5.3)], .07, .1, 4)


SET = {
    "W": dict(Counter=w_counter, Shelf=w_shelf, Table=w_table, Bed=w_bed, Lamp=w_lamp, Wall=w_wall, Rug=w_rug, Hearth=w_hearth, Tree=w_tree, Anvil=w_anvil, Safe=w_safe, Still=w_still),
    "M": dict(Counter=m_counter, Shelf=m_shelf, Table=m_table, Bed=m_bed, Lamp=m_lamp, Wall=m_wall, Rug=m_rug, Hearth=m_hearth, Trap=m_trap, Anvil=m_anvil, Safe=m_safe, Still=m_still),
    "N": dict(Counter=n_counter, Shelf=n_shelf, Table=n_table, Bed=n_bed, Lamp=n_lamp, Wall=n_wall, Rug=n_rug, Hearth=n_hearth, Cart=n_cart, Anvil=n_anvil, Safe=n_safe, Still=n_still),
    "S": dict(Counter=s_counter, Shelf=s_shelf, Table=s_table, Bed=s_bed, Lamp=s_lamp, Wall=s_wall, Rug=s_rug, Hearth=s_hearth, Jars=s_jars, Anvil=s_anvil, Safe=s_safe, Still=s_still),
    "T": dict(Counter=t_counter, Shelf=t_shelf, Table=t_table, Bed=t_bed, Lamp=t_lamp, Wall=t_wall, Rug=t_rug, Hearth=t_hearth, Stele=t_stele, Bench=t_bench, Anvil=t_anvil, Safe=t_safe, Still=t_still),
    "J": dict(Forge=j_forge, Anvil=j_anvil, Vault=j_vault, Map=j_map, Lamp=j_lamp),
}
KIT = {"R%s_%s" % (k, n): f for k, d in SET.items() for n, f in d.items()}
PREFIX = {"V%02d" % (i + 1): "V_" + n for i, n in enumerate(KIT)}


def look(k, out):
    """한 지역 물건을 늘어놓고 두 자리에서 찍는다"""
    import bpy
    from mathutils import Vector
    Z = A.Z
    Z.L.clear_scene()
    objs = []
    for i, (n, fn) in enumerate(SET[k].items()):
        g = Z.R.G("X")
        fn(g)
        mine, _ = Z.K.finish(g)
        t = sum(len(q.vertices) - 2 for o in mine for q in o.data.polygons)
        for o in mine:
            o.location += Vector(((i % 5) * 15 - 30, (i // 5) * 17 - 14, 12 if n == "Lamp" else 5 if n == "Wall" else 0))
        objs += mine
        print(k, n, "삼각형", t)
    s = bpy.context.scene
    s.render.engine = "BLENDER_WORKBENCH"
    d = s.display.shading
    d.light, d.color_type, d.show_cavity, d.show_shadows, d.shadow_intensity = "STUDIO", "MATERIAL", True, True, .4
    s.display.light_direction = (.4, .5, .75)
    s.world = bpy.data.worlds.new("w")
    s.world.color = (.3, .33, .38)
    d.background_type = "WORLD"
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    s.collection.objects.link(c)
    c.location, c.data.lens, c.data.clip_end = (4, -78, 42), 42, 5000
    c.rotation_euler = (Vector((0, 2, 2)) - c.location).to_track_quat("-Z", "Y").to_euler()
    s.camera, s.render.resolution_x, s.render.resolution_y = c, 1900, 1150
    s.render.filepath = os.path.join(out, k + ".png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if "look" in sys.argv:
        look(*sys.argv[-2:])
    else:
        A.ship(KIT, PREFIX, "RoomKit")
