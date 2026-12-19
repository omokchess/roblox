# -*- coding: utf-8 -*-
"""환락의 춤 — 조종대의 실에 매달려 춤추는 빈 무도화 한 켤레(밖으로 날리는 붉은 끈)"""
import numpy as np
from bloom import A, sheet
from carve import sdf
from lib import OPT, ball, fbm3, mat, rot, sstep, tube, unit


def build():
    OPT.update(el=8, az=0, lens=90, sep=11, ground=False, fill=0.95, gamma=1.05, sky=0.85, amb=0.45, zj=0.015, crease=0.14)
    satin = mat("Satin", 0.80, 0.3, 0.1, hd=True, sep=0.95, crease=False)
    lining = mat("Lining", 0.12, 0.9, axis=(0, 0, 1), sep=0.8, crease=False)
    rib = mat("Ribbon", 0.36, 0.4, hd=True, red=True, sep=0.8, crease=False)
    wood = mat("Wood", 0.42, 0.6, hd=True, sep=0.8, crease=False)
    thr = mat("Thread", 0.0, 1.0, hatch=False, line=0.28)
    brass = mat("Brass", 0.8, 0.3, 0.7, axis=(0, 0, 1), sep=0.7)

    # 무도화(국소): u 는 코끝 0 → 뒤꿈치 2.5, v 는 발등 쪽(+)·바닥(-), w 는 좌우
    KU = [0.0, 0.06, 0.30, 0.70, 1.20, 1.70, 2.20, 2.42, 2.55]
    HW = [0.22, 0.265, 0.315, 0.375, 0.335, 0.265, 0.285, 0.25, 0.10]
    UP = [0.17, 0.215, 0.26, 0.34, 0.55, 0.70, 0.75, 0.72, 0.60]
    DN = [0.17, 0.205, 0.22, 0.22, 0.13, 0.12, 0.26, 0.24, 0.08]

    def shape(P, off):
        u, v, w = P.T
        hw, hv = np.interp(u, KU, HW) - off, np.where(v > 0, np.interp(u, KU, UP), np.interp(u, KU, DN)) - off
        hw, hv = np.maximum(hw, 0.02), np.maximum(hv, 0.02)
        q = (np.abs(w / hw) ** 2.5 + np.abs(v / hv) ** 2.5) ** (1 / 2.5)
        return np.maximum((q - 1) * np.minimum(hw, hv), np.maximum(0.0 + off - u, u - (2.55 - off)))

    def top(u, w):
        """신발 목선: 코 위는 막혀 있고 옆은 낮고 뒤꿈치는 높다"""
        side = np.interp(u, [0.75, 1.0, 1.5, 2.0, 2.35, 2.6], [0.20, 0.13, 0.10, 0.20, 0.42, 0.50])
        return np.where(u < 0.72 + 1.1 * w ** 2, 9.0, side)

    def f(P):
        u, v, w = P.T
        out = shape(P, 0.0)
        inn = np.maximum(shape(P, 0.050), 0.42 - u)
        return np.maximum(np.maximum(out, -inn), (v - top(u, w)) * 0.7)

    def pleat(V):
        u, v, w = V.T
        a = np.arctan2(w, -v)                                                          # 코끝 아래 주름(바닥 쪽)
        return 0.014 * np.cos(a * 11) * sstep(0.62, 0.34, u) * sstep(0.05, 0.16, u) * (v < 0.02) + 0.010 * fbm3(V * A(1.6, 1, 1), 1.8, 3, 3) + 0.012 * np.exp(-((v + 0.035 + 0.06 * np.sin(u * 2)) / 0.014) ** 2) * (u > 0.45)

    def shoe(nm, toe, heel_dir, dorsal, seed):
        U = unit(heel_dir)
        Vv = unit(np.asarray(dorsal) - U * (np.asarray(dorsal) @ U))
        Ww = np.cross(U, Vv)
        R = np.stack([U, Vv, Ww], 1)
        G = lambda p: np.asarray(p, np.float64) @ R.T + np.asarray(toe)
        sdf("Shoe" + nm, f, A(-0.05, -0.32, -0.45), A(2.62, 0.82, 0.45), 0.0125, satin, disp=pleat, R=R, at=toe, m2=lining,
            pick=lambda V: shape(V, 0.030) < 0, hd=lambda V, N: np.cross(N, A(1.0, 0, 0)))
        # 목선 여밈줄
        uu = np.linspace(0, 1, 70)
        for s in (1, -1):
            uq = np.interp(uu, [0, 0.10, 1], [0.73, 0.86, 2.50])
            hw = np.interp(uq, KU, HW)
            vt = np.where(uq < 0.86, 0.315, top(uq, 0 * uq))
            hv = np.interp(uq, KU, UP)
            wq = s * hw * np.clip(1 - np.clip(vt / hv, 0, 0.999) ** 2.5, 0, 1) ** (1 / 2.5) * np.interp(uu, [0, 0.06, 0.12, 0.96, 1], [0, 0.45, 1, 1, 0.1])
            q = np.stack([uq, vt, wq], -1)
            for _ in range(4):
                q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
            tube("Hem%s%d" % (nm, s), G(q), 0.026, satin, n=10)
        return G

    def ribbons(nm, G, ways):
        """뒤꿈치 양옆에 달린 납작한 끈: 도는 힘에 밖으로 날린다"""
        for k, (w, pts) in enumerate(ways):
            b = G([(2.28, 0.36, w)])[0]
            sheet("Rb%s%d" % (nm, k), [b + np.asarray(q) for q in [(0, 0, 0)] + pts], unit(A(0.25, -1.0, 0.45)), [0.05, 0.085, 0.085, 0.085, 0.08, 0.075], rib, cup=0.2, twist=-170 if k else 150, notch=0.10, ns=160, nt=13, solid=0.018)

    # 왼짝: 발끝으로 선 채 / 오른짝: 오른쪽으로 차올린 채
    Ga = shoe("A", A(-0.62, 0, 0.0), A(-0.10, 0.10, 1.0), A(-0.62, -0.75, 0.0), 1)
    Gb = shoe("B", A(2.10, -0.15, 0.72), A(-0.80, 0.10, 0.62), A(0.45, -0.72, 0.60), 2)
    ribbons("A", Ga, [(0.24, [(-0.30, -0.1, 0.34), (-0.68, -0.1, 0.30), (-0.98, -0.1, 0.02), (-1.40, -0.1, 0.10)]), (-0.24, [(-0.30, -0.25, 0.02), (-0.55, -0.25, -0.25), (-0.66, -0.25, -0.62), (-1.00, -0.25, -0.80)])])
    ribbons("B", Gb, [(0.24, [(0.22, -0.1, 0.36), (0.58, -0.1, 0.40), (0.92, -0.1, 0.14), (1.34, -0.1, 0.22)]), (-0.24, [(-0.28, -0.2, 0.16), (-0.42, -0.2, -0.16), (-0.36, -0.2, -0.52), (-0.60, -0.2, -0.80)])])

    # 조종대: 깎은 나무 십자 + 실 네 줄
    T = rot((0, 1, 0), -7)
    O = A(0.35, 0, 3.80)
    def bar(nm, a, b, w):
        s = np.linspace(0, 1, 50)
        p = O + (np.outer(1 - s, a) + np.outer(s, b)) @ T.T
        tube(nm, p, w * np.interp(s, [0, 0.05, 0.12, 0.5, 0.88, 0.95, 1], [0.9, 1.15, 0.8, 1.0, 0.8, 1.15, 0.9]), wood, n=20, hd="v")
    bar("BarX", A(-1.75, 0, 0), A(1.75, 0, 0), 0.105)
    bar("BarY", A(-0.30, 1.0, 0.10), A(0.30, -1.0, 0.10), 0.10)
    ball("Peg", O + A(0, -0.02, 0.17), 0.10, brass, 16)
    def line(nm, a, b, bow):
        t = np.linspace(0, 1, 40)[:, None]
        p = a + (b - a) * t + A(bow, 0, 0) * 4 * t * (1 - t)
        tube(nm, p, 0.014, thr, n=6)
    e = lambda x: O + A(x, -0.02, -0.09) @ T.T
    line("S0", e(-1.62), Ga([(2.50, 0.30, 0.0)])[0], 0.0)
    line("S1", e(-0.72), Ga([(0.62, 0.34, 0.0)])[0] + A(0.12, 0, 0), 0.04)
    line("S2", e(0.55), Gb([(2.50, 0.30, 0.0)])[0], 0.0)
    line("S3", e(1.62), Gb([(0.40, 0.30, 0.0)])[0], 0.05)
