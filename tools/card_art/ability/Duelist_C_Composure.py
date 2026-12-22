# -*- coding: utf-8 -*-
"""평정 — 반듯하게 쌓인 조약돌 셋과 고르게 그은 모래결. 가운데 돌에 붉은 끈 한 바퀴"""
import numpy as np
from gear import back, bend, caster, px, shot, stroke
from lib import RH, RW, ball, mat, tube
from props import A, look


def build():
    look(el=20, side=0.56, fill=0.70)
    st = [mat("S%d" % i, t, 0.8, axis=ax, sep=0.95) for i, (t, ax) in enumerate(((0.62, (0.1, 0.2, 1)), (0.42, (0.2, 0.1, 1)), (0.76, (-0.15, 0.2, 1))))]
    red = mat("Cord", 0.36, 0.7, hd=True, red=True, sep=0.7)
    ball("A", (0, 0, 0.55), 1.0, st[0], n=70, sq=(1.28, 1.0, 0.60), noise=0.07, seed=3)
    b = ball("B", (0.06, 0, 1.46), 1.0, st[1], n=70, sq=(0.90, 0.78, 0.40), noise=0.08, seed=6)
    ball("C", (-0.02, 0, 2.13), 1.0, st[2], n=70, sq=(0.54, 0.50, 0.335), noise=0.08, seed=9)
    # 끈: 가운데 돌 허리를 한 바퀴(겉에 얹는다), 앞에 작은 매듭
    hit = caster(b)
    a = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    p = np.array([hit(A(0.06, 0, 1.46) + A(1.6 * np.cos(g), 1.6 * np.sin(g), 0.02), -A(np.cos(g), np.sin(g), 0), 0.02)[0] for g in a])
    tube("Cord", p, 0.040, red, closed=True, n=10)
    k = p[np.argmin(p[:, 1])]
    ball("Knot", k + A(0, -0.03, 0), 0.085, red, n=14)
    for s in (-1, 1):
        tube("End%d" % s, np.array([k + A(0, -0.04, 0), k + A(s * 0.10, -0.10, -0.09), k + A(s * 0.13, -0.10, -0.22)]), [0.034, 0.034, 0.028], red, n=8)
    f = shot()
    B = np.zeros((RH, RW))
    # 갈퀴로 그은 모래결: 돌을 감싸는 고른 동그라미 넷(위쪽은 옅게 끊긴다)
    for i, r in enumerate((1.44, 1.58)):
        for a0, a1, w in ((172, 368, 8), (20, 60, 4), (120, 160, 4)):
            g = np.radians(np.linspace(a0, a1, 160))
            q = np.stack([r * np.cos(g), r * 0.80 * np.sin(g), 0 * g], -1)
            stroke(B, px(q), [1, w * 0.8, w, w * 0.8, 1])
    f["black"] = B * back(f)
    return f
