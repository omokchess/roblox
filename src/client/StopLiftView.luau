--!strict
--[[
	StopLiftView — 광산 승강기의 줄과 꼭대기 바퀴를 칸에 맞춰 움직인다(2026-12-27).
	칸은 서버(StopLiftService)가 움직인다. 모델(꼬리표 StopLift)의 속성 CableTop = 줄이 올라가 닿는 높이, 자식 Wheels = 바퀴 틀들(축 = z).
]]
local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")

local WHEEL = 8 -- 바퀴 반지름(models/mine_kit.py wheel)

local StopLiftView = {}

local function setup(holder: Instance)
	local cage = holder:WaitForChild("Cab"):WaitForChild("V_Cage") :: Model
	local body = cage:FindFirstChildWhichIsA("BasePart", true) :: BasePart
	local top = holder:GetAttribute("CableTop") :: number
	local pivot, size = cage:GetBoundingBox()
	local ring = pivot.Position + Vector3.new(0, size.Y / 2 - 0.6, 0)
	local rise = ring.Y - body.Position.Y -- 칸 고리는 칸 몸에서 늘 이만큼 위

	local cable = Instance.new("Part")
	cable.Name, cable.Anchored, cable.CanCollide, cable.CanQuery, cable.CanTouch = "Cable", true, false, false, false
	cable.Material, cable.Color = Enum.Material.Metal, Color3.fromRGB(46, 47, 51)
	cable.Parent = holder

	local wheels: { [Model]: CFrame } = {}
	local folder = holder:FindFirstChild("Wheels")
	for _, wheel in if folder then folder:GetChildren() else {} do
		wheels[wheel :: Model] = (wheel :: Model):GetPivot()
	end

	local start, last = body.Position.Y, math.huge
	RunService.PreRender:Connect(function()
		local y = body.Position.Y
		if math.abs(y - last) < 0.005 then
			return
		end
		last = y
		local length = math.max(0.5, top - y - rise)
		cable.Size = Vector3.new(0.55, length, 0.55)
		cable.CFrame = CFrame.new(ring.X, y + rise + length / 2, ring.Z)
		for wheel, home in wheels do
			wheel:PivotTo(home * CFrame.Angles(0, 0, (start - y) / WHEEL)) -- 칸이 오르면 줄이 바퀴 위로 넘어가 산 쪽으로 간다
		end
	end)
end

function StopLiftView.Start()
	for _, holder in CollectionService:GetTagged("StopLift") do
		task.spawn(setup, holder)
	end
	CollectionService:GetInstanceAddedSignal("StopLift"):Connect(setup)
end

return StopLiftView
