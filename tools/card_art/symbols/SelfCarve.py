# -*- coding: utf-8 -*-
"""제 살 깎기 — 밑돌을 빼어 꼭대기에 얹은 돌탑. 빠진 자리 위로 금이 가고 탑이 기운다"""
import numpy as np
from carve import A, box, brick, ink_mat, planes, sdf, shard, stone_mats
from lib import OPT, fbm3, mat, rot, spline, tube, unit

W, D, H = 2.5, 1.35, 0.56                                                          # 탑 너비·깊이, 한 켜 높이
# 아래부터 한 켜씩 돌의 너비 몫(왼쪽부터). None = 빼낸 돌
ROWS = ((1.0,), (0.36, 0.30, None), (0.52, 0.48), (1.0,), (0.40, 0.60), (0.64, 0.36))


def build():
    OPT.update(el=12, az=-18, lens=80, sep=11.5, fill=0.97, gamma=1.0, sky=0.7, amb=0.45, crease=0.13)
    ax = unit([0.3, 0.9, 0.6])
    tones = [mat("Block%d" % k, v, 0.9, axis=ax) for k, v in enumerate((0.74, 0.56, 0.84))]
    red = mat("Mark", 0.40, 0.8, red=True, axis=ax, sep=0.85, crease=False)
    stone, _, black = stone_mats()
    lean = rot((0, 1, 0), 5.0)                                                      # 빈 자리 쪽으로 기운다
    piv = A(0.35, 0, 2 * H)
    n = 0
    for j, row in enumerate(ROWS):
        x = -W / 2
        for w in row:
            if w is None:
                continue
            l = w * W
            c = A(x + l / 2, 0.02 * ((-1) ** (j + n)), (j + 0.5) * H)
            R = np.eye(3)
            if j >= 2:
                R, c = lean, piv + lean @ (c - piv)
            brick("B%d" % n, c, (l - 0.03, D, H - 0.03), tones[(j * 2 + n) % 3], 40 + n, R=R @ rot((0, 0, 1), (1.5, -2.0, 0.8)[n % 3]), vox=0.026, chip=0.13)
            x += l
            n += 1
    # 빼낸 자리의 어둠(뒤쪽 돌은 남아 있다)
    g = (1 - 0.66) * W
    brick("Hole", (W / 2 - g / 2 - 0.08, 0.42, 1.5 * H), (g - 0.1, 0.34, H - 0.02), black, 90, vox=0.04, chip=0.02)

    # 꼭대기에 얹은 바로 그 돌(이 돌만 붉다)
    h = A(g - 0.04, D, H - 0.03) / 2
    cuts = [(A(1, -0.8, 0.9), 0.92), (A(-1, -0.9, -0.7), 1.00)]

    def f(P):
        return planes(P, box(P, h, 0.035), cuts) + 0.045 * fbm3(P + 3.1, 1.9, 5, 3)

    R = lean @ rot((0, 1, 0), -17) @ rot((0, 0, 1), 14)
    top = piv + lean @ (A(0.28, 0, 6 * H) - piv) + A(0, 0, 0.42)
    sdf("Top", f, -h - 0.12, h + 0.12, 0.02, red, R=R, at=top)
    # 빠진 자리에서 위로 번지는 금(손 좌표: 탑 앞면 x, 높이는 켜 단위)
    for k, (pts, r) in enumerate((([(0.72, 2.02), (0.60, 2.28), (0.74, 2.50), (0.58, 2.78), (0.70, 3.05)], 0.030), ([(0.60, 2.28), (0.36, 2.42), (0.28, 2.62)], 0.018))):
        q = np.array([piv + lean @ (A(x, -D / 2 - 0.012, z * H) - piv) for x, z in pts])
        t = np.linspace(0, len(q) - 1, 60)
        tube("Crack%d" % k, np.stack([np.interp(t, range(len(q)), q[:, c]) for c in range(3)], -1), np.linspace(r, 0.006, 60), black, n=8)
    # 빠진 자리 앞에 떨어진 부스러기(손 좌표)
    for k, (x, y, z, r) in enumerate(((1.10, -1.10, 0.12, 0.21), (1.55, -0.85, 0.09, 0.15), (0.62, -1.40, 0.07, 0.12), (1.95, -0.35, 0.08, 0.13), (-1.55, -0.95, 0.08, 0.13), (1.22, -0.45, 1.5 * H - 0.18, 0.11))):
        shard("Chip%d" % k, (x, y, z), r, stone, 60 + k)
