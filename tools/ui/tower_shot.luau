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
local BattleSkills, Relics = load(shared.BattleSkills), load(shared.RelicDefinitions)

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
				ok, why = TowerRun.Start(profile, request.Units, 77, true, request.Odds)
			elseif request.Op == "Equip" then
				ok, why = Gear.Equip(items, request.Uid, request.ClassId)
			elseif request.Op ~= "Hello" and request.Op ~= "Fight" then
				ok, why = TowerRun.Handle(profile, request)
			end
			publish(if ok then nil else why, if before and not profile.TowerRun then { Cleared = request.Op ~= "GiveUp", Floor = before.Floor, Loot = before.Loot } else nil)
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

-- 글이 제 칸을 넘치는 곳(잘리거나 옆 글을 덮는다). 크기를 픽셀로 적은 글만 잰다
local spilled: { [string]: boolean } = {}
local function spill(root: any)
	for _, d in root:GetDescendants() do
		if (d.ClassName == "TextLabel" or d.ClassName == "TextButton") and d.Text ~= "" and d.Size.X.Scale == 0 and not d.TextScaled then
			local lines = d.Text:gsub("<[^>]+>", ""):split("\n")
			for _, line in lines do
				if Env.TextWidth(line, d.TextSize) > d.Size.X.Offset + 1 then
					spilled["옆으로: " .. line] = true
				end
			end
			if #lines > 1 and #lines * d.TextSize > d.Size.Y.Offset + 2 then
				spilled["아래로: " .. d.Text] = true
			end
		end
	end
end

local frame = 0
local function shot(name: string)
	frame += 1
	spill(ui.Gui)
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
local function has(classId: string): any
	for _, unit in ui.units do
		if unit.ClassId == classId then
			return unit
		end
	end
	return nil
end
local function choose(classId: string, what: string)
	press("Class_" .. classId)
	press("Menu_" .. what)
end
press("Odds")
press("Up1") press("Sure1") press("Sure2") press("Ban9")
assert(ui.odds["공격"] == "Sure" and ui.odds["대가"] == "Ban" and Relics.OddsCost(ui.odds) == 5, "유물 확률 고르기")
assert(not find("Sure3").Active and find("Up3").Active, "포인트가 모자라면 못 누름")
shot("odds")
press("Sure2") press("Sure2") press("OddsBack")
press("Class_Musician")
assert(find("Menu_배치") and find("Menu_정보 보기") and find("Menu_닫기") and not find("Menu_빼기"), "안 넣은 유닛의 할 일")
shot("menu")
press("Menu_닫기")
assert(not find("Menu") and not has("Musician"), "닫기")
for _, class in Characters.All() do
	press("Class_" .. class.Id)
	press("Menu_정보 보기")
	assert(find("InfoList"), "정보 화면")
	spill(ui.Gui)
	if class.Id == "Duelist" then
		shot("info_" .. class.Id)
	end
	-- 탭을 다 눌러 본다. 강화·특수 스킬은 하나도 빠짐없이 나와야 한다
	local extra = {}
	for _, skills in { BattleSkills.Upgrades(), BattleSkills.Focus(), BattleSkills.DuelistDefense() } do
		for _, skill in skills do
			if skill.ClassId == class.Id then
				table.insert(extra, skill.Id)
			end
		end
	end
	assert(find("InfoTab2").Active == (#extra > 0), "특수·강화 탭 " .. class.Id)
	for _, tab in { "InfoTab4", "InfoTab3", "InfoTab2" } do
		if find(tab).Active then
			press(tab)
			spill(ui.Gui)
		end
	end
	for _, id in extra do
		assert(find("Skill_" .. id), "정보 화면에 없는 스킬 " .. id)
	end
	if class.Id == "Duelist" or class.Id == "AzureBlade" or class.Id == "Puppeteer" then
		shot("special_" .. class.Id)
	end
	press("Info_돌아가기")
end
choose("Alchemist", "빼기")
assert(#ui.units == 3 and not find("Start").Active, "주인공 말고 둘이면 오를 수 없어야 한다")
shot("short_party")
choose("Protagonist", "빼기")
choose("Alchemist", "배치")
shot("placing")
press("Cell3_1")
assert(#ui.units == 3 and has("Alchemist").X == 3 and find("Start").Active, "주인공 없이 셋이면 오를 수 있어야 한다")
shot("no_hero")
choose("Protagonist", "배치")
press("Cell1_2")
-- 꽉 찬 파티: 빈칸에는 못 놓고 있는 유닛과 바꾼다
choose("Musician", "배치")
assert(not find("Cell6_3").Active, "꽉 찼으면 빈칸은 못 누른다")
press("Cell3_1")
assert(#ui.units == 4 and has("Musician").X == 3 and not has("Alchemist"), "있던 유닛과 바꾸기")
-- 칸을 눌러 옮기기
press("Cell3_1")
press("Menu_옮기기")
press("Cell1_2")
assert(has("Musician").X == 1 and has("Protagonist").X == 3, "자리 바꾸기")
press("Cell1_2")
press("Menu_장비")
assert(ui.tab == "Gear" and ui.gear.Class == "Musician", "장비로 가기")
press("Top_탑")
shot("party")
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
		if run.Floor == 10 or run.Floor == 41 or run.Floor == 49 then
			-- 유물 줄은 끝까지 채우고 못 들어간 것만 +n. 단추나 +n 을 누르면 전부
			local more, count = find("MoreRelics"), #run.Relics
			assert((more ~= nil) == (count > 17), "+n 칸 " .. count)
			if more then
				assert(more.Text == "+" .. count - 16, "+n 의 수")
				Env.Fire(more, "MouseEnter")
				assert(find("Tip"), "남은 유물 판")
				once("more" .. run.Floor)
				Env.Fire(more, "MouseLeave")
				assert(not find("Tip"), "판 지우기")
			end
			press(if more then "MoreRelics" else "AllRelics")
			for _, id in run.Relics do
				assert(find("Relic_" .. id), "목록에 없는 유물 " .. id)
			end
			once("relics" .. run.Floor)
			press("RelicsBack")
			assert(not find("RelicsBack"), "목록 닫기")
			press("AllRelics")
			press("Unit_" .. run.Units[2].ClassId)
			assert(not find("RelicsBack") and find("DeckBack"), "목록에서 카드로")
			press("DeckBack")
		end
		if run.Floor == 10 or run.Floor == 41 then
			once("map" .. run.Floor)
			press("Unit_" .. run.Units[2].ClassId)
			once("deck" .. run.Floor)
			press("DeckInfo")
			assert(find("InfoList"), "등반 중 유닛 정보")
			press("Info_돌아가기")
			press("DeckBack")
		end
		-- 체력은 "남은 / 최대", 전투에 들어갈 값과 같다
		for index, member in TowerRun.Members(run) do
			local want, seen = string.format("체력 %d / %d", member.StartHealth, member.Health), false
			for _, d in find("Unit_" .. run.Units[index].ClassId):GetDescendants() do
				seen = seen or d.ClassName == "TextLabel" and d.Text == want
			end
			assert(seen, want .. " 이 안 보임")
		end
		local rooms = TowerRun.NextRooms(run)
		-- 안 가 본 방부터 들러 모든 화면을 본다
		local go = rooms[1]
		for _, room in rooms do
			if not shown[room.Kind] then
				go = room
			end
		end
		if run.Floor == 10 then
			-- 목록을 연 채 지도에서 들어가도 새 방이 보인다
			press("AllRelics")
			press(string.format("Room%d_%d", run.Floor + 1, go.Lane))
			assert(not ui.relics, "목록이 새 방을 가림")
		else
			press("Go" .. go.Lane)
		end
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
		if offer.Kind == "Swap" then
			-- 첫 교대는 주인공을 내보낸다(네 명 모두 카드를 쓰게). 두 번째는 카드를 든 유닛을 내보내 카드 고르기를 본다. 그다음부터는 그대로 간다
			local leaving, coming = "Protagonist", offer.Picks[6].ClassId
			if shown.swapped == 1 then
				leaving, coming = run.Units[1].ClassId, offer.Picks[1].ClassId
			end
			if shown.swapped == 2 then
				press("Skip")
				assert(last.Op == "Skip", "그대로 간다")
			else
				assert(not find("Swap_" .. coming).Active, "나갈 유닛부터 골라야 한다")
				press("Swap_" .. leaving)
				once("swap_pick")
				press("Swap_" .. coming)
				assert(last.Op == "Pick" and last.Out == leaving and (shown.swapped == 1 or run.Units[4].ClassId == coming), "교대")
				shown.swapped = (shown.swapped or 0) + 1
			end
			continue
		end
		if #offer.Picks >= 4 then
			once("reward_" .. #offer.Picks)
		end
		pick += 1
		if offer.Kind == "Trade" then
			once("trade")
			press("Card_" .. offer.Picks[#offer.Picks].CardId)
			assert(last.Op == "Pick", "카드 고르기")
			continue
		end
		if offer.Kind == "Card" then
			if find("Reroll").Active and pick % 5 == 0 then
				press("Reroll")
				assert(last.Op == "Reroll")
			end
			press("Card_" .. run.Offers[1].Picks[pick % #run.Offers[1].Picks + 1].CardId)
		else
			press("Pick" .. (pick % #offer.Picks + 1))
			if offer.Kind == "Trial" then
				once("trial_map")
			end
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
		if run.Floor > 10 then
			once("Rest_many")
		end
		-- 검은 숯을 들면 못 쉰다 → 카드를 올린다
		if find("Heal").Active then
			press("Heal")
		else
			local card = find("InfoList") or ui.page:FindFirstChildWhichIsA("ScrollingFrame")
			for _, d in card:GetDescendants() do
				if d.Name:match("^Card_") then
					Env.Fire(d, "Activated")
					break
				end
			end
			assert(last.Choice.Kind == "Train", "카드 올리기")
		end
	end
end
assert(#items > 3 and find("Loot" .. #items), "시련을 골랐으니 상자가 셋보다 많고, 클리어 화면에 다 보여야 한다")
assert(find("Loot1") and find("Loot2") and find("Loot3"), "클리어 화면에 전리품 셋")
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
press("Top_포기하기")
assert(profile.TowerRun, "한 번에 포기되면 안 된다")
press("Top_정말 포기하겠습니까?")
assert(not profile.TowerRun, "포기")
shot("gave_up")
local list = {}
for what in spilled do
	table.insert(list, what)
end
table.sort(list)
for _, what in list do
	print("글 넘침", (what:gsub("\n", " / ")))
end
assert(#list == 0, "글 넘침 " .. #list)
print("장면", frame, "눌러서 오른 걸음", steps)
