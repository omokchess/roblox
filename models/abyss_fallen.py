# -*- coding: utf-8 -*-
"""abyss_fallen.py — 여러 조각을 짜 맞춘 나무(쓰러진 나무 · 세계수)를 위아래로 뒤집은 거울 틀(2026-12-29). 심연의 다른 틀은 반 바퀴 돌려 매달지만, 이 둘은 조각마다 돌리면 서로 어긋난다.
  blender -b -P models/abyss_fallen.py → FallenFlip.fbx · WorldFlip_1.fbx · _2.fbx · *.json (V_Fw_* → V_Ab_Fw_* · V_Wt_* → V_Ab_Wt_*)   다음: import_fbx.py · kalodor_kit.py FallenFlip · WorldFlip"""
import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kalodor_street as K  # noqa: E402

for src, out in (("FallenKit", "FallenFlip"), ("WorldKit_1", "WorldFlip_1"), ("WorldKit_2", "WorldFlip_2")):
    K.L.clear_scene()
    bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, src + ".fbx"))
    objs = []
    for o in list(bpy.context.scene.objects):
        if o.type != "MESH" or o.name.startswith("RomanOrigin"):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        o.data.transform(o.matrix_world)
        o.matrix_world.identity()
        o.parent = None
        for v in o.data.vertices:
            v.co.z = -v.co.z
        o.data.flip_normals()
        if "custom_normal" in o.data.attributes:                              # 가져온 면 방향이 안 뒤집혀 남으면 껍질이 새까매진다
            o.data.attributes.remove(o.data.attributes["custom_normal"])
        o.data.polygons.foreach_set("use_smooth", [False] * len(o.data.polygons))
        objs.append(o)
    z = [v.co.z for o in objs for v in o.data.vertices]
    print("@@", out, "메시 %d · 높이 %.0f ~ %.0f · %.1fMB" % (len(objs), min(z), max(z), K.export(objs, os.path.join(HERE, out + ".fbx"))))
for src, out in (("FallenKit", "FallenFlip"), ("WorldKit", "WorldFlip")):
    d = json.load(open(os.path.join(HERE, src + ".json"), encoding="utf-8"))
    json.dump({(k if k[0] == "_" else "V_Ab_" + k[2:]): v for k, v in d.items()}, open(os.path.join(HERE, out + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
