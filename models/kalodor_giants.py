# -*- coding: utf-8 -*-
"""
kalodor_giants.py — 지열지대의 잠든 거인(관절로 나눈 몹 수준) 둘과 마을 표지 '큰 종'. (2026-12-23)

사용자: "잠든 거인들은 몹으로 써도 될 정도 수준으로 모델링 해줘." · "거대 석상은 석상이 아닌 거대한 무언가로 바꾸자."
거인 = 식은 용암 껍질을 두른 생물. 볼록한 덩이(살)를 갈라진 껍질 판으로 쪼개고(crust), 그 위에 겹판·현무암 기둥·청동 띠를 얹는다.
단위 스터드(캐릭터 키 5). 블렌더 (x, y, z) = 로블록스 (-x, z, y). 정면 = -y(로블록스 -z). 거인의 오른쪽 = -x(로블록스 +x).

부위 틀: K_GiantA_<부위> · K_GiantB_<부위> — 원점 = 관절. 자세 = json 의 "_poses"(부위마다 로블록스 CFrame 12수).
돌리는 법: blender -b -P models/kalodor_giants.py -- [A] [B] [bell] [shot=Stand,Supine,Side,Sit] [export]
  → KalodorGiants_1.fbx(A) · _2.fbx(B) · _3.fbx(종·재) · KalodorGiants.json, 미리보기는 GIANT_OUT(없으면 models/)
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import hanok_lib as L  # noqa: E402

PI, TAU, V = math.pi, math.tau, Vector
T, ROT = Matrix.Translation, Matrix.Rotation

# 재질 이름 → (색, 로블록스 재질). ★ = Roman_Kit.luau SKIN 에 새로 넣을 것
SKIN = {
    "Crust": ((92, 86, 83), "Slate"), "CrustPale": ((134, 126, 117), "Slate"), "CrustDark": ((58, 54, 56), "Basalt"), "Core": ((26, 20, 20), "Basalt"),      # ★ 넷
    "Scoria": ((92, 68, 59), "Slate"), "ScoriaPale": ((134, 100, 82), "Slate"), "ScoriaDark": ((62, 45, 42), "Basalt"),                                      # ★ 셋(둘째 거인)
    "Ember": ((112, 30, 10), "Neon"), "Moss": ((68, 73, 47), "Grass"),                                                                                       # ★ 둘
    "Ash": ((106, 101, 96), "Sand"), "Bronze": ((92, 74, 48), "Metal"), "Verdigris": ((63, 98, 88), "CorrodedMetal"), "Iron": ((51, 50, 53), "CorrodedMetal"),
    "Copper": ((138, 82, 54), "Metal"), "BronzeWarm": ((118, 82, 50), "Metal"), "Gold": ((122, 100, 64), "Metal"), "Glow": ((225, 140, 60), "Neon"), "Wood": ((62, 49, 40), "WoodPlanks"), "WoodDark": ((42, 32, 26), "Wood"), "Linen": ((185, 173, 151), "Fabric"),
    "Basalt": ((42, 39, 40), "Basalt"), "BasaltLight": ((74, 69, 67), "Basalt"), "MarbleDark": ((124, 118, 107), "Marble"), "Soot": ((35, 32, 34), "Slate"),
    "Parchment": ((140, 121, 90), "SmoothPlastic"), "Leather": ((106, 70, 48), "Leather"),
}
KEYS = list(SKIN)
IN = 99                                          # 속으로 묻히는 면(지운다)
EDGE = {"Crust": "CrustPale", "CrustDark": "Crust", "Scoria": "ScoriaPale", "ScoriaDark": "Scoria", "Basalt": "BasaltLight", "BasaltLight": "MarbleDark", "Bronze": "Copper", "Wood": "Wood"}


# ════════════════════════════════ 볼록 덩이 ════════════════════════════════
# 덩이 = [(점들, 꼬리표)…]. 꼬리표 0 = 겉, 1 = 갈라진 옆, IN = 속
def solid(pts):
    """점 구름을 감싼 볼록 덩이"""
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    bmesh.ops.convex_hull(bm, input=vs)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1.5), verts=bm.verts, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    out = [([v.co.copy() for v in f.verts], 0) for f in bm.faces]
    bm.free()
    return out


def clip(fs, p, n, tag=1):
    """(x-p)·n <= 0 쪽만 남긴다"""
    out, cut = [], []
    for f, t in fs:
        d = [(v - p).dot(n) for v in f]
        if max(d) <= 1e-5:
            out.append((f, t))
            continue
        g = []
        for i, a in enumerate(f):
            j = (i + 1) % len(f)
            if d[i] <= 1e-5:
                g.append(a)
            if (d[i] < -1e-5 and d[j] > 1e-5) or (d[i] > 1e-5 and d[j] < -1e-5):
                q = a.lerp(f[j], d[i] / (d[i] - d[j]))
                g.append(q)
                cut.append(q)
        if len(g) > 2:
            out.append((g, t))
    uniq = []
    for q in cut:
        if all((q - u).length > 1e-3 for u in uniq):
            uniq.append(q)
    if len(uniq) > 2:
        c = sum(uniq, V()) / len(uniq)
        u = (uniq[0] - c).normalized()
        w = n.cross(u)
        uniq.sort(key=lambda q: math.atan2((q - c).dot(w), (q - c).dot(u)))
        out.append((uniq, tag))
    return out


def nrm(f):
    s = V()
    for i in range(len(f)):
        s += (f[i] - f[0]).cross(f[(i + 1) % len(f)] - f[0])
    return s.normalized() if s.length > 1e-9 else V((0, 0, 1))


def area(f):
    s = V()
    for i in range(1, len(f) - 1):
        s += (f[i] - f[0]).cross(f[i + 1] - f[0])
    return s.length / 2


def mid(fs):
    q = [v for f, _ in fs for v in f]
    return sum(q, V()) / len(q)


def rings(rows, ch=.4):
    """8각 고리의 점들. rows = [(z, x, y, 반폭 x, 반폭 y)]"""
    out = []
    for z, x, y, a, b in rows:
        c = ch * min(a, b)
        out += [V((x + u, y + v, z)) for u, v in ((a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c), (-a + c, -b), (a - c, -b))]
    return out


def boxp(c, s, rx=0, ry=0, rz=0, top=1.0, top2=None):
    """기울어진 상자의 여덟 점(위가 top 배로 좁다). c = 가운데"""
    M = T(c) @ ROT(math.radians(rz), 4, "Z") @ ROT(math.radians(ry), 4, "Y") @ ROT(math.radians(rx), 4, "X")
    k2 = top if top2 is None else top2
    return [M @ V((a * s[0] / 2 * (top if h > 0 else 1), b * s[1] / 2 * (k2 if h > 0 else 1), h * s[2] / 2)) for h in (-1, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def moved(pts, M):
    return [M @ p for p in pts]


class Part:
    """부위 하나: 재질 번호가 달린 bmesh. 점은 기준 자세의 온몸 좌표로 적고, 내보낼 때 관절을 뺀다"""

    def __init__(self, joint=(0, 0, 0)):
        self.j, self.bm, self.tops = V(joint), bmesh.new(), []

    def put(self, fs, mat, bevel=.0, edge=None, open_in=True, tops=False):
        """덩이 하나를 얹는다. 모서리는 한 단 깎고 edge 재질(닳아 밝은 모)"""
        bm, at = bmesh.new(), {}
        k, e = KEYS.index(mat), KEYS.index(edge or EDGE.get(mat, mat))

        def vert(p):
            q = (round(p.x, 2), round(p.y, 2), round(p.z, 2))
            if q not in at:
                at[q] = bm.verts.new(p)
            return at[q]
        for f, t in fs:
            vs = []
            for p in f:
                v = vert(p)
                if v not in vs:
                    vs.append(v)
            if len(vs) > 2:
                try:
                    bm.faces.new(vs).material_index = IN if t == IN else k
                except ValueError:
                    pass
        if bevel:
            es = [d for d in bm.edges if len(d.link_faces) == 2 and all(f.material_index != IN for f in d.link_faces) and d.calc_face_angle(0) > .5]
            bmesh.ops.bevel(bm, geom=es, offset=bevel, offset_type="OFFSET", segments=1, affect="EDGES", clamp_overlap=True, material=e)
        if open_in:
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == IN], context="FACES")
        me = bpy.data.meshes.new("t")
        bm.to_mesh(me)
        bm.free()
        self.bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        if tops:
            f = max((f for f, t in fs if t == 0), key=area, default=None)
            if f and area(f) > 3:
                self.tops.append(f)

    def lump(self, pts, mat, bevel=.3, chips=0, seed=0, edge=None, tops=False):
        """이 빠진 덩이 하나"""
        self.put(chip(solid(pts), chips, random.Random(seed)), mat, bevel, edge, tops=tops)

    def crust(self, pts, n, seed, mats=("Crust", "Crust", "CrustDark"), gap=.34, depth=1.7, bevel=.3, lift=(-.25, .45), tilt=2.5, crack=.35, step=.35, chips=1, metric=(1, 1, 1), skip=None, moss=0.0, core="Core"):
        """살(core) 위를 덮은 갈라진 껍질: 겉에 뿌린 n 점의 보로노이 칸마다 판 하나. 판은 조금씩 들리고 기울고, 어떤 판은 실금으로 다시 갈라지고 겹판이 얹힌다"""
        r = random.Random(seed)
        fs = solid(pts)
        c0 = mid(fs)
        # 살: 껍질 두께의 반쯤 안쪽
        inner = []
        for f, _ in fs:
            inner.append((f[0], nrm(f)))
        body = solid(boxp(c0, [200] * 3))
        for p, nn in inner:
            body = clip(body, p - nn * depth * .5, nn, 0)
        self.put(body, core)
        # 겉에 고르게 흩은 점
        tri = [(f[0], f[i], f[i + 1], nrm(f)) for f, _ in fs for i in range(1, len(f) - 1)]
        w = [(b - a).cross(c - a).length for a, b, c, _ in tri]
        cloud = []
        for a, b, c, nn in r.choices(tri, w, k=60 * n):
            u, v = r.random(), r.random()
            if u + v > 1:
                u, v = 1 - u, 1 - v
            cloud.append((a + (b - a) * u + (c - a) * v, nn))
        S = V(metric)
        m = lambda q: V((q.x * S.x, q.y * S.y, q.z * S.z))
        seeds, dist = [cloud[0]], None
        while len(seeds) < n:
            s = m(seeds[-1][0])
            d = [(m(q) - s).length for q, _ in cloud]
            dist = d if dist is None else [min(a, b) for a, b in zip(dist, d)]
            i = max(range(len(cloud)), key=lambda k: dist[k] * r.uniform(.72, 1))
            seeds.append(cloud[i])
        for i, (p, nn) in enumerate(seeds):
            if skip and skip(p, nn):
                continue
            q = fs
            for k, (o, _) in enumerate(seeds):
                if k != i:
                    a, b = m(p), m(o)
                    nm = b - a                                                               # 늘린 자리의 등분면을 제자리로
                    n0 = V((nm.x * S.x, nm.y * S.y, nm.z * S.z))
                    c = (p + o) / 2
                    q = clip(q, c - n0.normalized() * gap / 2, n0.normalized())
                    if not q:
                        break
            if len(q) < 4:
                continue
            outs = [f for f, t in q if t == 0]
            if not outs:
                continue
            nn = sum((nrm(f) * area(f) for f in outs), V()).normalized()
            low = min((v - p).dot(nn) for f in outs for v in f)
            q = clip(q, p + nn * (max(low, -3.2) - depth), -nn, IN)
            if len(q) < 4:
                continue
            q = chip(q, chips if r.random() < .8 else chips + 1, r, .55)
            c = mid(q)
            M = T(c + nn * r.uniform(*lift)) @ ROT(math.radians(r.uniform(-tilt, tilt)), 4, V((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))).normalized()) @ T(-c)
            q = [([M @ v for v in f], t) for f, t in q]
            mat = r.choice(mats)
            top = max((f for f, t in q if t == 0), key=area)
            bits = [q]
            if r.random() < crack and area(top) > 9:                                         # 실금
                e = nn.cross(V((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)))).normalized()
                k = c + nn.cross(e) * r.uniform(-.6, .6)
                bits = [clip(q, k - e * .06, e), clip(q, k + e * .06, -e)]
            for b in bits:
                if len(b) > 3:
                    self.put(b, mat, bevel, tops=True)
            nt = nrm(top)
            if r.random() < step and area(top) > 10:                                         # 겹판: 덜 떨어져 나간 바깥 껍질
                ct = sum(top, V()) / len(top)
                off = (top[r.randrange(len(top))] - ct) * r.uniform(.05, .22)
                k = r.uniform(.55, .76)
                a = [ct + off + (v - ct) * k * r.uniform(.86, 1.06) for v in top]
                self.lump([v - nt * .2 for v in a] + [v + nt * r.uniform(.38, .62) for v in a], EDGE.get(mat, mat) if r.random() < .3 else mat, .16, 1, r.random())
            elif moss and nt.z > .5 and area(top) > 5 and r.random() < moss:
                grow(self, top, "Moss", r)

    def join(self, other, M=None):
        me = bpy.data.meshes.new("t")
        other.bm.to_mesh(me)
        if M:
            me.transform(M)
        self.bm.from_mesh(me)
        bpy.data.meshes.remove(me)

    def swell(self, c, *k):
        """c 를 가운데로 키운다"""
        bmesh.ops.transform(self.bm, matrix=T(c) @ Matrix.Diagonal((*k, 1)) @ T(-V(c)), verts=self.bm.verts)
        self.tops = [[V(c) + V([(v[i] - c[i]) * k[i] for i in range(3)]) for v in f] for f in self.tops]

    def tris(self):
        return sum(len(f.verts) - 2 for f in self.bm.faces)


def chip(fs, n, r, size=.8):
    """모서리 n 곳의 이가 빠진다"""
    for _ in range(n):
        vs = [v for f, t in fs if t == 0 for v in f]
        if not vs:
            break
        c, v = mid(fs), r.choice(vs)
        d = (v - c)
        if d.length < 1:
            continue
        d = (d.normalized() + V((r.uniform(-.5, .5), r.uniform(-.5, .5), r.uniform(-.5, .5)))).normalized()
        q = clip(fs, v - d * r.uniform(.4, 1.1) * size, d, 0)
        if len(q) > 3:
            fs = q
    return fs


def grow(o, poly, mat, r, k=.8, h=.42, layers=2):
    """면 위에 자란 이끼·쌓인 재: 들쭉날쭉한 낮은 판을 겹친다"""
    c, n = sum(poly, V()) / len(poly), nrm(poly)
    for i in range(layers):
        a, kk = [], k * (1 - .34 * i)
        for j, v in enumerate(poly):
            w = poly[(j + 1) % len(poly)]
            for q in (v, v.lerp(w, .5)):
                a.append(c + (q - c) * kk * r.uniform(.78, 1.08))
        hh = h * (1 + .8 * i) * r.uniform(.8, 1.2)
        o.lump([v - n * .25 for v in a] + [c + (v - c) * .93 + n * hh * .55 for v in a] + [c + (v - c) * .62 + n * hh for v in a], mat, 0)
        c = c + V((r.uniform(-.4, .4), r.uniform(-.4, .4), 0))
    for v in poly * (1 if mat == "Moss" else 0):                                             # 둘레에 흩어진 이끼 뭉치
        q, w = c + (v - c) * r.uniform(.6, .95), r.uniform(.3, .62)
        x = n.orthogonal().normalized()
        y = n.cross(x)
        o.lump([q + x * math.cos(j * TAU / 5 + w) * w * kk + y * math.sin(j * TAU / 5 + w) * w * kk + n * hh for hh, kk in ((-.2, 1), (w * .4, 1), (w * .85, .55)) for j in range(5)], mat, 0)


# ---------------------------------------------------------------- 딸린 것
def ball(o, c, r, mat="Core", k=(1, 1, 1), seed=0):
    """관절 구슬(각진)"""
    q = random.Random(seed)
    o.lump([V(c) + V((math.cos(a) * math.cos(b) * k[0], math.sin(a) * math.cos(b) * k[1], math.sin(b) * k[2])) * r * q.uniform(.95, 1.02)
            for b in (-1.2, -.6, 0, .6, 1.2) for a in (i * TAU / 8 + b for i in range(8))], mat, 0)


def columns(o, base, up, rows, r, mats=("Crust", "CrustDark"), seed=0, cap="CrustPale"):
    """현무암 주상절리 다발. rows = [(칸 q, 칸 s, 높이)] 육각 칸 자리. up = 솟는 방향"""
    q = random.Random(seed)
    z = V(up).normalized()
    x = z.cross(V((0, 1, .01))).normalized()
    y = z.cross(x)
    for i, (a, b, h) in enumerate(rows):
        c = V(base) + x * (a + b / 2) * r * 1.76 + y * b * r * 1.53
        w = [r * q.uniform(.92, 1.02) for _ in range(6)]
        tip = [q.uniform(-.35, .35) for _ in range(2)]
        ring = lambda t, k, lean=0: [c + x * math.cos(j * TAU / 6 + PI / 6) * w[j] * k + y * math.sin(j * TAU / 6 + PI / 6) * w[j] * k + z * (t + lean * (math.cos(j) * tip[0] + math.sin(j) * tip[1])) for j in range(6)]
        cuts, t = [-2.0], q.uniform(1.6, 3.2)
        while t < h - 1.3:
            cuts.append(t)
            t += q.uniform(2.2, 4)
        cuts.append(h)
        m = mats[i % len(mats)]
        for t0, t1 in zip(cuts, cuts[1:]):                                                   # 가로 이음마다 조금 어긋난다
            d = x * q.uniform(-.1, .1) + y * q.uniform(-.1, .1)
            o.lump([v + d for v in ring(t0 + .07, 1) + ring(t1 - .07, 1, 1 if t1 == h else 0)], m, .2, 1 if t1 == h else 0, q.random(), cap)


def band(o, c, a, b, h, t, mat="Bronze", ch=.4, rivets=2, broken=None, M=None, seed=0, rust="Verdigris"):
    """8각 몸을 두른 금속 띠: 위아래 테가 도드라지고 면마다 못. broken = 비워 둘 변 번호들"""
    r = random.Random(seed)
    M = M or T(c)
    o2 = lambda k: rings([(0, 0, 0, a + k, b + k)], ch)
    i0, i1, i2 = o2(-.3), o2(t), o2(t + .28)
    for s in range(8):
        if broken and s in broken:
            continue
        q = (s + 1) % 8
        for ring, z0, z1, m in ((i1, -h / 2, h / 2, rust if r.random() < .14 else mat), (i2, -h / 2 - .1, -h / 2 + h * .2, mat), (i2, h / 2 - h * .2, h / 2 + .1, mat)):
            o.put(solid([M @ (p + V((0, 0, z))) for p in (i0[s], i0[q], ring[q], ring[s]) for z in (z0, z1)]), m, .07)
        e = (i1[q] - i1[s])
        n = V((e.y, -e.x, 0)).normalized()
        if n.dot(i1[s]) < 0:
            n = -n
        for k in range(2 if e.length > 3 else 1):                                            # 녹청이 흘러내린 자국
            u, w, zz = r.uniform(.12, .85), r.uniform(.25, .5), r.uniform(-h * .3, h * .1)
            o.put(solid([M @ (i1[s] + e * (u + a * w / e.length) + n * b + V((0, 0, z))) for a in (-.5, .5) for b in (-.05, .07) for z in (h * .3, zz - a * .3)]), rust)
        for k in range(rivets if e.length > 3 else 1):
            stud(o, M @ (i1[s] + e * (k + 1) / ((rivets if e.length > 3 else 1) + 1)), M.to_3x3() @ n, h * .13 + .12)


def stud(o, p, n, r, mat="Bronze"):
    """못대가리"""
    p, n = V(p), V(n).normalized()
    x = n.orthogonal().normalized()
    y = n.cross(x)
    o.lump([p + x * math.cos(i * TAU / 6) * r * k + y * math.sin(i * TAU / 6) * r * k + n * h for h, k in ((-.1, 1), (r * .35, 1), (r * .8, .5)) for i in range(6)], mat, 0)


def link(o, M, ln, w, r, mat="Iron", gap=False):
    """사슬 고리 하나(길이는 M 의 z, 납작한 쪽은 y). gap = 끊어져 벌어진 고리"""
    hw, hl, n = w / 2 - r, ln / 2 - r, 5
    path = [(hw * math.cos(a), hw * math.sin(a) + s * (hl - hw)) for s, a0 in ((1, 0), (-1, PI)) for a in (a0 + PI * i / 4 for i in range(5))]
    if gap:
        path = path[2:]
    k = len(path)
    rows = []
    for i, (x, z) in enumerate(path):
        a, b = path[max(i - 1, 0) if gap else i - 1], path[min(i + 1, k - 1) if gap else (i + 1) % k]
        t = V((b[0] - a[0], 0, b[1] - a[1])).normalized()
        s = V((t.z, 0, -t.x))
        rows.append([M @ (V((x, 0, z)) + (s * math.cos(j * TAU / n) + V((0, 1, 0)) * math.sin(j * TAU / n)) * r) for j in range(n)])
    bm, mi = o.bm, KEYS.index(mat)
    vs = [[bm.verts.new(p) for p in q] for q in rows]
    new = []
    for i in range(k - 1 if gap else k):
        for j in range(n):
            new.append(bm.faces.new((vs[i][j], vs[i][(j + 1) % n], vs[(i + 1) % k][(j + 1) % n], vs[(i + 1) % k][j])))
    if gap:
        new += [bm.faces.new(vs[0]), bm.faces.new(vs[-1])]
    for f in new:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=new)


def chain(o, pts, ln=3.0, w=1.9, r=.34, mat="Iron", broken=True):
    """점들을 따라 이어지는 진짜 고리 사슬(고리마다 90° 돌아 맞물린다). 마지막 고리는 벌어져 있다"""
    pts = [V(p) for p in pts]
    seg = [(b - a).length for a, b in zip(pts, pts[1:])]
    pitch = ln - 2.3 * r
    n = int(sum(seg) / pitch)

    def at(d):
        for (a, b), s in zip(zip(pts, pts[1:]), seg):
            if d <= s:
                return a.lerp(b, d / s)
            d -= s
        return pts[-1] + (pts[-1] - pts[-2]).normalized() * d
    for i in range(n):
        a, b = at(pitch * i), at(pitch * (i + 1))
        z = (b - a).normalized()
        flat = abs(z.z) < .5                                                                 # 바닥에 누운 사슬은 45° 씩 기운다
        ref = V((0, 0, 1)) if flat else V((0, 1, 0))
        x = ref.cross(z).normalized()
        R = Matrix((x, z.cross(x), z)).transposed().to_4x4()
        link(o, T((a + b) / 2) @ R @ ROT((PI / 4 if i % 2 else -PI / 4) if flat else PI / 2 * (i % 2), 4, "Z"), ln, w, r, mat, broken and i == n - 1)


# ════════════════════════════════ 거인 ════════════════════════════════
HAND = 1.3                                                                                   # 손 크기 배율(손목 기준)
J = {"Pelvis": (0, 1, 29), "Belly": (0, 1, 33), "Torso": (0, 1, 41), "Head": (0, -4.5, 60), "Jaw": (0, -6.5, 60.6)}
for _s, _n in ((-1, "R"), (1, "L")):
    J.update({"ArmUpper" + _n: (17.5 * _s, 0, 54.5), "ArmLower" + _n: (17.5 * _s, 0, 39.5), "Hand" + _n: (17.5 * _s, 0, 22.5), "Fingers" + _n: (17.5 * _s, 0, 22.5 - 7.5 * HAND),
              "LegUpper" + _n: (7.6 * _s, 1, 27), "LegLower" + _n: (7.6 * _s, 1, 15.5), "Foot" + _n: (7.6 * _s, 1, 5)})
PARENT = {"Belly": "Pelvis", "Torso": "Belly", "Head": "Torso", "Jaw": "Head"}
for _n in "RL":
    PARENT.update({"ArmUpper" + _n: "Torso", "ArmLower" + _n: "ArmUpper" + _n, "Hand" + _n: "ArmLower" + _n, "Fingers" + _n: "Hand" + _n,
                   "LegUpper" + _n: "Pelvis", "LegLower" + _n: "LegUpper" + _n, "Foot" + _n: "LegLower" + _n})


def giant(v):
    """v = "A"(잿빛 현무암, 왼어깨 주상절리) / "B"(붉은 스코리아, 뿔 그루터기·등 판). 부위 이름 → Part"""
    B = v == "B"
    main, pale, dark = ("Scoria", "ScoriaPale", "ScoriaDark") if B else ("Crust", "CrustPale", "CrustDark")
    mix, deep = (main, main, main, dark), (dark, dark, main)
    P = {k: Part(j) for k, j in J.items()}
    k0 = 500 if B else 0
    moss = .22 if B else .5

    def ember(o, c, s, rx=0, ry=0, rz=0):
        o.lump(boxp(V(c), s, rx, ry, rz, .8), "Ember", 0)

    # ------------------------------------------------ 골반: 청동 허리띠와 늘어진 껍질 치마
    o = P["Pelvis"]
    o.crust(rings([(21.5, 0, 1, 8, 6), (24, 0, 1, 11.4, 8), (30, 0, 1, 11.8, 8.4), (34, 0, 1, 10.6, 7.8)]), 16, 11 + k0, deep, moss=0)
    band(o, (0, 1, 32), 11.5, 8.2, 3.0, .55, rivets=3, broken=(4,) if B else (2,), seed=3 + k0)
    for a, w, ln, tilt, m in ((180, 8.6, 10, 6, dark), (146, 6.4, 7.6, 7, main), (-146, 6.4, 8.8, 7, main), (0, 9.4, 8.6, 9, dark), (34, 6.6, 7.4, 8, main), (-34, 6.6, 6.4, 8, main), (76, 7.4, 9.4, 12, main), (-76, 7.4, 8, 12, dark), (112, 6, 6.6, 9, dark), (-112, 6, 7.6, 9, main)):   # 치마 판
        ca = abs(math.cos(math.radians(a)))
        M = T((0, 1, 31)) @ ROT(math.radians(a), 4, "Z") @ T((0, -8.4 * ca - 11.6 * (1 - ca), 0)) @ ROT(math.radians(-tilt), 4, "X")
        q = [V((x * w / 2 * k, d - .6, z)) for z, k in ((-.4, .94), (-ln * .7, 1.03), (-ln, .84)) for x in (-1, 1) for d in (-.8, .8)]
        o.crust(moved(q, M), 3, a + 40 + k0, (m,), depth=.9, gap=.24, lift=(0, .25), step=.25, crack=.2)
        for x in (-w * .3, w * .3):
            stud(o, M @ V((x, -1.5, -1.4)), M.to_3x3() @ V((0, -1, 0)), .46)
    # 띠 옆 고리: 끊어진 쇠고리
    ring = Part()
    link(ring, T((-9.4, -7.6, 30.4)) @ ROT(-.8, 4, "Z") @ ROT(.3, 4, "X"), 4.2, 3.4, .42, "Bronze")
    o.join(ring)

    # ------------------------------------------------ 배: 가로로 긴 껍질 띠가 겹친다
    o = P["Belly"]
    o.crust(rings([(31.5, 0, 1, 10, 7.2), (35, 0, .2, 11.6, 8.6), (39.5, 0, .2, 11.6, 8.8), (43, 0, 1, 10, 7.6)]), 20, 21 + k0, mix, metric=(.8, .8, 1.75), gap=.4, lift=(-.2, .6), step=.25)
    ember(o, (-3.4, -7.3, 37.2), (5, .8, .8), 0, 14, 8)
    ember(o, (4.6, -6.8, 34.6), (4, .8, .7), 0, -20, -10)

    # ------------------------------------------------ 가슴
    o = P["Torso"]
    o.crust(rings([(40, 0, 1, 10.4, 8), (45, 0, .6, 13.4, 9.6), (53, 0, 1, 14.4, 10.4), (58.5, 0, 2.6, 11.6, 9.2), (62, 0, 4, 7, 6)]), 30, 31 + k0, deep, moss=moss, step=.3)
    ember(o, (0, -8.9, 52), (1.2, 1.4, 9), 6)                                             # 가슴골의 식어 가는 빛
    for s in (-1, 1):                                                                        # 가슴 판 한 쌍 + 갈빗대처럼 겹친 옆 판
        q = [V((s * x, y, z)) for x, y, z in ((.7, -10.6, 56.5), (.7, -8, 57), (.7, -11.6, 50), (1.1, -8, 47.4), (1.6, -10.6, 47), (9, -10.6, 46.2), (13.4, -7.4, 48.2), (14.6, -6, 54), (12.6, -7.2, 58), (6, -10, 58.6), (8, -12.2, 52), (12.8, -4, 51), (9.6, -6, 46.4))]
        o.crust(q, 6, 34 + s + k0, (main,), depth=1.3, gap=.3, bevel=.42, lift=(0, .5), tilt=1.5, crack=.5, step=.5)
        for i, (z, ln) in enumerate(((44.6, 9), (42, 7.6))):
            o.lump(moved(boxp(V((0, 0, 0)), (ln, 1.8, 2.7), 0, 0, 0, .9), T((s * 8.4, -7.6 + .3 * i, z)) @ ROT(s * .5, 4, "Z") @ ROT(s * .16, 4, "Y")), (main, dark)[i], .3, 2, s * 7 + i)
        for i, (y, z, a) in enumerate(((3.5, 49.5, .1), (4.5, 45.2, .05))):                 # 옆구리
            o.lump(moved(boxp(V(), (1.9, 8.4 - i, 4.4), 0, 0, 0, .86), T((s * (14.2 - i * 1.1), y - 2, z)) @ ROT(s * -.12, 4, "Y") @ ROT(a, 4, "X")), (dark, main)[i], .32, 2, s * 9 + i, tops=True)
    # 등: 굽은 등을 덮은 큰 판 셋이 기왓장처럼 겹친다
    for i, (z, y, w, h, a) in enumerate(((46.5, 10.6, 17, 7.6, -8), (52.6, 12.2, 21, 8, 4), (58.4, 11, 19, 7.4, 24))):
        q = [V((x * w / 2 * k, d, hh)) for hh, k in ((-h / 2, .82), (0, 1), (h / 2, .86)) for x, d in ((-1, -1.6), (-.55, .6), (0, 1.1), (.55, .6), (1, -1.6), (-.5, -2), (.5, -2))]
        o.crust(moved(q, T((0, y, z)) @ ROT(math.radians(a), 4, "X")), 5, 60 + i + k0, (main, dark), depth=1.1, gap=.34, bevel=.38, lift=(0, .5), step=.4, moss=moss)
    # 목 둘레 깃: 겉으로 벌어진 껍질 조각
    for i, (a, w, h, m) in enumerate(((-150, 5.6, 6.6, main), (-108, 5, 5.4, dark), (-66, 5.2, 4.2, main), (66, 5.2, 4.6, dark), (108, 5.2, 6, main), (150, 5.6, 6.8, dark), (180, 6, 7.8, main))):
        M = T((0, 1.6, 58)) @ ROT(math.radians(a), 4, "Z") @ T((0, -7.6, 0)) @ ROT(math.radians(26), 4, "X")
        o.lump(moved([V((x * w / 2 * k, y, z)) for z, k in ((-1.5, 1), (h * .55, 1.02), (h, .5)) for x in (-1, 1) for y in (-.85, .85)], M), m, .32, 2, i + k0, tops=True)
    ball(o, (0, -2.6, 60), 5.2, "Core", (1, 1.1, .9), 4)
    if B:                                                                                    # 등줄기를 따라 선 판
        for i, (y, z, h, w, a) in enumerate(((9.6, 62, 5.4, 4.6, 34), (12.6, 58, 7.2, 5.6, 52), (13.4, 52.4, 6.2, 5, 74), (12, 47, 4.4, 4, 92))):
            M = T((.4 * (-1) ** i, y, z)) @ ROT(math.radians(-a), 4, "X")
            o.lump(moved([V((x, y_ * w / 2 * k, zz)) for zz, k in ((-1.6, 1), (h * .5, .86), (h, .24)) for x, y_ in ((-.9 * k, -1), (.9 * k, -1), (.9 * k, 1), (-.9 * k, 1))], M), (main, dark)[i % 2], .3, 2, 70 + i)
    else:                                                                                    # 왼어깨 뒤에서 솟은 주상절리 다발
        columns(o, (10, 6.4, 56), (.42, .16, 1), ((0, 0, 15), (1, 0, 11.6), (-1, 0, 10.4), (0, 1, 10), (1, -1, 12.6), (0, -1, 9.4), (-1, 1, 7.4), (2, -1, 8), (1, -2, 7.4), (2, -2, 4.6), (-1, 2, 4.6), (1, 1, 6.4)), 2.05, (main, dark, main), 5, pale)
        columns(o, (-9, 8, 57), (-.36, .3, 1), ((0, 0, 7), (1, 0, 5), (0, -1, 8.6), (-1, 0, 4.4), (-1, 1, 3.4)), 1.8, (dark, main), 9, pale)

    # ------------------------------------------------ 머리: 얼굴이 곧 껍질 투구
    o = P["Head"]
    X, Y, Z = 0, -9, 65                                                                      # 머리 가운데
    o.lump(rings([(59.5, 0, Y + 1.4, 4.6, 5), (62, 0, Y + .4, 5.6, 6.6), (68, 0, Y + .6, 5.6, 6.6), (71, 0, Y + 1.6, 4, 5)]), "Core", 0)
    o.crust(rings([(65.6, 0, Y + 1.6, 6.6, 7), (68.6, 0, Y + 1.2, 6.5, 7.2), (71.6, 0, Y + 2, 4.8, 5.6), (72.6, 0, Y + 2.6, 3, 4)]), 11, 81 + k0, mix, depth=1.3, lift=(-.1, .4), moss=moss * .8, step=.3)       # 정수리
    for i, (y, z, a, ln) in enumerate(((-15.3, 68.6, 52, 3.6), (-12.6, 71.7, 28, 4.2), (-8.6, 73.3, 6, 4.4), (-4.4, 72.7, -24, 4.2), (-1.4, 69.8, -58, 4))):                 # 이마에서 뒤통수로 넘어가는 등줄기
        o.lump(boxp(V((0, y, z)), (2.9 - .16 * i, ln, 2.1), a, 0, 0, .62, .9), (pale if i == 0 else main, dark)[i % 2], .28, 1, 90 + i)
    # 눈두덩: 가운데로 낮아지는 두꺼운 처마 둘
    for s in (-1, 1):
        q = [V((s * x, y, z)) for x, y, z in ((.5, -17.4, 66.6), (.5, -17.6, 68.8), (.5, -13.6, 70.2), (.5, -13.8, 66.2), (6.6, -14.6, 66.4), (6.9, -14, 69.2), (5.6, -12, 70.6), (7.4, -9.4, 66.8), (7.5, -9, 69.4), (4, -17, 66.4), (4.2, -16.6, 69.2))]
        o.crust(q, 3, 95 + s + k0, (main,), depth=1, gap=.24, bevel=.34, lift=(0, .15), tilt=1, crack=.3, step=.2, core=dark)
        # 감긴 눈: 위 눈꺼풀 판과 아래 볼 판 사이 가는 틈 한 줄
        ember(o, (s * 3.7, -14.75, 64.45), (4.6, .7, .34), 0, s * 13, s * 14)
        o.lump([V((s * x, y, z)) for x, y, z in ((1.2, -15.9, 66.8), (1.2, -16.1, 65.35), (6.4, -14.3, 66.8), (6.4, -14.5, 64.1), (3.6, -16.3, 64.65), (3.6, -15.8, 66.8), (1.2, -13.5, 66.5), (6.4, -12.6, 66.5), (1.2, -13.5, 65.3), (6.4, -12.6, 64.1))], dark, .16, 0, 3)
        # 볼 판: 턱 옆까지 내려온 투구 볼가리개
        q = [V((s * x, y, z)) for x, y, z in ((5.2, -15.9, 63.7), (5, -15.7, 59.6), (6.5, -14.8, 63.4), (7.3, -12.4, 64.4), (7.5, -8.6, 65.8), (7.3, -7.4, 61.4), (6.6, -9.4, 58.4), (6.1, -13.6, 58.8), (4.6, -9, 60), (5, -13.4, 63.6))]
        o.crust(q, 3, 98 + s + k0, (main, main, dark), depth=1.1, gap=.26, bevel=.3, lift=(-.05, .3), tilt=1.5, crack=.2, step=.35)
        for i, (x, y, w, top, bot, lean) in enumerate(((2.35, -16.7, 2.3, 64.8, 59.8, 4), (4.55, -15.9, 1.9, 64.1, 59.4, 9))):                                 # 입을 덮은 넓은 앞판 둘, 사이로 숨이 드나든다
            o.lump(moved(boxp(V((0, 0, (top + bot) / 2)), (w, 1.7, top - bot), 0, s * lean, 0, .96), T((s * x, y, 0)) @ ROT(s * (.2 + .22 * i), 4, "Z")), (main, dark)[i], .26, 1 + i, 33 + i + s)
        ember(o, (s * 3.5, -15.25, 62), (.9, .5, 3.4), 0, s * 7, s * 16)
        # 귀 자리: 겹친 둥근 판
        ball(o, (s * 7.1, -7, 65.4), 2.5, dark, (.5, 1, 1), 8 + s)
        o.lump(moved(boxp(V(), (1.3, 3, 3), 0, 0, 0, .8), T((s * 8.1, -7, 65.4)) @ ROT(.78, 4, "X")), pale, .3, 1, 12 + s)
        if B:                                                                                # 굵은 뿔 그루터기(층층이, 끝이 부러짐). 한쪽이 짧다
            p, d = V((s * 7, -7.6, 69)), V((s * .86, -.1, .5))
            for i in range(4 if s > 0 else 3):
                d2 = (d + V((s * -.1, -.12, .26))).normalized()
                e = p + d2 * (3.2 - .25 * i)
                x_ = d2.orthogonal().normalized()
                y_ = d2.cross(x_)
                w0, w1 = 2.5 - .45 * i, 2.15 - .45 * i
                o.lump([c + (x_ * math.cos(j * TAU / 7) + y_ * math.sin(j * TAU / 7)) * w for c, w in ((p - d2 * .5, w0 * .92), (p + d2 * .5, w0), (e, w1)) for j in range(7)], (dark, main)[i % 2], .24, 1 + (i > 1) * 2, 30 + i, pale)
                p, d = e, d2
        else:                                                                                # 관자놀이의 짧은 기둥
            columns(o, (s * 5.8, -5.6, 68), (s * .5, .5, 1), ((0, 0, 4.4), (1, 0, 3.2), (0, 1, 2.8)) if s > 0 else ((0, 0, 3), (-1, 0, 2.2)), 1.15, (main, dark), 15 + s, pale)
    # 콧등을 가르는 세로 날(투구의 코가리개)
    o.lump([V((x, y, z)) for x, y, z in ((-1.25, -16.4, 67), (1.25, -16.4, 67), (-.9, -18.2, 66.6), (.9, -18.2, 66.6), (-.6, -18.4, 61.4), (.6, -18.4, 61.4), (-1.1, -15.4, 60.8), (1.1, -15.4, 60.8), (0, -18.5, 60.6))], pale, .24, 1, 44)
    ball(o, (0, -3.6, 61), 4.4, "Core", (1.05, 1, 1), 6)
    # 뒷덜미를 덮은 겹판
    for i, (z, w) in enumerate(((66, 10.4), (62.8, 9.2))):
        o.lump(moved(boxp(V(), (w, 2, 4.4), 0, 0, 0, .84), T((0, -1.6 + .7 * i, z)) @ ROT(math.radians(-10 - 12 * i), 4, "X")), (main, dark)[i], .34, 2, 50 + i)

    # ------------------------------------------------ 턱: 삽처럼 두꺼운 아래턱, 위로 맞물리는 톱니 껍질
    o = P["Jaw"]
    o.crust([V((s * x, y, z)) for s in (-1, 1) for x, y, z in ((5.8, -6.4, 61), (6.2, -7, 57), (5.4, -13, 55.6), (2.6, -17.6, 55.4), (2.2, -18, 59), (5.2, -14.6, 60), (4.6, -7, 55.4))], 9, 111 + k0, mix, depth=1.1, gap=.28, lift=(-.1, .3), step=.3)
    for s in (-1, 1):
        for i, (x, y, w, h, a) in enumerate(((2.1, -18.1, 3.4, 3.4, 9), (4.9, -16, 3.6, 3.8, 34), (6.6, -12.2, 4.6, 3.4, 74))):                                 # 위로 물린 입술 껍질(넓은 판 셋)
            o.lump(moved(boxp(V(), (w, 1.5, h), 0, 0, 0, .8), T((s * x, y, 58.6)) @ ROT(math.radians(s * a), 4, "Z") @ ROT(-.12, 4, "X")), (main, dark, main)[i], .28, 1 + i % 2, i * 3 + s)
    o.lump([V((x, y, z)) for x, y, z in ((-2.3, -17.4, 58.2), (2.3, -17.4, 58.2), (-1.7, -19.6, 57.4), (1.7, -19.6, 57.4), (-1.3, -19, 53.4), (1.3, -19, 53.4), (-2.4, -16, 53.8), (2.4, -16, 53.8))], main, .34, 2, 7)         # 턱끝

    # ------------------------------------------------ 팔다리
    for s, n in ((-1, "R"), (1, "L")):
        z = k0 + (0 if s < 0 else 50)
        x0 = 17.5 * s
        # 위팔 + 어깨 덮개 세 겹
        o = P["ArmUpper" + n]
        ball(o, (x0, 0, 54.5), 5.2)
        o.crust(rings([(38.6, x0, 0, 3.9, 4), (43, x0, 0, 4.7, 4.8), (50, x0, 0, 4.9, 5.1), (56, x0, 0, 4.2, 4.6)]), 12, 121 + z, deep, depth=1.3)
        for i, (dz, out, w, d, h, tl) in enumerate(((-6.6, 2.6, 9.6, 11, 4.6, 12), (-2.8, 2.7, 11, 12.6, 5, 16), (1.6, 1.6, 11.4, 13.2, 5.4, 22))):
            q = [V((a * w / 2 * k, b * d / 2 * k2, hh)) for hh, k, k2 in ((-h / 2, 1, 1), (h * .16, .94, .95), (h / 2, .6, .66)) for a, b in ((-.6, -1), (.62, -1), (1, -.55), (1, .55), (.62, 1), (-.6, 1), (-1, .6), (-1, -.6))]
            M = T((x0 + s * out, 0, 54.6 + dz)) @ ROT(math.radians(s * tl), 4, "Y")
            q = moved([V((p.x * s, p.y, p.z)) for p in q], M)
            o.crust(q, 6 if i < 2 else 8, 130 + i * 7 + z, (main, main, dark), depth=1.2, gap=.3, bevel=.36, lift=(0, .45), tilt=2, crack=.4, step=.45 if i == 2 else .15, moss=moss if i == 2 else 0,
                    skip=lambda p, nn: nn.x * s < -.8 and p.z < 53)
        if not B and s < 0:                                                                  # 오른어깨: 깨져 나가고 붉은 속이 비친 자리
            ember(o, (x0 - 2, -5, 47.4), (5, 1, .7), 0, 20, 10)
        if B:                                                                                # 어깨 위 뭉툭한 못뿔
            for y, h in ((-3.6, 3.4), (.4, 4.8), (4.2, 3)):
                o.lump(moved([V((a * k, b * k, hh)) for hh, k in ((-1, 1.6), (.8, 1.7), (h, .6)) for a, b in ((-1, -.5), (-.5, -1), (.5, -1), (1, -.5), (1, .5), (.5, 1), (-.5, 1), (-1, .5))], T((x0 + s * 2.8, y, 58.2)) @ ROT(s * .42, 4, "Y")), dark, .26, 1, h)
        # 아래팔: 손목으로 갈수록 두꺼운 절구통, 바깥을 덮은 겹판과 청동 족쇄
        o = P["ArmLower" + n]
        ball(o, (x0, .2, 39.5), 4.5)
        o.crust(rings([(39, x0, 0, 4, 4.2), (35, x0, 0, 5.2, 5.2), (28, x0, 0, 6, 5.8), (22.4, x0, 0, 4.7, 4.6)]), 16, 151 + z, mix, depth=1.4, metric=(1, 1, .8))
        for i, (zz, w, ln, y, t) in enumerate(((36.4, 7.6, 7.4, -5.4, 1.6), (31.4, 9.4, 7.6, -6.4, 1.9))):                                                    # 손등 쪽 갑옷판
            q = [V((x0 + a * w / 2 * k, y + b, zz + h * ln / 2)) for h, k in ((-1, .8), (-.1, 1), (1, .62)) for a, b in ((-1, 1.4), (-.5, -.4), (0, -t), (.5, -.4), (1, 1.4))]
            o.crust(moved(q, T((x0, 0, 0)) @ ROT(s * .5, 4, "Z") @ T((-x0, 0, 0))), 4, 160 + i + z, (main, main, pale), depth=1, gap=.26, bevel=.36, lift=(0, .3), crack=.4, step=.6)
        o.lump([V((x0, 0, 39)) + p for p in moved(rings([(0, 0, 0, 2.6, 2.4), (2.4, 0, 0, 2.3, 2.1), (5.4, 0, 0, .8, .7)]), T((0, 3.2, 0)) @ ROT(math.radians(-68), 4, "X"))], dark, .3, 2, 9 + s)                             # 팔꿈치 돌기
        band(o, (x0, 0, 25), 5.7, 5.4, 3.4, .6, rivets=2, seed=8 + s + k0, broken=(6,) if s > 0 else None)
        eye = Part()                                                                         # 족쇄 고리
        link(eye, T((x0 + s * 7, 0, 24.6)) @ ROT(PI / 2, 4, "Z"), 3.2, 2.8, .42, "Bronze")
        o.join(eye)
        # 손: 두꺼운 손바닥 + 손등 판 + 굵은 손가락 셋과 엄지(바깥 엄지는 손에 붙는다)
        o = P["Hand" + n]
        ball(o, (x0, 0, 22.5), 3.9)
        o.crust(rings([(22.4, x0, 0, 3.4, 2.7), (19.4, x0, .1, 4.9, 3.1), (14.8, x0, .2, 5.2, 3)]), 9, 171 + z, deep, depth=1, gap=.26, bevel=.26, lift=(-.1, .25))
        o.crust([V((x0 + a, y, zz)) for a, y, zz in ((-3.4, -3, 21.6), (3.4, -3, 21.6), (-4.6, -2.6, 17), (4.6, -2.6, 17), (-3.6, -4.4, 19), (3.6, -4.4, 19), (-3.9, -4.1, 15.6), (3.9, -4.1, 15.6), (-2.6, -2.6, 14.6), (2.6, -2.6, 14.6))], 4, 175 + z, (main,), depth=.8, gap=.24, bevel=.3, lift=(0, .2), step=.4)
        for a in (-3.35, 0, 3.35):
            o.lump(boxp(V((x0 + a, -3, 15)), (2.7, 2.5, 2.7), 24, 0, 0, .78), pale if a == 0 else main, .3, 1, a)                                             # 손마디
        finger(o, (x0 - s * 4.6, -.6, 20), [V((-s * .75, -.32, -.62)), V((-s * .3, -.1, -.95)), V((-s * .02, .22, -.98))], (3.6, 3.2, 2.6), (1.75, 1.6, 1.4), main, dark, 60)
        o = P["Fingers" + n]
        for i, a in enumerate((-3.35, 0, 3.35)):
            fan = a * .035
            finger(o, (x0 + a, 0, 15), [V((fan, .1, -1)), V((fan * .5, .5, -.87)), V((0, .86, -.5))], (3.9 + .5 * (a == 0), 3.4, 2.7), (1.62, 1.52, 1.3), (main, dark, main)[i], dark, 64 + i)
        for k in ("Hand", "Fingers"):
            P[k + n].swell((x0, 0, 22.5), HAND, HAND, HAND)
        P["ArmLower" + n].swell((x0, 0, 39.5), 1.16, 1.16, 1)
        P["ArmUpper" + n].swell((x0, 0, 54.5), 1.1, 1.1, 1.06)
        # 다리: 짧고 굵다
        x1 = 7.6 * s
        o = P["LegUpper" + n]
        ball(o, (x1, 1, 27), 5.4)
        o.crust(rings([(14.6, x1, 1, 4.6, 5), (20, x1, .8, 5.6, 6), (26, x1, 1, 5.6, 6.2), (29, x1, 1, 4.4, 5)]), 13, 181 + z, deep, depth=1.3)
        o.crust([V((x1 + a, y, zz)) for a, y, zz in ((-4, -4, 27), (4, -4, 27), (-3.4, -6.4, 26), (3.4, -6.4, 26), (-5, -4, 21), (5, -4, 21), (-3.6, -7, 20.6), (3.6, -7, 20.6), (-3.2, -4, 16.6), (3.2, -4, 16.6), (-2, -6, 17), (2, -6, 17))], 4, 185 + z, (main,), depth=.9, bevel=.36, lift=(0, .3), step=.5)
        o = P["LegLower" + n]
        ball(o, (x1, 1, 15.5), 4.7)
        o.crust(rings([(16, x1, 1, 4.2, 4.6), (11.6, x1, 1, 5.7, 6), (7, x1, 1, 5.9, 6.2), (4, x1, 1, 4.8, 5)]), 14, 191 + z, mix, depth=1.3)
        o.crust(moved(boxp(V(), (7, 2.4, 6), 0, 0, 0, .66), T((x1, -4.5, 15.8)) @ ROT(.12, 4, "X")), 3, 195 + z, (pale, main), depth=.9, gap=.2, bevel=.36, lift=(0, .2), step=.6)                                              # 무릎 덮개
        for i, zz in enumerate((11.4, 7.6)):
            o.lump(moved(boxp(V(), (8.2 + i, 2, 4.6), 0, 0, 0, .84), T((x1, -5.5 - .3 * i, zz)) @ ROT(math.radians(12), 4, "X")), (main, dark)[i], .36, 2, 20 + i + s, tops=True)
        if s > 0:                                                                            # 왼 발목 족쇄
            band(o, (x1, 1, 5.6), 5.9, 6.1, 2.6, .5, seed=17 + k0, broken=(3,) if B else None)
        o = P["Foot" + n]
        ball(o, (x1, 1, 5), 4.3)
        o.crust(rings([(0, x1, -.6, 5.2, 7.4), (2.6, x1, -.6, 5.3, 7.5), (5.8, x1, 1.2, 4.2, 5)]), 17, 201 + z, mix, depth=1.2, lift=(-.2, .2), tilt=1.5)
        for i, (a, ln, w) in enumerate(((-3.4, 5.4, 3.4), (0, 6.4, 3.6), (3.4, 5, 3.2))):                                                                      # 발가락 셋
            o.lump(moved([V((p * w / 2 * k, y, zz)) for y, k, h in ((1.6, 1, 4.2), (-ln * .5, 1.04, 3.6), (-ln, .72, 1.9)) for p in (-1, 1) for zz in (0, h)], T((x1 + a, -7, 0)) @ ROT(a * .035, 4, "Z")), (main, dark, main)[i], .34, 1, i + s, tops=True)
            o.lump(moved(boxp(V((0, -ln * .62, 2.9)), (w * .8, 2.6, 1.1), 24, 0, 0, .8), T((x1 + a, -7, 0)) @ ROT(a * .035, 4, "Z")), pale, .2, 1, i)
    return P


def finger(o, base, dirs, lens, ws, m, m2, seed):
    """마디 셋짜리 굵은 손가락. 손등(-y) 쪽에 껍질 판이 얹힌다"""
    p = V(base)
    for i, (d, ln, w) in enumerate(zip(dirs, lens, ws)):
        d = d.normalized()
        x = V((1, 0, 0))
        y = d.cross(x).normalized()                                                          # 손등 쪽
        if y.y > 0:
            y = -y
        x = y.cross(d).normalized()
        e = p + d * ln
        o.lump([c + x * a * w * k + y * b * w * k for c, k in ((p - d * .35, .94), (p + d * ln * .3, 1), (e, .86)) for a, b in ((-.94, -.5), (-.5, -.94), (.5, -.94), (.94, -.5), (.94, .5), (.5, .94), (-.5, .94), (-.94, .5))], m2 if i % 2 else m, .22, 1, seed + i)
        o.lump([c + x * a * w * .82 * k + y * (w * .7 + b) for c, k in ((p + d * ln * .16, .9), (p + d * ln * .5, 1), (p + d * ln * .86, .7)) for a in (-1, 1) for b in (0, .8)], m, .18, 1, seed + 9 + i)
        p = e - d * .25


# ════════════════════════════════ 큰 종 ════════════════════════════════
ZL = 14.0                                                                                    # 종 입술 높이(돌단 위 빈 높이 11)
PROF = ((0, 10.2), (.9, 10.3), (2.2, 9.7), (4.4, 8.85), (7.4, 8.05), (10.6, 7.5), (13.6, 7.1), (15.8, 6.5), (17.4, 5.3), (18.4, 3.4), (18.8, 1.6))             # (입술 위 높이, 반지름)


def rad(h):
    for (a, p), (b, q) in zip(PROF, PROF[1:]):
        if h <= b:
            return p + (q - p) * (h - a) / (b - a)
    return PROF[-1][1]


def relief(o, a0, poly, th, mat, sink=.12):
    """종 몸에 붙은 돋을새김: poly = [(둘레 길이 u, 높이 h)] 반시계. a0 = 놓을 방위"""
    n = len(poly)
    R0 = rad(sum(h for _, h in poly) / n)

    def at(u, h, d):
        a, r = a0 + u / R0, rad(h) + d
        return V((r * math.cos(a), r * math.sin(a), ZL + h))
    c = (sum(u for u, _ in poly) / n, sum(h for _, h in poly) / n)
    lo, hi = [o.bm.verts.new(at(u, h, -sink)) for u, h in poly], [o.bm.verts.new(at(c[0] + (u - c[0]) * .92, c[1] + (h - c[1]) * .95, th)) for u, h in poly]
    fs = [o.bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i])) for i in range(n)]
    top = o.bm.faces.new(hi)
    fs += bmesh.ops.triangulate(o.bm, faces=[top])["faces"] if n > 4 else [top]
    for f in fs:
        f.material_index = KEYS.index(mat)


def turn(o, prof, mat, seg=40, z=0.0, x=0.0, y=0.0, M=None):
    """닫힌 돌림꼴(반지름, 높이) 고리: 단면이 닫힌 테"""
    M = M or T((x, y, z))
    k = [[o.bm.verts.new(M @ V((r * math.cos(i * TAU / seg), r * math.sin(i * TAU / seg), h))) for i in range(seg)] for r, h in prof]
    n, mi = len(prof), KEYS.index(mat)
    for j in range(n):
        a, b = k[j], k[(j + 1) % n]
        for i in range(seg):
            o.bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i])).material_index = mi


def lathe(o, prof, mat, seg=12, M=None):
    """막힌 돌림꼴"""
    M = M or Matrix()
    o.put(sum((solid([M @ V((r * math.cos(i * TAU / seg), r * math.sin(i * TAU / seg), h)) for r, h in (p, q) for i in range(seg)]) for p, q in zip(prof, prof[1:])), []), mat) if len(prof) == 2 else [lathe(o, (p, q), mat, seg, M) for p, q in zip(prof, prof[1:])]


def shell_bell(o):
    """종 몸: 안팎 두 겹. 입술에 이 빠진 자리 셋, 그중 하나에서 금이 위로 꺾여 오른다"""
    crack = -1.32                                                                            # 금의 방위(정면에서 조금 왼쪽)
    zig = (0, .045, -.02, .05, .02, .06)                                                     # 높이마다 꺾임
    ang = sorted([i * TAU / 44 - PI for i in range(44) if abs(i * TAU / 44 - PI - crack) > .1] + [crack - .016, crack + .016, crack - .1, crack + .1])
    rows = [(h, r) for h, r in PROF]
    bite = {-2.1: .8, -.35: 1.15, .9: .7, 2.4: .9, crack: 1.5}

    def lip(a):
        return max((d * max(0, 1 - abs(a - b) / .13) for b, d in bite.items()), default=0)

    def ring(k, inner):
        h, r = rows[k]
        out = []
        for a in ang:
            e = lip(a) if k == 0 else lip(a) * .35 if k == 1 else 0
            hh, w = h + e, zig[k] if k < len(zig) and abs(a - crack) < .05 else 0
            rr = rad(hh) - (.95 - .035 * k if inner else 0)
            out.append(o.bm.verts.new((rr * math.cos(a + w), rr * math.sin(a + w), ZL + hh - (.5 if inner and k > 7 else 0))))
        return out
    n, B, D = len(ang), KEYS.index("Bronze"), KEYS.index("Soot")
    ic = next(i for i, a in enumerate(ang) if abs(a - (crack - .016)) < 1e-6)
    ou, inn = [ring(k, 0) for k in range(len(rows))], [ring(k, 1) for k in range(len(rows) - 1)]
    for G, mi, flip in ((ou, B, 0), (inn, D, 1)):
        for k in range(len(G) - 1):
            for i in range(n):
                if i == ic and k < 5:                                                        # 금: 뚫린 틈
                    continue
                q = (G[k][i], G[k][(i + 1) % n], G[k + 1][(i + 1) % n], G[k + 1][i])
                o.bm.faces.new(q[::-1] if flip else q).material_index = mi
        o.bm.faces.new(G[-1][::-1] if flip else G[-1]).material_index = mi
    for i in range(n):                                                                       # 입술 두께
        if i != ic:
            o.bm.faces.new((inn[0][i], inn[0][(i + 1) % n], ou[0][(i + 1) % n], ou[0][i])).material_index = KEYS.index("BronzeWarm")
    for i, s in ((ic, 1), (ic + 1, 0)):                                                      # 금의 두 옆면
        for k in range(5):
            q = (ou[k][i], inn[k][i], inn[k + 1][i], ou[k + 1][i])
            o.bm.faces.new(q if s else q[::-1]).material_index = KEYS.index("BronzeWarm")


ROMAN = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII")


def numeral(o, a, s, h, z, mat):
    """로마 숫자 하나: 획마다 납작한 막대, 위아래 삐침"""
    w = {"I": .55, "V": 1.25, "X": 1.25}
    x = -sum(w[c] + .22 for c in s) / 2 + .11
    b = .24
    bar = lambda x0, z0, x1, z1: relief(o, a, [(x0 - b / 2, z0), (x0 + b / 2, z0), (x1 + b / 2, z1), (x1 - b / 2, z1)], .3, mat)
    for c in s:
        m, c0, c1 = x + w[c] / 2, x + .12, x + w[c] - .12
        if c == "I":
            bar(m, z, m, z + h)
        elif c == "V":
            bar(m, z, c0, z + h)
            bar(m, z, c1, z + h)
        else:
            bar(c0, z, c1, z + h)
            bar(c1, z, c0, z + h)
        for zz, q in ((z - .1, (m,) if c != "X" else (c0, c1)), (z + h - .1, (m,) if c == "I" else (c0, c1))):
            for e in q:
                relief(o, a, [(e - .26, zz), (e + .26, zz), (e + .26, zz + .2), (e - .26, zz + .2)], .34, mat)
        x += w[c] + .22


def stones(o, x, y, rows, seed, mats=("BasaltLight", "Basalt", "BasaltLight"), split=None):
    """켜켜이 쌓은 큰 돌기둥. rows = [(밑, 위, 폭, 깊이)]. 켜마다 돌 둘이 엇갈린다. split = 갈라진 면(점, 법선): 두 쪽이 벌어진다"""
    r = random.Random(seed)
    for i, (z0, z1, w, d) in enumerate(rows):
        cut = r.uniform(-.16, .16)
        halves = ((-w / 2, w * cut), (w * cut, w / 2)) if i % 2 else ((-w / 2, w / 2),)
        for a, b in halves:
            e = r.uniform(-.14, .14)
            q = solid(boxp(V((x + (a + b) / 2, y + e, (z0 + z1) / 2)), (b - a - .1, d + r.uniform(-.2, .2), z1 - z0 - .12), 0, 0, r.uniform(-.8, .8), .975))
            q = chip(q, 2, r, .8)
            bits = [q]
            if split:
                p, n = V(split[0]), V(split[1]).normalized()
                n = (n + V((0, 0, r.uniform(-.25, .25)))).normalized()
                bits = [clip(q, p - n * .24, n), clip(q, p + n * .24, -n)]
                bits[1] = [([v + n * .32 + V((0, 0, -.12)) for v in f], t) for f, t in bits[1]]
            for k in bits:
                if len(k) > 3:
                    o.put(k, mats[(i + (a > -w / 2)) % 3], .22, "Ash" if mats[(i + (a > -w / 2)) % 3] == "BasaltLight" else "BasaltLight")


def hoop(o, x, y, z, w, d, h, t, mat="Iron", bolts=3):
    """네모 기둥을 조인 쇠띠: 네 판 + 앞뒤 죔쇠 볼트"""
    for a, b, s0, s1 in ((0, -d / 2 - t / 2, w + 2 * t, t), (0, d / 2 + t / 2, w + 2 * t, t), (-w / 2 - t / 2, 0, t, d), (w / 2 + t / 2, 0, t, d)):
        o.lump(boxp(V((x + a, y + b, z)), (s0, s1, h)), mat, .06)
    for s in (-1, 1):
        for i in range(bolts):
            stud(o, (x + w * (-.38 + .76 * i / (bolts - 1)), y + s * (d / 2 + t), z), (0, s, 0), h * .2, mat)
        stud(o, (x + s * (w / 2 + t), y - d * .25, z), (s, 0, 0), h * .2, mat)
        stud(o, (x + s * (w / 2 + t), y + d * .25, z), (s, 0, 0), h * .2, mat)


def beam(o, a, b, w, h, mat="Wood", seed=0, end=True):
    """손도끼로 다듬은 굵은 들보: 모서리를 넉넉히 딴 여덟모, 살짝 휘고 끝에 쇠테"""
    a, b = V(a), V(b)
    r = random.Random(seed)
    z = (b - a).normalized()
    u = V((0, 0, 1)) if abs(z.z) < .8 else V((0, 1, 0))
    x = u.cross(z).normalized()
    y = z.cross(x)
    n, c = max(2, int((b - a).length / 5)), .28
    pts = lambda t, k=1: [a.lerp(b, t) + x * p * w / 2 * k + y * q * h / 2 * k for p, q in ((1, -1 + c), (1, 1 - c), (1 - c, 1), (-1 + c, 1), (-1, 1 - c), (-1, -1 + c), (-1 + c, -1), (1 - c, -1))]
    for i in range(n):
        k = r.uniform(.97, 1.02)
        o.put(solid(pts(i / n - (.002 if i else 0), k) + pts((i + 1) / n, k)), mat, .1 if i in (0, n - 1) else 0, "WoodDark")
    for t in (.18, .5, .8):                                                                  # 갈라진 나뭇결
        p, s = a.lerp(b, t * r.uniform(.8, 1.1)), r.choice((-1, 1))
        o.lump([p + x * s * (w / 2 + e) + y * q * h + z * f for e in (-.1, .03) for q, f in ((-.05, -1.6), (.02, -1.7), (.06, 1.5), (.1, 1.4))], "WoodDark", 0)
    if end:
        for t in (.6 / (b - a).length, 1 - .6 / (b - a).length):
            q = pts(t, 1.07)
            o.put(solid([p + z * e for p in q for e in (-.4, .4)]), "Iron", .06, "Iron")


def bell():
    o = Part()
    r = random.Random(4)
    # ------------------------------------------------ 돌단: 계단 셋, 닳은 판석, 검댕
    for i, (w, d, z0, z1) in enumerate(((50, 27, -.6, 1), (45.5, 22.5, .8, 2), (41, 18, 1.8, 3))):
        n, m = (9, 5) if i == 0 else (8, 4) if i == 1 else (7, 3)
        for a in range(n):
            for b in range(m):
                if 0 < a < n - 1 and 0 < b < m - 1 and i < 2:
                    continue                                                                 # 속은 안 짓는다
                dx, dy = w / n, d / m
                q = chip(solid(boxp(V((-w / 2 + dx * (a + .5), -d / 2 + dy * (b + .5), (z0 + z1) / 2 + r.uniform(-.07, .05))), (dx - .1, dy - .1, z1 - z0), r.uniform(-.6, .6), r.uniform(-.5, .5), 0, .985)), 1 if r.random() < .5 else 0, r, .6)
                o.put(q, ("BasaltLight", "Crust", "BasaltLight", "CrustDark")[(a * 3 + b * 5 + i) % 4], .13, "Ash" if (a + b) % 3 else "CrustPale")
    for x, y, a, b in ((-3, -1, 6.4, 4.6), (4.5, 2.4, 4.6, 3.4), (-11.4, -8.4, 2.6, 2.2), (12, -8.2, 2.4, 2)):                                                  # 검댕(촛불·횃불 자리)
        o.lump([V((x + a * k * math.cos(j * TAU / 11) * r.uniform(.7, 1.1), y + b * k * math.sin(j * TAU / 11) * r.uniform(.7, 1.1), z)) for k, z in ((1, 2.9), (.96, 3.09)) for j in range(11)], "Soot", 0)
    # ------------------------------------------------ 기둥 둘: 왼쪽(-x)은 성하고 오른쪽(+x)은 갈라져 쇠띠로 묶였다
    X = 16.2
    for s in (-1, 1):
        rows, z, hs = [], 3, (4.4, 4.2, 5, 4.4, 5.2, 4.6, 5.4, 4.8, 5)
        for i, h in enumerate(hs):
            k = 1 - i * .022
            rows.append((z, z + h, (9.6 if i == 0 else 8) * k, (10.6 if i == 0 else 8.8) * k))
            z += h                                                                           # z = 46
        stones(o, s * X, 0, rows, 7 + s, split=((s * X + .4, 0, 24), (1, .12, .24)) if s > 0 else None)
        o.lump([V((s * X + a * w, b * d, h)) for h, w, d in ((3, 3.6, 4), (46, 3, 3.3)) for a in (-1, 1) for b in (-1, 1)], "Core", 0)                     # 속(틈으로 하늘이 안 비치게)
        for y in (-1, 1):                                                                    # 밑동 버팀돌
            o.lump(moved([V((a * 3.2, b, h)) for h, b1 in ((0, 3.4), (4.2, 1.6), (6.6, .3)) for a in (-1, 1) for b in (0, y * b1)], T((s * X, y * 5.2, 3))), ("Crust", "BasaltLight")[y > 0], .3, 2, 5 + y)
        # 안쪽 까치발: 멍에 굴대를 받친다
        for i, (z0, h, out) in enumerate(((30.6, 2.6, 1.6), (33.2, 2.6, 2.8), (35.8, 2.4, 4))):
            o.lump(boxp(V((s * (X - 3.6 - out / 2), 0, z0 + h / 2)), (out + 1.4, 6.6 + i * .5, h - .08), 0, 0, 0, 1), ("Crust", "BasaltLight", "Crust")[i], .24, 1, i + s, "CrustPale" if i % 2 == 0 else "Ash")
        o.lump(boxp(V((s * (X - 5.8), 0, 38.7)), (3, 4.4, 1.4)), "Bronze", .12)               # 굴대 받침(청동 베어링)
        turn(o, ((1.05, -1.3), (2, -1.3), (2, 1.3), (1.05, 1.3)), "Bronze", 16, M=T((s * (X - 5.8), 0, 40.6)) @ ROT(PI / 2, 4, "Y"))
        for y in (-1.7, 1.7):
            stud(o, (s * (X - 5.8) - s * 1.5, y, 38.7), (-s, 0, 0), .34)
        # 기둥머리: 불꽃처럼 밖으로 치솟은 뿔돌
        for i, (dx, w, h, lean, m) in enumerate(((0, 7.4, 13.6, .16, "BasaltLight"), (3.6, 4.4, 8.6, .42, "Crust"), (-3.4, 3.6, 7, -.12, "Crust"))):
            o.lump(moved([V((a * w / 2 * k, b * 3.9 * k2, hh)) for hh, k, k2 in ((0, 1, 1), (h * .55, .86, .86), (h, .22, .4)) for a in (-1, 1) for b in (-1, 1)], T((s * (X + dx), 0, 45.4)) @ ROT(s * lean, 4, "Y")), m, .34, 2, i + s, "Ash" if m == "BasaltLight" else "CrustPale")
        # 기둥 정면 청동 판: 불꽃 하나
        o.lump(boxp(V((s * X, -4.5, 24)), (4, .4, 7.4)), "Bronze", .14)
        for q, m, y in (([(-1.4, 21.2), (1.3, 21), (1.6, 23), (.9, 24.4), (1.1, 25.8), (0, 27.4), (-.3, 25.2), (-1.2, 24.2), (-1.7, 22.6)], "BronzeWarm", -4.95), ([(-.6, 21.6), (.6, 21.5), (.7, 22.8), (.1, 24.4), (-.5, 23.4)], "Gold", -5.12)):
            o.lump([V((s * X + a, yy, z)) for a, z in q for yy in (y, -4.6)], m, .06)
        for a in (-1.7, 1.7):
            for z in (20.7, 27.3):
                stud(o, (s * X + a, -4.7, z), (0, -1, 0), .26)
    for z, h in ((11.4, 1.3), (20.4, 1.2), (30.2, 1.3)):                                     # 갈라진 기둥의 쇠띠
        if z == 20.4:
            z = 18.6
        k = 1 - (z - 3) / 43 * .18
        hoop(o, X + .16, 0, z, 8.5 * k, 9.1 * k, h, .34)
    for z, a in ((14.6, .3), (34.4, -.2)):                                                   # 틈에 박은 나무 쐐기
        o.lump(moved([V((p * w, y, h)) for h, w in ((-1, .7), (1.2, .28)) for p in (-1, 1) for y in (-.9, .3)], T((X + .3 - (z - 24) * .24, -4.3, z)) @ ROT(a, 4, "Y")), "Wood", .06)
    # ------------------------------------------------ 윗들보: 돌 다섯을 맞물린 인방 + 청동 불꽃
    for i, (a, b, h) in enumerate(((-21, -12.4, 5), (-12.5, -4.4, 4.6), (-4.6, 4.6, 5.6), (4.4, 12.5, 4.6), (12.4, 21, 5))):
        o.lump([V((x, y, z)) for x, z in ((a + .08 - (.9 if i > 2 else -.9 if i < 2 else -.9), 46), (b - .08 - (.9 if i > 1 else -.9), 46), (b - .08, 46 + h), (a + .08, 46 + h)) for y in (-4.4, 4.4)], ("Crust", "BasaltLight", "Crust", "BasaltLight", "CrustDark")[i], .34, 2, i, "CrustPale" if i % 2 == 0 else "Ash")
    o.lump(boxp(V((0, 0, 49)), (40, 7.6, 4)), "Core", 0)
    for i, (a, b) in enumerate(((-19, -9.8), (-9.9, -.2), (.1, 9.8), (9.7, 19))):                                                                            # 덮개돌
        o.lump(boxp(V(((a + b) / 2, 0, 52)), (b - a - .1, 10.6, 1.9), 0, 0, 0, .95, .8), ("BasaltLight", "Crust")[i % 2], .3, 2, i + 9, "Ash")
    for i, (x, w, h, lean) in enumerate(((0, 4.4, 12.4, .04), (-3.4, 3.4, 8, -.22), (3.5, 3.4, 7.2, .26), (-6.2, 2.6, 4.8, -.4), (6.2, 2.6, 4.4, .42))):       # 꼭대기 불꽃 장식(청동)
        M = T((x, 0, 52.6)) @ ROT(lean, 4, "Y")
        q = [(-w / 2, 0), (w / 2, 0), (w * .56, h * .26), (w * .2, h * .5), (w * .26, h * .7), (-.1 * w, h), (-w * .12, h * .68), (-w * .5, h * .42), (-w * .58, h * .18)]
        plate(o, [M @ V((u, 0, v)) for u, v in q], M.to_3x3() @ V((0, 1, 0)), 1.5 - .18 * i, "Bronze")
        plate(o, [M @ V((u * .3 + w * (.12 if i % 2 else -.2), 0, v * .3)) for u, v in q], M.to_3x3() @ V((0, 1, 0)), 1.98 - .18 * i, "Verdigris")
        plate(o, [M @ V((u * .55, 0, v * .55 + h * .06)) for u, v in q], M.to_3x3() @ V((0, 1, 0)), 1.9 - .18 * i, "BronzeWarm")
    o.lump(boxp(V((0, 0, 53)), (17, 3.6, 1)), "Bronze", .14)
    # ------------------------------------------------ 멍에(굵은 통나무)와 굴대, 종을 매단 쇠끈
    beam(o, (-9.6, 0, 40.6), (9.6, 0, 40.6), 4.6, 5, "Wood", 3)
    for x in (-6.4, 6.4):
        hoop(o, x, 0, 40.6, 1.3, 4.8, 5.1, .2, bolts=2)
    for s in (-1, 1):
        lathe(o, ((1, 0), (1, 4)), "Iron", 12, T((s * 9, 0, 40.6)) @ ROT(s * PI / 2, 4, "Y"))
    for x in (-3.3, -1.15, 1.15, 3.3):                                                        # 멍에를 감아 내려와 종 꼭지를 문 쇠끈
        for y in (-1, 1):
            o.lump(boxp(V((x, y * 2.55, 38.6)), (1.1, .42, 9)), "Iron", .06)
            for z in (36, 40.6, 42.4):
                stud(o, (x, y * 2.76, z), (0, y, 0), .3, "Iron")
        o.lump(boxp(V((x, 0, 43.3)), (1.1, 5.5, .42)), "Iron", .06)
        o.lump(boxp(V((x, 0, 34.6)), (1.3, 5.6, .8)), "Iron", .08)
    # 종 꼭지: 여섯 고리(용두 대신 굵은 청동 고리)
    lathe(o, ((3.6, 18.6), (3.2, 19.4)), "Bronze", 16, T((0, 0, ZL)))
    lathe(o, ((2.2, 19.4), (2, 21.6)), "Bronze", 10, T((0, 0, ZL)))
    for i in range(6):
        a = i * TAU / 6 + .26
        link(o, T((2.6 * math.cos(a), 2.6 * math.sin(a), ZL + 20)) @ ROT(a, 4, "Z"), 4.2, 3, .5, "Bronze")
    # ------------------------------------------------ 종
    shell_bell(o)
    for h, w, d, m in ((.35, .8, .3, "Bronze"), (2.45, .5, .26, "Gold"), (3.05, .3, .2, "Gold"), (7.3, .46, .26, "Gold"), (8.0, .26, .18, "Bronze"), (11.2, .3, .2, "Bronze"), (11.75, .5, .28, "Gold"), (15.7, .5, .26, "Gold"), (17.2, .4, .24, "Bronze")):
        if h > .5:                                                                           # 입술 테는 이가 빠져 있어 두르지 않는다
            turn(o, ((rad(h) - .1, h), (rad(h) + d, h + w * .18), (rad(h + w) + d, h + w * .82), (rad(h + w) - .1, h + w)), m, 44, ZL)
    n = 11                                                                                   # 용암 물결: 말려 넘어가는 마루가 한 바퀴
    for i in range(n):
        q, w = i * TAU / n, TAU * rad(5) / n
        relief(o, q, [(w * a, 3.45 + b) for a, b in ((0, 0), (.99, 0), (.99, .5), (.8, .75), (.62, 1.3), (.56, 1.95), (.64, 2.4), (.8, 2.45), (.88, 2.1), (.8, 1.75), (.98, 1.9), (1.04, 2.5), (.9, 3.15), (.6, 3.4), (.32, 2.95), (.16, 2), (0, .9))], .36, "BronzeWarm")
        relief(o, q, [(w * a, 3.45 + b) for a, b in ((.72, 2.95), (.45, 2.75), (.33, 1.9), (.36, 1.1), (.44, 1.9), (.54, 2.55))], .5, "Gold")
    for i, s in enumerate(ROMAN):                                                            # 로마 숫자 띠(열두 시각)
        numeral(o, -PI / 2 + i * TAU / 12, s, 2.1, 8.75, "Gold")
        relief(o, -PI / 2 + (i + .5) * TAU / 12, [(-.2, 9.75), (0, 9.4), (.2, 9.75), (0, 10.1)], .26, "BronzeWarm")
    for i in range(18):                                                                      # 불꽃 띠: 큰 혀와 작은 혀
        a, big = i * TAU / 18, i % 2 == 0
        h = 3.1 if big else 2
        w = .92 if big else .66
        relief(o, a, [(-w, 12.4), (w, 12.4), (w * 1.1, 12.4 + h * .24), (w * .5, 12.4 + h * .5), (w * .62, 12.4 + h * .72), (-.1, 12.4 + h), (-w * .2, 12.4 + h * .66), (-w * .9, 12.4 + h * .46), (-w * 1.15, 12.4 + h * .2)], .3, "BronzeWarm" if big else "Gold")
    for i in range(46):                                                                      # 녹청이 테 밑에서 흘러내린 자국
        a, top, ln = i * 2.4, (2.4, 7.2, 11.1, 15.6, 17.1)[i % 5], r.uniform(.9, 2.6 if i % 5 else 1.4)
        w = r.uniform(.12, .42)
        relief(o, a, [(-w * .3, top - ln), (w * .3, top - ln * .94), (w, top - ln * .3), (w * .8, top), (-w, top), (-w * .8, top - ln * .4)], .06, "Verdigris", .04)
    for i in range(13):                                                                      # 어깨의 녹청 얼룩
        a, z, w = i * 2.1, 15.95 + .08 * (i % 3), r.uniform(.5, 1.3)
        relief(o, a, [(-w, z), (w * .4, z - .1), (w, z + .5), (w * .3, z + 1.1), (-w * .7, z + .9)], .07, "Verdigris", .04)
    # 추: 안에서 올려다보면 보인다
    link(o, T((0, 0, ZL + 16.6)), 3, 2.6, .4, "Iron")
    lathe(o, ((.5, 3.4), (.42, 9), (.56, 15.6)), "Iron", 8, T((0, 0, ZL)) @ ROT(.05, 4, "X"))
    lathe(o, ((.8, -1.4), (1.1, -.2), (2, .9), (2.4, 2.3), (1.9, 3.5), (.9, 4.2)), "Iron", 12, T((0, -.1, ZL)) @ ROT(.05, 4, "X"))
    # ------------------------------------------------ 당목: 뒤(+y)로 뻗은 들보 둘에서 사슬로 매단 통나무
    for s in (-1, 1):
        beam(o, (s * 13.2, 3, 44), (s * 13.2, 25.4, 44), 2.4, 2.8, "Wood", 11 + s)
        beam(o, (s * 13.4, 4, 33.4), (s * 13.2, 14.6, 43), 1.7, 1.7, "Wood", 14 + s, False)   # 버팀대
        hoop(o, s * 13.2, 5.6, 44, 2.4, 2, 3.2, .22, bolts=2)
    for i, y in enumerate((14.8, 23.2)):
        beam(o, (-15.6, y, 46.4), (15.6, y, 46.4), 2.2, 2.4, "Wood", 21 + i)
        for s in (-1, 1):
            o.lump(boxp(V((s * 13.2, y, 45.9)), (1, 2.8, 3.8)), "Iron", .06)
            o.lump(boxp(V((s * 2.4, y, 46.4)), (.9, 2.6, 2.9)), "Iron", .06)
            chain(o, [(s * 2.4, y, 45), (s * 1.35, y, 19.2)], 2.3, 1.5, .24, broken=False)
    LZ = 17.6
    beam(o, (0, 12.4, LZ), (0, 26, LZ), 3.3, 3.3, "WoodDark", 31, False)
    for y, w in ((12.7, .9), (14.8, .8), (19, .7), (23.2, .8), (25.6, .7)):                                                                                    # 쇠테
        o.put(solid([V((a * 1.78, y + e, LZ + b * 1.78)) for a, b in ((1, -.7), (1, .7), (.7, 1), (-.7, 1), (-1, .7), (-1, -.7), (-.7, -1), (.7, -1)) for e in (-w / 2, w / 2)]), "Iron", .07, "Iron")
    lathe(o, ((1.5, 0), (1.62, .7), (1.2, 1.5), (.5, 1.8)), "Bronze", 12, T((0, 12.4, LZ)) @ ROT(PI / 2, 4, "X"))                                             # 종을 때리는 청동 머리
    for s in (-1, 1):
        for y in (14.8, 23.2):
            link(o, T((s * 1.5, y, LZ + 1.9)) @ ROT(PI / 2, 4, "Z"), 1.8, 1.4, .24, "Iron")
        rope = [(s * 1.5, 24.8, LZ - 1), (s * 1.9, 25, 13.4), (s * 1.7, 25.2, 10), (s * 2, 25.1, 7)]                                                           # 당기는 밧줄
        for p, q in zip(rope, rope[1:]):
            p, q = V(p), V(q)
            for k in range(6):                                                               # 꼬인 마디
                a, b = p.lerp(q, k / 6), p.lerp(q, (k + 1.05) / 6)
                o.lump([c + V((math.cos(j * TAU / 5 + k * .6) * .19, math.sin(j * TAU / 5 + k * .6) * .19, 0)) for c in (a, b) for j in range(5)], "Linen", 0)
        lathe(o, ((.3, 0), (.42, .5), (.24, .9)), "Linen", 8, T((s * 2, 25.1, 6.6)))
        lathe(o, ((.5, -1.5), (.28, 0)), "Linen", 8, T((s * 2, 25.1, 6.7)))
    # ------------------------------------------------ 발치: 촛농과 초, 떨어진 돌
    lamps = []
    for x, y, h, w in ((-11.2, -7.2, 1.5, .3), (-11.9, -7.8, .9, .34), (-10.4, -7.9, .6, .3), (-12.6, -7.1, 1.1, .26), (11.6, -7.4, 1.2, .3), (12.4, -7.9, .7, .34), (10.9, -8, .5, .28), (-1.4, 6.9, .8, .3), (1.2, 7.3, 1.1, .28)):
        lathe(o, ((w, 0), (w * .94, h)), "Parchment", 8, T((x, y, 3)))
        o.lump([V((x + math.cos(j * TAU / 9) * w * k * r.uniform(1.5, 3), y + math.sin(j * TAU / 9) * w * k * r.uniform(1.4, 2.6), z)) for k, z in ((1, 2.95), (.7, 3.13)) for j in range(9)], "Parchment", 0)                      # 흘러 굳은 촛농
        for j in range(3):
            a = j * 2.2 + x
            o.lump(boxp(V((x + math.cos(a) * w, y + math.sin(a) * w, 3 + h * .62)), (.14, .14, h * r.uniform(.4, .74))), "Parchment", 0)
        o.lump([V((x + a * .09, y + b * .09, 3 + h + z)) for a, b, z in ((-1, 0, .1), (1, 0, .1), (0, -1, .1), (0, 1, .1), (-1.2, 0, .24), (1.2, 0, .24), (0, 0, .62))], "Glow", 0)
        if h > 1:
            lamps.append([round(x, 2), round(y, 2), round(3 + h + .4, 2)])
    for x, y, w in ((21.6, -7.6, 1.5), (23, -5.4, 1), (20.6, -10.8, .8), (22.4, 6.8, 1.2)):  # 갈라진 기둥에서 떨어진 돌
        o.lump(boxp(V((x, y, w * .36 + (1.9 if abs(x) < 22.6 and abs(y) < 11 else .9 if abs(y) < 13 else 0))), (w * 1.5, w * 1.2, w), 14, 9, 40 * w, .8), "BasaltLight", .16, 2, x, "Ash")
    return o, lamps


def plate(o, pts, n, t, mat):
    """오목해도 되는 윤곽을 두께 t 로 세운 판"""
    n = V(n).normalized()
    mi, k = KEYS.index(mat), len(pts)
    a, b = [o.bm.verts.new(p - n * t / 2) for p in pts], [o.bm.verts.new(p + n * t / 2) for p in pts]
    fs = [o.bm.faces.new((a[i], a[(i + 1) % k], b[(i + 1) % k], b[i])) for i in range(k)] + [o.bm.faces.new(a[::-1]), o.bm.faces.new(b)]
    bmesh.ops.recalc_face_normals(o.bm, faces=fs)
    fs = [f for f in fs if len(f.verts) == 4] + bmesh.ops.triangulate(o.bm, faces=[f for f in fs if len(f.verts) > 4])["faces"]
    for f in fs:
        f.material_index = mi


# ════════════════════════════════ 자세 ════════════════════════════════
def frame(z, y):
    """z = 뼈의 반대쪽, y 쪽으로 세운 3축"""
    z = z.normalized()
    y = (y - z * y.dot(z)).normalized()
    return Matrix((y.cross(z), y, z)).transposed()


def eul(r):
    return ROT(math.radians(r[2]), 3, "Z") @ ROT(math.radians(r[1]), 3, "Y") @ ROT(math.radians(r[0]), 3, "X")


def solve(P, pose):
    """자세 → 부위마다 (관절 자리, 회전). root = (자리, 회전 행렬). 몸통은 각, 팔다리는 손목·발목이 닿을 곳(자세 좌표)으로 적는다"""
    out = {}
    pos, R0 = pose["root"]
    out["Pelvis"] = (V(pos), R0 @ eul(pose.get("Pelvis", (0, 0, 0))))
    rest = {k: V(j) for k, j in J.items()}

    def hang(k):
        p, R = out[PARENT[k]]
        return p + R @ (rest[k] - rest[PARENT[k]]), R
    for k in ("Belly", "Torso", "Head", "Jaw"):
        p, R = hang(k)
        out[k] = (p, R @ eul(pose.get(k, (0, 0, 0))))
    for up, low, end, sgn in (("ArmUpper", "ArmLower", "Hand", 1), ("LegUpper", "LegLower", "Foot", -1)):
        for n in "RL":
            S, R = hang(up + n)
            tgt, pole, f, d = (V(q) for q in pose[end + n])                                  # 끝 자리 · 팔꿈치(무릎) 쪽 · 손가락(발끝) 쪽 · 손등(발등) 쪽
            a, b = (rest[up + n] - rest[low + n]).length, (rest[low + n] - rest[end + n]).length
            v = tgt - S
            ln = min(v.length, (a + b) * .998)
            if v.length > a + b:
                print("   닿지 않음", up + n, round(v.length - a - b, 1))
            v.normalize()
            h = (a * a - b * b + ln * ln) / (2 * ln)
            pp = (pole - v * pole.dot(v)).normalized()
            E = S + v * h + pp * math.sqrt(max(a * a - h * h, 0))
            W = S + v * ln
            out[up + n] = (S, frame(S - E, pp * sgn))
            out[low + n] = (E, frame(E - W, pp * sgn))
            if end == "Hand":
                out[end + n] = (W, frame(-f, -d))
                p, R = hang("Fingers" + n)
                out["Fingers" + n] = (p, R @ eul((pose.get("Curl" + n, 0), 0, 0)))
            else:                                                                            # 발: f = 발끝, d = 발등(위)
                out[end + n] = (W, frame(d, -f))
    return {k: T(p) @ R.to_4x4() for k, (p, R) in out.items()}


def cols(x, y, z):
    return Matrix((x, y, z)).transposed()


I3 = Matrix.Identity(3)
SUP = cols((-1, 0, 0), (0, 0, -1), (0, -1, 0))                                               # 바로 누움: 머리 -y, 배가 위
SIDE = cols((0, 0, -1), (1, 0, 0), (0, -1, 0))                                               # 옆으로: 머리 -y, 앞이 -x(로블록스 +x = 방 쪽), 오른쪽이 위
UP, DN = (0, 0, 1), (0, 0, -1)
POSES = {
    # 몹으로 선 자세: 굽은 등, 긴 팔
    "Stand": dict(root=((0, 1, 26.6), I3), Pelvis=(10, 0, 0), Belly=(8, 0, 0), Torso=(12, 0, 0), Head=(-26, 0, 0), Jaw=(0, 0, 0),
                  HandR=((-28, -15, 21), (-.6, 1, .1), (.16, -.2, -1), (-.35, -1, .1)), HandL=((27, -11, 20.4), (.6, 1, .1), (-.16, -.1, -1), (.35, -1, .1)), CurlR=10, CurlL=18,
                  FootR=((-10.6, -3.4, 5), (-.3, -1, 0), (-.3, -1, 0), UP), FootL=((10, 3.4, 5), (.3, -1, 0), (.34, -1, 0), UP)),
    # ① 바로 누움: 오른팔은 바닥에, 왼팔은 배 위. 한쪽 무릎을 세웠다
    "Supine": dict(root=((0, 10, 12), SUP), Belly=(3, 0, 2), Torso=(3, 0, 3), Head=(-46, 0, -34), Jaw=(7, 0, 0),
                   HandR=((26, 13, 7), (1, -.2, .1), (.12, 1, -.12), (.2, .1, 1)), CurlR=-14, HandL=((-7, 1, 27), (-1, .4, .1), (1, .3, -.28), (.1, .1, 1)), CurlL=6,
                   FootR=((10, 33, 6.6), (.5, 0, 1), (.45, .25, 1), (.1, -1, .2)), FootL=((-11, 24.5, 5), (-.25, 0, 1), (-.3, 1, 0), UP)),
    # ② 옆으로 웅크림(반쯤 엎드림): 앞은 로블록스 +x(방 쪽), 위쪽 팔·무릎이 앞으로 넘어와 바닥을 짚고, 아래쪽 팔은 등 뒤로 흘렀다
    "Side": dict(root=((6, 9, 13.4), ROT(math.radians(-38), 3, "Y") @ SIDE), lift=1.6, Pelvis=(0, -6, 0), Belly=(8, -8, 0), Torso=(8, -8, 0), Head=(2, 23, -44), Jaw=(6, 0, 0),
                 HandL=((22, 6, 5), (1, 0, .3), (.2, 1, 0), (0, 0, -1)), CurlL=-4, HandR=((-31, -3, 6.4), (.1, 1, -.1), (-1, -.35, -.08), (0, -.05, 1)), CurlR=4,
                 FootL=((6, 31, 5.6), (-1, -.1, .1), (-.8, .5, 0), (-.3, -1, .05)), FootR=((-15, 22, 6), (-1, -.6, .3), (-.7, .7, -.05), (.3, -.6, .8))),
    # ③ 벽(+y)에 기대앉아 고개 숙임
    "Sit": dict(root=((0, 5, 8), I3), Pelvis=(-14, 0, 0), Belly=(5, 0, 2), Torso=(12, 0, 3), Head=(26, -5, 8), Jaw=(4, 0, 0),
                HandL=((25, -4, 5.4), (1, .5, .2), (.2, -1, .02), (.1, .1, -1)), CurlL=-8, HandR=((-15, -17, 19), (-1, .3, .3), (.12, -.6, -.8), (-.1, -1, .5)), CurlR=4,
                FootL=((12, -16.5, 6.6), (.3, -.1, 1), (.4, -.25, 1), (.15, 1, .3)), FootR=((-13.5, -11, 5), (-.35, -.4, 1), (-.4, -1, 0), UP)),
}


def bounds(P, pose):
    """부위마다 바닥(z)과 전체 상자"""
    lo, all_ = {}, []
    for k, M in pose.items():
        q = [M @ (v.co - P[k].j) for v in P[k].bm.verts]
        lo[k] = min(v.z for v in q)
        all_ += q
    return lo, [round(f(v[i] for v in all_), 1) for i in range(3) for f in (min, max)]


TRUNK = ("Pelvis", "Belly", "Torso")


def settle(P, name):
    """몸통의 가장 낮은 곳이 바닥에 살짝 눌리게 골반 높이를 맞춘 자세"""
    pose = dict(POSES[name])
    if name != "Stand":
        (x, y, z), R = pose["root"]
        for _ in range(3):
            M = solve(P, pose)
            q = sorted((M["Pelvis"] @ (v.co - P["Pelvis"].j)).z for v in P["Pelvis"].bm.verts)
            z -= q[len(q) // 40] + .2 - pose.get("lift", 0)
            pose["root"] = ((x, y, z), R)
    return solve(P, pose)


def hull2(pts):
    """평면 볼록 둘레(반시계)"""
    pts, out = sorted({(round(p.x, 2), round(p.y, 2)) for p in pts}), []
    for seq in (pts, pts[::-1]):
        h = []
        for p in seq:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        out += h[:-1]
    return [V((*p, 0)) for p in out]


def bed(P, pose, seed, v="A", heaps=(), chains=()):
    """자세마다 한 벌: 바닥에 닿은 데로 밀려 쌓인 재, 몸 위에 앉은 재와 이끼, 떨어진 껍질 조각, 끊어진 사슬(자세 좌표)"""
    from mathutils.bvhtree import BVHTree
    r, o = random.Random(seed), Part()
    m = ("Scoria", "ScoriaDark") if v == "B" else ("Crust", "CrustDark")
    vs, fs = [], []
    for k, M in pose.items():
        n = len(vs)
        P[k].bm.verts.index_update()
        vs += [M @ (q.co - P[k].j) for q in P[k].bm.verts]
        fs += [[n + q.index for q in f.verts] for f in P[k].bm.faces]
    tree = BVHTree.FromPolygons(vs, fs)

    def skirt(h, wide, high):
        c = sum(h, V()) / len(h)
        ring = []
        for i, p in enumerate(h):                                                            # 둘레를 3 스터드쯤으로 고르게
            w = h[(i + 1) % len(h)]
            n = max(1, round((w - p).length / 3.2))
            ring += [p.lerp(w, k / n) for k in range(n)]
        rows = []
        jit = [r.uniform(.6, 1.35) for _ in ring]
        for off, z in ((1, -.3), (.62, .32), (.2, .8), (-.3, 1)):
            rows.append([p + (p - c).normalized() * off * wide * j + V((0, 0, z * high * (j if z > 0 else 1))) for p, j in zip(ring, jit)])
        rows.append([c + (p - c) * .3 + V((0, 0, high * .8)) for p in ring])
        k, n, mi = [[o.bm.verts.new(p) for p in q] for q in rows], len(ring), KEYS.index("Ash")
        for a, b in zip(k, k[1:]):
            for i in range(n):
                o.bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])).material_index = mi
        o.bm.faces.new(k[-1]).material_index = mi
    for k, M in pose.items():
        low = [q for q in (M @ (w.co - P[k].j) for w in P[k].bm.verts) if q.z < 2.6]
        if len(low) > 12:
            h = hull2(low)
            if len(h) > 3:
                skirt(h, 3.4 if k in TRUNK else 2.2, 1.7 if k in TRUNK else 1.0)
    for x, y, a, b, h in heaps:                                                              # 머리·등 밑을 받친 재 더미: 크기가 다른 셋이 겹친다
        for dx, dy, k in ((0, 0, 1), (a * .62, b * .3, .62), (-a * .5, b * .46, .7)):
            j = [r.uniform(.78, 1.16) for _ in range(12)]
            o.lump([V((x + dx + a * k * q * math.cos(i * TAU / 12) * j[i], y + dy + b * k * q * math.sin(i * TAU / 12) * j[i], z * h * k + (.4 * j[i] if z > .3 else 0))) for q, z in ((1.12, -.05), (.86, .3), (.6, .74), (.3, 1)) for i in range(12)], "Ash", 0)
    for k, M in pose.items():                                                                # 위를 보는 넓은 판에만 재·이끼
        for f in P[k].tops:
            q = [M @ (p - P[k].j) for p in f]
            n, c = nrm(q), sum(q, V()) / len(q)
            if n.z < .72 or c.z < 4 or tree.ray_cast(c + n * 1.2, V((0, 0, 1)), 40)[0]:
                continue
            u = r.random()
            if u < .34:
                grow(o, q, "Ash", r, .82, .34)
            elif u < (.42 if v == "B" else .54):
                grow(o, q, "Moss", r, .8, .4)
    foot = hull2([q for q in vs if q.z < 3])
    for i in range(26):                                                                      # 떨어져 나온 껍질
        p = foot[i * len(foot) // 26]
        d = p.normalized() * r.uniform(1.5, 6.5)
        w, a = r.uniform(.7, 2.3) * (1 if i % 3 else 1.3), r.uniform(0, TAU)
        q = [V((math.cos(a + j * TAU / 6) * w * r.uniform(.7, 1.1), math.sin(a + j * TAU / 6) * w * r.uniform(.6, .95), 0)) for j in range(6)]
        t = r.uniform(.5, 1.1)
        o.lump(moved(q + [k * .9 + V((0, 0, t)) for k in q], T(p + d + V((0, 0, -.1))) @ ROT(r.uniform(-.3, .3), 4, "X") @ ROT(r.uniform(-.3, .3), 4, "Y")), m[i % 2], .18, 1, i)
    for c in chains:
        chain(o, c, 4.2, 2.8, .5)
    return o


# ════════════════════════════════ 내보내기·미리보기 ════════════════════════════════
def objects(o, prefix, M=None):
    """재질마다 물체 하나(원점 = 관절). 2만 삼각형을 넘으면 멈춘다"""
    out = []
    o.bm.verts.index_update()
    for i, key in enumerate(KEYS):
        fs = [f for f in o.bm.faces if f.material_index == i]
        if not fs:
            continue
        at, vs, idx = {}, [], []
        for f in fs:
            q = []
            for v in f.verts:
                if v.index not in at:
                    at[v.index] = len(vs)
                    vs.append(v.co - o.j)
                q.append(at[v.index])
            idx.append(q)
        n = sum(len(q) - 2 for q in idx)
        assert n < 20000, (prefix, key, n)
        me = bpy.data.meshes.new(prefix + "_" + key)
        me.from_pydata(vs, [], idx)
        me.materials.append(L.material(key, HEX))
        ob = bpy.data.objects.new(prefix + "_" + key, me)
        bpy.context.scene.collection.objects.link(ob)
        if M:
            ob.matrix_world = M
        out.append(ob)
    return out


HEX = {k: "#%02X%02X%02X" % c for k, (c, _) in SKIN.items()}


def stage(cave=True):
    """미리보기 무대: 동굴의 따뜻한 등불 + 찬 하늘빛"""
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 24
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "PNG"
    for m in bpy.data.materials:
        if m.name in SKIN or m.name == "Floor":
            m.use_nodes = True
            b = m.node_tree.nodes.get("Principled BSDF")
            c = m.diffuse_color
            b.inputs["Base Color"].default_value = c
            m.use_backface_culling = True
            b.inputs["Roughness"].default_value = .5 if SKIN.get(m.name, (0, ""))[1] == "Metal" else .9
            b.inputs["Metallic"].default_value = .35 if SKIN.get(m.name, (0, ""))[1] == "Metal" else 0
            if SKIN.get(m.name, (0, ""))[1] == "Neon":
                b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = c, 1.6
            elif m.name in SKIN and "noise" not in m.node_tree.nodes:                        # 로블록스 재질의 얼룩 흉내
                nt = m.node_tree
                nz, mx, g = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMixRGB"), nt.nodes.new("ShaderNodeTexCoord")
                nz.name = "noise"
                nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 1.1, 6
                mx.blend_type, mx.inputs[0].default_value, mx.inputs[1].default_value = "OVERLAY", .55, c
                nt.links.new(g.outputs["Object"], nz.inputs["Vector"])
                nt.links.new(nz.outputs["Fac"], mx.inputs[2])
                nt.links.new(mx.outputs[0], b.inputs["Base Color"])
    w = sc.world or bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.055, .05, .055, 1) if cave else (.42, .47, .55, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.6 if cave else .9
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o)
    rows = ((-60, -70, 90, 330000, (1, .8, .64)), (-90, 60, 30, 90000, (1, .72, .5)), (70, -10, 30, 90000, (1, .5, .26)), (20, 80, 80, 160000, (.6, .7, 1))) if cave else ()
    for x, y, z, e, c in rows:
        li = bpy.data.lights.new("p", "POINT")
        li.energy, li.color, li.shadow_soft_size = e, c, 3
        ob = bpy.data.objects.new("p", li)
        ob.location = (x, y, z)
        sc.collection.objects.link(ob)
    if not cave:
        li = bpy.data.lights.new("s", "SUN")
        li.energy, li.angle, li.color = 3.4, .02, (1, .95, .86)
        ob = bpy.data.objects.new("s", li)
        ob.rotation_euler = (math.radians(48), 0, math.radians(-38))
        sc.collection.objects.link(ob)


def shot(name, at, look, fov=60, res=(1280, 800)):
    sc = bpy.context.scene
    cam = bpy.data.objects.get("cam") or bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    cam.location = at
    cam.rotation_euler = (V(look) - V(at)).to_track_quat("-Z", "Y").to_euler()
    cam.data.angle, cam.data.clip_end = math.radians(fov), 4000
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)


OUT = os.environ.get("GIANT_OUT", HERE)


def man(x, y, z=0, rz=0):
    """키 5 사람 표지"""
    p = Part()
    for a, h, w, d, t, m in ((-.5, 1, .96, 1, 2, "Iron"), (.5, 1, .96, 1, 2, "Iron"), (0, 3, 2, 1, 2, "Linen"), (-1.5, 3, .96, 1, 2, "Parchment"), (1.5, 3, .96, 1, 2, "Parchment"), (0, 4.6, 1.2, 1.2, 1.2, "Parchment")):
        p.lump(boxp(V((a, 0, h)), (w, d, t)), m, .06)
    return objects(p, "man", T((x, y, z)) @ ROT(rz, 4, "Z"))


def floor(z=0):
    me = bpy.data.meshes.new("floor")
    me.from_pydata([(-900, -900, z), (900, -900, z), (900, 900, z), (-900, 900, z)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.get("Floor") or bpy.data.materials.new("Floor")
    m.diffuse_color = (.075, .062, .055, 1)
    me.materials.append(m)
    ob = bpy.data.objects.new("floor", me)
    bpy.context.scene.collection.objects.link(ob)


def rbx(M):
    """블렌더 자리·회전 → 로블록스 CFrame 12수(x, y, z, r00 … r22)"""
    S_ = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
    R, p = S_ @ M.to_3x3() @ S_.transposed(), S_ @ M.translation
    return [round(v, 4) for v in (*p, *R[0], *R[1], *R[2])]


def around(o, cut=0.0):
    """로블록스 축의 (x0, x1, 밑, 위, z0, z1). cut = 삐죽한 끝을 버리는 비율"""
    q = [v.co - o.j for v in o.bm.verts]
    ax = [sorted(f) for f in ([-v.x for v in q], [v.z for v in q], [v.y for v in q])]
    k = int(len(q) * cut)
    return [round(v, 2) for a in ax for v in (a[k], a[-1 - k])]


def hang_chain():
    """족쇄에 늘어진 끊어진 사슬(원점 = 맨 위). 선 자세·몹용"""
    o = Part()
    chain(o, [(0, 0, 1), (0, 0, -13)], 4.2, 2.8, .5)
    return o


PLACE = {"A": ("Supine", "Sit"), "B": ("Side",)}                                             # 묘에 놓는 자세(깔개를 만드는 것)
BELL_HIT = [[-25, 25, 0, 1, -13.5, 13.5], [-22.8, 22.8, 0, 2, -11.3, 11.3], [-20.5, 20.5, 0, 3, -9, 9], [-20.6, -11.8, 3, 58, -5, 5], [11.8, 20.6, 3, 58, -5, 5], [-21, 21, 46, 53, -5, 5],
            [-7, 7, 14, 36, -7, 7], [-10.5, 10.5, 38, 43, -2.4, 2.4], [-1.8, 1.8, 15.8, 19.4, 10.6, 26]]


def export():
    """Kalodor 틀 약속: 메시 이름 = 'G번호_재질', 번호 = json 의 차례. 원점은 RomanOrigin_Marker(0.8)"""
    kits, info, poses = [], {}, {}
    for v in "AB":
        P = giant(v)
        for k, o in P.items():
            kits.append((1 if v == "A" else 2, "K_Giant%s_%s" % (v, k), o))
            b = around(o, .02)
            info["K_Giant%s_%s" % (v, k)] = {"LampPt": [], "Vent": [], "box": around(o), "hit": [] if k in ("Jaw", "FingersR", "FingersL") else [b],
                                            "joint": [round(-J[k][0], 3), J[k][2], J[k][1]], "parent": PARENT.get(k)}
        for name in POSES:
            pose = settle(P, name)
            row = {"K_Giant%s_%s" % (v, k): rbx(M) for k, M in pose.items()}
            if name == "Stand":
                M = pose["ArmLowerR"]
                row["K_Giant_Chain"] = rbx(T(M @ (V((-17.5 - 7 * 1.16, 0, 23.4)) - P["ArmLowerR"].j)))
            if name in PLACE[v]:
                n = "K_Giant%s_%s_Bed" % (v, name)
                o = bed(P, pose, 7, v, *BEDS[name])
                kits.append((3, n, o))
                info[n] = {"LampPt": [], "Vent": [], "box": around(o), "hit": []}
                row[n] = rbx(Matrix())
            lo, box = bounds(P, pose)
            poses[v + "_" + name] = {"parts": row, "box": [-box[1], -box[0], box[4], box[5], box[2], box[3]]}
    kits.append((3, "K_Giant_Chain", hang_chain()))
    info["K_Giant_Chain"] = {"LampPt": [], "Vent": [], "box": around(kits[-1][2]), "hit": []}
    o, lamps = bell()
    kits.append((3, "K_GreatBell", o))
    info["K_GreatBell"] = {"LampPt": lamps, "Vent": [], "box": around(o), "hit": BELL_HIT}
    num = {n: "G%02d" % i for i, n in enumerate(info)}
    info["_poses"] = poses
    info["_skin"] = {k: [*c, m] for k, (c, m) in SKIN.items()}
    json.dump(info, open(os.path.join(HERE, "KalodorGiants.json"), "w", encoding="utf-8"), separators=(",", ":"))
    for f in (1, 2, 3):
        obs = [q for w, n, o in kits if w == f for q in objects(o, num[n])]
        mk = Part()
        mk.lump(boxp(V((0, 0, 0)), (.8, .8, .8)), "Basalt", 0)
        mk = objects(mk, "RomanOrigin")[0]
        mk.name = "RomanOrigin_Marker"
        obs.append(mk)
        bpy.ops.object.select_all(action="DESELECT")
        for q in obs:
            q.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        path = os.path.join(HERE, "KalodorGiants_%d.fbx" % f)
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                                 axis_forward="-Z", axis_up="Y", object_types={"MESH"}, mesh_smooth_type="FACE", use_mesh_modifiers=True, bake_space_transform=False)
        n = [sum(len(p.vertices) - 2 for p in q.data.polygons) for q in obs]
        print("@@ %s 메시 %d · 삼각형 %d(가장 큰 것 %d) · %.1fMB" % (os.path.basename(path), len(obs), sum(n), max(n), os.path.getsize(path) / 1e6))
        assert max(n) <= 20000 and os.path.getsize(path) < 9e6
        for q in obs:
            bpy.data.objects.remove(q)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if "export" in args:
        export()
    want = next((a[5:].split(",") for a in args if a.startswith("shot=")), None)
    for v in "AB":
        if v not in args:
            continue
        P = giant(v)
        print(v, "삼각형", {k: o.tris() for k, o in P.items()}, sum(o.tris() for o in P.values()))
        for name in want or []:
            if name not in POSES:
                continue
            pose = settle(P, name)
            lo, box = bounds(P, pose)
            print("  관절", {k: [round(a, 1) for a in M.translation] for k, M in pose.items() if "Upper" in k or k in ("Head", "Torso")})
            print(name, "상자", box, "바닥", {k: round(z, 1) for k, z in lo.items()})
            obs = [q for k, M in pose.items() for q in objects(P[k], v + k, M)]
            if name == "Stand":
                M = pose["ArmLowerR"]
                obs += objects(hang_chain(), "chain", T(M @ (V((-17.5 - 7 * 1.16, 0, 23.4)) - P["ArmLowerR"].j)))
            if name in BEDS:
                b = bed(P, pose, 7, v, *BEDS[name])
                print("  깔개", b.tris())
                obs += objects(b, "bed")
            floor()
            obs += man(*MAN[name])
            stage()
            for tag, at, look, fov in VIEWS[name]:
                shot("%s_%s_%s" % (v, name, tag), at, look, fov)
            for q in list(bpy.data.objects):
                bpy.data.objects.remove(q)
    if "bell" in args:
        o, _ = bell()
        print("종 삼각형", o.tris())
        objects(o, "bell")
        floor()
        man(-8, -11, 1.4)
        man(3, 3, 3, .6)
        stage(False)
        for tag, at, look, fov in BELL_VIEWS:
            shot("bell_" + tag, at, look, fov)


MAN = {"Stand": (-24, -26), "Supine": (28, -28), "Side": (-40, 8), "Sit": (-26, -24)}
BEDS = {   # (재 더미들 (x, y, 반폭, 반깊이, 높이), 사슬들)
    "Supine": (((4, -27, 13, 10, 8.6),), (((33, 12, .8), (38, 15, .6), (41, 21, .6), (38, 27, .6)),)),
    "Side": (((-13, -25, 9, 8, 4),), (((-29, 3, .8), (-33, 8, .6), (-31, 15, .6), (-25, 18, .6)),)),
    "Sit": (((0, 15, 17, 5, 5),), (((31, -3, .8), (36, -6, .6), (38, -13, .6), (34, -19, .6)),)),
}
BELL_VIEWS = (("far", (-90, -170, 30), (0, 4, 32), 40), ("front", (0, -96, 26), (0, 0, 33), 52), ("eye", (-20, -34, 5), (0, 0, 24), 84), ("under", (2.5, -5.5, 5.4), (0, .5, 24), 95), ("back", (62, 78, 40), (0, 8, 32), 52), ("close", (-13, -30, 19), (0, 0, 24), 58))
VIEWS = {"Stand": (("front", (-14, -142, 34), (0, 0, 34), 58), ("three", (-96, -100, 34), (0, 0, 34), 58), ("back", (86, 110, 52), (0, 0, 34), 58), ("side", (-140, 0, 34), (0, 0, 34), 58), ("eye", (-24, -66, 5), (0, 0, 34), 84), ("face", (-14, -62, 58), (0, -16, 58), 38)),
         "Supine": (("three", (88, -64, 50), (0, 3, 6), 58), ("low", (70, 44, 5), (0, 0, 10), 72), ("top", (0, 3, 130), (0, 3.1, 0), 58), ("head", (34, -76, 14), (0, -20, 10), 55)),
         "Side": (("three", (-98, -60, 46), (0, 0, 14), 56), ("low", (-78, 40, 5), (0, -2, 18), 72), ("top", (0, 0, 135), (0, .1, 0), 58), ("back", (100, 52, 50), (0, 0, 14), 56)),
         "Sit": (("three", (-86, -92, 34), (0, -2, 22), 52), ("low", (30, -76, 5), (0, 0, 22), 72), ("front", (0, -120, 26), (0, 0, 22), 46), ("side", (118, -14, 26), (0, 0, 22), 46))}

if __name__ == "__main__":
    main()
