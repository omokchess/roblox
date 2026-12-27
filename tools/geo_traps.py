# -*- coding: utf-8 -*-
"""geo_traps.py — 걸어가다 떨어지면 못 나오는 틈(뒤주)을 찾는다. 스튜디오 없이 geo_out/parts.json 만 본다. (2026-12-23)
  python tools/geo_build.py && python tools/geo_traps.py [그림.png]     → 틈마다 자리·깊이·넓이. 0 이어야 한다.
위에서 내려다본 높이 지도(0.5 칸) → 몸이 들어가는 폭(1.5)만 남김 → 길에서 갈 수 있는 칸 중 다시 길로 못 나오는 칸 = 틈.
오르기는 점프 6.2 까지, 내려가기는 자유. 용암(되돌려 보냄)·물(헤엄)은 뺀다. 지붕 밑은 안 본다(실내는 geo_walk.py)."""
import json
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("GEO_DATA") or os.path.join(HERE, "geo_out")
H, UP = .5, 6.2
X0, X1, Z0, Z1 = -2520, -380, -5290, -2020                                                 # 섬 전체(큰산까지)
SEA = -3.0                                                                                   # 물 y -4, 헤엄치면 가슴께
ROCK = {"기둥", "굵은 기둥", "바위", "땅", "덩이", "덩이_재", "재", "바위턱", "바위윗판", "판", "노반"}
LIQ = ("용암", "물", "바다", "온천", "못물")


def load(n):
    return json.load(open(os.path.join(OUT, n), encoding="utf-8"))


def raster(rows, pick, old=None):
    """칸마다 가장 높은 윗면 높이와 그 부품 번호(세로 광선 × 기울어진 상자, 정확)."""
    nx, nz = int((X1 - X0) / H), int((Z1 - Z0) / H)
    top, who = old[:2] if old else (np.full((nx, nz), -999, np.float32), np.full((nx, nz), -1, np.int32))
    for i, r in enumerate(rows):
        if (old and i < old[2]) or not pick(r):
            continue
        c, M, e = np.array(r[6][:3]), np.array(r[6][3:]).reshape(3, 3), np.array(r[5]) / 2
        if r[2] == "Cylinder" and abs(M[1, 0]) > .99:                                       # 누운 축 = 세워 놓은 원기둥
            c0, c1, rad = c[0], c[2], min(e[1], e[2])
        else:
            rad = None
        a = np.abs(M) @ e
        i0, i1 = max(0, int((c[0] - a[0] - X0) / H)), min(nx, int((c[0] + a[0] - X0) / H) + 1)
        k0, k1 = max(0, int((c[2] - a[2] - Z0) / H)), min(nz, int((c[2] + a[2] - Z0) / H) + 1)
        if i0 >= i1 or k0 >= k1:
            continue
        x, z = np.meshgrid(X0 + (np.arange(i0, i1) + .5) * H - c[0], Z0 + (np.arange(k0, k1) + .5) * H - c[2], indexing="ij")
        # 지역 좌표 = Mᵀ(p) ; 세로로 t 만큼: Mᵀ(x, t, z) = A + t·B
        hi, lo = np.full(x.shape, 1e9), np.full(x.shape, -1e9)
        for ax in range(3):
            A, B = M[0, ax] * x + M[2, ax] * z, M[1, ax]
            if abs(B) < 1e-6:
                hi = np.where(np.abs(A) > e[ax], -1e9, hi)
            else:
                p, q = (e[ax] - A) / B, (-e[ax] - A) / B
                hi, lo = np.minimum(hi, np.maximum(p, q)), np.maximum(lo, np.minimum(p, q))
        ok = hi >= lo
        if rad is not None:
            ok &= x * x + z * z <= rad * rad
        y = np.where(ok, c[1] + hi, -999).astype(np.float32)
        t = top[i0:i1, k0:k1]
        m = y > t
        t[m] = y[m]
        who[i0:i1, k0:k1][m] = i
    return top, who


def grow(a, thin=False):
    """몸 폭 1.5: 이웃 3×3 의 최대 높이에 선다. thin = 옆으로 선 몸(폭 1.0)."""
    b = a.copy()
    for ax in (0, 1):
        c = b.copy()
        for s in (1,) if thin else (1, -1):
            np.maximum(c, np.roll(b, s, ax), out=c)
        b = c
    return b


def flood(h, seed, back):
    """back=False: seed 에서 갈 수 있는 칸. True: seed 로 갈 수 있는 칸."""
    seen, f = seed.copy(), np.flatnonzero(seed)
    nz, hh, ss = h.shape[1], h.ravel(), seen.ravel()
    if len(f):                                                                              # 둘레가 다 찬 칸은 퍼질 데가 없다
        pad = np.pad(seen, 1, constant_values=True)
        f = np.flatnonzero(seen & ~(pad[2:, 1:-1] & pad[:-2, 1:-1] & pad[1:-1, 2:] & pad[1:-1, :-2]))
    while len(f):
        nxt = []
        for d in (1, -1, nz, -nz):
            g = f + d
            ok = (g >= 0) & (g < hh.size)
            g, s = g[ok], f[ok]
            rise = (hh[s] - hh[g]) if back else (hh[g] - hh[s])
            g = g[(rise <= UP) & (hh[g] > -900) & ~ss[g]]
            ss[g] = True
            nxt.append(g)
        f = np.concatenate(nxt)
    return ss.reshape(h.shape)


def label(m):
    """붙은 칸끼리 묶는다."""
    left, out = set(np.flatnonzero(m).tolist()), []
    nz = m.shape[1]
    while left:
        st, g = [left.pop()], []
        while st:
            a = st.pop()
            g.append(a)
            for d in (1, -1, nz, -nz, nz + 1, nz - 1, 1 - nz, -nz - 1):
                if a + d in left:
                    left.remove(a + d)
                    st.append(a + d)
        out.append(np.array(g))
    return out


def find(rows, views, voids=(), walks=(), memo=None, thin=False):
    """[(칸 묶음, x, z, 바닥 y, 둘레 y, 넓이)], 높이 지도, 부품 번호"""
    memo = {} if memo is None else memo                                                     # 다음 바퀴엔 더해진 부품만 다시 그린다
    top, who = raster(rows, lambda r: r[8] and not r[0].startswith("지하"), memo.get("top"))
    memo["top"] = (top, who, len(rows))
    if "liq" not in memo:
        memo["liq"] = raster(rows, lambda r: not r[8] and any(w in r[1] for w in LIQ) and min(r[5][0], r[5][2]) > 2)[0]
    liq = memo["liq"]
    h = grow(np.maximum(top, SEA), thin)                                                            # 바다 = 헤엄치는 바닥
    seed = np.zeros(h.shape, bool)
    for v in views:
        i, k = int((v[1] - X0) / H), int((v[2] - Z0) / H)
        if 0 <= i < h.shape[0] and 0 <= k < h.shape[1] and abs(h[i, k] - v[3]) < 3:
            seed[i, k] = True
    ph = np.full(h.shape, 1e9, np.float32)                                                  # 길 둘레 6 안의 길 높이
    path = np.zeros(h.shape, bool)                                                          # 정해 둔 길(다리 틀·사다리로 잇는 곳 포함)은 언제나 길
    for pts, deep in walks:                                                                 # deep = 지하 길: 땅 위로 나온 높이만
        for a, b in zip(pts, pts[1:]):
            n = max(2, int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 2))
            for t in np.linspace(0, 1, n):
                i, k = int((a[0] + (b[0] - a[0]) * t - X0) / H), int((a[1] + (b[1] - a[1]) * t - Z0) / H)
                if not (0 <= i < h.shape[0] and 0 <= k < h.shape[1]):                       # 지도 밖(음수 자르기는 지도 전체가 된다)
                    continue
                c = slice(max(0, i - 6), i + 7), slice(max(0, k - 6), k + 7)
                b13 = slice(max(0, i - 13), i + 14), slice(max(0, k - 13), k + 14)
                y = a[2] + (b[2] - a[2]) * t
                ph[b13] = np.where(np.abs(h[b13] - y) < 40, np.minimum(ph[b13], y), ph[b13])
                path[c] |= np.abs(h[c] - (a[2] + (b[2] - a[2]) * t)) < 3 if deep else True
    seed |= (path | (np.abs(h - ph) < 3)) & (h > -900)                                       # 아치 밑 길 옆 바닥도 길
    memo["ph"] = ph
    warm = memo.get("good") if memo.get("mode") == thin else None                            # 메우는 바퀴에선 안 바뀐 좋은 땅에서 이어 퍼진다
    start = seed | (warm & (h == memo["h"])) if warm is not None else seed
    go = flood(h, start, False)
    home = flood(h, start, True)
    memo.update(good=go & home, h=h, mode=thin, warm=warm is not None)
    bad = go & ~home & (liq < h + 1)
    for x0, x1, z0, z1, lo, up in voids:                                                    # 지하로 내려가는 구멍(승강기·불기둥)과 바닥이 보이는 굴뚝은 뺀다
        c = slice(max(0, int((x0 - X0) / H)), max(0, int((x1 - X0) / H) + 1)), slice(max(0, int((z0 - Z0) / H)), max(0, int((z1 - Z0) / H) + 1))
        bad[c] &= (top[c] > -900) & ~((top[c] > lo - 3) & (top[c] < up - 8))
    out = []
    for g in label(bad):
        i, k = np.unravel_index(g, h.shape)
        rim = h[max(0, i.min() - 2):i.max() + 3, max(0, k.min() - 2):k.max() + 3]
        out.append((g, X0 + i.mean() * H, Z0 + k.mean() * H, float(np.median(h.ravel()[g])), float(np.median(rim[go[max(0, i.min() - 2):i.max() + 3, max(0, k.min() - 2):k.max() + 3]])), len(g) * H * H))
    return out, h, who, go, home, seed


def seal(P, views, voids=(), walks=(), rounds=8, thin=False, memo=None):
    """틈을 옆 바위와 같은 돌기둥으로 메운다(P.rows 에 더함). 손댈 수 없이 남은 것을 돌려준다."""
    rnd, zone, memo = random.Random(7), P.zone, {} if memo is None else memo
    for n in range(rounds):
        out, h, who, go, home, _ = find(P.rows, views, voids, walks, memo, thin)
        if not out and memo["warm"]:                                                        # 끝났으면 처음부터 한 번 더 재서 확인
            memo["good"] = None
            out, h, who, go, home, _ = find(P.rows, views, voids, walks, memo, thin)
        added = 0
        for g, *_ in out:
            m = np.zeros(h.shape, bool)
            m.ravel()[g] = True
            i, k = np.unravel_index(g, h.shape)
            i0, i1, k0, k1 = max(2, i.min() - 3), i.max() + 4, max(2, k.min() - 3), k.max() + 4
            c, hh, ww = m[i0:i1, k0:k1], h[i0:i1, k0:k1], who[i0:i1, k0:k1]
            wide = grow(c.astype(np.float32)) > 0
            ring = wide & ~c & home[i0:i1, k0:k1]
            if not ring.any() and n > 1:
                ring = wide & ~c & (hh > -900)
            if not ring.any():
                continue                                                                    # 아직 길에 안 닿음: 다음 바퀴에
            L = float(hh[ring].min())
            if n > 1:                                                                       # 모서리로만 길에 닿은 자리: 둘레 높이까지 올린다
                L = max(L, min(L + 1.2 * n, float(np.median(hh[wide & ~c & (hh > -900)]))))           # 조금씩(길가에 담이 서지 않게)
            L = min(L, float(memo["ph"][i0:i1, k0:k1][wide].min()) + .3)
            rim = grow(wide.astype(np.float32)) > 0
            near = [P.rows[a] for a in ww[rim & ~c & (ww >= 0)]] or [P.rows[ww.max()]]
            rock = [r for r in near if r[1] in ROCK] or near
            body = max(rock, key=lambda r: (r[3] != "Sand", r[5][1]))
            cap = next((r for r in rock if r[3] == "Sand" and r[5][1] < 3), None)
            P.zone = body[0].split("/")[0]
            P.group = "틈메움"
            left, step = wide.copy(), 18
            while left.any():
                a, b = np.argwhere(left)[0]
                w = 1
                while w < step and b + w < left.shape[1] and left[a, b + w]:
                    w += 1
                d = 1
                while d < step and a + d < left.shape[0] and left[a + d, b:b + w].all():
                    d += 1
                left[a:a + d, b:b + w] = False
                x0, z0 = X0 + (i0 + a) * H - .06 * rnd.random(), Z0 + (k0 + b) * H - .06 * rnd.random()
                x1, z1 = X0 + (i0 + a + d) * H + .06 * rnd.random(), Z0 + (k0 + b + w) * H + .06 * rnd.random()
                y1 = L - (.15 + .5 * rnd.random() if len(g) < 240 else .4 + 2.2 * rnd.random())
                y0 = max(-28.0, min(float(memo["top"][0][i0:i1, k0:k1][a:a + d, b:b + w].min()), y1 - 3) - 1.5)                    # 몸 폭으로 넓힌 높이가 아니라 진짜 바닥부터(뜬 돌이 안 생기게)
                P.box("틈메움", x0, x1, y0, y1 - (.6 if cap else 0), z0, z1, tuple(body[4]), body[3])
                if cap:
                    P.box("틈메움_재", x0 - .15, x1 + .15, y1 - .6, y1, z0 - .15, z1 + .15, tuple(cap[4]), "Sand")
                added += 1
        print("  틈 메우기%s %d바퀴: 틈 %d 곳, 기둥 %d" % ("(좁은 틈)" if thin else "", n + 1, len(out), added), flush=True)
        if not added:
            break
    P.zone = zone
    return out if thin else seal(P, views, voids, walks, rounds, True, memo)


if __name__ == "__main__":
    rows = load("parts.json")
    out, h, who, go, home, seed = find(rows, load("views.json"))
    print("출발점 %d · 갈 수 있는 땅 %.0f · 틈 %d 곳(넓이 합 %.0f)" % (seed.sum(), go.sum() * H * H, len(out), sum(o[5] for o in out)))
    for g, x, z, y, r, a in sorted(out, key=lambda o: -o[5])[:40]:
        w = who.ravel()[g]
        print("  (%.0f, %.0f) 바닥 %.1f 둘레 %.1f 넓이 %.1f — %s" % (x, z, y, r, a, rows[w[w >= 0][0]][0] + "/" + rows[w[w >= 0][0]][1] if (w >= 0).any() else "?"))
    if len(sys.argv) > 1:
        from PIL import Image
        v = np.clip((h + 100) / 320, 0, 1) * 200
        im = np.stack([v, v, v], -1).astype(np.uint8)
        im[~go] //= 2
        for g, *_ in out:
            i, k = np.unravel_index(g, h.shape)
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    im[np.clip(i + a, 0, h.shape[0] - 1), np.clip(k + b, 0, h.shape[1] - 1)] = (255, 40, 30)
        Image.fromarray(im.transpose(1, 0, 2)).resize((im.shape[0] // 2, im.shape[1] // 2)).save(sys.argv[1])
