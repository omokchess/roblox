# -*- coding: utf-8 -*-
"""abyss_kit.py — tools/abyss_bake.py 가 구운 뒤집힌 대륙(abyss_out/land.npz)을 FBX 로 싼다(2026-12-29 3판: 꼭짓점 빛깔).
  blender -b -P models/abyss_kit.py -- <몇째> <모두 몇>     나눠서 동시에(셋이면 0 3 · 1 3 · 2 3) → AbyssLand_1.fbx … · AbyssLand.json(0 째가 쓴다)
틀 = 타일 하나, 원점 = 타일 가운데 · 높이 TOP. 재질 하나가 메시 하나(2만 세모 넘으면 나눈다)."""
import json
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kalodor_street as K  # noqa: E402

CAP, FILE = 19000, 260000
ARG = sys.argv[sys.argv.index("--") + 1:]
ME, ALL = int(ARG[0]), int(ARG[1])
W, NPZ = ("Far", "far.npz") if ARG[2:] == ["Far"] else ("Aby", "land.npz")            # Far = 먼 풍경(tools/far_land.py)
LAND = "FarLand" if W == "Far" else "AbyssLand"
d = np.load(os.path.join(HERE, "..", "tools", "abyss_out", NPZ))
q, col, mat, tile, tri, mats, T = d["q"], d["c"], d["m"], d["t"], d["tri"], [str(m) for m in d["mats"]], int(d["tile"])
TOP = float(d["top"])
K.L.clear_scene()
n3 = 2 - tri.astype(int)
key = tile[:, 0].astype(int) * 100 + tile[:, 1]
names = sorted(set(key.tolist()))
info = {}
files, run = [[]], 0
for i, t in enumerate(names):
    tx, tz = divmod(t, 100)
    info["V_%s_%d_%d" % (W, tx, tz)] = dict(LampPt=[], Vent=[], at=[-4000 + (tx + .5) * T, -5000 + (tz + .5) * T])
    k = int(n3[key == t].sum())
    if files[-1] and run + k > FILE:
        files.append([])
        run = 0
    files[-1].append((i, t))
    run += k
info["_skin"] = {W + m: ([255, 255, 255] if m != "Sea" else [60, 36, 110], "SmoothPlastic" if W == "Far" else "Neon" if m == "Sea" else m) for m in mats}
if ME == 0:
    json.dump(info, open(os.path.join(HERE, LAND + ".json"), "w"), indent=1)
    for p in os.listdir(HERE):
        if p.startswith(LAND + "_") and p.endswith(".fbx") and int(p[len(LAND) + 1:-4]) > len(files):
            os.remove(os.path.join(HERE, p))
for fi, ts in enumerate(files):
    if fi % ALL != ME:
        continue
    objs, tris = [], 0
    for i, t in ts:
        tx, tz = divmod(t, 100)
        o0 = np.array((-4000 + (tx + .5) * T, TOP, -5000 + (tz + .5) * T))
        for m in range(len(mats)):
            idx = np.flatnonzero((key == t) & (mat == m))
            if not len(idx):
                continue
            c = q[idx].mean(1)                                                # 가까운 것끼리 한 메시(400 칸 격자 차례)
            idx = idx[np.lexsort((c[:, 0], c[:, 2] // 400, c[:, 0] // 400))]
            cut = np.cumsum(n3[idx]) // CAP
            for g in range(int(cut[-1]) + 1):
                j = idx[cut == g]
                v = q[j].astype(float) - o0
                v = np.stack([-v[..., 0], v[..., 2], v[..., 1]], -1)          # 로블록스 (x, y, z) → 블렌더 (-x, z, y)
                use = np.ones((len(j), 4), bool)
                use[tri[j], 0] = False
                co, ln = v[use], use.sum(1)
                me = bpy.data.meshes.new("m")
                me.vertices.add(len(co))
                me.vertices.foreach_set("co", co.ravel())
                me.loops.add(len(co))
                me.loops.foreach_set("vertex_index", np.arange(len(co)))
                me.polygons.add(len(j))
                me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(ln)[:-1]]))
                me.polygons.foreach_set("loop_total", ln)
                me.update(calc_edges=True)
                a = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
                rgb = np.repeat(col[j] / 255.0, ln, 0)
                a.data.foreach_set("color_srgb", np.concatenate([rgb, np.ones((len(rgb), 1))], 1).ravel())
                o = bpy.data.objects.new("V%02d_%s%s%s" % (i + 1, W, mats[m], "~%d" % (g + 1) if g else ""), me)
                bpy.context.collection.objects.link(o)
                big = float((co.max(0) - co.min(0)).max())
                assert big < 2040, (o.name, big)
                objs.append(o)
                tris += int(n3[j].sum())
    f = "%s_%d.fbx" % (LAND, fi + 1)
    print("@@", f, "메시 %d · 세모 %d · %.1fMB" % (len(objs), tris, K.export(objs, os.path.join(HERE, f))))
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
