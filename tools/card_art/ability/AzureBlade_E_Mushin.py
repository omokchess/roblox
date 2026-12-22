# -*- coding: utf-8 -*-
"""무념무상 — 도장 벽에 걸린 족자, 한 붓에 그은 먹 동그라미(원상) 하나. 글자는 없다"""
import numpy as np
from gear import px, stroke
from lib import grid, lathe, mat, noise3, spline, tube
from props import A, basis, look, marks, paper, red, wood


def build():
    look(el=4, az=12, side=0.62, fill=0.95, ground=False, gamma=1.3)
    pap = paper("Paper", 1.0, axis=(0.1, 0.2, 1), sep=1.2)
    silk = mat("Silk", 0.40, 0.8, axis=(1, 0.2, 0.2), sep=0.85, crease=False)
    dark = wood("Rod", 0.22, axis=(1, 0, 0), sep=0.8)
    knob = mat("Knob", 0.9, 0.4, axis=(1, 0, 0), sep=0.75)
    W, H = 1.12, 1.62
    y = lambda x, z: 0.05 * np.sin(z * 1.4 + 0.5) + 0.02 * np.sin(x * 2) + 0.12 * np.clip((-z - 1.2) / 0.5, 0, 1) ** 2
    def sheet_(nm, x0, x1, z0, z1, m, dy):
        x, z = np.meshgrid(np.linspace(x0, x1, 60), np.linspace(z0, z1, 90))
        grid(nm, np.stack([x, y(x, z) - dy, z], -1), m, solid=0.015)
    sheet_("Silk", -W, W, -H, H, silk, 0)
    sheet_("Paper", -0.86, 0.86, -1.10, 1.10, pap, 0.03)
    X = basis(A(1, 0, 0), A(0, 0, 1))
    for z, r, k in ((H, 0.065, 1.10), (-H - 0.04, 0.12, 1.32)):
        lathe("Rod%g" % z, [(0.001, -k), (r, -k), (r, k), (0.001, k)], dark, n=40, at=(0, y(0, z), z), R=X)
        for s in (-1, 1):
            lathe("Kn%g%d" % (z, s), [(0.001, -0.14), (r * 1.1, -0.14), (r * 1.35, 0), (r * 1.1, 0.14), (0.001, 0.14)], knob, n=30, at=(s * (k + 0.1), y(0, z), z), R=X)
    tube("Cord", spline([(-0.72, 0, H + 0.05), (-0.36, 0, H + 0.34), (0, 0, H + 0.60), (0.36, 0, H + 0.34), (0.72, 0, H + 0.05)], 60), 0.036, red(), n=8)
    for s in (-1, 1):
        x = s * 0.42                              # 위에서 드리운 두 줄 띠
        tube("Hang%d" % s, spline([(x, y(x, H) - 0.05, H - 0.02), (x + 0.02, y(x, 1.4) - 0.05, 1.40), (x, y(x, 1.2) - 0.05, 1.18)], 20), 0.028, red("Red%d" % s), n=8)

    def over(O):
        # 붓: 먹이 가득하게 시작해 돌아오며 마른다
        a = np.radians(np.linspace(248, 248 - 338, 160))
        r = 0.60 + 0.03 * np.sin(a * 2)
        q = px(np.stack([r * np.cos(a), 0 * a - 0.06 + y(r * np.cos(a), r * np.sin(a)), r * np.sin(a) * 1.02 - 0.02], -1))
        c = q.mean(0)
        t = np.linspace(0, 1, 160)
        w = np.interp(t, [0, 0.03, 0.3, 0.7, 1], [30, 62, 50, 38, 14])
        stroke(O, q[:118], w[:118])
        for k in np.linspace(-0.5, 0.5, 6):       # 마른 붓 자국: 갈라진 여러 획
            n = q - c
            n = n / np.linalg.norm(n, axis=1, keepdims=True)
            e = int(160 - 16 * abs(np.sin(k * 23)))
            stroke(O, (q + n * (k * w)[:, None])[104:e], [7, 6, 2])
    return marks(lambda B: None, over)
