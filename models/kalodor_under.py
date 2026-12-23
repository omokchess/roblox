# -*- coding: utf-8 -*-
"""
kalodor_under.py — 지열지대 지하의 물건 틀: 사슬·벽등·관·밸브·검·물통·모루·승강기 …. (2026-12-23)

사용자: "사슬처럼 보이지도 않고, 촛불은 떠있어 · 코너 부분에서 끊겨있어 · 밸브인지도 모르겠었어 · 이런 오브젝트들은 다 블렌더에서 작업해줬으면 해".
단위 스터드(캐릭터 키 5), 원점 = 바닥 가운데(벽에 붙는 것은 등이 y = 0, 천장·사슬에 다는 것은 매단 자리가 z = 0), 앞 = -y. 블렌더 (x, y, z) = 로블록스 (-x, z, y).
관 줄(PIPES)과 심연 문 사슬은 섬 좌표 그대로 지어 원점(PIPE_AT)만 뺐다 — 모퉁이·벽 끝이 자리와 함께 정해지기 때문이다.
UNDER[이름] = 짓는 함수(g). P.kit("U_이름") 으로 놓는다. 자리는 tools/geo_under.py, 부딪히는 상자는 tools/geo_props.py HIT.
돌리는 법: blender -b -P models/kalodor_under.py [-- 이름 …]  → 이름이 없으면 KalodorUnder.fbx(9MB 넘으면 _1, _2) · .json. UNDER_OUT 을 주면 틀마다 사진
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import hanok_lib as L  # noqa: E402
import roman_lib as R  # noqa: E402
from kalodor_furn import bx, check, finish, points  # noqa: E402
from kalodor_relics import front  # noqa: E402
from kalodor_street import bar, blaze, chunk, fr, hexa, loft  # noqa: E402

COLORS = {   # 새 빛깔. tools/kalodor_kit.py UNDER_SKIN 과 같은 이름
    "OldIron": "#7A6C62", "Steel": "#77747A", "Rust": "#6E4430", "Brass": "#9A7840", "Wax": "#CBBD9F", "Flame": "#FF9634", "FlameCore": "#FFD27A", "Coal": "#D8500F",
    "ValveRed": "#7E3226", "Slate": "#625D5B", "SlateLight": "#7D7672", "Scale": "#A39A82",
}
R.PALETTE.update(COLORS)
PI, V = math.pi, Vector
T, ROT = Matrix.Translation, Matrix.Rotation
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
STONES = ("Slate", "SlateLight", "Slate", "BasaltLight")


# ---------------------------------------------------------------- 도형
def basis(ax):
    """축 ax 와 거기 곧은 두 방향"""
    z = V(ax).normalized()
    x = (Z if abs(z.z) < .9 else X).cross(z).normalized()
    return x, z.cross(x), z


def rev(g, m, p, ax, prof, seg=24, turn=0.0):
    """p 에서 ax 쪽으로 선 돌림꼴. prof = [(반지름, 나아간 거리)…]"""
    x, y, z = basis(ax)
    p = V(p)
    loft(g, m, [[p + z * h + (x * math.cos(turn + 2 * PI * k / seg) + y * math.sin(turn + 2 * PI * k / seg)) * r for k in range(seg)] for r, h in prof])


def hoop(g, m, p, ax, r0, r1, w, seg=28, c=.0, a0=0.0, a1=2 * PI):
    """속이 빈 띠(안 r0 · 바깥 r1 · 폭 w, 가운데가 p). c = 바깥 모서리 깎기. a0~a1 만 두르면 끝을 막는다"""
    x, y, z = basis(ax)
    p, full = V(p), abs(a1 - a0 - 2 * PI) < 1e-6
    sec = [(r0, -w / 2), (r1 - c, -w / 2), (r1, -w / 2 + c), (r1, w / 2 - c), (r1 - c, w / 2), (r0, w / 2)] if c else [(r0, -w / 2), (r1, -w / 2), (r1, w / 2), (r0, w / 2)]
    n, k = len(sec), seg if full else seg + 1
    vs = [p + z * h + (x * math.cos(a) + y * math.sin(a)) * r for a in (a0 + (a1 - a0) * i / seg for i in range(k)) for r, h in sec]
    fs = [(i * n + j, i * n + (j + 1) % n, (i + 1) % k * n + (j + 1) % n, (i + 1) % k * n + j) for i in range(seg) for j in range(n)]
    if not full:
        fs += [tuple(range(n)), tuple(range(seg * n, seg * n + n))[::-1]]
    g[m].add_mesh(vs, fs)


def tube(g, m, pts, r, seg=10, closed=False, nrm=None):
    """점을 따라 가는 둥근 막대. r 은 수 또는 점마다의 목록. nrm = 길이 놓인 평면의 법선(고리·모퉁이가 비틀리지 않게)"""
    pts = [V(p) for p in pts]
    n = len(pts)
    rs = r if isinstance(r, (list, tuple)) else [r] * n
    rings, x = [], None
    for i, p in enumerate(pts):
        a, b = pts[(i - 1) % n if closed else max(0, i - 1)], pts[(i + 1) % n if closed else min(n - 1, i + 1)]
        t = (b - a).normalized()
        if nrm is not None:
            x = V(nrm)
        elif x is None:
            x = basis(t)[0]
        x = (x - t * x.dot(t)).normalized()
        y = t.cross(x)
        rings.append([p + (x * math.cos(2 * PI * k / seg) + y * math.sin(2 * PI * k / seg)) * rs[i] for k in range(seg)])
    if closed:
        g[m].add_mesh([v for q in rings for v in q], [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) % n * seg + (k + 1) % seg, (i + 1) % n * seg + k) for i in range(n) for k in range(seg)])
    else:
        loft(g, m, rings)


def curve(pts, n=6):
    """점들을 지나는 매끈한 길(캣멀롬)"""
    p = [V(v) for v in pts]
    p = [p[0] * 2 - p[1], *p, p[-1] * 2 - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(n):
            t = i / n
            out.append((b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) / 2)
    return out + [p[-2]]


def ball(g, m, p, r, seg=12, k=(1, 1, 1)):
    n = max(4, seg // 2)
    p = V(p)
    loft(g, m, [[p + V((r * k[0] * math.cos(-PI / 2 + PI * (j + .15) / (n + .3)) * math.cos(2 * PI * i / seg), r * k[1] * math.cos(-PI / 2 + PI * (j + .15) / (n + .3)) * math.sin(2 * PI * i / seg), r * k[2] * math.sin(-PI / 2 + PI * (j + .15) / (n + .3)))) for i in range(seg)] for j in range(n + 1)])


def bolt(g, p, ax, r=.12, h=.1, m="Iron"):
    """육각 볼트 머리: 와셔 + 모 깎인 머리"""
    rev(g, m, p, ax, [(r * 1.35, 0), (r * 1.35, h * .3)], 10)
    rev(g, m, V(p) + V(ax).normalized() * h * .3, ax, [(r, 0), (r, h * .8), (r * .72, h)], 6, .3)


def rivet(g, p, ax, r=.1, m="Iron"):
    rev(g, m, p, ax, [(r, -.03), (r * .92, r * .35), (r * .5, r * .68)], 8)


def plate(g, m, out, y0, y1, c=.05, back=False):
    """앞(-y)을 보는 판: 윤곽 out = [(x, z)…](가운데에서 다 보이는 꼴), y0 앞면 ~ y1 뒷면. c = 모서리 깎기"""
    n = len(out)
    mx, mz = sum(p[0] for p in out) / n, sum(p[1] for p in out) / n
    w = max(max(abs(a - mx) for a, _ in out), .1), max(max(abs(b - mz) for _, b in out), .1)
    k = lambda e, y: [(mx + (a - mx) * (1 - e / w[0]), y, mz + (b - mz) * (1 - e / w[1])) for a, b in out]
    loft(g, m, [k(c, y0), k(0, y0 + c), k(c if back else 0, y1)] if not back else [k(c, y0), k(0, y0 + c), k(0, y1 - c), k(c, y1)])


def flame(g, x, y, z, h, w=None, turn=0.0, lean=(0, 0)):
    """불꽃 하나: 배가 부르고 끝이 휘어 뾰족하다. 밑은 밝은 심, 위는 주황 — 두 빛의 경계는 혀처럼 들쭉날쭉"""
    w = w or h * .24
    prof = [(.35, 0), (.85, .09), (1, .2), (.95, .34), (.76, .48), (.56, .61), (.37, .73), (.2, .85), (.09, .93), (.02, 1)]
    n = 10

    def ring(i, zig=0.0):
        out = []
        for k in range(n):
            r, q = prof[i]
            q += zig * (1 if k % 2 else -1) * (.7 + .3 * math.sin(k * 2.1 + turn))
            r *= 1 + (.1 if k % 2 else -.1) - (zig and (.12 if k % 2 else -.05))
            a = turn + q * 1.4 + 2 * PI * k / n
            sway = .16 * q * math.sin(q * 5.5 + turn)
            out.append((x + (lean[0] * q * q + sway * math.cos(turn * 2)) * h + w * r * math.cos(a), y + (lean[1] * q * q + sway * math.sin(turn * 2)) * h + w * r * math.sin(a), z + h * q))
        return out
    loft(g, "FlameCore", [ring(0), ring(1), ring(2), ring(3, .1)])
    loft(g, "Flame", [ring(3, .1), *(ring(i) for i in range(4, len(prof)))])


def fire(g, x, y, z, r, h, seed=1):
    """화로 불: 높이가 다른 혀 셋이 엉키고 둘레에 작은 혀들"""
    q = random.Random(seed)
    for i, (k, w) in enumerate(((1, .36), (.8, .32), (.66, .3))):
        a = 2.1 * i + seed
        flame(g, x + r * .2 * math.cos(a), y + r * .2 * math.sin(a), z, h * k, r * w, a, (.08 * math.cos(a), .08 * math.sin(a)))
    for i in range(7):
        a = 2 * PI * i / 7 + seed
        flame(g, x + r * .56 * math.cos(a), y + r * .56 * math.sin(a), z - h * .04, h * q.uniform(.26, .5), r * .2, a, (.16 * math.cos(a), .16 * math.sin(a)))


def coals(g, x, y, z, r, seed=1, n=16, s=.34, glow=3):
    """숯 더미: 모난 덩이. glow 개에 하나는 속이 달았다"""
    q = random.Random(seed)
    for i in range(n):
        a, k = 2.4 * i, math.sqrt((i + .4) / n) * r * .86
        w = s * q.uniform(.8, 1.3)
        fr(g, "Coal" if i % glow == 1 else ("Soot", "Basalt")[i % 2], x + k * math.cos(a), y + k * math.sin(a), z - w * .3 + (1 - (k / r) ** 2) * r * .22, w, w * .85, w * .8, w * .7, w * .6, .04, .03, q.uniform(0, 3), q.uniform(-.3, .3), q.uniform(-.3, .3))


def rust(g, p, ax, r, a, ln, wide=.5, seed=0, m="Rust"):
    """둥근 관 겉의 녹 자국: 가장자리가 들쭉날쭉한 얇은 껍질. a = 둘레 자리(반경), ln = 길이, wide = 둘레 폭(반경)"""
    x, y, z = basis(ax)
    q, p = random.Random(seed), V(p)
    n = 12
    edge = [q.uniform(.7, 1.1) for _ in range(n)]

    def pt(k, i, rr):
        t = 2 * PI * i / n
        b = a + wide * k * edge[i] * math.cos(t)
        return p + z * (ln / 2 * k * edge[i] * math.sin(t)) + (x * math.cos(b) + y * math.sin(b)) * rr
    loft(g, m, [[pt(k, i, rr) for i in range(n)] for k, rr in ((.5, r - .1), (1, r - .03), (.82, r + .025), (.42, r + .03))])


def bead(g, m, a, b, r, seg=8):
    tube(g, m, [a, b], r, seg)


def wall_plate(g, w, h, m="Iron", t=.16, pin=.09, z=0.0):
    """벽에 박힌 쇠판(등 y = 0): 아래위가 뾰족한 꼴, 안쪽 돋은 테, 못 넷"""
    o = [(-w / 2, z - h * .3), (-w * .34, z - h * .42), (0, z - h / 2), (w * .34, z - h * .42), (w / 2, z - h * .3), (w / 2, z + h * .3), (w * .34, z + h * .42), (0, z + h / 2), (-w * .34, z + h * .42), (-w / 2, z + h * .3)]
    plate(g, m, o, -t, .3, .05)
    plate(g, m, [(a * .66, z + (b - z) * .7) for a, b in o], -t * 1.6, 0, .05)
    for a in (-1, 1):
        for b in (-1, 1):
            rivet(g, (a * w * .39, -t, z + b * h * .29), (0, -1, 0), pin, "Steel")


# ---------------------------------------------------------------- 사슬: 고리 가운데 줄 = 곧은 토막 둘 + 반원 둘
CH = {"Heavy": (.24, .56, 1.2, 10), "Light": (.15, .38, .875, 8)}                               # 쇠 반지름, 반원 반지름, 반 길이(바깥), 둘레 각


def pitch(k):
    r, _, h, _ = CH[k]
    return 2 * h - 4 * r


def bent(g, m, pts, r, nrm, closed=False):
    """각진 쇠막대: 네모 단면(모서리만 살짝 깎음)을 꺾인 길 따라. 꺾이는 곳은 두께가 줄지 않게 늘린다. nrm = 길이 놓인 평면의 법선"""
    pts, nrm = [V(p) for p in pts], V(nrm).normalized()
    n = len(pts)
    rs = r if isinstance(r, (list, tuple)) else [r] * n
    sec = [(1, -.6), (1, .6), (.6, 1), (-.6, 1), (-1, .6), (-1, -.6), (-.6, -1), (.6, -1)]
    rings = []
    for i, p in enumerate(pts):
        a = (p - pts[i - 1]).normalized() if closed or i else None
        b = (pts[(i + 1) % n] - p).normalized() if closed or i < n - 1 else None
        a, b = a or b, b or a
        t = (a + b).normalized()
        y, k = t.cross(nrm).normalized(), 1 / max(.5, t.dot(a))
        rings.append([p + (nrm * u + y * v * k) * rs[i] for u, v in sec])
    if closed:
        g[m].add_mesh([v for q in rings for v in q], [(i * 8 + k, i * 8 + (k + 1) % 8, (i + 1) % n * 8 + (k + 1) % 8, (i + 1) % n * 8 + k) for i in range(n) for k in range(8)])
    else:
        loft(g, m, rings)


def octo(b, h, f=.6):
    """모서리를 깎은 네모 길(가로 반 b, 세로 반 h)"""
    c = b * (1 - f)
    return [(b, h - c), (b - c, h), (c - b, h), (-b, h - c), (-b, c - h), (c - b, -h), (b - c, -h), (b, c - h)]


def link(g, c, up, side, k, m="OldIron"):
    """고리 하나: 네모 쇠를 각지게 꺾었다(2026-12-23 사용자 "사슬을 조금 더 각지게"). up = 긴 쪽, side = 벌어진 쪽"""
    r, b, h, _ = CH[k]
    c, up, side = V(c), V(up).normalized(), V(side).normalized()
    bent(g, m, [c + side * x + up * y for x, y in octo(b, h - r)], r, up.cross(side), True)


def chain(g, k, n, seed=0):
    """z = 0 에서 아래로 고리 n 개. 짝수째 고리는 x 로, 홀수째는 y 로 벌어진다 — 짝수 개씩 이으면 그대로 맞물린다"""
    q, p = random.Random(seed), pitch(k)
    for i in range(n):
        a = q.uniform(-.09, .09) + (PI / 2 if i % 2 else 0)
        link(g, (0, 0, -(i + .5) * p), Z, (math.cos(a), math.sin(a), 0), k, "Rust" if q.random() < .22 else "OldIron")


def mount(g, k, down=1):
    """천장(바닥) 고리판: 판 + 반쯤 박힌 고리 + 달린 고리. 사슬이 시작하는 자리가 z = 0, 판 등은 z = 1.5 * pitch + .56"""
    r, b, h, _ = CH[k]
    p, w = pitch(k), 2.9 * (b + r)
    def body(t):
        link(t, (0, 0, .5 * p), Z, Y, k)
        link(t, (0, 0, 1.5 * p), Z, X, k)
        z = 1.5 * p + .06
        o = [(a * w / 2 * i, b_ * w / 2 * j) for a, b_, i, j in ((-1, -1, .72, 1), (1, -1, .72, 1), (1, -1, 1, .72), (1, 1, 1, .72), (1, 1, .72, 1), (-1, 1, .72, 1), (-1, 1, 1, .72), (-1, -1, 1, .72))]
        loft(t, "OldIron", [[(a * q, c * q, e) for a, c in o] for q, e in ((.93, z), (1, z + .07), (1, z + .5))])
        rev(t, "OldIron", (0, 0, z + .02), (0, 0, -1), [(b + r * 2.6, 0), (b + r * 2.2, .16), (b + r * 1.4, .2)], 16)
        for a in (-1, 1):
            for c in (-1, 1):
                bolt(t, (a * w * .36, c * w * .36, z), (0, 0, -1), r * .7, r * .7, "Steel")
    L.transformed(g, Matrix() if down > 0 else ROT(PI, 4, "X"), body)


def chain_hook(g):
    """굵은 사슬 끝의 갈고리: 돌림 고리와 뾰족한 갈고리. z = 0 에 건다"""
    p = pitch("Heavy")
    link(g, (0, 0, -.5 * p), Z, X, "Heavy")
    rev(g, "OldIron", (0, 0, -p + .3), (0, 0, -1), [(.2, 0), (.46, .12), (.5, .4), (.42, .75), (.3, .95)], 14)
    c = curve([(0, 0, -p - .5), (0, 0, -p - 1.5), (.45, 0, -p - 2.2), (.8, 0, -p - 3.2), (.3, 0, -p - 4.1), (-.7, 0, -p - 4.2), (-1.35, 0, -p - 3.4), (-1.3, 0, -p - 2.6)], 5)
    n = len(c)
    bent(g, "OldIron", c, [(.26 + .14 * math.sin(PI * min(1, i / n * 1.25))) * (1 if i < n * .72 else max(.08, 1 - (i / n - .72) * 3.2)) for i in range(n)], Y)
    for s in (0, .5):
        hoop(g, "Rust", (0, 0, -p - .55 - s), Z, .2, .37, .14, 14, .04)


def chain_cuff(g):
    """가는 사슬 끝의 큰 족쇄(짐승 목에 채우던 것): 반이 벌어져 비었다"""
    p, r = pitch("Light"), 1.15
    link(g, (0, 0, -.5 * p), Z, X, "Light")
    link(g, (0, 0, -1.5 * p), Z, Y, "Light")
    z = -2 * p - r + .05
    for s in (-1, 1):
        def half(t):
            hoop(t, "OldIron", (0, 0, 0), Y, r, r + .2, .9, 16, .05, *((-PI / 2 + .04, PI / 2) if s > 0 else (PI / 2, PI * 1.5 - .04)))
            for a in (.35, 1.0, 1.7, 2.4):
                b = -PI / 2 + a if s > 0 else PI / 2 + a
                x, y, _ = basis(Y)
                d = x * math.cos(b) + y * math.sin(b)
                rivet(t, d * (r + .19), d, .09, "Steel")
        L.transformed(g, T((0, 0, z + r)) @ ROT(-s * .24, 4, "Y") @ T((0, 0, -r)), half)
    rev(g, "Steel", (0, .55, z + r + .1), (0, -1, 0), [(.2, 0), (.2, 1.1)], 12)


def chain_end(g):
    """끊어진 끝: 마지막 고리가 벌어졌다"""
    r, b, h, seg = CH["Heavy"]
    p = pitch("Heavy")
    link(g, (0, 0, -.5 * p), Z, X, "Heavy")
    s = h - r - b
    e, z = b * .4, -1.5 * p
    bent(g, "Rust", [(0, b + .5, z - .8), (0, b + .1, z), (0, b, z + h - r - e), (0, b - e, z + h - r), (0, e - b, z + h - r), (0, -b, z + h - r - e), (0, -b, z - s), (0, -b * .6, z - h + r), (0, 0, z - h + r)], [.17] + [r] * 7 + [.18], X)


def sag(a, b, drop, k, flip=0, even=True):
    """a → b 로 늘어진 사슬의 고리 자리들: [(가운데, 나가는 쪽, 벌어진 쪽)]. 고리 수에 맞게 늘어진 깊이를 조금 고친다"""
    a, b, p = V(a), V(b), pitch(k)

    def path(d):
        return [a.lerp(b, i / 160) - Z * d * 4 * (i / 160) * (1 - i / 160) for i in range(161)]

    def length(q):
        return sum((v - u).length for u, v in zip(q, q[1:]))
    n = round(length(path(drop)) / p)
    n += n % 2 if even else 0
    lo, hi = 0.0, drop * 3 + 4
    for _ in range(40):
        d = (lo + hi) / 2
        lo, hi = (d, hi) if length(path(d)) < n * p else (lo, d)
    q, out, run, i = path(lo), [], 0.0, 0
    flat = Z.cross(b - a).normalized()
    for u, v in zip(q, q[1:]):
        ln = (v - u).length
        while i < n and run + ln >= (i + .5) * p - 1e-6:
            t = (v - u).normalized()
            w = t.cross(flat).normalized()
            out.append((u.lerp(v, ((i + .5) * p - run) / ln), t, (flat + w * (1 if (i + flip) % 2 else -1)).normalized()))
            i += 1
        run += ln
    return out


def wall_ring(g, p, ax, k, s=1.0):
    """벽에 박힌 고리판. p = 사슬이 걸리는 자리, ax = 벽에서 나오는 쪽(판은 뒤로 1.2)"""
    r, b, h, _ = CH[k]
    x, y, z = basis(ax)
    p, back = V(p), V(p) - z * 1.3 * h
    rev(g, "OldIron", back - z * .25, ax, [(b * 3.4, 0), (b * 3.4, .32), (b * 3.1, .4), (b * 1.7, .44), (b * 1.4, .62), (b * 1.2, .66)], 8, PI / 8)
    for a in range(4):
        d = x * math.cos(PI / 4 + a * PI / 2) + y * math.sin(PI / 4 + a * PI / 2)
        bolt(g, back + d * b * 2.5 + z * .1, ax, r * .75, r * .7, "Steel")
    bent(g, "OldIron", [p + z * (v - b * .7) + x * u for u, v in octo(b * 1.25, b * 1.15)], r * 1.1, y, True)
    bead(g, "OldIron", back, p - z * b * 1.5, r * 1.6, 8)


def swag(g, ln, drop):
    """늘어진 사슬(현수선): 양 끝 (±ln/2, 0, 0) 은 위(천장)에 박힌 고리"""
    a, b = V((-ln / 2, 0, 0)), V((ln / 2, 0, 0))
    for i, (c, t, s) in enumerate(sag(a, b, drop, "Heavy")):
        link(g, c, t, s, "Heavy", "Rust" if i % 5 == 3 else "OldIron")
    for p in (a, b):
        wall_ring(g, p, (0, 0, -1), "Heavy")


GATE_PAIRS = (((-130, -146), (-141, -130)), ((-152, -165), (-166, -156)), ((-176, -188), (-187, -175)))    # 쌍마다 두 줄의 (왼 높이, 오른 높이). 가운데를 비켜 엇갈린다


def padlock(t):
    """네모난 자물쇠: 몸 폭 6.8, 고리 안쪽 꼭대기 z = 9.68. 앞 = -y"""
    bent(t, "OldIron", [(-2.4, 0, 5.2), (-2.4, 0, 8.7), (-1.4, 0, 10.1), (1.4, 0, 10.1), (2.4, 0, 8.7), (2.4, 0, 5.2)], .46, Y)
    for a in (-1, 1):
        bx(t, "Rust", a * 2.4, 0, 6.1, 1.5, 1.5, .5, .1)
    o = [(-2.6, 0), (2.6, 0), (3.4, .9), (3.4, 5.2), (2.8, 6), (-2.8, 6), (-3.4, 5.2), (-3.4, .9)]
    plate(t, "OldIron", o, -1.1, 1.1, .2, True)
    for z in (.95, 5.0):                                                                          # 몸을 두른 띠
        bx(t, "Rust", 0, 0, z, 7.1, 2.5, .6, .1)
        for a in (-1, 1):
            bolt(t, (a * 2.7, -1.25, z), (0, -1, 0), .22, .16, "OldIron")
    bx(t, "Bronze", 0, -1.2, 3, 2.9, .3, 2.7, .08)
    rev(t, "Soot", (0, -1.33, 3.35), (0, -1, 0), [(.42, 0), (.42, .06)], 8, PI / 8)
    bx(t, "Soot", 0, -1.35, 2.6, .36, .1, 1.1, 0)


def gate_chains(g):
    """심연 문을 가로지른 사슬 세 쌍(섬 좌표에서 (-1320, -196, -2980) 을 뺀 자리). 쌍이 엇갈리는 곳마다 자물쇠 하나가 두 줄을 함께 채운다(2026-12-23 사용자)"""
    s = 1.55                                                                                     # 굵은 사슬의 배
    r = CH["Heavy"][0]
    for i, pair in enumerate(GATE_PAIRS):
        rows = []
        for j, (l, rr) in enumerate(pair):
            y = 13.4 - j * 1.5 + (i % 2) * .4                                                     # 문 앞면에서 나온 깊이
            a, b = V((31, y, l + 196)) / s, V((-31, y, rr + 196)) / s

            def one(t):
                rows.append(sag(a, b, (1.6 + i * .3) / s, "Heavy", j, False))
                for n, (c, u, w) in enumerate(rows[-1]):
                    link(t, c, u, w, "Heavy", "Rust" if (n + i * 2 + j) % 5 == 2 else "OldIron")
                for p in (a, b):
                    k = 12.2 / s - p.y                                                            # 문틀 앞면까지
                    bead(t, "OldIron", p + V((0, k - .1, 0)), p + V((0, .1, 0)), r * 1.8, 8)
                    rev(t, "OldIron", p + V((0, k, 0)), (0, 1, 0), [(1.9, -.3), (1.9, .22), (1.7, .36), (.8, .42), (.6, .62)], 8, PI / 8)
                    for e in range(4):
                        q = PI / 4 + e * PI / 2
                        bolt(t, p + V((1.35 * math.cos(q), k + .34, 1.35 * math.sin(q))), (0, 1, 0), .2, .2, "Rust")
                    bx(t, "Rust", p.x, p.y + .1, p.z, r * 3.6, r * 3.6, r * 3.6, r * .5)
            L.transformed(g, Matrix.Scale(s, 4), one)
        c = min(((u[0], v[0]) for u in rows[0] for v in rows[1]), key=lambda q: (q[0] - q[1]).xz.length)  # 두 줄이 엇갈리는 고리
        c = (c[0] + c[1]) / 2 * s
        k = .8
        L.transformed(g, T(c + Z * (1.0 - 9.68 * k)) @ ROT(PI + (-.55, .6, -.5)[i], 4, "Z") @ Matrix.Scale(k, 4), padlock)
        print("   자물쇠", i + 1, [round(v, 1) for v in c])


def wax_candle(g, x, y, z, h, r=.2, lit=True, seed=0):
    """밀랍 초: 녹아 파인 머리, 흘러내려 굳은 줄, 심지, 불꽃"""
    q = random.Random(seed)
    n = 14
    w = [q.uniform(.93, 1.09) for _ in range(n)]

    def ring(k, e, dz=0.0):
        return [(x + r * k * (1 + (w[i] - 1) * e) * math.cos(2 * PI * i / n), y + r * k * (1 + (w[i] - 1) * e) * math.sin(2 * PI * i / n), z + dz + (w[i] - 1) * e * r * .8) for i in range(n)]
    loft(g, "Wax", [ring(1.5, 1, 0), ring(1.35, 2, .08), ring(1.05, 1.5, .2 + .1 * h), ring(.96, 1, h * .6), ring(1, 2.4, h), ring(.78, 1, h + .01), ring(.5, 0, h - .07)])
    for i in range(5):
        a, f = 2 * PI * i / 5 + q.uniform(-.4, .4), q.uniform(.3, .85)
        c, s = math.cos(a), math.sin(a)
        tube(g, "Wax", [(x + c * r * .92, y + s * r * .92, z + h + .02), (x + c * r * 1.03, y + s * r * 1.03, z + h * (1 - f * .5)), (x + c * r * 1.04, y + s * r * 1.04, z + h * (1 - f))], [r * .17, r * .15, r * .27], 7)
    tube(g, "Soot", [(x, y, z + h - .1), (x + .01, y, z + h + .07), (x + .035, y + .01, z + h + .13)], .025, 6)
    if lit:
        flame(g, x + .02, y, z + h + .07, .3 + r * 1.1, r * .52, seed)


def arm(g, pts, r=.12, m="Iron"):
    tube(g, m, curve(pts, 6), r, 10)


def scroll_end(g, c, r0, t, m="Iron", a0=0.0, turns=1.3):
    """굽은 쇠 끝의 달팽이 말림(y–z 평면)"""
    tube(g, m, [(c[0], c[1] + r0 * (1 - .72 * i / 18) * math.cos(a0 + turns * 2 * PI * i / 18), c[2] + r0 * (1 - .72 * i / 18) * math.sin(a0 + turns * 2 * PI * i / 18)) for i in range(19)], [t * (1 - .4 * i / 18) for i in range(19)], 8, False, X)


def sconce_candle(g):
    """벽 촛대: 벽판·굽은 팔·촛농 접시·초 셋. z = 0 이 벽판 가운데. 폭 2.4, 벽에서 2.6"""
    wall_plate(g, 1.1, 2.6)
    arm(g, [(0, -.1, -.75), (0, -.7, -.95), (0, -1.35, -.75), (0, -1.5, -.2), (0, -1.5, .12)], .13)
    scroll_end(g, (0, -.62, -.42), .3, .085, a0=-PI / 2)
    bead(g, "Iron", (0, -.1, .35), (0, -1.45, -.15), .07)
    for y in (-.72, -1.36):
        hoop(g, "Brass", (0, y, -.93 if y > -1 else -.72), V((0, -1, .1 if y > -1 else 1)), .1, .2, .14, 14, .03)
    rev(g, "Bronze", (0, -1.5, .02), Z, [(.18, 0), (.3, .08), (.9, .16), (1.12, .3), (1.16, .38), (1.08, .4), (.9, .27), (.3, .22)], 24)
    for i in range(12):                                                                       # 접시 가장자리의 물결 이
        a = 2 * PI * i / 12
        ball(g, "Bronze", (1.12 * math.cos(a), -1.5 + 1.12 * math.sin(a), .36), .1, 8)
    ash_ = [(.55 * math.cos(a) * k, -1.5 + .55 * math.sin(a) * k) for a, k in ((i * PI / 5, 1.1 + .25 * math.sin(i * 2.3)) for i in range(10))]
    loft(g, "Wax", [[(a, b, .2) for a, b in ash_], [(a, b, .3) for a, b in ash_], [(a * .7, -1.5 + (b + 1.5) * .7, .34) for a, b in ash_]])
    for i, (x, y, h, r) in enumerate(((0, -1.28, 1.35, .22), (-.5, -1.68, .9, .2), (.48, -1.7, .58, .21))):
        wax_candle(g, x, y, .28, h, r, True, i + 2)
    for x, y, d in ((.95, -1.75, .5), (-.7, -2.4, .34), (-.98, -1.2, .62)):                  # 접시 밖으로 흘러 굳은 촛농
        tube(g, "Wax", [(x, y, .4), (x * 1.06, y + (y + 1.5) * .06, .2), (x * 1.04, y, .2 - d)], [.09, .07, .02], 7)


def sconce_fire(g):
    """벽 횃불통: 벽판에서 나온 팔 끝에 쇠테 바구니, 숯과 불. 벽에서 3.4, 높이 4.6"""
    wall_plate(g, 1.4, 3.2, t=.2, pin=.12)
    arm(g, [(0, -.1, -.95), (0, -1.1, -1.15), (0, -1.95, -.7), (0, -2.1, -.1), (0, -2.1, .1)], .17)
    bead(g, "Iron", (0, -.15, .55), (0, -2.0, -.35), .1)
    scroll_end(g, (0, -.85, -.42), .42, .11, a0=-PI / 2)
    c = (0, -2.1)
    rev(g, "Iron", (0, -2.1, 0), Z, [(.24, 0), (.5, .1), (.72, .32), (.66, .34), (.3, .2)], 20)
    for z, r in ((.36, .74), (.95, .98), (1.55, 1.18)):
        hoop(g, "Iron" if z < 1.5 else "Bronze", (*c, z), Z, r - .07, r + .05, .16 if z < 1.5 else .26, 26, .03)
    for i in range(10):                                                                        # 바구니 살: 위 끝이 밖으로 말린다
        a = 2 * PI * i / 10
        p = [(.6, .2), (.8, .6), (1.0, 1.1), (1.2, 1.6), (1.42, 1.9)]
        tube(g, "Iron", [(r * math.cos(a), -2.1 + r * math.sin(a), z) for r, z in p], [.075, .07, .07, .065, .04], 7)
    coals(g, 0, -2.1, 1.05, 1.0, 3, 20, .4, 3)
    fire(g, 0, -2.1, 1.2, 1.0, 2.5, 2)


def candles(g, k):
    """바닥에 녹아 붙은 초 무더기. 가 = 일곱, 나 = 넷"""
    q = random.Random(k)
    rows = ((0, .1, 1.5, .26), (-.62, -.1, 1.0, .24), (.58, -.2, 1.15, .22), (-.2, -.68, .6, .25), (.35, .62, .8, .23), (-.75, .6, .45, .26), (1.05, .35, .4, .22)) if k == 1 else ((0, 0, 1.1, .25), (.55, -.3, .65, .24), (-.5, -.25, .8, .22), (-.1, .55, .35, .26))
    for j, (x, y, a, b) in enumerate(((0, 0, 1.25, 1.0), (.5, -.3, .8, .7), (-.6, .2, .75, .7))):
        o = [(x + a * e * math.cos(2 * PI * i / 14), y + b * e * math.sin(2 * PI * i / 14)) for i, e in ((i, q.uniform(.82, 1.12)) for i in range(14))]
        loft(g, "Wax", [[(x + (u - x) * f, y + (v - y) * f, z) for u, v in o] for f, z in ((1, -.1), (.97, .05 + .02 * j), (.75, .1 + .02 * j))])
    for i, (x, y, h, r) in enumerate(rows):
        wax_candle(g, x, y, .06, h, r, i not in (3, 5), i + k * 10)


def brazier(g):
    """세 발 청동 화로: 굽은 다리·엮은 고리·둥근 대야·숯과 불. 지름 4, 높이 3.6(불까지 6.6)"""
    for i in range(3):
        a = 2 * PI * i / 3 + PI / 2
        c, s = math.cos(a), math.sin(a)
        p = curve([(1.55 * c, 1.55 * s, .15), (1.25 * c, 1.25 * s, .8), (1.15 * c, 1.15 * s, 1.7), (1.5 * c, 1.5 * s, 2.6), (1.95 * c, 1.95 * s, 3.1)], 5)
        tube(g, "Bronze", p, [.2 - .06 * math.sin(PI * j / (len(p) - 1)) for j in range(len(p))], 10)
        rev(g, "Bronze", (1.6 * c, 1.6 * s, -.05), Z, [(.36, 0), (.38, .14), (.26, .26), (.18, .34)], 12)
        rev(g, "Brass", (1.95 * c, 1.95 * s, 3.02), Z, [(.2, 0), (.26, .12), (.18, .26), (.08, .34)], 12)
        rivet(g, (1.32 * c, 1.32 * s, 1.7), (c, s, 0), .14, "Brass")
    hoop(g, "Bronze", (0, 0, 1.2), Z, 1.1, 1.24, .16, 32, .04)
    hoop(g, "Bronze", (0, 0, 2.3), Z, 1.18, 1.32, .16, 32, .04)
    rev(g, "Bronze", (0, 0, 2.2), Z, [(.3, 0), (.9, .12), (1.45, .5), (1.75, 1.0), (1.86, 1.3), (2.04, 1.36), (2.04, 1.5), (1.84, 1.52), (1.6, 1.2)], 36)
    for i in range(24):
        a = 2 * PI * i / 24
        rivet(g, (1.8 * math.cos(a), 1.8 * math.sin(a), 3.3), (math.cos(a), math.sin(a), 0), .08, "Brass")
    coals(g, 0, 0, 3.5, 1.7, 5, 30, .5, 3)
    fire(g, 0, 0, 3.7, 1.5, 3.0, 4)
    for i in range(7):
        a = i * 2.1
        fr(g, "Soot" if i % 3 else "Ash", (1.1 + .25 * (i % 3)) * math.cos(a), (1.1 + .25 * (i % 3)) * math.sin(a), -.06, .3, .24, .22, .2, .14, rz=a)


def lantern(g):
    """갱도 등: 갈고리에 걸린 쇠테 유리등. z = 0 이 매단 자리. 높이 3"""
    tube(g, "Iron", curve([(0, 0, .25), (.16, 0, .1), (.1, 0, -.12), (0, 0, -.2), (0, 0, -.45)], 5), .055, 8)
    hoop(g, "Iron", (0, 0, -.62), Y, .16, .26, .09, 18, .02)
    rev(g, "Bronze", (0, 0, -1.25), Z, [(.72, 0), (.74, .07), (.5, .24), (.3, .32), (.26, .46), (.12, .52)], 20)
    for z in (-1.3, -2.55):
        hoop(g, "Iron", (0, 0, z), Z, .4, .58, .12, 20, .03)
    rev(g, "Bronze", (0, 0, -2.85), Z, [(.5, 0), (.62, .08), (.62, .22), (.4, .3)], 20)
    for i in range(6):
        a = 2 * PI * i / 6
        tube(g, "Iron", [(.52 * math.cos(a), .52 * math.sin(a), -2.6), (.6 * math.cos(a), .6 * math.sin(a), -1.92), (.52 * math.cos(a), .52 * math.sin(a), -1.28)], .045, 7)
    hoop(g, "Iron", (0, 0, -1.92), Z, .53, .62, .07, 20, .02)
    rev(g, "Glow", (0, 0, -2.58), Z, [(.3, 0), (.42, .2), (.45, .65), (.38, 1.1), (.3, 1.28)], 16)
    flame(g, 0, -.0, -2.5, .95, .3, 1)


def pipe_lamp(g):
    """천장 관(반지름 2.2, 가운데 z = 0)을 감싼 띠에 매단 갇힌 등"""
    hoop(g, "Iron", (0, 0, 0), X, 2.18, 2.42, .8, 32, .06)
    for a in (-1, 1):
        bx(g, "Iron", 0, a * 2.55, -.25, .7, .5, .5, .05)
        bolt(g, (0, a * 2.62, -.25), (0, 0, -1), .14, .14, "Steel")
    rev(g, "Iron", (0, 0, -2.3), (0, 0, -1), [(.5, 0), (.5, .3), (1.15, .5), (1.2, .85), (1.05, .9)], 24)
    rev(g, "Glow", (0, 0, -3.1), (0, 0, -1), [(.72, 0), (.86, .5), (.7, 1.0), (.36, 1.3), (.1, 1.38)], 18)
    for i in range(6):
        a = 2 * PI * i / 6
        c, s = math.cos(a), math.sin(a)
        tube(g, "Iron", curve([(1.08 * c, 1.08 * s, -3.1), (1.12 * c, 1.12 * s, -3.7), (.86 * c, .86 * s, -4.3), (.2 * c, .2 * s, -4.68)], 4), .07, 7)
    hoop(g, "Iron", (0, 0, -3.72), Z, 1.05, 1.18, .12, 24, .03)
    rev(g, "Iron", (0, 0, -4.55), (0, 0, -1), [(.3, 0), (.3, .14), (.12, .26)], 12)


# ---------------------------------------------------------------- 관
def flange(g, p, ax, r, m, seg=24, leak=False):
    """이음 테: 마주 본 판 둘 + 사이 패킹 + 볼트 여덟 + 목"""
    p, z = V(p), V(ax).normalized()
    f, w = r * 1.2 + .2, .16 + r * .07
    rev(g, m, p - z * (w * 2.1), z, [(r + .02, 0), (r + .16, w * .4), (r + .16, w * 1.0), (f - .06, w * 1.02), (f, w * 1.16), (f, w * 1.94), (r, w * 1.95)], seg)
    rev(g, m, p + z * (w * 2.1), -z, [(r + .02, 0), (r + .16, w * .4), (r + .16, w * 1.0), (f - .06, w * 1.02), (f, w * 1.16), (f, w * 1.94), (r, w * 1.95)], seg)
    rev(g, "Rust" if leak else "Soot", p - z * w * .2, z, [(f - .14, 0), (f - .14, w * .4)], seg)
    x, y, _ = basis(z)
    b = .08 + r * .035
    for k in range(8):
        a = PI * (k + .5) / 4
        c = p + (x * math.cos(a) + y * math.sin(a)) * (r + .16 + f) / 2
        rev(g, "Steel", c - z * w * 1.5, z, [(b, 0), (b * 1.25, .02), (b * 1.25, w * .5), (b * .6, w * .5), (b * .6, w * 2.5), (b * 1.25, w * 2.5), (b * 1.25, w * 3)], 6, a)


def rose(g, p, ax, r, m="Iron"):
    """벽 끝 마감판: 관이 벽으로 들어가는 자리의 두 단 테와 볼트. ax = 벽에서 나오는 쪽"""
    f = r * 1.42 + .3
    z = V(ax).normalized()
    rev(g, m, V(p) - z * .3, z, [(f, 0), (f, .46), (f - .08, .54), (r + .42, .56), (r + .34, .82), (r + .12, .95), (r + .02, .97)], 28)
    x, y, _ = basis(z)
    for k in range(8):
        a = PI * k / 4 + .2
        bolt(g, V(p) + (x * math.cos(a) + y * math.sin(a)) * (r + .42 + f) / 2 + z * .22, z, .12 + r * .03, .16, "Steel")


def RB(p):
    return V((-p[0], p[2], p[1]))


def run(g, pts, r, m, flanges=(), ends=(1, 1), bend=None, seg=24, seed=0, cut=1.8):
    """관 한 줄. pts = 로블록스 자리(원점을 뺀)의 꺾은선: 처음·끝은 벽면. ends 1 = 벽 속으로 cut 만큼 더 들어가고 마감판, 0 = 다른 관 속에서 끝남
    flanges = 토막 번호와 그 토막에서의 거리 [(i, d)…]. bend = 모퉁이 반지름(기본 r + 2.4, 벽 앞 짧은 토막은 r + 1.1)"""
    q = [RB(p) for p in pts]
    if ends[0]:
        rose(g, q[0], q[1] - q[0], r)
        q[0] = q[0] - (q[1] - q[0]).normalized() * cut
    if ends[1]:
        rose(g, q[-1], q[-2] - q[-1], r)
        q[-1] = q[-1] - (q[-2] - q[-1]).normalized() * cut
    legs = [(b - a) for a, b in zip(q, q[1:])]
    rnd = random.Random(seed)
    cur = q[0]
    for i, d in enumerate(legs):
        u, full = d.normalized(), d.length
        stop = q[i + 1]
        if i + 1 < len(legs):
            w = legs[i + 1].normalized()
            k = bend or min(r + 2.4, d.length - .5 if i == 0 else 99, legs[i + 1].length - .5 if i + 2 == len(legs) else 99)
            stop = q[i + 1] - u * k
        tube(g, m, [cur, stop], r, seg)
        ln = (stop - cur).length
        base = cur
        for j, at in enumerate([v for n, v in flanges if n == i]):                             # 토막 처음(벽면·모퉁이 꼭짓점)에서 잰 거리
            p = q[i] + u * (at + (cut if i == 0 and ends[0] else 0))
            flange(g, p, u, r, m)
            a = rnd.uniform(3.6, 5.6)
            rust(g, p + u * (1.6 + r * .3), u, r, a, 2.2 + r * .5, .5, j + seed)
            rust(g, p - u * (1.2 + r * .3), u, r, a + 1.2, 1.4 + r * .3, .34, j + seed + 50)
        for j in range(int(ln // 17)):                                                          # 이음 사이의 리벳 줄(세로 이음매)과 얼룩
            c = base + u * (8 + 17 * j)
            rust(g, c + u * rnd.uniform(-3, 3), u, r, rnd.uniform(0, 6.28), rnd.uniform(2.5, 6), rnd.uniform(.25, .6), j * 7 + seed)
        if i + 1 < len(legs):                                                                    # 엘보: 양 끝에 목 테
            c = stop + w * k
            n = 10
            arc = [c - w * k * math.cos(PI / 2 * t / n) + u * k * math.sin(PI / 2 * t / n) for t in range(n + 1)]
            tube(g, m, arc, r + .05, seg, False, u.cross(w))
            for p, ax in ((stop, u), (arc[-1], w)):
                if (p - q[0]).length > 2.2 + r * .3 and (p - q[-1]).length > 2.2 + r * .3 or not (i == 0 or i + 2 == len(legs)):
                    flange(g, p, ax, r, m)
                else:
                    hoop(g, m, p, ax, r - .05, r + .28, .5, seg, .08)
            cur = arc[-1]


def strap(g, p, ax, r, foot, m="Iron", w=.7):
    """관을 붙드는 띠와 받침 팔. foot = 벽·천장에 닿는 자리(블렌더 좌표)"""
    p, foot = V(p), V(foot)
    hoop(g, m, p, ax, r - .02, r + .16, w, 28, .04)
    d = (foot - p)
    u = d.normalized()
    side = V(ax).normalized().cross(u)
    for s in (-1, 1):
        a = p + side * s * (r + .28)
        bead(g, m, p + side * s * (r * .72 + .1) + u * (r * .72), foot + side * s * (r * .72 + .1), .13, 8)
        rivet(g, a - side * s * .14, side * s, .16, "Steel")
    M = Matrix((side, V(ax).normalized(), -u)).transposed().to_4x4()
    L.transformed(g, T(foot) @ M, lambda t: (bx(t, m, 0, 0, -.2, 2 * r * .72 + 1.3, w + .5, .45, .05), [bolt(t, (s * (r * .72 + .42), e * (w * .5), .24), Z, .13, .14, "Steel") for s in (-1, 1) for e in (-.5, .5)]))


def nozzle(g, p, d, r, ln):
    """관 옆구리의 증기 주둥이: 안장·목·벌어진 입"""
    p, d = V(p), V(d).normalized()
    rev(g, "Bronze", p + d * (r - .35), d, [(1.25, 0), (1.25, .5), (1.0, .62), (.72, .7), (.66, ln - .6), (.8, ln - .5), (.8, ln - .3), (.7, ln - .24), (1.12, ln + .3), (1.16, ln + .42), (1.02, ln + .44), (.6, ln - .1)], 20)
    rev(g, "Soot", p + d * (r + ln - .32), d, [(.62, 0), (.62, .06)], 16)
    x, y, _ = basis(d)
    for k in range(6):
        a = PI * k / 3
        bolt(g, p + d * (r + .12) + (x * math.cos(a) + y * math.sin(a)) * 1.0, d, .11, .13, "Steel")


def gauge(g, p, d, s=1.0, needle=.7):
    """압력계: 짧은 목, 놋쇠 테, 흰 판, 눈금과 바늘. p = 목이 붙는 자리, d = 눈금판이 보는 쪽. 목은 위로 선다"""
    p, d = V(p), V(d).normalized()
    side = Z.cross(d)
    rev(g, "Brass", p - Z * .1, Z, [(.16 * s, 0), (.16 * s, .4 * s), (.3 * s, .44 * s), (.3 * s, .66 * s), (.14 * s, .7 * s), (.14 * s, 1.0 * s)], 12)
    c = p + Z * 1.75 * s
    rev(g, "Brass", c - d * .3 * s, d, [(.6 * s, 0), (.86 * s, .1 * s), (.9 * s, .5 * s), (.8 * s, .56 * s), (.76 * s, .42 * s)], 28)
    rev(g, "Parchment", c + d * .1 * s, d, [(.8 * s, 0), (.8 * s, .06 * s)], 28)
    for i in range(9):
        a = -PI * .75 + 1.5 * PI * i / 8
        u = side * math.sin(a) + Z * math.cos(a)
        bead(g, "Soot" if i < 7 else "ValveRed", c + d * .17 * s + u * .56 * s, c + d * .17 * s + u * .7 * s, .025 * s, 5)
    u = side * math.sin(needle) + Z * math.cos(needle)
    tube(g, "ValveRed", [c + d * .2 * s - u * .16 * s, c + d * .2 * s + u * .6 * s], [.05 * s, .015 * s], 6)
    rev(g, "Brass", c + d * .16 * s, d, [(.09 * s, 0), (.07 * s, .1 * s)], 10)


def handwheel(g, c, d, r, spokes=5, m="ValveRed", tilt=.2, t=None):
    """바퀴 손잡이: 굵은 테, 휜 살, 가운데 꼭지와 너트. c = 테 가운데, d = 보는 쪽"""
    t = t or r * .1
    c, d = V(c), V(d).normalized()
    x, y, _ = basis(d)
    n = 48
    tube(g, m, [c + (x * math.cos(2 * PI * i / n) + y * math.sin(2 * PI * i / n)) * r for i in range(n)], [t * (1.0 + .1 * math.cos(2 * PI * i / n * 12)) for i in range(n)], 10, True, d)
    for i in range(spokes):
        a = tilt + 2 * PI * i / spokes
        u, v = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
        tube(g, m, curve([c - d * t * 1.6 + u * r * .12, c - d * t * 1.7 + u * r * .4 + v * r * .07, c - d * t * .6 + u * r * .75 + v * r * .06, c + u * r], 4), [t * .85, t * .8, t * .72, t * .66, t * .62, t * .6, t * .6, t * .6, t * .6, t * .6, t * .62, t * .7, t * .8], 9)
    rev(g, m, c - d * t * 3, d, [(r * .15, 0), (r * .19, t * .6), (r * .19, t * 3), (r * .14, t * 3.7)], 20)
    rev(g, "Steel", c + d * t * .6, d, [(r * .1, 0), (r * .1, t * 1.5), (r * .075, t * 1.8)], 6)


# ---- 관 길: 섬 좌표. (줄, 반지름, 높이, 재질). 바닥 -84, 천장 -60
PIPE_AT = {"Lung": (-1120, -84, -2720), "Duct": (-890, -84, -2910)}
ROWS = ((2.3, -80.7, "Iron"), (2.8, -74.3, "Copper"), (2.4, -67.9, "Iron"), (1.45, -62.8, "Lead"))
# 바깥 줄: 배수로 쪽 북벽에서 나와 → 서쪽으로 → 서벽 따라 남쪽 → 셋째 토막 북벽 따라 서쪽 → 묘 문 앞 북벽 속으로
# 안쪽 줄: 첫 토막 남벽에서 나와 → 서쪽 → (안 모퉁이) 동벽 따라 남쪽 → 셋째 토막 남벽 따라 서쪽 → 우리 가는 길 앞 남벽 속으로


def lung(g, side, i):
    r, y, m = ROWS[i]
    o = r + .95
    ox, oy, oz = PIPE_AT["Lung"]
    P = lambda *p: [(a - ox, b - oy, c - oz) for a, b, c in p]
    s = (0, 1.4, -.8, .5)[i]                                                                    # 줄마다 이음 자리를 어긋나게
    if side == "Out":
        x0, x1 = -1053.4, -1187
        pts = P((x0, y, -2824), (x0, y, -2824 + o), (-1132 + o, y, -2824 + o), (-1132 + o, y, -2642 + o), (x1, y, -2642 + o), (x1, y, -2642))
        fl = [(1, d + s) for d in (18, 43)] + [(2, d + s * 2) for d in (21, 41, 62, 83, 103, 124, 145, 165)] + [(3, d + s) for d in (17, 37)]
        noz = [((-1086, -2824 + o), (0, 1)), *(((-1132 + o, z), (1, 0)) for z in (-2768, -2728, -2682)), ((-1160, -2642 + o), (0, 1))]
        racks = [((x, -2824), (0, 1)) for x in (-1072, -1100)] + [((-1132, z), (1, 0)) for z in (-2796, -2752, -2708, -2662)] + [((x, -2642), (0, 1)) for x in (-1150, -1174)]
    else:
        x0, x1 = -1053.4, -1166.6
        pts = P((x0, y, -2800), (x0, y, -2800 - o), (-1108 - o, y, -2800 - o), (-1108 - o, y, -2618 - o), (x1, y, -2618 - o), (x1, y, -2618))
        fl = [(1, d + s) for d in (18, 38)] + [(2, d + s * 2) for d in (22, 43, 64, 85, 107, 128, 149, 170)] + [(3, d + s) for d in (20,)]
        noz = [((-1086, -2800 - o), (0, -1)), *(((-1108 - o, z), (-1, 0)) for z in (-2768, -2728, -2682)), ((-1160, -2618 - o), (0, -1))]
        racks = [((x, -2800), (0, -1)) for x in (-1072, -1098)] + [((-1108, z), (-1, 0)) for z in (-2784, -2744, -2704, -2650)] + [((-1144, -2618), (0, -1))]
    run(g, pts, r, m, fl, seed=i * 9 + (side == "Out"))
    if i == 1:
        for (x, z), (dx, dz) in noz:
            nozzle(g, RB(P((x, y, z))[0]), RB((dx, -.28, dz)), r, 1.5)
        if side == "In":
            for x, z, d in ((-1108 - o, -2800, (-1, 0, 0)), (-1108 - o, -2660, (-1, 0, 0))):
                gauge(g, RB(P((x - .6, y + r - .2, z))[0]), RB(d), .8, .9)
    for (x, z), (dx, dz) in racks:                                                              # 받침: 벽에서 나온 팔과 띠
        a = RB(P((x + dx * o, y, z + dz * o))[0])
        strap(g, a, RB((abs(dz), 0, abs(dx))), r, RB(P((x, y, z))[0]))
    if i == 2 and side == "Out":                                                                 # 새는 이음 하나: 패킹이 삭았다
        rust(g, RB(P((-1132 + o, y, -2824 + o + 62.6 - 1.6))[0]), RB((0, 0, 1)), r, 4.6, 5, .8, 77)


def lung_top(g):
    """천장 가운데 관: 첫 토막 천장에서 내려와 길을 따라 굽이쳐 셋째 토막 천장으로"""
    ox, oy, oz = PIPE_AT["Lung"]
    r, y = 2.2, -63.2
    pts = [(a - ox, b - oy, c - oz) for a, b, c in ((-1052, -60, -2812), (-1052, y, -2812), (-1120, y, -2812), (-1120, y, -2630), (-1187, y, -2630), (-1187, -60, -2630))]
    run(g, pts, r, "Bronze", [(1, d) for d in (20, 44)] + [(2, d) for d in (16, 40, 64, 88, 112, 136, 160)] + [(3, d) for d in (17, 38)], seed=31)
    for x, z, a in ((-1064, -2812, X), (-1098, -2812, X), (-1120, -2776, Y), (-1120, -2738, Y), (-1120, -2694, Y), (-1120, -2644, Y), (-1150, -2630, X), (-1174, -2630, X)):
        strap(g, RB((x - ox, y - oy, z - oz)), a, r, RB((x - ox, -60 - oy, z - oz)))


# 배수로: 동서로 방을 건너는 굵은 관 다섯(양 끝은 벽 속) — (z, 높이, 반지름, 재질, 이음 자리), 거기서 내려와 둑 밑으로 들어가는 관 여섯 — (x, z, 반지름)
DUCTS = ((-3012, -50, 2.8, "Iron"), (-2957, -47, 4.0, "Copper"), (-2906, -52, 2.4, "Lead"), (-2866, -48, 3.4, "Iron"), (-2811.6, -50, 2.4, "Copper"))
DROPS = {-3012: ((-940, 2.1), (-842, 2.1)), -2957: ((-1000, 2.7), (-790, 2.7)), -2866: ((-1022, 2.5), (-764, 2.5))}


def duct_run(g, i):
    z, y, r, m = DUCTS[i]
    ox, oy, oz = PIPE_AT["Duct"]
    rb = lambda a, b, c: RB((a - ox, b - oy, c - oz))
    drops = DROPS.get(z, ())
    run(g, [(-1040 - ox, y - oy, z - oz), (-740 - ox, y - oy, z - oz)], r, m, [(0, d + i * 3.1) for d in (16, 42, 66, 90, 114, 138, 162, 186, 210, 234, 258, 280) if all(abs(-1040 + d + i * 3.1 - x) > 6 for x, _ in drops)], seed=i + 40)
    for x in (-1012, -972, -926, -880, -834, -776):                                             # 천장에서 내린 매달이
        if all(abs(x + i * 2 - a) > 5 for a, _ in drops):
            strap(g, rb(x + i * 2, y, z), X, r, rb(x + i * 2, -40, z), w=.9)
    for x, q in drops:                                                                          # T 이음(안장) → 줄임 이음 → 곧은 관 → 바닥 판
        rev(g, m, rb(x, y, z), (0, 0, -1), [(q + .7, 0), (q + .7, r + .5), (q + .55, r + .7)], 24)
        flange(g, rb(x, y - r - 1.1, z), Z, q + .35, m)
        rev(g, m, rb(x, y - r - 1.2, z), (0, 0, -1), [(q + .35, 0), (q + .35, .6), (q, 2.6), (q, 3.2)], 24)
        tube(g, m, [rb(x, y - r - 3.8, z), rb(x, -85, z)], q, 24)
        for h in (-58, -71):
            flange(g, rb(x, h, z), Z, q, m)
            rust(g, rb(x, h - 2.2, z), Z, q, 4.4 + x % 2, 3.6, .5, int(x) % 90)
        rose(g, rb(x, -83.7, z), Z, q)
        o = [(1.75 * q * math.cos(PI / 4 * k + PI / 8), 1.75 * q * math.sin(PI / 4 * k + PI / 8)) for k in range(8)]
        c = rb(x, -84, z)
        loft(g, "Slate", [[c + V((a * e, b * e, h)) for a, b in o] for e, h in ((1.1, -.5), (1.1, .2), (1.02, .3))])
        south = V((0, 1 if z < -2900 else -1, 0))
        gauge(g, rb(x, -77.4, z) + south * (q + .3), south, 1.0, .5 + (x % 5) * .3)
        rev(g, "Brass", rb(x, -77.4, z), south, [(.3, 0), (.3, q + .42)], 12)
        rev(g, m, rb(x, -80.6, z), south, [(1.0, 0), (1.0, q + .3), (.6, q + .5), (.45, q + 1.1), (.24, q + 1.2), (.2, q + 2.0)], 16)
        handwheel(g, rb(x, -80.6, z) + south * (q + 1.9), south, 1.25, 5, "ValveRed", x % 1.2)


def valve(g, n):
    """수문 밸브: 바닥에서 올라와 밸브를 지나 다시 바닥으로 들어가는 관, 청동 몸통, 지름 5.6 의 붉은 바퀴(가운데 높이 4.2), 위에 로마 숫자 명판"""
    r, h, w = 1.05, 4.2, 5.4
    for s in (-1, 1):
        run(g, [(s * w, -.3, 0), (s * w, h, 0), (s * 1.6, h, 0)], r, "Iron", (), (1, 0), 2.1, 24, s + 5, .4)
        flange(g, (s * 2.3, 0, h), X, r, "Iron")
        rust(g, (s * w, 0, 1.5), Z, r, 4.7, 2.0, .5, s + 3)
        o = [(s * w + 2.0 * math.cos(PI / 4 * k + PI / 8), 2.0 * math.sin(PI / 4 * k + PI / 8)) for k in range(8)]
        loft(g, "Slate", [[(s * w + (a - s * w) * e, b * e, z) for a, b in o] for e, z in ((1.05, -.6), (1.05, -.42), (1, -.32))])
    rev(g, "Bronze", (-2.1, 0, h), X, [(1.1, 0), (1.18, .3), (1.5, .8), (1.78, 1.4), (1.86, 2.1), (1.78, 2.8), (1.5, 3.4), (1.18, 3.9), (1.1, 4.2)], 28)
    for x in (-.9, .9):
        hoop(g, "Bronze", (x, 0, h), X, 1.6, 1.94, .2, 28, .05)
    rev(g, "Bronze", (0, -1.2, h), (0, -1, 0), [(1.45, 0), (1.45, .6), (1.72, .62), (1.72, .9), (1.6, .96), (1.2, 1.0), (.86, 1.3), (.72, 1.8), (.72, 2.0), (.5, 2.04)], 28)
    for k in range(8):                                                                           # 뚜껑 볼트
        a = PI / 4 * k + PI / 8
        bolt(g, (1.46 * math.cos(a), -2.1, h + 1.46 * math.sin(a)), (0, -1, 0), .15, .17, "Steel")
    rev(g, "Brass", (0, -3.1, h), (0, -1, 0), [(.56, 0), (.56, .4), (.44, .5)], 6)               # 패킹 너트
    rev(g, "Steel", (0, -3.4, h), (0, -1, 0), [(.25 if i % 2 else .31, i * .075) for i in range(20)] + [(.24, 1.6)], 14)              # 나사 축
    handwheel(g, (0, -4.6, h), (0, -1, 0), 2.62, 5, "ValveRed", PI / 2, .25)
    # 명판: 귀 달린 판(타불라 안사타)과 돋을새김 숫자
    for s in (-1, 1):
        bead(g, "Iron", (s * 1.15, -.2, h + 1.3), (s * 1.15, -.55, h + 3.7), .13, 10)
    M = T((0, -.7, h + 4.3)) @ ROT(-.12, 4, "X")

    def tab(t):
        plate(t, "Bronze", [(-1.9, -1.05), (1.9, -1.05), (1.9, 1.05), (-1.9, 1.05)], -.14, .14, .06, True)
        for s in (-1, 1):
            q = [(1.8, 0), (2.75, -.72), (2.75, .72)]
            plate(t, "Bronze", [(s * a, b) for a, b in (q if s > 0 else q[::-1])], -.12, .12, .05, True)
            bolt(t, (s * 2.42, -.12, 0), (0, -1, 0), .13, .12, "Steel")
            bx(t, "Brass", 0, -.16, s * .88 - .06, 3.6, .1, .12, .02)
            bx(t, "Brass", s * 1.74, -.16, -.94, .12, .1, 1.88, .02)
        for i in range(n):
            x = (i - (n - 1) / 2) * .84
            bx(t, "Gold", x, -.2, -.66, .3, .22, 1.32, .05)
            for z in (-.7, .54):
                bx(t, "Gold", x, -.2, z, .62, .24, .16, .04)
    L.transformed(g, M, tab)
    gauge(g, (-3.7, 0, h + r - .05), (0, -1, 0), .75, .4 + n * .3)


# ---------------------------------------------------------------- 검
def gladius(g):
    """돌단에 꽂힌 거대한 글라디우스. 단 지름 18, 높이 3 · 검 전체가 한 축(5도 기울음), 칼머리 끝 높이 23. 불씨는 칼이 꽂힌 틈 속에만"""
    q = random.Random(4)
    for j, (r, z0, z1, n) in enumerate(((9.2, -.6, 1.0, 14), (6.9, .9, 2.0, 11))):              # 단 둘: 부채꼴 다듬돌을 둘러 맞췄다
        for i in range(n):
            a0, a1 = 2 * PI * (i + .012) / n + j * .2, 2 * PI * (i + .988) / n + j * .2
            k, e = r * q.uniform(.985, 1.01), q.uniform(-.05, .05)
            am, r1 = (a0 + a1) / 2, r - 3.2
            o = [(r1 * math.cos(a0), r1 * math.sin(a0)), (k * math.cos(a0), k * math.sin(a0)), (k * 1.012 * math.cos(am), k * 1.012 * math.sin(am)), (k * math.cos(a1), k * math.sin(a1)), (r1 * math.cos(a1), r1 * math.sin(a1))]
            cx, cy = sum(p[0] for p in o) / 5, sum(p[1] for p in o) / 5
            f = lambda s, z: [(cx + (a - cx) * s, cy + (b - cy) * s, z) for a, b in o]
            loft(g, STONES[(i * 3 + j) % 4], [f(1, z0), f(1, z1 + e - .1), f(.95, z1 + e)])
    rev(g, "Basalt", (0, 0, 1.6), Z, [(4.6, 0), (4.6, .55)], 16)                                 # 틈 속 어두운 바닥
    rev(g, "Coal", (0, 0, 2.12), Z, [(3.3, 0), (3.3, .1), (1.0, .2)], 14)                       # 그 위에 고인 잔불
    out = [(4.9 * k * math.cos(2 * PI * i / 14), 4.9 * k * math.sin(2 * PI * i / 14)) for i, k in ((i, q.uniform(.94, 1.05)) for i in range(14))]
    cut = ((0, 3), (3, 5), (5, 8), (8, 10), (10, 12), (12, 14))                                  # 칼이 꽂히며 여섯 조각으로 갈라진 윗돌
    for i, (a, b) in enumerate(cut):
        rim = [out[k % 14] for k in range(a, b + 1)]
        m = V((sum(p[0] for p in rim), sum(p[1] for p in rim), 0)).normalized()
        inner = [V((p[0], p[1], 0)).normalized() * (1.15 + .5 * ((k * 3 + i) % 3) / 2) for k, p in ((0, rim[-1]), (1, rim[0]))]
        side = Z.cross(m)
        o = [V((*p, 0)) for p in rim] + inner
        c = sum(o, V()) / len(o)
        push = m * (.06 + .05 * (i % 3))
        o = [c + (v - c) * .955 + push for v in o]
        tilt = ROT((-1 if i % 2 else 1) * .025, 4, side) @ ROT(.05 + .02 * (i % 3), 4, m.cross(Z) * -1)
        lift = .12 * (i % 3)
        ring = lambda s, z: [V((0, 0, 2.0 + lift)) + tilt @ (c + (v - c) * s + Z * z) for v in o]
        loft(g, ("SlateLight", "Slate", "BasaltLight")[i % 3], [ring(1, -.15), ring(1, .95), ring(.94, 1.08)])
    for x, y, w in ((2.0, -5.4, .7), (-3.1, -5.0, .5), (5.6, 1.6, .6), (-5.2, 2.4, .8), (-1.0, 5.6, .55), (3.4, 4.6, .4), (.4, -6.2, .35)):   # 튀어 나온 돌조각
        fr(g, STONES[int(w * 10) % 4], x, y, 1.96, w, w * .8, w * .6, w * .6, w * .5, .04, 0, x * y)

    def sword(t):                                                                                # z = 0 이 돌에 박힌 자리
        zs = [-1.6, 0, .8, 1.5, 1.75, 2.0, 2.8, 4.0, 5.2, 5.5, 5.75, 6.6, 7.4, 7.65, 7.9, 9.0, 10.4, 11.4, 12.0]
        nick = {1.75: (.3, 0), 5.5: (0, .24), 7.65: (.36, .05), 2.8: (0, .06)}
        base = lambda z: 1.5 + .17 * math.cos((z - 1) / 11 * 2 * PI)                              # 잎 꼴: 허리가 살짝 잘록하다
        ring = []
        for z in zs:
            w, (l, r_) = base(z), nick.get(z, (0, 0))
            ring.append([(-w + l, 0, z), (-w + .34 + l * .6, -.17, z), (-.16, -.44, z), (.16, -.44, z), (w - .34 - r_ * .6, -.17, z), (w - r_, 0, z), (w - .34 - r_ * .6, .17, z), (.16, .44, z), (-.16, .44, z), (-w + .34 + l * .6, .17, z)])
        loft(t, "Silver", ring)
        for f in (-1, 1):                                                                         # 물결 단조 무늬: 능선과 날 사이에 겹겹의 물결 줄
            for s in (-1, 1):
                for j, (u, amp, ph) in enumerate(((.74, .1, 0), (.95, .085, .5))):
                    p = []
                    for i in range(61):
                        z = .1 + 11.6 * i / 60
                        x = u + amp * math.sin(z * 3.1 + ph) + amp * .5 * math.sin(z * 7.3 + ph * 2)
                        w = base(z)
                        y = .44 - (x - .16) / (w - .34 - .16) * .27                               # 날 면 위
                        p.append((s * x, f * (y - .004), z))
                    tube(t, "Steel", p, (.022, .034)[j % 2], 5)
            bead(t, "Steel", (0, f * .44, .2), (0, f * .44, 11.8), .075, 8)                      # 가운데 능선
            for z, a in ((3.3, .3), (9.4, .22)):                                       # 칼자국
                tube(t, "Steel", [(-.9, f * .27, z - a), (-.3, f * .4, z - a * .3), (.5, f * .37, z + a * .6)], [.01, .026, .01], 5)
        # 코등이: 청동 판 + 나무 반구
        o = lambda k, z, y=1.0: [(k * 2.75 * math.cos(2 * PI * i / 28), k * y * 1.25 * math.sin(2 * PI * i / 28), z) for i in range(28)]
        loft(t, "Bronze", [o(.98, 11.6), o(1.03, 11.7), o(1.03, 11.95), o(1.0, 12.05)])
        loft(t, "WoodDark", [o(1.0, 12.04), o(1.0, 12.3), o(.9, 12.9), o(.66, 13.4), o(.4, 13.62)])
        loft(t, "Bronze", [o(.42, 13.55, 1.1), o(.44, 13.62, 1.1), o(.44, 13.8, 1.1), o(.4, 13.86, 1.1)])
        for i in range(10):
            a = 2 * PI * (i + .5) / 10
            rivet(t, (2.8 * math.cos(a), 1.27 * math.sin(a), 11.82), (math.cos(a), math.sin(a) * 2, 0), .1, "Brass")
        # 자루: 손가락 홈 넷
        z0, ln = 13.8, 5.0
        prof = [(z0 + ln * i / 40, .7 + .16 * abs(math.sin(PI * 4 * i / 40)) ** .6 * (1 if 0 < i < 40 else 0) + (.1 if i in (0, 40) else 0)) for i in range(41)]
        loft(t, "WoodLight", [[(r * 1.05 * math.cos(2 * PI * k / 16), r * .92 * math.sin(2 * PI * k / 16), z) for k in range(16)] for z, r in prof])
        for i in range(1, 4):
            hoop(t, "Brass", (0, 0, z0 + ln * i / 4), Z, .55, .79, .12, 20, .03)
        for f in (-1, 1):
            for i in range(4):
                rivet(t, (0, f * .76, z0 + ln * (i + .5) / 4), (0, f, 0), .1, "Brass")
        # 칼머리: 받침 고리, 둥근 머리, 슴베 못
        rev(t, "Bronze", (0, 0, z0 + ln - .02), Z, [(.86, 0), (1.0, .1), (1.0, .3), (.84, .4)], 24)
        ball(t, "WoodDark", (0, 0, z0 + ln + 1.45), 1.4, 24, (1.12, .95, .86))
        hoop(t, "Bronze", (0, 0, z0 + ln + 1.45), Z, 1.3, 1.56, .2, 32, .05)
        rev(t, "Bronze", (0, 0, z0 + ln + 2.5), Z, [(.5, 0), (.52, .14), (.3, .24), (.26, .4), (.16, .52)], 16)
    L.transformed(g, T((0, 0, 2.2)) @ ROT(.0, 4, "Z") @ ROT(math.radians(5), 4, "Y"), sword)


# ---------------------------------------------------------------- 물통
def quench(g):
    """식힘통 24 × 14: 다듬돌 두 단과 덮개돌(테), 이 빠진 모서리, 물때, 물은 테두리에서 .85 아래. 높이 5"""
    q = random.Random(9)
    W, D, t, top = 12.0, 7.0, 1.9, 5.0

    def course(ax, at, a0, a1, z0, z1, cut):
        for i, (u0, u1) in enumerate(zip(cut, cut[1:])):
            w = (u1 - u0) * (a1 - a0) - .06
            c = a0 + (u0 + u1) / 2 * (a1 - a0)
            e = q.uniform(-.05, .05)
            m = STONES[(i * 3 + int(z0 * 2) + int(at)) % 4]
            bx(g, m, *((c, at + e, z0) if ax == "x" else (at + e, c, z0)), *((w, t) if ax == "x" else (t, w)), z1 - z0 - .05, .13)
    for s in (-1, 1):
        for z0, z1, a, b in ((-.5, 2.1, (0, .19, .4, .58, .8, 1), (0, .45, 1)), (2.1, 4.2, (0, .12, .31, .52, .7, .9, 1), (0, .3, .72, 1))):
            course("x", s * (D - t / 2), -W, W, z0, z1, a)
            course("y", s * (W - t / 2), -D + t, D - t, z0, z1, b)
    k = t / 2 + .15                                                                               # 덮개돌: 조금 내민 테
    for s in (-1, 1):
        c = (-W - .1, -7.4, -2.6, 2.3, 7.0, W + .1)
        for i, (a, b) in enumerate(zip(c, c[1:])):
            if s < 0 and i == 4:                                                                  # 앞 오른쪽 귀가 깨져 나갔다
                o = [(a + .03, -D - .2), (b - 2.3, -D - .2), (b - 1.6, -D + .5), (b - .5, -D + .9), (b, -D + 1.4), (b, -D + t), (a + .03, -D + t)]
                cx, cy = sum(p[0] for p in o) / 7, sum(p[1] for p in o) / 7
                loft(g, "SlateLight", [[(cx + (u - cx) * f, cy + (v - cy) * f, z) for u, v in o] for f, z in ((1, 4.18), (1, 4.86), (.965, 4.97))])
                continue
            bx(g, ("SlateLight", "Slate")[(i + (s > 0)) % 2], (a + b) / 2, s * (D - k + .15), 4.16, b - a - .05, 2 * k, .84 + q.uniform(-.03, .03), .14)
        bx(g, "SlateLight", s * (W - k + .15), -1.7, 4.16, 2 * k, (D - t) * 2 * .62 - .3, .84, .14)
        bx(g, "Slate", s * (W - k + .15), 3.3, 4.16, 2 * k, 3.5, .82, .14)
    iw, idd = W - t - .1, D - t - .1
    bx(g, "Soot", 0, 0, .5, iw * 2 + .4, idd * 2 + .4, 1.6, 0)
    bx(g, "HotWater", 0, 0, 2.0, iw * 2 - .02, idd * 2 - .02, top - .85 - 2.0, 0)                # 물
    for s in (-1, 1):                                                                            # 안벽의 물때 띠: 줄었다 늘었다
        for i in range(12):
            u = (i + .5) / 12 * 2 - 1
            h = .24 + .14 * math.sin(i * 1.9)
            bx(g, "Scale", u * iw, s * (idd + .09), 4.12, iw / 6 - .01, .24, h, 0)
        for i in range(7):
            u = (i + .5) / 7 * 2 - 1
            bx(g, "Scale", s * (iw + .09), u * idd, 4.12, .24, idd * 2 / 7 - .01, .24 + .14 * math.sin(i * 2.3 + 1), 0)
    for x, w, z in ((-9.6, .5, 2.4), (-4.1, .34, 3.0), (1.4, .6, 2.0), (6.1, .4, 2.7)):        # 겉으로 흘러 굳은 물때
        o = [(-w, 0), (w, 0), (w * .7, -z * .5), (w * .24, -z), (-w * .3, -z * .8), (-w * .8, -z * .4)]
        plate(g, "Scale", [(x + a, 4.2 + b) for a, b in o][::-1], -D - .09, -D + .3, .03)
    for x, y, w, rz in ((10.6, -8.6, 1.3, .4), (12.6, -7.9, .8, 1.2), (11.9, -9.4, .5, .2)):   # 떨어진 귀 조각
        fr(g, "SlateLight", x, y, -.1, w, w * .8, w * .62, w * .7, w * .5, .05, .02, rz)
    for i in range(9):                                                                            # 발치 이끼와 젖은 자국
        x = -11 + 2.6 * i
        fr(g, "Garden" if i % 3 else "Verdigris", x, -D - .12, -.05, 1.1 + .5 * (i % 3), .3, .3 + .3 * (i % 2), .5, .1, .1, .08, 0)
    # 테에 걸쳐 둔 집게와 식은 쇠
    for s in (-1, 1):
        tube(g, "Iron", curve([(-6.2 + s * .55, -9.6, 5.9), (-6.2 + s * .4, -7.2, 5.32), (-6.2, -5.4, 4.95), (-6.2 - s * .42, -4.2, 4.6), (-6.2 - s * .1, -3.0, 4.0)], 5), .16, 9)
    rev(g, "Steel", (-6.2, -5.5, 5.22), (0, -.2, -1), [(.3, 0), (.34, .1), (.34, .5), (.26, .56)], 12)
    bx(g, "Rust", -6.2, -2.6, 3.5, 1.3, 2.0, .6, .08, rx=-.5)


# ---------------------------------------------------------------- 대장간
def rrect(w, d, c):
    """모서리를 깎은 네모 윤곽"""
    w, d = w / 2, d / 2
    return [(-w + c, -d), (w - c, -d), (w, -d + c), (w, d - c), (w - c, d), (-w + c, d), (-w, d - c), (-w, -d + c)]


def anvil(g):
    """거인의 모루 37 × 13, 높이 20: 나이테 굵은 그루터기 받침 · 발·허리·등·뿔 · 등 위의 달군 쇠"""
    q = random.Random(3)
    n = 26
    w = [q.uniform(.95, 1.05) for _ in range(n)]
    st = lambda k, z, e=1.0: [(14 * k * (1 + (w[i] - 1) * e) * math.cos(2 * PI * i / n), 10 * k * (1 + (w[i] - 1) * e) * math.sin(2 * PI * i / n), z) for i in range(n)]
    loft(g, "Wood", [st(1.08, -.5, 1.5), st(1.02, .8, 1.3), st(.97, 3.5), st(.96, 6.7), st(.93, 7.0)])
    for i in range(n):                                                                           # 껍질 골
        a = 2 * PI * (i + .5) / n
        tube(g, "WoodDark", [(14.1 * math.cos(a) * 1.03, 10.1 * math.sin(a) * 1.03, 0), (14 * math.cos(a) * .975, 10 * math.sin(a) * .975, 3), (14 * math.cos(a) * .96, 10 * math.sin(a) * .96, 6.6)], [.28, .2, .12], 6)
    for k in (.86, .72, .57):                                                                     # 나이테
        tube(g, "WoodDark", [V(p) + Z * .03 for p in st(k, 7.0, .6)], .07, 5, True, Z)
    for z in (1.7, 5.0):
        o = [st(k, h, .4) for k, h in ((.95, z), (1.045, z), (1.05, z + .1), (1.05, z + 1.1), (1.045, z + 1.2), (.95, z + 1.2))]
        loft(g, "Iron", o)
        for i in range(0, n, 2):
            a = 2 * PI * (i + .5) / n
            rivet(g, (14.68 * math.cos(a), 10.48 * math.sin(a), z + .6), (math.cos(a) * 10, math.sin(a) * 14, 0), .26, "Steel")
    lay = lambda *rows: [[(x0 + x, y, z) for x, y in rrect(wd, dp, c)] for x0, wd, dp, z, c in rows]
    loft(g, "Iron", lay((0, 23, 13, 6.95, .8), (0, 23, 13, 8.2, .8), (0, 21.5, 11.8, 8.9, 1.2), (0, 17.6, 9.8, 9.5, 1.6), (0, 14.6, 8.4, 10.3, 1.8), (0, 12.6, 7.4, 11.3, 1.8), (0, 12, 7.2, 12.3, 1.8), (0, 12.6, 7.4, 13.3, 1.8), (0, 14.2, 8, 14.1, 1.8), (0, 17, 9, 14.9, 1.8), (0, 19, 9.8, 15.6, 1.8)))
    # 머리: 뒤꿈치부터 뿔 끝까지 한 덩어리로 두드린 꼴(2026-12-24 사용자: "머리 부분을 그냥 몸통에 붙여놓은 것 같아"). 네모난 등이 턱에서 둥글게 바뀌고, 밑은 허리로 휘어 내려간다
    # (x, 반폭, 위, 밑, 네모진 정도, 밑의 좁아짐)
    head = ((-13, 5.7, 18.8, 17.2, 9, .92), (-12.7, 6.0, 19, 16.8, 9, .9), (-10, 6.0, 19, 15.9, 9, .84), (-7, 6.0, 19, 14.7, 8, .74), (-4, 6.0, 19, 13.4, 7, .64), (0, 6.0, 19, 12.7, 7, .58), (4, 6.0, 19, 12.6, 6, .56), (7, 6.0, 19, 12.8, 5.5, .6), (9.4, 5.95, 19, 13.1, 5, .68),
            (11.4, 5.85, 19, 13.4, 4.4, .78), (12.8, 5.65, 18.98, 13.6, 3.7, .88), (14.2, 5.3, 18.96, 13.85, 3.1, .95), (15.8, 4.75, 18.95, 14.25, 2.6, 1), (17.6, 3.95, 18.97, 14.9, 2.3, 1), (19.4, 3.05, 19.02, 15.75, 2.1, 1), (21, 2.15, 19.1, 16.75, 2, 1), (22.4, 1.25, 19.2, 17.8, 2, 1), (23.3, .6, 19.27, 18.6, 2, 1), (23.6, .2, 19.2, 18.95, 2, 1))
    rings, sg = [], lambda v, e: math.copysign(abs(v) ** e, v)
    for x, w_, hi, lo, sq, tp in head:
        ring = []
        for k in range(36):
            a = 2 * PI * (k + .5) / 36
            z = (hi + lo) / 2 + (hi - lo) / 2 * sg(math.sin(a), 2 / sq)
            ring.append((x, w_ * sg(math.cos(a), 2 / sq) * (tp + (1 - tp) * min(1, max(0, (z - lo) / max(.1, 16.4 - lo)))), z))
        rings.append(ring)
    loft(g, "Iron", rings)
    loft(g, "Steel", lay((-.5, 25.0, 12.1, 18.7, .5), (-.5, 25.3, 12.3, 18.95, .5), (-.5, 25.3, 12.3, 19.8, .5), (-.5, 24.9, 11.9, 20, .5)))
    bx(g, "Soot", -10.6, 2.4, 19.96, 1.5, 1.5, .07, 0)                                           # 네모 구멍·둥근 구멍
    rev(g, "Soot", (-10.4, -1.6, 19.97), Z, [(.55, 0), (.55, .06)], 16)
    for i, (x, y, a, ln) in enumerate(((-3, 3.9, .3, 2.6), (3.6, -4, -.5, 2.2), (6.6, 3.2, 1.1, 1.6), (-6.4, -3.7, .1, 3))):     # 망치 자국
        bx(g, "Lead", x, y, 19.97, ln, .12, .06, 0, rz=a)
    for s in (-1, 1):                                                                            # 옆면의 돋은 표: 화로와 불꽃
        plate(g, "Bronze", [(s * a, b) for a, b in ((-2.6, 16.2), (2.6, 16.2), (2.6, 18.2), (-2.6, 18.2))][::s], -6.26 if s < 0 else 5.8, -5.8 if s < 0 else 6.26, .06)
        blaze(g, "Brass", front(0, s * 6.26, 16.36, 0 if s < 0 else PI), .86, .1)
    # 달군 쇠막대: 가운데만 벌겋다
    M = T((-2.2, 0, 20.02)) @ ROT(.12, 4, "Z")
    L.transformed(g, M, lambda t: (bx(t, "Coal", 0, 0, 0, 6.4, 2.6, 1.0, .16), bx(t, "Iron", -5.4, 0, 0, 4.6, 2.5, .96, .16), bx(t, "Rust", 4.0, 0, 0, 1.7, 2.5, .9, .16)))
    for i in range(22):                                                                          # 튀어 식은 쇠비늘
        a = i * 2.4
        fr(g, "Rust" if i % 3 else "Soot", 15.4 * (1 + .012 * i) * math.cos(a), 11.2 * (1 + .014 * i) * math.sin(a), -.04, .5, .36, .12, .4, .3, rz=a)


def hammer(g):
    """거인의 망치: 여덟모 머리(폭 19)가 바닥의 한 면에 앉고, 자루(길이 38)는 45도로 +y 쪽 모루에 기댄다. 원점 = 머리 밑 바닥"""
    def body(t):                                                                                 # 자루 = z 축, 머리 가운데 = 원점
        oc = lambda k: [(5.4 * k * math.cos(PI / 4 * i + PI / 8), 5.4 * k * math.sin(PI / 4 * i + PI / 8)) for i in range(8)]
        rows = ((-9.8, .93), (-9.4, 1.0), (-7.4, 1.0), (-6.6, .9), (-3.4, .86), (-2.6, .95), (2.6, .95), (3.4, .86), (6.6, .9), (7.4, 1.0), (9.4, 1.0), (9.8, .93))
        loft(t, "Iron", [[(x, a, b) for a, b in oc(k)] for x, k in rows])
        for x in (-8.4, 8.4):
            loft(t, "Steel", [[(x + dx, a, b) for a, b in oc(k)] for dx, k in ((-1.5 if x < 0 else -.7, .98), (-1.46 if x < 0 else -.66, 1.03), (.66 if x < 0 else 1.46, 1.03), (.7 if x < 0 else 1.5, .98))])
        for e in (-1, 1):                                                                        # 때리는 면: 도드라진 가운데와 찍힌 자국
            loft(t, "Iron" if e < 0 else "Steel", [[(e * a_, b, c) for b, c in (oc(k) if e > 0 else oc(k)[::-1])] for a_, k in ((9.7, .8), (10.0, .78), (10.12, .74))])
            for i, (u, v, w) in enumerate(((1.6, 1.2, .5), (-1.9, .4, .7), (.3, -2.1, .45), (-.8, 2.3, .4), (2.3, -1.0, .35), (-2.2, -1.9, .4))):
                rev(t, "Lead", (e * 10.1, u, v), (e, 0, 0), [(w, 0), (w * .9, .04), (w * .6, .05)], 7, i)
        for x in (-5.0, 5.0):
            loft(t, "Bronze", [[(x + dx, a, b) for a, b in oc(k)] for dx, k in ((-.9, .84), (-.9, .97), (-.7, 1.0), (.7, 1.0), (.9, .97), (.9, .84))])
            for i in range(8):
                a = PI / 4 * i
                rivet(t, (x, 4.96 * math.cos(a), 4.96 * math.sin(a)), (0, math.cos(a), math.sin(a)), .3, "Brass")
        hd = lambda k, z, dx=0.0: [(dx + 1.55 * k * math.cos(PI / 6 * i), 1.3 * k * math.sin(PI / 6 * i), z) for i in range(12)]
        loft(t, "WoodLight", [hd(1.0, -5.9), hd(1.06, -5.6), hd(1.0, -4.6), hd(1.0, 4.6), hd(.94, 9), hd(.88, 16, .1), hd(.92, 24, .05), hd(1.0, 31), hd(1.12, 32.4), hd(1.05, 33.1)])
        for x in (-.7, .5):
            bx(t, "Steel", x, 0, -6.05, .3, 2.0, .4, .04)                                       # 쐐기
        loft(t, "Bronze", [hd(1.0, 5.0), hd(1.3, 5.05), hd(1.24, 6.8), hd(1.0, 7.0)])
        for i in range(15):                                                                      # 가죽 감은 손잡이
            z = 21.4 + i * .62
            tube(t, "Leather", [V(p) + Z * (.3 * (k / 12)) for k, p in enumerate(hd(1.0, z, .05))], .26, 6, True, Z)
        loft(t, "Bronze", [hd(1.04, 32.9), hd(1.2, 33), hd(1.2, 34), hd(.9, 34.5), hd(.4, 34.7)])
        for i in range(7):                                                                       # 나뭇결 금
            a = i * .9
            tube(t, "Wood", [(1.5 * math.cos(a), 1.27 * math.sin(a), 8 + i), (1.42 * math.cos(a + .05), 1.2 * math.sin(a + .05), 12 + i), (1.4 * math.cos(a), 1.19 * math.sin(a), 15 + i * .7)], [.02, .07, .02], 5)
    L.transformed(g, T((0, 0, 5.4 * math.cos(PI / 8) - .06)) @ ROT(-PI / 4, 4, "X"), body)


def crucible(g):
    """매달린 도가니: 지름 9. z = 0 이 사슬 갈고리에 걸리는 자리, 아래로 14"""
    link(g, (0, 0, -.72), Z, X, "Heavy")
    tube(g, "Iron", curve([(-4.7, 0, -8.6), (-4.6, 0, -6.4), (-2.9, 0, -3.4), (0, 0, -1.9), (2.9, 0, -3.4), (4.6, 0, -6.4), (4.7, 0, -8.6)], 6), .34, 12)
    rev(g, "Iron", (0, 0, -2.35), Z, [(.5, 0), (.6, .2), (.6, .8), (.4, 1.0)], 14)
    M = T((0, 0, -8.6)) @ ROT(.16, 4, "X")

    def pot(t):
        rev(t, "Iron", (0, 0, -5.4), Z, [(1.4, 0), (2.2, .25), (3.4, 1.4), (4.05, 3.2), (4.2, 5.2), (4.1, 6.6), (4.36, 6.8), (4.4, 7.5), (4.2, 7.6), (3.7, 7.5), (3.55, 6.2)], 36)
        rev(t, "Coal", (0, 0, .5), Z, [(3.62, 0), (3.62, .2)], 28)
        coals(t, 0, 0, .72, 3.2, 8, 14, .7, 9)
        for z, r in ((-2.6, 3.98), (-.2, 4.22)):
            hoop(t, "Bronze", (0, 0, z), Z, r - .2, r + .2, .6, 36, .08)
            for i in range(16):
                a = 2 * PI * i / 16
                rivet(t, ((r + .19) * math.cos(a), (r + .19) * math.sin(a), z), (math.cos(a), math.sin(a), 0), .14, "Steel")
        for s in (-1, 1):
            rev(t, "Iron", (s * 4.0, 0, 0), (s, 0, 0), [(1.1, 0), (1.1, .3), (.6, .5), (.6, 1.1), (.8, 1.15), (.8, 1.4)], 18)
        plate(t, "Iron", [(-1.2, 1.2), (1.2, 1.2), (.8, 2.3), (-.8, 2.3)], -5.3, -3.9, .1)    # 쇳물 주둥이
        for a, ln in ((-1.75, 3.2), (-1.4, 2.0), (-1.55, 4.2)):                                  # 흘러 굳은 쇳물
            tube(t, "Rust", [(4.45 * math.cos(a), 4.45 * math.sin(a), 2.1), (4.4 * math.cos(a), 4.4 * math.sin(a), 1.0), (4.25 * math.cos(a), 4.25 * math.sin(a), 2.0 - ln)], [.3, .22, .1], 8)
    L.transformed(g, M, pot)


def tool_rack(g):
    """거인 연장 걸이 폭 26, 높이 15: 굵은 기둥 둘, 가로대, 쇠 갈고리에 건 집게·망치·끌·국자·쇠막대"""
    for s in (-1, 1):
        bx(g, "Wood", s * 12, 0, -.3, 1.5, 1.7, 15.2, .14)
        bx(g, "Wood", s * 12, 0, -.3, 2.6, 5.4, 1.0, .12)
        bar(g, "Wood", (s * 12, -2.2, .5), (s * 12, -.3, 5.0), .8)
        bar(g, "Wood", (s * 12, 2.2, .5), (s * 12, .3, 5.0), .8)
        for z in (.9, 13.1):
            bx(g, "Iron", s * 12, 0, z, 1.66, 1.86, .5, .04)
        rivet(g, (s * 12, -.93, 13.35), (0, -1, 0), .2, "Steel")
    bx(g, "Wood", 0, 0, 12.4, 26, 1.0, 1.4, .12)
    bx(g, "Wood", 0, .1, 4.2, 23, .7, .9, .1)
    hook = lambda x: tube(g, "Iron", curve([(x, -.45, 13.2), (x, -.9, 13.1), (x, -1.15, 12.5), (x, -1.0, 12.1), (x, -.75, 12.2)], 4), .16, 8)

    def tongs(x, ln, sp):
        hook(x)
        for s in (-1, 1):
            tube(g, "Iron", curve([(x + s * .75, -.95, 12.4), (x + s * .62, -.95, 12.4 - ln * .4), (x + s * .1, -.95 - s * .12, 12.4 - ln * .7), (x - s * sp, -.95, 12.4 - ln * .85), (x - s * .12, -.95, 12.4 - ln)], 6), [.17] * 14 + [.24] * 7 + [.2] * 4, 9)
        hoop(g, "Iron", (x, -.95, 12.3), Y, .62, .8, .2, 18, .03)
        rev(g, "Steel", (x, -.6, 12.4 - ln * .7), (0, -1, 0), [(.32, 0), (.32, .66), (.24, .74)], 12)
    tongs(-9, 10, .8)
    tongs(-5.6, 8.4, 1.1)
    # 두 손 망치
    hook(-2.2)
    tube(g, "WoodLight", [(-2.2, -.95, 12.6), (-2.2, -.95, 8), (-2.2, -.95, 3.4)], [.3, .26, .32], 12)
    loft(g, "Iron", [[(-2.2 + x, -.95 + a, 3.3 + b) for a, b in [(1.15 * k * math.cos(PI / 4 * i + PI / 8), 1.15 * k * math.sin(PI / 4 * i + PI / 8)) for i in range(8)]] for x, k in ((-1.9, .9), (-1.7, 1), (-.8, .86), (.8, .86), (1.7, 1), (1.9, .9))])
    hook(1.2)                                                                                    # 국자
    tube(g, "Iron", [(1.2, -.95, 12.4), (1.2, -.95, 4.6), (1.2, -1.1, 3.8)], [.16, .17, .2], 9)
    rev(g, "Iron", (1.2, -2.0, 2.4), Z, [(.4, 0), (1.0, .3), (1.25, .9), (1.3, 1.5), (1.15, 1.5), (1.0, .9)], 22)
    for x, ln, w in ((4.0, 9.0, .3), (5.2, 7.6, .26)):                                           # 끌·정
        hook(x)
        tube(g, "Steel", [(x, -.95, 12.5), (x, -.95, 12.4 - ln + 1.6)], w, 8)
        hexa(g, "Steel", [(x - .6, -1.0, 12.4 - ln), (x + .6, -1.0, 12.4 - ln), (x + .6, -.9, 12.4 - ln), (x - .6, -.9, 12.4 - ln)], [(x - w, -.95 - w, 12.4 - ln + 1.8), (x + w, -.95 - w, 12.4 - ln + 1.8), (x + w, -.95 + w, 12.4 - ln + 1.8), (x - w, -.95 + w, 12.4 - ln + 1.8)])
        rev(g, "Iron", (x, -.95, 12.3), Z, [(w * 1.3, 0), (w * 1.5, .16), (w * 1.5, .5), (w, .62)], 10)
    tongs(7.6, 9.2, .7)
    hook(10.2)
    tube(g, "Rust", [(10.2, -.95, 12.6), (10.2, -.95, 3.2)], .22, 8)                             # 휜 부지깽이
    tube(g, "Rust", curve([(10.2, -.95, 3.3), (10.2, -.95, 2.6), (9.7, -.95, 2.2), (9.2, -.95, 2.6)], 4), .22, 8)
    for x, y, rz in ((-7, -.4, .1), (-3.4, .2, -.2), (4, -.2, .06)):                             # 발치의 쇳덩이
        ingot(g, x, y - 2.6, 0, rz)


def ingot(g, x, y, z, rz=0.0, m="Iron", ln=3.4):
    M = T((x, y, z)) @ ROT(rz, 4, "Z")
    ring = lambda w, d, h, c: [M @ V((a, b, h)) for a, b in rrect(w, d, c)]
    loft(g, m, [ring(ln, 1.5, -.02, .1), ring(ln, 1.5, .1, .1), ring(ln * .88, 1.05, .82, .1), ring(ln * .84, .95, .9, .1)])


def ingots(g):
    """쇳덩이 더미 8 × 5: 엇쌓은 세 켜, 하나는 미끄러져 내렸다. 높이 2.7"""
    for i in range(2):
        for j in range(3):
            ingot(g, -1.9 + 3.7 * i, -1.7 + 1.65 * j, 0, .03 * (j - i), ("Iron", "Lead", "Rust")[(i + j) % 3])
    for i in range(4):
        ingot(g, -2.7 + 1.7 * i, 0, .9, PI / 2 + .03 * i, ("Lead", "Iron")[i % 2], 4.2)
    for i in range(2):
        ingot(g, -.5, -.9 + 1.7 * i, 1.8, .05 - .1 * i, ("Iron", "Rust")[i])
    ingot(g, 4.4, -3.0, .0, .7, "Lead")


def hearth_coals(g):
    """거인 화로 속 숯불 자리 17 × 13: 큰 숯 덩이 더미, 속이 은근히 단 덩이, 앞으로 흘러내린 재와 부지깽이"""
    q = random.Random(12)
    o = [(8.4 * k * math.cos(2 * PI * i / 18), 6.6 * k * math.sin(2 * PI * i / 18)) for i, k in ((i, q.uniform(.9, 1.06)) for i in range(18))]
    loft(g, "Ash", [[(a * k, b * k, z) for a, b in o] for k, z in ((1, -.2), (.93, .3), (.7, .9), (.4, 1.3))])
    for i in range(54):
        a, k = 2.4 * i, math.sqrt((i + .4) / 54)
        x, y, w = 7.4 * k * math.cos(a), 5.8 * k * math.sin(a), q.uniform(1.0, 1.8) * (1.15 - .4 * k)
        fr(g, "Coal" if i % 6 == 2 else ("Soot", "Basalt", "Soot")[i % 3], x, y, 1.5 * (1 - k * k) - .1, w, w * .9, w * .8, w * .66, w * .56, .06 * w, .05, q.uniform(0, 3), q.uniform(-.35, .35), q.uniform(-.35, .35))
    for x, y, a, ln in ((-3, -5, .4, 5), (2.6, -5.6, -.5, 4), (5.6, -2, 1.0, 4.4)):            # 덜 탄 통나무
        chunk(g, "Soot", (x - ln / 2 * math.cos(a), y - ln / 2 * math.sin(a), 1.0), (x + ln / 2 * math.cos(a), y + ln / 2 * math.sin(a), 1.7), .55, .42, 7, x, .3)
    tube(g, "Iron", [(1.6, -12, 1.6), (.6, -6, 2.2), (.2, -2.4, 1.6)], [.2, .18, .14], 9)


def lever(g):
    """바닥 레버: 볼트 박은 받침, 톱니 부채판 둘 사이에 선 손잡이, 놋쇠 공. 높이 6.4"""
    bx(g, "Slate", 0, 0, -.5, 3.6, 3.6, .8, .12)
    bx(g, "Iron", 0, 0, .28, 3.0, 3.0, .26, .05)
    for a in (-1, 1):
        for b in (-1, 1):
            bolt(g, (a * 1.2, b * 1.2, .53), Z, .16, .18, "Steel")
        o = [(-1.2, .5), (1.2, .5), (.8, 1.8)] + [(1.75 * math.sin(t), 1.5 + 1.75 * math.cos(t)) for t in (PI * (.36 - .72 * i / 12) for i in range(13))] + [(-.8, 1.8)]
        L.transformed(g, T((a * .52, 0, 0)) @ ROT(PI / 2, 4, "Z"), lambda t: plate(t, "Iron", o, -.13, .13, .04, True))
        for i in range(9):
            t = PI * (.32 - .64 * i / 8)
            fr(g, "Bronze", a * .52, -1.72 * math.sin(t), 1.5 + 1.68 * math.cos(t), .28, .2, .26, .24, .08, rx=t)
    rev(g, "Brass", (-.95, 0, 1.5), X, [(.3, 0), (.36, .08), (.36, 1.82), (.3, 1.9)], 14)
    M = T((0, 0, 1.5)) @ ROT(.42, 4, "X")

    def stick(t):
        tube(t, "Steel", [(0, 0, -.6), (0, 0, 2.6), (0, 0, 3.4)], [.26, .2, .2], 12)
        rev(t, "Leather", (0, 0, 2.5), Z, [(.24, 0), (.3, .08), (.27, .3), (.31, .55), (.27, .8), (.31, 1.05), (.27, 1.3), (.24, 1.4)], 14)
        rev(t, "Brass", (0, 0, 3.85), Z, [(.24, 0), (.3, .08), (.2, .2)], 14)
        ball(t, "Brass", (0, 0, 4.35), .42, 16)
        bead(t, "Iron", (.0, .32, .5), (0, .3, 2.4), .07, 7)
    L.transformed(g, M, stick)


# ---------------------------------------------------------------- 톱니·수문·창살
def gear(g, m, c, ax, r, teeth, w, spokes, turn=0.0):
    """톱니바퀴: 사다리꼴 이, 안쪽 테, 굵은 살, 축통. r = 이뿌리 반지름, w = 두께"""
    x, y, z = basis(ax)
    c = V(c)
    P = lambda rr, a, h: c + (x * math.cos(a) + y * math.sin(a)) * rr + z * h
    h = 2 * PI * r / teeth * .5
    out = []
    for i in range(teeth):                                                                       # 이뿌리 원과 이를 한 윤곽으로
        a = turn + 2 * PI * i / teeth
        s = 2 * PI / teeth
        out += [(r, a - s * .5), (r, a - s * .3), (r + h * 1.05, a - s * .15), (r + h * 1.05, a + s * .15), (r, a + s * .3)]
    n, ri = len(out), r * .82
    sec = [[P(rr, a, e) for rr, a in out] for e in (-w / 2, w / 2)] + [[P(ri, a, e) for _, a in out] for e in (w / 2, -w / 2)]
    vs = [v for q in sec for v in q]
    g[m].add_mesh(vs, [(i * n + k, i * n + (k + 1) % n, (i + 1) % 4 * n + (k + 1) % n, (i + 1) % 4 * n + k) for i in range(4) for k in range(n)])
    hoop(g, m, c, z, ri - .16 * r * .4, ri + .06 * r, w * 1.24, 48, w * .06)
    for i in range(spokes):
        a = turn + 2 * PI * i / spokes
        u = x * math.cos(a) + y * math.sin(a)
        v = z.cross(u)
        q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        hexa(g, m, [c + u * r * .14 + v * i_ * r * .085 + z * j * w * .34 for i_, j in q], [c + u * r * .8 + v * i_ * r * .055 + z * j * w * .28 for i_, j in q])
        hexa(g, m, [c + u * r * .14 + v * i_ * r * .03 + z * j * w * .5 for i_, j in q], [c + u * r * .8 + v * i_ * r * .02 + z * j * w * .42 for i_, j in q])
    rev(g, m, c - z * w * .75, z, [(r * .2, 0), (r * .23, w * .12), (r * .23, w * 1.38), (r * .2, w * 1.5)], 28)


def gears(g):
    """벽에 걸린 큰 톱니와 맞물린 작은 톱니. 등이 벽(y = 0), 큰 톱니 가운데가 z = 0. 큰 것 반지름 10, 벽에서 6"""
    t1, t2, r1 = 24, 10, 9.0
    s = 2 * PI * r1 / t1
    r2 = s * t2 / 2 / PI
    d = r1 + r2 + s * .55
    a = -.62
    c2 = V((d * math.cos(a), -4.2, d * math.sin(a)))
    x, y, _ = basis((0, -1, 0))
    ang = math.atan2(V((math.cos(a), 0, math.sin(a))).dot(y), V((math.cos(a), 0, math.sin(a))).dot(x))
    gear(g, "Bronze", (0, -4.2, 0), (0, -1, 0), r1, t1, 1.7, 6, ang)
    gear(g, "Iron", c2, (0, -1, 0), r2, t2, 1.9, 4, ang + PI + PI / t2)
    for c, r, w in ((V((0, -4.2, 0)), 1.15, 5.4), (c2, .75, 3.4)):
        bead(g, "Steel", (c.x, .6, c.z), (c.x, -6.0, c.z), r, 20)
        rev(g, "Iron", (c.x, -5.7, c.z), (0, -1, 0), [(r * 1.5, 0), (r * 1.5, .5), (r * .9, .7)], 6)
        plate(g, "Iron", [(c.x + u, c.z + v) for u, v in ((-w * .6, -w), (w * .6, -w), (w * .75, -w * .8), (w * .75, w * .8), (w * .6, w), (-w * .6, w), (-w * .75, w * .8), (-w * .75, -w * .8))], -.7, .6, .12)
        rev(g, "Iron", (c.x, -.6, c.z), (0, -1, 0), [(r * 2.2, 0), (r * 2.1, .5), (r * 1.6, .8), (r * 1.5, 1.9), (r * 1.2, 2.1)], 24)
        for u in (-1, 1):
            for v in (-1, 1):
                bolt(g, (c.x + u * w * .52, -.68, c.z + v * w * .72), (0, -1, 0), .3, .3, "Steel")


def sluice(g):
    """용암 수문 폭 28, 높이 31(바닥 -84 가 z = 0): 리벳 박은 기둥 홈, 들린 철문(살과 볼트), 나사 봉 둘과 위 톱니. 등이 벽(y = 0)"""
    for s in (-1, 1):
        x = s * 12.4
        bx(g, "Iron", x, -2.4, -.4, 2.8, 5.2, 26.5, .15)
        for u in (-1, 1):
            bx(g, "Iron", x + u * 1.5, -4.9, -.4, .5, 1.3, 26.5, .08)
        for i in range(9):
            for u in (-.85, .85):
                rivet(g, (x + u, -5.0, 1.4 + i * 2.9), (0, -1, 0), .24, "Steel")
        bx(g, "Slate", x, -2.7, -.5, 4.2, 6.4, 1.9, .2)
        bx(g, "Rust", x - s * 1.42, -2.6, 13, .12, 4.4, 12, .02)                                 # 문이 오르내린 자국
    bx(g, "Bronze", 0, -3.0, 24.2, 28, 6.4, 1.0, .12)
    bx(g, "Iron", 0, -2.8, 25.1, 27, 5.8, 2.6, .15)
    bx(g, "Bronze", 0, -3.0, 27.6, 28, 6.4, .8, .12)
    for i in range(12):
        rivet(g, (-12.1 + 2.2 * i, -5.7, 26.4), (0, -1, 0), .3, "Steel")
    # 문짝: 세로 널 다섯을 가로 띠로 묶음. 아래 끝은 톱니처럼 뾰족하고 벌겋게 달았던 자국
    for i in range(5):
        x = -8.8 + 4.4 * i
        plate(g, "Iron", [(x - 2.15, 14.2), (x, 12.6), (x + 2.15, 14.2), (x + 2.15, 26), (x - 2.15, 26)], -3.3, -2.0, .14)
        plate(g, "Rust", [(x - 1.7, 14.5), (x, 13.2), (x + 1.7, 14.5), (x + 1.2, 15.3), (x + .3, 16.1), (x - .8, 15.2)], -3.36, -3.1, .03)
    for z in (15.6, 19.4, 22.8):
        bx(g, "Iron", 0, -3.5, z, 22, .5, 1.1, .08)
        for i in range(10):
            rivet(g, (-9.9 + 2.2 * i, -3.74, z + .55), (0, -1, 0), .22, "Steel")
    for s in (-1, 1):                                                                            # 나사 봉
        rev(g, "Steel", (s * 6, -4.4, 16), Z, [(.42 if i % 2 else .56, i * .3) for i in range(50)], 14)
        bx(g, "Iron", s * 6, -4.0, 15.2, 2.2, 1.6, 1.5, .1)
        rev(g, "Brass", (s * 6, -4.4, 28.4), Z, [(1.1, 0), (1.2, .1), (1.2, .7), (.8, .9)], 6)
        gear(g, "Bronze", (s * 6, -4.4, 29.8), Z, 1.8, 14, .7, 4)
    gear(g, "Iron", (0, -4.4, 29.8), Z, 3.5, 26, .6, 5, .1)
    bead(g, "Steel", (0, -4.4, 28), (0, -4.4, 30.8), .5, 14)


def scrap(g):
    """벽 밑에 쓸어 모은 쇠붙이 6 × 5: 이 빠진 톱니 반쪽, 휜 관, 찌그러진 판, 고리와 쇳밥. 높이 3"""
    q = random.Random(17)
    L.transformed(g, T((-.4, .5, .5)) @ ROT(-.9, 4, "X") @ ROT(.3, 4, "Y"), lambda t: gear(t, "Rust", (0, 0, 0), Z, 1.9, 12, .5, 4))
    L.transformed(g, T((1.7, -.5, .3)) @ ROT(.35, 4, "Y") @ ROT(.5, 4, "Z"), lambda t: (hoop(t, "Iron", (0, 0, .2), X, .55, .72, 2.8, 22, .04), hoop(t, "Iron", (1.4, 0, .2), X, .55, 1.1, .24, 22, .04)))
    for x, y, a, b in ((-2.0, -.9, .5, .2), (.6, -1.6, -.3, 1.1), (2.2, 1.0, .7, 2.0)):
        L.transformed(g, T((x, y, .1)) @ ROT(b, 4, "Z") @ ROT(a, 4, "Y"), lambda t: (bx(t, "Rust" if x < 1 else "Iron", 0, 0, 0, 1.9, 1.3, .12, .03), [rivet(t, (u, v, .12), Z, .08, "Steel") for u in (-.75, .75) for v in (-.45, .45)]))
    for i, (x, y) in enumerate(((-.6, -1.5), (-1.2, -1.2), (-1.9, -1.4))):
        link(g, (x, y, .16 + .12 * (i % 2)), (1, .3 - .5 * i, 0), (.2, 1, .8 * (i % 2)), "Light", "Steel")
    for i in range(34):
        a, k = 2.4 * i, math.sqrt((i + .5) / 34)
        w = q.uniform(.25, .6)
        fr(g, ("Iron", "Rust", "Soot", "Lead")[i % 4], 2.9 * k * math.cos(a), 2.2 * k * math.sin(a), max(-.06, .8 * (1 - k * 1.4)), w, w * .7, w * .5, w * .6, w * .4, .05, .03, a, q.uniform(-.5, .5), q.uniform(-.5, .5))


def grate(g):
    """증기 창살 23 × 8.4: 테 안에 가로살 여덟, 아래가 은은히 벌겋다"""
    for s in (-1, 1):
        bx(g, "Bronze", 0, s * 3.95, -.1, 23, .7, .42, .06)
        bx(g, "Bronze", s * 11.15, 0, -.1, .7, 7.3, .42, .06)
        for i in range(8):
            bolt(g, (-10.2 + 2.92 * i, s * 3.95, .31), Z, .13, .12, "Steel")
    bx(g, "Soot", 0, 0, -.1, 22, 7.4, .12, 0)
    for i in range(3):
        bx(g, "Coal", -7.2 + 7.2 * i, 0, -.02, 5.4, 4.6, .1, 0)
    for i in range(9):
        bx(g, "Iron", 0, -3.2 + .8 * i, .02, 21.8, .26, .3, .03)
    for x in (-7.3, 0, 7.3):
        bx(g, "Iron", x, 0, .0, .4, 7.4, .36, .04)


# ---------------------------------------------------------------- 승강기
def mast(g):
    """승강기 탑 한쪽 한 마디(높이 116 / 6): ㄱ자 쇠기둥 둘과 엇가새. x 가 앞뒤(기둥 사이 18.8), 안쪽 = -y"""
    h, w = 116 / 6, 9.4
    for s in (-1, 1):
        bx(g, "Iron", s * w, .35, 0, 1.4, .28, h, .03)
        bx(g, "Iron", s * (w + .56), -.2, 0, .28, 1.3, h, .03)
        for i in range(10):
            rivet(g, (s * (w - .3), .2, 1 + i * 1.93), (0, -1, 0), .14, "Steel")
        bx(g, "Iron", s * w, .1, h - .9, 2.1, .3, 1.8, .04)
        for a in (-.5, .5):
            for b in (-1.4, -.5):
                bolt(g, (s * w + a, -.05, h + b + .5), (0, -1, 0), .15, .15, "Steel")
    for i in range(2):
        z0, z1 = h * i / 2 + .5, h * (i + 1) / 2 - .5
        bar(g, "Iron", (-w, .36, z0), (w, .36, z1), .7, .22)
        bar(g, "Iron", (w, .62, z0), (-w, .62, z1), .7, .22)
        bx(g, "Iron", 0, .46, z1 + .1, 2 * w, .5, .8, .05)
        rev(g, "Iron", (0, .3, (z0 + z1) / 2), (0, -1, 0), [(.9, 0), (.9, .2), (.8, .26)], 16)
        for k in range(4):
            bolt(g, (.5 * math.cos(PI / 2 * k), .04, (z0 + z1) / 2 + .5 * math.sin(PI / 2 * k)), (0, -1, 0), .13, .13, "Steel")


def tie(g):
    """탑 앞뒤를 잇는 가로보 20.4"""
    bx(g, "Iron", 0, 0, 0, 20.6, .3, 1.3, .04)
    for z in (0, 1.16):
        bx(g, "Iron", 0, -.3, z, 20.6, .8, .2, .03)
    for i in range(13):
        rivet(g, (-9.6 + 1.6 * i, -.14, .68), (0, -1, 0), .14, "Steel")
    for s in (-1, 1):
        bar(g, "Iron", (s * 10, 0, -2.8), (s * 7, 0, .2), .5, .24)


def lift_head(g):
    """승강기 꼭대기 나무 보 48 × 6 × 4: 쇠띠, 벽 받침, 사슬 고리 자리의 철판. 밑면이 z = 0"""
    bx(g, "Wood", 0, 0, 0, 48.6, 6, 4, .3)
    for x in (-23, -15, -8.3, 0, 8.3, 15, 23):
        w = 3.6 if abs(x) == 8.3 else 1.5
        hoop_ = ((0, -3.12, -.12, w, .3, 4.24), (0, 3.12, -.12, w, .3, 4.24), (0, 0, -.16, w, 6.5, .3), (0, 0, 3.94, w, 6.5, .2))
        for a, b, c, p, q, r in hoop_:
            bx(g, "Iron", x + a, b, c, p, q, r, .04)
        for z in (.7, 2.0, 3.3):
            for e in ((-1.2, 0, 1.2) if w > 2 else (0,)):
                bolt(g, (x + e, -3.26, z), (0, -1, 0), .24, .22, "Steel")
                bolt(g, (x + e, 3.26, z), (0, 1, 0), .24, .22, "Steel")
    for s in (-1, 1):
        bx(g, "Slate", s * 23.2, 0, -1.8, 2.8, 8, 1.9, .16)
        bar(g, "Wood", (s * 24, 0, -9), (s * 16, 0, .4), 2.4, 1.8)
        bx(g, "Slate", s * 23.6, 0, -11, 2, 4.4, 2.6, .16)
    for i in range(9):                                                                           # 나뭇결 금
        bx(g, "WoodDark", -20 + 5 * i, -3.02, .8 + .9 * (i % 3), 3.4, .08, .09, 0)


def lift_cab(g):
    """승강기 칸 15.2 × 16.6, 높이 15.6: 널바닥·쇠테·엇살 난간·네 기둥·굽은 지붕틀, 양옆에서 사슬(x = ±8.3)을 타는 톱니. 바닥 윗면이 z = 0"""
    for i in range(10):
        bx(g, ("Wood", "WoodLight", "Wood", "WoodDark")[(i * 3) % 4], -6.84 + 1.52 * i, 0, -.46, 1.46, 16.2, .48 + .02 * (i % 3), .05)
        for y in (-7.2, 0, 7.2):
            rivet(g, (-6.84 + 1.52 * i, y, .02), Z, .11, "Steel")
    for s in (-1, 1):
        bx(g, "Iron", 0, s * 8.15, -1.1, 15.4, .4, 1.2, .05)
        bx(g, "Iron", s * 7.6, 0, -1.1, .4, 16.6, 1.2, .05)
        bx(g, "Iron", s * 3.4, 0, -1.2, .7, 16.2, .74, .05)
        for i in range(8):
            rivet(g, (-6.6 + 1.9 * i, s * 8.35, -.5), (0, s, 0), .15, "Steel")
    for s in (-1, 1):
        x = s * 7.3
        for y in (-7.9, 7.9):                                                                    # 네 기둥: 위에서 안으로 굽는다
            c = curve([(x, y, -.6), (x, y, 5), (x, y, 10.5), (s * 6.4, y * .9, 13.2), (s * 3.6, y * .55, 14.9), (0, 0, 15.6)], 5)
            tube(g, "Iron", c, .3, 12)
            rev(g, "Bronze", (x, y, -.05), Z, [(.6, 0), (.6, .3), (.42, .5), (.34, .7)], 16)
            hoop(g, "Bronze", (x, y, 10.2), Z, .26, .46, .4, 16, .06)
        for z in (.7, 4.2):
            bead(g, "Iron", (x, -7.9, z), (x, 7.9, z), .16 if z < 1 else .22, 10)
        for i in range(8):
            y = -7.9 + 1.975 * i
            bar(g, "Iron", (x, y, .7), (x, y + 1.975, 4.2), .24, .1)
            bar(g, "Iron", (x + s * .12, y + 1.975, .7), (x + s * .12, y, 4.2), .24, .1)
            rivet(g, (x - s * .1, y + .99, 2.45), (-s, 0, 0), .16, "Brass")
        for z in (4.5, 10.6):
            bead(g, "Iron", (x, -7.9, z), (x, 7.9, z), .16, 9)
        # 사슬 타는 톱니: 칸 옆판과 축
        for y in (-3.4, 3.4):
            bead(g, "Iron", (x, y, 4.2), (x, y * .4, 10.6), .22, 10)
        gear(g, "Bronze", (s * 8.3, 2.55, 8.2), X, 1.7, 9, .5, 5, .2)
        bead(g, "Steel", (s * 6.4, 2.55, 8.2), (s * 8.75, 2.55, 8.2), .36, 14)
        plate_x = lambda q: L.transformed(g, T((s * 7.35, 2.0, 8.2)) @ ROT(PI / 2, 4, "Z"), q)
        plate_x(lambda t: plate(t, "Iron", [(2.4 * math.cos(PI / 4 * k + PI / 8), 2.4 * math.sin(PI / 4 * k + PI / 8)) for k in range(8)], -.16, .16, .05, True))
        for z in (5.6, 11.0):                                                                    # 사슬 안내 고리
            hoop(g, "Bronze", (s * 8.3, 0, z), Z, .86, 1.06, .5, 20, .05)
            bead(g, "Iron", (s * 7.1, 0, z), (s * 7.5, 0, z), .3, 10)
    ball(g, "Bronze", (0, 0, 15.5), .8, 18)
    rev(g, "Brass", (0, 0, 16.2), Z, [(.3, 0), (.34, .1), (.14, .7), (.02, .9)], 12)
    for s in (-1, 1):
        bead(g, "Iron", (s * 6.4, -7.1, 13.2), (s * 6.4, 7.1, 13.2), .15, 9)
    bead(g, "Iron", (0, 0, 14.8), (0, 0, 13.7), .09, 8)
    L.transformed(g, T((0, 0, 13.6)) @ Matrix.Scale(1.25, 4), lantern)
    # 조종 손잡이
    bx(g, "Iron", 5.9, -5.6, .4, .8, .8, 3.2, .06)
    rev(g, "Brass", (5.9, -5.6, 3.5), Z, [(.6, 0), (.66, .1), (.66, .4), (.5, .5)], 18)
    bead(g, "Steel", (5.9, -5.6, 3.9), (5.2, -6.3, 5.4), .1, 8)
    ball(g, "ValveRed", (5.2, -6.3, 5.5), .24, 12)


# ---------------------------------------------------------------- 광차
def mine_cart(g):
    """광차 5 × 5.2: 널 통·쇠띠·모서리쇠, 살 있는 테바퀴와 축, 앞뒤 걸쇠. 바퀴 밑이 z = -1.1(레일 윗면 .6 위에 놓는 자리와 맞음)"""
    bx(g, "Wood", 0, 0, -.18, 4.6, 5.0, .34, .04)
    for s in (-1, 1):
        for i, (z, h) in enumerate(((.12, .74), (.89, .7), (1.62, .68))):
            m = ("WoodLight", "Wood", "WoodLight")[(i + (s > 0)) % 3]
            bx(g, m, s * 2.35, 0, z, .28, 5.0, h, .05)
            bx(g, m, 0, s * 2.45, z, 4.5, .28, h, .05)
        bx(g, "Iron", s * 2.37, 0, 2.28, .42, 5.3, .2, .04)
        bx(g, "Iron", 0, s * 2.47, 2.281, 5.1, .42, .2, .04)
        for y in (-1.55, 1.55):
            bx(g, "Iron", s * 2.52, y, -.1, .1, .42, 2.4, .02)
            for z in (.45, 1.2, 1.95):
                rivet(g, (s * 2.56, y, z), (s, 0, 0), .09, "Steel")
        for y in (-1, 1):
            bx(g, "Iron", s * 2.5, y * 2.36, -.15, .16, .5, 2.44, .02)
            bx(g, "Iron", s * 2.26, y * 2.6, -.15, .6, .12, 2.44, .02)
        bx(g, "Wood", s * 1.55, 0, -.62, .5, 5.3, .46, .05)
        bead(g, "Steel", (-2.2, s * 1.55, -.52), (2.2, s * 1.55, -.52), .13, 10)
        for e in (-1, 1):
            c = V((e * 1.92, s * 1.55, -.52))
            hoop(g, "Steel", c, X, .46, .6, .34, 24, .02)
            hoop(g, "Steel", c - V((e * .2, 0, 0)), X, .46, .72, .1, 24, .02)
            rev(g, "Iron", c - V((.2, 0, 0)), X, [(.17, 0), (.2, .04), (.2, .36), (.17, .4)], 12)
            for k in range(6):
                a = PI / 3 * k
                bead(g, "Iron", c, c + V((0, .5 * math.cos(a), .5 * math.sin(a))), .065, 6)
            bx(g, "Iron", e * 1.55, s * 1.55, -.74, .56, .6, .3, .04)
        bx(g, "Iron", 0, s * 2.75, -.55, .7, .5, .36, .05)
        hoop(g, "Iron", (0, s * 3.15, -.4), X, .16, .28, .12, 14, .02)
    for i, (x, y) in enumerate(((-.9, -1.2), (.8, .7), (-.5, 1.5), (1.2, -1.4), (0, .1))):     # 바닥에 남은 돌
        fr(g, STONES[i % 4], x, y, .14, .8, .7, .4, .5, .4, .03, 0, x * 3)


# ---------------------------------------------------------------- 우리
def cage_front(g, w, bent):
    """쇠창살 앞면 폭 w, 높이 26(바닥이 z = 0): 둥근 살, 구멍 뚫린 가로띠 셋, 가운데 여닫는 문과 빗장. bent = 짐승이 벌리고 나간 살"""
    n = round(w / 2.4)
    xs = [-w / 2 + w * (i + .5) / n for i in range(n)]
    mid = n // 2
    for i, x in enumerate(xs):
        gap = bent and abs(i - mid) <= 2
        if gap:
            k = i - mid
            if k == 0:                                                                            # 가운데 살은 부러져 밑동과 위 끝만
                tube(g, "Iron", [(x, 0, -.3), (x, 0, 3.4), (x + .5, -.9, 5.2)], [.44, .44, .2], 14)
                tube(g, "Iron", [(x, 0, 26.2), (x, 0, 19.5), (x - .3, .6, 17.8)], [.44, .44, .2], 14)
                continue
            d = (1 if k > 0 else -1) * (1.5 if abs(k) == 1 else .7)
            tube(g, "Iron", curve([(x, 0, -.3), (x, 0, 3), (x + d * .7, -1.2 if abs(k) == 1 else -.3, 7), (x + d, -1.7 if abs(k) == 1 else -.4, 11), (x + d * .6, -.8 if abs(k) == 1 else -.2, 15.5), (x, 0, 19.5), (x, 0, 26.2)], 5), .44, 14)
        else:
            tube(g, "Iron", [(x, 0, -.3), (x, 0, 26.2)], .44, 16)
        for z in (.05, 25.2):
            rev(g, "Bronze", (x, 0, z), Z, [(.72, 0), (.76, .1), (.6, .5), (.46, .6)] if z < 1 else [(.46, 0), (.6, .1), (.76, .5), (.76, .7)], 14)
    for z in (1.4, 13.2, 23.2):
        if bent and z == 13.2:
            a = xs[mid - 2] - .6
            for s in (-1, 1):                                                                     # 찢긴 가로띠
                o = curve([(s * w / 2, 0, z), (s * (abs(a) + 1), 0, z), (s * (abs(a) - 1.4), -1.4, z - .5), (s * (abs(a) - 2.2), -2.8, z - 1.6)], 4)
                for p, q in zip(o, o[1:]):
                    bar(g, "Iron", p, q + (q - p).normalized() * .12, .34, 1.5)
        else:
            for y in (-.52, .52):
                bx(g, "Iron", 0, y, z - .7, w, .26, 1.4, .05)
        for i, x in enumerate(xs):
            if not (bent and z == 13.2 and abs(i - mid) <= 2):
                bolt(g, (x, -.65, z), (0, -1, 0), .2, .2, "Steel")
                bolt(g, (x, .65, z), (0, 1, 0), .2, .2, "Steel")
    if not bent:                                                                                  # 문: 테·돌쩌귀·빗장과 자물쇠
        a, b = (xs[mid - 2] + xs[mid - 3]) / 2, (xs[mid + 1] + xs[mid + 2]) / 2
        for x in (a, b):
            bx(g, "Iron", x, -.95, .4, .7, .4, 12, .06)
        for z in (.4, 11.7):
            bx(g, "Iron", (a + b) / 2, -.95, z, b - a, .4, .7, .06)
        for z in (2.6, 9.4):
            rev(g, "Bronze", (a - .1, -1.1, z), Z, [(.34, 0), (.4, .1), (.4, 1.2), (.34, 1.3)], 14)
            bx(g, "Iron", a + 1.7, -1.2, z + .3, 3.4, .16, .7, .03)
        bead(g, "Steel", (b - 3.6, -1.35, 6.6), (b + 1.6, -1.35, 6.6), .24, 12)
        for x in (b - 2.8, b - .6, b + 1.1):
            hoop(g, "Iron", (x, -1.3, 6.6), X, .24, .42, .36, 14, .04)
        plate(g, "Brass", [(b - 2.4, 4.4), (b - .9, 4.4), (b - .75, 5.9), (b - 2.55, 5.9)], -1.9, -1.2, .1)
        hoop(g, "Steel", (b - 1.65, -1.55, 5.9), Y, .42, .6, .2, 16, .03, 0, PI)
        rev(g, "Soot", (b - 1.65, -1.89, 5.2), (0, -1, 0), [(.16, 0), (.16, .03)], 10)


# ---------------------------------------------------------------- 묘
def grave(g, k):
    """묘비(높이 12): 가 = 반원 머리, 나 = 박공 머리, 다 = 윗귀가 깨진 것. 테 두른 판·닳은 글줄·화로 표, 두 단 받침"""
    q = random.Random(k)
    bx(g, "Basalt", 0, 0, -.5, 9, 4.8, 1.2, .2)
    bx(g, "SlateLight", 0, 0, .66, 7.6, 3.6, .9, .16)
    w, h = 3.0, 12.0
    if k == 1:
        o = [(-w, 1.5), (w, 1.5), (w, 8.6)] + [(w * math.cos(t), 8.9 + w * math.sin(t)) for t in (PI * i / 14 for i in range(1, 14))] + [(-w, 8.6)]
    elif k == 2:
        o = [(-w, 1.5), (w, 1.5), (w, 8.8), (w + .5, 8.9), (w + .5, 9.5), (0, h), (-w - .5, 9.5), (-w - .5, 8.9), (-w, 8.8)]
    else:
        o = [(-w, 1.5), (w, 1.5), (w, 7.2), (w - .7, 7.7), (w - .8, 8.5), (w - 1.9, 9.0), (w - 2.3, 10.0), (-.6, 10.6), (-w, 10.4)]
    plate(g, "SlateLight", o, -.95, .95, .16, True)
    top = 8.1 if k != 3 else 6.6                                                                # 테 두른 글판
    for s in (-1, 1):
        bx(g, "Slate", s * 2.3, -1.0, 2.5, .3, .3, top - 2.5, .06)
        bx(g, "Slate", 0, -1.0, 2.3 if s < 0 else top - .1, 4.9, .3, .3, .06)
    GLYPH = {"I": [(0, 0, 0, 1)], "V": [(-.5, 1, 0, 0), (0, 0, .5, 1)], "X": [(-.45, 0, .45, 1), (-.45, 1, .45, 0)], "L": [(-.35, 1, -.35, 0), (-.35, 0, .4, 0)], "A": [(-.5, 0, 0, 1), (0, 1, .5, 0), (-.25, .4, .25, .4)], "N": [(-.4, 0, -.4, 1), (-.4, 1, .4, 0), (.4, 0, .4, 1)], "T": [(-.45, 1, .45, 1), (0, 0, 0, 1)], "M": [(-.55, 0, -.4, 1), (-.4, 1, 0, .2), (0, .2, .4, 1), (.4, 1, .55, 0)], "E": [(-.3, 0, -.3, 1), (-.3, 1, .35, 1), (-.3, .5, .25, .5), (-.3, 0, .35, 0)]}
    for i, row in enumerate(("VIXIT AN", "LXXI NE", "TIMEAM", "MALLEVM", "TENET")[:5 if k != 3 else 4]):          # 새긴 글줄: 닳아 군데군데 지워졌다
        z = top - 1.12 - .98 * i
        for j, c in enumerate(row):
            if c != " " and (i * 7 + j * 3 + k) % 11 > 1:
                x = (j - (len(row) - 1) / 2) * .52
                for x0, z0, x1, z1 in GLYPH[c]:
                    a, b = V((x + x0 * .36, -.955, z + z0 * .56)), V((x + x1 * .36, -.955, z + z1 * .56))
                    d = (b - a).normalized() * .03
                    bar(g, "Soot", a - d, b + d, .075, .05)
    if k == 1:                                                                                    # 머리의 돋을새김: 화로와 불꽃 / 바퀴 / 금
        fr(g, "Slate", 0, -1.02, 9.0, .8, .3, .7, 1.7, .3)
        for x, a in ((-.5, .9), (0, 1.5), (.5, 1.0)):
            plate(g, "Slate", [(x - .28, 9.75), (x + .28, 9.75), (x + .16, 9.75 + a * .6), (x, 9.75 + a), (x - .22, 9.75 + a * .5)], -1.16, -.9, .04)
    elif k == 2:
        hoop(g, "Slate", (0, -1.0, 9.9), Y, .62, .82, .3, 22, .04)
        for i in range(3):
            a = PI / 3 * i
            bar(g, "Slate", (.65 * math.cos(a), -1.05, 9.9 + .65 * math.sin(a)), (-.65 * math.cos(a), -1.05, 9.9 - .65 * math.sin(a)), .13, .16)
        for s in (-1, 1):
            bar(g, "Slate", (s * (w + .4), -1.0, 9.4), (0, -1.0, 11.75), .3, .34)
    else:
        for a, b in (((1.0, 8.9), (.3, 7.2)), ((.3, 7.2), (.7, 5.6)), ((.7, 5.6), (-.1, 4.0)), ((.3, 7.2), (-.8, 6.7))):
            bar(g, "Soot", (a[0], -.96, a[1]), (b[0], -.96, b[1]), .1, .08)
        fr(g, "SlateLight", 3.6, -2.0, -.1, 1.9, 1.4, 1.1, 1.3, .9, .1, 0, .5)
        fr(g, "SlateLight", 4.8, -3.0, -.1, .9, .7, .5, .6, .5, .1, 0, 1.2)
    for i in range(6):
        fr(g, "Garden" if i % 2 else "Ash", -3.6 + 1.4 * i, -1.9 - .2 * (i % 2), 1.5 if i % 3 else .62, 1.1, .7, .16, .6, .3, rz=i)


def crown(g):
    """거인의 관: 지름 13, 이 열둘(하나는 부러지고 하나는 휘었다), 두 줄 띠와 돌 박은 자리, 속에 남은 잔불. 높이 8"""
    n, r = 72, 6.4
    dn = 12

    def top(i):
        u = (i / n * dn) % 1.0
        k = int(i / n * dn)
        peak = {3: 4.2, 8: 5.4}.get(k, 7.4 if k % 2 == 0 else 6.2)
        return 3.4 + (peak - 3.4) * max(0, 1 - abs(u - .5) * 2.3) ** .8
    P = lambda i, rr, z: (rr * math.cos(2 * PI * i / n), rr * math.sin(2 * PI * i / n), z)
    out = lambda i, z: r + .035 * z * z * .35 + (.5 if int(i / n * dn) == 8 and z > 3.5 else 0)
    vs, m = [], 8
    lv = (0, .4, .75, 1)
    for i in range(n):
        t = top(i)
        vs += [P(i, out(i, t * k), t * k) for k in lv] + [P(i, out(i, t * k) - .42, t * k) for k in lv[::-1]]
    g["Gold"].add_mesh(vs, [(i * m + j, i * m + (j + 1) % m, (i + 1) % n * m + (j + 1) % m, (i + 1) % n * m + j) for i in range(n) for j in range(m)])
    for z, w in ((.35, .6), (2.7, .4)):
        hoop(g, "Brass", (0, 0, z), Z, r - .5, r + .34, w, 72, .1)
    for k in range(dn):
        a = 2 * PI * (k + .5) / dn
        d = V((math.cos(a), math.sin(a), 0))
        if k not in (3, 8):
            ball(g, "Brass", d * (r + .75) + Z * (7.55 if k % 2 == 0 else 6.35), .42, 12)
        rev(g, "Brass", d * (r + .05) + Z * 1.55, d, [(.66, 0), (.66, .16), (.5, .24)], 16)
        ball(g, ("ValveRed", "GlassGreen", "Amber")[k % 3], d * (r + .22) + Z * 1.55, .42, 12)
    coals(g, 0, 0, .2, 5.2, 6, 26, 1.0, 4)
    for x, y, h in ((0, .6, 2.6), (1.5, -.6, 1.6), (-1.4, -.4, 1.8)):
        flame(g, x, y, .9, h, h * .26, x)


def gate_sign(g):
    """입구 들보에 거는 칼로도르 표: 쇠테 두른 청동판에 돋을새김 불꽃. 등 = y 0, 가운데가 원점, 폭 7 높이 3.4"""
    out = lambda w, h, c: [(-w, -h + c), (-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c)]
    plate(g, "Iron", out(3.5, 1.7, .5), -.34, .1, .1)
    plate(g, "Bronze", out(3.14, 1.36, .42), -.46, -.3, .06)
    blaze(g, "Brass", front(0, -.46, -1.02), 1.0, .16)
    for s in (-1, 1):                                                                            # 양옆 소용돌이와 끝 잎
        tube(g, "Brass", [(s * (2.1 + .52 * (1 - i / 22) * math.cos(i * .5)), -.5, -.1 + .52 * (1 - i / 22) * math.sin(i * .5)) for i in range(20)], [.085 - .0028 * i for i in range(20)], 8, nrm=Y)
        for z in (-1.52, 1.52):
            rivet(g, (s * 2.7, -.34, z), -Y, .13, "Steel")
        rivet(g, (s * 3.32, -.34, 0), -Y, .13, "Steel")


# ---------------------------------------------------------------- 표와 내보내기
UNDER = {
    **{"Chain_%s_%d" % (k, n): (lambda g, k=k, n=n: chain(g, k, n, n)) for k in CH for n in (12, 6, 2)},
    "Chain_Mount_Heavy": lambda g: mount(g, "Heavy"), "Chain_Mount_Light": lambda g: mount(g, "Light"), "Chain_Floor": lambda g: mount(g, "Heavy", -1),
    "Chain_Hook": chain_hook, "Chain_Cuff": chain_cuff, "Chain_End": chain_end, "Chain_Swag_A": lambda g: swag(g, 26, 7), "Chain_Swag_B": lambda g: swag(g, 18, 6), "Chain_Gate": gate_chains,
    "Sconce_Candle": sconce_candle, "Sconce_Fire": sconce_fire, "Candles_A": lambda g: candles(g, 1), "Candles_B": lambda g: candles(g, 2), "Brazier": brazier, "Lantern": lantern, "Pipe_Lamp": pipe_lamp,
    **{"Pipe_Lung_%s_%d" % (s, i + 1): (lambda g, s=s, i=i: lung(g, s, i)) for s in ("Out", "In") for i in range(4)}, "Pipe_Lung_Top": lung_top,
    **{"Pipe_Duct_%d" % (i + 1): (lambda g, i=i: duct_run(g, i)) for i in range(5)},
    "Valve_1": lambda g: valve(g, 1), "Valve_2": lambda g: valve(g, 2), "Valve_3": lambda g: valve(g, 3),
    "Gladius": gladius, "Quench": quench, "Anvil": anvil, "Hammer": hammer, "Crucible": crucible, "Tool_Rack": tool_rack, "Ingots": ingots, "Hearth_Coals": hearth_coals, "Lever": lever,
    "Gears": gears, "Sluice": sluice, "Grate": grate, "Scrap": scrap, "Mast": mast, "Tie": tie, "Lift_Head": lift_head, "Lift_Cab": lift_cab, "Mine_Cart": mine_cart,
    **{"Cage_%d" % w: (lambda g, w=w: cage_front(g, w, 0)) for w in (34, 40)}, **{"Cage_%d_Bent" % w: (lambda g, w=w: cage_front(g, w, 1)) for w in (32, 42)},
    "Grave_A": lambda g: grave(g, 1), "Grave_B": lambda g: grave(g, 2), "Grave_C": lambda g: grave(g, 3), "Crown": crown, "Gate_Sign": gate_sign,
}
PREFIX = {"U%02d" % i: "U_" + n for i, n in enumerate(UNDER)}


def smooth(ob):
    """둥근 면은 매끈하게, 38도 넘게 꺾인 모서리는 날카롭게"""
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(38))


def export(objs, path):
    bpy.ops.object.select_all(action="DESELECT")
    mk = L.Group("RomanOrigin_Marker", L.material("Basalt", R.PALETTE))
    mk.box(0, 0, 0, .8, .8, .8)
    mk = mk.finish()
    for o in [*objs, mk]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mk
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                             axis_forward="-Z", axis_up="Y", object_types={"MESH"}, mesh_smooth_type="FACE", use_mesh_modifiers=True, bake_space_transform=False)
    bpy.data.objects.remove(mk, do_unlink=True)
    return os.path.getsize(path) / 1e6


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = os.environ.get("UNDER_OUT")
    L.clear_scene()
    names, pre = args or list(UNDER), {v: k for k, v in PREFIX.items()}
    objs, bad, info, total = {}, [], {}, 0
    for n in names:
        g = R.G(pre["U_" + n])
        UNDER[n](g)
        info["U_" + n] = points(g)
        mine, tris = finish(g)
        bad += check(mine)
        for o in mine:
            smooth(o)
        v = [q.co for o in mine for q in o.data.vertices]
        b = [f(q[i] for q in v) for i in range(3) for f in (min, max)]
        info["U_" + n]["box"] = [round(q, 2) for q in (-b[1], -b[0], b[4], b[5], b[2], b[3])]     # 로블록스 축 (x0, x1, 밑, 위, z0, z1)
        print("  %-20s %2d 메시 %6d 삼각형  %s" % (n, len(mine), tris, info["U_" + n]["box"]))
        total += tris
        objs[n] = mine
    print("@@ 틀 %d · 메시 %d · 삼각형 %d · 이상:" % (len(names), sum(map(len, objs.values())), total), bad or "없음")
    if not args:
        json.dump(info, open(os.path.join(HERE, "KalodorUnder.json"), "w", encoding="utf-8"))
        for i in range(1, 10):
            for p in ("KalodorUnder.fbx", "KalodorUnder_%d.fbx" % i):
                if os.path.exists(os.path.join(HERE, p)):
                    os.remove(os.path.join(HERE, p))
        flat = [o for m in objs.values() for o in m]
        mb = export(flat, os.path.join(HERE, "KalodorUnder.fbx"))
        if mb > 9:                                                                                # 틀 단위로 삼각형을 고르게 나눈다
            os.remove(os.path.join(HERE, "KalodorUnder.fbx"))
            k, part, run_, cap = 1, [], 0, total / math.ceil(mb / 8)
            for n in names:
                t = sum(len(p.vertices) - 2 for o in objs[n] for p in o.data.polygons)
                if part and run_ + t > cap * 1.08:
                    print("  KalodorUnder_%d.fbx %.1fMB" % (k, export(part, os.path.join(HERE, "KalodorUnder_%d.fbx" % k))))
                    k, part, run_ = k + 1, [], 0
                part, run_ = part + objs[n], run_ + t
            print("  KalodorUnder_%d.fbx %.1fMB" % (k, export(part, os.path.join(HERE, "KalodorUnder_%d.fbx" % k))))
        else:
            print("  KalodorUnder.fbx %.1fMB" % mb)
    if out:                                                                                       # 미리보기 블렌드: geo_preview.py 의 틀 모음 꼴
        cols = set()
        for n, mine in objs.items():
            c = bpy.data.collections.new("KIT_U_" + n)
            for o in mine:
                for u in list(o.users_collection):
                    u.objects.unlink(o)
                o["key"] = o.name.split("_")[1].split("~")[0].split(".")[0]
                o["hex"] = R.PALETTE[o["key"]]
                c.objects.link(o)
            cols.add(c)
        bpy.data.libraries.write(out, cols, fake_user=True)
    print("done")


if __name__ == "__main__":
    main()
