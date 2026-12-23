# -*- coding: utf-8 -*-
"""geo_float.py — 아무 데도 닿지 않고 떠 있는 부품을 찾는다. (2026-12-23 사용자: "공중에 떠있는 돌들이 등반길에 좀 있어", "촛불은 떠있어")
  python tools/geo_build.py && python tools/geo_float.py [구역 이름 …]
부품끼리 닿으면(돌린 상자끼리 GAP 안) 한 덩어리로 묶는다. 가장 큰 덩어리(섬)에 이어지지 않은 것 = 떠 있는 것.
빛·김처럼 안 보이는 것(투명 1)은 빼고, 틀(kits)은 겉 상자를 몰라 놓인 자리에 5 크기 상자로 친다(틀에 매달린 부품을 떠 있다고 하지 않게)."""
import collections
import json
import os
import sys

import numpy as np

GAP, CELL = .35, 24
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("GEO_DATA", os.path.join(HERE, "geo_out"))


def touch(a, b):
    """돌린 상자 둘이 GAP 안에서 만나는가(분리축)"""
    (ca, A, ea), (cb, B, eb) = a, b
    R, t = A.T @ B, A.T @ (cb - ca)
    Q = np.abs(R) + 1e-6
    if (np.abs(t) > ea + Q @ eb).any() or (np.abs(R.T @ t) > eb + Q.T @ ea).any():
        return False
    for i in range(3):
        for j in range(3):
            u, v, p, q = (i + 1) % 3, (i + 2) % 3, (j + 1) % 3, (j + 2) % 3
            if abs(t[v] * R[u, j] - t[u] * R[v, j]) > ea[u] * Q[v, j] + ea[v] * Q[u, j] + eb[p] * Q[i, q] + eb[q] * Q[i, p] + .05:
                return False
    return True


def main():
    rows = json.load(open(os.path.join(DATA, "parts.json"), encoding="utf-8"))
    rows = rows["parts"] if isinstance(rows, dict) else rows
    kits = json.load(open(os.path.join(DATA, "kits.json"), encoding="utf-8"))
    kits = kits["kits"] if isinstance(kits, dict) else kits
    box, name = [], []
    for r in rows:
        if r[7] >= .95:
            continue
        box.append((np.array(r[6][:3]), np.array(r[6][3:]).reshape(3, 3), np.array(r[5]) / 2 + GAP / 2))
        name.append((r[0], r[1]))
    for k in kits:
        s = k[6] if len(k) > 6 and isinstance(k[6], (int, float)) else 1
        box.append((np.array([k[2], k[3] + 2, k[4]], float), np.eye(3), np.full(3, 2.6 * max(1, s))))
        name.append((k[0], "틀 " + k[1]))
    ext = np.array([np.abs(M) @ e for _, M, e in box])
    cen = np.array([c for c, _, _ in box])
    lo, hi = cen - ext, cen + ext
    up = list(range(len(box)))

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    grid = collections.defaultdict(list)
    big = np.flatnonzero((ext.max(1) > 60))
    small = np.flatnonzero((ext.max(1) <= 60))
    for i in small:
        a, b = np.floor(lo[i] / CELL).astype(int), np.floor(hi[i] / CELL).astype(int)
        for c in np.ndindex(*(b - a + 1)):
            grid[tuple(a + c)].append(i)
    for g in [*grid.values()]:
        g = np.array(g)
        for n, i in enumerate(g[:-1]):
            o = g[n + 1:]
            for j in o[((lo[i] <= hi[o]) & (lo[o] <= hi[i])).all(1)]:
                if root(i) != root(j) and touch(box[i], box[j]):
                    up[root(i)] = root(j)
    for i in big:
        for j in np.flatnonzero(((lo[i] <= hi) & (lo <= hi[i])).all(1)):
            if root(i) != root(j) and touch(box[i], box[j]):
                up[root(i)] = root(j)
    c = collections.defaultdict(list)
    for i in range(len(box)):
        c[root(i)].append(i)
    order = sorted(c.values(), key=len, reverse=True)
    want = sys.argv[1:]
    bad = [g for g in order[1:] if not all(name[i][1].startswith("틀 ") for i in g) and (not want or any(name[g[0]][0].startswith(w) for w in want))]
    print("덩어리 %d · 섬 %d 부품 · 떠 있는 무리 %d" % (len(order), len(order[0]), len(bad)))
    tally = collections.Counter()
    seen = {}
    for g in bad:
        k = (name[g[0]][0], " · ".join(sorted({name[i][1] for i in g})[:4]))
        tally[k] += 1
        seen.setdefault(k, []).append("(%d, %d, %d)" % tuple(cen[g].mean(0)))
    for k, n in tally.most_common():
        print("%4d  %-28s %s  %s" % (n, k[0], k[1], " ".join(seen[k][:4])))
    return len(bad)


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
