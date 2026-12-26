--[[
	tower_test.luau — 탑 로그라이크 규칙 시험(싸움은 이긴 것으로 치고 등반만). 2026-12-18.
	  lune run tools/tower_test.luau
	지도(막힌 길·정해진 방·되풀이) · 자료(적·유물·사건·물건) · 무작위 등반 300번 · 장비 · 저장본 정리. 실패하면 오류로 끝난다.
]]
local loadShared = require("./lune_env")

local AbilityCardDefinitions = loadShared("AbilityCardDefinitions")
local BattleSkills = loadShared("BattleSkills")
local CardEffects = loadShared("CardEffects/init")
local EnemyDefinitions = loadShared("EnemyDefinitions")
local Gear = loadShared("Gear")
local GridBattle = loadShared("GridBattle")
local ItemCatalog = loadShared("ItemCatalog")
local ItemDefinitions = loadShared("ItemDefinitions")
local PartyBalance = loadShared("PartyBalance")
local PlayerProfile = loadShared("PlayerProfile")
local RelicDefinitions = loadShared("RelicDefinitions")
local StatDefinitions = loadShared("StatDefinitions")
local TowerDefinitions = loadShared("TowerDefinitions")
local TowerEvents = loadShared("TowerEvents")
local TowerMap = loadShared("TowerMap")
local TowerRewardDefinitions = loadShared("TowerRewardDefinitions")
local TowerRun = loadShared("TowerRun")
local TrialDefinitions = loadShared("TrialDefinitions")
loadShared("AbilityCards/init").Register()

local function check(ok: any, msg: string)
	if not ok then
		error("실패: " .. msg, 2)
	end
end

local function unlocked(): any
	local profile = PlayerProfile.New()
	for classId in PartyBalance.STATS do
		profile.Account.UnlockedClasses[classId] = true
	end
	return profile
end

--=== 지도 ===--
for seed = 1, 400 do
	local map = TowerMap.Generate(seed)
	check(#map == 50, "50층")
	for floor, rooms in map do
		local step = if floor == 50 then 7 else (floor - 1) % 7 + 1
		check(#rooms >= 1 and #rooms <= 3, "층마다 방 1~3")
		for _, room in rooms do
			local want = ({ [1] = "Battle", [4] = "Treasure", [6] = "Rest", [7] = "Boss" } :: any)[step]
			check(not want or room.Kind == want, "정해진 방")
			check(room.Kind ~= "Boss" or step == 7, "보스는 테마 끝에만")
			local nexts = TowerMap.Next(map, floor, room.Lane)
			check(floor == 50 or #nexts > 0, string.format("막다른 방 (씨앗 %d, %d층 %d줄)", seed, floor, room.Lane))
			for _, after in nexts do
				check(after.Kind ~= room.Kind or not table.find({ "Elite", "Shop", "Rest" }, room.Kind), "정예·상점·쉼터는 잇달아 안 나온다")
			end
			-- 길이 엇갈리지 않는다: 왼쪽 방이 오른쪽 방보다 더 오른쪽으로 갈 수 없다
			for _, other in rooms do
				if floor < 50 and other.Lane > room.Lane then
					for _, a in nexts do
						for _, b in TowerMap.Next(map, floor, other.Lane) do
							check(a.Lane <= b.Lane, string.format("길이 엇갈림 (씨앗 %d, %d층)", seed, floor))
						end
					end
				end
			end
			if floor > 1 then
				local reached = false
				for _, before in map[floor - 1] do
					reached = reached or table.find(TowerMap.Next(map, floor - 1, before.Lane), room) ~= nil
				end
				check(reached, "닿을 수 없는 방")
			end
		end
	end
end

--=== 테마 ===--
for floor, want in { [1] = "Plains", [7] = "Plains", [8] = "Forest", [21] = "Desert", [22] = "Swamp", [35] = "Mine", [36] = "Snow", [49] = "Volcano", [50] = "Sanctuary" } do
	check(TowerDefinitions.Theme(floor).Id == want, floor .. "층 테마")
end

--=== 자료 ===--
for _, id in TowerDefinitions.AllEnemies() do
	check(EnemyDefinitions.IsValid(id), "없는 적: " .. id)
end
for _, enemy in EnemyDefinitions.All() do
	check(not (enemy.Traits and enemy.Traits.Split) or EnemyDefinitions.IsValid(enemy.Traits.Split), "없는 작은 적")
end
for _, relic in RelicDefinitions.All() do
	check(not string.find(RelicDefinitions.Describe(relic), "[{}]"), "유물 글에 빈 수: " .. relic.Id)
	check(CardEffects.IsWired("Relic_" .. relic.Id) == (relic.Battle == true), "유물 전투 효과와 표가 어긋남: " .. relic.Id)
end
for _, event in TowerEvents.All() do
	local free = false
	for _, option in event.Options do
		check(#TowerEvents.Describe(option) > 0, "사건 결과 글")
		free = free or option.Need == nil
	end
	check(free, "빈손으로 고를 것이 없는 사건: " .. event.Id)
end
for _, tier in ItemDefinitions.AllRarities() do
	local rarity = tier.Id
	for _, item in ItemCatalog.OfRarity(rarity) do
		check(item.StatRequirement <= tier.MaxStatRequirement, "물건 제한: " .. item.Id)
		local sum = 0
		for _, points in item.StatBonus do
			sum += points
		end
		check(sum == ItemCatalog.BUDGET[rarity], "물건 예산: " .. item.Id)
	end
end
for classId, stats in PartyBalance.STATS do
	local sum, most = 0, 0
	for _, id in StatDefinitions.Order do
		check((stats[id] or 0) >= 1, "여섯 스탯 모두 1 이상: " .. classId)
		sum += stats[id]
		most = math.max(most, stats[id])
	end
	check(sum == 30, "고정 스탯 합 30: " .. classId)
	check(most >= (ItemDefinitions.GetRarity("Legendary") :: any).MaxStatRequirement, "주력 스탯이 전설 무기 제한 이상: " .. classId)
end

--=== 전리품 ===--
local tally: { [string]: number } = {}
for i = 0, 9999 do
	local rarity = TowerRewardDefinitions.LootRarity((i + 0.5) / 10000, 4)
	tally[rarity] = (tally[rarity] or 0) + 1
end
check(not tally.Abyss and not tally.Common and (tally.Legendary or 0) > 0, "전리품 등급 범위")

--=== 무작위 등반 ===--
local seed = 11
local function roll(n: number): number
	seed = (seed * 48271) % 2147483647
	return seed % n + 1
end
local order = {}
for classId in PartyBalance.STATS do
	table.insert(order, classId)
end
table.sort(order)

local cleared, coinSum, relicSum, cardSum, levelSum, swaps = 0, 0, 0, 0, 0, 0
local rarity: { [string]: number } = {}
for climb = 1, 300 do
	local profile = unlocked()
	-- 주인공 + 겹치지 않는 아무 셋
	local units
	repeat
		units = { { ClassId = "Protagonist", X = 1, Y = 2 } }
		for index = 1, 3 do
			table.insert(units, { ClassId = order[roll(#order)], X = index + 1, Y = index })
		end
	until (TowerRun.Start(profile, units, climb * 77))
	check(not TowerRun.Start(profile, units, 1), "두 번 시작")
	local steps, coin, relics, chests = 0, 0, 0, 0
	local function classIds(picks: { any }): { string }
		local out = {}
		for _, pick in picks do
			table.insert(out, pick.ClassId)
		end
		return out
	end
	while profile.TowerRun do
		local run = profile.TowerRun
		steps += 1
		check(steps < 600, "끝나지 않는 등반")
		check(run.Coin >= 0, "프론이 음수")
		coin, relics = run.Coin, #run.Relics
		if run.Phase == "Map" then
			local nexts = TowerRun.NextRooms(run)
			check(not TowerRun.Handle(profile, { Op = "Enter", Index = 9 }), "없는 줄로 들어감")
			check(TowerRun.Handle(profile, { Op = "Enter", Index = nexts[roll(#nexts)].Lane }), "방에 들어가기")
		elseif run.Phase == "Battle" then
			local encounter = TowerRun.Encounter(run)
			local again = TowerRun.Encounter(run)
			check(table.concat(encounter.Enemies, ",") == table.concat(again.Enemies, ","), "같은 방은 같은 편성")
			check(not TowerRun.Handle(profile, { Op = "Pick", Index = 1 }), "싸움 중에 보상")
			if climb <= 40 then
				-- 실제로 전투가 열리는지(카드·유물·시작 체력)
				local state = GridBattle.NewParty(run.Floor, TowerRun.Members(run), encounter)
				check(state.Outcome == "Ongoing" and #GridBattle.AliveEnemies(state) >= 1, "전투가 열림")
			end
			local health = {}
			for _, unit in run.Units do
				health[unit.ClassId] = math.max(0, unit.Hp - roll(40) / 100)
			end
			check(TowerRun.Won(profile, health), "이김")
		elseif run.Phase == "Reward" then
			local now = run.Offers[1]
			check(#now.Picks > 0 and (#now.Picks <= 5 or now.Kind == "Swap"), "고를 거리 수")
			if now.Kind == "Swap" then
				check(run.Floor % 7 == 0 and run.Floor < 50, "교대는 테마 보스 다음")
				check(not TowerRun.Handle(profile, { Op = "Reroll" }) and not TowerRun.Handle(profile, { Op = "Pick", Index = 1 }), "나갈 유닛을 골라야 한다")
				if roll(2) == 1 then
					check(TowerRun.Handle(profile, { Op = "Skip" }), "그대로 가기")
				else
					local leaving, coming = run.Units[roll(#run.Units)], now.Picks[roll(#now.Picks)].ClassId
					local out, cards, x, y, old = leaving.ClassId, #leaving.Cards, leaving.X, leaving.Y, table.clone(leaving.Cards)
					local ok = TowerRun.Handle(profile, { Op = "Pick", Index = table.find(classIds(now.Picks), coming), Out = out })
					if ok then
						swaps += 1
						check(leaving.ClassId == coming and leaving.Hp == 1 and leaving.X == x and leaving.Y == y, "그 자리에 성한 몸으로")
						-- 나간 유닛의 카드 몫(등급·레벨)만큼 새 카드를 하나씩 고른다
						local levels = 0
						for _, card in old do
							levels += card.Level
						end
						local trade = run.Offers[1]
						check(#leaving.Cards == 0 and (trade.Kind == "Trade") == (cards > 0 and coming ~= "Protagonist"), "카드 고르기가 교대 바로 뒤에")
						if trade.Kind == "Trade" then
							check(not TowerRun.Handle(profile, { Op = "Skip" }) and not TowerRun.Handle(profile, { Op = "Reroll" }), "카드 고르기는 건너뛰지 못함")
							while run.Offers[1] == trade do
								local before = #trade.Slots
								check(#trade.Picks > 0 and TowerRun.Handle(profile, { Op = "Pick", Index = roll(#trade.Picks) }), "카드 고르기")
								check(run.Offers[1] ~= trade or #trade.Slots == before - 1, "몫이 한 장씩 준다")
							end
							local got = 0
							for _, card in leaving.Cards do
								got += card.Level
							end
							check(#leaving.Cards == cards and got <= levels and got >= cards, "카드 장수는 그대로, 레벨은 새 카드 최대 레벨까지")
						end
						for _, made in run.Offers do
							for _, pick in made.Picks do
								check(pick.ClassId ~= out, "나간 유닛의 카드는 보상에 안 남는다")
							end
						end
					else
						check(leaving.ClassId == out and #leaving.Cards == cards, "못 바꾸면 그대로")
					end
				end
			elseif now.Kind == "Trial" then
				check(run.Floor % 7 == 0 and run.Floor < 50 and #run.Offers == 1 and (#now.Picks == 3 or run.Floor == 49), "시련은 테마 보스 보상의 맨 끝에 셋")
				check(not TowerRun.Handle(profile, { Op = "Reroll" }), "시련은 다시 못 뽑음")
				local had, luck = #(run.Trials or {}), TowerRun.LootLuck(run)
				for _, pick in now.Picks do
					check(not table.find(run.Trials or {}, pick.Id), "이미 든 시련은 안 나온다")
					check(run.Floor < 49 or TrialDefinitions.Get(pick.Id).Final, "49층은 마지막 싸움에 듣는 것만")
				end
				if climb % 3 == 0 then
					check(TowerRun.Handle(profile, { Op = "Skip" }) and #(run.Trials or {}) == had and run.Phase == "Map", "시련 없이 가기")
				else
					check(TowerRun.Handle(profile, { Op = "Pick", Index = roll(#now.Picks) }) and #run.Trials == had + 1 and TowerRun.LootLuck(run) > luck, "시련을 고르면 운이 는다")
				end
			elseif now.Kind ~= "Loot" and roll(4) == 1 and TrialDefinitions.Sum(run.Trials, "NoReroll") == 0 and run.Coin >= TowerRun.RerollPrice(run) then
				local before, price = run.Coin, TowerRun.RerollPrice(run)
				check(TowerRun.Handle(profile, { Op = "Reroll" }) and run.Coin == before - price, "리롤 값")
			elseif now.Kind ~= "Loot" and roll(12) == 1 then
				check(TowerRun.Handle(profile, { Op = "Skip" }), "건너뛰기")
			else
				check(now.Kind ~= "Loot" or not TowerRun.Handle(profile, { Op = "Skip" }), "전리품은 못 건너뜀")
				if now.Kind == "Loot" and not run.Loot then
					local _, count = TowerRun.LootLuck(run)
					chests = count
					check(#run.Offers == count and count == 3 + TrialDefinitions.Stars(run.Trials) // 3, "별 셋마다 상자 하나 더")
					for _, unit in run.Units do
						cardSum += #unit.Cards
						for _, card in unit.Cards do
							levelSum += card.Level
						end
					end
				end
				check(TowerRun.Handle(profile, { Op = "Pick", Index = roll(#now.Picks) }), "고르기")
			end
		else
			-- 되는 것이 나올 때까지 아무거나
			local choices = { { Kind = "Heal" }, { Kind = "Leave" } } :: { any }
			for index = 1, 6 do
				table.insert(choices, { Kind = "Buy", Index = index })
				table.insert(choices, { Kind = "Option", Index = index })
			end
			for _, unit in run.Units do
				for _, card in unit.Cards do
					table.insert(choices, { Kind = "Train", ClassId = unit.ClassId, CardId = card.CardId })
				end
			end
			local tries = 0
			while tries < 400 and not TowerRun.Handle(profile, { Op = "Choose", Choice = choices[roll(#choices)] }) do
				tries += 1
			end
			check(tries < 400, "방에서 나갈 수 없음")
		end
	end
	coinSum += coin
	relicSum += relics
	local items = PlayerProfile.ActiveSlot(profile).Items
	check(#items == chests and chests >= 3 and profile.Account.HighestFloor == 50, "클리어하면 상자마다 물건 하나")
	cleared += 1
	for _, item in items do
		local def = ItemCatalog.Get(item.Id)
		rarity[def.Rarity] = (rarity[def.Rarity] or 0) + 1
		check(def.Rarity ~= "Abyss", "탑에서 심연이 나옴")
	end
	-- 저장본이 그대로 다시 읽힌다
	local again = PlayerProfile.Migrate(profile)
	check(#PlayerProfile.ActiveSlot(again).Items == chests, "물건 저장")
end
check(swaps > 100, "교대가 실제로 일어난다")

-- 테마 상성: 약점 속성은 +25%, 내성은 −25%, 속성 없는 피해와 고정 피해는 그대로. 모든 속성이 어느 테마에선가 약점이다
do
	local weak = {}
	for _, theme in TowerDefinitions.THEMES do
		for attr, value in theme.Affinity do
			check(BattleSkills.ATTR_NAMES[attr] and math.abs(value) == 0.33, "상성 속성 이름과 값 " .. attr)
			weak[attr] = weak[attr] or value > 0
		end
	end
	for attr in BattleSkills.ATTR_NAMES do
		check(weak[attr], attr .. " 이 약점인 테마가 있다")
	end
	local function hit(affinity: any): number
		local sheet = Gear.Sheet("Berserker")
		local state = GridBattle.NewParty(1, { { ClassId = "Berserker", X = 1, Y = 2, Cards = {}, Stats = sheet.Stats, Health = sheet.Health, Power = 5000, Faith = 1 } },
			{ Name = "상성", Enemies = { "Slime" }, Cells = { { 1, 2 } }, HealthScale = 1e6, Affinity = affinity })
		local foe = GridBattle.AliveEnemies(state)[1]
		check(GridBattle.SetUnitSkill(state, "player", "Tajo"), "물리 스킬")
		GridBattle.BeginTurn(state)
		local before = foe.Health
		GridBattle.ResolveUnitSkill(state, "player", function() return 0.999 end)
		return before - foe.Health
	end
	local plain = hit(nil)
	check(math.abs(hit({ Physical = 0.33 }) / plain - 1.33) < 0.01, "약점 +33%")
	check(math.abs(hit({ Physical = -0.33 }) / plain - 0.67) < 0.01, "내성 −33%")
	check(hit({ Fire = 0.33 }) == plain, "다른 속성은 그대로")
end

--=== 시련이 실제로 듣는가 ===--
do
	local profile = unlocked()
	TowerRun.Start(profile, PartyBalance.EXAMPLES[1].Units, 5)
	local run = profile.TowerRun
	run.Floor, run.Lane, run.Fight, run.Phase = 20, 1, "Battle", "Battle"
	local plain = TowerRun.Encounter(run)
	run.Trials = { "ThickHide", "SharpTeeth", "OneMore", "Overlap", "Simmer", "Chosen", "HeavyCrown" }
	local hard = TowerRun.Encounter(run)
	check(math.abs(hard.HealthScale / plain.HealthScale - 1.25) < 1e-6 and math.abs(hard.PowerScale / plain.PowerScale - 1.25) < 1e-6 and #hard.Enemies == #plain.Enemies + 3, "체력 · 공격력 · 무리")
	run.Fight = "Boss"
	local boss = TowerRun.Encounter(run)
	run.Trials = nil
	check(math.abs(boss.HealthScale / TowerRun.Encounter(run).HealthScale - 1.65) < 1e-6 and #boss.Enemies == 1, "무거운 왕관은 더해진다")
	local state = GridBattle.NewParty(20, TowerRun.Members(run), { Name = "시련", Enemies = { "Slime" }, Shield = 0.2, Anger = 0.1 })
	local foe = GridBattle.AliveEnemies(state)[1]
	for _, part in GridBattle.AliveEnemies(GridBattle.NewParty(50, TowerRun.Members(run), { Name = "시련", Enemies = { "Debug" }, Shield = 0.2 })) do
		check(math.abs(part.Status.Shield - part.MaxHealth * 0.2) < 1, "50층 보스 부위도 껍질을 두른다")
	end
	check(math.abs(foe.Status.Shield - foe.MaxHealth * 0.2) < 1, "덧입은 껍질")
	GridBattle.EndTurn(state)
	check(math.abs(loadShared("BattleStatus").Total(foe.Status, "DamageDealt") - 0.1) < 1e-6, "끓는점")
	run.Fight, run.Phase, run.Trials = nil, "Map", { "LongStairs", "ColdHearth" }
	check(math.abs(TowerRun.RestHeal(run) - 0.175) < 1e-6 and math.abs(TowerRun.ShopHeal(run) - 0.125) < 1e-6, "식은 화로")
	TowerRun.Enter(profile, TowerRun.NextRooms(run)[1].Lane)
	check(math.abs(run.Units[1].Hp - 0.97) < 1e-6, "긴 계단")
	check(TowerDefinitions.Encounter(43, "Battle", 0).HealthScale > 7 * TowerDefinitions.Encounter(1, "Battle", 0).HealthScale, "층이 오를수록 체력 배율이 커진다")
	-- 없어진 시련이 저장돼 있으면 뺀다
	run.Trials = { "LongStairs", "NoSuchTrial" }
	TowerRun.Repair(profile)
	check(#run.Trials == 1, "없어진 시련은 뺀다")
end

--=== 닫히지 않는 문: 전투당 1회 부활 + 1턴 무적(2026-12-23 사용자) ===--
do
	local profile = unlocked()
	TowerRun.Start(profile, PartyBalance.EXAMPLES[1].Units, 5)
	local run = profile.TowerRun
	run.Relics = { "OpenDoor" }
	local state = GridBattle.NewParty(1, TowerRun.Members(run), { Name = "부활", Enemies = { "Slime" } })
	local allies = {}
	for _, unit in state.Units do
		if unit.Side == "Ally" then
			table.insert(allies, unit)
		end
	end
	local one, two = allies[1], allies[2]
	GridBattle.DebugHitPart(state, one.Id, 9999)
	check(one.Alive and math.abs(one.Health - one.MaxHealth * 0.7) <= 1, "체력 70%로 부활")
	local hp = one.Health
	GridBattle.DebugHitPart(state, one.Id, 9999)
	check(one.Alive and one.Health == hp, "부활한 턴엔 무적")
	GridBattle.DebugHitPart(state, two.Id, 9999)
	check(not two.Alive, "두 번째는 쓰러진다")
	state.Turn += 2
	GridBattle.DebugHitPart(state, one.Id, 9999)
	check(not one.Alive, "1턴 뒤엔 무적이 풀린다")
end

--=== 지면 빈손 · 중간 저장 이어하기 ===--
do
	local profile = unlocked()
	check(TowerRun.Start(profile, PartyBalance.EXAMPLES[1].Units, 5), "예시 파티로 시작")
	TowerRun.Enter(profile, TowerRun.NextRooms(profile.TowerRun)[1].Lane)
	local again = PlayerProfile.Migrate(profile)
	TowerRun.Repair(again)
	check(again.TowerRun and again.TowerRun.Phase == "Battle" and TowerRun.Encounter(again.TowerRun), "싸우다 나가면 그 싸움부터")
	check(TowerRun.Handle(again, { Op = "GiveUp" }) and again.TowerRun == nil, "포기")
	check(#PlayerProfile.ActiveSlot(again).Items == 0, "지면 빈손")
	-- 잠긴 직업
	local locked = PlayerProfile.New()
	local ok = TowerRun.Start(locked, { { ClassId = "Protagonist", X = 1, Y = 1 }, { ClassId = "Attuner", X = 2, Y = 1 }, { ClassId = "Pulsar", X = 3, Y = 1 }, { ClassId = "Duelist", X = 4, Y = 1 } }, 1)
	check(not ok, "잠긴 직업으로 시작")
	-- 옛 저장본: 레벨·스탯은 버리고 맡긴 장비는 돌려준다
	local old = PlayerProfile.Migrate({
		Version = 3,
		Account = {},
		Slots = { { Name = "옛", ClassId = "Duelist", Level = 30, UnspentPoints = 9, Items = { { Id = "TowerBasic_Duelist" } } } },
		ActiveSlot = 1,
		TowerRun = { Active = true, Floor = 7, StoredItems = { { Id = "Edge_Rare" }, { Id = "Dice_Epic" } } },
	})
	check(old.TowerRun == nil and (old.Slots[1] :: any).Level == nil, "옛 등반은 닫는다")
	check(#old.Slots[1].Items == 2 and old.Slots[1].Items[1].Uid ~= old.Slots[1].Items[2].Uid, "옛 장비는 돌려준다")
end

--=== 장비 ===--
do
	local items = {}
	local edge, edge2 = Gear.Add(items, "Edge_Rare"), Gear.Add(items, "Edge_Legendary")
	local bare = Gear.Sheet("Duelist")
	check(Gear.Equip(items, edge.Uid, "Duelist"), "끼기")
	local worn = Gear.Sheet("Duelist", items)
	check(worn.Power > bare.Power and worn.Stats.Strength > bare.Stats.Strength and worn.Health > bare.Health, "장비가 스탯을 올린다")
	Gear.Equip(items, edge2.Uid, "Duelist")
	check(edge.Holder == nil and edge2.Holder == "Duelist", "같은 칸은 하나")
	Gear.Equip(items, edge2.Uid, "Berserker")
	check(Gear.Sheet("Duelist", items).Power == bare.Power, "한 물건은 한 유닛만")
	Gear.Equip(items, edge2.Uid, nil)
	check(edge2.Holder == nil, "벗기")
	-- 제한 미달이면 무기 공격력 절반(지력 0 인 결투사가 수정을 들면)
	local crystal = Gear.Add(items, "Crystal_Epic")
	Gear.Equip(items, crystal.Uid, "Duelist")
	check(math.abs(Gear.Sheet("Duelist", items).Power - (bare.Power + ItemCatalog.WEAPON_POWER.Epic / 2)) < 0.01, "제한 미달은 절반")
end

--=== 슬라임의 버릇 ===--
do
	local function party(): any
		return {
			{ ClassId = "Protagonist", X = 1, Y = 2, Health = 9000, Power = 400, Stamina = 999 },
			{ ClassId = "Berserker", X = 1, Y = 1, Health = 9000, Power = 400, Stamina = 999 },
		}
	end
	local state = GridBattle.NewParty(1, party(), { Name = "시험", Enemies = { "SlimeHard", "SlimeAngry", "SlimeHealer" } })
	check(state.Units.enemy1.Status.Shield == 20, "단단한 슬라임 보호막")
	state.Units.enemy1.Health = 10
	GridBattle.EndTurn(state)
	check(state.Units.enemy1.Health > 10, "치유 슬라임이 고친다")
	local BattleStatus = loadShared("BattleStatus")
	check(math.abs(BattleStatus.Total(state.Units.enemy2.Status, "DamageDealt") - 0.35) < 1e-6, "성난 슬라임이 세진다")
	local hurt = party()
	hurt[2].StartHealth = 4500
	check(GridBattle.NewParty(1, hurt, { Name = "시험", Enemies = { "Slime" } }).Units.ally2.Health == 4500, "다친 채로 시작")
	local king = GridBattle.NewParty(1, party(), { Name = "시험", Enemies = { "SlimeKing" } })
	GridBattle.DebugHitPart(king, "enemy1", 99999)
	check(king.Outcome == "Ongoing" and king.Units.enemy1a.Alive and king.Units.enemy1b.Alive, "왕이 둘로 나뉜다")
	GridBattle.DebugHitPart(king, "enemy1a", 99999)
	GridBattle.DebugHitPart(king, "enemy1b", 99999)
	check(king.Outcome == "Victory", "작은 것까지 잡으면 승리")
end

--=== 스킬 범위 그림(2026-12-26): 설명 창이 그리는 칸이 스킬마다 있다 ===--
do
	local function rows(id: string): string
		local out = {}
		for _, area in BattleSkills.Areas(BattleSkills.ById(id) :: any) do
			table.insert(out, area.Rows)
		end
		return table.concat(out, " / ")
	end
	check(rows("Collapse") == "......|.o....|...... / ......|.o#...|...... / ###...|#o#...|###...", "붕괴 세 단계 " .. rows("Collapse"))
	check(rows("ThreadInstinct") == "......|######|......", "같은 모션은 한 장")
	check(rows("DeepBreath") == "......|.....o|......", "자신은 아군 맨 앞(오른쪽)")
	for classId in PartyBalance.STATS do
		for _, skill in BattleSkills.ForClass(classId) do
			check(rows(skill.Id):find("[#o]"), "범위 그림 없음 " .. skill.Id)
		end
	end
end

--=== 유물 확률 조작(2026-12-26) ===--
do
	local seen: { [string]: boolean } = {}
	for _, relic in RelicDefinitions.All() do
		check(#relic.Tags >= 1 and #relic.Tags <= 2, "태그 하나나 둘 " .. relic.Id)
		for _, tag in relic.Tags do
			check(table.find(RelicDefinitions.TAGS, tag), "모르는 태그 " .. tag)
			seen[tag .. relic.Tier] = true
		end
	end
	for _, tag in RelicDefinitions.TAGS do
		check(seen[tag .. 1] or seen[tag .. 2], "유물 없는 태그 " .. tag)
	end
	local units = PartyBalance.EXAMPLES[1].Units
	for _, bad in { { ["공격"] = "Sure", ["방어"] = "Sure", ["회복"] = "Sure", ["대열"] = "Up" }, { ["없음"] = "Up" }, { ["공격"] = "Win" }, "x" } :: { any } do
		check(not TowerRun.Start(PlayerProfile.New(), units, 5, true, bad), "잘못된 확률은 거절")
	end
	-- 상점 유물 둘(1티어)을 많이 뽑아 비율을 잰다
	local function count(odds: any): (number, number, number)
		local hits, all, missed = 0, 0, 0
		for climb = 1, 1500 do
			local profile = PlayerProfile.New()
			check(TowerRun.Start(profile, units, climb * 131, true, odds), "확률 넣고 시작")
			local run = profile.TowerRun
			local picks, any = TowerRun.RelicPicks(run, 1, 3), false
			check(#picks == 3 and picks[1].Id ~= picks[2].Id and picks[2].Id ~= picks[3].Id, "서로 다른 셋")
			for _, pick in picks do
				local has = table.find(RelicDefinitions.Get(pick.Id).Tags, "재물") ~= nil
				hits, all, any = hits + (if has then 1 else 0), all + 1, any or has
			end
			missed += if any then 0 else 1
		end
		return hits / all, missed, all
	end
	local base, up = count(nil), count({ ["재물"] = "Up" })
	local _, missed = count({ ["재물"] = "Sure" })
	local banned = count({ ["재물"] = "Ban" })
	check(up > base * 1.35 and up < base * 1.8, string.format("+75%%: %.3f → %.3f", base, up))
	check(missed == 0 and banned == 0, "확정은 늘 하나 이상 · 금지는 하나도 없음")
	print(string.format("유물 확률: 재물 %.0f%% → +75%% 고르면 %.0f%%", base * 100, up * 100))
end

print(string.format(
	"등반 %d번 완주 · 끝날 때 평균 프론 %.0f · 유물 %.1f · 카드 %.1f장(레벨 합 %.1f)",
	cleared, coinSum / cleared, relicSum / cleared, cardSum / cleared, levelSum / cleared
))
local line = {}
for _, tier in ItemDefinitions.AllRarities() do
	table.insert(line, string.format("%s %.1f%%", tier.Id, (rarity[tier.Id] or 0) / (cleared * 3) * 100))
end
print("전리품: " .. table.concat(line, " · "))
print("TOWER TEST PASSED")
