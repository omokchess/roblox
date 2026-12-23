# -*- coding: utf-8 -*-
"""ability/workshop.py — 인형사·월 브레이커 능력 카드가 같이 쓰는 것. (2026-12-24) `from workshop import *` 하나로 장면 도구를 다 가져온다.
  tassel 술   pillow 통통한 베개   patch 돌려 깎은 몸에 덧그린 무늬   yarn 꼰 실   head 화살촉(펜)   card 놀이패
  rubble 돌조각 무더기   wall 벽돌 쌓기(손으로 뺀 자리)   stone/broke 돌 재질   mallet 나무망치"""
import numpy as np
from bloom import star, tongue
from carve import box, brick, cap, chain, ell, planes, scoops, sdf, shard, smax, smin
from gear import aim, back, bend, black, caster, links, px, shot, stitches, stroke, whole
from lib import OPT, ball, fbm3, grid, lathe, mat, mesh, noise3, rock, seg_dist, spline, sstep, tube
from props import *
from stars import flame, flat_star, pen_star

_marks = marks


def marks(draw, over=None):
    """props.marks 와 같되, 지평선에 남는 땅 부스러기 획을 지운다"""
    f = _marks(draw, over)
    g = f["ob"] == 30000
    if g.any():
        y = np.arange(len(g))[:, None] < 0.42 * len(g)
        f["lum"] = np.where(g & y, np.percentile(f["lum"][g], 95), f["lum"])
    return f


def yarn(name, pts, r, m, pitch=0.16, n=10):
    """두 올을 꼰 실"""
    p = np.asarray(pts, np.float64)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    k = max(8, int(s[-1] / 0.03))
    q = np.stack([np.interp(np.linspace(0, s[-1], k), s, p[:, i]) for i in range(3)], -1)
    return tube(name, q, r * (1 + 0.14 * np.abs(np.sin(np.linspace(0, s[-1], k) * np.pi / pitch))), m, n=n)


def tassel(name, at, k, m, d=(0, 0, -1)):
    """술: 매듭 구슬, 조인 목, 벌어진 올. at 은 매달린 자리, d 늘어진 쪽"""
    R = toward(d, (1, 0, 0) if abs(unit(d)[0]) < 0.9 else (0, 1, 0))
    ball(name + "B", np.asarray(at) + R @ A(0, 0, 0.10) * k, 0.10 * k, m, 14)
    a = np.linspace(0, 2 * np.pi, 72, endpoint=False)[None]
    z = np.linspace(0, 1, 16)[:, None]
    r = np.interp(z, [0, 0.12, 0.2, 0.5, 1], [0.05, 0.12, 0.09, 0.13, 0.17]) * (1 + 0.13 * np.cos(a * 9) * z)
    P = np.stack([r * np.cos(a), r * np.sin(a), 0.16 + 0.62 * z + 0.03 * np.sin(a * 5) * z], -1) * k
    return grid(name + "S", P @ R.T + np.asarray(at), m, cu=True, hd="v")


def pillow(name, at, R, w, h, t, m, cord=None, seed=0, sub=60):
    """통통한 베개: 네 귀가 뾰족하고 변이 안으로 조금 든다. 국소 z = 두께"""
    u, v = np.meshgrid(np.linspace(-1, 1, sub), np.linspace(-1, 1, sub))
    x, y = u * (1 - 0.10 * (1 - v * v) * np.abs(u)), v * (1 - 0.10 * (1 - u * u) * np.abs(v))
    f = ((1 - np.abs(u) ** 2.6) * (1 - np.abs(v) ** 2.6)) ** 0.5
    n = fbm3(np.stack([u, v, 0 * u], -1), 2.2, seed, 3)
    for s in (-1, 1):
        P = np.stack([x * w / 2, y * h / 2, s * t / 2 * f * (1 + 0.10 * n)], -1)
        grid("%s%d" % (name, s), P @ np.asarray(R).T + np.asarray(at), m, hd="u")
    if cord:
        i = np.linspace(-1, 1, 30)
        e = np.concatenate([np.stack(q, -1) for q in ((i, 0 * i - 1), (0 * i + 1, i), (-i, 0 * i + 1), (0 * i - 1, -i))])
        X = np.stack([e[:, 0] * (1 - 0.10 * (1 - e[:, 1] ** 2)) * w / 2, e[:, 1] * (1 - 0.10 * (1 - e[:, 0] ** 2)) * h / 2, 0 * e[:, 0]], -1)
        tube(name + "C", X @ np.asarray(R).T + np.asarray(at), 0.035, cord, closed=True, n=8)


def patch(name, prof, z0, rz, aw, m, at=(0, 0, 0), a0=-90, lift=1.012, p=2.0, smooth=120, R=np.eye(3)):
    """돌려 깎은 몸(prof) 앞에 덧댄 무늬 조각: 높이 z0±rz, 각 a0±aw(도) 의 둥근(p=2)·네모난(p 큼) 조각"""
    q = spline(np.asarray([(r, z, 0) for r, z in prof], float), smooth)
    s, t = np.meshgrid(np.linspace(-1, 1, 40), np.linspace(-1, 1, 40))
    k = np.maximum(np.abs(s), np.abs(t)) / np.maximum((np.abs(s) ** p + np.abs(t) ** p) ** (1 / p), 1e-6)
    s, t = s * k, t * k
    z = z0 + rz * t
    o = np.argsort(q[:, 1], kind="stable")
    r = np.interp(z, q[o, 1], q[o, 0]) * lift
    a = np.radians(a0 + aw * s)
    P = np.stack([r * np.cos(a), r * np.sin(a), z], -1)
    return grid(name, P @ np.asarray(R).T + np.asarray(at), m, hd="u")


def head(B, a, b, r=20, w=8):
    """펜 화살촉: 장면 자리 a → b 쪽, r 픽셀"""
    p, q = px([a, b])
    d = (q - p) / (np.linalg.norm(q - p) + 1e-9)
    n = A(-d[1], d[0])
    for s in (-1, 1):
        stroke(B, np.array([q, q - d * r + n * s * r * 0.62]), (w, w * 0.5))


def card(name, c, x, y, w, h, mp, pip, half=0.012, kind=0):
    """놀이패: c 가운데, x·y 두 변 쪽. 앞면에 마름모(kind 0) 하나"""
    R = np.stack([unit(x), unit(y - unit(x) * (np.asarray(y) @ unit(x))), np.zeros(3)], 1)
    R[:, 2] = np.cross(R[:, 0], R[:, 1])
    cutout(name, [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], half, mp, R, c, r=0.005, vox=h / 90)
    for s in (-1, 1):
        cutout(name + "p%d" % s, [(0, -0.22 * h), (0.24 * w, 0), (0, 0.22 * h), (-0.24 * w, 0)], 0.005, pip, R, np.asarray(c) + R[:, 2] * s * (half + 0.004), r=0.002, vox=h / 90)


# ── 돌 ────────────────────────────────────────────


def stone(name="Stone", tone=0.78, axis=(0.25, 0.9, 0.55), **kw):
    return mat(name, tone, 0.9, axis=unit(axis), **kw)


def broke(name="Broke", tone=0.46, **kw):
    return mat(name, tone, 0.95, axis=unit([0.9, 0.2, 0.35]), **dict(dict(sep=0.95), **kw))


def rubble(name, spec, m, seed=0):
    """돌조각들: (x, y, z, 크기)"""
    for i, (x, y, z, r) in enumerate(spec):
        shard("%s%d" % (name, i), A(x, y, z), r, m[i % len(m)] if isinstance(m, (list, tuple)) else m, seed + i)


def wall(name, rows, m, L=0.62, H=0.30, D=0.42, at=(0, 0, 0), R=np.eye(3), seed=0, gap=0.012, m2=None, red=()):
    """벽돌 쌓기: rows 는 아래부터 줄마다 '칸 문자' — # 벽돌, . 빈칸, = 반 토막. 홀수 줄은 반 칸 밀린다. red = {(줄, 칸)} 은 m2"""
    k = 0
    for j, row in enumerate(rows):
        x = 0.0 if j % 2 == 0 or row[0] == "=" else L / 2
        for i, c in enumerate(row):
            w = L / 2 if c in "=-" else L
            if c in "#=":
                rng = np.random.default_rng(seed + k)
                p = A(x + w / 2, rng.uniform(-0.02, 0.02), H * (j + 0.5))
                brick("%s%d_%d" % (name, j, i), np.asarray(at) + R @ p, (w - gap, D, H - gap), m2 if (j, i) in red else m, seed + k, R=np.asarray(R) @ rot((0, 0, 1), rng.uniform(-1.5, 1.5)), chip=0.05, r=0.02)
            x += w
            k += 1


def mallet(name, at, z, x, m, mh, k=1.0, L=1.7, r=0.30, w=0.95, band=None):
    """나무망치: at 자루 끝, z 자루 쪽(머리는 끝에), x 머리가 뻗는 쪽"""
    R = toward(z, x)
    at = np.asarray(at, float)
    shaft(name + "H", [(0.001, 0), (0.075, 0.01), (0.085, 0.12), (0.065, 0.5), (0.06, L), (0.001, L)] * A(k, k), mh, at=at, R=R, n=24, smooth=60)
    X = np.stack([R[:, 1], R[:, 2], R[:, 0]], 1)
    lathe(name + "M", np.array([(0.001, -w / 2), (r * 0.90, -w / 2), (r, -w / 2 + 0.05), (r * 1.04, 0), (r, w / 2 - 0.05), (r * 0.90, w / 2), (0.001, w / 2)]) * k, m, n=60, at=at + R @ A(0, 0, L * k), R=X)
    if band:
        for s in (-1, 1):
            lathe("%sB%d" % (name, s), np.array([(r * 1.01, s * w * 0.32 - 0.05), (r * 1.09, s * w * 0.32 - 0.045), (r * 1.09, s * w * 0.32 + 0.045), (r * 1.01, s * w * 0.32 + 0.05)]) * k, band, n=60, at=at + R @ A(0, 0, L * k), R=X)
    return R


# ── 월 메이슨·월 필그림 ───────────────────────────
#  true_hammer/true_chisel/true_nail  게임 무기 1:1(k 는 통째 배율)   block 정으로 다듬은 네모 돌   candle 초(불꽃·심지)   small_nail 살림 못   cable 굵은 사슬


def _wm(ax, tag):
    return lambda n, t, r=0.35, me=0.6, **k: mat(tag + n, t, r, me, **dict(dict(axis=ax, sep=0.8), **k))


def true_hammer(R, at, k=1.0, tag="Hm"):
    """석공 망치 1:1. z -0.53(자루 끝) → 2.53(머리), 머리는 ±y(+y 가 뭉툭한 쪽 -0.95, -y 0.82)"""
    m = _wm(np.asarray(R)[:, 2], tag)
    return whole("MasonHammer_Main", dict(MasonAsh=m("Ash", 0.66, 0.7, 0, crease=False), MasonLeather=m("Lt", 0.34, 0.75, 0, red=True, sep=0.75), MasonIron=m("Ir", 0.24, axis=unit(np.asarray(R) @ A(0, 1, 0.1))),
                                          MasonEdge=m("Ed", 0.92, 0.3, 0.4, axis=unit(np.asarray(R) @ A(0, 1, 0.1))), MasonBrass=m("Br", 0.8, 0.3, line=0.7)), R, at=at, k=k, name=tag)


def true_chisel(R, at, k=1.0, tag="Cz"):
    """석공 정 1:1. z -1.02(날) → 0.72(머리)"""
    m = _wm(np.asarray(R)[:, 2], tag)
    return whole("MasonHammer_Off", dict(MasonSteel=m("St", 0.62, 0.3), MasonIron=m("Ir", 0.24, 0.35, 0.7), MasonEdge=m("Ed", 0.95, 0.3, 0.4), MasonLeather=m("Lt", 0.34, 0.75, 0, red=True, sep=0.75),
                                         MasonBrass=m("Br", 0.8, 0.3, line=0.6)), R, at=at, k=k, name=tag)


def true_nail(R, at, k=1.0, tag="Nl", rag=True, lit=0.22):
    """순례자의 못 1:1. z -0.57(머리) → 2.87(끝)"""
    m = _wm(np.asarray(R)[:, 2], tag)
    return whole("PilgrimNails_Main", dict(NailIron=m("Ir", lit, 0.4, 0.5, crease=False), NailHead=m("Hd", 0.20, 0.4, 0.5, axis=unit(np.asarray(R) @ A(0.3, 0.2, 1)), sep=0.75), NailWorn=m("Wo", 0.8, 0.35, 0.5),
                                           NailCloth=m("Rg", 0.36, 0.8, 0, red=rag, sep=0.75), NailCord=m("Cd", 0.75, 0.8, 0, line=0.7, sep=0.7), NailTag=m("Tg", 0.85, 0.3, line=0.7, sep=0.7)), R, at=at, k=k, name=tag)


def block(name, at, size, m, seed=0, R=np.eye(3), margin=0.12, chip=0.05, vox=None):
    """다듬은 네모 돌: 가장자리 띠는 곱게, 안쪽은 정 자국. at 은 가운데"""
    h = np.asarray(size, float) / 2
    rng = np.random.default_rng(seed)
    cuts = []
    for _ in range(4):
        n = unit(rng.choice([-1, 1], 3) * rng.uniform(0.4, 1, 3))
        cuts.append((n, np.abs(n) @ h - rng.uniform(0.3, 1.3) * chip))

    def rough_(V):
        d = np.sort(h - np.abs(V), axis=-1)[:, 1]                    # 가까운 모서리까지
        return sstep(margin * 0.8, margin * 1.15, d) * (0.012 + scoops(V, 0.20, 0.035, seed)) + 0.006 * fbm3(V, 4, seed, 3)
    return sdf(name, lambda P: planes(P, box(P, h, 0.02), cuts), -h - 0.05, h + 0.05, vox or max(h.max() / 80, 0.011), m, disp=rough_, R=R, at=at)


def candle(name, at, h, r, wax, fl=None, core=None, k=1.0, wick=None):
    """초 하나. fl 불꽃 재질을 주면 켜진다"""
    at = np.asarray(at, float)
    lathe(name, [(0.001, 0), (r, 0), (r, h - 0.02), (r * 0.94, h), (r * 0.6, h - 0.03), (0.001, h - 0.04)], wax, n=40, at=at)
    tube(name + "w", np.array([at + A(0, 0, h - 0.05), at + A(0, 0, h + 0.08 * k)]), 0.018 * k ** 0.5, wick or black(name + "w"), n=6)
    if fl:
        flame(name + "f", at + A(0, 0, h + 0.05 * k), 0.42 * k, 0.105 * k, fl, core)


def small_nail(name, tip, d, L, m, r=0.045, head_=2.3, crook=0.0, side=(1, 0, 0)):
    """살림 못: 끝 tip, 머리 쪽 d. crook 굽은 정도"""
    tip, d, side = np.asarray(tip, float), unit(d), unit(side)
    t = np.linspace(0, 1, 30)
    p = tip + np.outer(t * L, d) + np.outer(crook * L * np.maximum(t - 0.35, 0) ** 1.6 * 2, side)
    tube(name, p, np.interp(t, [0, 0.14, 1], [0.004, r, r]), m, n=10)
    e = unit(p[-1] - p[-3])
    lathe(name + "H", np.array([(0.001, -0.03), (head_, -0.03), (head_ * 1.08, 0.35), (head_, 0.8), (0.001, 0.9)]) * r, m, n=24, at=p[-1], R=toward(e, side if abs(e @ side) < 0.9 else (0, 1, 0)))
    return p[-1]
