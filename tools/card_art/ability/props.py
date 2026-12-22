# -*- coding: utf-8 -*-
"""
ability/props.py — 탑 능력 카드 정물이 여러 장에 걸쳐 쓸 물건. (2026-12-22)
장면 규칙은 symbols/lib.py 와 같다(z 위, 카메라는 -Y 쪽, 빛은 왼쪽 위 앞). 그릴 것은 회사/능력카드그림_상징표.md.

  true_rapier(...) 결투사 레이피어(gear 것)                       true_odachi(...) 청의 검사 대태도(칼집 없이), true_violin·true_bow 음악가 바이올린·활 — 모두 게임 무기 1:1
  seal(...)     봉랍(문양·쪼개짐) — '피' 주제 카드의 대체물. 쪼개질 때는 붉은 재질을 쓰지 않는다     envelope(...) 네 귀를 접은 봉투
  hoop(...)     둥근 고리(쇠고리·테·사슬 고리)                      brass/wood/paper 재질
  shaft(...)    돌려 깎은 기둥(손 좌표 단면을 위로 돌린다)
  look(...)     능력 카드 기본 카메라·빛(폭은 가운데 74%)          cutout(...)  손으로 찍은 윤곽을 두께로 민 판(오목해도 된다)
  board(...)    나뭇결 판자·각재                                   strip(...)   납작한 끈·띠
  plate(...)    가운뎃줄을 따라 폭이 변하는 판                      saya_odachi(...) 칼집에 든 대태도 1:1
  cog/cartwheel/masonry 톱니 윤곽·살 달린 수레바퀴·돌 줄눈
  marks/pen/arcs 찍은 뒤 장면 좌표로 긋는 펜 획                     red/iron   붉은 끈·쇠 재질
  칼은 늘이거나 굵히지 않는다(2026-12-22 사용자: 무기 비율 그대로) — 작으면 화면 대각선으로 놓는다
"""
import numpy as np
from carve import box, sdf
import lib
from gear import A, back, basis, px, shot, stroke, true_rapier, whole
from lib import OPT, fbm3, grid, lathe, mat, mesh, noise3, rot, seg_dist, sstep, spline, tube, unit

STAND = np.array([(1.0, 0, 0), (0, 0, -1), (0, 1, 0)])   # 국소 xy 판을 세운다: x 오른쪽, y 위, z 앞(카메라 쪽)
FLAT = np.eye(3)


def look(**kw):
    OPT.update(dict(dict(el=20, az=0, lens=75, sep=11.5, fill=0.93, side=0.74, gamma=1.1, sky=0.8, amb=0.5, zj=0.02, crease=0.12), **kw))


# ── 재질 ──────────────────────────────────────────


def brass(name="Brass", tone=0.66, axis=(0, 0, 1), **kw):
    return mat(name, tone, 0.3, 0.8, axis=axis, **dict(dict(sep=0.9), **kw))


def wood(name="Wood", tone=0.55, axis=(0.1, 1, 0.3), **kw):
    return mat(name, tone, 0.85, axis=axis, **dict(dict(sep=0.95), **kw))


def paper(name="Paper", tone=0.93, axis=(0.3, 1, 0), **kw):
    return mat(name, tone, 0.9, axis=axis, **dict(dict(sep=1.1, crease=False), **kw))


# ── 칼 ────────────────────────────────────────────


def true_odachi(R, at, wrap_red=False, name="Od"):
    """대태도 1:1(칼집 없이). z -1.45(자루 끝) → 5.78(칼끝), 날은 -y, 휨은 -y 쪽"""
    R = np.asarray(R, np.float64)
    ax = R[:, 2]
    steel = mat(name + "Steel", 0.95, 0.28, 0.6, axis=R @ A(0, 1, 0.25), sep=0.85, crease=False)
    iron = mat(name + "Iron", 0.20, 0.35, 0.8, axis=R @ A(0.3, 1, 0.1), sep=0.8)
    fit = mat(name + "Fit", 0.75, 0.28, 0.8, axis=ax, sep=0.75)
    wrap = mat(name + "Wrap", 0.24, 0.7, axis=ax, sep=0.75, red=wrap_red)
    same = mat(name + "Same", 0.92, 0.7, axis=ax, sep=0.75)
    return whole("Odachi_Main", dict(OdachiBlade=steel, OdachiEdge=steel, OdachiFittings=fit, OdachiIron=iron, OdachiSame=same, OdachiWrap=wrap), R, at=at, name=name,
                 keep=lambda V, k: V[:, 2] < 0.75 if k == "OdachiIron" else np.ones(len(V), bool))   # 날등에 겹친 홈줄은 가는 선 덩어리가 되어 뺀다


def true_violin(R, at, name="Vi", red_string=False):
    """바이올린 1:1(활 없이). z -1.60(밑) → 0.63(머리), 앞판은 +y 쪽"""
    R = np.asarray(R, np.float64)
    ax = R[:, 2]
    m = lambda n, *a, **k: mat(name + n, *a, **dict(dict(axis=ax, sep=0.8), **k))
    return whole("Violin_Off", dict(ViolinTop=m("Top", 0.88, 0.45, 0.1, axis=R @ A(1, 0.25, 0.12), sep=0.95), ViolinMaple=m("Maple", 0.42, 0.35, 0.2), ViolinEbony=m("Ebony", 0.06, 0.25, 0.3, crease=False),
                                    ViolinSilver=m("Silver", 0.8, 0.3, 0.6, line=0.5), ViolinBridge=m("Pale", 0.95, 0.6, line=0.8), ViolinString=m("Str", 0.05, 0.6, line=0.35, crease=False)), R, at=at, name=name)


def true_bow(R, at, name="Vb"):
    """바이올린 활 1:1. z -0.43(손잡이) → 2.82(끝), 털은 -y 쪽"""
    ax = np.asarray(R)[:, 2]
    m = lambda n, *a, **k: mat(name + n, *a, **dict(dict(axis=ax, sep=0.75), **k))
    return whole("Violin_Main", dict(ViolinBow=m("Wood", 0.34, 0.4, 0.2, line=0.75), ViolinEbony=m("Ebony", 0.06, 0.3, 0.2, line=0.8), ViolinHair=m("Hair", 0.98, 0.7, line=0.6),
                                     ViolinPearl=m("Pearl", 0.95, 0.4, line=0.5), ViolinSilver=m("Silver", 0.8, 0.3, 0.6, line=0.5)), R, at=at, name=name)


# ── 봉랍·봉투 ─────────────────────────────────────


def seal(name, c, R, r, m, emblem="star", split=None, seed=0):
    """붉은 봉랍: 녹아 퍼진 들쭉날쭉한 둘레, 도장에 눌린 둥근 턱, 가운데 돋은 문양(star 별·cross 십자).
    국소 z = 봉랍 위. split = (갈라진 줄 각(도), 벌어진 폭, 들린 각(도)) — 둘로 쪼개져 양쪽이 들린다"""
    R = np.asarray(R, np.float64)

    def body(P):
        x, y, z = P.T
        a = np.arctan2(y, x)
        e = np.stack([np.cos(a), np.sin(a), 0 * a], -1)
        rr = r * (1 + 0.045 * noise3(e * 1.5, 1, seed) + 0.02 * noise3(e * 4.5, 1, seed + 1))
        q = np.hypot(x, y)
        rim = 0.62 * r
        h = 0.26 * r * (1 - sstep(0.80, 1.0, q / rr) ** 3)                       # 두툼한 원판, 가장자리만 둥글게
        h += 0.05 * r * np.exp(-((q - rim * 1.06) / (0.07 * r)) ** 2)             # 도장에 밀려 솟은 턱
        h -= 0.07 * r * (1 - sstep(rim * 0.97, rim * 1.03, q))                    # 도장 자리
        u = a + np.pi / 2
        if emblem == "star":
            g = rim * (0.36 + 0.42 * (0.5 + 0.5 * np.cos(5 * u)) ** 2.5)
            h += 0.08 * r * (1 - sstep(g - 0.03 * r, g + 0.03 * r, q))
        elif emblem == "cross":
            s, t = np.abs(x * np.cos(0.4) + y * np.sin(0.4)), np.abs(-x * np.sin(0.4) + y * np.cos(0.4))
            arm = np.minimum(np.maximum(s - (0.10 + 0.16 * sstep(0.1, 0.5, t / rim)) * rim, t - 0.78 * rim),
                             np.maximum(t - (0.10 + 0.16 * sstep(0.1, 0.5, s / rim)) * rim, s - 0.78 * rim))
            h += 0.08 * r * (1 - sstep(-0.02 * r, 0.02 * r, arm))
        h += 0.012 * r * fbm3(P * A(1, 1, 0), 6 / r, seed + 3, 3)
        return np.maximum(np.maximum(q - rr, z - h), -z) * 0.8

    if split is None:
        f = body
    else:
        ang, gap, lift = split
        n = A(np.cos(np.radians(ang)), np.sin(np.radians(ang)), 0)               # 갈라진 줄에 수직
        t = np.cross(A(0, 0, 1), n)

        def half(P, s):
            # 쪼개진 쪽: 줄을 축으로 들어 올리고 밖으로 민다
            Rh = rot(t, -s * lift)
            Q = (P - s * n * gap / 2) @ Rh
            crack = Q @ n * s - 0.02 * r * noise3(Q * (3 / r), 1, seed + 7)
            return np.maximum(body(Q), -crack)
        f = lambda P: np.minimum(half(P, 1), half(P, -1))
    k = r * 1.35
    return sdf(name, f, A(-k, -k, -0.5 * r), A(k, k, 0.8 * r), r / 70, m, R=R, at=c)


def envelope(name, c, R, w, h, m, m2=None, apex=(0.0, 0.0), seed=0):
    """네 귀를 안으로 접은 봉투 뒷면(국소 xy 판, z 위). apex 접힌 귀가 모이는 자리(봉랍 자리). 돌려주는 값: 맨 위 귀 끝의 장면 자리"""
    R = np.asarray(R, np.float64)
    c = np.asarray(c, np.float64)
    put = lambda P: P @ R.T + c
    m2 = m2 or m
    nu, nv = 50, 34
    u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(-1, 1, nv))
    curl = 0.05 * (np.abs(u) * np.abs(v)) ** 3 + 0.012 * fbm3(np.stack([u * 2, v * 2, 0 * u], -1), 1, seed, 3)
    P = np.stack([u * w / 2, v * h / 2, 0.012 + curl], -1)
    from lib import grid
    grid(name, put(P), m, solid=0.02)
    ap = A(apex[0], apex[1], 0)
    corners = A((-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0))
    # 접은 귀: 아래·왼쪽·오른쪽 → 위(맨 나중에 접어 봉랍을 받는다)
    for k, (i, j, z0) in enumerate(((0, 1, 0.050), (3, 0, 0.040), (1, 2, 0.040), (2, 3, 0.068))):
        a, b = corners[i] * 0.985, corners[j] * 0.985
        s, t = np.meshgrid(np.linspace(0, 1, 40), np.linspace(0, 1, 30))
        Q = (a[None, None] * (1 - s[..., None]) + b[None, None] * s[..., None]) * (1 - t[..., None]) + ap * t[..., None]
        Q[..., 2] = z0 + 0.03 * np.sin(np.pi * t) * np.sin(np.pi * s) + 0.05 * (np.abs(Q[..., 0]) / w * 2 * np.abs(Q[..., 1]) / h * 2) ** 3
        grid("%s%d" % (name, k), put(Q), m2 if k == 3 else m, solid=0.016)
    return put(ap + A(0, 0, 0.09))


# ── 둥근 것 ───────────────────────────────────────


def hoop(name, c, R, r, thick, m, n=96, flat=1.0):
    """둥근 고리: 국소 xy 판 위 반지름 r, 굵기 thick"""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    p = np.stack([r * np.cos(a), r * np.sin(a), 0 * a], -1) @ np.asarray(R).T + np.asarray(c)
    return tube(name, p, thick, m, closed=True, n=14, flat=flat)


def shaft(name, prof, m, at=(0, 0, 0), R=None, n=64, smooth=120):
    """돌려 깎은 기둥·다리: prof = (반지름, 높이) 손 좌표, 위로 돌린다"""
    return lathe(name, prof, m, n=n, at=at, R=R, smooth_prof=smooth)


def toward(z, x=(1, 0, 0)):
    """국소 z 를 z 쪽으로, 국소 x 를 x 쪽으로 돌리는 회전"""
    return basis(np.asarray(z, np.float64), np.asarray(x, np.float64))


# ── 판·끈 ─────────────────────────────────────────


def poly2(Q, poly):
    """점 Q[N, 2] 에서 다각형까지 부호 거리(안쪽이 음수)"""
    p = np.asarray(poly, np.float64)
    d = np.full(len(Q), 1e9)
    s = np.ones(len(Q))
    for a, b in zip(p, np.roll(p, -1, 0)):
        e, w = b - a, Q - a
        k = np.clip((w @ e) / (e @ e + 1e-12), 0, 1)
        d = np.minimum(d, ((w - k[:, None] * e) ** 2).sum(-1))
        c = np.stack([Q[:, 1] >= a[1], Q[:, 1] < b[1], e[0] * w[:, 1] > e[1] * w[:, 0]])
        s = np.where(c.all(0) | ~c.any(0), -s, s)
    return s * np.sqrt(d)


def cutout(name, poly, half, m, R=FLAT, at=(0, 0, 0), r=0.02, vox=None, holes=(), disp=None, extra=None):
    """국소 xy 윤곽(손 좌표)을 z ±half 로 민 판. r 모서리 둥글기, holes 뚫을 윤곽들, extra(P, d)->d 로 더 깎기"""
    p = np.asarray(poly, np.float64)

    def f(P):
        d = poly2(P[:, :2], p)
        for h in holes:
            d = np.maximum(d, -poly2(P[:, :2], h))
        a, b = d + r, np.abs(P[:, 2]) - half + r
        d = np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - r
        return extra(P, d) if extra else d
    pad = 0.06
    vox = vox or max(np.ptp(p, 0).max() / 170, 0.006)
    return sdf(name, f, A(*(p.min(0) - pad), -half - pad), A(*(p.max(0) + pad), half + pad), vox, m, R=R, at=at, disp=disp)


def oval(c, rx, ry=None, n=48, a0=0, a1=360):
    a = np.radians(np.linspace(a0, a1, n, endpoint=(a1 - a0) % 360 != 0))
    return np.stack([c[0] + rx * np.cos(a), c[1] + (ry or rx) * np.sin(a)], -1)


def board(name, size, m, R=FLAT, at=(0, 0, 0), seed=0, r=0.02, grain=0.012):
    """판자·각재: 나뭇결은 국소 x 를 따라간다. at 은 가운데"""
    h = np.asarray(size, np.float64) / 2
    g = lambda V: grain * (0.5 + 0.5 * np.sin(18 * V[:, 1] / max(h[1], 0.1) + 5 * noise3(V * A(0.7, 3, 3) / h.max(), 1, seed) + 9 * V[:, 2])) ** 6 + grain * 0.6 * fbm3(V * A(0.5, 4, 4), 1.5, seed + 1, 3)
    return sdf(name, lambda P: box(P, h, r), -h - 0.04, h + 0.04, max(h.max() / 110, h.min() / 14, 0.007), m, disp=g, R=R, at=at)


def beam(name, a, b, w, m, seed=0, face=(0, -1, 0), **kw):
    """두 점을 잇는 각재. w = (face 에 수직인 폭, face 쪽 두께)"""
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    x = unit(b - a)
    z = unit(np.asarray(face, np.float64) - x * (np.asarray(face, np.float64) @ x))
    return board(name, (np.linalg.norm(b - a), w[0], w[1]), m, R=np.stack([x, np.cross(z, x), z], 1), at=(a + b) / 2, seed=seed, **kw)


def strip(name, pts, side, w, m, n=160, solid=0.02, fork=0.0):
    """납작한 끈: 가운뎃줄 pts, 폭 방향 side(하나 또는 pts 마다), 반폭 w(하나 또는 여러 값), fork 제비꼬리 깊이"""
    c = spline(pts, n)
    T = unit(np.gradient(c, axis=0))
    sd = np.asarray(side, np.float64)
    sd = np.tile(sd, (n, 1)) if sd.ndim == 1 else np.stack([np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(sd)), sd[:, k]) for k in range(3)], -1)
    B = unit(sd - T * (sd * T).sum(-1, keepdims=True))
    ww = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(np.atleast_1d(w))), np.atleast_1d(w))
    t = np.linspace(-1, 1, 15)
    P = c[:, None] + (t[None] * ww[:, None])[..., None] * B[:, None]
    if fork:
        k = np.clip((np.linspace(0, 1, n) - 0.86) / 0.14, 0, 1)[:, None]
        P -= ((1 - np.abs(t))[None] * k * fork)[..., None] * T[:, None]
    return grid(name, P, m, hd="v", solid=solid)


def bow(name, at, k, m, side=(0, -1, 0.35), seed=0, tails=((-0.55, -1.0), (0.62, -0.92))):
    """나비매듭(세운 판): 고리 둘, 꼬리 둘, 가운데 매듭. k 배율"""
    at = np.asarray(at, np.float64)
    p = lambda *q: [at + k * A(x, y, z) for x, y, z in q]
    for s in (-1, 1):
        strip("%sL%d" % (name, s), p((0, 0, 0), (s * 0.30, -0.10, 0.26), (s * 0.68, -0.10, 0.34), (s * 0.80, -0.02, 0.10), (s * 0.55, 0.06, -0.04), (s * 0.24, 0.06, 0.0), (0, 0, 0)),
              side, np.array([0.06, 0.14, 0.17, 0.15, 0.13, 0.10, 0.05]) * k, m, solid=0.02 * k)
    for i, (x, z) in enumerate(tails):
        strip("%sT%d" % (name, i), p((0, -0.02, 0), (x * 0.45, -0.10, z * 0.30), (x * 0.55, -0.02, z * 0.65), (x, -0.08, z)), (1, -0.25, 0.3 * np.sign(x)), np.array([0.05, 0.12, 0.12, 0.13]) * k, m,
              solid=0.02 * k, fork=0.12 * k)
    from lib import ball
    ball(name + "K", at + k * A(0, -0.06, 0), 0.13 * k, m, sq=(1.0, 0.8, 1.15))


def coil(R, at, r, z0, z1, turns, n=200):
    """국소 z 축 둘레를 감는 줄(장면 자리)"""
    t = np.linspace(0, 1, n)
    a = 2 * np.pi * turns * t
    return np.stack([r * np.cos(a), r * np.sin(a), z0 + (z1 - z0) * t], -1) @ np.asarray(R).T + np.asarray(at)


def rope(name, pts, r, m, pitch=None, n=None, ends=True):
    """세 가닥 꼰 밧줄"""
    p = np.asarray(pts, np.float64)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    pitch = pitch or r * 6.5
    n = n or int(L[-1] / pitch * 18)
    q = np.stack([np.interp(np.linspace(0, L[-1], n), L, p[:, k]) for k in range(3)], -1)
    T = unit(np.gradient(q, axis=0))
    N = [unit(np.cross(T[0], (0, 0, 1.0) if abs(T[0][2]) < 0.9 else (1.0, 0, 0)))]
    for k in range(1, n):
        N.append(unit(N[-1] - T[k] * (N[-1] @ T[k])))
    N = np.array(N)
    B = np.cross(T, N)
    s = np.linspace(0, L[-1], n) / pitch * 2 * np.pi
    for k in range(3):
        a = (s + k * 2 * np.pi / 3)[:, None]
        tube("%s%d" % (name, k), q + r * 0.48 * (np.cos(a) * N + np.sin(a) * B), r * 0.56, m, n=10)


def tube_pegs(name, at, up, m, out=0.40, r=0.045):
    """벽걸이 갈고리: 벽(+y)에서 나와 끝이 up 쪽으로 말린다"""
    at, up = np.asarray(at, np.float64), unit(up)
    p = [at + A(0, out, 0), at + A(0, 0.10, 0), at + A(0, -0.10, 0) , at + A(0, -0.17, 0) + up * 0.09, at + A(0, -0.17, 0) + up * 0.20]
    return tube(name, spline(p, 40), r, m, n=14)


def plate(name, line, wd, half, m, R=STAND, at=(0, 0, 0), r=0.03, vox=None, extra=None, n=70, **kw):
    """국소 xy 가운뎃줄을 따라 폭(반폭 wd)이 변하는 납작한 판을 z ±half 로(부메랑·갈고리·채)"""
    c = spline([(x, y, 0) for x, y in line], n)[:, :2]
    k = np.linspace(0, 1, len(np.atleast_1d(wd)))

    def f(P):
        d, t = seg_dist(P[:, :2], c)
        a, b = d - np.interp(t, k, np.atleast_1d(wd)) + r, np.abs(P[:, 2]) - half + r
        d = np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - r
        return extra(P, d) if extra else d
    g = np.max(wd) + 0.08
    lo, hi = c.min(0) - g, c.max(0) + g
    return sdf(name, f, A(*lo, -half - 0.08), A(*hi, half + 0.08), vox or max((hi - lo).max() / 180, 0.007), m, R=R, at=at, **kw)


def saya_odachi(R, at, name="Os"):
    """칼집에 든 대태도 1:1. z -1.45(자루 끝) → 5.93(칼집 끝)"""
    ax = np.asarray(R)[:, 2]
    fit = mat(name + "Fit", 0.75, 0.28, 0.8, axis=ax, sep=0.75)
    lacq = mat(name + "Lacquer", 0.22, 0.2, 0.75, axis=ax, sep=0.85, crease=False)
    cord = mat(name + "Cord", 0.30, 0.6, axis=ax, red=True, sep=0.75)
    iron = mat(name + "Iron", 0.20, 0.35, 0.8, axis=np.asarray(R) @ A(0.3, 1, 0.1), sep=0.8)
    wrap = mat(name + "Wrap", 0.24, 0.7, axis=ax, sep=0.75)
    same = mat(name + "Same", 0.92, 0.7, axis=ax, sep=0.75)
    whole("Odachi_Main", dict(OdachiFittings=fit, OdachiIron=iron, OdachiSame=same, OdachiWrap=wrap), R, at=at, name=name + "M", keep=lambda V, k: V[:, 2] < 0.75)
    return whole("Odachi_Off", dict(OdachiFittings=fit, OdachiSaya=lacq, OdachiSageo=cord), R, at=np.asarray(at) + np.asarray(R) @ A(0, 0, 0.99), name=name + "O")


# ── 바퀴·톱니·돌쌓기 ──────────────────────────────


def cog(r, n, h=0.11, phase=0.0, k=0.24):
    """톱니바퀴 윤곽(국소 xy 다각형): r 피치 반지름, n 이 수, h 이 높이의 반, phase 이 하나의 가운데 각(라디안)"""
    p = 2 * np.pi / n
    q = []
    for i in range(n):
        for a, rr in ((-k - 0.06, r - h), (-k + 0.05, r + h * 0.9), (k - 0.05, r + h * 0.9), (k + 0.06, r - h)):
            t = phase + (i + a) * p
            q.append((rr * np.cos(t), rr * np.sin(t)))
    return np.array(q)


def cartwheel(name, c, R, r, m, tyre, n=10, w=0.13, hub=None):
    """살 달린 수레바퀴: 국소 z = 굴대. m 나무, tyre 쇠테, hub 바퀴통 재질"""
    k = r / 1.4
    lathe(name + "F", [(r - 0.24 * k, -w), (r - 0.24 * k, w), (r - 0.05 * k, w), (r - 0.05 * k, -w), (r - 0.24 * k, -w)], m, n=140, at=c, R=R, smooth=False)
    lathe(name + "T", [(r - 0.05 * k, -w * 1.12), (r - 0.05 * k, w * 1.12), (r, w * 1.12), (r, -w * 1.12), (r - 0.05 * k, -w * 1.12)], tyre, n=140, at=c, R=R, smooth=False)
    for i in range(n):
        a = 2 * np.pi * (i + 0.25) / n
        d = np.asarray(R) @ A(np.cos(a), np.sin(a), 0)
        tube("%sS%d" % (name, i), np.linspace(c + d * 0.15 * r, c + d * (r - 0.20 * k), 12), np.linspace(0.085, 0.062, 12) * k, m, n=10)
    lathe(name + "H", np.array([(0.001, -0.34), (0.15, -0.34), (0.20, -0.28), (0.29, -0.12), (0.29, 0.12), (0.20, 0.28), (0.15, 0.34), (0.001, 0.34)]) * k, hub or m, n=60, at=c, R=R)


def masonry(h=0.22, w=0.46, depth=0.022, wide=0.016):
    """돌 쌓은 줄눈(sdf·cutout 의 disp): 세운 벽의 가로줄과 어긋난 세로줄"""
    def f(V):
        u = V[:, 0] + V[:, 1]
        row = np.floor(V[:, 2] / h)
        a = np.abs((V[:, 2] / h) % 1 - 0.5) * h
        b = np.abs((u / w + 0.5 * (row % 2)) % 1 - 0.5) * w
        d = np.minimum(h / 2 - a, w / 2 - b)
        return depth * (1 - sstep(wide * 0.5, wide * 1.6, d)) + 0.010 * noise3(V, 5.0, 3)
    return f


# ── 찍은 뒤 긋는 획(장면 좌표로) ──────────────────


def pen(B, pts, w=(1, 7, 1), n=60):
    """장면 점 몇 개를 지나는 펜 획. 굵기 w 는 픽셀(처음 → 끝)"""
    stroke(B, px(spline(pts, n)), w)


def marks(draw, over=None):
    """찍고 나서 획을 얹는다. draw(B) 는 물건 뒤 바탕에만, over(B) 는 물건 위에도"""
    f = shot()
    B, O = np.zeros((lib.RH, lib.RW)), np.zeros((lib.RH, lib.RW))
    draw(B)
    if over:
        over(O)
    f["black"] = np.maximum(B * back(f), O)
    return f


def room(*pts):
    """찍은 뒤 그을 획(연기·바람)의 자리를 칸 맞추기에 넣는다 — 보이지 않는 점들"""
    o = mesh("Room", np.array([pts[i % len(pts)] for i in range(max(3, len(pts)))], np.float64), [tuple(range(max(3, len(pts))))], mat("Room"))
    o.hide_render = True


def arcs(B, c, u, v, spec):
    """둥근 획들: 장면 자리 c 에서 u·v 두 방향 판 위로. spec = [(반지름, 시작각, 끝각, 굵기)]"""
    for r, a0, a1, w in spec:
        a = np.radians(np.linspace(a0, a1, 40))[:, None]
        stroke(B, px(np.asarray(c) + r * (np.cos(a) * np.asarray(u) + np.sin(a) * np.asarray(v))), [1, w, w, 1])


def red(name="Red", tone=0.36, **kw):
    """붉은 끈·띠(결은 메시 흐름)"""
    return mat(name, tone, 0.7, **dict(dict(hd=True, red=True, sep=0.75, crease=False), **kw))


def iron(name="Iron", tone=0.32, axis=(0, 0, 1), **kw):
    return mat(name, tone, 0.35, 0.8, axis=axis, **dict(dict(sep=0.8), **kw))


__all__ = ["cog", "cartwheel", "masonry", "plate", "saya_odachi", "pen", "marks", "room", "arcs", "red", "iron", "tube_pegs", "rope", "STAND", "FLAT", "look", "true_rapier", "true_odachi", "true_violin", "true_bow", "poly2", "cutout", "oval", "board", "beam", "strip", "bow", "coil", "basis", "A", "brass", "wood", "paper", "seal", "envelope", "hoop", "shaft", "toward", "unit", "rot"]
