# -*- coding: utf-8 -*-
"""
geo_colosseum.py — 잠긴 투기장 놓는 표(2026-12-23). 틀 = models/build_colosseum.py(ColosseumKit), geo_field.py 가 build(P, L) 을 부른다.

한 바퀴 32칸. 칸 번호 i 의 각도 = 11.25° × i, 0 동쪽 · 8 남쪽 · 16 서쪽 · 24 북쪽. 무너진 곳 = 25~29(북동, 길 RAMP).
드나드는 곳: 무너진 북동 비탈 · 남문(10) · 서문(16) · 북문(22). 문 폭 10.4~10.6, 높이 12.6. 문에서 모래판까지 계단 25단(0.7씩).
틀은 충돌이 없고, 걷는 바닥·벽은 collide() 가 까는 안 보이는 상자(COLLIDE)가 맡는다.

  python tools/geo_colosseum.py     문 셋·비탈·회랑 한 바퀴를 걸어 보는 검사(폭 10, 단차 1.05, 머리 위 12)
"""
import math

CX, CZ = -1300, -2360
STEP = 11.25
T = math.tan(math.radians(STEP / 2))
GATES, VOM, AISLES, BOX = (10, 16, 22), (1, 6, 19), (1, 6, 19), 13

# ---------------------------------------------------------------- 바깥벽: 칸 → (1층, 2층, 다락). None = 무너져 없음. 남서가 가장 높고 북동으로 갈수록 낮아진다
OUTER = {
    29: ("ArchDR", None, None), 30: ("ArchD", "ArchIR", None), 31: ("ArchD2", "ArchI", None), 0: ("ArchD", "ArchI2", None), 1: ("ArchD2", "ArchI", "AtticR"), 2: ("ArchD", "ArchI2", "AtticA"),
    3: ("ArchD", "ArchI", "AtticL"), 4: ("ArchD2", "ArchI", None), 5: ("ArchD", "ArchI2", "AtticR"), 6: ("ArchD", "ArchI", "AtticB"), 7: ("ArchD2", "ArchI", "AtticA"), 8: ("ArchD", "ArchI2", "AtticB"),
    9: ("ArchD2", "ArchI", "AtticA"), 10: ("ArchD", "ArchI", "AtticB"), 11: ("ArchD2", "ArchI2", "AtticA"), 12: ("ArchD", "ArchI", "AtticB"), 13: ("ArchD2", "ArchI", "AtticA"), 14: ("ArchD", "ArchI2", "AtticB"),
    15: ("ArchD2", "ArchI", "AtticA"), 16: ("ArchD", "ArchI", "AtticB"), 17: ("ArchD2", "ArchI2", "AtticA"), 18: ("ArchD", "ArchI", "AtticL"), 19: ("ArchD", "ArchI2", None), 20: ("ArchD2", "ArchI", "AtticR"),
    21: ("ArchD", "ArchI", "AtticL"), 22: ("ArchD2", "ArchI2", None), 23: ("ArchD", "ArchI", None), 24: ("ArchD2", "ArchIL", None), 25: ("ArchDL", None, None),
}
# 기둥벽: 칸 i 와 i+1 사이 → (1층, 2층)
PIERS = {q % 32: ("PierD", "PierI") for q in range(30, 56)}
PIERS.update({28: ("PierDStub", None), 29: ("PierD", "PierIStub"), 24: ("PierD", "PierIStub"), 25: ("PierDStub", None), 26: ("PierDLow", None)})
CORR = {29: "CorrRuin", 30: "CorrN", 31: "CorrW", 0: "CorrN", 1: "CorrVom", 2: "CorrW", 3: "CorrN", 4: "CorrW", 5: "CorrN", 6: "CorrVom", 7: "CorrW", 8: "CorrN", 9: "CorrW", 10: "CorrTall", 11: "CorrW", 12: "CorrN", 13: "CorrW",
        14: "CorrN", 15: "CorrW", 16: "CorrTall", 17: "CorrW", 18: "CorrN", 19: "CorrVom", 20: "CorrW", 21: "CorrN", 22: "CorrTall", 23: "CorrW", 24: "CorrN", 25: "CorrRuin"}
UPPER = {29: "Ruin2M", 30: "Seats2A", 31: "Seats2B", 0: "Seats2A", 1: "Vomitorium", 2: "Seats2B", 3: "Seats2A", 4: "Stair2", 5: "Seats2A", 6: "Vomitorium", 7: "Seats2B", 8: "Stair2", 9: "Seats2A", 11: "Seats2B", 12: "Seats2A", 13: "Seats2A",
         14: "Seats2B", 15: "Seats2A", 17: "Seats2A", 18: "Seats2B", 19: "Vomitorium", 20: "Stair2", 21: "Seats2A", 23: "Seats2B", 24: "Seats2A", 25: "Ruin2P"}
LOWER = {30: "Ruin1M", 31: "Seats1B", 1: "Aisle1", 3: "Seats1A", 4: "Seats1B", 6: "Aisle1", 8: "Seats1A", 10: "Gate", 13: "Pulvinar", 16: "Gate", 19: "Aisle1", 22: "Gate", 24: "Ruin1P"}
PODIUM = {30: "PodiumC", 31: "PodiumP", 0: "PodiumB", 1: "PodiumP", 2: "PodiumP", 3: "PodiumB", 4: "PodiumP", 5: "PodiumP", 6: "PodiumB", 7: "PodiumP", 8: "PodiumB", 18: "PodiumC", 19: "PodiumB", 20: "PodiumP", 24: "PodiumP"}
WALKWAY = [i for i in range(32) if i not in GATES + (26, 27, 28)]
MASTS = [2.5, 6.5, 8.5, 11.5, 13.5, 15.5, 17.5]                                                # 차양 돛대가 남은 칸 경계
STATUES = [31, 3, 6, 9, 12, 15, 18, 21]                                                        # 2층 아치 속 석상 자리
# 문이 아닌 아치 속에 놓은 것: (틀, 칸, 반지름, 둘레 쪽 치우침, 돌림)
NOOKS = [("Barrier", 12, 71, 0, 0), ("Bench", 13, 71, 0, 0), ("Jars", 14, 70.9, 2.6, 20), ("Barrier", 18, 71, 0, 0), ("Jars", 8, 70.9, -2.8, 200), ("Bench", 7, 71, 0, 180), ("Barrier", 5, 71, 0, 0), ("Bench", 3, 71, 0, 0), ("Jars", 2, 70.9, 2.7, 40),
         ("Barrier", 0, 71, 0, 180), ("Bench", 20, 71, 0, 180), ("Jars", 21, 70.9, -2.6, 160), ("Barrier", 24, 71, 0, 0), ("Jars", 17, 71.3, 2.7, 80), ("Bench", 31, 71, 0, 0), ("Jars", 11, 70.9, 2.8, 0)]
DRAPES = [31, 4, 8, 7]                                                                         # 관람석에 흘러내린 차양 천
# 무너진 단의 드러난 밑벽: (x, 윗면, z, 보는 쪽 돌림, 배율)
SUBWALLS = [(17.5, 24.6, -54.0, -90, 1), (26.6, 25.4, -59.4, -90, .98), (10.5, 20.3, -48.6, -90, .56), (45.8, 23.3, -35, 180, 1), (37.8, 18.7, -31.5, 180, 1), (31.8, 14.3, -27.5, 180, .95)]
# 둘레 경계석: (칸, 반지름, 돌림)
CIPPI = [(9.2, 80, 10), (10.8, 80.4, -8), (12.3, 81, 30), (13.6, 80, -14), (15.2, 80.5, 6), (16.8, 80, 20), (18.1, 81, -30), (21.2, 80, 12), (22.8, 79.4, -6), (1, 80, 24), (31.6, 80.6, -18), (4.4, 82, 15)]
ENDS = [(28, "VaultEndM"), (26, "VaultEndP")]

# ---------------------------------------------------------------- 가운데에서 잰 자리(x, z). 무너진 돌 더미: (틀, x, y, z, 돌림, 배율)
CHUNKS = [
    ("ChunkArch", 60, 25.6, -42, 30, 1), ("ChunkSeat", 50.5, 23.4, -38, 140, 1.05), ("ChunkWall", 42.5, 18.8, -31, 64, 1), ("ChunkCol", 52, 23.4, -30, 100, .9), ("ChunkSeat", 35, 14.4, -29, 125, .9), ("ChunkWall", 30, 11, -20.5, 20, .7),
    ("ChunkArch", 24, 25.4, -64, 118, .9), ("ChunkCol", 35, 25.6, -69, 14, .9), ("ChunkSeat", 10.6, 20.4, -52.5, 246, .85), ("ChunkWall", 5, 14.8, -47.4, 200, .75),
    ("ChunkCol", -76.5, 26.1, 26, 66, 1), ("ChunkWall", 33, 26.2, 75, 12, .9), ("ChunkArch", -47, 26, -69, 40, .8), ("ChunkCol", 77, 26.4, 18, 80, .9),
]
ARENA = [("ArenaCol", -23, -15, 200, 1), ("ArenaCol", 26, 9, 40, .9), ("Rack", -21.4, 20.6, 45, 1), ("Rack", 5, 29, 100, 1), ("Rack", -28.8, 9.8, 19, .9), ("Palus", 17, 20, 0, 1), ("Palus", 12, 24.6, 70, 1.05), ("Palus", 22.4, 15.4, 150, .95)]
# 모래: 바닥 넷(승강기 구멍 x 2.6~27.4, z -27.4~-2.6 은 비움) + 바람에 쓸린 자리(x, z, 폭, 깊이, 돌림, 윗면)
SAND = [(-37, 2.6, -37, 37, 8.6), (2.6, 37, -2.6, 37, 8.64), (2.6, 27.4, -45, -27.4, 8.7), (27.4, 37, -27.4, -2.6, 8.66)]
DRIFT = [(-26, 18, 9, 5, 34, 8.95), (-29, -9, 5, 9, 12, 9.0), (-14, 27, 12, 5, -24, 8.9), (12, 28, 13, 4.6, 22, 8.98), (28, 14, 5, 10, -28, 8.92), (-8, -29, 10, 5, 14, 8.96), (-15, -24, 8, 5, 38, 8.84), (-10, 6, 13, 9, 20, 8.72), (4, 13, 11, 7, -16, 8.76), (-19, 2, 8, 11, 8, 8.78), (16, 6, 9, 7, 30, 8.75), (-4, -14, 9, 8, -34, 8.74), (30, -8, 4.5, 9, 6, 8.94)]
# 네모 구멍의 귀를 메우는 땅(회랑 바닥 아래까지 들어간다): (x0, x1, z0, z1, 윗면). 회랑 바닥(26)이 덮는다
EARTH = [(sx * a, sx * b, sz * c, sz * d, y) for sx, sz in ((-1, -1), (-1, 1), (1, 1)) for a, b, c, d, y in
         ((57, 70.5, 57, 70.5, 25.9), (46, 57, 46, 70.5, 25.84), (57, 70.5, 26, 57, 25.88), (26, 46, 57, 70.5, 25.86), (64.5, 70.5, 17, 26, 25.82), (17, 26, 64.5, 70.5, 25.8))]
# 벽 밖 귀퉁이에 솟은 바위판: (x0, x1, z0, z1, 윗면, 색조)
RIM = [
    (-70, -60, -71, -60, 28, 1), (-60, -53, -70, -61, 27, 0), (-70, -62, -60, -52, 26.8, 2), (-71, -60, 59, 70, 28.6, 0), (-61, -52, 62, 70, 26.7, 3), (-70, -63, 50, 59, 27.2, 1),
    (59, 70, 60, 71, 27.6, 2), (50, 59, 62, 70, 26.6, 0), (63, 71, 51, 60, 28.2, 1), (69, 74, 40, 47, 26.7, 3), (-47, -40, 69, 73, 26.5, 2), (40, 47, 69, 74, 26.6, 1),
]
# 무너진 북동쪽: 층층이 주저앉은 자리. 길(폭 14)과 승강기 구멍은 비운다. (x0, x1, z0, z1, 윗면, 색조)
FALL = [
    (56, 70.6, -54, -33, 25.6, 1), (57, 70.4, -33, -17, 25.5, 0), (46, 56, -48, -25, 23.4, 2), (38, 46, -42.4, -21, 18.8, 0), (32, 38, -38, -19, 14.4, 1), (27.8, 32, -35, -17, 11, 2), (49, 56, -53, -48, 22.2, 0), (41, 46, -47, -42.4, 17, 1),
    (31, 41, -70.4, -66, 25.7, 1), (22, 31, -70.4, -59.6, 25.5, 0), (13, 22, -70.4, -54.2, 24.7, 2), (8, 13, -57, -48.8, 20.4, 1), (3, 8, -51, -45.6, 14.8, 0), (.4, 4, -45.6, -42.6, 11.4, 2),
    (60, 70.5, -70.5, -65.5, 24.6, 1), (62.5, 70.6, -70.6, -67.5, 25.7, 0), (67.5, 70.5, -67.5, -54, 25.5, 2),                    # 비탈 들머리 옆 구덩이 메움
]
LIGHTS = [  # 불이 켜진 횃불: (칸, x, y, z)  — 회랑 넷에 하나, 문 셋, 귀빈석
    (31, 59.7, 30.9, 3.4), (4, 59.7, 30.9, 3.4), (7, 59.7, 30.9, 3.4), (11, 59.7, 30.9, 3.4), (13, 59.7, 30.9, 3.4), (17, 59.7, 30.9, 3.4), (20, 59.7, 30.9, 3.4), (23, 59.7, 30.9, 3.4),
    (10, 36.65, 17.95, 5.7), (16, 36.65, 17.95, 5.7), (22, 36.65, 17.95, 5.7), (13, 38.9, 19.8, 8.3), (13, 38.9, 19.8, -8.3), (6, 56.1, 32.9, 5.5), (19, 56.1, 32.9, 5.5), (1, 56.1, 32.9, 5.5),
]


def spot(i, r, z=0.0):
    a = math.radians(STEP * i)
    return CX + r * math.cos(a) - z * math.sin(a), CZ + r * math.sin(a) + z * math.cos(a)


def ring(P, i, x0, x1, y0, y1, z0=None, z1=None):
    """COLLIDE 한 줄: 칸 i 의 안 보이는 상자. z 를 안 주면 칸 너비 전체"""
    h = x1 * T
    for f in (-1, 1):                                                                           # 문길 옆 칸은 문길(반폭 5.2) 안으로 들어가지 않게
        if x1 < 59 and i - f in GATES:
            a, b = side(f, x0, 5.25)
            z0, z1 = a if z0 is None else z0, b if z1 is None else z1
    z0, z1 = -h if z0 is None else z0, h if z1 is None else z1
    if z1 - z0 < .3:
        return
    x, z = spot(i, (x0 + x1) / 2, (z0 + z1) / 2)
    P.put("COLLIDE", (x1 - x0, y1 - y0, z1 - z0), (x, (y0 + y1) / 2, z), "stone", "SmoothPlastic", (0, -STEP * i, 0), t=1.0)


def side(i, x, w):
    """세 칸 너비 틀(가운데 0): 옆 칸 i(±1)에서 |z| < w 를 비운 나머지 z 범위"""
    a = math.radians(STEP)
    v = (w - x * math.sin(a)) / math.cos(a)
    return (max(-x * T, v), None) if i > 0 else (None, min(x * T, -v))


def collide(P):
    P.group = "투기장 충돌"
    for q, (d, up) in PIERS.items():                                                            # 바깥 기둥벽
        top = {"PierD": 41, "PierDStub": 33, "PierDLow": 29}[d]
        top = {None: top, "PierI": 51, "PierIStub": 46}[up]
        ring(P, q + .5, 69.2, 73.6, 25, top, -1.65, 1.65)
    for i, (a, b, c) in OUTER.items():
        if a in ("ArchD", "ArchD2"):
            ring(P, i, 69.2, 72.6, 38.65, 43 if b in ("ArchI", "ArchI2") else 41, -5.4, 5.4)
        if b in ("ArchI", "ArchI2"):
            ring(P, i, 69.2, 72.6, 48.9, 57.2 if c in ("AtticA", "AtticB") else 51)
    for i in list(CORR):
        ring(P, i, 58.7, 72.9, 24, 26.06)
        tall, vom = i in GATES, i in VOM
        if not tall and not vom:
            ring(P, i, 56.9, 58.9, 25, 33)
        if vom:
            ring(P, i, 53.4, 58.9, 24, 26.06, -5, 5)
            for s in (-1, 1):
                for x0, x1, y in ((53.5, 55.3, 31.4), (55.3, 57.1, 32.9), (57.1, 58.9, 36.4)):
                    ring(P, i, x0, x1, 25, y, *sorted((5 * s, 5.9 * s)))
            ring(P, i, 57, 58.9, 36, 38, -5, 5)
        if tall:
            for s in (-1, 1):
                ring(P, i, 57, 59, 25, 41, *sorted((5.3 * s, 6.3 * s)))
            ring(P, i, 57, 65.4, 39.4, 41)
            ring(P, i, 57, 58, 41, 42.8)
        if "Ruin" not in CORR[i]:
            ring(P, i, 65.3, 69.2, 39.8, 41.05)
    for i, kind in UPPER.items():
        if kind == "Stair2":
            for q in range(16):
                x = 50.5 + q * .931
                ring(P, i, x, x + 1.2, 25.1 + 15 * (q + 1) / 16, 26 + 15 * (q + 1) / 16)
            continue
        ruin = {"Ruin2M": 1, "Ruin2P": -1}.get(kind)                                            # 남은 쪽
        z = (None, None) if ruin is None else (0, None) if ruin > 0 else (None, 0)
        if kind != "Vomitorium":
            ring(P, i, 53.5, 54.6, 25, 29.3, *z)
        for j in range(4 if kind == "Vomitorium" else 0, 7):
            x, y = 53.5 + 1.7 * j, 29.7 + 1.55 * (j + 1)
            ring(P, i, x, x + 1.8, y - (3 if j < 3 else 1), y, *z)
    for i in WALKWAY:
        ring(P, i, 49.3, 53.6, 24, 26.06)
    for i, kind in LOWER.items():
        three = kind in ("Aisle1", "Gate", "Pulvinar")
        w = {"Aisle1": 5, "Gate": 6.1, "Pulvinar": 9}.get(kind, 0)
        for f in (-1, 0, 1) if three else (0,):
            for j in range(8):
                x, y = 36.2 + 1.65 * j, 12.6 + 1.675 * (j + 1)
                z = (None, None)
                if three and not (kind == "Pulvinar" and j > 3):
                    if f == 0:
                        if (x + 1.65) * T <= w + .3:
                            continue
                        for s in (-1, 1):
                            ring(P, i, x, x + 1.75, y - 2, y, *((w, None) if s > 0 else (None, -w)))
                        continue
                    z = side(f, x, w)
                if kind.startswith("Ruin1"):
                    s = 1 if kind[-1] == "M" else -1                                            # 남은 쪽
                    z = (0, None) if s > 0 else (None, 0)
                    ring(P, i, x, x + 1.75, y - 6.5, y - 3.2, *((None, 0) if s > 0 else (0, None)))
                ring(P, i + f, x, x + 1.75, y - 2, y, *z)
        if kind == "Aisle1":
            for q in range(16):
                x, y = 36.2 + q * .825, 12.6 + (q + 1) * .8375
                ring(P, i, x, x + 1.2, y - 1.2, y, -5, 5)
            for s in (-1, 1):
                for j in range(4):
                    ring(P, i, 36.2 + j * 3.3, 39.5 + j * 3.3, 12 + j * 3.35, 16 + j * 3.35, *sorted((5 * s, 5.5 * s)))
        if kind == "Pulvinar":
            ring(P, i, 34.8, 43, 10, 16.65, -9, 9)
            for x, z, y in ((36.2, -7.6, 26), (36.2, 7.6, 26), (41.8, -7.6, 26), (41.8, 7.6, 22.6)):
                ring(P, i, x - .8, x + .8, 16, y, z - .8, z + .8)
            ring(P, i, 38.6, 42, 16, 17.3, -2.8, 2.8)
            ring(P, i, 39.4, 41.8, 17, 19, -1.6, 1.6)
            ring(P, i, 41, 41.9, 19, 22.4, -1.6, 1.6)
        if kind == "Gate":
            rise = (26 - 8.6) / 25
            for q in range(25):
                ring(P, i, 57.85 - q, 59.2 - q, 24.9 - (q + 1) * rise - .4, 26 - (q + 1) * rise, -5.2, 5.2)
            for s in (-1, 1):
                for q in range(7):
                    x1 = 56.8 - 3 * q
                    y = max(13.2, min(26, 12.6 + (x1 - 36.2) * 1.675 / 1.65)) + 1.6
                    ring(P, i, x1 - 3, x1, y - 8, y, *sorted((5.2 * s, 6.1 * s)))
                ring(P, i, 33, 35.8, 7, 23.8, *sorted((5.2 * s, 7.1 * s)))
            ring(P, i, 33, 35.8, 21.4, 23.8, -5.2, 5.2)
    pods = dict(PODIUM)
    for i in list(PODIUM) + [q + f for q in GATES for f in (-1, 1)] + [12, 13, 14]:
        f = next((i - q for q in GATES if abs(i - q) == 1), 0)
        z = side(f, 33, 6.1) if f and i not in pods else (None, None)
        ring(P, i, 33, 34.5, 6, 13.2, *z)
        ring(P, i, 34.5, 36.4, 10.6, 12.66, *z)


def build(P, L):
    import geo_lib as K
    ab = lambda b: (CX + min(b[0], b[1]), CX + max(b[0], b[1]), CZ + min(b[2], b[3]), CZ + max(b[2], b[3]))
    P.group = "투기장 땅"
    for b in EARTH:
        P.box("투기장 밑땅", *ab(b)[:2], 5, b[4], *ab(b)[2:], "ashD", "Slate")
        L.add(*ab(b), b[4])
    for rows in (RIM, FALL):
        for b in rows:
            P.box("투기장 둘레", *ab(b)[:2], 5, b[4], *ab(b)[2:], K.Z0.TONE[b[5]] if b[4] > 26 else ("stoneD", "stone", "ashL")[b[5]], "Slate")
            L.add(*ab(b), b[4])
    for b in SAND:
        P.box("모래판", *ab(b)[:2], 5, b[4], *ab(b)[2:], "arena", "Sand")
        L.add(*ab(b), b[4])
    for x, z, w, d, yaw, y in DRIFT:
        P.put("쓸린 모래", (w, 1.2, d), (CX + x, y - .6, CZ + z), "arena", "Sand", (0, yaw, 0), hit=False)
    for x0, x1, z0, z1 in ((2.2, 27.8, -28.3, -27.4), (2.2, 27.8, -2.6, -1.7), (1.7, 2.6, -28.3, -1.7), (27.4, 28.3, -28.3, -1.7)):      # 승강기 구멍 돌테
        P.box("승강기 돌테", CX + x0, CX + x1, 6, 8.86 + .04 * (x0 > 2), CZ + z0, CZ + z1, "stoneD", "Slate")
    P.group = "투기장"
    put = lambda name, i, at=0: P.kit("Colo_" + name, CX, at, CZ, (-STEP * i) % 360)
    for i, names in OUTER.items():
        for n in names:
            if n:
                put(n, i)
    for q, names in PIERS.items():
        for n in names:
            if n:
                put(n, q + .5)
    for table in (CORR, UPPER, LOWER, PODIUM):
        for i, n in table.items():
            put(n, i)
    for i in WALKWAY:
        put("Walk", i)
    for q in MASTS:
        put("Mast", q)
    for i in STATUES:
        put("Statue", i)
    for i, n in ENDS:
        put(n, i)
    for i in DRAPES:
        put("Drape", i)
    for i in GATES:
        put("GateMark", i)
    for x, y, z, yaw, s in SUBWALLS:
        P.kit("Colo_SubWall", CX + x, y, CZ + z, yaw, s)
    for i, r, yaw in CIPPI:
        x, z = spot(i, r)
        P.kit("Colo_Cippus", x, L.at(x, z), z, (yaw - STEP * i) % 360)
        ring(P, i, r - .8, r + .8, 25, 30.5, -.9, .9)
    for n, i, r, off, yaw in NOOKS:
        x, z = spot(i, r, off)
        P.kit("Colo_" + n, x, 26.06, z, (yaw - STEP * i) % 360)
        for a, b, h in {"Barrier": ((-5, -2.1, 3.4), (3, 5, 3.4)), "Bench": ((-2.9, 2.9, 1.65),), "Jars": ((-1.6, 1.9, 2),)}[n]:
            a, b = (-b, -a) if yaw == 180 else (a, b)
            ring(P, i, r - .9, r + .9, 26, 26 + h, a + off, b + off)
    for n, x, y, z, yaw, s in CHUNKS:
        P.kit("Colo_" + n, CX + x, y, CZ + z, yaw, s)
    for n, x, z, yaw, s in ARENA:
        P.kit("Colo_" + n, CX + x, 8.62, CZ + z, yaw, s)
        k = {"ArenaCol": (4, 8, 4), "Rack": (1.4, 4.4, 6), "Palus": (1.2, 5, 1.2)}[n]
        P.put("COLLIDE", [v * s for v in k], (CX + x, 8.6 + k[1] * s / 2, CZ + z), "stone", "SmoothPlastic", (0, yaw, 0), t=1.0)
    for n, x, y, z, yaw, s in CHUNKS:
        k = {"ChunkArch": (3, 6, 7), "ChunkSeat": (6, 3, 7), "ChunkCol": (11, 1.8, 2), "ChunkWall": (6, 2.6, 6)}[n]
        P.put("COLLIDE", [v * s for v in k], (CX + x, y + k[1] * s / 2, CZ + z), "stone", "SmoothPlastic", (0, yaw, 0), t=1.0)
    P.group = "투기장 불"
    for i, r, y, z in LIGHTS:
        x, zz = spot(i, r, z)
        P.put("횃불", (.7, .9, .7), (x, y, zz), "lavaH", "Neon", (0, 20, 0), hit=False, light=[255, 132, 58, 30, 1.6], fire=[2, 4])
    collide(P)


def gate_walk(i):
    """바깥 땅 → 회랑 → 계단 → 모래판"""
    return [(*spot(i, r), y) for r, y in ((86, 26), (58.9, 26), (33.9, 8.6), (22, 8.6))]


LOOP = [(*spot(29.6 + q / 2, 64.25), 26) for q in range(0, 56)]                                  # 회랑 한 바퀴(29.6 → 25.1)
RAMP = [(-1236, -2430, 26), (-1290, -2396, 9)]


def demo():
    import geo_build as B
    import geo_field as F
    P = B.Parts()
    B.island(P, [], F.DRESS, [(-1297.4, -1272.6, -2387.4, -2362.6, -40, 20)])
    F.build(P)
    P.box("승강기 모래판", -1297, -1273, 5, 8.8, -2387, -2363, "arena")
    near = [r for r in P.rows if r[8] and abs(r[6][0] - CX) - r[5][0] / 2 < 110 and abs(r[6][2] - CZ) - r[5][2] / 2 < 110]
    bad = []
    for name, pts, head in [("남문", gate_walk(10), 12), ("서문", gate_walk(16), 12), ("북문", gate_walk(22), 12), ("회랑", LOOP, 8), ("비탈", RAMP, 12)]:
        last = None
        for (ax, az, _), (bx, bz, _) in zip(pts, pts[1:]):
            n = max(1, round(math.hypot(bx - ax, bz - az)))
            for q in range(n):
                x, z = ax + (bx - ax) * q / n, az + (bz - az) * q / n
                hits = []
                for r in near:
                    c, s, m = r[6], r[5], r[6][3:]
                    dx, dz = x - c[0], z - c[2]
                    if m[4] > .9999:                                                              # 세로로 선 상자: 발자국까지의 거리
                        u, v = abs(dx * m[0] + dz * m[6]) - s[0] / 2, abs(dx * m[2] + dz * m[8]) - s[2] / 2
                        hits.append((math.hypot(max(u, 0), max(v, 0)), c[1] - s[1] / 2, c[1] + s[1] / 2, r[1]))
                floor = max((h[2] for h in hits if h[0] <= .5 and h[2] < (last or 27) + 3), default=None)
                if floor is None:
                    bad.append("%s (%d,%d) 바닥 없음" % (name, x, z))
                    continue
                if last is not None and abs(floor - last) > (1.45 if name == "비탈" else 1.05):
                    bad.append("%s (%d,%d) 단차 %.2f" % (name, x, z, floor - last))
                last = floor
                bad += ["%s (%d,%d) 막힘 %s %.1f" % (name, x, z, h[3], h[0]) for h in hits if h[2] > floor + 3.6 and (h[0] < 4.75 and h[1] < floor + 5.5 or h[0] <= 0 and h[1] < floor + head)]   # 몸 옆 폭 10 · 바로 머리 위
    for b in bad[:60]:
        print("  !", b)
    print("걷기 문제 %d · 충돌 상자 %d · 틀 놓음 %d" % (len(bad), sum(r[1] == "COLLIDE" for r in P.rows), sum(k[1].startswith("Colo_") for k in P.kits)))
    return bad


if __name__ == "__main__":
    import sys
    sys.exit(1 if demo() else 0)
