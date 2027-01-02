--[[
	gui_env — 스튜디오 없이 클라이언트 화면 모듈을 돌리는 바탕(gui_shot · tower_shot 이 같이 쓴다).
	sync.json 대로 모듈 나무를 세우고, 화면 나무를 JSON 으로 떠서 gui_shot.py 가 PNG 로 옮기게 한다.
	신호(Activated·MouseEnter·…)는 흉내라 Env.Fire(인스턴스, "Activated") 로 누른다. 트윈은 바로 끝난 것으로 친다.
]]
local fs = require("@lune/fs")
local serde = require("@lune/serde")
local roblox = require("@lune/roblox")
local luau = require("@lune/luau")

local Instance = roblox.Instance
local OUT = "tools/ui/shots" -- 이 도구들만 쓰는 폴더(tools/ui/out 은 UI 그림 원본이라 건드리지 않는다)
if not fs.isDir(OUT) then
	fs.writeDir(OUT)
end

local Env: any = { Out = OUT }

--=== 신호 흉내 ===--
local signals: { [any]: { [string]: any } } = {}
local function newSignal(): any
	local signal: any = { list = {} }
	function signal:Connect(fn)
		table.insert(self.list, fn)
		return { Disconnect = function() end }
	end
	function signal:Fire(...)
		for _, fn in self.list do
			fn(...)
		end
	end
	return signal
end
Env.Signal = newSignal
local function signalOf(inst: any, name: string): any
	signals[inst] = signals[inst] or {}
	signals[inst][name] = signals[inst][name] or newSignal()
	return signals[inst][name]
end
function Env.Fire(inst: any, name: string, ...: any)
	signalOf(inst, name):Fire(...)
end
for class, names in {
	GuiObject = { "MouseEnter", "MouseLeave", "InputBegan" },
	GuiButton = { "Activated", "MouseButton2Click" },
	ProximityPrompt = { "Triggered" },
} do
	for _, name in names do
		roblox.implementProperty(class, name, function(inst)
			return signalOf(inst, name)
		end)
	end
end
roblox.implementMethod("Instance", "GetPropertyChangedSignal", function(inst, name)
	return signalOf(inst, "Changed_" .. name)
end)
roblox.implementMethod("TweenService", "Create", function(_, inst, _, goal)
	return {
		Play = function()
			for key, value in goal do
				inst[key] = value
			end
		end,
	}
end)
-- 글자 폭(맑은 고딕 굵은 글씨, 글자 크기 100 기준). gui_shot.py 가 TextSize 의 0.86 배로 그린다
local ASCII = { 35, 32, 48, 61, 58, 88, 86, 28, 36, 36, 46, 72, 26, 41, 26, 44, 58, 58, 58, 58, 58, 58, 58, 58, 58, 58, 26, 26, 72, 72, 72, 45, 98, 70, 64, 64, 75, 54, 52, 72, 77, 31, 43, 65, 51, 96, 80, 78, 61, 78, 65, 57, 58, 73, 67, 101, 65, 61, 61, 36, 76, 36, 72, 43, 31, 54, 63, 49, 63, 55, 37, 63, 61, 27, 28, 56, 27, 92, 61, 62, 63, 63, 39, 46, 38, 61, 54, 80, 54, 54, 48, 36, 31, 36, 72 }
function Env.TextWidth(content: string, size: number): number
	local total = 0
	for _, code in utf8.codes(content) do
		total += ASCII[code - 31] or 100
	end
	return total / 100 * size * 0.86
end
roblox.implementMethod("TextService", "GetTextSize", function(_, content, size)
	local lines = content:split("\n")
	local widest = 0
	for _, line in lines do
		widest = math.max(widest, Env.TextWidth(line, size))
	end
	return roblox.Vector2.new(widest, #lines * size)
end)
roblox.implementMethod("CollectionService", "GetTagged", function()
	return {}
end)
roblox.implementMethod("CollectionService", "GetInstanceAddedSignal", newSignal)

local RenderStepped = newSignal()
Env.RenderStepped = RenderStepped
roblox.implementProperty("RunService", "RenderStepped", function()
	return RenderStepped
end)
roblox.implementMethod("RunService", "IsStudio", function()
	return true
end)

--=== 모듈 나무 ===--
local game = Instance.new("DataModel")
for _, item in serde.decode("json", fs.readFile("tools/sync.json")) do
	local node = game
	for i, name in item.path do
		local child = if i == 1 then game:GetService(name) else node:FindFirstChild(name)
		if not child then
			child = Instance.new(if i == #item.path then item.class elseif i > item.base then (item.chain[i - item.base] or "Folder") else "Folder")
			child.Name = name
			child.Parent = node
		end
		node = child
	end
	node:SetAttribute("LuneFile", item.file)
end
local workspace = game:GetService("Workspace")
local camera = Instance.new("Camera")
camera.ViewportSize = roblox.Vector2.new(1600, 900)
workspace.CurrentCamera = camera

local playerGui = Instance.new("Folder")
playerGui.Name = "PlayerGui"
local player: any = {
	Name = "시험",
	WaitForChild = function()
		return playerGui
	end,
}
Env.PlayerGui = playerGui
-- Players.LocalPlayer 는 룬이 진짜 속성(nil)으로 알고 있어 덮어쓸 수 없다 → 모듈에는 Players 만 바꿔 낀 game 을 준다
local fakeGame = {
	GetService = function(_, name: string): any
		return if name == "Players" then { LocalPlayer = player } else game:GetService(name)
	end,
}

-- 룬에는 Random 이 없다 → 씨앗이 같으면 같은 순서가 나오는 간단한 흉내
local Random = {
	new = function(seed: number?)
		local n = (seed or 1) % 2147483646 + 1
		local rng: any = {}
		function rng:NextNumber(): number
			n = (n * 48271) % 2147483647
			return n / 2147483647
		end
		function rng:NextInteger(a: number, b: number): number
			return a + math.floor(self:NextNumber() * (b - a + 1))
		end
		return rng
	end,
}

-- 화면 크기 값은 룬에 기본값이 없다 → 만들 때 적어 둔다(정확한 배치 계산은 gui_shot.py 가 한다)
local fakeInstance = {
	new = function(class: string): any
		local inst = Instance.new(class)
		if inst:IsA("GuiObject") then
			(inst :: any).AbsoluteSize = roblox.Vector2.new(200, 200)
		end
		return inst
	end,
}

local cache = {}
local function load(target)
	if typeof(target) ~= "Instance" then
		return require(target)
	end
	if cache[target] == nil then
		local env = setmetatable({
			script = target, task = require("@lune/task"), require = load, game = fakeGame, workspace = workspace, Instance = fakeInstance,
			CFrame = roblox.CFrame, Vector3 = roblox.Vector3, Vector2 = roblox.Vector2, Color3 = roblox.Color3, UDim2 = roblox.UDim2, UDim = roblox.UDim,
			Rect = roblox.Rect, Enum = roblox.Enum, NumberSequence = roblox.NumberSequence, NumberSequenceKeypoint = roblox.NumberSequenceKeypoint,
			ColorSequence = roblox.ColorSequence, ColorSequenceKeypoint = roblox.ColorSequenceKeypoint, NumberRange = roblox.NumberRange,
			TweenInfo = { new = function() return {} end },
			Random = Random,
		}, { __index = _G })
		local file = target:GetAttribute("LuneFile")
		cache[target] = luau.load(luau.compile(fs.readFile(file)), { debugName = file, environment = env })()
	end
	return cache[target]
end
Env.Load = load
Env.Shared = game:GetService("ReplicatedStorage").Shared
Env.Server = game:GetService("ServerScriptService").Server
Env.Client = game:GetService("StarterPlayer").StarterPlayerScripts.Client

-- 아직 안 올린 그림은 파일에서(번호 자리에 file: 을 적으면 gui_shot.py 가 읽는다)
local UiSkin = load(Env.Client.UiSkin)
for name in UiSkin.Images do
	local file = "tools/ui/out/" .. (({ Dock = "SignWood", SkillTip = "SignWood", GlossBox = "SignWood", BossTop = "SignWood", WordTip = "SignWood", OrderSign = "SignArrow", BossPage = "SignPage" } :: any)[name] or name) .. ".png"
	if fs.isFile(file) then
		UiSkin.Images[name] = "file:" .. file
	end
end
for _, grade in { "Bronze", "Silver", "Gold", "Platinum" } do
	local file = "tools/card_art/out/CardPaper_" .. grade .. ".png"
	if fs.isFile(file) then
		UiSkin.Images["SkillPaper_" .. grade] = "file:" .. file
	end
end
for dir, put in {
	["tools/card_art/out/art"] = function(name, file)
		UiSkin.SkillArt[name] = file
	end,
	["tools/ui/out/icons"] = function(name, file)
		UiSkin.Images["Icon_" .. name] = file
	end,
} :: { [string]: any } do
	if fs.isDir(dir) then
		for _, name in fs.readDir(dir) do
			if name:match("%.png$") then
				put((name:gsub("%.png$", "")), "file:" .. dir .. "/" .. name)
			end
		end
	end
end

--=== 화면 나무 뜨기 ===--
local KEYS = { "Position", "Size", "AnchorPoint", "Rotation", "ZIndex", "Visible", "BackgroundColor3", "BackgroundTransparency", "Image", "ImageColor3", "ImageTransparency", "GroupColor3", "Text", "TextSize", "TextScaled", "RichText", "TextColor3", "TextTransparency", "TextXAlignment", "TextYAlignment", "TextWrapped", "MaxTextSize", "MinTextSize", "ScaleType", "TileSize", "SliceCenter", "SliceScale", "ImageRectOffset", "ImageRectSize", "Scale", "AspectRatio", "Color", "Thickness", "Transparency", "CornerRadius" }
local function value(v): any
	local kind = typeof(v)
	if kind == "UDim2" then
		return { v.X.Scale, v.X.Offset, v.Y.Scale, v.Y.Offset }
	elseif kind == "UDim" then
		return { v.Scale, v.Offset }
	elseif kind == "Vector2" then
		return { v.X, v.Y }
	elseif kind == "Rect" then
		return { v.Min.X, v.Min.Y, v.Max.X, v.Max.Y }
	elseif kind == "Color3" then
		return { v.R, v.G, v.B }
	elseif kind == "EnumItem" then
		return v.Name
	elseif kind == "number" or kind == "string" or kind == "boolean" then
		return v
	end
	return nil
end
local function dump(node): any
	local out: any = { Class = node.ClassName, Name = node.Name, Kids = {} }
	for _, key in KEYS do
		local ok, v = pcall(function()
			return node[key]
		end)
		if ok and v ~= nil then
			out[key] = value(v)
		end
	end
	for _, child in node:GetChildren() do
		table.insert(out.Kids, dump(child))
	end
	return out
end
function Env.Shot(gui: any, name: string)
	fs.writeFile(string.format("%s/%s.json", OUT, name), serde.encode("json", dump(gui)))
end
-- 지난번에 같은 도구가 만든 장면만 지운다
function Env.Clear(pattern: string)
	for _, name in fs.readDir(OUT) do
		if name:match("^" .. pattern .. "[%w_]+%.json$") or name:match("^" .. pattern .. "[%w_]+%.png$") then
			fs.removeFile(OUT .. "/" .. name)
		end
	end
end

return Env
