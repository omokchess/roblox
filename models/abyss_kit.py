# -*- coding: utf-8 -*-
"""abyss_kit.py — tools/abyss_bake.py 가 구운 뒤집힌 대륙(abyss_out/land.json)을 FBX 로 싼다(2026-12-28). blender -b -P models/abyss_kit.py → AbyssLand[_n].fbx · AbyssLand.json
틀 = 타일(1,800 x 1,800) 하나, 원점 = 타일 가운데 · 높이 TOP. 빛깔 하나가 메시 하나(2만 세모 넘으면 나눈다)."""
import json
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kalodor_street as K  # noqa: E402

TOP, CAP = -1540.0, 19000
d = json.load(open(os.path.join(HERE, "..", "tools", "abyss_out", "land.json")))
K.L.clear_scene()
kits, info, objs = {}, {}, {}
for tx, tz, c, faces in d["tiles"]:
    kits.setdefault((tx, tz), []).append((c, faces))
for i, ((tx, tz), rows) in enumerate(sorted(kits.items())):
    name, ox, oz, objs_ = "V_Aby_%d_%d" % (tx, tz), -4000 + (tx + .5) * d["size"], -5000 + (tz + .5) * d["size"], []
    for c, faces in rows:
        n, start, run = 0, 0, 0
        for j, q in enumerate(faces + [None]):
            t = len(q) - 2 if q else 0
            if q is None or run + t > CAP:
                at, co, fs = {}, [], []
                for f in faces[start:j]:
                    ids = []
                    for x, y, z in f:
                        v = (-(x - ox), z - oz, y - TOP)                      # 로블록스 (x, y, z) → 블렌더 (-x, z, y)
                        if v not in at:
                            at[v] = len(co)
                            co.append(v)
                        ids.append(at[v])
                    if len(set(ids)) == len(ids):
                        fs.append(ids)
                n += 1
                me = bpy.data.meshes.new("m")
                me.from_pydata(co, [], fs)
                o = bpy.data.objects.new("V%02d_%s%s" % (i + 1, c, "~%d" % n if n > 1 else ""), me)
                bpy.context.collection.objects.link(o)
                objs_.append(o)
                start, run = j, 0
            run += t
    info[name] = dict(LampPt=[], Vent=[], at=[ox, oz])
    objs[name] = objs_
info["_skin"] = d["skin"]
json.dump(info, open(os.path.join(HERE, "AbyssLand.json"), "w"), indent=1)
big = max(max(max(v.co[i] for v in o.data.vertices) - min(v.co[i] for v in o.data.vertices) for i in range(3)) for v in objs.values() for o in v)
assert big < 2040, big
tri = {n: sum(len(p.vertices) - 2 for o in v for p in o.data.polygons) for n, v in objs.items()}
print("@@ 타일 %d · 메시 %d · 세모 %d" % (len(objs), sum(map(len, objs.values())), sum(tri.values())))
for p in os.listdir(HERE):
    if p.startswith("AbyssLand") and p.endswith(".fbx"):
        os.remove(os.path.join(HERE, p))
parts, cap = [[]], sum(tri.values()) / math.ceil(sum(tri.values()) / 150000)
for n in objs:
    if parts[-1] and sum(tri[k] for k in parts[-1]) + tri[n] > cap * 1.1:
        parts.append([])
    parts[-1].append(n)
for i, ns in enumerate(parts):
    f = "AbyssLand%s.fbx" % ("_%d" % (i + 1) if len(parts) > 1 else "")
    print(f, "%.1fMB" % K.export([o for n in ns for o in objs[n]], os.path.join(HERE, f)))
if "look" in sys.argv:
    s = bpy.context.scene
    for n, v in objs.items():
        for o in v:
            o.location = (-info[n]["at"][0], info[n]["at"][1], 0)
            c = d["skin"][o.name.split("_")[1].split("~")[0].split(".")[0]][0]
            m = bpy.data.materials.new("x")
            m.diffuse_color = [(q / 255) ** 1.7 * 2.2 for q in c] + [1]
            o.data.materials.append(m)
    from mathutils import Vector
    s.render.engine = "BLENDER_WORKBENCH"
    q = s.display.shading
    q.light, q.color_type, q.show_cavity, q.show_backface_culling = "STUDIO", "MATERIAL", True, True
    s.render.resolution_x, s.render.resolution_y = 1600, 1000
    for i, (at, to) in enumerate((((-712, 2100, -748), (0, -800, -260)), ((-5000, 6000, -4200), (0, 0, 0)), ((3300, 1900, -700), (2600, 700, 0)), ((3000, -1200, -900), (1500, -3400, 0)))):
        c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
        s.collection.objects.link(c)
        c.location, c.data.lens, c.data.clip_end = at, 24, 30000
        c.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        s.camera, s.render.filepath = c, os.path.join(sys.argv[-1], "ab%d.png" % i)
        bpy.ops.render.render(write_still=True)
