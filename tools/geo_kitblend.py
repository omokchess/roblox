# -*- coding: utf-8 -*-
"""geo_kitblend.py — 로마 틀 42종(무너뜨린 판)을 미리보기용 tools/geo_out/roman_kit.blend 로 모은다(틀 하나 = 모음 하나). 한 번만.
  blender -b -P tools/geo_kitblend.py"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "models"))
import build_roman as B  # noqa: E402
import hanok_lib as L  # noqa: E402
import roman_lib as R  # noqa: E402
import ruin_lib as RU  # noqa: E402

VARIANTS = ["Domus", "Insula_A", "Insula_B", "Taberna_Row", "Barracks", "Wall_Seg"]      # build_kit_roman.py 와 같다
L.clear_scene()
cols = set()
for name, prefix, fn, seed in [(n, p, f, 1) for n, p, f, _ in B.JOBS] + [(n + "_2", p + "2", f, 2) for n, p, f, _ in B.JOBS if n in VARIANTS]:
    g = R.G(prefix)
    fn(g)
    base = name[:-2] if name.endswith("_2") else name
    mode, opts = RU.SPEC.get(base, ("none", {}))
    RU.apply(g, mode, seed=seed * 17 + len(base), **opts)
    col = bpy.data.collections.new("KIT_" + name)
    for k in R.PALETTE:
        ob = g[k].finish()
        if len(ob.data.polygons) == 0 or k in ("Vent", "LampPt"):
            continue
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        ob["key"], ob["hex"] = k, R.PALETTE[k]
        col.objects.link(ob)
    cols.add(col)
os.makedirs(os.path.join(HERE, "geo_out"), exist_ok=True)
bpy.data.libraries.write(os.path.join(HERE, "geo_out", "roman_kit.blend"), cols, fake_user=True)
print("틀", len(cols))
