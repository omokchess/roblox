# -*- coding: utf-8 -*-
"""split_fbx.py — 큰 FBX 를 나눈다(로블록스가 10MB 쯤부터 'Unknown Error' 로 못 받음, 2026-12-23).
  blender -b -P models/split_fbx.py -- models/KalodorKit.fbx 나올폴더 [조각 최대 삼각형]
메시를 이름 순서로 담아 <이름>_1.fbx … 로 쓴다. 조각마다 원점 표지를 넣는다."""
import os
import sys

import bpy

src, out, *n = sys.argv[sys.argv.index("--") + 1:]
cap = int(n[0]) if n else 90000
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
bpy.ops.import_scene.fbx(filepath=os.path.abspath(src))
obs = sorted((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: o.name)
mark = [o for o in obs if o.name.endswith("Origin_Marker")]
assert len(mark) == 1, mark
packs, size = [[]], 0
for o in obs:
    if o in mark:
        continue
    t = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if packs[-1] and size + t > cap:
        packs.append([])
        size = 0
    packs[-1].append(o)
    size += t
os.makedirs(out, exist_ok=True)
for f in os.listdir(out):                                                           # 앞서 나눈 조각이 섞이지 않게
    if f.startswith(os.path.splitext(os.path.basename(src))[0] + "_") and f.endswith(".fbx"):
        os.remove(os.path.join(out, f))
stem = os.path.splitext(os.path.basename(src))[0]
for i, p in enumerate(packs, 1):
    bpy.ops.object.select_all(action="DESELECT")
    for o in p + mark:
        o.select_set(True)
    f = os.path.join(out, "%s_%d.fbx" % (stem, i))
    bpy.ops.export_scene.fbx(filepath=f, use_selection=True, global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                             object_types={"MESH"}, mesh_smooth_type="FACE", use_mesh_modifiers=True, bake_space_transform=False)
    print("조각", os.path.basename(f), len(p), "메시", round(os.path.getsize(f) / 1e6, 1), "MB")
print("표지", tuple(round(v, 3) for v in mark[0].dimensions), "첫 메시", obs[0].name, tuple(round(v, 3) for v in obs[0].dimensions))
