# -*- coding: utf-8 -*-
"""sanc_kit.py — 탑의 성역 3판(회사/성역_설계.md)의 블렌더 틀. (2026-12-28)

  blender -b -P models/sanc_kit.py · -- sheet [이름 …] · -- 이름 …      약속은 mine_kit.py 와 같다(앞 = -y, 블렌더 (x, y, z) = 로블록스 (-x, z, y)). 놓는 표 = tools/sanc_dress.py
부서진 유적의 회백 단색. 색은 등불과 표석의 푸른 줄뿐. 사람·짐승 모양과 뼈는 없다."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mine_kit as A  # noqa: E402
from mine_kit import AT, C, PI, RX, RY, RZ, V, W, frag, hoop, lathe_at, plank, rivets, slab  # noqa: E402

A.SKIN.clear()
A.SKIN.update({
    "TStone": ((198, 194, 178), "Limestone"), "TStoneL": ((214, 210, 196), "Limestone"), "TStoneD": ((168, 165, 152), "Limestone"), "TWeather": ((128, 129, 120), "Slate"), "TJoint": ((92, 93, 89), "Slate"),
    "TIron": ((78, 80, 82), "Metal"), "TIronD": ((54, 56, 58), "Metal"), "TRust": ((104, 86, 74), "CorrodedMetal"), "TWood": ((124, 113, 96), "Wood"), "TWoodD": ((92, 84, 72), "Wood"), "TWoodL": ((150, 138, 118), "Wood"),
    "TBlue": ((122, 202, 255), "Neon"), "TAmber": ((206, 156, 92), "Neon"), "TLinen": ((186, 178, 158), "Fabric"), "TLinenD": ((140, 132, 116), "Fabric"), "TRope": ((158, 142, 112), "Fabric"), "TBrass": ((160, 138, 96), "Metal"),
})
A.R.PALETTE.update({k: "#%02X%02X%02X" % c for k, (c, _) in A.SKIN.items()})
ST = ("TStone", "TStoneD", "TStoneL", "TStone", "TStoneD")
Q4 = (RZ(0), RZ(PI / 2), RZ(PI), RZ(-PI / 2))


def quad(g, m, M, rows):
    """네모 뿔대: rows = [(반폭 x, 반폭 y, 높이)]"""
    C.loft(g, m, M, [[V((x * a, y * b, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for a, b, z in rows])


def brick(g, m, x0, x1, y0, y1, z0, z1, b=.3):
    slab(g, m, AT((x0 + x1) / 2, (y0 + y1) / 2, z0), x1 - x0, y1 - y0, z1 - z0, b)


def ashlar(g, x0, x1, y0, y1, z0, z1, seed=0, course=4.2, L=9.0, top=None, jut=.5):
    """줄눈이 어긋난 큰 돌벽. top(x) = 그 자리의 무너진 높이(없으면 z1)"""
    rnd = random.Random(seed * 71 + 5)
    n = max(1, round((z1 - z0) / course))
    brick(g, "TJoint", x0 + .5, x1 - .5, y0 + .5, y1 - .5, z0, z0 + max(1, (min([top(x0 + (x1 - x0) * k / 12) for k in range(13)]) if top else z1) - z0 - .6), .1)
    for i in range(n):
        a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        x = x0
        while x < x1 - .1:
            e = x + L * rnd.uniform(.7, 1.35) * (.5 if x == x0 and i % 2 else 1)
            e = x1 if x1 - e < L * .45 else e
            if top is None or b < top((x + e) / 2) + rnd.uniform(-1, 1.6):
                j = rnd.uniform(0, jut)
                M = AT((x + e) / 2, (y0 + y1) / 2, a + .04)
                if top and b > top((x + e) / 2) - course * .8:
                    frag(g, "TStoneD", M, e - x - .12, y1 - y0 + j, b - a - .08, int(x * 7 + i * 31 + seed), 3, .22)
                else:
                    slab(g, ST[rnd.randrange(5)] if rnd.random() > .16 else "TWeather", M, e - x - .12, y1 - y0 + j, b - a - .08, .22)
            x = e


# ================================================================ 큰 문과 기둥
def pier(h, broken=0):
    def f(g):
        """네모 기둥(12×12): 두 단 받침, 네 면의 세로 홈, 세 겹 머리"""
        quad(g, "TStoneD", AT(0, 0, -1), [(8, 8, 0), (8, 8, 3)])
        quad(g, "TStone", AT(0, 0, 2), [(7, 7, 0), (7, 7, 2.2), (6, 6, 3.4)])
        z, i, n = 5.4, 0, max(1, round((h - (0 if broken else 7) - 5.4) / 6.2))
        s = (h - (0 if broken else 7) - 5.4) / n
        for i in range(n):
            m = ("TStone", "TStoneD", "TStoneL")[(i * 2 + broken) % 3]
            o = ((0, 0), (.25, -.15), (-.2, .2), (.1, .25))[i % 4]
            last = broken and i == n - 1
            if last:
                frag(g, m, AT(o[0], o[1], z) @ RZ(.05), 10.6, 10.6, s, 40 + broken, 3, .3)
            else:
                slab(g, m, AT(o[0], o[1], z), 10.6, 10.6, s - .1, .5)
            if not last:
                for M in Q4:
                    for x in (-2.6, 2.6):
                        slab(g, "TJoint", M @ AT(x, -5.12, z + .5), .9, .5, s - 1.2, .1)
            z += s
        if not broken:
            quad(g, "TStoneD", AT(0, 0, z), [(5.4, 5.4, 0), (6.6, 6.6, 1.6), (6.6, 6.6, 2.4)])
            quad(g, "TStone", AT(0, 0, z + 2.4), [(7.2, 7.2, 0), (8.4, 8.4, 1.8), (8.4, 8.4, 4.4)])
            for M in Q4:
                for x in (-5, 0, 5):
                    slab(g, "TStoneD", M @ AT(x, -8.5, z + 4.9), 2.4, .6, 1.2, .15)
    return f


def beam(g):
    """네모 기둥 위에 얹는 들보(길이 40, 높이 9)"""
    slab(g, "TStoneD", AT(0, 0, 0), 40, 11, 4.2, .4)
    for x, w, m in ((-13.4, 13, "TStone"), (.2, 13.8, "TStoneL"), (13.6, 12.6, "TStone")):
        slab(g, m, AT(x, 0, 4.2), w, 12.6, 4.6, .4)
    for s in (-1, 1):
        for i in range(9):
            slab(g, "TJoint", AT(-16 + 4 * i, s * 5.55, 1), 1.6, .4, 2.4, .1)


def beam_fallen(g):
    """떨어져 두 동강 난 들보: 한 토막은 기울어 박혔다"""
    frag(g, "TStone", AT(-9, 0, -1.4) @ RY(.16) @ RZ(.1), 21, 11, 8.6, 61, 5, .4)
    frag(g, "TStoneD", AT(13, 2.6, -1) @ RY(-.09) @ RZ(-.3), 16, 11, 8.2, 62, 5, .4)


def gate(g):
    """서문(길목 40, 폭 112, 높이 92): 탑처럼 솟은 문루 둘. 왼쪽은 성하고 오른쪽은 어깨가 무너졌다. 들보는 가운데가 끊겨 하늘이 보인다"""
    for s in (-1, 1):
        x0, x1 = (-54, -20) if s < 0 else (20, 54)
        slab(g, "TStoneD", AT(s * 37, 0, -2), 39, 33, 5.4, .6)
        slab(g, "TStone", AT(s * 37, 0, 3.4), 36.6, 30, 3.2, .5)
        top = (lambda x: 92) if s < 0 else (lambda x: 78 - max(0, x - 33) * 1.9)                      # noqa: E731
        ashlar(g, x0 + 1.4, x1 - 1.4, -12, 12, 6.6, 84 if s < 0 else 78, 7 + s, 6.4, 13, None if s < 0 else top, .7)
        for y in (-1, 1):                                                                              # 붙임기둥 둘씩
            for x in (s * 26, s * 48):
                h = 72 if s < 0 or x < 40 else 34
                slab(g, "TStoneD", AT(x, y * 13.6, 6), 8, 4.4, 4.4, .4)
                for k in range(int(h / 9)):
                    slab(g, ("TStoneL", "TStone")[k % 2], AT(x, y * 13.3, 10.4 + 9 * k), 6.4, 3.6, 8.9, .3)
                if h == 72:
                    slab(g, "TStoneD", AT(x, y * 13.8, 82.2), 8.4, 5, 2.6, .4)
            for k, z in enumerate((26, 50)):                                                           # 문루 앞 깊은 벽감
                if s < 0 or z < 40:
                    slab(g, "TJoint", AT(s * 37, y * 12.2, z), 8.4, 1.1, 15, .2)
                    slab(g, "TStoneL", AT(s * 37, y * 12.8, z - 1.6), 11, 1.9, 1.6, .25)
                    slab(g, "TStoneL", AT(s * 37, y * 12.8, z + 15), 11.4, 1.9, 2.2, .25)
        if s < 0:
            slab(g, "TStoneD", AT(-37, 0, 84), 38, 28, 3, .5)
            slab(g, "TStoneL", AT(-37, 0, 87), 41, 31, 3.4, .6)
            slab(g, "TStone", AT(-37, 0, 90.4), 34, 24, 3.6, .6)
    for i, (x, w, z) in enumerate(((-15.4, 10, 62), (-6.4, 8.6, 62.4))):                               # 문루에서 내민 들보: 물린 돌이라 떠 있지 않다
        frag(g, ("TStoneL", "TStone")[i], AT(x, 0, z), w, 17, 11, 80 + i, 3 + i * 2, .3 + i * .1)
        slab(g, "TStoneD", AT(x - 1.4, 0, z - 4.6), w * (1 - i * .4), 14, 4.8, .4)
    frag(g, "TStone", AT(16.4, 0, 61.6), 9, 17, 11, 84, 5, .4)
    slab(g, "TStoneD", AT(17.6, 0, 57), 6, 14, 4.8, .4)


def small_gate(g):
    """북·동·남·광산문(길목 24, 폭 60, 높이 50): 네모 기둥 넷과 들보"""
    for s in (-1, 1):
        ashlar(g, *sorted((s * 14, s * 30)), -8, 8, 0, 38, 20 + s, 5.2, 9, None if s < 0 else (lambda x: 38 - max(0, x - 22) * 1.8), .5)
        slab(g, "TStoneD", AT(s * 22, 0, -2), 19, 20, 4.6, .5)
        for y in (-1, 1):
            slab(g, "TStoneL", AT(s * 16.4, y * 9, 2.6), 5, 3, 35, .35)
            slab(g, "TStoneD", AT(s * 16.4, y * 9.2, 36), 6.4, 4, 2.4, .35)
    slab(g, "TStoneD", AT(0, 0, 38.2), 42, 17, 3.2, .4)
    slab(g, "TStoneL", AT(-7.5, 0, 41.4), 29, 19, 5, .5)
    frag(g, "TStone", AT(14.4, 0, 41.4), 14, 18.4, 5, 91, 5, .4)
    slab(g, "TStone", AT(-9, 0, 46.4), 20, 13, 3.6, .5)


# ================================================================ 떨어진 탑 토막(길이 50, 원점 = 굴 바닥 가운데. 안 반지름 34, 바깥 45, 축은 바닥 위 25)
def shell(kind):
    def f(g):
        """누운 탑 한 마디: 돌고리 다섯. 바닥은 평평하게 메워졌고, 겉에는 탑의 나선 띠가 그대로 감겨 있다"""
        rnd = random.Random(kind * 17 + 3)
        Q = AT(0, 0, 25) @ RX(-PI / 2)                                                                 # 고리 축 = y
        n = 20
        for i in range(5):
            for k in range(n):
                a = 2 * PI * (k + (i % 2) * .5) / n                                                    # a = 0 이 +x, PI/2 가 위(-y → z)
                up = math.sin(a)
                if up < -.86:
                    continue                                                                           # 땅에 묻힌 데
                y0 = -25 + 10 * i
                hole = (kind == 1 and up > .55 and 1 <= i <= 3 and abs(math.cos(a) - .1) < .62) or (kind == 2 and up > .2 - i * .12 and i >= 3 and math.cos(a) > -.5) or (kind == 3 and up > .74 - (1 - i) * .3 and i <= 1 and math.cos(a) < .4)
                if hole:
                    continue
                r0, r1 = 34 + rnd.uniform(0, .7), 44 + rnd.uniform(0, 1.6)
                h = PI / n - .008
                M = Q @ RZ(-a)
                rows = []
                for y in (y0 + .1, y0 + 9.9 + (rnd.uniform(-3, 1) if hole_near(kind, i, up) else 0)):
                    rows.append([V((r * math.cos(t), r * math.sin(t), y)) for r, t in ((r0, -h), (r1, -h), (r1, h), (r0, h))])
                C.loft(g, ST[rnd.randrange(5)] if rnd.random() > .2 else "TWeather", M, rows)
        for k in range(26):                                                                            # 나선 띠(탑 겉의 돌 띠와 같은 폭)
            for turn in (0, PI):
                a = turn + kind * 1.9 + k * PI / 26 * 1.15
                y = -24 + 48 * k / 25
                up = math.sin(a)
                i = min(4, int((y + 25) // 10))
                if up < -.45 or (kind == 1 and up > .45 and 0 < i < 4) or (kind == 2 and i >= 3 and up > .1) or (kind == 3 and i <= 1 and up > .3):
                    continue
                slab(g, ("TStoneL", "TStone", "TStoneD")[k % 3], Q @ RZ(-a) @ AT(47.2, 0, y - 3.4) @ RX(.5), 6.4, 6.6, 7.4, .5)
        for i in range(5):                                                                             # 메워진 바닥: 넓은 판
            for j, (x, w) in enumerate(((-14.6, 13.6), (-1.6, 12), (11.8, 14.4))):
                slab(g, ST[(i * 2 + j + kind) % 5], AT(x + (i % 2) * 1.2, -20 + 10 * i, -2.2), w, 9.8, 2.2 + .06 * ((i + j) % 3), .2)
        for s in (-1, 1):                                                                              # 벽 밑에 기댄 큰 토막
            for i, y in enumerate((-17, 3, 19)):
                frag(g, ("TStoneD", "TWeather", "TStone")[(i + (s > 0)) % 3], AT(s * (24.5 + i % 2), y, -3) @ RZ(.2 * s + i), 9 + i % 2 * 3, 11, 8 + 3 * ((i + (s > 0)) % 2), 120 + kind * 10 + i * 3 + s, 5, .4)
    return f


def hole_near(kind, i, up):
    return (kind == 2 and i == 2 and up > -.1) or (kind == 3 and i == 2 and up > .4) or (kind == 1 and i in (0, 4) and up > .5)


# ================================================================ 사슬
LINK = 12.0


def link(g):
    """큰 사슬 고리(원점 = 가운데, 긴 쪽 = z, 간격 12): 각지게 벼린 굵은 쇠. 하나 걸러 90도 돌려 끼운다"""
    a, b, t = 3.6, 7.6, 2.4
    for s in (-1, 1):
        slab(g, "TRust", AT(0, s * a, -b + 2.6), t, t, 2 * b - 5.2, .35)
        for q in (-1, 1):
            plank(g, "TRust", (0, s * a, q * (b - 2.9)), (0, s * 1.5, q * b), t, t, 3, (1, 0, 0), 0)
        slab(g, "TRust", AT(0, 0, s * b - t / 2), t, 4.4, t, .35)
        slab(g, "TIronD", AT(0, s * a, -1.2), t + .7, t + .7, 2.4, .2)


def anchor(g):
    """사슬을 박은 돌덩이(28×28, 높이 15): 쇠띠 둘을 두르고 위에 사슬 고리. 사슬은 +y(탑 쪽) 위로 간다"""
    slab(g, "TStoneD", AT(0, 0, -2), 28, 28, 5, .7)
    for i, (x, y, w, d) in enumerate(((-6, -6, 13, 13), (7, -6.4, 11.6, 12.4), (-6.4, 7, 12.2, 11.6), (6.6, 6.4, 12.6, 13))):
        slab(g, ST[i], AT(x, y, 3), w - .2, d - .2, 7.6 + .2 * (i % 2), .5)
    slab(g, "TStoneL", AT(0, 0, 10.6), 22, 22, 4, .8)
    for M in Q4:
        for z in (5, 11.6):
            slab(g, "TIron", M @ AT(0, -13.2 if z < 8 else -11.2, z), 26.6 if z < 8 else 22.6, .7, 1.9, .15)
            rivets(g, M @ AT(0, -13.6 if z < 8 else -11.6, z), [(x, .95) for x in (-9.6, -4.8, 0, 4.8, 9.6)], .42, "TBrass")
    slab(g, "TIronD", AT(0, 0, 14.6), 10, 10, 1.6, .3)
    for s in (-1, 1):
        slab(g, "TIron", AT(s * 3.1, 0, 15.8), 2.0, 6.4, 6.6, .5)
    lathe_at(g, "TBrass", AT(-5, 0, 19.6) @ RY(PI / 2), [(.3, 0), (1.3, .3), (1.3, 9.7), (.3, 10)], 14)


def clamp(g):
    """탑을 문 쇠 집게(원점 = 사슬 끝, 탑은 +y 쪽): 나선 띠에 걸친 갈고리 판과 큰 못 넷"""
    slab(g, "TIron", AT(0, 4, -7), 15, 2.4, 14, .5)
    slab(g, "TIronD", AT(0, 2.6, -4.6), 9, 1.6, 9.2, .4)
    for x in (-5.8, 5.8):
        for z in (-5, 5):
            lathe_at(g, "TBrass", AT(x, 3, z) @ RX(PI / 2), [(1.5, 0), (1.4, .8), (.5, 1.4)], 8)
        plank(g, "TIron", (x, 4.6, 6), (x, 16, 9), 2.6, 2.0, 5, (1, 0, 0), 0)
        plank(g, "TIron", (x, 4.6, -6), (x, 16, -7), 2.6, 2.0, 6, (1, 0, 0), 0)
    for s in (-1, 1):
        slab(g, "TIron", AT(s * 2.6, 0, -2.6), 1.6, 5, 5.2, .4)
    lathe_at(g, "TBrass", AT(-4.2, -.6, 0) @ RY(PI / 2), [(.3, 0), (1.1, .3), (1.1, 8.1), (.3, 8.4)], 12)


# ================================================================ 표석 · 비석 · 등
def stele_body(g, h=24.0):
    quad(g, "TStoneD", AT(0, 0, -1), [(7.4, 4.6, 0), (7.4, 4.6, 2.6)])
    quad(g, "TStone", AT(0, 0, 1.6), [(6.4, 3.8, 0), (6.4, 3.8, 1.8), (5.4, 2.8, 2.8)])
    C.loft(g, "TStone", AT(0, 0, 4.4), [[V((x * a, y * b, z + (q if x > 0 else 0))) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for a, b, z, q in ((5.0, 2.4, 0, 0), (4.6, 2.1, h - 8, 0), (4.4, 1.9, h - 6, 2.2))])
    slab(g, "TStoneL", AT(0, -2.2, 6.6), 7.6, .7, 12, .2)                                              # 새김판
    for z in (5.4, 19.2):
        slab(g, "TStoneD", AT(0, -2.2, z), 8.4, .9, .9, .15)


def ink(g, *segs, w=.55):
    """새김판에 푸른 줄: (x0, z0, x1, z1)"""
    for i, (x0, z0, x1, z1) in enumerate(segs):
        plank(g, "TBlue", (x0, -2.62, 12.6 + z0), (x1, -2.62, 12.6 + z1), w, .3, i, (0, 1, 0), 0)


def star(n, r, cut=()):
    return [(0, 0, r * math.sin(2 * PI * k / n), r * math.cos(2 * PI * k / n)) for k in range(n)]


SIGN = {
    "Plain": [(0, -4.6, 0, 3.8), *((0, z, s * 2.2, z + 2) for z in (-3, -1, 1) for s in (-1, 1)), (0, 3.8, -.9, 5), (0, 3.8, .9, 5)],                                  # 이삭
    "Forest": [(0, -5, 0, -2.6), *((s * w, z, 0, z + 2.8) for z, w in ((-2.8, 3), (-.4, 2.4), (2, 1.7)) for s in (-1, 1)), *((-w, z, w, z) for z, w in ((-2.8, 3), (-.4, 2.4), (2, 1.7)))],       # 솔
    "Desert": [(-3.2, -4, -1, -1.8), (-1, -1.8, .6, -3.2), (.6, -3.2, 2, -2), (2, -2, 3.4, -4), (-1.5, 1, 1.5, 1), (1.5, 1, 1.5, 4), (1.5, 4, -1.5, 4), (-1.5, 4, -1.5, 1)],                       # 모래 둔덕과 해
    "Swamp": [*((a, z, a + 1.7, z + 1.1) for z in (-4.4, -2.2) for a in (-3.4, 0)), *((a + 1.7, z + 1.1, a + 3.4, z) for z in (-4.4, -2.2) for a in (-3.4, 0)), (-1.6, 0, -1.6, 4.8), (1.2, 0, 1.2, 3.6), (-1.6, 2, .2, 3.4)],   # 물결과 갈대
    "Mine": [(-2.8, -4.4, 1.6, 2.6), (-2.2, 3.8, 1.6, 2.6), (1.6, 2.6, 3.2, -.8), (-2.2, 3.8, -3.4, 3)],                                                                                          # 곡괭이
    "Snow": [*star(6, 4.4), *((2.6 * math.sin(a), 2.6 * math.cos(a), 3.7 * math.sin(a + s * .34), 3.7 * math.cos(a + s * .34)) for a in (2 * PI * k / 6 for k in range(6)) for s in (-1, 1))],     # 눈꽃
    "Fire": [(-2.8, -4.4, 2.8, -4.4), (-2.8, -4.4, -2.2, -.4), (-2.2, -.4, -1, -1.6), (-1, -1.6, .2, 4.8), (.2, 4.8, 1.6, .8), (1.6, .8, 2.4, 1.8), (2.4, 1.8, 2.8, -4.4)],                       # 불길
}


def mark(k):
    def f(g):
        """표석(높이 27): 탑이 7층마다 지나는 지역 하나"""
        stele_body(g)
        ink(g, *SIGN[k])
    return f


def monument(g):
    """탑 앞 비석(폭 26, 높이 34): 한 줄만 새겼다. 글은 놓을 때 붙인다"""
    for i, (w, d) in enumerate(((30, 15), (25, 11.6), (21, 8.6))):
        slab(g, ("TStoneD", "TStone", "TStoneL")[i], AT(0, 0, -1 + 2.2 * i), w, d, 2.3, .3)
    C.loft(g, "TStone", AT(0, 0, 5.8), [[V((x * a, y * b, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for a, b, z in ((8.6, 2.6, 0), (8.2, 2.3, 22), (7.4, 2.0, 25))])
    frag(g, "TStoneD", AT(0, 0, 30.4), 14.4, 3.8, 3.4, 77, 4, .4)
    slab(g, "TStoneL", AT(0, -2.5, 8.4), 13.4, .8, 17.6, .25)
    slab(g, "TStoneD", AT(0, -2.6, 7.3), 14.8, 1.2, 1.1, .2)
    slab(g, "TStoneD", AT(0, -2.6, 26), 14.8, 1.2, 1.3, .2)


def lamp(g):
    """돌 등(높이 13): 네모 기둥, 위에 네 귀가 뚫린 불집"""
    quad(g, "TStoneD", AT(0, 0, -.6), [(1.9, 1.9, 0), (1.9, 1.9, 1.6), (1.3, 1.3, 2.4)])
    slab(g, "TStone", AT(0, 0, 1.8), 2.1, 2.1, 6.4, .25)
    quad(g, "TStoneD", AT(0, 0, 8.1), [(1.1, 1.1, 0), (1.8, 1.8, .9), (1.8, 1.8, 1.4)])
    slab(g, "TAmber", AT(0, 0, 9.5), 1.5, 1.5, 1.7, .2)
    for x in (-1, 1):
        for y in (-1, 1):
            slab(g, "TStone", AT(x * 1.35, y * 1.35, 9.4), .7, .7, 2.1, .1)
    quad(g, "TStoneL", AT(0, 0, 11.4), [(2.2, 2.2, 0), (2.2, 2.2, .5), (.5, .5, 1.7)])


def lamp_wall(g):
    """벽등(원점 = 벽 면, 불은 -y): 돌 까치발 위 네모 등"""
    slab(g, "TStoneD", AT(0, -.4, -3.4), 1.7, 1.0, 3.6, .15)
    slab(g, "TStone", AT(0, -1.4, -.8), 2.2, 2.8, .9, .15)
    slab(g, "TAmber", AT(0, -1.6, .1), 1.2, 1.2, 1.5, .15)
    for x in (-1, 1):
        for y in (-1, 1):
            slab(g, "TIronD", AT(x * .75, -1.6 + y * .75, 0), .25, .25, 1.9, .04)
    quad(g, "TIronD", AT(0, -1.6, 1.8), [(1.15, 1.15, 0), (1.15, 1.15, .25), (.25, .25, .9)])


def bench(g):
    """돌 의자(9×3, 높이 2.4)"""
    for x in (-3, 3):
        slab(g, "TStoneD", AT(x, 0, -.3), 1.6, 2.6, 2.1, .2)
    slab(g, "TStoneL", AT(0, 0, 1.7), 9, 3, .8, .2)


# ================================================================ 허무는 사람들: 순례단
def scaffold(g):
    """비계(32×12, 높이 44): 굵은 나무 기둥 여덟, 발판 세 층, 사다리. 뒤(+y)가 벽"""
    for x in (-15, -5, 5, 15):
        for y in (-5, 5):
            slab(g, "TWood", AT(x, y, -1), 1.5, 1.5, 45 if y > 0 else 43, .15)
            slab(g, "TStoneD", AT(x, y, -.8), 3, 3, 1.3, .2)
            for z in (13.6, 27.6, 41.4):
                slab(g, "TRope", AT(x, y, z), 2.0, 2.0, 1.4, .3)
    for k, z in enumerate((13.4, 27.4, 41.2)):
        for y in (-5.9, 5.9):
            plank(g, "TWoodD", (-17, y, z + .6), (17, y, z + .6), 1.0, 1.2, k * 3 + int(y), (0, 0, 1), 1)
        n0, n1 = ((-16.6, 9.6), (-9.6, 16.6), (-16.6, 16.6))[k]                                        # 사다리 구멍은 한쪽씩 비운다
        n = round((n1 - n0) / 2.6)
        for i in range(n):
            slab(g, ("TWoodL", "TWood", "TWoodD", "TWood")[(i * 3 + k) % 4], AT(n0 + (n1 - n0) * (i + .5) / n, -.2 + (i * 5 % 3) * .2, z + 1.2), 2.45, 12.8, .5, .08)
        plank(g, "TWoodD", (-16, -5.9, z + 5.4), (16, -5.9, z + 5.4), .8, .8, 30 + k, (0, 0, 1), 1) if k < 2 else None
    for k, (x, z0) in enumerate(((13, 0), (-13, 14.8), )):
        for s in (-1, 1):
            plank(g, "TWood", (x + s * 1.5, -3.4, z0), (x + s * 1.5, .8, z0 + 16), .6, .6, 50 + k, (1, 0, 0), 0)
        for i in range(8):
            plank(g, "TWoodL", (x - 1.7, -3.2 + .53 * i, z0 + 1.4 + 1.9 * i), (x + 1.7, -3.2 + .53 * i, z0 + 1.4 + 1.9 * i), .5, .5, 60 + i, (0, 0, 1), 0)
    for y in (-5.8, 5.8):
        plank(g, "TWoodD", (-15, y, 1), (-5, y, 13), .9, .9, 71, (0, 1, 0), 0)
        plank(g, "TWoodD", (15, y, 15), (5, y, 27), .9, .9, 72, (0, 1, 0), 0)


def crane(g):
    """나무 기중기(높이 46): 세모 다리, 앞(-y)으로 뻗은 팔, 감개, 줄에 묶인 돌"""
    for x in (-1, 1):
        plank(g, "TWood", (x * 9, 6, 0), (x * 1.2, 0, 34), 1.8, 1.8, 3, (1, 0, 0), 1)
        plank(g, "TWood", (x * 7, -7, 0), (x * 1.4, -1, 34), 1.6, 1.6, 4, (1, 0, 0), 1)
        slab(g, "TStoneD", AT(x * 9, 6, -.8), 4, 4, 1.6, .2)
        slab(g, "TStoneD", AT(x * 7, -7, -.8), 4, 4, 1.6, .2)
    plank(g, "TWoodD", (-8, 5.2, 5), (8, 5.2, 5), 1.3, 1.3, 5, (0, 0, 1), 1)
    slab(g, "TIron", AT(0, -.4, 32), 5.6, 4.6, 3, .3)
    plank(g, "TWood", (0, 9, 27), (0, -19, 46), 2.0, 2.2, 6, (1, 0, 0), 1)
    lathe_at(g, "TWoodL", AT(-5.4, 5.2, 8) @ RY(PI / 2), [(.4, 0), (1.9, .1), (1.9, 10.7), (.4, 10.8)], 14)
    for i in range(7):
        W.torus(g, "TRope", AT(-3.4 + i, 5.2, 8) @ RY(PI / 2), 2.0, .38, 16, 6)
    for s in (-1, 1):
        for k in range(4):
            slab(g, "TWoodD", AT(s * 6.2, 5.2, 8) @ RX(PI * k / 4) @ AT(0, 0, -3.4), .6, .6, 6.8, .08)
    plank(g, "TRope", (0, 5.6, 9.8), (0, -18.2, 45), .4, .4, 8, (1, 0, 0), 0)
    plank(g, "TRope", (0, -18.6, 44.6), (0, -18.6, 15.8), .4, .4, 9, (1, 0, 0), 0)
    lathe_at(g, "TIron", AT(-.7, -18.6, 44.8) @ RY(PI / 2), [(.3, 0), (1.3, .1), (1.3, 1.3), (.3, 1.4)], 14)
    slab(g, "TStoneL", AT(0, -18.6, 6.4), 8, 6.4, 6, .35)
    for s in (-1, 1):
        plank(g, "TRope", (0, -18.6, 15.8), (s * 4.2, -18.6, 12.4), .35, .35, 11, (0, 1, 0), 0)
        plank(g, "TRope", (s * 4.2, -18.6, 12.4), (s * 4.2, -18.6, 6.4), .4, 6.8, 12, (0, 1, 0), 0)


def sled(g):
    """돌 썰매(8×14): 굴림 통나무 셋 위의 썰매에 탑에서 떼어 낸 돌"""
    for i, y in enumerate((-5, 0, 5)):
        lathe_at(g, ("TWoodD", "TWood")[i % 2], AT(-5.4, y, .9) @ RY(PI / 2), [(.3, 0), (.95, .1), (.95, 10.7), (.3, 10.8)], 10)
    for x in (-3, 3):
        plank(g, "TWood", (x, 6.8, 2.2), (x, -6.4, 2.2), 1.2, 1.1, 5, (0, 0, 1), 1)
        plank(g, "TWood", (x, -6.2, 2.2), (x, -8.6, 3.6), 1.2, 1.1, 6, (0, 0, 1), 0)
    for i in range(5):
        slab(g, ("TWoodL", "TWood")[i % 2], AT(0, -5 + 2.5 * i, 2.7), 7.6, 1.6, .5, .08)
    slab(g, "TStone", AT(0, 1, 3.2), 6.4, 9, 5.6, .35)
    slab(g, "TStoneD", AT(.4, 1.6, 8.8), 5, 6, 3.4, .3)
    for y in (-1.6, 3.8):
        slab(g, "TRope", AT(0, y, 3.1), 6.7, .5, 5.9, .1)
    plank(g, "TRope", (-3, -8.4, 3.6), (0, -14, .4), .4, .4, 8, (0, 0, 1), 0)
    plank(g, "TRope", (3, -8.4, 3.6), (0, -14, .4), .4, .4, 9, (0, 0, 1), 0)


def blocks(kind):
    def f(g):
        """쌓아 둔 탑 돌: 네모반듯하게 떼어 낸 것"""
        for i, (x, y, z, w, d, h, r) in enumerate((((-6, 0, 0, 9, 12, 6, 0), (4.4, -1, 0, 10, 11, 6, .04), (-3, .6, 6, 11, 10, 5.4, -.06), (13.6, 3, 0, 7, 9, 5, .5)), ((0, 0, 0, 14, 9, 5.6, .03), (-1, .4, 5.6, 12, 8, 5.2, -.05), (.6, 0, 10.8, 9, 7.4, 5, .12), (-11, 4, 0, 7, 8, 6, .3)))[kind]):
            slab(g, ("TStone", "TStoneL", "TStoneD", "TStone")[i], AT(x, y, z - (.6 if z == 0 else 0)) @ RZ(r), w, d, h - .05 + (.6 if z == 0 else 0), .35)
            slab(g, "TWood", AT(x, y - d * .3, z - .1) @ RZ(r), w + 1, .7, .35, .05) if z else None
    return f


def nail(g):
    """벽 못(길이 26, 원점 = 땅, 비스듬히 박힘): 순례자들이 탑과 땅에 박는 큰 쇠못. 머리에 해진 천을 감았다"""
    M = AT(0, 0, -5) @ RX(.24)
    quad(g, "TIronD", M, [(.7, .7, 0), (1.3, 1.3, 9), (1.6, 1.6, 27)])
    quad(g, "TIron", M @ AT(0, 0, 27), [(2.9, 2.9, 0), (3.3, 3.3, .7), (3.3, 3.3, 1.8), (2.2, 2.2, 2.8)])
    slab(g, "TLinenD", M @ AT(0, 0, 21), 4.0, 4.0, 1.3, .4)
    slab(g, "TLinen", M @ AT(.1, 0, 22.2), 3.8, 3.8, 1.2, .4)
    plank(g, "TLinen", tuple(M @ V((1.4, -1.9, 22))), tuple(M @ V((2.2, -2.6, 14.5))), 1.5, .2, 3, (0, 1, 0), 1)
    frag(g, "TStoneD", AT(-2.2, .4, -.8) @ RZ(.4), 3.6, 4.6, 2.2, 5, 4, .4)
    frag(g, "TStone", AT(2.6, 1, -.8) @ RZ(1.2), 3.2, 3.6, 1.8, 6, 4, .4)


def banner(g):
    """순례단 깃대(높이 24): 표백 안 한 천에 금 간 벽 무늬"""
    slab(g, "TStoneD", AT(0, 0, -.6), 3.6, 3.6, 2, .3)
    slab(g, "TWoodD", AT(0, 0, 1), .9, .9, 23, .1)
    slab(g, "TWood", AT(0, -.2, 21.6), 8.4, .7, .7, .08)
    for i in range(6):
        x, h = -3.3 + 1.32 * i, (15, 14.2, 15.4, 13.4, 14.8, 12.6)[i]
        slab(g, ("TLinen", "TLinenD")[i % 2], AT(x, -.35 - .12 * math.sin(i * 1.7), 21.7 - h), 1.36, .22, h, .04)
    for z, xs in ((18, (-2.4, 0, 2.4)), (16, (-1.2, 1.2)), (14, (-2.4, 0, 2.4)), (12, (-1.2, 1.2))):    # 벽돌 무늬
        for x in xs:
            slab(g, "TIronD", AT(x, -.62, z), 1.9, .12, 1.3, .03)
    plank(g, "TLinenD", (1.6, -.78, 20), (-.4, -.78, 15.6), .5, .12, 1, (0, 1, 0), 0)
    plank(g, "TLinenD", (-.4, -.78, 15.6), (.9, -.78, 11), .5, .12, 2, (0, 1, 0), 0)


# ================================================================ 집: 앞 기둥 · 지붕 · 표지
def porch(g):
    """앞 기둥(3×3, 높이 13)"""
    quad(g, "TStoneD", AT(0, 0, 0), [(2.0, 2.0, 0), (2.0, 2.0, .9), (1.5, 1.5, 1.4)])
    for i, z in enumerate((1.4, 5.2, 8.8)):
        slab(g, ("TStone", "TStoneL", "TStoneD")[i], AT(0, 0, z), 2.6, 2.6, 3.8 if i == 0 else 3.6 if i == 1 else 2.6, .25)
    quad(g, "TStoneD", AT(0, 0, 11.4), [(1.3, 1.3, 0), (2.0, 2.0, .8), (2.0, 2.0, 1.6)])


def window(g):
    """벽에 덧대는 돌 창틀(폭 6, 높이 9, 원점 = 벽 면 아래 가운데): 속은 호박빛, 쇠살"""
    slab(g, "TAmber", AT(0, .1, .6), 4.4, .3, 7.2, .05)
    for x in (-1, 1):
        slab(g, "TStoneL", AT(x * 2.7, -.3, 0), 1.2, 1.2, 8.4, .12)
        slab(g, "TIronD", AT(x * .75, -.2, .5), .25, .25, 7.4, .04)
    slab(g, "TStoneL", AT(0, -.5, -.7), 7.6, 1.8, 1.0, .12)
    slab(g, "TStoneL", AT(0, -.4, 8.2), 7.4, 1.5, 1.4, .15)
    for z in (3, 5.6):
        slab(g, "TIronD", AT(0, -.2, z), 4.4, .25, .25, .04)


def m_chapel(g):
    """표지 · 순례단 교당(높이 22): 금 간 벽 토막에 큰 못이 박혔다"""
    slab(g, "TStoneD", AT(0, 0, -.8), 15, 7, 2.2, .3)
    for i, (x, z, w, m) in enumerate(((-3.4, 1.4, 6.6, "TStoneL"), (3.4, 1.4, 6.8, "TStone"), (-4.6, 5.6, 4.4, "TStone"), (1.8, 5.6, 7.8, "TStoneL"), (-2.8, 9.8, 7.6, "TStoneD"), (4, 9.8, 5.4, "TStone"))):
        slab(g, m, AT(x, 0, z), w - .15, 4.6, 4.1, .3)
    frag(g, "TStoneL", AT(-3.8, 0, 14), 5.8, 4.4, 3.8, 9, 5, .4)
    M = AT(0, -1.2, 11) @ RX(1.02)
    quad(g, "TIronD", M @ AT(0, 0, -4), [(.5, .5, 0), (1.1, 1.1, 14)])
    quad(g, "TIron", M @ AT(0, 0, 10), [(2.0, 2.0, 0), (2.4, 2.4, .6), (2.4, 2.4, 1.6), (1.5, 1.5, 2.4)])
    for a, b in (((0, 11), (-3.4, 6)), ((-3.4, 6), (-2, 1.6)), ((0, 11), (3.6, 7.6)), ((3.6, 7.6), (3, 3.4))):
        plank(g, "TJoint", (a[0], -2.36, a[1]), (b[0], -2.36, b[1]), .5, .3, 3, (0, 1, 0), 0)


def m_record(g):
    """표지 · 등반 기록소(높이 26): 작은 탑. 위로 갈수록 좁아지는 돌단과 감아 오르는 계단, 꼭대기에 푸른 정육면체"""
    for i in range(6):
        w = 10.4 - 1.25 * i
        slab(g, ST[i % 5], AT(0, 0, -.6 + 3.3 * i), w, w, 3.25, .3)
        for k in (0, 2):                                                                               # 감아 오르는 계단: 단마다 마주 보는 두 면
            M = Q4[(i + k) % 4]
            for j in range(5):
                slab(g, ("TStoneL", "TStone")[j % 2], M @ AT(-w / 2 + w * (j + .5) / 5, -w / 2 - .55, -.6 + 3.3 * i), w / 5 - .04, 1.5, .66 * (j + 1), .08)
    slab(g, "TStoneL", AT(0, 0, 19.2), 5.4, 5.4, .9, .2)
    M = AT(0, 0, 23.2) @ RX(.62) @ RY(.62)
    slab(g, "TBlue", M @ AT(0, 0, -1.6), 3.2, 3.2, 3.2, .2)
    for s in (-1, 1):
        slab(g, "TIronD", AT(s * 2.3, 0, 19.9), .5, .5, 3.6, .06)
        plank(g, "TIronD", (s * 2.3, 0, 23.2), (s * 1.6, 0, 23.2), .5, .5, 3, (0, 0, 1), 0)


KIT = dict(Pier_A=pier(58), Pier_B=pier(37, 1), Pier_C=pier(17, 2), Pier_Beam=beam, Beam_Fallen=beam_fallen, Gate_West=gate, Gate_Small=small_gate, Shell_A=shell(0), Shell_B=shell(1), Shell_N=shell(2), Shell_S=shell(3),
           Chain=link, Anchor=anchor, Clamp=clamp, **{"Stone_" + k: mark(k) for k in SIGN}, Monument=monument, SLamp=lamp, SLamp_Wall=lamp_wall, SBench=bench, Scaffold=scaffold, SCrane=crane, Sled=sled, Blocks_A=blocks(0), Blocks_B=blocks(1),
           Nail=nail, SBanner=banner, Porch=porch, SWindow=window, Mark_Chapel=m_chapel, Mark_Record=m_record)
PREFIX = {"V%02d" % (i + 1): "V_" + n for i, n in enumerate(KIT)}

if __name__ == "__main__":
    A.ship(KIT, PREFIX, "SancKit")
