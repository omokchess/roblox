# -*- coding: utf-8 -*-
"""도발의 각오 — 맞을 것을 알고 내미는 어깨 갑옷 한 짝(오오소데). 옻칠한 미늘 여섯 단을 끈으로 엮었다"""
import numpy as np
from lib import grid, mat, rot, tube
from props import A, bow, brass, look, red


def build():
    look(el=8, az=16, side=0.60, fill=0.95, ground=False)
    lac = mat("Lacquer", 0.20, 0.2, 0.6, axis=(0, 0, 1), sep=0.9)
    gilt = brass("Gilt", 0.80, axis=(1, 0.2, 0.2), sep=0.8)
    cord = mat("Lace", 0.96, 0.8, hd=True, sep=0.8, line=0.8)
    rd = red()
    y = lambda x: -0.42 * np.cos(np.clip(x / 1.5, -1, 1) * np.pi / 2)            # 어깨를 감싸 앞으로 볼록
    def row(nm, z0, z1, w0, w1, m, dy):
        u, t = np.meshgrid(np.linspace(-1, 1, 200), np.linspace(0, 1, 24))
        x = u * (w0 + (w1 - w0) * t)
        z = z0 + (z1 - z0) * t
        s = 0.018 * np.abs(np.sin(u * np.pi * 14)) * (m is lac)                 # 미늘 하나하나의 등
        grid(nm, np.stack([x, y(x) - dy - 0.10 * t - s, z], -1), m, solid=0.03, hd="v" if m is not lac else None)
    row("Crown", 1.78, 1.40, 1.02, 1.10, gilt, 0.02)
    for i in range(6):
        z = 1.36 - i * 0.52
        w = 1.10 + 0.045 * i
        row("Row%d" % i, z, z - 0.36, w, w + 0.02, lac, 0.03)
        m = rd if i in (2, 5) else cord
        for k in range(13):                       # 단 사이를 잇는 끈
            x = (k - 6) / 6.6 * w
            z1 = z - 0.30
            q = [(x, y(x) - 0.17, z1 + 0.10), (x, y(x) - 0.20, z1 - 0.06), (x, y(x) - 0.12, z1 - 0.24)]
            if i < 5:
                tube("L%d_%d" % (i, k), np.array(q), 0.040, m, n=8, flat=0.6)
    for k in range(12):                           # 맨 밑단의 붉은 매듭 줄
        x = (k - 5.5) / 6.2 * 1.32
        tube("X%d" % k, np.array([(x - 0.07, y(x) - 0.20, -1.42), (x, y(x) - 0.22, -1.50), (x + 0.07, y(x) - 0.20, -1.42)]), 0.026, rd, n=6)
    for s in (-1, 1):
        tube("Loop%d" % s, np.array([(s * 0.62, y(0.62) + 0.02, 1.70), (s * 0.60, y(0.6) - 0.04, 2.0), (s * 0.44, y(0.5) - 0.04, 2.12), (s * 0.30, y(0.3) - 0.04, 2.0), (s * 0.32, y(0.3) + 0.02, 1.70)]), 0.05, cord, n=8)
    bow("Bow", A(0, y(0) - 0.16, 1.56), 0.52, rd)
