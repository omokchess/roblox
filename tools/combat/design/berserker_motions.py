"""광전사 모션 파일(src/shared/Combat/Motions/Berserker.luau)을 통째로 만든다(2026-10-03, 2026-12-18 피의 참마대검으로 다시).
자세 = berserker2_gen.py 출력(berserker2_out.txt, 주석 줄이 자세 설명). 키마다 무기 W 회전을 앞 키에 가장 가까운 표기로 감아 적고,
키 줄 끝에 박 주석([약]/[중]/[강])을 단다. **Luau 를 손으로 고치지 말 것** — 여기와 berserker2_gen.py 를 고쳐 다시 뽑는다.
Duration 과 Events(시각·종류)는 게임 로직이 쓰므로 그대로 둔다. 쓰는 법: python berserker2_gen.py && python berserker_motions.py"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from motion_writer import fmt, load_poses, wrap_to  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "..", "src", "shared", "Combat", "Motions", "Berserker.luau")
SRC = os.path.join(HERE, "berserker2_out.txt")
POSES = load_poses(SRC)
NOTES = dict(re.findall(r"^-- (\w+) (.*)$", open(SRC, encoding="utf-8").read(), re.M))
W_ONLY = ["IDLE_IN", "IDLE_MID", "FID_L", "FID_R"]  # W 값만 쓰는 자세(local 로 적지 않는다)


def w_near(name, ref="CALM"):
    return wrap_to(POSES[name]["W"], POSES[ref]["W"])


def keys(spec, ind):
    """spec = [(t, 곡선, 자세, {덮을 것}, 박 주석)] → K(...) 줄들"""
    lines, prev = [], None
    for t, e, pose, over, beat in spec:
        over = dict(over or {})
        w = list(POSES[pose]["W"])
        if prev is not None:
            w = wrap_to(w, prev)
        if w != POSES[pose]["W"]:
            over["W"] = w
        prev = w
        es = "nil" if e is None else '"%s"' % e
        body = (", { " + ", ".join("%s = %s" % (k, fmt(v)) for k, v in over.items()) + " }") if over else ""
        lines.append(f"{ind}K({t}, {es}, {pose}{body}), -- {beat}")
    return "\n".join(lines)


def motion(name, comment, duration, spec, events=(), extra=(), ind="\t\t"):
    out = "".join(f"{ind}-- {c}\n" for c in comment.split("\n"))
    out += f"{ind}{name} = {{\n{ind}\tDuration = {duration},\n" + "".join(f"{ind}\t{x},\n" for x in extra)
    out += f"{ind}\tKeys = {{\n{keys(spec, ind + chr(9) * 2)}\n{ind}\t}},\n"
    if events:
        out += f"{ind}\tEvents = {{\n" + "".join(f"{ind}\t\t{e},\n" for e in events) + f"{ind}\t}},\n"
    return out + f"{ind}}},\n"


def root(pose, **kw):
    """자세의 Root 를 일부만 바꿈: y = 높이, yaw = 돌림"""
    r = list(POSES[pose]["Root"])
    if "y" in kw:
        r[1] = kw["y"]
    if "yaw" in kw:
        r[4] = kw["yaw"]
    return r


HEAD = '''--!strict
--[[
	광전사 — 피의 참마대검(판때기 같은 큰 칼)을 든 차분한 전투광. (2026-09-28, 다시 2026-10-02·03, 대검으로 다시 2026-12-18)
	** 이 파일은 tools/combat/design/berserker_motions.py 가 만든다(자세는 berserker2_gen.py) — 손으로 고치지 말 것 **

	성격: 평소엔 **차분한 전투광**(2026-10-02 사용자) — 꼿꼿이 힘 빼고 서서 대검을 한 손에 늘어뜨려 날 끝을 오른쪽 앞 땅에 얹어 두고,
	      느리고 깊게 숨 쉰다. 싸울 때만 두 손으로 움켜쥐고 터진다. 맞으면 움찔한 뒤 한 손으로 대검을 치켜들고 포효한다.
	2026-12-18(사용자: "버서커 대검 날 비율이 너무 작아. 손잡이 부분은 1/4정도만 남게"):
	  - 손잡이가 짧아져(y -0.92~0.30) 두 손을 손잡이에 모아 쥔다: 오른손 y 0, 왼손 y -0.65. 날은 0.5~5.3.
	  - 도끼 → 판때기 대검의 무게: 골반이 먼저 돌고 날은 뒤처져 끌려온다(LAG·OVER·A_MID·B_MID·WHIRL_LEAD), 센 박 뒤엔 날이 튀었다가
	    무게째 내려앉고(CHOP_UP → CHOP_SET), 벤 날은 몸을 끌고 흘러간다(A_FOLLOW·B_FOLLOW). 뽑을 땐 골반을 빼 끌어당긴다.
	  - 땅에 닿는 자세는 날 윤곽의 가장 낮은 점이 땅(y -3) 바로 위 -2.98. 나머지는 날이 땅·몸을 안 지난다(berserker_check.py 로 0.01초마다 셈).
	참고: 대검(그레이트소드) 어깨 메기 → 내려찍기, 쌍베기는 벤 힘을 안 멈추고 어깨 뒤로 돌려 잇는 몰리네(moulinet), 회오리는 해머던지기.
	박: 스킬 = 약→중→강→중→약, 반응(피격·방어·회피·내려놓임)·버릇 = 강약중강약. [ ] = 그 키로 가는 박의 세기.
	무기 종류: Axe2H (WeaponDefinitions.Bloodsword).
]]
local Kit = require(script.Parent.Parent.MotionKit)
local K = Kit.K

'''
t = HEAD + "\n".join(f"-- {NOTES[n]}\nlocal {n} = {{ " + ", ".join(f"{k} = {fmt(v)}" for k, v in POSES[n].items()) + " }" for n in POSES if n not in W_ONLY)
t += f'''

return {{
	Stance = CALM,

	-- 대기: 차분한 전투광 — 힘 빼고 서서 느리고 깊게 숨 쉰다(Kit.Breath, Smooth). 가슴이 오르내려도 날 끝은 땅에 얹힌 자리 그대로(In·Mid 의 W)
	Idle = Kit.Breath(CALM, {{
		Duration = 4.4,
		Chest = 2.5,
		Rise = 0.02,
		Head = -1.2,
		In = {{ W = {fmt(w_near("IDLE_IN"))} }},
		Mid = {{ Head = {{ -7, 18, -2 }}, W = {fmt(w_near("IDLE_MID"))} }},
	}}),

	-- 버릇(가끔): 목을 천천히 한쪽으로 꺾었다 반대로 꺾어 풀고(뚝) 다시 적을 본다 — 몸통·머리만(대검은 땅에 얹힌 그대로, W 는 그 보정)
	Fidgets = {{
		{{
			Duration = 2.2,
			BlendIn = 0.35,
			BlendOut = 0.45,
			Keys = {{
				{{ t = 0, Head = {{ -6, 16, -3 }}, Torso = {{ -6, 2, 0 }}, W = {fmt(POSES["CALM"]["W"])} }}, -- [약]
				{{ t = 0.6, e = "sineInOut", Head = {{ -2, 8, 22 }}, Torso = {{ -5, 2, 3 }}, W = {fmt(w_near("FID_L"))} }}, -- [강] 한쪽으로
				{{ t = 1.1, e = "sineInOut", Head = {{ -4, 22, -20 }}, Torso = {{ -5, 2, -3 }}, W = {fmt(w_near("FID_R"))} }}, -- [중] 반대로
				{{ t = 1.25, e = "expoOut", Head = {{ -5, 22, -25 }}, Torso = {{ -5, 2, -3 }}, W = {fmt(w_near("FID_R"))} }}, -- [강] 뚝
				{{ t = 2.2, e = "sineInOut", Head = {{ -6, 16, -3 }}, Torso = {{ -6, 2, 0 }}, W = {fmt(POSES["CALM"]["W"])} }}, -- [약]
			}},
		}},
	}},

'''
t += motion("Held", "들림: 차분하게 — 버둥대지 않고 축 늘어져 매달린 채 대검을 한 손에 늘어뜨리고, 고개만 들어 내려다본다. 시계추처럼 느리게 흔들린다", 3.0, [
    (0, None, "CALM_HANG", None, "[강] 무게가 처짐"),
    (1.5, None, "HANG_SWAY", None, "[약] 되돌아 흔들림"),
], extra=["Loop = true", "Smooth = true"], ind="\t")
t += "\n" + motion("Drop", "내려놓임: 차분하게 — 날 끝이 먼저 땅에 닿고 무릎이 무게를 받는다(쿵). 숨을 한 번 내쉬며 목을 기울이고 선다", 1.2, [
    (0, None, "CALM_HANG", {"Root": [0, 0.3, 0, 0, -18, 0]}, "[약]"),
    (0.08, "quadIn", "DROP_TIP", None, "[중] 날 끝이 먼저 땅에"),
    (0.14, "quadOut", "DROP_LAND", None, "[강] 쿵 — 무릎이 받음"),
    (0.5, "sineOut", "DROP_UP", None, "[중] 숨을 내쉬며 일어섬"),
    (0.8, "sineInOut", "CALM", {"Head": [-4, 18, -10]}, "[약] 목을 반대로"),
    (1.2, "sineInOut", "CALM", None, "[약]"),
], ['{ t = 0.14, k = "Shake", a = 0.15, d = 0.2 }'], ["BlendIn = 0.05"], ind="\t")
t += "\n" + motion("Hit", "피격(격분): 몸만 밀리고 무거운 날은 땅에 남는다 → 웅크려 힘을 모아 → 골반으로 밀어 올려 한 손으로 대검을 치켜들고 포효 → 날 끝이 땅에 쿵", 0.95, [
    (0, None, "CALM", None, "[약]"),
    (0.05, "expoOut", "FLINCH", None, "[강] 맞고 젖혀짐"),
    (0.12, "sineInOut", "COIL", None, "[약] 웅크려 모음(골반 먼저)"),
    (0.24, "quadOut", "ROAR", None, "[중] 치켜듦"),
    (0.5, "sineOut", "ROAR_PEAK", None, "[강] 포효 끝 — 무게가 뒤로"),
    (0.78, "quadIn", "THUD", None, "[중] 날 끝이 땅에 쿵"),
    (0.95, "sineInOut", "CALM", None, "[약]"),
], ['{ t = 0.24, k = "Fx", n = "Roar" }', '{ t = 0.25, k = "Shake", a = 0.2, d = 0.3 }'], ["BlendIn = 0.02"], ind="\t")
t += "\n" + motion("Guard", "방어: 날 끝을 땅에 받친 채 손잡이만 끌어 올려 넓은 날을 벽처럼 비스듬히 세우고 그 뒤에서 받는다", 0.7, [
    (0, None, "CALM", None, "[약]"),
    (0.03, "sineOut", "BLOCK_IN", None, "[중] 손잡이를 끌어 올림"),
    (0.07, "quadOut", "BLOCK", None, "[강] 벽처럼 세움"),
    (0.2, "sineOut", "BLOCK_PUSH", None, "[약] 받고 뒤로 밀림"),
    (0.36, "sineInOut", "BLOCK_SET", None, "[중] 어깨로 되밀기"),
    (0.54, "sineIn", "BLOCK_IN", None, "[약] 내림"),
    (0.7, "sineOut", "CALM", None, "[약]"),
], ['{ t = 0.08, k = "Fx", n = "HaftBlock" }'], ["BlendIn = 0.03"], ind="\t")
t += "\n" + motion("Dodge", "회피: 몸이 먼저 낮게 공격 밑으로 파고들고, 뒤처진 대검을 땅에 끌며 왼 어깨로 들이받는다", 0.7, [
    (0, None, "CALM", None, "[약]"),
    (0.08, "expoOut", "DUCK", None, "[중] 푹 숙임 — 날은 옆에 남는다"),
    (0.2, "expoOut", "CHECK", None, "[강] 왼 어깨로 들이받음"),
    (0.4, "sineOut", "CHECK_SET", None, "[약] 앞발에 무게가 실려 멎음"),
    (0.54, "sineInOut", "LAG", None, "[중] 끌린 날이 옆으로 돌아옴"),
    (0.7, "sineOut", "CALM", None, "[약]"),
], ['{ t = 0.2, k = "Fx", n = "ShoulderCheck" }'], ["BlendIn = 0.02"], ind="\t")

sk = []
sk.append(motion("BloodCrash", "핏빛 분쇄: 골반이 먼저 돌며 대검을 뒤로 끌고 웅크렸다 도약 → 뒤에서 퍼 올려 등 뒤로 넘기고 → 골반 먼저 던져 내려찍는다 → 날이 한 번 튀고 무게째 내려앉는다", 1.7, [
    (0, None, "CALM", None, "[약]"),
    (0.09, "sineInOut", "LAG", None, "[약] 골반 먼저 — 날은 옆으로 처져 긁힌다"),
    (0.2, "quadOut", "DRAG", None, "[중] 깊게 웅크려 뒤로 끎"),
    (0.31, "sineInOut", "GATHER", {"Root": root("GATHER", y=0.15)}, "[약] 뛰어오르며 왼손을 보태 퍼 올림"),
    (0.37, "sineIn", "SCOOP", {"Root": root("SCOOP", y=0.3)}, "[중] 어깨 위로"),
    (0.45, "sineOut", "RAISE", {"Root": root("RAISE", y=0.35)}, "[중] 등 뒤로 넘김"),
    (0.51, "sineIn", "OVER", None, "[중] 골반이 먼저 앞으로, 날은 머리 위"),
    (0.55, "quadOut", "CHOP", None, "[강] 내려찍음"),
    (0.68, "quadOut", "CHOP_UP", None, "[중] 날이 튐"),
    (0.84, "quadIn", "CHOP_SET", None, "[중] 무게째 내려앉음"),
    (1.06, "sineInOut", "CHOP_PULL", None, "[약] 골반을 빼 뽑음"),
    (1.36, "sineInOut", "THUD", None, "[약] 한 손으로 늘어뜨려 물러섬"),
    (1.7, "sineInOut", "CALM", None, "[약]"),
], ['{ t = 0.22, k = "Fx", n = "BloodBoil" }', '{ t = 0.22, k = "Dash", to = "Target", gap = 4.2, d = 0.3, arc = 3.5 }', '{ t = 0.42, k = "Trail", on = true }',
    '{ t = 0.55, k = "Hit", i = 1, fx = "BloodCrash" }', '{ t = 0.56, k = "Stop", d = 0.14 }', '{ t = 0.57, k = "Shake", a = 0.9, d = 0.5 }',
    '{ t = 0.7, k = "Trail", on = false }', '{ t = 1.15, k = "Dash", to = "Home", d = 0.35 }']))
sk.append(motion("DoubleSlash", "쌍베기: 오른 어깨에 걸머져 왼쪽 아래로 → 벤 힘을 멈추지 않고 왼쪽 뒤로 돌려 왼 어깨 위에서 오른쪽 아래로 — 골반이 늘 날보다 먼저 돈다", 1.5, [
    (0, None, "CALM", None, "[약]"),
    (0.09, "sineInOut", "A_LOAD", None, "[약] 골반 먼저 감으며 왼손을 보탬"),
    (0.15, "sineIn", "A_LIFT", None, "[중] 어깨로 올림"),
    (0.2, "sineOut", "CUT_A0", None, "[중] 오른 어깨에 걸머짐"),
    (0.26, "sineIn", "A_MID", None, "[중] 골반이 앞을 보고 날은 뒤처져 옴"),
    (0.3, "quadOut", "CUT_A1", None, "[중] 왼쪽 아래로"),
    (0.37, "sineOut", "A_FOLLOW", None, "[약] 날 무게에 끌려 돎"),
    (0.46, "sineInOut", "CUT_B0", None, "[중] 왼 어깨 위로 돌려 넘김"),
    (0.52, "sineIn", "B_MID", None, "[중] 골반 먼저 풀림"),
    (0.56, "quadOut", "CUT_B1", None, "[강] 오른쪽 아래로 — 날 끝이 땅을 침"),
    (0.72, "quadOut", "B_FOLLOW", None, "[중] 앞무릎으로 무너짐"),
    (1.02, "sineInOut", "B_SET", None, "[약] 숨을 고름"),
    (1.26, "sineInOut", "THUD", None, "[약] 한 손으로 늘어뜨려 물러섬"),
    (1.5, "sineInOut", "CALM", None, "[약]"),
], ['{ t = 0.05, k = "Dash", to = "Target", gap = 4, d = 0.2 }', '{ t = 0.2, k = "Trail", on = true }', '{ t = 0.3, k = "Hit", i = 1, fx = "AxeSlashA" }',
    '{ t = 0.31, k = "Stop", d = 0.06 }', '{ t = 0.56, k = "Hit", i = 2, fx = "AxeSlashB" }', '{ t = 0.57, k = "Stop", d = 0.1 }', '{ t = 0.58, k = "Shake", a = 0.5, d = 0.3 }',
    '{ t = 0.75, k = "Trail", on = false }', '{ t = 1.05, k = "Dash", to = "Home", d = 0.3 }']))
sk.append(motion("Burst", "광역 폭발: 왼쪽으로 감았다가 해머던지기처럼 두 바퀴 — 골반이 끌고 날은 뒤처져 온다 → 몸이 멈추면 날이 앞질러 나가 머리 위로 넘어가고 → 땅에 내리꽂아 폭발", 2.0, [
    (0, None, "CALM", None, "[약]"),
    (0.2, "sineInOut", "WHIRL_WIND", None, "[약] 왼쪽으로 감음"),
    (0.32, "sineIn", "WHIRL_LEAD", None, "[중] 골반이 먼저 터짐"),
    (0.55, "linear", "WHIRL", None, "[중] 첫 바퀴"),
    (0.8, "linear", "WHIRL", {"Root": root("WHIRL", yaw=-690)}, "[중] 두 바퀴"),
    (0.9, "sineOut", "WHIRL_THROW", None, "[약] 몸이 멈추고 날이 앞질러 들림"),
    (1.0, "sineOut", "RAISE", {"Root": root("RAISE", y=0.2, yaw=-740)}, "[중] 등 뒤로 넘김"),
    (1.06, "sineIn", "OVER", {"Root": root("OVER", yaw=-730)}, "[중] 골반 먼저 앞으로"),
    (1.1, "quadOut", "CHOP", {"Root": root("CHOP", yaw=-728)}, "[강] 내리꽂음"),
    (1.24, "quadOut", "CHOP_UP", {"Root": root("CHOP_UP", yaw=-730)}, "[중] 날이 튐"),
    (1.4, "quadIn", "CHOP_SET", {"Root": root("CHOP_SET", yaw=-726)}, "[중] 무게째 내려앉음"),
    (1.62, "sineInOut", "CHOP_PULL", {"Root": root("CHOP_PULL", yaw=-734)}, "[약] 골반을 빼 뽑음"),
    (2.0, "sineInOut", "CALM", {"Root": root("CALM", yaw=-738)}, "[약]"),
], ['{ t = 0.2, k = "Trail", on = true }', '{ t = 0.25, k = "Fx", n = "Whirl" }', '{ t = 0.55, k = "Fx", n = "Whirl" }', '{ t = 1.1, k = "Hit", i = 1, fx = "BurstBlast" }',
    '{ t = 1.11, k = "Stop", d = 0.12 }', '{ t = 1.12, k = "Shake", a = 0.8, d = 0.5 }', '{ t = 1.3, k = "Trail", on = false }']))
sk.append(motion("Guard", "가드(스킬): 날을 벽처럼 세우고 그 뒤에서 오래 버틴다", 1.1, [
    (0, None, "CALM", None, "[약]"),
    (0.06, "sineOut", "BLOCK_IN", None, "[약] 손잡이를 끌어 올림"),
    (0.14, "quadOut", "BLOCK", None, "[강] 벽처럼 세움"),
    (0.34, "sineOut", "BLOCK_PUSH", None, "[약] 가라앉아 버팀"),
    (0.76, "sineInOut", "BLOCK_SET", None, "[중] 어깨로 되밀며 버팀"),
    (0.94, "sineIn", "BLOCK_IN", None, "[약] 내림"),
    (1.1, "sineOut", "CALM", None, "[약]"),
], ['{ t = 0.14, k = "Fx", n = "HaftBlock" }']))
sk.append(motion("Meditate", "호흡(2026-10-03 사용자: '명상' → '호흡'): 날 끝을 앞 땅에 짚고 손잡이에 두 손을 포개 기댄 채, 크게 들이쉬고(가슴을 펴 고개를 듦) 길게 내쉰다(어깨가 처짐) — 두 번. 날 끝은 땅에 짚은 채", 2.6, [
    (0, None, "CALM", None, "[약]"),
    (0.2, "sineIn", "PLANT1", None, "[약] 날 끝은 땅에 둔 채 손잡이를 끌어 올림"),
    (0.34, "linear", "PLANT2", None, "[중] 왼손을 보탬"),
    (0.48, "sineOut", "BREATH", None, "[중] 짚고 기댐"),
    (1.0, "sineInOut", "BREATH_IN", None, "[강] 들숨"),
    (1.5, "sineInOut", "BREATH_OUT", None, "[중] 날숨"),
    (1.92, "sineInOut", "BREATH_IN", None, "[약] 다시 들숨"),
    (2.12, "sineIn", "PLANT2", None, "[약] 왼손을 놓으며"),
    (2.3, "linear", "PLANT1", None, "[약] 손잡이를 내림"),
    (2.6, "sineOut", "CALM", None, "[약]"),
], ['{ t = 0.5, k = "Fx", n = "Meditate" }']))
t += "\n\tSkills = {\n" + "\n".join(sk) + "\t},\n}\n"
open(OUT, "w", encoding="utf-8", newline="\n").write(t)
print("썼다", os.path.normpath(OUT))
