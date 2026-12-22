--!strict
--[[
	DoorService — 한 번 연 사람에게만 열리는 문(2026-12-19 사용자: "한번 연 사람한테만 열려있고, 나머지한테는 닫혀있도록").
	맵 약속: 태그 OwnDoor 모델(속성 DoorId, Rise) · 태그 DoorLever 파트(속성 DoorId, Text 기본 "열기").
	서버는 손잡이에 ProximityPrompt(거리 10, E, 0.4초)를 붙이고, 당기면 거리(≤ 14)·DoorId 를 확인해 지금 칸(ActiveSlot)의
	Doors[DoorId] = true 를 저장한다. 열린 문 목록은 접속 때·열 때 그 사람에게만 보낸다 — 문을 올리는 건 그 사람 화면(DoorView)뿐이다.
]]

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local PlayerProfile = require(ReplicatedStorage.Shared.PlayerProfile)

local DoorService = {}

local PULL_RANGE = 14

type Deps = { ProfileOf: (Player) -> any?, Save: (Player) -> (), Remote: RemoteEvent }
local deps: Deps? = nil

-- 맵에 그 DoorId 를 가진 DoorLever 가 실제로 있나(없는 문은 거절)
local function knownDoor(doorId: any): boolean
	if type(doorId) ~= "string" or doorId == "" then
		return false
	end
	for _, lever in CollectionService:GetTagged("DoorLever") do
		if lever:GetAttribute("DoorId") == doorId then
			return true
		end
	end
	return false
end

local function doorsOf(player: Player): { [string]: boolean }?
	local profile = deps and deps.ProfileOf(player)
	if not profile then
		return nil
	end
	local slot = PlayerProfile.ActiveSlot(profile)
	if type(slot.Doors) ~= "table" then
		slot.Doors = {}
	end
	return slot.Doors
end

-- 열린 문 목록(지금 맵에 있는 것만)을 그 사람에게만 보낸다
function DoorService.Publish(player: Player)
	local doors = doorsOf(player)
	if not (deps and doors) then
		return
	end
	local list = {}
	for id in doors do
		if knownDoor(id) then
			list[id] = true
		end
	end
	deps.Remote:FireClient(player, "State", list)
end

local function pull(player: Player, lever: BasePart)
	local doorId = lever:GetAttribute("DoorId")
	local doors = doorsOf(player)
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if not (deps and doors and root and root:IsA("BasePart")) or not knownDoor(doorId) then
		return
	end
	if lever:GetAttribute("Locked") or (root.Position - lever.Position).Magnitude > PULL_RANGE or doors[doorId :: string] then
		return
	end
	doors[doorId :: string] = true
	deps.Save(player)
	deps.Remote:FireClient(player, "Open", doorId)
end

local function setup(lever: Instance)
	if not lever:IsA("BasePart") or lever:FindFirstChild("DoorPrompt") then
		return
	end
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "DoorPrompt"
	local text = lever:GetAttribute("Text")
	prompt.ActionText = if type(text) == "string" and text ~= "" then text else "열기"
	prompt.ObjectText = ""
	prompt.MaxActivationDistance = 10
	prompt.KeyboardKeyCode = Enum.KeyCode.E
	prompt.HoldDuration = 0.4
	prompt.RequiresLineOfSight = false
	prompt.Triggered:Connect(function(player)
		pull(player, lever)
	end)
	-- 속성 Locked 인 동안은 못 당긴다(GeoService 가 조건이 차면 푼다)
	local function lock()
		prompt.Enabled = not lever:GetAttribute("Locked")
	end
	lever:GetAttributeChangedSignal("Locked"):Connect(lock)
	lock()
	prompt.Parent = lever
end

function DoorService.Start(remote: RemoteEvent, profileOf: (Player) -> any?, save: (Player) -> ())
	deps = { ProfileOf = profileOf, Save = save, Remote = remote }
	for _, lever in CollectionService:GetTagged("DoorLever") do
		setup(lever)
	end
	CollectionService:GetInstanceAddedSignal("DoorLever"):Connect(setup)
	-- 클라이언트가 준비되면 목록을 달라고 한다(접속 때 보낸 것을 놓쳤을 수 있다)
	remote.OnServerEvent:Connect(function(player, kind)
		if kind == "Hello" then
			DoorService.Publish(player)
		end
	end)
end

return DoorService
