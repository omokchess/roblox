# -*- coding: utf-8 -*-
"""거센 빛 — 등대에서 떼어 온 벌집 모양 프레넬 렌즈 하나. 홀로 켜져 사방으로 뻗는다"""
import numpy as np
from gear import px, rays
from lib import lathe, mat, tube
from props import A, brass, look, marks, red, room, shaft


def build():
    look(el=10, side=0.52, fill=0.84)
    gl = mat("Glass", 0.95, 0.2, 0.1, axis=(0, 0, 1), sep=1.0)
    br = brass("Brass", 0.55, axis=(0, 0, 1))
    lamp = mat("Lamp", 1.0, 1.0, hatch=False, glow=3.0, line=0.9)
    shaft("Base", [(0.001, 0), (0.98, 0), (1.02, 0.08), (0.90, 0.18), (0.62, 0.26), (0.52, 0.42), (0.62, 0.58), (0.92, 0.66), (0.98, 0.76), (0.001, 0.76)], br, n=110, smooth=0)
    # 층층이 겹친 유리 고리: 가운데 볼록 렌즈띠, 위아래로 갈수록 좁아지는 톱니 고리
    C = 1.92
    rows = [(-1.02, 0.66), (-0.84, 0.78), (-0.66, 0.88), (-0.47, 0.95), (0.47, 0.95), (0.66, 0.88), (0.84, 0.78), (1.02, 0.66), (1.18, 0.50)]
    for i, (z, r) in enumerate(rows):
        s = 1 if z > 0 else -1
        lathe("G%d" % i, [(r - 0.16, z - 0.075), (r, z - 0.075 * s), (r - 0.03, z + 0.06 * s), (r - 0.16, z + 0.075)], gl, n=130, at=(0, 0, C))
    lathe("Belt", [(0.80, -0.36), (0.95, -0.34), (1.06, -0.16), (1.09, 0), (1.06, 0.16), (0.95, 0.34), (0.80, 0.36)], gl, n=130, at=(0, 0, C), smooth_prof=40)
    lathe("Bull", [(0.001, 0.12), (0.12, 0.10), (0.22, 0.0)], lamp, n=50, at=(0, -1.06, C), R=np.array([(1, 0, 0), (0, 0, -1), (0, 1, 0)], float))
    for k in range(8):                             # 세로 놋쇠 살
        a = np.radians(22.5 + 45 * k)
        z = np.linspace(-1.12, 1.26, 40)
        r = np.interp(z, [-1.12, -0.47, -0.2, 0, 0.2, 0.47, 1.26], [0.66, 0.99, 1.09, 1.12, 1.09, 0.99, 0.48])
        tube("Rib%d" % k, np.stack([r * np.cos(a), r * np.sin(a), C + z], -1), 0.038, br, n=8)
    shaft("Cap", [(0.52, 1.22), (0.54, 1.30), (0.34, 1.44), (0.14, 1.52), (0.10, 1.62), (0.15, 1.72), (0.10, 1.82), (0.001, 1.85)], br, at=(0, 0, C), smooth=0, n=70)
    a = np.linspace(0, 2 * np.pi, 100)
    tube("Red", np.stack([0.56 * np.cos(a), 0.56 * np.sin(a), 0 * a + 0.42], -1), 0.075, red(), n=10)
    room((-1.75, 0, 2), (1.75, 0, 2))

    def draw(B):
        c = px(A(0, 0, C))[0]
        r0 = abs(px(A(1.12, 0, C))[0][0] - c[0])
        rays(B, c, [(0, 0, 220), (180, 0, 220)] + [(s * g + b, 0, L) for b, s in ((0, 1), (0, -1), (180, 1), (180, -1)) for g, L in ((11, 130), (22, 195), (34, 110), (47, 150))], r0 + 26, 13)
    return marks(draw)
