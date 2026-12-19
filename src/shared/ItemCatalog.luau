--!strict
--[[
	ItemCatalog — 장비 물건 표(자료). 2026-12-18, 사양: 회사/탑_로그라이크_사양.md 3절.

	한 줄(Line) = 같은 쓰임의 물건을 일반 → 전설 차례로 일곱. 이름은 손으로 짓고, 수치는 등급 예산을 Lean 비율로 나눠 정한다
	(예산·무기 공격력은 아래 두 표만 고치면 전부 따라간다).
	무기 칸은 지금 쥔 무기에 물리는 날·손잡이·수정·성표다 — 직업 무기의 모양은 바뀌지 않는다.
	심연 등급은 얻을 길이 아직 없어 물건도 없다(예산만 적어 둠).
]]

local ItemDefinitions = require(script.Parent.ItemDefinitions)

local RARITIES = { "Common", "Uncommon", "Rare", "Epic", "Unique", "Supreme", "Legendary" }

local ItemCatalog = {}

-- 등급 → 스탯 합 / 무기 공격력
ItemCatalog.BUDGET = { Common = 4, Uncommon = 7, Rare = 11, Epic = 16, Unique = 22, Supreme = 29, Legendary = 37, Abyss = 46 } :: { [string]: number }
ItemCatalog.WEAPON_POWER = { Common = 4, Uncommon = 7, Rare = 12, Epic = 18, Unique = 25, Supreme = 33, Legendary = 42, Abyss = 53 } :: { [string]: number }
ItemCatalog.SLOTS = { "Weapon", "Armor", "Charm" }
ItemCatalog.SLOT_NAMES = { Weapon = "무기", Armor = "방어구", Charm = "장신구" } :: { [string]: string }

type Line = { Id: string, Slot: ItemDefinitions.ItemSlot, Lean: { { any } }, Names: { string } }

-- Lean: {스탯, 비율} — 첫 스탯이 취급 스탯(무기 제한이 이것을 본다)이고 나누고 남은 점수도 여기로 간다
local lines: { Line } = {
	{
		Id = "Edge",
		Slot = "Weapon",
		Lean = { { "Strength", 3 }, { "Vitality", 1 } },
		Names = { "녹슨 쇠날", "벼린 쇠날", "윈드헌터의 톱날", "슈네라이히 강철날", "붉은 모루의 날", "칼로도르 흑요석날", "벽을 가른 날" },
	},
	{
		Id = "Grip",
		Slot = "Weapon",
		Lean = { { "Agility", 3 }, { "Luck", 1 } },
		Names = { "닳은 손잡이", "가죽 감은 손잡이", "갈대 바람 손잡이", "태엽 손잡이", "절화의 흰 자루", "사막 별의 손잡이", "먼저 닿는 손" },
	},
	{
		Id = "Crystal",
		Slot = "Weapon",
		Lean = { { "Intellect", 3 }, { "Luck", 1 } },
		Names = { "금 간 수정", "맑은 수정", "늪불 등잔", "증기 렌즈", "천문대의 눈", "지열 결정", "읽히지 않는 별" },
	},
	{
		Id = "Emblem",
		Slot = "Weapon",
		Lean = { { "Faith", 3 }, { "Vitality", 1 } },
		Names = { "나무 성표", "놋쇠 성표", "물에 잠긴 성표", "얼어붙은 기도문", "순례자의 못", "신전의 잔불", "여섯 신의 침묵" },
	},
	{
		Id = "Plate",
		Slot = "Armor",
		Lean = { { "Vitality", 3 }, { "Strength", 1 } },
		Names = { "낡은 흉갑", "징 박은 흉갑", "늪지기의 갑옷", "보일러 철판 갑옷", "도성 수문장의 갑옷", "식은 용암 갑옷", "무너지지 않은 벽" },
	},
	{
		Id = "Coat",
		Slot = "Armor",
		Lean = { { "Agility", 2 }, { "Vitality", 2 } },
		Names = { "해진 가죽옷", "무두질한 가죽옷", "윈드헌터의 외투", "눈보라 외투", "검은 학의 도포", "모래바람 외투", "아무도 못 본 그림자" },
	},
	{
		Id = "Robe",
		Slot = "Armor",
		Lean = { { "Vitality", 2 }, { "Intellect", 1 }, { "Faith", 1 } },
		Names = { "헌 로브", "기운 로브", "이끼 낀 로브", "서리 로브", "붉은 실 장삼", "신관의 토가", "별을 기운 옷" },
	},
	{
		Id = "Dice",
		Slot = "Charm",
		Lean = { { "Luck", 3 }, { "Agility", 1 } },
		Names = { "구멍 난 동전", "네 잎 조각", "개구리 뼈 주사위", "카지노의 은화", "금붕어 노리개", "전갈 꼬리 부적", "한 번 더 구르는 주사위" },
	},
	{
		Id = "Ring",
		Slot = "Charm",
		Lean = { { "Intellect", 2 }, { "Faith", 2 } },
		Names = { "실반지", "은반지", "진주 반지", "톱니 반지", "옥가락지", "화산 유리 반지", "여섯 빛 반지" },
	},
	{
		Id = "Fang",
		Slot = "Charm",
		Lean = { { "Strength", 2 }, { "Vitality", 2 } },
		Names = { "뼈 목걸이", "송곳니 목걸이", "악어 이빨 목걸이", "곰 발톱 목걸이", "호랑이 노리개", "청동 월계관", "거인의 이름표" },
	},
}

local byId: { [string]: ItemDefinitions.Item } = {}
local byRarity: { [string]: { ItemDefinitions.Item } } = {}
for _, line in lines do
	assert(#line.Names == #RARITIES, line.Id .. ": 등급마다 이름 하나")
	local total = 0
	for _, part in line.Lean do
		total += part[2]
	end
	for index, rarity in RARITIES do
		local budget = ItemCatalog.BUDGET[rarity]
		local bonus: { [string]: number } = {}
		local left = budget
		for _, part in line.Lean do
			local points = math.floor(budget * part[2] / total)
			bonus[part[1]] = points
			left -= points
		end
		bonus[line.Lean[1][1]] += left
		local item: ItemDefinitions.Item = {
			Id = line.Id .. "_" .. rarity,
			Name = line.Names[index],
			Slot = line.Slot,
			Rarity = rarity :: any,
			PrimaryStat = line.Lean[1][1],
			StatRequirement = if line.Slot == "Weapon" then (ItemDefinitions.GetRarity(rarity :: any) :: any).MaxStatRequirement else 0,
			BaseDamage = if line.Slot == "Weapon" then ItemCatalog.WEAPON_POWER[rarity] else 0,
			StatBonus = bonus :: any,
		}
		byId[item.Id] = item
		byRarity[rarity] = byRarity[rarity] or {}
		table.insert(byRarity[rarity], item)
	end
end

function ItemCatalog.Get(id: string): ItemDefinitions.Item?
	return byId[id]
end

function ItemCatalog.OfRarity(rarity: string): { ItemDefinitions.Item }
	return byRarity[rarity] or {}
end

return ItemCatalog
