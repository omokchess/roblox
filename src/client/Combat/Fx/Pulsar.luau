--!strict
--[[
	Fx/Pulsar — 펄서 이펙트. 청록 자기장·빔·섬광. (2026-09-28)
	오브 대형 바꾸기는 무기(CombatWeapons:SetOrbMode)가 하고, 여기는 빛만 그린다.
	2026-11-06 고급화: 예비(오브에 모이는 전하 플립북) → 타격(맥동 고리 + 번개·충격 플립북 + 전기 팩) → 여운(잔 전기·반짝임).
	"섬광"의 흰 번쩍은 0.2초 안쪽으로 짧게, 큰 면은 반투명으로.
	2026-12-12 리워크(회사/모션_이펙트_리워크_사양.md E1~E4, 진단·고친 것은 회사/모션_리워크/Pulsar.md):
	  E1 섬광 상한 = 칼리스토 섬광(1.1~7)보다 작게 — 필살 수렴 BeamHit 5.5, 섬광 대상 5 · 시전자 4, 회피 잔상 3.6, 길이 0.12~0.15.
	  Q5 화면 흔들림은 직업 필살(수렴) 하나만 — 모션 Shake 사건(0.3/0.2). 이 파일에는 흔들림이 없다.
	  E2 몸 가운데 큰 플립북(자기권 파동 5~7 셋·번개 6, 섬광 번쩍 9·14)은 빼거나 몸 앞·뒤로 옮기고 옅게 — 손짓하는 몸이 보이게.
	  M4 힘 순서대로 크기: 수렴(필살 — 유일한 피해) > 섬광(피해 0 약화) > 자기권(가장 싼 자기 강화).
	  모으기·빔 입구는 고정 자리(가슴 앞 2.4) 대신 오른손(ctx.Hand) — 새 모션은 손을 뒤로 끌었다 내밀어서, 오브가 모이는 손과 빛이 같은 자리.
	  Q2 덜어내기: BeamHit 의 겹친 팩(Shoot-01 — 입구 이펙트, Lighting-01 — Lighting-03 과 겹침), 자기권 파동 플립북 셋.
]]
local Common = require(script.Parent.Common)
local c = Common.c

local CYAN = c(110, 220, 255)
local WHITE = c(235, 250, 255)
local DEEP = c(40, 110, 200)

-- 플립북 그림(tools/combat/out/vfx_textures.tsv 의 flip=Grid* 만)
local TEX = {
	Charge = { "rbxassetid://15041986621", "Grid4x4" },
	Charge2 = { "rbxassetid://15041986460", "Grid4x4" },
	Lightning = { "rbxassetid://16664675233", "Grid4x4" },
	Lightning8 = { "rbxassetid://12390063093", "Grid8x8" },
	Bolt = { "rbxassetid://16951505034", "Grid2x2" },
	Wave = { "rbxassetid://16477162837", "Grid4x4" },
	Shield = { "rbxassetid://17086390547", "Grid4x4" },
	Impact = { "rbxassetid://16923007448", "Grid4x4" },
	Flash = { "rbxassetid://11372587580", "Grid4x4" },
	Punch = { "rbxassetid://16937107174", "Grid4x4" },
}
local FRAMES = { Grid2x2 = 4, Grid4x4 = 16, Grid8x8 = 64 }

-- 플립북 한 장(공용 CombatVfx.Flipbook). 틀이 없으면 조용히 건너뛴다
local function fb(ctx: any, at: Vector3, key: string, o: { [string]: any })
	local flip = ctx.Vfx.Flipbook
	if not flip then
		return
	end
	local t = TEX[key]
	local opt = table.clone(o)
	opt.Texture, opt.Layout = t[1], t[2]
	opt.Framerate = opt.Framerate or FRAMES[t[2]] / (opt.Life or 0.5)
	flip(at, opt)
end

local Fx = {}

function Fx.Touchdown(ctx: any)
	local feet = Common.Feet(ctx)
	ctx.Vfx.Ring(CFrame.new(feet + Vector3.new(0, 0.12, 0)), { R0 = 0.5, R1 = 4, Color = CYAN, Life = 0.5, Width = 0.2, Height = 0.05 })
	ctx.Vfx.Sparks(feet + Vector3.new(0, 0.3, 0), { Color = CYAN, Count = 12, Accel = Vector3.new(0, 4, 0) })
	fb(ctx, feet + Vector3.new(0, 0.6, 0), "Wave", { Size = 5, Color = CYAN, Life = 0.4, LightEmission = 0.5, Transparency = 0.4 })
	ctx.Vfx.Pack("Anime/Lighting-03", CFrame.new(feet + Vector3.new(0, 0.8, 0)), { Color = CYAN, Size = 0.5, Count = 0.5 })
end

-- 2026-12-12 E2: 방패 플립북 5(카메라를 보는 판 — 미는 두 손·몸 앞을 덮음) → 3.4·더 옅게. 세모 판·고리는 옆 카메라에서 모로 보여 그대로
function Fx.OrbShield(ctx: any)
	local front = ctx.Root.Position + ctx.Forward * 2.4 + Vector3.new(0, 0.6, 0)
	local cf = CFrame.lookAt(front, front + ctx.Forward)
	ctx.Vfx.Ring(cf, { R0 = 0.5, R1 = 2.4, Color = CYAN, Life = 0.5, Width = 0.25, Facing = true })
	local tri = ctx.Vfx.Part(Vector3.new(2.6, 2.6, 0.08), cf, CYAN)
	tri.Transparency = 0.6
	task.delay(0.4, function()
		tri:Destroy()
	end)
	-- 자기장 방패 층
	fb(ctx, front, "Shield", { Size = 3.4, Color = CYAN, Life = 0.45, LightEmission = 0.5, Transparency = 0.5 })
	ctx.Vfx.Pack("Anime/ForceField-01", cf, { Color = CYAN, Size = 0.7, Count = 0.5 })
end

-- 순간 이동 잔상: 원래 자리에 번쩍 + 빛가루
-- 2026-12-12 E1: 반응(회피)인데 섬광 5.5 — 결투사 패링(3.5)처럼 작게 3.6/0.14, 번개·모으기 플립북 5·4 → 3.6·3
function Fx.Blink(ctx: any)
	local at = ctx.Root.Position
	ctx.Vfx.Flash(at, { Color = CYAN, Size = 3.6, Life = 0.14, Brightness = 4 })
	ctx.Vfx.Burst(at, { Count = 12, Color = CYAN, Size = 0.2, Speed = 8, Gravity = 0, Life = 0.4 })
	ctx.Vfx.Ring(CFrame.lookAt(at, at + ctx.Forward), { R0 = 1.5, R1 = 0.2, Color = WHITE, Life = 0.2, Width = 0.12, Facing = true })
	fb(ctx, at, "Bolt", { Size = 3.6, Color = CYAN, Life = 0.22, LightEmission = 0.7 })
	fb(ctx, at, "Charge2", { Size = 3, Color = CYAN, Life = 0.35, LightEmission = 0.5, Transparency = 0.4 })
	ctx.Vfx.Pack("Anime/Stars-01", CFrame.new(at), { Color = WHITE, Size = 0.4 })
end

-- 자기권: 몸을 둘러 도는 고리 셋(높이 다르게) + 발밑 파동
-- 2026-12-12 M4·E2(가장 싼 자기 강화 — 셋 중 가장 작게): 고리마다 몸 가운데에 겹치던 파동 플립북 셋(5~7)을 빼고,
-- 번개 플립북 6(거의 불투명, 몸 가운데)은 몸 뒤 4·옅게. 고리 4.2 → 3.6, 발밑 충격파 6 → 4.5, 불꽃 24 → 16
function Fx.Magnetosphere(ctx: any)
	local Vfx = ctx.Vfx
	local base = ctx.Root.Position
	for i = 0, 2 do
		task.delay(i * 0.08, function()
			local cf = CFrame.new(base + Vector3.new(0, -0.8 + i * 0.9, 0)) * CFrame.Angles(math.rad(12 * (i - 1)), 0, math.rad(15 * (1 - i)))
			Vfx.Ring(cf, { R0 = 1.2, R1 = 3.6, Color = if i == 1 then WHITE else CYAN, Life = 0.7, Width = 0.18, Height = 0.1 })
		end)
	end
	Vfx.Shockwave(Common.Feet(ctx) + Vector3.new(0, 0.1, 0), { Color = DEEP, Radius = 4.5, Life = 0.5 })
	Vfx.Sparks(base, { Color = CYAN, Count = 16, Speed = 14, Accel = Vector3.new(0, 0, 0) })
	-- 맥동하는 자기장: 전기 갈라짐(몸 뒤) + 잔 번개
	fb(ctx, base - ctx.Forward * 1.2, "Lightning", { Size = 4, Color = CYAN, Life = 0.4, LightEmission = 0.7, Transparency = 0.5 })
	Vfx.Pack("Anime/Lighting-03", CFrame.new(base), { Color = CYAN, Size = 0.6, Count = 0.5 })
	Vfx.Pack("Loose/Wave-2", CFrame.new(Common.Feet(ctx) + Vector3.new(0, 0.3, 0)), { Color = CYAN, Size = 1.2, Count = 0.5 })
end

-- 오른 손바닥 앞(오브가 모이는 자리 — CombatWeapons Gather 는 손 끝 0.6 너머). 팔이 없으면 ctx.Hand 가 몸 가운데를 준다
local function palm(ctx: any, ahead: number): Vector3
	return ctx.Hand("R") + ctx.Forward * ahead
end

-- 수렴 예비: 뒤로 끈 오른손에 모이는 전하(2026-12-12: 고정 자리 → 손, 4 → 3.2 — 감는 몸을 덮지 않게)
function Fx.Charge(ctx: any)
	local at = palm(ctx, 0)
	ctx.Vfx.Implode(at, { Color = CYAN, Radius = 3, Count = 12, Life = 0.3 })
	fb(ctx, at, "Charge", { Size = 3.2, Color = CYAN, Life = 0.35, LightEmission = 0.6 })
	ctx.Vfx.Pack("Anime/Charge-01", CFrame.new(at), { Color = CYAN, Size = 0.6, Count = 0.4 })
end

-- 수렴 발사: 내민 손바닥 앞에서 빔(2026-12-12 E2: 입구 섬광 4.5/0.16 → 3.5/0.12 · 파동 5 → 4 — 내민 손과 몸이 보이게. 빔 굵기는 그대로)
function Fx.ConvergeBeam(ctx: any)
	local from = palm(ctx, 0.8)
	ctx.Vfx.Beam(from, ctx.Target + ctx.Forward * 2, { Color = CYAN, Width = 1.3, Life = 0.4 })
	ctx.Vfx.Flash(from, { Color = WHITE, Size = 3.5, Life = 0.12, Brightness = 5 })
	ctx.Vfx.Ring(CFrame.lookAt(from, from + ctx.Forward), { R0 = 0.3, R1 = 2, Color = CYAN, Life = 0.25, Width = 0.18, Facing = true })
	-- 발사 층: 입구에서 터지는 충격 + 빛줄기
	fb(ctx, from, "Wave", { Size = 4, Color = CYAN, Life = 0.3, LightEmission = 0.6, Transparency = 0.4 })
	fb(ctx, from, "Charge2", { Size = 2.8, Color = WHITE, Life = 0.3, LightEmission = 0.7 })
	ctx.Vfx.Pack("Anime/Shoot-01", CFrame.lookAt(from, from + ctx.Forward), { Color = CYAN, Size = 0.6 })
	ctx.Vfx.Pack("Loose/Sparkles_Beam", CFrame.lookAt(from, ctx.Target), { Color = CYAN, Size = 1, Count = 0.5 })
end

-- 수렴 타격(펄서 필살 — 이 직업에서 가장 큼). 2026-12-12 E1: 섬광 6/0.18 → 5.5/0.15(결투사·음악가 필살과 같은 급, 칼리스토 7 보다 작게),
-- 번개 플립북 7 → 6. Q2: 겹친 팩 둘(Shoot-01·Lighting-01)을 뺐다
function Fx.BeamHit(ctx: any, _ev: any, at: Vector3?)
	local p = at or ctx.Target
	ctx.Vfx.Flash(p, { Color = CYAN, Size = 5.5, Life = 0.15 })
	ctx.Vfx.Sparks(p, { Color = WHITE, Count = 16, Speed = 24 })
	ctx.Vfx.Lightning(p + Vector3.new(0, 1.5, 0), p - Vector3.new(0, 1.2, 0), { Color = CYAN })
	ctx.Vfx.Pack("Anime/Lighting-03", CFrame.new(p), { Color = CYAN, Size = 0.9 })
	-- 타격 층: 번개 플립북 + 임팩트, 여운은 잔 전기
	fb(ctx, p, "Lightning8", { Size = 6, Color = CYAN, Life = 0.4, LightEmission = 0.7 })
	fb(ctx, p, "Impact", { Size = 5, Color = WHITE, Life = 0.28, LightEmission = 0.6 })
	task.delay(0.2, function()
		ctx.Vfx.Pack("Loose/Dots1", CFrame.new(p), { Color = CYAN, Size = 1, Count = 0.4 })
	end)
end

-- 섬광 예비: 웅크려 모은 두 손바닥 사이(2026-12-12: 3 → 2.6 — 웅크린 몸을 덮지 않게)
function Fx.FlareGather(ctx: any)
	local chest = ctx.Root.Position + ctx.Forward * 0.8 + Vector3.new(0, 0.4, 0)
	ctx.Vfx.Implode(chest, { Color = WHITE, Radius = 2.4, Count = 12, Life = 0.2 })
	fb(ctx, chest, "Charge", { Size = 2.6, Color = CYAN, Life = 0.3, LightEmission = 0.6 })
	ctx.Vfx.Pack("Anime/Charge-01", CFrame.new(chest), { Color = CYAN, Size = 0.5, Count = 0.4 })
end

-- 섬광: 시전자 앞에서 눈부신 빛이 터지고, 대상 줄을 따라 번쩍임이 달린다
-- 2026-12-12 E1·E2·M4: 시전자 가슴 섬광 14/0.2(칼리스토 최대 7 의 두 배, 몸 전체를 덮음)·번쩍 플립북 9 → 섬광 4/0.12 · 플립북 5 를 몸 앞 1.6,
-- 고리 6 → 4, 파동 8 → 5(몸 앞 2.4). 대상 섬광 8/0.2 → 5/0.14(필살 수렴 5.5 보다 작게), 번개·임팩트 6 → 4.5, 불꽃 20 → 14.
-- E3: 이 기술은 적의 눈을 멀게 하는 섬광(명중률 −30%)이다 — 시전자 가슴과 대상 자리에서 흰 빛이 한순간(0.12~0.14초) 몸을 덮는 것은 의도.
function Fx.Flare(ctx: any, _ev: any, at: Vector3?)
	local Vfx = ctx.Vfx
	-- 맞은 적이 여럿이면 범위 전체를 한 번 덮는다(단일 대상처럼 보이지 않게 — 2026-11-07)
	local area = Common.TargetsArea(ctx)
	if area and Common.Once(ctx, "Flare") then
		Common.AreaFill(ctx, area, CYAN, { Core = WHITE })
	end
	local chest = ctx.Root.Position + ctx.Forward * 0.8 + Vector3.new(0, 0.4, 0)
	Vfx.Flash(chest, { Color = WHITE, Size = 4, Life = 0.12, Brightness = 5 })
	Vfx.Ring(CFrame.lookAt(chest, chest + ctx.Forward), { R0 = 0.5, R1 = 4, Color = WHITE, Life = 0.4, Width = 0.3, Facing = true })
	fb(ctx, chest + ctx.Forward * 1.6, "Flash", { Size = 5, Color = WHITE, Life = 0.18, LightEmission = 0.6, Transparency = 0.5 })
	fb(ctx, chest + ctx.Forward * 2.4, "Wave", { Size = 5, Color = CYAN, Life = 0.35, LightEmission = 0.5, Transparency = 0.5 })
	Vfx.Pack("Loose/Rays", CFrame.new(chest), { Color = CYAN, Size = 0.5, Count = 0.4 })
	local p = at or ctx.Target
	task.delay(0.08, function()
		Vfx.Flash(p, { Color = CYAN, Size = 5, Life = 0.14, Brightness = 5 })
		Vfx.Sparks(p, { Color = WHITE, Count = 14 })
		fb(ctx, p, "Bolt", { Size = 4.5, Color = CYAN, Life = 0.25, LightEmission = 0.7 })
		fb(ctx, p, "Impact", { Size = 4.5, Color = WHITE, Life = 0.3, LightEmission = 0.6 })
		Vfx.Pack("Anime/Stars-01", CFrame.new(p), { Color = WHITE, Size = 0.5 })
	end)
end

function Fx.Meditate(ctx: any)
	Common.Meditate(ctx.Vfx, Common.Feet(ctx), CYAN)
	ctx.Vfx.Pack("Loose/Sparkles", CFrame.new(ctx.Root.Position), { Color = CYAN, Size = 0.6, Count = 0.3 })
end

return Fx
