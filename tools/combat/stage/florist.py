# -*- coding: utf-8 -*-
"""플로리스트 — 꽃다발을 두 팔로 끌어안고 고개를 묻은 사람(사용자 기본자세). 꽃이 저보다 먼저다. 맞으면 등을 내주어 꽃을 가리고, 공격은 꽃을 '건네는' 몸짓으로 한다."""
from stage import *

B = STANCE["Florist"]
T = (.16, .98, .1)
SNIFF = nudge(B, y=.05, lean=3, look=(-9, 0, 3), arms=3)


def hs(P, r, l, er=(0, 0, 0), el=(0, 0, 0), d=None, e=(0, 0, -1), o=None):
    P = arm(arm(P, "R", r, er, space="char"), "L", l, el, space="char")
    P = P if d is None else hold(P, d, e)
    return P if o is None else hold(P, o, (0, 0, -1), slot="O")


def hug(P):
    """몸만 바꾸고 꽃다발은 그대로 끌어안는다"""
    return carry(P, B)


h0 = body(B, 0, 0, 0, lean=16, yaw=-14, roll=0, look=(-26, 0, 6))
HANG = dangle(hug(h0), 10, 4)

d = foot(foot(body(B, 0, -1.15, -.05, lean=30, yaw=-24, look=(-34, 0)), "R", .75, .85, tilt=56), "L", -.6, -.6, tilt=20)
DROP1 = hug(d)
DROP2 = nudge(DROP1, y=-.12, lean=5, look=(-4, 0))

# 피격: 등을 돌려 꽃을 가린다
p = foot(foot(body(B, .1, -.35, .4, lean=22, yaw=-78, roll=6, look=(-20, -46)), "R", .75, .95, tilt=20, turn=-50), "L", -.35, -.25, tilt=16, turn=-50)
HIT1 = hug(p)
HIT2 = nudge(HIT1, y=-.12, z=.1, lean=5, look=(-6, 14))

# 막기: 꽃다발을 품고 웅크리면 꽃잎이 앞을 가린다
g = foot(foot(body(B, 0, -.8, .25, lean=30, yaw=-38, look=(-10, 0)), "R", .85, 1.0, tilt=38), "L", -.6, -.55, tilt=22)
GUARD = hug(g)
GUARD0 = nudge(GUARD, y=.35, lean=-16, yaw=12)
GUARDB = nudge(GUARD, y=-.08, z=.16, lean=3)

v = foot(foot(body(B, -1.2, .05, .3, lean=6, yaw=-64, roll=14, look=(-12, -20, 4)), "R", -.7, .55, tilt=-4, out=-10, turn=-40), "L", -1.75, .35, tilt=14, out=-10, up=.35, turn=-40)
DODGE = hug(v)
DODGE2 = nudge(DODGE, y=-.12, roll=-8, yaw=10)

# ------------------------------------------------ 다프네: 꽃다발을 품에서 뽑아 적 쪽으로 뻗고 — 적진을 향해 좌, 우로 털고 — 마지막에 확 끼얹는다(2026-12-26 사용자: 위가 아니라 적진 쪽으로)
a = foot(foot(body(B, .05, -.05, .2, lean=-6, yaw=-34, look=(4, 0)), "R", .5, .6, tilt=6), "L", -.5, -.2)
LIFT = grab(hs(a, (.85, .35, -1.25), (-.2, .1, -1.35), (.05, -.05, -.15), (.1, .05, -.2), (.25, .95, -.3), o=(-.1, 1, -.2)), -.35, (.1, .05, -.2))
c = foot(foot(body(B, 0, -.15, -.35, lean=14, yaw=-22, look=(-6, 0)), "R", .5, .75, tilt=30), "L", -.5, -.45)
REACH = grab(hs(c, (.45, .5, -2.15), (-.3, .35, -2.0), (0, .05, -.3), (.1, .05, -.35), (0, .3, -1), (0, 1, .3), (0, .5, -1)), -.35, (.1, .05, -.3))
s1 = grab(hold(body(REACH, -.1, None, None, lean=15, yaw=-6, roll=5, look=(-6, 0)), (-.62, .2, -.9), (0, 1, .2)), -.35, (.1, .05, -.3))
s2 = grab(hold(body(REACH, .1, None, None, lean=15, yaw=-38, roll=-5, look=(-6, 0)), (.62, .2, -.9), (0, 1, .2)), -.35, (.1, .05, -.3))
h = foot(foot(body(B, .1, -.12, .4, lean=-10, yaw=-52, look=(0, 0)), "R", .5, .8, tilt=4), "L", -.5, -.05)
HIGH = grab(hs(h, (1.25, .45, -.55), (.15, .3, -1.05), (.15, -.1, .05), (.2, .05, -.25), (.75, .45, .55), (.6, 0, -1), (0, .5, -1)), -.35, (.2, .05, -.25))
c = foot(foot(body(B, 0, -.45, -.75, lean=28, yaw=-6, look=(-12, 0)), "R", .5, .75, tilt=48), "L", -.5, -.9, tilt=4)
FLICK = grab(hs(c, (.3, .35, -2.9), (-.3, .2, -2.7), (0, .05, -.4), (.1, .05, -.4), (-.1, .12, -1), (0, 1, 0), (0, .5, -1)), -.35, (.1, .05, -.35))
FLICK2 = nudge(FLICK, y=.05, lean=-3)

# ------------------------------------------------ 아이리스: 품에서 붓꽃 한 송이를 뽑아 — 뺨에 대고 — 찌르듯 던진다
b = foot(foot(body(B, .05, -.1, .1, lean=-2, yaw=28, look=(-14, 6)), "R", .6, .5, tilt=6), "L", -.55, -.35, tilt=2)
CLUTCH = arm(b, "R", (.55, -.05, -1.1), (0, 0, .1), space="body")
PLUCK = hold(arm(CLUTCH, "L", (-.85, 1.15, -1.0), (-.25, .1, -.2), space="body"), (.1, 1, -.15), (0, 0, -1), slot="O")
f = foot(foot(body(B, .1, -.3, .35, lean=-10, yaw=52, look=(-2, 0)), "R", .55, -.15, tilt=-6, turn=30), "L", -.6, .95, tilt=4, turn=30)
COCK = hold(arm(arm(f, "R", (.6, -.1, -1.1), (0, 0, .1), space="body"), "L", (-1.75, 1.75, .35), (-.2, .35, .2), space="body"), (.05, .25, -1), (0, 1, 0), slot="O")
e = foot(foot(body(B, 0, -.5, -.75, lean=26, yaw=-42, look=(-6, 0)), "R", .8, .75, tilt=36), "L", -.55, -1.45, tilt=20)
DART = hold(arm(arm(e, "R", (.75, -.25, -1.0), (.1, 0, .2), space="body"), "L", (-.55, .35, -2.9), (.2, 0, -.6), space="char"), (0, 0, -1), (0, 1, 0), slot="O")
DART2 = nudge(DART, y=.05, lean=-4)

# ------------------------------------------------ 리스럼: 무릎을 꿇고 꽃다발을 땅에 바친다 — 땅에서 덩굴이 행을 옭아맨다
q = foot(foot(body(B, 0, .02, .1, lean=-6, yaw=-26, look=(2, 0)), "R", .65, .6, tilt=2), "L", -.55, -.55, tilt=-8)
OFFER = grab(hs(q, (.4, 1.2, -1.45), (-.4, 1.0, -1.35), (0, 0, -.3), (.1, 0, -.3), (0, 1, -.1), o=(-.1, 1, -.2)), -.35, (.1, 0, -.3))
k = foot(foot(body(B, 0, -1.35, -.35, lean=38, yaw=-24, look=(-26, 0)), "R", .7, .55, tilt=66), "L", -.6, -1.15, tilt=16)
PLANT = grab(hs(k, (.35, -1.65, -2.15), (-.3, -1.6, -2.0), (0, 0, -.3), (.1, 0, -.3), (0, -.7, -1), (0, 1, -.7), (0, -.4, -1)), -.35, (.1, 0, -.3))
PLANT2 = nudge(PLANT, y=-.08, lean=4, look=(-4, 0))
PRESS = nudge(PLANT, y=.04, lean=-6, look=(14, 0))

# ------------------------------------------------ 플로레스코: 품었던 꽃을 활짝 펼치며 한 바퀴 돌고 — 적진으로 흩뿌린다


def spin(yaw, r, l, d, lean=2, up=.05, roll=0):
    P = body(B, 0, up, 0, lean=lean, yaw=yaw, roll=roll)
    P["Head"] = (V(0, 0, 0), rot(6, 0, -roll * .8))
    R = rot(0, yaw, 0)
    a, b = R @ V(.35, 0, .05), R @ V(-.5, 0, .7)
    P = foot(foot(P, "R", a[0], a[2], turn=yaw), "L", b[0], b[2], tilt=24, turn=yaw, up=.3)
    P = arm(arm(P, "R", r, (.2, .05, -.05)), "L", l, (-.2, .05, -.05))
    return hold(hold(P, V(*d), V(0, 0, -1), space="body"), V(-.6, .8, -.2), V(0, 0, -1), slot="O", space="body")


CURL = hug(foot(foot(body(B, 0, -.45, .05, lean=26, yaw=30, look=(-34, 6)), "R", .6, .55, tilt=26), "L", -.55, -.45, tilt=18))
F1 = spin(-60, (2.5, .6, -.95), (-2.2, .2, -.9), (.85, .5, -.3), roll=5)
F2 = spin(-150, (2.6, .95, -.6), (-2.5, .7, -.7), (.9, .5, -.2), roll=-5, up=.1)
F3 = spin(-240, (2.6, 1.3, -.4), (-2.5, 1.1, -.5), (.85, .7, -.1), roll=5, up=.12)
m = foot(foot(body(B, 0, -.5, .05, lean=20, yaw=-350, look=(-12, 0)), "R", .6, .55, tilt=28, turn=-345), "L", -.55, -.5, tilt=16, turn=-345)
SCOOP = hs(m, (1.0, -.95, -1.55), (-.9, -.9, -1.5), (.1, 0, -.1), (-.1, 0, -.1), (.1, -.1, -1), (0, 1, 0), (0, -.1, -1))
n = foot(foot(body(B, 0, -.2, -.75, lean=20, yaw=-366, look=(-2, 0)), "R", .5, .7, tilt=42, turn=-362), "L", -.5, -.85, tilt=6, turn=-362)
BLOOM = hs(n, (1.15, .75, -2.75), (-1.05, .75, -2.75), (.1, .15, -.4), (-.1, .15, -.4), (.3, .45, -1), (0, 1, .4), o=(-.3, .45, -1))
BLOOM2 = nudge(BLOOM, y=.05, lean=-3, arms=-3)

r = foot(foot(body(B, 0, -1.2, .1, lean=18, yaw=-22, look=(-36, 0)), "R", .7, .8, tilt=62), "L", -.6, -.45, tilt=28)
KNEEL = hug(r)
KNEELIN = nudge(KNEEL, y=.1, lean=-8, look=(8, 0), arms=3)

DT = [.86, 1.04, 1.22, 1.38, 1.72]
M = [
    Motion("Idle", breath(B, arms=3), loop=True, smooth=True, note="대기: 꽃다발을 끌어안고 고개를 묻는다(사용자 기본자세)"),
    Motion("Held", sway(HANG, 6), loop=True, smooth=True, note="들림: 꽃을 더 꼭 끌어안고 매달린다"),
    Motion("Drop", [(0, mix(B, DROP1, .4), ""), (.1, DROP1, "[강] 주저앉음", "snap"), (.45, DROP2, "[약] 꽃부터 살핌"), (1.1, B, "[중] 일어섬")], [(.1, "Fx", dict(n="PetalLand"))], note="내려놓임: 한 무릎으로 주저앉으며 꽃부터 감싼다", extra="BlendIn = 0.05;BlendOut = 0.3"),
    Motion("Hit", [(0, mix(B, HIT1, .3), ""), (.08, HIT1, "[강] 등을 내줌", "snap"), (.36, HIT2, "[약] 꽃을 봄"), (.85, B, "[중] 돌아섬")], [(.05, "Fx", dict(n="PetalFall"))], note="피격: 등을 돌려 꽃을 가린다", extra="BlendIn = 0.02;BlendOut = 0.25"),
    Motion("Guard", [(0, GUARD0, ""), (.09, GUARD, "[강] 웅크려 품음", "snap"), (.24, GUARDB, "[약] 밀림"), (.6, GUARD, "")], [(.05, "Fx", dict(n="PetalGuard"))], note="방어: 꽃을 품고 웅크리면 꽃잎이 앞을 가린다", extra="BlendIn = 0.03;BlendOut = 0.35"),
    Motion("Dodge", [(0, mix(B, DODGE, .3), ""), (.1, DODGE, "[강] 돌아 비켜섬", "snap"), (.45, DODGE2, "[약]"), (1.0, B, "[중]")], [(.05, "Fx", dict(n="PetalFall"))], note="회피: 꽃을 안은 채 빙글 비켜선다", extra="BlendIn = 0.02;BlendOut = 0.25"),
    Motion("Skills.Daphne", [(0, B, ""), (.42, LIFT, "[중] 품에서 뽑음"), (.66, REACH, "[약] 적 쪽으로 뻗음"), (.74, REACH, ""), (DT[0], s1, "[중] 적진으로 털기", "thru"), (DT[1], s2, "[중] 흔듦", "thru"), (DT[2], s1, "[중] 흔듦", "thru"), (DT[3], s2, "[중] 흔듦", "thru"), (1.56, HIGH, "[약] 허리 뒤로 당김"), (1.66, HIGH, ""),
                             (DT[4], FLICK, "[강] 적진에 끼얹음", "snap"), (2.15, FLICK2, "[약] 버팀"), (2.35, FLICK2, "")],
           [(.45, "Fx", dict(n="DaphneRaise"))] + [(t, "Hit", dict(i=i + 1, fx="DaphneHit" if i < 4 else "DaphneEnd")) for i, t in enumerate(DT)] + [(1.73, "Stop", dict(d=.06)), (1.73, "Shake", dict(a=.3, d=.25)), (2.1, "Free", {})],
           note="다프네: 꽃다발을 적 쪽으로 뻗어 좌우로 털 때마다 꽃가루가 적진으로 날리고, 마지막에 확 끼얹는다", extra="BlendOut = 0.4"),
    Motion("Skills.Iris", [(0, B, ""), (.42, PLUCK, "[중] 붓꽃 한 송이를 뽑음"), (.62, nudge(PLUCK, look=(-3, 0)), "[약] 뺨 가까이"), (.96, COCK, "[중] 어깨 뒤로"), (1.14, nudge(COCK, yaw=5, lean=-3), "[약] 멈칫"), (1.22, DART, "[강] 찌르듯 던짐", "snap"), (1.68, DART2, "[약] 버팀"), (1.9, DART2, "")],
           [(1.2, "Hide", dict(slot="O", on=True)), (1.2, "Fx", dict(n="IrisThrow")), (1.34, "Hit", dict(i=1, fx="IrisHit")), (1.35, "Stop", dict(d=.07)), (1.35, "Shake", dict(a=.32, d=.25)), (1.62, "Free", {}), (1.8, "Hide", dict(slot="O", on=False))],
           note="아이리스: 품에서 붓꽃 한 송이를 뽑아 뺨에 댔다가 찌르듯 던진다", extra="BlendOut = 0.4"),
    Motion("Skills.Lythrum", [(0, B, ""), (.45, OFFER, "[중] 꽃다발을 받쳐 듦"), (.72, nudge(OFFER, y=.05, lean=-3), "[약]"), (.8, PLANT, "[강] 무릎 꿇고 땅에 바침", "snap"), (1.05, PLANT2, "[약] 눌러 심음"), (1.22, PRESS, "[중] 고개를 듦 — 덩굴이 조인다"), (1.75, PRESS, "[약] 버팀"), (1.95, PRESS, "")],
           [(.8, "Fx", dict(n="LythrumPlant")), (.81, "Shake", dict(a=.2, d=.2)), (1.18, "Hit", dict(i=1, fx="LythrumBind")), (1.19, "Stop", dict(d=.06)), (1.19, "Shake", dict(a=.3, d=.25)), (1.65, "Free", {})],
           note="리스럼: 무릎을 꿇고 꽃다발을 땅에 바치면, 땅에서 덩굴이 솟아 행을 옭아맨다", extra="BlendOut = 0.4"),
    Motion("Skills.Floresco", [(0, B, ""), (.42, CURL, "[중] 몸을 말아 꽃을 품음"), (.66, nudge(CURL, y=-.06, yaw=5, lean=3), "[약]"), (.92, F1, "[중] 펼치며 돎", "thru"), (1.12, F2, "[중]", "thru"), (1.32, F3, "[중]", "thru"), (1.62, SCOOP, "[약] 낮게 퍼 담음"), (1.76, nudge(SCOOP, y=-.06, lean=3), "[약]"),
                               (1.86, BLOOM, "[강] 적진으로 흩뿌림", "snap"), (2.45, BLOOM2, "[약] 버팀"), (2.75, BLOOM2, "")],
           [(.86, "Fx", dict(n="FlorescoTurn")), (1.86, "Fx", dict(n="FlorescoBloom")), (2.02, "Hit", dict(i=1, fx="FlorescoHit")), (2.03, "Stop", dict(d=.08)), (2.03, "Shake", dict(a=.45, d=.35)), (2.4, "Free", {})],
           note="플로레스코: 품었던 꽃을 펼치며 한 바퀴 돌고, 낮게 퍼 담아 적진으로 흩뿌린다", extra="BlendOut = 0.4"),
    Motion("Skills.Guard", [(0, B, ""), (.24, GUARD0, "[약]"), (.34, GUARD, "[강] 웅크려 품음", "snap"), (.52, GUARDB, "[약]"), (1.15, GUARD, "[약] 버팀")], [(.3, "Fx", dict(n="PetalGuard"))], note="가드: 꽃잎이 앞을 가린다", extra="BlendOut = 0.4"),
    Motion("Skills.Meditate", [(0, B, ""), (.6, KNEEL, "[중] 무릎을 꿇고 꽃에 얼굴을 묻음"), (1.7, KNEELIN, "[약] 크게 들이쉼"), (2.6, KNEEL, "[약] 내쉼"), (3.0, KNEEL, "")], [(.9, "Fx", dict(n="Meditate"))], note="호흡: 무릎 꿇고 꽃 냄새를 들이쉰다", extra="BlendOut = 0.45"),
]
HEAD = """
	Motions/Florist — 플로리스트(꽃다발 + 붓꽃 한 송이). 2026-12-26 새로 짬(사용자 기본자세에서 출발). 옛것은 연금술사 세트를 빌려 썼다.
	생성 파일 — 손으로 고치지 말 것. 자세는 tools/combat/stage/florist.py 에 손으로 적혀 있다: python tools/combat/stage/run.py florist
	느낌: 꽃다발을 끌어안고 고개를 묻은 사람. 맞으면 등을 내주어 꽃을 가리고, 공격은 꽃을 건네는 몸짓으로 한다.
"""
CLASS, WEAPON = "Florist", "Bouquet"
