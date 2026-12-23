# -*- coding: utf-8 -*-
"""kalodor_objects2.py — 지열지대 지상에 마지막까지 부품으로 남아 있던 물건 일곱: 어귀 문 · 식은 화덕 · 채석장(기중기·돌 수레·갱도 입구·거인의 망치와 정) · 봉인단 · 쇠막대 · 금고 표. (2026-12-24)

  blender -b -P models/kalodor_objects2.py              → KalodorObjects_5.fbx(9MB 넘으면 _6 …), KalodorObjects.json 끝에 이 틀들을 잇는다
  blender -b -P models/kalodor_objects2.py -- 이름 …     → 그 틀만 지어 검사(파일은 안 씀)
약속은 kalodor_objects.py 와 같다(원점·앞 -y·이름 O_…). 메시 번호는 그 json 의 차례를 이어 O30_ 부터라 tools/kalodor_kit.py 가 그대로 읽는다.
**kalodor_objects.py 를 다시 내면 json 과 _5 뒤 파일이 지워지므로 이 파일도 이어서 다시 돌린다.**
기울어 놓이는 정 둘은 P.kit 이 기울기를 못 받아서 기운 채로 굽는다. 자리·부딪힘은 회사/지열_물건조사.md 5절."""
import json
import math
import os
import random
import sys
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector, noise  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import hanok_lib as L  # noqa: E402
import kalodor_relics as C  # noqa: E402
import kalodor_under as U  # noqa: E402
import kalodor_wares as W  # noqa: E402
import kalodor_street as K  # noqa: E402
import kalodor_objects as O  # noqa: E402
import roman_lib as R  # noqa: E402
import zfight_scan as Z  # noqa: E402
from kalodor_furn import ball, bx, check, finish, lathe, points  # noqa: E402
from kalodor_relics import RX, RY, RZ, S as SC, T as AT  # noqa: E402
from kalodor_street import ash, blaze, board, dirm, face, frag, hang, lash, limb, mould, plank, ribbon, rosette, tier  # noqa: E402

PI, V, I4 = math.pi, Vector, Matrix()
_C = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))                                                  # 로블록스 → 블렌더
PX = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))                              # 몸 축 z 를 x 로 눕힌다(폭 → y, 깊이 → z)


# ---------------------------------------------------------------- 자리
def B(x, y, z):
    """로블록스 자리 → 블렌더"""
    return V((-x, z, y))


def rb(x, y, z, rx=0, ry=0, rz=0):
    """로블록스 부품의 자리와 돌림(도, geo_build.rot 과 같은 차례) → 블렌더 자리"""
    r = Matrix.Rotation(math.radians(ry), 3, "Y") @ Matrix.Rotation(math.radians(rx), 3, "X") @ Matrix.Rotation(math.radians(rz), 3, "Z")
    return Matrix.Translation(B(x, y, z)) @ (_C @ r @ _C.transposed()).to_4x4()


# ---------------------------------------------------------------- 도형: 두드린 쇠와 깬 돌
def octa(w, d, c, k=1, j=1):
    """귀를 c 만큼 깎은 네모의 둘레 점과 바깥 방향. k = 긴 변, j = 깎은 귀를 나누는 수"""
    a, b, c = w / 2, d / 2, min(c, w * .45, d * .45)
    q = [(a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c), (-a + c, -b), (a - c, -b)]
    out = []
    for i in range(8):
        p, r = q[i], q[(i + 1) % 8]
        n = k if i % 2 == 0 else j
        no = V((r[1] - p[1], p[0] - r[0], 0))
        no = no.normalized() if no.length > 1e-6 else V((p[0], p[1], 0)).normalized()
        out += [(V((p[0] + (r[0] - p[0]) * t / n, p[1] + (r[1] - p[1]) * t / n, 0)), no) for t in range(n)]
    return out


def billet(g, m, M, secs, k=8, j=2, step=.7, wob=None, post=None):
    """몸 축 z 를 따라가는 네모꼴 덩이. secs = [(z, 폭, 깊이, 귀깎기)…]. wob(p) = 면 바깥으로 미는 만큼, post(p) = 마지막 손질(뜯긴 귀·갈라진 전)"""
    rows = []
    for a, b in zip(secs, secs[1:]):
        n = max(1, math.ceil(max(abs(b[0] - a[0]), abs(b[1] - a[1]) / 2, abs(b[2] - a[2]) / 2) / step))
        rows += [[a[i] + (b[i] - a[i]) * t / n for i in range(4)] for t in range(n)]
    rows.append(list(secs[-1]))
    rings = []
    for i, (z, w, d, c) in enumerate(rows):
        p, q = rows[max(0, i - 1)], rows[min(len(rows) - 1, i + 1)]
        dz, dr = q[0] - p[0], (q[1] + q[2] - p[1] - p[2]) / 4
        ring = []
        for v, no in octa(w, d, c, k, j):
            v = V((v.x, v.y, z))
            if wob:
                v += (no * dz - V((0, 0, dr))).normalized() * wob(v)
            ring.append(post(v) if post else v)
        rings.append(ring)
    K.loft(g, m, [[M @ v for v in r] for r in rings])


def dents(s, d, seed=0.0, rough=.0):
    """망치 자국: s 간격의 옴폭한 자리 + 잔결"""
    o = V((seed, seed * 1.7, seed * .3))

    def f(p):
        k = noise.voronoi(p / s + o)[0][0] / .62
        return -d * max(0, 1 - k * k) + rough * noise.noise(p * .55 + o)
    return f


def crag(s, a, seed=0.0):
    """깬 돌의 거친 살"""
    o = V((seed * 3.1, seed, seed * .7))
    return lambda p: a * (noise.noise(p / s + o) + .5 * noise.noise(p / s * 2.3 + o) + .35 * (noise.cell(p / s * .9 + o)))


def plane(co, no, seed=0.0, a=.25):
    """뜯겨 나간 귀: 판 너머의 점을 판으로 끌어오고 거칠게"""
    co, no = V(co), V(no).normalized()

    def f(p):
        e = (p - co).dot(no)
        return p - no * (e + a * (.6 + noise.noise(p * .8 + V((seed, 0, 0))) + .5 * noise.noise(p * 2.1))) if e > 0 else p
    return f


def block(g, m, M, ln, w, d, rough=(0, 0), seed=0, c=.18, a=.05, cuts=(), step=1.0):
    """다듬은 큰 돌(길이 x, 폭 y, 높이 z, 가운데 원점). rough = 양 끝(-x, +x)이 부러져 깊이 얼마나 우둘투둘한가. cuts = [(자리, 방향)…] 떨어진 귀"""
    e0, e1 = -ln / 2, ln / 2
    s = [(e0, .1, .1, .02), (e0, w * .5, d * .5, c), (e0, w - 2 * c, d - 2 * c, c * .5), (e0 + c, w, d, c), (e1 - c, w, d, c), (e1, w - 2 * c, d - 2 * c, c * .5), (e1, w * .5, d * .5, c), (e1, .1, .1, .02)]
    f, h = crag(1.6, a, seed), crag(1.1, 1, seed + 5)

    def wob(p):
        o = f(p)
        for z, r, q in ((e0, rough[0], -1), (e1, rough[1], 1)):
            if r and abs(p.z - z) < r:
                o += r * .55 * h(p) * (1 - abs(p.z - z) / r) - r * .2
        return o
    fs = [plane(PX.inverted() @ V(p), PX.to_3x3().inverted() @ V(n), seed + i, .12 * min(w, d) ** .5) for i, (p, n) in enumerate(cuts)]

    def post(p):
        for q in fs:
            p = q(p)
        return p
    billet(g, m, M @ PX, s, max(2, round(max(w, d) / step)), 1, step, wob, post)


def collar(g, m, M, w, d, c, prof, k=1, j=1):
    """네모 몸을 두른 띠(속이 빔). prof = 닫힌 옆모습 [(내민 만큼, 높이)…]"""
    vs, n = [], 0
    for o, z in prof:
        r = octa(w + 2 * o, d + 2 * o, c + o * .8, k, j)
        n = len(r)
        vs += [M @ V((v.x, v.y, z)) for v, _ in r]
    q = len(prof)
    g[m].add_mesh(vs, [(a * n + i, a * n + (i + 1) % n, (a + 1) % q * n + (i + 1) % n, (a + 1) % q * n + i) for a in range(q) for i in range(n)])


def hoopi(w, t=.16, lip=.05):
    """쇠띠의 옆모습(폭 w, 두께 t, 아래위 말린 턱)"""
    return [(-.12, 0), (t + lip, 0), (t + lip, w * .16), (t, w * .22), (t, w * .78), (t + lip, w * .84), (t + lip, w), (-.12, w)]


def cuff(g, a, b, s, w, t, ln, m="Iron", up=(0, 0, 1), pins=2):
    """각재 a→b 의 a 에서 s 만큼 간 자리를 문 쇠띠와 못. w = 폭(y), t = 두께(z)"""
    M = dirm(a, b, up) @ AT(s - (V(b) - V(a)).length / 2, 0, 0) @ PX
    collar(g, m, M @ AT(0, 0, -ln / 2), w + .04, t + .04, .1, hoopi(ln, .1, .04))
    for e in (-1, 1):
        for i in range(pins):
            x = w * (.5 * (i + .5) / pins * 2 - .5)
            U.rivet(g, M @ V((x, e * (t / 2 + .1), 0)), M.to_3x3() @ V((0, e, 0)), .13, m)
            y = t * ((i + .5) / pins - .5)
            U.rivet(g, M @ V((e * (w / 2 + .1), y, 0)), M.to_3x3() @ V((e, 0, 0)), .13, m)


def scab(g, m, tree, o, d, r, h=.08, seed=0, sq=1.0, n=16):
    """겉에 앉은 녹·재·그을음: o 에서 d 쪽으로 쏘아 맞은 겉을 따라가는 얇은 껍질. 가장자리가 비뚤다. tree = 겉 메시"""
    o, d = V(o), V(d).normalized()
    x = d.orthogonal().normalized()
    y = d.cross(x)
    hit = tree.ray_cast(o, d)
    if hit[0] is None:
        return
    far, rnd = (hit[0] - o).length, random.Random(seed)
    e = [rnd.uniform(.35, 1.15) for _ in range(n)]
    e = [(e[i - 1] + 2 * e[i] + e[(i + 1) % n]) / 4 + rnd.uniform(-.1, .14) for i in range(n)]
    rings = []
    for q, up in ((1.0, -.05), (.97, h * .5), (.72, h), (.42, h * 1.15), (.16, h * 1.2)):
        ring = []
        for i in range(n):
            a = 2 * PI * i / n
            s = o + (x * math.cos(a) + y * math.sin(a) * sq) * r * q * (1 + (e[i] - 1) * q)
            t = tree.ray_cast(s, d)
            if t[0] is None or abs((t[0] - s).length - far) > r * 1.1:
                t = (s + d * far, -d)
            ring.append(t[0] + (t[1] if t[1].dot(d) < 0 else -t[1]) * up)
        rings.append(ring)
    K.loft(g, m, rings)


def tree_of(g, *ms):
    """지금까지 지은 겉(ms 재질)에 쏘아 볼 나무"""
    vs, fs = [], []
    for m in ms:
        bm = g[m].bm
        bm.verts.index_update()
        n = len(vs)
        vs += [v.co.copy() for v in bm.verts]
        fs += [[n + v.index for v in f.verts] for f in bm.faces]
    return BVHTree.FromPolygons(vs, fs)


def crack(g, pts, r=.09, m="Soot"):
    """겉에 난 금: 가운데가 굵고 양 끝이 가는 꺾인 줄"""
    n = len(pts)
    U.bent(g, m, pts, [r * (.15 + .85 * math.sin(PI * (i + .35) / (n - .3))) for i in range(n)], (V(pts[-1]) - V(pts[0])).orthogonal())


def crackle(tree, o, d, a, ln, seed, turn=.9, up=.0):
    """겉을 따라 가는 금의 자리들: o(겉 밖)에서 d 로 쏘며 a 방향으로 ln 만큼 꺾여 간다"""
    rnd, d = random.Random(seed), V(d).normalized()
    a = (V(a) - d * V(a).dot(d)).normalized()
    b = d.cross(a)
    p, out, n = V(o), [], max(4, round(ln / .55))
    for i in range(n + 1):
        t = tree.ray_cast(p, d)
        if t[0] is None:
            break
        out.append(t[0] - d * up)
        s = rnd.uniform(-turn, turn)
        p = p + (a * math.cos(s) + b * math.sin(s)) * ln / n
    return out if len(out) > 2 else None


def wrap(g, m, A, s0, s1, r, pitch=1.5, wd=1.7, t=.26, seg=20):
    """자루에 비스듬히 감아 올린 가죽 끈(한쪽 가장자리가 앞 바퀴를 덮는다). A(s) = 자루 축의 (자리, 앞, 위, 옆), r(s) = 반지름"""
    n = round((s1 - s0) / pitch * seg)
    rings = []
    for i in range(n + 1):
        s = s0 + (s1 - s0) * i / n
        p, d, u, v = A(s)
        a = 2 * PI * i / seg
        k = 1 if 3 < i < n - 3 else .5
        o = u * math.cos(a) + v * math.sin(a)
        q = .05 * math.sin(i * .9) + .04 * math.sin(i * .37)
        rings.append([p + d * (x * wd / 2 + q) + o * (r(s) + (h * t + .09 * (x + 1)) * k) for x, h in ((-1, -.25), (-.86, .62), (-.4, 1), (.3, 1), (.86, .7), (1, -.1), (0, -.6))])
    K.loft(g, m, rings)


def straight(a, b, bow=0.0):
    """곧은(조금 휜) 자루 축"""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    u = d.orthogonal().normalized()
    v, ln = d.cross(u), (b - a).length
    return lambda s: (a + d * s + v * bow * math.sin(PI * s / ln), d, u, v)


def link_run(g, a, b, drop, k=1.0, gauge="Heavy", seed=0, even=False, skip=()):
    """각진 고리 사슬을 a → b 로. k = 굵기 배"""
    a, b, q = V(a) / k, V(b) / k, random.Random(seed)

    def one(t):
        for i, (c, d, s) in enumerate(U.sag(a, b, drop / k, gauge, 0, even)):
            if i not in skip:
                U.link(t, c, d, s, gauge, "Rust" if q.random() < .3 else "OldIron")
    L.transformed(g, SC(k), one)


def prism(g, m, pts, y0, y1, c=.14, M=None):
    """앞뒤(y)로 뻗은 쐐기돌: 둘레 pts = [(x, z)…], 앞뒤 모서리를 접는다"""
    M = M or I4
    mx, mz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    r = min(math.hypot(p[0] - mx, p[1] - mz) for p in pts)
    f = lambda k, y: [M @ V((mx + (x - mx) * k, y, mz + (z - mz) * k)) for x, z in pts]
    K.loft(g, m, [f(1 - c / r, y0), f(1, y0 + c), f(1, y1 - c), f(1 - c / r, y1)])


def stroke(g, m, M, a, b, w, h):
    """새긴 글자의 획 하나: 끝이 뾰족한 곧은 줄(앞 = z)"""
    a, b = V((*a, 0)), V((*b, 0))
    d = (b - a).normalized()
    n = V((-d.y, d.x, 0)) * w / 2
    e = d * w * .55
    K.loft(g, m, [[M @ (p + V((0, 0, z))) for p in (a - e * k, a + n * k, b + n * k, b + e * k, b - n * k, a - n * k)] for z, k in ((-.06, 1), (h * .6, 1), (h, .55))])


RUNES = (   # 봉인 문자: 폭 1 높이 1.6 칸 안의 획들
    (((-.3, 0), (-.3, 1.6)), ((-.3, 1.6), (.35, 1.1)), ((-.3, .9), (.35, .45))), (((0, 0), (0, 1.6)), ((-.42, 1.15), (0, 1.6)), ((.42, 1.15), (0, 1.6))),
    (((-.38, 0), (.38, 1.6)), ((.38, 0), (-.38, 1.6))), (((-.35, 0), (-.35, 1.6)), ((.35, 0), (.35, 1.6)), ((-.35, 1.15), (.35, .5))),
    (((0, 0), (0, 1.6)), ((0, .8), (.42, 1.3)), ((0, .8), (-.42, .3))), (((-.35, .8), (.05, 1.6)), ((-.35, .8), (.05, 0)), ((.38, .3), (.38, 1.3))),
    (((-.3, 0), (-.3, 1.6)), ((-.3, 1.2), (.4, 1.6)), ((-.3, .7), (.4, 1.1))), (((-.4, 0), (0, .8)), ((.4, 0), (0, .8)), ((0, .8), (0, 1.6))),
    (((-.36, 0), (-.36, 1.6)), ((-.36, 1.6), (.36, .8)), ((.36, .8), (-.36, 0))), (((-.4, .4), (.4, .4)), ((-.4, 1.2), (.4, 1.2)), ((0, 0), (0, 1.6))),
)


def rune(g, m, M, i, s, w=.17, h=.12):
    for a, b in RUNES[i % len(RUNES)]:
        stroke(g, m, M, (a[0] * s, a[1] * s), (b[0] * s, b[1] * s), w * s, h)


def fluting(g, m, M, w, h, t, n=5, dent=.2):
    """세로 골 판(가로 x, 세로 y 0..h, 두께 z 0..t)"""
    pts = [(-w / 2, 0)]
    e = .14 * w / n
    for i in range(n):
        a, b = -w / 2 + w * i / n + e, -w / 2 + w * (i + 1) / n - e
        pts += [(a - e if i == 0 else a, t)] + ([(a, t)] if i == 0 else []) + [(a + (b - a) * q, t - dent * math.sin(PI * q) ** .7) for q in (.12, .3, .5, .7, .88)] + [(b, t)]
    pts += [(w / 2, t), (w / 2, 0)]
    K.loft(g, m, [[M @ V((x, y, z - o * (z > 0))) for x, z in pts] for y, o in ((0, .1), (.1, 0), (h - .1, 0), (h, .1))])


def course(g, mats, r, w, z0, z1, n, prof=None, chips=None, k0=0, gap=.05):
    """네모로 두른 돌 한 줄: 바깥 반 폭 r, 돌 폭 w, 한 변에 n 개(풍차꼴로 물린다). prof = 위쪽 옆모습 [(내민 만큼, 위에서 내려온 만큼)…]"""
    q = (2 * r - w) / n
    p = [(0, 0)] + [(o, z1 - z0 - h) for o, h in (prof or ((0, .1), (-.07, 0)))]
    for s in range(4):
        for i in range(n):
            v = s * n + i + k0
            c = RZ(PI / 2 * s) @ V((-r + q * (i + .5), -r + w / 2, 0))
            ch = [(a, b, z1 - z0, e) for a, b, e in chips[v]] if chips and v in chips else ()
            tier(g, mats[v % len(mats)], c.x, c.y, z0, q - gap, w - gap, p, ch, PI / 2 * s)


# ---------------------------------------------------------------- 어귀 문
STONE = ("Slate", "SlateLight", "Slate", "BasaltLight", "SlateLight")


def shield(g, M, w, h):
    """기둥의 휜 네모 청동 방패(앞 = z, 가운데 원점): 붉은 판 · 말린 테 · 월계관 속 불꽃"""
    bow = lambda x: .55 * (1 - (2 * x / w) ** 2)
    f = lambda u, v, o=0.0: M @ V(((u - .5) * w, (v - .5) * h, bow((u - .5) * w) + o))
    W.sheet(g, "Bronze", f, 14, 6, .16)
    W.sheet(g, "PlasterRed", lambda u, v: f(.09 + .82 * u, .08 + .84 * v, .1), 12, 6, .08)
    for e in (0, 1):
        C.tube(g, "Bronze", I4, [f(i / 14, e, .06) for i in range(15)], .16, .16, 8)
        C.tube(g, "Bronze", I4, [f(e, i / 6, .06) for i in range(7)], .16, .16, 8)
        for i in range(5):
            ball(g, "Gold", *f(.12 + .19 * i, .045 + .91 * e, .1), .09, seg=8)
    C.wreath(g, "Gold", M @ AT(0, .1, .66), w * .31, 12, ln=w * .15)
    blaze(g, "Gold", M @ AT(0, -w * .24, .64), w * .2, .16)


def mouth(g):
    """칼로도르 어귀 문(원점 = 두 기둥 사이 땅, 폭 48 높이 48): 두 단 돌받침 · 다듬돌 귀와 세로 골의 네모 기둥 · 청동 띠와 방패 · 층진 머리 · 쐐기돌 들보는 반만 남고 끝이 부러졌다"""
    for s in (-1, 1):
        x = 17.5 * s

        def pillar(t):
            bx(t, "Basalt", 0, 0, -.5, 10, 10, 4.6, 0)
            course(t, STONE, 6.5, 2.4, -.6, 1.35, 3, ((.08, .3), (.08, .1), (0, 0)), {1: [(1, -1, .3)], 6: [(-1, -1, .5)], 9: [(1, -1, .25)]}, 1 if s > 0 else 3)
            course(t, STONE, 6.42, 2.4, 1.37, 2.9, 4, ((0, .5), (-.1, .42), (-.1, .3), (-.24, .06), (-.3, 0)), {2: [(1, -1, .6)], 7: [(-1, -1, .3)], 11: [(1, -1, .4)], 13: [(-1, -1, .7)]}, 0 if s > 0 else 2)
            course(t, ("SlateLight", "Slate"), 5.7, 2.2, 2.86, 4.4, 2, ((.04, 1.0), (.1, .8), (.1, .55), (-.1, .4), (-.32, .14), (-.5, .08), (-.55, 0)), {3: [(1, -1, .4)]}, 0)
            bx(t, "Basalt", 0, 0, 4, 8.3, 8.3, 33.4, 0)
            for k in range(4):
                F = RZ(PI / 2 * k)

                def side(q):
                    for i in range(16):                                                                  # 귀의 다듬돌: 줄마다 드나든다
                        v = i * 3 + k * 5 + (s > 0) * 4
                        o = .06 * (v % 3) + .1 * (i % 2)
                        tier(q, STONE[v % 5], -3.62, -3.62, 4.4 + 2.03 * i, 1.7 + o, 1.7 + o, [(-.1, 0), (0, .1), (0, 1.86), (-.1, 1.97)], ((-1, -1, 1.97 if v % 2 else 0, .16 + .12 * (v % 4)),) if v % 7 in (1, 4) else ())
                    bx(q, "Basalt", 0, -4.2, 4.4, 5.36, .7, 32.4, 0)
                    for z0, z1 in ((4.42, 9.36), (10.72, 16.9), (16.96, 23.4), (23.46, 29.9), (31.2, 36.86)):  # 골 판 토막
                        fluting(q, "SlateLight" if z0 in (10.72, 23.46) else "Slate", C.front(0, -4.42, z0), 5.36, z1 - z0, .5, 5, .24)
                L.transformed(t, F, side)
                for z, h in ((9.4, 1.24), (30.0, 1.1)):                                                    # 청동 띠: 못과 불꽃
                    for u in (-4.2, -2.9, 2.9, 4.2):
                        ball(t, "Bronze", *(F @ V((u, -5.06, z + h / 2))), .2, seg=10)
                    rosette(t, "Gold", F @ C.front(0, -5.02, z + h / 2), .55, 8)
                    for e in (-1, 1):
                        ribbon(t, "Gold", F @ C.front(0, -5.02, z + h / 2), [(e * .8, 0), (e * 1.2, .24), (e * 1.7, -.2), (e * 2.3, .1)], [.05, .1, .08, .02], .1)
                for i in range(9):                                                                         # 머리 밑 잇돌
                    bx(t, "SlateLight" if i % 2 else "Slate", *(F @ V((-5.2 + 1.3 * i, -5.5, 0))).to_2d(), 37.75, *((.78, .8) if k % 2 == 0 else (.8, .78)), .8, .06)
            for z, h in ((9.4, 1.24), (30.0, 1.1)):
                tier(t, "Bronze", 0, 0, z, 9.9, 9.9, [(-.1, 0), (.08, .06), (.08, .22), (0, .3), (0, h - .3), (.08, h - .22), (.08, h - .06), (-.1, h)])
            tier(t, "Slate", 0, 0, 36.8, 10.2, 10.2, [(-.4, 0), (-.1, .12), (-.1, .5), (.3, .9), (.36, 1.0)])
            tier(t, "SlateLight", 0, 0, 38.45, 11.6, 11.6, [(0, 0), (.1, .1), (.1, .3), (.4, .56), (.8, .7), (.9, .8)], ((1, -1, .8, .5),) if s > 0 else ((-1, 1, .8, .7),))
            for i in range(2):                                                                            # 맨 윗돌은 두 쪽
                tier(t, "Slate" if i else "SlateLight", -3.5 + 7 * i, 0, 39.22, 6.95, 14, [(0, 0), (0, .5), (-.12, .62), (-.12, 1.3), (-.3, 1.66)], ((2 * i - 1, -1, 1.66, .9 - .3 * i), (2 * i - 1, 1, 1.0, .4 + .4 * i)))
            for e in (-1, 1):
                shield(t, C.front(0, -5.0, 19.2) if e < 0 else RZ(PI) @ C.front(0, -5.0, 19.2), 4.6, 5.8)
        L.transformed(g, AT(x, 0, 0), pillar)
        ash(g, x + 5 * s, 3.4, 40.84, 3.4, 5.6, .4, .1)
        ash(g, x - s * 5.2, -5.4, 40.84, 3, 2.4, .3, .4)
    # 들보: 납작한 쐐기돌 아치. +x(로블록스 -x) 쪽은 부러진 끝까지, 반대쪽은 두 장만 남았다
    fan = lambda x, z: x * (z - 6) / 35.3

    def wedge(x0, x1, m, o=0.0, top=46.7, z0=41.35):
        prism(g, m, [(x0, z0), (x1, z0), (fan(x1, top), top), (fan(x0, top), top)], -4.2 - o, 4.2 + o, .16)
    xs = [21.4, 18.9, 16.3, 13.7, 11.1, 8.5]
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        wedge(b + .04, a - .04, STONE[i], .14 * (i % 2))
        for e in (-1, 1):                                                                                   # 이음매를 문 청동 꺾쇠
            if i:
                q = fan(a, 44)
                bx(g, "Bronze", q, e * 4.3, 43.7, 1.5, .34, .4, .05)
                for u in (-.62, .62):
                    bx(g, "Bronze", q + u, e * 4.3, 43.45, .36, .4, .9, .05)
    M = AT(7.0, 0, 44.0) @ RY(-.05)
    block(g, "SlateLight", M, 3.4, 8.2, 5.3, (1.3, 0), 3, .16, .06, (((-1.2, -3.6, -2.2), (-1, -1, -1.1)), ((-1.3, 3.0, 2.2), (-1, .7, 1))), .7)
    block(g, "Slate", rb(-2.6, 44.5, .2, 0, 0, -5), 5.4, 7.2, 3.9, (1.2, .8), 11, .16, .1, (((-1.8, -2.8, 1.6), (-1, -1, .9)), ((1.8, 3.2, -1.5), (.8, 1, -1))), .7)
    for y, z in ((-2.4, 45.6), (0, 43.4), (2.5, 45.4)):                                                       # 들보 속 쇠막대가 부러진 끝을 꿰고 나와 휘었다
        C.tube(g, "Rust", I4, C.curve([(9, y, z), (1, y, z), (-.8, y + .1, z - .1), (-1.9, y + .3, z - .7), (-2.5, y + .4, z - 1.7)], 4), .17, .12, 8)
    for i, (a, b) in enumerate(((-15.7, -18.2), (-18.24, -21.4))):
        wedge(b + .04, a - .04, STONE[i + 2], .14 * (i % 2))
    block(g, "SlateLight", AT(-14.9, 0, 43.6) @ RY(.06), 2.0, 8.0, 4.5, (0, 1.2), 7, .16, .06, (((.8, -3.6, 1.6), (1, -.8, 1)),), .7)
    for y, z in ((-2.4, 44.8), (2.2, 43)):
        C.tube(g, "Rust", I4, C.curve([(-17, y, z), (-13.4, y, z), (-12.6, y - .2, z - .3), (-12.0, y - .2, z - 1.2)], 4), .17, .12, 8)
    for x0, x1, e in ((9.8, 24.2, (0, 1)), (-24.2, -16.2, (1, 0))):                                             # 갓돌
        n = max(2, round((x1 - x0) / 3.6))
        for i in range(n):
            a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            mould(g, STONE[i + 1], a + .03, b - .03, 0, 46.66, 8.6, [(0, 0), (.1, .06), (.1, .2), (.4, .44), (.44, .5), (.44, .8), (.3, .92)], (int(i == 0 and e[0]), int(i == n - 1 and e[1])),
                  (((-1, -1, .9, .9), (-1, 1, .9, .7)) if i == 0 and not e[0] else ((1, -1, .9, .8), (1, 1, .9, 1.0)) if i == n - 1 and not e[1] else ((1, (-1) ** i, .9, .25),)))
    ash(g, 16, .5, 47.5, 12, 6.6, .5, .02)
    ash(g, -20.6, .2, 47.5, 5.6, 6, .42, .05)
    for e in (-1, 1):
        blaze(g, "Gold", (C.front(17.6, -4.34, 42.5) if e < 0 else RZ(PI) @ C.front(-17.6, -4.34, 42.5)), 1.5, .2)
    # 깃발: 왼쪽 기둥 안쪽 면
    for u in (-2.2, 2.2):
        C.tube(g, "Bronze", I4, C.curve([(17.5 + u, 5.6, 37.6), (17.5 + u, 6.8, 37.7), (17.5 + u, 7.5, 38.2)], 5), .16, .13, 8)
    hang(g, 17.5, 7.6, 38.3, 5.0, 17.0, s=1)


def mouth_fallen(g):
    """어귀 문에서 떨어진 들보 토막(원점 = 땅, 기운 채): 쐐기돌 두 장이 쇠막대에 꿰인 채 누웠다. 길이 15"""
    M = rb(0, 1.9, 0, 0, 0, 7)
    block(g, "Slate", M @ AT(-3.6, 0, 0), 7.4, 7.9, 5.1, (1.5, .3), 21, .18, .07, (((-3.0, -3.4, 1.9), (-.9, -1, .8)), ((2.6, 3.6, 2.2), (.6, 1, 1))), .8)
    block(g, "SlateLight", M @ AT(4.0, .1, .05) @ RX(.03), 7.2, 7.8, 5.0, (.3, 1.3), 22, .18, .07, (((3.0, 3.3, 1.8), (1, .8, .8)), ((-2.6, -3.6, 2.3), (-.4, -1, 1.2))), .8)
    for x, z in ((-3.6, 0), (4.0, 0)):
        for e in (-1, 1):
            C.frame(g, "Slate" if x > 0 else "SlateLight", M @ (C.front(x * .92, -3.93, -.2) if e < 0 else RZ(PI) @ C.front(-x * .92, -3.9, -.2)), 4.6, 2.7, .24, .14)
    blaze(g, "Bronze", M @ C.front(3.7, -3.95, -1.2), 1.1, .18)
    blaze(g, "Bronze", M @ RZ(PI) @ C.front(3.3, -3.95, -1.2), 1.1, .18)
    for y, z in ((-2, .8), (1.8, -.4)):
        C.tube(g, "Rust", M, C.curve([(6.8, y, z), (8.6, y, z), (9.3, y + .2, z + .3), (9.7, y + .5, z + 1.1)], 4), .17, .12, 8)
    block(g, "SlateLight", rb(-9.4, .9, 2.6, 8, 30, 0), 4.4, 5.4, 3.4, (.7, .9), 23, .16, .1, (((1.4, -2, 1.2), (1, -.8, 1)),), .7)
    t = tree_of(g, "Slate", "SlateLight")
    for x, y, r, q in ((-3.4, .6, 2.6, .8), (3.8, -.6, 2.4, 1.0)):
        scab(g, "Sand", t, (x, y, 9), (0, 0, -1), r, .22, int(x * 5), q)


# ---------------------------------------------------------------- 채석장: 거인의 연장
def giant_hammer(g):
    """거인이 두고 간 망치(원점 = 머리 밑 가운데, 자루는 -x 로 올라가 바위 턱에 기댄다): 두드려 벌어지고 갈라진 쇠머리 · 귀 하나가 뜯겼다 · 쇠테 둘 · 쐐기 박은 눈 · 자루를 문 쇠 귀 · 가죽 감은 손잡이. 길이 62"""
    M = rb(0, 6.2, 0, 0, 8, 42)                                                       # 머리 가운데. 자루 = -x, 때리는 쪽 = ±y
    H = M @ RX(-PI / 2)                                                                # 몸 축 z = 때리는 쪽
    side = [(6.9, 15.0, 13.0, 2.6), (7.6, 14.0, 12.0, 2.5), (9.4, 13.8, 11.9, 2.6), (10.8, 14.6, 12.6, 2.8), (11.3, 16.6, 14.5, 3.0), (11.7, 17.9, 15.8, 3.5), (12.7, 18.1, 16.0, 3.8), (13.6, 17.3, 15.2, 3.9), (14.1, 15.2, 13.2, 3.6), (14.35, 9, 8, 2.4), (14.4, .4, .4, .1)]
    secs = [(-z, *r) for z, *r in side[::-1]] + side
    tears = [(a, .05 + .02 * (i % 3), .4 + .3 * (i % 3)) for i, a in enumerate((.3, .95, 1.75, 2.5, 3.3, 4.1, 4.75, 5.65))]
    off = plane((5.6, 4.7, 11.8), (1, .8, .62), 3, .35)                                 # 뜯긴 귀
    nick = plane((-7.4, -5.6, -12.8), (-1, -.9, -.5), 8, .3)
    dm = dents(1.9, .15, 2, .05)

    def post(p):
        z = abs(p.z)
        if z > 11.1:                                                                    # 벌어진 전: 들쭉날쭉 말리고 방사로 갈라졌다
            a = math.atan2(p.y, p.x) % (2 * PI)
            q = V((p.x, p.y, 0))
            k = 1 + .018 * noise.noise(V((math.cos(a) * 2.2, math.sin(a) * 2.2, p.z * .3)))
            for c, w, dp in tears:
                c = (c + (.4 if p.z < 0 else 0)) % (2 * PI)
                e = abs((a - c + PI) % (2 * PI) - PI)
                if e < w and q.length > 6:
                    k -= .1 * dp * (1 - e / w) ** .7 * min(1, (z - 11.1) / .8)
            p = V((p.x * k, p.y * k, p.z + (.12 * noise.noise(V((a * 2, 0, p.z))) if z < 13 else 0)))
        return nick(off(p))
    billet(g, "Iron", H, secs, 13, 4, .62, lambda p: dm(p) * (2 if abs(p.z) > 14.12 else .9 if abs(p.z) > 10.5 else 1.1), post)
    tr = tree_of(g, "Iron")
    for z in (-6.9, 5.3):                                                              # 쇠테
        collar(g, "Bronze", H @ AT(0, 0, z), 15.05, 13.05, 2.5, [(-.3, 0), (.52, 0), (.62, .12), (.62, .34), (.42, .46), (.42, 1.14), (.62, 1.26), (.62, 1.48), (.52, 1.6), (-.3, 1.6)], 3, 2)
        for e in (-1, 1):
            for u in (-4.2, -1.4, 1.4, 4.2):
                U.rivet(g, H @ V((u, e * 6.92, z + .8)), H.to_3x3() @ V((0, e, 0)), .42, "Gold")
            for u in (-3.2, 0, 3.2):
                if e > 0 or abs(u) > 1:
                    U.rivet(g, H @ V((e * 7.92, u, z + .8)), H.to_3x3() @ V((e, 0, 0)), .42, "Gold")
    for e in (-1, 1):                                                                  # 볼의 불꽃 새김: 청동을 박아 넣었다
        F = M @ (AT(0, 0, 6.4) if e > 0 else RX(PI) @ AT(0, 0, 6.4)) @ RZ(PI / 2)
        W.torus(g, "Bronze", F, 3.7, .2, 40, 8)
        W.torus(g, "Bronze", F, 3.1, .09, 40, 6)
        blaze(g, "Bronze", F @ AT(0, -2.5, 0), 2.45, .42)
    # 자루
    A = straight(M @ V((9.3, 0, 0)), M @ V((-54.2, 0, 0)), .5)
    ln = 63.5
    rad = lambda s: 2.62 - .55 * max(0, s - 9) / 54 + .1 * math.sin(s * .5)
    pts = [A(s)[0] for s in (0, 9, 18, 27, 36, 45, 54, ln)]
    limb(g, "Wood", pts, [rad(s) for s in (0, 9, 18, 27, 36, 45, 54, ln)], 26, .022, 1.3, 5, .06, cut="WoodLight")
    for a, w, r in ((0, 3.6, .34), (PI / 2, 3.0, .3)):                                  # 눈에 박은 쇠 쐐기
        K.loft(g, "Iron", [[M @ RX(a) @ V((x, y * q, z * q)) for y, z in ((-w / 2, -r / 2), (w / 2, -r / 2), (w / 2, r / 2), (-w / 2, r / 2))] for x, q in ((8.6, .9), (9.75, 1), (9.85, .9))])
    for x, w0, sgn in ((-8.2, 2.62, -1), (7.55, 2.62, 1)):                              # 눈 둘레 쇠 목
        U.rev(g, "Iron", M @ V((x + .9 if sgn < 0 else x - .4, 0, 0)), M.to_3x3() @ V((sgn, 0, 0)), [(3.9, 0), (3.95, .5), (3.6, .75), (3.6, 1.1), (3.2, 1.35), (2.5, 1.4)], 32)
    for a in (0, PI / 2, PI, 1.5 * PI):                                                 # 머리에서 자루로 내려온 쇠 귀 넷
        F = M @ RX(a)
        t = tree_of(g, "Wood")
        rows = []
        for x, w in ((-8.0, 1.0), (-9.6, .95), (-13, .85), (-17.4, .8), (-18.6, .95), (-19.3, .6), (-19.8, .08)):
            q = rad(9.3 - x)
            rows.append([F @ V((x, y * w, q + z)) for y, z in ((-1, -.3), (1, -.3), (1, .16), (.8, .3), (-.8, .3), (-1, .16))])
        K.loft(g, "Iron", rows)
        for x in (-10.4, -13.4, -16.2, -18.5):
            q = rad(9.3 - x)
            U.rivet(g, F @ V((x, 0, q + .26)), F.to_3x3() @ V((0, 0, 1)), .3, "Bronze")
    for s, w in ((22.4, .9), (25.6, .7), (51.6, 1.0)):                                    # 자루를 조인 쇠고리
        p, d, *_ = A(s)
        U.hoop(g, "OldIron", p, d, rad(s) - .1, rad(s) + .3, w, 32, .09)
    wrap(g, "Leather", A, 33.2, 50.2, rad, 1.42, 1.75, .3, 22)                            # 손에 감았던 가죽
    for s in (32.4, 50.9):
        p, d, *_ = A(s)
        lash(g, p, d, rad(s) + .16, 4, .17, "Straw")
    p, d, u, v = A(50)                                                                  # 풀려 늘어진 가죽 끝
    side_ = V((d.y, -d.x, 0)).normalized()
    W.sheet(g, "Leather", lambda a, b: p + side_ * (2.6 + .5 * math.sin(b * 5)) + d * ((a - .5) * 1.3 + .5 * b) + V((0, 0, 1.6 - 7.4 * b + .2 * math.sin(a * 3))), 4, 16, .16)
    p, d, *_ = A(ln)                                                                    # 자루 끝 쇠 갓과 고리
    U.rev(g, "OldIron", p - d * 2.2, d, [(rad(61), 0), (rad(61) + .32, .1), (rad(61) + .32, .5), (rad(61) + .16, .62), (rad(61) + .16, 1.7), (rad(61) + .36, 1.9), (rad(61) + .3, 2.5), (1.5, 2.9), (.6, 3.0)], 32)
    W.torus(g, "OldIron", AT(*(p + d * 1.9)) @ d.to_track_quat("Y", "Z").to_matrix().to_4x4() @ RY(.5) @ RX(PI / 2) @ RX(PI / 2), 1.25, .26, 24, 8)
    tw = tree_of(g, "Wood")                                                              # 결을 따라 벌어진 금
    for s, a, q in ((13, .8, 8), (24, 2.2, 7), (27, 4.4, 5), (18, 5.4, 9), (53, 1.6, 5), (54, 3.9, 6)):
        p, d, u, v = A(s)
        o = u * math.cos(a) + v * math.sin(a)
        c = crackle(tw, p + o * 6, -o, d, q, int(s), .16)
        if c:
            crack(g, c, .16, "WoodDark")
    N = H.to_3x3()
    for i, (o, at, r, q) in enumerate((((0, 1, 0), (-5, 0, -9.6), 2.0, .8), ((0, 1, 0), (4.6, 0, 9.8), 2.3, .6), ((1, 0, 0), (0, 2.6, -1), 2.6, .7), ((1, 0, 0), (0, -3.6, 9.4), 1.7, 1), ((0, -1, 0), (4.4, 0, -9.4), 2.2, .8), ((0, -1, 0), (-4.6, 0, 9), 1.9, .9),
                                       ((-1, 0, 0), (0, 4.6, 9.6), 1.6, 1.1), ((-1, 0, 0), (0, -4.8, -9.3), 1.5, .8), ((0, 0, 1), (2.6, 3.0, 0), 2.6, .8), ((0, 0, 1), (-4.6, -2.6, 0), 1.9, .7), ((0, 0, -1), (3.0, -2.0, 0), 2.4, .9), ((0, 0, -1), (-3.6, 3.4, 0), 1.8, .8), ((0, 1, 0), (5.6, 0, 0), 1.3, 1.6))):
        o, at = V(o), V(at)                                                             # 녹 껍질
        for k in range(5):
            e = i * 1.7 + k * 2.4
            b = o.orthogonal().normalized()
            at2 = at + (b * math.cos(e) + o.cross(b) * math.sin(e)) * r * (0, .62, .7, .95, 1.15)[k]
            scab(g, "Rust", tr, H @ (at2 + o * 20), -(N @ o), r * (.72, .42, .34, .2, .13)[k], .04 + .012 * k, i * 5 + k, q, 22)
    for i, (o, at, a, ln2) in enumerate((((0, 0, 1), (1, 1, 0), (1, .4, 0), 5), ((0, 0, 1), (-1, -1.5, 0), (-.7, -1, 0), 4.5), ((0, 0, -1), (0, 0, 0), (.4, 1, 0), 5), ((0, 1, 0), (-3.5, 0, 12.4), (.1, 0, -1), 4.2), ((0, -1, 0), (2.5, 0, 12.2), (-.2, 0, -1), 4.6), ((1, 0, 0), (0, 1.5, -12), (0, .1, 1), 4))):
        o, at = V(o), V(at)
        c = crackle(tr, H @ (at + o * 20), -(N @ o), N @ V(a), ln2, i + 40, .7)
        if c:
            crack(g, c, .12)


def chisel(n, M, seed):
    def one(g):
        dm, q = dents(1.0, .1, seed, .07), random.Random(seed)
        bite = [(q.uniform(-2, 2), q.uniform(.25, .5), q.uniform(.12, .5)) for _ in range(5)]
        rip = plane((1.9, 1.5, n * .985), (1, .9, .7), seed, .25)
        cuts = [(q.uniform(0, 6.28), .12) for _ in range(6)]

        def post(p):
            if p.z < n * .06:                                                         # 날의 이
                for x, w, d in bite:
                    if abs(p.x - x) < w:
                        p = V((p.x, p.y, p.z + d * (1 - abs(p.x - x) / w)))
            if p.z > n * .935:
                a = math.atan2(p.y, p.x)
                k = 1 + .06 * noise.noise(V((math.cos(a) * 2, math.sin(a) * 2, seed)))
                for c, w in cuts:
                    e = abs((a - c + PI) % (2 * PI) - PI)
                    if e < w * 1.6 and math.hypot(p.x, p.y) > 1.9:
                        k -= .17 * (1 - e / w / 1.6)
                p = rip(V((p.x * k, p.y * k, p.z)))
            return p
        r = [(0, .4, .05, .01), (0, 4.4, .16, .05), (n * .05, 4.75, .85, .2), (n * .14, 4.6, 1.75, .4), (n * .21, 4.3, 2.5, .6), (n * .27, 3.9, 3.3, .9), (n * .32, 3.7, 3.6, 1.0), (n * .8, 3.6, 3.5, 1.0), (n * .9, 3.8, 3.7, 1.05), (n * .935, 4.3, 4.2, 1.2),
             (n * .952, 5.3, 5.2, 1.5), (n * .972, 5.6, 5.5, 1.6), (n * .988, 5.0, 4.9, 1.5), (n * .998, 3.6, 3.5, 1.1), (n, .3, .3, .05)]
        billet(g, "Iron", M, r, 7, 2, .55, lambda p: dm(p) * min(1, .2 + p.z / n * 6), post)
        t = tree_of(g, "Iron")
        N = M.to_3x3()
        for z, w in ((n * .8, 1.3), (n * .335, .7)):
            collar(g, "Bronze", M @ AT(0, 0, z), 3.7, 3.6, 1.0, [(-.15, 0), (.4, 0), (.48, .1), (.48, .26), (.32, .34), (.32, w - .34), (.48, w - .26), (.48, w - .1), (.4, w), (-.15, w)], 1, 2)
            if w > 1:
                for k in range(4):
                    U.rivet(g, M @ RZ(PI / 2 * k) @ V((2.15, 0, z + w / 2)), N @ RZ(PI / 2 * k).to_3x3() @ V((1, 0, 0)), .26, "Gold")
        A = lambda s: (M @ V((0, 0, s)), N @ V((0, 0, 1)), N @ V((1, 0, 0)), N @ V((0, 1, 0)))
        wrap(g, "Leather", A, n * .5, n * .68, lambda s: 1.98, 1.1, 1.35, .24, 20)
        for z in (n * .485, n * .695):
            lash(g, M @ V((0, 0, z)), N @ V((0, 0, 1)), 2.02, 4, .13, "Straw")
        for k in (0, 1):                                                              # 날등의 불꽃 새김
            blaze(g, "Bronze", M @ RZ(PI * k) @ AT(0, -1.72, n * .385) @ RX(PI / 2), .95, .2)
        for i in range(9):
            a = i * 2.4 + seed
            o = V((math.cos(a), math.sin(a), 0))
            scab(g, "Rust", t, M @ (o * 9 + V((0, 0, n * (.1 + .09 * i)))), -(N @ o), .85 + .25 * (i % 3), .05, i + seed, 1.3, 18)
            scab(g, "Rust", t, M @ (o * 9 + V((0, 0, n * (.1 + .09 * i) + 1.3))), -(N @ o), .3 + .1 * (i % 3), .06, i + seed + 30, 1.4, 12)
        for i in range(3):
            a = i * 2.1 + seed
            o = V((math.cos(a), math.sin(a), 0))
            c = crackle(t, M @ (o * 9 + V((0, 0, n * .95))), -(N @ o), N @ V((0, 0, -1)), n * .1, i + seed, .5)
            if c:
                crack(g, c, .1)
    one.__doc__ = "거인의 정(길이 %d, 원점 = 날 끝, 기울여 구움): 이 빠진 날 · 여덟모 몸 · 가죽 감은 손자리 · 맞아 벌어진 머리" % n
    return one


# ---------------------------------------------------------------- 채석장: 기중기 · 돌 수레 · 갱도
def splinters(g, p, d, w, seed, n=9, ln=2.2, m="WoodLight"):
    """부러진 각재의 끝: 결대로 찢긴 가시들. p = 단면 가운데, d = 뻗는 쪽"""
    q, d = random.Random(seed), V(d).normalized()
    u = d.orthogonal().normalized()
    v = d.cross(u)
    for i in range(n):
        a, r = i * 2.4 + seed, w * .5 * math.sqrt((i + .4) / n)
        o = V(p) + u * r * math.cos(a) + v * r * math.sin(a)
        K.chunk(g, m if i % 3 else "Wood", o - d * .5, o + d * ln * q.uniform(.35, 1) + u * q.uniform(-.2, .2) + v * q.uniform(-.2, .2), w * q.uniform(.12, .2), .03, 5, i)


def beam(g, a, b, w, t, seed, cuffs=(), m="Wood", up=(0, 0, 1), grain=5):
    """굵은 각재 a→b 와 쇠띠(cuffs = a 에서 잰 자리들)"""
    plank(g, m, a, b, w, t, seed, up, grain)
    for s in cuffs:
        cuff(g, a, b, s, w, t, .7, "Iron", up)


def rough_block(g, m, M, w, d, h, seed, cuts=()):
    """캐낸 돌: 귀가 떨어지고 정 자국이 줄지은 덩이(M = 가운데). 두 면에 정 자국 줄, 가장자리엔 다듬은 띠"""
    block(g, m, M, w, d, h, (.25, .25), seed, .22, .1, cuts, .9)
    q = random.Random(seed)
    t = tree_of(g, m)
    for F, a, b, n in ((RX(PI / 2), w, h, d), (RZ(PI) @ RX(PI / 2), w, h, d), (RZ(PI / 2) @ RX(PI / 2), d, h, w), (RZ(-PI / 2) @ RX(PI / 2), d, h, w)):
        N = M @ F
        o = N.to_3x3() @ V((0, 0, 1))
        k = max(4, round(a / .8))
        for i in range(k * 2):                                                                    # 비스듬한 정 자국 두 줄
            x, y = -a / 2 + a * (i % k + .5) / k + q.uniform(-.1, .1), (-.24 if i < k else .22) * b + q.uniform(-.04, .04) * b
            l = b * q.uniform(.12, .19)
            P = []
            for e in (-1, -.4, .3, 1):
                hit = t.ray_cast(N @ V((x + .28 * e * l, y + e * l, n)), -o)
                if hit[0] is None:
                    break
                P.append(hit[0] + o * .005)
            if len(P) == 4:
                U.bent(g, "Slate" if m == "SlateLight" else "BasaltLight", P, [.02, .07, .07, .02], o)


def crane(g):
    """부러진 큰 채석 기중기(원점 = 바닥, 팔 = +x): 겹친 밑틀과 쇠띠 · 벌린 두 다리와 버팀 · 발로 밟아 돌리던 쳇바퀴(디딤널이 군데군데 빠졌다) · 도르래 머리 · 찢겨 꺾인 팔 · 줄에 매달린 돌 · 쇠고리 단 누름돌"""
    for z, x0, x1, i in ((-1.25, -13, 13, 0), (1.25, -12.6, 13.2, 1), (12.75, -13.1, 12.8, 2), (15.25, -12.7, 13.1, 3)):                 # 밑틀: 각재 두 겹씩
        beam(g, B(x0, 1.2, z), B(x1, 1.2, z), 2.4, 2.4, i, grain=8)
    for x in (-9.2, 9.8):
        for z in (0, 14):
            M = B(x, 1.2, z)
            collar(g, "Iron", AT(*M) @ RZ(0) @ PX @ AT(0, 0, -.4), 4.98, 2.46, .12, hoopi(.8, .12, .05))
            for e in (-1.7, -.6, .6, 1.7):
                U.bolt(g, M + V((0, e, 1.34)), (0, 0, 1), .22, .2)
    for i, x in enumerate((-11.2, -8.8, 9.8, 12.2)):                                                                                         # 가로대: 밑틀 위에 턱을 따 앉혔다
        beam(g, B(x, 1.45, -3.6), B(x, 1.45, 17.8), 2.3, 2.2, i + 5, (3.6, 17.8), grain=5)
    legs = {}
    for e, z0, z1 in ((-1, .3, 5.7), (1, 13.7, 8.3)):
        a, b = B(.16, 1.6, z0), B(-8.16, 40, z1)
        legs[e] = a, b
        beam(g, a, b, 2.6, 3.0, 11 + e, (2.4, 14.2, 24, 34.6), up=(1, 0, 0), grain=9)
        c, d = B(13.6, 1.6, z0 + 1), B(-.6, 28, z1 - 2.6 if e < 0 else z1 + 2.6)
        beam(g, c, d, 2.1, 2.2, 14 + e, (2, 14, 27), up=(1, 0, 0), grain=7)
        for p, r in ((a, 1.9), (c, 1.6)):                                                                                             # 발목을 문 쇠 신
            tier(g, "Iron", p.x, p.y, 2.36, r * 1.9, r * 1.9, [(.3, 0), (.3, .24), (0, .3), (-.06, 1.3), (.06, 1.36), (.06, 1.6), (-.2, 1.66)])
            for q in range(4):
                U.bolt(g, p + (RZ(PI / 2 * q + PI / 4) @ V((r * 1.4, 0, 0))) + V((0, 0, 2.6 - p.z)), (0, 0, 1), .16, .16)
        f = lambda s: a.lerp(b, s)
        u, v = f(.225), c.lerp(d, .335)                                                                                         # 굴대를 받친 가로목
        o = (v - u).normalized() * 1.4
        beam(g, V((u.x, u.y, 9.4)) - o, V((v.x, v.y, 9.4)) + o, 1.5, 1.7, 17 + e, (1.6, (v - u).length + .9), grain=3)
        y = u.y + (v.y - u.y) * .75
        bx(g, "WoodLight", -6, y, 10.2, 3.2, 1.3, .6, .08)
        U.hoop(g, "Iron", (-6, y, 11), (0, 1, 0), .98, 1.3, 1.1, 24, .06)
    for (x, y), zz, ln in (((-2.4, 14), 7, 10.6), ((-6, 27), 7, 7.4), ((-7.7, 36.6), 7, 5.4)):                                                       # 다리 사이 가로대
        beam(g, B(x, y, zz - ln / 2), B(x, y, zz + ln / 2), 2.2, 2.2, int(y), (1.0, ln - 1.0), grain=3)
    # 쳇바퀴
    ax = V((-6, 7, 11))
    U.rev(g, "Iron", (-6, -1.6, 11), (0, 1, 0), [(.7, 0), (.92, .14), (.92, 17.0), (.7, 17.2)], 24)
    U.rev(g, "Wood", (-6, 2.4, 11), (0, 1, 0), [(1.4, 0), (1.55, .1), (1.55, 9.1), (1.4, 9.2)], 20)
    for i in range(13):                                                                                                      # 굴대에 감긴 줄
        W.torus(g, "Straw", AT(-6, 5.6 + .23 * i, 11) @ RX(PI / 2 + .04), 1.62, .13, 24, 6)
    for z in (3.6, 10.4):
        W_ = AT(-6, z, 11)
        for i in range(8):                                                                                                    # 테: 이어 붙인 여덟 토막
            a0, a1 = PI / 4 * i + .012, PI / 4 * (i + 1) - .012
            ring = [(8.35, -.46), (9.3, -.46), (9.36, -.4), (9.36, .4), (9.3, .46), (8.35, .46), (8.29, .4), (8.29, -.4)]
            K.loft(g, "WoodLight" if i % 3 == 1 else "Wood", [[W_ @ V((r * math.cos(a), h, r * math.sin(a))) for r, h in ring] for a in (a0 + (a1 - a0) * k / 5 for k in range(6))])
            for e in (-1, 1):                                                                                                   # 이음매 꺾쇠
                N = W_ @ RY(-PI / 4 * i) @ AT(8.83, e * .5, 0)
                L.transformed(g, N, lambda t: (bx(t, "Iron", 0, 0, -.62, .5, .14, 1.24, .03), U.rivet(t, (0, e * .06, .42), (0, e, 0), .12), U.rivet(t, (0, e * .06, -.42), (0, e, 0), .12)))
        U.hoop(g, "Iron", (-6, z, 11), (0, 1, 0), 9.3, 9.52, .62, 64, .05)
        for i in range(6):
            a = PI / 3 * i + .26
            d = V((math.cos(a), 0, math.sin(a)))
            beam(g, V((-6, z, 11)) + d * 1.3, V((-6, z, 11)) + d * 8.45, 1.1, .8, i + int(z), up=(0, 1, 0), grain=2)
            a += PI / 6
            e = V((math.cos(a), 0, math.sin(a)))
            beam(g, V((-6, z, 11)) + d * 4.7, V((-6, z, 11)) + (RY(-PI / 3) @ d) * 4.7, .7, .5, i + 30, up=(0, 1, 0), grain=1)
        U.rev(g, "Iron", (-6, z - .9, 11), (0, 1, 0), [(1.5, 0), (2.3, .08), (2.3, .3), (1.9, .4), (1.9, 1.4), (2.3, 1.5), (2.3, 1.72), (1.5, 1.8)], 28)
    for i in range(30):                                                                                                      # 디딤널: 줄이 지나는 자리와 몇 장은 비었다
        a = 2 * PI * i / 30
        if i in (4, 5, 6, 7, 13, 22, 23):
            continue
        d = V((math.cos(a), 0, math.sin(a)))
        t = .5 if i == 14 else 0
        plank(g, "WoodLight" if i % 4 == 1 else "Wood", ax + d * 8.12 + V((0, -3.05, 0)), ax + d * (8.12 - t * 1.6) + V((0, 3.05 - t * 2, 0)), 1.5, .26, i, d, 2)
    # 머리와 도르래
    H = rb(-8.4, 40, 7, 0, 0, 12)
    for y in (-3.1, 3.1):
        L.transformed(g, H, lambda t: (bx(t, "Wood", 0, y, -2.6, 5.0, 1.5, 5.4, .12), bx(t, "Iron", 0, y, -1.9, 5.16, 1.66, .5, .04), bx(t, "Iron", 0, y, 1.6, 5.16, 1.66, .5, .04)))
        for x in (-1.8, 1.8):
            for z in (-1.65, 1.85):
                U.bolt(g, H @ V((x, y * 1.27, z)), H.to_3x3() @ V((0, 1 if y > 0 else -1, 0)), .2, .18)
    P0 = B(-10.8, 39.4, 7)
    U.rev(g, "Iron", P0 - V((0, 3.9, 0)), (0, 1, 0), [(.4, 0), (.55, .1), (.55, 7.7), (.4, 7.8)], 18)
    U.rev(g, "WoodLight", P0 - V((0, .85, 0)), (0, 1, 0), [(.6, 0), (2.5, .02), (2.5, .22), (2.1, .5), (2.05, .85), (2.1, 1.2), (2.5, 1.48), (2.5, 1.68), (.6, 1.7)], 32)
    for e in (-1, 1):
        U.rev(g, "Iron", P0 + V((0, e * .84, 0)), (0, e, 0), [(1.1, -.05), (1.1, .1), (.8, .16), (.7, .6)], 20)
        beam(g, B(-8.6, 38.6, 7 + e * 1.7), B(-12.2, 39.9, 7 + e * 1.7), .9, 1.8, 40 + e, grain=1)
    # 팔: 성한 토막과 꺾여 늘어진 토막
    a, b = B(-7.4, 40.0, 7), B(-31.0, 48.6, 7)
    beam(g, a, b, 2.5, 2.7, 21, (4.6, 11, 17.6, 23.2), up=(0, 0, 1), grain=9)
    d = (b - a).normalized()
    splinters(g, b, d, 2.5, 3, 11, 3.4)
    c, e = B(-38.7, 30.8, 6.2), B(-31.1, 45.1, 7.2)
    beam(g, c, e, 2.3, 2.4, 22, (3, 9.6), up=(0, 1, 0), grain=7)
    splinters(g, e, e - c, 2.3, 5, 9, 3.6)
    for s in (-.7, .6):                                                                                                       # 끊어지지 않고 버틴 결 몇 가닥
        C.tube(g, "WoodLight", I4, C.curve([b - d * .6 + V((0, s, -.5)), b + d * 1.0 + V((0, s, -.2)), e + V((.3, s * .8, .9)), e + (c - e).normalized() * .8 + V((0, s * .7, 0))], 4), .22, .16, 6)
    C.tube(g, "Iron", I4, C.curve([b - d * 2 + V((0, 0, 1.45)), b + V((.2, 0, 1.4)), b + V((1.5, 0, .2)), e + V((1.3, 0, -.4)), e + (c - e).normalized() * 2 + V((1.1, 0, -.3))], 4), .16, .16, 8)
    # 매달린 돌
    S = rb(-29.6, 17, 7, 4, 18, -7)
    rough_block(g, "SlateLight", S, 9, 8, 8, 31, (((3.9, -3.4, 3.2), (1, -.8, .9)), ((-3.8, 3.4, -3.3), (-1, 1, -.8)), ((-4.0, -3.4, 3.4), (-.9, -.7, 1))))
    for k in range(2):
        h = (4.62, 4.12) if k == 0 else (4.12, 4.62)
        for s in (-1.5, 1.5) if k == 0 else (0,):
            loop = [(0, 0, 5.9), (h[0] * .55, 0, 4.75), (h[0] - .25, 0, 4.15), (h[0], 0, 3.7), (h[0], 0, -3.7), (h[0] - .3, 0, -4.1), (0, 0, -4.16), (-h[0] + .3, 0, -4.1), (-h[0], 0, -3.7), (-h[0], 0, 3.7), (-h[0] + .25, 0, 4.15), (-h[0] * .55, 0, 4.75), (0, 0, 5.9)]
            pts = [(x, s * (1 if abs(z) < 4.4 else (.45 if z < 5 and z > 0 else 0) if z > 0 else 1), z) for x, _, z in loop]
            C.tube(g, "Straw", S @ RZ(PI / 2 * k), C.curve(pts, 2), .2, .2, 8)
            C.tube(g, "Straw", S @ RZ(PI / 2 * k), C.curve([(x * 1.01, y + .36, z * 1.01) for x, y, z in pts], 2), .16, .16, 7)
    top = S @ V((0, 0, 5.8))
    hook = V((top.x, top.y, top.z + .3))
    U.bent(g, "OldIron", C.curve([hook + V(p) for p in ((0, 0, 2.2), (0, 0, 1.2), (.75, 0, .7), (.95, 0, -.1), (.4, 0, -.7), (-.35, 0, -.6), (-.7, 0, .05), (-.62, 0, .5))], 4), [.34] * 14 + [.36] * 8 + [.32, .28, .24, .2, .16, .12, .08][:7], (0, 1, 0))
    U.rev(g, "OldIron", hook + V((0, 0, 2.0)), (0, 0, 1), [(.3, 0), (.62, .16), (.66, .9), (.44, 1.2), (.2, 1.3)], 16)
    W.torus(g, "OldIron", AT(hook.x, hook.y, hook.z + 3.75) @ RX(PI / 2), .5, .16, 20, 8)
    lash(g, (hook.x, hook.y, hook.z + 5.0), (0, 0, 1), .22, 5, .09)
    C.tube(g, "Straw", I4, [(hook.x, hook.y, hook.z + 3.9), (hook.x + .1, hook.y, 36), B(-30.0, 48.0, 7)], .22, .22, 8)
    lash(g, b - d * 1.4, d, 1.5, 5, .2)
    # 당김줄과 누름돌
    C.tube(g, "Straw", I4, [(-7.4, 7, 12.0), P0 + V((-2.05, 0, 1.2)), P0 + V((-1.2, 0, 2.0)), P0 + V((.6, 0, 2.2)), a + V((0, 0, 1.7)), b + V((0, 0, 1.55))], .2, .2, 8)
    for x, z, h, sd in ((14, 1, 5, 51), (15, 12, 4, 52)):
        M = AT(*B(x, 2.4 + h / 2, z)) @ RZ(-math.radians(x))
        rough_block(g, "Slate", M, 7, 7, h, sd, (((3.2, -3.2, h / 2 - .4), (1, -1, .9)), ((-3.3, 3.0, h / 2 - .5), (-1, .8, 1))))
        L.transformed(g, M @ AT(0, 0, h / 2 + .75) @ SC(1.4), lambda t: U.wall_ring(t, (0, 0, .5), (0, 0, 1), "Heavy"))


def disc_wheel(g, M, r, t, seed=0, gone=0):
    """통널 바퀴(굴대 = y, 가운데 원점): 두꺼운 널 다섯 장을 가로 쐐기목으로 물리고 쇠테를 둘렀다"""
    n = 5
    for s in range(n):
        x0, x1 = -r + .1 + 2 * (r - .1) * s / n + .035, -r + .1 + 2 * (r - .1) * (s + 1) / n - .035
        f = lambda x: math.sqrt(max(0, (r - .1) ** 2 - x * x))
        xs = [x0 + (x1 - x0) * k / 6 for k in range(7)]
        pts = [(x, -f(x)) for x in xs if f(x) > .05] + [(x, f(x)) for x in xs[::-1] if f(x) > .05]
        o = .03 * ((s * 2 + seed) % 3)
        prism(g, "WoodLight" if (s + seed) % 3 == 1 else "Wood", pts, -t / 2 + .08 - o, t / 2 - .08 + o, .06, M)
    U.hoop(g, "Iron", M @ V((0, 0, 0)), M.to_3x3() @ V((0, 1, 0)), r - .14, r + .04, t, 48, .06)
    for i in range(12):
        a = PI / 6 * i + .1
        U.rivet(g, M @ V((r * math.cos(a) * 1.005, 0, r * math.sin(a) * 1.005)), M.to_3x3() @ V((math.cos(a), 0, math.sin(a))), .14)
    for e in (-1, 1):
        for z in (-r * .5, r * .5):                                                                                 # 가로 쐐기목
            w = math.sqrt(r * r - z * z) - .5
            L.transformed(g, M, lambda q: board(q, "Wood", AT(0, e * (t / 2 + .1), z) @ RX(PI / 2), 2 * w, .8, .34, int(z * 3) + seed, 1))
            for x in (-w * .75, -w * .25, w * .25, w * .75):
                U.rivet(g, M @ V((x, e * (t / 2 + .27), z)), M.to_3x3() @ V((0, e, 0)), .11)
        U.rev(g, "Iron", M @ V((0, e * (t / 2 - .02), 0)), M.to_3x3() @ V((0, e, 0)), [(1.35, 0), (1.35, .16), (1.0, .24), (.95, .7), (.7, .82), (.45, .84)] + ([(.4, .5)] if gone else [(.42, 1.1), (.3, 1.2)]), 24)
        for i in range(6):
            a = PI / 3 * i
            U.rivet(g, M @ V((1.17 * math.cos(a), e * (t / 2 + .14), 1.17 * math.sin(a))), M.to_3x3() @ V((0, e, 0)), .1)


def stone_cart(g):
    """바퀴 빠진 돌 수레(길이 = x, 끌채 = -x): 두꺼운 널 판과 들보 · 쇠 굴대 · 통널 바퀴 셋과 빠져 누운 하나 · 밧줄로 동인 캐낸 돌. 폭 40 높이 14"""
    T_ = rb(0, 5.2, 0, 11, 0, -4)
    N = T_.to_3x3()
    p = lambda x, y, z: T_ @ B(x, y, z)
    up = N @ V((0, 0, 1))
    for i in range(12):                                                                                            # 판: 가로 널 열둘
        x = -11 + 2 * i
        plank(g, "WoodLight" if i % 4 == 2 else "Wood", p(x, .12, -5.5 - .12 * (i % 3)), p(x, .12, 5.5 + .1 * ((i + 1) % 3)), 1.92, .85, i, up, 3)
        for z in (-4.6, 4.6):
            U.rivet(g, p(x - .4, .54, z), up, .15)
            U.rivet(g, p(x + .5, .54, z + .3), up, .15)
    for z in (-4.6, 4.6):                                                                                         # 들보와 난간턱
        beam(g, p(-14, -1.2, z), p(14, -1.2, z), 1.5, 1.7, int(z) + 9, (.8, 9.2, 18.8, 27.2), up=up, grain=6)
        beam(g, p(-11.6, 1.0, z * 1.14), p(11.8, 1.0, z * 1.14), .9, .9, int(z) + 20, (2, 12, 21), up=up, grain=4)
    for x in (-8, 8):
        U.rev(g, "Iron", p(x, -2.4, -7.4), N @ V((0, 1, 0)), [(.45, 0), (.62, .1), (.62, 14.7), (.45, 14.8)], 18)
        beam(g, p(x, -2.35, -5.4), p(x, -2.35, 5.4), 2.0, 1.5, int(x) + 30, (.6, 10.2), up=up, grain=2)
    a, b = p(11.4, -1.7, 0), p(24.6, -5.0, 0)                                                                         # 끌채: 끝에 멍에 고리
    beam(g, a, b, 1.3, 1.3, 33, (1, 7, 12.6), up=up, grain=4)
    plank(g, "Wood", p(12, -1.4, -4.4), p(17.5, -3.1, -.4), .8, .7, 34, up, 2)
    plank(g, "Wood", p(12, -1.4, 4.4), p(17.5, -3.1, .4), .8, .7, 35, up, 2)
    W.torus(g, "Iron", AT(*(b + (b - a).normalized() * .6)) @ RX(PI / 2), .62, .16, 20, 8)
    S = T_ @ rb(-2, 4.62, 1.4, 0, 7, 0)
    rough_block(g, "SlateLight", S, 13, 8, 8, 41, (((5.9, -3.5, 3.3), (1, -.8, 1)), ((-5.7, 3.4, 3.0), (-1, .8, .9)), ((-6.0, -3.6, -3.4), (-1, -.8, -.7))))
    for x, k in ((3, 0), (-4, 1)):                                                                                   # 동인 줄(두 가닥씩)과 매듭
        for o in (0, .42):
            C.tube(g, "Straw", S, C.curve([(x + o, -4.9, -4.4), (x + o, -4.2, -3.4), (x + o, -4.18, 3.6), (x + o, -3.7, 4.12), (x + o, 0, 4.2), (x + o, 3.7, 4.12), (x + o, 4.18, 3.6), (x + o, 4.2, -3.4), (x + o, 4.9, -4.4)], 3), .2, .2, 8)
        lash(g, S @ V((x + .2, -4.35, 1.5)), S.to_3x3() @ V((0, 0, 1)), .42, 4, .12)
        plank(g, "WoodLight", S @ V((x - .9, 1.2, 4.55)), S @ V((x + 1.6, 1.5, 4.5)), .5, .4, k, (0, 0, 1), 1)              # 줄을 조인 막대
    for x, sd in ((-6.2, 1), (3.6, 2)):                                                                              # 돌 밑 굄목
        plank(g, "Wood", p(x, .75, -3.6), p(x, .75, 5.8), 1.0, .5, sd, up, 1)
    for i, (x, z, y, rx) in enumerate(((-8, -7, 4, 0), (8, -7, 4.2, 0), (-8, 7.4, 3.4, 10))):
        disc_wheel(g, rb(x, y, z, rx, 0, 0) @ RY(.5 * i), 4.0, 1.4, i)
    disc_wheel(g, rb(13, .95, 15, 0, 20, 84) @ RZ(PI / 2) @ RY(.7), 4.0, 1.4, 5, 1)


def mine_gate(g):
    """갱도 입구 B(원점 = 바위 얼굴 바닥 가운데, 바깥 = -y, 열린 폭 12 높이 12): 모난 이맛돌과 옆돌 · 쇠띠 두른 갱목 두 틀 · 덧댄 널과 널지붕 · 쇠등 · 엇건 곡괭이 간판 · 침목과 쇠 레일. 폭 23 높이 34"""
    HEW = ("BasaltLight", "Slate", "Basalt", "BasaltLight")
    for i, (x, z, w, h, y0, m) in enumerate(((-6.9, 21.5, 8.0, 10.6, -5.0, 1), (.9, 21.4, 7.4, 10.8, -4.6, 0), (7.9, 21.6, 6.4, 10.4, -5.0, 3), (-4.6, 30.2, 8.2, 7.4, -3.0, 2), (3.6, 30.4, 8.2, 7.0, -2.8, 0), (-.6, 34.0, 7.4, 1.6, -2.2, 1))):      # 이마: 기둥 바위를 모나게 깎은 큰 돌
        d = 3 - y0
        block(g, HEW[m], AT(x, y0 + d / 2, z), w, d, h, (.3, .3), i + 60, .5, .22, (((w / 2 - .6, -d / 2 + .5, h / 2 - .7), (1, -1, .9)), ((-w / 2 + .7, -d / 2 + .4, -h / 2 + .8), (-1, -1, -.8))) if i % 2 else (((-w / 2 + .9, -d / 2 + .6, h / 2 - .8), (-1, -1, 1)),), .9)
    for s in (-1, 1):
        for i, (z, h, o) in enumerate(((-.9, 4.2, .2), (3.4, 3.7, 0), (7.2, 4.4, .25), (11.7, 4.9, .05))):                                           # 옆돌
            block(g, HEW[(i + (s > 0)) % 4], AT(s * (10.05 + o * .5), -1.4 - o * .5, z + h / 2), 3.1, 8.8, h, (.2, .2), i * 3 + s + 80, .3, .16, (((-s * 1.2 * (-1) ** i, -4.0, h / 2 - .5), (-s * (-1) ** i, -1, .8)),), .9)
    for y in (-8.4, -2.4):
        for s in (-1, 1):
            a, b = V((s * 7.36, y, -.3)), V((s * 7.04, y, 12.6))
            beam(g, a, b, 1.9, 1.9, int(s * 3 + y), (1.5, 6.6, 11.8), up=(0, 1, 0), grain=5)
            tier(g, "Slate", a.x, y, -.2, 2.7, 2.7, [(0, 0), (.05, .1), (0, .42), (-.1, .52)], ((s, -1, .5, .25),))
    for y, z in ((-8.6, 13.7), (-2.4, 13.5)):                                                                                      # 들보
        e = V((0, 0, .17))
        beam(g, V((9.8, y, z)) + e, V((-10.0, y, z)) - e, 2.3, 2.1, int(z), (1.7, 9.9, 18.1), grain=7)
    for s in (-1, 1):
        plank(g, "WoodLight", (s * 7.0, -8.6, 9.0), (s * 3.2, -8.6, 12.7), 1.3, 1.2, s + 4, (0, 1, 0), 3)                                       # 까치발
        for i in range(5):                                                                                                      # 옆널
            plank(g, "Wood" if (i + s) % 3 else "WoodLight", (s * 8.12, -8.3 - .15 * (i % 2), 1.2 + 2.2 * i), (s * 8.12, -1.6, 1.25 + 2.2 * i + .06 * s), .5, 2.05, i + s * 7, (0, 0, 1), 3)
            for y in (-8.2, -2.4):
                U.rivet(g, (s * 7.86, y + .1, 1.7 + 2.2 * i), (-s, 0, 0), .13)
    for i, x in enumerate((-8.2, -6.1, -4.0, -1.9, .2, 2.3, 4.4, 6.5, 8.4)):                                                              # 널지붕: 길이가 저마다
        c = .06 * (i % 3)
        plank(g, "WoodLight" if i % 3 == 1 else "Wood", (x, -11.0 - .5 * ((i * 2) % 3) * .6, 15.32 + c), (x + .05, .1, 14.94 + c), 2.02, .5, i + 90, (0, 0, 1), 3)
        for y in (-8.6, -2.4):
            U.rivet(g, (x + .3, y, 15.5 + c - (y + 8.6) * .03), (0, 0, 1), .13)
    beam(g, (-9.4, -10.4, 14.75), (9.6, -10.4, 14.95), .8, .7, 101, grain=3)
    # 등
    link_run(g, (0, -8.8, 12.7), (0, -8.8, 11.5), 0, .42, "Light", 2)
    mine_lamp(g, 0, -8.8, 9.2)
    # 간판
    S = AT(0, -10.9, 17.8) @ RY(math.radians(-3))
    for i in range(3):
        L.transformed(g, S, lambda t: board(t, "WoodLight" if i != 1 else "Wood", AT(.12 * (i - 1), 0, -.86 + .86 * i) @ RX(PI / 2), 8.0 - .3 * (i % 2), .83, .3, i + 3, 3))
    for x in (-3.3, 3.3):
        L.transformed(g, S, lambda t: (bx(t, "Iron", x, -.1, -1.3, .42, .3, 2.6, .04), *(U.rivet(t, (x, -.25, z), (0, -1, 0), .12) for z in (-.86, 0, .86))))
        plank(g, "Wood", (x, -10.55, 15.3), (x, -10.55, 18.9), .6, .4, int(x), (0, 1, 0), 1)
    for e in (-1, 1):                                                                                                          # 엇건 곡괭이
        F = S @ C.front(0, -.2, 0) @ RZ(e * .8)
        K.loft(g, "Wood", [[F @ V((x * k, y, z)) for x, z in ((-.13, .02), (.13, .02), (.13, .2), (-.13, .2))] for y, k in ((-1.75, .9), (-1.7, 1.1), (1.2, .9))])
        ribbon(g, "Iron", F @ AT(0, 1.1, .1), [(-1.25, -.42), (-.6, -.02), (0, .1), (.6, -.02), (1.25, -.42)], [.03, .15, .24, .15, .03], .24)
    # 레일
    for i, y in enumerate((-34, -30.2, -26.6, -22.8, -19, -15.4, -11.6, -7.8, -4)):
        c, r = (.2, -.3, 0)[i % 3], -math.radians((2, -1.6, .8)[i % 3])
        M = AT(-c, y, .28) @ RZ(r)
        L.transformed(g, M, lambda t: board(t, "Wood" if i % 4 else "WoodLight", I4, 8.5, 1.5, .56, i + 110, 4))
        for s in (-1, 1):                                                                                                      # 받침쇠와 큰못
            tier(g, "OldIron", s * 2.6, y, .53, 1.3, 1.0, [(0, 0), (0, .07), (-.05, .1)])
            for e in (-1, 1):
                bx(g, "Iron", s * 2.6 + e * .42, y + .2 * e, .58, .26, .2, .2, .03)
    for s in (-1, 1):
        for a, b in ((-35.4, -24.72), (-24.66, -13.52), (-13.46, -1.0)):                                                             # 이음매가 있는 돋은 레일
            sec = [(-.34, .6), (.34, .6), (.34, .68), (.1, .74), (.1, .82), (.22, .86), (.22, .95), (-.22, .95), (-.22, .86), (-.1, .82), (-.1, .74), (-.34, .68)]
            K.loft(g, "Iron", [[(s * 2.6 + x, y, z) for x, z in sec] for y in (a, b)])
        for y in (-24.69, -13.49):
            for e in (-1, 1):
                bx(g, "OldIron", s * 2.6 + e * .19, y, .68, .14, 1.7, .2, .03)


def mine_lamp(g, x, y, z):
    """갱도의 쇠등: 갓 · 여섯 살 · 빛나는 유리"""
    lathe(g, "Glow", x, y, z + .3, [(.3, 0), (.42, .15), (.42, 1.05), (.26, 1.25)], 16)
    lathe(g, "Iron", x, y, z, [(.3, 0), (.66, .08), (.7, .2), (.62, .32), (.4, .34)], 18)
    lathe(g, "Iron", x, y, z + 1.45, [(.72, 0), (.74, .08), (.5, .3), (.3, .5), (.2, .52), (.2, .72), (.08, .76)], 18)
    for i in range(6):
        a = PI / 3 * i
        C.tube(g, "Iron", I4, [(x + .58 * math.cos(a), y + .58 * math.sin(a), z + .2), (x + .6 * math.cos(a), y + .6 * math.sin(a), z + 1.55)], .05, .05, 6)
    W.torus(g, "Iron", AT(x, y, z + .9), .6, .045, 20, 6)
    W.torus(g, "Iron", AT(x, y, z + 2.32) @ RX(PI / 2), .18, .05, 14, 6)


# ---------------------------------------------------------------- 대장간 · 금고
def iron_bars(g):
    """대장간 옆 쇠막대 다발(원점 = 바닥, 길이 = y 13): 굄목 둘 위에 네모 쇠 · 둥근 쇠 · 납작 쇠를 세 켜로 쌓고 쇠띠와 밧줄로 묶었다. 폭 2.6 높이 3.1"""
    q = random.Random(5)
    for y in (-3.9, 3.7):
        plank(g, "Wood", (-1.55, y, .22), (1.5, y + .1, .22), .9, .44, int(y), (0, 0, 1), 2)
    rows = []
    for k, (z, n, x0) in enumerate(((.47, 6, -1.06), (.93, 5, -.86), (1.39, 5, -.9), (1.85, 4, -.62), (2.31, 3, -.42))):
        for i in range(n):
            y0, y1 = -6.0 - q.uniform(0, .7) + .22 * k, 6.0 + q.uniform(-.4, .7) + .2 * k
            x, dx = x0 + .43 * i, q.uniform(-.05, .05)
            kind = (k * 2 + i) % 4
            m = ("Iron", "Steel", "Iron", "Rust")[(k * 3 + i * 2 + (i > 2)) % 4]
            if kind == 1:                                                                                      # 둥근 쇠
                U.rev(g, m, (x, y0, z + .21), V((dx, y1 - y0, 0)), [(.15, 0), (.2, .05), (.2, y1 - y0 - .05), (.15, y1 - y0)], 16)
            else:
                w, h = ((.38, .38), 0, (.4, .3), (.38, .4))[kind]
                M = AT(x + dx / 2, (y0 + y1) / 2, z + .02 + h / 2) @ RZ(PI / 2 - dx / 12)
                billet(g, m, M @ PX, [(-(y1 - y0) / 2, w * .8, h * .8, .05), (-(y1 - y0) / 2 + .05, w, h, .05), ((y1 - y0) / 2 - .05, w, h, .05), ((y1 - y0) / 2, w * .8, h * .8, .05)], 1, 1, 1.4, lambda p: .02 * noise.noise(p * 1.3 + V((k, i, 0))))
    for y, o in ((-3.2, .0), (3.1, .08)):                                                                      # 쇠띠
        pts = [(-1.36, .42), (1.4, .42), (1.42, .98), (1.18, 1.86), (.78, 2.76), (-.56, 2.78), (-.98, 1.9), (-1.34, .98)]
        U.bent(g, "Iron", [(x, y + o, z + .02) for x, z in pts], .07, (0, 1, 0), True)
        U.bent(g, "Iron", [(x, y + o + .16, z + .02) for x, z in pts], .07, (0, 1, 0), True)
        bx(g, "Iron", .1, y + o + .08, 2.72, .5, .4, .2, .04)
    for i in range(4):                                                                                         # 가운데 밧줄
        U.bent(g, "Straw", [(x * 1.01, .2 + .16 * i, z) for x, z in ((-1.36, .42), (1.4, .42), (1.42, .98), (1.18, 1.86), (.78, 2.78), (-.56, 2.8), (-.98, 1.9), (-1.34, .98))], .085, (0, 1, 0), True)
    C.tube(g, "Straw", I4, C.curve([(.3, .4, 2.86), (.7, .1, 3.0), (1.2, -.1, 2.5), (1.55, -.2, 1.7), (1.5, -.3, .9)], 4), .08, .06, 6)
    bx(g, "Leather", -.96, -5.2, 1.0, .06, .5, .7, .02, ry=.2)                                                       # 값 적은 가죽 꼬리표


def bank_emblem(g):
    """금고 표(등 = y 0, 가운데 원점): 쇠시리 두른 마름모 청동판 · 불꽃 새긴 큰 자물쇠 · 엇건 열쇠 둘 · 귀마다 못. 폭·높이 4.9"""
    F = C.front(0, 0, 0)
    dia = lambda r: [(r, 0), (0, r), (-r, 0), (0, -r)]
    ring = lambda r, z: [F @ V((x, y, z)) for x, y in dia(r)]
    K.loft(g, "Bronze", [ring(r, z) for r, z in ((2.42, -.12), (2.42, .12), (2.34, .2), (2.2, .2), (2.12, .14), (2.06, .24), (1.98, .24), (1.9, .12), (1.8, .1))])
    K.loft(g, "Basalt", [ring(1.86, .02), ring(1.86, .13), ring(1.8, .15)])
    for i in range(4):
        a = PI / 2 * i
        W.turn(g, "Gold", F @ AT(2.06 * math.cos(a), 2.06 * math.sin(a), .1), [(.24, 0), (.26, .08), (.2, .18), (.12, .2), (.09, .28), (.02, .3)], 16)
        for k in (.25, .5, .75):
            p = V((2.15 * math.cos(a), 2.15 * math.sin(a), 0)).lerp(V((2.15 * math.cos(a + PI / 2), 2.15 * math.sin(a + PI / 2), 0)), k)
            U.rivet(g, F @ (p + V((0, 0, .2))), (0, -1, 0), .075, "Gold")
    for e in (-1, 1):                                                                                           # 엇건 열쇠
        N = F @ AT(0, -.12, .16) @ RZ(e * .86)
        C.tube(g, "Gold", N, [(0, -1.42, .06), (0, 1.05, .06)], .075, .075, 10)
        W.torus(g, "Gold", N @ AT(0, 1.3, .07), .25, .07, 20, 8)
        for y, w in ((-1.36, .42), (-1.12, .3), (-.92, .42)):
            K.loft(g, "Gold", [[N @ V((x, yy, z)) for x, yy in ((0, y - .07), (e * w, y - .07), (e * w, y + .07), (0, y + .07))] for z in (.0, .12)])
        for y in (.9, -.7):
            W.torus(g, "Gold", N @ AT(0, y, .06) @ RX(PI / 2), .09, .035, 12, 6)
    body = [(-.74, -.98), (.74, -.98), (.86, -.8), (.86, .2), (.74, .38), (-.74, .38), (-.86, .2), (-.86, -.8)]                   # 자물쇠
    f = lambda s, z: [F @ V((x * s, -.3 + (y + .3) * s, z)) for x, y in body]
    K.loft(g, "Iron", [f(1, .1), f(1, .46), f(.92, .54)])
    K.loft(g, "Bronze", [f(.8, .5), f(.8, .57), f(.76, .6)])
    U.bent(g, "Iron", [F @ V((.52 * math.cos(a), .42 + .62 * math.sin(a), .34)) for a in (PI * k / 14 for k in range(15))], .15, (0, -1, 0))
    for e in (-1, 1):
        W.turn(g, "Bronze", F @ AT(e * .52, .36, .34) @ RX(-PI / 2), [(.2, 0), (.22, .05), (.2, .14), (.15, .16)], 14)
        for y in (-.84, .22):
            U.rivet(g, F @ V((e * .7, y, .53)), (0, -1, 0), .07, "Gold")
    blaze(g, "Gold", F @ AT(0, -.36, .59), .3, .09)
    W.turn(g, "Gold", F @ AT(0, -.6, .57), [(.2, 0), (.2, .06), (.15, .08)], 18)
    W.turn(g, "Soot", F @ AT(0, -.57, .6), [(.085, 0), (.085, .06)], 12)
    K.loft(g, "Soot", [[F @ V((x, y, z)) for x, y in ((-.035, -.6), (.035, -.6), (.06, -.76), (-.06, -.76))] for z in (.58, .662)])


# ---------------------------------------------------------------- 분화구: 식은 화덕
def dais(g, boxes, low=-3.0):
    """겹친 돌단: 상자마다 둘레 다듬돌과 바닥 판석. 더 높은 단에 묻히는 돌은 뺀다. boxes = [(x0, x1, y0, y1, 위, 재질 둘)…]"""
    for i, (x0, x1, y0, y1, top, ms) in enumerate(boxes):
        over = [b for b in boxes if b[4] > top]
        bx(g, "Basalt", (x0 + x1) / 2, (y0 + y1) / 2, low, x1 - x0 - .8, y1 - y0 - .8, top - .3 - low, 0)
        for ax, at, a0, a1 in (("-y", y0 + .3, x0 + .05, x1 - .05), ("+y", y1 - .3, x0 + .05, x1 - .05), ("-x", x0 + .3, y0 + .05, y1 - .05), ("+x", x1 - .3, y0 + .05, y1 - .05)):
            o = at + (.4 if ax[0] == "+" else -.4)

            def ok(a, z, w, h):
                p = (a, o) if ax[1] == "y" else (o, a)
                return z + h > -.4 and not any(b[0] < p[0] < b[1] and b[2] < p[1] < b[3] and b[4] > z + h for b in boxes if b[:4] != (x0, x1, y0, y1))
            face(g, (ms[0], ms[1], ms[0], "BasaltLight"), ax, at, a0, a1, low, top - .5, 1.6, 3.4, .3, i * 3, ok, .1, 41)
        nx, ny = max(1, round((x1 - x0) / 4.6)), max(1, round((y1 - y0) / 4.6))
        for u in range(nx):
            for v in range(ny):
                k = u * 5 + v * 3 + i
                a0, a1, b0, b1 = x0 + (x1 - x0) * u / nx, x0 + (x1 - x0) * (u + 1) / nx, y0 + (y1 - y0) * v / ny, y0 + (y1 - y0) * (v + 1) / ny
                if any(b[0] <= a0 + .3 and a1 - .3 <= b[1] and b[2] <= b0 + .3 and b1 - .3 <= b[3] for b in over):
                    continue
                edge = u in (0, nx - 1) and v in (0, ny - 1)
                ch = (((-1 if u == 0 else 1), (-1 if v == 0 else 1), .56, .3 + .14 * (k % 4)),) if edge else (((-1) ** k, (-1) ** (k // 2), .56, .2),) if k % 5 == 0 else ()
                tier(g, ms[k % 2] if k % 7 else "BasaltLight", (a0 + a1) / 2, (b0 + b1) / 2, top - .56 - .03 * (k % 3), a1 - a0 - .1, b1 - b0 - .1, [(0, 0), (0, .44), (-.1, .56)], ch)


def bowl_at(r):
    """불그릇 겉의 높이(반지름 r 에서)"""
    pr = ((5.2, -5.6), (7.5, -4.6), (11, -2.6), (14.2, .4), (16.6, 3.6), (18.2, 7.2), (18.6, 8.4))
    for (a, za), (b, zb) in zip(pr, pr[1:]):
        if r <= b:
            return za + (zb - za) * (r - a) / (b - a)
    return pr[-1][1]


def hearth_cold(g):
    """이그너스의 식은 화덕(원점 = 단 가운데 바닥, 앞 = +y): 다듬돌 단 셋과 디딤 · 청동 띠 두른 받침 넷(하나는 부러졌다) · 한쪽으로 기울고 전이 터진 골 진 청동 불그릇(지름 40) · 식은 숯과 마지막 불씨 · 두 동강 난 제단 · 귀돌 넷. 높이 41"""
    A, S2, D_ = ("Slate", "BasaltLight"), ("SlateLight", "Slate"), ("BasaltLight", "Slate")
    raw_ = ((-24, -6, -22, 27, 2, A), (-6, 10, -24, 29, 2.3, D_), (10, 25, -21, 26, 1.8, A), (-19, 1, -18, 15, 4.4, S2), (1, 20, -19, 14, 4.1, A), (-14, 14, -14, 9, 6.6, D_))
    dais(g, [(-x1, -x0, z0, z1, y, m) for x0, x1, z0, z1, y, m in raw_])
    for j, (z, y) in enumerate(((29, 1), (17.4, 3.2), (10.8, 5.4))):                                                        # 디딤: 가운데가 닳았다
        for i in range(3):
            a, b = -9 + 14 * i / 3, -9 + 14 * (i + 1) / 3
            block(g, "SlateLight" if (i + j) % 2 else "Slate", AT((a + b) / 2, z - .2, y - 1.4), 14 / 3 - .06, 5.6, 2.8, (0, 0), i + j * 3 + 5, .16, .03, (((1.9 * (1 if i == 2 else -1), 2.6, 1.2), (1 if i == 2 else -1, 1, 1)),) if i != 1 else ())
    G_ = rb(0, 26, -2, 7, 0, -8)                                                                                             # 불그릇의 기운 자리
    # 받침 넷
    for x, z, h, t in ((-10, -10, 13, 1), (10, -10, 15, 0), (-10, 6, 12, 2), (10, 6, 5, 3)):
        P = AT(-x, z, 6)
        broken = h == 5
        tier(g, "Slate", -x, z, 6.4, 5.4, 5.4, [(.3, 0), (.36, .12), (.36, .8), (.1, 1.0), (.04, 1.3), (-.2, 1.42)], ((1, 1, .8, .5), (-1, -1, .8, .3)))
        f = crag(1.5, .06, t)
        cut = plane((0, 0, 4.4), (.35, .3, 1), 4, 1.1) if broken else None
        billet(g, ("Basalt", "BasaltLight", "Slate", "Basalt")[t], P, [(1.5, 1, 1, .2), (1.5, 4.7, 4.7, .5), (h - 1.0, 4.3, 4.3, .5), (h - .9, 4.2, 4.2, .5), (h - .9, 1, 1, .2)], 5, 1, .8, f, cut)
        zb = h * .5
        if not broken:
            collar(g, "Bronze", P @ AT(0, 0, zb), 4.55, 4.55, .5, hoopi(1.4, .3, .1))
            tier(g, "SlateLight", -x, z, 5.05 + h, 4.4, 4.4, C.cap(.45, .98), ((1, -1, .9, .4),))
            for k in range(4):
                Q = P @ RZ(PI / 2 * k)
                blaze(g, "Gold", Q @ C.front(0, -2.6, zb + .3), .42, .14)
                for u in (-1.6, 1.6):
                    U.rivet(g, Q @ V((u, -2.6, zb + .7)), Q.to_3x3() @ V((0, -1, 0)), .2, "Bronze")
                C.frame(g, "SlateLight", Q @ C.front(0, -2.2, zb + 1.6 + (h - zb - 2.8) / 2) @ RX(-.012), 2.9, h - zb - 3.6, .2, .12)
        d = V((x, -z + 2, 0)).normalized()                                                                                # 그릇을 받친 청동 발톱 다리(받침마다 셋)
        top = V((-x, z, 6 + h - .05))
        for k in ((-.38, 0, .38) if not broken else ()):
            a = math.atan2(z + 2, -x) + k
            c = G_ @ V((13.2 * math.cos(a), 13.2 * math.sin(a), bowl_at(13.2) + .1))
            s = top + V((math.cos(a + PI / 2), math.sin(a + PI / 2), 0)) * k * 3.4
            m = s.lerp(c, .5) + V((math.cos(a), math.sin(a), 0)) * 1.5
            C.tube(g, "Bronze", I4, C.curve([s, s + V((0, 0, .5)), m, c, c + V((math.cos(a), math.sin(a), 1.0)) * .9], 5), .5, .3, 12)
            U.rev(g, "Bronze", s - V((0, 0, .1)), (0, 0, 1), [(.8, 0), (.85, .12), (.6, .3), (.5, .5)], 16)
    block(g, "Basalt", rb(16, 6.4, 9, 64, 30, 0) @ PX.inverted(), 8.8, 4.6, 4.6, (.9, .2), 71, .5, .08, (((3.6, 2.0, 2.0), (1, 1, .8)),), .8)       # 부러져 누운 받침 윗동
    collar(g, "Bronze", rb(16, 6.4, 9, 64, 30, 0) @ AT(0, 0, 1.2), 4.55, 4.55, .5, hoopi(1.4, .3, .1))
    # 불그릇
    a0, seg = 1.95, 112
    prof = [(1.0, -7), (5.9, -7), (6.3, -6.8), (6.3, -6.2), (5.3, -5.6), (7.5, -4.6), (9.3, -3.7), (11, -2.6), (12.7, -1.2), (14.2, .4), (15.5, 1.9), (16.6, 3.6), (17.5, 5.4), (18.2, 7.2), (18.6, 8.3), (19.6, 8.7), (20.0, 9.2), (20.0, 11.1), (19.6, 11.8), (18.6, 12.0), (17.8, 11.6), (17.4, 10.0), (16.8, 7.6), (13, 5.6), (1.0, 5.0)]

    def torn(r, z, a):
        """터진 전: a0 쪽 전이 V 꼴로 찢겨 벌어졌다"""
        e = (a - a0 + PI) % (2 * PI) - PI
        w = .34 + .05 * math.sin(z * 2.2)
        k = max(0, 1 - abs(e) / w)
        if z > 1.5 and r > 14:
            z -= (z - 1.5) * min(.86, k * 1.25) * (1 + .12 * math.sin(e * 41))
            r += 1.0 * k * (1 - k) * 4 * min(1, (z - 1) / 8)
        return r, z
    rings = []
    for r, z in prof:
        ring = []
        for k in range(seg):
            a = 2 * PI * k / seg
            q, h = torn(r, z, a)
            q += .06 * noise.noise(V((math.cos(a) * 5, math.sin(a) * 5, z * .5))) * (r > 6)
            ring.append(G_ @ V((q * math.cos(a), q * math.sin(a), h)))
        rings.append(ring)
    K.loft(g, "Bronze", rings)
    tb = tree_of(g, "Bronze")
    N = G_.to_3x3()
    for i in range(28):                                                                                                       # 배의 골
        a = 2 * PI * i / 28 + .05
        if abs((a - a0 + PI) % (2 * PI) - PI) < .36:
            continue
        limb(g, "Bronze", [G_ @ V((r * math.cos(a), r * math.sin(a), bowl_at(r) - (.3 if 8 < r < 17 else -.04))) for r in (7.4, 10.6, 14, 16.4, 17.7)], [.12, .6, .82, .8, .1], 8, 0, n=3)
    for z, r, t in ((9.0, 20.05, .16), (11.3, 20.05, .16)):                                                                      # 전의 두 줄 테(터진 자리는 끊긴다)
        C.tube(g, "Gold", G_, [(r * math.cos(a), r * math.sin(a), z) for a in (a0 + .4 + (2 * PI - .8) * k / 90 for k in range(91))], t, t, 6)
    for i in range(16):
        a = 2 * PI * i / 16
        if abs((a - a0 + PI) % (2 * PI) - PI) > .42:
            F = G_ @ RZ(a + PI / 2) @ C.front(0, -20.0, 9.3)
            if i % 2:
                rosette(g, "Gold", F @ AT(0, .85, 0), .72, 8)
            else:
                blaze(g, "Gold", F, .86, .2)
    for i in range(4):                                                                                                        # 네 귀의 팔과 쇠사슬 고리
        a = PI / 4 + PI / 2 * i
        c, s = math.cos(a), math.sin(a)
        C.tube(g, "Bronze", G_, C.curve([(16.8 * c, 16.8 * s, 4.6), (19.6 * c, 19.6 * s, 6.6), (22.6 * c, 22.6 * s, 9.6), (24.2 * c, 24.2 * s, 11.6), (24.9 * c, 24.9 * s, 12.4)], 5), .95, .62, 14)
        U.rev(g, "Bronze", G_ @ V((24.9 * c, 24.9 * s, 11.9)), N @ V((0, 0, 1)), [(.7, 0), (1.0, .14), (1.0, .5), (.6, .8), (.5, 1.2)], 20)
        U.bent(g, "OldIron", [G_ @ (V((24.9 * c, 24.9 * s, 14.1)) + V((-s, c, 0)) * x + V((0, 0, y))) for x, y in U.octo(1.25, 1.75)], .36, N @ V((c, s, 0)), True)
        C.leaf(g, "Bronze", G_ @ AT(18.4 * c, 18.4 * s, 6.4) @ RZ(a) @ RY(-1.0), 4.2, 2.2, .2, .12, 6)
    for i, (a, ln) in enumerate(((a0 - .1, 8), (a0 + .2, 6.5), (a0 + .02, 11), (a0 - .3, 5))):                                          # 터진 자리에서 배로 내려간 금
        q = V((math.cos(a), math.sin(a), 0))
        c = crackle(tb, G_ @ (q * 24 + V((0, 0, 3.4 - i * .4))), -(N @ (q + V((0, 0, .2)))), N @ V((-q.x * .4, -q.y * .4, -1)), ln, i + 5, .6)
        if c:
            crack(g, c, .2)
    for i in range(7):                                                                                                        # 푸른 녹
        a = a0 + .9 + i * .8
        q = V((math.cos(a), math.sin(a), 0))
        scab(g, "Verdigris", tb, G_ @ (q * 26 + V((0, 0, (6.8, 2.6, 7.6, 4.4)[i % 4]))), -(N @ q), 1.5 + .5 * (i % 3), .05, i, 1.2, 22)
    def heap(r, a):
        e = abs((a - a0 + PI) % (2 * PI) - PI)
        return 9.0 + .9 * (1 - r / 17) + .4 * noise.noise(V((r * math.cos(a), r * math.sin(a), 0)) * .3) - max(0, 1 - e / .7) * max(0, r - 6) * .36
    K.loft(g, "Ash", [[G_ @ V((r * math.cos(a), r * math.sin(a), 6.2 if j == 0 else min(heap(r, a), heap(r, a)))) for a in (2 * PI * k / 40 for k in range(40))] for j, r in enumerate((17.2, 17.2, 14, 10.5, 7, 3.5, .8))])
    q = random.Random(9)
    for i, (x, y, r) in enumerate(((6, 4, 3.6), (-7, -5, 3.9), (-3, 8, 3.0), (8, -8, 3.1), (1, -2, 2.6), (-10.5, 3, 2.8), (3.6, 11.5, 2.5), (12, 1, 2.7), (-2, -11, 3.0), (-4.4, 1.6, 2.4), (4.8, -4.2, 2.4), (-9.4, 9.6, 2.3))):               # 식은 숯
        a = math.atan2(y, x) % (2 * PI)
        C.lump(g, ("Soot", "Basalt", "Soot")[i % 3], G_ @ AT(x, y, heap(math.hypot(x, y), a) + r * .28) @ RZ(i * 1.3) @ RX(q.uniform(-.4, .4)), r * 1.1, r * .8, r * .62, i, 22)
    for a, b, r in (((-9, -9, 9.6), (4.5, -1.5, 12.2), .95), ((12, -4.5, 9.4), (-1, 4, 12.4), .85), ((-6, 12, 9.2), (1.5, -1.0, 12.6), .8)):                    # 타다 만 통나무
        limb(g, "WoodDark", [G_ @ V(a), G_ @ (V(a).lerp(V(b), .5) + V((0, 0, .3))), G_ @ V(b)], [r, r * .9, r * .62], 14, .1, a[0], 5, .2, .9)
    for x, y, r, h in ((.6, -.4, 1.5, 10.7), (2.2, .8, .9, 10.6), (-1.0, 1.0, .8, 10.6), (.2, -2.4, .7, 10.4)):                                    # 마지막 불씨
        C.lump(g, "Coal", G_ @ AT(x, y, h) @ RZ(x), r * 1.1, r * .8, r * .7, int(r * 10), 16)
    L.transformed(g, G_, lambda t: K.flame(t, .6, -.3, 11.2, 2.8, 1.5, 4))
    # 쏟아져 식은 숯
    for i, (x, y, z, r) in enumerate(((-17.4, -6.4, 4.4, 2.2), (-19.8, -4.2, 4.3, 1.7), (-18.6, .3, 4.5, 2.5), (-21.6, 1.8, 2.4, 1.6), (-20.2, 6.6, 4.3, 2.0), (-17.2, 4.6, 4.6, 1.5), (-22.6, -3, 2.3, 1.4), (-15.6, 2.2, 6.4, 1.3))):
        C.lump(g, "Soot" if i % 2 else "Basalt", AT(x, y, z + r * .2) @ RZ(i), r * 1.2, r * .9, r * .6, i + 30, 20)
    for x, y, z in ((-19.4, -1.6, 4.35), (-18.8, 3.0, 4.35)):
        C.lump(g, "Coal", AT(x, y, z), .7, .5, .35, int(y), 12)
    # 깨진 제단
    tier(g, "Slate", 7.8, 21.2, 2, 6.0, 7.2, [(.3, 0), (.36, .1), (.36, .7), (.1, .9), (0, 1.1), (0, 2.6), (.1, 2.8), (.3, 3.0), (.3, 3.4)], ((-1, 1, 3.4, .7), (1, 1, 3.4, .4)))
    for k in range(4):
        blaze(g, "Bronze", AT(7.8, 21.2, 0) @ RZ(PI / 2 * k) @ C.front(0, -3.6 if k % 2 == 0 else -3.0, 3.2), .6, .14)
    for M, ln, d, rough, sd, e in ((rb(-12.6, 7, 21, 0, 4, 7), 12.6, 8.4, (0.9, .1), 81, 1), (rb(-1, 4.6, 22, 4, -9, -24), 9.4, 8.2, (.1, 1.0), 82, -1)):       # 로블록스 +x 끝이 부러진 면
        block(g, "MarbleWall", M, ln, d, 2.3, rough, sd, .2, .04, (((e * (ln / 2 - .5), 3.6, .8), (e, .9, .8)),), .7)
        for s in (-1, 1):
            F = M @ (C.front(e * .6, -d / 2 - .02, 0) if s < 0 else RZ(PI) @ C.front(-e * .6, -d / 2 - .02, 0))
            C.frame(g, "MarbleWall", F, ln - 3.0, 1.5, .18, .12)
            for i in range(3):
                rosette(g, "Gold", F @ AT((i - 1) * (ln - 4.5) / 2.6, 0, 0), .42, 7)
        T2 = M @ AT(e * .9, 0, 1.16)
        C.frame(g, "Marble", T2, ln - 3.4, d - 1.8, .3, .1)
        for i in range(4 if ln > 10 else 2):                                                                                # 아직 빛이 남은 새김
            rune(g, "Lava" if (i + (e < 0)) % 3 else "Soot", T2 @ AT((i - (1.5 if ln > 10 else .5)) * 2.1, -1.0, 0), i * 3 + (e < 0), 1.25)
    block(g, "SlateLight", rb(5, 3.6, 25, 20, 40, 8), 3.8, 3.2, 2.8, (.7, .5), 83, .16, .1, (((1.2, -1.2, 1.0), (1, -1, 1)),), .7)
    # 귀돌 넷
    for i, (x, z, h, t) in enumerate(((-21, 22, 17, 1), (21, 20, 8, 0), (-21, -17, 12, 2), (21, -16, 21, 1))):
        P = AT(-x, z, 0)
        tier(g, "Slate", -x, z, .6, 5.6, 5.6, [(.4, 0), (.5, .1), (.5, 1.7), (.2, 2.0), (.1, 2.4), (-.1, 2.6)], ((1, 1, 1.6, .5), (-1, 1, 1.6, .7)))
        cut = plane((0, 0, h - .3), ((.5, .3, 1), (-.4, .5, 1), (.3, -.5, 1), (-.3, -.3, 1))[i], i, .5)
        billet(g, ("Basalt", "BasaltLight", "Slate")[t], P, [(2.8, 1, 1, .2), (2.8, 5.3, 5.3, .8), (h - 1.4, 4.7, 4.7, .7), (h, 3.6, 3.6, .7), (h, .6, .6, .1)], 6, 1, .9, crag(1.7, .09, i), cut)
        z7 = h * .7 - (1.0 if h < 9 else 0)
        collar(g, "Bronze", P @ AT(0, 0, z7), 5.1, 5.1, .75, hoopi(1.4, .3, .1))
        for k in range(4):
            Q = P @ RZ(PI / 2 * k)
            for u in (-1.7, 0, 1.7):
                U.rivet(g, Q @ V((u, -2.88, z7 + .7)), Q.to_3x3() @ V((0, -1, 0)), .22, "Gold")
            n = int((z7 - 3.6) / 2.4)
            for j in range(n):                                                                                            # 새긴 문자(빛은 죽었다, 앞쪽 몇 자만 남았다)
                rune(g, "Lava" if (j + k * 2 + i) % 5 == 0 else "Soot", Q @ C.front(0, -2.62 + .012 * j * 2, 3.5 + 2.4 * j) @ RX(-.02), i * 4 + k + j * 3, 1.25, .16, .13)
        ash(g, -x + .4, z - .3, h - 1.2, 2.6, 2.2, .5, i)


# ---------------------------------------------------------------- 봉인단
def seal(g):
    """봉인단(원점 = 가운데 땅, 68 × 68, 가운데 24 × 24 는 뚫린 굴): 세 단의 테돌마다 청동 줄 사이로 팬 홈에 봉인 문자가 돈다 · 귀마다 이 빠진 돌 · 문자 새긴 말뚝 넷과 각진 사슬(하나는 끊어졌다). 걷는 면 .8 · 1.6 · 2.4"""
    q = random.Random(12)
    MS = (("Slate", "SlateLight", "Slate", "BasaltLight"), ("SlateLight", "Slate", "SlateLight", "Slate"), ("BasaltLight", "Slate", "BasaltLight", "Basalt"))

    def chips(n, big):
        out = {}
        for s in range(4):
            out[s * n] = [(-1, -1, big)]                                                                              # 귀
            for i in range(1, n):
                if q.random() < .4:
                    out[s * n + i] = [(q.choice((-1, 1)), q.choice((-1, -1, 1)), q.uniform(.12, .34))]
        return out
    for j, (r, y, w, a, c, n1, n2) in enumerate(((34, .8, 9, 3.0, 2.7, 13, 9), (25, 1.6, 8, 2.6, 2.5, 10, 7), (17, 2.4, 5, 2.3, .5, 8, 7))):
        d = .34
        for s in (-1, 1):
            bx(g, "Basalt", 0, s * (r - w / 2), -1, 2 * r - .7, w - .7, 1 + y - d, 0)
            bx(g, "Basalt", s * (r - w / 2), 0, -1, w - .7, 2 * (r - w) + .7, 1 + y - d, 0)
        course(g, MS[j], r, a, -1, y, n1, ((0, .5), (.07, .42), (.07, .22), (0, .14), (-.08, 0)), chips(n1, 1.0 + .3 * j), j)
        course(g, MS[j][::-1], r - a - c, w - a - c, -1, y, n2, ((0, .1), (-.08, 0)), chips(n2, .4), j + 2)
        m = r - a - c / 2
        for s in range(4):
            Q = RZ(PI / 2 * s)
            if j < 2:
                for o in (m + c / 2 - .16, m - c / 2 + .16):                                                              # 홈 양쪽의 청동 줄
                    L.transformed(g, Q, lambda t: bx(t, "Bronze", 0, -o, y - d - .05, 2 * o + .16, .17, .3, .04))
                p = 3.0 if j == 0 else 2.8
                n = int((2 * m - 1.6) / p) | 1
                for i in range(n):
                    u = (i - (n - 1) / 2) * p
                    F = Q @ AT(u, -m, y - d)
                    if i == n // 2:                                                                                    # 변마다 가운데: 불꽃 인장
                        W.torus(g, "Bronze", F, 1.02 - .06 * j, .1, 28, 6)
                        blaze(g, "Lava", F @ AT(0, -.7, 0), .66, .16)
                        continue
                    dead = (i * 3 + s * 5 + j) % 8 == 0
                    rune(g, "Soot" if dead else "Lava", F @ AT(0, -.78, 0), i * 3 + s * 2 + j, .98, .17, .17)
            else:
                for x0, x1 in ((-13.6, -8.2), (-7.4, -1.4), (-.4, 3.2), (4.6, 12.8)):
                    stroke(g, "Lava", Q @ AT(0, -m, y - d), (x0, 0), (x1, 0), .24, .2)
        if j:                                                                                                          # 단 귀의 청동 거멀
            for sx in (-1, 1):
                for sy in (-1, 1):
                    M = AT(sx * (r - 1.15), sy * (r - 1.15), y)
                    if (sx, sy, j) not in ((1, 1, 1), (-1, -1, 2)):
                        bx(g, "Bronze", M.translation.x, M.translation.y, y - .1, .5, .5, .14, .03)
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):                                                  # 귀 말뚝
        X, Y, H = 30.6 * sx, 30.6 * sy, 9 - sx + sy
        P = AT(X, Y, 0)
        tier(g, "Slate", X, Y, -1, 5.0, 5.0, [(.1, 0), (.1, 2.5), (.16, 2.6), (.16, 2.9), (0, 3.1), (-.1, 3.4), (-.36, 3.7)], ((sx, sy, 2.9, .7), (-sx, sy, 2.9, .3)))
        cut = plane((sx * 1.7, sy * 1.6, H - 1.2), (sx, sy * .8, .5), i, .2)
        billet(g, "BasaltLight" if i % 2 else "Basalt", P, [(2.5, .6, .6, .1), (2.5, 4.5, 4.5, .75), (H - .1, 3.9, 3.9, .7), (H, 3.8, 3.8, .7), (H, .6, .6, .1)], 5, 2, .8, crag(1.5, .06, i), cut)
        zb = 6 - sx
        collar(g, "Bronze", P @ AT(0, 0, zb), 4.2, 4.2, .72, hoopi(1.2, .26, .1))
        for k in range(4):
            Q = P @ RZ(PI / 2 * k)
            for u in (-1.2, 0, 1.2):
                U.rivet(g, Q @ V((u, -2.38, zb + .6)), Q.to_3x3() @ V((0, -1, 0)), .2, "Gold")
            rune(g, "Lava" if (i + k) % 4 else "Soot", Q @ C.front(0, -2.2, 3.0), i * 3 + k, 1.15, .18, .16)
            if H - zb > 3.6:
                rune(g, "Lava" if (i + k) % 3 else "Soot", Q @ C.front(0, -2.04, zb + 1.45), i + k * 3 + 5, 1.0, .18, .16)
        tier(g, "SlateLight", X, Y, H - .04, 3.9, 3.9, C.cap(.4, .8), ((-sx, sy, .8, .5),))
        tier(g, "BasaltLight", X, Y, H + .74, 3.5, 3.5, [(0, 0), (.04, .06), (0, 1.0), (-.3, 1.5), (-.6, 1.8)])
        for k in range(4):
            blaze(g, "Bronze", P @ RZ(PI / 2 * k) @ C.front(0, -1.75, H + .86), .42, .1)
        K.fire_bowl(g, X, Y, H + 2.4, 1.75, 1.6, ribs=16, tongues=5, fire=.9)
        d = V((-sx, -sy, 0)).normalized()                                                                                # 사슬: 말뚝 안쪽 귀 → 안단 귀
        s = 1.1
        a, b = V((X, Y, zb + .6)) + d * 3.6, V((sx * 14.7, sy * 14.7, 2.4 + 1.75))
        U.bent(g, "OldIron", [V((X, Y, zb + .6)) + d * u + V((0, 0, h)) for u, h in ((2.4, .5), (3.4, .5), (3.9, .22), (3.9, -.22), (3.4, -.5), (2.4, -.5))], .24, V((-d.y, d.x, 0)))      # 띠에 박은 꺾쇠
        L.transformed(g, SC(s), lambda t: U.wall_ring(t, b / s, (0, 0, 1), "Heavy"))
        if (sx, sy) != (1, -1):
            link_run(g, a - d * .1, b + V((0, 0, -.1)), 2.0, s, "Heavy", i, True)
        else:                                                                                                          # 끊어진 사슬
            link_run(g, a - V((0, 0, .1)), a + V((0, 0, .3 - U.pitch("Heavy") * s * 2 - 1.2)) + d * .2, 0, s, "Heavy", i)
            link_run(g, b, V((b.x + 4.4, b.y - 4.4, 2.1)), .4, s, "Heavy", i + 3)


OBJ = {
    "Mouth": mouth, "Mouth_Fallen": mouth_fallen, "Hearth_Cold": hearth_cold, "Seal": seal,
    "Quarry_Crane": crane, "Stone_Cart": stone_cart, "Mine_Gate": mine_gate, "Giant_Hammer": giant_hammer, "Giant_Chisel_A": chisel(24, rb(0, 0, 0, 62, 0, -8), 3), "Giant_Chisel_B": chisel(30, rb(0, 0, 0, 14, 30, 12), 5),
    "Iron_Bars": iron_bars, "Bank_Emblem": bank_emblem,
}


# ---------------------------------------------------------------- 내보내기
STEM = "KalodorObjects"


def apart(objs, name):
    """겹친 면(반짝임)을 벌린다"""
    bms = {}
    for o in objs:
        k = o.name.split("_")[1]
        Z.LOOK[k] = Z.LOOK.get(k.split("~")[0], k)
        bms[k] = SimpleNamespace(bm=bmesh.new())
        bms[k].bm.from_mesh(o.data)
    moved, left = Z.fix(bms, name, passes=12)
    for o in objs:
        bm = bms[o.name.split("_")[1]].bm
        bm.to_mesh(o.data)
        bm.free()
    return moved, left


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    path = os.path.join(HERE, STEM + ".json")
    info = {k: v for k, v in json.load(open(path, encoding="utf-8")).items() if k[2:] in O.OBJ}         # 앞의 서른은 그대로
    assert list(info) == ["O_" + n for n in O.OBJ], "KalodorObjects.json 이 kalodor_objects.py 와 다르다 — 그것부터 다시 낸다"
    L.clear_scene()
    Z.LOOK = Z.looks("Roman_Kit.luau")
    lots, run, bad = [[]], 0, []
    for i, n in enumerate(OBJ):
        if args and n not in args:
            continue
        g = R.G("O%02d" % (len(O.OBJ) + i))
        OBJ[n](g)
        rec = points(g)
        objs, _ = finish(g)
        K.tidy(objs)
        moved, left = apart(objs, n)
        bad += check(objs) + (["%s 겹친 면 %d" % (n, left)] if left else [])
        tris = 0
        for o in objs:
            t = sum(len(p.vertices) - 2 for p in o.data.polygons)
            tris += t
            if t > 20000:
                bad.append("%s 삼각형 %d" % (o.name, t))
        v = [q.co for o in objs for q in o.data.vertices]
        b = [f(q[a] for q in v) for a in range(3) for f in (min, max)]
        rec["box"] = [round(q, 2) for q in (-b[1], -b[0], b[4], b[5], b[2], b[3])]                       # 로블록스 축 (x0, x1, 밑, 위, z0, z1)
        info["O_" + n] = rec
        print("  %-16s %2d 메시 %6d 삼각형 겹친 면 민 것 %d  %s" % (n, len(objs), tris, moved, rec["box"]))
        if run + tris > 200000:
            lots, run = lots + [[]], 0
        lots[-1] += objs
        run += tris
    print("@@ 이상:", bad or "없음")
    if args or bad:
        return
    json.dump(info, open(path, "w", encoding="utf-8"))
    for i, objs in enumerate(lots):
        f = "%s_%d.fbx" % (STEM, 5 + i)
        print("  %s %.1fMB" % (f, K.export(objs, os.path.join(HERE, f))))


if __name__ == "__main__":
    main()
