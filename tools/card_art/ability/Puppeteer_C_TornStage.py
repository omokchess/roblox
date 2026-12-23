# -*- coding: utf-8 -*-
"""찢어진 무대 — 가운데가 들쭉날쭉 찢긴 극장 입장권 두 쪽"""
from workshop import *


def build():
    look(el=12, side=0.74, fill=0.92, ground=False)
    pp = mat("Tk", 0.80, 0.85, axis=(0.25, 1, 0.1), sep=1.2, crease=False)
    dk, rd = mat("Dk", 0.16, 0.7, axis=(0.3, 1, 0.1), sep=0.85, crease=False), red(hd=False, axis=(0.2, 1, 0))
    W, H = 1.75, 0.92
    tear = [(0.05, 0.92), (0.16, 0.70), (-0.05, 0.55), (0.12, 0.34), (-0.10, 0.16), (0.10, -0.06), (-0.06, -0.26), (0.13, -0.46), (-0.08, -0.66), (0.06, -0.92)]
    n = oval((0, 0), 0.30, 0.30, 16, 90, -90)      # 옆변의 반달 홈
    for s, g, at in ((-1, 9, A(-0.40, 0, 0.10)), (1, -13, A(0.42, -0.1, -0.12))):
        M = rot((0, 1, 0), -g) @ rot((1, 0, 0), -10) @ STAND
        P = lambda x, y, z=0.0: at + M @ A(x, y, z)
        t = [(x + 0.0, y) for x, y in tear]
        notch = [(s * W - s * abs(x), y) for x, y in n]
        poly = np.array(t[::-1] + [(s * W, H)] + notch + [(s * W, -H)])
        cutout("Tk%d" % s, poly, 0.022, pp, M, at, r=0.008, vox=0.014)
        # 위아래 붉은 띠, 톱니 옆선
        x0, x1 = (0.24, 1.60) if s > 0 else (-1.60, -0.24)
        for y in (-0.72, 0.72):
            cutout("Bd%d%g" % (s, y), [(x0, y - 0.055), (x1, y - 0.055), (x1, y + 0.055), (x0, y + 0.055)], 0.008, rd, M, P(0, 0, 0.026), r=0.003, vox=0.012)
        c = s * 0.92
        flat_star("St%d" % s, P(c - s * 0.10, 0.0, 0.03), 0.42, dk, M, half=0.010)
        for k in range(7):
            ball("Pf%d%d" % (s, k), P(s * 1.38, -0.54 + 0.18 * k, 0.026) if abs(-0.54 + 0.18 * k) > 0.30 or True else None, 0.032, black("Pf%d%d" % (s, k)), 8, sq=(1, 0.4, 1))
    for i, (x, z, r) in enumerate(((0.02, 1.35, 20), (0.35, 1.52, 60), (-0.22, -1.22, 40), (0.22, -1.42, -25), (0.0, 1.72, -10))):
        cutout("Sc%d" % i, [(-0.09, -0.05), (0.03, -0.08), (0.10, 0.02), (0.01, 0.07)], 0.012, pp, rot((0, 1, 0), r) @ STAND, (x, -0.1, z), r=0.004)

    def draw(B):
        for x, z, dx, dz in ((-0.22, 1.12, -0.14, 0.26), (0.32, 1.10, 0.16, 0.24), (-0.30, -1.05, -0.14, -0.22), (0.42, -1.12, 0.14, -0.22)):
            pen(B, [(x, 0, z), (x + dx, 0, z + dz)], (9, 1), 8)
    return marks(draw)
