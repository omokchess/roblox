# -*- coding: utf-8 -*-
"""
hq_Bloodsword — 광전사 '피의 참마대검' 2판(2026-12-18, 아트).
  사용자: "버서커 대검 날 비율이 너무 작아. 손잡이 부분은 1/4정도만 남게 해서 대검은 다시 구성해줘." (1판 = 자루가 절반)
  치수(모션이 이 숫자로 만들어진다 — 바꾸지 말 것): 자루끝 y -1.15 ~ -0.92 · 손잡이 y -0.92 ~ 0.30(반지름 ≤ 0.13, 오른손 y 0 · 왼손 y -0.65)
    · 코등이 y 0.30 ~ 0.50 · 날 y 0.50 ~ 5.30. 온 길이 6.45, 자루 몫 22 %.
  날 = 앞이 무거운 푸주칼 꼴 외날: 뿌리 폭 1.15 → y 4 께 1.5, 등은 위에서 비스듬히 잘려 끝이 날 쪽(-Z)에 선다.
    실루엣 하나 = 등에 파인 큰 살고리(손잡이 쪽으로 굽은 갈고리 — 뽑을 때 찢는다).
    날 판은 2D 윤곽(손 조절점) → 제약 들로네 → 점마다 반두께(field): 두꺼운 등 · 모 딴 등 모서리 · 두 단으로 간 날 · 파인 피 홈과 새긴 룬(바닥이 빛난다)
    · 이 빠진 자리는 실제로 깨진 면(벽)이 선다.
묶음: BloodSteel(검은 쇠 날 몸) · WornEdge(간 날·갈고리 안날·잘린 끝) · BlackIron(검게 그을린 쇠 장식) · DarkLeather(검은 가죽) · BloodCord(핏빛 끈) · BloodRune(붉은 빛 — Neon)
  (이름이 다른 무기와 겹치면 한 번에 돌릴 때 재질이 섞이므로 대검만의 이름)
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

from hq_Scythe import along, curve, inside, left_normals, nearest, skin, sm

# ═════════════════════════════ 날 윤곽 (z, y) — 손 조절점, 시계 방향(판 속 = 오른쪽) ═════════════════════════════
TIP = (-0.5, 5.3)
ROOT = 0.46                                         # 코등이 속에서 시작
EDGE = [(-0.62, ROOT), (-0.65, 1.1), (-0.71, 1.9), (-0.79, 2.7), (-0.88, 3.4), (-0.94, 3.95), (-0.945, 4.25), (-0.905, 4.6), (-0.79, 4.94), TIP]
CLIP = [TIP, (-0.23, 4.95), (0.08, 4.64), (0.44, 4.4)]                                                     # 비스듬히 잘린 등(살짝 오목)
BARB = [(0.44, 4.4), (0.52, 4.22), (0.565, 3.95), (0.57, 3.6)]                                              # 갈고리 바깥 등 → 갈고리 끝
BITE = [(0.57, 3.6), (0.49, 3.8), (0.375, 3.96), (0.25, 4.02), (0.17, 3.94), (0.15, 3.78), (0.19, 3.6), (0.29, 3.43), (0.47, 3.28)]   # 갈고리 안날
SPINE = [(0.47, 3.28), (0.46, 2.7), (0.465, 2.0), (0.49, 1.2), (0.53, ROOT)]
# 이 빠진 자리: (y, [(날을 따라 어긋남, 깊이)]) — 손으로 고른 깨진 꼴
CHIPS = [(1.52, [(-0.05, 0), (-0.01, 0.05), (0.05, 0)]),
         (2.3, [(-0.1, 0), (-0.05, 0.05), (-0.015, 0.085), (0.05, 0.03), (0.07, 0)]),
         (3.02, [(-0.14, 0), (-0.08, 0.075), (-0.02, 0.12), (0.02, 0.085), (0.09, 0.05), (0.12, 0)]),
         (3.27, [(-0.04, 0), (0.0, 0.045), (0.03, 0)]),
         (4.02, [(-0.06, 0), (-0.02, 0.06), (0.03, 0.045), (0.07, 0)]),
         (4.72, [(-0.05, 0), (0.0, 0.05), (0.04, 0)])]
FULLER = np.array([(0.235, 1.0), (0.215, 3.14)])     # 피 홈 가운데 줄
FW, FS, FD = 0.034, 0.03, 0.03                       # 홈 바닥 반폭 · 벽 폭 · 깊이
RW, RS, RD = 0.022, 0.016, 0.018                     # 룬 획 바닥 반폭 · 벽 폭 · 깊이
RUNE_Z, RUNE_H = -0.18, 0.2                          # 룬 줄 자리 · 반높이
GLYPHS = [(1.62, [[(0, -1), (0, 1)], [(0, 0.1), (-0.62, 0.9)], [(0, 0.1), (0.62, 0.9)]]),            # ᛉ
          (2.2, [[(0, -1), (0, 1)], [(0, 1), (-0.6, 0.35)], [(0, 1), (0.6, 0.35)]]),                  # ᛏ
          (2.78, [[(0, -1), (0, 1)], [(0, 0.68), (0.6, 0.12), (0, -0.44)]])]                          # ᚦ


def chipped(E):
    """날 선에 이 빠진 자리를 넣는다."""
    n = -left_normals(E, False)
    out, i = [], 0
    for yc, pts in CHIPS:
        a, b = yc + pts[0][0], yc + pts[-1][0]
        while E[i][1] < a:
            out.append(E[i])
            i += 1
        while i < len(E) and E[i][1] <= b:
            i += 1
        for dy, dep in pts:
            k = int(np.argmin(np.abs(E[:, 1] - (yc + dy))))
            z = np.interp(yc + dy, E[:, 1], E[:, 0])
            out.append(np.array([z, yc + dy]) + n[k] * dep)
    out.extend(E[i:])
    return np.array(out)


def offset(P, w):
    """열린 선 P 를 판 속으로 w(점마다) 민 선 — 뾰족한 모서리에서 접히는 점은 버린다."""
    q = P - left_normals(P, False) * w[:, None]
    keep = nearest(q, P[:-1], P[1:])[0] > 0.93 * w
    return q, keep


class Blade:
    def __init__(self):
        self.E = curve(EDGE)
        back = [curve(c) for c in (CLIP, BARB, BITE, SPINE)]
        self.S = np.concatenate([back[0]] + [b[1:] for b in back[1:]])
        n = np.cumsum([len(back[0]) - 1] + [len(b) - 1 for b in back[1:]])
        self.n_clip, self.n_barb, self.n_bite = n[0], n[1], n[2]
        idx = np.arange(len(self.S), dtype=float)
        # 등 모서리: 여느 등 = 45° 모 딴 0.032, 잘린 끝·갈고리 안 = 넓게 벼려 얇다(갈고리 바깥 등은 끝으로 가며 벼려진다)
        sharp = np.where(idx < n[0], 1.0, np.where(idx < n[1], sm(n[0] + 12, n[1], idx), np.where(idx < n[2], 1.0, 0.0)))
        wide = np.where(idx <= n[0] + 3, 0.12, 0.075)
        self.cw = 0.032 + (wide - 0.032) * sharp
        self.ct = sharp                                # 0 = 두꺼운 등, 1 = 벼린 등
        self.outer = np.concatenate([chipped(self.E), self.S[1:]])
        self.strokes = [(np.array([(RUNE_Z + a * RUNE_H, yc + b * RUNE_H * 1.05) for a, b in st])) for yc, g in GLYPHS for st in g]

    def grind(self, s):
        """간 날 폭 — 뿌리에서 솟아나 위로 조금씩 넓어지고, 손으로 친 듯 살짝 출렁인다."""
        return (0.1 + 0.1 * sm(0.03, 0.16, s) + 0.06 * sm(0.2, 0.8, s)) + 0.008 * np.sin(s * 37) * np.sin(s * 11 + 1)

    def base(self, Q):
        t = 0.09 - 0.012 * sm(0.5, 3.6, Q[:, 1]) - 0.036 * sm(3.6, 5.3, Q[:, 1])
        claw = np.linalg.norm(Q - np.array(BITE[0]), axis=1)                # 갈고리 끝으로 가며 얇아진다
        return t * (0.7 + 0.3 * np.clip((Q[:, 0] + 0.65) / 1.1, 0, 1)) * (0.25 + 0.75 * sm(0.0, 0.5, claw))

    def cut(self, Q):
        """홈·룬: (파인 깊이, 빛나는 바닥인가)."""
        df = nearest(Q, FULLER[:1], FULLER[1:])[0]
        A = np.concatenate([s[:-1] for s in self.strokes])
        B = np.concatenate([s[1:] for s in self.strokes])
        dr = nearest(Q, A, B)[0]
        dep = np.maximum(FD * np.clip((FW + FS - df) / FS, 0, 1), RD * np.clip((RW + RS - dr) / RS, 0, 1))
        return dep, (df < FW) | (dr < RW)

    def field(self, Q):
        """점마다 반두께."""
        t = self.base(Q) - self.cut(Q)[0]
        de, se = along(Q, self.E)
        b = self.grind(se)
        prof = np.where(de < 0.045, de * 0.36, 0.0162 + (t - 0.0162) * np.clip((de - 0.045) / (b - 0.045), 0, 1))
        t = np.minimum(t, prof)
        ds, i, u = nearest(Q, self.S[:-1], self.S[1:])
        cw = self.cw[i] + (self.cw[i + 1] - self.cw[i]) * u
        ct = self.ct[i] + (self.ct[i + 1] - self.ct[i]) * u
        t0 = (1 - ct) * np.maximum(self.base(Q) - 0.03, 0.02) + ct * 0.006
        t = np.minimum(t, t0 + (self.base(Q) - t0) * np.clip(ds / cw, 0, 1))
        return np.maximum(t, 0.0015)


def capsule(P, r, n=7):
    """꺾은 선 토막마다 둥근 끝 고리."""
    out = []
    for a, b in zip(P[:-1], P[1:]):
        th = math.atan2(*(b - a)[::-1])
        ring = [b + r * np.array([math.cos(th + x), math.sin(th + x)]) for x in np.linspace(-math.pi / 2, math.pi / 2, n)]
        ring += [a - r * np.array([math.cos(th + x), math.sin(th + x)]) for x in np.linspace(-math.pi / 2, math.pi / 2, n)]
        out.append(np.array(ring))
    return out


def blade(H):
    bl = Blade()
    pts, cons = [], []

    def add(P, closed=False, keep=None):
        """점 줄을 제약 선으로 넣는다(keep 이 거짓인 점은 건너뛰고 잇는다)."""
        P = P if keep is None else P[keep]
        k = len(pts)
        pts.extend(P)
        cons.extend((k + i, k + i + 1) for i in range(len(P) - 1))
        if closed:
            cons.append((k + len(P) - 1, k))
        return k

    nb = len(bl.outer)
    add(bl.outer, True)
    tip = np.array(TIP)
    # 간 선 · 잔날 선(날 안쪽) — 끝·뿌리에서 판 밖이나 등 벼린 띠 안으로 나가는 점은 버린다
    seg = np.linalg.norm(np.diff(bl.E, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)]) / seg.sum()
    inner_clip, keep_clip = offset(bl.S, bl.cw)
    for w, pad in ((bl.grind(s), 0.0), (np.full(len(s), 0.045), 0.006)):
        q, keep = offset(bl.E, w)
        ds, i, _ = nearest(q, bl.S[:-1], bl.S[1:])
        keep &= inside(q, [bl.outer]) & (ds > bl.cw[i] * 0.98 + 0.004) & (nearest(q, bl.outer, np.roll(bl.outer, -1, 0))[0] > 0.004)
        keep &= q[:, 1] > ROOT + 0.01
        add(q, keep=keep)
    de, se = along(inner_clip, bl.E)
    keep_clip &= inside(inner_clip, [bl.outer]) & (de > bl.grind(se) + 0.004) & (inner_clip[:, 1] > ROOT + 0.01)
    add(inner_clip, keep=keep_clip)
    # 칼끝 능선: 간 날과 잘린 끝이 만나는 곧은 모서리(칼끝 → 검은 몸의 꼭지)
    peak = inner_clip[keep_clip][0]
    add(tip + (peak - tip) * np.linspace(0.12, 1.0, 9)[:, None])
    cons.append((int(np.argmin(np.linalg.norm(np.array(pts[:nb]) - tip, axis=1))), len(pts) - 9))
    # 갈고리 끝: 두 모서리 띠가 만나는 가운데 능선
    k = np.arange(1, 40)
    ridge, wide = (bl.S[bl.n_barb - k] + bl.S[bl.n_barb + k]) / 2, np.linalg.norm(bl.S[bl.n_barb - k] - bl.S[bl.n_barb + k], axis=1)
    add(ridge, keep=(wide > 0.012) & (wide < 0.097))
    for r in (FW, FW + FS):
        add(capsule(FULLER, r, 13)[0], True)
    for st in bl.strokes:
        for r in (RW, RW + RS):
            for c in capsule(st, r):
                add(c, True)
    # 성긴 속 점 — 긴 바늘 삼각형을 막아 면이 매끈하게
    C = np.array(pts)
    ca, cb = C[[a for a, _ in cons]], C[[b for _, b in cons]]
    zz, yy = np.meshgrid(np.arange(-1.0, 0.6, 0.09), np.arange(0.5, 5.3, 0.09))
    zz = zz + (np.arange(zz.shape[0]) % 2)[:, None] * 0.045
    q = np.stack([zz.ravel(), yy.ravel()], 1)
    q = q[inside(q, [bl.outer])]
    pts.extend(q[nearest(q, ca, cb)[0] > 0.03])

    ov, _, of, _, _, _ = delaunay_2d_cdt([Vector((float(a), float(b))) for a, b in pts], cons, [], 0, 1e-6)
    V = np.array([(v.x, v.y) for v in ov])
    F = []
    for f in of:
        F += [(f[0], f[i], f[i + 1]) for i in range(1, len(f) - 1)]
    F = np.array(F)
    F = F[inside(V[F].mean(1), [bl.outer])]
    t = bl.field(V)
    mid = V[F].mean(1)
    de, se = along(mid, bl.E)
    ds, i, _ = nearest(mid, bl.S[:-1], bl.S[1:])
    # 면 무리: 0 몸 · 1 간 날 · 2 빛나는 바닥 · 3 잔날 · 4 잘린 끝 · 5 갈고리 안날 — 무리마다 따로 잘라 그 사이 모서리가 또렷하다
    kind = np.where(de < bl.grind(se), np.where(de < 0.045, 3, 1), 0)
    side = (peak - tip)[0] * (mid - tip)[:, 1] - (peak - tip)[1] * (mid - tip)[:, 0]          # 칼끝 능선의 어느 쪽인가(+ = 등 쪽)
    rim = (ds < bl.cw[i]) & (side > 0)
    kind = np.where(rim & (i < bl.n_clip), 4, np.where(rim & (i >= bl.n_barb) & (i < bl.n_bite), 5, kind))
    kind = np.where(bl.cut(mid)[1], 2, kind)

    bm = bmesh.new()
    top = [bm.verts.new(H.R(float(tt), float(p[1]), float(p[0]))) for p, tt in zip(V, t)]
    bot = [bm.verts.new(H.R(-float(tt), float(p[1]), float(p[0]))) for p, tt in zip(V, t)]
    count = {}
    for (a, b, c), m in zip(F, kind):
        bm.faces.new((top[a], top[b], top[c])).material_index = m
        bm.faces.new((bot[c], bot[b], bot[a])).material_index = m
        for e in ((a, b), (b, c), (c, a)):
            count.setdefault(tuple(sorted(e)), []).append((e, m))
    for es in count.values():                          # 윤곽 둘레 벽(등 바닥 · 깨진 면)
        if len(es) == 1:
            (a, b), m = es[0]
            bm.faces.new((top[b], top[a], bot[a], bot[b])).material_index = m
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for mi, mat in enumerate(("BloodSteel", "WornEdge", "BloodRune", "WornEdge", "WornEdge", "WornEdge")):
        b2 = bm.copy()
        bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.material_index != mi], context="FACES")
        me = bpy.data.meshes.new("Blade%d" % mi)
        b2.to_mesh(me)
        b2.free()
        ob = bpy.data.objects.new("Blade%d" % mi, me)
        H.O.scol().objects.link(ob)
        H.O.finish(ob, H.HOST, mat, 0)
    bm.free()
    return bl


def build(H):
    R = H.R
    H.piece("Bloodsword", "Main")
    skin(H, "BloodSteel", "DarkSteel", (60, 56, 58), 1.0, 0.42, 0.25)
    H.flat("WornEdge", (200, 202, 208), 0.28, 1.0)
    skin(H, "DarkLeather", "Leather", (52, 34, 28), 0.0, 0.55)
    skin(H, "BloodCord", "Rope", (112, 20, 22), 0.0, 0.8)
    H.flat("BloodRune", (255, 46, 34), 0.4, 0.0, 5.0)
    skin(H, "BlackIron", "Iron", (70, 66, 66), 1.0, 0.42, 0.3)

    bl = blade(H)
    half = lambda y, z: float(bl.base(np.array([(z, y)]))[0])

    def rivet(x, y, z, r=0.034):
        for sx in (1, -1):
            H.lathe("Rivet", "BlackIron", [(0.0, -0.012), (r, -0.006), (r * 0.8, r * 0.5), (0.0, r * 0.8)], 10, 1, (sx * x, y, z), (sx, 0, 0))

    # ── 날 뿌리 쇠 소매 + 날 가운데로 뻗은 혀(날을 물어 잡는다) ──
    def clamp(y, zb, zf, grow):
        """날을 감싼 납작한 고리 단면 — zb 등 쪽, zf 날 쪽."""
        W, t = zb - zf, half(y, 0.4) + grow
        c = 0.035
        sec = [(0.0, t - c), (c, t), (W * 0.5, t), (W - c, t), (W, t - c), (W, c - t), (W - c, -t), (W * 0.5, -t), (c, -t), (0.0, c - t)]
        return (R(0, y, zb), (0, 0, -1), (1, 0, 0), sec)
    H.sweep("Sleeve", "BlackIron", [clamp(y, 0.53 + g, -0.63 - g, g) for y, g in ((0.46, 0.065), (0.52, 0.065), (0.535, 0.045), (0.645, 0.045), (0.66, 0.065), (0.7, 0.065), (0.72, 0.05), (0.725, 0.01))], sub=0)
    for z in (-0.5, -0.27, 0.17, 0.4):
        rivet(half(0.59, 0.4) + 0.045, 0.59, z, 0.042)
    zc = -0.05
    H.sweep("Tongue", "BlackIron", [clamp(y, zc + w, zc - w, 0.03) for y, w in ((0.66, 0.26), (0.74, 0.19), (0.84, 0.145), (0.98, 0.12), (1.1, 0.1), (1.2, 0.07), (1.27, 0.037))], sub=0)
    rivet(half(0.95, 0.4) + 0.03, 0.95, zc, 0.05)

    # ── 코등이: 두들긴 쇠 빗장 — 가운데 굵고 목이 졸렸다가 양 끝이 주먹처럼 뭉툭 ──
    GY = 0.4

    def bar(z, hx, hy, n=4.5, seg=28):
        out = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            cx, sy = math.cos(a), math.sin(a)
            out.append(R(math.copysign(abs(cx) ** (2 / n), cx) * hx, GY + math.copysign(abs(sy) ** (2 / n), sy) * hy, z))
        return out
    secs = [(-0.9, 0.1, 0.07), (-0.88, 0.14, 0.092), (-0.78, 0.155, 0.1), (-0.72, 0.145, 0.095), (-0.66, 0.125, 0.08), (-0.45, 0.15, 0.085), (-0.24, 0.2, 0.1),
            (-0.04, 0.215, 0.1), (0.16, 0.2, 0.1), (0.37, 0.15, 0.085), (0.56, 0.125, 0.08), (0.62, 0.145, 0.095), (0.68, 0.155, 0.1), (0.78, 0.14, 0.092), (0.8, 0.1, 0.07)]
    H.mesh("Guard", "BlackIron", [bar(*s) for s in secs], True, R(0, GY, -0.905), R(0, GY, 0.805))
    for z in (-0.31, 0.23):
        H.mesh("GuardBand", "BloodSteel", [bar(z + d, 0.19 + g, 0.094 + g * 0.3) for d, g in ((-0.035, 0.0), (-0.025, 0.02), (0.025, 0.02), (0.035, 0.0))], True)
    for sx in (1, -1):
        H.gem("GuardGem", R(sx * 0.212, GY, -0.04), 0.062, (sx, 0, 0), "BloodRune", "BlackIron", 14, 8)

    # ── 손잡이: 검은 가죽 심 + 핏빛 끈 마름모 감기 + 쇠 띠 ──
    H.lathe("GripCore", "DarkLeather", [(0.0, -0.94), (0.104, -0.94), (0.108, -0.6), (0.11, 0.0), (0.108, 0.32), (0.0, 0.32)], 16)
    for y0, y1 in ((-0.87, -0.36), (-0.28, 0.24)):
        turns = 2.0
        for hand in (1, -1):
            for ph in (0.0, math.pi):
                a = lambda u: ph + hand * turns * 2 * math.pi * u
                pts = [R(0.112 * math.cos(a(u)), y0 + (y1 - y0) * u, 0.112 * math.sin(a(u))) for u in np.linspace(0, 1, 40)]
                H.tube("BloodCord", "BloodCord", pts, 0.017, 6, 0)
    for y, h in ((-0.895, 0.05), (-0.32, 0.06), (0.265, 0.05)):
        H.ring("Band", "BlackIron", y, 0.13, h, 18)

    # ── 자루끝: 모난 쇠 추 + 붉은 보석 ──
    H.lathe("Pommel", "BlackIron", [(0.1, -0.91), (0.15, -0.925), (0.15, -0.95), (0.215, -0.99), (0.235, -1.03), (0.235, -1.06), (0.18, -1.105), (0.0, -1.115)],
            8, 0, twist=math.pi / 8)
    H.gem("PommelGem", R(0, -1.103, 0), 0.05, (0, -1, 0), "BloodRune", None, 12)
