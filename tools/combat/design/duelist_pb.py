"""결투사 검 끝을 쏘아라(가토츠) 겨눔 자세 — 2026-12-11 모션 리워크(회사/모션_이펙트_리워크_사양.md M3·M5·M6).
옛 DRAW 는 오른팔을 머리 위로 거의 곧게(올림 75°) 세웠다 — R6 팔 = 팔뚝으로 보면 '윗팔이 있어야 나오는 각'.
→ 활시위를 당기듯 오른팔(팔뚝)을 뒤·위로 38° 만 들어 손을 눈높이 오른쪽 뒤에 두고, 칼은 적을 향해 수평(머리에서 1.1 떨어져 지나감).
  DRAW    겨눔 [중]
  DRAW_B  조준 [약] — 몸을 더 감고(돌기 -45) 낮춤
  DRAW_C  떨림 [약→강 직전] — 한 번 더 감아 무게를 뒷발에 다 싣는다(M5 준비 동작이 끝까지 이어짐)
왼팔은 칼끝을 따라 적 얼굴을 가리킨다(조준선, point_arm).
쓰는 법: python duelist_pb.py → Luau 줄"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from twohand import *  # noqa: F401,F403
from duelist_fbp import arm_to, blade_to, out

ARM_DIR = (0.5, 0.65, 0.7)  # 어깨에서 뒤·위·바깥(올림 약 38°)
AIM = (0, 1.2, -9)  # 왼손이 가리키는 적 얼굴
OLD_W = (0, 0, 0, -162, 0, 27.7)  # 옛 표기 — 같은 회전 중 가까운 표기로(오일러로 한 바퀴 돌지 않게)


def draw(ry, y, z, torso, head, rleg, lleg):
    P = {"Root": (0, y, z, 0, ry, 0), "Torso": torso, "Head": head, "RLeg": rleg, "LLeg": lleg, "RArm": (190, 10, 30), "LArm": (122, 11, 0)}
    P["RArm"], e = arm_to(P, "R", ARM_DIR)
    h = hand(P, "R")
    P["W"] = near(blade_to(P, sub((h[0] * 0.4, h[1] - 0.15, -9), h)), OLD_W)
    P["LArm"] = point_arm(P, "L", AIM)
    return P, e


if __name__ == "__main__":
    for nm, args in (
        ("DRAW", (-42, -0.6, 0.6, (-4, -10, 0), (0, 50, 0), (-24, 0, 12), (30, 30, -12))),
        ("DRAW_B", (-45, -0.65, 0.66, (-7, -11, 0), (2, 52, 0), (-27, 0, 12), (33, 30, -12))),
        ("DRAW_C", (-49, -0.7, 0.71, (-10, -13, 1), (4, 55, -1), (-30, 0, 12), (36, 30, -12))),
    ):
        P, e = draw(*args)
        out(nm, P, f"(팔 어긋남 {e:.3f})")
