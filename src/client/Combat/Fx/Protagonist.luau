--!strict
--[[
	Fx/Protagonist — 주인공 이펙트. 대낫 하나로 몸째 거둔다: 검은 날에 창백한 빛 한 줄. (2026-12-26)
	모션이 크므로 이펙트는 날이 지나간 자리와 맞은 자리에만 얇게.
]]
local Common = require(script.Parent.Common)
local c = Common.c

local PALE = c(214, 226, 240)
local DARK = c(58, 62, 78)
local DUST = c(196, 186, 168)

local Fx = {}

function Fx.Land(ctx: any)
	Common.Land(ctx.Vfx, Common.Feet(ctx), 0.8, DUST)
	Common.Rubble(ctx.Vfx, Common.Feet(ctx) + Vector3.new(0, 0.3, 0), 5)
end

-- 자루로 받아 낸다: 자루 가운데에서 불꽃
function Fx.Parry(ctx: any)
	local base, tip = ctx.Base("W"), ctx.Tip("W")
	local p = if base and tip then base:Lerp(tip, 0.5) else ctx.Root.Position + ctx.Forward * 1.5
	ctx.Vfx.Flash(p, { Color = PALE, Size = 3, Life = 0.16 })
	ctx.Vfx.Sparks(p, { Color = c(255, 226, 170), Count = 14, Speed = 18 })
	ctx.Vfx.Ring(CFrame.lookAt(p, p + ctx.Forward), { R0 = 0.4, R1 = 2.2, Color = PALE, Life = 0.28, Width = 0.14, Facing = true })
end

-- 낫 끝이 땅을 긁으며 다가간다
function Fx.Drag(ctx: any)
	for i = 0, 5 do
		task.delay(i * 0.09, function()
			local tip = ctx.Tip("W") or Common.Feet(ctx)
			local g = Vector3.new(tip.X, ctx.Ground + 0.1, tip.Z)
			ctx.Vfx.Sparks(g, { Color = c(255, 210, 140), Count = 4, Speed = 9 })
			if i % 2 == 0 then
				Common.Crack(ctx.Vfx, g, ctx.Forward, 1.6, DARK, 0.5)
			end
		end)
	end
end

-- 거둠: 몸을 도는 넓은 가로 궤적(뒤에서 앞을 지나 왼쪽까지). 검은 겹 위에 얇은 흰 날
function Fx.Reap(ctx: any)
	local center = ctx.Root.Position + Vector3.new(0, 0.2, 0)
	Common.Arc(ctx, center, 84, -120, 100, { Radius = 6, Width = 1.5, Color = DARK, Core = DARK, Sweep = 0.1, Life = 0.4 })
	Common.Arc(ctx, center, 84, -110, 100, { Radius = 6.3, Width = 0.18, Color = PALE, Core = PALE, Sweep = 0.1, Life = 0.32 })
end

function Fx.ReapHit(ctx: any, _ev: any, at: Vector3?)
	local p = at or ctx.Target
	Common.Impact(ctx.Vfx, p, PALE, 1.1)
	local side = ctx.Forward:Cross(Vector3.yAxis)
	ctx.Vfx.Beam(p - side * 3.2, p + side * 3.2, { Color = PALE, Width = 0.35, Life = 0.22 })
	ctx.Vfx.Shake(0.35, 0.2)
end

function Fx.Meditate(ctx: any)
	Common.Meditate(ctx.Vfx, Common.Feet(ctx), PALE)
end

return Fx
