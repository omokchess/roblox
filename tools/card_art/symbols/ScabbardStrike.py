# -*- coding: utf-8 -*-
"""검집 타격 — 대태도의 빈 칼집(게임 비율 그대로) 끝이 돌판을 찍어 낸 거미줄 금"""
import bpy
import numpy as np
from gear import aim, verts, whole
from lib import OPT, fbm3, grid, mat, noise3, rock, sstep, unit


def build():
    OPT.update(el=41, az=6, lens=62, sep=13)
    stone = mat("Stone", 0.72, 0.9, axis=(0.25, 1, 0.5), line=1.0)
    side_m = mat("StoneSide", 0.42, 0.95, hd=True, sep=1.0)
    ax = unit(np.array([-0.88, -0.16, 0.50]))
    lacq = mat("Lacquer", 0.22, 0.24, 0.6, axis=ax, crease=False, sep=0.85)
    metal = mat("Metal", 0.9, 0.25, 0.8, axis=ax, sep=0.8)
    cord = mat("Cord", 0.35, 0.7, axis=ax, red=True, sep=0.75)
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

    # 칼집: 대태도의 것 그대로(통째로만 키움). 끝이 (0,0)에 꽂히고 왼쪽 위로 기운다
    K = 1.72
    up = unit(np.array([-0.88, -0.16, 0.50]))
    R = aim(-up, (0.45, 0.10, 0.85))
    v = verts(whole("Odachi_Off", dict(OdachiSaya=lacq), R, k=K)[0]) @ R                    # 무기 자리(배율 K)의 점들
    tip = v[v[:, 2] > 4.80 * K].mean(0)
    at = np.array([0, 0, top - 0.25]) - R @ (tip + np.array([0, 0, 0.12 * K]))
    bpy.data.objects.remove(bpy.data.objects["OdachiSaya"])
    whole("Odachi_Off", dict(OdachiSaya=lacq, OdachiFittings=metal, OdachiSageo=cord), R, at, k=K)

    # 튀는 돌조각(손 좌표)
    chip = mat("Chip", 0.7, 0.9, axis=(0.3, 0.4, 1), sep=0.85)
    for j, (x, y, zc, rr) in enumerate(((1.5, 1.6, 4.0, 0.50), (3.0, 1.6, 4.3, 0.38), (4.1, 0.9, 3.5, 0.28), (0.5, 1.8, 4.9, 0.27),
                                        (2.4, 1.8, 5.5, 0.22), (-1.5, -2.9, 1.42, 0.34), (0.75, -3.5, 1.38, 0.22))):
        rock("Chip%d" % j, (x, y, zc), rr, chip, 30 + j)
