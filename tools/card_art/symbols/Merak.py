# -*- coding: utf-8 -*-
"""메라크 — 바늘이 별을 가리키는 나침반"""
import numpy as np
from bloom import A, fill, grow, star
from gear import px, rays, shot
from lib import OPT, RH, RW, lathe, mat, mesh, tube, unit


def build():
    OPT.update(el=47, az=0, lens=80, sep=11.5, gamma=1.05, sky=0.9, amb=0.42, zj=0.02, crease=0.12, frame=[(-2.75, 0, 0), (2.75, 0, 0), (0, -2.35, 0), (0, 3.95, 0.7)])
    brass = mat("Brass", 0.58, 0.28, 0.8, hd=True, sep=0.85)
    dial = mat("Dial", 0.97, 0.9, hd=True, sep=1.1, crease=False)
    ink_ = mat("Ink", 0.0, 1.0, hatch=False, line=0.5, crease=False)
    dark = mat("Dark", 0.08, 0.5, axis=(1, 0.3, 0), sep=0.8)
    lite = mat("Lite", 0.95, 0.6, hatch=False, line=0.8)
    red = mat("Red", 0.22, 0.4, axis=(0.3, 1, 0), red=True, sep=0.7)
    steel = mat("Steel", 0.85, 0.3, 0.4, axis=(0.3, 1, 0), sep=0.8)
    # 놋쇠 갑: 둥근 배, 마디 진 테, 안으로 내려간 문자판
    lathe("Case", [(0.01, 0.0), (1.55, 0.0), (1.86, 0.08), (2.04, 0.26), (2.10, 0.46), (2.16, 0.54), (2.16, 0.62), (2.08, 0.68), (1.98, 0.70), (1.90, 0.66), (1.86, 0.56), (1.83, 0.42)], brass, n=160)
    lathe("Dial", [(0.001, 0.42), (0.9, 0.42), (1.85, 0.42)], dial, n=120)
    for r in (1.70, 1.34):
        a = np.linspace(0, 2 * np.pi, 120, endpoint=False)
        tube("Rg%.2f" % r, np.stack([r * np.cos(a), r * np.sin(a), 0 * a + 0.425], -1), 0.012, ink_, closed=True, n=6)
    def slab(name, poly, z, h, m):
        p = np.asarray(poly, np.float64)
        n = len(p)
        mesh(name, np.vstack([np.column_stack([p, np.full(n, z)]), np.column_stack([p, np.full(n, z + h)])]),
             [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], m, smooth=False)
    for k in range(32):
        w = np.radians(k * 11.25)
        r0 = 1.36 if k % 4 else 1.22
        hw = 0.016 if k % 2 else 0.032
        d, c = A(np.cos(w), np.sin(w)), A(-np.sin(w), np.cos(w))
        slab("Tk%d" % k, [d * r0 - c * hw, d * 1.67 - c * hw, d * 1.67 + c * hw, d * r0 + c * hw], 0.422, 0.008, ink_)
    # 방위 장미: 갈래마다 반은 먹, 반은 흰
    TH = np.radians(62)                                                                # 바늘이 보는 쪽(오른쪽 위 별)
    for k in range(8):
        w = np.radians(k * 45 + 0)
        R_, r_ = ((1.16, 0.30) if k % 2 == 0 else (0.80, 0.24))
        d = A(np.cos(w), np.sin(w))
        for s, m in ((1, ink_), (-1, lite)):
            e = A(np.cos(w + s * np.pi / 8), np.sin(w + s * np.pi / 8)) * r_
            slab("Ro%d%d" % (k, s), [A(0, 0), e, d * R_] if s < 0 else [A(0, 0), d * R_, e], 0.424 + 0.006 * (k % 2 == 0), 0.010, m)
    # 바늘: 등줄기가 선 마름모. 별 쪽 절반만 붉다
    d, c = A(np.cos(TH), np.sin(TH), 0), A(-np.sin(TH), np.cos(TH), 0)
    z, L, W = 0.64, 1.72, 0.27
    for s, m0, m1 in ((1, red, red), (-1, steel, dark)):
        tip, top = d * L * s + A(0, 0, z), A(0, 0, z + 0.10)
        for q, m in ((1, m0), (-1, m1)):
            e = c * W * q + A(0, 0, z)
            V = [A(0, 0, z - 0.03), tip, e, top]
            mesh("Nd%d%d" % (s, q), V, [(3, 2, 1) if s * q > 0 else (3, 1, 2)], m, smooth=False, solid=0.03)
    lathe("Hub", [(0.17, z), (0.17, z + 0.10), (0.12, z + 0.17), (0.001, z + 0.20)], brass, n=40)
    # 아래쪽 꼭지와 고리
    e = unit(A(-0.62, -0.80, 0))
    B = np.stack([np.cross(e, A(0, 0, 1.0)), e, A(0, 0, 1.0)], 1)
    Rz = np.stack([B[:, 0], B[:, 2], B[:, 1]], 1)
    lathe("Crown", [(0.10, 0), (0.10, 0.10), (0.20, 0.14), (0.22, 0.28), (0.15, 0.36), (0.001, 0.37)], brass, at=e * 2.08 + A(0, 0, 0.36), R=Rz, n=40)
    f = shot()
    # 별: 바늘이 가리키는 곳, 갑 바깥
    ctr = px(A(0, 0, z))[0]
    tip = px(d * L + A(0, 0, z))[0]
    u = (tip - ctr) / np.hypot(*(tip - ctr))
    s = px(d * 3.16 + A(0, 0, z))[0]
    big = star(4, 170, 30, 8) * [1, -1] + s
    sm = star(4, 92, 30, 53) * [1, -1] + s
    core = fill([big, sm])
    edge = grow(core, 6)
    Bk = np.zeros((RH, RW))
    rays(Bk, s, [(a, 0, o) for a, o in ((20, 52), (44, 26), (68, 52), (112, 52), (136, 26), (160, 52), (200, 48), (290, 40), (338, 52))], 118, 8)
    # 바늘 끝에서 별까지 끊긴 줄
    from gear import stroke
    a0 = px(d * 2.22 + A(0, 0, z))[0]
    for q in (0.0, 0.30):
        stroke(Bk, np.array([a0 + (s - a0) * (q + t) for t in (0.04, 0.12, 0.20)]), [3, 7, 3])
    f["black"] = np.maximum(Bk * (edge == 0), edge - core) * np.where(edge > 0, 1, f["ob"] % 30000 == 0)
    f["white"] = core
    return f
