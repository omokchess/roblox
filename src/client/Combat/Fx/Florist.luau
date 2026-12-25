--!strict
--[[
	Fx/Florist — 플로리스트 이펙트. 꽃잎은 얇고 가볍게 날리고, 꽃말마다 색이 다르다. (2026-12-26)
	  다프네 = 털 때마다 노란 꽃가루가 적진으로 날려 감 · 아이리스 = 보랏빛 한 줄 · 리스럼 = 땅에서 솟는 덩굴 · 플로레스코 = 한꺼번에 피어남
]]
local Common = require(script.Parent.Common)
local c = Common.c

local PINK = c(255, 150, 196)
local ROSE = c(226, 84, 128)
local POLLEN = c(255, 226, 120)
local IRIS = c(150, 110, 240)
local VINE = c(86, 140, 74)
local WHITE = c(255, 240, 246)

local Fx = {}

-- 꽃잎: 천천히 떠서 내려앉는다(무광)
local function petals(ctx: any, at: Vector3, count: number, speed: number, colors: { Color3 }?)
	ctx.Vfx.Burst(at, { Count = count, Colors = colors or { PINK, ROSE, WHITE }, Size = 0.36, Flat = true, Speed = speed, Gravity = 7, Life = 1.1, Material = Enum.Material.SmoothPlastic })
end

local function bouquet(ctx: any): Vector3
	return ctx.Tip("W") or (ctx.Root.Position + ctx.Forward)
end

-- 꽃가루·꽃잎이 꽃다발에서 적 쪽으로 바람 타고 날려 간다
local function drift(ctx: any, count: number, life: number, size: number, colors: { Color3 })
	local from = bouquet(ctx)
	local to = ctx.Target - from
	ctx.Vfx.Burst(from, { Count = count, Colors = colors, Size = size, Flat = true, Dir = to + Vector3.new(0, to.Magnitude * 0.12, 0), Spread = 11, Speed = to.Magnitude / life / 0.8, Gravity = 4, Life = life, Material = Enum.Material.SmoothPlastic })
end

function Fx.PetalLand(ctx: any)
	Common.Land(ctx.Vfx, Common.Feet(ctx), 0.7, PINK)
	petals(ctx, bouquet(ctx), 6, 5)
end

function Fx.PetalFall(ctx: any)
	petals(ctx, bouquet(ctx), 8, 7)
end

function Fx.PetalGuard(ctx: any)
	local mid = ctx.Root.Position + ctx.Forward * 1.8 + Vector3.new(0, 0.6, 0)
	petals(ctx, mid, 16, 5)
	ctx.Vfx.Ring(CFrame.lookAt(mid, mid + ctx.Forward), { R0 = 0.6, R1 = 2.6, Color = PINK, Life = 0.42, Width = 0.18, Facing = true })
end

-- 다프네: 털 때마다 꽃가루가 적 쪽으로
function Fx.DaphneRaise(ctx: any)
	ctx.Vfx.Sparks(bouquet(ctx), { Color = POLLEN, Count = 6, MinSpeed = 1, Speed = 4, Accel = ctx.Forward * 8 })
end

function Fx.DaphneHit(ctx: any, ev: any, at: Vector3?)
	local p = at or ctx.Target
	ctx.Vfx.Sparks(p, { Color = POLLEN, Count = 10, MinSpeed = 1, Speed = 5, Accel = ctx.Forward * 12, Lifetime = 0.7 })
	ctx.Vfx.Flash(p, { Color = POLLEN, Size = 3, Life = 0.16 })
	if Common.Once(ctx, "daphne" .. (ev.i or 1), 0.08) then
		drift(ctx, 16, 0.7, 0.2, { POLLEN, POLLEN, WHITE })
		drift(ctx, 4, 0.9, 0.34, { PINK, WHITE })
	end
end

function Fx.DaphneEnd(ctx: any, _ev: any, at: Vector3?)
	Common.Impact(ctx.Vfx, at or ctx.Target, POLLEN, 0.9)
	if Common.Once(ctx, "daphneEnd") then
		drift(ctx, 40, 0.6, 0.24, { POLLEN, POLLEN, WHITE })
		drift(ctx, 12, 0.8, 0.38, { PINK, WHITE, ROSE })
		local a = Common.TargetsArea(ctx)
		if a then
			Common.AreaFill(ctx, a, POLLEN, { Core = WHITE, Quick = true })
		end
		ctx.Vfx.Shake(0.25, 0.18)
	end
end

-- 아이리스: 붓꽃 한 송이가 곧게 날아가 꽂힌다(0.14초 뒤 Hit)
function Fx.IrisThrow(ctx: any)
	local from = ctx.Hand("L")
	ctx.Vfx.Projectile(from, ctx.Target, {
		Time = 0.14,
		Color = IRIS,
		TrailColor = IRIS,
		Build = function()
			local model = ctx.Weapons and ctx.Weapons:ClonePiece("O")
			if model then
				model.Parent = ctx.Vfx.Folder()
				return model
			end
			return ctx.Vfx.Part(Vector3.new(0.3, 0.3, 1.4), CFrame.new(from), IRIS)
		end,
	})
end

function Fx.IrisHit(ctx: any, _ev: any, at: Vector3?)
	local p = at or ctx.Target
	Common.Impact(ctx.Vfx, p, IRIS, 0.9)
	petals(ctx, p, 10, 10, { IRIS, c(206, 184, 255), WHITE })
	-- 붓꽃 세 갈래
	for i = 0, 2 do
		local a = math.rad(90 + i * 120)
		local side = ctx.Forward:Cross(Vector3.yAxis)
		ctx.Vfx.Beam(p, p + side * math.cos(a) * 2.4 + Vector3.new(0, math.sin(a) * 2.4, 0), { Color = IRIS, Width = 0.4, Life = 0.3 })
	end
end

-- 리스럼: 바친 자리에서 적 쪽으로 뿌리가 뻗는다 → 대상 발밑에서 덩굴이 감아 오른다
function Fx.LythrumPlant(ctx: any)
	local tip = bouquet(ctx)
	local g = Vector3.new(tip.X, ctx.Ground + 0.08, tip.Z)
	Common.Land(ctx.Vfx, g, 0.7, PINK)
	petals(ctx, g, 6, 6)
	for _, p in ctx.Targets do
		local d = Vector3.new(p.X - g.X, 0, p.Z - g.Z)
		if d.Magnitude > 1 then
			Common.Crack(ctx.Vfx, g, d, d.Magnitude, VINE, 0.9)
		end
	end
end

function Fx.LythrumBind(ctx: any, _ev: any, at: Vector3?)
	local p = at or ctx.Target
	local g = Vector3.new(p.X, ctx.Ground, p.Z)
	for i = 0, 4 do
		local a = math.rad(i * 72)
		local foot = g + Vector3.new(math.cos(a), 0, math.sin(a)) * 1.5
		local up = CFrame.lookAt(foot, Vector3.new(g.X, foot.Y, g.Z)) * CFrame.Angles(math.rad(-18), 0, 0)
		ctx.Vfx.Block(up * CFrame.new(0, 1.5, 0), Vector3.new(0.28, 3, 0.28), { Color = VINE, Material = Enum.Material.SmoothPlastic, Rise = 0.1 + i * 0.02, Hold = 0.7 })
	end
	for i = 0, 2 do
		task.delay(i * 0.06, function()
			ctx.Vfx.Ring(CFrame.new(g + Vector3.new(0, 0.8 + i, 0)), { R0 = 2.2, R1 = 1.4, Color = VINE, Life = 0.6, Width = 0.16, Height = 0.14 })
		end)
	end
	petals(ctx, p, 8, 6, { c(196, 88, 190), PINK, WHITE })
	ctx.Vfx.Flash(p, { Color = PINK, Size = 4, Life = 0.18 })
	ctx.Vfx.Shake(0.25, 0.18)
end

-- 플로레스코: 도는 동안 꽃잎 바람 → 적진으로 흩뿌림 → 적 진영 가득 피어난다
function Fx.FlorescoTurn(ctx: any)
	for i = 0, 4 do
		task.delay(i * 0.09, function()
			petals(ctx, bouquet(ctx), 4, 8)
		end)
	end
	ctx.Vfx.Ring(CFrame.new(Common.Feet(ctx) + Vector3.new(0, 0.14, 0)), { R0 = 0.8, R1 = 4, Color = PINK, Life = 0.6, Width = 0.16, Height = 0.06 })
end

function Fx.FlorescoBloom(ctx: any)
	local p = bouquet(ctx)
	ctx.Vfx.Flash(p, { Color = PINK, Size = 4, Life = 0.2 })
	drift(ctx, 34, 0.7, 0.4, { PINK, ROSE, WHITE })
	petals(ctx, p, 6, 8)
	ctx.Vfx.Sparks(p, { Color = WHITE, Count = 10, Speed = 8, Accel = ctx.Forward * 20 })
end

function Fx.FlorescoHit(ctx: any, _ev: any, at: Vector3?)
	local p = at or ctx.Target
	local g = Vector3.new(p.X, ctx.Ground + 0.12, p.Z)
	ctx.Vfx.Ring(CFrame.new(g), { R0 = 0.4, R1 = 2.8, Color = PINK, Life = 0.5, Width = 0.3, Height = 0.06 })
	petals(ctx, g + Vector3.new(0, 0.5, 0), 8, 10)
	Common.Impact(ctx.Vfx, p, PINK, 0.9)
	if Common.Once(ctx, "floresco") then
		Common.AreaFill(ctx, Common.TargetsArea(ctx) or Common.FieldArea(ctx), PINK, { Core = WHITE })
		ctx.Vfx.Shake(0.45, 0.28)
	end
end

function Fx.Meditate(ctx: any)
	Common.Meditate(ctx.Vfx, Common.Feet(ctx), PINK)
end

return Fx
