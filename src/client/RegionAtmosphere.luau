--!strict
--[[
	RegionAtmosphere — 지역마다 다른 안개·빛·떠다니는 입자. (2026-09-29)

	요청: "맵 전체에 안개랑 광원 효과를 넣고, 각 지형별로 안개가 다르게 나오도록 해줘."
	예전 스튜디오 전용 LocalScript(StarterPlayerScripts.BiomeAtmosphere)는 섬을 옮기기 전 자리표라 지금 섬과 어긋나 있었고,
	색 조금만 바꿔 지역 차이가 거의 안 보였다. 이것으로 바꾼다(옛것은 꺼 둔다 — tools/RegionAtmosphere_Setup.luau).

	  지역 판정  shared/Continent 의 지역 네모(2026-12-28 대륙 합치기). 이어 주는 땅은 가까운 지역, 멀면 바다
	  바꾸는 것  Lighting 밝기·주변광 / Atmosphere 안개(짙기·색·먼 빛깔·연무·눈부심) / 색보정 / 번짐 / 햇살(SunRays)
	  입자       카메라 둘레 상자(공중)와 발밑 땅 상자(땅 안개)에 지역마다 다른 입자 — 꽃가루·반딧불·늪 안개·모래바람·
	             재·불똥·수증기·눈·포자·금빛 먼지. 텍스처는 로블록스 내장(smoke·sparkles)만 쓴다(올릴 자산 없음)
	2026-12-29 사용자 "시야를 가리는 필터 … 평원이면 평원색, 사막이면 사막색": 먼 곳(1500 안팎, 진짜 땅이 먼 풍경으로 바뀌는 자리)이 지역 색 안개에 묻힌다.
	Haze 가 2 를 넘어야 하늘 밑동까지 물들어 먼 산이 구름을 오려 낸 자국으로 보이지 않는다. Offset 은 0(올리면 먼 윤곽이 도로 드러난다).
	지역이 바뀌면 2.5초에 걸쳐 섞는다. 전투 중(하늘 전장)도 발밑 지역을 따른다.
]]

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Continent = require(game:GetService("ReplicatedStorage").Shared.Continent)

local DIFFUSE = Lighting.EnvironmentDiffuseScale

local RegionAtmosphere = {}

local RGB = Color3.fromRGB
local SMOKE = "rbxassetid://275871881"
local SPARK = "rbxassetid://1084970835"
local SNOW_SOFT = "rbxassetid://118641183"
local SNOW_CRYSTAL = "rbxassetid://8163218169"
local SNOW_CLUMP = "rbxassetid://320426443"
local SNOW_STREAK = "rbxassetid://341774729"

--[[
	설원 눈보라(2026-12-07 사용자 "설원 전역에 눈보라가 강하게 치는 느낌을 줘. 마을쪽에는 잔잔하게 내리는 눈 효과를 주고.
	마을쪽으로 갈수록 서서히 바뀌게 해줘" + "시야가 많이 가려지는 것도 연출해줘").
	설원 네모(Continent) 안이면 설원. 마을 광장(-4933, -3818)에서
	CALM_R 안은 잔잔한 눈(b = 0), STORM_R 밖은 눈보라(b = 1), 그 사이는 smoothstep 으로 섞는다.
	b 가 안개·빛(STORM 쪽으로)과 입자(Calm 은 1 - b, Storm 은 b 배)를 함께 움직인다. 건물 안(Indoors)은 b = 0·입자 없음.
]]
local TOWN_X, TOWN_Z = -4933, -3818
local CALM_R, STORM_R = 280, 760
local STORM_OUT = 260 -- 설원 네모 밖으로 이만큼 가면 눈보라가 그친다
local SEA_GAP = 520 -- 어느 지역에서든 이보다 멀면 바다

export type Particle = {
	Where: "Air" | "Ground" | "Wind" | "Far", -- Wind = 카메라 바람 위쪽(+X) 작은 상자: 눈보라가 카메라를 뚫고 지나가게, Far = 멀리 네 판(FAR)
	Texture: string,
	Color: Color3,
	Size: { number },
	Alpha: { number },
	Life: { number },
	Rate: number,
	Speed: { number },
	Accel: Vector3?,
	Spread: number?,
	Light: number?,
	Rot: { number }?,
	Dir: Enum.NormalId?,
	Blend: ("Calm" | "Storm")?, -- 설원 눈보라 세기 b 에 따라: Calm = Rate × (1 - b), Storm = Rate × b
	Angle: { number }?, -- 처음 돌림(도). 없으면 0~360 — 눈 줄기처럼 가로로 눕혀야 하는 텍스처만
}

export type Mood = {
	Brightness: number,
	Ambient: Color3,
	Outdoor: Color3,
	Diffuse: number?, -- 하늘빛이 주변광을 얼마나 대신하나(없으면 맵에 저장된 값). 실내는 0 에 가까워야 Ambient 가 산다
	Density: number,
	Offset: number,
	Fog: Color3,
	Decay: Color3,
	Haze: number,
	Glare: number,
	Tint: Color3,
	Saturation: number,
	Contrast: number,
	Bloom: number,
	Rays: number,
	RaySpread: number,
	Particles: { Particle },
}

local MOOD: { [string]: Mood } = {
	-- 들판·마을: 맑고 따뜻한 옅은 연무, 꽃가루
	["평원"] = {
		Brightness = 2.9, Ambient = RGB(120, 128, 118), Outdoor = RGB(152, 160, 146),
		Density = 0.38, Offset = 0, Fog = RGB(230, 226, 160), Decay = RGB(178, 182, 120), Haze = 2.3, Glare = 0.35,
		Tint = RGB(255, 250, 240), Saturation = 0.12, Contrast = 0.12, Bloom = 0.8, Rays = 0.12, RaySpread = 0.8,
		Particles = {
			{ Where = "Air", Texture = SPARK, Color = RGB(255, 246, 210), Size = { 0.18, 0.12 }, Alpha = { 0.35, 0.6 }, Life = { 6, 10 }, Rate = 10, Speed = { 0.3, 1.2 }, Accel = Vector3.new(0.6, 0.05, 0.3), Spread = 180, Light = 0.3 },
		},
	},
	-- 숲: 푸른 안개가 짙고 햇살이 나무 사이로, 떠다니는 빛 알갱이·땅 안개
	["숲"] = {
		Brightness = 2.4, Ambient = RGB(60, 74, 56), Outdoor = RGB(106, 124, 98),
		Density = 0.38, Offset = 0, Fog = RGB(136, 166, 116), Decay = RGB(74, 100, 64), Haze = 2.5, Glare = 0.1,
		Tint = RGB(234, 252, 230), Saturation = 0.05, Contrast = 0.18, Bloom = 1.0, Rays = 0.28, RaySpread = 0.55,
		Particles = {
			{ Where = "Air", Texture = SPARK, Color = RGB(200, 255, 150), Size = { 0.22, 0.1 }, Alpha = { 0.2, 0.8 }, Life = { 5, 9 }, Rate = 14, Speed = { 0.2, 0.8 }, Accel = Vector3.new(0, 0.15, 0), Spread = 180, Light = 1 },
			{ Where = "Ground", Texture = SMOKE, Color = RGB(206, 226, 200), Size = { 14, 26 }, Alpha = { 0.9, 0.78 }, Life = { 10, 16 }, Rate = 4, Speed = { 0.4, 1.2 }, Accel = Vector3.new(0.3, 0, 0.1), Spread = 180, Rot = { -8, 8 } },
		},
	},
	-- 늪: 낮게 깔린 누런 안개가 가장 짙다, 반딧불
	["늪지대"] = {
		Brightness = 1.9, Ambient = RGB(64, 68, 50), Outdoor = RGB(102, 108, 82),
		Density = 0.52, Offset = 0, Fog = RGB(146, 142, 98), Decay = RGB(82, 84, 54), Haze = 3.4, Glare = 0.05,
		Tint = RGB(246, 252, 220), Saturation = -0.16, Contrast = 0.1, Bloom = 0.75, Rays = 0.05, RaySpread = 0.8,
		Particles = {
			{ Where = "Ground", Texture = SMOKE, Color = RGB(214, 214, 176), Size = { 18, 34 }, Alpha = { 0.95, 0.9 }, Life = { 12, 18 }, Rate = 7, Speed = { 0.3, 0.9 }, Accel = Vector3.new(0.2, 0, 0.2), Spread = 180, Rot = { -6, 6 } },
			{ Where = "Air", Texture = SPARK, Color = RGB(255, 236, 120), Size = { 0.3, 0.12 }, Alpha = { 0.1, 0.9 }, Life = { 4, 7 }, Rate = 9, Speed = { 0.4, 1.4 }, Spread = 180, Light = 1 },
		},
	},
	-- 사막: 뜨거운 연무, 모래바람. 2026-12-26 사용자 "조명이 많이 세 … 약하게 죽이고" → 햇빛·번짐을 낮춤
	["사막"] = {
		Brightness = 1.9, Ambient = RGB(112, 100, 88), Outdoor = RGB(150, 136, 118),
		Density = 0.4, Offset = 0, Fog = RGB(240, 198, 140), Decay = RGB(208, 152, 96), Haze = 2.4, Glare = 0.2,
		Tint = RGB(255, 248, 236), Saturation = 0.02, Contrast = 0.12, Bloom = 0.25, Rays = 0.06, RaySpread = 0.8,
		Particles = {
			{ Where = "Ground", Texture = SNOW_SOFT, Color = RGB(226, 200, 154), Size = { 6, 15 }, Alpha = { 0.86, 0.96 }, Life = { 4, 7 }, Rate = 12, Speed = { 10, 18 }, Accel = Vector3.new(0, 0.5, 0), Spread = 18, Dir = Enum.NormalId.Left, Rot = { -30, 30 } },
			{ Where = "Air", Texture = SPARK, Color = RGB(230, 206, 160), Size = { 0.12, 0.1 }, Alpha = { 0.3, 0.7 }, Life = { 2, 4 }, Rate = 30, Speed = { 14, 24 }, Spread = 12, Dir = Enum.NormalId.Left },
		},
	},
	-- 탑의 성역: 금빛으로 빛나는 공기, 위로 오르는 금가루
	["탑의성역"] = {
		Brightness = 1.7, Ambient = RGB(96, 92, 80), Outdoor = RGB(134, 128, 112), -- 2026-12-28: 새 성역의 밝은 돌이 하얗게 타지 않게 낮춤
		Density = 0.34, Offset = 0, Fog = RGB(240, 210, 158), Decay = RGB(190, 158, 112), Haze = 2.4, Glare = 0.2,
		Tint = RGB(255, 248, 232), Saturation = 0.06, Contrast = 0.16, Bloom = 0.35, Rays = 0.12, RaySpread = 0.7,
		Particles = {
			{ Where = "Air", Texture = SPARK, Color = RGB(255, 222, 140), Size = { 0.25, 0.1 }, Alpha = { 0.2, 1 }, Life = { 6, 10 }, Rate = 16, Speed = { 0.4, 1 }, Accel = Vector3.new(0, 0.4, 0), Spread = 180, Light = 1 },
		},
	},
	-- 화산(지열): 붉은 재 안개, 내리는 재와 오르는 불똥
	["화산"] = {
		Brightness = 2.7, Ambient = RGB(128, 110, 104), Outdoor = RGB(158, 142, 138),
		Density = 0.38, Offset = 0, Fog = RGB(188, 122, 96), Decay = RGB(110, 58, 46), Haze = 2.8, Glare = 0.4,
		Tint = RGB(255, 236, 220), Saturation = 0.06, Contrast = 0.18, Bloom = 1.1, Rays = 0.14, RaySpread = 0.9,
		Particles = {
			{ Where = "Air", Texture = SPARK, Color = RGB(90, 84, 82), Size = { 0.34, 0.24 }, Alpha = { 0.4, 0.8 }, Life = { 6, 9 }, Rate = 26, Speed = { 1, 3 }, Accel = Vector3.new(0.4, -1.2, 0), Spread = 40, Dir = Enum.NormalId.Bottom, Rot = { -60, 60 } },
			{ Where = "Ground", Texture = SPARK, Color = RGB(255, 132, 40), Size = { 0.35, 0.1 }, Alpha = { 0, 1 }, Life = { 3, 6 }, Rate = 16, Speed = { 3, 7 }, Accel = Vector3.new(0.3, 1.5, 0), Spread = 25, Dir = Enum.NormalId.Top, Light = 1 },
		},
	},
	-- 지열지대 지하(2026-12-23): 바깥 안개·재 없이 어둡고 더운 공기, 천천히 오르는 불똥
	["지열지하"] = {
		Brightness = 1, Ambient = RGB(138, 116, 108), Outdoor = RGB(138, 116, 108), Diffuse = 0,
		Density = 0.16, Offset = 0, Fog = RGB(58, 40, 36), Decay = RGB(40, 24, 22), Haze = 0, Glare = 0,
		Tint = RGB(255, 236, 222), Saturation = 0.05, Contrast = 0.14, Bloom = 1.3, Rays = 0, RaySpread = 0.5,
		Particles = {
			{ Where = "Ground", Texture = SPARK, Color = RGB(255, 132, 40), Size = { 0.25, 0.08 }, Alpha = { 0.1, 1 }, Life = { 3, 6 }, Rate = 8, Speed = { 1, 3 }, Accel = Vector3.new(0, 0.8, 0), Spread = 40, Dir = Enum.NormalId.Top, Light = 1 },
		},
	},
	-- 수렁(2026-12-27): 젖은 흙과 버섯 불빛. 바깥 햇빛 없이 푸르스름한 어둠, 떠다니는 홀씨
	["늪지하"] = {
		Brightness = 1, Ambient = RGB(98, 104, 106), Outdoor = RGB(98, 104, 106), Diffuse = 0,
		Density = 0.2, Offset = 0, Fog = RGB(42, 54, 52), Decay = RGB(26, 34, 36), Haze = 0, Glare = 0,
		Tint = RGB(236, 250, 244), Saturation = -0.04, Contrast = 0.12, Bloom = 0.9, Rays = 0, RaySpread = 0.5,
		Particles = {
			{ Where = "Air", Texture = SPARK, Color = RGB(150, 232, 204), Size = { 0.2, 0.1 }, Alpha = { 0.3, 0.8 }, Life = { 6, 11 }, Rate = 12, Speed = { 0.2, 0.8 }, Accel = Vector3.new(0, 0.1, 0), Spread = 180, Light = 1 },
		},
	},
	-- 설원 동굴(2026-12-29, tools/frost_build.py): 바깥 눈보라 없이 어둡고 찬 공기. 갱도는 등불이 산 누런 먼지, 깊은 곳은 푸른 얼음 가루
	["설원갱도"] = {
		Brightness = 0, Ambient = RGB(128, 122, 118), Outdoor = RGB(128, 122, 118), Diffuse = 0,
		Density = 0.16, Offset = 0, Fog = RGB(40, 42, 50), Decay = RGB(26, 28, 34), Haze = 0, Glare = 0,
		Tint = RGB(255, 248, 238), Saturation = 0, Contrast = 0.1, Bloom = 0.8, Rays = 0, RaySpread = 0.5,
		Particles = {
			{ Where = "Air", Texture = SPARK, Color = RGB(222, 214, 200), Size = { 0.12, 0.08 }, Alpha = { 0.4, 0.8 }, Life = { 6, 10 }, Rate = 10, Speed = { 0.2, 0.8 }, Accel = Vector3.new(0, -0.06, 0), Spread = 180 },
		},
	},
	["설원얼음"] = {
		Brightness = 0, Ambient = RGB(116, 128, 146), Outdoor = RGB(116, 128, 146), Diffuse = 0,
		Density = 0.15, Offset = 0, Fog = RGB(30, 48, 72), Decay = RGB(18, 30, 48), Haze = 0, Glare = 0,
		Tint = RGB(236, 246, 255), Saturation = 0.04, Contrast = 0.12, Bloom = 1, Rays = 0, RaySpread = 0.5,
		Particles = {
			{ Where = "Air", Texture = SPARK, Color = RGB(196, 230, 255), Size = { 0.16, 0.06 }, Alpha = { 0.2, 0.8 }, Life = { 6, 11 }, Rate = 14, Speed = { 0.2, 0.7 }, Accel = Vector3.new(0, -0.12, 0), Spread = 180, Light = 1 },
		},
	},
	-- 심연 바로 위(2026-12-27): 아래에서 올라오는 보랏빛
	["심연가"] = {
		Brightness = 1, Ambient = RGB(112, 102, 134), Outdoor = RGB(112, 102, 134), Diffuse = 0,
		Density = 0.11, Offset = 0, Fog = RGB(44, 34, 60), Decay = RGB(28, 20, 40), Haze = 0, Glare = 0,
		Tint = RGB(242, 236, 255), Saturation = 0, Contrast = 0.12, Bloom = 1.1, Rays = 0, RaySpread = 0.5,
		Particles = {
			{ Where = "Ground", Texture = SPARK, Color = RGB(176, 124, 250), Size = { 0.3, 0.1 }, Alpha = { 0.2, 1 }, Life = { 5, 9 }, Rate = 14, Speed = { 0.6, 1.8 }, Accel = Vector3.new(0, 0.5, 0), Spread = 30, Dir = Enum.NormalId.Top, Light = 1 },
		},
	},
	-- 제니스 지하 던전(2026-12-26): 바깥 햇빛·모래바람 없이 서늘하고 어둑한 공기, 떠다니는 먼지
	["사막지하"] = {
		Brightness = 1, Ambient = RGB(104, 94, 84), Outdoor = RGB(104, 94, 84), Diffuse = 0,
		Density = 0.12, Offset = 0, Fog = RGB(60, 50, 40), Decay = RGB(40, 32, 26), Haze = 0, Glare = 0,
		Tint = RGB(255, 244, 226), Saturation = 0.02, Contrast = 0.12, Bloom = 0.6, Rays = 0, RaySpread = 0.5,
		Particles = {
			{ Where = "Air", Texture = SPARK, Color = RGB(236, 212, 166), Size = { 0.12, 0.08 }, Alpha = { 0.4, 0.8 }, Life = { 6, 10 }, Rate = 10, Speed = { 0.2, 0.8 }, Accel = Vector3.new(0, -0.06, 0), Spread = 180 },
		},
	},
	-- 광산 속(2026-12-27): 산 안과 지하. Brightness = 0 이어야 바위 이음매로 해가 줄무늬로 새지 않는다. 바깥 햇빛·먼지 없이 어둑하고, 등불에 뜬 돌가루만
	["광산속"] = {
		Brightness = 0, Ambient = RGB(166, 152, 128), Outdoor = RGB(166, 152, 128), Diffuse = 0,
		Density = 0.12, Offset = 0, Fog = RGB(56, 50, 42), Decay = RGB(38, 33, 27), Haze = 0, Glare = 0,
		Tint = RGB(255, 246, 230), Saturation = -0.06, Contrast = 0.02, Bloom = 0.6, Rays = 0, RaySpread = 0.5,
		Particles = {
			{ Where = "Air", Texture = SPARK, Color = RGB(226, 208, 170), Size = { 0.12, 0.08 }, Alpha = { 0.4, 0.8 }, Life = { 6, 10 }, Rate = 10, Speed = { 0.2, 0.8 }, Accel = Vector3.new(0, -0.06, 0), Spread = 180 },
		},
	},
	-- 광산 1F 마을 · 2F 정산층: 같은 공기, 낮등이 밝힌 만큼 환하다
	["광산마을"] = {
		Brightness = 0, Ambient = RGB(204, 187, 158), Outdoor = RGB(198, 181, 152), Diffuse = 0,
		Density = 0.12, Offset = 0, Fog = RGB(82, 73, 60), Decay = RGB(56, 49, 40), Haze = 0, Glare = 0,
		Tint = RGB(255, 246, 230), Saturation = -0.06, Contrast = 0, Bloom = 0.6, Rays = 0, RaySpread = 0.5,
		Particles = {
			{ Where = "Air", Texture = SPARK, Color = RGB(226, 208, 170), Size = { 0.12, 0.08 }, Alpha = { 0.4, 0.8 }, Life = { 6, 10 }, Rate = 10, Speed = { 0.2, 0.8 }, Accel = Vector3.new(0, -0.06, 0), Spread = 180 },
		},
	},
	-- 광산: 먼지 낀 누런 공기
	["광산"] = {
		Brightness = 2.4, Ambient = RGB(112, 103, 88), Outdoor = RGB(152, 139, 116),
		Density = 0.38, Offset = 0, Fog = RGB(202, 172, 126), Decay = RGB(130, 104, 70), Haze = 2.4, Glare = 0.3,
		Tint = RGB(252, 246, 228), Saturation = 0, Contrast = 0.18, Bloom = 0.9, Rays = 0.14, RaySpread = 0.8,
		Particles = {
			{ Where = "Air", Texture = SPARK, Color = RGB(214, 196, 150), Size = { 0.14, 0.1 }, Alpha = { 0.4, 0.8 }, Life = { 4, 7 }, Rate = 14, Speed = { 0.3, 1 }, Spread = 180 },
		},
	},
	-- 설원(마을 = 잔잔한 눈): 차갑고 푸른 안개, 천천히 내리는 눈. 마을에서 멀어지면 아래 STORM 으로 섞인다
	["설원"] = {
		Brightness = 3.0, Ambient = RGB(128, 142, 158), Outdoor = RGB(182, 200, 216),
		Density = 0.42, Offset = 0, Fog = RGB(238, 236, 230), Decay = RGB(186, 194, 208), Haze = 2.4, Glare = 0.6,
		Tint = RGB(236, 246, 255), Saturation = -0.1, Contrast = 0.14, Bloom = 1.25, Rays = 0.18, RaySpread = 0.8,
		-- 눈 텍스처는 크리에이터 상점 무료 눈 팩에서 찾은 것(2026-12-07 사용자 "재탕하지 말고 새로 효과 찾아서", "눈만 해서 넣어도 돼"):
		-- SNOW_SOFT 부드러운 눈송이(Snow Effect Emitter Pack), SNOW_CRYSTAL 육각 결정(Snow Maker But Better),
		-- SNOW_CLUMP 뭉친 눈(Snow Effects Winter Kit), SNOW_STREAK 바람에 날리는 눈 줄기(Blizzard Particle Effects)
		Particles = {
			-- 마을: 천천히 흔들리며 내리는 눈 + 가끔 눈앞을 지나는 결정
			{ Where = "Air", Texture = SNOW_SOFT, Color = RGB(255, 255, 255), Size = { 0.35, 0.3 }, Alpha = { 0.1, 0.3 }, Life = { 8, 12 }, Rate = 110, Speed = { 2, 3.5 }, Accel = Vector3.new(0.6, -0.4, 0.3), Spread = 25, Dir = Enum.NormalId.Bottom, Rot = { -40, 40 }, Blend = "Calm" },
			{ Where = "Air", Texture = SNOW_CRYSTAL, Color = RGB(255, 255, 255), Size = { 0.6, 0.5 }, Alpha = { 0.15, 0.4 }, Life = { 8, 12 }, Rate = 14, Speed = { 1.5, 3 }, Accel = Vector3.new(0.4, -0.3, 0.2), Spread = 30, Dir = Enum.NormalId.Bottom, Rot = { -60, 60 }, Blend = "Calm" },
			-- 눈보라: 바람(-X)을 따라 옆으로 쏟아지는 눈송이·눈 줄기·눈덩이, 땅을 쓸고 가는 눈 줄기
			{ Where = "Wind", Texture = SNOW_SOFT, Color = RGB(255, 255, 255), Size = { 0.5, 0.4 }, Alpha = { 0, 0.15 }, Life = { 1.2, 2 }, Rate = 1100, Speed = { 50, 80 }, Accel = Vector3.new(0, -8, 5), Spread = 10, Dir = Enum.NormalId.Left, Rot = { -200, 200 }, Blend = "Storm" },
			{ Where = "Wind", Texture = SNOW_STREAK, Color = RGB(250, 252, 255), Size = { 8, 12 }, Alpha = { 0.1, 0.4 }, Life = { 1, 1.8 }, Rate = 220, Speed = { 70, 100 }, Spread = 8, Dir = Enum.NormalId.Left, Angle = { -6, 6 }, Blend = "Storm" },
			{ Where = "Wind", Texture = SNOW_CLUMP, Color = RGB(255, 255, 255), Size = { 1.4, 1.1 }, Alpha = { 0.05, 0.3 }, Life = { 1, 1.8 }, Rate = 160, Speed = { 55, 85 }, Accel = Vector3.new(0, -6, 0), Spread = 14, Dir = Enum.NormalId.Left, Rot = { -300, 300 }, Blend = "Storm" },
			{ Where = "Ground", Texture = SNOW_STREAK, Color = RGB(250, 252, 255), Size = { 5, 10 }, Alpha = { 0.35, 0.7 }, Life = { 1.5, 2.5 }, Rate = 60, Speed = { 35, 55 }, Accel = Vector3.new(0, 0.5, 0), Spread = 5, Dir = Enum.NormalId.Left, Angle = { -4, 4 }, Blend = "Storm" },
			-- 멀리(FAR 네 판, 흐름 방향은 판이 정함): 흰 눈 줄기 장막 + 어두운 돌풍 띠 — 안개 앞에서 움직이는 명암으로 휘몰아침이 보이게
			{ Where = "Far", Texture = SNOW_STREAK, Color = RGB(240, 245, 252), Size = { 30, 50 }, Alpha = { 0, 0.12 }, Life = { 1.8, 2.8 }, Rate = 70, Speed = { 75, 115 }, Accel = Vector3.new(0, 3, 0), Spread = 12, Angle = { -14, 14 }, Rot = { -10, 10 }, Blend = "Storm" },
			{ Where = "Far", Texture = SNOW_STREAK, Color = RGB(150, 165, 188), Size = { 40, 64 }, Alpha = { 0.05, 0.25 }, Life = { 2, 3 }, Rate = 30, Speed = { 60, 90 }, Accel = Vector3.new(0, -2, 0), Spread = 16, Angle = { -20, 20 }, Rot = { -14, 14 }, Blend = "Storm" },
		},
	},
	-- 우주(칼리스토 2·3페이즈 — Combat/CallistoSpace 가 전투 칸 위의 그 사람 화면에만 덮는다): 하늘을 어두운 남색 연무로 가리고
	-- 빛을 낮춰 블렌더 별·성운이 뜨게. 스카이박스·Sky 는 건드리지 않는다(2026-11-01 사용자)
	["우주"] = {
		Brightness = 0.9, Ambient = RGB(46, 44, 78), Outdoor = RGB(60, 58, 104),
		-- 안개는 옅게: 멀리 깐 우주 사진 판(CallistoSpace 배경)과 블렌더 별이 안개에 묻혀 검게 보이지 않게
		Density = 0.06, Offset = 0, Fog = RGB(10, 9, 26), Decay = RGB(34, 22, 70), Haze = 0, Glare = 0,
		Tint = RGB(214, 214, 255), Saturation = 0.1, Contrast = 0.2, Bloom = 1.6, Rays = 0, RaySpread = 0.5,
		Particles = {},
	},
	-- 바다: 맑고 멀리 푸른 연무
	["바다"] = {
		Brightness = 2.9, Ambient = RGB(116, 128, 132), Outdoor = RGB(150, 166, 172),
		Density = 0.32, Offset = 0, Fog = RGB(188, 214, 224), Decay = RGB(120, 162, 186), Haze = 1.8, Glare = 0.55,
		Tint = RGB(248, 252, 255), Saturation = 0.1, Contrast = 0.12, Bloom = 0.9, Rays = 0.16, RaySpread = 0.9,
		Particles = {},
	},
}
-- 설원 눈보라 끝(b = 1): 짙은 흰 안개로 멀리가 안 보이고, 해가 가려 빛이 퍼지며 색이 빠진다
local STORM = {
	Brightness = 2.2, Ambient = RGB(158, 168, 182), Outdoor = RGB(176, 188, 204),
	Density = 0.5, Offset = 0, Fog = RGB(222, 230, 240), Decay = RGB(196, 206, 222), Haze = 7, Glare = 0, -- 2026-12-07: 짙기 0.74→0.5(가까이 덜 가림), 아지랑이 4→7(멀리 더 짙게)
	Tint = RGB(230, 238, 248), Saturation = -0.35, Contrast = -0.05, Bloom = 0.6, Rays = 0, RaySpread = 0.8,
}

local STORM_CLOUDS = { Cover = 0.95, Density = 0.85, Color = RGB(196, 204, 214) }
-- 눈보라 거리 블러(Lighting.DOF): 가까이(캐릭터)는 또렷, 멀수록 약하게 흐림 — 사용자 "블러 효과는 약하게"(2026-12-07)
local STORM_DOF = { FarIntensity = 0.3, FocusDistance = 26, InFocusRadius = 30 }
-- 멀리 휘몰아치는 눈보라(2026-12-07 사용자 "멀리로 갈수록 엄청 심하게 휘몰아쳐서 시야가 가려지게"): 카메라에서 FAR_IN..FAR_OUT 떨어진 네 판.
-- 흐름이 판마다 돌아가며 이어져(북 -X → 서 +Z → 남 +X → 동 -Z) 둘레를 감아 돈다. 판을 보면 늘 화면 가로로 지나가고 카메라로는 오지 않는다
local FAR_IN, FAR_OUT, FAR_H = 35, 100, 60
local FAR_MID, FAR_T = (FAR_IN + FAR_OUT) / 2, FAR_OUT - FAR_IN
local FAR = {
	{ Offset = Vector3.new(0, 10, -FAR_MID), Size = Vector3.new(2 * FAR_OUT, FAR_H, FAR_T), Dir = Enum.NormalId.Left },
	{ Offset = Vector3.new(-FAR_MID, 10, 0), Size = Vector3.new(FAR_T, FAR_H, 2 * FAR_IN), Dir = Enum.NormalId.Back },
	{ Offset = Vector3.new(0, 10, FAR_MID), Size = Vector3.new(2 * FAR_OUT, FAR_H, FAR_T), Dir = Enum.NormalId.Right },
	{ Offset = Vector3.new(FAR_MID, 10, 0), Size = Vector3.new(FAR_T, FAR_H, 2 * FAR_IN), Dir = Enum.NormalId.Front },
}

RegionAtmosphere.MOOD = MOOD
RegionAtmosphere.STORM = STORM
RegionAtmosphere.STORM_CLOUDS = STORM_CLOUDS
RegionAtmosphere.STORM_DOF = STORM_DOF
RegionAtmosphere.FAR = FAR

-- 이 자리의 눈보라 세기 0(마을·설원 밖) ~ 1(마을에서 STORM_R 밖). 대륙 좌표를 받아 옛 좌표로 바꿔 잰다. 설원을 벗어나면 STORM_OUT 에 걸쳐 잦아든다
function RegionAtmosphere.StormAt(wx: number, wz: number): number
	local name, x, z, gap = Continent.Locate(wx, wz)
	if name ~= "설원" then
		return 0
	end
	if gap > 0 then
		return math.clamp(1 - gap / STORM_OUT, 0, 1)
	end
	local t = math.clamp((math.sqrt((x - TOWN_X) ^ 2 + (z - TOWN_Z) ^ 2) - CALM_R) / (STORM_R - CALM_R), 0, 1)
	return t * t * (3 - 2 * t)
end

-- 지열지대 지하 방·굴(x0, x1, z0, z1, 이 높이 아래). 바다 층(-36) 아래는 자리를 안 가리고 지하
local GEO_UNDER = {
	{ -1048, -752, -3298, -3082, 54 }, -- 가 식은 대장간
	{ -768, -704, -3340, -3228, 66 }, -- 신전 계단(아랫도막)
	{ -1252, -1040, -3500, -3180, 58 }, -- 채석장 광차 굴
	{ -932, -868, -3090, -3024, 54 }, -- 사슬 수직굴
	{ -1240, -1220, -5008, -4652, 97 }, -- 큰산 굴뚝 굴
	{ -1290, -1170, -4652, -4622, 97 }, -- 큰산 굴뚝 방
}

-- 광산 산 속(x0, x1, z0, z1, 아래, 위) = tools/mine_plan_draw.py 의 MOUNT. 선반은 덩어리 밖이라 바깥이다
local MINE = {
	{ 2720, 3280, -3240, -2800, 8, 108 }, -- 1F
	{ 2764, 3240, -3216, -2828, 108, 176 }, -- 2F
	{ 2764, 3210, -3200, -2856, 176, 217 }, -- 3F 아래
	{ 2789, 3210, -3200, -2856, 217, 238 }, -- 3F 위
	{ 2789, 3210, -3184, -2880, 238, 268 }, -- 4F 아래
	{ 2820, 3210, -3184, -2880, 268, 294 }, -- 4F 위
	{ 2820, 3210, -3176, -2904, 294, 315 }, -- 5F 아래
	{ 2853, 3210, -3176, -2904, 315, 346 }, -- 5F 위
	{ 2853, 3184, -3168, -2928, 346, 402 }, -- 6F
	{ 2853, 3184, -3160, -2952, 402, 468 }, -- 7F
	{ 2937, 3184, -3130, -2984, 468, 524 }, -- 8F
	{ 2720, 3280, -3240, -2800, -460, 8 }, -- 지하
	{ 3280, 3314, -3240, -2800, -460, -30 }, -- 지하 동쪽
}
local function inMine(x: number, y: number, z: number): boolean
	if x > 3216 and z > -3000 and y > 6 and y < 108 then -- 승강기 마당은 하늘이 보인다
		return false
	end
	for _, b in MINE do
		if x > b[1] and x < b[2] and z > b[3] and z < b[4] and y > b[5] and y < b[6] then
			return true
		end
	end
	return false
end

-- 제니스 신전 밑 던전(tools/canyon_dungeon.py): 유적 바닥(−150)보다 아래
local function inZenithUnder(x: number, y: number, z: number): boolean
	return y < -160 and x > 3100 and x < 3580 and z > -560 and z < -140
end

local function inGeoUnder(x: number, y: number, z: number): boolean
	if x < -2440 or x > -400 or z < -5220 or z > -2000 then
		return false
	end
	if y < -36 then
		return true
	end
	for _, b in GEO_UNDER do
		if x >= b[1] and x <= b[2] and z >= b[3] and z <= b[4] and y < b[5] then
			return true
		end
	end
	return false
end

-- 설원 동굴(대륙 좌표 x0, x1, z0, z1, 단계). 방 표 = tools/frost_build.py ROOMS. 벼랑 안쪽이라 이 높이(90~292)에 바깥은 없다
local FROST = {
	{ -2600, -1860, -2552, -2374, "설원갱도" },
	{ -1094, -590, -2810, -2670, "설원갱도" },
	{ -592, -388, -2958, -2558, "설원갱도" },
	{ -1906, -1654, -2456, -1994, "설원얼음" }, -- 폭포 내리막 · 검은 공동
	{ -1666, -586, -2296, -2054, "설원얼음" }, -- 긴 굴
	{ -596, -394, -2558, -2220, "설원얼음" }, -- 입구1 아래
	{ -3164, -1744, -2196, -1688, "설원얼음" }, -- 얼음 굴 · 케이브
	{ -388, 148, -2844, -2424, "설원얼음" }, -- 비밀벽 너머
}
-- 비스듬한 갱도 굴 셋(가운데 x, 아래 끝 z): 굴 안(천장 밑)만
local ADIT = { { -2515, -2546, 180 }, { -1009, -2804, 250 }, { -487, -2952, 250 } }
local function inFrost(x: number, y: number, z: number): string?
	if y < 90 or y > 368 then
		return nil
	end
	for _, b in FROST do
		if y < 292 and x > b[1] and x < b[2] and z > b[3] and z < b[4] then
			return b[5]
		end
	end
	for _, a in ADIT do
		local up = a[2] - z
		if math.abs(x - a[1]) < 8 and up >= 0 and up < a[3] and y > 248 and y < 262 + math.max(0, up - 14) / 2 then
			return "설원갱도"
		end
	end
	return nil
end

-- 이 자리(대륙 좌표)의 지역 이름(바다 = 어디에도 안 듦). y 를 주면 지하도 가린다. 아래 네모들은 모두 옛(섬) 좌표
function RegionAtmosphere.RegionAt(wx: number, wz: number, y: number?): string
	local region, x, z, gap, lift = Continent.Locate(wx, wz)
	if y and y < -1100 then -- 이만큼 깊은 곳은 수렁뿐이다. 미로와 관측실은 대륙에서 화산·이어 주는 땅 밑까지 뻗는다
		return if y < -1900 then "심연가" else "늪지하"
	end
	local cave = y and inFrost(wx, y, wz)
	if cave then
		return cave
	end
	if gap > 0 then -- 이어 주는 땅은 가까운 지역 분위기를 따른다. 땅속 방은 지역 네모 안에만 있다
		return if gap > SEA_GAP then "바다" else region
	end
	y = y and y - lift -- 아래 높이는 모두 지역을 들어 올리기 전 것
	if y and y < -20 and x > 1380 and x < 4040 and z > 860 and z < 1580 then -- 수렁(tools/mire_deep.py)
		return if y < -1900 then "심연가" else "늪지하"
	end
	if y and inGeoUnder(x, y, z) then
		return "지열지하"
	end
	if y and inMine(x, y, z) then
		return if y > 6 then "광산마을" else "광산속" -- 산 속 여덟 층은 지하보다 밝다(등만으로는 큰 방이 안 밝아진다)
	end
	if y and y < -108 and y > -146 and x > -90 and x < 273 and z > 98 and z < 290 then -- 절화 표본고(tools/plain_pit.py vault)
		return "광산속"
	end
	if y and y < 4 and y > -40 and x > -2326 and x < -2074 and z > 174 and z < 356 then -- 숲 맥동 지하(tools/wood_dress.py pulse)
		return "늪지하"
	end
	if y and y > 20 and y < 136 and x > -2050 and x < -1810 and z > 2592 and z < 2930 then -- 솔르헨 동굴 도서관(tools/wood_cave.py)
		return "광산마을"
	end
	if y and inZenithUnder(x, y, z) then
		return "사막지하"
	end
	return region
end

local function range(v: { number }): NumberRange
	return NumberRange.new(v[1], v[2] or v[1])
end

local function makeEmitter(spec: Particle, parent: BasePart, dir: Enum.NormalId?): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Texture = spec.Texture
	e.Color = ColorSequence.new(spec.Color)
	e.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, spec.Size[1]),
		NumberSequenceKeypoint.new(1, spec.Size[2] or spec.Size[1]),
	})
	e.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.2, spec.Alpha[1]),
		NumberSequenceKeypoint.new(0.8, spec.Alpha[2] or spec.Alpha[1]),
		NumberSequenceKeypoint.new(1, 1),
	})
	e.Lifetime = range(spec.Life)
	e.Speed = range(spec.Speed)
	e.Acceleration = spec.Accel or Vector3.zero
	e.SpreadAngle = Vector2.new(spec.Spread or 180, spec.Spread or 180)
	e.LightEmission = spec.Light or 0
	e.LightInfluence = if (spec.Light or 0) > 0.5 then 0 else 1
	e.RotSpeed = range(spec.Rot or { 0, 0 })
	e.Rotation = range(spec.Angle or { 0, 360 })
	e.EmissionDirection = dir or spec.Dir or Enum.NormalId.Top
	e.Shape = Enum.ParticleEmitterShape.Box
	e.ShapeInOut = Enum.ParticleEmitterShapeInOut.Outward
	e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	e.Rate = 0
	e.Parent = parent
	return e
end
RegionAtmosphere.MakeEmitter = makeEmitter -- 편집 모드 미리보기(tools/swamp/_stormpreview.luau)도 같은 입자로

local function anchorPart(name: string, size: Vector3): BasePart
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Transparency = 1
	p.Size = size
	p.Parent = workspace.CurrentCamera
	return p
end

-- 지역 대신 덮어 쓸 분위기(예: "우주" — 칼리스토 2·3페이즈 전투 칸 위). nil 이면 지역대로 돌아간다
local override: string? = nil
local applyNow: ((string) -> ())? = nil
function RegionAtmosphere.SetOverride(name: string?)
	override = name
	if applyNow then
		applyNow(name or "")
	end
end

function RegionAtmosphere.Start()
	-- 옛 스튜디오 전용 스크립트가 켜져 있으면 둘이 다투므로 여기서 멈추게 한다(대개 편집 모드에서 이미 꺼 둠)
	local old = Players.LocalPlayer:FindFirstChild("PlayerScripts") and Players.LocalPlayer.PlayerScripts:FindFirstChild("BiomeAtmosphere")
	if old and old:IsA("LocalScript") then
		old.Enabled = false
	end

	local atmo = Lighting:FindFirstChildOfClass("Atmosphere")
	if not atmo then
		atmo = Instance.new("Atmosphere")
		atmo.Parent = Lighting
	end
	local grade = Lighting:FindFirstChild("Grade") or Lighting:FindFirstChildOfClass("ColorCorrectionEffect")
	local bloom = Lighting:FindFirstChild("Bloom") or Lighting:FindFirstChildOfClass("BloomEffect")
	local rays = Lighting:FindFirstChildOfClass("SunRaysEffect")

	local air = anchorPart("RegionAir", Vector3.new(140, 60, 140))
	local ground = anchorPart("RegionGround", Vector3.new(160, 4, 160))
	local wind = anchorPart("RegionWind", Vector3.new(80, 40, 80))
	local boxes = { Air = air, Ground = ground, Wind = wind }
	local far = {}
	for i, f in FAR do
		far[i] = anchorPart("RegionFar" .. i, f.Size)
	end
	local dof = Lighting:FindFirstChildOfClass("DepthOfFieldEffect")
	local dof0 = dof and { FarIntensity = dof.FarIntensity, FocusDistance = dof.FocusDistance, InFocusRadius = dof.InFocusRadius }
	-- 눈보라 하늘: 구름이 하늘을 덮는다(지형 구름이 없으면 덮개 0 으로 하나 만들어 둔다 — 눈보라 밖에선 보이지 않음)
	local clouds = workspace.Terrain:FindFirstChildOfClass("Clouds")
	if not clouds then
		clouds = Instance.new("Clouds")
		clouds.Cover = 0
		clouds.Parent = workspace.Terrain
	end
	local cloud0 = { Cover = clouds.Cover, Density = clouds.Density, Color = clouds.Color }
	-- 지역마다 입자를 한 벌씩 만들어 두고 Rate 만 올리고 내린다
	local emitters: { [string]: { { Emitter: ParticleEmitter, Rate: number, Blend: string? } } } = {}
	for name, mood in MOOD do
		local list = {}
		for _, spec in mood.Particles do
			if spec.Where == "Far" then
				for i, f in FAR do
					table.insert(list, { Emitter = makeEmitter(spec, far[i], f.Dir), Rate = spec.Rate, Blend = spec.Blend })
				end
			else
				table.insert(list, { Emitter = makeEmitter(spec, boxes[spec.Where]), Rate = spec.Rate, Blend = spec.Blend })
			end
		end
		emitters[name] = list
	end

	local slow = TweenInfo.new(2.5, Enum.EasingStyle.Quad, Enum.EasingDirection.Out) -- 지역이 바뀔 때
	local fast = TweenInfo.new(0.6, Enum.EasingStyle.Linear) -- 설원 안에서 눈보라 세기만 바뀔 때(0.5초마다)
	local current: string? = nil
	local curStorm, curIndoors = 0, false
	-- b = 눈보라 세기(설원만), indoors = 건물 안(입자를 모두 끈다)
	local function apply(name: string, b: number, indoors: boolean, info: TweenInfo)
		local m: any = MOOD[name]
		if not m then
			return
		end
		if b > 0 then
			local mixed = table.clone(m)
			for k, v in STORM do
				mixed[k] = if typeof(v) == "Color3" then m[k]:Lerp(v, b) else m[k] + (v - m[k]) * b
			end
			m = mixed
		end
		TweenService:Create(Lighting, info, { Brightness = m.Brightness, Ambient = m.Ambient, OutdoorAmbient = m.Outdoor, EnvironmentDiffuseScale = m.Diffuse or DIFFUSE }):Play()
		TweenService:Create(atmo, info, { Density = m.Density, Offset = m.Offset, Color = m.Fog, Decay = m.Decay, Haze = m.Haze, Glare = m.Glare }):Play()
		if grade and grade:IsA("ColorCorrectionEffect") then
			TweenService:Create(grade, info, { TintColor = m.Tint, Saturation = m.Saturation, Contrast = m.Contrast }):Play()
		end
		if bloom and bloom:IsA("BloomEffect") then
			TweenService:Create(bloom, info, { Intensity = m.Bloom }):Play()
		end
		if rays then
			TweenService:Create(rays, info, { Intensity = m.Rays, Spread = m.RaySpread }):Play()
		end
		TweenService:Create(clouds, info, {
			Cover = cloud0.Cover + (STORM_CLOUDS.Cover - cloud0.Cover) * b,
			Density = cloud0.Density + (STORM_CLOUDS.Density - cloud0.Density) * b,
			Color = cloud0.Color:Lerp(STORM_CLOUDS.Color, b),
		}):Play()
		if dof and dof0 then
			local goal = {}
			for k, v in STORM_DOF do
				goal[k] = dof0[k] + (v - dof0[k]) * b
			end
			TweenService:Create(dof, info, goal):Play()
		end
		for region, list in emitters do
			for _, item in list do
				local w = if region ~= name or indoors then 0 elseif item.Blend == "Calm" then 1 - b elseif item.Blend == "Storm" then b else 1
				TweenService:Create(item.Emitter, info, { Rate = item.Rate * w }):Play()
			end
		end
	end

	-- 덮어 쓰기가 바뀌면 다음 판정을 기다리지 않고 곧바로(풀면 지역 판정이 다시 고른다)
	applyNow = function(name: string)
		if name ~= "" then
			current, curStorm = name, 0
			apply(name, 0, curIndoors, slow)
		else
			current = nil
		end
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.IgnoreWater = false
	local groundY = 0
	local lastRay = 0
	local abyss: Instance? = nil -- 뒤집힌 대륙(tools/abyss_flip.py): 깊이 내려갔을 때만 이 화면에 둔다. 땅 위에서는 그릴 까닭이 없다
	RunService.RenderStepped:Connect(function()
		local camera = workspace.CurrentCamera
		if not camera then
			return
		end
		local pos = camera.CFrame.Position
		air.CFrame = CFrame.new(pos + Vector3.new(0, 6, 0))
		wind.CFrame = CFrame.new(pos + Vector3.new(36, 4, 0))
		for i, f in FAR do
			far[i].CFrame = CFrame.new(pos + f.Offset)
		end
		local now = os.clock()
		if now - lastRay > 0.5 then
			lastRay = now
			params.FilterDescendantsInstances = { camera, Players.LocalPlayer.Character :: any }
			local hit = workspace:Raycast(pos, Vector3.new(0, -300, 0), params)
			groundY = if hit then hit.Position.Y else pos.Y - 20
			local character = Players.LocalPlayer.Character
			local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
			local at = if root then root.Position else pos
			local surface = workspace:FindFirstChild("Surface")
			abyss = abyss or (surface and surface:FindFirstChild("심연"))
			if abyss then
				local home = if pos.Y < -900 then surface else nil
				if abyss.Parent ~= home then
					abyss.Parent = home
				end
			end
			local name = override or RegionAtmosphere.RegionAt(at.X, at.Z, at.Y)
			local indoors = Players.LocalPlayer:GetAttribute("Indoors") ~= nil
			local b = if override or indoors or name ~= "설원" then 0 else RegionAtmosphere.StormAt(at.X, at.Z)
			if name ~= current then
				current, curStorm, curIndoors = name, b, indoors
				apply(name, b, indoors, slow)
			elseif indoors ~= curIndoors or math.abs(b - curStorm) > 0.02 or (b ~= curStorm and (b == 0 or b == 1)) then
				curStorm, curIndoors = b, indoors
				apply(name, b, indoors, fast)
			end
		end
		ground.CFrame = CFrame.new(pos.X, groundY + 3, pos.Z)
	end)
end

return RegionAtmosphere
