--!strict
--[[
	TrialDefinitions — 탑의 시련(2026-12-22 사용자: "매 7층 클리어마다 '시련'을 선택하게, 고르면 탑 클리어 보상이 더 좋아지게").

	테마 보스를 잡을 때마다 셋 중 하나를 고르거나 그냥 간다. 고른 시련은 등반이 끝날 때까지 이어지고 겹친다(같은 것은 한 번만).
	별(Stars)이 쌓일수록 50층 전리품이 좋아진다 — TowerRewardDefinitions 의 STAR_LUCK · STARS_PER_CHEST.
	Values 의 열쇠를 읽는 곳: TowerRun.Encounter(적 쪽) · TowerRun 의 나머지(파티 쪽) · GridBattle(Shield · Anger).
	49층(남은 싸움이 50층 보스뿐)에서는 Final 만 나온다.
]]

export type Trial = {
	Id: string,
	Name: string,
	Description: string,
	Stars: number,
	Final: boolean?,
	Values: { [string]: number },
}

local LIST: { Trial } = {
	{ Id = "ThickHide", Name = "맷집", Description = "모든 적의 최대 체력 +25%.", Stars = 1, Final = true, Values = { Health = 0.25 } },
	{ Id = "SharpTeeth", Name = "벼려진 이빨", Description = "모든 적의 공격력 +25%.", Stars = 1, Final = true, Values = { Power = 0.25 } },
	{ Id = "HeavyCrown", Name = "왕관의 무게", Description = "보스의 최대 체력 +40%, 공격력 +20%.", Stars = 2, Final = true, Values = { BossHealth = 0.4, BossPower = 0.2 } },
	{ Id = "OneMore", Name = "무리", Description = "일반, 정예 전투에서 나오는 적의 수 +3.", Stars = 2, Values = { Extra = 3 } },
	{ Id = "Overlap", Name = "껍질", Description = "모든 적이 최대 체력의 20% 만큼 보호막을 얻음.", Stars = 1, Final = true, Values = { Shield = 0.2 } },
	{ Id = "Simmer", Name = "가속되는 분노", Description = "모든 적이 턴이 끝날 때마다 [가하는 피해량] +10%.", Stars = 2, Final = true, Values = { Anger = 0.1 } },
	{ Id = "Chosen", Name = "소수 정예", Description = "정예 적의 최대 체력 +40%, 공격력 +20%", Stars = 1, Values = { EliteHealth = 0.4, ElitePower = 0.2 } },
	{ Id = "LongStairs", Name = "너무 높은 계단", Description = "층을 오를 때마다 모든 유닛이 최대 체력의 3%만큼 피해를 받음.", Stars = 2, Values = { Climb = 0.03 } },
	{ Id = "ColdHearth", Name = "식은 화툿불", Description = "쉼터와 상점의 회복량 절반으로 감소함.", Stars = 1, Values = { Heal = 0.5 } },
	{ Id = "ThinPurse", Name = "얇은 지갑", Description = "프론 획득량 -50%.", Stars = 1, Values = { Coin = 0.5 } },
	{ Id = "ShallowSleep", Name = "얕은 잠", Description = "부활하는 유닛의 체력 회복량이 10%가 되고, 보스 처치시 얻는 체력 회복이 사라짐.", Stars = 1, Values = { Sleep = 1 } },
	{ Id = "BlindMirror", Name = "눈먼 거울", Description = "보상 리롤 불가.", Stars = 1, Values = { NoReroll = 1 } },
}

local byId: { [string]: Trial } = {}
for _, trial in LIST do
	byId[trial.Id] = trial
end

local TrialDefinitions = {}

function TrialDefinitions.All(): { Trial }
	return LIST
end

function TrialDefinitions.Get(id: string): Trial?
	return byId[id]
end

-- 고른 시련들의 값 합(없으면 0)
function TrialDefinitions.Sum(ids: { string }?, key: string): number
	local sum = 0
	for _, id in ids or {} do
		local trial = byId[id]
		sum += if trial then trial.Values[key] or 0 else 0
	end
	return sum
end

function TrialDefinitions.Stars(ids: { string }?): number
	local sum = 0
	for _, id in ids or {} do
		local trial = byId[id]
		sum += if trial then trial.Stars else 0
	end
	return sum
end

return TrialDefinitions
