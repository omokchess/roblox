--!strict
--[[
	ProgressionDefinitions — 체력, 스테미나/신앙심 자원.

	2026-12-18 사용자: "레벨업 시스템은 없앨거야." → 레벨·스탯 포인트를 뺐다. 유닛 능력 = 직업 고정 스탯(PartyBalance.STATS) + 장비(Gear).

	체력
	  직업 기본 체력(CharacterDefinitions.BattleHealth, 없으면 60) + 스탯(힘 1점당 1, 체력 1점당 4). 매 턴 최대 체력의 5% 회복.
	스테미나
	  기본 60. 매 턴 8 회복. 버프로 회복 효율을 높일 수 있다.
	  마법사 계열은 스테미나 대신 '신앙심'을 자원으로 쓴다(이름만 다르고 수치 규칙은 같다).
]]

local StatDefinitions = require(script.Parent.StatDefinitions)

-- 마법사 계열인지에 따라 자원 이름이 바뀐다.
export type ResourceKind = "Stamina" | "Faith"

local BASE_HEALTH = 60
local HEALTH_REGEN_RATIO = 0.05 -- 매 턴 최대 체력의 5%

local BASE_STAMINA = 60
local STAMINA_REGEN_FLAT = 8 -- 매 턴 8

local ProgressionDefinitions = {}

ProgressionDefinitions.BASE_HEALTH = BASE_HEALTH
ProgressionDefinitions.HEALTH_REGEN_RATIO = HEALTH_REGEN_RATIO
ProgressionDefinitions.BASE_STAMINA = BASE_STAMINA
ProgressionDefinitions.STAMINA_REGEN_FLAT = STAMINA_REGEN_FLAT

-- 스탯을 반영한 최대 체력. classHealth: 직업 기본 체력(없으면 60)
function ProgressionDefinitions.MaxHealthWithStats(block: StatDefinitions.StatBlock, classHealth: number?): number
	return (classHealth or BASE_HEALTH) + (StatDefinitions.Derive(block).MaxHealth or 0)
end

-- 매 턴 회복하는 체력량 (최대 체력의 5%).
function ProgressionDefinitions.HealthRegen(maxHealth: number): number
	return maxHealth * HEALTH_REGEN_RATIO
end

-- 최대 스테미나(= 신앙심)
function ProgressionDefinitions.MaxStamina(): number
	return BASE_STAMINA
end

--[[
	매 턴 회복하는 스테미나량.
	기본 8 고정이며, 버프 효율(0.2 = +20%)만 이 값을 늘린다.
]]
function ProgressionDefinitions.StaminaRegen(buffEfficiency: number?): number
	return STAMINA_REGEN_FLAT * (1 + (buffEfficiency or 0))
end

-- 마법사면 '신앙심', 아니면 '스테미나'.
function ProgressionDefinitions.ResourceKind(isPrayerUser: boolean): ResourceKind
	return if isPrayerUser then "Faith" else "Stamina"
end

function ProgressionDefinitions.ResourceName(kind: ResourceKind): string
	return if kind == "Faith" then "신앙심" else "스테미나"
end

return ProgressionDefinitions
