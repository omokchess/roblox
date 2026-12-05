# -*- coding: utf-8 -*-
"""
build_steam_under.py — 경매장(지하 카지노) 2판. 2026-11-29 아트(4차 수정 A10: "카지노도 고퀄리티로", "가까이에서 봤을 때 정성이 느껴지냐").
옛 판(둥근 정자 + 나선 계단 44 단 폭 6.6 · 로비 · 도박장 · 경매장): models/build_steam_under_old_20261129.py

플레이어 = R6(키 5 · 폭 4 · 눈 4.5). 모든 길 ≥ 10(충돌 상자 사이 0~3 또는 ≥ 9.5), 계단 폭 ≥ 8 · 한 단 0.8875 · 넓은 계단참.
  Casino_Gate   땅 위 네모 정자(계단 입구 16×16 을 그대로 덮음): 돌 받침 · 벽돌 벽(진짜 창 여섯) · 이빨 돌림띠 · 처마 · 청동 돔 · 유리 등탑 ·
                활짝 연 쇠창살 문 · 간판 · 문등 · 받침 귀 등기둥 · 안 샹들리에
  Casino_Under  땅 밑(Casino_Gate 피벗에 소품으로 붙는다):
     큰 계단(제국식): 가운데 계단(폭 9.6, 9 단) → 첫 계단참(29.6×19.4, 긴 의자·큰 그림) → 양옆 계단(폭 9, 3 단) → 둘째 계단참(18.4×10.4, 벽시계)
                      → 바깥 계단(폭 8.4, 20 단)이 도박장 앞 두 귀로 내려온다. 짙은 원목 디딤 + 놋쇠 코 + 붉은 깔개 + 놋쇠 계단 막대, 돌 난간벽 + 놋쇠 손잡이
     도박장(50×38, 천장 14): 환전 창구(놋쇠 창살·창구 셋·금고) · 섬 둘(기둥 · 룰렛(돌림판·공·베팅 판) · 반달 카드 탁자(펠트 테두리·칩 더미·카드 슈·딜러 자리) · 기둥) ·
                            슬롯 줄(증기 레버·숫자 드럼·동전 받이) · 바(맥주 꼭지·잔·병 선반·통) · 무대(막·발등·조명·피아노·북·오르간·콘트라베이스) ·
                            행운의 바퀴 단 · 바닥 깔개 무늬 · 벽 그림 · 벽등 · 환기 관 · 샹들리에 · 천장 선풍기
     경매장(27×24, 천장 13): 경매 단상(경매대·망치·진열 받침·이젤·번호판·막) · 번호판 놓인 객석 세 줄 · 진열장 둘
좌표: 블렌더 (x, y, z), 앞 = -y(광장), z 0 = 땅. 로블록스 로컬 = (-x, z, y). 검사: models/casino_check.py · 사진: models/casino_render.py
"""
import math
import os
import sys

from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hanok_lib as L  # noqa: E402
import build_steam as S  # noqa: E402
from build_steam_obs import sphere, sweep, sector  # noqa: E402
from build_steam_inside import C, PROP, DIG, DOORWAY, NPC, job, box2, bottle  # noqa: E402

R = math.radians
PI = math.pi
ZU = -28.0                     # 땅 밑 바닥 윗면
ZB = ZU - 1.5                  # 바닥 판 밑
GATE_CLOSED = True             # 2026-12-05 쇠창살 문 닫음(드나들기는 Studio 상호작용)
Z_LAND = 0.4                   # 정자 바닥(받침 윗면)
NR = 32                        # 계단 전체 단 수(가운데 9 · 양옆 3 · 바깥 20)
RISE = (Z_LAND - ZU) / NR      # 0.8875
TR = 1.2                       # 디딤 깊이
TH = math.atan2(RISE, TR)
GI, GO, PL = 7.6, 8.6, 11.6    # 정자 벽 안면 · 겉면 · 받침 끝
ZGB, ZGT, ZDOOR = -1.4, 11.0, 9.0   # 정자 벽 밑(땅 밑 벽 위에 얹힘) · 벽 위 · 문 윗변
WA = 4.8                       # 가운데 계단 반폭
XB0, XB1, XC0, XC1, XW = 5.8, 14.8, 15.8, 24.2, 25.2
YS = -7.6                      # 계단 방 남벽 안면
YA0 = -4.4                     # 가운데 계단 첫 디딤
YL1 = YA0 + 8 * TR             # 5.2 첫 계단참 시작
YC0 = YL1 - 2 * TR             # 2.8 바깥 계단 시작(둘째 계단참 북쪽 끝)
YN = 24.6                      # 계단 방 북벽(도박장 남벽) 남면
ZL1 = Z_LAND - 9 * RISE
ZL2 = Z_LAND - 12 * RISE
ZCEIL, ZTOP = -1.0, -0.7       # 계단 방 천장 밑면 · 벽 위(천장 판 -1.0..-0.4 속)
MX0, MX1, MY0, MY1 = -25.0, 25.0, 25.6, 63.6   # 도박장 안면
ZM = ZU + 14.0                 # 도박장 천장 밑면
AX0, AX1, AY0, AY1 = 26.0, 53.0, 31.0, 55.0    # 경매장 안면
ZA = ZU + 13.0                 # 경매장 천장 밑면
FACE = {"+x": PI / 2, "-x": -PI / 2, "+y": PI, "-y": 0.0}    # 벽에 붙이는 것: 제 좌표 -y 가 방 쪽
GATE_WINS = [(GO, -2.6, 3.2, 2.2, 4.2, "+x"), (GO, 3.0, 3.2, 2.2, 4.2, "+x"), (-GO, -2.6, 3.2, 2.2, 4.2, "-x"),
             (-GO, 3.0, 3.2, 2.2, 4.2, "-x"), (-3.6, GO, 3.2, 2.2, 4.2, "+y"), (3.6, GO, 3.2, 2.2, 4.2, "+y")]
LIQ = ("Core", "SignTeal", "SignPurple", "Copper", "PaintGreen", "SignGold", "SignBlue", "Glow")


def CB(x0, x1, y0, y1, z0, z1):
    C((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0)


def bx(g, mat, x0, x1, y0, y1, z0, z1):
    g[mat].box((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0)


def at(g, x, y, z, rz, fn):
    L.transformed(g, Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z"), fn)


def on_wall(g, x, y, z, face, fn):
    at(g, x, y, z, FACE[face], fn)


def z_fc(y):
    """바깥 계단 코(디딤 앞 모서리)를 잇는 선의 높이"""
    return ZL2 - (y - YC0) / TR * RISE


# ================================================================== 작은 것들(제 좌표: 벽 = y 0, 방 = -y)
def sconce(q):
    """벽등: 놋쇠 받침판 + 팔 + 잔 + 유리 굴뚝 속 불꽃 + 쇠 갓"""
    q["BrassB"].box(0, -0.06, 0, 0.55, 0.12, 1.1)
    q["BrassB"].box(0, -0.06, 0, 0.75, 0.1, 0.18)
    q["BrassB"].box(0, -0.4, -0.25, 0.12, 0.6, 0.12)
    q["BrassB"].cyl(0, -0.72, -0.31, 0.12, 0.24, 0.24, seg=8)
    q["Glass"].cyl(0, -0.72, -0.07, 0.17, 0.17, 0.62, seg=10)
    q["Glow"].box(0, -0.72, 0.14, 0.12, 0.12, 0.3)
    q["Iron"].cyl(0, -0.72, 0.55, 0.22, 0.08, 0.16, seg=10)
    q["LampPt"].box(0, -1.1, 0.2, 0.3, 0.3, 0.3)


SCENES = ("mount", "ship", "portrait", "town")


def painting(q, w, h, scene):
    """액자 그림: 놋쇠 틀(두 겹) + 바탕 + 블록 그림(눈 산 · 비행선 · 초상 · 마을)"""
    q["Canvas"].box(0, -0.05, 0, w, 0.1, h)
    for u, ww in ((0, w + 0.5), ):
        q["BrassB"].box(u, -0.14, h / 2 + 0.12, ww, 0.28, 0.24)
        q["BrassB"].box(u, -0.14, -h / 2 - 0.12, ww, 0.28, 0.24)
    for s in (-1, 1):
        q["BrassB"].box(s * (w / 2 + 0.12), -0.14, 0, 0.24, 0.28, h)
    q["DarkLog"].box(0, -0.11, h / 2 - 0.05, w, 0.04, 0.1)
    d = -0.12
    if scene == "mount":
        q["SignBlue"].box(0, d, h * 0.2, w, 0.02, h * 0.6)
        for u, ww, hh in ((-w * 0.25, w * 0.45, h * 0.55), (w * 0.2, w * 0.5, h * 0.7)):
            q["DarkStone"].obox(u, d - 0.02, -h * 0.1, ww * 0.7, 0.02, ww * 0.7, ry=PI / 4)
            q["Marble"].obox(u, d - 0.04, -h * 0.1 + ww * 0.32, ww * 0.25, 0.02, ww * 0.25, ry=PI / 4)
        q["Marble"].box(0, d - 0.06, -h * 0.4, w, 0.02, h * 0.2)
    elif scene == "ship":
        q["SignBlue"].box(0, d, 0, w, 0.02, h)
        q["Canvas"].hcyl(0, d - 0.12, h * 0.12, h * 0.2, w * 0.55, axis="x", seg=10)
        q["Copper"].box(0, d - 0.08, -h * 0.15, w * 0.25, 0.04, h * 0.12)
        q["Marble"].box(-w * 0.3, d - 0.02, -h * 0.35, w * 0.3, 0.02, h * 0.1)
    elif scene == "portrait":
        q["DarkLog"].box(0, d, 0, w, 0.02, h)
        q["Leather"].box(0, d - 0.02, -h * 0.28, w * 0.6, 0.02, h * 0.44)
        q["Paint"].box(0, d - 0.04, h * 0.12, w * 0.3, 0.02, h * 0.34)
        q["Iron"].box(0, d - 0.06, h * 0.3, w * 0.34, 0.02, h * 0.1)
        q["SignGold"].box(0, d - 0.04, -h * 0.2, w * 0.08, 0.02, h * 0.2)
    else:
        q["SignBlue"].box(0, d, h * 0.25, w, 0.02, h * 0.5)
        q["Marble"].box(0, d, -h * 0.25, w, 0.02, h * 0.5)
        for k, u in enumerate((-0.32, -0.1, 0.12, 0.32)):
            hh = h * (0.32, 0.5, 0.38, 0.44)[k]
            q[("Brick", "BrickDark", "Brick", "Copper")[k]].box(u * w, d - 0.03, -h * 0.5 + hh / 2, w * 0.18, 0.02, hh)
            q["SnowCap"].box(u * w, d - 0.05, -h * 0.5 + hh, w * 0.2, 0.02, h * 0.06)


def duct(g, x0, y0, x1, y1, z, wall_dx, wall_dy):
    """환기 관: 구리 관 + 놋쇠 테 + 벽 받침쇠 + 쇠 격자(방 쪽)"""
    S.tube(g, "Copper", (x0, y0, z), (x1, y1, z), 0.55, seg=12)
    n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 5.0))
    for k in range(n + 1):
        t = k / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        S.collar(g, "Rail", (x, y, z), (x1 - x0, y1 - y0, 0), 0.63, 0.25, seg=12)
        g["Iron"].box(x + wall_dx * 0.55, y + wall_dy * 0.55, z, 0.3 + abs(wall_dx) * 0.5, 0.3 + abs(wall_dy) * 0.5, 0.3)
        if k % 2 == 1:
            g["Iron"].box(x - wall_dx * 0.5, y - wall_dy * 0.5, z - 0.1, 0.9 if wall_dx else 1.0, 1.0 if wall_dx else 0.9, 0.7)
            for j in (-0.25, 0.0, 0.25):
                g["DarkStone"].box(x - wall_dx * 0.96, y - wall_dy * 0.96, z - 0.1 + j, 0.05 if wall_dx else 0.8, 0.8 if wall_dx else 0.05, 0.08)


def chandelier(g, x, y, ztop, zl, r, n=8):
    """샹들리에: 천장 꽃판 + 사슬 + 놋쇠 몸 + 팔 n 개(잔·초·불꽃) + 윗고리(유리 방울) + 밑 구슬"""
    g["Brass"].cyl(x, y, ztop - 0.25, 0.7, 0.9, 0.25, seg=16)
    g["Iron"].cyl(x, y, zl + 1.6, 0.07, 0.07, ztop - 0.25 - zl - 1.6, seg=6)
    g["Brass"].cyl(x, y, zl - 0.5, 0.18, 0.25, 2.1, seg=10)
    g["BrassB"].cyl(x, y, zl - 0.2, 0.25, 0.65, 0.35, seg=14)
    for k in range(n):
        a = 2 * PI * (k + 0.5) / n
        cx, cy = x + (r - 0.1) * math.cos(a), y + (r - 0.1) * math.sin(a)
        g["BrassB"].obox(x + (r / 2) * math.cos(a), y + (r / 2) * math.sin(a), zl + 0.05, r, 0.1, 0.1, rz=a)
        g["Copper"].cyl(cx, cy, zl + 0.1, 0.1, 0.2, 0.15, seg=6)
        g["Paint"].cyl(cx, cy, zl + 0.25, 0.08, 0.08, 0.45, seg=6)
        g["Glow"].box(cx, cy, zl + 0.8, 0.1, 0.1, 0.2)
    rr = r * 0.55
    S.ring(g, "Brass", x, y, zl + 1.1, rr - 0.12, rr, 0.12, n=14)
    for k in range(4):
        a = PI / 2 * k
        g["BrassB"].obox(x + rr / 2 * math.cos(a), y + rr / 2 * math.sin(a), zl + 1.16, rr, 0.08, 0.08, rz=a)
    for k in range(12):
        a = 2 * PI * k / 12
        g["Glass"].box(x + (rr - 0.06) * math.cos(a), y + (rr - 0.06) * math.sin(a), zl + 0.92, 0.08, 0.08, 0.36)
    sphere(g, "Glass", (x, y, zl - 0.68), 0.2, sub=1)
    g["LampPt"].box(x, y, zl + 0.5, 0.3, 0.3, 0.3)


# 옛 판 샹들리에(기물군 본부 build_steam_figuren 이 가져다 쓴다 — 그대로 둔다)
def hang_chandelier(g, x, y, ztop, zl, r):
    """놋쇠 고리 둘 + 촛불 + 유리 방울 + 사슬 + 등"""
    g["Iron"].cyl(x, y, zl + 0.6, 0.06, 0.06, ztop - zl - 0.6, seg=6)
    for rr, dz in ((r, 0.0), (r * 0.6, 0.9)):
        S.ring(g, "Brass", x, y, zl + dz, rr - 0.25, rr, 0.3, n=24)
        n = max(6, int(rr * 4))
        for k in range(n):
            a = 2 * math.pi * k / n
            g["Glow"].box(x + (rr - 0.12) * math.cos(a), y + (rr - 0.12) * math.sin(a), zl + dz + 0.5, 0.18, 0.18, 0.4)
    sphere(g, "Glass", (x, y, zl - 0.6), 0.5, sub=1)
    g["LampPt"].box(x, y, zl - 0.2, 0.3, 0.3, 0.3)


def pendant(g, x, y, ztop, zl, shade="PaintGreen"):
    """매단 갓등(탁자·바 위): 쇠 막대 + 갓 + 불"""
    g["Rail"].cyl(x, y, ztop - 0.15, 0.3, 0.3, 0.15, seg=8)
    g["Rail"].cyl(x, y, zl + 0.6, 0.05, 0.05, ztop - 0.15 - zl - 0.6, seg=6)
    g[shade].cyl(x, y, zl, 0.85, 0.22, 0.6, seg=12)
    g["Rail"].cyl(x, y, zl - 0.05, 0.88, 0.88, 0.05, seg=12)
    g["Glow"].cyl(x, y, zl - 0.2, 0.18, 0.18, 0.2, seg=8)
    g["LampPt"].box(x, y, zl - 0.6, 0.3, 0.3, 0.3)


def fan(g, x, y, ztop):
    """천장 선풍기(환기): 막대 + 모터 통 + 날개 넷 + 놋쇠 날개 쇠"""
    g["Brass"].cyl(x, y, ztop - 0.25, 0.35, 0.45, 0.25, seg=12)
    g["Iron"].cyl(x, y, ztop - 1.6, 0.08, 0.08, 1.35, seg=6)
    g["Brass"].cyl(x, y, ztop - 2.2, 0.5, 0.45, 0.6, seg=14)
    g["Iron"].cyl(x, y, ztop - 2.32, 0.3, 0.5, 0.12, seg=14)
    for k in range(4):
        a = PI / 2 * k + 0.3
        g["BrassB"].obox(x + 0.75 * math.cos(a), y + 0.75 * math.sin(a), ztop - 1.95, 0.7, 0.12, 0.08, rz=a)
        g["DarkLog"].obox(x + 2.0 * math.cos(a), y + 2.0 * math.sin(a), ztop - 1.95, 2.2, 0.6, 0.07, rz=a, rx=0.15)


def stool(g, x, y, z0, seat=2.4):
    """바·탁자 걸상: 쇠 받침 + 놋쇠 기둥 + 발 고리 + 가죽 방석"""
    g["Rail"].cyl(x, y, z0, 0.45, 0.38, 0.12, seg=8)
    g["Copper"].cyl(x, y, z0 + 0.12, 0.08, 0.08, seat - 0.3, seg=6)
    g["Copper"].cyl(x, y, z0 + seat * 0.4, 0.36, 0.36, 0.05, seg=8)
    g["Copper"].cyl(x, y, seat + z0 - 0.18, 0.3, 0.42, 0.06, seg=8)
    g["Leather"].cyl(x, y, seat + z0 - 0.12, 0.5, 0.5, 0.26, seg=12)


def chips(g, x, y, z0, n, mat, r=0.13):
    g[mat].cyl(x, y, z0, r, r, 0.05 * n, seg=8)
    g["Paint"].cyl(x, y, z0 + 0.05 * n, r * 0.6, r * 0.6, 0.01, seg=8)


# ================================================================== 땅 위 정자
def casino_gate(g):
    # 받침(네모 고리 — 계단 입구는 비움) + 끝 돌림
    for x0, x1, y0, y1 in ((-PL, PL, -PL, -GO), (-PL, PL, GO, PL), (-PL, -GO, -GO, GO), (GO, PL, -GO, GO)):
        box2(g, "Stone", x0, x1, y0, y1, 0.0, Z_LAND)
    for x0, x1, y0, y1 in ((-PL - 0.12, PL + 0.12, -PL - 0.12, -PL), (-PL - 0.12, PL + 0.12, PL, PL + 0.12),
                           (-PL - 0.12, -PL, -PL, PL), (PL, PL + 0.12, -PL, PL)):
        bx(g, "StoneTrim", x0, x1, y0, y1, 0.0, Z_LAND + 0.06)
    # 벽(남벽에 문 x ±4.8) — 밑은 땅 밑 계단 방 벽·천장 위(-1.4)
    for x0, x1, y0, y1, z0, z1 in ((-GO, -WA, -GO, -GI, ZGB, ZGT), (WA, GO, -GO, -GI, ZGB, ZGT), (-WA, WA, -GO, -GI, ZDOOR, ZGT),
                                   (-GO, GO, GI, GO, ZGB, ZGT), (-GO, -GI, -GI, GI, ZGB, ZGT), (GI, GO, -GI, GI, ZGB, ZGT)):
        box2(g, "Brick", x0, x1, y0, y1, z0, z1)
    box2(g, "Stone", -WA, WA, -GO, -GI, ZGB, Z_LAND)        # 문턱
    # 창 여섯(진짜 구멍 · 십자 창살 · 돌 창턱 위 눈) + 돌 인방 · 쐐기돌
    for cx, cy, z0, w, h, f in GATE_WINS:
        S.window(g, cx, cy, z0, w, h, face=f, cross=True)
        s = 1 if f[0] == "+" else -1
        if f[1] == "x":
            g["StoneTrim"].box(cx + s * 0.15, cy, z0 + h + 0.75, 0.3, w + 1.2, 0.5)
            g["TrimB"].box(cx + s * 0.25, cy, z0 + h + 0.8, 0.5, 0.6, 0.8)
        else:
            g["StoneTrim"].box(cx, cy + s * 0.15, z0 + h + 0.75, w + 1.2, 0.3, 0.5)
            g["TrimB"].box(cx, cy + s * 0.25, z0 + h + 0.8, 0.6, 0.5, 0.8)
    # 귀 기둥(그을린 벽돌) + 돌 밑동 · 머리, 밑 돌림띠
    for sx in (-1, 1):
        for sy in (-1, 1):
            g["BrickDark"].box(sx * GO, sy * GO, (Z_LAND + 10.6) / 2, 1.6, 1.6, 10.6 - Z_LAND)
            g["StoneTrim"].box(sx * GO, sy * GO, Z_LAND + 0.5, 1.9, 1.9, 1.0)
            g["StoneTrim"].box(sx * GO, sy * GO, 10.4, 1.9, 1.9, 0.4)
    for x0, x1, y0, y1 in ((-GO, -5.6, -GO - 0.2, -GO), (5.6, GO, -GO - 0.2, -GO), (-GO, GO, GO, GO + 0.2),
                           (-GO - 0.2, -GO, -GO, GO), (GO, GO + 0.2, -GO, GO)):
        bx(g, "StoneTrim", x0, x1, y0, y1, Z_LAND, Z_LAND + 0.8)
    # 이빨 돌림띠 + 처마 돌(지붕판 겸 안 천장) + 쇠 지붕 + 눈
    for k in range(19):
        u = -8.1 + k * 0.9
        for sx, sy, ax in ((0, -1, "x"), (0, 1, "x"), (-1, 0, "y"), (1, 0, "y")):
            if sy == -1 and abs(u) < 3.6:
                continue                                         # 간판 자리
            if ax == "x":
                g["TrimB"].box(u, sy * (GO + 0.15), 10.8, 0.45, 0.3, 0.4)
            else:
                g["TrimB"].box(sx * (GO + 0.15), u, 10.8, 0.3, 0.45, 0.4)
    bx(g, "StoneTrim", -9.2, 9.2, -9.2, 9.2, ZGT, ZGT + 0.8)
    bx(g, "RoofMetal", -9.0, 9.0, -9.0, 9.0, ZGT + 0.8, ZGT + 1.1)
    bx(g, "SnowCap", -8.85, 8.85, -8.85, 8.85, ZGT + 1.1, ZGT + 1.35)
    # 북 · 청동 돔(층층) · 놋쇠 갈비 · 유리 등탑 · 톱니 꼭지
    zc = ZGT + 1.1
    g["Brick"].cyl(0, 0, zc, 6.4, 6.4, 2.1, seg=32)
    g["StoneTrim"].cyl(0, 0, zc + 2.1, 6.8, 6.8, 0.4, seg=32)
    for k in range(12):
        a = 2 * PI * (k + 0.5) / 12
        g["BrickDark"].box(6.45 * math.cos(a), 6.45 * math.sin(a), zc + 1.05, 0.5, 0.5, 2.1)
    zc += 2.5
    for r0, r1, h in ((7.0, 6.2, 1.2), (6.2, 5.2, 1.2), (5.2, 3.8, 1.1), (3.8, 1.9, 0.9)):
        g["Verdigris"].cyl(0, 0, zc, r0, r1, h, seg=32)
        zc += h
    for k in range(8):
        a = R(22.5 + 45 * k)
        pts = [((7.05 - d) * math.cos(a), (7.05 - d) * math.sin(a), ZGT + 3.6 + z) for d, z in
               ((0.0, 0.0), (0.82, 1.2), (1.85, 2.4), (3.25, 3.5), (5.12, 4.4))]
        sweep(g, "Brass", pts, 0.16, seg=6)
    g["WinGlass"].cyl(0, 0, zc, 1.6, 1.6, 1.8, seg=16)
    for k in range(8):
        a = 2 * PI * k / 8
        g["Iron"].box(1.65 * math.cos(a), 1.65 * math.sin(a), zc + 0.9, 0.18, 0.18, 1.8)
    g["Iron"].cyl(0, 0, zc + 1.8, 2.0, 0.4, 0.8, seg=16)
    g["Glow"].cyl(0, 0, zc, 0.7, 0.7, 1.2, seg=10)
    g["Iron"].cyl(0, 0, zc + 2.6, 0.1, 0.1, 2.0, seg=6)
    S.gear(g, "Brass", 0, 0, zc + 4.0, 0.8, 10, 0.12)
    # 문: 돌 문틀(쐐기돌) + 쇠창살 문짝 둘(경첩 쇠) + 간판 + 문등 둘
    # 2026-12-05 사용자 "도박장 입구는 철문으로 닫혀있어야 하는거 아니야?" — 쇠창살 문을 닫는다(가운데에서 만나게 창살 8·가로대 4.6).
    # 드나들기는 Studio 문 막이 + 상호작용(tools/Snow_Doors.luau · src/client/BuildingDoors.luau)
    nbar, rail = (8, 4.6) if GATE_CLOSED else (7, 4.25)
    for s in (-1, 1):
        g["StoneTrim"].box(s * 5.2, -GO - 0.15, (Z_LAND + ZDOOR) / 2, 0.8, 0.3, ZDOOR - Z_LAND)
        hx = s * WA
        beta = R(0.0 if GATE_CLOSED else 110.0)
        ux, uy = -s * math.cos(beta), -math.sin(beta)
        rz = math.atan2(uy, ux)
        for zz in (1.6, 6.6):
            g["Iron"].cyl(hx + ux * 0.05, -GO - 0.35, Z_LAND + zz, 0.12, 0.12, 0.5, seg=6)
            g["Iron"].box(hx + s * 0.35 + ux * 0.05, -GO - 0.2, Z_LAND + zz + 0.25, 0.7, 0.3, 0.2)
        ox, oy = hx + ux * 0.15, -GO - 0.35
        for k in range(nbar):
            d = 0.25 + k * 0.62
            g["Iron"].box(ox + ux * d, oy + uy * d, Z_LAND + 0.1 + 3.9, 0.1, 0.1, 7.7)
            if k % 2 == 0:
                g["Brass"].box(ox + ux * d, oy + uy * d, Z_LAND + 8.0, 0.24, 0.24, 0.24)
        for zz in (0.25, 3.6, 7.7):
            g["Iron"].obox(ox + ux * rail / 2, oy + uy * rail / 2, Z_LAND + zz, rail, 0.12, 0.16, rz=rz)
        g["Brass"].obox(ox + ux * rail / 2, oy + uy * rail / 2, Z_LAND + 5.65, rail, 0.14, 0.3, rz=rz)
        S.gear(g, "Brass", ox + ux * rail / 2, oy + uy * rail / 2, Z_LAND + 5.65, 0.5, 10, 0.18, axis="z")
    g["StoneTrim"].box(0, -GO - 0.15, ZDOOR + 0.35, 2 * 5.6, 0.3, 0.7)
    g["TrimB"].box(0, -GO - 0.25, ZDOOR + 0.35, 0.9, 0.5, 1.1)
    g["Brass"].box(0, -GO - 0.15, 10.3, 6.6, 0.3, 1.2)
    g["SignRed"].box(0, -GO - 0.32, 10.3, 6.0, 0.06, 0.85)
    for s in (-1, 1):
        S.gear(g, "Brass", s * 3.7, -GO - 0.25, 10.3, 0.62, 10, 0.18)
    g["DarkLog"].obox(0.25, -GO - 0.38, 10.3, 0.9, 0.08, 0.22, ry=0.5)          # 간판 망치(경매)
    g["DarkLog"].obox(-0.15, -GO - 0.38, 10.55, 0.3, 0.1, 0.5, ry=0.5)
    for s in (-1, 1):
        def lamp(q):
            q["Iron"].box(0, -0.4, 0, 0.25, 0.8, 0.25)
            q["Iron"].box(0, -0.05, 0, 0.5, 0.1, 0.9)
            q["Iron"].cyl(0, -0.95, -0.95, 0.3, 0.4, 0.25, seg=8)
            q["Glass"].cyl(0, -0.95, -0.7, 0.36, 0.36, 0.9, seg=8)
            q["Glow"].box(0, -0.95, -0.4, 0.25, 0.25, 0.4)
            q["Iron"].cyl(0, -0.95, 0.2, 0.45, 0.1, 0.4, seg=8)
            q["Iron"].box(0, -0.95, 0.06, 0.1, 0.1, 0.3)
            q["LampPt"].box(0, -1.5, -0.4, 0.3, 0.3, 0.3)
        on_wall(g, s * 6.9, -GO, 6.6, "-y", lamp)
    # 받침 앞 귀 등기둥 둘
    for s in (-1, 1):
        x, y = s * (PL - 1.0), -PL + 1.0
        g["StoneTrim"].box(x, y, Z_LAND + 0.5, 1.0, 1.0, 1.0)
        g["Iron"].cyl(x, y, Z_LAND + 1.0, 0.18, 0.14, 4.6, seg=8)
        S.ring(g, "Brass", x, y, Z_LAND + 1.0, 0.18, 0.3, 0.2, n=10)
        g["Iron"].cyl(x, y, Z_LAND + 5.6, 0.3, 0.3, 0.2, seg=8)
        g["Glass"].cyl(x, y, Z_LAND + 5.8, 0.36, 0.36, 0.9, seg=8)
        g["Glow"].box(x, y, Z_LAND + 6.1, 0.28, 0.28, 0.6)
        g["Iron"].cyl(x, y, Z_LAND + 6.7, 0.48, 0.08, 0.5, seg=8)
        g["LampPt"].box(x, y, Z_LAND + 7.6, 0.3, 0.3, 0.3)
        CB(x - 0.5, x + 0.5, y - 0.5, y + 0.5, 0.0, Z_LAND + 7.2)
    # 안: 천장 들보 · 꽃판 · 샹들리에 · 벽등
    for u in (-3.0, 3.0):
        bx(g, "DarkLog", u - 0.35, u + 0.35, -GI, GI, ZGT - 0.45, ZGT)
        bx(g, "DarkLog", -GI, GI, u - 0.35, u + 0.35, ZGT - 0.4, ZGT - 0.05)
    chandelier(g, 0, 0.0, ZGT, 7.6, 2.0)
    for x, y, f in ((-GI, 0.2, "+x"), (GI, 0.2, "-x"), (0.0, GI, "-y"), (-6.2, -GI, "+y"), (6.2, -GI, "+y")):
        on_wall(g, x, y, 6.6, f, sconce)
    PROP("Casino_Under", 0, 0, 0, 0.0)
    DOORWAY(-WA, WA, -GO, -GI, Z_LAND, ZDOOR - Z_LAND)
    DIG(-8.0, 8.0, -8.0, 8.0, ZU - 1.6, 1.0, world=True)


# ================================================================== 큰 계단
def tread(g, x0, x1, y0, y1, top, d):
    """디딤 하나: 돌 몸(바닥까지) + 짙은 원목 디딤판 + 놋쇠 코 + 붉은 깔개(디딤·챌판) + 놋쇠 계단 막대(받침쇠)"""
    xc, w, yc = (x0 + x1) / 2, x1 - x0, (y0 + y1) / 2
    bx(g, "StoneB", x0, x1, y0, y1, ZB, top - 0.25)
    C(xc, yc, (ZB + top) / 2, w, y1 - y0, top - ZB)
    yf, yb = (y1, y0) if d > 0 else (y0, y1)
    g["DarkLog"].box(xc, yc + d * 0.06, top - 0.125, w, TR + 0.12, 0.25)
    g["SignGold"].box(xc, yf + d * 0.06, top - 0.1, w - 0.4, 0.14, 0.16)
    cw = min(6.2, w - 2.6)
    g["Banner"].box(xc, yc + d * 0.03, top + 0.02, cw, TR - 0.06, 0.04)
    g["Banner"].box(xc, yb + d * 0.02, top + (RISE - 0.25) / 2, cw, 0.04, RISE - 0.25)
    S.tube(g, "SignGold", (xc - cw / 2 - 0.25, yb + d * 0.12, top + 0.1), (xc + cw / 2 + 0.25, yb + d * 0.12, top + 0.1), 0.06, seg=6)
    for s in (-1, 1):
        g["Rail"].box(xc + s * (cw / 2 + 0.3), yb + d * 0.08, top + 0.1, 0.16, 0.16, 0.24)


def floor_tiles(g, x0, x1, y0, y1, z, nx, ny, mats=("Marble", "DarkStone")):
    dx, dy = (x1 - x0) / nx, (y1 - y0) / ny
    for i in range(nx):
        for j in range(ny):
            bx(g, mats[(i + j) % 2], x0 + i * dx, x0 + (i + 1) * dx, y0 + j * dy, y0 + (j + 1) * dy, z - 0.25, z)


def rug(g, x0, x1, y0, y1, z, motif=2.6):
    """붉은 벨벳 깔개 + 놋쇠 테 + 금빛 마름모 무늬(가운데 짙은 마름모)"""
    bx(g, "Banner", x0, x1, y0, y1, z, z + 0.04)
    for a0, a1, b0, b1 in ((x0 + 0.3, x1 - 0.3, y0 + 0.3, y0 + 0.55), (x0 + 0.3, x1 - 0.3, y1 - 0.55, y1 - 0.3),
                           (x0 + 0.3, x0 + 0.55, y0 + 0.55, y1 - 0.55), (x1 - 0.55, x1 - 0.3, y0 + 0.55, y1 - 0.55)):
        bx(g, "BrassB", a0, a1, b0, b1, z + 0.04, z + 0.06)
    alongx = (x1 - x0) > (y1 - y0)
    ln = (x1 - x0) if alongx else (y1 - y0)
    n = max(1, int((ln - 1.5) / motif))
    for k in range(n):
        t = (k + 0.5) / n
        x = x0 + (x1 - x0) * t if alongx else (x0 + x1) / 2
        y = (y0 + y1) / 2 if alongx else y0 + (y1 - y0) * t
        g["SignGold"].obox(x, y, z + 0.05, 1.0, 1.0, 0.02, rz=PI / 4)
        g["DarkStone"].obox(x, y, z + 0.07, 0.45, 0.45, 0.02, rz=PI / 4)


def bench(g, x0, x1, y, z0, face):
    """벽 의자(등받이 벽 쪽): 짙은 원목 틀 + 붉은 방석 · 등 + 놋쇠 팔걸이. face = 앉는 사람이 보는 쪽(-1 = -y)"""
    s = face
    bx(g, "DarkLog", x0, x1, *sorted((y, y + s * 1.6)), z0, z0 + 1.4)
    bx(g, "Banner", x0 + 0.3, x1 - 0.3, *sorted((y + s * 0.4, y + s * 1.5)), z0 + 1.4, z0 + 1.65)
    bx(g, "DarkLog", x0, x1, *sorted((y, y + s * 0.4)), z0 + 1.4, z0 + 3.4)
    bx(g, "Banner", x0 + 0.3, x1 - 0.3, *sorted((y + s * 0.4, y + s * 0.55)), z0 + 1.7, z0 + 3.2)
    for xx in (x0, x1 - 0.3):
        bx(g, "Brass", xx, xx + 0.3, *sorted((y + s * 0.4, y + s * 1.6)), z0 + 1.4, z0 + 2.3)
    n = max(1, int((x1 - x0) / 2.4))
    for k in range(n):
        xx = x0 + (x1 - x0) * (k + 0.5) / n
        bx(g, "Wood", xx - 0.8, xx + 0.8, *sorted((y + s * 1.6, y + s * 1.64)), z0 + 0.3, z0 + 1.1)
    CB(x0, x1, *sorted((y, y + s * 1.6)), z0, z0 + 3.4)


def wall_clock(q, r=1.8):
    """벽시계: 놋쇠 테 + 흰 판 + 시간 눈금 + 바늘 + 톱니 장식(제 좌표 -y 가 방)"""
    q["Brass"].hcyl(0, -0.15, 0, r, 0.3, axis="y", seg=24)
    q["Dial"].hcyl(0, -0.33, 0, r - 0.25, 0.06, axis="y", seg=24)
    for k in range(12):
        a = 2 * PI * k / 12
        q["DarkStone"].obox((r - 0.5) * math.cos(a), -0.37, (r - 0.5) * math.sin(a), 0.32 if k % 3 == 0 else 0.18, 0.03, 0.1, ry=-a)
    q["Iron"].obox(0.3, -0.41, 0.35, 0.12, 0.03, 1.0, ry=-0.7)
    q["Iron"].obox(-0.35, -0.41, 0.1, 0.12, 0.03, 0.75, ry=1.3)
    q["Brass"].hcyl(0, -0.4, 0, 0.12, 0.08, axis="y", seg=8)
    S.gear(q, "BrassB", 0, -0.12, r + 0.35, 0.55, 10, 0.2)
    q["Brass"].box(0, -0.12, -r - 0.25, 0.5, 0.2, 0.5)


def stair_hall(g):
    # 껍질: 남벽(정자 밑은 -1.4 까지 — 정자 벽이 얹힘) · 바깥 벽 둘 · 천장(정자 구멍 ±8.4)
    for x0, x1, zt in ((-XW, -GO, ZTOP), (-GO, GO, ZGB), (GO, XW, ZTOP)):
        box2(g, "Brick", x0, x1, YS - 1.0, YS, ZB, zt)
    for s in (-1, 1):
        box2(g, "Brick", *sorted((s * XC1, s * XW)), YS, YN, ZB, ZTOP)
    for x0, x1, y0, y1 in ((-XW, -8.4, YS - 1.0, YN + 0.6), (8.4, XW, YS - 1.0, YN + 0.6), (-8.4, 8.4, 8.4, YN + 0.6), (-8.4, 8.4, YS - 1.0, -8.4)):
        bx(g, "Stone", x0, x1, y0, y1, ZCEIL, ZCEIL + 0.6)
    for x in (-19.0, -12.0, 12.0, 19.0):
        bx(g, "Timber", x - 0.4, x + 0.4, YS, YN, ZCEIL - 0.6, ZCEIL)
    for y in (12.0, 20.0):
        bx(g, "Timber", -XC1, XC1, y - 0.4, y + 0.4, ZCEIL - 0.55, ZCEIL - 0.05)
    # 입구 마루(정자 바닥) — 대리석 바둑판
    bx(g, "StoneB", -WA, WA, YS, YA0, ZB, Z_LAND - 0.25)
    CB(-WA, WA, YS, YA0, ZB, Z_LAND)
    floor_tiles(g, -WA, WA, YS, YA0, Z_LAND, 4, 2)
    # 디딤: 가운데 8 · 양옆 2 · 바깥 19(+ 계단참 단)
    for k in range(1, 9):
        tread(g, -WA, WA, YA0 + (k - 1) * TR, YA0 + k * TR, Z_LAND - k * RISE, 1)
    for s in (-1, 1):
        for k in (1, 2):
            tread(g, *sorted((s * XB0, s * XB1)), YL1 - k * TR, YL1 - (k - 1) * TR, ZL1 - k * RISE, -1)
        for k in range(1, 20):
            tread(g, *sorted((s * XC0, s * XC1)), YC0 + (k - 1) * TR, YC0 + k * TR, ZL2 - k * RISE, 1)
    # 계단참: 돌 몸 + 대리석 바둑판 + 깔개
    bx(g, "StoneB", -XB1, XB1, YL1, YN, ZB, ZL1 - 0.25)
    CB(-XB1, XB1, YL1, YN, ZB, ZL1)
    floor_tiles(g, -XB1, XB1, YL1, YN, ZL1, 8, 5)
    rug(g, -9.0, 9.0, 8.0, 20.6, ZL1)
    for s in (-1, 1):
        x0, x1 = sorted((s * XB0, s * XC1))
        bx(g, "StoneB", x0, x1, YS, YC0, ZB, ZL2 - 0.25)
        CB(x0, x1, YS, YC0, ZB, ZL2)
        floor_tiles(g, x0, x1, YS, YC0, ZL2, 5, 3)
        rug(g, *sorted((s * 8.0, s * 22.0)), -5.4, 0.6, ZL2)
    # 가운데 계단 난간벽(입구 평평 + 비탈) · 놋쇠 손잡이 · 기둥머리 등
    for s in (-1, 1):
        xc = s * (WA + XB0) / 2
        x0, x1 = sorted((s * WA, s * XB0))
        segs = [(YS, YA0, Z_LAND + 2.0)] + [(YA0 + (k - 1) * TR, YA0 + k * TR, Z_LAND - (k - 1) * RISE + 2.0) for k in range(1, 9)]
        for y0, y1, h in segs:
            bx(g, "Brick", x0, x1, y0, y1, ZB, h)
            CB(x0, x1, y0, y1, ZB, h + 0.9)
        bx(g, "StoneTrim", xc - 0.65, xc + 0.65, YS, YA0 + 0.3, Z_LAND + 2.0, Z_LAND + 2.9)
        ln = (YL1 - YA0) / math.cos(TH)
        ym = (YA0 + YL1) / 2
        zl = Z_LAND + 2.0 - (ym - YA0) * RISE / TR
        g["StoneTrim"].obox(xc, ym, zl + 0.45, 1.3, ln, 0.9 * math.cos(TH), rx=-TH)
        zr0, zr1 = Z_LAND + 3.2, Z_LAND + 2.0 - (YL1 - YA0) * RISE / TR + 1.2
        sweep(g, "Brass", [(xc, YS + 0.3, zr0), (xc, YA0, zr0), (xc, YL1 + 0.2, zr1 - 0.15)], 0.13, seg=8)
        for y in (YS + 1.2, YA0 - 0.4, YA0 + 2.2, YA0 + 4.6, YA0 + 7.0):
            zt = Z_LAND + 2.9 if y <= YA0 else Z_LAND + 2.9 - (y - YA0) * RISE / TR
            g["Brass"].box(xc, y, zt + 0.15, 0.16, 0.16, 0.34)
        for y, zf, hh in ((YA0 - 0.6, Z_LAND, 3.4), (YL1 + 0.6, ZL1, 4.2)):       # 기둥머리(위 · 아래 — 아래는 계단참 위): 돌 기둥 + 놋쇠 공 등
            top = zf + hh
            g["StoneTrim"].box(xc, y, zf + hh / 2, 1.0, 1.0, hh)
            if zf == ZL1:
                CB(xc - 0.45, xc + 0.45, y - 0.5, y + 0.5, zf, top)
            g["TrimB"].box(xc, y, top + 0.15, 1.5, 1.5, 0.3)
            g["Brass"].cyl(xc, y, top + 0.3, 0.35, 0.25, 0.3, seg=10)
            sphere(g, "Glass", (xc, y, top + 0.95), 0.4, sub=1)
            g["Glow"].box(xc, y, top + 0.95, 0.3, 0.3, 0.3)
            g["LampPt"].box(xc, y, top + 1.6, 0.3, 0.3, 0.3)
    # 첫 계단참 옆 난간벽(바깥 계단 위) · 손잡이 · 긴 의자 · 큰 그림 · 벽등 · 천장등
    for s in (-1, 1):
        x0, x1 = sorted((s * XB1, s * XC0))
        xc = s * (XB1 + XC0) / 2
        box2(g, "Brick", x0, x1, YC0, YN, ZB, ZL1 + 2.0, coll=False)
        CB(x0, x1, YC0, YN, ZB, ZL1 + 2.9)
        g["StoneTrim"].box(xc, (YC0 + YN) / 2, ZL1 + 2.45, 1.3, YN - YC0, 0.9)
        S.tube(g, "Brass", (xc, YC0 + 0.4, ZL1 + 3.25), (xc, YN - 0.3, ZL1 + 3.25), 0.13, seg=8)
        for y in (YC0 + 1.0, 9.0, 13.5, 18.0, 22.5):
            g["Brass"].box(xc, y, ZL1 + 3.05, 0.16, 0.16, 0.34)
        bench(g, *sorted((s * 5.0, s * XB1)), YN, ZL1, -1)
        on_wall(g, s * 10.0, YN, ZL1 + 4.6, "-y", sconce)
        g["Brass"].cyl(s * 8.0, 14.0, ZCEIL - 0.3, 0.6, 0.6, 0.3, seg=12)
        g["Glow"].cyl(s * 8.0, 14.0, ZCEIL - 0.55, 0.45, 0.45, 0.25, seg=12)
        g["LampPt"].box(s * 8.0, 14.0, ZCEIL - 1.0, 0.3, 0.3, 0.3)
    on_wall(g, 0.0, YN, ZL1 + 3.4, "-y", lambda q: painting(q, 8.0, 3.8, "town"))
    # 둘째 계단참: 남벽 벽시계 + 그림 둘 + 벽등, 바깥 벽 그림 · 벽등(바깥 계단 따라), 바깥 계단 손잡이(양쪽 벽)
    for s in (-1, 1):
        on_wall(g, s * 15.0, YS, ZL2 + 5.2, "+y", wall_clock)
        on_wall(g, s * 9.6, YS, ZL2 + 4.4, "+y", lambda q: painting(q, 3.2, 2.6, "ship"))
        on_wall(g, s * 20.4, YS, ZL2 + 4.4, "+y", lambda q: painting(q, 3.2, 2.6, "portrait"))
        for x in (12.3, 17.7):
            on_wall(g, s * x, YS, ZL2 + 5.6, "+y", sconce)
        fo = "-x" if s > 0 else "+x"
        fi = "+x" if s > 0 else "-x"
        for y, sc in ((8.0, "mount"), (17.0, "ship")):
            on_wall(g, s * XC1, y, z_fc(y) + 5.0, fo, lambda q, sc=sc: painting(q, 3.6, 2.6, sc))
        for y in (4.0, 12.5, 21.5):
            on_wall(g, s * XC1, y, z_fc(y) + 6.2, fo, sconce)
        for y in (8.0, 17.0):
            on_wall(g, s * XC0, y, z_fc(y) + 5.6, fi, sconce)
        on_wall(g, s * XC0, 12.5, z_fc(12.5) + 4.6, fi, lambda q: painting(q, 3.0, 2.2, "mount"))
        for xw, sg in ((s * XC1, -s), (s * XC0, s)):
            xr = xw + sg * 0.35
            ya, yb = YC0 + 0.3, YC0 + 19 * TR - 0.4
            S.tube(g, "Brass", (xr, ya, z_fc(ya) + 2.9), (xr, yb, z_fc(yb) + 2.9), 0.12, seg=8)
            for y in (ya + 0.5, 7.6, 12.4, 17.2, yb - 0.5):
                g["Iron"].box(xw + sg * 0.2, y, z_fc(y) + 2.9, 0.4, 0.14, 0.14)
        duct(g, s * 20.0, YS + 0.5, s * 20.0, YN - 0.5, ZCEIL - 1.25, 0, 0)
        for y in (YS + 2.0, 8.0, 16.0, YN - 2.0):
            g["Iron"].box(s * 20.0, y, ZCEIL - 0.35, 0.2, 0.3, 0.7)
    DIG(-XW - 0.5, XW + 0.5, YS - 1.5, YN + 0.5, ZB - 0.1, ZCEIL + 0.8)


# ================================================================== 도박장 가구
def pillar(g, x, y):
    """검은 쇠기둥: 돌 받침 + 놋쇠 밑동 · 띠 · 머리(넓은 판이 천장에 닿음)"""
    g["StoneTrim"].box(x, y, ZU + 0.2, 2.4, 2.4, 0.4)
    g["BrassB"].cyl(x, y, ZU + 0.4, 1.25, 1.05, 0.8, seg=16)
    g["Iron"].cyl(x, y, ZU + 1.2, 0.95, 0.9, ZM - ZU - 2.6, seg=16)
    for z in (ZU + 4.4, ZU + 8.0):
        g["BrassB"].cyl(x, y, z, 1.0, 1.0, 0.3, seg=16)
    g["BrassB"].cyl(x, y, ZM - 1.4, 0.9, 1.4, 1.0, seg=16)
    g["BrassB"].box(x, y, ZM - 0.2, 2.9, 2.9, 0.4)
    CB(x - 1.2, x + 1.2, y - 1.2, y + 1.2, ZU, ZM)


def roulette(g, xc, yc, ds):
    """룰렛 탁자(긴 쪽 y, 딜러 = ds 쪽): 짙은 원목 몸 · 가죽 테 · 베팅 판(숫자 칸 36 + 0 · 빨강/검정 마름모) · 돌림판(나무 그릇 · 놋쇠 판 · 칸 · 가운데 손잡이 · 공) · 칩 · 갈퀴"""
    bx(g, "Brass", xc - 1.75, xc + 1.75, yc - 3.45, yc + 3.45, ZU, ZU + 0.25)
    bx(g, "DarkLog", xc - 1.65, xc + 1.65, yc - 3.35, yc + 3.35, ZU + 0.25, ZU + 2.45)
    for k in range(3):
        for s in (-1, 1):
            bx(g, "Wood", *sorted((xc + s * 1.65, xc + s * 1.71)), yc - 3.0 + k * 2.1, yc - 1.4 + k * 2.1, ZU + 0.6, ZU + 2.1)
    bx(g, "DarkLog", xc - 1.85, xc + 1.85, yc - 3.5, yc + 3.5, ZU + 2.45, ZU + 2.55)
    zt = ZU + 2.55
    bx(g, "Felt", xc - 1.5, xc + 1.5, yc - 3.3, yc + 0.45, zt, zt + 0.05)
    for x0, x1, y0, y1 in ((xc - 1.85, xc - 1.5, yc - 3.5, yc + 3.5), (xc + 1.5, xc + 1.85, yc - 3.5, yc + 3.5),
                           (xc - 1.5, xc + 1.5, yc - 3.5, yc - 3.3)):
        if (x0 + x1) / 2 * ds > xc * ds + 1.0:
            bx(g, "Brass", x0, x1, y0, y1, zt, zt + 0.12)
        else:
            bx(g, "Leather", x0, x1, y0, y1, zt, zt + 0.32)
    # 베팅 판: 숫자 12 줄 × 3 + 0(초록) + 바깥 베팅 둘
    for i in range(12):
        for j in range(3):
            n = i * 3 + j + 1
            red = n in (1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36)
            g["SignRed" if red else "DarkStone"].box(xc - 0.62 + j * 0.62, yc - 3.0 + i * 0.27, zt + 0.06, 0.56, 0.22, 0.02)
    g["PaintGreen"].box(xc, yc + 0.25, zt + 0.06, 1.8, 0.3, 0.02)
    for s, m in ((-1, "SignRed"), (1, "DarkStone")):
        g[m].obox(xc - ds * 1.15, yc - 1.4 + s * 0.8, zt + 0.06, 0.4, 0.4, 0.02, rz=PI / 4)
    for (dx, dy, n, m) in ((-0.62, -2.46, 4, "SignGold"), (0.0, -1.38, 6, "SignBlue"), (0.62, -0.57, 3, "Marble"), (-ds * 1.15, -0.6, 5, "SignRed")):
        chips(g, xc + dx, yc + dy, zt + 0.08, n, m, r=0.11)
    # 돌림판
    wy = yc + 2.0
    g["Wood"].cyl(xc, wy, zt + 0.05, 1.42, 1.48, 0.42, seg=24)
    S.ring(g, "Brass", xc, wy, zt + 0.47, 1.1, 1.42, 0.04, n=24)
    g["Brass"].cyl(xc, wy, zt + 0.47, 1.1, 1.1, 0.02, seg=24)
    for k in range(19):
        a = 2 * PI * k / 19
        m = "PaintGreen" if k == 0 else ("SignRed" if k % 2 else "DarkStone")
        g[m].obox(xc + 0.82 * math.cos(a), wy + 0.82 * math.sin(a), zt + 0.51, 0.34, 0.2, 0.04, rz=a)
        g["Rail"].obox(xc + 0.82 * math.cos(a + PI / 19), wy + 0.82 * math.sin(a + PI / 19), zt + 0.53, 0.34, 0.03, 0.08, rz=a + PI / 19)
    g["Brass"].cyl(xc, wy, zt + 0.49, 0.6, 0.22, 0.3, seg=16)
    g["Brass"].cyl(xc, wy, zt + 0.79, 0.07, 0.07, 0.45, seg=6)
    for a in (0.0, PI / 2):
        g["Brass"].obox(xc, wy, zt + 1.18, 0.9, 0.07, 0.07, rz=a)
        for s in (-1, 1):
            g["BrassB"].box(xc + s * 0.45 * math.cos(a), wy + s * 0.45 * math.sin(a), zt + 1.18, 0.14, 0.14, 0.14)
    sphere(g, "Marble", (xc + 0.82 * math.cos(1.3), wy + 0.82 * math.sin(1.3), zt + 0.64), 0.09, sub=1)
    # 딜러 칩 받침 · 갈퀴 · 표지(돌리개)
    bx(g, "Brass", *sorted((xc + ds * 1.0, xc + ds * 1.45)), yc - 2.6, yc - 0.4, zt + 0.05, zt + 0.15)
    for k in range(7):
        chips(g, xc + ds * 1.22, yc - 2.4 + k * 0.3, zt + 0.15, 6 + k % 3, ("SignGold", "SignBlue", "Marble", "SignRed")[k % 4], r=0.12)
    g["Wood"].obox(xc + ds * 0.7, yc - 1.9, zt + 0.08, 0.06, 2.6, 0.05, rz=0.2)
    g["Brass"].obox(xc + ds * 0.45, yc - 0.65, zt + 0.08, 0.6, 0.08, 0.05, rz=0.2)
    g["Glass"].cyl(xc - 0.62, yc - 0.84, zt + 0.07, 0.12, 0.08, 0.25, seg=8)
    CB(xc - 1.9, xc + 1.9, yc - 3.5, yc + 3.5, ZU, ZU + 3.2)
    for dy in (-2.6, -1.0, 0.6):
        stool(g, xc - ds * 2.9, yc + dy, ZU)
    NPC(xc + ds * 2.6, yc - 1.2, ZU, -90.0 * ds)
    pendant(g, xc, yc - 0.6, ZM, ZU + 8.0)


def card_table(g, xe, yc, ds):
    """반달 카드 탁자: 곧은 변 x = xe(딜러 쪽 ds), 둥근 쪽 -ds. 펠트 + 가죽 테 + 놋쇠 딜러 모서리 · 칩 받침(칩 더미) · 카드 슈 · 버림 통 · 자리 다섯(베팅 동그라미·카드·칩) · 걸상"""
    a0, a1 = (90.0, 270.0) if ds > 0 else (-90.0, 90.0)
    c = (xe, yc)
    bx(g, "Brass", *sorted((xe, xe - ds * 2.2)), yc - 1.8, yc + 1.8, ZU, ZU + 0.2)
    bx(g, "DarkLog", *sorted((xe - ds * 0.3, xe - ds * 1.6)), yc - 1.2, yc + 1.2, ZU + 0.2, ZU + 2.3)
    for s in (-1, 1):
        g["Wood"].box(xe - ds * 0.95, yc + s * 1.22, ZU + 1.25, 0.9, 0.05, 1.5)
    sector(g, "DarkLog", 0.05, 3.4, a0, a1, ZU + 2.3, ZU + 2.5, n=14, c=c)
    sector(g, "Felt", 0.05, 3.0, a0, a1, ZU + 2.5, ZU + 2.56, n=14, c=c)
    sector(g, "Leather", 3.0, 3.4, a0, a1, ZU + 2.5, ZU + 2.8, n=14, c=c)
    zt = ZU + 2.56
    bx(g, "Brass", *sorted((xe, xe - ds * 0.25)), yc - 3.0, yc + 3.0, ZU + 2.5, ZU + 2.62)
    # 딜러 칩 받침(칸 여섯, 칩 더미) · 카드 슈 · 버림 통 · 딜러 카드
    bx(g, "Brass", *sorted((xe - ds * 0.35, xe - ds * 0.95)), yc - 1.3, yc + 1.3, zt, zt + 0.08)
    for k in range(6):
        for j in range(2):
            chips(g, xe - ds * (0.5 + j * 0.3), yc - 1.05 + k * 0.42, zt + 0.08, 5 + (k + j) % 4, ("SignRed", "SignBlue", "SignGold", "Marble", "PaintGreen", "DarkStone")[k], r=0.12)
    g["DarkLog"].box(xe - ds * 0.7, yc + 2.0, zt + 0.22, 0.7, 0.9, 0.44)
    g["Brass"].obox(xe - ds * 0.7, yc + 1.53, zt + 0.25, 0.6, 0.06, 0.4, rx=0.5)
    g["Marble"].obox(xe - ds * 0.7, yc + 1.45, zt + 0.06, 0.4, 0.3, 0.02, rz=0.1)
    g["DarkLog"].box(xe - ds * 0.7, yc - 2.0, zt + 0.18, 0.6, 0.6, 0.36)
    g["Marble"].box(xe - ds * 0.7, yc - 2.0, zt + 0.37, 0.42, 0.42, 0.02)
    for k in range(2):
        g["Marble"].obox(xe - ds * 1.3, yc - 0.25 + k * 0.5, zt + 0.01 + k * 0.01, 0.4, 0.58, 0.02, rz=0.15 * k)
    # 자리 다섯
    for k in range(5):
        a = R(180.0 if ds > 0 else 0.0) + R(-56 + 28 * k)
        px, py = xe + 2.2 * math.cos(a), yc + 2.2 * math.sin(a)
        S.ring(g, "Paint", px, py, zt, 0.28, 0.34, 0.012, n=10)
        for j in range(2):
            g["Marble"].obox(px + 0.45 * math.cos(a) * -1, py + 0.45 * math.sin(a) * -1 + j * 0.12, zt + 0.01 + j * 0.01, 0.4, 0.58, 0.02, rz=a + 0.2 * j)
        if k % 2 == 0:
            chips(g, px, py, zt, 3 + k, ("SignGold", "SignBlue", "SignRed")[k // 2], r=0.12)
        stool(g, xe + 4.0 * math.cos(a), yc + 4.0 * math.sin(a), ZU)
    g["DarkStone"].obox(xe - ds * 0.35, yc + 2.95, zt + 0.25, 0.05, 0.6, 0.45, ry=0.0)
    g["Brass"].box(xe - ds * 0.35, yc + 2.95, zt + 0.02, 0.2, 0.3, 0.04)
    CB(*sorted((xe, xe - ds * 3.4)), yc - 3.4, yc + 3.4, ZU, ZU + 2.9)
    NPC(xe + ds * 0.9, yc, ZU, -90.0 * ds)
    pendant(g, xe - ds * 1.4, yc, ZM, ZU + 8.0)


def slot_machine(q):
    """증기 슬롯머신(제 좌표 앞 = -y, 등 = +y 벽): 놋쇠 받침 · 짙은 원목 함 · 숫자 드럼 셋 · 유리 · 증기 레버(빨간 손잡이) · 압력계 · 동전 넣는 곳 · 동전 받이 · 톱니 머리 · 등"""
    q["Copper"].box(0, 0, 0.15, 2.0, 1.8, 0.3)
    q["DarkLog"].box(0, 0.2, 2.1, 1.8, 1.2, 3.6)
    q["DarkLog"].box(0, -0.6, 1.15, 1.8, 0.4, 1.7)
    q["DarkLog"].box(0, -0.6, 3.6, 1.8, 0.4, 0.6)
    for s in (-1, 1):
        q["DarkLog"].box(s * 0.8, -0.6, 2.45, 0.2, 0.4, 1.0)
        q["Copper"].box(s * 0.92, -0.2, 2.1, 0.06, 1.6, 3.4)
    q["Copper"].box(0, -0.82, 1.4, 1.5, 0.05, 1.0)
    for k in range(3):
        u = -0.45 + k * 0.45
        q["Dial"].hcyl(u, -0.5, 2.45, 0.28, 0.38, axis="x", seg=12)
        q[("SignRed", "SignGold", "Core")[k]].box(u, -0.78, 2.45, 0.22, 0.02, 0.24)
        q["DarkStone"].box(u, -0.76, 2.72, 0.2, 0.02, 0.05)
    q["Glass"].box(0, -0.83, 2.45, 1.4, 0.04, 1.0)
    q["SignRed"].box(0, -0.86, 2.45, 1.45, 0.02, 0.05)
    q["Iron"].box(0.5, -0.82, 1.85, 0.3, 0.04, 0.12)
    # 동전 받이(놋쇠 통) + 동전
    q["Copper"].box(0, -0.98, 0.72, 1.3, 0.36, 0.1)
    q["Copper"].box(0, -1.14, 0.88, 1.3, 0.04, 0.3)
    for s in (-1, 1):
        q["Copper"].box(s * 0.63, -0.98, 0.88, 0.04, 0.36, 0.3)
    for k in range(4):
        q["SignGold"].cyl(-0.3 + k * 0.2, -0.98, 0.77, 0.08, 0.08, 0.03 + 0.02 * k, seg=8)
    # 증기 레버(오른쪽): 굴대 · 쇠 팔 · 빨간 손잡이 + 구리 증기 관 · 압력계
    q["Copper"].hcyl(1.02, 0.0, 2.3, 0.22, 0.24, axis="x", seg=10)
    q["Iron"].obox(1.17, -0.12, 2.85, 0.1, 0.1, 1.2, rx=-0.25)
    sphere(q, "SignRed", (1.17, -0.27, 3.45), 0.18, sub=1)
    q["Copper"].hcyl(1.0, 0.45, 1.2, 0.1, 0.2, axis="x", seg=8)
    q["Copper"].cyl(1.06, 0.45, 1.2, 0.1, 0.1, 1.0, seg=8)
    q["Dial"].hcyl(-0.5, -0.82, 3.6, 0.2, 0.06, axis="y", seg=12)
    q["Iron"].obox(-0.5, -0.86, 3.65, 0.03, 0.02, 0.16, ry=0.6)
    # 머리: 톱니 + 등
    S.gear(q, "BrassB", 0, 0.2, 4.3, 0.55, 10, 0.18)
    q["Copper"].box(0, 0.2, 3.95, 1.0, 0.6, 0.1)
    sphere(q, "Glow", (0, -0.35, 4.08), 0.16, sub=1)


def slot_row(g, x, ys, face):
    rz = FACE[face]
    for y in ys:
        at(g, x, y, ZU, rz, slot_machine)
        dx = 1.0 if face == "+x" else -1.0
        stool(g, x + dx * 2.2, y, ZU, seat=2.0)
        CB(*sorted((x - dx * 1.2, x + dx * 1.1)), y - 1.1, y + 1.1, ZU, ZU + 4.6)


def cashier(g):
    """환전 창구(남벽 가운데): 짙은 원목 계산대 + 대리석 판 + 놋쇠 창살(창구 셋 · 반원 테 · 칩 받침 · 종) + 옆 칸막이 · 뒤 금고 · 칩 선반 · 간판"""
    x0, x1, yf = -7.5, 7.5, 30.4
    bx(g, "DarkLog", x0, x1, yf - 1.0, yf, ZU, ZU + 3.4)
    bx(g, "Brass", x0, x1, yf - 0.05, yf + 0.05, ZU, ZU + 0.3)
    for k in range(5):
        u = x0 + 1.5 + k * 3.0
        bx(g, "Wood", u - 1.1, u + 1.1, yf, yf + 0.06, ZU + 0.6, ZU + 2.9)
        bx(g, "BrassB", u - 1.25, u + 1.25, yf, yf + 0.08, ZU + 3.0, ZU + 3.1)
    bx(g, "Marble", x0 - 0.1, x1 + 0.1, yf - 1.1, yf + 0.25, ZU + 3.4, ZU + 3.6)
    for s in (-1, 1):
        bx(g, "DarkLog", *sorted((s * 6.9, s * 7.5)), MY0, yf - 1.0, ZU, ZU + 3.4)
        bx(g, "Marble", *sorted((s * 6.8, s * 7.6)), MY0, yf - 1.1, ZU + 3.4, ZU + 3.6)
        bx(g, "Brass", *sorted((s * 7.1, s * 7.3)), MY0, yf - 0.6, ZU + 3.6, ZU + 8.2)
    windows = (-4.2, 0.0, 4.2)
    x = x0 + 0.3
    while x < x1 - 0.2:
        if all(abs(x - w) > 0.75 for w in windows):
            g["Brass"].box(x, yf - 0.6, ZU + 5.9, 0.08, 0.08, 4.6)
        x += 0.45
    bx(g, "Brass", x0, x1, yf - 0.75, yf - 0.45, ZU + 8.2, ZU + 8.5)
    bx(g, "Brass", x0, x1, yf - 0.75, yf - 0.45, ZU + 3.6, ZU + 3.75)
    for w in windows:
        g["Brass"].box(w, yf - 0.6, ZU + 6.1, 1.66, 0.12, 0.2)
        g["Brass"].box(w - 0.78, yf - 0.6, ZU + 4.8, 0.1, 0.1, 2.4)
        g["Brass"].box(w + 0.78, yf - 0.6, ZU + 4.8, 0.1, 0.1, 2.4)
        bx(g, "Brass", w - 0.6, w + 0.6, yf - 0.4, yf + 0.15, ZU + 3.6, ZU + 3.68)
        chips(g, w - 0.25, yf - 0.1, ZU + 3.68, 4, "SignGold", r=0.12)
        chips(g, w + 0.25, yf - 0.15, ZU + 3.68, 7, "SignBlue", r=0.12)
        g["DarkStone"].box(w, yf - 0.6, ZU + 6.38, 0.9, 0.04, 0.35)
    g["Brass"].cyl(-6.0, yf - 0.5, ZU + 3.6, 0.22, 0.12, 0.08, seg=10)
    sphere(g, "Brass", (-6.0, yf - 0.5, ZU + 3.75), 0.15, sub=1)
    # 뒤: 금고 · 칩 선반 · 장부 책상
    bx(g, "Iron", -2.0, 2.0, MY0, MY0 + 1.6, ZU, ZU + 4.0)
    g["Brass"].hcyl(0, MY0 + 1.65, ZU + 2.4, 0.6, 0.1, axis="y", seg=16)
    g["Steel"].hcyl(0, MY0 + 1.72, ZU + 2.4, 0.4, 0.06, axis="y", seg=12)
    for s in (-1, 1):
        g["Brass"].box(s * 1.2, MY0 + 1.65, ZU + 2.4, 0.15, 0.1, 2.6)
        bx(g, "Wood", *sorted((s * 3.0, s * 6.6)), MY0, MY0 + 0.9, ZU + 4.4, ZU + 4.55)
        for k in range(6):
            chips(g, s * (3.3 + k * 0.55), MY0 + 0.45, ZU + 4.55, 8 + k % 3, ("SignRed", "SignBlue", "SignGold")[k % 3], r=0.2)
        for zz in (ZU + 4.4, ):
            g["BrassB"].box(s * 4.8, MY0 + 0.2, zz - 0.25, 0.15, 0.4, 0.4)
    bx(g, "DarkLog", 3.2, 6.4, MY0, MY0 + 1.4, ZU, ZU + 2.8)
    g["Canvas"].obox(4.8, MY0 + 0.8, ZU + 2.83, 1.0, 0.7, 0.05, rz=0.1)
    on_wall(g, 0.0, MY0, ZU + 10.4, "+y", lambda q: (q["BrassB"].box(0, -0.15, 0, 7.2, 0.3, 1.6), q["SignGold"].box(0, -0.32, 0, 6.6, 0.04, 1.1),
                                                      S.gear(q, "Brass", -3.0, -0.38, 0, 0.5, 10, 0.12), S.gear(q, "Brass", 3.0, -0.38, 0, 0.5, 10, 0.12)))
    CB(x0, x1, yf - 1.1, yf, ZU, ZU + 8.5)
    for s in (-1, 1):
        CB(*sorted((s * 6.9, s * 7.5)), MY0, yf - 1.0, ZU, ZU + 8.5)
    NPC(0.0, 27.6, ZU, 180.0)
    pendant(g, -3.0, 28.0, ZM, ZU + 9.0, shade="Brass")
    pendant(g, 3.0, 28.0, ZM, ZU + 9.0, shade="Brass")


def bar(g):
    """바(뒤 왼쪽, ㄱ자): 짙은 원목 계산대(판 무늬) · 대리석 판 · 가죽 팔걸이 · 놋쇠 발걸이 · 맥주 꼭지 둘(손잡이 셋) · 잔 · 뒤 장(거울 · 선반 셋 · 병 여러 모양) · 통 둘 · 갓등 · 걸상"""
    bx(g, "DarkLog", -25.0, -9.2, 56.2, 57.2, ZU, ZU + 3.4)
    bx(g, "DarkLog", -10.2, -9.2, 57.2, MY1, ZU, ZU + 3.4)
    bx(g, "Brass", -25.0, -9.0, 56.0, 56.2, ZU, ZU + 0.3)
    bx(g, "Brass", -9.2, -9.0, 56.2, MY1, ZU, ZU + 0.3)
    for k in range(5):
        u = -23.6 + k * 3.0
        bx(g, "Wood", u - 1.1, u + 1.1, 56.14, 56.2, ZU + 0.5, ZU + 2.9)
        bx(g, "BrassB", u + 1.42, u + 1.58, 56.12, 56.2, ZU + 0.3, ZU + 3.3)
    for k in range(2):
        v = 58.6 + k * 3.0
        bx(g, "Wood", -9.2, -9.14, v - 1.1, v + 1.1, ZU + 0.5, ZU + 2.9)
    bx(g, "Marble", -25.0, -8.9, 55.9, 57.2, ZU + 3.4, ZU + 3.6)
    bx(g, "Marble", -10.4, -8.9, 57.2, MY1, ZU + 3.4, ZU + 3.6)
    S.tube(g, "Leather", (-24.8, 56.0, ZU + 3.72), (-9.1, 56.0, ZU + 3.72), 0.13, seg=8)
    S.tube(g, "Leather", (-9.0, 57.3, ZU + 3.72), (-9.0, MY1 - 0.2, ZU + 3.72), 0.13, seg=8)
    S.tube(g, "Brass", (-24.6, 55.55, ZU + 0.65), (-9.4, 55.55, ZU + 0.65), 0.09, seg=8)
    for k in range(6):
        x = -24.0 + k * 2.9
        g["Brass"].box(x, 55.85, ZU + 0.65, 0.12, 0.5, 0.12)
    # 맥주 꼭지 둘
    zt = ZU + 3.6
    for x in (-20.5, -13.5):
        g["Brass"].cyl(x, 56.9, zt, 0.4, 0.4, 0.12, seg=12)
        g["Brass"].box(x, 56.9, zt + 0.62, 0.42, 0.42, 1.0)
        g["BrassB"].hcyl(x, 56.9, zt + 1.2, 0.16, 1.5, axis="x", seg=10)
        g["Iron"].box(x, 56.45, zt + 0.04, 1.6, 0.5, 0.08)
        for k, u in enumerate((-0.5, 0.0, 0.5)):
            g["Brass"].obox(x + u, 56.6, zt + 1.08, 0.1, 0.4, 0.1, rx=0.6)
            g["DarkLog"].box(x + u, 56.9, zt + 1.68, 0.14, 0.14, 0.8)
            g[("Marble", "SignRed", "SignGold")[k]].box(x + u, 56.9, zt + 2.12, 0.2, 0.2, 0.12)
    # 잔(맥주 · 빈 잔) + 엎은 잔 줄
    for k, x in enumerate((-23.5, -22.6, -17.0, -16.2, -11.8, -9.7)):
        y = 56.5 if x < -10 else 58.5 + k * 0.3
        g["Glass"].cyl(x, y, zt, 0.2, 0.22, 0.55, seg=10)
        if k % 3 != 1:
            g["SignGold"].cyl(x, y, zt + 0.03, 0.17, 0.19, 0.42, seg=10)
            g["Marble"].cyl(x, y, zt + 0.45, 0.2, 0.2, 0.12, seg=10)
        g["Glass"].box(x + 0.26, y, zt + 0.3, 0.1, 0.08, 0.3)
    for k in range(6):
        g["Glass"].cyl(-15.8 + k * 0.42, 57.0, zt, 0.17, 0.12, 0.4, seg=8)
    # 뒤 장: 아래 장(문 판) · 대리석 · 거울 · 선반 셋(놋쇠 까치발) · 병
    bx(g, "DarkLog", -21.6, -10.2, 62.4, MY1, ZU, ZU + 3.2)
    for k in range(4):
        u = -20.2 + k * 2.9
        bx(g, "Wood", u - 1.2, u + 1.2, 62.34, 62.4, ZU + 0.4, ZU + 2.8)
        g["Brass"].box(u + 1.0, 62.3, ZU + 1.7, 0.1, 0.1, 0.5)
    bx(g, "Marble", -21.7, -10.2, 62.2, MY1, ZU + 3.2, ZU + 3.4)
    bx(g, "Steel", -21.4, -10.6, MY1 - 0.08, MY1, ZU + 3.4, ZU + 8.8)
    bx(g, "BrassB", -21.6, -10.4, MY1 - 0.15, MY1, ZU + 8.8, ZU + 9.1)
    for zz in (ZU + 4.6, ZU + 6.2, ZU + 7.8):
        bx(g, "Wood", -21.6, -10.4, 62.6, MY1 - 0.08, zz - 0.15, zz)
        for x in (-20.8, -16.0, -11.2):
            g["BrassB"].box(x, MY1 - 0.3, zz - 0.4, 0.12, 0.44, 0.5)
        k, x = 0, -21.2
        while x < -10.8:
            liq = LIQ[(k * 3 + int(zz)) % len(LIQ)]
            shape = (k + int(zz)) % 3
            if shape == 0:
                bottle(g, x, 63.05, zz, liq, r=0.17, h=0.75)
                x += 0.5
            elif shape == 1:
                bottle(g, x, 63.05, zz, liq, r=0.24, h=0.45)
                x += 0.62
            else:
                g["Glass"].box(x, 63.05, zz + 0.3, 0.36, 0.36, 0.6)
                g[liq].box(x, 63.05, zz + 0.22, 0.28, 0.28, 0.42)
                g["Wood"].box(x, 63.05, zz + 0.66, 0.14, 0.14, 0.12)
                x += 0.55
            k += 1
    on_wall(g, -16.0, MY1, ZU + 10.2, "-y", lambda q: (q["BrassB"].box(0, -0.15, 0, 6.2, 0.3, 1.5), q["SignGold"].box(0, -0.32, 0, 5.6, 0.04, 1.0),
                                                      S.gear(q, "Brass", -2.4, -0.38, 0, 0.45, 10, 0.12), S.gear(q, "Brass", 2.4, -0.38, 0, 0.45, 10, 0.12)))
    # 통 둘(받침 위)
    bx(g, "Wood", -25.0, -21.8, 61.4, MY1, ZU, ZU + 0.8)
    for x in (-24.15, -22.55):
        g["Wood"].hcyl(x, 62.5, ZU + 1.6, 0.8, 2.0, axis="y", seg=14)
        for y in (61.75, 62.5, 63.25):
            g["Iron"].hcyl(x, y, ZU + 1.6, 0.83, 0.12, axis="y", seg=14)
        g["Brass"].obox(x, 61.4, ZU + 1.2, 0.12, 0.3, 0.12)
    # 갓등 셋 · 걸상
    for x in (-21.0, -16.0, -11.0):
        pendant(g, x, 56.7, ZM, ZU + 7.2, shade="Brass")
    for x in (-23.5, -21.5, -19.5, -17.5, -15.5):
        stool(g, x, 54.5, ZU)
    for y in (58.4, 60.4, 62.4):
        stool(g, -7.5, y, ZU)
    CB(-25.0, -9.0, 56.0, 57.2, ZU, ZU + 4.0)
    CB(-10.2, -9.0, 57.2, MY1, ZU, ZU + 4.0)
    CB(-21.6, -10.2, 62.2, MY1, ZU, ZU + 3.4)
    CB(-25.0, -21.8, 61.4, MY1, ZU, ZU + 2.4)
    NPC(-16.5, 59.8, ZU, 0.0)


def stage(g):
    """악단 무대(뒤 오른쪽): 짙은 원목 단 · 벨벳 앞치마 · 마루 · 기둥 · 막(주름 · 금빛 끈) · 휘장 · 뒷막 · 발등 · 매단 조명 · 피아노 · 북 · 심벌 · 오르간 · 콘트라베이스 · 보면대 · 옆 디딤"""
    x0, x1, y0, y1, h = 9.0, MX1, 56.0, MY1, 1.4
    zs = ZU + h
    bx(g, "DarkLog", x0, x1, y0, y1, ZU, ZU + 1.2)
    for k in range(int((x1 - x0) / 1.6)):
        bx(g, "WoodFloor" if k % 2 else "Wood", x0 + k * 1.6, min(x1, x0 + (k + 1) * 1.6), y0 + 0.05, y1, ZU + 1.2, zs)
    bx(g, "Banner", x0, x1, y0 - 0.08, y0, ZU + 0.1, ZU + 1.15)
    bx(g, "BrassB", x0, x1, y0 - 0.12, y0 + 0.05, ZU + 1.15, zs)
    for k in range(8):
        g["Brass"].box(x0 + 1.0 + k * 2.0, y0 - 0.1, ZU + 0.6, 0.1, 0.06, 0.9)
    CB(x0, x1, y0, y1, ZU, zs)
    bx(g, "DarkLog", 7.6, x0, 57.0, 60.0, ZU, ZU + 0.7)
    bx(g, "Brass", 7.5, 7.7, 57.0, 60.0, ZU + 0.6, ZU + 0.72)
    CB(7.6, x0, 57.0, 60.0, ZU, ZU + 0.7)
    # 기둥 둘 + 휘장 + 막
    for x in (9.6, 24.4):
        g["DarkLog"].box(x, 56.6, (zs + ZU + 11.6) / 2, 1.0, 1.0, ZU + 11.6 - zs)
        g["Brass"].box(x, 56.6, zs + 0.2, 1.3, 1.3, 0.4)
        g["Brass"].box(x, 56.6, ZU + 11.4, 1.3, 1.3, 0.4)
    bx(g, "Banner", 10.1, 23.9, 56.3, 56.9, ZU + 10.2, ZU + 11.6)
    bx(g, "SignGold", 10.1, 23.9, 56.25, 56.95, ZU + 10.0, ZU + 10.2)
    bx(g, "BrassB", 10.1, 23.9, 56.4, 56.8, ZU + 11.6, ZU + 11.8)
    for side, xs in ((-1, 10.35), (1, 23.65)):
        for k in range(5):
            x = xs - side * k * 0.5
            dep = 0.5 if k % 2 == 0 else 0.3
            g["Banner"].box(x, 57.2, (zs + ZU + 10.2) / 2, 0.52, dep, ZU + 10.2 - zs)
        g["SignGold"].box(xs - side * 1.0, 57.2, ZU + 4.6, 2.7, 0.75, 0.25)
        sphere(g, "SignGold", (xs - side * 2.4, 57.2, ZU + 4.4), 0.18, sub=1)
    bx(g, "Banner", 9.2, 24.8, y1 - 0.3, y1, zs, ZU + 11.6)
    for k in range(10):
        bx(g, "Banner", 9.6 + k * 1.5, 10.2 + k * 1.5, y1 - 0.45, y1 - 0.3, zs, ZU + 11.6)
    # 발등 일곱
    for k in range(7):
        x = 10.6 + k * 2.2
        g["Brass"].box(x, y0 + 0.3, zs + 0.15, 0.7, 0.4, 0.3)
        g["Glow"].box(x, y0 + 0.08, zs + 0.12, 0.5, 0.06, 0.16)
    # 매단 조명 둘(무대 앞 천장)
    for x in (12.5, 21.5):
        g["Brass"].cyl(x, 54.0, ZM - 0.15, 0.3, 0.3, 0.15, seg=10)
        g["Iron"].cyl(x, 54.0, ZU + 11.0, 0.06, 0.06, ZM - 0.15 - ZU - 11.0, seg=6)
        g["Iron"].box(x, 54.0, ZU + 10.8, 1.2, 0.12, 0.4)
        g["Iron"].obox(x, 54.3, ZU + 10.4, 0.8, 1.4, 0.8, rx=-0.6)
        g["Glow"].obox(x, 54.3 + 0.72 * 0.825, ZU + 10.4 - 0.72 * 0.565, 0.6, 0.06, 0.6, rx=-0.6)
    g["LampPt"].box(17.0, 59.0, ZU + 7.0, 0.3, 0.3, 0.3)
    # 피아노
    bx(g, "DarkLog", 11.4, 14.6, 61.8, 63.0, zs, zs + 3.1)
    bx(g, "DarkLog", 11.6, 14.4, 61.0, 61.8, zs + 1.7, zs + 2.0)
    bx(g, "Marble", 11.7, 14.3, 61.05, 61.6, zs + 2.0, zs + 2.06)
    for k in range(9):
        if k in (2, 6):
            continue
        g["DarkStone"].box(11.9 + k * 0.3, 61.4, zs + 2.1, 0.14, 0.4, 0.08)
    for x in (11.7, 14.3):
        g["DarkLog"].box(x, 61.3, zs + 0.85, 0.2, 0.2, 1.7)
    g["Brass"].box(13.0, 61.79, zs + 2.6, 1.6, 0.04, 0.5)
    for x in (11.9, 14.1):
        g["Brass"].cyl(x, 62.4, zs + 3.1, 0.15, 0.15, 0.25, seg=8)
        g["Paint"].cyl(x, 62.4, zs + 3.35, 0.07, 0.07, 0.35, seg=6)
    bx(g, "DarkLog", 12.2, 13.8, 59.7, 60.3, zs + 1.2, zs + 1.5)
    bx(g, "Banner", 12.3, 13.7, 59.75, 60.25, zs + 1.5, zs + 1.6)
    for x in (12.3, 13.7):
        for y in (59.8, 60.2):
            g["DarkLog"].box(x, y, zs + 0.6, 0.12, 0.12, 1.2)
    # 북 · 작은북 · 심벌 · 북 걸상
    g["SignRed"].hcyl(17.6, 61.0, zs + 0.95, 0.9, 0.7, axis="y", seg=16)
    g["Canvas"].hcyl(17.6, 61.0, zs + 0.95, 0.84, 0.76, axis="y", seg=16)
    for y in (60.62, 61.38):
        g["Brass"].hcyl(17.6, y, zs + 0.95, 0.95, 0.08, axis="y", seg=16)
    g["Iron"].box(17.6, 61.0, zs + 0.025, 1.2, 0.5, 0.05)
    g["Iron"].cyl(19.2, 60.6, zs, 0.04, 0.04, 2.1, seg=5)
    for k in range(3):
        a = 2 * PI * k / 3
        g["Iron"].obox(19.2 + 0.25 * math.cos(a), 60.6 + 0.25 * math.sin(a), zs + 0.15, 0.6, 0.05, 0.05, rz=a, ry=0.4)
    g["SignRed"].cyl(19.2, 60.6, zs + 2.1, 0.5, 0.5, 0.35, seg=14)
    g["Canvas"].cyl(19.2, 60.6, zs + 2.45, 0.46, 0.46, 0.02, seg=14)
    g["Iron"].cyl(16.0, 61.9, zs, 0.04, 0.04, 3.0, seg=5)
    g["Brass"].cyl(16.0, 61.9, zs + 3.0, 0.7, 0.05, 0.08, seg=16)
    g["Iron"].box(16.0, 61.9, zs + 0.05, 0.7, 0.7, 0.1)
    g["Leather"].cyl(17.6, 59.4, zs + 1.4, 0.45, 0.45, 0.2, seg=10)
    g["Iron"].cyl(17.6, 59.4, zs, 0.08, 0.08, 1.4, seg=6)
    g["Iron"].box(17.6, 59.4, zs + 0.05, 0.8, 0.8, 0.1)
    # 증기 오르간: 콘솔(건반) · 관 상자 · 놋쇠 관 열하나 · 구리 증기 관 · 압력계
    bx(g, "DarkLog", 19.4, 23.8, 61.6, 62.9, zs, zs + 2.4)
    bx(g, "Marble", 19.8, 23.4, 61.3, 61.6, zs + 2.0, zs + 2.08)
    bx(g, "DarkLog", 19.6, 23.6, 61.3, 61.6, zs + 1.8, zs + 2.0)
    bx(g, "DarkLog", 19.2, 24.0, 62.3, 63.2, zs + 2.4, zs + 3.2)
    for k in range(11):
        hh = 2.5 + 3.5 * math.sin(PI * k / 10)
        g["Copper"].cyl(19.6 + k * 0.4, 62.75, zs + 3.2, 0.17, 0.17, hh, seg=8)
        g["BrassB"].box(19.6 + k * 0.4, 62.55, zs + 3.6, 0.2, 0.08, 0.1)
    g["Copper"].cyl(24.3, 62.4, zs, 0.25, 0.25, 4.6, seg=10)
    g["Copper"].hcyl(24.15, 62.4, zs + 4.4, 0.2, 0.4, axis="x", seg=8)
    g["Dial"].hcyl(24.3, 62.1, zs + 3.0, 0.3, 0.1, axis="y", seg=12)
    # 콘트라베이스(받침에 기댐) · 보면대 둘
    g["Iron"].box(15.0, 62.9, zs + 0.3, 1.0, 0.6, 0.6)
    g["Wood"].obox(15.0, 62.75, zs + 1.35, 1.1, 0.4, 1.5, ry=0.08)
    g["Wood"].obox(15.04, 62.75, zs + 2.45, 0.8, 0.36, 0.8, ry=0.08)
    g["DarkLog"].obox(15.1, 62.75, zs + 3.7, 0.16, 0.16, 1.8, ry=0.08)
    g["DarkLog"].box(15.17, 62.75, zs + 4.7, 0.25, 0.25, 0.3)
    for x, y in ((13.2, 58.8), (20.4, 59.4)):
        g["Iron"].cyl(x, y, zs, 0.05, 0.05, 2.9, seg=5)
        g["Iron"].box(x, y, zs + 0.05, 0.9, 0.9, 0.1)
        g["Iron"].obox(x, y - 0.05, zs + 3.05, 1.1, 0.06, 0.8, rx=-0.35)
        g["Canvas"].obox(x, y - 0.12, zs + 3.1, 0.9, 0.03, 0.6, rx=-0.35)


def fortune_wheel(g):
    """행운의 바퀴 단(뒤 가운데): 단 + 깔개 + 놋쇠 테 · 줄 기둥 넷(벨벳 줄) · 큰 바퀴(색 칸 16 · 숫자판 · 놋쇠 못 · 축 · 가죽 바늘) · 벽 받침쇠"""
    x0, x1, y0 = -9.0, 9.0, 60.6
    bx(g, "DarkLog", x0, x1, y0, MY1, ZU, ZU + 1.0)
    bx(g, "Banner", x0 + 0.4, x1 - 0.4, y0 + 0.3, MY1, ZU + 1.0, ZU + 1.04)
    bx(g, "BrassB", x0, x1, y0 - 0.1, y0 + 0.05, ZU + 0.8, ZU + 1.0)
    CB(-9.0, 9.0, y0, MY1, ZU, ZU + 1.0)
    posts = (-6.0, -2.0, 2.0, 6.0)
    for x in posts:
        g["Brass"].cyl(x, y0 + 0.6, ZU + 1.0, 0.3, 0.3, 0.1, seg=10)
        g["Brass"].cyl(x, y0 + 0.6, ZU + 1.1, 0.07, 0.07, 1.6, seg=6)
        sphere(g, "Brass", (x, y0 + 0.6, ZU + 2.75), 0.13, sub=1)
    for a, b in zip(posts[:-1], posts[1:]):
        if a == -2.0:
            continue
        sweep(g, "Banner", [(a + 0.08, y0 + 0.6, ZU + 2.5), ((a + b) / 2, y0 + 0.6, ZU + 2.1), (b - 0.08, y0 + 0.6, ZU + 2.5)], 0.07, seg=6)
    wy, wz, r = MY1 - 0.7, ZU + 7.4, 4.0
    g["Iron"].box(0, MY1 - 0.3, wz, 1.0, 0.6, 1.0)
    g["Brass"].hcyl(0, wy, wz, r, 0.3, axis="y", seg=32)
    for k in range(16):
        a = 2 * PI * (k + 0.5) / 16
        g["SignRed" if k % 2 else "SignGold"].obox(2.1 * math.cos(a), wy - 0.17, wz + 2.1 * math.sin(a), 3.0, 0.04, 1.15, ry=-a)
        g["Dial"].obox(3.25 * math.cos(a), wy - 0.21, wz + 3.25 * math.sin(a), 0.4, 0.04, 0.4, ry=-a)
        b = 2 * PI * k / 16
        g["Rail"].hcyl(3.8 * math.cos(b), wy - 0.3, wz + 3.8 * math.sin(b), 0.08, 0.3, axis="y", seg=6)
    g["Iron"].hcyl(0, wy - 0.25, wz, 0.65, 0.2, axis="y", seg=14)
    g["Brass"].hcyl(0, wy - 0.4, wz, 0.3, 0.3, axis="y", seg=10)
    g["Brass"].box(0, MY1 - 0.3, wz + r + 0.4, 0.6, 0.6, 0.6)
    g["Leather"].obox(0, wy - 0.3, wz + r + 0.05, 0.3, 0.08, 0.8)
    g["LampPt"].box(0, 59.0, ZU + 12.0, 0.3, 0.3, 0.3)


def wainscot(g, axis, c, a0, a1, s):
    """벽 판(짙은 원목 · 들뜬 판 · 놋쇠 띠). axis = 벽이 뻗는 축, c = 벽 안면, s = 방 쪽(+1/-1)"""
    def B(mat, u0, u1, d0, d1, z0, z1):
        n0, n1 = sorted((c + s * d0, c + s * d1))
        if axis == "y":
            bx(g, mat, n0, n1, u0, u1, z0, z1)
        else:
            bx(g, mat, u0, u1, n0, n1, z0, z1)
    B("DarkLog", a0, a1, 0.0, 0.15, ZU, ZU + 3.6)
    B("BrassB", a0, a1, 0.0, 0.25, ZU + 3.6, ZU + 3.8)
    n = max(1, int((a1 - a0) / 3.0))
    for k in range(n):
        u = a0 + (a1 - a0) * (k + 0.5) / n
        B("Wood", u - 1.1, u + 1.1, 0.15, 0.21, ZU + 0.6, ZU + 3.1)


def round_table(g, x, y):
    """2026-12-04 비평 M6: 도박장 앞 빈 바닥 → 가운데 길 양옆(x ±10, y 40 — 폭 8 길 검사 통과 자리)에 작은 둥근 칩 탁자 둘: 돌림 기둥 · 가죽 테 · 펠트 · 놋쇠 띠 · 칩 · 카드 · 걸상 둘 · 위 등"""
    zt = ZU + 2.5
    r = 1.9
    g["DarkLog"].cyl(x, y, ZU, 0.9, 0.7, 0.4, seg=10)
    g["DarkLog"].cyl(x, y, ZU + 0.4, 0.55, 0.55, 1.9, seg=10)
    g["Brass"].cyl(x, y, ZU + 1.2, 0.7, 0.7, 0.15, seg=10)
    g["DarkLog"].cyl(x, y, ZU + 2.3, r, r, 0.2, seg=20)
    g["Leather"].cyl(x, y, zt, r, r, 0.3, seg=20)
    g["Felt"].cyl(x, y, zt + 0.3, r - 0.4, r - 0.4, 0.05, seg=20)
    S.ring(g, "Brass", x, y, zt + 0.1, r, r + 0.05, 0.12, n=20)
    zf = zt + 0.35
    for k in range(4):
        a = 2 * PI * k / 4 + 0.4
        px, py = x + 1.1 * math.cos(a), y + 1.1 * math.sin(a)
        S.ring(g, "Paint", px, py, zf, 0.25, 0.3, 0.012, n=10)
        chips(g, px, py, zf, 3 + k % 3, ("SignGold", "SignBlue", "SignRed")[k % 3], r=0.12)
        g["Marble"].obox(x + 0.5 * math.cos(a), y + 0.5 * math.sin(a), zf + 0.01, 0.34, 0.5, 0.02, rz=a + 1.2)
    chips(g, x, y, zf, 6, "SignGold", r=0.16)
    for sd in (-1, 1):
        stool(g, x + sd * 2.9, y, ZU)
    pendant(g, x, y, ZM, ZU + 8.0)
    for th in (15.0, 45.0, 75.0):                       # 둥근 판 충돌: 내접 네모 셋
        CB(x - r * math.cos(R(th)), x + r * math.cos(R(th)), y - r * math.sin(R(th)), y + r * math.sin(R(th)), ZU, ZU + 2.9)


def main_hall(g):
    # 바닥(돌 판 + 마루 널) · 벽 · 천장(우물 반자)
    bx(g, "Stone", -26.0, 26.0, MY0, MY1 + 1.0, ZB, ZU - 0.1)
    CB(-26.0, 26.0, MY0, MY1 + 1.0, ZB, ZU)
    for k in range(25):
        bx(g, "WoodFloor" if k % 2 else "Wood", MX0 + 2 * k, MX0 + 2 * k + 2, MY0, MY1, ZU - 0.1, ZU)
    for x0, x1, y0, y1, zt in ((-26.0, -XC1, YN, YN + 1.0, ZTOP), (-XC0, XC0, YN, YN + 1.0, ZTOP), (XC1, 26.0, YN, YN + 1.0, ZTOP),
                               (-26.0, MX0, MY0, MY1, ZM + 1.0), (MX1, 26.0, MY0, 39.0, ZM + 1.0), (MX1, 26.0, 49.0, MY1, ZM + 1.0),
                               (-26.0, 26.0, MY1, MY1 + 1.0, ZM + 1.0)):
        box2(g, "Brick", x0, x1, y0, y1, ZB, zt)
    for s in (-1, 1):
        box2(g, "Brick", *sorted((s * XC0, s * XC1)), YN, YN + 1.0, ZU + 10.0, ZTOP)
    box2(g, "Brick", MX1, 26.0, 39.0, 49.0, ZU + 10.0, ZM + 1.0)
    bx(g, "Wood", -25.4, 25.4, MY0 - 0.2, MY1 + 0.2, ZM, ZM + 0.6)
    for y in (32.0, 42.0, 52.0, 62.0):
        bx(g, "Timber", MX0, MX1, y - 0.45, y + 0.45, ZM - 0.8, ZM)
    for x in (-21.0, -9.0, 9.0, 21.0):
        bx(g, "Timber", x - 0.45, x + 0.45, MY0, MY1, ZM - 0.75, ZM - 0.05)
    for y in (37.0, 47.0, 57.0):
        for x in (-15.0, 0.0, 15.0):
            bx(g, "Banner", x - 5.5, x + 5.5, y - 4.4, y + 4.4, ZM - 0.06, ZM)
    # 계단 입구 틀(도박장 쪽) · 벽 판 · 환기 관
    for s in (-1, 1):
        for x, o in ((s * XC0, -s), (s * XC1, s)):
            bx(g, "StoneTrim", *sorted((x, x + o * 0.8)), MY0, MY0 + 0.3, ZU, ZU + 10.0)
        bx(g, "StoneTrim", *sorted((s * (XC0 - 0.8), s * (XC1 + 0.8))), MY0, MY0 + 0.3, ZU + 10.0, ZU + 10.8)
        g["TrimB"].box(s * (XC0 + XC1) / 2, MY0 + 0.25, ZU + 10.4, 1.0, 0.5, 1.4)
    wainscot(g, "y", MX0, MY0, MY1, 1)
    wainscot(g, "y", MX1, MY0, 39.0, -1)
    wainscot(g, "y", MX1, 49.0, 56.0, -1)
    for a0, a1 in ((-XC0 + 0.8, -7.5), (7.5, XC0 - 0.8)):
        wainscot(g, "x", MY0, a0, a1, 1)
    wainscot(g, "x", MY1, -9.0, 9.0, -1)
    duct(g, MX0 + 0.75, MY0 + 0.6, MX0 + 0.75, MY1 - 0.6, ZM - 1.8, -1, 0)
    duct(g, MX1 - 0.75, MY0 + 0.6, MX1 - 0.75, 37.4, ZM - 1.8, 1, 0)
    duct(g, MX1 - 0.75, 50.6, MX1 - 0.75, MY1 - 0.6, ZM - 1.8, 1, 0)
    # 경매장 문틀 · 간판
    for y in (39.0, 49.0):
        bx(g, "StoneTrim", MX1 - 0.3, 26.3, y - 0.4, y + 0.4, ZU, ZU + 10.0)
    bx(g, "StoneTrim", MX1 - 0.3, 26.3, 38.6, 49.4, ZU + 10.0, ZU + 10.8)
    on_wall(g, MX1, 44.0, ZU + 11.8, "-x", lambda q: (q["BrassB"].box(0, -0.15, 0, 6.0, 0.3, 1.3), q["SignRed"].box(0, -0.32, 0, 5.4, 0.04, 0.9),
                                                      q["DarkLog"].obox(0.3, -0.4, 0, 1.2, 0.1, 0.3, ry=0.4), q["DarkLog"].obox(-0.25, -0.4, 0.25, 0.4, 0.12, 0.6, ry=0.4)))
    # 바닥 깔개: 가운데 길(무늬) · 앞 둥근 별 무늬
    rug(g, -5.0, 5.0, 37.0, 60.6, ZU)
    g["BrassB"].cyl(0.0, 33.6, ZU, 3.2, 3.2, 0.04, seg=24)
    g["Marble"].cyl(0.0, 33.6, ZU + 0.04, 2.9, 2.9, 0.02, seg=24)
    for k in range(8):
        g["DarkStone" if k % 2 else "SignGold"].obox(0.0, 33.6, ZU + 0.05, 5.0 if k % 2 == 0 else 3.4, 0.35, 0.02, rz=PI / 8 * k)
    g["Brass"].cyl(0.0, 33.6, ZU + 0.04, 0.5, 0.5, 0.04, seg=12)
    # 가구
    cashier(g)
    for s in (-1, 1):
        xi = s * 10.9
        if s < 0:
            roulette(g, xi, 41.5, 1)
            pillar(g, xi, 46.8)
            card_table(g, -9.0, 52.0, 1)
        else:
            card_table(g, 9.0, 41.4, -1)
            pillar(g, xi, 46.6)
            roulette(g, xi, 51.9, -1)
    slot_row(g, MX0 + 1.2, [38.1 + 2.2 * k for k in range(8)], "+x")
    slot_row(g, MX1 - 1.2, [50.6, 52.8], "-x")
    bar(g)
    stage(g)
    fortune_wheel(g)
    for sx in (-1, 1):
        if not os.environ.get("NOTAB"): round_table(g, sx * 10.0, 40.0)
    # 샹들리에 셋 · 선풍기 둘 · 벽 그림 · 벽등
    for y in (37.0, 47.0, 57.0):
        chandelier(g, 0.0, y, ZM, ZU + 9.6, 2.8, n=10)
    for s in (-1, 1):
        fan(g, s * 16.0, 47.0, ZM)
    for y, sc in ((41.4, "mount"), (51.0, "ship")):
        on_wall(g, MX0, y, ZU + 7.6, "+x", lambda q, sc=sc: painting(q, 4.4, 3.0, sc))
    on_wall(g, MX1, 32.0, ZU + 7.2, "-x", lambda q: painting(q, 4.0, 3.0, "town"))
    for s in (-1, 1):
        on_wall(g, s * 11.6, MY0, ZU + 6.6, "+y", lambda q: painting(q, 3.6, 2.8, "portrait" if s < 0 else "mount"))
    for y in (33.0, 46.2, 56.0):
        on_wall(g, MX0, y, ZU + 6.4, "+x", sconce)
    for y in (29.5, 36.0, 53.6):
        on_wall(g, MX1, y, ZU + 6.4, "-x", sconce)
    for x in (-14.4, 14.4):
        on_wall(g, x, MY0, ZU + 8.6, "+y", sconce)
    for x in (-7.0, 7.0):
        on_wall(g, x, MY1, ZU + 6.0, "-y", sconce)
    DOORWAY(MX1, 26.0, 39.0, 49.0, ZU, 10.0)
    DIG(-26.5, 26.5, YN - 0.5, MY1 + 1.5, ZB - 0.1, ZM + 1.6)


# ================================================================== 경매장
def chair(q):
    """객석 의자(제 좌표: 앞 = +x(단상), 등 = -x)"""
    for u in (-0.55, 0.55):
        for v in (-0.55, 0.55):
            q["DarkLog"].box(u, v, 0.8, 0.14, 0.14, 1.6)
    q["DarkLog"].box(0, 0, 1.7, 1.4, 1.4, 0.2)
    q["Banner"].box(0.05, 0, 1.87, 1.2, 1.2, 0.14)
    q["DarkLog"].box(-0.62, 0, 2.7, 0.16, 1.4, 1.8)
    q["Banner"].box(-0.5, 0, 2.7, 0.1, 1.1, 1.3)
    q["BrassB"].box(-0.62, 0, 3.66, 0.22, 1.5, 0.12)


def paddle(g, x, y, z, num):
    """번호판(방석 위에 눕힘): 나무 손잡이 + 흰 판 + 숫자 획"""
    g["Wood"].box(x - 0.35, y, z + 0.04, 0.7, 0.1, 0.08)
    g["Paint"].box(x + 0.25, y, z + 0.03, 0.55, 0.55, 0.06)
    for k, (dx, dy, sx, sy) in enumerate(((0.0, -0.12, 0.3, 0.06), (0.0, 0.12, 0.3, 0.06), (0.12, 0.0, 0.06, 0.3))[:1 + num % 3]):
        g["DarkStone"].box(x + 0.25 + dx, y + dy, z + 0.07, sx, sy, 0.02)


def auction_hall(g):
    zs = ZU + 1.4
    # 바닥 · 벽 · 천장
    bx(g, "Stone", AX0, AX1 + 1.0, AY0 - 1.0, AY1 + 1.0, ZB, ZU - 0.1)
    CB(AX0, AX1 + 1.0, AY0 - 1.0, AY1 + 1.0, ZB, ZU)
    for k in range(12):
        bx(g, "WoodFloor" if k % 2 else "Wood", AX0, AX1, AY0 + 2 * k, AY0 + 2 * k + 2, ZU - 0.1, ZU)
    for x0, x1, y0, y1 in ((AX0, AX1 + 1.0, AY0 - 1.0, AY0), (AX0, AX1 + 1.0, AY1, AY1 + 1.0), (AX1, AX1 + 1.0, AY0, AY1)):
        box2(g, "Brick", x0, x1, y0, y1, ZB, ZA + 1.0)
    bx(g, "Wood", AX0 - 0.2, AX1 + 0.8, AY0 - 0.8, AY1 + 0.8, ZA, ZA + 0.6)
    for y in (35.0, 51.0):
        bx(g, "Timber", AX0, AX1, y - 0.45, y + 0.45, ZA - 0.8, ZA)
    for x in (35.5, 44.5):
        bx(g, "Timber", x - 0.4, x + 0.4, AY0, AY1, ZA - 0.75, ZA - 0.05)
    bx(g, "StoneTrim", AX0, AX0 + 0.3, 38.6, 39.4, ZU, ZU + 10.0)
    bx(g, "StoneTrim", AX0, AX0 + 0.3, 48.6, 49.4, ZU, ZU + 10.0)
    bx(g, "StoneTrim", AX0, AX0 + 0.3, 38.6, 49.4, ZU + 10.0, ZU + 10.8)
    wainscot(g, "x", AY0, AX0, 46.0, 1)
    wainscot(g, "x", AY1, AX0, 46.0, -1)
    rug(g, AX0, 44.8, 40.0, 48.0, ZU)
    # 단상: 단 · 마루 · 벨벳 앞치마 · 놋쇠 테 · 디딤
    sx0 = 46.0
    bx(g, "DarkLog", sx0, AX1, AY0, AY1, ZU, ZU + 1.2)
    for k in range(int((AY1 - AY0) / 1.6)):
        bx(g, "WoodFloor" if k % 2 else "Wood", sx0 + 0.05, AX1, AY0 + k * 1.6, min(AY1, AY0 + (k + 1) * 1.6), ZU + 1.2, zs)
    bx(g, "Banner", sx0 - 0.08, sx0, AY0, AY1, ZU + 0.1, ZU + 1.15)
    bx(g, "BrassB", sx0 - 0.12, sx0 + 0.05, AY0, AY1, ZU + 1.15, zs)
    CB(sx0, AX1, AY0, AY1, ZU, zs)
    bx(g, "DarkLog", 44.8, sx0, AY0 + 1.6, AY1 - 1.6, ZU, ZU + 0.7)           # 단 앞 긴 디딤(진열장 사이 전체 — 짧으면 진열장과 틈)
    bx(g, "Banner", 44.9, sx0, 41.0, 47.0, ZU + 0.7, ZU + 0.74)
    bx(g, "Brass", 44.7, 44.9, AY0 + 1.6, AY1 - 1.6, ZU + 0.6, ZU + 0.72)
    CB(44.8, sx0, AY0 + 1.6, AY1 - 1.6, ZU, ZU + 0.7)
    # 뒷막(주름) · 휘장 · 금빛 술 · 번호판(놋쇠 틀 · 숫자 카드 셋)
    for k in range(16):
        y0 = AY0 + 0.5 + k * 1.45
        bx(g, "Banner", AX1 - (0.55 if k % 2 else 0.35), AX1, y0, y0 + 1.5, zs, ZA - 0.2)
    bx(g, "Banner", AX1 - 0.8, AX1, AY0, AY1, ZA - 1.6, ZA)
    bx(g, "SignGold", AX1 - 0.85, AX1 - 0.75, AY0, AY1, ZA - 1.8, ZA - 1.6)
    for y in (41.6, 46.4):
        g["Iron"].box(AX1 - 0.95, y, ZA - 2.3, 0.08, 0.08, 1.0)
    bx(g, "BrassB", AX1 - 1.2, AX1 - 0.9, 41.0, 47.0, ZA - 5.6, ZA - 2.8)
    bx(g, "DarkLog", AX1 - 1.28, AX1 - 1.2, 41.3, 46.7, ZA - 5.3, ZA - 3.1)
    for k, y in enumerate((42.4, 44.0, 45.6)):
        bx(g, "Dial", AX1 - 1.33, AX1 - 1.28, y - 0.6, y + 0.6, ZA - 5.0, ZA - 3.4)
        for dz in ((0.55,), (0.55, -0.55), (0.55, 0.0, -0.55))[k]:
            bx(g, "DarkStone", AX1 - 1.36, AX1 - 1.33, y - 0.35, y + 0.35, ZA - 4.2 + dz - 0.07, ZA - 4.2 + dz + 0.07)
    # 경매대(앞 = -x) · 망치 · 소리판 · 등 · 경매인 자리
    lx, ly = 48.4, 38.2
    bx(g, "DarkLog", lx - 0.6, lx + 0.6, ly - 1.1, ly + 1.1, zs, zs + 3.4)
    bx(g, "Brass", lx - 0.7, lx + 0.7, ly - 1.2, ly + 1.2, zs, zs + 0.2)
    bx(g, "Wood", lx - 0.66, lx - 0.6, ly - 0.8, ly + 0.8, zs + 0.6, zs + 2.8)
    S.gear(g, "Brass", lx - 0.7, ly, zs + 2.0, 0.55, 12, 0.12, axis="x")
    g["DarkLog"].obox(lx + 0.1, ly, zs + 3.55, 1.6, 2.4, 0.15, ry=-0.25)
    bx(g, "BrassB", lx - 0.75, lx - 0.6, ly - 1.25, ly + 1.25, zs + 3.3, zs + 3.5)
    g["DarkLog"].cyl(lx + 0.1, ly + 0.6, zs + 3.68, 0.25, 0.25, 0.12, seg=10)
    g["DarkLog"].hcyl(lx + 0.1, ly + 0.6, zs + 3.95, 0.15, 0.5, axis="y", seg=10)
    g["Brass"].hcyl(lx + 0.1, ly + 0.36, zs + 3.95, 0.16, 0.04, axis="y", seg=10)
    g["Wood"].obox(lx + 0.45, ly + 0.6, zs + 3.83, 0.8, 0.09, 0.09, ry=0.25)
    g["Canvas"].obox(lx + 0.15, ly - 0.5, zs + 3.65, 0.8, 0.6, 0.04, ry=-0.25, rz=0.1)
    g["Brass"].cyl(lx + 0.4, ly - 1.0, zs + 3.6, 0.15, 0.15, 0.1, seg=8)
    g["Brass"].obox(lx + 0.25, ly - 1.0, zs + 4.05, 0.07, 0.07, 0.9, ry=-0.4)
    g["PaintGreen"].cyl(lx + 0.05, ly - 1.0, zs + 4.3, 0.32, 0.12, 0.25, seg=10)
    g["Glow"].cyl(lx + 0.05, ly - 1.0, zs + 4.2, 0.1, 0.1, 0.1, seg=6)
    g["LampPt"].box(lx - 0.5, ly - 1.0, zs + 4.6, 0.3, 0.3, 0.3)
    NPC(49.9, ly, zs, -90.0)
    # 진열 받침: 대리석 기둥 · 놋쇠 갓 · 벨벳 방석 · 놋쇠 태엽 알(청록 핵) · 유리 덮개 · 위 조명
    px, py = 49.8, 44.0
    g["Brass"].cyl(px, py, zs, 1.2, 1.2, 0.25, seg=16)
    g["Marble"].cyl(px, py, zs + 0.25, 0.9, 0.75, 2.6, seg=16)
    for z in (zs + 0.9, zs + 2.2):
        g["BrassB"].cyl(px, py, z, 0.85, 0.85, 0.15, seg=16)
    g["Brass"].cyl(px, py, zs + 2.85, 1.1, 1.1, 0.15, seg=16)
    g["Banner"].cyl(px, py, zs + 3.0, 0.7, 0.6, 0.2, seg=12)
    sphere(g, "Brass", (px, py, zs + 3.62), 0.45, sub=2)
    S.ring(g, "BrassB", px, py, zs + 3.55, 0.44, 0.52, 0.12, n=16)
    S.gear(g, "Copper", px - 0.47, py, zs + 3.68, 0.25, 8, 0.06, axis="x")
    sphere(g, "GlowTeal", (px - 0.38, py, zs + 3.75), 0.12, sub=1)
    g["Glass"].cyl(px, py, zs + 3.0, 0.95, 0.95, 1.8, seg=16)
    g["Brass"].cyl(px, py, zs + 4.8, 1.0, 0.5, 0.2, seg=16)
    g["Iron"].cyl(px, py, ZA - 0.15, 0.3, 0.3, 0.15, seg=8)
    g["Iron"].cyl(px, py, zs + 8.4, 0.05, 0.05, ZA - 0.15 - zs - 8.4, seg=5)
    g["Iron"].cyl(px, py, zs + 7.6, 0.5, 0.25, 0.8, seg=10)
    g["Glow"].cyl(px, py, zs + 7.5, 0.35, 0.35, 0.1, seg=10)
    g["LampPt"].box(px, py, zs + 6.8, 0.3, 0.3, 0.3)
    # 이젤(오늘의 물건 그림)
    ex, ey = 49.4, 49.8
    for a in (-0.35, 0.35):
        g["Wood"].obox(ex - 0.3, ey + a * 1.2, zs + 2.1, 0.12, 0.12, 4.3, rx=a * 0.5, ry=0.15)
    g["Wood"].obox(ex + 0.35, ey, zs + 2.0, 0.12, 0.12, 4.1, ry=-0.3)
    g["Wood"].box(ex - 0.55, ey, zs + 1.6, 0.4, 2.2, 0.15)
    at(g, ex - 0.58, ey, zs + 2.45, -PI / 2, lambda q: (q["Canvas"].obox(0, 0, 0, 2.0, 0.08, 1.6, rx=0.15),
                                                         q["SignBlue"].obox(0, -0.06, 0.1, 1.7, 0.04, 1.0, rx=0.15),
                                                         q["Marble"].obox(0.2, -0.1, -0.2, 0.7, 0.04, 0.7, rx=0.15, ry=PI / 4),
                                                         q["BrassB"].obox(0, 0.0, 0.85, 2.2, 0.12, 0.12, rx=0.15)))
    # 객석: 세 줄 × 두 덩이(의자 · 번호판)
    blocks = ((AY0, [32.0 + 1.55 * k for k in range(5)]), (49.0, [49.7 + 1.45 * k for k in range(4)]))
    for r in range(3):
        x0 = 26.4 + 3.4 * r
        for (b0, ys) in blocks:
            for j, y in enumerate(ys):
                at(g, x0 + 0.8, y, ZU, 0.0, chair)
                if (j + r) % 2 == 0:
                    paddle(g, x0 + 0.75, y, ZU + 1.94, j + r)
            CB(x0, x0 + 1.6, ys[0] - 0.8, ys[-1] + 0.8, ZU, ZU + 3.7)
    # 진열장 둘(벽 쪽): 짙은 원목 받침 · 유리 상자 · 놋쇠 모서리 · 물건 다섯
    for wall, s in ((AY0, 1), (AY1, -1)):
        y0, y1 = sorted((wall, wall + s * 1.6))
        ym = (y0 + y1) / 2
        bx(g, "DarkLog", 37.4, 45.4, y0, y1, ZU, ZU + 2.6)
        for k in range(3):
            bx(g, "Wood", 38.3 + k * 2.4, 40.3 + k * 2.4, *sorted((wall + s * 1.6, wall + s * 1.66)), ZU + 0.5, ZU + 2.2)
        bx(g, "Glass", 37.5, 45.3, y0 + 0.1, y1 - 0.1, ZU + 2.6, ZU + 4.8)
        for x in (37.45, 45.35):
            for yy in (y0 + 0.08, y1 - 0.08):
                g["Brass"].box(x, yy, ZU + 3.7, 0.12, 0.12, 2.2)
        bx(g, "Brass", 37.4, 45.4, y0, y1, ZU + 4.8, ZU + 4.95)
        g["SignBlue"].cyl(38.5, ym, ZU + 2.6, 0.3, 0.45, 1.1, seg=12)
        g["SignBlue"].cyl(38.5, ym, ZU + 3.7, 0.45, 0.2, 0.3, seg=12)
        S.gear(g, "Brass", 40.1, ym, ZU + 3.4, 0.7, 12, 0.15, axis="y")
        g["Brass"].box(40.1, ym, ZU + 2.65, 0.3, 0.3, 0.1)
        sphere(g, "Iron", (41.7, ym, ZU + 3.15), 0.5, sub=2)
        g["Brass"].box(41.7, ym - s * 0.45, ZU + 3.2, 0.5, 0.1, 0.12)
        S.ring(g, "SignGold", 43.3, ym, ZU + 2.6, 0.35, 0.5, 0.35, n=12)
        for j in range(6):
            a = 2 * PI * j / 6
            g["SignGold"].box(43.3 + 0.43 * math.cos(a), ym + 0.43 * math.sin(a), ZU + 3.1, 0.14, 0.14, 0.3)
        g["Banner"].box(44.7, ym, ZU + 2.65, 0.9, 0.9, 0.1)
        sphere(g, "GlowTeal", (44.7, ym, ZU + 3.1), 0.35, sub=2)
        CB(37.4, 45.4, y0, y1, ZU, ZU + 5.0)
    # 샹들리에 둘 · 선풍기 · 벽등 · 초상화 · 환기 관
    for x in (31.0, 40.0):
        chandelier(g, x, 43.0, ZA, ZU + 8.8, 2.2)
    for y in (35.0, 51.0):
        fan(g, 31.0, y, ZA)
    for wall, f in ((AY0, "+y"), (AY1, "-y")):
        for x in (30.0, 42.5):
            on_wall(g, x, wall, ZU + 6.6, f, sconce)
        on_wall(g, 35.6, wall, ZU + 7.4, f, lambda q: painting(q, 3.4, 3.0, "portrait"))
    duct(g, AX0 + 0.6, AY0 + 0.75, 45.4, AY0 + 0.75, ZA - 1.8, 0, -1)
    duct(g, AX0 + 0.6, AY1 - 0.75, 45.4, AY1 - 0.75, ZA - 1.8, 0, 1)
    DIG(AX0 - 0.5, AX1 + 1.5, AY0 - 1.5, AY1 + 1.5, ZB - 0.1, ZA + 1.6)


def casino_under(g):
    stair_hall(g)
    main_hall(g)
    auction_hall(g)


JOBS = [
    ("Casino_Gate", "CasGate", job("Casino_Gate", casino_gate, cut=1.0)),
    ("Casino_Under", "CasUnder", job("Casino_Under", casino_under, owner="Casino_Gate")),
]
