--!strict
--[[
	TreeSway — 맵 전역의 나무와 풀이 바람에 흔들린다(2026-12-28 사용자: "맵 전역의 나무가 바람에 흔들리게 해줘", 12-29 "풀도 흔들리게 하고", "심연쪽 나무랑 풀은 흔들리지 않도록").
	줄기(부딪히는 메시)는 그대로 두고 잎 · 가지만 밑동을 축으로 살짝 기울인다. 바람은 서쪽에서 동쪽으로 물결처럼 지나간다:
	가까운 나무들이 함께 눕고 차례로 일어선다. 카메라 가까이 있는 것만, 화면에서만(서버 · 판정은 그대로).
]]

local RunService = game:GetService("RunService")

local TreeSway = {}

-- 흔들 틀 이름(앞부분). 세계수 · 쓰러진 나무는 산처럼 커서 뺀다
local TREES = { "^Oak_", "^Giant_", "^Birch_", "^Pine_", "^Palm_", "^Bush_", "^Snow_Pine", "^Snow_Birch", "^V_Bloom_", "^Y_Brd", "^Y_Cyp", "^Y_Man", "^Y_Bush", "^Y_Giant" }
local GRASS = { "^V_Tuft_", "^V_Fern_", "^V_Flower_", "^V_Pampas_", "^D_Grass_", "^D_Bush_Ash", "^Y_Reed_", "^Z_Bush" }
local STILL = { "^Basalt", "^Marble", "^Sand", "^Bk", "^Wood", "^Trunk", "^GiantBark", "^GiantDark", "^Bark", "^Origin", "^막이" }
local REACH = 300 -- 큰 나무는 키만큼 더 멀리
local GRASS_REACH = 130
local DEEP = 2.5 -- 풀은 땅속 이만큼 아래를 축으로 기운다: 넓은 포기의 가장자리가 들리지 않고 끝만 쓸린다
local WIND = Vector3.new(0.94, 0, 0.34) -- 부는 쪽
local AXIS = Vector3.new(0, 1, 0):Cross(WIND).Unit

type Tree = { Grass: boolean, Base: CFrame, Tall: number, Wide: number, Phase: number, Near: boolean, Parts: { BasePart }, Home: { CFrame } }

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

-- 풀: 더 잘게 떨고, 가장자리가 .5 넘게 들리지 않는 만큼만 눕는다(뿌리가 땅속 .5 까지 있다)
function TreeSway.bend(at: Vector3, tall: number, wide: number, phase: number, t: number): number
	local gust = 0.5 + 0.5 * math.sin(t * 0.55 - at:Dot(WIND) / 55)
	local quick = math.sin(t * 3.3 + phase)
	return math.min((0.25 + tall * 0.06) / (tall + DEEP), 0.42 / wide) * (gust * 0.75 + quick * (0.15 + gust * 0.25))
end

function TreeSway.Start()
	local surface = workspace:WaitForChild("Surface")
	local trees: { [Model]: Tree } = {}
	local kinds: { [string]: string } = {}
	local function kind(name: string): string
		local k = kinds[name]
		if not k then
			k = if any(name, TREES) then "나무" elseif any(name, GRASS) then "풀" else ""
			kinds[name] = k
		end
		return k
	end

	local function add(inst: Instance)
		local m = inst.Parent
		if not inst:IsA("MeshPart") or not m or not m:IsA("Model") or kind(m.Name) == "" or any(inst.Name, STILL) then
			return
		end
		local abyss = surface:FindFirstChild("심연") -- 심연은 죽은 듯 멈춰 있다
		if abyss and m:IsDescendantOf(abyss) then
			return
		end
		local q = trees[m]
		if not q then
			local p = m:GetPivot().Position
			local grass = kind(m.Name) == "풀"
			q = { Grass = grass, Base = CFrame.new(p - Vector3.new(0, if grass then DEEP else 0, 0)), Tall = if grass then 1 else 4, Wide = 1, Phase = (p.X * 0.37 + p.Z * 0.61) % 6.28, Near = false, Parts = {}, Home = {} }
			trees[m] = q
		end
		if table.find(q.Parts, inst) then
			return
		end
		table.insert(q.Parts, inst)
		table.insert(q.Home, inst.CFrame)
		q.Tall = math.max(q.Tall, inst.Position.Y + inst.Size.Y / 2 - q.Base.Y - (if q.Grass then DEEP else 0))
		q.Wide = math.max(q.Wide, inst.Size.X / 2, inst.Size.Z / 2)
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
				local near = (q.Base.Position - eye).Magnitude < (if q.Grass then GRASS_REACH else REACH + q.Tall * 2)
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
			local back, turn = q.Base:Inverse(), CFrame.identity
			if not q.Grass then
				turn = q.Base * CFrame.fromAxisAngle(AXIS, TreeSway.lean(q.Base.Position, q.Tall, q.Phase, t)) * back
			end
			for i, p in q.Parts do
				if q.Grass then -- 한 포기 안의 빛깔마다 조금씩 어긋나게
					turn = q.Base * CFrame.fromAxisAngle(AXIS, TreeSway.bend(q.Base.Position, q.Tall, q.Wide, q.Phase + i * 0.8, t)) * back
				end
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
