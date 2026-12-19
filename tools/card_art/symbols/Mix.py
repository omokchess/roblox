# -*- coding: utf-8 -*-
"""섞기 — 기울인 두 병의 액이 한 플라스크에서 소용돌이로 섞임"""
import math

import numpy as np
from carve import A
from lib import OPT, ball, grid, grid_faces, mat, mesh, noise3, rot, spline, sstep, tube, unit

EL = 14


def view():
    e = math.radians(EL)
    return A(0, -math.cos(e), math.sin(e))


def glass(name, prof, m, R=np.eye(3), at=(0, 0, 0), n=200, cut=0.0):
    """유리 = 윤곽만: 카메라 쪽을 보는 면은 걷어 내고 뒷벽만 남긴다(속이 들여다보인다)"""
    p = np.asarray(prof, np.float64)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    u = np.linspace(0, s[-1], 260)
    q = np.stack([np.interp(u, s, p[:, k]) for k in (0, 1)], -1)
    for _ in range(8):
        q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    P = np.stack([q[:, :1] * np.cos(a), q[:, :1] * np.sin(a), np.repeat(q[:, 1:], n, 1)], -1) @ np.asarray(R).T + np.asarray(at)
    F = grid_faces(len(q), n, True)
    t = P.reshape(-1, 3)[F]
    N = unit(np.cross(t[:, 2] - t[:, 0], t[:, 3] - t[:, 1]))
    mid = t.mean(1)
    ax = np.asarray(at) + np.outer((mid - np.asarray(at)) @ np.asarray(R)[:, 2], np.asarray(R)[:, 2])
    N = np.where(((mid - ax) * N).sum(1, keepdims=True) < 0, -N, N)
    mesh(name, P, F[N @ view() < cut], m)


def build():
    OPT.update(el=EL, az=0, lens=80, sep=11, fill=0.97, gamma=1.0, sky=0.8, amb=0.45, crease=0.16)
    clear = mat("Clear", 1.0, 0.9, hatch=False, crease=False)
    rim = mat("Rim", 0.85, 0.2, 0.2, hd=True, sep=0.8)
    darkl = mat("DarkLiquid", 0.12, 0.35, hd=True, crease=False)
    light = mat("LightLiquid", 0.92, 0.35, hd=True, sep=1.05, crease=False)
    redl = mat("MidLiquid", 0.50, 0.4, hd=True, sep=0.9, crease=False)
    cork = mat("Cord", 0.45, 0.9, red=True, axis=(0, 0, 1), sep=0.8)
    v = view()
    e1 = A(1.0, 0, 0)
    e2 = np.cross(v, e1)                                                             # 화면 위쪽
    e2 = e2 * np.sign(e2[2])

    RB, C, LV = 1.42, A(0, 0, 1.36), 2.05                                            # 배 반지름, 가운데, 액 높이
    prof = [(0.02, 0.06), (0.55, 0.05), (0.70, 0.12)] + [(RB * math.sin(w), 1.36 - RB * math.cos(w)) for w in np.linspace(0.62, 2.78, 60)] + [(0.40, 2.95), (0.385, 3.20), (0.42, 3.42)]
    glass("Flask", prof, clear)
    t = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    tube("Lip", np.stack([0.46 * np.cos(t), 0.46 * np.sin(t), 0 * t + 3.46], -1), 0.075, rim, closed=True, n=20)

    # 액: 유리보다 조금 안쪽의 공. 앞면 한가운데로 빨려 드는 소용돌이 무늬(어두운 액 / 맑은 액 / 붉은 실 한 줄)
    r = RB - 0.085
    nv, nu = 1000, 2000
    th = np.linspace(0.0, np.pi, nv)[:, None]
    ph = np.linspace(0, 2 * np.pi, nu, endpoint=False)[None]
    P = np.stack([r * np.sin(th) * np.cos(ph), r * np.sin(th) * np.sin(ph), -r * np.cos(th) + 0 * ph], -1) + C
    P[..., 2] = np.maximum(P[..., 2], 0.11)
    F = grid_faces(nv, nu, True)
    mid = P.reshape(-1, 3)[F].mean(1)
    cen = C + A(0.05, 0, -0.16)

    def swirl(Q):
        x, y = (Q - cen) @ e1, (Q - cen) @ e2
        rho = np.hypot(x, y) + 1e-6
        ang = np.arctan2(y, x)
        return rho, ang, ang + 2.6 * np.log(rho + 0.10) + 0.22 * noise3(np.stack([x, y, 0 * x], -1), 1.6, 5)

    rho, ang, f = swirl(mid)
    f = (f + 0.9) % (2 * np.pi)
    pick = np.where((f < 2.45), 0, 1)                                                 # 어두운 팔
    pick = np.where((f > 3.55) & (f < 5.0) & (np.abs(f - 4.25) < 0.30 + 0.12 * rho), 0, pick)          # 가는 어두운 팔
    pick = np.where((f > 2.60) & (f < 2.60 + 0.30), 2, pick)                           # 붉은 실
    rv, av, _ = swirl(P)
    k = 2.6 * rv / (rv + 0.10)                                                         # 나선의 접선: dphi = -k drho/rho
    tr, ta = np.ones_like(rv), -k
    n_ = np.hypot(tr, ta)
    tr, ta = tr / n_, ta / n_
    hd = ((tr * np.cos(av) - ta * np.sin(av))[..., None] * e1 + (tr * np.sin(av) + ta * np.cos(av))[..., None] * e2)
    Nn = unit(P - C)
    hd = hd - (hd * Nn).sum(-1, keepdims=True) * Nn
    ok = (mid[:, 2] < LV) & (((mid - C) @ v) > -0.25)
    for i, m in enumerate((darkl, light, redl)):
        o = mesh("Liquid%d" % i, P, F[ok & (pick == i)], m, hd=hd)
        o.pass_index = 500 + i
    # 액 윗면: 가운데가 꺼진 소용돌이
    rt = math.sqrt(r * r - (LV - 1.36) ** 2)
    rr = np.linspace(0.001, 1, 220)[:, None]
    tt = np.linspace(0, 2 * np.pi, 400, endpoint=False)[None]
    z = LV - 0.26 * np.exp(-(rr / 0.30) ** 2) + 0.028 * np.sin(tt * 2 + 9 * np.log(rr + 0.12)) * sstep(0, 0.2, rr)
    grid("Top", np.stack([rt * rr * np.cos(tt), rt * rr * np.sin(tt), z], -1), light, cu=True, hd="u")

    # 두 병: 왼쪽은 목이 긴 물약병, 오른쪽은 네모진 약병
    def bottle(nm, mouth, deg, prof, level_m, sq=False):
        R = rot((0, 1, 0), deg)
        top = max(p_[1] for p_ in prof)
        at = np.asarray(mouth) - R @ A(0, 0, top)
        glass(nm, prof, clear, R=R, at=at, n=160)
        tube(nm + "Lip", np.stack([0.165 * np.cos(t), 0.165 * np.sin(t), 0 * t + top], -1) @ R.T + at, 0.045, rim, closed=True, n=16)
        # 병 속의 액: 기울어진 병에서도 윗면은 수평. 병 안쪽 공간을 높이로 자른다
        p_ = np.asarray(prof, np.float64)
        s = np.linspace(0, 1, 200)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p_, axis=0), axis=1))])
        q = np.stack([np.interp(s * L[-1], L, p_[:, j]) for j in (0, 1)], -1)
        w = np.linspace(0, 2 * np.pi, 240, endpoint=False)
        B = np.stack([np.maximum(q[:, :1] - 0.045, 0.002) * np.cos(w), np.maximum(q[:, :1] - 0.045, 0.002) * np.sin(w), np.repeat(q[:, 1:], 240, 1)], -1) @ R.T + at
        lv = mouth[2] + 0.10
        hdv = np.gradient(B, axis=0)
        B[..., 2] = np.minimum(B[..., 2], lv)                                          # 수평면 위는 눌러 윗면이 된다
        grid(nm + "Liq", B, level_m, cu=True, hd="u")
        return R, at

    pl = [(0.02, 0.0), (0.40, 0.0), (0.50, 0.08), (0.52, 0.45), (0.45, 0.72), (0.24, 0.92), (0.145, 1.04), (0.135, 1.36)]
    pr = [(0.02, 0.0), (0.42, 0.0), (0.46, 0.05), (0.46, 0.78), (0.40, 0.88), (0.18, 0.96), (0.14, 1.04), (0.14, 1.30)]
    bottle("BotL", (-0.62, 0.0, 4.22), 118, pl, darkl)
    bottle("BotR", (0.66, 0.0, 4.30), -116, pr, redl)

    # 흘러내리는 두 줄기(목 안까지)
    for nm, pts, w0, m in (("StL", [(-0.64, -0.02, 4.12), (-0.42, -0.04, 4.04), (-0.24, -0.04, 3.72), (-0.17, -0.02, 3.2), (-0.13, 0, 2.5), (-0.10, 0, 1.95)], 0.085, darkl),
                           ("StR", [(0.68, -0.02, 4.20), (0.45, -0.05, 4.12), (0.25, -0.05, 3.78), (0.15, -0.03, 3.2), (0.12, 0, 2.5), (0.09, 0, 1.95)], 0.070, redl)):
        c = spline(pts, 120)
        s = np.linspace(0, 1, 120)
        tube(nm, c, w0 * (1.15 - 0.35 * s) * (1 + 0.10 * np.sin(s * 22)), m, n=24)
    for k, (x, y, z, rd) in enumerate(((-0.62, -0.3, 3.62, 0.055), (0.60, -0.3, 3.75, 0.050))):
        ball("Dp%d" % k, (x, y, z), rd, (darkl, redl)[k], 16, sq=(0.85, 0.85, 1.2))
    # 받침 고리(짚을 꼰 것)
    w = np.linspace(0, 2 * np.pi, 400, endpoint=False)
    for j in range(3):
        g = 0.095
        c = np.stack([(0.98 + g * np.cos(14 * w + j * 2.094)) * np.cos(w), (0.98 + g * np.cos(14 * w + j * 2.094)) * np.sin(w), 0.16 + g * np.sin(14 * w + j * 2.094)], -1)
        tube("Ring%d" % j, c, 0.092, cork, closed=True, n=12)
