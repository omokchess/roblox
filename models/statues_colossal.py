# -*- coding: utf-8 -*-
"""
statues_colossal.py — 거대한 조각(2026-12-23, 아트). 지시: 회사/지시/조각상_A_거대조각.md
  blender -b -P models/statues_colossal.py -- Giant_Foot           렌더 판만
  blender -b -P models/statues_colossal.py -- Giant_Foot quick     거친 칸으로 빨리 보기
  blender -b -P models/statues_colossal.py -- export               StatuesA.fbx + StatuesA.json
지금은 Giant_Foot 하나(사용자가 먼저 보고 판단).
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sculpt_lib as S  # noqa: E402
from sculpt_lib import Clay, box, curve, ell  # noqa: E402

OUT = "C:/Users/hhksh/AppData/Local/Temp/claude/statues"
COLOR = {"MarbleDark": "#7C766B", "Marble": "#A7A194", "Travertine": "#9A907B"}  # roman_lib.PALETTE 와 같은 값(미리보기용)


# ================================================================ 모자란 도구
def spline(pts, n=8, closed=False):
    """점을 지나는 캣멀롬 곡선. 점마다 칸 수는 자유."""
    p = np.array(pts, float)
    p = np.vstack([p[-1:], p, p[:2]]) if closed else np.vstack([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    out = []
    for i in range(1, len(p) - 2):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(p[-2:-1])
    return np.vstack(out)


def loft(stations, to_local, lo, hi, nt=160, na=180):
    """해부 단면을 이은 덩어리. stations = [(t, [(a,b) 윤곽 점…])]. to_local(P) → (t, a, b). 단면은 가운데에서 다 보이는 꼴이어야 한다."""
    ts, cs, rs = [], [], []
    ang = np.linspace(-math.pi, math.pi, na + 1)
    for t, pts in stations:
        q = spline(pts, 24, closed=True)
        c = np.array([(q[:, 0].min() + q[:, 0].max()) / 2, (q[:, 1].min() + q[:, 1].max()) / 2])
        v = q - c
        th, r = np.arctan2(v[:, 1], v[:, 0]), np.hypot(v[:, 0], v[:, 1])
        o = np.argsort(th)
        rs.append(np.interp(ang, th[o], r[o], period=2 * math.pi))
        ts.append(t)
        cs.append(c)
    dense = spline([[t, *c, *r] for t, c, r in zip(ts, cs, rs)], 24)
    T = np.linspace(ts[0], ts[-1], nt)
    tab = np.stack([np.interp(T, dense[:, 0], dense[:, j]) for j in range(1, dense.shape[1])], 1)
    C, R = tab[:, :2], tab[:, 2:]
    dth = np.gradient(R, ang, axis=1) / np.maximum(R, .05)
    dt = np.gradient(R, T, axis=0)
    G = (1 / np.sqrt(1 + dth ** 2 + dt ** 2)).astype(np.float32)
    C, R = C.astype(np.float32), R.astype(np.float32)

    def f(P):
        t, a, b = to_local(P)
        x = np.clip((t - T[0]) / (T[-1] - T[0]) * (nt - 1), 0, nt - 1.001)
        i, u = x.astype(np.int32), None
        u = (x - i)
        ca, cb = C[i, 0] * (1 - u) + C[i + 1, 0] * u, C[i, 1] * (1 - u) + C[i + 1, 1] * u
        a, b = a - ca, b - cb
        rho = np.hypot(a, b)
        y = (np.arctan2(b, a) + math.pi) / (2 * math.pi) * na
        j = np.clip(y.astype(np.int32), 0, na - 1)
        w = y - j

        def look(M):
            return (M[i, j] * (1 - w) + M[i, j + 1] * w) * (1 - u) + (M[i + 1, j] * (1 - w) + M[i + 1, j + 1] * w) * u
        d = (rho - look(R)) * look(G)
        return np.maximum(d, np.maximum(T[0] - t, t - T[-1]))
    return f, np.array(lo, np.float32), np.array(hi, np.float32)


def tube(pts, end, n=2.3, disp=None, roll=0.0, seg=7):
    """발가락·손가락: pts = [(x,y,z, 반폭, 위 두께, 아래 두께)…]. end = 끝의 둥근 길이. disp(s, a, up) = 끝에서 잰 거리 s·옆자리 a 에서 부풀릴 양.
    roll = 축을 따라 돌린 각도(도)."""
    Q = spline(pts, seg).astype(np.float32)
    A, W = Q[:, :3], Q[:, 3:]
    tan = np.gradient(A, axis=0)
    tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    side = np.cross(tan, np.array([0, 0, 1], np.float32))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(side, tan)
    cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    side, up = side * cr + up * sr, up * cr - side * sr
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]).astype(np.float32)
    m = float(W.max()) + end
    tip = A[-1] - A[np.searchsorted(arc, arc[-1] - 1.0)]
    tip = tip / np.linalg.norm(tip)

    def f(P):
        best = np.full(P.shape[:-1], S.BIG, np.float32)
        T = np.zeros(P.shape[:-1], np.float32)
        for i in range(len(A) - 1):
            ab = A[i + 1] - A[i]
            t = np.clip(((P - A[i]) @ ab) / float(ab @ ab), 0, 1)
            v = P - (A[i] + t[..., None] * ab)
            d = (v * v).sum(-1)
            k = d < best
            best = np.where(k, d, best)
            T = np.where(k, i + t, T)
        i = np.clip(T.astype(np.int32), 0, len(A) - 2)
        u = (T - i)[..., None]

        def at(M):
            return M[i] * (1 - u) + M[i + 1] * u
        v = P - at(A)
        a, b, c = (v * at(side)).sum(-1), (v * at(up)).sum(-1), (v * at(tan)).sum(-1)
        w = at(W)
        h = np.where(b > 0, w[..., 1], w[..., 2])
        rr = ((np.abs(a) / w[..., 0]) ** n + (np.abs(b) / h) ** n + (np.abs(c) / end) ** n) ** (1 / n)
        L = np.sqrt(a * a + b * b + c * c)
        d = (rr - 1) * np.where(rr > .05, L / np.maximum(rr, .05), h) * .93
        if disp:
            s = arc[-1] - at(arc[:, None])[..., 0] + end - c * (T > len(A) - 1.02)
            q = end - (P - A[-1]) @ tip                                                        # 끝 마디는 곧은 자로 잰다(굽은 축에서 생기는 톱니 막기)
            u2 = step(s, 1.5, 2.1)
            d = d - disp(q * (1 - u2) + s * u2, (P - A[-1]) @ side[-1] * (1 - u2) + a * u2, b / h)
        return d
    return f, A.min(0) - m, A.max(0) + m


def noise(P, cell, seed=0):
    """매끈한 값 노이즈 -1..1."""
    q = P / cell + 100.0 + seed * 17.3
    i = np.floor(q).astype(np.int64)
    f = (q - i).astype(np.float32)
    f = f * f * (3 - 2 * f)

    def hsh(d):
        h = (i[..., 0] + d[0]) * 374761393 + (i[..., 1] + d[1]) * 668265263 + (i[..., 2] + d[2]) * 2147483647 + seed * 1274126177
        h = (h ^ (h >> 13)) * 1274126177
        return (((h ^ (h >> 16)) & 0xFFFF) / 32767.5 - 1).astype(np.float32)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * hsh((dx, dy, dz))
    return out


def rock(P, size, seed=0):
    """깨진 돌 면: 비스듬한 평면 조각들이 만나 모서리가 서는 결(0..1 쯤)."""
    rnd = np.random.default_rng(seed)
    q = P / size + rnd.uniform(-9, 9, 3).astype(np.float32)
    best = np.full(P.shape[:-1], 9.0, np.float32)
    val = np.zeros(P.shape[:-1], np.float32)
    base = np.floor(q)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = base + np.array([dx, dy, dz], np.float32)
                r = [(np.sin(c @ np.array(k, np.float32)) * 4375.85453) % 1 for k in ((12.9898, 78.233, 37.719), (39.346, 11.135, 83.155), (73.156, 52.235, 9.151), (21.7, 47.1, 61.3), (91.2, 5.7, 33.9), (17.3, 66.6, 28.1))]
                v = q - (c + np.stack(r[:3], -1))
                d = (v * v).sum(-1)
                h = r[3] + v[..., 0] * (r[4] - .5) * 1.3 + v[..., 1] * (r[5] - .5) * 1.3 + v[..., 2] * (r[3] - .5)
                k = d < best
                best, val = np.where(k, d, best), np.where(k, h, val)
    return val


T0 = [time.time()]


def tick(s):
    print("  %-8s %.1fs" % (s, time.time() - T0[0]))
    T0[0] = time.time()


def sample(c, P):
    q = np.clip((P - c.lo) / c.h, 0, c.n - 1.001)
    i = q.astype(int)
    f = q - i
    out = 0
    for d in np.ndindex(2, 2, 2):
        w = np.prod(np.where(d, f, 1 - f), axis=1)
        out = out + w * c.d[i[:, 0] + d[0], i[:, 1] + d[1], i[:, 2] + d[2]]
    return out


def on_skin(c, pts, n=8):
    """점들을 지금 겉면으로 끌어다 붙인다 → (겉면 점, 바깥 법선)."""
    P = spline(pts, n)
    for _ in range(12):
        g = np.stack([sample(c, P + e) - sample(c, P - e) for e in np.eye(3) * c.h * 1.5], 1)
        g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6)
        P = P - g * np.clip(sample(c, P), -.6, .6)[:, None] * .9
    return P, g


def ridge(c, pts, r, out, k, fade=.25):
    """겉면에 얹은 능선(힘줄·핏줄·근육 가장자리). out = 겉면 위로 솟는 높이, 양 끝은 살 속으로 스며든다."""
    P, g = on_skin(c, pts)
    t = np.linspace(0, 1, len(P))
    e = np.minimum(step(t, 0, fade), step(1 - t, 0, fade))
    o = -r * .9 + (out + r * .9) * e
    c.add(S.limb([(*q, r) for q in P - g * (r - o)[:, None]]), k=k)


def groove(c, pts, r, deep, k=.05, fade=.15, n=20):
    """겉면을 따라 파낸 골(금·주름)."""
    P, g = on_skin(c, pts, n)
    t = np.linspace(0, 1, len(P))
    e = np.minimum(step(t, 0, fade), step(1 - t, 0, fade)) if fade else np.ones(len(P))
    c.cut(S.limb([(*q, r) for q in P + g * (r * 1.02 - (deep + r * .02) * e)[:, None]]), k=k)


def facets(x, y, cell, slope, seed, span=5.5):
    """쪼개진 돌 면의 높이(0 이상, 이어진 면): 여러 봉우리에서 비스듬한 평면이 내려와 골과 등성이가 선다. 절벽·가시는 안 생긴다."""
    rnd = np.random.default_rng(seed)
    out = np.full(x.shape, 99.0, np.float32)
    n = int(2 * span / cell)
    for i in range(n):
        for j in range(n):
            cx, cy = -span + (i + rnd.uniform(.1, .9)) * cell, -span + (j + rnd.uniform(.1, .9)) * cell
            a0, m = rnd.uniform(0, 6.28), rnd.integers(3, 6)
            h = np.full(x.shape, -99.0, np.float32)
            for k in range(m):
                a = a0 + 6.28 * k / m + rnd.uniform(-.4, .4)
                sl = slope * rnd.uniform(.4, 1.5)
                h = np.maximum(h, sl * ((x - cx) * math.cos(a) + (y - cy) * math.sin(a)))
            out = np.minimum(out, h + rnd.uniform(0, .5) * slope * cell)
    return out


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def solid(ob):
    """닫힌 덩어리인지: 부피 > 0, 열린 변 0."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    vol, bad = bm.calc_volume(signed=True), sum(not e.is_manifold for e in bm.edges)
    bm.free()
    assert vol > 0 and bad == 0, (ob.name, vol, bad)
    return vol


def reduce(ob, tris):
    """삼각형을 고르게 줄인다."""
    m = ob.modifiers.new("d", "DECIMATE")
    m.ratio, m.use_collapse_triangulate = min(1, tris / sum(len(p.vertices) - 2 for p in ob.data.polygons)), True
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    ob.modifiers.clear()
    ob.data = me
    for p in me.polygons:
        p.use_smooth = True
    return ob


# ================================================================ Giant_Foot
# 참고: 콘스탄티누스 거상의 왼발(카피톨리니) — 정면·안쪽·바깥·발가락 가까이 사진 7장, 베네치아 고고학박물관 거상 발(발톱),
#       아우구스투스 포룸 빅토리아 청동 발(옆모습), 피갈의 볼테르(복사뼈·아킬레스).
# 잰 비율(발 길이 L=20): 발볼 폭 .44L · 뒤꿈치 폭 .27L · 발목 가장 가는 곳 앞뒤 .32L × 좌우 .24L
#       안쪽 복사뼈 뒤꿈치에서 .28L·높이 .35L / 바깥 .22L·.29L(낮고 뒤쪽, 더 뾰족)
#       발등 높이 .45L 에서 .31L, .65L 에서 .2L · 둘째 발가락이 제일 길고 엄지와 틈, 넷째·다섯째로 .09L·.16L 씩 짧다
#       발가락은 뿌리에서 올라가 첫 마디에서 꺾여 내려오고 끝 살이 동그랗게 부푼다. 발톱은 앞 가장자리가 서고 뿌리 살이 덮는다.
#       발가락 갈라지는 줄은 비스듬(다섯째 쪽이 .1L 뒤). 정강이는 들쭉날쭉한 면으로 부러지고 앞쪽에 큰 이 빠짐.
FZ = 2.95          # 발바닥 높이(트래버틴 받침 + 얇은 대리석 바닥판)
FY = 9.75          # 뒤꿈치 뒤끝 y


def V(x, u, z, *r):
    """발 좌표(x 안쪽 -, u 뒤꿈치에서 앞으로, z 발바닥에서) → 블렌더."""
    return (x, FY - u, z + FZ, *r)


def nail(half, length, depth=.10, folds=()):
    """발톱: 뿌리·옆은 살 아래로 들어가고, 앞 가장자리는 끝 살보다 살짝 높게 턱이 진다. folds = 마디 주름 자리(끝에서 잰 거리)."""
    def f(s, a, b):
        front = .30 + .12 * (a / half) ** 2                                                    # 앞 가장자리는 둥글게
        back = front + length
        r = half * .8
        q = np.maximum(np.abs(a) - half + r, 0)
        p = np.maximum(s - back + r, 0)
        e = np.where(p > 0, np.hypot(q, p) - r, np.abs(a) - half)                              # 발톱 둘레까지 거리(안이 -)
        ahead = front - s                                                                      # 앞 가장자리 너머(+)
        inn = (1 - step(e, -.05, .07)) * (1 - step(ahead, -.05, .07))
        plate = (.03 - (depth + .03) * np.clip((s - front) / (length - .05), 0, 1)) * inn                  # 앞은 솟고 뿌리는 묻힌다
        fold = .085 * np.exp(-((e - .15) / .13) ** 2) * step(s, front + .15, front + length * .8)
        pulp = -.10 * step(ahead, -.04, .09) * (1 - step(ahead, .08, .32)) * (1 - step(np.abs(a), half * .85, half * 1.35))
        z = plate + fold + pulp
        for s0, w, d in folds:
            z = z - d * np.exp(-((s - s0 + .12 * (a / half) ** 2) / w) ** 2)
        return np.where(b > .2, z * step(b, .2, .4), 0)
    return f


def foot_body(h):
    c = Clay((-6.0, -11.2, FZ - .9), (5.4, 10.4, 16.6), h)

    # --- 발: 뒤꿈치에서 발볼까지 단면(점 = 위에서 시작해 안쪽 → 바닥 → 바깥)
    def L(P):
        u, x = FY - P[..., 1], P[..., 0]
        return u + .27 * (x + 3.0) * step(u, 7, 13), x, P[..., 2] - FZ
    sec = [
        (.9, [(.1, 3.7), (-1.0, 3.2), (-1.4, 2.0), (-1.1, .9), (.1, .5), (1.3, .9), (1.6, 2.0), (1.2, 3.2)]),
        (2.2, [(.1, 5.4), (-1.7, 3.9), (-2.15, 2.4), (-2.35, 1.0), (-2.15, .0), (-1.2, -.5), (.1, -.55), (1.4, -.5), (2.3, .0), (2.55, 1.0), (2.35, 2.4), (1.9, 3.9)]),
        (4.0, [(0, 7.0), (-2.15, 5.0), (-2.5, 2.9), (-2.6, 1.3), (-2.3, .1), (-1.2, -.5), (.2, -.55), (1.6, -.5), (2.55, .0), (2.9, 1.0), (2.8, 2.4), (2.35, 4.0)]),
        (6.2, [(-.1, 8.3), (-2.4, 5.6), (-2.75, 3.5), (-2.55, 1.9), (-2.0, .7), (.4, -.2), (2.5, -.1), (3.1, .8), (3.05, 2.1), (2.6, 3.9)]),
        (8.2, [(-.4, 7.1), (-2.1, 5.7), (-3.0, 3.6), (-2.5, 1.7), (.4, .35), (2.8, 0), (3.6, 1.1), (3.0, 3.3), (1.3, 5.95)]),
        (10.2, [(-.9, 5.7), (-2.3, 4.8), (-3.2, 3.1), (-2.8, 1.45), (.3, .3), (3.0, -.05), (4.0, 1.0), (3.2, 2.85), (1.2, 4.75)]),
        (12.2, [(-1.4, 4.7), (-2.8, 4.1), (-3.9, 2.5), (-3.4, .8), (0, .1), (3.1, -.05), (4.2, .95), (3.3, 2.3), (1.2, 3.75)]),
        (14.0, [(-1.9, 3.95), (-3.5, 3.45), (-4.75, 1.95), (-4.1, .15), (0, -.05), (3.2, 0), (4.2, .95), (3.3, 2.1), (1.2, 3.1)]),
        (15.4, [(-2.0, 3.2), (-3.6, 2.85), (-4.8, 1.6), (-4.1, .1), (0, .05), (3.0, .1), (3.9, .9), (3.1, 1.75), (1.2, 2.5)]),
        (16.5, [(-2.0, 2.2), (-3.2, 2.0), (-4.0, 1.3), (-3.4, .5), (0, .4), (2.6, .4), (3.3, .9), (2.8, 1.35), (1.2, 1.8)]),
    ]
    c.add(loft(sec, L, (-5.4, FY - 17.4, FZ - .5), (5.0, FY + .1, FZ + 8.8)))

    c.add(ell(V(.1, 2.8, 2.05), (2.5, 2.78, 2.5)), k=.25)
    c.add(ell(V(.1, 2.85, .95), (2.4, 2.65, 1.55)), k=.45)                                      # 뒤꿈치 살

    # --- 정강이·아킬레스 단면(높이마다): 앞 → 안쪽 → 뒤(힘줄) → 바깥
    def Z(P):
        return P[..., 2] - FZ, P[..., 0], FY - P[..., 1]
    leg = [
        (3.0, [(0, 5.4), (-.9, 4.9), (-1.2, 3.9), (-.8, 2.9), (0, 2.4), (.8, 2.9), (1.2, 3.8), (.9, 4.8)]),
        (5.0, [(-.2, 8.3), (-2.0, 7.0), (-2.65, 4.9), (-1.7, 2.7), (-.8, 1.35), (0, 1.0), (.8, 1.35), (1.8, 2.6), (2.65, 4.5), (2.1, 6.8)]),
        (7.0, [(-.2, 8.15), (-1.9, 7.2), (-2.6, 5.2), (-1.55, 3.1), (-.75, 1.75), (0, 1.4), (.75, 1.75), (1.6, 3.0), (2.55, 4.9), (2.0, 7.0)]),
        (9.0, [(-.35, 7.65), (-1.7, 6.9), (-2.5, 5.0), (-1.7, 3.0), (-.8, 1.7), (0, 1.35), (.8, 1.7), (1.75, 3.0), (2.5, 4.8), (1.85, 6.8)]),
        (11.0, [(-.5, 7.55), (-1.7, 6.8), (-2.5, 4.9), (-1.95, 2.8), (-1.0, 1.45), (0, 1.05), (1.0, 1.45), (2.0, 2.8), (2.5, 4.7), (1.8, 6.7)]),
        (13.6, [(-.6, 7.6), (-1.8, 6.9), (-2.8, 4.7), (-2.4, 2.4), (-1.3, .9), (0, .45), (1.3, .9), (2.5, 2.4), (2.85, 4.5), (2.0, 6.7)]),
    ]
    c.add(loft(leg, Z, (-3.3, FY - 9.0, FZ + 3.0), (3.3, FY + .1, FZ + 13.6)), k=1.0)

    # --- 뼈와 힘줄
    c.add(ell(V(-1.75, 5.7, 7.6), (.95, 1.4, 2.2), (0, -6, 0)), k=1.2)                       # 안쪽 복사뼈(높고 넓다)
    c.add(ell(V(-2.36, 5.95, 7.15), (.86, 1.0, .98), (0, -14, 0)), k=.55)
    c.add(ell(V(1.85, 4.5, 6.5), (1.0, 1.05, 2.3), (0, 6, 0)), k=1.1)                            # 바깥 복사뼈(낮고 뒤, 뾰족)
    c.add(ell(V(2.42, 4.4, 5.85), (.8, .8, 1.2), (0, 10, 0)), k=.45)
    c.cut(ell(V(-2.3, 2.35, 7.3), (1.1, 1.15, 3.1), (6, 0, 0)), k=1.0)                            # 복사뼈와 아킬레스 사이 골
    c.cut(ell(V(2.4, 2.0, 7.1), (1.1, 1.15, 3.1), (6, 0, 0)), k=1.1)
    c.add(curve([V(.1, 1.75, 2.4, 1.4), V(.05, 1.45, 3.7, 1.05), V(0, 1.85, 5.2, .82), V(0, 2.1, 7.0, .74), V(0, 2.15, 9.0, .84), V(0, 2.1, 11.2, 1.1), V(0, 1.9, 13.4, 1.45)]), k=.7)   # 아킬레스 줄: 위는 넓고 발목에서 가늘어져 뒤꿈치로 퍼진다
    c.cut(ell(V(-3.15, 6.6, 5.3), (.7, 1.5, .55), (-25, 0, 0)), k=.7)                              # 복사뼈 아래 그늘
    c.add(ell(V(2.0, 8.4, 3.5), (1.2, 2.0, .75), (-14, 30, 0)), k=1.1)                           # 짧은 폄근 두덩(바깥 발등)
    c.add(ell(V(3.4, 8.3, 1.05), (.6, 1.1, .7)), k=.9)                                        # 다섯째 발허리뼈 뿌리
    c.add(ell(V(-4.05, 14.0, 1.75), (.95, 1.3, 1.2)), k=.9)                                      # 엄지 뿌리 관절
    c.add(ell(V(3.75, 12.0, 1.05), (.7, 1.1, .8)), k=.8)                                       # 새끼 뿌리 관절
    c.cut(ell(V(-3.7, 9.3, -.3), (2.4, 3.3, 1.5), (0, 14, 0)), k=.9)                              # 발바닥 안쪽 아치
    c.cut(ell(V(-3.55, 11.6, 4.6), (.9, 2.0, .8), (-18, 30, 0)), k=1.0)                            # 엄지 발허리뼈 위 안쪽의 얕은 꺼짐
    ridge(c, [V(-.75, 7.4, 10.6), V(-1.0, 7.9, 9.0), V(-1.5, 8.4, 7.3), V(-2.2, 9.4, 5.4), V(-2.8, 10.4, 4.0)], .5, .2, .5)   # 앞정강 힘줄(굵다)
    ridge(c, [V(-.1, 8.2, 8.6), V(-.5, 9.1, 6.8), V(-1.3, 11.0, 5.2), V(-2.3, 13.2, 4.0), V(-3.1, 15.2, 2.9), V(-3.4, 16.4, 2.7)], .4, .17, .45)       # 엄지 폄 힘줄
    for pts, o in (([V(.3, 9.2, 6.6), V(-.1, 11.0, 5.0), V(-.8, 13.2, 3.9), V(-1.25, 15.2, 3.2)], .13),
                   ([V(.7, 9.3, 6.0), V(.7, 11.0, 4.6), V(.55, 13.0, 3.5), V(.38, 14.7, 2.9)], .12),
                   ([V(1.1, 9.4, 5.4), V(1.6, 11.0, 4.0), V(1.9, 12.4, 3.1), V(1.93, 13.8, 2.6)], .10),
                   ([V(1.6, 9.4, 4.8), V(2.5, 10.7, 3.2), V(3.1, 11.8, 2.4), V(3.4, 12.7, 2.1)], .08)):
        ridge(c, pts, .34, o, .4, .35)                                                         # 발가락 폄 힘줄 넷: 끝으로 갈수록 스민다
    # 핏줄: 엄지 쪽에서 올라와 복사뼈 앞으로 가는 줄기 하나와 갈래 셋(얕고 구불구불)
    ridge(c, [V(-1.9, 13.9, 3.9), V(-1.75, 12.6, 4.4), V(-2.15, 11.4, 4.7), V(-2.3, 10.2, 5.1), V(-2.75, 9.0, 5.2), V(-2.75, 7.7, 5.9), V(-2.5, 7.3, 7.2)], .22, .09, .22, .2)
    ridge(c, [V(.0, 13.9, 3.4), V(-.35, 12.7, 4.1), V(-.9, 12.0, 4.6), V(-1.6, 11.7, 4.7), V(-2.1, 11.3, 4.7)], .2, .08, .2, .25)
    ridge(c, [V(2.75, 12.6, 2.5), V(2.45, 11.4, 3.2), V(1.75, 10.4, 4.0), V(1.65, 9.3, 4.9), V(1.2, 8.3, 6.2)], .2, .07, .22, .3)
    ridge(c, [V(2.45, 11.4, 3.2), V(1.4, 12.1, 3.5), V(.5, 12.1, 4.0), V(-.35, 12.7, 4.1)], .18, .06, .2, .3)
    # 조각을 이은 자리: 발목 앞에서 뒤꿈치로 감아 내려가는 가는 금(콘스탄티누스 발에 실제로 있다)
    groove(c, [V(-2.7, 4.6, 5.2), V(-2.6, 7.2, 6.0), V(-1.6, 8.3, 7.3), V(-.2, 8.6, 7.9), V(1.3, 8.2, 7.2), V(2.4, 6.8, 6.0), V(3.0, 5.6, 4.4), V(3.0, 3.6, 3.3), V(2.5, 1.7, 2.9)], .12, .10, .07, .12)

    # --- 발가락(서로는 딱 갈라지고 발등에는 부드럽게)
    t = Clay(c.lo, c.lo + (c.n - 1) * h - h * .5, h)
    toes = [
        # 엄지: 목이 잘록하고 마디 머리가 넓고 끝이 살짝 들린다
        ([V(-3.35, 13.6, 1.85, 1.35, 1.3, 1.6), V(-3.66, 15.3, 1.62, 1.14, 1.06, 1.45), V(-3.71, 16.7, 1.55, 1.3, 1.16, 1.42), V(-3.66, 17.7, 1.4, 1.3, 1.0, 1.32), V(-3.56, 18.6, 1.36, 1.4, .96, 1.3), V(-3.50, 19.15, 1.32, 1.27, .86, 1.17)],
         .85, nail(.92, 1.3, .13, ((3.0, .1, 0.030), (3.35, .09, 0.022))), -6),
        ([V(-1.2, 13.4, 2.2, .70, .8, 1.2), V(-1.32, 15.0, 2.42, .68, .78, 1.3), V(-1.38, 16.6, 2.42, .83, .86, 1.2), V(-1.4, 17.7, 1.78, .70, .66, 1.0), V(-1.36, 18.6, 1.12, .8, .74, .95), V(-1.3, 19.25, .92, .84, .74, .84)],
         .78, nail(.54, .98, .10, ((2.0, .08, 0.020), (3.45, .08, 0.025), (3.7, .08, 0.020))), 0),
        ([V(.4, 13.0, 1.95, .68, .75, 1.1), V(.32, 14.4, 2.22, .66, .76, 1.25), V(.28, 15.9, 2.24, .81, .84, 1.15), V(.26, 16.95, 1.62, .68, .63, .95), V(.3, 17.75, 1.05, .77, .70, .9), V(.36, 18.35, .87, .81, .71, .8)],
         .74, nail(.5, .92, .10, ((1.95, .08, 0.020), (3.25, .08, 0.025), (3.5, .08, 0.020))), 2),
        ([V(1.85, 12.2, 1.7, .66, .7, 1.0), V(1.88, 13.5, 1.97, .65, .74, 1.15), V(1.88, 14.8, 2.0, .79, .82, 1.08), V(1.82, 15.8, 1.45, .67, .62, .88), V(1.8, 16.5, .98, .75, .68, .84), V(1.82, 17.05, .82, .79, .69, .77)],
         .7, nail(.47, .82, .09, ((1.8, .08, 0.020), (3.0, .08, 0.022), (3.25, .08, 0.018))), 5),
        ([V(3.2, 11.0, 1.4, .66, .65, .9), V(3.42, 12.3, 1.55, .66, .68, 1.0), V(3.5, 13.45, 1.58, .78, .76, 1.02), V(3.38, 14.3, 1.18, .68, .60, .88), V(3.22, 14.95, .85, .73, .65, .78), V(3.12, 15.4, .76, .74, .63, .72)],
         .64, nail(.42, .66, .08, ((1.65, .08, 0.018), (2.6, .08, 0.020))), 12),
    ]
    for pts, end, d, roll in toes:
        t.add(tube(pts, end, disp=d, roll=roll), k=.06)
    c.join(t, k=.5)
    return c


def zbreak(P):
    """부러진 정강이 면의 높이(속이 찬 돌이 비스듬히 갈라진 면): 안쪽 뒤가 높고 앞쪽은 크게 떨어져 나갔다."""
    x, u = P[..., 0], FY - P[..., 1]
    z = 11.5 - .20 * (u - 4.0) - .16 * x
    z = z - 1.15 * step(u - .35 * x, 4.6, 6.2) * step(x, -2.2, -.4)                               # 앞바깥 큰 이 빠짐
    z = z + .9 * facets(x, u - 4, 2.0, .75, 5) + .7 * facets(x, u - 4, .85, .6, 8) - .7
    q = np.stack([x * .8 + u * .6, u * .8 - x * .6, z], -1) * np.array([1, 3.2, 1], np.float32)
    return z + (.022 * noise(q, .5, 3) + .012 * noise(P, .22, 4)) + FZ                                # 결 따라 잔 거칢


def giant_foot(h=.07, tris=90000):
    c = foot_body(h)
    c.warp(lambda P: .022 * noise(P, 1.3, 21) + .010 * noise(P, .42, 22))                          # 손으로 간 면의 잔 물결
    skin = Clay(c.lo, c.lo + (c.n - 1) * h - h * .5, h)                                          # 부러뜨리기 전 겉면(재질 경계를 재는 자)
    skin.d = c.d.copy()
    c.cut((lambda P: (zbreak(P) - P[..., 2]) * .8, np.array([-4, FY - 9, FZ + 8.2], np.float32), np.array([4, FY + 1, FZ + 14], np.float32)), k=.08)   # k = 가장자리를 뭉툭하게
    # 얇은 대리석 바닥판: 발 윤곽을 따라 거칠게 쪼아낸 판(발과 한 돌)
    out = spline([(-3.6, 8.9), (0, 10.0), (3.5, 8.8), (4.4, 4), (5.0, -.5), (5.0, -4.6), (3.4, -7.9), (.4, -9.9), (-3.6, -10.6), (-5.4, -8.6), (-5.5, -4), (-4.6, 1), (-4.1, 5)], 10, True).astype(np.float32)

    def slab(P):
        p = P[..., :2]
        d = np.full(p.shape[:-1], S.BIG, np.float32)
        ins = np.zeros(p.shape[:-1], bool)
        for a, b in zip(out, np.roll(out, -1, 0)):
            ab = b - a
            t = np.clip(((p - a) @ ab) / float(ab @ ab), 0, 1)
            v = p - a - t[..., None] * ab
            d = np.minimum(d, (v * v).sum(-1))
            y0, y1 = a[1], b[1]
            hit = (y0 > p[..., 1]) != (y1 > p[..., 1])
            ins ^= hit & (p[..., 0] < (b[0] - a[0]) * (p[..., 1] - y0) / ((y1 - y0) or 1e-9) + a[0])
        d = np.where(ins, -1, 1) * np.sqrt(d) + .3 * noise(P * np.array([1, 1, .3], np.float32), 2.8, 12) + .22 * noise(P * np.array([1, 1, .6], np.float32), 1.3, 2) + .16 * noise(P, .6, 6) + .07 * noise(P, .28, 9) + .14 * step(FZ - P[..., 2], .3, -.02)
        return np.maximum(d, np.maximum(P[..., 2] - FZ + .02 + .05 * noise(P, 1.6, 3) + .02 * noise(P, .5, 5), FZ - .85 - P[..., 2]))
    c.add((slab, np.array([-5.8, -11, FZ - .85], np.float32), np.array([5.3, 10.3, FZ + .1], np.float32)), k=.06)
    tick("흙 %s" % c.n)
    ob = c.mesh("ST_Giant_Foot", 10 ** 9)

    reduce(ob, tris)
    v = solid(ob)

    # 부러진 면 경계: 가까운 꼭짓점을 경계선 위로 옮겨 톱니를 없앤다
    co = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    f = np.where(co[:, 2] > FZ + 8.5, -sample(skin, co) - .08, -1)
    f = np.where(np.abs(co[:, 2] - zbreak(co)) < .3, f, -1)                                # + = 돌 속이던 자리
    g = np.stack([sample(skin, co + e) - sample(skin, co - e) for e in np.eye(3) * h], 1)
    g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6)
    near = np.abs(f) < .055
    co[near] += (g * f[:, None])[near]
    f[near] = 0
    ob.data.vertices.foreach_set("co", co.ravel())
    ob.data.update()
    body = iter(["Marble" if min(f[i] for i in p.vertices) > -1e-4 else "MarbleDark" for p in ob.data.polygons])
    parts = S.split(ob, lambda c, n: str(next(body)))
    print("  발 부피 %.0f" % v)

    # 트래버틴 받침: 위·아래 쇠시리, 이 빠진 모서리, 가로로 긴 구멍 결
    b = Clay((-8.2, -11.3, -.2), (8.2, 11.3, 2.6), .08)

    def profile(z):                                                                            # 높이 → 안으로 들어간 깊이(로마 받침 쇠시리)
        t = np.linspace(0, 1, 9)
        cyma = t - np.sin(2 * math.pi * t) / (2 * math.pi) * .8
        zs = [0, .74, .76, .86, *(.88 + .44 * t), 1.36, 1.44, *(1.46 + .2 * t), 1.68, 2.3]
        ds = [0, 0, .12, .12, *(.16 + .36 * cyma), .52, .44, *(.10 + .32 * np.sqrt(1 - t ** 2)), 0, 0]
        return np.interp(z, zs, ds).astype(np.float32)

    def body(P):
        e = profile(P[..., 2])
        ax, ay = np.abs(P[..., 0]) - 7.75 + e, np.abs(P[..., 1]) - 10.95 + e
        return np.maximum(np.maximum(ax, ay) * .8, P[..., 2] - 2.12)
    b.add((body, np.array([-7.8, -11, -.2], np.float32), np.array([7.8, 11, 2.2], np.float32)))
    return parts, b


def plinth(b, tris=30000):
    rnd = np.random.default_rng(4)

    def wear(P):
        ex = 7.75 - np.abs(P[..., 0])
        ey = 10.95 - np.abs(P[..., 1])
        edge = np.minimum(ex, ey)
        side = 1 - step(edge, .1, 1.0)
        q = P * np.array([.75, .75, 2.4], np.float32)
        pits = np.maximum(noise(q, .36, 7) - .5, 0) * .3 * side + np.maximum(noise(q, .2, 17) - .5, 0) * .16 * (.35 + .65 * side)
        return -pits - .03 * side * (noise(P, .9, 2) + 1) - .03 * noise(P, 2.2, 5) - .015 * noise(P, .7, 6)
    b.warp(wear)
    for y, a in ((-3.7, .4), (4.1, -.5)):                                                      # 받침은 세 덩이를 맞댄 것
        b.cut(box((0, y, 1.2), (9, .035, 1.6), (0, 0, a)), k=.09)
    for x, y, z, r in ((7.6, -10.8, 1.9, 1.3), (-7.6, 10.7, 2.0, .9), (-7.6, -4.5, 2.1, .7), (7.6, 3.2, 2.1, .8), (2.8, -10.8, 2.15, .75), (-7.7, -10.9, .4, .8), (7.7, 9.5, .5, .7), (-2.5, 10.9, 2.1, .6)):
        off = rnd.uniform(-.2, .2, 3)

        def chip(P, c=np.array([x, y, z]) + off, r=r, s=int(rnd.integers(99))):
            v = P - c
            return np.sqrt((v * v * np.array([1, 1, 1.6])).sum(-1)) - r - .7 * r * (rock(P, r * .8, s) - .5)
        b.cut((chip, np.array([x - 2 * r, y - 2 * r, z - 2 * r], np.float32), np.array([x + 2 * r, y + 2 * r, z + 2 * r], np.float32)))
    b.keep((lambda P: -P[..., 2], None, None))
    ob = b.mesh("ST_Giant_Foot_Travertine", 10 ** 9)
    reduce(ob, tris)
    solid(ob)
    return ob


def chop(parts, limit=19500):
    """메시 하나 2만 아래로: 긴 쪽을 따라 같은 수로 나누고 뒤에 숫자를 붙인다."""
    out = {}
    for m, ob in parts.items():
        n = len(ob.data.polygons)
        k = math.ceil(n / limit)
        if k == 1:
            out[m] = ob
            continue
        ce = np.empty(n * 3, np.float32)
        ob.data.polygons.foreach_get("center", ce)
        ce = ce.reshape(-1, 3)
        v = ce[:, int(np.ptp(ce, axis=0).argmax())]
        i = iter(np.searchsorted(np.quantile(v, np.linspace(0, 1, k + 1)[1:-1]), v))
        for j, o in S.split(ob, lambda c, nn: int(next(i))).items():
            out[m + ("" if j == 0 else str(j + 1))] = o
    return out


def make_foot(quick=False):
    parts, b = giant_foot(*((.12, 40000) if quick else (.06, 130000)))
    tick("발")
    parts["Travertine"] = plinth(b)
    tick("받침")
    return chop(parts)


FOOT_BOX = {"boxes": [[0, 0, 1.1, 15.4, 21.8, 2.2, 0],                 # 받침(위에 올라선다)
                      [-.2, -4.4, 4.6, 8.8, 11.4, 3.4, 0],             # 발볼·발가락
                      [0, 3.6, 5.6, 5.8, 11.6, 6.0, 0],                # 뒤꿈치·발등
                      [0, 5.3, 11.6, 5.4, 6.8, 6.6, 0]]}               # 발목·정강이

MAKE = {"Giant_Foot": (make_foot, FOOT_BOX)}


# ================================================================ 렌더·내보내기
def paint(parts):
    for m, ob in parts.items():
        m = m.rstrip("0123456789")
        mat = bpy.data.materials.get(m) or bpy.data.materials.new(m)
        mat.use_nodes = True
        rgb = [int(COLOR[m][i:i + 2], 16) / 255 for i in (1, 3, 5)]
        b = mat.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*[((v + .055) / 1.055) ** 2.4 for v in rgb], 1)
        b.inputs["Roughness"].default_value = .85
        ob.data.materials.clear()
        ob.data.materials.append(mat)


def stack(path, rows):
    """가로로 이은 PNG 들을 위아래로."""
    A = []
    for r in rows:
        im = bpy.data.images.load(r, check_existing=False)
        A.append(np.array(im.pixels[:], np.float32).reshape(im.size[1], im.size[0], 4))
        bpy.data.images.remove(im)
        os.remove(r)
    A = np.concatenate(A[::-1], 0)
    im = bpy.data.images.new("o", A.shape[1], A.shape[0])
    im.pixels, im.filepath_raw, im.file_format = A.ravel(), path, "PNG"
    im.save()


def sheet_foot(path, size=(640, 600)):
    bpy.context.scene.view_settings.exposure = .35
    r = [path + ".%d.png" % i for i in range(3)]
    S.shoot(r[0], (0, -.5, 7.4), 46, (0, -38, 38), 12, size, lens=62)
    S.shoot(r[1], (0, 0, 7.4), 46, (-90, 90, 180), 8, size, lens=62)
    S.shoot(r[2], (0, -7.5, 4.0), 24, (-30, 5, 40), 28, size, lens=62)
    stack(path, r)
    S.shoot(path[:-4] + "_close.png", (-1.6, -8.8, 4.2), 13, (-20, 25), 38, (900, 800), lens=60)
    S.shoot(path[:-4] + "_ankle.png", (0, 4.5, 9.5), 24, (-90, 60, 0), 25, (640, 700), lens=60)


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["Giant_Foot"]
    os.makedirs(OUT, exist_ok=True)
    S.clear()
    bpy.context.scene.view_settings.view_transform = "Standard"
    if a[0] != "export":
        parts = MAKE[a[0]][0]("quick" in a)
        for m, o in parts.items():
            print("  %-12s %6d 삼각형" % (m, len(o.data.polygons)))
        paint(parts)
        sheet_foot("%s/%s.png" % (OUT, a[0]))
        tick("렌더")
        return
    import hanok_lib as L
    flat, js = [], {}
    for n, (fn, col) in MAKE.items():
        parts = fn()
        paint(parts)
        for m, o in parts.items():
            o.name = o.data.name = "ST_%s_%s" % (n, m)
            flat.append(o)
        js[n] = col
    json.dump(js, open(os.path.join(HERE, "StatuesA.json"), "w", encoding="utf-8"))
    mk = L.Group("StatOrigin_Marker", bpy.data.materials["Marble"])
    mk.box(0, 0, 0, .8, .8, .8)
    flat.append(mk.finish())
    bpy.ops.object.select_all(action="DESELECT")
    for o in flat:
        o.select_set(True)
    bpy.context.view_layer.objects.active = flat[0]
    bpy.ops.export_scene.fbx(filepath=os.path.join(HERE, "StatuesA.fbx"), use_selection=True, global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                             axis_forward="-Z", axis_up="Y", object_types={"MESH"}, mesh_smooth_type="FACE", use_mesh_modifiers=True, bake_space_transform=False)
    print("@@", [(o.name, len(o.data.polygons)) for o in flat])


if __name__ == "__main__":
    main()
