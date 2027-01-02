--!strict
--[[
	PartyDefinitions — 파티 전투 규칙(순수 로직). 2026-11-08, 사양: 파티전투_사양.md.

	자료(역할군·스탯·예시 프리셋)는 PartyBalance.luau 가 가진다. 여기는 규칙만(2026-12-20 사용자: 코스트 한계 폐지):
	  HOMING_PER_TURN 매 턴 받는 유도 수(3, 이월 없음)
	  ActionOrder     행동 순서 — 행(y) 1순위(위 → 아래), 열(x) 2순위(화면 왼쪽 = 뒤열 x=6 → 앞열 x=1)
	  Validate        파티 구성 검사(주인공 말고 3명 이상 · 모두 4명까지 · 있는 직업 · 같은 직업 중복 · 칸 범위 · 칸 겹침)
	  Examples        예시 프리셋(PartyBalance.EXAMPLES)

	사용자(2026-11-08): "제일 위쪽 행에, 제일 왼쪽 열부터 차례대로 세자. 세는 순서는 행이 1순위, 열이 2순위."
	화면은 `[6][5][4][3][2][1] │ 적` 이라 제일 왼쪽 열 = x 가 큰 쪽(BattleArena.CellOffset 주석).
]]

local BattleGrid = require(script.Parent.BattleGrid)
local PartyBalance = require(script.Parent.PartyBalance)

local PartyDefinitions = {}

PartyDefinitions.HOMING_PER_TURN = 3
-- 2026-11-28 사용자: 파티는 4인, 주인공 유닛(플레이어가 직접 싸우는 캐릭터). 2026-12-19 사용자: 주인공 카드가 생길 때까지 주인공 없이도 편성.
-- 주인공이 있으면 첫 유닛("player" Id)이고, 없으면 목록 맨 앞 유닛이 그 자리다. 주인공 자리를 비워 두면 3명.
PartyDefinitions.PARTY_SIZE = 4
PartyDefinitions.MIN_UNITS = 3
PartyDefinitions.PROTAGONIST_ID = "Protagonist"

export type Member = { ClassId: string, X: number, Y: number }

function PartyDefinitions.Examples(): { PartyBalance.Preset }
	return PartyBalance.EXAMPLES
end

--[[
	필드 몹·보스 트리거처럼 편성 요청 없이 여는 전투가 쓸 파티(순수 함수).
	정해 둔 편성(last = {Units = ...})이 있으면 그대로, 없으면 예시 프리셋(주인공 포함 4인) 가운데 첫 번째의 복사본.
	canUse: 못 쓰는 직업이 든 편성은 건너뛴다(첫 예시의 청의 검사는 조건부라 일반 플레이어는 두 번째가 기본이 된다).
]]
function PartyDefinitions.FieldParty(last: any?, canUse: ((classId: string) -> boolean)?): { Units: { any } }
	local function usable(units: { any }): boolean
		for _, unit in units do
			if canUse and not canUse(unit.ClassId) then
				return false
			end
		end
		return #units > 0
	end
	if type(last) == "table" and type(last.Units) == "table" and usable(last.Units) then
		return last
	end
	local units = {}
	for _, preset in PartyBalance.EXAMPLES do
		if usable(preset.Units) then
			for _, unit in preset.Units do
				local copy = table.clone(unit)
				copy.Cards = table.clone(unit.Cards or {})
				table.insert(units, copy)
			end
			break
		end
	end
	return { Units = units }
end

--[[
	행동 순서. X·Y 를 가진 표(유닛·멤버)의 목록을 받아 새 목록으로 돌려준다(원본은 그대로).
	y 오름차순, 같은 y 에서는 x 내림차순. 칸이 같으면(있을 수 없지만) 원래 순서.
]]
function PartyDefinitions.ActionOrder<T>(units: { T }): { T }
	local indexed: { { Item: T, Index: number } } = {}
	for index, item in units do
		table.insert(indexed, { Item = item, Index = index })
	end
	table.sort(indexed, function(a, b)
		local ua: any, ub: any = a.Item, b.Item
		if ua.Y ~= ub.Y then
			return ua.Y < ub.Y
		end
		if ua.X ~= ub.X then
			return ua.X > ub.X
		end
		return a.Index < b.Index
	end)
	local sorted: { T } = {}
	for _, entry in indexed do
		table.insert(sorted, entry.Item)
	end
	return sorted
end

--[[
	파티 구성 검사. ok, 사유(한국어).
	short: 최소 인원을 따지지 않는다(필드에 쓰러진 유닛이 있는 동안, 2027-01-02 사용자 "죽은 경우엔 편성 수에 제한을 풀도록").
	막힌 칸 금지는 상태(GridBattle.PlaceUnit / NewParty)가 본다 — 여기는 구성만.
]]
function PartyDefinitions.Validate(units: { Member }, engineOnly: boolean?, short: boolean?): (boolean, string?)
	if #units == 0 then
		return false, "출전할 유닛이 없습니다."
	end
	-- engineOnly(전투 엔진 GridBattle.NewParty 가 씀): 인원 규칙은 건너뛴다 — 엔진은 유닛 몇 명이든 돌아야 하고, 이 규칙은 편성(패널·서버·프리셋)의 것
	if not engineOnly then
		local others = 0
		for _, unit in units do
			others += if unit.ClassId == PartyDefinitions.PROTAGONIST_ID then 0 else 1
		end
		if not short and others < PartyDefinitions.MIN_UNITS then
			return false, string.format("%d명의 유닛이 더 필요합니다.", PartyDefinitions.MIN_UNITS - others)
		end
		if #units > PartyDefinitions.PARTY_SIZE then
			return false, string.format("파티의 최대치는 %d명입니다. (현재 %d명.)", PartyDefinitions.PARTY_SIZE, #units)
		end
	end
	local seenClass: { [string]: boolean } = {}
	local seenCell: { [string]: boolean } = {}
	for _, unit in units do
		if not PartyBalance.ROLES[unit.ClassId] then
			return false, string.format("보유중인 유닛이 아닙니다. (%s).", tostring(unit.ClassId))
		end
		if seenClass[unit.ClassId] then
			return false, string.format("같은 유닛은 중복으로 배치할 수 없습니다. (%s).", unit.ClassId)
		end
		seenClass[unit.ClassId] = true
		if unit.X ~= math.floor(unit.X) or unit.Y ~= math.floor(unit.Y) or unit.X < 1 or unit.X > BattleGrid.DEFAULT_WIDTH or unit.Y < 1 or unit.Y > BattleGrid.DEFAULT_HEIGHT then
			return false, string.format("격자 밖의 칸입니다. (%s: %s, %s)", unit.ClassId, tostring(unit.X), tostring(unit.Y))
		end
		local key = unit.X .. "," .. unit.Y
		if seenCell[key] then
			return false, string.format("두 유닛이 같은 칸에 있습니다. (%s.)", key)
		end
		seenCell[key] = true
	end
	return true, nil
end

return PartyDefinitions
