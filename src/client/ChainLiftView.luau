--!strict
--[[
	ChainLiftView — 큰산 사슬 곤돌라의 사슬 · 감개통 · 바퀴를 칸에 맞춰 돌린다(2026-12-27 사용자: "커다란 사슬에 꽂아두고, 사슬이 위로 올라갔다 내려갔다 하면서").
	칸은 서버(MastLiftService)가 움직인다. 여기서는 칸이 간 거리만큼 고리를 사슬 길을 따라 옮길 뿐이라 칸과 늘 한 몸으로 보인다.
	모델(꼬리표 SnowMastLift)의 속성 ChainPath = JSON { x, pitch, pin(칸이 꿰인 자리의 길이), segs } — tools/geo_peak.py 의 chain_path() 가 적는다
	  segs: { "a", 가운데 y, z, 처음 반지름, 끝 반지름, 처음 각, 끝 각 } 또는 { "l", y0, z0, y1, z1 }
	모델 안: 사슬(고리들) · 감개통 · 작은톱니 · 도르래
]]

local CollectionService = game:GetService("CollectionService")
local HttpService = game:GetService("HttpService")
local RunService = game:GetService("RunService")

local ChainLiftView = {}

local function setup(holder: Model)
	local path = HttpService:JSONDecode(holder:GetAttribute("ChainPath") :: string)
	local pitch: number, pin: number, x: number = path.pitch, path.pin, path.x
	local total, lengths = 0, {}
	for i, s in path.segs do
		lengths[i] = if s[1] == "a" then (s[4] + s[5]) / 2 * math.abs(s[7] - s[6]) else math.sqrt((s[4] - s[2]) ^ 2 + (s[5] - s[3]) ^ 2)
		total += lengths[i]
	end
	local function at(u: number): Vector3
		u = math.clamp(u, 0, total)
		for i, s in path.segs do
			if u <= lengths[i] or i == #path.segs then
				local f = u / lengths[i]
				if s[1] == "a" then
					local r, a = s[4] + (s[5] - s[4]) * f, s[6] + (s[7] - s[6]) * f
					return Vector3.new(x, s[2] + r * math.sin(a), s[3] + r * math.cos(a))
				end
				return Vector3.new(x, s[2] + (s[4] - s[2]) * f, s[3] + (s[5] - s[3]) * f)
			end
			u -= lengths[i]
		end
		return Vector3.zero
	end

	local cab = holder:WaitForChild("Sn3_MastLift")
	local root = cab:WaitForChild("LiftRoot") :: BasePart
	local links = holder:WaitForChild("사슬"):GetChildren() :: { any }
	local wheels = {}
	for name, ratio in { ["감개통"] = path.drum, ["작은톱니"] = path.pinion, ["도르래"] = path.sheave } do
		local wheel = holder:WaitForChild(name):FindFirstChildWhichIsA("Model") :: Model
		table.insert(wheels, { model = wheel, home = wheel:GetPivot(), ratio = ratio })
	end

	local last = 0
	RunService.PreRender:Connect(function()
		local bottom = holder:GetAttribute("Bottom")
		if typeof(bottom) ~= "Vector3" then
			return
		end
		local moved = (root.Position - bottom).Magnitude
		if math.abs(moved - last) < 0.005 then
			return
		end
		last = moved
		for i, link in links do
			local u = (pin + (i - 1) * pitch + moved) % total
			local a, b = at(u - pitch / 2), at(u + pitch / 2)
			local d = (b - a).Unit
			link:PivotTo(CFrame.fromMatrix((a + b) / 2, if i % 2 == 1 then Vector3.xAxis else d:Cross(Vector3.xAxis), d))
		end
		for _, w in wheels do
			w.model:PivotTo(w.home * CFrame.Angles(moved * w.ratio, 0, 0))
		end
	end)
end

function ChainLiftView.Start()
	local function hook(holder: Instance)
		if holder:IsA("Model") and holder:GetAttribute("ChainPath") then
			task.spawn(setup, holder)
		end
	end
	for _, holder in CollectionService:GetTagged("SnowMastLift") do
		hook(holder)
	end
	CollectionService:GetInstanceAddedSignal("SnowMastLift"):Connect(hook)
end

return ChainLiftView
