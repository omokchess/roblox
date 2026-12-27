# -*- coding: utf-8 -*-
"""geo_sides.py — 길·계단 옆에 벌어진 골(길과 옆 바위 사이로 빠지는 빈 공간)을 찾는다. (2026-12-23)
  python tools/geo_build.py && python tools/geo_sides.py
사용자: "계단 사이에 빈 공간이 있어서 사이에 떨어지는 공간이 아직 있어." — geo_traps 는 '못 나오는' 곳만 보므로, 걸어 나올 수 있는 골은 여기서 잡는다.
골 = 길 가장자리에서 옆으로 REACH 안에 DROP 넘게 꺼졌다가 다시 길 높이 가까이(-UPTO)로 솟는 칸. 바깥이 트인 벼랑은 골이 아니다."""
import importlib

import numpy as np

import geo_traps as T

REACH, DROP, UPTO = 14, 1.6, 2.5
ZONES = ("geo_pilot", "geo_field", "geo_town", "geo_lake", "geo_spring", "geo_kiln", "geo_peak", "geo_detail")


def ZNAME(m):
    return m if isinstance(m, str) and not m.startswith("geo_") else importlib.import_module(m).NAME


def walks():
    return [(m, n, pts) for m in ZONES for n, pts in importlib.import_module(m).WALKS]


def liquid(rows):
    return T.raster(rows, lambda r: not r[8] and any(w in r[1] for w in T.LIQ) and min(r[5][0], r[5][2]) > 2)[0]


def find(rows, walk, top=None, liq=None):
    """[(구역, 길, x, z, 길 높이, 바닥, 옆으로 어디서, 어디까지)] : 길을 따라 1 칸마다, 양옆"""
    top = T.raster(rows, lambda r: r[8] and not r[0].startswith("지하"))[0] if top is None else top
    liq = liquid(rows) if liq is None else liq
    out, off = [], np.arange(0, REACH + 9, T.H)
    for m, n, pts in walk:
        for (x0, z0, y0), (x1, z1, y1) in zip(pts, pts[1:]):
            L = float(np.hypot(x1 - x0, z1 - z0))
            if L < 1:
                continue
            ux, uz = (x1 - x0) / L, (z1 - z0) / L
            for t in np.arange(0, L, 1.0):
                x, z, y = x0 + ux * t, z0 + uz * t, y0 + (y1 - y0) * t / L
                for s in (1, -1):
                    i, k = ((x - uz * off * s - T.X0) / T.H).astype(int), ((z + ux * off * s - T.Z0) / T.H).astype(int)
                    h = top[np.clip(i, 0, top.shape[0] - 1), np.clip(k, 0, top.shape[1] - 1)]
                    q = liq[np.clip(i, 0, top.shape[0] - 1), np.clip(k, 0, top.shape[1] - 1)]
                    if abs(h[0] - y) > 4:
                        continue                                                            # 다리 틀·아치 밑
                    low = np.flatnonzero(h[:int(REACH / T.H)] < y - DROP)
                    if not len(low):
                        continue
                    a = low[0]
                    up = np.flatnonzero(h[a:] > y - UPTO)
                    if len(up) and up[0] > 1 and up[0] * T.H <= REACH and (q[a:a + up[0]] < h[a:a + up[0]]).all():
                        out.append((m, n, x, z, y, float(h[a:a + up[0]].min()), s, off[a], off[a + up[0]], ux, uz))
    return out



def paths(walk):
    """길 가운데에서 5.5 안의 길 높이(여럿이면 낮은 것): 낮은 길을 덮지 않게"""
    other, n = np.full((int((T.X1 - T.X0) / T.H), int((T.Z1 - T.Z0) / T.H)), 1e9, np.float32), 11
    disk = np.where(np.hypot(*np.mgrid[-n:n + 1, -n:n + 1]) <= n, 0, 1e9)
    for _, _, pts in walk:
        for a, b in zip(pts, pts[1:]):
            for t in np.linspace(0, 1, max(2, int(np.hypot(b[0] - a[0], b[1] - a[1])))):
                i, k = int((a[0] + (b[0] - a[0]) * t - T.X0) / T.H), int((a[1] + (b[1] - a[1]) * t - T.Z0) / T.H)
                if n <= i < other.shape[0] - n and n <= k < other.shape[1] - n:
                    c = slice(i - n, i + n + 1), slice(k - n, k + n + 1)
                    other[c] = np.minimum(other[c], a[2] + (b[2] - a[2]) * t + disk)
    return other


def lumps(P, walk, liq, memo):
    memo[:] = [*T.raster(P.rows, lambda r: r[8] and not r[0].startswith("지하"), memo or None), len(P.rows)]
    top, more = memo[0], 0
    rest = [r for r in find(P.rows, walk, top, liq) if r[7] > 3]                                       # 모퉁이·평지 길가에 남은 골: 옆 바위와 같은 덩이로
    other = paths(walk)
    while rest:
        run = [rest.pop(0)]
        while rest and rest[0][6] == run[0][6] and rest[0][0] == run[0][0] and np.hypot(rest[0][2] - run[-1][2], rest[0][3] - run[-1][3]) < 1.6 and len(run) < 4 and abs(rest[0][7] - run[0][7]) < 3 and abs(rest[0][8] - run[0][8]) < 5:
            run.append(rest.pop(0))
        m, _, x, z, y, _, s, _, _, ux, uz = run[0]
        y = min(r[4] for r in run)
        a, b, lo = min(r[7] for r in run) - .4, max(r[8] for r in run) + 1, max(min(r[5] for r in run), y - 40)
        ox, oz = -uz * s, ux * s
        mx, mz = np.mean([r[2] for r in run]) + ox * (a + b) / 2, np.mean([r[3] for r in run]) + oz * (a + b) / 2
        q = [other[int((r[2] + ox * o + ux * w - T.X0) / T.H), int((r[3] + oz * o + uz * w - T.Z0) / T.H)] for r in run for o in np.arange(a - .5, b + .6, .5) for w in (-1.5, 0, 1.5)]
        if min(q) < y - .8:
            continue
        P.zone, P.group = ZNAME(m), "길"
        P.frames.append((np.stack([[ox, 0, oz], [0, 1, 0], np.cross([ox, 0, oz], [0, 1, 0])], 1), np.array([mx, 0, mz])))
        t = y - .15 - .35 * abs(np.sin(more * 1.7))
        P.box("길섶 덩이", (a - b) / 2, (b - a) / 2, lo - 1.5, t, -len(run) / 2 - .3, len(run) / 2 + .3, ("basaltL", "col2", "basaltM")[more % 3])
        P.pop()
        more += 1
    return more


def lift(P, first):
    """새로 깐 돌에 묻힌 등불·이정표·나무 틀을 딸린 부품과 함께 새 바닥 위로"""
    new = P.rows[first:]
    C, E = np.array([r[6][:3] for r in new]), np.array([r[5] for r in new]) / 2
    M = np.array([r[6][3:] for r in new]).reshape(-1, 3, 3)
    move = []
    for k in P.kits:
        p = np.array([k[2], k[3] + .3, k[4]])
        near = np.flatnonzero((np.abs(p - C) < E.sum(1)[:, None]).all(1))
        near = near[(np.abs(np.einsum("nji,nj->ni", M[near], p - C[near])) < E[near]).all(1)]
        tops = (C[near, 1] + E[near, 1]).tolist()
        if tops and max(tops) - k[3] > .4:
            move.append((k[2], k[4], k[3], max(tops) - k[3]))
    for x, z, y, d in {(round(x), round(z)): (x, z, y, d) for x, z, y, d in sorted(move, key=lambda t: t[3])}.values():
        for k in P.kits:
            if abs(k[2] - x) < 1.5 and abs(k[4] - z) < 1.5 and y - 1 < k[3] < y + 20:
                k[3] = round(k[3] + d, 3)
        for r in P.rows[:first]:
            if r[0].split("/")[1] in ("등불", "나무", "물건") and abs(r[6][0] - x) < 3 and abs(r[6][2] - z) < 3 and y - 2 < r[6][1] < y + 24:
                r[6][1] = round(r[6][1] + d, 3)
    return len(move)


def smooth(row, ext):
    """옆 줄보다 혼자(한두 줄만) 길게 뻗는 칸을 깎는다: 잇닿은 세 줄이 함께 닿는 데까지만. 남은 틈은 lumps 가 바위로 메운다
    (2026-12-23 사용자: "계단쪽에 몇몇 칸이 엄청 뻗대있는데 … 바로잡아줘")"""
    out = []
    for a in range(len(row)):
        best = 0
        for i in range(a - 2, a + 1):
            w = [b for b in range(i, i + 3) if 0 <= b < len(row) and np.hypot(*(row[b][0] - row[a][0])[[0, 2]]) < 9]
            best = max(best, min(ext[b] for b in w) + (2 if len(w) > 1 else -99))
        out.append(max(0, min(ext[a], best)))
    return out


def widen(P, walk):
    """계단 줄(노반·길목)마다 옆 바위에 닿을 때까지 같은 돌을 이어 깐다. 바깥이 트인 벼랑·용암·밑을 지나는 다른 길은 그대로 둔다."""
    from geo_pilot import ROWTONE
    memo = [*T.raster(P.rows, lambda r: r[8] and not r[0].startswith("지하")), len(P.rows)]
    top = memo[0].copy()
    liq, first = liquid(P.rows), len(P.rows)
    other = paths(walk)
    lanes, keep = {}, (P.zone, P.group)
    for r in list(P.rows):
        if r[1] not in ("노반", "길목") or not r[0].endswith("/길"):
            continue
        M, c = np.array(r[6][3:]).reshape(3, 3), np.array(r[6][:3])
        for ax in ((0,) if r[1] == "노반" else (0, 2)):                                       # 길목은 네 쪽 모두
            u, v = M[:, ax], M[:, 2 - ax]
            for s in (1, -1):
                n = max(1, round(r[5][2 - ax] / 3)) if r[1] == "길목" else 1
                for q in range(n):
                    d = r[5][2 - ax] / n
                    lanes.setdefault((r[0], r[1], tuple(np.round(u * s, 2)), ax), []).append((c + v * (q + .5 - n / 2) * d, u * s, v, r[5][ax] / 2, d, c[1] + r[5][1] / 2, r))
    off, made = np.arange(0, REACH + 6, T.H), 0
    for key, row in lanes.items():
        hit = []
        for c, u, v, half, d, y, r in row:
            far, low = [], []
            for w in (-.35, 0, .35):
                p = c[None] + u[None] * (half + .3 + off)[:, None] + v[None] * w * d
                i, k = np.clip(((p[:, 0] - T.X0) / T.H).astype(int), 0, top.shape[0] - 1), np.clip(((p[:, 2] - T.Z0) / T.H).astype(int), 0, top.shape[1] - 1)
                h, up = top[i, k], np.flatnonzero(top[i, k] > y - 1.2)
                e = up[0] if len(up) else len(off)
                bad = (liq[i, k][:e] > h[:e]).any() or ((other[i, k][:e] < y - .8)).any()
                far.append(-1 if bad else e if len(up) else 999)
                low.append(h[:max(1, min(e, 12))].min())
            hit.append((min(far) if -1 in far else max(far), min(low)))
        ext = []
        for a, (c, u, v, half, d, y, r) in enumerate(row):
            e, lo = hit[a]
            if e == 999:                                                                    # 기둥 사이로 트인 줄: 앞뒤 가까운 줄이 바위에 닿으면 그만큼
                near = [[hit[b][0] for b in B if 0 <= b < len(row) and np.hypot(*(row[b][0] - c)[[0, 2]]) < 14 and 0 <= hit[b][0] < 999] for B in (range(a - 1, a - 9, -1), range(a + 1, a + 9))]
                e = max(near[0][0], near[1][0]) if near[0] and near[1] else 0
            ext.append(0 if e < 1 or lo > y - 1 else e)
        ext = smooth(row, ext) if key[1] == "노반" else ext
        for a, (c, u, v, half, d, y, r) in enumerate(row):
            e, lo = ext[a], hit[a][1]
            if e < 1:
                continue
            L = e * T.H + .3 + 1.2                                                           # 바위 속으로 1.2 물린다
            mid = c + u * (half + L / 2 - .2)
            P.zone, P.group = r[0].split("/")[0], "길"
            R = np.stack([u, [0, 1, 0], np.cross(u, [0, 1, 0])], 1)
            P.frames.append((R, np.array([mid[0], 0, mid[2]])))
            P.put("노반", (L, y - max(lo, y - 40) + 1.5, d + .1), (0, (y + max(lo, y - 40) - 1.5) / 2 - .02, 0), r[4], r[3])
            n = max(1, round(L / 4.4))
            for j in range(n):                                                              # 길돌: 줄마다 조금씩 다른 너비
                g = .5 * np.sin(a * 2.1 + j)
                x0, x1 = -L / 2 + L * j / n + (g if j else .3), -L / 2 + L * (j + 1) / n + (.5 * np.sin(a * 2.1 + j + 1) if j < n - 1 else 0) - .25
                P.box("길돌", x0, x1, y - 1.1, y + .1 + .1 * ((a * 3 + j) % 4), -d / 2 + .2, d / 2 - .2, ROWTONE[(a * 2 + j + 1) % len(ROWTONE)], "Slate")
            P.pop()
            made += 1
    more = lumps(P, walk, liq, memo) + lumps(P, walk, liq, memo)
    up = lift(P, first)
    P.zone, P.group = keep
    print("  계단 넓힘: %d 줄 · 길섶 덩이 %d · 올린 물건 %d" % (made, more, up))


if __name__ == "__main__":
    import collections
    o = find(T.load("parts.json"), walks())
    c = collections.defaultdict(list)
    for r in o:
        c[r[0], r[1], r[6]].append(r)
    print("길 옆 골", len(o))
    for k, v in sorted(c.items(), key=lambda t: -len(t[1])):
        d = [r[4] - r[5] for r in v]
        print(k, len(v), "칸 · 깊이 가운데 %.0f 최대 %.0f · 옆 %.0f~%.0f" % (np.median(d), max(d), min(r[7] for r in v), max(r[8] for r in v)), "· 자리", [(round(r[2]), round(r[3])) for r in v[::max(1, len(v) // 4)]][:4])
