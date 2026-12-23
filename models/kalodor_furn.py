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
    # 납틀 창(네온 아님)과 살림: Roman_Kit.luau SKIN 과 같은 이름
    "Amber": "#6E4A22", "AmberDeep": "#4C3218", "AmberPale": "#8E6A36", "AmberGreen": "#565C38", "Lead": "#2E2F33", "Ash": "#6A6560", "Copper": "#8A5236", "Straw": "#9A844E", "Cheese": "#B8944A", "WoodDark": "#2A201A",
})
PI = math.pi


# ---------------------------------------------------------------- 도형
def bx(g, m, x, y, z, w, d, h, b=0.05, rx=0.0, ry=0.0, rz=0.0):
    """모서리를 살짝 깎은 상자. (x, y) 가운데, z = 밑면"""
    bm = bmesh.new()                                                        # 큰 묶음에 바로 bmesh.ops 를 쓰면 느리다
    M = Matrix.Translation((x, y, z + h / 2)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rx, 4, "X")
    vs = bmesh.ops.create_cube(bm, size=1.0, matrix=M @ Matrix.Diagonal((w, d, h, 1)))["verts"]
    b = min(b, w * 0.3, d * 0.3, h * 0.3)
    if b > 0.012:
        bmesh.ops.bevel(bm, geom=list({e for v in vs for e in v.link_edges}), offset=b, segments=1, affect="EDGES")
    bm.verts.index_update()
    g[m].add_mesh([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
    bm.free()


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
    """항아리: 굽, 어깨의 띠 둘, 벌어진 전과 어두운 속"""
    lathe(g, m, x, y, z, [(.25 * s, 0), (.26 * s, .05 * s), (.22 * s, .08 * s), (.42 * s, .38 * s), (.47 * s, .7 * s), (.4 * s, .93 * s), (.19 * s, 1.14 * s), (.17 * s, 1.24 * s), (.25 * s, 1.37 * s), (.26 * s, 1.42 * s), (.19 * s, 1.42 * s), (.14 * s, 1.34 * s)], 16)
    for h, r, w in ((.7, .472, .05), (.82, .445, .03)):
        lathe(g, "Travertine" if m == "Terracotta" else "PlasterRed", x, y, z + h * s, [(r * s - .01, 0), (r * s + .008, .01 * s), (r * s + .004, w * s), (r * s - .02, w * s + .01)], 16)


def amphora(g, x, y, z, s=1.0, m="Terracotta", lean=0.0):
    lathe(g, m, x, y, z, [(.08 * s, 0), (.12 * s, .16 * s), (.3 * s, .5 * s), (.47 * s, .9 * s), (.53 * s, 1.35 * s), (.49 * s, 1.8 * s), (.32 * s, 2.12 * s), (.19 * s, 2.34 * s), (.17 * s, 2.78 * s), (.27 * s, 2.86 * s), (.28 * s, 2.98 * s), (.2 * s, 2.98 * s), (.15 * s, 2.86 * s)], 16)
    lathe(g, "Travertine" if m == "Terracotta" else "PlasterRed", x, y, z + 1.72 * s, [(.49 * s, 0), (.515 * s, .02 * s), (.5 * s, .09 * s), (.46 * s, .1 * s)], 16)
    for k in (-1, 1):
        p = [(x + k * u * s, y, z + h * s) for u, h in ((.17, 2.72), (.42, 2.72), (.55, 2.55), (.56, 2.28), (.46, 1.86))]
        for a, b in zip(p, p[1:]):
            rod(g, m, a, b, .055 * s, seg=8)
        for q in p[1:-1]:
            ball(g, m, *q, .055 * s, seg=8)


def flask(g, x, y, z, m="GlassGreen", s=1.0):
    lathe(g, m, x, y, z, [(.2 * s, 0), (.29 * s, .08 * s), (.31 * s, .2 * s), (.28 * s, .38 * s), (.15 * s, .53 * s), (.085 * s, .62 * s), (.085 * s, .88 * s), (.13 * s, .9 * s), (.13 * s, .95 * s)], 14)
    lathe(g, "Leather", x, y, z + .92 * s, [(.075 * s, 0), (.095 * s, .12 * s), (.07 * s, .15 * s)], 10)


def cup(g, x, y, z, m="Bronze"):
    lathe(g, m, x, y, z, [(.17, 0), (.17, .03), (.05, .07), (.075, .13), (.05, .19), (.16, .29), (.21, .5), (.215, .54), (.18, .54), (.13, .36)], 14)


def plate(g, x, y, z, r=.42, m="Terracotta"):
    """접시: 굽, 돋은 테, 안쪽 돌림 줄"""
    lathe(g, m, x, y, z, [(r * .55, 0), (r * .6, .02), (r * .95, .08), (r, .11), (r * .97, .13), (r * .72, .09)], 18)
    lathe(g, "Bronze" if m != "Bronze" else "Gold", x, y, z + .085, [(r * .7, 0), (r * .7, .012), (r * .62, .014)], 18)


def loaf(g, x, y, z, r=.4):
    lathe(g, "Bread", x, y, z, [(r * .88, 0), (r, .1), (r * .96, .2), (r * .72, .32), (r * .3, .4)], 14)
    for k in range(3):                                                           # 칼집: 등을 따라 셋
        a, q = .5, (k - 1) * r * .42
        g["Linen"].obox(x - q * math.sin(a), y + q * math.cos(a), z + (.395 if k == 1 else .34), r * (.9 if k == 1 else .6), .05, .03, rz=a)


def candle(g, x, y, z, h=.6):
    """초: 받침 접시, 흘러내린 촛농, 심지, 불"""
    lathe(g, "Bronze", x, y, z, [(.22, 0), (.27, .05), (.24, .06), (.1, .05), (.08, .14)], 14)
    lathe(g, "Linen", x, y, z + .12, [(.1, 0), (.085, .06), (.078, h - .03), (.09, h), (.05, h + .01)], 10)
    for a, f in ((.4, .55), (2.3, .3), (4.2, .72)):
        rod(g, "Linen", (x + .08 * math.cos(a), y + .08 * math.sin(a), z + .1 + h), (x + .085 * math.cos(a), y + .085 * math.sin(a), z + .1 + h * (1 - f)), .02, .03, 5)
    rod(g, "Soot", (x, y, z + .12 + h), (x + .01, y, z + .2 + h), .012, seg=5)
    lathe(g, "Glow", x, y, z + .16 + h, [(.02, 0), (.055, .08), (.035, .16), (.005, .28)], 8)


def oil_pot(g, x, y, z, a, m="Terracotta"):
    """작은 기름등: 배 부른 몸, 주둥이(a 쪽), 검게 그을린 끝, 심지와 불"""
    c, s = math.cos(a), math.sin(a)
    lathe(g, m, x, y, z, [(.13, 0), (.13, .03), (.26, .11), (.27, .17), (.2, .25), (.09, .27), (.08, .23)], 14)
    rod(g, m, (x + .18 * c, y + .18 * s, z + .13), (x + .38 * c, y + .38 * s, z + .2), .09, .07, 8)
    rod(g, "Soot", (x + .36 * c, y + .36 * s, z + .195), (x + .41 * c, y + .41 * s, z + .215), .075, .06, 8)
    rod(g, "Linen", (x + .38 * c, y + .38 * s, z + .21), (x + .42 * c, y + .42 * s, z + .3), .018, seg=5)
    lathe(g, "Glow", x + .42 * c, y + .42 * s, z + .27, [(.02, 0), (.06, .08), (.035, .18), (.005, .3)], 8)


def scroll(g, x, y, z, ln=1.0, rz=0.0, m="Parchment"):
    c, s = math.cos(rz) * ln / 2, math.sin(rz) * ln / 2
    rod(g, m, (x - c, y - s, z + .13), (x + c, y + s, z + .13), .13, seg=12)
    rod(g, "WoodLight", (x - c * 1.22, y - s * 1.22, z + .13), (x + c * 1.22, y + s * 1.22, z + .13), .045, seg=8)
    for q in (-1.22, 1.22):
        ball(g, "Bronze", x + c * q, y + s * q, z + .13, .065, seg=8)
    rod(g, "Fabric", (x - c * .1, y - s * .1, z + .13), (x + c * .1, y + s * .1, z + .13), .14, seg=12)


def stool(g, x, y, z=0.0):
    lathe(g, "WoodLight", x, y, z + 1.5, [(.62, 0), (.7, .06), (.7, .2), (.64, .26), (.3, .235)], 16)
    for q in (-.23, .23):                                                          # 앉은 자리의 널 이음과 나무못
        g["WoodDark"].box(x + q, y, z + 1.752, .02, 1.1, .012)
    for a in (.4, 2.5, 4.6):
        ball(g, "Wood", x + .44 * math.cos(a), y + .44 * math.sin(a), z + 1.745, .055, .03, 8)
    for k in range(3):
        a = 2 * PI * k / 3 + .4
        rod(g, "Wood", (x + .62 * math.cos(a), y + .62 * math.sin(a), z), (x + .4 * math.cos(a), y + .4 * math.sin(a), z + 1.52), .1, .09, 10)
    for k in range(3):
        a, b = 2 * PI * k / 3 + .4, 2 * PI * (k + 1) / 3 + .4
        rod(g, "Wood", (x + .54 * math.cos(a), y + .54 * math.sin(a), z + .55), (x + .54 * math.cos(b), y + .54 * math.sin(b), z + .55), .05, seg=6)


def bench(g, x, y, ln, rz=0.0, z=0.0):
    c, s = math.cos(rz), math.sin(rz)
    for k, w in ((-.36, .66), (.36, .66)):
        bx(g, "WoodLight", x - s * k, y + c * k, z + 1.45, ln, w, .22, .05, rz=rz)
    for u in (-ln / 2 + .7, ln / 2 - .7):
        bx(g, "Wood", x + c * u, y + s * u, z, .24, 1.2, 1.45, .04, rz=rz)
        for k in (-.36, .36):
            nail(g, "Iron", x + c * u - s * k, y + s * u + c * k, z + 1.67, .055)
    bx(g, "Wood", x, y, z + .55, ln - 1.4, .16, .26, .03, rz=rz)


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
    bx(g, "Brick", 0, -.5, .4, 10.6, 1.2, 2.6, .04)                               # 뒤(+y)는 주인 쪽 선반칸(kalodor_wares 가 채운다)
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
    """금고 문(등 = y 0): 쇠시리 문틀에 큰 못 · 톱니가 물린 둥근 빗장 여섯 · 살이 휜 손잡이 바퀴 · 열쇠 구멍 둘 · 굵은 돌쩌귀. 지름 9.4"""
    import kalodor_relics as C
    import kalodor_street as K
    import kalodor_wares as W
    z = 4.4
    M = C.front(0, 0, z)
    P = lambda a, r, d=0.0: M @ Vector((r * math.cos(a), r * math.sin(a), d))
    W.turn(g, "Iron", M, [(3.3, 0), (4.34, 0), (4.4, .08), (4.4, .5), (4.28, .62), (4.0, .66), (3.94, .58), (3.86, .58), (3.8, .7), (3.3, .7)], 48)                       # 문틀
    W.turn(g, "Bronze", M, [(3.2, .5), (3.76, .5), (3.76, .76), (3.68, .88), (3.52, .88), (3.44, .8), (3.36, .86), (3.2, .86)], 48)                                         # 청동 테
    W.turn(g, "BasaltLight", M, [(3.14, .7), (3.14, .92), (3.06, .96), (2.74, .96), (2.66, .9), (.4, .9)], 48)                                                                            # 문짝
    for k in range(24):                                                                         # 문틀 못
        a = 2 * PI * (k + .5) / 24
        ball(g, "Bronze" if k % 2 else "Silver", *P(a, 4.14, .66), .13)
    for k in range(6):                                                                          # 문틀을 문 빗장집
        a = PI * k / 3 + PI / 6
        F = M @ C.RZ(a)
        K.loft(g, "Bronze", [[F @ Vector((x, y * s, d)) for x, y in ((3.98, -.5), (4.7, -.42), (4.7, .42), (3.98, .5))] for d, s in ((.02, 1), (.78, 1), (.88, .86))])
        for y in (-.26, .26):
            ball(g, "Gold", *(F @ Vector((4.48, y, .88))), .085)
        C.tube(g, "Silver", F, [(1.34, 0, 1.12), (3.98, 0, 1.12), (4.06, 0, 1.12)], .23, .23, 16)                                                                      # 빗장
        W.turn(g, "Iron", F @ C.T(3.72, 0, 1.12) @ C.RY(PI / 2), [(.2, 0), (.32, .03), (.32, .2), (.2, .23)], 16)
        for x in (2.02, 3.1):                                                                    # 빗장을 문 고리쇠
            K.loft(g, "Iron", [[F @ Vector((x + u, y, d)) for y, d in ((-.52, .78), (-.52, .94), (-.36, .98), (-.32, 1.3), (-.16, 1.44), (.16, 1.44), (.32, 1.3), (.36, .98), (.52, .94), (.52, .78))] for u in (-.17, .17)])
            for y in (-.44, .44):
                ball(g, "Bronze", *(F @ Vector((x, y, .96))), .07, seg=6)
        for i in range(7):                                                                        # 빗장 옆구리의 톱니
            K.loft(g, "Silver", [[F @ Vector((1.44 + .066 * i + u * s, y, d)) for u, d in ((-.022, 1.2), (.022, 1.2), (.022, 1.42), (-.022, 1.42))] for y, s in ((-.12, 1), (.12, 1))])
    pts = []                                                                                    # 가운데 큰 톱니바퀴
    for k in range(36):
        a = 2 * PI * k / 36
        pts += [(r * math.cos(a + o), r * math.sin(a + o)) for r, o in ((1.42, 0), (1.62, .03), (1.62, .085), (1.42, .115))]
    K.loft(g, "Bronze", [[M @ Vector((x * s, y * s, d)) for x, y in pts] for d, s in ((.74, 1), (1.16, 1), (1.2, .975))])
    W.torus(g, "Gold", M @ C.T(0, 0, 1.2), 1.2, .05, 40, 6)
    for k in range(6):
        ball(g, "Iron", *P(PI * k / 3, 1.02, 1.2), .1)
    W.turn(g, "Iron", M, [(.72, 1.1), (.76, 1.3), (.6, 1.4), (.4, 1.46), (.34, 1.6), (.34, 1.9), (.5, 1.96), (.58, 2.06), (.58, 2.2), (.5, 2.28), (.2, 2.3)], 28)            # 굴대와 살통
    W.turn(g, "Gold", M, [(.36, 2.26), (.36, 2.32), (.28, 2.35)], 24)
    K.blaze(g, "Bronze", M @ C.T(0, -.2, 2.33), .2, .05)
    W.torus(g, "Bronze", M @ C.T(0, 0, 2.14), 1.66, .125, 48, 10)                                                                                                       # 손잡이 바퀴
    for k in range(6):
        F = M @ C.RZ(PI * k / 3 + .2)
        C.tube(g, "Bronze", F, C.curve([(.5, 0, 2.13), (.85, .1, 2.17), (1.25, .08, 2.17), (1.64, 0, 2.14)], 4), .12, .085, 10)
        W.torus(g, "Gold", F @ C.T(1.02, .1, 2.17) @ C.RY(PI / 2), .12, .035, 14, 6)
        W.turn(g, "WoodDark" if k % 2 else "Wood", F @ C.T(1.74, 0, 2.14) @ C.RY(PI / 2), [(.07, 0), (.1, .06), (.15, .2), (.15, .36), (.1, .46), (.02, .5)], 12)
    for s in (-1, 1):                                                                            # 열쇠 구멍
        F = M @ C.T(s * 2.26, 0, .9)
        W.turn(g, "Bronze", F, [(.4, -.05), (.42, .06), (.34, .12), (.3, .1)], 20)
        W.turn(g, "Soot", F @ C.T(0, .06, 0), [(.09, .08), (.09, .125)], 12)
        K.loft(g, "Soot", [[F @ Vector((x, y, d)) for x, y in ((-.035, .04), (.035, .04), (.075, -.19), (-.075, -.19))] for d in (.08, .128)])
    for zz in (1.6, 7.2):                                                                        # 돌쩌귀
        for i, (a, b, m) in enumerate(((-.78, -.28, "Iron"), (-.25, .25, "Bronze"), (.28, .78, "Iron"))):
            lathe(g, m, -4.6, -.5, zz + a, [(.3, 0), (.35, .05), (.35, b - a - .05), (.3, b - a)], 18)
        lathe(g, "Silver", -4.6, -.5, zz - .92, [(.1, 0), (.2, .05), (.16, .16), (.16, 1.7), (.22, 1.74), (.16, 1.9), (.04, 1.94)], 14)
        s = 1 if zz > z else -1
        K.loft(g, "Iron", [[(x, y, zz + h + s * (-.12) * max(0, x + 4) * 1.2) for y, h in ((-.3, -.3 * w), (-t, -.3 * w), (-t - .08, 0), (-t, .3 * w), (-.3, .3 * w))] for x, w, t in ((-4.45, 1, .72), (-3.9, .95, .8), (-3.2, .8, .9), (-2.7, .95, .96), (-2.5, .2, .96))])
        for x in (-4.0, -3.45, -2.85):
            ball(g, "Bronze", x, -.9 - .1 * (x + 4), zz + s * (-.12) * max(0, x + 4) * 1.2, .1)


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
    """무기 걸이(등 = y 0): 깎은 기둥과 결 진 가로대 · 가죽 고리에 건 글라디우스 셋(하나는 칼집째) · 필룸 둘 · 날개 무늬 스쿠툼 · 아래 선반의 가죽 꾸러미. 폭 8 높이 8.7"""
    import kalodor_relics as C
    import kalodor_street as K
    import kalodor_wares as W
    from kalodor_relics import RX, RY, RZ, T
    I = Matrix()
    for x in (-3.8, 3.8):
        bx(g, "Wood", x, -.35, .3, .4, .5, 7.8, .07)
        K.loft(g, "Wood", [[(x + u, y, h) for y, h in ((0, 0), (-1.6, 0), (-1.6, .22), (-1.3, .34), (-.9, .4), (-.72, .62), (-.66, .95), (-.04, .95))] for u in (-.27, .27)])                     # 까치발 받침
        lathe(g, "Bronze", x, -.35, 8.06, [(.2, 0), (.3, .05), (.3, .13), (.17, .2), (.2, .3), (.24, .4), (.17, .52), (.03, .58)], 16)
        for z in (.98, 7.7):
            bx(g, "Iron", x, -.35, z, .47, .57, .2, .03)
        for z in (2.62, 6.62):                                                                                                                                                  # 가로대를 꿴 쐐기
            bx(g, "WoodLight", x + (.32 if x > 0 else -.32), -.35, z - .3, .14, .16, .62, .03)
    for k, z in enumerate((2.62, 6.62)):
        K.board(g, "Wood", T(0, -.35, z) @ RX(PI / 2), 8.3, .46, .34, k + 4, 5)
        for x in (-3.8, 3.8):
            nail(g, "Iron", x, -.62, z, .08)
    for k, y in enumerate((-.62, -1.12)):                                                                                                                                       # 아래 선반
        K.board(g, "WoodLight" if k else "Wood", T(0, y, .52), 7.3, .46, .18, k + 9, 4)
    K.board(g, "Wood", T(0, -.36, 7.42) @ RX(PI / 2), 7.2, .5, .14, 12, 3)                                                                                                     # 이마널: 불꽃과 소용돌이
    K.blaze(g, "Bronze", C.front(0, -.43, 7.24), .3, .07)
    for s in (-1, 1):
        C.tube(g, "Bronze", C.front(s * .95, -.44, 7.42), C.spiral(.17, .03, 1.4, 18, PI if s > 0 else 0, s), .035, .025, 6)
        C.tube(g, "Bronze", I, [(s * 1.12, -.44, 7.42), (s * 2.0, -.44, 7.48), (s * 3.1, -.44, 7.42)], .04, .015, 6)

    def sword(x, h, sheath):
        y, z0 = -.84, 6.1
        F = T(x, y, z0) @ RX(PI)                                                                                                                                                # 칼끝 = +z(아래)
        if sheath:
            rings = [(-.02, .3, .13), (.5, .29, .13), (h * .72, .26, .12), (h * .93, .17, .1), (h, .05, .05)]
            K.loft(g, "Leather", [[F @ Vector((w * math.cos(2 * PI * k / 14), d * math.sin(2 * PI * k / 14), q)) for k in range(14)] for q, w, d in rings])
            for q, w, d, t in ((.0, .33, .16, .16), (.62, .32, .16, .12), (1.3, .31, .155, .12), (h * .9, .21, .13, .3)):
                K.loft(g, "Bronze", [[F @ Vector((w * e * math.cos(2 * PI * k / 16), d * e * math.sin(2 * PI * k / 16), u)) for k in range(16)] for u, e in ((q, .94), (q + .03, 1), (q + t - .03, 1), (q + t, .92))])
            for q in (.68, 1.36):
                for s in (-1, 1):
                    W.torus(g, "Bronze", F @ T(s * .38, 0, q) @ RX(PI / 2), .08, .025, 12, 6)
            ball(g, "Bronze", x, y, z0 - h - .05, .09)
        else:
            sec = lambda q, w: [F @ Vector(v) for v in ((-w, 0, q), (-w * .3, .055, q), (-w * .16, .03, q), (w * .16, .03, q), (w * .3, .055, q), (w, 0, q), (w * .3, -.055, q), (w * .16, -.03, q), (-w * .16, -.03, q), (-w * .3, -.055, q))]      # 홈 판 칼몸
            K.loft(g, "Silver", [sec(0, .24), sec(h * .3, .2), sec(h * .5, .19), sec(h * .72, .25), sec(h * .82, .235), sec(h * .99, .02)])
        W.turn(g, "Bronze", F @ C.S(1, .5, 1), [(.3, -.2), (.42, -.17), (.44, -.05), (.34, 0)], 18)
        W.turn(g, "WoodDark" if sheath else "Leather", F, [(r, -q) for q, r in ((.92, .09), (.87, .125), (.78, .09), (.7, .125), (.61, .09), (.53, .125), (.44, .09), (.36, .125), (.27, .09), (.18, .12))], 14)
        ball(g, "Bronze", x, y, z0 + 1.03, .2, seg=14)
        ball(g, "Gold", x, y, z0 + 1.24, .06)
        for s in (-1, 1):                                                                                                                                                       # 가죽 고리와 쇠못
            C.tube(g, "Iron", I, C.curve([(x + s * .3, -.5, 6.62), (x + s * .3, -.8, 6.5), (x + s * .3, -.98, 5.97), (x + s * .3, -1.06, 6.06)], 4), .055, .05, 8)
            nail(g, "Iron", x + s * .3, -.53, 6.64, .09)
        W.tag(g, x + .32, -.55, 2.46, 0, .26)
    for x, h, s in ((-3.0, 2.7, 0), (-2.0, 3.0, 1), (-1.0, 2.7, 0)):
        sword(x, h, s)
    for x in (.12, .82):                                                                                                                                         # 필룸
        d = lambda z: (x + .009 * (z - .6), -.84 + .035 * (z - .6), z)
        C.tube(g, "WoodLight", I, [d(.86), d(2), d(3.4), d(4.7)], .1, .09, 12)
        C.tube(g, "Iron", I, [d(.62), d(.7), d(.9)], .035, .12, 10)
        W.torus(g, "Iron", T(*d(.9)), .11, .03, 14, 6)
        for i in range(6):
            W.torus(g, "Leather", T(*d(2.95 + .14 * i)) @ RX(.1), .105, .035, 14, 6)
        p = d(4.7)
        K.loft(g, "WoodLight", [[(p[0] + u * r, p[1] + v * r * .7, p[2] + h) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for h, r in ((0, .1), (.14, .2), (.52, .2), (.8, .09))])          # 네모 마디
        for h in (.22, .44):
            nail(g, "Iron", p[0], p[1] - .14, p[2] + h, .045)
        C.tube(g, "Iron", I, [d(5.42), d(6.6), d(8.0)], .06, .045, 10)
        a = d(7.92)
        K.loft(g, "Silver", [[(a[0] + u * r, a[1] + v * r, a[2] + h) for u, v in ((-1, 0), (0, -1), (1, 0), (0, 1))] for h, r in ((0, .04), (.16, .15), (.4, .08), (.72, .006))])
        for z in (2.62, 6.62):                                                                                                                                                  # 기둥에 묶은 가죽 끈
            q, r = d(z), .19
            K.loft(g, "Leather", [[(q[0] + r * math.cos(PI * i / 10 + PI), q[1] + r * math.sin(PI * i / 10 + PI) if 0 < i < 10 else -.5, z + e) for i in range(11)] + [(q[0] + (r - .05) * math.cos(-PI * i / 10), q[1] + (r - .05) * math.sin(-PI * i / 10) if 0 < i < 10 else -.5, z + e) for i in range(11)] for e in (-.09, .09)])
    S_ = T(2.55, -.78, 3.95) @ RX(-.03) @ C.front(0, 0, 0)                                                                                                                      # 스쿠툼
    C.scutum(g, "PlasterRed", "Bronze", S_ @ C.S(1.3, 1.5, 1.3), 2.0, 3.0, .32)
    for s in (-1, 1):
        C.tube(g, "Iron", I, C.curve([(2.55 + s * .7, -.5, 6.62), (2.55 + s * .7, -1.0, 6.5), (2.55 + s * .7, -1.28, 6.2), (2.55 + s * .7, -1.36, 6.3)], 4), .06, .05, 8)
        C.tube(g, "Iron", I, C.curve([(2.55 + s * .7, -.45, 1.5), (2.55 + s * .7, -1.1, 1.5), (2.55 + s * .7, -1.36, 1.56), (2.55 + s * .7, -1.38, 1.86)], 4), .06, .05, 8)
        bx(g, "Wood", 2.55 + s * .7, -.42, .6, .22, .2, 2.0, .03)
    for x, m in ((-2.75, "Leather"), (-1.6, "Fabric")):                                                                                                          # 꾸러미
        K.loft(g, m, [[(x + u, -.88 + r * .34 * math.cos(2 * PI * k / 16), .92 + r * .31 * math.sin(2 * PI * k / 16)) for k in range(16)] for u, r in ((-.55, .5), (-.5, .9), (-.3, 1.02), (-.26, .92), (-.18, .92), (-.14, 1.05), (.14, 1.05), (.18, .92), (.26, .92), (.3, 1.02), (.5, .9), (.55, .5))])
        for u in (-.22, .22):
            W.torus(g, "Straw", T(x + u, -.88, .92) @ RY(PI / 2) @ C.S(.92, 1, 1), .325, .035, 18, 6)


def armor_stand(g):
    """방패·창 거치대(2026-12-23 갑옷 입은 피규어 모양 → 물건만): 나무 틀에 휜 네모 방패, 양옆에 투창 둘, 뒤에 칼집"""
    for s in (-1, 1):
        rod(g, "Wood", (s * .95, -.75, 0), (s * .55, .1, 5.0), .13, seg=10)
        rod(g, "Wood", (s * .95, .85, 0), (s * .6, .1, 4.2), .12, seg=10)
        ball(g, "Bronze", s * .54, .1, 5.05, .17, seg=12)
    for z, y, w in ((.75, -.62, 2.0), (4.5, .02, 1.5), (.95, .74, 1.9)):
        bx(g, "WoodDark", 0, y, z, w, .2, .24, .04)
    n, R0, tilt = 14, 2.1, .16                                                      # 휜 방패: 둥근 통을 세로로 자른 판 조각
    zy = lambda z, o=0.0: (-.98 - o + (z - .9) * tilt * .72, z)
    for k in range(n):
        a = -.62 + 1.24 * (k + .5) / n
        x, d = R0 * math.sin(a), R0 * (1 - math.cos(a))
        for z0, h, m in ((.95, .16, "Bronze"), (1.11, 3.38, "Porphyry"), (4.49, .16, "Bronze")):
            y, zz = zy(z0 + h / 2)
            g[m].obox(x, y + d, zz, 1.24 * R0 / n + .03, .13 if m != "Bronze" else .18, h, rz=a, rx=-tilt)
    for s in (-1, 1):
        x, d = s * R0 * math.sin(.62), R0 * (1 - math.cos(.62))
        y, zz = zy(2.8)
        g["Bronze"].obox(x, y + d, zz, .1, .2, 3.7, rz=s * .62, rx=-tilt)
    y, z = zy(2.8, .1)
    bx(g, "Bronze", 0, y, z - .42, .86, .1, .84, .05, rx=-tilt)
    ball(g, "Bronze", 0, y - .06, z, .34, seg=16)
    for a, ln in ((.9, 1.0), (-.9, 1.0), (PI - .9, 1.0), (PI + .9, 1.0)):            # 방패 꼭지에서 뻗는 번개 띠
        for k in range(3):
            r = .55 + .3 * k
            yy, zz = zy(2.8 + r * math.sin(a), .07)
            g["Gold"].obox(r * math.cos(a) + .07 * (-1) ** k, yy + .035 * r * r, zz, .34, .05, .1, ry=-a + .5 * (-1) ** k, rx=-tilt)
    for s in (-1, 1):
        rod(g, "WoodLight", (s * 1.28, -.2, 0), (s * .98, .22, 4.6), .075, seg=8)
        rod(g, "Iron", (s * .98, .22, 4.6), (s * .9, .33, 6.0), .04, seg=8)
        lathe(g, "Iron", s * .89, .34, 5.95, [(.02, 0), (.1, .1), (.01, .42)], 8)
        ball(g, "Bronze", s * .985, .21, 4.55, .12, seg=10)
    rod(g, "Leather", (.2, .3, 4.4), (-.35, .5, 2.2), .13, seg=10)                   # 걸어 둔 칼집
    rod(g, "Bronze", (.2, .3, 4.4), (.24, .285, 4.56), .16, seg=10)
    rod(g, "WoodLight", (.24, .285, 4.56), (.36, .24, 5.05), .09, seg=8)
    ball(g, "Bronze", .39, .23, 5.14, .14, seg=10)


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
    for x, y, h, r in ((-.75, -1.5, .8, .15), (-.4, -1.3, 1.25, .22), (0, -1.4, 1.7, .25), (.38, -1.25, 1.15, .2), (.7, -1.5, .75, .14)):
        lathe(g, "Lava", x, y, 1.0, [(r * .8, 0), (r * 1.25, h * .22), (r * .8, h * .5), (r * .25, h * .72), (.01, h * .8)], 9)
        lathe(g, "Glow", x + .05, y - .14, 1.05, [(r * .4, 0), (r * .8, h * .2), (r * .42, h * .45), (.01, h * .66)], 8)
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
        oil_pot(g, .95 * c, .95 * s, 5.02, a)
    g["LampPt"].box(0, 0, 6.3, .4, .4, .4)


def chandelier(g):
    """천장 등(천장 = z 0): 쇠고리에 기름등 여덟. 지름 5"""
    for k in range(8):                                                               # 사슬: 고리가 엇갈린다
        ring(g, "Iron", 0, 0, -.2 - .19 * k, .085, .028, 10) if k % 2 else bx(g, "Iron", 0, 0, -.31 - .19 * k, .055, .17, .22, .025)
    lathe(g, "Ash", 0, 0, -.015, [(.72, 0), (.72, .015)], 11)                          # 천장의 옅은 그을음 두 겹
    lathe(g, "WoodDark", .06, .04, -.03, [(.45, 0), (.45, .02)], 9)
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
        oil_pot(g, x, y, -3.86, a)
        rod(g, "Iron", (2.3 * math.cos(a), 2.3 * math.sin(a), -3.84), (2.62 * math.cos(a), 2.62 * math.sin(a), -3.88), .05, seg=6)
        nail(g, "Bronze", 2.42 * math.cos(a + .39), 2.42 * math.sin(a + .39), -3.75, .06)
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
            g["Straw"].box(s * 5.2, -3.2 + .4 * k, .03, .45, .1, .05)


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
    bx(g, "MarbleDark", 0, -.95, 2.9, 1.3, 1.0, .34, .05)                             # 신상 대신 꺼지지 않는 불(2026-12-23 피규어 없앰)
    lathe(g, "Bronze", 0, -.95, 3.24, [(.42, 0), (.44, .08), (.2, .2), (.13, .5), (.17, .62), (.12, .74), (.3, .9), (.72, 1.12), (.82, 1.34), (.84, 1.42), (.74, 1.42), (.6, 1.24)], 20)
    lathe(g, "Soot", 0, -.95, 4.44, [(.62, 0), (.5, .1), (.2, .16)], 16)
    for x, y, h, r in ((0, -.95, 1.15, .2), (.22, -.86, .72, .14), (-.2, -1.0, .84, .15)):
        lathe(g, "Glow", x, y, 4.54, [(r * .7, 0), (r, h * .2), (r * .62, h * .55), (.01, h)], 10)
    for k in range(18):                                                             # 벽의 월계관
        a = PI * .16 + PI * 1.68 * k / 17 + PI / 2
        g["Gold"].obox(1.02 * math.cos(a), -.42, 5.15 + 1.02 * math.sin(a), .36, .05, .15, ry=-(a + PI / 2 + (.45 if k < 9 else PI - .45)), rx=.12)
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
    lathe(g, "WoodLight", x, y, 0, [(.92, 0), (1.12, .6), (1.18, 1.3), (1.12, 2.0), (.95, 2.6), (.85, 2.6), (.88, 2.45)], 20)
    for k in range(11):
        a = 2 * PI * k / 11
        q = [(x + r * math.cos(a), y + r * math.sin(a), h) for r, h in ((.925, .02), (1.123, .6), (1.183, 1.3), (1.123, 2.0), (.955, 2.58))]
        for u, v in zip(q, q[1:]):
            rod(g, "WoodDark", u, v, .014, seg=4)
    for z, r in ((.2, .99), (.85, 1.14), (1.65, 1.15), (2.25, 1.05)):
        lathe(g, "Iron", x, y, z, [(r - .04, 0), (r + .025, .01), (r + .025, .15), (r - .04, .16)], 20)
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


# ---------------------------------------------------------------- 닫힌 문 (2026-12-23 사용자: "건물 입장은 문이랑 상호작용 해서 들어간 후 1인칭으로 고정")
def ring(g, m, x, y, z, r, t, seg=18, rx=0.0):
    """세워 건 고리(문고리). 가운데 (x, y, z), 고리 반지름 r, 굵기 t, 아래를 앞으로 rx 만큼 든다"""
    vs, n = [], 8
    for i in range(seg):
        a = 2 * PI * i / seg
        for j in range(n):
            b = 2 * PI * j / n
            q, h = r + t * math.cos(b), t * math.sin(b)
            c, d = q * math.cos(a), q * math.sin(a)
            vs.append((x + c, y + h * math.cos(rx) + (d - r) * math.sin(rx), z + d * math.cos(rx) - h * math.sin(rx)))
    g[m].add_mesh(vs, [(i * n + j, i * n + (j + 1) % n, (i + 1) % seg * n + (j + 1) % n, (i + 1) % seg * n + j) for i in range(seg) for j in range(n)])


def disc(g, m, x, y, z, r, t, seg=16):
    """문 면에 붙는 둥근 판(가운데 y, 두께 t)"""
    g[m].hcyl(x, y, z, r, t, axis="y", seg=seg)


def nail(g, m, x, y, z, r=.075):
    """머리가 둥근 못(양쪽 어디서 봐도 같은 납작 공)"""
    R.sphere(g[m], x, y, z, r, 8, 5, r)


def strap(g, x, y, z, s, ln, f, m="Iron", k=1.0):
    """경첩 띠: 돌쩌귀(x)에서 s 쪽으로 ln, 끝은 둥근 잎. f = 문의 어느 면(±1)"""
    bx(g, m, x + s * ln / 2, y, z - .2 * k, ln, .09, .4 * k, .02)
    disc(g, m, x + s * ln, y, z, .3 * k, .09, 14)
    for zz in (-.34 * k, .34 * k):
        disc(g, m, x + s * (ln - .42 * k), y, z + zz, .17 * k, .085, 12)
    rod(g, m, (x - s * .02, y + f * .04, z - .42 * k), (x - s * .02, y + f * .04, z + .42 * k), .14 * k, seg=12)
    n = max(3, round(ln / .8))
    for i in range(n):
        nail(g, m, x + s * (.35 + i * (ln - .35) / (n - 1)), y + f * .07, z, .08 * k)


def pull(g, x, y, z, f, k=1.0, m="Iron", key=True):
    """고리 손잡이 + 둥근 받침 + 열쇠판"""
    disc(g, m, x, y + f * .04, z, .34 * k, .1, 18)
    disc(g, m, x, y + f * .1, z, .2 * k, .12, 14)
    R.sphere(g[m], x, y + f * .2, z, .13 * k, 10, 7, .13 * k)
    ring(g, "Bronze" if m == "Iron" else m, x, y + f * .24, z - .38 * k, .4 * k, .06 * k)
    if key:
        zz = z - 1.35 * k
        bx(g, m, x, y + f * .04, zz - .3 * k, .4 * k, .09, .6 * k, .03)
        disc(g, "Soot", x, y + f * .08, zz + .08 * k, .075 * k, .06, 10)
        bx(g, "Soot", x, y + f * .08, zz - .16 * k, .07 * k, .06, .2 * k, .005)
        for q in (-.23, .23):
            nail(g, m, x, y + f * .1, zz + q * k, .05 * k)


def door_leaf(g, w, h, kind="plank", a="Wood", b="WoodLight", t=1.6, sill="Travertine", post="Wood", peep=False):
    """닫힌 문 한 틀: 원점 = 문 밑 가운데·벽 두께 가운데, 바깥 = -y. 겉·안 두 면을 다 만든다. t = 벽 두께(문지방 깊이)
    kind: bronze(청동판·징·고리) great(큰 널문·쇠 띠·못) plank(살림집·가게 널문) heavy(망루, 쇠 띠 두꺼운 문)"""
    big = kind in ("bronze", "great")
    j, deep = (.5, 1.3) if big else (.34, .95)                                            # 문틀
    for s in (-1, 1):
        bx(g, post, s * (w / 2 - j / 2), 0, 0, j, deep, h, .05)
        bx(g, post, s * (w / 2 - j / 2 - .03), 0, 0, j + .12, deep + .16, .9 if big else .55, .05)      # 문틀 굽
    bx(g, post, 0, 0, h - j, w, deep, j, .05)
    sw = w / 5
    for i, (dz, dy) in enumerate(((.24, 0), (.2, .03), (.13, -.02), (.18, .03), (.24, 0))):  # 문지방: 가운데가 닳아 내려앉았다
        bx(g, sill, -w / 2 + (i + .5) * sw, dy, 0, sw - .02, t + .5, dz, .04)
    two = w > 6
    lw = (w - 2 * j) / (2 if two else 1) - .03
    z0, H = .12, h - j - .1
    T = {"bronze": .46, "great": .5, "heavy": .56}.get(kind, .36)
    for s in (-1, 1) if two else (-1,):
        hx = s * (w / 2 - j)                                                                # 돌쩌귀 쪽 변
        cx = hx - s * lw / 2
        ex = hx - s * (lw - (.55 if not big else .75))                                      # 손잡이 자리
        if kind == "bronze":
            bx(g, "Bronze", cx, 0, z0, lw, T - .16, H, .03)
            st, rows = min(.62, lw * .13), max(3, round(H / 5))
            zs = [z0 + st * 1.4 + i * (H - st * 2.4) / rows for i in range(rows + 1)]
            for f in (-1, 1):
                y = f * (T / 2 - .06)
                for q in (-1, 1):
                    bx(g, "Bronze", cx + q * (lw - st) / 2, y, z0, st, .16, H, .03)
                    for i in range(int(H / .85)):
                        if q == -s and 2.2 < z0 + .45 + i * .85 < 5.6:                      # 고리와 열쇠판 자리
                            continue
                        nail(g, "Gold", cx + q * (lw - st) / 2, y + f * .1, z0 + .45 + i * .85, .1)
                bx(g, "Bronze", cx, y, z0, lw - st * 2, .15, st * 1.4, .03)
                n = int((lw - 2 * st) / .42)
                for i in range(n):                                                          # 밑판 골
                    bx(g, "Gold", cx - (lw - 2 * st) / 2 + (i + .5) * (lw - 2 * st) / n, y + f * .09, z0 + .16, .12, .07, st * 1.4 - .32, .02)
                for i in range(rows):
                    lo, hi = zs[i] , zs[i + 1]
                    if i:
                        bx(g, "Bronze", cx, y, lo - st / 2, lw - st * 2, .15, st, .03)
                        for q in (-.3, 0, .3):
                            nail(g, "Gold", cx + q * lw, y + f * .1, lo, .1)
                    a0, a1 = lo + st * (.5 if i else 0) + .22, hi - st / 2 - .22
                    pw, ph, pz = lw - 2 * st - .44, a1 - a0, (a0 + a1) / 2
                    for q in (-1, 1):                                                       # 칸마다 금테
                        bx(g, "Gold", cx + q * (pw / 2 - .06), y - f * .03, a0, .12, .12, ph, .02)
                        bx(g, "Gold", cx, y - f * .03, a0 if q < 0 else a1 - .12, pw - .24, .12, .12, .02)
                    r = min(pw, ph) * .27
                    if i % 2 == 0:                                                          # 둥근 방패와 네모 마름모를 번갈아
                        disc(g, "Bronze", cx, y - f * .02, pz, r * 1.15, .14, 28)
                        disc(g, "Gold", cx, y + f * .03, pz, r * .95, .1, 28)
                        disc(g, "Bronze", cx, y + f * .06, pz, r * .78, .1, 28)
                        R.sphere(g["Bronze"], cx, y + f * .08, pz, r * .42, 16, 9, r * .42)
                        for q in range(8):
                            u = 2 * PI * (q + .5) / 8
                            nail(g, "Gold", cx + r * .62 * math.cos(u), y + f * .12, pz + r * .62 * math.sin(u), .07)
                    else:
                        for q, m, o in ((1.25, "Bronze", 0), (.95, "Gold", .04), (.72, "Bronze", .08)):
                            R.prism(g[m], [(cx - r * q, pz), (cx, pz - r * q * 1.3), (cx + r * q, pz), (cx, pz + r * q * 1.3)], y + f * o - .06, y + f * o + .06)
                bx(g, "Bronze", cx, y, z0 + H - st, lw - st * 2, .15, st, .03)
                pull(g, cx - s * (lw - st) / 2, y + f * .06, 4.7, f, 1.15, "Bronze")
                for zz in (.12, .5, .88):                                                   # 돌쩌귀
                    rod(g, "Bronze", (hx, f * .3, z0 + H * zz - .6), (hx, f * .3, z0 + H * zz + .6), .17, seg=12)
            continue
        n, x = max(3, round(lw / (.95 if big else .8))), -lw / 2
        cut = [(1.0, 1.14, .9, 1.06, .94)[(i * 2 + (s > 0)) % 5] for i in range(n)]
        for i, c in enumerate(cut):                                                         # 세로 널: 폭·두께·길이가 조금씩 다르다
            pw = lw * c / sum(cut)
            up = (0, .05, .02, .07)[(i * 3 + (s > 0)) % 4]
            bx(g, b if (i + (s > 0)) % 3 == 1 else a, cx + x + pw / 2, 0, z0 + up, pw - .035, T - .03 * (i % 3), H - up, .035)
            x += pw
        bx(g, "Soot", cx, 0, z0, lw, T * .4, H, .01)
        zh = 3.7
        for f in (-1, 1):
            y = f * (T / 2 + .03)
            if kind == "great":
                for i in range(4):
                    zz = z0 + H * (.1, .36, .64, .9)[i]
                    bx(g, "Iron", cx, y, zz - .27, lw - .06, .1, .54, .02)
                    for q in range(max(4, round(lw / .75))):
                        k = max(4, round(lw / .75))
                        nail(g, "Iron", cx - lw / 2 + (q + .5) * lw / k, y + f * .08, zz, .1)
                    rod(g, "Iron", (hx, y + f * .04, zz - .5), (hx, y + f * .04, zz + .5), .17, seg=12)
                bx(g, "Iron", cx, y, z0 + .04, lw - .1, .08, .5, .02)
                for i in range(3):                                                          # 띠 사이 못줄
                    zz = z0 + H * (.23, .5, .77)[i]
                    for q in range(3):
                        nail(g, "Bronze", cx + (q - 1) * lw * .3, y + f * .01, zz, .11)
                pull(g, ex, y + f * .03, 4.5 if abs(z0 + H * .36 - 4.5) > .9 else z0 + H * .36 + 1.3, f, 1.2)
            elif kind == "heavy":
                for i in range(5):
                    zz = z0 + .45 + i * (H - .9) / 4
                    bx(g, "Iron", cx, y, zz - .25, lw - .04, .11, .5, .02)
                    for q in range(5):
                        nail(g, "Iron", cx + (q - 2) * lw * .21, y + f * .09, zz, .115)
                for q in (-1, 1):
                    bx(g, "Iron", cx + q * (lw / 2 - .22), y - f * .012, z0 + .05, .4, .1, H - .1, .02)
                if s < 0:                                                                   # 내다보는 쇠살 창
                    zz = z0 + .45 + 2.5 * (H - .9) / 4
                    bx(g, "Soot", cx, y, zz - .42, 1.3, .06, .84, .01)
                    for q in (-1, 1):
                        bx(g, "Iron", cx, y + f * .05, zz + q * .46 - .07, 1.56, .12, .14, .02)
                        bx(g, "Iron", cx + q * .72, y + f * .05, zz - .5, .14, .12, 1.0, .02)
                    for q in (-.36, 0, .36):
                        rod(g, "Iron", (cx + q, y + f * .06, zz - .44), (cx + q, y + f * .06, zz + .44), .05, seg=8)
                pull(g, ex, y + f * .03, z0 + .45 + 1.5 * (H - .9) / 4 + .3, f, 1.1)
            elif f < 0:                                                                     # 살림집·가게 겉: 경첩 띠 둘, 고리, 열쇠판
                for zz in (.16, .82):
                    strap(g, hx, y, z0 + H * zz, -s, lw * .72, f)
                if s < 0 or two:
                    pull(g, ex, y, zh, f, .85, key=s < 0)
                for i in range(n):
                    nail(g, "Iron", cx - lw / 2 + (i + .5) * lw / n, y - f * .02, z0 + H * .5, .06)
            else:                                                                           # 안: 가로 띠 둘 + 가새 + 빗장
                for zz in (.16, .5, .82):
                    bx(g, b, cx, y + .03, z0 + H * zz - .3, lw - .24, .16, .6, .04)
                    for q in (-.38, -.13, .13, .38):
                        nail(g, "Iron", cx + q * lw, y + .12, z0 + H * zz, .06)
                for lo, hi in ((.16, .5), (.5, .82))[:1 if peep and s < 0 else 2]:           # 살창이 있는 쪽은 위 가새를 뺀다
                    dz, dx = H * (hi - lo) - .7, lw * .72
                    g[b].obox(cx, y + .025, z0 + H * (lo + hi) / 2, .42, .13, math.hypot(dx, dz) - .3, ry=math.atan2(dx, dz) * -s)
                rod(g, "Iron", (hx, y, z0 + H * .16 - .4), (hx, y, z0 + H * .16 + .4), .13, seg=10)
                rod(g, "Iron", (hx, y, z0 + H * .82 - .4), (hx, y, z0 + H * .82 + .4), .13, seg=10)
                pull(g, ex, y, zh, f, .75, key=False)
        if kind == "plank" and peep and s < 0:                                              # 눈높이 살창
            zz = z0 + H * .66
            for f in (-1, 1):
                y = f * (T / 2 + .03)
                bx(g, "Amber", cx, y - f * .02, zz - .5, 1.1, .05, 1.0, .01)
                for q in (-1, 1):
                    bx(g, b, cx + q * .62, y + f * .04, zz - .66, .18, .14, 1.32, .03)
                    bx(g, b, cx, y + f * .04, zz + q * .58 - .09, 1.1, .14, .18, .03)
                for q in (-.2, .2):
                    rod(g, "Iron", (cx + q, y + f * .05, zz - .52), (cx + q, y + f * .05, zz + .52), .045, seg=8)
                rod(g, "Iron", (cx - .55, y + f * .05, zz), (cx + .55, y + f * .05, zz), .045, seg=8)
    if two:                                                                                 # 맞닿는 자리 덧선(겉) · 안쪽 빗장
        m = {"bronze": "Bronze", "great": "Iron", "heavy": "Iron"}.get(kind, post)
        bx(g, m, 0, -T / 2 - .06, z0, .3 if big else .22, .16, H, .03)
    zb = {"great": max(4.5, z0 + H * .36 + 1.3) + 1.5, "heavy": 1.65}.get(kind, 0)
    if zb:                                                                                  # 안에서 가로지른 나무 빗장과 쇠 받침
        y = T / 2 + .42
        bx(g, "WoodLight", 0, y, zb - .26, w - 2 * j - .3, .34, .52, .05)
        for q in (-.4, -.14, .14, .4):
            bx(g, "Iron", q * (w - 2 * j), y - .02, zb - .42, .24, .56, .16, .02)
            bx(g, "Iron", q * (w - 2 * j), y + .22, zb - .42, .24, .1, .84, .02)
    elif kind == "plank" and two:
        y = T / 2 + .3
        rod(g, "Iron", (-.95, y, 4.9), (.95, y, 4.9), .085, seg=10)
        ball(g, "Iron", -.95, y, 4.9, .14, seg=10)
        for q in (-.7, .1, .7):
            bx(g, "Iron", q, y - .09, 4.74, .16, .3, .32, .02)


def counter_small(g):
    """좁은 가게 계산대: 널 앞판, 돌판 위. 폭 4.4 깊이 2 높이 3.4"""
    bx(g, "Basalt", 0, .05, 0, 4.2, 1.7, .3, .04)
    for i in range(6):
        bx(g, "Wood" if i % 3 else "WoodLight", -1.75 + .7 * i, -.8, .3, .67, .14, 2.7, .03)
    bx(g, "Brick", 0, -.39, .3, 4.16, .66, 2.7, .03)
    for z in (.42, 2.5):
        bx(g, "Wood", 0, -.92, z, 4.24, .12, .34, .03)
        for i in range(6):
            nail(g, "Iron", -1.75 + .7 * i, -.99, z + .17, .06)
    bx(g, "Travertine", 0, 0, 3.0, 4.4, 2.05, .32, .07)
    lathe(g, "Terracotta", -1.35, .1, 3.3, [(.6, 0), (.62, .1), (.56, .18), (.44, .18)], 20)
    lathe(g, "WoodLight", -1.35, .1, 3.46, [(.44, 0), (.5, .04), (.5, .13)], 18)
    ball(g, "Bronze", -1.35, .1, 3.66, .1, seg=10)
    bx(g, "Leather", .35, -.3, 3.32, .95, .75, .12, .02, rz=.2)                              # 장부와 붓
    bx(g, "Parchment", .35, -.3, 3.43, .86, .66, .08, .02, rz=.2)
    rod(g, "WoodLight", (.1, -.42, 3.54), (.75, -.12, 3.56), .03, seg=6)
    bx(g, "Wood", 1.5, .25, 3.32, .1, .1, 1.5, .02)                                          # 손저울
    rod(g, "Bronze", (.95, .25, 4.75), (2.05, .25, 4.75), .04, seg=8)
    bx(g, "Wood", 1.5, .25, 3.32, .7, .5, .1, .02)
    for x in (.98, 2.02):
        for q in (-.2, .2):
            rod(g, "Bronze", (x, .25, 4.74), (x + q, .25, 4.1), .015, seg=5)
        lathe(g, "Bronze", x, .25, 4.02, [(.12, 0), (.27, .07), (.27, .1)], 16)
    for i in range(4):
        lathe(g, "Gold", 1.02, -.55, 3.32 + i * .07, [(.14, 0), (.14, .06)], 10)


def _show(g, goods=None):
    """덧문을 연 가게 창(폭 6, 원점 = 창턱 윗면 가운데·벽 바깥 면, 앞 = -y): 좌판 + 접어 젖힌 덧문 + 물건. goods 가 없으면 덧문을 닫는다"""
    for s in (-1, 1):
        w, c = (1.42, 3.95) if goods else (2.96, 1.5)
        y = -.42 if goods else .35
        for k in range(2 if goods else 1):                                                  # 두 겹으로 접힌 널문(닫힌 것은 한 장)
            yy = y - .17 * k
            n = 3 if goods else 5
            for i in range(n):
                bx(g, "WoodLight" if (i + k + (s > 0)) % 3 == 0 else "Wood", s * c + (i - (n - 1) / 2) * w / n, yy, -.05 + .03 * (i % 2), w / n - .03, .13, 5.5, .025)
            for zz in (.7, 4.5):
                bx(g, "Iron" if k or not goods else "Wood", s * c, yy - .09, zz, w - .06, .07, .3, .02)
                for q in (-.36, 0, .36):
                    nail(g, "Iron", s * c + q * w, yy - .13, zz + .15, .06)
        if not goods:
            pull(g, s * .4, .27, 3.0, -1, .7, key=s < 0)
        else:
            rod(g, "Iron", (s * 3.16, -.36, .6), (s * 3.16, -.36, 1.1), .1, seg=10)
            rod(g, "Iron", (s * 3.16, -.36, 4.4), (s * 3.16, -.36, 4.9), .1, seg=10)
    if not goods:
        return
    for k in range(3):                                                                      # 좌판 널 셋과 까치발
        bx(g, "WoodLight" if k % 2 else "Wood", 0, -1.25 + .72 * k, 0, 5.7, .69, .16, .03)
    for x in (-2.3, 2.3):
        rod(g, "Wood", (x, -.02, -1.7), (x, -1.35, 0), .1, seg=8)
        bx(g, "Wood", x, -.75, -.16, .22, 1.6, .18, .03)
    bx(g, "Wood", 0, -1.63, -.02, 5.8, .08, .3, .02)
    goods(g)


def show_smith(g):
    """대장간 창: 칼 셋을 꽂은 받침, 집게·망치, 쇠못 통"""
    z = .16
    for x, ln in ((-2.2, 2.6), (-1.55, 2.2), (-.9, 2.8)):
        bx(g, "Wood", x, -.5, z, .5, 1.5, .24, .04)
        rod(g, "Leather", (x, -.05, z + .36), (x, .5, z + .5), .08, seg=10)
        bx(g, "Bronze", x, -.1, z + .24, .56, .12, .16, .03)
        g["Silver"].obox(x, -.1 - ln * .24, z + .3, .2, ln * .48, .05)
        ball(g, "Bronze", x, .54, z + .5, .11, seg=10)
    bx(g, "Iron", .3, -.8, z, .5, .8, .42, .06, rz=.2)                                       # 망치
    rod(g, "WoodLight", (.3, -.8, z + .22), (1.05, .5, z + .22), .07, seg=8)
    for q in (-1, 1):                                                                       # 집게
        rod(g, "Iron", (1.35 + q * .06, -1.2, z + .08), (1.45 - q * .2, .55, z + .08), .05, seg=8)
    lathe(g, "Wood", 2.25, -.4, z, [(.42, 0), (.5, .1), (.5, .8), (.46, .86), (.42, .8)], 20)
    for q in (.14, .62):
        lathe(g, "Iron", 2.25, -.4, z + q, [(.5, 0), (.53, .02), (.53, .12), (.5, .14)], 20)
    for k in range(12):
        a = k * 2.4
        rod(g, "Iron", (2.25 + .3 * math.cos(a), -.4 + .3 * math.sin(a), z + .6), (2.25 + .36 * math.cos(a + .3), -.4 + .36 * math.sin(a + .3), z + 1.05 + .04 * (k % 4)), .035, seg=6)


def show_iron(g):
    """대장간 창: 쇠막대 더미, 냄비, 편자, 방패"""
    z = .16
    for k, (x, zz) in enumerate(((-2.2, 0), (-1.75, 0), (-1.3, 0), (-1.98, .3), (-1.52, .3), (-1.75, .6))):
        bx(g, "Iron", x, -.5 + .06 * (k % 3), z + zz, .4, 1.7, .28, .05)
    lathe(g, "Iron", 0, -.6, z, [(.4, 0), (.62, .2), (.66, .6), (.6, .85), (.7, .9), (.7, .96), (.54, .94), (.5, .3)], 24)
    ring(g, "Iron", 0, -.6, z + 1.05, .56, .04, 20)
    for x, y in ((.95, -.9), (1.15, -.25)):
        for i in range(9):                                                                  # 편자
            a0, a1 = PI * (-.15 + 1.3 * i / 9), PI * (-.15 + 1.3 * (i + 1) / 9)
            rod(g, "Iron", (x + .26 * math.cos(a0), y + .3 * math.sin(a0), z + .05), (x + .26 * math.cos(a1), y + .3 * math.sin(a1), z + .05), .055, seg=6)
    disc(g, "Wood", 2.1, .1, z + .85, .82, .14, 28)                                          # 기대 세운 둥근 방패
    ring(g, "Bronze", 2.1, .02, z + .85, .8, .07, 28)
    R.sphere(g["Bronze"], 2.1, .02, z + .85, .25, 16, 9, .25)
    for k in range(8):
        nail(g, "Bronze", 2.1 + .55 * math.cos(k * PI / 4), .02, z + .85 + .55 * math.sin(k * PI / 4), .06)


def show_herb(g):
    """약방 창: 약초 화분, 마개 병, 절구, 위에 건 말린 다발"""
    z = .16
    for x, m, h in ((-2.3, "Terracotta", .9), (-1.35, "Travertine", .7)):
        lathe(g, m, x, -.6, z, [(.3, 0), (.42, .55), (.48, .58), (.48, .7), (.4, .7), (.38, .6)], 20)
        for k in range(11):
            a = k * 2.4
            t = (x + (.2 + .03 * k) * math.cos(a), -.6 + (.2 + .03 * k) * math.sin(a), z + .7 + h * (1 - .05 * k))
            rod(g, "Herb", (x + .08 * math.cos(a), -.6 + .08 * math.sin(a), z + .6), t, .03, .02, 5)
            g["Herb"].obox(*t, .26, .1, .03, rz=a, ry=.5)
    for k, (x, y, m) in enumerate(((-.5, -.9, "GlassGreen"), (-.05, -.45, "HotWater"), (.35, -.95, "Porphyry"), (.75, -.5, "GlassGreen"))):
        flask(g, x, y, z, m, 1.0 + .12 * (k % 2))
    lathe(g, "MarbleDark", 1.8, -.6, z, [(.36, 0), (.3, .12), (.5, .5), (.56, .75), (.46, .75), (.3, .4)], 24)
    rod(g, "Marble", (1.75, -.62, z + .42), (2.2, -.25, z + 1.2), .08, .12, 12)
    rod(g, "Wood", (-2.8, -.5, 5.2), (2.8, -.5, 5.2), .06, seg=8)
    for k, x in enumerate((-2.2, -1.2, -.3, .7, 1.6, 2.4)):
        rod(g, "Leather", (x, -.5, 5.2), (x, -.5, 4.95), .05, seg=6)
        for i in range(7):
            a = i * .9
            rod(g, ("Herb", "FabricGold", "Herb", "Porphyry")[k % 4] if i % 3 else "Herb", (x, -.5, 5.0), (x + .24 * math.cos(a), -.5 + .24 * math.sin(a), 4.0 + .1 * (i % 3)), .035, .07, 5)


def show_store(g):
    """잡화점 창: 과일 바구니, 접은 천, 항아리, 등잔, 매단 국자"""
    z = .16
    for x, ms in ((-2.2, ("PlasterRed", "Porphyry")), (-.95, ("FabricGold", "Herb"))):
        lathe(g, "WoodLight", x, -.65, z, [(.4, 0), (.54, .42), (.57, .44), (.57, .52), (.5, .52), (.42, .12)], 20)
        for i in range(3):                                                                  # 바구니 테
            lathe(g, "Leather", x, -.65, z + .1 + .13 * i, [(.44 + .045 * i, 0), (.465 + .045 * i, .025), (.45 + .045 * i, .05)], 20)
        for k in range(7):
            a = 2 * PI * k / 6
            q = .27 if k < 6 else 0
            ball(g, ms[k % 2], x + q * math.cos(a), -.65 + q * math.sin(a), z + (.52 if k < 6 else .72), .17, seg=12)
    for k, m in enumerate(("FabricBlue", "Linen", "Fabric", "FabricGold")):
        bx(g, m, .35, -.55, z + .24 * k, 1.05 - .04 * k, 1.1, .22, .07, rz=.06 * (k % 3 - 1))
    jar(g, 1.5, -.6, z, .85, "Travertine")
    lathe(g, "Bronze", 2.35, -.6, z, [(.3, 0), (.3, .05), (.08, .12), (.07, .6), (.26, .78), (.26, .86)], 20)
    lathe(g, "Glow", 2.35, -.6, z + .86, [(.05, 0), (.1, .1), (.01, .36)], 10)
    rod(g, "Wood", (-2.8, -.5, 5.2), (2.8, -.5, 5.2), .06, seg=8)
    for x, ln in ((-2, 1.1), (-1.4, 1.3), (1.2, 1.0), (1.9, 1.25)):
        rod(g, "Bronze", (x, -.5, 5.14), (x, -.5, 5.14 - ln), .035, seg=8)
        ball(g, "Bronze", x, -.5, 5.1 - ln, .19, .13, 14)


FURN = {
    "Counter": counter, "Shelf_Goods": shelf_goods, "Scroll_Rack": scroll_rack, "Desk": desk, "Chest": chest, "Strongbox": strongbox, "Vault_Door": vault_door,
    "Forge": forge, "Anvil": anvil, "Weapon_Rack": weapon_rack, "Armor_Stand": armor_stand, "Grindstone": grindstone,
    "Table_Long": table_long, "Table_Round": table_round, "Bed": bed, "Wardrobe": wardrobe, "Fireplace": fireplace, "Bread_Oven": bread_oven,
    "Oil_Lamp": oil_lamp, "Chandelier": chandelier, "Rug": rug, "Tapestry": tapestry, "Lararium": lararium, "Altar": altar,
    "Herb_Rack": herb_rack, "Alchemy_Table": alchemy_table, "Basin": basin, "Sacks": sacks, "Notice": notice, "Loom": loom,
    "Counter_Small": counter_small,
    # 가게·집의 닫힌 문(폭 8 높이 10.1, 벽 2). geo_shops.shell 이 놓는다
    "Door_Smithy": lambda g: door_leaf(g, 8, 10.1, a="Wood", b="Leather", t=2, post="Wood", peep=True), "Door_Inn": lambda g: door_leaf(g, 8, 10.1, a="PlasterRed", b="Leather", t=2, post="WoodLight", peep=True),
    "Door_Herb": lambda g: door_leaf(g, 8, 10.1, a="Verdigris", b="WoodLight", t=2, peep=True), "Door_Store": lambda g: door_leaf(g, 8, 10.1, a="PlasterOchre", b="WoodLight", t=2),
    "Door_Bank": lambda g: door_leaf(g, 8, 10.1, "heavy", t=2, post="Iron", sill="BasaltLight"), "Door_Shelter": lambda g: door_leaf(g, 8, 10.1, a="WoodLight", b="Leather", t=2, peep=True),
    "Show_Shut": _show, "Show_Smith": lambda g: _show(g, show_smith), "Show_Iron": lambda g: _show(g, show_iron), "Show_Herb": lambda g: _show(g, show_herb), "Show_Store": lambda g: _show(g, show_store),
    "Door_House": lambda g: door_leaf(g, 10, 9.9, a="Leather", b="WoodLight", t=2, peep=True),
}
if __name__ != "__main__":
    import kalodor_wares  # noqa: E402,F401  세세한 살림(kalodor_wares.py)이 FURN 에 이어 붙는다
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
        if not g[k].bm.verts:                                                       # 빈 재질까지 만들었다 지우면 씬이 커질수록 느려진다(전체 4분)
            continue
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
    import kalodor_street  # noqa: F401  무기 걸이·금고 문이 짓는 가운데 부르면 그 재질(Flame …)이 이미 만든 묶음에 없어 멈춘다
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
    import kalodor_furn
    kalodor_furn.main()
