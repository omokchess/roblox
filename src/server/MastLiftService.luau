--!strict
--[[
	MastLiftService — 계류탑 승강기(1층 ↔ 승강장). 계단도 있으니 편의용.
	Studio 에서 tools/Snow_Town3.luau 가 지은 모델(태그 SnowMastLift):
	  Sn3_MastLift   승강기 칸(1층 자리에 놓여 있음)
	  Call_Bottom / Call_Top   1층·승강장 문 옆 ProximityPrompt 자리(고정, 보이지 않는 파트)
	  속성 Rise = 올라가는 높이(스터드, 48)
	  속성 Speed = 빠르기(없으면 9). 높은 벽을 오르는 사막 승강기는 14
	  속성 Run = 위로 가면서 옆으로 가는 거리(Vector3, 없으면 곧게 위로). 큰산 곤돌라는 비탈을 따라 비스듬히 오른다
	  속성 Title = 안내 이름(없으면 "승강기")
	  속성 StartTop = 칸이 위에 놓여 있음. 아래에서 처음 부를 때까지 위에서는 못 탄다(지름길은 안쪽에서 연다)
	탄 사람은 칸 안 서 있기 → 칸을 비고정 한 몸으로 풀어 서버가 끄므로 같이 실려 간다(RigidMover).
]]

local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")

local RigidMover = require(script.Parent.RigidMover)

local MastLiftService = {}

local SPEED = 9 -- 스터드/초
local RAMP = 1.6 -- 비탈 곤돌라가 빨라지고 느려지는 시간(초)

local function setup(holder: Model)
	local cab = holder:FindFirstChild("Sn3_MastLift")
	local callBottom = holder:FindFirstChild("Call_Bottom")
	local callTop = holder:FindFirstChild("Call_Top")
	if
		not (
			cab
			and cab:IsA("Model")
			and callBottom
			and callBottom:IsA("BasePart")
			and callTop
			and callTop:IsA("BasePart")
		)
	then
		warn("MastLiftService: 승강기 칸 또는 Call_Bottom/Call_Top 없음")
		return
	end
	local rise = (holder:GetAttribute("Rise") :: number?) or 48
	local travel = Vector3.new(0, rise, 0) + ((holder:GetAttribute("Run") :: Vector3?) or Vector3.zero)
	local speed = (holder:GetAttribute("Speed") :: number?) or SPEED

	local root = Instance.new("Part")
	root.Name = "LiftRoot"
	root.Size = Vector3.one
	root.Transparency = 1
	root.CanCollide = false
	root.CanQuery = false
	root.CanTouch = false
	root.Massless = true
	root.CFrame = cab:GetPivot()
	root.Parent = cab

	local inside = Instance.new("Part") -- 칸 안 버튼 자리
	inside.Name = "CabPad"
	inside.Size = Vector3.one
	inside.Transparency = 1
	inside.CanCollide = false
	inside.CanQuery = false
	inside.CanTouch = false
	inside.Massless = true
	local box, size = cab:GetBoundingBox()
	inside.CFrame = box * CFrame.new(0, 4 - size.Y / 2, 0) -- 바닥에서 허리 높이(큰 칸은 가운데가 머리 위라 손이 안 닿는다)
	inside.Parent = cab

	local parts: { BasePart } = {}
	for _, d in cab:GetDescendants() do
		if d:IsA("BasePart") then
			table.insert(parts, d)
		end
	end
	local mover = RigidMover.new(root, parts)
	local sealed = holder:GetAttribute("StartTop") == true
	local bottomCF = if sealed then root.CFrame - travel else root.CFrame
	local topCF = bottomCF + travel
	holder:SetAttribute("Bottom", bottomCF.Position) -- 사슬을 돌리는 화면(ChainLiftView)이 칸이 간 거리를 잰다

	local function newPrompt(parent: Instance): ProximityPrompt
		local p = Instance.new("ProximityPrompt")
		p.ObjectText = (holder:GetAttribute("Title") :: string?) or "승강기"
		p.HoldDuration = 0.2
		p.MaxActivationDistance = 10
		p.RequiresLineOfSight = false
		p.Parent = parent
		return p
	end
	local pCab, pBottom, pTop = newPrompt(inside), newPrompt(callBottom), newPrompt(callTop)
	pCab.MaxActivationDistance = math.max(10, size.X / 2 + 1)

	local at = if sealed then "top" else "bottom"
	local moving = false
	local function refresh()
		pCab.ActionText = if at == "bottom" then "올라가기" else "내려가기"
		pBottom.ActionText = if at == "bottom" then "올라가기" else "승강기 부르기"
		pTop.ActionText = if at == "top" then "내려가기" else "승강기 부르기"
		for _, p in { pCab, pBottom, pTop } do
			p.Enabled = not moving and (not sealed or p == pBottom)
		end
	end
	refresh()

	local function go(target: string)
		if moving or target == at then
			return
		end
		moving = true
		sealed = false
		refresh()
		local from, to = if target == "top" then bottomCF else topCF, if target == "top" then topCF else bottomCF
		-- 긴 비탈은 일정한 빠르기로: 가운데가 1.5배 빨라지는 곡선이면 물리(초속 약 70)가 못 따라와 도착 전에 선다
		local long, dist = holder:GetAttribute("Run") ~= nil, travel.Magnitude
		local duration = dist / speed + (if long then RAMP else 0)
		mover:Begin()
		local started = os.clock()
		while true do
			local t = math.min(os.clock() - started, duration)
			local f = t / duration
			local e = f * f * (3 - 2 * f)
			if long then
				local rest = duration - t
				e = (
					if t < RAMP
						then speed * t * t / (2 * RAMP)
						elseif rest < RAMP then dist - speed * rest * rest / (2 * RAMP)
						else speed * (t - RAMP / 2)
				) / dist
			end
			mover:Move(from:Lerp(to, e))
			if f >= 1 then
				break
			end
			RunService.Heartbeat:Wait()
		end
		while (root.Position - to.Position).Magnitude > 0.3 and os.clock() - started < duration + 6 do
			RunService.Heartbeat:Wait() -- 칸이 뒤처졌으면 다 온 다음에 고정한다
		end
		mover:End(to)
		at = target
		moving = false
		refresh()
	end

	local function other(): string
		return if at == "bottom" then "top" else "bottom"
	end
	pCab.Triggered:Connect(function()
		task.spawn(go, other())
	end)
	pBottom.Triggered:Connect(function()
		task.spawn(go, if at == "bottom" then "top" else "bottom")
	end)
	pTop.Triggered:Connect(function()
		task.spawn(go, if at == "top" then "bottom" else "top")
	end)
end

function MastLiftService.Start()
	local function hook(holder: Instance)
		if holder:IsA("Model") then
			task.defer(setup, holder)
		end
	end
	for _, holder in CollectionService:GetTagged("SnowMastLift") do
		hook(holder)
	end
	CollectionService:GetInstanceAddedSignal("SnowMastLift"):Connect(hook)
end

return MastLiftService
