--!nocheck
--[[
	Colosseum_Kit.luau — 2026-12-23. models/ColosseumKit.fbx 를 가져온 Workspace.ColosseumKit 을 틀로 갈라 ServerStorage.RomanKit 에 넣는다.
	메시 이름 = 틀 이름(Colo_…) + "_" + 재질. 원점 표지 ColoOrigin_Marker 로 블렌더 원점(투기장 가운데, 높이 0)을 되찾는다.
	메시는 모두 충돌 끔 — 걷는 바닥·벽은 tools/geo_colosseum.py 의 안 보이는 상자가 맡는다.
]]
local RGB = Color3.fromRGB
local M = Enum.Material
-- <색표 (models/build_colosseum.py 가 적는다)
local SKIN = {
	Travertine = { RGB(160, 149, 127), M.Limestone },
	TravertineD = { RGB(128, 118, 101), M.Limestone },
	TravertineL = { RGB(181, 171, 149), M.Limestone },
	MarbleWall = { RGB(176, 168, 152), M.Marble },
	Brick = { RGB(118, 76, 60), M.Brick },
	Concrete = { RGB(97, 88, 80), M.Concrete },
	BasaltLight = { RGB(78, 72, 70), M.Basalt },
	Bronze = { RGB(132, 102, 60), M.Metal },
	Verdigris = { RGB(72, 108, 98), M.CorrodedMetal },
	Iron = { RGB(56, 54, 58), M.CorrodedMetal },
	Wood = { RGB(84, 62, 46), M.WoodPlanks },
	Fabric = { RGB(124, 44, 34), M.Fabric },
	FabricL = { RGB(150, 128, 98), M.Fabric },
	Ash = { RGB(134, 125, 118), M.Sand },
	Lava = { RGB(255, 96, 32), M.Neon },
}
-- 색표>

local SS = game:GetService("ServerStorage")
local kit = SS:FindFirstChild("RomanKit") or Instance.new("Folder")
kit.Name = "RomanKit"
kit.Parent = SS
local imp = assert(workspace:FindFirstChild("ColosseumKit"), "Workspace.ColosseumKit 이 없다(FBX 를 먼저 가져온다)")
local origin = assert(imp:FindFirstChild("ColoOrigin_Marker", true), "원점 표지가 없다").Position

local groups, count = {}, 0
for _, p in imp:GetDescendants() do
	local name, key = p.Name:match("^(Colo_%w+)_(%w+)~?%d*$")
	if p:IsA("BasePart") and name then
		local look = assert(SKIN[key], "모르는 재질 " .. p.Name)
		groups[name] = groups[name] or {}
		table.insert(groups[name], p)
		p.Color, p.Material = look[1], look[2]
		p.DoubleSided = true
		p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery = true, false, false, false
		p.CollisionFidelity = Enum.CollisionFidelity.Box
		p.RenderFidelity = Enum.RenderFidelity.Automatic
		p.CFrame -= origin
		count += 1
	end
end
for name, list in groups do
	local old = kit:FindFirstChild(name)
	if old then
		old:Destroy()
	end
	local m = Instance.new("Model")
	m.Name = name
	for _, p in list do
		p.Parent = m
	end
	m.WorldPivot = CFrame.new()
	m.Parent = kit
end
imp:Destroy()
print("콜로세움 메시", count)
