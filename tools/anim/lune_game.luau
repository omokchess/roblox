--[[
	lune_game.luau — 스튜디오와 같은 모듈 트리(tools/sync.json)를 Lune 에 짓고 require 를 잇는다. (2026-12-15)
	build_anim_place · import_anim_place 가 쓴다. 먼저 python tools/studio_sync.py 로 sync.json 을 새로 만들 것.

	local G = require("./lune_game")()
	G.require(G.game:GetService("ReplicatedStorage").Shared.Combat.MotionImport)
	G.run("파일.luau", script 자리 Instance 또는 nil)   — 스튜디오 스크립트처럼 돌린다
	G.tops = 맨 위 모듈 마디들(플레이스로 저장할 때 지우려고)
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local serde = require("@lune/serde")
local roblox = require("@lune/roblox")
local task = require("@lune/task")

local Instance = roblox.Instance

return function()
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

	-- luau.load 는 환경 표의 메타테이블 __index 를 보지 않는다 — 전역은 표에 바로 넣는다
	local GLOBALS = {
		game = game,
		workspace = workspace,
		task = task,
		Instance = Instance,
		CFrame = roblox.CFrame,
		Vector3 = roblox.Vector3,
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

	return { game = game, workspace = workspace, tops = tops, run = run, require = fakeRequire }
end
