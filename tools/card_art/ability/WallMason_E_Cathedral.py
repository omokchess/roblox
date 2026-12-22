# -*- coding: utf-8 -*-
"""대성당 — 석공이 쌓은 쌍탑 대성당 정면(돌 줄눈, 장미창, 뾰족 아치 문), 왼 첨탑 끝에 붉은 제비꼬리 깃발"""
import numpy as np
from bloom import sheet
from carve import box, ink_mat, planes, sdf, stone_mats
from lib import OPT, fbm3, mat, sstep, tube
from props import A, unit

YF, YT = -0.55, -0.66          # 본당 정면, 탑 정면(조금 앞)
RZ, RR = 1.50, 0.28            # 장미창 높이·반지름
SLOPE = [((1, 0, 1.14), 0.0), ((-1, 0, 1.14), 0.0)]   # 박공 지붕 비탈(꼭대기 z 2.42, 처마 1.86)


def arch(x, z, hw, z0, zb):
    """뾰족 아치 구멍(정삼각 아치): 안쪽 음수"""
    c1 = np.hypot(x - hw, z - z0) - 2 * hw
    c2 = np.hypot(x + hw, z - z0) - 2 * hw
    return np.maximum(np.where(z < z0, np.abs(x) - hw, np.maximum(c1, c2)), zb - z)


def pyramid(P, c, w, h):
    q = P - np.asarray(c)
    d = -q[:, 2]
    for n in ((h, 0, w), (-h, 0, w), (0, h, w), (0, -h, w)):
        n = unit(A(*n))
        d = np.maximum(d, q @ n - n[2] * h)
    return d


def walls(P):
    x, y, z = P.T
    f = box(P, A(1.42, 0.95, 0.08), 0.02, at=(0, 0.15, 0.08))                                    # 받침 두 단
    f = np.minimum(f, box(P, A(1.34, 0.90, 0.06), 0.02, at=(0, 0.17, 0.20)))
    f = np.minimum(f, box(P, A(0.64, 0.75, 0.80), 0.01, at=(0, YF + 0.75, 1.06)))                 # 본당
    f = np.minimum(f, planes(P - A(0, 0, 2.42), box(P, A(0.64, 0.75, 0.33), 0.0, at=(0, YF + 0.75, 2.12)), SLOPE))   # 박공
    for s in (-1, 1):
        cx = s * 0.98
        t = box(P, A(0.34, 0.34, 1.10), 0.01, at=(cx, YT + 0.34, 1.36))
        t = np.minimum(t, box(P, A(0.39, 0.39, 0.05), 0.01, at=(cx, YT + 0.34, 1.86)))           # 띠돌
        t = np.minimum(t, box(P, A(0.38, 0.38, 0.05), 0.01, at=(cx, YT + 0.34, 2.48)))           # 난간 턱
        for bx in (cx - 0.33, cx + 0.33):                                                         # 버팀벽: 위로 갈수록 물러난다
            b = box(P, A(0.065, 0.12, 0.80), 0.01, at=(bx, YT - 0.08, 1.06))
            b = np.minimum(b, box(P, A(0.055, 0.07, 0.30), 0.01, at=(bx, YT - 0.03, 2.10)))
            t = np.minimum(t, planes(P - A(bx, YT - 0.20, 1.86), b, [((0, -1, 1.2), 0.0)]))
        f = np.minimum(f, t)
        for wx, z0, hw, zb in ((cx - 0.11, 2.08, 0.07, 1.96), (cx + 0.11, 2.08, 0.07, 1.96), (cx, 1.30, 0.095, 1.05)):   # 탑 창
            f = np.maximum(f, -np.maximum(arch(x - wx, z, hw, z0, zb), np.abs(y - YT) - 0.10))
    for k, (hw, d) in enumerate(((0.28, 0.05), (0.22, 0.13), (0.17, 0.26))):                       # 세 겹으로 물러나는 문
        f = np.maximum(f, -np.maximum(arch(x, z, hw, 0.62 + 0.02 * k, 0.26), np.abs(y - YF) - d))
    # 장미창: 둥근 구멍에 바퀴살·고리 돌만 남긴다
    q = np.hypot(x, z - RZ)
    ang = np.arctan2(z - RZ, x)
    lace = np.minimum(np.abs(q - RR * 0.55) - 0.02, q - 0.06)
    lace = np.minimum(lace, np.maximum(np.abs(np.sin(ang * 4)) * q - 0.02, q - RR))
    lace = np.maximum(lace, np.abs(y - (YF + 0.04)) - 0.035)
    f = np.maximum(f, -np.maximum(np.maximum(q - RR, np.abs(y - YF) - 0.18), -lace))
    f = np.minimum(f, np.maximum(np.abs(q - RR - 0.035) - 0.03, np.abs(y - YF + 0.02) - 0.03))      # 창 둘레 테
    return f


def joints(V):
    """돌 줄눈: 0.115 높이 줄마다 엇갈린 세로 줄(앞면은 x, 옆면은 y 를 따라)"""
    x, y, z = V.T
    row = np.floor(z / 0.115)
    hz = 1 - sstep(0.0, 0.011, np.abs((z + 0.0575) % 0.115 - 0.0575))
    u = (x + y) / 0.24 + 0.5 * (row % 2)
    hx = 1 - sstep(0.0, 0.011, np.abs((u + 0.5) % 1 - 0.5) * 0.24)
    return 0.012 * np.maximum(hz, hx) * (z > 0.29) + 0.006 * fbm3(V, 3.0, 5, 3)


def build():
    OPT.update(el=10, az=-26, lens=75, sep=11.5, fill=0.95, gamma=1.05, sky=0.8, amb=0.42, zj=0.02, crease=0.11)
    stone = stone_mats()[0]
    slate = mat("Slate", 0.40, 0.9, axis=unit(A(0.2, 0.3, 1)), sep=0.85)
    door = mat("Door", 0.18, 0.8, axis=(1, 0, 0), sep=0.8)
    flag = mat("Flag", 0.40, 0.8, hd=True, red=True, sep=0.8, crease=False)
    pole = mat("Pole", 0.3, 0.4, 0.8, axis=(0, 0, 1), sep=0.8)
    sdf("Walls", walls, A(-1.5, -0.9, -0.01), A(1.5, 1.15, 2.6), 0.011, stone, disp=joints)

    def roof(P):                                                                                  # 박공 위 슬레이트 껍질(정면 벽 뒤에서 시작)
        outer = planes(P - A(0, 0, 2.42), box(P, A(0.71, 0.74, 0.40), 0.0, at=(0, YF + 0.82, 2.15)), [(n, 0.07) for n, _ in SLOPE])
        return np.maximum(outer, -planes(P - A(0, 0, 2.42), box(P, A(0.9, 0.9, 0.9), 0.0, at=(0, YF + 0.8, 2.0)), SLOPE))
    sdf("Roof", roof, A(-0.8, YF, 1.7), A(0.8, YF + 1.65, 2.55), 0.01, slate)

    def spires(P):
        d = None
        for s in (-1, 1):
            cx = s * 0.98
            e = pyramid(P, (cx, YT + 0.34, 2.53), 0.29, 1.25)
            for ox in (-0.31, 0.31):
                for oy in (-0.31, 0.31):
                    e = np.minimum(e, pyramid(P, (cx + ox, YT + 0.34 + oy, 2.53), 0.06, 0.34))
            d = e if d is None else np.minimum(d, e)
        return d
    sdf("Spires", spires, A(-1.45, YT - 0.1, 2.45), A(1.45, YT + 0.8, 3.85), 0.008, slate)
    sdf("Door", lambda P: np.maximum(arch(P[:, 0], P[:, 2], 0.17, 0.66, 0.26), np.abs(P[:, 1] - (YF + 0.23)) - 0.02), A(-0.3, YF + 0.15, 0.2), A(0.3, YF + 0.3, 1.2),
        0.008, door)
    sdf("Glass", lambda P: np.maximum(np.hypot(P[:, 0], P[:, 2] - RZ) - RR - 0.02, np.abs(P[:, 1] - (YF + 0.13)) - 0.015), A(-0.4, YF, RZ - 0.4), A(0.4, YF + 0.2, RZ + 0.4),
        0.008, ink_mat())
    # 왼 첨탑 끝 깃대와 붉은 제비꼬리 깃발(바람에 오른쪽으로)
    top = A(-0.98, YT + 0.34, 3.74)
    tube("Pole", [top, top + A(0, 0, 0.25), top + A(0, 0, 0.55)], [0.022, 0.018, 0.014], pole, n=10)
    sheet("Flag", [top + A(0.01, 0, 0.47), top + A(0.22, -0.02, 0.45), top + A(0.45, 0.02, 0.42), top + A(0.66, 0, 0.40)], A(0, -1, 0.1),
          [0.085, 0.08, 0.072, 0.065, 0.06], flag, wave=0.03, notch=0.10, seed=2, ns=60, nt=21, solid=0.01)
