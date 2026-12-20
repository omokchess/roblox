# -*- coding: utf-8 -*-
"""
geo_preview.py — geo_build.py 가 만든 parts.json 을 사람 눈높이로 그린다(블렌더 EEVEE). 재질·안개·색은 tools/arena/preview.py 것을 같이 쓴다.

  blender -b -P tools/geo_preview.py -- [번호,번호 | top | all] [반]      → tools/geo_shots/NN_이름.png
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "arena")]
import preview as V  # noqa: E402

OUT = os.environ.get("GEO_OUT") or os.path.join(HERE, "geo_shots")
DENSITY = float(os.environ.get("GEO_FOG", "0.26"))
# (이름, 선 자리 x z 발높이, 바라보는 곳 x z 높이, 사람 보임)
VIEWS = [
    ("나루_도착", -640, -2066, 8, -672, -2300, 34, 1), ("모래톱", -690, -2222, 8, -800, -2290, 24, 1), ("나루집", -644, -2232, 8, -548, -2204, 16, 1),
    ("협곡_어귀", -640, -2262, 8, -640, -2400, 36, 1), ("협곡_들머리", -640, -2340, 9, -650, -2440, 34, 1), ("첫_모퉁이", -646, -2424, 16, -780, -2432, 40, 1),
    ("갈림길", -768, -2430, 25, -850, -2440, 34, 1), ("북쪽길", -790, -2458, 26, -790, -2570, 56, 1), ("주머니", -800, -2572, 40, -890, -2568, 40, 1),
    ("동쪽길", -776, -2570, 40, -650, -2572, 66, 1), ("내려다봄", -640, -2528, 56, -640, -2300, 14, 0), ("남문_앞", -640, -2586, 52, -640, -2720, 74, 1),
    ("검은해안", -700, -2140, 8, -880, -2146, 16, 1), ("나루_북서", -556, -2112, 8, -700, -2330, 34, 0), ("바다에서", -600, -1960, -3, -700, -2300, 40, 0), ("모래톱_되돌아봄", -752, -2282, 8, -620, -2120, 22, 1),
]


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    pick, half = (args[0] if args else "all"), "반" in args
    # 들판 분위기(RegionAtmosphere "지열" 과 같은 값): 짙기, 안개색, 바깥 주변광, 밝기, 색조, 채도, 대비, 번짐
    mood = [DENSITY, (180, 148, 130), (140, 126, 124), 2.7, (255, 238, 224), .02, .16, 1.2]
    with open(os.path.join(HERE, "geo_out", "parts.json"), encoding="utf-8") as f:
        rows = json.load(f)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 16 if half else 40
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "PNG"
    bag = V.Bag(mood)
    lights = []
    for g, name, shape, mat, rgb, size, cf, t, hit, extra in rows:
        if t < 1:
            bag.add(shape, size, cf, rgb, mat, t)
        if extra and extra.get("light"):
            lights.append((cf[:3], extra["light"]))
    bag.add("Block", (9000, 2, 9000), (-1260, -4.5, -2880, 1, 0, 0, 0, 1, 0, 0, 0, 1), (40, 52, 60), "SmoothPlastic")
    bag.build()
    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    path, mix = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*V.lin(mood[2]), 1)
    mix.inputs["B"].default_value = (*V.lin([min(255, v * 1.04) for v in mood[1]]), 1)
    nt.links.new(path.outputs["Is Camera Ray"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bg.inputs[0])
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.angle, sun.color = mood[3] * V.SUN, math.radians(1), (1, 0.96, 0.88)
    so = bpy.data.objects.new("sun", sun)
    so.rotation_euler = V.bl((-0.5, 0.84, 0.18)).to_track_quat("Z", "Y").to_euler()
    sc.collection.objects.link(so)
    cam = bpy.data.cameras.new("c")
    co = bpy.data.objects.new("c", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    cam.clip_end, cam.sensor_fit, cam.angle = 12000, "VERTICAL", math.radians(70)
    cam.clip_start = .2
    lamps = []
    for _ in range(40):                                                 # 가까운 등불 40개만 켠다
        li = bpy.data.lights.new("p", "POINT")
        li.use_shadow, li.shadow_soft_size = False, 1.0
        lo = bpy.data.objects.new("p", li)
        sc.collection.objects.link(lo)
        lamps.append(lo)
    man = V.Bag(mood)
    for x, y, z, sx, sy, sz, c in ((-.5, 1, 0, .98, 2, 1, (40, 42, 52)), (.5, 1, 0, .98, 2, 1, (40, 42, 52)), (0, 3, 0, 2, 2, 1, (72, 92, 128)), (-1.5, 3, 0, 1, 2, 1, (226, 190, 156)), (1.5, 3, 0, 1, 2, 1, (226, 190, 156)), (0, 4.6, 0, 1.2, 1.2, 1.2, (226, 190, 156))):
        man.box((sx, sy, sz), (x, y, z), c)
    before = set(bpy.data.objects)
    man.build()
    body = [o for o in bpy.data.objects if o not in before]
    os.makedirs(OUT, exist_ok=True)
    sc.render.resolution_x, sc.render.resolution_y = (800, 450) if half else (1280, 720)

    def light_near(at):
        near = sorted(lights, key=lambda v: sum((a - b) ** 2 for a, b in zip(v[0], at)))
        for lo, v in zip(lamps, near + [None] * len(lamps)):
            lo.hide_render = v is None
            if v:
                (x, y, z), (r, g, b, rng, power) = v
                lo.location = V.bl((x, y, z))
                lo.data.energy, lo.data.color = power * rng * rng * 2, V.lin((r, g, b))

    if pick == "top":
        cam.type, cam.sensor_fit = "ORTHO", "HORIZONTAL"
        for o in body:
            o.hide_render = True
        for node in (n for m in bpy.data.materials for n in m.node_tree.nodes if n.type == "MATH" and n.operation == "POWER"):
            node.inputs[0].default_value = 1.0                          # 위에서 볼 때는 안개 없이
        for name, x, z, w, rx, ry in (("위_시범구역", -675, -2390, 700, 1000, 1000), ("위_섬전체", -1260, -2880, 1800, 1200, 1200)):
            cam.ortho_scale = w
            co.location, co.rotation_euler = V.bl((x, 900, z)), (0, 0, 0)
            sc.render.resolution_x, sc.render.resolution_y = rx, ry
            light_near((x, 0, z))
            sc.render.filepath = os.path.join(OUT, name + ".png")
            bpy.ops.render.render(write_still=True)
        return
    want = None if pick == "all" else {int(v) for v in pick.split(",")}
    for i, (name, x, z, y, tx, tz, ty, who) in enumerate(VIEWS, 1):
        if want and i not in want:
            continue
        d = math.hypot(tx - x, tz - z)
        ux, uz = (tx - x) / d, (tz - z) / d
        for o in body:
            o.hide_render = not who
            o.location, o.rotation_euler = V.bl((x, y, z)), (0, 0, math.atan2(-uz, ux) - math.pi / 2)
        eye = Vector((x - ux * 12.5, y + 7, z - uz * 12.5)) if who else Vector((x, y + 4.5, z))
        pitch = max(-.3, min(.3, math.atan2(ty - eye.y, d + (12.5 if who else 0))))
        co.location = V.bl(eye)
        co.rotation_euler = V.bl((ux * math.cos(pitch), math.sin(pitch), uz * math.cos(pitch))).to_track_quat("-Z", "Y").to_euler()
        light_near((x + ux * 40, y, z + uz * 40))
        sc.render.filepath = os.path.join(OUT, "%02d_%s.png" % (i, name))
        bpy.ops.render.render(write_still=True)
        V.grade(sc.render.filepath, mood)


main()
