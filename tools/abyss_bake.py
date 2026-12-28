# -*- coding: utf-8 -*-
"""abyss_bake.py — 뒤집힌 대륙을 굽는다(2026-12-29 3판). 사용자: "위쪽 맵 복사가 제대로 안됐어. 완벽하게 똑같이 복사하고, 건물 안에 인테리어만 안 하는거야."
2판(10 칸 격자로 뭉갠 계단 땅)을 버리고, abyss_scan.py 가 읽은 부품을 제 모양·제 빛깔·제 재질 그대로 높이만 뒤집어 굽는다. 빛깔은 꼭짓점에 칠해 재질 하나·타일 하나에 메시 몇 장이면 된다.
안 보이는 면(다른 부품에 덮인 면 · 밑면)은 버린다. 바다는 continent_scan(scan_all.npy)이 바다라고 한 칸만 → 사막 협곡·절화처럼 바다보다 낮은 데는 그대로 파여 보인다.
  python tools/abyss_bake.py     → abyss_out/land.npz → models/abyss_kit.py"""
import os

import numpy as np

import continent_scan as C
import mire_abyss as A

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "abyss_out")
TILE = 1700                                                                  # 부품이 200 까지 삐져나와도 메시 하나가 2,048 을 안 넘게(넘으면 가져올 때 줄어든다)
V = np.array((58, 44, 92.))
HOLE = A.HOLE                                                                # 수렁에서 관측실로 가는 굴이 지나는 자리


def shade(c):
    """윗세계 빛깔 그대로, 살짝만 어둡게"""
    return np.clip(np.asarray(c, float) * .82 * .93 + V * .07, 0, 255)


def shapes():
    """모양마다 면 목록(넷째 점 = 셋째 점이면 세모). 1x1x1 상자 기준"""
    h = .5
    P = {}
    q = []
    for ax in range(3):
        for s in (-h, h):
            f = []
            for u, w in ((-h, -h), (h, -h), (h, h), (-h, h)):
                v = [0, 0, 0]
                v[ax], v[(ax + 1) % 3], v[(ax + 2) % 3] = s, u, w
                f.append(v)
            q.append(f)
    P[0] = q
    n = 12
    c = [(np.cos(2 * np.pi * i / n) * h, np.sin(2 * np.pi * i / n) * h) for i in range(n)]
    P[1] = [[(-h, *c[i]), (-h, *c[i - 1]), (h, *c[i - 1]), (h, *c[i])] for i in range(n)] + [[(s, *c[0]), (s, *c[i]), (s, *c[i + 1]), (s, *c[min(i + 2, n - 1)])] for s in (-h, h) for i in range(1, n - 1, 2)]
    m, k = 10, 5
    b = lambda i, j: (np.cos(2 * np.pi * i / m) * np.sin(np.pi * j / k) * h, np.cos(np.pi * j / k) * h, np.sin(2 * np.pi * i / m) * np.sin(np.pi * j / k) * h)      # noqa: E731
    P[2] = [[b(i, j), b(i + 1, j), b(i + 1, j + 1), b(i, j + 1)] for i in range(m) for j in range(k)]
    a, d = (-h, -h, -h), (h, -h, -h)
    e, f, g, i = (-h, -h, h), (h, -h, h), (-h, h, h), (h, h, h)
    P[3] = [[e, f, i, g], [a, d, i, g], [a, e, g, g], [d, f, i, i], [a, d, f, e]]
    t = (h, h, -h)                                                           # 모서리 쐐기: 꼭대기 하나
    P[4] = [[a, d, t, t], [d, f, t, t], [f, e, t, t], [e, a, t, t], [a, d, f, e]]
    return {k: np.array(v, float) for k, v in P.items()}


def rot(ax, th):
    c, s = np.cos(th), np.sin(th)
    x, y, z = ax.T
    k = 1 - c
    return np.stack([c + x * x * k, x * y * k - z * s, x * z * k + y * s, y * x * k + z * s, c + y * y * k, y * z * k - x * s, z * x * k - y * s, z * y * k + x * s, c + z * z * k], -1).reshape(-1, 3, 3)


def covered(pts, own, P, S, R, ok, cell=24):
    """점마다: 저 말고 다른 덩이 속에 들었나. ok = 가릴 수 있는 덩이(상자)"""
    e = (np.abs(R) * S[:, None]).sum(-1) / 2
    lo, hi = np.floor((P - e)[:, [0, 2]] / cell).astype(int), np.floor((P + e)[:, [0, 2]] / cell).astype(int)
    W = 1 << 14
    n = (hi - lo + 1).prod(1) * ok
    big = np.repeat(np.arange(len(P)), n)
    k = np.arange(len(big)) - np.repeat(np.concatenate([[0], np.cumsum(n)[:-1]]), n)
    nz = (hi - lo + 1)[big, 1]
    key = (lo[big, 0] + k // nz + 4096) * W + lo[big, 1] + k % nz + 4096
    o = np.argsort(key, kind="stable")
    key, big = key[o], big[o]
    out = np.zeros(len(pts), bool)
    q = (np.floor(pts[:, 0] / cell).astype(int) + 4096) * W + np.floor(pts[:, 2] / cell).astype(int) + 4096
    a, b = np.searchsorted(key, q), np.searchsorted(key, q, "right")
    top, bot = P[:, 1] + e[:, 1], P[:, 1] - e[:, 1]
    for i in range(0, len(pts), 200000):
        sl = np.arange(i, min(len(pts), i + 200000))
        m = b[sl] - a[sl]
        ip = np.repeat(sl, m)
        j = big[np.repeat(a[sl], m) + np.arange(len(ip)) - np.repeat(np.concatenate([[0], np.cumsum(m)[:-1]]), m)]
        g = (own[ip] != j) & (pts[ip, 1] < top[j]) & (pts[ip, 1] > bot[j])
        ip, j = ip[g], j[g]
        d = np.einsum("nij,ni->nj", R[j], pts[ip] - P[j])
        out[ip[(np.abs(d) <= S[j] / 2 + .02).all(1)]] = True
    return out


def join(Q, n, col, mat, tile, q=14, snap=.3):
    """한 평면에 나란한 네모(같은 재질 · 비슷한 빛깔)를 이어 붙인다. 돌려주는 값 = 남는 줄과 새 네모·빛깔. 겹친 채 이어진 것도 붙인다(겹친 면은 겉모습이 같다)"""
    ax = np.abs(n).argmax(1)
    ok = (np.abs(n).max(1) > .9999)
    sg = np.sign(n[np.arange(len(n)), ax]).astype(int)
    lo, hi = Q.min(1), Q.max(1)
    e = (hi - lo) / 2
    c = (hi + lo) / 2                                                         # 축에 나란한 네모인가: 네 점이 다 상자 귀퉁이
    ok &= (np.abs(np.abs(Q - c[:, None]) - e[:, None]) < .02).all((1, 2))
    i0 = np.flatnonzero(ok)
    U, W = np.array((1, 2, 0)), np.array((2, 0, 1))
    r = np.arange(len(i0))
    A, a = ax[i0], sg[i0]
    pl = lo[i0, A]
    b = np.stack([lo[i0][r, U[A]], hi[i0][r, U[A]], lo[i0][r, W[A]], hi[i0][r, W[A]]], 1)
    cc, ar = col[i0].copy(), ((b[:, 1] - b[:, 0]) * (b[:, 3] - b[:, 2]))
    kc = np.round(col[i0] / q).astype(int)
    k = np.stack([A, a, mat[i0], tile[i0, 0], tile[i0, 1], kc[:, 0], kc[:, 1], kc[:, 2], np.round(pl / snap).astype(int)], 1)
    k = np.unique(k, axis=0, return_inverse=True)[1].ravel()
    live = i0
    n0 = len(live)
    for step in range(12):
        m0 = len(k)
        for u, w in ((0, 2), (2, 0)):                                         # w 폭이 같은 것끼리 u 로 잇는다
            g = np.stack([k, np.round(b[:, w] * 10).astype(int), np.round(b[:, w + 1] * 10).astype(int)], 1)
            g = np.unique(g, axis=0, return_inverse=True)[1].ravel()
            o = np.lexsort((b[:, u], g))
            b, k, g, cc, ar, pl, A, a, live = b[o], k[o], g[o], cc[o], ar[o], pl[o], A[o], a[o], live[o]
            end = np.maximum.accumulate(b[:, u + 1] + g * 1e5) - g * 1e5      # 무리 안에서 지금까지의 끝
            new = np.ones(len(b), bool)
            new[1:] = (g[1:] != g[:-1]) | (b[1:, u] > end[:-1] + .11)
            s0 = np.flatnonzero(new)
            b2 = b[s0].copy()
            b2[:, u + 1] = np.maximum.reduceat(b[:, u + 1], s0)
            sa = np.add.reduceat(ar, s0)
            cc = np.add.reduceat(cc * ar[:, None], s0) / sa[:, None]
            pl = np.where(a[s0] > 0, np.maximum.reduceat(pl, s0), np.minimum.reduceat(pl, s0))
            b, k, A, a, live, ar = b2, k[s0], A[s0], a[s0], live[s0], (b2[:, 1] - b2[:, 0]) * (b2[:, 3] - b2[:, 2])
        if len(k) > m0 * .995:
            break
    r = np.arange(len(live))
    V4 = np.zeros((len(live), 4, 3))
    for j, (u, w) in enumerate(((0, 2), (1, 2), (1, 3), (0, 3))):
        V4[r, j, A], V4[r, j, U[A]], V4[r, j, W[A]] = pl, b[:, u], b[:, w]
    V4[a < 0] = V4[a < 0][:, ::-1]
    rest = np.flatnonzero(~ok)
    print("나란한 네모 %d → %d · 그 밖 %d" % (n0, len(live), len(rest)))
    return np.concatenate([rest, live]), np.concatenate([Q[rest], V4]), np.concatenate([col[rest], cc])


def sea():
    """바다: 바다 칸을 큰 네모로 묶는다(타일 안에서만)"""
    y = C.load("all")["y"]
    wet = (y < -230)
    n = TILE // 10
    F = []
    done = ~wet
    X, Z = C.X0 + 10 * np.arange(C.NX) + 5, C.Z0 + 10 * np.arange(C.NZ) + 5
    done |= ((X > HOLE[0]) & (X < HOLE[1]))[:, None] & ((Z > HOLE[2]) & (Z < HOLE[3]))[None]
    for i in range(C.NX):
        for j in np.flatnonzero(~done[i]):
            if done[i, j]:
                continue
            e, f = j + 1, i + 1
            while e < C.NZ and e % n and not done[i, e]:
                e += 1
            while f < C.NX and f % n and not done[f, j:e].any():
                f += 1
            done[i:f, j:e] = True
            x0, x1, z0, z1 = C.X0 + i * 10, C.X0 + f * 10, C.Z0 + j * 10, C.Z0 + e * 10
            F.append([(x0, 0, z0), (x0, 0, z1), (x1, 0, z1), (x1, 0, z0)])
    return np.array(F, float)


def main():
    d = np.load(os.path.join(OUT, "parts.npz"))
    a, mats = d["a"], [str(m) for m in d["mats"]]
    S, P, R = a["s"].astype(float), a["p"].astype(float), rot(a["ax"].astype(float), a["th"].astype(float))
    solid = (a["k"] == 0)
    hole = (P[:, 0] > HOLE[0]) & (P[:, 0] < HOLE[1]) & (P[:, 2] > HOLE[2]) & (P[:, 2] < HOLE[3])
    live = (a["hid"] == 0) & ~hole
    T, quads, own, nor = shapes(), [], [], []
    for k, f in T.items():
        i = np.flatnonzero(live & (a["k"] == k))
        if not len(i):
            continue
        v = np.einsum("nij,nfqj->nfqi", R[i], f[None] * S[i][:, None, None]) + P[i][:, None, None]
        quads.append(v.reshape(-1, 4, 3))
        own.append(np.repeat(i, len(f)))
    Q, own = np.concatenate(quads), np.concatenate(own)
    mid = Q.mean(1)
    n = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
    area = np.linalg.norm(n, axis=1)
    n /= np.maximum(area, 1e-9)[:, None]
    fl = ((mid - P[own]) * n).sum(1) < 0                                     # 바깥을 보게
    Q[fl] = Q[fl][:, ::-1]
    n[fl] *= -1
    side = np.abs(n[:, 1]) < .5
    keep = (n[:, 1] > -.8) & (area > 4) & ~(side & (np.ptp(Q[..., 1], axis=1) < .45))     # 한 점도 안 되는 면은 안 싣는다(.6 넘는 턱을 빼면 그 틈으로 허공이 밝은 줄로 샌다)
    side = side[keep]                                     # 밑면은 뒤집힌 세계에서 위를 봐서 안 보인다
    Q, own, n = Q[keep], own[keep], n[keep]
    c0 = len(Q)
    mid = Q.mean(1)
    pts = np.concatenate([mid[:, None], mid[:, None] + (Q - mid[:, None]) * .9, mid[:, None] + (Q - mid[:, None]) * .45], 1) + n[:, None, :] * np.where(side, .5, .12)[:, None, None]         # 옆면은 이웃과 벌린 실틈(.1~.4) 너머까지 본다
    hide = covered(pts.reshape(-1, 3), np.repeat(own, 9), P, S, R, solid).reshape(-1, 9).all(1)
    Q, own = Q[~hide], own[~hide]
    print("부품 %d(보임 %d) · 면 %d → %d" % (len(a), live.sum(), c0, len(Q)))
    n = n[~hide]
    col, mat, at = shade(a["c"][own]), a["m"][own].astype(int), P[own]
    tile = np.floor((at[:, [0, 2]] - (C.X0, C.Z0)) / TILE).astype(int)
    i, Q, col = join(Q, n, col, mat, tile)
    mat = mat[i]
    for _ in range(8):                                                       # 큰 면은 쪼갠다: 타일마다 나눠 담게
        e = np.stack([np.linalg.norm(Q[:, 1] - Q[:, 0], axis=1), np.linalg.norm(Q[:, 2] - Q[:, 1], axis=1), np.linalg.norm(Q[:, 3] - Q[:, 0], axis=1), np.linalg.norm(Q[:, 3] - Q[:, 2], axis=1)], 1)
        a_, b_ = np.maximum(e[:, 0], e[:, 3]) > 300, np.maximum(e[:, 1], e[:, 2]) > 300
        b_ &= ~a_
        if not (a_ | b_).any():
            break
        A4, B4 = Q[a_], Q[b_]
        m1, m2 = (A4[:, 0] + A4[:, 1]) / 2, (A4[:, 3] + A4[:, 2]) / 2
        m3, m4 = (B4[:, 1] + B4[:, 2]) / 2, (B4[:, 0] + B4[:, 3]) / 2
        k = ~(a_ | b_)
        Q = np.concatenate([Q[k], np.stack([A4[:, 0], m1, m2, A4[:, 3]], 1), np.stack([m1, A4[:, 1], A4[:, 2], m2], 1), np.stack([B4[:, 0], B4[:, 1], m3, m4], 1), np.stack([m4, m3, B4[:, 2], B4[:, 3]], 1)])
        col, mat = (np.concatenate([v[k], v[a_], v[a_], v[b_], v[b_]]) for v in (col, mat))
    at = Q.mean(1)
    W = sea()
    Q = np.concatenate([Q, W])
    col = np.concatenate([col, np.tile(np.array(A.VOID[0], float), (len(W), 1))])
    mats.append("Sea")
    mat = np.concatenate([mat, np.full(len(W), len(mats) - 1)])
    at = np.concatenate([at, W.mean(1)])
    Q[..., 1] = A.TOP - Q[..., 1]                                            # 거울상 → 도는 차례도 뒤집는다
    Q = Q[:, ::-1]
    tri = (np.abs(Q[:, 0] - Q[:, 1]).sum(1) < 1e-6)                          # 뒤집은 뒤 앞 두 점이 같으면 세모
    tile = np.floor((at[:, [0, 2]] - (C.X0, C.Z0)) / TILE).astype(int)
    np.savez(os.path.join(OUT, "land.npz"), q=Q.astype("f4"), c=np.round(col).astype("u1"), m=mat.astype("u1"), t=tile.astype("i2"), tri=tri, mats=np.array(mats), tile=TILE, top=A.TOP)
    print("세모 %d · 바다 %d · 메시(타일 x 재질) %d" % (2 * len(Q) - tri.sum(), len(W), len({(*t, m) for t, m in zip(map(tuple, tile), mat)})))


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    main()
