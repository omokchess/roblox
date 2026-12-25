--!strict
--[[
	Fx/Puppeteer — 퍼펫티어 이펙트. 모든 것이 가는 실이다: 걸고, 가르고, 감고, 당기고, 끊는다. (2026-12-26)
	실은 손과 대상을 잇는 얇은 빛줄(Beam)로만 그려 몸동작을 가리지 않는다.
]]
local Common = require(script.Parent.Common)
local c = Common.c

local THREAD = c(230, 120, 255)
local WHITE = c(250, 236, 255)
local DEEP = c(122, 58, 160)

local Fx = {}

local function thread(ctx: any, a: Vector3, b: Vector3, life: number, width: number?)
	ctx.Vfx.Beam(a, b, { Color = THREAD, Width = (width or 0.09) * 0.55, Life = life })
end

local function foes(ctx: any): { Vector3 }
	return if #ctx.Targets > 0 then ctx.Targets else { ctx.Target }
end

local function offset(r: number): Vector3
	return Vector3.new(math.random() - 0.5, math.random() - 0.5, math.random() - 0.5) * 2 * r
end

-- 한 점을 할퀴는 세 줄(slope = 기울기 방향 ±1)
local function claw(ctx: any, p: Vector3, slope: number, size: number)
	local side = ctx.Forward:Cross(Vector3.yAxis)
	for i = -1, 1 do
		local mid = p + Vector3.new(0, i * 0.7 * size, 0)
		local d = (side * slope * 2.2 + Vector3.new(0, -1.1, 0)) * size
		ctx.Vfx.Beam(mid - d, mid + d, { Color = if i == 0 then WHITE else THREAD, Width = 0.22 * size, Life = 0.24 })
	end
	ctx.Vfx.Flash(p, { Color = THREAD, Size = 4 * size, Life = 0.16 })
	ctx.Vfx.Sparks(p, { Color = THREAD, Count = 8, Speed = 14 })
end

function Fx.Land(ctx: any)
	Common.Land(ctx.Vfx, Common.Feet(ctx), 0.7, WHITE)
	-- 머리 위로 끊긴 줄 두 가닥
	for _, s in { "L", "R" } do
		local h = ctx.Hand(s)
		thread(ctx, h, h + Vector3.new(0, 7, 0), 0.35)
	end
end

-- 실그물: 앞에 마름모로 엮인 줄
function Fx.Web(ctx: any)
	local mid = ctx.Root.Position + ctx.Forward * 2 + Vector3.new(0, 0.6, 0)
	local side = ctx.Forward:Cross(Vector3.yAxis)
	for i = -2, 2 do
		local a = side * (i * 0.8)
		thread(ctx, mid + a + side * 1.3 + Vector3.new(0, 2.2, 0), mid + a - side * 1.3 - Vector3.new(0, 2.2, 0), 0.5)
		thread(ctx, mid + a - side * 1.3 + Vector3.new(0, 2.2, 0), mid + a + side * 1.3 - Vector3.new(0, 2.2, 0), 0.5)
	end
	ctx.Vfx.Flash(mid, { Color = THREAD, Size = 3, Life = 0.18 })
end

-- 제 왼손에 건 실에 끌려간다
function Fx.SelfPull(ctx: any)
	local h = ctx.Hand("L")
	local side = ctx.Forward:Cross(Vector3.yAxis)
	thread(ctx, h, h - side * 7 + Vector3.new(0, 5, 0), 0.28, 0.12)
end

-- 왼손에서 행 전체로 실이 흘러가 걸린다
function Fx.CastRow(ctx: any)
	for i, p in foes(ctx) do
		task.delay((i - 1) * 0.04, function()
			thread(ctx, ctx.Hand("L"), p, 0.6)
			ctx.Vfx.Ring(CFrame.lookAt(p, p + ctx.Forward), { R0 = 1.8, R1 = 0.7, Color = THREAD, Life = 0.35, Width = 0.08, Facing = true })
		end)
	end
end

function Fx.Claw(ctx: any, _ev: any, at: Vector3?)
	claw(ctx, at or ctx.Target, 1, 1)
end

function Fx.ClawBack(ctx: any, _ev: any, at: Vector3?)
	claw(ctx, at or ctx.Target, -1, 1.15)
	ctx.Vfx.Shake(0.2, 0.15)
end

-- 감기: 대상 둘레로 고리가 차례로 좁아진다
function Fx.Wrap(ctx: any)
	for _, p in foes(ctx) do
		for i = 0, 2 do
			task.delay(i * 0.09, function()
				ctx.Vfx.Ring(CFrame.new(p + Vector3.new(0, i * 0.9 - 0.9, 0)), { R0 = 2.8, R1 = 1.3, Color = THREAD, Life = 0.6, Width = 0.1, Height = 0.08 })
			end)
		end
		thread(ctx, ctx.Hand("R"), p, 0.5)
	end
end

-- 끌어당김: 두 손의 실이 팽팽해진다
function Fx.Yank(ctx: any)
	for _, p in foes(ctx) do
		thread(ctx, ctx.Hand("R"), p, 0.42, 0.16)
		thread(ctx, ctx.Hand("L"), p + Vector3.new(0, 0.6, 0), 0.42, 0.16)
	end
end

function Fx.Squeeze(ctx: any)
	for _, p in foes(ctx) do
		ctx.Vfx.Implode(p, { Color = THREAD, Radius = 3.4, Count = 10, Life = 0.3 })
		ctx.Vfx.Ring(CFrame.new(p), { R0 = 2.2, R1 = 0.5, Color = WHITE, Life = 0.24, Width = 0.18, Height = 0.12 })
		ctx.Vfx.Flash(p, { Color = THREAD, Size = 5, Life = 0.2 })
	end
	ctx.Vfx.Shake(0.4, 0.22)
end

-- 무대: 적 진영 테두리에 빛줄이 둘러쳐진다
function Fx.Stage(ctx: any)
	Common.Outline(ctx, Common.FieldArea(ctx), THREAD, 2.4)
end

-- 진형 위를 긋는 실 한 줄씩(타마다 방향이 바뀐다)
function Fx.RevelHit(ctx: any, ev: any, at: Vector3?)
	local i = ev.i or 1
	local p = at or ctx.Target
	claw(ctx, p + offset(0.4), if i % 2 == 0 then -1 else 1, 0.8)
	if Common.Once(ctx, "revel" .. i, 0.05) then
		local a = Common.FieldArea(ctx)
		local v = a.V0 + (a.V1 - a.V0) * ((i * 0.37) % 1)
		local w = a.V0 + (a.V1 - a.V0) * ((i * 0.61 + 0.4) % 1)
		thread(ctx, Common.AreaAt(a, a.U0, v, 1.4), Common.AreaAt(a, a.U1, w, 1.4), 0.3, 0.14)
		thread(ctx, ctx.Hand(if i % 2 == 0 then "L" else "R"), Common.AreaAt(a, 0, v, 1.4), 0.2)
	end
end

-- 마지막: 줄을 한꺼번에 당긴다
function Fx.RevelEnd(ctx: any, _ev: any, at: Vector3?)
	local p = at or ctx.Target
	thread(ctx, ctx.Hand("R"), p, 0.4, 0.16)
	ctx.Vfx.Implode(p, { Color = THREAD, Radius = 3, Count = 8, Life = 0.25 })
	Common.Impact(ctx.Vfx, p, THREAD, 1)
	if Common.Once(ctx, "revelEnd") then
		Common.AreaFill(ctx, Common.FieldArea(ctx), THREAD, { Core = WHITE, Quick = true })
		ctx.Vfx.Shake(0.6, 0.3)
	end
end

-- 모조: 땅으로 실을 내린다 → 인형이 줄에 매달려 올라온다
local function spot(ctx: any): Vector3
	local p = Common.Feet(ctx) + ctx.Forward * 3
	return Vector3.new(p.X, ctx.Ground, p.Z)
end

function Fx.MimicDrop(ctx: any)
	local g = spot(ctx)
	thread(ctx, ctx.Hand("R"), g, 0.5)
	thread(ctx, ctx.Hand("L"), g, 0.5)
	ctx.Vfx.Ring(CFrame.new(g + Vector3.new(0, 0.12, 0)), { R0 = 2.4, R1 = 0.8, Color = DEEP, Life = 0.4, Width = 0.2, Height = 0.06 })
end

function Fx.MimicRise(ctx: any)
	local g = spot(ctx)
	ctx.Vfx.Pillar(g, { Color = THREAD, Height = 6, Width = 1.2, Life = 0.5 })
	ctx.Vfx.Sparks(g + Vector3.new(0, 1, 0), { Color = WHITE, Count = 12, MinSpeed = 2, Speed = 6, Accel = Vector3.new(0, 5, 0) })
	for i = 0, 3 do
		task.delay(i * 0.12, function()
			local top = g + Vector3.new(0, 1 + i, 0)
			thread(ctx, ctx.Hand("R"), top, 0.2)
			thread(ctx, ctx.Hand("L"), top, 0.2)
		end)
	end
end

function Fx.Taut(ctx: any)
	local h = ctx.Hand("L")
	thread(ctx, h, h + ctx.Forward * 5 + Vector3.new(0, 1.5, 0), 0.4, 0.12)
end

function Fx.Snip(ctx: any)
	local p = ctx.Hand("L") + ctx.Forward * 0.8
	ctx.Vfx.Flash(p, { Color = WHITE, Size = 2.4, Life = 0.14 })
	ctx.Vfx.Burst(p, { Count = 8, Colors = { THREAD, WHITE }, Size = 0.12, Speed = 8, Gravity = 10, Life = 0.6, Material = Enum.Material.Neon })
end

function Fx.Meditate(ctx: any)
	Common.Meditate(ctx.Vfx, Common.Feet(ctx), THREAD)
end

return Fx
