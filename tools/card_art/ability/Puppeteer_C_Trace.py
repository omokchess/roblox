# -*- coding: utf-8 -*-
"""따라 그리기 — 작은 별을 짚으면 큰 별이 똑같이 그려지는 축도기"""
from workshop import *


def build():
    look(el=60, az=0, side=0.73, fill=0.93, amb=0.8)
    pp, oak, br = paper("Pp", 0.98, axis=(0.3, 1, 0.1), sep=1.4), wood("Oak", 0.30, axis=(0.3, 1, 0.4), sep=0.85), brass("Br", 0.85)
    dk = iron("Dk", 0.2)
    board("Bd", (3.9, 2.9, 0.12), pp, at=(0, 0, 0.06), grain=0, r=0.02)
    z = 0.25
    O, K = A(-1.72, -1.12, z), 2.1                 # 붙박이 점, 확대율
    S1, S2 = A(-0.98, -0.52, z), None
    S2 = O + (S1 - O) * K                          # 연필 쪽
    h = 1.35
    d = S2 - O
    L = np.linalg.norm(d)
    n = A(-d[1], d[0], 0) / L
    top = O + d / 2 + n * h                         # 큰 두 막대의 꼭대기
    a1 = O + (top - O) / K                          # 평행사변형 귀
    b1 = top + (S2 - top) / K * 1.0
    b1 = top + (S1 - a1)
    ext = lambda p, q, e=0.14: (p - unit(q - p) * e, q + unit(q - p) * e)
    for i, (p, q, dz) in enumerate(((O, top, 0.0), (top, S2, 0.10), (a1, S1, 0.10), (S1, b1, 0.0))):
        p, q = ext(p + A(0, 0, dz), q + A(0, 0, dz))
        beam("Br%d" % i, p, q, (0.20, 0.07), oak, face=(0, 0, 1), seed=i, grain=0.005)
    for i, p in enumerate((O, top, a1, b1, S1, S2)):
        lathe("Pv%d" % i, [(0.001, -0.06), (0.10, -0.06), (0.10, 0.17), (0.12, 0.18), (0.12, 0.23), (0.05, 0.27), (0.001, 0.27)], br, n=30, at=p)
    lathe("Bs", [(0.001, 0.12), (0.30, 0.12), (0.30, 0.22), (0.12, 0.26), (0.10, 0.26), (0.001, 0.26)], dk, n=50, at=A(O[0], O[1], 0))
    tube("Tr", np.array([S1 + A(0, 0, 0.5), S1, A(S1[0], S1[1], 0.13)]), [0.055, 0.045, 0.012], dk, n=12)
    tube("Pc", np.array([S2 + A(0.55, 1.05, 0.62), S2 + A(0.01, 0.02, 0.02)]), 0.085, red("Pc", hd=False, axis=(0, 0, 1)), n=6)
    tube("Pt", np.array([S2 + A(0, 0, 0.02), A(S2[0], S2[1], 0.13)]), [0.085, 0.010], wood("Pt", 0.9), n=12)

    def over(O_):
        for p, r, w in ((S1, 0.36, 11), (S2, 0.36 * K, 16)):
            # 별의 한 귀가 지금 짚은 자리
            q = star(5, r, r * 0.42)
            c = A(p[0], p[1], 0.125) - A(*q[2], 0)
            pts = np.c_[q, 0 * q[:, 0]] + c
            f = shot_ob[0]
            for i in range(10):
                P = px(np.array([pts[i], (pts[i] + pts[(i + 1) % 10]) / 2, pts[(i + 1) % 10]]))
                stroke(O_, P, (w, w))
    shot_ob = [None]
    f = shot()
    O2 = np.zeros((1080, 1434))
    over(O2)
    lit = np.isin(f["ob"], [o.pass_index for o in __import__("bpy").data.objects if o.name.startswith("Bd")])   # 종이 위에만
    f["black"] = O2 * lit
    return f
