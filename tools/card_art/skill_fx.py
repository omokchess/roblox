# -*- coding: utf-8 -*-
"""
skill_fx.py — 스킬 카드 그림 위에 얹는 잉크 효과(2026-12-11). card_skill.ink_art 가 부른다.

함수 꼴: fx(img, mk, seed)
  img  RGBA 900x900 잉크 그림(캐릭터는 이미 그려져 있음) — ImageDraw 로 덧그린다
  mk   skill_pose.py 가 준 화면 자리(픽셀): mk["Head"][0], mk["RArm"][0], 무기 조각 이름별(예: 도끼 "Edge", 칼 "Blade"…), mk["Ground"][0]
  seed 같은 그림이 늘 같게
규칙(사용자 이펙트 철학 E1~E4 와 그림체):
  - 잉크 두 색만: 검은 잉크 INK, 붉은 잉크 RED(피·불·위험). 금 등급이라고 효과를 늘리지 않는다(등급은 종이 상태로).
  - 빛 번짐·그라데이션·네온 금지. 붓 획(stroke)·빗금·점·모난 조각으로.
  - 효과는 그 스킬이 실제로 하는 일(맞는 자리·궤적)만. 캐릭터를 가리지 않게.
"""
import math
import random

from PIL import ImageDraw

from card_skill import INK, RED, bez, stroke


def fx_bloodcrash(img, mk, seed):
    """분쇄: 머리 위에서 내리찍은 길(붉은 마른 붓 획) + 날이 박힌 땅 갈라짐 + 튀는 돌 조각·핏방울"""
    d = ImageDraw.Draw(img)
    rng = random.Random(seed)
    ix, iy = mk["Edge"][0]
    hx, hy = mk["Head"][0]
    ix += 6
    iy += 10
    # 내리찍은 길: 머리 위 뒤쪽에서 날까지 큰 호
    top = (hx - 40, hy - 170)
    path = bez(top, (ix + 120, hy - 150), (ix + 4, iy - 18), 80)
    for k in range(6):
        o = (k - 2.5) * 4.2
        pts = [(x + o, y + o * 0.3) for x, y in path]
        cut = rng.randint(55, 80)
        stroke(d, pts[rng.randint(0, 12):cut], 0.6, 3.0 + (2.5 - abs(k - 2.5)) * 1.6, RED + (215,))
    # 갈라짐: 땅을 따라(납작한 타원 방향) 꺾이며 뻗는 금
    for k in range(11):
        a = math.radians(k * 33 + rng.uniform(-10, 10))
        x, y = ix, iy
        pts = [(x, y)]
        for _ in range(rng.randint(3, 6)):
            a += rng.uniform(-0.45, 0.45)
            ln = rng.uniform(16, 38)
            x += math.cos(a) * ln
            y += math.sin(a) * ln * 0.34
            pts.append((x, y))
        stroke(d, pts, 4.5, 0.8, INK + (240,))
    # 튀는 돌 조각(잉크 모난 덩이)
    for _ in range(14):
        a = math.radians(rng.uniform(-165, -15))
        r = rng.uniform(30, 120)
        x, y = ix + math.cos(a) * r, iy + math.sin(a) * r * 0.8
        s_ = rng.uniform(3, 8)
        poly = [(x + math.cos(t) * s_ * rng.uniform(0.6, 1.3), y + math.sin(t) * s_ * rng.uniform(0.6, 1.3)) for t in (j * 2.1 for j in range(3))]
        d.polygon(poly, fill=INK + (235,))
    # 핏방울
    for _ in range(22):
        a = math.radians(rng.uniform(-170, -10))
        r = rng.uniform(14, 100)
        x, y = ix + math.cos(a) * r * 1.2, iy + math.sin(a) * r * 0.7
        s_ = rng.uniform(1.5, 7) * (1.25 - r / 120)
        d.ellipse((x - s_, y - s_, x + s_, y + s_), fill=RED + (230,))


FX = {
    "bloodcrash": fx_bloodcrash,
}
