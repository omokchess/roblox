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
DATA = os.environ.get("GEO_DATA") or os.path.join(HERE, "geo_out")
DENSITY = float(os.environ.get("GEO_FOG", "0.26"))
with open(os.path.join(DATA, "views.json"), encoding="utf-8") as _f:
    VIEWS = json.load(_f)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    pick, half = (args[0] if args else "all"), "반" in args
    # 들판 분위기(RegionAtmosphere "지열" 과 같은 값): 짙기, 안개색, 바깥 주변광, 밝기, 색조, 채도, 대비, 번짐
    mood = [DENSITY, (180, 148, 130), (140, 126, 124), 2.7, (255, 238, 224), .02, .16, 1.2]
    with open(os.path.join(DATA, "parts.json"), encoding="utf-8") as f:
        rows = json.load(f)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 16 if half else 40
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "PNG"
    if os.environ.get("GEO_MOOD") == "늪":
        mood[1:3] = (104, 122, 116), (92, 104, 106)
    bag = V.Bag(mood)
    lights = []
    for g, name, shape, mat, rgb, size, cf, t, hit, extra in rows:
        if t < 1:
            bag.add(shape, size, cf, rgb, mat, t)
        if extra and extra.get("light"):
            lights.append((cf[:3], extra["light"]))
    if os.environ.get("GEO_SEA") != "0":                                     # 구덩이가 바다보다 깊은 늪은 끈다
        bag.add("Block", (24000, 2, 24000), (-1260, -4.5, -2880, 1, 0, 0, 0, 1, 0, 0, 0, 1), (40, 52, 60), "SmoothPlastic")
    bag.build()
    kits = json.load(open(os.path.join(DATA, "kits.json"), encoding="utf-8"))
    blend = os.environ.get("GEO_KIT") or os.path.join(HERE, "geo_out", "roman_kit.blend")             # geo_kitblend.py 가 만든다
    if kits and os.path.exists(blend):
        names = sorted({"KIT_" + k[1] for k in kits})
        with bpy.data.libraries.load(blend) as (_, dst):
            dst.collections = list(names)
        cols = {n: c for n, c in zip(names, dst.collections) if c}
        if len(cols) < len(names):
            print("미리보기에 없는 틀", sorted(set(names) - set(cols)))
        kits = [k for k in kits if "KIT_" + k[1] in cols]
        for col in cols.values():
            for ob in col.objects:
                h = ob["hex"].lstrip("#")
                ob.data.materials.clear()
                ob.data.materials.append(V.material([int(h[i:i + 2], 16) for i in (0, 2, 4)], "Neon" if ob["key"] in ("Lava", "Rune", "Glow") else "Slate", 1, mood))
        lampof = {}
        for f in ("KalodorKit", "KalodorFurn"):
            j = json.load(open(os.path.join(HERE, "..", "models", f + ".json"), encoding="utf-8"))
            lampof.update({n: d["LampPt"] for n, d in j.items() if "LampPt" in d})
        for _, name, x, y, z, yaw, k, *_ in kits:
            e = bpy.data.objects.new(name, None)
            e.instance_type, e.instance_collection = "COLLECTION", cols["KIT_" + name]
            e.location, e.rotation_euler, e.scale = V.bl((x, y, z)), (0, 0, math.radians(180 + yaw)), (k, k, k)
            sc.collection.objects.link(e)
            for v in lampof.get(name, ()):                             # 틀 안 등불(블렌더 자리 → 로블록스)
                c, si = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                lights.append(((x + k * (-c * v[0] + si * v[1]), y + k * v[2], z + k * (si * v[0] + c * v[1])), (255, 184, 110, 22, 1.3)))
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
