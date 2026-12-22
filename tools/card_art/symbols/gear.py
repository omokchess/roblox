# -*- coding: utf-8 -*-
"""
symbols/gear.py — 결투사·음악가·펄서·청의 검사 정물이 같이 쓰는 것. (2026-12-18)
게임 무기 그대로 가져오기(models/weapons/WeaponsHQ.glb), 빈 장갑, 사슬, 찍은 뒤 화면에 긋는 빛살·밤하늘 빗금.
무기 자리: z = 손잡이→날 끝, x = 날밑이 뻗는 쪽(레이피어), 바이올린 앞면은 +y.
"""
import os
import sys

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from carve import box, chain, sdf, smin
from lib import RH, RW, MATS, fbm3, lathe, mat, mesh, noise3, render, rot, seg_dist, spline, sstep, tube, unit
from mathutils import Vector
from mathutils.bvhtree import BVHTree

GLB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "models", "weapons", "WeaponsHQ.glb")
PARTS = {}


def A(*v):
    return np.array(v, np.float64)


def compact(V, F):
    """면이 쓰는 점만 남긴다(안 보이는 점이 화면 맞추기를 흔들지 않게)"""
    u, i = np.unique(F, return_inverse=True)
    return V[u], i.reshape(F.shape).astype(np.int32)


def weapon(prefix, mats, R=None, at=(0, 0, 0), warp=None, keep=None, name=""):
    """게임 무기 조각(예 "Rapier_Main")을 재질 묶음별로 놓는다. mats = {묶음: 재질}(없는 묶음은 뺀다),
    warp(V, 묶음)->V 는 무기 자리에서 늘이고 줄이기, keep(V, 묶음)->참 인 점만 남긴다"""
    if not PARTS:
        old = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=GLB)
        for o in set(bpy.data.objects) - old:
            if o.type == "MESH":
                me = o.data
                me.calc_loop_triangles()
                V = np.empty(len(me.vertices) * 3, np.float32)
                me.vertices.foreach_get("co", V)
                F = np.empty(len(me.loop_triangles) * 3, np.int32)
                me.loop_triangles.foreach_get("vertices", F)
                M = np.array(o.matrix_world)
                PARTS[o.name] = (V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], F.reshape(-1, 3))
            bpy.data.objects.remove(o)
    R = np.eye(3) if R is None else np.asarray(R)
    out = []
    for key, m in mats.items():
        V, F = PARTS[prefix + "_" + key]
        if keep is not None:
            ok = keep(V, key)
            V, F = compact(V, F[ok[F].all(1)])
        if warp is not None:
            V = warp(V.copy(), key)
        out.append(mesh(name + key, V @ R.T + np.asarray(at), F, m))
    return out


# ── 게임 비율 그대로(1:1) ─────────────────────────
# 2026-12-22 사용자: "무기의 비율을 생각해서 다시 그려줘" — 여기부터는 늘이고 줄이는 warp 를 받지 않는다(k 는 통째 배율).


def aim(z, y):
    """무기 z(손잡이 → 끝)를 z 로, 무기 y(날·부리·앞판 쪽)를 y 쪽으로"""
    z = unit(z)
    y = unit(np.asarray(y, np.float64) - z * (np.asarray(y, np.float64) @ z))
    return np.stack([np.cross(y, z), y, z], 1)


def whole(prefix, mats, R, at=(0, 0, 0), k=1.0, keep=None, name=""):
    """게임 무기를 비율 그대로 놓는다"""
    return weapon(prefix, mats, R, at=at, warp=lambda V, _: V * k, keep=keep, name=name)


def true_rapier(R, at=(0, 0, 0), tag="", grip_red=True):
    """레이피어 1:1. z -0.69(자루 끝) → 4.62(날 끝), 날 폭 0.10, 날밑은 x"""
    ax = np.asarray(R)[:, 2]
    steel = mat("Steel" + tag, 0.95, 0.3, 0.5, axis=ax, sep=0.8, line=0.72, crease=False)
    blued = mat("Blued" + tag, 0.16, 0.3, 0.8, axis=ax, sep=0.75, line=0.8)
    gold = mat("Gold" + tag, 0.72, 0.28, 0.75, axis=ax, sep=0.7, line=0.75)
    grip = mat("Grip" + tag, 0.36, 0.6, axis=ax, sep=0.7, red=grip_red, line=0.8)
    wire = mat("Wire" + tag, 0.9, 0.3, 0.6, axis=ax, sep=0.7, line=0.5)
    return whole("Rapier_Main", dict(RapierSteel=steel, RapierBlued=blued, RapierGold=gold, RapierGrip=grip, RapierWire=wire, RapierRuby=gold), R, at, name="Rp" + tag)


def basis(z, x):
    """국소 z 는 z 로, 국소 x 는 x 쪽으로(직교로 다듬음)"""
    z = unit(z)
    x = unit(np.asarray(x, np.float64) - z * (np.asarray(x, np.float64) @ z))
    return np.stack([x, np.cross(z, x), z], 1)


def verts(ob):
    V = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", V)
    return V.reshape(-1, 3).astype(np.float64)


def bend(ob, fn):
    """다 빚은 메시의 점을 옮긴다"""
    ob.data.vertices.foreach_set("co", fn(verts(ob)).astype(np.float32).ravel())
    ob.data.update()
    return ob


def caster(ob):
    """ob 겉에 줄 얹기: f(점들, 방향) → 맞은 자리(방향 반대로 up 만큼 띄움)"""
    V = verts(ob)
    F = [tuple(p.vertices) for p in ob.data.polygons]
    t = BVHTree.FromPolygons([Vector(v) for v in V], F)

    def f(pts, d, up=0.0):
        d = unit(d)
        out = []
        for p in np.atleast_2d(pts):
            h = t.ray_cast(Vector(p - d * 5), Vector(d))[0]
            if h is not None:
                out.append(np.array(h) - d * up)
        return np.array(out)
    return f


def black(name="Black", line=0.25):
    """새까만 먹(음표·구멍·솔기)"""
    m = mat(name, 0.0, 1.0, crease=False, line=line)
    m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0
    return m


def stitches(name, path, m, r=0.010, on=0.055, off=0.04, taper=0.5):
    """줄을 따라 땀(짧은 선) 놓기"""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    n = int(s[-1] / (on + off))
    for i in range(n):
        q = [[np.interp(i * (on + off) + on * u, s, path[:, k]) for k in range(3)] for u in (0, 0.5, 1)]
        tube("%s%d" % (name, i), np.array(q), [r * taper, r, r * taper], m, n=6)


def links(name, path, m, L=0.24, W=0.16, r=0.028):
    """사슬: 길을 따라 고리를 한 칸씩 직각으로 돌려 건다"""
    path = np.asarray(path, np.float64)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    pitch = L - 2.6 * r
    n = int(s[-1] / pitch)
    a = np.linspace(0, 2 * np.pi, 28, endpoint=False)
    ref = A(0.0, -1.0, 0.0)
    for i in range(n + 1):
        p, q0, q1 = ([np.interp(i * pitch + e, s, path[:, k]) for k in range(3)] for e in (0, -0.06, 0.06))
        t = unit(A(*q1) - A(*q0))
        b = ref - t * (ref @ t)
        ref = unit(b) if np.linalg.norm(b) > 1e-3 else ref
        u = ref if i % 2 else np.cross(t, ref)
        hw, hl = W / 2 - r, L / 2 - r
        c, d = np.cos(a), np.sin(a)
        ring = A(*p) + (hw * np.sign(c) * np.abs(c) ** 0.8)[:, None] * u + ((hl - hw) * np.sign(d) * (np.abs(d) > 1e-9) + hw * d)[:, None] * t
        tube("%s%d" % (name, i), ring, r, m, closed=True, n=10)


# ── 빈 장갑 ───────────────────────────────────────
# 국소: z 손가락 쪽, x 엄지 쪽, y+ 손등 / y- 손바닥. 손목 z -0.5, 소매 끝 z -1.2

HANG = [[(0.33, 0.00, 0.36), (0.40, 0.03, 0.78), (0.41, -0.08, 1.24)], [(0.11, 0.00, 0.40), (0.13, 0.04, 0.88), (0.11, -0.04, 1.38)],
        [(-0.11, 0.00, 0.40), (-0.13, 0.02, 0.85), (-0.14, -0.10, 1.28)], [(-0.31, 0.00, 0.32), (-0.37, 0.00, 0.66), (-0.38, -0.12, 1.02)]]
THUMB = [(0.24, -0.02, -0.22), (0.56, -0.06, 0.04), (0.72, -0.12, 0.34), (0.74, -0.16, 0.58)]


def glove(m, fingers=HANG, thumb=THUMB, seed=0, cut=None, cuff=(0.34, 0.54), m2=None, pick=None, deep=1.0):
    """빈 장갑 한 짝(국소 자리 그대로). cut(P)->거리 는 뚫을 구멍(안쪽 음수)"""
    R = [0.118, 0.122, 0.118, 0.102]

    def f(P):
        x, y, z = P.T
        q = P * A(1, 1.18, 1)
        w = np.interp(z, [-0.5, -0.1, 0.3, 0.5], [0.74, 0.96, 1.0, 0.98])
        d = box(np.stack([x / w, y * 1.05, z], -1), (0.435, 0.125, 0.47), 0.115) * 0.9
        fs = None
        for k, p in enumerate(fingers):
            p = spline(p, 9)
            dent = 1 + 0.10 * noise3(p * 4.0, 1, seed + k)                     # 속이 비어 울룩불룩
            g = chain(q, p, R[k] * dent * np.linspace(1.0, 0.86, 9))
            fs = g if fs is None else np.minimum(fs, g)
        d = smin(d, fs, 0.05)
        t = spline(thumb, 9)
        d = smin(d, chain(q, t, np.array([0.17, 0.168, 0.155, 0.142, 0.135, 0.13, 0.125, 0.118, 0.108])), 0.09)
        # 소매: 손목에서 나팔처럼 벌어지는 속 빈 통, 끝에 접은 단
        hem = 0.030 * (1 - sstep(-1.10, -1.07, z))
        wx = np.interp(z, [-1.2, -0.85, -0.55, -0.4], [cuff[1], (cuff[0] + cuff[1]) / 2, cuff[0], cuff[0]]) + hem
        wy = np.interp(z, [-1.2, -0.85, -0.55, -0.4], [cuff[1] * 0.52, 0.22, 0.135, 0.125]) + hem
        e = (np.hypot(x / wx, y / wy) - 1) * wy
        d = smin(d, np.maximum(np.maximum(e, z + 0.40), -(z + 1.2)), 0.06)
        d = np.maximum(d, -np.maximum(e + 0.045 + hem, z + 0.66))
        if cut:
            d = np.maximum(d, -cut(P))
        return d

    def disp(V):
        x, y, z = V.T
        out = 0.012 * fbm3(V * A(1, 1, 2.0), 2.2, seed + 2, 3)
        # 손가락 마디 주름(가로로 접힌 골, 마디마다 두세 줄)
        for k, p in enumerate(list(fingers) + [thumb]):
            p = spline(p, 40)
            dd, s = seg_dist(V, p)
            near = 1 - sstep(0.14, 0.20, dd)
            for s0 in ((0.40, 0.47, 0.70, 0.765) if k < 4 else (0.55, 0.63)):
                s1 = s0 + 0.02 * noise3(V * 5, 1, seed + k) + 0.004 * k
                out += deep * 0.017 * np.exp(-((s - s1) / 0.013) ** 2) * near
        # 손목이 주저앉아 생긴 비스듬한 접힘, 엄지 뿌리에서 손바닥으로 뻗은 주름
        n = noise3(V * A(2.2, 1, 1), 1.0, seed + 9)
        for z0, sl, am in ((-0.44, 0.20, 0.034), (-0.53, -0.14, 0.036), (-0.62, 0.10, 0.030), (-0.34, -0.25, 0.018)):
            out += deep * am * np.exp(-((z - z0 - sl * x - 0.05 * n) / 0.024) ** 2) * (0.6 + 0.4 * n)
        for a, b, am in (((0.30, -0.18), (0.02, 0.10), 0.020), ((0.34, -0.02), (0.08, 0.24), 0.016), ((-0.40, 0.10), (-0.12, 0.02), 0.014)):
            dd, s = seg_dist(np.stack([x, z], -1), [a, b])
            out += deep * am * np.exp(-(dd / 0.018) ** 2) * np.sin(np.pi * np.clip(s, 0.02, 0.98))
        return out

    return sdf("Glove", f, A(-0.75, -0.42, -1.26), A(0.98, 0.42, 1.55), 0.0105, m, disp=disp, m2=m2, pick=pick)


def put(R, at):
    """국소 점 → 장면"""
    return lambda V: np.asarray(V, np.float64) @ np.asarray(R).T + np.asarray(at)


# ── 찍은 뒤 화면에 긋는 선 ────────────────────────


def shot():
    return render(sys.argv[-1])


def px(p):
    """장면 점 → 그림 픽셀(render 한 뒤에)"""
    sc = bpy.context.scene
    q = np.array([world_to_camera_view(sc, sc.camera, Vector(v)) for v in np.atleast_2d(p)])
    return np.stack([q[:, 0] * RW, (1 - q[:, 1]) * RH], -1)


def stroke(M, pts, w):
    """펜 획 하나(점마다 굵기 w, 픽셀)를 먹판 M 에 긋는다"""
    pts = np.asarray(pts, np.float64)
    w = np.interp(np.linspace(0, 1, 50), np.linspace(0, 1, len(np.atleast_1d(w))), np.atleast_1d(w))
    g = w.max() + 2
    x0, y0 = np.maximum(np.floor(pts.min(0) - g), 0).astype(int)
    x1, y1 = np.minimum(np.ceil(pts.max(0) + g), (RW, RH)).astype(int)
    if x1 <= x0 or y1 <= y0:
        return
    Y, X = np.mgrid[y0:y1, x0:x1]
    d, t = seg_dist(np.stack([X, Y], -1) + 0.5, pts)
    M[y0:y1, x0:x1] = np.maximum(M[y0:y1, x0:x1], d < np.interp(t, np.linspace(0, 1, 50), w) / 2)


def rays(M, c, spec, r0, w=5.0, ry=1.0):
    """한 점에서 번지는 빛살. spec = [(각도, 안쪽 반지름, 바깥 반지름)] (각도 0 = 오른쪽, 반시계, 픽셀)"""
    for a, i, o in spec:
        d = A(np.cos(np.radians(a)), -np.sin(np.radians(a)) * ry)
        stroke(M, np.array([c + d * (r0 + i + (o - i) * u) for u in (0, 0.5, 1)]), [w * 0.5, w, w * 0.12])


def sky(cov, sep=13.0, seed=0, warp=5.0):
    """밤하늘 가로 빗금: cov[RH, RW] 어둡기(0~1) → 먹판. 줄은 손으로 그은 듯 조금 물결친다"""
    y, x = np.mgrid[0:RH, 0:RW].astype(np.float64)
    q = np.stack([x[::8, ::8] / 210, y[::8, ::8] / 60, 0 * x[::8, ::8]], -1)
    n = np.kron(noise3(q, 1, seed), np.ones((8, 8)))[:RH, :RW]
    n = sum(np.roll(np.roll(n, i, 0), j, 1) for i in (-4, 0, 4) for j in (-4, 0, 4)) / 9
    k = np.floor((y + warp * n) / sep)
    u = (y + warp * n) / sep - k - 0.5
    jit = noise3(np.stack([x / 55, k * 7.3, 0 * x], -1), 1, seed + 3)              # 줄마다 다른 굵기와 끊김
    c = cov * (1 + 0.28 * jit)
    return (np.abs(u) * 2 < np.where(c > 0.07, c, 0)).astype(float)


def ragged(seed=0, c=(0.5, 0.5), r=(0.47, 0.46), p=2.6):
    """둥그스름한 하늘 바탕: 가운데 1, 둘레는 줄마다 들쭉날쭉 끝나며 0 (자리·반지름은 칸 몫)"""
    y, x = np.mgrid[0:RH, 0:RW].astype(np.float64)
    q = np.stack([x / 320, np.floor(y / 13) * 5.7, 0 * x], -1)
    e = (np.abs(x / RW - c[0]) / r[0]) ** p + (np.abs(y / RH - c[1]) / r[1]) ** p
    return 1 - sstep(0.62, 1.0, e + 0.16 * noise3(q, 1, seed))


def back(f):
    """획을 그어도 되는 바탕(정물이 없는 자리, 땅은 포함)"""
    return (f["ob"] == 0) | (f["ob"] == 30000)
