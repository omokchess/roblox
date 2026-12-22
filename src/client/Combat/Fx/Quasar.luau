--!strict
--[[
	Fx/Quasar — 퀘이사 이펙트. 보랏빛 중력과 별가루. (2026-09-28)
	무게가 느껴지게: 모여드는 빛(빨려듦) → 크게 터지는 충격파 → 땅의 금·돌 조각.
	2026-11-06 고급화: 예비(어둠 소용돌이·모으기 플립북) → 타격(충격파 + 임팩트·잿빛 플립북 + 균열·별 팩) → 여운(어둠 연기·별가루).
	암흑기사풍 검은 층은 Pack 이 다시 칠하지 않는다. 흰 섬광은 짧게.
	2026-12-11 모션·이펙트 리워크(회사/모션_이펙트_리워크_사양.md E1~E4, 진단: 회사/모션_리워크/Quasar.md):
	  - E1 섬광 상한 = 칼리스토 최대(7)보다 작게. 붕괴·특이점은 단계마다 Size 가 1.35·1.7 배(CombatDirector ScaledVfx)라
	    바탕 섬광을 4 로 — 3단계에서도 6.8. 나머지 3~3.5, 길이 0.14~0.18초.
	  - Q5 화면 흔들림은 직업 필살(붕괴) 모션 사건 하나만 — 막기 불꽃(Deflect) 안의 흔들림 뺌.
	  - E2 몸 앞·몸 한가운데 판을 줄임: 피격 어둠 소용돌이는 발밑으로, 중력 벽 방패는 작고 옅게 더 앞으로,
	    잿빛(Ash)·검은 층은 낮게 깔고 작게(모션 — 박는 자세 — 를 안 덮게). 막기 불꽃은 칼끝이 아니라 역수로 쥔 날 가운데(골반 옆).
	  - E3 특이점 하늘의 검·빔·파동은 '거대한 검이 떨어진다'는 스킬 의도(사용자 2026-10-03 단계 연출) — 크기는 단계로만 키운다.
]]
local Common = require(script.Parent.Common)
local c = Common.c

local VIOLET = c(150, 120, 255)
local DEEP = c(60, 30, 120)
local STAR = c(230, 225, 255)

-- 플립북 그림(tools/combat/out/vfx_textures.tsv 의 flip=Grid* 만)
local TEX = {
	Charge = { "rbxassetid://15041986621", "Grid4x4" },
	Impact = { "rbxassetid://16923007448", "Grid4x4" },
	Ash = { "rbxassetid://16955854038", "Grid4x4" },
	Wave = { "rbxassetid://16477162837", "Grid4x4" },
	Shield = { "rbxassetid://17086390547", "Grid4x4" },
	Bolt = { "rbxassetid://16951505034", "Grid2x2" },
	Slash = { "rbxassetid://16939611858", "Grid4x4" },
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

function Fx.HeavyLand(ctx: any)
	local feet = Common.Feet(ctx)
	Common.Land(ctx.Vfx, feet, 1.4, c(180, 170, 200))
	ctx.Vfx.Shockwave(feet + Vector3.new(0, 0.1, 0), { Color = VIOLET, Radius = 5, Life = 0.4 })
	Common.Crack(ctx.Vfx, feet + ctx.Forward * 1.5, ctx.Forward, 4, DEEP)
	fb(ctx, feet + Vector3.new(0, 0.3, 0), "Wave", { Size = 4.5, Color = VIOLET, Life = 0.4, LightEmission = 0.4, Transparency = 0.5 })
	ctx.Vfx.Pack("Anime/Crack-01", CFrame.new(feet + Vector3.new(0, 0.2, 0)), { Color = VIOLET, Size = 0.9, Count = 0.6 })
end

function Fx.MassAbsorb(ctx: any)
	ctx.Vfx.Implode(ctx.Root.Position, { Color = VIOLET, Radius = 3.5, Count = 10, Life = 0.35 })
	ctx.Vfx.Ring(CFrame.new(ctx.Root.Position), { R0 = 2.5, R1 = 1, Color = VIOLET, Life = 0.3, Width = 0.2, Height = 0.1 })
	-- 예비: 몸으로 빨려드는 보랏빛 + 어둠 소용돌이
	fb(ctx, ctx.Root.Position, "Charge", { Size = 3, Color = VIOLET, Life = 0.35, LightEmission = 0.5, Transparency = 0.4 })
	ctx.Vfx.Pack("Loose/BlackSwirl", CFrame.new(Common.Feet(ctx) + Vector3.new(0, 0.2, 0)), { Size = 0.3, Count = 0.5 })
end

function Fx.GravityWall(ctx: any)
	local front = ctx.Root.Position + ctx.Forward * 2.6
	ctx.Vfx.Ring(CFrame.lookAt(front, front + ctx.Forward), { R0 = 0.5, R1 = 3, Color = VIOLET, Life = 0.45, Width = 0.3, Facing = true })
	fb(ctx, front, "Shield", { Size = 4, Color = VIOLET, Life = 0.4, LightEmission = 0.4, Transparency = 0.5 })
	ctx.Vfx.Pack("Anime/Shield-01", CFrame.lookAt(front, front + ctx.Forward), { Color = VIOLET, Size = 0.7, Count = 0.8 })
end

-- 회피 막기 불꽃: 역수로 쥔 날 가운데(골반 옆)에서 — 칼끝은 몸 뒤 아래라 거기서 튀면 막은 자리가 안 읽힌다
function Fx.Deflect(ctx: any)
	local b, t = ctx.Base(), ctx.Tip()
	local p = if b and t then b:Lerp(t, 0.35) else ctx.Root.Position + ctx.Forward * 1.5
	ctx.Vfx.Sparks(p, { Color = STAR, Count = 16, Speed = 24 })
	ctx.Vfx.Flash(p, { Color = VIOLET, Size = 3.5, Life = 0.14 })
	fb(ctx, p, "Impact", { Size = 3.5, Color = STAR, Life = 0.26, LightEmission = 0.6 })
	ctx.Vfx.Pack("Anime/Stars-01", CFrame.new(p), { Color = STAR, Size = 0.5 })
end

-- 붕괴 모으기: 칼 위에 검은 구가 생겨 주위 빛가루를 빨아들인다
function Fx.Implode(ctx: any)
	local Vfx = ctx.Vfx
	local above = ctx.Root.Position + Vector3.new(0, 4.5, 0.5)
	local core = Vfx.Part(Vector3.new(1, 1, 1), CFrame.new(above), c(20, 10, 40), Enum.Material.Neon, Enum.PartType.Ball)
	local halo = Vfx.Part(Vector3.new(1.6, 1.6, 1.6), CFrame.new(above), VIOLET, Enum.Material.Neon, Enum.PartType.Ball)
	halo.Transparency = 0.6
	local t0 = os.clock()
	task.spawn(function()
		while os.clock() - t0 < 0.85 do
			local k = (os.clock() - t0) / 0.85
			core.Size = Vector3.one * (1 + k * 1.8)
			halo.Size = Vector3.one * (1.6 + k * 2 + math.sin(k * 40) * 0.2)
			task.wait()
		end
		core:Destroy()
		halo:Destroy()
	end)
	for i = 0, 3 do
		task.delay(i * 0.18, function()
			Vfx.Implode(above, { Color = if i % 2 == 0 then VIOLET else STAR, Radius = 7, Count = 14, Life = 0.4 })
			fb(ctx, above, "Charge", { Size = 3 + i * 0.8, Color = if i % 2 == 0 then VIOLET else STAR, Life = 0.4, LightEmission = 0.5, Transparency = 0.3 })
		end)
	end
	-- 예비: 검은 구 둘레의 어둠 소용돌이와 별빛
	Vfx.Pack("Loose/BlackSwirl", CFrame.new(above), { Size = 0.5, Count = 0.6 })
	Vfx.Pack("Loose/PurpleExpanding", CFrame.new(above), { Size = 0.4, Count = 0.6 })
	Vfx.Pack("Anime/Stars-01", CFrame.new(above), { Color = STAR, Size = 0.6 })
end

-- 붕괴 타격: 보랏빛 충격파 + 땅이 갈라지고 돌이 튄다
function Fx.CollapseSlam(ctx: any, _ev: any, at: Vector3?)
	local Vfx = ctx.Vfx
	-- 맞은 적이 여럿이면 범위 전체를 한 번 덮는다(단일 대상처럼 보이지 않게 — 2026-11-07)
	local area = Common.TargetsArea(ctx)
	if area and Common.Once(ctx, "CollapseSlam") then
		Common.AreaFill(ctx, area, VIOLET, { Core = STAR })
	end
	local ground = Common.Feet(ctx) + ctx.Forward * 3
	local p = at or ctx.Target
	Vfx.Flash(p, { Color = VIOLET, Size = 4, Life = 0.16, Brightness = 4 })
	Vfx.Shockwave(ground + Vector3.new(0, 0.1, 0), { Color = VIOLET, Radius = 9, Life = 0.5 })
	Vfx.Shockwave(ground + Vector3.new(0, 0.2, 0), { Color = DEEP, Radius = 6, Life = 0.35 })
	Common.Rubble(Vfx, ground, 16, c(120, 110, 140))
	for k = -1, 1 do
		local dir = (CFrame.fromAxisAngle(Vector3.new(0, 1, 0), k * 0.5) * ctx.Forward)
		Common.Crack(Vfx, ground, dir, 6, DEEP, 1.2)
	end
	Common.Arc(ctx, ctx.Root.Position + ctx.Forward * 2 + Vector3.new(0, 1, 0), 0, 150, -40, { Radius = 4.5, Color = VIOLET, Core = STAR, Width = 1.1, Sweep = 0.05 })
	-- 마켓 팩 질감: 땅 갈라짐 + 중력 소용돌이
	Vfx.Pack("Anime/Crack-01", CFrame.new(ground + Vector3.new(0, 0.2, 0)), { Color = VIOLET, Size = 1.5 })
	Vfx.Pack("Loose/Swirling", CFrame.new(p), { Color = VIOLET, Size = 0.5 })
	-- 타격·여운 층: 임팩트·충격 플립북, 별 폭발, 잿빛·어둠 연기
	fb(ctx, p, "Impact", { Size = 7, Color = VIOLET, Life = 0.32, LightEmission = 0.6 })
	fb(ctx, p, "Wave", { Size = 9, Color = STAR, Life = 0.4, LightEmission = 0.5, Transparency = 0.55 })
	fb(ctx, ground + Vector3.new(0, 0.4, 0), "Ash", { Size = 4.5, Color = c(110, 100, 135), Life = 0.6, LightEmission = 0, Transparency = 0.45, Accel = Vector3.new(0, 2, 0) })
	Vfx.Pack("Anime/Stars-01", CFrame.new(p), { Color = STAR, Size = 1 })
	Vfx.Pack("Loose/Black", CFrame.new(ground + Vector3.new(0, 0.3, 0)), { Size = 0.3, Count = 0.5 })
end

-- 붕괴 차징: 앞쪽 적 칸들에서 보랏빛이 시전자 쪽으로 끌려온다
function Fx.Pull(ctx: any)
	local Vfx = ctx.Vfx
	local hand = ctx.Hand("L")
	for i = 1, 5 do
		local from = ctx.Root.Position + ctx.Forward * (4 + i * 2) + Vector3.new(0, 0.5, 0)
		Vfx.Beam(from, hand, { Color = if i % 2 == 0 then VIOLET else DEEP, Width = 0.25, Life = 0.35 })
	end
	Vfx.Implode(hand, { Color = STAR, Radius = 4, Count = 10, Life = 0.3 })
	-- 예비: 손에 맺히는 보랏빛 응집 + 끌려오는 어둠
	fb(ctx, hand, "Charge", { Size = 2.6, Color = VIOLET, Life = 0.35, LightEmission = 0.5 })
	Vfx.Pack("Anime/Charge-01", CFrame.new(hand), { Color = VIOLET, Size = 0.6, Count = 0.4 })
	Vfx.Pack("Loose/BlackSwirl", CFrame.new(hand), { Size = 0.25, Count = 0.5 })
end

function Fx.PointSky(ctx: any)
	local tip = ctx.Tip() or Common.Head(ctx)
	ctx.Vfx.Pillar(tip, { Color = VIOLET, Height = 30, Width = 0.8, Life = 0.6 })
	ctx.Vfx.Flash(tip, { Color = STAR, Size = 3, Life = 0.16 })
	fb(ctx, tip, "Charge", { Size = 3.6, Color = VIOLET, Life = 0.4, LightEmission = 0.6 })
	fb(ctx, tip, "Bolt", { Size = 4, Color = STAR, Life = 0.25, LightEmission = 0.7 })
	ctx.Vfx.Pack("Anime/Stars-01", CFrame.new(tip), { Color = STAR, Size = 0.6 })
end

-- 특이점: 대상 위 하늘에 거대한 빛의 검이 거꾸로 나타난다
local summoned: { [any]: Model } = {}

-- 2026-10-03 사용자: 떨어지는 검을 퀘이사 무기(블렌더 대검)로 — 손에 든 대검 조각을 복제해 2.2배로 키우고 거꾸로(끝이 아래) 세운다.
-- 무기가 없으면(구경 등) 예전 빛의 검 조각으로
local GIANT = 2.2
-- 모델을 피벗 기준으로 k 배(부품 크기·자리 모두)
local function scaleModel(model: Model, k: number)
	local pivot = model:GetPivot()
	for _, p in model:GetDescendants() do
		if p:IsA("BasePart") then
			local rel = pivot:ToObjectSpace(p.CFrame)
			p.Size *= k
			p.CFrame = pivot * (CFrame.new(rel.Position * k) * rel.Rotation)
		end
	end
end

--[[
	2026-10-03 단계 연출(사양: 특이점은 소모한 질량에 따라 3단계로 연출과 범위가 바뀜). ctx.Stage = 범위 단계 + 1
	  1단계  검을 상대 위에 소환해 내려찍음
	  2단계  큰 검 — 빔을 쏜 뒤 내려찍음(SingularityBeam)
	  3단계  아주 큰 검 — 빔 뒤 파동이 퍼지도록 내려찍음(SingularityHit 의 파동)
	ctx.Vfx 는 단계만큼 이미 커져 있다(CombatDirector). 검 모델 크기만 여기서 단계로 키운다
]]
local SWORD_STAGE = { 1, 1.4, 1.9 }

function Fx.SummonSword(ctx: any)
	local Vfx = ctx.Vfx
	local S = SWORD_STAGE[ctx.Stage or 1] or SWORD_STAGE[#SWORD_STAGE]
	local top = ctx.Target + Vector3.new(0, 14 * S, 0)
	local model = if ctx.Weapons then ctx.Weapons:ClonePiece("W") else nil
	if model then
		model.Name = "SingularitySword"
		for _, p in model:GetDescendants() do
			if p:IsA("BasePart") and p.Name ~= "Grip" then
				p.CastShadow = false
				p.Transparency = math.max(p.Transparency, 0.08)
			end
		end
		scaleModel(model, GIANT * S)
		-- 손잡이(원점)를 위에, 날끝(6.9 × 배율)이 아래로
		model:PivotTo(CFrame.new(top + Vector3.new(0, 6 * S, 0)) * CFrame.Angles(math.pi, 0, 0))
		local light = Instance.new("PointLight")
		light.Color, light.Range, light.Brightness = VIOLET, 18, 3
		light.Parent = model.PrimaryPart
	else
		model = Instance.new("Model")
		model.Name = "SingularitySword"
		local function piece(size: Vector3, off: Vector3, color: Color3, alpha: number)
			local p = Vfx.Part(size, CFrame.new(top + off), color)
			p.Transparency = alpha
			p.Parent = model
			return p
		end
		piece(Vector3.new(2.2, 11, 0.5), Vector3.new(0, -1, 0), VIOLET, 0.25)
		piece(Vector3.new(0.7, 11.5, 0.7), Vector3.new(0, -1, 0), STAR, 0.05)
		piece(Vector3.new(5, 0.8, 1.2), Vector3.new(0, 4.6, 0), DEEP, 0.1)
		piece(Vector3.new(0.9, 3, 0.9), Vector3.new(0, 6.4, 0), DEEP, 0.1)
	end
	if not ctx.Weapons then
		scaleModel(model, S)
	end
	-- 떨어질 거리(날끝이 땅에 박히게) — DropSword
	model:SetAttribute("Drop", 12.5 * S)
	model.Parent = Vfx.Folder()
	summoned[ctx.Actor] = model
	Vfx.Flash(top, { Color = VIOLET, Size = 4, Life = 0.18 })
	Vfx.Implode(top, { Color = STAR, Radius = 9, Count = 20, Life = 0.5 })
	-- 예비: 하늘의 포털에서 검이 나타난다(어둠 소용돌이 + 모으기 + 별)
	fb(ctx, top, "Charge", { Size = 9 * S, Color = VIOLET, Life = 0.55, LightEmission = 0.5, Transparency = 0.3 })
	Vfx.Pack("Anime/Portal-01", CFrame.lookAt(top, top - Vector3.yAxis), { Color = VIOLET, Size = 1.4 * S, Count = 0.6 })
	Vfx.Pack("Loose/BlackSwirl", CFrame.new(top), { Size = 0.6 * S, Count = 0.5 })
	Vfx.Pack("Anime/Stars-01", CFrame.new(top), { Color = STAR, Size = 1.2 * S })
end

-- 내려 긋는 손짓: 빛의 검이 떨어져 꽂힌다(0.25초)
function Fx.DropSword(ctx: any)
	local model = summoned[ctx.Actor]
	summoned[ctx.Actor] = nil
	if not model then
		return
	end
	local start = model:GetPivot()
	local goal = start - Vector3.new(0, model:GetAttribute("Drop") or 12.5, 0)
	local t0 = os.clock()
	task.spawn(function()
		while os.clock() - t0 < 0.25 do
			local k = ((os.clock() - t0) / 0.25) ^ 2
			model:PivotTo(start:Lerp(goal, k))
			task.wait()
		end
		model:PivotTo(goal)
		fb(ctx, goal.Position + Vector3.new(0, 6, 0), "Slash", { Size = 10, Color = STAR, Life = 0.2, LightEmission = 0.6, Transparency = 0.3 })
		task.wait(0.5)
		for _, p in model:GetChildren() do
			if p:IsA("BasePart") then
				p.Transparency = 1
			end
		end
		model:Destroy()
	end)
end

-- 2단계부터: 떠 있는 검에서 대상으로 빔(내려찍기 전)
function Fx.SingularityBeam(ctx: any)
	if (ctx.Stage or 1) < 2 then
		return
	end
	local Vfx = ctx.Vfx
	local S = SWORD_STAGE[ctx.Stage] or SWORD_STAGE[#SWORD_STAGE]
	local from = ctx.Target + Vector3.new(0, 14 * S - 4, 0)
	Vfx.Beam(from, ctx.Target, { Color = VIOLET, Width = 1.4, Life = 0.4 })
	Vfx.Flash(ctx.Target, { Color = STAR, Size = 3.5, Life = 0.18 })
	Vfx.Shockwave(Vector3.new(ctx.Target.X, ctx.Ground + 0.1, ctx.Target.Z), { Color = VIOLET, Radius = 4, Life = 0.3 })
	fb(ctx, from, "Charge", { Size = 6 * S, Color = VIOLET, Life = 0.4, LightEmission = 0.6 })
	fb(ctx, ctx.Target, "Impact", { Size = 6 * S, Color = STAR, Life = 0.3, LightEmission = 0.6 })
	Vfx.Pack("Anime/Charge-01", CFrame.new(from), { Color = VIOLET, Size = 1.2 * S, Count = 0.5 })
end

function Fx.SingularityHit(ctx: any, _ev: any, at: Vector3?)
	local Vfx = ctx.Vfx
	local p = at or ctx.Target
	local ground = Vector3.new(p.X, ctx.Ground, p.Z)
	-- 3단계: 내려찍은 자리에서 파동 셋이 차례로 퍼진다
	if (ctx.Stage or 1) >= 3 then
		for i, r in { 14, 20, 26 } do
			task.delay(0.1 * i, function()
				Vfx.Shockwave(ground + Vector3.new(0, 0.15, 0), { Color = if i == 2 then STAR else VIOLET, Radius = r, Life = 0.6 })
			end)
		end
	end
	Vfx.Flash(p, { Color = STAR, Size = 4, Life = 0.18, Brightness = 4 })
	Vfx.Shockwave(ground + Vector3.new(0, 0.1, 0), { Color = VIOLET, Radius = 10, Life = 0.55 })
	Vfx.Pillar(ground, { Color = VIOLET, Height = 16, Width = 3.5, Life = 0.5 })
	Common.Rubble(Vfx, ground, 14, c(120, 110, 140))
	for k = 0, 5 do
		Common.Crack(Vfx, ground, CFrame.fromAxisAngle(Vector3.new(0, 1, 0), k / 6 * math.pi * 2) * ctx.Forward, 5, DEEP, 1.2)
	end
	-- 타격·여운 층: 별빛 폭발 + 충격 플립북 + 땅 균열·어둠 소용돌이 팩, 그 뒤 연기
	local st = ctx.Stage or 1
	fb(ctx, p, "Impact", { Size = 7 + st * 2, Color = VIOLET, Life = 0.36, LightEmission = 0.6 })
	fb(ctx, p, "Wave", { Size = 10 + st * 3, Color = STAR, Life = 0.42, LightEmission = 0.5, Transparency = 0.55 })
	fb(ctx, ground + Vector3.new(0, 0.6, 0), "Ash", { Size = 5 + st * 2, Color = c(110, 100, 135), Life = 0.7, LightEmission = 0, Transparency = 0.45, Accel = Vector3.new(0, 2, 0) })
	Vfx.Pack("Anime/Stars-01", CFrame.new(p), { Color = STAR, Size = 1.3 })
	Vfx.Pack("Anime/Crack-01", CFrame.new(ground + Vector3.new(0, 0.2, 0)), { Color = VIOLET, Size = 1.6, Count = 0.6 })
	Vfx.Pack("Loose/BlackSwirl", CFrame.new(ground + Vector3.new(0, 1, 0)), { Size = 0.6, Count = 0.5 })
end

function Fx.InfallCut(ctx: any, _ev: any, at: Vector3?)
	local p = at or ctx.Target
	Common.Arc(ctx, ctx.Root.Position + Vector3.new(0, 0.6, 0), 85, 160, -30, { Radius = 5, Color = VIOLET, Core = STAR, Width = 1.1, Sweep = 0.05 })
	ctx.Vfx.Flash(p, { Color = VIOLET, Size = 3.5, Life = 0.14 })
	ctx.Vfx.Sparks(p, { Color = STAR, Count = 14 })
	ctx.Vfx.Implode(p, { Color = STAR, Radius = 3, Count = 8, Life = 0.3 })
	fb(ctx, p, "Slash", { Size = 5.5, Color = VIOLET, Life = 0.24, LightEmission = 0.6 })
	fb(ctx, p, "Impact", { Size = 4, Color = STAR, Life = 0.28, LightEmission = 0.6 })
	ctx.Vfx.Pack("Anime/Stars-01", CFrame.new(p), { Color = STAR, Size = 0.7 })
end

function Fx.Meditate(ctx: any)
	Common.Meditate(ctx.Vfx, Common.Feet(ctx), VIOLET)
	ctx.Vfx.Pack("Loose/Sparkles", CFrame.new(ctx.Root.Position), { Color = STAR, Size = 0.6, Count = 0.3 })
end

--[[
	2026-12-22 특이점 3타(사용자 Eclipse 모션 '칼 생성' 표시 + 말):
	  "첫 타에는 위에서 아래로 칼이 꽂히고, 둘째 타에선 적 열 끝에서 첫 열로 쭉 칼날이 한번 쓸고,
	   세번째 타격에선 적 두번째 열에 첫번째 행에서 쾅 하고 칼날로 검이 찍게"
	1타 SingularityBlade('칼 생성' 0.083초 뒤 딜) · 2타 SingularitySweep(2단계부터, 딜+0.12 → 0.35) ·
	3타 SingularitySlam(3단계, 딜+0.42 → 0.7). 사건 시각은 tools/anim/import_anim_place.luau AFTER 표.
	검 = 손에 든 대검을 키운 것(원점 = 쥐는 점, +Y = 날, -Z = 날이 향하는 쪽 — 무기 정의 그대로).
]]
local BLADE_LEN = 6.9 -- 대검 날끝(무기 공간 y)

-- 쥐는 점 grip, 날 방향 blade, 날이 향하는 쪽 edge 로 검을 세우는 CFrame
local function orient(grip: Vector3, blade: Vector3, edge: Vector3): CFrame
	local back = -edge
	return CFrame.fromMatrix(grip, blade:Cross(back), blade, back)
end

-- 키운 대검 한 자루(Len 속성 = 쥐는 점 → 날끝). 무기가 없으면(구경 등) 빛의 검 조각
local function bigSword(ctx: any, k: number): Model
	local model = if ctx.Weapons then ctx.Weapons:ClonePiece("W") else nil
	if model then
		for _, p in model:GetDescendants() do
			if p:IsA("BasePart") and p.Name ~= "Grip" then
				p.CastShadow = false
				p.Transparency = math.max(p.Transparency, 0.08)
			end
		end
		scaleModel(model, GIANT * k)
		model:SetAttribute("Len", BLADE_LEN * GIANT * k)
	else
		model = Instance.new("Model")
		local function piece(size: Vector3, y: number, color: Color3, alpha: number): BasePart
			local p = ctx.Vfx.Part(size * k, CFrame.new(0, y * k, 0), color)
			p.Transparency = alpha
			p.Parent = model
			return p
		end
		model.PrimaryPart = piece(Vector3.new(0.9, 3, 0.9), 0, DEEP, 0.1)
		piece(Vector3.new(5, 0.8, 1.2), 1.6, DEEP, 0.1)
		piece(Vector3.new(2.2, 11, 0.5), 7.5, VIOLET, 0.25)
		piece(Vector3.new(0.7, 11.5, 0.7), 7.5, STAR, 0.05)
		model:SetAttribute("Len", 13.2 * k)
	end
	model.Name = "SingularitySword"
	local light = Instance.new("PointLight")
	light.Color, light.Range, light.Brightness = VIOLET, 18, 3
	light.Parent = model.PrimaryPart or model:FindFirstChildWhichIsA("BasePart", true)
	model.Parent = ctx.Vfx.Folder()
	return model
end

-- dur 초 동안 fn(0→1), 끝나면 done
local function drive(dur: number, fn: (number) -> (), done: (() -> ())?)
	task.spawn(function()
		local t0 = os.clock()
		while os.clock() - t0 < dur do
			fn((os.clock() - t0) / dur)
			task.wait()
		end
		fn(1)
		if done then
			done()
		end
	end)
end

-- after 초 뒤 fade 초에 걸쳐 사라진다
local function fadeAway(model: Model, after: number, fade: number)
	task.delay(after, function()
		local parts, base = {}, {}
		for _, p in model:GetDescendants() do
			if p:IsA("BasePart") then
				table.insert(parts, p)
				base[p] = p.Transparency
			end
		end
		drive(fade, function(k)
			for _, p in parts do
				p.Transparency = base[p] + (1 - base[p]) * k
			end
		end, function()
			model:Destroy()
		end)
	end)
end

-- 적 진영 열(앞 → 뒤)의 앞 거리 u, 첫 행·끝 행의 옆 거리 v (FieldBox 축). 칸을 모르면 6×3 어림
local function enemyGrid(ctx: any, box: any): ({ number }, number, number)
	local us, vFirst, vLast = {}, nil, nil
	for i, t in ctx.EnemyTiles or {} do
		local d = t.Position - box.Base
		local u, v = d:Dot(box.F), d:Dot(box.R)
		if i == 1 then
			vFirst = v -- EnemyTiles 는 행 우선(1행 1열부터) — BattleClient
		end
		vLast = v
		local seen = false
		for _, x in us do
			if math.abs(x - u) < 1 then
				seen = true
				break
			end
		end
		if not seen then
			table.insert(us, u)
		end
	end
	table.sort(us)
	if #us == 0 or not vFirst or not vLast then
		us = {}
		for col = 1, 6 do
			us[col] = box.U0 + 4 + (col - 1) * 6
		end
		vFirst, vLast = box.V0 + 4, box.V1 - 4
	end
	return us, vFirst :: number, vLast :: number
end

-- 1타: 대상 위에 대검이 생겨 곧장 꽂힌다('칼 생성' → 0.083초 뒤 딜)
function Fx.SingularityBlade(ctx: any)
	local Vfx = ctx.Vfx
	local S = SWORD_STAGE[ctx.Stage or 1] or SWORD_STAGE[#SWORD_STAGE]
	local model = bigSword(ctx, S)
	local len = model:GetAttribute("Len") :: number
	local ground = Vector3.new(ctx.Target.X, ctx.Ground, ctx.Target.Z)
	local goal = orient(ground + Vector3.new(0, len * 0.8, 0), -Vector3.yAxis, ctx.Forward)
	local start = goal + Vector3.new(0, 10 * S, 0)
	model:PivotTo(start)
	local top = start.Position
	Vfx.Flash(top, { Color = VIOLET, Size = 4, Life = 0.14 })
	Vfx.Implode(top, { Color = STAR, Radius = 6, Count = 14, Life = 0.25 })
	Vfx.Pack("Anime/Portal-01", CFrame.lookAt(top, top - Vector3.yAxis), { Color = VIOLET, Size = 1.2 * S, Count = 0.5 })
	drive(0.083, function(k)
		model:PivotTo(start:Lerp(goal, k * k))
	end, function()
		fb(ctx, ground + Vector3.new(0, len * 0.4, 0), "Slash", { Size = 8 * S, Color = STAR, Life = 0.2, LightEmission = 0.6, Transparency = 0.3 })
	end)
	fadeAway(model, 0.6, 0.3)
end

-- 2타: 적 진영 끝 열에서 첫 열로 칼날이 낮게 한 번 쓸고 지나간다(0.23초, 날은 아군 쪽을 향해 눕힘)
function Fx.SingularitySweep(ctx: any)
	local Vfx = ctx.Vfx
	local box = Common.FieldBox(ctx)
	local us, vFirst, vLast = enemyGrid(ctx, box)
	local lo, hi = math.min(vFirst, vLast) - 4, math.max(vFirst, vLast) + 4
	local model = bigSword(ctx, 1)
	local len = model:GetAttribute("Len") :: number
	scaleModel(model, (hi - lo) / len)
	local u0, u1 = us[#us] + 4, us[1] - 4
	local function at(u: number): CFrame
		return orient(Common.BoxWorld(box, Vector3.new(u, lo, 1.3)), box.R, -box.F)
	end
	model:PivotTo(at(u0))
	Vfx.Flash(Common.BoxWorld(box, Vector3.new(u0, (lo + hi) / 2, 1.5)), { Color = VIOLET, Size = 5, Life = 0.16 })
	local last = -1
	drive(0.23, function(k)
		local u = u0 + (u1 - u0) * k
		model:PivotTo(at(u))
		-- 지나간 자리에 칼바람 잔상(0.05초마다)
		if k - last >= 0.2 then
			last = k
			local mid = Common.BoxWorld(box, Vector3.new(u, (lo + hi) / 2, 1.3))
			fb(ctx, mid, "Slash", { Size = (hi - lo) * 0.7, Color = VIOLET, Life = 0.22, LightEmission = 0.5, Transparency = 0.45 })
		end
	end)
	fadeAway(model, 0.3, 0.25)
end

-- 3타: 적 둘째 열, 첫 행 바깥에 선 대검이 날로 쾅 내려찍는다(0.28초 — 0.1 세움 → 0.18 내리침)
function Fx.SingularitySlam(ctx: any)
	local Vfx = ctx.Vfx
	local box = Common.FieldBox(ctx)
	local us, vFirst, vLast = enemyGrid(ctx, box)
	local u = us[math.min(2, #us)]
	local away = if vLast >= vFirst then 1 else -1 -- 첫 행 → 끝 행 쪽
	local pivotV = vFirst - away * 3.5
	local grip = Common.BoxWorld(box, Vector3.new(u, pivotV, 0.6))
	local model = bigSword(ctx, 1)
	local len = math.abs(vLast - vFirst) + 7 -- 첫 행 바깥에서 끝 행 너머까지
	scaleModel(model, len / (model:GetAttribute("Len") :: number))
	local up, dir = Vector3.yAxis, box.R * away
	local function pose(theta: number): CFrame
		local cs, sn = math.cos(theta), math.sin(theta)
		return orient(grip, up * cs + dir * sn, dir * cs - up * sn)
	end
	model:PivotTo(pose(0))
	Vfx.Flash(grip + Vector3.new(0, len * 0.6, 0), { Color = VIOLET, Size = 5, Life = 0.18 })
	Vfx.Pillar(grip, { Color = VIOLET, Height = len, Width = 1.2, Life = 0.3 })
	task.delay(0.1, function()
		drive(0.18, function(k)
			model:PivotTo(pose(math.rad(90) * k * k))
		end, function()
			-- 날이 닿은 줄을 따라 충격파·균열·돌 조각
			for i = 0, 4 do
				local p = Common.BoxWorld(box, Vector3.new(u, pivotV + away * len * (0.2 + 0.18 * i), 0))
				Vfx.Shockwave(p + Vector3.new(0, 0.12, 0), { Color = if i % 2 == 0 then VIOLET else STAR, Radius = 5, Life = 0.45 })
				Common.Rubble(Vfx, p, 5, c(120, 110, 140))
			end
			Common.Crack(Vfx, Common.BoxWorld(box, Vector3.new(u, pivotV, 0.05)), dir, len, DEEP, 1.4)
			Vfx.Flash(Common.BoxWorld(box, Vector3.new(u, pivotV + away * len * 0.5, 1)), { Color = STAR, Size = 5, Life = 0.16, Brightness = 4 })
		end)
	end)
	fadeAway(model, 0.75, 0.3)
end

-- 2·3타 대상마다: 작은 섬광 + 불꽃 + 충격 플립북
function Fx.SingularityCut(ctx: any, _ev: any, at: Vector3?)
	local p = at or ctx.Target
	ctx.Vfx.Flash(p, { Color = STAR, Size = 3, Life = 0.14 })
	ctx.Vfx.Sparks(p, { Color = VIOLET, Count = 12 })
	fb(ctx, p, "Impact", { Size = 5, Color = VIOLET, Life = 0.3, LightEmission = 0.6 })
end

return Fx
