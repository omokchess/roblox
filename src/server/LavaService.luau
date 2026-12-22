--!strict
--[[
	LavaService — 지열지대 용암(2026-12-19 사용자: "체력이 약간 깎이도록").
	태그 Lava 파트(윗면 = 수면). 속성 Drain = 닿을 때 깎는 최대 체력 비율(기본 0.1).
	발이 어느 Lava 네모 안이고 수면 + 1 아래면 닿은 것: 체력을 깎고(1 아래로는 안 내려간다 — 용암으로는 안 죽는다)
	마지막 안전한 자리로 되돌린 뒤 1.5초는 다시 안 걸린다. 사람 화면엔 붉은 번쩍임(Remote LavaHit → LavaFlash).
	안전한 자리 = 바닥을 딛고, 딛은 것이 Lava·움직이는 판(태그 SinkPlate)이 아니고, 용암 네모에서 3 이상 떨어진 마지막 자리(사람마다 하나).
	속성 Off 가 있으면 증기(태그 SteamJet 도 같이): On 초 뿜을 때만 닿는다. 쉬는 동안에도 안전 거리 계산에는 든다(그 안은 되돌아갈 자리가 못 된다).
	전투 중·앉아 있을 때(광차)·멈춰 있을 때(승강기·순간이동)·캐릭터 속성 NoLava 가 있을 때는 쉰다.
]]

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GeoRules = require(ReplicatedStorage.Shared.GeoRules)

local LavaService = {}

local STEP = 0.12
local DEFAULT_DRAIN = 0.1
local COOLDOWN = 1.5
-- R6 발바닥은 HumanoidRootPart 가운데보다 3 아래
local FOOT = 3
-- 위아래로 이만큼 떨어진 용암은 안전 거리 계산에서 뺀다(다른 층)
local NEAR_VERTICAL = 12

-- 지금 뜨거운가(보통 용암은 늘, 증기는 뿜을 때만)
local function hot(lava: Instance): boolean
	local off = lava:GetAttribute("Off")
	if type(off) ~= "number" then
		return true
	end
	local on, phase = lava:GetAttribute("On"), lava:GetAttribute("Phase")
	return GeoRules.Blowing(workspace:GetServerTimeNow(), if type(on) == "number" then on else 3, off, if type(phase) == "number" then phase else 0)
end

local function hazardous(instance: Instance?): boolean
	local depth = 0
	while instance and instance ~= workspace and depth < 6 do
		if CollectionService:HasTag(instance, "Lava") or CollectionService:HasTag(instance, "SinkPlate") then
			return true
		end
		instance = instance.Parent
		depth += 1
	end
	return false
end

function LavaService.Start(battles: any, remote: RemoteEvent)
	local safe = setmetatable({}, { __mode = "k" }) :: { [Player]: CFrame }
	local nextHit = setmetatable({}, { __mode = "k" }) :: { [Player]: number }

	local function step(player: Player, lavas: { Instance }, now: number)
		local character = player.Character
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		local root = character and character:FindFirstChild("HumanoidRootPart")
		if not (character and humanoid and root and root:IsA("BasePart")) or humanoid.Health <= 0 then
			return
		end
		local session = battles.Sessions[player]
		if (session and session.Battle) or humanoid.Sit or root.Anchored or character:GetAttribute("NoLava") then
			return
		end
		local feetY = root.Position.Y - FOOT
		local touched: BasePart? = nil
		local nearest = math.huge
		for _, lava in lavas do
			if not lava:IsA("BasePart") then
				continue
			end
			local at = lava.CFrame:PointToObjectSpace(root.Position)
			local topY = lava.CFrame:PointToWorldSpace(Vector3.new(0, lava.Size.Y / 2, 0)).Y
			if hot(lava) and GeoRules.LavaTouch(GeoRules.InsideRect(at.X, at.Z, lava.Size.X, lava.Size.Z), feetY, topY, topY - lava.Size.Y) then
				touched = lava
				break
			end
			if math.abs(feetY - topY) < NEAR_VERTICAL then
				nearest = math.min(nearest, GeoRules.RectDistance(at.X, at.Z, lava.Size.X, lava.Size.Z))
			end
		end

		if touched then
			if not GeoRules.Ready(now, nextHit[player]) then
				return
			end
			nextHit[player] = now + COOLDOWN
			local drain = touched:GetAttribute("Drain")
			humanoid.Health = GeoRules.LavaHealth(humanoid.Health, humanoid.MaxHealth, if type(drain) == "number" then drain else DEFAULT_DRAIN)
			local back = safe[player]
			if back then
				character:PivotTo(back)
				root.AssemblyLinearVelocity = Vector3.zero
				root.AssemblyAngularVelocity = Vector3.zero
			end
			remote:FireClient(player)
			return
		end

		local grounded = humanoid.FloorMaterial ~= Enum.Material.Air
		local onHazard = false
		if grounded then
			local params = RaycastParams.new()
			params.FilterType = Enum.RaycastFilterType.Exclude
			params.FilterDescendantsInstances = { character }
			local hit = workspace:Raycast(root.Position, Vector3.new(0, -(FOOT + 3), 0), params)
			onHazard = hit ~= nil and hazardous(hit.Instance)
		end
		if GeoRules.IsSafe(grounded, onHazard, nearest) then
			safe[player] = root.CFrame
		end
	end

	task.spawn(function()
		while true do
			task.wait(STEP)
			local lavas = CollectionService:GetTagged("Lava")
			if #lavas > 0 then
				local now = os.clock()
				for _, player in Players:GetPlayers() do
					local ok, err = pcall(step, player, lavas, now)
					if not ok then
						warn("LavaService:", err)
					end
				end
			end
		end
	end)
end

return LavaService
