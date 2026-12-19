# -*- coding: utf-8 -*-
"""무너뜨리기 — 허리가 꺾여 기우는 돌탑"""
import numpy as np
from carve import A, brick, ink_mat, shard, stone_mats
from lib import OPT, grid, lathe, mat, rot, spline, sstep, tube, unit


def build():
    OPT.update(el=10, az=0, lens=80, sep=11.5, fill=0.97, gamma=0.95, sky=0.6, amb=0.45, crease=0.13)
    ax = unit([0.3, 0.9, 0.6])
    a_, b_, c_ = (mat("Block%d" % k, v, 0.9, axis=ax) for k, v in enumerate((0.64, 0.46, 0.80)))
    stone = stone_mats()[0]
    black = ink_mat()
    flag = mat("Flag", 0.32, 0.8, hd=True, red=True, sep=0.85, crease=False)
    wood = mat("Pole", 0.5, 0.7, hd=True, sep=0.8)
    rng = np.random.default_rng(11)
    N, BH, G, RAD = 11, 0.40, 0.035, 1.12
    cnt = [0]

    def course(z, r, j, frame, skip=(), bd=0.42, h=BH, jitter=0.0, every=1):
        """돌 한 켜(앞쪽 반만): frame = (회전, 옮김)"""
        R, t = frame
        for k in range(0, N, every):
            w = 2 * np.pi * (k + 0.5 * (j % 2)) / N - np.pi / 2
            if np.sin(w) > 0.45 and every == 1:
                continue                                   # 뒤쪽은 안 보인다
            d = round(np.degrees(w) + 90) % 360            # 앞 = 0, 오른쪽 = 90
            if d in skip:
                continue
            l = 2 * r * np.tan(np.pi / N) - G
            Rk = rot((0, 0, 1), np.degrees(w) + 90) @ rot((0, 0, 1), rng.normal(0, 1.2 + 5 * jitter)) @ rot((0, 1, 0), rng.normal(0, 0.8 + 5 * jitter))
            p = A(np.cos(w), np.sin(w), 0) * (r - bd / 2 + rng.normal(0, 0.012 + 0.05 * jitter)) + A(0, 0, z)
            brick("T%d" % cnt[0], R @ p + t, (l, bd, h), (a_, b_, c_, a_)[rng.integers(4)], 100 + cnt[0], R=R @ Rk, vox=0.028, chip=0.11 + 0.08 * jitter)
            cnt[0] += 1

    # 아랫도리 다섯 켜(밑은 조금 벌어짐), 부러진 자리는 들쭉날쭉
    base = (np.eye(3), A(0, 0, 0))
    step = BH + G
    for j in range(6):
        r = RAD + 0.20 * max(0, 1 - j / 1.6)
        gone = {5: [k for k in range(360) if k > 190 or k < 20]}.get(j, [])          # 맨 위 켜는 왼쪽이 떨어져 나갔다
        course(step * (j + 0.5), r, j, base, skip=gone, jitter=(0, 0, 0, 0, 0.25, 0.5)[j])
    lathe("CoreA", [(0.001, 0.1), (RAD - 0.28, 0.1), (RAD - 0.28, step * 4.9), (0.001, step * 4.9)], black, n=40)

    # 윗도리: 오른쪽 모서리를 딛고 기운다
    R = rot((0, 1, 0), 25)
    piv = A(RAD - 0.12, 0, step * 5.75)
    up = (R, piv - R @ A(RAD - 0.12, 0, 0) + A(0.10, 0, 0.0))
    for j in range(4):
        gone = {0: [k for k in range(360) if 225 < k < 330]}.get(j, [])
        course(step * (j + 0.5), RAD, j + 1, up, skip=gone, jitter=(0.5, 0.2, 0, 0)[j])
    course(step * 4 + 0.12, RAD + 0.20, 0, up, h=0.24, bd=0.55)                      # 내민 턱
    course(step * 4 + 0.46, RAD + 0.22, 1, up, h=0.36, bd=0.40)
    course(step * 4 + 0.86, RAD + 0.22, 1, up, h=0.40, bd=0.40, every=2)             # 성가퀴 톱니
    C = lambda prof, nm: lathe(nm, prof, black, n=40, R=R, at=up[1])
    C([(0.001, 0.25), (RAD - 0.28, 0.25), (RAD - 0.28, step * 4), (RAD - 0.1, step * 4 + 0.5), (0.001, step * 4 + 0.5)], "CoreB")
    # 활 쏘는 틈
    w = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    sl = np.stack([0.085 * np.cos(w), 0 * w - RAD - 0.06, step * 2.05 + 0.36 * np.sign(np.sin(w)) * np.abs(np.sin(w)) ** 0.5], -1)
    grid("Slit", np.stack([sl * [1 * k, 1, 1] + A(0, 0, (1 - k) * 0) for k in (1.0, 0.5)] + [np.repeat(sl.mean(0)[None], 40, 0)]) @ R.T + up[1], black, cu=True)

    # 깃대와 붉은 깃발
    top = step * 4 + 0.55
    tube("Pole", np.array([(0, 0, top), (0, 0, top + 1.0), (0, 0, top + 1.75)]) @ R.T + up[1], 0.045, wood, n=14)
    p0 = R @ A(0, 0, top + 1.70) + up[1]
    dn = -(R @ A(0, 0, 1))
    s = np.linspace(0, 1, 90)[:, None]
    t = np.linspace(0, 1, 40)[None]
    ht = 0.62 * (1 - 0.35 * s)
    P = p0 + dn * (t * ht + 0.10 * s)[..., None] + A(-1, 0, 0.22) * (1.25 * s * (1 - 0.16 * (np.abs(t - 0.5) < 0.5) * (1 - 2 * np.abs(t - 0.5)) * sstep(0.6, 1, s)))[..., None]
    P = P + A(0, 1, 0.35) * (0.13 * np.sin(s * 8 + t * 1.2) * np.sqrt(s))[..., None]
    grid("Flag", P, flag, hd="u", solid=0.015)

    # 튀어나와 떨어지는 돌들(손 좌표)
    for k, (x, y, z, l, a1, a2, m) in enumerate(((-1.35, -0.4, 2.75, 0.62, 28, 20, a_), (-1.75, -0.6, 1.95, 0.55, -35, 40, c_), (-0.85, -0.95, 2.98, 0.50, -18, 15, c_), (-1.95, -0.5, 1.05, 0.48, 60, 30, b_),
                                                 (-1.75, -0.9, 0.20, 0.64, 5, 20, a_), (-0.95, -1.75, 0.18, 0.55, -6, -30, c_), (1.75, -0.8, 0.19, 0.60, 8, 35, b_), (-2.4, -0.3, 0.17, 0.5, 0, -15, b_))):
        brick("Fall%d" % k, (x, y, z), (l, 0.42, 0.38), m, 400 + k, R=rot((0, 1, 0), a1) @ rot((0, 0, 1), a2), vox=0.026, chip=0.10)
    for k, (x, y, z, r) in enumerate(((-0.45, -1.2, 2.60, 0.12), (-1.15, -0.9, 2.28, 0.10), (-1.35, -0.9, 3.25, 0.09), (-1.45, -1.0, 1.45, 0.09), (0.2, -2.0, 0.08, 0.13), (2.35, -1.0, 0.09, 0.15), (-2.2, -1.2, 0.07, 0.12))):
        shard("Chip%d" % k, (x, y, z), r, stone, 60 + k)
