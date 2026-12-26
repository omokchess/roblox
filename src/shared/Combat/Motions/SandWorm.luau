--!strict
--[[
	샌드웜(유체) 모션 (2026-12-26). 몸 = models/mobs/sandworm.py, 자세 = SandWormRig.Poses(블렌더에서 손으로 잡은 것)를 이어 쓴다.
	채널 = 관절 이름, 값 { x, y, z, rx, ry, rz, sx, sy, sz }. 목(Seg1~7)은 rx − 가 앞으로 숙임, 턱은 네 짝(JawA~D).
	무게: 목 뿌리가 먼저 움직이고 머리가 늦게 따라온다. 공격은 천천히 들고(버팀) 한 번에 떨어진다.

	SandDevour(뼈 삼키기)  치켜듦 → 모래 속으로 파고듦 → 아군 줄 앞에서 솟아 입을 벌린 채 줄 끝까지 훑음(Hit) → 제자리로 돌아와 솟고 꿀꺽
	SandBarrage(몰아치기)  한 번에 한 대: 그 칸을 바라보며 젖힘 → 내리찍음(Hit) → 그 칸에서 바위가 솟음. [포식] 수만큼 이 모션이 되풀이된다
	Dash to = "Lane" · "Face" 는 예고 칸(ThreatTiles)을 따라간다(CombatDirector._dash).
]]
local Rig = require(script.Parent.Parent.SandWormRig) :: any
-- 전투 화면은 고정이라 곧게 서면 머리가 화면 위로 잘린다 → 서 있는 자세 셋은 목 뿌리를 LOW 만큼 더 묻는다
local LOW = -3.4
local P = table.clone(Rig.Poses)
for _, name in { "Idle", "Threat", "Combo" } do
	P[name] = table.clone(P[name])
	P[name].Seg1 = table.clone(P[name].Seg1)
	P[name].Seg1[2] = LOW
end

type V = { number }
type Pose = { [string]: V }

local SEGS = { "Seg1", "Seg2", "Seg3", "Seg4", "Seg5", "Seg6", "Seg7" }

-- 자세 하나 = 바탕 자세 + 고칠 관절(적은 칸만 바꾼다)
local function pose(base: Pose, change: { [string]: V }?): Pose
	local out: Pose = {}
	for _, j in Rig.Joints do
		local v = table.create(9, 0)
		for i, x in base[j.Name] or {} do
			v[i] = x
		end
		for i, x in change and change[j.Name] or {} do
			v[i] = x
		end
		out[j.Name] = v
	end
	return out
end

local function K(t: number, e: string?, p: Pose, root: V?): any
	local key: any = table.clone(p)
	key.t, key.e = t, e
	key.Root = root or { 0, 0, 0, 0, 0, 0 }
	return key
end

-- 턱을 deg 만큼 벌린다
local function jaw(deg: number, change: { [string]: V }?): { [string]: V }
	local c = change or {}
	c.JawA, c.JawC = { 0, 0, 0, deg * 1.04, 0, 0 }, { 0, 0, 0, -deg * 0.96, 0, 0 }
	c.JawB, c.JawD = { 0, 0, 0, 0, 0, -deg }, { 0, 0, 0, 0, 0, deg }
	c.Teeth1, c.Teeth2 = { 0, 0, 0, 0, deg * 0.3, 0 }, { 0, 0, 0, 0, -deg * 0.4, 0 }
	return c
end

-- 모래 더미 셋도 함께 가라앉혀 땅속으로 다 숨는다
local SUNK = { Mound = { 0, -5, 0 }, HumpMound = { 0, -5, 0 }, TailMound = { 0, -5, 0 }, Hump = { 0, -12, 0 }, Tail1 = { 0, -9, 0 } }
local REST = pose(P.Idle)
local THREAT = pose(P.Threat)
local COIL = pose(P.Coil)
local UNDER = pose(P.TailOnly, SUNK)

-- 줄을 훑는 몸: 목 뿌리는 땅속, 목은 앞으로 누워 땅 위로 반쯤 나온다. lift = 목 뿌리 높이, tip = 머리 쪽 숙임(−) · 듦(+)
local function plow(lift: number, tip: number, open: number, sway: number): Pose
	local bend = { -62, -12, -10, -6, tip * 0.6, tip, tip }
	local c = jaw(open, table.clone(SUNK))
	for i, name in SEGS do
		c[name] = { 0, if i == 1 then lift else 0, 0, bend[i], if i % 2 == 0 then sway else -sway, 0 }
	end
	c.Face = { 0, 0, 0, tip, 0, 0 }
	return pose({}, c)
end

-- 삼킨 덩어리가 목을 타고 내려간다: at 번째 마디가 불룩
local function gulp(base: Pose, at: number, change: { [string]: V }?): Pose
	local out = pose(base, change)
	for i, name in SEGS do
		local k = math.max(0, 1 - math.abs(i - at) / 1.4)
		out[name][7], out[name][9] = 16 * k, 16 * k
	end
	return out
end

-- 대기: 목 뿌리에서 머리로 물결이 천천히 올라간다. 몸통은 숨 쉬고, 꼬리는 따로 느리게 저으며, 가끔 턱을 딸깍인다
local IDLE = 7
local function idle(i: number, open: number): any
	local t = IDLE * i / 10
	local a = t / IDLE * math.pi * 2
	local c = jaw(open)
	for n, name in SEGS do
		local v = P.Idle[name]
		local w = a - n * 0.55
		c[name] = { 0, if n == 1 then LOW + 0.25 * math.sin(a) else 0, 0, v[4] + (0.8 + n * 0.25) * math.sin(w), v[5] + 1.2 * math.sin(w), v[6] + (0.6 + n * 0.3) * math.cos(w) }
	end
	c.Face = { 0, 0, 0, P.Idle.Face[4] + 3 * math.sin(a - 4.6), 3 * math.sin(a - 4), 0 }
	c.Hump = { 0, 0.35 * math.sin(a * 2 - 1), 0, 0, P.Idle.Hump[5], 3 * math.sin(a - 1) }
	for n = 1, 3 do
		local v = P.Idle["Tail" .. n]
		c["Tail" .. n] = { 0, 0, 0, v[4] + 5 * math.sin(a - n * 0.8 + 2), 0, v[6] + 6 * math.cos(a - n * 0.8 + 2) }
	end
	return K(t, nil, pose(P.Idle, c))
end
local OPEN = { 0, 0, 3, 9, 4, 0, 0, 12, 2, 0 }
local idleKeys = {}
for i, open in OPEN do
	idleKeys[i] = idle(i - 1, open)
end

return {
	Idle = { Duration = IDLE, Loop = true, Smooth = true, Keys = idleKeys },

	-- 노리는 동안: 목을 젖히고 턱을 벌린 채 낮게 떤다
	Windup = {
		Duration = 0.9,
		Loop = true,
		Keys = {
			K(0, "sineInOut", THREAT),
			K(0.3, "sineInOut", pose(P.Threat, jaw(64, { Seg4 = { 0, 0, 0, -14 }, Seg6 = { 0, 0, 0, -31 } }))),
			K(0.6, "sineInOut", pose(P.Threat, jaw(52, { Seg4 = { 0, 0, 0, -10 }, Face = { 0, 0, 0, -8, 4, 0 } }))),
		},
	},

	Skills = {
		SandDevour = {
			Duration = 3.9,
			BlendIn = 0.12,
			BlendOut = 0.25,
			Keys = {
				K(0, nil, REST),
				K(0.42, "sineInOut", THREAT), -- [약] 치켜들며 턱을 벌림
				K(0.6, "sineInOut", pose(P.Threat, jaw(66, { Seg1 = { 0, LOW + 0.6, 0.6, 24 }, Face = { 0, 0, 0, -6 } }))), -- 버팀
				K(0.86, "quadIn", pose(P.Slam, jaw(8, { Seg1 = { 0, -3, -1, -8 }, Hump = { 0, -3, 0 } }))), -- 머리부터 모래로
				K(1.12, "quadIn", UNDER),
				K(1.34, "linear", plow(-17, -4, 30, 0)), -- 줄 앞 땅속에서 자세를 바꿔 둔다(안 보임)
				K(1.56, "quadOut", plow(-0.4, 7, 66, 3)), -- [강] 솟아 입을 벌림
				K(1.8, "sineInOut", plow(-0.2, 1, 62, -4)),
				K(2.04, "sineInOut", plow(-0.8, -3, 40, 3)),
				K(2.3, "quadIn", plow(-17, -16, 6, 0)), -- 줄 끝에서 파고듦
				K(2.46, "linear", UNDER),
				K(2.72, "expoOut", gulp(P.Slam, 7, jaw(0, { Seg1 = { 0, 2.2, 0, 14 }, Seg3 = { 0, 0, 0, -10 }, Seg4 = { 0, 0, 0, -20 }, Hump = { 0, 0.8, 0 } }))), -- 제자리에서 솟음
				K(2.95, "sineInOut", gulp(P.Combo, 5.5, jaw(4))), -- 목을 젖혀 넘긴다
				K(3.2, "sineInOut", gulp(P.Combo, 3.2, jaw(0, { Face = { 0, 0, 0, -24 } }))),
				K(3.48, "sineInOut", gulp(P.Idle, 1, { Hump = { 0, 0.9, 0 } })),
				K(3.9, "sineInOut", REST),
			},
			Events = {
				{ t = 0.84, k = "Fx", n = "SandDive" },
				{ t = 0.86, k = "Shake", a = 0.35, d = 0.3 },
				{ t = 1.13, k = "Dash", to = "Lane", at = 0, dist = -24, d = 0.05 },
				{ t = 1.16, k = "Fx", n = "SandRumble" },
				{ t = 1.36, k = "Dash", to = "Lane", at = 1, dist = -22, d = 0.92, e = "sineInOut" },
				{ t = 1.42, k = "Fx", n = "SandWake" },
				{ t = 1.42, k = "Shake", a = 0.5, d = 0.7 },
				{ t = 1.8, k = "Hit", i = 1 },
				{ t = 2.4, k = "Dash", to = "Home", d = 0.05 },
				{ t = 2.5, k = "Fx", n = "SandDive" },
				{ t = 2.52, k = "Shake", a = 0.3, d = 0.3 },
			},
		},

		SandBarrage = {
			Duration = 1.3,
			BlendIn = 0.22,
			BlendOut = 0.3,
			Keys = {
				K(0, nil, pose(P.Combo, jaw(6, { Seg1 = { 0, LOW, 0, 16 } }))),
				K(0.3, "sineInOut", pose(P.Combo)), -- 끝까지 젖힘
				K(0.44, "sineInOut", pose(P.Combo, jaw(26, { Seg1 = { 0, LOW - 0.6, 0.8, 27 }, Hump = { 0, -0.6, 0 } }))), -- 눌러 담음
				K(0.58, "quadIn", pose(P.Slam, jaw(4, { Seg1 = { 0, 2.6, -1, -4 } }))), -- 내리찍음
				K(0.66, "quadOut", pose(P.Slam, jaw(14, { Seg1 = { 0, 2.2, -1, -8 }, Seg4 = { 0, 0, 0, -38 }, Hump = { 0, 1, 0 } }))), -- 눌림
				K(0.86, "sineInOut", pose(P.Slam, jaw(8))),
				K(1.3, "sineInOut", REST),
			},
			Events = {
				{ t = 0, k = "Dash", to = "Face", d = 0.4, e = "sineInOut" },
				{ t = 0.58, k = "Fx", n = "SandSlam" },
				{ t = 0.6, k = "Fx", n = "RockErupt" },
				{ t = 0.66, k = "Hit", i = 1 },
				{ t = 0.62, k = "Shake", a = 0.45, d = 0.25 },
				{ t = 0.92, k = "Free" }, -- 다음 한 대가 여기서 이어진다
				{ t = 0.95, k = "Dash", to = "Home", d = 0.35, e = "sineInOut" },
			},
		},

		-- 땅울림(턴 끝): 삼킨 뼈가 뱃속에서 구른다 — 목을 눌러 담았다가 몸통으로 땅을 친다
		SandQuake = {
			Duration = 1.5,
			BlendIn = 0.15,
			BlendOut = 0.3,
			Keys = {
				K(0, nil, REST),
				K(0.35, "sineInOut", gulp(P.Combo, 3.2, jaw(6, { Seg1 = { 0, LOW + 0.9, 0.4, 18 }, Hump = { 0, 1.4, 0 } }))), -- [약] 등이 부풀며 들림
				K(0.55, "sineInOut", gulp(P.Combo, 1.8, jaw(3, { Seg1 = { 0, LOW + 1.2, 0.5, 20 }, Hump = { 0, 1.9, 0 } }))), -- 버팀
				K(0.66, "quadIn", pose(P.Coil, jaw(20, { Seg1 = { 0, LOW - 1.2, 0, 30 }, Hump = { 0, -1.6, 0 } }))), -- [강] 배로 땅을 침
				K(0.84, "quadOut", pose(P.Coil, jaw(28, { Seg1 = { 0, LOW - 0.6, 0, 28 }, Hump = { 0, 0.4, 0 } }))),
				K(1.5, "sineInOut", REST),
			},
			Events = {
				{ t = 0.64, k = "Fx", n = "SandDive" },
				{ t = 0.66, k = "Shake", a = 0.45, d = 0.45 },
				{ t = 0.7, k = "Hit", i = 1 },
			},
		},
	},

	-- 칸 옮기기: 반쯤 잠겨 모래를 밀고 간다
	Move = {
		Duration = 1.1,
		BlendIn = 0.1,
		BlendOut = 0.3,
		Keys = {
			K(0, nil, REST),
			K(0.3, "sineInOut", COIL),
			K(0.75, "sineInOut", pose(P.Coil, { Seg1 = { 0, -5, 0, 36 }, Hump = { 0, -3, 0 } })),
			K(1.1, "sineInOut", REST),
		},
		Events = { { t = 0.15, k = "Fx", n = "SandCrawl" }, { t = 0.5, k = "Fx", n = "SandCrawl" } },
	},

	-- 맞음: 뿌리는 버티고 머리만 늦게 뒤로 젖혀졌다 돌아온다
	Hit = {
		Duration = 0.7,
		BlendIn = 0.03,
		BlendOut = 0.2,
		Keys = {
			K(0, nil, REST),
			K(0.07, "quadOut", pose(P.Idle, jaw(18, { Seg1 = { 0, LOW, 0.5, 24 }, Seg3 = { 0, 0, 0, 5 }, Seg4 = { 0, 0, 0, -10 } }))),
			K(0.2, "quadOut", pose(P.Idle, jaw(34, { Seg1 = { 0, LOW, 0.4, 23 }, Seg5 = { 0, 0, 0, -18, 6 }, Seg6 = { 0, 0, 0, -18 }, Seg7 = { 0, 0, 0, -14 }, Face = { 0, 0, 0, -4, 6, 0 } }))),
			K(0.42, "sineInOut", pose(P.Idle, jaw(8, { Seg6 = { 0, 0, 0, -31 }, Face = { 0, 0, 0, -24 } }))),
			K(0.7, "sineInOut", REST),
		},
	},

	-- 쓰러짐: 치솟아 턱을 떨다 → 힘이 빠져 옆으로 무너지고 → 모래 속으로 가라앉는다
	Death = {
		Duration = 2.8,
		BlendIn = 0.05,
		Hold = true,
		Fade = 2.3,
		Keys = {
			K(0, nil, REST),
			K(0.3, "quadOut", pose(P.Threat, jaw(70, { Seg1 = { 0, LOW + 1.5, 0, 14 }, Face = { 0, 0, 0, 2 } }))),
			K(0.5, "sineInOut", pose(P.Threat, jaw(60, { Seg1 = { 0, LOW + 1.6, 0, 12, 0, 4 }, Face = { 0, 0, 0, -4, 8, 0 } }))),
			K(0.72, "sineInOut", pose(P.Threat, jaw(68, { Seg1 = { 0, LOW + 1.4, 0, 10, 0, -2 }, Face = { 0, 0, 0, 0, -6, 0 } }))),
			K(1.35, "quadIn", pose(P.Fallen)),
			K(1.5, "quadOut", pose(P.Fallen, { Seg1 = { 0, 2.9, 0, -48 }, Seg4 = { 0, 0, 0, 5 } })),
			K(1.7, "sineInOut", pose(P.Fallen, jaw(22))),
			K(2.1, "sineInOut", pose(P.Fallen, jaw(18))),
			K(2.8, "quadIn", pose(P.Fallen, jaw(18, { Seg1 = { 0, -4, 0 }, Hump = { 0, -9, 0 }, Mound = { 0, -3, 0 }, HumpMound = { 0, -3, 0 }, TailMound = { 0, -3, 0 }, Tail1 = { 0, -5, 0 } }))),
		},
		Events = {
			{ t = 1.33, k = "Fx", n = "SandFall" },
			{ t = 1.35, k = "Shake", a = 0.6, d = 0.4 },
		},
	},
}
