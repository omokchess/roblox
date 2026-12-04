# -*- coding: utf-8 -*-
"""
art_shot.py — 2026-12-04 아트(설원3 건물고침). 건물 하나를 지어 원하는 카메라 자리에서 근접 렌더.
  blender -b -P models/snow3/art_shot.py -- b_smithy "rack:-7,4,6.5:-6,11.4,5:20" "tail:cam x,y,z:look x,y,z:렌즈mm" ...
out: C:/claude/맵사진/설원2판고침/<NAME>_<tail>.png (블렌더 좌표 · 앞 = -y · 창유리·김 표지 숨김)
"""
import importlib
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import lib as K  # noqa: E402

OUT = "C:/claude/맵사진/설원2판고침"
os.makedirs(OUT, exist_ok=True)
a = sys.argv[sys.argv.index("--") + 1:]
m = importlib.import_module(a[0])
K.L.clear_scene()
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type, sh.show_cavity, sh.show_shadows = "STUDIO", "MATERIAL", True, True
sh.background_type, sh.background_color = "VIEWPORT", (0.62, 0.72, 0.82)
sc.render.resolution_x, sc.render.resolution_y = 1100, 750
bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -0.02))
bpy.context.active_object.data.materials.append(K.L.material("SnowCap", K.PAL))
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
sc.collection.objects.link(cam)
sc.camera = cam
objs, tris, _ = K.build_model(m, zfix=False)
for ob in objs:
    ob.hide_render = ob.name.endswith(("WinGlass", "_Vent", "_LampPt"))
for spec in a[1:]:
    tail, c, l, lens = spec.split(":")
    cam.location = Vector([float(v) for v in c.split(",")])
    look = Vector([float(v) for v in l.split(",")])
    cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = float(lens)
    cam.data.clip_start, cam.data.clip_end = 0.05, 2000.0
    sc.render.filepath = os.path.join(OUT, "%s_%s.png" % (m.NAME, tail))
    bpy.ops.render.render(write_still=True)
print("shots done", sum(tris.values()), "tri")
