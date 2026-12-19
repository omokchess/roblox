# -*- coding: utf-8 -*-
"""옥죄임 — 실에 칭칭 감겨 허리가 잘록해진 자루, 실 끝을 팽팽히 당긴 바늘"""
import numpy as np
from lib import OPT, fbm3, grid_faces, mat, mesh, noise3, spline, sstep, tube, unit
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

A = lambda *v: np.array(v, np.float64)


def build():
    OPT.update(el=17, az=0, lens=80, sep=11.5, ground=False, fill=0.96, gamma=1.0, sky=0.7, amb=0.5, crease=0.14)
    cloth = mat("Sack", 0.66, 0.85, axis=unit([0.30, 0.15, 1]))
    thread = mat("Thread", 0.95, 0.8, hd=True, hatch=False, line=0.85, crease=False)
    steel = mat("Needle", 0.6, 0.25, 0.9, hd=True, sep=0.8, line=0.9)
    lumen = mat("Eye", 0.0, 1.0)
    cord = mat("Cord", 0.34, 0.7, hd=True, red=True, sep=0.75, crease=False)

    # 자루: 불룩한 배, 목에서 주름 잡혀 조이고 주둥이가 꽃처럼 벌어진다
    nv, nu = 620, 900
    a = np.linspace(0, 2 * np.pi, nu, endpoint=False)[None]
    c = spline([(0.02, -1.66, 0), (0.80, -1.62, 0), (1.42, -1.25, 0), (1.62, -0.50, 0), (1.50, 0.30, 0), (1.02, 0.92, 0), (0.46, 1.24, 0),
                (0.31, 1.40, 0), (0.46, 1.60, 0), (0.74, 1.86, 0), (0.92, 2.14, 0)], nv)
    r, z = c[:, :1], c[:, 1:2]
    ring = np.stack([np.cos(a), np.sin(a), 0 * a], -1)
    n = noise3(ring, 1.8, 4)
    pleat = np.abs(np.sin(a * 7 + 2.2 * n)) ** 0.7 - 0.55                               # 목 둘레 주름
    r = r * (1 + 0.30 * pleat * np.interp(z, [0.35, 1.0, 1.4, 1.7, 2.15], [0, 0.45, 0.75, 1.0, 0.75])) + 0.05 * fbm3(np.stack([np.cos(a) + 0 * z, np.sin(a) + 0 * z, z + 0 * a], -1), 1.3, 7)
    top = 0.13 * pleat * sstep(1.7, 2.15, z) + 0.10 * n * sstep(1.6, 2.15, z)
    V = np.stack([r * np.cos(a), r * np.sin(a) * 0.92, z + top], -1).reshape(-1, 3)
    F = grid_faces(nv, nu, True)

    # 실: 손 좌표(높이·기울기)로 감고, 실이 파고든 만큼 자루를 조인다
    bvh = BVHTree.FromPolygons([Vector(v) for v in V], F.tolist())
    wraps = []
    for k, (zc, tl) in enumerate(((0.52, 0.16), (0.20, 0.40), (-0.22, 0.05), (-0.34, 0.24), (-0.46, 0.10), (-0.92, 0.34), (-1.12, 0.12))):
        pts = []
        for th in np.linspace(0, 2 * np.pi, 220, endpoint=False):
            d = unit([np.cos(th), np.sin(th), tl * np.cos(th) * (1 if k % 2 else -0.6) + 0.05 * np.sin(2 * th + k)])
            hit = bvh.ray_cast(Vector(A(0, 0, zc) + d * 4), Vector(-d))[0]
            pts.append(np.array(hit))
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
    low = 1 - sstep(0.85, 1.15, V[:, 2])
    waist = lambda P: 0.34 * np.exp(-((P[:, 2] + 0.34) / 0.30) ** 2)                     # 세 줄이 겹친 허리는 깊이 조인다
    ax = A(1, 1, 0)
    inward = unit(-V * ax)
    th = np.arctan2(V[:, 1], V[:, 0])
    pucker = 0.030 * np.sin(th * 34 + 3 * noise3(V, 2.0, 9)) * np.exp(-(dist / 0.26) ** 2)
    d = (0.20 * np.exp(-(dist / 0.10) ** 2) - 0.07 * np.exp(-((dist - 0.24) / 0.13) ** 2) + waist(V) + pucker) * low
    mesh("Sack", V + inward * d[:, None], F, cloth, solid=0.02)
    for k, p in enumerate(wraps):
        tube("Thread%d" % k, p + unit(-p * ax) * (0.13 + waist(p))[:, None], 0.050, thread, closed=True, n=12)

    # 목을 묶은 붉은 끈
    t = np.linspace(0, 2 * np.pi * 2.6, 240)
    tube("Tie", np.stack([0.40 * np.cos(t), 0.38 * np.sin(t), 1.32 + 0.16 * t / t[-1]], -1), 0.065, cord, n=12)
    for k, q in enumerate(([(-0.10, -0.42, 1.40), (-0.42, -0.62, 1.52), (-0.66, -0.74, 1.24), (-0.50, -0.86, 0.92)], [(0.02, -0.42, 1.40), (0.30, -0.66, 1.46), (0.42, -0.80, 1.12), (0.26, -0.98, 0.74)])):
        tube("End%d" % k, spline(q, 50), np.interp(np.linspace(0, 1, 50), [0, 0.9, 1], [0.052, 0.052, 0.075]), cord, n=10)

    # 실 끝: 오른쪽 위로 팽팽히 당겨져 바늘귀로
    eye = A(2.85, -0.55, 0.95)
    p = wraps[0] + unit(-wraps[0] * ax) * 0.10
    s0 = p[np.argmax(p @ unit([0.8, -0.6, 0]))]
    tube("Pull", spline([s0, (s0 + eye) / 2 + [0, 0, -0.03], eye], 40), 0.044, thread, n=12)
    nd = unit(A(0.30, 0.0, -1.0))
    q = np.linspace(0, 1, 80)
    tube("Needle", eye - nd * 0.20 + np.outer(q * 2.75, nd), np.interp(q, [0, 0.02, 0.06, 0.14, 0.2, 0.7, 1], [0.03, 0.07, 0.095, 0.095, 0.075, 0.06, 0.006]), steel, n=24)
    tube("Eye", np.array([eye - nd * 0.10, eye + nd * 0.12]) + [0, -0.085, 0], 0.032, lumen, n=12)
    tail = spline([eye, eye + [0.16, -0.02, 0.02], eye + [0.34, 0, -0.30], eye + [0.22, 0, -0.75], eye + [0.42, 0, -1.05]], 50)
    tube("Tail", tail, np.linspace(0.04, 0.026, 50), thread, n=10)
