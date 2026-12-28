# -*- coding: utf-8 -*-
"""frost_kit.py — 설원 동굴의 얼음 틀(2026-12-29): 고드름 · 얼음 기둥 · 얼어붙은 폭포 · 얼음 결정 · 벽에 앉은 얼음 · 갱목 고드름.

  blender -b -P models/frost_kit.py · -- sheet [이름 …]      약속은 mine_kit.py 와 같다(앞 = -y, 틀 이름 V_이름). 놓는 표 = tools/frost_build.py
매달린 것(Icicles · Fringe)은 원점이 매달린 자리, 나머지는 밑면 가운데(폭포·벽 얼음은 벽에 닿는 면이 y 0)."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mine_kit as A  # noqa: E402
from peak_kit import AT, C, PI, R, RX, RY, RZ, V, shard  # noqa: E402

A.SKIN.clear()
A.SKIN.update({"IceA": ((168, 206, 226), "Ice"), "IceB": ((122, 172, 204), "Ice"), "IceC": ((74, 122, 164), "Glacier"), "IceD": ((48, 84, 124), "Glacier"), "IceW": ((222, 234, 242), "Snow")})
R.PALETTE.update({k: "#%02X%02X%02X" % c for k, (c, _) in A.SKIN.items()})
DOWN = RX(PI)


def spike(g, m, M, r, h, seed, n=6, lean=.0):
    """모난 얼음 송곳(축 +z, 밑이 원점). 마디마다 굵기가 조금씩 어긋난다"""
    q = random.Random(seed * 37 + 3)
    k = [(2 * PI * (i + q.uniform(-.18, .18)) / n, q.uniform(.86, 1.14)) for i in range(n)]
    d, rows = q.uniform(0, 2 * PI), []
    for z, w in ((0, 1), (.12, .9), (.34, .66), (.58, .42), (.82, .2)):
        e = lean * h * z * z
        rows.append([V((w * r * s * math.cos(t) + e * math.cos(d), w * r * s * math.sin(t) + e * math.sin(d), z * h)) for t, s in k])
    C.loft(g, m, M, rows + [[V((lean * h * math.cos(d), lean * h * math.sin(d), h))]])


def icicles(rows):
    """매달린 고드름 한 무리: (x, y, 굵기, 길이). 굵은 것끼리 밑동이 이어지게 얼음 턱을 둔다"""
    def f(g):
        for i, (x, y, r, h) in enumerate(rows):
            spike(g, ("IceA", "IceB", "IceA", "IceC")[i % 4], AT(x, y, .6) @ DOWN, r, h, i + len(rows) * 7, 6 if r > .8 else 5, .03 * (i % 3))
            if r > .9:
                C.loft(g, "IceW", AT(x, y, 0), [[V((r * k * math.cos(PI * j / 4 + i), r * k * math.sin(PI * j / 4 + i), z)) for j in range(8)] for z, k in ((-.5, 1.1), (.1, 1.5), (.8, 1.7))])
    return f


def body(g, m, M, prof, seed, n=9, rough=.14):
    """울퉁불퉁한 얼음 몸: prof = (반지름, 높이)"""
    q = random.Random(seed * 19 + 1)
    k = [(2 * PI * (i + q.uniform(-.2, .2)) / n, q.uniform(1 - rough, 1 + rough)) for i in range(n)]
    C.loft(g, m, M, [[V((r * s * q.uniform(.93, 1.07) * math.cos(t), r * s * q.uniform(.93, 1.07) * math.sin(t), z)) for t, s in k] for r, z in prof])


def column(seed, side):
    """바닥에서 천장까지 이어진 얼음 기둥(높이 60). side = 곁기둥 (각도, 떨어진 만큼, 굵기, 몸 (밑, 위))"""
    def f(g):
        body(g, "IceB", AT(0, 0, -1), [(9.5, 0), (7.6, 5), (5.6, 12), (4.4, 22), (3.9, 31), (4.6, 41), (6.2, 50), (8.4, 57), (10.5, 62)], seed, 10)
        for i, (a, d, r, (lo, hi)) in enumerate(side):
            M = AT(d * math.cos(a), d * math.sin(a), 0)
            if lo < 1 and hi > 59:
                body(g, ("IceA", "IceC")[i % 2], M @ AT(0, 0, -1), [(r * 1.7, 0), (r * 1.1, 6), (r * .8, 24), (r * .7, 34), (r, 48), (r * 1.8, 62)], seed + i + 3, 8)
            elif lo < 1:
                spike(g, ("IceA", "IceC")[i % 2], M @ AT(0, 0, -1), r * 1.5, hi, seed + i + 5, 7, .04)
            else:
                spike(g, ("IceA", "IceC")[i % 2], M @ AT(0, 0, 61) @ DOWN, r * 1.5, 61 - lo, seed + i + 5, 7, .04)
        for i in range(9):                                                                              # 밑동에 쌓인 눈
            a = 2 * PI * i / 9 + seed
            body(g, "IceW", AT(9.4 * math.cos(a), 9.4 * math.sin(a), -1), [(3.4, 0), (2.8, 1.3), (1.4, 2.2 + i % 3 * .5)], seed + i, 6)
    return f


def stalag(rows):
    """바닥에서 솟은 얼음: (x, y, 굵기, 높이)"""
    def f(g):
        for i, (x, y, r, h) in enumerate(rows):
            spike(g, ("IceB", "IceA", "IceC")[i % 3], AT(x, y, -.8), r, h, i + 11 + len(rows), 7, .05)
            body(g, "IceW", AT(x + .4, y - .3, -.6), [(r * 1.5, 0), (r * 1.3, .7), (r * .9, 1.5)], i + 3, 7)
    return f


def fall(w, h, seed, lips):
    """벽을 타고 얼어붙은 폭포(폭 w, 높이 h). 굵기가 다른 물줄기가 겹치고, lips = 턱마다 (높이 비, 내민 만큼) 고드름이 늘어진다"""
    def f(g):
        q = random.Random(seed)
        x, i = -w / 2, 0
        while x < w / 2 - 1:
            r = min(q.uniform(1.7, 3.6), w / 2 - x)
            top, dep = h * (q.uniform(.94, 1) if i % 3 != 1 else lips[i // 3 % len(lips)][0] + .05), q.uniform(1.2, 5.4) * (1 - .35 * abs(x / w * 2)) + (2.4 if i % 3 == 1 else 0)      # 셋에 하나는 턱에서 비롯한다
            rows = []
            for j in range(11):
                z = top * j / 10
                b = dep * (1 + .16 * math.sin(j * 1.7 + i * 2.3)) + sum(p * max(0, 1 - abs(z / h - k) * 9) for k, p in lips) + max(0, 1 - z / (h * .12)) * 4
                s = r * (1 + .1 * math.sin(j * 2.1 + i)) + max(0, 1 - z / (h * .1)) * .8
                rows.append([V((x + r * .5 + s * a, -b * c, z - .6)) for a, c in ((-.62, -.1), (-.6, .42), (-.34, .86), (.05, 1), (.4, .84), (.62, .38), (.6, -.1))])
            C.loft(g, ("IceA", "IceB", "IceA", "IceC", "IceB")[i % 5], AT(0, 0, 0), rows)
            x, i = x + r * (.34 if i % 3 == 1 else .86), i + 1
        for k, p in lips:
            for j in range(int(w / 2.6)):
                x = -w * .46 + w * .92 * j / max(1, int(w / 2.6) - 1)
                spike(g, ("IceA", "IceB")[j % 2], AT(x + q.uniform(-.5, .5), -p * .85 - 2.6, h * k + .8) @ DOWN, q.uniform(.5, 1.1), q.uniform(3, 8.5), j + seed, 5, .02)
        for j in range(int(w / 3.4)):                                                                  # 물보라가 얼어 쌓인 밑동
            x = -w * .5 + w * j / max(1, int(w / 3.4) - 1)
            body(g, ("IceW", "IceA", "IceW")[j % 3], AT(x, -5.4 - q.uniform(0, 2.4), -.8), [(q.uniform(2.6, 4), 0), (2.6, 1.6), (1.2, q.uniform(2.4, 4.4))], j + seed, 7)
    return f


def crystal(rows):
    """바위 틈에서 자란 얼음 결정: (x, y, 굵기, 길이, 기운 만큼, 기운 쪽)"""
    def f(g):
        for i, (x, y, r, h, t, a) in enumerate(rows):
            shard(g, ("IceB", "IceA", "IceC", "IceD")[i % 4], AT(x, y, -1.2) @ RZ(a) @ RY(t), r, h, i + 3, 6, .32)
        body(g, "IceW", AT(0, 0, -.8), [(4.2, 0), (3.6, .7), (2.2, 1.3)], 5, 9)
    return f


def glaze(w, h, seed):
    """벽에 앉은 얼음(두께 1.4 안쪽): 흘러내린 자국"""
    def f(g):
        q = random.Random(seed)
        n = int(w / 2.3)
        for i in range(n):
            x, t, b = -w / 2 + w * (i + .5) / n, h * q.uniform(.86, 1), h * (.05 + .4 * abs((i + .5) / n - .45)) + h * q.uniform(0, .2)
            r = w / n * q.uniform(.72, 1.1)
            d = q.uniform(.5, 1.2)
            C.loft(g, ("IceA", "IceC", "IceB")[i % 3], AT(x, 0, 0), [[V((r * k * a, -d * e * c, z)) for a, c in ((-1, -.2), (-.7, .7), (0, 1), (.7, .7), (1, -.2))] for z, k, e in ((b, .16, .3), (b + (t - b) * .25, .6, .8), (b + (t - b) * .6, 1, 1), (t, .8, .5))])
    return f


def fringe(g):
    """들보 밑에 늘어진 고드름 한 줄(길이 12)"""
    for i, (x, r, h) in enumerate(((-5.6, .3, 1.6), (-4.8, .42, 2.9), (-3.9, .26, 1.2), (-3.1, .5, 3.6), (-2.2, .34, 1.9), (-1.2, .3, 1.1), (-.3, .46, 2.7), (.7, .3, 1.5), (1.6, .52, 4.2), (2.6, .34, 2.1), (3.5, .28, 1.0), (4.3, .44, 3.1), (5.3, .32, 1.7))):
        spike(g, ("IceA", "IceB")[i % 2], AT(x, .1 * (i % 3 - 1), .2) @ DOWN, r, h, i, 5)
    C.loft(g, "IceW", AT(0, 0, 0), [[V((x * k, y * k, z)) for x, y in ((-6, -.5), (6, -.6), (6, .5), (-6, .6))] for z, k in ((-.16, .97), (.2, 1))])


KIT = dict(
    Ice_Hang_A=icicles([(0, 0, 1.5, 11), (2.2, .8, 1.0, 7), (-2.1, -.5, 1.1, 8.4), (.8, -2, .7, 4.8), (-1.2, 1.9, .6, 4), (3.6, -.9, .5, 3), (-3.7, .9, .55, 3.6)]),
    Ice_Hang_B=icicles([(-1.6, 0, 1.2, 7.6), (.6, .6, 1.7, 14), (3, -.4, 1.1, 9), (5, .5, .7, 5), (-3.6, .4, .8, 5.4), (1.6, -1.9, .6, 4.4), (-.4, 2.2, .5, 3.2), (-5.2, -.3, .5, 2.8)]),
    Ice_Hang_C=icicles([(0, 0, 2.6, 26), (3.4, 1, 1.7, 16), (-3.2, -.8, 1.9, 19), (1.2, -3.4, 1.3, 11), (-1.8, 3.2, 1.2, 9), (5.6, -1, .9, 7), (-5.8, .8, 1, 8), (3.6, 4, .8, 6), (-4, -3.8, .7, 5)]),
    Ice_Column_A=column(2, [(.4, 8.4, 2.6, (0, 60)), (2.3, 9.6, 2.2, (0, 20)), (3.7, 8.2, 2.4, (34, 60)), (5.2, 10, 1.8, (0, 13)), (1.5, 9.4, 1.7, (42, 60))]),
    Ice_Column_B=column(7, [(.9, 9, 2, (30, 60)), (2.8, 8.6, 3, (0, 60)), (4.1, 10.2, 2, (0, 17)), (5.6, 8.8, 2.4, (0, 26)), (0, 9.8, 1.6, (40, 60))]),
    Ice_Spike_A=stalag([(0, 0, 3, 17), (4, 1.4, 2, 9.4), (-3.6, -1.2, 2.2, 11), (1.4, -4, 1.4, 6), (-1.8, 3.8, 1.3, 5)]),
    Ice_Spike_B=stalag([(-1, 0, 2.2, 10), (2.4, .8, 1.6, 7), (.4, -2.8, 1.2, 4.6), (-3.8, 1.6, 1, 3.4)]),
    Ice_Fall_A=fall(46, 92, 4, ((.36, 3.4), (.68, 4.4))), Ice_Fall_B=fall(24, 46, 9, ((.52, 3),)), Ice_Fall_C=fall(34, 110, 15, ((.22, 2.6), (.5, 4), (.8, 3.4))),
    Ice_Crystal_A=crystal([(0, 0, 1.7, 13, .08, 0), (1.8, 1, 1.3, 9.6, .42, .5), (-1.9, .6, 1.4, 10.4, .36, 2.8), (.6, -1.9, 1.1, 7.6, .55, 5), (-1, 2, .9, 6, .6, 1.8), (2.6, -1.2, .8, 4.8, .75, 5.7), (-2.6, -1.4, .8, 5, .7, 3.8)]),
    Ice_Crystal_B=crystal([(-.4, 0, 1.2, 7.4, .2, 3.4), (1.2, .6, 1, 5.8, .5, .3), (-1.6, 1, .8, 4.2, .6, 2.4), (.6, -1.4, .7, 3.8, .7, 5.2)]),
    Ice_Crystal_C=crystal([(0, 0, 2.6, 24, .16, 1), (3, .6, 2, 17, .4, .2), (-2.8, 1.4, 2.2, 19, .34, 2.7), (1, -3.2, 1.7, 13, .5, 4.9), (-2, -2.6, 1.4, 9.6, .62, 3.9), (1.6, 3.2, 1.3, 9, .6, 1.2), (5, -1.6, 1, 7, .8, 5.9), (-5, .4, 1.1, 7.4, .82, 3.1)]),
    Ice_Glaze_A=glaze(22, 26, 3), Ice_Glaze_B=glaze(14, 18, 8), Ice_Fringe=fringe)
PREFIX = {"V%02d" % (i + 1): "V_" + n for i, n in enumerate(KIT)}

if __name__ == "__main__":
    A.ship(KIT, PREFIX, "FrostKit")
