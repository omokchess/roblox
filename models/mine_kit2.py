# -*- coding: utf-8 -*-
"""mine_kit2.py — 광산 둘째 묶음: 3F~8F 와 지하 여섯 층의 큰 물건. (2026-12-27)

  blender -b -P models/mine_kit2.py · -- sheet [이름 …] · -- 이름 …      약속은 mine_kit.py 와 같다. 놓는 표 = tools/mine_floors.py · mine_deeps.py"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mine_kit as A  # noqa: E402
from mine_kit import AT, C, PI, RX, RY, RZ, V, W, WD, frag, hoop, lantern, lathe_at, plank, rivets, slab  # noqa: E402


def quad(g, m, M, rows):
    """네모 뿔대 쌓기: rows = [(반폭 x, 반폭 y, 높이)]"""
    C.loft(g, m, M, [[V((x * a, y * b, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for a, b, z in rows])


# ================================================================ 3F 디펜스룸
def winder(g):
    """추 감는 틀(40×40, 높이 24, 원점 = 바닥 가운데): 큰 나무틀 속 가로 누운 북 하나. 승강기 줄이 여기서 감긴다"""
    for x in (-17, 17):
        for y in (-15, 15):
            slab(g, "MStoneD", AT(x, y, -.4), 5.2, 5.2, 2.2, .3)
            slab(g, "MWood", AT(x, y, 1.8), 2.8, 2.8, 20, .22)
            slab(g, "MIron", AT(x, y, 6), 3.2, 3.2, 1.2, .12)
            slab(g, "MIron", AT(x, y, 16), 3.2, 3.2, 1.2, .12)
        slab(g, "MWoodL", AT(x, 0, 21.4), 3.0, 37, 2.6, .25)
        slab(g, "MWood", AT(x, 0, 2.6), 2.2, 28, 2.0, .2)
        plank(g, "MWoodD", (x, -14, 4), (x, 0, 11.4), 1.7, 1.8, 3 + x, (1, 0, 0), 1)
        plank(g, "MWoodD", (x, 14, 4), (x, 0, 11.4), 1.7, 1.8, 4 + x, (1, 0, 0), 1)
        slab(g, "MIron", AT(x, 0, 9.6), 3.4, 5.4, 5.4, .3)                                              # 굴대 받이
        lathe_at(g, "MBrass", AT(x + (1.8 if x > 0 else -1.8), 0, 12.3) @ RY(PI / 2 if x > 0 else -PI / 2), [(1.9, 0), (1.6, .5), (.5, .8)], 14)
    for y in (-15, 15):
        slab(g, "MWoodL", AT(0, y, 22.2), 38, 2.6, 2.2, .25)
        for x in (-1, 1):
            plank(g, "MWoodD", (x * 16, y, 15), (x * 8, y, 22.4), 1.5, 1.6, 9 + x + y, (0, 1, 0), 1)
    M = AT(-14.6, 0, 12.3) @ RY(PI / 2)                                                                 # 북: 널을 두른 원통과 테 셋, 감긴 쇠줄
    lathe_at(g, "MWood", M, [(1.6, 0), (6.4, .2), (6.4, 29), (1.6, 29.2)], 24)
    for z in (0, 13.4, 27.4):
        hoop(g, "MIron", M @ AT(0, 0, z), [(5.8, 0), (8.2, 0), (8.2, 1.7), (5.8, 1.7)], 30)
        for i in range(10):
            a = 2 * PI * i / 10
            lathe_at(g, "MBrass", M @ AT(7.4 * math.cos(a), 7.4 * math.sin(a), z + 1.6), [(.3, 0), (.24, .2), (.06, .28)], 8)
    for i in range(9):
        W.torus(g, "MIronD", M @ AT(0, 0, 3 + 1.12 * i), 6.75, .5, 26, 6)
        W.torus(g, "MIronD", M @ AT(0, 0, 16.4 + 1.12 * i), 6.75, .5, 26, 6)
    for x in (-6.6, 6.6):                                                                               # 천장으로 올라가는 줄
        slab(g, "MIronD", AT(x, -6.7, 12.3), .8, .8, 26, .1)


def brazier(g):
    """틀의 불(다섯이 방을 밝힌다): 네모 쇠 화로, 다리 하나(높이 9)"""
    quad(g, "MStoneD", AT(0, 0, -.3), [(1.9, 1.9, 0), (1.9, 1.9, .9), (1.3, 1.3, 1.3)])
    slab(g, "MIronD", AT(0, 0, .9), .9, .9, 5.2, .1)
    quad(g, "MIron", AT(0, 0, 6), [(.8, .8, 0), (2.1, 2.1, 1.7), (2.2, 2.2, 2.2)])
    for s in (-1, 1):
        slab(g, "MIronD", AT(s * 2.2, 0, 7.8), .4, 4.8, .7, .08)
        slab(g, "MIronD", AT(0, s * 2.2, 7.8), 4.8, .4, .66, .08)
    for i, (x, y) in enumerate(((-.8, -.6), (.7, -.5), (-.3, .8), (.8, .7), (0, 0))):
        frag(g, "MCoal" if i % 2 else "MAmber", AT(x, y, 7.9) @ RZ(i), 1.3, 1.2, .9, 30 + i, 4, .3)


def leaf(g):
    """쇠문 한 짝(원점 = 돌쩌귀 밑, +x 로 15, 높이 14)"""
    slab(g, "MIron", AT(.5, 0, 0), 1.1, 1.3, 14, .12)
    slab(g, "MIron", AT(14.4, 0, .4), 1.0, 1.0, 13.2, .1)
    for z in (.4, 6.6, 12.8):
        slab(g, "MIron", AT(7.5, 0, z), 14.6, .9, .9, .1)
    for i in range(8):
        slab(g, "MIronD", AT(2.2 + 1.55 * i, 0, .8), .42, .42, 12.4, .06)
    plank(g, "MRust", (1, 0, 1.2), (14, 0, 6.4), .5, .8, 5, (0, 1, 0), 0)
    plank(g, "MRust", (1, 0, 7.4), (14, 0, 12.6), .5, .8, 6, (0, 1, 0), 0)
    for z in (2, 10.6):
        lathe_at(g, "MBrass", AT(0, 0, z), [(.2, 0), (.95, 0), (.95, 1.5), (.2, 1.5)], 12)


def jamb(g):
    """쇠문 기둥(3×6, 높이 16)"""
    slab(g, "MStoneD", AT(0, 0, -.4), 4, 7, 2.2, .3)
    slab(g, "MStone", AT(0, 0, 1.8), 3, 5.6, 13, .3)
    slab(g, "MStoneD", AT(0, 0, 14.8), 3.8, 6.6, 1.6, .3)
    for z in (2.2, 11):
        slab(g, "MIron", AT(0, 0, z), 3.3, 5.9, .9, .1)


# ================================================================ 4F 쉼터
def hearth(g):
    """네모 화덕(40×40): 앉을 만한 돌 턱(높이 2.6), 숯 바닥, 위에서 내려온 쇠 연통 갓(천장 28)"""
    for i, M in enumerate((RZ(0), RZ(PI / 2), RZ(PI), RZ(-PI / 2))):
        for k, (x, w) in enumerate(((-13.6, 12.6), (-.4, 13.4), (13.2, 13.4))):
            slab(g, ("MStone", "MStoneL", "MStoneD")[(k + i) % 3], M @ AT(x, -17, -.4), w, 6, 3.0 + .12 * ((k + i) % 2), .35)
        slab(g, "MIron", M @ AT(0, -13.7, 0), 27.6, .7, 2.9, .1)
    slab(g, "MCoal", AT(0, 0, -.2), 27.4, 27.4, 1.3, .1)
    for i, (x, y, w, h, m) in enumerate(((-5, -4, 5, 2.6, "MCoal"), (2, -6, 4.4, 2, "MHot"), (6, 1, 5, 2.4, "MCoal"), (-2, 2, 5.6, 3.2, "MHot"), (-7, 5, 4.4, 2, "MCoal"), (3, 7, 5, 2.2, "MCoal"), (-1, -1, 3.4, 4.2, "MCoal"), (8, -6, 3.6, 1.6, "MHot"), (-9, -1, 3.4, 1.6, "MHot"))):
        frag(g, m, AT(x, y, 1) @ RZ(i * .8), w, w * .85, h, 60 + i, 5, .35)
    for i, (a, b) in enumerate((((-7, -7, 1.6), (4, 3, 5.4)), ((7, -7, 1.6), (-3, 3, 5.2)), ((-2, 9, 1.6), (0, -3, 5.8)))):                 # 걸쳐 놓은 통나무
        plank(g, "MWoodD", a, b, 1.7, 1.7, 70 + i, (0, 0, 1), 1)
    quad(g, "MIron", AT(0, 0, 14), [(10.5, 10.5, 0), (10.5, 10.5, 1.2), (3.4, 3.4, 7.4), (3.4, 3.4, 15)])
    for s in (-1, 1):
        for t in (-1, 1):
            slab(g, "MIronD", AT(s * 9.8, t * 9.8, 15), .4, .4, 14, .06)
    for M in (RZ(0), RZ(PI / 2), RZ(PI), RZ(-PI / 2)):
        rivets(g, M @ AT(0, -10.5, 14), [(x, .6) for x in (-8, -4, 0, 4, 8)], .3)


def cot(g):
    """침상(8×13, 높이 2.6): 널 침대, 짚 요, 접은 담요, 베개"""
    for x in (-3.4, 3.4):
        for y in (-5.8, 5.8):
            slab(g, "MWoodD", AT(x, y, 0), .8, .8, 2.8 if y < 0 else 4.2, .1)
        slab(g, "MWood", AT(x, 0, 1.0), .5, 11.6, .8, .08)
    for i in range(5):
        slab(g, WD[i % 4], AT(0, -4.8 + 2.4 * i, 1.4), 7, 2.2, .35, .05)
    slab(g, "MWood", AT(0, 5.8, 2.6), 7.2, .5, 1.5, .08)
    slab(g, "MLinen", AT(0, 0, 1.75), 6.4, 11.2, .75, .3)
    slab(g, "MCloth", AT(0, -2.2, 2.3), 6.7, 6.6, .4, .18)
    slab(g, "MLinen", AT(0, .7, 2.45), 6.7, 1.2, .4, .15)
    slab(g, "MLinen", AT(0, 4.2, 2.4), 4.6, 2.2, .8, .35)


def chair(g):
    """등받이 의자(앞 = -y)"""
    for x in (-1.1, 1.1):
        slab(g, "MWoodD", AT(x, -1, 0), .4, .4, 1.9, .06)
        slab(g, "MWoodD", AT(x, 1.1, 0), .4, .4, 5.0, .06)
    slab(g, "MWoodL", AT(0, 0, 1.85), 2.8, 2.7, .35, .08)
    for z in (3.0, 4.1):
        slab(g, "MWood", AT(0, 1.1, z), 2.2, .3, .65, .05)
    slab(g, "MLeather", AT(0, -.05, 2.15), 2.3, 2.1, .25, .1)


# ================================================================ 5F 재판소
def judge(g):
    """판사석 한 토막(폭 20, 깊이 14, 높이 14): 다섯을 이으면 벽 하나. 층진 돌 위에 짙은 널 벽"""
    slab(g, "MStoneD", AT(0, -1, -.4), 20, 16, 2.8, .25)
    slab(g, "MStone", AT(0, .4, 2.3), 20, 12.6, 2.2, .25)
    for i in range(5):
        slab(g, ("MWoodD", "MWood")[i % 2], AT(-8 + 4 * i, -4.8, 4.4), 3.86, .9, 7.6, .1)
        slab(g, "MWoodD", AT(-8 + 4 * i, -5.3, 5.4), 2.6, .4, 5.4, .12)
    for z in (4.4, 11.4):
        slab(g, "MWoodL", AT(0, -5.0, z), 20, 1.7, .9, .12)
    slab(g, "MWood", AT(0, -2.6, 12.2), 20, 6.6, .8, .12)
    for x in (-9.6, 9.6):
        slab(g, "MIron", AT(x, -5.5, 4.4), .7, .7, 8, .1)


def seat(g):
    """판사 의자: 등이 높은 네모 의자(높이 13)"""
    slab(g, "MWoodD", AT(0, 0, 0), 5.4, 4.8, 3.0, .15)
    slab(g, "MLeather", AT(0, -.2, 3.0), 4.6, 4.2, .6, .2)
    slab(g, "MWoodD", AT(0, 2.1, 2.6), 5.6, .8, 10.4, .15)
    slab(g, "MLeather", AT(0, 1.6, 4.4), 4.2, .4, 6.8, .15)
    slab(g, "MBrass", AT(0, 1.6, 11.6), 4.4, .4, .6, .1)
    for x in (-2.5, 2.5):
        slab(g, "MWood", AT(x, -.3, 3), .8, 4.2, 2.6, .12)


def evidence(g):
    """증거함(14×9, 높이 5): 쇠테 두른 궤짝. 뚜껑이 한 뼘 열려 속이 보인다"""
    slab(g, "MWoodD", AT(0, 0, 0), 13, 8, 3.6, .2)
    for x in (-5.6, 0, 5.6):
        slab(g, "MIron", AT(x, 0, -.05), 1.1, 8.4, 3.7, .1)
    for z in (0, 3.0):
        slab(g, "MIron", AT(0, 0, z), 13.4, 8.3, .6, .1)
    slab(g, "MAmber", AT(0, 0, 3.4), 11.6, 6.6, .3, .05)
    M = AT(0, 4, 3.7) @ RX(-.3)
    slab(g, "MWood", M @ AT(0, -4, 0), 13, 8, 1.2, .3)
    for x in (-5.6, 0, 5.6):
        slab(g, "MIron", M @ AT(x, -4, -.05), 1.1, 8.3, 1.4, .1)
    slab(g, "MBrass", AT(0, -4.3, 1.6), 1.8, .5, 2.0, .15)


def rail(g):
    """법정 난간(길이 12, 높이 4.4)"""
    for x in (-5.6, 5.6):
        slab(g, "MWoodD", AT(x, 0, 0), .9, .9, 4.6, .12)
        slab(g, "MBrass", AT(x, 0, 4.6), 1.1, 1.1, .4, .12)
    slab(g, "MWoodL", AT(0, 0, 3.7), 10.4, 1.0, .5, .1)
    slab(g, "MWood", AT(0, 0, .5), 10.4, .7, .5, .1)
    for i in range(6):
        slab(g, "MWoodD", AT(-4.2 + 1.68 * i, 0, 1), .45, .45, 2.8, .06)


# ================================================================ 6F 회의실
def table(g):
    """긴 탁자 한 토막(길이 30, 폭 22, 높이 3.6). 여섯을 이으면 180"""
    for i in range(6):
        slab(g, WD[(i * 3 + 1) % 4], AT(0, -9.2 + 3.68 * i, 3.0), 30, 3.62, .7, .08)
    for y in (-10.9, 10.9):
        slab(g, "MWoodD", AT(0, y, 2.7), 30, .5, 1.1, .08)
    for x in (-10, 10):
        slab(g, "MWoodD", AT(x, 0, .4), 1.8, 15, 2.6, .15)
        slab(g, "MWoodD", AT(x, 0, 0), 2.8, 18, .8, .15)
    slab(g, "MWoodD", AT(0, 0, 1), 20, 1.2, 1.2, .1)


def bell(g):
    """종(12×12, 높이 16): 나무틀에 매단 네모 어깨 종. 물결을 부르는 물건"""
    for x in (-5, 5):
        slab(g, "MStoneD", AT(x, 0, -.3), 2.6, 6, 1.5, .2)
        slab(g, "MWood", AT(x, 0, 1.2), 1.4, 1.6, 13.2, .14)
        for s in (-1, 1):
            plank(g, "MWoodD", (x, s * 2.6, 1.2), (x, s * .5, 7), .8, .9, 80 + x + s, (1, 0, 0), 1)
    slab(g, "MWoodL", AT(0, 0, 14), 13.4, 2.0, 1.7, .16)
    slab(g, "MIronD", AT(0, 0, 13.1), 1.6, 1.4, 1.0, .1)
    lathe_at(g, "MBrass", AT(0, 0, 4.6), [(3.7, 0), (3.5, .5), (2.9, 1.6), (2.5, 3.6), (2.35, 5.8), (1.9, 7.4), (.9, 8.2), (.5, 8.6)], 26)
    W.torus(g, "MBrass", AT(0, 0, 5.4), 3.5, .2, 26, 6)
    W.torus(g, "MBrass", AT(0, 0, 10.6), 2.36, .16, 24, 6)
    lathe_at(g, "MIronD", AT(0, 0, 3.6), [(.2, 0), (.75, .3), (.75, 1.0), (.25, 1.5), (.2, 3)], 12)


# ================================================================ 7F · 8F
def desk(g):
    """큰 책상(20×9, 높이 3.8, 앉는 쪽 = +y): 서랍 두 줄과 가죽 상판"""
    for x in (-7.2, 7.2):
        slab(g, "MWoodD", AT(x, .4, 0), 5, 7.4, 3.2, .12)
        for z in (.35, 1.35, 2.3):
            slab(g, "MWood", AT(x, 4.15, z), 4.4, .3, .85, .06)
            slab(g, "MBrass", AT(x, 4.4, z + .32), 1.1, .3, .2, .05)
        slab(g, "MWood", AT(x, -3.4, .5), 4.2, .3, 2.3, .1)
    slab(g, "MWoodD", AT(0, -3.1, .6), 9.6, .5, 2.6, .08)
    slab(g, "MWoodL", AT(0, 0, 3.2), 20, 9.4, .6, .14)
    slab(g, "MLeather", AT(0, .3, 3.74), 12, 6.4, .12, .03)
    for i, (x, y, r) in enumerate(((-7.6, -1.4, .2), (-6.8, 1.6, -.15), (7.4, .4, .1))):
        for k in range(3 - i):
            slab(g, ("MCloth", "MLinen", "MLeather")[(i + k) % 3], AT(x, y, 3.8 + .5 * k) @ RZ(r + k * .1), 2.6, 3.4, .48, .05)
    slab(g, "MLinen", AT(1, .4, 3.86) @ RZ(.1), 3, 4, .06, .01)


# ================================================================ 지하
def track(g):
    """선로 한 토막(길이 16, x 방향, 너비 6): 침목 넷과 레일 둘"""
    for i in range(4):
        slab(g, WD[(i * 3) % 4], AT(-6 + 4 * i, 0, -.25), 1.5, 8.4, .6, .1)
    for y in (-3, 3):
        slab(g, "MIron", AT(0, y, .3), 16.05, .9, .2, .04)
        slab(g, "MIronD", AT(0, y, .45), 16.05, .3, .45, .04)
        slab(g, "MIron", AT(0, y, .85), 16.05, .55, .25, .05)
        for i in range(4):
            for s in (-1, 1):
                slab(g, "MRust", AT(-6 + 4 * i, y + s * .55, .3), .4, .3, .35, .05)


def buffer(g):
    """선로 끝 막이(폭 9, 높이 5)"""
    for y in (-3.4, 3.4):
        slab(g, "MWood", AT(0, y, -.3), 1.6, 1.6, 5, .15)
        plank(g, "MWoodD", (4.4, y, .2), (.6, y, 3.8), 1.2, 1.3, 90 + int(y), (0, 1, 0), 1)
    slab(g, "MWoodL", AT(-.9, 0, 2.4), 1.2, 9.6, 1.6, .15)
    slab(g, "MIron", AT(-1.6, 0, 2.6), .3, 9.2, 1.2, .06)


def cart(g):
    """광차(길이 9, 폭 6.4, 높이 6.4): 쇠테 두른 나무 통, 바퀴 넷"""
    for x in (-2.7, 2.7):
        slab(g, "MIronD", AT(x, 0, .75), .5, 7, .5, .06)
        for y in (-3, 3):
            lathe_at(g, "MIron", AT(x, y - .35, 1.05) @ RX(-PI / 2), [(.2, 0), (1.15, 0), (1.15, .5), (.95, .7), (.2, .7)], 18)
    slab(g, "MWoodD", AT(0, 0, 1.5), 8.4, 5.2, .7, .1)
    f = lambda a, b, z: [V((x * a, y * b, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]  # noqa: E731
    C.loft(g, "MWood", AT(0, 0, 0), [f(3.4, 2.4, 2.1), f(4.4, 3.1, 6.0)])
    C.loft(g, "MBlack", AT(0, 0, 0), [f(3.9, 2.7, 6.0), f(3.9, 2.7, 6.04)])
    for z, a, b in ((2.2, 3.5, 2.5), (4.0, 3.95, 2.78), (5.7, 4.42, 3.12)):
        for s in (-1, 1):
            slab(g, "MIron", AT(s * a, 0, z), .3, 2 * b + .3, .6, .05)
            slab(g, "MIron", AT(0, s * b, z), 2 * a + .3, .3, .58, .05)
    for s in (-1, 1):
        lathe_at(g, "MIronD", AT(s * 4.2, 0, 1.8) @ RY(s * PI / 2), [(.5, 0), (.5, .7), (.8, .8), (.8, 1.0), (.2, 1.1)], 12)


def load(g):
    """광차에 담긴 광석"""
    for i, (x, y, w, h, m) in enumerate(((-2.2, -.8, 2.6, 1.7, "MStoneD"), (0, .9, 2.8, 1.9, "MStone"), (2.2, -.6, 2.6, 1.6, "MStoneD"), (.2, -1.4, 2.0, 1.4, "MOre"), (-1.4, 1.2, 2.0, 1.3, "MOre"), (1.8, 1.3, 1.8, 1.2, "MStone"), (0, 0, 2.2, 2.6, "MStoneD"))):
        frag(g, m, AT(x, y, 5.7) @ RZ(i * .9), w, w * .9, h, 100 + i, 5, .35)


def pump(g):
    """물 퍼내는 펌프(12×12, 높이 18): 돌 받침, 세운 쇠통 둘, 가로 저울대"""
    slab(g, "MStoneD", AT(0, 0, -.4), 12, 12, 2.2, .3)
    slab(g, "MStone", AT(0, 0, 1.7), 10, 9, 1.2, .25)
    for x in (-2.9, 2.9):
        lathe_at(g, "MRust", AT(x, 0, 2.9), [(1.9, 0), (1.9, 6.8), (1.7, 7), (1.7, 7.4)], 20)
        for z in (2.9, 6, 9.4):
            hoop(g, "MIron", AT(x, 0, z), [(1.7, 0), (2.3, 0), (2.3, .7), (1.7, .7)], 20)
        slab(g, "MIronD", AT(x, 0, 10), .5, .5, 5 + (.9 if x > 0 else -.9), .06)
    for y in (-2.6, 2.6):
        slab(g, "MIron", AT(0, y, 2.8), 1.3, .9, 13, .12)
        plank(g, "MIron", (-4, y, 3), (-.4, y, 11), .7, .8, 111 + int(y), (0, 1, 0), 0)
        plank(g, "MIron", (4, y, 3), (.4, y, 11), .7, .8, 113 + int(y), (0, 1, 0), 0)
    M = AT(0, 0, 15.4) @ RY(-.3)
    slab(g, "MRust", M @ AT(0, 0, -.8), 12, 1.6, 1.6, .16)
    slab(g, "MIron", M @ AT(-5.6, 0, -1.7), 1.8, 2.2, 3.4, .2)
    lathe_at(g, "MBrass", AT(0, -3.3, 15.4) @ RX(-PI / 2), [(.4, 0), (1.0, .1), (1.0, 6.5), (.4, 6.6)], 14)
    C.tube(g, "MRust", AT(0, 0, 0), [(4.6, 0, 4.2), (6.6, 0, 4.2), (7.4, 0, 3.2), (7.4, 0, -2)], .9, .9, 12)
    W.torus(g, "MIron", AT(5.4, 0, 4.2) @ RY(PI / 2), 1.1, .25, 16, 6)


def gauge(g):
    """수위 눈금(높이 14): 벽에 붙은 널에 금과 떠 있는 표"""
    slab(g, "MWoodD", AT(0, -.4, 0), 3.2, .7, 14, .1)
    for i in range(13):
        slab(g, "MLinen", AT(-.5 if i % 3 else 0, -.8, .8 + i), 1.4 if i % 3 else 2.4, .2, .2, .03)
    slab(g, "MIron", AT(0, -.8, 0), 3.6, .5, .6, .06)
    slab(g, "MIron", AT(0, -.8, 13.4), 3.6, .5, .6, .06)


def sluice(g):
    """수문(폭 14, 높이 14): 돌기둥 사이로 오르내리는 쇠 널문과 손잡이 바퀴"""
    for s in (-1, 1):
        slab(g, "MStoneD", AT(s * 8, 0, -.5), 3, 5, 15, .3)
        slab(g, "MIron", AT(s * 6.6, 0, 0), .8, 2.2, 14.4, .1)
    slab(g, "MStone", AT(0, 0, 13.6), 19.4, 5.4, 2.4, .3)
    for i in range(5):
        slab(g, ("MRust", "MIron")[i % 2], AT(0, 0, .2 + 1.9 * i), 12.6, .9, 1.84, .1)
    for x in (-4, 4):
        slab(g, "MIron", AT(x, -.6, .2), 1.0, .5, 9.6, .08)
    lathe_at(g, "MIronD", AT(0, 0, 9.4), [(.5, 0), (.5, 8.6)], 10)
    hoop(g, "MBrass", AT(0, 0, 17.6), [(2.0, 0), (2.5, 0), (2.5, .45), (2.0, .45)], 24)
    for i in range(3):
        slab(g, "MBrass", AT(0, 0, 17.65) @ RZ(PI * i / 3), 4.4, .4, .34, .06)


def vein(k):
    """광맥 바위(폭 24, 높이 16): 갈라진 바위 틈에서 나온 네모난 결정. 0 구리 · 1 금"""
    m = ("MOre", "MGold")[k]

    def f(g):
        for i, (x, y, w, d, h) in enumerate(((-7, 2, 11, 10, 11), (4, 3, 13, 11, 15.5), (0, -4, 9, 7, 7), (9, -3, 7, 7, 5.6), (-10, -4, 6, 6, 4.4))):
            frag(g, ("MStoneD", "MStone", "MStoneD")[i % 3], AT(x, y, -1.2) @ RZ(.12 * (i % 3 - 1)), w, d, h + 1.2, 120 + i + 7 * k, 6, .3)
        for i, (x, y, z, w, h, a, b) in enumerate(((-3, -5, 5, 2.0, 5.6, .5, .3), (-1.4, -5.4, 4.6, 1.5, 4.4, .7, -.1), (2.4, -3.2, 7.6, 2.4, 6.6, .55, -.35), (4.4, -3.4, 8, 1.6, 5, .75, -.7), (-7.4, -3, 7.6, 2.0, 5.6, .6, .5), (-5.4, -3.4, 7.4, 1.4, 4, .9, .05), (7.6, -5.4, 3.4, 1.8, 4.6, .6, -.5), (2, 2.4, 13, 2.2, 5.4, .1, .3), (5.4, 1, 13.4, 1.6, 4, .2, -.5), (-9.6, -6, 2, 1.4, 3.4, .6, .4))):
            M = AT(x, y, z) @ RY(b) @ RX(a) @ RZ(i * .5)
            quad(g, m, M, [(w / 2, w / 2, -1), (w / 2, w / 2, h * .82), (w * .24, w * .24, h)])
    return f


def lode(k):
    """큰 광맥 결정 무리(폭 26, 높이 22, 앞 = -y): 바위 없이 결정만. 산에 박힌 덩어리의 턱과 옆면에 꽂는다"""
    m = ("MOre", "MGold")[k]

    def f(g):
        for i, (x, y, w, h, a, b) in enumerate(((0, 1, 5.4, 21, .12, .06), (-5.4, -.4, 4.4, 16, .22, -.34), (5.6, -.2, 4.8, 17.4, .2, .38), (-2.4, -4, 3.6, 12, .6, -.16), (3.0, -4.4, 3.2, 10.4, .72, .2), (-9.6, -1, 3.2, 10, .3, -.7), (9.8, -1.4, 3.4, 11, .34, .74), (-7, -4.4, 2.6, 7.4, .8, -.5), (7.4, -4.8, 2.4, 7, .86, .5), (.4, -6.4, 2.2, 6, 1.1, 0))):
            M = AT(x, y, -1.4) @ RY(b) @ RX(a) @ RZ(.4 + i * .7)
            quad(g, m, M, [(w / 2, w / 2, -1), (w / 2, w / 2, h * .8), (w * .22, w * .22, h)])
        for i, (x, y, w, d, h) in enumerate(((-4, -2, 9, 7, 3.2), (5, -2.4, 10, 7, 2.6), (0, 2, 12, 6, 3.8))):
            frag(g, "MStoneD", AT(x, y, -1.6) @ RZ(.2 * i), w, d, h, 200 + i, 6, .3)
    return f


def timber(w, h):
    """동바리 한 틀(안 폭 w, 안 높이 h, 앞뒤 2): 두 기둥이 살짝 벌어지고 갓보가 얹힌다"""
    def f(g):
        for s in (-1, 1):
            plank(g, "MWood", (s * (w / 2 + 1.4), 0, -.5), (s * (w / 2 + .6), 0, h + .3), 1.9, 1.9, 130 + s, (0, 1, 0), 1)
            plank(g, "MWoodD", (s * (w / 2 + .5), 0, h - 3.6), (s * (w / 2 - 3.2), 0, h), 1.1, 1.2, 133 + s, (0, 1, 0), 1)
            slab(g, "MWoodD", AT(s * (w / 2 + 1.4), 0, -.5), 3.2, 3.0, 1.0, .15)
            slab(g, "MIron", AT(s * (w / 2 + .7), 0, h - 1.2), 2.5, 2.4, .7, .08)
        slab(g, "MWoodL", AT(0, 0, h + .2), w + 5.4, 2.4, 2.2, .2)
    return f


def prop(g):
    """큰 동바리(12×12, 높이 40): 통나무 넷을 쇠테로 묶은 기둥, 머리에 네 갈래 버팀"""
    slab(g, "MStoneD", AT(0, 0, -.4), 12, 12, 3, .4)
    for x in (-2.1, 2.1):
        for y in (-2.1, 2.1):
            slab(g, ("MWood", "MWoodD")[x * y > 0], AT(x, y, 2.4), 4.0, 4.0, 37, .5)
    for z in (4, 13, 22, 30):
        slab(g, "MIron", AT(0, 0, z), 9.0, 9.0, 1.3, .3)
    for M in (RZ(0), RZ(PI / 2), RZ(PI), RZ(-PI / 2)):
        plank(g, "MWoodD", tuple(M @ V((0, -3.6, 27))), tuple(M @ V((0, -13, 38.6))), 2.4, 2.6, 140, tuple(M @ V((1, 0, 0))), 1)
    slab(g, "MWoodL", AT(0, 0, 38.4), 30, 3.6, 2.6, .25)
    slab(g, "MWoodL", AT(0, 0, 37.6), 3.6, 30, 2.6, .25)


def ingots(g):
    """쌓은 판금(12×16, 높이 9.6): 엇갈려 쌓은 네모 쇳덩이"""
    for k in range(4):
        n, m = (3, 2) if k % 2 == 0 else (2, 3)
        for i in range(n):
            for j in range(m):
                if k == 3 and (i + j) % 3 == 2:
                    continue
                w, d = 11.4 / n, 15.4 / m
                quad(g, ("MGold", "MRust", "MSteel", "MIron")[(i * 2 + j + k) % 4], AT(-5.7 + w * (i + .5), -7.7 + d * (j + .5), 2.3 * k), [(w * .47, d * .47, 0), (w * .47, d * .47, .4), (w * .42, d * .43, 2.24)])


def bins(g):
    """나눔 상자(16×22, 높이 5): 칸 넷에 다른 광석"""
    for x in (-7.6, 7.6):
        slab(g, "MWoodD", AT(x, 0, 0), .8, 22, 5, .1)
    for y in (-10.6, 0, 10.6):
        slab(g, "MWood", AT(0, y, 0), 15, .8, 4.8, .1)
    slab(g, "MWood", AT(0, 0, 0), .8, 21, 4.6, .1)
    slab(g, "MWoodD", AT(0, 0, 0), 15, 21, .5, .05)
    for i, (x, y, m) in enumerate(((-3.7, -5.3, "MOre"), (3.7, -5.3, "MGold"), (-3.7, 5.3, "MStoneL"), (3.7, 5.3, "MRust"))):
        for k, (dx, dy, w, h) in enumerate(((-1.6, -2.2, 3.4, 2.8), (1.7, -1.6, 3.0, 2.4), (-1.3, 1.6, 3.2, 2.6), (1.6, 2.2, 3.2, 3.0), (0, 0, 3, 4.2))):
            frag(g, m, AT(x + dx, y + dy, .4) @ RZ(k * 1.1 + i), w, w * .9, h, 160 + i * 6 + k, 4, .3)


def lever(g):
    """전철기(높이 7): 쇠 받침에 기운 손잡이"""
    slab(g, "MIron", AT(0, 0, 0), 5, 3.4, .8, .12)
    for y in (-.9, .9):
        slab(g, "MIron", AT(0, y, .7), 2.6, .5, 2.2, .1)
    lathe_at(g, "MBrass", AT(0, -1.4, 2) @ RX(-PI / 2), [(.2, 0), (.5, .1), (.5, 2.7), (.2, 2.8)], 12)
    M = AT(0, 0, 2) @ RY(.42)
    slab(g, "MSteel", M @ AT(0, 0, -.6), .6, .6, 5.8, .1)
    lathe_at(g, "MRust", M @ AT(0, 0, 4.6), [(.3, 0), (.6, .2), (.6, 1.6), (.3, 1.8)], 12)


def stump(g):
    """그루터기(폭 5, 높이 3.4): 뿌리가 벌어진 밑동, 도끼가 두 번 들어간 비스듬한 단면. 줄기 두께·빛깔은 ForestKit 솔과 맞춘다"""
    ring = lambda r, z, tilt=0.0, flare=0.0: [V((math.cos(a) * (r + flare * (i % 3 == 0)), math.sin(a) * (r + flare * (i % 3 == 0)), z + tilt * math.cos(a))) for i, a in ((i, i * PI / 4.5 + .2) for i in range(9))]  # noqa: E731
    C.loft(g, "MWoodD", AT(0, 0, 0), [ring(2.3, -1.2, 0, 1.3), ring(1.9, .5, 0, .7), ring(1.6, 1.6, 0, .15), ring(1.55, 3.0, .45)])
    C.loft(g, "MWoodL", AT(0, 0, .02), [ring(1.32, 2.9, .45), ring(1.3, 3.04, .45)])
    C.loft(g, "MWoodD", AT(0, 0, .05), [ring(.62, 2.9, .45), ring(.6, 3.05, .45)])
    slab(g, "MWoodL", AT(.9, .2, 2.7) @ RY(.5), .5, 2.0, 1.1, .1)


KIT = dict(Winder=winder, Winder_Fire=brazier, Gate_Leaf=leaf, Gate_Jamb=jamb, Hearth_Sq=hearth, Cot=cot, Chair=chair, Judge=judge, Judge_Seat=seat, Evidence=evidence, Court_Rail=rail, Long_Table=table, Bell=bell, Desk_Big=desk,
           Track=track, Buffer=buffer, Cart=cart, Cart_Load=load, Pump=pump, Gauge=gauge, Sluice=sluice, Vein_Cu=vein(0), Vein_Au=vein(1), Lode_Cu=lode(0), Lode_Au=lode(1), Timber_S=timber(14, 15), Timber_M=timber(18, 20), Timber_L=timber(26, 24), Prop=prop, Ingots=ingots, Bins=bins, Switch=lever, Stump=stump)
PREFIX = {"V%02d" % (i + 1): "V_" + n for i, n in enumerate(KIT)}
A.SKIN.update({"MCoal": ((44, 40, 38), "Slate"), "MHot": ((226, 104, 40), "Neon"), "MLinen": ((196, 184, 156), "Fabric")})
A.R.PALETTE.update({k: "#%02X%02X%02X" % c for k, (c, _) in A.SKIN.items()})

if __name__ == "__main__":
    A.ship(KIT, PREFIX, "MineKit2")
