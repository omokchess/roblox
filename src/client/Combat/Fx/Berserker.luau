--!strict
--[[
	Fx/Berserker — 전쟁광 이펙트. (2026-12-24, 회사/지시/전쟁광_모션_1.md)
	두 칼의 자취 색이 다르다: 클레이모어 = 차가운 흰 회색(STEEL), 버스터 = 검붉음(BLOOD). 칼 자취 자체는 무기 Trail(WeaponDefinitions 의 dual).
	  · 연타 매 타(Flurry) = 칼끝이 지나간 쪽(사건 vx·vy·vz)으로 그은 가는 줄 + 짧은 불티만. 화면 흔들림도 작다.
	  · 20타(CrossHit)만 크게: 두 궤적이 X 로 겹쳐 터진다.
	  · 천지개벽: 박는 순간 갈라짐(PlungeHit) → 젖히는 동안 땅이 삐걱(GroundCreak) → 3×3 칸 땅 판이 솟아 뒤집혔다 떨어진다(GroundTurn).
	흰 섬광은 0.1초 안쪽. 피 그림 없음. 소리는 청의 검사가 쓰는 쇳소리 하나를 높이만 바꿔 쓴다.
	사건 이름은 모션(Motions/Berserker)의 Fx n / Hit fx 와 짝 — tools/combat/check_fx.py.
]]
local Common = require(script.Parent.Common)
local c = Common.c

local STEEL, STEEL_CORE = c(196, 208, 222), c(240, 244, 250)
local BLOOD, BLOOD_CORE = c(140, 18, 26), c(255, 120, 96)
local EMBER = c(255, 150, 80)
local EARTH, EARTH_DARK = c(112, 98, 82), c(54, 46, 40)
local CHING = 9119742466 -- 쇳소리(Fx/AzureBlade 의 SOUND.Ching)
local PITCH = 6 -- 칸 간격

local Fx = {}

-- 이 칸(W 오른손 · O 다른 손)에 든 칼이 버스터인가
local function buster(ctx: any, slot: string?): boolean
	local riot = ctx.Weapons ~= nil and ctx.Weapons.Def.Id == "WarRiot"
	return riot == ((slot or "W") == "W")
end

local function tint(ctx: any, slot: string?): (Color3, Color3)
	if buster(ctx, slot) then
		return BLOOD, BLOOD_CORE
	end
	return STEEL, STEEL_CORE
end

-- 캐릭터 공간 방향(x 오른쪽 · y 위 · −z 적) → 월드
local function world(ctx: any, v: { number }): Vector3
	local f = ctx.Forward
	return (f:Cross(Vector3.yAxis) * v[1] + Vector3.yAxis * v[2] - f * v[3]).Unit
end

-- 대상을 지나가는 가는 베기 줄: 앞뒤로 len 씩
local function cut(ctx: any, at: Vector3, dir: Vector3, color: Color3, len: number, width: number, life: number)
	ctx.Vfx.Beam(at - dir * len, at + dir * len, { Color = color, Width = width, Life = life })
end

-- 칼끝 바로 아래 땅
local function tipGround(ctx: any, slot: string?): Vector3
	local tip = ctx.Tip(slot) or (ctx.Root.Position + ctx.Forward * 5)
	return Vector3.new(tip.X, ctx.Ground + 0.1, tip.Z)
end

--=== 대기·반응 ===--

-- 날 끝이 땅에 툭
function Fx.TipDust(ctx: any)
	local at = tipGround(ctx)
	Common.Rubble(ctx.Vfx, at + Vector3.new(0, 0.2, 0), 4, EARTH)
	ctx.Vfx.Ring(CFrame.new(at), { R0 = 0.2, R1 = 1.4, Color = EARTH, Life = 0.25, Width = 0.12, Height = 0.05 })
	ctx.Sound(CHING, 0.12, 0.6)
end

-- 날을 타고 빛 한 점이 오른다
function Fx.Glint(ctx: any)
	local tip = ctx.Tip()
	if tip then
		local color = tint(ctx)
		ctx.Vfx.Flash(tip, { Color = color, Size = 1.4, Life = 0.1, Brightness = 2 })
	end
end

function Fx.Touchdown(ctx: any)
	local feet = Common.Feet(ctx)
	ctx.Vfx.Ring(CFrame.new(feet + Vector3.new(0, 0.12, 0)), { R0 = 0.6, R1 = 2.6, Color = EARTH, Life = 0.3, Width = 0.18, Height = 0.06 })
	Common.Rubble(ctx.Vfx, feet + Vector3.new(0, 0.3, 0), 5, EARTH)
end

-- 칼로 막는 순간: 날 가운데에서 불꽃
function Fx.Parry(ctx: any)
	local base, tip = ctx.Base(), ctx.Tip()
	local at = if base and tip then base:Lerp(tip, 0.35) else ctx.Root.Position + ctx.Forward * 1.6
	local color, core = tint(ctx)
	ctx.Vfx.Sparks(at, { Color = core, Count = 12, Speed = 18, Size = 0.45, Lifetime = 0.35 })
	ctx.Vfx.Ring(CFrame.lookAt(at, at + ctx.Forward), { R0 = 0.3, R1 = 2.2, Color = color, Life = 0.22, Width = 0.14, Facing = true })
	ctx.Sound(CHING, 0.35, if buster(ctx) then 0.75 else 1.15)
end

-- 비껴 선 발자국
function Fx.Sidestep(ctx: any)
	local feet = Common.Feet(ctx)
	local side = ctx.Forward:Cross(Vector3.yAxis)
	for i = 0, 2 do
		ctx.Vfx.Burst(feet - side * (i * 0.7) + Vector3.new(0, 0.2, 0), { Count = 3, Color = EARTH, Size = 0.22, Speed = 7, Gravity = 40, Life = 0.4, Dir = side + Vector3.new(0, 0.6, 0), Spread = 25 })
	end
end

-- 숨: 질서는 곧은 흰 고리 하나, 폭동은 발밑에서 검붉은 기운이 느리게 오른다
function Fx.Breath(ctx: any)
	local feet = Common.Feet(ctx) + Vector3.new(0, 0.15, 0)
	local color, core = tint(ctx)
	ctx.Vfx.Ring(CFrame.new(feet), { R0 = 3.2, R1 = 1.0, Color = color, Life = 0.9, Width = 0.12, Height = 0.05 })
	ctx.Vfx.Sparks(feet, { Color = core, Count = 8, Speed = 5, MinSpeed = 2, Size = 0.3, Lifetime = 0.9 })
	task.delay(0.6, function()
		ctx.Vfx.Ring(CFrame.new(feet), { R0 = 1.0, R1 = 3.6, Color = color, Life = 1.0, Width = 0.1, Height = 0.05 })
	end)
end

--=== 한 번 치는 스킬 ===--

-- 탈류·헤베스·약식 참살: 가는 초승달 하나
function Fx.CutHit(ctx: any, _ev: any, at: Vector3)
	local color, core = tint(ctx)
	local tip, base = ctx.Tip(), ctx.Base()
	local dir = if tip and base then (tip - base).Unit else ctx.Forward
	local across = (dir - ctx.Forward * dir:Dot(ctx.Forward))
	across = if across.Magnitude > 0.1 then across.Unit else Vector3.yAxis
	cut(ctx, at, across, color, 2.6, 0.22, 0.16)
	ctx.Vfx.Sparks(at, { Color = core, Count = 7, Speed = 16, Size = 0.4, Lifetime = 0.3 })
	if Common.Once(ctx, "Cut", 0.3) then
		ctx.Sound(CHING, 0.3, if buster(ctx) then 0.8 else 1.25)
	end
end

-- 에스토카다: 칼끝에서 곧은 줄기가 두 칸을 꿰뚫는다
function Fx.ThrustHit(ctx: any, _ev: any, at: Vector3)
	if Common.Once(ctx, "Thrust", 0.4) then
		local from = ctx.Base() or ctx.Root.Position + ctx.Forward * 2
		ctx.Vfx.Thrust(from, ctx.Forward, { Length = 13, Width = 0.3, Color = STEEL, Life = 0.26 })
		ctx.Sound(CHING, 0.4, 1.4)
	end
	ctx.Vfx.Ring(CFrame.lookAt(at, at + ctx.Forward), { R0 = 0.3, R1 = 2.4, Color = STEEL, Life = 0.24, Width = 0.16, Facing = true })
	ctx.Vfx.Sparks(at, { Color = STEEL_CORE, Count = 9, Speed = 20, Size = 0.45, Lifetime = 0.35 })
end

-- 내려찍기: 칼이 떨어진 줄을 따라 땅이 두 칸 갈라진다
function Fx.SlamHit(ctx: any, _ev: any, at: Vector3)
	if Common.Once(ctx, "Slam", 0.4) then
		local ground = tipGround(ctx)
		local foot = Common.Feet(ctx) + ctx.Forward * 2.5 + Vector3.new(0, 0.1, 0)
		Common.Crack(ctx.Vfx, foot, ctx.Forward, 11, EARTH_DARK, 1.0)
		for _, turn in { -28, 28 } do
			Common.Crack(ctx.Vfx, ground, CFrame.fromAxisAngle(Vector3.yAxis, math.rad(turn)) * ctx.Forward, 4, EARTH_DARK, 0.9)
		end
		Common.Rubble(ctx.Vfx, ground + Vector3.new(0, 0.4, 0), 14, EARTH)
		ctx.Vfx.Ring(CFrame.new(ground), { R0 = 0.6, R1 = 5, Color = BLOOD, Life = 0.3, Width = 0.3, Height = 0.1 })
		ctx.Sound(CHING, 0.4, 0.45)
	end
	ctx.Vfx.Sparks(at, { Color = BLOOD_CORE, Count = 8, Speed = 18, Size = 0.5, Lifetime = 0.35 })
end

-- 끌려오는 날이 긁는 자국(ev.d 초)
function Fx.Drag(ctx: any, ev: any)
	local n = math.max(2, math.floor((ev.d or 0.3) / 0.05))
	for i = 0, n do
		task.delay(i * 0.05, function()
			local at = tipGround(ctx)
			ctx.Vfx.Burst(at, { Count = 2, Color = EMBER, Size = 0.14, Speed = 9, Gravity = 30, Life = 0.25, Dir = -ctx.Forward + Vector3.new(0, 0.8, 0), Spread = 30, Material = Enum.Material.Neon })
		end)
	end
	ctx.Sound(CHING, 0.18, 0.5)
end

-- 올려치기: 땅에서 위로 솟는 초승달 하나
function Fx.UpHit(ctx: any, _ev: any, at: Vector3)
	if Common.Once(ctx, "Up", 0.4) then
		Common.Arc(ctx, ctx.Root.Position + ctx.Forward * 1.5, -18, -70, 100, { Radius = 6, Color = BLOOD, Core = BLOOD_CORE, Width = 0.7, Sweep = 0.05, Life = 0.26 })
		Common.Rubble(ctx.Vfx, Common.Feet(ctx) + ctx.Forward * 4 + Vector3.new(0, 0.3, 0), 8, EARTH)
		ctx.Sound(CHING, 0.35, 0.7)
	end
	cut(ctx, at, Vector3.yAxis, BLOOD, 2.8, 0.24, 0.18)
	ctx.Vfx.Sparks(at, { Color = BLOOD_CORE, Count = 8, Speed = 18, Size = 0.45, Lifetime = 0.35 })
end

--=== 천지개벽 ===--

function Fx.Leap(ctx: any)
	local feet = Common.Feet(ctx)
	Common.Rubble(ctx.Vfx, feet + Vector3.new(0, 0.3, 0), 9, EARTH)
	ctx.Vfx.Ring(CFrame.new(feet + Vector3.new(0, 0.12, 0)), { R0 = 0.8, R1 = 4, Color = EARTH, Life = 0.3, Width = 0.25, Height = 0.08 })
end

-- 날이 땅에 박힌다(타격): 박힌 자리에서 사방으로 금
function Fx.PlungeHit(ctx: any, _ev: any, at: Vector3)
	if Common.Once(ctx, "Plunge", 0.6) then
		local ground = tipGround(ctx)
		for i = 0, 6 do
			Common.Crack(ctx.Vfx, ground, CFrame.fromAxisAngle(Vector3.yAxis, math.rad(-75 + i * 25)) * ctx.Forward, 7 - math.abs(i - 3), EARTH_DARK, 0.9)
		end
		Common.Rubble(ctx.Vfx, ground + Vector3.new(0, 0.3, 0), 12, EARTH)
		ctx.Vfx.Flash(ground + Vector3.new(0, 0.5, 0), { Color = EMBER, Size = 3, Life = 0.1, Brightness = 3 })
		ctx.Sound(CHING, 0.45, 0.4)
	end
	ctx.Vfx.Sparks(at, { Color = BLOOD_CORE, Count = 7, Speed = 16, Size = 0.45, Lifetime = 0.35 })
end

-- 뒤집을 3×3 칸: 진짜 적 진영 칸 가운데 대상 둘레 한 칸까지. 칸을 모르면(전시장·관전) 대상 둘레를 어림한다
type Slab = { At: Vector3, Size: Vector3, Color: Color3 }
local function slabs(ctx: any): { Slab }
	local mid = ctx.Target
	local out: { Slab } = {}
	for _, tile in ctx.EnemyTiles or {} do
		local d = tile.Position - mid
		if math.max(math.abs(d.X), math.abs(d.Z)) < PITCH * 1.6 then
			table.insert(out, { At = Vector3.new(tile.Position.X, ctx.Ground, tile.Position.Z), Size = Vector3.new(tile.Size.X * 0.94, 0.9, tile.Size.Z * 0.94), Color = tile.Color })
		end
	end
	if #out == 0 then
		local f, r = ctx.Forward, ctx.Forward:Cross(Vector3.yAxis)
		for x = -1, 1 do
			for y = -1, 1 do
				local p = mid + f * (x * PITCH) + r * (y * PITCH)
				table.insert(out, { At = Vector3.new(p.X, ctx.Ground, p.Z), Size = Vector3.new(5.4, 0.9, 5.4), Color = EARTH })
			end
		end
	end
	return out
end

-- 자루를 젖히는 동안(ev.d 초) 칸 판들이 조금씩 들썩인다
function Fx.GroundCreak(ctx: any, ev: any)
	for _, s in slabs(ctx) do
		local p = ctx.Vfx.Part(s.Size, CFrame.new(s.At - Vector3.new(0, 0.5, 0)), s.Color)
		p.Material = Enum.Material.Slate
		local seed = math.random() * 6
		ctx.Vfx.Timed(ev.d or 0.3, function(alpha: number)
			p.CFrame = CFrame.new(s.At + Vector3.new(0, -0.5 + 0.45 * alpha, 0)) * CFrame.Angles(math.sin(seed + alpha * 22) * 0.03 * alpha, 0, math.cos(seed + alpha * 19) * 0.03 * alpha)
		end, function()
			p:Destroy()
		end)
	end
	ctx.Sound(CHING, 0.2, 0.35)
end

-- 땅이 뒤집힌다: 칼에 가까운 판부터 차례로 솟아 앞으로 넘어가며 뒤집혔다가 떨어진다. 쓰는 사람 바로 앞의 판은 낮게(몸을 가리지 않게)
function Fx.GroundTurn(ctx: any)
	local feet = Common.Feet(ctx)
	local f, r = ctx.Forward, ctx.Forward:Cross(Vector3.yAxis)
	for _, s in slabs(ctx) do
		local far = (s.At - feet):Dot(f)
		local side = (s.At - ctx.Target):Dot(r)
		local tall = if far < 3 then 0.06 else math.clamp((far - 1) / 8, 0.3, 1) -- 발밑·등 뒤 칸은 들썩이기만
		local wait = math.clamp((far - 3) / PITCH, 0, 3) * 0.05
		local life = 0.62 + 0.14 * tall
		local tip = if far < 3 then 0 elseif tall > 0.7 then math.pi else math.pi * 0.2 -- 먼 판은 통째로 뒤집히고 바로 앞 판은 앞이 들려 기울기만
		local lean = if far < 3 then 0 else -side / PITCH * 0.35
		task.delay(wait, function()
			local p = ctx.Vfx.Part(s.Size, CFrame.new(s.At), s.Color)
			p.Material = Enum.Material.Slate
			local under = ctx.Vfx.Part(s.Size * Vector3.new(0.9, 1.1, 0.9), CFrame.new(s.At), EARTH_DARK) -- 판 밑에 딸려 올라온 흙
			under.Material = Enum.Material.Ground
			ctx.Vfx.Timed(life, function(alpha: number)
				local y = 5.2 * tall * 4 * alpha * (1 - alpha) ^ 1.15
				local turn = tip * math.min(1, alpha * 1.15)
				local spin = CFrame.fromAxisAngle(r, -turn) * CFrame.fromAxisAngle(f, lean * math.sin(alpha * math.pi))
				local cf = CFrame.new(s.At + f * (1.2 * alpha * tall) + Vector3.new(0, y, 0)) * spin
				p.CFrame = cf
				under.CFrame = cf * CFrame.new(0, -0.75, 0)
				if alpha > 0.86 then -- 떨어진 뒤 땅으로 스며든다
					local k = (alpha - 0.86) / 0.14
					p.Transparency, under.Transparency = k, k
				end
			end, function()
				p:Destroy()
				under:Destroy()
			end)
			Common.Rubble(ctx.Vfx, s.At + Vector3.new(0, 0.5, 0), 5, EARTH)
			task.delay(life * 0.86, function()
				ctx.Vfx.Ring(CFrame.new(s.At + Vector3.new(0, 0.15, 0)), { R0 = 1.5, R1 = 4, Color = EARTH, Life = 0.25, Width = 0.25, Height = 0.08 })
			end)
		end)
	end
	ctx.Sound(CHING, 0.5, 0.3)
end

--=== 참살 ===--

-- 등에서 칼을 뽑는 소리·불티(ev.d 초): 왼 어깨 너머 뽑히는 날을 따라
function Fx.Scrape(ctx: any, ev: any)
	local d = ev.d or 0.4
	local n = math.max(3, math.floor(d / 0.06))
	for i = 0, n do
		task.delay(d * i / n, function()
			local at = ctx.Base("O") or Common.Head(ctx)
			ctx.Vfx.Burst(at, { Count = 2, Color = EMBER, Size = 0.12, Speed = 7, Gravity = 35, Life = 0.3, Material = Enum.Material.Neon })
			if i % 2 == 0 then
				ctx.Sound(CHING, 0.1, 0.55 + 0.35 * i / n)
			end
		end)
	end
end

-- 두 대검을 늘어뜨린 순간: 두 날 끝에 제 색 빛이 한 번
function Fx.Unveil(ctx: any)
	for _, slot in { "W", "O" } do
		local color = tint(ctx, slot)
		local tip = ctx.Tip(slot)
		if tip then
			ctx.Vfx.Flash(tip, { Color = color, Size = 1.6, Life = 0.1, Brightness = 2 })
		end
	end
	ctx.Sound(CHING, 0.35, 0.9)
end

function Fx.Launch(ctx: any)
	local feet = Common.Feet(ctx)
	ctx.Vfx.Burst(feet + Vector3.new(0, 0.3, 0), { Count = 8, Color = EARTH, Size = 0.3, Speed = 16, Gravity = 50, Life = 0.5, Dir = -ctx.Forward + Vector3.new(0, 0.5, 0), Spread = 30, Material = Enum.Material.Slate })
end

-- 1~19타: 맞은 자리마다 가는 줄 하나와 짧은 불티. 두 칼을 같이 휘두르는 12·19타는 줄 둘
function Fx.Flurry(ctx: any, ev: any, at: Vector3)
	local dir = world(ctx, { ev.vx or 1, ev.vy or 0, ev.vz or 0 })
	local color, core = tint(ctx, ev.slot)
	local jitter = Vector3.new(math.random() - 0.5, math.random() - 0.5, math.random() - 0.5) * 1.2
	cut(ctx, at + jitter, dir, color, 2.4 + 0.05 * ev.i, 0.13, 0.12)
	if ev.i == 12 or ev.i == 19 then
		local other = tint(ctx, if ev.slot == "W" then "O" else "W")
		local mirror = dir - ctx.Forward:Cross(Vector3.yAxis) * (2 * dir:Dot(ctx.Forward:Cross(Vector3.yAxis)))
		cut(ctx, at + jitter, mirror, other, 2.4, 0.13, 0.12)
	end
	ctx.Vfx.Sparks(at + jitter, { Color = core, Count = 3, Speed = 14, Size = 0.28, Lifetime = 0.2, MinSpeed = 6 })
	if Common.Once(ctx, "Flurry" .. ev.i, 0.4) then
		-- 같은 소리를 타마다 조금씩 높이고 살짝 흔든다(버스터는 낮게)
		ctx.Sound(CHING, 0.16, (if buster(ctx, ev.slot) then 0.8 else 1.1) + 0.02 * ev.i + (math.random() - 0.5) * 0.08)
	end
end

-- 20타: 두 궤적이 X 로 겹쳐 적 진영 전체를 가른다
function Fx.CrossHit(ctx: any, _ev: any, at: Vector3)
	local f = ctx.Forward
	local r = f:Cross(Vector3.yAxis)
	if Common.Once(ctx, "Cross", 0.6) then
		local mid = ctx.Root.Position + f * 5
		for i, s in { { "W", 38 }, { "O", -38 } } do
			local color, core = tint(ctx, s[1] :: string)
			Common.Arc(ctx, mid, s[2] :: number, 112, -52, { Radius = 8.5, Color = color, Core = core, Width = 1.0, Sweep = 0.05, Life = 0.34, Segments = 20 })
			-- 적 진영 바닥 전체에 큰 X
			local a = Common.FieldArea(ctx)
			local sign = if i == 1 then 1 else -1
			local p0, p1 = Common.AreaAt(a, a.U0, a.V0 * sign, 0.3), Common.AreaAt(a, a.U1, a.V1 * sign, 0.3)
			ctx.Vfx.Beam(Vector3.new(p0.X, ctx.Ground + 0.3, p0.Z), Vector3.new(p1.X, ctx.Ground + 0.3, p1.Z), { Color = color, Width = 0.3, Life = 0.32 })
			Common.Crack(ctx.Vfx, Vector3.new(p0.X, ctx.Ground + 0.1, p0.Z), p1 - p0, (p1 - p0).Magnitude, EARTH_DARK, 1.0)
		end
		ctx.Vfx.Flash(mid, { Color = STEEL_CORE, Size = 7, Life = 0.09, Brightness = 5 })
		ctx.Vfx.Ring(CFrame.new(Common.Feet(ctx) + f * 5 + Vector3.new(0, 0.2, 0)), { R0 = 1, R1 = 11, Color = BLOOD, Life = 0.4, Width = 0.5, Height = 0.15 })
		Common.Rubble(ctx.Vfx, Common.Feet(ctx) + f * 5 + Vector3.new(0, 0.5, 0), 16, EARTH)
		ctx.Sound(CHING, 0.7, 0.55)
		ctx.Sound(CHING, 0.5, 1.3)
	end
	cut(ctx, at, (Vector3.yAxis + r).Unit, STEEL, 4, 0.4, 0.26)
	cut(ctx, at, (Vector3.yAxis - r).Unit, BLOOD, 4, 0.4, 0.26)
	ctx.Vfx.Sparks(at, { Color = EMBER, Count = 14, Speed = 26, Size = 0.55, Lifetime = 0.45 })
end

-- 칼을 등에 거는 딸깍
function Fx.Sling(ctx: any)
	local at = Common.Head(ctx) - ctx.Forward * 0.6
	ctx.Vfx.Sparks(at, { Color = STEEL_CORE, Count = 4, Speed = 8, Size = 0.25, Lifetime = 0.2, MinSpeed = 3 })
	ctx.Sound(CHING, 0.25, 0.8)
end

return Fx
