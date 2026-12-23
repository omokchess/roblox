--!strict
--[[
	GimmickState — 직업 기믹이 "켜진" 순간과 그때 얹는 힘(2026-12-22).
	사용자: "깡체급이 강한 애들이 게임을 씹어먹는다 … 기믹 발동중에 눈에 딱 봐도 강해보이도록 보이는 효과 … 실제로 수치 조정도 좀 하고."
	  · 켜짐 = Active (화면: client/GimmickAura 가 윤곽선·불티)
	  · 켜진 동안 스킬 [가하는 피해량] +BONUS (GridBattle 스킬 직전). 깡체급 직업·이미 센 조율자·플로리스트는 0(빛만).
	BONUS 는 class_sweep 으로 맞춘 값 — 바꾸면 다시 잰다.
]]
local ClassResources = require(script.Parent.ClassResources)
local R = ClassResources

type Stacks = { [string]: number }

local function n(s: Stacks, id: string): number
	return s[id] or 0
end

local function notes(s: Stacks): number
	local total = 0
	for _, id in R.NOTE_IDS do
		total += n(s, id)
	end
	return total
end

local RULES: { [string]: (Stacks) -> boolean } = {
	-- 칠성 7 또는 핵융합 반응
	Attuner = function(s)
		return n(s, R.FUSION) > 0 or n(s, R.STAR) >= 7
	end,
	-- flos 14 또는 만개
	Florist = function(s)
		return n(s, R.BLOOM) > 0 or n(s, R.FLOS) >= 14
	end,
	-- 음표가 박자표 상한까지 찼다(크레셴도 준비)
	Musician = function(s)
		return notes(s) >= ClassResources.NoteCap(math.max(1, n(s, R.METER)))
	end,
	-- 병 셋(중독 준비)
	Alchemist = function(s)
		return n(s, R.POISON_BOTTLE) + n(s, R.FIRE_BOTTLE) + n(s, R.OIL_BOTTLE) >= 3
	end,
	-- 질량 600(특이점 3구간 앞) 또는 붕괴 차징 1턴 넘김
	Quasar = function(s)
		return n(s, R.MASS) >= 600 or n(s, R.CHARGE) >= 2
	end,
	-- 공명 3
	Pulsar = function(s)
		return n(s, R.RESONATE) >= 3
	end,
	-- 마리오네트를 묶었다
	Puppeteer = function(s)
		return n(s, R.PUPPETEER) > 0
	end,
	-- 허물 벽 3
	WallBreaker = function(s)
		return n(s, R.RUIN) >= 3
	end,
	-- 벽 3
	WallMason = function(s)
		return n(s, R.WALL) >= 3
	end,
	-- 규율·혼돈 둘 다 10(난무 준비)
	Berserker = function(s)
		return n(s, R.DISCIPLINE) >= 10 and n(s, R.CHAOS) >= 10
	end,
}

local BONUS: { [string]: number } = {
	Alchemist = 0.35,
	Musician = 0.2,
	Quasar = 0.35,
	Puppeteer = 0.35,
	WallBreaker = 0.35,
	WallMason = 0.35,
	Berserker = 0.2,
}

local GimmickState = {}

function GimmickState.Active(classId: string?, stacks: Stacks?): boolean
	local rule = classId and RULES[classId]
	return rule ~= nil and rule(stacks or {})
end

-- 켜졌을 때 얹는 스킬 [가하는 피해량]. 꺼졌으면 0
function GimmickState.Bonus(classId: string?, stacks: Stacks?): number
	local bonus = classId and BONUS[classId] or 0
	return if bonus > 0 and GimmickState.Active(classId, stacks) then bonus else 0
end

return GimmickState
