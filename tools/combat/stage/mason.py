# -*- coding: utf-8 -*-
"""월 메이슨 — 망치를 어깨에 척 걸친 느긋한 장인(사용자 기본자세). 서두르지 않는다: 대 보고, 톡, 톡, 그리고 온몸으로 쾅."""
from stage import *

B = STANCE["WallMason"]
FACE = V(0, 2.2, -.8)   # 망치 타격면 가운데
CAP, BIT = V(0, .64, 0), V(0, -.86, 0)

# 대기
IN = nudge(B, y=.07, lean=-2.2, look=(2, 0), arms=2)
GAZE = nudge(B, y=.03, lean=-1, look=(-3, 7))

# 들림: 망치를 늘어뜨리고 뒷덜미를 잡힌 듯 대롱대롱
h0 = body(B, 0, 0, 0, lean=4, yaw=-10, roll=0, look=(-12, 0))
h0 = hold(arm(h0, "R", (1.7, -.95, -.15)), (.15, -1, -.25), (0, -.2, -1))
h0 = hold(arm(h0, "L", (-1.7, -.9, .1)), (0, .4, -1), (0, 1, 0), slot="O")
HL = dangle(body(h0, x=-.25, roll=7, look=(-10, 6)), 14, -4)
HR = dangle(body(h0, x=.25, roll=-7, look=(-14, -8)), -6, 12)

# 내려놓임: 두 발로 쿵, 무릎이 접히고 망치 머리가 땅을 짚는다 → 으차, 다시 어깨로
d = foot(foot(body(B, 0, -.75, -.1, lean=24, yaw=-14, look=(-14, -4)), "R", .75, .35, tilt=30), "L", -.75, -.6, tilt=6)
d = place(d, "R", FACE, (1.0, -3, -2.6), (-.1, -.42, -1), (0, -1, .2), elbow=(.1, -.1, -.2))
DROP1 = hold(arm(d, "L", (-1.75, -.7, .35)), (-.2, .3, -1), (0, 1, 0), slot="O")
DROP2 = nudge(DROP1, y=-.12, lean=5, look=(-4, 0))
u = body(B, 0, -.05, .1, lean=-6, yaw=-20, look=(2, 4))
u = hold(arm(u, "R", (1.9, .1, -1.0), elbow=(.3, -.3, -.3)), (.2, .75, -.7), (0, .7, .7))
DROP3 = u

# 피격: 배를 맞고 앞으로 접힌다 — 망치가 어깨에서 떨어져 앞으로 쏠린다
p = foot(foot(body(B, 0, -.2, .35, lean=14, yaw=-22, roll=3, look=(-20, -6)), "R", .7, .95, tilt=16), "L", -.6, -.25, tilt=16)
p = hold(arm(p, "R", (1.55, .2, -1.1), elbow=(.35, -.5, -.3)), (.1, .5, -.85), (0, .85, .5))
HIT1 = hold(arm(p, "L", (-.9, -.35, -.95), elbow=(-.25, -.2, -.1)), (.6, .5, -.3), (0, .3, 1), slot="O")
HIT2 = nudge(HIT1, y=.05, z=.1, lean=-9, look=(8, 4))

# 막기: 정 쥔 팔뚝을 세우고 그 뒤에 몸을 붙인다, 망치는 뒤에서 땅을 짚는다
g = foot(foot(body(B, 0, -.5, .25, lean=16, yaw=-46, look=(-4, 0)), "R", 1.1, 1.0, tilt=14), "L", -.5, -.9, tilt=14)
g = hold(arm(g, "L", (-.95, 1.35, -1.25), elbow=(-.15, -.9, -.8)), (.35, .9, 0), (0, 0, -1), slot="O")
GUARD = place(g, "R", FACE, (2.0, -2.95, .9), (.25, -1, -.05), (0, 0, 1), elbow=(.1, -.1, .1))
GUARD0 = nudge(GUARD, y=.25, lean=-14, yaw=26)

# 피하기: 어깨에 멘 채 슬쩍 옆으로 비켜선다
v = foot(foot(body(B, -1.15, -.55, .45, lean=10, yaw=20, roll=22, look=(-6, 4, 20)), "L", -1.9, .1, tilt=8, out=-16), "R", .35, .5, tilt=10, out=-28, up=0)
DODGE = hold(arm(v, "L", (-1.9, -.45, .5), elbow=(-.1, 0, .2)), (0, .4, -1), (0, 1, 0), slot="O")
DODGE2 = nudge(DODGE, y=.1, lean=-4, look=(3, 0))

# ------------------------------------------------ 정 다듬기: 정을 대고 — 톡, 톡, 쾅
SPOT = V(-.15, .5, -3.35)                       # 정 끝이 닿는 자리(상대 가슴)
AX = unit((.62, .25, 1))                          # 정이 놓인 방향(머리 쪽)


def chisel(P, back=0.0):
    return place(P, "L", BIT, SPOT + AX * back, AX, (0, 1, 0), elbow=(.35, -.35, -.35))


capAt = SPOT + AX * 1.5
s = foot(foot(body(B, .05, -.3, -.2, lean=12, yaw=-26, look=(-6, 0)), "R", .85, .75, tilt=12), "L", -.55, -1.05, tilt=8)
SET = chisel(s)
SET = hold(arm(SET, "R", (1.75, .75, -.55), elbow=(.35, -.75, -.2)), (.05, .95, .35), (0, .3, -1))


def strike(P, h=0.0):                            # 망치 면이 정 머리에(h = 뒤로 뗀 거리)
    at = capAt + AX * h
    return place(P, "R", FACE, at, (-.25, 1, .1), -AX, elbow=(.25, -.3, -.2))


TAP = strike(nudge(SET, z=-.06, lean=3, yaw=8))
TAP = chisel(TAP)
LIFT = nudge(SET, lean=-2, yaw=-3)
LIFT = chisel(hold(arm(LIFT, "R", (1.95, .95, -.1), elbow=(.4, -.7, 0)), (.1, .8, .6), (0, .5, -1)))
# 크게 당김: 무게를 뒷발에 싣고 망치가 등 뒤로 처진다
w = foot(foot(body(SET, .15, -.45, .5, lean=-10, yaw=-54, look=(-2, 0)), "R", .95, 1.15, tilt=-10), "L", -.55, -1.05, tilt=-20)
WIND = hold(arm(w, "R", (2.0, 1.75, .8), elbow=(.35, .35, .55)), (.15, .25, 1), (0, 1, -.2))
WIND = chisel(WIND, .1)
WIND2 = nudge(WIND, y=-.12, z=.1, lean=-3, yaw=-7)
WIND2 = chisel(WIND2, .1)
# 쾅: 온몸이 정을 뚫고 나간다
k = foot(foot(body(SET, -.05, -.6, -1.05, lean=30, yaw=34, look=(-8, 0)), "R", .7, .55, tilt=46), "L", -.6, -1.75, tilt=16)
BANG = place(k, "R", FACE, V(-.1, .3, -3.9), (-.62, .62, -.2), (0, -.25, -1), elbow=(-.05, -.1, -.7))
BANG = place(BANG, "L", BIT, V(-.1, -.1, -5.3), AX, (0, 1, 0), elbow=(.2, -.2, -.6))
OVER = nudge(BANG, y=-.1, z=-.18, lean=6, yaw=8)
REST = nudge(OVER, y=.12, z=.1, lean=-7, yaw=-5, look=(6, 0))

# ------------------------------------------------ 뒷벽 허물기: 어깨 너머로 크게 돌려 땅을 내려친다
a = foot(foot(body(B, .1, -.3, .45, lean=-8, yaw=-48, look=(-10, 0)), "R", .95, 1.2, tilt=-4), "L", -.55, -.75, tilt=-14)
RAISE0 = hold(arm(a, "R", (2.15, -.3, .75), elbow=(.2, 0, .3)), (.1, -.5, 1), (0, -1, -.4))
RAISE0 = arm(RAISE0, "L", (-.85, .35, -1.5), elbow=(0, -.2, -.3))
b = foot(foot(body(B, 0, .1, .2, lean=-20, yaw=-30, look=(8, 0)), "R", .8, .9, tilt=-6), "L", -.55, -.95, tilt=-22, up=.35, toe=1)
RAISE = hold(arm(b, "R", (1.15, 2.75, .35), elbow=(.05, .6, .25)), (0, .35, 1), (0, 1, -.3))
RAISE = arm(RAISE, "L", (-1.75, .75, -1.6), elbow=(-.1, .1, -.4))
c = foot(foot(body(B, 0, -1.0, -1.45, lean=44, yaw=16, look=(-24, 0)), "R", .8, .55, tilt=52), "L", -.6, -1.75, tilt=14)
SLAM = place(c, "R", FACE, (.25, -3.05, -4.4), (-.05, -.28, -1), (0, -1, .25), elbow=(-.1, -.2, -.5))
SLAM = hold(arm(SLAM, "L", (-1.95, .25, .75), elbow=(-.1, .1, .35)), (0, .4, -1), (0, 1, 0), slot="O")
SLAM2 = nudge(SLAM, y=-.12, lean=5)
SLAM3 = nudge(SLAM, y=.1, lean=-8, look=(10, 0))

# ------------------------------------------------ 축성: 무릎 꿇고 정을 땅에 세워 톡 · 톡 · 쾅 — 기둥이 선다
q = foot(foot(body(B, 0, -1.35, -.1, lean=20, yaw=-24, look=(-34, 0)), "R", .8, 1.25, tilt=62), "L", -.65, -.85, tilt=4)
STAKE = V(.35, -2.35, -2.5)


def stake(P, sink=0.0, up=0.0, elbow=(.25, -.2, -.3)):
    at = STAKE - V(0, sink, 0)
    P = place(P, "L", V(0, .3, 0), at + V(0, 1.1, 0), (0, 1, .02), (0, 0, -1), elbow=(.2, -.3, -.3))
    if up is None:
        return P
    return place(P, "R", FACE, at + V(0, 1.44 + up, 0), (-.5, .05, -1), (0, -1, 0), elbow=elbow)


KNEEL = stake(q, up=1.0)
KTAP = stake(nudge(q, lean=3), up=0)
KTAP2 = stake(nudge(q, lean=4), sink=.12, up=0)
kr = stake(body(q, .05, -.95, .15, lean=-6, yaw=-44, look=(-16, 0)), sink=.12, up=None)
KRAISE = hold(arm(kr, "R", (1.6, 2.6, .5), elbow=(.15, .6, .3)), (0, .45, 1), (0, 1, -.4))
KBANG = stake(body(q, 0, -1.5, -.35, lean=38, yaw=6, look=(-18, 0)), sink=.55, up=0)
KREST = stake(body(q, 0, -1.35, -.2, lean=22, yaw=-6, look=(4, 0)), sink=.55, up=.02)

# ------------------------------------------------ 가드 · 호흡
gd = body(GUARD, 0, -.62, .2, lean=20, yaw=-42, look=(-6, 0))
GSLAM = place(foot(foot(body(B, 0, -.7, -.2, lean=26, yaw=-10, look=(-14, 0)), "R", .9, .8, tilt=28), "L", -.6, -.95, tilt=14), "R", FACE, (.9, -3, -2.7), (0, -.4, -1), (0, -1, .3), elbow=(0, -.1, -.3))
# 망치를 거꾸로 짚고 두 손을 얹어 쉰다
m = foot(foot(body(B, 0, -.12, .1, lean=8, yaw=-16, look=(-16, 0)), "R", .7, .4, tilt=4), "L", -.55, -.35, tilt=6)
m = place(m, "R", V(0, 2.7, 0), (.15, -3, -1.5), (0, -1, -.02), (0, 0, -1), elbow=(.35, -.6, -.5))
LEAN = hold(arm(m, "L", (-.05, .15, -1.35), elbow=(-.3, -.5, -.45), space="char"), (-1, .1, -.2), (0, 1, 0), slot="O")
LEANIN = nudge(LEAN, y=.12, lean=-9, look=(12, 0))
LEANIN = arm(LEANIN, "L", (-.05, .2, -1.35), elbow=(-.3, -.4, -.45), space="char")
LEANIN = place(LEANIN, "R", V(0, 2.7, 0), (.15, -3, -1.5), (0, -1, -.02), (0, 0, -1), elbow=(.35, -.5, -.5))

M = [
    Motion("Idle", [(0, B, ""), (1.5, IN, "[약] 들숨"), (2.7, GAZE, "[약] 슬쩍 앞을 본다"), (4.2, B, "")], loop=True, smooth=True,
           note="대기: 망치를 어깨에 걸치고 선 채 숨 쉰다(사용자 기본자세)"),
    Motion("Held", [(0, HL, ""), (1.6, HR, ""), (3.2, HL, "")], loop=True, smooth=True, note="들림: 연장을 늘어뜨리고 대롱대롱"),
    Motion("Drop", [(0, DROP3, "", "thru"), (.1, DROP1, "[강] 쿵", "snap"), (.42, DROP2, "[중] 무릎으로 받음"), (.72, DROP3, "[약] 으차"), (1.05, B, "[중] 어깨로")],
           [(.08, "Fx", dict(n="Stomp")), (.1, "Fx", dict(n="GroundTap"))], note="내려놓임: 망치 머리로 땅을 짚으며 쿵 → 다시 어깨에 멘다", extra="BlendIn = 0.05;BlendOut = 0.3"),
    Motion("Hit", [(0, mix(B, HIT1, .3), ""), (.08, HIT1, "[강] 접힘", "snap"), (.33, HIT2, "[약] 뒤로 밀림"), (.75, B, "[중] 추스름")], note="피격: 배를 맞고 접히며 망치가 앞으로 쏠린다", extra="BlendIn = 0.02;BlendOut = 0.25"),
    Motion("Guard", [(0, GUARD0, ""), (.1, GUARD, "[강] 팔뚝을 세움", "snap"), (.26, nudge(GUARD, y=-.08, z=.12, lean=3), "[약] 밀림"), (.6, GUARD, "")], [(.04, "Fx", dict(n="StoneWall"))],
           note="방어: 돌벽을 세우고 정 쥔 팔뚝 뒤에 몸을 붙인다", extra="BlendIn = 0.03;BlendOut = 0.35"),
    Motion("Dodge", [(0, mix(B, DODGE, .3), ""), (.1, DODGE, "[강] 비켜섬", "snap"), (.42, DODGE2, "[약] 버팀"), (.95, B, "[중] 돌아옴")], note="회피: 망치를 멘 채 슬쩍 옆으로 비켜선다", extra="BlendIn = 0.02;BlendOut = 0.25"),
    Motion("Skills.ChiselWork", [(0, B, ""), (.34, SET, "[중] 정을 댄다"), (.5, LIFT, "[약]"), (.58, TAP, "[약] 톡", "snap"), (.76, LIFT, "[약]"), (.84, TAP, "[약] 톡", "snap"), (1.2, WIND, "[중] 크게 당김"),
                                 (1.44, WIND2, "[약] 더 눌러 멈춤"), (1.52, BANG, "[강] 쾅", "snap"), (1.62, OVER, "[강] 몸이 따라감"), (2.05, REST, "[약] 버팀"), (2.3, REST, "")],
           [(.08, "Dash", dict(to="Target", gap=4.4, d=.24, e="sineInOut")), (.58, "Fx", dict(n="ChiselTap")), (.84, "Fx", dict(n="ChiselTap")), (1.46, "Trail", dict(on=True)), (1.52, "Hit", dict(i=1, fx="ChiselHit")),
            (1.53, "Stop", dict(d=.09)), (1.53, "Shake", dict(a=.35, d=.25)), (1.66, "Trail", dict(on=False)), (1.95, "Free", {}), (2.05, "Dash", dict(to="Home", d=.3, e="sineInOut"))],
           note="정 다듬기: 다가가 정을 가슴에 대고 — 톡, 톡, (한 번 크게 당겨) 쾅", extra="BlendOut = 0.3"),
    Motion("Skills.BreakBackWall", [(0, B, ""), (.36, RAISE0, "[중] 뒤로 흘려 내림"), (.56, nudge(RAISE0, y=-.08, yaw=-5), "[약]"), (.92, RAISE, "[중] 어깨 너머로 돌려 올림"), (1.14, nudge(RAISE, lean=-4, y=.05), "[약] 꼭대기에서 멈춤"),
                                    (1.22, SLAM, "[강] 내려침", "snap"), (1.36, SLAM2, "[약] 울림"), (1.85, SLAM3, "[약] 버팀"), (2.05, SLAM3, "")],
           [(1.13, "Trail", dict(on=True)), (1.22, "Fx", dict(n="WallBreakWave")), (1.23, "Stop", dict(d=.1)), (1.23, "Shake", dict(a=.5, d=.35)), (1.36, "Trail", dict(on=False)), (1.46, "Hit", dict(i=1, fx="Rubble")), (1.8, "Free", {})],
           note="뒷벽 허물기: 망치를 아래로 흘렸다가 어깨 너머로 크게 돌려 땅을 내려친다. 금이 대상과 그 뒤까지 달려간다", extra="BlendOut = 0.35"),
    Motion("Skills.Consecrate", [(0, B, ""), (.42, KNEEL, "[중] 무릎 꿇고 정을 세움"), (.56, KNEEL, ""), (.64, KTAP, "[약] 톡", "snap"), (.84, KNEEL, "[약]"), (.92, KTAP2, "[약] 톡", "snap"), (1.26, KRAISE, "[중] 높이 듦"), (1.42, nudge(KRAISE, lean=-3), "[약]"),
                                 (1.5, KBANG, "[강] 쾅", "snap"), (1.62, nudge(KBANG, y=-.05, lean=3), "[약]"), (2.0, KREST, "[약] 솟는 기둥을 올려다봄"), (2.4, KREST, "")],
           [(.64, "Fx", dict(n="GoldTap")), (.92, "Fx", dict(n="GoldTap")), (1.5, "Fx", dict(n="Consecrate")), (1.51, "Stop", dict(d=.07)), (1.51, "Shake", dict(a=.35, d=.3)), (2.1, "Free", {})],
           note="축성: 무릎 꿇어 정을 땅에 세우고 톡, 톡, 쾅 — 금빛 돌기둥이 솟는다", extra="BlendOut = 0.4"),
    Motion("Skills.Guard", [(0, B, ""), (.26, nudge(DROP3, y=.1, lean=-6), "[약] 들어 올림"), (.34, GSLAM, "[강] 땅을 침", "snap"), (.62, GUARD, "[중] 벽 뒤로"), (1.3, nudge(GUARD, y=-.05, lean=2), "[약] 버팀")],
           [(.34, "Fx", dict(n="StoneWall")), (.35, "Shake", dict(a=.25, d=.2))], note="가드: 망치로 땅을 쳐 돌벽을 세우고 그 뒤에 선다", extra="BlendOut = 0.4"),
    Motion("Skills.Meditate", [(0, B, ""), (.55, LEAN, "[중] 망치를 짚음"), (1.6, LEANIN, "[약] 크게 들이쉼"), (2.6, LEAN, "[약] 내쉼"), (3.0, LEAN, "")], [(.9, "Fx", dict(n="Meditate"))],
           note="호흡: 망치를 거꾸로 짚고 두 손을 얹어 숨을 고른다", extra="BlendOut = 0.45"),
]
HEAD = """
	Motions/WallMason — 월 메이슨(망치 W + 정 O). 2026-12-26 새로 짬(사용자 기본자세에서 출발 — "각 직업의 컨셉에 맞춰서 모션을 다시 짜줘").
	생성 파일 — 손으로 고치지 말 것. 자세는 tools/combat/stage/mason.py 에 손으로 적혀 있다: python tools/combat/stage/run.py mason
	느낌: 망치를 어깨에 척 걸친 느긋한 장인. 서두르지 않는다 — 대 보고, 톡, 톡, 그리고 온몸으로 쾅.
"""
CLASS, WEAPON = "WallMason", "MasonHammer"
