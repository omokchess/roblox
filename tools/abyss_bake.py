# -*- coding: utf-8 -*-
"""abyss_bake.py — 뒤집힌 대륙을 큰 메시 몇십 장으로 굽는다(2026-12-28). 사용자: "심연쪽은 건물들 내부 구현 안 하고 들어가지도 못하게 해서 최대한 최적화 하면서 · 아래로 파인 지형들 고려해서"
읽는 것 = scan_all.npy(10 칸 땅) + abyss_out/things.json(집 부품 · 나무). 내는 것 = abyss_out/land.npz(심연 좌표의 네모·세모, 빛깔별 · 2,000 칸 타일별) → models/abyss_kit.py → AbyssLand.fbx
땅은 높이 4 씩 끊은 계단 판이라 바다보다 낮은 데(사막 협곡 · 절화 · 화산 구덩이 · 수렁 자리)는 뒤집힌 바다 위로 파인 채 그대로 나온다. 집은 지붕까지 속이 찬 덩이다(못 들어간다).
  python tools/abyss_bake.py"""
import json
import math
import os
import random

import numpy as np

import continent_scan as C
import mire_abyss as A

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "abyss_out")
STEP, K, TILE = 5, 11, 180                                                   # 높이 눈금 · 땅 빛깔 수 · 타일(칸). 메시 하나가 2,048 을 넘으면 가져올 때 통째로 줄어들어 이음새가 벌어진다
HOLE = A.HOLE                                                                # 수렁에서 관측실로 가는 굴이 지나는 자리: 땅도 바다도 비운다
V = np.array((58, 44, 92.))
MAT = {80: "Grass", 81: "Sand", 83: "Snow", 85: "Ground", 84: "Ground", 57: "Sandstone", 51: "Limestone", 49: "Basalt", 32: "Wood", 33: "Wood"}


def dark(c):
    """윗세계 빛깔 → 심연 빛깔: 어둡고 보랏빛이 돈다"""
    c = np.asarray(c, float)
    g = c.mean(-1, keepdims=True)
    return (g + (c - g) * .8) * .74 * .7 + V * .3


def smooth(a, n):
    """3x3 에서 가장 많은 값(점박이를 지운다)"""
    q = np.stack([(a == k) for k in range(n)]).astype(np.uint8)
    p = np.pad(q, ((0, 0), (1, 1), (1, 1)))
    s = sum(p[:, 1 + i:p.shape[1] - 1 + i, 1 + j:p.shape[2] - 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)) + q
    return s.argmax(0)


def kmeans(x, k):
    rnd = np.random.default_rng(3)
    u, n = np.unique((x // 6).astype(int), axis=0, return_counts=True)
    u, n = u * 6. + 3, n ** .6                                               # 드문 빛깔(용암 재 · 이끼)도 살아남게
    c = u[rnd.choice(len(u), k, replace=False, p=n / n.sum())]
    for _ in range(40):
        a = ((u[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        c = np.array([np.average(u[a == i], axis=0, weights=n[a == i]) if (a == i).any() else c[i] for i in range(k)])
    return c


class Mesh:
    def __init__(self):
        self.f = {}                                                          # (타일 x, 타일 z, 빛깔) → 면(넷 · 셋째 점까지) 목록

    def add(self, x, z, col, *pts):
        """pts = 진짜 세계에서 바깥에서 볼 때 반시계. 여기서 뒤집으면 저절로 거울상이 되니 차례도 뒤집는다"""
        q = [(a, A.TOP - b, c) for a, b, c in pts][::-1]
        self.f.setdefault((int((x + 4000) // (TILE * 10)), int((z + 5000) // (TILE * 10)), col), []).append(q)


def land(m, h, col, deep):
    """h = 눈금 높이(바다 = 0), col = 빛깔 번호, deep = 옆면 빛깔"""
    NX, NZ = h.shape
    x0, z0 = C.X0, C.Z0
    key = h * 64 + col
    done = np.zeros(h.shape, bool)
    done[col < 0] = True
    for i in range(NX):
        ti = (i // TILE + 1) * TILE
        for j in np.flatnonzero(~done[i]):
            if done[i, j]:
                continue
            k, e, f = key[i, j], j + 1, i + 1
            tj = min(NZ, (j // TILE + 1) * TILE)
            while e < tj and key[i, e] == k and not done[i, e]:
                e += 1
            while f < min(NX, ti) and (key[f, j:e] == k).all() and not done[f, j:e].any():
                f += 1
            done[i:f, j:e] = True
            y, xa, xb, za, zb = h[i, j] * STEP, x0 + i * 10, x0 + f * 10, z0 + j * 10, z0 + e * 10
            m.add(xa, za, col[i, j], (xa, y, za), (xa, y, zb), (xb, y, zb), (xb, y, za))
    for ax in (0, 1):                                                        # 옆면: 같은 높이 짝이 이어지는 만큼 한 장
        H, S = (h, col) if ax == 0 else (h.T, col.T)
        for i in range(H.shape[0] - 1):
            a, b, ca, cb = H[i], H[i + 1], S[i], S[i + 1]
            j = 0
            idx = np.flatnonzero((a != b) & (ca >= 0) & (cb >= 0))
            last = -1
            for j in idx:
                if j < last:
                    continue
                e = j + 1
                up = a[j] > b[j]
                c = deep[(ca if up else cb)[j]]
                while e < len(a) and e % TILE and a[e] == a[j] and b[e] == b[j] and ca[e] >= 0 and cb[e] >= 0 and deep[(ca if up else cb)[e]] == c:
                    e += 1
                last = e
                lo, hi, p = min(a[j], b[j]) * STEP, max(a[j], b[j]) * STEP, (i + 1) * 10
                q0, q1 = j * 10, e * 10
                P = [(p, lo, q0), (p, hi, q0), (p, hi, q1), (p, lo, q1)]     # +축 쪽을 보는 면
                if not up:
                    P.reverse()
                if ax == 0:
                    m.add(x0 + p - 5, z0 + q0, c, *((x0 + u, y, z0 + w) for u, y, w in P))
                else:
                    m.add(x0 + q0, z0 + p - 5, c, *((x0 + w, y, z0 + u) for u, y, w in P[::-1]))


def boxes(m, rows, pick):
    for r in rows:
        v = [float(q) for q in r.split()]
        s, neon, p, R = np.array(v[:3]) / 2, v[6], np.array(v[7:10]), np.array(v[10:]).reshape(3, 3)
        if inside(p[0], p[2]):
            continue
        c = "Lava" if neon else pick(v[3:6])
        for ax in range(3):
            for sg in (-1, 1):
                n = R[:, ax] * sg
                if n[1] < -.8:                                               # 밑면은 안 보인다
                    continue
                u, w = R[:, (ax + 1) % 3] * s[(ax + 1) % 3], R[:, (ax + 2) % 3] * s[(ax + 2) % 3]
                o = p + n * s[ax]
                q = [o - u - w, o + u - w, o + u + w, o - u + w]
                m.add(p[0], p[2], c, *(q if sg > 0 else q[::-1]))


def cone(m, at, c, r0, y0, r1, y1, n, rnd, lean=(0, 0)):
    a0 = rnd.random() * 6
    ring = [(math.cos(a0 + i * 2 * math.pi / n), math.sin(a0 + i * 2 * math.pi / n), 1 + rnd.uniform(-.2, .2)) for i in range(n)]
    lo = [(at[0] + x * r0 * k, y0 - r0 * .12 * (k - 1) * 4, at[2] + z * r0 * k) for x, z, k in ring]
    hi = [(at[0] + lean[0] + x * r1 * k, y1, at[2] + lean[1] + z * r1 * k) for x, z, k in ring]
    for i in range(n):
        j = (i + 1) % n
        if r1 < .3:
            m.add(at[0], at[2], c, lo[j], lo[i], (at[0] + lean[0], y1, at[2] + lean[1]))
        else:
            m.add(at[0], at[2], c, lo[j], lo[i], hi[i], hi[j])
    return hi


def trees(m, rows, pick):
    """나무는 가까이 갈 일이 없으니 세모 몇십 개짜리 모양만: 바늘잎 = 층진 치마 넷, 넓은잎 = 겹친 잎덩이 셋, 야자 = 늘어진 잎 여덟, 마른 나무 = 가지"""
    for i, r in enumerate(rows):
        n, *v = r.split()
        x, y, z, sx, sy, sz, *rgb = map(float, v)
        if inside(x, z):
            continue
        rnd, c, d, R = random.Random(i), pick(rgb), pick([q * .72 for q in rgb]), (sx + sz) / 4
        at = (x, y, z)
        cone(m, at, "Trunk", sy * .045, y - 2, sy * .02, y + sy * .75, 5, rnd)
        if "Pine" in n:
            for k in range(4):
                cone(m, at, (d, c)[k % 2], R * (1 - k * .2), y + sy * (.16 + k * .2), 0, y + sy * (.5 + k * .167), 7, rnd)
        elif "Palm" in n:
            for k in range(8):
                a = k * math.pi / 4 + rnd.random() * .3
                u, w, p = math.cos(a), math.sin(a), [(R * .1, 1.0), (R * .55, 1.04), (R, .78)]
                for (r0, h0), (r1, h1) in zip(p, p[1:]):
                    q = [(x + u * r0 - w * 1.2, y + sy * h0, z + w * r0 + u * 1.2), (x + u * r0 + w * 1.2, y + sy * h0, z + w * r0 - u * 1.2), (x + u * r1, y + sy * h1, z + w * r1)]
                    m.add(x, z, c, *q)
        elif "Dead" in n:
            for k in range(5):
                a, h0 = k * 2.4, y + sy * (.35 + k * .1)
                cone(m, (x, 0, z), "Trunk", sy * .02, h0, 0, h0 + sy * .3, 4, rnd, (math.cos(a) * R * .8, math.sin(a) * R * .8))
        else:
            for k, (rr, y0, y1, o) in enumerate(((.95, .34, .74, 0), (.62, .55, .98, .3), (.55, .48, .86, .45))):
                a = rnd.random() * 6
                p = (x + math.cos(a) * R * o, 0, z + math.sin(a) * R * o)
                ym = y + sy * (y0 + (y1 - y0) * .55)
                cone(m, p, d, R * rr * .55, y + sy * y0, R * rr, ym, 7, rnd)
                cone(m, p, c, R * rr, ym, 0, y + sy * y1, 7, rnd)


def inside(x, z):
    return HOLE[0] < x < HOLE[1] and HOLE[2] < z < HOLE[3]


def main():
    a, d = C.load("all"), json.load(open(os.path.join(OUT, "things.json"), encoding="utf-8"))
    y = a["y"].copy()
    wet = y < -230                                                           # 바다 · 승강기 구멍
    y[wet] = 0
    p = np.pad(y, 1, mode="edge")                                            # 3x3 가운뎃값: 잔돌은 지우고 벼랑 모서리는 남긴다
    y = np.where(wet, 0, np.sort(np.stack([p[1 + i:p.shape[0] - 1 + i, 1 + j:p.shape[1] - 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)]), 0)[4])
    h = np.floor(y / STEP).astype(int)
    h[(h == 0) & ~wet] = 1                                                   # 물가 땅은 바다 위로
    x = dark(a["c"][~wet])
    cen = kmeans(x, K)
    lab = np.full(h.shape, K)
    lab[~wet] = np.concatenate([((q[:, None] - cen[None]) ** 2).sum(-1).argmin(1) for q in np.array_split(x, 40)])
    lab = np.where(wet, K, smooth(smooth(lab, K + 1), K + 1))
    X, Z = np.meshgrid(C.X0 + 10 * np.arange(C.NX) + 5, C.Z0 + 10 * np.arange(C.NZ) + 5, indexing="ij")
    lab[(X > HOLE[0]) & (X < HOLE[1]) & (Z > HOLE[2]) & (Z < HOLE[3])] = -1
    deep = [int((((cen * [1, 1, 1] - c * .74) ** 2).sum(-1) + np.where(np.arange(K) == i, 0, 60)).argmin()) for i, c in enumerate(cen)] + [K]
    name = lambda c: c if isinstance(c, str) else "Sea" if c == K else "Land" + chr(65 + c)                    # noqa: E731
    pick = lambda rgb: int(((cen - dark(rgb)) ** 2).sum(-1).argmin())                                          # noqa: E731
    m = Mesh()
    land(m, h, lab, deep)
    n0 = sum(len(q) - 2 for v in m.f.values() for q in v)
    boxes(m, d["parts"], pick)
    n1 = sum(len(q) - 2 for v in m.f.values() for q in v)
    trees(m, d["trees"], pick)
    n2 = sum(len(q) - 2 for v in m.f.values() for q in v)
    print("세모: 땅 %d · 집 %d · 나무 %d" % (n0, n1 - n0, n2 - n1), "· 메시", len(m.f))
    skin = {}
    for i, c in enumerate(cen):
        ms = np.unique(a["m"][lab == i], return_counts=True)
        skin[name(i)] = ([int(round(v)) for v in c], MAT.get(int(ms[0][ms[1].argmax()]), "Slate") if len(ms[0]) else "Slate")
    skin["Sea"] = (list(A.VOID[0]), "Neon")
    skin["Trunk"], skin["Lava"] = ([50, 42, 58], "Wood"), ([150, 84, 226], "Neon")
    json.dump(dict(size=TILE * 10, skin=skin, tiles=[[tx, tz, name(c), [[[round(float(v), 2) for v in p] for p in q] for q in f]] for (tx, tz, c), f in m.f.items()]), open(os.path.join(OUT, "land.json"), "w"), separators=(",", ":"))


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    main()
