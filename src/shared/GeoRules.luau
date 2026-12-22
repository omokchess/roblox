--!strict
--[[
	GeoRules — 지열지대 규칙 중 Roblox 없이 계산되는 부분(2026-12-19). 서비스(Lava·MobSpot·Door)가 쓰고 tools/geo_rules_test.luau 가 검사한다.
	숫자만 받는다(파트·벡터는 서비스가 풀어서 준다).
]]

local GeoRules = {}

-- 파트 안쪽 좌표(lx, lz)가 sx × sz 네모 안인가(margin 만큼 넓혀서)
function GeoRules.InsideRect(lx: number, lz: number, sx: number, sz: number, margin: number?): boolean
	local m = margin or 0
	return math.abs(lx) <= sx / 2 + m and math.abs(lz) <= sz / 2 + m
end

-- 네모 바깥까지의 거리(안이면 0)
function GeoRules.RectDistance(lx: number, lz: number, sx: number, sz: number): number
	local dx = math.max(math.abs(lx) - sx / 2, 0)
	local dz = math.max(math.abs(lz) - sz / 2, 0)
	return math.sqrt(dx * dx + dz * dz)
end

-- 용암에 닿았나: 발이 수면 + 1 아래이고 용암 바닥보다 3 이상 아래는 아님(용암 밑 굴은 닿지 않는다)
function GeoRules.LavaTouch(inside: boolean, feetY: number, topY: number, bottomY: number): boolean
	return inside and feetY < topY + 1 and feetY > bottomY - 3
end

-- 용암이 깎은 뒤의 체력: 최대 체력의 drain 만큼 깎되 1 아래로는 안 내려간다(이미 1 이하면 그대로)
function GeoRules.LavaHealth(health: number, maxHealth: number, drain: number): number
	if health <= 1 then
		return health
	end
	return math.max(1, health - maxHealth * drain)
end

-- 안전한 자리인가: 바닥을 딛고, 딛은 것이 용암·움직이는 판이 아니고, 용암 네모에서 3 이상 떨어짐
function GeoRules.IsSafe(grounded: boolean, onHazard: boolean, lavaDistance: number): boolean
	return grounded and not onHazard and lavaDistance >= 3
end

-- 뿜는 중인가: on 초 뿜고 off 초 쉬기를 되풀이한다(phase 초 앞당김). 증기·간헐천·굳는 판이 함께 쓰는 시간표
function GeoRules.Blowing(now: number, on: number, off: number, phase: number): boolean
	return (now + phase) % (on + off) < on
end

-- 쉬는 시간이 끝났나(restUntil 이 없으면 쉬는 중이 아님)
function GeoRules.Ready(now: number, restUntil: number?): boolean
	return restUntil == nil or now >= restUntil
end

-- 몹 자리 닿음: 수평 range 안이고 높이 차 8 미만(필드 만남 몹과 같은 판정)
function GeoRules.Touches(dx: number, dy: number, dz: number, range: number): boolean
	return math.sqrt(dx * dx + dz * dz) <= range and math.abs(dy) < 8
end

-- 몹 자리가 그 사람에게 보이는가: 거리 안이고 쉬는 중이 아님
function GeoRules.SpotShown(distance: number, leash: number, now: number, restUntil: number?): boolean
	return distance <= leash and GeoRules.Ready(now, restUntil)
end

-- "SlimeAshen, SlimeFire" → { "SlimeAshen", "SlimeFire" }. 없는 적 Id 는 버린다
function GeoRules.ParseEnemies(text: any, isValid: (string) -> boolean): { string }
	local list = {}
	if type(text) ~= "string" then
		return list
	end
	for token in string.gmatch(text, "[^,]+") do
		local id = string.match(token, "^%s*(.-)%s*$") :: string
		if id ~= "" and isValid(id) then
			table.insert(list, id)
		end
	end
	return list
end

return GeoRules
