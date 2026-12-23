# -*- coding: utf-8 -*-
"""살점 값 — 곧 깨뜨릴 돼지 저금통과 나무망치. 제 것을 깨어 값을 치른다"""
from workshop import *


def build():
    look(el=11, az=-36, side=0.72, fill=0.94)
    pg = mat("Pig", 0.90, 0.25, 0.05, axis=(1, 0.1, 0.1), sep=1.05, crease=False)
    dk, br = black("Dk"), brass("Br", 0.8)
    hd, hn = wood("Hd", 0.36, axis=(1, 0.2, 0.2)), wood("Hn", 0.66, hd=True)

    def f(P):
        S = P.copy()
        S[:, 1] = np.abs(S[:, 1])
        d = ell(P, (0, 0, 0.98), (1.02, 0.76, 0.74))
        d = smin(d, ell(P, (-0.82, 0, 1.12), (0.46, 0.50, 0.48)), 0.12)
        d = smin(d, cap(P, (-1.10, 0, 1.06), (-1.36, 0, 1.04), 0.27, 0.27), 0.05)
        d = np.maximum(d, -1.52 - P[:, 0])          # 주둥이
        for x in (-0.52, 0.56):
            d = smin(d, cap(S, (x, 0.36, 0.55), (x * 1.04, 0.40, 0.12), 0.20, 0.17), 0.06)
        ear = ell(S @ rot((0, 1, 0), 0), (-0.80, 0.34, 1.62), (0.13, 0.17, 0.26))
        d = smin(d, ear, 0.05)
        d = np.maximum(d, 0.03 - P[:, 2])
        slot = box(P, A(0.27, 0.045, 0.2), 0.01, at=(0.10, 0, 1.70))
        return np.maximum(d, -slot)
    b = sdf("Pig", f, A(-1.75, -0.95, 0), A(1.2, 0.95, 1.95), 0.0185, pg)
    board("Sl", (0.52, 0.08, 0.03), dk, at=(0.10, 0, 1.63), grain=0, r=0)
    for s in (-1, 1):
        ball("Ns%d" % s, (-1.525, s * 0.090, 1.05), 0.055, dk, 12, sq=(0.4, 0.8, 1.2))
    hit = caster(b)
    v = unit(A(0.35, 1, 0))
    q = hit(np.array([(-0.90, -0.6, 1.30)]), v, 0.0)
    if len(q):
        ball("Ey", q[0], 0.060, dk, 14)
    tube("Tl", spline([(0.98, 0.0, 1.12), (1.15, -0.04, 1.22), (1.28, -0.16, 1.14), (1.18, -0.22, 1.02), (1.10, -0.10, 1.10), (1.26, 0.0, 1.26), (1.42, -0.06, 1.24)], 50), np.linspace(0.055, 0.028, 50), pg, n=10)
    # 목의 붉은 띠
    n = unit(A(-1, 0, 0.0))
    a = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    Y, Z = A(0, 1, 0), unit(np.cross(n, A(0, 1, 0)))
    ring = hit2(b, A(-0.20, 0, 1.0), n, Y, Z, a)
    if ring is not None:
        tube("Rb", ring, 0.052, red(), closed=True, n=10)
    # 동전과 망치
    for i, (p, ax, g) in enumerate(((A(0.10, 0.0, 1.98), (0, 0, 1), 0), (A(-1.05, -0.98, 0.045), (1, 0, 0), 0), (A(-0.62, -1.18, 0.05), (1, 0, 0), 0))):
        R = STAND if i == 0 else rot((1, 0, 0), 3)
        lathe("Cn%d" % i, [(0.001, 0.035), (0.17, 0.035), (0.18, 0.05), (0.225, 0.05), (0.235, 0.0), (0.225, -0.05), (0.001, -0.05)], br, n=50, at=p, R=R)
        flat_star("Cs%d" % i, p + R @ A(0, 0, 0.045), 0.12, dk, R, half=0.008)
    mallet("Mt", A(1.75, -1.25, 0.20), A(-1.0, 0.22, 0.14), A(0.22, 1, 0.0), hd, hn, k=0.92, L=1.35, r=0.27, w=0.82)


def hit2(ob, c, n, Y, Z, a):
    """축 c·n 둘레로 몸 겉을 한 바퀴 도는 줄"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from gear import verts
    t = BVHTree.FromPolygons([Vector(v) for v in verts(ob)], [tuple(p.vertices) for p in ob.data.polygons])
    P = []
    for g in a:
        d = np.cos(g) * Y + np.sin(g) * Z
        h = t.ray_cast(Vector(c), Vector(d))[0]
        if h is None:
            return None
        P.append(np.array(h) + d * 0.01)
    return np.array(P)
