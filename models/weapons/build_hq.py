# -*- coding: utf-8 -*-
"""
build_hq.py — 무기 고급판 모음 돌리기(2026-12-16). 무기마다 models/weapons/hq_<무기Id>.py 의 build(H) 를 부른다(H = hq.py).
돌리기: blender -b -P models/weapons/build_hq.py -- [무기Id ...] [export] [norender]
  무기Id 를 안 주면 hq_*.py 전부. export → models/weapons/WeaponsHQ.glb(전부) 또는 WeaponsHQ_<Id>_....glb(고른 것만)
  → 스튜디오 Ctrl+M → bash tools/job.sh tools/WeaponMeshes.luau
"""
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hq as H  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
EXPORT, NORENDER = "export" in ARGS, "norender" in ARGS
ONLY = [a for a in ARGS if a not in ("export", "norender")]
ids = ONLY or sorted(f[3:-3] for f in os.listdir(HERE) if f.startswith("hq_") and f.endswith(".py"))

H.setup()
every = []
for wid in ids:
    importlib.import_module("hq_" + wid).build(H)
    objs = H.collect()
    H.report(wid, objs)
    if not NORENDER:
        H.render(wid, objs)
    every += objs
if EXPORT:
    H.export(every, os.path.join(HERE, "WeaponsHQ%s.glb" % ("_" + "_".join(ONLY) if ONLY else "")))
