# -*- coding: utf-8 -*-
"""자기권 — 말굽자석과 그 둘레에 겹겹이 감긴 자기력선(두 극을 지나는 원호)"""
import numpy as np
from gear import A, back, px, shot, stroke
from lib import OPT, RH, RW, grid, mat, noise3


def build():
    OPT.update(el=12, az=-20, lens=75, sep=11.5, ground=False, gamma=1.1, sky=0.9, amb=0.45, zj=0.02, violet=True, line=1.05, crease=0.12,
               frame=[(-1.95, 0, -1.40), (1.95, 0, -1.40), (0, 0, 1.52)])
    steel = mat("Steel", 0.92, 0.35, 0.5, axis=(0.2, 0.2, 1), sep=0.95)
    body = mat("Body", 0.20, 0.4, 0.4, hd=True, sep=0.9)
    a0, leg, hw, ht = 0.60, 0.62, 0.21, 0.20                                  # 굽은 반지름, 다리 길이, 단면 반폭·반두께
    # 길: 왼 극 → 아래로 굽어 → 오른 극(극은 위). 끝은 살짝 안으로 모인다
    t = np.linspace(0, 1, 260)
    e = np.linspace(np.pi, 2 * np.pi, 160)
    path = np.vstack([np.stack([-a0 + 0 * t[:60], np.linspace(leg, 0, 60, endpoint=False)], -1), np.stack([a0 * np.cos(e), a0 * np.sin(e)], -1),
                      np.stack([a0 + 0 * t[:60], np.linspace(0, leg, 61)[1:]], -1)])
    path[:, 0] *= 1 + 0.02 * np.sin(path[:, 1] * 2)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    q = np.linspace(0, s[-1], 420)
    p = np.stack([np.interp(q, s, path[:, k]) for k in (0, 1)], -1)
    T = np.gradient(p, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = np.stack([-T[:, 1], T[:, 0]], -1)
    th = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    c, d = np.cos(th), np.sin(th)
    k = 1 / (np.abs(c) ** 9 + np.abs(d) ** 9) ** (1 / 9)                       # 모서리가 닳은 네모 단면
    cut = int(0.36 / (q[1] - q[0]))                                             # 흰 극 자리

    def skin(name, i0, i1, m, grow, caps):
        Pp = p[i0:i1, None] + (hw + grow) * (k * c)[None, :, None] * N[i0:i1, None]
        P = np.dstack([Pp[..., 0], np.broadcast_to((ht + grow) * k * d, Pp.shape[:2]), Pp[..., 1]])
        P = P - 0.010 * np.abs(noise3(P * 5, 1, 4))[..., None] * np.dstack([0 * Pp[..., 0], np.sign(P[..., 1]), 0 * Pp[..., 0]])
        rows = [P]
        for at_, row in ((0, P[:1]), (-1, P[-1:])):
            if caps:
                m_ = row.mean(1, keepdims=True)
                rows = ([m_ + (row - m_) * 0.01] + rows) if at_ == 0 else (rows + [m_ + (row - m_) * 0.01])
        o = grid(name, np.concatenate(rows), m, cu=True, hd="u")
        return o
    skin("Body", cut, len(p) - cut, body, 0.012, True)
    skin("PoleL", 0, cut + 1, steel, 0.0, True)
    skin("PoleR", len(p) - cut - 1, len(p), steel, 0.0, True)
    f = shot()

    # 자기력선: 두 극을 지나는 원들(위로 낮은 활 → 높은 활, 아래로는 자석을 감싸 돈다)
    B, Vi = np.zeros((RH, RW)), np.zeros((RH, RW))
    top = leg + 0.02

    def arc(b, up, x0=a0, n=120):
        """극에서 극까지 위(up=1)·아래(-1)로 b 만큼 부푼 활"""
        h = (b * b - x0 * x0) / (2 * b)
        r = np.hypot(x0, h)
        g = np.arctan2(h, x0)
        a = np.linspace(-g, np.pi + g, n) if b > x0 else np.linspace(np.pi / 2 - np.arcsin(x0 / r), np.pi / 2 + np.arcsin(x0 / r), n)
        return np.stack([r * np.cos(a), 0 * a, top + up * ((b - r) + r * np.sin(a))], -1)
    up = ((0.17, 10, 1), (0.31, 10, 1), (0.47, 10, 1), (0.66, 9, 0), (0.88, 9, 0))
    for b, w, v in up:
        stroke(Vi if v else B, px(arc(b, 1)), [w * 0.6, w, w, w, w * 0.6])
    for b, w in ((1.62, 10), (1.82, 9), (2.06, 9)):
        stroke(B, px(arc(b, -1)), [w * 0.6, w, w, w, w * 0.6])
    # 쇳가루: 선과 선 사이를 따라 늘어선 짧은 획
    rng = np.random.default_rng(3)
    for b, u, n in ((0.24, 1, 5), (0.39, 1, 7), (0.565, 1, 9), (0.77, 1, 11), (1.72, -1, 22), (1.94, -1, 24)):
        q = px(arc(b, u, n=400))
        for i in range(n):
            m = int((i + 0.5 + rng.uniform(-0.18, 0.18)) / n * 400)
            stroke(B, q[max(m - 7, 0):m + 8], [2, 6.5, 2])
    M = np.maximum(B, Vi) * back(f)
    f["black"], f["accent"] = M, Vi * back(f)
    return f
