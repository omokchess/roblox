--!strict
--[[
	FieldHealth — 필드에서 이어지는 체력. 2027-01-02 사용자 "체력이 회복되지 않게", "포션이나 여관에서 쉬게 하면 체력이 차게".
	저장(Slot.Hp) = { [직업 Id] = 남은 체력 }. 없으면 가득, 0 = 쓰러짐(싸움에서 빠진다).
]]

local FieldHealth = {}

export type Hp = { [string]: number }

-- 저장본에서 말이 되는 값만
function FieldHealth.Clean(raw: any): Hp
	local hp: Hp = {}
	for id, left in if type(raw) == "table" then raw else {} do
		if type(id) == "string" and #id <= 64 and type(left) == "number" and left >= 0 and left < math.huge then
			hp[id] = left
		end
	end
	return hp
end

function FieldHealth.Of(hp: Hp, classId: string, max: number): number
	return math.min(hp[classId] or max, max)
end

-- 쓰러진 유닛이 있나(있는 동안은 편성 최소 인원을 안 따진다)
function FieldHealth.AnyDown(hp: Hp): boolean
	for _, left in hp do
		if left <= 0 then
			return true
		end
	end
	return false
end

-- 싸움에 나갈 유닛: 쓰러진 유닛은 빼고, 나머지는 남은 체력으로(편성 최소 인원은 따지지 않는다)
function FieldHealth.Ready(hp: Hp, members: { any }): { any }
	local ready = {}
	for _, member in members do
		local left = FieldHealth.Of(hp, member.ClassId, member.Health)
		if left > 0 then
			member.StartHealth = left
			table.insert(ready, member)
		end
	end
	return ready
end

-- 싸움이 끝난 뒤의 체력(units = GridBattle.State.Units). 안 나간 유닛은 그대로
function FieldHealth.After(hp: Hp, units: { [string]: any }): Hp
	local after = table.clone(hp)
	for _, unit in units do
		if unit.Side == "Ally" and unit.ClassId and not unit.Summon then
			local left = if unit.Alive then math.max(1, math.ceil(unit.Health)) else 0
			after[unit.ClassId] = if left >= unit.MaxHealth then nil else left
		end
	end
	return after
end

return FieldHealth
