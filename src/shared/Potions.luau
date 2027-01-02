--!strict
--[[
	Potions — 필드에서 쓰는 포션. 2027-01-02 사용자 "포션이나 여관에서 쉬게 하면 체력이 차게", 쓰러진 유닛은 "특별한 포션"으로만 일으킨다.
	저장(Slot.Potions) = { [포션 Id] = 남은 수 }. 없으면 FREE 만큼(얻는 경로가 아직 없어 공짜. 여관에서 쉬면 다시 찬다).
	이름·회복량·개수는 임시값이다 — 회복량은 탑의 쉼터(35%)·부활(25%)과 같게 두었다. 바꿀 곳은 아래 표 하나.
]]

local FieldHealth = require(script.Parent.FieldHealth)
local TowerRewardDefinitions = require(script.Parent.TowerRewardDefinitions)

local Potions = {}

export type Count = { [string]: number }

-- 빠른 칸 1 · 2 차례. Raise = 쓰러진 유닛에게만 쓴다
Potions.LIST = {
	{ Id = "Heal", Name = "회복 포션", Part = TowerRewardDefinitions.REST_HEAL, Raise = false },
	{ Id = "Revive", Name = "부활 포션", Part = TowerRewardDefinitions.REVIVE, Raise = true },
}
Potions.FREE = { Heal = 3, Revive = 1 } :: Count

function Potions.Clean(raw: any): Count
	local count = table.clone(Potions.FREE)
	for id in count do
		local left = if type(raw) == "table" then raw[id] else nil
		if type(left) == "number" and left >= 0 and left < 1000 then
			count[id] = math.floor(left)
		end
	end
	return count
end

-- 이 유닛에게 쓸 수 있나(화면과 서버가 같이 쓴다)
function Potions.Fits(potion: any, health: number, max: number): boolean
	if potion.Raise then
		return health <= 0
	end
	return health > 0 and health < max
end

-- 한 병 쓴다: count · hp 를 고치고 nil, 못 쓰면 까닭
function Potions.Use(count: Count, hp: FieldHealth.Hp, id: any, classId: string, max: number): string?
	for _, potion in Potions.LIST do
		if potion.Id == id then
			local health = FieldHealth.Of(hp, classId, max)
			if count[id] <= 0 then
				return potion.Name .. "이 없습니다."
			elseif not Potions.Fits(potion, health, max) then
				return if potion.Raise then "쓰러진 유닛에게만 쓸 수 있습니다." elseif health <= 0 then "쓰러진 유닛에게는 쓸 수 없습니다." else "체력이 가득합니다."
			end
			local after = health + math.ceil(max * potion.Part)
			hp[classId] = if after < max then after else nil
			count[id] -= 1
			return nil
		end
	end
	return "없는 포션입니다."
end

return Potions
