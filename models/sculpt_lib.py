# -*- coding: utf-8 -*-
"""
sculpt_lib.py — 조각상 깎는 도구(2026-12-23). 공·상자를 붙이는 대신 '거리장'에 살을 붙이고(add) 파내서(cut) 한 덩어리 메시로 뽑는다.
블렌더 5.2 안에서만 돈다(numpy + openvdb). 좌표는 블렌더 그대로: z 위, 얼굴은 -y 를 본다, 바닥 z=0. 단위 = 스터드.

  C = Clay((-6,-6,0), (6,6,14), 0.08)          상자와 칸 크기(칸 수 2천만 넘으면 멈춤)
  C.add(ell((0,0,5), (2,1.5,3)), k=.4)          k = 이어지는 살의 부드러움(0 이면 딱 잘림)
  C.add(limb([(x,y,z,r), …]), k=.3)             굵기가 바뀌는 살줄(팔·손가락·근육·옷주름 능선)
  C.cut(limb([...]), k=.1)                      파내기(눈구멍·입술 사이·주름 골)
  C.add(sheet([(x,y,z),…격자], 두께))            옷자락 판
  C.keep(box(...)) / C.warp(fn)                 부러진 면 자르기 / 잔 울퉁불퉁
  ob = C.mesh("이름", tris=9000)                 블렌더 물체로
  python 아님: blender -b -P models/sculpt_lib.py -- <그림.png>  → 스스로 점검(발가락 흉내) 렌더
"""
import math

import bpy
import numpy as np
import openvdb as vdb
from mathutils import Euler, Vector

BIG = 1e3


def _rot(deg):
    return np.array(Euler([math.radians(a) for a in deg], "XYZ").to_matrix(), dtype=np.float32)


# 모양 = (거리 함수(P[N,3]) , 감싸는 상자 lo, hi)
def ell(c, r, rot=(0, 0, 0)):
    c, r, R = np.array(c, np.float32), np.array(r, np.float32), _rot(rot)
    ext = np.sqrt(((R * r) ** 2).sum(1))

    def f(P):
        q = (P - c) @ R
        a = np.sqrt(((q / r) ** 2).sum(-1))
        b = np.sqrt(((q / (r * r)) ** 2).sum(-1))
        return np.where(b > 1e-6, a * (a - 1) / np.maximum(b, 1e-6), -r.min())
    return f, c - ext, c + ext


def limb(pts, flat=None):
    """굵기가 바뀌는 줄. pts = [(x,y,z,r),…]. flat=(nx,ny,nz,배율): 그 방향으로 납작하게(배율 2 = 절반 두께)."""
    A = np.array(pts, np.float32)

    def f(P):
        d = np.full(P.shape[:-1], BIG, np.float32)
        for a, b in zip(A[:-1], A[1:]):
            ab = b[:3] - a[:3]
            L = max(float(ab @ ab), 1e-9)
            t = np.clip(((P - a[:3]) @ ab) / L, 0, 1)
            v = P - (a[:3] + t[..., None] * ab)
            if flat:
                n = np.array(flat[:3], np.float32)
                n /= np.linalg.norm(n)
                h = v @ n
                v = v + ((flat[3] - 1) * h)[..., None] * n
            d = np.minimum(d, np.sqrt((v * v).sum(-1)) - (a[3] + t * (b[3] - a[3])))
        return d
    m = A[:, 3].max()
    return f, A[:, :3].min(0) - m, A[:, :3].max(0) + m


def curve(pts, n=6, **kw):
    """적은 점을 부드럽게 이은 limb(캣멀롬)."""
    p = np.array([pts[0]] + list(pts) + [pts[-1]], float)
    out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return limb([tuple(q) for q in out] + [tuple(p[-2])], **kw)


def box(c, half, rot=(0, 0, 0), r=0.0):
    c, h, R = np.array(c, np.float32), np.array(half, np.float32) - r, _rot(rot)
    ext = np.abs(R) @ (h + r)

    def f(P):
        q = np.abs((P - c) @ R) - h
        return np.sqrt((np.maximum(q, 0) ** 2).sum(-1)) + np.minimum(q.max(-1), 0) - r
    return f, c - ext, c + ext


def sheet(rows, th):
    """옷자락: rows[i][j] = (x,y,z) 격자를 이은 판. 삼각형 대신 촘촘한 공으로 근사 → 격자를 넉넉히 줄 것."""
    G = np.array(rows, np.float32)
    ls = [limb([(*p, th) for p in row]) for row in G] + [limb([(*p, th) for p in row]) for row in G.transpose(1, 0, 2)]

    def f(P):
        d = ls[0][0](P)
        for l in ls[1:]:
            d = np.minimum(d, l[0](P))
        return d
    return f, G.min((0, 1)) - th, G.max((0, 1)) + th


def mirror(shape):
    """x 를 뒤집은 모양(좌우 대칭)."""
    f, lo, hi = shape
    s = np.array([-1, 1, 1], np.float32)
    return (lambda P: f(P * s)), np.array([-hi[0], lo[1], lo[2]]), np.array([-lo[0], hi[1], hi[2]])


class Clay:
    def __init__(self, lo, hi, h):
        self.lo, self.h = np.array(lo, np.float32), h
        self.n = np.ceil((np.array(hi) - np.array(lo)) / h).astype(int) + 1
        assert self.n.prod() < 2e7, "칸이 너무 많다 %s — h 를 키우거나 나눠서 깎을 것" % self.n
        self.d = np.full(self.n, BIG, np.float32)

    def _part(self, shape, pad):
        f, lo, hi = shape
        a = np.clip(np.floor((lo - pad - self.lo) / self.h).astype(int), 0, self.n)
        b = np.clip(np.ceil((hi + pad - self.lo) / self.h).astype(int) + 1, 0, self.n)
        if (b <= a).any():
            return None, None
        ax = [self.lo[i] + np.arange(a[i], b[i], dtype=np.float32) * self.h for i in range(3)]
        P = np.stack(np.meshgrid(*ax, indexing="ij"), -1)
        return tuple(slice(a[i], b[i]) for i in range(3)), f(P).astype(np.float32)

    def add(self, shape, k=0.0, both=False):
        s, v = self._part(shape, k + 4 * self.h)
        if s:
            d = self.d[s]
            self.d[s] = np.minimum(d, v) - (np.maximum(k - np.abs(d - v), 0) ** 2 / (4 * k) if k else 0)
        return self.add(mirror(shape), k) if both else self

    def cut(self, shape, k=0.0, both=False):
        s, v = self._part(shape, k + 4 * self.h)
        if s:
            d, v = self.d[s], -v
            self.d[s] = np.maximum(d, v) + (np.maximum(k - np.abs(d - v), 0) ** 2 / (4 * k) if k else 0)
        return self.cut(mirror(shape), k) if both else self

    def keep(self, shape):
        ax = [self.lo[i] + np.arange(self.n[i], dtype=np.float32) * self.h for i in range(3)]
        for i, x in enumerate(ax[0]):  # 한 장씩(메모리)
            P = np.stack(np.meshgrid([x], ax[1], ax[2], indexing="ij"), -1)
            self.d[i:i + 1] = np.maximum(self.d[i:i + 1], shape[0](P))
        return self

    def join(self, other, k=0.0):
        """같은 상자·칸의 다른 흙덩이를 합친다."""
        d, v = self.d, other.d
        self.d = np.minimum(d, v) - (np.maximum(k - np.abs(d - v), 0) ** 2 / (4 * k) if k else 0)
        return self

    def warp(self, fn):
        """표면을 fn(P) 스터드만큼 부풀린다(+)·깎는다(-). 옷 잔주름·풍화."""
        for i in range(self.n[0]):
            sl = self.d[i]
            m = np.abs(sl) < 8 * self.h
            if m.any():
                yz = np.argwhere(m)
                P = np.concatenate([np.full((len(yz), 1), i), yz], 1) * self.h + self.lo
                sl[m] -= fn(P.astype(np.float32)).astype(np.float32)
        return self

    def mesh(self, name, tris=9000, smooth=True):
        g = vdb.FloatGrid(8 * self.h)
        g.copyFromArray(np.clip(self.d, -8 * self.h, 8 * self.h))
        v, t, q = g.convertToPolygons(isovalue=0.0, adaptivity=0.0)
        assert len(v), "빈 덩어리"
        me = bpy.data.meshes.new(name)
        me.from_pydata((v * self.h + self.lo).tolist(), [], t.tolist() + q.tolist())
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        n = len(t) + 2 * len(q)
        if n > tris:
            m = ob.modifiers.new("d", "DECIMATE")
            m.ratio = tris / n
            m.use_collapse_triangulate = True
            dg = bpy.context.evaluated_depsgraph_get()
            new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
            ob.modifiers.clear()
            ob.data = new
            new.name = name
        for p in ob.data.polygons:
            p.use_smooth = smooth
        return ob


def split(ob, fn):
    """면 가운데·법선으로 재질을 가른다: fn(center, normal) → 재질 이름. {재질: 물체} 를 돌려준다(원래 물체는 지움)."""
    me, by = ob.data, {}
    for p in me.polygons:
        by.setdefault(fn(p.center, p.normal), []).append(p)
    out = {}
    for mat, ps in by.items():
        ids = sorted({i for p in ps for i in p.vertices})
        at = {i: n for n, i in enumerate(ids)}
        m2 = bpy.data.meshes.new("%s_%s" % (ob.name, mat))
        m2.from_pydata([me.vertices[i].co[:] for i in ids], [], [[at[i] for i in p.vertices] for p in ps])
        m2.normals_split_custom_set_from_vertices([me.vertices[i].normal[:] for i in ids])  # 이음매가 안 보이게
        out[mat] = bpy.data.objects.new(m2.name, m2)
        bpy.context.scene.collection.objects.link(out[mat])
    bpy.data.objects.remove(ob)
    return out


def shoot(path, target, dist, yaws=(20,), pitch=8, size=(700, 900), color=(.62, .59, .53), lens=60):
    """흰 돌 렌더: yaws 마다 한 칸, 가로로 이은 PNG 한 장. yaw 0 = 정면(-y 쪽에서 봄)."""
    import os
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.world = sc.world or bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.32, .33, .36, 1)
    mat = bpy.data.materials.get("Stone") or bpy.data.materials.new("Stone")
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*color, 1), .85
    for o in sc.objects:
        if o.type == "MESH" and not o.data.materials:
            o.data.materials.append(mat)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = lens
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 3.2, .1
    for o in (cam, sun):
        sc.collection.objects.link(o)
    sc.camera, T, rows = cam, Vector(target), []
    for y in yaws:
        a, p = math.radians(y), math.radians(pitch)
        d = Vector((math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p)))
        cam.location = T + d * dist
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sun.rotation_euler = Euler((math.radians(48), 0, a + math.radians(-50)))
        sc.render.filepath = path + ".t.png"
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(sc.render.filepath, check_existing=False)
        rows.append(np.array(im.pixels[:], np.float32).reshape(size[1], size[0], 4))
        bpy.data.images.remove(im)
    os.remove(path + ".t.png")
    A = np.concatenate(rows, 1)
    im = bpy.data.images.new("o", A.shape[1], A.shape[0])
    im.pixels, im.filepath_raw, im.file_format = A.ravel(), path, "PNG"
    im.save()
    bpy.data.objects.remove(cam)
    bpy.data.objects.remove(sun)


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


if __name__ == "__main__":
    import sys
    import time
    clear()
    t0 = time.time()
    c = Clay((-3, -4, 0), (3, 4, 4), .05)
    c.add(ell((0, 1, 1.4), (1.3, 2.2, 1.2)))
    for i in range(5):
        x, r = -1.1 + .5 * i, .36 - .04 * i
        c.add(curve([(x * .7, -.4, 1.3, r), (x, -1.6 + .12 * i, 1.0, r), (x, -2.3 + .15 * i, .45, r * .95)]), k=.25)
        c.cut(ell((x, -2.62 + .15 * i, .72), (r * .6, .25, .12), (35, 0, 0)), k=.05)
    ob = c.mesh("test", 6000)
    n = len(ob.data.polygons)
    vol = sum(p.center.dot(p.normal) * p.area for p in ob.data.polygons) / 3
    assert 4000 < n <= 6100 and vol > 5, (n, vol)  # 면 수가 맞고 겉면이 바깥을 본다
    parts = split(ob, lambda c, n: "Dark" if c.z < .5 else "Light")
    assert set(parts) == {"Dark", "Light"}
    shoot(sys.argv[-1], (0, 0, 1.2), 16, (0, 45, 90), 20, (500, 400))
    print("점검 통과", n, round(vol, 1), "%.1fs" % (time.time() - t0))
