# -*- coding: utf-8 -*-
"""geo_dry.py — 섬 속(지하·수직굴 둘레)의 지형 바닷물을 비운다. 틈으로 바닷물이 비치지 않게. (2026-12-23 사용자: "엘리베이터 길 도중에 물이 약간 삐져나와있어")
  python tools/geo_build.py && python tools/geo_dry.py      → 스튜디오에 바로. 물만 지우고 모래는 둔다.
바깥 바다에서 물길로 이어진 칸과 그 둘레 EDGE 는 남긴다(항구·해안)."""
import sys

import numpy as np

import geo_traps as T
from studio_run import Studio

CELL, EDGE = 8, 16                                                                          # 스터드(지형 칸 4 의 곱)


def land():
    """True = 비워도 되는 칸"""
    rows = T.load("parts.json")
    rows = rows["parts"] if isinstance(rows, dict) else rows
    h = T.raster(rows, lambda r: r[1] in T.ROCK or "용암" in r[1])
    h = h[0] if isinstance(h, tuple) else h
    n = int(CELL / T.H)
    a = h[:h.shape[0] // n * n, :h.shape[1] // n * n].reshape(h.shape[0] // n, n, h.shape[1] // n, n).min((1, 3)) < 0        # 한 곳이라도 물이 보이는 칸
    sea = np.zeros_like(a)
    sea[0], sea[-1], sea[:, 0], sea[:, -1] = True, True, True, True
    while True:
        g = np.pad(sea, 1)
        g = (g[1:-1, 1:-1] | g[:-2, 1:-1] | g[2:, 1:-1] | g[1:-1, :-2] | g[1:-1, 2:]) & a | sea
        if (g == sea).all():
            break
        sea = g
    for _ in range(EDGE // CELL):
        g = np.pad(sea, 1)
        sea = np.logical_or.reduce([g[1 + i:g.shape[0] - 1 + i, 1 + k:g.shape[1] - 1 + k] for i in (-1, 0, 1) for k in (-1, 0, 1)])
    return ~sea


def main():
    m = land()
    box, live = [], {}
    for i in range(m.shape[0] + 1):                                                          # 줄마다 이어진 칸 → 아래 줄과 같으면 합침
        row = np.pad(m[i] if i < m.shape[0] else np.zeros(m.shape[1], bool), 1).astype(int)
        d = np.diff(row)
        runs = set(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))
        for r in [r for r in live if r not in runs]:
            box.append((live.pop(r), i, *r))
        for r in runs - set(live):
            live[r] = i
    lua = "local T=workspace.Terrain local n=0 for _,b in {%s} do T:ReplaceMaterial(Region3.new(Vector3.new(b[1],-32,b[3]),Vector3.new(b[2],4,b[4])),4,Enum.Material.Water,Enum.Material.Air) n+=1 end return n" % ",".join(
        "{%d,%d,%d,%d}" % (T.X0 + a * CELL, T.X0 + b * CELL, T.Z0 + c * CELL, T.Z0 + d * CELL) for a, b, c, d in box)
    print("비울 넓이 %.0f%% · 상자 %d" % (m.mean() * 100, len(box)))
    if "--dry" in sys.argv:
        from PIL import Image
        Image.fromarray((m.T * 255).astype("uint8")).resize((m.shape[0] * 4, m.shape[1] * 4), 0).save(sys.argv[-1])
        return
    st = Studio()
    try:
        print(st.run(lua))
    finally:
        st.close()


if __name__ == "__main__":
    main()
