# -*- coding: utf-8 -*-
"""
kalodor_street.py — 칼로도르(지열지대) 길·광장 구조물 틀. (2026-12-23)

사용자: "전체적인 구조물, 가구 등에 디테일이 상당히 부족한 편이야. 블렌더 써서 작업해줘."
단위 스터드(캐릭터 키 5), 원점 = 바닥 가운데, 앞 = -y. 블렌더 (x, y, z) = 로블록스 (-x, z, y).
STREET[이름] = 짓는 함수(g). 이름 앞에 S_ 를 붙여 P.kit("S_이름") 으로 놓는다. 부딪히는 상자는 tools/geo_props.py 의 HIT 표.
양식(2026-12-23 새 판): 둥근 것은 둥글게(16각 이상, 이웃 면 35도 안쪽은 매끈하게), 이음새·쇠장식·깨진 모서리·재 쌓인 윗면. 사람·짐승 모양은 넣지 않는다. 등불(LampPt)은 넣지 않는다(빛은 geo_props 가 단다).
돌리는 법: blender -b -P models/kalodor_street.py [-- 이름 …]  → 미리보기(STREET_OUT) + 이름이 없으면 KalodorStreet.fbx · .json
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
import kalodor_relics as C  # noqa: E402
import kalodor_wares as W  # noqa: E402
from kalodor_furn import ball, bx, check, finish, lathe, nail, points  # noqa: E402
from kalodor_relics import RX, RY, RZ, S as SC, T as AT  # noqa: E402

PI = math.pi
R.PALETTE.update({"Flame": "#A83A0C", "FlameCore": "#CE6822", "Coal": "#822408", "Rust": "#6E4430"})   # 빛깔은 tools/kalodor_kit.py UNDER_SKIN 과 같은 이름


# ---------------------------------------------------------------- 도형
def hexa(g, m, lo, hi):
    """아래 네 점 + 위 네 점(같은 차례)"""
    g[m].add_mesh([*lo, *hi], [(3, 2, 1, 0), (4, 5, 6, 7), *((i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4))])


def fr(g, m, x, y, z, w, d, h, w2=None, d2=None, dx=0.0, dy=0.0, rz=0.0, rx=0.0, ry=0.0):
    """밑면 w×d, 윗면 w2×d2(어긋남 dx, dy)인 각진 덩이. (x, y, z) = 밑면 가운데"""
    w2, d2 = w * .82 if w2 is None else w2, d * .82 if d2 is None else d2
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rx, 4, "X")
    q = ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))
    hexa(g, m, [M @ Vector((a * w, b * d, 0)) for a, b in q], [M @ Vector((a * w2 + dx, b * d2 + dy, h)) for a, b in q])


def ash(g, x, y, z, w, d, h=.22, rz=0.0):
    """윗면에 쌓인 재: 낮고 비뚠 더미"""
    fr(g, "Sand", x, y, z - .05, w, d, h + .05, w * .72, d * .6, w * .05, -d * .06, rz)


def bar(g, m, a, b, w, t=None):
    R.seg_box(g[m], a, b, w, t or w)


# ---------------------------------------------------------------- 가까이서 보는 도형(2026-12-23 새 판): 껍질·널·깨진 돌·돋을새김
def mark(g, m):
    """지금 있는 점들(뒤에 보탠 것만 chip 이 자르게)"""
    return set(g[m].bm.verts)


def chip(g, m, old, cuts):
    """old(mark) 뒤에 보탠 덩이의 모서리를 판으로 잘라 이 빠진 자국을 낸다. 구멍이 나거나 너무 많이 날아가는 판은 건너뛴다. cuts = [(자리, 바깥 방향)…]"""
    src = g[m].bm
    vs = [v for v in src.verts if v not in old]
    bm = bmesh.new()
    new = {v: bm.verts.new(v.co) for v in vs}
    for f in {f for v in vs for f in v.link_faces}:
        bm.faces.new([new[v] for v in f.verts])
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    full = abs(bm.calc_volume())
    for co, no in cuts:
        t = bm.copy()
        bmesh.ops.bisect_plane(t, geom=[*t.verts, *t.edges, *t.faces], dist=1e-5, plane_co=co, plane_no=Vector(no).normalized(), clear_outer=True)
        op = [e for e in t.edges if len(e.link_faces) == 1]
        if op:
            bmesh.ops.triangle_fill(t, edges=op, use_beauty=True, use_dissolve=False)
            bmesh.ops.remove_doubles(t, verts=t.verts, dist=1e-4)
            bmesh.ops.dissolve_degenerate(t, dist=1e-4, edges=t.edges)
        bmesh.ops.recalc_face_normals(t, faces=t.faces)
        if op and t.faces and all(len(e.link_faces) == 2 for e in t.edges) and abs(t.calc_volume()) > full * .3:
            bm, t = t, bm
        t.free()
    bmesh.ops.delete(src, geom=vs, context="VERTS")
    bmesh.ops.triangulate(bm, faces=bm.faces)
    left = set(bm.faces)
    while left:                                                                              # 떨어져 나온 조각마다: 부스러기는 버리고 뒤집힌 것은 바로
        todo, isle = [left.pop()], []
        while todo:
            f = todo.pop()
            isle.append(f)
            for e in f.edges:
                for q in e.link_faces:
                    if q in left:
                        left.remove(q)
                        todo.append(q)
        o = isle[0].verts[0].co
        vol = sum((f.verts[0].co - o).dot((f.verts[1].co - o).cross(f.verts[2].co - o)) for f in isle) / 6
        if abs(vol) < 2e-3:
            continue
        ix = {v: i for i, v in enumerate({v for f in isle for v in f.verts})}
        C.raw(g, m, Matrix(), [v.co.copy() for v in ix], [[ix[v] for v in (f.verts if vol > 0 else reversed(f.verts))] for f in isle])
    bm.free()


def tier(g, m, x, y, z, w, d, prof, chips=(), rz=0.0):
    """네모 쇠시리 돌. prof = [(내민 만큼, 높이)…], chips = [(±1, ±1, 높이, 크기)…] 이 빠진 귀"""
    old = mark(g, m) if chips else None
    C.tier(g, m, x, y, z, w, d, prof, (), rz)
    if chips:
        M, top, out = AT(x, y, z) @ RZ(rz), max(o for o, _ in prof), []
        for a, b, h, s in chips:
            no = M.to_3x3() @ Vector((a or .001, b or .001, .55 if h > prof[-1][1] * .5 else -.55)).normalized()
            out.append((M @ Vector((a * (w / 2 + top), b * (d / 2 + top), h)) - no * s, no))
        chip(g, m, old, out)


def flame(g, x, y, z, h, r, n=5, *_):
    """불꽃: 밑이 부풀고 끝이 가늘게 휘어 오르는 혀 n 갈래. 밑은 밝은 심(FlameCore), 위는 주황(Flame)"""
    for i in range(n):
        a, k = i * 2.4, h * (1 if i == 0 else .42 + .14 * (i % 3))
        q, w = (0 if i == 0 else r * .52), r * (.52 if i == 0 else .3)
        b = a + 1.2
        P = C.curve([(q * math.cos(a), q * math.sin(a), 0), (q * 1.12 * math.cos(a) + .1 * k * math.cos(b), q * 1.12 * math.sin(a) + .1 * k * math.sin(b), k * .3),
                     (q * .9 * math.cos(a) - .1 * k * math.cos(b), q * .9 * math.sin(a) - .1 * k * math.sin(b), k * .62), (q * .8 * math.cos(a) + .06 * k * math.cos(b), q * .8 * math.sin(a) + .06 * k * math.sin(b), k)], 3)
        rings = []
        for j, p in enumerate(P):
            t = j / (len(P) - 1)
            f = max(.02, (math.sin(PI * min(1, t * .82 + .2)) ** 1.15))
            tw = a + t * 1.6
            rings.append([(x + p.x + w * f * (math.cos(o) * math.cos(tw) - .6 * math.sin(o) * math.sin(tw)), y + p.y + w * f * (math.cos(o) * math.sin(tw) + .6 * math.sin(o) * math.cos(tw)), z + p.z) for o in (2 * PI * s / 10 for s in range(10))])
        k = len(rings) * 2 // 5
        seam = [(p[0], p[1], p[2] + (.05 if j % 2 else -.05) * (P[-1].z - P[0].z)) for j, p in enumerate(rings[k])]        # 두 빛의 경계는 들쭉날쭉
        C.loft(g, "FlameCore", Matrix(), rings[:k] + [seam])
        C.loft(g, "Flame", Matrix(), [seam] + rings[k + 1:])


def mould(g, m, x0, x1, y, z, d, prof, ends=(1, 1), cuts=(), M=None):
    """길게 뻗은 쇠시리 돌(x0..x1). 옆모습 prof = [(내민 만큼, 높이)…]. ends = 양 끝도 내미나(이어지는 돌은 0). cuts = [(끝 ±1, 앞뒤 ±1, 높이, 크기)…]"""
    M = M or Matrix()
    n0 = mark(g, m)
    C.loft(g, m, M, [[Vector((x, y + b * (d / 2 + o), z + h)) for x, b in ((x0 - o * ends[0], -1), (x1 + o * ends[1], -1), (x1 + o * ends[1], 1), (x0 - o * ends[0], 1))] for o, h in prof])
    if cuts:
        top, out = max(o for o, _ in prof), []
        for a, b, h, s in cuts:
            no = Vector((a, b * .9, .8 if h > prof[-1][1] * .5 else -.8)).normalized()
            p = Vector(((x1 + top * ends[1]) if a > 0 else (x0 - top * ends[0]), y + b * (d / 2 + top), z + h))
            out.append((M @ (p - no * s), M.to_3x3() @ no))
        chip(g, m, n0, out)


def ash(g, x, y, z, w, d, h=.22, rz=0.0):
    """쌓인 재: 가장자리가 비뚤고 위가 둥근 낮은 더미"""
    s = x * 1.7 + y * 2.3 + w
    M = AT(x, y, z - .05) @ RZ(rz)
    rings = []
    for q, up in ((1, 0), (.93, .42), (.72, .8), (.36, 1)):
        ring = []
        for i in range(14):
            a = 2 * PI * i / 14
            e = q * (.92 + .1 * math.sin(a * 3 + s) + .06 * math.sin(a * 5 + 2 * s))
            c, t = math.cos(a), math.sin(a)
            k = (abs(c) ** 3 + abs(t) ** 3) ** (-1 / 3)
            ring.append((c * k * e * w / 2 + .04 * w * up, t * k * e * d / 2 - .04 * d * up, (h + .05) * up * (.9 + .12 * math.sin(a * 2 + s))))
        rings.append(ring)
    C.loft(g, "Sand", M, rings)


def limb(g, m, pts, rs, seg=12, ridge=.04, seed=0.0, n=4, twist=.25, jag=0.0, cut=None):
    """껍질 있는 통나무·가지·줄기: 점을 부드럽게 잇고 결(ridge)이 감아 오른다. jag = 끝이 갈라진 길이, cut = 톱질한 끝 면의 재질"""
    P = C.curve(pts, n)
    N = len(P)
    up, rings = None, []
    for i, p in enumerate(P):
        d = (P[min(i + 1, N - 1)] - P[max(i - 1, 0)]).normalized()
        up = d.orthogonal().normalized() if up is None else (up - d * up.dot(d)).normalized()
        v, t = d.cross(up), i / n
        k = min(int(t), len(rs) - 2)
        r = rs[k] + (rs[k + 1] - rs[k]) * (t - k)
        ring = []
        for j in range(seg):
            a = 2 * PI * j / seg
            w = math.sin(3 * a + seed + twist * i) * .6 + math.sin(5 * a - seed * 2 + twist * i * 1.6) * .5 + .5 * math.sin(i * 1.3 + seed + a)
            q = p + (up * math.cos(a) + v * math.sin(a)) * r * (1 + ridge * w)
            if jag and i == N - 1:
                q += d * jag * (.5 + .5 * math.sin(4 * a + seed)) * (1 if j % 2 else .35)
            ring.append(q)
        rings.append(ring)
    if jag:                                                                                  # 부러진 면은 속이 패였다
        d = (P[-1] - P[-2]).normalized()
        rings.append([P[-1] + (q - P[-1]) * .45 - d * jag * .1 for q in rings[-1]])
    C.loft(g, m, Matrix(), rings)
    if cut:
        for a, b, r in ((P[0], P[1], rs[0]), (P[-1], P[-2], rs[-1])):
            sawn(g, cut, a, (a - b).normalized(), r * .9)


def sawn(g, m, p, d, r):
    """톱질한 나무 끝: 나이테 돌기와 마른 금"""
    M = AT(*p) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    W.turn(g, m, M @ AT(0, 0, -.06), [(r, 0), (r, .085), (r * .74, .095), (r * .7, .075), (r * .44, .1), (r * .4, .08), (r * .14, .105)], 14)
    for a, k in ((.7, .8), (2.9, .55)):
        c, s = math.cos(a) * r, math.sin(a) * r
        R.seg_box(g["WoodDark"], M @ Vector((c * .1, s * .1, .045)), M @ Vector((c * k, s * k, .045)), .035, .02)


def dirm(a, b, up=(0, 0, 1)):
    """a→b 가 x 축인 자리(가운데가 원점, z 는 되도록 위)"""
    a, b, up = Vector(a), Vector(b), Vector(up)
    x = (b - a).normalized()
    if abs(x.dot(up)) > .98:
        up = Vector((0, 1, 0))
    y = up.cross(x).normalized()
    z = x.cross(y)
    M = Matrix((x, y, z)).transposed().to_4x4()
    M.translation = (a + b) / 2
    return M


def board(g, m, M, ln, w, t, seed=0, grain=2):
    """널 한 장(길이 x, 폭 y, 두께 z): 물결치는 옆면, 둥근 모서리, 닳은 끝, 결 금. M = 가운데"""
    rnd = random.Random(seed * 97 + int(ln * 31) + int(w * 57))
    b = min(w, t) * .22
    rings = []
    for u, k in ((-1, .9), (-.985, 1), (-.45, 1), (.1, 1), (.55, 1), (.985, 1), (1, .9)):
        o0, o1 = (rnd.uniform(-.035, .02) * w for _ in range(2))
        y0, y1, z0, z1 = (-w / 2 - o0) * k, (w / 2 + o1) * k, -t / 2 * k, t / 2 * k
        x = u * ln / 2 + (rnd.uniform(-.03, .03) if abs(u) == 1 else 0)
        rings.append([(x, y0 + b, z0), (x, y1 - b, z0), (x, y1, z0 + b), (x, y1, z1 - b), (x, y1 - b, z1), (x, y0 + b, z1), (x, y0, z1 - b), (x, y0, z0 + b)])
    C.loft(g, m, M, rings)
    for i in range(grain):                                                                   # 결을 따라 벌어진 금
        l = ln * rnd.uniform(.16, .4)
        x, y = rnd.uniform(-.5, .5) * (ln - l) * .95, rnd.uniform(-.3, .3) * w
        q = w * rnd.uniform(.025, .05)
        for s in (-1, 1):
            C.raw(g, "WoodDark", M, [(x - l / 2, y, s * (t / 2 - .01)), (x, y - q / 2, s * (t / 2 - .01)), (x + l / 2, y + .02 * w, s * (t / 2 - .01)), (x, y + q / 2, s * (t / 2 - .01)),
                                     (x - l / 2 + .03, y, s * (t / 2 + .006)), (x, y - q / 3, s * (t / 2 + .006)), (x + l / 2 - .03, y + .02 * w, s * (t / 2 + .006)), (x, y + q / 3, s * (t / 2 + .006))],
                  [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])


def plank(g, m, a, b, w, t, seed=0, up=(0, 0, 1), grain=1):
    """a→b 를 잇는 널·각재"""
    board(g, m, dirm(a, b, up), (Vector(b) - Vector(a)).length, w, t, seed, grain)


def frag(g, m, M, w, d, h, seed=0, cuts=5, deep=.3):
    """부서진 다듬돌(M = 밑면 가운데): 네모 덩이의 귀와 모서리가 떨어져 나갔다"""
    rnd = random.Random(seed * 53 + int(w * 91) + int(h * 37))
    n0 = mark(g, m)
    C.loft(g, m, M, [[Vector((a * w / 2 * k, b * d / 2 * k, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, k in ((0, .97), (h * .05, 1), (h * .95, 1), (h, .97))])
    N, out = M.to_3x3(), []
    for i in range(cuts):
        s = Vector((rnd.choice((-1, 1)), rnd.choice((-1, 1)), rnd.choice((-1, 1, 1))))
        p = Vector((s.x * w / 2, s.y * d / 2, h if s.z > 0 else 0))
        no = Vector((s.x * rnd.uniform(.2, 1), s.y * rnd.uniform(.2, 1), s.z * rnd.uniform(.3, 1))).normalized()
        q = p - no * min(w, d, h) * rnd.uniform(.35, 1) * deep
        out.append((M @ q, N @ no))
    chip(g, m, n0, out)


def ribbon(g, m, M, pts, ws, h, seg=6):
    """면 위 돋을새김 띠(불꽃 혀·소용돌이). pts = [(x, y)…], ws = 마디마다 반 폭, h = 솟은 높이. M 의 z 가 앞"""
    P = C.curve([(*p, 0) for p in pts], 4)
    rings = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        nrm, t = Vector((-d.y, d.x, 0)), i / 4
        k = min(int(t), len(ws) - 2)
        w = max(.004, ws[k] + (ws[k + 1] - ws[k]) * (t - k))
        up = h * min(1, .35 + w / max(ws))
        rings.append([p + nrm * w * math.cos(2 * PI * j / seg) + Vector((0, 0, up * math.sin(2 * PI * j / seg) if j <= seg / 2 else -.04)) for j in range(seg)])
    C.loft(g, m, M, rings)


def blaze(g, m, M, s, h=.12):
    """칼로도르 표: 화로 위 다섯 갈래 불꽃(높이 2s, 밑 가운데가 원점)"""
    for pts, ws in ((((0, 0), (.2, .5), (-.14, 1.05), (.1, 1.6), (.02, 2.0)), (.2, .34, .27, .13, .01)), (((-.2, .02), (-.5, .42), (-.34, .84), (-.6, 1.36)), (.14, .2, .14, .01)), (((.22, .02), (.52, .36), (.42, .8), (.66, 1.2)), (.14, .2, .13, .01)),
                    (((-.36, .0), (-.78, .24), (-.76, .56), (-.98, .82)), (.1, .13, .09, .01)), (((.36, .0), (.8, .2), (.8, .5), (1.0, .72)), (.1, .12, .08, .01))):
        ribbon(g, m, M @ AT(0, .28 * s, 0), [(a * s, b * s * .86) for a, b in pts], [q * s for q in ws], h)
    ribbon(g, m, M, [(-.86 * s, .3 * s), (-.6 * s, .08 * s), (0, 0), (.6 * s, .08 * s), (.86 * s, .3 * s)], [.04 * s, .09 * s, .13 * s, .09 * s, .04 * s], h * 1.1)


def rosette(g, m, M, r, n=8, mid=None):
    """꽃 장식(앞 = z): 두 겹 꽃잎 + 꽃술"""
    for k, (o, q) in enumerate(((0, 1), (.5, .62))):
        for i in range(n):
            C.leaf(g, m, M @ RZ(2 * PI * (i + o) / n) @ AT(r * .12, 0, .02 + .05 * k * r) @ RY(-.12 - .25 * k), r * q * .9, r * q * .5, r * .04, .06, 4)
    W.turn(g, mid or m, M, [(r * .24, 0), (r * .25, r * .16), (r * .16, r * .26), (r * .03, r * .3)], 14)


def lash(g, p, d, r, n=4, t=.06, m="Straw"):
    """통나무에 감은 밧줄 n 바퀴 + 매듭 끝. d = 통나무 방향"""
    M = AT(*p) @ Vector(d).to_track_quat("Z", "Y").to_matrix().to_4x4()
    for i in range(n):
        W.torus(g, m, M @ AT(0, 0, (i - (n - 1) / 2) * t * 1.8) @ RX(.05 * (i % 3 - 1)), r + t * .5, t, 16, 6)
    C.tube(g, m, M, C.curve([(r + t, 0, 0), (r + t * 2.5, .1, -.1), (r + t * 2, .22, -.42), (r + t * 3.4, .26, -.62)], 4), t * .9, t * .7, 6)


def chain(g, m, a, b, drop=.6, link=.34, t=.055):
    """늘어진 사슬: 고리가 번갈아 눕고 선다"""
    L0 = (Vector(b) - Vector(a)).length
    n = max(3, round((L0 + drop * 1.4) / (link * 1.25)))
    pts = W.sag(a, b, drop, n)
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        M = dirm(p, q) @ RX(PI / 2 * (i % 2) + .3) @ SC((q - p).length * .66 / .5, 1, 1)
        W.torus(g, m, M, link * .5, t, 12, 5)


def fire_bowl(g, x, y, z, r, h, hot="Coal", ribs=18, tongues=5, fire=1.0, m="Bronze"):
    """불 담긴 청동 그릇: 굽 · 골 진 배 · 구슬 두른 전 · 숯 · 불꽃. z = 굽 밑, h = 전까지 높이, r = 전 반지름"""
    pr = [(.27, 0), (.36, .05), (.36, .1), (.24, .17), (.22, .26), (.34, .34), (.62, .5), (.84, .7), (.95, .88), (1.0, .9), (1.02, .96), (.98, 1), (.88, .99), (.8, .84), (.6, .74)]
    lathe(g, m, x, y, z, [(r * a, h * b) for a, b in pr], 32)
    for i in range(ribs):                                                                    # 배의 골(물방울 꼴 돌기)
        a = 2 * PI * i / ribs
        c, s = math.cos(a), math.sin(a)
        limb(g, m, [(x + r * q * c, y + r * q * s, z + h * u) for q, u in ((.36, .36), (.6, .49), (.82, .69), (.91, .8))], [r * .025, r * .05, r * .06, r * .02], 5, 0, n=2)
    for i in range(28):
        a = 2 * PI * i / 28
        ball(g, m, x + r * 1.0 * math.cos(a), y + r * 1.0 * math.sin(a), z + h * .94, r * .055, seg=6)
    C.coals(g, x, y, z + h * .9, r * .82, 13, hot)
    if fire:
        flame(g, x, y, z + h * .92, r * 1.25 * fire, r * .62, tongues, hot)


def scroll_leg(g, m, a, pts, r, leaf=.5):
    """소용돌이로 끝나는 다리(각 a 방향의 세로 면). pts = [(반지름, 높이)…] 끝에서 말린다"""
    c, s = math.cos(a), math.sin(a)
    C.tube(g, m, Matrix(), C.curve([(c * u, s * u, v) for u, v in pts], 3), r, r * .72, 8)
    if leaf:
        k = len(pts) // 2
        C.acanthus(g, m, AT(c * pts[k][0], s * pts[k][0], pts[k][1] - leaf * .3) @ RZ(a + PI / 2) @ AT(0, -r * .9, 0) @ RX(PI / 2), leaf, leaf * .62, .4, r * .22, 6, 6)


def shrub(g, x, y, z, h, seed=0, dry=.35, bloom=None):
    """화단 떨기: 갈라진 줄기마다 잎이 어긋나게, 꽃대 또는 씨방. dry = 마른 잎의 몫"""
    rnd = random.Random(seed)
    for i in range(7):
        a = 2.4 * i + seed
        q = h * (.72 + .3 * rnd.random())
        lean = h * (.12 + .4 * rnd.random())
        c, s = math.cos(a), math.sin(a)
        P = C.curve([(x + .1 * c, y + .1 * s, z - .12), (x + lean * .3 * c, y + lean * .3 * s, z + q * .4), (x + lean * .66 * c - .1 * s, y + lean * .66 * s + .1 * c, z + q * .75), (x + lean * c, y + lean * s, z + q)], 4)
        C.tube(g, "Wood", Matrix(), P, .055 * (h / 2.6) ** .5, .02, 6)
        for k in range(3, len(P)):
            for e in (0, 1):
                b = a + (k * 1.3 + e * 2.7)
                ln = h * .15 * (1.15 - .4 * k / len(P)) * rnd.uniform(.8, 1.2)
                m = ("Straw" if rnd.random() < dry else "Herb" if (k + i) % 3 else "Garden")
                C.leaf(g, m, AT(*P[k]) @ RZ(b) @ RY(-.5 + .5 * rnd.random()), ln, ln * .46, .012, .2, 4)
        if bloom and i % 2 == 0:
            p = P[-1]
            for k in range(6):
                C.leaf(g, bloom, AT(p.x, p.y, p.z + .02) @ RZ(PI / 3 * k) @ RY(-.55), h * .085, h * .06, .014, .25, 4)
            ball(g, "FabricGold", p.x, p.y, p.z + .05, h * .026, seg=8)
        elif i % 2:
            p = P[-1]
            W.turn(g, "Straw", AT(p.x, p.y, p.z - .03), [(.02, 0), (h * .03, h * .02), (h * .036, h * .06), (h * .012, h * .09)], 8)


def loft(g, m, rings, sink=0.0):
    """고리(점 목록)를 아래부터 잇는다. 양 끝은 가운데 점으로 막는다. sink = 위 끝 가운데를 아래로 꺼뜨림(부러진 단면)"""
    n = len(rings[0])
    vs = [v for r in rings for v in r]
    mid = [sum((Vector(v) for v in r), Vector()) / n for r in (rings[0], rings[-1])]
    vs += [mid[0], mid[1] - Vector((0, 0, sink))]
    fs = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(rings) - 1) for k in range(n)]
    q = (len(rings) - 1) * n
    fs += [((k + 1) % n, k, len(vs) - 2) for k in range(n)] + [(q + k, q + (k + 1) % n, len(vs) - 1) for k in range(n)]
    g[m].add_mesh(vs, fs)


WOB = (1, .84, 1.12, .9, 1.05, .8, 1.08)


def chunk(g, m, a, b, r0, r1, n=5, tw=0.0, jag=0.0):
    """나무 토막 하나: a→b 로 가는 울퉁한 n각 기둥. jag = 끝이 갈라져 삐죽한 길이"""
    a, b = Vector(a), Vector(b)
    z = (b - a).normalized()
    x = z.cross(Vector((.31, .9, .2))).normalized()
    y = z.cross(x)

    def ring(p, r, up=0.0):
        return [p + (x * math.cos(tw + 2 * PI * k / n) + y * math.sin(tw + 2 * PI * k / n)) * r * WOB[(k + int(tw * 3)) % 7] + z * up * (1 if k % 2 else .25) for k in range(n)]
    vs = ring(a, r0) + ring(b, r1, jag) + [a, b - z * jag * .4]
    fs = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    fs += [((k + 1) % n, k, 2 * n) for k in range(n)] + [(n + k, n + (k + 1) % n, 2 * n + 1) for k in range(n)]
    g[m].add_mesh(vs, fs)


def pil(g, m, ax, at, a, z, w, h, t, c=.1):
    """벽면에 붙은 다듬돌 하나(모서리가 접힌 12면). ax = 벽이 보는 쪽 '-y' '+y' '-x' '+x', at = 벽면 자리, a = 가운데"""
    s = -1 if ax[0] == "-" else 1
    f = (lambda u, o, v: (u, at + s * o, v)) if ax[1] == "y" else (lambda u, o, v: (at + s * o, u, v))
    q = ((-1, 0), (1, 0), (1, 1), (-1, 1))
    hexa(g, m, [f(a + i * w / 2, -.12, z + j * h) for i, j in q], [f(a + i * (w / 2 - c), t, z + (h - c if j else c)) for i, j in q])


def face(g, mats, ax, at, a0, a1, z0, z1, ch=1.6, bw=2.6, t=.22, k0=0, ok=None, c=.1, gap=19):
    """다듬돌 벽면. ok(a, z, w, h) 가 거짓이면 그 돌은 없다(아치 구멍·무너진 윗단). gap = 몇째마다 돌이 빠져 속이 보이나"""
    n = max(1, round((z1 - z0) / ch))
    ch = (z1 - z0) / n
    for i in range(n):
        k = max(1, round((a1 - a0) / bw))
        w = (a1 - a0) / k
        cut = [a0, *(a0 + w * (j + .5) for j in range(k)), a1] if i % 2 else [a0 + w * j for j in range(k + 1)]
        for j, (p, q) in enumerate(zip(cut, cut[1:])):
            v = i * 7 + j * 5 + k0
            if v % gap == 3 or (ok and not ok((p + q) / 2, z0 + i * ch, q - p, ch)):
                continue
            pil(g, mats[v % len(mats)], ax, at, (p + q) / 2, z0 + i * ch + .03, q - p - .07, ch - .06, t * (.7 + .15 * (v % 4)), c)


def star(x, y, z, r, fl, dent=.86, turn=0.0):
    """홈 판 기둥의 단면: 봉우리와 골이 번갈아"""
    return [(x + r * (dent if k % 2 else 1) * math.cos(PI * k / fl + turn), y + r * (dent if k % 2 else 1) * math.sin(PI * k / fl + turn), z) for k in range(2 * fl)]


def shaft(g, m, x, y, z, h, r0, r1, fl=20, drums=4, broken=False):
    """세로 골 기둥 몸: 토막(북)마다 이음새가 패이고 조금씩 돌아가 있다. broken = 윗단이 비스듬히 부러짐"""
    for i in range(drums):
        a, b = z + h * i / drums, z + h * (i + 1) / drums
        ra, rb = r0 + (r1 - r0) * i / drums, r0 + (r1 - r0) * (i + 1) / drums
        t = .05 * ((i * 3) % 4 - 1.5) if i else 0
        ox, oy = x + (.02 * (i % 3 - 1)) * r0, y + (.02 * ((i * 2) % 3 - 1)) * r0
        n0 = mark(g, m)
        top = broken and i == drums - 1
        C.fluted(g, m, ox, oy, a, b, ra, rb, fl, h / drums * .55 if top else 0, ph=t)
        if not top:                                                                          # 이음매에서 떨어져 나간 골 모서리
            cut = []
            for k, (aa, s) in enumerate(((1.3 + i * 2.1, .22), (4.1 + i * 1.7, .13))):
                no = Vector((math.cos(aa), math.sin(aa), 1.1 if (i + k) % 2 else -1.1)).normalized()
                zz, rr = (b, rb) if (i + k) % 2 else (a, ra)
                cut.append((Vector((ox + rr * math.cos(aa), oy + rr * math.sin(aa), zz)) - no * s * r0, no))
            chip(g, m, n0, cut)
    for i in range(1, drums):                                                                # 이음매 속 어두운 틈
        lathe(g, "MarbleDark", x, y, z + h * i / drums - .05, [(r1 * .93, 0), (r1 * .93, .1)], 24)


def voussoir(g, mats, cx, z, r, t, y0, y1, n, key=None):
    """쐐기돌 아치. 가운데 돌(key)은 크게 나온다"""
    for i in range(n):
        a0, a1 = PI * i / n + .012, PI * (i + 1) / n - .012
        k = i == n // 2
        ro, o = r + t * (1.3 if k else 1 + .1 * (i % 2)), .3 if k else .1 * (i % 2)
        q = [(cx + rr * math.cos(a), z + rr * math.sin(a)) for rr, a in ((r, a0), (ro, a0), (ro, a1), (r, a1))]
        m = key if (key and k) else mats[i % len(mats)]
        hexa(g, m, [(u, y0 - o, v) for u, v in q], [(u, y1 + o, v) for u, v in q])


def spandrel(g, m, cx, z, r, top, y0, y1, n=8):
    """아치 위 속채움(볼록 조각들)"""
    for i in range(n):
        xs = [cx - r + 2 * r * k / n for k in (i, i + 1)]
        zs = [z + math.sqrt(max(0, r * r - (x - cx) ** 2)) for x in xs]
        q = [(xs[0], zs[0]), (xs[1], zs[1]), (xs[1], top), (xs[0], top)]
        hexa(g, m, [(u, y0, v) for u, v in q], [(u, y1, v) for u, v in q])


def rubble(g, rows):
    """떨어진 돌: (재질, x, y, 폭, 깊이, 높이, 돌림[, 기울기])"""
    for i, (m, x, y, w, d, h, rz, *t) in enumerate(rows):
        t = t[0] if t else .1
        frag(g, m, AT(x, y, -.12) @ RZ(rz) @ RX(t) @ RY(-t * .6), w, d, h + .06, i + int(w * 9), 9, .8)
        if w > 1.6:
            ash(g, x, y, h * .9, w * .5, d * .45, .14, rz + .3)
        for k in range(2):                                                                   # 곁에 떨어진 부스러기
            a = i * 1.9 + k * 2.6
            C.lump(g, m, AT(x + w * .75 * math.cos(a), y + d * .8 * math.sin(a), .04), .16 * w ** .5, .12 * w ** .5, .1 * w ** .5, i * 3 + k, 10)


# ---------------------------------------------------------------- 등
def lamp(g):
    """길가 청동 화로 등: 두 단 돌받침 · 말린 다리 셋 · 골 진 돌기둥 · 아칸서스 목 · 불 그릇. 높이 8.9"""
    tier(g, "Basalt", 0, 0, -.6, 3.06, 3.06, [(0, 0), (.1, .06), (.1, .92), (.03, 1.04), (.03, 1.12), (-.03, 1.2)], [(1, -1, 1.2, .24), (-1, 1, 1.2, .14), (-1, -1, .7, .1)])
    tier(g, "BasaltLight", 0, 0, .58, 2.2, 2.2, C.foot(.2, .46), [(-1, -1, .1, .12)])
    C.attic(g, "BasaltLight", 0, 0, .98, .58, .52, False)
    C.fluted(g, "BasaltLight", 0, 0, 1.45, 5.05, .58, .5, 14)
    for k in range(3):                                                                       # 말려 선 다리 셋
        a = 2 * PI * k / 3 - PI / 2
        scroll_leg(g, "Bronze", a, [(.5, 2.42), (.86, 2.3), (1.12, 1.92), (1.0, 1.52), (.92, 1.26), (1.12, 1.1), (1.26, 1.22), (1.2, 1.36), (1.1, 1.3)], .13, .62)
    for z, r in ((2.28, .7), (4.72, .62)):                                                   # 목띠: 구슬 줄을 물린 고리
        lathe(g, "Bronze", 0, 0, z, [(r * .84, 0), (r * 1.02, .05), (r * 1.06, .1), (r * .92, .14), (r * .92, .26), (r * 1.06, .3), (r * 1.02, .36), (r * .84, .4)], 28)
        for i in range(18):
            ball(g, "Bronze", r * .98 * math.cos(2 * PI * i / 18), r * .98 * math.sin(2 * PI * i / 18), z + .2, .065, seg=6)
    lathe(g, "Bronze", 0, 0, 5.05, [(.5, 0), (.5, .2), (.6, .5)], 24)
    for i in range(8):
        a = 2 * PI * i / 8
        C.acanthus(g, "Bronze", RZ(a) @ AT(0, -.47, 4.98) @ RX(PI / 2 - .12), .82, .44, .5, .035, 6, 5)
    fire_bowl(g, 0, 0, 5.42, 1.82, 1.78)
    for i in range(4):                                                                       # 소용돌이 까치발 · 전의 불꽃 꼭지
        a = PI / 2 * i + PI / 4
        scroll_leg(g, "Bronze", a, [(.55, 5.0), (.95, 5.16), (1.3, 5.6), (1.44, 6.1), (1.6, 6.3), (1.74, 6.16), (1.64, 6.02)], .075, 0)
        for b, q in ((0, .62), (.5, .44), (-.5, .44)):
            C.leaf(g, "Bronze", RZ(a) @ AT(1.8, 0, 7.14) @ RX(PI / 2) @ RZ(PI / 2) @ RX(b) @ RY(-.1), q, .2, .03, .1, 5)
    ash(g, -1.0, -1.05, .6, .9, .7, .14, .3)
    ash(g, .3, 1.2, .6, 1.3, .5, .12, .1)


def lamp_wall(g):
    """벽등: 돌 판 · 청동 방패판 · 소용돌이 까치발 · 불 그릇(등 = y 0)"""
    tier(g, "BasaltLight", 0, -.13, -1.62, 1.26, .26, [(0, 0), (.05, .06), (.05, 2.9), (0, 2.98)], [(1, -1, 2.9, .12)])
    C.frame(g, "Bronze", C.front(0, -.28, -.12), .86, 2.4, .09, .07)
    blaze(g, "Bronze", C.front(0, -.27, .2), .36, .08)
    rosette(g, "Bronze", C.front(0, -.28, -.9), .3)
    for s in (-1, 1):                                                                        # 까치발: 아래에서 말려 올라 그릇을 받친다
        C.tube(g, "Bronze", Matrix(), C.curve([(s * .12, -.3, -1.2), (s * .12, -.7, -1.1), (s * .12, -1.2, -.66), (s * .12, -1.56, -.24)], 6), .08, .07, 10)
    W.torus(g, "Bronze", AT(0, -.66, -.6) @ RY(PI / 2), .3, .06, 20, 8)
    C.tube(g, "Bronze", Matrix(), C.curve([(0, -.34, .5), (0, -.7, .62), (0, -1.0, .44), (0, -.94, .24), (0, -.8, .3)], 5), .055, .04, 8)
    fire_bowl(g, 0, -1.6, -.34, .84, .9, ribs=14, tongues=4, fire=.9)


# ---------------------------------------------------------------- 기둥
def col_base(g, r=1.3):
    """주춧돌 두 단 + 아티카식 밑. 돌려주는 값 = 기둥 몸이 시작하는 높이"""
    tier(g, "MarbleDark", 0, 0, -.8, 3.9, 3.9, [(0, 0), (.1, .1), (.1, 1.28), (.02, 1.4), (-.02, 1.5)], [(1, -1, 1.5, .3), (-1, -1, 1.5, .14), (-1, 1, .6, .2)])
    tier(g, "MarbleDark", .03, -.02, .68, 3.4, 3.4, [(0, 0), (.04, .05), (.04, .27), (-.02, .34)], [(-1, 1, .34, .2)], .02)
    C.attic(g, "Marble", 0, 0, 1.0, r, .74, False)
    for x, y, w, d, rz in ((-1.5, -1.5, .9, .7, .4), (1.62, .6, .5, 1.6, .1), (-.3, 1.75, 1.6, .4, .05)):
        ash(g, x, y, .69, w, d, .14, rz)
    return 1.72


def col_cap(g, z, r=1.12, leaves=True):
    """코린트 기둥머리: 구슬띠 · 아칸서스 두 줄 · 귀 소용돌이 · 오목한 판. 높이 1.95"""
    lathe(g, "Marble", 0, 0, z - .06, [(r * .95, 0), (r * 1.04, .05), (r * 1.06, .1), (r * .97, .16)], 32)
    C.corinth(g, "Marble", 0, 0, z, r * .98, 1.95)


def column_full(g):
    """온전한 홈 기둥. 높이 17.4(town h=15)"""
    z = col_base(g)
    shaft(g, "Marble", 0, 0, z, 15.45 - z, 1.3, 1.1)
    col_cap(g, 15.45)


def broken(g, h, drums):
    z = col_base(g)
    shaft(g, "Marble", 0, 0, z, h - z, 1.3, 1.3 - .012 * h, drums=drums, broken=True)
    ash(g, .5, .35, h - (h - z) / drums * .5, .7, .6, .14, .4)


def drum_piece(g, x, y, ln, rz, r=1.25, m="Marble"):
    """누운 기둥 토막: 세로 골 몸 + 우툴두툴 부러진 면 + 가운데 쇠촉 구멍"""
    M = AT(x, y, r * .86) @ RZ(rz) @ RY(PI / 2) @ RZ(.3)
    e = ln / 2
    n0 = mark(g, m)
    C.fluted(g, m, 0, 0, -e, e, r, r * .97, 20, r * .5, M)
    no = (M.to_3x3() @ Vector((.7, -.4, -.8))).normalized()
    chip(g, m, n0, [(M @ Vector((.7 * r, -.4 * r, -e)) - no * .1, no)])
    W.turn(g, "MarbleDark", M @ AT(0, 0, -e - .02), [(r * .2, 0), (r * .2, .06), (r * .1, .07)], 12)
    c, s = math.cos(rz), math.sin(rz)
    ash(g, x - c * ln * .08, y - s * ln * .08, r * 1.8, ln * .55, r * .6, .16, rz)
    for k in range(3):
        a = rz + .5 * (k - 1)
        C.lump(g, m, AT(x + math.cos(a) * (e + .4 + .2 * k), y + math.sin(a) * (e + .3), .1), .3 - .05 * k, .22, .16, k + int(ln * 7), 12)


def column_mid(g):
    """부러진 기둥(높이 11) + 발치의 토막"""
    broken(g, 11, 3)
    drum_piece(g, -3.9, 1.8, 4.6, -.66)
    rubble(g, (("MarbleDark", -1.4, -2.9, 1.3, 1.0, .7, .5), ("Marble", 2.9, .9, .9, .8, .5, 1.1)))


def column_high(g):
    """높이 부러진 기둥(14.6) + 토막"""
    broken(g, 14.6, 4)
    drum_piece(g, -4.6, 2.4, 4.4, -.66)
    rubble(g, (("MarbleDark", 1.2, -3, 1.5, 1.1, .8, .3), ("Marble", -2.6, -2.4, .8, .8, .5, .9)))


def column_stub(g):
    """밑동만 남은 기둥(6.4)"""
    broken(g, 6.4, 2)
    rubble(g, (("Marble", 2.7, -1.4, 1.5, 1.2, .9, .4), ("MarbleDark", 1.6, -2.8, .9, .7, .5, 1.2), ("Brick", -2.7, 1.4, .8, .5, .4, .2)))


def beam_piece(g, x0, x1, ends):
    """들보 한 도막: 세 띠 · 구슬 줄 · 이빨돌 · 겹쇠시리 갓. ends = (왼쪽 성한가, 오른쪽 성한가)"""
    ln, cx = x1 - x0, (x0 + x1) / 2
    prof = [(0, 0), (0, .36), (.05, .38), (.05, .74), (.1, .76), (.16, .84), (.1, .92), (-.02, .94), (-.02, 1.44), (.16, 1.46), (.24, 1.54), (.4, 1.58), (.42, 1.6), (.42, 1.72), (.47, 1.76), (.52, 1.84), (.52, 1.92), (.4, 1.94)]
    n = max(2, round(ln / 4.4))                                                              # 돌 n 장을 이었다
    for i in range(n):
        p, q = x0 + ln * i / n, x0 + ln * (i + 1) / n
        lo, hi = i == 0, i == n - 1
        n0 = mark(g, "Marble")
        cut = [(1, -1, 1.94, (.1, .3, .16, .24)[i % 4]), (-1, 1, 1.94, (.26, .12, .2, .1)[i % 4]), (-1, -1, 0, (.16, .08, .2, .1)[i % 4])]
        mould(g, "Marble", p + .02, q - .02, 0, 0, 2.9, prof, (int(lo and ends[0]), int(hi and ends[1])), cut)
        for good, at, x, s in ((ends[0], lo, x0, -1), (ends[1], hi, x1, 1)):
            if at and not good:                                                              # 부러진 끝: 세 갈래로 깨진 면
                chip(g, "Marble", n0, [(Vector((x - s * .5, 0, 1.0)), Vector((s, .35, .5))), (Vector((x - s * .6, 0, .8)), Vector((s, -.5, -.25))), (Vector((x - s * 1.1, 1.2, 1.2)), Vector((s, .9, .3)))])
    a, b = x0 + (.1 if ends[0] else .9), x1 - (.1 if ends[1] else 1.1)
    n = round((b - a) / .56)
    for i in range(n):
        if (i * 5) % 17 == 4:                                                                # 떨어진 이빨
            continue
        for s in (-1, 1):
            tier(g, "Marble", a + (b - a) * (i + .5) / n, s * 1.5, 1.08, .33, .32, [(0, 0), (.02, .02), (.02, .4)])
    for s in (-1, 1):
        C.bead(g, "Marble", (a, s * 1.62, .84), (b, s * 1.62, .84), .07, round((b - a) / .24))
    ash(g, cx - ln * .16, .3, 1.92, ln * .5, 2.4, .24, .02)
    ash(g, cx + ln * .3, -.4, 1.92, ln * .24, 1.8, .18, -.1)
    if not all(ends):
        for k in range(3):
            C.lump(g, "MarbleDark", AT(x1 - .5 - .3 * k, .7 - .6 * k, 1.96), .3, .24, .16, k, 12)


def column_beam(g):
    """기둥 둘(가운데 거리 14)을 잇는 들보. 길이 17.6, 높이 1.9"""
    beam_piece(g, -8.8, 8.8, (True, True))
    for x in (-7, 7):                                                                          # 기둥 위 쇠 꺾쇠
        for s in (-1, 1):
            bx(g, "Iron", x + .1, s * 1.64, .3, 1.3, .12, .2, 0)


def beam_half(g):
    """한쪽 기둥에만 남은 들보: 기둥은 원점, 부러진 끝은 +x"""
    beam_piece(g, -1.9, 4.3, (True, False))


def drum(g):
    """기둥 토막 하나(누움)"""
    drum_piece(g, 0, 0, 3.4, .1, 1.3)


def column_fallen(g):
    """쓰러져 토막난 기둥: 토막 셋이 한 줄로, 뒤집힌 코린트 머리"""
    drum_piece(g, -3.4, .1, 3.6, -.06, 1.35)
    drum_piece(g, .5, .3, 3.3, .12, 1.3)
    drum_piece(g, 4.5, 1.2, 3.4, .42, 1.25)
    L.transformed(g, AT(8.0, .9, .72) @ RZ(.5) @ RY(.62) @ AT(0, 0, -.25), lambda t: C.corinth(t, "Marble", 0, 0, 0, 1.12, 2.0))
    rubble(g, (("MarbleDark", -1.6, -1.8, 1.3, .9, .6, .3), ("Marble", 2.6, -1.4, 1.0, .8, .5, 1), ("Marble", 2.4, 2.4, .8, .5, .4, .4), ("MarbleDark", 6.2, -1.2, 1.2, 1, .6, .7)))


# ---------------------------------------------------------------- 난간
def rail_post(g):
    """난간 기둥(높이 5.1): 쇠시리 밑돌 · 네 면 틀 판과 청동 불꽃 · 겹쇠시리 갓"""
    tier(g, "MarbleDark", 0, 0, -1, 2.1, 2.1, [(.24, 0), (.27, .06), (.27, 1.3), (.24, 1.4), (.2, 1.5), (.08, 1.6), (.04, 1.7), (0, 1.8)], [(1, -1, .9, .2), (-1, -1, 1.4, .14)])
    tier(g, "MarbleDark", 0, 0, .78, 2.06, 2.06, [(0, 0), (0, 3.3)], [(-1, 1, 2.2, .1)])
    for k in range(4):
        M = RZ(PI / 2 * k) @ C.front(0, -1.03, 2.42)
        C.frame(g, "Marble", M, 1.36, 2.5, .14, .1)
        blaze(g, "Bronze", M @ AT(0, -.62, .0), .52, .11)
        C.bead(g, "Marble", (M @ Vector((-.6, .98, .04))), (M @ Vector((.6, .98, .04))), .06, 9)
    tier(g, "Marble", 0, 0, 4.02, 2.1, 2.1, C.cap(.46, .74), [(1, -1, .7, .3), (-1, 1, .7, .16)])
    tier(g, "Marble", 0, 0, 4.74, 2.5, 2.5, [(0, 0), (-.08, .05), (-.3, .14), (-.62, .24), (-1.0, .3), (-1.1, .34)])
    ash(g, -.75, .75, 4.76, 1.1, .9, .16, .3)


def rail_post_broken(g):
    """부러진 난간 기둥(2.8): 비스듬히 갈라진 몸, 반만 남은 틀"""
    tier(g, "MarbleDark", 0, 0, -1, 2.1, 2.1, [(.24, 0), (.27, .06), (.27, 1.3), (.24, 1.4), (.2, 1.5), (.08, 1.6), (.04, 1.7), (0, 1.8)], [(1, -1, .9, .3), (-1, -1, 1.4, .14), (-1, 1, 1.4, .3)])
    n0 = mark(g, "MarbleDark")
    tier(g, "MarbleDark", 0, 0, .78, 2.06, 2.06, [(0, 0), (0, .8), (0, 1.6), (0, 2.4)])
    chip(g, "MarbleDark", n0, [(Vector((0, 0, 2.3)), Vector((.7, .1, 1))), (Vector((-.4, 0, 2.7)), Vector((-.5, -.4, 1))), (Vector((.5, -.5, 1.7)), Vector((.6, -.9, .8))), (Vector((0, .6, 2.1)), Vector((.1, .9, .9)))])
    n0 = mark(g, "Marble")
    C.frame(g, "Marble", C.front(-.2, -1.03, 1.7), .9, 1.0, .13, .1)
    chip(g, "Marble", n0, [(Vector((0, 0, 2.0)), Vector((.5, 0, 1)))])
    for i, (x, y, z, s) in enumerate(((.5, .2, 1.8, .34), (.1, .5, 2.0, .26), (.7, -.3, 1.55, .2))):
        C.lump(g, "MarbleDark", AT(x, y, z), s, s * .8, s * .6, i, 12)
    ash(g, .3, .1, 1.92, .7, .8, .16)
    rubble(g, (("Marble", 1.7, -1.7, 1.2, .9, .6, .5), ("MarbleDark", -1.5, -1.9, .8, .7, .4, 1.1)))


BALUSTER = [(.3, 0), (.31, .1), (.24, .15), (.17, .24), (.16, .3), (.23, .36), (.33, .54), (.36, .72), (.31, .95), (.2, 1.22), (.15, 1.46), (.21, 1.52), (.21, 1.57), (.15, 1.62), (.16, 1.7), (.27, 1.8), (.3, 1.84), (.3, 1.92)]


def baluster(g, x, z=.8, h=1.92):
    """돌림 난간살. h 가 짧으면 거기서 부러졌다"""
    k = [p for p in BALUSTER if p[1] < h - .08] if h < 1.9 else BALUSTER
    if h < 1.9:
        r = k[-1][0]
        rings = [[(x + q * math.cos(2 * PI * i / 16), q * math.sin(2 * PI * i / 16), z + b) for i in range(16)] for q, b in k]
        rings.append([(x + r * .9 * math.cos(2 * PI * i / 16), r * .9 * math.sin(2 * PI * i / 16), z + h + .12 * math.sin(i * .8 + x) + .05 * math.sin(i * 2.7)) for i in range(16)])
        rings.append([(x + r * .4 * math.cos(2 * PI * i / 16), r * .4 * math.sin(2 * PI * i / 16), z + h - .06 + .05 * math.sin(i * 1.9)) for i in range(16)])
        C.loft(g, "Marble", Matrix(), rings)
    else:
        lathe(g, "Marble", x, 0, z, k, 16)


def rail_span(g, ln):
    n = round(ln / 1.25)
    tier(g, "MarbleDark", 0, 0, -1, ln, 1.6, [(0, 0), (0, 1.36), (-.06, 1.46), (-.1, 1.5)], [(1, -1, 1.5, .12)])
    tier(g, "Marble", 0, 0, .48, ln - .1, 1.2, [(.05, 0), (.05, .16), (0, .22), (-.04, .3), (-.04, .34)])
    for i in range(n):
        x = -ln / 2 + ln * (i + .5) / n
        baluster(g, x, .8, .45 if (i * 7 + n) % 13 == 5 else 1.92)                             # 빠진 살 자리: 밑동만
    k = 2 if ln > 10 else 1
    for i in range(k):                                                                       # 갓돌: 이음새마다 쇠 꺾쇠
        c = -ln / 2 + ln * (i + .5) / k
        tier(g, "MarbleDark", c, .02 * (i * 2 - 1), 2.68, ln / k - .06, 1.5, [(-.04, 0), (0, .06), (0, .22), (.08, .3), (.08, .38)])
        w = ln / k - .1
        mould(g, "Marble", c - w / 2, c + w / 2, 0, 3.05, 1.66, [(0, 0), (.12, .06), (.18, .16), (.18, .34), (.1, .42), (0, .47), (-.1, .5)], (.3, .3), [(1, -1, .5, .26), (-1, 1, .5, .18)] if i % 2 == 0 else [(-1, -1, .5, .12)])
        for s in (-1, 1):
            C.bead(g, "Marble", (c - w / 2 + .1, s * .82, 3.0), (c + w / 2 - .1, s * .82, 3.0), .055, round(w / .3))
    if k == 2:
        for s in (-.5, .5):
            bx(g, "Iron", 0, s, 3.53, .8, .13, .05, .02)
            for q in (-.3, .3):
                nail(g, "Iron", q, s, 3.58, .07)
    ash(g, -ln * .2, .1, 3.55, ln * .34, 1.1, .16, .02)
    ash(g, ln * .27, -.2, 3.55, ln * .18, .8, .13, -.06)


def rail_broken(g):
    """무너진 난간 한 칸(길이 9, 높이 2)"""
    tier(g, "MarbleDark", 0, 0, -1, 9, 1.6, [(0, 0), (0, 1.36), (-.06, 1.46), (-.1, 1.5)], [(1, -1, 1.5, .5), (-1, 1, 1.5, .2)])
    n0 = mark(g, "Marble")
    tier(g, "Marble", -1, 0, .48, 7, 1.2, [(.05, 0), (.05, .16), (0, .22), (-.04, .3), (-.04, .34)])
    chip(g, "Marble", n0, [(Vector((2.2, 0, .7)), Vector((1, .4, .5))), (Vector((2.1, -.4, .7)), Vector((.8, -.7, .2)))])
    for x, h in ((-3.9, 1.92), (-2.65, 1.92), (-1.4, .9), (-.15, .3), (1.1, .55)):
        baluster(g, x, .8, h)
    prof = [(0, 0), (.12, .06), (.18, .16), (.18, .34), (.1, .42), (0, .47), (-.1, .5)]

    def cope(t, ln, cut):
        n = mark(t, "Marble")
        tier(t, "Marble", 0, 0, 0, ln, 1.66, prof)
        chip(t, "Marble", n, cut)
    L.transformed(g, AT(-3.1, .05, 2.7) @ RY(.02), cope, 2.7, [(Vector((1.2, 0, .3)), Vector((1, .5, .2))), (Vector((1.1, -.5, .3)), Vector((1, -.6, .6)))])
    L.transformed(g, AT(2.8, -1.7, .02) @ RZ(.3) @ RX(.1), cope, 3.3, [(Vector((-1.5, 0, .3)), Vector((-1, .25, .15))), (Vector((1.5, .8, .4)), Vector((.9, .5, .5)))])
    L.transformed(g, AT(.2, -1.7, .3) @ RZ(1.1) @ RY(PI / 2) @ AT(0, 0, -.9), lambda t: lathe(t, "Marble", 0, 0, 0, BALUSTER, 16))     # 굴러떨어진 살
    rubble(g, (("MarbleDark", .4, 1.6, 1.3, .9, .7, .5), ("Marble", 4, .9, .9, .8, .5, 1.1), ("Marble", -1.6, -1.5, .7, .5, .4, .3)))
    ash(g, 3.0, .1, .5, 2.2, 1.0, .18)


def bridge_rail(g):
    """다리 난간 한 칸(길이 40): 돌 격자(X 살과 고리·꽃 장식)를 세운 판, 다섯 기둥. 옛 다리의 부서진 난간을 덮어씌운다"""
    tier(g, "Travertine", 0, 0, -.2, 39.9, 1.5, [(.04, 0), (.1, .08), (.1, .5), (.02, .6), (-.02, .7)])
    for i, (a, b) in enumerate(((-18.8, -13), (-11, -1), (1, 11), (13, 18.8))):
        ln, c = b - a, (a + b) / 2
        bx(g, "MarbleDark", c, 0, .4, ln, .84, 2.6, .02)
        k = round(ln / 2.9)
        for s in (0, 1):
            M0 = RZ(PI * s) @ C.front(c * (1 if not s else -1), -.42, 1.72)
            C.frame(g, "Travertine", M0, ln - .3, 2.1, .16, .15)
            for j in range(k):
                w = (ln - .6) / k
                M = M0 @ AT(-(ln - .6) / 2 + w * (j + .5), 0, 0)
                for u in (-1, 1):
                    for q in (-1, 1):
                        ribbon(g, "Travertine", M, [(u * w * .47, q * .94), (u * w * .3, q * .6), (u * .4, q * .3)], [.1, .1, .1], .15)
                W.torus(g, "Travertine", M @ AT(0, 0, .02), .5, .12, 24, 8)
                rosette(g, "Bronze", M @ AT(0, 0, .04), .34, 6)
                if j:
                    tier(g, "Travertine", *(M @ Vector((-w / 2, -.98, .02))), .2, .3, [(.02, 0), (.05, .06), (0, .14), (0, 1.8), (.05, 1.88), (.02, 1.96)])
        tier(g, "Travertine", c, 0, 2.94, ln, 1.2, [(-.04, 0), (0, .06), (.12, .14), (.15, .18), (.15, .34), (.06, .42), (-.06, .46)], [(1, -1, .46, .16)] if i % 2 else [(-1, 1, .46, .22)])
        ash(g, c - ln * .1, 0, 3.38, ln * .5, .9, .16, .01)
    for i, x in enumerate((-19.4, -12, 0, 12, 19.4)):
        w = 1.1 if abs(x) > 19 else 1.8
        tier(g, "Travertine", x, 0, -.2, w, 1.9, [(.06, 0), (.08, .06), (.08, .7), (0, .84), (0, 3.6), (.05, 3.7), (.05, 3.8), (0, 3.86), (0, 4.2)], [(1, -1, 1.6, .1)])
        tier(g, "MarbleDark", x, 0, 3.96, w, 1.9, C.cap(.2, .44), [(-1, -1, .4, .12)])
        if abs(x) < 19:
            tier(g, "Travertine", x, 0, 4.38, 1.5, 1.5, [(0, 0), (0, .08), (-.14, .14), (-.3, .3), (-.56, .52), (-.66, .6)] if i != 2 else [(0, 0), (-.1, .1), (-.4, .2), (-.6, .24)])
            for s in (0, 1):
                M = RZ(PI * s) @ C.front(x * (1 if not s else -1), -.95, 2.1)
                C.frame(g, "Travertine", M, 1.3, 2.2, .1, .08)
                blaze(g, "Bronze", M @ AT(0, -.6, 0), .5, .1)


# ---------------------------------------------------------------- 살림
def planter(g, w, d):
    """돌 화단: 틀 판과 불꽃 새긴 몸 · 쇠시리 갓돌(귀 하나는 깨짐) · 흙과 떨기"""
    tier(g, "BasaltLight", 0, 0, -.6, w - .5, d - .5, [(.25, 0), (.25, .82), (.18, .9), (.08, 1.0), (0, 1.04), (0, 1.9)], [(1, -1, .82, .24), (-1, 1, .82, .14)])
    for x in (-1, 1):
        for y in (-1, 1):                                                                    # 귀 기둥
            tier(g, "MarbleDark", x * (w / 2 - .62), y * (d / 2 - .62), -.6, 1.2, 1.2, [(.05, 0), (.05, .98), (0, 1.06), (0, 1.94)])
            for s, q in ((0, 1), (1, 0)):
                M = C.front(x * (w / 2 - .62), -(d / 2 - .02), .88) if (y < 0 and s == 0) else None
                if M:
                    rosette(g, "Bronze", M, .26, 6)
    for s, ln, o in ((0, w, d), (PI, w, d), (PI / 2, d, w), (-PI / 2, d, w)):                 # 네 면의 틀 판
        n = max(1, round((ln - 2.6) / 3.4))
        for i in range(n):
            q = (ln - 2.6) / n
            M = RZ(s) @ C.front(-(ln - 2.6) / 2 + q * (i + .5), -(o / 2 - .26), .88)
            C.frame(g, "MarbleDark", M, q - .16, .84, .09, .08)
            if (i + (o == d)) % 2:
                blaze(g, "Bronze", M @ AT(0, -.3, 0), .3, .07)
            else:
                rosette(g, "MarbleDark", M, .3)
    prof = [(-.1, 0), (0, .05), (.04, .12), (.04, .26), (-.02, .34), (-.1, .38)]
    for s in (0, 1):
        n = round(w / 4)
        for i in range(n):
            a, b = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n
            if s and i == n - 1:
                b -= 1.7                                                                     # 떨어져 나간 귀
            mould(g, "MarbleDark", a + .02, b - .02, (d / 2 - .5) * (1 if s else -1), 1.33 + .015 * (i % 2), 1.0, prof, (0, 0),
                  [(1, 1, .38, .55), (1, -1, .38, .4)] if s and i == n - 1 else [((-1) ** i, -1, .38, .12)])
    for s in (0, 1):
        ln = d - 2.0
        mould(g, "MarbleDark", -ln / 2 + .02, ln / 2 - .02 - (.5 if s == 0 else 0), 0, 0, 1.0, prof, (0, 0), [(1, 1, .38, .14)], M=AT((w / 2 - .5) * (1 if s == 0 else -1), 0, 1.34) @ RZ(PI / 2))
    M = AT(0, 0, 1.24)                                                                       # 흙: 둔덕이 있는 윗면
    n, k = 12, 8
    f = lambda u, v: ((u - .5) * (w - 1.9), (v - .5) * (d - 1.9), .2 + .2 * math.sin(u * 7 + v * 3) * math.sin(v * 6 + 1) + .18 * math.sin(PI * u) * math.sin(PI * v))
    C.loft(g, "Soot", M, [[(-(w - 1.9) / 2, -(d - 1.9) / 2, -.3), ((w - 1.9) / 2, -(d - 1.9) / 2, -.3), ((w - 1.9) / 2, (d - 1.9) / 2, -.3), (-(w - 1.9) / 2, (d - 1.9) / 2, -.3)], [(-(w - 1.9) / 2, -(d - 1.9) / 2, .1), ((w - 1.9) / 2, -(d - 1.9) / 2, .1), ((w - 1.9) / 2, (d - 1.9) / 2, .1), (-(w - 1.9) / 2, (d - 1.9) / 2, .1)]])
    W.sheet(g, "Soot", lambda u, v: M @ Vector(f(u, v)), n, k, .1)
    for i, (x, y, r) in enumerate(((-.12, -.24, .26), (.05, -.3, .18), (.36, .3, .3), (-.38, .26, .2), (.14, .3, .2))):
        C.lump(g, "BasaltLight", AT(x * w, y * d, 1.56), r, r * .8, r * .6, i, 12)
    for i, (x, y, h, m) in enumerate(((-.3, -.1, 2.5, "Fabric"), (-.05, .12, 3.2, None), (.2, -.12, 2.1, "FabricGold"), (.33, .14, 2.6, None))):
        shrub(g, x * w, y * d, 1.5, h, i * 5 + int(w), (.3, .75, .2, .5)[i], m)
    for i in range(11):                                                                      # 낮은 풀 포기
        a = i * 2.4
        x, y = (w / 2 - 1.5) * math.cos(a) * (.55 + .4 * (i % 2)), (d / 2 - 1.4) * math.sin(a)
        for j in range(6):
            C.leaf(g, "Straw" if (i + j) % 3 == 0 else "Garden", AT(x, y, 1.42) @ RZ(a + j * 1.05) @ RY(-1.0 + .12 * (j % 3)), .5 + .12 * (j % 3), .09, .01, .35, 4)
    frag(g, "MarbleDark", AT(w / 2 + .5, d / 2 + .3, -.05) @ RZ(.5) @ RX(.12), 1.6, .95, .4, 3, 5, .5)
    C.lump(g, "MarbleDark", AT(w / 2 - .5, d / 2 + .8, .08), .26, .2, .16, 4)
    ash(g, -w * .2, -d / 2 + .5, 1.7, w * .26, .7, .12)


def bench(g):
    """돌 의자: 쇠시리 앉는 판 둘 · 소용돌이 옆돌 셋. 폭 8.2 높이 2.5"""
    prof = [(-.16, 0), (-.16, .1), (-.1, .16), (0, .24), (.04, .32), (.04, .44), (-.02, .52), (-.1, .55)]
    mould(g, "Marble", -4.08, -.02, 0, 1.76, 2.36, prof, (1, 0), [(-1, -1, .55, .22), (1, -1, .55, .1)])
    mould(g, "Marble", .02, 4.08, 0, 1.73, 2.36, prof, (0, 1), [(1, 1, .55, .3), (-1, 1, .55, .1), (1, -1, 0, .14)])
    for s in (-1, 1):
        C.bead(g, "Marble", (-3.9, s * 1.12, 1.88), (3.9, s * 1.12, 1.88), .06, 30)
    for x in (-3.0, 0, 3.0):                                                                 # 옆돌: 위아래가 소용돌이로 말린 S
        tier(g, "MarbleDark", x, 0, -.4, 1.2, 2.1, [(.06, 0), (.06, .5), (0, .58), (-.08, .66)], [(1, -1, .6, .1)] if x else [])
        rings = [[Vector((x + a, y, z)) for a, y in ((-t, -b), (t, -b), (t, b), (-t, b))] for z, b, t in ((.2, .96, .38), (.42, .74, .36), (.75, .5, .33), (1.05, .48, .33), (1.35, .66, .35), (1.6, .9, .38), (1.8, 1.0, .4))]
        C.loft(g, "MarbleDark", Matrix(), rings)
        for e in (-1, 1):
            M = AT(x + e * .36, 0, 0) @ RZ(PI / 2) @ RX(PI / 2) if e > 0 else AT(x - .36, 0, 0) @ RZ(-PI / 2) @ RX(PI / 2)
            for s in (-1, 1):
                for cy, cz, r, d in ((.7, .5, .3, 1), (.72, 1.5, .26, -1)):
                    C.tube(g, "Marble", M @ AT(s * cy, cz, .02), C.spiral(r, .05, 1.6, 22, PI if s > 0 else 0, -s * d), .06, .035, 6)
                    ball(g, "Marble", *(M @ Vector((s * cy, cz, .05))), .08, seg=8)
                C.tube(g, "Marble", M @ AT(0, 0, .02), C.curve([(s * .4, .5, 0), (s * .3, .8, 0), (s * .3, 1.15, 0), (s * .46, 1.5, 0)], 4), .055, .055, 6)
            rosette(g, "Marble", M @ AT(0, 1.0, 0), .2, 6)
    for y in (-.6, .6):
        bx(g, "Iron", 0, y, 2.26, .8, .12, .05, .02)
        for q in (-.3, .3):
            nail(g, "Iron", q, y, 2.31, .065)
    ash(g, -2.4, .4, 2.29, 2.2, 1.1, .11, .1)
    ash(g, 3.2, -.3, 2.26, 1.1, 1.0, .1, -.2)
    frag(g, "Marble", AT(4.1, -1.5, -.03) @ RZ(.6), .7, .55, .34, 2, 6, .5)


def wheel(g, x, y, r=2.1):
    """살바퀴: 다섯 토막 이은 테 · 쇠테와 못 · 돌려 깎은 살 여덟 · 굴통"""
    M = AT(x, y, r) @ RX(PI / 2)
    W.turn(g, "Wood", M, [(r - .36, -.17), (r - .32, -.21), (r - .1, -.21), (r - .06, -.18), (r - .06, .18), (r - .1, .21), (r - .32, .21), (r - .36, .17), (r - .36, -.17)], 40)
    W.turn(g, "Iron", M, [(r - .08, -.22), (r - .02, -.24), (r, -.18), (r, .18), (r - .02, .24), (r - .08, .22), (r - .08, -.22)], 40)
    for i in range(10):
        a = 2 * PI * i / 10 + .31
        nail(g, "Iron", *(M @ Vector((r * math.cos(a), r * math.sin(a), 0))), .06)
        if i % 2:                                                                            # 테 이음매를 문 쇠 꺾쇠
            for s in (-1, 1):
                bx_ = M @ RZ(a) @ AT(r - .2, 0, s * .2)
                C.loft(g, "Iron", bx_, [[(u, v, h) for u, v in ((-.07, -.2), (.07, -.2), (.07, .2), (-.07, .2))] for h in (-.03, .03)])
    for i in range(8):
        a = PI / 4 * i + .2
        N = M @ RZ(a) @ RY(PI / 2)
        W.turn(g, "WoodLight", N, [(.1, .3), (.12, .5), (.075, .56), (.1, .66), (.085, (r - .3) * .7), (.075, r - .56), (.11, r - .46), (.1, r - .28)], 8)
    W.turn(g, "Wood", M, [(.2, -.44), (.34, -.42), (.36, -.34), (.3, -.28), (.42, -.18), (.44, 0), (.42, .18), (.3, .28), (.36, .34), (.34, .42), (.2, .44)], 20)
    for s in (-1, 1):
        W.turn(g, "Iron", M, [(.37, s * .32 - .05), (.385, s * .32 - .04), (.385, s * .32 + .04), (.37, s * .32 + .05)], 20)
    W.turn(g, "Iron", M, [(.1, -.6), (.15, -.54), (.15, .54), (.1, .6)], 14)
    for s in (-1, 1):
        R.seg_cyl(g["Iron"], M @ Vector((-.22, 0, s * .54)), M @ Vector((.22, 0, s * .54)), .035, .035, 6)


def cart_body(g):
    """짐수레: 끌채는 +x(로블록스 -x) 쪽"""
    for i in range(6):
        board(g, "WoodLight" if i % 2 else "Wood", AT(-.05 * (i % 2), -1.95 + .78 * i, 2.79 + .015 * (i % 3)), 8.2, .75, .2, i, 3)
        for x in (-3.4, -.6, 3.2):
            nail(g, "Iron", x, -1.95 + .78 * i + .1, 2.9 + .015 * (i % 3), .06)
    for x in (-3.4, 1.2, 3.2):
        board(g, "Wood", AT(x, 0, 2.55) @ RZ(PI / 2), 4.4, .36, .26, int(x * 3 + 20), 0)
    for y in (-1.6, 1.6):
        limb(g, "Wood", [(-4.5, y, 2.36), (0, y, 2.4), (4.6, y, 2.42), (7.2, y * .94, 1.8), (9.8, y * .86, 1.1)], [.2, .22, .22, .18, .15], 10, .03, y, cut="WoodLight")
        lash(g, (9.2, y * .88, 1.24), (2.6, -.1 * y, -.7), .16, 5, .045, "Leather")
        for j, (z, x) in enumerate(((3.36, 0), (3.98, .1), (4.58, -.1))):
            board(g, "WoodLight", AT(x, y * 1.45, z) @ RX(PI / 2), 8.1, .52, .14, j + int(y * 3) + 9, 3)
        for x in (-3.7, -1.2, 1.3, 3.8):
            board(g, "Wood", AT(x, y * 1.45 + (.18 if y > 0 else -.18), 3.7) @ RY(PI / 2), 2.7, .3, .2, int(x * 5 + 30), 0)
            for z in (3.36, 3.98, 4.58):
                nail(g, "Iron", x, y * 1.45 + (.29 if y > 0 else -.29), z, .07)
    R.seg_cyl(g["Wood"], (9.4, -1.7, 1.16), (9.4, 1.7, 1.16), .13, .13, 12)
    for z in (3.36, 3.98):
        board(g, "WoodLight", AT(3.96, 0, z) @ RZ(PI / 2) @ RX(PI / 2), 4.5, .54, .14, int(z * 9), 2)
    R.seg_cyl(g["Iron"], (-.6, -3.45, 2.1), (-.6, 3.45, 2.1), .12, .12, 14)
    board(g, "Wood", AT(-.6, 0, 2.1) @ RZ(PI / 2), 4.4, .5, .42, 5, 0)
    for y in (-1.9, 1.9):                                                                    # 굴대를 문 쇠 띠
        W.torus(g, "Iron", AT(-.6, y, 2.1) @ RX(PI / 2) @ SC(1.25, 1.1, 1), .26, .05, 18, 6)
    for y in (-2.9, 2.9):
        wheel(g, -.6, y)
    R.seg_cyl(g["Iron"], (-4.0, -2.0, 2.7), (-4.0, 2.0, 2.7), .06, .06, 10)
    chain(g, "Iron", (-4.05, -1.7, 2.7), (-4.05, 1.7, 2.7), .7, .22, .035)


def cart_full(g):
    """짐 실은 수레: 캐낸 돌덩이와 그 위를 누른 밧줄"""
    cart_body(g)
    for i, (m, x, y, w, d, h, rz) in enumerate((("Travertine", 2.2, .7, 2.6, 2.2, 1.9, .2), ("BasaltLight", .2, -.7, 2.4, 2.3, 2.3, .6), ("BasaltLight", -1.9, .6, 2.5, 2.2, 1.6, -.3), ("Basalt", -3, -1.0, 1.7, 1.5, 1.5, .3), ("BasaltLight", 2.7, -1.15, 1.6, 1.4, 1.3, .8), ("Basalt", -.6, .9, 1.4, 1.3, 1.9, .1))):
        frag(g, m, AT(x, y, 2.86) @ RZ(rz) @ RX(.06), w, d, h * 1.12, i + 3, 9, .4)
    for i in range(14):
        a = i * 2.4
        C.lump(g, "BasaltLight" if i % 2 else "Basalt", AT(3.3 * math.cos(a), 1.6 * math.sin(a), 3.1), .4, .34, .3, i, 12)
    for i, y in enumerate((-.5, .4)):
        C.tube(g, "Straw", Matrix(), C.curve([(-4.1, y * 3, 3.4), (-3.1, y * 2.6, 4.5), (.2, y * 2, 5.28), (2.3, y * 2.4, 4.86), (4.05, y * 3.4, 3.7)], 5), .08, .08, 8)


def crate(g):
    """나무 상자 3.6: 결 있는 널 · 엇댄 빗장 · 못 박은 쇠 귀"""
    s, e = 3.6, 1.8
    bx(g, "WoodDark", 0, 0, .1, s - .5, s - .5, s - .4, 0)
    for k in range(4):
        F = RZ(PI / 2 * k)
        for i in range(4):
            board(g, "WoodLight", F @ AT(0, -e + .2, .5 + .87 * i) @ RX(PI / 2), s - .36, .83, .14, k * 4 + i, 2)
        board(g, "Wood", F @ AT(0, -e + .08, s / 2) @ RY(-.68 if k % 2 else .68) @ RX(PI / 2), 3.7, .42, .13, k, 1)          # 빗장
        for z in (.24, s - .24):
            board(g, "Wood", F @ AT(0, -e + .06, z) @ RX(PI / 2), s - .1, .46, .17, k + int(z * 7), 1)
            for x in (-1, 0, 1):
                nail(g, "Iron", *(F @ Vector((x * 1.1, -e - .03, z))), .06)
        for x in (-1, 1):
            board(g, "Wood", F @ AT(x * (e - .23), -e + .07, s / 2) @ RY(PI / 2) @ RX(PI / 2), s - .94, .4, .15, k + 9 + x, 1)
    for i in range(4):
        board(g, "WoodLight", AT(-e + .52 + .853 * i, 0, s - .1) @ RZ(PI / 2), s - .2, .82, .16, 30 + i, 3)
        for y in (-1.45, 1.45):
            nail(g, "Iron", -e + .52 + .853 * i, y, s - .01, .06)
    for x in (-1, 1):
        for y in (-1, 1):
            for z, u in ((0, 1), (s, -1)):                                                   # 쇠 귀: 세 면을 감싼 꺾인 판
                bx(g, "Iron", x * (e - .26), y * (e - .26), z - .02 if u > 0 else z - .5, .58, .58, .52, .06)
                for a, b in ((x * (e - .3), y * (e + .03)), (x * (e + .03), y * (e - .3))):
                    nail(g, "Iron", a, b, z + u * .26, .055)


def crate_stack(g):
    """상자 셋 + 자루 셋: 폭 7 높이 6.6"""
    for x, y, z, rz, k in ((-1.7, .2, 0, .1, 1), (2.1, .5, 0, -.2, .86), (-1.2, .3, 3.62, .45, .8)):
        L.transformed(g, Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Scale(k, 4), crate)
    W.sack(g, 1.35, -2.1, 0, 1.12, "Linen", None, .06, .3)
    W.sack(g, 2.9, -1.95, 0, .9, "Linen", "Herb", -.05, 1.2)
    W.sack(g, 2.2, .4, 3.1, .92, "Linen", None, -.08, 2.2)
    W.rope(g, "Straw", C.curve([(.4, -1.7, .06), (.1, -2.3, .06), (.7, -2.9, .06), (1.7, -3.1, .06), (2.5, -2.8, .06)], 5), .07, 6)


def barrel(g):
    """나무통: 배부른 널 열여덟 쪽 · 못 박은 쇠테 넷 · 들어간 널 뚜껑과 마개. 높이 3.6 지름 2.5"""
    n = 18
    R0 = lambda z: 1.0 + .26 * (1 - ((z - 1.8) / 1.8) ** 2)
    for i in range(n):
        a, b = 2 * PI * i / n + .008, 2 * PI * (i + 1) / n - .008
        rings = []
        o = .012 * math.sin(i * 2.3)
        top = .03 * math.sin(i * 1.7)
        for z in (0, .06, .5, 1.1, 1.8, 2.5, 3.1, 3.54, 3.6):
            r = R0(z) + o - (.03 if z in (0, 3.6) else 0)
            zz = z + (top if z > 3.5 else 0)
            rings.append([Vector((q * math.cos(c), q * math.sin(c), zz)) for q, c in ((r - .16, a), (r - .015, a), (r, a + .035), (r, b - .035), (r - .015, b), (r - .16, b))])
        C.loft(g, "Wood" if (i * 5) % 7 < 3 else "WoodLight", Matrix(), rings)
    for z0 in (.12, 3.28):                                                                   # 안으로 물린 뚜껑널 다섯
        for i in range(5):
            y = -.76 + .38 * i
            board(g, "WoodLight" if i % 2 else "Wood", AT(0, y, z0 + .06), 2 * math.sqrt(max(.1, .93 ** 2 - (abs(y) + .1) ** 2)), .365, .1, i + int(z0), 1)
    W.turn(g, "WoodDark", AT(.42, .24, 3.38), [(.13, 0), (.13, .1), (.1, .2), (.06, .22)], 12)
    for z, h in ((.22, .2), (.86, .18), (2.54, .18), (3.16, .2)):
        r0, r1 = R0(z) + .015, R0(z + h) + .015
        lathe(g, "Iron", 0, 0, z, [(r0 - .03, 0), (r0 + .035, .01), (r1 + .035, h - .01), (r1 - .03, h)], 36)
        a = z * 2.6
        for k in (0, .11):
            nail(g, "Iron", (r0 + .05) * math.cos(a + k), (r0 + .05) * math.sin(a + k), z + h / 2, .045)


def amphora(g, seal=True):
    """항아리(암포라): 매끈한 배 · 굽은 두 손잡이 · 칠한 물결 띠 · 밀랍 마개. 높이 3.9"""
    pr = [(.36, 0), (.42, .05), (.42, .12), (.3, .22), (.34, .36), (.52, .66), (.7, 1.02), (.83, 1.42), (.87, 1.76), (.84, 2.08), (.72, 2.4), (.5, 2.68), (.36, 2.86), (.3, 3.08), (.29, 3.36), (.33, 3.48), (.45, 3.55), (.48, 3.62), (.47, 3.7), (.4, 3.73), (.33, 3.69), (.27, 3.5)]
    lathe(g, "Terracotta", 0, 0, 0, pr, 28)
    band = lambda m, z0, z1, o: lathe(g, m, 0, 0, 0, [(prof_at(pr, z0) - .03, z0), (prof_at(pr, z0) + o, z0 + .01), *((prof_at(pr, z) + o, z) for z in (z0 + (z1 - z0) * t for t in (.35, .65))), (prof_at(pr, z1) + o, z1 - .01), (prof_at(pr, z1) - .03, z1)], 28)
    band("Basalt", 1.5, 1.58, .012)
    band("Basalt", 2.04, 2.12, .012)
    band("Brick", 1.12, 1.2, .012)
    band("Brick", 2.92, 3.0, .02)
    band("Terracotta", 3.2, 3.28, .035)
    for i in range(9):                                                                       # 배를 두른 물결 소용돌이
        a = 2 * PI * i / 9
        P = [(a + .02 + .34 * t, 1.81 + .13 * math.sin(2 * PI * t) * (1 - .2 * t)) for t in (k / 8 for k in range(9))]
        C.tube(g, "Basalt", Matrix(), [((prof_at(pr, z) + .004) * math.cos(b), (prof_at(pr, z) + .004) * math.sin(b), z) for b, z in P], .03, .012, 5)
    for k in (-1, 1):
        P = C.curve([(k * .28, 0, 3.24), (k * .5, 0, 3.4), (k * .74, 0, 3.26), (k * .82, 0, 2.9), (k * .76, 0, 2.5), (k * .72, 0, 2.3)], 4)
        C.tube(g, "Terracotta", Matrix(), P, .075, .07, 10, 1.5)
        ball(g, "Terracotta", k * .74, 0, 2.3, .11, seg=10)
    if seal:
        lathe(g, "Parchment", 0, 0, 3.6, [(.3, 0), (.36, .1), (.3, .2), (.14, .26)], 16)
    else:
        lathe(g, "Soot", 0, 0, 3.4, [(.24, 0), (.3, .22), (.1, .23)], 16)


def prof_at(pr, z):
    """돌림꼴 옆모습의 높이 z 에서 반지름"""
    for (a, h0), (b, h1) in zip(pr, pr[1:]):
        if h0 <= z <= h1:
            return a + (b - a) * (z - h0) / (h1 - h0)
    return pr[-1][0]


def shard(g, x, y, z, r, a0, w, h, rx, ry, rz, m="Terracotta"):
    """깨진 그릇 조각: 휘고 가장자리가 들쭉날쭉한 판"""
    M = AT(x, y, z) @ RZ(rz) @ RY(ry) @ RX(rx)
    W.sheet(g, m, lambda u, v: M @ Vector((r * math.sin(a0 + (u - .5) * w / r), r - r * math.cos((u - .5) * w / r), (v - .5) * h * (1 - .35 * abs(math.sin(u * 5 + a0))) + .06 * math.sin(u * 13))), 7, 3, .07)


def amphora_lying(g):
    """누운 항아리와 깨진 조각, 쏟아진 곡식. 아가리는 -x(로블록스 +x)"""
    M = Matrix.Translation((1.7, 0, .84)) @ Matrix.Rotation(-PI / 2 - .06, 4, "Y") @ Matrix.Rotation(.3, 4, "Z")
    L.transformed(g, M, lambda t: amphora(t, False))
    for i, (x, y, rz) in enumerate(((-2.5, .8, .4), (-3.0, -.4, 1.2), (-1.9, -1.2, 2), (-1.3, 1.1, 2.9))):
        shard(g, x, y, .12 + .03 * i, .8, 0, .75 - .1 * i, .6 - .06 * i, -PI / 2 + .3, .1 * i, rz)
    ash(g, -2.5, .1, -.02, 1.5, 1.0, .16, .2)
    for i in range(12):
        a = i * 2.4
        ball(g, "Bread", -2.5 + (.5 + .05 * i) * math.cos(a), .1 + (.35 + .04 * i) * math.sin(a), .08, .06, seg=6)


def amphora_group(g):
    """항아리 무더기: 구멍 뚫린 나무 틀에 선 것 넷, 기댄 것 하나"""
    for y in (.05, 1.75):
        board(g, "Wood", AT(.2, y, .62) @ RX(PI / 2), 5.0, .34, .16, int(y * 3), 2)
    for x in (-2.25, 2.65):
        board(g, "Wood", AT(x, .9, .62) @ RZ(PI / 2) @ RX(PI / 2), 1.9, .34, .16, int(x), 1)
        for y in (.05, 1.75):
            board(g, "Wood", AT(x, y, .42) @ RY(PI / 2), .84, .24, .24, int(x + y), 0)
            nail(g, "Iron", x, y + (.14 if y > 1 else -.14), .62, .06)
    for x, y, k, t, rz in ((-1.5, .9, 1, 0, .3), (.3, .95, .92, 0, 1.1), (1.9, .85, 1.04, 0, 2.2), (-.6, -.95, .86, 0, .7), (1.5, -.95, .9, -.32, 0)):
        L.transformed(g, Matrix.Translation((x, y, .02)) @ Matrix.Rotation(t, 4, "X") @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Scale(k, 4), amphora)
    shard(g, -2.1, -1.0, .1, .7, 0, .6, .5, -PI / 2 + .3, 0, .8)


def tent(g, cloth):
    """천막 가게: 처진 줄무늬 천 · 술 달린 드림 · 당김줄과 말뚝, 안에 널탁자와 물건 · 앉을 자리. 폭 12.5 깊이 9.7, 앞(-y)이 낮다"""
    WD, D = 12.5, 9.7
    n = 7
    y0, y1 = -D / 2 - 1.1, D / 2 + .7

    def z(u, v):                                                                                   # 천 높이: 앞뒤 기울기 + 처짐
        return 7.2 + 2.35 * v - 1.0 * math.sin(PI * min(1, max(0, v))) * (.55 + .45 * math.sin(PI * u)) - .25 * math.sin(PI * u) + .05 * math.sin(u * PI * 14)
    for x in (-WD / 2, WD / 2):
        for y, h in ((-D / 2, 7.3), (D / 2, 9.3)):
            s, t = (1 if x > 0 else -1), (1 if y > 0 else -1)
            limb(g, "Wood", [(x, y, -.4), (x * 1.005, y, h * .5), (x * .99, y, h + .5)], [.21, .19, .16], 12, .035, x + y, 4)
            lathe(g, "Bronze", x * .99, y, h + .42, [(.17, 0), (.24, .06), (.24, .14), (.14, .2), (.2, .34), (.17, .48), (.02, .7)], 16)
            W.torus(g, "Iron", AT(x * .99, y, h - .1), .2, .045, 16, 6)
            e = (x + s * 1.9, y + t * 1.4, .34)
            C.tube(g, "Straw", Matrix(), W.sag((x, y, h - .1), e, .12, 8), .05, .05, 6)
            limb(g, "Wood", [(x + s * 1.72, y + t * 1.26, -.5), (x + s * 2.1, y + t * 1.55, .72)], [.09, .13], 9, .03, x, 3, cut="WoodLight")
            for k in range(3):
                W.torus(g, "Straw", AT(e[0], e[1], .28 + .07 * k) @ RX(-.3 * t) @ RY(.3 * s), .14, .035, 12, 5)
    for i in range(n):
        m = "Linen" if i % 2 else cloth
        P = lambda u, v: (-WD / 2 - .5 + (WD + 1) * (i + u) / n, y0 + (y1 - y0) * v, z((i + u) / n, v))
        W.sheet(g, m, P, 6, 12, .09)

        def flap(u, v):                                                                            # 앞 드림천: 둥근 자락
            p = P(u, 0)
            return (p[0], y0 - .05 - .12 * v * math.sin(u * PI * 3 + i), p[2] - (.35 + 1.1 * math.sin(PI * u) ** .6) * v)
        W.sheet(g, m, flap, 10, 4, .08)
        W.sheet(g, "FabricGold", lambda u, v: Vector(flap(u, .93 + .07 * v)), 10, 1, .13)
        for q in (.2, .5, .8):
            p = flap(q, 1)
            W.turn(g, "FabricGold", AT(*p) @ RX(PI), [(.04, -.05), (.06, .03), (.035, .08), (.06, .2), (.04, .28)], 6)
    C.tube(g, "Wood", Matrix(), [(-WD / 2 - .6, y0 + 1.1, z(0, .1) - .12), (0, y0 + 1.1, z(.5, .1) - .1), (WD / 2 + .6, y0 + 1.1, z(1, .1) - .12)], .09, .09, 8)
    for i in range(4):                                                                              # 탁자
        board(g, "WoodLight" if i % 2 else "Wood", AT(.4, -1.05 + .7 * i, 2.62), 8.2, .67, .2, i, 3)
    for x in (-3.2, 4.0):
        plank(g, "Wood", (x - .1, -1.15, 0), (x - .1, 1.0, 2.52), .26, .22, int(x), (1, 0, 0), 0)
        plank(g, "Wood", (x + .1, 1.15, 0), (x + .1, -1.0, 2.52), .26, .22, int(x) + 3, (1, 0, 0), 0)
        W.turn(g, "Iron", AT(x - .26, -.07, 1.26) @ RY(PI / 2), [(.05, 0), (.09, .02), (.09, .5), (.05, .52)], 10)
    plank(g, "Wood", (-3.3, 0, .9), (4.1, 0, .9), .3, .18, 5, grain=1)
    L.transformed(g, Matrix.Translation((3.6, .4, 2.72)) @ Matrix.Scale(.5, 4), amphora)
    L.transformed(g, Matrix.Translation((2.75, .62, 2.72)) @ RZ(.7) @ Matrix.Scale(.42, 4), amphora)
    lathe(g, "Bronze", 1.3, 0, 2.72, [(.3, 0), (.34, .06), (.2, .12), (.5, .24), (.74, .46), (.8, .62), (.74, .62), (.6, .42), (.3, .26)], 24)
    for i in range(7):
        a = i * 2.4
        ball(g, "Amber" if i % 3 == 0 else "Fabric", 1.3 + .3 * math.cos(a) * (i > 0), .3 * math.sin(a) * (i > 0), 3.22 + .12 * (i == 0), .17, seg=10)
    W.fold(g, -.4, .15, 2.72, 1.5, 1.05, [(.22, cloth), (.2, "Linen"), (.22, "FabricBlue"), (.18, "FabricGold")], .1)
    W.bolt(g, -.3, -.85, 2.72, "FabricGold", 1.5, .17, .08)
    W.basket(g, -2.5, .05, 2.72, .72, .5, None)
    for i in range(9):
        a = i * 2.4
        q = .42 * (i > 0)
        ball(g, "Bread" if i % 2 else "Terracotta", -2.5 + q * math.cos(a), .05 + q * math.sin(a), 3.18 + .16 * (i == 0), .2, .15, 10)
    W.scales(g, .35, .75, 2.72, .62, .2)
    board(g, "WoodLight", AT(2.6, 3.0, 1.12), 3.2, 1.1, .2, 7, 3)                                     # 뒤 앉을 자리
    for x in (1.4, 3.8):
        for y in (2.62, 3.38):
            limb(g, "Wood", [(x + (.14 if x > 2 else -.14), y + (.1 if y > 3 else -.1), 0), (x, y, 1.05)], [.1, .13], 9, .03, x + y, 3)
    W.sheet(g, cloth, lambda u, v: (2.4 + (u - .5) * 1.8, 3.0 + (v - .5) * 1.36, 1.27 - .5 * max(0, abs(2 * v - 1) - .84) * 6 * .5 + .015 * math.sin(u * 9)), 8, 10, .06)
    W.basket(g, -4.4, 1.6, 0, .85, .9, ("Herb", "Garden"))
    W.sack(g, -4.6, -.4, 0, .85, "Linen", "Bread", .04, .6)


def woodpile(g):
    """장작더미: 말뚝 넷 사이 통나무와 쪼갠 토막 + 도끼 박힌 모탕. 길이(y) 9"""
    k = 0
    for row, xs in enumerate(((-1.75, -.6, .6, 1.75), (-1.2, 0, 1.2), (-1.7, -.55, .62, 1.72), (-.9, .3, 1.3))):
        for x in xs:
            z, ln, o = .55 + row * .92, 8.2 + .3 * ((k * 5) % 4), .25 * ((k * 3) % 4 - 1.5)
            a, b = (x, o - ln / 2, z), (x + .05 * (k % 3 - 1), o + ln / 2, z)
            r = .5 + .05 * (k % 3)
            limb(g, "Wood", [a, (x + .06 * math.sin(k), o - ln * .1, z + .03), (x - .04, o + ln * .2, z - .02), b], [r, r * .96, r * .98, r * .93], 14, .05, k * 1.3, 3, .08, cut="WoodLight")
            if k % 3 == 0:                                                                   # 잘린 곁가지 옹이
                limb(g, "Wood", [(x, o + 1.2, z + r * .7), (x + .1, o + 1.3, z + r + .16)], [.14, .11], 8, .03, k, 2, cut="WoodLight")
            k += 1
    for x in (-2.55, 2.55):
        for y in (-2.8, 2.8):
            limb(g, "Wood", [(x, y, -.4), (x * 1.02, y, 2), (x * 1.05, y, 4.5)], [.19, .17, .14], 9, .05, x + y, 3, cut="WoodLight")
    for y in (-2.8, 2.8):
        C.tube(g, "Straw", Matrix(), W.sag((-2.68, y, 4.2), (2.68, y, 4.2), .3, 10), .07, .07, 6)
    ash(g, -.2, .6, 3.86, 1.6, 4.6, .2, .05)
    limb(g, "Wood", [(4.2, -2.6, -.2), (4.2, -2.6, .7), (4.2, -2.6, 1.72)], [1.12, .98, .95], 22, .04, 1, 4, .1, cut="WoodLight")
    limb(g, "WoodLight", [(4.12, -2.55, 2.0), (4.9, -2.0, 2.8), (5.7, -1.5, 3.6)], [.085, .1, .09], 10, .01, 0, 3)
    M = AT(4.15, -2.56, 1.98) @ RZ(.6) @ RY(-.75)                                            # 도끼날: 벼린 부채꼴
    C.loft(g, "Iron", M, [[(u, t * k2, v) for t, v in ((-1, -h), (1, -h), (1, h), (-1, h))] for u, h, k2 in ((-.75, .52, .012), (-.6, .44, .05), (-.25, .22, .11), (.12, .2, .13), (.2, .17, .12))])
    for i, (x, y, rz) in enumerate(((5.6, -3.4, .4), (3.0, -3.9, 1.4), (5.7, -2.2, 2.2))):   # 쪼갠 장작
        frag(g, "WoodLight", AT(x, y, -.02) @ RZ(rz), 1.5, .42, .36, i, 3, .5)


def scaffold(g):
    """비계(폭 23): 밧줄로 묶은 통나무 기둥, 널 발판 두 층, 사다리, 도르래와 벽돌 든 바구니. 앞 = -y, 벽은 +y"""
    w = 23
    for i, x in enumerate((-w / 2, 0, w / 2)):
        for y, h in ((-3.4, 16.4), (0, 18)):
            limb(g, "Wood", [(x, y, -.5), (x + .12 * (i - 1), y, h * .3), (x + .08, y + .05, h * .66), (x, y + .1, h + .4 * i)], [.38, .35, .33, .27], 12, .045, i + y, 5, .12, cut="WoodLight")
            for z in (6.6, 12.8):
                lash(g, (x + .06 * (i - 1), y + .03, z), (0, 0, 1), .36, 6, .05)
        for z in (6.4, 12.6):
            limb(g, "Wood", [(x + .36, -4.3, z + .2), (x + .36, -1.6, z + .16), (x + .36, 1.0, z + .2)], [.19, .19, .18], 10, .04, z + i, 4, cut="WoodLight")
    for z in (6.75, 12.95):
        for y in (-3.4, 0):
            e = w / 2 + .8 if z < 10 else w * .14
            limb(g, "Wood", [(-w / 2 - .8, y - .5, z - .2), (-3, y - .5, z - .24), (e, y - .5, z - .18)], [.17, .18, .15], 10, .04, z + y, 5, cut="WoodLight")
    for j, y in enumerate((-3.2, -2.3, -1.4, -.5)):                                                   # 발판 널: 길이가 제각각
        for k, (z, a, b) in enumerate(((6.98, -w / 2 - 1.3 + .4 * (j % 2), .4), (7.02, .2, w / 2 + .5 + .4 * ((j + 1) % 2)), (13.2, -w / 2 - .7 + .3 * (j % 3), w * .1 + .7 * (j % 2)))):
            board(g, "WoodLight" if (j + int(a)) % 2 else "Wood", AT((a + b) / 2, y, z + .11) @ RZ(.004 * (j - 1)) @ RY(.004 * (j % 2)), b - a, .84, .2, j * 3 + k, 5)
    for a, b, q in (((-w / 2, -3.9, .4), (-.4, -3.9, 12.4), 1), ((w / 2, -3.9, .4), (.4, -3.9, 12.4), 2), ((-w / 2, -3.62, 15.4), (w * .1, -3.62, 15.6), 3)):
        m = (Vector(a) + Vector(b)) / 2 + Vector((0, 0, -.1))
        limb(g, "Wood", [a, m, b], [.17, .16, .13], 10, .045, q, 6, cut="WoodLight")
    lash(g, (-w / 2, -3.65, 15.4), (0, 0, 1), .32, 5, .05)
    lash(g, (0, -3.62, 12.1), (.7, 0, .7), .34, 5, .05)
    for s in (-.85, .85):                                                                              # 사다리(위층 발판 쪽)
        limb(g, "Wood", [(-w / 2 + 3 + s, -6.6, -.2), (-w / 2 + 3 + s * .97, -5.2, 7), (-w / 2 + 3 + s * .94, -3.9, 14.4)], [.15, .14, .12], 10, .03, s, 5, cut="WoodLight")
    for k in range(13):
        t = (k + .7) / 13.4
        limb(g, "WoodLight", [(-w / 2 + 2.0, -6.6 + 2.7 * t, -.2 + 14.6 * t), (-w / 2 + 3, -6.6 + 2.7 * t, -.22 + 14.6 * t), (-w / 2 + 4.0, -6.6 + 2.7 * t, -.2 + 14.6 * t)], [.075, .085, .075], 8, .02, k, 2)
    limb(g, "Wood", [(.3, .4, 17.5), (.3, -3, 17.66), (.3, -6.7, 17.9)], [.2, .19, .17], 11, .04, 4, 5, cut="WoodLight")      # 도르래
    lash(g, (.15, .1, 17.5), (0, 0, 1), .33, 5, .05)
    M = AT(.3, -6.0, 17.1) @ RY(PI / 2)
    W.turn(g, "WoodLight", M, [(.4, -.14), (.52, -.12), (.52, -.08), (.4, -.03), (.4, .03), (.52, .08), (.52, .12), (.4, .14), (.12, .15)], 24)
    for s in (-1, 1):
        bx(g, "Iron", .3 + s * .2, -6.0, 16.95, .05, .16, .95, .02)
    W.turn(g, "Iron", M, [(.07, -.28), (.07, .28)], 10)
    C.tube(g, "Straw", Matrix(), W.sag((.3, -6.42, 17.1), (.3, -6.45, 11.2), 0, 4), .05, .05, 6)
    C.tube(g, "Straw", Matrix(), W.sag((.3, -5.58, 17.1), (.6, -3.5, 7.4), .4, 12), .05, .05, 6)
    W.basket(g, .3, -6.45, 9.0, .95, 1.05, None)
    for s in (-1, 1):
        for q in (-1, 1):
            C.tube(g, "Straw", Matrix(), C.curve([(.3 + s * .64, -6.45 + q * .64, 9.95), (.3 + s * .4, -6.45 + q * .4, 10.7), (.3, -6.45, 11.25)], 3), .035, .035, 5)
    for i in range(5):
        frag(g, "Brick", AT(.3 + .5 * math.cos(i * 1.3) * (i > 0), -6.45 + .45 * math.sin(i * 1.3) * (i > 0), 9.62 + .12 * (i % 2)) @ RZ(i * .8) @ RX(.3 * (i % 2)), .84, .46, .4, i, 3, .3)
    for i in range(12):                                                                                   # 발판 위 벽돌 줄
        frag(g, "Brick", AT(-w * .34 + 1.1 * (i % 4) + .2 * (i // 4), -1.7 + .02 * i, 7.2 + .48 * (i // 4)) @ RZ(.05 * (i % 3 - 1)), 1.0, .6, .46, i, 2, .22)
    lathe(g, "WoodLight", w * .2, -1.6, 7.2, [(.72, 0), (.98, .84), (.9, .84), (.72, .4)], 20)             # 회반죽 통과 흙손
    for z, r in ((.14, .775), (.62, .925)):
        W.torus(g, "Iron", AT(w * .2, -1.6, 7.2 + z), r, .035, 24, 5)
    lathe(g, "Plaster", w * .2, -1.6, 7.6, [(.8, 0), (.86, .14), (.5, .24), (.1, .3)], 20)
    limb(g, "Wood", [(w * .2 + .1, -1.6, 7.8), (w * .2 + .9, -1.3, 9.2)], [.06, .06], 8, .01, 1, 2)


def banner_pole(g):
    """빨랫줄 깃대(높이 16.5): 돌무더기에 박은 통나무 · 감은 밧줄 · 청동 불꽃 꼭지"""
    for i, (x, y, w, h, rz) in enumerate(((.7, .4, 1.3, .8, .3), (-.6, .7, 1.2, .9, 1), (-.2, -.8, 1.4, .7, .5), (.75, -.5, .8, .5, 1.4), (-.95, -.1, .9, .5, .2))):
        frag(g, "MarbleDark", AT(x, y, -.3) @ RZ(rz) @ RX(.1), w, w * .85, h + .3, i, 6, .5)
    limb(g, "Wood", [(0, 0, -.6), (.05, .02, 4), (.03, -.03, 9), (0, 0, 15.9)], [.46, .4, .36, .28], 14, .035, 1, 5)
    for z, r in ((3, .43), (8.1, .39), (14.7, .31)):
        lathe(g, "Iron", .03, 0, z, [(r - .03, 0), (r + .05, .02), (r + .05, .24), (r - .03, .26)], 20)
        nail(g, "Iron", .03, -r - .06, z + .13, .06)
    lash(g, (.04, 0, 5.4), (0, 0, 1), .4, 7, .05)
    C.tube(g, "Straw", Matrix(), W.sag((.46, 0, 5.4), (.3, .2, 14.6), .1, 14), .04, .04, 6)
    for z in (1.3, 2.4):
        limb(g, "Wood", [(-.42, 0, z), (.55, 0, z + .05)], [.09, .09], 8, .02, z, 3, cut="WoodLight")
    lathe(g, "Bronze", 0, 0, 15.7, [(.3, 0), (.36, .04), (.36, .16), (.28, .22), (.24, .34), (.4, .44), (.46, .54), (.4, .64), (.2, .7), (.12, .8)], 20)
    for i in range(6):
        C.leaf(g, "Bronze", AT(0, 0, 16.42) @ RZ(PI / 3 * i) @ RY(-1.2), .55, .22, .03, -.14, 5)
    lathe(g, "Bronze", 0, 0, 16.4, [(.08, 0), (.16, .2), (.12, .48), (.01, .82)], 12)
    R.seg_cyl(g["Iron"], (0, -.74, 15.5), (0, .74, 15.5), .07, .07, 10)
    for s in (-1, 1):
        W.torus(g, "Iron", AT(0, s * .74, 15.38) @ RY(PI / 2), .12, .035, 14, 6)


def banner(g, cloth, trim, cut):
    """줄에 거는 깃발(원점 = 줄 높이, 천은 y 로 폭 3). cut = 끝 모양. 주름 · 헤진 끝 · 술 · 덧댄 불꽃"""
    low = (lambda u: -3.7 + .55 * abs(math.sin(u * PI * 2)) - .25 * u, lambda u: -4.25 + 1.3 * abs(2 * u - 1), lambda u: -3.1 - .75 * abs(2 * u - 1) ** 1.4 + .1 * math.sin(u * 17))[cut]

    def f(u, v):
        z = -.1 + (low(u) + .1) * v
        return (.17 * math.sin(u * PI * 5 + .6) * (.25 + .75 * v) + .1 * math.sin(v * 5 + u * 2) * v, (u - .5) * 3 * (1 - .05 * math.sin(PI * v)), z - .09 * math.sin(PI * u * 3) ** 2 * (1 - v))
    W.sheet(g, cloth, f, 26, 12, .07)
    for v0, v1 in ((.15, .2), (.24, .26)):
        W.sheet(g, trim, lambda u, v: f(u, v0 + (v1 - v0) * v), 26, 1, .12)
    W.sheet(g, trim, lambda u, v: f(u, .955 + .04 * v), 26, 1, .12)
    for i in range(15):                                                                      # 술
        p = Vector(f((i + .5) / 15, 1))
        W.turn(g, trim, AT(*p) @ RX(PI), [(.05, -.06), (.07, .03), (.04, .07), (.07, .2), (.05, .3)], 6)
    for s in (-1, 1):                                                                        # 앞뒤로 덧댄 불꽃
        M = AT(s * .16, 0, -2.75) @ RZ(PI / 2 * s) @ RX(PI / 2)
        blaze(g, trim, M, .62, .09)
    for y in (-1.3, -.65, 0, .65, 1.3):
        W.torus(g, "Leather", AT(0, y, -.08) @ RX(PI / 2), .13, .035, 12, 5)


def signpost(g):
    """갈림길 표지 기둥(높이 10): 돌무더기 밑 · 껍질 벗긴 통나무 · 새김 띠와 쇠테 · 청동 불꽃 꼭지"""
    for i, (x, y, w, h, rz) in enumerate(((.8, .5, 1.6, 1.0, .3), (-.8, .6, 1.5, 1.3, 1), (-.3, -.9, 1.7, .9, .6), (.7, -.7, 1.2, 1.4, .1), (1.5, -.2, .8, .5, .8), (-1.4, -.3, .9, .6, .3))):
        frag(g, "MarbleDark", AT(x, y, -.4) @ RZ(rz) @ RX(.08), w, w * .85, h + .4, i + 2, 7, .55)
    limb(g, "Wood", [(0, 0, -.5), (.06, .03, 2.6), (.02, -.03, 6), (0, 0, 9.5)], [.56, .5, .46, .4], 16, .035, 2, 5)
    limb(g, "Wood", [(.3, .2, 7.4), (.62, .42, 7.75), (.78, .5, 8.1)], [.17, .13, .09], 9, .04, 3, 3, cut="WoodLight")       # 잘라 낸 가지
    for z, r in ((1.7, .55), (4.2, .51), (9.0, .44)):
        lathe(g, "Iron", .03, 0, z, [(r - .04, 0), (r + .05, .02), (r + .05, .28), (r - .04, .3)], 22)
        for a in (.4, 2.5, 4.6):
            nail(g, "Iron", .03 + (r + .06) * math.cos(a), (r + .06) * math.sin(a), z + .15, .07)
    for k in range(3):                                                                       # 새긴 이정표 금
        lathe(g, "WoodDark", .04, 0, 2.6 + .2 * k, [(.46, 0), (.505, .01), (.505, .07), (.46, .08)], 18)
    lathe(g, "Bronze", 0, 0, 9.4, [(.42, 0), (.56, .06), (.58, .16), (.46, .24), (.3, .32), (.34, .42), (.6, .56), (.7, .72), (.66, .8), (.5, .78), (.4, .66)], 24)
    for i in range(7):
        C.leaf(g, "Bronze", AT(.14 * math.cos(2 * PI * i / 7), .14 * math.sin(2 * PI * i / 7), 10.06) @ RZ(2 * PI * i / 7) @ RY(-1.25), .8, .28, .04, -.16, 5)
    flame(g, 0, 0, 10.02, 1.2, .5, 4, "Bronze")
    ash(g, -.8, .6, 1.2, .8, .6, .1, 1)


def sign_arm(g):
    """표지 팔(길이 6.5, -y 로 뻗는다. 원점 = 기둥 속): 화살 꼴로 다듬은 널 둘 · 쇠띠 · 새긴 불꽃"""
    F = AT(-.72, 0, 0) @ RZ(-PI / 2) @ RX(PI / 2)                                            # x → -y, y → z, z → -x
    for k, (lo, hi, a, tip, m) in enumerate(((-.74, -.02, -.5, 5.55, "WoodLight"), (.02, .74, -.7, 5.62, "Wood"))):
        rings = []
        for t in (-.14, -.1, .1, .14):
            q = .03 if abs(t) > .12 else 0
            nose = [(tip, (hi if k == 0 else lo) + (-q if k == 0 else q))]
            edge = [(a + q, lo + q), (1.2, lo + q + .02), (2.6, lo + q - .02), (4.5, lo + q)] if k == 0 else [(4.6, hi - q), (2.4, hi - q + .02), (1.0, hi - q - .02), (a + q, hi - q)]
            pts = edge + [(6.42, -.02 - q)] + [(a + q, hi - q)] if k == 0 else [(a + q, lo + q), (6.42, .02 + q)] + edge
            rings.append([Vector((x, y, t)) for x, y in pts])
        C.loft(g, m, F, rings)
        for i, (x, w) in enumerate(((1.3, 1.6), (3.6, 1.3), (2.4, .9))):                      # 결 금
            y = (lo + hi) / 2 + (.18, -.14, .06)[i]
            for s in (-1, 1):
                C.raw(g, "WoodDark", F, [(x - w / 2, y, s * .13), (x, y - .022, s * .13), (x + w / 2, y + .03, s * .13), (x, y + .022, s * .13), (x, y, s * .152)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 3, 2, 1)])
    for y in (-.1, 4.5):                                                                     # 쇠띠와 못
        h = .8
        C.loft(g, "Iron", F @ AT(y, 0, 0), [[(u, v, t) for u, v in ((-.13, -h), (.13, -h), (.13, h), (-.13, h))] for t in (-.19, .19)])
        for v in (-.5, 0, .5):
            for s in (-1, 1):
                nail(g, "Iron", *(F @ Vector((y, v, s * .2))), .07)
    for s in (0, 1):
        N = F @ AT(0, 0, .13) if s == 0 else F @ RX(PI) @ AT(0, 0, .13)
        for x in (1.0, 2.2, 3.4):
            blaze(g, "Bronze", N @ AT(x, -.42, 0), .4, .07)
        ribbon(g, "Bronze", N, [(4.95, -.22), (5.4, 0), (5.7, 0)] if s == 0 else [(4.95, .22), (5.4, 0), (5.7, 0)], [.03, .07, .02], .06)
        ribbon(g, "Bronze", N, [(4.95, .22), (5.4, 0), (5.7, 0)] if s == 0 else [(4.95, -.22), (5.4, 0), (5.7, 0)], [.03, .07, .02], .06)
    C.tube(g, "Iron", Matrix(), C.curve([(-.6, .3, -1.7), (-.62, -.4, -1.62), (-.66, -1.2, -1.24), (-.68, -1.7, -.8)], 5), .07, .06, 8)
    C.tube(g, "Iron", AT(-.63, -.42, -1.16) @ RY(PI / 2), C.spiral(.3, .06, 1.5, 22, 0), .04, .03, 6)


def marker(g):
    """순간이동 표석: 두 단 · 사슬 두른 귀 말뚝 · 빛나는 문자가 새겨진 검은 선돌 · 청동 화로. 높이 11"""
    for w, z, h, m, k in ((9, -.6, 1.56, "BasaltLight", 3), (6.6, .9, .92, "MarbleDark", 2)):
        bx(g, "Basalt", 0, 0, z, w - .9, w - .9, h - .06, .02)
        for s in range(4):                                                                   # 테돌: 쇠시리 두른 긴 돌을 풍차꼴로 물린다
            q = (w - 1.5) / k
            for i in range(k):
                a = -w / 2 + q * i + (0 if i else 0)
                b = a + q + (0 if i < k - 1 else 0)
                mould(g, m, a + .02, b - .02, -(w / 2 - .75), 0, 1.5, [(-.02, 0), (-.02, h - .52), (-.1, h - .44), (-.1, h - .34), (0, h - .26), (.05, h - .18), (.05, h - .06), (0, h)], (0, 0),
                      [((-1) ** (i + s), -1, h, (.12, .3, .16, .22)[(i + s) % 4])], M=AT(0, 0, z) @ RZ(PI / 2 * s))
        n = 4 if w > 8 else 3
        for i in range(n):                                                                   # 안쪽 판돌
            for j in range(n):
                q = (w - 3) / n
                tier(g, m if (i + j) % 2 else "MarbleDark", (i - (n - 1) / 2) * q, (j - (n - 1) / 2) * q, z + h - .3, q - .05, q - .05, [(0, 0), (0, .26 + .02 * ((i * 2 + j) % 3)), (-.04, .3 + .02 * ((i * 2 + j) % 3))])
    tops = {}
    for x in (-1, 1):
        for y in (-1, 1):
            k = 3.0 + .5 * x * y
            tier(g, "Basalt", x * 3.75, y * 3.75, .84, 1.06, 1.06, [(.14, 0), (.16, .06), (.16, .24), (.06, .34), (0, .4), (-.1, k - .84)], [(1, 1, .3, .1)])
            tier(g, "Bronze", x * 3.75, y * 3.75, k - .1, .9, .9, [(0, 0), (.12, .06), (.14, .14), (.06, .2), (.06, .28), (0, .32)])
            tier(g, "Basalt", x * 3.75, y * 3.75, k + .2, .8, .8, [(0, 0), (.04, .08), (0, .2), (-.3, .72), (-.38, .78)])
            for s in range(4):
                blaze(g, "Bronze", AT(x * 3.75, y * 3.75, 0) @ RZ(PI / 2 * s) @ C.front(0, -.5, 1.45) @ RX(-.06), .3, .07)
            W.torus(g, "Iron", AT(x * 3.1, y * 3.1, k - .4) @ RZ(math.atan2(y, x)) @ RX(PI / 2), .15, .045, 14, 6)
            tops[x, y] = k - .5
    for (a, b) in (((-1, -1), (-1, 1)), ((-1, 1), (1, 1)), ((1, 1), (1, -1))):               # 앞(-y)은 비워 드나든다
        chain(g, "Iron", (a[0] * 3.3, a[1] * 3.3, tops[a]), (b[0] * 3.3, b[1] * 3.3, tops[b]), .7, .36, .055)
    tier(g, "Basalt", 0, 0, 1.76, 3.1, 2.8, [(0, 0), (.05, .06), (.05, .4), (-.04, .5), (-.14, .6), (-.16, .72)], [(1, -1, .7, .2)])
    old = mark(g, "Basalt")                                                                  # 선돌: 여덟모로 모접고 위가 좁다
    rings = []
    for z, k in ((2.44, 1), (2.6, 1.0), (4.6, .955), (6.6, .905), (8.7, .85), (9.05, .82)):
        a, b, c = 1.35 * k, 1.15 * k, .24
        rings.append([Vector((x, y, z)) for x, y in ((-a + c, -b), (a - c, -b), (a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c))])
    C.loft(g, "Basalt", Matrix(), rings)
    chip(g, "Basalt", old, [(Vector((1.1, -.9, 7.6)), Vector((1, -.7, .3))), (Vector((-1.22, .9, 5.4)), Vector((-1, .8, -.2))), (Vector((-1.2, -1.02, 3.4)), Vector((-1, -.7, -.3)))])
    for s in (0, 1):
        tilt = .0276
        F = RZ(PI * s) @ AT(0, -1.15, 2.44) @ RX(PI / 2 - tilt)
        C.frame(g, "Basalt", F @ AT(0, 3.34, .0), 1.9, 5.0, .12, .1)
        o = lambda y: .02
        ribbon(g, "Rune", F, [(0, 1.3), (0, 2.6), (0, 3.9), (0, 5.4)], [.05, .075, .075, .02], .1)                             # 줄기와 가지 룬
        for y, w, d in ((1.55, .5, .5), (2.35, .62, .55), (3.2, .5, -.5), (3.95, .62, .5), (4.7, .42, .45)):
            for e in (-1, 1):
                ribbon(g, "Rune", F, [(0, y), (e * w * .55, y + d * .42), (e * w, y + d)], [.05, .065, .015], .1)
        for y in (1.3, 2.05, 3.75, 5.3):
            for e in (-1, 1):
                W.turn(g, "Rune", F @ AT(e * .72, y, -.02), [(.09, 0), (.09, .06), (.05, .09)], 10)
        W.torus(g, "Rune", F @ AT(0, 2.85, .02), .24, .045, 20, 6)
    for z, k in ((3.3, .98), (8.35, .865)):                                                  # 청동 띠
        tier(g, "Bronze", 0, 0, z, 2.7 * k, 2.3 * k, [(-.02, 0), (.05, .04), (.05, .1), (.02, .12), (.02, .24), (.05, .26), (.05, .32), (-.02, .36)])
        for i in range(9):
            for s in (-1, 1):
                ball(g, "Bronze", (i - 4) * .27 * k, s * (1.17 * k + .02), z + .18, .06, seg=6)
    lathe(g, "Bronze", 0, 0, 9.0, [(.8, 0), (1.0, .06), (1.02, .14), (.8, .22), (.62, .3)], 28)
    fire_bowl(g, 0, 0, 9.2, 1.62, 1.12, hot="Rune", ribs=16, tongues=5, fire=.95)
    ash(g, -2.4, 1.6, 1.82, 1.3, 1.9, .15, .1)
    ash(g, 3.5, -.6, .98, .8, 3.2, .13)


# ---------------------------------------------------------------- 나무
def on_top(g, pts, rs, i, w, ln):
    """가지 윗면에 앉은 재: 가지를 따라 휘고 양 끝이 스러진다"""
    P = C.curve(pts, 6)
    k0 = i * 6
    n = max(3, round(ln / max(.2, (P[1] - P[0]).length)))
    a = max(0, int(k0 - n / 2))
    Q = P[a:a + n + 1]
    rings = []
    for j, p in enumerate(Q):
        d = ((Q + [Q[-1] * 2 - Q[-2]])[j + 1] - p).normalized()
        up = (Vector((0, 0, 1)) - d * d.z).normalized()
        v = d.cross(up)
        t = (a + j) / 6
        k = min(int(t), len(rs) - 2)
        r = rs[k] + (rs[k + 1] - rs[k]) * (t - k)
        q = (.25 + .75 * math.sin(PI * (j + .3) / (len(Q) - .4))) * w * .55 * (1 + .2 * math.sin(j * 2.3 + i))
        rings.append([p + up * (r * .9 + .15 * math.sin(PI * s / 6) * (q / w + .3)) + v * q * math.cos(PI * s / 6) for s in range(7)])
    C.loft(g, "Sand", Matrix(), rings)


def branch(g, pts, rs, twigs=(), ashes=()):
    """휘어 뻗은 가지: 이음매 없는 껍질, 갈라져 부러진 끝, 잔가지. twigs = (어디서(0~1), 방향, 길이)"""
    big = rs[0] > .55
    limb(g, "Soot", pts, rs, 12 if big else 10, .09, pts[0][2], 5, .22, rs[-1] * 2.4)
    if rs[-1] > .24:
        limb(g, "Wood", [Vector(pts[-1]) - (Vector(pts[-1]) - Vector(pts[-2])).normalized() * .3, Vector(pts[-1]) + (Vector(pts[-1]) - Vector(pts[-2])).normalized() * rs[-1]], [rs[-1] * .5, rs[-1] * .3], 7, .1, 1, 2, .2, rs[-1])
    for i, v, ln in twigs:
        a = Vector(pts[int(i)]).lerp(Vector(pts[int(i) + 1]), i % 1)
        v = Vector(v).normalized()
        m = a + v * ln * .5
        e = m + (v + Vector((.25, -.2, .45))).normalized() * ln * .55
        limb(g, "Soot", [a, a + v * ln * .25 + Vector((0, 0, -.06 * ln)), m, e], [.24, .19, .15, .04], 7, .08, i, 3, .3, .16)
        for k, (t, s, q) in enumerate(((.45, 1, .5), (.75, -1, .42), (.95, 1, .34))):         # 잔가지
            b = a.lerp(m, t / .6) if t < .6 else m.lerp(e, (t - .6) / .4)
            w = (v + Vector((-v.y, v.x, 0)) * s * .9 + Vector((0, 0, .35 + .1 * k))).normalized()
            C.tube(g, "Soot", Matrix(), C.curve([b, b + w * ln * q * .5 + Vector((0, 0, -.05)), b + w * ln * q + Vector((.05 * s, 0, .16))], 3), .085, .015, 5)
    for i, w, ln in ashes:
        on_top(g, pts, rs, i, w, ln)


def trunk(g, pts, rs, scar):
    """줄기: 골 깊은 껍질이 감아 오르는 한 덩이 + 들뜬 껍질 판 + 벼락 맞아 벌어진 속살(scar = 방향 각, 아래, 위)"""
    P = C.curve(pts, 5)
    N = len(P)
    seg = 40

    def at(t):
        k = min(int(t), len(rs) - 2)
        return rs[k] + (rs[k + 1] - rs[k]) * (t - k)

    def skin(i, a):                                                                          # 껍질 두께: 갈라진 세로 골
        w = 2 * math.sin(3 * a + .13 * i) + 1.2 * math.sin(7 * a - .21 * i + 1) + .9 * math.sin(11 * a + .3 * i)
        z = P[i].z
        flare = .35 * max(0, 1 - max(0, z) / 3.2) ** 2 * (.5 + .5 * math.cos(5 * a + .6))
        crack = -.1 * max(0, math.sin(10 * a + .5 * math.sin(i * .9) + .12 * i)) ** 6
        s = (a - scar[0] + PI) % (2 * PI) - PI
        cut = 0
        if scar[1] < z < scar[2]:
            q = .2 + .26 * math.sin(PI * (z - scar[1]) / (scar[2] - scar[1])) * (1 + .3 * math.sin(i * 1.9))
            cut = -.34 * max(0, 1 - (abs(s) / q) ** 4)
        return 1 + .035 * w * .6 + flare + crack + cut
    rings, wood = [], []
    for i, p in enumerate(P):
        r = at(i / 5)
        ring = []
        for j in range(seg):
            a = 2 * PI * j / seg
            q = r * skin(i, a)
            ring.append(Vector((p.x + q * math.cos(a), p.y + q * math.sin(a), p.z + (1.3 * abs(math.sin(2.5 * a + 1)) * (1 if j % 3 else .5) if i == N - 1 else 0))))
        rings.append(ring)
    e = P[-1]
    rings.append([e + (v - e) * .55 + Vector((0, 0, -.5 * abs(math.sin(j)))) for j, v in enumerate(rings[-1])])
    C.loft(g, "Soot", Matrix(), rings)
    limb(g, "Wood", [e - Vector((0, 0, .8)), e + Vector((.05, 0, .9))], [rs[-1] * .52, rs[-1] * .3], 9, .12, 2, 2, .3, .9)
    inside = [i for i in range(N) if scar[1] + .4 < P[i].z < scar[2] - .4]                   # 벌어진 속살: 결이 진 나무 띠
    band = []
    for i in inside:
        p, r = P[i], at(i / 5)
        z = P[i].z
        q = (.17 + .24 * math.sin(PI * (z - scar[1]) / (scar[2] - scar[1])))
        band.append([Vector((p.x + rr * r * math.cos(scar[0] + u * q), p.y + rr * r * math.sin(scar[0] + u * q), z)) for u, rr in [(k / 5 - 1, .74 + .035 * (k % 2)) for k in range(11)] + [(1, .5), (-1, .5)]])
    if len(band) > 1:
        C.loft(g, "Wood", Matrix(), band)
    for k in range(16):                                                                      # 들떠 일어난 껍질
        z0 = .9 + (pts[-1][2] - 4) * ((k * 7) % 16) / 16
        a = k * 2.4
        if abs((a - scar[0] + PI) % (2 * PI) - PI) < .62:
            continue
        i = min(range(N), key=lambda n: abs(P[n].z - z0))
        p, r = P[i], at(i / 5)
        ln, wd = 1.1 + .35 * (k % 3), .26 + .06 * (k % 3)
        c, s = math.cos(a), math.sin(a)

        def flake(u, v):
            b = a + (u - .5) * wd * 2 / r * (1 - .5 * v)
            o = r * (1.0 + .02 * math.sin(v * 9)) + .06 + .3 * v ** 2.2
            z = z0 + ln * (1 - v) + .12 * math.sin(u * 7 + k)
            c2 = P[min(N - 1, i + 1)].lerp(P[i], .5)
            return (c2.x + o * math.cos(b), c2.y + o * math.sin(b), z)
        W.sheet(g, "Basalt", flake, 4, 5, .07)


def roots(g, rows):
    """뿌리: (방향 각, 길이, 굵기). 줄기에서 이어져 땅으로 파고들고 끝이 갈라진다"""
    for i, (a, ln, r) in enumerate(rows):
        c, s = math.cos(a), math.sin(a)
        b = a + (.35 if i % 2 else -.35)
        p = [(.55 * c, .55 * s, 2.3), (1.5 * c, 1.5 * s, .95), (1.7 * c + (ln - 1.7) * .5 * math.cos(b), 1.7 * s + (ln - 1.7) * .5 * math.sin(b), .3), (ln * math.cos(b * .7 + a * .3), ln * math.sin(b * .7 + a * .3), -.4)]
        limb(g, "Soot", p, [r * .95, r * .92, r * .62, r * .28], 12, .09, i * 1.7, 5, .2)
        m = Vector(p[2])
        d = b + (.8 if i % 2 else -.8)
        limb(g, "Soot", [m - Vector((.3 * c, .3 * s, -.05)), m + Vector((.8 * math.cos(d), .8 * math.sin(d), -.05)), m + Vector((1.7 * math.cos(d), 1.7 * math.sin(d), -.5))], [r * .4, r * .32, r * .16], 8, .08, i, 4)
        if i % 2 == 0:
            on_top(g, p, [r * .95, r * .92, r * .62, r * .28], 1.5, r * .8, 1.3)


def tree_a(g):
    """불탄 고목 가: 두 갈래로 크게 벌린 가지"""
    trunk(g, [(0, 0, -1), (.1, 0, 2.2), (.4, .1, 6.4), (.2, .3, 10.6), (.9, .2, 14.6), (1.5, .1, 18.4)], [1.9, 1.35, 1.15, 1.02, .8, .52], (-1.3, 3, 11))
    roots(g, ((.1, 4.6, .7), (1.5, 3.8, .6), (2.7, 4.4, .66), (4.0, 3.6, .62), (5.3, 4.3, .6)))
    branch(g, [(.1, .2, 10.2), (-2.4, .6, 12.4), (-4.6, .3, 15.6), (-5.0, .7, 19.4)], [.74, .6, .44, .24], ((1.4, (-1, -.4, .3), 2.6), (2.3, (.6, .6, .8), 2.4), (.7, (-.4, 1, .5), 2.0)), ((.6, .8, 2.0), (1.5, .6, 1.8)))
    branch(g, [(.5, .2, 12.2), (2.9, -.6, 13.4), (5.0, -.4, 16.2), (5.4, -1.0, 19.0)], [.66, .54, .38, .22], ((1.3, (1, .3, .2), 2.6), (2.4, (-.5, .3, 1), 2.0), (1.0, (.1, -1, .4), 2.2)), ((.5, .74, 1.9), (1.4, .54, 1.6)))
    branch(g, [(1.1, .2, 15.4), (.2, 2.0, 17.4), (.5, 3.0, 20.2)], [.5, .38, .2], ((1.2, (-1, .3, .5), 2.0),), ((.5, .5, 1.3),))
    branch(g, [(.4, 0, 7.4), (.9, -1.8, 8.2)], [.5, .34])


def tree_b(g):
    """불탄 고목 나: 한쪽으로 기운 줄기, 부러져 늘어진 큰 가지"""
    trunk(g, [(0, 0, -1), (-.1, 0, 2.4), (.5, -.2, 6.0), (1.5, -.1, 9.8), (2.0, .2, 13.4), (1.8, .3, 16.4)], [2.0, 1.4, 1.2, 1.0, .82, .6], (1.7, 2.4, 9.5))
    roots(g, ((.5, 4.0, .62), (1.9, 4.5, .7), (3.2, 5.0, .74), (4.6, 3.9, .6), (5.8, 3.6, .56)))
    branch(g, [(1.6, 0, 10.4), (-.8, .3, 12.0), (-3.2, .9, 12.4), (-5.4, .5, 14.4), (-5.8, .9, 17.4)], [.76, .64, .5, .36, .2], ((1.5, (-.2, 1, .7), 2.4), (2.5, (-.6, -.8, .5), 2.6), (3.4, (.8, .3, .7), 1.9)), ((.6, .8, 1.8), (1.5, .74, 2.0), (2.5, .5, 1.6)))
    branch(g, [(2.0, .2, 13.0), (3.8, .4, 15.2), (4.2, .2, 18.2), (5.0, .5, 20.6)], [.58, .44, .32, .18], ((1.4, (1, -.4, .3), 2.4), (2.2, (-1, .2, .6), 1.8)), ((.5, .56, 1.4),))
    branch(g, [(1.3, -.4, 9.2), (2.2, -2.4, 9.6), (2.7, -3.6, 7.4), (2.5, -4.0, 4.4)], [.6, .5, .34, .16], ((1.4, (.8, -.6, -.4), 1.8),), ((.5, .66, 1.4),))


def tree_c(g):
    """불탄 고목 다: 짧고 굵은 그루, 가지 둘"""
    trunk(g, [(0, 0, -1), (0, 0, 2.6), (-.3, .1, 6.2), (.1, 0, 9.6), (.8, -.2, 12.6)], [2.2, 1.65, 1.42, 1.2, .9], (-1.9, 2, 11))
    roots(g, ((0, 4.8, .8), (1.2, 4.0, .66), (2.4, 4.6, .76), (3.8, 4.2, .7), (5.1, 4.7, .7)))
    branch(g, [(.3, 0, 10.4), (2.6, .5, 13.0), (3.2, .2, 16.4), (4.6, .6, 19.2)], [.82, .64, .46, .24], ((1.3, (1, .5, .2), 2.6), (2.4, (-.7, .2, .8), 2.2), (1.8, (-.3, -1, .4), 2.0)), ((.6, .8, 2.0), (2.4, .4, 1.4)))
    branch(g, [(-.2, .1, 8.0), (-2.6, -.5, 9.8), (-4.0, -.2, 12.8), (-3.7, -.6, 16.0)], [.76, .6, .42, .22], ((1.3, (-1, .4, .4), 2.4), (2.3, (.6, -.7, .7), 2.2)), ((.5, .8, 2.0), (1.4, .56, 1.6)))
    branch(g, [(.0, -.8, 6.4), (.3, -2.6, 7.4), (.1, -3.4, 9.6)], [.56, .42, .24], ((1.4, (1, -.2, .5), 1.6),), ((.5, .56, 1.2),))


# ---------------------------------------------------------------- 큰 것
def tower_faces(g, mats, x0, x1, y0, y1, z0, z1, sides, k0=0, ok=None, ch=1.7, bw=2.7):
    for ax in sides:
        at = {"-y": y0, "+y": y1, "-x": x0, "+x": x1}[ax]
        a, b = (x0, x1) if ax[1] == "y" else (y0, y1)
        face(g, mats, ax, at, a, b, z0, z1, ch, bw, .26, k0 + len(ax) * 3 + (at > 0), ok and (lambda u, z, w, h, ax=ax: ok(ax, u, z, w, h)))


def slit(g, ax, at, a, z, h=3.0, dark="Soot"):
    """활 구멍: 검은 속 + 돌 틀"""
    s = -1 if ax[0] == "-" else 1
    o = at + s * .22

    def b(m, u, zz, w, hh, t):
        bx(g, m, *((u, o) if ax[1] == "y" else (o, u)), zz, *((w, t) if ax[1] == "y" else (t, w)), hh, .03)
    b(dark, a, z, .7, h, .34)
    for q in (-.7, .7):
        b("MarbleDark", a + q, z - .1, .6, h + .3, .7)
    b("MarbleDark", a, z - .5, 2.2, .5, .9)
    b("MarbleDark", a, z + h, 2.2, .6, .9)


def hang(g, x, y, z1, w, h, cloth="Fabric", trim="Bronze", s=-1):
    """벽에 늘어뜨린 깃발(앞 = s*y): 꼭지 달린 청동 봉 · 고리 · 주름진 제비꼬리 천 · 술 · 덧댄 불꽃"""
    F = AT(x, y, z1) @ (Matrix() if s < 0 else RZ(PI))
    for e in (-1, 1):
        W.turn(g, "Bronze", F @ AT(e * (w / 2 + .3), 0, .1) @ RY(PI / 2 * e), [(.1, -.3), (.1, 0), (.19, .04), (.19, .12), (.1, .18), (.2, .34), (.16, .5), (.02, .64)], 14)
    R.seg_cyl(g["Bronze"], F @ Vector((-w / 2 - .3, 0, .1)), F @ Vector((w / 2 + .3, 0, .1)), .1, .1, 12)

    def f(u, v):
        low = h - 1.3 * min(1, 1.0 - abs(2 * u - 1)) - .1
        k = min(1, .25 + v)
        return F @ Vector(((u - .5) * w * (1 - .04 * math.sin(PI * v)), -.12 - .13 * k * (1 + math.sin(u * PI * 7 + .5 * math.sin(v * 4))), -low * v))
    W.sheet(g, cloth, f, 32, 14, .09)
    for a, b in ((.09, .12), (.135, .145), (.8, .83)):
        W.sheet(g, trim, lambda u, v: f(u, a + (b - a) * v), 32, 1, .16)
    W.sheet(g, trim, lambda u, v: f(u, .975 + .025 * v), 32, 1, .14)
    for e in (0, 1):
        W.sheet(g, trim, lambda u, v: f((.015 + .02 * u) if e == 0 else (.965 + .02 * u), v), 1, 14, .14)
    n = round(w * 3)
    for i in range(n):
        p = f((i + .5) / n, 1)
        W.turn(g, trim, AT(*p) @ RX(PI), [(.06, -.08), (.08, .03), (.05, .08), (.08, .26), (.05, .36)], 6)
    for i in range(5):
        W.torus(g, "Bronze", F @ AT(-w / 2 + w * (i + .5) / 5, 0, .06) @ RY(PI / 2), .17, .035, 14, 5)
    q = min(w * .3, h * .16)
    blaze(g, trim, F @ AT(0, -.42, -h * .56) @ RX(PI / 2), q, .12)
    C.wreath(g, trim, F @ AT(0, -.4, -h * .56 + q * .9) @ RX(PI / 2), q * 1.35, 11)


def crenel(g, m, x0, x1, y0, y1, z, sides, n=4, gone=()):
    """총안: sides 마다 n 개. gone = 무너진 번호"""
    k = 0
    for ax in sides:
        a, b = (x0, x1) if ax[1] == "y" else (y0, y1)
        at = {"-y": y0 + .7, "+y": y1 - .7, "-x": x0 + .7, "+x": x1 - .7}[ax]
        for i in range(n):
            u = a + .9 + (b - a - 1.8) * i / (n - 1)
            if k not in gone:
                w = (1.8, 1.3) if ax[1] == "y" else (1.3, 1.8)
                p = (u, at) if ax[1] == "y" else (at, u)
                bx(g, m, *p, z, *w, 2.0, .1)
                bx(g, "Travertine", *p, z + 1.96, w[0] + .3, w[1] + .3, .34, .08)
                if k % 2:
                    ash(g, *p, z + 2.28, w[0] * .8, w[1] * .8, .2)
            k += 1


def gate(g):
    """성문: 쐐기돌 아치(폭 17.2, 꼭대기 20) · 걷어 올린 쇠창살 · 성한 탑(+x = 로블록스 -x) · 무너진 탑(-x) · 깃발"""
    S, D, ZS, RR = ("MarbleDark", "Travertine", "MarbleDark", "MarbleDark"), 5.0, 11.4, 8.6
    top = lambda x: 27.6 if x > -3 else 25.2 if x > -7.5 else 22.4                                     # 왼쪽으로 갈수록 무너졌다
    for s in (-1, 1):
        bx(g, "Brick", s * 10.9, 0, -2, 4.4, 2 * D - .1, 24.0, 0)
        fr(g, "BasaltLight", s * 11.0, 0, -2, 5.4, 2 * D + 2.4, 4.6, 4.9, 2 * D + 1.6)
        bx(g, "MarbleDark", s * 11.0, 0, 2.5, 4.9, 2 * D + 1.3, .5, .1)
        bx(g, "Travertine", s * 10.6, 0, ZS - 1.0, 4.6, 2 * D + 1.2, .9, .12)                          # 아치 받침돌
        face(g, S, "-x" if s > 0 else "+x", s * 8.72, -D + .1, D - .1, 3.0, ZS - 1.0, 1.7, 2.6, .14, 5)
    spandrel(g, "Brick", 0, ZS, RR + 1.0, 21.9, -D + .05, D - .05, 10)
    for x0, x1, z1 in ((-7.4, -3, 25), (-3, 13.1, 27.4)):
        bx(g, "Brick", (x0 + x1) / 2, 0, 21.8, x1 - x0, 2 * D - .5, z1 - 21.8, 0)
    voussoir(g, ("Travertine", "MarbleDark"), 0, ZS, RR, 2.1, -D - .35, D + .35, 13, "Travertine")

    def ok(a, z, w, h):
        if z + h > top(a) + .3:
            return False
        near = min(math.hypot(max(0, abs(a) - w / 2), z + v - ZS) for v in (0, h)) if z + h > ZS else 99
        return near > RR + 1.75 and (abs(a) > RR or z + h > ZS)
    for ax in ("-y", "+y"):
        at = -D if ax == "-y" else D
        for a0, a1 in ((-13, -8.75), (8.75, 13)):
            face(g, S, ax, at, a0, a1, 3.0, 20.9, 2.0, 2.2, .3, 2, ok)
        face(g, S, ax, at, -8.7, 8.7, 13.1, 20.9, 1.3, 1.9, .3, 4, ok)
        face(g, S, ax, at, -13, 13, 21.9, 27.5, 1.85, 3.2, .26, 7, ok)
        s = -1 if ax == "-y" else 1
        for x0, x1 in ((-13.1, -8.2), (-8.1, -2.2), (2.3, 7.6), (7.7, 13.1)):                               # 돌림띠
            bx(g, "Travertine", (x0 + x1) / 2, at + s * .3, 21.0, x1 - x0 - .08, 1.2, .45, .1)
            bx(g, "MarbleDark", (x0 + x1) / 2, at + s * .2, 21.44, x1 - x0 - .08, .9, .5, .06)
        q = [(-1.7, 24.2), (0, 25.6), (1.7, 24.2), (1.3, 21.6), (0, 20.4), (-1.3, 21.6)]                    # 쐐기돌 위 청동 방패 = 여섯모
        loft(g, "Bronze", [[(u * k, at + s * d, 23 + (v - 23) * k) for u, v in q] for k, d in ((1, .2), (1, .75), (.8, .85), (.12, 1.3))])
        for s2, x in ((1, 11.0), (-1, -11.0)):
            hang(g, x, at + s * .75, 17.6, 2.9, 10.5, s=s)
    crenel(g, "MarbleDark", -3, 13, -D, D, 27.5, ("-y", "+y"), 5, (3, 5))
    for x, w, z in ((5, 14, 27.45), (-5.2, 3.6, 25.05), (-10.4, 4.0, 22.05)):
        ash(g, x, .2, z, w, 7, .3)
    for x in range(-5, 6):                                                                                    # 쇠창살
        u = x * 1.36
        z1 = ZS + math.sqrt(RR * RR - u * u) + .3
        z0 = 15.4 + (.5 if x % 2 else 0)
        if z1 - z0 > .6 and x != 3:
            bx(g, "Iron", u, 0, z0, .36, .36, z1 - z0, .04)
            fr(g, "Iron", u, 0, z0 - .9, .06, .06, .92, .42, .42)
    for z in (16.2, 18.0):
        w = math.sqrt(max(0, RR * RR - (z - ZS) ** 2))
        bx(g, "Iron", 0, 0, z, 2 * w, .5, .34, .04)
    # 성한 탑: 가운데 (20, 0), 14 × 14, 높이 31
    x0, x1, y0, y1 = 13.3, 26.7, -6.9, 6.9
    fr(g, "BasaltLight", 20, 0, -2, 15.4, 15.8, 6.2, 14.3, 14.7)
    bx(g, "MarbleDark", 20, 0, 4.1, 14.4, 14.8, .5, .12)
    bx(g, "Brick", 20, 0, 3, 13.3, 13.7, 27, 0)
    holes = {"-y": ((20, 12), (20, 21)), "+y": ((20, 12), (20, 21)), "+x": ((0, 14), (0, 22)), "-x": ()}

    def tok(ax, u, z, w, h):
        if ax == "-x" and z < 26.5 and abs(u) < D + 1:
            return False
        return all(abs(u - a) > w / 2 + .75 or z + h < b - .5 or z > b + 3.6 for a, b in holes[ax])
    tower_faces(g, ("MarbleDark", "MarbleDark", "Travertine", "MarbleDark"), x0, x1, y0, y1, 4.6, 26.2, ("-y", "+y", "+x"), 1, tok, 2.1, 3.4)
    tower_faces(g, ("MarbleDark", "Travertine"), x0, x1, y0, y1, 26.9, 30, ("-y", "+y", "+x", "-x"), 2, tok, 1.5)
    for ax, hs in holes.items():
        for a, b in hs:
            slit(g, ax, {"-y": y0, "+y": y1, "+x": x1}.get(ax, 0), a, b)
    bx(g, "Travertine", 20, 0, 26.2, 14.6, 15.0, .7, .14)
    for i in range(6):                                                                                       # 까치발
        for s in (-1, 1):
            fr(g, "Travertine", 14.4 + 2.25 * i, s * 7.1, 25.4, .7, .5, .85, .7, 1.0, 0, s * .2)
            fr(g, "Travertine", 26.95, -5.6 + 2.25 * i, 25.4, .5, .7, .85, 1.0, .7, .2, 0)
    bx(g, "Travertine", 20, 0, 29.9, 14.6, 15.0, .5, .12)
    crenel(g, "MarbleDark", 12.8, 27.2, -7.4, 7.4, 30.4, ("-y", "+y", "+x", "-x"), 5, (4, 13, 17))
    ash(g, 19.5, .4, 30.35, 10, 10, .4, .1)
    hang(g, 20, y0 - .5, 20, 4.2, 9.5)
    # 무너진 탑: 네 도막이 저마다 다른 높이
    fr(g, "BasaltLight", -20, 0, -2, 15.2, 15.6, 5.0, 14.4, 14.6)
    for a0, a1, b0, b1, z, sides in ((-20, -13.3, -.4, 6.9, 18.6, ("+y", "-x", "-y")), (-20, -13.3, -6.9, -.5, 13.6, ("-y", "-x")), (-26.6, -20, -6.9, 0, 8.8, ("-y", "-x", "+y")), (-26.6, -20, 0, 6.9, 5.4, ("+y", "-x"))):
        bx(g, "Brick", (a0 + a1) / 2, (b0 + b1) / 2, 2.4, a1 - a0 - .1, b1 - b0 - .1, z - 2.6, 0)
        jag = lambda ax, u, zz, w, h, z=z: zz + h < z + 1.3 - 1.6 * ((int(u * 3) * 5) % 4) / 3
        tower_faces(g, ("MarbleDark", "Travertine", "MarbleDark"), a0, a1, b0, b1, 3.0, z + 1.2, sides, int(z), jag, 1.9, 2.8)
        cx, cy = (a0 + a1) / 2, (b0 + b1) / 2
        for i, (dx, dy, w, h) in enumerate(((-1.8, 1.4, 2.4, 1.3), (1.5, -1.5, 2.8, .9), (1.6, 1.7, 2.0, 1.7), (-1.6, -1.6, 2.2, .7))):   # 부서진 속
            fr(g, "Brick" if i % 2 else "MarbleDark", cx + dx, cy + dy, z - .4, w, w * .9, h + .4, w * .7, w * .6, .1, 0, i * .5)
        ash(g, cx, cy, z - .22, 5, 5, .3, .2)
    bar(g, "Wood", (-15, 1, 14.4), (-23.4, 5, 5.0), .8)                                                       # 떨어진 마루 들보
    bar(g, "Wood", (-14, -4, 13.4), (-19.6, -7.8, .2), .7)
    rubble(g, (("MarbleDark", -29.5, -4, 4.2, 3.4, 2.6, .35), ("Travertine", -25, -10, 3.4, 2.6, 1.8, .9), ("MarbleDark", -30, 4, 3.0, 2.4, 1.9, -.35), ("Brick", -17, -9.4, 2.4, 1.8, 1.3, .6), ("MarbleDark", -20.6, -10.4, 1.8, 1.4, 1.0, .2),
               ("Travertine", -17.4, 9.6, 2.8, 2.0, 1.6, .5), ("Brick", -23, 9.4, 1.8, 1.4, 1.0, 1.0), ("MarbleDark", -28, -8, 1.5, 1.2, .8, .7), ("Brick", -28.4, 7.6, 1.6, 1.1, .8, .2), ("MarbleDark", -14.6, -8.6, 1.4, 1.1, .7, .1)))


def arch_column(g, x, y, z, h, whole=True):
    """개선문 붙임기둥: 틀 두른 받침대 + 홈 기둥 + 코린트 머리"""
    s = 1 if y > 0 else -1
    tier(g, "MarbleDark", x, y, -.6, 2.9, 2.4, [(.1, 0), (.1, 1.1), (.02, 1.2), (-.1, 1.3)], [(1, s, 1.3, .16)])
    tier(g, "Marble", x, y, .66, 2.4, 2.1, [(.1, 0), (.12, .08), (0, .24), (0, 1.76), (.1, 1.9), (.12, 2.02)])
    F = AT(x, y, 0) @ (RZ(PI) if s > 0 else Matrix())
    C.frame(g, "Marble", F @ C.front(0, -1.06, 1.66), 1.7, 1.3, .12, .1)
    blaze(g, "Bronze", F @ C.front(0, -1.06, 1.22), .42, .1)
    tier(g, "MarbleDark", x, y, 2.62, 2.5, 2.2, C.cap(.2, .44))
    C.attic(g, "Marble", x, y, 3.04, 1.0, .6, False)
    if not whole:
        shaft(g, "Marble", x, y, 3.62, h - 3.62, .95, .9, 16, 2, True)
        return
    shaft(g, "Marble", x, y, 3.62, h - 1.66 - 3.62, .95, .82, 16, 4)
    C.corinth(g, "Marble", x, y, h - 1.68, .84, 1.7)


def arch_triumph(g):
    """개선문: 세 아치(가운데 폭 10 높이 18, 옆 폭 5 높이 11), 붙임기둥 여덟, 부조판, 부서진 윗단. 폭 38 깊이 10 높이 35"""
    D = 5.0
    M = ("Marble", "MarbleDark", "Marble", "Marble")
    for s in (-1, 1):
        for a, b in ((5, 9.5), (14.5, 19)):
            c = s * (a + b) / 2
            bx(g, "Brick", c, 0, -1, b - a - .1, 2 * D - .1, 24.9, 0)
            bx(g, "MarbleDark", c, 0, -1, b - a + .4, 2 * D + .6, 2.6, .12)
            bx(g, "Marble", c, 0, 1.58, b - a + .3, 2 * D + .4, .4, .1)
            for q, e in ((s * a, -s), (s * b, s)):                                                         # 통로 안벽과 바깥 옆면
                hi = 23.8 if b == 19 and q == s * b else 7.7 if abs(q) > 9 else 12.2
                face(g, M, "+x" if e > 0 else "-x", q - e * .02, -D + .1, D - .1, 2, hi, 2.3, 4.6, .1, int(a), None, .08, 31)
            bx(g, "Marble", c, 0, 12.2 if a == 5 else 7.7, b - a + .24, 2 * D + .5, .8, .1)
        spandrel(g, "Brick", s * 12, 8.5, 2.5 + .7, 23.9, -D + .05, D - .05, 6)
        voussoir(g, ("Marble", "MarbleDark"), s * 12, 8.5, 2.5, 1.2, -D - .25, D + .25, 7, "Bronze")
    spandrel(g, "Brick", 0, 13, 5 + .8, 23.9, -D + .05, D - .05, 8)
    voussoir(g, ("Marble", "MarbleDark"), 0, 13, 5, 1.7, -D - .35, D + .35, 11, "Bronze")

    def ok(a, z, w, h):
        for cx, zs, r, t in ((0, 13, 5, 1.7), (-12, 8.5, 2.5, 1.2), (12, 8.5, 2.5, 1.2)):
            u = max(0, abs(a - cx) - w / 2)
            if (z + h <= zs + .1 and u < r) or (z + h > zs and u < r + t and min(math.hypot(u, z + v - zs) for v in (0, h / 2, h)) < r + t * .8):
                return False
        if 14.4 < z + h / 2 < 21.2 and 9.4 < abs(a) + w / 2 and abs(a) - w / 2 < 14.6:                         # 부조판 자리
            return False
        return True
    for ax in ("-y", "+y"):
        s = -1 if ax == "-y" else 1
        at = s * D
        face(g, M, ax, at, -19, 19, 2, 23.8, 2.18, 3.2, .16, 3, ok, .08, 29)
        for q in (-12, 12):                                                                                   # 부조판: 틀 + 방패·엇갈린 창·투구꽂이
            y = at + s * .1
            bx(g, "MarbleDark", q, y, 14.6, 5.0, .3, 6.6, .02)
            for z in (14.4, 21.0):
                bx(g, "Marble", q, y + s * .2, z, 5.6, .6, .5, .08)
            for e in (-2.55, 2.55):
                bx(g, "Marble", q + e, y + s * .2, 14.8, .5, .56, 6.3, .06)
            F = AT(q, y, 17.9) @ (RZ(PI) if s > 0 else Matrix()) @ RX(PI / 2)
            C.wreath(g, "Marble", F @ AT(0, 0, .16), 1.85, 15)
            W.turn(g, "Bronze", F @ AT(0, 0, .1), [(1.3, 0), (1.34, .1), (1.24, .2), (1.1, .18), (1.0, .26), (.6, .4), (.3, .44)], 32)
            blaze(g, "Gold", F @ AT(0, -.6, .46), .6, .16)
            for u in (-1, 1):
                for v in (-1, 1):
                    rosette(g, "Marble", F @ AT(u * 1.9, v * 2.6, .16), .42, 8)
        for q in (-5.5, 5.5):                                                                                   # 큰 아치 옆 둥근 표: 테 두른 꽃
            F = AT(q, at, 20.6) @ (RZ(PI) if s > 0 else Matrix()) @ RX(PI / 2)
            W.turn(g, "MarbleDark", F, [(1.3, 0), (1.3, .34), (1.2, .42), (1.06, .42), (.96, .3), (.9, .24)], 36)
            rosette(g, "Bronze", F @ AT(0, 0, .22), .82, 9)
        for x in (-17.2, -7.6, 7.6, 17.2):
            whole = not (x == 17.2 and s < 0)
            arch_column(g, x, s * 6.1, 0, 24, whole) if whole else arch_column(g, x, s * 6.1, 0, 12.5, False)
    # 들보: 오른쪽 끝(x > 13)은 떨어져 나갔다
    for a, b in ((-19.2, -6.4), (-6.3, 6.3), (6.4, 13.4)):
        c, w = (a + b) / 2, b - a - .06
        bx(g, "Marble", c, 0, 23.9, w, 2 * D + 1.0, .8, .08)
        bx(g, "MarbleDark", c, 0, 24.68, w, 2 * D + .7, 1.1, .04)
        bx(g, "Marble", c, 0, 25.76, w + .02, 2 * D + 2.0, .5, .1)
        for i in range(round(w / 1.3)):
            for s in (-1, 1):
                if (i * 7 + int(a) + s) % 13 > 2:
                    fr(g, "Marble", a + 1.3 * (i + .5), s * (D + .62), 25.2, .6, .7, .58, .6, .7)
    for x in (-17.2, -7.6, 7.6, 17.2):                                                                          # 기둥 위로 꺾여 나온 들보
        for s in (-1, 1):
            if x < 17 or s > 0:
                bx(g, "Marble", x, s * 6.1, 23.92, 2.7, 2.8, .78, 0)
                bx(g, "MarbleDark", x, s * 6.1, 24.66, 2.5, 2.6, 1.1, 0)
                bx(g, "Marble", x, s * 6.2, 25.72, 3.3, 3.3, .56, .1)
                if x != 7.6:
                    fr(g, "MarbleDark", x, s * 6.1, 26.26, 2.2, 2.2, 1.2, 1.8, 1.8)
                    lathe(g, "Bronze", x, s * 6.1, 27.44, [(.7, 0), (.74, .08), (.5, .2), (.36, .4), (.66, .7), (.94, .95), (.98, 1.08), (.86, 1.08), (.6, .86)], 24)
                    flame(g, x, s * 6.1, 28.3, 1.6, .7, 4, "Bronze")
    for x, z, w in ((14.6, 23.8, 2.6), (16.4, 23.6, 2.2), (18.0, 23.8, 1.8)):
        fr(g, "Brick", x, .4, z, w, 7, 1.5 if x < 16 else .8, w * .7, 5.4)
        ash(g, x, .4, z + (1.44 if x < 16 else .74), w * .7, 5, .3)
    # 윗단: 왼쪽은 온전, 오른쪽으로 층층이 무너짐
    for a, b, h in ((-18, -9.2, 7.6), (-9.2, 3.2, 8.0), (3.2, 7.4, 5.2), (7.4, 11.4, 2.6)):
        c = (a + b) / 2
        bx(g, "Brick", c, 0, 26.2, b - a - .02, 2 * D - .6, h - .2, 0)
        for ax in ("-y", "+y"):
            s = -1 if ax == "-y" else 1
            j = lambda u, z, w, hh, h=h, b=b: b < 4 or z + hh < 26.3 + h - 1.3 * ((int(u * 2) * 3) % 3) / 2
            j2 = (lambda u, z, w, hh, j=j: j(u, z, w, hh) and not (abs(u + 3) < 5.4 and z > 27.2 and z < 32.2))
            face(g, M, ax, s * (D - .3), a, b, 26.3, 26.3 + h, 1.95, 3.0, .16, int(a) % 5, j2, .08, 23)
    face(g, M, "-x", -18, -D + .4, D - .4, 26.3, 33.8, 1.95, 3.0, .16, 2, None, .08)
    for a, b in ((-18.6, -9.3), (-9.2, 1.9)):
        bx(g, "MarbleDark", (a + b) / 2, 0, 33.9 + (.3 if a > -10 else 0), b - a, 2 * D + 1.2, .9, .14)
        ash(g, (a + b) / 2, 0, 34.76 + (.3 if a > -10 else 0), (b - a) * .8, 8, .4)
    for a, b, z in ((3.4, 7.0, 31.3), (7.6, 11.2, 28.7)):
        for i, (dx, dy, w, h) in enumerate(((-.8, 1.8, 2.0, 1.1), (.7, -2, 2.2, .8), (.2, 3.6, 1.8, .6), (-.3, -.2, 1.8, 1.3))):
            fr(g, ("Brick", "Marble", "MarbleDark", "Brick")[i], (a + b) / 2 + dx, dy, z - .2, w, w, h + .2, w * .7, w * .7, 0, 0, i * .4)
    for s in (-1, 1):                                                                                          # 명판: 청동 판에 월계관(글자 없음)
        y = s * (D - .1)
        bx(g, "Bronze", -3, y, 27.6, 9.6, .4, 4.3, .06)
        for z in (27.2, 31.7):
            bx(g, "Marble", -3, y + s * .15, z, 10.6, .7, .5, .08)
        for e in (-5.05, 5.05):
            bx(g, "Marble", -3 + e, y + s * .15, 27.6, .5, .66, 4.2, .06)
        F = AT(-3, y + s * .2, 29.72) @ (RZ(PI) if s > 0 else Matrix()) @ RX(PI / 2)
        C.wreath(g, "Marble", F, 1.5, 13)
        blaze(g, "Marble", F @ AT(0, -.72, 0), .66, .14)
        for e in (-1, 1):
            C.branch(g, "MarbleDark", F @ AT(e * 2.1, -.2, 0) @ (RZ(PI) if e < 0 else Matrix()), 2.2, 9, .5, .06)
    rubble(g, (("Marble", 16.6, -9.8, 3.4, 2.4, 1.9, .3), ("MarbleDark", 20.6, -7.4, 2.4, 2.0, 1.4, .8), ("Marble", 21.6, -2.2, 2.6, 2.2, 1.5, .2), ("Brick", 21.4, 2.6, 1.8, 1.4, 1.0, .5), ("MarbleDark", 19.4, -11.2, 1.6, 1.2, .9, 1.1), ("Marble", -21.4, 4, 1.6, 1.3, .9, .4)))
    drum_piece(g, 22.8, -8.8, 3.6, .9, .92)


def hearth(g):
    """화덕 광장의 큰 화덕: 네모 단 셋 · 아궁이 넷 · 청동 큰 접시 · 네 귀 모루 기둥과 사슬. 폭 34 높이 15"""
    for w, z, h, k in ((17, -1, 2, 0), (13.7, 0, 2, 1), (10.5, 1, 2, 2)):                                       # 단
        bx(g, "Basalt", 0, 0, z, 2 * w - .5, 2 * w - .5, h - .08, 0)
        for ax in ("-y", "+y", "-x", "+x"):
            face(g, ("MarbleDark", "BasaltLight", "MarbleDark"), ax, (w - .25) * (-1 if ax[0] == "-" else 1), -w + .25, w - .25, z + h - 1.1, z + h, 1.1, 3.6, .25, k * 4, None, .12, 37)
        n = 8 - k
        for s in (-1, 1):                                                                                        # 디딤판
            for i in range(n):
                c = -w + 2 * w * (i + .5) / n
                bx(g, "MarbleDark" if (i + k) % 3 else "BasaltLight", c, s * (w - 1.75), z + h - .1, 2 * w / n - .08, 3.3, .14 + .03 * (i % 2), .04)
                if 0 < i < n - 1:
                    bx(g, "MarbleDark" if (i + k) % 3 != 1 else "BasaltLight", s * (w - 1.75), c, z + h - .1, 3.3, 2 * w / n - .08, .14 + .03 * ((i + 1) % 2), .04)
    fr(g, "Basalt", 0, 0, 2.9, 15.6, 15.6, 5.3, 14.4, 14.4)
    for ax in ("-y", "+y", "-x", "+x"):
        s = -1 if ax[0] == "-" else 1

        def fr2(g, m, x, y, z, w, d, h, b):
            fr(g, m, x, y, z, w, d, h * .5, w * .4, d, 0, 0)
            fr(g, m, x, y, z + h * .5, w * .4, d, h * .5, w, d)

        def p(u, o, z, w, t, h, m, b=.06, f=bx):
            f(g, m, *((u, s * o) if ax[1] == "y" else (s * o, u)), z, *((w, t) if ax[1] == "y" else (t, w)), h, b)
        for a0, a1 in ((-7.4, -4.0), (4.0, 7.4)):
            face(g, ("BasaltLight", "Basalt", "BasaltLight"), ax, s * 7.35, a0, a1, 3.1, 8.1, 1.25, 1.8, .4, int(a0) % 7, None, .14)
        p(0, 7.4, 3.2, 6.6, .5, 4.4, "Soot")                                                                         # 아궁이
        for u, z, w, h in ((-2, 3.3, 1.4, 1.2), (-.5, 3.3, 1.6, 1.7), (1.2, 3.3, 1.5, 1.3), (2.3, 3.3, 1, .9)):
            flame(g, *((u, s * 7.72) if ax[1] == "y" else (s * 7.72, u)), z - .1, h * 1.5, w * .62, 4)
            for q in (-.4, .1, .5):
                C.lump(g, "Soot", AT(*((u + q, s * 7.75) if ax[1] == "y" else (s * 7.75, u + q)), 3.35), .34, .3, .24, int(u * 10 + q * 10), 10)
        for u in (-2.6, -1.3, 0, 1.3, 2.6):
            p(u, 7.95, 3.1, .26, .26, 4.0, "Iron", .03)
        p(0, 7.95, 5.0, 6.4, .3, .28, "Iron", .03)
        for u in (-3.6, 3.6):
            p(u, 7.8, 3.0, 1.1, 1.3, 4.4, "MarbleDark", .12)
        p(0, 7.9, 7.3, 9.0, 1.7, 1.0, "Bronze", .14)
        F = RZ({"-y": 0, "+y": PI, "-x": -PI / 2, "+x": PI / 2}[ax])
        for u in (-3.4, -1.7, 0, 1.7, 3.4):
            rosette(g, "Bronze", F @ C.front(u, -8.74, 7.8), .42, 7)
        for i in range(5):                                                                                           # 접시 테: 청동 판과 못
            p(-6.3 + 3.15 * i, 7.9, 10.0, 3.05, 1.2, 2.2, "Bronze", .14)
            C.frame(g, "Bronze", F @ C.front(-6.3 + 3.15 * i, -8.48, 11.1), 2.7, 1.9, .2, .16)
            blaze(g, "Iron", F @ C.front(-6.3 + 3.15 * i, -8.46, 10.42), .66, .14)
        p(0, 7.8, 12.1, 17.0, 1.8, .5, "Bronze", .14)
        p(0, 7.5, 9.4, 15.4, 1.2, .7, "Bronze", .12)
        for u in (-6.6, -4.4, -2.2, 0, 2.2, 4.4, 6.6):                                                              # 전 위의 불꽃 꼭지
            blaze(g, "Bronze", F @ C.front(u, -8.4, 12.5), .5, .2)
            blaze(g, "Bronze", F @ AT(u, -8.4, 12.5) @ RX(PI / 2) @ RY(PI), .5, .2)
    bx(g, "MarbleDark", 0, 0, 8.1, 13.4, 13.4, 1.4, .2)
    bx(g, "Soot", 0, 0, 9.3, 14.4, 14.4, 2.3, .1)
    for i in range(34):                                                                                          # 숯 더미: 가운데가 높다
        a, q = i * 2.4, 6.3 * math.sqrt((i + .5) / 34)
        C.lump(g, "Coal" if i % 3 == 1 else "Soot", AT(q * math.cos(a) * (1.02 if abs(math.cos(2 * a)) > .5 else 1.1), q * math.sin(a), 11.5 + 1.5 * (1 - q / 6.3)), 1.1 + .1 * (i % 4), 1.0, .8 + .1 * (i % 3), i, 14)
    flame(g, 0, .2, 11.9, 7.9, 3.4, 5)                                                                             # 불꽃
    flame(g, 3.1, 1.6, 11.8, 4.7, 1.9, 3)
    flame(g, -3.0, -1.6, 11.8, 5.2, 2.0, 3)
    flame(g, 1.8, -3.4, 11.7, 3.8, 1.6, 3)
    for a, b in (((-5, -3, 12.2), (3.6, 1.2, 14.6)), ((4.8, -4, 12.2), (-2.4, 2.4, 14.4)), ((.6, 5.4, 12), (1.0, -2.6, 14.4))):   # 장작
        limb(g, "WoodDark", [a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 + .12), b], [.6, .56, .48], 14, .07, a[0], 5, .2, cut="Wood")
    for x in (-1, 1):
        for y in (-1, 1):
            h = 13 + (-x + y)                                                                                        # 높이는 옛 귀기둥과 같다(로블록스 x 가 뒤집힘)
            X, Y = x * 12, y * 12
            bx(g, "BasaltLight", X, Y, 1.9, 4.2, 4.2, 1.2, .14)
            fr(g, "Basalt", X, Y, 3.0, 3.5, 3.5, h - 3.2, 3.0, 3.0)
            for z in (4.4, h * .55, h - 1.6):
                bx(g, "Bronze", X, Y, z, 3.7 - .04 * z, 3.7 - .04 * z, .5, .08)
            for s in (-1, 1):
                for o in (-.7, .7):
                    bx(g, "BasaltLight", X + o, Y + s * 1.62, 5.2, .5, .4, h - 7.4, 0)
                    bx(g, "BasaltLight", X + s * 1.62, Y + o, 5.2, .4, .5, h - 7.4, 0)
            fr(g, "Iron", X, Y, h - .25, 2.6, 2.6, .5, 2.2, 2.2)                                                     # 모루 꼴 머리
            bx(g, "Iron", X, Y, h + .2, 4.6, 3.0, 1.1, .2)
            fr(g, "Iron", X - x * 2.7, Y, h + .5, 1.6, 1.8, .7, 2.0, 2.2)
            ash(g, X, Y, h + 1.26, 3.4, 2.2, .24)
            chain(g, "Iron", (X - x * 1.6, Y - y * 1.6, h - .6), (X - x * 4.6, Y - y * 4.6, 11.9), 1.2, .8, .13)
    ash(g, -9, -15.2, 1.05, 6, 1.6, .2)
    ash(g, 15.2, 5, 1.05, 1.6, 7, .2)
    ash(g, 6, 12, 2.06, 6, 1.4, .18)


def fountain(g):
    """물 나오는 분수: 둥근 못(틀 판·월계 새김) · 조개 골 접시 둘 · 청동 잎 물부리 넷과 물줄기. 지름 13 높이 9"""
    N = 48
    lathe(g, "BasaltLight", 0, 0, -.6, [(6.9, 0), (6.95, .1), (6.95, .9), (6.85, 1.02), (6.6, 1.12)], N)
    lathe(g, "Marble", 0, 0, .4, [(6.5, 0), (6.52, .16), (6.4, .24), (6.22, .3), (6.2, 1.36), (6.3, 1.44), (6.42, 1.5), (6.42, 1.58)] + [(5.4, 1.58), (5.4, .1)], N)
    for k in range(12):                                                                      # 갓돌 열두 장. 하나는 깨졌다
        a0, a1 = 2 * PI * k / 12 + .006, 2 * PI * (k + 1) / 12 - .006
        prof = [(5.24, 1.98), (6.44, 1.98), (6.56, 2.06), (6.6, 2.16), (6.6, 2.3), (6.52, 2.4), (6.36, 2.44), (5.4, 2.44), (5.26, 2.38), (5.22, 2.26)]
        old = mark(g, "MarbleDark")
        C.loft(g, "MarbleDark", Matrix(), [[Vector((r * math.cos(a0 + (a1 - a0) * i / 5), r * math.sin(a0 + (a1 - a0) * i / 5), z)) for r, z in prof] for i in range(6)])
        if k in (3, 7, 10):
            a = a1 if k != 7 else a0
            q = 1 if k != 7 else -1
            no = Vector((math.cos(a) - q * math.sin(a), math.sin(a) + q * math.cos(a), 1.1)).normalized()
            chip(g, "MarbleDark", old, [(Vector((6.6 * math.cos(a), 6.6 * math.sin(a), 2.44)) - no * (.8 if k == 3 else .22), no)])
    for k in range(12):                                                                      # 옆면: 귀 기둥과 틀 판, 번갈아 불꽃·꽃
        b, am = 2 * PI * k / 12, 2 * PI * (k + .5) / 12
        F = RZ(b + PI / 2)
        tier(g, "Marble", *(F @ Vector((0, -6.2, .5))), .62, .5, [(.06, 0), (.06, .14), (0, .22), (0, 1.2), (.05, 1.28), (.05, 1.42)], (), b + PI / 2)
        M = RZ(am + PI / 2) @ C.front(0, -6.14, 1.25)
        C.frame(g, "Marble", M, 2.1, .86, .1, .1)
        blaze(g, "Bronze", M @ AT(0, -.34, .02), .34, .09) if k % 3 == 0 else rosette(g, "Marble", M @ AT(0, 0, .02), .32)
    lathe(g, "HotWater", 0, 0, .7, [(5.44, 0), (5.44, .84), (4.9, .87), (4.4, .84), (3.6, .88), (2.6, .85), (1.5, .89)], N)
    for r, k in ((3.95, 1), (3.95, .55)):
        for i in range(4):
            a = PI / 2 * i + PI / 4
            W.torus(g, "HotWater", AT(r * math.cos(a), r * math.sin(a), 1.56), .8 * k, .05, 24, 6)
    tier(g, "MarbleDark", 0, 0, .6, 2.7, 2.7, [(.12, 0), (.12, .6), (0, .72), (0, 1.2), (.1, 1.28), (.12, 1.4), (.02, 1.5)], [(1, -1, 1.5, .16)], PI / 4)
    for k in range(4):                                                                       # 물부리: 잎에 싸여 소용돌이로 말린 청동 관
        a = PI / 2 * k + PI / 4
        F = RZ(a)
        P = C.curve([(.9, 0, 2.3), (1.5, 0, 2.5), (2.0, 0, 3.02), (2.5, 0, 3.05), (2.75, 0, 2.72)], 5)
        C.tube(g, "Bronze", F, P, .24, .15, 14)
        W.turn(g, "Bronze", F @ AT(2.74, 0, 2.74) @ RY(PI - .35), [(.13, -.1), (.22, -.04), (.25, .05), (.2, .1), (.13, .06)], 16)
        W.turn(g, "Bronze", F @ AT(1.42, 0, 2.44) @ RY(.75), [(.24, 0), (.4, .04), (.42, .12), (.26, .18)], 18)
        for e in (-1, 1):
            C.acanthus(g, "Bronze", F @ AT(1.4, e * .16, 2.4) @ RZ(PI / 2) @ RX(PI / 2 - .5) @ RZ(e * .3), 1.0, .5, .6, .04, 7, 7)
            C.tube(g, "Bronze", F @ AT(1.66, e * .3, 2.4) @ RX(PI / 2), C.spiral(.32, .06, 1.6, 22, PI / 2), .06, .035, 6)
        J = C.curve([(2.78, 0, 2.68), (3.15, 0, 2.5), (3.55, 0, 2.12), (3.82, 0, 1.5)], 5)
        for j in range(3):                                                                   # 세 가닥으로 꼬인 물줄기
            C.tube(g, "HotWater", F, [(p.x, .07 * math.cos(j * 2.1 + i * .5), p.z + .07 * math.sin(j * 2.1 + i * .5)) for i, p in enumerate(J)], .09, .13, 8)
        for j in range(7):
            b = 2 * PI * j / 7
            ball(g, "HotWater", *(F @ Vector((3.84 + .34 * math.cos(b), .34 * math.sin(b), 1.7 + .12 * (j % 3)))), .09, seg=8)
    lathe(g, "Marble", 0, 0, 2.05, [(1.1, 0), (1.12, .1), (1.0, .2), (.78, .32), (.74, .42), (.86, .5), (.84, .6), (.6, .7)], 32)
    C.fluted(g, "Marble", 0, 0, 2.7, 4.5, .66, .56, 14)
    lathe(g, "Marble", 0, 0, 4.42, [(.56, 0), (.7, .08), (.7, .18), (.6, .26), (.8, .4)], 32)

    def dish(z, r, h, m, ribs):                                                              # 조개처럼 골이 진 접시
        seg = ribs * 4
        pr = [(.26, 0), (.4, .1), (.68, .26), (.88, .5), (.97, .76), (1.02, .84), (1.03, .92), (1.0, 1), (.93, .98), (.86, .78), (.66, .52), (.3, .36)]
        C.loft(g, m, AT(0, 0, z), [[(r * q * (1 + (.045 * math.cos(2 * PI * i / 4) * min(1, q * 1.4) if 0 < n < 5 else .018 * math.cos(2 * PI * i / 4))) * math.cos(2 * PI * i / seg), r * q * (1 + (.045 * math.cos(2 * PI * i / 4) * min(1, q * 1.4) if 0 < n < 5 else .018 * math.cos(2 * PI * i / 4))) * math.sin(2 * PI * i / seg), h * u) for i in range(seg)] for n, (q, u) in enumerate(pr)])
    dish(4.7, 3.08, 1.58, "MarbleDark", 20)
    lathe(g, "HotWater", 0, 0, 5.7, [(2.4, 0), (2.76, .44), (2.2, .47), (1.2, .45), (.5, .5)], 40)
    for k in range(6):                                                                       # 접시에서 넘쳐 흐르는 물: 얇은 폭포 장막
        a = PI / 3 * k + .26
        P = C.curve([(2.8, 0, 6.12), (3.14, 0, 6.3), (3.36, 0, 6.02), (3.66, 0, 4.9), (3.88, 0, 3.4), (4.02, 0, 1.5)], 4)
        W.sheet(g, "HotWater", lambda u, v: RZ(a) @ Vector((P[round(v * (len(P) - 1))].x + .05 * math.cos(u * 9 + v * 6), (u - .5) * (.62 - .34 * v + .1 * math.sin(v * 9)), P[round(v * (len(P) - 1))].z)), 6, len(P) - 1, .05)
        W.torus(g, "HotWater", AT(4.02 * math.cos(a), 4.02 * math.sin(a), 1.57), .4, .05, 18, 6)
    lathe(g, "Marble", 0, 0, 5.9, [(.62, 0), (.64, .1), (.46, .24), (.36, .5), (.44, .8), (.46, 1.0), (.34, 1.24), (.3, 1.42), (.42, 1.5), (.42, 1.6), (.3, 1.68)], 28)
    for i in range(8):
        C.acanthus(g, "Marble", RZ(PI / 4 * i) @ AT(0, -.36, 6.42) @ RX(PI / 2), .66, .34, .5, .03, 6, 5)
    dish(7.45, 1.3, .9, "Bronze", 12)
    lathe(g, "HotWater", 0, 0, 8.0, [(.9, 0), (1.12, .24), (.6, .27), (.3, .3)], 28)
    for i in range(5):                                                                       # 꼭대기 물꽃
        a = 2 * PI * i / 5
        c, s = math.cos(a), math.sin(a)
        C.tube(g, "HotWater", Matrix(), C.curve([(0, 0, 8.2), (.08 * c, .08 * s, 8.75), (.3 * c, .3 * s, 9.05), (.6 * c, .6 * s, 8.9), (.82 * c, .82 * s, 8.3)], 4), .1, .05, 8)
    C.tube(g, "HotWater", Matrix(), C.curve([(0, 0, 8.1), (.02, 0, 8.7), (0, .02, 9.25)], 4), .16, .06, 10)
    for k, (a, w) in enumerate(((.5, 1.4), (2.6, 1.1), (4.4, 1.6))):
        ash(g, 6.0 * math.cos(a), 6.0 * math.sin(a), 2.42, .7, w, .1, a)
    rubble(g, (("Marble", -3.7, 6.7, 1.5, .9, .7, .6), ("MarbleDark", -5.2, 6.2, .9, .7, .4, 1.1)))
    g["Vent"].box(0, 0, 8.6, .6, .6, .6)


def flame_column(g):
    """승전 기둥(2026-12-23 옛 Victory_Column 의 청동 상을 없애고 다시): 세 단 받침 · 떡갈 고리 · 불꽃 띠가 감아 오르는 기둥 · 불 그릇. 높이 46"""
    for w, z, h, m in ((12.4, -1, 1.7, "Basalt"), (11, .68, .8, "MarbleDark"), (9.8, 1.46, .7, "Marble")):
        bx(g, m, 0, 0, z, w, w, h, .16)
    bx(g, "Marble", 0, 0, 2.1, 8.2, 8.2, 5.2, .1)
    for ax in range(4):
        c, s = round(math.cos(PI / 2 * ax)), round(math.sin(PI / 2 * ax))
        at = lambda u, o, z: (u * c - o * s, u * s + o * c, z)
        q = lambda w, t: (w, t) if c else (t, w)
        bx(g, "MarbleDark", *at(0, -4.12, 2.75), *q(6.6, .2), 3.7, .04)
        for z in (2.6, 6.35):
            bx(g, "Marble", *at(0, -4.2, z), *q(7.2, .4), .3, .06)
        for e in (-1, 1):
            bx(g, "Marble", *at(e * 3.4, -4.2, 2.9), *q(.34, .4), 3.5, .05)
            p, q2 = Vector(at(e * 1.5, -4.3, 2.95)), Vector(at(e * 2.5, -4.3, 5.7))                                     # 기댄 횃불
            C.tube(g, "Bronze", Matrix(), [p.lerp(q2, t / 6) for t in range(7)], .1, .17, 10)
            for t in (.1, .5, .92):
                W.torus(g, "Bronze", AT(*p.lerp(q2, t)) @ (q2 - p).to_track_quat("Z", "Y").to_matrix().to_4x4(), .13 + .07 * t, .045, 14, 6)
            blaze(g, "Gold", RZ(PI / 2 * ax) @ C.front(e * 2.52, -4.22, 5.66), .3, .12)
        C.wreath(g, "Bronze", RZ(PI / 2 * ax) @ C.front(0, -4.24, 4.55), 1.2, 13)
        blaze(g, "Bronze", RZ(PI / 2 * ax) @ C.front(0, -4.24, 3.95), .62, .12)
    for w, z, h, m in ((9.0, 7.2, .5, "MarbleDark"), (8.4, 7.66, .5, "Marble")):
        bx(g, m, 0, 0, z, w, w, h, .12)
    lathe(g, "Marble", 0, 0, 8.1, [(3.7, 0), (3.95, .3), (3.95, .7), (3.6, .95), (3.2, 1.1), (3.2, 1.3), (3.45, 1.5), (3.45, 1.8), (3.0, 2.1)], 32)
    n, z0, H = 9, 10.2, 26.4                                                                                              # 몸: 북 아홉, 이음매마다 가는 골
    for k in range(n):
        a, b = 2.86 - .5 * k / n, 2.86 - .5 * (k + 1) / n
        lathe(g, "Marble" if k % 3 != 1 else "Travertine", 0, 0, z0 + H * k / n, [(a - .07, 0), (a, .07), (b, H / n - .07), (b - .07, H / n)], 32)
    T, N = 6.2, 210                                                                                                       # 감아 오르는 띠와 불꽃 무늬
    P = lambda t, o=0.0, dz=0.0: ((2.9 - .5 * t + o) * math.cos(2 * PI * T * t), (2.9 - .5 * t + o) * math.sin(2 * PI * T * t), z0 + .5 + (H - 2.6) * t + dz)
    for k in range(N):
        a, b = k / N, (k + 1.06) / N
        for dz in (0, 1.72):
            bar(g, "MarbleDark", P(a, .04, dz), P(b, .04, dz), .26, .22)
        if k % 5 == 1:
            bar(g, "Bronze", P(a, .06, .3), P(a + .7 / N, .06, 1.42), .3, .16)
            bar(g, "Bronze", P(a + 1.2 / N, .06, .3), P(a + .9 / N, .06, 1.0), .24, .14)
            bar(g, "Bronze", P(a + 2.6 / N, .05, .34), P(a + 3.6 / N, .05, .78), .22, .12)
    z = z0 + H
    lathe(g, "Marble", 0, 0, z, [(2.36, 0), (2.6, .2), (2.6, .45), (2.4, .6), (2.7, 1.1), (3.7, 1.9)], 32)
    for k in range(20):
        a = 2 * PI * k / 20
        fr(g, "Marble", 3.0 * math.cos(a), 3.0 * math.sin(a), z + 1.05, .5, .66, .8, .4, .8, .3, 0, a)
    for w, dz, h, m in ((7.4, 1.86, .6, "MarbleDark"), (8.2, 2.42, .7, "Marble")):
        bx(g, m, 0, 0, z + dz, w, w, h, .14)
    lathe(g, "Bronze", 0, 0, z + 3.1, [(1.9, 0), (2.0, .25), (1.2, .6), (.75, 1.2), (.7, 1.7), (1.0, 1.95), (1.9, 2.5), (3.0, 3.5), (3.35, 4.4), (3.4, 4.8), (3.0, 4.8), (2.5, 4.0)], 28)
    for k in range(14):
        a = 2 * PI * k / 14
        bar(g, "Gold", (1.5 * math.cos(a), 1.5 * math.sin(a), z + 5.35), (3.12 * math.cos(a), 3.12 * math.sin(a), z + 6.9), .26, .16)
    lathe(g, "Soot", 0, 0, z + 7.3, [(2.7, 0), (2.2, .4), (.8, .8), (.1, .9)], 20)
    for i in range(22):
        a, q = i * 2.4, 2.5 * math.sqrt((i + .5) / 22)
        C.lump(g, "Coal" if i % 3 == 1 else "Soot", AT(q * math.cos(a), q * math.sin(a), z + 7.6 + .7 * (1 - q / 2.5)), .5, .45, .4, i, 12)
    flame(g, 0, 0, z + 7.8, 5.5, 2.2, 5, "Glow")
    flame(g, 1.2, .5, z + 7.7, 3.5, 1.2, 3, "Glow")
    flame(g, -1.1, -.6, z + 7.7, 3.8, 1.3, 3, "Glow")
    g["LampPt"].box(0, 0, z + 10, .6, .6, .6)
    ash(g, 3.4, -3.2, 2.12, 2.0, 1.4, .2, .4)
    rubble(g, (("Marble", 6.2, 3.4, 0, 1.2, .9, .4), ("MarbleDark", -6.0, -4.4, 0, 1.0, .7, 1.1)))


def well(g):
    """우물: 둥근 막돌 테와 갓돌 · 통나무 틀 · 기와 지붕 · 물레와 두레박. 지름 6 높이 9"""
    P = lambda r, a, z: Vector((r * math.cos(a), r * math.sin(a), z))
    lathe(g, "BasaltLight", 0, 0, -.6, [(3.95, 0), (3.98, .1), (3.98, .84), (3.88, .94), (3.6, 1.0)], 36)
    lathe(g, "Soot", 0, 0, .3, [(2.68, 0), (2.68, 1.9), (2.06, 1.9), (2.06, .1)], 32)
    k = 0
    for row, (z0, z1, n) in enumerate(((.4, .98, 13), (1.0, 1.6, 12), (1.62, 2.2, 13))):     # 둥글린 막돌 세 줄
        for i in range(n):
            j = .07 * math.sin(k * 2.7)
            a0, a1 = 2 * PI * (i + .5 * (row % 2) + j) / n + .012, 2 * PI * (i + 1 + .5 * (row % 2) + .07 * math.sin((k + 1 if i < n - 1 else k + 1 - n) * 2.7)) / n - .012
            r = 2.8 + .05 * math.sin(k * 1.9)
            am = (a0 + a1) / 2
            rings = []
            for rr, q in ((2.5, 1), (r - .08, 1), (r, .86), (r + .04, .5)):
                ring = []
                for u, v in ((-1, -.7), (-.75, -1), (0, -1), (.75, -1), (1, -.7), (1, .7), (.75, 1), (0, 1), (-.75, 1), (-1, .7)):
                    ring.append(P(rr, am + u * q * (a1 - a0) / 2, (z0 + z1) / 2 + v * q * (z1 - z0) / 2))
                rings.append(ring)
            C.loft(g, ("MarbleDark", "BasaltLight", "MarbleDark", "Travertine")[(k * 3 + row) % 4], Matrix(), rings)
            k += 1
    for i in range(9):                                                                       # 갓돌 아홉
        a0, a1 = 2 * PI * i / 9 + .01, 2 * PI * (i + 1) / 9 - .01
        prof = [(1.98, 0), (2.94, 0), (3.05, .07), (3.08, .18), (3.05, .32), (2.94, .41), (2.12, .42), (2.0, .35), (1.96, .2)]
        old = mark(g, "Marble")
        C.loft(g, "Marble", Matrix(), [[P(r, a0 + (a1 - a0) * t / 5, 2.2 + z - .02 * (i % 2)) for r, z in prof] for t in range(6)])
        if i % 3 == 1:
            no = (P(1, a0, 0) + Vector((math.sin(a0), -math.cos(a0), .9))).normalized()
            chip(g, "Marble", old, [(P(3.08, a0, 2.62) - no * (.2 + .05 * i), no)])
    lathe(g, "HotWater", 0, 0, .6, [(2.08, 0), (2.08, .5), (1.2, .54), (.4, .5)], 32)
    for s in (-1, 1):
        limb(g, "Wood", [(s * 3.2, 0, -.2), (s * 3.0, 0, 3), (s * 2.7, 0, 7.6)], [.27, .25, .22], 14, .035, s, 4)
        limb(g, "Wood", [(s * 3.35, 1.5, -.1), (s * 3.1, .8, 2.6), (s * 2.88, .12, 5.0)], [.18, .17, .15], 11, .035, s + 2, 4, cut="WoodLight")
        lash(g, (s * 2.88, .02, 4.96), (0, 0, 1), .27, 5, .05)
        for z in (2.7, 5.9):
            W.torus(g, "Iron", AT(s * (3.2 - .066 * z), 0, z) @ SC(1, 1, 2.4), .27, .05, 20, 6)
        limb(g, "Wood", [(s * 2.75, -2.35, 6.98), (s * 2.75, 0, 8.36)], [.15, .15], 9, .03, s, 3, cut="WoodLight")
        limb(g, "Wood", [(s * 2.75, 2.35, 6.98), (s * 2.75, 0, 8.36)], [.15, .15], 9, .03, s + 1, 3, cut="WoodLight")
    limb(g, "Wood", [(-3.5, 0, 7.5), (0, 0, 7.44), (3.5, 0, 7.5)], [.25, .25, .25], 14, .03, 5, 4, cut="WoodLight")
    for s in (-1, 1):                                                                        # 기와: 암키와 위 수키와, 줄마다 겹친다
        sl = math.atan2(1.5, 2.4)
        for i in range(9):
            x = -3.7 + 7.4 * i / 8
            for j in range(4):
                d = 2.55 - .72 * j
                M = AT(x, s * d, 8.6 - d * .625) @ RZ(PI if s > 0 else 0) @ RX(sl)            # y+ = 위로
                w = .4
                W.sheet(g, "Tile", lambda u, v: M @ Vector(((u - .5) * 2 * w, v * .84, .02 + .1 * (2 * u - 1) ** 2 + .05 * (1 - v))), 4, 1, .05)
                if i < 8:
                    C.loft(g, "Tile", M @ AT(.4625, 0, .06), [[(r * math.cos(PI * q / 6), y, h + r * math.sin(PI * q / 6)) for q in range(7)] for y, r, h in ((-.04, .15, .05), (.84, .125, 0))])
    for i in range(10):
        x = -4.05 + .9 * i
        C.loft(g, "Tile", AT(x, 0, 8.52) @ RZ(PI / 2) @ RX(0), [[(r * math.cos(PI * q / 8), y, r * math.sin(PI * q / 8)) for q in range(9)] for y, r in ((-.06, .3), (.04, .3), (.05, .26), (.9, .23))]) if x < 3.9 else None
    W.turn(g, "Wood", AT(0, 0, 6.2) @ RY(PI / 2), [(.09, -2.6), (.09, -1.0), (.36, -.98), (.36, -.86), (.22, -.84), (.22, .84), (.36, .86), (.36, .98), (.09, 1.0), (.09, 2.6)], 20)       # 물레
    for i in range(9):
        W.torus(g, "Straw", AT(-.62 + .15 * i, 0, 6.2) @ RY(PI / 2), .27, .07, 18, 6)
    C.tube(g, "Iron", Matrix(), C.curve([(2.55, 0, 6.2), (3.3, 0, 6.2), (3.45, -.12, 6.1), (3.5, -.6, 5.7), (3.6, -.72, 5.62), (4.1, -.72, 5.62)], 4), .06, .06, 8)
    W.turn(g, "WoodLight", AT(3.62, -.72, 5.62) @ RY(PI / 2), [(.07, 0), (.1, .1), (.1, .36), (.07, .46)], 12)
    C.tube(g, "Straw", Matrix(), W.sag((.0, -.33, 6.2), (0, -.33, 3.5), 0, 6), .05, .05, 6)
    W.bucket(g, 0, -.33, 2.42, 1.12, None)
    W.bucket(g, 3.4, -2.6, 0, 1.1, "HotWater")
    C.tube(g, "Straw", Matrix(), C.curve([(3.0, -2.0, .06), (2.5, -2.6, .06), (3.0, -3.4, .06), (4.0, -3.5, .06), (4.4, -2.9, .06)], 5), .06, .06, 6)
    ash(g, -1.7, -1.8, 2.6, 1.2, .5, .1, .8)


def bollard(g):
    """배 묶는 돌: 버섯꼴 둥근 몸 · 쇠고리 · 감긴 밧줄. 높이 3"""
    tier(g, "MarbleDark", 0, 0, -.4, 2.8, 2.8, [(0, 0), (.06, .06), (.06, .62), (0, .74), (-.1, .8)], [(1, -1, .8, .3), (-1, 1, .8, .16)])
    old = mark(g, "Basalt")
    lathe(g, "Basalt", 0, 0, .36, [(1.16, 0), (1.18, .1), (1.06, .22), (.92, .5), (.87, .9), (.87, 1.5), (.98, 1.72), (1.24, 1.88), (1.38, 2.06), (1.4, 2.26), (1.3, 2.46), (1.0, 2.62), (.5, 2.7)], 32)
    chip(g, "Basalt", old, [(Vector((.95, .8, 2.7)), Vector((.8, .6, .9)))])
    lathe(g, "Iron", 0, 0, 2.02, [(.93, -.06), (1.04, -.02), (1.04, .0), (.95, .03)], 28)
    for i in range(6):
        W.torus(g, "Straw", AT(.02 * math.sin(i * 2), .02 * math.cos(i * 3), .92 + .17 * i) @ RX(.05 * math.sin(i * 1.7)) @ RY(.04 * math.cos(i * 2.3)), .97, .1, 30, 8)
    C.tube(g, "Straw", Matrix(), C.curve([(.9, -.45, 1.3), (1.35, -.75, .9), (1.85, -1.1, .3), (2.2, -1.5, .1), (2.1, -2.2, .1), (1.4, -2.4, .1), (.7, -2.2, .1)], 6), .1, .1, 8)
    lash(g, (.8, -2.23, .1), (-1, .3, 0), .09, 3, .05, "Leather")
    W.turn(g, "Iron", AT(-.88, 0, .98) @ RY(-PI / 2), [(.24, 0), (.26, .06), (.16, .1), (.1, .22)], 14)
    W.torus(g, "Iron", AT(-1.12, 0, .64) @ RY(.2) @ RX(PI / 2) @ RY(PI / 2 - .3), .36, .07, 22, 8)


def beacon(g):
    """봉화탑: 벽돌 세 층·귀돌·활창·돌림띠, 쇠 바구니 화로. 폭 22 높이 45"""
    layers = ((4, 20, 8.1, 1), (22.6, 37, 6.5, 2))
    fr(g, "BasaltLight", 0, 0, -3, 22.4, 22.4, 4.2, 21, 21)
    fr(g, "MarbleDark", 0, 0, 1.1, 20.2, 20.2, 1.6, 19.2, 19.2)
    bx(g, "Travertine", 0, 0, 2.6, 18.6, 18.6, 1.4, .2)
    for z0, z1, w, k in layers:
        bx(g, "Brick", 0, 0, z0 - .6, 2 * w, 2 * w, z1 - z0 + 1.2, 0)
        for ax in ("-y", "+y", "-x", "+x"):
            s = -1 if ax[0] == "-" else 1
            hole = [(0, 9.4 if k == 1 else 26.6, 3.4)]
            if k == 1 and ax == "-y":
                hole = [(0, 15.4, 3.2), (0, 3, 9.4)]

            def ok(a, z, u, h, hole=hole, w=w):
                v = int(a * 7 + z * 11) % 5
                return abs(a) > w - 2.6 or (v == 0 and all(abs(a - x) > u / 2 + (3.6 if hh > 5 else 1.4) or z + h < b - .6 or z > b + hh + .8 for x, b, hh in hole))
            face(g, ("MarbleDark", "Travertine", "MarbleDark"), ax, s * w, -w, w, z0, z1, 1.35, 2.1, .3, k * 3 + s, ok, .1, 61)
            for x, b, hh in hole:
                if hh < 5:
                    slit(g, ax, s * w, x, b, hh, "Iron")
            for q in range(3):                                                                                              # 벽돌 띠(벽돌 켜 사이 붉은 줄)
                z = z0 + (z1 - z0) * (q + 1) / 4 + .1
                f = (0, s * w) if ax[1] == "y" else (s * w, 0)
                if not any(b - 1 < z < b + hh + 1 for _, b, hh in hole):
                    bx(g, "Travertine", *f, z, *((2 * w - 5.2, .3) if ax[1] == "y" else (.3, 2 * w - 5.2)), .5, .04)
        for t, (o, h, m) in enumerate(((.7, .6, "Travertine"), (1.3, .7, "MarbleDark"), (1.9, .7, "Travertine"))):
            bx(g, m, 0, 0, z1 + .02 + .58 * t, 2 * (w + o), 2 * (w + o), h, .14)
        n = 7
        for s in (-1, 1):
            for i in range(n):
                u = -w + .6 + (2 * w - 1.2) * i / (n - 1)
                fr(g, "Travertine", u, s * (w + .36), z1 - .9, .7, .6, .95, .7, 1.2, 0, s * .2)
                fr(g, "Travertine", s * (w + .36), u, z1 - .9, .6, .7, .95, 1.2, .7, s * .2, 0)
    y = -8.4                                                                                                                 # 문: 널문·쇠띠·돌 아치
    bx(g, "Iron", 0, y, 3.6, 5.4, .8, 8.4, 0)
    for i in range(5):
        bx(g, "Wood", -2.0 + i, y - .4 - .08 * (i % 2), 3.9, .9, .3, 7.4, .06)
    for z in (5, 9.4):
        bx(g, "Iron", 0, y - .6, z, 4.8, .2, .4, .03)
    bar(g, "Iron", (1.5, y - .7, 7.6), (1.5, y - .7, 6.9), .2)
    for s in (-1, 1):
        for i in range(5):
            bx(g, "Travertine" if i % 2 else "MarbleDark", s * 3.1, y - .1, 3.9 + 1.5 * i, 1.2 + .3 * (i % 2), 1.4, 1.46, .1)
    voussoir(g, ("Travertine", "MarbleDark"), 0, 10.6, 2.5, 1.3, y - .7, y + .5, 7, "Bronze")
    spandrel(g, "Iron", 0, 10.6, .1, 13.0, y - .2, y + .3, 1)
    bx(g, "Bronze", 0, y - .3, 11.3, 3.6, .3, 1.4, .1)
    bx(g, "MarbleDark", 0, -10.6, 2.0, 7, 3.0, 1.0, .14)
    hang(g, 0, -7.2, 35.6, 5.2, 12)
    for x in (-1, 1):                                                                                                        # 위층 난간
        for t in (-1, 1):
            fr(g, "BasaltLight", x * 7.5, t * 7.5, 38.8, 1.7, 1.7, 4.4, 1.3, 1.3)
            bx(g, "Bronze", x * 7.5, t * 7.5, 43.0, 1.8, 1.8, .4, .08)
            fr(g, "Bronze", x * 7.5, t * 7.5, 43.38, 1.1, 1.1, 1.0, .1, .1)
            bar(g, "Iron", (x * 4.2, t * 4.2, 39), (x * 5.0, t * 5.0, 43.6), .5)
        for z in (40.6, 42.4):
            bar(g, "Iron", (-7.5, x * 7.5, z), (7.5, x * 7.5, z), .26)
            bar(g, "Iron", (x * 7.5, -7.5, z), (x * 7.5, 7.5, z), .26)
        for i in range(9):
            u = -6.2 + 1.55 * i
            bx(g, "Iron", u, x * 7.5, 38.9, .2, .2, 3.6, 0)
            bx(g, "Iron", x * 7.5, u, 38.9, .2, .2, 3.6, 0)
    fr(g, "Bronze", 0, 0, 38.8, 5.6, 5.6, 1.6, 4.2, 4.2)                                                                       # 화로
    fr(g, "Bronze", 0, 0, 40.3, 4.4, 4.4, 2.6, 8.4, 8.4)
    for s in (-1, 1):
        bx(g, "Bronze", 0, s * 4.4, 42.8, 9.8, 1.0, 1.0, .12)
        bx(g, "Bronze", s * 4.4, 0, 42.8, 1.0, 7.8, 1.0, .12)
        for i in range(5):
            fr(g, "Bronze", -3.8 + 1.9 * i, s * 4.6, 43.7, .5, .4, 1.0, .1, .1, 0, s * .4)
            fr(g, "Bronze", s * 4.6, -3.8 + 1.9 * i, 43.7, .4, .5, 1.0, .1, .1, s * .4, 0)
    bx(g, "Iron", 0, 0, 42.4, 7.9, 7.9, 1.0, .1)
    for i in range(24):
        a, q = i * 2.4, 3.7 * math.sqrt((i + .5) / 24)
        C.lump(g, "Coal" if i % 3 == 1 else "Soot", AT(q * math.cos(a), q * math.sin(a), 43.4 + .9 * (1 - q / 3.7)), .8, .72, .6 + .08 * (i % 3), i, 12)
    flame(g, 0, 0, 43.9, 6.7, 2.7, 5)
    flame(g, 1.8, 1.0, 43.8, 4.2, 1.5, 3)
    flame(g, -1.7, -1.1, 43.8, 4.0, 1.5, 3)
    rubble(g, (("MarbleDark", -13, 3, 4.6, 3.8, 2.3, .35), ("Travertine", -12.4, 8.4, 3.2, 2.8, 1.7, -.5), ("MarbleDark", 13, -4, 4.0, 4.4, 1.9, .2), ("Brick", -12.4, -3, 1.8, 1.4, .9, .7), ("Brick", 12.6, 1.6, 1.6, 1.3, .9, .2)))
    ash(g, 8.6, 0, 20 + 1.86, 1.2, 9, .3)
    ash(g, -8.6, -2, 20 + 1.86, 1.2, 6, .3)


def gatepost(g):
    """서문 기둥 하나: 밑돌·검은 주상 몸(골과 청동 띠)·방패와 깃발·윗단 화로. 폭 17 높이 71"""
    fr(g, "BasaltLight", 0, 0, -6, 17.6, 17.6, 8.0, 16.8, 16.8)
    for w, z, h, k in ((8.2, 2, 3.2, 1), (7.3, 5.2, 2.4, 2)):
        bx(g, "Basalt", 0, 0, z - .1, 2 * w - .2, 2 * w - .2, h, 0)
        tower_faces(g, ("MarbleDark", "BasaltLight", "MarbleDark"), -w, w, -w, w, z, z + h, ("-y", "+y", "-x", "+x"), k, None, 1.6, 3.2)
    bx(g, "Travertine", 0, 0, 7.5, 13.6, 13.6, .8, .2)
    for z0, z1, w in ((8, 34, 5.5), (36, 58, 5.2)):
        bx(g, "Basalt", 0, 0, z0, 2 * w - .8, 2 * w - .8, z1 - z0, 0)
        for ax in ("-y", "+y", "-x", "+x"):                                                                                    # 네모 돌기둥 다발(결은 지금의 주상절리)
            s = -1 if ax[0] == "-" else 1
            for i, (u, a, o) in enumerate(((-4.1, 2.6, .3), (-1.5, 2.4, -.1), (1.1, 2.6, .24), (3.9, 2.8, 0))):
                n = 3 + (i + s) % 2
                for j in range(n):
                    a0, a1 = z0 + (z1 - z0) * j / n, z0 + (z1 - z0) * (j + 1) / n
                    r = w - .3 + o + .14 * ((i * 3 + j * 5) % 3)
                    q = (u * w / 5.5, s * r) if ax[1] == "y" else (s * r, u * w / 5.5)
                    d = (a - .08, 1.2) if ax[1] == "y" else (1.2, a - .08)
                    bx(g, "Basalt" if (i + j) % 3 else "BasaltLight", *q, a0 + .04, *d, a1 - a0 - .08, .12)
    for z, w, h in ((14.6, 6.1, .8), (33.8, 6.3, 2.2), (47, 5.7, .8)):
        bx(g, "Bronze", 0, 0, z, 2 * w, 2 * w, h, .14)
        for ax in ("-y", "+y", "-x", "+x"):
            s = -1 if ax[0] == "-" else 1
            for u in (-4.5, -1.5, 1.5, 4.5):
                q = (u, s * w) if ax[1] == "y" else (s * w, u)
                fr(g, "Bronze", *q, z + h * .25, .8, .8, h * .5, .5, .5)
    for w, z, h, m in ((6.2, 57.9, .9, "MarbleDark"), (6.9, 58.76, .9, "Travertine"), (7.6, 59.62, 1.1, "MarbleDark"), (8.3, 60.68, 1.4, "Travertine"), (7.6, 62.04, .9, "MarbleDark")):
        bx(g, m, 0, 0, z, 2 * w, 2 * w, h, .18)
    for s in (-1, 1):
        for i in range(7):
            u = -6.6 + 2.2 * i
            fr(g, "Travertine", u, s * 7.3, 58.8, .9, .8, .95, .9, 1.6, 0, s * .3)
            fr(g, "Travertine", s * 7.3, u, 58.8, .8, .9, .95, 1.6, .9, s * .3, 0)
    for s in (-1, 1):                                                                                                             # 앞뒤(±x)의 방패·불꽃·깃발
        o = [(3.7, 27.4), (3.9, 24), (2.6, 20.6), (0, 18.6), (-2.6, 20.6), (-3.9, 24), (-3.7, 27.4), (0, 28.8)]
        loft(g, "Bronze", [[(s * d, a * k, 24 + (b - 24) * k) for a, b in o] for k, d in ((1, 5.6), (1, 6.9), (.86, 7.1), (.8, 6.9))])
        F = RZ(PI / 2 * s)
        blaze(g, "FabricGold", F @ C.front(0, -7.02, 21.3), 2.3, .3)
        L.transformed(g, F, lambda t: hang(t, 0, -6.5, 18.7, 4.8, 9.3))
    fr(g, "Bronze", 0, 0, 62.9, 6, 6, 1.4, 11, 11)                                                                                  # 화로
    for s in (-1, 1):
        bx(g, "Bronze", 0, s * 5.2, 64.2, 11.6, 1.2, 1.1, .14)
        bx(g, "Bronze", s * 5.2, 0, 64.2, 1.2, 9.2, 1.1, .14)
        for i in range(5):
            fr(g, "Bronze", -4.6 + 2.3 * i, s * 5.4, 65.2, .7, .5, 1.3, .1, .1, 0, s * .5)
            fr(g, "Bronze", s * 5.4, -4.6 + 2.3 * i, 65.2, .5, .7, 1.3, .1, .1, s * .5, 0)
    bx(g, "Soot", 0, 0, 64.0, 9.4, 9.4, .9, .1)
    for i in range(26):
        a, q = i * 2.4, 4.3 * math.sqrt((i + .5) / 26)
        C.lump(g, "Coal" if i % 3 == 1 else "Soot", AT(q * math.cos(a), q * math.sin(a), 64.9 + .8 * (1 - q / 4.3)), .9, .8, .7, i, 12)
    flame(g, 0, 0, 65.0, 7.7, 3.2, 5)
    flame(g, 2.3, 1.2, 64.9, 5.0, 1.8, 3)
    flame(g, -2.3, -1.3, 64.9, 4.6, 1.8, 3)
    for x, y, w, d in ((-7.6, 2, .9, 8), (4, -7.6, 6, .9), (2, 7.5, 7, .9)):
        ash(g, x, y, 5.24, w, d, .22)


def pillar_shards(g):
    """불기둥 둘레에 떠오른 깨진 판 여덟(봉인의 섬). 자리·기울기는 geo_lake 의 옛 표 그대로"""
    for i, (x, z, y, w, d, yaw, tilt) in enumerate(((14, 9, 4, 6, 4, 20, 14), (-13, 16, -6, 5, 5, -34, -18), (6, 26, -14, 5, 3.4, 60, 12), (-8, 36, 13, 4.4, 4, 10, -20), (12, 48, 9, 3.6, 3, -20, 24), (-12, 62, 2, 3, 3.4, 48, 10), (5, 78, 11, 2.6, 2.4, 30, -14), (-3, 96, -9, 2.4, 2, -50, 18))):
        def slab(t):
            old = mark(t, "BasaltLight")
            C.tier(t, "BasaltLight", 0, 0, -.45, w, d, [(-.06, 0), (0, .08), (0, .6), (-.06, .7), (-.02, .78), (-.1, .9)])
            chip(t, "BasaltLight", old, [(Vector((a * w * .5, b * d * .5, c)) - Vector((a, b * .8, e)).normalized() * k * min(w, d), Vector((a, b * .8, e))) for a, b, c, e, k in ((1, 1, .45, .3, .16), (-1, 1, -.45, -.5, .12), (1, -1, .45, .7, .08), (-1, -1, .45, .2, .2))])
            for j, (a, b, r, q) in enumerate(((.12, 0, .36, 1.5), (-.24, .1, .28, 2.1), (.26, -.14, .22, 1.1))):              # 뜯겨 나온 밑: 뾰족한 바위
                C.lump(t, "Basalt", AT(a * w, b * d, -.5), r * w, r * d * 1.1, q * (.6 + .1 * (i % 3)), i * 5 + j, 18)
            for pts in (((-.42, -.2), (-.2, -.26), (.02, -.14), (.2, -.24), (.4, -.12)), ((-.3, .3), (-.1, .16), (.02, -.14)), ((.02, -.14), (.14, .1), (.1, .34))):
                ribbon(t, "Lava", AT(0, 0, .41), [(u * w, v * d) for u, v in pts], [.03, .09, .07, .1, .02][:len(pts)], .1)
            ash(t, .3 * w, .3 * d, .42, .26 * w, .2 * d, .12)
            C.lump(t, "BasaltLight", AT(.66 * w, -.3 * d, -.2), .14 * w, .12 * d, .3, i + 40, 12)
            C.lump(t, "Basalt", AT(-.62 * w, .2 * d, -.6), .08 * w, .08 * d, .2, i + 60, 10)
        M = Matrix.Translation((-x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(-tilt), 4, "X") @ Matrix.Rotation(math.radians(tilt * .6), 4, "Y")
        L.transformed(g, M, slab)


STREET = {
    "Lamp": lamp, "Lamp_Wall": lamp_wall, "Column_Full": column_full, "Column_High": column_high, "Column_Mid": column_mid, "Column_Stub": column_stub,
    "Column_Beam": column_beam, "Beam_Half": beam_half, "Column_Fallen": column_fallen, "Drum": drum,
    "Rail_Post": rail_post, "Rail_Post_Broken": rail_post_broken, "Rail_Span": lambda g: rail_span(g, 12), "Rail_Span_Short": lambda g: rail_span(g, 9), "Rail_Broken": rail_broken, "Bridge_Rail": bridge_rail,
    "Planter": lambda g: planter(g, 12, 8), "Planter_Long": lambda g: planter(g, 14, 7.6), "Bench": bench, "Cart": cart_body, "Cart_Full": cart_full,
    "Crate": crate, "Crate_Stack": crate_stack, "Barrel": barrel, "Amphora": amphora, "Amphora_Lying": amphora_lying, "Amphora_Group": amphora_group,
    "Tent": lambda g: tent(g, "Fabric"), "Tent_Gold": lambda g: tent(g, "FabricGold"), "Woodpile": woodpile, "Scaffold": scaffold,
    "Banner_Pole": banner_pole, "Banner_Red": lambda g: banner(g, "Fabric", "FabricGold", 0), "Banner_Gold": lambda g: banner(g, "FabricGold", "Fabric", 1), "Banner_White": lambda g: banner(g, "Linen", "Fabric", 2),
    "Signpost": signpost, "Sign_Arm": sign_arm, "Marker": marker, "Tree_A": tree_a, "Tree_B": tree_b, "Tree_C": tree_c,
    "Gate": gate, "Arch_Triumph": arch_triumph, "Hearth": hearth, "Fountain": fountain, "Well": well, "Flame_Column": flame_column,
    "Bollard": bollard, "Beacon": beacon, "Gatepost": gatepost, "Pillar_Shards": pillar_shards,
}
PREFIX = {"S%02d" % i: "S_" + n for i, n in enumerate(STREET)}
LIMIT = {"Lamp": 900, "Tree_A": 1500, "Tree_B": 1500, "Tree_C": 1500, "Column_Full": 1200, "Column_High": 1200, "Column_Mid": 1200, "Column_Stub": 1200, "Crate": 500, "Barrel": 500, "Amphora": 500, "Amphora_Lying": 500}


def tidy(objs):
    """마무리: 덩이마다 부피 부호를 재어 뒤집힌 것을 바로 하고, 35도 안쪽 이웃 면은 매끈하게"""
    for ob in objs:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        for v in list(bm.verts):                                                                    # 합치기가 지운 실낱 세모(모서리 둘만 열린 곳)를 메우거나, 덧붙은 세모를 지운다
            op = [e.other_vert(v) for e in v.link_edges if len(e.link_faces) == 1]
            if len(op) == 2 and any(e.other_vert(op[0]) is op[1] for e in op[0].link_edges):
                f = bm.faces.get((op[0], v, op[1]))
                bm.faces.remove(f) if f else bm.faces.new((op[0], v, op[1]))
        bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context="EDGES")
        left = set(bm.faces)
        while left:
            todo, isle = [left.pop()], []
            while todo:
                f = todo.pop()
                isle.append(f)
                for e in f.edges:
                    for q in e.link_faces:
                        if q in left:
                            left.remove(q)
                            todo.append(q)
            c = isle[0].calc_center_median()
            if sum((q.calc_center_median() - c).dot(q.normal) * q.calc_area() for q in isle) < 0:
                bmesh.ops.reverse_faces(bm, faces=isle)
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.shade_smooth()
        ob.data.set_sharp_from_angle(angle=math.radians(35))


def export(objs, path):
    """FBX 하나. 돌려주는 값 = MB"""
    mk = L.Group("RomanOrigin_Marker", L.material("Basalt", R.PALETTE))
    mk.box(0, 0, 0, .8, .8, .8)
    mk = mk.finish()
    bpy.ops.object.select_all(action="DESELECT")
    for o in [*objs, mk]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mk
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                             axis_forward="-Z", axis_up="Y", object_types={"MESH"}, mesh_smooth_type="FACE", use_mesh_modifiers=True, bake_space_transform=False)
    bpy.data.objects.remove(mk, do_unlink=True)
    return os.path.getsize(path) / 1e6


def ship(kits, prefix, head, stem, args):
    """틀을 모두 짓고 검사해 stem.fbx(9MB 넘으면 stem_1, _2 …)와 stem.json(등불·김 자리, 부딪힘 상자)을 낸다"""
    L.clear_scene()
    names, pre = args or list(kits), {v: k for k, v in prefix.items()}
    objs, bad, info, total = {}, [], {}, 0
    for n in names:
        g = R.G(pre[head + n])
        kits[n](g)
        info[head + n] = points(g)
        mine, _ = finish(g)
        tidy(mine)
        bad += check(mine)
        tris = 0
        for o in mine:
            t = sum(len(p.vertices) - 2 for p in o.data.polygons)
            tris += t
            if t > 20000:
                bad.append("%s 삼각형 %d (메시 하나 2만 넘음)" % (o.name, t))
        v = [q.co for o in mine for q in o.data.vertices]
        b = [f(q[i] for q in v) for i in range(3) for f in (min, max)]
        info[head + n]["box"] = [round(q, 2) for q in (-b[1], -b[0], b[4], b[5], b[2], b[3])]     # 로블록스 축 (x0, x1, 밑, 위, z0, z1)
        print("  %-20s %2d 메시 %6d 삼각형  %s" % (n, len(mine), tris, info[head + n]["box"]))
        total += tris
        objs[n] = mine
    print("@@ 틀 %d · 메시 %d · 삼각형 %d · 이상:" % (len(names), sum(map(len, objs.values())), total), bad or "없음")
    if args:
        return
    json.dump(info, open(os.path.join(HERE, stem + ".json"), "w", encoding="utf-8"))
    for p in [stem + ".fbx"] + ["%s_%d.fbx" % (stem, i) for i in range(1, 20)]:
        if os.path.exists(os.path.join(HERE, p)):
            os.remove(os.path.join(HERE, p))
    whole = os.path.join(HERE, stem + ".fbx")
    mb = export([o for m in objs.values() for o in m], whole)
    if mb <= 9:
        print("  %s.fbx %.1fMB" % (stem, mb))
        return
    os.remove(whole)
    k, part, run, cap = 1, [], 0, total / math.ceil(mb / 7.6)                                      # 틀 단위로 나눈다
    for i, n in enumerate(names + [None]):
        t = sum(len(p.vertices) - 2 for o in objs[n] for p in o.data.polygons) if n else 0
        if part and (n is None or run + t > cap * 1.08):
            print("  %s_%d.fbx %.1fMB" % (stem, k, export(part, os.path.join(HERE, "%s_%d.fbx" % (stem, k)))))
            k, part, run = k + 1, [], 0
        if n:
            part, run = part + objs[n], run + t


def main():
    ship(STREET, PREFIX, "S_", "KalodorStreet", sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    print("done")


if __name__ == "__main__":
    main()
