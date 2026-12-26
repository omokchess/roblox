--!strict
--[[
	RelicDefinitions — 탑 유물(파티 전체 패시브). 2026-12-18, 사양: 회사/탑_로그라이크_사양.md 7절.

	탑 안에서만 듣고 등반이 끝나면 사라진다. 같은 유물은 한 번만 얻는다.
	  Tier 1  정예·상점·사건   Tier 2  보스(세지만 값을 치르는 것이 많다)
	  Values  글의 {1}, {2} 에 들어가는 수. 전투 효과(CardEffects/Relic)와 등반 효과(TowerRun)가 **같은 값**을 읽는다.
	  Cost    글의 마지막 줄이 대가(화면에서 붉게)
	  Battle  전투 안에서 도는 유물(CardEffects/Relic 에 같은 Id 의 처리기가 있어야 한다 — tools/tower_test 가 본다)

	  Tags    등반 전에 확률을 조작하는 갈래(2026-12-26 사용자, 아래 TAGS·ODDS). 하나나 둘

	단순 능력치만 올리는 유물은 두지 않는다 — 자리·순서·체력 상태·처치에 걸린 조건을 건다.
]]

export type Relic = { Id: string, Name: string, Tier: number, Text: string, Values: { number }, Battle: boolean?, Cost: boolean?, Tags: { string } }

local relics: { Relic } = {
	--=== 자리 ===--
	{ Id = "ColdIron", Tags = { "방어", "대열" }, Name = "식은 쇳조각", Tier = 1, Battle = true, Values = { 20 }, Text = "전투 시작시 최전방 두 열의 유닛은 최대 체력의 {1}% 만큼 보호막을 얻음." },
	{ Id = "BackWind", Tags = { "공격", "대열" }, Name = "등 뒤의 바람", Tier = 1, Battle = true, Values = { 20 }, Text = "최후방 두 열의 유닛의 [가하는 피해량] +{1}%." },
	{ Id = "Footprints", Tags = { "공격", "대열" }, Name = "줄 맞춘 발자국", Tier = 1, Battle = true, Values = { 18 }, Text = "같은 행에 아군이 있는 유닛의 [가하는 피해량] +{1}%." },
	{ Id = "LoneStake", Tags = { "방어", "대열" }, Name = "홀로 선 말뚝", Tier = 1, Battle = true, Values = { 25 }, Text = "같은 행에 아군이 없는 유닛의 [받는 피해량] −{1}%." },
	{ Id = "Hourglass", Tags = { "방어" }, Name = "금 간 모래시계", Tier = 1, Battle = true, Values = { 8 }, Text = "자리를 옮기지 않고 턴을 마친 유닛은 최대 체력의 {1}% 만큼 보호막을 얻음." },
	--=== 때 ===--
	{ Id = "FirstBell", Tags = { "공격" }, Name = "전투의 함성", Tier = 1, Battle = true, Values = { 40 }, Text = "전투 첫 턴 동안 [가하는 피해량] +{1}%." },
	{ Id = "LateBell", Tags = { "공격" }, Name = "늦은 종소리", Tier = 1, Battle = true, Values = { 12, 60 }, Text = "4턴째부터 턴마다 [가하는 피해량]이 {1}%씩 오름.\n최대 +{2}%." },
	--=== 체력 ===--
	{ Id = "DryWell", Tags = { "회복", "위기" }, Name = "마르지 않는 우물", Tier = 1, Battle = true, Values = { 50, 5 }, Text = "체력이 {1}% 이하인 유닛은 턴 시작시 최대 체력의 {2}%를 회복함." },
	{ Id = "LastCandle", Tags = { "방어", "위기" }, Name = "마지막 촛불", Tier = 1, Battle = true, Values = { 35, 35 }, Text = "체력이 {1}% 이하인 유닛의 [받는 피해량] −{2}%." },
	{ Id = "FullCup", Tags = { "치명타" }, Name = "넘치는 잔", Tier = 1, Battle = true, Values = { 90, 20 }, Text = "체력이 {1}% 이상인 유닛의 치명타 확률 +{2}%." },
	{ Id = "BloodTooth", Tags = { "회복", "사냥" }, Name = "짐승 이빨", Tier = 1, Battle = true, Values = { 10 }, Text = "적을 처치한 유닛은 최대 체력의 {1}%를 회복함." },
	--=== 적 ===--
	{ Id = "HunterMark", Tags = { "공격", "사냥" }, Name = "사냥꾼의 표식", Tier = 1, Battle = true, Values = { 45 }, Text = "체력이 가득 찬 적에게 [가하는 피해량] +{1}%." },
	{ Id = "CoffinNail", Tags = { "공격", "사냥" }, Name = "관 뚜껑 못", Tier = 1, Battle = true, Values = { 30, 45 }, Text = "체력이 {1}% 이하인 적에게 [가하는 피해량] +{2}%." },
	{ Id = "WetFlint", Tags = { "공격", "사냥" }, Name = "젖은 부싯돌", Tier = 1, Battle = true, Values = { 22 }, Text = "[출혈]·[독]·[화상] 상태이상을 보유중인 적에게 [가하는 피해량] +{1}%." },
	{ Id = "ThornCrown", Tags = { "방어" }, Name = "가시관", Tier = 1, Battle = true, Values = { 12 }, Text = "피격시 최대 체력의 {1}%만큼 공격자에게 피해를 되돌림." },
	--=== 등반 ===--
	{ Id = "ThickPurse", Tags = { "재물" }, Name = "두툼한 지갑", Tier = 1, Values = { 15 }, Text = "전투 승리시 프론을 {1} 더 얻음." },
	{ Id = "PeddlerCard", Tags = { "재물" }, Name = "행상의 명함", Tier = 1, Values = { 30 }, Text = "상점에서 파는 모든 품목의 가격 −{1}%." },
	{ Id = "WarmBlanket", Tags = { "회복" }, Name = "데운 담요", Tier = 1, Values = { 25 }, Text = "쉼터에서 회복하면 최대 체력의 {1}%를 더 회복함." },
	{ Id = "CloudyMirror", Tags = { "재물" }, Name = "흐린 거울", Tier = 1, Values = {}, Text = "층마다 첫 리롤을 무료로 돌릴 수 있음." },
	{ Id = "Bandage", Tags = { "회복" }, Name = "붕대 한 두루마리", Tier = 1, Values = { 8 }, Text = "전투 승리시 유닛 전체가 최대 체력의 {1}%를 회복함." },
	{ Id = "FourthChair", Tags = { "재물" }, Name = "네 번째 의자", Tier = 1, Values = {}, Text = "전투 보상 카드가 한 장 더 등장함." },
	--=== 보스 ===--
	{ Id = "BlackHeart", Tags = { "공격", "대가" }, Cost = true, Name = "검은 숯", Tier = 2, Battle = true, Values = { 35 }, Text = "[가하는 피해량] +{1}%.\n쉼터에서 회복할 수 없음." },
	{ Id = "KingSlime", Tags = { "방어" }, Name = "왕의 점액", Tier = 2, Battle = true, Values = { 30 }, Text = "전투 시작시 모든 유닛이 최대 체력의 {1}% 만큼 보호막을 얻음." },
	{ Id = "BrokenCrown", Tags = { "재물", "대가" }, Cost = true, Name = "깨진 왕관", Tier = 2, Values = {}, Text = "카드를 얻을 때, 1레벨이 추가로 오름.\n전투에서 프론을 얻지 못함." },
	{ Id = "AbyssEye", Tags = { "공격", "대가" }, Cost = true, Name = "심연의 눈", Tier = 2, Battle = true, Values = { 45, 20 }, Text = "[가하는 피해량] +{1}%.\n[받는 피해량] +{2}%." },
	{ Id = "SixScales", Tags = { "회복" }, Name = "여섯 신의 저울", Tier = 2, Battle = true, Values = { 4 }, Text = "턴 시작시 모든 유닛이 최대 체력의 {1}%를 회복함." },
	{ Id = "IronVow", Tags = { "방어", "대열" }, Name = "쇠로 쓴 맹세", Tier = 2, Battle = true, Values = { 2, 30 }, Text = "최전방 {1}열에 선 유닛의 [받는 피해량] −{2}%." },
	{ Id = "GuillotineRope", Tags = { "공격", "위기" }, Name = "끊어진 밧줄", Tier = 2, Battle = true, Values = { 50, 35 }, Text = "체력이 {1}% 이하인 유닛의 [가하는 피해량] +{2}%." },
	{ Id = "StarLens", Tags = { "치명타" }, Name = "별을 모은 렌즈", Tier = 2, Battle = true, Values = { 15, 40 }, Text = "치명타 확률 +{1}%.\n[치명타 피해량] +{2}%." },
	{ Id = "EndlessMarch", Tags = { "공격", "대열" }, Name = "멈추지 않는 행진", Tier = 2, Battle = true, Values = { 30 }, Text = "자리를 옮긴 턴에는 [가하는 피해량] +{1}%." },
	{ Id = "OpenDoor", Tags = { "회복", "위기" }, Name = "닫히지 않는 문", Tier = 2, Battle = true, Values = { 70 }, Text = "전투당 1회, 사망한 유닛이 {1}%의 체력으로 부활하고 1턴간 무적이 됨." },
}

local byId: { [string]: Relic } = {}
for _, relic in relics do
	byId[relic.Id] = relic
end

local RelicDefinitions = {}

function RelicDefinitions.All(): { Relic }
	return relics
end

--[[
	유물 확률 조작(2026-12-26 사용자: "유물마다 태그를 먹인 다음, 입장 전에 원하는 태그의 등장 확률을 조작"). 등반을 시작할 때 POINTS 안에서 태그마다 하나씩 고른다.
	  Up    그 태그의 등장 확률 +75%
	  Sure  Up + 유물을 고를 때마다 그 태그가 하나 이상(남아 있으면)
	  Ban   그 태그가 하나라도 붙은 유물은 나오지 않는다
]]
RelicDefinitions.TAGS = { "공격", "방어", "회복", "대열", "위기", "사냥", "치명타", "재물", "대가" }
RelicDefinitions.POINTS = 6
RelicDefinitions.UP = 0.75
RelicDefinitions.ODDS = {
	{ Id = "Up", Name = "+75%", Cost = 1 },
	{ Id = "Sure", Name = "확정", Cost = 2 },
	{ Id = "Ban", Name = "금지", Cost = 1 },
}

-- 쓴 포인트. 모르는 태그·모르는 값이 섞였으면 nil(서버가 클라이언트 값을 이걸로 거른다)
function RelicDefinitions.OddsCost(odds: any): number?
	if type(odds) ~= "table" then
		return nil
	end
	local cost = 0
	for tag, choice in odds do
		local found = nil
		for _, option in RelicDefinitions.ODDS do
			found = if option.Id == choice then option else found
		end
		if not found or not table.find(RelicDefinitions.TAGS, tag) then
			return nil
		end
		cost += found.Cost
	end
	return cost
end

-- 이 확률표에서 유물이 뽑힐 무게(0 = 금지)
function RelicDefinitions.Weight(relic: Relic, odds: { [string]: string }?): number
	local weight = 1
	for _, tag in relic.Tags do
		local choice = odds and odds[tag]
		if choice == "Ban" then
			return 0
		end
		weight += if choice then RelicDefinitions.UP else 0
	end
	return weight
end

function RelicDefinitions.Get(id: string): Relic?
	return byId[id]
end

-- {1} 자리에 수를 넣은 설명
function RelicDefinitions.Describe(relic: Relic): string
	return (relic.Text:gsub("{(%d+)}", function(slot)
		return tostring(relic.Values[tonumber(slot) :: number])
	end))
end

return RelicDefinitions
