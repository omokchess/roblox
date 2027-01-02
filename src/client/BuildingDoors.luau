--!strict
--[[
	BuildingDoors — 건물 문 들어가기·나가기(2026-12-05 사용자: "3인칭 다시 복구 해줘. 대신 건물들의 문은 다 닫고, 닫은 문에 상호작용 버튼을 넣고,
	상호작용 하면 1인칭으로 바뀌면서 건물 안으로 들어가지게 해줘. 방을 따로 만들 필요는 없어. 건물 밖으로 나오면 다시 3인칭.")

	문 = Studio 에 놓인 안 보이는 문 막이(태그 BuildingDoor, LookVector = 바깥, tools/Snow_Doors.luau). 문마다 이 클라이언트에서만 보이는
	상호작용(ProximityPrompt)을 붙이고, 내가 선 쪽에 띄운다: 바깥이면 "들어가기", 안이면 "나가기".
	누르면 화면이 검게 어두워진 뒤(페이드) 옮기고 다시 밝아진다. 들어가면 문 안쪽으로 옮기고 LocalPlayer 속성 Indoors = 건물 이름 → FirstPersonCamera 가 1인칭으로. 나가면 문 바깥으로 옮기고 Indoors 를 지운다(3인칭).
	문 말고 다른 길(순간이동·전투·부활)로 건물 상자(RoomCF/RoomSize)를 벗어나도 Indoors 를 지운다.
]]

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local TAG = "BuildingDoor"
local STEP_IN = 2.6 -- 문 면에서 안·밖으로 옮겨 세울 거리
local NEAR = 14 -- 이 안의 문만 매 순간 어느 쪽인지 본다
local FADE_OUT, HOLD, FADE_IN = 0.35, 0.15, 0.45 -- 초: 검게 → 옮김 → 잠깐 → 밝게

local BuildingDoors = {}

type Entry = { door: BasePart, attach: Attachment, prompt: ProximityPrompt }

function BuildingDoors.Start()
	local player = Players.LocalPlayer
	local entries: { [BasePart]: Entry } = {}
	local room: { cf: CFrame, size: Vector3 }? = nil

	local function rootPart(): BasePart?
		local character = player.Character
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		return humanoid and humanoid.RootPart
	end

	-- 바깥(LookVector 쪽)에 서 있나
	local function outside(door: BasePart, at: Vector3): boolean
		return door.CFrame:PointToObjectSpace(at).Z < 0
	end

	local function setIndoors(door: BasePart?)
		if door then
			local cf, size = door:GetAttribute("RoomCF"), door:GetAttribute("RoomSize")
			room = if typeof(cf) == "CFrame" and typeof(size) == "Vector3" then { cf = cf, size = size } else nil
			player:SetAttribute("Indoors", door:GetAttribute("Label") or "건물")
		else
			room = nil
			player:SetAttribute("Indoors", nil)
		end
	end

	-- 검은 막(2026-12-05 사용자 "문이랑 상호작용 하고 들어갈 때에는 페이드아웃 되게 해줘. 검정색으로."): 어두워진 뒤 옮기고 다시 밝힌다
	local screen = Instance.new("ScreenGui")
	screen.Name = "DoorFade"
	screen.ResetOnSpawn = false
	screen.IgnoreGuiInset = true
	screen.DisplayOrder = 50
	local black = Instance.new("Frame")
	black.Size = UDim2.fromScale(1, 1)
	black.BackgroundColor3 = Color3.new(0, 0, 0)
	black.BackgroundTransparency = 1
	black.BorderSizePixel = 0
	black.Parent = screen
	screen.Parent = player:WaitForChild("PlayerGui")
	local busy = false

	local function fade(to: number, seconds: number)
		local tween = TweenService:Create(black, TweenInfo.new(seconds, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut), { BackgroundTransparency = to })
		tween:Play()
		tween.Completed:Wait()
	end

	local function go(door: BasePart)
		local root = rootPart()
		if not root or busy then
			return
		end
		busy = true
		fade(0, FADE_OUT)
		root = rootPart()
		if not root then
			fade(1, FADE_IN)
			busy = false
			return
		end
		local enter = outside(door, root.Position)
		local cf = door.CFrame
		local dir = if enter then -cf.LookVector else cf.LookVector
		local floor = cf.Position.Y - door.Size.Y / 2
		local step = door:GetAttribute("Step")
		local spot = cf.Position + dir * (door.Size.Z / 2 + (if type(step) == "number" then step else STEP_IN))
		spot = Vector3.new(spot.X, floor + 3.05, spot.Z) -- R6 몸 가운데 = 바닥 + 3
		root.AssemblyLinearVelocity = Vector3.zero
		root.CFrame = CFrame.lookAt(spot, spot + dir)
		setIndoors(if enter then door else nil)
		task.wait(HOLD) -- 카메라가 1인칭·3인칭으로 바뀌는 동안 검게
		fade(1, FADE_IN)
		busy = false
	end

	local function add(instance: Instance)
		if not instance:IsA("BasePart") or entries[instance] then
			return
		end
		local door = instance :: BasePart
		local attach = Instance.new("Attachment")
		attach.Name = "DoorPrompt"
		local prompt = Instance.new("ProximityPrompt")
		prompt.ActionText = "들어가기"
		prompt.ObjectText = tostring(door:GetAttribute("Label") or "")
		prompt.KeyboardKeyCode = Enum.KeyCode.E
		prompt.HoldDuration = 0
		prompt.MaxActivationDistance = 9
		prompt.RequiresLineOfSight = false
		prompt.AutoLocalize = false
		prompt.Parent = attach
		attach.Parent = door
		prompt.Triggered:Connect(function()
			task.spawn(go, door)
		end)
		entries[door] = { door = door, attach = attach, prompt = prompt }
	end

	local function remove(instance: Instance)
		local entry = entries[instance :: BasePart]
		if entry then
			entry.attach:Destroy()
			entries[instance :: BasePart] = nil
		end
	end

	-- 여관에서 쉬기(InnService 가 낫게 한다): 잠깐 어두워졌다 밝아진다
	local function addRest(spot: Instance)
		local prompt = spot:WaitForChild("ProximityPrompt", 10)
		if prompt and prompt:IsA("ProximityPrompt") then
			prompt.Triggered:Connect(function()
				if busy then
					return
				end
				busy = true
				fade(0, FADE_OUT)
				task.wait(0.8)
				fade(1, FADE_IN)
				busy = false
			end)
		end
	end
	for _, spot in CollectionService:GetTagged("InnRest") do
		task.spawn(addRest, spot)
	end
	CollectionService:GetInstanceAddedSignal("InnRest"):Connect(addRest)

	for _, door in CollectionService:GetTagged(TAG) do
		add(door)
	end
	CollectionService:GetInstanceAddedSignal(TAG):Connect(add)
	CollectionService:GetInstanceRemovedSignal(TAG):Connect(remove)
	-- 부활하면 늘 바깥(3인칭)
	player.CharacterAdded:Connect(function()
		setIndoors(nil)
	end)

	local acc = 0
	RunService.Heartbeat:Connect(function(dt)
		acc += dt
		if acc < 0.15 then
			return
		end
		acc = 0
		local root = rootPart()
		if not root then
			return
		end
		local at = root.Position
		-- 상호작용은 내가 선 쪽에: 바깥이면 들어가기, 안이면 나가기
		for door, entry in entries do
			if (door.Position - at).Magnitude < NEAR then
				local out = outside(door, at)
				entry.attach.Position = Vector3.new(0, -door.Size.Y / 2 + 4.5, (if out then -1 else 1) * (door.Size.Z / 2 + 0.4))
				entry.prompt.ActionText = if out then "들어가기" else "나가기"
			end
		end
		-- 문 말고 다른 길로 건물을 벗어났다(순간이동·전투·광차 등)
		local box = room
		if box then
			local p = box.cf:PointToObjectSpace(at)
			local half = box.size / 2 + Vector3.new(1, 2, 1)
			if math.abs(p.X) > half.X or math.abs(p.Y) > half.Y or math.abs(p.Z) > half.Z then
				setIndoors(nil)
			end
		end
	end)
end

return BuildingDoors
