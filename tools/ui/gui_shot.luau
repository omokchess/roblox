--[[
	gui_shot — 스튜디오 없이 카드 전투 아래 판(PartyHud + HandView)을 그려 본다. (2026-12-18)
	엔진(GridBattle)으로 진짜 패를 만들고 PartyHud 를 띄운 뒤, 장면마다 화면 나무를 JSON 으로 떠서 gui_shot.py 가 PNG 로 옮긴다.
	돌리기(프로젝트 루트에서, studio_sync.py 로 sync.json 을 새로 만든 뒤): lune run tools/ui/gui_shot.luau && python tools/ui/gui_shot.py
]]
local roblox = require("@lune/roblox")
local Env = require("./gui_env")
local Instance = roblox.Instance
local load, shared, client = Env.Load, Env.Shared, Env.Client
local RenderStepped = Env.RenderStepped
local GridBattle, PartyHud = load(shared.GridBattle), load(client.PartyHud)
local Characters = load(shared.CharacterDefinitions)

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
	hud:Update(snap, { Selected = snap.Party.Members[1].Id, Busy = false, Miss = {} })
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
	Env.Shot(gui, string.format("%02d_%s", frame, name))
end
Env.Clear("%d%d_")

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
	view:Press(x, 120)
	view:PointerUp()
	assert(played == group.Faces[1].card.Key, "누름이 쓰기로 안 감")
	run(1.2)
	assert(view.pending == nil, "답이 없으면 도로 내려놓아야 한다")
	view:Press(x, 172)
	view:PointerUp()
	assert(keptKey == group.Faces[1].card.Key, "아래 띠 누름이 킵으로 안 감")
	local key = group.Faces[1].card.Key
	view:Press(x, 120)
	view:Drag(group.X + 32 + view.step, 120) -- 카드 가운데가 마우스를 따른다
	view:PointerUp()
	assert(moved and moved[1] == key and moved[2] == 2, "끌어 놓기가 옮기기로 안 감")
	played = nil
	view:Press(x, 120)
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
-- 올린 카드의 주인이 유닛 정보 칸에 뜨고, 다시 그려도 그대로, 떼면 고른 유닛으로
do
	local function infoName()
		local names = {}
		for _, item in hud.infoShown do
			if item:IsA("TextLabel") then
				table.insert(names, item.Text)
			end
		end
		return table.concat(names, "/")
	end
	local units = GridBattle.Snapshot(state).Units
	local owner, chosen = first.card.Unit, hud.info.Ui.Selected
	assert(owner ~= chosen and infoName() == units[owner].Name, "올린 카드의 유닛이 안 뜸: " .. infoName())
	refresh()
	assert(infoName() == units[owner].Name, "다시 그리니 풀림: " .. infoName())
	hud.hand:_setHover(nil)
	require("@lune/task").wait(0.2)
	assert(infoName() == units[chosen].Name, "떼도 고른 유닛으로 안 돌아옴: " .. infoName())
	hud.hand:_setHover(first)
end
-- 끌기
hud.hand:Press(hud.hand.groups[2].X + 10, 120)
hud.hand:Drag(hud.hand.groups[2].X + 70, 110)
run(0.05)
hud.hand:Drag(hud.hand.groups[2].X + 110, 106)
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
-- 발걸음을 하나 쓴 뒤 · 겹친 자리에서 비켜설 유닛 고르기
do
	local id, other = "ally2", "ally3"
	for x = 1, 6 do
		for y = 1, 3 do
			if GridBattle.StepsLeft(state) == 3 and GridBattle.StepReach(state, id)[x .. "," .. y] == 1 then
				GridBattle.PlaceUnit(state, id, x, y)
			end
		end
	end
	refresh()
	run(1)
	shot("steps")
	local snap = GridBattle.Snapshot(state)
	snap.PartyMode, snap.Threats, snap.Preview = true, {}, {}
	hud:Update(snap, { Selected = id, Busy = false, Miss = {}, Push = { Id = id, Other = other, Who = other } })
	run(0.5)
	shot("push")
end
print("장면", frame)
