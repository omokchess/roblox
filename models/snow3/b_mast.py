# -*- coding: utf-8 -*-
"""
b_mast.py — 2026-11-25 아트 3팀(2판). 설원 마을 3판: 비행선 계류탑 — 플레이어가 계단이나 증기 승강기로 올라가 꼭대기 승강장에서
옆 다리를 건너 비행선(b_airship.py) 곤돌라 옆문으로 탄다. 1판(높이 46, 10×10 격자탑 + 사다리, 2팀이 밑을 고친 것)은 갈아엎음.
사용자(2026-11-23): "플레이어가 진짜 들어가서 탈 수 있도록 하자. 그만큼 비행정 그 탑 높이도 높게 하고."
2026-11-29 3판(4차 수정 12·13번): "탑이 너무 낮다 → 1.5배" — 승강장 49 → 73, 꼭대기 87 → 130. 계단 폭 6 → 10.1(난간 사이 맑은 폭 9.7, 이동 불편한 계단 싫어함),
  몸통 21.7 → 28 · 발 33 → 44 로 넓혀 홀쭉하지 않게, 띠보 여섯 · 쉼터 셋(21 · 37 · 53). 계단은 서쪽에서 시작해 반시계(동남 모에 도착 = 다리 바로 앞).
  승강기 칸 바닥 반짝임: 1층 바닥에 승강기 홈(6×6, 깊이 0.9 · 쇠 바닥 + 완충 둘)을 파서 칸 바닥(1.0)과 땅 바닥이 겹치지 않는다.

레퍼런스(회사/설원마을_레퍼런스.md AS 절 · K4~K6): 카딩턴 계류탑(꼭대기 둘레 승강장 + 지붕 · 가운데 승강기 · 계단 · 코 계류 컵),
USS 애크런·굿이어 계류탑(쇠 격자 다리 · 가로대 · X 가새 · 리벳 이음판), 보일러실(돌 받침 위 기계). 블록감 있는 양식화 — 가는 실선 금지.

발자국 50.6 × 50.6(돌 밑단 판 · 정문 앞 계단 2.4 더), 승강장 바닥 HP = 73(= 곤돌라 바닥), 꼭대기 경고등 약 130.
짜임(실제 공사처럼 — 받침이 없는 것 없음):
  돌 바닥판(1.0, 가운데 승강기 홈) + 모서리 돌 발 받침 넷 → 모서리 다리 넷 · 면 가운데 기둥 → 층 띠보(12 · 24 · 36 · 48 · 60 · 72) → 층마다 X 가새
  → 벌어진 바깥 다리 넷(땅 44×44 → 승강장 밑) + 둘레 띠보 · ʌ 가새 · 돌 발 받침 · 돌 밑단 판
  → 1층 둘레 리벳 쇠판 벽(정문 10.6×9 · 쇠살 창) · 가운데 승강로(기둥 넷 = 머리 기계 칸으로 이어짐 · 쇠살 · 묶음 띠)
  → 계단(폭 10.1 · 한 단 1 · 디딤 2.4, 모서리 쉼참 10.1×10.1 마다 꺾어 네 바퀴 반): 쉼참은 다리·계단 기둥·승강로 기둥 사이 보 넷 위 · 계단은 옆판 둘 위 디딤
     · 바깥 난간은 계단 기둥·다리 사이에만(난간 위 기둥 없음) · 쉼터(남서 쉼참 21 · 37 · 53: 걸상 · 벽 등)
  → 꼭대기 승강장(48.8 × 48.8, 탑 밖으로 내밀고 까치발이 받침): 쇠 무늬판 · 둘레 기둥 + 기둥 사이 난간 · 잘린 모임지붕 차양 · 등 · 비행선 간판
  → 비행선 다리(동남, 폭 10 · 길이 17.7): 옆 보 둘 + 가로보 · 널 마루 · 바깥 난간 · 등 기둥 · 탑 남면에서 비스듬한 버팀대 셋
  → 계류 머리(몸통 다리 넷을 지붕 위로 좁혀 101 까지): 승강기 위 칸 쇠살(동쪽 트임) · 기계 바닥(감개 북 · 증기 실린더 · 톱니 · 작은 보일러)
     · 꼭대기 판 · 도는 고리(톱니 테) · 원통 머리 · 남쪽 계류 팔 + 컵(비행선 코 막대가 들어감)
  → 등탑(머리 트러스를 123 까지 이어 좁힘 · 띠보 · ʌ 가새) · 등집(빛 원통 · 놋쇠 갓) · 쇠 꼭지 · 붉은 경고등
움직이는 틀: 승강기 칸 Sn3_MastLift(b_mastlift.py, 1층 바닥 1.0 ↔ 승강장 73).
"""
import math

import lib as K
import lib_a as A
import lib_b as LB
import lib_int2 as N
import lib_int3 as Q
from lib import bx, cbox

NAME = "Sn3_Mast"
PREFIX = "Sn3Mast"
VARIANT = "A"

F0 = 1.0                         # 1층 바닥 윗면
HP = Q.HP                        # 승강장 바닥(73)
LEG, LS = 14.0, 1.1              # 다리 가운데 · 단면(바깥 14.55)
GIRD = ((11.2, 12.0), (23.2, 24.0), (35.2, 36.0), (47.2, 48.0), (59.2, 60.0), (71.3, 72.1))
SP, SPS = 3.3, 0.6               # 승강로 기둥 가운데 · 단면(3.0..3.6)
SI, SO = 3.6, 13.7               # 계단 안 · 바깥 선(폭 10.1 — 승강로 기둥 3.6 ↔ 바깥 난간 13.3: 맑은 폭 9.7)
COL_U, COL_V, CW = 3.85, LEG, 0.3   # 계단 기둥(옆마다 둘 · 반폭 CW — 몸통 면 안에 서서 1층 벽에 묻힘, 1층 띠 폭 10.25)
NFL = 18                         # 계단 판 수(4 단씩 = 72)
REST = (5, 9, 13)                # 쉼터 쉼참(남서 모 21 · 37 · 53)
PX0, PX1, PY0, PY1 = -24.4, 24.4, -24.4, 24.4      # 승강장(다리 · 계단 구멍 난간에서 둘레 난간까지 9.7 넘게 — 3~9 틈 없음)
GW_X0, GW_X1 = 9.7, 19.7                           # 비행선 다리 바닥 폭 10(2026-11-27 비평 비행선_1차 3번: 길 10 — 바깥 난간 19.7..20.3)
GW_Y1 = Q.SHIP_Y - 7.3                             # 다리 끝(곤돌라 문 뒤 기둥까지)
GW_IN_Y = Q.SHIP_Y - 19.1                          # 다리 안쪽 난간 끝(그 뒤로는 곤돌라 옆벽이 0.7 틈으로 붙는다)
HEAD_TOP = HP + 28.0             # 계류 머리 사각 트러스 꼭대기 판(101)
HW_TOP = 8.5                     # 꼭대기 다리 가운데 반폭(폭 17)
SPIRE_TOP, HW_SP = HP + 50.0, 3.2   # 등탑 꼭대기 판(123) · 반폭
TUR_R = 2.5                      # 도는 원통 머리 반지름(지름 5 · 높이 6)
LFOOT, FOOT_Z = 22.0, 3.45       # 벌어진 바깥 다리 발(땅 44×44) · 발 받침 윗면(돌 받침 높이 3)
SKIRT = 25.0                     # 돌 밑단 판 반폭(50×50, 높이 1.0 = 1층 바닥)
SLAB = LEG + 0.7                 # 1층 돌 바닥판 반폭
PIT = 3.0                        # 승강기 홈 반폭(칸 바깥 2.85 + 0.15) — 승강로 기둥 안쪽 면
LIFT_BOTTOM = (0.0, 0.0, F0)     # 승강기 칸 바닥 윗면 자리(아래 · 위)
LIFT_TOP = (0.0, 0.0, HP)

# holes.py: 일부러 트인 자리 — 탑 전체(벽 없는 격자탑 · 승강장 · 다리)
OPEN_ZONES = [(PX0 - 1.0, PX1 + 1.0, -SKIRT - 3.5, GW_Y1 + 1.5, 0.0, 135.0, "쇠 격자 계류탑 · 둘레 트인 승강장 · 비행선 다리(K4~K6 · AS5)")]


def ring4(o, i):
    """반폭 o 네모에서 가운데 반폭 i 네모를 뺀 네 조각 (x0, x1, y0, y1)"""
    return ((-o, o, -o, -i), (-o, o, i, o), (-o, -i, -i, i), (i, o, -i, i))


# ------------------------------------------------------------------ 계단 좌표(옆 s: 0 서 · 1 남 · 2 동 · 3 북 — 반시계로 돈다)
def R(s, u, v):
    """옆 s 의 제 좌표(u = 오르는 방향, v = 바깥쪽) → 블렌더 (x, y). 쉼참 k 는 옆 k%4 의 u -SO..-SI · v SI..SO(0 북서 · 1 남서 · 2 동남 · 3 북동)"""
    return ((-v, u), (u, v), (v, -u), (-u, -v))[s % 4]


def box_uv(g, mat, s, u0, u1, v0, v1, z0, z1, coll=False):
    a, b = R(s, u0, v0), R(s, u1, v1)
    x0, x1, y0, y1 = min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1])
    bx(g, mat, x0, x1, y0, y1, z0, z1)
    if coll:
        cbox(x0, x1, y0, y1, z0, z1)


def rail_uv(g, s, fixed, a, b, z0, along="u"):
    """옆 s 제 좌표의 수평 난간(along 축으로 a..b, 다른 축 = fixed)"""
    p, q = (R(s, a, fixed), R(s, b, fixed)) if along == "u" else (R(s, fixed, a), R(s, fixed, b))
    if abs(p[0] - q[0]) > abs(p[1] - q[1]):
        A.rail_between(g, "x", p[1], min(p[0], q[0]), max(p[0], q[0]), z0, h=3.4, gap=1.0, mat="Rail")
    else:
        A.rail_between(g, "y", p[0], min(p[1], q[1]), max(p[1], q[1]), z0, h=3.4, gap=1.0, mat="Rail")


# ================================================================== 1. 바닥 · 다리 · 띠보 · 가새
def frame(g):
    # 돌 바닥판(1.0) + 띠돌 — 가운데 승강기 홈(PIT) 만 비움 · 모서리 돌 발 받침
    for x0, x1, y0, y1 in ring4(SLAB, PIT):
        bx(g, "Stone", x0, x1, y0, y1, 0.0, F0 - 0.12)
    for x0, x1, y0, y1 in ring4(SLAB + 0.05, PIT):
        bx(g, "StoneTrim", x0, x1, y0, y1, F0 - 0.12, F0)
        cbox(x0, x1, y0, y1, 0.0, F0)
    # 승강기 홈(2026-11-29 4차 13번): 칸 바닥(1.0)이 땅 바닥과 같은 면이라 반짝임 → 홈을 파서 칸이 그 안에 선다(칸 밑 0.25, 홈 바닥 0.12)
    bx(g, "Iron", -PIT - 0.3, PIT + 0.3, -PIT - 0.3, PIT + 0.3, 0.02, 0.12)                  # 홈 바닥 쇠판(바닥판 밑으로 0.3 물림)
    for sx in (-1, 1):                                                                        # 완충 둘(칸 밑 0.03)
        g["Brass"].cyl(sx * 1.6, 0.0, 0.12, 0.4, 0.3, 0.1, seg=10)
    cbox(-PIT, PIT, -PIT, PIT, 0.0, 0.12)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * LEG, sy * LEG
            bx(g, "Stone", x - 0.75, x + 0.75, y - 0.75, y + 0.75, 0.0, 1.7)
            bx(g, "StoneTrim", x - 0.8, x + 0.8, y - 0.8, y + 0.8, 1.7, 1.95)
            bx(g, "IronLight", x - 0.7, x + 0.7, y - 0.7, y + 0.7, 1.95, 2.15)
            cbox(x - 0.8, x + 0.8, y - 0.8, y + 0.8, 0.0, 2.15)
            # 다리: 쇠 상자 기둥 + 4 마다 덧판
            bx(g, "Iron", x - LS / 2, x + LS / 2, y - LS / 2, y + LS / 2, 2.15, GIRD[-1][1])
            cbox(x - LS / 2, x + LS / 2, y - LS / 2, y + LS / 2, 2.15, HP)
            z = 4.0
            while z < GIRD[-1][0] - 1.0:
                if not any(a - 0.8 < z < b + 0.3 for a, b in GIRD):
                    bx(g, "Rail", x - LS / 2 - 0.08, x + LS / 2 + 0.08, y - LS / 2 - 0.08, y + LS / 2 + 0.08, z, z + 0.45)
                z += 4.0
    # 면 가운데 기둥(북면은 정문 위 띠보에서 시작)
    for x, y in ((0.0, -LEG), (0.0, LEG), (-LEG, 0.0), (LEG, 0.0)):
        z0 = GIRD[0][1] if y < 0 else F0
        bx(g, "Iron", x - 0.4, x + 0.4, y - 0.4, y + 0.4, z0, GIRD[-1][0])
    # 층 띠보(네 면) + 이음판(다리 · 가운데 기둥 자리, 바깥으로 0.1)
    for za, zb in GIRD:
        for s in (-1, 1):
            bx(g, "Iron", -LEG, LEG, s * LEG - 0.28, s * LEG + 0.28, za, zb)
            bx(g, "Iron", s * LEG - 0.28, s * LEG + 0.28, -LEG, LEG, za, zb)
            for u in (-LEG, 0.0, LEG):
                bx(g, "Iron", u - 0.85, u + 0.85, *sorted((s * (LEG + 0.28), s * (LEG + 0.4))), za - 0.5, zb + 0.5)
                bx(g, "Iron", *sorted((s * (LEG + 0.28), s * (LEG + 0.4))), u - 0.85, u + 0.85, za - 0.5, zb + 0.5)
    # X 가새(2~6 층, 면마다 두 칸) — 띠보 · 다리 · 가운데 기둥 사이
    for (za, zb), (zc, zd) in zip(GIRD, GIRD[1:]):
        for s in (-1, 1):
            for a, b in ((-LEG + 0.6, -0.45), (0.45, LEG - 0.6)):
                for p0, p1 in (((a, zb), (b, zc)), ((b, zb), (a, zc))):
                    A.lattice_leg(g, (p0[0], s * LEG, p0[1]), (p1[0], s * LEG, p1[1]), s=0.5, mat="Rail")
                    A.lattice_leg(g, (s * LEG, p0[0], p0[1]), (s * LEG, p1[0], p1[1]), s=0.5, mat="Rail")
    # 북면 정문 위: 북쪽 계단 기둥은 첫 띠보(몸통 면 안) 위에 선다


# ================================================================== 1b. 벌어진 바깥 다리 · 돌 발 받침 · 돌 밑단 판
def _lf(z):
    """바깥 다리 가운데 반폭(z): 발(FOOT_Z) 에서 LFOOT → 승강장 밑(GIRD 맨 위) 에서 몸통 다리 LEG"""
    return LFOOT + (LEG - LFOOT) * (z - FOOT_Z) / (GIRD[-1][1] - FOOT_Z)


def splay(g):
    """2026-11-27 비평 비행선_1차 1번(곧은 다리 · 얇은 밑 → 붙잡을 구조로 안 보임): 땅에서 44×44 로 벌어져 승강장 밑에서 몸통 다리와 만나는 바깥 다리 넷 ·
    다리마다 돌 발 받침(4×4 · 높이 3 · 띠돌 테 · 쇠 신) · 둘레 돌 밑단 판(50×50 · 높이 F0=1.0 — 1층 바닥과 한 면, 바깥 띠돌 테 · 정문 앞 계단 2단) ·
    층(12 · 24 · 36 · 48 · 60)마다 둘레 띠보 + 몸통 다리로 잇는 가로대 · 면마다 ʌ 가새(정문 쪽 아래 칸은 트임). 몸통(계단 틀)은 그대로 안에 선다"""
    for x0, x1, y0, y1 in ring4(SKIRT, SLAB + 0.05):
        bx(g, "Stone", x0, x1, y0, y1, 0.0, F0 - 0.1)
        cbox(x0, x1, y0, y1, 0.0, F0)
        nx, ny = max(1, round((x1 - x0) / 3.7)), max(1, round((y1 - y0) / 3.7))
        for i in range(nx):
            for j in range(ny):
                a, b = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
                bx(g, "StoneTrim", a + 0.06, a + (x1 - x0) / nx - 0.06, b + 0.06, b + (y1 - y0) / ny - 0.06, F0 - 0.1, F0)
    # 2026-11-28 비평 비행선_2차 2번: 밑단을 1층 바닥 높이(F0)로 올리고 바깥 모에 띠돌 테(0.3 내밈) + 정문(북, -y) 앞 폭 12.6 계단 2단(발 앞에서 한 단 0.33)
    o, dw = SKIRT + 0.3, 6.3
    bx(g, "StoneTrim", -o, o, SKIRT, o, 0.0, 0.55)
    bx(g, "StoneTrim", -o, -dw, -o, -SKIRT, 0.0, 0.55)
    bx(g, "StoneTrim", dw, o, -o, -SKIRT, 0.0, 0.55)
    bx(g, "StoneTrim", -o, -SKIRT, -SKIRT, SKIRT, 0.0, 0.55)
    bx(g, "StoneTrim", SKIRT, o, -SKIRT, SKIRT, 0.0, 0.55)
    for top, y0, y1 in ((0.66, -SKIRT - 1.2, -SKIRT), (0.33, -SKIRT - 2.4, -SKIRT - 1.2)):
        bx(g, "Stone", -dw, dw, y0, y1, 0.0, top - 0.1)
        bx(g, "StoneTrim", -dw, dw, y0, y1, top - 0.1, top)
        cbox(-dw, dw, y0, y1, 0.0, top)
    zt = GIRD[-1][1]
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * LFOOT, sy * LFOOT
            bx(g, "Stone", x - 2.0, x + 2.0, y - 2.0, y + 2.0, 0.3, 2.85)
            bx(g, "StoneTrim", x - 2.2, x + 2.2, y - 2.2, y + 2.2, 2.85, 3.25)
            bx(g, "IronLight", x - 1.2, x + 1.2, y - 1.2, y + 1.2, 3.25, FOOT_Z)
            cbox(x - 2.2, x + 2.2, y - 2.2, y + 2.2, 0.0, FOOT_Z)
            A.lattice_leg(g, (x, y, FOOT_Z - 0.1), (sx * LEG, sy * LEG, zt), s=1.5)
            for z0, z1 in ((FOOT_Z, 8.0), (8.0, 12.5)):                     # 사람 키 높이까지만 충돌
                w = _lf((z0 + z1) / 2)
                cbox(sx * w - 0.75, sx * w + 0.75, sy * w - 0.75, sy * w + 0.75, z0, z1)
            for z in (7.4, 17.4, 29.4, 41.4, 53.4, 65.4):                   # 덧판(띠보 사이)
                w = _lf(z + 0.25)
                bx(g, "IronLight", sx * w - 0.95, sx * w + 0.95, sy * w - 0.95, sy * w + 0.95, z, z + 0.5)
            bx(g, "IronLight", sx * LEG - 1.0, sx * LEG + 1.0, sy * LEG - 1.0, sy * LEG + 1.0, zt - 1.5, zt + 0.25)   # 만나는 자리 이음 덩이
    lv = [FOOT_Z + 1.5] + [(a + b) / 2 for a, b in GIRD]
    for za, zb in GIRD[:-1]:
        zc = (za + zb) / 2
        w = _lf(zc)
        for s in (-1, 1):
            bx(g, "Iron", -w + 0.3, w - 0.3, s * w - 0.35, s * w + 0.35, zc - 0.45, zc + 0.45)
            bx(g, "Iron", s * w - 0.35, s * w + 0.35, -w, w, zc - 0.4, zc + 0.4)
        for sx in (-1, 1):
            for sy in (-1, 1):
                A.lattice_leg(g, (sx * (w - 0.3), sy * (w - 0.3), zc), (sx * (LEG + 0.6), sy * (LEG + 0.6), zc), s=0.7, mat="Rail")
    for k, (za, zb) in enumerate(zip(lv, lv[1:])):
        wa, wb = _lf(za), _lf(zb)
        for face in range(4):
            if k == 0 and face == 0:                                        # 정문(북) 아래 칸은 트임
                continue
            sg = -1 if face in (0, 2) else 1
            for e in (-1, 1):
                p0, p1 = (e * (wa - 0.8), sg * wa, za + 0.3), (e * 0.5, sg * wb, zb - 0.5)
                if face >= 2:
                    p0, p1 = (p0[1], p0[0], p0[2]), (p1[1], p1[0], p1[2])
                A.lattice_leg(g, p0, p1, s=0.6, mat="Rail")


# ------------------------------------------------------------------ 1층 둘레 리벳 쇠판 벽 · 정문 · 쇠살 창
def ground_walls(g):
    z0, z1 = F0, GIRD[0][0]
    dh = 5.3                                         # 정문 반폭(맑은 폭 10.6 — 걷는 길 10)
    door = (-dh, dh, F0, F0 + 9.3)
    wins = [(-9.2, -6.2, 4.6, 8.6), (6.2, 9.2, 4.6, 8.6)]
    for side, (ax, c) in enumerate((("x", -LEG), ("x", LEG), ("y", -LEG), ("y", LEG))):
        holes = [door] if side == 0 else wins
        u = -LEG + LS / 2
        cuts = sorted(holes)
        pieces = []
        for h0, h1, hz0, hz1 in cuts:
            pieces += [(u, h0, z0, z1), (h0, h1, z0, hz0), (h0, h1, hz1, z1)]
            u = h1
        pieces.append((u, LEG - LS / 2, z0, z1))
        for a, b, za, zb in pieces:
            if b - a > 0.01 and zb - za > 0.01:
                K.wbox(g, "IronLight", ax, c, 0.3, a, b, za, zb)
                if ax == "x":
                    cbox(a, b, c - 0.15, c + 0.15, za, zb)
                else:
                    cbox(c - 0.15, c + 0.15, a, b, za, zb)
        # 바깥 쇠 띠(아래 · 허리) + 세로 띠 — 바깥으로 0.12
        out = -1 if c < 0 else 1
        oc = c + out * 0.2
        for za, zb in ((z0, z0 + 0.5), (6.0, 6.4)):
            u = -LEG + LS / 2
            for h0, h1, hz0, hz1 in cuts:
                if hz0 < zb and hz1 > za:
                    K.wbox(g, "Iron", ax, oc, 0.14, u, h0 - 0.35, za, zb)
                    u = h1 + 0.35
            K.wbox(g, "Iron", ax, oc, 0.14, u, LEG - LS / 2, za, zb)
        for p in (-10.6, -3.2, 3.2, 10.6) if side else (-10.6, -7.9, 7.9, 10.6):
            if not any(h0 - 0.4 < p < h1 + 0.4 for h0, h1, hz0, hz1 in cuts if hz0 < 9):
                K.wbox(g, "Iron", ax, oc, 0.14, p - 0.25, p + 0.25, z0 + 0.5, z1)
        # 쇠살 창(틀 · 살 넷 · 맑은 유리)
        for h0, h1, hz0, hz1 in holes:
            if hz0 < 2.0:
                continue
            for a, b in ((h0 - 0.05, h0 + 0.25), (h1 - 0.25, h1 + 0.05)):
                K.wbox(g, "Iron", ax, c, 0.5, a, b, hz0, hz1)
            K.wbox(g, "Iron", ax, c, 0.5, h0, h1, hz0 - 0.05, hz0 + 0.25)
            K.wbox(g, "Iron", ax, c, 0.5, h0, h1, hz1 - 0.25, hz1 + 0.05)
            for k in range(1, 4):
                p = h0 + (h1 - h0) * k / 4
                K.wbox(g, "Rail", ax, c + out * 0.12, 0.18, p - 0.09, p + 0.09, hz0 + 0.25, hz1 - 0.25)
            K.wbox(g, "WinGlass", ax, c - out * 0.05, 0.08, h0 + 0.24, h1 - 0.24, hz0 + 0.24, hz1 - 0.24)
    # 정문: 쇠 문설주 · 머리 · 놋쇠 아치 판 + 비행선 그림 · 문지방
    for a, b in ((-dh - 0.05, -dh + 0.3), (dh - 0.3, dh + 0.05)):
        bx(g, "Iron", a, b, -LEG - 0.35, -LEG + 0.35, F0, F0 + 9.3)
    bx(g, "Iron", -dh - 0.05, dh + 0.05, -LEG - 0.35, -LEG + 0.35, F0 + 9.0, F0 + 9.4)
    bx(g, "Brass", -4.4, 4.4, -LEG - 0.5, -LEG - 0.3, F0 + 9.4, F0 + 10.15)
    A.airship_icon(g, 0.0, -LEG - 0.4, F0 + 9.45, face=-1, s=0.28)
    bx(g, "StoneTrim", -dh + 0.3, dh - 0.3, -LEG - 0.45, -LEG + 0.45, F0 - 0.05, F0 + 0.03)
    Q.door_mark("x", -LEG, 0.0, 2 * dh - 0.6, 9.0, F0, -1)
    iron_doors(g, dh - 0.3)                           # 2026-12-06 사용자 "탑승장쪽 문은 철문이 더 자연스러울까?" — 널문 → 철문
    # 문 앞 디딤: 둘레 돌 밑단 판(splay — 높이 1.0) 앞 계단 2단


def iron_doors(g, half):
    """정문 닫힌 쇠 양문(2026-12-06): 쇠 무늬판(IronLight, 벽과 같은 판) + 앞 쇠 띠 틀(벽 띠와 같은 두께 0.14 · 허리 띠는 벽 허리 띠 6.0~6.4 에 맞춤)
    · 리벳 · 위 칸 쇠살 창(벽 창과 같은 짜임) · 아래 칸 X 띠(탑 X 가새 따라) · 놋쇠 손잡이 · 쇠 경첩 · 가운데 덮개 띠 / 뒷면(안) 띠 틀 · 놋쇠 빗장.
    Iron·Rail 덩이가 둘 다 1만 삼각형 한도 가까이라 나눠 쓴다: 앞 = Iron, 뒤·살 = Rail(같은 색 #3A3C42 · Metal), 리벳·경첩 마디 = IronLight(조금 밝은 쇠 — 빛 받는 머리).
    문짝은 문설주 깊이(±0.35) 안 — 손잡이·덮개 띠만 앞으로 나온다. 문 가운데 x = 0, 벽 면 y = -LEG, 바깥 = -y"""
    y0 = -LEG
    Z0, Z1 = F0 + 0.15, F0 + 8.95                      # 문짝 위아래(문지방 위 · 인방 밑)
    KICK, WA, WB, TOP = Z0 + 0.6, 6.0, 6.4, Z1 - 0.45  # 발 띠 위 · 허리 띠 · 위 띠 밑
    SW = 0.45                                          # 세로 띠(문틀) 폭
    WZ0, WZ1, WW = 7.0, 9.0, 1.4                       # 창 높이 · 폭
    HINGE = (Z0 + 0.7, (Z0 + Z1) / 2, Z1 - 0.7)

    def front(mat, x0, x1, z0, z1, d0=0.12, d1=0.26):
        bx(g, mat, x0, x1, y0 - d1, y0 - d0, z0, z1)

    def back(mat, x0, x1, z0, z1, d0=0.12, d1=0.26):
        bx(g, mat, x0, x1, y0 + d0, y0 + d1, z0, z1)

    def rivets(x0, z0, x1, z1, step=0.7, skip=()):
        n = max(1, int(round(math.hypot(x1 - x0, z1 - z0) / step)))
        for k in range(n + 1):
            x, z = x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n
            if not any(abs(z - s) < 0.45 for s in skip):
                g["IronLight"].hcyl(x, y0 - 0.295, z, 0.075, 0.07, axis="y", seg=6)

    for s in (-1, 1):                                   # s = 문짝 쪽(-1 왼쪽 · +1 오른쪽)
        a, b = sorted((s * 0.03, s * half))             # 문짝 x 범위(가운데 틈 0.06)
        ia, ib = a + SW, b - SW                         # 세로 띠 안쪽
        mid = (a + b) / 2
        wa, wb = mid - WW / 2, mid + WW / 2
        # 쇠 무늬판(가운데 0.24) — 창 구멍 둘레 넷
        for x0, x1, z0, z1 in ((a, b, Z0, WZ0), (a, b, WZ1, Z1), (a, wa, WZ0, WZ1), (wb, b, WZ0, WZ1)):
            bx(g, "IronLight", x0, x1, y0 - 0.12, y0 + 0.12, z0, z1)
        # 앞 띠 틀: 세로 둘(위아래 끝까지) · 가로 셋(세로 띠 사이)
        for side in (front, back):
            side("Iron" if side is front else "Rail", a, ia, Z0, Z1)
            side("Iron" if side is front else "Rail", ib, b, Z0, Z1)
            side("Iron" if side is front else "Rail", ia, ib, Z0, KICK)
            side("Iron" if side is front else "Rail", ia, ib, WA, WB)
            side("Iron" if side is front else "Rail", ia, ib, TOP, Z1)
        # 리벳(앞): 세로 띠 가운데 줄 · 가로 띠 가운데 줄. 바깥 세로 띠는 경첩 자리를 건너뛴다
        outer = (a + ia) / 2 if s < 0 else (ib + b) / 2
        meet = (ib + b) / 2 if s < 0 else (a + ia) / 2
        rivets(outer, Z0 + 0.3, outer, Z1 - 0.25, skip=HINGE)
        rivets(meet, Z0 + 0.3, meet, Z1 - 0.25)
        for zz in (Z0 + 0.3, (WA + WB) / 2, (TOP + Z1) / 2):
            rivets(ia + 0.3, zz, ib - 0.3, zz)
        # 아래 칸 X 띠(앞, 판 위 0.12 — 하나는 0.02 더 앞으로 겹침 반짝임 막음)
        dx, dz = ib - ia - 0.2, WA - KICK - 0.2
        ln, ang = math.hypot(dx, dz) - 0.35, math.atan2(dz, dx)
        for k, sg in enumerate((1, -1)):
            g["Iron"].obox(mid, y0 - 0.18 - 0.02 * k, (KICK + WA) / 2, ln, 0.12 + 0.04 * k, 0.32, ry=sg * ang)
        # 쇠살 창(벽 창과 같은 짜임: 쇠 틀 0.5 · 살 · 맑은 유리)
        for x0, x1 in ((wa - 0.05, wa + 0.2), (wb - 0.2, wb + 0.05)):
            bx(g, "Iron", x0, x1, y0 - 0.25, y0 + 0.25, WZ0, WZ1)
        bx(g, "Iron", wa, wb, y0 - 0.25, y0 + 0.25, WZ0 - 0.05, WZ0 + 0.2)
        bx(g, "Iron", wa, wb, y0 - 0.25, y0 + 0.25, WZ1 - 0.2, WZ1 + 0.05)
        for k in (1, 2):
            p = wa + WW * k / 3
            bx(g, "Rail", p - 0.08, p + 0.08, y0 - 0.21, y0 - 0.03, WZ0 + 0.2, WZ1 - 0.2)
        bx(g, "WinGlass", wa + 0.19, wb - 0.19, y0 + 0.01, y0 + 0.09, WZ0 + 0.19, WZ1 - 0.19)
        # 놋쇠 손잡이(앞 · 뒤): 가운데 쪽 세로 막대 + 받침 둘
        hx = (ib - 0.4) if s < 0 else (ia + 0.4)
        for d in (-1, 1):
            for zz in (3.7, 5.3):
                bx(g, "Brass", hx - 0.07, hx + 0.07, *sorted((y0 + d * 0.12, y0 + d * 0.44)), zz - 0.07, zz + 0.07)
            bx(g, "Brass", hx - 0.09, hx + 0.09, *sorted((y0 + d * 0.42, y0 + d * 0.58)), 3.55, 5.45)
        # 쇠 경첩: 문설주에 붙은 원통 마디 + 문짝 앞 띠 위 경첩 판
        ex = s * (half + 0.02)
        for zz in HINGE:
            g["IronLight"].cyl(ex, y0 - 0.3, zz - 0.35, 0.13, 0.13, 0.7, seg=8)
            front("Iron", *sorted((ex, ex - s * 0.9)), zz - 0.22, zz + 0.22, d0=0.26, d1=0.33)
    # 가운데 덮개 띠(오른 문짝에 붙음, 틈을 가림) + 리벳 · 안쪽 놋쇠 빗장(두 문짝에 걸침)
    front("Iron", -0.15, 0.15, Z0 + 0.05, Z1 - 0.05, d0=0.26, d1=0.36)
    for k in range(12):
        g["Brass"].hcyl(0.0, y0 - 0.38, Z0 + 0.35 + (Z1 - Z0 - 0.7) * k / 11, 0.06, 0.05, axis="y", seg=6)
    back("Brass", -1.1, 1.1, 7.4, 7.7, d0=0.26, d1=0.36)
    for x in (-0.95, 0.95):
        back("Rail", x - 0.12, x + 0.12, 7.3, 7.8, d0=0.12, d1=0.42)


# ================================================================== 2. 승강로
def shaft(g):
    ties = [F0 + 8.0 * k for k in range(int((HP - F0) / 8.0) + 1)]          # 1 · 9 · 17 … 73
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * SP, sy * SP
            bx(g, "Iron", x - SPS / 2, x + SPS / 2, y - SPS / 2, y + SPS / 2, 0.0, HP)
            cbox(x - SPS / 2, x + SPS / 2, y - SPS / 2, y + SPS / 2, F0, HP)
    for k, z in enumerate(ties):
        for s in (-1, 1):
            if k > 0:
                bx(g, "Iron", -SP + 0.3, SP - 0.3, s * SP - 0.2, s * SP + 0.2, z - 0.4, z)
                bx(g, "Iron", s * SP - 0.2, s * SP + 0.2, -SP + 0.3, SP - 0.3, z - 0.4, z)
    # 쇠살(옆마다 다섯 줄) — 1층 북쪽(타는 곳)과 꼭대기는 트임
    for face, (ax, c) in enumerate((("x", -SP), ("x", SP), ("y", -SP), ("y", SP))):
        for za, zb in zip(ties, ties[1:]):
            if face == 0 and za < F0 + 1:
                continue
            for p in (-2.4, -1.2, 0.0, 1.2, 2.4):
                K.wbox(g, "Rail", ax, c, 0.2, p - 0.1, p + 0.1, za, zb - 0.4)
            K.wbox(g, "Rail", ax, c, 0.2, -SP + 0.3, SP - 0.3, (za + zb) / 2 - 0.12, (za + zb) / 2 + 0.12)
        if ax == "x":
            cbox(-SP, SP, c - 0.15, c + 0.15, F0 + (8.0 if face == 0 else 0.0), HP)
        else:
            cbox(c - 0.15, c + 0.15, -SP, SP, F0, HP)
    # 1층 타는 곳 머리(놋쇠) + 층 표시 계기
    bx(g, "Brass", -SP, SP, -SP - 0.35, -SP + 0.1, F0 + 7.6, F0 + 8.0)
    g["Brass"].hcyl(0.0, -SP - 0.45, F0 + 8.75, 0.75, 0.2, axis="y", seg=14)
    g["Dial"].hcyl(0.0, -SP - 0.58, F0 + 8.75, 0.6, 0.06, axis="y", seg=14)
    Q.member(g, "Iron", (0.0, -SP - 0.64, F0 + 8.75), (0.4, -SP - 0.64, F0 + 9.15), 0.1, 0.06)


# ================================================================== 3. 계단(네 바퀴 반)
def stairs(g):
    # 계단 기둥 8(옆마다 둘) — 북쪽은 정문 머리보 위에서
    for s in range(4):
        for u in (-COL_U, COL_U):
            x, y = R(s, u, COL_V)
            z0 = GIRD[0][1] if s == 3 else F0
            bx(g, "Iron", x - CW, x + CW, y - CW, y + CW, z0, GIRD[-1][0])
            cbox(x - CW, x + CW, y - CW, y + CW, z0, GIRD[-1][0])
    for k in range(NFL + 1):
        s = k % 4
        z0 = F0 + 4.0 * k
        if 0 < k < NFL:
            # 쉼참(모서리 10.1×10.1): 무늬판 + 아래 보 넷(다리 · 계단 기둥 · 승강로 기둥 사이)
            box_uv(g, "Iron", s, -SO, -SI, SI, SO, z0 - 0.3, z0, coll=True)          # 2026-11-27 비평 4번: 연회색 → 짙은 쇠
            box_uv(g, "Iron", s, -SO, -SI + 0.05, SI, SI + 0.4, z0 - 0.9, z0 - 0.3)       # 안 보(승강로 기둥 → 바깥 계단 기둥)
            box_uv(g, "Iron", s, -SI - 0.4, -SI, SI, SO + 0.3, z0 - 0.9, z0 - 0.3)       # 안 보(승강로 기둥 → 이 옆 계단 기둥)
            if z0 - 0.9 > GIRD[0][0]:                                                   # 바깥 보(몸통 면 안 — 1층 벽 높이 밑 쉼참은 벽이 받침)
                box_uv(g, "Iron", s, -LEG + 0.5, -COL_U - CW, COL_V - CW, COL_V + CW, z0 - 0.9, z0 - 0.3)   # 다리 → 계단 기둥
                box_uv(g, "Iron", s, -COL_V - CW, -COL_V + CW, COL_U + CW, LEG - 0.5, z0 - 0.9, z0 - 0.3)   # 다리 → 앞 옆 계단 기둥
            # 바깥 두 변 난간(다리 ↔ 계단 기둥)
            rail_uv(g, s, SO - 0.15, -LEG + LS / 2, -COL_U - CW, z0, "u")
            rail_uv(g, s, -SO + 0.15, COL_U + CW, LEG - LS / 2, z0, "v")
            if k in REST:                                                               # 쉼터(남서): 바깥 모 긴 걸상 + 다리에 단 등
                x, y = R(s, -9.6, 11.4)
                N.put(g, x, y, z0, 0.0, N.bench, 3.6)
                cbox(x - 1.8, x + 1.8, y - 0.7, y + 0.7, z0, z0 + 1.75)
                (lx, ly), (ex, ey) = R(s, -(LEG - 1.2), LEG - 1.2), R(s, -(LEG - 0.55), LEG - 0.55)
                bx(g, "Iron", min(lx, ex) - 0.1, max(lx, ex) + 0.1, min(ly, ey) - 0.1, max(ly, ey) + 0.1, z0 + 7.3, z0 + 7.55)
                K.lantern(g, lx, ly, z0 + 7.3, z0 + 6.0)
        if k == NFL:
            break
        # 계단 판: 옆판 둘(안 · 바깥) + 디딤 셋(무늬판) + 챌판 넷
        for v0, v1 in ((SI, SI + 0.35), (SO - 0.35, SO)):
            p0, p1 = R(s, -SI, (v0 + v1) / 2), R(s, SI, (v0 + v1) / 2)
            Q.member(g, "Rail", (p0[0], p0[1], z0 - 0.55), (p1[0], p1[1], z0 + 4.0 - 0.55), 0.35, 1.1)
        for j in range(1, 4):
            ua, ub = -SI + (j - 1) * 2.4, -SI + j * 2.4
            top = z0 + j
            box_uv(g, "Iron", s, ua, ub, SI + 0.35, SO - 0.35, top - 0.3, top)
            box_uv(g, "Brass", s, ua - 0.05, ua + 0.3, SI + 0.45, SO - 0.45, top - 0.05, top + 0.03)       # 놋쇠 코
            box_uv(g, "Iron", s, ua, ua + 0.15, SI + 0.35, SO - 0.35, top - 1.0, top - 0.3)
            a, b = R(s, ua, SI), R(s, ub, SO)
            cbox(min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]), top - 1.0, top)
        box_uv(g, "Iron", s, SI - 0.15, SI, SI + 0.35, SO - 0.35, z0 + 3.0, z0 + 3.7)
        # 바깥 비스듬 난간(계단 기둥 ↔ 계단 기둥)
        p0, p1 = R(s, -COL_U + CW, SO - 0.15), R(s, COL_U - CW, SO - 0.15)
        Q.rail_slope(g, (p0[0], p0[1], z0 + 0.3), (p1[0], p1[1], z0 + 3.7), h=3.4)


# ================================================================== 4. 승강장 · 차양 · 다리
# 계단 구멍(승강장 높이): 남쪽 마지막 판(남서 쉼참 포함) + 서쪽 판 위쪽(머리 높이) — 동남 모(SI..SO)가 도착 쉼참
HOLE = ((-SO, SI, SI, SO), (-SO, -SI, -1.2, SI))
XE, XW, YN, YS = PX1 - 0.5, PX0 + 0.4, PY0 + 0.4, PY1 - 0.4      # 둘레 기둥 줄


def platform(g):
    z0 = HP - 0.3
    # 무늬판 바닥(계단 구멍 · 승강로 빼고) + 충돌
    pieces = [(PX0, PX1, PY0, -SI), (SI, PX1, -SI, PY1), (PX0, -SO, -SI, PY1), (-SO, -SI, -SI, -1.2), (-SO, SI, SO, PY1)]
    for x0, x1, y0, y1 in pieces:
        bx(g, "IronLight", x0, x1, y0, y1, z0, HP)
        cbox(x0, x1, y0, y1, HP - 1.0, HP)
    # 바닥 틀: 둘레 테 보 · 탑 밖 내민 장선 · 까치발(다리 · 가운데 기둥에서)
    zt = GIRD[-1][1]
    for x0, x1, y0, y1 in ((PX0, PX1, PY0, PY0 + 0.5), (PX0, PX1, PY1 - 0.5, PY1), (PX0, PX0 + 0.5, PY0, PY1), (PX1 - 0.5, PX1, PY0, PY1)):
        bx(g, "Iron", x0, x1, y0, y1, zt, z0)
    for x in (-LEG - 4.3, LEG + 4.3):
        bx(g, "Iron", x - 0.3, x + 0.3, PY0, PY1, zt, z0)
    for y in (-LEG - 4.3, LEG + 4.3):
        bx(g, "Iron", PX0, PX1, y - 0.3, y + 0.3, zt, z0)
    for s in (-1, 1):
        for u in (-LEG, 0.0, LEG):
            e = PY1 if s > 0 else PY0
            A.lattice_leg(g, (u, s * (LEG + 0.3), zt - 10.0), (u, e - s * 0.6, zt - 0.1), s=0.6)
            e = PX1 if s > 0 else PX0
            A.lattice_leg(g, (s * (LEG + 0.3), u, zt - 10.0), (e - s * 0.6, u, zt - 0.1), s=0.6)
    # 차양: 둘레 기둥 → 잘린 모임지붕(물매 20, 처마 0.4) + 머리 둘레 덮개 판
    A_, B_ = (PX1 - PX0) / 2, (PY1 - PY0) / 2
    cx, cy = (PX0 + PX1) / 2, (PY0 + PY1) / 2
    zp = HP + 10.0
    xs = (XW, -12.4, -1.2, 9.2, GW_X1 + 0.6, XE)          # 기둥 사이 맑은 폭 9.6 넘게(3~9 틈 없음) · 9.2..20.3 = 다리 들머리
    ys = (YN, -12.0, cy, 12.0, YS)
    posts = [(x, y) for x in xs for y in (YN, YS)] + [(x, y) for y in ys[1:-1] for x in (XW, XE)]
    for x, y in posts:
        bx(g, "Iron", x - 0.4, x + 0.4, y - 0.4, y + 0.4, HP, zp)
        bx(g, "Brass", x - 0.5, x + 0.5, y - 0.5, y + 0.5, HP, HP + 0.35)
        cbox(x - 0.4, x + 0.4, y - 0.4, y + 0.4, HP, zp)
    cut, eave = 14.5, 0.4
    zb, zbf = LB.hip_roof(g, A_, B_, zp, 20.0, eave=eave, cut=cut, cx=cx, cy=cy, snow=False)
    hx0, hx1, hy0, hy1 = cx - (A_ - cut), cx + (A_ - cut), cy - (B_ - cut), cy + (B_ - cut)
    bx(g, "RoofMetal", hx0, hx1, hy0, hy1, zb, zb + 0.45)                 # 잘린 단 덮개(머리 트러스는 비탈을 뚫어 단 가운데는 막힘)
    bx(g, "SnowCap", hx0 + 0.1, hx1 - 0.1, hy0 + 0.1, hy1 - 0.1, zb + 0.45, zb + 0.9)
    zsurf = roof_dress(g, A_, B_, cx, cy, cut, eave, zbf)
    # 둘레 난간(기둥 사이 — 다리 들머리 9.2..XE 는 트임)
    for a, b in zip(xs, xs[1:]):
        A.rail_between(g, "x", YN, a + 0.4, b - 0.4, HP, h=3.4, gap=1.0, mat="Rail")
        if a != 9.2:
            A.rail_between(g, "x", YS, a + 0.4, b - 0.4, HP, h=3.4, gap=1.0, mat="Rail")
    for a, b in zip(ys, ys[1:]):
        for x in (XW, XE):
            A.rail_between(g, "y", x, a + 0.4, b - 0.4, HP, h=3.4, gap=1.0, mat="Rail")
    # 계단 구멍 둘레 난간(기둥 + 기둥 사이) — 동쪽 끝(남쪽 판 위 끝)은 계단이 올라오는 곳(트임) · 남서 모는 머리 트러스 다리가 기둥
    hp = [(SI - 0.3, SO + 0.3), (-SI + 0.3, SO + 0.3), (-SO - 0.3, -1.5), (-SI - 0.3, -1.5)]
    for x, y in hp:
        bx(g, "Iron", x - 0.3, x + 0.3, y - 0.3, y + 0.3, HP, HP + 3.8)
        cbox(x - 0.3, x + 0.3, y - 0.3, y + 0.3, HP, HP + 3.8)
    A.rail_between(g, "x", SO + 0.3, -SO, -SI, HP, h=3.4, gap=1.0, mat="Rail")
    A.rail_between(g, "x", SO + 0.3, -SI + 0.6, SI - 0.6, HP, h=3.4, gap=1.0, mat="Rail")
    A.rail_between(g, "y", -SO - 0.3, -1.2, SO, HP, h=3.4, gap=1.0, mat="Rail")
    A.rail_between(g, "x", -1.5, -SO, -SI - 0.6, HP, h=3.4, gap=1.0, mat="Rail")
    # 등(차양 처마도리에 매단 등 넷) · 비행선 간판(다리 들머리 기둥)
    for x, y in ((-1.2, YN + 1.0), (XW + 1.0, cy), (XE - 1.0, -12.0), (-12.4, YS - 1.0)):          # 처마 기둥 줄 위
        K.lantern(g, x, y, zp, zp - 2.2)
    K.hang_sign(g, GW_X1 + 0.6 - 0.4, YS, zp - 1.4, along="x", icon=A.airship_icon, arm=4.2, board=(3.6, 2.4), face_sign=-1)
    return zsurf


def roof_dress(g, A_, B_, cx, cy, cut, e, zbf):
    """차양 지붕(2026-11-27 비평 비행선_1차 5번: 넓은 연회색 민짜 판 → 본부 지붕처럼): 눈은 처마 띠(2.0)만 · 위는 쇠 덮개가 보이고
    판 줄눈(서 있는 이음, 2.4 간격 — 처마에서 추녀·잘린 단까지) · 추녀마루와 잘린 단 테에 띠돌 덮개(0.6). 겉면 높이 함수를 돌려준다"""
    cp = math.cos(math.radians(20.0))
    top = (0.9 + 0.75) / cp                     # 서까래 밑 → 덮개 윗면(lib_b.hip_roof 의 층: 개판 0.35 + 덮개 0.4)

    def ii(x, y):
        return min(A_ - abs(x - cx), B_ - abs(y - cy), cut)

    def zsurf(x, y):
        return zbf(ii(x, y)) + top

    def zf(x, y):
        return zbf(ii(x, y)) + 0.9 / cp
    w = 2.0
    bands = [[(cx - A_ - e, cy - B_ - e), (cx + A_ + e, cy - B_ - e), (cx + A_ - w, cy - B_ + w), (cx - A_ + w, cy - B_ + w)],
             [(cx + A_ + e, cy + B_ + e), (cx - A_ - e, cy + B_ + e), (cx - A_ + w, cy + B_ - w), (cx + A_ - w, cy + B_ - w)],
             [(cx + A_ + e, cy - B_ - e), (cx + A_ + e, cy + B_ + e), (cx + A_ - w, cy + B_ - w), (cx + A_ - w, cy - B_ + w)],
             [(cx - A_ - e, cy + B_ + e), (cx - A_ - e, cy - B_ - e), (cx - A_ + w, cy - B_ + w), (cx - A_ + w, cy + B_ - w)]]
    for pts in bands:
        LB.plane_slab(g, "SnowCap", pts, zf, 0.75 / cp, K.SNOW_T / cp)
    i0 = w + 0.15
    for s in (-1, 1):
        u = cx - A_ + 1.2
        while u < cx + A_ - 1.0:                    # ±y 면(처마 = x 를 따라): x = u 줄
            im = min(cut, A_ - abs(u - cx)) - 0.3
            if im - i0 > 0.8:
                p0, p1 = (u, cy + s * (B_ - i0), 0.0), (u, cy + s * (B_ - im), 0.0)
                Q.member(g, "Rail", (p0[0], p0[1], zsurf(*p0[:2]) + 0.06), (p1[0], p1[1], zsurf(*p1[:2]) + 0.06), 0.22, 0.22)
            u += 2.4
        u = cy - B_ + 1.2
        while u < cy + B_ - 1.0:                    # ±x 면: y = u 줄
            im = min(cut, B_ - abs(u - cy)) - 0.3
            if im - i0 > 0.8:
                p0, p1 = (cx + s * (A_ - i0), u, 0.0), (cx + s * (A_ - im), u, 0.0)
                Q.member(g, "Rail", (p0[0], p0[1], zsurf(*p0[:2]) + 0.06), (p1[0], p1[1], zsurf(*p1[:2]) + 0.06), 0.22, 0.22)
            u += 2.4
    for sx in (-1, 1):                              # 추녀마루 띠돌
        for sy in (-1, 1):
            a = (cx + sx * (A_ + e), cy + sy * (B_ + e))
            b = (cx + sx * (A_ - cut), cy + sy * (B_ - cut))
            Q.member(g, "StoneTrim", (a[0], a[1], zbf(-e) + top + 0.12), (b[0], b[1], zbf(cut) + top + 0.12), 0.6, 0.45)
    zr = zbf(cut) + top                             # 잘린 단 테
    hx0, hx1, hy0, hy1 = cx - (A_ - cut), cx + (A_ - cut), cy - (B_ - cut), cy + (B_ - cut)
    for y in (hy0, hy1):
        bx(g, "StoneTrim", hx0 - 0.3, hx1 + 0.3, y - 0.3, y + 0.3, zr - 0.3, zr + 0.3)
    for x in (hx0, hx1):
        bx(g, "StoneTrim", x - 0.3, x + 0.3, hy0 - 0.25, hy1 + 0.25, zr - 0.32, zr + 0.28)
    return zsurf


def gangway(g):
    """비행선 다리(2026-11-27 비평 비행선_1차 3번: 폭 10 · 짙은 널 마루(엇갈린 이음, 널 틈으로 밑 쇠판이 보임) + 놋쇠 끝 띠):
    옆 보 둘 + 가로보 · 바깥 난간(x 20.3 = 승강장 동쪽 기둥 줄) · 등 기둥 · 탑 남면에서 비스듬한 버팀대 셋"""
    z0 = HP - 0.3
    zt = GIRD[-1][1] - 0.3
    y0 = PY1
    xo = GW_X1 + 0.3                                   # 바깥 난간 줄
    bx(g, "Iron", GW_X0, GW_X1 + 0.6, y0, GW_Y1, z0, HP - 0.12)
    cbox(GW_X0, GW_X1 + 0.6, y0, GW_Y1, HP - 1.0, HP)
    bx(g, "Iron", 8.9, GW_X0, y0, GW_IN_Y, z0, HP - 0.12)        # 들머리 안쪽 덧바닥(곤돌라 앞 모가 깎인 자리 — 난간이 길을 좁히지 않게)
    cbox(8.9, GW_X0, y0, GW_IN_Y, HP - 1.0, HP)
    # 널 마루(y 를 따라 뻗은 널 폭 1.0 · 틈 0.06 · 이음은 손 표로 엇갈림)
    cuts = (4.0, 9.5, 6.5, 12.0, 2.5, 8.0, 11.0, 5.0, 10.0, 3.5, 7.5)
    xs = [GW_X0 + k * (GW_X1 + 0.6 - GW_X0) / 10 for k in range(11)]
    strips = [(8.9, GW_X0, GW_IN_Y)] + [(a, b, GW_Y1) for a, b in zip(xs, xs[1:])]
    for k, (a, b, yb) in enumerate(strips):
        yc = y0 + cuts[k % len(cuts)]
        for p0, p1 in ((y0, min(yc, yb)), (min(yc, yb), yb)):
            if p1 - p0 > 0.2:
                bx(g, "DarkLog", a + 0.03, b - 0.03, p0 + 0.03, p1 - 0.03, HP - 0.14, HP)
    for x0, x1 in ((GW_X0, GW_X0 + 0.6), (GW_X1 - 0.2, GW_X1 + 0.6)):
        bx(g, "Iron", x0, x1, y0 - 0.5, GW_Y1, zt, z0)
    y = y0 + 1.5
    while y < GW_Y1:
        bx(g, "Iron", GW_X0 + 0.6, GW_X1 - 0.2, y - 0.25, y + 0.25, zt + 0.2, z0)
        y += 3.0
    bx(g, "Iron", GW_X0, GW_X1 + 0.6, GW_Y1 - 0.5, GW_Y1, zt, z0)
    # 버팀대(탑 남면 위에서 둘째 띠보에서 다리 끝 · 가운데로) + 끝 가로 X
    base = (LEG, LEG + 0.4, GIRD[-2][1] - 0.4)
    for x, y in ((GW_X0 + 0.3, GW_Y1 - 0.3), (GW_X1 + 0.2, GW_Y1 - 0.3), (GW_X1 + 0.2, y0 + 8.0)):
        A.lattice_leg(g, base, (x, y, zt - 0.2), s=0.7)
    A.lattice_leg(g, (GW_X0 + 0.3, GW_Y1 - 0.3, zt - 0.2), (GW_X1 + 0.2, y0 + 8.0, zt - 0.2), s=0.45)
    bx(g, "IronLight", LEG - 0.9, LEG + 0.9, LEG + 0.3, LEG + 0.6, base[2] - 1.0, base[2] + 1.0)
    # 기둥: 바깥 줄(xo — 첫 기둥은 승강장 동남 모 기둥) + 끝 + 안쪽 들머리(곤돌라 앞 모가 깎여 틈이 넓은 자리)
    outer = [(xo, y0 + 6.0), (xo, y0 + 12.0), (xo, GW_Y1 - 0.35)]
    inner = [(9.2, GW_IN_Y - 0.3)]
    endp = [(GW_X0 + 0.3, GW_Y1 - 0.35)]
    for x, y in outer + inner + endp:
        tall = (x, y) in ((xo, y0 + 6.0), (xo, GW_Y1 - 0.35))
        h = 6.6 if tall else 3.8
        bx(g, "Iron", x - 0.3, x + 0.3, y - 0.3, y + 0.3, HP, HP + h)
        cbox(x - 0.3, x + 0.3, y - 0.3, y + 0.3, HP, HP + h)
        if tall:
            K.lantern(g, x, y, HP + h + 1.9, HP + h + 0.75)
            bx(g, "Iron", x - 0.45, x + 0.45, y - 0.45, y + 0.45, HP + h, HP + h + 0.25)
    ys = [YS + 0.1] + [p[1] for p in outer]
    for a, b in zip(ys, ys[1:]):
        A.rail_between(g, "y", xo, a + 0.3, b - 0.3, HP, h=3.4, gap=1.0, mat="Rail")
    A.rail_between(g, "y", 9.2, y0, GW_IN_Y - 0.6, HP, h=3.4, gap=1.0, mat="Rail")
    A.rail_between(g, "x", GW_Y1 - 0.35, GW_X0 + 0.6, xo - 0.3, HP, h=3.4, gap=1.0, mat="Rail")
    # 다리 바닥 놋쇠 끝 띠(곤돌라 쪽 가장자리 — 틈 0.7 표시)
    bx(g, "Brass", GW_X0, GW_X0 + 0.3, GW_IN_Y, GW_Y1, HP - 0.02, HP + 0.05)


# ================================================================== 5. 계류 머리(사각 트러스 · 도는 원통 머리 · 계류 팔) · 승강기 위 칸 · 기계 바닥
# 재질 덩이 삼각형 10000 밑으로: 가새 · 덧판 · 옆판은 같은 색(#3A3C42) 'Rail' 덩이에 넣는다(Iron · Rail 둘 다 1만 밑)
MDECK = HP + 9.4                 # 기계 바닥(그 밑은 곧은 칸 — 승강기 칸이 선다)
HLV = (HP + 10.0, HP + 18.0, HP + 23.5, HEAD_TOP)   # 머리 트러스 띠보 높이(HP+10 = 차양 지붕 밑 · 그 위로 가새)


def head_hw(z):
    """머리 트러스 다리 가운데 반폭(z): 몸통 다리 머리(GIRD 맨 위, LEG) → 꼭대기 HEAD_TOP 에서 HW_TOP"""
    zt = GIRD[-1][1]
    return LEG + (HW_TOP - LEG) * (max(z, zt) - zt) / (HEAD_TOP - zt)


def spire_hw(z):
    """등탑 다리 가운데 반폭(z): HEAD_TOP 에서 HW_TOP → SPIRE_TOP 에서 HW_SP"""
    return HW_TOP + (HW_SP - HW_TOP) * (z - HEAD_TOP) / (SPIRE_TOP - HEAD_TOP)


def _roof_cross(sx, sy, zsurf):
    """다리(sx, sy)가 차양 지붕 겉면을 지나는 높이 — zsurf(x, y) 와 다리 높이가 같아지는 곳(반으로 나눠 찾기)"""
    lo, hi = HP, HEAD_TOP
    for _ in range(40):
        z = (lo + hi) / 2
        w = head_hw(z)
        if z < zsurf(sx * w, sy * w):
            lo = z
        else:
            hi = z
    return (lo + hi) / 2


def head(g, zsurf=None):
    """2026-11-27 비평 비행선_1차 1번(배를 붙잡는 머리가 가는 기둥 하나 → 안테나·쇠꼬챙이로 읽힘): 몸통 다리 넷을 승강장 · 차양 지붕을 뚫고 올려
    폭 28 → 17(꼭대기 101)로 좁힌 사각 트러스 + 띠보 넷 + 지붕 위 두 칸 ʌ 가새 · 지붕 뚫는 자리 쇠 깃 →
    꼭대기 판 · 도는 고리(놋쇠 톱니 테 + 굴림 바퀴 여덟) · 원통 머리(지름 5 · 높이 6, 놋쇠 띠) · 위 갓 ·
    남쪽 계류 팔(굵은 상자 보) + 꼭대기 판 앞 모에서 받치는 팔 둘 + 머리 위에서 당기는 보 → 컵(입 = Q.CUP_Y · Q.CUP_Z 그대로).
    가운데 승강기 위 칸(HP..MDECK 쇠살 · 동쪽 트임)과 기계 바닥(감개 북 · 실린더 · 보일러). 그 위 등탑은 spire()"""
    zt = GIRD[-1][1]
    # 승강기 위 칸 기둥(승강로 기둥 그대로 HP → MDECK) + 기계 바닥 테 보
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx(g, "Iron", sx * SP - SPS / 2, sx * SP + SPS / 2, sy * SP - SPS / 2, sy * SP + SPS / 2, HP, MDECK)
    for s in (-1, 1):
        bx(g, "Iron", -SP, SP, s * SP - 0.22, s * SP + 0.22, MDECK - 0.45, MDECK)
        bx(g, "Iron", s * SP - 0.22, s * SP + 0.22, -SP + 0.25, SP - 0.25, MDECK - 0.45, MDECK - 0.02)
    # 머리 트러스 다리(몸통 다리 머리 → 꼭대기) + 승강장 안 충돌(사람 키 5 까지 한 칸) + 지붕 깃
    for sx in (-1, 1):
        for sy in (-1, 1):
            A.lattice_leg(g, (sx * LEG, sy * LEG, zt - 0.3), (sx * HW_TOP, sy * HW_TOP, HEAD_TOP + 0.2), s=1.2)
            for z0, z1 in ((HP, HP + 5.0), (HP + 5.0, HP + 9.0)):
                w = head_hw((z0 + z1) / 2)
                cbox(sx * w - 0.6, sx * w + 0.6, sy * w - 0.6, sy * w + 0.6, z0, z1)
            if zsurf:
                zc = _roof_cross(sx, sy, zsurf)
                w = head_hw(zc)
                bx(g, "Iron", sx * w - 1.0, sx * w + 1.0, sy * w - 1.0, sy * w + 1.0, zc - 0.7, zc + 0.45)
                bx(g, "Brass", sx * w - 1.1, sx * w + 1.1, sy * w - 1.1, sy * w + 1.1, zc + 0.45, zc + 0.7)
    for k, z in enumerate(HLV):
        w = head_hw(z)
        th = 0.7 if k == len(HLV) - 1 else 0.5
        for s in (-1, 1):
            bx(g, "Iron", -w + 0.25, w - 0.25, s * w - 0.3, s * w + 0.3, z - th, z)
            bx(g, "Iron", s * w - 0.3, s * w + 0.3, -w, w, z - th - 0.05, z + 0.01)
    for za, zb in zip(HLV[1:], HLV[2:]):
        wa, wb = head_hw(za), head_hw(zb)
        for face in range(4):
            sg = -1 if face in (0, 2) else 1
            for e in (-1, 1):
                p0, p1 = (e * (wa - 0.7), sg * wa, za + 0.1), (e * 0.4, sg * wb, zb - 0.6)
                if face >= 2:
                    p0, p1 = (p0[1], p0[0], p0[2]), (p1[1], p1[0], p1[2])
                A.lattice_leg(g, p0, p1, s=0.5, mat="Rail")
    # 아래 칸(승강기 칸이 서는 곳) 쇠살 — 북 · 서 · 남. 동쪽은 타는 곳(놋쇠 머리보)
    for face, (ax, sgn) in enumerate((("x", -1), ("x", 1), ("y", -1))):
        for k in range(-2, 3):
            K.wbox(g, "Rail", ax, sgn * SP, 0.2, k * 1.15 - 0.1, k * 1.15 + 0.1, HP, MDECK - 0.45)
        w = SP
        if ax == "x":
            bx(g, "Rail", -w, w, sgn * w - 0.12, sgn * w + 0.12, HP + 3.9, HP + 4.15)
            cbox(-SP, SP, sgn * SP - 0.3, sgn * SP + 0.3, HP, MDECK - 0.8)
        else:
            bx(g, "Rail", sgn * w - 0.12, sgn * w + 0.12, -w, w, HP + 3.9, HP + 4.15)
            cbox(sgn * SP - 0.3, sgn * SP + 0.3, -SP, SP, HP, MDECK - 0.8)
    # 기계 바닥(MDECK): 무늬판 · 감개 북(쇠 + 감긴 줄 띠) · 증기 실린더 둘 · 톱니 · 작은 구리 보일러 · 압력계 · 북에서 칸으로 내리는 줄
    md = MDECK
    w = SP
    bx(g, "Brass", w - 0.1, w + 0.35, -w, w, md - 0.9, md - 0.4)
    g["Brass"].hcyl(w + 0.45, 0.0, md - 1.5, 0.6, 0.2, axis="x", seg=12)
    g["Dial"].hcyl(w + 0.58, 0.0, md - 1.5, 0.47, 0.06, axis="x", seg=12)
    w = SP - 0.2
    bx(g, "IronLight", -w, w, -w, w, md, md + 0.3)
    for s in (-1, 1):
        bx(g, "IronLight", s * 1.6 - 0.3, s * 1.6 + 0.3, -0.5, 0.5, md + 0.3, md + 1.2)
    g["Iron"].hcyl(0.0, 0.0, md + 1.7, 0.75, 2.6, axis="x", seg=12)
    for k in (-0.75, 0.0, 0.75):
        g["CanvasDark"].hcyl(k, 0.0, md + 1.7, 0.85, 0.6, axis="x", seg=12)
    K.S.gear(g, "Brass", 1.55, 0.0, md + 1.7, 1.05, 16, 0.28, axis="x")
    for s in (-1, 1):
        g["Copper"].hcyl(-1.2, s * 1.3, md + 1.2, 0.42, 1.6, axis="y", seg=10)
        bx(g, "Iron", -1.7, -0.7, s * 1.3 - 0.9, s * 1.3 + 0.9, md + 0.3, md + 0.75)
    g["Copper"].cyl(1.2, -1.4, md + 0.3, 0.55, 0.55, 2.0, seg=10)
    g["Brass"].cyl(1.2, -1.4, md + 2.3, 0.62, 0.4, 0.35, seg=10)
    Q.gauge(g, 1.2, -1.95, md + 1.5, face_y=-1, r=0.32)
    A.lattice_leg(g, (0.0, -0.75, md + 1.0), (0.0, -0.75, md - 0.3), s=0.3, mat="Iron")
    # 꼭대기 판 · 도는 고리(놋쇠 톱니 테 + 굴림 바퀴) · 원통 머리 · 위 갓 · 굴대
    zd = HEAD_TOP + 0.35
    bx(g, "IronLight", -HW_TOP - 0.5, HW_TOP + 0.5, -HW_TOP - 0.5, HW_TOP + 0.5, HEAD_TOP - 0.05, zd)
    K.S.gear(g, "Brass", 0.0, 0.0, zd, 4.0, 28, 0.45, axis="z")                 # 톱니 테(판 위 0.225)
    for k in range(8):                                                           # 굴림 바퀴(고리 밑)
        a = 2 * math.pi * (k + 0.5) / 8
        g["Iron"].hcyl(3.15 * math.cos(a), 3.15 * math.sin(a), zd + 0.5, 0.24, 0.6, axis="x", seg=8, rz=a)
    K.S.ring(g, "Iron", 0.0, 0.0, zd + 0.78, 2.6, 3.7, 0.5, n=24)                 # 도는 고리
    K.S.banded_cyl(g, "Iron", 0.0, 0.0, zd + 0.2, TUR_R, 6.0, band="Brass", every=1.5, seg=16, cap=None)
    zh = zd + 6.2
    g["Brass"].cyl(0.0, 0.0, zh, TUR_R + 0.4, 1.6, 0.9, seg=16)
    g["Iron"].cyl(0.0, 0.0, zh + 0.9, 0.5, 0.35, 1.2, seg=8)
    # 계류 팔(남쪽 굵은 상자 보) + 받치는 팔 둘(꼭대기 판 앞 모 → 팔 끝) + 당기는 보(원통 위 → 팔 끝) · 컵
    zc = Q.CUP_Z
    ye = Q.CUP_Y - 1.3
    bx(g, "Iron", -0.65, 0.65, TUR_R - 0.3, ye, zc - 0.65, zc + 0.65)
    bx(g, "IronLight", -0.85, 0.85, ye - 0.4, ye, zc - 0.85, zc + 0.85)
    for e in (-1, 1):
        A.lattice_leg(g, (e * 3.6, HW_TOP + 0.2, zd + 0.1), (e * 0.55, ye - 0.3, zc - 0.55), s=0.6)
        bx(g, "Brass", e * 3.6 - 0.5, e * 3.6 + 0.5, HW_TOP - 0.3, HW_TOP + 0.5, zd, zd + 0.3)
    A.lattice_leg(g, (0.0, TUR_R - 0.4, zd + 6.6), (0.0, ye - 0.3, zc + 0.55), s=0.55)
    _cup(g, Q.CUP_Y, zc)


def spire(g):
    """2026-11-29 4차 12번(탑 1.5배, 꼭대기 130): 계류 컵 높이는 비행선이 정하므로(HP + 기낭 축) 머리 트러스를 원통 머리 위로 이어 올린 등탑 —
    다리 넷(반폭 8.5 → 3.2) · 띠보 셋 · ʌ 가새(첫 칸 남쪽은 계류 팔 · 당기는 보가 지나가 트임) · 꼭대기 판 ·
    등집(쇠 귀기둥 넷 · 빛 원통 + 놋쇠 테 · 지붕 판 · 놋쇠 갓) · 쇠 꼭지 · 붉은 경고등(꼭대기 약 130)"""
    for sx in (-1, 1):
        for sy in (-1, 1):
            A.lattice_leg(g, (sx * HW_TOP, sy * HW_TOP, HEAD_TOP - 0.2), (sx * HW_SP, sy * HW_SP, SPIRE_TOP + 0.2), s=0.9)
    lv = (HEAD_TOP, HEAD_TOP + 8.5, HEAD_TOP + 15.0, SPIRE_TOP)
    for z in lv[1:-1]:
        w = spire_hw(z)
        for s in (-1, 1):
            bx(g, "Iron", -w + 0.25, w - 0.25, s * w - 0.25, s * w + 0.25, z - 0.45, z)
            bx(g, "Iron", s * w - 0.25, s * w + 0.25, -w, w, z - 0.5, z + 0.01)
    for k, (za, zb) in enumerate(zip(lv, lv[1:])):
        wa, wb = spire_hw(za), spire_hw(zb)
        for face in range(4):
            if k == 0 and face == 1:
                continue
            sg = -1 if face in (0, 2) else 1
            for e in (-1, 1):
                p0, p1 = (e * (wa - 0.6), sg * wa, za + 0.4), (e * 0.35, sg * wb, zb - 0.5)
                if face >= 2:
                    p0, p1 = (p0[1], p0[0], p0[2]), (p1[1], p1[0], p1[2])
                A.lattice_leg(g, p0, p1, s=0.45, mat="Rail")
    z = SPIRE_TOP
    w = HW_SP + 0.5
    bx(g, "IronLight", -w, w, -w, w, z - 0.05, z + 0.35)
    z += 0.35
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx(g, "Iron", sx * 1.9 - 0.25, sx * 1.9 + 0.25, sy * 1.9 - 0.25, sy * 1.9 + 0.25, z, z + 3.0)
    g["Brass"].cyl(0.0, 0.0, z, 1.6, 1.6, 0.3, seg=12)
    g["Glow"].cyl(0.0, 0.0, z + 0.3, 1.3, 1.3, 2.4, seg=12)
    g["Brass"].cyl(0.0, 0.0, z + 2.7, 1.6, 1.6, 0.3, seg=12)
    g["LampPt"].box(0.0, 0.0, z + 1.5, 0.3, 0.3, 0.3)
    bx(g, "Iron", -2.3, 2.3, -2.3, 2.3, z + 3.0, z + 3.3)
    g["Brass"].cyl(0.0, 0.0, z + 3.3, 2.0, 0.45, 1.5, seg=12)
    g["Iron"].cyl(0.0, 0.0, z + 4.8, 0.35, 0.25, 1.2, seg=8)
    g["Core"].cyl(0.0, 0.0, z + 6.0, 0.5, 0.45, 0.7, seg=10)
    g["Brass"].cyl(0.0, 0.0, z + 6.7, 0.55, 0.2, 0.3, seg=10)


def _cup(g, y_mouth, zc):
    """계류 컵: +y 로 벌어진 놋쇠 나팔(입 반지름 1.5) + 쇠 목 테"""
    import bmesh
    from mathutils import Matrix
    m = Matrix.Translation((0.0, y_mouth - 0.6, zc)) @ Matrix.Rotation(-math.pi / 2, 4, "X")
    bmesh.ops.create_cone(g["Brass"].bm, cap_ends=True, cap_tris=False, segments=14, radius1=0.6, radius2=1.5, depth=1.2, matrix=m)
    g["Iron"].hcyl(0.0, y_mouth - 1.25, zc, 0.8, 0.3, axis="y", seg=12)


# ================================================================== 6. 1층 안살림(계단은 북서에서 서쪽으로 오른다 — 북·동 띠는 비움)
def ground_props(g):
    # 승강기 손잡이 받침(승강기 문 동쪽 · 놋쇠 기둥 · 큰 지레 · 계기는 문 쪽을 봄)
    x, y = 3.6, -4.2                                 # 승강로 북동 기둥에 붙임(정문 → 동쪽 띠 길 8 넘게)
    bx(g, "DarkLog", x - 0.6, x + 0.6, y - 0.6, y + 0.6, F0, F0 + 0.3)
    g["Brass"].cyl(x, y, F0 + 0.3, 0.35, 0.3, 3.0, seg=8)
    g["Iron"].hcyl(x, y, F0 + 3.6, 0.6, 0.6, axis="x", seg=12)
    g["Dial"].hcyl(x - 0.33, y, F0 + 3.6, 0.5, 0.06, axis="x", seg=12)
    Q.member(g, "Brass", (x, y, F0 + 3.3), (x, y - 0.7, F0 + 4.6), 0.18, 0.18)
    g["SignRed"].box(x, y - 0.75, F0 + 4.7, 0.36, 0.36, 0.36)
    cbox(x - 0.6, x + 0.6, y - 0.6, y + 0.6, F0, F0 + 4.4)
    # 기다리는 걸상(정문 동쪽, 북쪽 벽에 붙여 남쪽을 봄) + 매단 등(북동 쉼참 밑판에서)
    N.put(g, 10.1, -13.05, F0, 0.0, N.bench, 4.4)
    cbox(7.9, 12.3, -13.75, -12.35, F0, F0 + 1.75)
    K.lantern(g, 8.1, -8.1, F0 + 12.0 - 0.3, F0 + 9.2)
    # 동남 구석(동남 쉼참 밑): 손수레 위 궤짝
    N.put(g, 12.7, 11.4, F0, math.pi / 2, N.cart, 2.6, 1.6, 2.6, "Brass", "Wood")
    N.put(g, 12.7, 11.4, F0 + 2.6, math.pi / 2, N.trunk, 2.0, 1.2, 1.2)
    cbox(11.7, 13.7, 10.0, 12.8, F0, F0 + 4.4)
    # 남쪽 계단 밑(남쪽 첫 디딤 아래 — 머리 높이 4 라 사람이 서지 않는 자리): 받침 위 상자 둘 · 감은 밧줄 · 통
    N.put(g, -2.35, 5.6, F0, math.pi / 2, N.pallet, 2.6, 2.0)
    N.put(g, -2.35, 5.6, F0 + 0.45, math.pi / 2, N.crate, 2.2, 1.9, 1.9)
    N.put(g, -2.35, 5.6, F0 + 2.35, 0.3, N.crate, 1.6, 1.4, 1.3)
    cbox(-3.4, -1.3, 4.3, 6.9, F0, F0 + 3.65)
    K.S.ring(g, "CanvasDark", -2.4, 8.7, F0, 0.25, 0.85, 0.32, n=12)
    K.S.ring(g, "CanvasDark", -2.4, 8.7, F0 + 0.32, 0.3, 0.8, 0.3, n=12)
    N.put(g, -2.4, 11.8, F0, 0.4, N.barrel, 0.85, 2.3)
    cbox(-3.3, -1.5, 10.9, 12.7, F0, F0 + 2.3)


def build(g):
    frame(g)
    splay(g)
    ground_walls(g)
    shaft(g)
    stairs(g)
    zsurf = platform(g)
    gangway(g)
    head(g, zsurf)
    spire(g)
    ground_props(g)


INFO = {
    "variant": VARIANT,
    "floor": F0,
    "deck": HP,
    "moor": (0.0, Q.SHIP_Y, HP),                  # 비행선 원점 자리(블렌더, 돌림 없음)
    "cup": (0.0, Q.CUP_Y, Q.CUP_Z),
    "gangway_end": ((GW_X0 + GW_X1) / 2, GW_Y1, HP),
    "lift": (LIFT_BOTTOM, LIFT_TOP),
    # playcheck · audit(2026-11-29): 1층 = 문 밖 → 승강기 앞(free) · 계단 입구 / 승강장 = 승강기 문 → 계단 도착 · 다리 끝
    "inside": (-LEG + 0.15, LEG - 0.15, -LEG - 6.0, LEG - 0.15),
    "walk": ((0.0, -LEG - 3.0), (0.0, -6.5)),
    "voids": [(-SI, SI, -SI, SI)],                # 승강로(칸 자리)
    "free": (-3.0, 3.0, -9.5, -3.6),
    "targets": [("계단 입구", (-8.1, -6.0), F0, 3.0), ("계단 도착", (8.1, 8.1), HP, 3.0),
                ("다리 끝", ((GW_X0 + GW_X1) / 2, GW_Y1 - 2.5), HP, 3.0)],
    "floors": [{"name": "승강장", "floor": HP, "inside": (PX0, PX1, PY0, GW_Y1), "walk": ((10.0, 0.0), (-18.5, -6.0)),
                "free": (-20.5, -16.5, -8.0, -4.0),
                "voids": list(HOLE) + [(-SI, SI, -SI, SI), (-9.0, 9.0, Q.SHIP_Y - 24.0, Q.SHIP_Y + 24.0)]}],
}
