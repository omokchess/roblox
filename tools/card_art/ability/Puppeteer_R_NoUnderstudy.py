# -*- coding: utf-8 -*-
"""대역 없는 무대 — 무대 바닥의 함정문이 열려 있다. 떨어질 사람 대신 누가 이리로 사라진다"""
from workshop import *


def build():
    look(el=33, az=-24, side=0.66, fill=0.93)
    oak, side = wood("Oak", 0.80, axis=(1, 0.05, 0.2)), wood("Side", 0.40, axis=(0.1, 0.2, 1))
    lidm = wood("Lid", 0.52, axis=(0.1, 0.3, 1))
    ink, br, rd = black("Pit"), brass("Br", 0.72), red()
    L, W, H = 2.9, 2.3, 0.30
    hx, hy = 0.80, 0.62                            # 구멍 반폭(가운데는 조금 앞)
    cy = -0.12
    n = 7                                          # 널빤지 줄(앞뒤로 나란한 널, 구멍에서 끊긴다)
    w = L / n
    for i in range(n):
        x = -L / 2 + w * (i + 0.5)
        cut = abs(x) < hx + 0.01
        for j, (y0, y1) in enumerate(((-W / 2, cy - hy), (cy + hy, W / 2)) if cut else ((-W / 2, W / 2),)):
            board("Pk%d%d" % (i, j), (y1 - y0, w - 0.02, H), oak, R=np.stack([A(0, 1, 0), A(-1, 0, 0), A(0, 0, 1)], 1), at=(x, (y0 + y1) / 2, H / 2 + 0.12), seed=i * 3 + j)
    board("Fr", (L + 0.12, 0.10, 0.44), side, at=(0, -W / 2 - 0.05, 0.22))
    board("Fl", (0.10, W + 0.1, 0.44), side, R=FLAT, at=(-L / 2 - 0.05, 0, 0.22), grain=0)
    mesh("Pit", [(-hx, cy - hy, 0.13), (hx, cy - hy, 0.13), (hx, cy + hy, 0.13), (-hx, cy + hy, 0.13)], [(0, 1, 2, 3)], ink)
    for q, (y, x, s) in enumerate(((cy - hy, 0, (2 * hx + .14, 0.07)), (cy + hy, 0, (2 * hx + .14, 0.07)))):
        board("Rm%d" % q, (s[0], s[1], 0.05), side, at=(x, y, H + 0.14), grain=0)
    # 뒤로 젖혀 선 문짝
    g = np.radians(72)
    U = A(0, np.cos(g), np.sin(g))
    N = np.cross(A(1, 0, 0), U)
    o = A(0, cy + hy + 0.06, H + 0.16)
    for i in range(4):
        board("Ld%d" % i, (2 * hy + 0.02, 2 * hx / 4 - 0.015, 0.10), lidm, R=np.stack([U, -A(1, 0, 0), np.cross(U, -A(1, 0, 0))], 1), at=o + U * hy + A(-hx + 2 * hx / 4 * (i + 0.5), 0, 0), seed=20 + i)
    for t in (0.28, 0.92):
        board("Bt%g" % t, (2 * hx - 0.1, 0.16, 0.08), side, R=np.stack([A(1, 0, 0), U, N], 1), at=o + U * t + N * 0.09, seed=30)
    for s in (-1, 1):
        ball("Hg%d" % s, o + A(s * 0.45, -0.02, 0.02), 0.075, br, 14, sq=(1.7, 1, 1))
    hoop("Rg", o + U * 1.0 + N * 0.20 + A(0, 0, -0.08), np.stack([A(1, 0, 0), U, N], 1), 0.12, 0.030, br, 40)
    # 구멍에서 나온 사다리와 난간 끈
    for s in (-1, 1):
        tube("Lr%d" % s, np.array([(s * 0.26, cy + 0.18, 0.14), (s * 0.26, cy + 0.02, 0.95), (s * 0.26, cy - 0.02, 1.10)]), 0.050, lidm, n=12)
    for z, y in ((0.40, 0.14), (0.66, 0.08), (0.92, 0.03)):
        tube("Lg%g" % z, np.array([(-0.28, cy + y, z), (0, cy + y, z), (0.28, cy + y, z)]), 0.036, lidm, n=10)
    # 무대 앞 등갓 셋과 붉은 끈
    for i, x in enumerate((-1.05, 0.0, 1.05)):
        shaft("Ft%d" % i, [(0.001, 0.0), (0.12, 0.0), (0.14, 0.10), (0.20, 0.24), (0.15, 0.24), (0.001, 0.12)], br, at=(x, -W / 2 + 0.16, H + 0.12), n=40, smooth=0)
    tube("Rp", spline([o + U * 1.12 + A(0.60, -0.10, 0), (1.05, 0.25, 0.80), (1.22, -0.10, 0.48), (1.02, -0.40, 0.47), (1.28, -0.60, 0.47)], 60), 0.042, rd, n=10)

    def draw(B):
        for x, w_ in ((-0.45, 8), (0.0, 0), (0.46, 8)):
            if w_:
                pen(B, [(x, cy - 0.2, 1.65), (x, cy - 0.2, 1.35), (x, cy - 0.2, 1.10)], (1, w_, w_))
    return marks(draw)
