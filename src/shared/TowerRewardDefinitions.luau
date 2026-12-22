--!strict
--[[
	TowerRewardDefinitions — 탑 로그라이크의 수(프론·리롤·상점·회복·전리품). 2026-12-18, 사양: 회사/탑_로그라이크_사양.md.

	리롤은 옛 규칙 그대로: 10 → 15 → 22.5(23) …, 층을 옮기면 처음 값으로.
	프리셋 슬롯 값(무료 3개, 하나 더 100로벅스)도 여기 있다.
]]

local T = {}

T.MAX_FLOOR = 50
T.FREE_PRESETS = 3
T.EXTRA_PRESET_ROBUX = 100

-- 이겼을 때 프론
T.COIN = { Battle = 30, Elite = 45, Boss = 60 } :: { [string]: number }
T.REROLL_BASE_COST = 10
T.REROLL_GROWTH = 1.5
-- 상점 값
T.PRICE = { Common = 40, Rare = 70, Relic = 100, Heal = 35 } :: { [string]: number }

-- 최대 체력 비율: 쉼터 회복 · 상점 회복 · 보스를 잡은 뒤 차는 최소 체력 · 쓰러진 유닛이 일어나는 체력
T.REST_HEAL = 0.35
T.SHOP_HEAL = 0.25
T.BOSS_FLOOR_HP = 0.5
T.REVIVE = 0.25

-- 전투 보상 카드가 희귀일 확률(테마를 지날 때마다 +)
T.RARE_CHANCE = 0.2
T.RARE_CHANCE_PER_ACT = 0.04

--[[
	전리품(50층 클리어): 상자 CHESTS 개, 상자마다 CHEST_SIZE 개 중 하나. 심연은 없다(최대 전설 — 사용자).
	무게 × LOOT_STEP ^ (등급 순번 × 운). 운 = 잡은 정예 수 + 상자 번호 - 1. 정예를 많이 잡고 뒤 상자일수록 높은 등급이 는다.
]]
T.CHESTS = 3
T.CHEST_SIZE = 3
T.LOOT_STEP = 1.05
-- 시련 별: 하나마다 운 +STAR_LUCK, STARS_PER_CHEST 개마다 상자 하나 더(2026-12-22)
T.STAR_LUCK = 1.5
T.STARS_PER_CHEST = 3
T.LOOT = { { "Rare", 40 }, { "Epic", 32 }, { "Unique", 17 }, { "Supreme", 8 }, { "Legendary", 3 } } :: { { any } }

function T.RawRerollCost(rerollCount: number): number
	return T.REROLL_BASE_COST * T.REROLL_GROWTH ^ math.max(rerollCount, 0)
end

-- 실제로 차감할 리롤 비용(반올림)
function T.RerollCost(rerollCount: number): number
	return math.round(T.RawRerollCost(rerollCount))
end

-- 전리품 등급 하나. roll = 0~1, luck 은 위 설명
function T.LootRarity(roll: number, luck: number): string
	local total = 0
	local weights = {}
	for index, entry in T.LOOT do
		weights[index] = entry[2] * T.LOOT_STEP ^ ((index - 1) * luck)
		total += weights[index]
	end
	local at = roll * total
	for index, entry in T.LOOT do
		at -= weights[index]
		if at < 0 then
			return entry[1]
		end
	end
	return T.LOOT[1][1]
end

function T.Chests(stars: number): number
	return T.CHESTS + stars // T.STARS_PER_CHEST
end

-- 그 등급이 나올 확률(화면 안내용)
function T.LootChance(rarity: string, luck: number): number
	local total, own = 0, 0
	for index, entry in T.LOOT do
		local weight = entry[2] * T.LOOT_STEP ^ ((index - 1) * luck)
		total += weight
		own += if entry[1] == rarity then weight else 0
	end
	return own / total
end

function T.PresetSlotPrice(ownedSlots: number): number
	return if ownedSlots < T.FREE_PRESETS then 0 else T.EXTRA_PRESET_ROBUX
end

return T
