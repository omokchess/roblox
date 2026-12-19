# -*- coding: utf-8 -*-
"""
geo_greybox.py — 지열지대 배치표(geo_plan_draw.py)를 회색 상자로 세워 3인칭 눈높이에서 본다. Studio 없이 1단계를 미리 걷는 것.

돌리기: blender -b -P tools/geo_greybox.py -- [안개 짙기=0.42] [번호,번호…]   → tools/geo_shots/NN_이름.png
사람(키 5)은 길 위 자리에 서고, 카메라는 그 뒤 13·위 8 (로블록스 기본 시야각 70).
안개는 tools/arena/preview.py 와 같은 식이라 실제 게임과 조금 다를 수 있다 — 짙기끼리 견줄 때만 믿는다.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo_plan_draw as G  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DENSITY = float(ARGS[0]) if ARGS else 0.42
ONLY = {int(v) for v in ARGS[1].split(",")} if len(ARGS) > 1 else None
OUT = os.environ.get("GEO_OUT") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "geo_shots")
G.CELL = 5

# (이름, 선 자리 x z, 바라보는 곳 x z 높이)
VIEWS = [
    ("나루_도착", -640, -2105, -1320, -2870, 150), ("나루에서_협곡", -640, -2290, -640, -2600, 40),
    ("협곡_안", -790, -2470, -790, -2700, 60), ("남문_앞", -640, -2640, -640, -2900, 66),
    ("화덕광장", -700, -2880, -1050, -2990, 80), ("호숫가_난간", -1065, -2990, -1560, -3330, 90),
    ("큰계단_개선문", -860, -2985, -860, -3345, 96), ("포룸_신전", -860, -3150, -860, -3345, 96),
    ("황제의다리", -1320, -3080, -1632, -3420, 110), ("벌판_다리", -1150, -2440, -1400, -2330, 34),
    ("벌판_북쪽", -1500, -2460, -1050, -2900, 90), ("온천", -1700, -2460, -1900, -2640, 80),
    ("증기협곡_서문", -2060, -2880, -1600, -2960, 60), ("가마_오름길", -2025, -3300, -1950, -3660, 170),
    ("가마_전망턱", -1665, -3500, -1150, -2750, 40), ("채석장", -1200, -3470, -1000, -3660, 110),
]
COLORS = {0: (52, 70, 78), 1: (98, 91, 86), 2: (70, 65, 63), 3: (255, 104, 26), 4: (128, 88, 72), 5: (176, 160, 138)}
FOGCOLOR = (202, 132, 96)


def lin(c):
    return tuple((v / 255) ** 2.2 for v in c)


def field():
    """G.raster + 길(끊긴 자리 없이 이어진 높이)"""
    h, k = G.raster()
    xs, zs = np.arange(G.X0 + G.CELL / 2, G.X1, G.CELL), np.arange(G.Z0 + G.CELL / 2, G.Z1, G.CELL)
    # raster 는 CELL 10 일 때 X0+5 에서 시작한다 → 5 간격이면 반 칸 어긋나므로 같은 자리로 맞춘다
    xs, zs = np.arange(G.X0 + 5, G.X1, G.CELL), np.arange(G.Z0 + 5, G.Z1, G.CELL)
    gx, gz = np.meshgrid(xs, zs)
    for _, w, pts in G.PATHS:
        best = np.full(gx.shape, 1e9)
        top = np.zeros(gx.shape)
        for (ax, az, ah), (bx, bz, bh) in zip(pts, pts[1:]):
            dx, dz = bx - ax, bz - az
            t = np.clip(((gx - ax) * dx + (gz - az) * dz) / (dx * dx + dz * dz), 0, 1)
            d = np.hypot(gx - ax - dx * t, gz - az - dz * t)
            near = d < best
            best[near], top[near] = d[near], (ah + (bh - ah) * t)[near]
        m = best <= w / 2 + 0.1
        h[m], k[m] = top[m], 5
    return xs, zs, h, k


def material(name, rgb, glow=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    if glow:
        body = nt.nodes.new("ShaderNodeEmission")
        body.inputs[1].default_value = glow
    else:
        body = nt.nodes.new("ShaderNodeBsdfDiffuse")
    body.inputs[0].default_value = (*lin(rgb), 1)
    haze = nt.nodes.new("ShaderNodeEmission")
    haze.inputs[0].default_value = (*lin(FOGCOLOR), 1)
    cam = nt.nodes.new("ShaderNodeCameraData")
    keep = nt.nodes.new("ShaderNodeMath")
    keep.operation = "POWER"
    keep.inputs[0].default_value = math.exp(-(DENSITY ** 1.3) * 0.0065)
    nt.links.new(cam.outputs["View Distance"], keep.inputs[1])
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(keep.outputs[0], mix.inputs[0])
    nt.links.new(haze.outputs[0], mix.inputs[1])
    nt.links.new(body.outputs[0], mix.inputs[2])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(mix.outputs[0], out.inputs[0])
    return m


def columns(xs, zs, h, k, mats):
    """칸마다 윗면 + 이웃이 낮은 쪽 옆면"""
    v, f, mi = [], [], []
    c = G.CELL / 2
    rows, cols = h.shape

    def quad(pts, kind):
        n = len(v)
        v.extend((x, -z, y) for x, y, z in pts)
        f.append((n, n + 1, n + 2, n + 3))
        mi.append(kind)
    for r in range(rows):
        for q in range(cols):
            x, z, y, kind = xs[q], zs[r], h[r, q], int(k[r, q])
            if kind == 0:
                continue
            quad([(x - c, y, z + c), (x + c, y, z + c), (x + c, y, z - c), (x - c, y, z - c)], kind)
            for dr, dq, a, b in ((1, 0, (-c, c), (c, c)), (-1, 0, (c, -c), (-c, -c)), (0, 1, (c, c), (c, -c)), (0, -1, (-c, -c), (-c, c))):
                i, j = r + dr, q + dq
                low = h[i, j] if 0 <= i < rows and 0 <= j < cols else G.SEA
                if low < y - 0.01:
                    side = kind if kind == 4 else 3 if kind == 3 else 2
                    quad([(x + a[0], low, z + a[1]), (x + b[0], low, z + b[1]), (x + b[0], y, z + b[1]), (x + a[0], y, z + a[1])], side)
    me = bpy.data.meshes.new("섬")
    me.from_pydata(v, [], f)
    for i in range(6):
        me.materials.append(mats[i])
    me.polygons.foreach_set("material_index", mi)
    bpy.context.collection.objects.link(bpy.data.objects.new("섬", me))


def box(x, y, z, w, t, d, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, -z, y))
    o = bpy.context.object
    o.scale = (w, d, t)
    o.data.materials.append(mat)
    return o


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    mats = {i: material(str(i), c, 1.6 if i == 3 else 0) for i, c in COLORS.items()}
    xs, zs, h, k = field()
    columns(xs, zs, h, k, mats)
    box(-1260, G.SEA - 1, -2880, 9000, 2, 9000, mats[0])
    for n, x, z, w, d, y, t, _ in G.BUILD:                       # 지나가는 문: 기둥 둘 + 윗보
        if n in G.GATES_THROUGH:
            wide = w > d
            for s in (-1, 1):
                off = (max(w, d) / 2 - 7) * s
                box(x + (off if wide else 0), y + t / 2, z + (0 if wide else off), 14 if wide else w, t, d if wide else 14, mats[4])
            box(x, y + t * 0.85, z, w, t * 0.3, d, mats[4])
    for n, x, z, top, low in G.FALLS:                            # 떨어지는 용암
        box(x, (top + low) / 2, z, 24, top - low, 70 if n == "용암 폭포" else 24, mats[3])
    box(-1320, 187, -2870, 14, 226, 14, mats[3])                 # 섬 불기둥(74 → 300)
    man = [box(0, 0, 0, *s, material("사람", c)) for s, c in (((4, 2, 1), (40, 70, 130)), ((2, 2, 1), (60, 60, 60)), ((1.2, 1.2, 1.2), (236, 190, 150)))]

    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = 960, 540
    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (*lin(FOGCOLOR), 1)
    bg.inputs[1].default_value = 0.9
    sun = bpy.data.objects.new("해", bpy.data.lights.new("해", "SUN"))
    sun.data.energy, sun.data.color, sun.data.angle = 2.4, lin((255, 224, 200)), 0.03
    sun.rotation_euler = (math.radians(48), 0, math.radians(35))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("눈", bpy.data.cameras.new("눈"))
    cam.data.sensor_fit, cam.data.angle = "VERTICAL", math.radians(70)
    cam.data.clip_end = 12000
    sc.collection.objects.link(cam)
    sc.camera = cam
    os.makedirs(OUT, exist_ok=True)
    for i, (name, x, z, tx, tz, ty) in enumerate(VIEWS, 1):
        if ONLY and i not in ONLY:
            continue
        g = float(G.at(h, x - 2.5, z - 2.5))
        d = math.hypot(tx - x, tz - z)
        ux, uz = (tx - x) / d, (tz - z) / d
        for o, up in zip(man, (3, 1, 4.6)):
            o.location = (x, -z, g + up)
            o.rotation_euler = (0, 0, math.atan2(-uz, ux) - math.pi / 2)
        eye = Vector((x - ux * 13, -(z - uz * 13), g + 8))
        cam.location = eye
        # 위아래 눈길은 ±12° 안(사람이 걸을 때처럼)
        pitch = max(-0.21, min(0.21, math.atan2(ty - eye.z, d)))
        cam.rotation_euler = Vector((ux * math.cos(pitch), -uz * math.cos(pitch), math.sin(pitch))).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(OUT, "%02d_%s.png" % (i, name))
        bpy.ops.render.render(write_still=True)


main()
