# -*- coding: utf-8 -*-
"""geo_kitkal.py — 새 건물·가구(models/Kalodor*.fbx + json 의 벽·바닥)를 미리보기용 geo_out/roman_kit.blend 에 더한다.
  blender -b -P tools/geo_kitkal.py   → 그다음 tools/geo_preview.py"""
import json
import math
import os
import re
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
M = os.path.join(HERE, "..", "models")
sys.path.insert(0, M)
import kalodor_street  # noqa: E402,F401  (불꽃·숯 빛깔)
import kalodor_under  # noqa: E402,F401  (묵은 쇠·점판암 빛깔: 채석장·봉인단 틀)
import kalodor_furn as F  # noqa: E402  (빛깔표에 새 색을 더한다)
import hanok_lib as L  # noqa: E402
import roman_lib as R  # noqa: E402

path = os.environ.get("GEO_KIT") or os.path.join(HERE, "geo_out", "roman_kit.blend")          # GEO_KIT = 따로 만드는 사본
kit = json.load(open(os.path.join(M, "KalodorKit.json"), encoding="utf-8"))
kit.pop("_hit")
pre = dict(re.findall(r'\("(\w+)", "(K\w+)", \w+\)', open(os.path.join(M, "build_kalodor.py"), encoding="utf-8").read()))
STREETS = [f for f in ("KalodorFurn", "KalodorStreet", "KalodorDetail", "KalodorObjects") if os.path.exists(os.path.join(M, f + ".json"))]
for f in STREETS:
    pre.update({n: "%s%02d" % (f[7], i) for i, n in enumerate(json.load(open(os.path.join(M, f + ".json"), encoding="utf-8")))})
L.clear_scene()
with bpy.data.libraries.load(path) as (src, dst):
    dst.collections = [c for c in src.collections if c[4:] not in pre]
cols = {n: bpy.data.collections.new("KIT_" + n) for n in pre}
for f in sorted(os.listdir(M)):                                                               # 큰 것은 _1, _2 … 로 나뉘어 있다
    if re.fullmatch("(%s)(_\d)?\.fbx" % "|".join(["KalodorKit", *STREETS]), f):
        bpy.ops.import_scene.fbx(filepath=os.path.join(M, f))
back = {v: k for k, v in pre.items()}
for ob in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
    p, _, key = ob.name.partition("_")
    if p in back:
        ob.data.transform(ob.matrix_world)
        ob.parent, ob.matrix_world = None, ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))
        ob["key"] = re.match("[A-Za-z]+", key).group()
        cols[back[p]].objects.link(ob)
for n, d in kit.items():
    g = R.G("P" + n)
    for m, x, y, z, w, dd, h, r in d["parts"]:
        if m:
            g["Wood" if m == "TRUSS" else m].obox(x, y, z, w, dd, h, rz=math.radians(r))
    for k in R.PALETTE:
        ob = g[k].finish()
        if len(ob.data.polygons):
            ob["key"] = k
            cols[n].objects.link(ob)
for c in cols.values():
    for ob in c.objects:
        ob["hex"] = R.PALETTE[ob["key"]]
        if ob.name in bpy.context.scene.collection.objects:
            bpy.context.scene.collection.objects.unlink(ob)
bpy.data.libraries.write(path, {*dst.collections, *cols.values()}, fake_user=True)
print("미리보기 틀", len(dst.collections) + len(cols))
