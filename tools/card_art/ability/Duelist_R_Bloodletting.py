# -*- coding: utf-8 -*-
"""방혈 — 결투장 봉투의 한 귀를 꿰뚫어 탁자에 꽂힌 레이피어(온 길이, 게임 비율), 그 옆에서 둘로 쪼개진 검은 봉랍(피 대신 봉랍이 터진다).
안전선: 칼은 종이에만 박는다 — 봉랍을 꿰뚫지 않는다. 봉랍은 먹색, 붉은 강조는 칼자루 끈에만"""
from lib import mat
from props import A, envelope, look, paper, rot, seal, toward, true_rapier, unit


def build():
    look(el=27, az=0, lens=60, gamma=1.15)
    Rz = rot((0, 0, 1), -10)
    at = A(0.62, 0, 0)
    top = envelope("Env", at, Rz, 3.1, 2.0, paper("Paper", 0.93), paper("Flap", 0.86, axis=(1, 0.3, 0)), apex=(0.22, -0.10))
    wax = mat("Wax", 0.40, 0.45, axis=(0.2, 1, 0.3), sep=0.8, line=0.9)
    seal("Seal", top, Rz @ rot((0, 0, 1), 20), 0.47, wax, emblem="star", split=(20, 0.20, 7), seed=3)
    # 칼: 왼쪽 위에서 비스듬히 내리꽂혀 봉투 왼쪽 귀를 지나 탁자에 박혔다(끝 0.2 만큼)
    d = unit(A(0.62, 0.10, -0.95))
    true_rapier(toward(d, A(0.5, -1, 0.2)), at + A(-0.62, 0.32, -0.20) - d * 4.62)
