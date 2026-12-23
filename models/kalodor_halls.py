# -*- coding: utf-8 -*-
"""kalodor_halls.py — 큰 건물 넷(신전·바실리카·목욕장·황궁)의 실내 꾸밈. build_kalodor.py 가 불러 쓴다. (2026-12-24, 회사/지시/지열_큰실내.md)

벽면 좌표 = (가로, 높이, 튀어나옴). wm(x, y, z, 바라봄) 이 그 자리를 준다. 벽화는 얇은 색판을 켜켜이 얹은 돋을새김(그림 파일 없음).
불꽃은 Flame·FlameCore, 숯은 Coal. 사람·짐승 모양은 없다. 단위 스터드, 블렌더 (x, y, z) = 로블록스 (-x, z, y)."""
import math

from mathutils import Matrix, Vector

import kalodor_relics as C
import kalodor_street as K
import hanok_lib as L  # noqa: E402
import kalodor_wares as W
from kalodor_furn import ball, bx, lathe, rod
from kalodor_relics import RX, RY, RZ, S as SC, T as AT

PI, TAU, V, I4 = math.pi, math.pi * 2, Vector, Matrix()
FACE = {"-y": 0, "+x": PI / 2, "+y": PI, "-x": -PI / 2}
DOWN = RX(PI)                                            # 천장: 튀어나옴 = 아래


def wm(x, y, z, face):
    """벽면 자리. face = 벽이 바라보는 쪽"""
    return C.front(x, y, z, FACE[face])


# ---------------------------------------------------------------- 도형(벽면 좌표)
def pnl(g, m, M, x, y, w, h, t, b=.02, z=0.0):
    """네모판: 가운데 (x, y), 두께 t, 앞 모서리를 b 만큼 접는다"""
    q = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    K.hexa(g, m, [M @ V((x + a * w / 2, y + c * h / 2, z - .05)) for a, c in q], [M @ V((x + a * (w / 2 - b), y + c * (h / 2 - b), z + t)) for a, c in q])


def cut(g, m, M, pts, z, t=.04):
    """오려 붙인 색판(둘레 점)"""
    C.loft(g, m, M, [[V((*p, z - .06)) for p in pts], [V((*p, z + t)) for p in pts]])


def disc(g, m, M, x, y, r, z, t=.04, n=24, ry=None):
    cut(g, m, M, [(x + r * math.cos(TAU * i / n), y + (ry or r) * math.sin(TAU * i / n)) for i in range(n)], z, t)


def hoop(g, m, M, x, y, r, t, z, seg=28, flat=.6):
    W.torus(g, m, M @ AT(x, y, z) @ SC(1, 1, flat), r, t, seg, 6)


FLAM = [(0, 0), (.56, .06), (.84, .34), (1.0, .98), (.74, .74), (.66, 1.52), (.42, .98), (.3, 1.3), (.12, 2.1), (-.06, 1.5), (-.26, 1.02), (-.44, .98), (-.62, 1.6), (-.72, .86), (-1.0, 1.02), (-.84, .34), (-.56, .06)]


def flam(g, m, M, s, h=.05):
    """납작한 불꽃 무늬(높이 2.1 s, 밑 가운데가 원점). 큰 문장은 K.blaze"""
    P = C.curve([(*p, 0) for p in FLAM + FLAM[:1]], 2)[:-1]
    cut(g, m, M, [(q.x * s, q.y * s) for q in P], 0, h)


def stroke(g, m, M, pts, r, z, r1=None, n=3, seg=5):
    C.tube(g, m, M, C.curve([(x, y, z) for x, y in pts], n), r, r if r1 is None else r1, seg)


def vase(g, m, M, x, y, z, prof, flat=.3, seg=16):
    """벽에 반쯤 묻힌 돌림꼴"""
    W.turn(g, m, M @ AT(x, y, z) @ SC(1, 1, flat) @ RX(-PI / 2), prof, seg)


def run(g, m, M, x0, x1, y, prof, e0=0, e1=0):
    """벽을 따라 뻗은 쇠시리. prof = [(내밂, 높이)…] 아래부터. e = 끝 꺾임(+1 바깥 귀, -1 안쪽 귀)"""
    P = [*prof, (-.1, prof[-1][1]), (-.1, prof[0][1])]
    C.loft(g, m, M, [[V((x0 - e0 * o, y + h, o)) for o, h in P], [V((x1 + e1 * o, y + h, o)) for o, h in P]])


CROWN = [(.1, 0), (.1, .16), (.22, .24), (.3, .42), (.3, .5), (.62, .56), (.62, .8), (.7, .84), (.86, 1.06), (.86, 1.16), (0, 1.2)]
RAIL = [(.04, 0), (.1, .05), (.1, .15), (.2, .24), (.3, .28), (.3, .42), (.2, .48), (.02, .52)]
BASE = [(.34, 0), (.34, .72), (.26, .8), (.28, .88), (.26, .96), (.14, 1.06), (.12, 1.2), (0, 1.24)]
ARCHI = [(.12, 0), (.12, .42), (.18, .45), (.18, .9), (.24, .93), (.24, 1.3), (.36, 1.4), (.36, 1.52), (0, 1.54)]


def rose(g, m, M, r, n=6, mid=None):
    """작은 꽃 장식(멀리 보는 줄 장식용)"""
    for i in range(n):
        C.leaf(g, m, M @ RZ(TAU * i / n) @ AT(r * .16, 0, .02) @ RY(-.16), r * .86, r * .56, r * .05, .1, 3)
    cut(g, mid or m, M, [(r * .26 * math.cos(TAU * i / 8), r * .26 * math.sin(TAU * i / 8)) for i in range(8)], 0, r * .26)


def vine(g, m, M, w, h, n=3, r=.045, fruit=None, leafm=None):
    """물결치는 덩굴: 굽이마다 잎 하나와 송이 하나, 말린 덩굴손"""
    f = lambda t: V(((t - .5) * w, math.sin(t * n * PI) * h * .26, r))
    C.tube(g, m, M, [f(i / (n * 6)) for i in range(n * 6 + 1)], r, r * .7, 5)
    for i in range(n):
        s = 1 if i % 2 == 0 else -1
        p = f((i + .5) / n)
        for a, k in ((0, 1), (.95, .8), (-.95, .8)):
            C.leaf(g, leafm or m, M @ AT(p.x - h * .04, p.y - s * h * .06, r) @ RZ(-s * PI / 2 + a), h * .42 * k, h * .2 * k, h * .014, .12, 3)
        q = h * .06
        for j, k in enumerate((3, 2, 1)):
            for e in range(k):
                ball(g, fruit or m, *(M @ V((p.x + w / n * .3 + (e - (k - 1) / 2) * q * 1.8, s * h * .12 - j * q * 1.6 * s, q * .5))), q, seg=6)
        e = f((i + .06) / n)
        C.tube(g, m, M @ AT(e.x, e.y + s * h * .2, r), C.spiral(h * .13, h * .03, 1.2, 9, -PI / 2 * s, s), r * .6, r * .35, 4)


def leafup(g, m, M, w, h, nv=8, curl=.3, t=.05):
    """세운 아칸서스 잎: 톱니 가장자리, 끝이 앞(+z)으로 젖혀진다. w = 반 폭"""
    q = lambda u, v: V((u * w * (.5 + .5 * math.sin(PI * v ** .8) - .28 * v ** 3) * (1 - .22 * (round(v * nv) % 2)), h * (v - .1 * v ** 6), .05 * v - .07 * abs(u) + curl * v ** 5))
    W.sheet(g, m, lambda a, b: M @ q(a * 2 - 1, b), 4 if nv > 6 else 2, nv, t)


def corin(g, m, x, y, z, r, h, fine=True):
    """코린트 머리: 종 몸 · 아칸서스 두 줄 · 귀마다 말린 소용돌이 · 오목한 판"""
    lathe(g, m, x, y, z, [(r * .98, 0), (r * 1.08, h * .03), (r * .96, h * .09), (r * .95, h * .5), (r * 1.28, h * .84), (r * 1.2, h * .87)], 20)
    for hh, o, w in ((.42, 0, .8), (.66, .5, .8)):
        for i in range(8):
            leafup(g, m, AT(x, y, z) @ RZ(TAU * (i + o) / 8) @ C.front(0, -r * (1.0 + .06 * (o == 0)), h * .08), r * w * .52, h * hh, 8 if fine else 6, r * .3, r * .05)
    for i in range(4):
        M = AT(x, y, z) @ RZ(PI / 2 * i + PI / 4)
        P = [(.95, .46), (1.16, .68), (1.4, .81), (1.53, .78), (1.5, .69), (1.41, .69), (1.43, .75)]
        C.tube(g, m, M, C.curve([(r * a, 0, h * b) for a, b in P], 2), r * .15, r * .06, 6)
        rose(g, m, AT(x, y, z) @ RZ(PI / 2 * i) @ C.front(0, -r * 1.14, h * .92), r * .26, 6)
    rings = []
    for o, hh in ((1.2, .85), (1.28, .9), (1.28, .94), (1.36, .96), (1.36, 1)):
        rings.append([(x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a), z + h * hh)
                      for a in (PI / 2 * i for i in range(4)) for u in (-1, -.6, -.2, .2, .6) for px, py in ((r * o * (1 - .13 * (1 - u * u)), u * r * o * .98),)])
    C.loft(g, m, I4, rings)


def dentils(g, m, M, x0, x1, y, h=.3, w=.3, d=.3, gap=.24):
    n = max(1, round((x1 - x0) / (w + gap)))
    for i in range(n):
        pnl(g, m, M, x0 + (i + .5) * (x1 - x0) / n, y, w, h, d, 0)


def eggs(g, m, M, x0, x1, y, r=.13, step=.46):
    """알 무늬 줄"""
    n = max(1, round((x1 - x0) / step))
    for i in range(n):
        x = x0 + (i + .5) * (x1 - x0) / n
        q = lambda k, z: [V((x + r * k * math.cos(TAU * e / 8), y + r * 1.5 * k * math.sin(TAU * e / 8) - r * .3 * z, z)) for e in range(8)]
        C.loft(g, m, M, [q(1, -.05), q(.92, r * .5), q(.4, r)])


def fan(g, m, M, x, y, z, s, a=PI / 2, n=5, spread=1.9):
    """부챗살 잎(팔메트)"""
    for i in range(n):
        q = (i - (n - 1) / 2) / max(1, n - 1)
        C.leaf(g, m, M @ AT(x, y, z) @ RZ(a + q * spread), s * (1 - .9 * q * q), s * .26, s * .04, .06, 4)
    disc(g, m, M, x, y, s * .13, z, s * .1, 10)


def palmettes(g, m, M, x0, x1, y, z, s, step):
    """팔메트와 봉오리가 번갈아 서고 밑을 소용돌이 줄이 잇는다"""
    n = max(1, round((x1 - x0) / step))
    for i in range(n):
        x = x0 + (i + .5) * (x1 - x0) / n
        if i % 2:
            fan(g, m, M, x, y, z, s * .72, n=3, spread=.8)
        else:
            fan(g, m, M, x, y, z, s, n=5)
        if i < n - 1:
            q = (x1 - x0) / n
            stroke(g, m, M, [(x + q * .12, y), (x + q * .5, y - s * .16), (x + q * .88, y)], s * .04, z)


def swag(g, M, x0, x1, y, drop, z, k=0, tie="FabricGold", s=.3, leafm="Herb", fruit=("Porphyry", "FabricGold", "Terracotta")):
    """꽃줄: 잎이 겹친 줄에 열매, 양 끝은 띠로 묶어 늘어뜨린다"""
    n = max(6, round(math.hypot(x1 - x0, drop * 2) / (s * .62)))
    f = lambda t: ((x0 + (x1 - x0) * t), y - drop * 4 * t * (1 - t))
    for i in range(n):
        t = (i + .5) / n
        p, q = f(t), f(t + .01)
        a, fat = math.atan2(q[1] - p[1], q[0] - p[0]), .8 + .5 * math.sin(PI * t)
        for e in (-1, 1):
            C.leaf(g, leafm if (i + k) % 4 else "Garden", M @ AT(*p, z + .02) @ RZ(a + e * .55), s * fat, s * .42 * fat, .02, .16, 3)
        if (i + k) % 3 == 1:
            ball(g, fruit[(i + k) % len(fruit)], *(M @ V((p[0], p[1], z + .06))), s * .27 * fat, seg=6)
    for x, e in ((x0, -1), (x1, 1)):
        disc(g, tie, M, x, y, s * .34, z, .1, 10)
        for b, l in ((e * .12, 1.5), (-e * .16, 1.1)):
            stroke(g, tie, M, [(x, y), (x + b, y - l * s), (x + b * .4, y - l * s * 2), (x + b * 1.6, y - l * s * 2.8)], s * .09, z + .02, s * .05)


def stalk(g, M, x, y0, y1, z, k=0, m="FabricGold", leafm="Herb"):
    """벽화 가장자리의 가느다란 촛대 기둥"""
    cut(g, m, M, [(x - .05, y0), (x + .05, y0), (x + .035, y1), (x - .035, y1)], z, .05)
    vase(g, m, M, x, y0, z, [(.34, 0), (.34, .08), (.14, .2), (.1, .5), (.2, .62), (.06, .74)], .3, 10)
    n = max(2, round((y1 - y0 - 1) / 1.5))
    for i in range(n):
        y = y0 + 1.1 + (y1 - y0 - 1.5) * i / n
        vase(g, m, M, x, y, z, [(.05, 0), (.15, .1), (.05, .22)], .4, 6)
        for e in (-1, 1):
            if (i + k) % 2:
                stroke(g, m, M, [(x, y + .15), (x + e * .26, y + .3), (x + e * .3, y + .56), (x + e * .16, y + .5)], .028, z + .02, n=2, seg=4)
            else:
                C.leaf(g, leafm, M @ AT(x, y + .12, z + .02) @ RZ(PI / 2 - e * .8), .46, .17, .015, .1, 3)
    fan(g, m, M, x, y1, z, .34, n=3, spread=1.2)


# ---------------------------------------------------------------- 벽화 주제: 가운데 원점, 대략 폭 3.6 높이 4.6(s = 1)
def t_tripod(g, M, z, c):
    """세발 화로"""
    for e in (-1, 0, 1):
        stroke(g, "FabricGold", M, [(e * .72, .3), (e * .92, -.4), (e * .74, -1.3), (e * 1.02, -2.1), (e * 1.22, -2.14)], .075, z + .03 + .03 * (e == 0), .06)
    for y, w in ((-.5, .86), (-1.5, .8)):
        stroke(g, "FabricGold", M, [(-w, y), (0, y - .1), (w, y)], .045, z + .05)
    vase(g, "Bronze", M, 0, .1, z, [(.3, 0), (.7, .12), (1.06, .42), (1.16, .7), (1.24, .72), (1.24, .84), (1.0, .84)], .22, 20)
    for x in (-.8, -.4, 0, .4, .8):
        disc(g, "FabricGold", M, x, .56, .09, z + .2, .06, 8)
    flam(g, "Copper", M @ AT(0, .8, z), .62, .1)
    flam(g, "FabricGold", M @ AT(0, .86, z + .07), .34, .08)


def t_volcano(g, M, z, c):
    """작은 풍경: 바다 건너 불 뿜는 산과 신전"""
    pic(g, M, z, 3.7, 3.7, "FabricBlue")
    z += .13
    for i, (x, y, r) in enumerate(((.22, 1.0, .3), (.5, 1.24, .38), (.98, 1.36, .4), (1.36, 1.26, .3), (.14, .74, .2))):
        disc(g, "Ash" if i % 2 else "MarbleDark", M, x, y, r, z, .02 + .008 * i, 14)
    cut(g, "BasaltLight", M, [(-1.8, -.5), (-1.1, -.1), (-.5, .42), (-.18, .7), (.2, .72), (.5, .3), (1.1, -.16), (1.8, -.5)], z, .07)
    cut(g, "Porphyry", M, [(.02, .66), (.2, .7), (.5, .3), (1.1, -.16), (1.8, -.5), (.5, -.5), (.24, .1)], z + .05, .04)
    for P in ([(-.1, .7), (-.2, .3), (-.42, -.1), (-.46, -.48)], [(.06, .7), (.12, .36), (.02, .0), (.16, -.4)]):
        stroke(g, "Copper", M, P, .045, z + .08, .02)
    cut(g, "Verdigris", M, [(-1.8, -1.0), (1.8, -1.0), (1.8, -.46), (-1.8, -.46)], z, .09)
    for x, y, l in ((-1.0, -.66, .5), (.2, -.74, .7), (1.1, -.62, .4), (-.3, -.88, .4)):
        cut(g, "Plaster", M, [(x - l / 2, y), (x, y - .03), (x + l / 2, y), (x, y + .03)], z + .08, .02)
    cut(g, "Garden", M, [(-1.8, -1.8), (1.8, -1.8), (1.8, -1.24), (.9, -1.06), (0, -1.12), (-1, -.92), (-1.8, -1.0)], z, .13)
    for i in range(4):
        pnl(g, "Plaster", M, -1.28 + .24 * i, -.72, .09, .5, .1, .01, z + .1)
    cut(g, "Plaster", M, [(-1.42, -.46), (-.42, -.46), (-.42, -.4), (-.92, -.16), (-1.42, -.4)], z + .1, .09)
    pnl(g, "Plaster", M, -.92, -1.0, 1.1, .1, .11, .01, z + .1)
    for x, y, r in ((.5, -1.1, .2), (.8, -1.2, .16), (1.4, -1.24, .22), (-1.6, -1.1, .16)):
        disc(g, "Herb", M, x, y, r, z + .12, .05, 10, r * 1.5)


def pic(g, M, z, w, h, sky):
    """벽화 속 작은 그림판: 검은 테 + 금줄 + 바탕"""
    pnl(g, "Soot", M, 0, 0, w + .36, h + .36, .05, .02, z)
    pnl(g, sky, M, 0, 0, w, h, .12, .01, z)
    C.frame(g, "FabricGold", M @ AT(0, 0, z + .06), w + .16, h + .16, .1, .12)


def t_wreath(g, M, z, c):
    C.wreath(g, "FabricGold", M @ AT(0, .1, z + .04), 1.36, 9, tie=c)
    flam(g, "Copper", M @ AT(0, -.62, z), .72, .11)
    flam(g, "FabricGold", M @ AT(0, -.5, z + .08), .4, .07)


def t_torches(g, M, z, c):
    """엇갈린 횃불 둘과 띠"""
    for e in (-1, 1):
        T = M @ AT(0, -.5, z + .06 * (e > 0)) @ RZ(e * .5)
        vase(g, "FabricGold", T, 0, -1.7, .02, [(.05, 0), (.13, .06), (.09, .2), (.13, 1.1), (.1, 1.16), (.16, 2.2), (.13, 2.26), (.24, 2.8), (.36, 2.96), (.36, 3.06)], .5, 10)
        for i in range(4):
            stroke(g, c, T, [(-.14, -1.3 + .5 * i), (0, -1.2 + .5 * i), (.15, -1.1 + .5 * i)], .04, .09)
        flam(g, "Copper", T @ AT(0, 1.3, .02), .44, .1)
    for e in (-1, 1):
        stroke(g, c, M, [(0, -.5), (e * .5, -.3), (e * .62, -.66), (e * .16, -.62), (e * .5, -1.3), (e * .8, -1.7)], .06, z + .16, .04)
    disc(g, "FabricGold", M, 0, -.52, .2, z + .1, .12, 12)


def t_lamp(g, M, z, c):
    """사슬에 매단 등잔"""
    for e in (-1, 0, 1):
        for i in range(9):
            t = i / 9
            hoop(g, "FabricGold", M, e * .95 * t, 2.1 - 2.0 * t, .085, .024, z + .03, 8, .6)
    disc(g, "FabricGold", M, 0, 2.2, .16, z, .1, 12)
    vase(g, "Bronze", M, 0, -.72, z, [(.12, 0), (.2, .06), (.16, .16), (.7, .42), (1.06, .74), (1.12, .84), (.9, .9)], .24, 18)
    for e in (-1, 1):
        stroke(g, "Bronze", M, [(e * .8, .0), (e * 1.3, .1), (e * 1.42, .3)], .1, z + .05, .08)
        flam(g, "Copper", M @ AT(e * 1.42, .32, z), .26, .09)
    fan(g, "FabricGold", M, 0, -.78, z, .7, -PI / 2, 5, 1.7)


def t_sun(g, M, z, c):
    """불의 해: 검은 하늘 원판 위로 물결치는 빛살"""
    k = "Soot" if c != "Soot" else "PlasterRed"
    disc(g, k, M, 0, 0, 1.75, z, .05, 36)
    hoop(g, "FabricGold", M, 0, 0, 1.75, .07, z + .05, 36)
    for i in range(16):
        L_ = 1.62 if i % 2 else 1.3
        K.ribbon(g, "FabricGold" if i % 2 else "Terracotta", M @ AT(0, 0, z + .05) @ RZ(TAU * i / 16), [(.66, 0), (.66 + (L_ - .66) * .3, .07), (.66 + (L_ - .66) * .65, -.07), (L_, .04)], [.15, .15, .1, .01], .07)
    disc(g, "FabricGold", M, 0, 0, .74, z + .05, .07, 28)
    disc(g, k, M, 0, 0, .6, z + .1, .05, 28)
    flam(g, "Terracotta", M @ AT(0, -.42, z + .15), .46, .05)
    flam(g, "FabricGold", M @ AT(0, -.4, z + .2), .26, .05)


def t_forge(g, M, z, c):
    """대장장이 신의 연장: 모루 위에 엇갈린 망치와 집게"""
    cut(g, "BasaltLight", M, [(-.5, -1.9), (.5, -1.9), (.4, -1.6), (.2, -1.3), (.3, -.95), (1.1, -.9), (1.1, -.6), (-.7, -.6), (-1.3, -.72), (-.6, -1.0), (-.3, -1.1), (-.2, -1.3), (-.4, -1.6)], z, .12)
    T = M @ AT(0, .5, z + .04) @ RZ(.62)
    pnl(g, "WoodLight", T, 0, -.1, .16, 2.6, .09, .03)
    cut(g, "Iron", T, [(-.6, 1.0), (.5, 1.0), (.62, 1.1), (.62, 1.5), (.5, 1.6), (-.6, 1.6), (-.72, 1.3)], .04, .12)
    T = M @ AT(0, .5, z + .14) @ RZ(-.62)
    for e in (-1, 1):
        stroke(g, "Iron", T, [(e * .22, -1.4), (e * .14, -.4), (0, .3), (-e * .24, .8), (-e * .08, 1.4)], .06, .03)
    disc(g, "FabricGold", T, 0, .3, .11, .03, .1, 10)
    for x, y, r in ((-1.2, -.1, .07), (1.3, .1, .06), (-.6, -.2, .05), (.8, -.24, .07), (1.0, .62, .05), (-1.4, .5, .06)):
        cut(g, "Copper", M, [(x - r, y), (x, y - r * 1.8), (x + r, y), (x, y + r * 1.8)], z, .06)


def t_krater(g, M, z, c):
    """덩굴이 자라는 술항아리"""
    vase(g, c, M, 0, -2.0, z, [(.5, 0), (.52, .1), (.2, .24), (.16, .4), (.5, .66), (.78, 1.1), (.74, 1.36), (.44, 1.56), (.44, 1.8), (.66, 1.98), (.66, 2.06)], .28, 20)
    for y, r in ((-1.0, .8), (-.86, .8), (-.04, .67)):
        stroke(g, "FabricGold", M, [(-r, y), (0, y - .02), (r, y)], .035, z + .22)
    for e in (-1, 1):
        stroke(g, "FabricGold", M, [(e * .7, -.9), (e * 1.04, -.66), (e * .98, -.26), (e * .6, -.1)], .055, z + .06)
        stroke(g, "Herb", M, [(e * .06, 0), (e * .5, .6), (e * .3, 1.2), (e * 1.0, 1.6), (e * 1.4, 1.1), (e * 1.1, .7), (e * .84, .96)], .05, z + .05, .025)
        for x, y, a, s in ((.42, .5, .4, .52), (.3, 1.1, 2.4, .5), (.7, 1.5, 1.2, .56), (1.34, 1.4, .3, .5), (1.3, .86, -.8, .42)):
            C.vleaf(g, "Herb", M @ AT(e * x, y, z + .06) @ RZ((a if e > 0 else PI - a) - PI / 2), s)
        for x, y in ((.92, .4), (.12, .72)):
            C.grapes(g, "Porphyry", M @ AT(e * x, y, z + .03), .085, (3, 3, 2, 1))
    fan(g, "Herb", M, 0, .1, z + .04, 1.0, n=3, spread=.7)


def t_lyre(g, M, z, c):
    """리라와 월계 가지"""
    for e in (-1, 1):
        stroke(g, "FabricGold", M, [(e * .3, -1.0), (e * .92, -.6), (e * .86, .2), (e * .6, .9), (e * .96, 1.5)], .1, z + .05, .06)
        C.branch(g, "Herb", M @ AT(e * .2, -1.9, z + .02) @ RZ(PI / 2 - e * .62), 2.6, 7, .5, .035)
    pnl(g, "FabricGold", M, 0, 1.0, 1.7, .16, .12, .04, z)
    disc(g, "FabricGold", M, 0, -.92, .7, z + .02, .12, 20, .5)
    disc(g, c, M, 0, -.86, .2, z + .14, .03, 14)
    for i in range(5):
        pnl(g, "Plaster", M, -.32 + .16 * i, .1, .025, 1.9, .1, .005, z + .06)


def t_scales(g, M, z, c):
    """저울: 재판의 표"""
    vase(g, "FabricGold", M, 0, -2.1, z, [(.6, 0), (.6, .1), (.2, .3), (.09, .5), (.09, 1.9), (.16, 2.0), (.07, 2.1), (.07, 3.4), (.2, 3.6), (.03, 3.9)], .4, 12)
    stroke(g, "FabricGold", M, [(-1.5, 1.24), (-.7, 1.42), (0, 1.3), (.7, 1.42), (1.5, 1.24)], .07, z + .06)
    for e, y in ((-1, -.5), (1, -.24)):
        for d in (-.5, 0, .5):
            stroke(g, "FabricGold", M, [(e * 1.46, 1.2), (e * 1.46 + d, y)], .018, z + .05, n=1)
        vase(g, "Bronze", M, e * 1.46, y - .34, z, [(.1, 0), (.42, .12), (.6, .34), (.6, .4)], .3, 14)
    C.branch(g, "Herb", M @ AT(-.1, -2.0, z) @ RZ(PI * .86), 1.5, 5, .4, .03)
    C.branch(g, "Herb", M @ AT(.1, -2.0, z) @ RZ(PI * .14), 1.5, 5, .4, .03)


def t_scrolls(g, M, z, c):
    """두루마리 통과 펜, 서판"""
    for x, h, m in ((-.36, 1.5, "Plaster"), (0, 1.8, "Parchment"), (.36, 1.4, "Plaster"), (-.16, 1.3, "Parchment"), (.2, 1.2, "Plaster")):
        vase(g, m, M, x, -.6, z + .02, [(.17, 0), (.17, h), (.05, h + .01), (.05, h + .16), (.09, h + .2), (.02, h + .28)], .4, 10)
    vase(g, "Leather", M, 0, -1.8, z, [(.74, 0), (.78, .06), (.72, .14), (.72, 1.3), (.78, 1.36), (.78, 1.46)], .32, 18)
    for y in (-1.5, -.7):
        stroke(g, "FabricGold", M, [(-.74, y), (0, y - .06), (.74, y)], .05, z + .24)
    stroke(g, c, M, [(-.6, -.6), (-1.1, .3), (-.4, 1.3), (.5, 1.2), (1.1, .3), (.62, -.6)], .04, z)
    T = M @ AT(1.5, -1.2, z) @ RZ(-.24)
    pnl(g, "WoodLight", T, 0, 0, .96, 1.3, .1, .03)
    pnl(g, "Soot", T, 0, 0, .74, 1.06, .13, .01)
    for i in range(4):
        pnl(g, "Plaster", T, -.04 * (i % 2), .34 - .22 * i, .5, .035, .15, 0)
    T = M @ AT(-1.5, -1.0, z + .03) @ RZ(.5)
    pnl(g, "FabricGold", T, 0, 0, .08, 1.7, .08, .02)


def t_horn(g, M, z, c):
    """풍요의 뿔"""
    P = C.curve([V((1.3, -1.7, z + .06)), V((1.5, -1.0, z + .1)), V((.9, -.6, z + .14)), V((.1, -.3, z + .18)), V((-.7, .3, z + .22))], 4)
    C.tube(g, "FabricGold", M, P, .07, .66, 12, .4)
    for i in range(3, len(P) - 1, 3):
        r = .07 + .59 * i / (len(P) - 1)
        d = (P[i + 1] - P[i - 1]).normalized()
        o = V((-d.y, d.x, 0)) * r
        C.tube(g, c, M, [P[i] - o * .98, P[i] - o * .6 + V((0, 0, r * .32)), P[i] + V((0, 0, r * .42)), P[i] + o * .6 + V((0, 0, r * .32)), P[i] + o * .98], .04, .04, 5)
    for i, (x, y, r, m) in enumerate(((-.9, .36, .3, "Terracotta"), (-1.3, .06, .26, "Porphyry"), (-1.2, .6, .24, "FabricGold"), (-.7, .84, .28, "Terracotta"), (-1.6, .36, .2, "Herb"), (-1.5, -.3, .2, "FabricGold"), (-1.0, 1.0, .2, "Porphyry"))):
        ball(g, m, *(M @ V((x, y, z + .06))), r, seg=10)
    C.grapes(g, "Porphyry", M @ AT(-1.1, -.2, z + .1), .11, (3, 4, 3, 2, 1))
    for a, x, y in ((2.4, -1.3, .8), (1.7, -.8, 1.1), (3.3, -1.7, .1), (4.2, -1.5, -.5)):
        C.leaf(g, "Herb", M @ AT(x, y, z + .03) @ RZ(a), .7, .3, .02, .12, 4)


def t_shell(g, M, z, c):
    """조개와 물결"""
    C.shell(g, "Plaster", M @ AT(0, -.5, z), 1.3, .34, 9, .05)
    for j, (y, m) in enumerate(((-1.0, "Verdigris"), (-1.4, "FabricBlue"), (-1.8, "Verdigris"))):
        stroke(g, m, M, [(-1.7 + .425 * i, y + .15 * (-1) ** (i + j)) for i in range(9)], .09, z + .03, n=3)
    for e in (-1, 1):
        fan(g, "FabricGold", M, e * 1.5, .0, z, .6, PI / 2 + e * -.3, 3, 1.0)


def t_fruit(g, M, z, c):
    """창턱의 과일 그릇과 물병(정물)"""
    pic(g, M, z, 3.7, 3.0, "Soot")
    z += .13
    pnl(g, "PlasterOchre", M, 0, -1.2, 3.68, .6, .1, .02, z)
    vase(g, "GlassGreen", M, -.95, -.92, z + .06, [(.34, 0), (.48, .2), (.46, .6), (.2, .98), (.15, 1.3), (.24, 1.44)], .3, 14)
    vase(g, "Bronze", M, .6, -.92, z + .06, [(.34, 0), (.16, .12), (.14, .26), (.7, .52), (.94, .76), (.94, .84)], .3, 18)
    for x, y, r, m in ((.1, .1, .24, "Terracotta"), (.5, .14, .27, "Porphyry"), (.94, .1, .24, "FabricGold"), (.32, .44, .22, "FabricGold"), (.74, .46, .23, "Terracotta"), (-.3, -.78, .17, "Terracotta"), (1.5, -.8, .17, "Porphyry")):
        ball(g, m, *(M @ V((x, y, z + .1))), r, seg=10)
    C.grapes(g, "Porphyry", M @ AT(1.4, .1, z + .12), .1, (2, 3, 2, 1))
    for a, x, y in ((1.2, .5, .56), (2.2, .2, .5), (.4, 1.0, .3)):
        C.leaf(g, "Herb", M @ AT(x, y, z + .14) @ RZ(a), .5, .22, .015, .12, 4)


def t_harbor(g, M, z, c):
    """항구: 등대와 돛배"""
    pic(g, M, z, 3.7, 3.7, "PlasterOchre")
    z += .13
    disc(g, "Plaster", M, .9, 1.1, .34, z, .03, 20)
    cut(g, "MarbleDark", M, [(-1.8, -.2), (-1.3, .24), (-.8, .02), (-.2, .36), (.4, .1), (1.1, .3), (1.8, -.1), (1.8, -.4), (-1.8, -.4)], z, .03)
    cut(g, "FabricBlue", M, [(-1.8, -1.8), (1.8, -1.8), (1.8, -.36), (-1.8, -.36)], z, .06)
    for x, y, l in ((-.6, -.6, .7), (.9, -.7, .6), (-1.2, -1.0, .6), (.1, -1.5, .9), (1.2, -1.4, .7), (-1.0, -1.56, .5)):
        cut(g, "Plaster", M, [(x - l / 2, y), (x, y - .035), (x + l / 2, y), (x, y + .035)], z + .05, .02)
    for i, (w, h) in enumerate(((.7, .7), (.5, .6), (.32, .44))):
        pnl(g, "Plaster", M, -1.24, -.3 + sum((.7, .6, .44)[:i]) + h / 2, w, h, .07 - .01 * i, .02, z + .03)
    flam(g, "Copper", M @ AT(-1.24, 1.44, z), .16, .08)
    cut(g, "WoodLight", M, [(-.3, -.8), (.0, -1.2), (.9, -1.2), (1.3, -.7), (1.06, -.86), (.0, -.86)], z + .05, .07)
    pnl(g, "Wood", M, .46, -.1, .07, 1.5, .08, .01, z + .05)
    cut(g, "Fabric", M, [(-.16, .5), (1.06, .5), (1.2, -.1), (1.0, -.62), (-.1, -.62), (.06, -.06)], z + .11, .04)
    for y in (.3, 0, -.3):
        pnl(g, "Plaster", M, .5, y, 1.0, .07, .055, .01, z + .11)


def t_garden(g, M, z, c, w=3.7, h=3.7):
    """안뜰 정원: 울타리와 석류나무, 분수"""
    pic(g, M, z, w, h, "FabricBlue")
    z += .13
    cut(g, "Garden", M, [(-w / 2 + .05, -h / 2 + .05), (w / 2 - .05, -h / 2 + .05), (w / 2 - .05, -.5), (-w / 2 + .05, -.5)], z, .02)
    n = max(3, round(w / 1.25))
    for i in range(n):
        x = (i + .5) / n * w - w / 2
        stroke(g, "WoodLight", M, [(x, -.9), (x + .06, -.2), (x - .04, .3)], .05, z + .03)
        for a, b, r in ((0, .62, .46), (-.32, .34, .32), (.34, .36, .34), (.04, 1.0, .3)):
            if abs(x + a) + r < w / 2:
                disc(g, "Herb" if (i + int(a * 9)) % 3 else "Garden", M, x + a, b, r, z, .05 + .012 * (int(b * 10) % 4), 12)
        for a, b in ((-.2, .5), (.24, .72), (.02, .24), (-.34, .22)):
            ball(g, "Terracotta" if i % 2 else "FabricGold", *(M @ V((x + a, b, z + .09))), .09, seg=6)
    for y in (-1.45, -.95):
        pnl(g, "Plaster", M, 0, y, w - .1, .08, .1, .01, z + .04)
    k = max(4, round(w / .62))
    for i in range(k):
        x = (i + .5) / k * (w - .2) - w / 2 + .1
        for e in (-1, 1):
            R_ = M @ AT(x, -1.2, z + .1 + .02 * e) @ RZ(e * .75)
            pnl(g, "Plaster", R_, 0, 0, .05, .66, .03, .005)


def t_arms(g, M, z, c):
    """승리의 무구: 둥근 방패 뒤로 엇갈린 창"""
    for e in (-1, 1):
        T = M @ AT(0, 0, z + .03 * (e > 0)) @ RZ(e * .55)
        pnl(g, "WoodLight", T, 0, -.1, .1, 4.4, .07, .02)
        cut(g, "Silver", T, [(-.14, 2.1), (0, 2.0), (.14, 2.1), (.1, 2.5), (0, 2.8), (-.1, 2.5)], .02, .08)
        disc(g, "FabricGold", T, 0, 2.0, .1, .02, .08, 8)
    C.clipeus(g, "Bronze", c, M @ AT(0, 0, z + .1) @ SC(1, 1, .5), 1.1, 24, "plain")
    C.branch(g, "FabricGold", M @ AT(-.1, -1.9, z) @ RZ(PI * .8), 1.7, 5, .42, .03)
    C.branch(g, "FabricGold", M @ AT(.1, -1.9, z) @ RZ(PI * .2), 1.7, 5, .42, .03)


def t_orrery(g, M, z, c):
    """하늘의 바퀴: 별과 궤도"""
    disc(g, "FabricBlue", M, 0, 0, 1.75, z, .05, 36)
    for r in (1.75, 1.3, .84):
        hoop(g, "FabricGold", M, 0, 0, r, .04, z + .05, 40)
    disc(g, "FabricGold", M, 0, 0, .34, z + .05, .07, 20)
    for i in range(8):
        K.ribbon(g, "FabricGold", M @ RZ(TAU * i / 8), [(.38, 0), (.5, 0), (.68 if i % 2 else .6, 0)], [.06, .05, .01], .07)
    for r, a, q, m in ((.84, .7, .11, "Copper"), (1.3, 2.4, .15, "Plaster"), (1.3, 5.0, .1, "Terracotta"), (1.75, 3.7, .16, "FabricGold"), (1.75, 1.2, .11, "Plaster")):
        ball(g, m, *(M @ V((r * math.cos(a), r * math.sin(a), z + .06))), q, seg=10)
    for i in range(14):
        a, r, q = i * 2.4, (.6, 1.06, 1.52)[i % 3], .05 + .02 * (i % 2)
        x, y = r * math.cos(a), r * math.sin(a)
        cut(g, "Plaster", M, [(x - q, y), (x - q * .2, y - q * .2), (x, y - q * 1.6), (x + q * .2, y - q * .2), (x + q, y), (x + q * .2, y + q * .2), (x, y + q * 1.6), (x - q * .2, y + q * .2)], z + .04, .03)


def t_temple(g, M, z, c):
    """원근이 있는 작은 전각: 겹친 문과 기둥"""
    for i, (w, h, m) in enumerate(((3.4, 4.2, "PlasterOchre"), (2.3, 3.2, c), (1.3, 2.3, "Soot"))):
        y = -2.1 + h / 2
        pnl(g, m, M, 0, y, w, h, .04 + .03 * i, .01, z)
        for e in (-1, 1):
            pnl(g, "Plaster" if i < 2 else "FabricGold", M, e * (w / 2 - .1), y, .16, h, .1 + .03 * i, .03, z)
            pnl(g, "FabricGold", M, e * (w / 2 - .1), y + h / 2 - .1, .3, .16, .13 + .03 * i, .03, z)
        cut(g, "Plaster" if i < 2 else "FabricGold", M, [(-w / 2 - .12, y + h / 2), (w / 2 + .12, y + h / 2), (w / 2 + .12, y + h / 2 + .12), (0, y + h / 2 + .24 + w * .13), (-w / 2 - .12, y + h / 2 + .12)], z, .12 + .03 * i)
    flam(g, "Copper", M @ AT(0, -1.5, z + .1), .4, .08)
    pnl(g, "FabricGold", M, 0, -1.7, .7, .4, .16, .04, z)


FIT = {t_volcano: .84, t_fruit: .84, t_harbor: .84, t_garden: .84, t_scales: .8, t_sun: .95, t_orrery: .92}      # 가장자리 촛대 안에 들게
BAND = {"PlasterRed": "Soot", "Soot": "PlasterRed", "PlasterOchre": "PlasterRed", "Plaster": "PlasterOchre", "FabricBlue": "PlasterOchre"}


def fresco(g, M, w, h, ground, theme, k=0, yc=None, s=1.35, top=None, foot=True):
    """폼페이풍 벽화 칸. M = 칸 밑변 가운데. top: 0 꽃줄 · 1 박공 · 2 활꼴 차양 · 3 없음"""
    band, c = BAND[ground], "PlasterOchre" if ground == "PlasterRed" else "PlasterRed"
    top = k % 3 if top is None else top
    pnl(g, band, M, 0, h / 2, w, h, .06)
    C.frame(g, "Travertine", M @ AT(0, h / 2, .02), w + .1, h + .1, .2, .14)
    p = min(1.7, h * .14) if foot else 0
    fw, y0, y1 = w - .8, .4 + (p + .2 if foot else 0), h - .4
    z = .11
    pnl(g, ground, M, 0, (y0 + y1) / 2, fw, y1 - y0, z)
    C.frame(g, "FabricGold", M @ AT(0, (y0 + y1) / 2, z), fw - .36, y1 - y0 - .36, .05, .05)
    if foot:                                                                             # 아랫단: 칸마다 다른 작은 무늬
        pnl(g, "Soot" if band != "Soot" else "PlasterRed", M, 0, .4 + p / 2, fw, p, z)
        C.frame(g, "FabricGold", M @ AT(0, .4 + p / 2, z), fw - .26, p - .26, .04, .04)
        y = .4 + p / 2
        if k % 4 == 0:
            swag(g, M, -fw * .36, 0, y + p * .22, p * .26, z, k, s=.2)
            swag(g, M, 0, fw * .36, y + p * .22, p * .26, z, k + 1, s=.2)
        elif k % 4 == 1:
            n = max(3, round(fw / .9))
            for i in range(n):
                x = (i + .5) / n * (fw - .8) - (fw - .8) / 2
                q = p * .27
                cut(g, ("PlasterOchre", "Verdigris")[i % 2], M, [(x - q, y), (x, y - q), (x + q, y), (x, y + q)], z, .05)
                disc(g, "FabricGold", M, x, y, q * .32, z + .05, .03, 10)
        elif k % 4 == 2:
            vine(g, "FabricGold", M @ AT(0, y, z), fw - .9, p * .85, 4, .03, "Porphyry", "Herb")
        else:
            n = max(2, round(fw / 1.3))
            for i in range(n):
                x = (i + .5) / n * (fw - .8) - (fw - .8) / 2 - .16
                C.tube(g, "FabricGold", M @ AT(x, y, z + .02), C.spiral(p * .27, p * .04, 1.4, 16, -PI / 2 if i % 2 else PI / 2, 1), .035, .025, 5)
                C.leaf(g, "Herb", M @ AT(x + p * .2, y - p * .2, z) @ RZ(.6), p * .4, p * .16, .012, .1, 4)
    q = fw / 2 - .72
    ys = y1 - .55
    if w > 4.4:
        for e in (-1, 1):
            stalk(g, M, e * q, y0 + .3, ys - (1.5 if top in (1, 2) else .5), z, k)
    if top == 0:
        swag(g, M, -q, q, ys - .1, .9, z, k, s=.34)
    elif top == 1:
        y = ys - 1.4
        pnl(g, "Plaster", M, 0, y, q * 2 + .9, .16, .16, .03, z)
        for e in (-1, 1):
            cut(g, "Plaster", M, [(e * (q + .45), y + .08), (e * (q + .2), y + .08), (0, y + 1.0), (0, y + 1.16)][::e], z, .13)
        fan(g, "FabricGold", M, 0, y + .16, z, .5)
        for e in (-1, 1):
            fan(g, "FabricGold", M, e * (q + .4), y + .16, z, .34, n=3, spread=1.0)
    elif top == 2:
        y = ys - 1.4
        P = [((q + .3) * math.cos(PI * i / 12), y + 1.05 * math.sin(PI * i / 12)) for i in range(13)]
        for i in range(12):
            a, b = P[i], P[i + 1]
            r = lambda p, f: (p[0] * f, y + (p[1] - y) * f)
            cut(g, "Plaster" if i % 2 else c, M, [r(a, .86), r(a, 1), r(b, 1), r(b, .86)], z, .09)
        fan(g, "FabricGold", M, 0, y + .06, z, .72, n=7, spread=2.6)
        swag(g, M, -q, q, y - .04, .6, z, k, s=.26)
    if theme:
        ym = yc if yc is not None else (y0 + (ys - (1.5 if top in (1, 2) else 1.2))) / 2
        theme(g, M @ AT(0, ym, 0) @ SC(s * FIT.get(theme, 1), s * FIT.get(theme, 1), 1), z, c)


# ---------------------------------------------------------------- 벽: 허리판·벽기둥·처마돌림
def dado(g, M, w, h, k=0, field="MarbleDark", trim="Marble"):
    """허리 아래 돌판: 틀 하나에 색돌 무늬(마름모·원·고리)"""
    pnl(g, field, M, 0, h / 2, w, h, .07, .02)
    C.frame(g, trim, M @ AT(0, h / 2, .07), w - .2, h - .2, .16, .1)
    z, n = .07, 3 if w > 6 else 1
    v = h * .3
    u = min(v * 1.7, w * .145 if n == 3 else w / 2 - .5)
    q = min(v, u)
    for i in range(n):
        x = (i - (n - 1) / 2) * w * .32
        a, b = (("Porphyry", "Verdigris"), ("PlasterOchre", "Porphyry"), ("Verdigris", "PlasterOchre"))[(k + i) % 3]
        if (k + i) % 2:
            disc(g, a, M, x, h / 2, q, z, .05, 24)
            hoop(g, trim, M, x, h / 2, q, .05, z + .03, 24)
            disc(g, b, M, x, h / 2, q * .45, z + .05, .04, 16)
        else:
            cut(g, a, M, [(x - u, h / 2), (x, h / 2 - v), (x + u, h / 2), (x, h / 2 + v)], z, .05)
            cut(g, b, M, [(x - u * .47, h / 2), (x, h / 2 - v * .46), (x + u * .47, h / 2), (x, h / 2 + v * .46)], z + .05, .04)


def slabm(g, m, M, w, d, prof):
    """벽에 붙은 네모 쇠시리 덩이(세 면이 내민다). prof = [(내밂, 높이)…]"""
    C.loft(g, m, M, [[V((-w / 2 - o, h, -.1)), V((w / 2 + o, h, -.1)), V((w / 2 + o, h, d + o)), V((-w / 2 - o, h, d + o))] for o, h in prof])


def pilaster(g, M, w, h, d=.5, m="Marble", capm=None, fl=4, cap=1.7, base=None):
    """골 진 벽기둥: 밑돌 · 골 · 아칸서스 머리"""
    capm = capm or m
    slabm(g, base or m, M, w, d, [(.22, 0), (.22, .42), (.16, .5), (.2, .58), (.2, .7), (.08, .82), (.12, .92), (.0, 1.04)])
    n, P = fl, [(-w / 2, -.1), (-w / 2, d)]
    e = w * .1
    s = (w - 2 * e) / n
    for i in range(n):
        x = -w / 2 + e + s * i
        r = s * .4
        c = x + s / 2
        P += [(c - r, d), (c - r * .6, d - r * .62), (c, d - r * .85), (c + r * .6, d - r * .62), (c + r, d)]
    P += [(w / 2, d), (w / 2, -.1)]
    top = h - cap
    C.loft(g, m, M, [[V((x, y, z)) for x, z in P] for y in (1.0, top)])
    slabm(g, capm, M, w, d, [(.0, top - .02), (.1, top + .06), (.1, top + .16), (-.02, top + .24)])
    slabm(g, m, M, w * .94, d * .9, [(0, top + .1), (.0, top + cap * .6), (.16, top + cap * .84)])                  # 몸은 벽 색, 잎만 금: 멀리서도 잎 모양이 읽힌다
    k = max(2, round(w / .8))
    for n, hh, o in ((k + 1, .66, .02), (k, .4, .1)):                                                             # 뒤 긴 잎 · 앞 짧은 잎(끝이 앞으로 젖혀짐)
        for i in range(n):
            x, lw, lh = (i - (n - 1) / 2) * w / k * (.88 if n > k else .9), w / k * .4, cap * hh
            leafup(g, capm, M @ AT(x, top + .16, d + o - .06), lw, lh)
    for s_ in (-1, 1):
        P = [(0, .3), (.16, .6), (w * .3, .78), (w * .5 + .04, .8), (w * .5 + .1, .68), (w * .5, .6), (w * .5 - .08, .67), (w * .5 - .02, .72)]
        C.tube(g, capm, M, C.curve([(s_ * x, top + cap * y, d + .02 + .16 * min(1, x / (w * .5))) for x, y in P], 2), .07, .045, 6)
    slabm(g, m, M, w, d, [(.16, top + cap * .84), (.26, top + cap * .88), (.26, top + cap * .94), (.34, top + cap * .96), (.34, top + cap)])
    rose(g, capm, M @ AT(0, top + cap * .88, d + .27), .24, 6)


def crown(g, m, M, x0, x1, y, e0=-1, e1=-1, orn=None, s=1.0):
    """처마돌림: 이빨돌 · 알 무늬 · 팔메트 줄. 높이 1.2 s(+밑의 팔메트 띠)"""
    run(g, m, M, x0, x1, y, [(o * s, h * s) for o, h in CROWN], e0, e1)
    a, b = x0 + .7 * s, x1 - .7 * s
    dentils(g, m, M @ AT(0, 0, .28 * s), a, b, y + .34 * s, .22 * s, .26 * s, .24 * s, .24 * s)
    if orn:
        eggs(g, orn, M @ AT(0, 0, .62 * s), a, b, y + .7 * s, .09 * s, .5 * s)


def console(g, m, M, w, h, d, leaf=True):
    """까치발: 위가 크게 말리고 아래가 작게 말린 S 꼴. M = 윗변 가운데(벽면)"""
    P = [(-.06, 0), (d, 0), (d * 1.04, -h * .1), (d, -h * .26), (d * .82, -h * .34), (d * .6, -h * .36), (d * .42, -h * .48), (d * .34, -h * .68), (d * .36, -h * .84), (d * .26, -h * .97), (d * .1, -h), (-.06, -h * .94)]
    C.loft(g, m, M, [[V((x, y, z)) for z, y in P] for x in (-w / 2, w / 2)])
    for s in (-1, 1):
        for y, z, r in ((-h * .15, d * .84, h * .13), (-h * .85, d * .2, h * .08)):
            C.tube(g, m, M @ AT(s * w / 2, y, z) @ RY(PI / 2), C.spiral(r, r * .15, 1.3, 12, 0, 1), r * .22, r * .14, 5)
    if leaf:
        C.acanthus(g, m, M @ AT(0, -h * .86, d * .36) @ RX(.5), h * .6, w * .8, .4, .04, 6, 5)


# ---------------------------------------------------------------- 기둥
def column(g, x, y, z, h, r, m="Marble", cm=None, fl=20, smooth=False, bands=None, plinth=None, fine=True):
    """아티카식 밑 + 골 진(또는 매끈한) 몸 + 코린트 머리. bands = 금띠 재질"""
    cm = cm or m
    bh, ch = r * .95, r * 2.05
    C.tier(g, plinth or m, x, y, z, r * 2.7, r * 2.7, [(0, 0), (.03, .05), (.03, bh * .32), (-.03, bh * .36)])
    C.attic(g, cm if smooth else m, x, y, z, r, bh, False)
    a, b = z + bh - .02, z + h - ch
    r1 = r * .86
    if smooth:
        lathe(g, m, x, y, a, [(r * 1.02, 0), (r, .1)] + [((r + (r1 - r) * t ** 1.5), (b - a) * t) for t in (.2, .4, .6, .8, .97)] + [(r1 * 1.02, b - a)], 32)
    else:
        C.fluted(g, m, x, y, a, b, r, r1, fl)
    if bands:
        for t, w in ((.012, .3), (.3, .16), (.34, .16), (.985, .24)):
            rr = r + (r1 - r) * t ** 1.5
            zz = a + (b - a) * t
            lathe(g, bands, x, y, zz - w / 2, [(rr * .98, 0), (rr + .05, .02), (rr + .08, w / 2), (rr + .05, w - .02), (rr * .98, w)], 32)
        rr = r + (r1 - r) * .32 ** 1.5
        for i in range(10):                                                                   # 두 띠 사이 불꽃 무늬
            q = TAU * i / 10
            fan(g, bands, AT(x, y, 0) @ RZ(q) @ C.front(0, -rr, a + (b - a) * .32 - .16), 0, 0, 0, .42, n=3, spread=.9)
    lathe(g, cm, x, y, b - .06, [(r1 * .95, 0), (r1 * 1.05, .04), (r1 * 1.07, .1), (r1 * .97, .16)], 28)
    corin(g, cm, x, y, b, r1 * .97, ch, fine)


def beam(g, a, b, z, w, axis="x", m="Marble", frieze="Porphyry", orn="Gold", side=0, h=2.4):
    """기둥 위 들보(양쪽이 다 보인다): 세 단 · 띠 · 이빨돌. a, b = (x, y) 가운데 줄의 양 끝. side = 무늬를 새길 쪽 ±1(0 = 둘 다)"""
    a, b = V((*a, z)), V((*b, z))
    ln, ang = (b - a).length, math.atan2(b.y - a.y, b.x - a.x)
    P = [(o - .0, y * h / 2.4) for o, y in ((0, 0), (0, .36), (.06, .38), (.06, .74), (.14, .8), (.14, .92), (-.02, .94), (-.02, 1.6), (.1, 1.66), (.1, 1.9), (.34, 1.98), (.34, 2.2), (.44, 2.3), (.44, 2.4))]
    M = AT(*((a + b) / 2)) @ RZ(ang)
    C.loft(g, m, M, [[V((x, s * (w / 2 + o), y)) for s, rng in ((-1, P), (1, P[::-1])) for o, y in rng] for x in (-ln / 2, ln / 2)])
    for s in (-1, 1):
        S_ = M @ C.front(0, -w / 2, 0) if s < 0 else M @ RZ(PI) @ C.front(0, -w / 2, 0)
        pnl(g, frieze, S_, 0, 1.27 * h / 2.4, ln - .04, .6 * h / 2.4, .03, 0)
        dentils(g, m, S_ @ AT(0, 0, .1), -ln / 2 + .1, ln / 2 - .1, 1.78 * h / 2.4, .2, .26, .2, .26)
        if side in (0, s):
            n = max(1, round(ln / 1.7))
            for i in range(n):
                x = (i + .5) / n * ln - ln / 2
                if i % 2:
                    rose(g, orn, S_ @ AT(x, 1.27 * h / 2.4, .03), .25, 6)
                else:
                    flam(g, orn, S_ @ AT(x, 1.02 * h / 2.4, .03), .24, .05)


# ---------------------------------------------------------------- 천장·바닥
def coffer(g, x, y, z, w, d, k=0, field="PlasterRed", rim="Marble", gold="Gold"):
    """우물반자 한 칸(천장 z, 들보 안쪽 폭 w·깊이 d): 두 겹 틀과 장미 장식"""
    M = AT(x, y, z) @ DOWN
    pnl(g, rim, M, 0, 0, w, d, .06, 0)
    C.frame(g, rim, M @ AT(0, 0, .06), w - .3, d - .3, .34, .26)
    pnl(g, field, M, 0, 0, w - 1.3, d - 1.3, .1, 0)
    C.frame(g, gold, M @ AT(0, 0, .1), w - 1.5, d - 1.5, .1, .08)
    r = min(w, d) * .2
    if k % 3 == 2:
        for i in range(8):
            fan(g, gold, M @ RZ(TAU * i / 8), r * .3, 0, .1, r * .8, 0, 3, .7) if i % 2 == 0 else C.leaf(g, gold, M @ RZ(TAU * i / 8) @ AT(r * .3, 0, .12), r * .9, r * .3, .03, .1, 4)
        disc(g, gold, M, 0, 0, r * .3, .1, .16, 14)
    else:
        K.rosette(g, gold, M @ AT(0, 0, .1), r * (1.05 if k % 3 else .95), 8 if k % 3 else 6, "Copper" if k % 2 else None)


def tiles(g, x0, x1, y0, y1, z, n, pal, kind, skip=None, gap=.05):
    """색돌 바닥: n = 한 장 크기, pal = 바탕 둘 + 무늬 둘. kind = 원·마름모·겹네모·별·민판(여럿이면 "·" 로 이어 자리마다 번갈아). skip(x, y) 가 참이면 비운다"""
    nx, ny = max(1, round((x1 - x0) / n)), max(1, round((y1 - y0) / n))
    w, d = (x1 - x0) / nx, (y1 - y0) / ny
    kinds = kind.split("·")
    for i in range(nx):
        for j in range(ny):
            x, y = x0 + (i + .5) * w, y0 + (j + .5) * d
            if skip and skip(x, y):
                continue
            M = AT(x, y, z)
            t = .06 + .012 * ((i * 7 + j * 11) % 3)
            pnl(g, pal[(i + j) % 2], M, 0, 0, w - gap, d - gap, t, .04)
            q, k = min(w, d) * .5, kinds[(j + min(i, nx - 1 - i)) % len(kinds)]                 # 가운데 줄을 두고 양쪽이 같은 무늬
            c, o = pal[2 + (i + j) % 2], pal[(i + j) % 2]
            if k == "원":
                disc(g, c, M, 0, 0, q * .62, t, .03, 28)
                disc(g, pal[(i + j + 1) % 2], M, 0, 0, q * .4, t + .03, .03, 20)
            elif k == "마름모":
                cut(g, c, M, [(-w * .4, 0), (0, -d * .4), (w * .4, 0), (0, d * .4)], t, .03)
                cut(g, o, M, [(-w * .22, 0), (0, -d * .22), (w * .22, 0), (0, d * .22)], t + .03, .03)
            elif k == "겹네모":
                pnl(g, c, M, 0, 0, w * .62, d * .62, .03, .02, t)
                cut(g, o, M, [(-w * .29, 0), (0, -d * .29), (w * .29, 0), (0, d * .29)], t + .03, .03)
            elif k == "별":
                cut(g, c, M, [(q * (.8 if e % 2 == 0 else .36) * math.cos(PI / 8 * e), q * (.8 if e % 2 == 0 else .36) * math.sin(PI / 8 * e)) for e in range(16)], t, .03)
                disc(g, o, M, 0, 0, q * .2, t + .03, .03, 16)


def strip(g, m, x0, x1, y0, y1, z, t=.092, b=.03):
    """바닥 띠 한 줄"""
    pnl(g, m, AT((x0 + x1) / 2, (y0 + y1) / 2, z), 0, 0, x1 - x0, y1 - y0, t, b)


def runner(g, ln, w=5.4, k=0):
    """길게 깐 융단(길이 y, 가운데 원점): 물결치는 가장자리, 덩굴 테, 번갈아 놓인 불꽃·꽃·마름모, 양 끝 술"""
    W.sheet(g, "Fabric", lambda u, v: ((u - .5) * w + .03 * math.sin(v * ln * .9 + (u > .5) * 2), (v - .5) * ln, .045 + .004 * math.sin(v * ln * .7 + u * 3)), 4, max(8, int(ln / 1.4)), .09)
    M = AT(0, 0, .13)                                                                           # 무늬 윗면은 천에서 .06 넘게 솟는다(반짝임 막기)
    for s in (-1, 1):
        pnl(g, "FabricGold", M, s * (w / 2 - .34), 0, .1, ln - .6, .03, 0)
        pnl(g, "FabricBlue", M, s * (w / 2 - .74), 0, .5, ln - .6, .025, 0)
        pnl(g, "FabricGold", M, s * (w / 2 - 1.12), 0, .08, ln - .6, .03, 0)
        pnl(g, "FabricGold", M, 0, s * (ln / 2 - .3), w - .6, .1, .045, 0)
        for i in range(int(ln / 1.1)):
            y = -ln / 2 + .85 + i * (ln - 1.7) / max(1, int(ln / 1.1) - 1)
            q = .16
            cut(g, "FabricGold" if i % 2 else "Fabric", M, [(s * (w / 2 - .74) - q, y), (s * (w / 2 - .74), y - q * 1.7), (s * (w / 2 - .74) + q, y), (s * (w / 2 - .74), y + q * 1.7)], .025, .02)
        for i in range(int(w / .2)):
            x = -w / 2 + .1 + i * (w - .2) / (int(w / .2) - 1)
            bx(g, "Straw", x, s * (ln / 2 + .22 + .02 * (i % 3)), .02, .07, .5, .05, 0, rz=.1 * ((i * 5) % 3 - 1))
    n = max(2, round(ln / 3.6))
    for i in range(n):
        y = (i + .5) / n * (ln - 1.2) - (ln - 1.2) / 2
        T = M @ AT(0, y, 0)
        if (i + k) % 3 == 0:
            disc(g, "FabricBlue", T, 0, 0, 1.05, .0, .03, 28)
            hoop(g, "FabricGold", T, 0, 0, 1.05, .05, .03, 28, .4)
            flam(g, "FabricGold", T @ AT(0, -.62, .03), .62, .03)
        elif (i + k) % 3 == 1:
            cut(g, "FabricGold", T, [(-1.1, 0), (0, -1.3), (1.1, 0), (0, 1.3)], .0, .025)
            cut(g, "Fabric", T, [(-.94, 0), (0, -1.12), (.94, 0), (0, 1.12)], .025, .02)
            K.rosette(g, "FabricGold", T @ AT(0, 0, .03) @ SC(1, 1, .3), .6, 8, "FabricBlue")
        else:
            for a in range(4):
                fan(g, "FabricGold", T @ RZ(PI / 2 * a) @ SC(1, 1, .4), 0, .22, .02, .8, n=3, spread=1.0)
            disc(g, "FabricBlue", T, 0, 0, .3, .0, .05, 16)
        if i:
            y2 = i / n * (ln - 1.2) - (ln - 1.2) / 2
            for e in (-1, 1):
                C.branch(g, "FabricGold", M @ AT(0, y2, .0) @ RZ(0 if e > 0 else PI) @ SC(1, 1, .4), w / 2 - 1.4, 4, .34, .03)


# ---------------------------------------------------------------- 불과 등
def rug(g):
    """양탄자 10×7(옛 Rug 자리)"""
    L.transformed(g, RZ(PI / 2), runner, 9.4, 6.8, 1)


def cool(g):
    """옛 불빛(Glow·Lava)을 새 불꽃 재질로 옮긴다"""
    import bpy
    for a, b in (("Glow", "FlameCore"), ("Lava", "Coal")):
        if g[a].bm.verts:
            me = bpy.data.meshes.new("t")
            g[a].bm.to_mesh(me)
            g[b].bm.from_mesh(me)
            bpy.data.meshes.remove(me)
            g[a].bm.clear()


def wick(g, x, y, z, s=1.0):
    """심지 불 하나"""
    lathe(g, "FlameCore", x, y, z, [(.03 * s, 0), (.085 * s, .1 * s), (.07 * s, .2 * s), (.03 * s, .3 * s)], 6)
    lathe(g, "Flame", x, y, z + .24 * s, [(.045 * s, 0), (.03 * s, .12 * s), (.004, .26 * s)], 6)


def oil(g, x, y, z, a, s=1.0, m="Bronze"):
    """청동 기름등: 배 부른 몸 · 뚜껑 꼭지 · 주둥이 · 뒤로 말린 손잡이"""
    M = AT(x, y, z) @ RZ(a) @ SC(s)
    W.turn(g, m, M, [(.12, 0), (.14, .03), (.27, .12), (.29, .19), (.22, .27), (.1, .3), (.08, .39), (.02, .43)], 12)
    C.tube(g, m, M, C.curve([(.2, 0, .13), (.34, 0, .15), (.46, 0, .24)], 2), .1, .07, 6)
    C.tube(g, m, M, C.curve([(-.2, 0, .16), (-.4, 0, .2), (-.42, 0, .38), (-.28, 0, .36)], 2), .035, .025, 5)
    p = M @ V((.47, 0, .27))
    wick(g, *p, s * .9)


def candelabrum(g):
    """청동 큰 촛대(옛 Oil_Lamp 자리, 높이 6.4): 말린 세 다리 · 골 진 대 · 잎 목 · 네 팔에 매단 기름등과 가운데 접시"""
    for k in range(3):
        a = TAU * k / 3 + PI / 2
        K.scroll_leg(g, "Bronze", a, [(.08, 1.2), (.34, 1.06), (.52, .7), (.62, .34), (.86, .12), (1.0, .2), (.98, .34), (.88, .3)], .085, .5)
        ball(g, "Bronze", .8 * math.cos(a), .8 * math.sin(a), .07, .1, seg=8)
    lathe(g, "Bronze", 0, 0, .86, [(.05, 0), (.3, .1), (.34, .2), (.18, .32), (.15, .4)], 20)
    C.fluted(g, "Bronze", 0, 0, 1.24, 5.0, .15, .11, 8)
    for z, r in ((2.4, .2), (3.7, .185)):
        lathe(g, "Gold", 0, 0, z, [(r * .7, 0), (r * 1.1, .06), (r * 1.15, .12), (r * 1.1, .18), (r * .7, .24)], 18)
    for i in range(6):
        C.acanthus(g, "Bronze", RZ(TAU * i / 6) @ AT(0, -.1, 4.86) @ RX(PI / 2 - .2), .6, .26, .6, .025, 4, 5)
    lathe(g, "Bronze", 0, 0, 5.3, [(.1, 0), (.12, .16), (.3, .3), (.46, .46), (.5, .54), (.42, .54), (.3, .46)], 24)
    lathe(g, "Soot", 0, 0, 5.74, [(.36, 0), (.36, .05), (.1, .1)], 16)
    K.flame(g, 0, 0, 5.8, .62, .2, 3)
    for k in range(4):
        a = PI / 2 * k
        M = RZ(a)
        C.tube(g, "Bronze", M, C.curve([(.1, 0, 4.7), (.46, 0, 4.62), (.86, 0, 4.9), (.96, 0, 5.3), (.78, 0, 5.42), (.68, 0, 5.24)], 4), .05, .03, 8)
        C.leaf(g, "Bronze", M @ AT(.42, 0, 4.64) @ RY(-.6), .4, .16, .02, .2, 4)
        c, s = math.cos(a), math.sin(a)
        for i in range(3):
            W.torus(g, "Bronze", AT(.95 * c, .95 * s, 4.94 - .13 * i) @ RZ(a + PI / 2 * (i % 2)) @ RX(PI / 2), .07, .018, 10, 5)
        oil(g, .95 * c, .95 * s, 4.24, a, .95)
        ball(g, "Bronze", .95 * c, .95 * s, 4.66, .04, seg=6)
    g["LampPt"].box(0, 0, 6.5, .4, .4, .4)


def chandelier(g):
    """천장 큰 등(천장 = z 0): 꽃받침 · 사슬 · 물결 무늬 청동 테 · 기름등 여덟"""
    lathe(g, "Bronze", 0, 0, -.34, [(.06, 0), (.16, .06), (.2, .14), (.5, .24), (.62, .34)], 24)
    for i in range(8):
        C.leaf(g, "Bronze", RZ(TAU * i / 8) @ AT(.1, 0, -.3) @ RY(-.25), .5, .24, .02, .1, 4)
    chain(g, "Iron", (0, 0, -.3), (0, 0, -1.7), 0, .24, .035)
    lathe(g, "Bronze", 0, 0, -2.06, [(.05, 0), (.14, .06), (.26, .16), (.2, .28), (.08, .4)], 18)
    ring_open(g, "Bronze", 0, 0, -3.92, [(2.14, 0), (2.36, .02), (2.42, .1), (2.36, .16), (2.36, .3), (2.42, .36), (2.36, .44), (2.14, .46)])
    for i in range(24):
        a = TAU * i / 24
        rose(g, "Gold", RZ(a) @ C.front(0, -2.36, -3.69), .15, 5) if i % 3 == 0 else ball(g, "Gold", 2.38 * math.cos(a - PI / 2), 2.38 * math.sin(a - PI / 2), -3.69, .05, seg=6)
    for k in range(4):
        a = PI / 2 * k + PI / 8
        c, s = math.cos(a), math.sin(a)
        chain(g, "Iron", (.18 * c, .18 * s, -1.9), (2.26 * c, 2.26 * s, -3.5), .12, .24, .03)
    for k in range(8):
        a = PI / 4 * k
        M = RZ(a)
        C.tube(g, "Bronze", M, C.curve([(2.36, 0, -3.8), (2.6, 0, -4.02), (2.86, 0, -3.94), (2.9, 0, -3.78)], 3), .045, .035, 6)
        oil(g, 2.84 * math.cos(a), 2.84 * math.sin(a), -3.8, a, 1.0)
    g["LampPt"].box(0, 0, -4.6, .5, .5, .5)


def ring_open(g, m, x, y, z, prof, seg=48):
    """속 빈 고리: 옆모습 prof = [(반지름, 높이)…] 닫힌 둘레"""
    n = len(prof)
    vs = [(x + r * math.cos(TAU * i / seg), y + r * math.sin(TAU * i / seg), z + h) for i in range(seg) for r, h in prof]
    g[m].add_mesh(vs, [(i * n + k, i * n + (k + 1) % n, (i + 1) % seg * n + (k + 1) % n, (i + 1) % seg * n + k) for i in range(seg) for k in range(n)])


def nimbus(g, M, r, z=0.0, lite=False):
    """불꽃 후광 한 덩이: 바탕 원판 · 구슬 고리 · 안팎으로 휘는 불꽃 혀 스물넷이 고리에서 자라난다"""
    B, Q = "Bronze", "Gold"
    W.turn(g, B, M, [(r * .56, z - .05), (r * .56, z + .14), (r * .52, z + .22), (r * .42, z + .16), (r * .02, z + .3)], 48)
    for i in range(0 if lite else 24):                                                      # 원판의 부챗살 골
        a = TAU * i / 24
        K.ribbon(g, B, M @ AT(0, 0, z + .06) @ RZ(a), [(r * .1, 0), (r * .26, 0), (r * .41, 0)], [r * .012, r * .03, r * .034], .28)
    for i in range(24):
        a = TAU * i / 24 + TAU / 96
        ln = (1.0, .74, .88, .74)[i % 4]
        s = 1 if i % 2 else -1
        w = r * (.075 if i % 2 == 0 else .058)
        K.ribbon(g, B if i % 2 == 0 else Q, M @ AT(0, 0, z + (.1 if i % 2 == 0 else .02)) @ RZ(a), [(r * .5, 0), (r * (.5 + .16 * ln), s * r * .05), (r * (.5 + .32 * ln), -s * r * .045), (r * (.5 + .5 * ln), s * r * .02)], [w, w * 1.15, w * .7, .012], .34 if i % 2 == 0 else .2, 8)
    for q, t in ((.56, .032), (.46, .022)):
        W.torus(g, Q, M @ AT(0, 0, z + .16), r * q, r * t, 48, 6)
    for i in range(0 if lite else 40):
        a = TAU * i / 40
        ball(g, Q, *(M @ V((r * .51 * math.cos(a), r * .51 * math.sin(a), z + .22))), r * .022, seg=6)


# ---------------------------------------------------------------- 놓는 물건
def urn_stand(g, w, h, m="MarbleDark", trim="Marble", orn="Bronze"):
    """단지 받침돌: 밑돌 · 틀 판 네 면(불꽃·장미·월계) · 갓돌"""
    C.tier(g, trim, 0, 0, 0, w, w, C.foot(.3, .62))
    C.tier(g, m, 0, 0, .5, w, w, [(0, 0), (0, h - .9)])
    C.tier(g, trim, 0, 0, h - .5, w, w, C.cap(.3, .52))
    for k in range(4):
        M = RZ(PI / 2 * k) @ C.front(0, -w / 2, h / 2 + .02)
        hh = h - 1.3
        C.frame(g, trim, M, w - .5, hh, .13, .09)
        if k % 2:
            K.rosette(g, orn, M @ AT(0, 0, .0), min(w, hh) * .3, 8)
        else:
            K.blaze(g, orn, M @ AT(0, -min(w, hh) * .33, 0), min(w, hh) * .34, .1)


def altar(g):
    """불꽃 제단(높이 3.9, 불 7): 두 단 · 귀기둥과 꽃줄 새긴 몸 · 불꽃 문장 · 말린 어깨 · 골 진 화로와 바친 것들"""
    C.tier(g, "MarbleDark", 0, 0, 0, 6.2, 4.4, [(0, 0), (.06, .05), (.06, .36), (0, .44)])
    C.tier(g, "MarbleDark", 0, 0, .42, 5.5, 3.7, [(0, 0), (.05, .05), (.05, .3), (0, .38)])
    C.tier(g, "Marble", 0, 0, .78, 4.5, 2.9, C.foot(.32, .5))
    C.tier(g, "Marble", 0, 0, 1.2, 4.5, 2.9, [(0, 0), (0, 2.1)])
    for x in (-2.1, 2.1):
        for y in (-1.3, 1.3):
            C.tier(g, "Marble", x, y, 1.2, .46, .46, [(.06, 0), (.06, .14), (0, .2), (0, 1.72), (.08, 1.8), (.08, 2.02)])
    for M, w in ((C.front(0, -1.45, 1.2), 3.7), (RZ(PI) @ C.front(0, -1.45, 1.2), 3.7), (RZ(PI / 2) @ C.front(0, -2.25, 1.2), 2.1), (RZ(-PI / 2) @ C.front(0, -2.25, 1.2), 2.1)):
        C.frame(g, "Marble", M @ AT(0, 1.02, 0), w - .1, 1.8, .08, .06)
        for e in (-1, 1) if w > 3 else (0,):
            q = w * .47 if w > 3 else w * .4
            x0, x1 = (0, e * q) if e else (-q, q)
            swag(g, M, min(x0, x1), max(x0, x1), 1.66, .5, .02, e + 1, "Gold", .26, "Bronze", ("Gold",))
        if w > 3:
            K.blaze(g, "Gold", M @ AT(0, .2, .02), .42, .1)
            for e in (-1, 1):
                K.rosette(g, "Gold", M @ AT(e * w * .25, .46, .02), .3, 8)
        else:
            K.rosette(g, "Gold", M @ AT(0, .56, .02), .36, 8)
    C.tier(g, "Marble", 0, 0, 3.24, 4.5, 2.9, C.cap(.42, .62))
    eggs(g, "Marble", C.front(0, -1.6, 0), -2.3, 2.3, 3.42, .09, .34)
    for s in (-1, 1):                                                                      # 어깨의 말린 돌
        W.turn(g, "Marble", AT(s * 2.18, -1.62, 4.12) @ RX(-PI / 2), [(.3, 0), (.36, .06), (.36, .3), (.24, .5), (.2, 1.62), (.24, 2.74), (.36, 2.94), (.36, 3.18), (.3, 3.24)], 24)
        for k in range(5):
            W.torus(g, "Marble", AT(s * 2.18, -.6 + .3 * k, 4.12) @ RX(PI / 2), .22, .05, 18, 6)
        for y, r in ((-1.62, 0), (1.62, PI)):
            K.rosette(g, "Gold", AT(s * 2.18, y, 4.12) @ RZ(r) @ RX(PI / 2), .27, 7)
    K.fire_bowl(g, 0, 0, 3.86, 1.3, 1.24, ribs=16, tongues=6, fire=1.35)
    lathe(g, "Silver", -1.5, -.86, 3.88, [(.18, 0), (.2, .03), (.42, .08), (.46, .13), (.4, .13), (.2, .08)], 20)                  # 성수 접시
    for i in range(5):
        C.lump(g, "FabricGold", AT(-1.5 + .15 * math.cos(i * 2.4), -.86 + .15 * math.sin(i * 2.4), 4.02), .07, .06, .05, i, 8)
    lathe(g, "Bronze", 1.5, -.9, 3.88, [(.16, 0), (.1, .06), (.26, .26), (.28, .42), (.12, .62), (.1, .78), (.18, .88)], 18)                   # 따르는 병
    C.tube(g, "Bronze", I4, C.curve([(1.62, -.9, 4.7), (1.86, -.9, 4.72), (1.9, -.9, 4.46), (1.74, -.9, 4.24)], 4), .03, .025, 6)
    C.branch(g, "Herb", AT(.5, -1.36, 3.92) @ RZ(.12), 1.1, 5, .3, .025)
    g["LampPt"].box(0, 0, 7, .6, .6, .6)


def lararium(g):
    """벽감 사당(등 = y 0, 폭 4.6 높이 9): 새긴 받침 · 골 진 기둥 둘 · 별 박힌 벽감 · 꺼지지 않는 불 · 박공과 꽃줄"""
    M = lambda y, z: C.front(0, y, z)
    C.tier(g, "Travertine", 0, -.92, 0, 4.3, 1.76, [(.12, 0), (.12, .3), (.02, .42), (0, 2.3), (.1, 2.4), (.1, 2.52)])
    pnl(g, "PlasterRed", M(-1.8, 0), 0, 1.36, 3.7, 1.5, .05)
    C.frame(g, "Marble", M(-1.84, 1.36), 3.7, 1.5, .12, .1)
    swag(g, M(-1.85, 0), -1.4, 0, 1.8, .46, 0, 0, s=.24)
    swag(g, M(-1.85, 0), 0, 1.4, 1.8, .46, 0, 1, s=.24)
    C.tier(g, "Marble", 0, -.96, 2.5, 4.5, 1.9, C.cap(.12, .4))
    bx(g, "Plaster", 0, -.14, 2.9, 4.1, .28, 4.1, .02)
    P = [(-1.36, 0), (1.36, 0), (1.36, 2.5)] + [(1.36 * math.cos(PI * i / 12), 2.5 + 1.2 * math.sin(PI * i / 12)) for i in range(1, 12)] + [(-1.36, 2.5)]
    cut(g, "FabricBlue", M(-.28, 2.92), P, 0, .04)
    C.tube(g, "Gold", M(-.32, 2.92), [(-1.36, 0, .02), (-1.36, 1.2, .02), *[(-x, y, .02) for x, y in P[2:]], (1.36, 1.2, .02), (1.36, 0, .02)], .06, .06, 6)
    fan(g, "Gold", M(-.32, 0), 0, 5.5, 0, .9, n=9, spread=2.9)
    for i, (x, z) in enumerate(((-.9, 5.1), (.86, 5.2), (-1.05, 4.3), (1.06, 4.4), (-.7, 5.75), (.72, 5.8), (-.62, 4.7), (.6, 4.8))):
        q = .07
        cut(g, "Gold", M(-.32, 0), [(x - q, z), (x, z - q * 1.8), (x + q, z), (x, z + q * 1.8)], 0, .05)
    for s in (-1, 1):
        column(g, s * 1.74, -1.42, 2.9, 4.1, .27, fl=10, fine=False)
        lathe(g, "Bronze", s * .98, -1.5, 2.9, [(.2, 0), (.22, .04), (.08, .1), (.07, .3), (.16, .4), (.17, .46)], 14)
        lathe(g, "Linen", s * .98, -1.5, 3.32, [(.085, 0), (.08, .5), (.05, .52)], 12)
        wick(g, s * .98, -1.5, 3.86, .8)
    C.tier(g, "Marble", 0, -.9, 6.98, 4.3, 1.7, [(0, 0), (0, .16), (.06, .18), (.06, .36), (.2, .46), (.2, .56)])
    T = M(-1.96, 7.52)
    C.loft(g, "Marble", T, [[V((x, y, z)) for x, y in ((-2.3, 0), (2.3, 0), (0, 1.3))] for z in (-1.9, -.12)])
    for s in (-1, 1):
        C.loft(g, "Marble", T, [[V((s * 2.42, 0, z)), V((s * 2.42, .22, z)), V((0, 1.62, z)), V((0, 1.3, z))] for z in (-1.9, .08)])
        fan(g, "Gold", T, s * 2.3, .2, -.05, .4, n=3, spread=1.0)
    fan(g, "Gold", T, 0, 1.56, -.05, .5)
    K.blaze(g, "Gold", T @ AT(0, .16, -.12), .4, .07)
    C.tier(g, "MarbleDark", 0, -.95, 2.88, 1.3, .96, [(.06, 0), (.06, .1), (0, .16), (0, .34)])
    K.fire_bowl(g, 0, -.95, 3.2, .74, 1.1, ribs=12, tongues=4, fire=1.0)
    swag(g, M(-1.7, 0), -1.5, 1.5, 6.86, .6, 0, 2, s=.26)
    for x, m in ((-.5, "Terracotta"), (.52, "Porphyry"), (.3, "FabricGold")):
        ball(g, m, x, -1.68, 3.02, .13, seg=10)
    C.branch(g, "Herb", AT(-.3, -1.76, 2.94) @ RZ(.1), .8, 4, .24, .02)


def banner(g, emblem=None, ground="Fabric", w=4.2, h=6.6):
    """벽걸이(등 = y 0, 윗단 z 9): 주름진 천, 수놓은 문장, 술 달린 제비꼬리 끝"""
    z1 = 9.0
    rod(g, "Bronze", (-w / 2 - .4, -.34, z1 + .1), (w / 2 + .4, -.34, z1 + .1), .09, seg=10)
    for s in (-1, 1):
        lathe(g, "Bronze", s * (w / 2 + .5), -.34, z1 - .12, [(.02, 0), (.15, .1), (.17, .22), (.1, .36), (.13, .42), (.02, .62)], 12)
        C.tube(g, "Bronze", I4, C.curve([(s * w * .42, -.02, z1 + .3), (s * w * .42, -.26, z1 + .36), (s * w * .42, -.4, z1 + .16), (s * w * .42, -.34, z1 - .04)], 3), .05, .04, 6)
        lathe(g, "Bronze", s * w * .42, -.02, z1 + .18, [(.14, 0), (.14, .24)], 10)
    f = lambda x, d: -.3 - .1 * math.sin(x * 4.4 + d * .5) * min(1, .35 + d / h)             # 주름
    tail = lambda x: h - .9 * (1 - min(1, abs(x) / (w / 2)) ** 1.2) * .9
    W.sheet(g, ground, lambda u, v: ((u - .5) * w, f((u - .5) * w, v * h), z1 - v * tail((u - .5) * w)), 24, 8, .07)
    st = lambda x0, x1, d0, d1, m, t=.045: W.sheet(g, m, lambda u, v: (x0 + (x1 - x0) * u, f(x0 + (x1 - x0) * u, (d0 + (d1 - d0) * v)) - .06, z1 - (d0 + (d1 - d0) * v)), max(2, int(abs(x1 - x0) * 5)), max(2, int(abs(d1 - d0))), t)
    for s in (-1, 1):
        st(s * (w / 2 - .22) - .07, s * (w / 2 - .22) + .07, .2, h - .5, "FabricGold")
    st(-w / 2 + .3, w / 2 - .3, .35, .5, "FabricGold")
    st(-w / 2 + .3, w / 2 - .3, .66, .74, "FabricGold")
    for i in range(7):
        x = (i - 3) * (w - .5) / 6
        W.torus(g, "Bronze", AT(x, -.34, z1 + .1) @ RY(PI / 2), .16, .035, 12, 5)
    for i in range(9):
        x = (i - 4) * (w - .3) / 8
        C.tuft(g, "FabricGold", AT(x, f(x, h), z1 - tail(x) + .06) @ RX(PI), .46, 5)
    (emblem or (lambda g, M: K.blaze(g, "FabricGold", M @ AT(0, -1.1, 0), 1.0, .1)))(g, C.front(0, -.42, z1 - h * .5))


def oil_store(g):
    """기름 항아리 받침(폭 3.2): 구멍 뚫린 나무 대에 꽂은 항아리 셋, 국자와 걸친 천"""
    for y in (-.7, .7):
        K.plank(g, "Wood", (-1.6, y, 1.3), (1.6, y, 1.3), .26, .2, 3 + int(y), (0, 0, 1))
        for x in (-1.45, 1.45):
            K.plank(g, "Wood", (x, y * 1.15, 0), (x, y, 1.42), .22, .22, 5, (0, 1, 0))
    for x in (-1.45, 1.45):
        K.plank(g, "Wood", (x, -.8, .5), (x, .8, .5), .2, .14, 7)
    for i, x in enumerate((-.98, 0, .98)):
        C_ = "Terracotta" if i != 1 else "Bronze"
        lathe(g, C_, x, 0, .26, [(.06, 0), (.12, .1), (.3, .6), (.44, 1.1), (.46, 1.5), (.36, 1.86), (.17, 2.1), (.15, 2.46), (.25, 2.56), (.25, 2.66), (.16, 2.66), (.12, 2.5)], 20)
        for e in (-1, 1):
            C.tube(g, C_, I4, C.curve([(x + e * .14, 0, 2.62), (x + e * .4, 0, 2.6), (x + e * .48, 0, 2.3), (x + e * .38, 0, 1.98)], 3), .05, .045, 6)
        for z, r in ((1.62, .455), (1.86, .38)):
            W.torus(g, "PlasterOchre" if i != 1 else "Gold", AT(x, 0, .26 + z - .1), r, .025, 20, 5)
    W.sheet(g, "Linen", lambda u, v: (.98 + (u - .5) * .7, -.86 - .03 * math.sin(u * 9), 1.42 - v * .8 - .05 * math.sin(u * 4)), 8, 4, .05)
    C.tube(g, "Bronze", I4, C.curve([(-.5, -.8, 1.46), (-.5, -.86, .9), (-.5, -.84, .5)], 3), .03, .03, 6)
    lathe(g, "Bronze", -.5, -.84, .3, [(.05, 0), (.15, .08), (.17, .2), (.13, .2)], 14)


# ---------------------------------------------------------------- 바실리카·황궁·목욕장
ENTAB = [(0, 0), (0, .4), (.06, .42), (.06, .84), (.16, .92), (.16, 1.06), (0, 1.08), (0, 1.9), (.14, 1.96), (.14, 2.14), (.4, 2.24), (.4, 2.5), (.5, 2.6), (.5, 2.72)]


def chain(g, m, a, b, drop=0.0, link=.36, t=.035):
    """멀리 매단 사슬(고리 하나 64 삼각형)"""
    a, b = V(a), V(b)
    n = max(2, round((b - a).length / (link * 1.2)))
    pts = W.sag(a, b, drop, n)
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        W.torus(g, m, K.dirm(p, q) @ RX(PI / 2 * (i % 2) + .3) @ SC((q - p).length * .7 / link, 1, 1) @ SC(.9, .62, .62), link * .5 + t, t, 8, 4)


def skin(g, m, M, x0, x1, y0, y1, holes=(), t=.035):
    """벽에 바른 회벽: 창·문 자리(holes = [(가운데, 폭, 밑, 위)])를 비우고 벽 전체를 덮는다"""
    def put(a, b, c, d):
        if b - a > .05 and d - c > .05:
            pnl(g, m, M, (a + b) / 2, (c + d) / 2, b - a, d - c, t, 0)
    pos = x0
    for c, w, lo, hi in sorted(holes):
        put(pos, c - w / 2, y0, y1)
        put(c - w / 2, c + w / 2, y0, min(lo, y1))
        put(c - w / 2, c + w / 2, max(hi, y0), y1)
        pos = c + w / 2
    put(pos, x1, y0, y1)


def niche(g, M, r, sp, base, field="Porphyry", ray="Soot"):
    """활꼴 벽감: 돌 바탕 · 부챗살 · 세 겹 둘레와 꽃. r = 반지름, sp = 활이 시작하는 높이"""
    cut(g, field, M, [(-r, base), (r, base), (r, sp)] + [(r * math.cos(PI * i / 28), sp + r * math.sin(PI * i / 28)) for i in range(1, 28)] + [(-r, sp)], 0, .05)
    k = r / 7.7
    for i in range(32 if ray else 0):
        K.ribbon(g, ray, M @ AT(0, sp, .08) @ RZ(PI * (i + .5) / 32), [(2 * k, 0), (5 * k, 0), (r - .5 * k, 0)], [.06 * k, .16 * k, .26 * k], .07)
    for m, r0, r1, t in (("Marble", r - .1, r + .5 * k, .5), ("Gold", r + .5 * k, r + .72 * k, .62), ("Marble", r + .72 * k, r + 1.14 * k, .4)):
        q = lambda f: [V((*f(a), z)) for a, z in ((r0, -.1), (r0, t), (r1, t), (r1, -.1))]
        C.loft(g, m, M, [q(lambda a: (a, base))] + [q(lambda a, e=PI * i / 32: (a * math.cos(e), sp + a * math.sin(e))) for i in range(33)] + [q(lambda a: (-a, base))])
    n = max(9, round(17 * k))
    for i in range(n):
        a = PI * (i + .5) / n
        rose(g, "Gold", M @ AT((r + .2 * k) * math.cos(a), sp + (r + .2 * k) * math.sin(a), .5), .2 * max(k, .75), 6)


def aedicule(g, cx, ped, top, rad, shaft="Porphyry", field="PlasterRed", tymp=None, k=1.0):
    """벽에 붙은 작은 신전 꼴(벽 = y 0, 앞 = -y, 바닥 0): 받침 위 기둥 둘 · 들보 · 박공. cx = 기둥 자리, ped = 받침 높이, top = 들보 밑"""
    d = 1.1 * k
    for s in (-1, 1):
        C.tier(g, "MarbleDark", s * cx, -d, 0, 2.7 * k, 2.2 * k, [(.12, 0), (.12, .3), (0, .5), (0, ped - .4), (.12, ped - .28), (.12, ped)])
        K.rosette(g, "Gold", C.front(s * cx, -d - 1.1 * k, ped * .52), min(.7, ped * .24), 8)
        column(g, s * cx, -d, ped, top - ped, rad, shaft, "Gold", smooth=True, bands="Gold")
    w = 2 * cx + 2 * k
    C.tier(g, "Marble", 0, -.9 * k, top, w, 1.8 * k, [(o * k, h * k) for o, h in ENTAB])
    M = C.front(0, -1.8 * k, top)
    pnl(g, "Porphyry", M, 0, 1.49 * k, w - .1, .76 * k, .04, 0)
    palmettes(g, "Gold", M, -w / 2 + .2, w / 2 - .2, 1.22 * k, .04, .56 * k, .78 * k)
    dentils(g, "Marble", M @ AT(0, 0, .14 * k), -w / 2 + .1, w / 2 - .1, 2.02 * k, .2 * k, .3 * k, .22 * k, .3 * k)
    M = C.front(0, -1.6 * k, top + 2.72 * k)
    a, h = w / 2 - .3 * k, (w / 2) * .312
    C.loft(g, field, M, [[V((x, y, z)) for x, y in ((-a, 0), (a, 0), (0, h))] for z in (-1.6 * k, 0)])
    for s in (-1, 1):
        for o, t, m in ((0, .8, "Marble"), (.36, 1.0, "Marble"), (.62, 1.1, "Gold")):
            q = .36 if o < .6 else .12
            C.loft(g, m, M, [[V((s * (w / 2 + .4 * k), o * k, z)), V((s * (w / 2 + .4 * k), (o + q) * k, z)), V((0, h + (.1 + o + q) * k, z)), V((0, h + (.1 + o) * k, z))] for z in (-1.6 * k, t * k)])
        C.branch(g, "Gold", M @ AT(s * 1.7 * k, .62 * k, 0) @ RZ(0 if s > 0 else PI), a * .57, 9, .8 * k, .07)
    if tymp:
        tymp(M @ AT(0, .3 * k, 0))
    else:
        K.blaze(g, "Gold", M @ AT(0, .3 * k, 0), 1.3 * k, .22)


def throne(g, m="Porphyry", side="MarbleDark", cloth="FabricGold", k=1.0, tall=7.7, crest=None):
    """돌 의자(앞 = -y, 등 = +y): 발판 · 말린 팔걸이 · 활꼴 등받이 · 방석과 술. crest(M, r) = 등받이 꼭대기 문장"""
    C.tier(g, side, 0, 0, 0, 5.0, 3.6, C.foot(.16, .5))
    C.tier(g, side, 0, -2.3, 0, 2.6, 1.0, C.cap(.1, .4))
    C.tier(g, m, 0, .1, .45, 3.0, 3.0, [(0, 0), (0, 1.5), (.08, 1.56), (.08, 1.72)])
    F_ = C.front(0, -1.42, .5)
    C.frame(g, "Gold", F_ @ AT(0, .8, 0), 2.6, 1.2, .07, .06)
    swag(g, F_, -1.1, 1.1, 1.22, .4, .02, 1, "Gold", .2, "Bronze", ("Gold",))
    for i in range(2):                                                                        # 방석 둘
        C.tier(g, cloth if i == 0 else "Fabric", 0, -.1, 2.12 + .4 * i, 2.8 - .5 * i, 2.6 - .6 * i, [(-.16, 0), (0, .1), (.02, .22), (-.02, .34), (-.2, .42)])
    for e in (-1, 1):
        for f in (-1, 1):
            C.tube(g, "Gold", I4, [(e * 1.4, -1.34 * f + (f < 0) * -.2, 2.3), (e * 1.46, -1.4 * f, 2.1), (e * 1.44, -1.4 * f, 1.86)], .05, .09, 6)
        # 팔걸이: 앞이 둥글게 말리고 뒤로 오르는 옆판
        P = [(1.6, .45), (1.6, 4.5), (1.1, 4.3), (.5, 3.75), (-.3, 3.45), (-1.0, 3.5), (-1.45, 3.72), (-1.8, 3.6), (-1.95, 3.25), (-1.8, 2.92), (-1.5, 2.86), (-1.4, 2.4), (-1.5, 1.4), (-1.75, .9), (-1.75, .45)]
        C.loft(g, m, I4, [[V((e * x, y, z)) for y, z in P] for x in (1.5, 2.2)])
        Q = AT(e * 2.2, 0, 0) @ RZ(PI / 2 * e) @ RX(PI / 2)                                     # 옆면: 가로 = 앞뒤
        u = lambda y: y * e
        C.tube(g, "Gold", Q @ AT(u(-1.5), 3.28, .0), C.spiral(.34, .05, 1.6, 20, PI / 2, e), .07, .05, 6)
        C.tube(g, "Gold", Q, C.curve([(u(y), z - .12, 0) for y, z in ((-1.5, 3.76), (-.9, 3.5), (-.3, 3.42), (.5, 3.7), (1.1, 4.24), (1.5, 4.42))], 3), .06, .06, 6)
        K.rosette(g, "Gold", Q @ AT(u(0), 2.1, 0), .62, 10)
        C.branch(g, "Gold", Q @ AT(u(-1.1), .95, 0), 2.2 * e, 6, .4, .04)
        rose(g, "Gold", C.front(e * 1.85, -1.95, 3.28), .26, 8)
        leafup(g, "Gold", C.front(e * 1.85, -1.5, 1.3), .32, 1.4, 8, .25)
        ball(g, "Gold", e * 1.85, 1.35, tall - 1.2, .3)
        lathe(g, "Gold", e * 1.85, 1.35, tall - 1.02, [(.12, 0), (.24, .1), (.2, .3), (.05, .62), (.02, .66)], 12)
        C.tier(g, m, e * 1.85, 1.35, 4.2, .56, .56, [(.06, 0), (.06, .16), (0, .24), (0, tall - 5.9), (.08, tall - 5.8), (.08, tall - 5.6)])
    w, hh = 1.62, tall - 2.4                                                                    # 등받이: 위가 활꼴
    arch = lambda r, b: [(-r, b), (r, b), (r, hh)] + [(r * math.cos(PI * i / 16), hh + r * .8 * math.sin(PI * i / 16)) for i in range(1, 16)] + [(-r, hh)]
    B = C.front(0, 1.05, 0)
    C.loft(g, m, B, [[V((x, y, z)) for x, y in arch(w + .1, .5)] for z in (-.6, 0)])
    cut(g, cloth if cloth != "FabricGold" else "Fabric", B, arch(w - .3, 2.6), 0, .1)
    for r, b, t in ((w + .02, .07, 0), (w - .3, .05, .1)):
        C.tube(g, "Gold", B @ AT(0, 0, t), [(r, 2.7, 0)] + [(r * math.cos(PI * i / 16), hh + r * .8 * math.sin(PI * i / 16), 0) for i in range(17)] + [(-r, 2.7, 0)], b, b, 6)
    for i in range(3):                                                                          # 누빈 단추
        for j in range(3 - i % 2):
            ball(g, "Gold", (j - (2 - i % 2) / 2) * .8, 1.05 - .1, 3.3 + i * .72, .07, seg=6)
    (crest or (lambda M, r: C.wreath(g, "Gold", M, r, 9)))(B @ AT(0, hh + .25, .1), .62)


def high_table(g):
    """재판관의 돌 탁자(폭 5.6, 깊이 2.7, 높이 3; 앉는 쪽 = -y, 보이는 앞 = +y): 말린 다리판 · 새긴 앞판 · 두루마리와 밀랍판"""
    C.tier(g, "MarbleDark", 0, .1, 0, 5.2, 2.0, C.foot(.1, .34))
    C.tier(g, "Marble", 0, 0, 2.62, 5.4, 2.5, [(-.2, -.2), (-.05, -.08), (.0, 0), (.1, .08), (.1, .3), (.04, .36)])
    for e in (-1, 1):
        P = [(-1.1, .3), (-1.15, .8), (-.8, 1.3), (-.86, 2.0), (-1.1, 2.6), (1.1, 2.6), (.86, 2.0), (.8, 1.3), (1.15, .8), (1.1, .3)]
        C.loft(g, "Marble", I4, [[V((e * x, y, z)) for y, z in P] for x in (1.9, 2.5)])
        Q = AT(e * 2.5, 0, 0) @ RZ(PI / 2 * e) @ RX(PI / 2)
        K.rosette(g, "Bronze", Q @ AT(0, 1.6, 0), .5, 8)
        for y in (-1, 1):
            C.tube(g, "Bronze", Q @ AT(y * .84, .68, 0), C.spiral(.26, .05, 1.4, 14, PI / 2, y), .05, .035, 5)
    A = RZ(PI) @ C.front(0, -.72, .3)                                                           # 앞판(+y)
    pnl(g, "Marble", A, 0, 1.16, 3.9, 2.32, .06)
    pnl(g, "Porphyry", A, 0, 1.18, 3.5, 1.86, .05, .02, .06)
    C.frame(g, "Bronze", A @ AT(0, 1.18, .08), 3.5, 1.9, .07, .06)
    C.wreath(g, "Gold", A @ AT(0, 1.2, .11), .62, 9)
    flam(g, "Gold", A @ AT(0, .82, .11), .3, .08)
    for e in (-1, 1):
        C.branch(g, "Gold", A @ AT(e * .85, 1.18, .11) @ RZ(0 if e > 0 else PI), .8, 4, .4, .03)
    B = C.front(0, .2, .3)                                                                      # 앉는 쪽: 두루마리 칸
    pnl(g, "MarbleDark", B, 0, 1.16, 3.7, 2.2, .04)
    for y in (.2, 1.16, 2.12):
        bx(g, "Wood", 0, -.1, .3 + y, 3.7, .7, .1, .02)
    for x in (-1.8, -.6, .6, 1.8):
        bx(g, "Wood", x, -.1, .5, .1, .7, 1.96, .02)
    for x, z, n in ((-1.2, .6, 4), (0, .6, 3), (1.2, 1.56, 4), (-1.2, 1.56, 2), (0, 1.56, 4)):
        for i in range(n):
            q = (x - .33 + .22 * i, z + .11 + (.17 if i % 2 else 0))
            C.tube(g, "Parchment", I4, [(q[0], -.42 + .05 * (i % 3), q[1]), (q[0], .15, q[1])], .1, .1, 8)
    t = 2.99                                                                                    # 위: 두루마리 통·펼친 두루마리·밀랍판·잉크와 붓·촛대
    W.sheet(g, "Parchment", lambda u, v: ((u - .5) * 1.5 - .1, (v - .5) * .95 - .45, t + .03 + .1 * (2 * u - 1) ** 6), 10, 2, .02)
    for e in (-1, 1):
        C.tube(g, "Parchment", I4, [(-.1 + e * .78, -.95, t + .13), (-.1 + e * .78, .05, t + .13)], .1, .1, 10)
        C.tube(g, "Wood", I4, [(-.1 + e * .78, -1.08, t + .13), (-.1 + e * .78, .18, t + .13)], .035, .035, 6)
    for i in range(5):
        bx(g, "Soot", -.12 + .06 * (i % 2), -.72 + i * .14, t + .042, .8 - .16 * (i % 3), .025, .01, 0)
    lathe(g, "Leather", 1.9, .45, t, [(.42, 0), (.44, .06), (.4, .12), (.4, .84), (.44, .9), (.44, .96), (.36, .96), (.36, .7)], 18)
    for i, (x, y, h) in enumerate(((-.14, .1, 1.3), (.14, .12, 1.2), (0, -.14, 1.42), (.2, -.1, 1.12), (-.2, -.1, 1.16))):
        C.tube(g, "Parchment", I4, [(1.9 + x * .8, .45 + y * .8, t + .2), (1.9 + x, .45 + y, t + h)], .1, .1, 8)
        ball(g, "Gold", 1.9 + x, .45 + y, t + h + .04, .06, seg=6)
    for i, a in enumerate((.12, -.2)):
        P = AT(1.4, -.7, t + .02 + .1 * i) @ RZ(a)
        pnl(g, "Wood", P, 0, 0, .9, .66, .08, .02)
        pnl(g, "Soot", P, 0, 0, .74, .5, .02, 0, .08)
    lathe(g, "Bronze", -1.4, .3, t, [(.2, 0), (.22, .05), (.2, .22), (.13, .28), (.13, .32), (.09, .3)], 14)
    C.tube(g, "Linen", I4, C.curve([(-1.4, .3, t + .2), (-1.5, .36, t + .7), (-1.72, .4, t + 1.15)], 3), .02, .07, 5, .3)
    lathe(g, "Bronze", -2.1, .1, t, [(.28, 0), (.3, .05), (.1, .14), (.07, .3), (.12, .5), (.2, .56), (.2, .62), (.08, .6)], 16)
    lathe(g, "Linen", -2.1, .1, t + .58, [(.09, 0), (.09, .5), (.06, .54)], 10)
    wick(g, -2.1, .1, t + 1.1, .7)


def big_scales(g, M, s=1.0):
    """청동 큰 저울(벽 앞, 폭 약 6.4 s, 높이 5 s): 대 · 휜 저울대 · 사슬 셋씩 · 골 진 접시"""
    M = M @ SC(s, s, s)
    P = lambda x, y, z: M @ V((x, y, z))
    W.turn(g, "Bronze", M @ AT(0, 0, .5) @ RX(-PI / 2), [(.5, 0), (.5, .1), (.24, .34), (.14, .6), (.13, 3.6), (.26, 3.72), (.26, 3.9), (.12, 4.0), (.1, 4.4), (.24, 4.52), (.16, 4.8), (.02, 5.2)], 16)
    B = C.curve([(-3.1, 4.16, .5), (-2.5, 4.42, .5), (-1.2, 4.46, .5), (0, 4.24, .5), (1.2, 4.46, .5), (2.5, 4.42, .5), (3.1, 4.16, .5)], 4)
    C.tube(g, "Gold", M, B, .11, .11, 8)
    for e in (-1, 1):
        C.tube(g, "Gold", M @ AT(e * 3.0, 4.36, .5), C.spiral(.26, .04, 1.4, 14, -PI / 2, e), .06, .04, 5)
        rose(g, "Gold", M @ AT(e * 1.4, 4.46, .6), .2, 6)
        y = 1.5 if e < 0 else 1.8
        for a in range(3):
            c = (e * 2.95 + .78 * math.cos(TAU * a / 3 + .5), y, .5 + .4 * math.sin(TAU * a / 3 + .5))
            chain(g, "Bronze", P(e * 2.95, 4.12, .5), P(*c), 0, .26 * s, .03 * s)
        W.turn(g, "Gold", M @ AT(e * 2.95, y - .44, .5) @ RX(-PI / 2), [(.05, 0), (.4, .06), (.74, .24), (.9, .46), (.84, .46), (.6, .24), (.05, .14)], 20)


def bench(g, ln=5.2):
    """등 없는 긴 의자(가운데 원점, 길이 x): 말린 다리판 · 도톰한 널 · 붉은 방석"""
    for e in (-1, 1):
        P = [(-.62, 0), (-.66, .16), (-.36, .3), (-.24, .7), (-.4, 1.1), (-.7, 1.36), (.7, 1.36), (.4, 1.1), (.24, .7), (.36, .3), (.66, .16), (.62, 0)]
        x = e * (ln / 2 - .6)
        C.loft(g, "Wood", I4, [[V((x + q, y, z)) for y, z in P] for q in (-.12, .12)])
        rose(g, "Bronze", RZ(PI / 2 * e) @ C.front(0, -(ln / 2 - .48), .78), .2, 6)
    C.tube(g, "Wood", I4, [(-ln / 2 + .6, 0, .62), (ln / 2 - .6, 0, .62)], .09, .09, 8)
    C.tier(g, "WoodLight", 0, 0, 1.36, ln - .1, 1.5, [(-.04, 0), (.02, .04), (.02, .16), (-.04, .2)])
    for i in range(3):
        w = (ln - .5) / 3
        C.tier(g, "PlasterRed", (i - 1) * w, 0, 1.55, w - .1, 1.24, [(-.08, 0), (0, .06), (0, .13), (-.1, .2)])


def pendant(g):
    """작은 매단 등(천장 = z 0, 옛 작은 Chandelier 자리): 사슬 셋에 달린 청동 접시와 주둥이 여섯"""
    lathe(g, "Bronze", 0, 0, -.3, [(.05, 0), (.2, .08), (.46, .22), (.5, .3)], 16)
    chain(g, "Iron", (0, 0, -.26), (0, 0, -1.8), 0, .26, .035)
    for k in range(3):
        a = TAU * k / 3
        chain(g, "Iron", (0, 0, -1.8), (1.0 * math.cos(a), 1.0 * math.sin(a), -3.5), 0, .26, .03)
    lathe(g, "Bronze", 0, 0, -4.1, [(.03, 0), (.12, .06), (.3, .16), (.9, .3), (1.16, .56), (1.14, .66), (1.0, .6), (.5, .42), (.1, .4)], 28)
    W.torus(g, "Gold", AT(0, 0, -3.5), 1.12, .05, 28, 5)
    lathe(g, "Bronze", 0, 0, -4.62, [(.02, 0), (.1, .1), (.06, .22), (.16, .36), (.1, .56)], 12)
    for k in range(6):
        a = TAU * k / 6 + .3
        oil(g, 1.3 * math.cos(a), 1.3 * math.sin(a), -3.86, a, .8)
    g["LampPt"].box(0, 0, -4.7, .5, .5, .5)


def coffers(g, x0, x1, y0, y1, z, nx, ny, k=0, fields=("PlasterRed",), rim="Marble", rib=.5, skip=None):
    """우물반자 밭: nx × ny 칸과 그 사이 살. fields = 번갈아 칠할 바탕"""
    w, d = (x1 - x0) / nx, (y1 - y0) / ny
    for i in range(nx + 1):
        x = min(max(x0 + i * w, x0 + rib / 2), x1 - rib / 2)
        pnl(g, rim, AT(x, (y0 + y1) / 2, z) @ DOWN, 0, 0, rib, y1 - y0, .5, .06)
    for j in range(ny + 1):
        y = min(max(y0 + j * d, y0 + rib / 2), y1 - rib / 2)
        pnl(g, rim, AT((x0 + x1) / 2, y, z) @ DOWN, 0, 0, x1 - x0, rib, .47, .06)
    for i in range(nx):
        for j in range(ny):
            if not (skip and skip(i, j)):
                coffer(g, x0 + (i + .5) * w, y0 + (j + .5) * d, z, w - .3, d - .3, k + i + j, fields[(i + j) % len(fields)], rim)


def wave(g, m, M, x0, x1, y, r, step=1.0):
    """물결 소용돌이 줄(그리스 물결)"""
    n = max(1, round((x1 - x0) / step))
    w = (x1 - x0) / n
    for i in range(n):
        x = x0 + (i + .5) * w
        P = [(-w * .62, -r * .95, 0), (-w * .25, -r * .7, 0), (-w * .02, -r * .05, 0), (w * .12, r * .8, 0), (w * .36, r * .75, 0), (w * .42, r * .1, 0), (w * .24, -r * .12, 0), (w * .18, r * .22, 0)]
        C.tube(g, m, M @ AT(x, y, .01), C.curve(P, 2), r * .17, r * .1, 5, .6)


def labrum(g):
    """목욕장 큰 돌대야(지름 6.2, 옛 Basin 자리): 골 진 기둥 다리 · 배에 볼록 골 · 물결 띠 · 청동 잎 분수"""
    C.tier(g, "MarbleDark", 0, 0, 0, 3.2, 3.2, C.foot(.1, .32))
    lathe(g, "Marble", 0, 0, .3, [(1.45, 0), (1.5, .1), (1.4, .24), (1.05, .32), (1.0, .42), (1.12, .52), (.8, .62)], 28)
    C.fluted(g, "Marble", 0, 0, .85, 1.95, .8, .68, 16, 0)
    lathe(g, "Marble", 0, 0, 1.9, [(.72, 0), (.95, .1), (.95, .22), (1.2, .34), (2.1, .66), (2.7, 1.06), (2.92, 1.36), (3.1, 1.42), (3.14, 1.56), (3.04, 1.66), (2.78, 1.66), (2.7, 1.3), (1.2, .7)], 40)
    for i in range(22):
        Q = RZ(TAU * i / 22)
        C.tube(g, "Marble", Q, C.curve([(1.1, 0, 2.2), (1.75, 0, 2.38), (2.35, 0, 2.7), (2.78, 0, 3.14)], 2), .05, .16, 6)
    for i in range(24):
        rose(g, "Bronze", RZ(TAU * i / 24) @ C.front(0, -3.12, 3.44), .1, 5)
    lathe(g, "HotWater", 0, 0, 3.24, [(2.72, 0), (2.74, .16)], 32)
    lathe(g, "Bronze", 0, 0, 3.3, [(.5, 0), (.5, .1), (.26, .24), (.16, .5), (.16, .8), (.3, .9), (.42, 1.06), (.38, 1.1), (.12, 1.0)], 16)
    lathe(g, "Bronze", 0, 0, 4.3, [(.1, 0), (.24, .12), (.26, .3), (.16, .54), (.02, .74)], 14)
    for i in range(8):
        C.leaf(g, "Bronze", RZ(TAU * i / 8) @ AT(.1, 0, 4.34) @ RY(-.5), .46, .24, .02, -.3, 4)
        C.tube(g, "HotWater", RZ(TAU * (i + .5) / 8), C.curve([(.36, 0, 4.34), (.8, 0, 4.5), (1.2, 0, 4.1), (1.42, 0, 3.4)], 3), .03, .05, 5)
    g["Vent"].box(0, 0, 4.4, .6, .6, .6)


def spout(g, m="Marble"):
    """물부리(벽·턱에 등을 대고 앞 = -y, 폭 3.4, 높이 4): 받침돌 · 비스듬히 누운 청동 단지에서 쏟아지는 물"""
    C.tier(g, "MarbleDark", 0, 0, 0, 3.4, 1.9, C.foot(.1, .3))
    C.tier(g, m, 0, 0, .28, 3.1, 1.7, [(0, 0), (0, .9), (.1, .98), (.1, 1.16)])
    F_ = C.front(0, -.86, .3)
    swag(g, F_, -1.35, 1.35, .78, .4, .0, 1, "Bronze", .22, "Bronze", ("Gold",))
    # 비스듬히 누운 큰 단지: 주둥이가 물 쪽
    J = AT(0, .62, 2.56) @ (Matrix.Rotation(PI / 2 + .22, 4, "X"))
    W.turn(g, "Bronze", J, [(.1, -.3), (.3, -.24), (.36, -.1), (.74, .2), (.98, .66), (.96, 1.02), (.7, 1.36), (.44, 1.56), (.4, 1.74), (.6, 1.9), (.62, 1.98), (.5, 1.98), (.34, 1.76)], 24)
    for h, r in ((.5, .94), (1.16, .88)):
        W.torus(g, "Gold", J @ AT(0, 0, h), r, .045, 24, 5)
    for i in range(14):
        C.leaf(g, "Gold", J @ RZ(TAU * i / 14) @ AT(.98, 0, .62) @ RY(-PI / 2), .5, .2, .03, .06, 3)
    for e in (-1, 1):
        C.tube(g, "Bronze", J, C.curve([(e * .5, 0, 1.76), (e * .96, 0, 1.8), (e * 1.14, 0, 1.4), (e * .94, 0, 1.0)], 3), .09, .07, 7)
    for x in (-.62, .62):                                                                       # 단지를 괴는 돌받침
        bx(g, "MarbleDark", x, .1, 1.4, .3, 1.2, .5, .06)
    W.sheet(g, "HotWater", lambda u, v: ((u - .5) * (.6 + .4 * v) + .02 * math.sin(v * 20 + u * 9), -1.16 - 1.3 * v ** .6, 2.06 - 2.4 * v ** 1.7 - .12 * math.sin(u * PI)), 6, 8, .14)


def float_lamp(g):
    """물에 띄운 청동 연잎 접시(지름 1.5)와 작은 심지. 등불 자리는 없다(물이 하얗게 날아가지 않게)"""
    lathe(g, "Bronze", 0, 0, -.12, [(.2, 0), (.5, .08), (.66, .24), (.62, .27), (.44, .14), (.08, .1)], 20)
    for i in range(9):
        C.leaf(g, "Verdigris" if i % 3 else "Bronze", RZ(TAU * i / 9) @ AT(.36, 0, .04) @ RY(-.24), .52, .36, .03, .12, 4)
    lathe(g, "Linen", 0, 0, -.02, [(.14, 0), (.14, .26), (.1, .3)], 10)
    wick(g, 0, 0, .26, .85)


def lockers(g):
    """옷 넣는 벽장(등 = y 0, 앞 = -y, 길이 21.6, 높이 5): 활꼴 칸 여섯, 갠 옷·바구니·신·물병. 칸마다 다르게"""
    n, w = 6, 3.6
    bx(g, "Wood", 0, -.1, 0, n * w, .2, 4.6, .02)
    C.tier(g, "Wood", 0, -.95, 0, n * w, 1.9, [(.06, 0), (.06, .3), (0, .4), (0, .5)])
    C.tier(g, "WoodLight", 0, -.95, 4.3, n * w, 1.9, [(0, 0), (.06, .08), (.06, .22), (.16, .32), (.16, .46), (.06, .5)])
    dentils(g, "Wood", C.front(0, -1.92, 0), -n * w / 2 + .1, n * w / 2 - .1, 4.18, .14, .2, .12, .24)
    for i in range(n + 1):
        x = -n * w / 2 + i * w
        x = min(max(x, -n * w / 2 + .12), n * w / 2 - .12)
        bx(g, "Wood", x, -.95, .4, .2, 1.8, 4.0, .02)
        C.tier(g, "WoodLight", x, -1.88, .45, .4, .16, [(.05, 0), (.05, .16), (0, .24), (0, 3.5), (.06, 3.58), (.06, 3.86)])
        rose(g, "Bronze", C.front(x, -1.97, 4.16), .15, 6)
    for i in range(n):
        x = (i - (n - 1) / 2) * w
        F_ = C.front(x, -1.84, 0)
        q = w / 2 - .22
        for e in (-1, 1):                                                               # 활꼴 이마
            cut(g, "WoodLight", F_, ([(e * q, 4.32), (0, 4.32)] + [(e * q * math.sin(PI / 2 * j / 6), 3.2 + .95 * math.cos(PI / 2 * j / 6)) for j in range(7)])[::-e], 0, .08)
        if i % 2 == 0:
            bx(g, "WoodLight", x, -.95, 2.3, w - .24, 1.7, .12, .02)
        z = .52
        if i in (0, 3, 5):                                                              # 갠 옷 무더기
            for j, (m, ww) in enumerate(zip((("Linen", "Fabric", "Linen", "FabricBlue"), ("FabricGold", "Linen", "PlasterRed"), ("FabricBlue", "Linen", "FabricBlue"))[i % 3], (2.0, 1.9, 1.7, 1.6))):
                C.tier(g, m, x - .3 + .05 * (j % 2), -1.1, z + j * .3, ww, 1.2, [(-.08, 0), (.02, .08), (.02, .2), (-.08, .29)])
        if i in (1, 4):                                                                 # 바구니
            lathe(g, "Straw", x - .5, -1.05, z, [(.6, 0), (.7, .3), (.78, .8), (.84, .86), (.8, .94), (.7, .9), (.6, .5)], 18)
            for j in range(3):
                W.torus(g, "Wood", AT(x - .5, -1.05, z + .2 + .24 * j), .69 + .035 * j, .035, 18, 5)
            W.sheet(g, ("Linen", "Fabric")[i % 2], lambda u, v, x=x: (x - .5 + (u - .5) * 1.3, -1.5 + v * .9 - .3 * (u > .7), z + .98 + .12 * math.sin(u * 7) * math.sin(v * 5 + 1)), 7, 5, .06)
            for e in (-1, 1):                                                           # 신 한 켤레
                pts = [(.17 * math.cos(TAU * j / 12) * (1 + .15 * math.cos(TAU * j / 12)), .42 * math.sin(TAU * j / 12)) for j in range(12)]
                S_ = AT(x + .85 + e * .22, -1.3, z) @ RZ(e * .08)
                cut(g, "Leather", S_, pts, .07, .07)
                for y in (-.14, .16):
                    C.tube(g, "WoodDark", S_, C.curve([(-.17, y, .1), (0, y, .26), (.17, y, .1)], 3), .03, .03, 5)
        if i == 2:
            for j, (dx, m) in enumerate(((-.9, "Terracotta"), (-.2, "GlassGreen"), (.4, "Bronze"))):
                lathe(g, m, x + dx, -1.1 - .1 * (j % 2), z, [(.12, 0), (.28, .12), (.32, .5), (.2, .84), (.1, .98), (.1, 1.24), (.17, 1.32), (.12, 1.32)], 14)
        if i % 2 == 0:                                                                   # 위 칸: 두루마리 수건
            for j in range(4 - i % 3):
                C.tube(g, ("Linen", "Fabric", "Linen", "FabricBlue")[j], I4, [(x - 1.0 + .52 * j, -1.6, 2.66), (x - 1.0 + .52 * j, -.5, 2.66)], .24, .24, 12)
    for i, (m, ww) in enumerate((("FabricBlue", 1.9), ("Linen", 1.7), ("Fabric", 1.5))):      # 위에 얹은 것
        C.tier(g, m, -5.2, -1.0, 4.8 + .26 * i, ww, 1.2, [(-.06, 0), (.02, .07), (.02, .18), (-.06, .25)])
    lathe(g, "Straw", 3.4, -1.0, 4.8, [(.6, 0), (.74, .4), (.8, .7), (.7, .7), (.5, .2)], 18)
    lathe(g, "Terracotta", 7.4, -1.0, 4.8, [(.3, 0), (.34, .1), (.62, .6), (.58, 1.0), (.3, 1.3), (.26, 1.5), (.38, 1.6), (.3, 1.6)], 18)


def couch(g):
    """안마대(가운데 원점, 길이 x 6.4, 머리 = -x, 깊이 2.8, 높이 2.4): 말린 돌 다리 · 도톰한 판 · 늘어뜨린 천 · 베개 · 기름병"""
    for x in (-2.1, 2.1):
        P = [(-1.2, 0), (-1.26, .2), (-.9, .4), (-.66, .9), (-.9, 1.4), (-1.24, 1.9), (1.24, 1.9), (.9, 1.4), (.66, .9), (.9, .4), (1.26, .2), (1.2, 0)]
        C.loft(g, "MarbleDark", I4, [[V((x + q, y, z)) for y, z in P] for q in (-.34, .34)])
        for e in (-1, 1):
            K.rosette(g, "Bronze", AT(x, 0, 0) @ RZ(PI / 2 * e) @ C.front(0, -.34, .95), .34, 8)
    C.tier(g, "Marble", 0, 0, 1.86, 6.2, 2.6, [(-.08, 0), (0, .06), (0, .2), (.1, .3), (.1, .46), (.04, .54)])
    W.sheet(g, "Linen", lambda u, v: (.5 + (v - .5) * 3.6 + .03 * math.sin(u * 20), (lambda s: (max(-1.44, min(1.44, s)) + (.03 * math.sin(v * 16) if abs(s) > 1.44 else 0)))((u - .5) * 5.0), 2.46 - max(0, abs((u - .5) * 5.0) - 1.44) + .015 * math.sin(v * 13 + u * 5)), 16, 10, .07)
    C.tier(g, "FabricBlue", .5, 0, 2.48, .5, 2.7, [(-.05, 0), (0, .03), (-.05, .07)])
    C.tube(g, "Fabric", I4, C.curve([(-2.4, -1.0, 2.66), (-2.4, -.6, 2.72), (-2.4, .6, 2.72), (-2.4, 1.0, 2.66)], 3), .3, .3, 12)
    for e in (-1, 1):
        W.torus(g, "FabricGold", K.dirm((-2.4, e * .9, 2.68), (-2.4, e * 1.0, 2.66)), .3, .045, 14, 5)
    for i in range(3):
        C.tier(g, ("Linen", "FabricBlue", "Linen")[i], 2.5, -.5, 2.42 + .2 * i, 1.0 - .08 * i, 1.2, [(-.05, 0), (.02, .05), (.02, .14), (-.05, .19)])
    lathe(g, "Bronze", 2.5, .8, 2.4, [(.42, 0), (.46, .06), (.4, .05), (.05, .04)], 18)
    lathe(g, "GlassGreen", 2.4, .8, 2.44, [(.1, 0), (.2, .1), (.2, .34), (.07, .48), (.07, .64), (.12, .7), (.08, .7)], 12)
    C.tube(g, "Bronze", I4, C.curve([(2.66, .6, 2.5), (2.74, .8, 2.56), (2.72, 1.0, 2.7), (2.6, 1.06, 2.84)], 3), .035, .06, 5, .4)


def gore(g, c, z, prof, i, n, sizes, fields=("FabricBlue", "PlasterRed"), rim="Marble"):
    """돔 갈래 하나의 안쪽: 네모 우물과 꽃(위로 갈수록 작게). prof = 돔 옆모습 [(반지름, 높이)…], sizes = 마디마다 크기"""
    a = TAU * (i + .5) / n
    for (r0, h0), (r1, h1), q in zip(prof, prof[1:], sizes):
        M = AT(c[0], c[1], z) @ RZ(a - PI / 2) @ AT(0, (r0 + r1) / 2 * math.cos(PI / n), (h0 + h1) / 2) @ RX(math.atan2(h1 - h0, r1 - r0))
        w, h = (r0 + r1) * math.sin(PI / n) * .74, math.hypot(r0 - r1, h1 - h0) * .74
        pnl(g, fields[(i + round(q * 10)) % len(fields)], M, 0, 0, w * .8, h * .8, .05)
        C.frame(g, rim, M, w, h, .16, .14)
        rose(g, "Gold", M @ AT(0, 0, .05), .62 * q, 8)


def hearth(g):
    """큰 벽난로(등 = y 0, 폭 8, 높이 14, 옛 Fireplace 자리): 말린 기둥 받침 · 꽃줄 새긴 이맛돌 · 불꽃 문장을 단 굴뚝 몸 · 장작불"""
    bx(g, "MarbleDark", 0, -1.9, 0, 7.8, 3.8, .4, .06)
    for s in (-1, 1):
        C.tier(g, "Marble", s * 2.9, -1.3, .4, 1.4, 2.4, [(.1, 0), (.1, .3), (0, .5), (0, 3.6), (.1, 3.7), (.1, 3.9)])
        console(g, "Marble", C.front(s * 2.9, -2.5, 4.4), 1.1, 2.6, .9, False)
        K.rosette(g, "Gold", C.front(s * 2.9, -2.5, 1.25), .34, 8)
    bx(g, "Brick", 0, -.2, .4, 4.6, .4, 4.2, .02)
    bx(g, "Soot", 0, -.44, .4, 4.4, .1, 3.9, .02)
    C.tier(g, "Marble", 0, -1.4, 4.28, 7.4, 2.7, [(0, 0), (0, .3), (.06, .34), (.06, 1.3), (.2, 1.42), (.2, 1.6), (.4, 1.72), (.4, 1.98)])
    F_ = C.front(0, -2.81, 4.6)
    swag(g, F_, -3.3, 0, .92, .5, .0, 1, "Gold", .26, "Bronze", ("Gold",))
    swag(g, F_, 0, 3.3, .92, .5, .0, 2, "Gold", .26, "Bronze", ("Gold",))
    C.tier(g, "Marble", 0, -1.0, 6.26, 5.6, 2.0, [(.1, 0), (.1, .2), (0, .32), (0, 6.2), (.1, 6.3), (.1, 6.5), (.4, 6.8), (.4, 7.2)])
    F_ = C.front(0, -2.0, 6.6)
    pnl(g, "PlasterRed", F_, 0, 2.9, 4.6, 5.2, .05)
    C.frame(g, "Gold", F_ @ AT(0, 2.9, .05), 4.5, 5.1, .1, .08)
    C.wreath(g, "Gold", F_ @ AT(0, 3.0, .05), 1.5, 13)
    K.blaze(g, "Gold", F_ @ AT(0, 2.3, .05), .8, .14)
    for x, m in ((-3.3, "Bronze"), (3.3, "Terracotta")):
        lathe(g, m, x, -1.7, 6.26, [(.2, 0), (.24, .08), (.12, .2), (.36, .6), (.4, .9), (.2, 1.24), (.18, 1.4), (.28, 1.5), (.2, 1.5)], 16)
    for a, b, r in (((-1.4, -1.6, .8), (1.3, -1.2, .86), .24), ((-1.1, -.9, .84), (1.4, -1.8, .9), .22), ((-.6, -1.6, 1.2), (.7, -1.1, 1.3), .2)):
        C.tube(g, "WoodDark", I4, [a, b], r, r * .9, 9)
    C.coals(g, 0, -1.35, .5, 1.5, 11, "Coal")
    K.flame(g, 0, -1.4, .9, 2.5, .95, 7)
    for s in (-1, 1):
        lathe(g, "Bronze", s * 1.75, -2.5, .4, [(.24, 0), (.26, .08), (.09, .2), (.07, .8), (.16, .92), (.16, 1.04), (.02, 1.3)], 12)
        C.tube(g, "Iron", I4, [(s * 1.75, -2.5, .8), (s * 1.75, -.8, .8)], .06, .06, 6)
    g["LampPt"].box(0, -3.4, 2.4, .5, .5, .5)


def drape(g, w, h, m="Fabric", trim="FabricGold"):
    """옥좌 뒤 휘장(벽 = y 0, 폭 w, 위 끝 z h): 위에서 두 폭이 갈라져 양옆 금 끈에 묶인다. 가운데 원점"""
    for e in (-1, 1):
        def f(u, v, e=e):
            t = 1 - v                                                                   # v 0 = 아래
            tie = math.exp(-((t - .56) / .17) ** 2)
            x0 = w / 2
            wd = (w / 2) * (1 - min(1, t / .56) ** 1.4 * .7) if t < .56 else (w / 2) * (.3 + .12 * min(1, (t - .56) / .2))
            return (e * (x0 - (1 - u) * wd), -.42 - .16 * math.sin(u * 26) * (1 - .4 * tie), h * v)
        W.sheet(g, m, f, 40, 16, .08)
        W.sheet(g, trim, lambda u, v, e=e, f=f: V(f(u * .05, v)) + V((-e * .02, -.06, 0)), 1, 16, .06)
        z = h * .44
        C.tube(g, trim, I4, C.curve([(e * (w / 2 + .1), -.2, z + .3), (e * (w / 2 - w * .08), -.78, z), (e * (w / 2 - w * .165), -.3, z + .16)], 4), .12, .12, 8)
        lathe(g, trim, e * (w / 2 - .1), -.62, z - 1.5, [(.3, 0), (.26, .7), (.12, .9), (.2, 1.06), (.1, 1.3)], 10)
