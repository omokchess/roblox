--!strict
--[[
	GeoView — 지열지대에서 이 화면이 스스로 세는 기믹(2026-12-23). 시간은 서버 시계(GetServerTimeNow)라 모두에게 같은 박자다.
	  Geyser    (Lift, Every, Phase 0~1)  1.2초 솟는다. 위에 선 사람을 Lift 높이까지 던진다. 공중에서는 그대로 움직일 수 있다
	  Updraft   (Speed)                   상자 안에 있는 동안 위로 밀어 올린다
	  SinkPlate (Hard, Soft, Phase 초)    Hard 동안 굳은 판, Soft 동안 녹아 가라앉는다(가라앉기 0.8초 앞에 붉어진다)
	  SteamJet  (On, Off, Phase 초)       김만 보여 준다. 데고 되돌아가는 것은 LavaService 가 같은 시간표로 한다
]]

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local GeoRules = require(ReplicatedStorage.Shared.GeoRules)

local GeoView = {}

local BURST = 1.2
local SMOKE = "rbxasset://textures/particles/smoke_main.dds"
local HOT = Color3.fromRGB(226, 66, 12)

local function number(instance: Instance, name: string, default: number): number
	local value = instance:GetAttribute(name)
	return if type(value) == "number" then value else default
end

local function emitter(part: BasePart, rate: number, speed: number, life: number, size: number): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Name = "GeoSteam"
	e.Texture = SMOKE
	e.Color = ColorSequence.new(Color3.fromRGB(232, 224, 214))
	e.LightInfluence = 0.6
	e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, size * 0.4), NumberSequenceKeypoint.new(1, size) })
	e.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.35), NumberSequenceKeypoint.new(1, 1) })
	e.Speed = NumberRange.new(speed * 0.8, speed)
	e.Lifetime = NumberRange.new(life * 0.7, life)
	e.SpreadAngle = Vector2.new(7, 7)
	e.Rate = rate
	e.Enabled = false
	e.Parent = part
	return e
end

function GeoView.Start()
	local steam: { [Instance]: ParticleEmitter } = {}
	local home: { [BasePart]: { CFrame: CFrame, Color: Color3 } } = {}
	local thrown = 0

	local function steamOf(part: BasePart, ...: number): ParticleEmitter
		local e = steam[part]
		if not e or not e.Parent then
			e = emitter(part, ...)
			steam[part] = e
		end
		return e
	end

	RunService.Heartbeat:Connect(function(dt: number)
		local now = workspace:GetServerTimeNow()
		local character = Players.LocalPlayer.Character
		local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		local free = root ~= nil and humanoid ~= nil and humanoid.Health > 0 and not root.Anchored and not humanoid.Sit
		local function inside(part: BasePart, up: number): boolean
			if not root then
				return false
			end
			local at = part.CFrame:PointToObjectSpace(root.Position)
			return GeoRules.InsideRect(at.X, at.Z, part.Size.X, part.Size.Z) and math.abs(at.Y) <= part.Size.Y / 2 + up
		end

		for _, part in CollectionService:GetTagged("Geyser") do
			if part:IsA("BasePart") then
				local every, lift = number(part, "Every", 7), number(part, "Lift", 30)
				local on = GeoRules.Blowing(now, BURST, every - BURST, number(part, "Phase", 0) * every)
				steamOf(part, 90, math.sqrt(2 * workspace.Gravity * lift) * 0.8, 0.8, 9).Enabled = on
				if on and free and root and os.clock() > thrown and inside(part, 5) then
					thrown = os.clock() + BURST
					local v = root.AssemblyLinearVelocity
					root.AssemblyLinearVelocity = Vector3.new(v.X, math.sqrt(2 * workspace.Gravity * lift), v.Z)
				end
			end
		end
		for _, part in CollectionService:GetTagged("Updraft") do
			if part:IsA("BasePart") and free and root and inside(part, 0) then
				-- 프레임 수와 상관없이 같은 빠르기(2026-12-27: 느린 화면에서 중력을 못 이겨 굴뚝 중간에 멈췄다). 22 = 60 프레임에서 중력이 깎던 몫
				local v, speed = root.AssemblyLinearVelocity, number(part, "Speed", 50)
				root.AssemblyLinearVelocity = Vector3.new(v.X, v.Y + (speed - 22 - v.Y) * (1 - math.exp(-10 * dt)) + workspace.Gravity * dt, v.Z)
			end
		end
		for _, part in CollectionService:GetTagged("SteamJet") do
			if part:IsA("BasePart") then
				steamOf(part, 70, 24, 0.8, 8).Enabled = GeoRules.Blowing(now, number(part, "On", 3), number(part, "Off", 4), number(part, "Phase", 0))
			end
		end
		for _, part in CollectionService:GetTagged("SinkPlate") do
			if part:IsA("BasePart") then
				local base = home[part] or { CFrame = part.CFrame, Color = part.Color }
				home[part] = base
				local hard, soft, phase = number(part, "Hard", 6), number(part, "Soft", 3), number(part, "Phase", 0)
				local solid = GeoRules.Blowing(now, hard, soft, phase)
				local warn = solid and not GeoRules.Blowing(now + 0.8, hard, soft, phase)
				if part:GetAttribute("Now") ~= (if warn then 1 elseif solid then 0 else 2) then
					part:SetAttribute("Now", if warn then 1 elseif solid then 0 else 2)
					part.CanCollide = solid
					part.Color = if warn or not solid then HOT else base.Color
					part.CFrame = if solid then base.CFrame else base.CFrame - Vector3.new(0, 2.2, 0)
				end
			end
		end
	end)
end

return GeoView
