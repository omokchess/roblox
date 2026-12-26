--!strict
--[[
	Fx/Mob — 새 몹 넷(프레쉬룸·올드룸·덩굴늑대·얼굴없는 개구리)의 이펙트. (2026-12-20)
	양식: 맵과 같은 단색 각진 조각, 몹마다 색 둘(포자 = 흐린 노랑·크림, 덩굴 = 초록 둘, 진흙 = 회갈색 둘).
	화면 흔들림은 바닥을 치는 둘(SlamGround · PounceGround)에만.
	Hit 사건의 이펙트는 맞은 아군마다 불린다 → 바닥 고리처럼 한 번만 나올 것은 같은 때의 Fx 사건으로 따로 둔다.
]]
local Common = require(script.Parent.Common)
local c = Common.c

local SPORE = { c(222, 204, 128), c(240, 228, 200) }
local VINE = { c(72, 104, 52), c(124, 158, 72) }
local MUD = { c(70, 70, 53), c(104, 100, 74) }
local SAND = { c(222, 194, 140), c(190, 160, 110) }
local STONE = { c(164, 138, 104), c(132, 108, 82) }
local TOOTH = c(244, 240, 226)
local MATTE = Enum.Material.SmoothPlastic
local UP = Vector3.yAxis

local Fx = {}

-- 시전자 발밑에서 앞 forward · 오른쪽 right 만큼, 높이 up
local function from(ctx: any, right: number, up: number, forward: number): Vector3
	local f = ctx.Forward
	local p = ctx.Root.Position
	return Vector3.new(p.X, ctx.Ground + up, p.Z) + f * forward + f:Cross(UP) * right
end

-- 떠도는 포자 덩이: 거의 안 떨어지고 천천히 퍼진다
local function spores(ctx: any, at: Vector3, count: number, speed: number, size: number, life: number?)
	ctx.Vfx.Burst(
		at,
		{ Count = count, Colors = SPORE, Size = size, Speed = speed, Gravity = 5, Life = life or 0.9, Material = MATTE }
	)
end

-- 튀는 조각(잎·진흙·흙): 바로 떨어진다
local function chips(
	ctx: any,
	at: Vector3,
	dir: Vector3,
	colors: { Color3 },
	count: number,
	speed: number,
	size: number
)
	ctx.Vfx.Burst(at, {
		Count = count,
		Colors = colors,
		Size = size,
		Speed = speed,
		Dir = dir,
		Spread = 55,
		Gravity = 55,
		Life = 0.6,
		Material = MATTE,
	})
end

local function groundRing(ctx: any, at: Vector3, r0: number, r1: number, color: Color3, life: number, width: number)
	ctx.Vfx.Ring(
		CFrame.new(at.X, ctx.Ground + 0.14, at.Z),
		{ R0 = r0, R1 = r1, Color = color, Life = life, Width = width, Height = 0.12, Segments = 12 }
	)
end

-- 덩이 하나를 던진다
local function lob(
	ctx: any,
	a: Vector3,
	b: Vector3,
	size: number,
	color: Color3,
	time: number,
	arc: number,
	done: ((Vector3) -> ())?,
	trail: Color3?
)
	ctx.Vfx.Projectile(a, b, {
		Time = time,
		Arc = arc,
		Spin = 1,
		TrailColor = trail,
		OnArrive = done,
		Build = function()
			return ctx.Vfx.Part(Vector3.new(size, size * 0.8, size * 1.2), CFrame.new(a), color, MATTE)
		end,
	})
end

-- a → b 로 휙 지나가는 가는 획
local function streak(ctx: any, a: Vector3, b: Vector3, width: number, color: Color3, time: number)
	ctx.Vfx.Projectile(a, b, {
		Time = time,
		Build = function()
			return ctx.Vfx.Part(Vector3.new(width, width, (b - a).Magnitude * 0.7), CFrame.lookAt(a, b), color, MATTE)
		end,
	})
end

--=== 포자(프레쉬룸·올드룸) ===--

-- 톡: 대상 앞에 조금
function Fx.SporeTap(ctx: any)
	spores(ctx, ctx.Target - ctx.Forward * 0.9 - UP, 5, 5, 0.28, 0.5)
end

-- 퍽: 맞은 자리에서 포자가 뭉게뭉게
function Fx.SporePuff(ctx: any, _ev: any, at: Vector3?)
	local p = (at or ctx.Target) - ctx.Forward * 0.8 - UP
	spores(ctx, p, 12, 7, 0.75)
	spores(ctx, p, 8, 12, 0.35, 0.6)
	ctx.Vfx.Ring(
		CFrame.lookAt(p, p + ctx.Forward),
		{ R0 = 0.5, R1 = 2.8, Color = SPORE[2], Life = 0.3, Width = 0.35, Facing = true, Segments = 10 }
	)
end

-- 제 갓에서 흘러내리는 포자
function Fx.SporeShed(ctx: any, ev: any)
	local h = ev.h or 3
	for i = 1, 4 do
		local a = i * 1.57 + 0.5
		spores(ctx, from(ctx, math.cos(a) * h * 0.45, h, math.sin(a) * h * 0.45), 2, 3, 0.3, 0.7)
	end
end

-- 자라기: 몸이 바뀌는 순간을 포자 덩이가 가린다
function Fx.SporeGrow(ctx: any)
	local p = from(ctx, 0, 2.6, 0)
	spores(ctx, p, 22, 9, 1.3, 0.8)
	spores(ctx, p, 12, 18, 0.5, 0.7)
	groundRing(ctx, p, 1, 5.5, SPORE[1], 0.5, 0.6)
	ctx.Vfx.Flash(p, { Color = SPORE[2], Size = 9, Life = 0.2 })
end

-- 쓰러짐: 바닥에 풀썩(ev.s = 크기, ev.z = 쓰러진 쪽, 앞 +)
function Fx.SporeFall(ctx: any, ev: any)
	local k = ev.s or 1
	local p = from(ctx, 0, 0.4, ev.z or -2.6)
	spores(ctx, p, 14, 8 * k, 0.45 * k, 0.9)
	groundRing(ctx, p, 0.8, 3 * k, SPORE[1], 0.4, 0.4)
end

-- 올드룸 주먹 짚기·발 구르기
function Fx.HeavyStep(ctx: any, ev: any)
	local p = from(ctx, ev.x or 0, 0.2, 1.4)
	groundRing(ctx, p, 0.8, 2.8, SPORE[1], 0.3, 0.35)
	chips(ctx, p, UP, SPORE, 5, 9, 0.3)
end

-- 두 주먹이 바닥을 찍은 자리: 고리 둘 + 튀는 조각 + 포자
function Fx.SlamGround(ctx: any)
	local p = from(ctx, 0, 0.3, 3.4)
	groundRing(ctx, p, 1, 7.5, SPORE[1], 0.4, 0.9)
	groundRing(ctx, p, 0.5, 5, SPORE[2], 0.5, 0.5)
	chips(ctx, p, UP, SPORE, 14, 24, 0.6)
	spores(ctx, p + UP * 0.6, 12, 10, 0.9, 1)
	ctx.Vfx.Shake(0.4, 0.28)
end

-- 휩쓸기: 앞 열을 오른쪽 → 왼쪽으로 쓸고 가는 포자 띠
function Fx.SweepTrail(ctx: any)
	local f = ctx.Forward
	local right = f:Cross(UP)
	local mid = Vector3.new(ctx.Root.Position.X, ctx.Ground, ctx.Root.Position.Z) + f * 3.6
	for i = 0, 4 do
		local reach, h = 5 + i, 1 + i * 0.55
		lob(
			ctx,
			mid + right * reach + UP * h,
			mid - right * reach + UP * h,
			1.1 - i * 0.12,
			SPORE[i % 2 + 1],
			0.14 + i * 0.02,
			0,
			function(p)
				spores(ctx, p, 4, 8, 0.5, 0.7)
			end,
			SPORE[2]
		)
	end
	for x = -6, 6, 4 do
		chips(ctx, mid + right * x + UP * 0.3, UP - right * 0.8, SPORE, 4, 14, 0.4)
	end
end

-- 포자 구름: 갓에서 덩이들이 포물선으로 아군 판 전체에 흩어진다(도착 = Hit, 0.45초)
function Fx.SporeCloud(ctx: any)
	local cap = from(ctx, 0, 5.4, 0.4)
	spores(ctx, cap, 18, 14, 0.9, 1)
	groundRing(ctx, cap, 1.5, 6, SPORE[1], 0.45, 0.5)
	local spots = {}
	if ctx.AllyTiles then
		for i, tile in ctx.AllyTiles do
			if i % 2 == 1 then
				table.insert(spots, tile.Position)
			end
		end
	else
		for row = 0, 2 do
			for lane = -1, 1 do
				table.insert(spots, from(ctx, lane * 6, 0.4, 14 + row * 6))
			end
		end
	end
	for i, spot in spots do
		lob(ctx, cap, spot + UP * 1.5, 0.8 + (i % 3) * 0.25, SPORE[i % 2 + 1], 0.45, 3 + i % 3, function(p)
			spores(ctx, p, 6, 6, 0.6, 1)
		end)
	end
end

--=== 덩굴(덩굴늑대) ===--

-- 덩굴이 꿈틀: 어깨에서 잎 몇 장
function Fx.VineRustle(ctx: any)
	chips(ctx, from(ctx, 0.6, 5, -0.6), UP, VINE, 3, 8, 0.28)
	chips(ctx, from(ctx, -0.6, 5, -0.6), UP, VINE, 3, 8, 0.28)
end

-- 채찍: 맞은 자리에 X 자 획 둘 + 잎
function Fx.VineCross(ctx: any, _ev: any, at: Vector3?)
	local p = (at or ctx.Target) - ctx.Forward * 0.9 - UP
	local right = ctx.Forward:Cross(UP)
	streak(ctx, p + right * 2.6 + UP * 2.2, p - right * 2.6 - UP * 2.2, 0.3, VINE[2], 0.12)
	streak(ctx, p - right * 2.6 + UP * 2.2, p + right * 2.6 - UP * 2.2, 0.3, VINE[2], 0.12)
	chips(ctx, p, ctx.Forward + UP * 0.7, VINE, 14, 24, 0.42)
end

-- 물기: 흰 이빨 자국이 위아래에서 딱 맞물린다 + 잎 조각
function Fx.BiteMark(ctx: any, _ev: any, at: Vector3?)
	local p = (at or ctx.Target) - ctx.Forward * 1.1 - UP * 1.4
	local right = ctx.Forward:Cross(UP)
	for i = -2, 2 do
		for _, side in { 1, -1 } do
			local x = right * ((i + (if side < 0 then 0.5 else 0)) * 0.5)
			local bend = UP * (side * (0.3 - math.abs(i) * 0.08))
			ctx.Vfx.Projectile(p + x + bend + UP * (side * 1.5), p + x + bend, {
				Time = 0.16,
				Build = function()
					return ctx.Vfx.Part(
						Vector3.new(0.22, 0.22, 0.75 - math.abs(i) * 0.12),
						CFrame.new(p),
						TOOTH,
						Enum.Material.Neon
					)
				end,
			})
		end
	end
	ctx.Vfx.Flash(p, { Color = TOOTH, Size = 4, Life = 0.12 })
	chips(ctx, p, UP, VINE, 10, 16, 0.36)
end

-- 물고 흔들 때마다 잎이 떨어진다(ev.x = 흔드는 쪽)
function Fx.LeafShake(ctx: any, ev: any)
	chips(ctx, from(ctx, 0, 2.4, 3), ctx.Forward:Cross(UP) * (ev.x or 1) + UP * 0.5, VINE, 5, 12, 0.3)
end

-- 하울링: 팔각 소리 고리가 아군 쪽으로 날아간다(세 번, 뒤의 것일수록 크다 — ev.r, 도착 ev.d 초)
function Fx.HowlRing(ctx: any, ev: any)
	local r = ev.r or 1.6
	local mouth = from(ctx, 0, 4.4, 2.6)
	local goal = from(ctx, 0, 3, 17)
	local len = 2 * r * math.tan(math.pi / 8)
	ctx.Vfx.Projectile(mouth, goal, {
		Time = ev.d or 0.6,
		Build = function()
			local ring = Instance.new("Model")
			for i = 1, 8 do
				local a = i * math.pi / 4
				local bar = ctx.Vfx.Part(
					Vector3.new(len, 0.28, 0.28),
					CFrame.Angles(0, 0, a) * CFrame.new(0, r, 0),
					VINE[2],
					Enum.Material.Neon
				)
				bar.Parent = ring
			end
			local pivot = ctx.Vfx.Part(Vector3.new(0.2, 0.2, 0.2), CFrame.new(), VINE[2])
			pivot.Transparency = 1
			pivot.Parent = ring
			ring.PrimaryPart = pivot
			return ring
		end,
	})
end

function Fx.HowlHit(ctx: any, _ev: any, at: Vector3?)
	local p = at or ctx.Target
	ctx.Vfx.Ring(
		CFrame.lookAt(p, p + ctx.Forward),
		{ R0 = 1, R1 = 2.6, Color = VINE[2], Life = 0.35, Width = 0.25, Facing = true, Segments = 8 }
	)
	chips(ctx, p, ctx.Forward, VINE, 5, 12, 0.3)
end

-- 쓰러짐: 덩굴이 풀리며 잎이 흩어진다
function Fx.VineFall(ctx: any)
	local p = from(ctx, -1.5, 1, 0)
	chips(ctx, p, UP, VINE, 18, 16, 0.4)
	groundRing(ctx, p, 1, 3.6, VINE[1], 0.4, 0.4)
end

--=== 진흙(얼굴없는 개구리) ===--

-- 튀어 오르기·내려앉기
function Fx.MudHop(ctx: any)
	local p = from(ctx, 0, 0.3, -0.4)
	groundRing(ctx, p, 1.4, 3.6, MUD[2], 0.3, 0.4)
	chips(ctx, p, UP, MUD, 8, 14, 0.4)
end

-- 덮치기가 바닥까지 눌러 찍은 자리
function Fx.PounceGround(ctx: any)
	local p = Vector3.new(ctx.Target.X, ctx.Ground, ctx.Target.Z) - ctx.Forward * 0.8
	groundRing(ctx, p, 1.5, 6.5, MUD[2], 0.4, 0.8)
	groundRing(ctx, p, 1, 4.4, MUD[1], 0.5, 0.6)
	ctx.Vfx.Shake(0.4, 0.28)
end

-- 철퍽: 맞은 자리에서 진흙이 사방으로
function Fx.MudSplash(ctx: any, _ev: any, at: Vector3?)
	local p = (at or ctx.Target) - ctx.Forward * 0.7 - UP
	chips(ctx, p, UP - ctx.Forward * 0.4, MUD, 12, 20, 0.6)
	chips(ctx, p, -ctx.Forward, MUD, 8, 12, 0.35)
	ctx.Vfx.Ring(
		CFrame.lookAt(p, p + ctx.Forward),
		{ R0 = 0.6, R1 = 2.6, Color = MUD[2], Life = 0.28, Width = 0.5, Facing = true, Segments = 10 }
	)
end

-- 뱉기: 얼굴 진흙 한 덩이와 뒤따르는 조각 둘(도착 = Hit, 0.3초)
function Fx.MudSpit(ctx: any)
	local mouth = from(ctx, 0, 2.2, 2.8)
	lob(ctx, mouth, ctx.Target - UP * 0.8, 1.25, MUD[1], 0.3, 0.8, nil, MUD[2])
	lob(ctx, mouth + UP * 0.5, ctx.Target, 0.55, MUD[2], 0.34, 1.6)
	lob(ctx, mouth - UP * 0.4, ctx.Target - UP * 1.6, 0.6, MUD[2], 0.36, 0.5)
	chips(ctx, mouth, ctx.Forward, MUD, 8, 16, 0.4)
end

-- 앞발로 바닥 치기(ev.x = 어느 발: 오른쪽 +)
function Fx.MudSlap(ctx: any, ev: any)
	local p = from(ctx, (ev.x or 1) * 1.8, 0.2, 1.5)
	groundRing(ctx, p, 0.4, 2, MUD[2], 0.25, 0.4)
	chips(ctx, p, UP, MUD, 7, 15, 0.4)
end

-- 웅덩이 두 자리: 대상이 둘이면 그 자리, 아니면 대상(없으면 앞 전열) 양옆
local function pools(ctx: any): { Vector3 }
	if #ctx.Targets >= 2 then
		return { ctx.Targets[1], ctx.Targets[2] }
	end
	local mid = ctx.Targets[1] or from(ctx, 0, 0, 14)
	local right = ctx.Forward:Cross(UP)
	return { mid + right * 3, mid - right * 3 }
end

-- 진흙 덩이 둘이 높이 포물선으로(도착 = Hit, 0.55초)
function Fx.MudLob(ctx: any)
	for i, spot in pools(ctx) do
		lob(
			ctx,
			from(ctx, 3.6 - i * 2.4, 1, 1.6),
			Vector3.new(spot.X, ctx.Ground + 0.3, spot.Z),
			1.15,
			MUD[i],
			0.55,
			7,
			nil,
			MUD[2]
		)
	end
end

-- 칸에 철퍼덕 퍼져 잠깐 남는다
function Fx.MudSpread(ctx: any)
	for _, spot in pools(ctx) do
		local p = Vector3.new(spot.X, ctx.Ground, spot.Z)
		groundRing(ctx, p, 0.2, 1.1, MUD[1], 1.1, 1.8)
		groundRing(ctx, p, 0.4, 2.2, MUD[2], 1, 1)
		chips(ctx, p + UP * 0.3, UP, MUD, 12, 18, 0.55)
	end
end

-- 쓰러짐: 몸이 진흙처럼 퍼진다
function Fx.MudFall(ctx: any)
	local p = from(ctx, 0, 0.4, 0.6)
	chips(ctx, p, UP, MUD, 16, 14, 0.5)
	groundRing(ctx, p, 1.6, 4.4, MUD[1], 0.6, 0.7)
end

--=== 모래·바위(샌드웜) ===--

-- 예고 칸(없으면 대상 자리)
local function threatSpots(ctx: any): { Vector3 }
	local out = {}
	for _, tile in ctx.ThreatTiles or {} do
		table.insert(out, Vector3.new(tile.Position.X, ctx.Ground, tile.Position.Z))
	end
	if #out == 0 then
		out[1] = Vector3.new(ctx.Target.X, ctx.Ground, ctx.Target.Z)
	end
	-- 샌드웜에게서 가까운 칸부터
	table.sort(out, function(a, b)
		return (a - ctx.Root.Position):Dot(ctx.Forward) < (b - ctx.Root.Position):Dot(ctx.Forward)
	end)
	return out
end

-- 땅에서 솟았다 가라앉는 모난 바위 하나(lean = 바깥으로 기운 각)
local function rock(ctx: any, at: Vector3, size: Vector3, turn: number, lean: number, hold: number, color: Color3)
	ctx.Vfx.Block(
		CFrame.new(at + UP * size.Y * 0.4) * CFrame.Angles(0, math.rad(turn), 0) * CFrame.Angles(math.rad(lean), 0, 0),
		size,
		{ Color = color, Material = MATTE, Rise = 0.12, Hold = hold }
	)
end

-- 목 뿌리에서 모래가 치솟음(파고들 때 · 솟을 때)
function Fx.SandDive(ctx: any)
	local p = from(ctx, 0.6, 0.6, 5)
	chips(ctx, p, UP, SAND, 26, 34, 1.3)
	chips(ctx, p, UP + ctx.Forward * 0.8, STONE, 10, 26, 1.1)
	groundRing(ctx, p, 4, 13, SAND[1], 0.5, 1.6)
end

-- 땅속으로 지나감: 줄의 칸이 앞에서부터 하나씩 들썩인다
function Fx.SandRumble(ctx: any)
	for i, spot in threatSpots(ctx) do
		task.delay((i - 1) * 0.04, function()
			chips(ctx, spot + UP * 0.3, UP, SAND, 5, 12, 0.5)
		end)
	end
end

-- 줄을 훑고 지나감: 입이 지나는 칸마다 양옆으로 바위가 일어서고 모래가 튄다
function Fx.SandWake(ctx: any)
	local right = ctx.Forward:Cross(UP)
	for i, spot in threatSpots(ctx) do
		task.delay(0.08 + (i - 1) * 0.11, function()
			for _, side in { 1, -1 } do
				local at = spot + right * side * 3.1
				rock(ctx, at, Vector3.new(1.5, 2.6 + (i % 2) * 0.9, 2.2), (i * 37 + side * 20) % 90, side * 12, 0.35, STONE[1 + i % 2])
				chips(ctx, at + UP, UP + right * side * 0.7, SAND, 6, 22, 0.8)
			end
		end)
	end
end

-- 머리가 땅을 찍음
function Fx.SandSlam(ctx: any)
	local p = from(ctx, 0.6, 0.3, 15)
	chips(ctx, p, UP, SAND, 14, 24, 0.9)
	groundRing(ctx, p, 2, 9, SAND[1], 0.35, 1.2)
end

-- 예고 칸에서 바위가 솟음: 칸마다 큰 것 하나 · 곁가지 둘
function Fx.RockErupt(ctx: any)
	local spots = threatSpots(ctx)
	local mid = Vector3.zero
	for _, s in spots do
		mid += s / #spots
	end
	for i, spot in spots do
		local out = math.deg(math.atan2(spot.X - mid.X, spot.Z - mid.Z))
		rock(ctx, spot, Vector3.new(2.3, 5.2, 2), out, 16, 0.32, STONE[1])
		rock(ctx, spot + Vector3.new(1.5, 0, 0.7), Vector3.new(1.4, 3, 1.3), out + 40, 24, 0.26, STONE[2])
		rock(ctx, spot + Vector3.new(-1.1, 0, -1.3), Vector3.new(1.2, 2.3, 1.5), out - 35, 26, 0.26, SAND[2])
		chips(ctx, spot + UP, UP, if i % 2 == 0 then SAND else STONE, 7, 24, 0.7)
	end
	groundRing(ctx, mid, 2, 9, SAND[1], 0.35, 1)
end

-- 옮겨 감: 옆구리로 모래가 밀린다
function Fx.SandCrawl(ctx: any)
	for _, x in { -7, 7 } do
		chips(ctx, from(ctx, x, 0.4, 0), UP, SAND, 8, 14, 0.7)
	end
end

-- 무너져 내림
function Fx.SandFall(ctx: any)
	local p = from(ctx, 7, 0.4, 9)
	chips(ctx, p, UP, SAND, 28, 26, 1.2)
	groundRing(ctx, p, 3, 15, SAND[1], 0.6, 1.8)
end

return Fx
