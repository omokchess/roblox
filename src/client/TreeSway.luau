--!strict
--[[
	TreeSway — 맵 전역의 나무가 바람에 흔들린다(2026-12-28 사용자: "맵 전역의 나무가 바람에 흔들리게 해줘").
	줄기(부딪히는 메시)는 그대로 두고 잎 · 가지만 밑동을 축으로 살짝 기울인다. 바람은 서쪽에서 동쪽으로 물결처럼 지나간다:
	가까운 나무들이 함께 눕고 차례로 일어선다. 카메라 가까이 있는 것만, 화면에서만(서버 · 판정은 그대로).
]]

local RunService = game:GetService("RunService")

local TreeSway = {}

-- 흔들 틀 이름(앞부분). 세계수 · 쓰러진 나무는 산처럼 커서 뺀다
local TREES = { "^Oak_", "^Giant_", "^Birch_", "^Pine_", "^Palm_", "^Bush_", "^Snow_Pine", "^Snow_Birch", "^V_Blossom", "^Y_Brd", "^Y_Cyp", "^Y_Man", "^Y_Bush", "^Y_Giant" }
local STILL = { "^Wood", "^Trunk", "^GiantBark", "^GiantDark", "^Bark", "^Origin", "^막이" }
local REACH = 300 -- 큰 나무는 키만큼 더 멀리
local WIND = Vector3.new(0.94, 0, 0.34) -- 부는 쪽
local AXIS = Vector3.new(0, 1, 0):Cross(WIND).Unit

type Tree = { Base: CFrame, Tall: number, Phase: number, Near: boolean, Parts: { BasePart }, Home: { CFrame } }

local function any(name: string, list: { string }): boolean
	for _, p in list do
		if name:find(p) then
			return true
		end
	end
	return false
end

-- 밑동에서 잰 기울기(라디안). 우듬지가 옆으로 가는 거리 = .3 ~ 2.4 스터드
function TreeSway.lean(at: Vector3, tall: number, phase: number, t: number): number
	local gust = 0.5 + 0.5 * math.sin(t * 0.55 - at:Dot(WIND) / 55) -- 물결: 100 스터드 남짓마다 한 번
	local quick = math.sin(t * (2.6 - math.min(tall, 90) / 60) + phase)
	local far = math.min(2.4, 0.3 + tall * 0.022)
	return far / math.max(tall, 4) * (gust * 0.75 + quick * (0.18 + gust * 0.22))
end

function TreeSway.Start()
	local surface = workspace:WaitForChild("Surface")
	local trees: { [Model]: Tree } = {}

	local function add(inst: Instance)
		local m = inst.Parent
		if not inst:IsA("MeshPart") or not m or not m:IsA("Model") or not any(m.Name, TREES) or any(inst.Name, STILL) then
			return
		end
		local q = trees[m]
		if not q then
			local p = m:GetPivot().Position
			q = { Base = CFrame.new(p), Tall = 4, Phase = (p.X * 0.37 + p.Z * 0.61) % 6.28, Near = false, Parts = {}, Home = {} }
			trees[m] = q
		end
		if table.find(q.Parts, inst) then
			return
		end
		table.insert(q.Parts, inst)
		table.insert(q.Home, inst.CFrame)
		q.Tall = math.max(q.Tall, inst.Position.Y + inst.Size.Y / 2 - q.Base.Y)
	end
	local function remove(inst: Instance)
		local m = inst:IsA("MeshPart") and inst.Parent
		local q = m and trees[m :: any]
		local i = q and table.find(q.Parts, inst :: any)
		if q and i then
			(inst :: any).CFrame = q.Home[i] -- 스트리밍으로 나갔다 들어와도 제자리에서 시작
			table.remove(q.Parts, i)
			table.remove(q.Home, i)
			if #q.Parts == 0 then
				trees[m :: any] = nil
			end
		end
	end
	for _, top in { surface, workspace:FindFirstChild("Schneereich") } :: { Instance } do
		top.DescendantAdded:Connect(add)
		top.DescendantRemoving:Connect(remove)
		task.spawn(function()
			for i, d in top:GetDescendants() do
				add(d)
				if i % 4000 == 0 then
					task.wait()
				end
			end
		end)
	end

	local live: { Tree } = {}
	task.spawn(function()
		while true do
			local cam = workspace.CurrentCamera
			local eye = cam and cam.CFrame.Position or Vector3.zero
			local now = {}
			for _, q in trees do
				local near = (q.Base.Position - eye).Magnitude < REACH + q.Tall * 2
				if near then
					table.insert(now, q)
				elseif q.Near then
					workspace:BulkMoveTo(q.Parts, q.Home, Enum.BulkMoveMode.FireCFrameChanged)
				end
				q.Near = near
			end
			live = now
			task.wait(0.5)
		end
	end)

	local odd = false
	RunService.PreRender:Connect(function()
		odd = not odd -- 두 장에 한 번이면 이만한 느린 흔들림엔 충분하다
		if odd then
			return
		end
		local t = workspace:GetServerTimeNow() % 3600
		local parts, to = {}, {}
		for _, q in live do
			local turn = q.Base * CFrame.fromAxisAngle(AXIS, TreeSway.lean(q.Base.Position, q.Tall, q.Phase, t)) * q.Base:Inverse()
			for i, p in q.Parts do
				table.insert(parts, p)
				table.insert(to, turn * q.Home[i])
			end
		end
		if #parts > 0 then
			workspace:BulkMoveTo(parts, to, Enum.BulkMoveMode.FireCFrameChanged)
		end
	end)
end

return TreeSway
