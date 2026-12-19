# -*- coding: utf-8 -*-
"""
symbols/carve.py — 돌·벽돌·석상 정물이 같이 쓰는 조각 도구. (2026-12-18)
부호 거리 함수(안쪽이 음수)로 빚고 깎아 면으로 바꾼다. 돌 일 하는 세 직업(못질·다듬기·쪼개기 쪽)이 같은 돌·같은 정을 쓴다.
"""
import bpy
import numpy as np
import openvdb
from lib import fbm3, lathe, mat, mesh, noise3, rot, sstep, tube, unit

A = lambda *v: np.array(v, np.float64)


# ── 부호 거리 ─────────────────────────────────────


def box(P, half, r=0.0, at=(0, 0, 0)):
    q = np.abs(P - np.asarray(at)) - (np.asarray(half) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r


def ell(P, at, r):
    r = np.asarray(r, np.float64)
    q = (P - np.asarray(at)) / r
    k = np.linalg.norm(q, axis=-1)
    return k * (k - 1) / (np.linalg.norm(q / r, axis=-1) + 1e-9)


def cap(P, a, b, ra, rb=None):
    """굵기가 변하는 막대"""
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    d = b - a
    t = np.clip((P - a) @ d / (d @ d + 1e-12), 0, 1)
    return np.linalg.norm(P - a - t[:, None] * d, axis=-1) - (ra + ((ra if rb is None else rb) - ra) * t)


def chain(P, pts, rs, k=0.0):
    f = None
    for i in range(len(pts) - 1):
        g = cap(P, pts[i], pts[i + 1], rs[i], rs[i + 1])
        f = g if f is None else (smin(f, g, k) if k else np.minimum(f, g))
    return f


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def planes(P, f, cuts):
    """(법선, 거리) 평면으로 잘라 낸다"""
    for n, d in cuts:
        f = np.maximum(f, P @ unit(n) - d)
    return f


def cells(P, f, seed=0):
    """보로노이: (가장 가까운 점까지 거리, 둘째와의 차, 칸 번호 0~1)"""
    q = np.asarray(P, np.float64) * f + seed * 9.7
    i = np.floor(q).astype(np.int64)
    d1 = np.full(len(q), 9.0)
    d2 = d1.copy()
    idn = np.zeros(len(q))
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                k = i + (dx, dy, dz)
                h = (k[:, 0] * 73856093 ^ k[:, 1] * 19349663 ^ k[:, 2] * 83492791 ^ seed * 2654435) & 0x7FFFFFFF
                o = []
                for _ in range(3):
                    h = (h * 1103515245 + 12345 & 0x7FFFFFFF) ^ h >> 13
                    o.append((h & 0xFFFFF) / 0xFFFFF)
                d = np.linalg.norm(k + np.stack(o, -1) - q, axis=-1)
                new = d < d1
                d2 = np.where(new, d1, np.minimum(d2, d))
                idn = np.where(new, o[0], idn)
                d1 = np.where(new, d, d1)
    return d1, d2 - d1, idn


def scoops(P, size, depth, seed=0):
    """정으로 떠낸 자국(얕은 사발 무늬, 사이가 날 선 능선). 깎인 깊이(양수)를 돌려준다"""
    d1 = cells(P, 1 / size, seed)[0]
    return depth * (1 - np.clip(d1 / 0.85, 0, 1) ** 2)


# ── 면으로 ────────────────────────────────────────


def normals(V, F):
    t = V[F]
    n = np.cross(t[:, 2] - t[:, 0], t[:, 3] - t[:, 1])
    out = np.stack([sum(np.bincount(F[:, k], n[:, c], len(V)) for k in range(4)) for c in range(3)], -1)
    return unit(out)


def sdf(name, f, lo, hi, vox, m, disp=None, R=None, at=(0, 0, 0), m2=None, pick=None, smooth=True, hd=None, **kw):
    """f(P[N,3]) < 0 인 속을 면으로. disp(V) 만큼 겉을 파낸다(양수 = 안으로).
    m2·pick(V)->참 인 면은 둘째 재질(깨진 속살). R·at 은 다 빚은 뒤 옮길 자리"""
    lo, hi = np.asarray(lo, np.float64), np.asarray(hi, np.float64)
    B = 8
    nb = np.ceil((hi - lo) / (vox * B)).astype(int)
    G = np.full(nb * B, 3 * vox, np.float32)
    bi = np.stack(np.meshgrid(*[np.arange(n) for n in nb], indexing="ij"), -1).reshape(-1, 3)
    c = lo + (bi + 0.5 - 0.5 / B) * B * vox
    fc = np.concatenate([f(q) for q in np.array_split(c, max(1, len(c) // 200000))])
    rad = B * vox * 0.5 * 3 ** 0.5
    near = np.abs(fc) < rad * 1.45 + vox * 2
    o = np.stack(np.meshgrid(*[np.arange(B)] * 3, indexing="ij"), -1).reshape(-1, 3)
    for far in np.nonzero(~near & (fc < 0))[0]:
        x, y, z = bi[far] * B
        G[x:x + B, y:y + B, z:z + B] = -3 * vox
    for part in np.array_split(np.nonzero(near)[0], max(1, near.sum() // 1500)):
        if not len(part):
            continue
        ix = (bi[part][:, None] * B + o).reshape(-1, 3)
        G[ix[:, 0], ix[:, 1], ix[:, 2]] = np.clip(f(lo + ix * vox), -3 * vox, 3 * vox)
    for ax in range(3):      # 상자 끝은 막는다
        s = [slice(None)] * 3
        for e in (0, -1):
            s[ax] = e
            G[tuple(s)] = np.maximum(G[tuple(s)], vox)
    g = openvdb.FloatGrid(3 * vox)
    g.copyFromArray(G)
    V, F = g.convertToQuads(0.0)
    V = V.astype(np.float64) * vox + lo
    F = F.astype(np.int64)
    N = normals(V, F)
    if len(F) and np.einsum("ij,ij->", V - V.mean(0), N) < 0:
        F, N = F[:, ::-1], -N
    sel = pick(V) if pick else None
    if disp:
        V = V - N * np.asarray(disp(V))[:, None]
    H = hd(V, N) if hd else None
    if R is not None:
        V = V @ np.asarray(R).T
        H = H @ np.asarray(R).T if H is not None else None
    ob = mesh(name, V + np.asarray(at), F, m, smooth=smooth, hd=H, **kw)
    if m2 is not None:
        ob.data.materials.append(m2)
        if pick is not None:
            ob.data.polygons.foreach_set("material_index", (sel[F].sum(1) >= 2).astype(np.int32))
    return ob


# ── 같은 돌, 같은 정 ─────────────────────────────


def ink_mat():
    """구멍·금 속의 새까만 먹(번들거림 없음)"""
    m = mat("Ink", 0.0, 1.0, crease=False)
    m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0
    return m


def stone_mats():
    """돌 겉 / 깨진 속살 / 금 속 먹"""
    return (mat("Stone", 0.74, 0.9, axis=unit([0.25, 0.9, 0.55])),
            mat("Broken", 0.46, 0.95, axis=unit([0.9, 0.2, 0.35]), sep=0.95),
            ink_mat())


def rough(P, seed=0, big=0.05, small=0.015, size=0.45):
    """거친 돌 겉: 큰 정 자국 + 잔 요철"""
    return scoops(P, size, big, seed) + small * fbm3(P, 4.0, seed + 3, 3)


def brick(name, at, size, m, seed, R=None, vox=None, chip=0.10, r=0.035, m2=None):
    """벽돌·돌토막 하나: 모서리가 닳고 귀퉁이 몇이 깨졌다"""
    h = np.asarray(size, np.float64) / 2
    rng = np.random.default_rng(seed)
    cuts = []
    for _ in range(4):
        n = unit(rng.choice([-1, 1], 3) * rng.uniform(0.35, 1, 3))
        cuts.append((n, np.abs(n) @ h - rng.uniform(0.3, 1.5) * chip))
    vox = vox or h.min() / 9

    def f(P):
        return planes(P, box(P, h, r), cuts) + 0.35 * chip * fbm3(P + seed * 3.1, 1.6 / h.max(), seed, 3)

    pad = chip * 0.4 + vox * 3
    return sdf(name, f, -h - pad, h + pad, vox, m, R=R, at=at)


def shard(name, at, r, m, seed, sq=(1, 1, 0.7)):
    """돌조각: 평면 몇 장으로 쪼갠 날 선 조각"""
    rng = np.random.default_rng(seed)
    cuts = [(unit(rng.normal(size=3)), rng.uniform(0.45, 0.8) * r) for _ in range(9)]
    s = np.asarray(sq, np.float64)
    return sdf(name, lambda P: planes(P / s, np.linalg.norm(P / s, axis=-1) - r, cuts) * s.min(), A(-1, -1, -1) * r * 1.1, A(1, 1, 1) * r * 1.1, r / 14, m,
               at=at, smooth=False)


def frame_to(z, x=(1, 0, 0)):
    """국소 z 축이 z 를 향하는 회전"""
    z = unit(z)
    y = unit(np.cross(z, x))
    return np.stack([np.cross(y, z), y, z], 1)


def chisel_mats():
    return (mat("Iron", 0.34, 0.32, 0.85, hd=True, sep=0.85),
            mat("IronHead", 0.62, 0.35, 0.7, hd=True, sep=0.8),
            mat("Wrap", 0.34, 0.75, hd=True, red=True, sep=0.75))


def chisel(tip, up, L, mats, w=0.17, side=(1, 0, 0), wrap=None, name="Chisel"):
    """정: 팔각 자루, 망치에 맞아 버섯처럼 퍼진 머리, 납작하게 벼린 날. tip 날끝, up 머리 쪽"""
    iron, head, cord = mats
    R = frame_to(up, side)
    tip = np.asarray(tip, np.float64)
    a = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    octo = 1 / np.max(np.abs(np.stack([np.cos(a - k * np.pi / 4) for k in range(8)])), 0) / 1.04
    rows = [(0.0, 1.25, 0.04), (0.02 * L, 1.28, 0.10), (0.16 * L, 1.05, 0.72), (0.22 * L, 0.98, 0.95), (0.30 * L, 1.0, 1.0), (0.93 * L, 1.0, 1.0)]
    rows = np.array([[np.interp(t, range(6), [r[k] for r in rows]) for k in range(3)] for t in np.linspace(0, 5, 70)])
    P = np.stack([rows[:, 1:2] * w * octo * np.cos(a), rows[:, 2:3] * w * octo * np.sin(a), np.repeat(rows[:, :1], 96, 1)], -1)
    from lib import grid
    grid(name, P @ R.T + tip, iron, cu=True, hd="u")
    rr = 1 + 0.10 * noise3(np.stack([np.cos(a) * 3, np.sin(a) * 3, a * 0], -1), 1, 4)
    prof = [(0.8, 0.90), (1.15, 0.915), (1.5, 0.925), (1.62, 0.945), (1.45, 0.972), (1.1, 0.99), (0.6, 0.998), (0.01, 1.0)]
    P = np.stack([np.array([p[0] * w * rr * np.cos(a), p[0] * w * rr * np.sin(a), 0 * a + p[1] * L + 0.02 * w * np.sin(a * 5)], ).T for p in prof])
    grid(name + "H", P @ R.T + tip, head, cu=True, hd="v")
    if wrap:
        z0, z1 = wrap
        n = max(3, int((z1 - z0) * L / (w * 0.42)))
        t = np.linspace(0, n * 2 * np.pi, n * 40)
        q = np.stack([1.10 * w * np.cos(t), 1.10 * w * np.sin(t), L * (z0 + (z1 - z0) * t / t[-1])], -1)
        tube(name + "W", q @ R.T + tip, w * 0.23, cord, n=10)
    return R
