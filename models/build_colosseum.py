# -*- coding: utf-8 -*-
"""
build_colosseum.py — 잠긴 투기장(콜로세움) 틀. (2026-12-23 사용자: "콜로세움은 새로 모델링 해서 다시 넣어주고, 중앙 기준 크기를 10%정도 더 키워줘")

옛 틀(Amph_Quarter) 바깥 반지름 66(처마 67.7)·키 48 → 새 틀 72.6(처마 74.4)·키 52.8. 가운데는 그대로.
한 바퀴를 32칸(11.25°)으로 나눈 각진 조각. 조각마다 원점 = 투기장 가운데, 높이 = 게임의 y 그대로(그래서 놓을 때 y 0, 돌림만 준다).

  blender -b -P models/build_colosseum.py               → models/ColosseumKit.fbx + 검사(부피 부호·열린 변·삼각형)
  blender -b -P models/build_colosseum.py -- 렌더 [번호,…] → GEO_DATA 의 parts.json·kits.json 을 놓고 사진 → GEO_OUT, 한 장 sheet.jpg
  blender -b -P models/build_colosseum.py -- 길          → 놓은 틀이 다니는 길(폭 9.5)을 막는지
  blender -b -P models/build_colosseum.py -- 미리보기틀    → tools/geo_out/roman_kit.blend 에 이 틀을 더한다(geo_preview.py 가 쓴다. 총괄이 한 번)
놓는 표 = tools/geo_colosseum.py · 게임에 넣기 = tools/Colosseum_Kit.luau

좌표(조각 안): x = 가운데에서 바깥으로, y = 위, z = 둘레 방향(+ 쪽이 각도가 커지는 쪽 = 동→남→서→북).
모든 돌은 볼록한 닫힌 덩어리(볼록 껍질)라서 속이 비치는 면이 없다.
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hanok_lib as L  # noqa: E402
import kalodor_relics as O  # noqa: E402  조각 장식(월계관·방패·주두·천)
from kalodor_relics import RX, RY, RZ, S, front  # noqa: E402

A = math.radians(11.25)
T = math.tan(A / 2)
# 재질 → (색, 로블록스 재질). tools/Colosseum_Kit.luau 와 같은 표(그 파일은 이 표로 만든다)
SKIN = {
    "Travertine": ((160, 149, 127), "Limestone"), "TravertineD": ((128, 118, 101), "Limestone"), "TravertineL": ((181, 171, 149), "Limestone"),
    "MarbleWall": ((176, 168, 152), "Marble"), "Brick": ((118, 76, 60), "Brick"), "Concrete": ((97, 88, 80), "Concrete"),
    "BasaltLight": ((78, 72, 70), "Basalt"), "Bronze": ((132, 102, 60), "Metal"), "Verdigris": ((72, 108, 98), "CorrodedMetal"),
    "Iron": ((56, 54, 58), "CorrodedMetal"), "Wood": ((84, 62, 46), "WoodPlanks"), "Fabric": ((124, 44, 34), "Fabric"), "FabricL": ((150, 128, 98), "Fabric"),
    "Ash": ((134, 125, 118), "Sand"), "Lava": ((255, 96, 32), "Neon"),
}
CORE = {"Brick", "Concrete"}
KITS = {}


def hull(pts):
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    r = bmesh.ops.convex_hull(bm, input=vs, use_existing_faces=False)
    junk = {v for v in r["geom_interior"] + r["geom_unused"] if isinstance(v, bmesh.types.BMVert)}
    bmesh.ops.delete(bm, geom=list(junk), context="VERTS")
    if not bm.faces:
        bm.free()
        return None
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    vol = bm.calc_volume(signed=True)
    bm.verts.index_update()
    out = [tuple(v.co) for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return out if vol > 1e-5 else None


class Kit:
    def __init__(self, name, seed=1):
        self.name, self.rng, self.bags = name, random.Random(seed * 97 + len(name)), {}
        self.frame, self.regions, self.H, self.tone = Matrix.Identity(4), [[]], None, True
        KITS[name] = self

    def at(self, ang=0.0, x=0, y=0, z=0, rx=0, ry=0, rz=0):
        """둘레로 ang(라디안) 돌린 자리 → 그 안 (x, y, z) 로 옮기고 기울임(도)"""
        c, s = math.cos(ang), math.sin(ang)
        self.frame = Matrix(((c, 0, -s, 0), (0, 1, 0, 0), (s, 0, c, 0), (0, 0, 0, 1))) @ Matrix.Translation((x, y, z)) @ \
            Matrix.Rotation(math.radians(ry), 4, "Y") @ Matrix.Rotation(math.radians(rx), 4, "X") @ Matrix.Rotation(math.radians(rz), 4, "Z")
        return self

    def add(self, mat, pts):
        """볼록 덩어리 하나: 자리 돌림 → 남길 구역으로 자르기 → 무너진 높이로 자르기"""
        pts = [self.frame @ Vector(p) for p in pts]
        if mat == "Travertine" and self.tone:                                  # 돌마다 빛이 조금 다르다
            v = self.rng.random()
            mat = "TravertineD" if v < .22 else "TravertineL" if v > .84 else mat
        for region in self.regions:
            q = pts
            for nx, nz, d in region:                                          # nx·x + nz·z >= d 만 남긴다
                s = [p.x * nx + p.z * nz - d for p in q]
                if min(s) >= 0:
                    continue
                keep = [p for p, v in zip(q, s) if v >= 0]
                keep += [a.lerp(b, va / (va - vb)) for a, va in zip(q, s) for b, vb in zip(q, s) if va > 0 > vb]
                q = keep
                if len(q) < 4:
                    break
            if len(q) < 4:
                continue
            if self.H:
                c = sum(q, Vector()) / len(q)
                low, top = min(p.y for p in q), max(p.y for p in q)
                up = 1.3 if mat in CORE else 0
                h = self.H(c.x, c.z) + up
                if low >= h - .35:
                    continue
                if top > h:
                    q = [p if p.y <= (v := self.H(p.x, p.z) + up + self.rng.uniform(-.45, .3)) else Vector((p.x, max(low + .2, v), p.z)) for p in q]
            m = hull(q)
            if m:
                self.bags.setdefault(mat, []).append(m)

    def b(self, mat, x0, x1, y0, y1, z0, z1, rad=0, w=.05, chip=.16, gap=.025):
        """돌 하나. rad=1 이면 z0, z1 은 칸 너비의 몫(-1..1)이고 옆면이 가운데를 향한다. w 닳은 정도, chip 모서리 떨어질 확률"""
        r = self.rng
        P = {}
        for i, x in enumerate((x0, x1)):
            for k, z in enumerate((z0, z1)):
                zz = z * x * T if rad else z
                for j, y in enumerate((y0, y1)):
                    P[i, j, k] = Vector((x + (gap if i == 0 else -gap), y + (gap if j == 0 else -gap), zz + (gap if k == 0 else -gap)))
        c = sum(P.values(), Vector()) / 8
        pts = []
        hit = r.choice(list(P)) if r.random() < chip else None
        for key, p in P.items():
            if key == hit:
                for ax in range(3):
                    n = list(key)
                    n[ax] = 1 - n[ax]
                    e = P[tuple(n)] - p
                    pts.append(p + e.normalized() * min(e.length * .45, r.uniform(.25, .95)))
            else:
                e = c - p
                pts.append(p + Vector([math.copysign(min(abs(v) * .3, r.random() * w), v) for v in e]))
        self.add(mat, pts)

    def rich(self, fn, *a, **kw):
        """조각 장식: fn(g, …) 은 블렌더 좌표(위 z, 앞 -y)로 짓는다. 지금 자리(at)에 돌려 심는다 — 블렌더 (x, y, z) → 게임 (-x, z, y)"""
        class Bag(dict):
            def __missing__(b, key):
                assert key in SKIN, "모르는 재질 " + key
                b[key] = L.Group(key, None)
                return b[key]
        g = Bag()
        fn(g, *a, **kw)
        for mat, q in g.items():
            bmesh.ops.dissolve_degenerate(q.bm, dist=1e-4, edges=q.bm.edges)
            bmesh.ops.recalc_face_normals(q.bm, faces=q.bm.faces)
            left = set(q.bm.faces)                                                              # recalc 는 얇게 휜 조각을 뒤집을 때가 있다: 조각마다 부피 부호로 바로잡는다
            while left:
                one = [left.pop()]
                for f in one:
                    for e in f.edges:
                        for n in e.link_faces:
                            if n in left:
                                left.remove(n)
                                one.append(n)
                o = one[0].verts[0].co.copy()
                if sum((v[0].co - o).dot((v[i].co - o).cross(v[i + 1].co - o)) for f in one for v in [f.verts] for i in range(1, len(v) - 1)) < 0:
                    bmesh.ops.reverse_faces(q.bm, faces=one)
            q.bm.verts.index_update()
            self.bags.setdefault(mat, []).append(([tuple(self.frame @ Vector((-v.co.x, v.co.z, v.co.y))) for v in q.bm.verts], [[v.index for v in f.verts] for f in q.bm.faces]))
            q.bm.free()

    def drum(self, mat, cx, cz, r0, r1, y0, y1, n=20, turn=0.0, tilt=0.0):
        n, t = max(n, 20), turn + self.rng.uniform(-.06, .06)                                  # 둥근 것은 각이 안 보이게
        ring = [(math.cos(math.tau * i / n + t), math.sin(math.tau * i / n + t)) for i in range(n)]
        self.add(mat, [(cx + r0 * a, y0, cz + r0 * b) for a, b in ring] + [(cx + r1 * a, y1 + tilt * a, cz + r1 * b) for a, b in ring])

    def rod(self, mat, p, q, r, n=8):
        """막대(창·쇠창살·밧줄)"""
        p, q = Vector(p), Vector(q)
        d = (q - p).normalized()
        u = d.cross(Vector((0, 1, 0)) if abs(d.y) < .9 else Vector((1, 0, 0))).normalized()
        v = d.cross(u)
        self.add(mat, [e + (u * math.cos(math.tau * i / n) + v * math.sin(math.tau * i / n)) * r for e in (p, q) for i in range(n)])

    def loop(self, c, axis, r=.42, t=.09, n=14):
        """쇠고리: 막대 n 개로 두른 고리(axis = 고리 면의 법선)"""
        c, axis = Vector(c), Vector(axis).normalized()
        u = axis.cross(Vector((0, 1, 0)) if abs(axis.y) < .9 else Vector((1, 0, 0))).normalized()
        v = axis.cross(u)
        q = [c + (u * math.cos(math.tau * i / n) + v * math.sin(math.tau * i / n)) * r for i in range(n)]
        for a, b in zip(q, q[1:] + q[:1]):
            self.rod("Iron", a, b, t, 6)

    def disc(self, mat, c, axis, r, t, n=20):
        c, axis = Vector(c), Vector(axis).normalized()
        self.rod(mat, c - axis * t / 2, c + axis * t / 2, r, max(n, 20))                         # 둥근 것은 각이 안 보이게


# ================================================================ 바깥벽. 땅 26 · 1층 26~41 도리아 · 2층 41~51 이오니아 · 다락 51~57.2 코린트
XI, XO, PW = 69.2, 72.6, 1.65          # 안쪽 면, 바깥 면, 기둥벽 반폭
R1, S1, R2, S2 = 5.3, 33.35, 4.3, 44.55   # 1층·2층 아치 반지름과 시작 높이


def courses(k, x0, x1, z0, z1, ys, first=0):
    """돌 켜쌓기: 켜마다 나누는 쪽을 바꾼다"""
    for i, (a, b) in enumerate(zip(ys, ys[1:])):
        j = k.rng.uniform(-.09, .09)
        if (i + first) % 2:
            m = (z0 + z1) / 2 + k.rng.uniform(-.5, .5)
            k.b("Travertine", x0, x1 + j, a, b, z0, m)
            k.b("Travertine", x0, x1 - j, a, b, m, z1)
        else:
            m = (x0 + x1) / 2 + k.rng.uniform(-.4, .4)
            k.b("Travertine", x0, m, a, b, z0, z1)
            k.b("Travertine", m, x1 + j, a, b, z0, z1)


def holes(k, x, spots, d=1):
    """쇠 꺾쇠를 파낸 구멍 자국(어두운 네모)"""
    for y, z in spots:
        r = k.rng.uniform(.13, .24)
        k.b("BasaltLight", *sorted((x - .3 * d, x + .1 * d)), y - r, y + r, z - r, z + r, chip=0, w=.05, gap=0)


def ressaut(k, y0, y1, x1, hw):
    """기둥 위로 튀어나온 엔타블러처: 아키트레이브 두 켜 · 프리즈 · 처마"""
    h = y1 - y0
    k.b("MarbleWall", XI, x1, y0, y0 + h * .3, -hw, hw)
    k.b("Travertine", XI, x1 - .12, y0 + h * .3, y0 + h * .62, -hw + .1, hw - .1)
    k.b("MarbleWall", XI - .2, x1 + .45, y0 + h * .62, y0 + h * .8, -hw - .25, hw + .25)
    k.b("MarbleWall", XI - .35, x1 + .85, y0 + h * .8, y1, -hw - .5, hw + .5, chip=.5)


def pier_d(k):
    k.b("Concrete", 69.8, 72, 26, 40, -1.1, 1.1, w=0)
    k.b("TravertineD", XI - .2, XO + .25, 25.4, 26.7, -PW - .15, PW + .15, chip=.4)
    k.b("Travertine", XI - .1, XO + .12, 26.7, 27.3, -PW - .07, PW + .07)
    courses(k, XI, XO, -PW, PW, [27.3, 28.9, 30.3, 31.7, 32.9])
    k.b("MarbleWall", XI - .22, XO + .2, 32.9, 33.3, -PW - .28, PW + .28, chip=.4)       # 아치 받침 돌림띠
    k.b("MarbleWall", XI - .1, XO + .1, 33.3, 33.6, -PW - .14, PW + .14)
    courses(k, XI, XO, -PW, PW, [33.6, 35.2, 36.6, 38, 39.4], 1)
    holes(k, XO, ((29, 1.35), (31.6, -1.4), (34.9, 1.38), (36.7, -1.35), (30.4, -1.42)))
    holes(k, XI, ((28.8, -.8), (31.8, .9), (29.9, 1.2)), -1)
    for z, y in ((PW, 29.2), (PW, 31), (-PW, 30.1), (-PW, 32)):
        k.b("BasaltLight", 70.6, 71, y - .2, y + .2, z - .1, z + .1, chip=0, w=.03, gap=0)
    k.b("TravertineD", XO - .2, XO + 1.55, 25.4, 27, -1.42, 1.42, chip=.5)                # 도리아(토스카나) 반기둥
    k.drum("MarbleWall", XO + .15, 0, 1.32, 1.28, 27, 27.4)
    for a, b, r0, r1 in ((27.4, 30.2, 1.08, 1.06), (30.2, 32.8, 1.05, 1.02), (32.8, 35.6, 1.01, .97), (35.6, 38, .96, .92)):
        k.drum("Travertine", XO + .15, 0, r0, r1, a + .02, b - .02, turn=k.rng.random())
    k.drum("MarbleWall", XO + .15, 0, 1.02, 1.02, 37.98, 38.2)
    k.drum("MarbleWall", XO + .15, 0, .95, 1.3, 38.2, 38.8)
    k.b("MarbleWall", XO - .3, XO + 1.5, 38.8, 39.4, -1.4, 1.4, chip=.4)
    ressaut(k, 39.4, 41, XO + 1.3, 1.25)
    for z in (-.7, 0, .7):
        k.b("TravertineL", XO + 1.1, XO + 1.34, 39.95, 40.38, z - .22, z + .22, chip=0)
    k.loop((XI - .16, 30.5, 0), (1, 0, .5))                            # 회랑 쪽 쇠고리
    k.b("Iron", XI - .3, XI + .1, 30.9, 31.15, -.16, .16, chip=0)


def voussoirs(k, x0, x1, R, S, n, t, key=True, only=None):
    """쐐기돌 n 개(홀수). only: 남아 있는 번호"""
    for i in range(n):
        if only is not None and i not in only:
            continue
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        mid = i == n // 2
        o = t + (.45 if mid else .12 * (i % 2))
        e = (.35 if mid else k.rng.uniform(0, .1))
        q = []
        for a in (a0 + .006, a1 - .006):
            for r in (R + k.rng.uniform(0, .05), R + o):
                q += [(x, S + math.sin(a) * r, math.cos(a) * r) for x in (x0 - .05, x1 + .08 + e)]
        k.add("MarbleWall" if mid and key else "Travertine", q)


def spandrel(k, x0, x1, R, S, ys, half0, half1):
    """아치 어깨: 켜마다 원을 따라 비스듬히 잘린 돌. half = 칸 바깥쪽 끝(안면·겉면)"""
    for i, (a, b) in enumerate(zip(ys, ys[1:])):
        z = lambda y: math.sqrt(max(0, (R + .5) ** 2 - (y - S) ** 2))
        for s in (-1, 1):
            j = k.rng.uniform(-.06, .07)
            q = []
            for y, zi in ((a + .02, z(a)), (b - .02, z(b))):
                for x, h in ((x0, half0), (x1 + j, half1)):
                    q += [(x, y, s * zi), (x, y, s * h)]
            k.add("Travertine", q)


def band(k, y0, y1, trig, teeth, x1=XO + .3, only=None):
    """칸 하나의 엔타블러처: 아키트레이브 · 프리즈(세로줄 무늬 돌) · 이빨 · 처마"""
    h = y1 - y0
    cuts = [-1, k.rng.uniform(-.45, -.25), k.rng.uniform(.2, .45), 1]
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        if only is not None and i not in only:
            continue
        k.b("Travertine", XI, x1, y0, y0 + h * .3, a, b, 1)
        k.b("Travertine", XI, x1 - .15, y0 + h * .3, y0 + h * .62, a, b, 1)
        k.b("MarbleWall", XI - .15, x1 + .3, y0 + h * .62, y0 + h * .78, a, b, 1)
        k.b("MarbleWall", XI - .3, x1 + .95, y0 + h * .78, y1, a, b, 1, chip=.45)
        for q in range(trig):
            z = -1 + (q + .5) * 2 / trig
            if a < z < b:
                k.b("TravertineL", x1 - .2, x1 + .02, y0 + h * .33, y0 + h * .6, z - .055, z + .055, 1, chip=0, w=.02)
        for q in range(teeth):
            z = -1 + (q + .5) * 2 / teeth
            if a < z < b and k.rng.random() > .1:
                k.b("TravertineD", x1 + .2, x1 + .72, y0 + h * .68, y0 + h * .79, z - .035, z + .035, 1, chip=0, w=.02)


def ash(k, x0, x1, y, z0, z1, rad=1, t=.16):
    """윗면에 얇게 앉은 재(가장자리가 얇은 납작한 덩어리)"""
    r, q = k.rng, []
    for i in range(7):
        a = math.tau * i / 7 + r.uniform(-.2, .2)
        x = (x0 + x1) / 2 + math.cos(a) * (x1 - x0) / 2 * r.uniform(.75, 1)
        z = (z0 + z1) / 2 + math.sin(a) * (z1 - z0) / 2 * r.uniform(.75, 1)
        q.append((x, y - .03, z * x * T if rad else z))
        x2 = x * .5 + (x0 + x1) / 4
        z2 = z * .55 + (z0 + z1) * .225
        q.append((x2, y + t, z2 * x2 * T if rad else z2))
    k.add("Ash", q)


def arch_d(k, part=None):
    """1층 아치 한 칸. part: None 온전 · 'L' z- 쪽만 남음 · 'R' z+ 쪽만 남음"""
    n = 11
    keep = {None: None, "R": {0, 1, 2, 3}, "L": {7, 8, 9, 10}}[part]                      # 각도 0 = z+
    h0, h1 = XI * T - PW - .02, XO * T - PW + .02
    if part:
        k.regions = [[(0, 1 if part == "R" else -1, k.rng.uniform(1.6, 2.4))]]
    voussoirs(k, XI, XO, R1, S1, n, .82, only=keep)
    spandrel(k, XI, XO, R1, S1, [33.62, 35, 36.4, 37.7, 39.38], h0, h1)
    if not part:
        k.b("Travertine", XI, XO, 39.1, 39.4, -.8, .8)
        holes(k, XO, ((37.9, 4.6), (38.8, -3.6), (36.1, -5), (38.7, 2.9)))
        for i in range(11):                                                                 # 아치 겉테(두 번째 줄)
            a0, a1 = math.pi * i / 11 + .01, math.pi * (i + 1) / 11 - .01
            if i != 5 and k.rng.random() > .12:
                k.add("TravertineL", [(x, S1 + math.sin(a) * r, math.cos(a) * r) for a in (a0, a1) for r in (R1 + .62, R1 + .86) for x in (XO, XO + .3)])
    band(k, 39.4, 41, 6, 12, only={None: None, "R": {2}, "L": {0}}[part])
    k.regions = [[]]
    if not part:
        ash(k, XO - .3, XO + 1.1, 41, -.9, -.1)
        ash(k, XO - .2, XO + 1, 41, .2, .85)
    else:
        s = 1 if part == "R" else -1
        k.b("Concrete", XI + .4, XO - .5, 36.6, 40.4, s * 3.3, s * 5.4, w=.5, chip=1)


def pier_i(k):
    k.b("Concrete", 69.8, 72, 41, 50, -1.1, 1.1, w=0)
    courses(k, XI, XO, -PW, PW, [41, 42.4, 43.7, 45.2, 46.6, 48, 49.4])
    k.b("MarbleWall", XI - .15, XO + .14, 44.1, 44.5, -PW - .2, PW + .2)
    holes(k, XO, ((42, 1.42), (45.6, -1.38), (47.2, 1.4), (48.6, -1.3)))
    k.b("Travertine", XO - .2, XO + 1.4, 41, 41.4, -1.35, 1.35, chip=.5)                   # 받침대
    k.b("Travertine", XO - .2, XO + 1.2, 41.4, 42.7, -1.12, 1.12)
    k.b("MarbleWall", XO - .2, XO + 1.4, 42.7, 43, -1.32, 1.32, chip=.4)
    k.drum("MarbleWall", XO + .1, 0, 1.15, 1.2, 43, 43.25)
    k.drum("MarbleWall", XO + .1, 0, 1.0, 1.08, 43.25, 43.5)
    for a, b, r0, r1 in ((43.5, 45.3, .88, .86), (45.3, 46.9, .85, .83), (46.9, 48.3, .82, .79)):
        k.drum("Travertine", XO + .1, 0, r0, r1, a + .02, b - .02, 12, k.rng.random())
        for f in (-60, -30, 0, 30, 60):                                                     # 세로 골(살)
            c, s = math.cos(math.radians(f)), math.sin(math.radians(f))
            k.b("TravertineL", XO + .1 + r0 * c - .06, XO + .1 + r0 * c + .05, a + .08, b - .08, r0 * s - .07, r0 * s + .07, chip=0, w=.01, gap=0)
    k.b("MarbleWall", XO - .3, XO + 1.05, 48.3, 48.75, -.95, .95)
    for s in (-1, 1):                                                                       # 소용돌이
        k.disc("MarbleWall", (XO + .45, 48.45, s * .92), (1, 0, 0), .5, 1.35, 9)
        k.disc("TravertineD", (XO + 1.15, 48.45, s * .92), (1, 0, 0), .2, .12, 7)
    k.b("MarbleWall", XO - .3, XO + 1.25, 48.92, 49.4, -1.3, 1.3, chip=.4)
    ressaut(k, 49.4, 51, XO + 1.1, 1.15)


def arch_i(k, part=None):
    n = 9
    keep = {None: None, "R": {0, 1, 2}, "L": {6, 7, 8}}[part]
    h0, h1 = XI * T - PW - .02, XO * T - PW + .02
    if part:
        k.regions = [[(0, 1 if part == "R" else -1, k.rng.uniform(1.4, 2.6))]]
    for s in (-1, 1):                                                                       # 문설주
        for a, b in ((41, 42.6), (42.6, 44.1)):
            k.add("Travertine", [(x, y, s * z) for x, h in ((XI, h0), (XO, h1)) for y in (a + .02, b - .02) for z in (R2, h)])
        k.b("MarbleWall", XI - .1, XO + .12, 44.1, 44.5, *sorted((s * (R2 - .15), s * (h0 + .05))))
    voussoirs(k, XI, XO, R2, S2, n, .7, only=keep)
    spandrel(k, XI, XO, R2, S2, [44.52, 46, 47.6, 49.38], h0, h1)
    band(k, 49.4, 51, 0, 14, only={None: None, "R": {2}, "L": {0}}[part])
    k.regions = [[]]
    if not part:                                                                            # 난간: 밑돌·동자·두겁돌
        k.b("Travertine", 70.6, 72.2, 41, 41.45, -R2, R2)
        for z in (-3.6, -2.4, -1.2, 0, 1.2, 2.4, 3.6):
            if k.rng.random() > .14:
                k.b("MarbleWall", 71.05, 71.75, 41.45, 42.5, z - .28, z + .28, chip=.1)
        k.b("MarbleWall", 70.7, 72.1, 42.5, 42.95, -R2, -.6)
        k.b("MarbleWall", 70.7, 72.1, 42.5, 42.95, -.6, R2, chip=.6)
        ash(k, XO - .3, XO + 1, 51, -.8, .3)


def attic(k, kind):
    """다락벽 한 칸(기둥벽까지 함께): 코린트 납작기둥 · 창 또는 청동 방패 · 돛대 받침 돌 셋"""
    k.b("Concrete", 70.2, 71.6, 51, 56, -.96, .96, 1, w=0)
    for i, (a, b) in enumerate(zip([51, 52.2, 53.4, 54.7, 56], [52.2, 53.4, 54.7, 56])):
        hole = kind == "A" and i in (1, 2)
        cuts = [-1, -.62, -.21, .21, .62, 1] if i % 2 else [-1, -.8, -.21, .21, .45, 1]
        for q, (c, d) in enumerate(zip(cuts, cuts[1:])):
            if hole and q == 2:
                continue
            k.b("Travertine", 69.5, 72.2 + k.rng.uniform(-.06, .08), a, b, c, d, 1)
    holes(k, 72.2, ((51.9, -4.4), (53, 3.1), (54.3, -2.6), (55.3, 2.4), (52.6, 4.9), (55.4, -4.9)))
    if kind == "A":
        k.b("MarbleWall", 72, 72.5, 51.85, 52.2, -1.9, 1.9)
        k.b("MarbleWall", 72, 72.6, 54.7, 55.1, -2, 2, chip=.5)
        for z in (-.75, 0, .75):
            k.rod("Iron", (71.6, 52.2, z), (71.6, 54.7, z), .09)
    elif kind == "B":
        k.disc("Verdigris", (72.3, 53.4, 0), (1, 0, 0), 1.35, .3, 12)
        k.disc("Bronze", (72.45, 53.4, 0), (1, 0, 0), .95, .3, 10)
        k.disc("Bronze", (72.65, 53.4, 0), (1, 0, 0), .36, .5, 8)
    for z in (-3.6, 0, 3.6) if kind == "A" else (-3.6, 3.6):
        k.b("MarbleWall", 72, 73.5, 54.15, 54.6, z - .5, z + .5)                             # 돛대 받침 돌
        k.b("Travertine", 72, 73, 53.7, 54.15, z - .4, z + .4)
    for f in (-1, 1):                                                                        # 코린트 납작기둥 반쪽(이웃 칸과 합쳐 하나)
        k.regions = [[(math.sin(A / 2), -f * math.cos(A / 2), 0)]]
        x0 = 72.2 / math.cos(A / 2) - .1
        k.at(f * A / 2)
        k.b("MarbleWall", x0, x0 + .75, 51, 51.5, -1.3, 1.3, chip=0)
        k.b("Travertine", x0, x0 + .5, 51.5, 54.4, -1, 1, chip=0)
        k.add("MarbleWall", [(x, y, z) for y, x1, h in ((54.4, x0 + .55, 1), (55.6, x0 + .95, 1.3)) for x in (x0, x1) for z in (-h, h)])
        for y, o, zs in ((54.45, .5, (-.72, 0, .72)), (54.95, .72, (-1, -.38, .38, 1))):      # 잎
            for z in zs:
                k.add("TravertineL", [(x0 + o - .1, y, z - .26), (x0 + o - .1, y, z + .26), (x0 + o + .16, y, z - .2), (x0 + o + .16, y, z + .2), (x0 + o + .4, y + .5, z - .1), (x0 + o + .4, y + .5, z + .1), (x0 + o + .1, y + .55, z)])
        k.b("MarbleWall", x0, x0 + 1.15, 55.6, 56, -1.4, 1.4, chip=0)
        k.at()
        k.regions = [[]]
    for a, b in ((-1, -.3), (-.3, .4), (.4, 1)):
        k.b("Travertine", 69.4, 72.9, 56, 56.4, a, b, 1)
        k.b("MarbleWall", 69.2, 73.9, 56.4, 57.2, a, b, 1, chip=.5)
    for q in range(12):
        z = -1 + (q + .5) / 6
        k.b("TravertineD", 72.8, 73.4, 56.02, 56.4, z - .04, z + .04, 1, chip=0, w=.02)
    ash(k, 69.8, 73.4, 57.2, -.95, -.1)
    ash(k, 69.6, 73.2, 57.2, .15, .9, t=.24)


def tower_cut(side, hi, lo, wob=.8):
    """무너진 높이: 칸의 한쪽(side ±1)이 lo, 다른 쪽이 hi. 들쭉날쭉"""
    def H(x, z):
        f = max(-1, min(1, z / (x * T))) * side
        return hi + (lo - hi) * (f + 1) / 2 + wob * math.sin(x * 1.9 + z * 1.3) + wob * .6 * math.sin(z * 3.1 - x)
    return H


# ================================================================ 회랑(걷는 바닥 26, x 58.9~69.2) + 위 2층 바닥 41
XC, RV, SV = 64.05, 5.15, 31.8


def paving(k, x0, x1, y, nx, nz, mats=("BasaltLight", "TravertineD"), skip=0.0):
    for i in range(nx):
        a, b = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
        s = (i % 2) * .5 / nz
        zs = [-1] + [min(1, -1 + 2 * (q + 1) / nz + s * 2 * (q < nz - 1)) for q in range(nz)]
        for c, d in zip(zs, zs[1:]):
            if k.rng.random() >= skip:
                k.b(mats[0] if k.rng.random() < .7 else mats[1], a, b, y - .5, y + k.rng.uniform(.03, .15), c, d, 1, w=.09, chip=.3)


def vault(k, broken=False):
    """둥근 천장(널 여덟) + 칸 경계의 갈비 아치 + 위를 채운 콘크리트 + 2층 바닥돌"""
    n = 8
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        cuts = [-1, k.rng.uniform(-.2, .2), 1]
        for q, (c, d) in enumerate(zip(cuts, cuts[1:])):
            if broken and i in (2, 3, 4) and (q == 1 or i == 3):
                continue
            pts = []
            for a in (a0, a1):
                for r in (RV, RV + .55):
                    x = XC + math.cos(a) * r
                    pts += [(x, SV + math.sin(a) * r, f * x * T) for f in (c + .003, d - .003)]
            k.add("Concrete" if (i + q) % 3 else "Brick", pts)
        if i % 2 == 0 and not broken:                                                       # 우물반자 테
            am = (a0 + a1) / 2
            x, y = XC + math.cos(am) * (RV - .05), SV + math.sin(am) * (RV - .05)
            for f in (-.45, .12):
                k.add("TravertineD", [(x + math.cos(am) * o - math.sin(am) * u, y + math.sin(am) * o + math.cos(am) * u, g * x * T) for o in (-.12, .1) for u in (-.7, .7) for g in (f, f + .36)])
    m = 9
    for i in range(m):                                                                      # 갈비 아치(z- 쪽 경계)
        a0, a1 = math.pi * i / m, math.pi * (i + 1) / m
        if broken and i in (3, 4):
            continue
        pts = []
        for a in (a0 + .008, a1 - .008):
            for r in (RV - .5, RV + .1):
                x = XC + math.cos(a) * r
                pts += [(x, SV + math.sin(a) * r, -x * T + o) for o in (-.62, .62)]
        k.add("Travertine", pts)
    if not broken:
        for a, b, y in ((65.4, 67.2, 36.9), (67.2, 69.2, 34.6)):
            k.b("Concrete", a, b, y, 40.3, -.99, .99, 1, w=.1)
        for c, d in ((-1, -.35), (-.35, .3), (.3, 1)):
            k.b("Travertine", 65.2, 69.25, 40.3, 41, c, d, 1, chip=.2)
    else:
        k.b("Concrete", 67.4, 69.2, 34.8, 40.2, -.98, .5, 1, w=.4, chip=1)
        k.b("Travertine", 67, 69.25, 40.3, 41, -1, .1, 1, chip=1)


def inner_wall(k, kind):
    """회랑 안쪽 벽(56.9~58.9): N 벽감 + 석상 자리 · W 벽돌 드러난 벽 + 횃불 받침"""
    niche = 1.7 if kind == "N" else 0
    k.b("Brick", 57, 58.1, 26, 33.9, -.99, .99, 1, w=.03, chip=0)
    for i, (a, b) in enumerate(((26, 27.2), (27.2, 28.7), (28.7, 30.1), (30.1, 31.5))):
        cuts = [-1, -.6, -.31, .31, .7, 1] if i % 2 else [-1, -.75, -.31, .31, .55, 1]
        for q, (c, d) in enumerate(zip(cuts, cuts[1:])):
            if niche and q == 2:
                continue
            if kind == "W" and (i, q) in ((2, 1), (3, 1), (3, 2), (2, 2), (1, 4)):          # 겉돌이 떨어져 벽돌이 보인다
                continue
            k.b("Travertine", 58, 58.9 + k.rng.uniform(-.04, .07), a, b, c, d, 1)
    k.b("MarbleWall", 57.6, 59.3, 31.5, 31.95, -1, 1, 1, chip=.3)                          # 천장 받침 돌림띠
    k.b("MarbleWall", 57.6, 59.1, 26, 26.5, -1, -.31, 1)
    k.b("MarbleWall", 57.6, 59.1, 26, 26.5, .31, 1, 1)
    if niche:
        voussoirs(k, 58, 58.95, 1.75, 29.6, 5, .5)
        k.b("MarbleWall", 58, 59.25, 26, 26.9, -1.7, 1.7)
        k.b("MarbleWall", 58.05, 58.9, 26.9, 28, -.9, .9)                                   # 받침과 부서진 옷자락
        k.add("MarbleWall", [(58.1 + a, y, z) for y, w, d in ((28, .75, .7), (29.6, .5, .5)) for a in (0, d) for z in (-w, w)] + [(58.4, 30.4, .15), (58.6, 30.2, -.1)])
        for z in (-.4, 0, .4):
            k.add("TravertineL", [(58.75, 28, z - .1), (58.75, 28, z + .1), (58.9, 28, z), (58.6, 29.5, z * .6)])
    else:
        torch(k, 58.95, 30.2, 3.4)
        k.loop((59.1, 29.3, -3.2), (1, 0, .5))
        k.b("Iron", 58.8, 59.25, 29.7, 29.95, -3.36, -3.04, chip=0)
        for x, z, s in ((59.5, -1.6, .8), (60.2, -.7, .5), (59.4, .2, .6), (59.9, 1.1, .35)):    # 떨어진 겉돌
            k.at(0, x, 26.1 + s * .3, z, 12, x * 40, 20)
            k.b("Travertine", -s, s, -s * .45, s * .45, -s * .7, s * .7, w=.1, chip=.7)
        k.at()


def torch(k, x, y, z, s=1):
    """벽 횃불 받침: 쇠 팔 + 청동 그릇(불은 놓는 표에서). s=-1 이면 안쪽(가운데)을 본다"""
    k.rod("Iron", (x - .1 * s, y - .9, z), (x + .7 * s, y - .1, z), .1)
    k.b("Iron", *sorted((x - .1 * s, x + .1 * s)), y - 1.2, y + .2, z - .2, z + .2, chip=0)
    k.drum("Bronze", x + .75 * s, z, .3, .58, y - .1, y + .4, 8)


def corridor(k, kind):
    paving(k, 58.9, 69.2, 26, 5, 4)
    inner_wall(k, kind)
    vault(k)


def corridor_ruin(k):
    paving(k, 58.9, 69.2, 26, 5, 4, skip=.18)
    inner_wall(k, "W")
    vault(k, True)
    for x, y, z, s in ((62.2, 26.2, -2.6, 1.1), (64, 26, .4, 1.5), (66, 26.1, 2.6, .9), (63.4, 26.1, 3.6, .7), (65.7, 26, -3.6, .8)):
        k.at(0, x, y + s * .35, z, 14, x * 33, -11)
        k.b("Concrete" if s > 1 else "Brick", -s, s, -s * .6, s * .6, -s * .8, s * .8, w=.3, chip=1)
    k.at()


def corridor_tall(k):
    """문이 지나는 칸: 바깥 아치와 같은 높이의 가로 천장(속 높이 12.6)"""
    paving(k, 58.9, 69.2, 26, 5, 4)
    n = 7
    for x0, x1 in ((57, 60.4), (60.4, 63.4), (63.4, 66.4), (66.4, 69.2)):
        for i in range(n):
            a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
            k.add("Concrete" if (i + int(x0)) % 3 else "Brick", [(x, S1 + math.sin(a) * r, math.cos(a) * r) for a in (a0, a1) for r in (R1, R1 + .5) for x in (x0 + .01, x1 - .01)])
    voussoirs(k, 56.7, 57.6, R1 - .3, S1, 11, 1.1)
    voussoirs(k, 63, 64.2, R1 - .35, S1, 11, .5)
    for s in (-1, 1):
        for x0, x1 in ((57, 59.1), (68.3, 69.25)):                                           # 네 귀 기둥벽
            for a, b in ((26, 27.4), (27.4, 29.2), (29.2, 31.2), (31.2, 32.9)):
                k.b("Travertine", x0, x1, a, b, *sorted((s * 5.32, s * 6.5)))
            k.b("MarbleWall", x0 - .15, x1 + .15, 32.9, 33.35, *sorted((s * 5.1, s * 6.6)))
        k.b("Concrete", 57.2, 69.2, 37.2, 40.3, *sorted((s * 3.7, s * 6.3)), w=.1)
        for a, b in ((33.4, 35.2), (35.2, 37), (37, 38.8), (38.8, 40.3)):                    # 관람석 쪽 정면 어깨
            z = math.sqrt(max(0, (R1 + .4) ** 2 - (a - S1) ** 2))
            z2 = math.sqrt(max(0, (R1 + .4) ** 2 - (min(b, S1 + R1) - S1) ** 2))
            k.add("Travertine", [(x, y, s * q) for x in (57, 58.4) for y, q in ((a, z), (b, z2), (a, 6.4), (b, 6.4))])
    k.b("Concrete", 57.4, 69.2, 39.2, 40.3, -3.8, 3.8, w=.05)
    for c, d in ((-1, -.3), (-.3, .35), (.35, 1)):
        k.b("Travertine", 65.2, 69.25, 40.3, 41, c, d, 1)
        k.b("Travertine", 57.4, 65.2, 40.3, 40.95, c, d, 1)
    for z0, z1 in ((-6.4, -2.2), (-2.2, 2.4), (2.4, 6.4)):                                    # 정면 처마와 난간
        k.b("MarbleWall", 56.3, 58.2, 40.2, 40.95, z0, z1, chip=.4)
        k.b("Travertine", 57, 58, 40.95, 42.4, z0, z1, chip=.4)
        k.b("MarbleWall", 56.8, 58.2, 42.4, 42.8, z0, z1, chip=.5)
    k.disc("Bronze", (56.5, 41.7, 0), (1, 0, 0), .8, 1.2, 10)
    k.disc("Verdigris", (56.2, 41.7, 0), (1, 0, 0), 1.1, .7, 12)
    for s in (-1, 1):
        torch(k, 56.95, 31.4, s * 5.9, -1)
    ash(k, 58.4, 64.6, 40.95, -.8, .1)


# ================================================================ 관람석. 아래 단 8줄(36.2→49.4, 12.6→26) · 둘레길 · 위 단 7줄(53.5→65.4, 30→40.85)
X1, D1, Y1, H1 = 36.2, 1.65, 12.6, 1.675
X2, D2, Y2, H2 = 53.5, 1.7, 30.0, 1.55


def seat_rows(k, x0, d, y0, h, n, facets=(0,), rows=None, missing=(), split=2):
    """관람석 줄: 줄마다 앞판(들어간 앞면) + 코가 나온 앉는 판. missing = 빠진 돌 (줄, 칸)"""
    for f in facets:
        k.at(f * A)
        up = x0 > 50                                                                          # 위 단은 아래가 회랑 천장이라 속이 얇다
        a, q = x0 + (rows[0] if rows else 0) * d + .3, x0 + n * d
        line = lambda x: y0 - (.05 if up else .2) + (x - x0 - .3) * h / d
        for c, e, deep in ([(a, 57.6, 9)] if up and a < 57 else []) + [(max(a, 57.4) if up else a, q, .15 if up else 2.6)]:
            k.add("Concrete", [(x, y, g * x * T) for x in (c, e) for y in (line(x), max(26, line(x) - deep) if up else line(x) - deep) for g in (-.995, .995)])
        for j in rows if rows is not None else range(n):
            a, top = x0 + j * d, y0 + (j + 1) * h
            m = split + (j > n * .55)
            off = .12 * ((j * 7) % 5 - 2) / m
            cuts = [-1] + [-1 + 2 * (i + 1) / m + off for i in range(m - 1)] + [1]
            for i, (c, e) in enumerate(zip(cuts, cuts[1:])):
                if (j, i + f * 10) in missing:
                    k.b("Concrete", a + .4, a + d + .3, top - h - .1, top - .75, c, e, 1, w=.35, chip=1)
                    k.b("Brick", a + .7, a + d + .2, top - .9, top - .5, c + .08, (c + e) / 2, 1, w=.2, chip=1)
                    continue
                thin = up and j > 2
                k.b("TravertineD", a + .22, a + (.8 if thin else d + .3), top - h + (.04 if thin else -.15), top - .42, c, e, 1, w=.03, chip=.05)
                k.b("Travertine", a - .06, a + d + .12, top - .42, top + k.rng.uniform(-.03, .05), c, e, 1, w=.07, chip=.3)
            if (j * 5 + int(f) * 3) % 4 == 1:
                ash(k, a + .15, a + d - .05, top + .03, *((-.8, -.1) if j % 2 else (.1, .85)), t=.12)
    k.at()


def seats1(k, missing=()):
    seat_rows(k, X1, D1, Y1, H1, 8, missing=missing)


def walkway(k, facets=(0,), x0=49.4, x1=53.6):
    """둘레길(26) 바닥돌"""
    for f in facets:
        k.at(f * A)
        paving(k, x0, x1, 26, 2, 3, ("TravertineD", "Travertine"))
    k.at()


def outside(w):
    return [[(0, 1, w)], [(0, -1, w)]]


def aisle(k):
    """칸막이 계단(폭 10): 세 칸 너비. 가운데 반 단씩, 양옆 관람석"""
    k.regions = outside(5.5)
    seat_rows(k, X1, D1, Y1, H1, 8, (-1, 0, 1), missing={(5, 10), (2, -9)})
    k.regions = [[]]
    k.add("Concrete", [(x, y, z) for x, y in ((X1 + .3, Y1 - .3), (49.4, 25.6), (X1 + .3, 10), (49.4, 22)) for z in (-5.4, 5.4)])
    for i in range(16):
        a, y = X1 + i * D1 / 2, Y1 + (i + 1) * H1 / 2
        m = k.rng.uniform(-2.4, 2.4)
        for c, d in ((-5, m), (m, 5)):
            k.b("TravertineL" if i % 2 else "Travertine", a, a + D1 / 2 + .4, y - H1 / 2 - .2, y, c, d, w=.06, chip=.2)
    for s in (-1, 1):                                                                        # 계단 옆 낮은 턱
        for j in range(4):
            a = X1 + j * 2 * D1
            k.add("MarbleWall", [(x, y + o, s * z) for x, y in ((a + .04, Y1 + j * 2 * H1), (a + 2 * D1 - .04, Y1 + (j + 1) * 2 * H1)) for o in (-.6, 1.75) for z in (5, 5.55)])
        k.b("MarbleWall", X1 - 1.1, X1 + .1, Y1, Y1 + 2.5, *sorted((s * 4.9, s * 5.8)), chip=.4)
        k.drum("MarbleWall", X1 - .5, s * 5.35, .5, .3, Y1 + 2.5, Y1 + 3.1, 8)


def seats2(k, missing=()):
    """위 단: 앞 담(26~30) + 일곱 줄"""
    k.b("Concrete", 54.3, 57.2, 26, 31.2, -.99, .99, 1, w=0)
    for a, b, cs in ((26, 27.3, (-1, -.2, .5, 1)), (27.3, 28.8, (-1, -.55, .25, 1))):
        for c, d in zip(cs, cs[1:]):
            k.b("Travertine", 53.6, 54.5, a, b, c, d, 1)
    for f in (-.62, 0, .62):                                                                  # 담 앞 네모 판
        k.b("MarbleWall", 53.45, 53.75, 26.5, 28.5, f - .22, f + .22, 1, chip=.2)
        k.disc("TravertineD", (53.42, 27.5, f * 53.4 * T), (1, 0, 0), .42, .16, 8)
    k.b("MarbleWall", 53.2, 54.7, 28.8, 29.25, -1, .1, 1, chip=.4)
    k.b("MarbleWall", 53.2, 54.7, 28.8, 29.25, .1, 1, 1, chip=.4)
    seat_rows(k, X2, D2, Y2 - .3, H2, 7, missing=missing)


def stair2(k):
    """위 단 오르는 계단(칸 너비 전체, 폭 10 이상): 26 → 41"""
    n = 16
    for c, e, low in ((50.8, 57.6, 26), (57.4, 65.4, None)):
        k.add("Concrete", [(x, y, g * x * T) for x in (c, e) for y in ((25.9 + (x - 50.5) * 1.007), low - .4 if low else 25.4 + (x - 50.5) * 1.007) for g in (-.98, .98)])
    for i in range(n):
        a, y = 50.5 + i * .931, 26 + 15 * (i + 1) / n
        m = k.rng.uniform(-.4, .4)
        for c, d in ((-.93, m), (m, .93)):
            k.b("Travertine", a, a + 1.05, y - 1, y, c, d, 1, w=.05, chip=.18)
    for s in (-1, 1):
        for j in range(4):
            a, y = 53.5 + j * 2.98, 29.02 + j * 3
            k.add("MarbleWall", [(x, v + o, s * g * x * T) for x, v in ((a + .03, y), (a + 2.95, y + 3)) for o in (-.3, 1.9) for g in (.93, 1.03)])
        k.b("MarbleWall", 52.6, 53.7, 26, 31.4, *sorted((s * .92 * 53 * T, s * 1.12 * 53 * T)), chip=.5)
        k.drum("MarbleWall", 53.15, s * 1.02 * 53 * T, .55, .3, 31.4, 32.1, 8)


def vomitorium(k):
    """관람석 출입구: 회랑에서 나오는 폭 10 문 + 양옆 담 + 문 위 이마돌"""
    W, R, S = 5.0, 5.0, 31.0
    paving(k, 53.4, 59, 26, 3, 3, ("TravertineD", "Travertine"))
    voussoirs(k, 56.7, 58.95, R, S, 9, .9)
    for s in (-1, 1):
        for x0, x1 in ((53.5, 55.3), (55.3, 57.1), (57.1, 58.95)):
            top = Y2 + (int((x1 - X2) / D2) + 1) * H2 + .3
            ys = [26, 27.6, 29.2, 30.9] + ([top - .4] if top > 31.5 else [])
            for a, b in zip(ys, ys[1:]):
                k.b("Travertine", x0, x1, a, b, *sorted((s * W, s * (W + .95))))
            k.b("MarbleWall", x0 - .1, x1 + .05, ys[-1], ys[-1] + .45, *sorted((s * (W - .15), s * (W + 1.1))), chip=.4)
        for a, b in ((31, 32.8), (32.8, 34.6), (34.6, 36.5)):
            z, z2 = (math.sqrt(max(0, (R + .5) ** 2 - (y - S) ** 2)) for y in (a, min(b, S + R)))
            k.add("Travertine", [(x, y, s * q) for x in (56.9, 58.9) for y, q in ((a, z), (b, z2), (a, 5.95), (b, 5.95))])
        torch(k, 56.85, 32.2, s * 5.5, -1)
    k.b("MarbleWall", 56.5, 59, 36.5, 37.1, -5.9, -.4, chip=.4)
    k.b("MarbleWall", 56.5, 59, 36.5, 37.1, -.4, 5.9, chip=.4)
    k.b("Travertine", 56.9, 58.9, 37.1, 38.3, -3.2, 3.2, chip=.6)
    for z in (-1.6, 0, 1.6):
        k.b("TravertineL", 56.7, 57, 37.35, 38.05, z - .5, z + .5, chip=0)
    seat_rows(k, X2, D2, Y2 - .3, H2, 7, rows=(4, 5, 6))


# ================================================================ 모래판 둘레 담(8.6 → 12.6) · 문
def podium(k, kind, facets=(0,)):
    """둘레 담: P 네모 판 + 청동 방패 · B 맹수 문(쇠창살). 위에 청동 난간, 뒤에 좁은 귀족 자리"""
    for f in facets:
        k.at(f * A)
        k.b("Concrete", 33.6, 34.6, 7, 12.2, -.99, .99, 1, w=0)
        door = kind == "B"
        for a, b, cs in ((7.4, 9.3, (-1, -.25, .4, 1)), (9.3, 11, (-1, -.5, .2, 1)), (11, 12.2, (-1, -.1, .55, 1))):
            for c, d in zip(cs, cs[1:]):
                if door and a < 11:
                    c, d = (c, min(d, -.62)) if c < -.62 else (max(c, .62), d)
                    if c >= d:
                        continue
                k.b("Travertine", 33, 33.9, a, b, c, d, 1)
        k.b("MarbleWall", 32.7, 34.6, 12.2, 12.65, -1, .15, 1, chip=.35)
        k.b("MarbleWall", 32.7, 34.6, 12.2, 12.65, .15, 1, 1, chip=.35)
        k.b("Bronze", 32.62, 33.1, 11.7, 12.05, -1, 1, 1, w=.01, chip=0)                       # 청동 테
        if door:
            k.b("Iron", 33.8, 34, 7.4, 11, -.62, .62, 1, w=0, chip=0)
            for z in (-1.6, -.96, -.32, .32, .96, 1.6):
                k.rod("Iron", (33.2, 7.6, z), (33.2, 11, z), .11)
            for y in (8.9, 10.2):
                k.rod("Iron", (33.15, y, -2), (33.15, y, 2), .12)
            for s in (-1, 1):
                k.b("MarbleWall", 32.7, 33.7, 7.4, 11, *sorted((s * 1.98, s * 2.5)))
            k.b("MarbleWall", 32.55, 33.6, 10.95, 11.65, -2.7, 2.7, chip=.4)
            k.loop((32.45, 11.1, 0), (1, 0, .3))
        else:
            for z in (-.52, .52):
                k.b("MarbleWall", 32.85, 33.1, 9, 11.2, z - .34, z + .34, 1, chip=.25)
            k.disc("Verdigris", (32.8, 10.1, .52 * 33 * T), (1, 0, 0), .8, .22, 10)
            k.disc("Bronze", (32.68, 10.1, .52 * 33 * T), (1, 0, 0), .3, .3, 7)
        paving(k, 34.5, 36.4, 12.6, 1, 2, ("MarbleWall", "TravertineL"))
        for z in (-.95, -.32, .32):                                                              # 난간
            k.rod("Bronze", (33.4, 12.6, z * 33.4 * T), (33.4, 13.9, z * 33.4 * T), .1)
            k.disc("Bronze", (33.4, 14, z * 33.4 * T), (0, 1, 0), .2, .3, 6)
        k.rod("Bronze", (33.4, 13.75, -33.4 * T), (33.4, 13.75, 33.4 * T * (.32 if kind == "C" else 1)), .1)
        k.rod("Bronze", (33.4, 13.15, -33.4 * T), (33.4, 13.15, 33.4 * T), .07)
    k.at()


STEPS = 25                                                                                      # 문길 계단: 58.9 → 33.9, 26 → 8.6


def gate(k):
    """모래판으로 내려가는 문길(세 칸 너비, 폭 10.4): 하늘이 트인 계단 + 양옆 담 + 모래판 앞 검투사 문"""
    W = 5.2
    k.regions = outside(W + .9)
    seat_rows(k, X1, D1, Y1, H1, 8, (-1, 0, 1), missing={(6, -9), (3, 10)})
    walkway(k, (0,))
    podium(k, "P", (-1, 1))
    k.regions = [[]]
    rise = (26 - 8.6) / STEPS
    k.add("Concrete", [(x, y, z) for x, y in ((58.9, 25.6), (33.9, 8.2), (58.9, 22.5), (36, 7)) for z in (-W, W)])
    for i in range(STEPS):
        x1, y = 58.9 - i, 26 - (i + 1) * rise
        m = [k.rng.uniform(-2.6, -.6), k.rng.uniform(1, 3)] if i % 2 else [k.rng.uniform(-.8, .8)]
        cs = [-W] + m + [W]
        for c, d in zip(cs, cs[1:]):
            k.b("Travertine", x1 - 1, x1 + .25, y - .9, y, c, d, w=.05, chip=.14)
    for s in (-1, 1):
        x = 56.8
        for i in range(7):                                                                      # 옆 담: 계단을 따라 층층이
            x0, x1 = x - 3, x
            floor = 26 - (58.9 - x0) * rise
            top = max(13.2, min(26, Y1 + (x1 - X1) * H1 / D1)) + 1.2
            ys = [floor - .5] + [floor - .5 + (top - floor + .5) * q / 3 for q in (1, 2, 3)]
            for q, (a, b) in enumerate(zip(ys, ys[1:])):
                e = (q % 2) * .12
                k.b("Travertine", x0, x1, a, b, *sorted((s * (W + e * .3), s * (W + .9))))
            k.b("MarbleWall", x0 - .06, x1 + .06, top, top + .4, *sorted((s * (W - .15), s * (W + 1.1))), chip=.35)
            if i in (1, 4):
                k.loop((x0 + 1.5, floor + 3.5, s * (W - .08)), (.3, 0, 1))
                k.b("Iron", x0 + 1.35, x0 + 1.65, floor + 3.9, floor + 4.2, *sorted((s * (W - .3), s * (W + .1))), chip=0)
            x = x0
        for a, b in ((7.4, 9.8), (9.8, 11.8), (11.8, 13.8), (13.8, 15.6)):                       # 검투사 문 기둥벽
            k.b("Travertine", 33, 35.8, a, b, *sorted((s * W, s * (W + 1.9))))
        k.b("MarbleWall", 32.75, 36, 15.6, 16.1, *sorted((s * (W - .25), s * (W + 2.1))), chip=.3)
        for a, b in ((16.1, 17.7), (17.7, 19.4), (19.4, 21.3)):
            z, z2 = (math.sqrt(max(0, (W + .4) ** 2 - (y - 16.1) ** 2)) for y in (a, b))
            k.add("Travertine", [(x, y, s * q) for x in (33, 35.8) for y, q in ((a, z), (b, z2), (a, W + 1.9), (b, W + 1.9))])
        k.drum("MarbleWall", 32.8, s * (W + .95), .75, .72, 9.4, 14.6, 10)                       # 문 앞 반기둥
        k.b("MarbleWall", 31.9, 33.2, 7.6, 9.4, *sorted((s * (W + .05), s * (W + 1.85))), chip=.4)
        k.drum("MarbleWall", 32.8, s * (W + .95), .72, 1.05, 14.6, 15.2, 10)
        k.b("MarbleWall", 31.8, 33.2, 15.2, 15.6, *sorted((s * (W - .1), s * (W + 2))), chip=.4)
        torch(k, 35.9, 17.2, s * 5.7)
    voussoirs(k, 33, 35.8, W - .02, 16.1, 11, .9)
    for z0, z1 in ((-7.2, -2.6), (-2.6, 1.8), (1.8, 7.2)):
        k.b("Travertine", 32.8, 36, 22.2, 23, z0, z1)
        k.b("MarbleWall", 32.2, 36.4, 23, 23.8, z0, z1, chip=.5)
    k.b("Travertine", 33, 35.8, 21.3, 22.2, -7.1, -3.4)
    k.b("Travertine", 33, 35.8, 21.3, 22.2, 3.4, 7.1)
    k.b("Travertine", 33.3, 35.4, 23.8, 25.2, -2.6, 2.6, chip=.8)
    for s in (-1, 1):                                                                              # 문 위 엇갈린 글라디우스
        k.at(0, 32.7, 24.5, 0, s * 58)
        k.b("Bronze", -.1, .1, -1.6, 1.4, -.17, .17, chip=0, w=.02)
        k.b("Bronze", -.14, .14, 1.35, 1.6, -.5, .5, chip=0, w=.02)
    k.at()
    ash(k, 32.6, 36.2, 23.8, -6.8, -3, 0, .2)
    for i, z in enumerate((-3.9, -3.2, 3.2, 3.9)):                                                # 끌어올려진 쇠창살 끝
        k.rod("Iron", (34.4, 18.2, z), (34.4, 20 - .2 * (i % 2), z), .13)


# ================================================================ 귀빈석의 조각들(블렌더 좌표: 위 z, 앞 -y)
STONE, TRIM, DARK = "MarbleWall", "TravertineL", "TravertineD"


def throne(g):
    """황제의 대리석 옥좌: 두 단 받침 · 사자 다리 넷 · 옆판 포도덩굴 · 등받이 청동 월계관과 조개 박공 · 사자 머리 팔걸이 · 눌린 방석 · 발받침 · 걸쳐 둔 망토"""
    O.tier(g, STONE, 0, -.18, 0, 5.4, 3.5, [(.0, 0), (.02, .04), (.02, .24), (.09, .27), (.09, .33), (.05, .36)], [(1, -1, .36, .34), (-1, -1, .36, .12), (-1, 1, .36, .2)])
    O.tier(g, TRIM, 0, .12, .36, 4.5, 2.8, [(0, 0), (0, .2), (.07, .23), (.07, .3), (.03, .33)], [(-1, -1, .33, .2), (1, 1, .33, .16)])
    for i in range(9):                                                                     # 위 단 앞면의 세로 골
        O.bx(g, DARK, -2.0 + i * .5, -1.29, .42, .14, .05, .13, .02)
    z0 = .69
    for s in (-1, 1):                                                                       # 다리: 앞은 사자 다리, 뒤는 각진 기둥
        O.bx(g, STONE, s * 1.36, -1.0, z0, .62, .74, .12, .03)
        O.paw(g, STONE, O.T(s * 1.36, -.86, z0 + .12) @ S(.52, .56, .62))
        O.tier(g, STONE, s * 1.38, 1.0, z0, .56, .56, [(.05, 0), (.05, .12), (0, .17), (0, 1.3), (.04, 1.34), (.04, 1.5)])
    O.bx(g, STONE, 0, .22, z0 + .1, 2.4, 1.75, 1.36, .03)                                    # 앉는 몸
    M = front(0, -.66, z0 + .74)
    O.frame(g, TRIM, M, 2.1, .95, .09, .07)
    for s in (-1, 1):                                                                       # 앞판: 맞선 월계 가지와 가운데 꽃
        O.branch(g, TRIM, M @ O.T(s * .16, -.02, .02) @ RY(0 if s > 0 else math.pi) @ S(1, 1, s), .78, 6, .26, .02)
    for i in range(10):
        O.leaf(g, TRIM, M @ O.T(0, 0, .02) @ RZ(math.tau * i / 10) @ RY(-.25), .2 if i % 2 else .15, .08, .012, .1, 4)
    O.ball(g, TRIM, *(M @ Vector((0, 0, .05))), .05, seg=10)
    zs = z0 + 1.46
    O.tier(g, STONE, 0, .1, zs, 3.3, 2.5, [(-.08, 0), (-.06, .05), (.0, .09), (.02, .13), (.06, .15), (.06, .27), (.02, .31)], [(1, -1, .31, .13)])
    O.bead(g, TRIM, (-1.6, -1.2, zs + .09), (1.6, -1.2, zs + .09), .035, 30)
    zt = zs + .31                                                                           # 앉는 면 2.46
    for s in (-1, 1):                                                                       # 옆판: 위는 팔걸이, 바깥면에 포도덩굴
        O.bx(g, STONE, s * 1.46, .1, zt, .36, 1.95, .86, .03)
        M = O.T(s * 1.64, .1, zt + .43) @ RZ(s * math.pi / 2) @ RX(math.pi / 2)
        O.frame(g, TRIM, M, 1.78, .72, .06, .06)
        O.vine(g, TRIM, M @ O.T(0, 0, .0), 1.55, .62, 4, .026)
        M = O.T(s * 1.67, .22, z0 + .74) @ RZ(s * math.pi / 2) @ RX(math.pi / 2)              # 아래 옆면에도 덩굴 한 줄
        O.bx(g, STONE, s * 1.36, .1, z0 + .1, .5, 1.5, 1.36, .03)
        O.frame(g, TRIM, O.T(s * 1.61, .1, z0 + .74) @ RZ(s * math.pi / 2) @ RX(math.pi / 2), 1.25, .95, .07, .06)
        O.vine(g, TRIM, O.T(s * 1.61, .1, z0 + .74) @ RZ(s * math.pi / 2) @ RX(math.pi / 2), 1.08, .8, 2, .032)
        O.tier(g, STONE, s * 1.46, .06, zt + .86, .42, 2.1, [(-.02, 0), (.05, .05), (.07, .09), (.07, .15), (.03, .2)])
        O.tube(g, STONE, O.T(0, 0, 0), [(s * 1.24, -.95, zt + .97), (s * 1.24, .95, zt + .97)], .07, seg=10)
        M = front(s * 1.46, -.98, zt + .66)                                                   # 팔걸이 끝 소용돌이 원판
        O.turn(g, STONE, M, [(.27, -.1), (.29, .05), (.25, .12), (.2, .09), (.06, .1), (.05, .15), (.01, .17)], 24)
        O.tube(g, TRIM, M @ O.T(0, 0, .11), O.spiral(.21, .06, 2.2, 40, 0, s), .028, .014, 6)
        O.torus(g, "Bronze", O.T(s * 1.46, -1.13, zt + .32) @ RX(math.pi / 2 - .15), .16, .03, 20, 8)
        O.acanthus(g, TRIM, O.T(s * 1.46, -1.02, zt - .02) @ RX(math.pi / 2), .5, .34, .3, .03, 8, 8)
    # 등받이: 기둥 둘 사이 판, 위에 둥근 박공
    zb = zt
    O.bx(g, STONE, 0, 1.18, zb - .1, 3.05, .42, 2.5, .03)
    for s in (-1, 1):
        O.fluted(g, STONE, s * 1.42, .95, zb + 1.1, zb + 2.02, .13, .12, 10)
        O.lathe(g, STONE, s * 1.42, .95, zb + 1.02, [(.18, 0), (.18, .04), (.15, .07), (.14, .1)], 18)
        O.corinth(g, STONE, s * 1.42, .95, zb + 2.0, .12, .3)
    O.tier(g, STONE, 0, 1.08, zb + 2.3, 3.1, .62, O.cap(.12, .24), [(1, -1, .24, .16)])
    O.bead(g, TRIM, (-1.5, .74, zb + 2.33), (1.5, .74, zb + 2.33), .032, 28)
    n = 18                                                                                 # 둥근 박공(조개를 품은 활꼴)
    for r0, r1, y0, y1, m in ((0, 1.02, .98, 1.36, STONE), (.98, 1.14, .86, 1.4, STONE), (1.1, 1.24, .78, 1.42, TRIM)):
        for i in range(n):
            a, b = math.pi * i / n, math.pi * (i + 1) / n
            q = [(r * math.cos(t) * 1.16, zb + 2.52 + r * math.sin(t) * .82) for r, t in ((r0, a), (r1, a), (r1, b), (r0, b))]
            if not r0:
                q = [q[0], q[1], q[2]]
            O.R.prism(g[m], q, y0, y1)
    O.shell(g, TRIM, front(0, 1.0, zb + 2.56) @ S(1.12, .8, 1), .94, .24, 11, .05)
    for a in (-1.15, -.75, -.38, 0, .38, .75, 1.15):                                        # 박공 꼭대기 종려 잎
        O.leaf(g, TRIM, front(0, 1.05, zb + 3.5) @ RZ(math.pi / 2 + a) @ RY(-.12), .42 - .13 * abs(a), .13, .02, .15, 5)
    for s in (-1, 1):                                                                       # 귀 장식(종려 잎)
        for a in (-.8, -.4, 0, .4, .8):
            O.leaf(g, TRIM, front(s * 1.5, 1.05, zb + 2.54) @ RZ(math.pi / 2 + a - s * .1) @ RY(-.15), .36 - .1 * abs(a), .12, .02, .15, 4)
    M = front(0, .97, zb + 1.42)                                                             # 등판의 청동 월계관
    O.turn(g, STONE, M, [(.86, -.02), (.86, .03), (.8, .06), (.76, .02), (.2, .02)], 36)
    O.wreath(g, "Bronze", M @ O.T(0, .02, .06), .58, 15, .27, "Bronze", "Fabric")
    for i in range(12):                                                                     # 관 속 꽃 원판
        O.leaf(g, "Bronze", M @ O.T(0, 0, .05) @ RZ(math.tau * i / 12) @ RY(-.3), .3 if i % 2 else .2, .12, .015, .1, 4)
    O.ball(g, "Bronze", *(M @ Vector((0, 0, .1))), .08, seg=12)
    O.pillow(g, "Fabric", O.T(0, -.08, zt + .24) , 2.24, 2.0, .46, .42, "FabricL", "FabricL")
    path = O.curve([Vector((y, z, 0)) for y, z in ((1.5, 1.35), (1.49, 2.1), (1.46, 2.56), (1.1, 2.62), (.72, 2.58), (.68, 2.2), (.6, 1.65), (.36, 1.2), (-.05, 1.12), (-.45, 1.13), (-.62, 1.08))], 4)

    def cape(u, v):                                                                         # 등받이에서 한쪽 팔걸이로 걸쳐 흘러내린 망토
        x = 1.0 + .62 * u + .1 * math.sin(v * 5)
        i = min(int(v * (len(path) - 1)), len(path) - 2)
        p = path[i].lerp(path[i + 1], v * (len(path) - 1) - i)
        w = .05 * math.sin(u * 15 + v * 3) * (.5 + .7 * v)
        return Vector((x + .3 * w, p.x - w, zb + p.y + abs(w) * .8))
    O.sheet(g, "Fabric", cape, 20, 34, .05)
    O.fringe(g, "FabricL", O.T(1.36, -.6, zb + 1.08) @ RX(-.5), .6, 12, .22, .022)
    for s in (-1, 1):                                                                       # 발받침: 발톱 다리 넷 + 방석
        for y in (-1.92, -1.5):
            O.ball(g, "Bronze", s * .5, y, .44, .09, seg=12)
    O.tier(g, "Bronze", 0, -1.7, .5, 1.24, .66, [(0, 0), (.03, .03), (.03, .1), (0, .13)])
    O.pillow(g, "Fabric", O.T(0, -1.7, .72), 1.16, .58, .2, .15, "FabricL", None, False)


def relief_panel(g, kind):
    """단 앞면의 돋을새김 한 칸(원점 = 판 뒤 가운데): 두 겹 테 + 월계관 · 방패"""
    M = front(0, -.02, 0)
    O.bx(g, STONE, 0, 0, -1.08, 2.5, .24, 2.16, .04)
    M = front(0, -.12, 0)
    O.frame(g, TRIM, M, 2.3, 1.96, .12, .1)
    if kind == "wreath":
        O.wreath(g, "Bronze", M @ O.T(0, .02, .07), .62, 14, .29, "Bronze", "Bronze")
        for i in range(12):
            O.leaf(g, "Bronze", M @ O.T(0, 0, .04) @ RZ(math.tau * i / 12) @ RY(-.3), .26 if i % 2 else .18, .1, .015, .1, 4)
        O.ball(g, "Bronze", *(M @ Vector((0, 0, .09))), .07, seg=12)
    else:
        for a in (math.pi / 4, -math.pi / 4) if kind == "shield" else ():                       # 방패 뒤로 엇갈린 창
            O.rod(g, "Bronze", M @ RZ(a) @ Vector((0, -1.08, .06)), M @ RZ(a) @ Vector((0, .92, .06)), .035, seg=8)
            for q in (.92,):
                O.loft(g, "Bronze", M @ RZ(a) @ O.T(0, q, .06), [[(-.05, 0, 0), (0, 0, -.03), (.05, 0, 0), (0, 0, .03)], [(-.09, .1, 0), (0, .1, -.04), (.09, .1, 0), (0, .1, .04)], [(0, .32, 0)]])
        O.clipeus(g, "Bronze", "Verdigris", M @ O.T(0, 0, .06), .74, 36, None)


def standard(g):
    """불꽃 깃대(높이 약 10.8): 창끝 물미 · 청동 원판 셋 · 월계관 · 술 달린 붉은 기 · 청동 불그릇"""
    O.tier(g, STONE, 0, 0, 0, 1.1, 1.1, [(.1, 0), (.1, .16), (.04, .22), (0, .3), (0, .5), (-.12, .6)], [(1, -1, .6, .1)])
    O.rod(g, "Wood", (0, 0, .4), (0, 0, 9.0), .13, .1, 14)
    for z in (.62, 3.0, 5.9, 8.9):
        O.lathe(g, "Bronze", 0, 0, z, [(.13, 0), (.19, .03), (.19, .08), (.15, .12), (.19, .16), (.19, .2), (.13, .23)], 18)
    for z in (4.0, 4.75, 5.5):                                                                # 포상 원판(팔레라)
        M = front(0, -.12, z)
        O.turn(g, "Bronze", M, [(.33, -.03), (.35, .02), (.31, .07), (.27, .04), (.17, .05), (.14, .1), (.02, .12)], 24)
        for i in range(8):
            O.ball(g, "Bronze", *(M @ Vector((.22 * math.cos(math.tau * i / 8), .22 * math.sin(math.tau * i / 8), .05))), .03, seg=8)
    O.rod(g, "Bronze", (-1.12, -.16, 8.35), (1.12, -.16, 8.35), .06, seg=12)                  # 가로대와 매단 기
    for s in (-1, 1):
        O.ball(g, "Bronze", s * 1.17, -.16, 8.35, .11, seg=12)
        O.rope(g, "FabricL", O.sag((s * 1.05, -.16, 8.35), (0, -.12, 8.8), .02, 4), .025)
    M = front(0, -.24, 8.27)
    O.cloth(g, "Fabric", M, 1.9, 2.15, 0, .07, 3, 20, 10, .04, .1, 3)
    for x in (-.8, -.4, 0, .4, .8):
        O.torus(g, "Bronze", O.T(x, -.17, 8.34) @ RY(math.pi / 2), .09, .02, 12, 6)
    O.sheet(g, "FabricL", lambda u, v: M @ Vector(((u - .5) * 1.86, -1.62 - v * .1, .1 + .09 * math.sin(u * 3 * math.tau + 3 + 1.0))), 20, 1, .03)
    O.wreath(g, "FabricL", M @ O.T(0, -.85, .13), .42, 9, .22)
    O.fringe(g, "FabricL", M @ O.T(0, -1.98, .03), 1.8, 22, .24, .02)
    O.tier(g, "Bronze", 0, 0, 9.05, .5, .34, [(-.1, 0), (0, .05), (0, .16), (.06, .19), (.06, .25)])
    O.lathe(g, "Bronze", 0, 0, 9.28, [(.1, 0), (.12, .1), (.34, .24), (.46, .46), (.52, .5), (.52, .56), (.42, .56), (.34, .44)], 24)
    O.flame(g, 0, 0, 9.66, 1.1, .34, 5, "Lava")


def tripod(g):
    """귀빈석 화로(높이 3): 돋을새김 제단 받침 + 사자 다리 셋으로 받친 청동 그릇"""
    O.tier(g, STONE, 0, 0, 0, 1.3, 1.3, O.foot(.16, .3))
    O.bx(g, STONE, 0, 0, .3, 1.3, 1.3, 1.1, .02)
    O.tier(g, STONE, 0, 0, 1.4, 1.3, 1.3, O.cap(.16, .28), [(1, -1, .28, .13)])
    for k in range(4):                                                                        # 면마다 꽃줄
        M = RZ(math.pi / 2 * k) @ front(0, -.65, .92)
        O.frame(g, TRIM, M, 1.08, .86, .05, .04)
        for i in range(13):
            t = i / 12
            O.leaf(g, TRIM, M @ O.T(-.4 + .8 * t, .2 - .34 * math.sin(math.pi * t), .03) @ RZ(-.5 + t + (.5 if i % 2 else -.5)) @ RY(-.3), .18, .1, .015, .1, 4)
        for s in (-1, 1):
            O.tube(g, TRIM, M, [(s * .42, .24, .03), (s * .45, .05, .03), (s * .42, -.2, .02)], .025, .01, 6)
    for k in range(3):
        a = math.tau * k / 3
        O.paw(g, "Bronze", RZ(a) @ O.T(0, -.4, 1.68) @ S(.24, .24, .3), 1400)
        O.rod(g, "Bronze", RZ(a) @ Vector((0, -.38, 2.34)), RZ(a) @ Vector((0, -.5, 2.6)), .07, .05, 10)
    O.torus(g, "Bronze", O.T(0, 0, 1.95), .34, .035, 24, 6)
    O.lathe(g, "Bronze", 0, 0, 2.3, [(.12, 0), (.4, .06), (.68, .22), (.8, .42), (.84, .5), (.94, .54), (.95, .62), (.84, .64), (.78, .54)], 32)
    for i in range(20):                                                                       # 그릇 배의 불룩 골
        a = math.tau * i / 20
        O.tube(g, "Bronze", RZ(a), [(.42, 0, 2.36), (.68, 0, 2.5), (.79, 0, 2.7)], .045, .06, 6)
    for i in range(24):
        a = math.tau * i / 24
        O.ball(g, "Bronze", .95 * math.cos(a), .95 * math.sin(a), 2.88, .04, seg=6)
    O.coals(g, 0, 0, 2.86, .78, 14, None, "BasaltLight")


def awning(g, m, w, ln, drop, tear, seed):
    """지붕보에서 뒤(+y)로 늘어진 찢긴 차양 한 폭: 밧줄 고리 · 솔기 · 너덜한 끝"""
    rnd = random.Random(seed)
    nu, nv = 14, 14
    cut = [1 - tear * rnd.random() for _ in range(nu + 1)]

    def f(u, v):
        k = v * cut[round(u * nu)]
        return Vector(((u - .5) * w * (1 - .1 * k), k * ln, -drop * k - .42 * math.sin(math.pi * u) * (.35 + .5 * k) - .5 * k * k + .06 * math.sin(u * 19 + v * 6)))
    O.sheet(g, m, f, nu, nv, .05)
    for q in (.17, .5, .83):                                                                  # 솔기
        O.tube(g, m, O.T(0, 0, .035), [f(q, i / 10) for i in range(11)], .035, .03, 5)
    for i in range(5):
        p = f(i / 4, 0)
        O.torus(g, "FabricL", O.T(p.x, -.1, .06) @ RY(math.pi / 2) @ RX(.3), .13, .03, 12, 5)
    for i in range(0, nu, 3):                                                                # 풀린 실
        p = f(i / nu, 1)
        O.tube(g, "FabricL", O.T(*p), [(0, 0, 0), (.04, .05, -.25), (-.02, .06, -.5 - .1 * (i % 4))], .02, .012, 4)


def order_column(g, h, whole=True):
    """귀빈석 기둥(반지름 .74): 네모 받침 · 아티카 밑 · 세로골 몸 · 코린트 머리"""
    O.tier(g, STONE, 0, 0, 0, 1.9, 1.9, [(.08, 0), (.08, .3), (.03, .36), (0, .42)], [(1, -1, .42, .16)])
    O.attic(g, STONE, 0, 0, .42, .74, .62, False)
    z, i = 1.04, 0
    top = h - 1.35 if whole else h
    while z < top - .05:
        e = min(top, z + 2.7)
        r = .72 - .012 * z
        O.fluted(g, STONE, 0, 0, z + .015, e - .015, r, r - .02, 18, 1.1 if not whole and e == top else 0, ph=.03 * ((i * 5) % 3 - 1))
        z, i = e, i + 1
    if whole:
        O.corinth(g, TRIM, 0, 0, h - 1.35, .66, 1.35)


def pulvinar(k):
    """귀빈석(세 칸 너비): 대리석 단 16.6 + 기둥 넷 + 부러진 지붕보 + 옥좌 + 독수리 깃대"""
    seat_rows(k, X1, D1, Y1, H1, 8, (-1, 0, 1), rows=(4, 5, 6, 7), missing={(7, 1), (6, -10)})
    k.regions = outside(9)
    seat_rows(k, X1, D1, Y1, H1, 8, (-1, 0, 1), rows=(0, 1, 2, 3))
    k.regions = [[]]
    k.b("MarbleWall", 34.8, 43, 10, 16, -9, 9, w=0, chip=0)
    for i in range(4):                                                                             # 바닥: 테 두른 네모 돌과 붉은 돌
        for j in range(7):
            k.b("MarbleWall" if (i + j) % 2 else "Brick", 34.9 + i * 2.02, 36.92 + i * 2.02, 16, 16.6, -8.9 + j * 2.54, -6.36 + j * 2.54, w=.03, chip=.1)
            if (i + j) % 2 == 0:
                k.at(math.pi / 4, 0, 0, 0)
                k.at()
                k.add("TravertineL", [(35.91 + i * 2.02 + a, y, -7.63 + j * 2.54 + c) for y in (16.5, 16.63) for a, c in ((-.55, 0), (0, -.7), (.55, 0), (0, .7))])
    for z0, z1 in ((-9.2, -3), (-3, 3.4), (3.4, 9.2)):
        k.b("MarbleWall", 34.4, 35.2, 15.7, 16.75, z0, z1, chip=.4)
    for z in range(-17, 18):                                                                       # 처마 밑 이빨
        k.b("TravertineL", 34.5, 34.9, 15.45, 15.7, z * .52 - .15, z * .52 + .15, chip=.05, w=.02)
    for z in (-6.6, -3.3, 0, 3.3, 6.6):                                                            # 앞 돋을새김(월계관·방패)
        k.at(0, 34.72, 14.3, z, ry=90).rich(relief_panel, "shield" if abs(z) == 3.3 else "wreath")
    for x, z, top in ((36.2, -7.6, 26), (36.2, 7.6, 26), (41.8, -7.6, 26), (41.8, 7.6, 22.6)):
        k.at(0, x, 16.6, z, ry=90).rich(order_column, top - 16.6, top == 26)
    k.at()
    for a, b in ((-8.8, -2.6), (-2.6, 3), (3, 8.8)):
        k.b("MarbleWall", 35.3, 37.1, 26, 27.1, a, b, chip=.3)
        k.b("TravertineL", 34.9, 37.4, 27.1, 27.9, a, b, chip=.5)
        n = int((b - a) / .55)
        for i in range(n):
            z = a + (i + .5) * (b - a) / n
            k.b("MarbleWall", 35.02, 35.4, 26.8, 27.1, z - .15, z + .15, chip=.1, w=.02)
    k.b("MarbleWall", 37.1, 42.6, 26, 27.1, -8.5, -6.8, chip=.3)
    k.b("TravertineL", 37.4, 42.9, 27.1, 27.8, -8.8, -6.5, chip=.6)
    for i, (z, ln, dr, te) in enumerate(((-6.1, 5.6, 1.6, .25), (-3.5, 5.0, 1.9, .5), (-.9, 3.6, 2.0, .55), (1.7, 2.5, 1.9, .7), (4.3, 3.4, 2.1, .5), (6.8, 2.0, 1.6, .7))):   # 지붕 천(찢김)
        k.at(0, 37.15, 27.0, z, ry=90).rich(awning, "FabricL" if i % 2 else "Fabric", 2.5, ln, dr, te, i + 3)
    k.at()
    k.rod("FabricL", (37.15, 27.05, -7.4), (37.15, 27.05, 7.9), .06)
    k.at(0, 40.2, 16.6, 0, ry=90).rich(throne)
    k.at(0, 37.4, 16.6, 5.2, ry=90).rich(standard)
    for z in (-8.0, 8.0):                                                                             # 옆 화로(불은 놓는 표에서)
        k.at(0, 39, 16.6, z, ry=90).rich(tripod)
    k.at()
    podium(k, "P", (-1, 0, 1))


# ================================================================ 무너진 자리
def seats1_ruin(k, side):
    """아래 단 끝: 관람석이 side 쪽으로 주저앉아 벽돌 방사벽·콘크리트 속·쪼개진 받침 아치가 보인다"""
    k.H = lambda x, z: 26.8 - 11 * max(0, (z / (x * T) * side + .75) / 1.75) ** 1.3 + .7 * math.sin(x * 1.7) + .5 * math.sin(z * 2.3)
    seat_rows(k, X1, D1, Y1, H1, 8, missing={(4, 1), (6, 0)}, split=3)
    k.H = None
    s = side
    for i, (x0, x1, top) in enumerate(((36.8, 39.4, 12.2), (39.4, 42, 14.4), (42, 44.6, 17), (44.6, 47, 19.4), (47, 49.4, 21.8))):    # 방사벽(벽돌)
        k.b("Brick", x0, x1, 8, top - 3.4 + (i % 2) * .6, *sorted((s * x0 * T * .7, s * x0 * T * .98)), w=.1, chip=.5)
        k.b("Concrete", x0 + .1, x1 + .2, top - 4, top - .4, *sorted((s * x0 * T * .35, s * x0 * T * .96)), w=.5, chip=1)
    for i in range(5):                                                                              # 드러난 받침 아치
        a0, a1 = math.pi * (i + .06) / 7, math.pi * (i + .94) / 7
        k.add("Travertine", [(43 + math.cos(a) * r, 11.4 + math.sin(a) * r, s * z) for a in (a0, a1) for r in (2.5, 3.4) for z in (43 * T * .8, 43 * T * 1.06)])
    for x, y, z, sz, ry in ((38, 10.4, .3, 1.4, 20), (41, 12, .9, 1.6, 50), (44.5, 15, .6, 1.3, 70), (47.6, 19, .8, 1.5, 15), (40, 9.4, 1.05, 1.1, 80)):
        k.at(0, x, y, s * z * x * T, 24, ry, -18)
        k.b("Travertine", -sz * 1.2, sz * 1.2, -.42, .42, -sz * .7, sz * .7, w=.12, chip=.8)
    k.at()


def seats2_ruin(k, side):
    k.H = lambda x, z: 41.5 - 13 * max(0, (z / (x * T) * side + .7) / 1.7) ** 1.2 + .8 * math.sin(x * 1.3 + z)
    seats2(k, {(3, 0), (5, 1)})
    k.H = None
    s = side
    for x0, x1, y in ((49.6, 52.4, 25.6), (52.4, 55.6, 26.4), (55.6, 58.8, 27.6)):                    # 둘레길 밑 콘크리트가 드러난다
        k.b("Concrete", x0, x1, y - 6, y, *sorted((s * x0 * T * .55, -s * x0 * T * .97)), w=.5, chip=1)
    k.b("Brick", 54.4, 58.6, 26, 29.4, *sorted((s * 3.6, s * 5.2)), w=.2, chip=1)
    k.b("Concrete", 55, 60, 28, 31, *sorted((s * 1.6, s * 4.6)), w=.6, chip=1)
    for x, y, z, sz in ((54.8, 30.2, 3.6, 1.2), (57.6, 31.4, 2.8, 1.5), (60, 27, 4.4, 1.3)):
        k.at(0, x, y, s * z, -16, x * 9, 22)
        k.b("Travertine", -sz * 1.2, sz * 1.2, -.42, .42, -sz * .7, sz * .7, w=.12, chip=.8)
    k.at()


def vault_stub(k, side):
    """회랑 천장이 부러져 끝난 단면: 콘크리트 두께 속 벽돌 갈비"""
    s = side
    for i in range(3):
        a0, a1 = math.pi * i / 9, math.pi * (i + 1) / 9
        for m, r0, r1, z1 in (("Brick", RV - .3, RV + .7, -.2 - .22 * i), ("Concrete", RV + .7, RV + 2, -.35 - .2 * i)):
            pts = [(XC + math.cos(a) * r, SV + math.sin(a) * r, 0) for a in (a0, a1) for r in (r0, r1)]
            k.add(m, [(x, y, s * f * x * T) for x, y, _ in pts for f in (-1.02, z1)])


def chunk_arch(k):
    """떨어진 아치 토막: 쐐기돌 다섯이 붙은 채 비스듬히 박힘"""
    k.at(0, 0, 0, 0, 14, 0, 12)
    for i in range(5):
        a0, a1 = math.pi * (.16 + i * .1) + .01, math.pi * (.16 + (i + 1) * .1) - .01
        k.add("Travertine", [(x, -1.6 + math.sin(a) * r, math.cos(a) * r) for a in (a0, a1) for r in (5.3, 6.3) for x in (-1.6, 1.6)])
        k.add("Concrete", [(x, -1.6 + math.sin(a) * r, math.cos(a) * r) for a in (a0 + .02, a1 - .02) for r in (6.3, 7.3 + (i % 2) * .5) for x in (-1.2, 1.1)])
    ash(k, -1.2, 1.2, 5.6, -1, 2, 0)
    k.at(0, 1.6, .5, -4.4, 20, 30, 8)
    k.b("Travertine", -1.2, 1.2, -.7, .7, -.9, .9, chip=1)
    k.at()


def chunk_seat(k):
    """미끄러진 관람석 덩어리: 세 줄이 붙은 콘크리트"""
    k.at(0, 0, .4, 0, 9, 0, -14)
    k.add("Concrete", [(x, y, z) for x, y in ((-3, -1.6), (3, -1.6), (-3, .1), (2.8, 3.4)) for z in (-3.4, 3.6)])
    for j in range(3):
        a, top = -3 + j * 1.95, .5 + j * 1.55
        for c, d in ((-3.6, .2 - j * .5), (.2 - j * .5, 3.7 - j * .3)):
            k.b("TravertineD", a + .2, a + 2.2, top - 1.6, top - .4, c, d)
            k.b("Travertine", a - .06, a + 2.1, top - .4, top, c, d, w=.1, chip=.5)
        ash(k, a + .2, a + 1.7, top, -2.4, 1, 0)
    k.at()


def chunk_col(k):
    """넘어진 기둥: 북 넷 + 도리아 머리"""
    for i, (x, r, rz, ry) in enumerate(((-4.6, 1.06, 90, 0), (-1.9, 1.04, 88, 4), (.9, 1, 94, -6), (3.7, .97, 86, 16))):
        k.at(0, x, .8, i * .25 * (-1) ** i, 0, ry, rz)
        k.drum("Travertine", 0, 0, r, r - .03, -1.3, 1.3, 10)
    k.at(0, 6.4, .7, 1.2, 0, 34, 70)
    k.drum("MarbleWall", 0, 0, .95, 1.35, -.3, .4, 10)
    k.b("MarbleWall", -1.5, 1.5, .4, .95, -1.5, 1.5, chip=1)
    k.at()


def chunk_wall(k):
    """쓰러진 바깥벽 덩어리: 켜쌓기 + 처마"""
    k.at(0, 0, .8, 0, -10, 0, 74)
    courses(k, -1.6, 1.6, -3, .2, [-3, -1.5, 0, 1.5, 3])
    courses(k, -1.6, 1.6, .2, 3.2, [-3, -1.5, 0, 1.5], 1)
    k.b("Concrete", -1.2, 1.2, -4, 3.6, -2.4, 2.4, w=.4, chip=1)
    k.b("MarbleWall", -2, 2.6, 3, 3.9, -3.2, .4, chip=.6)
    for z in (-2.6, -1.9, -1.2, -.5):
        k.b("TravertineD", 1.7, 2.2, 2.65, 3.02, z - .2, z + .2, chip=0)
    k.at()


# ================================================================ 모래판 물건 · 깃대
def rack(k):
    """무기 걸이: 나무 틀 + 창 셋 + 글라디우스 둘 + 큰 방패 둘"""
    for z in (-2.6, 2.6):
        k.b("Wood", -.22, .22, 0, 4.6, z - .22, z + .22, chip=.2)
        k.b("Wood", -1.1, 1.1, 0, .4, z - .28, z + .28)
        k.rod("Wood", (-1, .3, z), (0, 2, z), .14)
    for y in (1.5, 3.9):
        k.b("Wood", -.3, .16, y, y + .35, -2.9, 2.9)
    for i, z in enumerate((-1.9, -1.1, .2)):
        k.rod("Wood", (.7, .1, z), (.12, 6.2, z + .2), .09)
        k.add("Iron", [(.12 + a, 6.2 + b, z + .2 + c) for a, b, c in ((-.05, 0, 0), (.05, 0, 0), (0, .35, .2), (0, .35, -.2), (-.02, 1.3, 0))])
    for z in (1, 1.8):
        k.b("Bronze", .16, .28, 1.4, 3.4, z - .14, z + .14, chip=0, w=.02)
        k.b("Wood", .14, .3, 3.5, 4.2, z - .09, z + .09, chip=0)
        k.b("Bronze", .1, .34, 3.4, 3.52, z - .34, z + .34, chip=0)
    k.at(0, .95, 1.5, 2.9, 0, 12, 14)
    k.add("Fabric", [(x, y, z) for y in (-1.5, 1.5) for x, z in ((0, -1), (.35, -.5), (.35, .5), (0, 1), (-.12, -1), (.22, 0), (-.12, 1))])
    k.disc("Bronze", (.42, 0, 0), (1, 0, 0), .4, .3, 8)
    k.at(0, 1.3, .3, -2.4, 0, 40, 78)
    k.disc("Bronze", (0, 0, 0), (1, 0, 0), 1.15, .2, 12)
    k.disc("Verdigris", (.12, 0, 0), (1, 0, 0), .7, .2, 10)
    k.at()


def palus(k):
    """연습 말뚝: 칼자국 난 기둥 + 밧줄 + 기댄 나무칼"""
    k.drum("Wood", 0, 0, .55, .5, 0, 5.4, 8, tilt=.2)
    for y in (1.6, 3.4, 3.7):
        k.drum("FabricL", 0, 0, .64, .64, y, y + .28, 8)
    for y, a in ((2.4, .3), (2.9, 1.4), (4.3, 2.2)):
        k.at(0, 0, y, 0, 0, math.degrees(a), 18)
        k.b("TravertineL", .4, .57, -.05, .05, -.3, .3, chip=0, w=.01)
    k.at()
    k.drum("BasaltLight", 0, 0, 1.3, 1, -.2, .35, 8)
    k.rod("Wood", (1.5, .1, .3), (.5, 3.2, .1), .11)
    k.rod("Wood", (.72, 2.5, -.2), (.68, 2.6, .5), .09)


def arena_col(k):
    """모래판의 부서진 기념 기둥: 네모 받침 + 세로골 기둥 밑동 + 쓰러진 토막"""
    k.b("Travertine", -2, 2, -.4, .7, -2, 2, chip=.6)
    k.b("MarbleWall", -1.6, 1.6, .7, 2.6, -1.6, 1.6, chip=.4)
    k.b("MarbleWall", -1.8, 1.8, 2.6, 3, -1.8, 1.8, chip=.5)
    for x, z in ((1.62, 0), (-1.62, 0), (0, 1.62), (0, -1.62)):
        k.disc("Verdigris", (x, 1.65, z), (x, 0, z), .6, .14, 9)
    k.drum("MarbleWall", 0, 0, 1.4, 1.35, 3, 3.5, 12)
    k.drum("MarbleWall", 0, 0, 1.15, 1.12, 3.5, 6, 12)
    k.drum("MarbleWall", .05, .05, 1.12, 1.1, 6.03, 8.6, 12, .2, .75)
    for i in range(12):
        a = math.tau * i / 12
        k.b("TravertineL", math.cos(a) * 1.14 - .07, math.cos(a) * 1.14 + .07, 3.6, 5.9, math.sin(a) * 1.14 - .07, math.sin(a) * 1.14 + .07, chip=0, w=.01, gap=0)
    k.at(0, 4.4, .75, 1.6, 0, 26, 88)
    k.drum("MarbleWall", 0, 0, 1.1, 1.08, -1.7, 1.7, 12, tilt=.5)
    k.at(0, 3, .3, -2.6, 14, 50, 20)
    k.b("MarbleWall", -.8, .8, -.5, .5, -.7, .7, chip=1, w=.2)
    k.at()


def mast(k):
    """차양 돛대(칸 경계): 받침 돌에 선 나무 돛대 + 쇠 띠 + 안쪽으로 뻗은 활대와 찢긴 차양"""
    x = 73.1
    k.rod("Wood", (x, 54.6, 0), (x - .1, 60.7, 0), .34, 7)
    for y in (55.2, 57.9, 60.2):
        k.disc("Iron", (x - .03, y, 0), (0, 1, 0), .44, .3, 8)
    k.rod("Wood", (x, 59.4, 0), (60.6, 56.4, 0), .2, 6)
    k.rod("FabricL", (x, 60.5, 0), (61.2, 56.8, 0), .07, 4)
    k.rod("FabricL", (69.4, 57.1, 3), (66, 57.7, 0), .06, 4)
    for i, (a, ln) in enumerate(((70.6, 5.4), (68.2, 7.6), (65.9, 4), (63.6, 8.2), (61.6, 5))):   # 활대에서 늘어진 천 조각
        y = 59.4 - (x - a) * .24
        w = 2.2
        for q in range(2):
            y0, y1 = y - ln * q / 2, y - ln * (q + 1) / 2
            s = .5 * q
            k.add("Fabric" if i % 2 else "FabricL", [(a - w / 2 + (.25 * q if v == 1 else 0) + u * (w - (.5 if v and q else 0)), yy, z + o + .35 * (q + v)) for v, yy in ((0, y0), (1, y1)) for u in (0, 1) for z, o in ((s * .7 - .06, 0), (s * .7 + .06, 0))])


def bench(k):
    """아치 속 돌 걸상(둘레 방향으로 길다) + 놓고 간 투구"""
    for z in (-2, 2):
        k.b("TravertineD", -.6, .6, 0, 1.2, z - .3, z + .3, chip=.3)
        k.b("MarbleWall", -.8, .8, .95, 1.25, z - .42, z + .42)
    k.b("Travertine", -.95, .95, 1.25, 1.65, -2.9, .3, chip=.4)
    k.b("Travertine", -.95, .95, 1.25, 1.65, .3, 2.9, chip=.6)
    k.drum("Bronze", 0, 1.4, .5, .42, 1.65, 2.2, 8)
    k.drum("Bronze", 0, 1.4, .42, .14, 2.2, 2.6, 8)
    k.b("Fabric", -.6, .6, 2.45, 3, 1.33, 1.47, chip=1, w=.12)
    k.b("Bronze", .3, .62, 1.7, 2.1, .95, 1.85, chip=0)


def jars(k):
    """항아리 셋(하나는 깨져 누움) + 나무 상자"""
    def jar(sc, broken=False):
        for r0, r1, y0, y1 in ((.2, .62, 0, .9), (.62, .66, .9, 1.5), (.66, .3, 1.5, 2.1)) + (() if broken else ((.24, .24, 2.1, 2.5), (.36, .36, 2.5, 2.66))):
            k.drum("Brick", 0, 0, r0 * sc, r1 * sc, y0 * sc, y1 * sc, 9)
        if not broken:
            for z in (-1, 1):
                k.rod("Brick", (0, 2.5 * sc, z * .3 * sc), (0, 1.7 * sc, z * .74 * sc), .08 * sc, 4)
    k.at(0, 0, 0, -1.2)
    jar(1.1)
    k.at(0, .5, 0, .3)
    jar(.9)
    k.at(0, .9, .55, 1.4, 0, 30, 84)
    jar(.95, True)
    k.at(0, -.5, 0, 1.5, 0, 14)
    k.b("Wood", -.9, .9, 0, 1.6, -.9, .9, chip=0, w=.02)
    for y in (.1, 1.3):
        k.b("Iron", -.96, .96, y, y + .22, -.96, .96, chip=0, w=0)
    for z in (-.55, 0, .55):
        k.b("Wood", -.94, .94, 1.6, 1.72, z - .24, z + .24, chip=.3)
    k.at()


def barrier(k):
    """아치를 반쯤 막은 돌난간(가운데가 부서짐)"""
    for z0, z1, h in ((-5, -3.6, 3.4), (-3.6, -2.1, 3.4), (3, 5, 3.4)):
        k.b("TravertineD", -.55, .55, 0, .6, z0, z1)
        k.b("Travertine", -.35, .35, .6, h - .5, z0, z1, chip=.4)
        k.b("MarbleWall", -.55, .55, h - .5, h, z0, z1, chip=.5)
    for z, y in ((-4.3, 1.7), (-2.85, 1.7), (4, 1.7)):                                      # 격자 무늬
        for a in (-45, 45):
            k.at(0, .36, y, z, a)
            k.b("TravertineL", -.05, .12, -1, 1, -.12, .12, chip=0, w=.02)
            k.at(0, -.36, y, z, a)
            k.b("TravertineL", -.12, .05, -1, 1, -.12, .12, chip=0, w=.02)
    k.at(0, .4, .4, .4, 10, 28, 16)
    k.b("Travertine", -.4, .4, -.7, .7, -1.1, 1.1, chip=1, w=.15)
    k.at(0, -.9, .2, -1, 0, 60, 8)
    k.b("MarbleWall", -.5, .5, -.25, .25, -.6, .6, chip=1, w=.12)
    k.at()


def subwall(k):
    """주저앉은 자리에 드러난 밑벽(폭 9, 윗면 0 아래로 12): 벽돌 켜 + 트래버틴 받침 아치 + 콘크리트 속. +x 를 본다"""
    k.b("Concrete", -1.2, .1, -12, -.6, -4.4, 4.4, w=.2, chip=0)
    for j in range(12):
        n = 4 if j % 2 else 5
        for i in range(n):
            z0, z1 = -4.5 + 9 * i / n, -4.5 + 9 * (i + 1) / n
            zm, ym = (z0 + z1) / 2, -11.5 + j * .95
            if math.hypot(zm, ym + 7.2) < 3.1 or (abs(zm) < 2.6 and ym < -7.2) or k.rng.random() < .1:
                continue
            k.b("Brick" if k.rng.random() < .8 else "TravertineD", -.4, .5 + k.rng.uniform(-.08, .14), ym - .47, ym + .47, z0, z1, w=.06, chip=.25)
    for i in range(9):
        a0, a1 = math.pi * i / 9 + .012, math.pi * (i + 1) / 9 - .012
        k.add("Travertine", [(x, -7.2 + math.sin(a) * r, math.cos(a) * r) for a in (a0, a1) for r in (2.5, 3.4) for x in (-.3, .75 + .12 * (i % 2))])
    for s in (-1, 1):
        for y in (-12, -10.4, -8.8):
            k.b("Travertine", -.3, .8, y, y + 1.6, *sorted((s * 2.5, s * 3.5)))
    for z, h, w in ((-3.6, .2, 1.1), (-1.6, -.3, 1.2), (.7, .5, 1.3), (3, 0, 1.4)):
        k.b("Concrete", -1.4, .6, -1.6, h, z - w, z + w, w=.4, chip=1)
    k.b("Travertine", -1.6, .9, -.5, .15, -4.4, -2.2, chip=1)
    k.b("Travertine", -1.6, .8, -.4, .25, 1.6, 4.3, chip=1)


def cippus(k):
    """투기장 둘레 경계석: 비스듬히 선 돌 + 쇠고리 + 끊어진 사슬"""
    k.at(0, 0, 0, 0, 3, 0, -5)
    k.b("TravertineD", -.95, .95, -.6, .5, -1.05, 1.05, chip=.5)
    k.add("Travertine", [(x * w, y, z * w * 1.15) for y, w in ((.4, .78), (4, .62)) for x in (-1, 1) for z in (-1, 1)] + [(x * .35, 4.7, z * .45) for x in (-1, 1) for z in (-1, 1)])
    k.b("MarbleWall", -.84, .84, 3, 3.35, -.95, .95, chip=.5)
    k.b("TravertineD", .6, .84, 1.1, 2.6, -.5, .5, chip=.3)
    k.loop((.95, 2.7, 0), (1, 0, .2), .3)
    for x, z, r in ((1.3, .9, .4), (-1, -1.1, .3)):
        k.b("Travertine", x - r, x + r, -.1, r, z - r, z + r, chip=1, w=.12)
    k.at()


def drape(k):
    """관람석 줄을 따라 흘러내린 찢긴 차양 천(아래 단)"""
    for q, (f0, f1, j0, j1) in enumerate(((-.7, -.3, 2, 7), (-.26, .16, 3, 7), (.2, .5, 4, 7))):
        for j in range(j0, j1):
            x, top = X1 + j * D1, Y1 + (j + 1) * H1
            m = "Fabric" if q != 1 else "FabricL"
            w = .05 * math.sin(j * 2 + q)
            k.add(m, [(xx, y, (f + w) * xx * T) for xx in (x - .16, x + D1 - .1) for y in (top + .05, top + .17) for f in (f0, f1)])
            if j > j0:
                k.add(m, [(xx, y, (f + w) * xx * T) for xx in (x - .24, x - .12) for y in (top - H1 + .1, top + .16) for f in (f0, f1)])
    k.at(0, X1 + 4.4 * D1, Y1 + 6.6 * H1, 2.4, 0, 60, 24)
    k.b("Wood", -.18, .18, -.18, .18, -4, 3.4, chip=0)
    k.disc("Iron", (0, 0, -2.4), (0, 0, 1), .3, .3, 7)
    k.at()


def gate_mark(k):
    """문 표시: 문 위 청동 독수리판 + 문 양옆 깃대(글자 없음)"""
    k.b("MarbleWall", XO + .1, XO + 1.6, 41.1, 41.6, -2.6, 2.6, chip=.3)
    k.disc("Verdigris", (XO + .8, 43.1, 0), (1, 0, 0), 1.6, .4, 12)
    k.disc("Bronze", (XO + 1, 43.1, 0), (1, 0, 0), 1.15, .4, 12)
    for s in (-1, 1):
        k.add("Bronze", [(XO + 1.2 + a, 43 + b, s * c) for a, b, c in ((-.1, -.4, 0), (.16, -.4, 0), (0, .3, 0), (0, .5, 1.7), (0, 1.3, 2.2), (.1, .7, 1.2))])
        k.disc("Bronze", (XO + .9, 42, s * 2), (1, 0, 0), .42, .3, 8)
        z = s * 6.98                                                                        # 반기둥 앞 깃발
        k.rod("Wood", (XO + 1.5, 37.4, z - s * 1.9), (XO + 1.5, 37.4, z + s * 1.4), .12)
        k.rod("Iron", (XO + .2, 37.4, z), (XO + 1.6, 37.4, z), .1)
        for i, (ln, m) in enumerate(((5.6, "Fabric"), (4.2, "FabricL"), (6.4, "Fabric"))):
            a = z - .95 + i * .78 - s * .25
            k.add(m, [(XO + 1.5 + o, y, a + g) for o in (-.05, .06) for y, gs in ((37.4, (-.38, .38)), (37.4 - ln * .85, (-.36, .36)), (37.4 - ln, (.1 - .2 * i,))) for g in gs])


def build_all():
    def new(name, fn, *a, seed=1, H=None, **kw):
        k = Kit(name, seed)
        k.H = H
        fn(k, *a, **kw)
    new("Colo_PierD", pier_d)
    new("Colo_PierDStub", pier_d, H=lambda x, z: 33.6 + 1.2 * math.sin(x * 2 + z * 1.7) + z * .6)
    new("Colo_PierDLow", pier_d, H=lambda x, z: 29.6 + 1.1 * math.sin(x * 2.6 - z * 1.3) - z * .5)
    new("Colo_ArchD", arch_d)
    new("Colo_ArchD2", arch_d, seed=2)
    new("Colo_ArchDL", arch_d, "L")
    new("Colo_ArchDR", arch_d, "R")
    new("Colo_PierI", pier_i)
    new("Colo_PierIStub", pier_i, H=lambda x, z: 46 + 1.2 * math.sin(x * 2 + z * 1.7) + z * .7)
    new("Colo_ArchI", arch_i)
    new("Colo_ArchI2", arch_i, seed=2)
    new("Colo_ArchIL", arch_i, "L")
    new("Colo_ArchIR", arch_i, "R")
    new("Colo_AtticA", attic, "A")
    new("Colo_AtticB", attic, "B")
    new("Colo_AtticL", attic, "C", H=tower_cut(1, 58, 51.4))                                  # z- 쪽이 높다
    new("Colo_AtticR", attic, "C", H=tower_cut(-1, 58, 51.4))
    new("Colo_CorrN", corridor, "N")
    new("Colo_CorrW", corridor, "W")
    new("Colo_CorrRuin", corridor_ruin)
    new("Colo_CorrTall", corridor_tall)
    k = Kit("Colo_CorrVom")
    paving(k, 58.9, 69.2, 26, 5, 4)
    vault(k)
    new("Colo_Seats1A", seats1)
    new("Colo_Seats1B", seats1, {(5, 1), (1, 0)}, seed=2)
    new("Colo_Aisle1", aisle)
    new("Colo_Gate", gate)
    new("Colo_Pulvinar", pulvinar)
    new("Colo_Walk", walkway)
    new("Colo_Seats2A", seats2)
    new("Colo_Seats2B", seats2, {(2, 0), (5, 2)}, seed=2)
    new("Colo_Stair2", stair2)
    new("Colo_Vomitorium", vomitorium)
    new("Colo_PodiumP", podium, "P")
    new("Colo_PodiumC", podium, "C", seed=3)
    new("Colo_PodiumB", podium, "B")
    for n, s in (("P", 1), ("M", -1)):                                                        # P = z+ 쪽이 무너짐, M = z- 쪽
        new("Colo_Ruin1" + n, seats1_ruin, s)
        new("Colo_Ruin2" + n, seats2_ruin, s)
        new("Colo_VaultEnd" + n, vault_stub, s)
    new("Colo_ChunkArch", chunk_arch)
    new("Colo_ChunkSeat", chunk_seat)
    new("Colo_ChunkCol", chunk_col)
    new("Colo_ChunkWall", chunk_wall)
    new("Colo_Rack", rack)
    new("Colo_Palus", palus)
    new("Colo_ArenaCol", arena_col)
    new("Colo_Mast", mast)
    new("Colo_Bench", bench)
    new("Colo_Jars", jars)
    new("Colo_Barrier", barrier)
    new("Colo_SubWall", subwall)
    new("Colo_Cippus", cippus)
    new("Colo_Drape", drape)
    new("Colo_GateMark", gate_mark)


# ================================================================ 메시로
def islands(pts, faces):
    """붙은 조각마다 나눠 준다(큰 덩어리만)"""
    if len(faces) < 4000:
        return [(pts, faces)]
    up = list(range(len(pts)))

    def root(i):
        while up[i] != i:
            up[i] = i = up[up[i]]
        return i
    for f in faces:
        for i in f[1:]:
            up[root(i)] = root(f[0])
    by = {}
    for f in faces:
        by.setdefault(root(f[0]), []).append(f)
    out = []
    for fs in by.values():
        ids = {i: n for n, i in enumerate(dict.fromkeys(i for f in fs for i in f))}
        out.append(([pts[i] for i in ids], [[ids[i] for i in f] for f in fs]))
    return out


def meshes():
    """틀 → [(재질, 물체)]. 물체 이름 = 틀 이름 + '_' + 재질. 게임 (x, y, z) → 블렌더 (-x, z, y): FBX 를 거치면 게임에서 제자리(다른 로마 틀과 같은 방향)"""
    out = {}
    for name, k in KITS.items():
        for mat, bag in sorted(k.bags.items()):
            lots = [([], [], [0])]                                                                 # 메시 하나 1만 9천 삼각형까지, 넘으면 이름 뒤에 ~2
            for pts, faces in (q for one in bag for q in islands(*one)):
                t = sum(len(face) - 2 for face in faces)
                if lots[-1][2][0] + t > 19000:
                    lots.append(([], [], [0]))
                v, f, c = lots[-1]
                n = len(v)
                v += [(-p[0], p[2], p[1]) for p in pts]
                f += [[i + n for i in face] for face in faces]
                c[0] += t
            for i, (v, f, _) in enumerate(lots):
                me = bpy.data.meshes.new(name + "_" + mat + ("~%d" % (i + 1) if i else ""))
                me.from_pydata(v, [], f)
                me.validate()
                me.shade_smooth()
                me.set_sharp_from_angle(angle=math.radians(32))
                ob = bpy.data.objects.new(me.name, me)
                bpy.context.scene.collection.objects.link(ob)
                out.setdefault(name, []).append((mat, ob))
    return out


def check(objs):
    """덩어리(섬)마다 부피 부호와 열린 변. 돌려주는 값: 나쁜 것 목록"""
    bad = []
    for ob in objs:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        tris = len(bm.faces)
        if tris > 20000:
            bad.append("%s 삼각형 %d" % (ob.name, tris))
        n = sum(len(e.link_faces) != 2 for e in bm.edges)
        if n:
            bad.append("%s 열린 변 %d" % (ob.name, n))
        bm.verts.ensure_lookup_table()
        seen, neg = set(), 0
        for f0 in bm.faces:
            if f0 in seen:
                continue
            stack, vol, o = [f0], 0.0, f0.verts[0].co.copy()                                    # 조각 자리에서 잰다(먼 원점이면 얇은 잎은 오차가 부피보다 크다)
            seen.add(f0)
            while stack:
                f = stack.pop()
                a, b, c = (v.co - o for v in f.verts)
                vol += a.dot(b.cross(c)) / 6
                for e in f.edges:
                    for g in e.link_faces:
                        if g not in seen:
                            seen.add(g)
                            stack.append(g)
            neg += vol <= 0
        if neg:
            bad.append("%s 뒤집힌 덩어리 %d" % (ob.name, neg))
        ob["tris"] = tris
        bm.free()
    return bad


def write_luau():
    """가르는 스크립트의 색 표를 이 파일 표로 채운다"""
    p = os.path.join(HERE, "..", "tools", "Colosseum_Kit.luau")
    src = open(p, encoding="utf-8").read()
    a, b = src.index("-- <색표"), src.index("-- 색표>")
    rows = "".join('\t%s = { RGB(%d, %d, %d), M.%s },\n' % (k, *c, m) for k, (c, m) in SKIN.items())
    open(p, "w", encoding="utf-8", newline="\n").write(src[:a] + "-- <색표 (models/build_colosseum.py 가 적는다)\nlocal SKIN = {\n" + rows + "}\n" + src[b:])


def export(objs):
    m = bpy.data.meshes.new("ColoOrigin_Marker")
    v, f = hull([(x, y, z) for x in (-.4, .4) for y in (-.4, .4) for z in (-.4, .4)])
    m.from_pydata(v, [], f)
    mk = bpy.data.objects.new(m.name, m)
    bpy.context.scene.collection.objects.link(mk)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs + [mk]:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = mk
    fbx = os.path.join(HERE, "ColosseumKit.fbx")
    bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                             axis_forward="-Z", axis_up="Y", object_types={"MESH"}, mesh_smooth_type="FACE", use_mesh_modifiers=True, bake_space_transform=False)
    return fbx


# ================================================================ 사진
SHOTS = [  # 이름, 사람 자리(게임 x, y, z), 보는 곳, 카메라 자리
    ("1_바깥_정면", (-1339, 26.5, -2274), (-1324, 41, -2303), (-1352, 34, -2257)),
    ("2_무너진_쪽", (-1240, 25, -2427), (-1300, 24, -2372), (-1212, 47, -2446)),
    ("3_회랑_안", (-1260, 26.2, -2309.8), (-1276, 30.8, -2300.6), (-1249.3, 32.4, -2321.2)),
    ("4_관람석_위", (-1262, 26.2, -2325), (-1322, 20, -2378), (-1247, 45.6, -2318)),
    ("5_모래판에서", (-1303, 8.8, -2358), (-1342, 30, -2333), (-1287, 15, -2369)),
    ("6_공중", (-1300, 8.8, -2345), (-1306, 14, -2352), (-1196, 128, -2470)),
    ("7_문길", (-1352, 21.4, -2360), (-1322, 12, -2360), (-1364.5, 31, -2360)),
    ("8_귀빈석", (-1322, 8.8, -2345), (-1337, 21, -2335), (-1306, 17, -2351)),
]


def render(kit, pick):
    sys.path[:0] = [os.path.join(HERE, "..", "tools", "arena")]
    import preview as V
    data = os.environ["GEO_DATA"]
    out = os.environ.get("GEO_OUT") or data
    mood = [.2, (180, 148, 130), (140, 126, 124), 2.7, (255, 238, 224), .02, .16, 1.2]
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 24
    sc.view_settings.view_transform = "Standard"
    for obs in kit.values():
        for mat, ob in obs:
            sc.collection.objects.unlink(ob)
            ob.data.materials.clear()
            ob.data.materials.append(V.material(SKIN[mat][0], {"Limestone": "Slate", "Marble": "Limestone", "Concrete": "Rock", "Brick": "Cobblestone"}.get(SKIN[mat][1], SKIN[mat][1]), 1, mood))
    cols = {}
    for name, obs in kit.items():
        cols[name] = bpy.data.collections.new("KIT_" + name)
        for _, ob in obs:
            cols[name].objects.link(ob)
    for _, name, x, y, z, yaw, s in json.load(open(os.path.join(data, "kits.json"), encoding="utf-8")):
        if name in cols:
            e = bpy.data.objects.new(name, None)
            e.instance_type, e.instance_collection = "COLLECTION", cols[name]
            e.location, e.rotation_euler, e.scale = V.bl((x, y, z)), (0, 0, math.radians(180 + yaw)), (s, s, s)
            sc.collection.objects.link(e)
    bag, lights = V.Bag(mood), []
    for g, name, shape, mat, rgb, size, cf, t, hit, extra in json.load(open(os.path.join(data, "parts.json"), encoding="utf-8")):
        if abs(cf[0] + 1300) - size[0] / 2 > 260 or abs(cf[2] + 2360) - size[2] / 2 > 260:
            continue
        if t < 1:
            bag.add(shape, size, cf, rgb, mat, t)
        if extra and extra.get("light"):
            lights.append((cf[:3], extra["light"]))
    bag.build()
    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (*V.lin((168, 148, 140)), 1)
    bg.inputs[1].default_value = .8
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.angle, sun.color = mood[3] * V.SUN, math.radians(1), (1, .93, .82)
    so = bpy.data.objects.new("sun", sun)
    so.rotation_euler = V.bl((-.62, .7, -.34)).to_track_quat("Z", "Y").to_euler()
    sc.collection.objects.link(so)
    cam = bpy.data.cameras.new("c")
    co = bpy.data.objects.new("c", cam)
    sc.collection.objects.link(co)
    sc.camera, cam.sensor_fit, cam.angle, cam.clip_end = co, "VERTICAL", math.radians(66), 4000
    man = V.Bag(mood)
    for x, y, z, sx, sy, sz, c in ((-.5, 1, 0, .98, 2, 1, (40, 42, 52)), (.5, 1, 0, .98, 2, 1, (40, 42, 52)), (0, 3, 0, 2, 2, 1, (72, 92, 128)), (-1.5, 3, 0, 1, 2, 1, (226, 190, 156)), (1.5, 3, 0, 1, 2, 1, (226, 190, 156)), (0, 4.6, 0, 1.2, 1.2, 1.2, (226, 190, 156))):
        man.box((sx, sy, sz), (x, y, z), c)
    before = set(bpy.data.objects)
    man.build()
    body = [o for o in bpy.data.objects if o not in before]
    lamps = []
    for _ in range(24):
        li = bpy.data.lights.new("p", "POINT")
        li.use_shadow = False
        lo = bpy.data.objects.new("p", li)
        sc.collection.objects.link(lo)
        lamps.append(lo)
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.image_settings.file_format = "PNG"
    os.makedirs(out, exist_ok=True)
    for i, (name, at, look, eye) in enumerate(SHOTS, 1):
        f = os.path.join(out, name + ".png")
        if pick and i not in pick:
            continue
        d = Vector(look) - Vector(eye)
        for o in body:
            o.location, o.rotation_euler = V.bl(at), (0, 0, math.atan2(-d.z, d.x) - math.pi / 2)
        co.location, co.rotation_euler = V.bl(eye), V.bl(d).to_track_quat("-Z", "Y").to_euler()
        near = sorted(lights, key=lambda v: sum((a - b) ** 2 for a, b in zip(v[0], at)))
        for lo, v in zip(lamps, near + [None] * 24):
            lo.hide_render = v is None
            if v:
                lo.location = V.bl(v[0])
                lo.data.energy, lo.data.color = v[1][4] * v[1][3] ** 2 * 2, V.lin(v[1][:3])
        sc.render.filepath = f
        bpy.ops.render.render(write_still=True)
        V.grade(f, mood)
    print("한 장으로: python tools/geo_sheet.py", out, os.path.join(data, "sheet.jpg"), 2)


def walk_meshes():
    """문 셋·회랑·비탈을 걸으며 틀 모양이 몸(폭 10, 키 6)·머리(높이 11)를 막는지 삼각형 위의 점으로 잰다"""
    sys.path.insert(0, os.path.join(HERE, "..", "tools"))
    import geo_colosseum as C
    pts = []
    for _, name, x, y, z, yaw, s in json.load(open(os.path.join(os.environ["GEO_DATA"], "kits.json"), encoding="utf-8")):
        if name in KITS:
            M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Y") @ Matrix.Scale(s, 4)
            for bag in KITS[name].bags.values():
                for v, f in bag:
                    v = [M @ Vector(p) for p in v]
                    for t in f:
                        a, b, c = (v[i] for i in t)
                        n = max(1, int(max((a - b).length, (b - c).length, (c - a).length) / .8))
                        pts += [(name, a + (b - a) * (i / n) + (c - a) * (j / n)) for i in range(n + 1) for j in range(n + 1 - i)]
    grid = {}
    for name, p in pts:
        grid.setdefault((int(p.x // 6), int(p.z // 6)), []).append((name, p))
    bad = {}
    for way, line in (("남문", C.gate_walk(10)), ("서문", C.gate_walk(16)), ("북문", C.gate_walk(22)), ("회랑", C.LOOP), ("비탈", C.RAMP)):
        for (ax, az, ay), (bx, bz, by) in zip(line, line[1:]):
            d = math.hypot(bx - ax, bz - az)
            for q in range(max(1, int(d))):
                t = q / max(1, int(d))
                x, z, y = ax + (bx - ax) * t, az + (bz - az) * t, ay + (by - ay) * t
                for gx in range(int(x // 6) - 1, int(x // 6) + 2):
                    for gz in range(int(z // 6) - 1, int(z // 6) + 2):
                        for name, p in grid.get((gx, gz), ()):
                            u = (p.x - x) * (bx - ax) / d + (p.z - z) * (bz - az) / d
                            v = abs((p.x - x) * (bz - az) / d - (p.z - z) * (bx - ax) / d)
                            if abs(u) < .6 and v < 4.75 and y + 1.3 < p.y < y + (6 if v > 1.5 else 10.2):
                                k = (way, name)
                                bad[k] = min(bad.get(k, (9, 0, 0)), (round(v, 2), round(x), round(z)))
    for k, v in bad.items():
        print("  !", *k, v)
    print("틀이 막는 곳 %d" % len(bad))


def add_to_preview(kit):
    """tools/geo_out/roman_kit.blend 에 이 틀 모음을 더해 다시 쓴다"""
    path = sys.argv[-1] if sys.argv[-1].endswith(".blend") else os.path.join(HERE, "..", "tools", "geo_out", "roman_kit.blend")
    with bpy.data.libraries.load(path) as (src, dst):
        dst.collections = [c for c in src.collections if not c.startswith("KIT_Colo_")]
    cols = set(dst.collections)
    for name, obs in kit.items():
        c = bpy.data.collections.new("KIT_" + name)
        for mat, ob in obs:
            ob["key"], ob["hex"] = mat, "%02x%02x%02x" % SKIN[mat][0]
            c.objects.link(ob)
        cols.add(c)
    bpy.data.libraries.write(path, cols, fake_user=True)
    print("미리보기 틀", len(cols))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_all()
    if "길" in args:
        return walk_meshes()
    kit = meshes()
    objs = [ob for obs in kit.values() for _, ob in obs]
    if args and args[0] == "렌더":
        return render(kit, {int(v) for v in args[1].split(",")} if len(args) > 1 else None)
    if args and args[0] == "미리보기틀":
        return add_to_preview(kit)
    bad = check(objs)
    for name, obs in kit.items():
        print("  %-18s %6d 삼각형  %s" % (name, sum(o["tris"] for _, o in obs), " ".join("%s %d" % (m, o["tris"]) for m, o in obs)))
    write_luau()
    fbx = export(objs)
    for o in list(bpy.data.objects):                                                          # FBX 를 다시 읽어 같은 검사
        bpy.data.objects.remove(o)
    bpy.ops.import_scene.fbx(filepath=fbx)
    again = [o for o in bpy.data.objects if o.type == "MESH"]
    bad += ["FBX " + b for b in check(again)]
    with open(os.path.join(HERE, "ColosseumKit.json"), "w", encoding="utf-8") as f:           # 놓는 표의 개수 세기용
        json.dump({n: [len(o), sum(ob["tris"] for ob in bpy.data.objects if ob.type == "MESH" and ob.name.startswith(n + "_"))] for n, o in kit.items()}, f, ensure_ascii=False)
    print("틀 %d · 메시 %d · 삼각형 %d · 가장 큰 메시 %d" % (len(kit), len(again) - 1, sum(o["tris"] for o in again), max(o["tris"] for o in again)))
    for b in bad:
        print("  !", b)
    print("문제 %d" % len(bad))


if __name__ == "__main__":
    main()
