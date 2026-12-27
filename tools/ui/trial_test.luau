--[[
	trial_test — 트라이얼(TrialUi)의 과제 열다섯을 엔진으로 차례대로 해 보고 화면을 뜬다. (2026-12-27)
	돌리기(studio_sync.py 뒤): lune run tools/ui/trial_test.luau && python tools/ui/gui_shot.py trial_
]]
local task = require("@lune/task")
local Env = require("./gui_env")
local load, shared = Env.Load, Env.Shared
load(shared.AbilityCards).Register()
local GridBattle, BattleGrid = load(shared.GridBattle), load(shared.BattleGrid)
local seed = 5
local function rng(): number
	seed = (seed * 48271) % 2147483647
	return seed / 2147483647
end
local state: any
local function open()
	local members = {}
	for _, m in { { "WallMason", 3, 1 }, { "Pulsar", 2, 2 }, { "Musician", 3, 2 }, { "Quasar", 2, 3 } } do
		table.insert(members, { ClassId = m[1], X = m[2], Y = m[3], Cards = {}, Name = m[1], Health = 60, Power = 14 })
	end
	state = GridBattle.NewParty(1, members, { Name = "트라이얼", Enemies = { "Slime" }, HealthScale = 200, PowerScale = 0.2 }, { Draw = true })
	state.Turn = 2
	GridBattle.EnemyPlan(state, rng)
	GridBattle.PracticeRefill(state, rng, true)
end
open()

local ui: any
local function snap(notice: string?): any
	local s = GridBattle.Snapshot(state)
	s.Trial, s.Notice = true, notice
	return s
end
local refills = 0
ui = load(Env.Client.TrialUi).new({ BattleAction = { FireServer = function(_, request)
	assert(request.Kind == "Trial")
	refills += 1
	GridBattle.PracticeRefill(state, rng, request.Cards)
	ui:Seen(snap())
end } })
Env.Clear("trial_")
ui:Seen(snap())
assert(ui.open and ui.trial)
Env.Shot(ui.Gui, "trial_1")
local board = ui.page:FindFirstChild("TrialBoard")
local bottom = board.Position.Y.Offset + board.Size.Y.Offset
assert(bottom <= 236, "판이 유닛 머리까지 내려옴 " .. bottom)

local function cell(id: string): any
	return BattleGrid.CellOf(state.Grid, id)
end
local function step(id: string)
	for x = 1, 6 do
		for y = 1, 3 do
			local cost = GridBattle.StepReach(state, id)[x .. "," .. y]
			if cost == 1 and not BattleGrid.Occupant(state.Grid, "Ally", x, y) then
				return GridBattle.PlaceUnit(state, id, x, y)
			end
		end
	end
	return false, "갈 칸이 없음"
end
local function push()
	-- 아무 유닛이나 닿는 아군 칸으로, 될 때까지
	for _, unit in GridBattle.Allies(state) do
		for key in GridBattle.StepReach(state, unit.Id) do
			local x, y = tonumber(key:match("^%d+")) :: number, tonumber(key:match("%d+$")) :: number
			local other = BattleGrid.Occupant(state.Grid, "Ally", x, y)
			for _, e in if other then { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } else {} do
				if GridBattle.PlaceUnit(state, unit.Id, x, y, { Who = other, X = x + e[1], Y = y + e[2] }) then
					return true
				end
			end
		end
	end
	return false, "밀 수 없음"
end
local hand = function(i: number): number
	return state.Hand[i].Key
end
local DO: { [string]: () -> (boolean, string?) } = {
	Drag = function() return step("player") end,
	Click = function() return step("ally2") end,
	Key = function() return step("ally3") end,
	Undo = function() return GridBattle.UndoStep(state) end,
	Push = push,
	Play = function() return GridBattle.PlayCard(state, hand(4)) end,
	Return = function() return GridBattle.UndoAction(state) end,
	Merge = function() return GridBattle.MoveCard(state, hand(3), 2) end,
	Keep = function() return GridBattle.KeepCard(state, hand(1)) end,
	Reroll = function() return GridBattle.Reroll(state, "Kind", rng) end,
	Trade = function() return GridBattle.TradeSteps(state) end,
	Homing = function() return GridBattle.SetHoming(state, "player", true, "enemy1") end,
	Guard = function() return GridBattle.UseSkill(state, "player", "Guard") end,
	Dodge = function() return true end,
}
-- 거절된 명령은 끝낸 것이 아니다
ui:Sent("Drag")
ui:Seen(snap("발걸음이 모자랍니다."))
assert(not ui.done.Drag, "거절을 셈")
local steps = load(Env.Client.TrialUi).STEPS
for index, entry in steps do
	assert(ui.at == index, "차례가 어긋남 " .. entry.Id)
	if entry.Id == "Info" then
		ui:Hovered()
	else
		ui:Sent(entry.Id)
		local ok, why = DO[entry.Id]()
		assert(ok, entry.Id .. ": " .. tostring(why))
		ui:Seen(snap())
	end
	assert(ui.done[entry.Id], "안 끝남 " .. entry.Id)
	if index == 8 then
		Env.Shot(ui.Gui, "trial_2")
	end
	task.wait(1.05)
end
assert(refills == #steps - 1 - 2, "다시 채운 횟수 " .. refills)
Env.Shot(ui.Gui, "trial_3")
-- 보통 전투: 접혀 있다가 단추로 편다
ui:Seen(nil)
assert(not ui.toggle.Visible)
local plain = snap()
plain.Trial = nil
ui:Seen(plain)
assert(ui.toggle.Visible and not ui.open)
Env.Fire(ui.toggle, "Activated")
Env.Shot(ui.Gui, "trial_4")

-- 마지막 과제(피하기)는 발걸음 셋으로 되는가: 판 40개를 봇이 풀어 본다
local clear = 0
for _ = 1, 40 do
	open()
	local function hits(): number
		local n = 0
		for _, count in GridBattle.Snapshot(state).Foresee.Hits do
			n += count
		end
		return n
	end
	for _ = 1, 3 do
		local now, best = hits(), nil
		for _, unit in if now > 0 then GridBattle.Allies(state) else {} do
			for key, cost in GridBattle.StepReach(state, unit.Id) do
				local x, y = tonumber(key:match("^%d+")) :: number, tonumber(key:match("%d+$")) :: number
				if cost <= GridBattle.StepsLeft(state) and not BattleGrid.Occupant(state.Grid, "Ally", x, y) and GridBattle.PlaceUnit(state, unit.Id, x, y) then
					if hits() < now then
						now, best = hits(), { unit.Id, x, y }
					end
					GridBattle.UndoStep(state)
				end
			end
		end
		if best then
			GridBattle.PlaceUnit(state, best[1], best[2], best[3])
		end
	end
	clear += if hits() == 0 then 1 else 0
end
print("트라이얼 점검 통과 · 과제", #steps, "피할 수 있는 판", clear, "/ 40")
assert(clear >= 30, "피하기 과제가 너무 자주 막힌다")
