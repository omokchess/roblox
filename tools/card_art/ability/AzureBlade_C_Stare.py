# -*- coding: utf-8 -*-
"""끝까지 노려보기 — 눈 하나 깜짝 않고 제자리를 지키는 오뚝이(달마). 한쪽 눈에만 먹을 넣었다. 먹빛 몸에 붉은 띠"""
import numpy as np
from gear import px, stroke
from lib import grid, mat
from props import A, look, marks


def build():
    look(el=8, side=0.66, fill=0.92, gamma=1.2)
    body = mat("Body", 0.42, 0.5, axis=(0, 0, 1), sep=0.95, crease=False)
    face = mat("Face", 1.0, 0.8, axis=(0, 0, 1), sep=1.1, crease=False)
    band = mat("Band", 0.36, 0.6, axis=(0, 0, 1), red=True, sep=0.8, crease=False)
    prof = lambda t: (1.62 * np.sin(np.pi * np.clip(t, 0, 1)) ** 0.62 * (1 - 0.13 * t), 3.35 * (0.5 - 0.5 * np.cos(np.pi * t)))
    def S(a, t, k=1.0):
        """겉면: a 0 = 앞, t 0~1 = 아래→위"""
        r, z = prof(t)
        r = r * k * (1 - 0.10 * np.exp(-((a / 0.62) ** 2 + ((z - 2.05) / 0.62) ** 2) ** 2))          # 얼굴 자리는 옴폭
        return np.stack([r * np.sin(a), -r * np.cos(a), z + 0 * a], -1)
    t = np.linspace(0.0, 1, 200)[:, None]
    a = np.linspace(-np.pi, np.pi, 300, endpoint=False)[None]
    o = grid("Body", S(a, t), body, cu=True)
    o.data.materials.append(face)
    o.data.materials.append(band)
    from lib import grid_faces
    z = np.repeat(prof(t)[1], 300, 1)
    aa = np.repeat(a, 200, 0)
    m = np.zeros(z.shape, int)
    m[(aa / 0.70) ** 2 + ((z - 2.05) / 0.66) ** 2 < 1] = 1
    for z0 in (0.42, 0.72):
        m[np.abs(z - z0 - 0.04 * np.cos(aa * 2)) < 0.075] = 2
    F = grid_faces(200, 300, True, False)
    o.data.polygons.foreach_set("material_index", np.median(m.ravel()[F], 1).astype(np.int32))
    s = lambda x, h: S(np.asarray(x, float), np.arccos(1 - 2 * np.asarray(h, float) / 3.35) / np.pi, 1.005)

    def over(O):
        q = lambda p, w: stroke(O, px(np.array([s(x, h) for x, h in p])), w)
        for sg in (-1, 1):
            for k in range(5):                     # 치켜선 눈썹
                q([(sg * 0.10, 2.30 + 0.035 * k), (sg * (0.32), 2.42 + 0.055 * k), (sg * 0.60, 2.50 + 0.075 * k - 0.05 * (k == 4))], [9, 13, 3])
            e = np.radians(np.linspace(0, 360, 40))
            q([(sg * 0.29 + 0.185 * np.cos(v), 2.09 + 0.20 * np.sin(v)) for v in e], [12] * 3)
            for k in range(4):                     # 수염
                q([(sg * 0.10, 1.72 - 0.02 * k), (sg * (0.30 + 0.03 * k), 1.62 - 0.05 * k), (sg * (0.46 - 0.02 * k), 1.74 - 0.10 * k)], [8, 10, 2])
        q([(-0.29, 2.05), (-0.29, 2.08)], [46, 46])      # 먹을 넣은 눈
        q([(0.27, 2.06), (0.30, 2.06)], [7, 7])
        q([(-0.05, 1.98), (-0.10, 1.84), (0.0, 1.80), (0.10, 1.84), (0.05, 1.98)], [3, 9, 9, 3])
        q([(-0.15, 1.58), (0, 1.55), (0.15, 1.58)], [3, 11, 3])
        for sg in (-1, 1):                         # 배와 어깨의 굵은 물결 무늬
            q([(sg * 0.95, 2.35), (sg * 0.88, 1.75), (sg * 0.55, 1.28), (sg * 0.18, 1.16), (sg * 0.10, 1.32), (sg * 0.28, 1.36)], [8, 18, 20, 14, 9, 3])
    return marks(lambda B: None, over)
