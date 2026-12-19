# -*- coding: utf-8 -*-
"""옥죄임 — 실에 칭칭 감겨 조여든 심장, 실 끝에 매달린 바늘"""
import bpy
import numpy as np
from lib import OPT, ball, fbm3, mat, mesh, seg_dist, spline, sstep, tube, unit
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree


def body(blobs):
    """덩어리들을 한 겹 살로 합친다(복셀 리메시 + 다듬기) → 꼭짓점·면"""
    bpy.ops.object.select_all(action="DESELECT")
    for o in blobs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = blobs[0]
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    r = o.modifiers.new("R", "REMESH")
    r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", 0.022, True
    s = o.modifiers.new("S", "CORRECTIVE_SMOOTH")
    s.factor, s.iterations, s.use_only_smooth = 0.9, 24, True
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    V = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", V)
    F = np.empty(len(me.polygons) * 4, np.int32)
    me.polygons.foreach_get("vertices", F)
    bpy.data.objects.remove(o)
    return V.reshape(-1, 3).astype(np.float64), F.reshape(-1, 4)


def build():
    OPT.update(el=17, az=0, lens=80, sep=11.5, ground=False, fill=0.96, gamma=1.0, sky=0.7, amb=0.5, crease=0.16)
    flesh = mat("Flesh", 0.50, 0.42, axis=unit([0.42, 0.15, 1]))
    vein = mat("Vein", 0.6, 0.5, hd=True, sep=0.8)
    lumen = mat("Lumen", 0.0, 1.0)
    thread = mat("Thread", 0.95, 0.8, hd=True, hatch=False, line=0.85, crease=False)
    steel = mat("Needle", 0.6, 0.25, 0.9, hd=True, sep=0.8, line=0.9)
    blood = mat("Drop", 0.12, 0.2, red=True, sep=0.8, axis=(0, 0, 1))
    tmp = mat("Tmp", 0.5)

    # 심실: 왼쪽 위가 넓고 끝(심첨)이 오른쪽 아래로 처진 덩어리
    ax = spline([(-0.16, 0, 0.95), (-0.06, 0, 0.45), (0.14, -0.02, -0.15), (0.50, -0.05, -0.78), (0.92, -0.06, -1.42)], 40)
    rad = np.interp(np.linspace(0, 1, 40), [0, 0.12, 0.3, 0.5, 0.7, 0.86, 1], [0.62, 1.06, 1.26, 1.15, 0.82, 0.44, 0.08])
    B = [tube("V", ax, rad, tmp, n=64, flat=0.86)]
    B.append(ball("RA", (-1.10, -0.12, 0.72), 0.54, tmp, 32, sq=(0.8, 0.8, 1.15)))          # 우심방
    B.append(ball("LA", (0.95, 0.10, 0.85), 0.42, tmp, 32, sq=(1.05, 0.8, 0.8)))              # 좌심방귀
    tubes = {"Aorta": (spline([(-0.30, 0.05, 0.75), (-0.36, 0.05, 1.35), (-0.18, 0.08, 1.95), (0.34, 0.15, 2.16), (0.84, 0.28, 1.86), (0.98, 0.38, 1.40)], 60), 0.335),
             "Pulm": (spline([(0.02, -0.45, 0.65), (0.14, -0.50, 1.10), (0.40, -0.36, 1.42), (0.86, -0.16, 1.52), (1.34, -0.06, 1.62)], 60), 0.29),
             "SVC": (spline([(-0.98, 0.02, 0.7), (-0.98, 0.05, 1.3), (-0.92, 0.08, 2.02)], 40), 0.235),
             "Br1": (spline([(-0.26, 0.08, 1.9), (-0.40, 0.08, 2.25), (-0.46, 0.08, 2.62)], 30), 0.15),
             "Br2": (spline([(0.14, 0.12, 2.1), (0.12, 0.12, 2.40), (0.16, 0.12, 2.74)], 30), 0.13),
             "Br3": (spline([(0.48, 0.18, 2.1), (0.58, 0.18, 2.36), (0.70, 0.18, 2.62)], 30), 0.13)}
    for nm, (p, r) in tubes.items():
        rr = np.full(len(p), r)
        rr[-4:] *= np.array([1.02, 1.08, 1.12, 1.12])     # 잘린 끝은 살짝 벌어짐
        B.append(tube(nm, p, rr, tmp, n=32))
    V, F = body(B)

    # 실: 손 좌표(화면 앞면 높이·기울기)로 감고, 살에 파묻힌 만큼 살을 조인다
    bvh = BVHTree.FromPolygons([Vector(v) for v in V], F.tolist())
    turns = ((0.92, 0.10), (0.66, 0.34), (0.22, 0.06), (0.02, 0.42), (-0.46, 0.14), (-0.62, 0.50), (-0.98, 0.22))
    wraps = []
    for k, (zc, tl) in enumerate(turns):
        a = np.linspace(0, 2 * np.pi, 220, endpoint=False)
        cx = np.interp(zc, ax[::-1, 2], ax[::-1, 0])
        c = np.array([cx, 0, zc])
        pts = []
        for th in a:
            d = unit([np.cos(th), np.sin(th), tl * np.cos(th) * (1 if k % 2 else -0.6) + 0.06 * np.sin(2 * th + k)])
            hit = bvh.ray_cast(Vector(c + d * 4), Vector(-d))[0]
            pts.append(np.array(hit) if hit else c + d * 0.5)
        pts = np.array(pts)
        for _ in range(5):
            pts = (np.roll(pts, 1, 0) + 2 * pts + np.roll(pts, -1, 0)) / 4
        wraps.append(pts)
    allp = np.vstack(wraps)
    kd = KDTree(len(allp))
    for i, p in enumerate(allp):
        kd.insert(Vector(p), i)
    kd.balance()
    dist = np.array([kd.find(Vector(v))[2] for v in V])
    cen = np.stack([np.interp(V[:, 2], ax[::-1, 2], ax[::-1, 0]), V[:, 1] * 0, V[:, 2]], -1)
    low = 1 - sstep(1.05, 1.5, V[:, 2])
    inward = unit(cen - V)
    V2 = V + inward * ((0.15 * np.exp(-(dist / 0.085) ** 2) - 0.05 * np.exp(-((dist - 0.18) / 0.11) ** 2)) * low)[:, None]
    V2 -= inward * (0.020 * fbm3(V, 3.2, 4))[:, None]
    mesh("Heart", V2, F, flesh)
    for k, p in enumerate(wraps):
        cc = np.stack([np.interp(p[:, 2], ax[::-1, 2], ax[::-1, 0]), p[:, 1] * 0, p[:, 2]], -1)
        tube("Thread%d" % k, p + unit(cc - p) * 0.075, 0.046, thread, closed=True, n=12)

    # 잘린 핏줄 끝의 어두운 구멍
    for nm, (p, r) in tubes.items():
        if nm == "Aorta":
            continue
        t = unit(p[-1] - p[-3])
        tube("L" + nm, np.array([p[-1] - t * 0.02, p[-1] + t * 0.035]), r * 0.80, lumen, n=32)

    # 실 끝: 심장에서 오른쪽 위로 팽팽히 당겨져 바늘귀로
    eye = np.array([2.75, -0.55, 1.05])
    s0 = wraps[1][np.argmax(wraps[1] @ unit([0.8, -0.6, 0]))]
    tube("Pull", spline([s0, (s0 + eye) / 2 + [0, 0, -0.035], eye], 40), 0.042, thread, n=12)
    nd = unit(np.array([0.34, 0.0, -1.0]))
    L = 2.75
    q = np.linspace(0, 1, 80)
    top = eye - nd * 0.20
    r = np.interp(q, [0, 0.02, 0.06, 0.14, 0.2, 0.7, 1], [0.03, 0.07, 0.095, 0.095, 0.075, 0.06, 0.006])
    tube("Needle", top + np.outer(q * L, nd), r, steel, n=24)
    tube("Eye", np.array([eye - nd * 0.10, eye + nd * 0.12]) + [0, -0.085, 0], 0.032, lumen, n=12)
    tail = spline([eye, eye + [0.16, -0.02, 0.02], eye + [0.34, 0, -0.30], eye + [0.22, 0, -0.75], eye + [0.42, 0, -1.05]], 50)
    tube("Tail", tail, np.linspace(0.04, 0.026, 50), thread, n=10)

    # 쥐어짜여 떨어지는 핏방울 하나
    h = np.linspace(0, 1, 40)
    tube("Drop", np.stack([1.02 + 0 * h, -0.05 + 0 * h, -1.70 - 0.42 * h], -1), np.interp(h, [0, 0.3, 0.6, 0.8, 0.93, 1], [0.008, 0.05, 0.115, 0.13, 0.09, 0.02]), blood, n=32)
