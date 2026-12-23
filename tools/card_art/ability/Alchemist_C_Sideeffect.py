# -*- coding: utf-8 -*-
"""부작용 활용 — 거품이 부풀어 아가리 위로 솟은 삼각 플라스크(흘러내리는 액은 없다)"""
import numpy as np
from glassware import clear, glass, glint, lip, liquid
from lib import ball, lathe, mat
from props import A, bow, look, marks, pen, red, room


def build():
    look(el=10, side=0.60, fill=0.94)
    P = [(0.02, 0.0), (1.05, 0.0), (1.18, 0.08), (1.16, 0.24), (0.42, 1.92), (0.36, 2.08), (0.36, 2.48), (0.42, 2.56)]
    glass("G", P, clear())
    liquid("L", P, 0.98, mat("Liq", 0.14, 0.25, axis=(0, 0, 1), sep=0.9, crease=False), top=mat("LT", 0.8, 0.3, axis=(0.1, 1, 0.1), sep=1.0))
    fm = mat("Foam", 0.97, 0.6, axis=(0, 0, 1), sep=1.15, crease=False)
    rng = np.random.default_rng(7)
    # 속의 거품 기둥
    for i in range(46):
        z = 1.02 + 1.5 * (i / 45)
        w = max(0.0, np.interp(z, [1.0, 1.92, 2.6], [0.72, 0.30, 0.26]))
        r = rng.uniform(0.10, 0.17) * (1.15 if z < 1.6 else 0.9)
        a, q = i * 2.4, np.sqrt(rng.uniform(0.2, 1))
        ball("In%d" % i, A(w * q * np.cos(a), -abs(w * q * np.sin(a)), z), r, fm, 16)
    # 아가리 위로 부푼 거품: 버섯구름꼴로 손으로 쌓았다
    for i, (x, z, r) in enumerate(((0, 2.72, 0.40), (-0.42, 2.76, 0.30), (0.42, 2.78, 0.31), (-0.72, 2.98, 0.30), (0.72, 3.02, 0.31), (-0.34, 3.08, 0.36), (0.32, 3.12, 0.38), (0.0, 3.42, 0.40), (-0.58, 3.36, 0.29), (0.60, 3.42, 0.28), (-0.26, 3.70, 0.27), (0.28, 3.74, 0.25), (0.02, 3.94, 0.20), (-0.92, 3.22, 0.18), (0.94, 3.28, 0.19))):
        ball("Fo%d" % i, A(x, -0.12 - 0.10 * ((i * 3) % 4), z), r, fm, 26)
    for i, (x, z, r) in enumerate(((-0.98, 3.78, 0.10), (0.86, 3.88, 0.12), (-0.55, 4.05, 0.075), (0.50, 4.16, 0.085), (1.18, 3.62, 0.07))):
        ball("Fl%d" % i, A(x, -0.1, z), r, mat("Fb%d" % i, 1, 0.5, hatch=False, line=0.7), 14)
    for i, (x, z, r) in enumerate(((-0.45, 0.45, 0.10), (0.10, 0.62, 0.08), (0.50, 0.38, 0.09), (-0.10, 0.28, 0.06), (0.36, 0.76, 0.07), (-0.62, 0.72, 0.07))):
        ball("Bb%d" % i, A(x, -np.sqrt(max(0.01, (1.02 - z * 0.38) ** 2 - x * x)), z), r, mat("Bb%d" % i, 1, 0.5, hatch=False, line=0.6), 14)
    lathe("Rb", [(0.37, 2.14), (0.42, 2.16), (0.42, 2.30), (0.37, 2.32)], red("Rb"), n=60)

    def over(O):
        glint(O, P, [(-0.84, 0.40, 1.70, 10), (0.88, 0.7, 1.5, 7)])
    return marks(lambda B: None, over)
