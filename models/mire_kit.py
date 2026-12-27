# -*- coding: utf-8 -*-
"""mire_kit.py — 늪지대 지하 「수렁」 물건. (2026-12-27 사용자: "지하쪽 오브젝트들 퀄리티 좀 올리고")

  blender -b -P models/mire_kit.py              → MireKit.fbx(9MB 넘으면 _1, _2 …) · MireKit.json
  blender -b -P models/mire_kit.py -- 이름 …     → 그 틀만 지어 검사(파일은 안 씀)
  blender -b -P models/mire_kit.py -- sheet [이름 …] → models/render/mire_kit.png
그다음 python tools/import_fbx.py models/MireKit*.fbx → python tools/kalodor_kit.py MireKit. 놓는 표 = tools/mire_deep.py 의 mesh(…).
약속은 canyon_kit.py 와 같다: 앞 = -y, 블렌더 (x, y, z) = 로블록스 (-x, z, y). 틀 이름 Y_이름. 빛은 mire_deep 이 단다. 사람·짐승 모양, 뼈는 두지 않는다."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector  # noqa: E402

import canyon_kit as Z  # noqa: E402
import kalodor_relics as C  # noqa: E402
import kalodor_street as K  # noqa: E402
import kalodor_wares as W  # noqa: E402
import roman_lib as R  # noqa: E402
from kalodor_furn import ball, bx, lathe  # noqa: E402
from kalodor_relics import RX, RY, RZ, T as AT  # noqa: E402
from kalodor_street import board, frag, lash, limb, plank, ribbon  # noqa: E402

PI, V, I4 = math.pi, Vector, Matrix()
R.PALETTE.update({"MireWood": "#685C4E", "MireDark": "#4A4038", "MirePale": "#8E8470", "MireRoof": "#465250", "MireRoofDark": "#363E3E", "Moss": "#566244", "Pane": "#E8B268", "Linen": "#B2AA96", "LinenDark": "#8A8272", "ClothGreen": "#4E6854", "ClothRust": "#7A4A38",
                  "Bark": "#5E4E3E", "BarkDark": "#463A30", "BarkPale": "#7A6852", "Cap": "#5C968C", "CapPale": "#A8C8B4", "Gill": "#8EE2C4", "StarRock": "#D6B468", "StarPale": "#FFECB0", "StarDeep": "#96703C", "Soot": "#221F28", "MireStone": "#5A5460", "MireStoneDark": "#433E4A", "Paper": "#BEB294", "MireRope": "#8A7A5C", "RustIron": "#5E4638", "MireIron": "#5C5A5E", "Candle": "#CBBD9F"})
WOODS = ("MireWood", "MireDark", "MireWood", "MirePale")


def up(g, m, x, y, z0, z1, w, t, seed=0, grain=1):
    """선 널(앞이 -y)"""
    plank(g, m, (x, y, z0), (x, y, z1), w, t, seed, (0, -1, 0), grain)


def across(g, m, x0, x1, y, z, w, t, seed=0, dz=0.0, grain=1):
    """누운 널(앞이 -y): w = 높이, t = 두께"""
    plank(g, m, (x0, y, z - dz), (x1, y, z + dz), w, t, seed, (0, -1, 0), grain)


def nail(g, x, y, z, r=.09):
    ball(g, "RustIron", x, y, z, r, r * .6, 6)


def moss(g, x, y, z, w, d, h=.3, seed=0):
    """이끼 더께: 가장자리가 비뚤고 낮은 더미"""
    rings = []
    for q, u in ((1, 0), (.9, .5), (.6, .9), (.24, 1)):
        rings.append([V((x + math.cos(a) * w / 2 * q * (1 + .2 * math.sin(a * 3 + seed)), y + math.sin(a) * d / 2 * q * (1 + .18 * math.sin(a * 2 - seed)), z + h * u)) for a in (2 * PI * k / 14 for k in range(14))])
    C.loft(g, "Moss", I4, rings)


def shingles(g, x0, x1, p, q, n, w=1.5, seed=0, lift=.16):
    """너와 지붕: 처마 p=(y, z) 에서 마루 q 까지 n 줄. 한 장씩 어긋나고 두어 장은 빠졌다"""
    rnd = random.Random(seed + 5)
    a = math.atan2(q[1] - p[1], q[0] - p[0])
    L = math.hypot(q[1] - p[1], q[0] - p[0]) / n
    for i in range(n):
        x = x0 - rnd.uniform(0, .5)
        while x < x1:
            ww = w * rnd.uniform(.75, 1.2)
            if rnd.random() > .035:
                y, z = p[0] + (q[0] - p[0]) * (i + .62) / n, p[1] + (q[1] - p[1]) * (i + .62) / n
                m = AT(x + ww / 2, y, z + lift) @ RX(a - .09) @ RZ(rnd.uniform(-.03, .03))
                b = bmcube(ww - .07, L * 1.45, .16 + rnd.uniform(0, .08))
                g["MireRoof" if rnd.random() > .36 else "MireRoofDark"].add_mesh([m @ v for v in b[0]], b[1])
            x += ww


def bmcube(w, d, h):
    """아래 끝이 닳은 판"""
    x, y, z = w / 2, d / 2, h / 2
    c = min(.1, w * .12)
    ring = [(-x + c, -y), (x - c, -y), (x, -y + c * 1.6), (x, y), (-x, y), (-x, -y + c * 1.6)]
    vs = [V((a, b, -z)) for a, b in ring] + [V((a, b, z)) for a, b in ring]
    n = len(ring)
    return vs, [tuple(reversed(range(n))), tuple(range(n, 2 * n)), *((i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n))]


# ================================================================ 똑같은 집
def face(g):
    """집 앞면: 폭 17, 처마 14. 판자·못·돌쩌귀·창살·너와까지. 원점 = 벽 면 가운데 땅"""
    bx(g, "Soot", 0, -.6, -4, 17, 1.6, 17.6, 0)
    ws = (1.7, 1.3, 1.9, 1.5, 1.2, 1.8, 1.4, 1.6, 1.3, 1.9, 1.4)
    x = -8.5
    for i, w in enumerate(ws):                                                                       # 세로 널: 문·창 자리는 끊는다
        c = x + w / 2
        spans = [(-4, 13.5)]
        if 5.2 > c > -1.2:
            spans = [(9.4, 13.5)]
        elif -2.5 > c > -7.6:
            spans = [(-4, 3.7), (8.6, 13.5)]
        for a, b in spans:
            up(g, WOODS[(i * 3) % 4], c, -1.65 - i % 3 * .07, a, b - i % 2 * .1, w - .1, .42, i, 2)
            for z in (a + .6 if a > -3 else .9, b - .5):
                nail(g, c - w * .24, -1.9 - i % 3 * .07, z)
                nail(g, c + w * .24, -1.9 - i % 3 * .07, z)
        if i % 3 == 1:
            up(g, "MireDark", x, -1.98, spans[-1][0], 13.2, .42, .24, i + 20)
        x += w
    for s in (-1, 1):
        plank(g, "MireDark", (s * 8.5, -1.9, -4), (s * 8.5, -1.9, 14.4), 1.15, 1.15, 3 + s, (0, -1, 0), 3)
        frag(g, "MireStoneDark", AT(s * 8.5, -1.9, -.6), 2.1, 2.0, 1.2, 4 + s, 4)
    across(g, "MireDark", -9.6, 9.6, -2.05, 13.8, 1.05, 1.1, 6, .04, 3)
    across(g, "MireWood", -8.2, 8.2, -2.0, -.05, .8, .6, 7)
    # 문: 널 넷, 띠쇠 돌쩌귀, 고리, 못 열게 박은 널 둘
    for i, a in enumerate((-.62, .56, 1.74, 2.92)):
        up(g, ("MireDark", "MireWood", "MireDark", "MireWood")[i], a + .84, -1.92, .5, 8.7 - i % 2 * .08, 1.12, .4, 30 + i, 2)
    for a in (-1.0, 5.0):
        up(g, "MirePale", a, -2.2, .3, 9.3, .72, .7, 40 + int(a), 2)
    across(g, "MirePale", -1.6, 5.6, -2.25, 9.35, .85, .8, 42, .03, 2)
    for z in (2.0, 7.0):
        ribbon(g, "RustIron", AT(4.6, -2.14, z) @ RX(PI / 2), [(0, 0), (-1.2, .02), (-2.4, 0)], [.2, .15, .05], .1)
        for k in range(3):
            nail(g, 4.3 - k * .8, -2.22, z, .1)
    W.torus(g, "RustIron", AT(.4, -2.24, 4.5) @ RX(PI / 2), .34, .06, 16, 6)
    lathe(g, "RustIron", .4, -2.2, 4.76, [(.2, 0), (.22, .05), (.1, .1)], 10)
    for s, z, x0, x1 in ((.75, 3.3, -1.9, 5.7), (-.62, 6.2, -1.7, 5.9)):
        across(g, "MirePale", x0, x1, -2.5 - (z > 5) * .2, z, .95, .26, int(z), s, 3)
        for a, b in ((x0 + .5, -s * .86), (x1 - .5, s * .86)):
            nail(g, a, -2.68 - (z > 5) * .2, z + b, .13)
            nail(g, a + .3, -2.68 - (z > 5) * .2, z + b - .22, .11)
    for i, (w, z) in enumerate(((7.2, -.1), (6.2, .34))):
        plank(g, WOODS[i], (2 - w / 2, -2.9 + i * .3, z), (2 + w / 2, -2.9 + i * .3, z), 1.7 - i * .4, .34, 50 + i, (0, 0, 1), 2)
    # 창: 두 겹 틀, 십자 살, 덧문 한 짝은 돌쩌귀 하나에 매달렸다. 창턱의 촛대
    bx(g, "Pane", -5, -1.7, 4.1, 3.9, .14, 4.1, 0)
    for a in (-7.25, -2.75):
        up(g, "MirePale", a, -2.12, 3.5, 8.8, .55, .6, 60 + int(a))
    for z in (3.75, 8.55):
        across(g, "MirePale", -7.7, -2.3, -2.16, z, .58, .66, 62 + int(z))
    up(g, "MireDark", -5, -1.9, 4, 8.3, .26, .24, 64)
    across(g, "MireDark", -7, -3, -1.9, 6.1, .26, .24, 65)
    plank(g, "MireWood", (-7.9, -2.6, 3.4), (-2.1, -2.6, 3.4), 1.1, .24, 66, (0, 0, 1))
    for M, s in ((AT(-7.5, -2.5, 6.15) @ RZ(.35), -1), (AT(-2.5, -2.5, 6.0) @ RZ(-.5) @ RY(.16), 1)):
        for k in range(3):
            q = M @ V((s * (.4 + k * .62), 0, 0))
            board(g, WOODS[k], M @ AT(s * (.4 + k * .62), 0, 0) @ RY(PI / 2) @ RX(PI / 2), 4.5, .58, .2, 70 + k)
        for z in (-1.4, 1.4):
            board(g, "MireDark", M @ AT(s * 1.0, -.16, z) @ RX(PI / 2), 1.8, .36, .14, 74)
    lathe(g, "Candle", -3.4, -2.7, 3.52, [(.24, 0), (.22, .3), (.19, .62), (.05, .66)], 10)
    lathe(g, "RustIron", -3.4, -2.7, 3.5, [(.4, 0), (.42, .06), (.24, .09)], 12)
    # 처마: 서까래 끝, 너와 다섯 줄, 마루 널, 이끼
    for i in range(8):
        a = -8.4 + i * 2.4
        plank(g, "MireDark", (a, -5.6, 12.9), (a, -.6, 15.6), .5, .55, 80 + i, (0, 0, 1))
    plank(g, "MireDark", (-10.4, -5.3, 13.15), (10.4, -5.3, 13.15), .5, .5, 90, (0, 0, 1), 2)
    shingles(g, -10.4, 10.4, (-5.9, 12.85), (-.3, 16.0), 5, 1.4, 2)
    for s in (-1, 1):
        plank(g, "MireDark", (-10.6, -.1 + s * .5, 16.2 - .16), (10.6, -.1 + s * .5, 16.2 - .16), 1.3, .3, 92 + s, (0, s * .8, .7), 2)
    for x, y, z, w, d, k in ((-6.6, -3.4, 14.5, 3.4, 2, 1), (3.2, -4.6, 13.8, 2.4, 1.5, 2), (7.4, -2, 15.3, 2.2, 1.7, 3), (-1.6, -.4, 16.35, 2.8, 1, 4)):
        moss(g, x, y, z, w, d, .32, k)
    # 문 옆 초롱 걸이
    C.tube(g, "RustIron", I4, C.curve([(6.6, -1.8, 9.2), (6.6, -3.0, 9.7), (6.6, -3.7, 9.2)], 5), .09, .07, 7)
    lamp(g, 6.6, -3.7, 6.9, .62)


def lamp(g, x, y, z, s=1.0):
    """나무 초롱: 네 기둥, 종이 창, 너와 지붕. z = 밑, 높이 3.4s"""
    bx(g, "MireDark", x, y, z, 2.0 * s, 2.0 * s, .26 * s, .05 * s)
    bx(g, "Pane", x, y, z + .3 * s, 1.36 * s, 1.36 * s, 1.9 * s, .02)
    for a in (-1, 1):
        for b in (-1, 1):
            bx(g, "MireDark", x + a * .82 * s, y + b * .82 * s, z + .2 * s, .22 * s, .22 * s, 2.1 * s, .03 * s)
        for k in (.85, 1.5):
            bx(g, "MireWood", x, y + a * .8 * s, z + k * s, 1.6 * s, .09 * s, .09 * s, 0)
            bx(g, "MireWood", x + a * .8 * s, y, z + k * s, .09 * s, 1.6 * s, .09 * s, 0)
        bx(g, "MireWood", x, y + a * .8 * s, z + .3 * s, .09 * s, .09 * s, 1.9 * s, 0)
        bx(g, "MireWood", x + a * .8 * s, y, z + .3 * s, .09 * s, .09 * s, 1.9 * s, 0)
    for k, (w, h) in enumerate(((1.32, 2.26), (1.0, 2.52), (.62, 2.78))):
        K.fr(g, ("MireRoof", "MireRoofDark", "MireRoof")[k], x, y, z + h * s, w * 2 * s, w * 2 * s, .3 * s, w * 1.66 * s, w * 1.66 * s)
    W.torus(g, "RustIron", AT(x, y, z + 3.24 * s) @ RX(PI / 2), .2 * s, .05 * s, 12, 5)


def lantern(g):
    lamp(g, 0, 0, -1.25, 1.0)


def body(g):
    """섬 위의 집 몸통(앞면 뒤): 세 벽과 우진각 너와 지붕. 원점은 앞면과 같다"""
    bx(g, "Soot", 0, 7, -5, 16.2, 12, 18.6, 0)
    for s in (-1, 1):
        y = .8
        for i, w in enumerate((1.6, 1.3, 1.8, 1.5, 1.2, 1.7, 1.4, 1.5)):
            plank(g, WOODS[(i + s) % 4], (s * 8.3, y + w / 2, -5), (s * 8.3, y + w / 2, 13.4 - i % 2 * .12), w - .08, .4, 7 * i + s, (s, 0, 0), 2)
            y += w
        plank(g, "MireDark", (s * 8.5, 13.0, -5), (s * 8.5, 13.0, 14), 1.1, 1.1, 5, (0, 1, 0), 2)
        plank(g, "MireDark", (s * 8.6, -.4, 13.9), (s * 8.6, 13.6, 13.9), .9, .9, 6, (0, 0, 1), 2)
    x = -8.4
    for i, w in enumerate((1.7, 1.4, 1.9, 1.3, 1.6, 1.8, 1.3, 1.7, 1.5, 1.4, 1.4)):
        plank(g, WOODS[(i * 3 + 1) % 4], (x + w / 2, 13.1, -5), (x + w / 2, 13.1, 13.5 - i % 3 * .1), w - .08, .4, i + 40, (0, 1, 0), 2)
        x += w
    shingles(g, -9.8, 9.8, (15.6, 13.1), (6.4, 19.2), 7, 1.5, 11)
    shingles(g, -9.8, 9.8, (-1.0, 15.6), (6.2, 19.2), 5, 1.5, 12)
    for s in (-1, 1):                                                                               # 박공 널
        for i in range(8):
            y = .4 + i * 1.7
            h = min(19.0 - abs(y + .8 - 6.3) * .62, 18.9)
            plank(g, WOODS[i % 4], (s * 8.7, y + .8, 13.6), (s * 8.7, y + .8, h), 1.6, .36, i + 60, (s, 0, 0))
    for s in (-1, 1):
        plank(g, "MireDark", (-10.2, 6.3 + s * .55, 19.35), (10.2, 6.3 + s * .55, 19.35), 1.3, .3, 9 + s, (0, s * .8, .7), 2)
    for x, y, z, w, d, k in ((5, 11, 16.4, 4, 2.6, 5), (-5.4, 9, 17.7, 3, 2, 6), (-7, 3, 17.9, 2.6, 1.8, 7)):
        moss(g, x, y, z, w, d, .36, k)


def door(tone, seed, gap=False):
    """문짝 하나 4.7 × 8.6: 널·가로대·버팀·돌쩌귀·고리. 원점 = 가운데"""
    def f(g):
        for i, x in enumerate((-1.77, -.6, .58, 1.76)):
            if gap and i == 2:
                up(g, tone[i], x, 0, -4.3, -1.2, 1.12, .44, seed + i, 2)
                up(g, tone[i], x, 0, 1.6, 4.2, 1.12, .44, seed + i + 9, 2)
            else:
                up(g, tone[i], x, 0, -4.3, 4.3 - i % 2 * .12, 1.12, .44, seed + i, 3)
        for y in (-.34, .34):
            for z in (-3.0, 2.7):
                across(g, "MirePale", -2.3, 2.3, y, z, .72, .26, seed + int(z) + 20)
            plank(g, "MirePale", (-2.0, y, -2.7), (2.0, y, 2.4), .62, .22, seed + 23, (0, -1, 0))
        for z in (-3.0, 2.7):
            ribbon(g, "RustIron", AT(2.2, -.5, z) @ RX(PI / 2), [(0, 0), (-1.2, .03), (-2.6, 0)], [.22, .16, .05], .1)
            for k in range(4):
                nail(g, 1.9 - k * 1.15, -.54, z, .11)
        W.torus(g, "RustIron", AT(-1.7, -.44, -.2) @ RX(PI / 2), .36, .07, 16, 6)
        lathe(g, "RustIron", -1.7, -.36, .1, [(.24, 0), (.26, .06), (.1, .12)], 10)
        moss(g, .4 * (seed % 3 - 1), -.3, -4.35, 2.6, .5, .5, seed)
    return f


# ================================================================ 탈것·짐
def boat(g):
    """거룻배(길이 22): 겹쳐 댄 뱃전 널 넷, 늑재, 앉을널, 터진 옆구리, 노. 원점 = 배 밑 가운데"""
    n = 22
    half = lambda v: 3.0 * (1 - abs(v) ** 2.6) ** .7 + .12  # noqa: E731                               v = -1..1(이물..고물)
    keel = lambda v: 1.5 * abs(v) ** 3  # noqa: E731
    for s in (-1, 1):
        for i in range(4):
            a, b = i / 4, (i + 1.18) / 4

            def f(u, w, s=s, i=i, a=a, b=b):
                v = -1 + 2 * u
                t = a + (b - a) * w
                o = half(v) * (.52 + .62 * t ** .7) + .07 * i
                return V((s * o, v * 11 * (1 + .03 * t), keel(v) + .1 + 3.3 * t * (1 + .24 * abs(v) ** 3)))
            if s > 0 and i in (1, 2):                                                                 # 터진 자리
                W.sheet(g, WOODS[i], lambda u, w, f=f: f(u * .56, w), 14, 2, .2)
                W.sheet(g, WOODS[i], lambda u, w, f=f, i=i: f(.7 + .03 * i + u * (.3 - .03 * i), w), 8, 2, .2)
            else:
                W.sheet(g, WOODS[(i + (s > 0)) % 4], f, n, 2, .2)
        W.sheet(g, "MireDark", lambda u, w, s=s: V((s * (half(2 * u - 1) * 1.14 + .3 + .28 * (w - .5)), (2 * u - 1) * 11.4, keel(2 * u - 1) + 3.5 + .8 * abs(2 * u - 1) ** 3)), n, 1, .26)
    for i, x in enumerate((-1.2, 0, 1.2)):
        W.sheet(g, WOODS[i], lambda u, w, x=x: V((x * half(1.76 * u - .88) / 3 + (w - .5) * 1.12 * half(1.76 * u - .88) / 3, (1.76 * u - .88) * 11, keel(1.76 * u - .88) + .12)), 14, 1, .22)
    for k in range(7):                                                                              # 늑재
        v = -.72 + k * .24
        P = [(s * half(v) * (.5 + .6 * t ** .7) * .97, v * 11, keel(v) + .22 + 3.2 * t) for s, t in ((-1, 1), (-1, .55), (-1, .15), (-1, 0), (1, 0), (1, .15), (1, .55), (1, 1))]
        C.tube(g, "MireDark", I4, C.curve(P, 2), .17, .17, 6)
    for y, w in ((-5.2, 4.6), (.4, 6.0), (5.4, 4.4)):
        plank(g, "MirePale", (-w / 2, y, 2.5), (w / 2, y, 2.5), 1.5, .26, int(y) + 9, (0, 0, 1), 3)
    for s in (-1, 1):
        plank(g, "MireDark", (0, s * 11.0, .9), (0, s * 11.7, 5.2), .6, .8, 5 + s, (1, 0, 0), 2)
        ball(g, "MireDark", 0, s * 11.75, 5.3, .44, .5, 10)
    for x, y, a in ((1.2, -1, .3), (-1.0, 1.4, -.14)):                                               # 노 둘
        M = AT(x, y, 3.0) @ RZ(a) @ RX(.05)
        C.tube(g, "MirePale", M, [(0, -6.6, 0), (0, 4.4, .1)], .16, .15, 8)
        board(g, "MirePale", M @ AT(0, 5.7, .1) @ RZ(PI / 2), 3.0, .95, .14, 3)
    for k in range(4):
        W.torus(g, "MireRope", AT(0, -8.4, 1.35 + k * .16) @ RX(.05 * k), .95 - .07 * k, .1, 22, 6)
    C.tube(g, "MireRope", I4, C.curve([(.9, -8.4, 1.6), (1.4, -9.6, 2.6), (.3, -11.4, 4.9), (.5, -12.4, 3.2), (.2, -12.8, .6)], 5), .09, .09, 6)
    moss(g, -.7, 3.4, .22, 2.0, 3, .3, 2)


def crate(g):
    """짐궤 4 × 4 × 3.4: 틀에 널을 끼우고 뚜껑이 비뚤게 얹혔다"""
    bx(g, "Soot", 0, 0, .2, 3.5, 3.5, 2.8, 0)
    for s in (-1, 1):
        for i in range(3):
            across(g, WOODS[i], -1.9, 1.9, s * 1.78, .7 + i * .98, .9, .22, i + 3 * s)
            plank(g, WOODS[(i + 1) % 4], (s * 1.78, -1.9, .7 + i * .98), (s * 1.78, 1.9, .7 + i * .98), .9, .22, i + 7 * s, (1, 0, 0))
        for b in (-1, 1):
            up(g, "MireDark", s * 1.78, b * 1.92, 0, 3.3, .56, .24, s + b)
            plank(g, "MireDark", (s * 1.95, b * 1.72, 0), (s * 1.95, b * 1.72, 3.3), .5, .22, s + 2 * b, (s, 0, 0))
            for z in (.7, 2.66):
                nail(g, s * 1.78, b * 2.06, z, .1)
        W.torus(g, "MireRope", AT(s * 2.05, 0, 2.1) @ RZ(PI / 2) @ RX(PI / 2), .62, .1, 16, 6, PI, 2 * PI)
    M = AT(.16, -.1, 3.42) @ RZ(.09)
    for i in range(4):
        board(g, WOODS[(i + 2) % 4], M @ AT(0, -1.56 + i * 1.04, .05 * (i % 2)), 4.3, .98, .24, 30 + i, 3)
    for x in (-1.4, 1.4):
        board(g, "MireDark", M @ AT(x, 0, .26) @ RZ(PI / 2), 4.0, .5, .2, 36)


def cargo(g):
    """줄 맞춰 쌓은 짐: 궤 둘 · 통 · 자루 · 그물 뭉치. 폭 11"""
    for M in (AT(-3.2, .2, 0) @ RZ(.05), AT(-2.9, .1, 3.75) @ RZ(-.2) @ Matrix.Scale(.8, 4)):
        t = R.G("q")
        crate(t)
        for k in R.PALETTE:
            if len(t[k].bm.verts):
                t[k].bm.verts.index_update()
                g[k].add_mesh([M @ v.co for v in t[k].bm.verts], [[v.index for v in f.verts] for f in t[k].bm.faces])
    barrel(g, 1.2, .8, 0, 1.0)
    for x, y, r, h, a in ((3.9, .9, 1.3, 2.5, .1), (3.0, -1.2, 1.0, 1.8, -.2)):
        W.turn(g, "LinenDark", AT(x, y, 0) @ RX(a) @ RY(a * .6), [(r * .8, 0), (r, h * .12), (r * 1.04, h * .45), (r * .84, h * .72), (r * .34, h * .86), (r * .3, h * .9), (r * .52, h), (r * .42, h * 1.02), (.05, h * .95)], 18)
        W.torus(g, "MireRope", AT(x, y, 0) @ RX(a) @ RY(a * .6) @ AT(0, 0, h * .88), r * .34, .08, 14, 5)
    for k in range(9):                                                                              # 그물 뭉치
        W.torus(g, "MireRope", AT(5.6 + .22 * math.sin(k * 2.2), -.8 + .2 * math.cos(k * 1.7), .3 + .11 * k) @ RX(.12 * math.sin(k)) @ RY(.12 * math.cos(k * 1.4)), .95 - .035 * k, .1, 22, 6)
    for a in range(5):
        lathe(g, "MirePale", 5.6 + 1.05 * math.cos(a * 1.3), -.8 + 1.05 * math.sin(a * 1.3), .02, [(.16, 0), (.26, .16), (.26, .36), (.14, .5)], 10)


def barrel(g, x, y, z, s=1.0):
    prof = [(1.02, 0), (1.1, .1), (1.3, .9), (1.36, 1.6), (1.3, 2.3), (1.1, 3.1), (1.02, 3.2)]
    for k in range(14):                                                                             # 통널
        a, w = 2 * PI * k / 14, 2 * PI / 14 * .47
        rings = [[V((x + r * q * s * math.cos(a + e), y + r * q * s * math.sin(a + e), z + h * s)) for q, e in ((1, -w), (1.015, 0), (1, w), (.86, w), (.86, -w))] for r, h in prof]
        C.loft(g, WOODS[k * 3 % 4], I4, rings)
    lathe(g, "MireDark", x, y, z + 2.9 * s, [(1.0 * s, 0), (1.0 * s, .1 * s)], 20)
    for h, r in ((.35, 1.2), (1.0, 1.35), (2.2, 1.35), (2.85, 1.2)):
        lathe(g, "RustIron", x, y, z + (h - .1) * s, [(r * s, 0), (r * 1.025 * s, .03 * s), (r * 1.025 * s, .17 * s), (r * s, .2 * s)], 24)


# ================================================================ 버섯·뿌리·풀
def shelf(g, x, z, r, seed, glow):
    """벽에서 자란 버섯 한 장: 나이테 갓, 물결 진 테두리, 빛나는 주름살. y=0 이 벽"""
    n = 20
    rim = lambda k, q: 1 + .07 * math.sin(k * .9 + seed) + .05 * math.sin(k * 2.1 + seed * 2)  # noqa: E731
    def ring(q, h, k0=0.0):
        return [V((x + math.cos(a) * r * q * rim(k, q), -math.sin(a) * r * q * rim(k, q) * .86 + .3, z + h * r)) for k, a in ((i, PI * i / n) for i in range(n + 1))] + [V((x, .5, z + h * r))]
    C.loft(g, "Cap", I4, [ring(.98, .0), ring(1.0, .07), ring(.86, .17), ring(.84, .15), ring(.62, .27), ring(.6, .25), ring(.34, .34), ring(.1, .38)])
    C.loft(g, "CapPale", I4, [ring(1.015, .0), ring(1.05, .05), ring(1.0, .1), ring(.97, .06)])
    if glow:
        C.loft(g, "Gill", I4, [ring(.94, -.05), ring(.94, .0)])
        for k in range(1, 12):
            a = PI * k / 12
            C.tube(g, "Gill", I4, [(x + math.cos(a) * r * .18, -math.sin(a) * r * .16 + .2, z - .1 * r), (x + math.cos(a) * r * .9, -math.sin(a) * r * .78 + .2, z - .05 * r)], .035 * r, .02 * r, 4)


def fungi(g):
    """벽 버섯 여섯 장(폭 7, 높이 8). 원점 = 벽 면 가운데"""
    for i, (x, z, r) in enumerate(((0, 0, 2.3), (2.0, 1.9, 1.6), (-2.2, 1.3, 1.8), (.6, 3.5, 1.25), (-1.3, -1.8, 1.4), (1.7, -1.5, .95))):
        shelf(g, x, z, r, i * 1.7, i in (0, 1, 2, 4))
    for i, (x, z) in enumerate(((-3.2, -.6), (2.9, .2), (-.6, 4.9), (.3, -3.0), (3.4, 3.3))):
        ball(g, "CapPale", x, .05, z, .24 + .05 * (i % 3), .2, 8)


def toadstools(g):
    """땅에 돋은 버섯 여덟(높이 4)"""
    for i, (x, y, h, r, l) in enumerate(((0, 0, 3.6, 1.35, .1), (1.5, .5, 2.5, 1.0, .3), (-1.3, .7, 2.8, 1.05, -.25), (.8, -1.2, 1.6, .7, .2), (-1.0, -1.0, 1.9, .8, -.3), (2.3, -.6, 1.1, .5, .3), (-2.3, 0, 1.3, .55, -.2), (.2, 1.5, 1.5, .6, 0))):
        C.tube(g, "CapPale", I4, C.curve([(x - l * h * .5, y, -.2), (x - l * h * .1, y + .1, h * .5), (x, y, h * .92)], 4), .16 * r + .06, .1 * r + .05, 9)
        M = AT(x, y, h) @ RY(l * .5) @ RX(.1 * (i % 3 - 1))
        W.turn(g, "Cap", M, [(r * .9, -.34 * r), (r, -.3 * r), (r * .94, -.1 * r), (r * .72, .2 * r), (r * .4, .42 * r), (.05, .5 * r)], 20)
        W.turn(g, "Gill", M, [(r * .2, -.2 * r), (r * .88, -.36 * r), (r * .9, -.33 * r), (r * .3, -.12 * r)], 20)
        for k in range(5):
            a = k * 1.26 + i
            p = M @ V((r * .6 * math.cos(a), r * .6 * math.sin(a), .29 * r))
            ball(g, "CapPale", *p, .09 * r, .05 * r, 6)


def hair(g, p, q, n, seed, l=2.4, r=.05):
    """뿌리에서 늘어진 잔뿌리"""
    rnd = random.Random(seed)
    for _ in range(n):
        a = V(p).lerp(V(q), rnd.random())
        k = l * rnd.uniform(.4, 1.1)
        C.tube(g, "BarkPale", I4, C.curve([a, a + V((rnd.uniform(-.3, .3), rnd.uniform(-.3, .3), -k * .5)), a + V((rnd.uniform(-.7, .7), rnd.uniform(-.6, .6), -k))], 3), r, r * .35, 5)


ARCH = [   # mire_deep.ARCH 와 같은 표(폭 -10~10, 높이, 길 방향)
    [[(-10, 2, -2), (-8.6, 9, -1), (-5, 15, 0), (1, 17.4, 1), (6, 14.6, 2), (9, 8, 2), (10, -1, 3)], [(-10, 14, 3), (-3, 18.4, 3), (4, 20, 1), (10, 17, 0)]],
    [[(-10, 20, -3), (-6, 15.4, -1), (0, 13.8, 1), (5.4, 16, 2), (10, 21, 3)], [(-10, -1, 4), (-9, 6, 3), (-8.4, 13, 2), (-9.4, 20, 1)], [(3, 22, -3), (4.4, 17, -2), (8.4, 11, -3), (9.6, 0, -4)]],
    [[(-10, 7, 0), (-8, 13.6, 1), (-2, 16.6, 0), (4, 15.4, -2), (8, 18.6, -3), (10, 22, -3)], [(10, -1, 0), (8.8, 5, 1), (9.2, 12, 1), (7, 17, 0), (3, 22, 0)]],
]


def arch(k):
    """길을 가로지르는 뿌리: 껍질 결, 곁뿌리, 잔뿌리"""
    def f(g):
        for i, pts in enumerate(ARCH[k]):
            P = [V((-a, c, b)) for a, b, c in pts]
            e = (P[0] - P[1]).normalized()
            P[0] = P[0] + V((e.x, 0, 0)) * 2.5
            e = (P[-1] - P[-2]).normalized()
            P[-1] = P[-1] + e * 2
            r = (2.3, 1.5, 1.2)[i]
            limb(g, ("Bark", "BarkDark", "Bark")[i], P, [r * (1 - .11 * j) for j in range(len(P))], 16, .075, i + k * 2, 6, .22)
            for j in range(1, len(P) - 1):                                                          # 감고 오르는 가는 뿌리
                a, b = P[j], P[j + 1]
                o = V((0, r * .8 * (1 if j % 2 else -1), r * .7))
                limb(g, "BarkPale", [a + o, (a + b) / 2 + V((0, -o.y, r)), b + V((0, o.y, r * .5))], [r * .28, r * .24, r * .16], 8, .05, j, 5)
                hair(g, a, b, 5, j + 10 * i + k, 3.2)
            ball(g, "BarkDark", *P[len(P) // 2], r * 1.12, r * .9, 12)
        for x, y, z, w, d, s in ((-3, .4, 17.6, 3.6, 2.2, 1), (3.4, .8, 15.8, 2.6, 1.8, 2)) if k != 1 else ((1, .8, 15.0, 3.4, 2, 3),):
            moss(g, x, y, z, w, d, .5, s)
    return f


def rootwall(g):
    """벽에 엉긴 뿌리(높이 48): 떨어지는 굴"""
    for pts, r0, m in (([(17, .4, 22), (8, -1.2, 9), (-2, -1.6, 3), (-9, -1.2, -12), (-17, .6, -26)], 2.2, "Bark"), ([(12, .5, 2), (4, -1, -9), (-3, -1.4, -20), (-5, .4, -27)], 1.4, "BarkDark"), ([(-3, .4, 22), (0, -1.6, 12), (4, -2.2, 2), (3, -1.2, -10), (8, .4, -20)], 1.2, "BarkPale"), ([(-14, .3, 10), (-7, -1, 4), (-4, -1.8, -6), (-11, .3, -14)], .9, "BarkDark")):
        limb(g, m, pts, [r0, r0 * .9, r0 * .76, r0 * .6, r0 * .4][:len(pts)], 14, .075, r0, 6, .22)
        for a, b in zip(pts, pts[1:]):
            hair(g, a, b, 6, int(r0 * 9), 4, .07)


LAKE = [   # mire_deep.lake 의 뿌리(월드 - (1940, D, 1320)): 굴 어귀에서 늘어진 넷, 벽에서 물로 내려온 넷
    ([(-26, 191, -20), (-30, 168, -26), (-38, 140, -30), (-44, 104, -38), (-50, 78, -40)], 3.2, .8), ([(24, 191, 0), (30, 172, 6), (38, 146, 10), (40, 116, 20), (48, 92, 22)], 3.4, .8), ([(-10, 191, 24), (-12, 170, 30), (-20, 142, 40), (-22, 118, 44)], 2.6, .7), ([(10, 191, -24), (14, 160, -32), (22, 128, -36), (20, 96, -44), (26, 66, -48)], 2.6, .6),
    ([(-298, 120, -140), (-280, 92, -130), (-272, 60, -134), (-258, 30, -124), (-252, -5, -120)], 5, 2), ([(298, 100, -80), (282, 74, -88), (276, 44, -84), (262, 16, -92), (258, -6, -98)], 4.5, 1.8), ([(40, 110, 218), (30, 80, 202), (34, 48, 194), (20, 20, 190), (18, -6, 186)], 4.4, 1.8), ([(-180, 96, -218), (-170, 66, -204), (-174, 34, -198), (-162, -6, -190)], 4, 1.8),
]


def lakeroot(i):
    """원점 = 첫 점"""
    def f(g):
        pts, r0, r1 = LAKE[i]
        o = V((-pts[0][0], pts[0][2], pts[0][1]))
        P = [V((-x, z, y)) - o for x, y, z in pts]
        n = len(P)
        limb(g, "Bark" if i % 2 else "BarkDark", P, [r0 + (r1 - r0) * j / (n - 1) for j in range(n)], 18, .08, i, 8, .2)
        for j in range(n - 1):
            a, b = P[j], P[j + 1]
            r = r0 + (r1 - r0) * j / (n - 1)
            s = V((r * .9, r * .5, 0)) * (1 if j % 2 else -1)
            limb(g, "BarkPale", [a + s, a.lerp(b, .5) - s * .9, b + s * .8], [r * .3, r * .26, r * .16], 9, .05, j, 6)
            limb(g, "BarkDark", [a.lerp(b, .3), a.lerp(b, .5) + V((s.x * 3, s.y * 3, -r * 2)), a.lerp(b, .6) + V((s.x * 4.6, s.y * 5, -r * 6))], [r * .4, r * .26, r * .08], 9, .05, j + 3, 6)
            hair(g, a, b, 14, j + i * 7, 7, .1)
    return f


def rootfoot(g):
    """뿌리 방 밑동(높이 48): 천장을 뚫고 내려온 큰 뿌리, 여덟 갈래 버팀 뿌리, 허리에 두른 금줄과 이름표"""
    limb(g, "Bark", [(0, 0, 49), (.6, .3, 38), (-.5, 0, 26), (.3, -.4, 14), (0, 0, 5), (0, 0, -1)], [9, 7.8, 6.2, 5.4, 6.4, 8], 30, .09, 1, 6, .12)
    for i, (a, l, r) in enumerate(((14, 21, 2.2), (52, 15, 1.4), (78, 26, 2.4), (118, 16, 1.5), (140, 20, 2.0), (182, 14, 1.3), (205, 18, 2.1), (240, 15, 1.4), (262, 28, 2.5), (296, 15, 1.4), (318, 22, 2.2), (344, 14, 1.2))):
        c, s = -math.cos(math.radians(a)), math.sin(math.radians(a))
        limb(g, ("Bark", "BarkDark", "BarkPale")[i % 3], [(c * 3.4, s * 3.4, 15), (c * 6.4, s * 6.4, 9), (c * l * .52, s * l * .52, 3.4), (c * l * .78 - s * 1.6, s * l * .78 + c * 1.6, 1.2), (c * l, s * l, -1)], [r * .7, r, r * .84, r * .6, r * .3], 14, .08, i, 6)
    for i in range(16):                                                                             # 몸통을 타고 내린 굵은 결
        a = 2 * PI * i / 16
        limb(g, ("BarkDark", "BarkPale")[i % 2], [(math.cos(a + d) * q, math.sin(a + d) * q, z) for z, q, d in ((47, 8.4, 0), (36, 7.5, .12), (25, 6.1, .3), (14, 5.4, .42), (5, 6.6, .5))], [.9, .8, .6, .6, .7], 8, .05, i, 5)
    for k in range(3):
        W.torus(g, "MireRope", AT(0, 0, 20 + k * .62) @ RX(.03 * k), 6.0, .36, 36, 7)
    for i in range(14):
        a = 2 * PI * i / 14
        x, y = 6.5 * math.cos(a), 6.5 * math.sin(a)
        C.tube(g, "MireRope", I4, [(x, y, 20), (x * 1.02, y * 1.02, 18 - i % 3 * .5)], .06, .06, 5)
        board(g, "MirePale", AT(x * 1.03, y * 1.03, 16.9 - i % 3 * .5) @ RZ(a + PI / 2) @ RX(PI / 2) @ RZ(PI / 2 + .06 * (i % 5 - 2)), 1.9, .8, .14, i, 1)
    for i, (z, a, r) in enumerate(((8, .6, 2.0), (10.6, .9, 1.5), (12.6, .5, 1.2), (9, 3.6, 1.8), (11.8, 3.9, 1.3), (7.4, 5.2, 1.5))):
        t = R.G("q")
        shelf(t, 0, 0, r, i, True)
        M = RZ(a) @ AT(0, -5.4 - (z < 9) * .8, z)
        for k in ("Cap", "CapPale", "Gill"):
            if len(t[k].bm.verts):
                t[k].bm.verts.index_update()
                g[k].add_mesh([M @ v.co for v in t[k].bm.verts], [[v.index for v in f.verts] for f in t[k].bm.faces])


def wallroots(g):
    """벽에 붙은 뿌리발(폭 13, 높이 15, 두께 1.2). 원점 = 벽 면 바닥"""
    for i, (x, h, d) in enumerate(((-5.4, 12, 1), (-3.2, 15, -1), (-.8, 13.4, 1), (1.6, 15.4, -1), (3.6, 11.6, 1), (5.6, 14, -1))):
        r = .5 - i % 3 * .09
        limb(g, ("Bark", "BarkDark", "BarkPale")[i % 3], [(x + d * 1.4, .2, h), (x, -.35, h * .72), (x + d * .9, -.5, h * .42), (x - d * .5, -.45, h * .16), (x + d * 1.4, -1.0, -.4)], [r * .6, r, r * .92, r * .8, r * .4], 11, .07, i, 6)
        limb(g, "BarkDark", [(x, -.3, h * .7), (x - d * 1.4, -.3, h * .5), (x - d * 2.2, .2, h * .24)], [r * .44, r * .34, r * .16], 8, .05, i + 9, 5)
        hair(g, (x, -.5, h * .8), (x + d, -.6, h * .3), 6, i, 2.2)


def ceilroots(g):
    """천장에서 늘어진 뿌리 다발(폭 9, 길이 10). 원점 = 천장"""
    rnd = random.Random(3)
    for i in range(15):
        a, q = i * 2.4, .5 + i * .27
        x, y, l = q * math.cos(a), q * math.sin(a), 4 + 6 * rnd.random() * (1 - i / 22)
        limb(g, ("Bark", "BarkDark", "BarkPale")[i % 3], [(x, y, .6), (x + rnd.uniform(-.6, .6), y + rnd.uniform(-.6, .6), -l * .4), (x + rnd.uniform(-1.3, 1.3), y + rnd.uniform(-1.3, 1.3), -l)], [.34, .22, .05], 8, .06, i, 5)
        hair(g, (x, y, -.4), (x, y, -l * .7), 3, i, 2)


def reeds(g):
    """빛을 못 본 창백한 풀(높이 4)"""
    rnd = random.Random(8)
    for i in range(34):
        a, q, h = rnd.uniform(0, 2 * PI), 1.9 * rnd.random() ** .6, rnd.uniform(1.8, 4.2)
        x, y = q * math.cos(a), q * .6 * math.sin(a)
        l = .35 * h
        W.sheet(g, ("CapPale", "Linen", "Moss")[i % 3], lambda u, v, x=x, y=y, h=h, a=a, l=l: V((x + math.cos(a) * l * v * v + (u - .5) * .2 * (1 - v * .94) * -math.sin(a), y + math.sin(a) * l * v * v + (u - .5) * .2 * (1 - v * .94) * math.cos(a), h * v - .6 * v ** 4 - .1)), 1, 5, .03)


# ================================================================ 바람 탑
def tower(g):
    """가라앉은 바람 탑(보이는 높이 120): 배흘림 널벽 네 층, 창, 너와 지붕, 찢긴 날개 넷(하나는 부러짐). 원점 = 물에 잠긴 밑에서 14 위"""
    T = ((-14, 24, 15, 14), (24, 52, 13, 12), (52, 78, 11, 10.2), (78, 100, 9.4, 8.6))
    for i, (h0, h1, a, b) in enumerate(T):
        bx(g, "Soot", 0, 0, h0, a * 1.86, a * 1.86, h1 - h0, 0)
        n = (8, 7, 6, 5)[i]
        w = 2 * a / n
        for f in range(4):
            M = RZ(PI / 2 * f)
            for k in range(n):
                if (i, f, k) in ((1, 2, 3), (1, 2, 4), (2, 3, 5), (0, 1, 6), (3, 0, 0)):               # 떨어져 나간 널
                    continue
                u = -a + w * (k + .5)
                q = b / a
                z1 = h1 - (k * 3 + i + f) % 4 * .22
                P0, P1 = M @ V((u, -a, h0)), M @ V((u * q, -b, z1))
                if f == 0 and abs(u) < 2.6:                                                         # 창 자리
                    for p, r in ((0, 10 / (h1 - h0)), (17 / (h1 - h0), 1)):
                        plank(g, WOODS[(k + f * 2 + i) % 4], P0.lerp(P1, p), P0.lerp(P1, r), w - .12, .6, k + 9 * i + 31 * f, M.to_3x3() @ V((0, -1, 0)), 1)
                else:
                    plank(g, WOODS[(k + f * 2 + i) % 4], P0, P1, w - .12, .6, k + 9 * i + 31 * f, M.to_3x3() @ V((0, -1, 0)), 2)
            plank(g, "MireDark", M @ V((-a - .2, -a - .2, h0)), M @ V((-b - .2, -b - .2, h1 + .6)), 2, 2, i + f, M.to_3x3() @ V((0, -1, 0)), 3)
            plank(g, "MirePale", M @ V((-b - 1.6, -b - .5, h1 + .3)), M @ V((b + 1.6, -b - .5, h1 + .3)), 1.5, 1.4, i * 4 + f, (0, 0, 1), 2)
            for s in (-1, 1):                                                                       # 모서리 까치발
                plank(g, "MireDark", M @ V((s * (b - 3), -b - .6, h1 - .3)), M @ V((s * (b + .3), -b - .6, h1 - 4.4)), .7, .6, f, M.to_3x3() @ V((0, -1, 0)))
        c, y = h0 + 13.5, -(a + (b - a) * 13.5 / (h1 - h0))
        bx(g, "Pane", 0, y - .1, c - 3.4, 4, .2, 6.8, 0)
        for x in (-2.3, 2.3):
            up(g, "MirePale", x, y - .4, c - 4, c + 4, .7, .7, i)
        for z in (c - 3.7, c + 3.7):
            across(g, "MirePale", -3, 3, y - .45, z, .8, .8, i + 3)
        up(g, "MireDark", 0, y - .35, c - 3.4, c + 3.4, .34, .3, 2)
        across(g, "MireDark", -2, 2, y - .35, c, .34, .3, 2)
    for f in range(4):
        t = R.G("q")
        shingles(t, -12.4, 12.4, (-12.6, 101), (-.4, 113), 8, 1.9, 40 + f, .2)
        for k in ("MireRoof", "MireRoofDark"):
            t[k].bm.verts.index_update()
            M = RZ(PI / 2 * f)
            keep = [fc for fc in t[k].bm.faces]
            isl = {}
            for v in t[k].bm.verts:                                                                 # 추녀를 넘는 너와는 뺀다(판마다 점 12 개)
                isl.setdefault(v.index // 12, []).append(v.co)
            for vs in isl.values():
                c = sum(vs, V()) / len(vs)
                if abs(c.x) < -c.y + .5:
                    bmv, fs = vs, bmcube(1, 1, 1)[1]
                    g[k].add_mesh([M @ v for v in bmv], fs)
        plank(g, "MireDark", RZ(PI / 2 * f) @ V((-12.6, -12.6, 101.4)), (0, 0, 114), .9, .7, f, (0, 0, 1), 2)
    lathe(g, "RustIron", 0, 0, 113.4, [(.8, 0), (.9, .3), (.4, .7), (.3, 2.4), (.7, 2.8), (.2, 3.6), (.06, 6)], 12)
    C.tube(g, "MireDark", I4, [(0, -6, 88), (0, -17.6, 88)], 1.7, 1.5, 14)
    for y in (-12, -14.6, -17.2):
        W.torus(g, "RustIron", AT(0, y, 88) @ RX(PI / 2), 1.75, .2, 22, 6)
    for a, l, gone in ((18, 46, 9), (108, 46, 2), (198, 21, 9), (288, 46, 3)):
        M = AT(0, -15.8, 88) @ RY(math.radians(-a))
        plank(g, "MirePale", M @ V((0, 0, 0)), M @ V((0, 0, l)), 1.5, 1.2, a, (0, -1, 0), 4)
        n = int(l // 4)
        for k in range(1, n):
            if l < 30 and k > 3:
                break
            q = M @ V((0, -.4, 3 + k * 4))
            plank(g, "MireWood", M @ V((-.8, -.4, 3 + k * 4)), M @ V((-8.0, -.4, 3 + k * 4 + .2 * (k % 3 - 1))), .5, .36, k, (0, -1, 0))
        L = 9 if l < 30 else 40
        for x in (-4.2, -7.8):
            plank(g, "MireWood", M @ V((x, -.5, 6)), M @ V((x, -.5, 6 + L)), .4, .3, int(-x), (0, -1, 0))
        for k in range(int(L // 8)):                                                                # 찢긴 돛천
            if k == gone:
                continue
            z0 = 6.4 + k * 8
            rag = .5 if k in (gone - 1, gone + 1) else .12
            W.sheet(g, ("Linen", "LinenDark")[k % 2], lambda u, v, z0=z0, k=k, rag=rag: M @ V((-.7 - 7.2 * u, -.9 - .5 * math.sin(PI * u) - .2 * math.sin(v * 5 + k), z0 + 7.4 * v * (1 - rag * abs(math.sin(u * 9 + k))))), 12, 5, .1)


# ================================================================ 옷가지 방
def shirt(g, M, m, w, h, seed, sleeve=True):
    """빨랫줄에 걸린 옷: 몸판과 소매"""
    f = lambda u, v: V(((u - .5) * w * (.86 + .24 * v), -.18 * math.sin(u * 7 + seed) * (.3 + v) - .1 * math.sin(v * 5), -h * v + .1 * math.sin(u * 9 + seed) * v))  # noqa: E731
    for s in (-1, 1):
        W.sheet(g, m, lambda u, v, s=s: M @ (f(u, v) + V((0, s * (.1 + .16 * math.sin(PI * u)), 0))), 10, 8, .06)
        if sleeve:
            W.sheet(g, m, lambda u, v, s=s: M @ V((s * (w * .42 + .95 * u + .5 * v), .12 * math.sin(v * 6 + seed + s), -.05 - .34 * u - h * .62 * v)), 3, 7, .16)
    W.sheet(g, "LinenDark", lambda u, v: M @ (f(u, .95 + .05 * v) + V((0, -.24, 0))), 10, 1, .05)


def laundry(g):
    """빨랫줄 한 줄(폭 40): 기둥 둘, 처진 줄, 줄 맞춰 넌 옷과 이불, 집게"""
    for x in (-20.6, 20.6):
        limb(g, "MireDark", [(x, 0, -.6), (x + .1, 0, 5), (x, 0, 9.8)], [.42, .38, .32], 12, .05, x, 5)
        plank(g, "MireDark", (x, -1.8, 9.2), (x, 1.8, 9.2), .5, .5, 3, (0, 0, 1), 2)
        for s in (-1, 1):
            plank(g, "MireWood", (x, s * 1.5, 9.0), (x, s * .1, 7.2), .34, .34, 4, (1, 0, 0))
        lash(g, (x, 0, 8.9), (0, 0, 1), .36, 4, .07, "MireRope")
        frag(g, "MireStoneDark", AT(x, .1, -.5), 2.2, 2, 1.1, int(x), 4)
    S = W.sag((-20.6, 0, 9.0), (20.6, 0, 9.0), .8, 40)
    C.tube(g, "MireRope", I4, S, .09, .09, 6)
    z = lambda x: 9.0 - .8 * (1 - (x / 20.6) ** 2)  # noqa: E731
    for i, (x, w, h, m, k) in enumerate(((-17, 3.2, 5.2, "Linen", 1), (-12.4, 2.8, 4.2, "ClothGreen", 1), (-7.6, 3.2, 5.2, "LinenDark", 1), (-1.4, 6.2, 5.8, "Linen", 0), (5, 3.2, 5.2, "ClothRust", 1), (9.6, 2.8, 4.2, "ClothGreen", 1), (14.4, 3.2, 5.2, "Linen", 1), (18.2, 1.8, 2.8, "LinenDark", 0))):
        shirt(g, AT(x, 0, z(x) + .06), m, w, h, i, bool(k))
        for s in (-.36, .36):
            bx(g, "MirePale", x + s * w, 0, z(x) - .34, .16, .42, .7, .03)


def folded(g):
    """벽 선반(폭 11, 높이 8): 개어 쌓은 옷, 줄 맞춘 신발, 물동이. 원점 = 벽 면 바닥"""
    for s in (-1, 1):
        plank(g, "MireDark", (s * 5.3, -1.1, 0), (s * 5.3, -1.1, 8.2), 2.0, .4, s + 2, (1, 0, 0), 2)
    for i, z in enumerate((.6, 3.4, 6.2)):
        plank(g, "MireWood", (-5.6, -1.1, z), (5.6, -1.1, z), 2.1, .3, 5 + i, (0, 0, 1), 3)
    for k, z in enumerate((3.56, 6.36)):
        for i, (x, n) in enumerate(((-3.9, 4), (-1.3, 5), (1.3, 3), (3.9, 5))):
            for j in range(n):
                W.sheet(g, ("Linen", "ClothGreen", "LinenDark", "ClothRust")[(i + j * (i % 2) + k) % 4], lambda u, v, x=x, z=z, j=j, i=i: V((x - 1.05 + 2.1 * u + .06 * math.sin(j + i), -1.95 + 1.7 * v, z + .16 + j * .33 + .05 * math.sin(u * 6 + j) - .1 * (2 * v - 1) ** 6)), 6, 5, .26)
    for i in range(5):                                                                              # 신발 다섯 켤레
        for s in (-1, 1):
            x = -4.2 + i * 2.1 + s * .42
            m = ("ClothRust", "MireDark")[i % 2]
            W.sheet(g, m, lambda u, v, x=x: V((x + .32 * math.cos(PI * u) * (1 - .3 * v), -1.9 + 1.5 * v, .78 + .44 * math.sin(PI * u) * (.5 + .7 * v ** 2))), 8, 6, .1)
            bx(g, "MireDark", x, -1.15, .74, .66, 1.6, .12, .04)
            W.torus(g, m, AT(x, -.62, 1.25), .27, .08, 14, 6)


# ================================================================ 말뚝·우물·샘
def stakes(hs, seed):
    """줄 맞춘 말뚝 넷: 깎은 끝, 묶은 밧줄, 이름표. x 방향 폭 11"""
    def f(g):
        tops = []
        for i, h in enumerate(hs):
            x, y = i * 3.4 - 5.1, (i % 2) * .7 - .3
            a, b = math.radians((i * 7 % 9) - 4), math.radians((i * 5 % 11) - 5)
            d = V((math.sin(b), math.sin(a), 1)).normalized()
            p = V((x, y, 0))
            limb(g, ("MireDark", "Bark", "BarkDark")[(i + seed) % 3], [p - d * .8, p + d * h * .5, p + d * (h - 1.1)], [.62, .58, .52], 12, .07, i + seed, 5)
            q = p + d * (h - 1.1)
            C.loft(g, "MirePale", AT(*q) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4(), [[V((r * math.cos(t), r * math.sin(t), z)) for t in (2 * PI * k / 7 for k in range(7))] for z, r in ((-.1, .52), (.4, .4), (1.2, .06))])
            lash(g, p + d * h * .62, d, .58, 3, .08, "MireRope")
            tops.append(p + d * h * .62)
            for k in range(2):
                e = p + d * h * (.5 - .16 * k) + V((.2 - .5 * k, -.66, 0))
                C.tube(g, "MireRope", I4, [e + V((0, .1, .9)), e], .04, .04, 5)
                board(g, "MirePale", AT(*(e - V((0, 0, .55)))) @ RX(PI / 2) @ RZ(PI / 2 + .1 * (k * 2 - 1)), 1.2, .56, .1, i + k)
        for a, b in zip(tops, tops[1:]):
            C.tube(g, "MireRope", I4, W.sag(a, b, .7, 9), .09, .09, 6)
    return f


def wells(g):
    """겹쳐 쌓인 우물 셋(높이 15): 위에서 떨어진 그대로. 두레박과 부러진 도르래 틀"""
    rnd = random.Random(5)
    for k, (ox, oy, z0, r) in enumerate(((0, 0, 0, 6.2), (-1.4, -1, 5, 5.8), (1, 1.2, 10, 6.0))):
        for c in range(3):
            n = 13
            for i in range(n):
                a = 2 * PI * (i + .5 * (c % 2)) / n
                if k == 2 and c == 2 and i in (3, 4, 5):
                    continue
                M = AT(-ox + (r - .9) * math.cos(a), oy + (r - .9) * math.sin(a), z0 + c * 1.64) @ RZ(a + PI / 2 + rnd.uniform(-.05, .05))
                frag(g, ("MireStone", "MireStoneDark", "MireStone")[(i + c) % 3], M, 2 * PI * r / n * .93, 1.9, 1.58, i + 20 * c + 70 * k, 3, .2)
        if k < 2:
            moss(g, -ox - r * .7, oy - r * .5, z0 + 4.85, 3, 2, .4, k)
    lathe(g, "Soot", -1, 1.2, 10.2, [(4.6, 0), (4.6, .2)], 20)
    for s in (-1, 1):
        plank(g, "MireDark", (-1 + s * 5.2, 1.2, 12), (-1 + s * 5.0, 1.2, 22 - (s > 0) * 4), .9, .9, s + 3, (0, 1, 0), 3)
    plank(g, "MireDark", (-6.4, 1.2, 21.6), (3.8, 1.2, 17.6), .8, .8, 8, (0, 1, 0), 3)
    C.tube(g, "MirePale", I4, [(-5, 1.2, 19.6), (0, 1.2, 17.8)], .5, .5, 12)
    C.tube(g, "MireRope", I4, C.curve([(-3, .8, 18.4), (-3, .3, 15), (-6, -5, 14.4), (-8.4, -6.6, 6), (-9.4, -7.4, 1.6)], 6), .13, .13, 7)
    M = AT(-10, -7.6, 1.3) @ RY(1.3) @ RZ(.4)
    W.turn(g, "MireWood", M, [(1.05, -1.3), (1.3, 1.2), (1.14, 1.2), (.96, -1.1)], 18)
    for z, r in ((-.8, 1.14), (.7, 1.27)):
        W.torus(g, "RustIron", M @ AT(0, 0, z), r, .08, 22, 5)
    W.torus(g, "RustIron", M @ AT(0, 0, 1.2) @ RX(PI / 2), 1.2, .07, 18, 5, 0, PI)


def pinwheel(g):
    """바람개비(높이 12): 대와 접은 천 날개 여섯, 매단 술"""
    limb(g, "MirePale", [(0, 0, -.6), (.08, 0, 6), (0, 0, 11.4)], [.24, .2, .16], 9, .04, 1, 5)
    for i in range(6):
        a = PI / 3 * i + .2
        W.sheet(g, ("CapPale", "Linen", "ClothGreen")[i % 3], lambda u, v, a=a: V((math.cos(a + .75 * u * (1 - v * .3)) * 3.0 * v, -.5 - .55 * u * v + .1 * v, 11 + math.sin(a + .75 * u * (1 - v * .3)) * 3.0 * v)), 4, 6, .05)
    ball(g, "RustIron", 0, -.62, 11, .34, .34, 10)
    C.tube(g, "MirePale", I4, [(0, .1, 11), (0, -.6, 11)], .12, .12, 7)
    for s in (-1, 1):
        W.sheet(g, "ClothRust", lambda u, v, s=s: V((s * (.2 + .3 * v) + (u - .5) * .3, .25 * math.sin(v * 5 + s), 9.6 - 2.8 * v)), 2, 8, .05)


def bubbles(g):
    """끓는 진흙(지름 9): 부푼 거품, 터진 자국, 겹 물결"""
    for r, z in ((4.4, .1), (3.4, .16), (2.2, .2)):
        W.torus(g, "ClothRust", AT(.3 * r - 1, .2, z) @ Matrix.Diagonal((1, .86, .5, 1)), r, .2, 34, 6)
    for i, (x, y, r) in enumerate(((0, 0, 1.3), (2.4, 1.1, .9), (-2.2, 1.6, 1.0), (-1.7, -2.1, .75), (2.0, -1.9, 1.1), (.4, 2.7, .55), (3.5, -.4, .5), (-3.4, -.2, .6))):
        if i in (2, 4):                                                                             # 막 터진 거품
            W.turn(g, "ClothRust", AT(x, y, .05), [(r * 1.2, 0), (r * 1.1, .3 * r), (r * .95, .5 * r), (r * .82, .42 * r), (r * .8, .1)], 18)
        else:
            W.turn(g, "ClothRust", AT(x, y, .05), [(r * 1.2, 0), (r, .16 * r), (r * .94, .42 * r), (r * .7, .72 * r), (r * .34, .9 * r), (.03, .95 * r)], 18)


# ================================================================ 별의 파편 · 순례자의 유해 · 흔적
def gem(g, m, M, r, h, seed, n=6):
    """깨진 별 조각: 비뚠 여섯 모 기둥"""
    rnd = random.Random(seed)
    k = [rnd.uniform(.72, 1.12) for _ in range(n)]
    vs = [V((math.cos(2 * PI * i / n) * r * q * k[i], math.sin(2 * PI * i / n) * r * q * k[i], z + (rnd.uniform(-.09, .09) * h if 0 < z < h else 0))) for z, q in ((0, .5), (h * .14, .92), (h * .6, 1), (h * .84, .6), (h, .06)) for i in range(n)]
    for i in range(n):                                                       # 네온은 그늘이 없어 면마다 빛깔을 셋으로 나눈다
        for j in range(4):
            q = [vs[j * n + i], vs[j * n + (i + 1) % n], vs[j * n + n + (i + 1) % n], vs[j * n + n + i]]
            C.raw(g, m if m != "StarRock" else ("StarRock", "StarPale", "StarDeep")[(i + (j > 1)) % 3], M, q, [(0, 1, 2, 3)])
    C.raw(g, m, M, vs[-n:], [tuple(range(n))])


def star(g):
    """박힌 별: 큰 조각과 곁조각 아홉, 그을린 껍질"""
    for i, (x, y, r, h, a, b) in enumerate(((0, 0, 1.8, 11.5, .2, -.18), (2.3, 1.0, 1.2, 7.4, -.1, .5), (-2.1, .7, 1.1, 6.2, .1, -.55), (.7, -2.2, .85, 5, .6, .1), (-1.2, 2.1, .8, 4.6, -.55, -.2), (3.4, -.9, .6, 3.4, .3, .8), (-3.2, -1.1, .62, 3.6, .3, -.8), (1.4, 2.8, .5, 2.8, -.8, .3), (-1.9, -2.3, .5, 2.6, .8, -.4))):
        M = AT(x, y, -.8) @ RX(a) @ RY(b)
        gem(g, "StarRock", M, r, h, i)
        gem(g, "Soot", M @ AT(0, 0, -.2), r * 1.16, h * .3, i + 40)


def crater(g):
    """별이 파낸 자리(지름 64): 들린 바닥 돌, 튄 흙, 가운데로 모이는 금"""
    rnd = random.Random(12)
    for i in range(22):                                                                             # 바깥으로 들린 돌판
        a = 2 * PI * i / 22 + rnd.uniform(-.08, .08)
        q = (15, 20, 26)[i % 3] + rnd.uniform(-1, 1)
        s = (4.6, 6.2, 7.4)[i % 3]
        frag(g, ("MireStone", "MireStoneDark")[i % 2], AT(q * math.cos(a), q * math.sin(a), -1.1) @ RZ(a - PI / 2) @ RX(.52 - .1 * (i % 3)), s * 1.1, s * .8, 1.5, i, 5, .3)
    for i in range(16):
        a, q = 2 * PI * i / 16 + .2, 12 + i % 4 * 4.4
        moss_like(g, "MireStoneDark", q * math.cos(a), q * math.sin(a), -.2, 5 + i % 3 * 2, 3.6, 1.0 + i % 3 * .5, i)
    lathe(g, "Soot", 0, 0, -.5, [(11.6, 0), (11.4, .58), (8, .5), (4, .42), (.1, .4)], 30)
    for i in range(9):
        a = 2 * PI * i / 9
        ribbon(g, "StarRock", AT(0, 0, .06), [(3.4 * math.cos(a), 3.4 * math.sin(a)), (7 * math.cos(a + .14), 7 * math.sin(a + .14)), (10.6 * math.cos(a - .05), 10.6 * math.sin(a - .05))], [.24, .13, .03], .1)
    for i, (x, y) in enumerate(((9, -9), (-10, -6), (11, 7), (-7, 11), (3, 13), (-13, 3), (6, -13))):
        gem(g, "StarRock", AT(x, y, .1) @ RX(.9) @ RZ(i), .42, 1.5, i + 60)


def moss_like(g, m, x, y, z, w, d, h, seed):
    n0 = [V((x + math.cos(a) * w / 2 * (1 + .16 * math.sin(a * 3 + seed)), y + math.sin(a) * d / 2 * (1 + .16 * math.sin(a * 2 - seed)), z)) for a in (2 * PI * k / 14 for k in range(14))]
    c = V((x, y, z))
    C.loft(g, m, I4, [[c + (p - c) * q + V((0, 0, h * u)) for p in n0] for q, u in ((1, 0), (.86, .5), (.56, .9), (.2, 1))])


def pilgrim(g):
    """순례자의 유해: 바위에 벌려 박은 못 한 쌍, 개어 둔 옷과 신발, 등짐, 염주, 다 탄 초. 시신은 없다. 폭 20"""
    frag(g, "MireStoneDark", AT(0, 0, -.6), 17, 12, 1.5, 3, 6, .3)
    frag(g, "MireStone", AT(-3.6, .4, .8), 7.4, 6, 1.5, 8, 6, .35)
    for s in (-1, 1):                                                                               # 네모 못: 장미 머리, 붉은 천. 벌려 세운다(엇걸면 사람 꼴로 보인다)
        M = AT(-3.6 + s * 1.7, .3 - s * .5, 1.4) @ RY(s * .2) @ RX(s * .1) @ RZ(.3)
        C.loft(g, "MireIron", M, [[V((a * r, b * r, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, r in ((-.6, .22), (2.4, .4), (7.0, .52), (8.4, .5))])
        C.loft(g, "RustIron", M, [[V((r * math.cos(t) * k, r * math.sin(t) * k, z)) for t, k in ((2 * PI * i / 8, 1 if i % 2 else .84) for i in range(8))] for z, r in ((8.3, .6), (8.6, 1.35), (9.0, 1.2), (9.5, .5), (9.6, .1))])
        for k in range(6):
            W.torus(g, "ClothRust", M @ AT(0, 0, 4.7 + k * .3) @ RX(.1 * (k % 3 - 1)), .62, .15, 14, 5)
        W.sheet(g, "ClothRust", lambda u, v, M=M, s=s: M @ V((.7 + .9 * v, (u - .5) * .7 + .3 * math.sin(v * 5 + s), 4.8 - 3.0 * v * v - .3 * v)), 3, 9, .06)
    for j in range(4):                                                                              # 개어 둔 옷
        W.sheet(g, ("Linen", "LinenDark", "ClothRust", "Linen")[j], lambda u, v, j=j: V((2.2 - .1 * j + (3.6 - .16 * j) * u, -2.2 + .06 * j + (3.0 - .1 * j) * v, 1.1 + j * .42 + .06 * math.sin(u * 6 + j) - .14 * (2 * v - 1) ** 6 - .1 * (2 * u - 1) ** 8)), 10, 8, .36)
    W.torus(g, "MireRope", AT(4.0, -.8, 2.72) @ RX(.02), 1.0, .1, 26, 6)
    for i in range(18):                                                                             # 염주
        a = 2 * PI * i / 18
        ball(g, "MireDark", 4.0 + 1.05 * math.cos(a), -.8 + .8 * math.sin(a), 2.78, .19, .19, 8)
    M = AT(3.0, 3.4, .9) @ RZ(.2) @ RX(-.12)                                                          # 등짐과 말아 얹은 담요
    W.turn(g, "MireDark", M @ Matrix.Diagonal((1.25, .85, 1, 1)), [(1.5, 0), (1.8, .3), (1.86, 1.6), (1.7, 3.0), (1.2, 3.6), (.5, 3.9), (.05, 3.8)], 20)
    W.sheet(g, "ClothRust", lambda u, v: M @ V((-1.7 + 3.4 * u, -1.72 - .1 * math.sin(PI * u), 3.5 - 2.2 * v)), 8, 5, .14)
    for x in (-.8, .8):
        W.sheet(g, "MirePale", lambda u, v, x=x: M @ V((x - .14 + .28 * u, -1.9, 3.4 - 3.0 * v)), 1, 5, .08)
        W.torus(g, "RustIron", M @ AT(x, -1.98, 1.5) @ RX(PI / 2), .24, .05, 12, 5)
    W.turn(g, "ClothGreen", M @ AT(-2.3, 0, 4.3) @ RY(PI / 2), [(.66, 0), (.76, .1), (.76, 4.4), (.66, 4.5), (.4, 4.42), (.05, 4.46)], 18)
    for z in (.9, 3.6):
        W.torus(g, "MireRope", M @ AT(-2.3 + z, 0, 4.3) @ RY(PI / 2), .8, .07, 18, 5)
    for i, (x, y, h) in enumerate(((-7.2, -3.0, 1.2), (-6.2, -3.8, .7), (-7.6, -4.2, .4), (7.0, -3.4, .9), (6.2, -4.2, .5))):   # 녹아내린 초
        lathe(g, "Candle", x, y, .1, [(.62, 0), (.56, .1), (.34, .16), (.3, h), (.24, h + .05), (.08, h - .04)], 12)
        C.tube(g, "Soot", I4, [(x, y, h), (x + .04, y, h + .34)], .03, .03, 5)
    for s in (-1, 1):
        M2 = AT(6.6 + s * .55, -.4, .9) @ RZ(.1 * s)
        bx(g, "MireDark", *(M2 @ V((0, 0, 0))), .8, 2.1, .16, .04, 0, 0, .1 * s)
        C.tube(g, "ClothRust", M2, C.curve([(-.36, -.2, .16), (0, -.5, .52), (.36, -.2, .16)], 4), .08, .08, 6)


def camp(g):
    """초대 바람의 주인을 찾으러 온 윈드헌터의 자리: 잠자리 셋, 꺼진 모닥불, 짐. 폭 26"""
    for x, y, a, m in ((-9, 1, .15, "ClothGreen"), (-3, 4, -.3, "LinenDark"), (9, 2, .5, "ClothGreen")):
        M = AT(x, y, 0) @ RZ(a)
        W.sheet(g, m, lambda u, v, M=M: M @ V((-1.7 + 3.4 * u, -3.6 + 7 * v, .22 + .07 * math.sin(u * 7 + v * 5))), 10, 14, .3)
        W.sheet(g, "Linen", lambda u, v, M=M: M @ V((-1.8 + 3.6 * u + .3 * v * math.sin(u * 5), -3.8 + 3.2 * v, .48 + .12 * math.sin(u * 6 + v * 8))), 12, 9, .14)
        W.turn(g, "Linen", M @ AT(-1.5, 3.1, .75) @ RY(PI / 2), [(.4, 0), (.56, .12), (.6, 1.5), (.56, 2.9), (.4, 3), (.05, 2.96)], 14)
    for i in range(9):
        a = 2 * PI * i / 9
        frag(g, "MireStone", AT(3 + 2.3 * math.cos(a), -2 + 2.3 * math.sin(a), -.2) @ RZ(a), 1.3, 1.0, .95, i, 4)
    for i in range(5):
        a = i * 1.26
        limb(g, "Soot", [(3 + 1.9 * math.cos(a), -2 + 1.9 * math.sin(a), .1), (3 + .2 * math.cos(a), -2 + .2 * math.sin(a), .8)], [.22, .16], 8, .06, i, 4)
    lathe(g, "Soot", 3, -2, -.1, [(2, 0), (1.6, .2), (.6, .34), (.05, .36)], 16)
    M = AT(-9.6, -5, 0) @ RZ(.3)
    W.turn(g, "MireDark", M @ Matrix.Diagonal((1.2, .8, 1, 1)), [(1.3, 0), (1.6, .3), (1.6, 1.8), (1.2, 2.7), (.4, 3), (.05, 2.9)], 18)
    W.turn(g, "ClothGreen", M @ AT(-2, 0, 3.3) @ RY(PI / 2), [(.5, 0), (.62, .1), (.62, 3.9), (.5, 4), (.05, 3.96)], 16)
    barrel(g, 9.6, -4.4, 0, .7)


def spears(g):
    """기대 세운 창 넷과 거치대(높이 15). 원점 = 벽 면 바닥"""
    for z in (3.0, 8.4):
        across(g, "MireDark", -4.6, 4.6, -.7, z, .5, .5, int(z), 0, 2)
        for i in range(4):
            W.torus(g, "MireRope", AT(-3.3 + i * 2.2, -1.0, z) @ RX(.1), .32, .08, 14, 5)
    for i, a in enumerate((.02, -.03, .035, -.015)):
        x = -3.3 + i * 2.2
        M = AT(x, -1.4 + .02 * i, 0) @ RX(-.06) @ RY(a)
        C.tube(g, "MirePale", M, [(0, 0, 0), (0, 0, 12.6 - i % 2 * .7)], .17, .14, 9)
        h = 12.6 - i % 2 * .7
        C.loft(g, "MireIron", M, [[V((q * b, t * c, h + z)) for b, c in ((-1, 0), (0, -1), (1, 0), (0, 1))] for z, q, t in ((-.4, .16, .16), (.2, .2, .2), (.5, .52, .13), (1.3, .4, .11), (2.9, .03, .03))])
        for k in range(4):
            W.torus(g, "MireRope", M @ AT(0, 0, h - .6 - k * .12), .19, .05, 12, 5)
        if i % 2 == 0:
            W.sheet(g, "ClothGreen", lambda u, v, M=M, h=h: M @ V((.2 + .5 * v + .1 * math.sin(v * 6), (u - .5) * .5 - .2, h - 1.0 - 2.6 * v)), 2, 8, .05)


def banner(l, w, seed):
    """찢긴 윈드헌터 깃발(길이 l): 가로대, 갈래마다 다르게 찢긴 천, 바람 소용돌이 표. 원점 = 가로대"""
    def f(g):
        limb(g, "MirePale", [(-w / 2 - 2.4, 0, .1), (0, 0, -.1), (w / 2 + 2.4, 0, .1)], [.55, .5, .55], 12, .04, seed, 6)
        for s in (-1, 1):
            C.tube(g, "MireRope", I4, [(s * w / 2, 0, 0), (s * w * .3, 0, 15)], .16, .16, 7)
            lash(g, (s * w / 2, 0, 0), (1, 0, 0), .54, 4, .1, "MireRope")
        rnd = random.Random(seed)
        n = 7
        for k in range(n):
            q = l * (.55 + .45 * math.sin(PI * (k + .5) / n) * rnd.uniform(.72, 1)) * rnd.uniform(.86, 1)
            j = max(.24, .5 - .2 * abs(k - 3) / 3)                                                    # 이 아래로 갈래가 벌어진다

            def h(u, v, k=k, q=q, j=j):
                t = max(0, v * q / l - j)
                x = -w / 2 + w * (k + u) / n
                x += (u - .5) * -w / n * min(1, t * 1.4) * .7 + math.sin(k * 2.1 + v * 3) * t * 3
                return V((x, .5 * math.sin(x * .9 + v * q * .12) * (.3 + v) + t * 5 * math.sin(k * 1.7), -.5 - q * v))
            W.sheet(g, "ClothGreen" if k not in (0, n - 1) else "LinenDark", h, 4, 18, .16)
        M = AT(0, -.95, -l * .22) @ RX(PI / 2)
        for r in (0, 2 * PI / 3, 4 * PI / 3):
            ribbon(g, "Linen", M, [(math.cos(r + a) * w * .3 * (1 - a / 5), math.sin(r + a) * w * .3 * (1 - a / 5)) for a in (0, .8, 1.6, 2.6, 3.6)], [.1, .42, .5, .36, .08], .3, 8)
    return f


def seat(g):
    """바람의 주인이 앉던 자리: 엮은 나무 의자와 뒤의 풍경 틀(높이 22). 풍경은 모두 멎었다"""
    for s in (-1, 1):
        limb(g, "MireDark", [(s * 7.6, 1.4, -.8), (s * 7.2, 1.4, 11), (s * 7.8, 1.4, 22)], [.95, .8, .7], 14, .06, s, 6)
        frag(g, "MireStone", AT(s * 7.6, 1.4, -.7), 3.6, 3.4, 1.7, 5 + s, 5)
        lash(g, (s * 7.6, 1.4, 19.2), (0, 0, 1), .76, 5, .13, "MireRope")
        plank(g, "MireDark", (s * 7.4, 1.4, 15.4), (s * 4.2, 1.4, 19.0), .7, .6, 3, (0, 1, 0), 2)
    W.sheet(g, "MireDark", lambda u, v: V((-10.6 + 21.2 * u, .7 + 1.4 * v, 20.2 + 1.7 * (2 * u - 1) ** 2)), 16, 1, .9)
    across(g, "MireWood", -8.6, 8.6, 1.4, 18.4, .9, .7, 5, 0, 3)
    for i in range(9):                                                                              # 풍경: 길이가 다른 쇠 대롱. 둘은 떨어졌다
        x = -5.6 + i * 1.4
        l = 3.2 + 2.6 * math.sin(PI * i / 8)
        if i in (2, 6):
            C.tube(g, "MireRope", I4, [(x, 1.4, 18), (x + .1, 1.3, 16.2)], .05, .05, 5)
            C.tube(g, "MireIron", I4, [(x - 1, -3.4 - i * .2, .32), (x + l - 1, -4.6 + i * .1, .32)], .3, .3, 12)
            continue
        C.tube(g, "MireRope", I4, [(x, 1.4, 18), (x, 1.4, 16.8)], .05, .05, 5)
        W.turn(g, "MireIron", AT(x, 1.4, 16.8 - l), [(.3, 0), (.34, .05), (.34, l - .1), (.26, l), (.05, l)], 12)
        W.sheet(g, "ClothGreen", lambda u, v, x=x, l=l: V((x + (u - .5) * .5, 1.4 + .12 * math.sin(v * 5 + x), 16.6 - l - 1.9 * v)), 2, 6, .05)
    for i in range(6):                                                                              # 의자
        plank(g, WOODS[i % 4], (-3.4, -2.2 + i * .82, 3.2), (3.4, -2.2 + i * .82, 3.2), .78, .4, i + 9, (0, 0, 1), 2)
    for s in (-1, 1):
        for y in (-2, 1.8):
            limb(g, "MireDark", [(s * 3, y, -.3), (s * 2.9, y, 3.1)], [.44, .38], 10, .05, y, 4)
        limb(g, "MireDark", [(s * 3.2, 1.9, 3), (s * 3.4, 2.4, 7), (s * 2.6, 2.7, 10.4)], [.42, .38, .26], 11, .05, s, 5)
        limb(g, "MireWood", [(s * 3.2, -2.0, 3.2), (s * 3.6, -1.9, 5.4), (s * 3.4, 2.2, 5.8)], [.3, .32, .28], 10, .04, s + 4, 5)
    for i in range(7):
        x = -2.4 + i * .8
        limb(g, "BarkPale", [(x, 2.0, 3.2), (x * 1.05, 2.5, 7), (x * .84, 2.7, 10.4 - abs(i - 3) * .3)], [.17, .15, .11], 8, .04, i, 5)
    W.sheet(g, "ClothRust", lambda u, v: V((-2.6 + 5.2 * u, -2.5 + 4.2 * v, 3.62 + .14 * math.sin(u * 6 + v * 4))), 10, 8, .3)


def boards(g):
    """벽이 삼킨 집 조각(폭 10, 높이 10, 두께 1): 꺼진 창과 널. 원점 = 벽 면 바닥"""
    for i, (x, a, b, w) in enumerate(((-4.4, .6, 7.2, 1.5), (-2.8, -.4, 9.4, 1.6), (-1.1, -.4, 3.2, 1.5), (-1.1, 7.6, 10.2, 1.5), (.5, -.4, 3.1, 1.6), (.5, 7.7, 9.8, 1.6), (2.2, -.2, 9.0, 1.6), (3.8, .9, 7.6, 1.4))):
        up(g, WOODS[i % 4], x, -.35 - i % 2 * .08, a, b, w - .1, .4, i + 3, 2)
        nail(g, x, -.62 - i % 2 * .08, b - .6)
        nail(g, x, -.62 - i % 2 * .08, a + .6)
    bx(g, "Soot", -.3, -.2, 3.2, 3.2, .3, 4.4, 0)
    for x in (-2, 1.4):
        up(g, "MirePale", x, -.74, 2.8, 8.0, .5, .4, 5)
    for z in (3.0, 7.8):
        across(g, "MirePale", -2.4, 1.8, -.78, z, .5, .44, int(z))
    up(g, "MireDark", -.3, -.6, 3.2, 7.6, .24, .2, 6)
    across(g, "MireDark", -2, 1.4, -.6, 5.5, .24, .2, 6)
    across(g, "MireDark", -5, 4.4, -.75, 1.6, .7, .3, 7, .12, 2)


KIT = dict(House=face, House_Body=body, Lantern=lantern, Door_A=door(("MireDark", "MireWood", "MireDark", "MireDark"), 1), Door_B=door(("MireWood", "MirePale", "MireWood", "MireWood"), 5), Door_C=door(("MirePale", "MireWood", "MireDark", "MirePale"), 9, True),
           Boat=boat, Crate=crate, Cargo=cargo, Fungi=fungi, Toadstools=toadstools, Arch_A=arch(0), Arch_B=arch(1), Arch_C=arch(2), Root_Wall=rootwall, **{"Lake_Root_%s" % "ABCDEFGH"[i]: lakeroot(i) for i in range(8)}, Root_Foot=rootfoot, Wall_Roots=wallroots, Ceil_Roots=ceilroots, Reeds=reeds,
           Wind_Tower=tower, Laundry=laundry, Folded=folded, Stakes_A=stakes((7, 5, 8, 6), 0), Stakes_B=stakes((6, 9, 5, 7), 1), Wells=wells, Pinwheel=pinwheel, Bubbles=bubbles, Star=star, Crater=crater, Pilgrim=pilgrim, Camp=camp, Spears=spears, Banner_A=banner(58, 13, 1), Banner_B=banner(44, 11, 6), Seat=seat, Wall_Boards=boards)
PREFIX = {"D%02d" % (i + 1): "Y_" + n for i, n in enumerate(KIT)}


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if a[:1] == ["sheet"]:
        Z.KIT, Z.SHEET = KIT, "mire_kit.png"
        Z.sheet(a[1:])
    else:
        K.ship(KIT, PREFIX, "Y_", "MireKit", a)
    print("done")


if __name__ == "__main__":
    main()
