--[[
	gui_shot — 스튜디오 없이 카드 전투 아래 판(PartyHud + HandView)을 그려 본다. (2026-12-18)
	엔진(GridBattle)으로 진짜 패를 만들고 PartyHud 를 띄운 뒤, 장면마다 화면 나무를 JSON 으로 떠서 gui_shot.py 가 PNG 로 옮긴다.
	돌리기(프로젝트 루트에서, studio_sync.py 로 sync.json 을 새로 만든 뒤): lune run tools/ui/gui_shot.luau && python tools/ui/gui_shot.py
]]
local fs = require("@lune/fs")
local serde = require("@lune/serde")
local roblox = require("@lune/roblox")
local luau = require("@lune/luau")

local Instance = roblox.Instance
local OUT = "tools/ui/shots" -- 이 도구만 쓰는 폴더(tools/ui/out 은 UI 그림 원본이라 건드리지 않는다)
if not fs.isDir(OUT) then
	fs.writeDir(OUT)
end

local RenderStepped: any = { list = {} }
function RenderStepped:Connect(fn)
	table.insert(self.list, fn)
	return { Disconnect = function() end }
end
roblox.implementProperty("RunService", "RenderStepped", function()
	return RenderStepped
end)
roblox.implementMethod("RunService", "IsStudio", function()
	return true
end)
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

local cache = {}
local function load(target)
	if typeof(target) ~= "Instance" then
		return require(target)
	end
	if cache[target] == nil then
		local env = setmetatable({
			script = target, require = load, game = game, workspace = workspace, Instance = Instance,
			CFrame = roblox.CFrame, Vector3 = roblox.Vector3, Vector2 = roblox.Vector2, Color3 = roblox.Color3, UDim2 = roblox.UDim2, UDim = roblox.UDim,
			Rect = roblox.Rect, Enum = roblox.Enum, NumberSequence = roblox.NumberSequence, NumberSequenceKeypoint = roblox.NumberSequenceKeypoint,
			ColorSequence = roblox.ColorSequence, ColorSequenceKeypoint = roblox.ColorSequenceKeypoint, NumberRange = roblox.NumberRange,
			TweenInfo = { new = function() return {} end },
		}, { __index = _G })
		local file = target:GetAttribute("LuneFile")
		cache[target] = luau.load(luau.compile(fs.readFile(file)), { debugName = file, environment = env })()
	end
	return cache[target]
end

local shared = game:GetService("ReplicatedStorage").Shared
local client = game:GetService("StarterPlayer").StarterPlayerScripts.Client
local GridBattle, PartyHud, UiSkin = load(shared.GridBattle), load(client.PartyHud), load(client.UiSkin)
local Characters = load(shared.CharacterDefinitions)
-- 아직 안 올린 카드 종이·그림은 파일에서(번호 자리에 file: 을 적으면 gui_shot.py 가 읽는다)
for _, grade in { "Bronze", "Silver", "Gold", "Platinum" } do
	local file = "tools/card_art/out/CardPaper_" .. grade .. ".png"
	if fs.isFile(file) then
		UiSkin.Images["SkillPaper_" .. grade] = "file:" .. file
	end
end
if fs.isDir("tools/card_art/out/art") then
	for _, name in fs.readDir("tools/card_art/out/art") do
		UiSkin.SkillArt[(name:gsub("%.png$", ""))] = "file:tools/card_art/out/art/" .. name
	end
end

local KEYS = { "Position", "Size", "AnchorPoint", "Rotation", "ZIndex", "Visible", "BackgroundColor3", "BackgroundTransparency", "Image", "ImageColor3", "ImageTransparency", "Text", "TextSize", "TextColor3", "TextTransparency", "TextXAlignment", "TextYAlignment", "TextWrapped", "ScaleType", "Scale", "Color", "Thickness", "Transparency", "CornerRadius" }
local function value(v): any
	local kind = typeof(v)
	if kind == "UDim2" then
		return { v.X.Scale, v.X.Offset, v.Y.Scale, v.Y.Offset }
	elseif kind == "UDim" then
		return { v.Scale, v.Offset }
	elseif kind == "Vector2" then
		return { v.X, v.Y }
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

local function member(classId, x, y)
	return { ClassId = classId, X = x, Y = y, Cards = {}, Name = Characters.Get(classId).Name, Health = 600, Power = 14, Stamina = 200 }
end
local seed = 12
local function rng()
	seed = (seed * 48271) % 2147483647
	return seed / 2147483647
end
local state = GridBattle.NewParty(1, { member("Berserker", 6, 2), member("Pulsar", 5, 2), member("WallBreaker", 6, 1), member("Puppeteer", 5, 3) }, { Name = "그림", Enemies = { "Slime" }, Cells = { { 1, 2 } }, HealthScale = 40, PowerScale = 0.4 }, { Draw = true })
GridBattle.EnemyPlan(state, rng)

local gui = Instance.new("ScreenGui")
local none = function() end
local played, moved, keptKey = nil, nil, nil
local hud = PartyHud.new(gui, { PlayCard = function(key) played = key end, MoveCard = function(key, to) moved = { key, to } end, KeepCard = function(key) keptKey = key end, Select = none, Choose = none, Homing = none, Begin = none, Hover = none, TipSkill = none, TipEffect = none, HomingPick = none })
hud:SetActive(true)
local frame = 0
local function refresh()
	local snap = GridBattle.Snapshot(state)
	snap.PartyMode, snap.Threats, snap.Preview = true, {}, {}
	hud:Update(snap, { Selected = snap.Party.Members[1].Id, Busy = false, Miss = {}, Effects = {} })
end
local function run(seconds: number)
	for _ = 1, math.max(1, math.floor(seconds * 60 + 0.5)) do
		for _, fn in RenderStepped.list do
			fn(1 / 60)
		end
	end
end
local function shot(name: string)
	frame += 1
	fs.writeFile(string.format("%s/%02d_%s.json", OUT, frame, name), serde.encode("json", dump(gui)))
end
for _, name in fs.readDir(OUT) do
	if name:match("^%d%d_[%w_]+%.json$") or name:match("^%d%d_[%w_]+%.png$") then
		fs.removeFile(OUT .. "/" .. name) -- 지난번 이 도구가 만든 장면만
	end
end

local function handKey(test): number
	for _, card in state.Hand do
		if test(card) then
			return card.Key
		end
	end
	error("맞는 카드가 없음")
end
-- 다 움직인 뒤엔 모든 카드가 제자리에, 사라지는 카드·효과 조각은 남지 않아야 한다
local function settled(where: string)
	run(2)
	local view, count = hud.hand, 0
	for key, face in view.faces do
		count += 1
		assert(face.gui.Visible ~= false and face.fly == nil and math.abs(face.x - face.tx) < 0.5 and math.abs(face.y - face.ty) < 0.5 and math.abs(face.s - face.ts) < 0.02, where .. ": 카드가 제자리에 없음 " .. key)
	end
	local used = 0
	for _, action in state.Actions do
		used += if action.Kind == "Use" then 1 else 0
	end
	assert(count == #state.Hand + used and #view.dying == 0 and #view.fx == 0 and #view.timers == 0, where .. ": 남은 조각")
end
refresh()
run(0.4)
shot("draw")
settled("뽑기")
shot("rest")
-- 누르면 쓰기, 아래 띠를 누르면 킵, 끌어 놓으면 옮기기
do
	local view = hud.hand
	local group = view.groups[2]
	local x = group.X + 10
	view:Press(x, 80)
	view:PointerUp()
	assert(played == group.Faces[1].card.Key, "누름이 쓰기로 안 감")
	run(1.2)
	assert(view.pending == nil, "답이 없으면 도로 내려놓아야 한다")
	view:Press(x, 140)
	view:PointerUp()
	assert(keptKey == group.Faces[1].card.Key, "아래 띠 누름이 킵으로 안 감")
	local key = group.Faces[1].card.Key
	view:Press(x, 80)
	view:Drag(group.X + 32 + view.step, 80) -- 카드 가운데가 마우스를 따른다
	view:PointerUp()
	assert(moved and moved[1] == key and moved[2] == 2, "끌어 놓기가 옮기기로 안 감")
	played = nil
	view:Press(x, 80)
	view:Drag(x, -20)
	view:PointerUp()
	assert(played ~= nil, "칸 쪽으로 끌어 놓으면 쓰기")
	hud.hand:Reset()
	view:_setHover(nil)
	refresh()
	run(2)
end
-- 올리기
local first = hud.hand.groups[2].Faces[2]
hud.hand:_setHover(first)
run(0.4)
shot("hover")
-- 끌기
hud.hand:Press(hud.hand.groups[2].X + 10, 80)
hud.hand:Drag(hud.hand.groups[2].X + 70, 70)
run(0.05)
hud.hand:Drag(hud.hand.groups[2].X + 110, 66)
run(0.1)
shot("drag")
hud.hand.drag = nil
hud.hand:_setHover(nil)
-- 킵 · 쓰기
assert(GridBattle.KeepCard(state, handKey(function(c) return c.Slot ~= nil end)))
refresh()
run(0.12)
shot("keep")
run(0.5)
assert(GridBattle.PlayCard(state, handKey(function(c) return c.Slot ~= nil and not c.Keep and state.Units[c.Unit].ClassId == "Pulsar" end)))
refresh()
run(0.15)
shot("fly")
run(0.17)
shot("land")
run(0.6)
-- 합치기: 옆에 같은 카드를 만들어 둔다
for i, card in state.Hand do
	if state.Units[card.Unit].ClassId == "WallBreaker" and card.Slot then
		card.Slot, card.Grade = if i % 2 == 0 then 1 else 2, "Silver"
	end
end
local wall = {}
for _, card in state.Hand do
	if state.Units[card.Unit].ClassId == "WallBreaker" and card.Slot then
		table.insert(wall, card)
	end
end
wall[1].Slot, wall[2].Slot, wall[3].Slot = 1, 2, 1
refresh()
run(0.5)
assert(GridBattle.MoveCard(state, wall[3].Key, 2))
refresh()
run(0.17)
shot("merge_in")
run(0.14)
shot("merge_burst")
run(0.8)
assert(GridBattle.Reroll(state, "Kind", rng))
refresh()
run(0.17)
shot("reroll_kind")
run(1.2)
assert(GridBattle.Reroll(state, "Grade", rng))
refresh()
run(0.22)
shot("reroll_grade")
settled("리롤")
shot("after")
-- 다음 턴: 킵·특수 카드만 남고 나머지는 더미로, 새 카드가 온다
GridBattle.BeginTurn(state)
while GridBattle.NextActor(state) do
	GridBattle.ResolveUnitSkill(state, GridBattle.NextActor(state), rng)
end
GridBattle.ResolveEnemyPhase(state, rng)
GridBattle.EndTurn(state)
GridBattle.EnemyPlan(state, rng)
refresh()
run(0.2)
shot("next_turn")
settled("다음 턴")
shot("next_rest")
print("장면", frame)
