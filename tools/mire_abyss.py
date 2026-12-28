# -*- coding: utf-8 -*-
"""mire_abyss.py — 심연 관측실 창밖의 바탕(2026-12-28 다시): 뒤집힌 바다 · 어둠 상자 · 뒤집힌 탑 끝의 고리 신전. mire_deep 이 부른다: build(P, seg).

매달린 대륙 자체는 진짜 대륙을 뒤집은 것 = tools/abyss_flip.py(Surface.심연). 세계관: 윗세계와 상하대칭, 최심부 가운데에 고리 꼴 개방형 신전.
좌표 = 대륙 좌표. TOP = 뒤집힌 바다 높이(진짜 바다 0 이 여기로 온다). 탑 끝(높이 905: 성역을 60 들어 올린 뒤)이 창 눈높이(-2288)에 걸리게 잡은 값이다."""
import continent
import geo_build as B

B.C.update({"aSa": (120, 110, 150), "aSaL": (160, 150, 196), "aSnL": (186, 180, 220), "aGlow": (190, 150, 255)})
TOP, SOUTH = -1480.0, 2150
HOLE = (-1560, 860, 2150, 2800)                                               # 수렁에서 관측실로 가는 굴 자리(대륙 좌표): 뒤집힌 땅과 바다를 비운다
OX, OZ = (-v for v in continent.OFF["늪지대"])                              # 배치표는 옛 늪 좌표
TOWER = (-152, -600, 845 + continent.LIFT["탑의성역"])                                                    # 뒤집힌 탑: 자리와 높이(뾰족지붕 끝 833 바로 밑에 신전)
SP, NE, BANDS = "SmoothPlastic", "Neon", 24                                  # 어둠은 네온(빛을 안 받아 모서리가 안 보인다), 위에서 아래로 잘게 이어지는 색
VOID = [tuple(round(a + (b - a) * (i / (BANDS - 1)) ** 1.3) for a, b in zip((16, 12, 30), (44, 26, 84))) for i in range(BANDS)]
B.C.update({"aVoid%d" % i: c for i, c in enumerate(VOID)})


def slab(P, name, x0, x1, z0, z1, a, b, color, mat=SP, **kw):
    """대륙 좌표 네모, 땅에서 a ~ b 만큼 내려온다. 한 변 2,000 넘으면 나눈다"""
    n, m = -int(-(x1 - x0) // 2000), -int(-(z1 - z0) // 2000)
    w, d = (x1 - x0) / n, (z1 - z0) / m
    for i in range(n):
        for j in range(m):
            P.box(name, x0 + OX + i * w, x0 + OX + (i + 1) * w, TOP - b, TOP - a, z0 + OZ + j * d, z0 + OZ + (j + 1) * d, color, mat, hit=False, flat=True, **kw)


def lump(P, name, x, z, w, d, a, b, color, mat=SP, **kw):
    slab(P, name, x - w / 2, x + w / 2, z - d / 2, z + d / 2, a, b, color, mat, **kw)


def build(P, seg):
    P.zone = "심연"
    x, z, h = TOWER
    P.model("고리 신전", Persistent=True)                                    # 탑 끝을 네모 고리가 감싼다. 가운데의 무언가는 빛
    r, q = 250, 150
    for a, b, o in ((-8, 16, 0), (92, 118, 14), (118, 136, 30)):
        for x0, x1, z0, z1 in ((-r - o, r + o, q, r + o), (-r - o, r + o, -r - o, -q), (-r - o, -q, -q, q), (q, r + o, -q, q)):
            slab(P, "심연의 신전", x + x0, x + x1, z + z0, z + z1, h + a, h + b, "aSa" if a == 92 else "aSaL", "Marble")
    for k in range(6):
        t = -r + 24 + k * (2 * r - 48) / 5
        for n, (dx, dz) in enumerate(((t, r - 24), (t, -r + 24), (-r + 24, t), (r - 24, t))):
            if n < 2 or 0 < k < 5:                                           # 모서리 기둥은 한 번만
                lump(P, "신전 기둥", x + dx, z + dz, 26, 26, h + 14, h + 94, "aSnL", "Marble")
    for w, a, b in ((14, 4, 32), (40, 30, 104), (22, 102, 134)):
        lump(P, "감싸인 것", x, z, w, w, h + a, h + b, "aGlow", "Neon")
    lump(P, "심연으로 떨어지는 빛", x, z, 16, 16, h + 134, 2400, "aGlow", "Neon", t=.62)
    # 바깥 어둠: 하늘과 바다 밑이 비치지 않게 막은 큰 상자. 위는 뒤집힌 바다, 아래로 갈수록 보랏빛
    P.model("어둠", Persistent=True)
    X0, X1, Z0, Z1, low = -7400, 7800, -8000, 8000, 2420
    cx, cz = 4000, 5000                                                      # 대륙 네모 안의 바다는 구운 땅(abyss_bake.py)에 들어 있다: 파인 지형 자리가 뚫려야 해서
    for x0, x1, z0, z1 in ((X0, X1, Z0, -cz), (X0, X1, cz, Z1), (X0, -cx, -cz, cz), (cx, X1, -cz, cz)):
        slab(P, "뒤집힌 바다", x0, x1, z0, z1, -16, 0, "aVoid0", NE)
    slab(P, "어둠 천장", X0, X1, Z0, HOLE[2], -262, -250, "aVoid0", NE)      # 파인 지형 바닥보다 높은 뚜껑: 위에서 새는 빛을 막는다
    slab(P, "어둠", X0, X1, Z0, Z1, low, low + 20, "aVoid%d" % (BANDS - 1), NE)
    for i in range(BANDS):
        a, b, c = low * i / BANDS, low * (i + 1) / BANDS, "aVoid%d" % i
        for z in (Z0 - 20, Z1):
            slab(P, "어둠", X0, X1, z, z + 20, a, b, c, NE)
        for q in (X0, X1 - 20):
            slab(P, "어둠", q, q + 20, Z0, Z1, a, b, c, NE)
