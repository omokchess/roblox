# -*- coding: utf-8 -*-
"""canyon_kit.py — 사막(제니스의 협곡) 지상 물건. (2026-12-26)

  blender -b -P models/canyon_kit.py              → CanyonKit.fbx(9MB 넘으면 _1, _2 …) · CanyonKit.json
  blender -b -P models/canyon_kit.py -- 이름 …     → 그 틀만 지어 검사(파일은 안 씀)
  blender -b -P models/canyon_kit.py -- sheet      → models/render/canyon_kit.png (미리보기 한 장)
약속은 kalodor_street.py 와 같다: 원점 = 바닥 가운데(벽에 붙는 것 = 벽 면·바닥, 줄·다리 = 두 끝의 가운데), 앞 = -y, 블렌더 (x, y, z) = 로블록스 (-x, z, y).
틀 이름 Z_이름(D_ 는 지열지대 KalodorDetail 이 쓴다), 메시 이름 D번호_재질. 사람·짐승 모양, 뼈는 두지 않는다."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector  # noqa: E402

import hanok_lib as L  # noqa: E402
import kalodor_relics as C  # noqa: E402
import kalodor_street as K  # noqa: E402
import kalodor_wares as W  # noqa: E402
import roman_lib as R  # noqa: E402
from kalodor_furn import ball, bx, lathe  # noqa: E402
from kalodor_relics import RX, RY, RZ, T as AT  # noqa: E402
from kalodor_street import board, chain, frag, lash, limb, plank, ribbon, shrub  # noqa: E402

PI, V, I4 = math.pi, Vector, Matrix()
R.PALETTE.update({"Stone": "#CE9666", "StoneDark": "#965C40", "StonePale": "#E0BA8A", "Shade": "#3A2820", "ClothRed": "#9E3E2E", "ClothTeal": "#3A7678", "ClothCream": "#E2D2B2", "ClothGold": "#CE9E4A",
                  "Brass": "#9A7840", "Clay": "#B26A46", "ClayDark": "#7C4630", "Rope": "#9C8458", "Timber": "#7A5A3E", "TimberDark": "#54402E"})   # 빛깔은 tools/kalodor_kit.py UNDER_SKIN 과 같은 이름
FACE = RX(PI / 2)                                                                                        # 그림판: z → 앞(-y), y → 위


# ---------------------------------------------------------------- 되풀이해 쓰는 것
def lantern(g, x, y, z, s=1.0, lit=True):
    """여섯 모 놋쇠 등: z = 밑. 높이 2.3s"""
    lathe(g, "Brass", x, y, z, [(.2 * s, 0), (.62 * s, .05 * s), (.66 * s, .16 * s), (.5 * s, .22 * s)], 6)
    for i in range(6):
        a = PI / 3 * i
        c, q = math.cos(a), math.sin(a)
        C.tube(g, "Brass", I4, [(x + .52 * s * c, y + .52 * s * q, z + .18 * s), (x + .56 * s * c, y + .56 * s * q, z + .8 * s), (x + .5 * s * c, y + .5 * s * q, z + 1.38 * s)], .045 * s, .045 * s, 6)
        b = a + PI / 6                                                                                   # 면마다 엇살
        for k in (-1, 1):
            C.tube(g, "Brass", I4, [(x + (.47 * math.cos(b) - k * .2 * math.sin(b)) * s, y + (.47 * math.sin(b) + k * .2 * math.cos(b)) * s, z + .22 * s), (x + (.47 * math.cos(b) + k * .2 * math.sin(b)) * s, y + (.47 * math.sin(b) - k * .2 * math.cos(b)) * s, z + 1.34 * s)], .022 * s, .022 * s, 4)
    lathe(g, "Brass", x, y, z + 1.34 * s, [(.5 * s, 0), (.68 * s, .03 * s), (.66 * s, .1 * s), (.46 * s, .28 * s), (.4 * s, .4 * s), (.16 * s, .58 * s), (.1 * s, .7 * s), (.13 * s, .76 * s), (.05 * s, .84 * s)], 12)
    W.torus(g, "Brass", AT(x, y, z + 2.27 * s) @ RX(PI / 2), .1 * s, .025 * s, 12, 5)
    lathe(g, "Flame" if lit else "Shade", x, y, z + .24 * s, [(.14 * s, 0), (.2 * s, .18 * s), (.17 * s, .42 * s), (.03 * s, .74 * s)], 8)
    g["LampPt"].box(x, y, z + .7 * s, .3, .3, .3)


def jar(g, x, y, z, r, h, seed=0, m="Clay", cloth=None):
    """물독: 굽 · 부른 배 · 어깨 띠 · 전. cloth = 덮은 천"""
    lathe(g, m, x, y, z, [(r * .42, 0), (r * .5, h * .03), (r * .82, h * .22), (r, h * .46), (r * .96, h * .6), (r * .7, h * .78), (r * .46, h * .86), (r * .44, h * .92), (r * .6, h * .985), (r * .6, h), (r * .46, h), (r * .4, h * .9)], 26)
    for u, q in ((.63, .95), (.67, .9)):
        W.torus(g, "ClayDark", AT(x, y, z + h * u), r * q, r * .035, 28, 5)
    for i in range(12):                                                                                  # 어깨에 새긴 세모 무늬
        a = 2 * PI * i / 12 + seed
        C.tube(g, "ClayDark", I4, [(x + r * .9 * math.cos(a), y + r * .9 * math.sin(a), z + h * .68), (x + r * .72 * math.cos(a + .26), y + r * .72 * math.sin(a + .26), z + h * .775), (x + r * .9 * math.cos(a + .52), y + r * .9 * math.sin(a + .52), z + h * .68)], r * .022, r * .022, 4)
    if cloth:
        W.turn(g, cloth, AT(x, y, z + h), [(r * .62, -.14 * r), (r * .66, -.02), (r * .62, .06 * r), (r * .3, .1 * r), (.02, .11 * r)], 18)
        W.torus(g, "Rope", AT(x, y, z + h * .945), r * .52, r * .035, 20, 5)


def cloth(g, m, pts, t=.08, nu=14, nv=10, sag=0.0, wave=.0, seed=0.0):
    """네 귀(p00, p10, p11, p01)를 잇는 처진 천"""
    a, b, c, d = (V(p) for p in pts)
    W.sheet(g, m, lambda u, v: a * (1 - u) * (1 - v) + b * u * (1 - v) + c * u * v + d * (1 - u) * v - V((0, 0, sag * math.sin(PI * u) * math.sin(PI * v) + wave * math.sin(u * 17 + v * 3 + seed))), nu, nv, t)


def drop(g, m, x0, x1, y, z, h, seed=0.0, trim=None, t=.07, amp=.16):
    """늘어뜨린 천(x0..x1, 위 z, 길이 h): 아래로 갈수록 크게 접힌다. trim = 밑단 띠"""
    f = lambda u, v: V((x0 + (x1 - x0) * u, y + amp * (.25 + v) * math.sin(u * (x1 - x0) * 2.4 + seed) + .1 * v * math.sin(seed * 3 + v * 4), z - h * v + .12 * math.sin(u * 5 + seed) * v))  # noqa: E731
    W.sheet(g, m, f, max(8, int(abs(x1 - x0) * 4)), max(5, int(h)), t)
    if trim:
        W.sheet(g, trim, lambda u, v: f(u, .86 + .07 * v) + V((0, -.03, 0)), max(8, int(abs(x1 - x0) * 4)), 1, t + .06)


def sun(g, M, r, m="StonePale", h=.16):
    """제니스의 표: 지평선에 반쯤 걸친 해와 물결 셋(가운데 = 지평선)"""
    ribbon(g, m, M, [(r * .52 * math.cos(a), r * .52 * math.sin(a)) for a in (PI * k / 10 for k in range(11))], [r * .06] * 11, h)
    for i in range(7):
        a = PI * (i + .5) / 7
        q = 1.0 if i % 2 else .82
        ribbon(g, m, M, [(r * .66 * math.cos(a), r * .66 * math.sin(a)), (r * q * math.cos(a), r * q * math.sin(a))], [r * .065, r * .02], h, 6)
    for k in range(3):
        w = r * (1.0 - .2 * k)
        ribbon(g, m, M, [(-w + 2 * w * i / 8, -r * (.14 + .17 * k) + r * .035 * (1 if i % 2 else -1)) for i in range(9)], [r * .02] + [r * .05] * 7 + [r * .02], h, 6)


def slab(g, m, x, y, z, w, d, h, seed=0, cuts=4):
    frag(g, m, AT(x, y, z), w, d, h, seed, cuts, .16)


# ---------------------------------------------------------------- 등불
def lantern_post(g):
    """길가 등대: 돌 밑동 · 휜 기둥 · 팔에 건 놋쇠 등. 높이 12.6"""
    slab(g, "Stone", 0, 0, -.6, 3.4, 3.2, 1.7, 3)
    slab(g, "StoneDark", 0, 0, 1.0, 2.2, 2.1, .8, 5)
    limb(g, "Timber", [(0, 0, 1.2), (.06, .1, 5), (-.08, .05, 9), (0, 0, 12.4)], [.42, .36, .32, .26], 14, .04, 2, 5)
    limb(g, "Timber", [(0, .7, 10.7), (0, -1.6, 11.2), (0, -3.5, 11.9)], [.2, .19, .15], 10, .03, 4, 4)
    limb(g, "TimberDark", [(0, -.2, 8.9), (0, -1.9, 11.2)], [.15, .13], 9, .03, 1, 3)
    for p, d, r in (((0, 0, 10.9), (0, 0, 1), .33), ((0, -1.85, 11.25), (0, 1, -.2), .2)):
        lash(g, p, d, r, 5, .06, "Rope")
    chain(g, "Brass", (0, -3.25, 11.7), (0, -3.25, 10.2), 0, .26, .04)
    lantern(g, 0, -3.25, 7.75, 1.08)
    drop(g, "ClothRed", -.42, .42, -.42, 9.9, 4.2, 1, "ClothGold")
    lash(g, (0, 0, 9.8), (0, 0, 1), .36, 4, .07, "Rope")


def lantern_hang(g):
    """매달린 등(원점 = 매단 자리, 아래로 7.4)"""
    chain(g, "Brass", (0, 0, 0), (0, 0, -4.9), 0, .3, .045)
    lantern(g, 0, 0, -7.4, 1.1)


def lantern_floor(g):
    """바닥에 놓은 큰 등 하나와 꺼진 작은 등"""
    lantern(g, 0, 0, 0, 1.5)
    lantern(g, 1.7, .5, 0, .8, False)


# ---------------------------------------------------------------- 쉼터 살림
def jar_stand(g):
    """물독 셋을 앉힌 나무 틀, 국자와 물그릇. 폭 11"""
    for x in (-5.2, -1.75, 1.75, 5.2):
        for y in (-1.5, 1.5):
            limb(g, "Timber", [(x, y, -.3), (x + .04 * x, y, 2.9)], [.24, .2], 10, .03, x + y, 3)
    for y in (-1.5, 1.5):
        for z in (.7, 2.3):
            plank(g, "Timber", (-5.7, y, z), (5.7, y, z), .5, .22, int(z * 7 + y))
    for i in range(9):
        plank(g, "TimberDark" if i % 3 else "Timber", (-5 + 1.25 * i, -1.7, 1.0), (-5 + 1.25 * i, 1.7, 1.0), .95, .18, i)
    for x, m, c in ((-3.5, "Clay", "ClothCream"), (0, "Clay", None), (3.5, "Clay", "ClothRed")):
        jar(g, x, 0, 1.1, 1.5, 4.7, x, m, c)
    C.tube(g, "Timber", I4, [(.35, -.3, 4.2), (.7, -.8, 6.6), (.8, -.95, 7.3)], .08, .07, 7)
    lathe(g, "Brass", -1.75, -1.75, 2.45, [(.1, 0), (.42, .1), (.5, .3), (.44, .3), (.34, .12)], 16)
    drop(g, "ClothCream", 4.3, 5.4, -1.68, 2.45, 1.7, 2, "ClothTeal")


def jar_big(g):
    """사람 키만 한 물독 하나와 작은 것 하나"""
    jar(g, 0, 0, 0, 1.9, 5.2, 1, "Clay", "ClothCream")
    jar(g, 2.6, -.7, 0, 1.05, 2.7, 4, "ClayDark")


def jars_row(g):
    """벽 밑에 줄지은 크기 다른 물독 다섯"""
    for i, (x, y, r, h, m, c) in enumerate(((-5.2, .2, 1.5, 4.4, "Clay", "ClothRed"), (-2.2, 0, 1.25, 3.4, "ClayDark", None), (.6, .4, 1.7, 5.0, "Clay", "ClothCream"), (3.4, -.1, 1.1, 2.9, "Clay", None), (5.4, .5, 1.3, 3.8, "ClayDark", "ClothTeal"))):
        jar(g, x, y, 0, r, h, i, m, c)


def canopy(g):
    """그늘막: 높이가 다른 기둥 넷에 맨 줄무늬 천 21 × 15, 당김줄과 눌림돌"""
    P = [(-10.5, -7.5, 9.4), (10.5, -7.5, 8.4), (10.5, 7.5, 11), (-10.5, 7.5, 10.2)]
    for i, (x, y, z) in enumerate(P):
        limb(g, "Timber", [(x * 1.02, y * 1.02, -.6), (x * 1.01, y, z * .5), (x, y, z + .7)], [.36, .32, .26], 12, .04, i * 2, 4)
        lash(g, (x, y, z), (0, 0, 1), .27, 5, .07, "Rope")
        q = V((x * 1.42, y * 1.5, 0))
        C.tube(g, "Rope", I4, W.sag((x, y, z), (q.x, q.y, .7), .3, 8), .07, .07, 6)
        slab(g, "StoneDark", q.x, q.y, -.4, 1.9, 1.5, 1.3, i + 9)
    a, b, c, d = (V(p) for p in P)
    n = 7
    for i in range(n):
        u0, u1 = i / n, (i + 1) / n
        f = lambda u, v, u0=u0, u1=u1: (lambda s: a * (1 - s) * (1 - v) + b * s * (1 - v) + c * s * v + d * (1 - s) * v - V((0, 0, 2.3 * math.sin(PI * s) ** .8 * math.sin(PI * v) ** .8 + .05 * math.sin(s * 40))))(min(.9999, u0 + (u1 - u0) * u))  # noqa: E731
        W.sheet(g, ("ClothCream", "ClothRed", "ClothCream", "ClothTeal", "ClothCream", "ClothRed", "ClothCream")[i], f, 6, 16, .1)
        for v, s in ((0, -1), (1, 1)):                                                                    # 앞뒤 드림
            W.sheet(g, ("ClothRed", "ClothCream")[i % 2], lambda u, w, v=v, s=s, f=f: f(u, v) + V((0, s * (.08 + .12 * w * math.sin(u * 9 + i)), -(1.1 + .5 * math.sin(PI * u)) * w)), 7, 3, .08)
    for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
        p = P[u + v * 2 if not v else (2 if u else 3)]
        ball(g, "Brass", p[0], p[1], p[2] + .85, .28, seg=10)


def mat_set(g):
    """깔개 13 × 9, 낮은 상, 찻주전자, 방석 넷"""
    cloth(g, "ClothRed", [(-6.5, -4.5, .1), (6.5, -4.5, .1), (6.5, 4.5, .1), (-6.5, 4.5, .1)], .16, 20, 14, 0, .02)
    for s in (5.7, 4.9):
        for x0, y0, x1, y1 in ((-s, -s * .66, s, -s * .66), (s, -s * .66, s, s * .66), (s, s * .66, -s, s * .66), (-s, s * .66, -s, -s * .66)):
            bx(g, "ClothGold" if s > 5 else "ClothCream", (x0 + x1) / 2, (y0 + y1) / 2, .16, abs(x1 - x0) + .2, abs(y1 - y0) + .2, .07, 0)
    for i in range(3):
        q = .95 - .28 * i
        bx(g, ("ClothTeal", "ClothCream", "ClothTeal")[i], 0, 0, .16 + .02 * i, 5.2 * q, 3.4 * q, .06, 0, rz=PI / 4)
    for x in (-6.5, 6.5):                                                                                # 술
        for k in range(23):
            C.tube(g, "ClothCream", I4, [(x, -4.3 + .39 * k, .16), (x * 1.09, -4.3 + .39 * k + .06 * math.sin(k * 2.1), .06)], .045, .03, 4)
    lathe(g, "Timber", 0, 0, .2, [(1.0, 0), (1.05, .12), (.34, .3), (.3, .95), (.9, 1.12), (2.1, 1.2), (2.14, 1.36), (2.0, 1.4), (1.9, 1.34)], 24)
    lathe(g, "Brass", 0, .2, 1.56, [(.3, 0), (.36, .06), (.52, .3), (.46, .62), (.24, .86), (.28, .92), (.12, 1.04), (.07, 1.18), (.1, 1.24), (.02, 1.3)], 18)
    C.tube(g, "Brass", I4, C.curve([(.44, .2, 1.8), (.78, .2, 1.94), (.86, .2, 2.24), (1.04, .2, 2.36)], 4), .09, .05, 7)
    C.tube(g, "Brass", I4, C.curve([(-.3, .2, 2.34), (-.82, .2, 2.28), (-.8, .2, 1.86), (-.46, .2, 1.76)], 4), .045, .045, 6)
    for a in (.4, 1.9, 3.6, 5.0):
        lathe(g, "ClothTeal" if a < 2 else "Clay", 1.45 * math.cos(a), 1.45 * math.sin(a), 1.58, [(.12, 0), (.2, .06), (.24, .3), (.2, .3), (.14, .08)], 12)
    for i, (x, y, m) in enumerate(((-3.9, -1.6, "ClothGold"), (3.8, -2.0, "ClothTeal"), (4.0, 1.9, "ClothGold"), (-3.7, 2.1, "ClothCream"))):
        W.turn(g, m, AT(x, y, .2) @ RZ(i), [(.9, 0), (1.2, .12), (1.28, .32), (1.2, .52), (.8, .64), (.1, .56)], 20)
        ball(g, "ClothRed", x, y, .78, .1, seg=8)


def bedroll(g):
    """펴 놓은 잠자리와 말아 둔 것, 벗어 둔 짐"""
    cloth(g, "ClothTeal", [(-1.7, -3.6, .32), (1.7, -3.6, .32), (1.7, 2.4, .34), (-1.7, 2.4, .34)], .34, 10, 16, 0, .04)
    cloth(g, "ClothCream", [(-1.85, -3.8, .52), (1.85, -3.8, .52), (1.8, -.4, .56), (-1.8, -.2, .56)], .14, 12, 10, 0, .06, 2)
    bx(g, "ClothRed", 0, 2.9, .1, 2.6, 1.3, .62, .28)
    for y, m in ((-1.2, "ClothGold"), (.5, "ClothRed")):
        M = AT(3.4, y, .7) @ RY(PI / 2)
        W.turn(g, m, M @ AT(0, 0, -1.7), [(.62, 0), (.7, .1), (.7, 3.3), (.62, 3.4), (.5, 3.28), (.44, 3.36), (.3, 3.26), (.05, 3.3)], 18)
        for x in (2.5, 4.3):
            W.torus(g, "Rope", AT(x, y, .7) @ RY(PI / 2), .73, .06, 20, 5)


def pack_pile(g):
    """상단 짐: 끈으로 묶은 자루 · 말린 천 · 버들 바구니 · 나무 궤. 폭 9"""
    bx(g, "Timber", -2.6, .4, 0, 3.4, 2.4, 2.2, .1)
    for x in (-3.9, -1.3):
        bx(g, "Brass", x, .4, -.02, .3, 2.52, 2.26, .02)
    bx(g, "TimberDark", -2.6, .4, 2.2, 3.6, 2.6, .34, .08)
    bx(g, "Brass", -2.6, -.86, 1.7, .56, .14, .7, .03)
    for i, (x, y, z, r, h, m) in enumerate(((1.0, .3, 0, 1.35, 2.7, "ClothCream"), (3.5, .6, 0, 1.2, 2.3, "Rope"), (2.3, -1.5, 0, 1.1, 1.9, "ClothCream"))):
        W.turn(g, m, AT(x, y, z) @ RX(.06 * i) @ RZ(i), [(r * .8, 0), (r, h * .12), (r * 1.02, h * .45), (r * .82, h * .72), (r * .34, h * .86), (r * .3, h * .9), (r * .5, h), (r * .42, h * 1.02), (.05, h * .95)], 18)
        W.torus(g, "TimberDark", AT(x, y, z + h * .88), r * .34, .07, 14, 5)
    for i, (y, m) in enumerate(((-.2, "ClothRed"), (.95, "ClothTeal"), (.35, "ClothGold"))):
        M = AT(-2.6, y, 2.98 + (.82 if i == 2 else 0)) @ RZ(.05 * i) @ RY(PI / 2)
        W.turn(g, m, M @ AT(0, 0, -2.1), [(.46, 0), (.52, .08), (.52, 4.1), (.46, 4.2), (.34, 4.1), (.05, 4.14)], 16)
    lathe(g, "Rope", 4.9, -1.2, 0, [(.7, 0), (.78, .1), (.98, .8), (1.02, 1.5), (1.08, 1.6), (1.0, 1.7), (.9, 1.6), (.8, .3)], 20)
    for k in range(6):
        W.torus(g, "Rope", AT(4.9, -1.2, .2 + .24 * k), .8 + .045 * k, .06, 22, 5)


def tent_low(g):
    """유목민의 낮은 천막: 폭 24 · 깊이 14 · 앞이 트임, 용마루 셋"""
    X = (-12, -6, 0, 6, 12)
    top = {-12: 5.0, -6: 8.2, 0: 9.4, 6: 8.4, 12: 5.2}

    def roof(x, v):                                                                                       # v 0 = 앞 … 1 = 뒤
        i = min(3, int((x + 12) / 6))
        a = X[i]
        u = (x - a) / 6
        z = top[a] * (1 - u) + top[X[i + 1]] * u - 1.0 * math.sin(PI * u)
        y = -6.5 + 14 * v
        return V((x, y, z - (abs(v - .42) * 1.5) ** 2 * z * .9))
    n = 12
    for i in range(n):
        m = ("ClothCream", "TimberDark", "ClothCream", "ClothRed")[i % 4]
        W.sheet(g, m, lambda u, v, i=i: roof(-12 + 24 * min(.99999, (i + u) / n), v), 4, 16, .12)
    for s in (-1, 1):                                                                                     # 옆막이
        W.sheet(g, "ClothCream", lambda u, v, s=s: roof(s * 11.999, .12 + .88 * u) * 1 + V((s * (1.6 * v + .1 * math.sin(u * 14)), 0, -(roof(s * 11.999, .12 + .88 * u).z + .1) * v)), 14, 6, .1)
    W.sheet(g, "ClothRed", lambda u, v: roof(-11.999 + 23.99 * u, 1) + V((0, 1.0 * v + .12 * math.sin(u * 22), -(roof(-11.999 + 23.99 * u, 1).z + .1) * v)), 26, 5, .1)
    for x in X:
        z = top[x]
        limb(g, "Timber", [(x, -.8, -.5), (x, -.7, z * .5), (x, -.6, z + .3)], [.28, .26, .22], 10, .03, x, 3)
        limb(g, "Timber", [(x, -6.4, -.5), (x, -6.4, roof(max(-11.99, min(11.99, x)), 0).z + .2)], [.24, .2], 10, .03, x + 1, 3)
        p = roof(max(-11.99, min(11.99, x)), 0)
        C.tube(g, "Rope", I4, W.sag((x, -6.5, p.z), (x * 1.12, -10.4, .2), .2, 6), .06, .06, 5)
        limb(g, "TimberDark", [(x * 1.12, -10.6, -.4), (x * 1.12, -10.2, .8)], [.14, .1], 8, .02, x, 2)
    cloth(g, "ClothTeal", [(-9, -4.5, .12), (9, -4.5, .12), (9, 5.2, .12), (-9, 5.2, .12)], .16, 18, 10, 0, .02)
    for x in (-8.2, 8.2):
        bx(g, "ClothGold", x, .3, .18, .5, 9.4, .08, 0)
    lantern(g, 0, -.6, 5.4, 1.0)
    chain(g, "Brass", (0, -.6, 9.0), (0, -.6, 7.6), 0, .24, .04)


def hearth(g):
    """돌 두른 불자리: 재와 숯, 삼발이에 얹은 찻물 솥. 폭 6"""
    for i in range(10):
        a = 2 * PI * i / 10
        frag(g, ("Stone", "StoneDark", "Stone")[i % 3], AT(2.5 * math.cos(a), 2.5 * math.sin(a), -.2) @ RZ(a + .15), 1.1, 1.5, 1.0 + .16 * (i % 3), i, 5, .3)
    lathe(g, "Soot", 0, 0, -.05, [(2.2, 0), (2.0, .2), (1.0, .36), (.05, .4)], 22)
    for i in range(10):
        a, r = i * 2.4, 1.5 * math.sqrt((i + .4) / 10)
        C.lump(g, "Coal" if i % 3 == 0 else "Soot", AT(r * math.cos(a), r * math.sin(a), .44), .3, .26, .2, i, 12)
    K.flame(g, 0, 0, .6, 1.7, .9, 5)
    for i in range(3):
        a = 2 * PI * i / 3 + .5
        C.tube(g, "Iron", I4, [(1.9 * math.cos(a), 1.9 * math.sin(a), 0), (.95 * math.cos(a), .95 * math.sin(a), 2.15)], .1, .08, 7)
    W.torus(g, "Iron", AT(0, 0, 2.15), .95, .09, 24, 6)
    lathe(g, "Brass", 0, 0, 2.2, [(.5, 0), (.95, .2), (1.1, .6), (.9, 1.05), (.5, 1.25), (.54, 1.34), (.2, 1.5), (.1, 1.6), (.13, 1.7), (.03, 1.76)], 22)
    C.tube(g, "Brass", I4, C.curve([(.95, 0, 2.7), (1.5, 0, 3.0), (1.6, 0, 3.5)], 4), .14, .08, 7)
    C.tube(g, "Iron", I4, [(.8 * math.cos(PI * k / 10), 0, 3.3 + 1.0 * math.sin(PI * k / 10)) for k in range(11)], .06, .06, 6)
    g["LampPt"].box(0, 0, 2.6, .5, .5, .5)


# ---------------------------------------------------------------- 천
def cloth_span(g):
    """길 위에 건 줄과 물들인 천(폭 60, 원점 = 두 끝 가운데 높이)"""
    A, B = (-30, 0, 0), (30, 0, 0)
    n = 40
    P = W.sag(A, B, 5.5, n)
    C.tube(g, "Rope", I4, P, .13, .13, 7)
    z = lambda x: P[max(0, min(n, round((x + 30) / 60 * n)))].z  # noqa: E731
    for i, (x, w, h, m, t) in enumerate(((-25, 4.6, 7, "ClothRed", "ClothGold"), (-18.6, 3.4, 4.6, "ClothCream", None), (-12.6, 5.4, 8.8, "ClothTeal", "ClothCream"), (-5.6, 3.8, 5.6, "ClothGold", None), (.6, 4.8, 9.6, "ClothCream", "ClothRed"), (7.2, 3.6, 5.2, "ClothRed", None), (13.6, 5.2, 8.0, "ClothGold", "ClothRed"), (20.2, 3.6, 4.8, "ClothTeal", None), (25.8, 3.4, 6.4, "ClothCream", "ClothTeal"))):
        z0, z1 = z(x - w / 2), z(x + w / 2)
        f = lambda u, v, x=x, w=w, h=h, z0=z0, z1=z1, i=i: V((x - w / 2 + w * u, (.1 + .55 * v) * math.sin(u * w * 1.5 + i * 2) + .5 * v * v, z0 + (z1 - z0) * u - h * v + .2 * v * math.sin(u * 6 + i)))  # noqa: E731
        W.sheet(g, m, f, 14, 12, .08)
        if t:
            W.sheet(g, t, lambda u, v, f=f: f(u, .84 + .08 * v) + V((0, -.03, 0)), 14, 1, .15)
        for u in (0, .33, .67, 1):
            lash(g, (x - w / 2 + w * u, 0, z0 + (z1 - z0) * u), (1, 0, 0), .13, 2, .05, "ClothRed")


def banner(g):
    """벽에 거는 긴 깃발(원점 = 벽 면·매단 높이): 5.4 × 19, 제니스의 표"""
    for x in (-2.9, 2.9):
        C.tube(g, "Iron", I4, [(x, .3, .1), (x, -1.0, .1)], .13, .1, 7)
        C.tube(g, "Iron", I4, C.curve([(x, .2, -1.2), (x, -.5, -.6), (x, -.95, 0)], 4), .08, .07, 6)
    limb(g, "Timber", [(-3.5, -.95, .2), (0, -.95, .16), (3.5, -.95, .2)], [.2, .2, .2], 10, .03, 1, 3)
    for x in (-3.6, 3.6):
        ball(g, "Brass", x, -.95, .2, .32, seg=12)
    f = lambda u, v: V((-2.7 + 5.4 * u, -.95 - .12 * math.sin(u * 13) * (.3 + v) - .25 * v, .1 - (19 - 2.4 * abs(u - .5) * 2) * v))  # noqa: E731
    W.sheet(g, "ClothRed", f, 20, 20, .1)
    for u0 in (.03, .91):
        W.sheet(g, "ClothGold", lambda u, v: f(u0 + .06 * u, v) + V((0, -.03, 0)), 3, 20, .15)
    W.sheet(g, "ClothGold", lambda u, v: f(u, .93 + .05 * v) + V((0, -.03, 0)), 20, 1, .15)
    sun(g, AT(0, -1.28, -6.4) @ FACE, 2.0, "ClothGold", .1)


# ---------------------------------------------------------------- 돌
def waystone(g):
    """순례길 표지석: 단 둘 · 위가 좁아지는 돌 · 제니스의 표 · 아래 해진 천 띠. 높이 12"""
    slab(g, "StoneDark", 0, 0, -1, 6.4, 5.4, 1.9, 2)
    slab(g, "Stone", 0, 0, .85, 4.8, 3.9, 1.0, 7)
    K.fr(g, "Stone", 0, 0, 1.8, 3.6, 2.6, 8.4, 2.9, 2.0)
    slab(g, "StonePale", 0, 0, 10.1, 3.7, 2.8, .7, 4, 3)
    K.fr(g, "StoneDark", 0, 0, 10.75, 2.8, 2.0, 1.5, .5, .4)
    sun(g, AT(0, -1.16, 7.4) @ RX(-.034) @ FACE, 1.15, "StonePale", .14)
    for i, w in enumerate((1.05, .8, 1.1, .6, .95)):                                                      # 새긴 글줄(읽을 수 없게 닳았다)
        bx(g, "StoneDark", (-.06, .1, 0, -.2, .05)[i], -1.27 + .014 * i, 5.0 - .55 * i, 2 * w, .12, .16, .03)
    for z, s in ((3.0, 1), (2.75, -1)):
        W.torus(g, "ClothRed", AT(0, 0, z) @ RX(.05 * s) @ Matrix.Diagonal((1.0, .73, 1, 1)), 1.92, .13, 28, 6)
    drop(g, "ClothRed", .5, 1.4, -1.5, 2.9, 1.9, 3)


def cairn(g):
    """순례자가 하나씩 얹은 돌: 납작한 돌 일곱 겹, 매어 둔 천. 높이 5.6"""
    z = -.3
    for i, (w, h, dx) in enumerate(((3.8, 1.3, 0), (3.1, .95, .16), (2.7, .8, -.18), (2.1, .85, .1), (1.6, .62, -.1), (1.15, .6, .06), (.7, .62, 0))):
        C.lump(g, ("StoneDark", "Stone", "StonePale", "Stone")[i % 4], AT(dx, .1 * dx, z + h / 2) @ RZ(i * 1.3), w / 2, w * .43, h * .58, i + 3, 26)
        z += h * .93
    W.torus(g, "ClothTeal", AT(.05, 0, 2.95), 1.12, .09, 22, 5)
    drop(g, "ClothTeal", .2, .8, -1.1, 2.95, 1.7, 1)


def pylon(h, seed, broke):
    def one(g):
        slab(g, "StoneDark", 0, 0, -3, 8.6, 8.6, 4.2, seed)
        z, w = 1.2, 6.6
        k = 0
        while z < h:                                                                                     # 켜켜이 쌓은 네모 기둥: 켜마다 색과 폭이 조금씩
            q = min(3.4 - .5 * (k % 3), h - z)
            m = ("Stone", "StonePale", "Stone", "StoneDark")[(k + seed) % 4]
            if broke and z + q >= h - .01:
                frag(g, "Stone", AT(.2, -.1, z) @ RZ(.04), w * .92, w * .9, q + 1.2, seed + 5, 9, .8)
            else:
                slab(g, m, 0, 0, z, w - .3 * (k % 2), w - .3 * (k % 2), q + .03, seed + k, 3)
            z, k = z + q, k + 1
        for s, ry in ((-1, 0), (1, PI)):
            sun(g, RZ(ry) @ AT(0, -w / 2 + .02, min(h * .62, 9.5)) @ FACE, 2.0, "StonePale", .2)
            for x in (-2.6, 2.6):
                L.transformed(g, RZ(ry), lambda t, x=x: bx(t, "StoneDark", x, -w / 2 - .05, 1.4, .42, .4, max(2, h - 4.5), .06))
        if not broke:
            slab(g, "StonePale", 0, 0, h, 8.2, 8.2, 1.3, seed + 9, 5)
            slab(g, "Stone", 0, 0, h + 1.25, 5.6, 5.6, 1.6, seed + 4, 5)
    one.__doc__ = "신전 길의 네모 기둥(높이 %g%s)" % (h, ", 부러짐" if broke else "")
    return one


def guide(g):
    """벽에 새긴 이정표(원점 = 벽 면·바닥): 테 두른 돌판 넷과 화살. 폭 34 · 높이 20"""
    slab(g, "StoneDark", 0, .4, -1, 35, 3.2, 3.2, 3)
    slab(g, "Stone", 0, .8, 2.1, 32.5, 2.2, 15.6, 6)
    slab(g, "StonePale", 0, .4, 17.5, 34.6, 3.4, 1.7, 8)
    for x in (-15.6, 15.6):
        K.fr(g, "StonePale", x, -.3, 2.1, 1.7, 1.5, 15.4)
    M = lambda x, z: AT(x, -.3, z) @ FACE  # noqa: E731
    for i, x in enumerate((-11.4, -3.8, 3.8, 11.4)):                                                       # 네 판: 물(마을) · 해(신전) · 바람(바람굴) · 등(휴식처)
        bx(g, "StoneDark", x, -.32, 4.6, 6.4, .3, 11.2, .08)
        for q in (-1, 1):
            bx(g, "StonePale", x + q * 3.2, -.42, 4.3, .5, .5, 11.8, .06)
            bx(g, "StonePale", x, -.42, 10.2 + q * 5.75, 6.9, .5, .5, .06)
    D = .3
    m = "StonePale"
    ribbon(g, m, M(-11.4, 0) @ AT(0, 0, D), [(0, 14.6), (-1.7, 12), (-1.5, 10.2), (0, 9.4), (1.5, 10.2), (1.7, 12), (0, 14.6)], [.05, .24, .3, .3, .3, .24, .05], .22)
    for k in range(2):
        ribbon(g, m, M(-11.4, 0) @ AT(0, 0, D), [(-2.2 + .73 * j, 8.4 - .7 * k + (.16 if j % 2 else -.16)) for j in range(7)], [.05, .16, .16, .16, .16, .16, .05], .18)
    sun(g, M(-3.8, 11.4) @ AT(0, 0, D), 2.5, m, .2)
    for k, (r, y) in enumerate(((1.5, 12.6), (1.1, 10.6), (.8, 8.9))):                                     # 바람: 끝이 말린 줄
        ribbon(g, m, M(3.8, 0) @ AT(0, 0, D), [(-2.4, y - r * .5), (0, y - r * .5), (1.4, y - .3), (1.5, y + r * .5), (.6, y + r * .7), (.3, y + .1)], [.05, .2, .22, .2, .16, .05], .2)
    ribbon(g, m, M(11.4, 0) @ AT(0, 0, D), [(-1.2, 8.6), (1.2, 8.6)], [.24, .24], .2)
    for s in (-1, 1):
        ribbon(g, m, M(11.4, 0) @ AT(0, 0, D), [(s * 1.1, 8.8), (s * 1.3, 10.6), (s * .9, 12.4), (0, 14.2)], [.2, .2, .2, .06], .2)
    ribbon(g, "ClothGold", M(11.4, 0) @ AT(0, 0, D), [(0, 9.2), (.1, 10.4), (0, 11.8)], [.3, .42, .03], .24)
    for x, a in ((-11.4, PI), (-3.8, -PI / 2), (3.8, 0), (11.4, PI / 2)):                                  # 가는 쪽: 화살
        for s in (-1, 1):
            ribbon(g, "ClothGold", M(x, 6.0) @ RZ(a) @ AT(0, 0, D), [(1.7, 0), (.5, s * .95)], [.26, .1], .22)
        ribbon(g, "ClothGold", M(x, 6.0) @ RZ(a) @ AT(0, 0, D), [(-1.8, 0), (1.5, 0)], [.18, .22], .22)


def niche(g):
    """벽을 파 새긴 작은 기도 자리(원점 = 벽 면·바닥): 기둥 둘 · 계단 머리 · 촛불과 그릇. 폭 11 · 높이 14"""
    slab(g, "StoneDark", 0, -1.0, -1, 11.6, 4.6, 2.4, 1)
    slab(g, "Stone", 0, -.8, 1.35, 9.6, 3.4, .9, 2)
    bx(g, "Shade", 0, .25, 2.2, 6.2, .5, 7.8, 0)
    for x in (-4, 4):
        bx(g, "Stone", x, -.2, 2.2, 2.0, 1.8, 7.8, .12)
        lathe(g, "StonePale", x, -1.1, 2.2, [(.8, 0), (.8, .4), (.62, .6), (.56, 1.0), (.5, 6.2), (.62, 6.5), (.8, 6.9), (.86, 7.6)], 16)
    for i, w in enumerate((10.6, 8.8, 6.6, 4.2)):
        slab(g, ("StonePale", "Stone")[i % 2], 0, -.4, 9.95 + 1.05 * i, w, 2.6 - .3 * i, 1.08, 10 + i, 3)
    sun(g, AT(0, -1.62, 11.4) @ FACE, 1.3, "ClothGold", .12)
    sun(g, AT(0, -.02, 6.4) @ FACE, 1.7, "Stone", .3)
    for i, (x, y, h) in enumerate(((-2.1, -1.2, .9), (-1.4, -1.7, .55), (1.6, -1.3, 1.1), (2.3, -1.8, .7), (.9, -1.9, .4))):
        lathe(g, "ClothCream", x, y, 2.24, [(.26, 0), (.22, .08), (.2, h), (.12, h - .04)], 12)
        lathe(g, "Flame", x, y, 2.24 + h, [(.03, 0), (.08, .1), (.02, .34)], 6)
    lathe(g, "Brass", -.3, -1.2, 2.24, [(.3, 0), (.34, .1), (.9, .36), (1.0, .56), (.9, .56), (.6, .26)], 22)
    g["LampPt"].box(0, -1.6, 4, .4, .4, .4)


def gate(g):
    """벽에 새긴 협곡의 문(원점 = 벽 면·바닥): 폭 58 · 높이 58. 닫힌 두 짝 문, 겹기둥, 계단 머리, 제니스의 표"""
    for i, (w, d) in enumerate(((40, 9), (36, 7), (32, 5))):
        slab(g, ("StoneDark", "Stone", "StonePale")[i], 0, -d / 2 + 1, -1 + 1.0 * i, w, d, 1.05, i)
    bx(g, "Stone", 0, .6, 2, 52, 2.4, 42, .3)                                                            # 바탕
    for s in (-1, 1):
        bx(g, "StoneDark", s * 23.6, -1.0, -1, 10.6, 5.2, 7.6, .4)
        bx(g, "Stone", s * 23.6, -.6, 6.5, 9.2, 4.2, 31.5, .3)
        for k in range(5):                                                                                # 모기둥 켜 줄눈
            bx(g, "StoneDark", s * 23.6, -.62, 11.6 + 5.4 * k, 9.3, 4.3, .34, .04)
        bx(g, "StonePale", s * 23.6, -1.0, 37.9, 10.8, 5.4, 2.6, .3)
        for x in (12.2, 16.4):                                                                            # 앞 기둥 둘씩
            slab(g, "StoneDark", s * x, -2.4, -.6, 4.2, 4.2, 4.4, int(x), 3)
            lathe(g, "StonePale", s * x, -2.4, 3.7, [(1.8, 0), (1.85, .5), (1.5, .9), (1.42, 1.6), (1.24, 25.2), (1.36, 25.6), (1.3, 26.0), (1.75, 27.4), (1.95, 28.6), (1.95, 29.2)], 22)
            for z in (4.6, 9.8, 28.6):
                W.torus(g, "ClothGold" if z < 9 else "Stone", AT(s * x, -2.4, z + 1.2), 1.46, .14, 24, 6)
            slab(g, "Stone", s * x, -2.4, 32.8, 4.4, 4.2, 1.2, int(x) + 3, 2)
    bx(g, "Shade", 0, -.7, 2.6, 17.6, .8, 27, 0)
    for s in (-1, 1):                                                                                     # 문 두 짝: 널과 놋쇠 띠
        for i in range(4):
            board(g, ("Timber", "TimberDark")[i % 2], AT(s * (1.12 + 2.08 * i), -1.3, 15.2) @ RY(PI / 2), 25.0, 2.04, .7, i + 5, 4)
        for z in (5.4, 12.6, 19.8, 26.0):
            bx(g, "Brass", s * 4.3, -1.72, z, 8.3, .24, 1.0, .05)
            for i in range(5):
                ball(g, "Brass", s * (.8 + 1.72 * i), -1.9, z + .5, .3, seg=8)
        C.tube(g, "Brass", I4, [(s * 1.7 + 1.0 * math.cos(a), -2.1 - .15 * math.sin(a / 2), 10.6 + 1.0 * math.sin(a)) for a in (2 * PI * k / 16 for k in range(17))], .16, .16, 7)
    for i in range(9):                                                                                    # 문 위 반달 아치
        a = PI * (i + .5) / 9
        bx(g, ("StonePale", "Stone")[i % 2], 9.7 * math.cos(a), -1.3, 27.4 + 6.2 * math.sin(a), 2.5, 2.4, 3.3, .1, ry=PI / 2 - a)
    slab(g, "Stone", 0, -1.9, 34, 41, 4.6, 2.2, 12, 5)
    for i in range(17):                                                                                   # 처마 이
        bx(g, "StonePale", -18.4 + 2.3 * i, -3.9, 34.5, 1.1, .9, 1.4, .06)
    slab(g, "StonePale", 0, -2.0, 36.1, 43, 5.4, 1.5, 13, 5)
    for i, (w, h) in enumerate(((53, 4.4), (43, 4.0), (33, 3.7), (23, 3.4), (13, 3.2))):                   # 계단꼴 머리
        z = 40.4 + sum((4.4, 4.0, 3.7, 3.4)[:i])
        slab(g, ("Stone", "StonePale", "Stone")[i % 3], 0, .2, z, w, 3.4 - .3 * i, h + .05, 20 + i, 5)
        bx(g, "StoneDark", 0, -1.35 + .15 * i, z + h - .7, w + .6, .8, .55, .06)
    sun(g, AT(0, -1.55, 45.4) @ FACE, 6.6, "ClothGold", .5)
    for x in (-23.6, 23.6):
        sun(g, AT(x, -2.72, 27) @ FACE, 3.2, "StonePale", .3)


# ---------------------------------------------------------------- 벼랑 집 · 다리
def hole(g, x, z, w, h, shut=None, seed=0):
    """벽에 판 창: 어두운 속 · 돌 테 · 인방. shut = 반쯤 닫힌 덧문"""
    bx(g, "Shade", x, -.02, z, w, .5, h, 0)
    for s in (-1, 1):
        bx(g, "StonePale", x + s * (w / 2 + .3), -.25, z - .2, .7, 1.0, h + .3, .08)
    bx(g, "Timber", x, -.4, z + h, w + 2.2, 1.2, .7, .08)
    slab(g, "Stone", x, -.45, z - .75, w + 2.0, 1.7, .7, seed, 3)
    if shut:
        for k in (-1, 0, 1):
            board(g, "Timber", AT(x + shut * (w * .28) + k * w * .16, -.62, z + h / 2) @ RY(PI / 2), h - .1, w * .15, .16, seed + k, 1)
        bx(g, "TimberDark", x + shut * w * .28, -.76, z + h * .66, w * .5, .14, .3, .02)


def balcony(g, x, z, w, d, seed=0):
    """벽에서 내민 나무 난간 마루"""
    n = round(w / 3.4)
    for i in range(n + 1):
        q = x - w / 2 + w * i / n
        limb(g, "TimberDark", [(q, .8, z - .3), (q, -d - .5, z - .3)], [.28, .24], 9, .03, i + seed, 2)
        C.tube(g, "Timber", I4, [(q, .1, z - 3.0), (q, -d * .72, z - .45)], .17, .15, 7)
        limb(g, "Timber", [(q, -d, z), (q, -d, z + 3.5)], [.17, .15], 8, .03, i, 2)
    for i in range(round(d / 1.1)):
        plank(g, "Timber" if i % 2 else "TimberDark", (x - w / 2 - .3, -.5 - 1.1 * i, z + .1), (x + w / 2 + .3, -.5 - 1.1 * i, z + .1), 1.0, .22, i + seed)
    for q in (1.7, 3.4):
        plank(g, "Timber", (x - w / 2 - .4, -d, z + q), (x + w / 2 + .4, -d, z + q), .3, .22, seed + int(q))


def ladder(g, x, y, z0, z1, lean=.0):
    for s in (-.85, .85):
        limb(g, "Timber", [(x + s, y - lean, z0), (x + s * .92, y, z1)], [.17, .14], 8, .03, s, 3)
    n = int((z1 - z0) / 1.3)
    for i in range(1, n):
        q = i / n
        C.tube(g, "TimberDark", I4, [(x - 1.1, y - lean * (1 - q) - .05, z0 + (z1 - z0) * q), (x + 1.1, y - lean * (1 - q) - .05, z0 + (z1 - z0) * q)], .1, .1, 6)


def cliff_a(g):
    """벼랑 집 A(원점 = 벽 면·아래 끝): 폭 34 · 높이 34. 두 층 굴방, 마루, 사다리, 빨래"""
    hole(g, -9, 5, 4.6, 7.4, None, 1)
    hole(g, 1, 7.4, 3.4, 4.2, 1, 2)
    hole(g, 10, 6.6, 3.8, 4.8, -1, 3)
    hole(g, -4, 21.5, 4.4, 6.8, None, 4)
    hole(g, 7.4, 23.4, 3.4, 4.2, 1, 5)
    hole(g, -13.4, 23, 2.8, 3.4, None, 6)
    balcony(g, -2.4, 4.6, 26, 5.2, 1)
    balcony(g, 1.6, 21.0, 20, 4.8, 9)
    ladder(g, 7.2, -3.1, 4.8, 21.8, 1.1)
    for x0, x1, m, h in ((-9.8, -6.6, "ClothRed", 5.4), (3.4, 6.0, "ClothCream", 4.2)):
        drop(g, m, x0, x1, -5.05 if x0 > 0 else -5.45, 24.3 if x0 > 0 else 7.9, h, x0, "ClothGold")
    jar(g, -13.4, -2.2, 4.85, 1.0, 2.8, 1)
    jar(g, 9.2, -2.0, 21.25, .9, 2.4, 2, "ClayDark")
    chain(g, "Brass", (-4, -4.6, 20.4), (-4, -4.6, 18), 0, .26, .04)
    lantern(g, -4, -4.6, 15.7, 1.0)


def cliff_b(g):
    """벼랑 집 B: 폭 30 · 높이 44. 세 층 굴창과 도르래, 매단 바구니"""
    for i, (x, z, w, h, s) in enumerate(((-8.6, 4, 3.6, 5, -1), (0, 3, 4.6, 7, None), (9, 5, 3.2, 4, 1), (-5, 18.6, 4.4, 6.6, None), (6.4, 19.6, 3.4, 4.4, -1), (-10.4, 32, 3, 3.8, None), (0, 31.4, 4.4, 6.4, None), (9.4, 33, 3, 3.6, 1))):
        hole(g, x, z, w, h, s, i)
    balcony(g, -4, 18.0, 15, 4.8, 3)
    balcony(g, 2, 30.8, 18, 4.6, 5)
    ladder(g, -9.4, -3.0, 18.2, 31.6, 1.0)
    for x in (9.0,):                                                                                      # 도르래 팔
        limb(g, "Timber", [(x, 1, 40.4), (x, -7.4, 41.4)], [.36, .28], 10, .03, 2, 3)
        C.tube(g, "Timber", I4, [(x, .2, 36.6), (x, -4.8, 40.7)], .22, .2, 7)
        W.torus(g, "Iron", AT(x, -7, 40.5) @ RY(PI / 2), .7, .16, 18, 6)
        C.tube(g, "Rope", I4, [(x, -7.7, 40.5), (x, -7.7, 14)], .08, .08, 5)
        lathe(g, "Rope", x, -7.7, 10.2, [(1.0, 0), (1.3, .2), (1.6, 1.8), (1.66, 2.2), (1.5, 2.2), (1.3, 1.9)], 18)
        for a in (0, PI / 2, PI, 3 * PI / 2):
            C.tube(g, "Rope", I4, [(x + 1.55 * math.cos(a), -7.7 + 1.55 * math.sin(a), 12.3), (x, -7.7, 14.4)], .06, .06, 5)
    drop(g, "ClothTeal", -9.8, -6.4, -5.0, 21.2, 5.6, 2, "ClothCream")
    drop(g, "ClothRed", 4.6, 7.4, -4.8, 34.0, 4.8, 5)
    jar(g, 6.6, -2, 31.05, 1.0, 2.7, 3)
    chain(g, "Brass", (-5, -4.4, 30.2), (-5, -4.4, 28.2), 0, .26, .04)
    lantern(g, -5, -4.4, 25.9, 1.0)


def rope_bridge(g):
    """벽에서 벽으로 건너는 줄다리(길이 110, 원점 = 두 끝 가운데 높이): 처짐 9, 널 폭 6. 사람은 안 다닌다(배경)"""
    n = 56
    P = W.sag((-55, 0, 0), (55, 0, 0), 9, n)
    for y in (-3, 3):
        C.tube(g, "Rope", I4, [p + V((0, y, 0)) for p in P], .2, .2, 7)
        Q = W.sag((-55, y * 1.12, 4.8), (55, y * 1.12, 4.8), 8.4, n)
        C.tube(g, "Rope", I4, Q, .16, .16, 7)
        for i in range(1, n, 2):
            C.tube(g, "Rope", I4, [P[i] + V((0, y, 0)), Q[i]], .07, .07, 5)
    rnd = random.Random(4)
    for i in range(1, n):
        if i in (13, 14, 31, 44):                                                                         # 빠진 널
            continue
        p = P[i]
        board(g, ("Timber", "TimberDark", "Timber")[i % 3], AT(p.x, p.y, p.z + .2) @ RY(-math.atan2(P[min(n, i + 1)].z - P[i - 1].z, P[min(n, i + 1)].x - P[i - 1].x)) @ RZ(PI / 2 + rnd.uniform(-.05, .05)), 7.0, 1.5, .26, i, 1)
    for i, m, h in ((9, "ClothRed", 6), (17, "ClothGold", 4.4), (25, "ClothCream", 7.5), (35, "ClothTeal", 5), (41, "ClothRed", 6.6), (49, "ClothGold", 4.6)):
        p = P[i]
        drop(g, m, p.x - 1.3, p.x + 1.3, -3.2, p.z, h, i, "ClothCream" if i % 2 else None)


# ---------------------------------------------------------------- 풀
def bush(g):
    """마른 떨기나무"""
    shrub(g, 0, 0, 0, 3.4, 3, .92)
    shrub(g, 1.3, .5, 0, 2.3, 8, .8)


KIT = dict(Lantern_Post=lantern_post, Lantern_Hang=lantern_hang, Lantern_Floor=lantern_floor, Jar_Stand=jar_stand, Jar_Big=jar_big, Jars_Row=jars_row, Canopy=canopy, Mat_Set=mat_set, Bedroll=bedroll, Pack_Pile=pack_pile,
           Tent_Low=tent_low, Hearth=hearth, Cloth_Span=cloth_span, Banner=banner, Waystone=waystone, Cairn=cairn, Pylon_High=pylon(24, 1, False), Pylon_Mid=pylon(15, 2, True), Pylon_Low=pylon(7.5, 3, True),
           Guide=guide, Niche=niche, Gate=gate, Cliff_A=cliff_a, Cliff_B=cliff_b, Rope_Bridge=rope_bridge, Bush=bush)
PREFIX = {"D%02d" % (i + 1): "Z_" + n for i, n in enumerate(KIT)}
HERE = os.path.dirname(os.path.abspath(__file__))


def sheet(names):
    """틀을 한 줄에 여섯씩 늘어놓고 작업대 그림으로 한 장"""
    import bpy
    L.clear_scene()
    x = y = row = 0.0
    lo, hi = [], []
    for n in names or KIT:
        g = R.G("X%02d" % len(lo))
        KIT[n](g)
        mine, _ = K.finish(g)
        v = [q.co for o in mine for q in o.data.vertices]
        a, b = [min(q[i] for q in v) for i in range(3)], [max(q[i] for q in v) for i in range(3)]
        k = 20 / max(b[0] - a[0], b[2] - a[2], 8)
        if x + 24 > 150:
            x, y = 0, y + 1
        for o in mine:
            o.matrix_world = AT(x + 12, 0, -y * 25) @ Matrix.Scale(k, 4) @ RX(.16) @ RZ(.5) @ AT(-(a[0] + b[0]) / 2, -(a[1] + b[1]) / 2, -a[2])
        x += 24
        lo.append(n)
    s = bpy.context.scene
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    s.collection.objects.link(cam)
    h = (y + 1) * 25
    cam.data.type, cam.data.ortho_scale, cam.data.clip_end, cam.data.sensor_fit = "ORTHO", 146, 2000, "HORIZONTAL"
    cam.location, cam.rotation_euler = (72, -400, 22 - h / 2), (PI / 2, 0, 0)
    s.camera, s.render.engine = cam, "BLENDER_WORKBENCH"
    s.display.shading.light, s.display.shading.color_type, s.display.shading.show_cavity, s.display.shading.show_shadows = "STUDIO", "MATERIAL", True, True
    s.render.resolution_x, s.render.resolution_y = 1900, int(1900 * h / 146)
    s.render.filepath = os.path.join(HERE, "render", globals().get("SHEET", "canyon_kit.png"))
    bpy.ops.render.render(write_still=True)


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if a[:1] == ["sheet"]:
        sheet(a[1:])
    else:
        K.ship(KIT, PREFIX, "Z_", "CanyonKit", a)
    print("done")


if __name__ == "__main__":
    main()
