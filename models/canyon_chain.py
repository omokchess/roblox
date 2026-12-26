# -*- coding: utf-8 -*-
"""canyon_chain.py — 사막 틀에서 사슬이 든 놋쇠 메시만 다시 뽑는다(2026-12-26: 고리가 서로 떨어져 떠 보였다). blender -b -P models/canyon_chain.py → CanyonChain.fbx"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canyon_kit as Z  # noqa: E402

Z.L.clear_scene()
out = []
for i, n in enumerate(("Lantern_Post", "Lantern_Hang", "Canopy", "Cliff_A", "Cliff_B")):
    g = Z.R.G("Q%d" % i)
    Z.KIT[n](g)
    mine, _ = Z.K.finish(g)
    Z.K.tidy(mine)
    for o in mine:
        if o.name.split("_")[-1].startswith("Brass"):
            o.name = "Z_%s_Brass" % n
            print("@@", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), [round(v, 2) for v in o.dimensions])
            out.append(o)
assert len(out) == 5
Z.K.export(out, os.path.join(Z.HERE, "CanyonChain.fbx"))
