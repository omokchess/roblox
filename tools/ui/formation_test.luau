--[[
	formation_test — 필드 편성 창(FormationUi)을 눌러 본다: 넣기·빼기·정하기, 최소 인원과 쓰러진 유닛. (2027-01-02)
	돌리기(studio_sync.py 뒤): lune run tools/ui/formation_test.luau && python tools/ui/gui_shot.py formation_
]]
local Env = require("./gui_env")
local load, shared = Env.Load, Env.Shared
load(shared.AbilityCards).Register()
local Characters = load(shared.CharacterDefinitions)
local hp: { [string]: number } = { Pulsar = 20 }
local party = { { ClassId = "Protagonist", X = 2, Y = 2 }, { ClassId = "Duelist", X = 1, Y = 1 }, { ClassId = "Pulsar", X = 4, Y = 2 }, { ClassId = "WallMason", X = 1, Y = 3 } }
local state, sent = Env.Signal(), nil :: any
local store = load(Env.Client.BattleStore)
local ui = load(Env.Client.FormationUi)
store.Init({ BattleState = { OnClientEvent = state }, BattleAction = { FireServer = function(_, request)
	sent = request
end } })
local function publish(fighting: boolean?)
	local classes = { { Id = "Protagonist" } } :: { any }
	for _, class in Characters.All() do
		table.insert(classes, { Id = class.Id })
	end
	for index, class in classes do
		class.Open, class.MaxHealth, class.Health = index < #classes, 90, hp[class.Id] or 90
	end
	state:Fire({ InBattle = fighting == true, Classes = classes, Party = party })
end
ui.Start()
publish()
Env.Clear("formation_")
local function find(name: string): any
	for _, d in ui.Gui:GetDescendants() do
		if d.Name == name then
			return d
		end
	end
	return nil
end
local function press(...: string)
	for _, name in { ... } do
		Env.Fire(assert(find(name), "단추가 없음: " .. name), "Activated")
	end
end
ui.Toggle()
assert(find("Apply").Active, "지금 편성 그대로는 정할 수 있다")
Env.Shot(ui.Gui, "formation_1")
-- 둘을 빼면 못 정한다
press("Class_Duelist", "Menu_빼기", "Class_WallMason", "Menu_빼기")
assert(not find("Apply").Active, "세 명이 안 되면 못 정한다")
-- 넣고 정하기
press("Class_Musician", "Menu_넣기", "Class_Quasar", "Menu_넣기", "Apply")
local at = {}
for _, unit in sent.Units do
	at[unit.ClassId] = true
end
assert(sent.Kind == "SetParty" and #sent.Units == 4 and at.Pulsar and at.Musician and at.Quasar and not at.Duelist, "보낸 편성")
assert(load(shared.PartyDefinitions).Validate(sent.Units), "처음 설 칸이 겹침")
assert(not find("Page"), "정하면 닫힌다")
-- 그냥 닫으면 안 보낸다. 다시 열면 서버의 편성에서 시작
sent = nil
ui.Toggle()
press("Class_Duelist", "Menu_빼기", "Close")
ui.Toggle()
assert(sent == nil and find("Slot2").Active and find("Slot4").Active, "닫으면 그대로")
-- 쓰러진 유닛이 있으면 둘이어도 되고, 쓰러진 유닛뿐이면 안 된다
hp.Duelist = 0
publish()
press("Class_WallMason", "Menu_빼기", "Class_Pulsar", "Menu_빼기")
assert(find("Apply").Active, "쓰러진 유닛이 있으면 인원 제한이 풀린다")
Env.Shot(ui.Gui, "formation_2")
press("Class_Protagonist", "Menu_빼기")
assert(not find("Apply").Active, "쓰러진 유닛만으로는 못 정한다")
press("Class_Duelist", "Menu_정보 보기", "Info_돌아가기")
-- 싸움이 시작되면 닫히고, 싸우는 동안은 안 열린다
publish(true)
assert(not find("Page"), "싸움이 시작되면 닫힌다")
ui.Toggle()
assert(not find("Page"), "싸우는 동안은 안 열린다")
-- 서버(BattleService): 같은 규칙으로 다시 판정하고 저장 칸에 적는다
local PlayerProfile = load(shared.PlayerProfile)
local Service = load(Env.Server.BattleService)
local profile, saves, debugger = PlayerProfile.New(), 0, false
local session: any = { Config = { WeaponPower = 0 } }
local server = setmetatable({ ProfileOf = function()
	return profile
end, Save = function()
	saves += 1
end, _session = function()
	return session
end, CanDebug = function()
	return debugger
end }, Service) :: any
local player = { UserId = 1 }
local slot = PlayerProfile.ActiveSlot(profile)
local two = { { ClassId = "Duelist", X = 3, Y = 1 }, { ClassId = "Pulsar", X = 4, Y = 2 } }
assert(#server:_fieldMembers(player) == 4, "안 정했으면 기본 편성")
assert(server:SetParty(player, two) and not slot.Party and saves == 0, "둘은 거절")
assert(server:SetParty(player, "x") and server:SetParty(player, { 1 }), "이상한 요청은 거절")
slot.Hp = { Quasar = 0 }
assert(server:SetParty(player, two) == nil and #slot.Party == 2 and saves == 1, "쓰러진 유닛이 있으면 둘도 됨")
slot.Hp = {}
assert(#server:_fieldMembers(player) == 2, "회복한 뒤에도 정한 편성 그대로")
local locked = { { ClassId = "AzureBlade", X = 1, Y = 1 }, { ClassId = "Duelist", X = 3, Y = 1 }, { ClassId = "Pulsar", X = 4, Y = 2 } }
assert(server:SetParty(player, locked), "안 연 직업은 거절")
profile.Account.UnlockedClasses.AzureBlade = true
assert(server:SetParty(player, locked) == nil, "연 직업은 됨")
profile.Account.UnlockedClasses.AzureBlade = nil
assert(#server:_fieldMembers(player) == 4, "더는 못 쓰는 편성이면 기본 편성")
-- 포션: 회복 35% · 부활 25%, 편성한 유닛에게만, 맞는 유닛에게만
slot.Party = two
local max = server:_fieldMembers(player)[1].Health
slot.Hp = { Duelist = 10, Pulsar = 0 }
assert(server:UsePotion(player, "Heal", "Pulsar") and server:UsePotion(player, "Revive", "Duelist") and server:UsePotion(player, "Heal", "Quasar") and server:UsePotion(player, "없음", "Duelist") and server:UsePotion(player, nil, nil), "못 쓰는 곳")
assert(slot.Potions.Heal == 3 and slot.Potions.Revive == 1, "못 쓰면 안 줄어든다")
assert(server:UsePotion(player, "Heal", "Duelist") == nil and slot.Hp.Duelist == 10 + math.ceil(max * 0.35) and slot.Potions.Heal == 2, "회복")
assert(server:UsePotion(player, "Revive", "Pulsar") == nil and slot.Hp.Pulsar > 0 and slot.Potions.Revive == 0, "부활")
slot.Hp.Duelist = max - 1
assert(server:UsePotion(player, "Heal", "Duelist") == nil and slot.Hp.Duelist == nil and server:UsePotion(player, "Heal", "Duelist"), "가득 차면 못 쓴다")
slot.Potions.Heal, slot.Hp.Duelist = 0, 5
assert(server:UsePotion(player, "Heal", "Duelist") and slot.Hp.Duelist == 5, "없으면 못 쓴다")
local Potions = load(shared.Potions)
assert(Potions.Clean({ Heal = -1, Revive = 0, X = 9 }).Heal == 3 and Potions.Clean({ Revive = 0 }).Revive == 0 and Potions.Clean({ X = 9 }).X == nil, "저장")
session.Battle = {}
assert(server:UsePotion(player, "Heal", "Duelist"), "싸우는 동안은 못 쓴다")
assert(server:SetParty(player, two), "싸우는 동안은 거절")
print("formation_test 통과")
