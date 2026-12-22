# -*- coding: utf-8 -*-
"""symbols/buster.py — 전쟁광의 버스터 소드(게임 Bloodsword 모델 1:1). 내려찍기·종막이 같이 쓴다"""
import numpy as np
from gear import aim, whole
from lib import mat


def buster(z, edge, at, tone=0.34, metal=0.7):
    """z = 자루 → 칼끝, edge = 날이 보는 쪽. tone·metal 은 날 몸의 밝기(빛을 등질 때 올린다). 국소 z -1.15(자루 끝) → 5.30(칼끝), 날 폭 약 1.5"""
    R = aim(z, edge)
    ax = R[:, 2]
    steel = mat("BSteel", tone, 0.35, metal, axis=ax, sep=0.95)
    worn = mat("BEdge", 0.95, 0.3, 0.4, axis=ax, sep=0.9, line=0.85)
    iron = mat("BIron", 0.20, 0.4, 0.7, axis=ax, sep=0.8)
    lea = mat("BLeather", 0.30, 0.7, axis=ax, sep=0.75)
    cord = mat("BCord", 0.36, 0.7, axis=ax, red=True, sep=0.75)
    rune = mat("BRune", 1.0, 0.8, hatch=False, line=0.5, crease=False)      # 새긴 룬은 붉은 빛 대신 흰 홈(피 홈으로 읽히지 않게)
    return whole("Bloodsword_Main", dict(BloodSteel=steel, WornEdge=worn, BlackIron=iron, DarkLeather=lea, BloodCord=cord, BloodRune=rune), R, at, name="Bs")


__all__ = ["buster", "np"]
