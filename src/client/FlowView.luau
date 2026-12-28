--!strict
--[[
	FlowView — 지열지대에서 흐르는 것(2026-12-24 사용자: "분수나 온천물, 용암 폭포같이 흐르는 것들은 흐르게 보이도록"). 이 화면에만 그린다.
	  부품(이름으로 찾음)   옆면이나 윗면에 이어지는 무늬(Texture)를 붙이고 민다 — 용암 폭포·골 끝·실개울·강·온천 폭포턱·온천물
	  틀(모델 이름으로)     물줄기는 빔(포물선), 떨어진 자리는 물방울·물결 고리, 물길·욕조 수면은 안 보이는 얇은 판에 무늬
	무늬 네 장은 tools/flow_tex.py 가 그린다. 자리는 틀 공간 = 블렌더 (x, y, z) → (-x, z, y).
	가까이 있을 때만 움직인다. 판정(용암 피해·물)은 건드리지 않는다.
]]

local RunService = game:GetService("RunService")
local Continent = require(game:GetService("ReplicatedStorage").Shared.Continent)

local FlowView = {}

local WATER_FALL, WATER_TOP = "rbxassetid://95591292933804", "rbxassetid://128757225094585"
local LAVA_FALL, LAVA_TOP = "rbxassetid://89351090660145", "rbxassetid://110181532441911"
local SMOKE = "rbxasset://textures/particles/smoke_main.dds"
local SPARK = "rbxasset://textures/particles/sparkles_main.dds"
local FOAM = Color3.fromRGB(226, 246, 240)
-- 굳은 껍질 무늬: 곁의 등불을 받아 누렇게 뜨지 않게 어둡게
local CRUST = Color3.new(0.4, 0.4, 0.4)
local EMBER = Color3.fromRGB(255, 150, 50)

type Look = { Image: string, Tile: Vector2, Speed: number, Fade: number, Color: Color3, Reach: number }
local FALL: { [string]: Look } = {
	["용암 폭포"] = { Image = LAVA_FALL, Tile = Vector2.new(22, 40), Speed = 2.4, Fade = 0, Color = CRUST, Reach = 520 },
	["골 끝"] = { Image = LAVA_FALL, Tile = Vector2.new(16, 26), Speed = 2.4, Fade = 0, Color = CRUST, Reach = 420 },
	["벽 용암"] = { Image = LAVA_FALL, Tile = Vector2.new(5, 9), Speed = 0.7, Fade = 0, Color = CRUST, Reach = 200 },
	["물켜"] = { Image = WATER_FALL, Tile = Vector2.new(7, 13), Speed = 4.2, Fade = 0.1, Color = FOAM, Reach = 260 },
	["강 폭포"] = { Image = WATER_FALL, Tile = Vector2.new(9, 13), Speed = 4.2, Fade = 0.1, Color = FOAM, Reach = 320 },
	["솟는 물"] = { Image = WATER_FALL, Tile = Vector2.new(5, 12), Speed = 6, Fade = 0, Color = FOAM, Reach = 300 },
}
local TOP: { [string]: Look } = {
	["용암"] = { Image = LAVA_TOP, Tile = Vector2.new(34, 34), Speed = 0.9, Fade = 0, Color = CRUST, Reach = 420 },
	["용암 실개울"] = { Image = LAVA_TOP, Tile = Vector2.new(14, 14), Speed = 1.1, Fade = 0, Color = CRUST, Reach = 260 },
	["물목"] = { Image = LAVA_TOP, Tile = Vector2.new(24, 24), Speed = 1.4, Fade = 0, Color = CRUST, Reach = 300 },
	["넘친 물"] = { Image = WATER_TOP, Tile = Vector2.new(9, 9), Speed = 1.4, Fade = 0.25, Color = FOAM, Reach = 200 },
	["강물"] = { Image = WATER_TOP, Tile = Vector2.new(26, 26), Speed = 0.9, Fade = 0.5, Color = FOAM, Reach = 420 },
	["온천물"] = { Image = WATER_TOP, Tile = Vector2.new(15, 15), Speed = 0.45, Fade = 0.45, Color = FOAM, Reach = 260 },
}
-- 흐르는 쪽(x, z): 분화구에서 폭포로 → 폭포 골 북쪽으로 → 호수에서 물목(동남)으로 → 바다로. { x0, x1, z0, z1, 높이 아래, 위, 가는 쪽 }
local COURSE: { { any } } = {
	{ -1880, -1690, -3580, -3390, 238, 258, Vector2.new(1, 0) }, -- 분화구 → 물목
	{ -1700, -1635, -3530, -3390, 238, 258, Vector2.new(1, 0) },
	{ -1620, -1520, -3470, -3355, 50, 66, Vector2.new(1, 0.5) }, -- 떨어진 못
	{ -1560, -1520, -3362, -3105, 50, 60, Vector2.new(0, 1) }, -- 폭포 골
	{ -1570, -1070, -3115, -2675, 25, 36, Vector2.new(0.6, 1) }, -- 호수 → 물목(-1180, -2680)
	{ -1195, -1165, -2684, -2570, 10, 30, Vector2.new(0, 1) }, -- 아래 강
	{ -1172, -1066, -2575, -2545, 10, 25, Vector2.new(1, 0) },
	{ -1094, -1066, -2550, -2286, 10, 25, Vector2.new(0, 1) },
	{ -1155, -1066, -2314, -2286, 10, 25, Vector2.new(-1, 0) },
	{ -1155, -1125, -2290, -2075, -5, 25, Vector2.new(0, 1) },
}

-- 틀마다: Streams = 빔 { P0, P1, P2, P3(베지어), 폭 처음, 끝, 빠르기 } · Splash = { 자리, 반지름, 양 } · Sheets = 판 { 가운데, 폭, 길이, 무늬 배, 가는 쪽(틀 공간 x, z) }
type Kit = { Streams: { { any } }, Splash: { { any } }, Sheets: { { any } } }
local KITS: { [string]: Kit } = {}

local function polar(r: number, h: number, a: number): Vector3
	return Vector3.new(-r * math.cos(a), h, r * math.sin(a))
end

local function fountain(): Kit
	local kit: Kit = { Streams = {}, Splash = {}, Sheets = { { Vector3.new(0, 1.62, 0), 10.8, 10.8, 0.4, Vector2.new(0.3, 0.2), true }, { Vector3.new(0, 6.2, 0), 5.2, 5.2, 0.3, Vector2.new(0.4, -0.3), true } } }
	for k = 0, 3 do -- 청동 물부리 넷
		local a = math.pi / 2 * k + math.pi / 4
		table.insert(kit.Streams, { polar(2.78, 2.66, a), polar(3.25, 2.45, a), polar(3.7, 2.05, a), polar(3.86, 1.56, a), 0.34, 0.5, 5 })
		table.insert(kit.Splash, { polar(3.86, 1.62, a), 0.5, 16 })
	end
	for k = 0, 5 do -- 접시에서 넘치는 장막 여섯
		local a = math.pi / 3 * k + 0.26
		table.insert(kit.Streams, { polar(2.75, 6.18, a), polar(3.65, 6.5, a), polar(3.95, 4.2, a), polar(4.02, 1.56, a), 0.75, 0.5, 6 })
		table.insert(kit.Splash, { polar(4.02, 1.62, a), 0.45, 16 })
	end
	for k = 0, 4 do -- 꼭대기 물꽃과, 위 접시에서 넘치는 줄기
		local a = math.pi * 2 / 5 * k
		table.insert(kit.Streams, { polar(0.05, 8.2, a), polar(0.2, 9.5, a), polar(0.75, 9.6, a), polar(0.88, 8.28, a), 0.26, 0.16, 4 })
		table.insert(kit.Streams, { polar(1.2, 8.3, a + 0.6), polar(1.55, 8.4, a + 0.6), polar(1.75, 7.4, a + 0.6), polar(1.8, 6.2, a + 0.6), 0.3, 0.22, 5 })
	end
	table.insert(kit.Splash, { Vector3.new(0, 8.3, 0), 0.7, 14 })
	return kit
end

-- 목욕장·바실리카 돌대야(labrum) 가운데 물꽃. at = 틀 공간 바닥 자리, 배율 0.9
local function labrum(kit: Kit, at: Vector3)
	for i = 0, 7 do
		local a = math.pi * 2 * (i + 0.5) / 8
		local function p(r: number, h: number): Vector3
			return at + polar(r, h, a) * 0.9
		end
		table.insert(kit.Streams, { p(0.36, 4.34), p(0.8, 5), p(1.3, 4.5), p(1.46, 3.42), 0.14, 0.1, 3 })
	end
	table.insert(kit.Splash, { at + Vector3.new(0, 3.1, 0), 1.4, 12 })
	table.insert(kit.Sheets, { at + Vector3.new(0, 3.1, 0), 4.6, 4.6, 0.25, Vector2.new(0.3, 0.2), true })
end

-- 청동 단지에서 쏟아지는 물. at = 물부리 바닥 자리, out = 쏟아지는 쪽
local function urn(kit: Kit, at: Vector3, out: Vector3, water: number)
	local function p(d: number, h: number): Vector3
		return at + out * d + Vector3.yAxis * h
	end
	table.insert(kit.Streams, { p(1.0, 2.1), p(1.9, 2.05), p(2.45, 1.2), p(2.6, water), 0.62, 1.15, 6 })
	table.insert(kit.Splash, { p(2.6, water + 0.05), 0.8, 34 })
end

KITS.S_Fountain = fountain()
do
	local bath: Kit = { Streams = {}, Splash = {}, Sheets = { { Vector3.new(0, 2.24, 10), 17, 17, 0.6, Vector2.new(0.5, 0.35) }, { Vector3.new(23.5, 2.14, 12), 9.8, 18.8, 0.6, Vector2.new(-0.6, 0.2) } } }
	urn(bath, Vector3.new(9.9, 2.48, 10), -Vector3.xAxis, -0.25)
	urn(bath, Vector3.new(-9.9, 2.48, 10), Vector3.xAxis, -0.25)
	urn(bath, Vector3.new(29.1, 2.38, 12), -Vector3.xAxis, -0.25)
	labrum(bath, Vector3.new(22.5, 1.25, -14))
	labrum(bath, Vector3.new(-22.5, 1.25, -13))
	KITS.Thermae = bath
	local hall: Kit = { Streams = {}, Splash = {}, Sheets = {} }
	labrum(hall, Vector3.new(-40.9, 1.55, -18.6))
	KITS.Basilica = hall
	KITS.O_Aqueduct_Span = { Streams = {}, Splash = {}, Sheets = { { Vector3.new(0, 41.93, 0), 40.02, 3.06, 1, Vector2.new(-1.8, 0) } } }
end

type Moving = { Part: BasePart, Set: (number) -> (), Reach: number, On: boolean, Things: { any }? }
local moving: { [Instance]: Moving } = {}
local built: { [Instance]: BasePart } = {}
local folder: Folder

local function texture(part: BasePart, face: Enum.NormalId, look: Look): Texture
	local t = Instance.new("Texture")
	t.Texture, t.Face = look.Image, face
	t.StudsPerTileU, t.StudsPerTileV = look.Tile.X, look.Tile.Y
	t.Transparency, t.Color3 = look.Fade, look.Color
	t.Parent = part
	return t
end

-- 이웃 부품의 무늬가 똑같이 나란하지 않게: 자리에서 나온 어긋남
local function phase(part: BasePart): number
	return (part.Position.X * 0.37 + part.Position.Z * 0.61 + part.Position.Y * 0.13) % 1
end

local function addFall(part: BasePart, look: Look)
	if look.Image == LAVA_FALL then
		-- 네온이 너무 밝으면 빛 번짐에 무늬가 묻힌다
		part.Color = part.Color:Lerp(Color3.fromRGB(120, 24, 2), 0.6)
	end
	local faces: { Texture } = {}
	-- 얇은 장막은 넓은 두 면만, 덩어리는 옆 네 면
	local x, z = part.Size.X, part.Size.Z
	for _, face in { Enum.NormalId.Front, Enum.NormalId.Back, Enum.NormalId.Left, Enum.NormalId.Right } do
		local side = face == Enum.NormalId.Left or face == Enum.NormalId.Right
		if (if side then z else x) >= 1.2 then
			local t = texture(part, face, look)
			t.OffsetStudsU = phase(part) * look.Tile.X
			table.insert(faces, t)
		end
	end
	local shift, speed = phase(part) * look.Tile.Y, look.Speed * (0.85 + phase(part) * 0.3)
	moving[part] = {
		Part = part,
		Reach = look.Reach,
		On = false,
		Set = function(now: number)
			local v = (shift - now * speed) % look.Tile.Y
			for _, t in faces do
				t.OffsetStudsV = v
			end
		end,
	}
end

-- 무늬가 밀리는 쪽(2026-12-24 Studio 에서 잼): 옆면은 Offset 이 줄수록 아래로, 윗면은 늘수록 +X·+Z 로
local function addTop(part: BasePart, look: Look, way: Vector2 | (() -> Vector2), face: Enum.NormalId?)
	local t = texture(part, face or Enum.NormalId.Top, look)
	local go: Vector2? = nil
	-- 무늬를 세계 자리에 맞춘다: 맞닿은 물끼리 이음매가 안 보인다
	local u0, v0 = part.Size.X / 2 - part.Position.X, part.Size.Z / 2 - part.Position.Z
	moving[part] = {
		Part = part,
		Reach = look.Reach + math.max(part.Size.X, part.Size.Z) / 2,
		On = false,
		Set = function(now: number)
			local g = go
			if not g then -- 처음 다가갔을 때 정한다(그때는 이웃 부품이 와 있다)
				local w = if type(way) == "function" then way() else way
				g = if w.Magnitude > 0.01 then w.Unit * look.Speed else Vector2.zero
				go = g
			end
			t.OffsetStudsU, t.OffsetStudsV = (u0 + now * (g :: Vector2).X) % look.Tile.X, (v0 + now * (g :: Vector2).Y) % look.Tile.Y
		end,
	}
end

local function courseAt(p: Vector3): Vector2
	local _, x, z, _, lift = Continent.Locate(p.X, p.Z) -- 표는 옛(섬) 좌표
	p = Vector3.new(x, p.Y - lift, z)
	for _, c in COURSE do
		if p.X >= c[1] and p.X <= c[2] and p.Z >= c[3] and p.Z <= c[4] and p.Y >= c[5] and p.Y <= c[6] then
			return c[7]
		end
	end
	return Vector2.new(1, 0.25)
end

-- 턱을 넘는 물은 곁의 장막(물켜) 쪽으로, 온천물은 넘치는 턱 쪽으로
local function drainWay(part: BasePart, name: string, nearest: boolean): Vector2
	local best, at, sum = math.huge, part.Position, Vector3.zero
	for _, d in (part.Parent :: Instance):GetChildren() do
		-- 폭포 밑 물받이는 맞닿은 큰 못과 한 물로 흐른다
		if not nearest and d.Name == part.Name and d:IsA("BasePart") and d.Size.X * d.Size.Z > part.Size.X * part.Size.Z then
			local gap, reach = d.Position - at, (d.Size + part.Size) / 2
			if math.abs(gap.X) < reach.X + 0.5 and math.abs(gap.Z) < reach.Z + 0.5 and math.abs(gap.Y + (d.Size.Y - part.Size.Y) / 2) < 0.2 then
				return drainWay(d, name, false)
			end
		end
		if d.Name == name and d:IsA("BasePart") then
			local gap = d.Position - at
			if nearest then
				local far = Vector3.new(gap.X, 0, gap.Z).Magnitude
				if math.abs(gap.Y) < 20 and d.Position.Y < at.Y and far < best then
					best = far
					sum = if d.Size.X < d.Size.Z then Vector3.new(gap.X, 0, 0) else Vector3.new(0, 0, gap.Z)
				end
			elseif math.abs(gap.Y) < 2 and math.abs(gap.X) < part.Size.X / 2 + 8 and math.abs(gap.Z) < part.Size.Z / 2 + 8 then
				sum += gap
			end
		end
	end
	return if sum.Magnitude > 0.5 then Vector2.new(sum.X, sum.Z) else Vector2.new(0.4, 1)
end

local function splash(at: Attachment, radius: number, rate: number)
	local drop = Instance.new("ParticleEmitter")
	drop.Texture, drop.Color, drop.LightInfluence = SPARK, ColorSequence.new(FOAM), 0.7
	drop.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.16), NumberSequenceKeypoint.new(1, 0.05) })
	drop.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.15), NumberSequenceKeypoint.new(1, 0.8) })
	drop.Speed, drop.Lifetime, drop.SpreadAngle = NumberRange.new(2.5, 4.5), NumberRange.new(0.25, 0.42), Vector2.new(48, 48)
	drop.Acceleration, drop.Rate = Vector3.new(0, -22, 0), rate
	drop.Parent = at
	local mist = Instance.new("ParticleEmitter")
	mist.Texture, mist.Color, mist.LightInfluence = SMOKE, ColorSequence.new(FOAM), 0.8
	mist.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, radius * 0.5), NumberSequenceKeypoint.new(1, radius * 1.7) })
	mist.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.62), NumberSequenceKeypoint.new(1, 1) })
	mist.Speed, mist.Lifetime, mist.SpreadAngle = NumberRange.new(0.3, 0.8), NumberRange.new(0.5, 0.8), Vector2.new(70, 70)
	mist.Rate = rate * 0.35
	mist.Parent = at
	-- 떨어진 자리에서 수면을 따라 번지는 거품(눕혀 놓는다)
	local foam = Instance.new("ParticleEmitter")
	foam.Texture, foam.Color, foam.LightInfluence = SMOKE, ColorSequence.new(Color3.fromRGB(190, 214, 208)), 0.9
	foam.Orientation = Enum.ParticleOrientation.VelocityPerpendicular
	foam.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, radius * 0.8), NumberSequenceKeypoint.new(1, radius * 3.4) })
	foam.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.72), NumberSequenceKeypoint.new(1, 1) })
	foam.Speed, foam.Lifetime, foam.SpreadAngle = NumberRange.new(0.02), NumberRange.new(0.9, 1.3), Vector2.zero
	foam.Rotation, foam.Rate = NumberRange.new(0, 360), 4
	foam.Parent = at
	return drop, mist, foam
end

local function buildKit(model: Model, kit: Kit)
	local pivot, scale = model:GetPivot(), model:GetScale()
	local base = Instance.new("Part")
	base.Name = model.Name
	base.Size, base.Transparency, base.Anchored = Vector3.one, 1, true
	base.CanCollide, base.CanQuery, base.CanTouch, base.CastShadow = false, false, false, false
	base.CFrame = pivot
	local things: { any } = {}
	local function attach(at: Vector3, toward: Vector3): Attachment
		local a = Instance.new("Attachment")
		-- 빔은 Attachment 의 X 축 쪽으로 휜다
		local x = if toward.Magnitude > 1e-3 then toward.Unit else Vector3.yAxis
		local up = if math.abs(x.Y) > 0.95 then Vector3.zAxis else Vector3.yAxis
		local z = x:Cross(up).Unit
		a.CFrame = CFrame.fromMatrix(at, x, z:Cross(x), z)
		a.Parent = base
		return a
	end
	for _, s in kit.Streams do
		local p0, p1, p2, p3 = s[1] * scale, s[2] * scale, s[3] * scale, s[4] * scale
		local a0, a1 = attach(p0, p1 - p0), attach(p3, p3 - p2)
		-- 겹 둘: 옅은 몸통과 빨리 흐르는 흰 줄
		for layer = 1, 2 do
			local b = Instance.new("Beam")
			b.Attachment0, b.Attachment1 = a0, a1
			b.CurveSize0, b.CurveSize1 = (p1 - p0).Magnitude, (p3 - p2).Magnitude
			b.Width0, b.Width1 = s[5] * scale * (if layer == 1 then 1 else 0.7), s[6] * scale * (if layer == 1 then 1 else 0.7)
			b.FaceCamera, b.Segments = true, 14
			b.Texture, b.TextureMode = WATER_FALL, Enum.TextureMode.Static
			b.TextureLength, b.TextureSpeed = if layer == 1 then 5 else 3, s[7] / (if layer == 1 then 14 else 7)
			b.Color = ColorSequence.new(if layer == 1 then Color3.fromRGB(150, 205, 196) else FOAM)
			b.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, if layer == 1 then 0.1 else 0), NumberSequenceKeypoint.new(0.85, 0.1), NumberSequenceKeypoint.new(1, 0.7) })
			b.LightInfluence, b.LightEmission = 0.8, 0.1
			b.Enabled = false
			b.Parent = base
			table.insert(things, b)
		end
	end
	for _, s in kit.Splash do
		local a = Instance.new("Attachment")
		a.Position = s[1] * scale
		a.Parent = base
		for _, e in { splash(a, s[2] * scale, s[3]) } do
			e.Enabled = false
			table.insert(things, e)
		end
	end
	base.Parent = folder
	built[model] = base
	moving[base] = { Part = base, Reach = 190, On = false, Things = things, Set = function() end }
	for _, s in kit.Sheets do
		local plate = Instance.new("Part")
		plate.Name, plate.Transparency, plate.Anchored = "물결", 1, true
		plate.CanCollide, plate.CanQuery, plate.CanTouch, plate.CastShadow = false, false, false, false
		plate.Size = Vector3.new(s[2], 0.05, s[3]) * scale
		plate.CFrame = pivot * CFrame.new(s[1] * scale)
		plate.Parent = base
		local look = table.clone(TOP["온천물"])
		look.Tile *= s[4]
		look.Speed = s[5].Magnitude
		look.Reach = 190
		if s[6] then -- 둥근 못: 눕힌 원통의 끝 면
			plate.Shape = Enum.PartType.Cylinder
			plate.Size = Vector3.new(0.05, s[2], s[3]) * scale
			plate.CFrame *= CFrame.Angles(0, 0, math.pi / 2)
		end
		addTop(plate, look, s[5], if s[6] then Enum.NormalId.Right else nil)
	end
end

function FlowView.Start()
	local surface = workspace:WaitForChild("Surface")
	folder = Instance.new("Folder")
	folder.Name = "FlowView"
	folder.Parent = workspace

	local function add(d: Instance)
		if d:IsA("BasePart") then
			local fall, flat = FALL[d.Name], TOP[d.Name]
			if (fall or flat) and not moving[d] then
				-- 실개울은 선 것과 누운 것이 한 이름이다
				if d.Name == "용암 실개울" and d.Size.Y > 8 then
					addFall(d, { Image = LAVA_FALL, Tile = Vector2.new(9, 18), Speed = 1.8, Fade = 0, Color = CRUST, Reach = 300 })
				elseif fall then
					addFall(d, fall)
				elseif d.Name == "강물" then
					addTop(d, flat, Vector2.new(d:GetAttribute("FlowX") or 0, d:GetAttribute("FlowZ") or 1))
				elseif flat then
					addTop(d, flat, if d.Name == "용암" or d.Name == "물목" then courseAt(d.Position) elseif d.Name == "용암 실개울" then Vector2.new(0, 1) else function()
						return drainWay(d, if d.Name == "넘친 물" then "물켜" else "넘친 물", d.Name == "넘친 물")
					end)
				end
			elseif d.Name == "물거품" or d.Name == "튀는 불똥" then
				local hot = d.Name == "튀는 불똥"
				if hot and d.Size.X < 2.6 then
					d.Transparency = 1 -- 허공에 멈춰 있던 조각은 숨기고 그 자리에서 불똥이 튄다
				end
				local e = Instance.new("ParticleEmitter")
				e.Texture = if hot then SPARK else SMOKE
				e.Color = ColorSequence.new(if hot then EMBER else FOAM)
				e.LightEmission, e.LightInfluence = if hot then 1 else 0, if hot then 0 else 0.8
				e.Size = if hot then NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.7), NumberSequenceKeypoint.new(1, 0) }) else NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.8), NumberSequenceKeypoint.new(1, 2.6) })
				e.Transparency = if hot then NumberSequence.new(0) else NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.55), NumberSequenceKeypoint.new(1, 1) })
				e.Speed, e.Lifetime = if hot then NumberRange.new(9, 20) else NumberRange.new(1, 2.6), if hot then NumberRange.new(0.8, 1.7) else NumberRange.new(0.6, 1.1)
				e.SpreadAngle, e.Acceleration = Vector2.new(38, 38), if hot then Vector3.new(0, -16, 0) else Vector3.zero
				e.EmissionDirection, e.Rate, e.Enabled = Enum.NormalId.Top, if hot then 7 else 6, false
				e.Parent = d
				moving[d] = { Part = d, Reach = if hot then 420 else 200, On = false, Things = { e }, Set = function() end }
			end
		elseif d:IsA("Model") and KITS[d.Name] and not built[d] then
			buildKit(d, KITS[d.Name])
		end
	end
	local function drop(d: Instance)
		moving[d] = nil
		local base = built[d]
		if base then
			for _, c in base:GetDescendants() do
				moving[c] = nil
			end
			moving[base], built[d] = nil, nil
			base:Destroy()
		end
	end
	for _, name in { "지열지대", "이음땅" } do -- 이음땅 = 대륙의 강(2026-12-28)
		task.spawn(function()
			local top = surface:WaitForChild(name)
			for _, d in top:GetDescendants() do
				add(d)
			end
			top.DescendantAdded:Connect(add)
			top.DescendantRemoving:Connect(drop)
		end)
	end

	local near: { Moving } = {}
	local look = 0
	RunService.RenderStepped:Connect(function()
		local now = os.clock()
		if now >= look then
			look = now + 0.4
			table.clear(near)
			local eye = (workspace.CurrentCamera :: Camera).CFrame.Position
			for _, m in moving do
				local on = (m.Part.Position - eye).Magnitude < m.Reach
				if on then
					table.insert(near, m)
				end
				if on ~= m.On then
					m.On = on
					for _, thing in m.Things or {} do
						thing.Enabled = on
					end
				end
			end
		end
		for _, m in near do
			m.Set(now)
		end
	end)
end

return FlowView
