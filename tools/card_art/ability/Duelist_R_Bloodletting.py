# -*- coding: utf-8 -*-
"""방혈 — 결투장 봉투를 꿰뚫어 탁자에 꽂힌 레이피어, 그 앞에서 둘로 쪼개진 검은 봉랍(피 대신 봉랍이 터진다).
안전선: 칼은 종이에만 박는다 — 봉랍을 꿰뚫지 않는다. 봉랍은 먹색, 붉은 강조는 칼자루 끈에만
(갈라진 붉은 덩이는 검은 바탕에서 보면 살로 읽힐 수 있어서)"""
import numpy as np
from props import A, envelope, paper, rapier, rot, seal, toward, unit
from lib import OPT, mat


def build():
    OPT.update(el=34, az=-6, lens=75, sep=11.5, fill=0.80, gamma=1.15, sky=0.8, amb=0.5, zj=0.02, crease=0.12)
    Rz = rot((0, 0, 1), -9)
    top = envelope("Env", A(0, 0, 0), Rz, 2.7, 1.75, paper("Paper", 0.93), paper("Flap", 0.86, axis=(1, 0.3, 0)), apex=(0.18, -0.10))
    wax = mat("Wax", 0.40, 0.45, axis=(0.2, 1, 0.3), sep=0.8, line=0.9)
    seal("Seal", top, Rz @ rot((0, 0, 1), 20), 0.41, wax, emblem="star", split=(20, 0.17, 7), seed=3)
    # 칼: 왼쪽 위에서 비스듬히 내리꽂혀 봉랍에서 떨어진 왼쪽 윗귀를 지나 탁자에 박혔다
    d = unit(A(0.42, 0.22, -1))
    R = toward(d, A(0.6, -1, 0))
    rapier(R, top + A(-0.80, 0.50, 0) - d * 2.70, short=0.55, grip_red=True)
