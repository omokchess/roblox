# -*- coding: utf-8 -*-
"""
duelist_v3.py — 결투사 전투 모션 3판(2026-12-13 사용자 지적). src/shared/Combat/Motions/Duelist.luau 를 통째로 쓴다.
Luau 숫자를 손으로 고치지 말고 여기를 고쳐 다시 뽑는다. 2판(duelist_v2.py)의 자세 도구를 그대로 빌려 쓴다.

사용자(2026-12-13): "결투사 대기모션은 수정하지 말라 했는데. 앞뒤관통 모션은 첫 사진 화살표를 반복해서 뒤로 관통까지 하면
돌아가게 하고, 찔러찔러또찔러는 두번째로 준 사진 쓰고. (파란색 선이 검이야) 이정도면 어떤 느낌인지 파악 했을테니까
마지막 모션도 맞게 수정 해주면 돼." 그림: 회사/모션_리워크/ref/duelist_FrontBackPierce_user.png · duelist_TripleThrust_user.png

1. 대기 계열(Stance·Idle·GuardIdle·Fidgets)과 그 자세 상수는 커밋 3f73730 의 글자 그대로(OLD_* 문자열을 그대로 내보냄).
   **사용자 지시 없이 고치지 말 것.**
2. 다른 모션의 첫 키·끝 키 = 옛 EG(가드 계열은 옛 GD)와 **똑같은 모습**.
   MotionMath.Compile 은 모션 안 키들의 채널을 똑같이 채운다(숨은 마디가 없는 키는 첫 키면 0, 아니면 앞 키 값).
   그래서 옛 꼴(숨은 채널 없음)을 첫·끝 키에 그대로 적으면 첫 키는 숨은 마디 0 으로 채워져 오른팔이 0.98 튀고(어깨점이 다름),
   끝 키는 앞 키의 윗팔을 물려받아 엉뚱한 자세가 된다. → 옛 자세의 부품 자리를 숨은 마디로 **똑같이 다시 적는다**(old_equiv,
   오차 0.001 아래). 대기(옛 꼴) ↔ 모션(숨은 마디) 섞기는 MotionMath.Blend 가 둘 다 Resolve 해 최종 자세로 섞으므로 튀지 않는다.
3. 앞뒤관통·찔러찔러또찔러·검 끝을 쏘아라는 그림대로 새로 짓는다(감기 → 몸이 쏟아지는 깊은 일직선 런지 → 회복).
   나머지 2판 모션(들림·내려놓임·피격·방어·회피·결투 신청·강제 결투 응수·깊은 호흡·호흡·가드)은 첫·끝 키만 2 로 바꾸고 그대로.

쓰는 법(프로젝트 루트):
  python tools/combat/design/duelist_v3.py            → Duelist.luau 쓰기 + 점검표
  python tools/combat/design/duelist_v3.py --check    → 쓰지 않고 점검만
"""
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import duelist_v2 as V2  # noqa: E402
from duelist_v2 import *  # noqa: F401,F403,E402  (pose·settle·clean·near3 … + posecalc)

OUT = V2.OUT

# ─── 3f73730 글자 그대로(대기 계열) ───────────────────────────────
OLD_EG_TEXT = """-- 기본 자세(사용자 지정 2026-09-30 `스탠딩/직업 베이스 모션.md`, 다시 2026-10-02 "너가 나를 이길 수 있을 것 같아?" 느낌):
--   몸을 62° 옆으로 틀어 오른 어깨를 적에게 두고, 오른팔을 어깨 높이로 쭉 뻗어 **적 가슴을 정확히 겨눈다**(팔 축이 적 쪽 —
--   tools/combat/design/duelist_gen.py 의 point_arm). 상체는 뒤로 12° 젖히고 고개는 적 쪽으로 돌려 턱을 든 채 내려다본다.
--   칼은 팔 선과 한 줄(숙임 -90)로 정면(2026-10-02 사용자: "완전히 정면으로" — 처음 지정의 "30° 비스듬히" 대신).
--   칼끝은 아래로 안 간다. 손보호 고리는 아래(6시).
--   손목은 날 축을 중심으로 오른쪽으로 30° 돌린다(W 비틀기 +30 — 뒤에서 보아 시계 방향, 2026-10-02 사용자: "완전 똑바로 말고 손목을 약간 돌린 것처럼").
--   왼손은 주머니에 꽂은 듯 — 앞·안쪽으로 살짝 기울인다(2026-10-02 사용자: 바깥 뒤로 기울인 것의 반대로).
--   큰 기술·피격 때만 빠져나온다. 앞발은 적 쪽, 뒷발은 옆으로.
local POCKET = { 14, -6, 10 }
local EG = { Root = { 0, -0.12, 0, 0, 62, 0 }, Torso = { 12, -6, 0 }, Head = { -4, -54, 4 }, RArm = { 82.7, -47.5, 0 }, LArm = POCKET, RLeg = { 16, -38, 10 }, LLeg = { -10, 0, -12 }, W = { 0, 0, 0, -90, 30, 0 } }
-- 숨(duelist_gen.py): 들이쉬며 조금 더 젖혀 뽐냈다가(IN) 멈추고(HOLD) 내쉬며 뒷발로 무게를 옮겼다가(MID) 앞발로 되돌아 턱을 내림(SET) →
-- 가라앉음(OUT). 팔 겨눔은 자세마다 다시 계산해 칼끝이 적에서 벗어나지 않는다
local EG_IN = { Root = { 0, -0.1, 0, 0, 62, 0 }, Torso = { 15, -6, 1 }, Head = { -6, -54, 5 }, RArm = { 79.9, -47.5, 0 }, LArm = { 16, -6, 11 }, RLeg = { 16, -38, 10 }, LLeg = { -10, 0, -12 }, W = { 0, 0, 0, -90, 0, 0 } }
local EG_OUT = { Root = { 0, -0.15, 0, 0, 62, 0 }, Torso = { 10, -6, -1 }, Head = { -3, -53, 3 }, RArm = { 85.1, -47.5, 0 }, LArm = { 12, -6, 9 }, RLeg = { 16, -38, 10 }, LLeg = { -10, 0, -12 }, W = { 0, 0, 0, -90, 0, 0 } }
local EG_HOLD = { Root = { 0, -0.11, 0, 0, 62, 0 }, Torso = { 14, -6.5, 0.5 }, Head = { -5, -54.5, 4.5 }, RArm = { 80.9, -47, 0 }, LArm = { 15, -6, 10.5 }, RLeg = { 16, -38, 10 }, LLeg = { -10, 0, -12 }, W = { 0, 0, 0, -90, 0, 0 } }
local EG_MID = { Root = { 0, -0.13, 0.04, 0, 62, 0 }, Torso = { 11.5, -7, -0.5 }, Head = { -4, -55, 3.5 }, RArm = { 83.4, -46.5, 0 }, LArm = { 13, -6, 9.5 }, RLeg = { 14, -38, 10 }, LLeg = { -8, 0, -12 }, W = { 0, 0, 0, -90, 0, 0 } }
local EG_SET = { Root = { 0, -0.14, -0.03, 0, 62, 0 }, Torso = { 10.5, -5, -1 }, Head = { -2, -52.5, 3 }, RArm = { 84.9, -48.5, 0 }, LArm = { 12.5, -6, 9 }, RLeg = { 18, -38, 10 }, LLeg = { -12, 0, -12 }, W = { 0, 0, 0, -90, 0, 0 } }
-- 버릇(깃 다듬기) 몸통(duelist_gen.py): 몸통이 왼손 쪽으로 따라 돌고 기울며, 오른팔은 그 몸통에서 다시 겨눈다
local FID_REACH = { Torso = { 12, -9, -2 }, RArm = { 83.9, -44.3, 0 } }
local FID_TUG1 = { Torso = { 13, -10.5, -3.5 }, RArm = { 84.2, -42.6, 0 } }
local FID_REL = { Torso = { 12, -8.5, -2 }, RArm = { 84, -44.8, 0 } }
local FID_TUG2 = { Torso = { 12.5, -9.5, -3 }, RArm = { 84.3, -43.7, 0 } }
local FID_SET = { Torso = { 12, -7.5, -1 }, RArm = { 83.3, -45.9, 0 } }"""
OLD_GD_TEXT = """local GD = { Root = { 0, -0.36, 0.3, 0, 54, 0 }, Torso = { 8, -4, 0 }, Head = { -2, -50, 2 }, RArm = { 67.5, -39.9, -0.1 }, LArm = { 14, -6, 10 }, RLeg = { 30, -30, 10 }, LLeg = { -24, 0, -12 }, W = { 0, 0, 0, 0.6, 0, 0.9 } }
local GD_OUT = { Root = { 0, -0.34, 0.3, 0, 54, 0 }, Torso = { 7, -4, -0.5 }, Head = { -1.5, -50, 2 }, RArm = { 68.4, -40, -0.3 }, LArm = { 13, -6, 9.5 }, RLeg = { 29, -30, 10 }, LLeg = { -23, 0, -12 }, W = { 0, 0, 0, 0.8, 0, 0.7 } }
local GD_IN = { Root = { 0, -0.39, 0.33, 0, 54, 0 }, Torso = { 10.5, -4.5, 0.5 }, Head = { -3.5, -51, 3 }, RArm = { 65.5, -39.8, 0 }, LArm = { 15.5, -6, 11 }, RLeg = { 32, -30, 10 }, LLeg = { -26, 0, -12 }, W = { 0, 0, 0, 0.3, 0, 2.1 } }
local GD_MID = { Root = { 0, -0.37, 0.31, 0, 55, 0 }, Torso = { 9, -3.5, 0 }, Head = { -2.5, -49.5, 2 }, RArm = { 67.1, -41.6, 0 }, LArm = { 14.5, -6, 10 }, RLeg = { 31, -30, 10 }, LLeg = { -25, 0, -12 }, W = { 0, 0, 0, 0.4, 0, 1.8 } }"""
OLD_BLOCKS = """	Stance = EG,

	-- 대기: 여유 — 느리게 숨 쉰다(2026-10-02 사용자: "끊기는 느낌이 아니라 부드럽게 숨을 쉬고 있는 느낌").
	-- Smooth = 키에서 멈추지 않는 곡선(MotionMath.smoothSample). 2026-12-11 리워크: 강약중강약 — 들숨[강]·멈춤[약]·뒷발로 무게[중]·
	-- 앞발로 되돌아 턱을 내림[강]·가라앉음[약]. 들숨(0.9초)이 날숨(2.2초)보다 짧다. 다리·골반도 같이 옮긴다(M6). 칼끝은 ±2° 떠돈다.
	Idle = {
		Duration = 3.6,
		Loop = true,
		Smooth = true,
		Keys = {
			K(0.0, nil, EG_OUT, { W = { 0, 0, 0, -89.5, 30, -1 } }), -- [약] 날숨 끝, 가라앉음
			K(0.9, nil, EG_IN, { W = { 0, 0, 0, -88, 30, 2 } }), -- [강] 들숨 끝: 가슴 펴고 턱을 듦
			K(1.4, nil, EG_HOLD, { W = { 0, 0, 0, -88.5, 30, 1.5 } }), -- [약] 숨 멈춤
			K(2.2, nil, EG_MID, { W = { 0, 0, 0, -90.5, 30, 0 } }), -- [중] 내쉬며 뒷발로 무게
			K(2.85, nil, EG_SET, { W = { 0, 0, 0, -91, 30, -0.5 } }), -- [강] 앞발로 되돌아 턱을 내려 적을 봄
		},
	},

	-- 방어 태세 대기(가드 대기): 낮게 웅크린 채 칼을 세우고 천천히 숨 쉰다. 태세가 방어일 때 Idle 대신 쓸 것(CombatDirector 연결은 프로그래밍)
	GuardIdle = {
		Duration = 3.2,
		Loop = true,
		Smooth = true,
		Keys = {
			K(0.0, nil, GD_OUT), -- [약] 날숨 끝
			K(1.2, nil, GD_IN), -- [강] 들숨에 한 번 더 웅크림(무릎·머리·주머니 손 같이)
			K(2.1, nil, GD_MID), -- [중] 내쉬며 풀림
		},
	},

	-- 버릇(가끔, 불규칙한 간격 — CombatDirector): 주머니 손을 빼 목 쪽 깃을 잡고 두 번 살짝 당겨 다듬은 뒤 다시 주머니로.
	-- 당길 때 턱을 들고 고개를 살짝 오른쪽으로 기울인다. 숨·다리는 대기 그대로(덮는 관절: 왼팔·머리·몸통·오른팔).
	-- 2026-12-11 리워크(M6·강약중강약): 몸통이 왼손 쪽으로 따라 돌고 기울며, 오른팔은 그 몸통에서 다시 겨눠 칼끝이 적에서 안 벗어난다.
	-- 첫 당김 [강] 크게, 둘째 [중] 작게.
	-- 손 자리 = 몸통 앞 깃(몸통 공간 (-0.35, 1.05, -1.45)) — R6 팔은 곧아 가슴에 붙일 수 없어 깃을 앞으로 당겨 쥔 모양(posecalc.reach)
	Fidgets = {
		{
			Duration = 2.1,
			BlendIn = 0.3,
			BlendOut = 0.45,
			Keys = {
				{ t = 0, LArm = POCKET, Head = { -4, -54, 4 }, Torso = EG.Torso, RArm = EG.RArm }, -- [약]
				{ t = 0.4, e = "cubicOut", LArm = { 113.2, -61.4, -16.8 }, Head = { -1, -52, 0 }, Torso = FID_REACH.Torso, RArm = FID_REACH.RArm }, -- [중] 손을 빼 깃을 쥠
				{ t = 0.55, e = "quadIn", LArm = { 104.4, -59.5, -16.1 }, Head = { 2, -50, -4 }, Torso = FID_TUG1.Torso, RArm = FID_TUG1.RArm }, -- [강] 첫 당김
				{ t = 0.8, e = "sineOut", LArm = { 117.3, -59.4, -15.2 }, Head = { 0, -51, -2 }, Torso = FID_REL.Torso, RArm = FID_REL.RArm }, -- [약] 놓음
				{ t = 0.95, e = "quadIn", LArm = { 107.4, -59.5, -16.1 }, Head = { 3, -50, -6 }, Torso = FID_TUG2.Torso, RArm = FID_TUG2.RArm }, -- [중] 둘째 당김(작게)
				{ t = 1.3, e = "sineOut", LArm = { 113.2, -61.4, -16.8 }, Head = { 1, -51, -4 }, Torso = FID_SET.Torso, RArm = FID_SET.RArm }, -- [약] 매무새 확인
				{ t = 2.1, e = "cubicInOut", LArm = POCKET, Head = { -4, -54, 4 }, Torso = EG.Torso, RArm = EG.RArm }, -- [약] 주머니로
			},
		},
	},"""


def parse_old():
    """OLD_*_TEXT 의 `local 이름 = { ... }` 줄 → 자세 표(POCKET 같은 이름 참조는 풀어서)"""
    env = {}
    for line in (OLD_EG_TEXT + "\n" + OLD_GD_TEXT).splitlines():
        m = re.match(r"local (\w+) = \{ (.*) \}$", line)
        if not m:
            continue
        name, body = m.groups()
        if "=" not in body:
            env[name] = tuple(float(x) for x in body.split(","))
            continue
        env[name] = {k: (tuple(float(x) for x in v.strip("{} ").split(",")) if v.startswith("{") else env[v])
                     for k, v in re.findall(r"(\w+) = (\{[^{}]*\}|\w+)", body)}
    return env


OLDP = parse_old()
EG_OLD, GD_OLD = OLDP["EG"], OLDP["GD"]
BASES = {"EG": EG_OLD, "GD": GD_OLD}
LIMBS = (("RLeg", "RThigh"), ("LLeg", "LThigh"), ("LArm", "LUp"), ("RArm", "RUp"))  # 오른팔(칼)을 맨 끝에 — 칼 길 점검에 다른 마디가 다 있게


# ─── 옛 자세 → 숨은 마디로 똑같이 ───────────────────────────────
def spin_m(axis, deg):
    return cols(*[rot_axis(v, axis, deg) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1))])


def down_to(d):
    """(0,-1,0) 을 단위 벡터 d 로 보내는 가장 작은 회전"""
    a = (0.0, -1.0, 0.0)
    ax = cross(a, d)
    s = math.sqrt(dot(ax, ax))
    if s < 1e-9:
        return I3 if dot(a, d) > 0 else rx(180)
    return spin_m(ax, math.atan2(s, dot(a, d)) / D)


def geo(Ra, Rb):
    Q = mm(tr(Ra), Rb)
    return math.acos(max(-1.0, min(1.0, (Q[0][0] + Q[1][1] + Q[2][2] - 1) / 2)))


def old_equiv(O, nb=None, yaw_add=0.0):
    """옛 꼴 자세 O(숨은 마디 없음)와 부품 자리·방향이 똑같은 숨은 마디 자세. 팔다리 파트 = 바탕점 · 윗마디(방향 d·길이 L) ·
    팔뚝 회전 이라 d·L 은 정해지고, 윗마디가 제 축으로 도는 각만 남는다 → 이웃 키 nb(clean 된 자세)와 가장 가깝고,
    오른팔은 nb 와 섞이는 동안 칼이 땅·몸을 안 뚫는 것(path_cost)을 먼저.
    다리는 몸 올림(큰 허벅지 길이)만큼 Root y 를 내려 같게. yaw_add = Root 돌기에 360 을 더해 적기(모습 같음)."""
    wO = solve(O)
    P = {k: tuple(v) for k, v in O.items()}
    r = O["Root"]
    rc = cfp(r[0], r[1], r[2]) * orient(r[3], r[4], r[5])
    Ls = {}
    for limb, up in LIMBS:
        if limb in ("RArm", "LArm"):
            if "_T" not in Ls:
                Ls["_T"] = solve(P)["Torso"]
            base = Ls["_T"] * cfp(*SHOULDER[limb])
        else:
            base = rc * cfp(*HIP[limb])
        A = base.inv() * wO[limb] * cfp(0, 1, 0)
        L = math.sqrt(dot(A.p, A.p))
        d = scale(A.p, 1 / L) if L > 1e-9 else (0.0, -1.0, 0.0)
        R0 = down_to(d)
        best = None
        for k in range(0, 360, 3) if nb is not None else (0,):
            Ru = mm(spin_m(d, k), R0)
            Rv = mm(tr(Ru), A.R)
            c = 0.0
            if nb is not None:
                c = geo(Ru, orient(*nb[up][:3]).R) + geo(Rv, orient(*nb[limb][:3]).R)
                if limb == "RArm":
                    Q = dict(P)
                    Q[up] = near3(tuple(to_orient(Ru)), nb[up][:3]) + (L,)
                    Q[limb] = near3(tuple(to_orient(Rv)), nb[limb][:3])
                    c += 10 * path_cost(nb, Q)
            if best is None or c < best[0]:
                best = (c, Ru, Rv)
        P[up] = tuple(to_orient(best[1])) + (L,)
        P[limb] = tuple(to_orient(best[2]))
        Ls[limb] = L
        if limb == "LLeg":  # 다리 둘을 다 정한 뒤 몸 올림만큼 Root 를 내린다(몸통 자리 = 옛것)
            P["Root"] = (r[0], r[1] - max(Ls["RLeg"], Ls["LLeg"]), r[2], r[3], r[4] + yaw_add, r[5])
    P["_old"] = True
    P["_info"] = {"float": {}, "planted": ()}
    return P


def part_err(A, B):
    """두 자세의 부품(몸·머리·팔다리·칼끝) 자리 차 최댓값(스터드)"""
    wa, wb = solve(A), solve(B)
    e = max(dist(wa[n].p, wb[n].p) for n in ("Torso", "Head", "RArm", "LArm", "RLeg", "LLeg"))
    for n in ("RArm", "LArm", "RLeg", "LLeg"):
        e = max(e, dist(wa[n].pt((0, -1, 0)), wb[n].pt((0, -1, 0))))
    return max(e, dist(tip(A), tip(B)))


# ─── 3판 자세 도구 ───────────────────────────────
F, B = (0.0, -1.0), (0.0, 1.0)  # 적 쪽(앞 관통) · 등 뒤의 적 쪽(뒤로 관통)


def yaw0(face):
    return 0.0 if face[1] < 0 else 180.0


def v3(face, fwd_=0.0, up=0.0, side=0.0):
    """적 쪽 fwd_ · 위 up · 카메라 쪽(세계 +X) side 를 더한 세계 벡터"""
    f3 = hdir(*face)
    s3 = (1.0, 0.0, 0.0)
    return add(add(scale(f3, fwd_), scale(UP, up)), scale(s3, side))


def torso_e(face, lean, yw, twist=0.0, tilt=0.0):
    """몸통(Root 기준): 몸통 위축을 적 쪽으로 lean° 숙이고(- 면 뒤로 젖힘) 제 위축 둘레로 twist° 돌림(+ 왼쪽), tilt = 카메라 쪽 기울기"""
    f3 = hdir(*face)
    Rl = spin_m(cross(f3, UP), -lean)
    Rt = spin_m((0.0, 0.0, -1.0), tilt)  # 위축을 세계 +X(카메라) 쪽으로
    return tuple(to_orient(mm(tr(ry(yw)), mm(Rt, mm(Rl, ry(yw + twist))))))


def head_e(face, tor, yw, turn=0.0, pitch=6.0, tilt=0.0):
    """머리(몸통 기준): 세계에서 적 쪽을 보되 turn° 만큼 몸이 돈 쪽(+ = 왼쪽 = 가슴 쪽)으로 덜 돌려 목 비틀림을 줄이고, pitch° 턱을 듦"""
    Tw = mm(ry(yw), orient(*tor).R)
    Hw = mm(mm(ry(yaw0(face) + turn), rx(pitch)), rz(tilt))
    return tuple(to_orient(mm(tr(Tw), Hw)))


T_OLD = solve(EG_OLD)["Torso"]
POCKET_T = T_OLD.inv().pt(hand(EG_OLD, "L"))  # 옛 대기의 주머니 손(몸통 공간)


def base_sp(face, yaw, lean, fwd_=0.0, side=0.0, twist=0.0, tilt=0.0, turn=10.0, pitch=6.0, htilt=0.0, **kw):
    yw = yaw + yaw0(face)
    tor = torso_e(face, lean, yw, twist, tilt)
    p = v3(face, fwd_, 0.0, side)
    sp = dict(root=(p[0], p[2], 0.0, yw, 0.0), torso=tor, head=head_e(face, tor, yw, turn, pitch, htilt), sup="R")
    sp["ra"] = ("aim_t", (1.5, 0.0, -6.0), 10, RPOLE)
    sp["la"] = ("hand_t", POCKET_T, LPOLE, 30)
    sp["w"] = ("dir", v3(face, 1.0), 20.0)
    sp.update(kw)
    return sp


def arms(sp, rdir=None, rbend=4.0, roll=20.0, wdir=None, ldir=None, lbend=10.0, rpole=None, lpole=None):
    """팔을 세계 방향으로 뻗음(어깨에서 그쪽 먼 점을 겨눔 — 어깨 자리는 다리로 정한 몸에서 구해야 하므로 한 번 풀어 본다).
    wdir 없으면 칼은 팔 방향 그대로(팔-칼 일직선)"""
    P0 = pose(sp)
    if rdir is not None:
        d = norm(rdir)
        sp["ra"] = ("aim", add(shoulder(P0, "R"), scale(d, 12)), rbend, rpole or RPOLE)
    if rdir is not None or wdir is not None:
        sp["w"] = ("dir", norm(wdir or rdir), roll)
    if ldir is not None:
        sp["la"] = ("aim", add(shoulder(P0, "L"), scale(norm(ldir), 12)), lbend, lpole or LPOLE)
    return sp


def deep(face, L, lean, yaw=80.0, fwd_=0.7, a=90.0, b=-6.0, back_bend=3.0, rise=6.0, roll=20.0, al=None,
         fling=(-1.0, 0.25), turn=15.0, sink=None, **kw):
    """깊은 런지(그림 오른쪽 위): 앞 허벅지 수평(a)·앞 종아리 수직(b)·뒷다리 곧게 뒤로·몸통을 적 쪽으로 lean° 숙임·
    팔-칼 일직선(적 쪽으로 rise° 위), 왼팔은 뒤로 던짐(fling = 적 쪽·위 성분). sink = (앞발 자리, 무릎 굽힘) — 무게 후속 키."""
    sp = base_sp(face, yaw, lean, fwd_, turn=turn, leg=L, ar=L, al=(0.35 * L if al is None else al), **kw)
    sp["R"] = ("foot", sink[0], sink[1], face) if sink else ("free", face, a, b)
    sp["L"] = ("reach", (-face[0], -face[1]), back_bend, fwd(sp["root"][3]))
    r = math.radians(rise)
    return arms(sp, rdir=v3(face, math.cos(r), math.sin(r)), roll=roll, ldir=v3(face, fling[0], fling[1], 0.15))


def follow(face, strike, L, lean, fwd_, **kw):
    """센 박 뒤 무게 후속(M6-1): 앞발은 센 박 자리 그대로, 골반이 더 나가며 앞무릎이 발끝 위로 밀림"""
    return deep(face, L, lean, fwd_=fwd_, sink=(feet_of(strike)["R"], keep_bend(L, 1.85)), **kw)


def windup(face, L, lean=-6.0, yaw=75.0, back=0.45, a=55.0, b=-38.0, front_bend=4.0, hand_t=(-0.6, -0.8, 1.0),
           rise=0.0, roll=20.0, back_side="L", out=0.4, **kw):
    """감기(그림 왼쪽 위): 뒷무릎을 굽혀 무게를 뒤에(뒷다리 받침 — 허벅지 앞·아래 a°, 종아리 뒤로 b°), 앞다리는 길게 뻗어
    뒤꿈치로 짚기만(무게 없음 — 그래서 '딛은 발' 점검에서 뺌), 오른손은 뒤 허리로 당기고(팔뚝이 등을 가로질러 뒤로) 칼은 허리 높이로 적을 겨눔(몸을 안 뚫게 out 만큼 바깥으로 벌림).
    붙음 쪽(L 작게)."""
    front = "R" if back_side == "L" else "L"
    sp = base_sp(face, yaw, lean, -back, leg=L, ar=L * 0.6, al=0.0, planted=(back_side,), **kw)
    sp["sup"] = back_side
    sp[back_side] = ("free", face, a, b)
    sp[front] = ("reach", face, front_bend, face)
    sp["ra"] = ("hand_t", hand_t, RPOLE, 25)
    r = math.radians(rise)
    f = fwd(sp["root"][3])
    sp["w"] = ("dir", norm(add(v3(face, math.cos(r), math.sin(r)), (-f[0] * out, 0.0, -f[1] * out))), roll)
    return sp


def recover(face, yaw, lean=2.0, fwd_=0.0, wdir=(0.55, -0.8, 0.15), roll=20.0, spread=6.0, tipmin=0.8, **kw):
    """회복(그림 아래): 곧게 서서 두 발을 모으고(두 종아리가 안으로 spread°) 두 팔은 몸에서 조금 벌림, 칼끝은 앞 아래"""
    sp = base_sp(face, yaw, lean, fwd_, leg=0.0, ar=0.0, al=0.0, tipmin=tipmin, **kw)
    yw = sp["root"][3]
    xa = (math.cos(math.radians(yw)), -math.sin(math.radians(yw)))  # Root 오른쪽(세계 x, z)
    sp["R"] = ("free", (-xa[0], -xa[1]), spread, spread)
    sp["L"] = ("reach", xa, 2.0, fwd(yw))
    sp["ra"] = ("aim_t", (2.4, -3.0, -0.7), 8, RPOLE)
    sp["la"] = ("aim_t", (-2.4, -3.0, 0.3), 8, LPOLE)
    sp["w"] = ("dir", v3(face, *wdir), roll)
    return sp


def cock(sp, face, fd, bend=120.0, L=0.4, wdown=0.0, roll=20.0, pole=(0.3, 0.8, -1.0)):
    """칼을 뒤로 젖힌 팔(그림 ①②⑦): 숨은 윗팔은 앞·위(pole 쪽, 몸통 공간)로, 팔뚝은 fd(세계 — 뒤쪽)로, 칼은 팔뚝을 이어 뒤로(wdown 만큼 더 아래)"""
    fd = norm(fd)
    sp["ra"] = ("dir", fd, bend, pole)
    sp["ar"] = L
    sp["w"] = ("dir", norm(add(fd, (0.0, -wdown, 0.0))), roll)
    return sp


def crouch(face, L, yaw=25.0, lean=28.0, back=0.2, a=22.0, b=-58.0, front_bend=70.0, **kw):
    """① 웅크림: 뒷무릎을 깊게 굽혀 엉덩이를 낮추고(뒤 종아리가 눕다시피) 앞무릎도 굽힘, 몸통은 앞으로 숙임.
    몸은 열어 두어(yaw 작게) 뒤로 뻗은 칼이 몸 옆을 지나게. 왼손은 앞 아래로(균형)"""
    sp = base_sp(face, yaw, lean, -back, leg=L, al=0.0, planted=("L",), **kw)
    sp["sup"] = "L"
    sp["L"] = ("free", face, a, b)
    sp["R"] = ("reach", face, front_bend, face)
    P0 = pose(dict(sp, ra=("aim_t", (1.5, 0.0, -6.0), 10, RPOLE), w=("dir", v3(face, 1.0), 20.0)))
    sp["la"] = ("aim", add(shoulder(P0, "L"), scale(norm(v3(face, 0.75, -0.65)), 12)), 12, LPOLE)
    return sp


def engarde(face, L, yaw=72.0, lean=8.0, fwd_=0.2, a=0.0, front_bend=22.0, hand_t=(1.4, -1.3, -1.2), lup=0.0, **kw):
    """③ 일어서며 칼을 앞으로: 뒷다리 곧게 서고 앞발을 앞으로 내딛음, 칼은 허리 높이에서 적을 겨눔(팔뚝은 앞 아래로), 왼팔은 앞으로 들어 균형"""
    sp = base_sp(face, yaw, lean, fwd_, leg=L, ar=L * 0.5, al=0.0, planted=("L",), **kw)
    sp["sup"] = "L"
    sp["L"] = ("free", face, a, 0.0)
    sp["R"] = ("reach", face, front_bend, face)
    sp["ra"] = ("hand_t", hand_t, RPOLE, 20)
    sp["w"] = ("dir", v3(face, 1.0, 0.03), 20.0)
    P0 = pose(sp)
    sp["la"] = ("aim", add(shoulder(P0, "L"), scale(norm(v3(face, 0.85, lup, 0.5)), 12)), 8, LPOLE)
    return sp


def retract(face, strike, L=0.1, lean=22.0, pull=0.55, yaw=76.0, bend=14.0, hand_t=(1.3, -0.4, -1.6), **kw):
    """빠른 찌르기 사이 거둠: 두 발은 그 자리(센 박의 발), 골반만 pull 만큼 뒤로 빠지고 몸통이 일어서며 팔을 접어 손을 가슴 앞으로(칼끝은 적).
    무게는 뒷발로 — 앞다리는 펴진 채 뒤꿈치로 짚기만(감기와 같아 '딛은 발' 점검에서 뺌)"""
    ft = feet_of(strike)
    r = strike["Root"]
    f3 = hdir(*face)
    fw = r[0] * f3[0] + r[2] * f3[2] - pull
    sp = base_sp(face, yaw, lean, fw, leg=L, ar=L, al=0.0, planted=("L",), **kw)
    sp["sup"] = "L"
    sp["L"] = ("foot", ft["L"], bend, fwd(sp["root"][3]))
    sp["R"] = ("foot", ft["R"], 30.0, face)
    sp["ra"] = ("hand_t", hand_t, RPOLE, 20)
    sp["w"] = ("dir", v3(face, 1.0, 0.05), 20.0)
    P0 = pose(sp)
    sp["la"] = ("aim", add(shoulder(P0, "L"), scale(norm(v3(face, -1.0, -0.4, 0.2)), 12)), 10, LPOLE)
    return sp


def rise_cock(face, L, yaw=40.0, lean=-4.0, fwd_=-0.2, fd=(-0.9, -0.45, 0.35), bend=125.0, Lc=0.35, spread=8.0, sink=0.0, wdown=0.0, **kw):
    """⑦ 일어서며 칼을 뒤로 젖힘: 두 발로 거의 곧게 서고(무릎 조금), 팔꿈치는 앞·위, 팔뚝·칼은 뒤 아래로, 왼팔은 내림"""
    sp = base_sp(face, yaw, lean, fwd_, leg=L, al=0.0, **kw)
    yw = sp["root"][3]
    xa = (math.cos(math.radians(yw)), -math.sin(math.radians(yw)))
    sp["sup"] = "L"
    sp["L"] = ("free", (xa[0], xa[1]), spread, spread + sink)
    sp["R"] = ("reach", face, 8.0 + sink, face)
    cock(sp, face, v3(face, *fd), bend, Lc, wdown)
    sp["la"] = ("aim_t", (-1.9, -3.0, -0.4), 8, LPOLE)
    return sp


def gatotsu(face, L, ar=0.3, yaw=-45.0, lean=-8.0, back=0.6, a=58.0, b=-42.0, hand_off=(-1.7, 0.45, 0.7), lup=0.05,
            roll=90.0, **kw):
    """필살 겨눔(가토츠 — 2판의 정체성은 그대로, 다리만 그림의 감기처럼): 몸을 오른쪽으로 돌려 왼쪽을 적에게, 뒷다리(오른쪽)
    무릎을 깊게 굽혀 무게를 다 싣고 앞다리(왼쪽)는 길게 뻗어 짚기만. 오른손은 머리 옆 뒤로 당기고(팔꿈치 뒤·위)
    칼은 눕혀(roll 90) 수평으로 적을 겨눔, 왼손은 칼끝 쪽으로 뻗어 조준."""
    sp = base_sp(face, yaw, lean, -back, leg=L, ar=ar, al=0.0, turn=-15.0, planted=("R",), **kw)
    sp["sup"] = "R"
    sp["R"] = ("free", face, a, b)
    sp["L"] = ("reach", face, 4.0, face)
    P0 = pose(dict(sp, ra=("aim_t", (1.5, 0.0, -6.0), 10, RPOLE), w=("dir", v3(face, 1.0), 20.0)))
    S = shoulder(P0, "R")
    sp["ra"] = ("hand", add(S, v3(face, *hand_off)), DRAW_POLE, 30)
    sp["w"] = ("dir", v3(face, 1.0, 0.0), roll)
    sp["la"] = ("aim", add(shoulder(P0, "L"), scale(norm(v3(face, 1.0, lup, 0.0)), 12)), 6, LPOLE)
    return sp


OLD_KEY = "옛 대기 자세(EG)와 똑같은 모습 — 숨은 마디로 다시 적음"
OLD_KEY_GD = "옛 가드 대기 자세(GD)와 똑같은 모습 — 숨은 마디로 다시 적음"


def ends(keys, base="EG", last_yaw=0.0, last_w=None):
    """첫·끝 키를 옛 EG/GD 와 똑같은 모습으로(이웃 키에 가까운 표기). last_w = 끝 키 칼 표기(한 바퀴 돌린 값 등)"""
    O = BASES[base]
    note = OLD_KEY if base == "EG" else OLD_KEY_GD
    t0, e0, _P0, b0, _ = keys[0]
    keys[0] = (t0, e0, old_equiv(O, clean(keys[1][2])), "%s · %s" % (b0, note), base)
    t1, e1, _P1, b1, _ = keys[-1]
    P = old_equiv(O, clean(keys[-2][2]), last_yaw)
    if last_w is not None:
        P["W"] = last_w
    keys[-1] = (t1, e1, P, "%s · %s" % (b1, note), base)


# ─── 세 스킬 ───────────────────────────────
def front_back_pierce():
    """앞뒤관통 — 첫 그림: 감기 → 깊은 런지 찌르기 → 회복을 되풀이(첫 바퀴 = 앞으로 관통, 둘째 바퀴 = 뒤로 관통) → 집으로"""
    w1 = windup(F, 0.2, a=50, b=-34, hand_t=(0.4, -0.7, 0.8), out=0.3)
    w1b = windup(F, 0.25, lean=-10, back=0.55, a=60, b=-42, twist=-8)
    l1 = pose(deep(F, 0.45, 44))
    s1 = follow(F, l1, 0.2, 40, 1.0)
    r1 = recover(B, -20.0, lean=4, wdir=(-0.2, -0.85, 0.5))  # 반 바퀴 도는 중(Root 돌기 160 — 가슴이 등 뒤의 적 쪽)
    w2 = windup(B, 0.25, a=55, b=-38, hand_t=(0.4, -0.7, 0.8), out=0.3)
    w2b = windup(B, 0.3, lean=-12, back=0.6, a=62, b=-44, twist=-10)
    l2 = pose(deep(B, 0.55, 50))
    s2 = follow(B, l2, 0.25, 46, 1.05)
    r2 = recover(B, 80.0, lean=3)
    r3 = recover(F, 340.0, lean=2, wdir=(0.8, -0.45, 0.2))  # 집으로 돌아오며 앞으로 돌아섬
    keys = [
        K_(0.0, None, old_equiv(EG_OLD), "[약]"),
        K_(0.18, "cubicOut", w1, "[중] 감기 — 뒷무릎을 굽혀 무게를 뒤로, 앞다리를 길게 뻗고 손을 뒤 허리로 당김(그림 왼쪽 위)"),
        K_(0.3, "sineInOut", w1b, "[약] 한 번 더 당겨 웅크림(M5)"),
        K_(0.4, "expoOut", l1, "[강] 첫 찌르기 — 몸이 적 쪽으로 쏟아지는 깊은 런지, 팔-칼 일직선(그림 오른쪽 위)"),
        K_(0.56, "sineOut", s1, "[중] 미끄러지며 무게가 앞무릎으로(M6-1)"),
        K_(0.8, "cubicInOut", r1, "[약] 회복 — 곧게 서며 반 바퀴 돎(등 뒤의 적 쪽으로), 피를 털 듯 칼을 내림(그림 아래)"),
        K_(0.98, "cubicOut", w2, "[중] 둘째 감기(등 뒤의 적을 보고)"),
        K_(1.1, "sineInOut", w2b, "[약] 더 낮게 당김"),
        K_(1.22, "expoOut", l2, "[강] 둘째 찌르기(첫째보다 한 단 깊게) — 뒤로 꿰뚫고 지나감"),
        K_(1.4, "sineOut", s2, "[중] 미끄러짐"),
        K_(1.66, "cubicInOut", r2, "[약] 회복 — 곧게 섬"),
        K_(2.0, "sineInOut", r3, "[약] 집으로 돌아오며 앞으로 돌아섬(같은 쪽으로 계속 돌아 한 바퀴)"),
        K_(2.3, "cubicInOut", old_equiv(EG_OLD, None, 360.0), "[약]"),
    ]
    V2.settle(keys)
    ends(keys, last_yaw=360.0)
    return ("Skills.FrontBackPierce", [
        "앞뒤관통(2026-12-13 사용자 그림 duelist_FrontBackPierce_user.png): 감기 → 깊은 런지 찌르기 → 회복을 화살표대로 되풀이한다.",
        "첫 바퀴는 적을 앞으로 꿰뚫고 지나가고, 회복하며 반 바퀴 돌아 둘째 바퀴에서 등 뒤로 다시 꿰뚫은 뒤 집으로 돌아온다.",
        "감기 = 뒷무릎을 굽혀 무게를 뒤에, 앞다리를 길게, 손을 허리 앞으로 당김 · 런지 = 앞 허벅지 수평·앞 종아리 수직·뒷다리 곧게·",
        "몸통을 적 쪽으로 크게 숙이고 팔-칼 일직선 · 회복 = 곧게 서서 두 발을 모음. 몸은 한 방향(왼쪽)으로만 돌아 끝에 한 바퀴를 채운다.",
        "M4: 직업에서 가장 싼 공격(10 기력·6×2) — 런지 숙임 44°·50°, 떨어짐 0.45 → 0.55(이 스킬 최대), 화면 흔들림 없음(Q5).",
    ], [], keys, [
        '{ t = 0.32, k = "Trail", on = true }',
        "-- 대상을 7스터드 뚫고 지나간다(2026-10-02 사용자: 관통 후 거리를 더 멀게)",
        '{ t = 0.34, k = "Dash", to = "Target", gap = -7, d = 0.12 }',
        '{ t = 0.4, k = "Hit", i = 1, fx = "Pierce" }',
        '{ t = 0.41, k = "Stop", d = 0.05 }',
        '{ t = 0.62, k = "Trail", on = false }',
        '{ t = 0.8, k = "Fx", n = "Chiburi" }',
        '{ t = 1.1, k = "Fx", n = "Glint" }',
        '{ t = 1.12, k = "Trail", on = true }',
        "-- 등 뒤에서 다시 대상을 꿰뚫고 앞(아군 쪽)으로 지나간다(2026-10-02 사용자: 두 번째도 관통하며 대시)",
        '{ t = 1.16, k = "Dash", to = "Target", gap = -5, d = 0.12 }',
        '{ t = 1.22, k = "Hit", i = 2, fx = "PierceBackBig" }',
        '{ t = 1.23, k = "Stop", d = 0.06 }',
        '{ t = 1.48, k = "Trail", on = false }',
        '{ t = 1.8, k = "Dash", to = "Home", d = 0.3 }',
    ], 2.3)


def triple_thrust():
    """찔러찔러또찔러 — 둘째 그림(①~⑨): 웅크려 칼을 뒤로 → 낮게 쏘아 나감(칼은 뒤에) → 일어서며 칼을 앞으로 →
    빠른 런지 셋 → 일어서며 칼을 뒤로 젖힘 → 빠른 런지 둘. 찌르기는 다섯, 맞힘(Hit)은 셋(④·⑥·⑨)."""
    c1 = cock(crouch(F, 0.2, lean=40, a=30, b=-62, front_bend=80), F, v3(F, -1, 0.05, 0.2), 15, 0.2)
    c2 = cock(crouch(F, 0.25, lean=45, a=34, b=-66, front_bend=85, back=0.3), F, v3(F, -1, 0.15, 0.2), 15, 0.25)
    la = cock(deep(F, 0.45, 70, yaw=30, fwd_=0.5), F, v3(F, -1, 0.1, 0.2), 40, 0.45)
    fl = cock(deep(F, 0.3, 30, yaw=50, fwd_=0.6), F, v3(F, -0.25, 1.0, 0.15), 20, 0.3)
    eg = engarde(F, 0.15)
    eg2 = engarde(F, 0.1, lean=12, fwd_=0.35, front_bend=30, hand_t=(1.3, -1.1, -1.0))
    t4 = pose(deep(F, 0.45, 42))
    r4 = retract(F, t4)
    t5 = pose(deep(F, 0.45, 46, fwd_=0.75))
    r5 = retract(F, t5, lean=24, pull=0.6)
    t6 = pose(deep(F, 0.6, 52, fwd_=0.8))
    f6 = follow(F, t6, 0.3, 46, 1.1)
    k7 = rise_cock(F, 0.1, Lc=0.5, fd=(-0.6, -0.75, 0.45), bend=160, yaw=75, wdown=0.3)
    k7b = rise_cock(F, 0.15, Lc=0.55, fd=(-0.65, -0.7, 0.45), bend=165, yaw=72, wdown=0.25, lean=8, sink=16)
    t8 = pose(deep(F, 0.5, 48))
    r8 = retract(F, t8, lean=26, pull=0.7)
    t9 = pose(deep(F, 0.75, 58, fwd_=0.9))
    f9 = follow(F, t9, 0.35, 52, 1.25)
    rc = recover(F, 62, lean=3, wdir=(0.75, -0.6, 0.2))
    keys = [
        K_(0.0, None, old_equiv(EG_OLD), "[약]"),
        K_(0.24, "cubicOut", c1, "[중] ① 웅크려 칼을 뒤로 뻗음(칼끝이 등 뒤로)"),
        K_(0.38, "sineInOut", c2, "[약] 더 낮게 — 튀어 나가기 직전(M5)"),
        K_(0.52, "expoOut", la, "[강] ② 땅에 붙듯 낮게 쏘아 나감, 칼은 아직 뒤에 끌림"),
        K_(0.62, "sineIn", fl, "[약] 일어서며 칼을 머리 위로 크게 돌려 올림(칼끝이 땅을 안 쓸게 위로 넘김)"),
        K_(0.72, "cubicOut", eg, "[중] ③ 칼을 앞으로 내려 겨눔"),
        K_(0.82, "sineInOut", eg2, "[약] 앞발을 내딛으며 겨눔을 낮춤"),
        K_(0.92, "expoOut", t4, "[중] ④ 찌름(맞힘 1)"),
        K_(1.0, "sineOut", r4, "[약] 거둠"),
        K_(1.1, "expoOut", t5, "[중] ⑤ 찌름"),
        K_(1.18, "sineOut", r5, "[약] 거둠"),
        K_(1.3, "expoOut", t6, "[강] ⑥ 찌름(맞힘 2 — 첫 묶음의 끝)"),
        K_(1.46, "sineOut", f6, "[중] 무게 후속"),
        K_(1.72, "cubicInOut", k7, "[약] ⑦ 일어서며 칼을 뒤로 젖힘(팔꿈치는 앞·위)"),
        K_(1.92, "sineInOut", k7b, "[중] 무릎을 굽혀 모음(M5)"),
        K_(2.06, "expoOut", t8, "[중] ⑧ 찌름"),
        K_(2.16, "sineOut", r8, "[약] 거둠"),
        K_(2.32, "expoOut", t9, "[강] ⑨ 마지막 찌름(맞힘 3 — 가장 깊게)"),
        K_(2.54, "sineOut", f9, "[중] 무게 후속"),
        K_(2.84, "cubicInOut", rc, "[약] 일어서며 칼을 거둠"),
        K_(3.4, "cubicInOut", old_equiv(EG_OLD), "[약]"),
    ]
    V2.settle(keys)
    ends(keys)
    return ("Skills.TripleThrust", [
        "찔러찔러또찔러(2026-12-13 사용자 그림 duelist_TripleThrust_user.png, 파란 선 = 칼): ① 웅크려 칼을 뒤로 → ② 땅에 붙듯 낮게",
        "쏘아 나감(칼은 뒤에 끌림) → ③ 일어서며 칼을 앞으로 → ④⑤⑥ 빠른 런지 셋 → ⑦ 일어서며 칼을 뒤로 젖힘 → ⑧⑨ 빠른 런지 둘.",
        "찌르기는 다섯이지만 맞힘은 셋: ④(첫 닿음에 바로 숫자) · ⑥(첫 묶음의 끝 박) · ⑨(마지막, 가장 깊게 — PierceBig). ⑤⑧ 은 박자를 채우는 찌름.",
        "빠른 찌르기 한 번 0.1~0.16초, 사이 거둠은 발은 그대로 골반만 빠짐. 떨어짐 ④⑤ 0.45 · ⑥ 0.6 · ⑧ 0.5 · ⑨ 0.75(이 스킬 최대), 화면 흔들림 없음(Q5).",
    ], [], keys, [
        "-- ② 낮게 쏘아 나가며 다가간다",
        '{ t = 0.4, k = "Dash", to = "Target", gap = 3.2, d = 0.16 }',
        '{ t = 0.8, k = "Trail", on = true }',
        '{ t = 0.92, k = "Hit", i = 1, fx = "Pierce" }',
        '{ t = 0.93, k = "Stop", d = 0.04 }',
        '{ t = 1.3, k = "Hit", i = 2, fx = "Pierce" }',
        '{ t = 1.31, k = "Stop", d = 0.04 }',
        '{ t = 1.5, k = "Trail", on = false }',
        "-- ⑦ 일어서며 뒤로 살짝 빠진다",
        '{ t = 1.5, k = "Dash", to = "Target", gap = 5.2, d = 0.3, e = "sineOut" }',
        '{ t = 1.86, k = "Fx", n = "Glint" }',
        '{ t = 1.96, k = "Trail", on = true }',
        "-- ⑧⑨ 대시하며 몰아친다",
        '{ t = 1.98, k = "Dash", to = "Target", gap = 3.4, d = 0.12 }',
        '{ t = 2.32, k = "Hit", i = 3, fx = "PierceBig" }',
        '{ t = 2.33, k = "Stop", d = 0.08 }',
        '{ t = 2.62, k = "Trail", on = false }',
        '{ t = 2.88, k = "Dash", to = "Home", d = 0.26 }',
    ], 3.4)


def point_blank():
    """검 끝을 쏘아라 — 두 그림의 결(감기 → 몸이 쏟아지는 일직선 런지 → 곧게 선 회복)을 직업 필살답게 가장 크게.
    감기 = 2판의 가토츠 겨눔(정체성)을 그대로 두고 다리만 그림처럼(뒷무릎에 무게 다 싣고 앞다리 길게)."""
    d1 = gatotsu(F, 0.2)
    d2 = gatotsu(F, 0.1, ar=0.0, back=0.7, a=64, b=-46, lean=-12)
    d3 = gatotsu(F, 0.1, ar=0.0, back=0.75, a=66, b=-48, lean=-14, yaw=-50, hand_off=(-1.75, 0.4, 0.7))
    sh = pose(deep(F, 1.0, 62, yaw=70, fwd_=1.0, al=0.8, a=92, b=-4))
    sk = follow(F, sh, 0.4, 56, 1.45, yaw=72, al=0.3)
    up = recover(F, 40, lean=2, wdir=(0.35, 0.35, 0.85), spread=5)
    up = arms(up, rdir=v3(F, 0.5, 0.35, 0.75), rbend=10, wdir=v3(F, 0.25, 0.9, 0.35), roll=0.0)
    fk = recover(F, 32, lean=6, spread=5, tipmin=1.0)
    fk["ar"] = 0.3
    fk = arms(fk, rdir=v3(F, 0.35, -0.45, 0.85), rbend=6, wdir=v3(F, 0.35, -0.75, 0.55), roll=0.0)
    fk["tipmin"] = 1.0
    li = recover(F, 36, lean=3, spread=5, tipmin=1.0, wdir=(0.3, -0.75, 0.6))
    keys = [
        K_(0.0, None, old_equiv(EG_OLD), "[약]"),
        K_(0.28, "cubicOut", d1, "[중] 활시위 당기듯 겨눔 — 뒷무릎에 무게, 앞다리 길게, 칼은 머리 옆에서 수평으로"),
        K_(0.48, "sineInOut", d2, "[약] 조준 — 더 감고 낮춤(M5)"),
        K_(0.62, "sineInOut", d3, "[약] 떨림 — 무게를 뒷발에 다 실음"),
        K_(0.7, "expoOut", sh, "[강] 쏨 — 몸을 왼쪽으로 되돌리며 직업에서 가장 깊은 일직선 런지(떨어짐 1.0)"),
        K_(0.92, "linear", sk, "[중] 미끄러짐 — 무게가 앞무릎으로"),
        K_(1.14, "cubicOut", up, "[약] 곧게 서며 두 발을 모음, 칼을 옆으로 들어 올림"),
        K_(1.24, "expoOut", fk, "[중] 휙 털기(치부리)"),
        K_(1.5, "sineInOut", li, "[약] 여운 — 칼끝을 땅에서 조금 띄움"),
        K_(2.0, "cubicInOut", old_equiv(EG_OLD), "[약]"),
    ]
    V2.settle(keys)
    ends(keys)
    return ("Skills.PointBlank", [
        "검 끝을 쏘아라(가토츠, 2026-12-13 두 그림의 결로 다시): 활을 당기듯 칼을 머리 옆으로 끌어 수평으로 겨누고 뒷무릎에 무게를 다 실어",
        "앞다리를 길게 뻗음(감기) → 몸을 왼쪽으로 되돌리는 힘으로 직업에서 가장 깊은 일직선 런지(앞 허벅지 수평·앞 종아리 수직·뒷다리 곧게·",
        "몸통 62° 숙임·팔-칼 일직선)로 꿰뚫고 지나감 → 곧게 서며 두 발을 모으고 피를 턴다(치부리).",
        "직업 필살(연계·25 기력·29) — 떨어짐 1.0(직업 최대) · 유일한 화면 흔들림(보스보다 짧게 0.45/0.22, Q5).",
    ], [], keys, [
        '{ t = 0.28, k = "Fx", n = "Glint" }',
        '{ t = 0.62, k = "Trail", on = true }',
        "-- 적 진영 맨 끝 칸 너머까지 꿰뚫고 지나간다(2026-10-02 사용자)",
        '{ t = 0.63, k = "Dash", to = "Far", past = 5, d = 0.1 }',
        '{ t = 0.68, k = "Hit", i = 1, fx = "PointBlank" }',
        '{ t = 0.69, k = "Stop", d = 0.14 }',
        '{ t = 0.7, k = "Shake", a = 0.45, d = 0.22 }',
        '{ t = 0.95, k = "Trail", on = false }',
        '{ t = 1.22, k = "Fx", n = "Chiburi" }',
        '{ t = 1.5, k = "Dash", to = "Home", d = 0.34 }',
    ], 2.0)



# ─── 모으기 ───────────────────────────────
KEEP_FIRST = ("Held", "Drop")  # 첫 키가 원래(옛판부터) 대기 자세가 아님 — 들림 경례·공중 경례


def motions(only=None):
    M = []
    for m in V2.motions():
        name, comment, props, keys, events, dur = m
        if name in ("Idle", "GuardIdle", "Fidgets"):
            continue  # 3f73730 글자 그대로(OLD_BLOCKS)
        if name in ("Skills.FrontBackPierce", "Skills.TripleThrust", "Skills.PointBlank"):
            fn = {"Skills.FrontBackPierce": front_back_pierce, "Skills.TripleThrust": triple_thrust,
                  "Skills.PointBlank": point_blank}[name]
            if only is None or name in only:
                M.append(fn())
            continue
        if only is not None:
            continue
        keys = list(keys)
        base = keys[0][4]
        if name == "Drop":  # 첫 키(공중 경례)는 그대로, 끝 키만 옛 EG(물리네 한 바퀴 -360 돈 표기)
            w = EG_OLD["W"]
            P = old_equiv(EG_OLD, clean(keys[-2][2]))
            P["W"] = w[:3] + (w[3] - 360,) + w[4:]
            t1, e1, _P, b1, _ = keys[-1]
            keys[-1] = (t1, e1, P, "%s · %s" % (b1, OLD_KEY), "EG")
        elif name not in KEEP_FIRST:
            ends(keys, base)
        M.append((name, comment, props, keys, events, dur))
    return M


# ─── Luau 쓰기 ───────────────────────────────
def clean3(P, prev=None):
    """clean 과 같되 옛 자세를 다시 적은 키(_old)는 자릿수를 늘려(각도 0.001°·길이 0.0001) 옛 모습과 오차가 안 생기게"""
    if not P.get("_old"):
        return clean(P, prev)
    out = {}
    for n in ORDER:
        v = tuple(P[n])
        if prev is not None and n in prev:
            if n == "W":
                v = v[:3] + near3(v[3:], prev[n][3:], True)
            elif n != "Root":
                v = near3(v[:3], prev[n][:3]) + v[3:]
        if n in ("Root", "W"):
            out[n] = tuple(round(x, 4) for x in v[:3]) + tuple(round(x, 3) for x in v[3:])
        elif n in HIDDEN.values():
            out[n] = tuple(round(x, 3) for x in v[:3]) + (round(v[3], 4),)
        else:
            out[n] = tuple(round(x, 3) for x in v)
    return out


HEAD3 = V2.HEAD.split("local Kit = require")[0].replace(
    "팔뚝·종아리 v2 2026-12-13)\n\t** 이 파일은 tools/combat/design/duelist_v2.py 가 만든다 — 손으로 고치지 말 것 **",
    "팔뚝·종아리 v2 2026-12-13, 3판 2026-12-13)\n\t** 이 파일은 tools/combat/design/duelist_v3.py 가 만든다 — 손으로 고치지 말 것 **\n"
    "\t** 대기 계열(Stance·Idle·GuardIdle·Fidgets)과 그 상수는 3f73730 글자 그대로 — 사용자 지시 없이 고치지 말 것 **",
).replace(
    "\t      진단·고친 것: 회사/모션_리워크_진단.md 결투사 절, 회사/모션_리워크/Duelist_v2.md.",
    "\t      진단·고친 것: 회사/모션_리워크_진단.md 결투사 절, 회사/모션_리워크/Duelist_v2.md · Duelist_v3.md.\n"
    "\t3판(2026-12-13 사용자 그림): 앞뒤관통·찔러찔러또찔러·검 끝을 쏘아라 = 감기 → 몸이 쏟아지는 깊은 일직선 런지 → 회복.\n"
    "\t      다른 모션의 첫·끝 키는 옛 EG/GD 와 똑같은 모습(숨은 마디로 다시 적음 — 대기와 섞일 때 안 튐).",
)


assert "duelist_v3.py" in HEAD3 and "Duelist_v3.md" in HEAD3, "HEAD3 치환 실패"


def write3(M, path=OUT):
    out = [HEAD3.rstrip("\n"), "local Kit = require(script.Parent.Parent.MotionKit)", "local K = Kit.K", ""]
    out.append(OLD_EG_TEXT)
    out.append("-- 방어 태세 가드 대기(3f73730 그대로): 무게 중심 낮추고 뒷발에 싣고 칼을 몸 앞에 세운다 · GD_OUT/GD_IN/GD_MID 숨")
    out.append(OLD_GD_TEXT)
    out.append("")
    out.append("return {")
    out.append(OLD_BLOCKS)
    skills_open = False
    for name, comment, props, keys, events, dur in M:
        skill = name.startswith("Skills.")
        if skill and not skills_open:
            out.append("")
            out.append("\tSkills = {")
            skills_open = True
        ind = "\t\t" if skill else "\t"
        body = ind + "\t"
        out.append("")
        out += [ind + "-- " + c for c in comment]
        out.append(ind + name.split(".")[-1] + " = {")
        out.append(body + "Duration = %g," % dur)
        for p in props:
            out.append(body + p + ",")
        out.append(body + "Keys = {")
        prev = None
        for t, e, P, beat, base in keys:
            C = clean3(P, prev)
            prev = C
            es = "nil" if e is None else '"%s"' % e
            Bp = BASES[base]
            diff = [n for n in ORDER if n not in Bp or C[n] != tuple(Bp[n])]
            if diff:
                out.append(body + "\tK(%g, %s, %s, { %s }), -- %s" % (t, es, base, ", ".join("%s = %s" % (n, lua_v(C[n])) for n in diff), beat))
            else:
                out.append(body + "\tK(%g, %s, %s), -- %s" % (t, es, base, beat))
        out.append(body + "},")
        if events:
            out.append(body + "Events = {")
            for ev in events:
                out.append(body + "\t" + (ev if ev.startswith("--") else ev + ","))
            out.append(body + "},")
        out.append(ind + "},")
    if skills_open:
        out.append("\t},")
    out.append("}")
    open(path, "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")


# ─── 점검 ───────────────────────────────
def check3(M):
    """2판 점검 + 옛 키: 첫·끝 키가 옛 EG/GD 와 같은 모습인지(부품 자리 차). 옛 키는 옛 자세라 발 묻힘·떨어짐 통계에서 뺀다"""
    rows, bad = {}, []
    for name, _c, props, keys, _e, dur in M:
        prev, cl = None, []
        for t, e, P, beat, base in keys:
            C = clean3(P, prev)
            prev = C
            cl.append((t, C, beat, P["_info"], P.get("_old", False), base))
        mL = 0.0
        for i, (t, C, beat, info, isold, base) in enumerate(cl):
            tag = "%s t=%g" % (name, t)
            if isold:
                O = dict(BASES[base])
                if name == "Drop":
                    O["W"] = O["W"][:3] + (O["W"][3] - 360,) + O["W"][4:]
                err = part_err(C, O)
                if err > 0.005:
                    bad.append("%s 옛 %s 와 모습 차 %.4f" % (tag, base, err))
            else:
                mL = max(mL, C["RUp"][3], C["LUp"][3], C["RThigh"][3], C["LThigh"][3])
                for side in ("R", "L"):
                    lo = low(C, side)
                    if lo < GROUND - 0.03:
                        bad.append("%s %s발 묻힘 %.2f" % (tag, side, lo - GROUND))
                    if side in info["planted"]:
                        if lo > GROUND + 0.03:
                            bad.append("%s %s발 뜸 %.2f" % (tag, side, lo - GROUND))
                        ah, bend = shin_ahead(C, side)
                        lim = 20 if bend > 10 else 30
                        if ah > lim:
                            bad.append("%s %s종아리 무릎 앞 %.0f° (굽힘 %.0f°, 한도 %d)" % (tag, side, ah, bend, lim))
                ai = arm_in_torso(C)
                if ai:
                    bad.append("%s %s 몸통 파고듦" % (tag, "·".join(ai)))
            hb = blade_hits(C)
            if hb:
                bad.append("%s 칼날이 %s" % (tag, "·".join(sorted(hb))))
            if i > 0:
                A = cl[i - 1][1]
                for n in ORDER:
                    if n == "Root":
                        continue
                    k0 = 3 if n == "W" else 0
                    if any(abs(C[n][k0 + j] - A[n][k0 + j]) > 180 for j in range(3)) and not (n == "W" and keys[i][2].get("_spin")):
                        bad.append("%s %s 오일러 한 바퀴(%s → %s)" % (tag, n, A[n], C[n]))
                last = i == len(cl) - 1
                if changed(A, C) < 4 and not last and name != "Held":
                    bad.append("%s 바뀐 마디 %d(M6 ≥ 4)" % (tag, changed(A, C)))
                for part in ("Head", "Torso"):
                    rs = [solve(lerp_pose(A, C, k / 10))[part].R for k in range(11)]
                    walk = sum(geo(rs[k], rs[k + 1]) for k in range(10)) / D
                    if walk > geo(rs[0], rs[10]) / D + 45:
                        bad.append("%s %s 키 사이 %.0f° 돎(지름길 %.0f°)" % (tag, part, walk, geo(rs[0], rs[10]) / D))
                for s in (0.25, 0.5, 0.75):
                    hb = blade_hits(lerp_pose(A, C, s))
                    if hb:
                        bad.append("%s 앞 키 사이 %.2f 칼날이 %s" % (tag, s, "·".join(sorted(hb))))
                        break
            if "[강]" in beat and name not in ("Held", "Skills.Meditate") and t > 0:
                after = [CC for tt, CC, *_r in cl if t < tt <= t + 0.45]
                ok = any(max(abs(CC["Root"][j] - C["Root"][j]) for j in range(3)) > 0.03
                         or max(abs(CC["Root"][j] - C["Root"][j]) for j in range(3, 6)) > 2.4 for CC in after)
                if not ok:
                    bad.append("%s [강] 뒤 0.45초 안 Root 키 없음(M6-1)" % tag)
        rows[name] = mL
    return rows, bad


if __name__ == "__main__":
    M = motions()
    maxL, bad = check3(M)
    print("최대 떨어짐(옛 키 빼고):")
    for k, v in maxL.items():
        print("  %-28s %.2f" % (k, v))
    print("점검 %d 건" % len(bad))
    for b in bad:
        print("  - " + b)
    if "--check" not in sys.argv:
        write3(M)
        print("썼음", OUT)
