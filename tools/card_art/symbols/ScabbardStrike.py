# -*- coding: utf-8 -*-
"""검집 타격 — 빈 칼집 끝이 돌판을 찍어 낸 거미줄 금"""
import numpy as np
from lib import OPT, fbm3, grid, mat, noise3, rock, spline, sstep, tube, unit


def build():
    OPT.update(el=41, az=6, lens=62, sep=13)
    stone = mat("Stone", 0.72, 0.9, axis=(0.25, 1, 0.5), line=1.0)
    side_m = mat("StoneSide", 0.42, 0.95, hd=True, sep=1.0)
    lacq = mat("Lacquer", 0.20, 0.24, 0.85, hd=True, crease=False, sep=0.9)
    horn = mat("Horn", 0.62, 0.35, hd=True)
    metal = mat("Metal", 0.9, 0.25, 1.0, hd=True)
    hole = mat("Hole", 0.0, 1.0, hd=True)
    cord = mat("Cord", 0.35, 0.7, hd=True, red=True, sep=0.8)
    top = 1.25
    rng = np.random.default_rng(5)

    # 돌판: 방사 금 아홉 + 거미줄 가로 금, 조각마다 조금씩 들리고 기움
    nr, na = 330, 1500
    ang = np.linspace(0, 2 * np.pi, na, endpoint=False)
    t = np.linspace(0, 1, nr)[:, None]
    # 모난 둘레(손 좌표: 각도, 반지름) — 꼭짓점 사이는 곧은 변
    ea = np.radians([5, 38, 66, 98, 130, 160, 196, 222, 250, 281, 305, 334, 365])
    er = np.array([5.1, 4.1, 4.5, 3.7, 4.3, 4.9, 4.1, 5.0, 3.9, 4.8, 3.95, 4.3, 5.1])
    ex, ey = np.interp(ang, ea, er * np.cos(ea), period=2 * np.pi), np.interp(ang, ea, er * np.sin(ea), period=2 * np.pi)
    edge = np.hypot(ex, ey) + 0.26 * noise3(np.stack([np.cos(ang) * 4, np.sin(ang) * 4, ang * 0], -1), 1, 8)
    edge += 0.13 * np.round(2.5 * noise3(np.stack([np.cos(ang) * 13, np.sin(ang) * 13, ang * 0], -1), 1, 12)) / 2.5
    edge = np.interp(ang, np.unwrap(np.arctan2(ey, ex)) % (2 * np.pi), edge, period=2 * np.pi)
    r = t * edge
    rad = np.radians([8, 47, 84, 121, 163, 205, 242, 283, 324])
    k = len(rad)
    knots = np.linspace(0, 5.2, 9)
    off = rng.uniform(-0.085, 0.085, (k, 9)) + np.cumsum(rng.normal(0, 0.03, (k, 9)), 1)
    off[:, 0] = 0
    A = np.stack([rad[i] + np.interp(r, knots, off[i]) for i in range(k)], -1)           # 금마다 그 반지름에서의 각
    da = (ang[None, :, None] - A + np.pi) % (2 * np.pi) - np.pi
    reach = np.array([5, 3.6, 5, 3.2, 5, 5, 3.9, 5, 3.4])
    wid = np.clip(0.155 * (1 - r[..., None] / (reach + 0.2)), 0, 1) * (r[..., None] < reach)
    dist = np.abs(da) * r[..., None]
    groove = np.max(1 - sstep(0.5, 1.0, dist / (wid + 1e-6)), -1)
    nxt = np.where(da >= 0, da, da + 2 * np.pi)
    sec = nxt.argmin(-1)                                                                   # 어느 조각 부채꼴인지
    lo = np.take_along_axis(nxt, sec[..., None], -1)[..., 0]
    hi = -np.take_along_axis(np.where(da < 0, da, da - 2 * np.pi), ((sec + 1) % k)[..., None], -1)[..., 0]
    u = lo / (lo + hi + 1e-9)
    ring = np.array([1.05, 1.95, 3.0])
    jit = rng.uniform(-0.2, 0.2, (3, k + 1)) * ring[:, None] * 0.9
    jit[:, k] = jit[:, 0]
    cell = np.zeros(r.shape)
    for j in range(3):
        rho = ring[j] + jit[j][sec] * (1 - u) + jit[j][sec + 1] * u + 0.07 * ring[j] * np.abs((u * 2.7 + j * 0.3 + sec * 0.37) % 1 - 0.5) - 0.03 * ring[j]
        on = rng.random(k)[sec] < (1.0, 0.8, 0.5)[j]
        g = 1 - sstep(0.5, 1.0, np.abs(r - rho) / ((0.085 - 0.018 * j) * (0.45 + 0.55 * np.abs(2 * u - 1))))
        groove = np.maximum(groove, g * on)
        cell += (r > rho)
    cid = (sec * 5 + cell).astype(int)
    lift = rng.uniform(-0.08, 0.14, 60)[cid] * np.exp(-r / 3.2)
    tx, ty = rng.normal(0, 0.24, 60)[cid], rng.normal(0, 0.24, 60)[cid]
    X, Y = r * np.cos(ang), r * np.sin(ang)
    P = np.stack([X, Y, X * 0], -1)
    z = top + lift + (tx * X + ty * Y) * np.exp(-r / 2.0) * 0.5 + 0.10 * fbm3(P, 0.9, 4) - 0.10 * groove
    z -= 0.30 * np.exp(-(r / 0.42) ** 2)                                                   # 찍힌 자리
    z -= (0.16 + 0.22 * np.clip(noise3(np.stack([np.cos(ang) * 5, np.sin(ang) * 5, ang * 0], -1), 1, 33), 0, 1)) * sstep(0.90, 1.0, t)                                                        # 닳은 모서리
    # 금은 뚫어서 아래 먹이 그대로 보이게(그늘로 두면 두 줄 테두리로 갈린다)
    grid("Top", np.dstack([X, Y, z]), stone, cu=True, keep=groove < 0.35)
    grid("Ink", np.dstack([X, Y, z - 0.10])[:-12:6, ::10], mat("Ink", 0.0, 1.0, crease=False), cu=True)
    # 옆면: 세로로 쪼갠 돌결(아래로 조금 벌어짐)
    nw = 60
    tt = np.linspace(0, 1, nw)[:, None]
    facet = np.round(noise3(np.stack([np.cos(ang) * 7, np.sin(ang) * 7, ang * 0], -1), 1, 21) * 3) / 3
    chip_ = 0.10 * np.abs(noise3(np.stack([np.cos(ang) * 9 + 0 * tt, np.sin(ang) * 9 + 0 * tt, tt * 3.0 + 0 * ang], -1), 1, 5))
    gr = 1 + tt * 0.05 + (0.060 * facet * np.sin(np.pi * np.clip(tt * 1.3, 0, 1)) - chip_ * 0.6 * np.sin(np.pi * tt))
    cut = np.max(1 - sstep(0.3, 1.0, np.abs(da[-1]) * r[-1][:, None] / 0.07) * 1.0 - (reach < 5), -1)          # 옆면까지 내려간 금
    gr = gr - 0.10 * np.clip(cut, 0, 1) * (1 - tt) ** 0.7
    zz = z[-1] * (1 - tt) + 0 * gr
    grid("Side", np.dstack([X[-1] * gr, Y[-1] * gr, zz]), side_m, cu=True, hd="v")

    # 칼집: 끝이 (0,0)에 꽂히고 왼쪽 위·앞으로 기운다
    L = 9.4
    up = unit(np.array([-0.80, -0.30, 0.62]))
    side = unit(np.cross(up, [0, 0, 1.0]))           # 넓은 면 쪽
    thin = np.cross(side, up)
    s = lambda v: np.asarray(v, np.float64)

    WD, TH = 0.56, 0.31                              # 납작한 타원 단면(관처럼 보이지 않게)

    def at(v):
        v = s(v)[..., None]
        bow = -0.36 * (1 - (2 * v / L - 1) ** 2)      # 칼집 휨(sori)
        return np.array([0, 0, top - 0.22]) + up * v - thin * bow

    def skin(name, rows, m, n=72, hd="u"):
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        c, d = np.cos(a), np.sin(a)
        c, d = np.sign(c) * np.abs(c) ** 0.9, np.sign(d) * np.abs(d) ** 0.9
        rows = np.asarray(rows, np.float64)
        p = at(rows[:, 0])[:, None] + rows[:, 1, None, None] * (WD * c[None, :, None] * thin + TH * d[None, :, None] * side)
        return grid(name, p, m, cu=True, hd=hd)

    v = np.linspace(1.05, L - 0.62, 60)
    skin("Body", np.stack([v, 0.94 + 0.10 * v / L], -1), lacq)
    skin("Cap", [(0.0, 0.001), (0.0, 0.35), (0.04, 0.6), (0.14, 0.8), (0.32, 0.95), (0.55, 1.03), (0.95, 1.04), (0.98, 1.14), (1.12, 1.14), (1.15, 1.04), (1.15, 0.9)], metal)
    skin("Band", [(5.35, 0.9), (5.35, 1.12), (5.40, 1.16), (5.55, 1.16), (5.6, 1.12), (5.6, 0.9)], metal)
    skin("Mouth", [(L - 0.66, 0.9), (L - 0.66, 1.14), (L - 0.58, 1.2), (L - 0.08, 1.2), (L, 1.12), (L + 0.01, 0.9), (L + 0.012, 0.001)], horn)
    # 빈 칼 구멍: 등은 넓고 날 쪽은 뾰족한 칼 단면 그대로
    e = np.array([(-0.50, 0), (-0.42, 0.10), (-0.1, 0.155), (0.25, 0.15), (0.42, 0.10), (0.45, 0), (0.42, -0.10), (0.25, -0.15), (-0.1, -0.155), (-0.42, -0.10)])
    e = spline(e, 60, closed=True)
    c0 = at([L + 0.03])[0]
    rows = [c0 + k_ * 0.86 * (e[:, :1] * thin + e[:, 1:] * side) for k_ in (1.0, 0.5, 0.01)]
    grid("Hole", np.array(rows), hole, cu=True)

    # 고리(쿠리카타)와 끈: 감고 매듭지어 늘어뜨림
    kn = 6.55
    for j, off_ in enumerate((-0.14, 0.0, 0.14)):
        a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        p = at(np.full(48, kn + off_)) + 1.12 * (WD * np.cos(a)[:, None] * thin + (TH + 0.02) * np.sin(a)[:, None] * side)
        tube("Wrap%d" % j, p, 0.085, cord, closed=True, n=10)
    base = at(kn) - 0.38 * side + 0.02 * thin
    down = np.array([0, 0, -1.0])
    for j, (dx, ln) in enumerate(((0.10, 1.75), (-0.32, 1.35))):
        pts = [base, base - side * 0.22 + down * 0.25, base - side * 0.25 + down * 0.8 + np.array([dx * 0.6, 0, 0]),
               base - side * 0.2 + down * ln + np.array([dx, 0, 0])]
        q = spline(pts, 40)
        tube("Tail%d" % j, q, np.where(np.arange(40) > 34, 0.12, 0.075), cord, n=10)

    # 튀는 돌조각(손 좌표)
    chip = mat("Chip", 0.7, 0.9, axis=(0.3, 0.4, 1), sep=0.85)
    for j, (x, y, zc, rr) in enumerate(((1.5, 1.6, 4.0, 0.50), (3.0, 1.6, 4.3, 0.38), (4.1, 0.9, 3.5, 0.28), (0.5, 1.8, 4.9, 0.27),
                                        (2.4, 1.8, 5.5, 0.22), (-1.5, -2.9, 1.42, 0.34), (0.75, -3.5, 1.38, 0.22))):
        rock("Chip%d" % j, (x, y, zc), rr, chip, 30 + j)
