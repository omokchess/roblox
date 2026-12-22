# -*- coding: utf-8 -*-
"""
ability/props.py — 탑 능력 카드 정물이 여러 장에 걸쳐 쓸 물건. (2026-12-22)
장면 규칙은 symbols/lib.py 와 같다(z 위, 카메라는 -Y 쪽, 빛은 왼쪽 위 앞). 그릴 것은 회사/능력카드그림_상징표.md.

  rapier(...)   결투사 레이피어(게임 무기 그대로, 날만 굵게)        odachi(...)  청의 검사 대태도(칼집 없이)
  seal(...)     봉랍(문양·쪼개짐) — '피' 주제 카드의 대체물. 쪼개질 때는 붉은 재질을 쓰지 않는다     envelope(...) 네 귀를 접은 봉투
  hoop(...)     둥근 고리(쇠고리·테·사슬 고리)                      brass/wood/paper 재질
  shaft(...)    돌려 깎은 기둥(손 좌표 단면을 위로 돌린다)
"""
import numpy as np
from carve import sdf
from gear import A, basis, weapon
from lib import fbm3, lathe, mat, noise3, rot, sstep, tube, unit


# ── 재질 ──────────────────────────────────────────


def brass(name="Brass", tone=0.66, axis=(0, 0, 1), **kw):
    return mat(name, tone, 0.3, 0.8, axis=axis, **dict(dict(sep=0.9), **kw))


def wood(name="Wood", tone=0.55, axis=(0.1, 1, 0.3), **kw):
    return mat(name, tone, 0.85, axis=axis, **dict(dict(sep=0.95), **kw))


def paper(name="Paper", tone=0.93, axis=(0.3, 1, 0), **kw):
    return mat(name, tone, 0.9, axis=axis, **dict(dict(sep=1.1, crease=False), **kw))


# ── 칼 ────────────────────────────────────────────


def rapier(R, at, cut=None, short=0.7, wide=2.3, grip_red=True, name="Rp"):
    """레이피어: 국소 z = 자루 끝(-0.69) → 날 끝, x = 날밑이 뻗는 쪽. short 날 길이 배(0.78 위만), wide 날 굵기 배.
    cut = 국소 z 이 값보다 위(날 끝 쪽)를 버린다. 돌려주는 값: 국소 → 장면"""
    R = np.asarray(R, np.float64)
    ax = R[:, 2]
    steel = mat(name + "Steel", 0.85, 0.22, 0.9, axis=R @ A(0, 0.35, 1), sep=0.9)
    blued = mat(name + "Blued", 0.16, 0.3, 0.8, axis=ax, sep=0.8)
    gold = mat(name + "Gold", 0.62, 0.28, 0.8, axis=ax, sep=0.75, line=0.85)
    grip = mat(name + "Grip", 0.30, 0.6, red=grip_red, axis=ax, sep=0.75)
    wire = mat(name + "Wire", 0.9, 0.3, 0.6, axis=ax, sep=0.7, line=0.6)

    def warp(V, key):
        if key in ("RapierSteel", "RapierBlued"):
            V[:, :2] *= wide
            V[:, 2] = np.where(V[:, 2] > 0.78, 0.78 + (V[:, 2] - 0.78) * short, V[:, 2])
        else:
            V[:, :2] *= 1.15
        return V
    keep = (lambda V, k: V[:, 2] < cut) if cut is not None else None
    weapon("Rapier_Main", dict(RapierSteel=steel, RapierBlued=blued, RapierGold=gold, RapierGrip=grip, RapierWire=wire, RapierRuby=gold), R, at=at, warp=warp,
           keep=keep, name=name)
    return lambda p: np.asarray(p, np.float64) @ R.T + np.asarray(at)


def odachi(R, at, short=0.62, wide=1.55, cut=None, wrap_red=False, name="Od"):
    """대태도(칼집 없음): 국소 z = 자루 끝(-1.45) → 날 끝, 휨은 -y 쪽. short 날 길이 배(0.55 위만)"""
    R = np.asarray(R, np.float64)
    ax = R[:, 2]
    steel = mat(name + "Steel", 0.92, 0.25, 0.9, axis=R @ A(0, 1, 0.25), sep=0.9)
    iron = mat(name + "Iron", 0.20, 0.35, 0.8, axis=R @ A(0.3, 1, 0.1), sep=0.85)
    fit = mat(name + "Fit", 0.75, 0.28, 0.8, axis=ax, sep=0.8)
    wrap = mat(name + "Wrap", 0.24, 0.7, axis=ax, sep=0.8, red=wrap_red)
    same = mat(name + "Same", 0.92, 0.7, axis=ax, sep=0.8)

    def warp(V, key):
        V[:, 0] *= wide * 1.1
        V[:, 1] *= wide
        V[:, 2] = np.where(V[:, 2] > 0.55, 0.55 + (V[:, 2] - 0.55) * short, V[:, 2])
        return V

    def keep(V, k):
        ok = V[:, 2] < 0.62 if k == "OdachiIron" else np.ones(len(V), bool)
        return ok & (V[:, 2] < cut) if cut is not None else ok
    weapon("Odachi_Main", dict(OdachiBlade=steel, OdachiEdge=steel, OdachiFittings=fit, OdachiIron=iron, OdachiSame=same, OdachiWrap=wrap), R, at=at, warp=warp,
           keep=keep, name=name)
    return lambda p: np.asarray(p, np.float64) @ R.T + np.asarray(at)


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


__all__ = ["A", "brass", "wood", "paper", "rapier", "odachi", "seal", "envelope", "hoop", "shaft", "toward", "unit", "rot"]
