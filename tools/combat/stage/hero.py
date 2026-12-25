# -*- coding: utf-8 -*-
"""주인공 — 뒤로 비스듬히 기대서서 대낫을 등 뒤로 늘어뜨리고 왼팔을 가슴 앞에 걸친, 여유롭고 건방진 자세(사용자 기본자세). 서두르지 않다가 낫의 무게에 몸을 실어 한 번에 거둔다."""
from stage import *

B = STANCE["Protagonist"]
TIP = V(0, 3.12, -2.92)


def two(P, r, d, edge, left=1.35, er=(0, 0, 0), el=(0, 0, 0), slide=0.0):
    P = hold(arm(P, "R", r, er, space="char"), d, edge, slide=slide)
    return grab(P, left, el)


IN = nudge(B, y=.07, lean=-2, look=(1, 3), arms=1.5)
TILT = nudge(B, y=.02, lean=-.8, yaw=-2, look=(-1, -5))

# 들림: 뒷덜미를 잡힌 고양이처럼 늘어져 낫만 까딱인다
h0 = body(B, 0, 0, 0, lean=-6, yaw=-14, roll=0, look=(-4, 6, 8))
HL = dangle(body(h0, x=-.2, roll=6), 6, -10)
HR = dangle(body(h0, x=.2, roll=-6, look=(-6, -6, -6)), -8, 8)

# 내려놓임: 한 무릎을 깊이 굽히며 낫을 뒤로 길게 끈다
d = foot(foot(body(B, 0, -1.05, -.15, lean=30, yaw=-34, look=(-6, 0)), "R", .8, 1.15, tilt=54), "L", -.6, -.7, tilt=14)
DROP1 = hold(arm(d, "R", (1.75, -1.5, .75), (.15, 0, .3), space="char"), (.35, -.12, 1), (1, .1, -.3))
DROP1 = arm(DROP1, "L", (-.95, -1.9, -1.35), (-.1, -.1, -.3), space="char")
DROP2 = body(DROP1, 0, -1.18, -.18, lean=33, yaw=-36, look=(-4, 0))

p = foot(foot(body(B, 0, -.25, .45, lean=16, yaw=-30, roll=5, look=(-18, -8)), "R", .75, 1.15, tilt=20), "L", -.6, -.2, tilt=16)
HIT1 = hold(arm(p, "R", (1.85, -.95, .75), (.2, 0, .25), space="char"), (.3, -.25, 1), (1, 0, -.3))
HIT1 = arm(HIT1, "L", (-.75, -.35, -1.0), (-.2, -.3, -.3), space="char")
HIT2 = nudge(HIT1, y=.05, z=.08, lean=-14, look=(14, 6))

# 막기: 낫자루를 앞으로 돌려 비껴 세운다
g = foot(foot(body(B, 0, -.55, .25, lean=8, yaw=-42, look=(0, 0)), "R", .95, 1.2, tilt=16), "L", -.6, -.85, tilt=6)
GUARD = two(g, (1.05, -.55, -1.35), (-.35, 1, .1), (.4, .2, 1), 2.0, (.25, -.4, -.35), (-.1, -.4, -.6))
GUARD0 = nudge(GUARD, y=.25, lean=-8, yaw=24)
GUARDB = nudge(GUARD, y=-.06, z=.2, lean=4)

# 피하기: 상체만 뒤로 눕히며 반걸음 물러난다
v = foot(foot(body(B, -.35, -.55, .75, lean=-32, yaw=-34, roll=-8, look=(-16, 6)), "R", .65, 1.25, tilt=-14), "L", -.65, -.55, tilt=-24)
DODGE = hold(arm(v, "R", (1.95, -1.0, 1.65), (.15, 0, .3), space="char"), (.3, -.25, 1), (1, 0, -.3))
DODGE = arm(DODGE, "L", (-1.0, .9, -1.15), (-.2, -.2, -.3), space="char")
DODGE2 = nudge(DODGE, y=.06, lean=4)

# 거두기: 낫을 땅에 끌며 다가가 — 몸째 감았다가 — 크게 한 번
a = foot(foot(body(B, .05, -.5, 0, lean=24, yaw=-44, look=(-8, 0)), "R", .85, .95, tilt=36), "L", -.6, -1.15, tilt=20)
DRAG = two(a, (1.3, -.95, .1), (.5, -.22, 1), (1, .1, -.4), 1.0, (.2, 0, .2), (.3, -.1, -.1))
b = foot(foot(body(B, .15, -.75, .3, lean=16, yaw=-82, look=(-4, 0)), "R", 1.05, 1.0, tilt=20), "L", -.55, -1.0, tilt=6)
WIND = two(b, (1.35, -.15, .85), (.1, .22, 1), (1, .15, 0), 1.15, (.2, 0, .3), (.35, -.1, .1))
WIND2 = two(body(b, .15, -.88, .4, lean=18, yaw=-94, look=(-4, 0)), (1.2, -.1, 1.05), (-.1, .24, 1), (1, .15, .1), 1.15, (.2, 0, .3), (.35, -.1, .1))
c = foot(foot(body(B, 0, -.7, -.85, lean=24, yaw=-4, look=(-6, 0)), "R", .9, .7, tilt=40), "L", -.7, -1.55, tilt=20)
CUT = two(c, (.75, -.1, -1.95), (.35, .02, -1), (-1, 0, -.3), 1.35, (.1, 0, -.4), (.2, 0, -.4))
e = foot(foot(body(B, -.1, -.75, -.9, lean=18, yaw=62, look=(-4, 0)), "R", .65, .3, tilt=34, turn=36), "L", -.95, -1.4, tilt=14, turn=30)
END = two(e, (-.6, .15, -2.15), (-1, .3, .15), (-.2, -.1, 1), 1.35, (-.1, .1, -.5), (.1, .1, -.2))
END2 = nudge(END, y=-.06, yaw=12, lean=2)
f = foot(foot(body(B, -.05, -.4, -.7, lean=2, yaw=50, look=(4, 4)), "R", .65, .3, tilt=20, turn=36), "L", -.95, -1.4, tilt=4, turn=30)
END3 = arm(hold(arm(f, "R", (-.35, .75, -2.05), (-.1, .1, -.4), space="char"), (-1, .7, .5), (-.4, -.3, 1)), "L", (-1.8, -.55, .1), (-.15, 0, .1))

# 호흡: 낫을 세워 짚고 기대선다
m = foot(foot(body(B, -.05, -.05, .1, lean=-4, yaw=-24, roll=-5, look=(-18, 6)), "R", .6, .35, tilt=-4), "L", -.6, -.35, tilt=-8)
REST = place(m, "R", V(0, -1.6, 0), (1.55, -3, -1.0), (.04, 1, .03), (.3, 0, 1), (.3, -.35, -.2))
REST = arm(REST, "L", (-.35, .25, -1.05), (-.3, -.35, -.35), space="char")
RESTIN = place(body(REST, -.05, .06, .14, lean=-10, yaw=-24, roll=-5, look=(4, 2)), "R", V(0, -1.6, 0), (1.55, -3, -1.0), (.04, 1, .03), (.3, 0, 1), (.3, -.3, -.2))

M = [
    Motion("Idle", [(0, B, ""), (1.6, IN, "[약] 들숨"), (2.9, TILT, "[약] 고개를 까딱"), (4.4, B, "")], loop=True, smooth=True, note="대기: 비스듬히 기대서서 낫을 등 뒤로 늘어뜨린다(사용자 기본자세)"),
    Motion("Held", [(0, HL, ""), (1.7, HR, ""), (3.4, HL, "")], loop=True, smooth=True, note="들림: 축 늘어져 매달린다"),
    Motion("Drop", [(0, mix(B, DROP1, .4), ""), (.1, DROP1, "[강] 디딤", "snap"), (.45, DROP2, "[중] 깊이 받음"), (1.05, B, "[약] 느긋이 일어섬")], [(.1, "Fx", dict(n="Land"))], note="내려놓임: 한 손으로 땅을 짚고 낫을 뒤로 길게 끈다", extra="BlendIn = 0.05;BlendOut = 0.3"),
    Motion("Hit", [(0, mix(B, HIT1, .3), ""), (.08, HIT1, "[강] 접힘", "snap"), (.35, HIT2, "[약] 고개를 듦"), (.8, B, "[중] 추스름")], note="피격", extra="BlendIn = 0.02;BlendOut = 0.25"),
    Motion("Guard", [(0, GUARD0, ""), (.09, GUARD, "[강] 자루로 받음", "snap"), (.24, GUARDB, "[약] 밀림"), (.6, GUARD, "")], [(.08, "Fx", dict(n="Parry"))], note="방어: 낫자루를 앞으로 돌려 받는다", extra="BlendIn = 0.03;BlendOut = 0.35"),
    Motion("Dodge", [(0, mix(B, DODGE, .35), ""), (.1, DODGE, "[강] 뒤로 눕듯", "snap"), (.42, DODGE2, "[약]"), (.95, B, "[중]")], note="회피: 상체만 뒤로 눕혀 흘린다", extra="BlendIn = 0.02;BlendOut = 0.25"),
    Motion("Skills.ProtagonistStrike", [(0, B, ""), (.36, DRAG, "[약] 낫을 끌며 다가감"), (.74, WIND, "[중] 몸째 감음"), (.98, WIND2, "[약] 더 감아 멈춤"), (1.05, CUT, "[강] 거둠", "thru"), (1.12, END, "[강]", "snap"), (1.26, END2, "[중] 낫이 끌고 감"),
                                        (1.7, END3, "[약] 왼손을 놓고 폄"), (2.0, END3, "")],
           [(.1, "Dash", dict(to="Target", gap=5.5, d=.4, e="sineInOut")), (.12, "Fx", dict(n="Drag")), (.96, "Trail", dict(on=True)), (1.0, "Fx", dict(n="Reap")), (1.06, "Hit", dict(i=1, fx="ReapHit")), (1.07, "Stop", dict(d=.07)), (1.07, "Shake", dict(a=.32, d=.25)),
            (1.26, "Trail", dict(on=False)), (1.6, "Free", {}), (1.75, "Dash", dict(to="Home", d=.32, e="sineInOut"))],
           note="평타: 낫 끝을 땅에 끌며 다가가, 몸째 감았다가 크게 한 번 거둔다", extra="BlendOut = 0.35"),
    Motion("Skills.Guard", [(0, B, ""), (.24, mix(B, GUARD0, .7), "[약]"), (.34, GUARD, "[강]", "snap"), (.52, GUARDB, "[약]"), (1.15, GUARD, "[약] 버팀")], [(.34, "Fx", dict(n="Parry"))], note="가드", extra="BlendOut = 0.4"),
    Motion("Skills.Meditate", [(0, B, ""), (.6, REST, "[중] 낫을 세워 짚음"), (1.7, RESTIN, "[약] 크게 들이쉼"), (2.6, REST, "[약] 내쉼"), (3.0, REST, "")], [(.9, "Fx", dict(n="Meditate"))], note="호흡: 낫을 세워 짚고 기대선다", extra="BlendOut = 0.45"),
]
HEAD = """
	Motions/Protagonist — 주인공(대낫). 2026-12-26 새로 짬(사용자 기본자세에서 출발). 옛것은 월 브레이커 세트를 빌려 썼다.
	생성 파일 — 손으로 고치지 말 것. 자세는 tools/combat/stage/hero.py 에 손으로 적혀 있다: python tools/combat/stage/run.py hero
	느낌: 비스듬히 기대선 여유. 서두르지 않다가 낫의 무게에 몸을 실어 한 번에 거둔다.
"""
CLASS, WEAPON = "Protagonist", "Scythe"
