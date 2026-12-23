# -*- coding: utf-8 -*-
"""
kalodor_wares.py — 칼로도르 가게·집 안의 세세한 살림(2026-12-23, 지열_실내_3). kalodor_furn.py 가 끝에서 불러 FURN 에 합친다.

사용자: "파트 수 제한도 풀었으니 이제 진짜 세세한거까지 다 만들고, (눈에 안 보이는 건 만들지 말기)".
눈높이 4.6 에서 보이는 쪽만 만든다. 좌표는 전부 손으로 놓았다. 앞 = -y, 벽에 붙는 것은 등이 y = 0, 천장에 다는 것은 천장이 z = 0.
HITS = 부딪히는 상자(폭, 깊이, 높이, 가운데 y) — build_kalodor.HIT 에 합쳐진다.
"""
import math

import bmesh  # noqa: E402

from mathutils import Matrix, Vector

import hanok_lib as L
import roman_lib as R
from kalodor_furn import FURN, amphora, ball, bench, bx, candle, coals, cup, disc, flask, jar, lathe, loaf, log, nail, plate, ring, rod, scroll, stool

PI = math.pi
HITS = {}


# ---------------------------------------------------------------- 도형
def ware(name, *hit):
    def deco(fn):
        FURN[name] = fn
        if hit:
            HITS[name] = hit
        return fn
    return deco


def more(name):
    """있던 가구에 가까이 볼 때의 디테일을 덧댄다(먼저 옛것을 짓고 이어서 짓는다)"""
    def deco(fn):
        old = FURN[name]

        def both(g):
            old(g)
            fn(g)
        FURN[name] = both
        return fn
    return deco


def mat(x, y, z, rx=0.0, ry=0.0, rz=0.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rx, 4, "X")


def sub(g, x, y, z, rz, fn, *a, rx=0.0, ry=0.0, **k):
    """fn 을 (x, y, z) 에 돌려 심는다(라디안)"""
    L.transformed(g, mat(x, y, z, rx, ry, rz), fn, *a, **k)


def turn(g, m, M, prof, seg=16):
    """아무 데나 눕힌 돌림꼴. M = 자리와 돌림"""
    vs = [M @ Vector((r * math.cos(2 * PI * k / seg), r * math.sin(2 * PI * k / seg), h)) for r, h in prof for k in range(seg)]
    n = len(prof)
    fs = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for i in range(n - 1) for k in range(seg)]
    g[m].add_mesh(vs, fs + [tuple(reversed(range(seg))), tuple(range((n - 1) * seg, n * seg))])


def torus(g, m, M, r, t, seg=20, n=6, a0=0.0, a1=2 * PI):
    """고리(밧줄 한 바퀴·손잡이). a0..a1 이 한 바퀴가 아니면 끝을 막는다"""
    full = a1 - a0 > 2 * PI - .01
    k = seg if full else seg + 1
    vs = []
    for i in range(k):
        a = a0 + (a1 - a0) * i / seg
        for j in range(n):
            b = 2 * PI * j / n
            q = r + t * math.cos(b)
            vs.append(M @ Vector((q * math.cos(a), q * math.sin(a), t * math.sin(b))))
    fs = [(i * n + j, i * n + (j + 1) % n, (i + 1) % k * n + (j + 1) % n, (i + 1) % k * n + j) for i in range(k if full else k - 1) for j in range(n)]
    if not full:
        fs += [tuple(range(n)), tuple(range((k - 1) * n, k * n))]
    g[m].add_mesh(vs, fs)


def rope(g, m, pts, r=.05, seg=6):
    for a, b in zip(pts, pts[1:]):
        rod(g, m, a, b, r, seg=seg)


def sag(a, b, drop, n=8):
    """a..b 를 잇는 늘어진 줄의 점들"""
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, i / n) - Vector((0, 0, drop * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]


def sheet(g, m, fn, nu, nv, t=.05):
    """천 한 장: fn(u, v) → 자리(0..1). 두께를 주어 닫는다"""
    P = [[Vector(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    vs = []
    for s in (1, -1):
        for i in range(nu + 1):
            for j in range(nv + 1):
                du = P[min(i + 1, nu)][j] - P[max(i - 1, 0)][j]
                dv = P[i][min(j + 1, nv)] - P[i][max(j - 1, 0)]
                vs.append(P[i][j] + du.cross(dv).normalized() * s * t / 2)
    w, o = nv + 1, (nu + 1) * (nv + 1)
    fs = []
    for i in range(nu):
        for j in range(nv):
            a, b, c, d = i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1
            fs += [(a, b, c, d), (o + d, o + c, o + b, o + a)]
    edge = [i * w for i in range(nu + 1)] + [nu * w + j for j in range(1, nv + 1)] + [i * w + nv for i in range(nu - 1, -1, -1)] + [j for j in range(nv - 1, 0, -1)]
    for a, b in zip(edge, edge[1:] + edge[:1]):
        fs.append((b, a, o + a, o + b))
    g[m].add_mesh(vs, fs)


def drape(g, m, x, y, z, w, h, fold=.09, n=4, nu=20, t=.05, ph=0.0, flare=.0, rz=0.0):
    """늘어뜨린 천: 윗단 (x, y, z) 가운데, 폭 w, 아래로 h. 아래로 갈수록 주름이 깊다"""
    c, s = math.cos(rz), math.sin(rz)

    def f(u, v):
        q = (u - .5) * w * (1 + flare * v)
        d = fold * (.35 + .65 * v) * math.sin(u * n * 2 * PI + ph + .5 * math.sin(v * 3))
        return x + c * q - s * d, y + s * q + c * d, z - v * h - .05 * math.sin(u * 5 + ph) * v
    sheet(g, m, f, nu, 6, t)


# ---------------------------------------------------------------- 작은 물건
def mug(g, x, y, z, s=1.0, rz=0.0, full=True, m="Wood"):
    """널로 짠 술잔: 쇠테 둘, 손잡이"""
    lathe(g, m, x, y, z, [(.25 * s, 0), (.27 * s, .04 * s), (.23 * s, .56 * s), (.24 * s, .6 * s), (.19 * s, .6 * s), (.19 * s, .46 * s)], 12)
    for h, r in ((.1, .275), (.42, .25)):
        lathe(g, "Iron", x, y, z + h * s, [(r * s - .02, 0), (r * s, .01), (r * s, .07 * s), (r * s - .02, .08 * s)], 12)
    c, q = math.cos(rz), math.sin(rz)
    rope(g, m, [(x + c * a * s, y + q * a * s, z + h * s) for a, h in ((.23, .5), (.42, .48), (.45, .3), (.38, .14), (.24, .12))], .04 * s)
    if full:
        lathe(g, "Linen", x, y, z + .5 * s, [(.18 * s, 0), (.2 * s, .1 * s), (.1 * s, .16 * s)], 10)


def bottle(g, x, y, z, m="GlassGreen", s=1.0, lie=None):
    """목 긴 술병 + 이름표 + 밀랍 마개. lie = 눕힌 방향"""
    M = mat(x, y, z) if lie is None else mat(x, y, z + .22 * s, 0, PI / 2, lie)
    turn(g, m, M, [(.19 * s, 0), (.22 * s, .05 * s), (.22 * s, .62 * s), (.17 * s, .78 * s), (.07 * s, .95 * s), (.07 * s, 1.22 * s), (.09 * s, 1.24 * s)], 14)
    turn(g, "Parchment", M, [(.215 * s, .2 * s), (.228 * s, .21 * s), (.228 * s, .48 * s), (.215 * s, .49 * s)], 14)
    turn(g, "PlasterRed", M, [(.085 * s, 1.18 * s), (.085 * s, 1.34 * s), (.05 * s, 1.36 * s)], 10)


def books(g, x, y, z, rows):
    """꽂힌 책: rows = [(두께, 높이, 깊이, 빛깔, 기울기)], 책등이 앞(-y). 돌려주는 값 = 끝난 x"""
    for w, h, d, m, lean in rows:
        cx = x + w / 2 + abs(math.sin(lean)) * h / 2

        def one(g):
            bx(g, m, 0, 0, 0, w, d, h, .03)
            g["Parchment"].box(0, .03, h - .01, w - .07, d - .1, .05)
            for k in (.16, .32, .72, .86):
                g["FabricGold" if k in (.32, .72) else m].box(0, -d / 2 - .012, h * k, w * .94, .05, .035)
        sub(g, cx, y, z, 0, one, ry=lean)
        x = cx + w / 2 + abs(math.sin(lean)) * h / 2 + .015
    return x


def book_flat(g, x, y, z, w, d, h, m, rz=0.0):
    """눕힌 책: 겉장 둘과 속종이"""
    bx(g, m, x, y, z, w, d, .05, .01, rz=rz)
    if h > .11:                                                                                 # 펼친 책의 겉장(h .1)은 속종이가 없다
        bx(g, "Parchment", x, y, z + .05, w - .08, d - .08, h - .1, .01, rz=rz)
    bx(g, m, x, y, z + h - .05, w, d, .05, .01, rz=rz)
    c, s = math.cos(rz), math.sin(rz)
    bx(g, m, x - c * (w / 2 - .02), y - s * (w / 2 - .02), z, .06, d, h, .02, rz=rz)


def basket(g, x, y, z, r=.6, h=.6, fill=None, hoop=True, rz=0.0):
    """짚으로 엮은 바구니: 엮은 켜가 도드라진다"""
    n = max(4, round(h / .11))
    pr = [(r * .78 + r * .22 * i / n + (.035 if i % 2 else 0), h * i / n) for i in range(n + 1)]
    lathe(g, "Straw", x, y, z, [(r * .7, 0)] + pr + [(r * 1.06, h + .02), (r * 1.04, h + .08), (r * .9, h + .06), (r * .86, h * .55)], 18)
    if hoop:
        torus(g, "Straw", mat(x, y, z + h, PI / 2, 0, rz), r * .97, .045, 12, 6, 0, PI)
    if fill:
        for k, (a, q, dz) in enumerate(((.2, .5, 0), (1.5, .52, .03), (2.7, .48, 0), (4.0, .5, .04), (5.2, .52, .01), (.9, .05, .16))):
            ball(g, fill[k % len(fill)], x + r * q * math.cos(a), y + r * q * math.sin(a), z + h * .72 + dz, r * .32, seg=10)


def bucket(g, x, y, z, s=1.0, m="HotWater", tip=0.0):
    M = mat(x, y, z, tip)
    turn(g, "WoodLight", M, [(.42 * s, 0), (.56 * s, .9 * s), (.5 * s, .9 * s), (.45 * s, .62 * s)], 16)
    for h, r in ((.14, .45), (.66, .535)):
        turn(g, "Iron", M, [(r * s - .02, h * s), (r * s + .015, h * s), (r * s + .03, (h + .1) * s), (r * s, (h + .1) * s)], 16)
    if m:
        turn(g, m, M, [(.44 * s, .6 * s), (.47 * s, .7 * s)], 16)
    torus(g, "Iron", M @ mat(0, 0, .86 * s, PI / 2 - .5), .55 * s, .025 * s, 12, 5, 0, PI)


def sack(g, x, y, z, s=1.0, m="Linen", fill=None, lean=0.0, rz=0.0):
    """자루: 배가 처지고 목을 묶었다. fill = 벌어진 아가리에 담긴 것"""
    M = mat(x, y, z, 0, lean, rz)
    pr = [(.6, 0), (.82, .16), (.88, .45), (.8, .95), (.62, 1.3)]
    if fill:
        turn(g, m, M, [(r * s, h * s) for r, h in pr + [(.7, 1.36), (.72, 1.46), (.6, 1.47), (.55, 1.2)]], 16)
        turn(g, fill, M, [(.54 * s, 1.2 * s), (.5 * s, 1.36 * s), (.24 * s, 1.52 * s), (.04 * s, 1.56 * s)], 14)
    else:
        turn(g, m, M, [(r * s, h * s) for r, h in pr + [(.22, 1.55), (.17, 1.63), (.3, 1.8), (.36, 1.95), (.2, 1.9)]], 16)
        torus(g, "Leather", M @ mat(0, 0, 1.6 * s), .2 * s, .045 * s, 12, 5)
        turn(g, "Leather", M @ mat(.2 * s, -.1 * s, 1.6 * s, .3, 2.2), [(.03 * s, 0), (.03 * s, .5 * s)], 5)
    for a in (.6, 2.2, 3.9, 5.3):                                                          # 솔기와 접힌 자국
        p = [M @ Vector((r * s * math.cos(a) * 1.01, r * s * math.sin(a) * 1.01, h * s)) for r, h in pr[1:]]
        rope(g, m, p, .035 * s, 5)


def crate(g, x, y, z, w=2.2, d=1.8, h=1.6, rz=0.0, lid=True, tag=False):
    """널 궤짝: 귀기둥, 널 사이 틈, 못, 가새"""
    def one(g):
        n = max(2, round(h / .5))
        bh = h / n
        bx(g, "Soot", 0, 0, .04, w - .3, d - .3, h * (.96 if lid else .5), .01)
        for i in range(n):
            for s in (-1, 1):
                a, b = ("WoodLight", "Wood") if (i + (s > 0)) % 2 else ("Wood", "WoodLight")
                bx(g, a, 0, s * (d / 2 - .07), i * bh + .02, w, .12, bh - .05, .025)
                bx(g, b, s * (w / 2 - .07), 0, i * bh + .02, .12, d - .2, bh - .05, .025)
        for sx in (-1, 1):
            for sy in (-1, 1):
                bx(g, "Wood", sx * (w / 2 - .1), sy * (d / 2 + .01), 0, .24, .12, h, .03)
                for i in range(n):
                    nail(g, "Iron", sx * (w / 2 - .1), sy * (d / 2 + .075), (i + .5) * bh, .035)
        for s in (-1, 1):
            g["WoodLight"].obox(0, s * (d / 2 + .015), h / 2, .2, .08, math.hypot(w - .5, h - .1), ry=s * math.atan2(w - .5, h - .1))
        if lid:
            k = max(3, round(d / .5))
            for i in range(k):
                bx(g, "WoodLight" if i % 2 else "Wood", 0, -d / 2 + (i + .5) * d / k, h, w + .06, d / k - .03, .1, .025, rz=.006 * (i % 3 - 1))
        if tag:
            bx(g, "Parchment", w * .22, -d / 2 - .1, h * .4, .5, .02, .36, .004, ry=.1)
            nail(g, "Iron", w * .22, -d / 2 - .11, h * .4 + .3, .03)
    sub(g, x, y, z, rz, one)


def cheese(g, x, y, z, r=.5, h=.34, cut=True, m="Cheese"):
    """치즈: 한 조각 베어 낸 덩이"""
    a = [.5 + i * (5.5 if cut else 2 * PI) / 16 for i in range(17 if cut else 16)]
    R.prism(g[m], ([(x, y)] if cut else []) + [(x + r * math.cos(q), y + r * math.sin(q)) for q in a], z, z + h, axis="z")
    if cut:
        R.prism(g[m], [(x + .55 * r + v[0], y - .75 * r + v[1]) for v in ((0, 0), (r * .8, .12), (r * .78, .42))], z, z + h, axis="z")


def braid(g, x, y, z, n=7, m="Terracotta", r=.17):
    """엮어 매단 양파·마늘 줄(윗끝 z)"""
    rod(g, "Straw", (x, y, z), (x + .04, y, z - .25 - n * r * .95), .05, seg=6)
    for i in range(n):
        q = (-1, 1, .15)[i % 3]
        ball(g, m, x + q * r * .85, y - .06 - .07 * (i % 2), z - .3 - i * r * .95, r, r * .92, 10)
        rod(g, "Straw", (x + q * r * .85, y - .06, z - .3 - i * r * .95 + r * .8), (x, y, z - .12 - i * r * .95 + r), .025, seg=5)


def ham(g, x, y, z, s=1.0):
    """매단 훈제 고기: 천 주머니와 끈 자국"""
    turn(g, "PlasterRed", mat(x, y, z - 1.75 * s), [(.1 * s, 0), (.36 * s, .2 * s), (.42 * s, .55 * s), (.3 * s, 1.0 * s), (.14 * s, 1.35 * s), (.1 * s, 1.45 * s)], 14)
    for h, r in ((.35, .415), (.7, .4), (1.02, .3)):
        torus(g, "Straw", mat(x, y, z + (-1.75 + h) * s, .12), r * s, .025 * s, 14, 5)
    rod(g, "Straw", (x, y, z - .4 * s), (x, y, z), .03, seg=5)


def coil(g, x, y, z, r=.7, t=.09, n=4, m="Straw", tail=True):
    """사려 놓은 밧줄"""
    for i in range(n):
        torus(g, m, mat(x + .03 * (i % 2), y - .02 * (i % 3), z + t + i * t * 1.7, .02 * (i % 3 - 1), .03 * (i % 2)), r - .04 * (i % 3), t, 22, 6)
        if i % 2 == 0:
            torus(g, m, mat(x, y, z + t + i * t * 1.7), r - t * 2.2, t, 20, 6)
    if tail:
        rope(g, m, [(x + r, y, z + n * t * 1.6), (x + r + .25, y - .3, z + t * 1.6), (x + r + .2, y - .75, z + t), (x + r + .6, y - 1.0, z + t)], t)


def boot(g, x, y, z, rz=0.0, m="Leather"):
    def one(g):
        bx(g, m, 0, -.2, .06, .3, .8, .26, .1)
        bx(g, "Soot", 0, -.18, 0, .34, .86, .08, .02)
        lathe(g, m, 0, .05, .1, [(.17, 0), (.18, .3), (.16, .55), (.21, 1.0), (.23, 1.06), (.17, 1.06), (.16, .85)], 12)
        for k in (.42, .72):
            torus(g, "Iron" if k > .5 else m, mat(0, .05, k), .185, .025, 12, 5)
    sub(g, x, y, z, rz, one)


def hat(g, x, y, z, s=1.0, tilt=0.0):
    M = mat(x, y, z, tilt)
    turn(g, "Straw", M, [(.62 * s, 0), (.66 * s, .03), (.4 * s, .1 * s), (.33 * s, .14 * s), (.3 * s, .38 * s), (.2 * s, .46 * s)], 18)
    turn(g, "Fabric", M, [(.34 * s, .13 * s), (.35 * s, .14 * s), (.325 * s, .24 * s), (.31 * s, .24 * s)], 18)


def bolt(g, x, y, z, m, ln=1.6, r=.2, rz=0.0, end="Linen"):
    """감은 옷감: 나무 심, 겹쳐 말린 끝, 늘어진 자락"""
    M = mat(x, y, z + r, 0, PI / 2, rz)
    turn(g, m, M @ mat(0, 0, -ln / 2), [(r, 0), (r, ln)], 16)
    turn(g, "Wood", M @ mat(0, 0, -ln / 2 - .1), [(r * .3, 0), (r * .3, ln + .2)], 8)
    for s in (-1, 1):
        for q in (.55, .8):
            torus(g, end, M @ mat(0, 0, s * ln / 2), r * q, .015, 14, 4)
    turn(g, end, M @ mat(0, 0, -ln * .06), [(r * 1.0, 0), (r * 1.05, .01), (r * 1.05, ln * .12), (r * 1.0, ln * .12 + .01)], 16)


def fold(g, x, y, z, w, d, hs, rz=0.0):
    """개켜 쌓은 천: hs = [(높이, 빛깔)]. 앞쪽 접힌 등이 둥글다. 돌려주는 값 = 윗면"""
    def one(g):
        q = 0
        for i, (h, m) in enumerate(hs):
            u = .03 * ((i * 2) % 3 - 1)
            n = max(2, round(h / .13))
            for j in range(n):
                bx(g, m, u, 0, q + j * h / n, w - .05 * (j % 2), d - .04 * ((i + j) % 2), h / n - .012, h / n * .42)
            q += h
    sub(g, x, y, z, rz, one)
    return z + sum(h for h, _ in hs)


def tag(g, x, y, z, rz=0.0, w=.34, lean=.25):
    """값을 적은 작은 나무 팻말"""
    def one(g):
        bx(g, "Parchment", 0, 0, 0, w, .03, w * .62, .006)
        for k in (.32, .56):
            g["Soot"].box(-.02, -.02, w * .62 * k, w * .66, .01, .025)
        rod(g, "WoodLight", (0, .02, -.02), (0, .16, 0), .02, seg=5)
    sub(g, x, y, z, rz, one, rx=-lean)


def oil(g, x, y, z, rz=0.0, s=1.0, lit=True):
    """토기 기름등: 부리에 심지, 심지 끝 그을음"""
    c, q = math.cos(rz) * s, math.sin(rz) * s
    lathe(g, "Terracotta", x, y, z, [(.16 * s, 0), (.3 * s, .1 * s), (.31 * s, .18 * s), (.2 * s, .27 * s), (.1 * s, .28 * s), (.08 * s, .22 * s)], 16)
    rod(g, "Terracotta", (x + c * .2, y + q * .2, z + .16 * s), (x + c * .5, y + q * .5, z + .22 * s), .1 * s, .075 * s, 8)
    torus(g, "Terracotta", mat(x - c * .34, y - q * .34, z + .17 * s, PI / 2, 0, rz), .1 * s, .03 * s, 10, 5)
    rod(g, "Soot", (x + c * .47, y + q * .47, z + .24 * s), (x + c * .53, y + q * .53, z + .35 * s), .03 * s, seg=6)
    lathe(g, "Soot", x + c * .46, y + q * .46, z + .255 * s, [(.085 * s, 0), (.07 * s, .03 * s)], 8)
    if lit:
        lathe(g, "Glow", x + c * .53, y + q * .53, z + .32 * s, [(.02 * s, 0), (.065 * s, .09 * s), (.05 * s, .17 * s), (.006, .34 * s)], 8)


def lantern(g, x, y, z, s=1.0, lit=True):
    """쇠 손등: 유리 네 쪽, 심지, 그을은 지붕, 고리 손잡이. z = 밑면"""
    bx(g, "Iron", x, y, z, .7 * s, .7 * s, .1 * s, .02)
    for a in (-1, 1):
        for b in (-1, 1):
            bx(g, "Iron", x + a * .29 * s, y + b * .29 * s, z + .1 * s, .07 * s, .07 * s, .8 * s, .01)
        bx(g, "AmberPale", x + a * .28 * s, y, z + .12 * s, .02, .5 * s, .76 * s, .001)
        bx(g, "Iron", x + a * .3 * s, y, z + .46 * s, .03, .54 * s, .04 * s, .001)
        bx(g, "Iron", x, y + a * .3 * s, z + .46 * s, .54 * s, .03, .04 * s, .001)
    lathe(g, "Linen", x, y, z + .1 * s, [(.12 * s, 0), (.13 * s, .05 * s), (.09 * s, .08 * s), (.085 * s, .3 * s)], 10)
    rod(g, "Soot", (x, y, z + .38 * s), (x, y, z + .47 * s), .015 * s, seg=5)
    if lit:
        lathe(g, "Glow", x, y, z + .43 * s, [(.02 * s, 0), (.07 * s, .09 * s), (.05 * s, .18 * s), (.005, .33 * s)], 8)
    lathe(g, "Iron", x, y, z + .9 * s, [(.52 * s, 0), (.5 * s, .05 * s), (.2 * s, .3 * s), (.2 * s, .38 * s)], 4)
    lathe(g, "Soot", x, y, z + 1.27 * s, [(.17 * s, 0), (.2 * s, .06 * s), (.08 * s, .12 * s)], 8)
    torus(g, "Iron", mat(x, y, z + 1.4 * s, PI / 2, 0, .5), .2 * s, .03 * s, 14, 5)


def leaf(g, x, y, z, m="Herb", n=7, r=.4, k=0.0):
    """잎 무더기"""
    for i in range(n):
        a, q = i * 2.4 + k, r * (.25 + .11 * (i % 7))
        g[m].obox(x + q * math.cos(a), y + q * math.sin(a), z + .04 + .035 * (i % 4), r * .62, r * .24, .025, rz=a + .4, ry=.25 * ((i % 3) - 1), rx=.2 * (i % 2))


def bunch(g, x, y, z, h=1.5, m="Herb", tip=None, k=0.0):
    """거꾸로 매단 말린 풀 한 다발(윗끝 z): 끈, 줄기, 잎"""
    rod(g, "Straw", (x, y, z), (x, y, z - .22), .02, seg=5)
    lathe(g, "Straw", x, y, z - .32, [(.075, 0), (.09, .03), (.09, .1), (.07, .13)], 8)
    for i in range(9):
        a = i * 2.4 + k
        q, e = (.09 + .032 * i) * h * .75, h * (.78 + .06 * (i % 4))
        t = Vector((x + q * math.cos(a), y + q * math.sin(a), z - .3 - e))
        rod(g, m, (x + .03 * math.cos(a), y + .03 * math.sin(a), z - .28), t, .018, seg=4)
        for j, f in enumerate((.5, .72, .92)):
            p = Vector((x, y, z - .28)).lerp(t, f)
            g[m].obox(p.x, p.y, p.z, .26, .1, .025, rz=a + j * 1.4, ry=.7)
        if tip and i % 2 == 0:
            ball(g, tip, t.x, t.y, t.z, .075, seg=6)


def knife(g, x, y, z, rz=0.0, ln=.8):
    c, s = math.cos(rz), math.sin(rz)
    bx(g, "Silver", x + c * ln * .3, y + s * ln * .3, z + .02, ln * .62, .13, .03, .008, rz=rz)
    rod(g, "Wood", (x - c * ln * .02, y - s * ln * .02, z + .05), (x - c * ln * .4, y - s * ln * .4, z + .05), .05, seg=8)


def chair(g, x, y, rz=0.0, z=0.0, seat="Leather"):
    """등받이 의자(앉은 이가 -y 를 본다)"""
    def one(g):
        for a in (-1, 1):
            rod(g, "Wood", (a * .72, -.68, 0), (a * .68, -.62, 1.55), .1, seg=8)
            rod(g, "Wood", (a * .74, .74, 0), (a * .64, .92, 3.6), .1, .08, 8)
            ball(g, "Wood", a * .64, .92, 3.64, .12, seg=8)
            rod(g, "Wood", (a * .7, -.66, .6), (a * .72, .76, .6), .055, seg=6)
        rod(g, "Wood", (-.7, -.66, .85), (.7, -.66, .85), .055, seg=6)
        bx(g, "WoodLight", 0, 0, 1.5, 1.7, 1.6, .16, .05)
        bx(g, seat, 0, -.03, 1.64, 1.46, 1.36, .13, .06)
        for i, (zz, q) in enumerate(((2.2, .84), (2.75, .88), (3.25, .9))):
            bx(g, "WoodLight", 0, q, zz, 1.3, .1, .3, .04)
    sub(g, x, y, z, rz, one)


def coins(g, x, y, z, n, m="Gold"):
    for i in range(n):
        lathe(g, m, x + .015 * (i * 2 % 3 - 1), y + .015 * (i % 3 - 1), z + i * .055, [(.13, 0), (.14, .01), (.14, .045), (.13, .05)], 12)


def scales(g, x, y, z, s=1.0, rz=0.0, tilt=.12):
    """접시저울"""
    def one(g):
        lathe(g, "Wood", 0, 0, 0, [(.5, 0), (.5, .08), (.4, .12)], 16)
        lathe(g, "Bronze", 0, 0, .1, [(.16, 0), (.07, .12), (.05, 1.6), (.1, 1.66), (.04, 1.86)], 10)
        q = math.sin(tilt) * .95
        rod(g, "Bronze", (-.95, 0, 1.68 - q), (.95, 0, 1.68 + q), .04, seg=8)
        rod(g, "Iron", (0, -.06, 1.4), (0, -.06, 1.62), .015, seg=5)
        for a in (-1, 1):
            h = 1.66 + a * q
            for k in (0, 2.1, 4.2):
                rod(g, "Bronze", (a * .95, 0, h), (a * .95 + .3 * math.cos(k), .3 * math.sin(k), h - .85), .012, seg=4)
            lathe(g, "Bronze", a * .95, 0, h - .95, [(.1, 0), (.3, .06), (.35, .12), (.3, .12), (.1, .06)], 16)
    L.transformed(g, mat(x, y, z, 0, 0, rz) @ Matrix.Scale(s, 4), one)


# ---------------------------------------------------------------- 창: 납틀 유리(네온 아님)
TONES = ("Amber", "AmberDeep", "Amber", "AmberPale", "Amber", "AmberDeep", "AmberGreen", "Amber", "AmberDeep", "Amber", "AmberPale")


def _clip(pts, x0, x1, z0, z1):
    for ax, lim, sg in ((0, x0, 1), (0, x1, -1), (1, z0, 1), (1, z1, -1)):
        out = []
        for i, p in enumerate(pts):
            q = pts[(i + 1) % len(pts)]
            a, b = (p[ax] - lim) * sg, (q[ax] - lim) * sg
            if a >= 0:
                out.append(p)
            if (a > 0 > b) or (a < 0 < b):
                t = a / (a - b)
                out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        pts = out
        if len(pts) < 3:
            return []
    return pts


def glazing(g, w, h, kind="dia", seed=0, patch=()):
    """납틀 창 한 틀. 가운데 = (0, 0), 밑 = 0, 앞뒤 두 면. 조각마다 빛깔과 두께가 조금씩 다르다. patch = 널로 때운 조각 번호"""
    f, y = .26, .035
    for s in (-1, 1):
        bx(g, "Wood", s * (w / 2 - f / 2), 0, 0, f, .5, h, .04)
        bx(g, "Wood", 0, 0, 0 if s < 0 else h - f, w - f * 2, .5, f, .04)
    cut = [-w / 2 + f, w / 2 - f] if w < 4.6 else [-w / 2 + f, -.13, .13, w / 2 - f] if w < 7.6 else [-w / 2 + f, -w / 6 - .13, -w / 6 + .13, w / 6 - .13, w / 6 + .13, w / 2 - f]
    for a, b in zip(cut[1::2], cut[2::2]):
        bx(g, "Wood", (a + b) / 2, 0, f, b - a, .46, h - f * 2, .04)
    zt = h * .64
    n = 0
    for a, b in zip(cut[::2], cut[1::2]):
        bx(g, "Wood", (a + b) / 2, 0, zt - .11, b - a, .4, .22, .03)
        for lo, hi in ((f, zt - .11), (zt + .11, h - f)):
            W, H, cx, cz = b - a, hi - lo, (a + b) / 2, (lo + hi) / 2
            cells, bars = [], []
            if kind == "rect":
                nz = max(2, round(H / .62))
                nx = max(2, round(W / .8))
                for j in range(nz):
                    e = [a] + [a + (i + (.5 if j % 2 else 1)) * W / nx for i in range(nx) if (i + (.5 if j % 2 else 1)) * W / nx < W - .05] + [b]
                    z0, z1 = lo + j * H / nz, lo + (j + 1) * H / nz
                    cells += [[(p, z0), (q, z0), (q, z1), (p, z1)] for p, q in zip(e, e[1:])]
                    bars += [((p, z0), (p, z1)) for p in e[1:-1]] + ([((a, z0), (b, z0))] if j else [])
            elif kind == "round":
                nx, nz = max(2, round(W / .72)), max(1, round(H / .72))
                for i in range(nx):
                    for j in range(nz):
                        r = min(W / nx, H / nz) / 2
                        px, pz = a + (i + .5) * W / nx, lo + (j + .5) * H / nz
                        cells.append((px, pz, r))
                g["AmberDeep"].box(cx, 0, cz, W, .04, H)
                for i in range(1, nx):
                    bars.append(((a + i * W / nx, lo), (a + i * W / nx, hi)))
                for j in range(1, nz):
                    bars.append(((a, lo + j * H / nz), (b, lo + j * H / nz)))
            else:
                p, q = W / max(2, round(W / .92)) / 1.0, H / max(1, round(H / 1.15))
                p, q = p / 2, q / 2
                for i in range(-1, round(W / p) + 2):
                    for j in range(-1, round(H / q) + 2):
                        if (i + j) % 2:
                            continue
                        c = _clip([(a + (i - 1) * p, lo + j * q), (a + i * p, lo + (j - 1) * q), (a + (i + 1) * p, lo + j * q), (a + i * p, lo + (j + 1) * q)], a, b, lo, hi)
                        if len(c) > 2:
                            cells.append(c)
                m = round(W / p) + round(H / q) + 2
                for k in range(-m, m + 1):
                    if k % 2 == 0:
                        continue
                    for sg in (1, -1):                                                 # (x-a)/p + sg (z-lo)/q = k
                        ps = []
                        for u, v in ((a, None), (b, None), (None, lo), (None, hi)):
                            if u is None:
                                u = a + p * (k - sg * (v - lo) / q)
                            else:
                                v = lo + sg * q * (k - (u - a) / p)
                            if a - 1e-6 <= u <= b + 1e-6 and lo - 1e-6 <= v <= hi + 1e-6 and all(abs(u - t[0]) + abs(v - t[1]) > .02 for t in ps):
                                ps.append((u, v))
                        if len(ps) == 2:
                            bars.append(tuple(ps))
            for c in cells:
                k = (n * 7 + n // 4 + seed) % len(TONES)
                off = (0, .012, -.01, .02, -.016)[(n * 3 + seed) % 5]
                if len(c) == 3 and not isinstance(c[0], tuple):
                    px, pz, r = c
                    g[TONES[k]].hcyl(px, off, pz, r * .92, .1, axis="y", seg=16)
                    g["AmberPale" if k % 3 else "Amber"].hcyl(px, off, pz, r * .34, .17, axis="y", seg=10)
                    torus(g, "Lead", mat(px, off, pz, PI / 2), r * .95, .075, 16, 4)
                elif n in patch:
                    R.prism(g["WoodLight"], c, -.12, .1)
                else:
                    R.prism(g[TONES[k]], c, off - y, off + y)
                n += 1
            for (x0, z0), (x1, z1) in bars:
                R.seg_box(g["Lead"], (x0, 0, z0), (x1, 0, z1), .06, .15, up=(0, 1, 0))
            for zz in ([lo + H / 2] if H > 1.6 else []):                                  # 유리를 붙드는 가로 쇠막대
                rod(g, "Iron", (a, .13, zz), (b, .13, zz), .035, seg=6)
    if len(cut) > 2:                                                                       # 빗장과 경첩
        c = (cut[1] + cut[2]) / 2
        disc(g, "Iron", c, .24, h * .34, .1, .06, 10)
        bx(g, "Iron", c + .14, .28, h * .34 - .04, .42, .05, .08, .01)
    for zz in (.8, h - .9):
        for s in (-1, 1):
            rod(g, "Iron", (s * (w / 2 - f), .22, zz - .16), (s * (w / 2 - f), .22, zz + .16), .06, seg=8)


for _n, _a in {"Window_Rect": (6, 5.6, "rect", 0, (5, 17)), "Window_Rect_B": (6, 5.6, "rect", 4, (26,)), "Window_Round": (6, 5.6, "round", 0), "Window_Round_B": (6, 5.6, "round", 5), "Window_Dia": (6, 5.6, "dia", 0, (11,)), "Window_Dia_B": (6, 5.6, "dia", 6),
               "Window_H7": (7, 5.5, "rect", 2, (9,)), "Window_H8": (8, 5.5, "rect", 7, (30,)), "Window_Top": (5.2, 6, "round", 3)}.items():
    def _fn(g, a=_a, lit=_n != "Window_Top"):
        glazing(g, *a)
        if lit:
            g["LampPt"].box(0, 1.2, a[1] * .5, .3, .3, .3)
    FURN[_n] = _fn


@ware("Sill_Herbs")
def sill_herbs(g):
    """창턱 화분 셋과 물뿌리개(바닥 z 0 = 창턱 윗면)"""
    for x, y, m, h, s in ((-1.5, 0, "Terracotta", .7, 1.0), (-.6, .06, "Travertine", .5, .8), (.35, -.04, "Terracotta", .85, 1.1)):
        lathe(g, m, x, y, 0, [(.22 * s, 0), (.32 * s, .45 * s), (.37 * s, .47 * s), (.37 * s, .58 * s), (.3 * s, .58 * s), (.29 * s, .48 * s)], 16)
        lathe(g, "Soot", x, y, .44 * s, [(.28 * s, 0), (.26 * s, .06)], 12)
        for k in range(9):
            a = k * 2.4 + x
            q = (.08 + .03 * k) * s
            t = (x + q * math.cos(a), y + q * math.sin(a) * .7, .5 * s + h * (1 - .06 * k))
            rod(g, "Herb", (x + .04 * math.cos(a), y + .04 * math.sin(a), .5 * s), t, .018, seg=4)
            g["Herb"].obox(*t, .22, .1, .025, rz=a, ry=.5)
    lathe(g, "Copper", 1.4, 0, 0, [(.26, 0), (.3, .06), (.27, .5), (.16, .6), (.17, .66), (.12, .64)], 16)
    rod(g, "Copper", (1.62, 0, .2), (2.05, -.02, .68), .06, .04, 8)
    torus(g, "Copper", mat(1.12, 0, .36, PI / 2), .2, .03, 12, 5, PI / 2, PI * 1.5)


@ware("Sill_Candle")
def sill_candle(g):
    """창턱 촛대, 포갠 책, 잔"""
    candle(g, -1.3, 0, 0, .6)
    candle(g, -.85, .1, 0, .34)
    book_flat(g, .3, 0, 0, .95, .62, .16, "Fabric", .15)
    book_flat(g, .34, .02, .16, .84, .56, .2, "FabricBlue", -.1)
    book_flat(g, .3, 0, .36, .7, .5, .12, "Leather", .3)
    cup(g, 1.35, .05, 0)
    ball(g, "Porphyry", 1.8, -.05, .13, .13, seg=10)


@ware("Sill_Bottles")
def sill_bottles(g):
    """창턱 빈 병과 조개"""
    bottle(g, -1.6, 0, 0, "GlassGreen", .8)
    bottle(g, -1.1, .08, 0, "HotWater", .66)
    flask(g, -.62, -.05, 0, "Porphyry", .9)
    bottle(g, .5, .05, 0, "GlassGreen", .7, lie=.3)
    jar(g, 1.7, .02, 0, .55, "Travertine")


# ---------------------------------------------------------------- 등·벽·바닥
@ware("Lantern_Hang")
def lantern_hang(g):
    """천장에서 사슬로 내린 손등(천장 = z 0)"""
    lathe(g, "Iron", 0, 0, -.1, [(.24, 0), (.24, .06), (.1, .1)], 12)
    for i in range(9):
        torus(g, "Iron", mat(0, 0, -.2 - i * .2, PI / 2, 0, PI / 2 * (i % 2)), .085, .022, 10, 4)
    lantern(g, 0, 0, -3.6, 1.25)
    g["LampPt"].box(0, 0, -3.1, .4, .4, .4)


@ware("Sconce")
def sconce(g):
    """벽 등(등 = y 0, 가운데 z 0): 쇠 까치발에 기름등, 뒤 벽은 그을렸다"""
    for m, k, y in (("WoodDark", 1.0, -.012), ("Soot", .62, -.02)):                            # 위로 가늘어지는 그을음 두 겹
        R.prism(g[m], [(-.12 * k, .55), (.12 * k, .55), (.27 * k, .9), (.3 * k, 1.25), (.16 * k, 1.75 * k + .2), (.05, 2.5 * k), (-.03, 2.2 * k), (-.2 * k, 1.6 * k + .2), (-.31 * k, 1.2), (-.24 * k, .85)], y - .008, y + .008)
    bx(g, "Iron", 0, -.05, -.5, .3, .08, 1.0, .03)
    for z in (-.36, .36):
        nail(g, "Iron", 0, -.1, z, .06)
    rope(g, "Iron", [(0, -.08, -.3), (0, -.4, -.36), (0, -.66, -.2), (0, -.74, 0)], .05, 8)
    rod(g, "Iron", (0, -.08, .2), (0, -.7, .02), .035, seg=6)
    lathe(g, "Iron", 0, -.74, 0, [(.1, 0), (.34, .05), (.36, .12), (.3, .1)], 16)
    oil(g, 0, -.74, .08, -PI / 2, 1.0)
    g["LampPt"].box(0, -1.3, .7, .3, .3, .3)


@ware("Wall_Pegs")
def wall_pegs(g):
    """옷 거는 널(등 = y 0, 널 밑 z 5.6): 망토·모자·가방·목도리. 폭 5"""
    bx(g, "WoodLight", 0, -.07, 5.6, 5.0, .14, .5, .04)
    for x in (-2.2, -1.1, 0, 1.1, 2.2):
        rod(g, "Wood", (x, -.1, 5.8), (x, -.55, 5.95), .07, .06, 8)
        ball(g, "Wood", x, -.56, 5.96, .1, seg=8)
        nail(g, "Iron", x + .4, -.15, 5.85, .05)

    def cloak(u, v):
        w = .35 + .8 * min(1, v * 1.6)
        return -2.2 + (u - .5) * 2 * w * .62, -.42 - .12 * math.sin(u * 17) * (.3 + v) - .2 * math.sin(u * PI), 5.95 - 4.0 * v + .15 * abs(u - .5)
    sheet(g, "Fabric", cloak, 22, 8, .06)
    hat(g, -1.1, -.42, 5.45, .9, 1.25)
    torus(g, "Leather", mat(0, -.45, 5.35, PI / 2, .1), .55, .035, 18, 5)                    # 어깨 가방
    bx(g, "Leather", .02, -.42, 3.9, 1.15, .42, .95, .1)
    bx(g, "Leather", .02, -.66, 4.35, 1.17, .07, .55, .03)
    bx(g, "Bronze", .02, -.71, 4.3, .2, .04, .22, .02)
    for q, m in ((-.12, "FabricBlue"), (.12, "FabricBlue")):
        drape(g, m, 1.1 + q, -.5 + q, 5.98, .34, 2.4 + q * 3, .05, 2, 10)
    rope(g, "Straw", [(2.2, -.56, 5.96), (2.06, -.5, 5.2), (2.2, -.46, 4.6), (2.34, -.5, 5.2), (2.2, -.56, 5.96)], .04)
    boot(g, -1.0, -.6, 0, .2)
    boot(g, -.55, -.55, 0, -.1)


@ware("Wall_Shelf")
def wall_shelf(g):
    """벽 선반 하나(등 = y 0, 널 z 5.4). 폭 3.6: 초·항아리·책·매단 국자"""
    bx(g, "WoodLight", 0, -.42, 5.4, 3.6, .84, .14, .04)
    for x in (-1.4, 1.4):
        bx(g, "Wood", x, -.06, 4.7, .18, .12, .75, .03)
        rod(g, "Wood", (x, -.1, 4.75), (x, -.72, 5.4), .06, seg=6)
    candle(g, -1.45, -.42, 5.54, .5)
    jar(g, -.85, -.38, 5.54, .62, "Terracotta")
    jar(g, -.32, -.45, 5.54, .45, "Travertine")
    books(g, .15, -.4, 5.54, [(.14, .8, .55, "Fabric", 0), (.18, .9, .6, "Leather", 0), (.12, .72, .5, "FabricBlue", .16)])
    ball(g, "Bronze", 1.4, -.42, 5.7, .17, seg=12)
    bx(g, "Wood", 0, -.08, 4.15, 2.2, .1, .2, .03)
    for x, ln, m in ((-.8, 1.1, "Copper"), (-.25, .9, "Iron"), (.3, 1.2, "WoodLight"), (.8, .95, "Copper")):
        rod(g, m, (x, -.2, 4.3), (x, -.2, 4.3 - ln), .03, seg=6)
        ball(g, m, x, -.2, 4.2 - ln, .15, .1, 10)


@ware("Wall_Map")
def wall_map(g):
    """바다 지도(등 = y 0, 밑 z 4.4). 폭 4.6 높이 3.2: 뱃길·섬·핀"""
    bx(g, "Parchment", 0, -.04, 4.4, 4.6, .05, 3.2, .01)
    for z in (4.32, 7.52):
        rod(g, "Wood", (-2.5, -.07, z), (2.5, -.07, z), .09, seg=8)
        for s in (-1, 1):
            ball(g, "Bronze", s * 2.55, -.07, z, .13, seg=8)
    for pts in (((-1.6, 5.4), (-1.0, 5.2), (-.5, 5.6), (-.7, 6.3), (-1.3, 6.5), (-1.8, 6.0)), ((.7, 6.4), (1.2, 6.2), (1.6, 6.6), (1.3, 7.0), (.8, 6.9)), ((.9, 4.9), (1.5, 4.8), (1.7, 5.2), (1.2, 5.4))):
        R.prism(g["Leather"], pts, -.085, -.05)
        R.prism(g["Straw"], [((x + sum(p[0] for p in pts) / len(pts) * .25) / 1.25, (z + sum(p[1] for p in pts) / len(pts) * .25) / 1.25) for x, z in pts], -.1, -.06)
    way = [(-.6, 5.5), (-.1, 5.3), (.35, 5.5), (.6, 5.9), (.9, 6.3)]
    for (x0, z0), (x1, z1) in zip(way, way[1:]):
        for t in (.1, .55):
            R.seg_box(g["Fabric"], (x0 + (x1 - x0) * t, -.075, z0 + (z1 - z0) * t), (x0 + (x1 - x0) * (t + .3), -.075, z0 + (z1 - z0) * (t + .3)), .045, .03, up=(0, 1, 0))
    for x, z, m in ((-.6, 5.5, "Fabric"), (.9, 6.3, "Fabric"), (1.3, 5.1, "FabricBlue")):
        ball(g, m, x, -.12, z, .08, seg=8)
    for a in range(8):                                                                       # 나침도
        q = a * PI / 4
        R.seg_box(g["Soot"], (-1.7, -.07, 4.95), (-1.7 + (.36 if a % 2 == 0 else .2) * math.cos(q), -.07, 4.95 + (.36 if a % 2 == 0 else .2) * math.sin(q)), .035, .02, up=(0, 1, 0))
    bx(g, "Linen", 1.9, -.09, 7.0, .5, .03, .4, .004, ry=.12)


@ware("Plaster_Patch")
def plaster_patch(g):
    """회벽이 떨어져 벽돌이 드러난 자리(등 = y 0, z 0 부터 2.6). 폭 3.4"""
    rows = ((-.4, 1.7), (-.65, 2.5), (-.3, 3.1), (0, 3.3), (.15, 2.7), (.35, 1.8), (.2, .9))
    for i, (cx, w) in enumerate(rows):
        n = max(1, round(w / .82))
        for j in range(n):
            bx(g, "Brick" if (i * 3 + j) % 4 else "PlasterRed", cx - w / 2 + (j + .5) * w / n, -.03 - .012 * ((i + j) % 3), i * .38, w / n - .06, .06, .32, .025)
    for x, z, w, r in ((-1.5, 1.1, .5, .3), (1.85, 1.35, .4, -.4), (-1.35, 2.2, .45, .9), (1.4, 2.3, .4, .5), (.75, .1, .35, -.2)):     # 들뜬 회벽 조각
        g["Plaster"].obox(x, -.05, z, w, .05, w * .7, ry=r)
    for a, b in (((1.6, 1.5), (2.3, 2.0)), ((2.3, 2.0), (2.5, 2.6)), ((-1.7, 1.0), (-2.4, .6)), ((-2.4, .6), (-2.6, 0))):            # 금
        R.seg_box(g["WoodDark"], (a[0], -.012, a[1]), (b[0], -.012, b[1]), .035, .02, up=(0, 1, 0))


def _wear(g, boards, scars, nails, crumbs=()):
    for x, y, w, d, m in boards:
        bx(g, m, x, y, -.03, w, d, .075, .02)
        for s in (-1, 1):
            nail(g, "Iron", x + s * (w / 2 - .18), y - d * .22, .048, .04)
            nail(g, "Iron", x + s * (w / 2 - .18), y + d * .22, .048, .04)
    for x, y, ln, r in scars:
        g["WoodDark"].obox(x, y, .052 if boards else .012, ln, .035, .012, rz=r)
    for x, y in nails:
        nail(g, "Iron", x, y, .02, .045)
    for x, y, s, m in crumbs:
        bx(g, m, x, y, .0, s, s * .8, s * .5, .02, rz=x * 3)


FURN["Floor_Wear_A"] = lambda g: _wear(g, [(-1.6, -.9, 3.4, .84, "Wood"), (1.5, -.02, 2.8, .82, "Wood"), (-.7, .86, 4.6, .82, "WoodDark")],
                                       [(-1.4, -.8, 1.6, .12), (-1.0, -.62, 1.1, .05), (-2.2, -1.02, .7, -.3), (1.2, .1, 1.3, .2), (1.6, -.1, .9, .28), (-.2, .8, 1.8, -.08), (.3, .98, 1.0, -.14), (-1.8, .92, .6, .3)], [(2.6, 1.3), (2.6, .95), (-3.2, .3)])
FURN["Floor_Wear_B"] = lambda g: _wear(g, [(.4, -.44, 5.0, .82, "Wood"), (-1.2, .43, 2.4, .84, "Wood")],
                                       [(.2, -.3, 2.2, .03), (.9, -.5, 1.5, -.05), (-.8, -.56, 1.1, .1), (-1.3, .5, 1.0, .5), (-1.0, .36, .9, .62), (1.8, -.36, .5, 1.1)], [(1.6, .6), (1.6, .3), (2.7, .45)])
FURN["Floor_Ash"] = lambda g: _wear(g, [], [(-1.2, .4, 1.5, .3), (.8, -.6, 1.8, -.2), (.2, .7, .9, .8)], [],                                  # 화덕 앞: 불똥 자국·재·숯 부스러기
                                    [(-1.6, -.4, .22, "Soot"), (-1.1, .5, .16, "Ash"), (-.4, -.7, .26, "Soot"), (.1, .2, .14, "Soot"), (.7, .6, .2, "Ash"), (1.3, -.3, .24, "Soot"), (1.7, .4, .13, "Ash"), (-.7, 1.0, .15, "Soot"), (.9, -1.1, .18, "Soot"), (-1.9, .9, .12, "Ash")])


@ware("Mat")
def mat_straw(g):
    """문간 짚자리 4×2.6: 엮은 골과 닳은 가운데"""
    for i in range(13):
        q = -1.2 + i * .2
        bx(g, "Straw" if i % 3 else "WoodLight", .02 * (i % 3 - 1), q, 0, 4.0 - .1 * (i % 4 == 1), .185, .09 - (.03 if 4 < i < 9 else 0), .03)
    for s in (-1, 1):
        for x in (-1.6, 0, 1.6):
            bx(g, "Leather", x, 0, .03, .07, 2.5, .075, .01)
        for i in range(12):
            bx(g, "Straw", s * 2.12, -1.1 + i * .2, 0, .24, .05, .03, .004, rz=.25 * (i % 3 - 1))


@ware("Broom_Corner")
def broom_corner(g):
    """구석: 빗자루·쓰레받기·물통(등 = y 0)"""
    rod(g, "WoodLight", (-.5, -.7, .9), (-.35, -.1, 5.2), .07, seg=8)
    turn(g, "Straw", mat(-.52, -.78, .95, PI + .14), [(.1, 0), (.18, .15), (.34, .85), (.3, .95)], 12)
    for q in (.12, .3):
        torus(g, "Leather", mat(-.52, -.77 - q * .1, .95 - q, .14), .16 + q * .22, .025, 12, 5)
    bucket(g, .7, -.75, 0, 1.0)
    drape(g, "Linen", .7, -1.26, .98, .7, .62, .04, 2, 10)
    bx(g, "Iron", -.1, -.12, .3, .9, .07, .9, .02, rx=-.12)
    rod(g, "WoodLight", (-.1, -.1, 1.15), (-.1, -.04, 2.0), .05, seg=6)


# ---------------------------------------------------------------- 선반(물건마다 다르다). 등 = y 0
def frame(g, W=8.0, zs=(.7, 3.0, 5.3, 7.6), H=9.0, a="Wood", b="WoodLight", back=False):
    for x in (-W / 2 + .1, W / 2 - .1):
        for y in (-1.55, -.15):
            bx(g, a, x, y, 0, .3, .3, H, .04)
        for z in zs:
            bx(g, a, x, -.85, z - .26, .2, 1.3, .24, .03)
            for y in (-1.71, ):
                nail(g, "Iron", x, y, z + .06, .055)
                nail(g, "Iron", x, y, z - .14, .055)
    for i, z in enumerate(zs):
        for k, y in enumerate((-1.3, -.8, -.3)):
            bx(g, b if (i + k) % 2 else a, .02 * (k - 1), y, z, W + .1, .47, .2, .03)
        bx(g, a, 0, -1.6, z - .06, W + .1, .12, .3, .02)
        for x in (-W * .3, W * .1, W * .36):
            g["WoodDark"].box(x, -1.665, z + .1 - .05 * (i % 2), .9, .006, .02)                 # 결
    if back:
        for k in range(8):
            bx(g, b if k % 3 else a, -W / 2 + (k + .5) * W / 8, -.04, zs[0], W / 8 - .04, .06, zs[-1] - zs[0], .01)
    else:
        rod(g, "Iron", (-W / 2 + .2, -.05, 1), (W / 2 - .2, -.05, H - .4), .05, seg=6)


SH = (8.2, 1.8, 9, -.85)


@ware("Shelf_Smith", *SH)
def shelf_smith(g):
    """대장간 선반: 쇠 덩이·편자·사슬·투구·쇠못·망치 머리"""
    frame(g)
    for i, (x, z, r) in enumerate(((-3.3, 0, 0), (-2.7, 0, .06), (-2.1, 0, -.05), (-3.0, .3, .1), (-2.4, .3, 0), (-2.7, .6, .5))):
        bx(g, "Iron" if i % 3 else "Bronze", x, -.85, .9 + z, .5, 1.1, .28, .06, rz=r)
    coil(g, -.6, -.85, .9, .62, .07, 3, "Iron", False)
    lathe(g, "Wood", 1.3, -.85, .9, [(.5, 0), (.6, .5), (.58, .95), (.5, .95), (.48, .7)], 16)
    for k in range(11):
        a = k * 2.4
        rod(g, "Iron", (1.3 + .25 * math.cos(a), -.85 + .25 * math.sin(a), 1.5), (1.3 + .4 * math.cos(a + .4), -.85 + .4 * math.sin(a + .4), 2.0 + .05 * (k % 4)), .04, seg=5)
    bx(g, "Leather", 2.9, -.85, .9, 1.3, 1.1, .5, .1, rz=.08)
    bx(g, "Leather", 2.8, -.8, 1.4, 1.1, .9, .3, .1, rz=-.12)
    for x, r in ((-3.2, .1), (-2.55, -.25), (-2.0, .3)):                                           # 편자
        torus(g, "Iron", mat(x, -.9, 3.26, 0, 0, r - PI * .15), .27, .055, 12, 6, 0, PI * 1.3)
    torus(g, "Iron", mat(-1.35, -.5, 3.55, PI / 2 - .3, 0, -.3), .3, .055, 12, 6, 0, PI * 1.35)
    for x, r in ((-.3, .2), (.45, -.1), (1.15, 1.2)):                                            # 자루 없는 망치 머리
        bx(g, "Iron", x, -.9, 3.2, .38, .8, .36, .07, rz=r)
        g["Soot"].box(x, -.9, 3.565, .14, .2, .01)
    lathe(g, "Bronze", 2.8, -.85, 3.2, [(.62, 0), (.64, .3), (.55, .75), (.28, 1.02), (.05, 1.1)], 20)       # 뒤집지 않은 투구
    bx(g, "Bronze", 2.8, -1.45, 3.2, 1.2, .3, .08, .02)
    lathe(g, "Bronze", 2.8, -.85, 4.28, [(.08, 0), (.05, .1), (.1, .2)], 8)
    bottle(g, -3.3, -.8, 5.5, "GlassGreen", .9)
    bottle(g, -2.8, -.95, 5.5, "Porphyry", .75)
    for k, (x, m) in enumerate(((-1.7, "Leather"), (-1.25, "Fabric"))):
        book_flat(g, -1.5, -.85, 5.5 + .24 * k, 1.2, .9, .22, m, .1 - .25 * k)
    lathe(g, "Silver", .2, -.85, 5.5, [(.18, 0), (.55, .16), (.6, .24), (.5, .22)], 18)            # 쇠 접시, 비뚤게 기댄 하나
    turn(g, "Iron", mat(1.35, -.42, 6.05, PI / 2 - .35), [(.15, 0), (.5, .1), (.55, .18), (.48, .16)], 18)
    crate(g, 2.75, -.85, 5.5, 1.6, 1.2, .85, .06, lid=False)
    for k, (x, y, r) in enumerate(((2.4, -.7, .3), (2.8, -1.0, 1.1), (3.1, -.7, .7), (2.7, -.6, 2.0))):
        rod(g, "Iron", (x - .3 * math.cos(r), y - .2 * math.sin(r), 6.0), (x + .3 * math.cos(r), y + .2 * math.sin(r), 6.42), .06, seg=6)
    coil(g, -3.0, -.85, 7.8, .55, .08, 3)
    jar(g, -1.7, -.8, 7.8, .85)
    turn(g, "Travertine", mat(-.4, -.85, 8.02, 0, PI / 2, .5), [(.1, 0), (.22, .1), (.24, .5), (.12, .8), (.14, .9)], 14)      # 넘어진 항아리
    bx(g, "Wood", 1.9, -.85, 7.8, 2.2, 1.2, .7, .05, rz=-.05)
    for q in (-.7, .7):
        bx(g, "Iron", 1.9 + q, -.85, 7.79, .16, 1.26, .74, .02, rz=-.05)


@ware("Shelf_Inn", *SH)
def shelf_inn(g):
    """여관 술 선반: 눕힌 술병 칸·잔 줄·겹친 접시·작은 통"""
    frame(g, back=True)
    for x in (-2.75, -.4):                                                                       # 작은 술통 둘
        M = mat(x, -1.5, 1.72, -PI / 2)
        turn(g, "WoodLight", M, [(.68, 0), (.8, .35), (.82, .65), (.8, 1.0), (.68, 1.35)], 18)
        for h, r in ((.08, .72), (.36, .815), (.92, .815), (1.18, .74)):
            turn(g, "Iron", M, [(r - .03, h), (r + .01, h), (r + .01, h + .1), (r - .03, h + .1)], 18)
        disc(g, "Wood", x, -1.52, 1.72, .6, .05, 18)
        rod(g, "Bronze", (x, -1.5, 1.4), (x, -1.85, 1.36), .06, seg=8)
        rod(g, "Bronze", (x, -1.75, 1.3), (x, -1.75, 1.56), .035, seg=6)
        for s in (-1, 1):
            bx(g, "Wood", x + s * .55, -.85, .9, .3, 1.3, .3, .05)
    for k, (x, r) in enumerate(((1.2, .1), (1.95, 1.4), (2.75, -.4), (3.4, 2.3))):
        mug(g, x, -1.0 - .12 * (k % 2), .9, 1.15, r, False)
    mug(g, 1.6, -.45, .9, 1.1, .8, False)
    for i, (x, m, s) in enumerate(((-3.5, "GlassGreen", 1.15), (-3.0, "GlassGreen", 1.05), (-2.5, "Porphyry", 1.15), (-1.95, "GlassGreen", .9), (-1.1, "HotWater", 1.1), (-.65, "GlassGreen", 1.15))):
        bottle(g, x, -.85 + .14 * (i % 3 - 1), 3.2, m, s)
    for i, (x, z) in enumerate(((.55, 0), (1.05, 0), (1.55, 0), (.8, .38), (1.3, .38))):                  # 눕혀 쌓은 병(마개가 앞)
        turn(g, ("GlassGreen", "Porphyry")[i % 2], mat(x, -.35, 3.44 + z, PI / 2), [(.2, 0), (.23, .06), (.23, .68), (.07, 1.0), (.07, 1.2)], 14)
        turn(g, "PlasterRed", mat(x, -.35, 3.44 + z, PI / 2), [(.09, 1.14), (.09, 1.28)], 8)
    jar(g, 2.6, -.8, 3.2, 1.0, "Terracotta")
    cup(g, 3.35, -1.1, 3.2)
    cup(g, 3.5, -.6, 3.2, "Copper")
    for i in range(6):                                                                          # 겹친 접시
        plate(g, -3.2 + .02 * (i % 3), -.85, 5.5 + i * .085, .5, "Terracotta" if i % 3 else "Travertine")
    for x, q in ((-2.1, .2), (-1.55, .24), (-1.05, .18)):                                           # 세워 기댄 접시
        turn(g, "Copper" if x < -2 else "Terracotta", mat(x, -.35, 6.02, PI / 2 - q), [(.28, 0), (.48, .07), (.5, .11), (.42, .09)], 18)
    for i, (x, r) in enumerate(((0, .2), (.6, 2.2), (1.2, .5), (1.8, 3.4))):
        mug(g, x, -.95 + .1 * (i % 2), 5.5, .95, r, False)
    turn(g, "Wood", mat(2.62, -1.0, 5.72, 0, PI / 2, .5), [(.2, 0), (.22, .05), (.19, .52), (.14, .5)], 12)         # 넘어진 잔
    candle(g, 3.45, -.9, 5.5, .4)
    basket(g, -2.9, -.85, 7.8, .62, .55, ("Bread", "Bread"))
    jar(g, -1.4, -.8, 7.8, .95, "Travertine")
    crate(g, .6, -.85, 7.8, 1.7, 1.2, .8, -.05)
    amphora(g, 2.3, -.8, 7.75, .55)
    amphora(g, 3.0, -.9, 7.75, .5, "Travertine")


@ware("Shelf_Herb", *SH)
def shelf_herb(g):
    """약방 선반: 이름표 단지·병 줄·책·유리 종·절구"""
    frame(g, back=True)
    for x, s, m in ((-3.25, 1.25, "Terracotta"), (-2.1, 1.05, "Travertine"), (-1.1, 1.2, "Terracotta")):
        lathe(g, m, x, -.85, .9, [(.3 * s, 0), (.46 * s, .2 * s), (.46 * s, .85 * s), (.34 * s, 1.0 * s), (.36 * s, 1.08 * s)], 18)
        lathe(g, "WoodLight", x, -.85, .9 + 1.06 * s, [(.38 * s, 0), (.38 * s, .08), (.1, .12), (.1, .22)], 16)
        bx(g, "Parchment", x, -.85 - .465 * s, .9 + .35 * s, .46, .03, .34, .004)
        g["Soot"].box(x, -.87 - .465 * s, .9 + .35 * s + .2, .3, .012, .03)
    crate(g, .9, -.85, .9, 1.9, 1.2, .9, .04, lid=False)
    leaf(g, .9, -.85, 1.5, "Herb", 12, .8)
    sack(g, 2.9, -.8, .9, .72, "Linen", "Herb")
    for i, (x, m, s) in enumerate(((-3.5, "GlassGreen", 1.2), (-3.0, "HotWater", 1.0), (-2.55, "Porphyry", 1.25), (-2.0, "GlassGreen", .9), (-1.55, "AmberPale", 1.1), (-1.05, "HotWater", 1.25))):
        flask(g, x, -1.0 + .16 * (i % 3), 3.2, m, s * 1.1)
        bx(g, "Parchment", x, -1.0 + .16 * (i % 3) - .32 * s, 3.36, .26, .02, .18, .003)
    for x, r in ((.1, .1), (.75, -.08), (1.4, .05)):                                               # 마개 단지
        lathe(g, "Marble", x, -.9, 3.2, [(.24, 0), (.29, .06), (.29, .62), (.2, .74), (.23, .8)], 16)
        ball(g, "Leather", x, -.9, 4.02, .17, .1, 10)
        g["FabricBlue"].box(x, -1.195, 3.55, .24, .02, .2)
    flask(g, 2.2, -.8, 3.2, "GlassGreen", 1.3)
    turn(g, "AmberPale", mat(2.75, -1.0, 3.42, 0, PI / 2, .35), [(.14, 0), (.2, .1), (.2, .4), (.07, .58), (.07, .8)], 14)          # 넘어진 병과 흘린 약
    lathe(g, "AmberDeep", 3.62, -.72, 3.2, [(.24, 0), (.22, .02)], 12)
    q = books(g, -3.8, -.85, 5.5, [(.3, 1.35, .9, "Leather", 0), (.24, 1.2, .85, "Fabric", 0), (.34, 1.42, .95, "FabricBlue", 0), (.22, 1.1, .8, "Leather", 0), (.28, 1.3, .9, "Verdigris", .22)])
    lathe(g, "MarbleDark", -.9, -.85, 5.5, [(.32, 0), (.26, .1), (.46, .46), (.5, .7), (.42, .7), (.26, .3)], 20)             # 절구
    rod(g, "Marble", (-.95, -.9, 5.8), (-.55, -.7, 6.5), .08, .11, 10)
    lathe(g, "WoodLight", .6, -.85, 5.5, [(.6, 0), (.62, .1)], 18)                                       # 유리 종 속 꽃
    rod(g, "Herb", (.6, -.85, 5.6), (.64, -.85, 6.2), .025, seg=5)
    for k in range(5):
        a = k * 1.26
        g["Porphyry"].obox(.64 + .12 * math.cos(a), -.85 + .12 * math.sin(a), 6.24, .2, .13, .03, rz=a, ry=-.5)
    for a in range(6):                                                                            # 종 살(유리 대신 가는 구리 살)
        q = a * PI / 3
        rope(g, "Copper", [(.6 + .5 * math.cos(q), -.85 + .5 * math.sin(q), 5.6), (.6 + .5 * math.cos(q), -.85 + .5 * math.sin(q), 6.2), (.6 + .3 * math.cos(q), -.85 + .3 * math.sin(q), 6.55), (.6, -.85, 6.66)], .02, 5)
    for i, (x, z) in enumerate(((1.7, 0), (2.02, 0), (2.34, 0), (1.86, .27), (2.18, .27))):
        rod(g, "Parchment", (x, -1.4, 5.65 + z), (x, -.4, 5.65 + z), .15, seg=10)
        g["Fabric"].hcyl(x, -1.1, 5.65 + z, .16, .1, axis="y", seg=10)
    candle(g, 3.3, -.95, 5.5, .55)
    basket(g, -3.0, -.85, 7.8, .66, .5)
    leaf(g, -3.0, -.85, 8.2, "Herb", 10, .6)
    crate(g, -1.0, -.85, 7.8, 1.5, 1.1, .7, .1)
    basket(g, .8, -.85, 7.8, .5, .6, None, False)
    leaf(g, .8, -.85, 8.3, "FabricGold", 8, .45)
    jar(g, 2.0, -.8, 7.8, .9, "Travertine")
    jar(g, 3.1, -.95, 7.8, .7, "Terracotta")


@ware("Shelf_Store", *SH)
def shelf_store(g):
    """잡화 선반 가: 솥·등·밧줄·바구니·신발·작은 궤"""
    frame(g)
    lathe(g, "Iron", -3.0, -.85, .9, [(.3, 0), (.62, .22), (.68, .6), (.6, .9), (.7, .98), (.7, 1.04), (.54, 1.0), (.5, .4)], 20)     # 솥
    torus(g, "Iron", mat(-3.0, -.85, 1.85, PI / 2 - .7), .6, .04, 14, 5, 0, PI)
    bucket(g, -1.5, -.85, .9, .95, None)
    bucket(g, -1.5, -.85, 1.12, .93, None)
    crate(g, .6, -.85, .9, 1.7, 1.2, 1.3, -.04, tag=True)
    sack(g, 2.7, -.8, .9, .78, "Straw")
    for x, r in ((-3.4, .15), (-2.95, -.1), (-2.1, .5)):
        boot(g, x, -.85, 3.2, r)
    lantern(g, -1.1, -.85, 3.2, .95, False)
    lantern(g, -.2, -.95, 3.2, .75, False)
    coil(g, 1.0, -.85, 3.2, .6, .08, 5, "Straw", False)
    for i, (x, m) in enumerate(((2.1, "Copper"), (2.75, "Copper"), (3.4, "Bronze"))):
        lathe(g, m, x, -.85 + .1 * (i % 2), 3.2, [(.24, 0), (.3, .08), (.28, .6), (.16, .74), (.18, .84), (.12, .84)], 16)
        torus(g, m, mat(x + .3, -.85 + .1 * (i % 2), 3.6, PI / 2), .17, .03, 10, 5, -PI / 2, PI / 2)
    basket(g, -3.1, -.85, 5.5, .6, .5, None, True, .3)
    basket(g, -1.8, -.8, 5.5, .5, .4, ("Porphyry", "Herb"), False)
    q = fold(g, .1, -.85, 5.5, 1.5, 1.1, [(.34, "FabricBlue"), (.3, "Linen"), (.28, "Fabric")], .06)
    hat(g, .15, -.9, q, .9)
    mug(g, 1.5, -1.1, 5.5, 1.0, .4, False)
    mug(g, 2.0, -.7, 5.5, 1.0, 1.9, False)
    turn(g, "Terracotta", mat(2.6, -.95, 5.78, 0, PI / 2, -.4), [(.12, 0), (.28, .15), (.3, .5), (.14, .8), (.18, .92)], 16)             # 넘어진 단지
    tag(g, .9, -1.5, 5.5, .1)
    tag(g, -2.4, -1.5, 5.5, -.12)
    crate(g, -2.8, -.85, 7.8, 1.7, 1.2, .8, .05)
    coil(g, -1.0, -.85, 7.8, .5, .07, 3, "Leather", False)
    amphora(g, .4, -.85, 7.75, .6)
    turn(g, "Leather", mat(2.2, -.85, 8.1, 0, PI / 2, .1) @ mat(0, 0, -.8), [(.3, 0), (.34, .1), (.34, 1.5), (.3, 1.6)], 14)              # 말아 묶은 가죽
    for u in (1.8, 2.6):
        torus(g, "Straw", mat(u, -.85 + .1 * (u - 2.2), 8.1, 0, PI / 2, .1), .35, .035, 14, 5)
    jar(g, 3.5, -.8, 7.8, .7, "Travertine")


@ware("Shelf_Cloth", *SH)
def shelf_cloth(g):
    """옷감 선반: 감은 천·개킨 천·실타래·단추 단지"""
    frame(g, back=True)
    for i, (x, z, m) in enumerate(((-3.4, 0, "Fabric"), (-2.85, 0, "FabricBlue"), (-2.3, 0, "FabricGold"), (-3.12, .46, "Linen"), (-2.58, .46, "PlasterRed"), (-2.85, .92, "Verdigris"))):
        bolt(g, x, -.85, .9 + z, m, 1.5, .26, PI / 2)
    fold(g, -.7, -.85, .9, 1.7, 1.2, [(.4, "Leather"), (.4, "Fabric"), (.36, "Leather")], -.05)
    basket(g, 1.1, -.85, .9, .68, .6, ("Linen", "FabricGold", "Fabric"), False)
    basket(g, 2.8, -.8, .9, .74, .7, ("FabricBlue", "Verdigris", "Linen"), False)
    x = -3.1
    for i, (w, hs, r) in enumerate(((1.5, [(.28, "FabricBlue"), (.3, "FabricBlue"), (.26, "Linen"), (.3, "Fabric")], .04), (1.4, [(.34, "FabricGold"), (.3, "Fabric")], -.07), (1.5, [(.26, "Linen"), (.28, "PlasterRed"), (.26, "Linen"), (.26, "Verdigris"), (.24, "Linen")], .02))):
        fold(g, x, -.85, 3.2, w, 1.15, hs, r)
        x += w + .35
    drape(g, "Fabric", -1.3, -1.52, 3.55, 1.1, .85, .04, 2, 12)                                         # 선반 앞으로 흘러내린 자락
    tag(g, .55, -1.5, 3.2)
    for i, (px, m) in enumerate(((2.2, "Fabric"), (2.6, "FabricGold"), (3.0, "FabricBlue"), (3.4, "Linen"))):                  # 실패
        lathe(g, "WoodLight", px, -1.1 + .15 * (i % 2), 3.2, [(.17, 0), (.17, .06), (.06, .08), (.06, .52), (.17, .54), (.17, .6)], 12)
        lathe(g, m, px, -1.1 + .15 * (i % 2), 3.27, [(.1, 0), (.155, .06), (.155, .36), (.1, .44)], 12)
    for i, (px, m, ln) in enumerate(((-3.0, "Linen", 1.6), (-3.0, "FabricGold", 1.5), (-3.0, "Fabric", 1.4))):
        bolt(g, px + .05 * i, -1.2 + .42 * i, 5.5 + (.0 if i < 2 else 0), m, ln, .22, .03 * i)
    bolt(g, -2.95, -1.0, 5.94, "Verdigris", 1.5, .2, -.05)
    fold(g, -.7, -.85, 5.5, 1.5, 1.1, [(.3, "PlasterRed"), (.28, "FabricGold"), (.3, "PlasterRed")], .1)
    lathe(g, "WoodLight", 1.0, -.85, 5.5, [(.34, 0), (.36, .04), (.12, .1), (.1, .5), (.3, .72), (.32, 1.1), (.2, 1.38), (.04, 1.44)], 16)       # 모자 본
    hat(g, 1.0, -.85, 6.62, .85)
    fold(g, 2.7, -.85, 5.5, 1.6, 1.1, [(.26, "FabricBlue"), (.3, "Linen"), (.26, "FabricBlue")], -.04)
    crate(g, -2.6, -.85, 7.8, 1.9, 1.2, .8, .03)
    for i in range(3):
        bolt(g, .2 + .5 * i, -.85, 7.8, ("Leather", "Linen", "Fabric")[i], 1.4, .24, PI / 2 + .03 * i)
    basket(g, 2.8, -.85, 7.8, .6, .6)


@ware("Shelf_Pantry", *SH)
def shelf_pantry(g):
    """먹거리 선반: 치즈·절임 단지·빵 바구니·달걀·엮은 양파"""
    frame(g)
    sack(g, -3.0, -.8, .9, .8, "Linen", "Bread")
    crate(g, -1.0, -.85, .9, 1.9, 1.2, .9, .03, lid=False)
    for k, (x, y, z) in enumerate(((-1.5, -1.0, 0), (-1.0, -1.1, .05), (-.5, -.95, 0), (-1.3, -.6, .06), (-.75, -.6, .02), (-1.05, -.85, .28))):
        ball(g, ("Herb", "Herb", "PlasterRed")[k % 3], x, y, 1.75 + z, .28, .24, 10)
    amphora(g, 1.1, -.8, .85, .68)
    amphora(g, 1.95, -.9, .85, .62, "Travertine")
    lathe(g, "Wood", 3.1, -.85, .9, [(.52, 0), (.6, .5), (.52, 1.0), (.48, 1.0), (.46, .8)], 16)
    for z in (.12, .74):
        lathe(g, "Iron", 3.1, -.85, .9 + z, [(.55, 0), (.6, .02), (.6, .12), (.55, .14)], 16)
    lathe(g, "HotWater", 3.1, -.85, 1.7, [(.46, 0), (.46, .06)], 14)
    cheese(g, -3.1, -.85, 3.2, .62, .4)
    cheese(g, -1.9, -.75, 3.2, .46, .32, False)
    cheese(g, -1.86, -.78, 3.52, .42, .3, False, "Bread")
    knife(g, -2.4, -1.4, 3.2, .3)
    for i, (x, m) in enumerate(((-.7, "Porphyry"), (-.1, "Herb"), (.5, "AmberPale"), (1.1, "Porphyry"))):                       # 절임 단지: 천 덮개
        lathe(g, m, x, -.9 + .12 * (i % 2), 3.2, [(.24, 0), (.27, .05), (.27, .6), (.2, .7)], 14)
        lathe(g, "Linen", x, -.9 + .12 * (i % 2), 3.86, [(.3, 0), (.24, .1), (.22, .16), (.06, .2)], 12)
        torus(g, "Straw", mat(x, -.9 + .12 * (i % 2), 3.93), .235, .022, 12, 5)
    basket(g, 2.6, -.85, 3.2, .72, .42, None, False)
    for k in range(7):
        a = k * .9
        ball(g, "Linen", 2.6 + .4 * math.cos(a) * (k < 6), -.85 + .4 * math.sin(a) * (k < 6), 3.56 + .1 * (k == 6), .14, .18, 8)
    for i, (x, y, r) in enumerate(((-3.3, -1.0, .4), (-2.55, -.8, .42), (-1.8, -1.05, .38), (-2.9, -.5, .4))):
        loaf(g, x, y, 5.5, r)
    loaf(g, -2.6, -.82, 5.86, .36)
    basket(g, -.2, -.85, 5.5, .6, .5, ("Porphyry", "FabricGold"))
    for i in range(4):
        plate(g, 1.2, -.85, 5.5 + i * .09, .46)
    lathe(g, "WoodLight", 1.2, -.85, 5.86, [(.2, 0), (.42, .2), (.46, .34), (.4, .34), (.2, .1)], 16)
    bottle(g, 2.3, -.8, 5.5, "AmberPale", 1.0)
    bottle(g, 2.8, -1.0, 5.5, "GlassGreen", .9)
    jar(g, 3.4, -.8, 5.5, .8)
    braid(g, 3.7, -1.75, 5.2, 8, "Terracotta", .15)
    braid(g, .1, -1.75, 7.5, 6, "Linen", .13)
    basket(g, -2.9, -.85, 7.8, .7, .5, None, False)
    crate(g, -.9, -.85, 7.8, 1.6, 1.2, .7, .06)
    sack(g, 1.2, -.8, 7.8, .55)
    lathe(g, "Copper", 2.8, -.85, 7.8, [(.4, 0), (.6, .16), (.62, .6), (.56, .6), (.54, .2)], 18)


@ware("Shelf_Ware", *SH)
def shelf_ware(g):
    """그릇 가게 선반: 크기 차례 항아리·겹친 사발·세운 큰 접시·깨진 조각"""
    frame(g, back=True)
    for x, s, m in ((-3.2, 1.3, "Terracotta"), (-2.0, 1.1, "Terracotta"), (-1.0, .9, "Travertine"), (-.25, .7, "Terracotta")):
        jar(g, x, -.85, .9, s, m)
    amphora(g, 1.0, -.8, .85, .64)
    amphora(g, 1.9, -.9, .85, .6, "Travertine")
    lathe(g, "Terracotta", 3.1, -.85, .9, [(.3, 0), (.66, .5), (.72, .95), (.62, .95), (.52, .5)], 20)
    for x, n, r, m in ((-3.3, 5, .42, "Terracotta"), (-2.3, 3, .46, "Travertine"), (-1.3, 6, .36, "Terracotta")):               # 겹친 사발
        for i in range(n):
            lathe(g, m if (i + n) % 4 else "PlasterRed", x + .02 * (i % 3 - 1), -.9, 3.2 + i * .15, [(r * .4, 0), (r * .9, .2), (r, .34), (r * .92, .34), (r * .4, .1)], 18)
    for x, m in ((-.3, "Terracotta"), (.55, "PlasterRed"), (1.4, "Travertine")):                                       # 세운 큰 접시: 테와 무늬
        turn(g, m, mat(x, -.45, 3.72, PI / 2 - .2), [(.25, 0), (.5, .06), (.54, .1), (.46, .09)], 22)
        turn(g, "Bronze", mat(x, -.5, 3.71, PI / 2 - .2), [(.3, .05), (.32, .085), (.28, .09)], 18)
    cup(g, 2.2, -1.1, 3.2, "Terracotta")
    cup(g, 2.65, -.8, 3.2, "Terracotta")
    cup(g, 3.1, -1.15, 3.2, "Bronze")
    turn(g, "Terracotta", mat(3.4, -.7, 3.4, 0, PI / 2, 2.2), [(.17, 0), (.05, .06), (.05, .2), (.17, .3), (.2, .52)], 12)
    for x, s, m in ((-3.3, .95, "PlasterRed"), (-2.4, .8, "Terracotta"), (-1.65, .95, "Travertine")):                        # 손잡이 물병
        lathe(g, m, x, -.85, 5.5, [(.2 * s, 0), (.42 * s, .3 * s), (.44 * s, .62 * s), (.2 * s, 1.0 * s), (.17 * s, 1.24 * s), (.27 * s, 1.4 * s), (.2 * s, 1.38 * s)], 18)
        torus(g, m, mat(x + .34 * s, -.85, 5.5 + .95 * s, PI / 2), .27 * s, .045 * s, 12, 5, -PI / 2, PI * .7)
    oil(g, -.6, -1.0, 5.5, -PI / 2, 1.1, False)
    oil(g, .1, -.8, 5.5, -PI / 2 + .3, 1.0, False)
    oil(g, .75, -1.05, 5.5, -PI / 2 - .2, 1.1, False)
    for i in range(5):
        plate(g, 1.8, -.85, 5.5 + i * .09, .52, "Travertine" if i % 2 else "Terracotta")
    crate(g, 3.1, -.85, 5.5, 1.3, 1.1, .7, .08, lid=False)
    for k in range(6):
        bx(g, "Straw", 2.8 + .13 * k, -.9 + .12 * (k % 3 - 1), 6.05, .7, .05, .05, .005, rz=k * 1.1, rx=.4)
    jar(g, 3.1, -.85, 5.9, .55, "Travertine")
    jar(g, -3.0, -.8, 7.8, .85)
    turn(g, "Terracotta", mat(-1.9, -.85, 8.08, 0, PI / 2, .3), [(.12, 0), (.3, .2), (.3, .6), (.14, .9), (.18, 1.0)], 16)
    crate(g, .3, -.85, 7.8, 1.9, 1.2, .8, -.04)
    lathe(g, "Travertine", 2.5, -.85, 7.8, [(.3, 0), (.6, .4), (.64, .7), (.56, .7), (.4, .35)], 20)


@ware("Shelf_Harbor", *SH)
def shelf_harbor(g):
    """나루 선반: 밧줄·등·부표·뱃일 상자·장부"""
    frame(g)
    coil(g, -3.0, -.85, .9, .68, .11, 4, "Straw", False)
    lathe(g, "Wood", -1.2, -.85, .9, [(.55, 0), (.66, .55), (.56, 1.15), (.5, 1.15)], 16)
    for z in (.14, .84):
        lathe(g, "Iron", -1.2, -.85, .9 + z, [(.58, 0), (.64, .02), (.64, .12), (.58, .14)], 16)
    crate(g, 1.0, -.85, .9, 2.0, 1.2, 1.2, .03, tag=True)
    bx(g, "Iron", 3.0, -.85, .9, .9, .5, .5, .1, rz=.3)                                                     # 닻추
    torus(g, "Iron", mat(3.0, -.85, 1.6, PI / 2, 0, .3), .22, .05, 14, 6)
    lantern(g, -3.3, -.85, 3.2, 1.0, False)
    lantern(g, -2.4, -.8, 3.2, .85, False)
    for i, (x, m) in enumerate(((-1.3, "PlasterRed"), (-.55, "Linen"), (.15, "PlasterRed"))):                          # 뜸
        turn(g, m, mat(x, -.9, 3.52, .2 * (i - 1)), [(.12, -.3), (.3, -.12), (.32, .1), (.2, .34), (.08, .42)], 14)
        turn(g, "Straw", mat(x, -.9, 3.52, .2 * (i - 1)), [(.315, -.04), (.335, -.03), (.335, .05), (.32, .06)], 14)
    coil(g, 1.5, -.85, 3.2, .55, .07, 4, "Leather", False)
    books(g, 2.4, -.8, 3.2, [(.28, 1.3, .9, "FabricBlue", 0), (.32, 1.4, 1.0, "Leather", 0), (.26, 1.25, .9, "Leather", 0), (.24, 1.2, .85, "Fabric", -.14)])
    for i, (x, z) in enumerate(((-3.4, 0), (-3.05, 0), (-2.7, 0), (-3.22, .3), (-2.88, .3))):
        rod(g, "Parchment", (x, -1.45, 5.66 + z), (x, -.3, 5.66 + z), .16, seg=12)
        g["FabricBlue"].hcyl(x, -1.0, 5.66 + z, .17, .1, axis="y", seg=12)
    turn(g, "Bronze", mat(-1.6, -.9, 5.55), [(.42, 0), (.45, .04), (.45, .22), (.38, .24)], 20)                        # 나침반
    g["Linen"].cyl(-1.6, -.9, 5.78, .36, .36, .02, 18)
    g["Fabric"].obox(-1.6, -.9, 5.81, .56, .06, .02, rz=.7)
    turn(g, "Copper", mat(-.7, -.9, 5.7, 0, PI / 2, .2), [(.15, -.5), (.15, 0), (.12, .01), (.12, .45), (.09, .46), (.09, .85)], 14)       # 망원경
    crate(g, 1.0, -.85, 5.5, 1.5, 1.1, .8, -.06)
    bottle(g, 2.3, -.8, 5.5, "GlassGreen", 1.0)
    bottle(g, 2.75, -1.0, 5.5, "AmberPale", .9)
    fold(g, 3.4, -.85, 5.5, .8, 1.1, [(.3, "FabricBlue"), (.26, "Leather")])
    turn(g, "Linen", mat(-2.6, -.85, 8.12, 0, PI / 2, .05) @ mat(0, 0, -1.1), [(.2, 0), (.34, .12), (.34, 2.0), (.2, 2.15)], 14)            # 말아 둔 돛
    for u in (-3.2, -2.6, -2.0):
        torus(g, "Straw", mat(u, -.85, 8.12, 0, PI / 2), .35, .035, 14, 5)
    basket(g, -.3, -.85, 7.8, .6, .6, None, True)
    crate(g, 1.6, -.85, 7.8, 1.8, 1.2, .7, .05)
    jar(g, 3.3, -.8, 7.8, .75)


@ware("Shelf_Ledger", *SH)
def shelf_ledger(g):
    """금고 장부 선반: 두꺼운 장부·두루마리·봉인 상자"""
    frame(g, b="Leather", back=True)
    L1, F1, B1, V1 = "Leather", "Fabric", "FabricBlue", "Verdigris"
    books(g, -3.8, -.85, .9, [(.42, 1.7, 1.2, L1, 0), (.42, 1.7, 1.2, L1, 0), (.42, 1.7, 1.2, F1, 0), (.38, 1.6, 1.1, L1, 0), (.42, 1.7, 1.2, B1, .1)])
    bx(g, "Iron", .1, -.85, .9, 1.7, 1.2, 1.0, .06)
    for q in (-.55, .55):
        bx(g, "Bronze", .1 + q, -.85, .89, .16, 1.26, 1.04, .02)
    disc(g, "Bronze", .1, -1.47, 1.45, .16, .08, 14)
    books(g, 1.5, -.85, .9, [(.36, 1.5, 1.1, V1, 0), (.4, 1.6, 1.15, V1, 0), (.4, 1.6, 1.15, V1, 0), (.36, 1.5, 1.1, L1, -.12)])
    books(g, -3.8, -.85, 3.2, [(.3, 1.5, 1.0, B1, 0), (.34, 1.6, 1.0, B1, 0), (.3, 1.45, 1.0, F1, 0), (.36, 1.6, 1.05, L1, 0), (.3, 1.5, 1.0, L1, 0), (.28, 1.3, .9, F1, .2)])
    for i, (z, m, r) in enumerate(((0, L1, .1), (.3, F1, -.08), (.58, B1, .2))):
        book_flat(g, .0, -.85, 3.2 + z, 1.4, 1.0, .29, m, r)
    for i, (x, z) in enumerate(((1.5, 0), (1.85, 0), (2.2, 0), (2.55, 0), (1.68, .3), (2.03, .3), (2.38, .3))):
        rod(g, "Parchment", (x, -1.45, 3.36 + z), (x, -.3, 3.36 + z), .16, seg=12)
        ball(g, "Fabric", x, -1.46, 3.36 + z, .07, seg=8)
    candle(g, 3.4, -.9, 3.2, .5)
    for i, x in enumerate((-3.2, -2.1, -1.0)):                                                              # 봉인 상자
        bx(g, "Wood" if i % 2 else "WoodLight", x, -.85, 5.5, .95, 1.1, .7, .04, rz=.04 * (i - 1))
        bx(g, "Iron", x, -1.42, 5.7, .22, .05, .3, .01)
        ball(g, "Fabric", x, -1.46, 5.72, .08, seg=8)
        bx(g, "Parchment", x + .28, -1.42, 5.86, .3, .02, .2, .003)
    books(g, .2, -.85, 5.5, [(.34, 1.5, 1.0, F1, 0), (.34, 1.5, 1.0, F1, 0), (.3, 1.4, 1.0, L1, 0), (.34, 1.5, 1.0, B1, .16)])
    scales(g, 2.8, -.85, 5.5, .8)
    for i, (x, n) in enumerate(((-3.2, 3), (-1.7, 2), (2.6, 3))):
        for k in range(n):
            book_flat(g, x, -.85, 7.8 + .28 * k, 1.3, 1.0, .27, (L1, B1, F1)[(i + k) % 3], .12 * ((k * 2 + i) % 3 - 1))
    jar(g, .4, -.8, 7.8, .8, "Bronze")


# ---------------------------------------------------------------- 대장간
@ware("Smith_Bench", 7.2, 2.9, 3.4, 0)
def smith_bench(g):
    """만들다 만 칼 작업대: 달군 막대 → 두드린 날 → 자루 끼운 칼, 바이스, 줄, 본. 폭 7 깊이 2.8"""
    for i, y in enumerate((-.95, 0, .95)):
        bx(g, "WoodLight" if i % 2 else "Wood", 0, y, 2.85, 7.1, .92, .34, .05)
        for x in (-3.1, 3.1):
            nail(g, "Iron", x, y - .2, 3.2, .06)
            nail(g, "Iron", x, y + .2, 3.2, .06)
    for x in (-3.0, 3.0):
        for y in (-1.0, 1.0):
            bx(g, "Wood", x, y, 0, .5, .5, 2.85, .06)
        bx(g, "Wood", x, 0, .5, .3, 1.6, .4, .05)
    bx(g, "Wood", 0, 0, .55, 5.8, 1.9, .16, .03)
    for i, (x, z) in enumerate(((-2.0, 0), (-1.5, 0), (-1.0, 0), (-1.75, .26), (-1.25, .26))):
        bx(g, "Iron", x, 0, .71 + z, .42, 1.6, .24, .05, rz=.03 * (i % 3 - 1))
    crate(g, 1.2, 0, .71, 1.8, 1.4, .9, .1, lid=False)
    for k in range(5):
        rod(g, "WoodLight", (.7 + .24 * k, -.4, 1.3), (.8 + .24 * k, .5, 1.75 + .05 * (k % 2)), .06, seg=6)
    z = 3.2
    bx(g, "Iron", -2.2, -.55, z, 1.7, .24, .13, .03, rz=.1)                                                      # 1 막대(끝이 달았다)
    bx(g, "Lava", -1.18, -.45, z, .5, .22, .12, .03, rz=.1)
    R.prism(g["Iron"], [(-2.9, .1), (-1.0, .0), (-.5, .12), (-1.0, .3), (-2.9, .34)], z, z + .1, axis="z")                 # 2 두드린 날(슴베)
    bx(g, "Iron", -3.1, .22, z, .5, .12, .09, .02)
    R.prism(g["Silver"], [(-2.6, .72), (-.6, .66), (-.1, .82), (-.6, .98), (-2.6, .94)], z, z + .09, axis="z")                # 3 갈아 낸 날
    g["Iron"].box(-1.7, .82, z + .095, 1.7, .05, .012)
    bx(g, "Bronze", -2.68, .83, z, .14, .62, .16, .03)
    rod(g, "Leather", (-2.75, .83, z + .1), (-3.3, .83, z + .1), .09, seg=8)
    ball(g, "Bronze", -3.38, .83, z + .1, .13, seg=10)
    bx(g, "Iron", 1.0, -1.15, z - .3, 1.0, .5, .5, .06)                                                            # 바이스
    for q in (-.16, .16):
        bx(g, "Iron", 1.0, -.95 + q, z + .1, .9, .2, .6, .04)
    rod(g, "Iron", (1.0, -1.9, z + .1), (1.0, -.7, z + .1), .08, seg=8)
    rod(g, "Iron", (.7, -1.88, z + .3), (1.3, -1.88, z - .1), .04, seg=6)
    bx(g, "Silver", 1.0, -.95, z + .35, .12, .1, 1.2, .01)
    for q, r in ((.25, .08), (.5, -.05), (.8, .16)):                                                              # 줄 셋
        bx(g, "Iron", .55, q, z, .95, .13, .07, .01, rz=r)
        rod(g, "WoodLight", (1.02, q + .47 * r, z + .05), (1.42, q + .87 * r, z + .05), .07, .05, 8)
    bx(g, "Iron", 2.2, .3, z, .4, .85, .4, .07, rz=.5)                                                              # 망치
    rod(g, "WoodLight", (2.2, .3, z + .22), (3.1, -.2, z + .1), .07, seg=8)
    bx(g, "Parchment", 2.6, .8, z, 1.3, .8, .02, .003, rz=-.12)                                                       # 칼 본
    g["Soot"].obox(2.55, .8, z + .025, .95, .1, .01, rz=-.12)
    g["Soot"].obox(2.24, .84, z + .026, .06, .36, .01, rz=-.12)
    lathe(g, "Terracotta", 3.1, -.85, z, [(.2, 0), (.26, .2), (.24, .3), (.18, .28), (.18, .1)], 14)                         # 못 종지
    for k in range(5):
        nail(g, "Bronze", 3.1 + .09 * math.cos(k * 1.3), -.85 + .09 * math.sin(k * 1.3), z + .22, .055)
    rope(g, "Leather", [(-.1, -.9, z + .03), (.15, -.6, z + .03), (-.1, -.4, z + .03), (.2, -.2, z + .03)], .035)


@ware("Tool_Wall")
def tool_wall(g):
    """연장걸이(등 = y 0, z 3.4~8.6). 폭 7: 집게 넷·망치 넷·끌·큰 가위·앞치마"""
    for i in range(6):
        bx(g, "Wood" if i % 2 else "WoodLight", 0, -.06, 3.4 + i * .86, 7.0, .12, .83, .03)
        for x in (-3.3, 0, 3.3):
            nail(g, "Iron", x, -.13, 3.8 + i * .86, .055)
    for z in (5.2, 7.7):
        bx(g, "Iron", 0, -.16, z, 6.7, .1, .16, .02)
    for i, (x, ln, w) in enumerate(((-3.0, 2.3, .22), (-2.35, 2.0, .16), (-1.7, 2.5, .28), (-1.1, 1.9, .12))):                         # 집게: 부리 모양이 다르다
        for s in (-1, 1):
            rope(g, "Iron", [(x + s * .1, -.3, 7.85 - ln), (x + s * .14, -.3, 7.0), (x - s * .05, -.3, 6.75 + .1 * (i % 2)), (x - s * w, -.3, 7.35), (x - s * (.04 if i % 2 else .13), -.3, 7.9)], .05)
        disc(g, "Iron", x, -.34, 6.82 + .08 * (i % 2), .1, .1, 10)
        rod(g, "Iron", (x, -.1, 7.2), (x, -.42, 7.26), .035, seg=6)
    for i, (x, w, h, ln) in enumerate(((-.3, .75, .42, 2.0), (.55, .55, .3, 1.6), (1.35, .95, .5, 2.3), (2.15, .5, .26, 1.5))):                # 망치
        rod(g, "WoodLight", (x, -.32, 7.9), (x + .03, -.32, 7.9 - ln), .07, .08, 8)
        bx(g, "Iron", x, -.32, 7.72, w, .32, h, .06)
        for s in (-1, 1):
            rod(g, "Iron", (x + s * .14, -.1, 7.6), (x + s * .14, -.42, 7.66), .03, seg=6)
    for i, x in enumerate((-3.1, -2.75, -2.4, -2.05, -1.7)):                                                             # 끌 꽂이
        rod(g, "WoodLight", (x, -.3, 5.4), (x, -.3, 5.85 - .05 * (i % 2)), .075, .06, 8)
        rod(g, "Iron", (x, -.3, 5.4), (x, -.3, 4.4 + .12 * (i % 3)), .04, seg=6)
    bx(g, "Leather", -2.4, -.3, 5.05, 1.9, .26, .2, .03)
    for s in (-1, 1):                                                                                                    # 쇠 가위
        rope(g, "Iron", [(-.7 + s * .22, -.28, 3.75), (-.7 + s * .2, -.28, 4.5), (-.7 - s * .12, -.28, 5.3)], .055)
    for i, (x, r) in enumerate(((.3, .1), (.95, -.1), (1.6, .05))):
        torus(g, "Iron", mat(x, -.22, 4.75, PI / 2, r, 0) @ mat(0, 0, 0, 0, 0, PI * .85), .28, .055, 14, 6, 0, PI * 1.3)
        rod(g, "Iron", (x, -.1, 5.0), (x, -.34, 5.04), .03, seg=6)

    def apron(u, v):
        return 2.75 + (u - .5) * (.7 + .9 * min(1, v * 2.2)), -.26 - .07 * math.sin(u * 9) * v, 7.6 - 3.4 * v
    sheet(g, "Leather", apron, 12, 6, .05)
    rope(g, "Leather", [(2.45, -.24, 7.6), (2.75, -.2, 8.1), (3.05, -.24, 7.6)], .03)
    bx(g, "WoodDark", 2.75, -.36, 5.3, .7, .03, .5, .01)


@ware("Coal_Bin", 5.0, 3.0, 2.0, 0)
def coal_bin(g):
    """숯 궤: 앞이 낮은 널 상자, 쌓인 숯, 꽂은 삽, 흘린 조각. 폭 5 깊이 3"""
    for s in (-1, 1):
        for i in range(3):
            bx(g, "Wood" if i % 2 else "WoodLight", s * 2.4, .1 * (i == 2), i * .62, .18, 2.9 - .5 * (i == 2), .59, .03)
        for y in (-1.3, 1.3):
            bx(g, "Iron", s * 2.4, y, .1, .26, .22, 1.3 if y < 0 else 1.9, .02)
    for i in range(3):
        bx(g, "WoodLight" if i % 2 else "Wood", 0, 1.38, i * .62, 4.7, .16, .59, .03)
        if i < 2:
            bx(g, "Wood" if i % 2 else "WoodLight", 0, -1.38, i * .62, 4.7, .16, .59, .03)
            for x in (-2.2, 0, 2.2):
                nail(g, "Iron", x, -1.48, i * .62 + .3, .06)
    bx(g, "Soot", 0, 0, .1, 4.6, 2.6, .9, .1)
    for i, (x, y, z, s) in enumerate(((-1.9, -.9, .95, .5), (-1.2, -1.0, .95, .62), (-.5, -.95, 1.0, .5), (.2, -1.0, .95, .66), (.95, -.9, 1.0, .54), (1.7, -.95, .95, .6), (-1.8, -.2, 1.15, .7), (-1.0, -.3, 1.25, .6), (-.2, -.25, 1.35, .72), (.6, -.3, 1.3, .58), (1.35, -.25, 1.2, .7), (2.0, -.2, 1.0, .5),
                                      (-1.6, .5, 1.4, .7), (-.8, .5, 1.6, .76), (0, .55, 1.7, .66), (.8, .5, 1.6, .74), (1.6, .5, 1.35, .66), (-1.2, 1.0, 1.6, .6), (-.3, 1.0, 1.85, .7), (.5, 1.05, 1.8, .6), (1.3, 1.0, 1.55, .7), (-2.0, 1.0, 1.25, .54), (2.0, .9, 1.15, .5))):
        bx(g, "Soot" if i % 4 else "Basalt", x, y, z - .15, s, s * .8, s * .7, s * .2, rx=.5 * ((i * 3) % 5 - 2) / 2, ry=.4 * ((i * 2) % 5 - 2) / 2, rz=i * 1.3)
    rod(g, "WoodLight", (1.2, -.3, 1.5), (1.9, -.9, 4.3), .075, seg=8)
    rod(g, "Wood", (1.75, -1.12, 4.3), (2.1, -.72, 4.36), .08, seg=8)
    bx(g, "Iron", 1.12, -.23, 1.1, .8, .12, .8, .03, rx=-.2, ry=.2, rz=.7)
    for x, y, s in ((-1.4, -1.8, .3), (-.5, -2.0, .2), (.7, -1.75, .34), (1.0, -2.05, .18), (2.3, -1.8, .24)):
        bx(g, "Soot", x, y, 0, s, s * .8, s * .7, s * .2, rz=x * 3)


@ware("Quench_Tub", 4.6, 2.2, 2.2, 0)
def quench_tub(g):
    """담금질 구유: 통나무를 판 물통에 식는 칼, 걸친 집게, 젖은 바닥. 길이 4.6"""
    for s in (-1, 1):
        for i in range(3):
            g["Wood" if (i + (s > 0)) % 2 else "WoodLight"].obox(0, s * (.72 + .12 * i), .55 + i * .55, 4.4, .16, .53, rx=-s * .2)
        g["Wood"].obox(s * 2.15, 0, 1.05, .16, 1.75, 1.75, ry=s * .06)
        bx(g, "Wood", s * 1.5, 0, 0, .4, 2.2, .34, .05)
        for q in (-1, 1):
            g["Iron"].obox(q * 1.2, s * .9, 1.1, .2, .08, 1.75, rx=-s * .2)
    bx(g, "HotWater", 0, 0, 1.3, 4.2, 1.5, .24, .02)
    for q, (x, r) in enumerate(((-.8, .5), (-.2, .35))):
        rod(g, "Leather", (x - .4, .3, 2.5), (x - .75, .45, 3.0), .09, seg=8)
        bx(g, "Bronze", x - .37, .28, 2.38, .5, .2, .13, .03, ry=.6)
        rod(g, "Silver", (x - .35, .28, 2.4), (x + .4, 0, 1.4), .09, .07, 4)
    for s in (-1, 1):                                                                                                       # 걸친 집게
        rope(g, "Iron", [(1.0 + s * .06, -1.5, 2.2), (1.05 - s * .04, -.4, 2.26), (1.05 + s * .16, .1, 1.95), (1.05 + s * .05, .5, 1.6)], .05)
    drape(g, "Linen", 1.75, -.98, 2.1, .7, 1.1, .05, 2, 10)
    lathe(g, "BasaltLight", -1.9, -1.5, 0, [(.7, 0), (.66, .015)], 14)
    g["Vent"].box(.2, 0, 1.7, .4, .4, .4)


@ware("Blade_Stand", 5.4, 1.8, 3.4, 0)
def blade_stand(g):
    """모래 상자에 꽂아 식히는 날 일곱: 길이와 단계가 다르다. 폭 5.2"""
    for s in (-1, 1):
        for i in range(2):
            bx(g, "Wood" if i % 2 else "WoodLight", 0, s * .78, .5 + i * .5, 5.2, .15, .48, .03)
        bx(g, "Wood", s * 2.52, 0, .5, .15, 1.5, .98, .03)
        for y in (-.6, .6):
            bx(g, "Wood", s * 2.3, y, 0, .3, .3, 1.5, .04)
        for i in range(2):
            for q in (-2.3, 2.3):
                nail(g, "Iron", q, s * .88, .74 + i * .5, .05)
    bx(g, "Sand", 0, 0, .55, 4.95, 1.45, .8, .02)
    for x, y, r in ((-1.9, .2, .3), (-.3, -.3, .24), (1.4, .3, .3), (.6, .35, .2)):
        lathe(g, "Sand", x, y, 1.33, [(r, 0), (r * .5, .09), (.03, .12)], 10)
    for i, (x, y, h, t, m, kind) in enumerate(((-2.1, -.1, 2.0, .05, "Iron", 0), (-1.4, .15, 2.4, -.04, "Iron", 1), (-.7, -.1, 1.8, .08, "Silver", 1), (0, .1, 2.6, -.02, "Iron", 0), (.75, -.15, 2.1, -.09, "Silver", 2), (1.45, .1, 2.5, .03, "Silver", 2), (2.1, -.1, 1.7, .12, "Iron", 1))):
        def blade(g):
            R.prism(g[m], [(-.16, 0), (.16, 0), (.2, h * .5), (.17, h), (-.17, h), (-.2, h * .5)], -.04, .04)
            g["BasaltLight"].box(0, 0, h * .5, .05, .1, h * .8)
            if kind < 2:
                bx(g, "Iron", 0, 0, h, .12, .08, .6, .01)                                                        # 드러난 슴베
            else:
                bx(g, "Bronze", 0, 0, h, .62, .2, .16, .03)
                lathe(g, "Leather", 0, 0, h + .16, [(.09, 0), (.12, .2), (.09, .42), (.11, .62)], 10)
                for q in (.24, .4, .56):
                    torus(g, "Bronze", mat(0, 0, h + q), .11, .015, 10, 4)
                ball(g, "Bronze", 0, 0, h + .86, .15, seg=10)
        sub(g, x, y, 1.1, .3 * (i % 3 - 1), blade, rx=t, ry=t * .8)


# ---------------------------------------------------------------- 여관
@ware("Tavern_A", 3.8, 3.8, 3.0, 0)
def tavern_a(g):
    """술자리 하나: 네모 탁자, 의자 넷(하나는 물러나고 하나는 쓰러졌다), 패 노름판, 엎은 술"""
    for i in range(4):
        bx(g, "WoodLight" if i % 2 else "Wood", 0, -1.35 + .9 * i, 2.72, 3.7, .87, .22, .04)
    for s in (-1, 1):
        bx(g, "Wood", s * 1.5, 0, 2.5, .22, 3.2, .24, .03)
        bx(g, "Wood", 0, s * 1.5, 2.44, 2.8, .2, .28, .03)
        for q in (-1, 1):
            bx(g, "Wood", s * 1.5, q * 1.5, 0, .32, .32, 2.7, .05)
            nail(g, "Iron", s * 1.5, q * 1.7, 2.95, .055)
    z = 2.94
    for (x, y, r, full) in ((-1.1, -1.0, 2.4, True), (1.2, -.7, .3, True), (1.0, 1.1, 1.0, False)):
        mug(g, x, y, z, 1.05, r, full)
    turn(g, "Wood", mat(-1.2, .75, z + .25, 0, PI / 2, .6), [(.24, 0), (.26, .05), (.23, .56), (.18, .55)], 12)                       # 엎은 잔과 흘린 술
    lathe(g, "AmberDeep", -.62, 1.05, z, [(.42, 0), (.4, .012)], 14)
    lathe(g, "AmberDeep", -.25, 1.3, z, [(.2, 0), (.18, .011)], 10)
    for i, (x, y, r, m) in enumerate(((-.2, -.3, .1, "Linen"), (.05, -.25, .35, "Linen"), (.28, -.1, .7, "Fabric"), (-.5, -.5, -.4, "Fabric"), (.5, .4, 1.2, "Linen"), (1.3, .25, .4, "Fabric"), (1.36, .32, .62, "Fabric"))):          # 패
        g[m].obox(x, y, z + .012 + .008 * i, .3, .44, .008, rz=r)
        g["Soot" if m == "Linen" else "FabricGold"].obox(x, y, z + .02 + .008 * i, .12, .12, .006, rz=r + PI / 4)
    coins(g, .3, .75, z, 5)
    coins(g, .62, .8, z, 2)
    coins(g, -.75, -.1, z, 3, "Silver")
    candle(g, 0, .3, z, .4)
    plate(g, .3, -1.25, z, .42)
    cheese(g, .28, -1.25, z + .1, .24, .2)
    chair(g, -.1, 2.9, 0)
    chair(g, -2.9, -.2, PI / 2 + .15)
    chair(g, 3.4, .5, -PI / 2 + .35)

    def fallen(g):
        chair(g, 0, 0)
    sub(g, .7, -3.6, .75, 2.5, fallen, rx=PI / 2)


@ware("Tavern_B", 4.0, 4.0, 3.0, 0)
def tavern_b(g):
    """먹던 상 하나: 통을 받친 둥근 탁자, 국 사발·빵·주전자·촛농, 걸상 넷"""
    lathe(g, "Wood", 0, 0, 0, [(.95, 0), (1.12, .6), (1.16, 1.3), (1.12, 2.0), (.95, 2.6)], 20)
    for h, r in ((.2, 1.02), (.85, 1.15), (1.7, 1.15), (2.3, 1.05)):
        lathe(g, "Iron", 0, 0, h, [(r - .03, 0), (r + .02, .01), (r + .02, .13), (r - .03, .14)], 20)
    for i in range(6):                                                                                                       # 널을 이어 자른 둥근 판
        y = -1.75 + .7 * i
        w = math.sqrt(max(.1, 2.05 ** 2 - max(abs(y - .33), abs(y + .33)) ** 2))
        bx(g, "WoodLight" if i % 2 else "Wood", 0, y, 2.6, w * 2, .68, .22, .04)
    lathe(g, "Iron", 0, 0, 2.62, [(2.0, 0), (2.1, .01), (2.1, .16), (2.0, .17)], 28)
    z = 2.82
    for k, (a, m) in enumerate(((.3, "Porphyry"), (1.9, "AmberDeep"), (3.5, "Porphyry"))):
        x, y = 1.25 * math.cos(a), 1.25 * math.sin(a)
        lathe(g, "WoodLight", x, y, z, [(.2, 0), (.4, .18), (.44, .3), (.38, .3), (.33, .2)], 16)
        lathe(g, m, x, y, z + .2, [(.34, 0), (.35, .05)], 14)
        ball(g, "Bread", x + .1, y, z + .25, .1, .06, 8)
        rod(g, "Wood", (x + .1, y - .1, z + .24), (x + .5, y - .5, z + .5), .03, seg=6)
    lathe(g, "Copper", .1, .1, z, [(.32, 0), (.42, .1), (.4, .55), (.2, .85), (.22, 1.0), (.3, 1.06), (.2, 1.02)], 18)
    torus(g, "Copper", mat(.46, .1, z + .6, PI / 2), .28, .04, 12, 5, -PI / 2, PI / 2)
    loaf(g, -.7, -.2, z, .36)
    bx(g, "Bread", -.3, -.75, z, .34, .3, .12, .05, rz=.5)
    knife(g, -.75, -.75, z, .8, .7)
    mug(g, .6, -1.2, z, 1.0, 5.2)
    mug(g, -1.35, .75, z, 1.0, 2.6)
    candle(g, .9, .5, z, .28)
    for a in (.35, 1.95, 3.5, 5.2):
        q = 3.0 if a != 5.2 else 3.5
        stool(g, q * math.cos(a), q * math.sin(a))


@ware("Cask_Row", 8.2, 3.2, 4.8, -1.6)
def cask_row(g):
    """술통 줄(등 = y 0): 받침에 눕힌 큰 통 셋, 위에 둘, 마개 꼭지와 받는 잔, 분필 표. 폭 8.2"""
    def cask(g, x, z, r, ln, mark):
        M = mat(x, -3.0, z, -PI / 2)
        turn(g, "WoodLight" if mark % 2 else "Wood", M, [(r * .84, 0), (r * .97, ln * .22), (r, ln * .5), (r * .97, ln * .78), (r * .84, ln)], 22)
        for k in range(11):                                                                                                    # 널 이음
            a = 2 * PI * (k + .5) / 11
            p = [M @ Vector((q * r * 1.002 * math.cos(a), q * r * 1.002 * math.sin(a), h * ln)) for q, h in ((.84, .01), (.97, .22), (1, .5), (.97, .78))]
            rope(g, "WoodDark", p, .014, 4)
        for h, q in ((.03, .86), (.2, .965), (.72, .985), (.9, .92)):
            turn(g, "Iron", M, [(q * r, h * ln), (q * r + .035, h * ln), (q * r + .035, h * ln + .15), (q * r, h * ln + .15)], 22)
        disc(g, "WoodLight", x, -3.02, z, r * .8, .06, 22)                                                                     # 통 머리와 널 이음
        for y in (-.5, -.17, .17, .5):
            g["WoodDark"].box(x + y * r, -3.055, z, .025, .012, 2 * math.sqrt((r * .78) ** 2 - (y * r) ** 2))
        bx(g, "Wood", x, -3.06, z + r * .2, r * 1.3, .06, .16, .02)
        rod(g, "Bronze", (x, -3.0, z - r * .5), (x, -3.4, z - r * .54), .08, .06, 10)                                                    # 꼭지
        rod(g, "Bronze", (x, -3.28, z - r * .54), (x, -3.28, z - r * .54 - .2), .055, seg=8)
        rod(g, "Bronze", (x, -3.22, z - r * .5), (x, -3.22, z - r * .5 + .28), .03, seg=6)
        bx(g, "Bronze", x, -3.22, z - r * .5 + .26, .26, .07, .07, .02)
        for k in range(mark):                                                                                                   # 분필 금
            g["Linen"].obox(x - .22 + k * .13, -3.075, z + r * .38, .03, .012, .3, ry=.08 * (k % 2))
    for i, (x, m) in enumerate(((-2.7, 3), (0, 5), (2.7, 2))):
        cask(g, x, 1.72, 1.24, 2.9, m)
    cask(g, -1.35, 3.92, 1.12, 2.7, 4)
    cask(g, 1.4, 3.92, 1.12, 2.7, 1)
    for y in (-2.6, -.6):
        bx(g, "Wood", 0, y, .2, 8.2, .34, .36, .05)
        for x in (-3.9, -1.35, 1.35, 3.9):
            g["Wood"].obox(x, y, .72, .5, .34, .7, ry=(.5 if x < -2 or x == 1.35 else -.5))
        for x in (-3.7, 0, 3.7):
            bx(g, "BasaltLight", x, y, 0, .6, .5, .22, .04)
    bucket(g, 0, -3.45, 0, .62, "AmberDeep")
    lathe(g, "AmberDeep", 2.7, -3.35, 0, [(.34, 0), (.32, .013)], 12)
    mug(g, 3.85, -2.5, .56, 1.0, .5, False)


@ware("Key_Board")
def key_board(g):
    """방 열쇠판(등 = y 0, z 5~7.8). 폭 4: 고리 여덟, 하나는 비었다, 아래 종 하나"""
    bx(g, "WoodLight", 0, -.07, 5.0, 4.0, .14, 2.7, .04)
    for z, h in ((4.9, .2), (7.6, .24)):
        bx(g, "Wood", 0, -.12, z, 4.3, .24, h, .05)
    for i in range(8):
        x, z = -1.5 + (i % 4) * 1.0, 7.15 - 1.2 * (i // 4)
        bx(g, "Parchment", x, -.15, z + .1, .4, .02, .22, .004)
        g["Soot"].box(x - .05 * (i % 3), -.165, z + .21, .05 + .05 * (i % 4), .01, .1)
        rod(g, "Bronze", (x, -.12, z), (x, -.34, z + .05), .03, seg=6)
        if i == 5:
            continue
        torus(g, "Iron", mat(x, -.3, z - .12, PI / 2, .1 * (i % 3 - 1)), .12, .025, 12, 5)
        rod(g, "Iron", (x, -.3, z - .24), (x + .03 * (i % 3 - 1), -.3, z - .72), .03, seg=6)
        for q in (.58, .68):
            bx(g, "Iron", x + .08, -.3, z - q, .14, .04, .06, .005)
        bx(g, "Leather", x - .16, -.27, z - .62, .16, .04, .34, .02, ry=.15)
    lathe(g, "Bronze", 1.7, -.5, 4.35, [(.3, 0), (.26, .08), (.18, .32), (.06, .42)], 16)
    rope(g, "Iron", [(1.7, -.12, 4.9), (1.7, -.5, 4.98), (1.7, -.5, 4.76)], .035)
    ball(g, "Iron", 1.7, -.5, 4.33, .07, seg=8)


@ware("Pan_Rail")
def pan_rail(g):
    """부엌 위 쇠 걸대(천장 = z 0): 구리 냄비·국자·훈제 고기·마늘. 폭 6"""
    for x in (-2.8, 2.8):
        rod(g, "Iron", (x, 0, 0), (x, 0, -1.5), .05, seg=6)
    rod(g, "Iron", (-3.1, 0, -1.5), (3.1, 0, -1.5), .07, seg=8)
    for x, r, ln, m in ((-2.4, .5, 1.0, "Copper"), (-1.45, .38, .8, "Iron"), (1.0, .44, .9, "Copper")):
        torus(g, "Iron", mat(x, 0, -1.62, PI / 2, 0, PI / 2), .1, .025, 10, 4)
        rod(g, m, (x, 0, -1.7), (x, .02, -1.7 - ln), .05, .04, 6)
        turn(g, m, mat(x, -.12, -1.7 - ln - r * .9, PI / 2), [(r * .8, 0), (r, .1), (r * 1.02, -.18), (r * .93, -.18), (r * .85, -.02)][::-1], 20)
        turn(g, "Soot", mat(x, .0, -1.7 - ln - r * .9, PI / 2), [(r * .8, -.2), (r * .7, -.215)], 16)
    ham(g, -.6, 0, -1.55, .95)
    ham(g, 1.85, .05, -1.55, .8)
    braid(g, .2, 0, -1.5, 7, "Linen", .13)
    braid(g, 2.55, 0, -1.5, 6, "Terracotta", .16)
    for x in (-3.0, -1.95):
        rod(g, "Copper", (x, 0, -1.55), (x, 0, -2.7), .03, seg=6)
        ball(g, "Copper", x, -.03, -2.8, .17, .12, 12)


# ---------------------------------------------------------------- 약방
@ware("Herb_Cabinet", 7.6, 2.0, 8.4, -.95)
def herb_cabinet(g):
    """약재 서랍장(등 = y 0): 서랍 서른, 이름표, 손잡이, 몇은 덜 닫혔다. 위 칸 단지. 폭 7.6"""
    bx(g, "Wood", 0, -.95, 0, 7.6, 2.0, .4, .06)
    bx(g, "Wood", 0, -.85, .4, 7.3, 1.7, 5.3, .04)
    bx(g, "WoodLight", 0, -.95, 5.7, 7.7, 2.0, .2, .05)
    op = {(1, 3): .5, (4, 1): .34, (2, 0): .22, (5, 4): .42}
    for i in range(6):
        for j in range(5):
            x, z, o = -3.02 + i * 1.21, .5 + j * 1.03, op.get((i, j), 0)
            y = -1.72 - o
            bx(g, "WoodLight" if (i + j * 2) % 5 else "Leather", x, y, z, 1.14, .1, .95, .025)
            bx(g, "Wood", x, y - .05, z + .1, .92, .05, .74, .02)
            bx(g, "Parchment", x, y - .085, z + .5, .52, .02, .22, .003)
            g["Soot"].box(x - .04 * ((i + j) % 3), y - .1, z + .61, .3, .01, .03)
            ball(g, "Bronze", x, y - .15, z + .32, .085, seg=10)
            disc(g, "Bronze", x, y - .085, z + .32, .11, .03, 12)
            if o:
                for s in (-1, 1):
                    bx(g, "Wood", x + s * .5, y + o / 2, z + .1, .06, o, .7, .01)
                bx(g, "Soot", x, y + o / 2, z + .1, .94, o, .4, .005)
                leaf(g, x, y + o * .5, z + .55, ("Herb", "Porphyry", "FabricGold", "Straw")[(i + j) % 4], 7, .34)
    for x in (-3.65, -1.2, 1.2, 3.65):
        bx(g, "Wood", x, -1.0, 5.9, .2, 1.5, 2.1, .03)
    bx(g, "Wood", 0, -.1, 5.9, 7.4, .12, 2.1, .01)
    bx(g, "Wood", 0, -.95, 8.0, 7.8, 2.1, .3, .07)
    for x in range(-9, 10, 2):
        bx(g, "WoodLight", x * .4, -1.98, 7.78, .3, .1, .24, .03)
    for i, (x, m, s) in enumerate(((-3.0, "Marble", 1.0), (-2.4, "Marble", .9), (-1.75, "Marble", 1.05), (-.6, "GlassGreen", 1), (0, "AmberPale", 1), (.6, "HotWater", 1), (1.85, "Marble", .95), (2.5, "Marble", 1.05), (3.15, "Marble", .85))):
        if m == "Marble":
            lathe(g, m, x, -1.05, 5.9, [(.22 * s, 0), (.29 * s, .1), (.3 * s, .8 * s), (.2 * s, .98 * s), (.24 * s, 1.06 * s)], 16)
            lathe(g, "FabricBlue", x, -1.05, 5.9 + .3 * s, [(.295 * s, 0), (.31 * s, .01), (.31 * s, .2), (.295 * s, .21)], 16)
            ball(g, "Leather", x, -1.05, 5.92 + 1.1 * s, .2 * s, .12, 10)
        else:
            flask(g, x, -1.0 - .1 * (i % 2), 5.9, m, 1.45)
    scroll(g, -2.4, -1.0, 8.3, 1.5, .1)
    basket(g, .4, -.95, 8.3, .55, .45)
    leaf(g, .4, -.95, 8.68, "Herb", 9, .5)
    book_flat(g, 2.5, -1.0, 8.3, 1.2, .9, .26, "Verdigris", .1)


@ware("Still", 6.4, 3.0, 4.2, 0)
def still(g):
    """증류기: 벽돌 아궁이 위 구리 솥, 백조 목, 찬물 통 속 나선관, 받는 병. 폭 6.4"""
    for i in range(4):                                                                                                          # 벽돌 아궁이
        lathe(g, "Brick", -1.7, 0, i * .5, [(1.4 - .02 * (i % 2), 0), (1.42, .05), (1.42, .43), (1.38, .47)], 14)
        lathe(g, "Plaster", -1.7, 0, i * .5 + .46, [(1.36, 0), (1.36, .05)], 14)
    R.arch(g, -1.7, -1.32, .75, .9, .3, t=.26, mat="Travertine", n=7)
    bx(g, "Soot", -1.7, -1.32, .05, .9, .16, 1.0, .02)
    for x, h in ((-1.95, .4), (-1.65, .6), (-1.42, .36)):
        lathe(g, "Glow", x, -1.42, .16, [(.08, 0), (.12, h * .3), (.05, h * .7), (.005, h)], 6)
    bx(g, "Soot", -1.7, -1.7, 0, 1.0, .7, .08, .03)
    bx(g, "Ash", -1.55, -1.75, .05, .5, .4, .07, .03)
    lathe(g, "Soot", -1.7, 0, 1.97, [(1.2, 0), (1.12, .08)], 18)
    lathe(g, "Copper", -1.7, 0, 2.0, [(.9, 0), (1.12, .35), (1.08, .85), (.7, 1.2), (.4, 1.35), (.42, 1.45), (.6, 1.7), (.55, 2.0), (.25, 2.25), (.1, 2.3)], 24)      # 솥
    for h, r in ((.55, 1.125), (1.38, .44)):
        torus(g, "Bronze", mat(-1.7, 0, 2.0 + h), r, .045, 24, 5)
    for k in range(10):
        a = 2 * PI * k / 10
        nail(g, "Bronze", -1.7 + 1.13 * math.cos(a), 1.13 * math.sin(a), 2.72, .05)
    pts = [(-1.7, 0, 4.2), (-1.4, 0, 4.55), (-.9, 0, 4.6), (0, 0, 4.2), (1.1, 0, 3.55), (1.75, 0, 3.4)]
    for k, (p, q) in enumerate(zip(pts, pts[1:])):
        rod(g, "Copper", p, q, .19 - .025 * k, .165 - .025 * k, 12)
        ball(g, "Copper", *q, .165 - .025 * k, seg=10)
    lathe(g, "Wood", 1.8, 0, 0, [(.95, 0), (1.05, .5), (1.08, 1.4), (1.0, 2.7), (.9, 2.7), (.92, 2.45)], 20)                                          # 찬물 통
    for h, r in ((.25, 1.01), (1.2, 1.08), (2.3, 1.03)):
        lathe(g, "Iron", 1.8, 0, h, [(r - .02, 0), (r + .025, .01), (r + .025, .14), (r - .02, .15)], 20)
    lathe(g, "HotWater", 1.8, 0, 2.42, [(.9, 0), (.92, .1)], 18)
    torus(g, "Copper", mat(1.8, 0, 2.62, .06), .6, .06, 20, 6)
    torus(g, "Copper", mat(1.8, 0, 2.78, -.05), .6, .06, 20, 6)
    rod(g, "Copper", (1.75, 0, 3.42), (2.2, .4, 2.8), .06, seg=8)
    rope(g, "Copper", [(1.8, -.9, .95), (1.8, -1.2, .92), (1.8, -1.3, .74)], .05, 8)
    flask(g, 1.8, -1.32, 0, "AmberPale", 1.0)
    stool(g, 3.4, -.9)
    bx(g, "Parchment", 3.35, -.9, 1.77, .6, .8, .02, .003, rz=.3)
    bucket(g, .3, -1.05, 0, .7)
    log(g, (-3.2, -1.3, .2), (-3.1, .1, .2), .2)
    log(g, (-3.55, -1.2, .2), (-3.5, .2, .2), .18)
    log(g, (-3.35, -1.25, .52), (-3.3, .1, .52), .18)
    g["LampPt"].box(-1.7, -2.2, 1.0, .3, .3, .3)


@ware("Herb_Bench", 6.6, 2.9, 3.0, 0)
def herb_bench(g):
    """약초 다듬는 상: 도마와 반달칼, 잎 무더기 다섯, 절구 둘, 말리는 채반, 처방전"""
    for i in range(3):
        bx(g, "WoodLight" if i % 2 else "Wood", 0, -.94 + .94 * i, 2.75, 6.6, .91, .24, .04)
    for x in (-2.9, 2.9):
        for y in (-1.05, 1.05):
            lathe(g, "Wood", x, y, 0, [(.2, 0), (.26, .2), (.15, .5), (.22, 1.4), (.15, 2.3), (.24, 2.75)], 14)
        bx(g, "Wood", x, 0, .55, .16, 1.9, .2, .03)
    bx(g, "Wood", 0, 0, .6, 5.8, .2, .2, .03)
    z = 2.99
    bx(g, "Leather", -1.9, -.45, z, 1.7, 1.2, .14, .04)
    for k in range(6):
        g["WoodDark"].obox(-1.9 + .2 * (k - 2.5), -.45, z + .145, .02, .7, .008, rz=.1 * (k % 3 - 1))
    leaf(g, -2.25, -.45, z + .14, "Herb", 10, .5)
    knife(g, -1.6, -.6, z + .14, .9, 1.0)
    lathe(g, "MarbleDark", -.2, -.2, z, [(.42, 0), (.36, .12), (.58, .55), (.64, .85), (.54, .85), (.34, .4)], 22)
    lathe(g, "Herb", -.2, -.2, z + .4, [(.42, 0), (.2, .12)], 12)
    rod(g, "Marble", (-.2, -.25, z + .5), (.25, .05, z + 1.45), .09, .14, 12)
    lathe(g, "Bronze", .85, -.75, z, [(.2, 0), (.18, .06), (.3, .3), (.33, .46), (.27, .46), (.16, .2)], 16)
    rod(g, "Bronze", (.85, -.75, z + .2), (1.05, -.6, z + .75), .045, .06, 8)
    for x, y, r, m in ((1.8, .3, .75, "Porphyry"), (3.0, -.2, .58, "FabricGold")):                                                                # 채반
        lathe(g, "Straw", x, y, z, [(r * .92, 0), (r, .04), (r, .13), (r * .92, .13), (r * .9, .05)], 20)
        leaf(g, x, y, z + .05, m, 12, r * .8)
    leaf(g, -2.7, .75, z, "Herb", 9, .5)
    leaf(g, -1.6, .85, z, "Straw", 9, .5, 1)
    leaf(g, -.4, .9, z, "Porphyry", 7, .4)
    for x, m in ((2.3, "GlassGreen"), (2.65, "AmberPale")):
        flask(g, x, -.95, z, m, 1.0)
    bx(g, "Parchment", 1.5, -1.0, z, .8, .6, .02, .003, rz=-.2)
    for k in range(4):
        g["Soot"].obox(1.48, -.82 - .11 * k, z + .025, .5 - .1 * (k == 3), .025, .008, rz=-.2)
    rope(g, "Straw", [(.6, .8, z + .03), (.9, .6, z + .03), (1.1, .9, z + .03), (.8, 1.05, z + .03)], .03)
    basket(g, -1.2, 0, .82, .7, .7)
    leaf(g, -1.2, 0, 1.4, "Herb", 10, .6)
    sack(g, 1.0, 0, .0, .7, "Linen", "Straw")


@ware("Herb_Bundles")
def herb_bundles(g):
    """들보에 매단 말린 풀 줄(천장 = z 0). 폭 7: 다발마다 풀이 다르다"""
    for x in (-3.3, 0, 3.3):
        rope(g, "Straw", [(x, 0, 0), (x, 0, -1.2)], .03)
    pts = sag((-3.3, 0, -1.2), (0, 0, -1.2), .14) + sag((0, 0, -1.2), (3.3, 0, -1.2), .14)[1:]
    rope(g, "Straw", pts, .045)
    for i, (x, h, m, t) in enumerate(((-2.9, 1.5, "Herb", None), (-2.3, 1.2, "Straw", "FabricGold"), (-1.65, 1.7, "Herb", "Porphyry"), (-.95, 1.3, "Herb", None), (-.35, 1.1, "Straw", "Fabric"), (.45, 1.6, "Herb", "FabricGold"), (1.15, 1.25, "Straw", None), (1.8, 1.65, "Herb", None), (2.35, 1.2, "Herb", "Porphyry"), (2.9, 1.4, "Straw", "FabricGold"))):
        u = abs(x) / 3.3
        bunch(g, x, 0, -1.2 - .56 * u * (1 - u), h, m, t, i)


# ---------------------------------------------------------------- 잡화점
@ware("Stall_Food", 7.2, 3.6, 3.4, 0)
def stall_food(g):
    """과일·채소 매대: 양쪽에서 보는 비스듬한 상자 여섯, 가운데 저울과 팻말. 폭 7.2 깊이 3.6"""
    for x in (-3.2, 0, 3.2):
        for s in (-1, 1):
            rod(g, "Wood", (x, s * 1.6, 0), (x, s * .3, 3.0), .13, seg=8)
        bx(g, "Wood", x, 0, .5, .16, 2.4, .2, .03)
    bx(g, "Wood", 0, 0, 2.95, 7.0, .9, .2, .04)
    fills = [("Porphyry", .2, 0), ("Herb", .27, 1), ("FabricGold", .19, 0), ("Terracotta", .21, 0), ("PlasterRed", .2, 1), ("Linen", .17, 0)]
    n = 0
    for s in (-1, 1):
        for x in (-2.35, 0, 2.35):
            m, r, big = fills[n]

            def box(g):
                bx(g, "Straw", 0, 0, .06, 2.0, 1.4, .1, .01)
                for q in (-1, 1):
                    bx(g, "WoodLight" if n % 2 else "Wood", 0, q * .75, 0, 2.2, .1, .42 if q > 0 else .34, .02)
                    bx(g, "Wood", q * 1.06, 0, 0, .1, 1.5, .4, .02)
                    for w in (-.95, .95):
                        nail(g, "Iron", w, q * .81, .2, .035)
                for j in range(4 if not big else 3):
                    for i in range(5 if not big else 4):
                        k = i * 3 + j * 5 + n
                        if (n, i, j) in ((0, 4, 0), (3, 0, 0), (3, 1, 0), (5, 3, 3)):                                                             # 팔려 나간 자리
                            continue
                        c = 5 if not big else 4
                        px, py = -.84 + 1.68 * (i + .5) / c + .03 * (k % 3 - 1), -.6 + 1.2 * (j + .5) / (4 if not big else 3) + .03 * (k % 2)
                        ball(g, m if k % 7 else "Herb", px, py, .2 + r * .7 + .05 * (k % 3), r, r * .9, 10)
                        if m in ("Porphyry", "PlasterRed", "FabricGold"):
                            rod(g, "Wood", (px, py, .2 + r * 1.5), (px + .03, py, .2 + r * 1.95 + .05), .02, seg=4)
                for i, (px, py) in enumerate(((-.4, -.2), (.35, .15))):
                    ball(g, m, px, py, .2 + r * 2.0, r, r * .9, 10)
            sub(g, x, s * 1.12, 1.9, 0 if s < 0 else PI, box, rx=.42)
            tag(g, x + .7, s * 1.98, 1.72, 0 if s < 0 else PI, .4)
            n += 1
    scales(g, -.2, 0, 3.15, .9, .1)
    basket(g, 2.2, 0, 3.15, .6, .42, ("Bread", "Bread"), False)
    cheese(g, -2.3, 0, 3.15, .42, .3)
    knife(g, -1.5, -.1, 3.15, 1.2, .8)
    sack(g, -1.6, 0, 0, .7, "Straw")
    crate(g, 1.6, 0, 0, 1.8, 1.4, 1.1, .1)


@ware("Stall_Goods", 7.2, 3.2, 3.2, 0)
def stall_goods(g):
    """잡화 매대: 천 깐 상 위에 그릇·등·모자·빗·장난감 배, 앞뒤 어느 쪽에서도 본다. 폭 7.2"""
    bx(g, "Wood", 0, 0, 2.6, 7.0, 3.0, .2, .04)
    for x in (-3.2, 3.2):
        for y in (-1.25, 1.25):
            bx(g, "Wood", x, y, 0, .26, .26, 2.6, .04)
    bx(g, "FabricBlue", 0, 0, 2.8, 7.2, 3.2, .05, .02)
    for s in (-1, 1):
        drape(g, "FabricBlue", 0, s * 1.6, 2.84, 7.15, 1.7, .07, 9, 60)
        for i in range(12):
            R.prism(g["FabricGold"], [(-3.3 + i * .6 - .2, 1.42), (-3.3 + i * .6 + .2, 1.42), (-3.3 + i * .6, 1.16)], s * 1.68 - .03, s * 1.68 + .03)
        drape(g, "FabricBlue", s * 3.6, 0, 2.84, 3.15, 1.7, .06, 4, 30, rz=PI / 2)
    z = 2.85
    for i, (x, y, s, m) in enumerate(((-3.0, .9, .8, "Terracotta"), (-2.3, 1.05, .65, "Travertine"), (-3.05, .1, .6, "Travertine"))):
        jar(g, x, y, z, s, m)
    lathe(g, "Wood", -2.3, -.3, z, [(.5, 0), (.5, .12)], 16)
    lantern(g, -2.3, -.3, z + .12, .9, False)
    for i, (x, y) in enumerate(((-3.1, -1.05), (-2.7, -1.2), (-2.35, -1.0))):
        cup(g, x, y, z, ("Copper", "Bronze", "Copper")[i])
    hat(g, -1.0, .75, z + .0, 1.0)
    hat(g, -.98, .74, z + .16, .98)
    hat(g, -.2, 1.0, z, .85, .12)
    q = fold(g, -.9, -.75, z, 1.5, 1.0, [(.22, "Fabric"), (.22, "FabricGold"), (.2, "Linen")], .06)
    R.prism(g["WoodLight"], [(.2, -.9), (.9, -.9), (.9, -.75), (.2, -.75)], z, z + .06, axis="z")                                                      # 빗
    for k in range(9):
        g["WoodLight"].box(.24 + .078 * k, -.62, z + .03, .035, .28, .04)
    turn(g, "Silver", mat(.5, -.15, z + .03), [(.32, 0), (.34, .02), (.3, .05)], 20)                                                                    # 손거울
    rod(g, "Bronze", (.8, -.1, z + .04), (1.25, 0, z + .04), .045, seg=8)

    def boat(g):
        R.prism(g["WoodLight"], [(-.7, .3), (-.5, 0), (.5, 0), (.8, .34)], -.18, .18)
        rod(g, "Wood", (0, 0, .2), (0, 0, 1.3), .03, seg=6)
        R.prism(g["Linen"], [(.05, .45), (.62, .5), (.05, 1.2)], -.015, .015)
        R.prism(g["Fabric"], [(-.05, .5), (-.45, .5), (-.05, 1.0)], -.015, .015)
    sub(g, 1.0, .85, z, .3, boat)
    basket(g, 2.3, .7, z, .62, .45, ("FabricGold", "Fabric", "FabricBlue"))
    for i, (x, y) in enumerate(((1.8, -.5), (2.2, -.8), (1.75, -1.05))):
        flask(g, x, y, z, ("GlassGreen", "Porphyry", "AmberPale")[i], .95)
    coil(g, 3.0, -.7, z, .42, .05, 3, "Leather", False)
    oil(g, 3.1, .2, z, .5, .9, False)
    candle(g, 1.35, -.4, z, .5)
    for x, y, r in ((-1.75, -1.35, 0), (.5, -1.3, .1), (2.6, -1.35, -.1), (-1.6, 1.38, PI), (1.7, 1.4, PI)):
        tag(g, x, y, z, r, .36)
    crate(g, -1.5, -.2, 0, 2.0, 1.6, 1.3, .06)


@ware("Grain_Barrels", 6.6, 2.4, 2.7, 0)
def grain_barrels(g):
    """뚜껑 연 통 셋(낟알·콩·소금)과 자루, 됫박. 폭 6.6"""
    for i, (x, y, m, r) in enumerate(((-2.2, .1, "Bread", 1.0), (0, -.1, "Porphyry", .95), (2.1, .15, "Linen", 1.0))):
        lathe(g, "Wood" if i != 1 else "WoodLight", x, y, 0, [(.82 * r, 0), (.97 * r, .5), (1.0 * r, 1.25), (.94 * r, 2.0), (.86 * r, 2.4), (.76 * r, 2.4), (.8 * r, 2.05)], 20)
        for h, q in ((.18, .9), (.75, 1.0), (1.6, .985), (2.15, .92)):
            lathe(g, "Iron", x, y, h, [(q * r - .02, 0), (q * r + .03, .01), (q * r + .03, .13), (q * r - .02, .14)], 20)
        for k in range(10):
            a = 2 * PI * k / 10
            rope(g, "WoodDark", [(x + q * r * 1.004 * math.cos(a), y + q * r * 1.004 * math.sin(a), h) for q, h in ((.82, .02), (.97, .5), (1.0, 1.25), (.94, 2.0), (.86, 2.38))], .012, 4)
        lathe(g, m, x, y, 1.95, [(.8 * r, 0), (.78 * r, .12), (.4 * r, .3), (.04, .38)], 18)
        tag(g, x - .1, y - .84 * r, 2.4, 0, .5)
    lathe(g, "Copper", -2.0, -.1, 2.24, [(.16, 0), (.26, .06), (.28, .34), (.23, .34)], 14)                                                                      # 됫박
    rod(g, "Copper", (-1.75, -.1, 2.46), (-1.25, -.25, 2.7), .045, seg=6)
    rod(g, "WoodLight", (.1, 0, 2.2), (.55, -.35, 3.0), .06, seg=8)
    turn(g, "WoodLight", mat(2.95, -1.0, .92, 1.35, 0, .4), [(.86, 0), (.86, .12)], 20)                                                                        # 통에 기댄 뚜껑
    sack(g, 1.05, .85, 0, .62, "Straw", "Bread", .1)
    sack(g, -1.1, .9, 0, .7, "Linen")
    for k, (x, y) in enumerate(((-1.5, -1.0), (-1.3, -1.15), (-1.62, -1.2), (.5, -1.1), (.3, -1.2))):
        ball(g, "Bread" if k < 3 else "Porphyry", x, y, .03, .045, seg=6)


@ware("Tool_Barrel", 2.0, 2.0, 3.0, 0)
def tool_barrel(g):
    """자루 연장 꽂은 통: 삽·갈퀴·빗자루·지팡이"""
    lathe(g, "WoodLight", 0, 0, 0, [(.74, 0), (.88, .5), (.9, 1.2), (.8, 2.0), (.72, 2.0), (.74, 1.7)], 18)
    for h, q in ((.2, .82), (1.0, .905), (1.7, .85)):
        lathe(g, "Iron", 0, 0, h, [(q - .02, 0), (q + .025, .01), (q + .025, .12), (q - .02, .13)], 18)
    lathe(g, "Soot", 0, 0, 1.6, [(.74, 0), (.74, .05)], 14)
    for i, (a, t, h) in enumerate(((.3, .5, 5.0), (1.5, .55, 4.6), (2.7, .45, 5.4), (3.9, .5, 4.4), (5.1, .5, 5.0))):
        b = (.3 * math.cos(a + 2.6), .3 * math.sin(a + 2.6), 1.0)
        e = (.62 * math.cos(a) * (1 + t * .5), .62 * math.sin(a) * (1 + t * .5), h)
        rod(g, "WoodLight" if i % 2 else "Wood", b, e, .06, seg=8)
        M = mat(*e)
        if i == 0:
            bx(g, "Iron", e[0], e[1], h - .1, .7, .1, .95, .04, rz=a, rx=-.15)
        elif i == 1:
            bx(g, "Iron", e[0], e[1], h, 1.1, .1, .1, .02, rz=a)
            for q in range(6):
                rod(g, "Iron", (e[0] + (q - 2.5) * .2 * math.cos(a), e[1] + (q - 2.5) * .2 * math.sin(a), h), (e[0] + (q - 2.5) * .2 * math.cos(a) + .12, e[1] + (q - 2.5) * .2 * math.sin(a), h + .35), .03, .015, 5)
        elif i == 2:
            turn(g, "Straw", M, [(.08, -.1), (.2, .1), (.36, .8), (.3, .9)], 12)
            torus(g, "Leather", M @ mat(0, 0, .15), .23, .025, 12, 5)
        elif i == 3:
            ball(g, "Bronze", *e, .14, seg=10)
        else:
            torus(g, "Wood", M @ mat(.16, 0, 0, PI / 2), .17, .06, 10, 6, 0, PI)


@ware("Ladder_Wall")
def ladder_wall(g):
    """선반 앞에 기댄 사다리(등 = y 0). 폭 1.8 높이 9.4"""
    for s in (-1, 1):
        rod(g, "Wood", (s * .8, -1.9, 0), (s * .7, -.15, 9.2), .1, seg=8)
    for i in range(8):
        f = (i + .7) / 8.4
        rod(g, "WoodLight", (-.8 + .1 * f, -1.9 + 1.75 * f, 9.2 * f), (.8 - .1 * f, -1.9 + 1.75 * f, 9.2 * f), .075, seg=8)
        for s in (-1, 1):
            torus(g, "Straw", mat(s * (.8 - .1 * f), -1.9 + 1.75 * f, 9.2 * f, .2), .115, .02, 8, 4)


# ---------------------------------------------------------------- 나루집
@ware("Cargo_Pile", 7.6, 4.6, 4.4, 0)
def cargo_pile(g):
    """부릴 짐 더미: 궤짝 다섯·천에 싼 짐·통, 그물 덮개, 꼬리표. 폭 7.6 깊이 4.6"""
    crate(g, -2.4, .9, 0, 2.7, 2.4, 2.3, .04, tag=True)
    crate(g, .5, 1.0, 0, 2.5, 2.2, 2.0, -.05)
    crate(g, -2.2, .9, 2.42, 2.2, 1.9, 1.7, .22, tag=True)
    crate(g, 2.7, -1.2, 0, 1.9, 1.8, 1.6, .16, tag=True)
    crate(g, -2.6, -1.4, 0, 2.0, 1.6, 1.3, -.1, lid=False)
    for k in range(9):
        a = k * 2.4
        g["Straw"].obox(-2.6 + .5 * math.cos(a), -1.4 + .35 * math.sin(a), 1.12 + .03 * k, .7, .05, .04, rz=a * 1.3, ry=.2)
    amphora(g, -2.9, -1.4, .5, .55)
    amphora(g, -2.2, -1.35, .5, .5, "Travertine")

    def bale(g, w, d, h, m):
        bx(g, m, 0, 0, 0, w, d, h, .3)
        bx(g, m, 0, 0, h * .22, w + .1, d + .1, h * .56, .3)
        for q in (-.25, .25):
            for a, b in (((q * w, -d / 2 - .07, .06), (q * w, -d / 2 - .07, h - .06)), ((q * w, d / 2 + .07, .06), (q * w, d / 2 + .07, h - .06)), ((q * w, -d / 2 - .05, h + .02), (q * w, d / 2 + .05, h + .02))):
                rod(g, "Straw", a, b, .055, seg=6)
        for y, z in ((-d / 2 - .08, h * .5), (d / 2 + .08, h * .5)):
            rod(g, "Straw", (-w / 2 + .1, y, z), (w / 2 - .1, y, z), .05, seg=6)
        ball(g, "Straw", -.25 * w, -d / 2 - .1, h * .5, .11, seg=8)
    sub(g, .1, -1.1, 0, .05, bale, 2.6, 1.7, 1.5, "Linen")
    sub(g, .3, -1.05, 1.52, -.12, bale, 2.0, 1.4, 1.0, "Fabric")
    sub(g, .6, 1.0, 2.12, .15, bale, 2.2, 1.7, 1.1, "Leather")
    M = mat(3.0, .3, .85, PI / 2, 0, .12)                                                                                                       # 눕힌 통
    turn(g, "Wood", M, [(.68, -1.4), (.82, -.8), (.86, -.3), (.82, .2), (.68, .7)], 18)
    for h, r in ((-1.3, .72), (-.75, .845), (.1, .845), (.55, .74)):
        turn(g, "Iron", M, [(r - .02, h), (r + .025, h), (r + .025, h + .12), (r - .02, h + .12)], 18)
    for x, y in ((-3.6, .1), (-2.9, .1), (-2.2, .1), (-1.5, .1), (-.8, .1)):                                                                         # 더미 앞으로 늘어진 그물
        rope(g, "Straw", [(x + .4, .9, 4.2), (x + .1, -.15, 4.1), (x, -.38, 3.2), (x + .05, -.46, 2.5), (x, -.42, 1.7)], .035, 5)
    for z, y in ((3.9, -.24), (3.4, -.36), (2.9, -.43), (2.4, -.46), (1.95, -.44)):
        rope(g, "Straw", sag((-3.65, y, z), (-.75, y, z), .05, 6), .035, 5)
    for x in (-3.6, -2.2, -.8):
        turn(g, "PlasterRed", mat(x, -.46, 1.6), [(.08, -.2), (.17, -.08), (.17, .08), (.08, .2)], 10)
    coil(g, 3.0, 1.75, 0, .7, .1, 4)


@ware("Beam_Scale", 5.4, 2.4, 6.0, 0)
def beam_scale(g):
    """짐 다는 큰 저울: 나무 틀, 쇠 들보, 사슬 접시 둘(한쪽 궤짝·한쪽 추), 추 줄. 폭 5.4 높이 7"""
    for s in (-1, 1):
        for y in (-.9, .9):
            rod(g, "Wood", (s * .3, y, 0), (s * .12, y * .12, 6.7), .16, .13, 8)
    bx(g, "Wood", 0, 0, 0, 1.4, 2.4, .3, .05)
    bx(g, "Wood", 0, 0, 3.0, .7, 1.1, .2, .04)
    bx(g, "Iron", 0, 0, 6.6, .7, .7, .3, .05)
    disc(g, "Bronze", 0, -.42, 6.15, .3, .14, 18)
    rod(g, "Iron", (-2.45, 0, 5.9), (0, 0, 6.15), .11, .15, 8)
    rod(g, "Iron", (0, 0, 6.15), (2.45, 0, 6.4), .15, .11, 8)
    rod(g, "Bronze", (0, -.45, 6.1), (-.1, -.45, 5.1), .035, .01, 6)
    for s, h in ((-1, 5.9), (1, 6.4)):
        x, z = s * 2.4, h - 4.6
        torus(g, "Iron", mat(x, 0, h - .1, PI / 2), .14, .035, 12, 5)
        for a, b in ((-.75, -.75), (.75, -.75), (.75, .75), (-.75, .75)):
            n = 14
            for k in range(n):
                f0, f1 = k / n, (k + .8) / n
                rod(g, "Iron", (x + a * f0, b * f0, h - .24 - (4.2) * f0), (x + a * f1, b * f1, h - .24 - 4.2 * f1), .035 if k % 2 else .022, seg=5)
        bx(g, "WoodLight", x, 0, z, 1.9, 1.9, .16, .04)
        for q in (-1, 1):
            bx(g, "Iron", x, q * .92, z - .02, 1.96, .1, .2, .02)
            bx(g, "Iron", x + q * .92, 0, z - .02, .1, 1.96, .2, .02)
    crate(g, -2.4, 0, 1.46, 1.4, 1.3, 1.1, .1, tag=True)
    for x, y, r, h in ((2.1, -.2, .36, .6), (2.75, .3, .28, .46), (2.7, -.45, .22, .36)):                                                             # 추
        lathe(g, "Iron", x, y, 1.96, [(r, 0), (r * 1.05, .04), (r * .85, h), (r * .3, h * 1.1), (r * .3, h * 1.25)], 14)
        torus(g, "Iron", mat(x, y, 1.96 + h * 1.35, PI / 2), r * .35, .035, 10, 5)
    for i, r in enumerate((.34, .28, .22, .17)):
        lathe(g, "Bronze", 1.0 + i * .7, -1.55, 0, [(r, 0), (r * 1.05, .04), (r * .85, r * 1.7), (r * .3, r * 1.9), (r * .3, r * 2.2)], 14)


@ware("Oar_Rack")
def oar_rack(g):
    """노 걸이(등 = y 0): 노 다섯·갈고리 장대·널린 그물과 뜸. 폭 8 높이 9.4"""
    for z in (1.0, 6.2):
        bx(g, "Wood", 0, -.2, z, 7.8, .3, .34, .05)
        for x in (-3.6, -.4, 3.6):
            nail(g, "Iron", x, -.37, z + .17, .07)
    for i, (x, h, t) in enumerate(((-3.4, 8.8, .03), (-2.6, 9.1, -.02), (-1.8, 8.6, .04), (-1.0, 9.0, .01), (-.2, 7.9, -.05))):
        def oar(g):
            rod(g, "WoodLight", (0, 0, 0), (0, 0, h - 2.3), .09, seg=8)
            R.prism(g["WoodLight" if i % 2 else "Wood"], [(-.1, h - 2.5), (.1, h - 2.5), (.3, h - 1.7), (.32, h - .3), (.2, h), (-.2, h), (-.32, h - .3), (-.3, h - 1.7)], -.045, .045)
            rod(g, "WoodLight", (0, 0, h - 2.4), (0, 0, h - .4), .07, .04, 6)
            g[("PlasterRed", "FabricBlue")[i % 2]].box(0, 0, h - .75, .66, .1, .22)
            lathe(g, "Leather", 0, 0, 1.6, [(.1, 0), (.13, .03), (.13, .5), (.1, .53)], 10)
            rod(g, "Wood", (-.02, 0, -.02), (.02, 0, .35), .12, .1, 8)
        sub(g, x, -.55, 0, 0, oar, ry=t, rx=-.02)
        for s in (-1, 1):
            rod(g, "Wood", (x + s * .22, -.3, 6.38), (x + s * .22, -.8, 6.46), .05, seg=6)
    rod(g, "WoodLight", (.6, -.55, 0), (.75, -.45, 7.6), .08, seg=8)
    rope(g, "Iron", [(.75, -.45, 7.5), (.77, -.45, 8.5)], .06)
    torus(g, "Iron", mat(1.0, -.45, 7.9, PI / 2), .24, .05, 10, 5, PI * .5, PI * 1.6)
    for i in range(9):                                                                                                                                       # 그물
        u = i / 8
        rope(g, "Straw", [(1.4 + 2.2 * u, -.42, 6.3), (1.45 + 2.0 * u, -.62 - .1 * (i % 2), 4.9), (1.6 + 1.7 * u, -.68, 3.4), (1.75 + 1.5 * u, -.55 - .1 * (i % 2), 2.1)], .028, 5)
    for k in range(9):
        z = 6.0 - k * .46
        w = 2.2 - .7 * k / 8
        rope(g, "Straw", sag((1.42 + .04 * k, -.5 - .02 * k, z), (1.42 + .04 * k + w, -.5 - .02 * k, z), .12, 6), .026, 5)
    for x, z, m in ((1.75, 2.0, "PlasterRed"), (2.35, 1.8, "Linen"), (2.95, 1.85, "PlasterRed"), (3.3, 2.15, "Linen")):
        turn(g, m, mat(x, -.6, z), [(.1, -.24), (.22, -.1), (.22, .1), (.1, .24)], 12)
    torus(g, "Straw", mat(3.0, -.42, 7.3, PI / 2), .5, .09, 20, 6)
    torus(g, "Straw", mat(3.05, -.5, 7.25, PI / 2 + .1), .46, .08, 20, 6)
    rod(g, "Iron", (3.0, -.05, 7.75), (3.0, -.55, 7.85), .05, seg=6)


@ware("Chart_Table", 6.4, 3.0, 3.0, 0)
def chart_table(g):
    """뱃길 책상: 펼친 바다 지도, 컴퍼스, 눌러 둔 돌, 손등, 두루마리 통, 의자"""
    for i in range(3):
        bx(g, "WoodLight" if i % 2 else "Wood", 0, -.97 + .97 * i, 2.75, 6.4, .94, .24, .04)
    for x in (-2.7, 2.7):
        for s in (-1, 1):
            rod(g, "Wood", (x, s * 1.2, 0), (x, -s * .8, 2.75), .15, seg=8)
    rod(g, "Wood", (-2.7, 0, 1.45), (2.7, 0, 1.45), .1, seg=8)
    z = 2.99
    sheet(g, "Parchment", lambda u, v: (-.6 + (u - .5) * 3.4, -.1 + (v - .5) * 2.1, z + .03 + .35 * max(0, u - .9) * 10 * (u - .9) * 3 + .02 * math.sin(v * 5)), 20, 4, .02)
    for pts in (((-1.9, -.7), (-1.2, -.8), (-.9, -.3), (-1.2, .3), (-1.9, .2)), ((.0, .2), (.5, .1), (.6, .6), (.1, .7)), ((-.2, -.9), (.3, -.95), (.4, -.6), (-.1, -.55))):
        R.prism(g["Leather"], pts, z + .035, z + .05, axis="z")
    for k in range(6):
        g["Fabric"].obox(-.75 + .19 * k, -.2 + .07 * k, z + .052, .12, .03, .008, rz=.35)
    for a in (-.22, .22):                                                                                                                                  # 컴퍼스
        rod(g, "Bronze", (.35, -.35, z + .95), (.35 + a, -.45 + a * .4, z + .06), .035, .012, 6)
    ball(g, "Bronze", .35, -.35, z + .98, .07, seg=8)
    for x, y, s in ((-2.2, .8, .3), (.75, .78, .26), (-2.15, -.95, .24)):
        ball(g, "BasaltLight", x, y, z + s * .45, s, s * .6, 10)
    lantern(g, 2.4, .6, z, 1.0)
    book_flat(g, 1.9, -.6, z, 1.1, .85, .24, "FabricBlue", .2)
    book_flat(g, 1.94, -.58, z + .24, 1.0, .75, .2, "Leather", -.05)
    cup(g, 2.9, -.85, z)
    lathe(g, "Bronze", 1.2, .4, z, [(.16, 0), (.2, .1), (.18, .26), (.12, .28)], 12)
    rod(g, "Linen", (1.2, .4, z + .2), (1.5, .6, z + .95), .015, .05, 5)
    lathe(g, "Leather", -3.7, .3, 0, [(.5, 0), (.52, .1), (.5, 1.9), (.44, 1.9), (.44, 1.6)], 16)                                                             # 두루마리 통
    for h in (.2, 1.5):
        torus(g, "Bronze", mat(-3.7, .3, h), .52, .03, 16, 5)
    for i, (a, t) in enumerate(((0, .1), (1.3, .14), (2.6, .08), (3.9, .12), (5.2, .1))):
        rod(g, "Parchment", (-3.7 + .2 * math.cos(a), .3 + .2 * math.sin(a), .3), (-3.7 + (.2 + t) * math.cos(a), .3 + (.2 + t) * math.sin(a), 2.6 + .2 * (i % 3)), .11, seg=10)
    chair(g, -.4, 2.3, .15, 0, "FabricBlue")
    g["LampPt"].box(2.4, .6, 4.6, .3, .3, .3)


@ware("Anchor_Coil", 3.6, 3.0, 1.2, 0)
def anchor_coil(g):
    """닻과 굵은 밧줄 사리"""
    coil(g, -.4, .2, 0, 1.25, .16, 5, "Straw", False)
    rod(g, "Iron", (-1.3, -.9, .2), (1.1, .5, 1.35), .14, .11, 10)
    torus(g, "Iron", mat(1.3, .62, 1.45, PI / 2, 0, .5), .24, .055, 14, 6)
    rod(g, "Wood", (.7, 1.0, 1.2), (1.15, -.35, 1.2), .11, seg=8)
    for s in (-1, 1):
        rope(g, "Iron", [(-1.3, -.9, .2), (-1.25 + s * .45 * .5, -.9 - s * .75, .26), (-.95 + s * .3, -.75 - s * 1.0, .4)], .11, 8)
        bx(g, "Iron", -.9 + s * .32, -.72 - s * 1.05, .3, .34, .4, .12, .03, rz=.5)
    rope(g, "Straw", [(1.3, .62, 1.25), (.9, .5, 1.1), (.5, .3, 1.05)], .1, 6)


# ---------------------------------------------------------------- 쉼터
def bedroll(g, x, y, z, m="Fabric", rz=0.0, ln=2.0, r=.36):
    M = mat(x, y, z + r, 0, PI / 2, rz)
    turn(g, m, M @ mat(0, 0, -ln / 2), [(r * .92, 0), (r, .05), (r, ln - .05), (r * .92, ln)], 18)
    for s in (-1, 1):
        for q in (.75, .5, .25):
            torus(g, "Linen", M @ mat(0, 0, s * ln / 2), r * q, .03, 16, 4)
        torus(g, "Leather", M @ mat(0, 0, s * ln * .28), r + .015, .04, 16, 5)
        bx(g, "Bronze", x + math.cos(rz) * s * ln * .28, y + math.sin(rz) * s * ln * .28 - .02, z + 2 * r - .01, .14, .18, .05, .01, rz=rz)


@ware("Pack_Heap", 4.8, 2.6, 2.0, 0)
def pack_heap(g):
    """길손 짐: 등짐·이불말이·보따리·지팡이·물통·벗은 신. 폭 4.8"""
    bx(g, "Leather", -1.4, .3, 0, 1.7, 1.1, 1.9, .22, rz=.1)                                                                                                    # 등짐
    bx(g, "Leather", -1.45, -.3, .3, 1.1, .4, .8, .12, rz=.1)
    bx(g, "Leather", -1.38, -.2, 1.45, 1.76, .5, .5, .12, rz=.1)
    for q in (-.45, .45):
        bx(g, "Wood", -1.4 + q, -.36, .55, .16, .5, 1.3, .03, rz=.1)
        bx(g, "Bronze", -1.42 + q, -.64, .95, .22, .06, .2, .02, rz=.1)
    bedroll(g, -1.36, .3, 1.88, "FabricBlue", .1)
    bedroll(g, 1.2, .5, 0, "Fabric", -.15, 2.3, .42)
    bedroll(g, 1.0, .55, .84, "FabricGold", .1, 1.9, .34)
    lathe(g, "Linen", .4, -.6, 0, [(.5, 0), (.68, .2), (.66, .6), (.3, .92), (.16, 1.0)], 14)                                                                    # 보따리: 매듭 귀
    for a in (.5, 2.0, 3.7, 5.2):
        g["Linen"].obox(.4 + .24 * math.cos(a), -.6 + .24 * math.sin(a), 1.08, .42, .16, .06, rz=a, ry=-.6)
    turn(g, "Leather", mat(1.7, -.55, .32, PI / 2 - .3, 0, .4), [(.3, -.12), (.36, 0), (.3, .12)], 16)                                                              # 물통
    rod(g, "Wood", (1.62, -.7, .62), (1.6, -.72, .82), .06, seg=8)
    for x, y, r in ((2.4, -.7, .3), (2.8, -.45, -.1)):
        boot(g, x, y, 0, r)
    rod(g, "WoodLight", (-2.35, -.5, 0), (-2.0, .9, 5.0), .065, .05, 8)
    torus(g, "WoodLight", mat(-1.95, .95, 5.05, PI / 2, 0, .4), .16, .05, 10, 5, -PI / 2, PI)
    bucket(g, -.35, .9, 0, .62, None)
    lantern(g, -.5, -.4, 0, .75, False)


@ware("Laundry", 9.2, .9, 7.0, 0)
def laundry(g):
    """빨래줄: 버팀목 둘 사이 줄에 옷·이불·수건, 아래 빨래 바구니. 폭 9"""
    for s in (-1, 1):
        rod(g, "Wood", (s * 4.4, 0, 0), (s * 4.4, 0, 7.4), .12, seg=8)
        for q in (-1, 1):
            rod(g, "Wood", (s * 4.4, q * .8, 0), (s * 4.4, 0, 2.0), .08, seg=6)
        ball(g, "Wood", s * 4.4, 0, 7.45, .17, seg=8)
        torus(g, "Straw", mat(s * 4.4, 0, 6.9), .14, .04, 12, 5)
    pts = sag((-4.4, 0, 6.9), (4.4, 0, 6.9), .28, 14)
    rope(g, "Straw", pts, .035)

    def z(x):
        f = (x + 4.4) / 8.8
        return 6.9 - 1.12 * f * (1 - f)
    for x, w, h, m, n, ph in ((-3.3, 1.7, 3.2, "Linen", 3, 0), (-1.35, 1.5, 2.2, "FabricBlue", 2, 1), (2.0, 2.1, 3.6, "Fabric", 4, 2), (3.55, .8, 1.7, "Linen", 1, .5)):
        for s in (-1, 1):
            drape(g, m, x, s * .06, z(x) + .03, w, h if s < 0 else h * .7, .08, n, 18, .04, ph)
        for q in (-.4, .4):
            bx(g, "WoodLight", x + q * w, 0, z(x + q * w) - .2, .09, .2, .42, .02)

    def shirt(g):
        drape(g, "Linen", 0, 0, 0, 1.3, 2.0, .07, 2, 14)
        for s in (-1, 1):
            g["Linen"].obox(s * .92, 0, -.62, .42, .1, 1.35, ry=-s * .32)
        for q in (-.35, .35):
            bx(g, "WoodLight", q, 0, -.12, .08, .16, .36, .02)
    sub(g, .35, 0, z(.35), 0, shirt)
    basket(g, -.2, .1, 0, .85, .7, ("Linen", "Fabric", "Linen"), False)
    drape(g, "FabricBlue", -.5, -.78, .82, .7, .5, .04, 1, 8)
    for x, y in ((-3.2, .1), (-3.0, -.2), (2.2, .1)):
        lathe(g, "BasaltLight", x, y, 0, [(.18, 0), (.17, .01)], 10)


@ware("Hearth_Seats", 2.8, 2.8, 1.6, 0)
def hearth_seats(g):
    """화롯가 자리: 낮은 상에 주전자와 잔, 둘레 방석 넷, 덮던 담요"""
    lathe(g, "WoodLight", 0, 0, 1.0, [(1.3, 0), (1.38, .05), (1.38, .18), (1.3, .22)], 22)
    for k in range(4):
        a = PI / 4 + k * PI / 2
        lathe(g, "Wood", .9 * math.cos(a), .9 * math.sin(a), 0, [(.14, 0), (.18, .3), (.12, .6), (.17, 1.0)], 10)
    lathe(g, "Soot", 0, 0, 1.22, [(.42, 0), (.42, .05)], 16)
    lathe(g, "Copper", 0, 0, 1.27, [(.34, 0), (.46, .12), (.44, .42), (.24, .62), (.26, .68), (.08, .76), (.08, .86)], 18)
    rod(g, "Copper", (.38, 0, 1.5), (.78, 0, 1.85), .08, .05, 8)
    torus(g, "Iron", mat(0, 0, 1.85, PI / 2), .42, .035, 16, 5, 0, PI)
    for x, y in ((.8, -.6), (-.85, -.4), (-.2, .95)):
        lathe(g, "Terracotta", x, y, 1.22, [(.13, 0), (.2, .1), (.22, .28), (.18, .28), (.14, .12)], 14)
    plate(g, -.7, .45, 1.22, .34)
    loaf(g, -.7, .45, 1.3, .24)
    for a, m, r in ((.2, "Fabric", .1), (1.8, "FabricGold", -.2), (3.3, "FabricBlue", .15), (4.9, "Fabric", .3)):
        x, y = 2.35 * math.cos(a), 2.35 * math.sin(a)
        bx(g, m, x, y, 0, 1.6, 1.6, .5, .22, rz=a + r)
        c, s = math.cos(a + r), math.sin(a + r)
        for p, q in ((-.8, -.8), (.8, -.8), (.8, .8), (-.8, .8)):
            ball(g, "FabricGold", x + c * p * .97 - s * q * .97, y + s * p * .97 + c * q * .97, .24, .07, seg=8)
        lathe(g, "Linen", x, y, .47, [(.1, 0), (.06, .05)], 8)
    sheet(g, "Linen", lambda u, v: (2.0 + 1.7 * u, .9 + 1.5 * v + .2 * u, .1 + .42 * math.exp(-((u - .3) ** 2 + (v - .1) ** 2) * 8) + .07 * math.sin(u * 9 + v * 4)), 14, 8, .05)


@ware("Foot_Tub", 3.4, 2.8, 1.6, 0)
def foot_tub(g):
    """발 담그는 나무통: 김 오르는 물, 걸친 수건, 국자, 걸상"""
    lathe(g, "WoodLight", 0, 0, 0, [(1.2, 0), (1.36, 1.3), (1.24, 1.3), (1.2, 1.0)], 22)
    for h, r in ((.14, 1.215), (.95, 1.325)):
        lathe(g, "Bronze", 0, 0, h, [(r - .02, 0), (r + .03, .01), (r + .045, .15), (r, .16)], 22)
    for k in range(12):
        a = 2 * PI * k / 12
        rod(g, "WoodDark", (1.205 * math.cos(a), 1.205 * math.sin(a), .02), (1.362 * math.cos(a), 1.362 * math.sin(a), 1.28), .013, seg=4)
    lathe(g, "HotWater", 0, 0, .95, [(1.19, 0), (1.2, .1)], 20)
    for x, y in ((.4, .3), (-.5, .1), (.1, -.6), (.6, -.3)):
        g["Porphyry"].obox(x, y, 1.06, .14, .1, .015, rz=x * 9)
    drape(g, "Linen", -.5, -1.4, 1.36, .9, .95, .05, 2, 12)
    lathe(g, "WoodLight", .9, .5, 1.34, [(.2, 0), (.24, .04), (.22, .24), (.17, .24)], 14)
    rod(g, "WoodLight", (1.05, .6, 1.5), (1.8, 1.0, 1.62), .045, seg=6)
    stool(g, 0, 2.3)
    bucket(g, 1.95, -.6, 0, .85)
    fold(g, 0, 2.3, 1.76, .9, .8, [(.16, "Linen"), (.16, "FabricBlue"), (.14, "Linen")], .1)
    lathe(g, "BasaltLight", -1.5, -1.3, 0, [(.5, 0), (.48, .012)], 14)
    g["Vent"].box(0, 0, 1.5, .4, .4, .4)


# ---------------------------------------------------------------- 금고
@ware("Coin_Table", 6.0, 3.0, 3.1, 0)
def coin_table(g):
    """돈 세는 상: 천 깐 상, 저울, 줄 세운 금화, 셈판, 장부, 도장. 의자 둘. 폭 6"""
    bx(g, "Wood", 0, 0, 2.7, 6.0, 3.0, .28, .06)
    for x in (-2.6, 2.6):
        for y in (-1.15, 1.15):
            lathe(g, "Wood", x, y, 0, [(.22, 0), (.3, .2), (.16, .5), (.26, 1.3), (.16, 2.2), (.28, 2.7)], 14)
        bx(g, "Wood", x, 0, .5, .16, 2.0, .2, .03)
    bx(g, "Verdigris", 0, 0, 2.97, 5.4, 2.4, .03, .01)
    for s in (-1, 1):
        bx(g, "FabricGold", 0, s * 1.16, 2.975, 5.4, .08, .035, .005)
        bx(g, "FabricGold", s * 2.66, 0, 2.975, .08, 2.4, .035, .005)
        bx(g, "Wood", s * 1.4, -1.5, 2.25, 1.7, .1, .44, .03)
        ball(g, "Bronze", s * 1.4, -1.58, 2.46, .08, seg=8)
    z = 3.0
    scales(g, .2, .35, z, 1.0, .1)
    for i, n in enumerate((8, 11, 9, 6, 12, 10, 4, 7, 9)):
        coins(g, -2.2 + (i % 3) * .36, -.75 + (i // 3) * .38, z, n, "Silver" if i // 3 == 2 else "Gold")
    for x, y in ((-1.0, -.8), (-.8, -.6), (-1.05, -.45), (-.7, -.85), (-.55, -.4)):
        coins(g, x, y, z, 1)
    for s in (-1, 1):                                                                                                                                          # 셈판
        bx(g, "Wood", 1.6, -.6 + s * .42, z, 1.5, .08, .14, .02)
        bx(g, "Wood", 1.6 + s * .74, -.6, z, .08, .9, .14, .02)
    for i in range(6):
        x = 1.05 + i * .22
        rod(g, "Iron", (x, -1.0, z + .1), (x, -.2, z + .1), .014, seg=4)
        for k in range(5):
            ball(g, "Fabric" if k < 2 else "Linen", x, -.95 + .11 * k + (.22 if k >= (i * 2) % 5 else 0), z + .1, .06, seg=6)
    book_flat(g, 1.9, .65, z, 1.3, .95, .1, "Leather", -.08)
    for s in (-1, 1):
        bx(g, "Parchment", 1.9 + s * .31, .65 - s * .025, z + .1, .58, .85, .05, .015, rz=-.08)
        for k in range(5):
            g["Soot"].obox(1.9 + s * .31, .95 - .14 * k, z + .155, .42 - .1 * (k % 2), .025, .006, rz=-.08)
    lathe(g, "Wood", 2.7, -.3, z, [(.12, 0), (.12, .1), (.05, .14), (.09, .4)], 12)
    ball(g, "Fabric", 2.75, .1, z + .03, .1, .04, 10)
    lathe(g, "Leather", -2.5, .85, z, [(.3, 0), (.44, .18), (.34, .5), (.13, .7), (.22, .86)], 14)
    torus(g, "FabricGold", mat(-2.5, .85, z + .68), .14, .03, 12, 5)
    candle(g, -.8, .85, z, .55)
    chair(g, -.6, 2.4, .1, 0, "Fabric")
    chair(g, 1.7, -2.5, PI - .2, 0, "Leather")


@ware("Books_Desk")
def books_desk(g):
    """계산대 위 살림: 펼친 장부·금화·도장·촛대·저울(바닥 z 0 = 판 윗면). 폭 5"""
    book_flat(g, -1.2, 0, 0, 1.3, .95, .1, "Leather", .08)
    for s in (-1, 1):
        bx(g, "Parchment", -1.2 + s * .31, s * .025, .1, .58, .85, .05, .015, rz=.08)
        for k in range(5):
            g["Soot"].obox(-1.2 + s * .31, .3 - .14 * k, .155, .42 - .1 * (k % 2), .025, .006, rz=.08)
    lathe(g, "Bronze", -.2, .3, 0, [(.16, 0), (.2, .1), (.18, .26), (.12, .28)], 12)
    rod(g, "Linen", (-.2, .3, .2), (.1, .45, .95), .015, .05, 5)
    scales(g, 1.3, .1, 0, .8, .1)
    for i, n in enumerate((6, 9, 4, 7)):
        coins(g, .3 + .36 * (i % 2), -.5 + .36 * (i // 2), 0, n, "Silver" if i == 2 else "Gold")
    candle(g, -2.3, .1, 0, .5)
    lathe(g, "Wood", 2.3, -.2, 0, [(.12, 0), (.12, .1), (.05, .14), (.09, .4)], 12)
    ball(g, "Fabric", 2.3, .3, .03, .1, .04, 10)


@ware("Rope_Posts", 8.4, .7, 3.2, 0)
def rope_posts(g):
    """줄 세우는 청동 말뚝 넷과 붉은 줄. 폭 8.4"""
    xs = (-3.9, -1.3, 1.3, 3.9)
    for x in xs:
        lathe(g, "Bronze", x, 0, 0, [(.42, 0), (.42, .08), (.2, .2), (.1, .34), (.09, 2.7), (.15, 2.76), (.15, 2.95), (.08, 3.0), (.16, 3.12), (.14, 3.3), (.03, 3.38)], 18)
        torus(g, "Bronze", mat(x, 0, 2.86), .17, .03, 14, 5)
    for a, b in zip(xs, xs[1:]):
        pts = sag((a + .17, 0, 2.84), (b - .17, 0, 2.84), .55, 12)
        rope(g, "Fabric", pts, .1, 10)
        for p in pts[1:-1]:
            ball(g, "Fabric", *p, .1, seg=10)
        for p in (pts[0], pts[-1]):
            ball(g, "Bronze", *p, .13, seg=10)


@ware("Wait_Bench", 6.0, 1.7, 1.9, 0)
def wait_bench(g):
    """기다리는 돌 의자: 사자발 받침, 방석, 두고 간 장부"""
    bx(g, "Marble", 0, 0, 1.4, 6.0, 1.7, .32, .08)
    for x in (-2.2, 2.2):
        bx(g, "MarbleDark", x, 0, .2, .5, 1.3, 1.2, .1)
        bx(g, "MarbleDark", x, 0, 0, .76, 1.6, .24, .08)
        for s in (-1, 1):
            torus(g, "MarbleDark", mat(x, s * .66, 1.05, 0, PI / 2), .24, .1, 14, 6)
    for x, m in ((-1.6, "Fabric"), (.8, "Fabric")):
        bx(g, m, x, 0, 1.72, 2.2, 1.5, .3, .13, rz=.02)
        for p in (-1.05, 1.05):
            for q in (-.7, .7):
                ball(g, "FabricGold", x + p, q, 1.84, .09, seg=8)
    book_flat(g, 2.4, .1, 1.72, .9, .7, .2, "Leather", .4)


# ---------------------------------------------------------------- 빵집·하숙집
@ware("Dough_Table", 7.0, 3.0, 3.0, 0)
def dough_table(g):
    """반죽 상: 뿌린 밀가루, 민 반죽과 밀대, 둥글린 빵 여덟, 큰 그릇, 틀, 저울추. 폭 7"""
    for i in range(3):
        bx(g, "WoodLight", 0, -.97 + .97 * i, 2.7, 7.0, .95, .32, .04)
    for x in (-3.0, 3.0):
        for y in (-1.1, 1.1):
            bx(g, "Wood", x, y, 0, .42, .42, 2.7, .05)
    bx(g, "Wood", 0, 0, .6, 6.0, 2.2, .16, .03)
    sack(g, -2.0, 0, .76, .72, "Linen")
    basket(g, -.2, 0, .76, .8, .6, ("Bread", "Bread"), False)
    lathe(g, "Copper", 1.7, 0, .76, [(.4, 0), (.75, .4), (.8, .8), (.72, .8), (.66, .4)], 20)
    z = 3.02
    for x, y, r in ((-1.6, -.3, 1.15), (-.4, .4, .7), (1.5, -.5, .9), (-2.8, .6, .5)):
        lathe(g, "Linen", x, y, z, [(r, 0), (r * .96, .008)], 14)
    sheet(g, "Linen", lambda u, v: (-1.7 + 1.9 * (u - .5) * (1 - .25 * abs(v - .5)), -.35 + 1.5 * (v - .5) * (1 - .3 * (u - .5) ** 2 * 4), z + .07 + .03 * math.sin(u * 11) * math.cos(v * 7)), 12, 8, .1)                  # 민 반죽
    turn(g, "WoodLight", mat(-1.1, -.3, z + .3, 0, PI / 2, 1.2) @ mat(0, 0, -.95), [(.06, 0), (.08, .06), (.06, .3), (.17, .34), (.17, 1.56), (.06, 1.6), (.08, 1.84), (.06, 1.9)], 14)
    for i, (x, y) in enumerate(((.35, -1.0), (.95, -1.05), (1.55, -.95), (2.1, -1.05), (.6, -.45), (1.2, -.5), (1.85, -.4), (2.45, -.5))):
        lathe(g, "Linen", x, y, z, [(.24, 0), (.27, .08), (.2, .22), (.06, .27)], 14)
        if i in (0, 1, 4):
            g["Straw"].obox(x, y, z + .27, .3, .025, .02, rz=.7)
            g["Straw"].obox(x, y, z + .27, .3, .025, .02, rz=-.8)
    lathe(g, "Terracotta", .4, .75, z, [(.4, 0), (.72, .35), (.8, .7), (.72, .7), (.6, .4)], 22)
    lathe(g, "Linen", .4, .75, z + .45, [(.66, 0), (.6, .16), (.3, .3), (.05, .33)], 18)
    rod(g, "Wood", (.5, .7, z + .6), (1.1, .4, z + 1.3), .05, .07, 8)
    for x, y in ((2.2, .4), (2.8, .7)):
        bx(g, "Iron", x, y, z, .5, .95, .3, .06, rz=.15)
        bx(g, "Bread", x, y, z + .2, .4, .82, .24, .1, rz=.15)
    jar(g, -2.9, .9, z, .6, "Travertine")
    knife(g, 3.0, -.6, z, 1.4, .8)
    lathe(g, "Straw", -3.0, -.8, z, [(.42, 0), (.45, .04), (.45, .2), (.4, .2)], 18)                                                                                  # 체


@ware("Flour_Bins", 5.6, 2.4, 2.6, 0)
def flour_bins(g):
    """밀가루 통과 자루: 뚜껑 젖힌 함, 됫박, 벌어진 자루 둘, 바닥에 흘린 가루. 폭 5.6"""
    bx(g, "Wood", -1.3, .1, .2, 2.7, 1.9, 1.9, .04)
    for i in range(4):
        bx(g, "WoodLight" if i % 2 else "Wood", -2.31 + i * .675, -.87, .22, .64, .1, 1.86, .02)
        nail(g, "Iron", -2.31 + i * .675, -.94, .5, .05)
        nail(g, "Iron", -2.31 + i * .675, -.94, 1.8, .05)
    bx(g, "Wood", -1.3, .1, 0, 2.9, 2.1, .24, .04)
    bx(g, "Linen", -1.3, .1, 2.05, 2.4, 1.6, .12, .05)
    ball(g, "Linen", -1.6, .2, 2.12, .7, .24, 14)
    bx(g, "WoodLight", -1.3, 1.12, 2.1, 2.8, .14, 1.7, .03, rx=-.16)
    for q in (-.9, .9):
        bx(g, "Iron", -1.3 + q, 1.02, 2.0, .2, .16, 1.2, .02, rx=-.16)
    lathe(g, "WoodLight", -.8, -.2, 2.2, [(.16, 0), (.24, .05), (.26, .36), (.21, .36)], 14)
    rod(g, "WoodLight", (-.6, -.25, 2.4), (-.05, -.5, 2.62), .05, seg=6)
    sack(g, 1.0, .2, 0, 1.0, "Linen", "Linen")
    sack(g, 2.2, -.1, 0, .9, "Straw", "Bread")
    sack(g, 1.9, .9, 0, .85, "Linen", None, -.1)
    for x, y, r in ((.2, -1.0, .6), (1.0, -1.15, .4), (-.6, -1.25, .3)):
        lathe(g, "Linen", x, y, 0, [(r, 0), (r * .9, .012)], 12)


@ware("Bread_Rack", 5.6, 2.0, 7.6, -1.0)
def bread_rack(g):
    """빵 식히는 선반(등 = y 0): 비스듬한 널 넷, 빵 다섯 가지, 빈 자리. 폭 5.6"""
    for x in (-2.7, 2.7):
        bx(g, "Wood", x, -.14, 0, .24, .24, 7.6, .04)
        g["Wood"].obox(x, -1.0, 3.2, .22, .22, 6.4, rx=-.22)
        for z in (1.2, 2.9, 4.6, 6.2):
            bx(g, "Wood", x, -.85 + .06 * z, z - .1, .16, 1.5 - .1 * z, .16, .02)
    kinds = (("bun", "long", "bun"), ("round", "round", "ring"), ("long", "long", None), ("ring", "bun", "round"))
    for j, z in enumerate((1.2, 2.9, 4.6, 6.2)):
        d = 1.75 - .14 * j

        def tray(g):
            for k in range(4):
                bx(g, "WoodLight" if k % 2 else "Wood", 0, -d + (k + .5) * d / 4, 0, 5.3, d / 4 - .07, .1, .02)
            bx(g, "Wood", 0, -d - .03, 0, 5.3, .1, .28, .02)
            for i, n in enumerate(kinds[j]):
                x = -1.75 + i * 1.75
                if n == "bun":
                    for a in range(3):
                        for b in range(2):
                            if (j, a, b) != (0, 2, 0):
                                loaf(g, x - .55 + .55 * a, -d * .72 + b * d * .42, .1, .25)
                elif n == "round":
                    loaf(g, x - .1 + .1 * i, -d * .5, .1, .6)
                elif n == "long":
                    for b in range(3):
                        q = -d * .8 + b * d * .3
                        bx(g, "Bread", x + .04 * (b - 1), q, .1, 1.5, .34, .28, .13, rz=.04 * (b - 1))
                        for c in (-.45, -.15, .15, .45):
                            g["Straw"].obox(x + c, q, .385, .2, .04, .02, rz=.9)
                elif n == "ring":
                    for b in (-.4, .42):
                        torus(g, "Bread", mat(x + b, -d * .5, .22, 0, 0, b), .28, .13, 14, 8)
        sub(g, 0, 0, z, 0, tray, rx=.12)
    drape(g, "Linen", 1.8, -1.55, 4.55, 1.5, .8, .05, 3, 14)
    tag(g, -1.0, -1.98, 1.2)


@ware("Wash_Stand", 3.4, 1.8, 3.2, -.95)
def wash_stand(g):
    """씻는 자리(등 = y 0): 대야·물병·비누·수건걸이·청동 거울. 폭 3.4"""
    for x in (-1.45, 1.45):
        for y in (-1.6, -.25):
            lathe(g, "Wood", x, y, 0, [(.13, 0), (.17, .15), (.1, .4), (.15, 1.3), (.1, 2.2), (.17, 2.7)], 10)
    bx(g, "WoodLight", 0, -.93, 2.7, 3.4, 1.75, .18, .04)
    bx(g, "Wood", 0, -.93, .8, 2.9, 1.4, .12, .03)
    lathe(g, "Marble", -.3, -.95, 2.88, [(.35, 0), (.62, .16), (.78, .42), (.72, .42), (.6, .24)], 22)
    lathe(g, "HotWater", -.3, -.95, 3.1, [(.6, 0), (.62, .05)], 18)
    lathe(g, "Marble", 1.05, -.7, 2.88, [(.24, 0), (.4, .25), (.38, .6), (.18, .9), (.2, 1.1), (.27, 1.2), (.2, 1.18)], 18)
    torus(g, "Marble", mat(1.36, -.7, 3.6, PI / 2), .25, .04, 12, 5, -PI / 2, PI * .6)
    bx(g, "Linen", .7, -1.45, 2.88, .34, .24, .12, .05, rz=.3)
    rod(g, "Wood", (-1.75, -1.5, 2.5), (-1.75, -.3, 2.5), .05, seg=8)
    drape(g, "Linen", -1.76, -.9, 2.56, .9, 1.6, .04, 2, 12, rz=PI / 2)
    fold(g, -.6, -.9, .92, 1.1, .9, [(.2, "Linen"), (.2, "FabricBlue"), (.18, "Linen")], .05)
    bucket(g, .8, -.95, .92, .7, None)
    disc(g, "Bronze", 0, -.08, 5.4, .95, .12, 28)
    disc(g, "Silver", 0, -.13, 5.4, .8, .1, 28)
    for k in range(12):
        a = k * PI / 6
        nail(g, "Gold", .88 * math.cos(a), -.16, 5.4 + .88 * math.sin(a), .05)


@ware("Food_Hang")
def food_hang(g):
    """먹거리 걸이(천장 = z 0): 쇠 갈고리에 훈제 고기·소시지·양파. 폭 5"""
    rod(g, "Wood", (-2.6, 0, -.5), (2.6, 0, -.5), .1, seg=8)
    for x in (-2.3, 2.3):
        rope(g, "Leather", [(x, 0, 0), (x, 0, -.5)], .05)
    ham(g, -2.0, 0, -.55, 1.0)
    ham(g, .2, .04, -.55, .85)
    for x in (-1.1, 1.0):
        pts = [(x + .28 * math.cos(PI + PI * k / 8), -.05, -.7 - 1.4 * math.sin(PI * k / 8) ** .8) for k in range(9)]
        rope(g, "PlasterRed", pts, .1, 8)
        for p in pts:
            ball(g, "PlasterRed", *p, .115, seg=8)
        rod(g, "Straw", (x - .28, -.05, -.65), (x, 0, -.5), .025, seg=4)
        rod(g, "Straw", (x + .28, -.05, -.65), (x, 0, -.5), .025, seg=4)
    braid(g, -.45, 0, -.5, 7, "Linen", .14)
    braid(g, 1.9, 0, -.5, 7, "Terracotta", .17)


# ---------------------------------------------------------------- 있던 가구의 가까운 디테일
def ripple(g, ms, x0, x1, step, fn):
    """평평한 천 상자를 세로로 잘라 물결지게 민다(y 만). fn(x, z) → dy"""
    for m in ms:
        bm = g[m].bm
        x = x0
        while x < x1:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x, 0, 0), plane_no=(1, 0, 0))
            x += step
        for v in bm.verts:
            if x0 - .4 < v.co.x < x1 + .4:
                v.co.y += fn(v.co.x, v.co.z)


@more("Fireplace")
def _fireplace(g):
    """재 더미, 불구멍 위로 그을린 벽, 부지깽이와 삽, 불똥 튄 바닥돌, 벽돌 줄"""
    for s in (-1, 1):                                                                            # 벽돌 기둥의 줄눈
        for i in range(9):
            g["Ash"].box(s * 3.12, -2.505, .78 + i * .5, .7, .02, .04)
            g["Ash"].box(s * 2.0, -2.505, .78 + i * .5, .26, .02, .04)
            for k in ((-.18, .2) if i % 2 else (0,)):
                g["Ash"].box(s * 3.12 + k, -2.505, .55 + i * .5, .035, .02, .44)
    for i in range(13):                                                                          # 굴뚝 몸의 줄눈
        z = 6.3 + i * .5
        if 7.3 < z < 7.7 or 10.3 < z < 10.7:
            continue
        g["Ash"].box(0, -2.005, z, 5.2, .02, .04)
        for k in range(6):
            g["Ash"].box(-2.1 + k * .86 + (.4 if i % 2 else 0), -2.005, z + .25, .035, .02, .46)
    for i, (x, w, h, z) in enumerate(((-1.0, .9, .7, 5.0), (-.15, 1.2, .52, 5.0), (.9, 1.0, .62, 5.0), (.2, .7, .3, 5.2))):       # 그을음은 불구멍 위 이마까지
        bx(g, "Soot", x, -2.52 - .004 * i, z - .02, w, .03, min(h, .5), .01)
    for x, y, r, h in ((-.9, -2.0, .55, .09), (.4, -2.15, .7, .12), (1.2, -1.8, .4, .08)):
        lathe(g, "Ash", x, y, .4, [(r, 0), (r * .7, h * .7), (r * .2, h)], 12)
    for x, y, s in ((-1.7, -3.1, .16), (-.3, -3.3, .2), (.7, -3.05, .12), (1.8, -3.4, .18), (.2, -3.55, .1)):
        bx(g, "Soot", x, y, .4, s, s * .8, s * .6, .02, rz=x * 4)
    rod(g, "Iron", (-3.2, -2.75, .42), (-3.0, -2.72, 4.2), .05, seg=8)                                  # 부지깽이·삽
    torus(g, "Iron", mat(-3.0, -2.72, 4.32, PI / 2), .12, .03, 12, 5)
    rod(g, "Iron", (-2.72, -2.8, .9), (-2.6, -2.72, 4.0), .045, seg=8)
    ball(g, "Bronze", -2.6, -2.72, 4.06, .09, seg=10)
    bx(g, "Iron", -2.74, -2.82, .42, .5, .08, .6, .02, rx=.08)
    lathe(g, "Copper", 2.75, -3.1, .4, [(.3, 0), (.44, .1), (.42, .42), (.24, .6), (.25, .66), (.07, .74), (.07, .82)], 18)            # 옆에 내려놓은 주전자
    rod(g, "Copper", (2.4, -3.1, .62), (2.02, -3.1, .98), .075, .045, 8)
    torus(g, "Iron", mat(2.75, -3.1, .98, PI / 2), .4, .035, 16, 5, 0, PI)
    rope(g, "Straw", sag((-3.6, -3.34, 5.6), (3.6, -3.34, 5.6), .35, 12), .03, 5)                       # 선반 밑에 늘인 말린 풀 줄
    for i, x in enumerate((-2.8, -1.9, -.9, .1, 1.1, 2.0, 2.9)):
        bunch(g, x, -3.34, 5.58 - 1.4 * ((x + 3.6) / 7.2) * (1 - (x + 3.6) / 7.2), .62 + .1 * (i % 3), ("Herb", "Straw", "Herb")[i % 3], ("Porphyry", None, "FabricGold")[i % 3], i)


@more("Rug")
def _rug(g):
    """양탄자: 가장자리 무늬, 매듭 술, 닳은 자리"""
    for s in (-1, 1):
        for k in range(15):
            x = -4.2 + k * .6
            R.prism(g["FabricBlue" if k % 2 else "FabricGold"], [(x - .2, s * 2.55), (x, s * 2.75), (x + .2, s * 2.55), (x, s * 2.35)], .12, .15, axis="z")
        for k in range(9):
            y = -2.0 + k * .5
            R.prism(g["FabricBlue" if k % 2 else "FabricGold"], [(s * 4.05, y - .18), (s * 4.22, y), (s * 4.05, y + .18), (s * 3.88, y)], .12, .15, axis="z")
        for k in range(16):                                                                      # 술 사이사이 가는 실(끝이 제각각)
            g["Straw"].obox(s * (5.16 + .03 * (k % 3)), -3.0 + .4 * k, .03, .36, .05, .035, rz=.12 * (k % 3 - 1))
        g["FabricGold"].box(s * 4.98, 0, .085, .1, 6.9, .03)
    for x, y, w, d, r in ((-3.4, -1.6, 1.1, .5, .3), (3.1, 1.4, .9, .6, -.4), (.9, -1.9, .8, .35, .1)):
        g["PlasterRed"].obox(x, y, .158, w, d, .012, rz=r)
        for k in range(4):
            g["Linen"].obox(x - .3 + .2 * k, y, .168, .02, d * .8, .008, rz=r + .1 * k)


@more("Tapestry")
def _tapestry(g):
    """벽걸이 천: 세로 주름, 꿰어 단 고리, 매듭 술"""
    ripple(g, ("Fabric", "FabricGold", "PlasterRed"), -2.1, 2.11, .21, lambda x, z: -(.03 + .1 * max(0, 9 - z) / 7) * (1 + math.sin(x * 4.6 + z * .12)))
    for k in range(7):
        x = -1.8 + .6 * k
        torus(g, "FabricGold", mat(x, -.2, 9.0, 0, PI / 2), .17, .045, 12, 5)
        yy = -.2 - .1 * (1 + math.sin(x * 4.6 + .25))
        ball(g, "FabricGold", x, yy, 1.95, .08, seg=8)
        rod(g, "FabricGold", (x, yy, 1.92), (x, yy, 1.5), .04, .08, 7)


@more("Table_Long")
def _table_long(g):
    """식탁: 못, 칼자국과 잔 자국, 늘어진 상보 자락, 촛농, 칼과 숟가락"""
    for x in (-3.6, 3.6):
        for y in (-1.05, -.35, .35, 1.05):
            for q in (-.16, .16):
                nail(g, "Iron", x, y + q, 2.99, .045)
    for s in (-1, 1):
        drape(g, "Fabric", 0, s * 1.46, 3.03, 3.4, .75, .04, 5, 26)
        for k in range(12):
            rod(g, "FabricGold", (-1.6 + .29 * k, s * 1.48, 2.3), (-1.6 + .29 * k, s * 1.48, 2.1), .03, .05, 5)
    for x, y, ln, r in ((-3.2, .3, .7, .3), (-2.6, -.1, .5, -.5), (2.7, .3, .8, .2), (3.3, -.2, .4, .9), (-3.0, -.4, .3, 1.2)):
        g["WoodDark"].obox(x, y, 2.995, ln, .025, .01, rz=r)
    for x, y in ((-3.3, -.1), (2.4, -.2), (3.1, .7)):
        torus(g, "WoodDark", mat(x, y, 2.99), .19, .016, 18, 4)
    for x, y, r in ((-2.35, -.95, .2), (1.65, -.95, -.1), (-1.9, .95, 3.3), (2.8, .95, 3.0)):
        knife(g, x, y, 3.0 if abs(x) > 1.7 else 3.03, r + PI / 2, .55)
    for x, y in ((-2.8, -.75), (1.2, -.75), (2.3, .8)):                                                   # 먹던 것
        for k, m in enumerate(("Herb", "Bread", "Porphyry")):
            ball(g, m, x + .13 * math.cos(k * 2.1), y + .13 * math.sin(k * 2.1), 3.15, .09, .07, 8)
    turn(g, "Bronze", mat(-.35, 1.05, 3.19, 0, PI / 2, .5), [(.16, 0), (.05, .06), (.05, .2), (.16, .3), (.2, .5), (.17, .5)], 14)            # 넘어진 잔


@more("Table_Round")
def _table_round(g):
    for y in (-1.05, -.35, .35, 1.05):
        w = math.sqrt(1.62 ** 2 - y * y)
        g["WoodDark"].box(0, y, 2.893, w * 2, .022, .01)
    for x, y, ln, r in ((-.9, .6, .6, .4), (-1.1, .2, .4, -.3), (.3, -1.2, .5, .1)):
        g["WoodDark"].obox(x, y, 2.895, ln, .02, .01, rz=r)
    knife(g, -.1, -.95, 2.9, .6, .6)
    candle(g, .55, .65, 2.9, .32)
    for x, y in ((-1.05, -.25), (-.95, -.4), (-.7, -1.05)):
        bx(g, "Bread", x, y, 2.9, .09, .07, .05, .01, rz=x * 5)


@more("Bed")
def _bed(g):
    """침대: 이불 주름과 늘어진 자락, 베개 눌린 자리, 기둥 고리, 벗어 둔 옷"""
    def quilt(u, v):
        x = (u - .5) * 2
        hang = max(0, abs(x) - .8) / .2
        return x * 1.99 + (.04 * math.sin(v * 21) if hang else 0), -3.12 + 4.05 * v, 2.215 - .75 * hang ** 1.2 + .045 * math.sin(v * 13 + x * 3.1) * (1 - hang) + .03 * math.sin(x * 9 + v * 5)
    sheet(g, "Fabric", quilt, 22, 16, .05)
    for k in range(9):                                                                              # 누빔 단추
        ball(g, "FabricGold", -1.1 + 1.1 * (k % 3), -1.6 + 1.0 * (k // 3), 2.28, .06, .04, 8)
    for x in (-.85, .85):
        lathe(g, "Linen", x + .1, 2.36, 2.4, [(.46, 0), (.3, .06), (.1, .03)], 12)
        g["FabricBlue"].obox(x * 1.72, 2.4, 2.24, .03, .86, .3)
    for s in (-1, 1):
        for z in (1.02, 1.28):
            nail(g, "Bronze", s * 1.9, -3.4, z, .06)
    rope(g, "Leather", [(1.9, 3.2, 3.9), (2.15, 3.1, 3.7), (2.18, 3.1, 3.0)], .03)
    bx(g, "Leather", 2.2, 3.1, 2.5, .2, .5, .5, .07)
    drape(g, "Linen", -1.0, -3.36, 2.08, 1.1, 1.3, .06, 3, 14)
    boot(g, 1.3, -3.9, 0, .2)
    boot(g, 1.72, -3.85, 0, -.1)


@more("Desk")
def _desk(g):
    for x in (-1.4, 0, 1.4):                                                                          # 판 이음과 못
        g["WoodDark"].box(x, 0, 2.991, .02, 2.66, .01)
    for x in (-2.55, 2.55):
        for y in (-1.1, 1.1):
            nail(g, "Bronze", x, y, 2.99, .055)
    bx(g, "WoodLight", 1.4, -1.18, 2.16, 1.4, .06, .5, .02)
    disc(g, "Bronze", 1.4, -1.23, 2.4, .14, .04, 14)
    for x, y, r in ((.75, -.5, .16), (.62, -.38, .07), (.9, -.68, .05)):
        lathe(g, "Soot", x, y, 2.99, [(r, 0), (r * .9, .012)], 12)
    for k in range(3):
        bx(g, "Parchment", -1.75 + .04 * k, -.7 + .03 * k, 2.99 + .025 * k, .95, .7, .02, .003, rz=.25 - .16 * k)
    ball(g, "Fabric", .35, .75, 3.03, .1, .04, 10)
    lathe(g, "WoodLight", -2.5, -1.7, 0, [(.42, 0), (.5, 1.1), (.44, 1.1), (.4, .7)], 14)                                 # 종이통
    for a, h in ((.3, 1.9), (2.2, 1.7), (4.3, 2.1)):
        rod(g, "Parchment", (-2.5 + .1 * math.cos(a), -1.7 + .1 * math.sin(a), .2), (-2.5 + .28 * math.cos(a), -1.7 + .28 * math.sin(a), h), .1, seg=10)


@more("Wardrobe")
def _wardrobe(g):
    for s in (-1, 1):
        for k in range(3):
            g["WoodDark"].box(s * (.55 + .47 * k), -1.973, 4.0, .02, .012, 6.8)
        for z in (1.3, 6.9):
            nail(g, "Iron", s * 1.6, -2.03, z, .05)
            nail(g, "Iron", s * 1.9, -2.03, z, .05)
        torus(g, "Bronze", mat(s * .2, -2.16, 3.86, PI / 2), .13, .03, 12, 5)
    bx(g, "Soot", .2, -2.0, 3.45, .06, .03, .18, .005)
    crate(g, -.9, -.95, 8.15, 1.7, 1.2, .8, .08)
    drape(g, "FabricBlue", -1.05, -2.02, 2.1, .5, 1.0, .05, 2, 10)                                                         # 문틈에 물린 옷자락


@more("Chest")
def _chest(g):
    for z in (.62, 1.12):
        g["WoodDark"].box(0, -1.153, z, 3.8, .012, .025)
    for s in (-1, 1):
        torus(g, "Iron", mat(s * 2.08, 0, .95, 0, PI / 2), .3, .05, 14, 6)
        for y in (-1.16, 1.16):
            bx(g, "Iron", s * 1.9, y, .15, .16, .1, 1.45, .02)
    torus(g, "Bronze", mat(0, -1.4, 1.02, PI / 2), .14, .035, 14, 5)
    drape(g, "Linen", .85, -1.17, 1.7, .7, .55, .05, 2, 10)


@more("Sacks")
def _sacks(g):
    """자루: 옆 솔기 땀, 헝겊 덧댐, 흘린 낟알, 되박"""
    for x, y, s in ((.1, .4, 1.0), (1.4, .1, 1.1), (.7, -1.1, .85)):
        torus(g, "Straw", mat(x, y, 1.77 * s), .24 * s, .045, 14, 5)
    bx(g, "Leather", .52, -1.8, .55, .42, .06, .4, .015, rz=-.25, rx=.05)
    for k, (x, y) in enumerate(((.3, -2.0), (.55, -2.15), (.95, -2.05), (.75, -1.95), (1.2, -1.8), (.1, -1.85))):
        ball(g, "Bread", x, y, .03, .05, seg=6)


@more("Counter")
def _counter(g):
    """판매대: 닳은 모서리, 대리석 결, 동전과 저울추, 앞에 늘어뜨린 행주"""
    for x, y, ln, r in ((-4.8, -.4, 1.6, .5), (-4.4, .1, .9, .9), (2.2, -.9, 1.4, -.3), (3.9, .9, 1.2, .2), (.1, -.9, 1.1, .4)):
        g["MarbleDark"].obox(x, y, 3.342, ln, .035, .008, rz=r)
    for x, w in ((-5.3, .4), (-1.9, .3), (2.7, .5), (5.2, .3)):
        bx(g, "MarbleDark", x, -1.47, 3.24, w, .09, .11, .03)
    drape(g, "Linen", -4.9, -1.53, 3.36, .8, 1.1, .05, 2, 12)
    for x, y, n in ((2.0, -.95, 4), (2.35, -.85, 2), (1.75, -.7, 1)):
        coins(g, x, y, 3.34, n)
    oil(g, 5.2, -.2, 3.34, 2.6, .9)
    for x in (-3.55, 0, 3.55):
        for a in range(4):
            ball(g, "FabricGold", x + .62 * math.cos(a * PI / 2), -1.23, 1.65 + .62 * math.sin(a * PI / 2), .07, seg=8)
    for x in (-5.2, -1.75, 1.75, 5.2):                                                                # 뒤: 주인 쪽 선반칸 셋(깊이 1.1)
        bx(g, "Brick" if abs(x) > 5 else "Wood", x, .65, .4, .2, 1.1, 2.6, .03)
    for x in (-3.475, 0, 3.475):
        bx(g, "WoodLight", x, .63, 1.66, 3.24, 1.04, .1, .02)
        bx(g, "WoodDark", x, .63, .4, 3.24, 1.04, .08, .01)
    for x, s, m in ((-4.5, .6, "Terracotta"), (-3.6, .5, "Travertine"), (-2.7, .62, "Terracotta")):
        jar(g, x, .6, .48, s, m)
    fold(g, -4.2, .62, 1.76, 1.2, .8, [(.26, "Linen"), (.24, "FabricBlue"), (.2, "Linen")], .05)
    bx(g, "Wood", -2.7, .66, 1.76, 1.0, .7, .5, .03, rz=-.08)                                         # 돈궤
    bx(g, "Bronze", -2.7, 1.03, 2.0, .2, .05, .18, .01)
    basket(g, -.75, .62, .48, .45, .5, None, False)
    bottle(g, .45, .7, .48, "GlassGreen", .85)
    bottle(g, 1.0, .55, .48, "Porphyry", .8)
    for x, y in ((-1.2, .5), (-.75, .8), (-.35, .5)):
        cup(g, x, y, 1.76)
    bottle(g, .5, .5, 1.76, "GlassGreen", .8, .3)                                                      # 누운 병
    bx(g, "Leather", 2.75, .65, .48, 1.3, .8, .75, .04, rz=.06)
    jar(g, 4.3, .6, .48, .55)
    for k, (x, r) in enumerate(((2.4, .1), (2.75, -.1), (2.58, .05))):
        rod(g, "Parchment", (x, .25, 1.88 + .22 * (k == 2)), (x + r, 1.0, 1.88 + .22 * (k == 2)), .12, seg=10)
    fold(g, 4.2, .62, 1.76, 1.1, .8, [(.22, "Leather"), (.24, "Fabric")], -.06)


@more("Counter_Small")
def _counter_small(g):
    """좁은 계산대 뒤: 선반칸 둘(깊이 .85)"""
    for x in (-1.98, 0, 1.98):
        bx(g, "Brick" if x else "Wood", x, .38, .3, .2, .88, 2.7, .03)
    for x in (-.99, .99):
        bx(g, "WoodLight", x, .36, 1.6, 1.78, .82, .1, .02)
    jar(g, -1.4, .36, .32, .5)
    jar(g, -.6, .36, .32, .42, "Travertine")
    fold(g, -1.0, .36, 1.7, 1.2, .65, [(.22, "Linen"), (.24, "Leather")], .04)
    bx(g, "Wood", 1.0, .36, .32, 1.3, .7, .8, .03, rz=.05)
    bottle(g, .6, .4, 1.7, "GlassGreen", .8)
    cup(g, 1.2, .3, 1.7)
    cup(g, 1.55, .45, 1.7)


@more("Anvil")
def _anvil(g):
    for a in (.3, 1.8, 3.3, 4.8):
        nail(g, "Iron", 1.07 * math.cos(a), 1.07 * math.sin(a), .48, .06)
        nail(g, "Iron", 1.06 * math.cos(a), 1.06 * math.sin(a), 1.48, .06)
    for x, y, s in ((-.8, -1.5, .12), (.4, -1.7, .1), (1.3, -1.4, .14), (-1.3, -.9, .08), (-.2, 1.5, .12), (1.6, -.6, .1)):                 # 두드릴 때 튄 쇠 비늘
        bx(g, "Iron", x, y, 0, s, s * .7, .03, .005, rz=x * 5)
    for x, y in ((-.6, 1.02), (0, 1.1)):
        rod(g, "Iron", (x, y, .2), (x - .1, y + .15, 2.6), .045, seg=6)
    g["Soot"].box(-.6, .1, 3.118, .3, .5, .012)


@more("Forge")
def _forge(g):
    """대장 화덕: 벽돌 줄눈, 숯 부스러기와 재, 갓의 못줄과 그을음"""
    for i in range(4):
        z = .98 + i * .42
        for s in (-1, 1):
            g["Ash"].box(s * 2.7, -4.705, z, 3.0, .02, .035)
            for k in range(3):
                g["Ash"].box(s * (1.6 + k * .95 + (.4 if i % 2 else 0)), -4.705, z - .2, .035, .02, .38)
    for x, y, r in ((-.4, -5.0, .5), (.35, -5.1, .4)):
        lathe(g, "Ash", x, y, .5 if y > -5 else 0, [(r, 0), (r * .5, .14), (.04, .2)], 12)
    for x, y, s in ((-2.4, -4.7, .24), (-1.7, -4.55, .18), (1.9, -4.7, .22), (2.8, -4.6, .16), (.6, -4.72, .14)):
        bx(g, "Soot", x, y, 3.0 if abs(y) > 4.65 else 3.0, s, s * .8, s * .7, .04, rz=x * 3)
    for k in range(5):
        bx(g, "Soot", -3.2 + 1.6 * k, -5.02, 7.18, 1.1, .03, .3 + .08 * (k % 2), .01)
    for z, w, y in ((8.6, 3.35, -4.32), (9.5, 2.45, -3.62)):
        for k in range(7):
            ball(g, "Iron", -w + k * w / 3, y, z, .08, seg=8)
    bx(g, "Iron", 1.6, -4.3, 3.1, .14, 1.0, .12, .03, rz=.2)                                    # 달구는 쇠막대: 불 쪽 끝만 붉다
    bx(g, "Lava", 1.5, -3.7, 3.1, .14, .4, .12, .03, rz=.2)


@more("Grindstone")
def _grindstone(g):
    lathe(g, "BasaltLight", .4, -1.9, 0, [(.7, 0), (.66, .012)], 14)
    for s in (-1, 1):
        for a in range(6):
            nail(g, "Iron", s * .34, .28 * math.cos(a * PI / 3), 2.6 + .28 * math.sin(a * PI / 3), .04)
    bx(g, "Silver", 0, -1.45, 3.05, .24, 1.7, .05, .01, rx=.35)                                                            # 갈다 만 칼
    rod(g, "Leather", (0, -2.2, 2.76), (0, -2.75, 2.55), .08, seg=8)
    rope(g, "Leather", [(.2, 0, 4.4), (.2, 0, 4.05)], .03)
    lathe(g, "Copper", .2, 0, 4.4, [(.2, 0), (.26, .3), (.2, .3)], 12)
    rod(g, "Wood", (.62, .5, 2.6), (.3, 0, 4.72), .05, seg=6)


@more("Weapon_Rack")
def _weapon_rack(g):
    for x in (-3.8, 3.8):
        for z in (2.6, 6.6):
            nail(g, "Iron", x, -.63, z, .07)
    for x in (-3.0, -2.0, -1.0):
        tag(g, x + .32, -.8, 2.84, 0, .28)
    bx(g, "Leather", -2.1, -.95, .6, 1.8, .55, .5, .1, rz=.05)
    for k in range(4):
        a = 2 * PI * k / 4 + PI / 4
        nail(g, "Bronze", 2.55 + .3 * math.cos(a), -1.14, 3.9 + .3 * math.sin(a), .05)


@more("Bread_Oven")
def _bread_oven(g):
    """빵 화덕: 벽돌 줄, 아궁이 위 그을음, 재, 밀가루 자국"""
    for i in range(4):
        z = .5 + i * .46
        for s in (-1, 1):
            g["Ash"].box(s * 2.05, -2.805, z, 1.7, .02, .035)
            for k in range(2):
                g["Ash"].box(s * (1.5 + k * .8 + (.35 if i % 2 else 0)), -2.805, z - .22, .035, .02, .4)
    for x, w, h in ((-.5, .6, .55), (.05, .8, .75), (.55, .55, .5)):
        bx(g, "Soot", x, -2.47 - .01 * (x > 0), 4.05, w, .03, min(.5, h), .01)
    for x, y, r in ((-.3, -3.2, .55), (.4, -3.35, .4)):
        lathe(g, "Ash", x, y, 0, [(r, 0), (r * .5, .1), (.04, .16)], 12)
    for x, y, r in ((-2.0, -1.9, .7), (2.2, -2.2, .5)):
        lathe(g, "Linen", x, y, 2.64, [(r, 0), (r * .92, .01)], 14)
    for k in range(9):
        a = PI + PI * (k + .5) / 9
        bx(g, "Travertine", 2.46 * math.cos(a), .5 + 2.46 * math.sin(a), 2.62, .5, .3, .34, .04, rz=a + PI / 2)


@more("Lararium")
def _lararium(g):
    for x, y, m in ((-.3, -1.75, "Porphyry"), (0, -1.85, "FabricGold"), (.28, -1.78, "Porphyry"), (.85, -1.8, "Linen"), (-.8, -1.82, "FabricGold")):               # 바친 꽃
        for k in range(5):
            a = k * 1.257
            g[m].obox(x + .07 * math.cos(a), y + .07 * math.sin(a), 2.94, .1, .07, .03, rz=a, ry=-.4)
    rope(g, "Herb", sag((-1.5, -1.72, 6.9), (1.5, -1.72, 6.9), .6, 12), .07, 6)
    for k in range(9):
        t = k / 8
        ball(g, "FabricGold" if k % 2 else "Porphyry", -1.4 + 2.8 * t, -1.78, 6.9 - 2.4 * t * (1 - t), .08, seg=8)
    bx(g, "Soot", 0, -1.83, 6.98, .9, .06, .34, .01)


@more("Notice")
def _notice(g):
    for x in (-2.45, 2.45):
        for z in (3.05, 4.0, 4.95, 5.9):
            nail(g, "Iron", x, -.12, z, .06)
    g["Parchment"].obox(.05, -.16, 5.95, .9, .03, .6, ry=.12)
    ball(g, "Fabric", .05, -.2, 6.15, .06, seg=6)


@more("Loom")
def _loom(g):
    for x in (-2.8, 2.8):
        lathe(g, "Leather", x, -.28, 6.78, [(.24, 0), (.24, .08)], 12)
    for x in (-2.3, 2.3):
        nail(g, "Bronze", x, -.42 - .62, 3.0, .07)
    rod(g, "WoodLight", (-.6, -.82, 4.8), (1.2, -.82, 4.86), .06, seg=8)                                                      # 북
    rope(g, "Fabric", [(1.2, -.82, 4.86), (1.6, -1.3, 3.2), (1.5, -2.2, 1.0)], .02)


@more("Scroll_Rack")
def _scroll_rack(g):
    for s in (-1, 1):
        for x in (s * 1.75 - 1.2, s * 1.75 + 1.2):
            for z in (.55, 1.85):
                nail(g, "Bronze", x, -1.63, z, .045)
        torus(g, "Bronze", mat(s * .65, -1.8, 1.08, PI / 2), .13, .03, 12, 5)
    for x, z in ((-2.2, 5.0), (0, 2.5), (2.2, 5.0)):
        bx(g, "Parchment", x, -1.6, z - .1, .7, .03, .26, .004)
        g["Soot"].box(x, -1.618, z + .03, .44, .01, .03)
    rope(g, "Fabric", [(2.36, -1.7, 2.7), (2.4, -1.8, 2.4), (2.36, -1.78, 2.05)], .025)
    candle(g, .2, -1.0, 8.24, .35)


@more("Alchemy_Table")
def _alchemy(g):
    for x in (-2.2, -.6, 1.2, 2.5):
        g["WoodDark"].box(x, 0, 3.012, .02, 2.7, .01)
    for x, y, r, m in ((.6, -.5, .22, "Porphyry"), (.35, -.35, .1, "Porphyry"), (-1.9, -1.0, .16, "Herb")):
        lathe(g, m, x, y, 3.01, [(r, 0), (r * .9, .012)], 12)
    leaf(g, -2.9, .7, 3.01, "Herb", 9, .5)
    for k in range(5):
        g["Soot"].obox(2.6, -1.0 + .15 * k, 3.055, .6 - .14 * (k == 4), .025, .008, rz=.2)
    books(g, -.1, .95, 3.01, [(.2, .9, .6, "Leather", 0), (.24, 1.0, .65, "Fabric", 0), (.2, .85, .6, "FabricBlue", .2)])
    candle(g, 3.0, .95, 3.01, .4)


@more("Herb_Rack")
def _herb_rack(g):
    for x in (-3.0, -.4, 2.2):
        torus(g, "Straw", mat(x, 0, -1.65, 0, PI / 2), .15, .03, 12, 5)
    for i, (x, h, m, t) in enumerate(((-3.35, 1.7, "Herb", None), (-2.6, 1.3, "Straw", "FabricGold"), (-1.75, 1.9, "Herb", "Porphyry"), (-.95, 1.3, "Straw", None), (0.1, 1.7, "Herb", "Linen"), (.85, 1.2, "Straw", "Porphyry"), (1.75, 1.85, "Herb", None), (2.55, 1.35, "Herb", "FabricGold"), (3.4, 1.6, "Straw", "Fabric"))):
        bunch(g, x, .08 * (i % 3 - 1), -1.7, h, m, t, i)


@more("Armor_Stand")
def _armor(g):
    for s in (-1, 1):
        for k in range(5):
            ball(g, "Bronze", s * .4, -1.03 + .012 * k, 4.3 - .42 * k, .06, seg=8)
    bx(g, "Leather", 0, -.98, 2.4, .5, .12, .3, .04)
    for x in (-.55, .55):
        boot(g, x, -.45, .3, .1 * x)

