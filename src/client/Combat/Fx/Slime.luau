--!strict
-- Fx/Slime — 슬라임 이펙트: 끈적한 초록 방울, 산성 거품. (2026-09-28)
local Common = require(script.Parent.Common)
local c = Common.c

local GOO = { c(110, 230, 96), c(70, 190, 70), c(160, 250, 140) }
local ACID = c(170, 255, 90)

local Fx = {}

local function goo(Vfx: any, at: Vector3, dir: Vector3?, count: number, speed: number)
	Vfx.Burst(at, { Count = count, Colors = GOO, Size = 0.4, Speed = speed, Dir = dir, Spread = 60, Gravity = 55, Life = 0.7, Material = Enum.Material.Glass })
end

function Fx.SlimeSplat(ctx: any, _ev: any, at: Vector3?)
	local p = at or ctx.Target
	goo(ctx.Vfx, p, -ctx.Forward + Vector3.new(0, 0.6, 0), 14, 20)
	ctx.Vfx.Ring(CFrame.lookAt(p, p + ctx.Forward), { R0 = 0.4, R1 = 2.8, Color = GOO[1], Life = 0.3, Width = 0.3, Facing = true })
	ctx.Vfx.Shake(0.3, 0.2)
end

function Fx.SlimeLand(ctx: any)
	local g = Vector3.new(ctx.Root.Position.X, ctx.Ground, ctx.Root.Position.Z)
	goo(ctx.Vfx, g + Vector3.new(0, 0.3, 0), Vector3.new(0, 1, 0), 6, 10)
	ctx.Vfx.Ring(CFrame.new(g + Vector3.new(0, 0.12, 0)), { R0 = 1, R1 = 3.2, Color = GOO[2], Life = 0.3, Width = 0.25, Height = 0.08 })
end

-- 산성 침: 입에서 방울이 포물선으로 날아간다(도착은 Hit 사건과 맞춘다: 0.34초)
function Fx.SlimeSpit(ctx: any)
	local mouth = (ctx.Root * CFrame.new(0, 1.3, -1.9)).Position
	local target = ctx.Target
	local Vfx = ctx.Vfx
	Vfx.Projectile(mouth, target, {
		Time = 0.34,
		Arc = 1.6,
		Build = function()
			local p = Vfx.Part(Vector3.new(0.7, 0.7, 0.7), CFrame.new(mouth), ACID, Enum.Material.Neon)
			return p
		end,
		TrailColor = GOO[1],
	})
	goo(Vfx, mouth, ctx.Forward, 5, 10)
end

function Fx.SlimeAcid(ctx: any, _ev: any, at: Vector3?)
	local p = at or ctx.Target
	goo(ctx.Vfx, p, Vector3.new(0, 1, 0), 12, 16)
	ctx.Vfx.Flash(p, { Color = ACID, Size = 6, Life = 0.25 })
end

-- 예고 칸들의 가운데(바닥 높이). 칸이 없으면 대상 자리
local function field(ctx: any): Vector3
	local sum, n = Vector3.zero, 0
	for _, tile in ctx.ThreatTiles or {} do
		sum += tile.Position
		n += 1
	end
	return if n > 0 then sum / n else ctx.Target
end

-- 왕의 큰 공격이 땅을 때림: 칸마다 돌조각이 튀고 가운데서 파문이 두 겹 퍼진다
function Fx.KingCrush(ctx: any)
	local mid = field(ctx)
	for _, tile in ctx.ThreatTiles or {} do
		ctx.Vfx.Burst(tile.Position + Vector3.new(0, 0.4, 0), { Count = 7, Colors = { c(96, 84, 74), c(64, 54, 48), c(132, 118, 104) }, Size = 0.6, Speed = 26, Dir = Vector3.new(0, 1, 0), Spread = 38, Gravity = 90, Life = 0.8, Material = Enum.Material.Slate })
	end
	goo(ctx.Vfx, mid + Vector3.new(0, 0.6, 0), Vector3.new(0, 1, 0), 20, 30)
	local ground = CFrame.new(mid + Vector3.new(0, 0.2, 0))
	ctx.Vfx.Ring(ground, { R0 = 2, R1 = 11, Color = c(240, 230, 210), Life = 0.4, Width = 0.8, Height = 0.12 })
	ctx.Vfx.Ring(ground, { R0 = 1, R1 = 7, Color = c(150, 130, 110), Life = 0.6, Width = 0.5, Height = 0.2 })
	ctx.Vfx.Shake(0.8, 0.4)
end

-- 덩어리를 높이 쏘아 올린다(떨어지는 때 = Hit, 0.8초 뒤)
function Fx.KingLob(ctx: any)
	local from = (ctx.Root * CFrame.new(0, 4, 0)).Position
	ctx.Vfx.Projectile(from, field(ctx), {
		Time = 0.8,
		Arc = 22,
		Build = function()
			return ctx.Vfx.Part(Vector3.new(4.5, 4.5, 4.5), CFrame.new(from), GOO[2], Enum.Material.Glass)
		end,
		TrailColor = GOO[1],
	})
	goo(ctx.Vfx, from, Vector3.new(0, 1, 0), 10, 24)
end

function Fx.SlimeMelt(ctx: any)
	local g = Vector3.new(ctx.Root.Position.X, ctx.Ground, ctx.Root.Position.Z)
	goo(ctx.Vfx, g + Vector3.new(0, 0.6, 0), Vector3.new(0, 1, 0), 18, 22)
	ctx.Vfx.Ring(CFrame.new(g + Vector3.new(0, 0.1, 0)), { R0 = 1.5, R1 = 4.5, Color = GOO[2], Life = 0.6, Width = 0.4, Height = 0.06 })
end

return Fx
