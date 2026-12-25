# -*- coding: utf-8 -*-
"""월 브레이커 — 잔뜩 웅크리고 고개만 치켜든 채 곡괭이 지팡이를 몸 앞에 비껴 든 싸움꾼(사용자 기본자세). 튀어 나갈 듯 들떠 있다가, 한 번 휘두르면 몸이 통째로 딸려 간다."""
from stage import *

B = STANCE["WallBreaker"]
PICK = V(0, 3.12, -2.25)     # 곡괭이 날 끝
BUTT = V(0, -1.3, 0)
HEADP = V(0, 3.3, 0)
Hy, Ly = .05, 1.35           # 오른손 · 왼손이 쥐는 자리


def two(P, r, d, edge, left=1.45, er=(0, 0, 0), el=(0, 0, 0), slide=0.0):
    """오른손을 r(캐릭터 공간)에, 자루 방향 d · 날 쪽 edge. 왼손은 자루의 left 자리"""
    P = hold(arm(P, "R", r, er, space="char"), d, edge, slide=slide)
    return grab(P, left, el)


def at(P, pt, w, d, edge, left=1.45, er=(0, 0, 0), el=(0, 0, 0)):
    """무기의 점 pt 가 캐릭터 공간 w 에 오게 두 손으로 쥔다"""
    return grab(place(P, "R", pt, w, d, edge, er), left, el)


# 대기: 웅크린 채 앞뒤로 들썩인다
IN = nudge(B, y=.1, z=.06, lean=-3.5, look=(2, 0), arms=2)
ITCH = nudge(B, y=-.05, z=-.1, lean=2.5, yaw=4, look=(2, -6))

# 들림: 지팡이를 가로로 움켜쥐고 버둥댄다
h0 = body(B, 0, 0, 0, lean=10, yaw=-14, roll=0, look=(6, 0))
HL = dangle(two(body(h0, x=-.2, roll=8, look=(4, 8)), (.95, .35, -1.35), (-1, .28, .1), (0, -.4, -1), 1.5, (.3, -.5, -.3), (-.2, -.5, -.3)), 30, -14)
HR = dangle(two(body(h0, x=.2, roll=-8, look=(8, -8)), (1.05, .15, -1.35), (-1, .12, .1), (0, -.4, -1), 1.5, (.3, -.5, -.3), (-.2, -.5, -.3)), -12, 28)

# 내려놓임: 물미를 땅에 쾅 박으며 웅크려 앉는다
d = foot(foot(body(B, 0, -1.0, -.1, lean=30, yaw=-22, look=(-2, 0)), "R", .85, 1.0, tilt=36), "L", -.6, -.75, tilt=22)
DROP1 = at(d, BUTT, (1.0, -3, -1.65), (-.02, 1, -.05), (-.3, 0, -1), 1.5, (.25, -.4, -.3), (-.1, -.3, -.5))
DROP2 = at(body(d, 0, -1.16, -.12, lean=36, yaw=-20, look=(-2, 0)), BUTT, (1.0, -3, -1.65), (-.02, 1, -.04), (-.3, 0, -1), 1.5, (.25, -.3, -.3), (-.1, -.2, -.5))

# 피격: 턱이 들리며 뒤로 밀리지만 자루는 놓지 않는다
p = foot(foot(body(B, 0, -.35, .55, lean=2, yaw=-30, roll=4, look=(14, -10)), "R", .75, 1.45, tilt=6), "L", -.6, .05, tilt=-8)
HIT1 = two(p, (1.35, -.45, -.75), (-.55, .75, .15), (.2, 0, -1), 1.45, (.3, -.2, -.1), (-.2, -.5, -.4))
HIT2 = nudge(HIT1, y=-.15, z=.12, lean=16, look=(-10, 6))

# 막기: 자루를 비껴 세워 몸 앞에 버틴다
g = foot(foot(body(B, 0, -.75, .2, lean=20, yaw=-40, look=(-2, 0)), "R", 1.0, 1.25, tilt=24), "L", -.6, -.95, tilt=24)
GUARD = two(g, (.85, -.75, -1.55), (-.32, 1, -.12), (.3, 0, -1), 2.1, (.25, -.4, -.4), (-.1, -.4, -.6))
GUARD0 = nudge(GUARD, y=.3, z=.1, lean=-16, yaw=22)
GUARDB = nudge(GUARD, y=-.1, z=.18, lean=3)

# 피하기: 몸을 확 낮추며 옆으로 파고든다
v = foot(foot(body(B, -1.05, -1.0, -.1, lean=34, yaw=8, roll=20, look=(-2, 0, 4)), "L", -1.75, -.55, tilt=30, out=-18), "R", .45, .75, tilt=34, out=-34)
DODGE = two(v, (.45, -1.3, -1.35), (-.9, .55, -.1), (0, .3, -1), 1.45, (.2, -.2, -.3), (-.2, -.4, -.4))
DODGE2 = nudge(DODGE, y=.12, lean=-4)

# ------------------------------------------------ 쪼개기: 등 뒤까지 젖혔다가 정수리로 내리찍고, 박힌 날을 뽑는다
a = foot(foot(body(B, .05, -.35, .5, lean=-4, yaw=-52, look=(-4, 0)), "R", .95, 1.25, tilt=6), "L", -.6, -.8, tilt=-16)
BACK = two(a, (1.65, .55, .35), (.2, .75, .85), (0, .7, -.6), 1.35, (.3, .1, .2), (.2, .1, -.1))
b = foot(foot(body(B, 0, .15, .05, lean=-24, yaw=-26, look=(10, 0)), "R", .75, .75, tilt=-10), "L", -.55, -.85, tilt=-26, up=.45, toe=1)
HIGH = two(b, (.85, 2.35, -.15), (-.05, .1, 1), (0, 1, -.1), 1.3, (0, .5, 0), (.2, .5, -.1))
c = foot(foot(body(B, 0, -1.0, -1.35, lean=48, yaw=12, look=(-20, 0)), "R", .75, .6, tilt=54), "L", -.6, -1.7, tilt=16)
CHOP = at(c, PICK, (0, -2.4, -6.0), (0, -.3, -1), (0, -1, .1), .4, (-.1, 0, -.5), (.2, 0, -.5))
SINK_ = at(nudge(c, y=-.12, z=-.12, lean=4), PICK, (0, -2.7, -6.05), (0, -.34, -1), (0, -1, .15), .4, (-.1, 0, -.5), (.2, 0, -.5))
y = foot(foot(body(B, .1, -.85, .15, lean=4, yaw=-34, look=(-10, 0)), "R", .9, 1.1, tilt=18), "L", -.6, -1.7, tilt=-30)
YANK = two(y, (1.1, -.55, -1.1), (-.12, .3, -1), (0, -1, -.3), 1.5, (.25, .1, .2), (.2, -.1, -.2))

# ------------------------------------------------ 무너뜨리기: 옆구리 뒤로 낮게 뺐다가 행 전체를 휩쓴다
s = foot(foot(body(B, .1, -.85, .35, lean=20, yaw=-74, look=(-4, 0)), "R", 1.05, 1.1, tilt=22), "L", -.55, -.95, tilt=12)
LOW = two(s, (1.35, -.75, .55), (.35, -.12, 1), (1, 0, -.35), 1.4, (.2, -.1, .3), (.3, -.1, 0))
LOW2 = nudge(LOW, y=-.12, z=.08, lean=3, yaw=-8)
m = foot(foot(body(B, 0, -.75, -.9, lean=26, yaw=10, look=(-6, 0)), "R", .95, .75, tilt=36), "L", -.75, -1.5, tilt=18)
MID = two(m, (.7, -.35, -1.95), (.25, .04, -1), (-1, 0, -.25), 1.4, (0, -.1, -.4), (.2, -.1, -.4))
w = foot(foot(body(B, -.1, -.8, -.8, lean=22, yaw=74, look=(-6, 0)), "R", .7, .3, tilt=36, turn=40), "L", -.95, -1.3, tilt=16, turn=30)
END = two(w, (-.75, -.1, -2.1), (-1, .16, .2), (-.2, 0, 1), 1.4, (-.2, 0, -.5), (.1, .1, -.1))
END2 = nudge(END, y=-.05, yaw=9, lean=3)
END3 = nudge(END, y=.1, yaw=3, lean=-6)

# ------------------------------------------------ 허물다: 한 바퀴 돌려 기세를 싣고, 뛰어올라 온몸으로 내리꽂는다
t1 = foot(foot(body(B, 0, -.3, .2, lean=4, yaw=-50, look=(-2, 0)), "R", .85, .85, tilt=10), "L", -.6, -.7, tilt=2)
SP1 = hold(arm(t1, "R", (1.0, 1.75, -1.0), (.1, .1, -.3), space="char"), (.3, .1, 1), (1, 0, -.3), slide=1.4)
SP1 = arm(SP1, "L", (-1.75, -.55, -.35), (-.15, 0, 0))
SP2 = hold(SP1, (1, .1, -.15), (0, 0, -1), slide=1.4)
SP3 = hold(SP1, (0, .1, -1), (-1, 0, 0), slide=1.4)
SP4 = hold(SP1, (-1, .1, 0), (0, 0, 1), slide=1.4)
q = foot(foot(body(B, .05, -1.15, .45, lean=30, yaw=-44, look=(8, 0)), "R", 1.0, 1.25, tilt=44), "L", -.65, -.65, tilt=32)
COIL = two(q, (1.6, .1, .45), (.15, .55, 1), (0, .8, -.6), 1.35, (.3, .1, .2), (.2, 0, -.1))
j = body(B, 0, 1.7, -.3, lean=-30, yaw=-18, look=(-2, 0))
jj = dangle(j, -42, 34)
AIR = two(jj, (.75, 3.9, .3), (-.04, .15, 1), (0, 1, -.1), 1.3, (0, .6, .1), (.2, .6, 0))
e = foot(foot(body(B, 0, -1.45, -1.5, lean=60, yaw=10, look=(-34, 0)), "R", .85, .55, tilt=62), "L", -.65, -1.8, tilt=30)
SMASH = at(e, PICK, (-.3, -3.35, -5.6), (0, -.45, -1), (0, -1, .2), 1.2, (-.1, -.1, -.5), (.2, -.1, -.5))
SMASH2 = at(nudge(e, y=-.12, lean=4), PICK, (-.3, -3.55, -5.65), (0, -.47, -1), (0, -1, .25), 1.2, (-.1, -.1, -.5), (.2, -.1, -.5))
SMASH3 = at(body(e, 0, -1.2, -1.2, lean=44, yaw=4, look=(-6, 0)), PICK, (-.5, -3.4, -5.4), (.2, -.4, -1), (0, -1, .35), .8, (-.1, 0, -.3), (.2, 0, -.3))

# ------------------------------------------------ 제 살 깎기: 자루 끝으로 곁의 벽(아군)을 툭 쳐 올리고 포효 — 기세를 옮겨 받는다
k0 = foot(foot(body(B, 0, -.5, .1, lean=14, yaw=-62, look=(-12, -20)), "R", .95, .85, tilt=20), "L", -.6, -.75, tilt=10)
KPRE = two(k0, (.95, .25, -1.25), (-.45, .8, -.55), (.2, 0, -1), 1.5, (.2, -.4, -.3), (-.2, -.3, -.3))
k1 = foot(foot(body(B, .15, -.8, .2, lean=24, yaw=-84, look=(-16, -30)), "R", 1.15, .75, tilt=26, out=8), "L", -.6, -.6, tilt=12)
KNOCK = two(k1, (1.75, -.75, -.6), (-.3, 1, -.6), (0, 0, -1), 1.5, (.3, -.2, -.1), (.1, -.4, -.3))
r = foot(foot(body(B, 0, -.15, .15, lean=-24, yaw=-20, look=(26, 0)), "R", 1.15, .75, tilt=-6, out=10), "L", -.95, -.6, tilt=-16, out=10)
ROAR = hold(arm(r, "R", (2.35, 1.1, .1), (.3, .1, .1), space="char"), (.35, 1, -.05), (0, 0, -1), slide=1.0)
ROAR = arm(ROAR, "L", (-2.35, .0, -.35), (-.35, -.1, -.1))
ROAR2 = nudge(ROAR, y=.08, lean=-4, arms=4)

# ------------------------------------------------ 호흡: 자루에 기대 쪼그려 앉아 숨을 고른다
n = foot(foot(body(B, 0, -1.25, .15, lean=24, yaw=-30, look=(-22, 0)), "R", .85, .75, tilt=52), "L", -.6, -.55, tilt=30)
SIT = at(n, BUTT, (.85, -3, -1.75), (.02, 1, -.02), (-.3, 0, -1), 2.0, (.2, -.3, -.4), (-.2, -.2, -.4))
SITIN = at(body(n, 0, -1.08, .2, lean=12, yaw=-30, look=(0, 0)), BUTT, (.85, -3, -1.75), (.02, 1, -.02), (-.3, 0, -1), 2.0, (.2, -.2, -.3), (-.2, -.1, -.3))

M = [
    Motion("Idle", [(0, B, ""), (1.0, ITCH, "[약] 앞으로 들썩"), (2.3, IN, "[약] 들숨"), (4.0, B, "")], loop=True, smooth=True, note="대기: 웅크린 채 튀어 나갈 듯 들썩인다(사용자 기본자세)"),
    Motion("Held", [(0, HL, ""), (.95, HR, ""), (1.9, HL, "")], loop=True, smooth=True, note="들림: 지팡이를 움켜쥐고 버둥댄다"),
    Motion("Drop", [(0, mix(B, DROP1, .25), ""), (.1, DROP1, "[강] 물미를 박음", "snap"), (.45, DROP2, "[중] 더 웅크림"), (1.0, B, "[약] 고쳐 쥠")], [(.08, "Fx", dict(n="ButtSlam")), (.09, "Shake", dict(a=.25, d=.2))],
           note="내려놓임: 자루 끝을 땅에 쾅 박으며 웅크려 앉는다", extra="BlendIn = 0.05;BlendOut = 0.3"),
    Motion("Hit", [(0, mix(B, HIT1, .35), ""), (.08, HIT1, "[강] 턱이 들림", "snap"), (.33, HIT2, "[약] 도로 웅크림"), (.75, B, "[중] 더 들뜬다")], [(.33, "Fx", dict(n="Riled"))], note="피격: 뒤로 밀리지만 자루를 놓지 않고 도로 웅크린다", extra="BlendIn = 0.02;BlendOut = 0.25"),
    Motion("Guard", [(0, GUARD0, ""), (.09, GUARD, "[강] 자루를 세움", "snap"), (.22, GUARDB, "[약] 밀림"), (.6, GUARD, "")], [(.08, "Fx", dict(n="StaffBlock"))], note="방어: 자루를 비껴 세워 버틴다", extra="BlendIn = 0.03;BlendOut = 0.35"),
    Motion("Dodge", [(0, mix(B, DODGE, .35), ""), (.1, DODGE, "[강] 낮게 파고듦", "snap"), (.4, DODGE2, "[약]"), (.95, B, "[중]")], [(.1, "Fx", dict(n="VaultLand"))], note="회피: 몸을 확 낮추며 옆으로 파고든다", extra="BlendIn = 0.02;BlendOut = 0.25"),
    Motion("Skills.Cleave", [(0, B, ""), (.34, BACK, "[중] 등 뒤로"), (.5, nudge(BACK, y=-.08, z=.06, lean=-2), "[약] 멈칫"), (.82, HIGH, "[중] 머리 위로"), (1.0, nudge(HIGH, lean=-4, y=.04), "[약] 꼭대기"),
                             (1.07, CHOP, "[강] 내리찍음", "snap"), (1.17, SINK_, "[강] 파고듦"), (1.5, nudge(SINK_, y=.06, lean=-3), "[약] 박힌 채 버팀"), (1.62, YANK, "[중] 홱 뽑음"), (1.95, nudge(YANK, y=.12, lean=-4), "[약]")],
           [(.12, "Dash", dict(to="Target", gap=5, d=.24, e="sineInOut")), (1.0, "Trail", dict(on=True)), (1.07, "Hit", dict(i=1, fx="PickSlam")), (1.08, "Stop", dict(d=.1)), (1.08, "Shake", dict(a=.45, d=.3)), (1.2, "Trail", dict(on=False)),
            (1.56, "Fx", dict(n="Yank")), (1.7, "Free", {}), (1.76, "Dash", dict(to="Home", d=.3, e="sineInOut"))],
           note="쪼개기: 등 뒤까지 젖혔다가 정수리로 내리찍고, 박힌 날을 홱 뽑는다", extra="BlendOut = 0.3"),
    Motion("Skills.BringDown", [(0, B, ""), (.42, LOW, "[중] 옆구리 뒤로"), (.72, LOW2, "[약] 더 감아 멈춤"), (.79, MID, "[강] 휩쓸기", "thru"), (.86, END, "[강]", "snap"), (.98, END2, "[중] 몸이 딸려 감"), (1.45, END3, "[약] 버팀"), (1.7, END3, "")],
           [(.14, "Dash", dict(to="Target", gap=6, d=.24, e="sineInOut")), (.7, "Trail", dict(on=True)), (.74, "Fx", dict(n="Sweep")), (.8, "Hit", dict(i=1, fx="SweepHit")), (.81, "Stop", dict(d=.06)), (.81, "Shake", dict(a=.35, d=.3)), (1.0, "Trail", dict(on=False)),
            (1.38, "Free", {}), (1.45, "Dash", dict(to="Home", d=.3, e="sineInOut"))],
           note="무너뜨리기: 곡괭이를 옆구리 뒤로 낮게 뺐다가 행 전체를 휩쓴다. 몸이 칼을 따라 돌아간다", extra="BlendOut = 0.3"),
    Motion("Skills.TearDown", [(0, B, ""), (.26, SP1, "[중] 치켜들어"), (.36, SP2, "[약]", "thru"), (.46, SP3, "[약]", "thru"), (.55, SP4, "[약]", "thru"), (.63, SP1, "[약]", "thru"), (.7, SP2, "[중]", "thru"), (.77, SP3, "[중]", "thru"), (.84, SP4, "[중]", "thru"), (1.12, COIL, "[강] 잡아채 웅크림"),
                               (1.36, nudge(COIL, y=-.1, lean=3), "[약] 눌러 모음"), (1.56, AIR, "[중] 뛰어오름"), (1.7, nudge(AIR, y=.08, lean=-4), "[약] 꼭대기"), (1.78, SMASH, "[강] 내리꽂음", "snap"), (1.9, SMASH2, "[강]"), (2.35, SMASH3, "[약] 버팀"), (2.6, SMASH3, "")],
           [(.24, "Trail", dict(on=True)), (.3, "Fx", dict(n="Windmill")), (1.0, "Trail", dict(on=False)), (1.4, "Dash", dict(to="Target", gap=5, d=.36, arc=1.6, e="sineInOut")), (1.7, "Trail", dict(on=True)), (1.78, "Hit", dict(i=1, fx="TearDownBlast")),
            (1.79, "Stop", dict(d=.14)), (1.79, "Shake", dict(a=.85, d=.55)), (1.95, "Trail", dict(on=False)), (2.25, "Free", {}), (2.35, "Dash", dict(to="Home", d=.35, e="sineInOut"))],
           note="허물다: 한 손으로 두 바퀴 돌려 기세를 싣고, 잡아채 웅크렸다가 뛰어올라 온몸으로 내리꽂는다", extra="BlendOut = 0.35"),
    Motion("Skills.SelfCarve", [(0, B, ""), (.32, KPRE, "[중] 자루를 당김"), (.46, KPRE, ""), (.54, KNOCK, "[강] 물미로 찍음", "snap"), (.86, nudge(KNOCK, y=-.05, lean=3), "[약]"), (1.16, ROAR, "[강] 가슴을 펴고 포효"), (1.6, ROAR2, "[중]"), (1.85, ROAR, "")],
           [(.54, "Fx", dict(n="SelfStrike")), (.55, "Stop", dict(d=.07)), (.55, "Shake", dict(a=.3, d=.25)), (1.12, "Fx", dict(n="Roar")), (1.5, "Free", {})],
           note="제 살 깎기: 자루 끝으로 곁을 쾅 찍고, 가슴을 펴며 포효한다", extra="BlendOut = 0.35"),
    Motion("Skills.Guard", [(0, B, ""), (.24, mix(B, GUARD0, .7), "[약]"), (.34, GUARD, "[강] 자루를 세움", "snap"), (.5, GUARDB, "[약]"), (1.15, GUARD, "[약] 버팀")], [(.34, "Fx", dict(n="StaffBlock"))], note="가드: 자루를 비껴 세워 버틴다", extra="BlendOut = 0.4"),
    Motion("Skills.Meditate", [(0, B, ""), (.55, SIT, "[중] 자루를 짚고 쪼그려 앉음"), (1.6, SITIN, "[약] 크게 들이쉼"), (2.6, SIT, "[약] 내쉼"), (3.0, SIT, "")], [(.9, "Fx", dict(n="Meditate"))], note="호흡: 자루에 기대 쪼그려 앉아 숨을 고른다", extra="BlendOut = 0.45"),
]
HEAD = """
	Motions/WallBreaker — 월 브레이커(곡괭이 지팡이, 두 손). 2026-12-26 새로 짬(사용자 기본자세에서 출발).
	생성 파일 — 손으로 고치지 말 것. 자세는 tools/combat/stage/breaker.py 에 손으로 적혀 있다: python tools/combat/stage/run.py breaker
	느낌: 잔뜩 웅크리고 고개만 치켜든 싸움꾼. 튀어 나갈 듯 들떠 있다가, 한 번 휘두르면 몸이 통째로 딸려 간다.
"""
CLASS, WEAPON = "WallBreaker", "PickStaff"
