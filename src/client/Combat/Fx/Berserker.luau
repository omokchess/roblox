--!strict
--[[
	Fx/Berserker — 전쟁광 이펙트. (2026-12-24, 회사/지시/전쟁광_모션_2.md)
	두 칼의 자취 색이 다르다: 츠바이핸더(Claymore) = 차가운 흰 회색(STEEL), 버스터(Bloodsword) = 검붉음(BLOOD). 칼 자취 자체는 무기 Trail(WeaponDefinitions 의 dual).
	  · 천지개벽: 쾅(Thud) → 끌기(Drag) → 땅이 떨림(Strain) → 줄을 따라 다섯 칸 뻗는 한 줄기 초승달(KaiHit) → 뒤따라 긴 금 · 맞은 행의 다섯 칸이 가까운 판부터 차례로 들썩.
	  · 난무(Carnage): 타마다(Flurry) 칼끝이 지나간 쪽(사건 vx·vy·vz)으로 그은 가는 줄 + 짧은 불티만. 20타(CrossHit)만 크게 — 진영 바닥 전체에 X.
	    컷신 카메라(Cutscene): 뽑는 손 → 늘어뜨리고 고개 듦 → 낮고 넓은 옆 한 샷 → 아래에서 올려다봄 → 위에서 내려다봄. 모션에 Cutscene = true 가 있어야 듣는다.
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

-- 버스터가 어깨에 툭 얹힌다: 어깨에서 쇳소리와 불티 조금, 무게에 발밑이 한 번 눌린다
function Fx.Settle(ctx: any)
	local shoulder = ctx.Root.Position + ctx.Forward:Cross(Vector3.yAxis) * 1.1 + Vector3.new(0, 1.1, 0)
	ctx.Vfx.Sparks(shoulder, { Color = BLOOD_CORE, Count = 4, Speed = 7, Size = 0.22, Lifetime = 0.2, MinSpeed = 3 })
	ctx.Vfx.Ring(CFrame.new(Common.Feet(ctx) + Vector3.new(0, 0.12, 0)), { R0 = 0.8, R1 = 2.2, Color = EARTH, Life = 0.28, Width = 0.14, Height = 0.05 })
	ctx.Sound(CHING, 0.2, 0.55)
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

-- 탈류·헤베스·스왑: 가는 초승달 하나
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

-- ① 쾅: 내려놓은 칼끝 자리가 내려앉으며 짧은 금이 사방으로
function Fx.Thud(ctx: any)
	local ground = tipGround(ctx)
	for _, turn in { 20, 95, 160, 235, 310 } do
		Common.Crack(ctx.Vfx, ground, CFrame.fromAxisAngle(Vector3.yAxis, math.rad(turn)) * ctx.Forward, 2.6, EARTH_DARK, 0.9)
	end
	Common.Rubble(ctx.Vfx, ground + Vector3.new(0, 0.3, 0), 10, EARTH)
	ctx.Vfx.Ring(CFrame.new(ground), { R0 = 0.5, R1 = 3.4, Color = EARTH, Life = 0.28, Width = 0.25, Height = 0.08 })
	ctx.Sound(CHING, 0.4, 0.35)
end

-- ③ 힘을 주는 동안(ev.d 초): 발밑과 칼끝 둘레의 잔돌이 점점 높이 튄다
function Fx.Strain(ctx: any, ev: any)
	local d = ev.d or 0.4
	for i = 0, math.floor(d / 0.06) do
		task.delay(i * 0.06, function()
			local k = i * 0.06 / d
			for _, at in { Common.Feet(ctx), tipGround(ctx) } do
				local off = Vector3.new(math.random() - 0.5, 0, math.random() - 0.5) * 3.4
				ctx.Vfx.Burst(at + off + Vector3.new(0, 0.1, 0), { Count = 1, Color = EARTH, Size = 0.16 + 0.12 * k, Speed = 5 + 8 * k, Gravity = 60, Life = 0.35, Dir = Vector3.yAxis, Spread = 12, Material = Enum.Material.Slate })
			end
		end)
	end
	ctx.Sound(CHING, 0.16, 0.3)
end

-- 들썩일 다섯 칸: 진짜 적 진영 칸 가운데 대상이 선 행, 대상부터 앞으로 다섯(판정 Line 5 와 같이 끝에 걸리면 창을 당긴다). 칸을 모르면(전시장·관전) 어림한다
type Slab = { At: Vector3, Size: Vector3, Color: Color3 }
local function slabs(ctx: any): { Slab }
	local mid, f = ctx.Target, ctx.Forward
	local r = f:Cross(Vector3.yAxis)
	local row: { any } = {}
	for _, tile in ctx.EnemyTiles or {} do
		if math.abs((tile.Position - mid):Dot(r)) < PITCH / 2 then
			table.insert(row, tile)
		end
	end
	table.sort(row, function(a, b)
		return a.Position:Dot(f) < b.Position:Dot(f)
	end)
	local from = 1
	while from <= #row - 5 and (row[from].Position - mid):Dot(f) < -PITCH / 2 do
		from += 1
	end
	local out: { Slab } = {}
	for i = from, math.min(from + 4, #row) do
		local tile = row[i]
		table.insert(out, { At = Vector3.new(tile.Position.X, ctx.Ground, tile.Position.Z), Size = Vector3.new(tile.Size.X * 0.94, 0.9, tile.Size.Z * 0.94), Color = tile.Color })
	end
	if #out == 0 then
		for i = 0, 4 do
			local p = mid + f * (i * PITCH)
			table.insert(out, { At = Vector3.new(p.X, ctx.Ground, p.Z), Size = Vector3.new(5.4, 0.9, 5.4), Color = EARTH })
		end
	end
	return out
end

-- ④ 화악(타격): 칼이 오른 길 그대로 한 줄기 긴 초승달이 줄을 따라 다섯 칸(30스터드), 15도로 올라가며 뻗는다(0.34초).
-- 뒤따라 그 밑 땅에 긴 금이 달리고, 맞은 행의 다섯 칸이 가까운 판부터 물결처럼 번갈아 기울며 들썩인다
local KAI_LEN, KAI_RISE = PITCH * 5, 15
local KAI_R, KAI_BOW = 86, 20 -- 큰 원의 한 토막: 반지름 · 벌어진 각(시위 = 2R·sin(10도) ≒ 30)
function Fx.KaiHit(ctx: any, _ev: any, at: Vector3)
	if Common.Once(ctx, "Kai", 0.6) then
		local f = ctx.Forward
		local feet = Common.Feet(ctx)
		local start = feet + f * 1.5 + Vector3.new(0, 1.5, 0)
		local from = KAI_RISE - 90 - KAI_BOW / 2 -- 시위가 KAI_RISE 도로 오르는 토막의 첫 각
		local center = start - (f * math.cos(math.rad(from)) + Vector3.yAxis * math.sin(math.rad(from))) * KAI_R
		Common.Arc(ctx, center, 0, from, from + KAI_BOW, { Radius = KAI_R, Color = BLOOD, Core = BLOOD_CORE, Width = 1.7, Depth = 0.1, Sweep = 0.1, Life = 0.24, Segments = 30 })
		for i = 0, 4 do -- 금은 초승달보다 한 박 늦게 칸마다 이어 달린다
			task.delay(0.05 + i * 0.035, function()
				local p = feet + f * (1.5 + KAI_LEN / 5 * i) + Vector3.new(0, 0.1, 0)
				Common.Crack(ctx.Vfx, p, f, KAI_LEN / 5, EARTH_DARK, 1.1 - i * 0.035)
				Common.Rubble(ctx.Vfx, p + f * 3 + Vector3.new(0, 0.2, 0), 3, EARTH)
			end)
		end
		for n, s in slabs(ctx) do
			local far = math.max(0, (s.At - feet):Dot(f))
			local side = if n % 2 == 0 then 1 else -1
			task.delay(0.06 + far / PITCH * 0.035, function()
				local p = ctx.Vfx.Part(s.Size, CFrame.new(s.At - Vector3.new(0, 0.5, 0)), s.Color)
				p.Material = Enum.Material.Slate
				ctx.Vfx.Timed(0.42, function(alpha: number)
					local up = math.sin(math.min(1, alpha * 1.1) * math.pi)
					p.CFrame = CFrame.new(s.At + Vector3.new(0, -0.5 + 0.85 * up, 0)) * CFrame.fromAxisAngle(f, -math.rad(5) * up * side)
				end, function()
					p:Destroy()
				end)
			end)
		end
		ctx.Sound(CHING, 0.6, 0.5)
		ctx.Sound(CHING, 0.3, 0.9)
	end
	cut(ctx, at, (ctx.Forward + Vector3.yAxis * 0.27).Unit, BLOOD, 3, 0.26, 0.16)
	ctx.Vfx.Sparks(at, { Color = BLOOD_CORE, Count = 10, Speed = 22, Size = 0.5, Lifetime = 0.35 })
end

--=== 난무 ===--

--[[
	컷신 카메라 한 줄기(모션 시계 t 를 따라간다 — 멈춤(Stop)에는 같이 멎는다). ev: go 돌진 · top 떠오름이 멎음 · drop 떨어짐 · cross 20타 · leave 뒤로 뜀
	  손·얼굴 가까이(0 ~ 0.9) → 낮게 물러나 두 칼이 늘어진 온몸(~ go) → 낮고 넓은 옆(진영 전체, 조금씩 돌며 빨라짐) → 발밑에서 올려다봄(뜸) → 떨어지는 순간 머리 위로 끊어 내려다봄
]]
function Fx.Cutscene(ctx: any, ev: any)
	local f = ctx.Forward
	local r = f:Cross(Vector3.yAxis)
	local a = ctx.Actor
	local up = Vector3.yAxis
	local home = a.Home.Position
	local mid = Common.FieldPoint(ctx, 3.5, 0)
	local camera = workspace.CurrentCamera
	local from = if camera then camera.CFrame else CFrame.lookAt(home + f * 6 + r * 6, home)
	local ease = Common.sine
	local seen, last = home, 0 -- 옆 샷이 좇는 자리: 몸을 한 박 늦게 부드럽게 따라간다(몸이 튀는 대로 카메라가 튀지 않게)
	Common.Letterbox(ctx, ev.leave + 0.35)
	ctx.Shot(ev.leave, function(_, t: number): CFrame
		if t >= ev.drop then
			-- 위에서: 떨어지는 몸과 바닥의 X. 닿는 순간 훅 다가갔다가 천천히 물러난다
			local k = t - ev.cross
			local near = if k < 0 then 0 else 2.4 * math.exp(-k * 7) - 1.6 * math.min(1, k)
			local eye = mid + up * (21 - near) - f * (10 - near * 0.4) + r * 0.6
			return CFrame.lookAt(eye, mid + f * 1.2)
		end
		local hand = CFrame.lookAt(home + f * (3.5 - 0.5 * ease(t / 0.9)) + r * 1.7 + up * 1.1, home + up * 1.1)
		local cf = from:Lerp(hand, ease(t / 0.32))
		if t > 0.86 then
			local low = CFrame.lookAt(home + f * 6.6 + r * 4.4 - up * 1.5, home + up * 0.5)
			cf = cf:Lerp(low, ease((t - 0.86) / 0.32))
		end
		if t > ev.go - 0.04 then
			local k = math.clamp((t - ev.go) / (ev.top - ev.go), 0, 1)
			local turn = math.rad(-16 + 44 * k ^ 1.7) -- 뒤쪽 옆에서 앞쪽 옆으로
			local body = a.Pos.Position
			seen = seen:Lerp(Vector3.new(body.X, mid.Y, body.Z), 1 - math.exp(-math.max(0, t - last) * (if t < ev.go + 0.2 then 40 else 11)))
			local eye = mid:Lerp(seen, 0.9) + (r * math.cos(turn) + f * math.sin(turn)) * (12.5 - 2.5 * k) + up * (6.4 - 1.6 * k)
			local wide = CFrame.lookAt(eye, mid:Lerp(seen, 0.95) + up * 0.8)
			cf = cf:Lerp(wide, ease((t - ev.go + 0.04) / 0.2))
		end
		if t > ev.top - 0.24 then
			local k = math.clamp((t - ev.top) / (ev.drop - ev.top), 0, 1)
			local below = CFrame.lookAt(mid + r * (3.1 - 0.3 * k) + f * (6 - 0.6 * k) + up * 2.2, mid + up * (7.8 + 0.4 * k))
			cf = cf:Lerp(below, ease((t - ev.top + 0.24) / 0.26))
		end
		last = t
		return cf
	end)
end

-- 카메라를 전투 카메라로 돌려준다
function Fx.CutEnd(ctx: any)
	ctx.Shot()
end

-- 등에서 칼을 뽑는 소리·불티(ev.d 초): 어깨 너머 뽑히는 날(ev.slot)을 따라
function Fx.Scrape(ctx: any, ev: any)
	local d = ev.d or 0.4
	local n = math.max(3, math.floor(d / 0.06))
	for i = 0, n do
		task.delay(d * i / n, function()
			local at = ctx.Base(ev.slot or "O") or Common.Head(ctx)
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

-- 1~19타: 맞은 자리마다 가는 줄 하나와 짧은 불티. 두 칼을 같이 휘두르는 타(ev.both)는 줄 둘
function Fx.Flurry(ctx: any, ev: any, at: Vector3)
	local dir = world(ctx, { ev.vx or 1, ev.vy or 0, ev.vz or 0 })
	local color, core = tint(ctx, ev.slot)
	local jitter = Vector3.new(math.random() - 0.5, math.random() - 0.5, math.random() - 0.5) * 1.2
	cut(ctx, at + jitter, dir, color, 2.4 + 0.05 * ev.i, 0.13, 0.12)
	if ev.both then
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
		local mid = ctx.Root.Position + f * 1.5
		for i, slot in { "W", "O" } do
			local color = tint(ctx, slot)
			-- 적 진영 바닥 전체에 큰 X(위에서 보는 샷이라 허공의 호는 갈고리로 보여 뺐다 — 내려오는 길은 칼 궤적이 그린다)
			local a = Common.FieldArea(ctx)
			local sign = if i == 1 then 1 else -1
			local p0, p1 = Common.AreaAt(a, a.U0, a.V0 * sign, 0.3), Common.AreaAt(a, a.U1, a.V1 * sign, 0.3)
			ctx.Vfx.Beam(Vector3.new(p0.X, ctx.Ground + 0.3, p0.Z), Vector3.new(p1.X, ctx.Ground + 0.3, p1.Z), { Color = color, Width = 0.9, Life = 0.42 })
			Common.Crack(ctx.Vfx, Vector3.new(p0.X, ctx.Ground + 0.1, p0.Z), p1 - p0, (p1 - p0).Magnitude, EARTH_DARK, 1.0)
		end
		ctx.Vfx.Flash(mid, { Color = STEEL_CORE, Size = 7, Life = 0.09, Brightness = 5 })
		ctx.Vfx.Ring(CFrame.new(Common.Feet(ctx) + f * 1.5 + Vector3.new(0, 0.2, 0)), { R0 = 1, R1 = 11, Color = BLOOD, Life = 0.4, Width = 0.5, Height = 0.15 })
		Common.Rubble(ctx.Vfx, Common.Feet(ctx) + f * 1.5 + Vector3.new(0, 0.5, 0), 16, EARTH)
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
