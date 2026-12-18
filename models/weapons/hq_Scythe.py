# -*- coding: utf-8 -*-
"""
hq_Scythe — 주인공 대낫 3판(2026-12-17, 아트). 월 브레이커 봉 모션(Polearm2H)을 그대로 쓴다.
  사용자: 참고 사진 models/weapons/ref/scythe_shape_ref.webp + "모양만 참고해. 색깔이랑 이런 건 단색 위주로 가면서." · 앞서 "해골 빼".
  (2판 '사신의 대낫'(검은 날·뼈·넋빛·천) = scratchpad hq_Scythe_reaper_v2.py)
  모양(사진의 실루엣만 — 칠한 무늬는 옮기지 않았다):
    자루 = 곧고 가는 쇠 막대(r 0.08, y -1.3 ~ 4.19). 손 자리 y 0.05(±0.3)·1.35(±0.25) 는 곧은 감개(r ≤ 0.1).
    머리 = 한 장의 판: 목(y 3.13 ~ 4.0, +Z 쪽 미늘 톱니 여섯 · -Z 쪽 잔 톱니 넷) → 뿌리 덩어리(구멍 셋, 위에 지느러미 볏)
      → -Z 로 크게 솟았다 내려오는 초승달(끝 (0, 2.98, -2.7)) + 뒤(+Z) 짧은 갈고리(끝 (0, 3.55, 0.78)).
      판은 2D 윤곽(손 조절점) → 제약 들로네 삼각분할 → 점마다 두께를 준다:
      둥근 등(RIM) · 초승달은 날 쪽으로 얇아지는 쐐기 · 오목한 안날과 갈고리 안쪽 = 벼린 띠(ReaperEdge, 띠 경계 = 갈아낸 선)
      · 구멍 둘레 도드라진 테. 판 양면에 등을 따라 가는 쇠 선(ReaperTrim) — 초승달 등 · 갈고리 등.
    물미 = 세 가닥 꼰 쇠 띠 바구니(y -1.15 ~ -0.52) + 매듭 + 벼린 원뿔 끝(y -1.66).
  색: 한 빛깔(차가운 회청 강철)의 명도 차이만 — 빛(Neon) 없음.
묶음: ReaperBlade(검게 그을린 강철 판) · ReaperEdge(벼린 날·끝 가시) · ReaperShaft(자루) · ReaperTrim(고리·바구니·매듭) · ReaperWrap(손 감개)
skin · spline 은 다른 무기(hq_Rapier·Odachi·Greatsword·MasonHammer·Orbs·PickStaff·PilgrimNails)가 가져다 쓴다 — 모양·동작을 바꾸지 말 것.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


def skin(H, name, key, rgb, metal, rough, bump=1.0):
    """텍스처 결(법선)만 빌리고 색은 평평하게 — 옅은 가죽·은처럼 기존 텍스처 색이 안 맞을 때."""
    O = H.O
    if name in O.MATERIALS:
        return name
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    b = nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = tuple((c / 255.0) ** 2.2 for c in rgb) + (1.0,)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    t = nodes.new("ShaderNodeTexImage")
    t.image = O.IMAGES[key + "_NOR"]
    nm = nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = bump
    links.new(t.outputs["Color"], nm.inputs["Color"])
    links.new(nm.outputs["Normal"], b.inputs["Normal"])
    O.MATERIALS[name] = m
    O.MATS[name] = (key, O.MATS[key][1])
    return name


def spline(ctrl, n):
    """Catmull-Rom 으로 조절점을 지나는 n 점."""
    P = [Vector(c) for c in ctrl]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    segs = len(ctrl) - 1
    out = []
    for i in range(n):
        u = i / (n - 1) * segs
        k = min(int(u), segs - 1)
        t = u - k
        p0, p1, p2, p3 = P[k:k + 4]
        out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return out


def sm(e0, e1, x):
    t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ═════════════════════════════ 머리 판 윤곽 (z, y) — 손 조절점 ═════════════════════════════
STEP = 0.02                      # 윤곽 점 간격


def resample(pts, step=STEP):
    P = np.asarray(pts, float)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    d = np.linspace(0.0, cum[-1], max(2, int(math.ceil(cum[-1] / step)) + 1))
    return np.stack([np.interp(d, cum, P[:, 0]), np.interp(d, cum, P[:, 1])], 1)


def curve(ctrl):
    """부드러운 곡선(Catmull-Rom) — 끝점은 조절점 그대로."""
    return resample([(p.x, p.y) for p in spline([Vector(c) for c in ctrl], 40 * len(ctrl))])


def poly(ctrl):
    """꺾인 선 — 톱니·볏 꼭지를 날카롭게 둔다."""
    out = [np.asarray(ctrl[:1], float)]
    for a, b in zip(ctrl, ctrl[1:]):
        out.append(resample([a, b])[1:])
    return np.concatenate(out)


def NR(y):
    """목의 +Z 쪽 선(위로 넓어진다)."""
    return 0.095 + 0.1 * max((y - 3.25) / 0.77, 0.0) ** 1.5


def NL(y):
    return -(0.095 + 0.065 * max((y - 3.25) / 0.57, 0.0) ** 1.5)


# 톱니 (밑 y, 밑 폭, 높이) — 꼭지는 바깥·아래로 누운 미늘. 머리 쪽으로 갈수록 크다.
R_TEETH = [(3.33, 0.065, 0.045), (3.44, 0.07, 0.055), (3.555, 0.075, 0.066), (3.67, 0.08, 0.077), (3.785, 0.085, 0.088), (3.9, 0.09, 0.1)]
L_TEETH = [(3.36, 0.06, 0.032), (3.47, 0.065, 0.04), (3.585, 0.07, 0.048), (3.7, 0.075, 0.056)]

HOOK_EDGE = [(0.195, 4.02), (0.24, 4.1), (0.4, 4.14), (0.56, 4.07), (0.68, 3.92), (0.75, 3.74), (0.78, 3.55)]     # 목 → 갈고리 끝(안쪽 벼린 날)
HOOK_BACK = [(0.78, 3.55), (0.84, 3.72), (0.86, 3.92), (0.8, 4.15), (0.66, 4.36), (0.46, 4.52), (0.3, 4.6)]
CREST = [(0.3, 4.6), (0.37, 4.73), (0.1, 4.68)]                                                                       # 뒤(+Z)로 누운 낮은 가시
CRES_BACK = [(0.1, 4.68), (-0.3, 4.69), (-0.8, 4.63), (-1.3, 4.49), (-1.8, 4.25), (-2.22, 3.91), (-2.52, 3.5), (-2.68, 3.22), (-2.7, 2.98)]
CRES_EDGE = [(-2.7, 2.98), (-2.6, 3.2), (-2.4, 3.43), (-2.05, 3.7), (-1.6, 3.9), (-1.1, 4.0), (-0.7, 4.02), (-0.45, 3.97)]   # 끝 → 뿌리
FLARE = [(-0.45, 3.97), (-0.3, 3.93), (-0.2, 3.87), (NL(3.82), 3.82)]

# 2026-12-18 사용자 "대낫 날 부분도 크기를 1.1배쯤 키우고": 머리 판(초승달·갈고리·볏·구멍)을 목 위 점(0, 3.82) 둘레로 키운다.
# 목에 붙는 두 끝점(HOOK_EDGE 처음 · FLARE 끝)은 그대로 둬서 목·톱니·자루와 어긋나지 않는다.
BLADE_SCALE, BLADE_PIVOT = 1.1, (0.0, 3.82)


def big(p):
    return (BLADE_PIVOT[0] + (p[0] - BLADE_PIVOT[0]) * BLADE_SCALE, BLADE_PIVOT[1] + (p[1] - BLADE_PIVOT[1]) * BLADE_SCALE)


HOOK_EDGE = HOOK_EDGE[:1] + [big(p) for p in HOOK_EDGE[1:]]
HOOK_BACK, CREST, CRES_BACK, CRES_EDGE = ([big(p) for p in L] for L in (HOOK_BACK, CREST, CRES_BACK, CRES_EDGE))
FLARE = [big(p) for p in FLARE[:-1]] + FLARE[-1:]


def outline():
    """바깥 윤곽(반시계) + 이름 붙은 구간 [(시작, 끝)] — 이웃 구간은 끝점을 나눠 갖는다."""
    right = [(NR(3.25), 3.25)]
    for y0, w, h in R_TEETH:
        right += [(NR(y0), y0), (NR(y0) + h, y0 - 0.35 * h), (NR(y0 + w), y0 + w)]
    right.append((NR(4.02), 4.02))
    left = [(NL(3.82), 3.82)]
    for y0, w, h in reversed(L_TEETH):
        left += [(NL(y0 + w), y0 + w), (NL(y0) - h, y0 - 0.35 * h), (NL(y0), y0)]
    left.append((NL(3.25), 3.25))
    pieces = [("bottomR", poly([(0.0, 3.13), (NR(3.25), 3.25)])), ("neckR", poly(right)),
              ("hook_edge", curve(HOOK_EDGE)), ("hook_back", curve(HOOK_BACK)), ("crest", poly(CREST)),
              ("cres_back", curve(CRES_BACK)), ("cres_edge", curve(CRES_EDGE)), ("flare", curve(FLARE)),
              ("neckL", poly(left)), ("bottomL", poly([(NL(3.25), 3.25), (0.0, 3.13)]))]
    pts, rng = [], {}
    for name, p in pieces:
        start = max(len(pts) - 1, 0)
        pts.extend(p if not pts else p[1:])
        rng[name] = (start, len(pts) - 1)
    outer = np.asarray(pts[:-1])                     # 마지막 점 = 첫 점
    area = 0.5 * np.sum(outer[:, 0] * np.roll(outer[:, 1], -1) - np.roll(outer[:, 0], -1) * outer[:, 1])
    assert area > 0, "윤곽은 반시계여야 한다"
    return outer, rng


def hole(c, rx, ry, ang, kind, n=44):
    """구멍(시계 방향) — kind "tear": +rx 쪽이 뾰족한 눈물 · "lens": 위아래가 뾰족한 아몬드. ang = 긴 축 각도."""
    pts = []
    ca, sa = math.cos(ang), math.sin(ang)
    for k in range(n):
        th = -2 * math.pi * k / n
        if kind == "tear":
            a, b = rx * math.cos(th), ry * math.sin(th) * abs(math.sin(th / 2))
        else:
            a, b = rx * math.cos(th), ry * math.sin(th) * abs(math.sin(th))
        pts.append((c[0] + a * ca - b * sa, c[1] + a * sa + b * ca))
    return np.asarray(pts)


HOLES = [lambda: hole(big((-0.62, 4.33)), 0.21 * BLADE_SCALE, 0.13 * BLADE_SCALE, math.pi + 0.26, "tear"),     # 초승달 뿌리의 큰 눈물 구멍(끝이 날 쪽)
         lambda: hole(big((-0.17, 4.47)), 0.12 * BLADE_SCALE, 0.085 * BLADE_SCALE, math.pi + 0.12, "tear"),     # 그 뒤 작은 눈물 — 등 선을 따라 작아지는 줄
         lambda: hole(big((0.4, 4.33)), 0.085 * BLADE_SCALE, 0.06 * BLADE_SCALE, math.atan2(-0.83, 0.55), "tear")]   # 갈고리로 넘어가는 가장 작은 눈물(끝이 갈고리 쪽)


# ═════════════════════════════ 2D 거리 도구(numpy) ═════════════════════════════

def nearest(Q, A, B):
    """점 Q → 선분(A→B)들 중 가장 가까운 것: 거리, 선분 번호, 선분 안 몫."""
    AB = B - A
    L2 = np.maximum((AB ** 2).sum(1), 1e-12)
    bd, bi, bt = np.empty(len(Q)), np.empty(len(Q), int), np.empty(len(Q))
    for s in range(0, len(Q), 512):
        q = Q[s:s + 512, None, :]
        t = np.clip(((q - A) * AB).sum(2) / L2, 0.0, 1.0)
        d = np.linalg.norm(q - (A + t[..., None] * AB), axis=2)
        i = d.argmin(1)
        r = np.arange(len(i))
        bd[s:s + 512], bi[s:s + 512], bt[s:s + 512] = d[r, i], i, t[r, i]
    return bd, bi, bt


def along(Q, P):
    """열린 선 P 까지 거리와 그 선 위 몫(0 = 첫 점, 1 = 끝 점)."""
    d, i, t = nearest(Q, P[:-1], P[1:])
    seg = np.linalg.norm(P[1:] - P[:-1], axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    return d, (cum[i] + t * seg[i]) / cum[-1]


def inside(Q, loops):
    c = np.zeros(len(Q), bool)
    for L in loops:
        A, B = L, np.roll(L, -1, 0)
        dy = np.where(np.abs(B[:, 1] - A[:, 1]) < 1e-12, 1e-12, B[:, 1] - A[:, 1])
        for s in range(0, len(Q), 512):
            q = Q[s:s + 512, None, :]
            cross = ((A[:, 1] > q[..., 1]) != (B[:, 1] > q[..., 1])) & (q[..., 0] < A[:, 0] + (q[..., 1] - A[:, 1]) * (B[:, 0] - A[:, 0]) / dy)
            c[s:s + 512] ^= (cross.sum(1) % 2).astype(bool)
    return c


def left_normals(L, closed=True):
    """윤곽 점마다 왼쪽 법선 = 판 속(바깥 윤곽 반시계·구멍 시계)."""
    prev, nxt = np.roll(L, 1, 0), np.roll(L, -1, 0)
    if not closed:
        prev[0], nxt[-1] = L[0], L[-1]
    t = nxt - prev
    t /= np.linalg.norm(t, axis=1)[:, None]
    return np.stack([-t[:, 1], t[:, 0]], 1)


# ═════════════════════════════ 판 두께 ═════════════════════════════
RIM = 0.035                      # 둥근 등의 반지름
G_CE, G_HE = 0.165, 0.094         # 벼린 띠 폭 — 초승달 안날 · 갈고리 안쪽
# 등 홈은 2026-12-17 뺐다: 들쭉날쭉한 삼각형 + 35° 매끈 경계로 멀리서 끊긴 점선처럼 보였다 → 등 선(bead_lines)으로 대신
HEAD_C = np.array([0.0, 4.3])


class Plate:
    def __init__(self):
        self.outer, self.rng = outline()
        self.holes = [f() for f in HOLES]
        self.loops = [self.outer] + self.holes
        self.A = np.concatenate(self.loops)
        self.B = np.concatenate([np.roll(L, -1, 0) for L in self.loops])
        self.HA = np.concatenate(self.holes)
        self.HB = np.concatenate([np.roll(L, -1, 0) for L in self.holes])
        sl = lambda k: self.outer[self.rng[k][0]:self.rng[k][1] + 1]
        self.ce, self.he, self.bk, self.hb = sl("cres_edge"), sl("hook_edge"), sl("cres_back"), sl("hook_back")

    def sdist(self, Q):
        return nearest(Q, self.A, self.B)[0]

    def field(self, Q):
        """점마다 반두께 t 와 벼린 띠 여부."""
        d = self.sdist(Q)
        dh = nearest(Q, self.HA, self.HB)[0]
        d_ce, s_ce = along(Q, self.ce)          # s 0 = 끝, 1 = 뿌리
        d_he, s_he = along(Q, self.he)          # s 0 = 목, 1 = 갈고리 끝
        T0 = 0.054 - 0.036 * sm(0.5, 2.9, np.linalg.norm(Q - HEAD_C, axis=1))
        rim = T0 * np.sqrt(1.0 - (1.0 - np.clip(d / RIM, 0, 1)) ** 2)
        f_ce = 1.0 - sm(0.82, 0.97, s_ce)
        wedge = lambda dd: T0 * (1.0 - 0.36 * (1.0 - sm(0.0, 0.3, dd)) * f_ce)
        G1 = G_CE * f_ce
        G2 = G_HE * sm(0.12, 0.4, s_he)
        t = np.minimum(rim, wedge(d_ce))
        b1 = d_ce < G1
        t = np.where(b1, np.minimum(t, wedge(G1) * d_ce / np.maximum(G1, 1e-6)), t)
        b2 = d_he < G2
        t = np.where(b2, np.minimum(t, T0 * d_he / np.maximum(G2, 1e-6)), t)
        t = t + 0.0065 * np.exp(-((dh - 0.026) / 0.011) ** 2)
        edge = (b1 & (G1 > 0.006)) | (b2 & (G2 > 0.006))
        return np.maximum(t, 0.0012), edge

    def steiner(self):
        """속 점: 윤곽 안쪽 고리 · 갈아낸 선 · 성긴 격자. [(점들, 표, 원래 번호)] — 표 1 = 갈아낸 선(벼린 띠 경계, 제약 선으로 잇는다)."""
        out = []
        for L, offs in [(self.outer, (0.007, 0.018, 0.035))] + [(h, (0.007, 0.016, 0.026, 0.036, 0.05)) for h in self.holes]:
            n = left_normals(L)
            for off in offs:
                q = L + n * off
                keep = inside(q, self.loops) & (np.abs(self.sdist(q) - off) < 0.3 * off)
                out.append((q[keep], 0, None))
        for P, G, fade in ((self.ce, G_CE, lambda s: 1.0 - sm(0.82, 0.97, s)), (self.he, G_HE, lambda s: sm(0.12, 0.4, s))):
            seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
            s = np.concatenate([[0.0], np.cumsum(seg)]) / seg.sum()
            g = G * fade(s)
            q = P + left_normals(P, False) * g[:, None]
            keep = (g > 0.006) & inside(q, self.loops)
            keep &= self.sdist(q) > 0.5 * g
            out.append((q[keep], 1, np.nonzero(keep)[0]))
        lo, hi = self.outer.min(0), self.outer.max(0)
        zz, yy = np.meshgrid(np.arange(lo[0], hi[0], 0.06), np.arange(lo[1], hi[1], 0.052))
        zz = zz + (np.arange(zz.shape[0]) % 2)[:, None] * 0.03
        q = np.stack([zz.ravel(), yy.ravel()], 1)
        q = q[inside(q, self.loops)]
        out.append((q[self.sdist(q) > 0.045], 0, None))
        return out


def plate_mesh(H):
    """머리 판을 짓는다 → ReaperBlade(몸) · ReaperEdge(벼린 띠) 두 조각."""
    pl = Plate()
    loops = pl.loops
    NB = sum(len(L) for L in loops)
    where = {}                                    # 윤곽 점 번호 → (고리, 고리 안 번호)
    k = 0
    edges = []
    for li, L in enumerate(loops):
        for j in range(len(L)):
            where[k + j] = (li, j)
            edges.append((k + j, k + (j + 1) % len(L)))
        k += len(L)
    bnd = np.concatenate(loops)

    # 속 점 — 갈아낸 선을 먼저 넣고, 이미 있는 점에 너무 가까운 점은 버린다(칸 나눔 해시)
    MIN = 0.0045
    grid = {}

    def near(p):
        cx, cy = int(math.floor(p[0] / MIN)), int(math.floor(p[1] / MIN))
        return any(np.hypot(*(q - p)) < MIN for i in (-1, 0, 1) for j in (-1, 0, 1) for q in grid.get((cx + i, cy + j), ()))

    def put(p):
        grid.setdefault((int(math.floor(p[0] / MIN)), int(math.floor(p[1] / MIN))), []).append(p)

    for p in bnd:
        put(p)
    kept, guide = [], []                          # guide = 갈아낸 선 토막들 — 그 곁 0.009 안의 속 점은 버린다(가는 조각 삼각형 방지)
    for q, tag, idx in sorted(pl.steiner(), key=lambda g: -g[1]):
        prev = None
        if tag == 0 and guide:
            GA, GB = np.array([a for a, _ in guide]), np.array([b for _, b in guide])
            q = q[nearest(q, GA, GB)[0] > 0.009]
        for p, oi in zip(q, idx if idx is not None else [None] * len(q)):
            if near(p):
                prev = None
                continue
            put(p)
            kept.append(p)
            k = len(bnd) + len(kept) - 1
            if tag == 1 and prev is not None and oi == prev[1] + 1:
                edges.append((prev[0], k))       # 갈아낸 선 = 제약 선 — 어떤 삼각형도 띠 경계를 가로지르지 않는다
                guide.append((kept[prev[0] - len(bnd)], p))
            prev = (k, oi) if tag == 1 else None
    steiner = np.asarray(kept)

    # 들로네 — 윤곽 점끼리 가로지르는 줄(좁은 톱니 끝 등)이 생기면 그 가운데에 점을 더해 다시 돈다
    extra = np.zeros((0, 2))
    for _ in range(6):
        coords = np.concatenate([bnd, steiner, extra])
        ov, oe, of, ovo, oeo, ofo = delaunay_2d_cdt([Vector((float(a), float(b))) for a, b in coords], edges, [], 0, 1e-7)
        V = np.array([(v.x, v.y) for v in ov])
        orig = [min(o) if o else -1 for o in ovo]
        F = np.array([f for f in of if len(f) == 3])
        F = F[inside(V[F].mean(1), loops)]
        isb = np.array([0 <= o < NB for o in orig])
        chords = set()
        for f in F:
            for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
                if isb[a] and isb[b]:
                    (la, ja), (lb, jb) = where[orig[a]], where[orig[b]]
                    n = len(loops[la])
                    if la != lb or (ja - jb) % n not in (1, n - 1):
                        chords.add((min(a, b), max(a, b)))
        if not chords:
            break
        extra = np.concatenate([extra, np.array([(V[a] + V[b]) / 2 for a, b in chords])])
    assert not chords, "윤곽을 가로지르는 줄이 남았다"

    t = pl.field(V)[0]
    t[isb] = 0.0
    edge = pl.field(V[F].mean(1))[1]               # 삼각형 가운데로 띠 여부 — 갈아낸 선이 제약 선이라 깔끔히 갈린다

    bm = bmesh.new()
    top = [bm.verts.new(H.R(float(t[i]), float(V[i, 1]), float(V[i, 0]))) for i in range(len(V))]
    bot = [top[i] if isb[i] else bm.verts.new(H.R(-float(t[i]), float(V[i, 1]), float(V[i, 0]))) for i in range(len(V))]
    for (a, b, c), e in zip(F, edge):
        mi = 1 if e else 0
        f1 = bm.faces.new((top[a], top[b], top[c]))
        f2 = bm.faces.new((bot[c], bot[b], bot[a]))
        f1.material_index = f2.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for mi, mat in ((0, "ReaperBlade"), (1, "ReaperEdge")):
        b2 = bm.copy()
        bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.material_index != mi], context="FACES")
        me = bpy.data.meshes.new("Plate" + mat)
        b2.to_mesh(me)
        b2.free()
        ob = bpy.data.objects.new("Plate" + mat, me)
        H.O.scol().objects.link(ob)
        H.O.finish(ob, H.HOST, mat, 0)
    bm.free()
    return pl


def bead_lines(H, pl):
    """판 양면, 등에서 조금 안쪽을 따라 가는 쇠 선 — 두께장 위에 반쯤 묻혀 끝이 가늘어진다."""
    for P, off, s0, s1, r0 in ((pl.bk, 0.085, 0.04, 0.86, 0.0095), (pl.hb, 0.06, 0.18, 0.9, 0.008)):
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
        s = np.concatenate([[0.0], np.cumsum(seg)]) / seg.sum()
        q = P + left_normals(P, False) * off
        keep = (s >= s0) & (s <= s1)
        q = resample(q[keep], 0.035)
        t = pl.field(q)[0]
        rad = lambda u, r0=r0: r0 * (0.35 + 0.65 * math.sin(math.pi * min(max(u, 0.0), 1.0)) ** 0.5)
        for sx in (1, -1):
            pts = [H.R(sx * (float(tt) - 0.003), float(p[1]), float(p[0])) for p, tt in zip(q, t)]
            H.tube("Bead", "ReaperTrim", pts, rad, 8, 0)


# ═════════════════════════════ 자루 · 물미 ═════════════════════════════

def shaft(H):
    # 곧고 가는 자루 — 꼭대기는 판 가운데로 솟은 둥근 머리(덩어리 위 동그란 돋을새김)
    H.lathe("Snath", "ReaperShaft", [(0.0, -1.3), (0.08, -1.29), (0.08, 1.0), (0.078, 3.0), (0.076, 4.04), (0.062, 4.14), (0.0, 4.19)], 20, 1)
    # 목 밑 고리(판의 뾰족한 밑을 문다)
    H.lathe("NeckCollar", "ReaperTrim", [(0.074, 3.08), (0.092, 3.095), (0.096, 3.125), (0.088, 3.15), (0.1, 3.18), (0.104, 3.225),
                                         (0.098, 3.27), (0.082, 3.29)], 18, 1)
    # 손 감개 + 끝 고리
    for y0, y1 in ((-0.25, 0.35), (1.1, 1.6)):
        H.wrap("Grip", "ReaperWrap", y0, y1, 0.09, 0.007, 0.036, 18)
        for y in (y0 - 0.022, y1 + 0.022):
            H.ring("GripRing", "ReaperTrim", y, 0.104, 0.034, 16)
    # 긴 위 자루를 끊는 가는 고리 한 쌍
    for y in (2.3, 2.38):
        H.ring("ShaftRing", "ReaperTrim", y, 0.094, 0.03, 16)

    # 물미: 위아래 고리 + 세 가닥 꼰 쇠 띠 바구니 + 매듭 + 벼린 원뿔
    H.lathe("CageTop", "ReaperTrim", [(0.076, -0.55), (0.1, -0.535), (0.108, -0.5), (0.1, -0.475), (0.112, -0.455), (0.104, -0.425), (0.08, -0.41)], 20, 1)
    H.lathe("CageBot", "ReaperTrim", [(0.08, -1.13), (0.104, -1.145), (0.112, -1.17), (0.1, -1.19), (0.108, -1.215), (0.1, -1.24), (0.076, -1.25)], 20, 1)
    y0, y1, turns = -1.19, -0.49, 1.15
    for k in range(3):
        st = []
        N = 30
        for i in range(N + 1):
            u = i / N
            th = 2 * math.pi * (k / 3 + turns * u)
            r = 0.088 + 0.058 * math.sin(math.pi * u) ** 0.7
            radial = Vector((math.cos(th), 0.0, math.sin(th)))
            tang = Vector((-math.sin(th) * r * 2 * math.pi * turns, y1 - y0, math.cos(th) * r * 2 * math.pi * turns)).normalized()
            wd = radial.cross(tang).normalized()
            hw, ht = 0.026 * (0.7 + 0.3 * math.sin(math.pi * u)), 0.011
            sec = [(hw, 0.0), (hw * 0.8, ht), (0.0, ht * 1.15), (-hw * 0.8, ht), (-hw, 0.0), (-hw * 0.8, -ht), (0.0, -ht * 1.15), (hw * 0.8, -ht)]
            c = radial * r + Vector((0.0, y0 + (y1 - y0) * u, 0.0))
            st.append((H.R(*c), tuple(wd), tuple(radial), sec))
        H.sweep("Cage", "ReaperTrim", st, 1)
    H.lathe("Knob", "ReaperTrim", [(0.076, -1.24), (0.098, -1.26), (0.114, -1.29), (0.11, -1.325), (0.09, -1.35), (0.07, -1.365), (0.0, -1.37)], 20, 1)
    H.lathe("ButtSpike", "ReaperEdge", [(0.0, -1.35), (0.07, -1.355), (0.066, -1.39), (0.056, -1.44), (0.042, -1.5), (0.026, -1.565), (0.011, -1.625), (0.0, -1.66)], 24, 0)


# ═════════════════════════════ 짓기 ═════════════════════════════

def build(H):
    H.piece("Scythe", "Main")
    # 판·자루는 결 없는 평평한 쇠 — 상자 UV 결은 둥근 등에서 이음매가 보여 점선·얼룩처럼 비쳤다
    H.flat("ReaperBlade", (52, 56, 66), 0.34, 1.0)
    H.flat("ReaperShaft", (34, 36, 43), 0.42, 0.9)
    skin(H, "ReaperTrim", "Iron", (96, 102, 116), 1.0, 0.3, 0.2)
    skin(H, "ReaperWrap", "GloveLeather", (44, 46, 54), 0.0, 0.7, 0.8)
    H.flat("ReaperEdge", (178, 186, 200), 0.18, 1.0)

    pl = plate_mesh(H)
    bead_lines(H, pl)
    shaft(H)

    # 보고: 날 가장 낮은 점 · 가장 먼 z · 트레일 소켓(초승달 날 가운데 줄 — 안날 점과 그 맞은편 등 점의 가운데)
    lo = min(pl.ce, key=lambda p: p[1])
    seg = np.linalg.norm(np.diff(pl.ce, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg)]) / seg.sum()
    nrm = left_normals(pl.ce, False)
    sock = {}
    for name, s in (("Base", 0.86), ("Tip", 0.07)):
        i = int(np.searchsorted(cum, s))
        p, n = pl.ce[i], nrm[i]
        w = 0.0
        while inside(np.array([p + n * (w + 0.005)]), pl.loops)[0]:
            w += 0.005
        sock[name] = p + n * (w / 2)
    print("  Scythe 날: 가장 낮은 점 y %.2f (z %.2f) · 가장 먼 z %.2f · 갈고리 끝 z %.2f"
          % (lo[1], lo[0], pl.outer[:, 0].min(), pl.outer[:, 0].max()))
    print("  Scythe 소켓: Base (0, %.2f, %.2f) · Tip (0, %.2f, %.2f)" % (sock["Base"][1], sock["Base"][0], sock["Tip"][1], sock["Tip"][0]))
