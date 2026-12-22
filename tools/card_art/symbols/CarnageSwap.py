# -*- coding: utf-8 -*-
"""종막 - 참살(약식) — 붉은 끈으로 이은 두 눈가면이 자리를 바꾼다. 잔잔한 흰 것(질서)과 뿔이 선 검은 것(폭동).
얼굴 전체 가면은 잘린 머리로 읽힐 수 있어 눈만 가리는 무도회 가면으로 한다"""
import numpy as np
from gear import A, back, px, shot, stroke
from lib import OPT, RH, RW, ball, grid, mat, rot, spline, sstep, tube, unit
from props import poly2, strip

CALM = [(0, 0.40), (0.45, 0.56), (0.95, 0.62), (1.36, 0.44), (1.44, 0.10), (1.22, -0.32), (0.78, -0.52), (0.40, -0.40), (0.18, -0.34), (0, -0.50)]
RAGE = [(0, 0.16), (0.34, 0.50), (0.84, 0.78), (1.28, 1.02), (1.72, 1.50), (1.56, 0.78), (1.46, 0.42), (1.74, 0.16), (1.36, -0.02), (1.34, -0.46), (0.96, -0.30), (0.70, -0.62), (0.44, -0.40), (0.20, -0.42), (0, -0.92)]


def halfmask(nm, half, eye, at, R, m, trim, smooth, k=1.0):
    """눈가면: 좌우 같은 윤곽(오른쪽 반만 찍는다), 휜 판에 콧등이 솟고 테를 둘렀다. eye(x, z)->거리(안쪽 음수)"""
    h = np.asarray(half, np.float64)
    q = np.vstack([h, (h * [-1, 1])[-2:0:-1]])
    if smooth:
        q = spline(np.column_stack([q, 0 * q[:, 0]]), 160, closed=True)[:, :2]
    put = lambda P: (np.asarray(P) * k) @ np.asarray(R).T + np.asarray(at)

    def y(x, z):
        n = np.exp(-(x / 0.17) ** 2) * sstep(0.35, -0.35, z)
        brow = 0.10 * np.exp(-((eye(x, z) - 0.10) / 0.07) ** 2)          # 눈 둘레가 도드라진다
        return 0.34 * (x / 1.5) ** 2 - 0.40 * n - brow
    x, z = np.meshgrid(np.linspace(-1.85, 1.85, 640), np.linspace(-1.0, 1.6, 460))
    d = poly2(np.stack([x.ravel(), z.ravel()], -1), q).reshape(x.shape)
    e = eye(x, z)
    far = d > 0.03                                                    # 안 쓰는 점은 가운데로(화면 맞추기를 흔들지 않게)
    x, z = np.where(far, 0, x), np.where(far, 0, z)
    grid(nm, put(np.stack([x, y(x, z), z], -1)), m, keep=(d < 0) & (e > 0), solid=0.05)
    L = np.vstack([q, q[:1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
    t = np.linspace(0, s[-1], 420, endpoint=False)
    c = np.stack([np.interp(t, s, L[:, i]) for i in (0, 1)], -1)
    tube(nm + "T", put(np.stack([c[:, 0], y(c[:, 0], c[:, 1]) - 0.02, c[:, 1]], -1)), 0.040 * k, trim, closed=True, n=10)
    return put, y


def build():
    OPT.update(el=4, az=0, lens=90, sep=11.0, ground=False, fill=0.86, gamma=1.05, sky=0.8, amb=0.5, zj=0.03, crease=0.14)
    pale = mat("Calm", 0.90, 0.6, axis=unit([0.10, 0.35, 1]), sep=1.0)
    dark = mat("Rage", 0.26, 0.5, 0.2, axis=unit([0.10, 0.35, 1]), sep=0.9)
    gilt = mat("Gilt", 0.72, 0.3, 0.7, hd=True, sep=0.75)
    iron = mat("Edge", 0.80, 0.3, 0.6, hd=True, sep=0.75)
    red = mat("Red", 0.34, 0.7, hd=True, red=True, sep=0.8, crease=False, line=0.85)

    def calm(x, z):
        u = np.abs(x) - 0.66
        return (np.hypot(u / 0.33, (z - 0.07 + 0.35 * u ** 2 + 0.10 * u) / 0.135) - 1) * 0.135

    def rage(x, z):
        u = np.abs(x) - 0.70
        w = z - 0.10 - 0.55 * u                                         # 눈꼬리가 치켜섰다
        return np.maximum((np.hypot(u / 0.40, (w + 0.02) / 0.19) - 1) * 0.19, w - 0.055)
    Rl = rot((0, 1, 0), -15) @ rot((0, 0, 1), -10)
    Rr = rot((0, 1, 0), -11) @ rot((0, 0, 1), 12)
    p1, y1 = halfmask("Calm", CALM, calm, A(-1.02, 0.0, 1.12), Rl, pale, gilt, True, 1.12)
    p2, y2 = halfmask("Rage", RAGE, rage, A(1.02, -0.25, -0.62), Rr, dark, iron, False, 1.12)
    # 이마의 작은 장식: 잔잔한 쪽은 구슬 셋, 성난 쪽은 가시 셋
    for i, x in enumerate((-0.20, 0, 0.20)):
        z = 0.30 - 0.3 * abs(x) * 0.4
        ball("Pl%d" % i, p1([(x, y1(np.array(x), np.array(z)) - 0.06, z)])[0], 0.062 if i == 1 else 0.048, gilt, n=16)
    # 끈: 두 가면의 관자놀이를 잇는 두 가닥과 늘어진 끝
    a, b = (p1([(s * 1.36, 0.28, 0.12)])[0] for s in (-1, 1))
    c, e = (p2([(s * 1.50, 0.32, 0.22)])[0] for s in (-1, 1))
    side = (0.2, -0.3, 1)
    strip("S1", [b, b + A(0.50, 0.0, 0.30), b + A(1.05, 0.05, 0.12), e + A(0.42, 0.05, 0.62), e + A(0.24, 0, 0.12), e], [side, side, (0.6, -0.3, 0.8), (1, -0.3, 0.1), (1, -0.3, -0.2), side], 0.075, red)
    strip("S2", [a, a + A(-0.42, 0.0, -0.22), a + A(-0.46, 0.05, -0.90), c + A(-0.95, 0.05, 0.02), c + A(-0.40, 0, -0.10), c], [side, (1, -0.3, 0.4), (1, -0.3, 0), (0.6, -0.3, -0.8), side, side], 0.075, red)
    f = shot()
    B = np.zeros((RH, RW))
    for cx, cz, r, a0, a1, w in ((0.0, 0.25, 2.62, 38, 66, 9), (0.0, 0.25, 2.88, 42, 60, 6), (0.0, 0.25, 2.62, 218, 246, 9), (0.0, 0.25, 2.88, 222, 240, 6)):      # 서로 자리를 도는 활
        g = np.radians(np.linspace(a0, a1, 40))
        stroke(B, px(np.stack([cx + r * 1.05 * np.cos(g), 0 * g, cz + r * 0.80 * np.sin(g)], -1)), [1, w, w * 0.8, 1])
    f["black"] = B * back(f)
    return f
