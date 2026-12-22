--[[
	quasar_test.luau — 퀘이사 리워크(2026-12-21 사용자 원안, 회사/퀘이사_리워크_사양.md)가 글대로 도는지.  lune run tools/quasar_test.luau
	2026-12-22 사용자 Q2: 특이점도 붕괴 차징을 끊는다(차징 중 보너스는 받는다).
]]
local loadShared = require("./lune_env")
local BattleSkillEffects = loadShared("BattleSkillEffects")
local BattleStatus = loadShared("BattleStatus")
local ClassResources = loadShared("ClassResources")
local GridBattle = loadShared("GridBattle")
loadShared("AbilityCards/init").Register()
local R = ClassResources

local function check(ok: any, msg: string)
	if not ok then
		error("실패: " .. msg, 2)
	end
end
local function noCrit(): number
	return 0.99
end
local function member(classId: string, x: number, y: number): any
	return { ClassId = classId, X = x, Y = y, Cards = {}, Name = classId, Health = 5000, Power = 0, Stamina = 999 }
end
local function party(members: { any }, cells: { { number } }?): any
	local enemies = {}
	for index in cells or { { 1, 1 } } do
		enemies[index] = "Slime"
	end
	return GridBattle.NewParty(1, members, { Name = "퀘이사 시험", Enemies = enemies, Cells = cells or { { 1, 1 } }, HealthScale = 1000, PowerScale = 1 })
end
local function stacks(unit: any, id: string): number
	return BattleStatus.Stack(unit.Status, id)
end
-- 마지막 퀘이사 스킬 이벤트: 피해 합, 타격 수
local function lastHit(state: any, skillId: string): (number, number)
	for index = #state.Events, 1, -1 do
		local event = state.Events[index]
		if event.Kind == "Skill" and event.SkillId == skillId then
			local sum, parts = 0, 0
			for _, list in event.Hits do
				for _, hit in list do
					sum += hit.Damage
					parts = math.max(parts, #(hit.Parts or { 1 }))
				end
			end
			return sum, parts
		end
	end
	return 0, 0
end
local function cast(state: any, skillId: string)
	local me = GridBattle.Ally(state)
	me.Cooldowns = {}
	check(GridBattle.SetUnitSkill(state, me.Id, skillId), skillId .. " 을 고른다")
	GridBattle.BeginTurn(state)
	GridBattle.ResolveUnitSkill(state, me.Id, noCrit)
end
-- 질량·중력을 넣고 한 턴 넘겨 키트(TurnStart)가 질량 보정을 다시 걸게 한다
local function fresh(mass: number?, gravity: number?, keep: boolean?): (any, any)
	local state = party({ member("Quasar", 3, 1) })
	local me = GridBattle.Ally(state)
	me.Status.Stacks[R.MASS] = mass or 0
	me.Status.Stacks[R.GRAVITY] = gravity or 0
	if not keep then
		GridBattle.EndTurn(state)
	end
	return state, me
end

-- 질량: 1당 가하는 피해 +0.1% (특이점 질량 299 = 0단계라 다른 보너스 없음)
do
	local s0 = fresh(0)
	cast(s0, "Singularity")
	local base = lastHit(s0, "Singularity")
	local s1 = fresh(299)
	cast(s1, "Singularity")
	local boosted = lastHit(s1, "Singularity")
	check(base > 0 and math.abs(boosted / base - 1.299) < 0.06, string.format("질량 299 → 가하는 피해 ×1.299 (%d → %d)", base, boosted))
end

-- 중력: 매 턴 질량 100당 +1, 상한 = 질량 100당 1(최대 10) · 도발은 (중력 ÷ 2) 아래면 그 값으로
do
	local state, me = fresh(300, 0)
	check(stacks(me, R.GRAVITY) == 3, "질량 300 → 턴 시작 중력 3, 실제 " .. stacks(me, R.GRAVITY))
	GridBattle.EndTurn(state)
	check(stacks(me, R.GRAVITY) == 3, "중력 상한 = 질량 100당 1")
	local _, bigMe = fresh(1000, 0)
	check(stacks(bigMe, R.GRAVITY) == 10, "질량 1000 → 중력 10")
	check((bigMe.Taunt or 0) >= 5, "중력 10 → 도발 최소 5, 실제 " .. tostring(bigMe.Taunt))
end

-- 붕괴: 처음엔 차징만(피해·스테미나 없음), 1턴 차징 = 22 × 1.1 · 질량 +100 · 맞은 적 끌림
do
	local state, me = fresh(0)
	local foe = GridBattle.AliveEnemies(state)[1]
	local hp, stamina = foe.Health, me.Stamina
	cast(state, "Collapse")
	check(stacks(me, R.CHARGE) > 0 and foe.Health == hp and me.Stamina == stamina, "붕괴 첫 사용은 차징만, 스테미나 0")
	GridBattle.EndTurn(state)
	cast(state, "Collapse")
	local dealt = lastHit(state, "Collapse")
	check(stacks(me, R.CHARGE) == 0, "붕괴 발동 뒤 차징 끝")
	check(stacks(me, R.MASS) >= 100, "1턴 차징 붕괴 → 질량 +100, 실제 " .. stacks(me, R.MASS))
	check(dealt > 0 and BattleSkillEffects.HasPull(foe.Status), "붕괴에 맞은 적은 끌림")
end

-- 3턴 차징: 34 × 1.3 · 질량 +500
do
	local state, me = fresh(0)
	cast(state, "Collapse")
	GridBattle.EndTurn(state)
	GridBattle.EndTurn(state)
	GridBattle.EndTurn(state)
	cast(state, "Collapse")
	check(stacks(me, R.MASS) >= 500, "3턴 차징 붕괴 → 질량 +500, 실제 " .. stacks(me, R.MASS))
end

-- 차징 중 다른 스킬은 차징을 끊는다 · 특이점도 끊는다(Q2) · 특이점 2단계 차징 중 보너스(질량 +100, 중력 +2)는 받는다
do
	local state, me = fresh(0)
	cast(state, "Collapse")
	GridBattle.EndTurn(state)
	cast(state, "Infall")
	check(stacks(me, R.CHARGE) == 0, "차징 중 낙하 → 차징 끊김")
	local s2, me2 = fresh(650, 0)
	cast(s2, "Collapse")
	GridBattle.EndTurn(s2)
	local massBefore = stacks(me2, R.MASS)
	cast(s2, "Singularity")
	check(stacks(me2, R.CHARGE) == 0, "차징 중 특이점 → 차징 끊김(사용자 Q2)")
	check(stacks(me2, R.MASS) >= massBefore + 100, "질량 600+ 특이점을 차징 중에 쓰면 질량 +100")
	local plain, me3 = fresh(650, 0)
	cast(plain, "Singularity")
	check(stacks(me3, R.MASS) <= 650 + 1, "차징 중이 아니면 특이점 질량 보너스 없음")
end

-- 특이점: 질량 600 → 두 번, 900 → 세 번 타격 · 스테미나가 모자라면 체력으로
do
	local s2 = fresh(600)
	cast(s2, "Singularity")
	local _, two = lastHit(s2, "Singularity")
	check(two == 2, "질량 600 특이점 = 2타, 실제 " .. two)
	local s3 = fresh(900)
	cast(s3, "Singularity")
	local _, three = lastHit(s3, "Singularity")
	check(three == 3, "질량 900 특이점 = 3타, 실제 " .. three)
	local poor, me = fresh(0)
	me.Stamina = 0
	local hp = me.Health
	cast(poor, "Singularity")
	check(me.Health < hp, "스테미나 0 으로 특이점 → 모자란 만큼 체력")
end

-- 낙하: 질량·중력을 모두 소모
do
	local state, me = fresh(500, 4, true)
	cast(state, "Infall")
	check(stacks(me, R.MASS) == 0 and stacks(me, R.GRAVITY) == 0, "낙하는 질량·중력을 모두 태운다")
	local foe = GridBattle.AliveEnemies(state)[1]
	check(BattleSkillEffects.HasPull(foe.Status), "낙하에 맞은 적은 끌림")
end

-- 아득한 빛: 중력을 얻으면 적 전체에 (질량 ÷ 5) 고정 피해, 그걸로 죽지 않음
do
	local state = fresh(500, 0, true)
	local foe = GridBattle.AliveEnemies(state)[1]
	local hp = foe.Health
	GridBattle.EndTurn(state)
	check(hp - foe.Health >= 100, string.format("질량 500 · 중력 획득 → 적 전체 100 고정 피해 (%d)", hp - foe.Health))
	foe.Health = 5
	GridBattle.Ally(state).Status.Stacks[R.GRAVITY] = 0
	GridBattle.EndTurn(state)
	check(foe.Alive and foe.Health >= 1, "아득한 빛 고정 피해로는 죽지 않음")
end

print("PASS quasar_test")
