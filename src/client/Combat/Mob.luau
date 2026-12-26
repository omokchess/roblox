--!strict
--[[
	Mob — 관절이 있는 몹의 몸(프레쉬룸·덩굴늑대·얼굴없는 개구리). (2026-12-20)

	관절·부품 표는 Shared/Combat/MobRigs.luau(블렌더가 뽑는다). 메시는 ReplicatedStorage.MobMeshes.<부품 이름>,
	아직 없으면 같은 자리의 상자로 그린다. 모든 부품은 고정(Anchored)이고 `Apply(pose)` 가 매 프레임 바닥 가운데(Pivot)에서
	부모 → 자식으로 자리를 다시 놓는다(슬라임과 같은 틀). 정면 = 모델 -Z.
	모션 채널 = 관절 이름, 9칸 { x, y, z, rx, ry, rz, sx, sy, sz } — 더할 자리 · 회전(도) · 늘고 줄기(%).
	늘어난 관절은 자기 부품과 자식의 붙는 자리만 늘린다(자식 크기는 그대로 — 채찍 늘이기). `Root` = 몸 전체(6칸).
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Shared = ReplicatedStorage.Shared.Combat
local MobRigs = require(Shared.MobRigs) :: any
local Slime = require(script.Parent.Slime)
local SlimeMotions = require(Shared.Motions.Slime)

local Mob = {}
Mob.__index = Mob

local RAD = math.pi / 180

local function vec(v: { number }): Vector3
	return Vector3.new(v[1], v[2], v[3])
end

--[[
	적 정의 하나의 몸 + 관절 + 모션. 관절 표와 모션(Motions/<MotionId>)이 있으면 그 몹, 아니면 슬라임.
	모델 속성 LabelY = 이름표 높이. 전투(CombatDirector)와 필드(EncounterView)가 같이 쓴다.
]]
function Mob.Body(name: string, def: any?): (Model, any, any)
	local id = def and def.MotionId
	local motions = id and MobRigs[id] and Shared.Motions:FindFirstChild(id)
	if motions then
		local model = Mob.Build(name, id)
		model:SetAttribute("LabelY", MobRigs[id].Label or MobRigs[id].Height + 1)
		model:SetAttribute("Buried", MobRigs[id].Buried)
		return model, Mob.new(model), require(motions) :: any
	end
	local scale = def and def.Scale or 1
	local model = Slime.Build(name, def and def.Color, scale, def and def.Eroded)
	model:SetAttribute("LabelY", 4.2 * scale)
	return model, Slime.new(model), SlimeMotions
end

function Mob.Build(name: string, id: string): Model
	local model = Instance.new("Model")
	model.Name = name
	model:SetAttribute("MobId", id)
	local pivot = Instance.new("Part")
	pivot.Name = "Pivot"
	pivot.Size = Vector3.new(0.2, 0.2, 0.2)
	pivot.Transparency = 1
	pivot.Anchored = true
	pivot.CanCollide, pivot.CanQuery, pivot.CanTouch = false, false, false
	pivot.Parent = model
	model.PrimaryPart = pivot
	local meshes = ReplicatedStorage:FindFirstChild("MobMeshes")
	for _, s in MobRigs[id].Parts do
		local mesh = meshes and meshes:FindFirstChild(s.Name)
		local p = (if mesh then mesh:Clone() else Instance.new("Part")) :: BasePart
		p.Name = s.Name
		p.Size = vec(s.Size)
		p.Color = Color3.fromRGB(s.Color[1], s.Color[2], s.Color[3])
		p.Material = (Enum.Material :: any)[s.Material]
		p.Transparency = s.Transparency or 0
		p.Anchored = true
		-- 격자 칸을 찾는 광선이 몹에 막히지 않게
		p.CanCollide, p.CanTouch, p.CanQuery = false, false, false
		p.CastShadow = p.Material ~= Enum.Material.Neon
		p.CFrame = CFrame.new(vec(s.At)) * (if mesh then mesh.CFrame.Rotation else CFrame.identity) -- 가져온 메시는 제 축이 돌아가 있다(MobMeshes)
		p.Parent = model
	end
	return model
end

function Mob.new(model: Model)
	local self = setmetatable({}, Mob)
	self.Model = model
	self.Pivot = model:GetPivot()
	self.Fade = 0
	local rig = MobRigs[model:GetAttribute("MobId") :: string]
	self.Joints = {}
	local rest: { [string]: Vector3 } = {}
	for _, j in rig.Joints do
		local at = vec(j.Pivot)
		rest[j.Name] = at
		table.insert(self.Joints, { Name = j.Name, Parent = j.Parent, Offset = if j.Parent then at - rest[j.Parent] else at })
	end
	self.Parts = {}
	self.Charges = {} -- 샌드웜 [포식]: On 이 적힌 부품은 그 마디(Seg2 = 1 … Seg7 = 6) 수만큼 먹었을 때 켜진다
	for _, s in rig.Parts do
		local p = model:FindFirstChild(s.Name) :: BasePart
		table.insert(self.Parts, { Part = p, Joint = s.Joint, Offset = vec(s.At) - rest[s.Joint], Turn = self.Pivot:ToObjectSpace(p.CFrame).Rotation, Size = p.Size, Alpha = p.Transparency })
		if s.On then
			table.insert(self.Charges, { Part = p, Need = tonumber(string.match(s.Joint, "%d+")) :: number - 1, Spec = s })
		end
	end
	return self
end

function Mob:SetCharge(count: number)
	for _, c in self.Charges do
		local look = if count >= c.Need then c.Spec.On else c.Spec
		c.Part.Color = Color3.fromRGB(look.Color[1], look.Color[2], look.Color[3])
		c.Part.Material = (Enum.Material :: any)[look.Material]
	end
end

-- CombatRig 과 같은 이름(연출이 가리지 않고 부른다)
function Mob:SetWeaponMotor() end
function Mob:Take() end
function Mob:Release() end

local ONE = Vector3.new(1, 1, 1)

function Mob:Apply(pose: any)
	local r = pose.Root or { 0, 0, 0, 0, 0, 0 }
	local base = self.Pivot * CFrame.new(r[1], r[2], r[3]) * CFrame.fromOrientation(r[4] * RAD, r[5] * RAD, r[6] * RAD)
	-- 이름표가 붙는 PrimaryPart 도 따라온다
	if self.Model.PrimaryPart then
		self.Model.PrimaryPart.CFrame = self.Pivot
	end
	local at: { [string]: CFrame } = {}
	local grow: { [string]: Vector3 } = {}
	for _, j in self.Joints do
		local v = pose[j.Name]
		local offset = if j.Parent then j.Offset * grow[j.Parent] else j.Offset
		local cf = (if j.Parent then at[j.Parent] else base) * CFrame.new(offset)
		local s = ONE
		if v then
			cf = cf * CFrame.new(v[1], v[2], v[3]) * CFrame.fromOrientation((v[4] or 0) * RAD, (v[5] or 0) * RAD, (v[6] or 0) * RAD)
			s = Vector3.new(1 + (v[7] or 0) / 100, 1 + (v[8] or 0) / 100, 1 + (v[9] or 0) / 100)
		end
		at[j.Name], grow[j.Name] = cf, s
	end
	for _, e in self.Parts do
		local s = grow[e.Joint]
		e.Part.Size = e.Size * s
		e.Part.CFrame = at[e.Joint] * CFrame.new(e.Offset * s) * e.Turn
		if self.Fade > 0 then
			e.Part.Transparency = e.Alpha + (1 - e.Alpha) * self.Fade
		end
	end
end

return Mob
