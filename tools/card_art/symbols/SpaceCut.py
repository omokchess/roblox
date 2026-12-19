# -*- coding: utf-8 -*-
"""공간의 이해 — 유리창처럼 깨져 조각난 밤하늘(초승달과 별이 조각마다 어긋난다)"""
import numpy as np
from bloom import A, fill, grow, star
from gear import px, shot
from lib import OPT, RH, RW, mat, mesh, rot, unit


def build():
    OPT.update(el=0, az=0, lens=85, sep=10.5, ground=False, fill=0.95, gamma=1.5, sky=0.6, amb=0.4, zj=0.03, local=0.1, lo=1, hi=99)
    night = mat("Night", 0.07, 0.35, 0.5, axis=unit([0.12, 0, 1]), crease=False)
    rim = mat("Rim", 1.0, 0.6, hatch=False, line=0.8)
    rng = np.random.default_rng(12)
    # 깨진 금: 가운데 맞은 자리에서 뻗은 살 열셋 + 둘레 금 두 겹(손 좌표 각도)
    ang = np.radians([4, 29, 57, 83, 112, 141, 166, 193, 219, 248, 274, 302, 331])
    n = len(ang)
    box = lambda a: min(2.75 / max(abs(np.cos(a)), 1e-3), 2.0 / max(abs(np.sin(a)), 1e-3))       # 네모 창
    r0 = 0.30 + rng.uniform(0, 0.22, n)
    r1 = 0.95 + rng.uniform(-0.15, 0.30, n)
    r2 = np.array([box(a) for a in ang]) * rng.uniform(0.86, 1.04, n)
    pt = lambda i, r: A(r * np.cos(ang[i % n]), r * np.sin(ang[i % n]))
    cells = []
    for i in range(n):
        j = (i + 1) % n
        a, b, c, d, e, f = pt(i, r0[i]), pt(j, r0[j]), pt(i, r1[i]), pt(j, r1[j]), pt(i, r2[i]), pt(j, r2[j])
        # 안쪽 고리: 어떤 조각은 이미 튀어 나가고 없다
        if i not in (2, 8):
            cells.append([a, c, d, b] if i % 3 else [(a + b) / 2, c, d])
        # 바깥 고리: 큰 조각 또는 대각으로 한 번 더 갈라진 둘
        am = (ang[i] + (ang[j] - ang[i]) % (2 * np.pi) / 2)
        far = A(np.cos(am), np.sin(am)) * box(am) * rng.uniform(0.93, 1.06)
        if i % 2:
            cells += [[c, e, far, d], [d, far, f]]
        else:
            m = (c + d) / 2 + A(0, 0)
            cells += [[c, e, far, m], [m, far, f, d]] if i % 4 else [[c, e, far, f, d]]
    stars = [(-1.95, 1.18, 0.30), (-0.62, 1.42, 0.20), (-2.18, -0.42, 0.24), (-1.15, -1.28, 0.34), (0.55, -1.48, 0.20), (2.10, -0.62, 0.30), (1.28, -1.02, 0.15), (2.35, 0.30, 0.16),
             (-1.30, 0.42, 0.16), (0.12, 0.98, 0.14), (-2.42, 0.48, 0.13), (2.2, -1.55, 0.18), (-0.25, -0.95, 0.13), (-2.2, -1.45, 0.16), (0.85, 0.35, 0.12), (-0.75, -0.35, 0.12)]
    dots = rng.uniform((-2.7, -1.95), (2.7, 1.95), (90, 2))
    cr = A(1.36, 0.94)                                                             # 초승달
    t = np.linspace(0, 2 * np.pi, 80)
    o = np.stack([np.cos(t), np.sin(t)], -1) * 0.74
    tf = {}
    for k, c in enumerate(cells):
        c = np.array(c)
        g = c.mean(0)
        d = np.linalg.norm(g)
        c = g + (c - g) * (1 - 0.055 / max(np.sqrt(abs(np.cross(c[1] - c[0], c[2] - c[0]))), 0.3))
        u = g / (d + 1e-9)
        near = np.exp(-d / 1.1)
        R = rot((u[1], 0, -u[0]), rng.uniform(8, 18) + 30 * near) @ rot((0, 1, 0), rng.uniform(-5, 5) + 16 * near * rng.choice([-1, 1]))
        mv = A(u[0], 0, u[1]) * (0.10 + 0.05 * d + rng.uniform(0, 0.05)) + A(0, -1.0 * near - rng.uniform(0, 0.15), 0)
        W = lambda p, y=0.0: (np.column_stack([p[:, 0] - g[0], np.full(len(p), y), p[:, 1] - g[1]]) @ R.T) + A(g[0], 0, g[1]) + mv
        m = len(c)
        fr, bk = W(c, -0.045), W(c, 0.17)
        ob = mesh("Sh%d" % k, fr, [tuple(range(m))], night, smooth=False)
        tf[ob.pass_index] = W
        mesh("Rm%d" % k, np.vstack([fr, bk]), [(i, (i + 1) % m, (i + 1) % m + m, i + m) for i in range(m)] + [tuple(range(m, 2 * m))[::-1]], rim, smooth=False)
    # 튀는 유리 부스러기
    for k, (x, z, r, a) in enumerate(((0.02, 0.05, 0.13, 20), (0.22, -0.12, 0.08, 70), (-0.16, -0.10, 0.07, 130), (0.38, 0.52, 0.10, 10), (-0.42, -0.62, 0.11, 50))):
        tri = A(x, -1.0, z) + np.array([rot((0, 1, 0), a + q) @ A(r * s, 0.04 * s, 0) for q, s in ((0, 1.5), (110, 0.8), (230, 1.0))])
        mesh("Cr%d" % k, np.vstack([tri, tri + A(0, 0.05, 0)]), [(0, 1, 2), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], night if k % 2 else rim, smooth=False)
    f = shot()
    wh, red = np.zeros((RH, RW)), np.zeros((RH, RW))
    for idx, W in tf.items():
        on = f["ob"] == idx
        M = fill([px(W(o + cr, -0.05))]) * (1 - fill([px(W(o * 0.86 + cr + A(0.30, 0.15), -0.05))]))
        for j, (x, z, r) in enumerate(stars):
            S = fill([px(W(star(4, r * 1.25, r * 1.25 * 0.20) + A(x, z), -0.05))])
            if j == 5:
                red = np.maximum(red, S * on)
                M = np.maximum(M, grow(S, 7))
            else:
                M = np.maximum(M, S)
        M = np.maximum(M, fill([px(W(star(4, 0.030, 0.022) + p, -0.05)) for p in dots]))
        wh = np.maximum(wh, M * on)
    f["white"], f["black"], f["accent"] = wh * (1 - red), red, red
    return f
