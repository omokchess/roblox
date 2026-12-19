--[[
	tower_shot — 탑 화면(TowerUi·GearUi)을 스튜디오 없이 끝까지 눌러 보고 장면을 뜬다. (2026-12-19)
	서버 몫은 진짜 규칙(TowerRun·Gear)이 하고 싸움만 이긴 것으로 친다. 50층까지 화면 단추만 눌러 오른 뒤 전리품을 끼운다.
	돌리기(프로젝트 루트에서, studio_sync.py 뒤): lune run tools/ui/tower_shot.luau && python tools/ui/gui_shot.py tower_
]]
local Env = require("./gui_env")
local load, shared = Env.Load, Env.Shared
load(shared.AbilityCards).Register()
local Gear, PlayerProfile, TowerRun = load(shared.Gear), load(shared.PlayerProfile), load(shared.TowerRun)
local Characters = load(shared.CharacterDefinitions)

local profile = PlayerProfile.New()
local items = PlayerProfile.ActiveSlot(profile).Items
local state = Env.Signal()
local last: any = nil -- 마지막으로 보낸 요청
local function publish(message, ended)
	local classes = {}
	for _, class in Characters.All() do
		table.insert(classes, class.Id)
	end
	table.remove(classes) -- 하나는 못 얻은 직업으로
	state:Fire({ Run = profile.TowerRun, Items = items, Highest = profile.Account.HighestFloor, Classes = classes, Message = message, Ended = ended })
end
local remotes = {
	TowerState = { OnClientEvent = state },
	TowerAction = {
		FireServer = function(_, request)
			last = request
			local before, ok, why = profile.TowerRun, true, nil
			if request.Op == "Start" then
				ok, why = TowerRun.Start(profile, request.Units, 77, true)
			elseif request.Op == "Equip" then
				ok, why = Gear.Equip(items, request.Uid, request.ClassId)
			elseif request.Op ~= "Hello" and request.Op ~= "Fight" then
				ok, why = TowerRun.Handle(profile, request)
			end
			publish(if ok then nil else why, if before and not profile.TowerRun then { Cleared = request.Op ~= "GiveUp", Floor = before.Floor } else nil)
		end,
	},
	BattleState = { OnClientEvent = Env.Signal() },
	BattleAction = { FireServer = function() end },
}
local ui = load(Env.Client.TowerUi).new(remotes)
Env.Clear("tower_")
-- 한 장짜리 아이콘 그림의 자리가 코드와 같은가
local cells = 0
for name, index in require("@lune/serde").decode("json", require("@lune/fs").readFile("tools/ui/out/TowerIcons.json")) do
	cells += 1
	assert(load(Env.Client.UiSkin).TowerIcon[name] == index, "아이콘 자리가 다름 " .. name)
end
assert(cells == 39, "아이콘 수 " .. cells)
assert(load(Env.Client.PartyHud).Readable("[Relic_ColdIron] 카드:Relic_BackWind") == "[식은 쇳조각] 등 뒤의 바람", "전투 기록에 유물 Id 가 그대로 보임")

local frame = 0
local function shot(name: string)
	frame += 1
	Env.Shot(ui.Gui, string.format("tower_%02d_%s", frame, name))
end
local function find(name: string): any
	for _, d in ui.Gui:GetDescendants() do
		if d.Name == name then
			return d
		end
	end
	return nil
end
local function press(name: string)
	local button = find(name)
	assert(button, "단추가 없음: " .. name)
	last = nil
	ui.takenAt = nil
	Env.Fire(button, "Activated")
end

--=== 파티 짜기 ===--
ui:SetOpen(true)
shot("start")
press("Class_Musician")
assert(#ui.units == 4, "네 명이면 더 들어가지 않아야 한다")
press("Class_Alchemist")
assert(#ui.units == 3 and not find("Start").Active, "셋이면 오를 수 없어야 한다")
shot("short_party")
press("Class_Protagonist")
assert(#ui.units == 2 and not find("Start").Active, "둘이면 오를 수 없어야 한다")
press("Class_Alchemist")
assert(#ui.units == 3 and find("Start").Active, "주인공 없이 셋이면 오를 수 있어야 한다")
shot("no_hero")
press("Class_Alchemist")
press("Class_Protagonist")
press("Class_Musician")
press("Cell1_2")
press("Cell2_2")
press("Start")
local run = profile.TowerRun
assert(run and run.Phase == "Map", "등반이 시작되지 않음")
shot("gate")

--=== 50층까지: 방마다 단추를 눌러 간다 ===--
local shown: { [string]: boolean } = {}
local function once(name: string)
	if not shown[name] then
		shown[name] = true
		shot(name)
	end
end
local steps, pick = 0, 0
while profile.TowerRun do
	steps += 1
	assert(steps < 900, "끝나지 않음: " .. run.Phase .. " " .. run.Floor)
	run = profile.TowerRun
	if run.Phase == "Map" then
		if run.Floor == 10 or run.Floor == 41 then
			once("map" .. run.Floor)
			press("Unit_" .. run.Units[2].ClassId)
			once("deck" .. run.Floor)
			press("DeckBack")
		end
		local rooms = TowerRun.NextRooms(run)
		-- 안 가 본 방부터 들러 모든 화면을 본다
		local go = rooms[1]
		for _, room in rooms do
			if not shown[room.Kind] then
				go = room
			end
		end
		press("Go" .. go.Lane)
		assert(last.Op == "Enter", "들어가기를 보내지 않음")
	elseif run.Phase == "Battle" then
		ui.toggle.Visible = true
		ui:SetOpen(true)
		once("battle")
		local health = {}
		for index, unit in run.Units do
			health[unit.ClassId] = if index == 3 then 0.2 else math.max(0.3, unit.Hp - 0.1)
		end
		assert(TowerRun.Won(profile, health))
		publish()
		assert(ui.open, "싸움이 끝나면 다시 열려야 한다")
	elseif run.Phase == "Reward" then
		local offer = run.Offers[1]
		once("reward_" .. offer.Kind .. tostring(offer.Grade or offer.Tier or ""))
		if #offer.Picks == 4 then
			once("reward_four")
		end
		pick += 1
		if offer.Kind == "Card" then
			if find("Reroll").Active and pick % 5 == 0 then
				press("Reroll")
				assert(last.Op == "Reroll")
			end
			press("Card_" .. run.Offers[1].Picks[pick % #run.Offers[1].Picks + 1].CardId)
		else
			press("Pick" .. (pick % #offer.Picks + 1))
		end
		assert(last.Op == "Pick", "고르기를 보내지 않음")
	elseif run.EventId then
		once("Event")
		for index = 3, 1, -1 do
			local option = find("Option" .. index)
			if option and option.Active then
				press("Option" .. index)
				break
			end
		end
	elseif run.Stock then
		once("Shop")
		for index = 4, 5 do
			local buy = find("Buy" .. index)
			if buy and buy.Active then
				press("Buy" .. index)
				once("shop_bought")
			end
		end
		press("Leave")
	else
		once("Rest")
		press("Heal")
	end
end
assert(#items == 3, "전리품 셋을 얻어야 한다")
shot("cleared")
ui.tab = "Gear"
ui.ended = nil
for _, owned in items do
	ui.gear.Class = "Duelist"
	ui:_render()
	press("Item" .. owned.Uid)
	assert(owned.Holder == "Duelist" or items[1].Holder == nil or owned.Holder == nil, "끼기")
end
shot("gear")
press("Top_탑")
shot("start_after")
press("Start")
press("Top_포기")
assert(profile.TowerRun, "한 번에 포기되면 안 된다")
press("Top_정말 포기")
assert(not profile.TowerRun, "포기")
shot("gave_up")
print("장면", frame, "눌러서 오른 걸음", steps)
