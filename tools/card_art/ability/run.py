# -*- coding: utf-8 -*-
"""
ability/run.py — 탑 능력 카드 정물을 찍는 블렌더 쪽 입구. (2026-12-22)

symbols/lib.py 를 그대로 쓰되, 찍는 칸을 능력 카드 비율(340x256 = 1.328)로 바꾼다:
1434x1080(잉크 478x360 의 3배 — 스킬 카드와 같은 선 굵기·빗금 간격) → 잉크 뒤 340x256 으로 줄인다.
장면 파일은 ability/<카드 Id>.py (build() 는 symbols/<Id>.py 와 같은 규칙), 공용 물건은 ability/props.py.

직접 돌릴 일은 없다(symbol_ink.py --ability 가 부른다):
  blender -b -P tools/card_art/ability/run.py -- <카드 Id> <out.npz>
"""
import importlib
import json
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "symbols")]
import lib  # noqa: E402

lib.RW, lib.RH = 1434, 1080   # gear·bloom 이 RW·RH 를 가져가기 전에 바꾼다


def main():
    sid, out = sys.argv[sys.argv.index("--") + 1:][:2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    f = importlib.import_module(sid).build() or lib.render(out)
    f = {k: (v.astype(np.float32 if k in ("z", "lum") else np.float16) if v.dtype.kind == "f" else v) for k, v in f.items()}
    np.savez(out, meta=json.dumps(dict(mats=lib.MATS, opt={k: v for k, v in lib.OPT.items() if k != "frame"})), **f)
    print("찍음", sid)


main()
