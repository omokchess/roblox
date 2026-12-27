# -*- coding: utf-8 -*-
"""geo_rooms.py — 지열지대 가게·집 안을 1인칭 눈높이(바닥 +4.6)로 그린다. FBX·geo_build 를 거치지 않고 가구 스크립트에서 바로 지어 빨리 본다. (2026-12-23)
  blender -b -P tools/geo_rooms.py -- [방 …] [반]          방마다 두 방향 → ROOM_OUT/방_1.png …  (방 이름 = CAMS)
  blender -b -P tools/geo_rooms.py -- 가구 이름 …           가구 하나씩 가까이(거리 배율 1)
카메라 = 로블록스 집 안 자리 (x, z) → 바라볼 (x, z, 바닥에서 높이). 블렌더 건물(빵집·하숙집·가게 줄)은 x 가 뒤집힌다(로블록스 x = -블렌더 x)"""
import json
import math
import os
import re
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "arena"), os.path.join(HERE, "..", "models")]
import build_kalodor as K  # noqa: E402
import canyon_build  # noqa: E402,F401  사막 색을 먼저 올린다
import canyon_town as D  # noqa: E402
import geo_build as GB  # noqa: E402
import geo_props as O  # noqa: E402
import geo_shops as S  # noqa: E402
import kalodor_furn as F  # noqa: E402
import preview as V  # noqa: E402
import roman_lib as R  # noqa: E402

OUT = os.environ.get("ROOM_OUT") or os.path.join(HERE, "geo_shots")
MOOD = [0, (120, 90, 70), (118, 100, 90), 2.7, (255, 238, 224), .02, .16, 1.2]
CAMS = {   # 방: (짓는 함수, 바닥, [((x, z), (x, z, 높이)) …])
    "대장간": (S.smithy, 1.1, [((-13, -14.5), (0, 12, 3)), ((7.5, .2), (-14, 9, 2.6)), ((-5, -9), (14, 4, 2.6))]),
    "여관": (S.inn, 1.1, [((0, -15), (0, 14, 3.6)), ((-4, 11), (8, -14, 3)), ((4, -4), (-12, 14, 2.8))]),
    "약방": (S.herb, 1.1, [((4, -13), (-6, 12, 3.6)), ((-10, 10.4), (12, -2, 2)), ((-1, -1), (8, 14, 2.4))]),
    "잡화점": (S.store, 1.1, [((-8, -13), (6, 12, 3.4)), ((3, 10), (-12, -4, 2.2)), ((0, -3), (14, -6, 2.4))]),
    "금고": (S.bank, 1.1, [((0, -15), (0, 10, 4)), ((13.6, -3.4), (-10, -12, 2.6)), ((15, 6), (-10, 9, 3))]),
    "쉼터": (S.shelter, 1.1, [((0, -13), (0, 14, 3.4)), ((-13, 5.6), (14, -4, 2.4)), ((-3, -8), (-16, -4, 2.6))]),
    "나루집": (O.house, 1.25, [((0, -13), (2, 14, 3.6)), ((14, 2), (24, -12, 2.2)), ((-9, 5), (-20, -6, 2.6))]),
    "빵집": (K.insula_a, .4, [((-6.5, -11), (8, 10, 3.2)), ((9, 4), (-10, -9, 3))]),
    "하숙집": (K.insula_b, .4, [((5, -18.5), (-7, -2, 3)), ((0, 3), (0, 20, 2.6))]),
    "그릇": (K.taberna_row, .4, [((17.2, .8), (13, 13, 3.6))]), "옷감": (K.taberna_row, .4, [((2.9, .8), (7, 13, 3.6))]),
    "무구": (K.taberna_row, .4, [((-2.8, .8), (-7, 13, 3.6))]), "먹거리": (K.taberna_row, .4, [((-17.2, .8), (-13, 13, 3.6))]),
    "사막 여관": (D.inn, 1.1, [((0, -16), (2, 14, 4)), ((18, 4), (-14, -12, 2)), ((-4, 12), (14, -10, 2.4))]),
    "사막 대장간": (D.smithy, 1.1, [((12, -15), (-8, 12, 4)), ((-4, 12), (10, -14, 3)), ((4, -4), (20, 8, 3))]),
    "사막 약방": (D.herb, 1.1, [((-5, -13), (4, 13, 4)), ((12, -2), (-14, -12, 2.4)), ((-12, 10), (12, -8, 3))]),
    "사막 잡화점": (D.store, 1.1, [((8, -13), (-8, 12, 4)), ((-3, 11), (12, -10, 2.4)), ((0, -4), (-15, -4, 3))]),
    "사막 금고": (D.bank, 1.1, [((0, -15), (0, 12, 5)), ((12, -3), (-14, -12, 3)), ((14, 6), (-12, 12, 4))]),
}
SRC = open(os.path.join(HERE, "Roman_Kit.luau"), encoding="utf-8").read()
SKIN = {m[0]: ([int(v) for v in m[1].split(",")], m[2]) for m in re.findall(r"(\w+) = \{ RGB\(([\d, ]+)\), M\.(\w+) \}", SRC)}
MADE, LIGHTS = {}, []
LAMP = dict(re.findall(r'"(F_\w+)": \(([\d., ]+)\)', open(os.path.join(HERE, "kalodor_kit.py"), encoding="utf-8").read()))      # 틀마다 (밝기, 거리)


def cook(g, name):
    """재질 묶음 → 모음 하나. (모음, 등불 자리)"""
    pts = F.points(g)["LampPt"]
    col = bpy.data.collections.new(name)
    for k in R.PALETTE:
        ob = g[k].finish()
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        if len(ob.data.polygons):
            rgb, m = SKIN[k]
            ob.data.materials.clear()
            ob.data.materials.append(V.material(rgb, m, 1, MOOD))
            col.objects.link(ob)
    return col, pts


def furn(name):
    if name not in MADE:
        g = R.G("T")
        F.FURN[name[2:]](g)
        MADE[name] = cook(g, name)
    return MADE[name]


def place(col, pts, name, x, y, z, yaw, s):
    e = bpy.data.objects.new(name, None)
    e.instance_type, e.instance_collection = "COLLECTION", col
    e.location, e.rotation_euler, e.scale = V.bl((x, y, z)), (0, 0, math.radians(180 + yaw)), (s, s, s)
    bpy.context.scene.collection.objects.link(e)
    c, q = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    b, r = (float(v) for v in LAMP.get(name, "1.3, 22").split(","))
    for v in pts:
        LIGHTS.append(((x + s * (-c * v[0] + q * v[1]), y + s * v[2], z + s * (q * v[0] + c * v[1])), (255, 184, 110, r, b)))


def scene(half):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MADE.clear(), LIGHTS.clear(), V.MATS.clear()
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 16 if half else 32
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = (960, 540) if half else (1280, 720)
    sc.view_settings.exposure = .8                                                            # 스튜디오에서 본 밝기에 맞춘 값
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (*V.lin(MOOD[2]), 1)
    bg.inputs[1].default_value = 1.0
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.sensor_fit, cam.data.angle, cam.data.clip_start = "VERTICAL", math.radians(70), .1
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


def lamps(sc):
    for (x, y, z), (r, g, b, rng, power, *_) in LIGHTS:
        li = bpy.data.lights.new("p", "POINT")
        li.use_shadow, li.shadow_soft_size = False, .6
        li.energy, li.color = power * rng * rng * .9, V.lin((r, g, b))
        o = bpy.data.objects.new("p", li)
        o.location = V.bl((x, y, z))
        sc.collection.objects.link(o)


def shoot(sc, cam, eye, look, path):
    cam.location = V.bl(eye)
    cam.rotation_euler = (V.bl(look) - V.bl(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def room(name, half):
    fn, y0, cams = CAMS[name]
    sc, cam = scene(half)
    rows, kits = [], []
    if fn.__module__ == "build_kalodor":
        K.PARTS.clear(), K.DOORS.clear(), K.FURNS.clear()
        g = R.G("T")
        fn(g)
        for m, x, y, z, w, d, h, r in K.PARTS:
            if m:
                g["Wood" if m == "TRUSS" else m].obox(x, y, z, w, d, h, rz=math.radians(r))
        place(*cook(g, name), name, 0, 0, 0, 0, 1)
    else:
        P = GB.Parts()
        fn(P)
        bag = V.Bag(MOOD)
        for _, _, shape, mat, rgb, size, cf, t, _, extra in P.rows:
            if t < 1:
                bag.add(shape, size, cf, rgb, mat, t)
            if extra and extra.get("light"):
                LIGHTS.append((cf[:3], extra["light"]))
        bag.build()
        for _, n, x, y, z, yaw, s, *_ in P.kits:
            if n.startswith("F_"):
                place(*furn(n), n, x, y, z, yaw, s)
    lamps(sc)
    for i, ((x, z), (tx, tz, ty)) in enumerate(cams, 1):
        shoot(sc, cam, (x, y0 + 4.6, z), (tx, y0 + ty, tz), os.path.join(OUT, "%s_%d.png" % (name, i)))


def pieces(names, half):
    """가구 하나씩: 앞 왼쪽 위에서 눈높이로"""
    for n in names:
        sc, cam = scene(half)
        g = R.G("T")
        F.FURN[n](g)
        vs = [v.co for k in R.PALETTE if k not in ("LampPt", "Vent") for v in g[k].bm.verts]
        lo, hi = [min(v[i] for v in vs) for i in range(3)], [max(v[i] for v in vs) for i in range(3)]
        tris = sum(len(f.verts) - 2 for k in R.PALETTE for f in g[k].bm.faces)
        print("@@ %s 삼각형 %d 크기 %s" % (n, tris, [round(b - a, 1) for a, b in zip(lo, hi)]))
        place(*cook(g, n), n, 0, 0, 0, 0, 1)
        c = [(a + b) / 2 for a, b in zip(lo, hi)]
        d = max(hi[0] - lo[0], (hi[2] - lo[2]) * 1.6, 2) * .42 + (hi[1] - lo[1]) / 2 + .6
        LIGHTS.append(((-c[0] + 3, hi[2] + 3, c[1] - d - 1), (255, 214, 170, 22, 3.2)))
        LIGHTS.append(((-c[0] - 6, c[2] + 1, c[1] - d), (190, 200, 255, 18, 2.2)))
        lamps(sc)
        shoot(sc, cam, (-c[0] + d * .45, max(c[2] + 1.2, min(4.6, hi[2] + 2.4)) if lo[2] >= -.5 else c[2] - .5, c[1] - d), (-c[0], c[2], c[1]), os.path.join(OUT, "F_%s.png" % n))


args = sys.argv[sys.argv.index("--") + 1:]
half = "반" in args
args = [a for a in args if a != "반"]
os.makedirs(OUT, exist_ok=True)
if args and args[0] == "가구":
    pieces(args[1:], half)
else:
    for n in args or CAMS:
        room(n, half)
