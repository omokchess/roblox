--!strict
--[[
	StopLiftService — 여러 층에 서는 승강기(광산, 2026-12-27). tools/mine_build.py 가 지은 모델(태그 StopLift):
	  Cab                칸(Home 층에 놓여 있음). Cab/Door = 달리는 동안만 닫히는 문, Cab/Buttons/<층> = 층 단추(누르면 간다)
	  Gate_<층>          층마다 막는 쇠살문(칸이 와 있을 때만 열린다)
	  Call_<층>          부르는 단추
	  Hatch              Home 층의 수직굴 덮개(칸이 그 아래로 다닐 때만 열린다. 없어도 된다)
	  속성 Stops = [[층, 높이], …] JSON · Home · Speed · Title · Face(단추가 보이는 면) · Hatch(덮개 높이)
	  속성 Sealed = "B3,B5" 처음에 안 이어진 층. 그 층에서 부르면 이어진다(지름길은 안쪽에서 연다). 서버 전체에 열린다
	누른 순서대로 간다. 칸은 RigidMover 로 끌어 탄 사람이 같이 실려 간다.
]]

local CollectionService = game:GetService("CollectionService")
local HttpService = game:GetService("HttpService")

local RigidMover = require(script.Parent.RigidMover)

local StopLiftService = {}

local HOLD = 2.5 -- 다음 층으로 떠나기 전 문을 열어 두는 시간(초)
local LIT, IDLE, SHUT = Color3.fromRGB(255, 190, 104), Color3.fromRGB(118, 90, 62), Color3.fromRGB(52, 48, 46)

-- 문·덮개 여닫기: 보이고 막히거나, 안 보이고 안 막히거나
local function shut(holder: Instance?, on: boolean)
	if holder then
		for _, d in holder:GetDescendants() do
			if d:IsA("BasePart") then
				d.Transparency = if on then 0 else 1
				d.CanCollide = on
			end
		end
	end
end

local function setup(holder: Model)
	local cab = holder:FindFirstChild("Cab") :: Model
	local buttons = cab:FindFirstChild("Buttons") :: Instance
	local home = holder:GetAttribute("Home") :: string
	local title = holder:GetAttribute("Title") :: string
	local speed = holder:GetAttribute("Speed") :: number
	local height: { [string]: number } = {}
	local names: { string } = {}
	for _, stop in HttpService:JSONDecode(holder:GetAttribute("Stops") :: string) do
		height[stop[1]] = stop[2]
		table.insert(names, stop[1])
	end
	local sealed: { [string]: boolean } = {}
	for _, name in string.split((holder:GetAttribute("Sealed") :: string?) or "", ",") do
		sealed[name] = true
	end

	local root = Instance.new("Part")
	root.Name = "LiftRoot"
	root.Size = Vector3.one
	root.Transparency = 1
	root.CanCollide, root.CanQuery, root.CanTouch = false, false, false
	root.Massless = true
	root.CFrame = cab:GetPivot()
	root.Parent = cab
	local base = root.CFrame - Vector3.new(0, height[home], 0)
	local parts: { BasePart } = {}
	for _, d in cab:GetDescendants() do
		if d:IsA("BasePart") then
			table.insert(parts, d)
		end
	end
	local mover = RigidMover.new(root, parts)
	mover:Guard(cab)

	local at, queue, moving = home, {} :: { string }, false
	local prompts: { [string]: ProximityPrompt } = {}

	local function refresh()
		for _, name in names do
			shut(holder:FindFirstChild("Gate_" .. name), moving or at ~= name)
			local p = prompts[name]
			p.Enabled = moving or at ~= name
			p.ActionText = if sealed[name] then "승강기 잇기" else "승강기 부르기"
			local b = buttons:FindFirstChild(name) :: BasePart
			b.Color = if sealed[name] then SHUT elseif at == name or table.find(queue, name) then LIT else IDLE
		end
		shut(cab:FindFirstChild("Door"), moving)
	end

	local function run()
		while #queue > 0 do
			local target = queue[1]
			moving = true
			refresh()
			local low = math.min(height[at], height[target]) < height[home]
			if low then
				shut(holder:FindFirstChild("Hatch"), false)
			end
			mover:Glide(base + Vector3.new(0, height[at], 0), base + Vector3.new(0, height[target], 0), speed)
			at = target
			moving = false
			table.remove(queue, 1)
			if height[at] >= height[home] then
				shut(holder:FindFirstChild("Hatch"), true)
			end
			refresh()
			task.wait(HOLD)
		end
	end
	local running = false
	local function want(name: string)
		if sealed[name] or table.find(queue, name) or (at == name and not moving) then
			return
		end
		table.insert(queue, name)
		refresh()
		if not running then
			running = true
			task.spawn(function()
				run()
				running = false
			end)
		end
	end

	for _, name in names do
		local p = Instance.new("ProximityPrompt")
		p.ObjectText = title .. " · " .. name
		p.HoldDuration = 0.2
		p.MaxActivationDistance = 12
		p.RequiresLineOfSight = false
		p.Parent = holder:FindFirstChild("Call_" .. name)
		p.Triggered:Connect(function()
			sealed[name] = nil
			want(name)
		end)
		prompts[name] = p

		local b = buttons:FindFirstChild(name) :: BasePart
		local gui = Instance.new("SurfaceGui")
		gui.Face = Enum.NormalId[holder:GetAttribute("Face") :: string]
		gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
		gui.PixelsPerStud = 40
		gui.Parent = b
		local label = Instance.new("TextLabel")
		label.Size = UDim2.fromScale(1, 1)
		label.BackgroundTransparency = 1
		label.Text = name
		label.Font = Enum.Font.GothamBold
		label.TextScaled = true
		label.TextColor3 = Color3.fromRGB(28, 24, 20)
		label.Parent = gui
		local click = Instance.new("ClickDetector")
		click.MaxActivationDistance = 24
		click.Parent = b
		click.MouseClick:Connect(function()
			want(name)
		end)
	end
	refresh()
end

function StopLiftService.Start()
	local function hook(holder: Instance)
		if holder:IsA("Model") then
			task.defer(setup, holder)
		end
	end
	for _, holder in CollectionService:GetTagged("StopLift") do
		hook(holder)
	end
	CollectionService:GetInstanceAddedSignal("StopLift"):Connect(hook)
end

return StopLiftService
