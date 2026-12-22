# -*- coding: utf-8 -*-
"""발도술의 절정 — 나란히 선 대나무 셋이 한 번의 칼금에 반듯하게 갈라져, 윗동이 막 미끄러져 떨어지는 순간"""
import numpy as np
from bloom import A, sheet
from carve import sdf
from gear import back, px, shot, stroke
from lib import OPT, RH, RW, mat, rot, spline, sstep, tube, unit

N = unit([-0.40, -0.55, 0.85])                         # 칼금 면(오른쪽 위로 오르는 금, 벤 자리가 앞에서 보인다)
ALONG = unit(np.cross(A(0, 1.0, 0), N))
MID = A(0, 0, 1.98)                                    # 칼금이 지나는 가운데 자리


def build():
    OPT.update(el=7, az=0, lens=95, sep=11.0, gamma=1.0, sky=0.85, amb=0.5, zj=0.02, crease=0.12, fill=0.95)
    skin = mat("Culm", 0.72, 0.35, 0.1, axis=(0, 0, 1), sep=0.95)
    face = mat("Face", 1.0, 0.8, axis=(1, 0.3, 0), sep=1.0, crease=False, hatch=False)
    leaf = mat("Leaf", 0.42, 0.7, hd=True, sep=0.8, crease=False)
    twig = mat("Twig", 0.5, 0.7, axis=(0, 0, 1), sep=0.8)

    def culm(name, x, y, r, nodes, top, drop, turn):
        """대 한 줄기. nodes 마디 높이, top 윗동 끝, drop 윗동이 밀린 (금을 따라, 금에서 떨어진) 만큼, turn 기운 각"""
        c0 = A(x, y, 0)
        h = MID[2] - (N[0] * x + N[1] * y) / N[2]         # 이 줄기 가운데에서 금의 높이

        def f(P):
            q = np.hypot(P[:, 0], P[:, 1])
            z = P[:, 2]
            R = r * (1 - 0.03 * z)
            wall = 0.30 * r
            inner = q - (R - wall)
            for k in nodes:                               # 마디: 두 줄로 도드라진 고리, 속은 막혀 있다
                R = R + 0.10 * r * np.exp(-((z - k) / (0.09 * r + 0.012)) ** 2) + 0.05 * r * np.exp(-((z - k - 0.13) / 0.035) ** 2) - 0.03 * r * np.exp(-((z - k - 0.07) / 0.03) ** 2)
                inner = np.maximum(inner, 0.05 - np.abs(z - k))
            return np.maximum(np.maximum(q - R, -inner), np.maximum(-z, z - top)) * 0.8
        g = lambda P: P @ N - h * N[2]
        pick = lambda V: np.abs(g(V)) < 0.012
        lo, hi = A(-1.25, -1.25, 0) * r, A(1.25, 1.25, 0) * r
        vox = r / 22
        sdf(name + "Dn", lambda P: np.maximum(f(P), g(P)), lo - A(0, 0, 0.05), hi + A(0, 0, h + 1.6 * r), vox, skin, m2=face, pick=pick, at=c0)
        R = rot((0, 1, 0), turn)
        p0 = A(0, 0, h)
        sl = -ALONG * drop[0] + N * drop[1] + A(0, -0.1, 0)
        put = lambda P: (P - p0) @ R.T + p0 + c0 + sl
        sdf(name + "Up", lambda P: np.maximum(f(P), -g(P)), lo + A(0, 0, h - 1.6 * r), hi + A(0, 0, top + 0.05), vox, skin, m2=face, pick=pick, R=R, at=p0 - R @ p0 + c0 + sl)
        return put

    ups = [culm("L", -2.05, 0.25, 0.27, (0.42, 1.62, 2.75), 3.20, (0.28, 0.17), -5),
           culm("M", 0.00, 0.00, 0.37, (0.75, 2.62, 3.75), 4.05, (0.40, 0.22), -6),
           culm("R", 2.05, 0.20, 0.30, (0.55, 1.85, 3.35), 4.00, (0.32, 0.19), -7)]
    # 마디에서 난 잔가지와 잎(손 좌표)
    wd = [0.03, 0.075, 0.095, 0.085, 0.055, 0.004]

    def blade(nm, p, d, L, w=1.0, sag=0.12):
        d = unit(d)
        sheet(nm, [np.asarray(p) + d * L * s - A(0, 0, sag) * s ** 2 * L for s in (0, 0.33, 0.66, 1.0)], unit([0.2, -0.75, 0.65]), np.array(wd) * w, leaf, cup=0.35, vein=6, ridge=0.010, seed=len(nm) * 3)

    for k, (u, p, d, L) in enumerate(((1, (0.36, 0, 2.66), (0.85, -0.1, 0.50), 0.62), (0, (-0.26, 0, 2.78), (-0.80, -0.1, 0.55), 0.50), (2, (0.29, 0, 3.38), (0.80, -0.1, 0.45), 0.46))):
        a = ups[u](A(*p))
        d = unit(A(*d))
        tube("Tw%d" % k, spline([a, a + d * L * 0.5 + A(0, 0, 0.03), a + d * L], 20), np.linspace(0.028, 0.012, 20), twig, n=8)
        s = np.sign(d[0])
        for j, (t, dd, ln) in enumerate(((1.0, (0.95, -0.2, -0.10), 0.62), (0.98, (0.60, -0.3, -0.65), 0.58), (0.62, (0.35, -0.3, 0.80), 0.46), (0.55, (0.75, -0.3, -0.75), 0.44))):
            blade("Lf%d%d" % (k, j), a + d * L * t, A(*dd) * A(s, 1, 1), ln)
    # 바람에 날리는 잎
    for k, (p, d, L) in enumerate((((-1.35, -0.5, 1.10), (0.80, 0, -0.35), 0.52), ((1.05, -0.5, 0.95), (0.75, 0, 0.42), 0.50), ((-1.10, -0.4, 3.45), (0.70, 0, 0.30), 0.44), ((0.95, -0.6, 0.10), (0.9, 0.2, 0.02), 0.50))):
        blade("Fly%d" % k, p, d, L, 1.05, 0.25)
    f = shot()
    # 칼금: 줄기 틈과 줄기 사이로만 보이는 한 줄
    B = np.zeros((RH, RW))
    a, b = px(MID - ALONG * 3.15)[0], px(MID + ALONG * 3.15)[0]
    u = np.linspace(0, 1, 60)[:, None]
    stroke(B, a + (b - a) * u, np.interp(np.linspace(0, 1, 50), [0, 0.12, 0.5, 0.9, 1], [1, 6, 11, 7, 1]))
    f["black"] = B * back(f)
    return f
