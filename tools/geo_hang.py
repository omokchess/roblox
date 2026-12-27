# -*- coding: utf-8 -*-
"""geo_hang.py — 벽 옆면에만 붙고 밑이 허공인 돌을 찾는다. (2026-12-27 사용자: "공중에 뜬 바위들이 있는데, 이게 벽에 껴서 테스트에서 그대로 통과한 모양이야")
  python tools/geo_build.py && python tools/geo_hang.py [구역 이름 …]
geo_float 는 옆으로 닿기만 해도 이어진 것으로 친다. 여기서는 돌마다 밖으로 드러난 바닥을 재서, 그 밑 GAP 안에 받치는 것이 없는 몫이 크면 뜬 돌로 본다."""
import collections
import json
import os
import sys

import numpy as np

import geo_build as B

GAP, SHARE = 1.2, .3
STONE = {"기둥", "굵은 기둥", "덩이", "덩이_재", "재", "바위턱", "바위윗판", "틈메움", "틈메움_재", "길섶 덩이", "떼어 낸 벽"}


def find(rows, zones=(), voids=(), only=None):
    """[(부품 번호, 드러난 바닥 가운데 허공인 몫, 내려야 할 바닥 높이)]. 다른 큰 돌 속에 박힌 바닥은 세지 않는다. 굴(voids)의 천장은 받친 것으로 친다"""
    keep = np.array([i for i, r in enumerate(rows) if r[7] < .9 and (r[8] or r[1] in STONE)])
    lo, hi, _ = B.world_boxes([rows[i] for i in keep])
    v = np.array([(b[0], b[4], b[2], b[1], b[5], b[3]) for b in voids], float).reshape(-1, 6)
    lo, hi = np.vstack([lo, v[:, :3]]), np.vstack([hi, v[:, 3:]])
    cell, out = {}, []
    for n, (a, b) in enumerate(zip(np.floor(lo[:, [0, 2]] / 40).astype(int), np.floor(hi[:, [0, 2]] / 40).astype(int))):
        for i in range(a[0], b[0] + 1):
            for k in range(a[1], b[1] + 1):
                cell.setdefault((i, k), []).append(n)
    cell = {k: np.array(v) for k, v in cell.items()}
    for n, i in enumerate(keep):
        r = rows[i]
        if r[1] not in STONE or zones and r[0].split("/")[0] not in zones or lo[n, 1] < 1 or only is not None and id(r) not in only:
            continue
        a, b = np.floor(lo[n, [0, 2]] / 40).astype(int), np.floor(hi[n, [0, 2]] / 40).astype(int)
        c = np.unique(np.concatenate([cell[u, v] for u in range(a[0], b[0] + 1) for v in range(a[1], b[1] + 1)]))
        c = c[(lo[c, 0] < hi[n, 0]) & (hi[c, 0] > lo[n, 0]) & (lo[c, 2] < hi[n, 2]) & (hi[c, 2] > lo[n, 2]) & (lo[c, 1] < lo[n, 1] - .01) & (c != n)]
        x, z = np.meshgrid(np.linspace(lo[n, 0], hi[n, 0], 11)[1:-1], np.linspace(lo[n, 2], hi[n, 2], 11)[1:-1], indexing="ij")
        x, z = x.ravel()[:, None], z.ravel()[:, None]
        on = (lo[c, 0] < x) & (hi[c, 0] > x) & (lo[c, 2] < z) & (hi[c, 2] > z)
        deep = (on & (hi[c, 1] > lo[n, 1] + max(1, .5 * (hi[n, 1] - lo[n, 1])))).any(1)                       # 벽 속에 박힌 자리
        best = np.where(on, hi[c, 1], -30).max(1, initial=-30)                                               # 바로 밑 받침의 윗면
        air = ~deep & (best < lo[n, 1] - GAP)
        area = (hi[n, 0] - lo[n, 0]) * (hi[n, 2] - lo[n, 2]) / len(air)
        if air.sum() * area > 1.5 and air.sum() > SHARE * (~deep).sum():
            out.append((int(i), float(air.sum() / (~deep).sum()), float(best[air].min())))
    return out


def settle(rows):
    """바닥에 까는 금(열 금 · 달아오른 틈)을 바로 밑 돌에 붙인다. 3 넘게 떠 있으면 그 번호를 돌려준다(뺀다)"""
    lo, hi, _ = B.world_boxes(rows)
    hard = np.array([bool(r[8]) and r[7] < .9 for r in rows])
    n, out = 0, set()
    for i, r in enumerate(rows):
        if r[1] in ("열 금", "달아오른 틈") and hi[i, 1] - lo[i, 1] < 1.2:
            x, z = r[6][0], r[6][2]
            m = hard & (lo[:, 0] < x) & (hi[:, 0] > x) & (lo[:, 2] < z) & (hi[:, 2] > z) & (lo[:, 1] < hi[i, 1])
            gap = lo[i, 1] - hi[m, 1].max(initial=-30)
            if gap > 3:
                out.add(i)
            elif gap > .12:
                r[6][1], n = round(r[6][1] - gap - .05, 3), n + 1
    print("  뜬 금: 붙임 %d · 뺌 %d" % (n, len(out)))
    return out


def ground(P, voids=(), walks=()):
    """뜬 돌을 받치는 데까지 아래로 늘인다. 얇은 재 조각과, 늘이면 길을 막는 돌은 뺀다"""
    w = np.array([q for pts in walks for q in B.G.walk(pts, 2)], float).reshape(-1, 3)                        # x, z, y
    n, gone, only = 0, 0, None                                                                               # only: 둘째 바퀴부터는 고친 돌과 빠진 돌에 얹혔던 돌만 다시 본다
    for _ in range(8):
        bad = find(P.rows, voids=voids, only=only)
        drop = set()
        for i, _, y in bad:
            r = P.rows[i]
            top, M = r[6][1] + r[5][1] / 2, np.array(r[6][3:]).reshape(3, 3)
            y = max(y - 1.5, B.BED)
            ex, ez = np.abs(M[0]) @ r[5] / 2 + 5.4, np.abs(M[2]) @ r[5] / 2 + 5.4
            way = (abs(w[:, 0] - r[6][0]) < ex) & (abs(w[:, 1] - r[6][2]) < ez) & (w[:, 2] + 6 > y) & (w[:, 2] + 1.5 < top - r[5][1])
            if r[5][1] < 1.2 or abs(M[1, 1]) < .99 or way.any():
                drop.add(i)
            else:
                r[5][1], r[6][1] = round(top - y, 3), round((top + y) / 2, 3)
        only = {id(P.rows[i]) for i, _, _ in bad if i not in drop}
        if drop:
            lo, hi, _ = B.world_boxes(P.rows)
            for i in drop:
                only |= {id(P.rows[k]) for k in np.flatnonzero((lo[:, 0] < hi[i, 0]) & (hi[:, 0] > lo[i, 0]) & (lo[:, 2] < hi[i, 2]) & (hi[:, 2] > lo[i, 2]))}
        P.rows[:] = [r for i, r in enumerate(P.rows) if i not in drop]
        n += len(bad)
        gone += len(drop)
        if not bad:
            break
    drop = settle(P.rows)
    P.rows[:] = [r for i, r in enumerate(P.rows) if i not in drop]
    print("  뜬 돌 %d: 내려 세움 %d · 뺌 %d" % (n, n - gone, gone))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    rows = json.load(open(os.path.join(B.OUT, "parts.json"), encoding="utf-8"))
    bad = find(rows, sys.argv[1:])
    c = collections.defaultdict(list)
    for i, s, y in bad:
        c[rows[i][0], rows[i][1]].append((np.array(rows[i][5]), rows[i][6][:3]))
    for k, v in sorted(c.items(), key=lambda t: -len(t[1])):
        print("%5d  %-22s %-8s" % (len(v), *k), [tuple(int(a) for a in p) for _, p in v[::max(1, len(v) // 4)][:4]], "크기", v[0][0].round(1).tolist())
    print("밑이 허공인 돌 %d" % len(bad))
