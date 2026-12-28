# -*- coding: utf-8 -*-
"""green_kit.py — 평원 2판 · 숲 3판(회사/평원_숲_설계.md)의 블렌더 틀. (2026-12-28)

  blender -b -P models/green_kit.py · -- sheet [이름 …] · -- 이름 …      약속은 mine_kit.py 와 같다(앞 = -y, 블렌더 (x, y, z) = 로블록스 (-x, z, y)). 놓는 표 = tools/plain_dress.py · wood_dress.py
잎은 이 맵 나무(ForestKit)와 같은 귀 깎인 네모 덩이. 사람·짐승 모양과 뼈는 없다."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mine_kit as A  # noqa: E402
import mire_top_kit as Q  # noqa: E402
import wood_kit as W  # noqa: E402  (줄기 가닥·잎 덩이: 나무 말씨를 한곳에서)
from mine_kit import AT, C, PI, RX, RY, RZ, V, plank, slab  # noqa: E402
from kalodor_street import limb  # noqa: E402

A.SKIN.clear()
A.SKIN.update({
    "PkA": ((236, 178, 196), "Grass"), "PkB": ((246, 206, 216), "Grass"), "PkC": ((214, 146, 172), "Grass"), "WhA": ((240, 236, 226), "Grass"), "WhB": ((224, 222, 206), "Grass"),
    "FlRed": ((206, 74, 70), "SmoothPlastic"), "FlPink": ((238, 158, 186), "SmoothPlastic"), "FlWhite": ((246, 244, 236), "SmoothPlastic"), "FlYel": ((240, 204, 92), "SmoothPlastic"), "FlVio": ((152, 124, 204), "SmoothPlastic"), "FlCore": ((232, 176, 64), "SmoothPlastic"),
    "Stem": ((84, 122, 58), "Grass"), "StemD": ((66, 100, 50), "Grass"), "Pam": ((206, 190, 132), "Grass"), "PamD": ((168, 162, 100), "Grass"), "Cut": ((146, 160, 96), "SmoothPlastic"),
    "BkA": ((92, 70, 56), "Wood"), "BkB": ((74, 57, 47), "Wood"), "BkC": ((106, 82, 64), "Wood"), "BkD": ((62, 48, 40), "Wood"), "MsA": ((86, 116, 56), "Grass"), "MsB": ((66, 94, 48), "Grass"), "Post": ((138, 90, 69), "Wood"), "PostD": ((94, 64, 51), "Wood"), "PostL": ((166, 124, 90), "Wood"), "Tile": ((85, 88, 79), "Slate"), "TileD": ((66, 69, 63), "Slate"),
    "Pl": ((226, 220, 203), "SmoothPlastic"), "StA": ((193, 190, 176), "Limestone"), "StB": ((169, 165, 151), "Limestone"), "Teal": ((78, 111, 99), "SmoothPlastic"), "Och": ((186, 142, 78), "SmoothPlastic"), "Br": ((186, 150, 84), "Metal"), "Fe": ((70, 70, 74), "Metal"),
    "Red": ((168, 60, 52), "SmoothPlastic"), "Ln": ((214, 204, 178), "Fabric"), "LnD": ((184, 172, 146), "Fabric"), "Gls": ((150, 190, 186), "Glass"), "Glow": ((255, 206, 132), "Neon"), "Paper": ((236, 228, 206), "SmoothPlastic"), "Rp": ((168, 146, 106), "Fabric"),
})
A.R.PALETTE.update({k: "#%02X%02X%02X" % c for k, (c, _) in A.SKIN.items()})
I4, po = Q.I4, Q.po


def prism(g, m, M, r0, r1, z0, z1, n=8):
    C.loft(g, m, M, [[V((r * math.cos(2 * PI * i / n + PI / n), r * math.sin(2 * PI * i / n + PI / n), z)) for i in range(n)] for r, z in ((r0, z0), (r1, z1))])


def lathe(g, m, M, rows, n=10):
    C.loft(g, m, M, [[V((r * math.cos(2 * PI * i / n), r * math.sin(2 * PI * i / n), z)) for i in range(n)] for r, z in rows])


# ================================================================ 꽃나무
def wind(g, m, pts, rs, seg=8, ridge=0, seed=0, n=3, *_):
    """감겨 뻗는 가닥 여럿(rs = 반지름)"""
    W.sq(g, m, pts, [r * 2 for r in rs], n, 2, int(seed * 10), 1)


def puff(g, t, c, w, d, h, yaw, seed, *_):
    W.clump(g, (t[0], t[-1]) if t[0] != t[-1] else (t[0], t[1]), c, w * 1.12, d * 1.12, h * 1.5, seed, 2 if w > 16 else 1)


def blossom(g):
    """활 언덕의 큰 꽃나무(높이 약 128): 평원 어디서나 보이는 표지. 바람에 동쪽으로 살짝 쏠렸다"""
    T = [V((0, 0, -8)), V((0, 0, 0)), V((-1, .6, 14)), V((-3, 1.5, 32)), V((-7, 1, 50)), V((-10, -1, 66))]
    wind(g, "BkA", T, [12, 11.4, 8.4, 7, 5.8, 4.4], 18, .07, .6, 5, .12)
    for i, (a, l, h, t) in enumerate(((14, 30, 11, 3.6), (66, 25, 9, 3), (118, 28, 12, 3.4), (170, 23, 8, 2.8), (221, 31, 12, 3.6), (272, 24, 9, 3), (322, 27, 11, 3.2))):
        wind(g, ("BkA", "BkB")[i % 2], [po(4, a, h + 8), po(8, a + 2, h), po(l * .55, a + 6, h * .34), po(l * .86, a + 12, 1), po(l * 1.05, a + 15, -7)], [t * .6, t, t * .9, t * .6, t * .35], 9, .07, i, 4)
    arms = [(40, 150, 40, 26, 4.4), (46, 20, 46, 30, 4.6), (52, 250, 40, 30, 4.2), (56, 320, 36, 34, 4), (60, 90, 36, 36, 4), (64, 190, 28, 36, 3.6)]
    n = 0
    tones = [("PkA", "PkB", "PkC"), ("PkB", "PkA", "PkC"), ("PkC", "PkA", "PkB")]
    for k, (z, a, l, up, t) in enumerate(arms):
        u = z / 66
        s = V((-10 * u * u, 1.2 * math.sin(u * 3), z))
        mid, tip = s + po(l * .5, a - 4, up * .3), s + po(l, a + 4, up)
        wind(g, "BkA", [s - V((0, 0, 4)), s + po(l * .2, a - 6, up * .06), mid, tip], [t, t * .85, t * .6, t * .3], 10, .06, k, 4)
        for w, o, dz in ((36, 0, 3), (27, 60, 9), (24, -64, -3), (20, 176, 8)):
            c = tip + (po(w * .46, a + o, dz) if o else V((0, 0, dz)))
            puff(g, tones[n % 3], c, w, w * .86, w * .36, a + n * 31, n + 60, 6)
            n += 1
    for x, y, z, w in ((-11, -1, 84, 44), (-2, 10, 96, 32), (-20, -8, 98, 30), (-9, 0, 110, 28), (-12, 2, 119, 18)):
        puff(g, tones[n % 3], V((x, y, z)), w, w * .88, w * .38, n * 37, n + 60, 6)
        n += 1


def bloom(kind, seed):
    """담 안의 꽃나무(높이 24~30)"""
    t = {"p": ("PkA", "PkB", "PkC"), "w": ("WhA", "WhB", "WhA")}[kind]

    def f(g):
        rnd = random.Random(seed)
        wind(g, "BkA", [V((0, 0, -5)), V((0, 0, 0)), V((.5, .3, 5)), V((-.4, .8, 11)), V((.3, .2, 16))], [2.1, 1.9, 1.35, 1.15, .7], 9, .07, seed, 3, .2)
        for i in range(5):
            wind(g, "BkB", [po(.4, i * 72, 2.4), po(1.6, i * 72 + 4, .8), po(3.4, i * 72 + 10, -.4), po(4, i * 72 + 12, -5)], [.4, .6, .5, .3], 6, .06, i, 2)
        for i in range(4):
            a, l, z = i * 92 + seed * 31, rnd.uniform(7, 9.4), 8 + i * 2.1
            s = V((0, .5, z))
            tip = s + po(l, a, l * .62)
            wind(g, "BkA", [s - V((0, 0, .8)), s + po(l * .5, a, l * .2), tip], [.8, .62, .34], 7, .06, i, 3)
            puff(g, t[i % 3:] + t[:i % 3], tip + V((0, 0, 1.4)), 10.5, 9.6, 5, a, seed * 7 + i, 5)
            puff(g, t[(i + 1) % 3:] + t[:(i + 1) % 3], tip + po(4.4, a + 80, 3), 7.4, 7, 4, a + 40, seed * 7 + i + 20, 3)
        puff(g, t, V((.3, .2, 20)), 13, 12, 6, seed * 20, seed + 90, 6)
        puff(g, t[1:] + t[:1], V((-1.4, .8, 24.4)), 8, 8, 4.4, seed * 33, seed + 95, 4)
    return f


# ================================================================ 꽃·풀
def pet(g, m, M, w, d, h):
    """모 안 깎은 얇은 상자(꽃잎은 수가 많아 가볍게)"""
    C.loft(g, m, M, [[V((x * w / 2, y * d / 2, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z in (0, h)])


def flower(g, x, y, h, m, k, r=.62):
    """대 하나에 네모 꽃잎 다섯"""
    a = k * 2.4
    top = V((x + .3 * math.cos(a), y + .3 * math.sin(a), h))
    C.tube(g, "Stem" if k % 3 else "StemD", I4, [V((x, y, -1)), V((x, y, h * .5)), top], .1, .07, 4)
    M = AT(*top) @ RZ(a) @ RX(.3 * math.sin(k * 1.7)) @ RY(.3 * math.cos(k * 1.3))
    for i in range(5):
        pet(g, m, M @ RZ(2 * PI * i / 5) @ RX(-.32) @ AT(0, r * .72, -.06), r * .84, r * 1.05, .16)
    pet(g, "FlCore", M @ AT(0, 0, -.02), r * .58, r * .58, .3)
    if k % 2:
        pet(g, "Stem", AT(x, y, h * .3) @ RZ(a + 1) @ RX(-.7), .3, 1.3, .08)


def patch(tones, seed, n=26, r=4.6, h=(1.4, 2.7), leaf=16):
    def f(g):
        rnd = random.Random(seed)
        for k in range(n):
            a, q = k * 2.399, r * math.sqrt((k + .5) / n)
            flower(g, q * math.cos(a) + rnd.uniform(-.3, .3), q * math.sin(a) + rnd.uniform(-.3, .3), rnd.uniform(*h), tones[k * 7 % len(tones)], k + seed, rnd.uniform(.5, .72))
        for k in range(leaf):
            a, q = k * 2.4 + 1, r * math.sqrt((k + .5) / leaf) * 1.05
            C.leaf(g, ("Stem", "StemD")[k % 2], AT(q * math.cos(a), q * math.sin(a), -.2) @ RZ(a) @ RY(-1.05), rnd.uniform(1.3, 2.1), .4, .03, -.2, 4)
    return f


def bed(tones, seed, w=18.0, d=8.0):
    """돌 테 두른 꽃밭"""
    def f(g):
        rnd = random.Random(seed)
        slab(g, "BkB", AT(0, 0, -1), w - 1, d - 1, 1.9, .1)
        for y in (-1, 1):
            for i, (a, b) in enumerate(((0, .22), (.22, .5), (.5, .69), (.69, 1))):
                slab(g, ("StA", "StB")[(i + (y > 0)) % 2], AT((a + b - 1) * w / 2, y * (d / 2 - .4), -1), (b - a) * w - .06, .9, 2.3 + .12 * (i % 3), .12)
        for x in (-1, 1):
            for i in range(2):
                slab(g, ("StB", "StA")[i], AT(x * (w / 2 - .4), (i - .5) * (d / 2 - .4), -1), .9, d / 2 - .5, 2.35 + .1 * i, .12)
        nx, ny = int(w / 1.7), int(d / 1.7)
        for i in range(nx):
            for j in range(ny):
                x, y = (i + .5) / nx * (w - 2) - (w - 2) / 2, (j + .5) / ny * (d - 2) - (d - 2) / 2
                flower(g, x + rnd.uniform(-.35, .35), y + rnd.uniform(-.35, .35), rnd.uniform(2.2, 3.5), tones[(i // 3 + j // 2) % len(tones)], i * 5 + j + seed, .66)
    return f


def pampas(n, seed, h0=6.5, r=2.6):
    """억새: 들바람을 보여 주는 키 큰 풀"""
    def f(g):
        rnd = random.Random(seed)
        for i in range(n):
            a, q = i * 137.5, r * math.sqrt((i + .5) / n)
            h, b = h0 * rnd.uniform(.7, 1.1), po(q, a)
            d = V((1.4, .5, 0)) * rnd.uniform(.5, 1.2) + po(.5, a)
            C.tube(g, "PamD", I4, [b + V((0, 0, -1.5)), b + d * .25 + V((0, 0, h * .5)), b + d + V((0, 0, h))], .1, .05, 4)
            C.leaf(g, "Pam", AT(*(b + d * .85 + V((0, 0, h - .8)))) @ RZ(math.atan2(d.y, d.x)) @ RY(-.7), 2.3, .62, .16, -.3, 4)
            for k in range(2):
                C.leaf(g, ("PamD", "Stem")[(i + k) % 2], AT(*b) @ RZ(a + k * 2.6) @ RY(-1.15), h * .62, .36, .03, -.34, 5)
    return f


def tuft(n, seed, h, r, tones):
    """낮은 풀 무더기: 네모난 잎이 바람 쪽으로 눕는다"""
    def f(g):
        rnd = random.Random(seed)
        for i in range(n):
            a, q = i * 137.5, r * math.sqrt((i + .5) / n)
            l, b = h * rnd.uniform(.65, 1.15), po(q, a)
            M = AT(b.x, b.y, -.4) @ RZ(rnd.uniform(-.5, .5)) @ RY(rnd.uniform(.05, .5)) @ RX(rnd.uniform(-.3, .3))
            C.loft(g, tones[i % len(tones)], M, [[V((x * w, y * .09, z)) + V((k, 0, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, z, k in ((.2, 0, 0), (.26, l * .5, l * .06), (.05, l, l * .24))])
    return f


def stubble(g):
    """꽃을 다 꺾어 간 자리: 대만 남았다"""
    rnd = random.Random(5)
    for k in range(24):
        a, q = k * 2.399, 4.6 * math.sqrt((k + .5) / 24)
        x, y, h = q * math.cos(a), q * math.sin(a), rnd.uniform(.7, 1.5)
        C.tube(g, "Stem", I4, [V((x, y, -.8)), V((x + .1, y, h))], .12, .11, 4)
        slab(g, "Cut", AT(x + .1, y, h - .04) @ RY(.4), .26, .26, .1, .02)
        if k % 2:
            C.leaf(g, "StemD", AT(x, y, 0) @ RZ(a) @ RY(-.6), 1.1, .3, .03, -.2, 4)


def rack(g):
    """꺾은 꽃을 거꾸로 매달아 말리는 시렁"""
    for x in (-7, 7):
        for y in (-1.6, 1.6):
            plank(g, "Post", (x, y, -1), (x, y * .35, 9.6), .6, .6, 3, (0, 1, 0), 0)
        slab(g, "PostD", AT(x, 0, 4.4), .5, 2.8, .5, .05)
    for z, y in ((9.2, 0), (5.2, -1.2), (5.2, 1.2)):
        slab(g, "PostL", AT(0, y, z), 16, .5, .5, .06)
    k = 0
    for z, y, n in ((9.2, 0, 9), (5.2, -1.2, 8), (5.2, 1.2, 8)):
        for i in range(n):
            x = -6.2 + 12.4 * i / (n - 1)
            m = ("FlPink", "FlWhite", "FlRed", "FlYel", "FlVio")[(i + k) % 5]
            C.tube(g, "Rp", I4, [V((x, y, z + .3)), V((x, y, z - .5))], .1, .1, 4)
            prism(g, "StemD", AT(x, y, z), .16, .5, -.4, -1.7, 5)
            for j in range(4):
                slab(g, m, AT(x, y, z - 2.0) @ RZ(j * 1.57 + i) @ AT(.34, 0, 0) @ RY(.5), .55, .62, .5, .14)
            k += 1


# ================================================================ 표지: 기와 얹은 문주에 역할 물건을 매단다
def sign(thing):
    def f(g):
        for x in (-5.4, 5.4):
            slab(g, "StA", AT(x, 0, -1), 2.4, 2.4, 2.2, .2)
            slab(g, "Post", AT(x, 0, 1.2), 1.2, 1.2, 14.4, .12)
            slab(g, "Teal", AT(x, 0, 13.4), 1.36, 1.36, 1.0, .06)
        slab(g, "PostD", AT(0, 0, 14.4), 14.4, 1.3, 1.1, .1)
        slab(g, "Post", AT(0, 0, 12.6), 10.6, .7, .7, .08)
        slab(g, "Pl", AT(0, 0, 15.5), 12.8, 2, .5, .05)
        for s in (-1, 1):                                                                    # 맞배 기와
            for i in range(9):
                slab(g, ("Tile", "TileD")[i % 2], AT(-7.2 + 1.8 * i, s * 1.6, 16.4) @ RX(-s * .5), 1.74, 3.8, .55, .1)
        slab(g, "TileD", AT(0, 0, 17.2), 16.4, 1, .9, .15)
        for x in (-8.2, 8.2):
            slab(g, "Tile", AT(x, 0, 17.2), .7, 1.4, 1.6, .15)
        for x in (-1.6, 1.6):
            C.tube(g, "Fe", I4, [V((x, 0, 12.8)), V((x * .8, 0, 10.6))], .13, .13, 5)
        thing(g, AT(0, 0, 7))
    return f


def t_store(g, M):
    """보따리"""
    Q.chunk(g, "Red", M @ AT(0, 0, -.4), 6.2, 5.2, 5, random.Random(4))
    for s in (-1, 1):
        slab(g, "Och", M @ AT(s * 1.5, 0, 2.6) @ RY(s * .7), 3, 1.4, .8, .2)
    slab(g, "Och", M @ AT(0, 0, 2), 1.6, 1.8, 1.5, .3)
    slab(g, "Och", M @ AT(0, 0, -.8), 6.4, 5.4, .9, .1)


def t_herb(g, M):
    """호리병"""
    lathe(g, "Och", M, [(.1, -3.6), (2.2, -3.2), (3, -1.6), (2.6, .1), (1.3, 1.1), (1.7, 2.1), (1.5, 3.1), (.7, 3.7), (.6, 4.2)], 10)
    lathe(g, "Red", M, [(1.45, .8), (1.6, 1.1), (1.45, 1.4)], 10)
    slab(g, "PostD", M @ AT(0, 0, 4), 1, 1, 1, .1)


def t_bank(g, M):
    """엽전"""
    M = M @ AT(0, 0, .3)
    n = 28
    for r0, r1, y in ((4.1, 3.2, .62), (3.3, 1.5, .4), (1.95, 1.25, .62)):
        ring = lambda r, yy: [V((r * math.cos(2 * PI * i / n), yy, r * math.sin(2 * PI * i / n))) if r > 2 else V((r * .9 * (1, 1, -1, -1)[(i * 4 // n + 0) % 4], yy, r * .9 * (1, -1, -1, 1)[(i * 4 // n) % 4])) for i in range(n)]      # noqa: E731
        for i in range(n):
            a, b = 2 * PI * i / n, 2 * PI * (i + 1) / n
            c = (r0 + r1) / 2
            if r1 > 2:
                slab(g, "Br", M @ RY(-(a + b) / 2) @ AT(c, 0, 0) @ AT(0, 0, -c * PI / n), r0 - r1, y * 2, 2 * c * PI / n + .06, .02)
    for s in (-1, 1):
        slab(g, "Br", M @ AT(s * 2.3, 0, -2.6), 2.1, .8, 5.2, .04)
        slab(g, "Br", M @ AT(0, 0, s * 2.3 - 1.05), 2.6, .8, 2.1, .04)
    for x, z, w, h in ((0, 2.3, .4, 1.6), (0, 2.6, 1.3, .3), (0, -2.4, 1.3, .3), (-2.3, 0, .3, 1.5), (2.3, 0, .3, 1.5), (2.3, .4, .9, .3)):
        slab(g, "Och", M @ AT(x, -.45, z - h / 2), w, .24, h, .03)


def t_smith(g, M):
    """모루와 망치"""
    slab(g, "Fe", M @ AT(0, 0, .2), 6.4, 2.6, 1.9, .2)
    prism(g, "Fe", M @ AT(-3, 0, 1.2) @ RY(-PI / 2), 1.2, .2, 0, 3, 8)
    slab(g, "Fe", M @ AT(0, 0, -1.6), 2.6, 1.9, 1.9, .2)
    slab(g, "Fe", M @ AT(0, 0, -2.8), 4.6, 2.5, 1.2, .2)
    slab(g, "Br", M @ AT(1.2, -1.6, 2.6) @ RY(.5), 2.6, 1.5, 1.4, .15)
    slab(g, "PostL", M @ AT(1.8, -1.6, 2.8) @ RY(.5) @ AT(0, 0, -4), .55, .55, 4.2, .06)


def t_inn(g, M):
    """술 초롱"""
    lathe(g, "Red", M, [(1.5, -3.2), (2.7, -2.4), (3.2, -.6), (3.2, .8), (2.6, 2.5), (1.5, 3.2)], 10)
    for z in (-3.6, 3.1):
        lathe(g, "PostD", M, [(1.7, z), (1.7, z + .5)], 10)
    for z in (-1.5, 1.4):
        lathe(g, "Och", M, [(3.02, z), (3.3, z + .14), (3.02, z + .3)], 10)
    slab(g, "Glow", M @ AT(0, -3.1, -1.0), 1.7, .3, 2.2, .1)
    for i in range(5):
        slab(g, "Och", M @ AT(-.6 + .3 * i, 0, -5.2 - .2 * (i % 2)), .2, .2, 1.8, .03)


def t_spine(g, M):
    """표본병: 마른 꽃가지가 든 유리병"""
    lathe(g, "Gls", M, [(2.4, -3), (2.7, -2.6), (2.7, 1.6), (1.7, 2.6), (1.7, 3)], 12)
    slab(g, "PostD", M @ AT(0, 0, 3), 3, 3, 1, .2)
    slab(g, "PostD", M @ AT(0, 0, -3.7), 5.6, 5.6, .8, .15)
    for k in range(5):                                                                         # 병 밖으로 살짝 솟은 마른 가지
        x, y, z = -1.4 + .7 * k, .8 * (k % 2) - .4, (.2, 1.4, .8, 1.6, .4)[k]
        C.tube(g, "BkA", I4, [M @ V((x * .3, y, -2.8)), M @ V((x * .8, y, z - .8)), M @ V((x, y, z))], .14, .1, 5)
        for i in range(5):
            slab(g, ("FlVio", "FlWhite")[k % 2], M @ AT(x, y, z) @ RZ(PI * 2 * i / 5) @ RX(-.3) @ AT(0, .5, 0), .55, .75, .16, .08)
    slab(g, "Paper", M @ AT(0, -2.75, -1.8), 2.4, .16, 1.6, .03)


def t_guild(g, M):
    """흰 꽃 한 송이"""
    M = M @ RX(PI / 2 - .12)
    for i in range(6):
        slab(g, "FlWhite", M @ RZ(PI * i / 3) @ RX(-.2) @ AT(0, 2.5, -.2), 2.5, 3.4, .5, .5)
    for i in range(6):
        slab(g, "Pl", M @ RZ(PI * (i + .5) / 3) @ RX(-.45) @ AT(0, 1.7, .3), 1.6, 2.2, .4, .3)
    prism(g, "FlCore", M, 1.2, .9, .2, 1.3, 8)


def lamp(g):
    """길가 석등(높이 9)"""
    slab(g, "StB", AT(0, 0, -1), 3, 3, 1.8, .25)
    slab(g, "StA", AT(0, 0, .8), 1.1, 1.1, 4, .15)
    slab(g, "StB", AT(0, 0, 4.8), 2.6, 2.6, .7, .2)
    for x in (-.85, .85):
        for y in (-.85, .85):
            slab(g, "StA", AT(x, y, 5.5), .45, .45, 1.7, .05)
    slab(g, "Glow", AT(0, 0, 5.6), 1.2, 1.2, 1.5, .1)
    C.loft(g, "StB", AT(0, 0, 7.2), [[V((a * r, b * r, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for r, z in ((1.9, 0), (2, .4), (1, 1.3), (.5, 1.5))])
    slab(g, "StA", AT(0, 0, 8.6), .7, .7, .8, .15)


def lattice(w, h):
    """창호 문 두 짝"""
    def f(g):
        for s in (-1, 1):
            x = s * w / 4
            slab(g, "Paper", AT(x, 0, .3), w / 2 - .3, .24, h - .6, .02)
            for q in (-1, 1):
                slab(g, "Post", AT(x + q * (w / 4 - .26), 0, 0), .5, .6, h, .05)
            for z, t in ((0, 1.8), (h - .6, .6), (h * .52, .4)):
                slab(g, "Post", AT(x, 0, z), w / 2 - .5, .56, t, .05)
            for i in range(1, 4):
                slab(g, "PostL", AT(x - w / 4 + .5 + (w / 2 - 1) * i / 4, 0, 1.8), .18, .42, h - 2.3, .02)
            for i in range(1, 7):
                slab(g, "PostL", AT(x, 0, 1.8 + (h - 2.4) * i / 7), w / 2 - .8, .4, .18, .02)
            slab(g, "Br", AT(s * .55, -.4, h * .46), .3, .25, .9, .05)
            slab(g, "Br", AT(s * .55, .4, h * .46), .3, .25, .9, .05)
    return f


def board(g):
    """저자 광장 알림판"""
    for x in (-5, 5):
        slab(g, "Post", AT(x, 0, -1), .9, .9, 10.4, .1)
    slab(g, "PostL", AT(0, .1, 2.6), 10, .5, 5.4, .06)
    for s in (-1, 1):
        for i in range(7):
            slab(g, ("Tile", "TileD")[i % 2], AT(-5.4 + 1.8 * i, s * 1.1, 9.4) @ RX(-s * .5), 1.74, 2.7, .45, .08)
    slab(g, "TileD", AT(0, 0, 9.9), 12.8, .8, .7, .12)
    for x, z, w, h, r in ((-3.4, 4.2, 2.2, 3, .03), (-.6, 3.6, 2.4, 3.6, -.03), (2.4, 4.6, 2.6, 2.4, .02), (3.4, 3, 1.6, 1.4, -.05)):
        slab(g, "Paper", AT(x, -.24, z) @ RY(r), w, .1, h, .02)


def vat(big):
    """표본병: 돌 받침 위 큰 유리병. 안에는 마른 꽃가지. big = 앞이 깨지고 텅 빈 가장 큰 병"""
    def f(g):
        r, h = (6.4, 17) if big else (2.7, 7.4)
        k = r / 2.7
        prism(g, "StB", I4, r * 1.45, r * 1.4, -1, .8, 8)
        prism(g, "StA", I4, r * 1.25, r * 1.2, .8, 1.5 * k ** .4, 8)
        z = 1.5 * k ** .4
        n = 14
        for i in range(n):
            a = 2 * PI * (i + .5) / n
            if big and i in (9, 10, 11):                                                               # 앞(-y)쪽이 깨졌다
                for j, (x, l) in enumerate(((-.3, 3.2 + i % 2 * 1.6), (.35, 2.1 + (i * 5) % 3))):
                    slab(g, "Gls", RZ(a) @ AT(r, x * r * .42, z), .22, r * .26, l, .03)
                continue
            slab(g, "Gls", RZ(a) @ AT(r, 0, z), .22, 2 * r * math.tan(PI / n) + .04, h, .02)
        for q in (z, z + h * .5, z + h - .5):
            for i in range(n):
                a = 2 * PI * (i + .5) / n
                if not (big and i in (9, 10, 11) and q == z + h * .5):
                    slab(g, "Fe", RZ(a) @ AT(r + .16, 0, q), .26, 2 * (r + .3) * math.tan(PI / n) + .04, .5 * k ** .3, .04)
        prism(g, "PostD", I4, r * 1.12, r * 1.08, z + h, z + h + .9 * k ** .5, 8)
        prism(g, "Post", I4, r * .5, r * .42, z + h + .9 * k ** .5, z + h + 1.7 * k ** .5, 8)
        if not big:
            for i, (x, y, t) in enumerate(((-.9, .3, 4.6), (.5, -.6, 5.6), (.9, .8, 3.8), (-.2, -.9, 3.2))):
                C.tube(g, "BkA", I4, [V((x * .3, y * .3, z)), V((x * .7, y * .7, z + t * .6)), V((x, y, z + t))], .14, .08, 5)
                for j in range(5):
                    pet(g, ("FlWhite", "FlVio")[i % 2], AT(x, y, z + t) @ RZ(2 * PI * j / 5) @ RX(-.4) @ AT(0, .45, 0), .5, .7, .14)
    return f


def jar_shelf(g):
    """표본 선반(폭 9, 높이 9): 유리병마다 마른 꽃·뿌리·씨앗. 뼈는 없다"""
    for x in (-4.3, 0, 4.3):
        for y in (-.8, .8):
            slab(g, "PostD", AT(x, y, 0), .45, .45, 9.2, .05)
    for i, z in enumerate((.4, 3.3, 6.2, 8.9)):
        slab(g, "Post", AT(0, 0, z), 9.2, 2.1, .3, .04)
        slab(g, "PostD", AT(0, 1.0, z), 9.2, .16, (2.9, 2.9, 2.7, .3)[i], .02)
        if i == 3:
            continue
        for j, x in enumerate((-3.4, -2.1, -.9, .9, 2.2, 3.4)):
            if (i * 6 + j) in (4, 11, 15):                                                              # 빠진 병 자리
                continue
            r, h = (.5, 1.5) if (i + j) % 3 else (.56, 1.9)
            M = AT(x, -.1, z + .3)
            lathe(g, "Gls", M, [(r, 0), (r, h), (r * .6, h + .2)], 7)
            lathe(g, "PostD", M, [(r * .66, h + .16), (r * .66, h + .42)], 7)
            slab(g, "Paper", M @ AT(0, -r - .02, .3), .5, .06, .45, .01)
            k = (i * 5 + j * 3) % 4
            if k < 2:
                C.tube(g, "BkA", M, [V((0, 0, .05)), V((.08, 0, h * .7))], .06, .05, 4)
                for t in range(5):
                    pet(g, ("FlVio", "FlWhite", "FlPink")[(i + j) % 3], M @ AT(.08, 0, h * .7) @ RZ(2 * PI * t / 5) @ RX(-.5) @ AT(0, .17, 0), .2, .27, .08)
            elif k == 2:
                for t in range(4):
                    C.tube(g, "Och", M, [V((0, 0, h * .8)), V((.12 * math.cos(t * 1.6), .12 * math.sin(t * 1.6), h * .4)), V((.28 * math.cos(t * 1.6 + .5), .28 * math.sin(t * 1.6 + .5), .1))], .08, .03, 4)
            else:
                prism(g, ("FlRed", "FlYel")[(i + j) % 2], M, r * .82, r * .8, .05, h * .45, 7)


def cage(broken):
    """짐승 우리: 나무 틀에 쇠살, 앞문이 열려 있다. broken = 앞 쇠살이 안에서 밀려 휘었다"""
    def f(g):
        w = 5.0
        slab(g, "PostD", AT(0, 0, -.3), 2 * w + .8, 2 * w + .8, .8, .08)
        for x in (-w, w):
            for y in (-w, w):
                slab(g, "Post", AT(x, y, .3), 1, 1, 8.6, .08)
        for z in (4.4, 8.2):
            for s in (-w, w):
                slab(g, "Post", AT(s, 0, z), .7, 2 * w - .9, .7, .05)
                if s > 0 or z > 5:
                    slab(g, "Post", AT(0, s, z), 2 * w - .9, .7, .7, .05)
        for i in range(8):
            u = -w + 1.1 + 1.12 * i
            for M, m in ((AT(u, w, .4), 0), (AT(-w, u, .4), 0), (AT(w, u, .4), 0), (AT(u, -w, .4), 1)):
                if m and not broken and i > 3:                                                      # 문이 열린 자리
                    continue
                pts = [M @ V((0, 0, 0)), M @ V((0, 0, 4)), M @ V((0, 0, 8.4))]
                if m and broken:
                    b = 3.4 * math.sin(PI * (i + .5) / 8)
                    pts = [M @ V((0, 0, 0)), M @ V(((i - 3.5) * .5, -b, 3.4)), M @ V(((i - 3.5) * .2, -b * .3, 6.4)), M @ V((0, 0, 8.4))]
                    if i in (3, 4):
                        pts = pts[:2]
                C.tube(g, "Fe", I4, pts, .15, .15, 5)
        for i in range(8):
            slab(g, "Fe", AT(-w + 1.1 + 1.12 * i, 0, 8.9), .26, 2 * w, .22, .02)
        if not broken:                                                                                # 밖으로 젖힌 문
            D = AT(w - .5, -w, .5) @ RZ(-1.9)
            for z in (0, 3.6, 7.2):
                slab(g, "PostD", D @ AT(-2.2, 0, z), 4.4, .4, .5, .04)
            for i in range(5):
                C.tube(g, "Fe", D, [V((-.3 - .95 * i, 0, .2)), V((-.3 - .95 * i, 0, 7.4))], .14, .14, 5)
    return f


KIT = dict(Blossom=blossom, Bloom_A=bloom("p", 1), Bloom_B=bloom("p", 4), Bloom_C=bloom("w", 7), Flower_A=patch(("FlPink", "FlWhite", "FlPink"), 1), Flower_B=patch(("FlYel", "FlWhite"), 2), Flower_C=patch(("FlVio", "FlPink", "FlVio"), 3), Flower_D=patch(("FlRed", "FlYel"), 4),
           Flower_W=patch(("FlWhite",), 5, 9, 4.2, (.9, 1.7), 14), Bed_A=bed(("FlPink", "FlWhite"), 1), Bed_B=bed(("FlYel", "FlRed"), 2), Bed_C=bed(("FlVio", "FlWhite"), 3), Pampas_A=pampas(15, 1), Pampas_B=pampas(10, 2, 5, 2), Stubble=stubble, Tuft_A=tuft(46, 1, 2.4, 4.6, ("Stem", "StemD", "Cut")), Tuft_B=tuft(34, 2, 3.4, 3.4, ("StemD", "Stem", "PamD")), Tuft_C=tuft(60, 3, 1.7, 6.4, ("Stem", "Cut", "StemD", "Stem")), Rack=rack,
           Sign_Store=sign(t_store), Sign_Herb=sign(t_herb), Sign_Bank=sign(t_bank), Sign_Smith=sign(t_smith), Sign_Inn=sign(t_inn), Sign_Spine=sign(t_spine), Sign_Guild=sign(t_guild), Stone_Lamp=lamp, Lattice_S=lattice(6.7, 8.4), Lattice_M=lattice(5.9, 11.8), Lattice_L=lattice(6.8, 13.8), Board=board, Vat=vat(0), Vat_Big=vat(1), Jar_Shelf=jar_shelf, Cage=cage(0), Cage_Broken=cage(1))
PREFIX = {"V%02d" % (i + 1): "V_" + n for i, n in enumerate(KIT)}

if __name__ == "__main__":
    A.ship(KIT, PREFIX, "GreenKit")
