# -*- coding: utf-8 -*-
"""앙코르 박수 — 한 번 더 감는 태엽 열쇠. 감은 만큼 춤이 다시 돈다"""
from workshop import *


def build():
    look(el=5, side=0.72, fill=0.94, ground=False)
    st = mat("Key", 0.40, 0.3, 0.75, axis=(0.3, 1, 0.3), sep=0.85, crease=False)
    dk, br = iron("Dk", 0.26, axis=(0, 0, 1)), brass("Br", 0.8)
    d = unit(A(0.50, -0.42, -0.72))               # 자루가 오른쪽 아래 앞으로
    X = unit(np.cross(d, A(0.2, 1, 0.1)))
    X = X if X[0] > 0 else -X
    R = np.stack([X, unit(np.cross(d, X)), d], 1)
    c = A(-0.25, 0, 0.7)
    # 나비꼴 손잡이: 국소 (x, -z) 판
    M = np.stack([X, -d, np.cross(X, -d)], 1)
    lobe = lambda s, k=1.0: np.stack([s * (0.72 + 0.62 * k * np.cos(t)), 0.10 + (0.62 - 0.10 * s * 0) * k * np.sin(t) + 0.10 * np.cos(t)], -1)
    t = np.linspace(0, 2 * np.pi, 60, endpoint=False)

    def f(P):
        q = P[:, :2]
        a = np.minimum(np.linalg.norm((q - A(0.82, 0.12)) / A(0.80, 0.62), axis=-1), np.linalg.norm((q - A(-0.82, 0.12)) / A(0.80, 0.62), axis=-1)) - 1
        a = a * 0.62
        a = smin(a, np.maximum(np.abs(q[:, 0]) - 0.24, np.abs(q[:, 1] + 0.15) - 0.45), 0.16)
        h = np.minimum(np.linalg.norm((q - A(0.90, 0.14)) / A(0.40, 0.30), axis=-1), np.linalg.norm((q - A(-0.90, 0.14)) / A(0.40, 0.30), axis=-1)) - 1
        a = np.maximum(a, -h * 0.3)
        b = np.abs(P[:, 2]) - 0.10
        r = 0.05
        return np.minimum(np.maximum(a + r, b + r), 0) + np.hypot(np.maximum(a + r, 0), np.maximum(b + r, 0)) - r
    sdf("Wing", f, A(-1.75, -0.75, -0.2), A(1.75, 0.85, 0.2), 0.018, st, R=M, at=c)
    lathe("Sh", [(0.001, 0.30), (0.20, 0.32), (0.25, 0.42), (0.20, 0.52), (0.145, 0.56), (0.145, 1.30), (0.20, 1.34), (0.20, 1.42), (0.145, 1.46), (0.145, 1.92), (0.22, 1.96), (0.22, 2.38)], dk, n=70, at=c, R=R)
    lathe("Rb", [(0.150, 0.72), (0.19, 0.74), (0.19, 1.12), (0.150, 1.14)], red("Rb"), n=70, at=c, R=R)
    e = c + d * 2.38
    lathe("En", [(0.22, -0.02), (0.22, 0.0), (0.001, 0.0)], br, n=60, at=e, R=R)
    board("Sq", (0.20, 0.20, 0.03), black("Hole"), R, e + d * 0.0, grain=0, r=0.005)
    o = c + d * 0.05
    ring = lambda s: o + d * -0.25 + 1.75 * (np.cos(np.radians(np.linspace(18, 74, 40)) + (np.pi if s < 0 else 0))[:, None] * X + 0.62 * np.sin(np.radians(np.linspace(18, 74, 40)) + (np.pi if s < 0 else 0))[:, None] * A(0, 0, 1))
    room(*(ring(1) * 1.03), *(ring(-1) * 1.03))

    def draw(B):
        # 감는 쪽을 가리키는 휜 화살 둘(축 둘레 타원)
        for s in (1, -1):
            p = ring(s)
            stroke(B, px(p), (2, 12, 12))
            head(B, p[-4], p[-1], 34, 12)
    return marks(draw)
