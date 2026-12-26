# -*- coding: utf-8 -*-
"""
sandworm.py — 사막 보스 샌드웜(3×4 칸) · 굴을 채우는 몸통 한 마디 · 뼈 더미. (2026-12-26, 아트) 지시 = 회사/지시/샌드웜_모델링_1.md + 총괄 추가(3×4 칸, 먹기·연타, Charge, BonePile)
  모양 도구·관절·자세·렌더는 mobs.py 것을 그대로 가져다 쓴다(preview_motion.py 와 같은 방식 — 맨 끝 main() 만 빼고 읽는다).

- 축: 원점 = 바닥 가운데, +Y 위, -Z 정면. 자리 = 폭 18(x ±9) × 길이 24(z ±12).
- 목(Seg1…Seg7 → Face → JawA…D · Teeth1·2)은 쉬는 자세에서 **곧게 +Y 로 서 있다**. 굽은 모습은 자세(POSES)로 만든다. 앞으로 숙임 = rx 음수.
- 방위(az)는 도: 0 = 배(정면 -Z), 90 = +X, 180 = 등. 껍질 판은 표의 한 줄이 판 한 장.
- Hump = 모래 위로 드러난 등 고리. 고리 축이 관절 자리라 rz 로 돌리면 몸이 모래를 드나들며 흘러가는 것처럼 보인다(ry = 놓인 방향).
- Charge 묶음(Seg2~Seg7) = 껍질 틈의 띠. 평소 어두운 돌 틈(Color), 스택이 차면 JSON 의 On 색 + Neon.

돌리기: blender -b -P models/mobs/sandworm.py -- [sil] [view] [mouth] [poses] [room] [ring] [bones] [review] [export] [quick]
"""
import json
import math
import os
import sys
import types

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "mobs.py")
with open(SRC, encoding="utf-8") as fh:
    CODE = fh.read().rstrip()
assert CODE.endswith("\nmain()"), "mobs.py 끝이 main() 이 아니다"
M = types.ModuleType("mobs")
M.__file__ = SRC
exec(compile(CODE[:-len("main()")], SRC, "exec"), M.__dict__)
H, O, V = M.H, M.O, Vector
SP = "SmoothPlastic"

COLORS = {
    "Shell": ((124, 96, 70), SP), "ShellDark": ((98, 75, 57), SP), "ShellMid": ((148, 117, 84), SP), "Worn": ((186, 152, 110), SP), "Edge": ((156, 124, 90), SP), "EdgeDark": ((124, 98, 74), SP), "Hem": ((82, 63, 49), SP), "HemPale": ((158, 130, 96), SP),
    "Belly": ((206, 176, 130), SP),
    "Core": ((44, 34, 30), SP), "Gullet": ((92, 70, 54), SP), "GulletDark": ((36, 27, 24), SP), "Glow": ((206, 116, 40), "Neon"), "Charge": ((58, 43, 34), SP),
    "ToothStone": ((184, 172, 146), SP), "Bronze": ((150, 112, 62), SP), "BronzeDark": ((106, 80, 48), SP),
    "Brick": ((170, 112, 80), SP), "BrickPale": ((196, 160, 120), SP), "Teal": ((78, 128, 116), SP), "Ochre": ((200, 154, 84), SP),
    "Sand": ((212, 184, 130), SP), "SandDark": ((190, 160, 110), SP), "Flag": ((164, 138, 104), SP), "FlagDark": ((132, 108, 82), SP),
    "Bone": ((216, 204, 174), SP), "BoneDark": ((184, 170, 138), SP),
}
CHARGE_ON = (255, 152, 48)
EDGE = {"ShellDark": "EdgeDark", "Shell": "Edge", "ShellMid": "Worn"}          # 모래에 갈려 밝아진 모서리
JOINT_NAMES = "Mound Seg1 Seg2 Seg3 Seg4 Seg5 Seg6 Seg7 Face JawA JawB JawC JawD Teeth1 Teeth2 Hump HumpMound Tail1 Tail2 Tail3 TailMound"

WARP = None          # 곧게 지은 것을 휘는 함수(등 고리)
WX, WZ = 1.0, 0.92   # 몸 단면: 옆이 조금 넓은 10각


# ═════════════════════════════ 겉면 = 반지름(높이) × 단면 꼴(방위) ═════════════════════════════
class Surf:
    def __init__(self, rr, fac, brk):
        self.rr, self.fac, self.brk = rr, fac, brk          # brk = 단면이 꺾이는 방위들

    def at(self, az, y, out=0.0):
        a, r = math.radians(az), (self.rr(y) + out) * self.fac(az)
        return V((math.sin(a) * r * WX, y, -math.cos(a) * r * WZ))


def ten(az):
    return math.cos(math.radians(18)) / math.cos(math.radians((az + 18) % 36 - 18))


def curve(table):
    """(높이, 반지름) 표를 잇는 꺾은선."""
    def f(y):
        if y <= table[0][0]:
            return table[0][1]
        for (a, p), (b, q) in zip(table, table[1:]):
            if y <= b:
                return p + (q - p) * (y - a) / (b - a)
        return table[-1][1]
    return f


def body(R, k=1.0):
    """고리 하나의 겉: 뒤(아래)가 벌어지고 앞(위)이 좁아 앞 고리 치마 밑으로 들어간다. k = 마디 길이 배율."""
    return Surf(curve([(-0.2 * k, R), (1.8 * k, R - 0.60), (2.9 * k, R - 0.72)]), ten, [18 + 36 * i for i in range(-10, 20)])


def around(az):
    a = math.radians(az)
    return V((math.cos(a), 0, math.sin(a))), V((math.sin(a), 0, -math.cos(a)))      # 옆(방위가 느는 쪽), 바깥


# ═════════════════════════════ 돌 한 장 ═════════════════════════════
def rowsbm(rows):
    bm = bmesh.new()
    vv = [[bm.verts.new(p) for p in r] for r in rows]
    n = len(rows[0])
    for a, b in zip(vv, vv[1:]):
        for j in range(n):
            bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    bm.faces.new(vv[0])
    bm.faces.new(vv[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def cut(bm, p, n):
    """(x-p)·n > 0 쪽을 잘라 내고 막는다."""
    g = bm.verts[:] + bm.edges[:] + bm.faces[:]
    r = bmesh.ops.bisect_plane(bm, geom=g, plane_co=p, plane_no=n, clear_outer=True, dist=1e-4)
    es = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    if es:
        bmesh.ops.holes_fill(bm, edges=es, sides=0)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)


def lay(bm, mats, bevel=0.0, limit=42.0, cull=None):
    """모서리를 한 단 깎고(깎인 면 = mats[1]) 안 보이는 면을 지운 뒤 재질마다 나눠 지금 관절에 쌓는다."""
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-3)
    if bevel:
        es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(limit)]
        bmesh.ops.bevel(bm, geom=es, offset=bevel, offset_type="OFFSET", segments=1, affect="EDGES", clamp_overlap=True, material=1)
    if cull:
        bm.normal_update()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if cull(f.calc_center_median(), f.normal)], context="FACES")
    for v in bm.verts:
        v.co = M.P(WARP(v.co) if WARP else v.co)
    names = [mats] * 2 if isinstance(mats, str) else mats
    for name in dict.fromkeys(names):
        b = bm.copy()
        bmesh.ops.delete(b, geom=[f for f in b.faces if names[min(f.material_index, len(names) - 1)] != name], context="FACES")
        if not b.faces:
            b.free()
            continue
        for f in b.faces:
            f.material_index = 0
        me = bpy.data.meshes.new(name)
        b.to_mesh(me)
        b.free()
        ob = bpy.data.objects.new(name, me)
        O.scol().objects.link(ob)
        O.PIECES.setdefault((H.HOST, name), []).append(ob)
    bm.free()


def plate(mat, S, a0, a1, y0, y1, out=0.0, lift=0.0, chips=(), crack=None, t=0.5, bevel=0.075, base=0.0):
    """껍질 판 한 장: 방위 a0~a1, 높이 y0~y1. lift = 아랫단이 들리는 도, chips = [(옆 0|1, 위아래 0|1, 빠진 크기)], crack = (아래 자리, 위 자리) 0~1 로 금이 간다."""
    azs = [a0] + [b + base for b in S.brk if a0 + 3 < b + base < a1 - 3] + [a1]
    h = y1 - y0
    prof = [(y0 + 0.10, out - t), (y0, out - 0.02), (y0 + min(0.34, h * 0.3), out + 0.05), (y1 - min(0.34, h * 0.3), out + 0.03), (y1, out - 0.20), (y1 - 0.06, out - t)]
    mid = (a0 + a1) / 2
    side, rad = around(mid)
    c = S.at(mid, y1, out)
    T = Matrix.Translation(c) @ Matrix.Rotation(math.radians(-lift), 4, side.cross(rad).cross(rad)) @ Matrix.Translation(-c) if lift else Matrix()
    if lift and (T @ S.at(mid, y0) - S.at(mid, y0)).dot(rad) < 0:
        T = Matrix.Translation(c) @ Matrix.Rotation(math.radians(lift), 4, side.cross(rad).cross(rad)) @ Matrix.Translation(-c)
    pt = lambda a, y, o: T @ S.at(a, y, o)
    halves = [None]
    if crack:
        p, q = pt(a0 + (a1 - a0) * crack[0], y0, out), pt(a0 + (a1 - a0) * crack[1], y1, out)
        n = (q - p).cross(rad).normalized()
        halves = [(p, n), (p, -n)]
    for i, hv in enumerate(halves):
        bm = rowsbm([[pt(a, y, o) for y, o in prof] for a in azs])
        for u, v, s in chips:
            k = pt((a0, a1)[u], (y0, y1)[v], out)
            sd, _ = around((a0, a1)[u])
            d = (sd * (1 if u else -1) + V((0, (0.8 if v else -0.8), 0)) + rad * 0.12).normalized()
            cut(bm, k - d * s, d)
        if hv:
            cut(bm, hv[0] - hv[1] * 0.05, hv[1])
            if i:
                bmesh.ops.translate(bm, vec=rad * 0.09 - V((0, 0.05, 0)), verts=bm.verts)
        if bm.faces:
            lay(bm, (mat, EDGE.get(mat, mat)), bevel, cull=lambda c, n: n.dot(rad) < -0.6 and c.y > y0 + 0.7)
        else:
            bm.free()


def stud(mat, S, az, y, size, sink=0.2, spin=0.0, lean=0.0, top=(0.8, 0.8), chips=(), bevel=0.07, roll=0.0):
    """겉에 박히거나 솟은 돌 하나: size = (옆 폭, 높이, 솟는 길이). lean = 끝이 뒤(아래)로 눕는 비율, spin = 겉면 위에서 도는 도."""
    side, rad = around(az)
    c = S.at(az, y) - rad * sink
    up = V((0, 1, 0))
    s, k = math.sin(math.radians(spin)), math.cos(math.radians(spin))
    e, f = side * k + up * s, up * k - side * s
    w, h, d = size[0] / 2, size[1] / 2, size[2] + sink
    def pt(a, b, o):
        q = (1, 1) if not o else top
        return c + e * (a * w * q[0] + o * d * roll) + f * (b * h * q[1]) + (rad - up * lean) * (d * o)
    bm = rowsbm([[pt(a, b, o) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for o in (0, 1)])
    for a, b, g in chips:
        n = (e * a + f * b + rad * 0.8).normalized()
        cut(bm, pt(a, b, 1) - n * g, n)
    lay(bm, (mat, EDGE.get(mat, mat)), bevel, cull=lambda c, n: n.dot(rad) < -0.8)


def drum(mat, rows, bevel=0.0, sides=10, spin=18, z=None):
    """(높이, 반지름) 줄을 세운 10각 통."""
    q = [spin + 360 / sides * i for i in range(sides)]
    bm = rowsbm([[V((math.sin(math.radians(a)) * r, y, -math.cos(math.radians(a)) * r * (z or WZ))) for a in q] for y, r in rows])
    lay(bm, mat, bevel)


# ═════════════════════════════ 고리 표 ═════════════════════════════
# 판 = (방위 0, 방위 1, 색, 아래, 위, 내밈, 들림, 이 빠짐, 금)  ·  덧돌 = (색, 방위, 높이, (폭, 높이, 솟음), 묻힘, 비틀기, 눕기, 윗면 비율, 이 빠짐)
S_, D_, M_, B_ = "Shell", "ShellDark", "ShellMid", "Belly"
RINGS = {
    1: ([(-23, 21, B_, -0.80, 0.10, -0.16, 2, ((0, 0, .22),), None), (-20, 23, B_, 0.22, 1.16, -0.14, 0, (), None),
         (26, 76, M_, -0.92, 1.20, 0.00, 3, ((1, 0, .40),), None), (80, 131, S_, -1.05, 1.34, 0.06, 0, ((0, 1, .35),), (.62, .40)), (135, 178, D_, -0.90, 1.18, 0.02, 4, ((0, 0, .5),), None),
         (182, 231, D_, -1.10, 1.30, 0.08, 0, ((1, 1, .4),), None), (235, 283, S_, -0.95, 1.12, 0.00, 5, ((0, 0, .3),), None), (287, 334, M_, -0.86, 1.28, 0.04, 0, ((1, 0, .5),), (.3, .5))],
        [(D_, 180, 0.0, (2.3, 1.5, 0.9), .3, 4, .45, (.7, .6), ((1, 1, .3),)), (S_, 108, 0.1, (1.3, 1.2, 0.35), .2, -8, .1, (.8, .8), ((-1, -1, .3),))]),
    2: ([(-22, 24, B_, -0.86, 0.22, -0.12, 0, ((1, 0, .25),), None), (-24, 20, B_, 0.34, 1.22, -0.16, 2, (), None),
         (28, 88, M_, -1.02, 1.30, 0.04, 0, ((0, 0, .35),), (.55, .72)), (92, 126, S_, -0.84, 1.10, 0.00, 6, ((1, 0, .45),), None), (130, 196, D_, -1.10, 1.36, 0.10, 0, ((1, 1, .5),), (.35, .22)),
         (200, 247, D_, -0.90, 1.20, 0.00, 3, ((0, 0, .5),), None), (251, 291, S_, -1.06, 1.32, 0.07, 0, ((1, 0, .3),), None), (295, 332, M_, -0.88, 1.08, 0.00, 4, ((0, 1, .3),), None)],
        [(D_, 170, 0.0, (2.5, 1.7, 1.15), .3, -5, .5, (.62, .55), ((-1, 1, .35),)), (S_, 222, 0.2, (1.5, 1.1, 0.42), .2, 10, .15, (.75, .8), ()), (M_, 60, 0.0, (1.3, 1.0, 0.30), .2, 6, .1, (.8, .8), ((1, -1, .3),))]),
    3: ([(-24, 22, B_, -0.78, 0.04, -0.14, 0, (), None), (-21, 24, B_, 0.16, 1.26, -0.12, 0, ((0, 1, .25),), None),
         (27, 66, M_, -0.94, 1.10, 0.02, 5, ((1, 0, .35),), None), (70, 124, S_, -1.12, 1.30, 0.08, 0, ((0, 0, .5),), None), (128, 166, D_, -0.92, 1.22, 0.00, 3, (), None),
         (170, 226, D_, -1.08, 1.34, 0.10, 0, ((0, 1, .45), (1, 0, .4)), (.7, .55)), (230, 272, S_, -0.88, 1.14, 0.02, 5, ((1, 1, .3),), None), (276, 334, M_, -1.00, 1.32, 0.05, 0, ((0, 0, .3),), (.45, .6))],
        [(D_, 188, 0.0, (2.7, 1.8, 1.40), .3, 6, .55, (.6, .5), ((1, 1, .4),)), (S_, 146, 0.1, (1.6, 1.3, 0.50), .2, -9, .2, (.75, .75), ((-1, 1, .3),)), (S_, 252, 0.0, (1.3, 1.1, 0.34), .2, 5, .1, (.8, .8), ())]),
    4: ([(-22, 23, B_, -0.88, 0.16, -0.12, 3, ((0, 0, .3),), None), (-23, 21, B_, 0.28, 1.18, -0.15, 0, (), None),
         (26, 82, M_, -0.98, 1.34, 0.05, 0, ((1, 1, .35),), None), (86, 136, S_, -0.90, 1.16, 0.00, 5, ((0, 0, .4),), (.4, .6)), (140, 188, D_, -1.12, 1.32, 0.10, 0, ((0, 0, .5),), None),
         (192, 234, D_, -0.94, 1.18, 0.02, 4, ((1, 1, .4),), None), (238, 294, S_, -1.08, 1.30, 0.08, 0, ((1, 0, .5),), (.25, .4)), (298, 333, M_, -0.86, 1.12, 0.00, 5, (), None)],
        [(D_, 176, 0.0, (2.8, 1.9, 1.65), .3, -4, .55, (.58, .5), ((-1, 1, .45),)), (S_, 212, 0.1, (1.7, 1.3, 0.55), .2, 12, .2, (.75, .7), ((1, -1, .3),)), (M_, 108, 0.1, (1.4, 1.1, 0.34), .2, -6, .1, (.8, .8), ())]),
    5: ([(-23, 21, B_, -0.80, 0.08, -0.14, 0, ((1, 0, .25),), None), (-20, 23, B_, 0.20, 1.24, -0.12, 0, (), None),
         (25, 70, M_, -0.90, 1.18, 0.00, 5, ((0, 0, .3),), None), (74, 118, S_, -1.06, 1.32, 0.06, 0, ((1, 0, .45),), None), (122, 174, D_, -0.94, 1.20, 0.04, 3, ((0, 1, .4),), (.6, .75)),
         (178, 222, D_, -1.12, 1.36, 0.10, 0, ((1, 0, .5),), None), (226, 280, S_, -0.92, 1.14, 0.00, 4, ((0, 0, .4),), None), (284, 335, M_, -1.02, 1.30, 0.06, 0, ((1, 1, .35),), (.5, .35))],
        [(D_, 184, 0.0, (2.8, 1.9, 1.75), .3, 5, .5, (.55, .5), ((1, 1, .45), (-1, -1, .3))), (S_, 148, 0.0, (1.7, 1.4, 0.62), .2, -10, .2, (.7, .7), ((-1, 1, .35),)), (S_, 238, 0.1, (1.4, 1.2, 0.45), .2, 8, .15, (.8, .8), ())]),
    6: ([(-22, 22, B_, -0.84, 0.18, -0.12, 0, (), None), (-24, 22, B_, 0.30, 1.20, -0.16, 2, ((1, 1, .25),), None),
         (27, 90, M_, -1.06, 1.30, 0.06, 0, ((1, 0, .4),), (.5, .3)), (94, 134, S_, -0.90, 1.12, 0.00, 6, ((0, 0, .35),), None), (138, 182, D_, -1.02, 1.34, 0.08, 0, ((0, 0, .4),), None),
         (186, 238, D_, -0.94, 1.20, 0.02, 4, ((1, 0, .5),), (.4, .55)), (242, 286, S_, -1.10, 1.32, 0.08, 0, ((0, 1, .4),), None), (290, 332, M_, -0.88, 1.14, 0.00, 5, ((1, 0, .3),), None)],
        [(D_, 172, 0.0, (2.7, 1.9, 1.75), .3, -6, .45, (.55, .5), ((-1, 1, .4),)), (D_, 214, 0.0, (1.8, 1.4, 0.80), .2, 12, .25, (.7, .65), ((1, 1, .35),)), (S_, 114, 0.0, (1.4, 1.2, 0.45), .2, -8, .15, (.8, .75), ())]),
    7: ([(-24, 20, B_, -0.82, 0.10, -0.14, 2, ((0, 0, .25),), None), (-21, 24, B_, 0.22, 1.22, -0.12, 0, (), None),
         (28, 72, M_, -0.94, 1.16, 0.00, 4, (), None), (76, 128, S_, -1.08, 1.34, 0.08, 0, ((1, 0, .5),), (.35, .5)), (132, 172, D_, -0.92, 1.18, 0.02, 5, ((0, 0, .4),), None),
         (176, 228, D_, -1.12, 1.34, 0.10, 0, ((1, 1, .5),), None), (232, 276, S_, -0.90, 1.12, 0.00, 5, ((0, 0, .4),), None), (280, 334, M_, -1.04, 1.30, 0.06, 0, ((0, 1, .35),), (.6, .45))],
        [(D_, 186, 0.0, (2.6, 1.8, 1.60), .3, 5, .4, (.58, .5), ((1, 1, .4),)), (D_, 146, 0.1, (1.9, 1.5, 0.95), .2, -12, .25, (.65, .6), ((-1, 1, .35),)), (S_, 254, 0.0, (1.5, 1.2, 0.50), .2, 8, .15, (.8, .75), ())]),
}
# 치마 밑으로 비어져 나온 속껍질: 고리마다 셋(방위 0, 1, 아래, 위) — 굽혀도 틈이 얇은 돌로 이어진다
HEMS = {1: ((40, 92, -1.45, -.3), (150, 206, -1.5, -.3), (262, 312, -1.38, -.3)), 2: ((60, 118, -1.4, -.3), (172, 222, -1.52, -.3), (286, 326, -1.4, -.3)), 3: ((34, 84, -1.5, -.3), (140, 200, -1.42, -.3), (244, 300, -1.5, -.3)),
        4: ((70, 116, -1.42, -.3), (164, 214, -1.5, -.3), (270, 322, -1.42, -.3)), 5: ((44, 100, -1.5, -.3), (152, 204, -1.44, -.3), (252, 304, -1.4, -.3)), 6: ((64, 112, -1.4, -.3), (160, 218, -1.5, -.3), (268, 316, -1.46, -.3)),
        7: ((38, 94, -1.46, -.3), (148, 202, -1.5, -.3), (256, 310, -1.4, -.3))}
# Charge: 판 사이 세로 금 셋씩(방위, 아래, 위, 폭) + 윗단을 두르는 띠
VEINS = {2: ((26, -.5, 1.4, .5), (90, -.7, 1.4, .46), (198, -.6, 1.4, .5), (293, -.7, 1.4, .46)), 3: ((68, -.6, 1.4, .5), (126, -.5, 1.4, .46), (228, -.7, 1.4, .5), (335.5, -.4, 1.4, .4)),
         4: ((24.5, -.4, 1.4, .4), (84, -.6, 1.4, .5), (190, -.6, 1.4, .46), (296, -.6, 1.4, .5)), 5: ((72, -.7, 1.4, .46), (120, -.6, 1.4, .5), (224, -.5, 1.4, .46), (282, -.6, 1.4, .5)),
         6: ((24.5, -.6, 1.4, .4), (92, -.6, 1.4, .5), (184, -.7, 1.4, .46), (288, -.6, 1.4, .5)), 7: ((74, -.6, 1.4, .5), (130, -.5, 1.4, .46), (230, -.6, 1.4, .5), (278, -.6, 1.4, .46))}


def ring(n, R, pitch=2.7, charge=False, big=1.0, flip=False, neck=False):
    """표 n 번의 고리를 지금 자리(축 +Y, y 0 = 관절)에 짓는다. big = 등 덧돌 크기, flip = 좌우 뒤집기."""
    k = pitch / 2.7
    S = body(R, k)
    fl = lambda a, b: (-b, -a) if flip else (a, b)
    drum("Core", [(-1.15 * k, R - 1.25), (-0.5 * k, R - 0.86), (1.3 * k, R - 0.98)] + ([(1.5, R - 1.1)] if neck else [(2.55 * k, R - 1.16), (3.0 * k, R - 1.7)]))      # neck = 바로 위가 목구멍
    for a, b, y0, y1 in HEMS[n]:
        plate("Hem", S, *fl(a, b), (y0 - (0.55 if 120 < (a + b) / 2 < 240 else 0.1)) * k, y1 * k, -0.40, 0, t=0.24, bevel=0.05)
    plate("HemPale", S, *fl(-26, 25), -1.72 * k, -0.3 * k, -0.46, 0, t=0.22, bevel=0.05)
    for a, b, mat, y0, y1, out, lift, chips, crack in RINGS[n][0]:
        plate(mat, S, *fl(a, b), (y0 - (.4 if mat == D_ else 0)) * k, y1 * k, out, lift, [((1 - u) if flip else u, v, s) for u, v, s in chips], crack and ((1 - crack[0], 1 - crack[1]) if flip else crack))
    for mat, az, y, (w, h, d), sink, spin, lean, top, chips in RINGS[n][1]:
        if d < .7:          # 얇은 덧돌 = 이 빠진 겹판
            top, spin, chips = (.95, .93), spin * 2, tuple(chips) + ((1, 1, .42), (-1, -1, .2))
        stud(mat, S, -az if flip else az, y * k, (w * big, h * k, d * big), sink, -spin if flip else spin, lean, top, [(-a if flip else a, b, g) for a, b, g in chips])
    if charge:
        drum("Charge", [(0.95 * k, R - 0.92), (1.05 * k, R - 0.72), (1.75 * k, R - 0.86), (1.85 * k, R - 1.0)])
        for az, y0, y1, w in VEINS[n]:
            plate("Charge", S, az - w * 9, az + w * 9, y0 * k, y1 * k, -0.24, 0, t=0.2, bevel=0)          # 겉보다 들어간 띠
    return S


# ═════════════════════════════ 머리 ═════════════════════════════
JY = 2.6                                      # 턱 관절 높이(Face 관절에서)
JR = [(-0.6, 2.90), (0.5, 3.14), (1.7, 2.84), (3.3, 1.86), (4.6, 0.86), (5.5, 0.20)]


def jawfac(mid):
    def f(az):
        d = (az - mid + 180) % 360 - 180
        return math.cos(math.radians(15)) / math.cos(math.radians(d)) if abs(d) <= 15 else math.cos(math.radians(14.5)) / math.cos(math.radians(abs(d) - 29.5))
    return f


# 턱마다: (방위, 길이 배율, 껍질 판, 등성이 돌, 이빨). 판 방위는 턱 가운데 기준. 이빨 = (높이, ((방위, 폭, 길이, 색), …)) — 같은 높이의 줄이 네 턱을 돌아 맷돌 고리가 된다
TS, BZ = "ToothStone", "Bronze"
JAWS = {
    "JawA": (180, 1.06, [(-42, -3, D_, -0.75, 1.55, .22, 3, ((0, 0, .4),), None), (1, 42, D_, -0.60, 1.35, .26, 0, ((1, 1, .35),), (.6, .4)), (-37, 34, D_, 1.75, 3.05, .20, 2, ((1, 0, .4),), None), (-32, 36, S_, 3.20, 4.25, .16, 0, ((0, 0, .2),), None), (-40, 40, "Worn", 4.38, 5.56, .10, 0, (), None)],
             [(D_, -2, 0.45, (1.7, 2.0, .95), .2, 3, .42, (.55, .6), ((1, 1, .4),)), (S_, 3, 2.35, (1.25, 1.3, .60), .2, -5, .35, (.55, .6), ((-1, 1, .25),))],
             [(0.55, ((-32, 0.92, 1.10, TS), (-11, 0.80, 0.92, BZ), (10, 0.86, 1.02, TS), (31, 0.90, 1.14, TS))), (1.5, ((-31, 0.80, 0.95, TS), (-10, 0.78, 0.86, TS), (11, 0.72, 0.90, BZ), (31, 0.80, 0.98, TS))), (2.4, ((-28, 0.74, 0.80, BZ), (1, 0.82, 0.74, TS), (29, 0.72, 0.82, TS))), (3.2, ((-22, 0.66, 0.58, TS), (20, 0.70, 0.60, TS))), (3.95, ((-1, 0.62, 0.40, BZ),))]),
    "JawB": (90, 0.98, [(-42, 4, S_, -0.62, 1.40, .24, 0, ((1, 0, .35),), None), (8, 42, S_, -0.78, 1.60, .20, 4, ((0, 1, .3),), None), (-35, 38, S_, 1.62, 2.90, .20, 0, ((0, 0, .4),), (.4, .55)), (-38, 32, M_, 3.06, 4.20, .14, 0, ((1, 0, .2),), None), (-40, 40, "Worn", 4.34, 5.56, .09, 0, (), None)],
             [(S_, 2, 0.50, (1.5, 1.7, .62), .2, -4, .35, (.6, .6), ((-1, 1, .35),))],
             [(0.5, ((-31, 0.88, 1.06, TS), (-10, 0.84, 0.98, TS), (12, 0.80, 0.92, TS), (32, 0.90, 1.10, BZ))), (1.45, ((-32, 0.78, 0.98, BZ), (-11, 0.74, 0.84, TS), (9, 0.80, 0.90, TS), (30, 0.76, 0.94, TS))), (2.35, ((-29, 0.70, 0.80, TS), (-1, 0.80, 0.72, BZ), (28, 0.74, 0.84, TS))), (3.15, ((-20, 0.68, 0.58, TS), (21, 0.64, 0.60, BZ))), (3.9, ((1, 0.58, 0.40, TS),))]),
    "JawC": (0, 0.93, [(-42, 1, M_, -0.70, 1.45, .20, 3, ((0, 0, .35),), (.5, .65)), (5, 42, M_, -0.58, 1.30, .24, 0, ((1, 1, .3),), None), (-34, 37, B_, 1.52, 2.85, .16, 0, ((1, 0, .35),), None), (-36, 35, B_, 3.00, 4.22, .13, 0, (), None), (-40, 40, "Worn", 4.36, 5.56, .09, 0, (), None)],
             [(M_, -1, 0.40, (1.5, 1.5, .45), .2, 5, .3, (.65, .65), ((1, -1, .3),))],
             [(0.6, ((-32, 0.86, 1.08, BZ), (-12, 0.82, 0.90, TS), (9, 0.88, 1.00, TS), (31, 0.86, 1.06, TS))), (1.55, ((-30, 0.82, 0.94, TS), (-9, 0.72, 0.86, TS), (12, 0.76, 0.88, TS), (32, 0.74, 0.96, BZ))), (2.4, ((-27, 0.76, 0.78, TS), (2, 0.76, 0.74, TS), (29, 0.70, 0.80, TS))), (3.2, ((-21, 0.64, 0.56, BZ), (20, 0.68, 0.58, TS))), (3.9, ((0, 0.58, 0.38, TS),))]),
    "JawD": (270, 1.00, [(-42, -6, S_, -0.80, 1.50, .24, 0, ((0, 1, .3),), None), (-2, 42, S_, -0.62, 1.62, .20, 4, ((1, 0, .4),), (.45, .3)), (-38, 35, S_, 1.76, 2.95, .20, 0, ((1, 1, .35),), None), (-33, 38, M_, 3.10, 4.22, .14, 0, ((0, 0, .2),), None), (-40, 40, "Worn", 4.36, 5.56, .09, 0, (), None)],
             [(S_, -3, 0.55, (1.6, 1.8, .68), .2, 6, .35, (.6, .6), ((1, 1, .35),))],
             [(0.52, ((-31, 0.90, 1.12, TS), (-10, 0.78, 0.94, TS), (10, 0.86, 0.96, BZ), (32, 0.88, 1.08, TS))), (1.48, ((-32, 0.76, 0.92, TS), (-11, 0.80, 0.88, BZ), (10, 0.74, 0.86, TS), (30, 0.80, 0.98, TS))), (2.38, ((-29, 0.72, 0.82, TS), (0, 0.82, 0.72, TS), (28, 0.72, 0.80, BZ))), (3.18, ((-21, 0.66, 0.60, TS), (21, 0.66, 0.56, TS))), (3.92, ((-1, 0.60, 0.40, BZ),))]),
}
AX, AZ = 0.6, -3.4            # 목이 솟는 자리
Y0, PITCH = -0.8, 2.7         # Seg1 관절 높이, 마디 길이
RAD = [3.50, 3.45, 3.38, 3.28, 3.18, 3.10, 3.04]


def segy(i):
    return Y0 + PITCH * (i - 1)


FY = segy(8)                  # Face 관절 높이


def place(x, y, z, rot=None):
    M.XF = Matrix.Translation((x, y, z)) @ (rot or Matrix())


def teeth(y, r, table, rise):
    """맷돌 고리의 이: (방위, 폭, 길이, 두께, 색) — 안쪽 위로 비스듬히 선 뭉툭한 돌."""
    for az, w, ln, t, mat in table:
        side, rad = around(az)
        b = V((rad.x * r, y, rad.z * r * WZ))
        M.shard(mat, b + rad * .12 - V((0, .05, 0)), b - rad * ln + V((0, ln * rise, 0)), w, t, side, 1.0, 0.52, 0.05)


def band(mat, y0, y1, r0, r1):
    """속이 빈 고리 띠(바깥 r0, 안 r1)."""
    q = [math.radians(18 + 36 * i) for i in range(10)]
    pr = ((y0, r0), (y1, r0), (y1 + .06, r1 + .1), (y1 - .08, r1), (y0, r1))
    bm = bmesh.new()
    vv = [[bm.verts.new((math.sin(a) * r, y, -math.cos(a) * r * WZ)) for y, r in pr] for a in q]
    for i in range(10):
        a, b = vv[i], vv[(i + 1) % 10]
        for j in range(5):
            bm.faces.new((a[j], a[(j + 1) % 5], b[(j + 1) % 5], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    lay(bm, mat, 0)


def head():
    M.use("Face")
    place(AX, FY, AZ)
    S = Surf(curve([(-0.4, 3.36), (1.6, 3.18), (2.4, 2.96)]), ten, [18 + 36 * i for i in range(-10, 20)])
    drum("Core", [(-1.6, 1.4), (-1.35, 1.95), (-1.1, 2.1)])
    band("Core", -1.2, 1.3, 2.52, 1.7)
    # 목깃: 머리를 두른 가장 두꺼운 판들
    for row in ((-30, 28, B_, -1.02, 1.95, -.02, 2, ((0, 0, .35),), None), (32, 84, M_, -1.20, 2.05, .10, 3, ((1, 0, .45),), (.4, .55)), (88, 134, S_, -1.05, 1.90, .06, 6, ((0, 0, .4),), None), (138, 176, D_, -1.30, 2.10, .16, 4, ((0, 1, .4),), None),
                (180, 226, D_, -1.12, 1.96, .10, 7, ((1, 0, .5),), (.55, .4)), (230, 274, S_, -1.24, 2.08, .12, 3, ((1, 1, .4),), None), (278, 326, M_, -1.04, 1.92, .06, 6, ((0, 0, .45),), None)):
        plate(*row[:1] and (row[2], S, row[0], row[1], row[3], row[4], row[5], row[6], row[7], row[8]), t=0.62, bevel=0.09)
    for a, b, y0, y1 in ((36, 92, -1.6, -.3), (150, 208, -1.7, -.3), (258, 312, -1.6, -.3)):
        plate("Core", S, a, b, y0, y1, -.5, 0, t=.24, bevel=.04)
    # 뒷머리의 볏: 뒤로 누운 신전 판돌 셋 — 옆모습의 표지
    stud(D_, S, 181, 0.5, (3.1, 2.3, 2.15), .3, 3, .55, (.55, .42), ((1, 1, .55), (-1, -1, .3)), .09)
    stud(D_, S, 140, 0.35, (2.2, 1.9, 1.35), .3, -12, .45, (.6, .5), ((-1, 1, .45),), .08)
    stud(D_, S, 221, 0.3, (2.3, 2.0, 1.50), .3, 11, .45, (.58, .5), ((1, -1, .4),), .08)
    stud(S_, S, 100, 0.3, (1.7, 1.6, .60), .2, -6, .25, (.7, .65), ((1, 1, .3),))
    stud(S_, S, 262, 0.4, (1.6, 1.5, .55), .2, 7, .25, (.7, .65), ())
    # 목구멍: 층층이 좁아지는 우물
    q = [18 + 36 * i for i in range(10)]
    well = lambda mat, rows: M.skin(mat, [[(math.sin(math.radians(a)) * r, y, -math.cos(math.radians(a)) * r * WZ) for a in q] for y, r in rows + rows[:1]], 0, caps=False)
    well("Gullet", [(1.0, 2.5), (2.25, 2.72), (2.62, 2.62), (2.50, 2.38), (1.80, 2.26), (1.74, 1.96), (1.70, 1.0)])
    band("Gullet", 0.95, 1.72, 2.2, 1.92)
    band("GulletDark", 0.05, 0.98, 1.98, 1.50)
    band("GulletDark", -0.85, 0.08, 1.62, 1.02)
    drum("GulletDark", [(-1.2, 1.2), (-0.95, 1.2)])
    drum("Glow", [(-0.96, 1.0), (-0.60, 0.92)])
    teeth(-0.10, 1.12, ((10, .42, .40, .34, BZ), (58, .46, .44, .34, TS), (112, .40, .38, .32, TS), (160, .46, .42, .34, BZ), (214, .42, .40, .32, TS), (262, .46, .44, .34, TS), (312, .42, .38, .32, BZ)), .35)
    M.use("Teeth1")
    band("BronzeDark", 1.62, 2.05, 2.34, 2.06)
    teeth(1.95, 2.12, ((4, .66, .86, .48, TS), (36, .58, .74, .44, BZ), (66, .68, .90, .50, TS), (101, .60, .78, .44, TS), (133, .66, .84, .48, TS), (166, .58, .92, .46, BZ), (199, .68, .80, .50, TS), (233, .60, .88, .44, TS), (264, .64, .74, .46, BZ), (297, .60, .90, .48, TS), (330, .62, .78, .44, TS)), .55)
    M.use("Teeth2")
    band("Bronze", 0.72, 1.08, 1.86, 1.56)
    teeth(0.98, 1.62, ((20, .54, .66, .40, BZ), (60, .58, .74, .42, TS), (102, .52, .62, .38, TS), (141, .58, .72, .42, TS), (184, .54, .66, .40, BZ), (222, .56, .76, .40, TS), (262, .54, .64, .38, TS), (303, .58, .72, .42, BZ), (342, .50, .62, .38, TS)), .5)

    for name, (mid, kl, plates, studs, tt) in JAWS.items():
        M.use(name)
        place(AX, FY + JY, AZ)
        rr = curve([(y * kl, r) for y, r in JR])
        S = Surf(rr, jawfac(mid), [-15, 15])
        ys = [y * kl for y, _ in JR]
        inn = lambda y: rr(y) - max(rr(y) * .45 if rr(y) < 1.2 else .62, .06)
        rows = []
        for y in ys:
            I = Surf(inn, S.fac, S.brk)
            rows.append([S.at(mid + a, min(y, 5.3 * kl), -.05) for a in (-43.5, -15, 15, 43.5)] + [I.at(mid + a, min(y, 5.3 * kl)) for a in (42.5, 15, -15, -42.5)])
        bm = rowsbm(rows)
        _, rad = around(mid)
        for f in bm.faces:
            f.material_index = 2 if f.normal.dot(rad) < -.25 else 0 if f.normal.dot(rad) > .3 else 1
        lay(bm, ("Hem", "Hem", "Gullet"))
        for a, b, mat, y0, y1, out, lift, chips, crack in plates:
            plate(mat, S, mid + a - 2 * (a < -30), mid + b + 2 * (b > 30), y0 * kl, y1 * kl, out, lift, chips, crack, t=.34 if y0 < 3 else .22, bevel=.07 if y0 < 4 else .05, base=mid)
        for mat, a, y, size, sink, spin, lean, top, chips in studs:
            stud(mat, S, mid + a, y * kl, size, sink - .2, spin, lean, top, chips)
        I = Surf(inn, S.fac, S.brk)
        for y, row in tt:
            plate("Hem", I, mid - 39, mid + 39, y * kl - .34, y * kl + .34, .02, t=.14, bevel=.03, base=mid)        # 이가 박힌 턱
            for a, w, ln, mat in row:
                b = I.at(mid + a, y * kl)
                sd, rd = around(mid + a)
                M.shard(mat, b + rd * .12, b - rd * ln - V((0, ln * .25, 0)), w, .62, sd, 1.0, .5, .06)


# ═════════════════════════════ 신전에서 묻혀 온 것 ═════════════════════════════
def bricks(S, az, y, rows):
    """벽에서 뜯겨 박힌 벽돌 토막: (색, 옆 자리, 높이 자리, 폭, 높이, 솟음, 비틀기)."""
    for mat, da, dy, w, h, d, spin in rows:
        stud(mat, S, az + da, y + dy, (w, h, d), .35, spin, 0, (.94, .94), ((1, 1, .16),), .05)


def strap(S, a0, a1, y, w, chips, rivets, out=.10):
    """찢긴 청동 띠: 껍질 위에 감겨 눌렸다."""
    plate("Bronze", S, a0, a1, y - w / 2, y + w / 2, out + .10, 0, chips, None, t=.3, bevel=.04)
    for a in rivets:
        stud("BronzeDark", S, a, y, (.32, .32, out + .20), 0, 45, 0, (.6, .6), bevel=0)


def painted(S, az, y, w, h, d, spin):
    """청록 칠이 남은 돌: 돌 → 청록 칠 → 황토 줄."""
    stud("BrickPale", S, az, y, (w, h, d), .3, spin, 0, (.96, .96), ((1, 1, .3), (-1, -1, .2)), .06)
    stud("Teal", S, az, y + h * .10, (w * .84, h * .50, d + .07), .2, spin, 0, (1, 1), ((1, 1, .22),), .02)
    stud("Ochre", S, az, y - h * .30, (w * .84, h * .13, d + .07), .2, spin, 0, (1, 1), (), 0)


# ═════════════════════════════ 모래 둔덕 ═════════════════════════════
def heap(mat, at, y0, y1, rim, top=.86):
    """각진 모래 층 하나: rim = 고르게 돌아가는 방위마다 길이."""
    n = len(rim)
    pt = lambda i, y, k: (at[0] + math.sin(i * math.tau / n) * rim[i] * k, y, at[1] - math.cos(i * math.tau / n) * rim[i] * k)
    M.skin(mat, [[pt(i, y, k) for i in range(n)] for y, k in ((y0, 1.05), (y1 - (y1 - y0) * .35, 1.0), (y1, top))], 0)


def tail(R, h, table):
    """꼬리 고리 하나."""
    S = body(R, h / 2.7)
    k = h / 2.7
    drum("Core", [(-1.0 * k, R * .55), (-.4 * k, R * .76), (1.6 * k, R * .68), (2.7 * k, R * .5)])
    for a, b, mat, y0, y1, out, lift, chips in table:
        plate(mat, S, a, b, y0 * k, y1 * k, out, lift, chips, None, t=.30, bevel=.05)
    return S


# ═════════════════════════════ 샌드웜 ═════════════════════════════
HC, HR, HB = V((0.4, -0.9, 5.2)), 5.0, 2.85        # 등 고리: 가운데, 굽이 반지름, 몸 반지름
TX, TZ = -5.9, 9.2                                 # 꼬리가 솟는 자리


def arch(v):
    """곧은 몸(+Y 로 나아감)을 X-Y 면의 고리로 휜다. 등(+Z)이 바깥."""
    a = v.y / HR
    r = HR + v.z
    return V((math.cos(a) * r, math.sin(a) * r, -v.x))


def sandworm():
    global WARP
    joints = [("Mound", None, (AX, 0, AZ))]
    joints += [("Seg%d" % i, "Seg%d" % (i - 1) if i > 1 else None, (AX, segy(i), AZ)) for i in range(1, 8)]
    joints += [("Face", "Seg7", (AX, FY, AZ))]
    jy = FY + JY
    joints += [("JawA", "Face", (AX, jy, AZ + 2.45)), ("JawB", "Face", (AX + 2.65, jy, AZ)), ("JawC", "Face", (AX, jy, AZ - 2.45)), ("JawD", "Face", (AX - 2.65, jy, AZ)),
               ("Teeth1", "Face", (AX, FY + 1.9, AZ)), ("Teeth2", "Face", (AX, FY + .9, AZ)), ("Hump", None, tuple(HC)), ("HumpMound", None, (HC.x, 0, HC.z)),
               ("Tail1", None, (TX, -.4, TZ)), ("Tail2", "Tail1", (TX, 1.9, TZ)), ("Tail3", "Tail2", (TX, 4.0, TZ)), ("TailMound", None, (TX, 0, TZ))]
    # ── 목 일곱 고리(첫 고리 밑으로 세 고리가 더 묻혀 있어 뻗을 때 끌려 나온다)
    skins = {}
    for i in range(1, 8):
        M.use("Seg%d" % i)
        if i == 1:
            for j, n in ((1, 4), (2, 6), (3, 2)):
                place(AX, segy(1) - PITCH * j, AZ)
                ring(n, 3.5, big=.6, flip=True)
        place(AX, segy(i), AZ)
        skins[i] = ring(i, RAD[i - 1], charge=i > 1, neck=i == 7)
    # ── 박혀 온 신전 조각: 손으로 고른 자리
    def on(i):
        M.use("Seg%d" % i)
        place(AX, segy(i), AZ)
        return skins[i]
    bricks(on(3), 62, .55, (("Brick", 0, 0, 1.25, .62, .62, 8), ("BrickPale", 12, -.66, 1.05, .56, .50, 3), ("Brick", -9, -.70, .80, .56, .42, 14)))
    strap(on(4), 246, 318, .10, .62, ((0, 1, .30), (1, 0, .34)), (256, 274, 306))
    painted(on(5), 52, .15, 1.75, 1.35, .55, -9)
    bricks(on(6), 306, .30, (("BrickPale", 0, 0, 1.20, .60, .58, -10), ("Brick", 9, -.68, .95, .56, .50, -4)))
    strap(on(7), 34, 96, -.05, .56, ((1, 1, .34),), (44, 62, 80))
    painted(on(2), 300, .25, 1.5, 1.2, .5, 12)

    head()

    # ── 등 고리: 모래에서 나와 다시 모래로 드는 아홉 고리
    M.use("Hump")
    M.XF = Matrix.Translation(HC)
    WARP = arch
    step = math.pi * HR / 7
    base = M.XF.copy()
    for j, n in ((-1, 5), (0, 2), (1, 4), (2, 7), (3, 3), (4, 6), (5, 1), (6, 5), (7, 2)):
        g = arch
        WARP = lambda v, d=j * step: g(V((v.x, v.y + d, v.z)))
        S = ring(n, HB, step, big=.92, flip=j % 2 == 0)
        if j == 2:
            strap(S, 196, 262, .0, .6, ((0, 0, .3), (1, 1, .3)), (206, 226, 250))
        if j == 4:
            painted(S, 128, .1, 1.6, 1.1, .5, 8)
        if j == 1:
            bricks(S, 226, .3, (("Brick", 0, 0, 1.2, .55, .55, -7), ("BrickPale", 14, -.55, .9, .5, .45, 4)))
    WARP = None
    M.XF = base

    # ── 꼬리: 세 고리 + 뒤로 뻗는 돌 못
    M.use("Tail1")
    place(TX, -.4, TZ)
    tail(1.95, 2.3, ((-28, 30, B_, -1.0, 1.4, -.05, 0, ()), (34, 108, M_, -1.0, 1.5, .04, 3, ((1, 0, .3),)), (112, 178, D_, -1.1, 1.4, .06, 0, ((0, 1, .3),)), (182, 246, D_, -1.0, 1.5, .02, 4, ((1, 0, .35),)), (250, 328, S_, -1.1, 1.4, .06, 0, ((0, 0, .3),))))
    place(TX, -2.7, TZ)
    tail(2.0, 2.3, ((-30, 40, B_, -1.0, 1.4, 0, 0, ()), (44, 130, S_, -1.0, 1.5, .04, 0, ()), (134, 226, D_, -1.0, 1.4, .06, 0, ()), (230, 326, M_, -1.0, 1.5, .02, 0, ())))
    place(TX, -5.0, TZ)
    tail(2.0, 2.3, ((-26, 52, B_, -1.0, 1.4, 0, 0, ()), (56, 144, M_, -1.0, 1.5, .04, 0, ()), (148, 236, D_, -1.0, 1.4, .06, 0, ()), (240, 330, S_, -1.0, 1.5, .02, 0, ())))
    M.use("Tail2")
    place(TX, 1.9, TZ)
    S = tail(1.66, 2.1, ((-32, 26, B_, -1.0, 1.4, -.05, 0, ()), (30, 98, S_, -1.1, 1.5, .06, 0, ((0, 0, .3),)), (102, 170, D_, -1.0, 1.4, .02, 4, ()), (174, 252, D_, -1.1, 1.5, .06, 0, ((1, 1, .35),)), (256, 324, M_, -1.0, 1.4, .02, 4, ((0, 0, .25),))))
    stud(D_, S, 180, .1, (1.2, 1.0, .75), .2, 4, .4, (.55, .5), ((1, 1, .2),), .05)
    M.use("Tail3")
    place(TX, 4.0, TZ)
    S = tail(1.32, 1.7, ((-34, 34, B_, -1.1, 1.6, -.03, 0, ()), (38, 142, S_, -1.1, 1.7, .05, 0, ((1, 0, .3),)), (146, 236, D_, -1.2, 1.6, .06, 0, ()), (240, 322, S_, -1.1, 1.7, .03, 3, ((0, 0, .25),))))
    drum("BronzeDark", [(.80, .92), (.92, 1.06), (1.34, 1.02), (1.44, .84)], 0)
    for a, w, y1, mat in ((0, .90, 4.6, M_), (92, .84, 4.1, S_), (180, .94, 5.2, D_), (268, .84, 4.4, S_)):           # 네 갈래로 모인 돌 못
        sd, rd = around(a)
        M.shard(mat, rd * .44 + V((0, 1.0, 0)), rd * .10 + V((0, y1, 0)), w, .74, sd, 1.05, .16, .05)
    M.turned(None)

    # ── 모래 둔덕과 뚫릴 때 튄 바닥판
    M.use("Mound")
    heap("SandDark", (AX, AZ), -.3, .62, (5.9, 6.3, 5.5, 6.2, 5.7, 5.2, 5.6, 5.3, 5.8, 6.1, 5.4, 6.0))
    heap("Sand", (AX - .1, AZ - .1), .2, 1.25, (5.0, 4.8, 5.2, 4.9, 4.6, 4.9, 4.6, 4.8, 5.1, 4.7, 5.0), .84)
    heap("Sand", (AX + .1, AZ), .8, 1.80, (4.3, 4.5, 4.2, 4.4, 4.1, 4.3, 4.5, 4.2, 4.4), .80)
    for mat, a, r, y, size, rot, top in (("Flag", 24, 4.75, 1.25, (2.6, .55, 2.0), (-38, 24, 4), .94), ("FlagDark", 66, 4.95, 1.15, (1.9, .50, 1.7), (-30, 70, -8), .92), ("Flag", 128, 4.9, 1.0, (2.2, .55, 1.6), (-34, 130, 6), .94), ("FlagDark", 204, 4.8, 1.05, (2.0, .5, 1.8), (-30, 200, -5), .92),
                                         ("Flag", 262, 4.95, 1.25, (2.5, .55, 1.9), (-40, 266, 7), .94), ("FlagDark", 318, 4.85, 1.10, (2.1, .5, 1.6), (-32, 312, -10), .92), ("Flag", 350, 5.75, .62, (1.3, .42, 1.0), (-8, 40, 10), .9), ("FlagDark", 95, 6.2, .42, (1.2, .4, .9), (6, 15, -6), .9), ("Brick", 290, 6.1, .50, (1.2, .5, .7), (4, 60, 8), .95), ("Brick", 40, 6.2, .46, (1.1, .5, .65), (-5, 110, 4), .95)):
        _, rd = around(a)
        M.block(mat, (AX + rd.x * r, y, AZ + rd.z * r), size, (rot[0], -rot[1], rot[2]), (top, top), (0, 0), .06)
    M.use("HumpMound")          # 쉬는 자세 = 고리가 X 축으로 누웠을 때의 두 발(놓인 방향은 Hump 와 같은 ry 로)
    for s, rim, r2 in ((1, (3.9, 3.6, 3.9, 3.5, 3.8, 3.4, 3.7, 3.9, 3.5), (3.3, 3.1, 3.4, 3.0, 3.2, 3.3, 3.1)), (-1, (3.7, 3.9, 3.4, 3.8, 3.6, 3.9, 3.5, 3.6), (3.2, 3.4, 3.0, 3.3, 3.1, 3.2, 3.4))):
        x = HC.x + s * 4.75
        heap("SandDark", (x, HC.z), -.3, .55, rim)
        heap("Sand", (x + .1, HC.z + .1), .2, 1.15, r2, .8)
    for mat, x, y, z, size, rot in (("Flag", 7.3, .85, 2.55, (2.0, .5, 1.5), (30, 20, -14)), ("FlagDark", -6.8, .75, 2.7, (1.7, .45, 1.4), (28, -25, 12)), ("Flag", -6.2, .8, 7.9, (1.9, .5, 1.4), (-32, 18, 10)), ("FlagDark", 6.0, .8, 8.0, (1.6, .45, 1.3), (-30, -16, -8))):
        M.block(mat, (x, y, z), size, rot, (.93, .93), (0, 0), .06)
    M.use("TailMound")
    heap("SandDark", (TX, TZ), -.3, .5, (2.7, 2.5, 2.8, 2.4, 2.6, 2.7, 2.5, 2.8))
    heap("Sand", (TX, TZ), .2, .95, (2.3, 2.1, 2.3, 2.0, 2.2, 2.1, 2.3), .8)
    for mat, x, y, z, size, rot in (("Flag", 1.9, .75, -1.2, (1.4, .4, 1.1), (30, -58, 6)), ("FlagDark", -2.0, .7, -.9, (1.2, .4, 1.0), (28, 60, -8))):
        M.block(mat, (TX + x, y, TZ + z), size, rot, (.93, .93), (0, 0), .05)
    return joints


HY = -24      # 등 고리가 놓인 방향
SHUT = {"JawA": (0,) * 3, "JawB": (0,) * 3, "JawC": (0,) * 3, "JawD": (0,) * 3}


def neck(xs, face, ys=(0,) * 7, zs=(0,) * 7, base=(0, 0, 0), fy=0, fz=0, jaw=0, hump=(0, 0, 0, 0), tail=((0, 0), (0, 0), (0, 0)), tdown=0.0, tm=0.0, more=None):
    """자세 한 줄: xs·ys·zs = Seg1~7 의 rx·ry·rz, jaw = 턱이 벌어지는 도, hump = (x, y, z, 굴림), tail = (rx, rz) 셋."""
    p = {"Mound": (0,) * 9}
    for i in range(7):
        p["Seg%d" % (i + 1)] = (tuple(base) if i == 0 else (0, 0, 0)) + (xs[i], ys[i], zs[i], 0, 0, 0)
    p["Face"] = (0, 0, 0, face, fy, fz, 0, 0, 0)
    p["JawA"], p["JawC"] = (0, 0, 0, jaw * 1.04, 0, 0, 0, 0, 0), (0, 0, 0, -jaw * .96, 0, 0, 0, 0, 0)
    p["JawB"], p["JawD"] = (0, 0, 0, 0, 0, -jaw, 0, 0, 0), (0, 0, 0, 0, 0, jaw, 0, 0, 0)
    p["Teeth1"], p["Teeth2"] = (0, 0, 0, 0, jaw * .3, 0, 0, 0, 0), (0, 0, 0, 0, -jaw * .4, 0, 0, 0, 0)
    p["Hump"] = tuple(hump[:3]) + (0, HY, hump[3], 0, 0, 0)
    p["HumpMound"] = (0, 0, 0, 0, HY, 0, 0, 0, 0)
    for i, (a, b) in enumerate(tail):
        p["Tail%d" % (i + 1)] = (0, -tdown if i == 0 else 0, 0, a, 0, b, 0, 0, 0)
    p["TailMound"] = (0, tm, 0, 0, 0, 0, 0, 0, 0)
    p.update(more or {})
    return p


POSES = {
    "Idle": neck((20, 14, 0, -16, -26, -28, -24), -18, zs=(7, 5, -3, -8, -8, -3, 2), ys=(0, 0, 0, 4, 4, 0, 0), tail=((-10, -8), (-16, -10), (-20, -12))),
    "Threat": neck((20, 14, 4, -12, -24, -28, -26), -12, zs=(-5, -4, 0, 4, 5, 2, 0), jaw=58, hump=(0, .7, 0, 10), tail=((6, 6), (12, 10), (14, 12))),
    "Coil": neck((44, 22, -6, -44, -46, -34, -16), -6, zs=(10, 6, 0, -8, -8, -4, 0), base=(0, -3.6, 1.2), hump=(0, -2.2, 0, -14), tail=((-20, -10), (-26, -14), (-26, -14))),
    "Slam": neck((2, -10, -24, -34, -34, -28, -18), -4, base=(0, 3.2, 0), zs=(3, 2, 0, -2, -2, 0, 0), hump=(0, -.8, 0, 16), tail=((14, 4), (16, 6), (18, 6))),
    "Eat": neck((-34, -20, -10, -10, -20, -32, -32), -20, base=(0, 5.2, -1.6), jaw=60, hump=(0, -.6, 0, 20), tail=((10, -6), (14, -8), (16, -10))),
    "Combo": neck((22, 20, 14, 4, -14, -34, -42), -34, zs=(0, 2, 2, 0, -2, -2, 0), jaw=16, hump=(0, .4, 0, -8), tail=((-6, 8), (-10, 12), (-14, 14))),
    "TailOnly": neck((0,) * 7, 0, base=(0, -36, 0), hump=(0, -11, 0, 0), tail=((14, -12), (-16, 10), (-30, 18)), tdown=-4.4),
    "Fallen": neck((-50, -38, -6, 2, 2, 2, 2), -4, zs=(0, -4, -12, -20, -22, -22, -18), base=(0, 2.4, 0), fz=-10, jaw=34, hump=(0, -2.6, 0, 0), tail=((-46, 20), (-22, 10), (-10, 6))),
    # 위 여덟 말고 하나 더: 바로 앞 칸(z -12 언저리)의 뼈를 먹을 때
    "EatNear": neck((0, -14, -30, -38, -36, -30, -18), -10, base=(0, 4.8, .4), jaw=60, hump=(0, -.6, 0, 20), tail=((10, -6), (14, -8), (16, -10))),
}


# ═════════════════════════════ 굴을 채우는 몸통 한 마디 · 뼈 더미 ═════════════════════════════
LINK = 5.4           # 마디 길이(+0 → 다음 마디를 -Z 로 이만큼 옮겨 붙인다)
LR = 3.4


def link():
    """누운 몸통 한 마디: 원점 = 바닥 가운데(몸이 바닥에 닿음), 앞 = -Z. 고리 둘, 앞뒤 고리와 같은 반지름이라 끝없이 이어진다."""
    M.use("Body")
    for j, n, fl in ((0, 3, False), (1, 6, True)):
        M.XF = Matrix.Translation((0, LR * .95, LINK / 2 - 1.35 - j * LINK / 2)) @ Matrix.Rotation(math.radians(-90), 4, "X")
        S = ring(n, LR, LINK / 2, charge=True, big=.8, flip=fl)
        if j == 0:
            painted(S, 246, .2, 1.6, 1.2, .5, 9)
            strap(S, 66, 122, .0, .6, ((0, 0, .3), (1, 1, .3)), (76, 96, 112))
        else:
            bricks(S, 118, .4, (("Brick", 0, 0, 1.2, .6, .55, 6), ("BrickPale", 11, -.62, .95, .55, .5, -3)))
    M.turned(None)
    return [("Body", None, (0, LR * .95, 0))]


def longbone(a, b, r, knob, up=(0, 1, 0)):
    """긴 뼈: 가는 허리, 양 끝이 두 덩이로 갈라진 뭉툭한 마디. 큰 면만."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    s = d.cross(V(up)).normalized()
    M.loft("Bone", tuple(s), [tuple(a.lerp(b, t)) + (r * k, r * k * .9) for t, k in ((0, 1.35), (.16, 1.0), (.5, .84), (.84, 1.0), (1, 1.35))], .5, .04)
    for c, e in ((a, -1), (b, 1)):
        for q, k in ((1, 1.0), (-1, .84)):
            p = c + s * q * r * .95 + d * e * .08
            M.loft("Bone", tuple(s), [tuple(p - d * knob * .75 * k) + (knob * .5 * k, knob * .5 * k), tuple(p - d * knob * .2 * k) + (knob * .72 * k, knob * .74 * k),
                                      tuple(p + d * knob * .4 * k) + (knob * .66 * k, knob * .66 * k), tuple(p + d * knob * .8 * k) + (knob * .34 * k, knob * .36 * k)], .55, .03)


def rib(pts, w0, w1, t):
    """굵은 갈비 활: 납작한 네모 단면이 휘며 가늘어진다."""
    ps = [V(p) for p in pts]
    n = len(ps) - 1
    rows = []
    nor = (ps[1] - ps[0]).cross(ps[-1] - ps[0]).normalized()
    for i, p in enumerate(ps):
        d = (ps[min(i + 1, n)] - ps[max(i - 1, 0)]).normalized()
        o = d.cross(nor)
        w = (w0 + (w1 - w0) * i / n) / 2
        k = t / 2 * (1 - .45 * i / n)
        rows.append([p + nor * x * w + o * y * k for x, y in ((1, -.55), (1, .55), (.5, 1), (-.5, 1), (-1, .55), (-1, -.55), (-.5, -1), (.5, -1))])
    M.skin("Bone", rows, 0)


def bonepile():
    M.use("Body")
    heap("SandDark", (0, 0), -.3, .22, (2.7, 2.5, 2.75, 2.45, 2.7, 2.6, 2.4, 2.7, 2.5, 2.65))
    heap("Sand", (-.15, .15), 0, .55, (2.1, 1.9, 2.2, 1.95, 2.1, 1.8, 2.05, 2.15), .72)
    heap("Sand", (.3, .5), .3, .85, (1.25, 1.1, 1.3, 1.05, 1.2, 1.15), .66)
    # 갈비 활 넷: 모래에서 솟아 안쪽으로 굽는다 — 크기·기울기가 저마다 다르다
    rib(((-1.75, -.1, .95), (-2.0, .85, .85), (-1.75, 1.60, .72), (-1.05, 2.05, .60), (-.30, 2.02, .52)), .58, .30, .40)
    rib(((-1.55, -.1, .02), (-1.85, .75, -.05), (-1.62, 1.40, -.12), (-1.0, 1.78, -.20), (-.35, 1.72, -.24)), .54, .28, .38)
    rib(((1.75, .0, 1.05), (2.05, .80, 1.10), (1.85, 1.45, 1.12), (1.25, 1.82, 1.10)), .56, .34, .40)
    rib(((-1.35, -.1, -.85), (-1.62, .50, -1.0), (-1.45, .98, -1.12), (-1.0, 1.22, -1.22)), .48, .28, .34)
    # 긴 뼈 셋: 하나는 앞에 가로로, 하나는 비스듬히 꽂히고, 하나는 반쯤 묻혔다
    longbone((-1.35, .30, -1.75), (1.75, .52, -1.15), .27, .46)
    longbone((.25, .45, .35), (1.55, 1.72, -.35), .24, .42, (0, 0, 1))
    longbone((.35, .72, 1.75), (2.0, .20, .15), .22, .38)
    M.block("BoneDark", (.35, .62, -.45), (.75, .42, .60), (10, 24, -12), (.8, .8), (0, 0), .06)
    M.block("BoneDark", (-.55, .66, -.70), (.55, .36, .48), (-8, -30, 9), (.8, .8), (0, 0), .05)
    return [("Body", None, (0, 0, 0))]


# ═════════════════════════════ 실루엣 세 안(덩어리만) ═════════════════════════════
def smoothpath(pts, n):
    """손으로 찍은 점을 지나는 길(Catmull-Rom)을 같은 길이 n 토막으로."""
    p = [V(q) for q in pts]
    p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    fine = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(20):
            t = i / 20
            fine.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    fine.append(p[-2])
    ln = [0]
    for a, b in zip(fine, fine[1:]):
        ln.append(ln[-1] + (b - a).length)
    out = []
    for i in range(n + 1):
        s = ln[-1] * i / n
        k = max(j for j in range(len(ln)) if ln[j] <= s + 1e-6)
        k = min(k, len(fine) - 2)
        out.append(fine[k].lerp(fine[k + 1], (s - ln[k]) / max(1e-6, ln[k + 1] - ln[k])))
    return out


def mass(pts, n, r0, r1, back=(0, 1, 0), fins=None, flare=1.0):
    """고리 덩어리 몸. fins = (첫 고리, 끝 고리, 크기) 등판돌."""
    ps = smoothpath(pts, n)
    for i, (a, b) in enumerate(zip(ps, ps[1:])):
        d = (b - a).normalized()
        R = r0 + (r1 - r0) * i / max(1, n - 1)
        u = V(back) - d * V(back).dot(d)
        u = u.normalized() if u.length > .1 else V((0, 0, 1))
        s = d.cross(u)
        rows = [[a + d * t + (s * math.sin(q) + u * math.cos(q) * .93) * r for q in (math.radians(18 + 36 * j) for j in range(10))] for t, r in ((-.5, R * .8), (-.6, R * flare), (.4, R * flare), ((b - a).length, R * .8))]
        M.skin(("Shell", "ShellDark")[i % 2], rows, .06)
        if fins and fins[0] <= i <= fins[1]:
            k = fins[2] * (.6 + .4 * (i - fins[0]) / max(1, fins[1] - fins[0]))
            c = a + u * R * .8 + d * .4
            M.shard("ShellDark", c, c + u * k * 1.3 - d * k * .9, k * 1.5, k * .8, s, 1.0, .5, .06)
    return ps[-1], (ps[-1] - ps[-2]).normalized()


def beak(c, d, r, ln, jaws, opened, up=(0, 1, 0), top=1.0):
    """턱 쐐기 jaws 장. 살짝 벌려 갈라진 선이 보인다."""
    d = d.normalized()
    u = (V(up) - d * V(up).dot(d)).normalized()
    s = d.cross(u)
    drumrows = [[c + d * t + (s * math.sin(q) + u * math.cos(q)) * k for q in (math.radians(36 * j) for j in range(10))] for t, k in ((-.6, r * 1.1), (.5, r * 1.12), (.9, r * .9))]
    M.skin("ShellDark", drumrows, .06)
    M.skin("Core", [[c + d * t + (s * math.sin(q) + u * math.cos(q)) * r * .7 for q in (math.radians(36 * j) for j in range(10))] for t in (.8, 1.0)], 0)
    for j in range(jaws):
        q = math.tau * j / jaws
        o, e = u * math.cos(q) + s * math.sin(q), s * math.cos(q) - u * math.sin(q)
        k = ln * (top if j == 0 else 1)
        w = r * math.sin(math.pi / jaws)
        t = math.radians(opened)
        f, g = d * math.cos(t) + o * math.sin(t), o * math.cos(t) - d * math.sin(t)
        b = c + d * .7 + o * r * .75
        rows = [[b + f * y + g * x + e * z for x, z in ((h, -v * .6), (h, v * .6), (h - .4 * r * (1 - .94 * y / k), v), (h - .4 * r * (1 - .94 * y / k), -v))] for y, h, v in ((0, r * .32, w), (k * .35, r * .25, w * .9), (k * .75, -r * .28, w * .42), (k, -r * .72, w * .06))]
        M.skin(("ShellMid", "Shell")[j % 2], rows, .05)


def sil_a():      # 송곳: 가늘고 긴 몸이 두 번 굽이치고 머리는 바늘
    M.use("Body")
    mass(((6, -3, 10), (5, 5, 8.6), (1, 5.4, 6.8), (-2, -3, 5)), 8, 2.0, 2.0)
    mass(((-4, -3, 4), (-3, 3.4, 2.4), (0, 3.2, .8), (2, -3, -1)), 7, 2.0, 2.0)
    c, d = mass(((1.5, -2, -3), (1.8, 5, -.6), (.4, 11, .6), (0, 16.4, -1.0), (0, 18.6, -5.0)), 11, 2.0, 1.6, (0, .3, 1))
    beak(c, d, 1.9, 7.6, 4, 0)
    for x, z in ((6, 10), (-2, 5), (-4, 4), (2, -1), (1.5, -3)):
        heap("Sand", (x, z), -.3, .8, (3.2, 2.9, 3.3, 2.8, 3.1, 3.0, 3.2))


def sil_b():      # 무너진 신전 기둥: 굵은 목 + 등 고리 하나 + 꼬리, 뒤로 누운 판돌이 머리로 갈수록 커진다
    M.use("Body")
    mass(((6, -3, 8), (5.2, 4, 7.4), (0, 6.2, 5.2), (-4.8, 4, 3.2), (-5.2, -3, 2.8)), 8, 2.9, 2.9, (0, 1, .01), (1, 6, 1.0))
    c, d = mass(((.6, -2, -3.4), (.4, 5, -1.6), (.5, 11, -1.4), (.6, 16, -3.6), (.6, 17.6, -7.4)), 8, 3.5, 3.1, (0, .3, 1), (1, 7, 2.0))
    beak(c, d, 3.2, 5.8, 4, 0, top=1.1)
    mass(((-5.9, -1, 9.2), (-6, 2.4, 9.2), (-6.6, 4.6, 9)), 3, 1.7, 1.1)
    M.shard("Worn", (-6.6, 4.4, 9), (-7.6, 7.2, 8.4), 1.3, 1.0)
    for x, z, k in ((.6, -3.4, 1.6), (5.6, 7.8, 1.15), (-5, 3, 1.1), (-5.9, 9.2, .8)):
        heap("Sand", (x, z), -.3, .7 + k * .3, [q * k for q in (3.5, 3.2, 3.6, 3.1, 3.4, 3.3, 3.5)])


def sil_c():      # 쟁기: 낮고 길게 누운 등이 네 칸을 다 채우고 넓적한 삽 머리만 든다
    M.use("Body")
    c, d = mass(((-5, -2.5, 10), (-5, 2.4, 7.4), (0, 3.4, 5.6), (4.6, 2.6, 2.6), (3.4, 2.6, -2.4), (.4, 6.5, -3.4), (0, 11.6, -3.0), (0, 13.6, -6.6)), 16, 2.6, 3.5, (0, 1, .5), (3, 13, 2.6), 1.05)
    beak(c, d, 4.1, 5.0, 3, 12, top=1.45)
    for x, z, k in ((-5, 10, 1.1), (0, 5, 1.2), (3, 0, 1.2)):
        heap("Sand", (x, z), -.3, .9, [q * k for q in (3.9, 3.5, 4.0, 3.4, 3.8, 3.6)])


def simple(fn):
    def f():
        fn()
        return [("Body", None, (0, 0, 0))]
    return f


# ═════════════════════════════ 조립 ═════════════════════════════
def build(mid, fn, names=None):
    M.MOB = mid
    M.turned(None)
    joints = fn()
    order = [j[0] for j in joints]
    if names:
        assert sorted(order) == sorted(names.split()), "관절 이름이 다르다 %s" % (set(order) ^ set(names.split()))
    parts = []
    for (host, mat), obs in sorted(O.PIECES.items(), key=lambda kv: (order.index(kv[0][0].split("__")[1].rstrip("_")), kv[0][1])):
        parts.append((host.split("__")[1].rstrip("_"), mat, O.dress(O.join(obs, "%s_%s" % (host, mat)), mat, 12)))
    O.PIECES.clear()
    assert {p[0] for p in parts} == set(order), "부품 없는 관절 %s" % (set(order) - {p[0] for p in parts})
    n = [O.tris(p[2]) for p in parts]
    print("%s  부품 %d  삼각형 %d  가장 큰 메시 %d(%s)" % (mid, len(parts), sum(n), max(n), parts[n.index(max(n))][2].name))
    assert max(n) <= 20000, "메시 하나가 2만을 넘는다"
    return {"id": mid, "joints": joints, "parts": parts}


def spot(m, joint, v=(0, 0, 0)):
    """지금 자세에서 관절 좌표의 점(관절 자리 기준)이 온 자리와 관절의 회전."""
    piv = next(V(p) for n, _, p in m["joints"] if n == joint)
    ob = next(o for n, _, o in m["parts"] if n == joint)
    w = M.B2R @ ob.matrix_world @ M.B2R
    return w @ (piv + V(v)), w.to_3x3()


def extent(m, skip=()):
    pts = [M.B2R @ (ob.matrix_world @ v.co) for n, _, ob in m["parts"] if n not in skip for v in ob.data.vertices]
    pts = [p for p in pts if p.y > -.05]
    return [(min(p[i] for p in pts), max(p[i] for p in pts)) for i in range(3)]


def report(m):
    """자세마다 자리·높이·입 끝을 잰다."""
    for k, p in POSES.items():
        M.pose(m, p)
        e = extent(m)
        tip, _ = spot(m, "Face", (0, JY + 5.2, 0))
        mouth, _ = spot(m, "Face", (0, JY + 1.5, 0))
        low = min((ob.matrix_world @ v.co).z for n, _, ob in m["parts"] if n[:3] in ("Jaw", "Fac") for v in ob.data.vertices)
        print("%-9s x %.1f~%.1f  높이 %.1f  z %.1f~%.1f  | 턱 끝 (%.1f, %.1f, %.1f) 입 (%.1f, %.1f, %.1f) 머리 낮은 곳 %.1f" % ((k, *e[0], e[1][1], *e[2]) + tuple(tip) + tuple(mouth) + (low,)))
    M.pose(m, POSES["Idle"])
    e = extent(m)
    assert e[0][0] >= -9.05 and e[0][1] <= 9.05 and e[2][0] >= -12.05 and e[2][1] <= 12.05, "대기 자세가 3×4 칸(18×24)을 벗어난다 %s" % (e,)
    assert 18 <= e[1][1] <= 22, "높이가 18~22 가 아니다 %.1f" % e[1][1]


# ═════════════════════════════ 렌더 ═════════════════════════════
def lit(on):
    """스택이 찬 모습 미리보기: Charge 재질을 켠다."""
    b = O.MATERIALS["Charge"].node_tree.nodes["Principled BSDF"]
    col = tuple((c / 255) ** 2.2 for c in (CHARGE_ON if on else COLORS["Charge"][0])) + (1,)
    b.inputs["Base Color"].default_value = b.inputs["Emission Color"].default_value = col
    b.inputs["Emission Strength"].default_value = 1.2 if on else 0.0


def sheet(files, cols, out):
    """그림 여럿을 한 장으로."""
    pics = []
    for f in files:
        im = bpy.data.images.load(f)
        w, h = im.size
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        pics.append(a.reshape(h, w, 4))
        bpy.data.images.remove(im)
        os.remove(f)
    rows = [np.concatenate(pics[i:i + cols], 1) for i in range(0, len(pics), cols)][::-1]
    a = np.concatenate(rows, 0)
    im = bpy.data.images.new("sheet", a.shape[1], a.shape[0])
    im.pixels.foreach_set(a.ravel())
    im.filepath_raw, im.file_format = os.path.join(M.OUT, out + ".png"), "PNG"
    im.save()


def grid(ahead=True):
    """3×4 칸(진한 줄)과 그 앞 두 줄(옅은 줄)."""
    t = [((x, .02, 0), (.14, .06, 24)) for x in (-9, -3, 3, 9)] + [((0, .02, z), (18, .06, .14)) for z in (-12, -6, 0, 6, 12)]
    a = M.boxes("GridLine", (60, 58, 56), t)
    return a if not ahead else a + M.boxes("GridAhead", (176, 96, 60), [((x, .02, -18), (.12, .05, 12)) for x in (-9, -3, 3, 9)] + [((0, .02, z), (18, .05, .12)) for z in (-18, -24)])


def man(x, z, y=0):
    return M.boxes("Dummy", (176, 180, 190), [((x + a, y + b, z), s) for a, b, s in ((-.5, 1, (.96, 2, 1)), (.5, 1, (.96, 2, 1)), (0, 3, (2, 2, 1)), (-1.5, 3, (.96, 2, 1)), (1.5, 3, (.96, 2, 1)), (0, 4.5, (1.2, 1, 1.2)))])


def hide(m, on):
    for _, _, ob in m["parts"]:
        ob.hide_render = on


ROOM = 3.0           # 알현실에서 키우는 배율


def room(m, cam, quick):
    """알현실 크기(288 × 276, 천장 80)의 상자 방. 사람 키 5, 3인칭 눈높이."""
    for ob in list(O.scol().objects):
        if ob.type == "LIGHT" or ob.name.startswith("Plane"):
            bpy.data.objects.remove(ob, do_unlink=True)
    w = bpy.context.scene.world.node_tree.nodes["Background"]
    w.inputs[0].default_value, w.inputs[1].default_value = (.50, .43, .36, 1), .30
    M.boxes("RoomFloor", (182, 154, 114), [((0, -1, 0), (288, 2, 276))])
    M.boxes("RoomSand", (214, 188, 134), [((0, -.9, 6), (204, 2, 124))])
    M.boxes("RoomWall", (178, 142, 106), [((0, 40, 139), (288, 80, 2)), ((-145, 40, 0), (2, 80, 276)), ((145, 40, 0), (2, 80, 276))])
    M.boxes("RoomTop", (150, 116, 84), [((0, 81, 0), (288, 2, 276))] + [((0, 78, z), (288, 4, 5)) for z in (-90, -40, 10, 60, 110)])
    M.boxes("RoomBand", (86, 124, 112), [((0, 57, 137.6), (288, 6, 1))])
    M.boxes("RoomHole", (22, 17, 14), [((-70, 17, 137.6), (36, 34, 1.2)), ((143.6, 15, 40), (1.2, 30, 32))])
    M.boxes("RoomPillar", (196, 160, 118), [((x, 37, z), (11, 74, 11)) for x in (-92, -46, 46, 92) for z in (-40, 96)] + [((x, 72, z), (15, 5, 15)) for x in (-92, -46, 46, 92) for z in (-40, 96)])
    for x, y, z, e in ((-44, 62, -20, 52000), (44, 62, -14, 46000), (-30, 50, 92, 20000), (-96, 56, 40, 26000), (96, 56, 40, 26000), (10, 56, -100, 30000)):
        li = bpy.data.lights.new("L", "POINT")
        li.energy, li.color, li.shadow_soft_size = e, (1, .80, .58), 3
        lo = bpy.data.objects.new("L", li)
        lo.location = H.R(x, y, z)
        O.scol().objects.link(lo)
    man(5, -72, .1)
    M.pose(m, POSES["Threat"])
    for _, _, ob in m["parts"]:
        ob.matrix_world = Matrix.Translation(H.R(0, .1, 44)) @ Matrix.Scale(ROOM, 4) @ ob.matrix_world
    M.shoot(cam, "SandWorm_room", (9, 9, -99), (0, 18, 40), (960, 600) if quick else (1600, 1000), 74)


def write_json(rigs, height):
    def one(m):
        P = []
        for n, mat, ob in m["parts"]:
            ob.matrix_world = Matrix()
            lo, hi = M.bounds([ob])
            rgb, rbx = COLORS[mat]
            q = {"Name": ob.name, "Joint": n, "Color": list(rgb), "Material": rbx, "At": [round(c, 3) for c in (lo + hi) / 2], "Size": [round(c, 3) for c in hi - lo]}
            if mat == "Charge":
                q["On"] = {"Color": list(CHARGE_ON), "Material": "Neon"}
            P.append(q)
        return {"Joints": [{"Name": n, "Parent": p, "Pivot": [round(c, 3) for c in v]} for n, p, v in m["joints"]], "Parts": P}
    w, r, b = rigs
    data = {"Height": height, "Footprint": [18, 24], **one(w), "Poses": {k: {j: [round(c, 2) for c in v] for j, v in p.items()} for k, p in POSES.items()},
            "Ring": {"Height": round(LR * 2, 2), "Pitch": LINK, **one(r)}, "BonePile": {"Height": 2.0, **one(b)}}
    path = os.path.join(HERE, "SandWorm.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print("JSON:", path)

    def lua(v):                                          # 표를 그대로 Luau 로(부품·관절·자세). 뼈 더미는 빼고 — 뼈는 올리지 않는다
        if isinstance(v, dict):
            return "{ " + ", ".join("%s = %s" % (k, lua(x)) for k, x in v.items() if x is not None) + " }"
        if isinstance(v, (list, tuple)):
            return "{ " + ", ".join(map(lua, v)) + " }"
        return json.dumps(v, ensure_ascii=False)

    def rows(name, items, pre="	"):
        return ["%s%s = {" % (pre, name)] + ["%s	%s," % (pre, lua(x)) for x in items] + [pre + "},"]
    L = ["--!strict", "-- 자동 생성: models/mobs/sandworm.py(export) — 손으로 고치지 않는다. 형식 = MobRigs. On = [포식]이 찼을 때의 빛깔, Ring = 굴을 채우는 몸통 한 마디", "return {", "	Height = %s," % height, "	Label = 13, -- 이름표 높이(머리 위는 화면 밖)", "	Buried = true, -- 땅속에 잠긴 몸이 있다: 윤곽선을 땅 위로 비치게 하지 않는다"]
    L += rows("Joints", data["Joints"]) + rows("Parts", data["Parts"])
    L += ["	Poses = {"] + ["		%s = %s," % (k, lua(p)) for k, p in data["Poses"].items()] + ["	},"]
    L += ["	Ring = {", "		Height = %s," % data["Ring"]["Height"], "		Pitch = %s," % LINK] + rows("Joints", data["Ring"]["Joints"], "		") + rows("Parts", data["Ring"]["Parts"], "		") + ["	},", "}", ""]
    with open(os.path.join(HERE, "..", "..", "src", "shared", "Combat", "SandWormRig.luau"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L))


def main():
    args = set(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["view"])
    bad = args - set("sil view mouth poses room ring bones review export quick".split())
    assert not bad, "모르는 인수 %s" % bad
    quick = "quick" in args
    bpy.ops.wm.read_factory_settings(use_empty=True)
    O.PIECES.clear()
    H.flat("Brass", (200, 170, 90))
    for key, (rgb, rbx) in COLORS.items():
        H.flat(key, rgb, .66, emit=1.0 if rbx == "Neon" else 0)
    os.makedirs(M.OUT, exist_ok=True)

    if "sil" in args:
        ms = [build("Sil" + k, simple(f)) for k, f in (("A", sil_a), ("B", sil_b), ("C", sil_c))]
        cam = M.stage(quick)
        for m, k in zip(ms, (1, 0, -1)):          # 왼쪽부터 A · B · C, 비스듬히 줄지어(카메라와 나란한 줄)
            at = (k * 25, 0, k * 21)
            M.pose(m, {}, at)
            for ob in grid(False):
                ob.location += H.R(*at)
        man(24, 2)
        M.shoot(cam, "SandWorm_silhouettes", (64, 40, -76), (3, 8.4, 0), (1500, 520) if quick else (2700, 940), 56)
        return

    worm = build("SandWorm", sandworm, JOINT_NAMES) if args & {"view", "mouth", "poses", "room", "review", "export"} else None
    if worm:
        report(worm)
    if "export" in args:
        height = round(extent(worm)[1][1], 1)
        rigs = [worm, build("SandWormRing", link), build("BonePile", bonepile)]
        write_json(rigs, height)
        org, front = O.marker("MobsOrigin_Marker"), O.marker("MobsFront_Marker")
        front.data.transform(Matrix.Translation((0, -3, 0)))
        O.export_glb([p[2] for m in rigs[:2] for p in m["parts"]] + [org, front], os.path.join(HERE, "SandWorm.glb"))
        return

    if not args & {"view", "mouth", "poses", "room", "ring", "bones", "review"}:
        return
    cam = M.stage(quick)
    res = (620, 560) if quick else (1300, 1180)
    if worm:
        hide(worm, True)
    if "ring" in args:
        m = build("SandWormRing", link)
        far = []
        for k in (-1, 1, 2):                            # 앞뒤로 이어 붙여 이음새를 본다
            for _, _, ob in m["parts"]:
                c = ob.copy()
                c.matrix_world = Matrix.Translation(H.R(0, 0, k * LINK))
                O.scol().objects.link(c)
                far.append(c)
        M.shoot(cam, "SandWorm_ring", (19, 11, -15), (0, 3, 1.5), res, 40)
        for ob in far:
            bpy.data.objects.remove(ob, do_unlink=True)
        hide(m, True)
    if "bones" in args:
        m = build("BonePile", bonepile)
        M.shoot(cam, "BonePile", (5.5, 6.5, -9.5), (0, .8, 0), res, 34)
        hide(m, True)
    if worm:
        hide(worm, False)
    if "view" in args:
        M.pose(worm, POSES["Idle"])
        ex = man(12.5, -9)
        for tag, eye in (("front", (0, 15, -58)), ("side", (58, 13, -1)), ("three", (34, 27, -42)), ("back", (-30, 25, 44))):
            M.shoot(cam, "SandWorm_" + tag, eye, (0, 9, -1), res, 29)
        for ob in ex:
            bpy.data.objects.remove(ob, do_unlink=True)
    if "mouth" in args:
        lit(True)
        M.pose(worm, POSES["Threat"])
        c, r = spot(worm, "Face", (0, 3, 0))
        d = r @ V((0, 1, 0))
        M.shoot(cam, "SandWorm_mouth", c + (d + V((.22, -.02, 0))).normalized() * 27, c, res, 36)
        lit(False)
    if "poses" in args:
        g = grid()
        fs = []
        for i, (k, p) in enumerate(list(POSES.items())[:8]):
            M.pose(worm, p)
            lit(k in ("Eat", "Combo"))
            M.shoot(cam, "_pose%d" % i, (48, 28, -44), (0, 8, -5), (480, 420) if quick else (900, 780), 40)
            fs.append(os.path.join(M.OUT, "_pose%d.png" % i))
        lit(False)
        sheet(fs, 4, "SandWorm_poses")
        for ob in g:
            bpy.data.objects.remove(ob, do_unlink=True)
    if "review" in args:                                # 올리기 전 눈검사: 한 바퀴 여덟 방향 · 입 안 · 등 고리 · 꼬리
        M.pose(worm, POSES["Idle"])
        for i in range(8):
            t = math.radians(i * 45)
            M.shoot(cam, "SandWorm_r%d" % i, (math.sin(t) * 58, 17, -math.cos(t) * 58), (0, 9.5, -1), res, 29)
        M.shoot(cam, "SandWorm_r_top", (3, 62, -30), (0, 7, 0), res, 30)
        for tag, j, off in (("hump", "Hump", (13, 9, -13)), ("tail", "Tail2", (11, 7, 12))):
            c, _ = spot(worm, j)
            M.shoot(cam, "SandWorm_r_" + tag, c + V(off), c, res, 38)
        for pose, on in (("Idle", False), ("Eat", True)):
            M.pose(worm, POSES[pose])
            lit(on)
            c, r = spot(worm, "Face", (0, 3, 0))
            d = r @ V((0, 1, 0))
            M.shoot(cam, "SandWorm_r_mouth_" + pose, c + (d + V((.22, .12, 0))).normalized() * 22, c, res, 36)
        lit(False)
    if "room" in args:
        lit(True)
        room(worm, cam, quick)


main()
