# -*- coding: utf-8 -*-
"""
kalodor_furn.py — 칼로도르(지열지대) 가구·살림 틀. (2026-12-23)

사용자: "건물 내부 퀄리티는 못해도 설원 수준", "구조물, 가구 등에 디테일이 상당히 부족". 로마 살림을 화산 사람들이 고쳐 쓰는 모습.
단위 스터드(캐릭터 키 5), 원점 = 바닥 가운데(벽에 붙는 것은 등이 y = 0, 천장에 다는 것은 천장이 z = 0), 앞 = -y.
FURN[이름] = 짓는 함수(g). 건물 스크립트는 at(g, 이름, x, y, z, 돌림) 으로 메시 안에 바로 심고,
geo_*.py 는 P.kit("F_이름", …) 으로 놓는다(앞머리 표 = PREFIX).
돌리는 법: blender -b -P models/kalodor_furn.py [-- 이름 …]  → 미리보기 한 판 + KalodorFurn.fbx
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import hanok_lib as L  # noqa: E402
import roman_lib as R  # noqa: E402

R.PALETTE.update({
    "WoodLight": "#7A5C40", "Linen": "#B9AD97", "Leather": "#6A4630", "Herb": "#5E7040", "Bread": "#A97B45", "GlassGreen": "#5F9A86",
    "Parchment": "#C2AE86", "FabricBlue": "#3F4A5C", "FabricGold": "#9A7A3C", "Soot": "#232022", "Silver": "#9C9FA3",
})
PI = math.pi


# ---------------------------------------------------------------- 도형
def bx(g, m, x, y, z, w, d, h, b=0.05, rx=0.0, ry=0.0, rz=0.0):
    """모서리를 살짝 깎은 상자. (x, y) 가운데, z = 밑면"""
    bm = g[m].bm
    M = Matrix.Translation((x, y, z + h / 2)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rx, 4, "X")
    vs = bmesh.ops.create_cube(bm, size=1.0, matrix=M @ Matrix.Diagonal((w, d, h, 1)))["verts"]
    b = min(b, w * 0.3, d * 0.3, h * 0.3)
    if b > 0.012:
        bmesh.ops.bevel(bm, geom=list({e for v in vs for e in v.link_edges}), offset=b, segments=1, affect="EDGES")


def lathe(g, m, x, y, z, prof, seg=12):
    """돌림꼴. prof = [(반지름, 높이)…] 아래부터. 양 끝은 막는다"""
    vs, fs = [], []
    for r, h in prof:
        for k in range(seg):
            a = 2 * PI * k / seg
            vs.append((x + r * math.cos(a), y + r * math.sin(a), z + h))
    for i in range(len(prof) - 1):
        for k in range(seg):
            q = (k + 1) % seg
            fs.append((i * seg + k, i * seg + q, (i + 1) * seg + q, (i + 1) * seg + k))
    fs.append(tuple(reversed(range(seg))))
    fs.append(tuple(range((len(prof) - 1) * seg, len(prof) * seg)))
    g[m].add_mesh(vs, fs)


def rod(g, m, a, b, r, r1=None, seg=8):
    R.seg_cyl(g[m], a, b, r, r1, seg)


def ball(g, m, x, y, z, r, sz=None, seg=8):
    R.sphere(g[m], x, y, z, r, seg, max(4, seg // 2 + 1), sz)


def at(g, name, x, y, z=0.0, yaw=0.0, s=1.0):
    """가구를 (x, y, z) 에 yaw 도 돌려 심는다(0 = 앞이 -y)"""
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(s, 4)
    L.transformed(g, M, FURN[name])


# ---------------------------------------------------------------- 작은 살림
def jar(g, x, y, z, s=1.0, m="Terracotta"):
    lathe(g, m, x, y, z, [(.22 * s, 0), (.42 * s, .35 * s), (.46 * s, .7 * s), (.3 * s, 1.05 * s), (.16 * s, 1.2 * s), (.24 * s, 1.36 * s), (.24 * s, 1.44 * s)], 10)


def amphora(g, x, y, z, s=1.0, m="Terracotta", lean=0.0):
    lathe(g, m, x, y, z, [(.08 * s, 0), (.3 * s, .5 * s), (.52 * s, 1.2 * s), (.5 * s, 1.8 * s), (.2 * s, 2.3 * s), (.17 * s, 2.8 * s), (.27 * s, 2.86 * s), (.27 * s, 3 * s)], 10)
    for k in (-1, 1):
        rod(g, m, (x + k * .2 * s, y, z + 2.75 * s), (x + k * .52 * s, y, z + 2.45 * s), .06 * s, seg=6)
        rod(g, m, (x + k * .52 * s, y, z + 2.48 * s), (x + k * .44 * s, y, z + 1.85 * s), .06 * s, seg=6)


def flask(g, x, y, z, m="GlassGreen", s=1.0):
    lathe(g, m, x, y, z, [(.2 * s, 0), (.3 * s, .12 * s), (.28 * s, .4 * s), (.09 * s, .62 * s), (.09 * s, .9 * s), (.13 * s, .94 * s)], 8)
    lathe(g, "Leather", x, y, z + .92 * s, [(.08 * s, 0), (.1 * s, .14 * s)], 8)


def cup(g, x, y, z, m="Bronze"):
    lathe(g, m, x, y, z, [(.17, 0), (.05, .06), (.05, .2), (.17, .3), (.2, .52)], 8)


def plate(g, x, y, z, r=.42, m="Terracotta"):
    lathe(g, m, x, y, z, [(r * .55, 0), (r, .09), (r, .12)], 12)


def loaf(g, x, y, z, r=.4):
    lathe(g, "Bread", x, y, z, [(r * .9, 0), (r, .14), (r * .75, .32), (r * .2, .4)], 10)
    for k in range(4):
        a = PI * k / 4
        g["Leather"].obox(x, y, z + .37, r * 1.2, .035, .08, rz=a)


def candle(g, x, y, z, h=.6):
    lathe(g, "Bronze", x, y, z, [(.24, 0), (.24, .05), (.08, .09), (.08, .14)], 8)
    lathe(g, "Linen", x, y, z + .14, [(.075, 0), (.07, h)], 8)
    lathe(g, "Glow", x, y, z + .14 + h, [(.03, 0), (.06, .09), (.01, .24)], 6)


def scroll(g, x, y, z, ln=1.0, rz=0.0, m="Parchment"):
    c, s = math.cos(rz) * ln / 2, math.sin(rz) * ln / 2
    rod(g, m, (x - c, y - s, z + .13), (x + c, y + s, z + .13), .13, seg=8)
    rod(g, "WoodLight", (x - c * 1.22, y - s * 1.22, z + .13), (x + c * 1.22, y + s * 1.22, z + .13), .045, seg=6)
    rod(g, "Fabric", (x - c * .1, y - s * .1, z + .13), (x + c * .1, y + s * .1, z + .13), .145, seg=8)


def stool(g, x, y, z=0.0):
    lathe(g, "WoodLight", x, y, z + 1.5, [(.62, 0), (.7, .06), (.7, .2), (.62, .26)], 12)
    for k in range(3):
        a = 2 * PI * k / 3 + .4
        rod(g, "Wood", (x + .62 * math.cos(a), y + .62 * math.sin(a), z), (x + .4 * math.cos(a), y + .4 * math.sin(a), z + 1.52), .1, .09, 6)
    for k in range(3):
        a, b = 2 * PI * k / 3 + .4, 2 * PI * (k + 1) / 3 + .4
        rod(g, "Wood", (x + .54 * math.cos(a), y + .54 * math.sin(a), z + .55), (x + .54 * math.cos(b), y + .54 * math.sin(b), z + .55), .05, seg=6)


def bench(g, x, y, ln, rz=0.0):
    c, s = math.cos(rz), math.sin(rz)
    for k, w in ((-.36, .66), (.36, .66)):
        bx(g, "WoodLight", x - s * k, y + c * k, 1.45, ln, w, .22, .05, rz=rz)
    for u in (-ln / 2 + .7, ln / 2 - .7):
        bx(g, "Wood", x + c * u, y + s * u, 0, .24, 1.2, 1.45, .04, rz=rz)
    bx(g, "Wood", x, y, .55, ln - 1.4, .16, .26, .03, rz=rz)


def coals(g, x, y, z, w, d, n=5):
    """숯불: 검은 덩이와 달아오른 덩이를 손으로 엇갈리게"""
    bx(g, "Soot", x, y, z, w, d, .3, .06)
    k = 0
    for i in range(n):
        for j in range(max(2, int(n * d / w))):
            q = (i * 7 + j * 5) % 6
            px, py = x - w / 2 + (i + .5) * w / n, y - d / 2 + (j + .5) * d / max(2, int(n * d / w))
            m = "Lava" if q in (0, 3) else "Soot"
            bx(g, m, px, py, z + .14 + .04 * q, w / n * .86, w / n * .7, .3, .08, rz=q * .5, rx=.2 * (q - 2) / 3)
            k += 1


def log(g, a, b, r=.24):
    rod(g, "Wood", a, b, r, r * .92, 7)
    d = (Vector(b) - Vector(a)).normalized() * .03
    for p, s in ((Vector(a), -1), (Vector(b), 1)):
        rod(g, "WoodLight", p, p + d * s, r * .78, r * .74, 7)


# ---------------------------------------------------------------- 가게
def counter(g):
    """테르모폴리움 판매대: 대리석 판에 항아리 셋을 심고, 앞은 붉은 회벽 칸 그림. 폭 11 깊이 2.8 높이 3.5"""
    bx(g, "BasaltLight", 0, 0, 0, 11, 2.7, .4, .06)
    bx(g, "Brick", 0, .05, .4, 10.6, 2.3, 2.6, .04)
    for x in (-3.55, 0, 3.55):                                                   # 앞판 칸
        bx(g, "PlasterRed", x, -1.16, .62, 3.1, .12, 2.1, .03)
        for z in (.55, 2.62):
            bx(g, "FabricGold", x, -1.23, z, 3.2, .08, .12, .02)
        for k in (-1.6, 1.6):
            bx(g, "FabricGold", x + k, -1.23, .55, .12, .08, 2.19, .02)
    for x in (-3.55, 0, 3.55):
        R.prism(g["Travertine"], [(x - .5, 1.65), (x, 1.15), (x + .5, 1.65), (x, 2.15)], -1.3, -1.2)
    bx(g, "Marble", 0, 0, 3.0, 11.4, 3.0, .34, .08)
    for x in (-3.6, -1.2, 1.2):                                                  # 심긴 항아리 아가리와 나무 뚜껑
        lathe(g, "Terracotta", x, .1, 3.3, [(.72, 0), (.72, .16), (.6, .2)], 14)
    lathe(g, "WoodLight", -3.6, .1, 3.46, [(.6, 0), (.64, .05), (.64, .14)], 12)
    ball(g, "Bronze", -3.6, .1, 3.68, .12)
    lathe(g, "Soot", -1.2, .1, 3.4, [(.55, 0), (.55, .08)], 12)
    lathe(g, "Bread", 1.2, .1, 3.4, [(.55, 0), (.5, .1), (.2, .2)], 12)
    rod(g, "Bronze", (-1.0, .1, 3.45), (-.6, -.4, 4.5), .04, seg=6)
    for x, y in ((3.1, -.6), (3.6, -.2), (3.2, .4)):
        cup(g, x, y, 3.34)
    jar(g, 4.7, .3, 3.34, .9)
    plate(g, 2.4, .6, 3.34)
    loaf(g, 2.4, .6, 3.44, .32)
    bx(g, "Leather", 4.5, -.75, 3.34, .9, .7, .1, .02, rz=.3)                     # 장부
    bx(g, "Parchment", 4.5, -.75, 3.42, .8, .6, .1, .02, rz=.3)


def shelf_goods(g):
    """물건 선반(등 = y 0). 폭 8 깊이 1.7 높이 9"""
    for x in (-3.9, 3.9):
        for y in (-1.55, -.15):
            bx(g, "Wood", x, y, 0, .3, .3, 9, .04)
        for z in (1.6, 4.6, 7.4):
            bx(g, "Wood", x, -.85, z, .2, 1.3, .24, .03)
    for i, z in enumerate((.7, 3.0, 5.3, 7.6)):
        for k, y in enumerate((-1.3, -.8, -.3)):
            bx(g, "WoodLight" if (i + k) % 2 else "Wood", 0, y, z, 8.1, .47, .2, .03)
        bx(g, "Wood", 0, -1.6, z - .06, 8.1, .12, .3, .02)
    rod(g, "Iron", (-3.8, -.05, 1), (3.8, -.05, 8.6), .05, seg=6)
    for x, s, m in ((-3.2, 1.2, "Terracotta"), (-2.2, 1.0, "Travertine"), (-1.25, 1.2, "Terracotta")):
        jar(g, x, -.85, .9, s, m)
    bx(g, "Wood", .6, -.85, .9, 1.7, 1.2, 1.2, .05)
    for z in (1.1, 1.75):
        bx(g, "Iron", .6, -.85, z, 1.76, 1.26, .12, .02)
    lathe(g, "Linen", 2.5, -.85, .9, [(.55, 0), (.72, .4), (.6, 1), (.25, 1.25), (.36, 1.5)], 10)
    rod(g, "Leather", (2.5, -1.1, 2.12), (2.5, -.6, 2.12), .27, seg=8)
    for i, x in enumerate((-3.3, -2.6, -1.9, -1.2)):
        flask(g, x, -.95 + .1 * (i % 2), 3.2, ("GlassGreen", "HotWater", "GlassGreen", "Porphyry")[i], 1.25)
    for z in (3.2, 3.62, 4.0):
        bx(g, ("Fabric", "FabricBlue", "FabricGold")[int((z - 3.2) * 2.6)], .3, -.85, z, 1.7, 1.1, .38, .1, rz=.05 * z - .2)
    for x in (1.9, 2.6, 3.3):
        lathe(g, "Bronze", x, -.85, 3.2, [(.24, 0), (.3, .1), (.3, .7), (.2, .8), (.2, .9)], 10)
    for k, (x, z) in enumerate(((-3.2, 5.5), (-2.85, 5.5), (-2.5, 5.5), (-3.02, 5.76), (-2.68, 5.76))):
        rod(g, "Parchment", (x, -1.4, z + .15), (x, -.3, z + .15), .15, seg=8)
    amphora(g, -1.2, -.85, 5.5, .62)
    amphora(g, -.4, -.85, 5.5, .62, "Travertine")
    bx(g, "Leather", 1.2, -.85, 5.5, 1.5, 1, .9, .12)
    bx(g, "Bronze", 1.2, -1.37, 5.8, .3, .06, .34, .02)
    lathe(g, "Bronze", 3, -.85, 5.5, [(.3, 0), (.62, .3), (.66, .5)], 12)
    ball(g, "Bread", 2.8, -.9, 6.1, .22)
    ball(g, "Porphyry", 3.2, -.8, 6.1, .2)
    ball(g, "Herb", 3.0, -.6, 6.15, .2)
    lathe(g, "WoodLight", -2.8, -.85, 7.8, [(.7, 0), (.74, .2), (.7, .8), (.6, .84)], 12)
    bx(g, "Wood", -.6, -.85, 7.8, 1.9, 1.2, .8, .05, rz=.08)
    jar(g, 1.6, -.85, 7.8, .8, "Terracotta")
    jar(g, 2.5, -.75, 7.8, .65, "Travertine")


def scroll_rack(g):
    """두루마리 장(등 = y 0). 마름모 칸. 폭 7 깊이 1.6 높이 8.4"""
    for x in (-3.4, 3.4):
        bx(g, "Wood", x, -.8, 0, .3, 1.6, 8, .04)
    for z in (0, 2.1, 7.7):
        bx(g, "Wood", 0, -.8, z, 7, 1.6, .3, .05)
    bx(g, "WoodLight", 0, -.08, .3, 6.6, .12, 7.4, .02)
    bx(g, "WoodLight", 0, -.85, 8, 7.4, 1.8, .24, .06)
    for x in (-1.75, 1.75):                                                         # 아래 문 두 짝
        bx(g, "WoodLight", x, -1.55, .4, 3.0, .12, 1.6, .03)
        bx(g, "Wood", x, -1.62, .7, 2.3, .06, 1.0, .02)
        ball(g, "Bronze", x + (1.1 if x < 0 else -1.1), -1.72, 1.2, .1)
    cx = [-2.2, 0, 2.2]
    for x in cx:                                                                   # 엇갈린 칸막이
        for sg in (-1, 1):
            g["Wood"].obox(x, -.8, 3.72, 2.95, 1.4, .12, ry=sg * PI / 4)
            g["Wood"].obox(x, -.8, 6.18, 2.95, 1.4, .12, ry=sg * PI / 4)
    for x in (-1.1, 1.1):
        bx(g, "Wood", x, -.8, 2.4, .12, 1.4, 5.3, .02)
    bx(g, "Wood", 0, -.8, 4.9, 6.6, 1.4, .12, .02)
    pat = [(0, 0), (.32, 0), (-.32, 0), (.16, .27), (-.16, .27)]
    for i, x in enumerate(cx):
        for j, z in enumerate((2.62, 5.08)):
            for k, (dx, dz) in enumerate(pat[:3 + (i + j) % 3]):
                m = ("Parchment", "Linen", "Parchment", "FabricGold")[(i + j + k) % 4]
                rod(g, m, (x + dx, -1.5 - .1 * (k % 2), z + dz), (x + dx, -.2, z + dz), .145, seg=8)
                rod(g, "WoodLight", (x + dx, -1.68 - .1 * (k % 2), z + dz), (x + dx, -1.4, z + dz), .05, seg=6)
    for i, x in enumerate((-2.75, .5, 2.75)):
        for dz in (0, .27):
            rod(g, "Parchment", (x, -1.55, 3.72 + dz - .1), (x, -.2, 3.72 + dz - .1), .13, seg=8)
    bx(g, "Leather", -2.2, -.8, 8.24, 1.3, 1, .22, .03, rz=.1)
    bx(g, "Fabric", -2.2, -.8, 8.46, 1.2, .9, .2, .03, rz=-.12)
    lathe(g, "Marble", 2.0, -.8, 8.24, [(.4, 0), (.4, .15), (.22, .25), (.3, .6), (.18, .8), (.28, 1.05), (.22, 1.35), (.02, 1.5)], 10)


def desk(g):
    """서기 책상 + 걸상. 폭 5.4 깊이 2.6"""
    bx(g, "WoodLight", 0, 0, 2.75, 5.6, 2.7, .24, .06)
    for x in (-2.35, 2.35):
        bx(g, "Wood", x, 0, .25, .3, 2.1, 2.5, .05)
        bx(g, "Wood", x, 0, 0, .46, 2.5, .28, .06)
    bx(g, "Wood", 0, .8, 1.7, 4.4, .2, .9, .04)
    bx(g, "Wood", 1.4, -.1, 2.1, 1.6, 2.1, .62, .03)
    ball(g, "Bronze", 1.4, -1.2, 2.4, .09)
    bx(g, "Parchment", -.4, -.35, 2.99, 1.7, 1.2, .05, .01, rz=.06)
    for k in range(5):
        g["Soot"].obox(-.45, -.75 + k * .2, 3.05, 1.2 - .2 * (k == 4), .035, .02, rz=.06)
    scroll(g, -.4, .42, 2.99, 1.7, .06)
    scroll(g, -1.9, .5, 2.99, 1.1, .7)
    scroll(g, -2.1, .2, 2.99, 1.1, .9, "Linen")
    lathe(g, "Bronze", .95, -.3, 2.99, [(.17, 0), (.2, .1), (.2, .26), (.12, .3)], 8)
    rod(g, "Linen", (1.0, -.3, 3.2), (1.35, -.05, 3.95), .02, .06, 5)
    candle(g, 1.9, .5, 2.99, .7)
    bx(g, "Leather", 1.9, -.6, 2.99, .9, .7, .16, .03, rz=-.2)
    bx(g, "FabricBlue", 1.86, -.58, 3.15, .8, .65, .16, .03, rz=.1)
    stool(g, -.3, -2.1)


def chest(g):
    """쇠 띠 두른 궤(뚜껑이 둥글다). 폭 4 깊이 2.4"""
    bx(g, "Wood", 0, 0, .15, 3.9, 2.3, 1.5, .05)
    bx(g, "Wood", 0, 0, 0, 4.1, 2.5, .22, .05)
    n = 6
    for k in range(n):
        a0, a1 = PI * k / n, PI * (k + 1) / n
        am = (a0 + a1) / 2
        g["WoodLight" if k % 2 else "Wood"].obox(0, 1.12 * math.cos(am), 1.68 + .78 * math.sin(am), 3.86, .64, .16, rx=am - PI / 2 if am < PI / 2 else am - PI / 2)
    pts = [(1.12 * math.cos(PI * k / n), 1.68 + .8 * math.sin(PI * k / n)) for k in range(n + 1)]
    R.prism(g["Wood"], pts, -1.86, 1.86, axis="x")
    for x in (-1.5, 0, 1.5):
        bx(g, "Iron", x, 0, .12, .28, 2.42, 1.56, .03)
        for k in range(n):
            am = PI * (k + .5) / n
            g["Iron"].obox(x, 1.2 * math.cos(am), 1.68 + .87 * math.sin(am), .28, .66, .08, rx=am - PI / 2)
        for z in (.4, 1.3):
            ball(g, "Bronze", x, -1.24, z, .07, seg=6)
    bx(g, "Bronze", 0, -1.3, 1.2, .7, .12, .8, .04)
    bx(g, "Soot", 0, -1.38, 1.4, .12, .04, .3, .01)
    for x in (-2.02, 2.02):
        rod(g, "Iron", (x, -.5, 1.1), (x, .5, 1.1), .08, seg=6)


def strongbox(g):
    """돈 상자 더미: 낮은 철궤 셋과 금화·주머니"""
    for x, y, z, w, d, h, r in ((-1.1, .1, 0, 2.6, 1.9, 1.5, .05), (1.5, .2, 0, 2.2, 1.8, 1.3, -.12), (-.2, .15, 1.5, 2.0, 1.5, 1.1, .16)):
        bx(g, "Iron", x, y, z, w, d, h, .07, rz=r)
        for k in (-.32, .32):
            c, s = math.cos(r), math.sin(r)
            bx(g, "Bronze", x + c * k * w, y + s * k * w, z - .01, .2, d + .08, h + .05, .02, rz=r)
        ball(g, "Gold", x + math.sin(r) * d / 2, y - math.cos(r) * d / 2 - .04, z + h * .6, .13)
    for x, y in ((-2.2, -1.5), (.4, -1.5)):
        lathe(g, "Leather", x, y, 0, [(.36, 0), (.52, .22), (.4, .6), (.14, .82), (.26, 1.02)], 9)
    for k, (x, y, n) in enumerate(((-1.4, -1.4, 5), (-1.0, -1.7, 3), (-.6, -1.25, 7), (1.3, -1.4, 4), (1.65, -1.65, 6))):
        for i in range(n):
            lathe(g, "Gold", x + .02 * (i % 3), y + .02 * ((i * 2) % 3), i * .085, [(.17, 0), (.17, .07)], 8)
    for x, y in ((-.2, -1.9), (.9, -1.9), (1.9, -1.2)):
        lathe(g, "Gold", x, y, 0, [(.17, 0), (.17, .06)], 8)


def vault_door(g):
    """금고 문(등 = y 0). 지름 8, 볼트·톱니·손잡이"""
    z = 4.4
    for r, t, m in ((4.3, .7, "Iron"), (3.8, 1.0, "BasaltLight"), (3.3, 1.25, "Bronze"), (2.3, 1.5, "Iron"), (1.0, 1.8, "Bronze")):
        g[m].hcyl(0, -t / 2, z, r, t, axis="y", seg=24)
    for k in range(12):
        a = 2 * PI * k / 12
        ball(g, "Silver", 3.55 * math.cos(a), -1.05, z + 3.55 * math.sin(a), .19)
        a += PI / 12
        g["Bronze"].obox(4.35 * math.cos(a), -.45, z + 4.35 * math.sin(a), .7, .6, .8, ry=-a)
    for k in range(6):                                                              # 뻗은 빗장
        a = 2 * PI * k / 6
        rod(g, "Silver", (1.1 * math.cos(a), -1.62, z + 1.1 * math.sin(a)), (3.0 * math.cos(a), -1.42, z + 3.0 * math.sin(a)), .15, seg=8)
        bx(g, "Iron", 2.3 * math.cos(a), -1.5, z + 2.3 * math.sin(a) - .25, .5, .5, .5, .06)
    for k in range(4):                                                              # 손잡이 바퀴
        a = PI * k / 4
        rod(g, "Bronze", (-1.7 * math.cos(a), -2.2, z - 1.7 * math.sin(a)), (1.7 * math.cos(a), -2.2, z + 1.7 * math.sin(a)), .1, seg=8)
    for k in range(16):
        a, b = 2 * PI * k / 16, 2 * PI * (k + 1) / 16
        rod(g, "Bronze", (1.7 * math.cos(a), -2.2, z + 1.7 * math.sin(a)), (1.7 * math.cos(b), -2.2, z + 1.7 * math.sin(b)), .13, seg=6)
    rod(g, "Iron", (0, -1.6, z), (0, -2.35, z), .3, seg=10)
    for zz in (1.6, 7.2):
        rod(g, "Iron", (-4.6, -.5, zz - .7), (-4.6, -.5, zz + .7), .34, seg=10)
        bx(g, "Iron", -3.9, -.55, zz - .3, 1.4, .5, .6, .05)


# ---------------------------------------------------------------- 대장간
def forge(g):
    """대장 화덕(등 = y 0): 벽돌 단, 숯불, 갓과 굴뚝목, 풀무, 재 구멍. 폭 9 깊이 5"""
    bx(g, "BasaltLight", 0, -2.5, 0, 9, 5, .5, .08)
    bx(g, "Brick", 0, -2.4, .5, 8.4, 4.6, 2.1, .05)
    R.arch(g, 0, -4.72, 1.2, 1.8, .4, t=.36, mat="Travertine", n=7)
    bx(g, "Soot", 0, -4.68, .5, 1.7, .1, 1.1, .02)
    bx(g, "BasaltLight", 0, -2.4, 2.6, 8.8, 5, .4, .08)
    for x, y, w, d in ((-3.3, -2.4, 1, 4), (3.3, -2.4, 1, 4), (0, -4.3, 7.4, .6)):
        bx(g, "Brick", x, y, 3.0, w, d, .55, .06)
    coals(g, 0, -2.3, 2.95, 5.4, 3.2, 7)
    g["LampPt"].box(0, -2.6, 5.2, .6, .6, .6)
    for x in (-3.9, 3.9):                                                           # 갓 받침 기둥
        rod(g, "Iron", (x, -4.5, 3), (x, -4.5, 7.2), .16, seg=8)
        lathe(g, "Bronze", x, -4.5, 2.98, [(.3, 0), (.3, .12), (.18, .3)], 8)
    pts = [((-4.4, 4.4), (-5.0, 0), 7.2), ((-4.4, 4.4), (-5.0, 0), 7.7), ((-1.7, 1.7), (-2.9, 0), 10.4), ((-1.7, 1.7), (-2.9, 0), 14)]
    vs, fs = [], []
    for (xa, xb), (ya, yb), z in pts:
        vs += [(xa, ya, z), (xb, ya, z), (xb, yb, z), (xa, yb, z)]
    for i in range(3):
        for k in range(4):
            q = (k + 1) % 4
            fs.append((i * 4 + k, i * 4 + q, i * 4 + 4 + q, i * 4 + 4 + k))
    g["Bronze"].add_mesh(vs, fs + [(3, 2, 1, 0), (12, 13, 14, 15)])
    for x in (-4.2, -2.1, 0, 2.1, 4.2):
        ball(g, "Iron", x, -5.04, 7.45, .12, seg=6)
    # 풀무: 오른쪽
    x = 6.0
    bx(g, "Wood", x, -2.4, 0, .3, 2.6, 2.6, .04)
    bx(g, "Wood", x + 1.6, -2.4, 0, .3, 2.2, 1.4, .04)
    for k, (z0, w) in enumerate(((2.5, 2.5), (2.8, 2.9), (3.1, 2.7), (3.4, 2.9), (3.7, 2.5))):
        g["WoodLight" if k in (0, 4) else "Leather"].obox(x + .9, -2.4, z0 + .1, 3.6, w, .3 if k in (0, 4) else .36, ry=.06 * (k - 2))
    rod(g, "Iron", (x - .9, -2.4, 3.1), (4.0, -2.4, 3.25), .26, .16, 8)
    rod(g, "Wood", (x + 2.5, -2.4, 3.9), (x + 3.6, -2.4, 5.2), .12, seg=6)
    for k, dx in enumerate((-3.0, -2.4)):                                          # 걸린 집게·부지깽이
        rod(g, "Iron", (dx, -5.15, 4.2), (dx, -5.15, 7.1), .06, seg=6)
    rod(g, "Iron", (-2.6, -4.6, 3.5), (-1.0, -2.4, 3.55), .07, seg=6)


def anvil(g):
    """모루 + 통나무 받침 + 망치 + 물통"""
    lathe(g, "Wood", 0, 0, 0, [(1.05, 0), (1.0, .3), (.95, 1.7), (.98, 1.8)], 11)
    lathe(g, "WoodLight", 0, 0, 1.8, [(.86, 0), (.84, .03)], 11)
    for z in (.4, 1.4):
        lathe(g, "Iron", 0, 0, z, [(1.07, 0), (1.05, .16)], 11)
    bx(g, "Iron", 0, 0, 1.82, 1.7, 1.2, .3, .08)
    bx(g, "Iron", 0, 0, 2.1, 1.0, .7, .5, .1)
    bx(g, "Iron", .1, 0, 2.56, 2.3, .95, .55, .06)
    rod(g, "Iron", (-1.0, 0, 2.86), (-2.1, 0, 2.98), .3, .06, 10)
    bx(g, "Silver", .15, 0, 3.1, 2.15, .84, .03, .01)
    bx(g, "Lava", .3, .05, 3.13, 1.5, .2, .12, .03, rz=.12)
    rod(g, "WoodLight", (.7, -1.5, 3.2), (.9, .1, 3.3), .07, seg=6)
    bx(g, "Iron", .93, .3, 3.12, .4, .8, .42, .07, rz=.12)
    x, y = 2.8, .7                                                                 # 담금 통
    for k in range(12):
        a = 2 * PI * k / 12
        g["Wood" if k % 2 else "WoodLight"].obox(x + .96 * math.cos(a), y + .96 * math.sin(a), 1.1, .14, .5, 2.2, rz=a)
    for z in (.35, 1.6):
        R.ring_band(g["Iron"], x, y, z, 1.0, 1.07, .16, 12)
    lathe(g, "HotWater", x, y, 1.7, [(.92, 0), (.92, .1)], 12)
    lathe(g, "Wood", x, y, .02, [(.92, 0), (.92, .1)], 12)
    rod(g, "Iron", (x - .3, y - .2, 1.2), (x - .9, y - .9, 3.2), .06, seg=6)
    rod(g, "Iron", (x - .2, y - .3, 1.2), (x - .7, y - 1.05, 3.2), .06, seg=6)


def weapon_rack(g):
    """무기 걸이(등 = y 0): 글라디우스 셋·창 둘·방패. 폭 8 높이 8.6"""
    for x in (-3.8, 3.8):
        bx(g, "Wood", x, -.35, 0, .36, .5, 8.4, .05)
        bx(g, "Wood", x, -.8, 0, .5, 1.6, .36, .06)
    for z in (2.4, 6.4):
        bx(g, "Wood", 0, -.35, z, 7.6, .36, .44, .05)
    bx(g, "Wood", 0, -.9, .36, 7.4, .9, .24, .04)
    for i, x in enumerate((-3.0, -2.0, -1.0)):                                      # 글라디우스
        h = 2.6 + .3 * (i % 2)
        R.prism(g["Silver"], [(x - .2, 6.1), (x - .26, 6.1 - h * .5), (x - .24, 6.1 - h + .5), (x, 6.1 - h), (x + .24, 6.1 - h + .5), (x + .26, 6.1 - h * .5), (x + .2, 6.1)], -.82, -.7)
        bx(g, "Iron", x, -.76, 6.1 - h * .7, .07, .16, h * .62, .02)
        bx(g, "Bronze", x, -.76, 6.1, .8, .3, .2, .05)
        rod(g, "Leather", (x, -.76, 6.3), (x, -.76, 7.0), .12, seg=8)
        ball(g, "Bronze", x, -.76, 7.14, .2)
        for k in (-.34, .34):
            rod(g, "Iron", (x + k, -.4, 6.02), (x + k, -.95, 6.06), .05, seg=6)
    for x in (.2, .9):                                                              # 필룸
        rod(g, "WoodLight", (x, -.8, .6), (x + .05, -.62, 5.6), .1, seg=8)
        rod(g, "Iron", (x + .05, -.62, 5.6), (x + .07, -.56, 8.0), .06, seg=6)
        rod(g, "Silver", (x + .07, -.56, 7.9), (x + .08, -.54, 8.7), .14, .01, 4)
        lathe(g, "Bronze", x + .05, -.62, 5.4, [(.16, 0), (.16, .4)], 8)
    vs = []                                                                         # 스쿠툼(휜 네모 방패)
    n = 6
    for z in (1.6, 6.2):
        for o in (0, .14):
            for k in range(n + 1):
                a = (k / n - .5) * 1.7
                vs.append((2.55 + 1.35 * math.sin(a) / math.sin(.85), -.6 - o - .7 * (math.cos(a) - math.cos(.85)), z))
    m = n + 1
    fs = []
    for k in range(n):
        fs += [(k, k + 1, 2 * m + k + 1, 2 * m + k), (m + k + 1, m + k, 3 * m + k, 3 * m + k + 1), (k + 1, k, m + k, m + k + 1), (2 * m + k, 2 * m + k + 1, 3 * m + k + 1, 3 * m + k)]
    fs += [(0, 2 * m, 3 * m, m), (n, m + n, 3 * m + n, 2 * m + n)]
    g["PlasterRed"].add_mesh(vs, fs)
    ball(g, "Bronze", 2.55, -1.12, 3.9, .42)
    for a in (.6, -.6, PI - .6, PI + .6):
        rod(g, "FabricGold", (2.55 + .45 * math.cos(a), -1.02, 3.9 + .45 * math.sin(a)), (2.55 + 1.0 * math.cos(a), -.9, 3.9 + 2.0 * math.sin(a)), .07, seg=5)


def armor_stand(g):
    """갑옷 걸이: 로리카 세그멘타타 + 볏 투구 + 망토"""
    bx(g, "Wood", 0, 0, 0, 2.2, 1.6, .3, .07)
    rod(g, "Wood", (0, 0, .3), (0, 0, 5.4), .16, seg=8)
    rod(g, "Wood", (-1.2, 0, 4.7), (1.2, 0, 4.7), .13, seg=8)
    for k in range(5):
        w = 1.0 - .035 * k
        lathe(g, "Silver" if k % 2 else "Iron", 0, 0, 4.1 - k * .42, [(w * .92, 0), (w, .06), (w * .95, .42)], 10)
    for s in (-1, 1):
        for k in range(4):
            g["Silver" if k % 2 else "Iron"].obox(s * (.75 + .24 * k), 0, 4.72 - .16 * k, .4, 1.3 - .08 * k, .14, ry=s * (.35 + .16 * k))
        rod(g, "Leather", (s * .4, -.98, 2.6), (s * .4, -1.0, 4.5), .07, seg=5)
    for k in range(7):                                                             # 가죽 치마
        a = PI * (k + .5) / 7 + PI
        g["Leather"].obox(.86 * math.cos(a), .86 * math.sin(a), 1.8, .1, .34, 1.4, rz=a)
        ball(g, "Bronze", .93 * math.cos(a), .93 * math.sin(a), 1.25, .08, seg=6)
    lathe(g, "Bronze", 0, 0, 2.4, [(1.0, 0), (1.02, .22)], 10)
    lathe(g, "Bronze", 0, 0, 5.3, [(.62, 0), (.66, .3), (.6, .8), (.3, 1.1), (.05, 1.18)], 10)
    bx(g, "Bronze", 0, .35, 5.2, 1.5, 1.1, .1, .03)
    for s in (-1, 1):
        bx(g, "Bronze", s * .56, -.3, 4.75, .12, .5, .75, .03)
    for k in range(7):                                                             # 볏
        a = -.9 + k * .32
        g["Fabric"].obox(0, .82 * math.sin(a), 5.72 + .95 * math.cos(a), .18, .4, .6, rx=-a)
    for k in range(5):                                                             # 등 뒤 망토
        bx(g, "Fabric", -.8 + k * .4, .95 + .1 * (k % 2), .9, .44, .16, 3.8, .04)


def grindstone(g):
    """숫돌 바퀴"""
    for s in (-1, 1):
        for y in (-.9, .9):
            rod(g, "Wood", (s * .6, y, 0), (s * .55, y * .25, 2.7), .13, seg=6)
        bx(g, "Wood", s * .58, 0, .8, .18, 1.6, .2, .03)
    bx(g, "Wood", 0, 1.2, 1.7, 1.4, .8, .16, .04)
    g["Travertine"].hcyl(0, 0, 2.6, 1.35, .5, axis="x", seg=20)
    g["BasaltLight"].hcyl(0, 0, 2.6, .4, .66, axis="x", seg=10)
    rod(g, "Iron", (-1.3, 0, 2.6), (.95, 0, 2.6), .09, seg=8)
    rod(g, "Iron", (-1.25, 0, 2.6), (-1.25, -.7, 2.6), .07, seg=6)
    rod(g, "WoodLight", (-1.25, -.7, 2.6), (-1.8, -.7, 2.6), .11, seg=6)
    bx(g, "Wood", 0, 0, .7, .9, 2.0, .5, .05)
    bx(g, "HotWater", 0, 0, 1.15, .74, 1.8, .06, .01)


# ---------------------------------------------------------------- 여관·집
def table_long(g):
    """긴 식탁 + 긴 의자 둘 + 차린 상. 폭 8 깊이 6"""
    for k, y in enumerate((-1.05, -.35, .35, 1.05)):
        bx(g, "WoodLight" if k % 2 else "Wood", 0, y, 2.75, 8, .68, .24, .05)
    for x in (-3, 3):
        for s in (-1, 1):
            rod(g, "Wood", (x, s * 1.15, 0), (x, -s * .7, 2.75), .15, seg=6)
        bx(g, "Wood", x, 0, 2.5, .3, 2.4, .26, .04)
    rod(g, "Wood", (-3, 0, 1.45), (3, 0, 1.45), .13, seg=6)
    bench(g, 0, -2.3, 7.4)
    bench(g, 0, 2.3, 7.4)
    bx(g, "Fabric", 0, 0, 2.98, 3.4, 2.86, .05, .02)
    for x, y in ((-2.8, -.75), (-1, -.8), (1.2, -.75), (2.9, -.7), (-2.4, .8), (.2, .78), (2.3, .8)):
        plate(g, x, y, 3.02, .4, "Terracotta" if x < 1 else "Bronze")
    for x, y in ((-2.1, -.5), (-.3, -.55), (1.9, -.45), (-1.7, .5), (1.1, .55)):
        cup(g, x, y, 3.02)
    loaf(g, 0, 0, 3.03, .46)
    jar(g, -.95, .1, 3.03, .85)
    lathe(g, "Bronze", 1.2, 0, 3.03, [(.3, 0), (.2, .1), (.62, .4), (.66, .5)], 12)
    for k, (dx, dy, m) in enumerate(((-.2, 0, "Herb"), (.2, .12, "Porphyry"), (.05, -.2, "Bread"), (.02, .02, "Porphyry"))):
        ball(g, m, 1.2 + dx, dy, 3.56 + (.18 if k == 3 else 0), .2)
    loaf(g, 2.9, -.7, 3.1, .22)
    loaf(g, -2.4, .8, 3.1, .22)
    candle(g, -1.6, 0, 3.03, .5)
    candle(g, 2.1, .1, 3.03, .35)


def table_round(g):
    """둥근 탁자 + 걸상 셋"""
    lathe(g, "WoodLight", 0, 0, 2.6, [(1.75, 0), (1.85, .06), (1.85, .22), (1.78, .27)], 16)
    lathe(g, "Wood", 0, 0, 0, [(.95, 0), (.95, .16), (.28, .4), (.22, 1.2), (.34, 1.6), (.22, 2.0), (.6, 2.6)], 10)
    lathe(g, "Bronze", 0, 0, 2.86, [(1.8, 0), (1.8, .02)], 16)
    lathe(g, "WoodLight", 0, 0, 2.87, [(1.66, 0), (1.66, .02)], 16)
    for k in range(3):
        a = 2 * PI * k / 3 + .5
        stool(g, 2.7 * math.cos(a), 2.7 * math.sin(a))
        cup(g, 1.15 * math.cos(a + .2), 1.15 * math.sin(a + .2), 2.9)
    jar(g, .1, .15, 2.9, .9, "Travertine")
    plate(g, -.5, -.6, 2.9)
    loaf(g, -.5, -.6, 3.0, .28)
    for k, (x, y) in enumerate(((.7, -.4), (.95, -.25), (.8, -.1))):                 # 주사위
        bx(g, "Linen", x, y, 2.9, .16, .16, .16, .02, rz=k)


def bed(g):
    """침대(머리 = +y, 등 = y 3.4 근처). 폭 4 길이 7"""
    for x in (-1.9, 1.9):
        lathe(g, "Wood", x, 3.2, 0, [(.2, 0), (.24, .3), (.15, .6), (.22, 1.2), (.15, 2.6), (.24, 3.6), (.12, 4.1), (.2, 4.3), (.02, 4.6)], 8)
        lathe(g, "Wood", x, -3.2, 0, [(.2, 0), (.24, .3), (.15, .6), (.22, 1.2), (.14, 2.0), (.2, 2.3), (.02, 2.6)], 8)
        bx(g, "Wood", x, 0, .9, .22, 6.3, .5, .04)
    bx(g, "Wood", 0, 3.2, 1.0, 3.6, .2, 2.5, .05)
    R.prism(g["WoodLight"], [(-1.7, 3.4), (1.7, 3.4), (.9, 4.0), (0, 4.2), (-.9, 4.0)], 3.1, 3.3)
    bx(g, "Wood", 0, -3.2, .9, 3.6, .2, 1.1, .05)
    bx(g, "WoodLight", 0, 3.06, 1.5, 2.6, .1, 1.6, .03)
    bx(g, "Linen", 0, 0, 1.3, 3.6, 6.2, .75, .2)
    bx(g, "Fabric", 0, -1.0, 1.72, 3.86, 4.3, .46, .18)
    bx(g, "FabricGold", 0, 1.02, 1.96, 3.88, .34, .26, .06)
    bx(g, "Linen", 0, 1.36, 1.94, 3.84, .42, .24, .08)
    for k, x in enumerate((-.85, .85)):
        bx(g, "Linen", x, 2.4, 2.02, 1.5, .95, .42, .18, rx=.18, rz=.06 * (k * 2 - 1))
    for k in range(3):
        bx(g, "FabricBlue", .1 * (k - 1), -2.4, 2.18 + .17 * k, 3.0 - .1 * k, 1.1, .18, .06, rz=.02 * k)


def wardrobe(g):
    """옷장(등 = y 0). 폭 4.4 높이 8.6"""
    bx(g, "Wood", 0, -.95, .35, 4.2, 1.8, 7.5, .06)
    bx(g, "Wood", 0, -.95, 0, 4.5, 2.0, .4, .08)
    bx(g, "WoodLight", 0, -.95, 7.85, 4.7, 2.1, .3, .08)
    R.prism(g["Wood"], [(-2.2, 8.1), (2.2, 8.1), (0, 9.0)], -1.9, -1.5)
    ball(g, "Bronze", 0, -1.95, 8.42, .22)
    for s in (-1, 1):
        bx(g, "WoodLight", s * 1.02, -1.9, .6, 1.92, .14, 7.0, .04)
        for z, h in ((.95, 2.4), (3.75, 3.4)):
            bx(g, "Wood", s * 1.02, -1.98, z, 1.35, .08, h, .03)
            bx(g, "WoodLight", s * 1.02, -2.02, z + .25, .85, .08, h - .5, .03)
        ball(g, "Bronze", s * .2, -2.1, 4.0, .1)
        for z in (1.2, 6.8):
            bx(g, "Iron", s * 1.75, -1.99, z, .5, .06, .2, .02)
    jar(g, 1.4, -.9, 8.15, .7)


def fireplace(g):
    """벽난로(등 = y 0): 아치 불구멍, 장작불, 선반 위 살림, 굴뚝 몸. 폭 7 높이 13"""
    bx(g, "BasaltLight", 0, -1.9, 0, 7.4, 3.8, .4, .08)
    for s in (-1, 1):
        bx(g, "Brick", s * 2.7, -1.25, .4, 1.6, 2.5, 4.6, .05)
        bx(g, "Travertine", s * 2.7, -2.56, .4, 1.1, .2, 4.0, .04)
        bx(g, "Travertine", s * 2.7, -1.3, 4.6, 1.9, 2.8, .4, .06)
    bx(g, "Brick", 0, -.2, .4, 3.9, .4, 4.6, .02)
    bx(g, "Soot", 0, -.44, .4, 3.7, .1, 3.8, .02)
    R.arch(g, 0, -1.5, 2.9, 3.8, 1.9, t=.55, mat="Travertine", n=9)
    bx(g, "Brick", 0, -1.25, 5.0, 7, 2.5, .5, .05)
    bx(g, "Wood", 0, -1.6, 5.5, 7.8, 3.4, .42, .08)
    bx(g, "Brick", 0, -1.0, 5.92, 5.2, 2.0, 7.1, .05)
    for z in (7.4, 10.4):
        bx(g, "BasaltLight", 0, -1.0, z, 5.36, 2.16, .24, .04)
    coals(g, 0, -1.35, .42, 3.2, 1.6, 5)
    log(g, (-1.3, -1.7, .95), (1.2, -1.2, 1.0))
    log(g, (-1.0, -1.0, 1.0), (1.35, -1.75, 1.05), .22)
    log(g, (-.5, -1.55, 1.35), (.6, -1.15, 1.5), .2)
    for x, y, h in ((-.5, -1.4, 1.2), (0, -1.35, 1.7), (.45, -1.45, 1.0)):
        lathe(g, "Glow", x, y, 1.1, [(.2, 0), (.3, h * .3), (.12, h * .7), (.01, h)], 6)
    g["LampPt"].box(0, -3.4, 2.4, .5, .5, .5)
    for s in (-1, 1):                                                              # 장작 받침쇠
        rod(g, "Iron", (s * 1.2, -2.5, .4), (s * 1.2, -2.5, 1.7), .09, seg=6)
        ball(g, "Bronze", s * 1.2, -2.5, 1.8, .16)
        rod(g, "Iron", (s * 1.2, -2.5, .75), (s * 1.2, -.7, .75), .08, seg=6)
    candle(g, -3.2, -2.4, 5.92, .7)
    candle(g, 3.2, -2.4, 5.92, .45)
    jar(g, -2.2, -2.6, 5.92, .8)
    lathe(g, "Bronze", 1.9, -2.55, 5.92, [(.35, 0), (.35, .08), (.12, .2), (.12, .4), (.5, .8), (.55, .9)], 10)
    g["Bronze"].hcyl(0, -2.12, 8.95, 1.2, .16, axis="y", seg=18)                      # 벽에 건 둥근 방패
    g["PlasterRed"].hcyl(0, -2.2, 8.95, .95, .14, axis="y", seg=18)
    ball(g, "Bronze", 0, -2.28, 8.95, .32)
    for k in range(3):
        for j in range(3 - k):
            log(g, (4.4 + .5 * j + .25 * k, -2.6, .24 + .44 * k), (4.4 + .5 * j + .25 * k, -.4, .24 + .44 * k), .23)


def bread_oven(g):
    """빵 굽는 돔 화덕. 폭 6 깊이 5.6"""
    bx(g, "Brick", 0, 0, 0, 6, 5.6, 2.3, .06)
    bx(g, "BasaltLight", 0, 0, 2.3, 6.4, 6, .34, .08)
    R.arch(g, 0, -2.85, .9, 1.9, .4, t=.34, mat="Travertine", n=7)
    bx(g, "Soot", 0, -2.8, .02, 1.8, .1, 1.5, .02)
    for k in range(3):
        log(g, (-.55 + .55 * k, -2.95, .25), (-.55 + .55 * k, -1.2, .25), .22)
    log(g, (-.28, -2.95, .62), (-.28, -1.2, .62), .2)
    for i in range(5):                                                               # 돔: 층층이 벽돌
        a0, a1 = PI / 2 * i / 5, PI / 2 * (i + 1) / 5
        lathe(g, "Brick" if i % 2 else "Plaster", 0, .5, 2.64 + 2.5 * math.sin(a0) - .02, [(2.45 * math.cos(a0), 0), (max(.4, 2.45 * math.cos(a1)), 2.5 * (math.sin(a1) - math.sin(a0)) + .03)], 14)
    bx(g, "Brick", 0, -1.75, 2.64, 2.9, 1.4, 1.95, .05)
    R.arch(g, 0, -2.5, 3.5, 1.7, .4, t=.36, mat="Travertine", n=7)
    bx(g, "Soot", 0, -2.44, 2.66, 1.6, .1, 1.4, .02)
    bx(g, "Lava", 0, -2.5, 2.7, 1.1, .1, .3, .05)
    g["LampPt"].box(0, -3.4, 3.4, .5, .5, .5)
    lathe(g, "BasaltLight", 0, .7, 4.9, [(.55, 0), (.5, 1.4), (.7, 1.5), (.7, 1.8)], 10)
    rod(g, "WoodLight", (2.6, -2.9, .1), (2.75, -2.6, 6.0), .09, seg=6)
    bx(g, "WoodLight", 2.76, -2.58, 5.6, 1.0, .1, 1.4, .04)
    for x, y in ((-2.4, -2.3), (-1.75, -2.5), (2.2, -1.9)):
        loaf(g, x, y, 2.64, .34)


def oil_lamp(g):
    """키 큰 등대(람파다리움): 세 발, 기름등 넷"""
    for k in range(3):
        a = 2 * PI * k / 3 + PI / 2
        rod(g, "Bronze", (0, 0, .9), (.8 * math.cos(a), .8 * math.sin(a), .1), .1, .07, 6)
        ball(g, "Bronze", .82 * math.cos(a), .82 * math.sin(a), .12, .13)
    lathe(g, "Bronze", 0, 0, .8, [(.22, 0), (.12, .2), (.09, 2.4), (.16, 2.5), (.08, 2.65), (.08, 5.0), (.3, 5.2), (.36, 5.3)], 8)
    for k in range(4):
        a = PI * k / 2
        c, s = math.cos(a), math.sin(a)
        rod(g, "Bronze", (0, 0, 5.7), (.95 * c, .95 * s, 5.95), .06, seg=6)
        rod(g, "Bronze", (.95 * c, .95 * s, 5.95), (.95 * c, .95 * s, 5.3), .025, seg=5)
        lathe(g, "Terracotta", .95 * c, .95 * s, 5.02, [(.12, 0), (.26, .12), (.24, .24), (.08, .28)], 8)
        lathe(g, "Glow", 1.2 * c, 1.2 * s, 5.2, [(.03, 0), (.08, .1), (.01, .3)], 6)
    g["LampPt"].box(0, 0, 6.3, .4, .4, .4)


def chandelier(g):
    """천장 등(천장 = z 0): 쇠고리에 기름등 여덟. 지름 5"""
    rod(g, "Iron", (0, 0, 0), (0, 0, -1.6), .07, seg=6)
    lathe(g, "Bronze", 0, 0, -1.9, [(.06, 0), (.24, .14), (.24, .26), (.06, .4)], 8)
    lathe(g, "Bronze", 0, 0, -.12, [(.3, 0), (.3, .12)], 8)
    R.ring_band(g["Iron"], 0, 0, -3.9, 2.15, 2.4, .3, 20)
    R.ring_band(g["Bronze"], 0, 0, -3.66, 2.1, 2.45, .07, 20)
    for k in range(4):
        a = PI * k / 2 + PI / 8
        rod(g, "Iron", (.18 * math.cos(a), .18 * math.sin(a), -1.75), (2.27 * math.cos(a), 2.27 * math.sin(a), -3.65), .05, seg=6)
    for k in range(8):
        a = PI * k / 4
        x, y = 2.55 * math.cos(a), 2.55 * math.sin(a)
        lathe(g, "Terracotta", x, y, -3.86, [(.12, 0), (.26, .12), (.24, .24), (.08, .28)], 8)
        lathe(g, "Glow", x * 1.07, y * 1.07, -3.62, [(.03, 0), (.08, .1), (.01, .3)], 6)
    g["LampPt"].box(0, 0, -4.4, .5, .5, .5)


def rug(g):
    """양탄자 10×7: 테 둘, 마름모 셋, 술"""
    for m, w, d, z in (("Fabric", 10, 7, 0), ("FabricGold", 9.2, 6.2, .05), ("Fabric", 8.8, 5.8, .08), ("FabricBlue", 7.4, 4.4, .11)):
        g[m].box(0, 0, z + .04, w, d, .08)
    for x in (-2.3, 0, 2.3):
        for r, m, z in ((1.5, "FabricGold", .15), (1.15, "Fabric", .18), (.5, "FabricGold", .21)):
            g[m].add_mesh([(x - r, 0, z), (x, -r * 1.25, z), (x + r, 0, z), (x, r * 1.25, z), (x - r, 0, z + .03), (x, -r * 1.25, z + .03), (x + r, 0, z + .03), (x, r * 1.25, z + .03)],
                          [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    for s in (-1, 1):
        for k in range(17):
            g["Linen"].box(s * 5.2, -3.2 + .4 * k, .03, .45, .14, .05)


def tapestry(g):
    """벽걸이(등 = y 0, 윗단 z 9): 불꽃과 칼 문장. 폭 4.4"""
    rod(g, "Bronze", (-2.6, -.2, 9), (2.6, -.2, 9), .11, seg=8)
    for s in (-1, 1):
        ball(g, "Bronze", s * 2.7, -.2, 9, .22)
        rod(g, "Bronze", (s * 1.8, 0, 9.1), (s * 1.8, -.24, 9.05), .08, seg=6)
    bx(g, "Fabric", 0, -.2, 2.6, 4.2, .12, 6.4, .02)
    for s in (-1, 1):
        bx(g, "FabricGold", s * 1.9, -.28, 2.6, .18, .06, 6.4, .01)
    for z in (3.2, 8.3):
        bx(g, "FabricGold", 0, -.28, z, 3.9, .06, .18, .01)
    for k in range(7):
        x = -1.8 + k * .6
        R.prism(g["FabricGold"], [(x - .3, 2.62), (x + .3, 2.62), (x, 2.0)], -.26, -.16)
    R.prism(g["FabricGold"], [(-.13, 7.0), (-.17, 5.0), (0, 4.4), (.17, 5.0), (.13, 7.0)], -.34, -.26)
    bx(g, "FabricGold", 0, -.3, 7.0, 1.1, .08, .2, .02)
    bx(g, "FabricGold", 0, -.3, 7.2, .2, .08, .6, .02)
    for s in (-1, 1):
        R.prism(g["PlasterRed"], [(s * .35, 4.3), (s * 1.3, 5.0), (s * 1.15, 6.4), (s * .9, 5.8), (s * .8, 7.2), (s * .45, 5.9)], -.33, -.26)


def lararium(g):
    """집 신을 모시는 벽감(등 = y 0): 기둥 둘, 박공, 신상, 향불. 폭 4.6 높이 9"""
    bx(g, "Travertine", 0, -.9, 0, 4.4, 1.8, 2.6, .08)
    bx(g, "PlasterRed", 0, -1.84, .5, 3.4, .1, 1.6, .03)
    bx(g, "Marble", 0, -.95, 2.6, 4.8, 2.1, .3, .07)
    bx(g, "Plaster", 0, -.15, 2.9, 4.0, .3, 4.2, .03)
    bx(g, "FabricBlue", 0, -.33, 3.0, 2.8, .06, 3.8, .02)
    for s in (-1, 1):
        lathe(g, "Marble", s * 1.7, -1.35, 2.9, [(.34, 0), (.34, .16), (.24, .3), (.21, 3.5), (.24, 3.6), (.36, 3.9), (.36, 4.05)], 10)
        candle(g, s * 1.0, -1.5, 2.9, .5)
    bx(g, "Marble", 0, -.85, 6.95, 4.6, 1.9, .4, .06)
    R.prism(g["Marble"], [(-2.4, 7.35), (2.4, 7.35), (0, 8.8)], -1.8, 0)
    g["Gold"].hcyl(0, -1.84, 7.85, .36, .1, axis="y", seg=14)
    R.figure(g, "Bronze", s=.46, x=0, y=-.95, z=2.9)
    lathe(g, "Bronze", 0, -1.62, 2.9, [(.16, 0), (.1, .1), (.26, .26), (.28, .32)], 8)
    lathe(g, "Glow", 0, -1.62, 3.2, [(.06, 0), (.1, .08), (.01, .3)], 6)
    for x, m in ((-.55, "Bread"), (.55, "Porphyry")):
        ball(g, m, x, -1.65, 3.05, .15)


def altar(g):
    """제단: 층단, 돌림띠, 황소 대신 불꽃 새김, 화로. 폭 5"""
    for w, z, h in ((6.4, 0, .5), (5.6, .5, .4)):
        bx(g, "MarbleDark", 0, 0, z, w, w * .72, h, .08)
    bx(g, "Marble", 0, 0, .9, 4.4, 2.9, 2.7, .06)
    for z, w in ((.9, 4.9), (3.4, 4.9), (3.65, 5.2)):
        bx(g, "MarbleDark", 0, 0, z, w, w * .7, .28, .07)
    for x in (-1.3, 0, 1.3):
        R.prism(g["Gold"], [(x - .35, 1.6), (x + .35, 1.6), (x + .42, 2.2), (x + .15, 2.1), (x, 3.0), (x - .15, 2.1), (x - .42, 2.2)], -1.56, -1.4)
    for s in (-1, 1):
        rod(g, "Marble", (s * 2.3, -1.7, 4.1), (s * 2.3, 1.7, 4.1), .32, seg=10)
        g["Gold"].hcyl(s * 2.3, -1.74, 4.1, .2, .1, axis="y", seg=10)
    lathe(g, "Bronze", 0, 0, 3.93, [(.5, 0), (.4, .12), (.4, .3), (1.25, .75), (1.4, .95), (1.3, 1.0)], 14)
    for k, (x, y, r) in enumerate(((-.5, .1, .3), (.35, -.3, .34), (.1, .4, .3), (-.1, -.1, .36), (.6, .3, .26))):
        bx(g, "Lava" if k % 2 else "Soot", x, y, 4.8, r * 1.8, r * 1.5, .4, .1, rz=k)
    for x, y, h in ((-.2, 0, 2.0), (.35, .1, 1.4), (-.5, -.2, 1.1)):
        lathe(g, "Glow", x, y, 5.0, [(.24, 0), (.36, h * .3), (.14, h * .7), (.01, h)], 6)
    g["LampPt"].box(0, 0, 7, .6, .6, .6)
    jar(g, 1.6, -.9, 3.93, .6, "Bronze")
    lathe(g, "Silver", -1.6, -.9, 3.93, [(.2, 0), (.5, .12), (.52, .18)], 12)


def herb_rack(g):
    """매단 약초 걸이(천장 = z 0). 폭 8"""
    for x in (-3.6, 3.6):
        rod(g, "Leather", (x, 0, 0), (x, 0, -1.6), .05, seg=5)
    rod(g, "Wood", (-4, 0, -1.65), (4, 0, -1.65), .12, seg=7)
    for k, (x, m, h) in enumerate(((-3.3, "Herb", 1.9), (-2.5, "Bread", 1.5), (-1.7, "Herb", 2.2), (-.8, "FabricGold", 1.4), (0.1, "Herb", 1.8), (1.0, "Porphyry", 1.5), (1.8, "Herb", 2.1), (2.6, "Linen", 1.6), (3.3, "Herb", 1.7))):
        rod(g, "Leather", (x, 0, -1.6), (x, 0, -2.0), .1, seg=6)
        for j in range(5):
            a = 2 * PI * j / 5 + k
            rod(g, m, (x + .05 * math.cos(a), .05 * math.sin(a), -1.95), (x + .3 * math.cos(a), .3 * math.sin(a), -1.95 - h * (.8 + .05 * j)), .07, .17, 5)


def alchemy_table(g):
    """약 짓는 탁자: 절구, 증류기, 저울, 병. 폭 6.4 깊이 2.8"""
    bx(g, "WoodLight", 0, 0, 2.75, 6.6, 2.8, .26, .06)
    for x in (-2.9, 2.9):
        for y in (-1.05, 1.05):
            lathe(g, "Wood", x, y, 0, [(.2, 0), (.26, .2), (.15, .5), (.22, 1.4), (.15, 2.3), (.24, 2.75)], 8)
    bx(g, "Wood", 0, 0, .7, 5.8, 2.1, .2, .04)
    for x, m in ((-2, "Terracotta"), (-.9, "Travertine"), (1.9, "Terracotta")):
        jar(g, x, 0, .9, 1.0, m)
    bx(g, "Wood", .6, 0, .9, 1.3, 1.2, .8, .05)
    lathe(g, "BasaltLight", -2.3, -.2, 3.01, [(.38, 0), (.42, .1), (.34, .25), (.56, .75), (.6, .8)], 12)   # 절구
    rod(g, "Marble", (-2.25, -.2, 3.3), (-1.8, .15, 4.4), .11, .16, 8)
    lathe(g, "Bronze", -.4, .2, 3.01, [(.5, 0), (.5, .1), (.36, .2), (.36, .5), (.48, .6)], 10)              # 화로 + 증류기
    lathe(g, "Lava", -.4, .2, 3.5, [(.3, 0), (.3, .12)], 8)
    lathe(g, "GlassGreen", -.4, .2, 3.66, [(.3, 0), (.52, .3), (.5, .6), (.2, .95), (.16, 1.3), (.3, 1.6), (.05, 1.85)], 10)
    rod(g, "GlassGreen", (-.2, .2, 5.2), (.95, .1, 4.4), .08, seg=6)
    flask(g, 1.05, .1, 3.01, "HotWater", 1.5)
    rod(g, "Bronze", (2.2, .4, 3.0), (2.2, .4, 5.0), .07, seg=6)                                               # 저울
    lathe(g, "Bronze", 2.2, .4, 3.01, [(.45, 0), (.4, .1), (.1, .2)], 10)
    rod(g, "Bronze", (1.4, .4, 4.75), (3.0, .4, 4.95), .05, seg=6)
    for x, z in ((1.45, 4.76), (2.95, 4.94)):
        for a in (0, 2.1, 4.2):
            rod(g, "Bronze", (x, .4, z), (x + .3 * math.cos(a), .4 + .3 * math.sin(a), z - .9), .015, seg=4)
        lathe(g, "Bronze", x, .4, z - .98, [(.12, 0), (.36, .1)], 10)
    ball(g, "Herb", 1.45, .4, 3.95, .16)
    for k, (x, y, m) in enumerate(((-1.4, -.8, "GlassGreen"), (-1.0, -1.0, "Porphyry"), (.3, -.9, "HotWater"), (1.9, -.8, "GlassGreen"))):
        flask(g, x, y, 3.01, m, 1.0)
    bx(g, "Parchment", 2.6, -.7, 3.01, .9, 1.1, .04, .01, rz=.2)


def basin(g):
    """목욕장 큰 돌대야(라브룸): 물이 넘치는 그릇. 지름 6"""
    lathe(g, "MarbleDark", 0, 0, 0, [(1.6, 0), (1.6, .3), (1.3, .45)], 16)
    lathe(g, "Marble", 0, 0, .45, [(1.2, 0), (.7, .3), (.6, 1.3), (.8, 1.7), (1.3, 1.95)], 14)
    lathe(g, "Marble", 0, 0, 2.3, [(1.2, 0), (2.5, .55), (3.0, 1.1), (3.1, 1.2), (3.1, 1.4), (2.75, 1.4)], 20)
    lathe(g, "HotWater", 0, 0, 3.5, [(2.7, 0), (2.7, .24)], 20)
    for k in range(10):
        a = 2 * PI * k / 10
        g["Marble"].obox(2.25 * math.cos(a), 2.25 * math.sin(a), 2.85, .34, .3, 1.1, rz=a, ry=-.95)
    lathe(g, "Bronze", 0, 0, 3.6, [(.4, 0), (.2, .3), (.14, 1.0), (.3, 1.3), (.05, 1.5)], 8)
    g["Vent"].box(0, 0, 4.4, .6, .6, .6)


def sacks(g):
    """자루·통·암포라 더미. 폭 7"""
    x, y = -2.3, .2                                                                  # 통
    for k in range(12):
        a = 2 * PI * k / 12
        for z, r, h, t in ((0, 1.0, 1.35, .12), (1.3, 1.0, 1.35, -.12)):
            g["Wood" if k % 2 else "WoodLight"].obox(x + 1.02 * math.cos(a), y + 1.02 * math.sin(a), z + h / 2, .14, .56, h, rz=a, ry=t)
    for z, r in ((.3, 1.06), (1.25, 1.18), (2.2, 1.06)):
        R.ring_band(g["Iron"], x, y, z, r - .06, r + .03, .16, 12)
    lathe(g, "WoodLight", x, y, 2.45, [(.95, 0), (.95, .1)], 12)
    lathe(g, "Wood", x, y, .02, [(.9, 0), (.9, .1)], 12)
    for x, y, s, m in ((.1, .4, 1.0, "Linen"), (1.4, .1, 1.1, "Leather"), (.7, -1.1, .85, "Linen")):
        lathe(g, m, x, y, 0, [(.62 * s, 0), (.86 * s, .4 * s), (.8 * s, 1.1 * s), (.45 * s, 1.6 * s), (.2 * s, 1.78 * s), (.42 * s, 2.1 * s)], 10)
        lathe(g, "Wood", x, y, 1.7 * s, [(.25 * s, 0), (.25 * s, .1)], 8)
    lathe(g, "Bread", .7, -1.1, 1.62, [(.32, 0), (.2, .22), (.02, .3)], 8)
    bx(g, "Wood", 3.2, 0, 0, 1.7, 2.8, .3, .05)                                      # 암포라 틀
    for y in (-.9, .1, 1.1):
        bx(g, "Wood", 3.2, y - .5, .3, 1.5, .14, .9, .03)
        amphora(g, 3.2, y - .02, .2, .9, "Terracotta" if y != .1 else "Travertine")


def notice(g):
    """게시판: 지붕 달린 널판, 핀 꽂은 방(榜) 여섯. 폭 6"""
    for x in (-2.8, 2.8):
        bx(g, "Wood", x, 0, 0, .4, .4, 7, .05)
        bx(g, "BasaltLight", x, 0, 0, 1.0, 1.0, .5, .1)
    for k, z in enumerate((2.6, 3.55, 4.5, 5.45)):
        bx(g, "WoodLight" if k % 2 else "Wood", 0, 0, z, 5.3, .2, .92, .03)
    for s in (-1, 1):
        g["Tile"].obox(0, s * .62, 7.15, 6.8, 1.5, .16, rx=-s * .5)
    bx(g, "Wood", 0, 0, 7.36, 7, .3, .24, .05)
    for x, z, w, h, r, m in ((-1.9, 4.6, 1.1, 1.5, .05, "Parchment"), (-.6, 4.3, 1.0, 1.7, -.06, "Linen"), (.8, 4.8, 1.3, 1.2, .03, "Parchment"), (2.0, 4.2, .9, 1.6, -.04, "Linen"), (-1.6, 2.9, 1.3, 1.2, -.03, "Linen"), (1.1, 2.9, 1.4, 1.1, .05, "Parchment")):
        g[m].obox(x, -.13, z + h / 2, w, .04, h, ry=r)
        ball(g, "Fabric", x, -.18, z + h - .12, .07, seg=6)
        for k in range(int(h / .28) - 1):
            g["Soot"].obox(x, -.155, z + h - .4 - k * .22, w * (.7 if k % 3 else .5), .02, .05, ry=r)


def loom(g):
    """베틀(등 = y 0): 날실, 짜던 천, 추. 폭 5 높이 7.4"""
    for x in (-2.3, 2.3):
        g["Wood"].obox(x, -.6, 3.7, .3, .34, 7.5, rx=-.1)
        rod(g, "Wood", (x, -.5, 3), (x, -1.7, 0), .12, seg=6)
    rod(g, "Wood", (-2.8, -.28, 7.0), (2.8, -.28, 7.0), .2, seg=8)
    rod(g, "Wood", (-2.6, -.9, 3.0), (2.6, -.9, 3.0), .1, seg=6)
    g["Fabric"].obox(0, -.5, 5.9, 3.8, .1, 2.0, rx=-.1)
    for z in (5.2, 5.7, 6.3):
        g["FabricGold"].obox(0, -.4 - .16 * (6.9 - z), z, 3.82, .12, .14, rx=-.1)
    for k in range(13):
        x = -1.8 + .3 * k
        rod(g, "Linen", (x, -.62, 4.95), (x, -1.02, 1.2), .025, seg=4)
        if k % 2 == 0:
            lathe(g, "Terracotta", x + .15, -1.03, .8, [(.08, 0), (.2, .08), (.16, .42), (.06, .5)], 7)
    bx(g, "WoodLight", 1.7, -2.4, 0, 1.4, 1.2, .8, .06)
    for x, y, m in ((1.4, -2.5, "Fabric"), (1.9, -2.2, "FabricGold"), (1.85, -2.65, "FabricBlue")):
        ball(g, m, x, y, .95, .28)


FURN = {
    "Counter": counter, "Shelf_Goods": shelf_goods, "Scroll_Rack": scroll_rack, "Desk": desk, "Chest": chest, "Strongbox": strongbox, "Vault_Door": vault_door,
    "Forge": forge, "Anvil": anvil, "Weapon_Rack": weapon_rack, "Armor_Stand": armor_stand, "Grindstone": grindstone,
    "Table_Long": table_long, "Table_Round": table_round, "Bed": bed, "Wardrobe": wardrobe, "Fireplace": fireplace, "Bread_Oven": bread_oven,
    "Oil_Lamp": oil_lamp, "Chandelier": chandelier, "Rug": rug, "Tapestry": tapestry, "Lararium": lararium, "Altar": altar,
    "Herb_Rack": herb_rack, "Alchemy_Table": alchemy_table, "Basin": basin, "Sacks": sacks, "Notice": notice, "Loom": loom,
}
PREFIX = {"F%02d" % i: "F_" + n for i, n in enumerate(FURN)}         # Roman_Kit.luau 의 앞머리 표와 같다


def check(objs):
    """열린 변·뒤집힌 덩어리 검사(무기에서 속이 비쳐 보인 사고). 붙은 조각마다 부피 부호를 잰다"""
    bad = []
    for ob in objs:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        op = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        seen, neg = set(), 0
        for f in bm.faces:
            if f in seen:
                continue
            st, isl = [f], []
            seen.add(f)
            while st:
                q = st.pop()
                isl.append(q)
                for e in q.edges:
                    for n in e.link_faces:
                        if n not in seen:
                            seen.add(n)
                            st.append(n)
            c = isl[0].calc_center_median()
            if sum((q.calc_center_median() - c).dot(q.normal) * q.calc_area() for q in isl) < -1e-4:
                neg += 1
        bm.free()
        if op or neg:
            bad.append("%s 열린 변 %d 뒤집힘 %d" % (ob.name, op, neg))
    return bad


def points(g):
    """등불(LampPt)·김(Vent) 상자를 메시에서 빼서 자리 목록으로 돌려준다 — 합쳐 두면 등불이 한 곳에 하나만 켜진다"""
    out = {}
    for k in ("LampPt", "Vent"):
        vs = [v.co.copy() for v in g[k].bm.verts]
        out[k] = [[round(sum(v[i] for v in vs[j:j + 8]) / 8, 2) for i in range(3)] for j in range(0, len(vs), 8)]
        g[k].bm.clear()
    return out


def finish(g, cap=9500):
    """재질마다 오브젝트로. cap 을 넘으면 붙은 조각 단위로 나눠 이름 뒤에 ~2, ~3 을 단다. 돌려주는 값 = (오브젝트들, 삼각형)"""
    objs, tris = [], 0
    for k in R.PALETTE:
        bmesh.ops.dissolve_degenerate(g[k].bm, dist=1e-3, edges=g[k].bm.edges)
        ob = g[k].finish()
        n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        tris += n
        if n <= cap:
            objs.append(ob) if n else bpy.data.objects.remove(ob, do_unlink=True)
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        seen, lots = set(), [[[], 0]]
        for f in bm.faces:
            if f in seen:
                continue
            st, isl = [f], []
            seen.add(f)
            while st:
                q = st.pop()
                isl.append(q)
                for e in q.edges:
                    for m in e.link_faces:
                        if m not in seen:
                            seen.add(m)
                            st.append(m)
            t = sum(len(q.verts) - 2 for q in isl)
            if lots[-1][1] + t > cap:
                lots.append([[], 0])
            lots[-1][0] += [q.index for q in isl]
            lots[-1][1] += t
        bm.free()
        for i, (idx, t) in enumerate(lots):
            idx = set(idx)
            b2 = bmesh.new()
            b2.from_mesh(ob.data)
            b2.faces.ensure_lookup_table()
            bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.index not in idx], context="FACES")
            me = bpy.data.meshes.new(ob.name)
            b2.to_mesh(me)
            b2.free()
            me.materials.append(ob.data.materials[0])
            o = bpy.data.objects.new(ob.name + ("~%d" % (i + 1) if i else ""), me)
            bpy.context.collection.objects.link(o)
            objs.append(o)
        nm = ob.name
        bpy.data.objects.remove(ob, do_unlink=True)
        objs[-len(lots)].name = nm
    return objs, tris


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    L.clear_scene()
    names = args or list(FURN)
    objs, bad, pts = [], [], {}
    pre = {v: k for k, v in PREFIX.items()}
    cols = 6
    for i, n in enumerate(names):
        g = R.G(pre["F_" + n])
        FURN[n](g)
        pts["F_" + n] = points(g)
        mine, tris = finish(g)
        bad += check(mine)
        print("  %-14s %2d 메시 %6d 삼각형" % (n, len(mine), tris))
        objs.append(mine)
    print("@@ 이상:", bad or "없음")
    if not args:
        json.dump(pts, open(os.path.join(HERE, "KalodorFurn.json"), "w", encoding="utf-8"))
        flat = [o for m in objs for o in m]
        mk = L.Group("RomanOrigin_Marker", L.material("Basalt", R.PALETTE))
        mk.box(0, 0, 0, .8, .8, .8)
        flat.append(mk.finish())
        bpy.ops.object.select_all(action="DESELECT")
        for o in flat:
            o.select_set(True)
        bpy.context.view_layer.objects.active = flat[0]
        bpy.ops.export_scene.fbx(filepath=os.path.join(HERE, "KalodorFurn.fbx"), use_selection=True, global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                                 axis_forward="-Z", axis_up="Y", object_types={"MESH"}, mesh_smooth_type="FACE", use_mesh_modifiers=True, bake_space_transform=False)
        bpy.data.objects.remove(flat[-1], do_unlink=True)
    for i, mine in enumerate(objs):                                                  # 한 판에 늘어놓고 찍는다
        for o in mine:
            up = 13 if names[i] in ("Chandelier", "Herb_Rack") else 0
            o.location = ((i % cols) * 14, (i // cols) * -15, up * .5)
    out = os.environ.get("FURN_OUT", HERE)
    for r in range((len(names) + cols - 1) // cols):
        L.render(out, "furn_%d" % r, (35, -r * 15 - 46, 30), (35, -r * 15, 3.2), (2000, 620))
        # 앞줄이 가리지 않게 찍은 줄은 치운다
    print("done")


if __name__ == "__main__":
    main()
