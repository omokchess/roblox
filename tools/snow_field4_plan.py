# -*- coding: utf-8 -*-
"""
snow_field4_plan.py — 2026-12-05 기획(지형). 설원 필드 4판: 마을 3판 지형 양식(층층 바위 판 + 가장자리 돌 겹)을 필드 전체로.
사용자(2026-12-05): "지금 마을 지형 이걸 설원 맵 전체로 확장시켜줘. 동시에 이렇게 잘린 것도 수정 해주고."
5판(2026-12-07) 사용자: "한쪽으로 뻗대있는 것들 다 수정 때리고, 나무 밀도 2배정도 높여보자." · "밀도도 다 너무 제각각이야. 내가 준 부분 밀도만큼
  전부 다 밀도를 채워줘." (사진 회사/설원4_피드백/뻗댐_고칠것.png · 밀도_기준.png)
규칙: 높낮이 차는 비탈·쐐기·반듯한 계단 띠 없이 불규칙 바위 판 겹(한 단 ≤ 6) · 작은 언덕은 큰 언덕(벼랑·고원 벽)에 붙어 그쪽으로 오른다 ·
  층층 덩어리는 사방으로 고르게 물러나며 오른다(한쪽만 긴 치마·가는 띠·외톨이 조각 금지) · 곡선 없음 · 땅은 파지 않고 얹기만 ·
  산 자리는 손 표 · 길 폭 10 이상, 길·굴 입구·문 안 막음 · 판 폭·돌 크기는 어디나 같다(기준 사진 동네).

짓는 법
  1) 판 높이 = 세 겹.
     A 벽 겹: 구역 벽 위·마을(언덕 포함)·바닷가 벼랑 윗면에서 낮은 쪽으로 W_A 마다 STEP 씩 내려가는 바위 판.
     B 산 겹: 산 자리 = 손 표(필드 3판 SHAPES + MASSIF_ADD)의 바깥 상자(발자국)와 꼭대기 높이. 발자국 안은 드러난 가장자리(맨 땅·길·바다 쪽)에서
        W_E 마다 한 단씩 사방 같은 폭으로 오르고 꼭대기 높이에서 멈춘다(4판의 한쪽에 붙은 층 상자 → 한쪽만 긴 치마, 5판에서 버림).
     C 깎기: 길(계단 높이)·금지 구역·나무 잎 밑·문 자리에서 위로 W_C 마다 STEP 씩 올라가는 상한.
     판 높이 = max(땅, min(max(A, B), C)). 판 가장자리 줄은 손 무늬(JIT_*: 칸 폭·밀림 손 표)로 엇갈려 반듯한 띠가 되지 않는다.
     뻗댐 고치기(안 바뀔 때까지): ⑩ 폭 FINGER_W 아래 손가락·띠는 회색조 열기로 깎고, ⑨ 바로 위 단에서 TREAD_MAX 넘게 먼 치마는 한 단 내린다.
  2) 판 → 같은 높이·같은 땅 직사각형 → 바위 몸 + 윗면 눈(Snow_Town3 rockSnow 와 같게).
  3) 드러난 판 가장자리 전부 돌 겹(snow_plan4.STONE_T 손 차례, 배율 STONE_SC 하나). 발치 줄은 눈 없는 바위(1 부품). ⑪ 외톨이 돌은 뺀다.
  4) 길이 단을 넘는 곳은 계단(한 단 ≤ 1, 디딤 2.5) — 길 둘레 판은 계단 높이에서 다시 STEP 씩 올라간다.
  5) 나무 손 표 TREES_ADD(옛 185 그루와 같은 ForestKit 틀) — 빌더가 Field4.나무 에 놓는다.
옛 Rocks(Surface.R_설원3.Rocks, 1185 부품 — 2026-10-09 단 사이 바위 띠): 지운다(이 판이 그 자리를 다 덮는다). Studio 에선 ServerStorage.Snow_Field4_Backup 으로 옮기기만.
돌리기: python tools/snow_field4_plan.py → tools/Snow_Field4_data.luau · tools/Snow_Field4.luau 자료 칸 · tools/snow_field4_plan.png
"""
import contextlib
import io
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
with contextlib.redirect_stdout(io.StringIO()):
    import snow_field3_plan as F3  # noqa: E402
import snow_plan4 as P4  # noqa: E402
from snow_field3_plan import (GX0, GZ0, NX, NZ, K_SEA, K_GROUND, K_ICE, K_TOWN, K_CLIFF, K_OLD, K_KEEP,  # noqa: E402
                              span, disc_mask, rot_rect_mask, NOGO_WHY, PATHS, GATES)

STEP = 5.0            # 판 한 단(규칙: ≤ 6)
RISE_MAX = 6.0
BURY = 0.5
MIN_PLATE = 0.8       # 이보다 낮은 판은 놓지 않는다(땅 그대로)
# 5판(2026-12-07): 판 폭·돌 크기는 어디나 사용자 기준 사진 동네(4판 마을 가까운 띠)와 같다 — 멀수록 넓어지던 띠(BANDS)는 없앰
W_A, W_E, W_B, W_C = 10, 10, 10, 5   # 판 한 단 폭: 벽 겹 · 산 가장자리 계단 · 산 꼭대기 상한 원뿔 · 깎기(길·나무 둘레)
STONE_SC = 2.5        # 돌 배율(기준 사진 동네)
PART_CAP = 60000      # 새 부품 상한(총괄 2026-12-07) — 돌은 길에서 가까운 것부터 이 안에서 채운다(다 들어가야 정상)
# 뻗댐 판정(⑨ 치마 · ⑩ 띠 · ⑪ 외톨이 조각) — 자동으로 고치고 검사에서 0 이어야 한다
TREAD_MAX = 24        # ⑨ 꼭대기가 아닌 판 칸은 바로 위 단에서 이 안(같은 높이 이상으로 이어 재는 거리) — 넘으면 한쪽만 긴 치마
FINGER_W = 9          # ⑩ 어느 높이에서든 이 폭 아래로 가늘게 내민 판(손가락·띠·외가닥 꼭대기)은 없앤다(회색조 열기)
LONE_AREA = 400       # ⑪ 판·벽·마을에 안 닿은 솟은 덩어리(판+돌)가 이 넓이 아래면 외톨이 조각
CAP_BLOCK = (8, 4)    # 깎기 상한을 이 칸(길 · 그 밖)으로 묶는다 — 비스듬한 길 가가 1 스터드 톱니 판이 되지 않게
A_DROP = 0.15         # 벽 겹 판은 출처(마을 바위·벼랑·높은 땅)보다 이만큼 낮게 — 이웃 눈 판 윗면과 같은 평면이 안 되게
OLD_ROCKS = ("Surface.R_설원3.Rocks", 1185, "지운다 — ServerStorage.Snow_Field4_Backup 으로 옮김(이 판이 같은 자리를 덮는다)")

# 판 가장자리 엇갈림 손 무늬(벽을 따라 도는 기둥): 기둥 폭 차례(x 로 · z 로) · 기둥마다 판 줄 밀림(판 폭 비) 차례 · 판 폭 곱 차례.
#   벽이 동서로 달리면(판이 남북으로 내려가면) x 기둥, 남북 벽이면 z 기둥을 쓴다 — 기둥마다 판 끝 줄이 엇갈린다(반듯한 띠 금지).
JIT_XW = (72, 48, 96, 60, 84, 44, 108, 64, 56, 88, 76, 48, 100, 60)    # 4 의 배수(판 칸 CELL 에 맞춤)
JIT_ZW = (56, 76, 48, 88, 64, 52, 84, 60, 100, 48, 72, 60)
JIT_PH = (0.05, 0.42, 0.18, 0.66, 0.30, 0.55, 0.10, 0.48, 0.24, 0.62, 0.36, 0.0, 0.52, 0.14)
JIT_MUL = (1.0, 1.25, 0.85, 1.15, 0.9, 1.3, 0.95, 1.1, 0.8, 1.2, 1.05, 0.88)
# 산 본보기(손): 필드 3판 SHAPES 의 줄(자리·돌림·거울·배율)은 그대로 두고 상자만 넓은 판 몇 장으로 바꾼다.
#   (x0, z0, x1, z1 — 본보기 바깥 상자에 대한 비율, z 0 = 뒤(높은 쪽), 높이). 판 사이 단 ≤ 5. 뒤가 가파르고(B 원뿔이 좁은 판으로 메움) 앞이 넓다.
#   5판: 층 상자들이 뒤·한쪽에 붙어 있어 한쪽만 긴 치마가 됐다 → 이제 첫 줄(바깥 상자 = 발자국)과 가장 큰 높이(꼭대기)만 쓴다. 층은 terrain() 의 E 가 사방 고르게.
MASSIF_T = {
    20: [(0, 0, 1, 1, 4), (0.02, 0, 0.96, 0.78, 8.5), (0.08, 0, 0.86, 0.58, 13), (0.66, 0.04, 0.98, 0.52, 12), (0.2, 0, 0.74, 0.42, 17.5),
         (0.28, 0, 0.62, 0.26, 22), (0.36, 0, 0.52, 0.12, 26)],
    21: [(0, 0, 1, 1, 4), (0.03, 0.1, 0.97, 0.9, 8.5), (0.08, 0.2, 0.62, 0.76, 13), (0.46, 0.16, 0.93, 0.7, 12.5), (0.14, 0.27, 0.45, 0.63, 17.5),
         (0.55, 0.24, 0.86, 0.6, 16.5), (0.21, 0.34, 0.37, 0.56, 22)],
    22: [(0, 0, 1, 1, 5), (0.06, 0.05, 0.93, 0.9, 10), (0.14, 0.1, 0.82, 0.76, 15), (0.2, 0.14, 0.72, 0.64, 20), (0.27, 0.19, 0.64, 0.54, 25),
         (0.33, 0.23, 0.58, 0.47, 30), (0.37, 0.27, 0.53, 0.42, 35), (0.4, 0.3, 0.5, 0.39, 40)],
    23: [(0, 0, 1, 1, 3.5), (0, 0, 1, 0.72, 8), (0, 0, 0.52, 0.5, 12.5), (0.55, 0, 1, 0.6, 11.5), (0.05, 0, 0.4, 0.3, 17), (0.6, 0, 0.94, 0.36, 16),
         (0.13, 0, 0.3, 0.14, 21)],
    24: [(0, 0, 1, 1, 3.5), (0, 0, 1, 0.7, 8), (0, 0, 0.66, 0.48, 12.5), (0.7, 0, 1, 0.4, 11.5), (0, 0, 0.38, 0.3, 17), (0, 0, 0.2, 0.16, 21.5)],
    25: [(0, 0, 1, 1, 3), (0.05, 0.06, 0.7, 0.8, 7), (0.1, 0.1, 0.46, 0.5, 11), (0.72, 0.2, 0.94, 0.7, 6.5)],
    3: [(0, 0, 1, 1, 4), (0.05, 0, 0.9, 0.75, 8.5), (0.12, 0, 0.7, 0.5, 13), (0.2, 0, 0.55, 0.28, 17.5)],
    7: [(0, 0, 1, 1, 4.5), (0.04, 0, 0.94, 0.8, 9), (0.1, 0, 0.82, 0.62, 13.5), (0.2, 0, 0.7, 0.45, 18), (0.28, 0, 0.58, 0.3, 22.5), (0.34, 0, 0.5, 0.16, 27)],
    9: [(0, 0, 1, 1, 3), (0.04, 0.05, 0.62, 0.7, 7.5), (0.55, 0.1, 0.96, 0.85, 6.5), (0.1, 0.1, 0.42, 0.45, 12), (0.66, 0.2, 0.9, 0.6, 11),
        (0.16, 0.14, 0.32, 0.3, 16)],
    5: [(0, 0, 1, 1, 3.5), (0.1, 0.1, 0.75, 0.7, 7)],
    8: [(0, 0, 1, 1, 3.5), (0.15, 0, 0.85, 0.7, 8)],
    2: [(0, 0, 1, 1, 4), (0, 0, 0.7, 0.6, 8.5)],
}


# 4판에서 더한 산(손): 필드 3판 표가 비워 둔 넓은 눈밭(한 변 80 넘는 맨 눈)에. 줄 형식은 3판 SHAPES 와 같다(본보기, 북서 귀 x, z, 돌림, 거울, 배율, 들어올림).
#   뒤(높은 쪽)를 가까운 높은 벽·단 쪽으로 두어 '큰 쪽으로 오르는' 언덕이 되게 했다.
MASSIF_ADD = [
    # 마을 남쪽 눈밭(남서 필드 19.8) — 마을 남벽 판 발치에 붙은 등성이 다섯(뒤 = 북, 마을 쪽)
    (20, -5420, -3500, 0, 0, 1.1, 0), (9, -5230, -3500, 0, 1, 1.4, 0), (7, -5050, -3500, 0, 0, 1.6, 0), (20, -4900, -3500, 0, 1, 1.0, 0),
    (3, -4720, -3500, 0, 0, 2.6, 0),
    # 북쪽 들(31.8) — 북쪽 바닷가·북동 벽·보스룸 벽 쪽
    (24, -3990, -4383, 0, 0, 1.0, 0), (20, -3960, -4300, 90, 0, 1.0, 0), (9, -4200, -4180, 0, 1, 1.0, 0), (7, -4500, -4110, 270, 0, 1.2, 0),
    (21, -4420, -3870, 180, 0, 0.8, 0), (20, -4180, -3900, 180, 1, 0.9, 0),
    # 보스룸 남벽 아래(남서 필드) — 판 발치에서 남쪽 바닷길 쪽으로 내민 등성이 셋(뒤 = 북)
    (9, -4440, -2965, 0, 0, 1.0, 0), (20, -4240, -2965, 0, 1, 0.75, 0), (3, -4050, -2965, 0, 0, 2.2, 0),
    # 보스룸 동쪽(호수 동쪽 바위 뒤 ~ 북동 벽) · 서쪽(호수 서길 서쪽)
    (21, -3700, -3560, 90, 0, 0.85, 0), (9, -3700, -3330, 90, 1, 1.0, 0), (20, -4430, -3440, 270, 0, 0.8, 0),
    # 마을 남쪽 눈밭 둘째 줄 — 첫 줄 발치에 붙어 남쪽으로 한 단씩 내려오는 낮은 등성이(뒤 = 북), 가운데 큰 언덕 둘
    (24, -5400, -3396, 0, 0, 0.9, 0), (9, -5236, -3404, 0, 0, 0.9, 0), (3, -5124, -3410, 0, 1, 1.6, 0), (25, -4996, -3392, 0, 0, 1.2, 0),
    (24, -4884, -3392, 0, 1, 0.8, 0), (9, -4724, -3408, 0, 1, 0.8, 0),
    (9, -5300, -3320, 0, 1, 1.0, 0), (9, -4980, -3312, 90, 0, 1.0, 0),
    # 보스룸 남쪽 들 · 남서 갈림길 · 호수 북동 · 북쪽 들 가운데
    (9, -3900, -2960, 0, 0, 1.0, 0), (3, -3780, -2950, 0, 1, 1.6, 0), (25, -4660, -3120, 90, 0, 1.0, 0), (3, -4600, -3000, 0, 0, 1.5, 0),
    (25, -3860, -3770, 0, 0, 1.0, 0), (9, -3990, -3930, 0, 0, 0.9, 0), (3, -3900, -4150, 90, 0, 1.6, 0),
]


def massif_rows():
    return [r for _, r in F3.all_rows()] + MASSIF_ADD


# 5판 나무(손 표, 2026-12-07 "나무 밀도 2배"): 필드 3판 나무(snow_field_plan.TREES 185 — ForestKit Pine_A·Pine_B·Birch_A 잎만 눈색)와
#   같은 틀만 복제한다(새 양식 금지). 옛 나무 무리마다 그 무리 수만큼 곁(9~30)에 더 심어 무리를 두 배로 — 틀·배율은 그 무리 것에서 고름.
#   자리 조건: 걷는 맨 눈(판·돌 밖, 같은 구역 높이), 길 가장자리 5·문 앞 6·금지 구역 밖, 밑동 둘레 7.5 맨 눈, 잎 아래(12·배율) 판이 6·배율 아래,
#   이웃 나무와 (3.5 + 2.6·배율) 평균 + 1.5 넘게. 무리에 못 넣은 1 그루는 넓은 맨 눈 새 무리. (틀, x, z, 돌림, 배율)
TREES_ADD = [
    ("Pine_B", -5363.2, -3310.2, 55, 1.61), ("Pine_A", -5335.9, -2948.5, 50, 1.45), ("Pine_A", -5330.3, -2960.7, 95, 1.29), ("Pine_A", -5306.4, -2944.4, 345, 1.58),
    ("Pine_B", -5289.2, -2937.3, 100, 1.42), ("Pine_B", -5340.2, -2974.8, 130, 1.29), ("Pine_A", -5298.3, -3238.9, 190, 1.39), ("Pine_A", -5242.7, -3211.6, 345, 0.80),
    ("Pine_A", -5265.2, -3215.3, 210, 1.80), ("Pine_B", -5292.4, -3216.2, 145, 1.36), ("Pine_A", -5247.6, -3199.3, 85, 0.80), ("Pine_A", -5259.3, -3198.8, 210, 1.33),
    ("Pine_A", -5290.9, -3245.3, 325, 1.36), ("Pine_A", -5269.2, -3224.9, 345, 1.00), ("Pine_A", -5115.2, -2672.7, 165, 1.25), ("Pine_B", -5116.2, -2681.3, 155, 1.36),
    ("Pine_A", -5102.6, -2700.7, 285, 1.09), ("Pine_B", -5144.7, -2732.5, 205, 1.17), ("Pine_A", -5168.1, -2738.6, 150, 1.02), ("Pine_A", -5115.1, -2726.0, 130, 1.04),
    ("Birch_A", -5136.2, -2707.0, 100, 0.80), ("Pine_B", -5149.1, -2665.7, 95, 1.18), ("Pine_A", -5160.3, -2732.6, 200, 0.91), ("Pine_B", -5185.0, -2664.8, 60, 1.16),
    ("Pine_B", -5171.3, -2694.0, 100, 1.25), ("Pine_A", -5124.3, -2664.1, 300, 1.39), ("Birch_A", -5007.0, -2468.8, 215, 1.20), ("Pine_A", -4992.6, -3300.3, 240, 1.71),
    ("Pine_A", -4999.6, -3259.3, 40, 1.17), ("Pine_A", -4992.7, -3289.0, 285, 0.80), ("Pine_A", -5014.8, -3288.7, 65, 1.52), ("Pine_A", -4943.5, -3014.6, 60, 1.24),
    ("Pine_B", -4987.7, -3046.9, 235, 1.39), ("Pine_B", -4984.2, -3064.4, 255, 1.26), ("Pine_A", -4945.2, -3067.0, 20, 1.13), ("Pine_B", -4710.7, -2516.2, 115, 0.80),
    ("Pine_A", -4698.7, -2516.1, 220, 1.63), ("Pine_B", -4698.2, -2465.0, 90, 1.55), ("Pine_B", -4686.7, -2516.4, 315, 0.80), ("Pine_A", -4706.7, -3269.5, 225, 1.27),
    ("Pine_A", -4679.5, -3283.4, 340, 1.73), ("Pine_A", -4689.4, -3298.8, 195, 1.30), ("Pine_B", -4675.2, -2999.0, 260, 0.95), ("Pine_A", -4699.3, -3017.4, 155, 1.17),
    ("Pine_A", -4660.9, -3040.0, 310, 1.40), ("Pine_A", -4711.7, -3016.4, 245, 0.85), ("Pine_B", -4571.0, -2659.0, 25, 1.13), ("Birch_A", -4449.6, -2874.2, 250, 0.99),
    ("Pine_A", -4474.9, -2848.0, 350, 1.10), ("Pine_A", -4492.2, -2882.1, 35, 1.03), ("Birch_A", -4462.6, -2891.1, 205, 0.93), ("Pine_B", -4459.0, -2884.0, 150, 0.80),
    ("Birch_A", -4402.2, -3130.0, 10, 1.09), ("Pine_B", -4423.5, -3121.6, 55, 0.92), ("Pine_A", -4388.0, -3115.2, 15, 1.46), ("Pine_B", -4356.4, -4275.8, 340, 1.76),
    ("Pine_A", -4349.8, -3131.1, 305, 1.72), ("Pine_B", -4376.9, -3741.8, 105, 1.36), ("Pine_B", -4339.6, -3765.7, 305, 1.15), ("Pine_B", -4386.6, -3757.3, 210, 1.24),
    ("Pine_B", -4349.8, -4325.7, 40, 1.17), ("Pine_A", -4327.9, -4327.4, 185, 1.17), ("Pine_A", -4320.6, -4318.0, 20, 1.14), ("Pine_A", -4337.2, -3930.1, 255, 1.42),
    ("Pine_B", -4320.6, -3889.6, 170, 1.38), ("Pine_A", -4327.5, -3960.0, 50, 1.36), ("Pine_A", -4307.4, -3921.6, 220, 1.32), ("Pine_A", -4307.0, -4068.6, 330, 0.83),
    ("Pine_A", -4316.8, -4158.6, 350, 1.17), ("Pine_A", -4328.9, -4156.9, 260, 1.39), ("Pine_A", -4337.1, -4130.8, 45, 1.40), ("Pine_A", -4333.7, -4073.9, 135, 1.10),
    ("Pine_A", -4336.7, -4147.6, 285, 1.17), ("Pine_A", -4342.8, -4142.3, 115, 1.09), ("Pine_B", -4270.2, -2551.3, 350, 1.38), ("Pine_B", -4290.0, -2547.5, 40, 1.15),
    ("Pine_A", -4292.1, -2519.5, 220, 0.99), ("Pine_A", -4297.4, -2507.3, 15, 1.13), ("Pine_B", -4308.9, -2553.8, 310, 1.30), ("Pine_B", -4258.0, -3364.2, 155, 1.26),
    ("Pine_A", -4228.3, -3471.3, 230, 1.51), ("Pine_A", -4256.9, -4018.8, 200, 1.32), ("Pine_A", -4207.9, -3291.3, 300, 1.64), ("Pine_B", -4207.0, -2748.9, 175, 1.53),
    ("Pine_B", -4234.8, -3911.1, 170, 1.31), ("Pine_B", -4208.2, -3914.6, 325, 1.34), ("Pine_B", -4216.3, -3883.9, 205, 1.30), ("Pine_B", -4207.0, -3891.8, 55, 0.80),
    ("Birch_A", -4168.3, -3256.3, 320, 1.43), ("Pine_A", -4172.8, -3067.8, 15, 1.80), ("Pine_A", -4143.2, -3058.1, 155, 1.80), ("Pine_A", -4145.1, -3075.4, 240, 0.80),
    ("Pine_B", -4100.0, -3197.5, 50, 1.60), ("Pine_A", -4037.3, -4117.8, 65, 1.42), ("Pine_A", -3985.8, -3202.6, 200, 1.64), ("Pine_B", -4004.9, -2752.3, 125, 1.07),
    ("Pine_A", -4029.4, -2750.2, 5, 1.43), ("Pine_A", -4015.8, -2706.6, 305, 1.80), ("Pine_B", -4019.3, -2724.7, 250, 0.93), ("Pine_B", -3978.9, -2726.6, 240, 0.99),
    ("Pine_A", -3938.6, -3241.6, 15, 1.34), ("Pine_B", -3917.3, -4309.3, 5, 1.33), ("Pine_B", -3923.3, -4316.9, 245, 1.10), ("Pine_B", -3870.1, -4313.2, 350, 1.36),
    ("Pine_B", -3877.2, -4308.6, 145, 1.03), ("Pine_B", -3869.3, -3554.6, 205, 1.39), ("Pine_B", -3834.7, -3948.6, 285, 1.45), ("Pine_A", -3853.0, -2485.4, 20, 1.30),
    ("Pine_A", -3822.2, -3490.9, 280, 1.35), ("Pine_B", -3837.3, -3339.3, 170, 1.62), ("Pine_A", -3782.9, -3103.9, 180, 0.97), ("Pine_B", -3774.8, -3146.7, 275, 0.81),
    ("Pine_B", -3764.0, -3137.2, 295, 0.80), ("Pine_B", -3728.0, -2834.7, 165, 1.10), ("Pine_B", -3702.4, -2871.5, 165, 1.07), ("Pine_B", -3716.9, -2855.1, 180, 1.40),
    ("Pine_B", -3754.2, -2868.6, 125, 0.85), ("Pine_A", -3726.6, -4011.6, 115, 1.57), ("Pine_B", -3691.9, -2515.9, 175, 0.91), ("Pine_A", -3680.0, -2542.6, 230, 1.45),
    ("Pine_A", -3699.8, -2501.8, 175, 1.54), ("Birch_A", -3686.1, -2681.4, 170, 1.20), ("Pine_A", -3662.5, -3598.5, 165, 1.77), ("Pine_B", -3691.6, -3581.5, 300, 0.91),
    ("Pine_A", -3642.7, -3571.3, 110, 1.80), ("Birch_A", -3551.8, -4208.8, 165, 0.89), ("Pine_B", -3543.9, -4217.7, 270, 0.94), ("Pine_B", -3581.6, -4193.7, 165, 0.89),
    ("Pine_A", -3542.2, -4209.4, 160, 1.09), ("Pine_B", -3532.6, -4217.1, 95, 1.06), ("Pine_B", -3516.2, -4186.5, 345, 1.68), ("Pine_B", -3533.5, -2932.8, 165, 1.66),
    ("Pine_A", -3493.5, -2917.2, 230, 0.80), ("Pine_A", -3534.2, -2947.8, 190, 1.02), ("Pine_A", -3486.6, -2936.7, 90, 0.95), ("Pine_A", -3468.2, -3248.8, 185, 1.06),
    ("Pine_A", -3504.6, -3264.3, 340, 1.21), ("Pine_A", -3477.1, -3252.3, 225, 1.14), ("Pine_A", -3436.3, -3557.4, 180, 1.28), ("Birch_A", -3451.7, -3548.8, 140, 1.30),
    ("Birch_A", -3425.4, -3548.7, 70, 1.38), ("Birch_A", -3423.6, -3539.9, 70, 1.06), ("Birch_A", -3465.7, -3554.0, 90, 0.83), ("Pine_A", -3401.5, -3769.6, 255, 1.32),
    ("Pine_A", -3320.8, -2771.2, 220, 1.01), ("Pine_A", -3275.8, -2768.5, 60, 1.39), ("Pine_B", -3300.3, -2771.0, 300, 1.32), ("Pine_A", -3288.3, -2749.1, 305, 1.26),
    ("Pine_B", -3333.7, -2737.0, 240, 0.99), ("Pine_A", -3348.0, -4092.7, 80, 1.16), ("Pine_A", -3312.9, -4104.9, 140, 1.54), ("Pine_A", -3323.7, -4142.1, 85, 1.77),
    ("Pine_B", -3260.7, -3036.4, 20, 1.80), ("Pine_B", -3213.2, -3213.6, 220, 1.02), ("Pine_B", -3214.7, -3221.3, 325, 0.80), ("Pine_B", -3196.3, -3209.6, 310, 1.09),
    ("Pine_B", -3111.0, -2627.7, 180, 1.70), ("Pine_A", -3123.3, -2631.5, 25, 1.55), ("Pine_B", -3113.4, -2586.5, 355, 1.14), ("Pine_B", -3127.6, -3611.0, 60, 1.20),
    ("Pine_A", -3124.6, -3572.1, 200, 1.45), ("Pine_B", -3097.7, -3655.3, 300, 1.63), ("Pine_B", -3089.5, -3575.4, 85, 1.06), ("Pine_B", -3112.5, -3645.9, 230, 1.12),
    ("Pine_A", -3089.4, -3651.0, 105, 0.99), ("Pine_B", -3083.1, -3640.3, 300, 1.09), ("Pine_B", -3086.3, -3591.8, 200, 1.21), ("Pine_B", -3095.2, -3641.2, 210, 1.05),
    ("Pine_B", -3110.1, -3555.0, 225, 0.94), ("Pine_A", -3064.1, -3556.3, 25, 0.80), ("Pine_A", -3009.1, -3031.1, 145, 1.44), ("Pine_B", -2956.8, -3078.0, 225, 0.80),
    ("Pine_A", -2925.5, -3059.8, 150, 1.39), ("Pine_B", -2956.7, -3029.1, 120, 1.80), ("Pine_B", -2976.0, -3039.6, 140, 1.20), ("Pine_B", -2941.8, -3039.9, 100, 0.80),
    ("Pine_A", -2911.6, -2925.4, 210, 1.70), ("Pine_A", -2901.1, -2917.7, 235, 0.90), ("Pine_A", -2898.5, -2932.8, 325, 1.03), ("Pine_A", -2864.3, -2899.6, 220, 0.98),
    ("Pine_B", -2888.9, -4071.4, 190, 1.11), ("Pine_B", -2878.1, -4100.5, 75, 1.71), ("Pine_A", -2811.3, -3174.8, 0, 1.61), ("Pine_B", -2792.1, -3881.8, 255, 1.32),
    ("Pine_B", -2971.8, -3630.2, 300, 1.17),
]


def tree_list():
    """필드 나무 전부(옛 185 + 5판 손 표) → [(틀, x, z, 배율)]"""
    return F3.tree_list() + [(k, x, z, sc) for k, x, z, yaw, sc in TREES_ADD]


def massif_boxes(row):
    """필드 3판 놓기 줄 → 새 본보기 상자 [(x0, x1, z0, z1, 땅 위 높이)] — 바깥 상자는 3판 본보기(돌림·거울·배율)와 같다"""
    k, x, z, rot, mir, sc, lift = row
    T = F3.T[k]
    W, D = max(b[0] + b[2] for b in T), max(b[1] + b[3] for b in T)
    hs = min(1.2, max(0.8, sc))                 # 판 사이 단 5 × 1.2 = 6 이하
    out = []
    for fx0, fz0, fx1, fz1, h in MASSIF_T[k]:
        x0, x1, z0, z1 = fx0 * W * sc, fx1 * W * sc, fz0 * D * sc, fz1 * D * sc
        if mir:
            x0, x1 = W * sc - x1, W * sc - x0
        for _ in range((rot // 90) % 4):
            x0, x1, z0, z1 = -z1, -z0, x0, x1
        out.append([x0, x1, z0, z1, h * hs])
    mx, mz = min(b[0] for b in out), min(b[2] for b in out)
    def snap(v):
        return round(v / 4) * 4
    return [(snap(x + b[0] - mx), snap(x + b[1] - mx), snap(z + b[2] - mz), snap(z + b[3] - mz), round(b[4] * 2) / 2) for b in out]


def blocks(widths, n):
    idx = np.empty(n, np.int32)
    s = k = 0
    while s < n:
        w = widths[k % len(widths)]
        idx[s:s + w] = k
        s, k = s + w, k + 1
    return idx


def jit_cols(T, a, b, scale):
    """벽 따라 도는 기둥 밀림: 무늬 칸(x 기둥 × z 기둥)마다 T 가 z 로 더 빨리 변하면(벽이 동서) x 기둥 값, 아니면 z 기둥 값.
    고르기는 칸 단위(칸 안 다수결) — 칸 안에서 대각선 톱니가 생기지 않게"""
    bx, bz = blocks(JIT_XW, NX), blocks(JIT_ZW, NZ)
    ph = np.array(JIT_PH, np.float32) * np.float32(scale)
    gx = np.abs(np.roll(T, -2, 1) - np.roll(T, 2, 1))
    gz = np.abs(np.roll(T, -2, 0) - np.roll(T, 2, 0))
    d = (gz >= gx).astype(np.float32) - 0.5
    sx = np.flatnonzero(np.diff(np.r_[-1, bx]))
    sz = np.flatnonzero(np.diff(np.r_[-1, bz]))
    vote = np.add.reduceat(np.add.reduceat(d, sz, 0), sx, 1) >= 0
    use_x = vote[bz][:, bx]
    px = ph[(bx * a + 1) % len(ph)][None, :]
    pz = ph[(bz * b + 4) % len(ph)][:, None]
    return np.where(use_x, px, pz).astype(np.float32)


def jit_mul():
    bx, bz = blocks(JIT_XW, NX), blocks(JIT_ZW, NZ)
    m = np.array(JIT_MUL, np.float32)
    return (m[(bx * 3) % len(m)][None, :] * m[(bz * 5 + 2) % len(m)][:, None]).astype(np.float32)


# ------------------------------------------------------------------ 원뿔(8 이웃, 반 해상도 2 스터드)
def _max3(T, R, axis):
    M, RM = T.copy(), R.copy()
    for d in (1, -1):
        a = slice(d, None) if d > 0 else slice(None, d)
        b = slice(None, -d) if d > 0 else slice(-d, None)
        dst, src = ((slice(None), a), (slice(None), b)) if axis == 1 else ((a, slice(None)), (b, slice(None)))
        m = T[src] > M[dst]
        np.copyto(M[dst], T[src], where=m)
        np.copyto(RM[dst], R[src], where=m)
    return M, RM


CELL = 4              # 원뿔·판 줄은 4 스터드 칸으로 잰다(GX0·GZ0 이 4 의 배수) — 판 폭이 4 아래로 갈라지지 않게


def cone(S, free, slope, up=True):
    """T = max_s S(s) - slope·d∞(c, s) (위) 또는 min_s S(s) + slope·d∞ (아래), R = 그 출처 s 의 S. free 칸만 바뀐다.
    CELL×CELL 로 묶어(위 = 큰 값, 아래 = 작은 값) 재고 되푼다"""
    c = CELL
    sg = np.float32(1 if up else -1)
    fill = np.float32(-1e4 if up else 1e4)
    pz, px = (-NZ) % c, (-NX) % c
    Sp = np.pad(S, ((0, pz), (0, px)), constant_values=fill)
    Fp = np.pad(free, ((0, pz), (0, px)), constant_values=False)
    Lp = np.pad(slope, ((0, pz), (0, px)), mode="edge")
    nz, nx = Sp.shape[0] // c, Sp.shape[1] // c
    Sh = Sp.reshape(nz, c, nx, c)
    Sh = Sh.max((1, 3)) if up else Sh.min((1, 3))
    fr = Fp.reshape(nz, c, nx, c).any((1, 3))
    sl = (Lp[::c, ::c] * c).astype(np.float32)
    T, R = (Sh * sg).astype(np.float32), Sh.astype(np.float32).copy()
    for _ in range(4000):
        M, RM = _max3(T, R, 1)
        M, RM = _max3(M, RM, 0)
        M -= sl
        m = (M > T + 1e-4) & fr
        if not m.any():
            break
        np.copyto(T, M, where=m)
        np.copyto(R, RM, where=m)
    T = np.repeat(np.repeat(T * sg, c, 0), c, 1)[:NZ, :NX]
    R = np.repeat(np.repeat(R, c, 0), c, 1)[:NZ, :NX]
    return T, R


def blockmin(A, b):
    """b×b 칸마다 가장 작은 값으로(격자 끝은 남는 만큼)"""
    nz, nx = A.shape
    pz, px = (-nz) % b, (-nx) % b
    P = np.pad(A, ((0, pz), (0, px)), constant_values=np.float32(1e4))
    M = P.reshape((nz + pz) // b, b, (nx + px) // b, b).min((1, 3))
    return np.repeat(np.repeat(M, b, 0), b, 1)[:nz, :nx]


CLOSE_W = 11


def run1d(B, w, axis, f, fill):
    """창 w(가운데 맞춤) 최댓값·최솟값 거름(f = np.maximum / np.minimum)"""
    r = w // 2
    P = np.pad(B, ((r, r), (0, 0)) if axis == 0 else ((0, 0), (r, r)), constant_values=fill)
    n = B.shape[axis]
    out = P[:n] if axis == 0 else P[:, :n]
    for k in range(1, w):
        out = f(out, P[k:k + n] if axis == 0 else P[:, k:k + n])
    return out


def close1d(A, w, axis):
    """1 차원 닫기(창 w): 최댓값 거른 뒤 최솟값 거름 — 폭 w 아래 골이 양옆 낮은 쪽 높이로 찬다"""
    return run1d(run1d(A, w, axis, np.maximum, np.float32(-1e4)), w, axis, np.minimum, np.float32(1e4))


def ctx_height(F, H):
    """필드 판 높이 + 마을 3판 높이 + 벼랑 윗면(바다·그 밖 -1e4)"""
    C = np.where(F.field, H, np.nan).astype(np.float32)
    town, cl = F.B.K == K_TOWN, F.B.K == K_CLIFF
    C[town] = F.TH[town]
    C[cl] = F.B.H[cl]
    return np.where(np.isnan(C), np.float32(-1e4), C)


def open_fingers(F, H, w=FINGER_W):
    """회색조 열기(w×w 네모로 깎은 뒤 다시 키움) — 어느 높이에서든 폭 w 아래로 가늘게 내민 것(손가락·띠·외가닥 꼭대기)이 낮아진 높이"""
    C = ctx_height(F, H)
    lo = np.float32(-1e4)
    E = run1d(run1d(C, w, 0, np.minimum, lo), w, 1, np.minimum, lo)
    return run1d(run1d(E, w, 0, np.maximum, lo), w, 1, np.maximum, lo)


def _blocks(A, c, red, fill):
    nz, nx = A.shape
    P = np.pad(A, ((0, (-nz) % c), (0, (-nx) % c)), constant_values=fill)
    P = P.reshape(P.shape[0] // c, c, P.shape[1] // c, c)
    return P.max((1, 3)) if red == "max" else P.any((1, 3))


def block_tops(Hb):
    """칸 묶음 높이 Hb(-1e3 아래 = 없음)에서, 같은 높이 이상으로 이어진 덩어리에 더 높은 칸(+0.8 넘게)이 없는 묶음 = 꼭대기(참)"""
    nz, nx = Hb.shape
    flat = Hb.ravel().astype(np.float64)
    order = np.argsort(-flat, kind="stable")
    order = order[flat[order] > -1e3]
    par = list(range(flat.size))
    topv = flat.tolist()
    seen = np.zeros(flat.size, bool).tolist()
    is_top = np.zeros(flat.size, bool)
    fl = flat.tolist()

    def root(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    ordl = order.tolist()
    k, n = 0, len(ordl)
    while k < n:
        e = k
        key = fl[ordl[k]]
        while e < n and fl[ordl[e]] > key - 0.8:
            e += 1
        grp = ordl[k:e]
        for b in grp:
            seen[b] = True
            i = b % nx
            for q in ((b - 1) if i > 0 else -1, (b + 1) if i < nx - 1 else -1, b - nx, b + nx):
                if q < 0 or q >= flat.size or not seen[q]:
                    continue
                ra, rb = root(b), root(q)
                if ra != rb:
                    if topv[ra] < topv[rb]:
                        ra, rb = rb, ra
                    par[rb] = ra
        for b in grp:
            is_top[b] = topv[root(b)] <= fl[b] + 0.8
        k = e
    return is_top.reshape(nz, nx)


def skirt_cells(F, H, ret_depth=False):
    """⑨ 한쪽만 긴 치마: 꼭대기가 아닌 판 칸 중, 같은 높이 이상으로 이어 잰 거리로 바로 위 단(+0.8 넘게)에서 TREAD_MAX 넘게 먼 칸(2 스터드 묶음으로 잼)"""
    c = 2
    C = ctx_height(F, H)
    raised = F.land & ~F.path_band & (H - F.G >= MIN_PLATE - 1e-3)
    Hb = _blocks(C, c, "max", np.float32(-1e4))
    Rb = _blocks(raised, c, "any", False)
    top4 = block_tops(_blocks(C, 4, "max", np.float32(-1e4)))
    top2 = np.repeat(np.repeat(top4, 2, 0), 2, 1)[:Hb.shape[0], :Hb.shape[1]]
    R = TREAD_MAX // c
    far = np.zeros(Hb.shape, bool)
    depth = np.full(Hb.shape, -1.0, np.float32)
    key = np.floor(Hb + 0.4)
    for L in np.unique(key[Rb]):
        m = Rb & (key == L)
        jj, ii = np.nonzero(m)
        j0, j1, i0, i1 = max(0, jj.min() - R), jj.max() + R + 1, max(0, ii.min() - R), ii.max() + R + 1
        hb = Hb[j0:j1, i0:i1]
        lv = float(Hb[m].min())
        region = hb >= lv - 0.3
        reach = hb > lv + 0.8
        d = np.where(reach, 0, -1).astype(np.int16)
        for k in range(1, R + 1):
            r8 = run1d(run1d(reach.astype(np.int8), 3, 0, np.maximum, np.int8(0)), 3, 1, np.maximum, np.int8(0)).astype(bool) & region
            d[r8 & ~reach] = k
            reach = r8
        mm = m[j0:j1, i0:i1]
        f = mm & ~reach
        far[j0:j1, i0:i1] |= f
        if ret_depth:
            sub = depth[j0:j1, i0:i1]
            sub[mm] = np.where(reach[mm], d[mm] * c, 1e4)
    far &= ~top2
    if ret_depth:
        depth[top2 & Rb] = -2
        return depth
    out = np.repeat(np.repeat(far, c, 0), c, 1)[:F.G.shape[0], :F.G.shape[1]]
    return out & raised & (np.abs(H - np.repeat(np.repeat(Hb, c, 0), c, 1)[:F.G.shape[0], :F.G.shape[1]]) < 0.8)


def nb(A, di, dj, fill):
    """B[j, i] = A[j + dj, i + di] (격자 밖은 fill)"""
    B = np.full_like(A, fill)
    nz, nx = A.shape
    B[max(0, -dj):nz - max(0, dj), max(0, -di):nx - max(0, di)] = A[max(0, dj):nz - max(0, -dj), max(0, di):nx - max(0, -di)]
    return B


# ------------------------------------------------------------------ 바탕
class Field4:
    def __init__(self):
        t0 = time.time()
        B = F3.Base()
        self.B = B
        self.notes = []
        # 옛 단 사이 바위(K_OLD)는 지운다 → 그 칸은 맨 땅
        old = B.K == K_OLD
        self.old_cells = int(old.sum())
        B.K[old] = K_GROUND
        B.H[old] = B.G[old]
        # 금지 7(마을)은 마을 칸만 — 마을 둘레 20 띠는 필드가 맡는다
        B.NOGO[B.NOGO == 7] = 0
        B.NOGO[(B.K == K_TOWN) & (B.NOGO == 0)] = 7
        self.G = B.G.copy()
        self.land = B.K == K_GROUND
        self.field = np.isin(B.K, (K_GROUND, K_KEEP, K_ICE))
        # 마을 칸 높이(언덕·돌 포함) — 마을 3판 격자(snow_plan4._g)를 월드 칸으로
        self.TH = np.full((NZ, NX), np.nan, np.float32)
        oi, oj = int(round(P4.CX + P4.U0 - GX0)), int(round(P4.CZ + P4.V0 - GZ0))
        g = P4.build_grid([])               # 돌 겹은 빼고(돌마다 높이가 달라 판 줄이 1 스터드씩 갈라진다) 단·바위·판만, 1 단위로
        th = np.round(np.array(g.H, np.float32)) + np.float32(P4.BASE)
        tk = np.array(g.K, np.int8)
        th[np.isin(tk, (P4.K_OUT, P4.K_BLD, P4.K_KEEP))] = np.nan
        self.TH[oj:oj + P4.NV, oi:oi + P4.NU] = th
        town = B.K == K_TOWN
        self.TH[town & np.isnan(self.TH)] = B.G[town & np.isnan(self.TH)]
        self.TH[~town] = np.nan
        self.notes.append("바탕 %.0fs" % (time.time() - t0))

    # -------------------------------------------------------------- 길·계단
    def path_masks(self, pad):
        out = {}
        for name, w, pts in PATHS:
            m = np.zeros((NZ, NX), bool)
            for (ax, az), (bx_, bz_) in zip(pts, pts[1:]):
                r = w / 2 + pad
                i0, i1, j0, j1 = span(min(ax, bx_) - r - 1, max(ax, bx_) + r + 1, min(az, bz_) - r - 1, max(az, bz_) + r + 1)
                X, Z = np.meshgrid(GX0 + np.arange(i0, i1) + 0.5, GZ0 + np.arange(j0, j1) + 0.5)
                dx, dz = bx_ - ax, bz_ - az
                t = np.clip(((X - ax) * dx + (Z - az) * dz) / (dx * dx + dz * dz), 0, 1)
                m[j0:j1, i0:i1] |= np.hypot(X - (ax + t * dx), Z - (az + t * dz)) < r
            out[name] = m
        return out

    def stairs(self):
        """길 가운데 선을 0.5 마다 재어, 폭 안 가장 높은 땅에서 2.5 마다 1 씩 내려오는 디딤 — 낮은 땅 위에 얹는다(파지 않음).
        → [(길, 가운데 x, z, 돌림(도), 길이, 폭, 윗면, 밑)]"""
        G = self.G
        out = []
        for name, w, pts in PATHS:
            xs, zs, seg, ux, uz = [], [], [], [], []
            for k, ((ax, az), (bx_, bz_)) in enumerate(zip(pts, pts[1:])):
                L = math.hypot(bx_ - ax, bz_ - az)
                n = max(1, int(L / 0.5))
                for t in range(n + (k == len(pts) - 2)):
                    xs.append(ax + (bx_ - ax) * t / n)
                    zs.append(az + (bz_ - az) * t / n)
                    seg.append(k)
                    ux.append((bx_ - ax) / L)
                    uz.append((bz_ - az) / L)
            xs, zs, ux, uz, seg = map(np.array, (xs, zs, ux, uz, seg))
            off = np.arange(-(w / 2 + 1), w / 2 + 1.01, 1.0)
            PX = xs[:, None] - uz[:, None] * off[None, :]
            PZ = zs[:, None] + ux[:, None] * off[None, :]
            ii = np.clip(np.floor(PX - GX0).astype(int), 0, NX - 1)
            jj = np.clip(np.floor(PZ - GZ0).astype(int), 0, NZ - 1)
            gg = G[jj, ii]
            gmax = np.nanmax(np.where(np.isnan(gg), -1e4, gg), 1)
            gmin = np.nanmin(np.where(np.isnan(gg), 1e4, gg), 1)
            s = np.arange(len(xs)) * 0.5
            W = np.full(len(xs), -1e4)
            for c0 in range(0, len(xs), 512):
                d = np.abs(s[c0:c0 + 512, None] - s[None, :])
                W[c0:c0 + 512] = (gmax[None, :] - np.floor(d / 2.5)).max(1)
            tread = W > gmin + 0.3
            k = 0
            while k < len(xs):
                if not tread[k]:
                    k += 1
                    continue
                e = k
                while e + 1 < len(xs) and tread[e + 1] and W[e + 1] == W[k] and seg[e + 1] == seg[k]:
                    e += 1
                cx, cz = (xs[k] + xs[e]) / 2, (zs[k] + zs[e]) / 2
                L = (e - k) * 0.5 + 0.5
                yaw = math.degrees(math.atan2(ux[k], uz[k]))
                out.append((name, round(cx, 2), round(cz, 2), round(yaw, 2), round(L, 2), w + 2, round(float(W[k]) + 0.1, 2),
                            round(float(gmin[k:e + 1].min()) - BURY, 2)))
                k = e + 1
            # 꺾이는 곳: 두 디딤 사이 바깥 쐐기 홈을 덮는 네모 디딤 하나(이등분 방향, 0.05 낮게 — 겹친 윗면이 같은 평면이 아니게)
            for v in range(1, len(pts) - 1):
                kv = int(np.flatnonzero(seg == v)[0])
                (ax, az), (bx_, bz_), (cx_, cz_) = pts[v - 1], pts[v], pts[v + 1]
                y0, y1 = math.degrees(math.atan2(bx_ - ax, bz_ - az)), math.degrees(math.atan2(cx_ - bx_, cz_ - bz_))
                dy = (y1 - y0 + 180) % 360 - 180
                if tread[kv] and abs(dy) > 10:
                    out.append((name, round(bx_, 2), round(bz_, 2), round(y0 + dy / 2, 2), w + 2, w + 2, round(float(W[kv]) + 0.05, 2),
                                round(float(gmin[max(0, kv - 2 * w):kv + 2 * w].min()) - BURY, 2)))
        return out

    # -------------------------------------------------------------- 판 높이
    def terrain(self):
        t0 = time.time()
        B, G = self.B, self.G
        NEG, POS = np.float32(-1e4), np.float32(1e4)
        field = self.field
        # 계단(길이 단을 넘는 곳) — 벽 겹의 출처도 된다(계단 옆이 둑처럼 솟지 않게 둘레 판이 계단 높이에서 내려간다)
        self.stair = self.stairs()
        pm = self.path_masks(1.0)
        self.path_band = np.zeros((NZ, NX), bool)
        for m in pm.values():
            self.path_band |= m
        PW = np.where(self.path_band, G, np.nan).astype(np.float32)
        for name, cx, cz, yaw, L, w, top, bot in self.stair:
            i0, j0, m = rot_rect_mask(cx, cz, w, L, yaw)
            sub = PW[j0:j0 + m.shape[0], i0:i0 + m.shape[1]]
            sub[m] = np.fmax(sub[m], top - 0.1)
        self.PW = PW
        # A 벽 겹
        SA = np.where(field, G, NEG).astype(np.float32)
        sw = self.path_band & ~np.isnan(PW)
        SA[sw] = np.maximum(SA[sw], PW[sw])
        town = B.K == K_TOWN
        SA[town] = self.TH[town]
        cl = B.K == K_CLIFF
        SA[cl] = B.H[cl]
        SA[np.isnan(SA)] = NEG
        TA, RA = cone(SA, field, STEP / (W_A * jit_mul()))
        # B 산 겹(손 표 자리) — 5판: 본보기의 층 상자(한쪽에 붙은 층 → 한쪽만 긴 치마)는 버리고 바깥 상자(발자국)와 꼭대기 높이만 쓴다.
        #   발자국 안은 드러난 가장자리에서 W_E 마다 한 단씩 사방으로 고르게 올라가고(E), 꼭대기 높이(B 상한)에서 멈춘다.
        SB = np.where(field, G, NEG).astype(np.float32)
        SB[np.isnan(SB)] = NEG
        RBm = np.zeros((NZ, NX), bool)                 # 산 발자국
        self.massif = []
        for si, r in enumerate(massif_rows()):
            bx = massif_boxes(r)
            x0, x1, z0, z1, _ = bx[0]                   # 바깥 상자(본보기 첫 줄 = 0,0,1,1)
            h = max(b[4] for b in bx)
            a, b, c, d = span(x0, x1, z0, z1)
            if b <= a or d <= c:
                continue
            g = G[c:d, a:b]
            fm = field[c:d, a:b] & ~np.isnan(g)
            if not fm.any():
                continue
            top = float(g[fm].min()) + h
            sub = SB[c:d, a:b]
            sub[fm] = np.maximum(sub[fm], top)
            RBm[c:d, a:b] |= fm
            self.massif.append((si, x0, x1, z0, z1, top))
        TB, RB = cone(SB, field, np.full((NZ, NX), STEP / W_B, np.float32))
        self.notes.append("원뿔 A·B %.0fs" % (time.time() - t0))
        # C 깎기
        SC = np.full((NZ, NX), POS, np.float32)
        why = np.zeros((NZ, NX), np.int8)

        def cap(mask, val, k):
            v = np.broadcast_to(val, SC.shape) if np.ndim(val) == 0 else val
            m = mask & field & (v < SC)
            SC[m] = v[m]
            why[m] = k
        nogo = B.NOGO
        cap(np.isin(nogo, (1, 2, 3, 4, 5, 8)), G, 1)
        cap((B.K == K_KEEP) | (B.K == K_ICE), G, 1)
        self.trunk = np.zeros((NZ, NX), bool)
        SCp = np.where(self.path_band & field, np.where(np.isnan(PW), G, PW), POS).astype(np.float32)
        for kind, x, z, sc in tree_list():
            gi = G[F3.cj(z), F3.ci(x)]
            i0, j0, m = disc_mask(x, z, 12 * sc)
            mm = np.zeros((NZ, NX), bool)
            mm[j0:j0 + m.shape[0], i0:i0 + m.shape[1]] = m
            cap(mm, np.float32(gi + 6 * sc), 3)
            i0, j0, m = disc_mask(x, z, max(5.5, 3 + sc))       # 밑동 둘레 구덩이는 폭 11 이상(틈 3~9 금지)
            mm[:] = False
            mm[j0:j0 + m.shape[0], i0:i0 + m.shape[1]] = m
            cap(mm, np.float32(gi), 3)
            i0, j0, m = disc_mask(x, z, max(5.5, 3 + sc) + 1.5)
            self.trunk[j0:j0 + m.shape[0], i0:i0 + m.shape[1]] |= m
        self.gate_rects = []
        for name, side, rng, gy in GATES:
            nums = [float(v) for v in rng.replace("x", " ").replace("z", " ").replace("~", " ").replace("·", " ").split()]
            a0, a1, e = nums
            dep = 40
            if side in ("북", "남"):
                z0, z1 = (e, e + dep) if side == "북" else (e - dep, e)
                r = (a0 - 6, a1 + 6, z0, z1)
            else:
                x0, x1 = (e - dep, e) if side == "동" else (e, e + dep)
                r = (x0, x1, a0 - 6, a1 + 6)
            self.gate_rects.append((name,) + r)
            a, b, c, d = span(*r)
            mm = np.zeros((NZ, NX), bool)
            mm[c:d, a:b] = True
            cap(mm, G, 4)
        SC[np.isnan(SC)] = POS
        self.cap1 = np.minimum(SC, SCp)                   # 돌이 넘지 않을 상한(1 스터드 그대로)
        SC = np.minimum(blockmin(SC, CAP_BLOCK[1]), blockmin(SCp, CAP_BLOCK[0]))
        self.cap_why = why
        TC, RC = cone(SC, field, np.full((NZ, NX), STEP / W_C, np.float32), up=False)
        self.notes.append("원뿔 C %.0fs" % (time.time() - t0))
        # 다듬기(층으로)
        phA, phB, phC = jit_cols(TA, 5, 3, 1.0), jit_cols(TB, 3, 7, 0.6), jit_cols(TC, 7, 5, 0.6)
        # 판 줄은 그 칸 땅 높이 G 에서 STEP 마다(출처가 달라도 같은 줄 — 두 계단이 엇물려 골이 생기지 않게), 출처 높이를 넘지 않는다
        mA = np.floor((TA - G) / STEP + phA)
        QA = np.minimum(np.where(mA >= 1, G + STEP * mA - A_DROP, G), RA - A_DROP)
        mB = np.floor((TB - G) / STEP + phB)
        QB = np.maximum(np.minimum(np.where(mB >= 1, G + STEP * mB, G), RB), SB)
        # E 산 가장자리 계단: 발자국 밖 낮은 칸(맨 땅·길·바다 — 벽 겹 판·마을·벼랑은 높은 쪽이라 출처가 아니다)에서 잰 거리 d,
        #   첫 단(G + STEP)은 가장자리에, 그 뒤 W_E 마다 한 단 — 사방 같은 폭으로 물러난다
        low = ~RBm & ~np.isin(B.K, (K_TOWN, K_CLIFF)) & ~(self.land & (QA - G >= MIN_PLATE))
        DE, _ = cone(np.where(low, np.float32(0), POS), RBm, np.ones((NZ, NX), np.float32), up=False)
        phE = jit_cols(DE, 9, 4, 0.66)
        mE = np.floor(np.maximum(DE - CELL, 0) / (W_E * jit_mul()) + phE)
        QE = np.where(RBm, G + STEP * (1 + mE), G)
        QB = np.where(RBm, np.minimum(QE, QB), G)
        QC = RC + STEP * np.maximum(np.floor((TC - RC) / STEP - phC), 0)
        H = np.minimum(np.maximum(QA, QB), QC)
        H = np.where(self.land, np.maximum(H, G), G)
        # 폭 10 아래 골 메우기(닫기): 가로·세로로 양옆 솟은 것 사이 골을 낮은 쪽 높이까지 — 그 뒤 깎기 상한을 다시 건다
        ctx = np.where(self.land, H, np.where(town, self.TH, np.where(cl, B.H, np.nan))).astype(np.float32)
        ctx = np.where(np.isnan(ctx), -1e4, ctx)
        for axis in (1, 0, 1):
            ctx = np.maximum(ctx, close1d(ctx, CLOSE_W, axis))
        H = np.where(self.land, np.minimum(np.maximum(H, ctx), QC), H)
        H[self.land & (H - G < MIN_PLATE)] = G[self.land & (H - G < MIN_PLATE)]
        H[self.path_band] = G[self.path_band]
        # 이웃 판 사이 6 넘는 단은 높은 쪽을 낮춘다(출처가 다른 두 판이 만나는 곳)
        INF = np.float32(1e4)
        Hx = np.where(self.field, H, INF).astype(np.float32)
        pw = self.path_band & ~np.isnan(self.PW)
        Hx[pw] = self.PW[pw]                                   # 길 칸은 계단 높이(고정) — 계단 옆 판을 땅까지 끌어내리지 않게
        ctxH = np.where(town, self.TH, np.where(cl, B.H, -INF)).astype(np.float32)
        for it in range(100):                                  # 먼저 낮은 칸을 올린다(상한 안에서) — 산 판과 벽 판이 만나는 곳의 6 넘는 단
            Hy = np.where(self.field, Hx, ctxH)
            hi = np.maximum(np.maximum(nb(Hy, 1, 0, -INF), nb(Hy, -1, 0, -INF)), np.maximum(nb(Hy, 0, 1, -INF), nb(Hy, 0, -1, -INF)))
            m = self.land & ~self.path_band & (hi - Hx > RISE_MAX) & (hi - RISE_MAX + 0.5 <= QC)
            if not m.any():
                break
            Hx[m] = hi[m] - RISE_MAX + 0.5
        thin = self.land & (Hx - G < MIN_PLATE)
        Hx[thin] = G[thin]
        # 뻗댐 고치기(5판): 가는 손가락·띠 열기(⑩) → 한쪽만 긴 치마 깎기(⑨) → 6 넘는 단 낮추기 → 얇은 판·외톨이 봉우리 — 안 바뀔 때까지
        self.shaved = self.fingered = self.skirted = 0
        self.round_log = []
        for rnd in range(12):
            H0 = Hx.copy()
            f0, s0, p0 = self.fingered, self.skirted, self.shaved
            H = np.where(self.field, Hx, np.nan)
            H[self.path_band] = G[self.path_band]
            O = open_fingers(self, H)
            m = self.land & ~self.path_band & (H > O + 0.3)
            H[m] = np.maximum(O[m], G[m])
            self.fingered += int(m.sum())
            m = skirt_cells(self, H)
            H[m] = np.maximum(H[m] - STEP, G[m])
            self.skirted += int(m.sum())
            Hx = np.where(self.field, H, INF).astype(np.float32)
            Hx[pw] = self.PW[pw]
            for it in range(200):
                lo = np.minimum(np.minimum(nb(Hx, 1, 0, INF), nb(Hx, -1, 0, INF)), np.minimum(nb(Hx, 0, 1, INF), nb(Hx, 0, -1, INF)))
                m = self.land & ~self.path_band & (Hx > lo + RISE_MAX + 1e-3) & (Hx > G + 1e-3)
                if not m.any():
                    break
                v = np.maximum(lo[m] + RISE_MAX - 0.5, G[m])            # 0.5 남김 — 돌 윗면 흔들림(+0.2)이 얹혀도 6 아래
                Hx[m] = np.where(v - G[m] < MIN_PLATE, G[m], v)          # 너무 얇은 판은 땅으로(뒤에 지우면 이웃 단이 다시 6 을 넘는다)
                self.lowered = getattr(self, "lowered", 0) + int(m.sum())
            H = np.where(self.field, Hx, np.nan)
            H[self.path_band] = G[self.path_band]
            H[self.land & (H - G < MIN_PLATE)] = G[self.land & (H - G < MIN_PLATE)]
            self.shaved += shave_peaks(self, H)
            Hx = np.where(self.field, H, INF).astype(np.float32)
            Hx[pw] = self.PW[pw]
            self.round_log.append((self.fingered - f0, self.skirted - s0, self.shaved - p0, int((Hx != H0).sum())))
            if np.array_equal(Hx, H0):
                break
        self.rounds = rnd + 1
        self.Hp = H           # 판 윗면(판 없는 칸은 땅)
        self.notes.append("판 높이 %.0fs" % (time.time() - t0))

    # -------------------------------------------------------------- 판 → 직사각형
    def plates(self):
        """윗면 L 마다: 꼭 덮을 칸(H = L)을 왼→오, 위→아래로 키운 직사각형으로 덮는다. 더 높은 판 밑(H > L, 같은 땅 이하)은 건너가도 된다 —
        높은 판 밑으로 쌓여 들어가 조각이 준다. 높은 판의 드러난 가장자리 칸(낮은 칸과 맞닿음)은 건너지 않는다(옆면이 겹쳐 반짝이지 않게)"""
        G, H = self.G, self.Hp
        ok = self.land & ~self.path_band
        pc = ok & (H - G >= MIN_PLATE - 1e-3)
        Hr = np.round(np.where(np.isnan(H), -1e4, H), 2)
        lo4 = np.minimum(np.minimum(nb(Hr, 1, 0, -1e4), nb(Hr, -1, 0, -1e4)), np.minimum(nb(Hr, 0, 1, -1e4), nb(Hr, 0, -1, -1e4)))
        out = []
        for L in np.unique(Hr[pc]):
            must = pc & (Hr == L)
            jj, ii = np.nonzero(must)
            j0, j1, i0, i1 = jj.min(), jj.max() + 1, ii.min(), ii.max() + 1
            mu = must[j0:j1, i0:i1].copy()
            hi = ok[j0:j1, i0:i1] & (Hr[j0:j1, i0:i1] > L) & (G[j0:j1, i0:i1] <= L) & (lo4[j0:j1, i0:i1] >= L)
            may = mu | hi
            for a, b, c, d in cover(mu, may):
                g = float(np.nanmin(G[c + j0:d + j0, a + i0:b + i0]))
                out.append((GX0 + i0 + a, GX0 + i0 + b, GZ0 + j0 + c, GZ0 + j0 + d, float(L), round(g - BURY, 2)))
        self.plate = out
        return out


def cover(must, may):
    """must 칸을 겹치지 않게 덮는 직사각형(i0, i1, j0, j1). 오른쪽으로 may 끝까지 갔다가 마지막 must 칸까지 줄이고, 아래로는 다음 줄 폭이
    전부 may 이고 must 가 하나라도 있으면 늘린다. 덮인 must 칸은 다음 직사각형의 may 에서 빠진다"""
    must, may = must.copy(), may.copy()
    nz, nx = must.shape
    out = []
    for j in range(nz):
        i = 0
        while True:
            idx = np.flatnonzero(must[j, i:])
            if idx.size == 0:
                break
            a = i + int(idx[0])
            stop = np.flatnonzero(~may[j, a:])
            b = a + (int(stop[0]) if stop.size else nx - a)
            b = a + int(np.flatnonzero(must[j, a:b])[-1]) + 1
            d = j + 1
            while d < nz and may[d, a:b].all() and must[d, a:b].any():
                d += 1
            out.append((a, b, j, d))
            blk = must[j:d, a:b]
            may[j:d, a:b] &= ~blk
            blk[:] = False
            i = b
    return out


def mask_rects(mask, x0, z0):
    """참 칸 → 가로줄 토막을 같은 토막끼리 아래로 이어붙인 직사각형"""
    out, prev = [], {}
    for j in range(mask.shape[0]):
        cur = {}
        idx = np.flatnonzero(np.diff(np.concatenate(([0], mask[j].astype(np.int8), [0]))))
        for i, k in zip(idx[::2], idx[1::2]):
            key = (int(i), int(k))
            cur[key] = prev.get(key, [int(i), int(k), j, j])
            cur[key][3] = j
        for key, r in prev.items():
            if key not in cur:
                out.append(r)
        prev = cur
    out += list(prev.values())
    return [(x0 + r[0], x0 + r[1], z0 + r[2], z0 + r[3] + 1) for r in out]


def render(F, path, sc=0.5, stones=(), marks=()):
    from PIL import Image, ImageDraw
    st = int(round(1 / sc))
    B = F.B
    K, G, H = B.K[::st, ::st], F.G[::st, ::st], F.Hp[::st, ::st]
    img = np.zeros(K.shape + (3,), np.float32)
    img[:] = (58, 80, 108)
    land = np.isin(K, (K_GROUND, K_KEEP, K_ICE))
    Hs = np.where(np.isnan(H), 0, H)
    # 빛(북서에서) — 판 단마다 그늘
    gx = np.zeros_like(Hs)
    gx[:, 1:] = Hs[:, 1:] - Hs[:, :-1]
    gz = np.zeros_like(Hs)
    gz[1:] = Hs[1:] - Hs[:-1]
    shade = np.clip(1.0 - 0.06 * np.clip(gx + gz, -12, 12), 0.45, 1.25)
    t = np.clip((H - 15) / 70.0, 0, 1)
    base = np.stack([238 - 70 * t, 240 - 62 * t, 246 - 50 * t], -1)
    raised = land & (H - G > 0.5)
    flat = land & ~raised
    img[flat] = (246, 244, 246)
    img[raised] = base[raised] * 0.86
    img[land] *= shade[land][:, None]
    img[K == K_ICE] = (150, 200, 225)
    img[K == K_KEEP] = (150, 90, 60)
    img[K == K_TOWN] = (170, 160, 190)
    img[K == K_CLIFF] = (96, 100, 108)
    pb = F.path_band[::st, ::st]
    img[pb] = (186, 160, 128)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)

    def P(x, z):
        return ((x - GX0) * sc, (z - GZ0) * sc)
    for x0, x1, z0, z1, top, sn, tone in stones:
        if tone:
            dr.rectangle([P(x0, z0), P(x1, z1)], fill=(90 + 14 * tone, 92 + 14 * tone, 100 + 14 * tone))
    for name, cx, cz, yaw, L, w, top, bot in getattr(F, "stair", ()):
        X, Z = P(cx, cz)
        dr.rectangle([X - 1, Z - 1, X + 1, Z + 1], fill=(120, 60, 30))
    for kind, x, z, s in tree_list():
        X, Z = P(x, z)
        r = max(1.5, 4 * s * sc * 2)
        dr.ellipse([X - r, Z - r, X + r, Z + r], fill=(40, 110, 70))
    for x, z, col in marks:
        X, Z = P(x, z)
        dr.ellipse([X - 6, Z - 6, X + 6, Z + 6], outline=col, width=2)
    for x in range(-5500, -2600, 100):
        X = (x - GX0) * sc
        dr.line([(X, 0), (X, 4)], fill=(255, 255, 255))
        if x % 500 == 0:
            dr.text((X + 2, 4), str(x), fill=(255, 255, 255))
    for z in range(-4400, -2200, 100):
        Z = (z - GZ0) * sc
        dr.line([(0, Z), (4, Z)], fill=(255, 255, 255))
        if z % 500 == 0:
            dr.text((4, Z + 2), str(z), fill=(255, 255, 255))
    im.save(path)


# ------------------------------------------------------------------ 돌 겹(판 가장자리)
# 가장자리 토막마다 돌 본보기 차례(마을 HILL_SEQ 손 차례를 돌려 쓴다). 배율 STONE_SC 하나(5판 — 어디나 기준 사진 동네와 같은 돌)
FIELD_SEQ = ("사가마다아라", "마라가사", "다사나가마아", "가마바사", "라가바다사", "나바라아", "아다라마가", "라나가바", "나마바라다", "마다가아사라")
CAP = P4.CAP


def stones(F):
    """드러난 판 가장자리(솟음 ≥ 1.2) 곧은 토막마다 돌 겹 → [(x0, x1, z0, z1, 윗면, 눈 얹힘)]. 돌은 걷는 길·금지 구역·나무 잎 상한을 넘지 않는다"""
    H, G, land = F.Hp, F.G, F.land
    SC = F.cap1
    Hn = np.where(land, H, np.nan)
    out = []
    at = [0] * len(FIELD_SEQ)
    nrun = 0
    for di, dj in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        lowH = nb(Hn, di, dj, np.nan)
        cond = land & (Hn - lowH >= 1.2) & ~F.path_band
        A = cond if dj else cond.T
        Hu = Hn if dj else Hn.T
        Hl = lowH if dj else lowH.T
        for line in range(A.shape[0]):
            idx = np.flatnonzero(A[line])
            if idx.size < 3:
                continue
            hu, hl = Hu[line, idx], Hl[line, idx]
            brk = np.flatnonzero((np.diff(idx) != 1) | (np.abs(np.diff(hu)) > 0.01) | (np.abs(np.diff(hl)) > 1.3)) + 1
            for seg in np.split(np.arange(idx.size), brk):
                if seg.size < 3:
                    continue
                a, b = int(idx[seg[0]]), int(idx[seg[-1]]) + 1
                ht, lo = float(hu[seg[0]]), float(hl[seg].min())
                sgn = di + dj
                # 면 자리(월드): 남(dj=1) 면은 칸 j 아래 경계 z = GZ0 + line + 1
                edge = (GZ0 if dj else GX0) + line + (1 if sgn > 0 else 0)
                o = GX0 if dj else GZ0
                sc = STONE_SC
                rise = ht - lo
                k = nrun % len(FIELD_SEQ)
                nrun += 1
                at[k] += 1
                n = 1
                foot = rise >= 2.4
                f2 = sc / 2.0
                for c in range(n):
                    for p, q, f, dh, sn in P4.chain(FIELD_SEQ[k], o + a - 0.4, o + b + 0.4, P4.BERM_SHIFT[c], sc, at[k], True):
                        q = min(q, p + 7 * sc)
                        top = ht - c * rise / n + (3 * dh if c and dh > 0 else min(min(1.7, 0.6 * rise) * dh, 0.2))
                        if top - lo < 0.8:
                            continue
                        put(F, out, p, q, edge, sgn, dj, (0.35 + 2.1 * c + 0.9 * f) * f2, (2.0 + 0.9 * f) * f2 + 0.15 * (q - p), top, sn, lo)
                if foot:
                    for p, q, f, dh, sn in P4.chain(FIELD_SEQ[k], o + a - 0.8, o + b + 0.8, P4.BERM_SHIFT[3], sc, at[k], True):
                        q = min(q, p + 7 * sc)
                        # 발치 줄은 눈 없는 바위만(기준 사진의 발치 짙은 돌) — 돌 하나 1 부품, 6 만 상한 안에 가장자리 전부가 든다
                        put(F, out, p, q, edge, sgn, dj, (1.7 * n + 0.5 + f) * f2, 0.5 * f2, lo + 0.9 * f2 + 0.5 * min(dh, 0.15), 0, lo)
    F.nrun = nrun
    return out


def put(F, out, p, q, edge, sgn, dj, fwd, back, top, sn, lo):
    """돌 하나를 놓아 본다 — 발자국이 필드 땅 안, 상한(길·금지·나무 잎) 아래, 앞쪽 낮은 판보다 0.3 넘게 꺼진 칸 위로 나가지 않을 때만"""
    a_, b_ = sorted((edge + sgn * fwd, edge - sgn * back))
    x0, x1, z0, z1 = (p, q, a_, b_) if dj else (a_, b_, p, q)
    x0, x1, z0, z1 = round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)
    i0, i1, j0, j1 = span(x0, x1, z0, z1)
    if i1 <= i0 or j1 <= j0:
        return False
    if not F.land[j0:j1, i0:i1].all() or F.path_band[j0:j1, i0:i1].any():
        return False
    if top > float(F.cap1[j0:j1, i0:i1].min()) + 0.01:
        return False
    if float(np.nanmin(F.Hp[j0:j1, i0:i1])) < lo - 0.3:
        return False
    if F.trunk[j0:j1, i0:i1].any():                                     # 밑동 구덩이는 돌로 좁히지 않는다(폭 11 이상)
        return False
    r0, r1, s0, s1 = span(x0 - 1.45, x1 + 1.45, z0 - 1.45, z1 + 1.45)      # 둘레 한 칸(검사 ±0.45 포함): 옆·뒤로도 6 넘게 솟지 않게
    ring = F.Hp[s0:s1, r0:r1][F.land[s0:s1, r0:r1] | F.path_band[s0:s1, r0:r1]]
    if ring.size and top - float(np.nanmin(ring)) > RISE_MAX - 0.1:
        return False
    out.append((x0, x1, z0, z1, round(top, 2), sn))
    return True


# ------------------------------------------------------------------ 반짝임 막기
def settle(F, st):
    """돌 윗면이 밑 판 윗면과 0.05 안이면 0.1 낮추고, 겹친 돌끼리 윗면·옆면이 0.045 안으로 같은 평면이면 0.05 씩 비킨다"""
    buck, out = {}, []
    left = 0
    for x0, x1, z0, z1, top, sn in st:
        b = [x0, x1, z0, z1, top, sn]
        i0, i1, j0, j1 = span(x0, x1, z0, z1)
        lv = np.unique(np.round(F.Hp[j0:j1, i0:i1], 2))
        for _ in range(3):
            if np.any(np.abs(lv - b[4]) < 0.05) or (sn and np.any(np.abs(lv - (b[4] - CAP)) < 0.05)):
                b[4] = round(b[4] - 0.1, 2)
        keys = [(i, j) for i in range(int(b[0] // 12), int(b[1] // 12) + 1) for j in range(int(b[2] // 12), int(b[3] // 12) + 1)]
        for _ in range(14):
            hit = False
            seen = set()
            for kk in keys:
                for c in buck.get(kk, ()):
                    if id(c) in seen or not (c[0] < b[1] and c[1] > b[0] and c[2] < b[3] and c[3] > b[2]):
                        continue
                    seen.add(id(c))
                    tb = (b[4], b[4] - CAP) if b[5] else (b[4],)
                    tc = (c[4], c[4] - CAP) if c[5] else (c[4],)
                    if any(abs(p - q) < 0.045 for p in tb for q in tc):
                        b[4], hit = round(b[4] - 0.05, 2), True
                    for m, sg in ((0, 1), (1, -1), (2, 1), (3, -1)):
                        if abs(b[m] - c[m]) < 0.045:
                            b[m], hit = round(b[m] + sg * 0.05, 2), True
            if not hit:
                break
        else:
            left += 1
        if b[1] - b[0] > 0.5 and b[3] - b[2] > 0.4:
            t = tuple(b)
            for kk in keys:
                buck.setdefault(kk, []).append(t)
            out.append(t)
    F.settle_left = left
    return out


def fills(F):
    """메움 돌: 돌·판 사이 폭 10 아래 골(가로·세로 닫기로 1 넘게 차는 걷는 칸)을 양옆 낮은 쪽 높이 - 0.07 까지 — 마을 FILL 과 같은 눈 없는 낮은 돌"""
    out = []
    for _ in range(5):                              # 메움 돌이 옆에 새 골을 만들 수 있어 다시 돈다
        H2 = height2(F, F.stone + out)
        C = np.where(np.isnan(H2), -1e4, H2).astype(np.float32)
        up = np.maximum(close1d(C, CLOSE_W, 1), close1d(C, CLOSE_W, 0))
        floor = F.land & ~F.path_band & (F.B.NOGO == 0) & ~(H2 > F.Hp + 0.01)
        m = floor & (up - H2 > 1.0) & (up <= F.cap1 + 0.01) & (up < 1e3)
        if not m.any():
            break
        lv = np.round(np.where(m, up, 0), 1)
        for L in np.unique(lv[m]):
            mm = m & (lv == L)
            jj, ii = np.nonzero(mm)
            j0, i0 = jj.min(), ii.min()
            for x0, x1, z0, z1 in mask_rects(mm[j0:jj.max() + 1, i0:ii.max() + 1], GX0 + i0, GZ0 + j0):
                out.append((float(x0), float(x1), float(z0), float(z1), round(float(L) - 0.07, 2)))
    return out


def stone_parts(b, k, bot):
    """돌 → 상자 [(x0, x1, z0, z1, 밑 y, 위 y, 톤)] — 톤 0 눈 · 1~3 바위(snow_plan4.stone_parts 와 같은 규칙, 밑만 월드 땅)"""
    tone = 1 + (7 * int(math.floor(b[0])) + 13 * int(math.floor(b[2]))) % 3
    if not b[5]:
        return [(b[0], b[1], b[2], b[3], bot, b[4], tone)]
    e = (0.25, 0.45, 0.35, 0.6)[k % 4]
    e = min(e, (b[1] - b[0]) / 6, (b[3] - b[2]) / 6)
    return [(b[0], b[1], b[2], b[3], bot, round(b[4] - CAP, 2), tone), (b[0] + e, b[1] - e * 0.7, b[2] + e * 0.8, b[3] - e, round(b[4] - CAP - 0.2, 2), b[4], 0)]


def plate_overhang(F, p):
    """판 네 변(서·동·북·남) 중 바로 바깥이 모두 이 판보다 낮은(같은 높이 판이 없는) 변만 눈이 0.15 넘친다 → 비트 1 서 2 동 4 북 8 남"""
    x0, x1, z0, z1, top, bot = p
    i0, i1, j0, j1 = span(x0, x1, z0, z1)
    H = F.Hp
    bits = 0
    for bit, sl in ((1, (slice(j0, j1), i0 - 1)), (2, (slice(j0, j1), i1)), (4, (j0 - 1, slice(i0, i1))), (8, (j1, slice(i0, i1)))):
        try:
            v = H[sl]
        except IndexError:
            continue
        v = v[~np.isnan(v)]
        if v.size and not np.any(v >= top - 0.01):
            bits |= bit
    return bits


# ------------------------------------------------------------------ 짓기
def build():
    F = Field4()
    F.terrain()
    F.plates()
    t0 = time.time()
    cand = stones(F)
    S0 = np.where(F.path_band, 0, 1e4).astype(np.float32)
    D, _ = cone(S0, np.ones_like(F.land), np.ones(F.land.shape, np.float32), up=False)
    F.path_dist = D
    pri = sorted(range(len(cand)), key=lambda k: (float(D[F3.cj((cand[k][2] + cand[k][3]) / 2), F3.ci((cand[k][0] + cand[k][1]) / 2)]), k))
    pick = list(range(len(cand)))
    reserve = 600
    for _ in range(3):
        budget = PART_CAP - 2 * len(F.plate) - 2 * len(F.stair) - reserve
        pick, used = [], 0
        for k in pri:
            n = 2 if cand[k][5] else 1
            if used + n > budget:
                break
            pick.append(k)
            used += n
        F.stone = settle(F, [cand[k] for k in sorted(pick)])
        F.fill = fills(F)
        if len(F.fill) + 60 <= reserve:
            break
        reserve = len(F.fill) + 120
    F.stone_cut = float(D[F3.cj((cand[pri[len(pick) - 1]][2] + cand[pri[len(pick) - 1]][3]) / 2),
                          F3.ci((cand[pri[len(pick) - 1]][0] + cand[pri[len(pick) - 1]][1]) / 2)]) if pick else 0
    F.stone_cand = len(cand)
    F.stone = F.stone + [f + (0,) for f in F.fill]
    F.pruned = prune_gaps(F)
    F.lone_cut = drop_lone(F)
    F.stone_bot = []
    for b in F.stone:
        i0, i1, j0, j1 = span(*b[:4])
        F.stone_bot.append(round(float(np.nanmin(F.G[j0:j1, i0:i1])) - BURY, 2))
    F.stone_parts = [p for k, b in enumerate(F.stone) for p in stone_parts(b, k, F.stone_bot[k])]
    F.over = [plate_overhang(F, p) for p in F.plate]
    F.notes.append("돌 %.0fs" % (time.time() - t0))
    return F


def label(mask):
    """4 이웃 덩어리 번호(numpy + 줄 토막 합치기). 덩어리 밖은 mask.size. 번호 = 덩어리 첫 토막의 첫 칸 번호"""
    nz, nx = mask.shape
    big = mask.size
    runs = []                                   # (줄, 시작, 끝)
    par = []

    def root(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    prev = []
    for j in range(nz):
        idx = np.flatnonzero(np.diff(np.concatenate(([0], mask[j].astype(np.int8), [0]))))
        cur = []
        p = 0
        for s0, s1 in zip(idx[::2].tolist(), idx[1::2].tolist()):
            r = len(runs)
            runs.append((j, s0, s1))
            par.append(r)
            while p < len(prev) and runs[prev[p]][2] <= s0:
                p += 1
            q = p
            while q < len(prev) and runs[prev[q]][1] < s1:
                ra, rb = root(r), root(prev[q])
                if ra != rb:
                    par[max(ra, rb)] = min(ra, rb)
                q += 1
            cur.append(r)
        prev = cur
    lab = np.full(mask.shape, big, np.int64)
    for r, (j, s0, s1) in enumerate(runs):
        rr = runs[root(r)]
        lab[j, s0:s1] = rr[0] * nx + rr[1]
    return lab


def lone_pieces(F, H2):
    """⑪ 외톨이 조각: 판·돌로 솟은 칸(땅 위 0.5 넘게, 길 밖)의 덩어리 중 마을·벼랑·기존 물건·길 계단에 안 닿고 넓이 < LONE_AREA 인 것
    → (덩어리 번호 판, [(번호, x, z, 넓이, 판 칸 수)])"""
    up = F.land & ~F.path_band & (H2 - F.G > 0.5)
    lab = label(up)
    anchor = np.isin(F.B.K, (K_TOWN, K_CLIFF, K_KEEP)) | (F.path_band & ~np.isnan(F.PW) & (F.PW > F.G + 0.5))
    near = anchor.copy()
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        near |= nb(anchor, di, dj, False)
    big = up.size
    ids, area = np.unique(lab[up], return_counts=True)
    held = set(np.unique(lab[near & up]).tolist())
    plate = F.land & (F.Hp - F.G >= MIN_PLATE - 1e-3)
    out = []
    for i, a in zip(ids.tolist(), area.tolist()):
        if a < LONE_AREA and i not in held and i < big:
            j, k = divmod(i, F.G.shape[1])
            out.append((i, GX0 + k, GZ0 + j, a, int((plate & (lab == i)).sum()) if a < LONE_AREA else 0))
    return lab, out


def drop_lone(F):
    """외톨이 조각을 이룬 돌을 뺀다(판만으로 된 조각은 shave_peaks 가 이미 깎는다). 뺀 돌 수"""
    n = 0
    for _ in range(3):
        lab, lp = lone_pieces(F, height2(F))
        if not lp:
            break
        ids = {p[0] for p in lp}
        keep = []
        for b in F.stone:
            j, i = min(NZ - 1, F3.cj((b[2] + b[3]) / 2)), min(NX - 1, F3.ci((b[0] + b[1]) / 2))
            if int(lab[j, i]) in ids:
                n += 1
            else:
                keep.append(b)
        F.stone = keep
    return n


def prune_gaps(F):
    """메울 수 없는 골(바닥이 길·금지·나무 상한)이 남으면 그 골 가장자리를 만든 돌을 뺀다. 뺀 수"""
    n = 0
    for _ in range(4):
        H2 = height2(F)
        cut = set()
        for x, z, w, ax in gaps(F, H2):
            j, i = z - GZ0, x - GX0
            for sj, si in (((j, i - 1), (j, i + w)) if ax == "동서" else ((j - 1, i), (j + w, i))):
                if H2[sj, si] > F.Hp[sj, si] + 0.01:
                    cut.add((GX0 + si + 0.5, GZ0 + sj + 0.5))
        if not cut:
            break
        keep = [b for b in F.stone if not any(b[0] - 0.95 <= cx <= b[1] + 0.95 and b[2] - 0.95 <= cz <= b[3] + 0.95 for cx, cz in cut)]
        n += len(F.stone) - len(keep)
        F.stone = keep
    return n


# ------------------------------------------------------------------ 검사
PEAK_PROM, PEAK_AREA, PEAK_TALL = 0.3, 900, 12.0


def height2(F, st=None):
    """판 + 돌 + 계단 윗면(필드 칸). 마을 칸 = 마을 3판 높이(돌 빼고), 벼랑 = 벼랑 윗면"""
    H2 = np.where(F.field, F.Hp, np.nan).astype(np.float32)
    for b in (F.stone if st is None else st):
        i0, i1, j0, j1 = span(b[0] - 0.45, b[1] + 0.45, b[2] - 0.45, b[3] + 0.45)     # 닿은 칸까지(1 스터드 아래 틈은 틈이 아니다)
        sub = H2[j0:j1, i0:i1]
        np.fmax(sub, b[4], out=sub)
    pw = np.where(np.isnan(F.PW), -1e4, F.PW)
    H2 = np.where(F.path_band & (pw > H2), pw, H2)
    town = F.B.K == K_TOWN
    H2[town] = F.TH[town]
    cl = F.B.K == K_CLIFF
    H2[cl] = F.B.H[cl]
    return H2


def faces(F, H2, thr):
    """걷는 필드 칸(판 위·땅) 앞에 thr 넘게 한 번에 솟는 면 토막 → [(방향, x, z, 길이, 솟음, 까닭)]"""
    walk = F.land & ~np.isin(F.B.NOGO, (9,))
    out = []
    for name, di, dj in (("남", 0, 1), ("북", 0, -1), ("동", 1, 0), ("서", -1, 0)):
        lowH = nb(H2, di, dj, np.nan)
        lw = nb(walk, di, dj, False)
        m = lw & (H2 - lowH > thr) & ~np.isnan(H2)
        A = m if dj else m.T
        R = (H2 - lowH) if dj else (H2 - lowH).T
        for line in range(A.shape[0]):
            idx = np.flatnonzero(A[line])
            if idx.size == 0:
                continue
            for seg in np.split(idx, np.flatnonzero(np.diff(idx) != 1) + 1):
                if seg.size < 2:
                    continue
                k = int(seg[seg.size // 2])
                j, i = (line, k) if dj else (k, line)
                lj, li = j + dj, i + di
                kind = F.B.K[j, i]
                why = "마을" if kind == K_TOWN else "벼랑" if kind == K_CLIFF else ("금지 %s" % NOGO_WHY.get(int(F.B.NOGO[lj, li]), "")) \
                    if F.B.NOGO[lj, li] else ("길" if F.path_band[lj, li] else "판")
                out.append((name, GX0 + i, GZ0 + j, int(seg.size), round(float(R[line, seg].max()), 1), why))
    return out


def gaps(F, H2):
    """같은 바닥(이웃 1 이하)이 양쪽에서 1 넘게 솟은 것 사이 1~9 칸 — 한쪽이라도 새 판·돌일 때(가로·세로)"""
    new = F.field & (H2 - F.G > 0.5)
    floor = F.land & ~(H2 > F.Hp + 0.01)          # 골 바닥이 될 수 있는 칸: 판 위·땅(돌 윗면은 바닥이 아니다 — 마을 검사와 같음)
    found, seen = [], set()
    for axis in (0, 1):
        Hh = H2 if axis == 0 else H2.T
        N = new if axis == 0 else new.T
        L = (floor if axis == 0 else floor.T)
        for line in range(Hh.shape[0]):
            h = Hh[line]
            d = np.diff(h)
            up = np.flatnonzero(d > 1.0)          # i → i+1 솟음: 틈 오른끝
            dn = np.flatnonzero(d < -1.0)         # i → i+1 꺼짐: 틈 왼끝(i+1 부터)
            if up.size == 0 or dn.size == 0:
                continue
            k = np.searchsorted(up, dn + 1)
            for a, kk in zip(dn, k):
                if kk >= up.size:
                    continue
                b = up[kk]
                w = b - a
                if not 1 <= w <= 9:
                    continue
                seg = slice(a + 1, b + 1)
                if not L[line, seg].all() or (np.abs(np.diff(h[seg])) > 1.0).any():
                    continue
                if not (N[line, a] or N[line, b + 1]):
                    continue
                x, z = (GX0 + a + 1, GZ0 + line) if axis == 0 else (GX0 + line, GZ0 + a + 1)
                key = (axis, round(x / 12), round(z / 12))
                if key not in seen:
                    seen.add(key)
                    found.append((x, z, int(w), "동서" if axis == 0 else "남북"))
    return found


def lone_peaks(F, H2):
    """홀로 선 작은 봉우리(snow_plan4.lone_peaks 와 같은 규칙, 4×4 칸 묶음): 높은 칸부터 물을 빼며 묶어, 더 높은 땅에 닿기 전에
    PEAK_PROM 넘게 내려와야 하는 묶음 중 넓이 < PEAK_AREA 이고 땅 위 높이 < PEAK_TALL 인 것"""
    c = 4
    pz, px = (-NZ) % c, (-NX) % c
    Hs = np.pad(np.where(np.isnan(H2), -1e4, H2), ((0, pz), (0, px)), constant_values=-1e4)
    Gs = np.pad(np.where(np.isnan(F.G), 1e4, F.G), ((0, pz), (0, px)), constant_values=1e4)
    nz, nx = Hs.shape[0] // c, Hs.shape[1] // c
    Hm = Hs.reshape(nz, c, nx, c).max((1, 3))
    Gm = Gs.reshape(nz, c, nx, c).min((1, 3))
    ok = Hm > -1e3
    order = np.argsort(-Hm.ravel(), kind="stable")
    up = np.full(nz * nx, -1, np.int64)
    top = Hm.ravel().copy()
    size = np.zeros(nz * nx, np.int64)
    gnd = Gm.ravel()
    flat = Hm.ravel()
    okf = ok.ravel()
    out = []

    def root(a):
        while up[a] != a:
            up[a] = up[up[a]]
            a = up[a]
        return a
    for cidx in order:
        if not okf[cidx]:
            continue
        h = flat[cidx]
        up[cidx], size[cidx] = cidx, 1
        j, i = divmod(int(cidx), nx)
        for q in ((cidx - 1) if i > 0 else -1, (cidx + 1) if i < nx - 1 else -1, cidx - nx, cidx + nx):
            if q < 0 or q >= nz * nx or up[q] < 0:
                continue
            a, b = root(cidx), root(q)
            if a == b:
                continue
            if (top[a], size[a]) < (top[b], size[b]):
                a, b = b, a
            if top[b] - h > PEAK_PROM and size[b] * c * c < PEAK_AREA and top[b] - gnd[b] < PEAK_TALL:
                bj, bi = divmod(int(b), nx)
                out.append((GX0 + bi * c, GZ0 + bj * c, round(float(top[b]), 1), round(float(top[b] - h), 1), int(size[b] * c * c), bj, bi, float(h)))
            up[b] = a
            size[a] += size[b]
            gnd[a] = min(gnd[a], gnd[b])
    return out


def shave_peaks(F, H):
    """홀로 선 작은 봉우리(lone_peaks 규칙)는 안장 높이로 깎는다 — 판 높이만 낮추므로 6 넘는 단이 새로 생기지 않는다. 깎은 수"""
    c, n = 4, 0
    for _ in range(6):
        Hc = np.where(F.field, H, np.nan)
        town, cl = F.B.K == K_TOWN, F.B.K == K_CLIFF
        Hc[town] = F.TH[town]
        Hc[cl] = F.B.H[cl]
        lp = lone_peaks(F, Hc)
        if not lp:
            break
        pz, px = (-NZ) % c, (-NX) % c
        Hm = np.pad(np.where(np.isnan(Hc), -1e4, Hc), ((0, pz), (0, px)), constant_values=-1e4)
        Hm = Hm.reshape(Hm.shape[0] // c, c, Hm.shape[1] // c, c).max((1, 3))
        for *_, bj, bi, h in lp:
            seen, todo = {(bj, bi)}, [(bj, bi)]
            while todo:
                j, i = todo.pop()
                sl = (slice(j * c, j * c + c), slice(i * c, i * c + c))
                m = F.land[sl] & ~F.path_band[sl] & (H[sl] > h)
                H[sl][m] = h
                for q in ((j + 1, i), (j - 1, i), (j, i + 1), (j, i - 1)):
                    if q not in seen and 0 <= q[0] < Hm.shape[0] and 0 <= q[1] < Hm.shape[1] and Hm[q] > h:
                        seen.add(q)
                        todo.append(q)
            n += 1
        thin = F.land & (H - F.G < MIN_PLATE)
        H[thin] = F.G[thin]
    return n


def path_steps(F):
    """길 가운데 선 걷는 높이(땅·계단)가 한 번에 1.15 넘게 바뀌는 곳"""
    out = []
    for name, w, pts in PATHS:
        prev = None
        for (ax, az), (bx_, bz_) in zip(pts, pts[1:]):
            L = math.hypot(bx_ - ax, bz_ - az)
            for k in range(int(L * 2) + 1):
                x, z = ax + (bx_ - ax) * k / max(L * 2, 1), az + (bz_ - az) * k / max(L * 2, 1)
                j, i = F3.cj(z), F3.ci(x)
                h = F.PW[j, i] if not np.isnan(F.PW[j, i]) else F.G[j, i]
                if np.isnan(h):
                    continue
                if prev is not None and abs(h - prev) > 1.15:
                    out.append((name, round(x), round(z), round(float(prev), 1), round(float(h), 1)))
                prev = h
    return out


def check(F):
    msgs, info = [], []
    B = F.B
    H2 = height2(F)
    F.H2 = H2
    # ① 판·돌이 땅 밖·길·금지 구역 위
    bad = 0
    for p in F.plate:
        i0, i1, j0, j1 = span(*p[:4])
        if (F.path_band[j0:j1, i0:i1] | ~F.land[j0:j1, i0:i1]).any():
            bad += 1
            if bad <= 5:
                msgs.append("① 판이 길·땅 밖에 걸침 (%.0f~%.0f, %.0f~%.0f)" % p[:4])
    for b in F.stone:
        i0, i1, j0, j1 = span(*b[:4])
        if (F.path_band[j0:j1, i0:i1] | ~F.land[j0:j1, i0:i1] | (B.NOGO[j0:j1, i0:i1] != 0)).any():
            bad += 1
            if bad <= 5:
                msgs.append("① 돌이 길·금지·땅 밖에 걸침 (%.0f~%.0f, %.0f~%.0f)" % b[:4])
    # ② 길 위 단차(계단 포함)
    for s in path_steps(F):
        msgs.append("② 길 %s (%d, %d) %.1f → %.1f" % s)
    # ③ 나무 잎 밑(밑동 12·배율 안 판·돌 ≤ 땅 + 6·배율)
    for kind, x, z, sc in tree_list():
        i0, j0, m = disc_mask(x, z, 12 * sc)
        sub = H2[j0:j0 + m.shape[0], i0:i0 + m.shape[1]]
        g0 = F.G[F3.cj(z), F3.ci(x)]
        fm = m & F.field[j0:j0 + m.shape[0], i0:i0 + m.shape[1]]
        if fm.any() and float(np.nanmax(np.where(fm, sub, -1e4))) > g0 + 6 * sc + 0.05:
            msgs.append("③ 나무 (%.0f, %.0f) 잎 밑에 %.1f 솟음 > %.1f" % (x, z, float(np.nanmax(np.where(fm, sub, -1e4))) - g0, 6 * sc))
    # ④ 한 단 > 6 (걷는 칸 앞) — 판이 만든 것은 문제, 구역 벽·마을·벼랑이 금지 구역 앞에 그대로인 것은 알림
    fc = faces(F, H2, RISE_MAX + 0.01)
    for d, x, z, L, r, why in fc:
        if why == "판":
            msgs.append("④ 단 %.1f > 6: %s 면 (%d, %d) 길이 %d" % (r, d, x, z, L))
    F.faces6 = fc
    # ⑤ 틈 1~9
    gp = gaps(F, H2)
    for x, z, w, ax in gp:
        msgs.append("⑤ 틈 %d (%s) %d, %d" % (w, ax, x, z))
    F.gap_list = gp
    # ⑥ 홀로 선 작은 봉우리
    lp = lone_peaks(F, H2)
    for x, z, t, pr, a, *_ in lp:
        msgs.append("⑥ 홀로 선 작은 봉우리 (%d, %d) 높이 %.1f 도드라짐 %.1f 넓이 %d" % (x, z, t, pr, a))
    F.peaks = lp
    # ⑦ 부품 수
    n = 2 * len(F.plate) + 2 * len(F.stair) + len(F.stone_parts)
    F.nparts = n
    if n > PART_CAP:
        msgs.append("⑦ 부품 %d > %d" % (n, PART_CAP))
    # ⑨ 한쪽만 긴 치마(꼭대기 아닌 판 칸이 바로 위 단에서 TREAD_MAX 넘게 멂)
    sk = skirt_cells(F, F.Hp)
    if sk.any():
        jj, ii = np.nonzero(sk)
        msgs.append("⑨ 한쪽만 긴 치마 %d 칸 (예: %d, %d)" % (sk.sum(), GX0 + ii[0], GZ0 + jj[0]))
    # ⑩ 가늘고 긴 판 띠·손가락(폭 FINGER_W 아래로 내민 판)
    O = open_fingers(F, F.Hp)
    fg = F.land & ~F.path_band & (F.Hp > O + 0.3)
    if fg.any():
        jj, ii = np.nonzero(fg)
        msgs.append("⑩ 폭 %d 아래 판 띠·손가락 %d 칸 (예: %d, %d)" % (FINGER_W, fg.sum(), GX0 + ii[0], GZ0 + jj[0]))
    # ⑪ 외톨이 조각(판·벽·마을에 안 닿은 작은 판·돌 덩어리 — ㄱ자 돌 등)
    _, lp = lone_pieces(F, H2)
    for i, x, z, a, npl in lp[:10]:
        msgs.append("⑪ 외톨이 조각 (%d, %d) 넓이 %d (판 칸 %d)" % (x, z, a, npl))
    if len(lp) > 10:
        msgs.append("⑪ 외톨이 조각 그 밖 %d" % (len(lp) - 10))
    F.lone_left = len(lp)
    cov, per = density(F)
    info.append("밀도(81×81 칸, 가장자리 60 넘는 칸): 가장자리 돌 덮임(%) " + spread(cov))
    info.append("밀도: 가장자리 10 당 돌 수 " + spread(per))
    F.dens = (cov, per)
    # ⑧ 반짝임 못 푼 것
    if F.settle_left:
        msgs.append("⑧ 돌 겹침 못 푼 것 %d" % F.settle_left)
    # 알림: 7 넘는 면(돌 뒤) — 까닭별
    f7 = [f for f in fc if f[4] > 7.0]
    by = {}
    for f in f7:
        by.setdefault(f[5], [0, 0])
        by[f[5]][0] += 1
        by[f[5]][1] += f[3]
    info.append("7 넘는 면(돌 놓은 뒤, 걷는 칸 앞): " + (", ".join("%s %d 토막 %d 칸" % (k, v[0], v[1]) for k, v in sorted(by.items())) or "없음"))
    return msgs, info


def density(F, tile=81, min_edge=60):
    """밀도 고름 재기(5판): tile×tile 칸마다 드러난 판 가장자리(솟음 1.2 이상, 길 아님) 길이 E, 그중 돌이 닿은 길이 C, 돌 수 S(가운데 기준).
    → (덮임 % 목록, 가장자리 10 당 돌 수 목록) — E ≥ min_edge 칸만"""
    H, land = F.Hp, F.land
    Hn = np.where(land, H, np.nan)
    SM = np.zeros(H.shape, bool)
    cnt = np.zeros(H.shape, np.int32)
    for b in F.stone:
        i0, i1, j0, j1 = span(*b[:4])
        SM[j0:j1, i0:i1] = True
        cnt[min(NZ - 1, F3.cj((b[2] + b[3]) / 2)), min(NX - 1, F3.ci((b[0] + b[1]) / 2))] += 1
    E = np.zeros(H.shape, np.int32)
    C = np.zeros(H.shape, np.int32)
    for di, dj in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        e = land & ~F.path_band & (Hn - nb(Hn, di, dj, np.nan) >= 1.2)
        E += e
        C += e & (SM | nb(SM, di, dj, False))
    tz, tx = np.arange(0, NZ, tile), np.arange(0, NX, tile)

    def tsum(A):
        return np.add.reduceat(np.add.reduceat(A, tz, 0), tx, 1)
    Et, Ct, St = tsum(E), tsum(C), tsum(cnt)
    ok = Et >= min_edge
    return (100.0 * Ct[ok] / Et[ok]), (10.0 * St[ok] / Et[ok])


def spread(v):
    """퍼짐 한 줄: 가운데값 · 10~90 % 범위 · 변동계수(표준편차/평균)"""
    p10, p50, p90 = np.percentile(v, [10, 50, 90])
    return "가운데 %.1f · 10~90%% %.1f~%.1f · 변동계수 %.2f (칸 %d)" % (p50, p10, p90, float(np.std(v) / max(np.mean(v), 1e-6)), v.size)


def empty_flats(F, side=61):
    """맨 눈 큰 얼룩: 판·돌·길이 없고 높이가 같은 걷는 땅이 side×side 를 다 채우는 자리(나무 둘레 6 은 꾸민 땅) → [(x, z)] 40 칸 묶음마다 하나"""
    bare = F.land & (F.H2 - F.G < 0.3) & ~F.path_band & ~np.isin(F.B.NOGO, (1, 2, 3, 4, 5, 8))
    for kind, x, z, sc in tree_list():
        i0, j0, m = disc_mask(x, z, 6.0)
        bare[j0:j0 + m.shape[0], i0:i0 + m.shape[1]] &= ~m
    hits = []
    lv = np.round(np.where(bare, F.G, -1), 1)
    for h in np.unique(lv[bare]):
        M = (lv == h).astype(np.int32)
        S = np.zeros((NZ + 1, NX + 1), np.int32)
        S[1:, 1:] = M.cumsum(0).cumsum(1)
        win = S[side:, side:] - S[:-side, side:] - S[side:, :-side] + S[:-side, :-side]
        jj, ii = np.nonzero(win == side * side)
        if jj.size:
            cells = np.unique(np.stack([jj // 40, ii // 40], 1), axis=0)
            hits += [(GX0 + int(c[1]) * 40 + side // 2, GZ0 + int(c[0]) * 40 + side // 2) for c in cells]
    return sorted(set(hits))


# ------------------------------------------------------------------ 내보내기
DATA_MARK = ("--@@FIELD4_DATA_BEGIN@@", "--@@FIELD4_DATA_END@@")


def probes(F, step=150):
    """땅 높이 확인 자리: 맨 땅(판·돌·길 없음, 둘레 8 도 같은 높이) — 격자 step 마다 하나(검사용 표본일 뿐, 놓는 자리가 아니다)"""
    out = []
    for z in range(GZ0 + step // 2, GZ0 + NZ, step):
        for x in range(GX0 + step // 2, GX0 + NX, step):
            for dx, dz in ((0, 0), (24, 0), (0, 24), (-24, 0), (0, -24), (40, 40)):
                j, i = F3.cj(z + dz), F3.ci(x + dx)
                if not (8 <= j < NZ - 9 and 8 <= i < NX - 9):
                    continue
                sl = (slice(max(0, j - 8), j + 9), slice(max(0, i - 8), i + 9))
                if F.land[sl].all() and not F.path_band[sl].any() and np.all(np.abs(F.H2[sl] - F.G[j, i]) < 0.01):
                    out.append((x + dx, z + dz, round(float(F.G[j, i]), 2)))
                    break
    return out


def num(v):
    """소수 둘째 자리까지, 끝 0 은 뺀다(5판 — 자료 글자 수 줄이기)"""
    t = "%.2f" % v
    t = t.rstrip("0").rstrip(".")
    return "0" if t in ("-0", "") else t


def emit(F, msgs, info):
    """tools/Snow_Field4_data.luau 를 쓰고, 같은 자료 칸을 tools/Snow_Field4.luau 의 표시 사이에 끼운다"""
    n_low = sum(1 for p in F.plate if p[4] - p[5] <= 1.5)       # 빌더: 이만큼 낮은 판은 눈 상자 하나
    pl = "\n".join(" ".join(map(num, p[:6])) + " %d" % F.over[k] for k, p in enumerate(F.plate))
    sp = "\n".join(" ".join(map(num, b[:6])) + " %d" % b[6] for b in F.stone_parts)
    sr = "\n".join("%.2f %.2f %.2f %.2f %.2f %.2f %.2f %s" % (s[1], s[2], s[3], s[4], s[5], s[6], s[7], s[0]) for s in F.stair)
    pr = "\n".join("%.1f %.1f %.2f" % p for p in probes(F))
    tr = "\n".join("%s %.1f %.2f %.1f %d %.2f" % (k, x, float(F.G[F3.cj(z), F3.ci(x)]) - 0.1, z, yaw, sc) for k, x, z, yaw, sc in TREES_ADD)
    nparts = 2 * len(F.plate) - n_low + 2 * len(F.stair) + len(F.stone_parts)
    head = [
        "-- Snow_Field4_data.luau — tools/snow_field4_plan.py 가 뽑는다(손으로 고치지 말고 snow_field4_plan.py 를 고쳐 다시 뽑는다). 설원 필드 4판 지형.",
        "-- 좌표는 월드 스터드(x 동, z 남), 높이는 월드 y. 땅은 파지 않는다 — 전부 그 자리 걷는 눈(G) 위에 얹고 밑은 G - 0.5.",
        "-- 줄마다 빈칸으로 나눈 수(긴 글자열 — 큰 표 상수 한도를 피하려고). 빌더가 처음에 풀어 읽는다.",
        "-- D.PLATES  x0 x1 z0 z1 윗면 밑 넘침   바위 판(몸 + 윗면 눈). 넘침 = 눈이 0.15 넘치는 변 비트(1 서 2 동 4 북 8 남)",
        "-- D.STONES  x0 x1 z0 z1 밑 위 톤      돌 겹 상자(톤 0 눈 · 1~3 바위 톤 ×0.86 ×1.00 ×1.14 — Snow_Town3 돌과 같다)",
        "-- D.STAIRS  가운데x z 돌림(도) 길이 폭 윗면 밑 길이름   길 계단 디딤(돌림 0 = 길이가 +z 쪽, 시계 반대로 +)",
        "-- D.PROBE   x z G                   땅 높이 확인 자리(걷는 눈 윗면 G)",
        "-- D.TREES   틀 x y z 돌림 배율       5판 나무(ForestKit 틀 복제, 잎 눈색 — Snow_Field 의 옛 나무와 같은 양식). y = 걷는 눈 - 0.1",
        "-- 부품 %d (판 %d · 계단 %d · 돌 %d) + 나무 %d 그루 · 검사 문제 %d" % (nparts, 2 * len(F.plate) - n_low, 2 * len(F.stair),
                                                                   len(F.stone_parts), len(TREES_ADD), len(msgs)),
        "-- 옛 바위 %s (%d 부품): %s" % OLD_ROCKS,
        "local D = {}",
        "D.OLD_ROCKS = \"%s\"" % OLD_ROCKS[0],
        "D.NPARTS = %d" % nparts,
        "D.PLATES = [[\n%s\n]]" % pl,
        "D.STONES = [[\n%s\n]]" % sp,
        "D.STAIRS = [[\n%s\n]]" % sr,
        "D.PROBE = [[\n%s\n]]" % pr,
        "D.TREES = [[\n%s\n]]" % tr,
    ]
    block = "\n".join(head)
    with open(os.path.join(HERE, "Snow_Field4_data.luau"), "w", encoding="utf-8", newline="\n") as f:
        f.write(block + "\nreturn D\n")
    bp = os.path.join(HERE, "Snow_Field4.luau")
    if os.path.exists(bp):
        src = open(bp, encoding="utf-8").read()
        a, b = src.index(DATA_MARK[0]), src.index(DATA_MARK[1])
        src = src[:a + len(DATA_MARK[0])] + "\n" + block + "\n" + src[b:]
        with open(bp, "w", encoding="utf-8", newline="\n") as f:
            f.write(src)
    return nparts


if __name__ == "__main__":
    t0 = time.time()
    F = build()
    msgs, info = check(F)
    n = emit(F, msgs, info)
    render(F, os.path.join(HERE, "snow_field4_plan.png"), sc=0.5)
    ef = empty_flats(F, 81)
    print("설원 필드 5판: 판 %d · 계단 디딤 %d · 돌 %d(메움 %d, 후보 %d, 길에서 %.0f 까지) → 부품 %d / %d · 나무 +%d(모두 %d)" % (
        len(F.plate), len(F.stair), len(F.stone), len(F.fill), F.stone_cand, F.stone_cut, n, PART_CAP, len(TREES_ADD), len(tree_list())))
    print("산 줄 %d(손 더함 %d) · 뻗댐 고침 %d 바퀴: 손가락·띠 깎은 칸 %d · 치마 깎은 칸 %d · 외톨이 봉우리 %d · 외톨이 돌 %d · 뺀 돌(메울 수 없는 골) %d · 맨 눈 81×81 자리 %d" % (
        len(F.massif), len(MASSIF_ADD), F.rounds, F.fingered, F.skirted, F.shaved, F.lone_cut, F.pruned, len(ef)))
    print("검사: 문제 %d" % len(msgs))
    for m in msgs[:30]:
        print("  " + m)
    for i in info:
        print("  알림: " + i)
    print(" · ".join(F.notes), "· 모두 %.0fs" % (time.time() - t0))
