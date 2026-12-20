--!strict
--[[
	Slime — 슬라임 모양과 몸 변형. (2026-09-28 · 2026-12-20 네모 상자로 다시 지음)

	표정 없는 네모 상자: 반투명 유리 몸 하나(3.4 × 2.8 × 3.4) + 속에 비치는 어두운 알맹이 하나(1.7 × 1.4 × 1.7, 안 돌림).
	종류는 색으로만 나눈다. 왕(scale > 1)은 네모 왕관 하나, 잠식된 몸은 덜 비치는 몸 + 보라 네온 알맹이 + 겉의 보라 금 다섯.
	모든 부품은 고정(Anchored)이고, `Apply(pose)` 가 매 프레임 바닥 가운데(Pivot)를 기준으로
	Body(늘고 줄기) 비율만큼 자리와 크기를 바꿔 다시 놓는다. 모션 채널 뜻은 Motions/Slime.luau.
	정면 = 모델 -Z (아군 쪽).
]]

local Slime = {}
Slime.__index = Slime

local RAD = math.pi / 180

type PartSpec = { Name: string, Size: Vector3, At: Vector3, Color: Color3, Material: Enum.Material, Alpha: number }

local JELLY = Color3.fromRGB(96, 214, 88)
local CORE = Color3.fromRGB(40, 120, 44)
local ERODED = Color3.fromRGB(126, 74, 214)

-- 바닥 가운데 기준 자리(At = 부품 가운데)
local function specs(color: Color3, crown: boolean, eroded: boolean): { PartSpec }
	-- 심연에 잠식된 몸은 젤리가 덜 비친다
	local jelly = if eroded then 0.12 else 0.3
	local list: { PartSpec } = {
		{ Name = "Body", Size = Vector3.new(3.4, 2.8, 3.4), At = Vector3.new(0, 1.4, 0), Color = color, Material = Enum.Material.Glass, Alpha = jelly },
		{
			Name = "Core",
			Size = Vector3.new(1.7, 1.4, 1.7),
			At = Vector3.new(0, 1.4, 0),
			Color = if eroded then ERODED elseif color == JELLY then CORE else color:Lerp(Color3.new(0, 0, 0), 0.5),
			Material = if eroded then Enum.Material.Neon else Enum.Material.SmoothPlastic,
			Alpha = 0.05,
		},
	}
	if eroded then
		-- 몸 겉에 가는 보라 금(네온 띠) 다섯
		for _, c in {
			{ "CrackA", 0.06, 0.9, 0.12, 1.73, 0.8, 0.3 },
			{ "CrackB", 0.06, 0.6, 0.1, -1.73, 1.9, -0.4 },
			{ "CrackC", 0.14, 0.8, 0.06, 0.5, 0.8, 1.73 },
			{ "CrackD", 0.9, 0.05, 0.1, 0.3, 2.82, 0.4 },
			{ "CrackE", 0.06, 0.5, 0.12, 1.73, 2.0, 0.6 },
		} do
			table.insert(list, { Name = c[1] :: string, Size = Vector3.new(c[2] :: number, c[3] :: number, c[4] :: number), At = Vector3.new(c[5] :: number, c[6] :: number, c[7] :: number), Color = ERODED, Material = Enum.Material.Neon, Alpha = 0 })
		end
	end
	if crown then
		-- 왕 슬라임: 정수리에 네모 왕관 하나
		table.insert(list, { Name = "Crown", Size = Vector3.new(2.0, 0.7, 2.0), At = Vector3.new(0, 3.15, 0), Color = Color3.fromRGB(196, 160, 70), Material = Enum.Material.Metal, Alpha = 0 })
	end
	return list
end

-- scale 이 1보다 크면 왕 슬라임(왕관을 쓴다). eroded = 심연에 잠식된 모양(EnemyDefinition.Eroded)
function Slime.Build(name: string, color: Color3?, scale: number?, eroded: boolean?): Model
	local k = scale or 1
	local model = Instance.new("Model")
	model.Name = name
	local pivot = Instance.new("Part")
	pivot.Name = "Pivot"
	pivot.Size = Vector3.new(0.2, 0.2, 0.2)
	pivot.Transparency = 1
	pivot.Anchored = true
	pivot.CanCollide, pivot.CanQuery, pivot.CanTouch = false, false, false
	pivot.Parent = model
	model.PrimaryPart = pivot
	for _, s in specs(color or JELLY, k > 1, eroded == true) do
		local p = Instance.new("Part")
		p.Name = s.Name
		p.Size = s.Size * k
		p.Color = s.Color
		p.Material = s.Material
		p.Transparency = s.Alpha
		p.Anchored = true
		p.CanCollide, p.CanTouch = false, false
		-- 격자 칸을 찾는 광선이 슬라임에 막히지 않게
		p.CanQuery = false
		p.CastShadow = s.Material ~= Enum.Material.Neon
		p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
		p:SetAttribute("RestX", s.At.X * k)
		p:SetAttribute("RestY", s.At.Y * k)
		p:SetAttribute("RestZ", s.At.Z * k)
		p:SetAttribute("Alpha", s.Alpha)
		p.Parent = model
	end
	return model
end

--=== 몸 변형(CombatAnimator 가 부르는 rig) ===--

function Slime.new(model: Model)
	local self = setmetatable({}, Slime)
	self.Model = model
	self.Pivot = model:GetPivot()
	self.Parts = {}
	for _, p in model:GetChildren() do
		if p:IsA("BasePart") and p.Name ~= "Pivot" then
			table.insert(self.Parts, {
				Part = p,
				Rest = Vector3.new(p:GetAttribute("RestX") :: number, p:GetAttribute("RestY") :: number, p:GetAttribute("RestZ") :: number),
				Size = p.Size,
			})
		end
	end
	self.Fade = 0
	return self
end

-- CombatRig 과 같은 이름(연출이 가리지 않고 부른다)
function Slime:SetWeaponMotor() end
function Slime:Take() end
function Slime:Release() end

function Slime:Apply(pose: any)
	local root = pose.Root or { 0, 0, 0, 0, 0, 0 }
	local body = pose.Body or { 0, 0, 0 }
	local sx, sy, sz = 1 + body[1] / 100, 1 + body[2] / 100, 1 + body[3] / 100
	local base = self.Pivot * CFrame.new(root[1], root[2], root[3]) * CFrame.fromOrientation(root[4] * RAD, root[5] * RAD, root[6] * RAD)
	-- 기준 파트(이름표가 붙는 PrimaryPart)도 따라온다. 안 옮기면 적이 칸을 바꿀 때 이름표만 옛 칸에 남는다.
	local primary = self.Model.PrimaryPart
	if primary then
		primary.CFrame = self.Pivot
	end
	for _, e in self.Parts do
		local rest = e.Rest
		e.Part.Size = Vector3.new(e.Size.X * sx, e.Size.Y * sy, e.Size.Z * sz)
		e.Part.CFrame = base * CFrame.new(rest.X * sx, rest.Y * sy, rest.Z * sz)
		if self.Fade > 0 then
			local alpha = e.Part:GetAttribute("Alpha") :: number
			e.Part.Transparency = alpha + (1 - alpha) * self.Fade
		end
	end
end

return Slime
