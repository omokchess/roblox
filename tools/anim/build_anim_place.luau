--[[
	build_anim_place.luau — 애니메이션 전용 플레이스 파일을 짓는다(Studio 없이). (2026-12-15)

	돌리는 법(프로젝트 루트):
	  python tools/studio_sync.py && lune run tools/anim/build_anim_place.luau [--force]
	결과: animation/DeProfundis_Animation.rbxl — 스튜디오에서 파일 열기(더블클릭)로 연다.
	**이미 있으면 덮어쓰지 않는다**(사용자가 짠 애니메이션이 들어 있다). 새로 지으려면 --force(옛 파일은 .bak 로 남김).

	내용은 tools/anim/AnimPlace_Content.luau 가 짓는다. 여기서는 스튜디오와 같은 모듈 트리(tools/sync.json)를 지어
	require 를 이어 주고, 관절대로 부품 자리를 맞춘 뒤, 모듈은 빼고(플레이스엔 스크립트가 없다) 저장한다.
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local serde = require("@lune/serde")
local roblox = require("@lune/roblox")
local process = require("@lune/process")
local task = require("@lune/task")

local Instance, CFrame, Vector3 = roblox.Instance, roblox.CFrame, roblox.Vector3
local OUT_DIR = "animation"
local OUT = OUT_DIR .. "/DeProfundis_Animation.rbxl"

local force = table.find(process.args, "--force") ~= nil
if fs.isFile(OUT) and not force then
	print("이미 있음: " .. OUT .. " — 사용자가 짠 애니메이션이 들어 있을 수 있어 덮어쓰지 않는다(새로 지으려면 --force)")
	process.exit(1)
end

--=== 스튜디오와 같은 모듈 트리 ===--
local game = Instance.new("DataModel")
local workspace = game:GetService("Workspace")
local sync = serde.decode("json", fs.readFile("tools/sync.json"))
local tops = {}
for _, item in sync do
	local node = game
	for i, name in item.path do
		local child = node:FindFirstChild(name)
		if i == 1 then
			child = game:GetService(name)
		elseif not child then
			local class = if i == #item.path then item.class elseif i > item.base then (item.chain[i - item.base] or "Folder") else "Folder"
			child = Instance.new(class)
			child.Name = name
			child.Parent = node
		end
		if i == 2 then
			tops[child] = true
		end
		node = child
	end
	node:SetAttribute("LuneFile", item.file)
end

local GLOBALS = {
	game = game,
	workspace = workspace,
	task = task,
	Instance = Instance,
	CFrame = CFrame,
	Vector3 = Vector3,
	Vector2 = roblox.Vector2,
	Color3 = roblox.Color3,
	UDim = roblox.UDim,
	UDim2 = roblox.UDim2,
	Rect = roblox.Rect,
	Enum = roblox.Enum,
	NumberSequence = roblox.NumberSequence,
	NumberSequenceKeypoint = roblox.NumberSequenceKeypoint,
	ColorSequence = roblox.ColorSequence,
	ColorSequenceKeypoint = roblox.ColorSequenceKeypoint,
	NumberRange = roblox.NumberRange,
	warn = print,
}

local cache = {}
local fakeRequire
local function run(file: string, scriptInstance: any)
	local env = table.clone(GLOBALS)
	env.script = scriptInstance
	env.require = fakeRequire
	return luau.load(fs.readFile(file), { debugName = file, environment = env })()
end
function fakeRequire(target)
	if typeof(target) ~= "Instance" then
		return require(target)
	end
	if cache[target] == nil then
		local file = target:GetAttribute("LuneFile")
		assert(file, "파일이 없는 모듈: " .. target:GetFullName())
		cache[target] = run(file, target)
	end
	return cache[target]
end

-- 편집 모드처럼 HumanoidRootPart(고정)에서 관절을 따라 부품 자리를 맞춘다(Transform 은 모두 0 으로 둔 뒤)
local function solveJoints(root: any)
	local joints = {}
	for _, d in root:GetDescendants() do
		if d:IsA("Motor6D") or d:IsA("Weld") then
			table.insert(joints, d)
		end
	end
	local placed = {}
	for _, d in root:GetDescendants() do
		if d:IsA("BasePart") and d.Anchored then
			placed[d] = true
		end
	end
	for _ = 1, 20 do
		local moved = false
		for _, j in joints do
			local p0, p1 = j.Part0, j.Part1
			if p0 and p1 and placed[p0] and not placed[p1] then
				p1.CFrame = p0.CFrame * j.C0 * j.C1:Inverse()
				placed[p1] = true
				moved = true
			end
		end
		if not moved then
			break
		end
	end
end

--=== 짓기 ===--
local result = run("tools/anim/AnimPlace_Content.luau", nil)
solveJoints(workspace)

-- 모듈은 뺀다(애니메이션 플레이스엔 게임 코드가 없다)
for top in tops do
	if top.Parent then
		top:Destroy()
	end
end

-- 빛·카메라: 밝은 낮, 그림자 부드럽게
local lighting = game:GetService("Lighting")
lighting.ClockTime = 14
lighting.Brightness = 2
lighting.Ambient = roblox.Color3.fromRGB(120, 120, 130)
lighting.OutdoorAmbient = roblox.Color3.fromRGB(140, 140, 150)
lighting.GlobalShadows = true
local cam = Instance.new("Camera")
cam.Name = "Camera"
cam.FieldOfView = 70
cam.CFrame = CFrame.lookAt(Vector3.new(-9, 7, -15), Vector3.new(0, 3, 0))
cam.Parent = workspace
workspace.CurrentCamera = cam

if not fs.isDir(OUT_DIR) then
	fs.writeDir(OUT_DIR)
end
if fs.isFile(OUT) then
	fs.copy(OUT, OUT .. ".bak", true)
end
fs.writeFile(OUT, roblox.serializePlace(game))
print(string.format("저장: %s — 직업 %d, 모션 %d개", OUT, result.Classes, result.Total))
for _, line in result.Lines do
	print("  " .. line)
end
