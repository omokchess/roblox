--!strict
--[[
	DoorView — 사람마다 열리는 문(서버 DoorService). 서버가 보낸 "내가 연 문" 목록에 든 OwnDoor 모델만
	**이 화면에서** 올리고(1.2초) 부딪힘을 끈다. 다른 사람 화면엔 닫힌 그대로다.
	문을 연 사람에게는 그 손잡이(DoorLever)의 안내(ProximityPrompt)도 이 화면에서 끈다.
	문·손잡이가 나중에 스트리밍으로 들어와도 태그 신호로 이어 붙는다.
]]

local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")

local DoorView = {}

local RISE_SECONDS = 1.2

function DoorView.Start(remotes: Instance)
	local remote = remotes:WaitForChild("OwnDoor") :: RemoteEvent
	local opened: { [string]: boolean } = {}
	local risen: { [Model]: boolean } = {}

	-- 문 조각은 멀면 화면에서 빠졌다가 닫힌 자리로 다시 들어온다 → 모델이 아니라 조각마다 올리고, 들어올 때마다 다시 올린다
	local function rise(door: Model, animate: boolean)
		if risen[door] then
			return
		end
		risen[door] = true
		local height = door:GetAttribute("Rise")
		local lift = if type(height) == "number" then height else math.max(door:GetExtentsSize().Y - 1, 0)
		local closed: { [BasePart]: CFrame } = {}
		local up = if animate then 0 else lift
		local function take(part: Instance)
			if part:IsA("BasePart") then
				closed[part] = closed[part] or part.CFrame
				part.CanCollide = false
				part.CFrame = closed[part] + Vector3.new(0, up, 0)
			end
		end
		door.DescendantAdded:Connect(take)
		for _, part in door:GetDescendants() do
			take(part)
		end
		if not animate then
			return
		end
		local started = os.clock()
		local connection: RBXScriptConnection
		connection = RunService.Heartbeat:Connect(function()
			local t = math.clamp((os.clock() - started) / RISE_SECONDS, 0, 1)
			up = lift * (t * t * (3 - 2 * t))
			for part in closed do
				take(part)
			end
			if t >= 1 then
				connection:Disconnect()
			end
		end)
	end

	local function door(instance: Instance, animate: boolean)
		local id = instance:GetAttribute("DoorId")
		if instance:IsA("Model") and type(id) == "string" and opened[id] then
			rise(instance, animate)
		end
	end

	local function lever(instance: Instance)
		if not instance:IsA("BasePart") then
			return
		end
		task.spawn(function()
			local prompt = instance:WaitForChild("DoorPrompt", 30)
			local id = instance:GetAttribute("DoorId")
			if prompt and prompt:IsA("ProximityPrompt") and type(id) == "string" and opened[id] then
				prompt.Enabled = false
			end
		end)
	end

	-- 열린 문을 화면에 반영한다(animate = 방금 열었을 때만 천천히)
	local function apply(animate: boolean)
		for _, instance in CollectionService:GetTagged("OwnDoor") do
			door(instance, animate)
		end
		for _, instance in CollectionService:GetTagged("DoorLever") do
			lever(instance)
		end
	end

	remote.OnClientEvent:Connect(function(kind: string, payload: any)
		if kind == "State" and type(payload) == "table" then
			for id in payload do
				opened[id] = true
			end
			apply(false)
		elseif kind == "Open" and type(payload) == "string" then
			opened[payload] = true
			apply(true)
		end
	end)
	CollectionService:GetInstanceAddedSignal("OwnDoor"):Connect(function(instance)
		door(instance, false)
	end)
	CollectionService:GetInstanceAddedSignal("DoorLever"):Connect(lever)
	remote:FireServer("Hello")
end

return DoorView
