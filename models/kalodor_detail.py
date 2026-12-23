# -*- coding: utf-8 -*-
"""
kalodor_detail.py — 지열지대 바깥의 발밑과 벽 가까이를 채우는 작은 구조물 틀. (2026-12-23)

사용자: "앞으로 만들 때에는 처음부터 세세한 디테일까지 신경써서". 1~3 스터드 크기의 것 — 깨진 판석·재·자갈·마른 풀·로마 자취·살림 도구.
단위 스터드(캐릭터 키 5), 원점 = 바닥 가운데(벽에 붙는 것은 등이 y = 0), 앞 = -y. 블렌더 (x, y, z) = 로블록스 (-x, z, y).
DETAIL[이름] = 짓는 함수(g). P.kit("D_이름") 으로 놓는다. 놓는 자리·부딪히는 상자는 tools/geo_detail.py.
돌리는 법: blender -b -P models/kalodor_detail.py [-- 이름 …]  → 미리보기(STREET_OUT) + 이름이 없으면 KalodorDetail.fbx · .json(box = 로블록스 축의 크기 상자)
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import hanok_lib as L  # noqa: E402
import roman_lib as R  # noqa: E402
from kalodor_furn import bx, check, finish, lathe, points  # noqa: E402
from kalodor_street import PI, bar, chunk, drum_piece, fr, hexa, loft, wheel  # noqa: E402

T, ROT = Matrix.Translation, Matrix.Rotation
STONE = ("MarbleDark", "BasaltLight", "MarbleDark", "Basalt")
WALL = ROT(PI / 2, 4, "X")                                                                   # 바닥에 놓인 조각을 벽에 세운다(윗면이 앞을 본다)


# ---------------------------------------------------------------- 도형
def poly(r, n, rx, ry, turn=0.0):
    """깨진 조각의 윤곽: 반지름이 들쭉날쭉한 n각"""
    return [(rx * k * math.cos(turn + 2 * PI * i / n), ry * k * math.sin(turn + 2 * PI * i / n)) for i, k in ((i, r.uniform(.7, 1.08)) for i in range(n))]


def slab(g, m, x, y, z, pts, t, rz=0.0, rx=0.0, ry=0.0, M=None):
    """윤곽 pts 를 두께 t 로 세운 판(윗모서리가 닳았다)"""
    M = (M or Matrix()) @ T((x, y, z)) @ ROT(rz, 4, "Z") @ ROT(ry, 4, "Y") @ ROT(rx, 4, "X")
    c = min(.08, t * .4)
    loft(g, m, [[M @ Vector((a * k, b * k, h)) for a, b in pts] for k, h in ((.96, 0), (1, t - c), (.95, t))])


def ash(g, x, y, z, w, d, h=.2, rz=0.0, m="Sand"):
    """얇게 쌓인 재: 둘레가 들쭉날쭉한 낮은 더미"""
    p = poly(random.Random(int(w * 97 + d * 31)), 10, w * .56, d * .56, rz)
    loft(g, m, [[(x + a * k, y + b * k, z + e) for a, b in p] for k, e in ((1, -.08), (.72, h * .62), (.36, h))])


def pebbles(g, r, n, rx, ry, lo=.16, hi=.5, mats=STONE, x=0.0, y=0.0):
    """자갈: 가운데로 갈수록 크다"""
    for i in range(n):
        a, q = 2.4 * i, math.sqrt((i + .5) / n)
        w = (lo + (hi - lo) * (1 - q)) * r.uniform(.8, 1.25)
        fr(g, mats[i % len(mats)], x + rx * q * math.cos(a), y + ry * q * math.sin(a), -.08, w, w * r.uniform(.7, 1), w * r.uniform(.5, .8) + .08, w * .6, w * .5, rz=r.uniform(0, 3))


def tuft(g, r, x, y, n, h, spread=.35, mats=("Garden", "Garden", "Bread", "Herb")):
    """각진 풀포기: 뾰족한 잎이 밖으로 벌어진다"""
    for i in range(n):
        a, k, q = 2 * PI * i / n + r.uniform(-.3, .3), h * r.uniform(.55, 1.05), spread * r.uniform(.2, .6)
        fr(g, mats[i % len(mats)], x + q * math.cos(a), y + q * math.sin(a), -.06, .17, .07, k * .6, .15, .06, .0, -k * .16, a + PI / 2)
        fr(g, mats[i % len(mats)], x + (q + k * .16) * math.cos(a), y + (q + k * .16) * math.sin(a), k * .6 - .07, .15, .06, k * .45, .02, .02, .0, -k * .26, a + PI / 2)


def twig(g, m, a, v, ln, w, r, deep=2):
    """꺾이며 갈라지는 가지. 끝점들을 돌려준다"""
    v = Vector(v).normalized()
    b = Vector(a) + v * ln
    chunk(g, m, a, b, w, w * .62, 4, r.uniform(0, 3))
    if not deep:
        return [b]
    out = []
    for s in (-1, 1):
        q = v + Vector((r.uniform(.25, .7) * s, r.uniform(-.5, .5), r.uniform(-.05, .5)))
        out += twig(g, m, b - v * w * .5, q, ln * r.uniform(.55, .78), w * .6, r, deep - 1)
    return out


# ---------------------------------------------------------------- 땅
def slab_shards(g, k):
    """깨진 판석 조각 무리"""
    r = random.Random(k)
    for i, (x, y, w, d) in enumerate(((-1.3, .5, 1.3, 1.0), (1.0, .8, 1.15, .9), (.2, -1.0, 1.2, .8)) if k % 2 else ((-1.6, -.2, 1.1, 1.3), (.5, .2, 1.5, 1.0), (2.2, -.7, .8, .8))):
        slab(g, STONE[i], x, y, -.1, poly(r, 6, w, d, i), .4 + .07 * i, 0, .05 * (i - 1), .04)
    for i in range(9):                                                                       # 가장자리에서 떨어져 나간 잔조각
        a, q = i * .72 + k, 2.0 + .5 * (i % 3)
        slab(g, STONE[(i + k) % 4], q * 1.15 * math.cos(a), q * .85 * math.sin(a), -.07, poly(r, 5, .24 + .08 * (i % 4), .2 + .07 * (i % 3), i), .2 + .05 * (i % 3), 0, r.uniform(-.16, .16), r.uniform(-.16, .16))
    pebbles(g, r, 14, 2.6, 2.0, .1, .22)
    ash(g, -.2, .1, -.02, 2.6, 1.6, .16, .4)


def slab_heave(g):
    """갈라져 들뜬 판: 두 판이 서로 밀어 올리고, 틈에 그을음과 풀"""
    r = random.Random(5)
    slab(g, "MarbleDark", -1.7, 0, -.1, [(-1.9, -1.7), (1.5, -1.9), (1.8, -.4), (1.45, .3), (1.8, 1.6), (-1.5, 1.8), (-2.0, .5)], .5, 0, 0, -.3)
    slab(g, "BasaltLight", 1.8, .15, -.1, [(-1.7, -1.5), (-1.3, -.3), (-1.75, .5), (-1.4, 1.7), (1.6, 1.4), (1.9, -.6), (1.2, -1.7)], .5, 0, .06, .22)
    fr(g, "Soot", 0, 0, -.12, .9, 3.0, .5, .5, 2.4)
    for x, y, w, z, m in ((.1, -1.7, .7, .1, "MarbleDark"), (-.2, 1.5, .6, .1, "Basalt"), (.15, .5, .5, .5, "BasaltLight")):
        fr(g, m, x, y, z - .1, w, w * .8, w * .7, w * .6, w * .5, rz=y)
    slab(g, "Basalt", 3.6, -1.5, -.08, poly(r, 5, .8, .6), .3, 0, .1)
    tuft(g, r, .1, -.7, 9, .9, .3)
    tuft(g, r, -.1, 1.0, 7, .7, .3)
    ash(g, -2.6, .4, .06, 1.5, 1.8, .2, .1)
    pebbles(g, r, 12, 1.2, .8, .1, .26, x=.2, y=-2.2)


def ash_drift(g, k):
    """바람이 벽 밑에 쌓은 재: 등이 벽(y = 0). 폭 8.6. 가 = 가운데가 높다, 나 = 한쪽으로 몰렸다"""
    r = random.Random(k)
    n, rings = 9, []
    for i in range(n):
        u = i / (n - 1)
        q = math.sin(PI * (.08 + .84 * (u if k == 1 else u ** .5))) * r.uniform(.72, 1.12) * (1 if k == 1 else .8)
        x = -4.3 + 8.6 * u
        rings.append([(x, 0, -.15), (x, 0, .1 + 1.35 * q), (x + .1, -.55 * q, .08 + 1.12 * q), (x - .1, -1.35 * q, .5 * q), (x, -2.3 * q - .2, .12 * q), (x, -2.7 * q - .3, -.15)])
    loft(g, "Sand", rings)
    for x, y, z, w in ((-2.1, -.9, .55, .5), (.6, -1.6, .2, .7), (2.3, -.7, .6, .42), (-.7, -2.2, 0, .4), (3.1, -1.4, 0, .5)):   # 재에 반쯤 묻힌 돌
        fr(g, STONE[int(w * 10) % 4], x, y, z - .15, w, w * .8, w * .8, w * .6, w * .4, rz=x)
    bar(g, "Soot", (1.0, -.9, .5), (2.0, -1.9, .75), .13)
    bar(g, "Soot", (1.6, -1.5, .66), (1.9, -1.3, 1.15), .08)


def ash_heap(g):
    """재 더미 둘과 덜 탄 숯"""
    r = random.Random(8)
    for x, y, s in ((-.7, 0, 1.0), (1.7, .6, .6)):
        loft(g, "Sand", [[(x + a * k * s, y + b * k * s, z * s) for a, b in poly(random.Random(i + 3), 9, 1, 1)] for i, (k, z) in enumerate(((2.1, -.1), (1.75, .28), (1.05, .8), (.45, 1.2)))])
    for i in range(9):
        a = i * 2.4
        q = .6 + .2 * i
        chunk(g, "Soot", (q * math.cos(a) - .4, q * math.sin(a), .22 if i > 4 else .7), (q * math.cos(a) + r.uniform(-.5, .5), q * math.sin(a) + r.uniform(.2, .6), .3 if i > 4 else .95), .13, .1, 4, i)
    pebbles(g, r, 10, 2.8, 2.2, .1, .2, ("Soot", "Basalt"))


def gravel(g, k):
    r = random.Random(k)
    pebbles(g, r, 34, 2.7, 1.9, .16, .66 if k % 2 else .46)
    pebbles(g, r, 8, .8, .6, .2, .5, x=2.3, y=1.4)
    ash(g, .4, -.2, -.06, 3.0, 2.0, .14, .3)


def obsid(g, k):
    """흑요석 조각: 땅에서 비스듬히 솟은 날 + 둘레에 깨진 것"""
    r = random.Random(k)
    for x, y, w, h, dx, dy, rz in ((0, 0, .8, 2.1, .5, .1, .2), (.6, .35, .55, 1.4, .5, .3, 1.1), (-.6, .2, .6, 1.2, -.5, .1, .6), (-.1, -.55, .5, .85, -.1, -.4, 2.0), (.9, -.4, .4, .7, .4, -.2, .3)):
        h *= 1 if k % 2 else .72
        fr(g, "Soot", x, y, -.2, w, w * .62, h * .66, w * .8, w * .44, dx * .5, dy * .5, rz)
        c, s = math.cos(rz), math.sin(rz)
        fr(g, "Soot", x + dx * .5 * c - dy * .5 * s, y + dx * .5 * s + dy * .5 * c, h * .66 - .22, w * .8, w * .44, h * .45, .04, .1, dx * .6, dy * .6, rz)
    for i in range(10):
        a, q = i * .63, 1.3 + .35 * (i % 3)
        slab(g, "Soot" if i % 3 else "Basalt", q * math.cos(a), q * math.sin(a), -.05, poly(r, 4, .3, .14, i), .14, r.uniform(0, 3), r.uniform(-.3, .3))
    slab(g, "Basalt", 0, 0, -.1, poly(r, 8, 1.35, 1.1), .24)


def sulfur(g):
    """유황 결정: 굳은 껍질과 그 위에 돋은 모난 결정"""
    r = random.Random(4)
    for x, y, a, b, t in ((0, 0, 1.8, 1.3, .22), (-.5, .2, 1.1, .8, .42), (1.5, .8, .7, .6, .18), (-1.7, -.8, .6, .5, .16)):
        slab(g, "Bread" if t < .2 else "Parchment", x, y, -.08, poly(r, 8, a, b, a), t)
    for i in range(15):
        a, q = i * 2.4, .3 + .085 * i
        h = .75 - .035 * i
        fr(g, "Parchment" if i % 3 else "Bread", q * math.cos(a) - .3, q * .8 * math.sin(a) + .1, .1, .22, .2, h, .07, .06, .12 * math.cos(a), .12 * math.sin(a), a)
    pebbles(g, r, 9, 2.4, 1.8, .1, .18, ("Bread", "Basalt"))


def lava_rope(g, k):
    """밧줄 용암: 밀리며 주름진 채 굳은 혀. 앞(-y)으로 흘렀다. 가 = 큰 혀 하나, 나 = 겹쳐 흐른 혀 둘"""
    def lobe(t, seed, n):
        r = random.Random(seed)
        w = [r.uniform(.94, 1.06) for _ in range(12)]
        loft(t, "Basalt", [[(a * q, b * q - .3, z) for a, b in poly(random.Random(seed), 12, .5 + .5 * n, .3 + .47 * n)] for q, z in ((1.1, -.12), (.98, .12), (.7, .3))])
        for j in range(n):                                                                   # 주름: 앞으로 갈수록 성기고 낮다
            q, m = .55 + .47 * j, 7 + j
            a0, a1 = -PI * (1.0 - .035 * j + r.uniform(-.05, .02)), -PI * (.0 + .035 * j + r.uniform(-.02, .05))
            p = [(q * 1.1 * w[(i + j) % 12] * math.cos(a0 + (a1 - a0) * i / m), .9 + q * .98 * w[(i + j + 4) % 12] * math.sin(a0 + (a1 - a0) * i / m), .56 - .065 * j + r.uniform(-.03, .03)) for i in range(m + 1)]
            for i in range(m):
                d = (Vector(p[i + 1]) - Vector(p[i])).normalized() * .1
                e = .3 * (.55 if i in (0, m - 1) else 1)
                chunk(t, ("BasaltLight", "Basalt", "Basalt", "Soot")[j % 4], Vector(p[i]) - d, Vector(p[i + 1]) + d, e, e * r.uniform(.85, 1.1), 6, .5 * i)
    if k == 1:
        lobe(g, 1, 6)
    else:
        L.transformed(g, T((-1.3, .5, 0)) @ ROT(-.5, 4, "Z"), lambda t: lobe(t, 4, 4))
        L.transformed(g, T((1.4, -.4, .06)) @ ROT(.35, 4, "Z"), lambda t: lobe(t, 9, 4))
    pebbles(g, random.Random(k), 10, 3.3, 2.7, .12, .24, ("Basalt", "Soot"))


def lava_blob(g):
    """식은 용암 방울: 떨어지며 납작해진 덩이 여섯"""
    for i, (x, y, s, h) in enumerate(((0, 0, 1.0, .75), (1.6, .5, .6, .5), (-1.3, .7, .7, .45), (.7, -1.3, .5, .42), (-1.0, -1.1, .42, .3), (2.2, -.8, .34, .26))):
        p = [poly(random.Random(i * 5 + j), 8, 1, .85, i) for j in range(4)]
        loft(g, ("Basalt", "Soot", "BasaltLight")[i % 3], [[(x + a * q * s, y + b * q * s, z * h) for a, b in p[j]] for j, (q, z) in enumerate(((1.1, -.15), (1.0, .4), (.66, .85), (.26, 1.1)))], .06)
    for x, y, a in ((.9, .3, .3), (-.7, .4, 2.6), (.4, -.8, -1.1)):                           # 사이를 잇는 가는 줄기
        chunk(g, "Soot", (x - .4 * math.cos(a), y - .4 * math.sin(a), .1), (x + .5 * math.cos(a), y + .5 * math.sin(a), .08), .16, .1, 4)


# ---------------------------------------------------------------- 마른 풀·관목
def bush_burnt(g):
    """불탄 덤불: 가지만 남았다. 높이 3.2"""
    r = random.Random(12)
    for i in range(6):
        a = 2 * PI * i / 6 + .3
        twig(g, "Soot" if i % 3 else "Wood", (.18 * math.cos(a), .18 * math.sin(a), -.15), (.62 * math.cos(a), .62 * math.sin(a), 1), 1.05 + .15 * (i % 3), .13, r)
    ash(g, 0, 0, -.02, 2.2, 1.8, .2, .4)
    for i in range(5):
        chunk(g, "Soot", (1.2 * math.cos(i * 1.4), 1.0 * math.sin(i * 1.4), .05), (1.2 * math.cos(i * 1.4) + .7, 1.0 * math.sin(i * 1.4) + .3, .1), .07, .04, 4, i)


def bush_ash(g):
    """재를 뒤집어쓴 관목: 각진 잎 덩이가 가지 끝마다. 높이 2.8"""
    r = random.Random(21)
    for i in range(6):
        a = 2 * PI * i / 6
        for j, e in enumerate(twig(g, "Wood", (.15 * math.cos(a), .15 * math.sin(a), -.15), (.85 * math.cos(a), .85 * math.sin(a), 1), .95 + .16 * (i % 2), .12, r, 1)):
            w = r.uniform(.75, 1.1)
            fr(g, "Garden" if (i + j) % 2 else "Herb", e.x, e.y, e.z - .35, w * .7, w * .6, w * .5, w, w * .85, rz=a + j)
            fr(g, "Garden" if (i + j) % 2 else "Herb", e.x, e.y, e.z - .36 + w * .5, w, w * .85, w * .34, w * .5, w * .4, .05, 0, a + j)
            if (i + j) % 3:
                fr(g, "Sand", e.x, e.y, e.z - .1 + w * .5, w * .66, w * .56, .14, w * .3, w * .3, .05, 0, a + j)
    ash(g, .2, -.1, -.02, 2.4, 2.0, .16, .2)


def grass(g, k):
    """재 묻은 풀포기 셋"""
    r = random.Random(k)
    for x, y, n, h in ((-.7, .1, 13, 1.5), (.6, .5, 10, 1.15), (.4, -.7, 9, .85)) if k % 2 else ((0, 0, 14, 1.2), (-1.2, .6, 8, .8), (1.3, -.3, 9, .95), (.5, 1.0, 6, .6)):
        tuft(g, r, x, y, n, h)
        ash(g, x, y, -.02, 1.1, 1.0, .16, h)
    pebbles(g, r, 7, 1.7, 1.3, .1, .2)


def grass_crack(g):
    """땅의 금을 따라 줄지어 난 마른 풀. 길이 7"""
    r = random.Random(9)
    p = [(-3.5, .2), (-2.3, -.25), (-1.1, .2), (.2, -.1), (1.2, .35), (2.4, -.1), (3.5, .15)]
    for i, (a, b) in enumerate(zip(p, p[1:])):
        w = .1 + .05 * (3 - abs(i - 2.5))
        hexa(g, "Soot", [(a[0], a[1] - w, -.15), (b[0] + .05, b[1] - w, -.15), (b[0] + .05, b[1] + w, -.15), (a[0], a[1] + w, -.15)], [(a[0], a[1] - w * .8, .05), (b[0] + .05, b[1] - w * .8, .05), (b[0] + .05, b[1] + w * .8, .05), (a[0], a[1] + w * .8, .05)])
        slab(g, STONE[i % 3], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + (.5 if i % 2 else -.5), -.1, poly(r, 5, .5, .26, i), .22, 0, .1 if i % 2 else -.1)
    for i, (x, y) in enumerate(p[1:-1]):
        tuft(g, r, x + .3, y, 6 + i % 3 * 2, .65 + .2 * (i % 3), .22)


def stump(g):
    """그을린 그루터기: 쪼개진 윗면과 뿌리 넷. 높이 2.3"""
    chunk(g, "Soot", (0, 0, -.3), (.05, .05, 1.7), 1.05, .82, 8, .4, .7)
    chunk(g, "Wood", (.05, .05, 1.2), (.05, .05, 1.75), .6, .55, 7, .2, .25)
    for i, (a, ln) in enumerate(((.2, 2.3), (1.7, 1.9), (3.1, 2.4), (4.6, 2.0))):
        c, s = math.cos(a), math.sin(a)
        chunk(g, "Soot", (.5 * c, .5 * s, .55), (1.3 * c, 1.3 * s, .2), .36, .27, 5, i)
        chunk(g, "Soot", (1.2 * c, 1.2 * s, .24), (ln * math.cos(a + .25), ln * math.sin(a + .25), -.12), .27, .12, 5, i + 1)
    for k in range(7):                                                                       # 들뜬 껍질
        a = k * .9 + .2
        bar(g, "Basalt", (.95 * math.cos(a), .95 * math.sin(a), .15 + .1 * (k % 3)), (.88 * math.cos(a), .88 * math.sin(a), 1.2 + .12 * (k % 3)), .3, .16)
    ash(g, 1.1, -1.1, -.02, 1.3, 1.0, .16, .4)
    fr(g, "Sand", -.1, .1, 1.66, .8, .6, .16, .4, .3, rz=.3)


def root(g):
    """땅 위로 드러난 뿌리: 세 가닥이 솟았다 다시 들어간다. 길이 7.6"""
    for i, (pts, w) in enumerate((([(-3.7, .4, -.35), (-2.4, .1, .32), (-.6, .3, .5), (1.2, -.2, .3), (2.6, .2, .36), (3.8, .1, -.3)], .34), ([(-.7, .3, .4), (.4, 1.1, .34), (1.5, 1.4, .12), (2.4, 2.0, -.3)], .22), ([(-1.9, .1, .3), (-1.2, -.9, .3), (-.1, -1.5, .16), (.7, -1.6, -.3)], .2))):
        for j, (a, b) in enumerate(zip(pts, pts[1:])):
            chunk(g, "Soot" if (i + j) % 2 else "Wood", a, b, w * (1 - .1 * j), w * (.9 - .1 * j), 5, i + j)
    pebbles(g, random.Random(3), 10, 3.0, 1.4, .12, .3)
    ash(g, -1.2, .7, -.03, 2.0, 1.0, .18, .2)


# ---------------------------------------------------------------- 로마 자취
def drum_half(g):
    """반쯤 묻힌 기둥 토막과 떨어진 조각"""
    L.transformed(g, T((0, .2, -.62)) @ ROT(.06, 4, "Y"), lambda t: drum_piece(t, 0, 0, 3.6, .1, 1.2))
    r = random.Random(2)
    for x, y, w in ((-.6, -1.5, .7), (1.2, -1.7, .5), (2.4, -.5, .45), (-1.9, -1.2, .4)):
        slab(g, "Marble", x, y, -.08, poly(r, 5, w, w * .7), w * .5, 0, .2, .1)
    pebbles(g, r, 10, 2.6, 1.8, .1, .24, ("Marble", "MarbleDark"))
    tuft(g, r, -1.9, .9, 8, .8, .25)


def capital(g):
    """뒤집혀 땅에 박힌 기둥머리: 모난 잎이 두 줄, 한 귀는 깨져 옆에 떨어졌다"""
    def body(t):
        lathe(t, "Marble", 0, 0, 0, [(.95, 0), (1.02, .12), (.92, .24), (.96, .9), (1.25, 1.35)], 10)
        for j, (n, z, h, q) in enumerate(((8, .24, .62, .98), (8, .66, .7, 1.04))):
            for k in range(n):
                a = 2 * PI * k / n + j * PI / 8
                fr(t, "Marble", q * math.cos(a), q * math.sin(a), z, .16, .46, h * .7, .2, .4, .1, 0, a)
                fr(t, "Marble", (q + .1) * math.cos(a), (q + .1) * math.sin(a), z + h * .66, .22, .4, h * .34, .24, .16, .2, 0, a)
        slab(t, "MarbleDark", 0, 0, 1.34, [(-1.55, -1.55), (0, -1.3), (1.55, -1.55), (1.3, 0), (1.55, 1.5), (.2, 1.3), (-.7, 1.35), (-1.3, .5)], .42)
    L.transformed(g, T((0, 0, 1.45)) @ ROT(PI * .86, 4, "X") @ ROT(.4, 4, "Z"), body)
    r = random.Random(6)
    for x, y, w in ((1.9, -.9, .6), (-1.8, -1.0, .42), (1.7, 1.0, .36)):
        slab(g, "MarbleDark", x, y, -.08, poly(r, 5, w, w * .8), w * .6, 0, .2)
    pebbles(g, r, 8, 2.1, 1.7, .1, .22, ("Marble", "MarbleDark"))


def tiles(g, k):
    """기와 조각 더미: 턱 있는 암키와와 각진 수키와"""
    r = random.Random(k)

    def flat(t):
        bx(t, "Tile", 0, 0, 0, 1.3, 1.7, .14, .03)
        for s in (-1, 1):
            bx(t, "Tile", s * .58, 0, .12, .14, 1.68, .16, .03)

    def cap(t):
        q = [(.36 * math.cos(PI * i / 4), .36 * math.sin(PI * i / 4)) for i in range(5)]
        loft(t, "Tile", [[(a, y, b) for a, b in q + [(-.22, 0), (0, .2), (.22, 0)]] for y in (-.8, .8)])
    for i in range(13):
        a, q = i * 2.4, .13 * i
        x, y = q * 1.4 * math.cos(a), q * math.sin(a)
        z = max(.02, .95 - q * .62) if k % 2 else max(.02, .55 - q * .4)
        L.transformed(g, T((x, y, z)) @ ROT(a, 4, "Z") @ ROT(r.uniform(.1, .45), 4, "X") @ ROT(r.uniform(-.3, .3), 4, "Y"), cap if i % 3 == 1 else flat)
    fr(g, "Brick", 0, 0, -.1, 2.4, 1.9, .9 if k % 2 else .5, 1.0, .8, rz=.3)
    for i in range(9):
        slab(g, "Tile", 2.3 * math.cos(i * .7), 1.7 * math.sin(i * .7), -.05, poly(r, 4, .3, .22, i), .13, 0, r.uniform(-.2, .2))


def brick_stub(g, k):
    """부서진 벽돌 턱: 어긋나게 쌓은 줄이 층층이 무너졌다. 길이 6.4"""
    r = random.Random(k)
    top = (7, 8, 6, 5, 5, 3, 2, 1) if k % 2 else (3, 4, 4, 2, 3, 5, 6, 4)
    for i in range(8):
        for j in range(-1, 9):
            x = -3.2 + .8 * j + (.4 if i % 2 else 0) + .4
            c = min(7, max(0, j))
            if i >= top[c] or abs(x) > 3.3:
                continue
            for s in (-1, 1):
                bx(g, "Brick" if (i * 3 + j) % 7 else "Terracotta", x + r.uniform(-.02, .02), s * .38, -.2 + .34 * i, .76, .7, .3, .03, rz=r.uniform(-.02, .02))
    for j in range(8):
        fr(g, "MarbleDark", -2.8 + .8 * j, 0, -.2, .82, 1.3, .34 * top[j] - .12, .76, 1.2)                # 줄눈(속)
    for x, y, rz in ((-2.2, -1.4, .4), (-1.0, -1.8, 1.3), (.6, -1.3, 2.2), (1.9, -1.7, .1), (3.0, -.9, .9), (2.4, 1.2, .5), (-.4, 1.4, 1.7)):
        bx(g, "Brick", x, y, -.05, .76, .42, .3, .03, rx=.1, rz=rz)
    pebbles(g, r, 12, 3.4, 1.8, .1, .26, ("Brick", "MarbleDark"))
    ash(g, .4, -1.0, -.03, 3.4, 1.0, .22, .05)


def jar_shards(g):
    """깨진 항아리: 반만 남은 배, 떨어진 목, 흩어진 조각"""
    prof = [(.5, 0), (1.0, .55), (1.18, 1.2), (.98, 1.8)]
    for k in range(9):
        a, b = 2 * PI * k / 9, 2 * PI * (k + 1) / 9 - .01
        for i in range(3 if k < 4 else (2 if k < 6 else 1)):
            q = [[((rr - o) * math.cos(c), (rr - o) * math.sin(c), z - .1) for o, c in ((.13, a), (0, a), (0, b), (.13, b))] for rr, z in (prof[i], prof[i + 1])]
            hexa(g, "Terracotta" if i != 1 else "Brick", *q)
    slab(g, "Terracotta", 0, 0, -.1, poly(random.Random(1), 9, .55, .55), .14)
    M = T((2.0, -.8, .34)) @ ROT(1.45, 4, "Y") @ ROT(.3, 4, "X")
    L.transformed(g, M, lambda t: (lathe(t, "Terracotta", 0, 0, 0, [(.42, 0), (.32, .2), (.3, .7), (.46, .82), (.46, 1.0), (.3, 1.0)], 9), bar(t, "Terracotta", (.3, 0, .7), (.66, 0, .4), .14, .2)))
    r = random.Random(14)
    for i in range(12):
        a, q = i * .55, 1.5 + .42 * (i % 3)
        slab(g, "Terracotta" if i % 3 else "Brick", q * math.cos(a), q * math.sin(a) * .85, -.05, poly(r, 4, .36, .24, i), .13, 0, r.uniform(-.35, .35), r.uniform(-.3, .3))
    ash(g, .1, -.1, .02, 1.9, 1.7, .2, .2, "Soot")


def mosaic(g):
    """모자이크가 남은 바닥 조각: 두 줄 테와 마름모, 귀퉁이는 뜯겨 나갔다. 6.4 × 4.8"""
    r = random.Random(33)
    slab(g, "Travertine", 0, 0, -.2, [(-3.2, -2.3), (-.6, -2.5), (2.0, -2.3), (3.3, -1.5), (3.1, .6), (2.4, 2.3), (-1.2, 2.45), (-2.5, 1.9), (-3.3, .7)], .3)
    for i in range(19):
        for j in range(14):
            u, v = i - 9, j - 6.5
            if (u / 9.8) ** 4 + (v / 7.3) ** 4 > 1 - .1 * ((i * 7 + j * 5) % 3) or (i * 13 + j * 29) % 17 == 0 or (u > 4.5 and v > 1.5 and (i + j) % 3):
                continue
            e = min(8 - abs(u), 5.5 - abs(v))
            d = abs(u) * .8 + abs(v)
            m = "Basalt" if e <= 0 else "Marble" if e == 1 else "Porphyry" if e == 2 and i % 2 else "Porphyry" if d < 1.8 else "Marble" if d < 3 else "Basalt" if d < 4 else "Bread" if (i + j) % 2 else "Marble"
            g[m].obox(u * .32, v * .32, .11 + r.uniform(0, .02), .28, .28, .06, rz=r.uniform(-.05, .05))
    pebbles(g, r, 12, 3.3, 2.5, .08, .16, ("Marble", "Basalt", "Porphyry"), y=0)
    ash(g, 2.2, 1.4, .06, 1.6, 1.4, .14, .3)


def inscription(g):
    """비문 조각: 테 두른 돌판이 부러져 벽돌에 기대 있다(글자 대신 얕은 홈)"""
    def face(t):
        slab(t, "Marble", 0, 0, 0, [(-1.7, -1.2), (1.6, -1.2), (1.75, .3), (1.1, .6), (.8, 1.5), (-.2, 1.25), (-1.0, 1.7), (-1.75, 1.4)], .42)
        for a, b, w, d in ((0, -1.02, 3.1, .14), (-1.55, .1, .14, 2.2), (1.5, -.5, .14, 1.0)):
            bx(t, "MarbleDark", a, b, .4, w, d, .09, .02)
        for i, y in enumerate((.75, .22, -.3, -.76)):                                         # 새긴 줄: 길고 짧은 홈
            x = -1.3
            while x < (.5, .75, 1.2, 1.2)[i]:
                k = (int(x * 10) * 7 + i * 3) % 5
                bx(t, "Soot", x, y, .4, .07 if k < 3 else .24, .34 if k < 3 else .07, .05, 0)
                x += (.2, .26, .17, .34, .3)[k]
    L.transformed(g, T((0, -.1, .1)) @ ROT(1.0, 4, "X") @ T((0, 1.2, -.2)), face)
    for x, y, w, d, h, rz in ((-.5, 1.0, 1.3, .8, .8, .2), (.8, 1.2, 1.0, .8, .6, -.4)):
        fr(g, "MarbleDark", x, y, -.1, w, d, h, w * .8, d * .8, rz=rz)
    r = random.Random(17)
    for x, y, w in ((1.8, -.7, .6), (-1.7, -.8, .45), (2.2, .4, .35)):
        slab(g, "Marble", x, y, -.06, poly(r, 5, w, w * .7), .32, 0, .12)
    pebbles(g, r, 9, 2.2, 1.4, .1, .2, ("Marble", "MarbleDark"))


# ---------------------------------------------------------------- 마을 길
def drain(g, ln=6.4):
    """배수 도랑과 쇠살: 길턱 돌 두 줄 사이. 길이 방향 = x"""
    bx(g, "Soot", 0, 0, -.3, ln - .1, 1.5, .36, 0)
    n = 4
    for s in (-1, 1):
        for i in range(n):
            bx(g, STONE[(i + (s > 0)) % 3], -ln / 2 + ln * (i + .5) / n, s * 1.02, -.3, ln / n - .07, .66, .58 + .05 * ((i * 3 + s) % 3), .07, rz=.02 * (i % 3 - 1))
    for i in range(15):
        x = -ln / 2 + .4 + (ln - .8) * i / 14
        if i != 9:
            bx(g, "Iron", x, 0, .1, .14, 1.56, .12, 0, rz=.35 if i == 8 else 0)
    for y in (-.42, .42):
        bx(g, "Iron", 0, y, .15, ln - .3, .12, .12, 0)
    r = random.Random(3)
    tuft(g, r, 1.35, 0, 7, .7, .2)
    ash(g, -1.6, -.9, .16, 1.7, .8, .18, .1)
    slab(g, "Tile", .9, .3, .2, poly(r, 5, .3, .24), .1)


def curb(g):
    """길턱 돌 여섯: 하나는 밀려나고 하나는 깨졌다. 길이 8.4"""
    r = random.Random(30)
    for i, (w, h, y, rz, rx) in enumerate(((1.5, .66, 0, 0, 0), (1.3, .6, .03, .01, .02), (1.6, .7, 0, -.01, 0), (1.2, .5, -.28, .16, -.1), (1.4, .64, .02, 0, 0), (1.1, .4, .05, -.05, .05))):
        x = -4.2 + sum((1.5, 1.3, 1.6, 1.2, 1.4, 1.1)[:i]) + w / 2 + .06 * i
        bx(g, STONE[i % 3], x, y, -.3, w - .06, .95, h + .3, .1, rx=rx, rz=rz)
        if i in (0, 2, 4):
            ash(g, x + .1, y + .1, h - .04, w * .6, .5, .1, .1)
    tuft(g, r, .95, -.75, 8, .75, .22)
    tuft(g, r, -2.75, -.62, 6, .55, .18)
    pebbles(g, r, 12, 4.0, .9, .1, .26, y=-.6)


def water_butt(g):
    """빗물 받는 통과 두레박: 뚜껑은 옆에 기댔다"""
    n = 10
    for i in range(n):
        a, b = 2 * PI * i / n + .015, 2 * PI * (i + 1) / n - .015
        p = [[(rr * math.cos(c), rr * math.sin(c), z) for rr, c in ((q - .18, a), (q, a), (q, b), (q - .18, b))] for z, q in ((0, 1.12), (1.5, 1.34), (3.1, 1.2 + .02 * (i % 3)))]
        for u, v in zip(p, p[1:]):
            hexa(g, "Wood" if i % 2 else "WoodLight", u, v)
    lathe(g, "HotWater", 0, 0, .1, [(1.0, 0), (1.0, 2.55)], 10)
    for z, q in ((.35, 1.2), (1.4, 1.36), (2.6, 1.27)):
        for i in range(n):
            a, b = 2 * PI * i / n, 2 * PI * (i + 1) / n
            hexa(g, "Iron", *[[(rr * math.cos(c), rr * math.sin(c), zz) for rr, c in ((q - .06, a), (q + .03, a), (q + .03, b), (q - .06, b))] for zz in (z, z + .24)])
    bar(g, "WoodLight", (-.9, -.5, 3.25), (1.1, .3, 3.2), .16)                                   # 걸쳐 둔 국자
    fr(g, "Wood", 1.2, .34, 2.95, .5, .5, .4, .6, .6)
    for i in range(8):                                                                          # 두레박
        a, b = 2 * PI * i / 8 + .02, 2 * PI * (i + 1) / 8 - .02
        hexa(g, "WoodLight" if i % 2 else "Wood", *[[(2.1 + rr * math.cos(c), -.9 + rr * math.sin(c), z) for rr, c in ((q - .1, a), (q, a), (q, b), (q - .1, b))] for z, q in ((0, .5), (1.05, .64))])
    lathe(g, "Wood", 2.1, -.9, .06, [(.46, 0), (.46, .1)], 8)
    lathe(g, "Iron", 2.1, -.9, .7, [(.58, 0), (.63, .14)], 8)
    bar(g, "Iron", (1.5, -.9, 1.0), (1.75, -.9, 1.6), .07)
    bar(g, "Iron", (1.75, -.9, 1.58), (2.45, -.9, 1.58), .07)
    bar(g, "Iron", (2.45, -.9, 1.6), (2.7, -.9, 1.0), .07)
    L.transformed(g, T((-1.75, -.5, 1.02)) @ ROT(-.32, 4, "Y") @ ROT(PI / 2, 4, "Y"), lambda t: (lathe(t, "WoodLight", 0, 0, -.08, [(1.05, 0), (1.05, .16)], 10), bx(t, "Wood", 0, 0, -.22, .3, 1.8, .16, .02)))
    ash(g, 1.0, -1.3, 0, 2.6, 1.7, .05, .1, "Soot")                                  # 젖은 자리


def laundry(g):
    """빨랫줄: 기둥 둘, 처진 줄, 천 넷, 바구니. 폭 11.4, 천 밑 높이 2.6"""
    for s in (-1, 1):
        chunk(g, "Wood", (s * 5.4, 0, -.5), (s * 5.55, 0, 7.9), .24, .19, 6, s)
        bar(g, "Wood", (s * 5.5 - .8, 0, 7.4), (s * 5.5 + .8, 0, 7.4), .2)
        for a in (-1, 1):
            fr(g, "BasaltLight", s * 5.4 + .4 * a, .3 * a, -.1, .7, .6, .5, .5, .4, rz=a)
    sag = lambda x: 7.4 - .9 * (1 - (x / 5.5) ** 2)
    for i in range(8):
        a, b = -5.5 + 11 * i / 8, -5.5 + 11 * (i + 1) / 8
        bar(g, "Leather", (a, 0, sag(a)), (b, 0, sag(b)), .08)
    for x0, x1, h, m in ((-4.8, -2.7, 3.4, "Linen"), (-2.2, -.9, 2.3, "Fabric"), (-.3, 2.2, 3.7, "FabricBlue"), (2.8, 4.7, 3.0, "Linen")):
        n = 5
        for i in range(n):                                                                       # 주름진 폭
            a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            f, e, z0, z1 = .1 * (-1) ** i, .1 * (-1) ** (i + 1), sag(a), sag(b)
            k0, k1 = h - .16 * (i % 2), h - .16 * ((i + 1) % 2)
            hexa(g, m, [(a, f * 1.8 - .05, z0 - k0), (b, e * 1.8 - .05, z1 - k1), (b, e * 1.8 + .05, z1 - k1), (a, f * 1.8 + .05, z0 - k0)], [(a, f - .06, z0 + .07), (b, e - .06, z1 + .07), (b, e + .06, z1 + .07), (a, f + .06, z0 + .07)])
        for x in (x0 + .2, x1 - .2):
            fr(g, "WoodLight", x, 0, sag(x) - .2, .12, .3, .5, .1, .24)
    for i in range(9):                                                                          # 바구니
        a, b = 2 * PI * i / 9, 2 * PI * (i + 1) / 9 - .03
        hexa(g, "WoodLight" if i % 2 else "Leather", *[[(3.6 + rr * math.cos(c), -1.5 + rr * math.sin(c), z) for rr, c in ((q - .1, a), (q, a), (q, b), (q - .1, b))] for z, q in ((0, .75), (1.0, .98))])
    lathe(g, "Leather", 3.6, -1.5, .05, [(.72, 0), (.72, .1)], 9)
    for x, y, w, m, rz in ((3.4, -1.6, 1.0, "Linen", .3), (3.8, -1.3, .8, "Fabric", 1.0)):
        fr(g, m, x, y, .2, w, w * .8, .95, w * .7, w * .5, .05, 0, rz)


def pot(t, r, k):
    """질그릇 화분: 테 두른 아가리, 흙, 심은 풀"""
    lathe(t, "Terracotta", 0, 0, 0, [(.46, 0), (.7, .95), (.72, 1.0), (.84, 1.02), (.84, 1.26), (.7, 1.26), (.66, 1.08)], 9)
    lathe(t, "Soot", 0, 0, .9, [(.6, 0), (.6, .24)], 9)
    if k == 0:                                                                                 # 약초
        for i in range(7):
            a = i * .9
            w = r.uniform(.4, .56)
            bar(t, "Wood", (.1 * math.cos(a), .1 * math.sin(a), 1.0), (.42 * math.cos(a), .42 * math.sin(a), 1.7 + .12 * (i % 3)), .07)
            fr(t, "Herb" if i % 3 else "Garden", .42 * math.cos(a), .42 * math.sin(a), 1.5 + .14 * (i % 3), w * .7, w * .6, w * .9, w * .4, w * .3, .1, 0, a)
    elif k == 1:                                                                               # 마른 줄기
        tuft(t, r, 0, 0, 8, 2.4, .2, ("Bread", "Garden"))
    else:                                                                                      # 칼 모양 두꺼운 잎
        for i in range(8):
            a = i * PI / 4 + .2
            q = .55 if i % 2 else .3
            fr(t, "Herb", .15 * math.cos(a), .15 * math.sin(a), 1.05, .2, .3, .75, .14, .26, q * .7, 0, a)
            fr(t, "Herb", (.15 + q * .7) * math.cos(a), (.15 + q * .7) * math.sin(a), 1.78, .14, .26, .6, .03, .04, q * .8, 0, a)


def pots(g, k):
    """화분 셋과 물뿌리개 대신 쓰는 작은 단지"""
    r = random.Random(k)
    for x, y, s, q in ((-1.4, .1, 1.0, k % 3), (.2, .35, 1.2, (k + 1) % 3), (1.6, -.1, .85, (k + 2) % 3)):
        L.transformed(g, T((x, y, 0)) @ ROT(x, 4, "Z") @ Matrix.Scale(s, 4), lambda t: pot(t, r, q))
    if k % 2:
        lathe(g, "Terracotta", .7, -1.2, 0, [(.3, 0), (.46, .4), (.26, .75), (.34, .86), (.2, .8)], 8)
    else:
        bx(g, "Wood", .1, .2, -.02, 5.0, .3, .1, 0)
        for i in range(5):
            slab(g, "Terracotta", -.6 + .5 * i, -1.1 + .2 * (i % 2), -.04, poly(r, 4, .24, .18, i), .1, 0, .1)


def lean(z, y=1.45):
    """벽(y = 0)에 기댄 막대의 자리: 밑 y = -1.45, 높이 z 에서 벽에 닿는다"""
    return lambda h: -.14 - y * (1 - h / z)


def tools_lean(g, k):
    """벽에 기댄 연장. 가: 삽·비·곡괭이 / 나: 갈퀴·쇠지레·널"""
    f = lean(5.6)
    if k == 0:
        bar(g, "WoodLight", (-1.4, f(1.2), 1.2), (-1.25, f(5.6), 5.6), .17)
        fr(g, "Iron", -1.42, f(.6) - .02, .05, .7, .1, 1.3, .95, .1, .02, .3)
        bar(g, "WoodLight", (-1.55, f(5.6), 5.6), (-.95, f(5.6), 5.62), .16)
        bar(g, "Wood", (.1, f(1.2), 1.2), (.0, f(5.3), 5.3), .15)
        for i in range(7):                                                                       # 비
            bar(g, "Bread", (.1 + .02 * (i - 3), f(1.7), 1.7), (.1 + .15 * (i - 3), f(.1) - .1 * (i % 2), .02), .13)
        bar(g, "Leather", (-.12, f(1.45), 1.45), (.32, f(1.45), 1.45), .3)
        bar(g, "Wood", (1.6, f(.1), .02), (1.4, f(4.4), 4.4), .2)
        bar(g, "Iron", (1.42, f(4.2), 4.3), (.5, f(4.2) - .05, 4.0), .22, .2)
        bar(g, "Iron", (1.42, f(4.2), 4.3), (2.3, f(4.2) - .05, 4.0), .2, .16)
    else:
        bar(g, "WoodLight", (-1.5, f(.1), .02), (-1.7, f(5.4), 5.4), .16)
        bar(g, "Wood", (-2.4, f(5.3), 5.4), (-1.0, f(5.3), 5.4), .2)
        for i in range(6):
            bar(g, "Iron", (-2.3 + .24 * i, f(5.3), 5.4), (-2.3 + .24 * i, f(5.3) - .5, 5.2), .08)
        bar(g, "Iron", (-.4, f(.1), .02), (-.2, f(4.6), 4.6), .15)
        bar(g, "Iron", (-.2, f(4.6), 4.55), (-.14, f(4.6) - .3, 4.85), .15)
        for x, h, m in ((.9, 5.2, "WoodLight"), (1.6, 4.4, "Wood")):                              # 널 둘
            q = lean(h, 1.1 + .2 * x)
            hexa(g, m, [(x - .34, q(0) - .1, -.02), (x + .34, q(0) - .1, -.02), (x + .34, q(0) + .06, -.02), (x - .34, q(0) + .06, -.02)], [(x - .3, q(h) - .1, h), (x + .38, q(h) - .1, h - .2), (x + .38, q(h) + .06, h - .2), (x - .3, q(h) + .06, h)])
    ash(g, .2, -1.2, -.03, 3.0, .8, .14, .05)


def ladder(g):
    """벽에 기댄 사다리: 디딤대 하나는 부러졌다. 높이 9.2"""
    f = lean(9.2, 2.5)
    for s in (-1, 1):
        bar(g, "Wood", (s * .95, f(0), -.05), (s * .8, f(9.2), 9.2), .26, .2)
    for i in range(8):
        z, w = .9 + 1.08 * i, .93 - .013 * i
        if i == 5:
            bar(g, "WoodLight", (-w, f(z), z), (-.15, f(z) - .1, z - .25), .17)
            bar(g, "WoodLight", (w, f(z), z), (.35, f(z), z - .05), .17)
            continue
        bar(g, "WoodLight", (-w - .1, f(z), z + .03 * (i % 2)), (w + .1, f(z), z), .17)
        for s in (-1, 1):
            bx(g, "Leather", s * w, f(z), z - .14, .36, .32, .28, .03)


def barrow(g):
    """외바퀴 손수레: 벽돌을 싣다 말았다. 손잡이는 -x"""
    L.transformed(g, T((2.3, 0, 0)), lambda t: wheel(t, 0, 0, .85))
    for s in (-1, 1):
        bar(g, "Wood", (2.4, s * .55, .9), (-3.0, s * .95, 1.75), .24, .2)
        bar(g, "Wood", (-1.4, s * .8, 1.5), (-1.7, s * .95, -.02), .22)
    bx(g, "WoodLight", .1, 0, 1.32, 2.9, 1.7, .14, .03, ry=.16)
    for s in (-1, 1):
        hexa(g, "WoodLight", [(-1.3, s * .84 - .06, 1.5), (1.4, s * .7 - .06, 1.1), (1.4, s * .7 + .06, 1.1), (-1.3, s * .84 + .06, 1.5)], [(-1.4, s * 1.2 - .06, 2.35), (1.6, s * 1.0 - .06, 2.05), (1.6, s * 1.0 + .06, 2.05), (-1.4, s * 1.2 + .06, 2.35)])
    hexa(g, "Wood", [(1.36, -.7, 1.1), (1.48, -.7, 1.1), (1.48, .7, 1.1), (1.36, .7, 1.1)], [(1.62, -1.0, 2.1), (1.74, -1.0, 2.1), (1.74, 1.0, 2.1), (1.62, 1.0, 2.1)])
    for i, (x, y, z, rz) in enumerate(((-.6, -.4, 1.62, .1), (.3, -.35, 1.5, -.1), (-.5, .4, 1.62, .05), (.4, .4, 1.48, .2), (-.1, 0, 1.94, .7), (.9, 0, 1.42, 1.5), (-.7, .1, 1.95, 1.4))):
        bx(g, "Brick", x, y, z, .78, .42, .32, .03, ry=.12, rz=rz)
    for x, y, rz in ((-.6, -1.9, .4), (.4, -2.1, 1.2), (1.2, -1.7, .2)):
        bx(g, "Brick", x, y, -.05, .78, .42, .32, .03, rz=rz)


def firewood(g):
    """벽 밑 장작: 말뚝 사이 쪼갠 나무 네 줄과 손도끼. 폭 5.4 깊이 2"""
    k = 0
    for row in range(4):
        n = 8 - row % 2
        for i in range(n):
            if row == 3 and i in (0, 1, 6):
                continue
            x, z = -2.3 + 4.6 * (i + .5 * (row % 2)) / 7, .28 + .54 * row
            o = .12 * ((k * 5) % 4 - 1.5)
            chunk(g, "Wood" if k % 3 else "Soot", (x, -2.05 + o, z), (x + .03, -.15 + o * .5, z), .34, .32, 3 + k % 3, k * .8)
            chunk(g, "WoodLight", (x, -2.1 + o, z), (x, -2.02 + o, z), .24, .25, 3 + k % 3, k * .8)
            k += 1
    for x in (-2.75, 2.75):
        for y in (-.4, -1.7):
            bar(g, "Wood", (x, y, -.3), (x * 1.02, y, 2.7), .2)
    for i, (x, y, a) in enumerate(((-1.5, -3.0, .5), (.2, -3.2, 2.0), (1.6, -2.8, .1))):
        chunk(g, "Wood", (x, y, .22), (x + 1.4 * math.cos(a), y + 1.4 * math.sin(a) * .5, .24), .28, .26, 4, i)
    for i in range(8):
        slab(g, "WoodLight", -2 + .55 * i, -2.7 - .4 * (i % 3), -.04, poly(random.Random(i), 4, .2, .1), .08, i)
    ash(g, -.4, -1.0, 2.0, 2.6, 1.2, .16, .04)


def sacks(g):
    """자루 더미: 선 것 둘, 누운 것 둘, 벌어져 쏟아진 것 하나"""
    def sack(t, m="Linen", open_=False):
        n = 9
        p = poly(random.Random(7), n, 1, .82)
        q = [(.86, 0), (1.08, .35), (1.02, 1.1), (.72, 1.75), (.3, 2.05)] + ([(.62, 2.3)] if not open_ else [(.72, 2.2)])
        loft(t, m, [[(a * k, b * k, z) for a, b in p] for k, z in (q[:4] + q[5:] if open_ else q)], .25 if open_ else .1)
        if not open_:
            lathe(t, "Leather", 0, 0, 1.96, [(.36, 0), (.38, .16)], 8)
    for x, y, rz, s, m, op in ((-1.3, .5, .2, 1.0, "Linen", False), (.6, .7, 1.4, 1.08, "Leather", False), (1.9, -.5, .5, .86, "Linen", True)):
        L.transformed(g, T((x, y, -.05)) @ ROT(rz, 4, "Z") @ ROT(.06, 4, "X") @ Matrix.Scale(s, 4), lambda t: sack(t, m, op))
    L.transformed(g, T((-.4, -1.2, .72)) @ ROT(.3, 4, "Z") @ ROT(PI / 2, 4, "Y") @ T((0, 0, -1.1)), lambda t: sack(t, "Linen"))
    L.transformed(g, T((-.2, .2, 2.0)) @ ROT(-.5, 4, "Z") @ ROT(PI / 2 - .1, 4, "Y") @ T((0, 0, -1)) @ Matrix.Scale(.9, 4), lambda t: sack(t, "Leather"))
    fr(g, "Bread", 1.9, -.5, 1.4, 1.1, .9, .55, .4, .3, rz=.4)
    for x, y, w in ((2.5, -1.5, 1.0), (3.0, -1.9, .5)):
        fr(g, "Bread", x, y, -.05, w, w * .8, w * .3, w * .4, w * .3, rz=x)


def mat(g):
    """문 앞 짚 매트: 엮은 살과 술. 4.4 × 2.5"""
    for i in range(11):
        bx(g, "Leather" if i in (2, 8) else ("Bread" if i % 2 else "WoodLight"), -2.0 + .4 * i, 0, -.06, .38, 2.4 - .06 * (i % 3), .19 + .015 * (i % 2), .03)
    for y in (-.8, 0, .8):
        bx(g, "Leather", 0, y, .06, 4.3, .12, .1, 0)
    for s in (-1, 1):
        for j in range(8):
            bx(g, "Bread", s * 2.36, -1.0 + .28 * j, -.04, .36, .1, .1, 0, rz=.12 * (j % 3 - 1))


def sign_shop(g, k):
    """벽에 내건 작은 간판: 쇠 팔·사슬·널판에 청동 그림(항아리 / 빵 / 저울). z = 0 이 널판 가운데"""
    bx(g, "Iron", 0, -.08, 1.5, .5, .16, 1.3, .03)
    bar(g, "Iron", (0, -.1, 2.5), (0, -3.5, 2.5), .16)
    bar(g, "Iron", (0, -.1, 1.6), (0, -1.5, 2.44), .12)
    fr(g, "Iron", 0, -3.5, 2.34, .22, .22, .4, .1, .1)
    for y in (-1.0, -2.9):
        for i in range(3):
            bx(g, "Iron", 0, y, 1.5 + .3 * i, .07 if i % 2 else .18, .18 if i % 2 else .07, .34, 0)
    slab(g, "Wood", 0, 0, -.1, [(-1.35, -1.3), (1.35, -1.3), (1.5, -.9), (1.5, 1.2), (1.2, 1.5), (-1.2, 1.5), (-1.5, 1.2), (-1.5, -.9)], .2, M=T((0, -1.95, 0)) @ ROT(PI / 2, 4, "Z") @ WALL)
    for s in (-1, 1):
        for z in (-1.0, 1.26):
            bx(g, "Iron", s * .11, -1.95, z - .07, .06, 2.8, .14, 0)

        def put(m, y, z, w, h, w2=None, t=.12):
            fr(g, m, s * .14, -1.95 + y, z, t, w, h, t, w if w2 is None else w2)
        if k == 0:                                                                               # 항아리
            for z, w, h, w2 in ((-.8, .4, .5, 1.1), (-.32, 1.1, .5, .9), (.16, .9, .3, .36), (.44, .34, .3, .34), (.72, .6, .16, .6)):
                put("Bronze", 0, z, w, h, w2)
            for y in (-.52, .52):
                put("Bronze", y, .1, .12, .5)
        elif k == 1:                                                                             # 조각난 둥근 빵
            for i in range(6):
                a = PI / 3 * i
                fr(g, "Bread", s * .15, -1.95 + .46 * math.cos(a), .12 + .46 * math.sin(a) - .2, .14, .4, .4, .14, .3)
            put("Bronze", 0, -.02, .28, .28, t=.2)
        else:                                                                                    # 저울
            put("Bronze", 0, -.8, .14, 1.7)
            put("Bronze", 0, .7, 1.8, .14)
            put("Bronze", 0, -.86, .8, .14)
            for y in (-.8, .8):
                put("Bronze", y, .1, .06, .64)
                put("Bronze", y, -.12, .3, .24, .7)


def wall_crack(g):
    """벽의 금: 떨어진 회반죽 자락 사이로 어긋난 벽돌이 드러나고, 실금이 줄눈을 따라 꺾여 내려온다. 높이 6.4, 두께 .16"""
    r = random.Random(5)
    out = [(u * r.uniform(.88, 1.06), v * r.uniform(.88, 1.06)) for u, v in poly(r, 17, 1.75, 2.3, 1)]
    slab(g, "Travertine", .1, 3.7, -.04, [(u * 1.3, v * 1.2) for u, v in out], .08, M=WALL)                      # 밑칠
    q = [(u * r.uniform(1.42, 1.62), v * r.uniform(1.24, 1.36)) for u, v in out]
    for i in range(17):                                                                        # 남은 회반죽: 구멍 둘레를 도는 조각
        if i % 6 != 4:
            j = (i + 1) % 17
            slab(g, "Plaster", .1, 3.7, .0, [(out[i][0] * 1.12, out[i][1] * 1.1), q[i], q[j], (out[j][0] * 1.12, out[j][1] * 1.1)], .15, M=WALL)
    for j in range(12):                                                                        # 드러난 벽돌
        z = 1.6 + .37 * j
        for i in range(-2, 3):
            x = .1 + .78 * i + (.39 if j % 2 else 0)
            if (x / 1.5) ** 2 + ((z + .16 - 3.7) / 2.1) ** 2 < 1:
                bx(g, ("Brick", "Terracotta", "Brick", "Tile")[(i * 3 + j) % 4], x, -.05, z, .72, .16 + .05 * ((i + j) % 3), .31, .03)
    for c, w in (([(-.3, 6.5), (-.3, 5.9), (.1, 5.5), (.1, 5.0), (.5, 4.7), (.4, 4.0), (.8, 3.6), (.7, 2.9), (1.1, 2.4), (1.0, 1.5), (1.3, .8)], .07), ([(.1, 5.0), (-.5, 4.6), (-.5, 4.0), (-1.0, 3.5)], .05), ([(.7, 2.9), (.2, 2.4), (.2, 1.9)], .045)):
        for a, b in zip(c, c[1:]):
            bar(g, "Soot", (a[0], -.16, a[1]), (b[0], -.16, b[1]), w, .05)
    for i in range(8):                                                                         # 발치에 떨어진 조각
        slab(g, "Plaster" if i % 3 else "Travertine", -1.4 + .42 * i, -.5 - .35 * (i % 3), -.05, poly(r, 5, .2 + .08 * (i % 3), .18, i), .13, 0, r.uniform(-.2, .2))
    pebbles(g, r, 9, 1.6, .5, .1, .24, ("Brick", "Plaster"), .1, -.7)


def wall_moss(g, k):
    """벽 이끼: 물길을 따라 번진 잔 얼룩. 위가 촘촘하고 아래로 성기다. 두께 .06"""
    r = random.Random(k)
    for c, (x0, top, ln) in enumerate(((-1.7, 2.3, 1.6), (-.2, 2.6, 2.7), (1.5, 2.2, 2.0))):     # 물길 셋
        for i in range(17):
            u = (i / 16) ** 1.2
            w = (.42 - .27 * u) * r.uniform(.6, 1.15)
            slab(g, "Garden" if (i + c) % 4 else "Herb", x0 + (1 - u) * r.uniform(-1.15, 1.15) + u * r.uniform(-.16, .16), top - ln * u + r.uniform(-.14, .14), -.03, poly(r, 7, w * 1.2, w * .8, i), .05 + .004 * i, M=WALL)


def wall_plaster(g, k):
    """떨어지다 만 회벽: 남은 자락과 발치의 조각. 높이 6"""
    r = random.Random(k)
    m = ("Plaster", "PlasterOchre")[k % 2]
    for x, z, a, b in ((-1.7, 4.4, 1.5, 1.3), (.9, 4.9, 1.7, 1.0), (-1.9, 2.3, 1.1, 1.0)) if k % 2 else ((1.6, 4.3, 1.4, 1.4), (-.8, 5.0, 1.5, .9), (1.9, 2.2, 1.0, .9)):
        q = [(u * r.uniform(.82, 1.06), v * r.uniform(.82, 1.06)) for u, v in poly(r, 15, a, b, x)]
        slab(g, m, x, z, -.03, q, .15, M=WALL)
        slab(g, "Travertine", x, z, -.03, [(u * 1.12 + .05, v * 1.14 - .06) for u, v in q], .07, M=WALL)
    slab(g, "PlasterRed", (-1.7 if k % 2 else 1.6), 4.0, .06, [(-1.0, -.18), (1.0, -.18), (.9, .18), (-1.05, .18)], .1, M=WALL)       # 옛 띠무늬
    for i in range(9):
        slab(g, m if i % 3 else "Travertine", -2.2 + .55 * i, -.45 - .35 * (i % 3), -.05, poly(r, 5, .2 + .1 * (i % 4), .18 + .06 * (i % 3), i), .14, 0, r.uniform(-.2, .2))
    pebbles(g, r, 9, 2.6, .5, .08, .16, (m, "Brick"), 0, -.8)


# ---------------------------------------------------------------- 벌판
def spears(g):
    """싸움 끝에 남은 것: 꽂힌 창 둘, 부러진 창대, 기댄 네모 방패"""
    for x, y, a, b, h in ((-.9, .2, .16, -.06, 5.4), (.4, .7, -.2, .1, 4.6)):
        d = Vector((a, b, 1)).normalized()
        p = Vector((x, y, -.2))
        bar(g, "Wood", p, p + d * h, .16)
        fr(g, "Iron", *(p + d * h * .99), .34, .1, .3, .4, .1, a * .3, b * .3)
        fr(g, "Iron", *(p + d * (h * .99 + .28)), .4, .1, .8, .03, .03, a * .8, b * .8)
        bar(g, "Fabric", p + d * h * .9, p + d * h * .96, .26)
        fr(g, "Fabric", *(p + d * h * .72 + Vector((.12, 0, 0))), .3, .05, h * .2, .1, .05, -.06, .1)
    M = T((1.7, -.3, .0)) @ ROT(.5, 4, "Z") @ ROT(-.42, 4, "X")
    L.transformed(g, M, lambda t: (
        [hexa(t, "Fabric", [(a, f, -.1), (b, e, -.1), (b, e + .14, -.1), (a, f + .14, -.1)], [(a, f, h0), (b, e, h1), (b, e + .14, h1), (a, f + .14, h0)]) for a, b, f, e, h0, h1 in ((-1.2, -.6, .3, .06, 3.1, 3.3), (-.6, 0, .06, 0, 3.3, 3.2), (0, .6, 0, .06, 3.2, 2.6), (.6, 1.2, .06, .3, 2.6, 2.9))],
        fr(t, "Bronze", 0, -.1, 1.2, .8, .3, .8, .6, .2), bx(t, "Bronze", -.05, -.06, .2, .12, .1, 2.8, 0), bx(t, "Bronze", 0, -.02, 1.5, 1.6, .1, .12, 0)))
    bar(g, "Wood", (-2.2, -1.2, .1), (.2, -1.6, .14), .15)
    fr(g, "BasaltLight", 1.9, .7, -.1, 1.0, .9, 1.2, .7, .6, rz=.5)
    pebbles(g, random.Random(2), 10, 2.3, 1.5, .1, .24)
    ash(g, -.6, .1, -.03, 2.0, 1.4, .18, .3)


def cairn(g):
    """길손이 쌓은 돌탑. 높이 3"""
    z = -.1
    for i, (w, h, dx) in enumerate(((1.9, .6, 0), (1.6, .5, .06), (1.3, .52, -.07), (1.0, .4, .05), (.75, .4, -.03), (.46, .42, .04))):
        fr(g, STONE[i % 4], dx, dx * .7, z, w * .94, w * .8, h * .55, w, w * .84, rz=i * .8)
        fr(g, STONE[i % 4], dx, dx * .7, z + h * .54, w, w * .84, h * .48, w * .84, w * .7, rz=i * .8)
        z += h - .03
    for i in range(7):
        a = i * .9
        fr(g, STONE[i % 4], 1.35 * math.cos(a), 1.2 * math.sin(a), -.1, .6, .5, .4, .4, .3, rz=a)
    bar(g, "Fabric", (.1, -.1, 2.0), (.62, -.5, 1.3), .2, .05)
    pebbles(g, random.Random(1), 9, 1.9, 1.6, .1, .22)


def wheel_broken(g):
    """재에 묻힌 수레바퀴와 부러진 끌채"""
    L.transformed(g, T((0, .5, -.75)) @ ROT(.3, 4, "X"), lambda t: wheel(t, 0, 0, 1.9))
    bar(g, "Wood", (-2.6, -1.0, .12), (2.0, -1.5, .3), .3, .26)
    chunk(g, "WoodLight", (2.0, -1.5, .3), (2.35, -1.54, .33), .14, .05, 4, 1, .1)
    for x, y, rz, m in ((-1.5, -2.0, .3, "WoodLight"), (.9, -2.3, -.2, "Wood"), (2.4, .4, 1.3, "WoodLight")):
        bx(g, m, x, y, -.03, 1.9, .5, .16, .02, rx=.05, rz=rz)
    loft(g, "Sand", [[(a * k, b * k + .5, z) for a, b in poly(random.Random(4), 9, 2.4, 1.2)] for k, z in ((1, -.12), (.7, .22), (.3, .42))])
    pebbles(g, random.Random(4), 9, 2.7, 2.0, .1, .22)


def planks(g):
    """그을린 널 더미: 부서진 상자의 남은 것"""
    r = random.Random(19)
    for i, (x, y, z, ln, rz, ry) in enumerate(((0, .4, .0, 4.0, .1, 0), (.2, -.4, .02, 3.6, -.15, 0), (-.4, .1, .22, 3.8, .5, .03), (.5, 0, .4, 3.2, -.6, -.05), (-1.5, -.9, .0, 2.0, 1.2, 0), (1.9, .9, .0, 2.2, .9, .1))):
        bx(g, ("Wood", "Soot", "WoodLight")[i % 3], x, y, z, ln, .55, .17, .03, ry=ry, rz=rz)
        bx(g, "Iron", x + .4 * ln * math.cos(rz), y + .4 * ln * math.sin(rz), z + .15, .1, .1, .06, 0)
    for s in (-1, 1):                                                                            # 모서리만 남은 상자
        bx(g, "Wood", 1.6 * s, -1.2 + .3 * s, -.1, .24, .24, 1.5 - .5 * s, .03, rx=.1 * s, ry=.12)
    bx(g, "WoodLight", .1, -1.25, .35, 3.3, .14, .5, .02, ry=.14)
    for i in range(6):
        chunk(g, "Soot", (-1.6 + .6 * i, 1.3 - .2 * (i % 3), .04), (-1.2 + .6 * i, 1.5 - .3 * (i % 2), .1), .08, .05, 4, i)
    ash(g, .2, .2, -.03, 3.6, 1.8, .16, .1)
    pebbles(g, r, 7, 2.5, 1.7, .08, .18, ("Soot", "Wood"))


# ---------------------------------------------------------------- 자리를 나누는 바닥과 중간 크기(2차, 2026-12-23): 바닥 판은 윗면 .1~.26, 부딪힘 없음
def pave(g, k, w, d, gone=()):
    """돌 깐 뜰: 줄마다 폭이 다른 판석. 가장자리는 이가 빠졌고 gone 자리는 흙과 풀"""
    r = random.Random(k)
    y, j = -d / 2, 0
    slab(g, "Ash", 0, 0, -.3, [(a * w * .47, b * d * .46) for a, b in ((-1, -.86), (-.5, -1), (.3, -.94), (1, -.9), (.95, .2), (1, .9), (.2, 1), (-.7, .93), (-1, .5))], .38)   # 줄눈 흙
    while y < d / 2 - .5:
        h = (1.9, 1.5, 2.2, 1.7)[(j + k) % 4]
        x = -w / 2 + (.0, .7, .3, 1.0)[j % 4]
        i = 0
        while x < w / 2 - .6:
            ln = r.uniform(1.5, 2.9)
            edge = j == 0 or y + h > d / 2 - .4 or i == 0 or x + ln > w / 2 - .6
            if (j, i) not in gone and not (edge and r.random() < .3):
                a, b = ln / 2 - .07, h / 2 - .07
                q = [(-a, -b), (a - r.choice((0, .5)), -b), (a, -b + .35), (a, b), (-a + r.choice((0, 0, .6)), b), (-a, b - .3)]
                slab(g, STONE[(i * 2 + j) % 3], x + ln / 2, y + h / 2, -.3, [(u + r.uniform(-.05, .05), v + r.uniform(-.05, .05)) for u, v in q], .44 + r.uniform(0, .1), 0, r.uniform(-.012, .012), r.uniform(-.012, .012))
            elif (j, i) in gone:
                tuft(g, r, x + ln / 2, y + h / 2, 7, .8, .35)
                pebbles(g, r, 6, .8, .5, .1, .24, x=x + ln / 2, y=y + h / 2)
            x += ln
            i += 1
        y += h
        j += 1
    for a, b in ((-w * .52, d * .2), (w * .5, -d * .3), (w * .2, d * .54)):                    # 빠져나와 뒹구는 조각
        slab(g, "BasaltLight", a, b, -.08, poly(r, 5, .7, .5, a), .32, 0, .08, .05)
    ash(g, w * .2, -d * .28, .1, w * .22, d * .16, .13, .3)


def court(g):
    """깨진 모자이크 앞뜰 16 × 12: 돌 테두리 안에 물결 띠와 큰 원무늬, 두 귀퉁이는 뜯겼다"""
    r = random.Random(41)
    slab(g, "Travertine", 0, 0, -.3, [(-7.4, -5.2), (-2, -5.5), (5, -5.4), (7.3, -5.0), (7.4, 1.6), (5.4, 3.4), (4.6, 5.4), (-3, 5.3), (-6.0, 5.2), (-7.5, 3.0)], .4)
    for i in range(28):                                                                      # 조각 하나 .5
        for j in range(20):
            u, v = i - 13.5, j - 9.5
            if (u > 8 and v > 5 - .7 * (u - 8)) or (u < -9 and v < -6 + .8 * (-9 - u) - 1) or (i * 13 + j * 29) % 19 == 0 or ((u + 3) ** 2 + (v - 4) ** 2 < 5 and (i + j) % 4):
                continue
            e, q = min(13.5 - abs(u), 9.5 - abs(v)), math.hypot(u, v * 1.15)
            m = "Basalt" if e < 1 else "Marble" if e < 2 else ("Porphyry" if (i + j) % 4 < 2 else "Marble") if e < 3 else "Basalt" if e < 4 else \
                "Bread" if q < 1.6 else "Porphyry" if q < 3 else "Marble" if q < 4 else "Basalt" if q < 5 else "Marble" if (i + j) % 5 else "MarbleDark"
            g[m].obox(u * .5, v * .5, .125 + r.uniform(0, .02), .45, .45, .07, rz=r.uniform(-.04, .04))
    for s in (-1, 1):                                                                         # 테두리 돌
        for i in range(8):
            if (s, i) not in ((1, 7), (1, 6), (-1, 0)):
                bx(g, STONE[i % 3], -7 + 2 * i, s * 5.75, -.3, 1.9, .8, .56 + .04 * (i % 3), .06, rz=.02 * (i % 3 - 1))
        for i in range(5):
            if (s, i) != (1, 4):
                bx(g, STONE[(i + 1) % 3], s * 7.75, -4.4 + 2.2 * i, -.3, .8, 2.1, .56 + .04 * (i % 2), .06)
    slab(g, "MarbleDark", 7.2, 5.4, -.1, poly(r, 5, .9, .6), .4, 0, .1)
    pebbles(g, r, 14, 1.8, 1.3, .1, .26, ("Marble", "Basalt", "Porphyry"), 5.9, 4.4)
    tuft(g, r, 6.4, 3.6, 9, .9, .4)
    tuft(g, r, -6.9, -5.0, 8, .8, .3)
    ash(g, -1.5, 2.1, .16, 2.2, 1.3, .12, .2)


def furrow(g, k):
    """약초밭 이랑 10 × 7. 가 = 낮은 풀 네 줄, 나 = 받침대에 줄을 맨 덩굴(높이 5)"""
    r = random.Random(k)
    n = 4 if k == 1 else 3
    for j in range(n):
        y = (j - (n - 1) / 2) * (1.75 if k == 1 else 2.3)
        p = lambda t, u: (t * 4.8, y + u + .12 * math.sin(t * 5 + j))
        for i in range(6):
            a, b = -1 + i / 3, -1 + (i + 1) / 3 + .01
            h = .5 + .1 * ((i * 3 + j) % 3)
            hexa(g, "Leather" if (i + j) % 3 else "WoodDark", [(*p(a, -.62), -.15), (*p(b, -.62), -.15), (*p(b, .62), -.15), (*p(a, .62), -.15)], [(*p(a, -.24), h), (*p(b, -.24), h), (*p(b, .24), h), (*p(a, .24), h)])
        for i in range(9 if k == 1 else 7):
            x, w = -4.3 + (1.08 if k == 1 else 1.43) * i, (i * 7 + j * 3) % 5
            if w == 0:
                continue
            if k == 1 and j % 2:
                for a in range(5):                                                            # 둥근 잎 포기
                    q = a * 1.26 + i
                    slab(g, "Herb" if a % 2 else "Garden", x + .3 * math.cos(q), y + .3 * math.sin(q), .5, [(-.3, -.2), (.1, -.26), (.42, 0), (.1, .26), (-.3, .2)], .09, q, 0, -.5)
                fr(g, "Garden", x, y, .45, .4, .4, .4, .15, .15, rz=i)
            elif k == 1:
                tuft(g, r, x, y, 6, 1.5, .3, ("Herb", "Garden", "Straw"))
        if k != 1:
            for x in (-4.5, 0, 4.5):
                bar(g, "Wood", (x, y - .5, -.3), (x, y + .1, 4.9), .17)
                bar(g, "WoodLight", (x, y + .5, -.3), (x, y - .1, 4.7), .15)
            bar(g, "Wood", (-4.9, y, 4.5), (4.9, y, 4.6), .15)
            for i in range(9):
                x = -4.1 + 1.02 * i
                bar(g, "Leather", (x, y, .3), (x + .1, y, 4.5), .05)
                for q in range(2 + (i * 5 + j) % 4):
                    slab(g, ("Herb", "Garden", "Garden", "Straw")[(q + i) % 4], x + .12 * (-1) ** q, y, .8 + .85 * q, [(-.42, -.1), (0, -.34), (.4, .02), (.05, .36), (-.34, .22)], .08, i + q * 2.1, .9, .3)
    for i in range(6):
        slab(g, STONE[i % 3], -4.6 + 1.9 * i, (3.7 if k == 1 else 3.6) - .1 * (i % 2), -.15, poly(r, 6, .7, .42, i), .5)
    ash(g, 2.4, -3.4, -.02, 2.2, .9, .18, .1)


def bed_stone(g):
    """돌 두른 화단 7 × 4: 귀 떨어진 둘레돌, 마른 관목 한 그루와 풀. 높이 4.6"""
    r = random.Random(8)
    for s in (-1, 1):
        for i in range(5):
            bx(g, STONE[(i + (s > 0)) % 3], -2.8 + 1.4 * i, s * 1.7, -.2, 1.34, .72, 1.35 + .1 * ((i * 2 + s) % 3), .07)
            if (s, i) not in ((-1, 3), (1, 1)):
                bx(g, "MarbleDark", -2.8 + 1.4 * i, s * 1.7, 1.2, 1.4, .92, .3, .07, rz=.02 * (i % 3 - 1))
        for i in range(2):
            bx(g, STONE[i + 1], s * 3.2, -.72 + 1.44 * i, -.2, .72, 1.4, 1.42, .07)
            bx(g, "MarbleDark", s * 3.2, -.72 + 1.44 * i, 1.2, .92, 1.44, .3, .07)
    bx(g, "MarbleDark", .9, -2.5, -.1, 1.4, .9, .3, .07, rx=.25, rz=.4)                        # 떨어진 덮개돌
    bx(g, "WoodDark", 0, 0, 0, 5.8, 2.8, 1.12, 0)
    ends = twig(g, "Wood", (-.8, .1, 1.0), (.15, .05, 1), 1.3, .19, r, 3)
    for i, p in enumerate(ends):
        for q in range(2):
            slab(g, ("Garden", "Herb", "Straw")[(i + q) % 3], *(p + Vector((.12 * q, .1 * q, -.2))), poly(r, 5, .62, .46, i), .26, i, .3 - .5 * q, .25)
    for x, y, n, h in ((1.4, -.6, 9, 1.4), (2.3, .5, 8, 1.1), (-2.3, -.6, 8, 1.0), (.5, .9, 7, .9)):
        tuft(g, r, x, y, n, h, .4)
        g["Garden"].bm.verts.ensure_lookup_table()
    fr(g, "Leather", 1.7, .1, 1.05, 2.2, 1.6, .3, 1.2, .8)
    pebbles(g, r, 10, 1.0, .5, .1, .24, x=1.0, y=-2.4)


def altar(g):
    """제단과 두 단 둘레 턱 8 × 7: 뿔 있는 윗돌, 재 담긴 그릇, 말라붙은 화환. 높이 4.9(불 없음)"""
    r = random.Random(12)
    for z, w, d, n in ((-.2, 8, 7, 4), (.3, 6, 5, 3)):
        for i in range(n):
            for j in range(n):
                if 0 < i < n - 1 and 0 < j < n - 1 or (z < 0 and (i, j) == (n - 1, 0)):
                    continue
                bx(g, STONE[(i + j) % 3], (i + .5) * w / n - w / 2, (j + .5) * d / n - d / 2, z, w / n - .05, d / n - .05, .56 + .03 * ((i + 2 * j) % 3), .07)
    bx(g, "MarbleDark", 0, 0, -.1, 4.4, 3.8, .7, .05)
    bx(g, "Marble", 0, 0, .8, 3.0, 2.2, .5, .1)
    bx(g, "MarbleWall", 0, 0, 1.25, 2.5, 1.75, 2.1, .06)
    for s in (-1, 1):                                                                           # 앞뒤 새김판과 화환
        bx(g, "Marble", 0, s * .88, 1.6, 1.9, .1, 1.4, .03)
        for i in range(7):
            a = PI * i / 6
            fr(g, "Straw" if i % 2 else "Garden", .7 * math.cos(a), s * .97, 2.75 - .75 * math.sin(a), .3, .16, .26, .2, .1, rz=0, ry=a)
        bx(g, "Porphyry", .72 * s, -.97, 1.75, .1, .06, .8, 0)
    bx(g, "Marble", 0, 0, 3.3, 3.1, 2.3, .4, .08)
    for x in (-1.3, 1.3):
        for y in (-.9, .9):
            if (x, y) != (1.3, -.9):
                fr(g, "Marble", x, y, 3.66, .46, .46, .6, .16, .16)
    lathe(g, "Bronze", -.1, 0, 3.68, [(.35, 0), (.28, .2), (.75, .5), (.95, .85), (.82, .85), (.6, .6)], 12)
    fr(g, "Ash", -.1, 0, 4.2, 1.0, 1.0, .26, .4, .4, rz=.4)
    slab(g, "MarbleDark", 3.5, -3.3, -.1, poly(r, 6, .9, .7), .5, 0, .12)                       # 빠진 턱돌 자리
    pebbles(g, r, 12, 1.3, .9, .1, .28, x=3.2, y=-3.2)
    tuft(g, r, 2.9, -2.7, 7, .9, .3)
    lathe(g, "Terracotta", -2.2, -1.5, .88, [(.2, 0), (.36, .3), (.3, .6), (.16, .8), (.22, .95)], 9)
    ash(g, .8, -2.0, .82, 1.6, .8, .14, .1)


def low_wall(g, k):
    """낮은 돌담 8.4, 두께 1.4. 가 = 성한 것(3.4), 나 = +x 쪽으로 무너져 내린 것"""
    r = random.Random(k)
    for j in range(5):
        z = -.25 + .66 * j
        x, i = -4.2, 0
        while x < 4.15:
            ln = min(r.uniform(1.0, 1.9), 4.2 - x)
            cut = 4.3 - (.0 if k == 1 else 1.55 * j + .3 * (j % 2))
            if ln > .3 and x + ln / 2 < cut:
                for s in (-1, 1):
                    fr(g, STONE[(i + j * 2 + (s > 0)) % 4], x + ln / 2, s * .36 + r.uniform(-.05, .05), z, ln - .06, .72, .62, ln - .16, .62, rz=r.uniform(-.02, .02))
            x += ln
            i += 1
        cut = 4.1 if k == 1 else 4.0 - 1.55 * j
        if cut > -3.8:
            bx(g, "Basalt", (cut - 4.1) / 2, 0, z, cut + 4.1, .9, .64, 0)                          # 줄눈(속)
    for i in range(6 if k == 1 else 1):
        if (k, i) != (1, 4):
            bx(g, "MarbleDark", -3.5 + 1.4 * i, 0, 3.0, 1.34, 1.7, .32, .08, rx=.02 * (i % 3 - 1), rz=.03 * (i % 2))
    for x, y, rz in ((2.1, -1.6, .5), (.4, -1.4, 1.9)) if k == 1 else ((1.6, -1.5, .4), (3.0, -1.7, 1.2), (3.9, .5, .3), (2.7, 1.6, 2.2), (.6, 1.4, 1.0)):
        fr(g, STONE[int(x * 3) % 4], x, y, -.12, 1.2, .8, .66, 1.0, .6, rz=rz, rx=.06)
    pebbles(g, r, 13, 3.8, 1.9, .12, .34)
    tuft(g, r, -2.6, -1.0, 8, 1.1, .3)
    tuft(g, r, 3.4, -1.0, 7, .8, .3)
    ash(g, -.6, -1.0, -.03, 3.6, .8, .26, .02)


def wall_pier(g):
    """담 끝 기둥돌. 높이 4.7"""
    for i, (w, h) in enumerate(((2.3, .7), (1.9, .9), (1.86, .85), (1.9, .9), (1.84, .7))):
        z = -.2 + sum((.7, .9, .85, .9, .7)[:i])
        bx(g, STONE[(i * 2) % 3], 0, 0, z, w, w, h - .03, .09, rz=.02 * (-1) ** i)
    bx(g, "MarbleDark", 0, 0, 3.8, 2.3, 2.3, .36, .1)
    fr(g, "MarbleDark", 0, 0, 4.14, 1.9, 1.9, .55, .5, .5)
    pebbles(g, random.Random(4), 9, 1.8, 1.7, .1, .3)
    tuft(g, random.Random(4), -1.2, -1.0, 7, .9, .25)


def rampart(g, k):
    """무너진 방벽 자락 12 × 5. 가 = 돌 거죽 속 흙이 드러난 끝(5.8), 나 = 재에 묻혀 가는 낮은 자락(3.4)과 깎은 말뚝"""
    r = random.Random(20 + k)
    n, tops = 7, ((7, 7, 6, 5, 3, 2, 1) if k == 1 else (2, 4, 3, 4, 3, 2, 1))
    for i in range(n):
        x = -5.1 + 1.7 * i
        h = .84 * tops[i]
        fr(g, "Ash" if i % 2 else "Sand", x, .2, -.3, 1.74, 3.0, h - .5, 1.66, 2.0, rz=.02 * (i % 3 - 1))        # 속 흙
        for j in range(tops[i]):
            for s in (-1, 1):
                if (i * 5 + j * 3 + s) % 11 == 0:
                    continue
                o = .85 * (j % 2) - .42
                bx(g, STONE[(i + j + (s > 0)) % 4], x + o, .2 + s * (1.75 - .1 * j), -.3 + .84 * j, 1.66, .9, .8, .09, rx=-s * .07, rz=r.uniform(-.03, .03))
    for i, (x, y, w) in enumerate(((3.2, -2.3, 1.5), (5.0, -1.2, 1.7), (5.6, .9, 1.2), (3.9, 2.5, 1.3), (1.4, -2.8, 1.1), (-2.2, -2.7, .9))):
        fr(g, STONE[i % 4], x, y, -.2, w, w * .8, w * .62, w * .85, w * .66, rz=i * .9, rx=.1, ry=.08)
    if k != 1:
        for i in range(6):                                                                       # 앞으로 기운 말뚝
            x = -4.6 + 1.5 * i
            a, b = Vector((x, -1.4, -.3)), Vector((x + .15 * (-1) ** i, -3.5, 3.0 + .3 * (i % 2)))
            if i != 3:
                chunk(g, "Wood", a, b, .24, .2, 6, i)
                chunk(g, "WoodLight", b - (b - a).normalized() * .05, b + (b - a).normalized() * .8, .19, .03, 6, i)
            else:
                chunk(g, "Wood", a, a + (b - a) * .4, .24, .2, 6, i, .4)
        bar(g, "Wood", (-5.0, -2.2, 1.15), (3.4, -2.2, 1.2), .18)
    for x, y, w, d, h in ((-2.6, -2.3, 4.4, 1.7, .8), (2.4, -2.0, 3.2, 1.6, .6), (-1.0, 2.6, 5.0, 1.5, .8)):
        ash(g, x, y, -.05, w, d, h, .05, "Ash")
    pebbles(g, r, 16, 5.6, 3.0, .14, .4)
    tuft(g, r, 4.3, -2.2, 8, 1.1, .35)


def gabion(g):
    """흙 채운 버들 바구니 셋과 삽 한 자루: 무너진 방벽을 막던 것. 높이 3.6"""
    r = random.Random(6)
    for q, (x, y, h, rx) in enumerate(((-1.9, .3, 3.3, 0), (.7, .5, 3.1, .05), (2.7, -.9, 2.3, -.12))):
        def basket(t):
            for i in range(10):
                a = 2 * PI * i / 10
                bar(t, "Wood", (1.12 * math.cos(a), 1.12 * math.sin(a), -.2), (1.2 * math.cos(a), 1.2 * math.sin(a), h + .3), .14)
            for j in range(int(h / .34)):
                o = 1.1 + .07 * (j % 2)
                lathe(t, "WoodLight" if j % 3 else "Straw", 0, 0, .34 * j - .05, [(o, 0), (o + .07, .15), (o, .3)], 10)
            loft(t, "Leather", [[(a * e, b * e, z) for a, b in poly(random.Random(q), 9, 1.05, 1.05)] for e, z in ((1, h - .3), (.8, h + .1), (.3, h + .32))])
        L.transformed(g, T((x, y, 0)) @ ROT(rx, 4, "X"), basket)
    for i, (x, y) in enumerate(((2.9, -2.6), (3.6, -2.2), (1.7, -2.4))):
        fr(g, "Leather", x, y, -.1, 1.0, .8, .5, .4, .3, rz=i)
    bar(g, "WoodLight", (-.5, -1.6, .1), (-.75, -.45, 4.0), .14)
    fr(g, "Iron", -.47, -1.7, -.25, .7, .1, .95, .74, .1, 0, .28)
    pebbles(g, r, 12, 3.4, 2.0, .1, .3)


def load_heap(g):
    """덮개 씌운 짐 무리 7 × 5: 궤짝 셋·통 하나를 천으로 덮고 밧줄로 맸다. 높이 4.8"""
    def crate(t, w, d, h):
        bx(t, "WoodLight", 0, 0, 0, w - .16, d - .16, h, 0)
        for s in (-1, 1):
            for u in (-1, 1):
                bx(t, "Wood", s * (w / 2 - .12), u * (d / 2 - .12), -.02, .26, .26, h + .05, .03)
            for z in (.0, h - .26):
                bx(t, "Wood", 0, s * (d / 2 - .06), z, w - .5, .16, .28, .02)
                bx(t, "Wood", s * (w / 2 - .06), 0, z, .16, d - .5, .28, .02)
            bar(t, "Wood", (-w / 2 + .3, s * (d / 2 - .06), .3), (w / 2 - .3, s * (d / 2 - .06), h - .3), .12, .2)
    for x, y, z, w, d, h, rz in ((-1.9, .4, 0, 2.9, 2.6, 2.3, .05), (1.3, .6, 0, 2.7, 2.5, 2.7, -.08), (-1.5, .5, 2.3, 2.2, 2.0, 1.7, .22), (2.2, -1.9, 0, 1.7, 1.6, 1.5, .5)):
        L.transformed(g, T((x, y, z)) @ ROT(rz, 4, "Z"), lambda t: crate(t, w, d, h))
    c = [(-3.0, 4.1), (-2.7, 4.2), (-.3, 4.15), (.1, 2.95), (2.75, 2.85), (2.95, 1.4)]              # 덮은 천: 옆모습을 앞뒤로 잇는다
    for (x0, z0), (x1, z1) in zip(c, c[1:]):
        for y0, y1, f0, f1 in ((-1.0, .6, -.35, 0), (.6, 2.0, 0, -.5)):
            a, b, e, f = (x0, y0, z0 + f0), (x1, y0, z1 + f0), (x1, y1, z1 + f1), (x0, y1, z0 + f1)
            hexa(g, "Fabric" if x0 < 0 else "Leather", [(p[0], p[1], p[2] - .1) for p in (a, b, e, f)], [(p[0], p[1], p[2] + .04) for p in (a, b, e, f)])
    for x, w, h in ((-2.6, .7, 1.6), (-1.7, .8, 1.1), (-.7, .7, 1.7)):                                # 앞으로 늘어진 자락
        hexa(g, "Fabric", [(x - w / 2 + .05, -1.3, 3.85 - h), (x + w / 2 - .05, -1.25, 3.95 - h), (x + w / 2 - .05, -1.15, 3.95 - h), (x - w / 2 + .05, -1.2, 3.85 - h)], [(x - w / 2, -1.08, 3.86), (x + w / 2, -1.08, 3.86), (x + w / 2, -.98, 3.86), (x - w / 2, -.98, 3.86)])
    for x in (-2.2, -.9):
        bar(g, "Straw", (x, -1.1, 3.95), (x, 1.9, 3.95), .1)
        bar(g, "Straw", (x, -1.1, 3.95), (x + .1, -1.0, .4), .1)
    bar(g, "Straw", (1.4, -.95, 2.8), (1.4, 2.0, 2.7), .1)
    lathe(g, "Terracotta", -.2, -2.0, -.05, [(.3, 0), (.75, .7), (.85, 1.4), (.5, 2.1), (.3, 2.4), (.44, 2.7)], 10)
    for i in range(6):
        fr(g, "Straw", -3.0 + .9 * i, -2.0 - .3 * (i % 3), -.05, .7, .3, .1, .5, .15, rz=i * 1.3)
    pebbles(g, random.Random(3), 9, 3.4, 2.4, .1, .22)


def trough(g):
    """돌 구유: 물이 반, 귀 하나 깨졌고 물길이 흘렀다. 6 × 2.4, 높이 2.3"""
    for s in (-1, 1):
        bx(g, "MarbleDark", 0, s * .95, .3, 5.8, .5, 1.9 if s > 0 else 1.75, .09)
        bx(g, "MarbleDark", s * 2.7, 0, .3, .5, 1.5, 1.86, .08)
        bx(g, "Basalt", s * 1.9, 0, -.2, 1.0, 2.7, .6, .08)
    bx(g, "MarbleDark", 0, 0, .3, 5.3, 1.6, .4, 0)
    bx(g, "HotWater", 0, 0, .6, 5.1, 1.5, 1.0, 0)
    fr(g, "MarbleDark", 1.6, -1.8, -.1, 1.1, .7, .6, .8, .5, rz=.6)
    ash(g, .6, -1.7, -.04, 3.2, 1.2, .1, .1, "Soot")
    L.transformed(g, T((-2.0, -1.9, 0)), lambda t: (lathe(t, "Wood", 0, 0, -.02, [(.5, 0), (.62, 1.0), (.54, 1.0), (.46, .5)], 9), lathe(t, "Iron", 0, 0, .62, [(.6, 0), (.63, .12)], 9)))
    tuft(g, random.Random(9), 2.9, -1.0, 8, 1.0, .3, ("Herb", "Garden", "Garden", "Bread"))
    pebbles(g, random.Random(9), 10, 3.2, 1.9, .1, .26)


def canopy(g):
    """벽에 기댄 차양과 그 밑 살림: 기둥 둘, 처진 천, 선반과 단지. 폭 9, 깊이 5.4, 높이 7.6(등 y = 0)"""
    for s in (-1, 1):
        chunk(g, "Wood", (s * 4.2, -5.0, -.3), (s * 4.15, -4.9, 6.2), .24, .2, 6, s)
        bar(g, "Wood", (s * 4.15, -5.3, 6.1), (s * 4.15, -.05, 7.5), .22)
        bar(g, "Wood", (s * 4.15, -4.9, 4.7), (s * 4.15, -3.5, 6.4), .16)
        fr(g, "BasaltLight", s * 4.2, -4.9, -.1, 1.1, 1.0, .5, .7, .6, rz=s)
    bar(g, "Wood", (-4.7, -4.95, 6.2), (4.7, -4.95, 6.2), .24)
    bar(g, "Wood", (-4.7, -.16, 7.45), (4.7, -.16, 7.45), .24)
    n = 9
    for i in range(n):                                                                       # 줄무늬 천: 가운데가 처졌다
        x0, x1 = -4.5 + 9 * i / n, -4.5 + 9 * (i + 1) / n
        f = lambda x: -.35 * (1 - (x / 4.5) ** 2)
        rows = [(-.1, 7.62), (-1.8, 7.1 - .2), (-3.6, 6.62 - .2), (-5.2, 6.4)]
        for q, ((y0, z0), (y1, z1)) in enumerate(zip(rows, rows[1:])):
            u, v = (0 if q == 0 else 1), (0 if q == 2 else 1)
            a, b, c, e = (x0, y1, z1 + v * f(x0)), (x1, y1, z1 + v * f(x1)), (x1, y0, z0 + u * f(x1)), (x0, y0, z0 + u * f(x0))
            hexa(g, "Linen" if i % 2 else "Fabric", [(p[0], p[1], p[2]) for p in (a, b, c, e)], [(p[0], p[1], p[2] + .1) for p in (a, b, c, e)])
        d = .5 + .16 * (i % 2)
        hexa(g, "Linen" if i % 2 else "Fabric", [(x0 + .06, -5.26, 6.42 - d), (x1 - .06, -5.26, 6.42 - d), (x1 - .06, -5.18, 6.42 - d), (x0 + .06, -5.18, 6.42 - d)], [(x0, -5.26, 6.46), (x1, -5.26, 6.46), (x1, -5.18, 6.46), (x0, -5.18, 6.46)])
    for z in (1.5, 3.4):                                                                      # 벽 선반
        bx(g, "WoodLight", 0, -.7, z, 6.4, 1.3, .16, .03)
        for x in (-3.0, 0, 3.0):
            bx(g, "Wood", x, -.7, z - 1.6 if z < 2 else z - 1.78, .2, 1.1, 1.62 if z < 2 else 1.8, .02)
    for i, (x, z, s, m) in enumerate(((-2.4, 1.66, 1, "Terracotta"), (-1.3, 1.66, .8, "Brick"), (1.2, 1.66, .9, "Terracotta"), (2.4, 1.66, 1.05, "Terracotta"), (-2.0, 3.56, .7, "Copper"), (.8, 3.56, .8, "Terracotta"), (1.9, 3.56, .65, "Brick"))):
        lathe(g, m, x, -.7, z, [(.25 * s, 0), (.52 * s, .4 * s), (.48 * s, .9 * s), (.24 * s, 1.2 * s), (.34 * s, 1.35 * s)], 9)
    for i in range(3):
        bx(g, "Linen" if i % 2 else "FabricBlue", -.6, -.7, 3.56 + .2 * i, 1.2 - .1 * i, .8, .18, .05)
    bx(g, "Wood", 2.0, -2.9, .0, 2.0, 1.0, .2, .03)
    ash(g, -1.4, -3.4, -.03, 3.0, 1.3, .14, .1)
    pebbles(g, random.Random(2), 8, 3.6, 1.2, .1, .22, y=-4.4)


def plinth(g):
    """조각이 사라진 빈 대좌: 새김판, 깨진 갓, 발치의 꽃그릇. 4 × 4, 높이 5"""
    r = random.Random(25)
    bx(g, "MarbleDark", 0, 0, -.2, 4.4, 4.4, .75, .1)
    bx(g, "Marble", 0, 0, .52, 3.7, 3.7, .45, .16)
    bx(g, "MarbleWall", 0, 0, .95, 3.1, 3.1, 2.9, .05)
    for a in range(4):
        def face(t):
            bx(t, "Marble", 0, -1.56, 1.3, 2.4, .12, 2.2, .04)
            bx(t, "MarbleDark", 0, -1.6, 1.5, 2.0, .1, 1.8, .02)
            for i in range(4):
                bx(t, "Basalt", -.1 * (i % 2), -1.655, 2.95 - .36 * i, 1.6 - .25 * (i % 3), .03, .1, 0)
        L.transformed(g, ROT(a * PI / 2, 4, "Z"), face)
    slab(g, "Marble", 0, 0, 3.8, [(-1.9, -1.9), (.9, -1.9), (1.2, -1.3), (1.9, -.9), (1.9, 1.9), (-1.9, 1.9)], .5)
    fr(g, "MarbleDark", -.3, .3, 4.28, 2.4, 2.2, .3, 2.0, 1.7, rz=.1)
    fr(g, "Marble", -.6, .5, 4.5, .9, .7, .5, .5, .3, rz=.4)                                     # 부러진 발받침(조각은 없다)
    slab(g, "Marble", 2.7, -2.5, -.05, poly(r, 5, .8, .6), .5, 0, .1)
    lathe(g, "Terracotta", -1.2, -2.7, -.05, [(.35, 0), (.6, .55), (.5, .55), (.4, .3)], 9)
    tuft(g, r, -1.2, -2.7, 6, 1.0, .2)
    pebbles(g, r, 12, 3.0, 2.9, .1, .28)


# ---------------------------------------------------------------- 일터
def wedges(g):
    """쐐기 박은 돌덩이 6 × 4: 윗면에 구멍 줄과 나무 쐐기, 금이 내려갔다. 높이 3.5"""
    r = random.Random(31)
    fr(g, "BasaltLight", -1.6, 0, -.25, 3.0, 3.6, 3.4, 2.9, 3.4, .05)
    fr(g, "BasaltLight", 1.62, .05, -.25, 3.0, 3.5, 3.3, 2.86, 3.3, .02, 0, .02)
    bx(g, "Soot", 0, 0, -.2, .3, 3.2, 3.0, 0)
    for i in range(6):
        y = -1.4 + .56 * i
        bx(g, "Soot", .02, y, 2.7, .4, .34, .42, 0)
        fr(g, "WoodLight" if i % 3 else "Iron", .02, y, 2.75, .16, .24, .75 + .12 * (i % 3), .3, .3)
    for i in range(7):                                                                          # 정 자국
        for s in (-1, 1):
            bx(g, "Basalt", s * (.7 + .33 * i), -1.78 + (.02 if s < 0 else .06), .5 + .24 * (i % 4), .08, .1, 1.5, 0, ry=.3)
    for x, y, w in ((2.6, -2.4, .9), (-2.4, -2.5, 1.1), (.4, -2.3, .6), (3.6, .6, .8)):
        fr(g, "BasaltLight", x, y, -.1, w, w * .8, w * .6, w * .7, w * .5, rz=x)
    bar(g, "WoodLight", (-1.9, -.6, 3.25), (-.7, .4, 3.35), .15)                                  # 얹어 둔 메
    fr(g, "Iron", -.72, .38, 3.12, .5, .9, .5, .5, .9, rz=.7)
    pebbles(g, r, 22, 3.6, 2.8, .1, .34, ("BasaltLight", "MarbleDark"))
    ash(g, .3, -2.3, -.03, 3.2, 1.1, .18, .03)


def sled(g):
    """돌 썰매 8 × 4: 통나무 굴림대 위 날 둘, 밧줄로 맨 다듬돌. 높이 4.2"""
    for s in (-1, 1):
        bar(g, "Wood", (-3.6, s * 1.3, .85), (3.0, s * 1.3, .85), .44, .5)
        bar(g, "Wood", (2.9, s * 1.3, .85), (4.0, s * 1.3, 1.6), .4, .46)
    for x in (-3.0, -1.4, .2, 1.8):
        bx(g, "WoodLight", x, 0, 1.05, .5, 3.2, .26, .04)
    for i, x in enumerate((-3.2, -1.1, 1.0, 3.4)):
        chunk(g, "WoodLight" if i % 2 else "Wood", (x, -2.3, .28), (x + .2, 2.3, .28), .34, .32, 8, i)
    bx(g, "MarbleDark", -.8, 0, 1.3, 3.9, 2.5, 2.3, .14, rz=.02)
    bx(g, "Marble", -1.3, .1, 3.58, 1.8, 1.5, .7, .1, rz=.2)
    for x in (-2.0, .3):                                                                        # 묶은 밧줄
        for a, b in (((x, -1.32, 1.2), (x, -1.32, 3.64)), ((x, -1.32, 3.64), (x, 1.32, 3.64)), ((x, 1.32, 3.64), (x, 1.32, 1.2))):
            bar(g, "Straw", a, b, .13)
    p = [Vector(v) for v in ((3.9, 0, 1.3), (4.6, -.5, .5), (5.2, -.9, .08), (6.0, -.4, .06), (6.6, -1.1, .06))]
    bar(g, "Wood", (3.8, -1.4, 1.45), (3.8, 1.4, 1.45), .2)
    for a, b in zip(p, p[1:]):
        bar(g, "Straw", a, b, .16)
    pebbles(g, random.Random(5), 14, 4.2, 2.6, .1, .3)


def hoist(g):
    """세 다리 도르래 7 × 7: 매달린 다듬돌은 바닥에 걸터앉았다. 높이 10"""
    top = Vector((0, 0, 9.4))
    for i in range(3):
        a = PI / 2 + 2 * PI * i / 3
        f = Vector((3.4 * math.cos(a), 3.4 * math.sin(a), -.3))
        chunk(g, "Wood", f, top + Vector((-.25 * math.cos(a), -.25 * math.sin(a), .5)), .27, .2, 6, i)
        fr(g, "BasaltLight", f.x, f.y, -.1, 1.2, 1.1, .5, .8, .7, rz=a)
        if i:
            b = PI / 2
            q = Vector((3.4 * math.cos(b), 3.4 * math.sin(b), -.3))
            bar(g, "WoodLight", f + (top - f) * .22, q + (top - q) * .22, .17)
    for z in (8.7, 8.95, 9.2):
        lathe(g, "Straw", 0, 0, z, [(.5, 0), (.56, .1), (.5, .2)], 9)
    for z in (7.6, 3.9):                                                                        # 도르래 둘
        bx(g, "Iron", -.24, 0, z - .1, .08, .6, .9, 0)
        bx(g, "Iron", .24, 0, z - .1, .08, .6, .9, 0)
        L.transformed(g, T((0, 0, z + .3)) @ ROT(PI / 2, 4, "Y"), lambda t: lathe(t, "WoodLight", 0, 0, -.16, [(.42, 0), (.34, .1), (.34, .22), (.42, .32)], 10))
    bar(g, "Iron", (0, 0, 8.2), (0, 0, 8.8), .1)
    for y in (-.36, .36):
        bar(g, "Straw", (0, y, 7.9), (0, y * .9, 4.2), .1)
    bar(g, "Straw", (0, -.36, 7.9), (.7, -2.5, .9), .1)                                            # 당기는 줄과 감긴 자락
    for i in range(3):
        lathe(g, "Straw", .8, -2.7, .02 + .16 * i, [(.5 - .06 * i, 0), (.62 - .06 * i, .08), (.5 - .06 * i, .16), (.36, .1)], 10)
    bx(g, "MarbleDark", 0, .1, -.1, 2.8, 2.0, 1.9, .12, rz=.15, ry=.04)
    bar(g, "Iron", (0, 0, 3.8), (0, 0, 3.2), .12)
    for s in (-1, 1):
        bar(g, "Iron", (0, 0, 3.25), (s * 1.42, .1, 1.7), .12)
        bar(g, "Iron", (s * 1.42, .1, 1.75), (s * 1.42, .1, .8), .12)
    pebbles(g, random.Random(7), 14, 3.0, 2.8, .1, .3, ("MarbleDark", "BasaltLight"))
    ash(g, -.6, -1.6, -.03, 2.4, 1.2, .15, .1)


def chisels(g):
    """석공의 앉은 자리: 통나무 걸상, 다듬다 만 돌림띠 돌, 정·끌개·망치, 자. 5 × 4, 높이 2.6"""
    r = random.Random(13)
    bx(g, "MarbleDark", .6, .5, -.15, 2.8, 1.7, 1.5, .1, rz=-.1)
    bx(g, "Marble", .6, .5, 1.3, 2.9, 1.8, .4, .12, rz=-.1)
    bx(g, "Marble", -.1, .55, 1.66, 1.5, 1.7, .7, .1, rz=-.1)                                        # 아직 안 깎은 쪽
    for i in range(5):
        bx(g, "MarbleDark", 1.0 + .26 * i, -.42, 1.35, .1, .12, .34, 0, rz=-.1)
    chunk(g, "Wood", (-1.9, -.6, -.1), (-1.88, -.6, 1.25), .66, .6, 9, 1)
    lathe(g, "WoodLight", -1.88, -.6, 1.2, [(.54, 0), (.54, .08)], 9)
    for i, (x, y, a, ln) in enumerate(((1.2, .5, .3, .9), (1.7, .7, -.5, .8), (1.5, .15, 1.0, .7))):
        c, s = math.cos(a) * ln / 2, math.sin(a) * ln / 2
        bar(g, "Iron", (x - c, y - s, 1.78), (x + c, y + s, 1.78), .1)
        fr(g, "Iron", x + c, y + s, 1.72, .1, .24, .12, .08, .2, rz=a)
    bar(g, "WoodLight", (-.9, -1.6, .1), (.4, -1.9, .14), .13)                                       # 망치
    fr(g, "Iron", .45, -1.9, -.06, .5, 1.0, .46, .46, .9, rz=-.2)
    for a, b in (((-2.6, 1.3, .06), (-.6, 1.5, .06)), ((-2.6, 1.3, .06), (-2.4, 2.6, .06))):          # 곱자
        bar(g, "WoodLight", a, b, .26, .08)
    lathe(g, "Wood", -2.6, -1.8, -.05, [(.55, 0), (.65, .9), (.56, .9), (.5, .4)], 9)               # 연장통
    for i in range(5):
        a = i * 1.26
        bar(g, "Iron" if i % 2 else "WoodLight", (-2.6 + .2 * math.cos(a), -1.8 + .2 * math.sin(a), .4), (-2.6 + .5 * math.cos(a), -1.8 + .5 * math.sin(a), 1.7 + .15 * i), .1)
    pebbles(g, r, 26, 2.6, 2.0, .08, .26, ("Marble", "MarbleDark"))
    ash(g, .8, -.9, -.03, 2.4, 1.0, .16, .1, "Travertine")


def block_stack(g):
    """다듬은 돌 쌓은 것 7 × 5: 굄목 위 세 층, 숫자 새김. 높이 4.6"""
    for x in (-2.4, 0, 2.4):
        bar(g, "Wood", (x, -2.0, .1), (x, 2.1, .1), .3)
    for i, (x, y, z, w, d, h, rz) in enumerate(((-1.75, -.9, .25, 3.3, 1.7, 1.4, .01), (1.75, -.9, .25, 3.3, 1.7, 1.4, -.02), (-1.75, 1.0, .25, 3.3, 1.8, 1.4, 0), (1.7, 1.0, .25, 3.2, 1.8, 1.4, .03), (-1.1, -.2, 1.68, 3.2, 1.8, 1.4, .06), (2.0, .3, 1.68, 2.4, 1.8, 1.4, -.12), (-.3, .3, 3.11, 2.9, 1.7, 1.3, .3))):
        bx(g, ("MarbleDark", "Travertine", "MarbleWall")[i % 3], x, y, z, w, d, h, .11, rz=rz)
        for q in range(2):
            bx(g, "Soot", x - .3 + .3 * q, y - d / 2 - .005, z + .5, .07, .03, .5, 0, rz=0)
    fr(g, "MarbleDark", 3.6, -2.0, -.1, 1.4, 1.0, .8, 1.1, .7, rz=.4, rx=.1)
    pebbles(g, random.Random(17), 14, 4.0, 2.8, .1, .3, ("Marble", "MarbleDark"))
    tuft(g, random.Random(17), -3.6, -1.6, 7, 1.0, .3)


def coil(g):
    """밧줄 말이 둘과 풀린 자락, 부표. 5 × 4, 높이 1.6"""
    for x, y, r0, n in ((-1.0, .3, 1.35, 5), (1.7, -.6, .95, 3)):
        for i in range(n):
            q = r0 - .1 * (i % 2) - .05 * i
            lathe(g, "Straw" if i % 2 else "Leather", x + .04 * (i % 3), y, -.04 + .27 * i, [(q - .34, .05), (q - .1, 0), (q, .13), (q - .1, .28), (q - .34, .24)], 13)
    p = [(-1.9, -.8, .15), (-1.4, -1.6, .1), (-.3, -1.7, .1), (.4, -2.2, .1), (1.6, -2.0, .1), (2.3, -2.5, .1)]
    for a, b in zip(p, p[1:]):
        bar(g, "Straw", a, b, .2)
    for x, y, m in ((-2.6, -1.2, "Copper"), (-3.0, -.3, "WoodLight")):
        lathe(g, m, x, y, -.05, [(.2, 0), (.42, .25), (.42, .5), (.2, .75), (.08, .8)], 9)
    ash(g, .4, -1.3, -.05, 2.6, 1.0, .08, .1, "Soot")


def net_rack(g):
    """말리는 그물 걸이: 기둥 셋, 가로대 둘, 늘어진 그물과 부표. 폭 10, 높이 6"""
    for x in (-4.6, 0, 4.6):
        chunk(g, "Wood", (x, .1, -.4), (x + .06, 0, 6.0), .22, .18, 6, x)
        bar(g, "Wood", (x, 1.5, -.2), (x, 0, 4.4), .16)
        fr(g, "BasaltLight", x, -.4, -.1, .8, .7, .45, .5, .5, rz=x)
    bar(g, "Wood", (-5.1, 0, 5.6), (5.1, 0, 5.65), .2)
    bar(g, "Wood", (-5.0, .05, 3.2), (5.0, .05, 3.15), .15)
    f = lambda u, v: Vector((-4.3 + 8.6 * u, -.2 - .9 * v * v - .15 * math.sin(u * 9), 5.65 - v * (4.4 + .7 * math.sin(u * 7)) - .3 * math.sin(PI * ((u * 2) % 1)) * (1 - v)))
    for i in range(15):                                                                        # 그물코: 비스듬한 줄이 엇갈린다
        for j in range(7):
            a = f(i / 14, j / 7)
            for d in (-1, 1):
                if 0 <= i + d <= 14 and not (i in (9, 10) and j in (3, 4)):
                    bar(g, "Straw" if d > 0 else "Leather", a, f((i + d) / 14, (j + 1) / 7), .055)
    for i in range(8):
        p = f((i + .5) / 8, 1)
        lathe(g, "Copper" if i % 2 else "WoodLight", p.x, p.y, p.z - .3, [(.12, 0), (.26, .16), (.26, .32), (.12, .48)], 8)
    for i in range(3):
        fr(g, "Leather", 2.6 + .5 * i, -1.7 - .2 * i, -.06, 1.3, .9, .3, .8, .5, rz=i)
    pebbles(g, random.Random(5), 9, 4.0, 1.8, .1, .24)


def anchor(g):
    """바위에 기댄 쇠닻과 사슬. 6 × 4, 높이 4.8"""
    fr(g, "Basalt", .6, 1.0, -.3, 3.0, 2.2, 2.6, 2.2, 1.5, rz=.2)
    M = T((0, -.7, .2)) @ ROT(-.42, 4, "X") @ ROT(.12, 4, "Y")

    def body(t):
        bar(t, "Iron", (0, 0, 0), (0, 0, 4.4), .42)
        bar(t, "Wood", (-1.7, 0, 3.9), (1.7, 0, 3.9), .4, .44)
        for s in (-1, 1):
            q = [(0, 0), (.9, .12), (1.6, .7), (1.95, 1.5)]
            for i, (a, b) in enumerate(zip(q, q[1:])):
                bar(t, "Iron", (s * a[0], 0, a[1]), (s * b[0], 0, b[1]), .42 - .06 * i, .4 - .05 * i)
            hexa(t, "Iron", [(s * 1.95 - .35, -.5, 1.05), (s * 1.95 + .35, -.5, 1.05), (s * 1.95 + .35, .5, 1.05), (s * 1.95 - .35, .5, 1.05)], [(s * 2.0 - .06, -.1, 2.1), (s * 2.0 + .06, -.1, 2.1), (s * 2.0 + .06, .1, 2.1), (s * 2.0 - .06, .1, 2.1)])
            bx(t, "Iron", s * 1.0, 0, 3.72, .16, .56, .5, 0)
        for i in range(8):
            a, b = 2 * PI * i / 8, 2 * PI * (i + 1) / 8
            bar(t, "Iron", (.42 * math.cos(a), 0, 4.75 + .42 * math.sin(a)), (.42 * math.cos(b), 0, 4.75 + .42 * math.sin(b)), .16)
    L.transformed(g, M, body)
    p = [Vector((-2.8 + .42 * i, -1.9 - .5 * math.sin(i * .8), .1)) for i in range(15)]
    for i, (a, b) in enumerate(zip(p, p[1:])):
        bar(g, "Iron", a, b, .26 if i % 2 else .1, .1 if i % 2 else .26)
    ash(g, 0, -1.4, -.04, 3.0, 1.0, .16, .1)
    pebbles(g, random.Random(8), 11, 2.8, 2.0, .1, .3)


def creels(g):
    """고기 바구니 셋과 납작 궤짝, 소금 자루. 6 × 4, 높이 2.6(고기 없음)"""
    for q, (x, y, s, rx) in enumerate(((-1.8, .5, 1, 0), (.1, .9, 1.1, 0), (2.2, -1.2, .9, 1.45))):
        def basket(t):
            for i in range(6):
                o = .72 + .07 * i
                lathe(t, "WoodLight" if i % 2 else "Straw", 0, 0, .3 * i, [(o - .12, .02), (o, 0), (o + .09, .15), (o + .02, .29), (o - .12, .27)], 11)
            lathe(t, "Wood", 0, 0, .02, [(.66, 0), (.7, .12)], 11)
            for s2 in (-1, 1):
                bar(t, "Wood", (s2 * 1.1, -.25, 1.75), (s2 * 1.1, .25, 1.75), .14)
        L.transformed(g, T((x, y, .85 if rx else 0)) @ ROT(rx * .3, 4, "Z") @ ROT(rx, 4, "X") @ Matrix.Scale(s, 4), basket)
    bx(g, "WoodLight", 2.0, .9, 0, 2.2, 1.6, .7, .04, rz=.1)
    bx(g, "Wood", 2.05, .95, .72, 2.1, 1.5, .6, .04, rz=.22)
    for i in range(4):
        bx(g, "Wood", 1.2 + .55 * i, .1 + .05 * i, .1, .3, .08, .5, 0, rz=.1)
    for i in range(3):
        fr(g, "Linen", -2.2 + .8 * i, -1.3 - .2 * (i % 2), -.05, .9, .7, .7, .5, .4, rz=i)
    ash(g, .4, -1.5, -.04, 2.6, .9, .07, .1, "Soot")
    pebbles(g, random.Random(6), 8, 2.9, 1.9, .1, .2)


def boat(g):
    """뒤집어 굄목에 올린 작은 배 12 × 5: 떨어진 널 하나로 갈비뼈대가 보인다. 높이 3.6"""
    def sec(t):
        w, h = 2.3 * (1 - abs(t) ** 2.6) + .08, 2.5 * (1 - .25 * abs(t) ** 2)
        return [(-w, 0), (-w * .93, h * .42), (-w * .62, h * .8), (0, h), (w * .62, h * .8), (w * .93, h * .42), (w, 0)]
    n = 10
    for i in range(n):
        a, b = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
        A, B = sec(a), sec(b)
        for j in range(6):
            if (i, j) in ((6, 1), (7, 1), (3, 4)):
                continue
            q = [(a * 5.8, *A[j]), (b * 5.8, *B[j]), (b * 5.8, *B[j + 1]), (a * 5.8, *A[j + 1])]
            c = Vector((0, 0, .3))
            hexa(g, ("Wood", "WoodLight", "WoodDark", "WoodDark", "WoodLight", "Wood")[j], [(x, y * .92, .75 + (z - .1) * .95) for x, y, z in q], [(x, y, .8 + z) for x, y, z in q])
    for i in range(1, n):
        s = sec(-1 + 2 * i / n)
        x = (-1 + 2 * i / n) * 5.8
        for p, q in zip(s, s[1:]):
            bar(g, "WoodDark", (x, p[0] * .9, .78 + p[1] * .92), (x, q[0] * .9, .78 + q[1] * .92), .16)
    bar(g, "WoodDark", (-5.7, 0, 3.0), (-2, 0, 3.36), .26, .3)
    bar(g, "WoodDark", (-2, 0, 3.36), (2, 0, 3.36), .26, .3)
    bar(g, "WoodDark", (2, 0, 3.36), (5.7, 0, 3.0), .26, .3)
    for x in (-3, 3):
        bx(g, "Wood", x, 0, -.2, .6, 5.0, .95, .05)
    bx(g, "WoodLight", 1.0, -3.4, .0, 2.8, .5, .16, .03, rz=.2)
    lathe(g, "Copper", -1.6, -3.2, -.05, [(.4, 0), (.5, .8), (.42, .8), (.36, .4)], 9)                 # 역청 단지
    fr(g, "Soot", -1.6, -3.2, .3, .7, .7, .3, .5, .5)
    pebbles(g, random.Random(4), 10, 4.8, 3.2, .1, .26)


def lime_drip(g):
    """벽을 타고 굳은 석회: 층층 턱과 고드름. 폭 7, 높이 7(등 y = 0)"""
    r = random.Random(50)
    loft(g, "Travertine", [[(x * w, y * d, z) for x, y in ((-1, .1), (-.7, -.8), (-.1, -1), (.6, -.85), (1, .1))] for z, w, d in ((-.3, 3.0, 1.5), (1.6, 2.5, 1.1), (3.4, 2.0, .9), (5.0, 2.1, .6), (6.3, 2.5, .5))])
    for i, (x, z, w, d) in enumerate(((-.4, 6.2, 5.6, 1.0), (.7, 4.7, 4.6, 1.3), (-1.1, 3.3, 4.4, 1.6), (.5, 1.8, 5.2, 2.0), (-.3, .5, 6.4, 2.5))):
        q = [(x - w / 2, .15), *((x - w / 2 + w * t, -d * (.55 + .45 * math.sin(PI * t)) * r.uniform(.85, 1.1)) for t in (.08, .28, .5, .72, .92)), (x + w / 2, .15)]
        loft(g, ("Linen", "Travertine", "Parchment")[i % 3], [[(a * k + x * (1 - k), min(.15, b * k), z + e) for a, b in q] for k, e in ((.7, -.75), (.96, -.3), (1, 0), (.94, .12))])
        for j in range(8):
            t = (j + .5) / 8
            u, v = x - w * .44 + w * .88 * t, -d * (.5 + .42 * math.sin(PI * t))
            ln = min(z - .3, r.uniform(.5, 1.5))
            if ln > .3 and i < 4:
                chunk(g, "Linen" if j % 2 else "Parchment", (u, v, z - .25), (u, v, z - .3 - ln), .17, .03, 5, j)
    ash(g, 0, -2.6, -.05, 5.4, 1.4, .2, .02, "Linen")
    for i in range(6):
        fr(g, "Parchment", -2.8 + 1.1 * i, -2.9 - .4 * (i % 2), -.08, .6, .5, .4, .3, .2, rz=i)


def lime_mound(g):
    """석회 계단 못 9 × 8: 테 두른 얕은 접시 다섯에 물이 고였다. 높이 2.6"""
    r = random.Random(51)
    for i, (x, y, z, w, d) in enumerate(((.6, 1.4, 1.5, 2.3, 1.9), (-1.6, .5, .95, 2.1, 1.8), (1.9, -.6, .75, 2.2, 1.8), (-.4, -1.4, .35, 2.5, 1.7), (-2.9, -1.7, .05, 1.7, 1.4), (3.1, -2.2, .0, 1.5, 1.2))):
        p = [(a, b) for a, b in poly(r, 13, w, d, i)]
        loft(g, "Linen" if i % 2 else "Parchment", [[(x + a * k, y + b * k, v) for a, b in p] for k, v in ((1.12, -.3), (1.06, z * .6), (1.0, z + .55), (.86, z + .58), (.8, z + .34))])
        loft(g, "HotWater", [[(x + a * k, y + b * k, v) for a, b in p] for k, v in ((.7, z + .1), (.84, z + .44))])
        for j in range(0, 13, 2):
            a, b = p[j]
            chunk(g, "Travertine", (x + a * 1.0, y + b * 1.0, z + .45), (x + a * 1.09, y + b * 1.09, z * .3 - .1), .16, .1, 5, j)
    pebbles(g, r, 12, 4.4, 3.6, .12, .34, ("Linen", "Parchment"))


def towels(g):
    """수건 걸이: 가로대 셋에 널린 천과 매달린 긁개, 발치에 바구니. 폭 7, 높이 5.4"""
    for s in (-1, 1):
        chunk(g, "Wood", (s * 3.1, .7, -.2), (s * 3.05, 0, 5.4), .17, .14, 6, s)
        chunk(g, "Wood", (s * 3.1, -.7, -.2), (s * 3.05, 0, 5.3), .17, .14, 6, s)
        bar(g, "Wood", (s * 3.08, -.45, 1.5), (s * 3.08, .45, 1.5), .13)
    for y, z in ((0, 5.1), (-.25, 3.7), (.25, 3.7)):
        bar(g, "WoodLight", (-3.4, y, z), (3.4, y, z), .15)
    for x, w, y, z, h, m in ((-1.9, 1.6, 0, 5.1, 2.2, "Linen"), (.2, 1.5, 0, 5.1, 2.6, "Linen"), (2.0, 1.2, 0, 5.1, 1.8, "FabricBlue"), (-.9, 1.5, -.25, 3.7, 2.2, "Fabric"), (1.4, 1.7, .25, 3.7, 2.0, "Linen")):
        for s, k in ((-1, 1), (1, .8)):
            for i in range(3):
                x0, x1 = x - w / 2 + w * i / 3, x - w / 2 + w * (i + 1) / 3
                o = .06 * (i % 2)
                hexa(g, m, [(x0, y + s * (.2 + o) - .05, z - h * k), (x1, y + s * (.26 - o) - .05, z - h * k), (x1, y + s * (.26 - o) + .05, z - h * k), (x0, y + s * (.2 + o) + .05, z - h * k)], [(x0, y + s * .1 - .05, z + .09), (x1, y + s * .1 - .05, z + .09), (x1, y + s * .1 + .05, z + .09), (x0, y + s * .1 + .05, z + .09)])
    for i in range(3):                                                                          # 때 미는 긁개
        bar(g, "Bronze", (-2.75 + .3 * i, -.32, 3.65), (-2.75 + .3 * i, -.36, 3.0), .06)
        bar(g, "Bronze", (-2.75 + .3 * i, -.36, 3.0), (-2.6 + .3 * i, -.5, 2.6), .06, .14)
    for i in range(5):
        lathe(g, "Straw" if i % 2 else "WoodLight", 1.6, -1.6, .2 * i - .02, [(.6 + .05 * i, 0), (.7 + .05 * i, .1), (.6 + .05 * i, .2), (.5, .1)], 10)
    for i in range(3):
        L.transformed(g, T((1.35 + .3 * i, -1.6 + .15 * (i % 2), 1.0)) @ ROT(PI / 2, 4, "X") @ T((0, 0, -.35)), lambda t: lathe(t, "Linen" if i % 2 else "FabricBlue", 0, 0, 0, [(.2, 0), (.23, .06), (.23, .64), (.2, .7)], 8))
    ash(g, -.8, -.9, -.05, 2.8, 1.0, .07, .1, "Soot")


def clogs(g):
    """탕 앞 걸상과 나막신 세 켤레, 구리 대야·바가지. 6 × 4, 높이 2"""
    bx(g, "WoodLight", 0, .8, 1.35, 4.6, 1.3, .24, .05)
    for s in (-1, 1):
        bx(g, "Wood", s * 1.8, .8, -.1, .3, 1.1, 1.46, .04)
    bar(g, "Wood", (-1.8, .8, .5), (1.8, .8, .5), .16)

    def clog(t):
        slab(t, "WoodLight", 0, 0, .2, [(-.24, -.5), (.2, -.5), (.27, .1), (.16, .55), (-.18, .55), (-.27, .1)], .16)
        for y in (-.28, .24):
            bx(t, "Wood", 0, y, -.04, .42, .14, .26, 0)
        bx(t, "Leather", 0, .18, .34, .56, .26, .12, .03)
    for x, y, a in ((-1.9, -.7, .1), (-1.25, -.75, -.05), (.1, -1.0, .5), (.8, -.7, 1.1), (1.9, -.5, -.2), (2.5, -.6, -.1)):
        L.transformed(g, T((x, y, 0)) @ ROT(a + PI, 4, "Z"), clog)
    lathe(g, "Copper", -1.1, .8, 1.58, [(.4, 0), (.8, .3), (.9, .55), (.78, .55), (.6, .25)], 11)
    lathe(g, "HotWater", -1.1, .8, 1.75, [(.5, 0), (.68, .25)], 11)
    lathe(g, "Wood", 1.0, .8, 1.58, [(.3, 0), (.38, .4), (.3, .4), (.26, .2)], 9)
    bar(g, "Wood", (1.35, .8, 1.85), (2.0, .8, 1.95), .12)
    bx(g, "Linen", -2.6, -1.8, -.03, 1.1, .8, .22, .06, rz=.4)
    ash(g, .3, -1.2, -.05, 3.0, 1.3, .07, .05, "Soot")
    pebbles(g, random.Random(7), 7, 2.9, 1.9, .1, .2, ("Parchment", "MarbleDark"))


def bellows(g):
    """큰 풀무 7 × 3.4: 주름 가죽과 지렛대, 가마로 가는 쇠부리. 높이 4.6"""
    for s in (-1, 1):
        for x in (-2.2, 1.2):
            bx(g, "Wood", x, s * 1.3, -.2, .4, .4, 2.0, .04)
        bar(g, "Wood", (-2.6, s * 1.3, 1.7), (1.7, s * 1.3, 1.7), .3)
        bar(g, "Wood", (-.4, s * 1.45, -.2), (-.4, s * 1.45, 4.3), .3)
    def leaf(z, k):
        return [(-2.6, -.9 * k, z), (-1.6, -1.15 * k, z), (.6, -.9 * k, z), (2.3, -.22, z - (z - 1.95) * .75), (2.3, .22, z - (z - 1.95) * .75), (.6, .9 * k, z), (-1.6, 1.15 * k, z), (-2.6, .9 * k, z)]
    loft(g, "WoodLight", [leaf(1.86, 1.05), leaf(2.02, 1.05)])
    for i in range(4):
        z = 2.0 + .36 * i
        loft(g, "Leather", [leaf(z, .92), leaf(z + .18, 1.06), leaf(z + .37, .92)])
    loft(g, "WoodLight", [leaf(3.42, 1.05), leaf(3.6, 1.05)])
    for i in range(5):
        bx(g, "Iron", -2.2 + .8 * i, 0, 3.58, .12, 1.5 - .12 * i, .07, 0)
    chunk(g, "Iron", (2.1, 0, 1.98), (3.9, 0, 1.6), .26, .15, 8, 0)
    bar(g, "Wood", (-3.6, 0, 3.9), (.6, 0, 4.4), .26)
    bar(g, "Wood", (-.4, -1.5, 4.2), (-.4, 1.5, 4.2), .26)
    bar(g, "Straw", (-2.2, 0, 4.05), (-2.2, 0, 3.6), .1)
    for x, y in ((3.3, -1.0), (2.6, -1.7), (3.6, .9)):
        fr(g, "Soot", x, y, -.1, .7, .6, .45, .4, .3, rz=x)
    ash(g, 1.6, -1.8, -.03, 3.0, 1.1, .16, .1, "Soot")


def coal_heap(g):
    """석탄 더미와 꽂힌 삽, 칸막이 널. 8 × 6, 높이 3.2"""
    r = random.Random(61)
    p = poly(r, 12, 3.3, 2.3)
    loft(g, "Soot", [[(a * k, b * k + .5, z) for a, b in p] for k, z in ((1.05, -.2), (.8, .9), (.48, 2.0), (.16, 2.7))])
    for i in range(46):
        a, q = i * 2.4, math.sqrt((i + .5) / 46)
        w = r.uniform(.35, .8)
        z = 2.6 * (1 - q) ** 1.05
        fr(g, ("Soot", "Basalt", "Soot", "Iron")[i % 4], 3.4 * q * math.cos(a), 2.4 * q * math.sin(a) + .5, max(-.1, z - .15), w, w * .8, w * .7, w * .6, w * .5, rz=a, rx=r.uniform(-.4, .4), ry=r.uniform(-.4, .4))
    for x in (-3.4, 0, 3.4):
        bx(g, "Wood", x, 2.75, -.3, .3, .3, 3.0, .03)
    for i in range(4):
        bx(g, "WoodLight" if i % 2 else "Wood", 0, 2.55, .05 + .62 * i, 7.0 - (1.5 if i == 3 else 0), .16, .56, .03, ry=.01 * (-1) ** i)
    bar(g, "WoodLight", (1.4, -.9, 1.0), (2.3, -2.2, 3.7), .14)
    fr(g, "Iron", 1.35, -.8, .4, .8, .1, .9, .74, .1, 0, -.35)
    lathe(g, "Iron", -2.6, -2.2, -.04, [(.5, 0), (.7, .9), (.6, .9), (.45, .4)], 9)
    for i in range(5):
        fr(g, "Soot", -2.6 + .22 * math.cos(i * 1.3), -2.2 + .22 * math.sin(i * 1.3), .6, .4, .36, .4, .25, .2, rz=i)
    ash(g, .4, -2.4, -.04, 3.6, 1.1, .1, .05, "Soot")


def tongs(g):
    """집게 걸이: 긴 집게 넷과 갈고리, 담금 통. 폭 7, 높이 5.2"""
    for s in (-1, 1):
        bar(g, "Wood", (s * 2.8, 0, -.3), (s * 2.8, 0, 5.0), .3)
        bar(g, "Wood", (s * 2.8, -1.0, .0), (s * 2.8, 0, 1.6), .2)
        bar(g, "Wood", (s * 2.8, 1.0, .0), (s * 2.8, 0, 1.6), .2)
    for z in (4.6, 2.6):
        bar(g, "Wood", (-3.1, 0, z), (3.1, 0, z), .24)
    for i in range(5):
        x = -2.1 + 1.05 * i
        bar(g, "Iron", (x, -.1, 4.7), (x, -.42, 4.62), .08)
        if i == 3:
            bar(g, "Iron", (x, -.36, 4.6), (x, -.4, 1.0), .11)
            bar(g, "Iron", (x, -.4, 1.05), (x + .4, -.4, .85), .1)
            bar(g, "Iron", (x + .4, -.4, .85), (x + .45, -.4, 1.25), .1)
            continue
        ln = 3.4 + .25 * (i % 3)
        for s in (-1, 1):
            bar(g, "Iron", (x + s * .28, -.36, 4.55), (x - s * .05, -.38, 4.55 - ln * .68), .1)
            bar(g, "Iron", (x - s * .05, -.38, 4.55 - ln * .68), (x - s * .3, -.4, 4.55 - ln * .84), .12)
            bar(g, "Iron", (x - s * .3, -.4, 4.55 - ln * .84), (x - s * .03, -.4, 4.55 - ln), .12)
        fr(g, "Iron", x, -.38, 4.45 - ln * .68, .22, .22, .22, .2, .2)
    lathe(g, "Wood", 1.7, -1.7, -.05, [(.8, 0), (.92, 1.5), (.8, 1.5), (.75, .9)], 10)
    lathe(g, "HotWater", 1.7, -1.7, .2, [(.74, 0), (.8, 1.0)], 10)
    for z in (.3, 1.1):
        lathe(g, "Iron", 1.7, -1.7, z, [(.86 + .06 * z, 0), (.9 + .06 * z, .16)], 10)
    bx(g, "Iron", -1.4, -1.5, -.05, 1.8, .4, .3, .04, rz=.3)
    ash(g, -.5, -1.4, -.04, 3.0, .9, .1, .05, "Soot")


def brick_stack(g):
    """구운 벽돌 더미 7 × 4: 엇쌓은 네모 둘과 허문 한쪽, 덮어 둔 짚. 높이 4"""
    r = random.Random(71)
    for c, (x0, n) in enumerate(((-1.8, 8), (1.6, 5))):
        for j in range(n):
            for i in range(4):
                if c and j >= 4 and i > 1:
                    continue
                q = -1.35 + .9 * i
                m = ("Brick", "Terracotta", "Brick", "Tile")[(i + j * 3 + c) % 4]
                if j % 2:
                    bx(g, m, x0 + q * .92, 0, -.1 + .47 * j, .78, 3.2, .44, .05, rz=r.uniform(-.02, .02))
                else:
                    bx(g, m, x0, q * .92, -.1 + .47 * j, 3.2, .78, .44, .05, rz=r.uniform(-.02, .02))
    for i in range(9):
        bx(g, "Brick" if i % 3 else "Terracotta", 1.2 + .7 * (i % 4), -2.4 - .5 * (i // 4), -.07 + (.3 if i == 8 else 0), 1.2, .6, .42, .05, rx=.05, rz=i * 1.1)
    for i in range(10):
        fr(g, "Straw", -3.0 + .27 * i, -.8 + 1.6 * ((i * 3) % 5) / 5, 3.62, 1.3, .5, .16, 1.0, .3, rz=.8 * (i % 3 - 1))
    pebbles(g, r, 12, 3.6, 2.6, .1, .26, ("Brick", "Terracotta"))
    ash(g, -1.4, -2.2, -.04, 2.8, .8, .14, .05)


def molds(g):
    """주물 모래틀 셋과 쇠물 국자, 식은 쇠막대. 7 × 4, 높이 1.6"""
    for i, (x, y, rz) in enumerate(((-2.2, .5, .05), (.1, .7, -.04), (2.3, .3, .12))):
        def box(t):
            for s in (-1, 1):
                bx(t, "Wood", 0, s * 1.25, -.05, 2.0, .24, .95, .03)
                bx(t, "Wood", s * .95, 0, -.05, .24, 2.4, .95, .03)
                bar(t, "Iron", (s * 1.05, -.7, .45), (s * 1.3, 0, .45), .1)
                bar(t, "Iron", (s * 1.3, 0, .45), (s * 1.05, .7, .45), .1)
            bx(t, "Sand", 0, 0, 0, 1.7, 2.3, .74, 0)
            if i < 2:
                bx(t, "Soot", 0, 0, .7, .34 if i else 1.1, 1.7 if i else .3, .07, 0)
                bx(t, "Soot", 0, .4, .7, 1.0, .3, .07, 0)
            else:
                bx(t, "Iron", 0, 0, .66, .36, 1.8, .16, .02)
        L.transformed(g, T((x, y, 0)) @ ROT(rz, 4, "Z"), box)
    bar(g, "Iron", (-2.6, -1.5, .3), (.9, -1.7, .4), .13)
    lathe(g, "Iron", 1.3, -1.7, -.02, [(.3, 0), (.5, .3), (.52, .6), (.42, .6), (.3, .3)], 9)
    for i in range(4):
        bx(g, "Iron", 2.6 + .1 * i, -1.5 - .3 * (i % 2), .02 + .17 * (i // 2), 1.9, .24, .17, .02, rz=.3 * (i % 2) + .1)
    ash(g, .2, -1.0, -.04, 4.0, 1.0, .14, .02)
    ash(g, -2.4, -1.4, -.03, 1.4, .8, .1, .1, "Soot")


DETAIL = {
    "Shards_A": lambda g: slab_shards(g, 1), "Shards_B": lambda g: slab_shards(g, 2), "Heave": slab_heave, "Ash_Drift_A": lambda g: ash_drift(g, 1), "Ash_Drift_B": lambda g: ash_drift(g, 6), "Ash_Heap": ash_heap,
    "Gravel_A": lambda g: gravel(g, 1), "Gravel_B": lambda g: gravel(g, 2), "Obsid_A": lambda g: obsid(g, 1), "Obsid_B": lambda g: obsid(g, 2), "Sulfur": sulfur, "Lava_Rope_A": lambda g: lava_rope(g, 1), "Lava_Rope_B": lambda g: lava_rope(g, 7), "Lava_Blob": lava_blob,
    "Bush_Burnt": bush_burnt, "Bush_Ash": bush_ash, "Grass_A": lambda g: grass(g, 1), "Grass_B": lambda g: grass(g, 2), "Grass_Crack": grass_crack, "Stump": stump, "Root": root,
    "Drum_Half": drum_half, "Capital": capital, "Tiles_A": lambda g: tiles(g, 1), "Tiles_B": lambda g: tiles(g, 2), "Brick_Stub_A": lambda g: brick_stub(g, 1), "Brick_Stub_B": lambda g: brick_stub(g, 2), "Jar_Shards": jar_shards, "Mosaic": mosaic, "Inscription": inscription,
    "Drain": drain, "Curb": curb, "Water_Butt": water_butt, "Laundry": laundry, "Pots_A": lambda g: pots(g, 3), "Pots_B": lambda g: pots(g, 4), "Tools_A": lambda g: tools_lean(g, 0), "Tools_B": lambda g: tools_lean(g, 1), "Ladder": ladder, "Barrow": barrow,
    "Firewood": firewood, "Sacks": sacks, "Mat": mat, "Sign_Jar": lambda g: sign_shop(g, 0), "Sign_Bread": lambda g: sign_shop(g, 1), "Sign_Scale": lambda g: sign_shop(g, 2),
    "Wall_Crack": wall_crack, "Wall_Moss_A": lambda g: wall_moss(g, 1), "Wall_Moss_B": lambda g: wall_moss(g, 5), "Wall_Plaster_A": lambda g: wall_plaster(g, 1), "Wall_Plaster_B": lambda g: wall_plaster(g, 2),
    "Spears": spears, "Cairn": cairn, "Wheel_Broken": wheel_broken, "Planks": planks,
    # 2차(뒤에만 더한다: 이름 번호가 차례다)
    "Pave_A": lambda g: pave(g, 1, 14, 10, ((1, 4), (3, 1))), "Pave_B": lambda g: pave(g, 2, 10, 8, ((2, 2),)), "Court": court, "Furrow_A": lambda g: furrow(g, 1), "Furrow_B": lambda g: furrow(g, 2), "Bed_Stone": bed_stone, "Altar": altar,
    "Low_Wall_A": lambda g: low_wall(g, 1), "Low_Wall_B": lambda g: low_wall(g, 2), "Wall_Pier": wall_pier, "Rampart_A": lambda g: rampart(g, 1), "Rampart_B": lambda g: rampart(g, 2), "Gabion": gabion, "Load_Heap": load_heap, "Trough": trough, "Canopy": canopy, "Plinth": plinth,
    "Wedges": wedges, "Sled": sled, "Hoist": hoist, "Chisels": chisels, "Block_Stack": block_stack, "Coil": coil, "Net_Rack": net_rack, "Anchor": anchor, "Creels": creels, "Boat": boat,
    "Lime_Drip": lime_drip, "Lime_Mound": lime_mound, "Towels": towels, "Clogs": clogs, "Bellows": bellows, "Coal_Heap": coal_heap, "Tongs": tongs, "Brick_Stack": brick_stack, "Molds": molds,
}
PREFIX = {"D%02d" % i: "D_" + n for i, n in enumerate(DETAIL)}
SPLIT, STEP = int(os.environ.get("DETAIL_SPLIT", 15)), float(os.environ.get("DETAIL_STEP", 9.5))                 # 미리보기 한 장에 몇 개, 사이


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = os.environ.get("STREET_OUT", HERE)
    L.clear_scene()
    names, pre = args or list(DETAIL), {v: k for k, v in PREFIX.items()}
    objs, bad, info, total = [], [], {}, 0
    for n in names:
        g = R.G(pre["D_" + n])
        DETAIL[n](g)
        info["D_" + n] = points(g)
        mine, tris = finish(g)
        bad += check(mine)
        v = [q.co for o in mine for q in o.data.vertices]
        b = [f(q[i] for q in v) for i in range(3) for f in (min, max)]
        info["D_" + n]["box"] = [round(q, 2) for q in (-b[1], -b[0], b[4], b[5], b[2], b[3])]     # 로블록스 축 (x0, x1, 밑, 위, z0, z1)
        if tris > 20000:
            bad.append("%s 삼각형 %d" % (n, tris))
        print("  %-16s %2d 메시 %6d 삼각형  %s" % (n, len(mine), tris, info["D_" + n]["box"]))
        total += tris
        objs.append(mine)
    print("@@ 틀 %d · 메시 %d · 삼각형 %d · 이상:" % (len(names), sum(map(len, objs)), total), bad or "없음")
    if not args:
        json.dump(info, open(os.path.join(HERE, "KalodorDetail.json"), "w", encoding="utf-8"))
        mk = L.Group("RomanOrigin_Marker", L.material("Basalt", R.PALETTE))
        mk.box(0, 0, 0, .8, .8, .8)
        flat = [o for m in objs for o in m] + [mk.finish()]
        bpy.ops.object.select_all(action="DESELECT")
        for o in flat:
            o.select_set(True)
        bpy.context.view_layer.objects.active = flat[0]
        bpy.ops.export_scene.fbx(filepath=os.path.join(HERE, "KalodorDetail.fbx"), use_selection=True, global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                                 axis_forward="-Z", axis_up="Y", object_types={"MESH"}, mesh_smooth_type="FACE", use_mesh_modifiers=True, bake_space_transform=False)
        bpy.data.objects.remove(flat[-1], do_unlink=True)
    for o in (o for m in objs for o in m):
        o.hide_render = True
    man = L.Group("man", L.material("Linen", R.PALETTE))
    for x, z, w, h in ((-.5, 0, .98, 2), (.5, 0, .98, 2), (0, 2, 2, 2), (-1.5, 2, .98, 2), (1.5, 2, .98, 2), (0, 4, 1.2, 1.2)):
        man.box(x, 0, z + h / 2, w, 1.2 if z == 4 else 1, h)
    man = man.finish()
    bpy.context.scene.view_settings.exposure = 1.1
    for p in range(0, len(names), SPLIT):                                                    # 세 줄 × 다섯, 사람은 왼쪽 앞
        for i in range(p, min(p + SPLIT, len(names))):
            q = i - p
            for o in objs[i]:
                o.hide_render, o.location = False, (q % 5 * STEP, q // 5 * STEP, 2.6 if names[i].startswith("Sign_") else 0)
        man.location = (-.55 * STEP, 0, 0)
        L.render(out, "detail_%d" % (p // SPLIT), *(tuple(v * STEP / 9.5 for v in c) for c in ((16.5, -33, 27), (16.5, 8, 0))), (1800, 1150))
        print("  장", p // SPLIT, names[p:p + SPLIT])
        for i in range(p, min(p + SPLIT, len(names))):
            for o in objs[i]:
                o.hide_render = True
    print("done")


if __name__ == "__main__":
    main()
