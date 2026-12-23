# -*- coding: utf-8 -*-
"""kalodor_objects.py — 지열지대 지상의 물건: 부품(네모·원통)이나 옛 로마 틀로 서 있던 것을 메시로 다시 만든다. (2026-12-23)

  blender -b -P models/kalodor_objects.py              → KalodorObjects.fbx(9MB 넘으면 _1, _2 …) · KalodorObjects.json
  blender -b -P models/kalodor_objects.py -- 이름 …     → 그 틀만 지어 검사(파일은 안 씀)
약속은 kalodor_street.py 와 같다: 원점 = 바닥 가운데(간판 = 벽 자리·판 가운데 높이, 차양 = 천 가운데, 다리·수도교 = 옛 틀 그대로), 앞 = -y,
블렌더 (x, y, z) = 로블록스 (-x, z, y). 틀 이름 O_이름, 메시 이름 O번호_재질. 배치·부딪힘 상자는 회사/지열_물건조사.md 끝."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector  # noqa: E402

import hanok_lib as L  # noqa: E402
import kalodor_relics as C  # noqa: E402
import kalodor_wares as W  # noqa: E402
import kalodor_street as K  # noqa: E402
from kalodor_furn import ball, bx, lathe  # noqa: E402
from kalodor_relics import RX, RY, RZ, S as SC, T as AT  # noqa: E402
from kalodor_street import ash, bar, blaze, board, chain, face, flame, fr, frag, hexa, lash, limb, mould, plank, ribbon, rubble, shrub, tier  # noqa: E402

PI = math.pi
V = Vector
I4 = Matrix()


# ---------------------------------------------------------------- 도형
def slab(g, m, pts, n, t):
    """평평한 판: 둘레 점 pts 를 n 쪽으로 t 만큼 두껍게(가운데 점에서 별꼴로 보이는 둘레만)"""
    n = V(n) * t / 2
    K.loft(g, m, [[V(p) - n for p in pts], [V(p) + n for p in pts]])


def plate(g, m, M, pts, h, b=.06, z=0.0):
    """돋을새김 판: 둘레(가로, 세로)를 h 만큼 세우고 모서리를 접는다"""
    c = sum((V((*p, 0)) for p in pts), V()) / len(pts)
    ring = lambda s, zz: [M @ V((c.x + (p[0] - c.x) * s, c.y + (p[1] - c.y) * s, zz)) for p in pts]
    r = max(math.hypot(p[0] - c.x, p[1] - c.y) for p in pts)
    K.loft(g, m, [ring(1, z - .05), ring(1, z + h - b), ring(1 - b / r, z + h)])


def band(g, m, pts, w, t):
    """닫힌 둘레(x = 고정, y·z 면)를 도는 테: 안팎으로 w, 두께(x) t"""
    n, vs, fs = len(pts), [], []
    for i, p in enumerate(pts):
        a, b = (pts[i - 1] - p).normalized(), (pts[(i + 1) % n] - p).normalized()
        e = (b - a).normalized()
        o = V((0, e.z, -e.y))
        k = w / max(.5, abs(o.dot(V((0, (b.normalized()).z, -b.y)))))
        vs += [p + o * k * u + V((v * t / 2, 0, 0)) for u, v in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    for i in range(n):
        q = (i + 1) % n
        fs += [(i * 4 + k, i * 4 + (k + 1) % 4, q * 4 + (k + 1) % 4, q * 4 + k) for k in range(4)]
    g[m].add_mesh(vs, fs)


def arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def fronds(g, x, y, z, ln, n, seed, m="Herb", w=.16, up=(.35, 1.25), curl=.32):
    """잎 뭉치: 밑동에서 휘어 나온 긴 잎"""
    q = random.Random(seed)
    for i in range(n):
        k = ln * q.uniform(.65, 1.05)
        C.leaf(g, "Straw" if q.random() < .12 else m if i % 4 else "Garden", AT(x + .06 * math.cos(i * 2.4), y + .06 * math.sin(i * 2.4), z) @ RZ(i * 2.4 + q.random() * .4) @ RY(-q.uniform(*up)), k, k * w, .014, curl * q.uniform(.6, 1.2), 6)


def trail(g, x, y, z, ln, seed, m="Herb", out=.5):
    """그릇 전을 넘어 늘어진 덩굴 한 줄기"""
    q = random.Random(seed)
    a = q.random() * 6.3 if seed % 1 == 0 else seed
    c, s = math.cos(a), math.sin(a)
    P = C.curve([(x, y, z), (x + c * out * .7, y + s * out * .7, z + .14), (x + c * out, y + s * out, z - ln * .4), (x + c * out * .92 + .1 * s, y + s * out * .92, z - ln)], 4)
    C.tube(g, "Garden", I4, P, .025, .012, 5)
    for i, p in enumerate(P[2:]):
        for e in (-1, 1):
            C.leaf(g, m if (i + seed) % 5 else "Straw", AT(*p) @ RZ(a + e * 1.2 + .3 * math.sin(i * 3)) @ RY(.35), .22 + .05 * (i % 3), .16, .012, .2, 4)


def soil(g, x, y, z, r, seed=0):
    """흙 윗면: 도톰하고 우툴두툴"""
    n = 18
    ring = lambda f, h: [(x + r * f * (1 + .03 * math.sin(k * 2.7 + seed)) * math.cos(2 * PI * k / n), y + r * f * (1 + .03 * math.sin(k * 2.7 + seed)) * math.sin(2 * PI * k / n), z + h + .05 * f * math.sin(k * 1.9 + seed + f * 5)) for k in range(n)]
    K.loft(g, "Garden", [ring(1, -.15), ring(1, 0), ring(.7, .08), ring(.35, .12)])
    for i in range(6):
        a = seed + i * 2.4
        C.lump(g, "Garden" if i % 3 else "BasaltLight", AT(x + r * .7 * math.cos(a), y + r * .7 * math.sin(a), z + .07), .09, .07, .06, i, 8)


def pot(g, x, y, z, r, h, seed=0, kind=0, m="Terracotta"):
    """작은 화분 + 풀. kind = 0 떨기 · 1 잎 뭉치 · 2 늘어지는 덩굴 · 3 꽃"""
    lathe(g, m, x, y, z, [(r * .62, 0), (r * .66, .04), (r * .88, h * .74), (r, h * .76), (r * 1.02, h * .98), (r * .96, h), (r * .84, h * .98), (r * .8, h * .8)], 18)
    lathe(g, m, x, y, z - .02, [(r * .8, 0), (r * .86, .06), (r * .74, .07)], 18)
    lathe(g, "Garden", x, y, z + h * .84, [(r * .84, 0), (r * .5, .05), (.02, .07)], 14)
    t = z + h * .88
    if kind == 0:
        shrub(g, x, y, t, r * 3.0, seed, .15)
    elif kind == 1:
        fronds(g, x, y, t, r * 2.6, 15, seed)
    elif kind == 2:
        fronds(g, x, y, t, r * 1.3, 8, seed, w=.4)
        for i in range(5):
            trail(g, x, y, t, r * 1.5, seed + i, out=r * 1.15)
    else:
        shrub(g, x, y, t, r * 2.7, seed, .1, ("Fabric", "FabricGold", "Linen")[seed % 3])


# ---------------------------------------------------------------- 약방: 온실과 화분
def greenhouse(g):
    """지붕 온실: 벽돌 밑단 · 청동 살과 낱장 유리(깨진 장, 열린 창) · 활처럼 휜 지붕 · 용마루 장식, 안에 화분 단과 덩굴. 폭 26 깊이 22 높이 14.6"""
    q = random.Random(7)
    X, Y, Z0, ZE, N = 12.6, 10.5, 1.7, 7.4, 10
    st = 2 * X / N
    bx(g, "Brick", 0, 0, -.2, 25.4, 21.2, 1.5, .04)
    for ax, at, a in (("-y", -10.6, 12.7), ("+y", 10.6, 12.7), ("-x", -12.7, 10.6), ("+x", 12.7, 10.6)):
        face(g, ("Brick", "Brick", "PlasterRed", "Brick"), ax, at, -a, a, 0, 1.24, .42, 1.15, .1, 3, None, .04, 29)
    for s in (-1, 1):
        mould(g, "Travertine", -13.05, 13.05, s * 10.55, 1.22, .9, [(0, 0), (.06, .08), (.06, .36), (0, .46)], cuts=((s, -s, .3, .3),))
        bx(g, "Travertine", s * 12.6, 0, 1.24, .92, 20.2, .43, .05)
    A = [math.radians(d) for d in (0, 13, 27, 42, 58, 74, 90)]
    roof = [(.8 + (Y - .8) * math.cos(a), ZE + 5.4 * math.sin(a)) for a in A]                        # 한쪽 지붕의 (y, z)
    top = roof[-1][1]

    def pane(c, n, mode):
        """유리 한 장(네 귀). mode 0 성함 · 1 깨짐 · 2 없음"""
        c = [V(p) for p in c]
        mid = sum(c, V()) / 4
        c = [p.lerp(mid, .035) for p in c]
        n = V(n).normalized()
        if mode == 0:
            t = [p + n * q.uniform(-.02, .02) for p in c]
            slab(g, "GlassGreen", t, n, .06)
            if q.random() < .4:                                                                  # 아랫귀에 낀 흙과 재
                o = n * .05
                hs = [q.uniform(.05, .13), q.uniform(.02, .07), q.uniform(.02, .06), q.uniform(.03, .1), q.uniform(.05, .16)]
                slab(g, "Ash", [c[0] + o, c[1] + o] + [c[0].lerp(c[1], 1 - e / 4).lerp(c[3].lerp(c[2], 1 - e / 4), h) + o for e, h in enumerate(hs)], n, .03)
        elif mode == 1:                                                                          # 창틀에 남은 조각들
            for i in range(4):
                a, b, d = c[i], c[(i + 1) % 4], c[(i + 3) % 4]
                if q.random() < .8:
                    e, f = q.uniform(.3, .62), q.uniform(.25, .55)
                    slab(g, "GlassGreen", [a, a.lerp(b, e), a.lerp(mid, q.uniform(.45, .85)), a.lerp(d, f)], n, .06)
    for s in (-1, 1):
        P3 = lambda x, yz: V((x, s * yz[0], yz[1]))
        for i in range(N + 1):
            x = -X + st * i
            r = .15 if i % 5 == 0 else .1
            bx(g, "Bronze", x, s * Y, Z0 - .1, r * 2, r * 2.4, ZE - Z0 + .15, .03)
            C.tube(g, "Bronze", I4, C.curve([P3(x, p) for p in roof], 2), r, r, 8)
            lathe(g, "Bronze", x, s * Y, Z0 - .04, [(r * 2.1, 0), (r * 2.1, .1), (r * 1.4, .22), (r * 1.2, .3)], 14)
            C.tube(g, "Verdigris", I4, C.curve([(x, s * (Y + .02), ZE - 1.1), (x, s * (Y - .5), ZE - .5), (x, s * (Y - 1.2), ZE - .05), (x, s * (Y - 1.5), ZE + .5)], 4), .05, .05, 6)
        for z, r in ((Z0 + .06, .13), (4.55, .07), (ZE, .15)):
            bx(g, "Bronze" if r > .1 else "Verdigris", 0, s * Y, z - r, 2 * X, r * 2, r * 2, .03)
        for i in range(2 * N + 1):                                                                 # 처마 끝 잎 장식
            x = -X + st * i / 2
            C.leaf(g, "Verdigris", AT(x, s * (Y + .14), ZE - .05) @ RZ(s * PI / 2) @ RY(-1.25), .5 if i % 2 else .72, .3, .03, .22, 6)
        for p in roof[1:-1]:
            C.tube(g, "Verdigris", I4, [P3(-X, p), P3(X, p)], .06, .06, 6)
        for i in range(N):
            x0, x1 = -X + st * i + .1, -X + st * (i + 1) - .1
            for k, (a, b) in enumerate(((Z0 + .16, 4.5), (4.62, ZE - .13))):
                if k == 1 and i in ((2, 6) if s < 0 else (4, 8)):                                      # 위로 젖혀 연 창
                    t = .62
                    u = lambda x, z: V((x, s * (Y + math.sin(t) * (b - z)), b - math.cos(t) * (b - z)))
                    pane([u(x0 + .1, a), u(x1 - .1, a), u(x1 - .1, b), u(x0 + .1, b)], (0, s * math.cos(t), math.sin(t)), 0)
                    for m, n in (((x0, a), (x1, a)), ((x1, a), (x1, b)), ((x1, b), (x0, b)), ((x0, b), (x0, a))):
                        bar(g, "Verdigris", u(*m), u(*n), .12)
                    C.tube(g, "Iron", I4, [((x0 + x1) / 2, s * Y, a + .1), u((x0 + x1) / 2, a)], .035, .035, 6)
                    continue
                pane([(x0, s * Y, a), (x1, s * Y, a), (x1, s * Y, b), (x0, s * Y, b)], (0, s, 0), 1 if (i * 5 + k * 3 + (s > 0) * 4) % 17 == 4 else 0)
            for k in range(6):
                a, b = roof[k], roof[k + 1]
                n = V((0, s * (b[1] - a[1]), a[0] - b[0]))
                if k == 3 and i in ((1, 5, 7) if s < 0 else (2, 6)):                                       # 지붕 환기창
                    d = V((0, s * (a[0] - b[0]), a[1] - b[1])) if s > 0 else V((0, -(a[0] - b[0]), a[1] - b[1]))
                    R = Matrix.Rotation(-s * -.5, 3, "X")
                    d = R @ d
                    h = V((0, s * b[0], b[1]))
                    c = [h + d + V((x0 + .05, 0, 0)), h + d + V((x1 - .05, 0, 0)), h + V((x1 - .05, 0, 0)), h + V((x0 + .05, 0, 0))]
                    pane(c, d.cross(V((1, 0, 0))) * (1 if s > 0 else -1), 0)
                    for j in range(4):
                        bar(g, "Verdigris", c[j], c[(j + 1) % 4], .11)
                    C.tube(g, "Iron", I4, [((x0 + x1) / 2, s * a[0], a[1]), (c[0] + c[1]) / 2], .035, .035, 6)
                    continue
                v = (i * 7 + k * 11 + (s > 0) * 5) % 31
                pane([(x0, s * a[0], a[1]), (x1, s * a[0], a[1]), (x1, s * b[0], b[1]), (x0, s * b[0], b[1])], n, 1 if v in (6, 19) else 2 if v == 27 else 0)
    # 용마루
    bx(g, "Bronze", 0, 0, top - .22, 2 * X + .5, 1.75, .3, .06)
    bx(g, "Bronze", 0, 0, top + .06, 2 * X + .2, .9, .22, .05)
    for i in range(26):
        x = -X + .5 + i * (2 * X - 1) / 25
        for s in (-1, 1):
            C.tube(g, "Verdigris", AT(x, 0, top + .28) @ RX(PI / 2), [(s * a, b, 0) for a, b in [(0, 0), (.2, .14), (.3, .36), (.22, .55), (.08, .5), (.1, .38)]], .045, .03, 6)
        C.leaf(g, "Verdigris", AT(x, 0, top + .28) @ RY(-PI / 2), .8, .22, .05, 0, 5)
    for x in (-X, 0, X):
        lathe(g, "Bronze", x, 0, top + .2, [(.34, 0), (.36, .12), (.16, .24), (.13, .5), (.3, .72), (.34, .95), (.2, 1.18), (.08, 1.3), (.1, 1.4), (.02, 1.75)], 18)
    # 박공
    edge = lambda y: ZE + 5.4 * math.sqrt(max(0, 1 - max(0, (abs(y) - .8) / (Y - .8)) ** 2))
    for s in (-1, 1):
        x = s * X
        ys = [-Y + 2.1 * i for i in range(11)]
        C.tube(g, "Bronze", I4, C.curve([(x, -p[0], p[1]) for p in roof] + [(x, p[0], p[1]) for p in roof[::-1]], 2), .17, .17, 10)
        for z, r in ((Z0 + .06, .13), (ZE, .14)):
            bx(g, "Bronze", x, 0, z - r, r * 2, 2 * Y, r * 2, .03)
        for y in ys[1:-1]:
            bx(g, "Bronze" if abs(y) in (2.1,) else "Verdigris", x, y, Z0, .18, .18, edge(y) - Z0, .03)
        for i, (a, b) in enumerate(zip(ys, ys[1:])):
            door = s > 0 and i in (4, 5)
            a, b = a + .1, b - .1
            for k, (z0, z1) in enumerate(((Z0 + .16, 4.5), (4.62, ZE - .13))):
                if door:
                    continue
                pane([(x, a, z0), (x, b, z0), (x, b, z1), (x, a, z1)], (s, 0, 0), 1 if (i + k * 4 + (s > 0) * 2) % 11 == 6 else 0)
            if not door:
                bx(g, "Verdigris", x, (a + b) / 2, 4.5, .13, b - a, .12, .02)
            za, zb = edge(a) - .16, edge(b) - .16
            zs = [ZE + .14] + ([ZE + 2.6] if min(za, zb) > ZE + 3.4 else [])
            for k, z0 in enumerate(zs):
                z1 = (zs[k + 1] - .07,) * 2 if k + 1 < len(zs) else (za, zb)
                if min(z1) - z0 > .25:
                    pane([(x, a, z0 + .07 * k), (x, b, z0 + .07 * k), (x, b, z1[1]), (x, a, z1[0])], (s, 0, 0), 1 if (i * 3 + k) % 13 == 5 else 0)
                if k:
                    bx(g, "Verdigris", x, (a + b) / 2, z0 - .06, .12, b - a, .12, .02)
        # 박공 가운데 불꽃
        blaze(g, "Bronze", C.front(x + s * .1, 0, ZE + .5, s * PI / 2), .8, .14)
    for i, (y0, sg) in enumerate(((-2.0, 1), (2.0, -1))):                                            # 두 짝 문: 한 짝은 열려 있다
        t = 0 if i else 1.15
        u = lambda w, z: V((X + math.sin(t) * w, y0 + sg * math.cos(t) * w, z))
        for w in (.08, 1.86):
            bar(g, "Bronze", u(w, Z0 + .1), u(w, ZE - .2), .16)
        for z in (Z0 + .16, 3.2, 5.3, ZE - .22):
            bar(g, "Bronze", u(.08, z), u(1.86, z), .14)
        n = V((math.cos(t), -sg * math.sin(t), 0))
        slab(g, "Bronze", [u(.1, Z0 + .2), u(1.84, Z0 + .2), u(1.84, 3.15), u(.1, 3.15)], n, .08)
        for a, b in ((3.28, 5.22), (5.38, ZE - .3)):
            pane([u(.17, a), u(1.77, a), u(1.77, b), u(.17, b)], n, 0)
        W.torus(g, "Gold", AT(*(u(1.55, 3.6) + n * .14)) @ RZ(math.atan2(n.y, n.x)) @ RY(PI / 2), .16, .04, 14, 6)
    # 안: 두 단 화분 받침(양쪽) · 흙자리의 큰 나무 · 매단 바구니
    bx(g, "Travertine", 0, 0, 1.2, 24.2, 20.2, .12, .02)
    for s in (-1, 1):
        for y, z in ((9.2, 3.5), (7.6, 2.4)):
            for k in range(3):
                board(g, "WoodLight" if k % 2 else "Wood", AT(-.2, s * (y + .5 * (k - 1)), z), 22.6, .46, .13, k + int(y), 2)
        for x in (-11, -5.5, 0, 5.5, 10.6):
            plank(g, "Wood", (x, s * 9.75, 1.3), (x, s * 9.75, 3.45), .2, .2, int(x), (1, 0, 0), 0)
            plank(g, "Wood", (x, s * 6.95, 1.3), (x, s * 6.95, 2.35), .2, .2, int(x), (1, 0, 0), 0)
            plank(g, "Wood", (x, s * 6.9, 2.24), (x, s * 9.9, 3.34), .18, .16, int(x), (1, 0, 0), 0)
        for i, (x, r, h, k) in enumerate(((-10.6, .62, .95, 1), (-9.0, .5, .8, 3), (-7.1, .66, 1.0, 0), (-5.0, .48, .8, 2), (-3.2, .62, .9, 1), (-1.2, .5, .75, 3), (.8, .68, 1.0, 1), (3.0, .5, .8, 0), (4.9, .6, .95, 3), (7.0, .5, .75, 1), (8.9, .62, .9, 0))):
            pot(g, x, s * 9.3, 3.57, r, h, i + (s > 0) * 20, k)
        for i, (x, r, h, k) in enumerate(((-10.0, .5, .8, 2), (-7.6, .56, .85, 1), (-4.2, .5, .7, 3), (-2.0, .44, .7, 2), (2.0, .54, .85, 1), (4.0, .46, .7, 2), (6.2, .52, .8, 3), (9.6, .5, .8, 1))):
            pot(g, x, s * 7.5, 2.47, r, h, i + 40 + (s > 0) * 20, k, "Copper" if i == 4 else "Terracotta")
    for i, (x, h) in enumerate(((-8.4, 6.0), (-1.4, 7.2), (5.4, 5.6))):                                       # 가운데 큰 화분
        lathe(g, "Terracotta", x, 0, 1.3, [(.9, 0), (1.0, .1), (1.35, 1.3), (1.55, 1.36), (1.6, 1.7), (1.5, 1.76), (1.3, 1.7), (1.25, 1.4)], 26)
        soil(g, x, 0, 2.84, 1.3, i)
        limb(g, "Wood", [(x, 0, 2.7), (x + .2, .12, 2.7 + h * .35), (x - .05, -.1, 2.7 + h * .62)], [.26, .2, .16], 12, .05, i, 4)
        for k in range(5):
            a = 2.4 * k + i
            e = (x + .9 * math.cos(a), .9 * math.sin(a), 2.7 + h * (.72 + .06 * k))
            limb(g, "Wood", [(x, 0, 2.7 + h * (.44 + .04 * k)), (x + .4 * math.cos(a), .4 * math.sin(a), 2.7 + h * (.6 + .05 * k)), e], [.11, .08, .05], 7, .03, k, 3)
            fronds(g, *e, 1.5, 15, i * 9 + k, w=.3, up=(-.5, 1.1), curl=.2)
            if i == 1:
                for j in range(3):
                    ball(g, "FabricGold", e[0] + .3 * math.cos(j * 2.1), e[1] + .3 * math.sin(j * 2.1), e[2] - .25, .16, seg=10)
    for i, x in enumerate((-10.8, -5.0, 2.0, 8.6)):                                                             # 매단 바구니
        y = 1.6 * (-1) ** i
        z = 9.0 + .5 * (i % 2)
        chain(g, "Iron", (x, y, z + 1.3), (x, y, edge(y) - .1), 0, .3, .04)
        for k in range(3):
            a = 2 * PI * k / 3
            C.tube(g, "Iron", I4, [(x, y, z + 1.35), (x + .62 * math.cos(a), y + .62 * math.sin(a), z + .5)], .025, .025, 5)
        W.basket(g, x, y, z, .55, .55, None)
        fronds(g, x, y, z + .45, 1.1, 16, i + 70, w=.3)
        for k in range(8):
            trail(g, x, y, z + .5, 1.3 + .3 * (k % 3), i * 10 + k, out=.75)
    for s, x in ((-1, -X + st * 3), (1, -X + st * 6), (-1, -X + st * 9)):                                          # 살을 타고 오르는 덩굴
        P = C.curve([V((x + .16 * math.sin(k * 1.7), s * (max(0, yz[0]) - .2), yz[1] - .1)) for k, yz in enumerate([(Y, 3.6), (Y, 5.2), (Y, 6.6)] + roof[1:5])], 4)
        C.tube(g, "Garden", I4, P, .05, .02, 6)
        for k, p in enumerate(P[1:]):
            for e in (-1, 1):
                C.leaf(g, "Herb" if (k + e) % 4 else "Garden", AT(*p) @ RZ(e * .9 + k) @ RY(.3), .42, .32, .014, .2, 4)
    W.bucket(g, 10.4, -3.4, 1.32, .9)
    W.sack(g, 10.0, 4.4, 1.32, 1.1, "Linen", "Garden", .05, .4)
    g["LampPt"].box(0, 0, 8.2, .5, .5, .5)


def pot_urn(g):
    """큰 질항아리 화분: 말린 전 · 불꽃 새긴 띠 · 꽃 핀 떨기. 폭 2.8 높이 4.9"""
    lathe(g, "Terracotta", 0, 0, 0, [(.86, 0), (.92, .06), (.92, .2), (.76, .3), (.8, .4), (1.14, 1.0), (1.26, 1.5), (1.2, 1.86), (1.14, 1.94), (1.3, 2.02), (1.4, 2.12), (1.4, 2.22), (1.3, 2.28), (1.12, 2.22), (1.06, 2.0)], 36)
    for z, r in ((.98, 1.13), (1.8, 1.225)):
        W.torus(g, "Terracotta", AT(0, 0, z), r, .035, 36, 6)
    for i in range(6):
        a = PI / 3 * i
        blaze(g, "PlasterOchre", RZ(a) @ C.front(0, -1.17, 1.12) @ RX(-.12), .29, .07)
    soil(g, 0, 0, 2.02, 1.1, 3)
    shrub(g, 0, 0, 2.1, 2.7, 5, .12, "Fabric")
    shrub(g, .35, .3, 2.1, 1.9, 11, .1, "Fabric")
    fronds(g, -.3, -.4, 2.1, 1.1, 14, 2, w=.3)
    for i in range(6):
        trail(g, 0, 0, 2.12, .9 + .25 * (i % 3), 30 + i, out=1.42)


def pot_tub(g):
    """반 자른 술통 화분: 널 열여섯 · 쇠테 둘 · 약초 여러 포기. 폭 2.8 높이 4.4"""
    n = 16
    for i in range(n):
        a = 2 * PI * i / n
        h = 2.05 + .07 * ((i * 5) % 4)
        w = 2 * 1.1 * math.tan(PI / n) * .97
        rings = []
        for r, z in ((1.02, 0), (1.18, .7), (1.28, 1.4), (1.3, h)):
            rings.append([(RZ(a) @ V(p)) for p in ((r - .14, -w / 2 * r / 1.12, z), (r - .02, -w / 2 * r / 1.1, z), (r + .02, 0, z), (r - .02, w / 2 * r / 1.1, z), (r - .14, w / 2 * r / 1.12, z))])
        K.loft(g, "WoodLight" if i % 3 == 1 else "Wood", rings)
    for z, r in ((.34, 1.13), (1.5, 1.31)):
        lathe(g, "Iron", 0, 0, z, [(r - .06, 0), (r + .04, .02), (r + .05, .2), (r - .05, .22)], 32)
        for k in range(4):
            ball(g, "Iron", *(RZ(k * PI / 2 + .3) @ V((r + .04, 0, z + .11))), .055, seg=8)
    soil(g, 0, 0, 1.86, 1.16, 1)
    for i, (x, y, h) in enumerate(((-.5, -.35, 1.9), (.5, -.3, 2.3), (.05, .5, 2.5))):
        shrub(g, x, y, 1.92, h, i * 3 + 2, .2, "FabricBlue" if i != 1 else None)
    fronds(g, .1, -.75, 1.9, .95, 12, 9, w=.26)
    fronds(g, -.75, .4, 1.9, 1.0, 12, 10, w=.26)
    plank(g, "WoodLight", (.95, -.7, 1.6), (.98, -.76, 2.75), .3, .06, 3, (0, 1, 0), 0)                       # 이름 적은 쪽나무
    for k in range(3):
        bx(g, "Soot", .97, -.79 - .005 * k, 2.35 + .12 * k, .2, .03, .03, 0)


def pot_stone(g):
    """네모 돌화분: 틀 판과 불꽃 새김 · 이 빠진 갓돌 · 넘쳐 늘어진 고사리. 폭 2.9 높이 4"""
    tier(g, "MarbleDark", 0, 0, 0, 2.5, 2.5, [(.1, 0), (.1, .22), (.02, .34), (0, .4), (0, 1.8), (.06, 1.9), (.2, 1.98), (.2, 2.26), (.14, 2.32)], ((1, -1, 2.2, .3), (-1, 1, .2, .2)))
    for k in range(4):
        M = RZ(PI / 2 * k) @ C.front(0, -1.24, 1.1)
        C.frame(g, "Marble", M, 1.96, 1.2, .14, .08)
        blaze(g, "Bronze", RZ(PI / 2 * k) @ C.front(0, -1.24, .72), .4, .09)
    soil(g, 0, 0, 2.3, 1.05, 6)
    for i, (x, y, ln, n) in enumerate(((0, 0, 2.1, 24), (.55, -.45, 1.4, 14), (-.55, .4, 1.5, 14), (-.5, -.55, 1.2, 12), (.55, .5, 1.3, 12))):
        fronds(g, x, y, 2.34, ln, n, i + 3, w=.17, up=(.3, 1.35), curl=.34)
    for i in range(8):
        trail(g, .9 * math.cos(i * .8), .9 * math.sin(i * .8), 2.36, .9 + .3 * (i % 3), i * .8 + .001, out=.72)


# ---------------------------------------------------------------- 간판
def sign(emblem):
    def one(g):
        yc, w, h = -3.0, 2.1, 1.75
        out = [(-w, -h), (-w * .55, -h - .3), (0, -h - .42), (w * .55, -h - .3), (w, -h), (w, h * .82), *[(w * math.cos(a), h * .82 + .8 * math.sin(a)) for a in (PI / 8 * k for k in range(1, 8))], (-w, h * .82)]
        lo = lambda y: -h - .42 * max(0, 1 - (abs(y) / w) ** 1.4)
        hi = lambda y: h * .82 + .8 * math.sqrt(max(0, 1 - (y / w) ** 2))
        for i in range(5):                                                                     # 널 다섯 장
            a, b = -w + 2 * w * i / 5 + .025, -w + 2 * w * (i + 1) / 5 - .025
            ts = [a, (a + b) / 2, b]
            t = .2 + .02 * (i % 3)
            q = [(y, lo(y)) for y in ts] + [(y, hi(y)) for y in ts[::-1]]
            K.loft(g, "Wood" if i == 3 else "WoodLight", [[(x, yc + y, z) for y, z in q] for x in (-t, t)])
        pts = [V((0, yc + y, z)) for y, z in out]
        band(g, "Iron", pts, .16, .56)                                                            # 쇠 테
        for p in pts[::2]:
            for s in (-1, 1):
                ball(g, "Bronze", p.x + s * .29, p.y, p.z, .085, seg=8)
        for s in (-1, 1):
            emblem(g, C.front(s * .22, yc, 0, s * PI / 2))
        # 까치발
        bx(g, "Iron", 0, -.06, 1.2, .8, .16, 3.1, .05)
        for z in (1.5, 4.0):
            for x in (-.22, .22):
                ball(g, "Bronze", x, -.16, z, .09, seg=8)
        za = 3.45
        C.tube(g, "Iron", I4, [(0, 0, za), (0, -5.3, za)], .13, .11, 10)
        lathe(g, "Bronze", 0, -5.3, za - .28, [(.05, 0), (.16, .1), (.2, .28), (.14, .44), (.05, .52), (.02, .8)], 14)
        C.tube(g, "Iron", I4, C.curve([(0, -.1, 1.5), (0, -.5, 2.0), (0, -.8, 2.7), (0, -1.5, za - .1)], 5), .09, .07, 8)
        for y, z, r, a, s in ((-.42, 2.86, .4, -.6, 1), (-3.9, za + .52, .42, -PI / 2, -1), (-2.1, za + .44, .34, -PI / 2, 1)):       # 소용돌이
            C.tube(g, "Iron", AT(0, y, z) @ RY(PI / 2) @ RZ(PI / 2), C.spiral(r, .07, 1.5, 26, a, s), .07, .04, 7)
        for y in (-1.7, -4.3):
            W.torus(g, "Iron", AT(0, y, za - .1) @ RX(PI / 2), .24, .05, 14, 6)
            zt = hi(y - yc) + .14
            W.torus(g, "Iron", AT(0, y, zt + .1) @ RY(PI / 2), .15, .05, 12, 6)
            n = 3
            for k in range(n):                                                                    # 사슬 세 고리
                W.torus(g, "Iron", AT(0, y, zt + .25 + (za - .36 - zt - .22) * (k + .5) / n) @ (RY(PI / 2) if k % 2 else RX(PI / 2)) @ (Matrix.Diagonal((.7, 1.35, 1, 1)) if not k % 2 else Matrix.Diagonal((1.35, .7, 1, 1))), .16, .042, 12, 6)
    one.__doc__ = "매단 간판(판 4.4 × 4.6): " + emblem.__doc__
    return one


def em_smith(g, M):
    """모루와 엇걸린 망치, 튀는 불꽃"""
    plate(g, "Iron", M, [(-1.0, -1.5), (1.0, -1.5), (.86, -1.16), (-.86, -1.16)], .2)
    plate(g, "Iron", M, [(-.86, -1.2), (.86, -1.2), (.42, -.86), (.36, -.62), (-.36, -.62), (-.42, -.86)], .16)
    plate(g, "Iron", M, [(-.62, -.66), (.62, -.66), (.98, -.36), (.98, -.02), (-.95, -.02), (-1.6, -.12), (-.92, -.4)], .24)
    N = M @ AT(.12, .74, .16) @ RZ(.62)
    C.tube(g, "WoodLight", N, [(-1.35, 0, .02), (0, 0, .05), (.62, 0, .05)], .09, .1, 8)
    plate(g, "Bronze", N, [(.42, -.5), (.78, -.56), (.86, -.3), (.86, .3), (.78, .56), (.42, .5)], .26, z=-.06)
    for a, r in ((1.1, .5), (1.75, .62), (2.4, .5), (3.0, .42)):
        c, s = math.cos(a), math.sin(a)
        ribbon(g, "Gold", M @ AT(-.95, .06, 0), [(c * .2, s * .2), (c * .2 + c * r * .5 - .06 * s, s * .2 + s * r * .5), (c * (.2 + r), s * (.2 + r))], [.03, .08, .015], .1)


def em_inn(g, M):
    """초승달과 별, 거품 넘친 술잔"""
    ribbon(g, "Gold", M @ AT(-.35, .62, 0), arc(0, 0, .86, .9, 5.1, 16), [.02 + .3 * math.sin(PI * i / 16) for i in range(17)], .16)
    for x, y, r in ((.55, 1.4, .26), (1.05, .72, .18), (.25, .75, .15)):
        plate(g, "Gold", M @ AT(x, y, 0), [(r * (1 if k % 2 == 0 else .42) * math.cos(PI / 5 * k + PI / 2), r * (1 if k % 2 == 0 else .42) * math.sin(PI / 5 * k + PI / 2)) for k in range(10)], .1, .03)
    N = M @ AT(.42, -1.0, 0)
    plate(g, "WoodLight", N, [(-.52, -.62), (.52, -.62), (.6, .5), (-.6, .5)], .26)
    for y in (-.42, .28):
        plate(g, "Iron", N, [(-.6, y), (.6, y), (.61, y + .16), (-.61, y + .16)], .33, .03)
    ribbon(g, "WoodLight", N, arc(.62, -.04, .38, -1.4, 1.4, 10), [.09] * 11, .16)
    for i, (x, y, r) in enumerate(((-.42, .56, .22), (-.1, .66, .28), (.26, .62, .25), (.52, .5, .18), (-.55, .3, .13))):
        C.lump(g, "Linen", N @ AT(x, y, .14), r, r * .85, .2, i, 14)


def em_herb(g, M):
    """절구와 공이, 잎 달린 약초 가지"""
    plate(g, "Travertine", M, [(-.5, -1.6), (.5, -1.6), (.36, -1.3), (.72, -.98), (.98, -.42), (1.0, -.2), (-1.0, -.2), (-.98, -.42), (-.72, -.98), (-.36, -1.3)], .3)
    plate(g, "Travertine", M, [(-1.12, -.24), (1.12, -.24), (1.12, 0), (-1.12, 0)], .38)
    C.tube(g, "Bronze", M @ AT(0, 0, .14), [(.35, -.05, 0), (.72, .62, 0), (1.05, 1.22, 0)], .1, .15, 10)
    ball(g, "Bronze", *(M @ V((1.08, 1.28, .14))), .22, seg=12)
    P = C.curve([(-.3, 0, .08), (-.42, .6, .1), (-.36, 1.1, .1), (-.62, 1.75, .1)], 5)
    C.tube(g, "Verdigris", M, P, .05, .03, 6)
    for i, p in enumerate(P[3:-1:2]):
        for e in (-1, 1):
            C.leaf(g, "Verdigris", M @ AT(p.x, p.y, .1) @ RZ(PI / 2 + e * (.95 - .05 * i)), .72 - .06 * i, .34, .05, .08, 6)
    C.leaf(g, "Verdigris", M @ AT(P[-1].x, P[-1].y, .1) @ RZ(1.9), .45, .24, .05, .08, 6)


def em_store(g, M):
    """묶은 자루와 쌓인 돈"""
    N = M @ AT(-.3, -.2, 0)
    pts = [(-.62, -1.2), (0, -1.32), (.62, -1.2), (.98, -.7), (.98, -.1), (.66, .44), (.26, .78), (-.26, .78), (-.66, .44), (-.98, -.1), (-.98, -.7)]
    c = V((0, -.35, 0))
    K.loft(g, "FabricGold", [[N @ (c + (V((*p, 0)) - c) * s + V((0, 0, z))) for p in pts] for s, z in ((1, -.05), (1, .1), (.88, .24), (.6, .36), (.2, .41))])
    plate(g, "FabricGold", N, [(-.2, .8), (.2, .8), (.5, 1.42), (.2, 1.3), (0, 1.5), (-.22, 1.3), (-.5, 1.42)], .2)
    ribbon(g, "Straw", N, [(-.36, .76), (0, .72), (.36, .76)], [.09, .1, .09], .3)
    for x in (-.4, 0, .42):
        ribbon(g, "Leather", N @ AT(x, 0, .24), [(0, .5), (x * .3, .1), (x * .16, -.5)], [.02, .035, .01], .06)
    for i, (x, y) in enumerate(((1.12, -1.35), (1.16, -1.12), (1.08, -.89), (1.14, -.66))):
        W.turn(g, "Gold", M @ AT(x, y, .1) @ RX(PI / 2 + .12), [(.42, 0), (.46, .03), (.46, .15), (.42, .18)], 18)
    W.turn(g, "Gold", M @ AT(1.0, .5, 0), [(.5, -.04), (.5, .1), (.44, .13), (.4, .09), (.2, .09)], 24)
    blaze(g, "Bronze", M @ AT(1.0, .28, .08), .22, .08)


def em_bath(g, M):
    """김 오르는 물그릇"""
    plate(g, "Bronze", M, [(-.42, -1.62), (.42, -1.62), (.2, -1.32), (.2, -1.12), (.92, -.8), (1.28, -.3), (-1.28, -.3), (-.92, -.8), (-.2, -1.12), (-.2, -1.32)], .3)
    plate(g, "Bronze", M, [(-1.42, -.34), (1.42, -.34), (1.42, -.1), (-1.42, -.1)], .38)
    ribbon(g, "Silver", M, [(-1.1 + .2 * k, -.02 + .05 * math.sin(k * 1.6)) for k in range(12)], [.07] * 12, .22)
    for x, h, s in ((-.72, 1.35, 1), (0, 1.75, -1), (.72, 1.3, 1)):
        ribbon(g, "Silver", M @ AT(x, .18, 0), [(s * .2 * math.sin(k * .85), h * k / 9) for k in range(10)] + [(s * .2 * math.sin(7.65) - s * .24, h * 1.0), (s * .2 * math.sin(7.65) - s * .3, h * .86)], [.03, .07, .1, .12, .12, .11, .1, .08, .07, .06, .05, .03], .14)


def em_boat(g, M):
    """돛단배와 물결"""
    plate(g, "Bronze", M, [(-1.5, -.42), (-1.0, -1.0), (.8, -1.0), (1.55, -.24), (1.1, -.42)], .3)
    ribbon(g, "Gold", M, [(-1.4, -.52), (0, -.62), (1.2, -.46)], [.05, .06, .05], .36)
    C.tube(g, "WoodLight", M @ AT(0, 0, .12), [(-.05, -.5, 0), (-.05, 1.7, 0)], .075, .055, 8)
    for pts, m in (([(.06, 1.55), (.5, .98), (1.04, .3), (1.16, -.12), (.6, -.2), (.06, -.16)], "Linen"), ([(-.2, 1.3), (-.2, -.16), (-.7, -.2), (-1.02, -.12), (-.72, .5)], "Linen")):
        c = sum((V((*p, 0)) for p in pts), V()) / len(pts)
        K.loft(g, m, [[M @ (c + (V((*p, 0)) - c) * s + V((0, 0, z))) for p in pts] for s, z in ((1, 0), (1, .1), (.6, .2), (.2, .24))])
    for y, o in ((-1.22, 0), (-1.5, .4)):
        ribbon(g, "Verdigris", M, [(-1.6 + .2 * k, y + .08 * math.sin(k * 1.5 + o)) for k in range(17)], [.05] * 17, .16)


# ---------------------------------------------------------------- 차양
def awning(w, d, rx, cloth, post=None, drop=3.4, doc=""):
    def one(g):
        n = round(w / 1.95) | 1
        t = math.tan(math.radians(rx))
        y0, y1 = -d / 2, d / 2
        ribs = [-w / 2 + .3 + (w - .6) * i / max(2, round(w / 6)) for i in range(max(2, round(w / 6)) + 1)]

        def z(x, v):                                                                            # v 0 = 앞(낮음) … 1 = 벽
            k = min(abs(x - r) for r in ribs)
            return (y0 + (y1 - y0) * v) * t - .42 * math.sin(PI * v) * min(1, k / 2.2) ** .8 + .03 * math.sin(x * 5)
        for i in range(n):
            m = cloth[i % 2]
            P = lambda u, v: (-w / 2 + w * (i + u) / n, y0 + (y1 - y0) * v, z(-w / 2 + w * (i + u) / n, v))
            W.sheet(g, m, P, 6, 12, .09)

            def flap(u, v):
                p = P(u, 0)
                return (p[0], y0 - .06 - .14 * v * math.sin(u * PI * 3 + i), p[2] + .04 - (.3 + 1.0 * math.sin(PI * u) ** .6) * v)
            W.sheet(g, m, flap, 10, 4, .08)
            W.sheet(g, "FabricGold", lambda u, v: V(flap(u, .92 + .08 * v)), 10, 1, .13)
            for q in (.25, .5, .75):
                W.turn(g, "FabricGold", AT(*flap(q, 1)) @ RX(PI), [(.04, -.05), (.06, .03), (.035, .08), (.06, .2), (.04, .28)], 6)
        for x, y in ((w * .19, d * .08), (-w * .31, -d * .22)):                                          # 덧댄 헝겊
            W.sheet(g, "Leather", lambda u, v: (x + 1.3 * u + .1 * v, y + 1.0 * v - .12 * u, z(x + 1.3 * u, (y + v - y0) / d) + .07), 5, 5, .05)
        up = lambda v: (y0 + (y1 - y0) * v) * t - .2
        for v, r in ((.03, .13), (.97, .11)):
            limb(g, "Wood", [(-w / 2 - .35, y0 + d * v, up(v)), (0, y0 + d * v, up(v) - .04), (w / 2 + .35, y0 + d * v, up(v))], [r, r * 1.05, r * .95], 10, .03, v * 9, 3)
        for i, x in enumerate(ribs):
            limb(g, "Wood", [(x, y1, up(1) - .04), (x, 0, up(.5) - .06), (x, y0 - .2, up(-.02) - .02)], [.12, .11, .1], 10, .03, i, 3)
            for v in (.03, .97):
                lash(g, (x, y0 + d * v, up(v)), (0, 1, 0), .2, 3, .05)
            if not post:                                                                               # 벽에 박은 쇠 버팀
                C.tube(g, "Iron", I4, C.curve([(x, y1 - .05, -drop + up(1)), (x, y1 - d * .22, -drop * .72 + up(1)), (x, y1 - d * .5, up(.5) - .7), (x, y1 - d * .68, up(.32) - .16)], 5), .085, .07, 8)
                bx(g, "Iron", x, y1 - .02, up(1) - drop - .4, .5, .14, .9, .04)
        for x in post or ():
            zb, y = -12.4, -3.6
            limb(g, "Wood", [(x, y, zb), (x + .05, y, zb / 2), (x, y, (y * t) - .35)], [.36, .32, .28], 14, .04, x, 4)
            frag(g, "BasaltLight", AT(x, y, zb - .1) @ RZ(.3 * x), 1.5, 1.4, .8, int(x) + 30, 6, .3)
            lash(g, (x, y, -1.4), (0, 0, 1), .32, 5, .06)
            for s in ((-1 if x > 0 else 1),):
                limb(g, "Wood", [(x, y, -3.3), (x + s * 1.9, y + .02, y * t - .5)], [.13, .11], 9, .03, s, 3)
    one.__doc__ = "차양(%g × %g): 처진 줄무늬 천 · 술 달린 드림 · 나무 살과 %s" % (w, d, "기둥" if post else "쇠 버팀")
    return one

# ---------------------------------------------------------------- 화로
def brazier(g):
    """세발 청동 화로(옛 Brazier 자리): 말린 다리 셋 · 받침 고리와 사슬 · 골 진 불 그릇 · 숯과 불꽃. 높이 4.6(불 6.6)"""
    tier(g, "Basalt", 0, 0, -.5, 3.5, 3.5, [(0, 0), (0, .62), (-.1, .72)], ((1, -1, .7, .3), (-1, 1, .7, .18)), .1)
    for k in range(3):
        a = 2 * PI * k / 3 - PI / 2
        c, s = math.cos(a), math.sin(a)
        K.scroll_leg(g, "Bronze", a, [(1.02, 4.0), (1.42, 3.72), (1.38, 3.1), (1.0, 2.3), (.86, 1.5), (1.06, .8), (1.42, .46), (1.66, .56), (1.62, .82), (1.44, .8)], .15, .8)
        lathe(g, "Bronze", 1.36 * c, 1.36 * s, .2, [(.34, 0), (.36, .08), (.24, .16), (.12, .26)], 16)
        for b, q in ((0, .7), (.5, .5), (-.5, .5)):                                                       # 전 위의 불꽃 꼭지
            C.leaf(g, "Bronze", RZ(a) @ AT(1.7, 0, 4.42) @ RX(PI / 2) @ RZ(PI / 2) @ RX(b) @ RY(-.1), q, .24, .035, .1, 5)
        b = a + 2 * PI / 3
        chain(g, "Bronze", (.98 * c, .98 * s, 2.32), (.98 * math.cos(b), .98 * math.sin(b), 2.32), .42, .24, .035)
    W.torus(g, "Bronze", AT(0, 0, 1.44), .86, .07, 32, 8)
    lathe(g, "Bronze", 0, 0, 1.36, [(.02, 0), (.7, .04), (.84, .1), (.7, .14), (.02, .12)], 28)
    C.coals(g, 0, 0, 1.52, .55, 6, None)
    K.fire_bowl(g, 0, 0, 2.72, 1.68, 1.78)
    C.wreath(g, "Bronze", C.front(0, -1.2, 3.75) @ RX(-.62), .34, 9)
    ash(g, .8, -.9, .2, 1.1, .7, .14, .4)
    ash(g, -.9, .8, .2, .8, .6, .1, .1)
    g["LampPt"].box(0, 0, 5.9, .6, .6, .6)


def brazier_stand(g):
    """금고 앞 화로: 틀 판과 불꽃을 새긴 돌받침 + 청동 불 그릇. 폭 3.6 높이 5.6(불 7.4)"""
    tier(g, "BasaltLight", 0, 0, -.3, 2.9, 2.9, [(.12, 0), (.12, .6), (0, .8), (-.1, .9)], ((1, -1, .8, .25),))
    tier(g, "MarbleDark", 0, 0, .55, 2.4, 2.4, [(0, 0), (0, 2.6), (.08, 2.7), (.24, 2.8), (.24, 3.05), (.16, 3.12)], ((-1, -1, 3.0, .26), (1, 1, 1.0, .16)))
    for k in range(4):
        M = RZ(PI / 2 * k)
        C.frame(g, "Marble", M @ C.front(0, -1.19, 1.9), 1.9, 2.1, .15, .09)
        blaze(g, "Bronze", M @ C.front(0, -1.19, 1.42), .55, .12)
    K.fire_bowl(g, 0, 0, 3.6, 1.8, 1.9)
    for i in range(4):
        K.scroll_leg(g, "Bronze", PI / 2 * i + PI / 4, [(.6, 3.7), (1.1, 3.75), (1.42, 4.2), (1.5, 4.7), (1.66, 4.95), (1.8, 4.8), (1.7, 4.66)], .08, 0)
    ash(g, .7, -.8, 3.6, .8, .5, .12, .4)
    g["LampPt"].box(0, 0, 6.8, .5, .5, .5)


# ---------------------------------------------------------------- 가판과 좌판
def heap(g, x, y, z, r, m, size, n, seed=0, squash=1.0):
    """과일·덩이 더미"""
    for i in range(n):
        a, q = i * 2.4 + seed, r * math.sqrt((i + .3) / n)
        ball(g, m[i % len(m)] if isinstance(m, tuple) else m, x + q * math.cos(a), y + q * math.sin(a), z + (r - q) * .55 + size * .5, size, size * squash, 10)


def tray(g, x, y, z, w, d, tilt=0.0, rz=0.0):
    """낮은 널 상자"""
    def one(g):
        board(g, "WoodLight", AT(0, 0, .06), w, d, .1, 1, 2)
        for s in (-1, 1):
            board(g, "Wood", AT(0, s * d / 2, .3) @ RX(PI / 2), w + .1, .6, .1, 2 + s, 2)
            board(g, "Wood", AT(s * w / 2, 0, .3) @ RZ(PI / 2) @ RX(PI / 2), d - .06, .6, .1, 5 + s, 2)
        for a in (-1, 1):
            for b in (-1, 1):
                bx(g, "WoodLight", a * (w / 2 - .1), b * (d / 2 - .1), .02, .14, .14, .64, .02)
    L.transformed(g, AT(x, y, z) @ RZ(rz) @ RX(tilt), one)


def trestle(g, w, d, h, seed=0, cloth=None):
    """널 넉 장 탁자(가운데 원점)"""
    n = 4
    for i in range(n):
        board(g, "WoodLight" if i % 2 else "Wood", AT(.06 * (i % 3 - 1), -d / 2 + d * (i + .5) / n, h - .1), w, d / n * .97, .2, i + seed, 3)
    for x in (-w * .36, w * .36):
        plank(g, "Wood", (x - .1, -d * .42, 0), (x - .1, d * .36, h - .2), .28, .24, seed, (1, 0, 0), 0)
        plank(g, "Wood", (x + .12, d * .42, 0), (x + .12, -d * .36, h - .2), .28, .24, seed + 3, (1, 0, 0), 0)
        W.turn(g, "Iron", AT(x - .28, .0, h * .5) @ RY(PI / 2), [(.05, 0), (.1, .02), (.1, .56), (.05, .58)], 10)
    plank(g, "Wood", (-w * .4, 0, h * .36), (w * .4, 0, h * .36), .3, .18, seed, grain=1)
    if cloth:                                                                                         # 앞으로 늘어뜨린 천
        W.sheet(g, cloth, lambda u, v: (-w * .3 + w * .6 * u, -d / 2 - .08 - .1 * v * (1 + math.sin(u * 17)) if v > .4 else -d * .1 - (d * .4 + .08) * v / .4, h + .05 - (max(0, v - .4) / .6) * (1.5 + .15 * math.sin(u * 7))), 26, 12, .05)
        W.sheet(g, "FabricGold", lambda u, v: (-w * .3 + w * .6 * u, -d / 2 - .1 - .1 * (1 + math.sin(u * 17)), h + .05 - 1.5 - .15 * math.sin(u * 7) - .14 * v), 26, 1, .07)


def market_stall(g):
    """시장 가판(옛 Market_Stall 자리): 통나무 기둥 · 처진 줄무늬 천 · 과일과 항아리를 벌인 널 판매대. 폭 7.8 깊이 6 높이 7.4"""
    w, d = 7.6, 5.6
    for x in (-3, 3):
        for y, h in ((-2.05, 6.0), (2.05, 6.7)):
            limb(g, "Wood", [(x, y, -.4), (x * 1.01, y, h * .5), (x, y, h + .4)], [.2, .18, .15], 12, .035, x + y, 4)
            lathe(g, "Bronze", x, y, h + .34, [(.16, 0), (.21, .05), (.12, .18), (.17, .3), (.02, .58)], 14)
            frag(g, "BasaltLight", AT(x + .1, y, -.1) @ RZ(x + y), .95, .85, .5, int(x + y) + 9, 6, .3)
            lash(g, (x, y, h - .2), (0, 0, 1), .18, 4, .045)
            plank(g, "Wood", (x, y * .95, h - 1.5), (x - math.copysign(1.25, x), y * .95, h - .15), .18, .16, 3, (0, 1, 0), 0)
    for y, h in ((-2.05, 6.0), (2.05, 6.7)):
        limb(g, "Wood", [(-w / 2, y, h), (0, y, h - .05), (w / 2, y, h)], [.12, .13, .11], 10, .03, y, 3)
    z = lambda u, v: 5.78 + 1.15 * v - .5 * math.sin(PI * v) * (.5 + .5 * abs(math.sin(PI * 2 * u))) + .04 * math.sin(u * 50) + .16
    n = 5
    for i in range(n):
        m = "Linen" if i % 2 else "Fabric"
        P = lambda u, v: (-w / 2 + w * (i + u) / n, -d / 2 + d * v, z((i + u) / n, v))
        W.sheet(g, m, P, 6, 10, .08)

        def flap(u, v):
            p = P(u, 0)
            return (p[0], -d / 2 - .05 - .1 * v * math.sin(u * PI * 3 + i), p[2] + .03 - (.28 + .8 * math.sin(PI * u) ** .6) * v)
        W.sheet(g, m, flap, 10, 4, .07)
        W.sheet(g, "FabricGold", lambda u, v: V(flap(u, .92 + .08 * v)), 10, 1, .11)
    L.transformed(g, AT(0, -1.75, 0), lambda t: trestle(t, 6.9, 1.9, 2.4, 2, "FabricBlue"))
    tray(g, -2.35, -1.75, 2.42, 1.7, 1.5, .1)
    heap(g, -2.35, -1.75, 2.62, .6, ("Fabric", "Terracotta", "Fabric"), .19, 16, 1)
    tray(g, 2.4, -1.75, 2.42, 1.7, 1.5, .1)
    heap(g, 2.4, -1.75, 2.62, .6, ("Cheese", "FabricGold"), .17, 18, 2)
    for x, s in ((-.95, .34), (-.3, .28), (.3, .36)):
        L.transformed(g, AT(x, -1.45, 2.42) @ RZ(x * 3) @ SC(s), K.amphora)
    W.scales(g, .95, -2.2, 2.42, .55, .1)
    W.bottle(g, -.6, -2.2, 2.42, "GlassGreen", .7)
    W.bottle(g, -.25, -2.3, 2.42, "Amber", .6)
    L.transformed(g, AT(3.55, .8, 0) @ RZ(.6) @ SC(.62), K.amphora)
    L.transformed(g, AT(2.6, 1.4, 0) @ RZ(1.6) @ SC(.55), K.amphora)
    W.sack(g, -2.4, .7, 0, 1.0, "Linen", "Straw", .05, .3)
    W.sack(g, -1.2, 1.3, 0, .85, "Leather", None, -.05, 1.1)
    W.basket(g, 0.5, 1.2, 0, .7, .7, ("Herb", "Garden"))
    for i, x in enumerate((-2.2, -1.5, 1.6, 2.2)):                                                       # 매달아 둔 것
        if i % 2:
            W.braid(g, x, -1.95, 5.85, 6)
        else:
            W.bunch(g, x, -1.95, 5.85, .9, "Herb")


def stall_food(g):
    """잡화점 앞 좌판 가: 기울인 널 상자에 담은 과일·채소·치즈. 폭 8 깊이 4 높이 4.4"""
    trestle(g, 7.9, 3.7, 2.5, 4, None)
    for i, (x, m, s, n) in enumerate(((-2.7, ("Fabric", "PlasterRed"), .22, 22), (0, ("FabricGold", "Cheese"), .2, 26), (2.7, ("Herb", "Herb", "Garden"), .27, 15))):
        bx(g, "Wood", x, .95, 2.48, 2.3, .3, .55, .04)
        tray(g, x, -.55, 2.66, 2.45, 2.3, .22)
        L.transformed(g, AT(x, -.55, 2.78) @ RX(.22), lambda t: heap(t, 0, 0, .06, .92, m, s, n, i))
    W.cheese(g, -2.9, 1.45, 3.02, .42, .32)
    W.cheese(g, -2.1, 1.4, 3.02, .36, .3, False)
    W.basket(g, 0, 1.3, 2.52, .52, .5, ("Bread",))
    W.bottle(g, 1.7, 1.45, 2.52, "GlassGreen", .8)
    W.bottle(g, 2.1, 1.5, 2.52, "Amber", .75)
    L.transformed(g, AT(2.95, 1.45, 2.52) @ SC(.36), K.amphora)
    W.sack(g, -4.1, -.9, 0, .95, "Linen", "Straw", .06, .2)
    W.basket(g, 1.6, -1.2, 0, .72, .8, ("Terracotta", "Bread"))
    for i in range(3):                                                                                 # 값 적은 쪽널
        x = -2.7 + 2.7 * i
        L.transformed(g, AT(x, -1.72, 2.86) @ RX(-.25), lambda t: (bx(t, "WoodLight", 0, 0, 0, .62, .06, .4, .02), bx(t, "Soot", 0, -.035, .22, .4, .02, .04, 0), bx(t, "Soot", -.06, -.035, .12, .26, .02, .04, 0)))


def stall_ware(g):
    """잡화점 앞 좌판 나: 청동 그릇·접은 천·항아리·등. 폭 8 깊이 4 높이 4.8"""
    trestle(g, 7.9, 3.7, 2.5, 9, "Fabric")
    board(g, "Wood", AT(0, 1.35, 3.5), 7.4, .8, .14, 4, 2)                                               # 뒤 선반
    for x in (-3.3, 0, 3.3):
        bx(g, "Wood", x, 1.35, 2.48, .16, .7, .98, .02)
    for x, r, h in ((-3.0, .5, .5), (-1.9, .4, .36), (-3.1, .34, .3)):
        y = -.6 if r > .35 else .4
        lathe(g, "Bronze" if r > .45 else "Copper", x, y, 2.52, [(r * .5, 0), (r * .55, .05), (r * .9, h * .5), (r, h * .95), (r * 1.06, h), (r * .92, h), (r * .8, h * .55), (r * .3, .12)], 24)
        for s in (-1, 1):
            W.torus(g, "Bronze", AT(x + s * r * 1.02, y, 2.52 + h * .75) @ RX(PI / 2), .1, .025, 12, 5)
    lathe(g, "Copper", -2.4, .55, 2.52, [(.26, 0), (.34, .2), (.34, .4), (.14, .66), (.12, .9), (.2, 1.0), (.14, 1.0), (.08, .8)], 20)
    W.torus(g, "Copper", AT(-2.12, .55, 3.18) @ RX(PI / 2), .2, .03, 14, 6)
    W.fold(g, 2.5, -.5, 2.55, 1.5, 1.1, [(.2, "FabricBlue"), (.2, "Linen"), (.2, "FabricGold"), (.18, "Fabric")], .08)
    W.bolt(g, 1.2, .55, 2.52, "FabricGold", 1.3, .17, .1)
    W.bolt(g, 1.2, .9, 2.52, "FabricBlue", 1.3, .16, -.05)
    W.bolt(g, 1.25, .72, 2.82, "Fabric", 1.25, .15, .04)
    for i, x in enumerate((-3.0, -2.2, -1.4, .7, 1.4)):
        L.transformed(g, AT(x, 1.35, 3.57) @ RZ(i) @ SC(.24 + .04 * (i % 2)), K.amphora)
    W.lantern(g, 2.4, 1.35, 3.57, .7, False)
    W.bottle(g, 3.1, 1.35, 3.57, "GlassGreen", .7)
    W.bottle(g, -.5, 1.35, 3.57, "Amber", .7)
    W.scales(g, 0, -.1, 2.52, .6, .15)
    W.coil(g, 3.4, -1.0, 0, .6, .09, 4)
    L.transformed(g, AT(-3.6, -.9, 0) @ RZ(.5) @ SC(.5), K.amphora)


# ---------------------------------------------------------------- 기둥 북
def column_drums(g):
    """쓰러진 기둥 북 셋과 코린트 머리(옛 Column_Drums 자리)"""
    K.drum_piece(g, -.1, 0, 3.0, .2, 1.34)
    K.drum_piece(g, 3.5, .5, 3.0, .08, 1.32)
    K.drum_piece(g, 7.0, 1.9, 2.9, .55, 1.3)
    L.transformed(g, AT(-3.4, 1.6, .95) @ RZ(2.4) @ RY(.95) @ AT(0, 0, -.6), lambda t: C.corinth(t, "Marble", 0, 0, 0, 1.18, 2.0))
    tier(g, "MarbleDark", -3.2, -1.7, -.2, 2.6, 2.6, [(0, 0), (.08, .06), (.08, .5), (0, .62)], ((1, 1, .6, .4), (-1, -1, .6, .24)), .5)
    rubble(g, (("MarbleDark", 1.6, -1.9, 1.2, .8, .55, .4), ("Marble", 5.4, -1.3, 1.0, .7, .5, 1.1), ("Marble", 2.2, 2.5, .8, .6, .4, .2), ("MarbleDark", -1.4, 2.6, 1.1, .8, .5, .8)))


# ---------------------------------------------------------------- 여관: 발코니와 물통
def balcony(g):
    """여관 발코니(원점 = 앞벽 밑 가운데, 앞으로 5.9): 깎은 기둥과 까치발 · 장선과 마루 널 · 돌림 난간살 · 널린 이불 · 꽃 상자. 폭 42 높이 18.6"""
    Z, F = 14.8, -5.7
    for i in range(24):                                                                                   # 마루: 앞뒤로 깐 널
        x = -20.55 + 41.1 * i / 23
        board(g, ("WoodLight", "Wood", "WoodLight")[i % 3], AT(x, F / 2 - .02 * (i % 4), Z - .12) @ RZ(PI / 2), 5.9, 1.72, .24, i, 1)
    for y in (-.5, -2.9):
        plank(g, "Wood", (-20.8, y, Z - .5), (20.8, y, Z - .5), .5, .5, 3, grain=2)
    for a, b in ((-21, -12.6), (-12.6, 12.6), (12.6, 21)):                                                 # 앞보
        plank(g, "Wood", (a, -5.0, Z - .62), (b, -5.0, Z - .62), .8, .74, int(a), grain=2)
    for i in range(15):                                                                                   # 장선 끝
        x = -19.8 + 39.6 * i / 14
        plank(g, "Wood", (x, -.1, Z - .42), (x, F - .2, Z - .42), .34, .32, i, grain=0)
    for x in (-20.4, -12.6, 12.6, 20.4):
        tier(g, "BasaltLight", x, -5.0, -.6, 1.7, 1.7, [(.08, 0), (.08, .95), (-.02, 1.08)], ((1, -1, 1.0, .2),))
        lathe(g, "Wood", x, -5.0, .4, [(.62, 0), (.66, .2), (.66, .5), (.5, .7), (.46, .9), (.54, 1.1), (.5, 1.3), (.46, 7.4), (.42, 10.8), (.5, 11.0), (.56, 11.2), (.46, 11.4), (.44, 11.8), (.6, 12.2), (.62, 12.4)], 20)
        bx(g, "Wood", x, -5.0, 12.75, 1.5, 1.1, .5, .1)
        bx(g, "Wood", x, -5.0, 13.2, 2.8, .9, .66, .1)
        for z in (3.2, 8.0):
            lathe(g, "Iron", x, -5.0, z, [(.4, 0), (.53, .02), (.53, .2), (.4, .22)], 20)
        for s in (-1, 1):                                                                                 # 휜 까치발
            if abs(x + s * 2) > 21:
                continue
            P = [(x + s * .4, 10.4), (x + s * .7, 11.7), (x + s * 1.6, 12.9), (x + s * 3.0, 13.75)]
            C.tube(g, "Wood", I4, C.curve([(u, -5.0, z) for u, z in P], 5), .24, .2, 8)
            C.tube(g, "Wood", AT(x + s * 1.35, -5.0, 11.75) @ RX(PI / 2) @ RY(0 if s > 0 else PI), C.spiral(.42, .08, 1.4, 20, 1.2, 1), .1, .06, 7)
        C.tube(g, "Wood", I4, C.curve([(x, -4.7, 10.6), (x, -4.0, 12.6), (x, -2.4, 13.7), (x, -.3, 14.0)], 4), .2, .2, 8)
    BAL = [(.13, 0), (.15, .1), (.15, .3), (.1, .4), (.16, .62), (.21, .95), (.19, 1.3), (.1, 1.75), (.09, 1.95), (.13, 2.05), (.09, 2.15), (.13, 2.5), (.15, 2.6), (.15, 2.8)]

    def rail(a, b, n, broke=()):
        a, b = V(a), V(b)
        plank(g, "Wood", a + V((0, 0, .22)), b + V((0, 0, .22)), .34, .22, n, grain=1)
        for i in range(n):
            if i in broke:
                continue
            p = a.lerp(b, (i + .5) / n)
            lathe(g, "WoodLight", p.x, p.y, p.z + .3, BAL, 10)
        plank(g, "Wood", a + V((0, 0, 3.24)), b + V((0, 0, 3.24)), .46, .26, n + 3, grain=2)
        plank(g, "WoodLight", a + V((0, 0, 3.44)), b + V((0, 0, 3.44)), .7, .16, n + 5, grain=1)
    XS = (-20.7, -12.6, -4.3, 4.3, 12.6, 20.7)
    for i, (a, b) in enumerate(zip(XS, XS[1:])):
        rail((a + .3, F + .25, Z), (b - .3, F + .25, Z), 9, (5,) if i == 3 else ())
    for s in (-1, 1):
        rail((s * 20.7, F + .5, Z), (s * 20.7, -.3, Z), 6)
    for x in XS:                                                                                          # 난간 기둥
        bx(g, "Wood", x, F + .25, Z - .3, .62, .62, 4.3, .07)
        lathe(g, "Wood", x, F + .25, Z + 3.95, [(.3, 0), (.36, .08), (.2, .2), (.32, .42), (.3, .62), (.1, .82), (.02, .9)], 14)
    for x, m, ln, w in ((16, "Fabric", 4.2, 4.2), (9, "Linen", 3.4, 3.8), (-10, "FabricBlue", 4.4, 4.0), (-16.6, "Linen", 3.0, 3.6)):   # 난간에 널린 이불
        y0, zt = F + .25, Z + 3.62
        prof = lambda v: (y0 + .44, zt - 1.7 + 7 * v) if v < .24 else (y0 + .44 - .88 * (v - .24) / .1, zt + .02) if v < .34 else (y0 - .44, zt - ln * (v - .34) / .66)

        def cl(u, v):
            y, z = prof(v)
            k = max(0, (v - .34) / .66) if v > .34 else max(0, (.24 - v) / .24)
            return (x + (u - .5) * w * (1 - .05 * k), y - (.12 * k * math.sin(u * 15 + x) + .1 * k) * (1 if v > .3 else -.6), min(z, zt + .02) - .1 * k * math.sin(u * 5 + x))
        W.sheet(g, m, cl, 24, 22, .07)
        W.sheet(g, "FabricGold" if m != "Linen" else "FabricBlue", lambda u, v: V(cl(u, .86 + .05 * v)) + V((0, -.03, 0)), 24, 1, .09)
    for x in (0, -5.8, 4.8):                                                                                 # 꽃 상자
        tray(g, x, F - .42, Z + 2.6, 2.7, .75)
        for y in (-1.0, 1.0):
            C.tube(g, "Iron", I4, [(x + y, F - .82, Z + 2.62), (x + y, F - .02, Z + 2.62), (x + y, F - .02, Z + 3.66)], .04, .04, 6)
        lathe(g, "Garden", x, F - .42, Z + 3.0, [(.3, 0), (.2, .1)], 10)
        bx(g, "Garden", x, F - .42, Z + 2.8, 2.5, .6, .3, .1)
        for i in range(6):
            fronds(g, x - 1.05 + .42 * i, F - .42, Z + 3.08, .7, 9, i + int(x), w=.34)
            for k in range(3):
                p = (x - 1.05 + .42 * i + .16 * math.cos(k * 2.1 + i), F - .46 + .16 * math.sin(k * 2.1 + i), Z + 3.6 + .1 * k)
                for q in range(5):
                    C.leaf(g, ("Fabric", "FabricGold", "Linen")[(i + k) % 3], AT(*p) @ RZ(q * 1.257) @ RY(-.5), .17, .13, .012, .2, 4)
            trail(g, x - 1.05 + .42 * i, F - .6, Z + 3.1, .8 + .3 * (i % 3), -PI / 2 + .3 * (i - 2.5) + .001, out=.42)
    W.lantern(g, 12.6, -4.0, 10.9, .9, True)
    W.lantern(g, -12.6, -4.0, 10.9, .9, True)


def water_tank(g):
    """지붕 물통(원점 = 지붕): 통나무 버팀대 · 널 스물여섯 쪽 통과 쇠테 · 너와 고깔 지붕 · 물 내리는 관과 사다리. 폭 10 높이 18.6"""
    for a in (-1, 1):
        for b in (-1, 1):
            limb(g, "Wood", [(a * 3.7, b * 3.7, -.6), (a * 3.4, b * 3.4, 3), (a * 3.1, b * 3.1, 5.4)], [.42, .4, .38], 12, .03, a + b, 3)
            bx(g, "BasaltLight", a * 3.68, b * 3.68, -.5, 1.4, 1.4, .8, .12)
    for s in (-1, 1):
        for k in (0, 1):
            f = (lambda u, z: (u, s * 3.5, z)) if k else (lambda u, z: (s * 3.5, u, z))
            plank(g, "Wood", f(-3.5, .8), f(3.3, 4.7), .34, .22, k, (0, 0, 1), 1)
            plank(g, "Wood", f(3.5, .8), f(-3.3, 4.7), .34, .22, k + 2, (0, 0, 1), 1)
            C.lump(g, "Iron", AT(*f(0, 2.75)), .22, .22, .22, k, 10)
        plank(g, "Wood", (-4.7, s * 3.1, 5.3), (4.7, s * 3.1, 5.3), .6, .6, s, grain=1)
    for i in range(8):
        board(g, "WoodLight" if i % 3 else "Wood", AT(-4.2 + 1.2 * i, 0, 5.72) @ RZ(PI / 2), 9.6, 1.12, .24, i, 2)
    n, z0, H = 26, 5.84, 9.0
    for i in range(n):
        a = 2 * PI * i / n
        rings = []
        for t in (0, .25, .5, .75, 1):
            r = 4.12 + .34 * math.sin(PI * (t * .8 + .1))
            w = r * math.tan(PI / n) * .975
            rings.append([RZ(a) @ V(p) for p in ((r - .3, -w, z0 + H * t), (r - .03, -w, z0 + H * t), (r + .05, -w * .5, z0 + H * t), (r + .05, w * .5, z0 + H * t), (r - .03, w, z0 + H * t), (r - .3, w, z0 + H * t))])
        K.loft(g, "WoodLight" if i % 5 == 2 else "Wood", rings)
    lathe(g, "WoodDark", 0, 0, z0 + .1, [(3.9, 0), (3.9, .2)], 26)
    for t in (.06, .24, .5, .76, .93):
        r = 4.2 + .34 * math.sin(PI * (t * .8 + .1))
        lathe(g, "Iron", 0, 0, z0 + H * t, [(r - .1, 0), (r + .03, .02), (r + .03, .3), (r - .1, .32)], 40)
        a = 1.1 + t * 4
        L.transformed(g, RZ(a), lambda q: (bx(q, "Iron", r + .08, 0, z0 + H * t - .06, .2, .5, .44, .04), W.turn(q, "Iron", AT(r + .14, -.5, z0 + H * t + .16) @ RX(-PI / 2), [(.05, 0), (.05, 1.0)], 8)))
    zr = z0 + H
    lathe(g, "WoodDark", 0, 0, zr - .06, [(4.5, 0), (4.6, .12), (2.4, 1.6), (.2, 3.0)], 26)                       # 너와 고깔 지붕
    for k in range(5):
        r0, r1 = 4.95 - .95 * k, 4.95 - .95 * (k + 1) - .3
        zz = lambda r: zr + .2 + (4.95 - r) * .66
        m = round(r0 * 5)
        for i in range(m):
            a = 2 * PI * (i + .5 * (k % 2)) / m
            w = r0 * PI / m * .95
            e = .07 * ((i * 7 + k) % 4)
            q = [(r0 + e, -w), (r0 + e, w), (max(.1, r1), w * max(.15, r1 / r0)), (max(.1, r1), -w * max(.15, r1 / r0))]
            hexa(g, "Wood" if (i * 3 + k) % 5 else "WoodLight", [RZ(a) @ V((x, y, zz(x) - .02)) for x, y in q], [RZ(a) @ V((x, y, zz(x) + .13)) for x, y in q])
    lathe(g, "Bronze", 0, 0, zr + 3.2, [(.4, 0), (.42, .12), (.18, .3), (.28, .6), (.2, .85), (.03, 1.2)], 16)
    C.tube(g, "Copper", I4, C.curve([(0, -4.3, 7.0), (0, -5.0, 6.9), (0, -5.2, 6.2), (0, -5.2, 3), (0, -5.2, -.4)], 4), .2, .2, 12)       # 관과 꼭지
    for z in (1.2, 3.6, 5.9):
        W.torus(g, "Copper", AT(0, -5.2, z), .23, .07, 16, 6)
    L.transformed(g, AT(0, -5.45, 4.6) @ RX(PI / 2), lambda t: (W.torus(t, "Iron", I4, .42, .06, 18, 6), bar(t, "Iron", (-.42, 0, 0), (.42, 0, 0), .07), bar(t, "Iron", (0, -.42, 0), (0, .42, 0), .07), W.turn(t, "Iron", AT(0, 0, -.3), [(.07, 0), (.07, .36)], 8)))
    for s in (-1, 1):                                                                                                  # 사다리
        plank(g, "WoodLight", (5.6, s * .7 + 1.2, -.3), (4.5, s * .62 + 1.2, 14.4), .24, .2, s, (0, 1, 0), 1)
    for i in range(13):
        t = (i + .6) / 13.4
        W.turn(g, "WoodLight", AT(5.6 - 1.1 * t, .5, -.3 + 14.7 * t) @ RX(-PI / 2), [(.09, 0), (.1, .7), (.09, 1.4)], 8)


# ---------------------------------------------------------------- 잡화점 옥상
def store_load(g):
    """잡화점 옥상의 짐(원점 = 옥상 바닥 가운데): 상자·통·자루·말아 둔 깔개를 쌓고 밧줄로 묶은 더미 둘, 덮개 천, 깃대와 깃줄. 폭 39 높이 17"""
    def cr(x, y, z, s=1.0, rz=0.0):
        L.transformed(g, AT(x, y, z) @ RZ(rz) @ SC(s), K.crate)

    def br(x, y, z, s=1.0, rz=0.0):
        L.transformed(g, AT(x, y, z) @ RZ(rz) @ SC(s), K.barrel)
    for x, y, z, s, rz in ((10.0, -3.8, 0, 1.05, .04), (14.4, -3.6, 0, 1.1, -.05), (10.2, 1.4, 0, 1.1, -.03), (14.6, 1.6, 0, 1.0, .1), (12.2, -2.6, 3.9, 1.05, .22), (11.6, 1.6, 3.9, .9, -.12)):
        cr(x, y, z, s, rz)
    br(15.4, .6, 3.62, .85)
    br(15.2, -3.0, 3.98, .9, 1)
    cr(12.4, -1.6, 7.7, .8, .5)
    W.sack(g, 9.4, -.6, 3.8, 1.5, "Linen", None, .1, .3)
    for i, (x, y, z, m) in enumerate(((1.4, -1.6, .6, "Fabric"), (1.4, -.2, .6, "FabricBlue"), (1.4, 1.2, .6, "FabricGold"), (1.5, -.9, 1.7, "Linen"), (1.5, .5, 1.7, "Fabric"))):   # 말아 둔 깔개
        W.bolt(g, x, y, z - .58, m, 6.4, .6, .02 * i)
    for x in (-.6, 3.6):
        C.tube(g, "Straw", I4, C.curve([(x, -2.5, 0), (x, -2.4, 1.2), (x, -1.0, 2.9), (x, .6, 2.9), (x, 2.0, 1.2), (x, 2.1, 0)], 4), .09, .09, 6)
    W.sack(g, 4.8, 3.9, 0, 1.7, "Leather", None, .05, .5)
    W.sack(g, 2.8, 4.1, 0, 1.6, "Linen", None, -.06, 1.4)
    for i, (x, y, s) in enumerate(((-3.2, -8.4, .9), (-6.0, -8.6, .95), (-4.6, -5.8, .9))):
        br(x, y, 0, s, i)
    L.transformed(g, AT(-6.6, -5.6, 0) @ RZ(.6), K.amphora)
    for x, y, z, s, rz in ((-4.9, 4.2, 0, 1.05, .05), (-4.7, 8.6, 0, 1.1, -.04), (-8.9, 4.0, 0, 1.1, -.03), (-8.8, 8.4, 0, 1.05, .06), (-12.6, 4.4, 0, 1.0, .1), (-12.7, 8.4, 0, 1.05, -.08), (-6.6, 6.2, 3.9, 1.1, .06), (-10.8, 6.6, 3.9, 1.1, -.1)):
        cr(x, y, z, s, rz)
    # 덮개: 위 상자 위로 걸쳐 앞뒤로 흘러내린 천
    x0, x1, y0, y1, top = -13.2, -4.2, 3.9, 8.9, 8.0

    def hang_z(x, y):
        far = lambda a0, a1, b0, b1: math.hypot(max(a0 - x, 0, x - a1), max(b0 - y, 0, y - b1))
        a, b = far(x0, x1, y0, y1), far(-14.8, -2.6, 2.0, 10.7)
        up, low = 8.35 - 1.7 * a - 1.6 * min(1, a) ** 2, 4.35 - 2.2 * b
        return max(up, low) + .1 * math.sin(x * 1.3) * math.sin(y * 1.1)
    W.sheet(g, "Leather", lambda u, v: (-15.6 + 13.8 * u + .12 * math.sin(v * 19) * (abs(u - .5) > .46), 1.2 + 10.3 * v + .16 * math.sin(u * 30) * (abs(v - .5) > .46), hang_z(-15.6 + 13.8 * u, 1.2 + 10.3 * v)), 44, 34, .1)
    for x in (-11.6, -6.2):
        P = [(x, 1.3, .1)] + [(x, 1.25 + 10.2 * k / 24, hang_z(x, 1.25 + 10.2 * k / 24) + .13) for k in range(25)] + [(x, 11.4, .1)]
        C.tube(g, "Straw", I4, P, .1, .1, 6)
    W.coil(g, 6.4, -6.0, 0, 1.0, .13, 5)
    # 깃대와 깃줄
    Y = -17.4
    for s in (-1, 1):
        limb(g, "Wood", [(s * 18.9, Y, -2.2), (s * 19.1, Y, 8), (s * 19, Y, 17)], [.36, .3, .22], 12, .03, s, 4)
        lathe(g, "Bronze", s * 19, Y, 16.9, [(.24, 0), (.32, .1), (.18, .28), (.3, .55), (.24, .8), (.02, 1.2)], 16)
        for z in (-1, 5):
            lash(g, (s * 19, Y, z), (0, 0, 1), .34, 5, .07)
        plank(g, "Wood", (s * 18.9, Y + .2, 5), (s * 18.9, Y + 4.6, .1), .3, .26, s, (1, 0, 0), 1)
    R = W.sag((-19, Y, 15.8), (19, Y, 15.8), 1.5, 40)
    C.tube(g, "Straw", I4, R, .06, .06, 6)
    at = lambda x: 15.8 - 1.5 * (1 - (x / 19) ** 2)
    for i, x in enumerate((-15.6, -11.7, -7.8, -3.9, 0, 3.9, 7.8, 11.7, 15.6)):
        m = ("Fabric", "FabricGold", "Linen", "FabricBlue")[i % 4]
        h = 3.4 + .5 * (i % 2)
        f = lambda u, v: (x + (u - .5) * 2.7 * (1 - .06 * v), Y + .24 * v * math.sin(v * 4 + i) + .12 * math.sin(u * 9 + i) * v, at(x + (u - .5) * 2.7) - .05 - h * v * (1 - .3 * (1 - abs(2 * u - 1))))
        W.sheet(g, m, f, 12, 12, .06)
        W.sheet(g, "FabricGold" if m != "FabricGold" else "Fabric", lambda u, v: V(f(u, .93 + .07 * v)), 12, 1, .1)
        for u in (.04, .5, .96):
            p = f(u, 0)
            W.torus(g, "Straw", AT(p[0], Y, p[2] + .04) @ RY(PI / 2), .1, .03, 10, 5)


# ---------------------------------------------------------------- 나루터
def ferry(g):
    """매어 둔 나룻배(뱃머리 = 앞): 겹쳐 댄 널 옆판 · 갈비 · 말린 뱃머리 · 노젓는 자리 · 접은 돛과 밧줄 · 노와 키. 길이 40 폭 11.6, 물 위 0"""
    Y0, Y1 = -22.0, 15.6
    BR = (.02, .34, .6, .78, .9, .97, 1, 1, .98, .95, .9, .85, .8)
    lerp = lambda t, s: t[min(len(t) - 2, int(s * (len(t) - 1)))] + (t[min(len(t) - 2, int(s * (len(t) - 1))) + 1] - t[min(len(t) - 2, int(s * (len(t) - 1)))]) * (s * (len(t) - 1) - min(len(t) - 2, int(s * (len(t) - 1))))
    sheer = lambda u: 1.5 + 3.3 * max(0, 1 - u / .4) ** 2 + 1.1 * max(0, (u - .72) / .28) ** 2
    keel = lambda u: -3.9 + 3.6 * max(0, 1 - u / .22) ** 2 + 1.0 * max(0, (u - .85) / .15) ** 2
    PV = lambda v: (math.sin(min(1, v * 1.02) * PI / 2) ** .62)                                     # 단면: 배 밑이 넓다

    def skin(u, v, o=0.0):
        b = 5.7 * lerp(BR, u) * PV(v)
        z = keel(u) + (sheer(u) - keel(u)) * v ** 1.25
        return V((b + o, Y0 + (Y1 - Y0) * u - (1.6 * (1 - u / .12) * v if u < .12 else 0), z))
    n = 7
    for s in (-1, 1):
        for i in range(n):
            v0, v1 = .04 + .96 * i / n, .04 + .96 * (i + 1) / n + .02
            f = lambda a, b: (lambda p: (s * p.x, p.y, p.z))(skin(a, min(1, v0 + (v1 - v0) * b), .17 * (1 - b)))
            W.sheet(g, ("Wood", "WoodLight", "Wood", "Wood")[(i + (s > 0)) % 4], f, 30, 3, .15)
        P = [skin(k / 24, 1, .04) + V((0, 0, .1)) for k in range(25)]
        C.tube(g, "WoodLight", I4, [(s * p.x, p.y, p.z) for p in P], .3, .26, 8)                         # 뱃전
        P = [skin(k / 24, .86, .2) for k in range(1, 25)]
        C.tube(g, "Wood", I4, [(s * p.x, p.y, p.z) for p in P], .15, .15, 7)
        for k in range(1, 13):                                                                        # 갈비
            u = .1 + .84 * k / 13
            C.tube(g, "Wood", I4, [(lambda p: (s * max(.0, p.x), p.y, p.z))(skin(u, v, -.22)) for v in (.03, .15, .3, .5, .7, .88, .99)], .17, .14, 6)
        for k in range(9):                                                                             # 못 머리
            for i in range(1, n):
                p = skin(.14 + .09 * k, .04 + .96 * i / n + .03, .16)
                ball(g, "Iron", s * p.x, p.y, p.z, .06, seg=6)
    C.tube(g, "Wood", I4, [(0, Y0 + (Y1 - Y0) * u, keel(u) - .1) for u in [k / 20 for k in range(3, 21)]], .3, .3, 8)      # 용골
    st = C.curve([(0, -17.6, -3.4), (0, -20.6, -2.0), (0, -22.6, .4), (0, -23.4, 3.0), (0, -23.5, 5.4)], 5)
    C.tube(g, "Wood", I4, st, .42, .34, 10)
    C.tube(g, "Wood", AT(0, -22.46, 5.75) @ RZ(PI / 2) @ RX(PI / 2), C.spiral(1.05, .1, 1.6, 34, PI + .2, -1), .32, .12, 9)                    # 말린 뱃머리
    for z in (1.4, 3.4):
        k = min(st, key=lambda p: abs(p.z - z))
        W.torus(g, "Bronze", AT(*k) @ RX(.25), .45, .08, 18, 6)
    # 고물 판
    e = [skin(1, v) for v in [k / 10 for k in range(11)]]
    K.loft(g, "Wood", [[(p.x, Y1 - .1 + o, p.z) for p in e] + [(-p.x, Y1 - .1 + o, p.z) for p in e[::-1]] for o in (-.12, .14)])
    for i in range(4):
        z = -1.6 + 1.0 * i
        w = 2 * 5.7 * .8 * PV(((z - keel(1)) / (sheer(1) - keel(1))) ** .8) - .3
        board(g, "WoodLight" if i % 2 else "Wood", AT(0, Y1 + .14, z) @ RX(PI / 2), w, .92, .14, i, 2)
    blaze(g, "Bronze", RZ(PI) @ C.front(0, -(Y1 + .2), .1), .8, .14)
    # 바닥 널 · 앉는 자리
    for i in range(5):
        x = -2.4 + 1.2 * i
        a, b = ((-13.4, 12.6), (-11.6, 11.4), (-6.5, 8.6))[abs(i - 2)]
        board(g, "WoodLight" if i % 3 == 1 else "Wood", AT(x, (a + b) / 2, -2.7) @ RZ(PI / 2), b - a, 1.22, .16, i, 3)
    for y in (-10, -1, 8):
        u = (y - Y0) / (Y1 - Y0)
        w = 2 * (skin(u, .72).x - .1)
        for k in (-1, 1):
            board(g, "WoodLight", AT(0, y + .62 * k, -.42), w, 1.16, .24, int(y) + k, 3)
        for x in (-w * .3, w * .3):
            plank(g, "Wood", (x, y, -2.9), (x, y, -.5), .3, .8, int(x), (0, 1, 0), 0)
    # 돛대와 접은 돛
    limb(g, "Wood", [(0, -4, -3.2), (.04, -4, 8), (0, -4, 18.4)], [.58, .5, .34], 14, .025, 3, 4)
    bx(g, "Wood", 0, -4, -3.0, 2.0, 2.0, .7, .1)
    lathe(g, "Bronze", 0, -4, 18.3, [(.36, 0), (.42, .1), (.24, .3), (.4, .66), (.3, .95), (.03, 1.5)], 18)
    Yd = lambda t: V((-7.0 + 14 * t, -4.75 + .7 * (t - .5), 14.5 + .7 * (t - .5)))
    limb(g, "Wood", [Yd(0), Yd(.5), Yd(1)], [.2, .32, .2], 12, .02, 4, 3)
    pts = [Yd(.04 + .92 * k / 40) + V((0, -.05, -.72 - .1 * math.sin(k * .8))) for k in range(41)]
    rings = []
    for k, p in enumerate(pts):                                                                               # 둘둘 말아 묶은 천
        t = k / 40
        r = (.72 + .14 * math.sin(k * PI / 5) ** 2) * (1 if 0 < k < 40 else .5) * (1 - .25 * abs(2 * t - 1))
        if k % 8 == 4:
            r *= .72
        rings.append([(p.x, p.y + r * (1 + .1 * math.cos(3 * a + k * .3)) * math.cos(a), p.z + r * .9 * (1 + .1 * math.sin(4 * a + k * .2)) * math.sin(a)) for a in (2 * PI * j / 14 for j in range(14))])
    K.loft(g, "Linen", rings)
    for k in range(4, 40, 8):
        for j in (-1, 0, 1):
            W.torus(g, "Straw", AT(*(pts[k] + V((j * .11, 0, .2)))) @ RY(PI / 2) @ SC(1), .82 * (1 - .25 * abs(2 * k / 40 - 1)), .05, 18, 5)
    for a, b in (((0, -4, 17.4), (0, -22.6, 4.4)), ((0, -4, 17.4), (5.2, 6, 1.7)), ((0, -4, 17.4), (-5.2, 6, 1.7)), ((0, -4, 16.8), (5.5, -5.5, 1.7)), ((0, -4, 16.8), (-5.5, -5.5, 1.7)), ((0, -4, 17.6), tuple(Yd(.03))), ((0, -4, 17.6), tuple(Yd(.97)))):
        C.tube(g, "Straw", I4, W.sag(a, b, .25, 10), .06, .06, 6)
    for s in (-1, 1):                                                                                          # 노
        a, b = V((s * 3.4, -12.5, -.05)), V((s * 3.0, 9.5, .1))
        limb(g, "WoodLight", [a, a.lerp(b, .5), b], [.13, .14, .12], 9, .02, s, 3)
        board(g, "WoodLight", K.dirm(b, b + V((-.05 * s, 3.6, .1))), 3.6, .95, .12, s, 1)
        for y in (-7, 2):
            p = skin((y - Y0) / (Y1 - Y0), 1)
            W.turn(g, "Iron", AT(s * p.x, p.y, p.z + .2), [(.09, 0), (.09, .8), (.14, .9), (.06, 1.0)], 8)
    limb(g, "Wood", [(4.0, 11.5, 3.6), (4.9, 15.4, 1.4), (5.6, 18.4, -2.2)], [.17, .19, .15], 10, .02, 7, 3)          # 키잡이 노
    board(g, "Wood", K.dirm((5.5, 18.0, -1.6), (6.0, 20.2, -4.6)), 3.6, 1.3, .16, 5, 1)
    L.transformed(g, AT(-1.1, 4, -2.64) @ RZ(-.1) @ SC(.8), K.crate)
    L.transformed(g, AT(1.3, 11, -2.64) @ SC(.9), K.barrel)
    W.sack(g, -1.4, 10.8, -2.64, 1.2, "Linen", None, .08, .4)
    W.coil(g, .6, -11.8, -2.62, .95, .12, 5)
    W.bucket(g, -1.8, -6.6, -2.64, 1.0)
    W.lantern(g, 0, 13.0, -2.62, 1.1, False)


def dock_crane(g):
    """부두 기중기(팔 = 앞): 돌받침 · 쇠띠 두른 각목 기둥과 버팀 · 당김대 달린 팔 · 감개와 손잡이 · 도르래 · 밧줄로 묶어 올린 상자. 폭 7 길이 29 높이 25"""
    tier(g, "BasaltLight", 0, 0, -1, 6.6, 6.6, [(.2, 0), (.2, 1.5), (.06, 1.7), (0, 2.4)], ((1, -1, 2.3, .6), (-1, 1, 2.3, .4), (-1, -1, 1.2, .3)))
    face(g, ("MarbleDark", "BasaltLight"), "-y", -3.32, -3.2, 3.2, -.4, .7, 1.1, 1.8, .1, 1, None, .06)
    for a in (-1, 1):
        plank(g, "Wood", (a * .95, -3.1, 1.75), (a * .95, 3.1, 1.75), .8, .7, a, grain=2)
    plank(g, "Wood", (-3.1, 0, 2.1), (3.1, 0, 2.1), .8, .7, 5, grain=2)
    bx(g, "Wood", 0, 0, 1.3, 1.9, 1.9, 17.8, .16)
    for z in (3.0, 8.4, 13.6, 17.9):
        bx(g, "Iron", 0, 0, z, 2.06, 2.06, .5, .04)
        for a in range(4):
            for u in (-.6, .6):
                p = RZ(PI / 2 * a) @ V((u, -1.05, z + .25))
                ball(g, "Iron", *p, .11, seg=8)
    for a, b in ((-1, 0), (1, 0), (0, 1), (0, -1)):
        plank(g, "Wood", (a * 3.0, b * 3.0, 2.0), (a * .8, b * .8, 9.0 if not b else 8.0), .72, .6, a + 2 * b, (b, a, 0), 2)
        L.transformed(g, AT(a * 2.7, b * 2.7, 2.3) @ RZ(math.atan2(b, a)), lambda t: (bx(t, "Iron", .1, 0, 0, .9, .96, .3, .04),))
    rt = math.radians(14)
    J = lambda s, dz=0.0: V((0, -6.6 - s * math.cos(rt) - dz * math.sin(rt), 20 + s * math.sin(rt) + dz * math.cos(rt)))        # s = 팔 가운데에서 앞으로
    for x in (-.55, .55):                                                                                        # 두 겹 팔
        a, b = J(-11), J(11)
        plank(g, "Wood", (x, a.y, a.z), (x * .8, b.y, b.z), .7, 1.3, int(x * 9), (0, 0, 1), 3)
    for s in (-10, -4.2, 1.5, 6.5, 10.2):
        p = J(s)
        L.transformed(g, AT(*p) @ RX(-rt), lambda t: (bx(t, "Iron", 0, 0, -.76, 2.0, .42, 1.52, .04),))
    bx(g, "Wood", 0, -.05, 18.6, 1.3, 1.5, 2.8, .12)                                                             # 회전 머리
    lathe(g, "Bronze", 0, 0, 21.2, [(.6, 0), (.66, .15), (.3, .5), (.44, .95), (.3, 1.3), (.04, 1.9)], 18)
    a, b = V((0, -.9, 13.2)), J(3.2, -.7)
    for x in (-.5, .5):                                                                                           # 팔 받침대
        plank(g, "Wood", (x, a.y, a.z), (x, b.y, b.z), .5, .6, 3, (0, 0, 1), 1)
    C.tube(g, "Iron", I4, [(0, 0, 22.0), J(7.5, .8)], .09, .09, 8)
    C.tube(g, "Iron", I4, [(0, 0, 22.0), J(-10.4, .7)], .09, .09, 8)
    e = J(10.4)                                                                                                  # 도르래
    for y, z, r in ((e.y, e.z - .1, 1.15), (J(-3).y, J(-3).z - 1.15, .55)):
        W.turn(g, "WoodLight", AT(-.24, y, z) @ RY(PI / 2), [(.12, 0), (r, .02), (r, .1), (r * .82, .18), (r * .82, .3), (r, .38), (r, .46), (.12, .48)], 26)
        W.turn(g, "Iron", AT(-.9, y, z) @ RY(PI / 2), [(.13, 0), (.17, .04), (.17, 1.76), (.13, 1.8)], 12)
    # 감개
    zc = 5.6
    for s in (-1, 1):
        bx(g, "Wood", s * 1.2, 1.6, 2.4, .36, 1.3, 4.2, .06)
        W.turn(g, "Iron", AT(s * 1.44, 1.6, zc) @ RY(s * PI / 2), [(.3, 0), (.34, .05), (.3, .14), (.12, .2), (.12, .7)], 16)
        for k in range(4):
            q = AT(s * 2.0, 1.6, zc) @ RX(PI / 2 * k + .4 * s)
            C.tube(g, "WoodLight", q, [(0, 0, 0), (0, 0, 1.7)], .1, .13, 8)
    W.turn(g, "WoodLight", AT(-1.0, 1.6, zc) @ RY(PI / 2), [(.5, 0), (.62, .05), (.62, .16), (.44, .2), (.44, 1.8), (.62, 1.84), (.62, 1.95), (.5, 2.0)], 20)
    for i in range(11):
        W.torus(g, "Straw", AT(-.72 + .14 * i, 1.6, zc) @ RY(PI / 2 + .05), .5, .075, 20, 6)
    tie = V((0, e.y - 1.1, e.z))
    C.tube(g, "Straw", I4, [(.1, 1.15, zc + .2), (.1, 1.1, 14), (.05, J(-3).y + .5, J(-3).z - 1.3)], .09, .09, 7)
    C.tube(g, "Straw", I4, [(0, J(-3).y - .5, J(-3).z - 1.5), (0, J(7).y, J(7).z - 1.0), (0, e.y + .4, e.z - 1.05)], .09, .09, 7)
    # 매달린 상자(가운데 y -17, 높이 5.4~9.4)
    C.tube(g, "Straw", I4, [tie, (0, -17.6, 13.4)], .1, .1, 7)
    Cx = AT(0, -17.6, 5.2) @ RZ(-math.radians(18))
    L.transformed(g, Cx @ SC(1.1), K.crate)
    lathe(g, "Iron", 0, -17.6, 12.7, [(.1, 0), (.26, .1), (.3, .5), (.16, .8), (.08, 1.0)], 14)
    C.tube(g, "Iron", I4, C.curve([(0, -17.6, 12.8), (0, -17.5, 12.3), (0, -17.2, 11.9), (0, -17.5, 11.5), (0, -17.9, 11.7), (0, -17.95, 12.0)], 5), .12, .07, 8)
    for k in range(2):
        M = Cx @ RZ(PI / 2 * k)
        C.tube(g, "Straw", M, C.curve([(0, 0, 6.35), (0, -1.6, 4.5), (0, -2.14, 3.9), (0, -2.14, .1), (0, -2.0, -.1), (0, 0, -.12), (0, 2.0, -.1), (0, 2.14, .1), (0, 2.14, 3.9), (0, 1.6, 4.5), (0, 0, 6.35)], 3), .09, .09, 7)
    # 누름돌과 뒤 당김줄
    p = J(-10.6, -.6)
    frag(g, "BasaltLight", AT(0, 9, -.2) @ RZ(.12), 4.0, 3.4, 3.4, 5, 8, .5)
    for x in (-1, 1):
        C.tube(g, "Iron", I4, C.curve([(x * 1.0, 7.1, .2), (x, 7.2, 3.2), (x * .5, 9, 3.5), (x, 10.8, 3.0), (x, 10.9, .2)], 4), .1, .1, 8)
    W.torus(g, "Iron", AT(0, 9, 3.75) @ RY(PI / 2), .4, .09, 18, 7)
    C.tube(g, "Straw", I4, W.sag((0, 9, 4.1), p, .2, 6), .11, .11, 7)
    W.coil(g, 2.6, 5.4, 0, 1.0, .13, 5)
    L.transformed(g, AT(-4.6, 3.2, 0) @ RZ(.4) @ SC(.9), K.barrel)


# ---------------------------------------------------------------- 큰 돌일: 수도교 · 다리 · 신전 터
def arch_ok(arches, pad):
    """아치 구멍에 걸리는 다듬돌은 뺀다. arches = [(가운데, 홍예 시작 높이, 반지름)…]"""
    def ok(a, z, w, h):
        for cx, zs, r in arches:
            dx = max(0, abs(a - cx) - w / 2)
            if z + h <= zs and dx < r:
                return False
            if z + h > zs and math.hypot(dx, max(0, z - zs)) < r + pad:
                return False
        return True
    return ok


def aqueduct_span(g):
    """수도교 한 칸(x 로 40.02 이어짐): 다듬돌 벽 · 쐐기돌 아치 두 층(큰 것 둘, 작은 것 넷) · 돌림띠 · 온천물 도랑과 덮개돌. 높이 43.7"""
    H, S, V2 = 20.01, ("Travertine", "Travertine", "MarbleWall", "Travertine", "MarbleDark"), ("MarbleDark", "Travertine")
    for cx, w in ((-18.5, 3.02), (0, 6), (18.5, 3.02)):                                                   # 아래층 기둥
        bx(g, "Travertine", cx, 0, -1, w - .1, 5.7, 27.2, 0)
        for s in (-1, 1):
            if abs(cx + s * w / 2) < 19.9:
                face(g, S, "+x" if s > 0 else "-x", cx + s * (w / 2 - .06), -2.8, 2.8, 1.6, 15.2, 1.9, 2.8, .16, 3, None, .1, 23)
        x0, x1 = max(-H, cx - w / 2 - .3), min(H, cx + w / 2 + .3)
        for s in (-1, 1):
            mould(g, "BasaltLight", x0, x1, s * 2.1, -.4, 2.3, [(.22, 0), (.22, 1.5), (.08, 1.75), (.02, 2.0)], (int(x0 > -H), int(x1 < H)))
            mould(g, "Travertine", x0, x1, s * 2.4, 15.1, 1.5, [(0, 0), (.1, .1), (.1, .3), (.26, .5), (.26, .8), (.14, .92)], (int(x0 > -H), int(x1 < H)), ((1, s, .8, .4),))
    for cx in (-10, 10):
        K.spandrel(g, "Travertine", cx, 16, 7.15, 26.1, -2.85, 2.85, 12)
        K.voussoir(g, V2, cx, 16, 7, 1.7, -3.2, 3.2, 15, "Travertine")
    ok = arch_ok(((-10, 16, 7), (10, 16, 7)), .4)
    for ax, at in (("-y", -2.84), ("+y", 2.84)):
        for a, b in ((-H, -17), (-3, 3), (17, H)):
            face(g, S, ax, at, a, b, 1.6, 15.1, 1.9, 3.0, .24, 1, None, .1, 23)
        face(g, S, ax, at, -H, H, 16, 26.0, 1.45, 2.9, .24, 4, ok, .1, 29)
    for s in (-1, 1):                                                                                   # 층 사이 돌림띠와 까치발
        mould(g, "Travertine", -H, H, s * 2.7, 25.9, 1.7, [(0, 0), (.08, .06), (.08, .22), (.3, .5), (.34, .56), (.34, .86), (.2, 1.0)], (0, 0))
        for i in range(20):
            fr(g, "Travertine", -19 + 2 * i, s * 3.5, 25.42, .42, .3, .62, .5, .9, 0, s * .1)
    bx(g, "Travertine", 0, 0, 26.0, 40.02, 4.4, .85, 0)
    A2 = (-15, -5, 5, 15)
    for cx, w in ((-19, 2.02), (-10, 4), (0, 4), (10, 4), (19, 2.02)):                                      # 위층 기둥
        bx(g, "Travertine", cx, 0, 26.8, w - .1, 4.3, 13.4, 0)
        for s in (-1, 1):
            if abs(cx + s * w / 2) < 19.9:
                face(g, S, "+x" if s > 0 else "-x", cx + s * (w / 2 - .06), -2.1, 2.1, 27.4, 32.4, 1.25, 2.1, .12, 6, None, .08, 23)
        x0, x1 = max(-H, cx - w / 2 - .2), min(H, cx + w / 2 + .2)
        for s in (-1, 1):
            mould(g, "Travertine", x0, x1, s * 1.75, 32.3, 1.3, [(0, 0), (.08, .06), (.08, .2), (.2, .34), (.2, .56), (.1, .66)], (int(x0 > -H), int(x1 < H)))
    for cx in A2:
        K.spandrel(g, "Travertine", cx, 33.1, 3.08, 40.1, -2.15, 2.15, 8)
        K.voussoir(g, V2, cx, 33.1, 3, 1.1, -2.42, 2.42, 11, "Travertine")
    ok2 = arch_ok([(c, 33.1, 3) for c in A2], .25)
    for ax, at in (("-y", -2.14), ("+y", 2.14)):
        for a, b in ((-H, -18), (-12, -8), (-2, 2), (8, 12), (18, H)):
            face(g, S, ax, at, a, b, 27.2, 32.3, 1.3, 2.1, .18, 2, None, .08, 23)
        face(g, S, ax, at, -H, H, 33.0, 39.9, 1.15, 2.3, .18, 5, ok2, .08, 31)
    for s in (-1, 1):
        mould(g, "Travertine", -H, H, s * 1.7, 39.8, 1.5, [(0, 0), (.08, .06), (.08, .2), (.28, .44), (.3, .72), (.18, .84)], (0, 0))
        for i in range(8):                                                                              # 도랑 옆벽: 돌마다 높이와 이빠짐이 다르다
            a, b = -H + 40.02 * i / 8, -H + 40.02 * (i + 1) / 8
            lip = 3.0 - (.5 if (i * 3 + (s > 0)) % 8 == 5 else 0)
            mould(g, "Travertine", a + .02, b - .02, s * 1.92, 40.5, .8, [(0, 0), (0, lip - .5), (.12, lip - .4), (.12, lip - .06), (.04, lip)], (0, 0), ((1 if i % 2 else -1, s, lip, .3 + .1 * (i % 3)),))
    bx(g, "Travertine", 0, 0, 40.4, 40.02, 3.4, .7, 0)
    g["HotWater"].box(0, 0, 41.8, 40.02, 3.06, .2)
    for i, (x, rz) in enumerate(((-17.4, .02), (-14.9, -.03), (-12.3, .02), (3.2, 0), (5.8, .04), (8.2, -.2))):                 # 덮개돌
        frag(g, "MarbleDark" if i % 3 == 1 else "Travertine", AT(x, .1 * (i % 2), 43.42) @ RZ(rz), 2.4, 4.5, .55, i, 4, .25)
    ash(g, -15, 0, 43.9, 5.6, 2.6, .24, .05)
    ash(g, 5, .3, 43.9, 5, 2.4, .22, -.08)
    for x, y in ((-4.6, -2.9), (13.4, 3.0), (-17.6, 3.0)):                                                     # 돌림띠에 뿌리내린 풀
        fronds(g, x, y, 26.86, 1.2, 12, int(x * 3), w=.2)
        for k in range(3):
            trail(g, x + .3 * k - .3, y, 26.9, 1.6 + .7 * k, (PI / 2 if y > 0 else -PI / 2) + .2 * (k - 1) + .001, out=.75)
    g["Vent"].box(10, 0, 42.4, .8, .8, .8)


def bridge_span(g):
    """칼데라 돌다리 한 칸(x 로 40.02 이어짐, 원점 = 물): 물가름 달린 다듬돌 교각 · 쐐기돌 큰 아치 · 까치발 돌림띠 · 방패와 불꽃 · 판석 깔린 상판. 윗면 79. 난간은 S_Bridge_Rail 이 선다"""
    H, D = 20.01, 6.0
    S = ("BasaltLight", "BasaltLight", "MarbleDark", "BasaltLight")
    U = ("Travertine", "MarbleDark", "Travertine", "Travertine")
    for s in (-1, 1):
        bx(g, "BasaltLight", s * 17.52, 0, 0, 4.96, 11.6, 61, 0)
        ax = "-x" if s > 0 else "+x"
        face(g, S, ax, s * 15.06, -5.8, 5.8, 3.4, 58.6, 2.9, 3.9, .3, 2, None, .18, 27)
        a, b = sorted((s * 15.0, s * H))
        for ya, at in (("-y", -5.78), ("+y", 5.78)):
            face(g, S, ya, at, a, b, 3.4, 58.6, 2.9, 3.4, .3, 5, None, .18, 27)
        for e in (-1, 1):
            mould(g, "BasaltLight", a - (.5 if s > 0 else 0), b + (.5 if s < 0 else 0), e * 4.6, -.5, 3.4, [(.3, 0), (.3, 2.6), (.12, 3.2), (0, 3.9)], (int(s > 0), int(s < 0)))
            mould(g, "Travertine", a - (.2 if s > 0 else 0), b + (.2 if s < 0 else 0), e * 4.3, 58.5, 3.4, [(0, 0), (.14, .14), (.14, .6), (.44, 1.1), (.5, 1.2), (.5, 1.9), (.3, 2.1)], (int(s > 0), int(s < 0)), ((-s, e, 1.9, .6),))
        bx(g, "Travertine", s * 17.52, 0, 59.4, 4.98, 9, 1.4, 0)
    for e in (-1, 1):                                                                                      # 물가름(+x 끝 교각에만: 이웃과 겹치지 않게)
        for k in range(17):
            z0, z1 = 3.0 * k - .5, 3.0 * k + 2.44
            w, o = 4.7 - .03 * k + .12 * ((k * 3) % 3), 5.2 - .04 * k + .1 * (k % 2)
            q = [(20 - w, e * 5.6), (20 + w, e * 5.6), (20 + w * .5, e * (5.8 + o * .55)), (20, e * (5.8 + o)), (20 - w * .5, e * (5.8 + o * .55))]
            c = (20, e * 7.4)
            r = lambda f, z: [(c[0] + (x - c[0]) * f, c[1] + (y - c[1]) * f, z) for x, y in q]
            K.loft(g, "MarbleDark" if k % 5 == 3 else "BasaltLight", [r(.96, z0), r(1, z0 + .16), r(1, z1 - .16), r(.96, z1), r(.96, z1 + .08)])
        for k, (f, z) in enumerate(((1.06, 50.4), (.78, 51.6), (.5, 52.9))):                                     # 층진 삿갓돌
            q = [(20 - 4.6 * f, e * 5.6), (20 + 4.6 * f, e * 5.6), (20 + 2.3 * f, e * (5.8 + 2.8 * f)), (20, e * (5.8 + 5.0 * f)), (20 - 2.3 * f, e * (5.8 + 2.8 * f))]
            r = lambda m, z: [(20 + (x - 20) * m, e * 5.6 + (y - e * 5.6) * m, z) for x, y in q]
            K.loft(g, "Travertine", [r(1, z), r(1, z + .7), r(.8, z + 1.3)])
        W.torus(g, "Iron", AT(20, e * 11.0, 22) @ RX(PI / 2), .8, .15, 22, 8)
        ball(g, "Iron", 20, e * 10.86, 22.8, .26, seg=10)
    K.spandrel(g, "Travertine", 0, 61, 14.25, 77.9, -5.8, 5.8, 16)
    for s in (-1, 1):
        bx(g, "Travertine", s * 17.12, 0, 60.7, 5.78, 11.6, 17.2, 0)
    K.voussoir(g, ("MarbleDark", "Travertine"), 0, 61, 14, 2.4, -6.35, 6.35, 21, "MarbleWall")
    ok = arch_ok(((0, 61, 14),), .5)
    for ax, at in (("-y", -5.78), ("+y", 5.78)):
        face(g, U, ax, at, -H, H, 60.9, 76.7, 2.0, 3.6, .3, 3, ok, .14, 37)
    for s in (-1, 1):
        r = C.front(0, s * -6.7, 76.5) if s > 0 else RZ(PI) @ C.front(0, -6.7, 76.5)
        plate(g, "MarbleWall", r, [(-1.15, -1.5), (1.15, -1.5), (1.5, 1.15), (-1.5, 1.15)], .3, .08)
        blaze(g, "Bronze", r @ AT(0, -1.15, .26), 1.05, .2)
        for x in (-16.9, 16.9):                                                                             # 청동 방패
            M = AT(x, s * 6.04, 71.5) @ (RX(PI / 2) if s < 0 else RZ(PI) @ RX(PI / 2))
            W.turn(g, "Bronze", M, [(1.7, -.1), (1.75, .14), (1.6, .24), (1.45, .16), (1.1, .34), (.5, .5), (.02, .56)], 32)
            K.rosette(g, "Gold", M @ AT(0, 0, .42), .62, 8)
            for k in range(12):
                p = M @ V((1.6 * math.cos(k * PI / 6), 1.6 * math.sin(k * PI / 6), .24))
                ball(g, "Gold", *p, .09, seg=6)
        for i in range(16):                                                                                  # 까치발
            x = -18.75 + 2.5 * i
            fr(g, "Travertine", x, s * 6.1, 76.5, .9, .5, 1.3, 1.0, 1.5, 0, s * .25)
        mould(g, "Travertine", -H, H, s * 5.6, 77.7, 2.4, [(0, 0), (.14, .1), (.14, .5), (.3, .62), (.3, 1.1), (.2, 1.26)], (0, 0))
        for x in (-9, 9):                                                                                    # 물 빠지는 돌홈통
            fr(g, "BasaltLight", x, s * 7.3, 77.9, .8, 1.5, .5, .66, 1.4)
            bx(g, "Soot", x, s * 8.04, 78.1, .36, .06, .22, 0)
    bx(g, "BasaltLight", 0, 0, 77.8, 40.02, 9.4, .96, 0)
    q = random.Random(4)
    ys = [-5.4, -3.3, -1.0, 1.2, 3.2, 5.4]
    for j, (a, b) in enumerate(zip(ys, ys[1:])):                                                              # 판석: 줄마다 이음매가 어긋난다
        n = 11 + j % 2
        for i in range(n):
            x0, x1 = -H + 40.02 * i / n, -H + 40.02 * (i + 1) / n
            bx(g, ("BasaltLight", "MarbleDark", "BasaltLight", "Basalt")[(i * 3 + j * 5) % 4], (x0 + x1) / 2, (a + b) / 2, 78.5, x1 - x0 - .06, b - a - .06, .44 + .07 * q.random(), .07)


def ruin_temple(g):
    """무너진 신전 터(기단 34 × 22): 세 단 돌기단과 깨진 바닥 판석 · 높이가 다른 홈 기둥 다섯 · 기둥 둘에 남은 들보 · 쓰러진 토막과 코린트 머리. 높이 23"""
    for i, (w, d, z) in enumerate(((34, 22, -.6), (32.4, 20.4, .86), (30.8, 18.8, 1.66))):
        h = 1.5 if i == 0 else .84
        bx(g, "BasaltLight", 0, 0, z - .1, w - 1.6, d - 1.6, h, 0)
        for s in (-1, 1):
            for k in range(6):
                a, b = -w / 2 + w * k / 6, -w / 2 + w * (k + 1) / 6
                mould(g, ("MarbleDark", "BasaltLight", "MarbleDark")[(k + i) % 3], a + .02, b - .02, s * (d / 2 - .9), z, 1.8, [(-.06, 0), (0, .08), (0, h - .16), (-.05, h - .04), (-.1, h)], (int(k == 0), int(k == 5)), ((1 if (k + i) % 2 else -1, s, h, .16 + .16 * ((k * 3 + i) % 3)),))
            for k in range(3):
                a = -d / 2 + 1.8 + (d - 3.6) * (k + .5) / 3
                tier(g, "MarbleDark" if k != 1 else "BasaltLight", s * (w / 2 - .9), a, z, 1.8, (d - 3.6) / 3 - .04, [(-.04, 0), (0, .08), (0, h - .12), (-.08, h)], ((s, 1 if k % 2 else -1, h, .3),))
    q = random.Random(8)
    for i in range(10):                                                                                      # 바닥 판석(몇 장은 깨지거나 없다)
        for j in range(6):
            x, y = -13.2 + 2.93 * i, -7.4 + 2.95 * j
            k = q.random()
            if k < .09:
                continue
            if k < .22:
                frag(g, "MarbleDark", AT(x - .3, y, 2.3) @ RZ(.1), 2.0, 2.5, .5 + .1 * q.random(), i * 7 + j, 7, .8)
                continue
            bx(g, ("MarbleDark", "MarbleWall", "MarbleDark", "BasaltLight")[(i * 5 + j * 3) % 4], x, y, 2.3, 2.87, 2.89, .44 + .12 * q.random(), .07, rx=.012 * q.uniform(-1, 1), ry=.012 * q.uniform(-1, 1))
    for k in range(3):                                                                                        # 앞 계단
        w = 18 - .8 * k
        for i in range(5):
            a, b = -6 - w / 2 + w * i / 5, -6 - w / 2 + w * (i + 1) / 5
            mould(g, "MarbleDark" if (i + k) % 3 else "BasaltLight", a + .02, b - .02, -13.2 + .95 * k, -.4, 1.5, [(0, 0), (0, .7 + .66 * k), (.07, .76 + .66 * k), (.05, .94 + .66 * k), (-.04, 1.02 + .66 * k)], (int(i == 0), int(i == 4)), ((1, -1, .98 + .66 * k, .2 + .1 * (i % 3)),))
    for x, h in ((-12, 0), (-6, 11), (0, 0), (6, 6.5), (12, 14)):
        def one(t, h=h):
            if h:
                K.broken(t, h, 3 if h > 8 else 2)
            else:
                K.column_full(t)
        L.transformed(g, AT(x, -7, 2.7), one)
    L.transformed(g, AT(-6, -7, 20.1), lambda t: K.beam_piece(t, -7.9, 7.9, (True, False)))
    for x, y, ln, rz in ((-4.2, 4.6, 3.3, .05), (-.4, 4.9, 3.2, .12), (3.4, 5.6, 3.1, .24), (7.6, 3.2, 2.8, 1.1)):
        L.transformed(g, AT(0, 0, 2.75), lambda t: K.drum_piece(t, x, y, ln, rz, 1.28))
    L.transformed(g, AT(12, 5.6, 3.55) @ RZ(.7) @ RY(.62) @ AT(0, 0, -.25), lambda t: C.corinth(t, "Marble", 0, 0, 0, 1.12, 2.0))
    L.transformed(g, AT(-11.2, 5.4, 2.8) @ RZ(.6) @ RY(.1), lambda t: K.beam_piece(t, -2.6, 2.6, (True, False)))
    L.transformed(g, AT(0, 0, 2.7), lambda t: rubble(t, (("MarbleDark", 10.4, -2.4, 2.0, 1.5, 1.1, .4), ("Marble", 4.6, -3.0, 1.3, 1.0, .7, 1.1), ("MarbleDark", -8.6, -2.8, 1.6, 1.2, .8, .2), ("Marble", -2.6, .4, 1.0, .8, .5, .7))))
    rubble(g, (("MarbleDark", 18.6, -3, 2.2, 1.7, 1.2, .5), ("BasaltLight", 9.6, -13, 1.8, 1.3, .9, .9), ("Marble", -18.6, 5.4, 1.5, 1.1, .8, .3)))
    for x, y in ((14.2, 7.6), (-14.4, -3.6), (4.6, 7.9)):
        fronds(g, x, y, 2.75, 1.5, 16, int(x), w=.2)
        shrub(g, x + .6, y - .4, 2.7, 1.8, int(x) + 50, .5)


# ---------------------------------------------------------------- 야영지
def camp_fire(g):
    """군단병의 모닥불: 돌 두른 불자리 · 엇쌓은 장작과 불꽃 · 세 다리에 건 솥 · 통나무 앉을 자리 둘. 폭 16"""
    for i in range(11):
        a = 2 * PI * i / 11
        frag(g, ("BasaltLight", "MarbleDark", "BasaltLight")[i % 3], AT(2.5 * math.cos(a), 2.5 * math.sin(a), -.2) @ RZ(a + .2), .95, 1.2, .8 + .12 * (i % 3), i, 7, .4)
    lathe(g, "Soot", 0, 0, -.05, [(2.3, 0), (2.1, .16), (1.0, .3), (.05, .34)], 24)
    for i in range(6):                                                                                       # 원뿔로 기댄 장작
        a = 2 * PI * i / 6 + .3
        limb(g, "Wood" if i % 2 else "Soot", [(1.5 * math.cos(a), 1.5 * math.sin(a), .1), (.7 * math.cos(a), .7 * math.sin(a), 1.1), (-.22 * math.cos(a), -.22 * math.sin(a), 2.2)], [.27, .25, .2], 11, .05, i, 4, cut="WoodLight")
    for i in range(12):
        a, r = i * 2.4, 1.5 * math.sqrt((i + .4) / 12)
        C.lump(g, "Coal" if i % 3 == 0 else "Soot", AT(r * math.cos(a), r * math.sin(a), .42), .27, .24, .2, i, 12)
    flame(g, 0, 0, .7, 3.0, 1.3, 6)
    for i in range(3):                                                                                       # 솥걸이
        a = 2 * PI * i / 3 + .8
        limb(g, "Wood", [(3.4 * math.cos(a), 3.4 * math.sin(a), -.2), (1.7 * math.cos(a), 1.7 * math.sin(a), 3.4), (-.3 * math.cos(a), -.3 * math.sin(a), 7.0)], [.17, .15, .12], 9, .03, i, 3)
    lash(g, (0, 0, 6.45), (0, 0, 1), .3, 6, .06)
    chain(g, "Iron", (0, 0, 6.3), (0, 0, 5.3), 0, .28, .045)
    lathe(g, "Iron", 0, 0, 3.75, [(.1, 0), (.7, .12), (1.0, .5), (1.02, .9), (.86, 1.16), (.98, 1.24), (.98, 1.34), (.84, 1.32), (.74, 1.1)], 26)
    lathe(g, "Terracotta", 0, 0, 4.72, [(.8, 0), (.5, .06), (.02, .08)], 18)
    C.tube(g, "Iron", I4, [(.94 * math.cos(a), 0, 4.95 + .5 * math.sin(a)) for a in (PI * k / 12 for k in range(13))], .045, .045, 6)
    for x, y, rz, ln in ((7.0, 3.0, 1.25, 6.4), (-6.0, 6.0, 2.2, 5.8)):                                       # 앉을 통나무(윗면을 다듬었다)
        def seat(t, ln=ln):
            limb(t, "Wood", [(-ln / 2, 0, .8), (0, .05, .84), (ln / 2, -.04, .8)], [.76, .8, .72], 16, .05, ln, 5, cut="WoodLight")
            board(t, "WoodLight", AT(0, 0, 1.56), ln - .5, 1.05, .16, int(ln), 3)
            for e in (-1, 1):
                frag(t, "BasaltLight", AT(e * ln * .32, 0, -.2) @ RZ(.3 * e), 1.1, 2.2, .7, int(ln) + e, 6, .4)
        L.transformed(g, AT(x, y, 0) @ RZ(rz), seat)
    for i, (x, y, z, rz, rx) in enumerate(((4.4, -3.6, .25, .4, 0), (5.0, -3.2, .25, .2, 0), (4.7, -3.4, .68, .6, 0), (4.0, -3.0, .25, .5, 0))):      # 남은 장작
        c, s = math.cos(rz), math.sin(rz)
        limb(g, "Wood", [(x - 1.2 * c, y - 1.2 * s, z), (x + 1.2 * c, y + 1.2 * s, z)], [.24, .22], 10, .05, i, 4, cut="WoodLight")
    W.bucket(g, -3.6, -2.6, 0, .9)
    W.mug(g, 5.9, 1.0, 1.66, .9)
    g["LampPt"].box(0, 0, 3.2, .5, .5, .5)


def camp_tent(g):
    """군단병의 천막(용마루 = y 방향): 처진 두 자락과 덧댄 헝겊 · 엇건 장대 · 당김줄과 말뚝 · 안에 깔개·방패·등짐. 폭 18 깊이 10 높이 9"""
    HW, D, HT, ZB = 7.6, 4.7, 8.2, .5

    def roof(s, o=0.0):
        def f(u, v):                                                                                   # u 0 = 용마루 … 1 = 자락, v = 앞뒤
            k = math.sin(PI * u)
            y = -D + 2 * D * v
            x = HW * u * (1 - .05 * math.sin(PI * v))
            z = HT - (HT - ZB) * u - k * (.75 + .5 * math.sin(PI * v)) - .34 * math.sin(PI * v) * (1 - u) + .06 * math.sin(v * 24) * u + o
            return (s * x, y, z)
        return f
    for s, m in ((-1, "Leather"), (1, "Linen")):
        n = 5
        for i in range(n):
            f = roof(s, .02 * (i % 2))
            W.sheet(g, m if i != 2 else "Fabric", lambda u, v: f(u, (i + v) / n), 16, 5, .09)
        f = roof(s, .07)
        for u0, v0, w, h in ((.3, .12, .16, .15), (.62, .66, .14, .18)):
            W.sheet(g, "Straw", lambda u, v: f(u0 + w * u, v0 + h * v), 5, 5, .06)
        for v in (.02, .34, .66, .98):                                                                  # 당김줄과 말뚝
            a = V(f(1, v))
            b = V((a.x + s * 1.7, a.y + (v - .5) * 1.6, .1))
            C.tube(g, "Straw", I4, [a + V((-s * .2, 0, .1)), b], .05, .05, 6)
            limb(g, "Wood", [(b.x - s * .22, b.y, -.5), (b.x + s * .12, b.y, .5)], [.09, .13], 8, .03, v * 9, 3, cut="WoodLight")
            W.torus(g, "Bronze", AT(a.x - s * .2, a.y, a.z + .16) @ RY(s * .8), .12, .035, 12, 5)
    limb(g, "Wood", [(0, -D - .9, HT - .06), (0, 0, HT - .42), (0, D + .9, HT - .06)], [.17, .17, .15], 10, .03, 2, 3)
    for y in (-D - .25, D + .25):
        for s in (-1, 1):
            limb(g, "Wood", [(s * 3.0, y, -.4), (s * 1.3, y, HT * .55), (-s * .42, y, HT + .75)], [.2, .18, .14], 11, .035, s + y, 3)
        lash(g, (0, y, HT - .1), (0, 1, 0), .3, 5, .06)
    f = roof(1)
    W.sheet(g, "Leather", lambda u, v: (4.9 - 4.7 * u + .05 * math.sin(v * 16), D + .02 + .12 * math.sin(u * 9) * v, (HT - .7 - (4.9 - 4.7 * u) * .98) * (1 - v) + .1), 14, 10, .07)       # 뒷막
    W.sheet(g, "Leather", lambda u, v: (-4.9 + 4.7 * u + .05 * math.sin(v * 16), D + .1 + .12 * math.sin(u * 9) * v, (HT - .7 - (4.9 - 4.7 * u) * .98) * (1 - v) + .1), 14, 10, .07)
    # 안
    W.sheet(g, "Fabric", lambda u, v: (-3.6 + 2.4 * u, -2.6 + 6.0 * v, .14 + .03 * math.sin(u * 14) * math.sin(v * 9)), 10, 14, .1)
    W.sheet(g, "FabricBlue", lambda u, v: (1.0 + 2.5 * u, -2.6 + 6.0 * v, .14 + .03 * math.sin(u * 12 + 1) * math.sin(v * 8)), 10, 14, .1)
    W.bolt(g, -2.4, 2.7, .2, "Linen", 2.2, .36, .05)
    W.bolt(g, 2.3, 2.7, .2, "FabricGold", 2.2, .34, -.06)
    W.sack(g, 0, 3.5, 0, 1.2, "Leather", None, .06, .4)
    W.basket(g, .1, 1.6, 0, .6, .6, ("Bread",))
    W.lantern(g, 0, -.4, 0, .8, False)
    M = AT(-4.4, -3.6, 1.75) @ RZ(-.5) @ RX(PI / 2 - .25)                                                    # 기대 둔 둥근 방패와 창
    W.turn(g, "Fabric", M, [(1.55, -.08), (1.6, .02), (1.2, .2), (.5, .34), (.02, .38)], 32)
    W.turn(g, "Bronze", M, [(1.52, .0), (1.66, .04), (1.66, .14), (1.5, .12)], 32)
    W.turn(g, "Bronze", M, [(.46, .28), (.44, .42), (.24, .58), (.02, .64)], 20)
    blaze(g, "Gold", M @ AT(0, .55, .2) @ RX(-.18), .38, .1)
    for i, x in enumerate((3.4, 3.8)):
        a, b = V((x, -D - 1.0, 0)), V((x * .55, -D - .5, 8.6))
        limb(g, "WoodLight", [a, b], [.09, .08], 8, .02, i, 2)
        d = (b - a).normalized()
        W.turn(g, "Iron", AT(*b) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4(), [(.11, -.3), (.12, 0), (.24, .18), (.18, .5), (.02, 1.1)], 4)


OBJ = {
    "Greenhouse": greenhouse, "Pot_Urn": pot_urn, "Pot_Tub": pot_tub, "Pot_Stone": pot_stone,
    "Sign_Smith": sign(em_smith), "Sign_Inn": sign(em_inn), "Sign_Herb": sign(em_herb), "Sign_Store": sign(em_store), "Sign_Bath": sign(em_bath), "Sign_Harbor": sign(em_boat),
    "Awning_Smith": awning(24, 9.4, 10, ("Leather", "Fabric")), "Awning_Herb": awning(13, 7, 14, ("FabricBlue", "Linen")), "Awning_Store": awning(24, 8.4, 13, ("Fabric", "Linen")), "Awning_Harbor": awning(17, 8, 14, ("FabricGold", "Linen"), (-8, 8)),
    "Brazier": brazier, "Brazier_Stand": brazier_stand, "Market_Stall": market_stall, "Stall_Food": stall_food, "Stall_Ware": stall_ware, "Column_Drums": column_drums,
    "Balcony": balcony, "Water_Tank": water_tank, "Store_Load": store_load, "Ferry": ferry, "Dock_Crane": dock_crane,
    "Aqueduct_Span": aqueduct_span, "Bridge_Span": bridge_span, "Ruin_Temple": ruin_temple, "Camp_Fire": camp_fire, "Camp_Tent": camp_tent,
}
PREFIX = {"O%02d" % i: "O_" + n for i, n in enumerate(OBJ)}


def main():
    K.ship(OBJ, PREFIX, "O_", "KalodorObjects", sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    print("done")


if __name__ == "__main__":
    main()
