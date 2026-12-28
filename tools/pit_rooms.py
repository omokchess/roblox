# -*- coding: utf-8 -*-
"""pit_rooms.py — 절화의 문·집을 앉힌다(2026-12-29): 겉모습 V_Pit_*(models/pit_kit.py)는 막지 않고, 부딪힘은 여기 손 상자, 집 안은 region_rooms.ROOMS 의 "절화 …". plain_pit.py 가 부른다.
좌표 = 틀 (x 오른쪽, z 뒤), 앞 = -z. 치수 = pit_town.SIZE"""
import pit_town as T
import region_rooms as RR

# 밖에 놓인 큰 물건의 부딪힘 (x0, x1, y0, y1, z0, z1): 술독·부엌 / 누마루 기둥·화덕·절구 / 좌판 / 가마·모루 / 깃대·게시판 / 거마창
OUT = {
    "Inn": [(-17, -10.2, 0, 8, -20.8, -14), (-21.6, -16.8, 0, 6, -22.4, -14), (19.4, 27.6, 0, 9, -3, 9), (28, 32, 0, 16, 5, 9)],
    "Herb": [(7.6, 9.4, 0, 14, -24.2, -22.4), (16.6, 18.4, 0, 14, -24.2, -22.4), (7.6, 9.4, 0, 14, -15.4, -13.6), (16.6, 18.4, 0, 14, -15.4, -13.6), (7.6, 18.4, 5, 5.6, -24.4, -13.6), (-15.4, -7.4, 0, 8, -22, -14), (-21.8, -17.4, 0, 5, -18, -14)],
    "Store": [(-21.6, -4.6, 0, 6, -16.8, -12), (4.6, 21.6, 0, 6, -16.8, -12)],
    "Smith": [(-32.4, -17.6, 0, 12, -7.4, 7.4), (-29.2, -20.8, 12, 37, -4.2, 4.2), (11.6, 21, 0, 6, -23, -15.6), (4.6, 16.4, 0, 8, -13.6, -12)],
    "Bank": [],
    "Spine": [(-24, -9.6, 0, 4.4, -22.4, -18.4), (9.6, 24, 0, 4.4, -22.4, -18.4), (-7.2, -5.6, 0, 16, -18.8, -17.2), (5.6, 7.2, 0, 16, -18.8, -17.2)],
    "Guild": [(-17.2, -13.6, 0, 27, -20.8, -17.2), (13.6, 17.2, 0, 27, -20.8, -17.2), (-16.6, -6.6, 0, 9, -20, -18.8)],
    "Palace": [],
}
# 기단: (넓힌 폭, 계단 폭, 디딤 수, 디딤 깊이) = pit_kit.base 의 인자
BASE = {"Inn": (3.2, 10, 3), "Herb": (3, 10, 3), "Store": (2.2, 9, 2), "Smith": (2, 9, 1), "Bank": (3.4, 10, 4), "Spine": (3.4, 11, 4), "Guild": (3.4, 12, 4)}
ROOM = {"Inn": "주막", "Herb": "약방", "Store": "잡화 저자", "Smith": "대장간", "Bank": "전장", "Spine": "척수관", "Guild": "플레인 지부", "Palace": "궁 정전"}


def hit(P, *b):
    P.box("막이", *b, "st3", "SmoothPlastic", t=1.0)


def slope(P, w, z0, z1, y1, y0=0.0):
    """계단 위에 까는 안 보이는 비탈: 앞(z0, y0) → 뒤(z1, y1). 걸리지 않게"""
    import math
    L, a = math.hypot(z1 - z0, y1 - y0), math.degrees(math.atan2(y1 - y0, z1 - z0))
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    P.put("막이", (w, 1, L), (0, (y0 + y1) / 2 - .5 * c, (z0 + z1) / 2 + .5 * s), "st3", "SmoothPlastic", (-a, 0, 0), t=1.0)


def gate(P, n, x, y, z, yaw, k):
    P.push(x, y, z, yaw)
    P.kit("V_Pit_" + n, 0, 0, 0, 0, k)
    P.kits[-1] += [False, P.group]
    m = lambda *b: hit(P, *(v * k for v in b))                                              # noqa: E731
    if n == "Gate":
        for q in (-1, 1):
            a, b = sorted((q * 5.8, q * 13.8))
            m(a, b, 0, 13, -4.2, 4.2)
        m(-5.8, 5.8, 11.4, 20, -4, 4)
    else:
        for c in (-23.76, -7.92, 7.92, 23.76):
            m(c - 2.7, c + 2.7, 0, 16, -5.2, 5.2)
        m(-27, 27, 12.6, 16, -5.2, 5.2)
        for c in (-15.8, 0, 15.8):                                                          # 홍예 밑에 등 하나씩
            P.put("등빛", (.3, .3, .3), (c, 10, 0), "amber", "SmoothPlastic", t=1.0, hit=False, light=[255, 206, 144, 22, .6])
    P.pop()


def house(P, name, key, x, y, z, yaw):
    s = T.SIZE[key]
    W, D, F, H = s["W"], s["D"], s["F"], s["H"]
    dw, dh = T.DOOR
    P.push(x, y, z, yaw)
    P.kit("V_Pit_" + key, 0, 0, 0)
    P.kits[-1] += [False, P.group]
    if key == "Palace":                                                                     # 월대 두 단 · 전 바닥
        for o, a, b, n in ((13, -1, 2.7, 4), (8.4, 2.7, 5.4, 4)):
            hit(P, -W - o, W + o, a, b, -D - o, D + o)
            slope(P, 16, -D - o - n * 1.3 - .3, -D - o + .3, b, a if a > 0 else 0)
            for u, v in ((-W - o, -9), (9, W + o)):
                hit(P, u, v, b, b + 4, -D - o, -D - o + 1.4)
            for q in (-1, 1):
                u, v = sorted((q * (W + o), q * (W + o - 1.4)))
                hit(P, u, v, b, b + 4, -D - o, D + o)
            hit(P, -W - o, W + o, b, b + 4, D + o - 1.4, D + o)
        hit(P, -W - 3.4, W + 3.4, 5.4, F, -D - 3.4, D + 3.4)
        slope(P, 14, -D - 7.6, -D - 3.1, F, 5.4)
    else:
        o, st, n = BASE[key]
        hit(P, -W - o, W + o, -1, F, -D - o, D + o)
        slope(P, st, -D - o - n * 1.15 - .4, -D - o + .3, F)
    top = F + H
    for a, b, c, d, lo in ((-W - .6, W + .6, D - .6, D + .6, F), (-W - .6, -W + .6, -D, D, F), (W - .6, W + .6, -D, D, F), (-W - .6, -dw / 2, -D - .6, -D + .6, F), (dw / 2, W + .6, -D - .6, -D + .6, F), (-dw / 2, dw / 2, -D - .6, -D + .6, F + dh)):
        hit(P, a, b, lo, top + 1, c, d)
    hit(P, -W, W, top, top + 1, -D, D)
    for b in OUT[key]:
        hit(P, *b)
    P.kit("V_Lattice_S", 0, F, -D)
    P.kits[-1] += [False, P.group]
    R, o = P.frames[-1]
    w3 = lambda *v: [round(float(q), 3) for q in R @ v + o]                                 # noqa: E731
    P.doors.append([name, *w3(0, F, -D), yaw, dw, dh, 1.6, [*w3(0, F + H / 2 - .5, 0), 2 * W + 1, H + 3, 2 * D + 1, yaw]])
    P.pop()
    P.push(x, y + F - 1.1, z, yaw)
    RR.room(P, "절화 " + ROOM[key])
    P.pop()
