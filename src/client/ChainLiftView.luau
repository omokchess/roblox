--!strict
--[[
	ChainLiftView — 큰산 사슬 곤돌라의 사슬 · 감개통 · 바퀴를 칸에 맞춰 돌린다(2026-12-27 사용자: "커다란 사슬에 꽂아두고, 사슬이 위로 올라갔다 내려갔다 하면서",
	"사슬이 올라가거나 내려올 때마다 양도 실시간으로 반영되게 … 진짜 사슬로 끄는 것처럼").
	칸은 서버(MastLiftService)가 움직인다. 여기서는 칸이 간 거리(moved)로 고리 하나하나의 자리를 다시 셈한다. 고리는 새로 생기거나 사라지지 않는다.
	w = 사슬 안쪽 끝에서 잰 길이. 통에 감긴 길이 wound = 꿰인 고리의 w - (통에서 칸까지 거리) → 칸이 오르면 그만큼 풀리고 내려오면 그만큼 감긴다.
	모델(꼬리표 SnowMastLift)의 속성 ChainPath = JSON — tools/geo_peak.py 의 chain_path() 가 적는다(셈도 그쪽 chain_at() 과 같다)
	  x, pitch, wp(꿰인 고리의 w), pin{y,z}, axis{y,z}, step + turn/rad/lat(w 가 step 늘 때마다 감긴 각 · 반지름 · 옆 자리)
	  segs(칸이 아래 있을 때 꿰인 자리부터 우물까지): { "a", 가운데 y, z, 반지름, 처음 각, 끝 각 } 또는 { "l", y0, z0, y1, z1 }
	모델 안: 사슬(고리들) · 감개통 · 작은톱니 · 도르래
]]

local CollectionService = game:GetService("CollectionService")
local HttpService = game:GetService("HttpService")
local RunService = game:GetService("RunService")

local ChainLiftView = {}

local function setup(holder: Model)
	local path = HttpService:JSONDecode(holder:GetAttribute("ChainPath") :: string)
	local pitch: number, wp: number, x: number, step: number = path.pitch, path.wp, path.x, path.step
	local wy: number, wz: number = path.axis[1], path.axis[2]
	local turn: { number }, rad: { number }, lat: { number } = path.turn, path.rad, path.lat
	local total, lengths = 0, {}
	for i, s in path.segs do
		lengths[i] = if s[1] == "a" then s[4] * math.abs(s[6] - s[5]) else math.sqrt((s[4] - s[2]) ^ 2 + (s[5] - s[3]) ^ 2)
		total += lengths[i]
	end

	-- 꿰인 자리에서 위로 u 만큼 간 곳
	local function above(u: number): Vector3
		for i, s in path.segs do
			if u <= lengths[i] or i == #path.segs then
				local f = u / lengths[i]
				if s[1] == "a" then
					local a = s[5] + (s[6] - s[5]) * f
					return Vector3.new(x, s[2] + s[4] * math.sin(a), s[3] + s[4] * math.cos(a))
				end
				return Vector3.new(x, s[2] + (s[4] - s[2]) * f, s[3] + (s[5] - s[3]) * f)
			end
			u -= lengths[i]
		end
		return Vector3.zero
	end
	-- 감긴 사슬의 w 자리: 감긴 각, 반지름, 옆 자리
	local function coil(w: number): (number, number, number)
		local q = math.clamp(w / step, 0, #turn - 1.001)
		local i = math.floor(q)
		local f = q - i
		return turn[i + 1] + (turn[i + 2] - turn[i + 1]) * f, rad[i + 1] + (rad[i + 2] - rad[i + 1]) * f, lat[i + 1] + (lat[i + 2] - lat[i + 1]) * f
	end

	local cab = holder:WaitForChild("Sn3_MastLift")
	local root = cab:WaitForChild("LiftRoot") :: BasePart
	local parts: { BasePart }, own: { CFrame } = {}, {}
	for _, link in holder:WaitForChild("사슬"):GetChildren() do
		local part = link:FindFirstChildWhichIsA("BasePart", true) :: BasePart
		table.insert(parts, part)
		table.insert(own, (link :: Model):GetPivot():ToObjectSpace(part.CFrame))
	end
	local frames: { CFrame } = table.create(#parts, CFrame.identity)
	local wheels = {}
	for _, name in { "감개통", "작은톱니", "도르래" } do
		local wheel = holder:WaitForChild(name):FindFirstChildWhichIsA("Model") :: Model
		wheels[name] = { model = wheel, home = wheel:GetPivot() }
	end
	local function spin(name: string, angle: number)
		wheels[name].model:PivotTo(wheels[name].home * CFrame.Angles(angle, 0, 0))
	end

	-- 칸이 pin 에 있을 때: 감긴 길이, 풀려 나가는 각(통이 돈 각은 여기서), 떨어지는 점
	local wound = wp
	local function solve(pin: Vector3): (number, number, Vector3)
		local y, z = pin.Y - wy, pin.Z - wz
		local d2 = y * y + z * z
		local out, from = 0, Vector3.zero
		for _ = 1, 5 do -- 반지름이 조금씩만 바뀌어 금방 모인다
			local _, r, side = coil(wound)
			local reach = math.sqrt(d2 - r * r)
			out = math.atan2((r * y + reach * z) / d2, (r * z - reach * y) / d2) % (2 * math.pi)
			from = Vector3.new(x + side, wy + r * math.sin(out), wz + r * math.cos(out))
			wound = wp - (pin - from).Magnitude
		end
		return out + (coil(wound)), out, from
	end
	local restPhase = solve(above(0))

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
		local pin = above(moved)
		local phase, _, from = solve(pin)
		local free = wp - wound
		local function at(w: number): Vector3
			if w >= wp then
				return above(w - wp + moved)
			elseif w > wound then
				return from:Lerp(pin, (w - wound) / free)
			end
			local a, r, side = coil(w)
			return Vector3.new(x + side, wy + r * math.sin(phase - a), wz + r * math.cos(phase - a))
		end
		for i, offset in own do
			local w = math.min((i - 0.5) * pitch, wp + total - moved - pitch / 2) -- 우물 바닥에 닿은 고리는 거기 쌓인다
			local a, b = at(w - pitch / 2), at(w + pitch / 2)
			local d = (b - a).Unit
			local right = (Vector3.xAxis - d * d.X).Unit
			frames[i] = CFrame.fromMatrix((a + b) / 2, if i % 2 == path.odd then right else d:Cross(right), d) * offset
		end
		workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
		spin("감개통", restPhase - phase)
		spin("작은톱니", (phase - restPhase) * path.pinion)
		spin("도르래", moved * path.sheave)
		holder:SetAttribute("Wound", wound) -- 점검용: 통에 감긴 길이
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
