--!strict
--[[
	InnService — 여관 카운터에서 쉬기(태그 InnRest). 쉬면 편성이 모두 낫고 쓰러진 유닛도 일어난다. 2027-01-02.
	자리 = 여관 문(태그 BuildingDoor)의 방(RoomCF) 안 카운터 앞. 지도를 다시 지어도 문을 따라간다.
	지금은 공짜(사용자 2027-01-02 "일단 얻는 경로가 없으니 공짜로 해두고").
]]

local CollectionService = game:GetService("CollectionService")

-- 지역 모델 이름 → 방 가운데에서 본 카운터 { x, z }(앞벽 = -z, tools/region_rooms.py 와 같은 좌표)
local COUNTERS: { [string]: { number } } = {
	["지열지대"] = { -15.5, 8 },
	["사막협곡"] = { 14.4, 8.4 },
	["늪지대3"] = { 12.6, 8.4 },
	["광산2"] = { 5, 10 },
	["숲3"] = { -14.4, 9.2 },
	["탑의성역3"] = { 15, 12 },
	["평원2"] = { -2.6, 3 },
	["Schneereich"] = { 11, 1 },
}
local INNS = { ["여관"] = true, ["순례 여관"] = true, ["주막"] = true }
local REACH = 9

local InnService = {}

function InnService.Start(rest: (Player) -> ())
	local folder = Instance.new("Folder")
	folder.Name = "InnRest"
	folder.Parent = workspace
	local placed: { [string]: boolean } = {}
	local function add(door: Instance)
		local cf, size = door:GetAttribute("RoomCF"), door:GetAttribute("RoomSize")
		if not INNS[door:GetAttribute("Label") :: any] or typeof(cf) ~= "CFrame" or typeof(size) ~= "Vector3" then
			return
		end
		for region, at in COUNTERS do
			if door:FindFirstAncestor(region) and not placed[region] then
				placed[region] = true -- 설원 여관은 문이 둘
				local spot = Instance.new("Part")
				spot.Name = region
				spot.Anchored, spot.CanCollide, spot.CanQuery, spot.CanTouch = true, false, false, false
				spot.Transparency, spot.Size = 1, Vector3.one
				spot.CFrame = cf * CFrame.new(at[1], 4.5 - size.Y / 2, at[2] - 1)
				local prompt = Instance.new("ProximityPrompt")
				prompt.ActionText, prompt.ObjectText = "쉬기", tostring(door:GetAttribute("Label"))
				prompt.HoldDuration, prompt.MaxActivationDistance = 0.4, REACH
				prompt.RequiresLineOfSight, prompt.AutoLocalize = false, false
				prompt.Parent = spot
				prompt.Triggered:Connect(function(player)
					local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
					if root and root:IsA("BasePart") and (root.Position - spot.Position).Magnitude < REACH + 4 then
						rest(player)
					end
				end)
				CollectionService:AddTag(spot, "InnRest")
				spot.Parent = folder
			end
		end
	end
	CollectionService:GetInstanceAddedSignal("BuildingDoor"):Connect(add)
	for _, door in CollectionService:GetTagged("BuildingDoor") do
		add(door)
	end
end

return InnService
