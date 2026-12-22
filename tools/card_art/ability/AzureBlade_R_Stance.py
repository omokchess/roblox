# -*- coding: utf-8 -*-
"""방어 태도 — 지그재그로 세워 막아 선 네 폭 병풍. 화폭에는 먹으로 그린 솔가지와 붉은 해"""
import numpy as np
from lib import lathe, mat, unit
from props import A, basis, beam, board, look, marks, paper, pen, red, wood


def build():
    look(el=14, side=0.69, fill=0.86)
    pap = paper("Paper", 1.0, axis=(0.1, 0.2, 1), sep=1.2)
    fr = wood("Frame", 0.20, axis=(0.3, 0.3, 1), sep=0.8)
    W, H = 1.12, 2.85
    x, pans = -2.05, []
    for i in range(4):
        d = unit(A(0.88, -0.48 if i % 2 == 0 else 0.48, 0))
        p0 = A(x, 0.27 if i % 2 == 0 else -0.27, 0)
        n = np.cross(d, A(0, 0, 1))               # 앞(-y 쪽)
        pans.append((p0, d, n))
        R = np.stack([d, A(0, 0, 1), n], 1)
        board("Pap%d" % i, (W, H, 0.05), pap, R, at=p0 + d * W / 2 + A(0, 0, H / 2 + 0.06), grain=0)
        for a, b in ((A(0, 0, 0.0), A(0, 0, H + 0.12)), (d * W, d * W + A(0, 0, H + 0.12))):
            beam("Fv%d%g" % (i, a[0]), p0 + a, p0 + b, (0.09, 0.13), fr, face=n)
        for z in (0.10, H + 0.06):
            beam("Fh%d%g" % (i, z), p0 + A(0, 0, z), p0 + d * W + A(0, 0, z), (0.12, 0.13), fr, face=n)
        x += d[0] * W
    q = lambda i, u, z: pans[i][0] + pans[i][1] * (u * W) + pans[i][2] * 0.045 + A(0, 0, z)
    lathe("Sun", [(0.001, 0.02), (0.30, 0.02), (0.30, 0.0)], red("Sun", hd=False, axis=(0.2, 0.1, 1)), n=60, at=q(2, 0.52, 2.20), R=basis(pans[2][2], A(0, 0, 1)))

    def over(O):
        # 소나무 한 가지가 네 폭을 건너간다: 굵은 가지와 부채꼴 솔잎 뭉치(손 자리)
        for i, k, w in ((0, [(0.05, 0.75), (0.45, 1.05), (0.95, 1.12)], (34, 30, 26)), (1, [(0.05, 1.12), (0.5, 1.32), (0.95, 1.30)], (26, 22, 18)), (2, [(0.05, 1.30), (0.45, 1.18), (0.95, 1.36)], (18, 15, 12)), (3, [(0.05, 1.36), (0.35, 1.48), (0.62, 1.44)], (12, 9, 5)),
                        (0, [(0.5, 1.06), (0.62, 1.55), (0.50, 1.95)], (18, 13, 7)), (1, [(0.55, 1.32), (0.72, 1.02), (0.66, 0.72)], (14, 9, 5)), (3, [(0.3, 1.47), (0.5, 1.75), (0.5, 1.95)], (8, 6, 4))):
            pen(O, [q(i, u, z) for u, z in k], w)
        for i, u, z, r in ((0, 0.42, 2.05, 0.42), (0, 0.74, 1.42, 0.30), (1, 0.32, 1.66, 0.38), (1, 0.66, 0.62, 0.36), (1, 0.84, 1.62, 0.26), (2, 0.42, 1.38, 0.30), (3, 0.58, 1.98, 0.36), (3, 0.72, 1.50, 0.28), (0, 0.30, 0.42, 0.22)):
            for a in np.radians(np.linspace(8, 172, 12)):
                e = q(i, u + 0.9 * r * np.cos(a) / W, z + r * 0.72 * np.sin(a))
                pen(O, [q(i, u, z), (q(i, u, z) + e) / 2, e], (8, 7, 2), 12)
    return marks(lambda B: None, over)
