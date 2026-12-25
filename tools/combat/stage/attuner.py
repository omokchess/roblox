# -*- coding: utf-8 -*-
"""조율자 — 땅에 닿지 않고 떠서, 앞으로 모은 두 손 사이의 별을 고요히 내려다본다(사용자 기본자세). 손짓은 지휘자처럼 크고 느리고, 별은 늘 손보다 반 박자 무겁게 따라온다."""
from stage import *

B = STANCE["Attuner"]
Y = 1.94


def fl(dy=0, x=0, z=0, lean=0, yaw=0, roll=0, look=(-16, 0), r=4, l=-12, P=B):
    """떠 있는 몸 + 매달린 두 다리(r·l = 정강이가 뒤로 처진 각)"""
    return dangle(body(P, x, Y + dy, z, lean=lean, yaw=yaw, roll=roll, look=look), r, l)


def hs(P, r, l, er=(0, 0, 0), el=(0, 0, 0)):
    return arm(arm(P, "R", r, er), "L", l, el)


IN = nudge(carry(B, B), y=.16, lean=-2, look=(3, 0), arms=3)
IN = copy(IN, RLeg=(B["RLeg"][0] + V(0, .16, 0), B["RLeg"][1] @ rot(-3, 0, 0)), LLeg=(B["LLeg"][0] + V(0, .16, 0), B["LLeg"][1] @ rot(-4, 0, 0)))
OUT = nudge(B, y=-.08, lean=1, look=(-3, -3), arms=-2)
OUT = copy(OUT, RLeg=(B["RLeg"][0] + V(0, -.08, 0), B["RLeg"][1] @ rot(3, 0, 0)), LLeg=(B["LLeg"][0] + V(0, -.08, 0), B["LLeg"][1] @ rot(2, 0, 0)))

# 들림: 버둥대지 않는다 — 물에 뜬 듯 팔다리가 느리게 흐른다
HL = hs(fl(0, x=-.15, lean=-10, yaw=-18, roll=6, look=(18, 0), r=-10, l=12), (2.2, .35, -.9), (-2.15, .75, -.8), (.2, .1, 0), (-.2, .15, 0))
HR = hs(fl(0, x=.15, lean=-6, yaw=-14, roll=-6, look=(12, 6), r=10, l=-8), (2.1, .8, -.85), (-2.2, .3, -.9), (.2, .15, 0), (-.2, .1, 0))

# 내려놓임: 발끝이 땅에 닿을 만큼 가라앉았다가 다시 떠오른다
SINK = hs(fl(-1.85, z=0, lean=16, yaw=-20, look=(-24, 0), r=26, l=12), (1.95, -.25, -1.15), (-1.95, -.1, -1.2), (.15, 0, 0), (-.15, 0, 0))
SINK2 = hs(fl(-1.98, lean=20, yaw=-20, look=(-28, 0), r=34, l=18), (2.1, .05, -1.05), (-2.1, .15, -1.1), (.15, 0, 0), (-.15, 0, 0))

HIT1 = hs(fl(-.25, z=.6, lean=24, yaw=-28, roll=6, look=(-30, -8), r=-26, l=-14), (1.35, .55, -1.6), (-1.15, .35, -1.7), (.1, 0, -.1), (-.1, 0, -.1))
HIT2 = hs(fl(-.1, z=.75, lean=6, yaw=-26, look=(-4, 0), r=12, l=2), (1.5, .3, -1.5), (-1.25, .1, -1.6), (.1, 0, 0), (-.1, 0, 0))

GUARD = hs(fl(-.35, z=.3, lean=12, yaw=-24, look=(-4, 0), r=-10, l=-24), (.85, .75, -1.85), (-.75, .95, -1.85), (.1, 0, -.2), (-.05, 0, -.2))
GUARD0 = hs(fl(-.1, z=.1, lean=-4, yaw=-10, look=(-4, 0), r=2, l=-10), (.6, .2, -1.05), (-.6, .3, -1.05), (.2, -.3, .1), (-.2, -.3, .1))
GUARDB = nudge(GUARD, z=.2, lean=-4)

DODGE = hs(fl(-.35, x=-1.7, z=.3, lean=4, yaw=-10, roll=22, look=(-8, 0, 6), r=6, l=-4), (1.7, .1, -1.2), (-2.35, .4, -.6), (.1, 0, 0), (-.2, .1, 0))
DODGE2 = hs(fl(-.2, x=-1.8, z=.35, lean=2, yaw=-14, roll=8, look=(-8, 0, 2), r=0, l=-10), (1.35, .15, -1.45), (-1.8, .3, -1.1), (.1, 0, 0), (-.1, 0, 0))

# 별 하나 꺼내기: 왼손이 별무리를 허리로 눌러 두고, 오른손이 별 하나를 천천히 들어 올린다
PICK = hs(fl(.05, lean=-2, yaw=-26, look=(2, -4), r=6, l=-10), (.95, 1.35, -1.65), (-.75, -.45, -1.35), (.1, .1, -.2), (-.1, -.1, 0))

# 메그레즈: 별을 왼 어깨 쪽으로 무겁게 끌고 갔다가, 온몸을 틀며 오른쪽으로 뿌린다
MGL = hs(fl(-.1, z=.15, lean=6, yaw=34, roll=6, look=(-6, 4), r=12, l=-2), (-.55, .85, -1.55), (-1.75, .1, -.75), (-.1, 0, -.3), (-.15, 0, 0))
MGL2 = hs(fl(-.16, z=.22, lean=8, yaw=42, roll=8, look=(-6, 4), r=14, l=0), (-.7, .8, -1.45), (-1.85, .05, -.6), (-.1, 0, -.3), (-.15, 0, 0))
MGR = hs(fl(.05, z=-.4, lean=10, yaw=-22, roll=-8, look=(-4, 0), r=-28, l=-36), (2.0, 1.0, -1.75), (-1.75, .2, -.55), (.35, .05, -.2), (-.1, 0, -.1))
MGR2 = nudge(MGR, y=.05, yaw=-6, lean=-4)

# 메라크: 왼 무릎 아래까지 끌어내렸다가 오른쪽 위로 퍼 올리듯 휘두른다. 그은 선은 주먹을 쥘 때마다 터진다
MLO = hs(fl(-.5, z=.1, lean=26, yaw=30, roll=4, look=(-22, 4), r=22, l=8), (-.45, -.75, -1.6), (-1.75, -.35, -.75), (-.1, 0, -.3), (-.15, 0, 0))
MLO2 = hs(fl(-.62, z=.14, lean=30, yaw=38, roll=6, look=(-24, 4), r=26, l=12), (-.6, -.85, -1.5), (-1.85, -.3, -.6), (-.1, 0, -.3), (-.15, 0, 0))
MUP = hs(fl(.35, z=-.25, lean=-18, yaw=-42, roll=-6, look=(10, 0), r=-14, l=-26), (2.15, 2.25, -1.05), (-1.35, -.1, -1.25), (.25, .4, -.15), (-.1, 0, 0))
MOPEN = hs(fl(.2, lean=-6, yaw=-34, look=(-2, 0), r=2, l=-14), (1.55, 1.15, -1.75), (-.95, .25, -1.65), (.1, .05, -.2), (-.05, 0, -.1))
MTICK = hs(fl(.16, lean=-3, yaw=-32, look=(-4, 0), r=4, l=-12), (1.45, .85, -1.6), (-.95, .2, -1.55), (.1, .05, -.1), (-.05, 0, -.1))
MRISE = hs(fl(.35, z=.1, lean=-12, yaw=-30, look=(2, 0), r=8, l=-8), (1.75, 1.85, -1.35), (-1.45, 1.35, -1.45), (.15, .3, -.1), (-.1, .15, -.1))
MCRUSH = hs(fl(-.15, z=-.2, lean=22, yaw=-22, look=(-10, 0), r=-16, l=-30), (.55, -.15, -1.55), (-.5, -.05, -1.6), (.15, -.1, -.1), (-.15, -.1, -.1))

# 알리오스: 별을 진영 위로 띄우고, 팔을 그을 때마다 별이 가로지른다 — 크고 느린 획에서 점점 잦은 획으로, 마지막은 두 손으로
ALUP = hs(fl(.25, z=.1, lean=-12, yaw=-20, look=(10, 0), r=8, l=-8), (1.25, 2.3, -1.25), (-.95, .55, -1.6), (.1, .4, -.2), (-.05, 0, -.1))
A1 = hs(fl(-.05, z=-.2, lean=14, yaw=16, roll=6, look=(-6, 0), r=-14, l=-28), (-.55, -.05, -1.8), (-1.75, .35, -.7), (-.1, 0, -.4), (-.1, 0, 0))
A2 = hs(fl(.1, z=-.1, lean=-4, yaw=-40, roll=-6, look=(0, 0), r=-6, l=-20), (2.5, 1.25, -1.0), (-.65, .35, -1.75), (.3, .1, -.1), (0, 0, -.3))
A3 = hs(fl(.05, z=-.15, lean=8, yaw=-50, roll=-4, look=(-4, 0), r=-10, l=-24), (1.75, -.25, -1.05), (.45, .85, -1.75), (.1, 0, 0), (.2, 0, -.4))
A4 = hs(fl(.1, z=-.1, lean=-2, yaw=24, roll=6, look=(-2, 0), r=-4, l=-18), (.95, .6, -1.8), (-2.45, 1.2, -.95), (0, 0, -.25), (-.3, .1, -.1))
A5 = hs(fl(0, z=-.15, lean=10, yaw=-6, roll=0, look=(-4, 0), r=-10, l=-24), (.35, .15, -1.9), (-1.65, .9, -1.15), (-.1, 0, -.4), (-.1, 0, 0))
AUP = hs(fl(.4, z=.05, lean=-16, yaw=-18, look=(8, 0), r=10, l=-6), (1.35, 2.45, -.85), (-1.25, 2.45, -.9), (.1, .5, -.1), (-.1, .5, -.1))
AEND = hs(fl(-.25, z=-.35, lean=26, yaw=-16, look=(-12, 0), r=-22, l=-36), (1.35, -.45, -1.6), (-1.25, -.4, -1.65), (.05, 0, -.1), (-.05, 0, -.1))

# 셉텐트리오네스: 두 손을 왼 허리에 모아 → 하늘로 풀어 올리고 → 별마다 한 손씩 끌어내리고 → 두 팔로 하늘을 내려친다
SLO = hs(fl(-.45, z=.1, lean=22, yaw=26, roll=6, look=(-22, 4), r=22, l=8), (-.75, -.35, -1.35), (-1.35, -.55, -1.1), (-.1, 0, -.3), (-.1, 0, 0))
SUP = hs(fl(.5, lean=-18, yaw=-18, look=(34, 0), r=-10, l=10), (1.45, 2.65, -.55), (-1.45, 2.6, -.6), (.05, .6, 0), (-.05, .6, 0))
SR = hs(fl(.45, lean=-10, yaw=-34, roll=-4, look=(24, 0), r=-4, l=-14), (1.75, .75, -1.6), (-1.55, 2.5, -.6), (.1, 0, -.1), (-.05, .55, 0))
SL = hs(fl(.45, lean=-10, yaw=8, roll=4, look=(24, 0), r=-4, l=-14), (1.55, 2.5, -.6), (-1.65, .75, -1.6), (.05, .55, 0), (-.1, 0, -.1))
SGA = hs(fl(.75, z=.1, lean=-24, yaw=-18, look=(30, 0), r=22, l=8), (1.05, 2.75, -.35), (-1.0, 2.75, -.35), (0, .7, .1), (0, .7, .1))
SDN = hs(fl(-.5, z=-.5, lean=34, yaw=-18, look=(-14, 0), r=-26, l=-42), (.85, -.55, -1.65), (-.8, -.5, -1.7), (.05, 0, -.1), (-.05, 0, -.1))

PRAY = hs(fl(-.1, lean=8, yaw=-20, look=(-26, 0), r=14, l=2), (.45, .2, -1.25), (-.4, .15, -1.25), (.25, -.35, -.1), (-.25, -.35, -.1))
PRAYIN = hs(fl(.2, lean=-8, yaw=-20, look=(12, 0), r=4, l=-10), (1.15, .75, -1.5), (-1.1, .75, -1.5), (.15, -.05, -.1), (-.15, -.05, -.1))

AT = [1.05 + d for d in (0, .5, .95, 1.15, 1.3, 1.45, 1.6, 1.75, 1.9, 2.05)]
AP = [A1, A2, A3, A4, A5, A2, A1, A3, A4, AEND]
al = [(0, B, ""), (.4, PICK, "[중] 별 하나를 들어 올림"), (.78, ALUP, "[중] 진영 위로 띄움"), (.97, nudge(ALUP, lean=-3), "[약]"), (AT[0], A1, "[강] 1", "snap")]
for i in range(1, 10):
    if i < 3 or i == 9:
        al.append((AT[i] - (.1 if i < 3 else .07), nudge(AP[i - 1], lean=-2, yaw=3) if i < 3 else AUP, "[약]"))
    al.append((AT[i], AP[i], "[%s] %d" % ("강" if i in (1, 2, 9) else "중", i + 1), "snap" if i < 3 or i == 9 else "thru"))
al += [(3.5, nudge(AEND, lean=-6, y=.1), "[약] 버팀"), (3.75, nudge(AEND, lean=-6, y=.1), "")]
SEPT = [(1.47, 4, 1, .55, SR), (2.02, 5, 2, .35, SL), (2.37, 3, 3, .35, SR), (2.72, 1, 4, .55, SL), (3.27, 6, 5, .3, SR), (3.57, 2, 6, .3, SL), (3.87, 7, 7, .35, SR)]

M = [
    Motion("Idle", [(0, B, ""), (1.7, IN, "[약] 떠오름"), (3.4, OUT, "[약] 가라앉음"), (4.5, B, "")], [(1.6, "Fx", dict(n="StarTwinkle"))], loop=True, smooth=True, note="대기: 떠서 두 손 사이의 별을 내려다본다(사용자 기본자세)"),
    Motion("Held", [(0, HL, ""), (1.8, HR, ""), (3.6, HL, "")], [(0, "Orbs", dict(mode="Orbit"))], loop=True, smooth=True, note="들림: 버둥대지 않고 물에 뜬 듯 흐른다"),
    Motion("Drop", [(0, mix(B, SINK, .6), ""), (.12, SINK, "[중] 발끝이 닿음", "snap"), (.45, SINK2, "[약] 가라앉음"), (1.15, B, "[중] 다시 떠오름")], [(.1, "Fx", dict(n="Touchdown")), (.3, "Orbs", dict(mode="Orbit"))], note="내려놓임: 발끝이 닿을 만큼 가라앉았다 떠오른다", extra="BlendIn = 0.05;BlendOut = 0.3"),
    Motion("Hit", [(0, mix(B, HIT1, .3), ""), (.09, HIT1, "[강] 밀려남", "snap"), (.36, HIT2, "[약] 미끄러짐"), (.85, B, "[중] 되돌아옴")], [(.02, "Fx", dict(n="StarScatter"))], note="피격: 떠 있던 몸이 접힌 채 뒤로 밀린다", extra="BlendIn = 0.02;BlendOut = 0.25"),
    Motion("Guard", [(0, GUARD0, ""), (.1, GUARD, "[강] 두 손바닥을 내밂", "snap"), (.26, GUARDB, "[약] 밀림"), (.65, GUARD, "")], [(0, "Orbs", dict(mode="Shield")), (.08, "Fx", dict(n="StarShield")), (.6, "Orbs", dict(mode="Orbit"))], note="방어: 두 손바닥을 내밀어 별 방패를 민다", extra="BlendIn = 0.03;BlendOut = 0.35"),
    Motion("Dodge", [(0, mix(B, DODGE, .3), ""), (.12, DODGE, "[강] 비껴 흐름", "snap"), (.5, DODGE2, "[약]"), (1.05, B, "[중]")], [(.04, "Fx", dict(n="StarBlink"))], note="회피: 별빛처럼 옆으로 흐른다", extra="BlendIn = 0.02;BlendOut = 0.25"),
    Motion("Skills.Megrez", [(0, B, ""), (.4, PICK, "[중] 별 하나를 들어 올림"), (.82, MGL, "[중] 왼쪽으로 끌고 감"), (1.06, MGL2, "[약] 더 감아 멈춤"), (1.14, MGR, "[강] 뿌림", "snap"), (1.6, MGR2, "[약] 버팀"), (1.85, MGR2, "")],
           [(.12, "Orbs", dict(mode="Pick", star=1)), (.14, "Fx", dict(n="TeleGrab", star=1)), (1.1, "Fx", dict(n="MegrezFling")), (1.28, "Hit", dict(i=1, fx="StarHit")), (1.29, "Stop", dict(d=.06)), (1.29, "Shake", dict(a=.32, d=.25)), (1.6, "Free", {}), (1.78, "Orbs", dict(mode="Orbit"))],
           note="메그레즈: 별 하나를 들어 왼 어깨 쪽으로 무겁게 끌고 갔다가, 온몸을 틀며 오른쪽으로 뿌린다", extra="BlendOut = 0.4"),
    Motion("Skills.Merak", [(0, B, ""), (.4, PICK, "[중] 별 하나를 들어 올림"), (.84, MLO, "[중] 왼쪽 아래로 끌어내림"), (1.06, MLO2, "[약] 더 눌러 멈춤"), (1.15, MUP, "[강] 퍼 올림", "snap"), (1.5, MOPEN, "[약] 손을 폄"), (1.65, MTICK, "[중] 쥔다", "snap"), (1.75, MOPEN, "[약]", "thru"), (1.81, MTICK, "[중]", "snap"),
                            (1.91, MOPEN, "[약]", "thru"), (1.97, MTICK, "[중]", "snap"), (2.07, MOPEN, "[약]", "thru"), (2.13, MTICK, "[중]", "snap"), (2.32, MRISE, "[중] 두 손을 벌림"), (2.4, MCRUSH, "[강] 두 주먹을 움켜쥠", "snap"), (2.8, nudge(MCRUSH, y=.08, lean=-5), "[약] 버팀"), (3.0, MCRUSH, "")],
           [(.12, "Orbs", dict(mode="Pick", star=2)), (.14, "Fx", dict(n="TeleGrab", star=2)), (1.12, "Fx", dict(n="MerakDash")), (1.27, "Hit", dict(i=1, fx="MerakPass")), (1.28, "Shake", dict(a=.3, d=.25))]
           + [(t, "Hit", dict(i=i + 2, fx="MerakBurst")) for i, t in enumerate((1.65, 1.81, 1.97, 2.13, 2.4))] + [(2.41, "Stop", dict(d=.07)), (2.41, "Shake", dict(a=.5, d=.35)), (2.5, "Orbs", dict(mode="Orbit")), (2.75, "Free", {})],
           note="메라크: 별을 왼 무릎 아래까지 끌어내렸다가 오른쪽 위로 퍼 올려 행을 꿰뚫고, 손을 쥘 때마다 그은 선이 터진다", extra="BlendOut = 0.4"),
    Motion("Skills.Alioth", al, [(.12, "Orbs", dict(mode="Pick", star=3)), (.14, "Fx", dict(n="TeleGrab", star=3)), (round(AT[0] - .2, 3), "Fx", dict(n="AliothLaunch"))]
           + [(round(t, 3), "Hit", dict(i=i + 1, fx="AliothStrike")) for i, t in enumerate(AT)] + [(round(t + .001, 3), "Shake", dict(a=.45 if i == 9 else .15, d=.3 if i == 9 else .1)) for i, t in enumerate(AT)] + [(3.18, "Fx", dict(n="AliothReturn")), (3.4, "Orbs", dict(mode="Orbit")), (3.5, "Free", {})],
           note="알리오스: 별을 진영 위로 띄우고 팔을 그을 때마다 별이 가로지른다. 크고 느린 획에서 점점 잦게, 마지막은 두 팔로 내린다", extra="BlendOut = 0.4"),
    Motion("Skills.Septentriones", [(0, B, ""), (.26, SLO, "[중] 두 손을 왼 허리에 모음"), (.48, nudge(SLO, y=-.08, lean=4), "[약]"), (.62, SUP, "[강] 하늘로 풀어 올림", "snap"), (1.3, nudge(SUP, y=.12), "[약] 떠오름")]
           + [k for t, _, _, _, P in SEPT for k in ((t, P, "[강] 한 손으로 끌어내림", "snap"), (round(t + .2, 3), nudge(P, y=.03), "[약]"))]
           + [(4.38, SGA, "[중] 두 손을 하늘에 모음"), (4.5, nudge(SGA, lean=-3, y=.05), "[약]"), (4.6, SDN, "[강] 하늘을 내려침", "snap"), (5.3, nudge(SDN, y=.06, lean=-3), "[약] 버팀"), (6.3, B, "[약]")],
           [(.6, "Orbs", dict(mode="Sky", at="Enemies")), (.6, "Fx", dict(n="SeptRise", d=.65, total=5.5))]
           + [e for i, (t, s, n, g, _) in enumerate(SEPT) for e in ((round(t - .12, 3), "Fx", dict(n="SeptLaser", star=s, nth=n, gap=g)), (t, "Shake", dict(a=.3, d=.12)), (round(t + .1, 3), "Hit", dict(i=i + 1, fx="SeptLaserHit")), (round(t + .1, 3), "Shake", dict(a=.8, d=.25)))]
           + [(4.1, "Fx", dict(n="SeptGather")), (4.6, "Hit", dict(i=8, fx="SeptSlam")), (4.61, "Stop", dict(d=.12)), (4.62, "Shake", dict(a=3, d=1.3)), (5.45, "Orbs", dict(mode="Orbit"))],
           note="셉텐트리오네스(컷신): 두 손을 허리에 모아 하늘로 풀어 올리고, 별마다 한 손씩 끌어내린 뒤, 두 팔로 하늘을 내려친다", extra="BlendOut = 0.4"),
    Motion("Skills.Guard", [(0, B, ""), (.24, GUARD0, "[약]"), (.34, GUARD, "[강] 두 손바닥을 내밂", "snap"), (.54, GUARDB, "[약]"), (1.2, GUARD, "[약] 버팀")], [(.1, "Orbs", dict(mode="Shield")), (.3, "Fx", dict(n="StarShield")), (1.1, "Orbs", dict(mode="Orbit"))], note="가드: 별 방패", extra="BlendOut = 0.4"),
    Motion("Skills.Meditate", [(0, B, ""), (.6, PRAY, "[중] 두 손을 가슴 앞에"), (1.7, PRAYIN, "[약] 별을 풀어 올리며 들이쉼"), (2.6, PRAY, "[약] 내쉼"), (3.0, PRAY, "")], [(.9, "Fx", dict(n="Meditate"))], note="호흡: 별을 모았다 풀며 숨 쉰다", extra="BlendOut = 0.45"),
]
HEAD = """
	Motions/Attuner — 조율자(북두의 일곱 별). 2026-12-26 새로 짬(사용자 기본자세에서 출발).
	생성 파일 — 손으로 고치지 말 것. 자세는 tools/combat/stage/attuner.py 에 손으로 적혀 있다: python tools/combat/stage/run.py attuner
	느낌: 땅에 닿지 않고 떠서 별을 내려다보는 지휘자. 손짓은 크고 느리고, 별은 손보다 반 박자 무겁게 따라온다.
	별 대형(Orbs)·이펙트 이름은 Fx/Attuner.luau 와 짝이다(사이 시간을 바꾸면 거기도 볼 것).
"""
CLASS, WEAPON = "Attuner", "SevenStars"
