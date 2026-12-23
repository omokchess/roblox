# -*- coding: utf-8 -*-
"""솜 채우기 — 솜이 꽉 차 통통한 베개 셋, 귀마다 붉은 술"""
from workshop import *


def build():
    look(el=14, az=-24, side=0.68, fill=0.94)
    wh = mat("Wh", 0.96, 0.85, hd=True, sep=1.05, crease=False)
    md = mat("Md", 0.48, 0.85, hd=True, sep=0.9, crease=False)
    dk = mat("Dk", 0.26, 0.8, hd=True, sep=0.85, crease=False)
    cd = mat("Cd", 0.85, 0.7, hd=True, sep=0.7)
    z = 0.0
    for i, (w, h, t, m, g, tilt) in enumerate(((3.0, 2.2, 0.98, dk, 4, 0), (2.7, 2.0, 0.92, wh, -7, 1.5), (2.3, 1.75, 0.98, md, 9, -3))):
        R = rot((0, 0, 1), g) @ rot((0, 1, 0), tilt)
        c = A((-0.0, 0.06, -0.04)[i], 0, z + t / 2)
        pillow("Pw%d" % i, c, R, w, h, t, m, cd, seed=i + 2)
        for sx in (-1, 1):
            for sy in (-1, 1):
                p = c + R @ A(sx * w / 2, sy * h / 2, 0)
                d = R @ unit(A(sx * 0.7, sy * 0.35, 0)) + A(0, 0, -0.75)
                if i == 0:
                    d = R @ unit(A(sx, sy * 0.6, 0)) + A(0, 0, -0.45)
                tassel("Ts%d%d%d" % (i, sx, sy), p, 0.44, red("Rt%d%d%d" % (i, sx, sy)), d)
        z += t * 0.80

    def over(O):                                   # 가운데 베개에 줄무늬
        pass
    return marks(lambda B: None, over)
