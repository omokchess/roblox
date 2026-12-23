# -*- coding: utf-8 -*-
"""파상풍 발작 — 이를 앙다물 듯 호두를 문 호두까기. 껍데기에 막 금이 간다"""
from workshop import *


def build():
    look(el=17, az=0, side=0.70, fill=0.94)
    ir, nt, rd = iron("Ir", 0.38, axis=(1, 0.3, 0)), mat("Nt", 0.66, 0.8, axis=(0.2, 0.2, 1), sep=0.95, crease=False), red()
    ink = black("In")
    # 두 지렛대: 왼쪽 경첩, 오른쪽으로 벌어진 자루
    H = A(-1.65, 0, 1.0)
    g = 15
    for s in (-1, 1):
        u = rot((0, 1, 0), -s * g) @ A(1, 0, 0)
        w = np.cross(A(0, -1, 0), u) * 1.0
        w = w if w[2] * s > 0 else -w
        P = lambda x, y: H + u * x + w * y
        q = spline([P(0, 0), P(0.30, 0.20), P(0.75, 0.34), P(1.25, 0.24), P(1.60, 0.04), P(2.2, 0.0), P(3.0, 0.10), P(3.55, 0.06)], 120)
        t = np.linspace(0, 1, 120)
        tube("Lv%d" % s, q, np.interp(t, [0, 0.08, 0.3, 0.5, 0.8, 1], [0.13, 0.13, 0.12, 0.10, 0.115, 0.10]), ir, n=16, flat=1.35)
        i = t > 0.80
        tube("Gr%d" % s, q[i], np.interp(t[i], [0.80, 0.83, 0.97, 1], [0.125, 0.145, 0.15, 0.13]), rd, n=16, flat=1.3)
        for k in range(6):                         # 이빨
            x = 0.52 + 0.14 * k
            i0 = int(np.argmin(np.abs((q - H) @ u - x)))
            ball("Tt%d%d" % (s, k), q[i0] - w * 0.10 + A(0, -0.02, 0), 0.070, ir, 10, sq=(0.8, 1.6, 1))
    lathe("Hg", [(0.001, -0.26), (0.20, -0.25), (0.22, -0.16), (0.22, 0.16), (0.20, 0.25), (0.10, 0.28), (0.001, 0.29)], mat("Hg", 0.75, 0.3, 0.6, axis=(1, 0, 0), sep=0.8), n=50, at=H, R=toward(A(0, -1, 0), A(0, 0, 1)))
    # 호두: 쭈글쭈글한 껍데기, 이은 자리의 턱, 벌어진 금
    c = H + A(0.86, 0, 0)

    def f(P):
        r = np.linalg.norm(P * A(0.92, 1, 1.02), axis=-1)
        D = P / (np.linalg.norm(P, axis=-1, keepdims=True) + 1e-9)
        b = 0.44 + 0.030 * np.exp(-(D[:, 2] / 0.09) ** 2) + 0.030 * noise3(D, 3.2, 4)
        return r - b

    def disp(V):
        return 0.040 * np.exp(-(noise3(V * A(1, 1, 1.6), 4.2, 7) / 0.10) ** 2)
    sdf("Wn", f, A(-0.62, -0.62, -0.62), A(0.62, 0.62, 0.62), 0.011, nt, disp=disp, at=c)
    cast = caster(__import__("bpy").data.objects["Wn"])
    for k, pts in enumerate(([(-0.08, 0.40), (0.05, 0.22), (-0.07, 0.05), (0.08, -0.12), (-0.02, -0.34)], [(0.05, 0.22), (0.22, 0.14), (0.30, 0.02)])):
        p = np.array([(x, 0, z) for x, z in pts])
        s = np.linspace(0, len(p) - 1, 40)
        e = cast(c + np.stack([np.interp(s, range(len(p)), p[:, i]) for i in range(3)], -1), (0, 1, -0.0), 0.004)
        tube("Ck%d" % k, e, np.interp(np.linspace(0, 1, len(e)), [0, 0.5, 1], [0.012, 0.032, 0.005]), ink, n=6)
    # 튄 껍데기 조각과 바닥의 다른 호두
    for i, (x, z, r) in enumerate(((0.55, 1.05, 0.09), (1.15, 1.12, 0.10), (0.20, 0.95, 0.06), (1.38, 0.80, 0.06))):
        shard("Sh%d" % i, H + A(x, -0.2, z), r, nt, 5 + i, sq=(1, 0.8, 0.5))

    def draw(B):
        for a in (62, 82, 102, 122):
            u = A(np.cos(np.radians(a)), 0, np.sin(np.radians(a)))
            pen(B, [c + u * 0.86, c + u * 1.10], (9, 1), 8)
    return marks(draw)
