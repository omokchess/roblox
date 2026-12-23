# -*- coding: utf-8 -*-
"""
kalodor_relics.py — 칼로도르(지열지대)에서 상자·원판 몇 개로 때웠던 물건을 가까이서 봐도 읽히게 다시 만든 틀. (2026-12-23)

사용자: "디테일 표현이 덜 된 물건들의 디테일도 살려줘." 지시 = 회사/지시/지열_거친물건.md, 조사표·바꿔 끼우는 표 = 회사/지열_물건조사.md
단위 스터드(캐릭터 키 5), 원점 = 바닥 가운데, 앞 = -y. 블렌더 (x, y, z) = 로블록스 (-x, z, y). 놓는 이름 = "R_" + 이름.
앞부분 = 조각 장식(월계 잎·월계관·사자 머리·방패·주두·조개·포도덩굴·천·이 빠짐). models/build_colosseum.py 도 이 장식을 쓴다.
  blender -b -P models/kalodor_relics.py [-- 이름 …]   이름이 없으면 KalodorRelics.fbx · .json, 있으면 그것만 사진(RELIC_OUT)
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import hanok_lib as L  # noqa: E402
import roman_lib as R  # noqa: E402
from kalodor_furn import ball, bx, check, finish, lathe, log, nail, points, rod  # noqa: E402
from kalodor_wares import rope, sag, sheet, sub, torus, turn  # noqa: E402

PI, TAU = math.pi, math.pi * 2
RELIC, HITS, M0 = {}, {}, Matrix()


def relic(name, *hit):
    """hit = 부딪히는 상자 (폭, 깊이, 높이[, 가운데 y])"""
    def deco(fn):
        RELIC[name] = fn
        if hit:
            HITS[name] = hit
        return fn
    return deco


# ---------------------------------------------------------------- 자리
def T(x, y, z):
    return Matrix.Translation((x, y, z))


def RX(a):
    return Matrix.Rotation(a, 4, "X")


def RY(a):
    return Matrix.Rotation(a, 4, "Y")


def RZ(a):
    return Matrix.Rotation(a, 4, "Z")


def S(x, y=None, z=None):
    return Matrix.Diagonal((x, x if y is None else y, x if z is None else z, 1))


def front(x, y, z, rz=0.0):
    """벽면 좌표(가로, 세로, 튀어나옴) → 앞(-y)을 보는 자리"""
    return T(x, y, z) @ RZ(rz) @ RX(PI / 2)


def raw(g, m, M, vs, fs):
    g[m].add_mesh([M @ Vector(v) for v in vs], fs)


def loft(g, m, M, rings):
    """고리(점 목록)들을 잇고 양 끝을 막는다. 끝 고리가 점 하나면 뾰족하게"""
    vs, at = [], []
    for r in rings:
        at.append((len(vs), len(r)))
        vs += r
    fs = []
    for (a, n), (b, k) in zip(at, at[1:]):
        for i in range(max(n, k)):
            j = (i + 1) % max(n, k)
            fs.append((a, b + j, b + i) if n == 1 else (a + i, a + j, b) if k == 1 else (a + i, a + j, b + j, b + i))
    if at[0][1] > 2:
        fs.append(tuple(range(at[0][1]))[::-1])
    if at[-1][1] > 2:
        fs.append(tuple(range(at[-1][0], at[-1][0] + at[-1][1])))
    raw(g, m, M, vs, fs)


def curve(pts, n=5):
    """적은 점을 부드럽게(캣멀롬)"""
    p = [Vector(pts[0]), *map(Vector, pts), Vector(pts[-1])]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [p[-2]]


def tube(g, m, M, pts, r, r1=None, seg=8, flat=1.0):
    """점들을 따라가는 매끈한 관(이음매 없음). r → r1 로 가늘어진다"""
    pts = [Vector(p) for p in pts]
    r1 = r if r1 is None else r1
    up, rings = None, []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if up is None:
            up = d.orthogonal().normalized()
        up = (up - d * up.dot(d)).normalized()
        v = d.cross(up)
        q = r + (r1 - r) * i / (len(pts) - 1)
        rings.append([p + (up * math.cos(TAU * k / seg) + v * math.sin(TAU * k / seg) * flat) * q for k in range(seg)])
    loft(g, m, M, rings)


# ---------------------------------------------------------------- 돌: 쇠시리와 이 빠짐
def chip(g, m, n0, cuts):
    """n0 뒤에 보탠 덩어리의 모서리를 판으로 잘라 이 빠진 자국을 낸다. cuts = [(자리, 바깥 방향)…]"""
    bm = g[m].bm
    bm.verts.ensure_lookup_table()
    vs = {v for v in bm.verts[n0:]}
    for co, no in cuts:
        fs = {f for v in vs for f in v.link_faces}
        es = {e for v in vs for e in v.link_edges}
        r = bmesh.ops.bisect_plane(bm, geom=[*vs, *es, *fs], dist=1e-4, plane_co=co, plane_no=Vector(no).normalized(), clear_outer=True)
        cut = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge) and e.is_valid]
        vs = {v for v in vs if v.is_valid} | {v for v in r["geom_cut"] if isinstance(v, bmesh.types.BMVert) and v.is_valid}
        op = [e for e in cut if len(e.link_faces) == 1]
        if op:
            bmesh.ops.holes_fill(bm, edges=op, sides=0)
        vs = {v for v in vs if v.is_valid}
    bm.verts.index_update()


def mark(g, m):
    g[m].bm.verts.ensure_lookup_table()
    return len(g[m].bm.verts)


def tier(g, m, x, y, z, w, d, prof, chips=(), rz=0.0):
    """네모 쇠시리 덩어리. prof = [(내민 만큼, 높이)…] 아래부터. chips = [(±1, ±1, 높이, 크기)…] 이 빠진 모서리(크기만큼 깎임)"""
    n0 = mark(g, m)
    M = T(x, y, z) @ RZ(rz)
    loft(g, m, M, [[Vector((a * (w / 2 + o), b * (d / 2 + o), h)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for o, h in prof])
    if chips:
        top = max(o for o, _ in prof)
        out = []
        for a, b, h, s in chips:
            no = M.to_3x3() @ Vector((a or .001, b or .001, .55 if h > prof[-1][1] * .5 else -.55)).normalized()
            out.append((M @ Vector((a * (w / 2 + top), b * (d / 2 + top), h)) - no * s, no))
        chip(g, m, n0, out)


STEP = [(0, 0), (.0, .1), (-.03, .12)]


def cap(o=.16, h=.4):
    """갓돌: 턱 · 오목 · 볼록 · 납작"""
    return [(0, 0), (o * .25, h * .06), (o * .25, h * .2), (o * .4, h * .3), (o * .75, h * .42), (o * .85, h * .5), (o, h * .52), (o, h * .9), (o * .86, h)]


def foot(o=.16, h=.4):
    """밑돌: 갓돌을 뒤집은 것"""
    return [(o * .9, 0), (o, h * .08), (o, h * .42), (o * .8, h * .5), (o * .72, h * .62), (o * .35, h * .74), (o * .22, h * .84), (o * .22, h * .94), (0, h)]


def bead(g, m, a, b, r, n):
    """구슬 줄"""
    a, b = Vector(a), Vector(b)
    for i in range(n):
        ball(g, m, *a.lerp(b, (i + .5) / n), r, seg=8)


def frame(g, m, M, w, h, t=.1, d=.08):
    """벽면의 네모 테(두 겹 쇠시리)"""
    for k, (o, tt, dd) in enumerate(((0, t, d), (-t * 1.1, t * .5, d * .55))):
        x0, y0, x1, y1 = w / 2 + o, h / 2 + o, w / 2 + o - tt, h / 2 + o - tt
        for a, b, c, e in (((-x0, -y0), (x0, -y0), (x1, -y1), (-x1, -y1)), ((x0, -y0), (x0, y0), (x1, y1), (x1, -y1)), ((x0, y0), (-x0, y0), (-x1, y1), (x1, y1)), ((-x0, y0), (-x0, -y0), (-x1, -y1), (-x1, y1))):
            q = (a, b, c, e)
            mid = [((a[0] + e[0]) / 2, (a[1] + e[1]) / 2), ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2)]
            raw(g, m, M, [(*p, -.05) for p in q] + [(*a, dd * .5), (*b, dd * .5), (*mid[1], dd), (*mid[0], dd), (*c, dd * .4), (*e, dd * .4)],
                [(3, 2, 1, 0), (0, 1, 5, 4), (4, 5, 6, 7), (7, 6, 8, 9), (9, 8, 2, 3), (1, 2, 8, 6, 5), (0, 4, 7, 9, 3)])


# ---------------------------------------------------------------- 잎과 덩굴
def leaf(g, m, M, ln, w, t=.03, curl=.15, n=5, fat=.8):
    """잎 하나(가로 x 로 뻗고 z 로 볼록, 가운데 잎맥이 솟음)"""
    rings = [[(0, 0, 0)]]
    for i in range(1, n):
        u = i / n
        q = w / 2 * math.sin(PI * u ** fat) + .004
        z = curl * ln * math.sin(u * PI * .8)
        x = u * ln
        rings.append([(x, -q, z), (x, 0, z - t), (x, q, z), (x, 0, z + t + q * .35)])
    loft(g, m, M, rings + [[(ln, 0, curl * ln * .45)]])


def wreath(g, m, M, r, n=13, ln=None, berry=None, tie=None, w=None):
    """월계관: 아래에서 묶여 위로 벌어진 두 가지. 마디마다 잎 셋(바깥·가운데·안)이 겹친다"""
    ln = ln or r * .46
    w = w or ln * .36
    for s in (-1, 1):
        tube(g, m, M, [(s * r * math.sin(a), -r * math.cos(a), 0) for a in (.06 + 2.78 * i / 20 for i in range(21))], r * .05, r * .02, 6)
        for i in range(n):
            a = .14 + 2.7 * i / n
            x, y = s * r * math.sin(a), -r * math.cos(a)
            th = math.atan2(math.sin(a), s * math.cos(a))
            k = 1.08 - .32 * i / n
            for o, lift, up in ((s * -.62, .28, .02), (s * .62, .28, .02), (s * .06 * (-1) ** i, .4, .05)):
                leaf(g, m, M @ T(x, y, up * r) @ RZ(th + o) @ RY(-lift * .6), ln * k, w * k, r * .012, .12, 4)
            if berry and i % 3 == 1:
                for q in (-1, 1):
                    p = M @ Vector((x * (1 + q * .13), y * (1 + q * .13), r * .13))
                    ball(g, berry, *p, r * .05, seg=8)
    if tie:                                                                                  # 묶은 띠와 흘러내린 끈
        torus(g, tie, M @ T(0, -r, r * .02) @ RY(PI / 2), r * .13, r * .05, 14, 6)
        for s in (-1, 1):
            sheet(g, tie, lambda u, v, s=s: M @ Vector((s * (.05 + v * .42 + .05 * math.sin(v * 7)) * r + (u - .5) * r * .16, -r - v * .5 * r + s * (u - .5) * r * .08, r * (.08 + .05 * math.sin(v * 6 + s)))), 2, 9, r * .025)


def spiral(r0, r1, turns, n=26, a0=0.0, s=1):
    """소용돌이 점들(평면)"""
    return [((r0 + (r1 - r0) * i / n) * math.cos(a0 + s * TAU * turns * i / n), (r0 + (r1 - r0) * i / n) * math.sin(a0 + s * TAU * turns * i / n), 0) for i in range(n + 1)]


def grapes(g, m, M, r=.07, rows=(4, 3, 3, 2, 1)):
    for j, n in enumerate(rows):
        for i in range(n):
            p = M @ Vector(((i - (n - 1) / 2) * r * 1.75, -j * r * 1.55, r * (.7 if (i + j) % 2 else .35)))
            ball(g, m, *p, r, seg=8)


def vleaf(g, m, M, s):
    """포도 잎: 갈래 다섯"""
    for a, k in ((0, 1), (.85, .82), (-.85, .82), (1.75, .55), (-1.75, .55)):
        leaf(g, m, M @ RZ(PI / 2 + a), s * k, s * .52 * k, s * .03, .12, 4, .7)


def vine(g, m, M, w, h, n=3, r=.045, fruit=None):
    """물결치며 가는 포도덩굴 돋을새김. 가로 w, 세로 h 안"""
    f = lambda t: Vector(((t - .5) * w, math.sin(t * n * PI) * h * .24, r * .6))
    tube(g, m, M, [f(i / (n * 8)) for i in range(n * 8 + 1)], r, r * .7, 6)
    for i in range(n):
        s = 1 if i % 2 == 0 else -1
        p = f((i + .5) / n)
        vleaf(g, m, M @ T(p.x, p.y - s * h * .1, r) @ RZ(0 if s < 0 else PI), h * .3)
        grapes(g, fruit or m, M @ T(p.x + w / n * .1, -s * h * .02, r) @ RZ(0 if s > 0 else PI), h * .055)
        e = f((i + .12) / n)
        tube(g, m, M @ T(e.x + .02 * w, e.y + s * h * .16, r * .5), spiral(h * .14, h * .02, 1.3, 16, -PI / 2 * s, s), r * .55, r * .3, 5)


def branch(g, m, M, ln, n=8, lw=.3, r=.03, berry=None):
    """곧은 월계 가지"""
    tube(g, m, M, [(ln * i / 8, .04 * ln * math.sin(i * .8), 0) for i in range(9)], r, r * .4, 6)
    for i in range(n):
        x = ln * (i + .4) / n
        for s in (-1, 1):
            leaf(g, m, M @ T(x, .04 * ln * math.sin(i * 8 / n * .8), .01) @ RZ(s * .65) @ RY(-.2), lw * (1.1 - .4 * i / n), lw * .36, .012, .1, 4)
        if berry and i % 2:
            ball(g, berry, *(M @ Vector((x, .1 * lw, .06))), lw * .11, seg=8)
    leaf(g, m, M @ T(ln * .97, 0, 0), lw * .8, lw * .3, .012, .1, 4)


def acanthus(g, m, M, ln, w, curl=.5, t=.05, nu=8, nv=9):
    """아칸서스 잎(세로 y 로 서고 z 로 말려 나온다). 가장자리가 갈래지고 잎맥이 패인다"""
    def f(u, v):
        a = (u - .5) * 2
        e = w / 2 * (1 - .72 * v ** 2.2) * (.8 + .2 * abs(math.sin(v * PI * 3.5 + .5)))
        z = ln * curl * max(0, v - .45) ** 2 * 3.2 + .1 * w * (1 - a * a) + .035 * w * math.cos(a * PI * 4)
        y = ln * (v if v < .8 else .8 + (v - .8) * .5 - (v - .8) ** 2 * 3)
        return M @ Vector((a * e, y + abs(a) * -.06 * ln * v, z))
    sheet(g, m, f, nu, nv, t)


def shell(g, m, M, r, d=.3, ribs=9, t=.06):
    """부채꼴 조개(위로 벌어짐, 골이 패임)"""
    def f(u, v):
        a = PI * u
        k = .5 + .5 * math.cos(u * ribs * TAU)
        q = r * (.1 + .9 * v) * (1 + .05 * (1 - k) * v)
        return M @ Vector((-q * math.cos(a), q * math.sin(a), d * math.sin(v * PI * .55) * (.75 + .25 * (1 - k))))
    sheet(g, m, f, ribs * 5, 5, t)
    turn(g, m, M @ T(0, 0, .02), [(r * .17, 0), (r * .18, d * .5), (r * .08, d * .75)], 12)
    for s in (-1, 1):
        tube(g, m, M @ T(s * r * .24, r * .02, d * .3), spiral(r * .13, r * .02, 1.4, 14, PI / 2, -s), r * .04, r * .025, 6)


# ---------------------------------------------------------------- 깎은 것(거리장). 한 번 깎아 이름으로 돌려쓴다
_CLAY = {}


def clay(g, m, M, name, make, tris):
    """make() → sculpt_lib.Clay. 단위 크기로 깎은 덩어리를 M 자리에 심는다"""
    if name not in _CLAY:
        ob = make().mesh("tmp_" + name, tris)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        seen, junk = set(), []                                                             # 떨어진 부스러기는 버린다
        for v0 in list(bm.verts):
            if v0 in seen:
                continue
            isle, st = [], [v0]
            seen.add(v0)
            while st:
                v = st.pop()
                isle.append(v)
                for e in v.link_edges:
                    o = e.other_vert(v)
                    if o not in seen:
                        seen.add(o)
                        st.append(o)
            if len(isle) < 60:
                junk += isle
        bmesh.ops.delete(bm, geom=junk, context="VERTS")
        bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.verts.index_update()
        _CLAY[name] = [v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces]
        bm.free()
        bpy.data.objects.remove(ob, do_unlink=True)
    raw(g, m, M, *_CLAY[name])


def _lion():
    from sculpt_lib import Clay, box, curve as cv, ell, limb
    c = Clay((-1.5, -1.25, -1.45), (1.5, .55, 1.5), .036)
    c.add(ell((0, .1, .06), (.72, .6, .78)))
    c.add(ell((0, -.42, -.14), (.36, .42, .3)), k=.14)
    c.add(limb([(0, -.25, .46, .17), (0, -.6, .24, .15), (0, -.84, .08, .13)]), k=.1)
    c.add(ell((.16, -.74, -.13), (.18, .2, .16)), k=.05, both=True)
    c.add(ell((0, -.6, -.46), (.2, .2, .13)), k=.07)
    c.cut(ell((0, -.78, -.315), (.25, .34, .05)), k=.03)
    c.add(ell((0, -.93, .07), (.15, .07, .08)), k=.03)
    c.cut(ell((.07, -.99, .05), (.035, .05, .03)), k=.01, both=True)
    c.add(cv([(.05, -.5, .5, .08), (.26, -.52, .47, .11), (.46, -.36, .3, .07)]), k=.06, both=True)
    c.cut(ell((.25, -.53, .27), (.13, .13, .085), (0, 12, 0)), k=.04, both=True)
    c.add(ell((.25, -.46, .27), (.095, .1, .08)), k=.0, both=True)
    c.add(ell((.4, -.3, -.04), (.2, .24, .22)), k=.12, both=True)
    c.add(ell((.52, -.02, .66), (.17, .12, .19), (0, 30, 0)), k=.05, both=True)
    c.cut(ell((.53, -.13, .68), (.09, .08, .11), (0, 30, 0)), k=.03, both=True)
    for ring, n, r0, r1, y0, y1, w, o in ((2, 15, .6, 1.3, .1, .36, .2, .5), (1, 14, .56, 1.12, -.12, .16, .19, 0), (0, 13, .52, .9, -.3, -.06, .16, .5)):   # 갈기 세 겹: 얼굴에서 뒤로 빗어 넘긴 S 꼴 갈래
        for i in range(n):
            a = TAU * (i + o) / n
            q = r1 * (1 + .07 * math.sin(i * 2.7 + ring))
            sw = (.3 + .08 * math.sin(i * 1.3)) * (1 if math.sin(a) >= 0 else -1)
            pts = []
            for t, f in ((0, .75), (.35, 1), (.7, .8), (1, .16)):
                e, rr = a + sw * (t * t - .25 * math.sin(t * TAU)), r0 + (q - r0) * t
                pts.append((rr * math.sin(e), y0 + (y1 - y0) * t - .13 * math.sin(PI * t), rr * math.cos(e) * 1.04, w * f))
            c.add(cv(pts, 5), k=.03)
    c.keep(box((0, -.4, 0), (2, .82, 2)))
    return c


def lion(g, m, M, tris=5200):
    """사자 머리(앞 = -y, 지름 약 2.6, 뒤는 납작 y = .42)"""
    clay(g, m, M, "lion%d" % tris, _lion, tris)


def _paw():
    from sculpt_lib import Clay, box, curve as cv, ell, limb
    c = Clay((-.75, -1.1, 0), (.75, .85, 2.35), .032)
    c.add(ell((0, -.1, .22), (.46, .52, .3)))
    c.add(cv([(0, .1, .3, .34), (0, .26, .8, .3), (0, .18, 1.3, .36), (0, .02, 1.9, .5), (0, 0, 2.5, .56)]), k=.18)
    for x, y in ((-.36, -.5), (-.13, -.62), (.13, -.62), (.36, -.5)):
        c.add(cv([(x * .7, -.1, .4, .14), (x, y + .12, .34, .15), (x * 1.04, y - .06, .16, .14)]), k=.05)
        c.add(limb([(x * 1.05, y - .14, .2, .06), (x * 1.08, y - .27, .07, .025)]), k=.015)
    for x in (-.245, 0, .245):
        c.cut(limb([(x, -.75, .1, .03), (x * .9, -.45, .46, .02)]), k=.04)
    for i in range(5):                                                                    # 다리 털 갈래
        x = -.3 + .15 * i
        c.add(cv([(x * 1.2, -.36 + abs(x) * .4, 1.75, .09), (x * 1.1, -.24 + abs(x) * .3, 1.35, .08), (x, -.1 + abs(x) * .3, 1.0, .02)]), k=.04)
    c.keep(box((0, 0, 1.15), (1, 2, 1.15)))
    return c


def paw(g, m, M, tris=2600):
    """사자 다리(발톱 달린 발, 앞 = -y, 높이 2.3, 폭 1.1)"""
    clay(g, m, M, "paw%d" % tris, _paw, tris)


def _eagle():
    from sculpt_lib import Clay, curve as cv, ell, limb
    c = Clay((-2.35, -.75, -.25), (2.35, .75, 2.75), .04)
    c.add(ell((0, 0, .95), (.42, .4, .68)))
    c.add(cv([(0, .02, 1.3, .32), (.0, -.05, 1.65, .24), (.03, -.12, 1.9, .24)]), k=.12)
    c.add(ell((.05, -.2, 1.96), (.22, .28, .2)), k=.05)
    c.add(cv([(.06, -.42, 1.98, .12), (.07, -.6, 1.94, .08), (.07, -.66, 1.82, .025)]), k=.03)
    c.cut(ell((.2, -.32, 2.02), (.05, .07, .045)), k=.02)
    c.cut(ell((-.12, -.32, 2.02), (.05, .07, .045)), k=.02)
    for j in range(5):                                                                    # 가슴 깃
        for i in range(5):
            a = (i - 2 + .5 * (j % 2)) * .42
            z = 1.45 - j * .22
            c.add(ell((.4 * math.sin(a), -.38 * math.cos(a) * (1 - .05 * j), z), (.1, .05, .15)), k=.012)
    for s in (-1, 1):                                                                     # 다리와 발
        c.add(cv([(s * .2, -.05, .5, .19), (s * .23, -.12, .24, .13), (s * .23, -.14, .06, .1)]), k=.05)
        for x in (-.12, 0, .12):
            c.add(limb([(s * .23 + x * .5, -.2, .04, .07), (s * .23 + x * 1.3, -.42, -.04, .04)]), k=.02)
    for x in (-.28, -.14, 0, .14, .28):                                                    # 꽁지
        c.add(limb([(x * .6, .12, .5, .1), (x * 1.5, .2, -.12, .07)], flat=(0, 1, 0, 1.8)), k=.02)
    wing = [(.3, 1.5), (.8, 2.05), (1.35, 2.3), (1.75, 2.45)]                              # 어깨 → 날개 끝
    c.add(cv([(x, .08, z, .17 - .03 * i) for i, (x, z) in enumerate(wing)]), k=.06, both=True)
    for i in range(11):                                                                   # 긴 깃 열한 장(끝으로 갈수록 바깥으로)
        t = i / 10
        x, z = .38 + 1.42 * t, 1.55 + .9 * t ** .7
        a = -.15 + 1.0 * t
        ln = 1.15 + .25 * math.sin(t * PI) - .2 * t
        c.add(limb([(x, .1, z, .1), (x + ln * .6 * math.sin(a), .13, z - ln * .6 * math.cos(a), .11), (x + ln * math.sin(a), .1, z - ln * math.cos(a), .035)], flat=(0, 1, 0, 2.2)), k=.012, both=True)
    for i in range(9):                                                                    # 덮깃
        t = i / 8
        x, z = .4 + 1.25 * t, 1.58 + .82 * t ** .7
        a = -.1 + .8 * t
        c.add(limb([(x, -.02, z, .1), (x + .5 * math.sin(a), 0, z - .5 * math.cos(a), .06)], flat=(0, 1, 0, 1.6)), k=.012, both=True)
    return c


def eagle(g, m, M, tris=7000):
    """날개 편 독수리(앞 = -y, 발밑 z 0, 키 2.5, 편 폭 4.4)"""
    clay(g, m, M, "eagle%d" % tris, _eagle, tris)


def pillow(g, m, M, w, d, h, dent=.4, piping=None, tassel=None, button=True, t=.05):
    """방석: 배가 부르고 앉은 자리가 눌렸다. 모서리로 모이는 주름 · 테두리 줄 · 귀마다 술 · 단추"""
    def half(s):
        def f(u, v):
            a, b = u * 2 - 1, v * 2 - 1
            e = max(0, 1 - abs(a) ** 3.4) ** .5 * max(0, 1 - abs(b) ** 3.4) ** .5
            pull = 1 - .07 * (1 - a * a) * abs(b) - .0
            pull2 = 1 - .07 * (1 - b * b) * abs(a)
            z = h / 2 * e
            if s > 0:
                z -= dent * h * math.exp(-((a / .52) ** 2 + (b / .5) ** 2))
                z += .035 * h * math.sin(9 * math.atan2(b + .01, a)) * (a * a + b * b) * e
                if button:
                    z -= .22 * h * math.exp(-(a * a + b * b) / .006)
            else:
                z = -z * .55
            return Vector((a * w / 2 * pull2, b * d / 2 * pull, z))
        return f
    nu, nv = 18, 16
    up, dn = half(1), half(-1)
    vs = [up(i / nu, j / nv) for i in range(nu + 1) for j in range(nv + 1)]
    at = {(i, j): i * (nv + 1) + j for i in range(nu + 1) for j in range(nv + 1)}
    low = {}
    for (i, j), k in at.items():
        if 0 < i < nu and 0 < j < nv:
            low[i, j] = len(vs)
            vs.append(dn(i / nu, j / nv))
        else:
            low[i, j] = k
    fs = []
    for i in range(nu):
        for j in range(nv):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            for t in (q[:3], [q[0], q[2], q[3]]) if (i < nu / 2) == (j < nv / 2) else (q[1:], [q[0], q[1], q[3]]):   # 귀에서 안쪽으로 갈라야 위아래 면이 안 겹친다
                fs += [tuple(at[p] for p in t), tuple(low[p] for p in t[::-1])]
    raw(g, m, M, vs, fs)
    edge = [up(i / nu, 0) for i in range(nu + 1)] + [up(1, j / nv) for j in range(1, nv + 1)] + [up(1 - i / nu, 1) for i in range(1, nu + 1)] + [up(0, 1 - j / nv) for j in range(1, nv)]
    if piping:
        n = len(edge)
        for i in range(0, n, 2):
            rod(g, piping, M @ edge[i], M @ edge[(i + 2) % n], .035, seg=6)
    if button and piping:
        ball(g, piping, *(M @ (up(.5, .5) + Vector((0, 0, .03)))), .07, .05, 10)
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)) if tassel else ():
        tuft(g, tassel, M @ T(a * w / 2 * .98, b * d / 2 * .98, -.02) @ RZ(math.atan2(b, a)) @ RY(PI * .72), .34)


def tuft(g, m, M, ln, k=7):
    """술: 매듭 하나 + 갈라진 실 k 가닥(z 로 뻗는다)"""
    ball(g, m, *(M @ Vector((0, 0, ln * .1))), ln * .17, seg=8)
    turn(g, m, M @ T(0, 0, ln * .2), [(ln * .08, 0), (ln * .11, ln * .05), (ln * .08, ln * .1)], 8)
    for i in range(k):
        a = TAU * i / k
        tube(g, m, M, [(0, 0, ln * .25), (ln * .13 * math.cos(a), ln * .13 * math.sin(a), ln * .55), (ln * (.17 + .04 * (i % 2)) * math.cos(a), ln * .17 * math.sin(a), ln)], ln * .05, ln * .03, 5)


# ---------------------------------------------------------------- 방패·깃발·불
def clipeus(g, rim, face, M, r, seg=32, boss="lion", spokes=True):
    """둥근 방패(앞 = z): 말린 테 · 못 · 물결 살 · 가운데 꼭지"""
    turn(g, face, M, [(r * .97, -.02 * r), (r * .97, .05 * r), (r * .8, .13 * r), (r * .5, .21 * r), (r * .2, .24 * r)], seg)
    turn(g, rim, M, [(r * .9, -.03 * r), (r * 1.0, -.02 * r), (r * 1.03, .05 * r), (r * .98, .12 * r), (r * .9, .13 * r), (r * .85, .1 * r), (r * .85, 0)], seg)
    torus(g, rim, M @ T(0, 0, .17 * r), r * .62, r * .03, seg, 6)
    for i in range(16):
        a = TAU * (i + .5) / 16
        ball(g, rim, *(M @ Vector((r * .94 * math.cos(a), r * .94 * math.sin(a), .13 * r))), r * .035, seg=8)
    if spokes:
        for i in range(12):                                                              # 번개 살
            a = TAU * i / 12
            tube(g, rim, M @ RZ(a), [(r * .3, 0, .23 * r), (r * .4, .035 * r, .22 * r), (r * .5, -.035 * r, .21 * r), (r * .6, 0, .185 * r)], r * .025, r * .012, 5)
    if boss == "lion":
        lion(g, rim, M @ T(0, 0, r * .3) @ RX(-PI / 2) @ S(r * .24), 2400)
    else:
        turn(g, rim, M @ T(0, 0, .2 * r), [(r * .27, 0), (r * .28, .05 * r), (r * .22, .08 * r), (r * .19, .16 * r), (r * .1, .23 * r), (r * .02, .25 * r)], 20)


def scutum(g, face, rim, M, w=2.0, h=3.0, bow=.36):
    """휜 네모 방패(가운데 원점, 앞 = z): 가죽 겉 + 쇠 테 + 꼭지 + 날개 무늬"""
    z = lambda x: bow * (1 - (2 * x / w) ** 2)
    sheet(g, face, lambda u, v: M @ Vector(((u - .5) * w, (v - .5) * h, z((u - .5) * w))), 14, 2, .1)
    for s in (-1, 1):
        tube(g, rim, M, [((i / 14 - .5) * w, s * h / 2, z((i / 14 - .5) * w)) for i in range(15)], .07, seg=8)
        tube(g, rim, M, [(s * w / 2, -h / 2, 0), (s * w / 2, 0, 0), (s * w / 2, h / 2, 0)], .07, seg=8)
        for q in (-1, 1):
            ball(g, rim, *(M @ Vector((s * w / 2, q * h / 2, 0))), .1, seg=8)
    turn(g, rim, M @ T(0, 0, bow), [(.42, -.02), (.44, .04), (.34, .07), (.3, .17), (.18, .28), (.03, .31)], 20)
    for s in (-1, 1):
        for i in range(4):                                                               # 날개 깃 넷
            a = s * (.35 + .27 * i)
            p = Vector((.3 * math.sin(a) + s * .06, .42, 0))
            for q in (1, -1):
                leaf(g, rim, M @ T(p.x, q * p.y, z(p.x) + .05) @ RZ(q * (PI / 2 - a)) @ RY(.1 * (1 if abs(a) > .6 else 0)), .82 - .08 * i, .2, .02, .02, 4)
        rod(g, rim, M @ Vector((0, s * .45, bow + .04)), M @ Vector((0, s * h * .47, bow + .04)), .05, seg=8)


def gladius(g, M, s=1.0, blade="Iron", hilt="Bronze", grip="Wood"):
    """글라디우스(칼끝 = +z, 원점 = 코등이). 길이 약 3.4"""
    w = .17 * s
    pts = [(0, 1.0), (.5, .9), (1.0, .82), (1.6, .95), (1.95, 1.0)]
    rings = [[(-w * k, 0, z * s), (0, -.045 * s, z * s), (w * k, 0, z * s), (0, .045 * s, z * s)] for z, k in pts]
    loft(g, blade, M, rings + [[(0, 0, 2.5 * s)]])
    turn(g, hilt, M @ S(1, .62, 1), [(.2 * s, -.16 * s), (.33 * s, -.12 * s), (.34 * s, -.03 * s), (.24 * s, .02 * s)], 16)
    turn(g, grip, M, [(k * s, -z * s) for z, k in ((.74, .09), (.7, .11), (.63, .08), (.56, .11), (.49, .08), (.42, .11), (.35, .08), (.28, .11), (.2, .09), (.14, .1))], 12)
    p = M @ Vector((0, 0, -.88 * s))
    ball(g, hilt, *p, .19 * s, seg=12)
    ball(g, hilt, *(M @ Vector((0, 0, -1.08 * s))), .06 * s, seg=8)


def cloth(g, m, M, w, h, sagx=.1, fold=.1, n=3, nu=18, nv=10, t=.05, tear=.3, seed=0, belly=0.0):
    """늘어진 천: 위 (가로 x) 에서 아래(-y)로. tear = 아랫단이 찢겨 들쭉날쭉한 정도(칸마다 길이가 다르다)"""
    rnd = random.Random(seed)
    cut = [1 - tear * rnd.random() * (1 if rnd.random() > .3 else .3) for _ in range(nu + 1)]

    def f(u, v):
        i = u * nu
        k = cut[int(i + 1e-6)]
        x = (u - .5) * w
        return M @ Vector((x * (1 - .06 * v) + .04 * math.sin(v * 5 + seed), -v * h * k - sagx * (1 - (2 * u - 1) ** 2) * (1 - v), fold * (.35 + .65 * v) * math.sin(u * n * TAU + seed + 1.3 * v) + belly * math.sin(v * PI)))
    sheet(g, m, f, nu, nv, t)


def fringe(g, m, M, w, n, ln=.25, r=.03):
    for i in range(n):
        x = (i + .5) / n * w - w / 2
        tube(g, m, M, [(x, 0, 0), (x + .02 * math.sin(i * 2), -ln * .55, .02), (x + .05 * math.sin(i), -ln * (1 - .15 * (i % 3) / 2), 0)], r, r * .7, 5)


def coals(g, x, y, z, r, n=11, hot="Lava", cold="Soot", s=1.0):
    """둥근 그릇의 숯: 각진 덩이를 두 겹으로. 셋에 하나는 달아올랐다"""
    lathe(g, cold, x, y, z - .12, [(r * .98, 0), (r * .98, .1), (r * .6, .2)], 20)
    for i in range(n):
        a, q = i * 2.4, r * .84 * math.sqrt((i + .4) / n)
        k = r * (.2 + .05 * (i % 3)) * s
        m = hot if hot and i % 3 == 0 else cold
        lump(g, m, T(x + q * math.cos(a), y + q * math.sin(a), z + r * .16 * (1 - q / r) + k * .35) @ RZ(a * 1.7) @ RX(.5 * math.sin(i * 3)), k * 1.15, k, k * .8, i)


def lump(g, m, M, a, b, c, seed=0, n=14):
    """깨진 돌·숯 덩이: 공을 찌그려 볼록 껍질로"""
    rnd = random.Random(seed * 31 + 7)
    bm = bmesh.new()
    for i in range(n):
        z = 1 - 2 * (i + .5) / n
        q = math.sqrt(1 - z * z)
        k = rnd.uniform(.78, 1.12)
        bm.verts.new((q * math.cos(i * 2.4) * a * k, q * math.sin(i * 2.4) * b * k, z * c * k))
    r = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=list({v for v in r["geom_interior"] + r["geom_unused"] if isinstance(v, bmesh.types.BMVert)}), context="VERTS")
    bm.verts.index_update()
    raw(g, m, M, [v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
    bm.free()


def flame(g, x, y, z, h, r, n=5, m="Lava"):
    """불꽃: 휘어 오르는 혀 여러 갈래(가운데가 가장 높다)"""
    for i in range(n):
        a = i * 2.4
        q = 0 if i == 0 else r * .5
        k = h * (1 if i == 0 else .45 + .13 * (i % 3))
        w = r * (.5 if i == 0 else .3)
        sw = .22 * k * math.sin(i * 1.9 + .6)
        rings = []
        for t, f in ((0, .55), (.16, .95), (.34, 1), (.55, .72), (.76, .36)):
            cx = x + q * math.cos(a) * (1 - .3 * t) + sw * math.sin(t * 4.2)
            cy = y + q * math.sin(a) * (1 - .3 * t) + sw * .6 * math.sin(t * 3.4 + 1)
            rings.append([(cx + w * f * math.cos(TAU * j / 9 + t), cy + w * f * math.sin(TAU * j / 9 + t), z + k * t) for j in range(9)])
        loft(g, m, Matrix(), rings + [[(x + q * math.cos(a) * .7 + sw * math.sin(4.2), y + q * math.sin(a) * .7 + sw * .6 * math.sin(4.4), z + k)]])


# ---------------------------------------------------------------- 기둥
def fluted(g, m, x, y, z0, z1, r0, r1, fl=20, broken=0.0, M=None, dent=.09, ph=0.0):
    """세로 골이 매끈하게 패인 기둥 토막. broken = 윗단이 부러진 깊이"""
    n = fl * 4
    rings = []
    hs = [0, .03, .5, .97, 1] if not broken else [0, .03, .4, .7, 1]
    for k, h in enumerate(hs):
        r = r0 + (r1 - r0) * h
        e = .97 if h in (0, 1) else 1
        ring = []
        for i in range(n):
            a = TAU * i / n + ph
            q = r * e * (1 - dent * max(0, math.sin(TAU * (i % 4) / 8)) ** .8)
            zz = z0 + (z1 - z0) * h
            if broken and h > .5:
                zz -= broken * (h - .5) * 2 * (.5 + .5 * math.cos(a + 1) + .12 * math.sin(a * 5) + .07 * math.sin(a * 11 + 1))
            ring.append((x + q * math.cos(a), y + q * math.sin(a), zz))
        rings.append(ring)
    if broken:                                                                              # 거친 단면: 안쪽 고리 둘
        for f, dz in ((.7, .1), (.3, -.12)):
            rings.append([(x + (p[0] - x) * f, y + (p[1] - y) * f, p[2] + broken * (dz + .1 * math.sin(i * .9 + f * 9))) for i, p in enumerate(rings[4])])
    loft(g, m, M or Matrix(), rings)


def attic(g, m, x, y, z, r, h=None, plinth=True):
    """아티카식 기둥 밑: 네모 판 · 볼록 · 오목 · 볼록"""
    h = h or r * .9
    if plinth:
        tier(g, m, x, y, z, r * 2.75, r * 2.75, [(0, 0), (.02 * r, .04 * r), (.02 * r, h * .3), (-.03 * r, h * .33)])
    p = [(1.3, .33), (1.36, .4), (1.36, .48), (1.28, .55), (1.12, .58), (1.06, .66), (1.1, .74), (1.18, .77), (1.2, .84), (1.16, .9), (1.06, .93), (1.02, 1)]
    lathe(g, m, x, y, z, [(r * a, h * b) for a, b in p], 32)


def corinth(g, m, x, y, z, r, h, half=None):
    """코린트 주두: 종 모양 몸 + 아칸서스 두 줄(여덟씩) + 귀퉁이 소용돌이 + 오목한 판"""
    lathe(g, m, x, y, z, [(r * .98, 0), (r * 1.08, h * .03), (r * 1.08, h * .07), (r * .96, h * .1), (r * .95, h * .5), (r * 1.1, h * .74), (r * 1.3, h * .84), (r * 1.2, h * .87)], 28)
    for k, (hh, o, w) in enumerate(((.42, 0, .8), (.66, .5, .8))):
        for i in range(8):
            a = TAU * (i + o) / 8
            acanthus(g, m, T(x, y, z + h * .08) @ RZ(a) @ T(0, -r * .95, 0) @ RX(PI / 2 - .06), h * hh, r * w, .55, r * .05, 6, 7)
    for i in range(4):
        a = TAU * i / 4 + PI / 4
        M = T(x, y, z) @ RZ(a)
        for s in (-1, 1):                                                                 # 소용돌이 한 쌍이 귀에서 만난다
            tube(g, m, M, curve([(r * .96, s * r * .4, h * .5), (r * 1.15, s * r * .2, h * .72), (r * 1.42, s * r * .07, h * .82), (r * 1.52, s * r * .07, h * .74), (r * 1.44, s * r * .07, h * .68), (r * 1.38, s * r * .07, h * .74)], 5), r * .07, r * .05, 6)
        ball(g, m, *(T(x, y, z) @ RZ(a - PI / 4) @ Vector((r * 1.36, 0, h * .92))), r * .16, seg=10)
    rings = []
    for o, hh in ((1.2, .85), (1.26, .89), (1.26, .94), (1.34, .96), (1.34, 1)):
        ring = []
        for i in range(4):
            for q in range(8):
                u = -1 + 2 * q / 8
                a = TAU * i / 4
                e = r * o * (1 - .13 * (1 - u * u))
                lim = r * o * .98
                px, py = e, u * lim
                ring.append((x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a), z + h * hh))
        rings.append(ring)
    loft(g, m, Matrix(), rings)
