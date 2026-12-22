--!strict
--[[
	BattleSkillEffects — 스킬 하나하나가 **실제로 무엇을 하는지**.

	사양 출처: `유저 아이디어(직업).md` 각 직업의 `스킬` 항목, `상태이상.md`

	--------------------------------------------------------------------------
	왜 GridBattle 밖에 있나

	직업 9개 × 스킬 3개 + 강화 스킬이라 효과가 서른 개 가까이 된다. 이걸 전부
	`GridBattle.ResolveSkill` 안에 if로 넣으면 그 함수가 혼자 수백 줄이 되고,
	격자 규칙과 직업 규칙이 한 덩어리로 엉킨다.

	그래서 **스킬 Id → 효과 함수** 표로 뺐다. `GridBattle`은 표를 찾아 부르기만 한다.
	순환 참조를 피하려고 GridBattle을 require하지 않고, 필요한 것만 `Context`로 받는다.

	--------------------------------------------------------------------------
	호출 순서

	  1. `Before(ctx)` — 피해 계산 **전**. 자원을 쓰고 **피해 배율**을 돌려준다.
	     (예: 크레셴도는 음표 1개당 +3%)
	  2. GridBattle이 피해를 넣는다.
	  3. `After(ctx)` — 피해 계산 **후**. 자원을 얻고 상태이상을 건다.
	     (예: 벨로체는 4분음표 2개를 얻고 보호막 4를 준다)

	자원을 쓰고 나서 그 양으로 배율을 정하는 스킬이 많아(특이점·알 포르테·허물다)
	`Before`가 소모까지 맡는다.

	--------------------------------------------------------------------------
	"아군 전체" = `ctx.Allies`(살아 있는 아군 모두, 솔로면 하나). 2026-12-20 까지 파티에서도 자신 하나만 넘어와
	브릴란테·축성·벨로체 보호막·결투 신청·연계·자기장이 자신에게만 걸렸다.
]]

local BattleStatus = require(script.Parent.BattleStatus)
local ClassResources = require(script.Parent.ClassResources)
local EnemyDefinitions = require(script.Parent.EnemyDefinitions)
local GroggyGauge = require(script.Parent.GroggyGauge)

local R = ClassResources

--[[
	효과 함수가 받는 것.

	GridBattle의 타입을 직접 쓰지 않고 any로 받는다 — 그러면 이 모듈이 GridBattle을
	require하지 않아도 되고, 순환 참조가 생기지 않는다.
]]
export type Context = {
	-- [자기장] 반격으로 나가는 수렴인가(자원을 쓰지 않는 첫 발) · 차징 중 피격으로 나가는 낙하인가
	Counter: boolean?,
	-- 퀘이사: 붕괴가 정한 단계(0 = 차징을 막 시작) · 특이점이 정한 질량 구간(0~3)
	Stage: number?,
	Tier: number?,
	-- 수렴: 첫 발이 거는 [감극] 수(Before 가 정한다)
	FirstDepolar: number?,
	-- 시전자 (아군)
	Ally: any,
	-- 시전자의 상태이상 그릇
	Status: BattleStatus.State,
	-- 이번에 실제로 맞은 유닛들
	Targets: { any },
	-- 살아 있는 아군 전체. 솔로에서는 Ally 하나뿐이다.
	Allies: { any },
	-- 등급 ("Success" | "Partial" | "Fail"). 파티 전투엔 QTE 가 없어 아군 공격은 늘 Success(배율 ×1.0) — 효과가 조건으로 쓰지 않는다
	Grade: string,
	-- 결정적 난수. 같은 씨앗이면 같은 결과가 나와야 하므로 반드시 이걸 쓴다.
	Rng: () -> number,
	-- 유닛의 상태이상 그릇을 꺼낸다.
	StatusOf: (unit: any) -> BattleStatus.State,
	-- 피해를 넣는다. 죽지 않는 피해는 canKill=false.
	-- attr: 이 타격의 속성(추가타는 원래 스킬의 `Attr` 를 그대로 넘긴다). 없으면 꼬리표 없는 피해(지속 피해처럼)
	Damage: (unit: any, amount: number, element: BattleStatus.Element, canKill: boolean, ignore: number?, attr: string?) -> number,
	-- 회복시킨다.
	Heal: (unit: any, amount: number) -> number,
	-- 스테미나를 채운다. 실제로 채워진 양을 돌려준다(명상).
	RestoreStamina: (amount: number) -> number,
	-- 로그 한 줄.
	Log: (message: string) -> (),
	-- 적을 시전자 쪽으로 끌어당긴다(퀘이사 붕괴).
	PullEnemies: (columns: number) -> number,
	-- 직업 규칙대로 자원을 준다(카드가 늘린 상한까지). 실제로 얹힌 양
	Gain: (id: string, amount: number) -> number,
	-- 카드 규칙 질의(CardEffects.Query)
	Query: (key: string, base: number) -> number,
	-- 피해 계산 뒤(After)에만: 이번 스킬이 준 피해 합계와 맞힌 횟수
	TotalDealt: number?,
	HitCount: number?,
	-- 살아 있는 적 전부
	Enemies: (() -> { any })?,
	-- 지금 턴 번호(메라크 "이전 턴에 메그레즈", 집중력 지속)
	Turn: number?,
	-- 결투사 강제 결투 응수: 이 적들이 앞 열부터 차례로 스킬 1 을 쓴다. 적마다 받은 피해를 돌려준다
	ForceAttacks: ((units: { any }) -> { { Enemy: any, Taken: number } })?,
	-- 메인 대상(맞은 적 중 가장 앞·내 줄에 가까운 적). 맞은 적이 없으면 nil
	Main: any?,
	-- 피해 계산 뒤(After)에만: 적 Id → 이번 스킬이 그 적에게 넣은 피해 합
	Dealt: { [string]: number }?,
	-- 속성 연계 표식을 건다(BattleStatus.MARKS). 이미 걸려 있었는지. 훅 `MarkApplied` 를 쏜다
	Mark: (unit: any, id: string) -> boolean,
	-- 퍼펫티어 전용 도구 묶음(GridBattle.PuppeteerTools). 퍼펫티어가 아니면 nil
	Puppeteer: any?,
}

export type Effect = {
	-- 피해 계산 전. 배율을 돌려준다(1이면 보정 없음).
	Before: ((Context) -> number)?,
	-- 맞는 대상마다 더하는 [가하는 피해량](낙인 스택당 등). GridBattle 이 hitInfo.Bonus 에 더한다
	TargetBonus: ((Context, any) -> number)?,
	-- 타격 하나가 끝날 때마다(대상, 모션 안에서 몇 번째 타격, 몇 번째 모션) — 연타 사이에 상태이상을 쌓아 다음 타격의 TargetBonus 가 보게
	EachHit: ((Context, any, number, number) -> ())?,
	-- 피해 계산 후.
	After: ((Context) -> ())?,
}

local BattleSkillEffects = {}

--=== 공용 도우미 ===--

-- 음표 총 개수. 종류가 셋이지만 한 곳에 모인 것으로 센다(md의 `!!` 주석).
local function totalNotes(status: BattleStatus.State): number
	local total = 0
	for _, id in R.NOTE_IDS do
		total += BattleStatus.Stack(status, id)
	end
	return total
end

-- 음표를 종류 상관없이 전부 비운다. 소모한 총량을 돌려준다.
local function spendAllNotes(status: BattleStatus.State): number
	local spent = 0
	for _, id in R.NOTE_IDS do
		spent += BattleStatus.SpendAll(status, id)
	end
	return spent
end


--=== 음악가 ===--

local musicianEffects: { [string]: Effect } = {
	-- 벨로체: 음표 1개당 피해 +2.5%. 사용 후 4분음표 2개, 자신과 무작위 아군에게 보호막 4.
	Veloce = {
		Before = function(ctx)
			return 1 + totalNotes(ctx.Status) * 0.025
		end,
		After = function(ctx)
			local gained = ctx.Gain(R.QUARTER, 2 + ctx.Query("NoteGainBonus", 0))
			-- "자신과 무작위 아군" — 솔로면 자기 하나. 보호막 양은 카드(송진)가 바꾼다.
			local shield = math.floor(ctx.Query("VeloceShield", 4))
			BattleStatus.AddShield(ctx.Status, shield)
			local others = {}
			for _, ally in ctx.Allies do
				if ally ~= ctx.Ally then
					table.insert(others, ally)
				end
			end
			if #others > 0 then
				BattleStatus.AddShield(ctx.StatusOf(others[math.floor(ctx.Rng() * #others) + 1]), shield)
			end
			ctx.Log(string.format("4분음표 +%d · 보호막 +%d", gained, shield))
		end,
	},

	--[[
		브릴란테: 아군 전체에게 음표 수만큼 [브릴란테].
		브릴란테 = 치명타 확률·피해량 +(1.5 × 값)%.
	]]
	Brillante = {
		After = function(ctx)
			--[[
				카드가 바꾸는 것
				  BuffScale        버프 배율(반주자·협주자 ×1.5, 긴 호흡이 턴마다 +)
				  BrillanteTurns   지속(기본 3, 지속음 +)
				  ChorusSelfOnly   1 이면 자신에게만(협주자)
				  BrillanteCrit    받은 아군 치명 확률 +(데스캉트)
			]]
			local notes = totalNotes(ctx.Status)
			local scale = ctx.Query("BuffScale", 1)
			local turns = math.max(1, math.floor(ctx.Query("BrillanteTurns", 3)))
			local bonus = notes * 0.015 * scale
			local extraCrit = ctx.Query("BrillanteCrit", 0)
			local targets = if ctx.Query("ChorusSelfOnly", 0) >= 1 then { ctx.Ally } else ctx.Allies
			for _, ally in targets do
				local status = ctx.StatusOf(ally)
				BattleStatus.RemoveBySource(status, "브릴란테")
				BattleStatus.SpendAll(status, R.BRILLANTE)
				BattleStatus.AddStack(status, R.BRILLANTE, notes)
				BattleStatus.AddModifier(status, "CritChance", bonus + extraCrit, turns, "브릴란테")
				BattleStatus.AddModifier(status, "CritDamage", bonus, turns, "브릴란테")
			end
			local gained = ctx.Gain(R.EIGHTH, 2 + ctx.Query("NoteGainBonus", 0))
			ctx.Log(
				string.format("브릴란테 %d (치명타 +%.1f%%, %d턴) · 8분음표 +%d", notes, bonus * 100, turns, gained)
			)
		end,
	},

	--[[
		크레셴도: 음표 1개당 피해 +3%.
		음표가 최대치면 **전부 초기화**하고 개당 +4%, 사용 후 박자표 +1.
		16개 이상이면 알 포르테로 강화된다(개당 +7%, 전부 소모).
	]]
	Crescendo = {
		Before = function(ctx)
			local status = ctx.Status
			local notes = totalNotes(status)
			local meter = math.max(1, BattleStatus.Stack(status, R.METER))
			local cap = ClassResources.NoteCap(meter) + ctx.Query("NoteCapBonus", 0)

			if notes >= cap and notes > 0 then
				local spent = spendAllNotes(status)
				ctx.Gain(R.METER, 1)
				ctx.Log(
					string.format(
						"음표 %d 초기화 — 박자표 %d (개당 +4%%)",
						spent,
						BattleStatus.Stack(status, R.METER)
					)
				)
				return 1 + spent * 0.04
			end

			return 1 + notes * 0.03
		end,
		After = function(ctx)
			local gained = ctx.Gain(R.SIXTEENTH, 1 + ctx.Query("NoteGainBonus", 0))
			if gained > 0 then
				ctx.Log(string.format("16분음표 +%d", gained))
			end
		end,
	},

	--[[
		크레셴도 알 포르테 (강화). 음표 16개 이상에서 크레셴도를 대신한다.
		모든 음표를 소모하고, 소모한 음표 1개당 피해 +7%.
	]]
	CrescendoAlForte = {
		Before = function(ctx)
			local spent = spendAllNotes(ctx.Status)
			ctx.Log(string.format("크레셴도 알 포르테 — 음표 %d 소모 (개당 +7%%)", spent))
			return 1 + spent * 0.13 -- 2026-10-04 리워크: 음표 1개당 7% → 13%
		end,
		After = function(ctx)
			--[[
				md: "사용 후 자신이 가지고 있던 음표 개수 종류당 -4한 만큼의 버프를
				2턴 간 얻는다. (4이하인 경우 1로 보정됨.)"
				종류는 셋뿐이므로 보정이 거의 항상 걸린다 — 최소 1로 둔다.
			]]
			BattleStatus.AddModifier(ctx.Status, "DamageDealt", 0.01, 2, "알 포르테")
		end,
	},
}

--=== 결투사 ===--

--[[
	태세를 바꾼다. **스택만 뒤집는다** — 태세의 보정값(받는 피해·피해·치명·자동 패링)은 결투사 키트
	(`CardEffects/Duelist` 의 Duelist_Kit)가 집중·카드(철벽·광검·양날·자세 낮추기…)를 보고 다시 건다.
	  공격 태세: 받는 피해 +15%, 피해 +(20 + 집중×2)%, 치명 확률 +15%, 치명 피해 +(치명 확률÷2, 최대 40%), 모든 타격 출혈 1
	  방어 태세: 받는 피해 −(15 + 집중×1.25)%, 피해 −(55 − 집중×2.5)%, (집중×5)% 자동 패링(궁극기·패링 불가에도)
]]
function BattleSkillEffects.SetStance(status: BattleStatus.State, attack: boolean)
	BattleStatus.SpendAll(status, R.STANCE_ATTACK)
	if attack then
		BattleStatus.AddStack(status, R.STANCE_ATTACK, 1, 1)
	end
end

local function applyStance(ctx: Context, attack: boolean): ()
	BattleSkillEffects.SetStance(ctx.Status, attack)
	ctx.Log(if attack then "공격 태세" else "방어 태세")
end

-- [도발] 상한(GridBattle.TAUNT_MAX 와 같은 값 — 이 모듈은 GridBattle 을 부르지 않는다)
local TAUNT_CAP = 20

--[[
	결투 신청(방어 태세 1번): [도발] 5. 지정 대상(가장 앞의 적)은 ([도발]×1)턴 동안 받는 피해 +([도발]×2)%.
	모든 아군에게 보호막 (최대 체력÷20, 최대 10). 받는 피해량이 1% 이상인 아군은 (최대 체력÷30, 최대 7)을 더 받고 3턴 동안 받는 피해 −30%.
	얻은 보호막 양은 [결투 보호막]에 적어 둔다 — 키트가 공격 태세가 될 때 그만큼 지운다.
]]
local function duelChallenge(ctx: Context, targets: { any }): ()
	local ally = ctx.Ally
	ally.Taunt = math.min(TAUNT_CAP, (ally.Taunt or 0) + 5)
	local taunt = ally.Taunt
	for _, target in targets do
		BattleStatus.AddModifier(ctx.StatusOf(target), "DamageTaken", taunt * 0.02, math.max(1, taunt), "결투 신청")
	end
	for _, member in ctx.Allies do
		local status = ctx.StatusOf(member)
		local granted = math.min(10, math.floor(member.MaxHealth / 20))
		if BattleStatus.Total(status, "DamageTaken") >= 0.01 then
			granted += math.min(7, math.floor(member.MaxHealth / 30))
			BattleStatus.AddModifier(status, "DamageTaken", -0.3, 3, "결투 신청")
		end
		BattleStatus.AddShield(status, granted)
		BattleStatus.AddStack(status, R.DUEL_SHIELD, granted)
	end
	ctx.Log(string.format("결투 신청 — 도발 %d · 대상 받는 피해 +%d%% (%d턴)", taunt, taunt * 2, taunt))
end

local duelistEffects: { [string]: Effect } = {
	--[[
		앞뒤관통(공격 태세 1번): [집중] 1당 이 스킬의 [가하는 피해량] +2.5%. 사용 후 [집중] 1.
	]]
	FrontBackPierce = {
		Before = function(ctx)
			local focus = BattleStatus.Stack(ctx.Status, R.FOCUS)
			BattleStatus.AddModifier(ctx.Status, "DamageDealt", focus * 0.025, 1, "앞뒤관통")
			return 1
		end,
		After = function(ctx)
			ctx.Gain(R.FOCUS, 1)
			ctx.Log(string.format("집중 %d", BattleStatus.Stack(ctx.Status, R.FOCUS)))
		end,
	},

	--[[
		찔러찔러또찔러(공격 태세 2번): 적중 시 [출혈] 2, 사용 시 [집중] 2.
		[출혈]을 가진 적에게 +20% 는 키트(BeforeSkill·BeforeHit — 스킬 시작 때 [출혈]이 있던 적만)가 한다.
	]]
	TripleThrust = {
		After = function(ctx)
			for _, target in ctx.Targets do
				BattleStatus.AddBleed(ctx.StatusOf(target), 2)
			end
			ctx.Gain(R.FOCUS, 2)
			ctx.Log(string.format("출혈 2 부여 · 집중 %d", BattleStatus.Stack(ctx.Status, R.FOCUS)))
		end,
	},

	--[[
		신경을 곤두세우고 깊은 호흡을 들여(공용 3번).

		3턴 동안 받는 회복량 +30%, 받는 버프 효율 +30%, 받는 피해량 +10%, 가하는 피해량 +20%.
		[집중] 4 (쓰기 전에 3 이상이면 1 더). 다음 턴에 이 슬롯 옆에 **연계 스킬**이 열린다.
	]]
	DeepBreath = {
		After = function(ctx)
			local status = ctx.Status
			local before = BattleStatus.Stack(status, R.FOCUS)
			BattleStatus.AddModifier(status, "HealTaken", 0.3, 3, "깊은 호흡")
			BattleStatus.AddModifier(status, "BuffTaken", 0.3, 3, "깊은 호흡")
			BattleStatus.AddModifier(status, "DamageTaken", 0.1, 3, "깊은 호흡")
			BattleStatus.AddModifier(status, "DamageDealt", 0.2, 3, "깊은 호흡")
			ctx.Gain(R.FOCUS, if before >= 3 then 5 else 4)
			BattleStatus.AddStack(status, R.READY, 1, 1)
			ctx.Log(string.format("깊은 호흡 — 집중 %d, 다음 턴 연계 가능", BattleStatus.Stack(status, R.FOCUS)))
		end,
	},

	--[[
		연계: 마지막까지 빛나는 점을 향해 검 끝을 쏘아라.

		이 스킬의 치명 확률 +20%, [집중] 1당 [가하는 피해량] +5%·치명 피해량 +5%([집중]은 쓰지 않는다). 적중 시 [출혈] 4.
		3턴 동안 아군 패링 확률 +20% · 받는 피해 −20%(2026-11-08 QTE 삭제 — 옛 패링 실패 1개 봐주기를 확률로). **태세 변경**, 바뀐 태세에 따라
		  방어: 2턴 받는 피해 −20% · 가하는 피해 −20% · 패링 확률 +20%, 방어 태세인 동안 치명 피해를 한 번 체력 10으로 버틴다([마지막 버팀])
		  공격: 2턴 받는 피해 +20% · 가하는 피해 +20% · 받는 버프 효율 +30%, [집중] 5
	]]
	PointBlank = {
		Before = function(ctx)
			local focus = BattleStatus.Stack(ctx.Status, R.FOCUS)
			BattleStatus.AddModifier(ctx.Status, "CritChance", 0.2, 1, "연계")
			BattleStatus.AddModifier(ctx.Status, "CritDamage", focus * 0.05, 1, "연계")
			BattleStatus.AddModifier(ctx.Status, "DamageDealt", focus * 0.05, 1, "연계")
			ctx.Log(string.format("집중 %d — 피해 +%d%% · 치명타 피해 +%d%%", focus, focus * 5, focus * 5))
			return 1
		end,
		After = function(ctx)
			local status = ctx.Status
			BattleStatus.SpendStack(status, R.READY, 1)
			-- QTE 가 없는 전투(결투사 키트가 PartyParry 로 알린다)는 패링 확률, QTE 가 있는 솔로는 옛 '패링 실수 봐주기'
			local noQte = ctx.Query("PartyParry", 0) >= 1
			for _, ally in ctx.Allies do
				local allyStatus = ctx.StatusOf(ally)
				BattleStatus.AddModifier(allyStatus, if noQte then "AutoParry" else "ParryForgive", if noQte then 0.2 else 1, 3, "연계")
				BattleStatus.AddModifier(allyStatus, "DamageTaken", -0.2, 3, "연계")
			end
			for _, target in ctx.Targets do
				BattleStatus.AddBleed(ctx.StatusOf(target), 4)
			end
			-- 태세를 뒤집는다.
			local toAttack = BattleStatus.Stack(status, R.STANCE_ATTACK) <= 0
			applyStance(ctx, toAttack)
			if toAttack then
				BattleStatus.AddModifier(status, "DamageTaken", 0.2, 2, "연계 여파")
				BattleStatus.AddModifier(status, "DamageDealt", 0.2, 2, "연계 여파")
				BattleStatus.AddModifier(status, "BuffTaken", 0.3, 2, "연계 여파")
				ctx.Gain(R.FOCUS, 5)
			else
				BattleStatus.AddModifier(status, "DamageTaken", -0.2, 2, "연계 여파")
				BattleStatus.AddModifier(status, "DamageDealt", -0.2, 2, "연계 여파")
				BattleStatus.AddModifier(status, if noQte then "AutoParry" else "ParryForgive", if noQte then 0.2 else 1, 2, "연계 여파")
				BattleStatus.AddStack(status, R.LAST_STAND, 1, 1)
			end
		end,
	},

	--[[
		결투 신청(방어 태세 1번) — duelChallenge 위.
	]]
	DuelChallenge = {
		After = function(ctx)
			duelChallenge(ctx, ctx.Targets)
		end,
	},

	--[[
		강제 결투 응수(방어 태세 2번): [도발] 5. 같은 행의 적이 앞 열부터 차례로 스킬 1을 강제로 쓴다(엔진이 ForceAttacks 로).
		맞은 적마다: 받은 피해×2% 만큼 그로기(최대 40%) · ([도발]×2)% 받는 피해 증가 · 3턴 가하는 피해 −30% · 3턴 피해 증가 무효.
		적에게 [출혈]이 있거나 받는 피해량이 30% 이상이면 결투 신청을 추가로 쓴다. 다음 턴 받는 피해 −20%(DUEL_NEXT → 키트가 다음 턴 시작에 건다).
	]]
	ForcedDuel = {
		After = function(ctx)
			local ally = ctx.Ally
			ally.Taunt = math.min(TAUNT_CAP, (ally.Taunt or 0) + 5)
			local results = if ctx.ForceAttacks then ctx.ForceAttacks(ctx.Targets) else {}
			local met: { any } = {}
			for _, result in results do
				local enemy = result.Enemy
				if not enemy.Alive then
					continue
				end
				GroggyGauge.Add(enemy.Groggy, GroggyGauge.MAX * math.min(0.4, result.Taken * 0.02))
				BattleStatus.AddModifier(enemy.Status, "DamageTaken", ally.Taunt * 0.02, 3, "강제 결투 응수")
				BattleStatus.AddModifier(enemy.Status, "DamageDealt", -0.3, 3, "강제 결투 응수")
				BattleStatus.AddModifier(enemy.Status, "BoostNull", 1, 3, "강제 결투 응수")
				if enemy.Status.Bleed > 0 or BattleStatus.Total(enemy.Status, "DamageTaken") >= 0.3 then
					table.insert(met, enemy)
				end
			end
			ctx.Log(string.format("강제 결투 응수 — 적 %d기 응수 · 도발 %d", #results, ally.Taunt))
			if #met > 0 then
				duelChallenge(ctx, { met[1] })
			end
			BattleStatus.AddStack(ctx.Status, R.DUEL_NEXT, 1, 1)
		end,
	},
}

--=== 퀘이사 ===--

--[[
	퀘이사 리워크(2026-12-21 사용자 원안, 회사/퀘이사_리워크_사양.md).
	[끌림] (`Keywords` Pull): 적에게. 최대 1스택, 3턴. [중력]을 가진 아군에게 맞을 때 받는 피해 +15%(GridBattle.ResolveSkill 이 TakenBonus 로 넣는다),
	턴이 끝나면 한 칸 끌려온다(퀘이사 키트 TurnEnd). 스택은 "걸려 있다" 표시이고, 지속은 값 0 인 보정값(출처 "끌림")이 센다 —
	보정이 끝나면 GridBattle.EndTurn 이 스택도 비운다.
	[중력]·[질량]·[방어관통]은 퀘이사 자신의 것이다 — 규칙은 `CardEffects/Quasar`(키트·패시브)와 GridBattle(피해 줄이기·방어관통)이 한다.
]]
BattleSkillEffects.PULL_TURNS = 3
BattleSkillEffects.PULL_TAKEN = 0.15

function BattleSkillEffects.ApplyPull(status: BattleStatus.State, turns: number)
	BattleStatus.SpendAll(status, R.PULL)
	BattleStatus.AddStack(status, R.PULL, 1, 1)
	BattleStatus.RemoveBySource(status, "끌림")
	BattleStatus.AddModifier(status, "DamageTaken", 0, turns, "끌림")
end

function BattleSkillEffects.HasPull(status: BattleStatus.State): boolean
	return BattleStatus.Stack(status, R.PULL) > 0
end

local COLLAPSE_BONUS = { 0.1, 0.15, 0.3 } -- 차징 1·2·3턴: 이 스킬의 피해량 +
local COLLAPSE_MASS = { 100, 350, 500 } -- 사용 뒤 [질량] +
local SINGULARITY_PULL = { 0.15, 0.25, 0.35 } -- 질량 300·600·900 이상: [끌림] 대상에게 가하는 피해량 +
local SINGULARITY_MASS = { [2] = 100, [3] = 300 } -- 붕괴 차징 중에 쓰면 [질량] +
local SINGULARITY_GRAVITY = { [2] = 2, [3] = 3 } -- 〃 [중력] +

local function pullTargets(ctx: Context)
	local turns = math.floor(ctx.Query("PullTurns", BattleSkillEffects.PULL_TURNS))
	for _, target in ctx.Targets do
		if target.Alive then
			BattleSkillEffects.ApplyPull(ctx.StatusOf(target), turns)
		end
	end
end

local quasarEffects: { [string]: Effect } = {
	--[[
		붕괴: 차징 중이 아니면 차징을 시작한다(피해 없음, 스테미나 0). 차징은 턴마다 1씩 차오른다(최대 3턴 — 키트).
		차징한 뒤 다시 쓰면 발동 — 차징 스택 s 에서 단계 = s − 1(1~3). 피해·범위·스테미나는 단계 표(BattleSkills StageDamage 등)가 정하고,
		여기서는 그 단계의 피해 +10%·15%·30% 와 사용 뒤 [질량]·[끌림]을 낸다. 차징 중 피격 반응은 GridBattle.quasarStruck.
	]]
	Collapse = {
		Before = function(ctx)
			local charge = BattleStatus.Stack(ctx.Status, R.CHARGE)
			if charge <= 0 then
				BattleStatus.AddStack(ctx.Status, R.CHARGE, 1, math.floor(ctx.Query("ChargeCap", 4)))
				ctx.Stage = 0
				ctx.Log("붕괴 차징 시작")
				return 0
			end
			local stage = math.clamp(charge - 1, 1, 3)
			BattleStatus.SpendAll(ctx.Status, R.CHARGE)
			ctx.Stage = stage
			ctx.Log(string.format("붕괴 발동 — 차징 %d턴 (피해 +%d%%)", stage, math.floor(COLLAPSE_BONUS[stage] * 100 + 0.5)))
			return 1 + COLLAPSE_BONUS[stage] + ctx.Query("CollapseBonus", 0)
		end,
		After = function(ctx)
			local stage = ctx.Stage or 0
			if stage <= 0 then
				return
			end
			-- CollapseMassScale: 카드가 붕괴 질량을 깎는다(사건의 지평선 0 · 광속 붕괴 0.5)
			ctx.Gain(R.MASS, COLLAPSE_MASS[stage] * ctx.Query("CollapseMassScale", 1) + ctx.Query("CollapseMass", 0))
			pullTargets(ctx)
			ctx.Log(string.format("질량 %d", BattleStatus.Stack(ctx.Status, R.MASS)))
		end,
	},

	--[[
		특이점: [질량]을 소모하지 않는다. 단계(범위·타수·피해·스테미나)는 질량 구간이 정한다(BattleSkills).
		질량 300 이상이면 [가하는 피해량] +(중력)%(600 이상은 ×2), [끌림] 대상에게 +15·25·35%.
		붕괴 차징 중에 쓰면 600 이상은 [질량] +100·[중력] +2, 900 이상은 +300·+3 — [중력]이 상한이면 3턴 동안 상한을 뚫고 [가하는 피해량] +(중력 × 3)%(최대 25%).
	]]
	Singularity = {
		Before = function(ctx)
			local mass = BattleStatus.Stack(ctx.Status, R.MASS)
			local gravity = BattleStatus.Stack(ctx.Status, R.GRAVITY)
			local tier = if mass >= 900 then 3 elseif mass >= 600 then 2 elseif mass >= 300 then 1 else 0
			tier = math.min(3, math.max(tier, math.floor(ctx.Query("SingularityTier", 0))))
			ctx.Tier = tier
			local bonus = if tier >= 2 then gravity * 2 elseif tier >= 1 then gravity else 0
			ctx.Log(string.format("특이점 — 질량 %d · 중력 %d (피해 +%d%%)", mass, gravity, bonus))
			return 1 + bonus / 100
		end,
		TargetBonus = function(ctx, target)
			local tier = ctx.Tier or 0
			if tier >= 1 and BattleSkillEffects.HasPull(ctx.StatusOf(target)) then
				return SINGULARITY_PULL[tier] + ctx.Query("SingularityPullBonus", 0)
			end
			return 0
		end,
		After = function(ctx)
			local tier = ctx.Tier or 0
			-- 특이점은 차징을 끊으므로(사용자 Q2) 끊기 전 차징 중이었는지를 본다
			if tier < 2 or (ctx.Ally :: any).ChargeBroke ~= "Singularity" then
				return
			end
			ctx.Gain(R.MASS, SINGULARITY_MASS[tier])
			ctx.Gain(R.GRAVITY, SINGULARITY_GRAVITY[tier])
			if tier >= 3 then
				local gravity = BattleStatus.Stack(ctx.Status, R.GRAVITY)
				if gravity >= math.floor(ctx.Query("GravityCap", ClassResources.Cap(R.GRAVITY) or 10)) then
					BattleStatus.RemoveBySource(ctx.Status, "중력 돌파")
					BattleStatus.AddModifier(ctx.Status, "GravityCap", 5, 3, "중력 돌파")
					BattleStatus.AddModifier(ctx.Status, "DamageDealt", math.min(0.25, gravity * 3 / 100), 3, "중력 돌파")
					ctx.Log(string.format("중력 상한 돌파 — 3턴 (가하는 피해량 +%d%%)", math.floor(math.min(25, gravity * 3) + 0.5)))
				end
			end
		end,
	},

	-- 낙하: 맞힌 적에게 [끌림]. 질량·중력을 태우는 일은 퀘이사 키트(AfterSkill)가 한다 — 차징 중 피격으로 나가는 낙하(Counter)에는 없다.
	Infall = {
		After = function(ctx)
			pullTargets(ctx)
		end,
	},
}

--=== 펄서 ===--

--[[
	[자기장] (`Keywords` Field): 3턴, 받는 피해 −25%. 두른 아군이 맞으면 GridBattle fieldStruck 이 [감극]과 반격 수렴을 낸다.
	스택(1)은 표시용이고 지속은 보정값(출처 "자기장")이 센다.
]]
BattleSkillEffects.FIELD_TURNS = 3
BattleSkillEffects.FIELD_TAKEN = -0.25

function BattleSkillEffects.ApplyField(status: BattleStatus.State, turns: number)
	BattleStatus.SpendAll(status, R.FIELD)
	BattleStatus.AddStack(status, R.FIELD, 1, 1)
	BattleStatus.RemoveBySource(status, "자기장")
	BattleStatus.AddModifier(status, "DamageTaken", BattleSkillEffects.FIELD_TAKEN, turns, "자기장")
end

-- [자기장] 지속을 늘리거나 줄인다(임계 자속 + · 차폐 −). 안 두르고 있으면 아무 일도 없다
function BattleSkillEffects.ShiftField(status: BattleStatus.State, delta: number)
	for _, modifier in status.Modifiers do
		if modifier.Source == "자기장" and modifier.Turns > 0 then
			modifier.Turns = math.max(0, modifier.Turns + delta)
		end
	end
end

function BattleSkillEffects.HasField(status: BattleStatus.State): boolean
	for _, modifier in status.Modifiers do
		if modifier.Source == "자기장" then
			return true
		end
	end
	return false
end

--[[
	[감극] (`Keywords` Depolar): 최대 3, 2턴, 중첩당 받는 피해 +15%(핵파스타 ×2). 새로 걸면 지속이 갱신된다.
	지속이 끝나면 펄서 키트가 스택을 비운다. 걸린 뒤의 중첩 수를 돌려준다.
]]
function BattleSkillEffects.ApplyDepolar(status: BattleStatus.State, amount: number, turns: number, per: number): number
	if amount > 0 then
		BattleStatus.AddStack(status, R.DEPOLAR, amount, ClassResources.Cap(R.DEPOLAR))
	end
	local stacks = BattleStatus.Stack(status, R.DEPOLAR)
	BattleStatus.RemoveBySource(status, "감극")
	if stacks > 0 then
		BattleStatus.AddModifier(status, "DamageTaken", per * stacks, turns, "감극")
	end
	return stacks
end

local function depolar(ctx: Context, target: any, amount: number)
	BattleSkillEffects.ApplyDepolar(
		ctx.StatusOf(target),
		amount,
		math.floor(ctx.Query("DepolarTurns", 2)),
		ctx.Query("DepolarPer", 0.15)
	)
end

-- 자기장을 두른다. 정지 궤도면 자신이 아니라 무작위 다른 아군에게(파티).
local function giveField(ctx: Context)
	local turns = math.max(1, math.floor(ctx.Query("FieldTurns", BattleSkillEffects.FIELD_TURNS)))
	local holder = ctx.Ally
	if ctx.Query("FieldOnOther", 0) >= 1 then
		local others = {}
		for _, ally in ctx.Allies do
			if ally ~= ctx.Ally then
				table.insert(others, ally)
			end
		end
		holder = others[math.floor(ctx.Rng() * #others) + 1]
		if not holder then
			ctx.Log("자기장을 받을 아군이 없다")
			return
		end
	end
	BattleSkillEffects.ApplyField(ctx.StatusOf(holder), turns)
	ctx.Log(string.format("자기장 — 받는 피해 −25%% (%d턴)", turns))
end

-- 펄서 리메이크(2026-12-20 사용자 원안): 섬광으로 [공명]을 시작하고, [자기장]을 두르고 맞아 가며 모아, 수렴으로 한꺼번에 쏜다
local pulsarEffects: { [string]: Effect } = {
	-- 자기권: [도발] 5, [자기장] 1. [공명]을 들고 쓰면 [공명] 1
	Magnetosphere = {
		After = function(ctx)
			ctx.Ally.Taunt = math.min(TAUNT_CAP, (ctx.Ally.Taunt or 0) + 5)
			giveField(ctx)
			if BattleStatus.Stack(ctx.Status, R.RESONATE) > 0 then
				ctx.Gain(R.RESONATE, 1)
			end
		end,
	},

	--[[
		수렴: [공명]을 전부 써서(플라이휠만큼 남긴다) 그 수만큼 쏜다 — 발마다 피해·범위가 다르다(BattleSkills MotionDamage·Motions, 발 수 GridBattle.Shots).
		쓴 [공명] 1당 피해 +15%, 3 을 쓰면 첫 발이 [감극] 2. [공명]의 [가하는 피해량]은 쓰는 순간 사라져 수렴 자신에는 안 붙는다.
		Counter = [자기장] 반격: [공명]을 쓰지 않으므로 첫 발만 나가고, 들고 있는 [공명]의 [가하는 피해량]을 받는다.
	]]
	Converge = {
		Before = function(ctx)
			local spent = 0
			if not ctx.Counter then
				local stacks = BattleStatus.Stack(ctx.Status, R.RESONATE)
				spent = math.floor(ctx.Query("ConvergeShots", stacks))
				BattleStatus.SpendStack(ctx.Status, R.RESONATE, math.max(0, stacks - math.floor(ctx.Query("ResonateFloor", 0))))
				ctx.Log(string.format("수렴 %d발", math.max(1, spent)))
			end
			local burst = spent >= 3 or ctx.Rng() < ctx.Query("ConvergeBurstChance", 0)
			ctx.FirstDepolar = (if burst then 2 else 0) + math.floor(ctx.Query("ConvergeDepolarBonus", 0))
			return 1 + spent * 0.15
		end,
		TargetBonus = function(ctx, target)
			return if BattleStatus.Stack(ctx.StatusOf(target), R.DEPOLAR) > 0 then ctx.Query("ConvergeBonus", 0) else 0
		end,
		EachHit = function(ctx, target, _hit, shot)
			local amount = ctx.FirstDepolar or 0
			if shot == 1 and amount > 0 and target.Alive then
				depolar(ctx, target, amount)
				ctx.Log(string.format("감극 +%d", amount))
			end
		end,
	},

	--[[
		섬광: [공명] 1, 적 전체 2턴 간 명중률 −30% — 이 전투에는 적 명중 판정이 없어 **그 적이 주는 피해 −30%** 로 옮겼다.
		적 전체 [화상] 3, 자신은 [화상] 1.
	]]
	Flare = {
		After = function(ctx)
			local cut = ctx.Query("FlareAccuracy", 0.3)
			local burn = math.floor(ctx.Query("FlareBurn", 3))
			for _, target in ctx.Targets do
				local status = ctx.StatusOf(target)
				BattleStatus.RemoveBySource(status, "섬광")
				BattleStatus.AddModifier(status, "Accuracy", -cut, 2, "섬광")
				BattleStatus.AddModifier(status, "DamageDealt", -cut, 2, "섬광")
				BattleStatus.AddBurn(status, burn)
			end
			BattleStatus.AddBurn(ctx.Status, 1)
			ctx.Log(string.format("섬광 — 적 %d기 명중률 −%d%% (2턴) · 화상 %d", #ctx.Targets, math.floor(cut * 100 + 0.5), burn))
			ctx.Gain(R.RESONATE, 1)
		end,
	},
}

--=== 월 필그림스 ===--

--[[
	[광신] (`Keywords` Zeal): 최대 10(광신도 20), 3턴(고착 +), 중첩당 받는 피해 +3%·주는 피해 −2%,
	신앙심 10당 수치 +10%(최대 +50%). 광신도는 중첩당 수치 ×0.5, 성흔이면 디버프 대신 지속 피해
	(보정값은 지속만 세는 0 으로 건다 — 피해는 월 필그림 카드가 턴 끝에 넣는다).
	새로 걸면 지속이 갱신된다. 걸린 뒤의 중첩 수를 돌려준다.
]]
function BattleSkillEffects.ApplyZeal(
	status: BattleStatus.State,
	stacks: number,
	faith: number,
	cap: number,
	scale: number,
	turns: number,
	dot: boolean
): number
	local faithMul = 1 + math.min(math.floor(faith / 10) * 0.1, 0.5)
	if stacks > 0 then
		BattleStatus.AddStack(status, R.ZEAL, math.floor(stacks), cap)
	end
	local applied = BattleStatus.Stack(status, R.ZEAL)
	BattleStatus.RemoveBySource(status, "광신")
	if applied > 0 then
		local k = if dot then 0 else scale * faithMul
		BattleStatus.AddModifier(status, "DamageDealt", -0.02 * applied * k, turns, "광신")
		BattleStatus.AddModifier(status, "DamageTaken", 0.03 * applied * k, turns, "광신")
	end
	return applied
end

--[[
	2026-10-04 월 필그림 리워크 — 적에게 거는 스택 디버프. 한 곳에서 건다(스킬·카드 공용).
	  [낙인]   스택(최대 20) + 받는 회복 −50%(보정값 "낙인", 3턴). 갈라진 신도·합창이 스택당 피해 +5%.
	  [파상풍] 최대 10. 수치 1당 주는 피해 ×0.85(BattleStatus.OutgoingDamage)·스킬 실패 5%(GridBattle ResolveDodge).
	           걸릴 때 수치 1당 [쇼크] 1. 10 이 되면 최대 체력 4% 피해 → 0 으로, 2턴 면역. 매 턴 수치만큼 [출혈] 받고 1 줄어듦.
	  [쇼크]   최대 10. 수치 1당 받는 피해 +6%(보정값 "쇼크", 3턴 — 다시 걸리면 갱신). 수치가 3 이상이면 [경련].
	  [경련]   최대 1. 걸린 턴에 스킬을 쓰면 최대 체력 1% 피해·그로기 게이지 10%. 턴이 끝나면 사라지고 3턴 면역.
]]
local function immune(status: BattleStatus.State, id: string): boolean
	return status.Immune ~= nil and (status.Immune[id] or 0) > 0
end

function BattleSkillEffects.SetImmune(status: BattleStatus.State, id: string, turns: number)
	status.Immune = status.Immune or {}
	;(status.Immune :: any)[id] = turns
end

--[[
	[묶임] 한 규칙(2026-10-31 사용자: "조율자 묶임이 디버그 묶임이랑 달라서 사실상 매 턴 묶여 있다").
	디버그 검수 묶임처럼 한 번 묶이면 그 뒤 두 턴은 다시 묶이지 않는다 — 면역(Immune.Bind)은 조율자 미자르와 디버그 검수가 함께 본다.
	turns = 면역 턴 끝 수(턴 시작에 묶는 미자르는 3: 묶인 턴 끝 · 다음 턴 끝 · 그다음 턴 끝까지 — 넷째 턴 시작에 다시 묶일 수 있다).
]]
BattleSkillEffects.BIND_IMMUNE_TURNS = 3
function BattleSkillEffects.BindImmune(status: BattleStatus.State): boolean
	return (status.Immune and (status.Immune :: any)[R.BIND] or 0) > 0
end
function BattleSkillEffects.TryBind(status: BattleStatus.State, turns: number?): boolean
	if BattleSkillEffects.BindImmune(status) then
		return false
	end
	BattleStatus.AddStack(status, R.BIND, 1, 1)
	BattleSkillEffects.SetImmune(status, R.BIND, turns or BattleSkillEffects.BIND_IMMUNE_TURNS)
	return true
end

function BattleSkillEffects.ApplyBrand(status: BattleStatus.State, stacks: number, turns: number): number
	BattleStatus.AddStack(status, R.BRAND, math.floor(stacks), ClassResources.Cap(R.BRAND))
	BattleStatus.RemoveBySource(status, "낙인")
	BattleStatus.AddModifier(status, "HealTaken", -0.5, turns, "낙인")
	return BattleStatus.Stack(status, R.BRAND)
end

function BattleSkillEffects.ApplySpasm(status: BattleStatus.State): boolean
	if immune(status, R.SPASM) or BattleStatus.Stack(status, R.SPASM) >= 1 then
		return false
	end
	BattleStatus.AddStack(status, R.SPASM, 1, 1)
	return true
end

function BattleSkillEffects.ApplyShock(status: BattleStatus.State, stacks: number): number
	if stacks <= 0 then
		return BattleStatus.Stack(status, R.SHOCK)
	end
	local now = BattleStatus.AddStack(status, R.SHOCK, math.floor(stacks), ClassResources.Cap(R.SHOCK))
	BattleStatus.RemoveBySource(status, "쇼크")
	BattleStatus.AddModifier(status, "DamageTaken", BattleStatus.SHOCK_PER_STACK * now, 3, "쇼크")
	if now >= 3 then
		BattleSkillEffects.ApplySpasm(status)
	end
	return now
end

-- 돌려줌: 이번에 10 을 채워 터졌는지(부르는 쪽이 최대 체력 10% 피해를 넣는다)
function BattleSkillEffects.ApplyTetanus(status: BattleStatus.State, stacks: number): boolean
	if stacks <= 0 or immune(status, R.TETANUS) then
		return false
	end
	local before = BattleStatus.Stack(status, R.TETANUS)
	local now = BattleStatus.AddStack(status, R.TETANUS, math.floor(stacks), ClassResources.Cap(R.TETANUS))
	BattleSkillEffects.ApplyShock(status, now - before)
	if now >= 10 then
		BattleStatus.SpendAll(status, R.TETANUS)
		BattleSkillEffects.SetImmune(status, R.TETANUS, 2)
		return true
	end
	return false
end

--[[
	파상풍을 걸고(스킬·카드 공용), 10 을 채워 터지면 발작 피해. 카드가 질의로 바꾸는 것(2026-10-04 파상풍 카드):
	  TetanusBonus(녹 번짐: 걸 때마다 +) · TetanusBurstRatio(파상풍 발작: 최대 체력 비, 기본 0.04 — 2026-11-06 체퍼댐 너프, 옛 0.10) ·
	  TetanusSpread(경직: 터지면 다른 적 모두에게 +)
	damage(unit, amount) · enemies() · log(text) 는 부르는 쪽(스킬 ctx / 카드 환경)이 넘긴다.
]]
type TQuery = (key: string, base: number) -> number
function BattleSkillEffects.TetanusHit(target: any, stacks: number, query: TQuery, damage: (any, number) -> any, enemies: (() -> { any })?, log: ((string) -> ())?)
	if not target.Alive or stacks <= 0 then
		return
	end
	stacks += math.floor(query("TetanusBonus", 0))
	if BattleSkillEffects.ApplyTetanus(target.Status, stacks) then
		local ratio = query("TetanusBurstRatio", 0.04)
		damage(target, target.MaxHealth * ratio)
		if log then
			log(string.format("%s — 파상풍 발작(최대 체력 %d%%)", target.Name, math.floor(ratio * 100 + 0.5)))
		end
		local spread = math.floor(query("TetanusSpread", 0))
		if spread > 0 and enemies then
			for _, other in enemies() do
				if other ~= target and other.Alive then
					BattleSkillEffects.ApplyTetanus(other.Status, spread)
				end
			end
		end
	end
end

-- 스킬에서 파상풍을 건다(위 공용 셈)
local function tetanus(ctx: Context, target: any, stacks: number)
	BattleSkillEffects.TetanusHit(target, stacks, ctx.Query, function(unit, amount)
		return ctx.Damage(unit, amount, "True", true)
	end, ctx.Enemies, ctx.Log)
end

local function brandBonus(ctx: Context, target: any, cap: number?): number
	local bonus = BattleStatus.Stack(ctx.StatusOf(target), R.BRAND) * 0.05
	return if cap then math.min(bonus, cap) else bonus
end

local function applyZeal(ctx: Context, target: any, stacks: number): ()
	if not target.Alive or stacks <= 0 then
		return
	end
	BattleSkillEffects.ApplyZeal(
		ctx.StatusOf(target),
		stacks,
		ctx.Ally.Faith or 0,
		math.floor(ctx.Query("ZealCap", ClassResources.Cap(R.ZEAL) or 10)),
		ctx.Query("ZealScale", 1),
		math.floor(ctx.Query("ZealTurns", 3)),
		ctx.Query("ZealDot", 0) >= 1
	)
end

local wallPilgrimEffects: { [string]: Effect } = {
	-- 못질(2026-10-04 리워크): 파상풍 1 · 광신 3(2 + 1) · 낙인 1 (깊은 못 +)
	Nailing = {
		After = function(ctx)
			local stacks = 3 + math.floor(ctx.Query("NailingZeal", 0))
			local turns = math.floor(ctx.Query("BrandTurns", 3))
			for _, target in ctx.Targets do
				tetanus(ctx, target, 1 + math.floor(ctx.Query("NailingTetanus", 0)))
				applyZeal(ctx, target, stacks)
				if target.Alive then
					BattleSkillEffects.ApplyBrand(ctx.StatusOf(target), 1, turns)
				end
			end
			ctx.Log(string.format("파상풍 1 · 광신 %d · 낙인 1 — 대상 %d기", stacks, #ctx.Targets))
		end,
	},
	-- 갈라진 신도(리워크): 파상풍 2 · 광신 2(1 + 1) · 쇼크 1, 낙인 스택당 피해 +5%(최대 +100%) (메아리 +)
	SplitFlock = {
		TargetBonus = function(ctx, target)
			return brandBonus(ctx, target, 1)
		end,
		After = function(ctx)
			local stacks = 2 + math.floor(ctx.Query("SplitFlockZeal", 0))
			for _, target in ctx.Targets do
				tetanus(ctx, target, 2)
				applyZeal(ctx, target, stacks)
				if target.Alive then
					BattleSkillEffects.ApplyShock(ctx.StatusOf(target), 1)
				end
			end
			ctx.Log(string.format("파상풍 2 · 광신 %d · 쇼크 1 — 대상 %d기", stacks, #ctx.Targets))
		end,
	},
	--[[
		합창: 대상에게 4중첩, 나머지에게 2중첩. 맞은 순서의 첫 번째를 "대상"으로 본다(앞열부터).
		전도면 적 전체가 대상이 되는 대신 중첩이 절반(`ChoraleHalf`) — 줄 밖의 적은 카드가 맞힌다.
	]]
	-- 합창(리워크): 파상풍 3 · 광신 4(3 + 1) · 쇼크 1 · 출혈 10, 낙인 스택당 피해 +5%.
	-- 메인 대상(맞은 첫째)이 광신을 가졌으면 그 수치 % 만큼 자신 체력 회복
	Chorale = {
		TargetBonus = function(ctx, target)
			return brandBonus(ctx, target)
		end,
		After = function(ctx)
			local half = ctx.Query("ChoraleHalf", 0) >= 1
			for _, target in ctx.Targets do
				tetanus(ctx, target, 3)
				applyZeal(ctx, target, if half then 2 else 4)
				if target.Alive then
					local status = ctx.StatusOf(target)
					BattleSkillEffects.ApplyShock(status, 1)
					BattleStatus.AddBleed(status, 10)
				end
			end
			local main = ctx.Targets[1]
			local zeal = if main then BattleStatus.Stack(ctx.StatusOf(main), R.ZEAL) else 0
			if zeal > 0 then
				local healed = ctx.Heal(ctx.Ally, ctx.Ally.MaxHealth * zeal / 100)
				ctx.Log(string.format("합창 — 광신 %d%% 만큼 회복 %d", zeal, healed))
			end
			ctx.Log(string.format("합창 — 대상 %d기에 파상풍·광신·쇼크·출혈", #ctx.Targets))
		end,
	},
}

--=== 월 메이슨 ===--

--[[
	[벽] (`Keywords` Wall): 3턴, 최대 5, 중첩당 받는 피해 −5%(2026-12-20, 옛 −4%)·자동 회피/패링 +2%, 신앙심 10당 +10%(최대 +50%).
	한 곳(ApplyWall·RefreshWall)에서 건다. 카드가 질의로 바꾸는 것:
	  WallCap(대성당 +5) · WallScale(대성당 70%, 근성 +) · WallTurns(굳히기 +) · WallAdditive(성별 — 갱신 대신 더하기)
	  WallOffense(석공의 손 — 공격 버프로: WallOffenseDealt/Crit/CritDamage) · WallNoAuto(맞물린 돌) · WallAutoBonus(빗겨내기)
	refresh=false 면 지속을 새로 세지 않고 남은 턴 그대로 중첩만 올린다(패시브 쌓기).
	지속이 끝나면 월 메이슨 키트가 스택을 비우고 `WallEnd` 훅을 쏜다(회반죽·재적층).
]]
type Query = (key: string, base: number) -> number

local function wallLeft(status: BattleStatus.State): number
	local left = 0
	for _, modifier in status.Modifiers do
		if modifier.Source == "벽" then
			left = math.max(left, modifier.Turns)
		end
	end
	return left
end

function BattleSkillEffects.RefreshWall(status: BattleStatus.State, faith: number, query: Query, turns: number?)
	local left = turns or wallLeft(status)
	BattleStatus.RemoveBySource(status, "벽")
	local stacks = BattleStatus.Stack(status, R.WALL)
	if stacks <= 0 or left <= 0 then
		return
	end
	local k = (1 + math.min(math.floor(faith / 10) * 0.1, 0.5)) * query("WallScale", 1)
	if query("WallOffense", 0) >= 1 then
		BattleStatus.AddModifier(status, "DamageDealt", query("WallOffenseDealt", 0.05) * stacks * k, left, "벽")
		BattleStatus.AddModifier(status, "CritChance", query("WallOffenseCrit", 0.02) * stacks * k, left, "벽")
		BattleStatus.AddModifier(status, "CritDamage", query("WallOffenseCritDamage", 0.07) * stacks * k, left, "벽")
		-- 표시·만료 판정용(값 0)
		BattleStatus.AddModifier(status, "DamageTaken", 0, left, "벽")
		return
	end
	BattleStatus.AddModifier(status, "DamageTaken", -0.05 * stacks * k, left, "벽")
	if query("WallNoAuto", 0) < 1 then
		BattleStatus.AddModifier(status, "AutoParry", 0.02 * stacks * k + query("WallAutoBonus", 0), left, "벽")
	end
end

function BattleSkillEffects.ApplyWall(
	status: BattleStatus.State,
	stacks: number,
	faith: number,
	query: Query,
	refresh: boolean
): number
	local cap = math.floor(query("WallCap", ClassResources.Cap(R.WALL) or 5))
	local left = wallLeft(status)
	local turns
	if not refresh and left > 0 then
		turns = left
	else
		turns = math.floor(query("WallTurns", 3))
		local additive = query("WallAdditive", 0)
		if additive > 0 and left > 0 then
			turns = left + math.floor(additive)
		end
	end
	if stacks > 0 then
		BattleStatus.AddStack(status, R.WALL, math.floor(stacks), cap)
	end
	BattleSkillEffects.RefreshWall(status, faith, query, turns)
	return BattleStatus.Stack(status, R.WALL)
end

local function applyWall(ctx: Context, ally: any, stacks: number): ()
	BattleSkillEffects.ApplyWall(ctx.StatusOf(ally), stacks, ctx.Ally.Faith or 0, ctx.Query, true)
end

-- 체력이 가장 낮은 아군(쐐기 박기)
local function lowestAlly(ctx: Context): any
	local best = ctx.Ally
	for _, ally in ctx.Allies do
		if ally.Health / math.max(1, ally.MaxHealth) < best.Health / math.max(1, best.MaxHealth) then
			best = ally
		end
	end
	return best
end

local wallMasonEffects: { [string]: Effect } = {
	-- 정 다듬기: [벽] 1 (숙련 +). 쐐기 박기면 체력이 가장 낮은 아군에게 — 그게 자신이면 더.
	ChiselWork = {
		After = function(ctx)
			local stacks = 1 + math.floor(ctx.Query("ChiselWall", 0))
			local holder = ctx.Ally
			if ctx.Query("ChiselToLowest", 0) >= 1 then
				holder = lowestAlly(ctx)
				if holder == ctx.Ally then
					stacks += math.floor(ctx.Query("ChiselSelfBonus", 0))
				end
			end
			applyWall(ctx, holder, stacks)
			ctx.Log(string.format("벽 %d스택", BattleStatus.Stack(ctx.StatusOf(holder), R.WALL)))
		end,
	},
	-- 뒷벽 허물기: [벽] 중첩 1당 피해 +6%(후열 조준 +).
	BreakBackWall = {
		Before = function(ctx)
			-- 2026-10-04: 한 대상 51.6만 → 스킬 배율(−70%)은 빼고 기본 피해 22 → 16, 대성당 벽 상한 +15 → +8 로 잡는다(사용자)
			return 1 + BattleStatus.Stack(ctx.Status, R.WALL) * ctx.Query("BackWallPerStack", 0.03)
		end,
	},
	-- 축성: 아군 전체에게 벽 4중첩(2026-12-20, 옛 3). 초석이면 한 아군에게 더 많이(카드가 더한다).
	Consecrate = {
		After = function(ctx)
			local stacks = 4 + math.floor(ctx.Query("ConsecrateWall", 0))
			local targets = if ctx.Query("ConsecrateSingle", 0) >= 1 then { lowestAlly(ctx) } else ctx.Allies
			for _, ally in targets do
				applyWall(ctx, ally, stacks)
			end
			ctx.Log(string.format("축성 — 벽 %d스택", BattleStatus.Stack(ctx.Status, R.WALL)))
		end,
	},
}

--=== 월 브레이커 ===--

--[[
	[허물 벽] (`Keywords` Ruin): 영구, 최대 5(무너진 성벽·살점 값 + — `RuinCap`), 중첩당 주는 피해 +5%·
	받는 피해 +3%(무너진 성벽 5%, 무딘 살 −). 보정값은 월 브레이커 키트가 중첩이 바뀔 때마다 다시 건다.
	여기서는 규칙대로 얻기만 한다(ctx.Gain — 상한·획득 배율 질의가 먹는다).
]]
function BattleSkillEffects.RefreshRuin(status: BattleStatus.State, query: (string, number) -> number)
	BattleStatus.RemoveBySource(status, "허물 벽")
	local stacks = BattleStatus.Stack(status, R.RUIN)
	if stacks > 0 then
		BattleStatus.AddModifier(status, "DamageDealt", query("RuinDealtPer", 0.05) * stacks, -1, "허물 벽")
		BattleStatus.AddModifier(status, "DamageTaken", math.max(0, query("RuinTakenPer", 0.03)) * stacks, -1, "허물 벽")
	end
end

local function applyRuin(ctx: Context, stacks: number): ()
	ctx.Gain(R.RUIN, stacks + math.floor(ctx.Query("RuinGainFlat", 0)))
	BattleSkillEffects.RefreshRuin(ctx.Status, ctx.Query)
end

local wallBreakerEffects: { [string]: Effect } = {
	-- 쪼개기 / 무너뜨리기: 허물 벽 중첩당 피해 +5%는 상시 보정으로 이미 걸려 있다.
	Cleave = {},
	BringDown = {},

	--[[
		제 살 깎기 (강화). **3번 오른쪽에 따로 놓인 버튼**이다.

		md의 강화 2스킬은 아군을 때려 허물 벽을 얻는 것인데, 솔로라 때릴 아군이
		자기 자신뿐이다(필수 카드 `자해`가 명시적으로 그렇게 만든다).
		최대 체력 15%(최대 30)를 스스로 깎고 허물 벽 3중첩을 얻는다.
	]]
	SelfCarve = {
		After = function(ctx)
			-- 동정이 비율을, 자해가 피해·얻는 양을 바꾼다
			local cost = math.min(math.floor(ctx.Ally.MaxHealth * ctx.Query("SelfCarveRatio", 0.15)), 30)
			cost = math.floor(cost * ctx.Query("SelfCarveHarm", 1) + 0.5)
			if cost > 0 then
				ctx.Damage(ctx.Ally, cost, "True", false)
			end
			ctx.Ally.LastSelfCarve = cost
			applyRuin(ctx, math.floor(ctx.Query("SelfCarveRuin", 3)))
			ctx.Log(
				string.format(
					"제 살 깎기 — 체력 %d 소모, 허물 벽 %d스택",
					cost,
					BattleStatus.Stack(ctx.Status, R.RUIN)
				)
			)
		end,
	},

	-- 허물다: 허물 벽 전부 소모. 소모 중첩 1당 피해 +20%(2026-12-20, 옛 12% · 평탄화 12%). 만가면 덜 쓰지만 배율은 전부로.
	TearDown = {
		Before = function(ctx)
			local stacks = BattleStatus.Stack(ctx.Status, R.RUIN)
			local keep = math.min(stacks, math.floor(ctx.Query("TearDownKeep", 0)))
			BattleStatus.SpendStack(ctx.Status, R.RUIN, stacks - keep)
			BattleSkillEffects.RefreshRuin(ctx.Status, ctx.Query)
			local per = ctx.Query("TearDownPerStack", 0.2)
			ctx.Log(string.format("허물다 — 허물 벽 %d 소모 (피해 +%d%%)", stacks - keep, math.floor(stacks * per * 100 + 0.5)))
			return 1 + stacks * per
		end,
	},
}

--=== 연금술사 ===--

--[[
	[꽉 찬 병] 하나가 대상에게 거는 것. 독 10(독성 강화) · 화상 10(네이팜) · 기름 10.
	던지기와 카드(가득 찬 가방 — 두 병째)가 같이 쓴다.
]]
function BattleSkillEffects.ThrowBottle(status: BattleStatus.State, bottle: string, query: (string, number) -> number)
	if bottle == R.POISON_BOTTLE then
		BattleStatus.AddPoison(status, math.floor(query("PoisonBottleAmount", 10)))
	elseif bottle == R.FIRE_BOTTLE then
		BattleStatus.AddBurn(status, math.floor(query("FireBottleAmount", 10)), query("ResistIgnore", 0))
	elseif bottle == R.OIL_BOTTLE then
		BattleStatus.AddOil(status, 10)
	end
end

--[[
	던지기 속성(사양 4-1): 던질 병 따라 — 화염병 불 · 독 병 자연 · 기름 병 물, 병이 없으면 물리.
	던지기 After 가 병을 고르는 순서(독 → 화염 → 기름)와 같다 — 피해는 After 앞에서 나가므로 병 스택이 아직 남아 있다.
]]
function BattleSkillEffects.ThrowAttr(status: BattleStatus.State): string
	if BattleStatus.Stack(status, R.POISON_BOTTLE) > 0 then
		return "Nature"
	elseif BattleStatus.Stack(status, R.FIRE_BOTTLE) > 0 then
		return "Fire"
	elseif BattleStatus.Stack(status, R.OIL_BOTTLE) > 0 then
		return "Water"
	end
	return "Physical"
end

local alchemistEffects: { [string]: Effect } = {
	--[[
		다지기: [약재]를 쓴다. 사용자 지시대로 **무조건 최대치**를 쓴다.

		소모량마다 이득과 대가가 같이 커진다(md의 표 그대로).
		  1개 → 원액 1
		  2개 → 원액 2, 주는 피해 +10%, 받는 피해 +10%
		  3개 → 원액 3, 주는 피해 +15%, 받는 피해 +15%
		  4개 → 원액 4, 주는 피해 +25%, 받는 피해 +25%
	]]
	Grind = {
		After = function(ctx)
			local status = ctx.Status
			local herbs = math.min(BattleStatus.Stack(status, R.HERB), 4)
			if herbs <= 0 then
				ctx.Log("약재가 없다")
				return
			end
			BattleStatus.SpendStack(status, R.HERB, herbs)
			ctx.Gain(R.EXTRACT, herbs + math.floor(ctx.Query("GrindExtractBonus", 0)))

			local bonus = 0
			if herbs >= 4 then
				bonus = 0.25
			elseif herbs >= 3 then
				bonus = 0.15
			elseif herbs >= 2 then
				bonus = 0.1
			end
			if bonus > 0 then
				-- 로우리스크 로우리턴: 부작용(받는 피해 증가)이 받는 피해 감소로 뒤집힌다
				local flip = if ctx.Query("SideFlip", 0) >= 1 then -1 else 1
				BattleStatus.AddModifier(status, "DamageDealt", bonus, -1, "다지기")
				BattleStatus.AddModifier(status, "DamageTaken", bonus * flip, -1, "다지기")
			end
			ctx.Log(
				string.format(
					"다지기 %d — 원액 %d · 주는/받는 피해 +%d%%",
					herbs,
					BattleStatus.Stack(status, R.EXTRACT),
					bonus * 100
				)
			)
		end,
	},

	--[[
		섞기: [원액]을 전부 [빈 병]과 함께 태워 [꽉 찬 병]을 만든다.

		사용자 지시: **각 33% 확률로 독 병 / 화염병 / 기름 병 중 하나를 확정으로**
		하나 만든다. (회복 병은 이 목록에 없다)
	]]
	Mix = {
		After = function(ctx)
			local status = ctx.Status
			if ctx.Query("MixLocked", 0) >= 1 then
				ctx.Log("원샷 — 아직 병을 만들 수 없다")
				return
			end
			local extract = BattleStatus.Stack(status, R.EXTRACT)
			local bottles = math.min(extract, BattleStatus.Stack(status, R.EMPTY_BOTTLE))
			if bottles <= 0 then
				ctx.Log("원액이나 빈 병이 없다")
				return
			end
			BattleStatus.SpendStack(status, R.EXTRACT, bottles)
			BattleStatus.SpendStack(status, R.EMPTY_BOTTLE, bottles)

			local kinds = { R.POISON_BOTTLE, R.FIRE_BOTTLE, R.OIL_BOTTLE }
			local made = { 0, 0, 0 }
			for _ = 1, bottles do
				local pick = math.min(3, math.floor(ctx.Rng() * 3) + 1)
				made[pick] += 1
				ctx.Gain(kinds[pick], 1)
			end
			ctx.Log(
				string.format("섞기 %d병 — 독 %d · 화염 %d · 기름 %d", bottles, made[1], made[2], made[3])
			)
		end,
	},

	--[[
		던지기: [꽉 찬 병] 하나를 던진다. 그 병의 상태이상을 건다.
		  독 병   독 10
		  화염병  화상 10
		  기름 병 기름 10턴

		강화 스킬 `중독`은 3번 오른쪽에 **따로 놓인 버튼**이다(요청). 예전에는 이
		스킬이 조건에 따라 중독으로 바뀌었는데, 그러면 평범한 던지기를 쓸 수 없었다.
	]]
	Throw = {
		After = function(ctx)
			local status = ctx.Status
			local kinds = { R.POISON_BOTTLE, R.FIRE_BOTTLE, R.OIL_BOTTLE }
			local chosen: string? = nil
			for _, kind in kinds do
				if BattleStatus.Stack(status, kind) > 0 then
					chosen = kind
					break
				end
			end
			if not chosen then
				ctx.Log("던질 병이 없다")
				return
			end
			BattleStatus.SpendStack(status, chosen, 1)
			ctx.Ally.LastBottle = chosen
			for _, target in ctx.Targets do
				BattleSkillEffects.ThrowBottle(ctx.StatusOf(target), chosen, ctx.Query)
			end
			ctx.Log(string.format("%s 사용", ClassResources.Label(chosen)))
		end,
	},

	--[[
		중독 (강화). 꽉 찬 병 3개 이상에서 열린다.

		보유한 병을 전부 태우고 **절반을 돌려받는다.** 종류마다 자신에게 버프와
		대가(체력 감소)가 함께 붙는다 — md의 `스킬 3-1` 표 그대로다.
	]]
	Poisoning = {
		Before = function(ctx)
			local status = ctx.Status
			local poison = BattleStatus.SpendAll(status, R.POISON_BOTTLE)
			local fire = BattleStatus.SpendAll(status, R.FIRE_BOTTLE)
			local oil = BattleStatus.SpendAll(status, R.OIL_BOTTLE)

			-- 절반을 돌려받는다(원샷이면 전부).
			local all = ctx.Query("PoisoningReturnAll", 0) >= 1
			local function back(n: number): number
				return if all then n else n // 2
			end
			BattleStatus.AddStack(status, R.POISON_BOTTLE, back(poison), ClassResources.Cap(R.POISON_BOTTLE))
			BattleStatus.AddStack(status, R.FIRE_BOTTLE, back(fire), ClassResources.Cap(R.FIRE_BOTTLE))
			BattleStatus.AddStack(status, R.OIL_BOTTLE, back(oil), ClassResources.Cap(R.OIL_BOTTLE))

			-- 과다복용 ×2. 로우리스크면 체력 감소·받는 피해 증가가 받는 피해 감소로 뒤집힌다.
			local scale = ctx.Query("PoisoningScale", 1)
			local flip = ctx.Query("SideFlip", 0) >= 1
			local function cost(ratio: number)
				local amount = math.floor(ctx.Ally.MaxHealth * ratio * scale)
				if amount <= 0 then
					return
				end
				if flip then
					BattleStatus.AddModifier(status, "DamageTaken", -amount / math.max(1, ctx.Ally.MaxHealth), 3, "중독")
				else
					ctx.Damage(ctx.Ally, amount, "True", false)
				end
			end
			local bonus = 0
			if poison > 0 then
				-- 체력 30% 감소(강철 위장 −), 주는 피해 +15%. 이 효과로 죽지는 않는다.
				cost(0.3 * ctx.Query("PoisonSelfScale", 1))
				bonus += 0.15
			end
			if fire > 0 then
				cost(0.05)
				bonus += 0.1
			end
			if oil > 0 then
				cost(0.05)
				bonus += 0.05
				if fire > 0 then
					-- 화염병과 같이 태우면 추가 대가와 추가 화력.
					cost(0.2)
					bonus += 0.15
				end
			end
			BattleStatus.AddModifier(status, "DamageDealt", bonus * scale, -1, "중독")
			-- 3개 이상 태웠으므로 추가 대가가 붙는다(md: 3턴 받는 피해 증가).
			BattleStatus.AddModifier(status, "DamageTaken", (if flip then -0.5 else 0.5) * scale, 3, "중독")
			ctx.Log(string.format("중독 — 병 %d 소모, 주는 피해 +%d%%", poison + fire + oil, bonus * 100))
			return 1.5
		end,
		After = function(ctx)
			-- 태운 종류에 맞춰 대상에게도 상태이상을 남긴다.
			for _, target in ctx.Targets do
				local targetStatus = ctx.StatusOf(target)
				BattleStatus.AddPoison(targetStatus, 10)
				BattleStatus.AddBurn(targetStatus, 10, ctx.Query("ResistIgnore", 0))
				BattleStatus.AddOil(targetStatus, 10)
			end
		end,
	},
}

--=== 광전사 ===--

--[[
	자해. 카드가 줄인다(짙은 피 `SelfHarmScale`). 이 피해로는 죽지 않는다.
	체력이 깎이면 패시브 다혈질이 [분노]를 준다(CardEffects/Berserker).
]]
local function selfHarm(ctx: Context, amount: number)
	local scaled = math.floor(amount * ctx.Query("SelfHarmScale", 1) + 0.5)
	if scaled > 0 then
		ctx.Damage(ctx.Ally, scaled, "True", false)
	end
end

--[[
	전쟁광 증표 [규율]·[혼돈]. 10 을 넘겨 얻는 만큼은 [분노]로 바뀐다(2026-12-22 2판 — 넘친 증표가 참살 피해로).
	`gain` 은 ctx.Gain 이나 카드 H.Gain — 직업 규칙(상한·카드 배율)을 탄다.
]]
function BattleSkillEffects.GainMark(gain: (string, number) -> number, id: string, amount: number): number
	if amount <= 0 then
		return 0
	end
	local got = gain(id, amount)
	if amount > got then
		gain(R.RAGE, amount - got)
	end
	return got
end

-- 질서 ↔ 폭동. 연계 피해는 질서 동안만이라 지운다. 폭동으로 갔으면 true
function BattleSkillEffects.WarSwap(status: BattleStatus.State): boolean
	local toRiot = BattleStatus.Stack(status, R.ORDER) > 0
	BattleStatus.SpendAll(status, if toRiot then R.ORDER else R.RIOT)
	BattleStatus.AddStack(status, if toRiot then R.RIOT else R.ORDER, 1, 1)
	BattleStatus.RemoveBySource(status, "연계")
	return toRiot
end

-- [빈틈]: 적에게, 최대 3. 1당 받는 피해 +5%
function BattleSkillEffects.SetOpening(status: BattleStatus.State, amount: number)
	local n = math.clamp(math.floor(amount), 0, ClassResources.Cap(R.OPENING) or 3)
	status.Stacks[R.OPENING] = n
	BattleStatus.RemoveBySource(status, "빈틈")
	if n > 0 then
		BattleStatus.AddModifier(status, "DamageTaken", 0.05 * n, -1, "빈틈")
	end
end

BattleSkillEffects.WAR_ORDER = { Tajo = true, Reves = true, Estocada = true }
BattleSkillEffects.WAR_RIOT = { Slam = true, Upswing = true, Kaibyaku = true }
BattleSkillEffects.COOLDOWN_TWIN = { Carnage = "CarnageSwap", CarnageSwap = "Carnage" }

-- 탈류→헤베스 연계로 쌓인 [가하는 피해량](보정값 출처 "연계")
local function chainBonus(status: BattleStatus.State): number
	local total = 0
	for _, modifier in status.Modifiers do
		if modifier.Source == "연계" then
			total += modifier.Value
		end
	end
	return total
end

local function mark(ctx: Context, id: string, amount: number)
	BattleSkillEffects.GainMark(ctx.Gain, id, amount)
end

local berserkerEffects: { [string]: Effect } = {
	-- 탈류: [규율] +1. 다음 헤베스와 연계된다
	Tajo = {
		After = function(ctx)
			mark(ctx, R.DISCIPLINE, 1)
		end,
	},
	-- 헤베스: [규율] +1, 적 둘 이상 맞히면 +1. 바로 앞이 탈류면 연계 — [규율] +1, 질서 동안 [가하는 피해량] +5%(최대 30%, 사용자 원안)
	-- 최대치는 카드가 올린다(`WarChainCap` — 데스트레사)
	Reves = {
		After = function(ctx)
			local gain = 1 + (if #ctx.Targets >= 2 then 1 else 0)
			if ctx.Ally.PrevSkillId == "Tajo" then
				gain += 1
				local chain = math.min(ctx.Query("WarChainCap", 0.3), chainBonus(ctx.Status) + 0.05)
				BattleStatus.RemoveBySource(ctx.Status, "연계")
				BattleStatus.AddModifier(ctx.Status, "DamageDealt", chain, -1, "연계")
				ctx.Log(string.format("연계 — 가하는 피해량 +%d%%", math.floor(chain * 100 + 0.5)))
			end
			mark(ctx, R.DISCIPLINE, gain)
		end,
	},
	-- 에스토카다: [규율] +2. 연계 피해를 지우고 이 스킬 +40%(원안), 지웠으면 맞힌 적에게 [빈틈] 2
	Estocada = {
		Before = function(ctx)
			local chain = chainBonus(ctx.Status)
			ctx.Ally.WarChainSpent = chain > 0
			if chain > 0 then
				BattleStatus.RemoveBySource(ctx.Status, "연계")
				return 1.4
			end
			return 1
		end,
		After = function(ctx)
			mark(ctx, R.DISCIPLINE, 2)
			if ctx.Ally.WarChainSpent then
				ctx.Ally.WarChainSpent = nil
				for _, target in ctx.Targets do
					local status = ctx.StatusOf(target)
					BattleSkillEffects.SetOpening(status, BattleStatus.Stack(status, R.OPENING) + 2)
				end
				ctx.Log("연계 마무리 — 빈틈 2")
			end
		end,
	},
	-- 내려찍기: [혼돈] +1, 바로 앞도 내려찍기면 +1. 체력 3
	Slam = {
		After = function(ctx)
			mark(ctx, R.CHAOS, 1 + (if ctx.Ally.PrevSkillId == "Slam" then 1 else 0))
			selfHarm(ctx, 3)
		end,
	},
	-- 올려치기: [혼돈] +2, 적중 시 [출혈] 2
	Upswing = {
		After = function(ctx)
			for _, target in ctx.Targets do
				BattleStatus.AddBleed(ctx.StatusOf(target), 2)
			end
			mark(ctx, R.CHAOS, 2)
		end,
	},
	-- 천지개벽: [분노] 절반(올림) 소모 1당 +10%. [혼돈] +3, 최대 체력 10%(카드: 맞힌 적마다 더)
	-- 소모 비율은 카드가 바꾼다(`KaibyakuRageSpend` — 앙금은 0: 소모도 증가도 없음)
	Kaibyaku = {
		Before = function(ctx)
			local spend = math.max(0, math.ceil(BattleStatus.Stack(ctx.Status, R.RAGE) * ctx.Query("KaibyakuRageSpend", 0.5) - 1e-9))
			BattleStatus.SpendStack(ctx.Status, R.RAGE, spend)
			if spend > 0 then
				ctx.Log(string.format("천지개벽 — 분노 %d 소모 (피해 +%d%%)", spend, spend * 10))
			end
			return 1 + 0.1 * spend
		end,
		After = function(ctx)
			mark(ctx, R.CHAOS, 3)
			selfHarm(ctx, math.floor(ctx.Ally.MaxHealth * 0.1))
			local perHit = ctx.Query("KaibyakuSelfPerHit", 0)
			for _ in ctx.Targets do
				selfHarm(ctx, perHit)
			end
		end,
	},
	-- 종막 - 참살: [분노] 전부 소모 1당 +10%. 규율·혼돈을 비우고 상태 변경
	Carnage = {
		Before = function(ctx)
			local spent = BattleStatus.SpendAll(ctx.Status, R.RAGE)
			ctx.Log(string.format("종막 - 참살 — 분노 %d 소모 (피해 +%d%%)", spent, spent * 10))
			return 1 + 0.1 * spent
		end,
		After = function(ctx)
			BattleStatus.SpendAll(ctx.Status, R.DISCIPLINE)
			BattleStatus.SpendAll(ctx.Status, R.CHAOS)
			BattleSkillEffects.WarSwap(ctx.Status)
		end,
	},
	-- 약식 참살: 칼을 바꿔 쥔다. [분노] +1
	CarnageSwap = {
		After = function(ctx)
			local toRiot = BattleSkillEffects.WarSwap(ctx.Status)
			ctx.Gain(R.RAGE, 1)
			ctx.Log(if toRiot then "폭동 — 버스터 소드" else "질서 — 츠바이핸더")
		end,
	},
}

--=== 조율자 (조건부 획득, 2026-10-25) ===--

--[[
	[칠성]: 일곱 별(스킬 셋 + 패시브 넷)이 **셉텐트리오네스를 쓰기 전까지 하나씩만** 준다.
	어느 별이 이미 켜졌는지는 시전자 유닛의 `StarLit` 에 적는다(연금술사 `LastBottle` 처럼 유닛에 붙는 기억).
	수치 1당 [가하는 피해량] +3% 는 보정값 "칠성"으로 — 별이 바뀔 때마다 다시 건다.
	[핵융합 반응] 동안은 얻는 양이 2배다(키트의 `StarGain` 규칙 — gainResource 가 묻는다).
]]
BattleSkillEffects.STAR_SOURCES = { "Megrez", "Merak", "Alioth", "Alkaid", "Mizar", "Phecda", "Dubhe" }

function BattleSkillEffects.RefreshStars(status: BattleStatus.State)
	BattleStatus.RemoveBySource(status, "칠성")
	local stars = BattleStatus.Stack(status, R.STAR)
	if stars > 0 then
		BattleStatus.AddModifier(status, "DamageDealt", 0.03 * stars, -1, "칠성")
	end
end

--[[
	셉텐트리오네스를 쓴 뒤 [칠성]을 얻지 못하는 턴 수(2026-11-07 사용자: "셉텐트리오네스를 사용하고 다음턴에 바로 셉텐트리오네스를 또 사용할 수 있어.
	사용 후 3턴간 `칠성` 획득 불가능.을 넣자"). 쓴 턴의 남은 시간(적 차례)도 막고, 그 뒤 3턴 동안 — `StarLock` 은 조율자 키트의 턴 끝마다 1씩 준다.
]]
BattleSkillEffects.STAR_LOCK_TURNS = 3

-- 별 하나를 켠다. 이미 켜졌거나 셉텐트리오네스 뒤 잠김이면 0. gain 은 직업 규칙대로 자원을 주는 함수(ctx.Gain · H.Gain)
function BattleSkillEffects.LightStar(ally: any, source: string, gain: (string, number) -> number): number
	ally.StarLit = ally.StarLit or {}
	if ally.StarLit[source] or (ally.StarLock or 0) > 0 then
		return 0
	end
	ally.StarLit[source] = true
	local gained = gain(R.STAR, 1)
	BattleSkillEffects.RefreshStars(ally.Status)
	return gained
end

-- 셉텐트리오네스 뒤: 별을 전부 끄고 STAR_LOCK_TURNS 동안 잠근다(쓴 턴 끝에도 1 줄어드니 +1)
function BattleSkillEffects.ResetStars(ally: any)
	ally.StarLit = {}
	ally.StarLock = BattleSkillEffects.STAR_LOCK_TURNS + 1
	BattleStatus.SpendAll(ally.Status, R.STAR)
	BattleSkillEffects.RefreshStars(ally.Status)
end

--[[
	[핵융합 반응]: 얻은 뒤 age 턴이 지났을 때의 세기(2026-10-25 사용자: 400 그대로, %p 감소).
	가하는 피해 +400% 에서 턴마다 10%p, 받는 피해 +400% 에서 턴마다 50%p 씩 줄고 0 에서 멈춘다.
	다시 얻으면 age 0 으로 새로 고친다.
]]
function BattleSkillEffects.ApplyFusion(status: BattleStatus.State, age: number, takenDrop: number?)
	BattleStatus.RemoveBySource(status, "핵융합 반응")
	if BattleStatus.Stack(status, R.FUSION) <= 0 then
		return
	end
	local dealt = math.max(0, 4 - 0.1 * age)
	local taken = math.max(0, 4 - (takenDrop or 0.5) * age)
	if dealt > 0 then
		BattleStatus.AddModifier(status, "DamageDealt", dealt, -1, "핵융합 반응")
	end
	if taken > 0 then
		BattleStatus.AddModifier(status, "DamageTaken", taken, -1, "핵융합 반응")
	end
end

-- [융해]를 건다(상한 20 — 카드가 늘린다). 실제로 얹힌 양
function BattleSkillEffects.AddMelt(status: BattleStatus.State, amount: number, cap: number): number
	local before = BattleStatus.Stack(status, R.MELT)
	BattleStatus.AddStack(status, R.MELT, amount, cap)
	return BattleStatus.Stack(status, R.MELT) - before
end

--[[
	대상 [융해] 비례 피해(2026-11-08 사용자: "조율자 깡딜러 … 대상 융해 비례 피해량 증가"). 피해를 주는 조율자 기술 전부의 스킬 피해 증가 칸(TargetBonus)에 대상의 [융해] 1당 +MELT_DAMAGE_PER_STACK(최대 MELT_DAMAGE_CAP).
	[융해]는 턴 끝에 터져 사라지므로(GridBattle 턴 끝) 앞 턴에서 쌓아 둘 수 없다 → 융해를 거는 기술은 **피해 계산 전(Before)** 에 건다(전엔 적중 뒤). 그래야 같은 스킬의 타격이 자기가 건 [융해]를 먹는다.
	카드가 [융해]를 미리 얹었거나 아군이 앞서 걸었으면 그만큼 더 센 비례 피해가 된다. 판 전체기는 대상마다 그 대상의 [융해]로 센다.
]]
-- 기술마다 융해 1당 비율이 다르다(2026-11-08 사용자: "1, 2, 3스킬마다 천천히 높아지게 … 5, 10, 15, 20(이건 셉텐트리오네스) 이래야 차별점이 보일듯").
-- 상한 = 비율 × 융해 상한 20(메그레즈 100% · 메라크 200% · 알리오스 300% · 셉텐트리오네스 400%)
BattleSkillEffects.MELT_DAMAGE_PER_STACK = { Megrez = 0.05, Merak = 0.10, Alioth = 0.15, Septentriones = 0.20 }
BattleSkillEffects.MELT_DAMAGE_STACKS = 20

function BattleSkillEffects.MeltBonus(melt: number, skillId: string): number
	local per = BattleSkillEffects.MELT_DAMAGE_PER_STACK[skillId] or 0
	return per * math.min(BattleSkillEffects.MELT_DAMAGE_STACKS, math.max(0, melt))
end

local function meltBonusFor(skillId: string): (ctx: Context, target: any) -> number
	return function(ctx: Context, target: any): number
		return BattleSkillEffects.MeltBonus(BattleStatus.Stack(ctx.StatusOf(target), R.MELT), skillId)
	end
end

-- 맞는 적마다 [융해]를 건다(카드의 `AttunerMeltBonus` 가 더한다). 피해 계산 전에 불러 같은 스킬의 타격이 먹게 한다
local function applyMelt(ctx: Context, melt: number)
	melt += math.floor(ctx.Query("AttunerMeltBonus", 0))
	local cap = math.floor(ctx.Query("MeltCap", ClassResources.Cap(R.MELT) or 20))
	for _, target in ctx.Targets do
		BattleSkillEffects.AddMelt(ctx.StatusOf(target), melt, cap)
	end
end

-- 적중한 적마다 [화상]. 태우기 위한 별 같은 카드가 `AttunerBurnBonus` 로 더한다
local function scorch(ctx: Context, burn: number)
	burn += math.floor(ctx.Query("AttunerBurnBonus", 0))
	for _, target in ctx.Targets do
		BattleStatus.AddBurn(ctx.StatusOf(target), burn)
	end
	if #ctx.Targets > 0 then
		ctx.Log(string.format("화상 %d (%d기)", burn, #ctx.Targets))
	end
end

local function lightStar(ctx: Context, source: string)
	local gained = BattleSkillEffects.LightStar(ctx.Ally, source, ctx.Gain)
	if gained > 0 then
		ctx.Log(string.format("%s — 칠성 %d", source, BattleStatus.Stack(ctx.Status, R.STAR)))
	end
end

local SEPT_BURN = { 1, 1, 1, 1, 1, 1, 1, 10 } -- 셉텐트리오네스 타격마다 거는 화상(레이저 7발 · 강타) — 질문 2 답으로 강타 10

local attunerEffects: { [string]: Effect } = {
	-- 메그레즈: 사용 시 칠성(별마다 한 번). 적중 시 화상 3, 융해 1.
	Megrez = {
		Before = function(ctx)
			lightStar(ctx, "Megrez")
			-- 메라크가 "이전 턴에 메그레즈를 썼는지" 본다
			ctx.Ally.LastMegrezTurn = ctx.Turn
			applyMelt(ctx, 1)
			return 1
		end,
		TargetBonus = meltBonusFor("Megrez"),
		After = function(ctx)
			scorch(ctx, 3)
		end,
	},
	-- 메라크: 이전 턴에 메그레즈를 썼으면 칠성. 적중 시 화상 3, 융해 2.
	Merak = {
		Before = function(ctx)
			if ctx.Turn and ctx.Ally.LastMegrezTurn == ctx.Turn - 1 then
				lightStar(ctx, "Merak")
			end
			applyMelt(ctx, 2)
			return 1
		end,
		TargetBonus = meltBonusFor("Merak"),
		After = function(ctx)
			scorch(ctx, 3)
		end,
	},
	-- 알리오스: 사용 시 칠성. 적중 시 화상 5, 융해 5.
	Alioth = {
		Before = function(ctx)
			lightStar(ctx, "Alioth")
			applyMelt(ctx, 5)
			return 1
		end,
		TargetBonus = meltBonusFor("Alioth"),
		After = function(ctx)
			scorch(ctx, 5)
		end,
	},
	--[[
		셉텐트리오네스(강화, 칠성 7). 스테미나 60 — 모자란 만큼 체력(GridBattle 이 `HealthForStamina` 로 낸다).
		적중 시 (피해 / 100) 회복(최대 30), 화상 10 · 융해 5, 자신 화상 3, 핵융합 반응. 쓰고 나면 별을 전부 끈다.
	]]
	--[[
		2026-10-31 사용자: "대상의 화상 1당 이 스킬의 피해량 +10%(최대 400%)". 같은 날 질문 답: 레이저가 맞을 때마다 화상을 걸고 그것까지 센다
		(레이저 1씩 · 강타 10 — 질문 2 답, 뒤 타격일수록 세짐), 다 맞힌 뒤 대상의 화상을 전부 한 번 발동(화상 % 만큼 최대 체력 화염 피해, 화상은 남는다).
	]]
	Septentriones = {
		Before = function(ctx)
			applyMelt(ctx, 5)
			return 1
		end,
		-- 화상 1당 +10%(최대 400%)에 2026-11-08 [융해] 비례 피해를 더한다(같은 칸 안 합)
		TargetBonus = function(ctx, target)
			return math.min(4, 0.1 * (ctx.StatusOf(target).Burn or 0)) + meltBonusFor("Septentriones")(ctx, target)
		end,
		EachHit = function(ctx, target, hitIndex)
			BattleStatus.AddBurn(ctx.StatusOf(target), SEPT_BURN[hitIndex] or 0)
		end,
		After = function(ctx)
			if #ctx.Targets > 0 then
				local cap = ctx.Query("SeptentrionesHealCap", 30)
				local healed = ctx.Heal(ctx.Ally, math.min(cap, math.floor((ctx.TotalDealt or 0) / 100)))
				scorch(ctx, 0) -- 화상은 타격마다 걸었다(EachHit), 융해는 Before. 여기선 카드의 화상 보너스만
				for _, target in ctx.Targets do
					local burn = ctx.StatusOf(target).Burn or 0
					if target.Alive and burn > 0 then
						local amount = math.floor(target.MaxHealth * BattleStatus.BurnRatio(burn))
						-- 2026-11-06 조율자 도트 너프: 발동도 도트다 — 칼리스토 같은 DotCap 적은 한 번에 최대 체력의 DotCap 까지(전엔 우회해 화상 346 에 최대 체력 36%)
						local dotCap = if target.DefId then EnemyDefinitions.Get(target.DefId).DotCap else nil
						if dotCap then
							amount = math.min(amount, math.floor(target.MaxHealth * dotCap))
						end
						local dealt = ctx.Damage(target, amount, "Fire", true)
						ctx.Log(string.format("화상 발동 %d%% — %d 피해", burn, dealt))
					end
				end
				BattleStatus.AddBurn(ctx.Status, 3)
				if ctx.Query("SeptentrionesNoFusion", 0) < 1 then
					BattleStatus.SpendAll(ctx.Status, R.FUSION)
					ctx.Gain(R.FUSION, 1)
					ctx.Ally.FusionAge = 0
					BattleSkillEffects.ApplyFusion(ctx.Status, 0, ctx.Query("FusionTakenDrop", 0.5))
				end
				ctx.Log(string.format("셉텐트리오네스 — 체력 %d 회복 · 핵융합 반응", healed))
			end
			BattleSkillEffects.ResetStars(ctx.Ally)
		end,
	},
}

--=== 청의 검사 (조건부 획득, 2026-10-25) ===--

--[[
	[집중력](상한 1)은 `도발`로 얻고 **얻은 뒤 2턴**(혼신의 도발 +)이 지나면 사라진다 — 얻은 턴 끝은 세지 않는다.
	남은 턴은 유닛의 `ConcentrationLeft`, 얻은 턴은 `ConcentrationTurn`. 줄이는 것은 청의 검사 키트(TurnEnd).
]]
function BattleSkillEffects.GrantConcentration(ally: any, turn: number, turns: number, gain: (string, number) -> number): number
	local gained = gain(R.CONCENTRATION, 1)
	if BattleStatus.Stack(ally.Status, R.CONCENTRATION) > 0 then
		ally.ConcentrationLeft = turns
		ally.ConcentrationTurn = turn
	end
	return gained
end

local SPACECUT_BONUS = 2 -- 공간의 이해: 스킬 자체 피해 증가(+200%)

local azureBladeEffects: { [string]: Effect } = {
	Provoke = {
		After = function(ctx)
			-- 무념무상: 도발로는 집중력을 얻지 못한다(진 발도술 치명타로 얻는다)
			if ctx.Query("ProvokeNoConcentration", 0) >= 1 then
				ctx.Log("도발")
				return
			end
			BattleSkillEffects.GrantConcentration(ctx.Ally, ctx.Turn or 0, math.floor(ctx.Query("ConcentrationTurns", 2)), ctx.Gain)
			ctx.Log(string.format("도발 — 집중력 (%d턴)", ctx.Ally.ConcentrationLeft or 0))
		end,
	},
	-- 공간의 이해: 모든 집중력을 소모한다(피해 속성 True 는 스킬 표의 Element)
	-- 2026-11-06 사용자: "스킬 자체 피해 증가를 엄청 줘야" → 스킬 피해 증가 칸 +200%(턴당 피해 140 → 320, 최상위 직업 Berserker 316·월 필그림 368 과 같은 눈금)
	SpaceCut = {
		Before = function(ctx)
			BattleStatus.SpendAll(ctx.Status, R.CONCENTRATION)
			ctx.Ally.ConcentrationLeft = 0
			return 1 + SPACECUT_BONUS
		end,
	},
}

--=== 플로리스트 (2026-11-29 `직업사양_플로리스트_퍼펫티어.md`) ===--

--[[
	flos: 14종이 하나의 상태(스택 `Flos` = 가진 종류 수)에 합쳐진다. 종마다 `Flos_<이름>` 1 도 같이 둔다(어느 종인지 알아야 버프가 켜진다).
	0 이 되어도 상태는 남는다(Stacks.Flos = 0). 얻은 순서는 유닛의 FlosOrder(에델바이스가 "가장 최근 것"을 잃는다).
	종마다 켜지는 버프(보정값 출처 "flos - <이름>")는 CardEffects/Florist 의 키트가 맡는다 — 여기는 얻고 잃는 것만.
]]
function BattleSkillEffects.HasFlos(status: BattleStatus.State, kind: string): boolean
	return BattleStatus.Stack(status, R.FlosId(kind)) > 0
end

function BattleSkillEffects.FlosCount(status: BattleStatus.State): number
	return BattleStatus.Stack(status, R.FLOS)
end

-- flos 한 종을 얻는다. 이미 있으면 false
function BattleSkillEffects.GainFlos(ally: any, kind: string): boolean
	local status: BattleStatus.State = ally.Status
	if BattleSkillEffects.HasFlos(status, kind) then
		return false
	end
	status.Stacks[R.FlosId(kind)] = 1
	BattleStatus.AddStack(status, R.FLOS, 1, 14)
	ally.FlosOrder = ally.FlosOrder or {}
	table.insert(ally.FlosOrder, kind)
	return true
end

-- flos 한 종을 잃는다(에델바이스). 있었으면 true
function BattleSkillEffects.LoseFlos(ally: any, kind: string): boolean
	local status: BattleStatus.State = ally.Status
	if not BattleSkillEffects.HasFlos(status, kind) then
		return false
	end
	status.Stacks[R.FlosId(kind)] = 0
	BattleStatus.SpendStack(status, R.FLOS, 1)
	BattleStatus.RemoveBySource(status, "flos - " .. kind)
	local order = ally.FlosOrder
	if order then
		local index = table.find(order, kind)
		if index then
			table.remove(order, index)
		end
	end
	return true
end

-- 없는 flos 중 무작위 하나를 얻는다(14 면 아무것도 안 함). 얻은 종류
function BattleSkillEffects.GainRandomFlos(ally: any, rng: () -> number): string?
	local missing: { string } = {}
	for _, kind in R.FLOS_KINDS do
		if not BattleSkillEffects.HasFlos(ally.Status, kind) then
			table.insert(missing, kind)
		end
	end
	if #missing == 0 then
		return nil
	end
	local kind = missing[math.min(#missing, math.floor(rng() * #missing) + 1)]
	BattleSkillEffects.GainFlos(ally, kind)
	return kind
end

-- flos 를 0 으로: 종류를 비우고 flos 가 건 보정값을 전부 끈다(Floresco 뒤)
function BattleSkillEffects.ResetFlos(ally: any)
	local status: BattleStatus.State = ally.Status
	for _, kind in R.FLOS_KINDS do
		status.Stacks[R.FlosId(kind)] = 0
	end
	status.Stacks[R.FLOS] = 0
	ally.FlosOrder = {}
	local kept: { BattleStatus.Modifier } = {}
	for _, modifier in status.Modifiers do
		if string.sub(modifier.Source, 1, 7) ~= "flos - " then
			table.insert(kept, modifier)
		end
	end
	status.Modifiers = kept
end

--[[
	디버프 제거. "디버프" = 지속 피해(출혈·독·화상·기름) · 해로운 스택(묶임·쇼크·파상풍·낙인·경련·감극·광신·끌림·융해) ·
	해로운 보정값(가하는 −, 받는 +, 치명·명중 −, 받는 회복·버프 효율 −). 카드가 스스로 건 위험(출처 "카드:…")은 디버프로 치지 않는다.
]]
local DEBUFF_STACKS = { R.BIND, R.SHOCK, R.TETANUS, R.BRAND, R.SPASM, R.DEPOLAR, R.ZEAL, R.PULL, R.MELT }

local function harmfulModifier(modifier: BattleStatus.Modifier): boolean
	if string.sub(modifier.Source, 1, 7) == "카드:" then
		return false
	end
	local kind, value = modifier.Kind, modifier.Value
	if kind == "DamageTaken" then
		return value > 0
	end
	if
		kind == "DamageDealt"
		or kind == "CritChance"
		or kind == "CritDamage"
		or kind == "Accuracy"
		or kind == "HealDealt"
		or kind == "HealTaken"
		or kind == "BuffTaken"
		or kind == "StaminaGain"
	then
		return value < 0
	end
	return false
end

-- 모든 디버프를 지운다. 지운 가짓수
function BattleSkillEffects.ClearDebuffs(status: BattleStatus.State): number
	local removed = 0
	local dots: any = status
	for _, field in { "Bleed", "Poison", "Burn", "Oil" } do
		if dots[field] > 0 then
			dots[field] = 0
			removed += 1
		end
	end
	status.BurnIgnore = nil
	for _, id in DEBUFF_STACKS do
		if BattleStatus.SpendAll(status, id) > 0 then
			removed += 1
		end
	end
	local kept: { BattleStatus.Modifier } = {}
	for _, modifier in status.Modifiers do
		if harmfulModifier(modifier) then
			removed += 1
		else
			table.insert(kept, modifier)
		end
	end
	status.Modifiers = kept
	return removed
end

-- 디버프 하나를 1스택만 덜어 낸다(무작위 종류). 덜어 낸 것의 이름 · 없으면 nil
function BattleSkillEffects.RemoveOneDebuff(status: BattleStatus.State, rng: () -> number): string?
	local options: { { Name: string, Do: () -> () } } = {}
	local dots: any = status
	for _, field in { "Bleed", "Poison", "Burn", "Oil" } do
		if dots[field] > 0 then
			table.insert(options, {
				Name = field,
				Do = function()
					dots[field] -= 1
					if field == "Burn" and status.Burn == 0 then
						status.BurnIgnore = nil
					end
				end,
			})
		end
	end
	for _, id in DEBUFF_STACKS do
		if BattleStatus.Stack(status, id) > 0 then
			table.insert(options, {
				Name = id,
				Do = function()
					BattleStatus.SpendStack(status, id, 1)
				end,
			})
		end
	end
	for index, modifier in status.Modifiers do
		if harmfulModifier(modifier) then
			table.insert(options, {
				Name = modifier.Source,
				Do = function()
					table.remove(status.Modifiers, index)
				end,
			})
		end
	end
	if #options == 0 then
		return nil
	end
	local pick = options[math.min(#options, math.floor(rng() * #options) + 1)]
	pick.Do()
	return pick.Name
end

-- 걸려 있는 디버프 종류 수(지속 피해·해로운 스택·꽃가루·해로운 보정값의 출처 가짓수) — Ochana
function BattleSkillEffects.DebuffKinds(status: BattleStatus.State): number
	local kinds = 0
	local dots: any = status
	for _, field in { "Bleed", "Poison", "Burn", "Oil" } do
		if dots[field] > 0 then
			kinds += 1
		end
	end
	for _, id in DEBUFF_STACKS do
		if BattleStatus.Stack(status, id) > 0 then
			kinds += 1
		end
	end
	if BattleStatus.HasMark(status, R.POLLEN) then
		kinds += 1
	end
	local seen: { [string]: boolean } = {}
	for _, modifier in status.Modifiers do
		if harmfulModifier(modifier) and modifier.Source ~= "꽃가루" and not seen[modifier.Source] then
			seen[modifier.Source] = true
			kinds += 1
		end
	end
	return kinds
end

-- 메인 대상 기준 도우미(스킬 피해 증가 칸에 더한다)
local function pollenOn(ctx: Context, unit: any?): boolean
	return unit ~= nil and BattleStatus.HasMark(ctx.StatusOf(unit), R.POLLEN)
end

local function aliveTargets(ctx: Context): { any }
	local list = {}
	for _, target in ctx.Targets do
		if target.Alive then
			table.insert(list, target)
		end
	end
	return list
end

local floristEffects: { [string]: Effect } = {
	-- Daphne: 적중 시 범위 내 모든 적에게 꽃가루 · 2턴 가하는 피해량 −30% · 그로기 +10%. 사용 후 flos - Daphne
	Daphne = {
		After = function(ctx)
			for _, target in aliveTargets(ctx) do
				ctx.Mark(target, R.POLLEN)
				BattleStatus.RemoveBySource(ctx.StatusOf(target), "Daphne")
				BattleStatus.AddModifier(ctx.StatusOf(target), "DamageDealt", -0.3, 2, "Daphne")
				GroggyGauge.Add(target.Groggy, 10)
			end
			BattleSkillEffects.GainFlos(ctx.Ally, "Daphne")
			ctx.Log(string.format("Daphne — 꽃가루 %d기", #aliveTargets(ctx)))
		end,
	},
	-- Iris: 대상 꽃가루 +20% · 메인 대상 출혈 1당 +2%(최대 20%). 적중 시 출혈 5. 사용 후 flos - Iris
	Iris = {
		TargetBonus = function(ctx, target)
			local bonus = if pollenOn(ctx, target) then 0.2 else 0
			if ctx.Main then
				bonus += math.min(0.2, 0.02 * ctx.StatusOf(ctx.Main).Bleed)
			end
			return bonus
		end,
		After = function(ctx)
			for _, target in aliveTargets(ctx) do
				BattleStatus.AddBleed(ctx.StatusOf(target), 5)
			end
			BattleSkillEffects.GainFlos(ctx.Ally, "Iris")
			ctx.Log(string.format("Iris — 출혈 5 (%d기)", #aliveTargets(ctx)))
		end,
	},
	-- Lythrum: 메인 대상 꽃가루 +25% · 화상 1당 +3%(최대 40%) · 자신 flos 4종 이상 +30%. 적중 시 묶임. 사용 후 flos - Lythrum
	Lythrum = {
		TargetBonus = function(ctx, _target)
			local bonus = 0
			local main = ctx.Main
			if main then
				if pollenOn(ctx, main) then
					bonus += 0.25
				end
				bonus += math.min(0.4, 0.03 * ctx.StatusOf(main).Burn)
			end
			if BattleSkillEffects.FlosCount(ctx.Status) >= 4 then
				bonus += 0.3
			end
			return bonus
		end,
		After = function(ctx)
			for _, target in aliveTargets(ctx) do
				BattleSkillEffects.TryBind(ctx.StatusOf(target))
			end
			BattleSkillEffects.GainFlos(ctx.Ally, "Lythrum")
			ctx.Log(string.format("Lythrum — 묶임 (%d기)", #aliveTargets(ctx)))
		end,
	},
	--[[
		Flos - Floresco(강화, flos 14). 스테미나 60 — 모자란 만큼 체력(GridBattle 이 `HealthForStamina` 로 낸다).
		메인 대상 꽃가루 +30% · 화상 1당 +5%(최대 50%) · 출혈 1당 +3%(최대 30%).
		적중 시 출혈 7 · 꽃가루 제거 · 받는 피해량 +30%(2턴) · 묶임, 가장 가까운 적(메인)에게 가한 피해의 5% 아군 전체 회복·3% 보호막(상한 각 40).
		끝나면 자신의 디버프를 모두 지우고 flos 를 0 으로(만개면 하나 새로 얻는다).
	]]
	Floresco = {
		TargetBonus = function(ctx, _target)
			local main = ctx.Main
			if not main then
				return 0
			end
			local status = ctx.StatusOf(main)
			local bonus = if pollenOn(ctx, main) then 0.3 else 0
			return bonus + math.min(0.5, 0.05 * status.Burn) + math.min(0.3, 0.03 * status.Bleed)
		end,
		After = function(ctx)
			local main = ctx.Main
			for _, target in aliveTargets(ctx) do
				local status = ctx.StatusOf(target)
				BattleStatus.AddBleed(status, 7)
				BattleStatus.ClearMark(status, R.POLLEN)
				BattleStatus.RemoveBySource(status, "Floresco")
				BattleStatus.AddModifier(status, "DamageTaken", 0.3, 2, "Floresco")
				BattleSkillEffects.TryBind(status)
			end
			local onMain = if main and ctx.Dealt then ctx.Dealt[main.Id] or 0 else 0
			local cap = math.floor(ctx.Query("FlorescoCap", 40))
			local healAmount = math.min(cap, math.floor(onMain * 0.05))
			local shieldAmount = math.min(cap, math.floor(onMain * 0.03))
			for _, member in ctx.Allies do
				if member.Alive then
					ctx.Heal(member, healAmount)
					BattleStatus.AddShield(member.Status, math.floor(shieldAmount * BattleStatus.BuffScale(member.Status)))
				end
			end
			BattleSkillEffects.ClearDebuffs(ctx.Status)
			BattleSkillEffects.ResetFlos(ctx.Ally)
			-- 만개: Floresco 를 썼으면 flos 를 하나 얻는다(0 으로 돌아간 뒤)
			if BattleStatus.Stack(ctx.Status, R.BLOOM) > 0 then
				BattleSkillEffects.GainRandomFlos(ctx.Ally, ctx.Rng)
			end
			ctx.Log(string.format("Flos - Floresco — 회복 %d · 보호막 %d · flos 초기화", healAmount, shieldAmount))
		end,
	},
}

--=== 퍼펫티어 (2026-11-29 `직업사양_플로리스트_퍼펫티어.md` 2절) ===--
--[[
	[실]당 피해 증가는 스킬 피해 증가 칸(TargetBonus). 필드의 [마리오네트]는 판 위 모든 아군의 스택 합(ctx.Puppeteer.Field).
	끌어오기·추가타는 GridBattle 이 맞는 쪽 보정(받는 피해량)을 한 번 더 입히므로, 먼저 그만큼 나눠 원래 몫으로 만든다(rawOf).
	실과 본능·옥죄임·환락의 춤의 [출혈]은 BattleStatus.AddBleed → 앞뒤 비교(watch)가 `Status` 훅을 쏜다(실밥 꿰매기).
]]
local function threadOf(ctx: Context): number
	return BattleStatus.Stack(ctx.Status, R.THREAD)
end

local function rawOf(ctx: Context, target: any, dealt: number): number
	local def = math.max(0.05, 1 + BattleStatus.TakenRatio(ctx.StatusOf(target), "Physical", nil, nil, nil, "Curse"))
	return dealt / def
end

local puppeteerEffects: { [string]: Effect } = {
	ThreadInstinct = {
		TargetBonus = function(ctx, _target)
			return 0.25 * threadOf(ctx)
		end,
		After = function(ctx)
			for _, target in aliveTargets(ctx) do
				BattleStatus.AddBleed(ctx.StatusOf(target), 2)
			end
			ctx.Log(string.format("실과 본능 — 출혈 2 (%d기)", #aliveTargets(ctx)))
		end,
	},
	-- 옥죄임: 범위 내 가장 가까운 적을 앞열로 끌어와 2×4 + 8(마지막 타 = 필드 마리오네트당 +10%)로 옥죈다. 끌어온 몫은 첫 두 타(7×2)의 평균 피해를 기준으로 비례해 넣는다
	Constrict = {
		TargetBonus = function(ctx, _target)
			return 0.3 * threadOf(ctx)
		end,
		After = function(ctx)
			local tools = ctx.Puppeteer
			if not tools then
				return
			end
			local target = tools.Nearest(aliveTargets(ctx))
			if not target then
				return
			end
			local moved = tools.PullFront(target)
			local first = if ctx.Dealt then ctx.Dealt[target.Id] or 0 else 0
			if first <= 0 then
				return
			end
			local unit = rawOf(ctx, target, first) / 14 -- 첫 두 타 = 기본 7 × 2
			local last = 1 + 0.1 * tools.Field()
			local steps = { 2, 2, 2, 2, 8 * last }
			local sum = 0
			for _, base in steps do
				if not target.Alive then
					break
				end
				sum += ctx.Damage(target, unit * base, "Physical", true, nil, "Curse")
			end
			ctx.Log(string.format("옥죄임 — %s 을(를) 앞으로 %d칸 끌어와 옥죄었다(+%d)", target.Name, moved, sum))
		end,
	},
	-- 환락의 춤: 최종 피해 = 필드 마리오네트당 +12.5%. 그 증가분의 절반(카드가 늘림)만큼 자신·퍼펫 회복, 퍼펫이 추가로 두 번 공격
	RevelDance = {
		Before = function(ctx)
			local tools = ctx.Puppeteer
			return 1 + 0.125 * (if tools then tools.Field() else 0)
		end,
		TargetBonus = function(ctx, _target)
			return 0.5 * threadOf(ctx)
		end,
		After = function(ctx)
			local tools = ctx.Puppeteer
			for _, target in aliveTargets(ctx) do
				BattleStatus.AddBleed(ctx.StatusOf(target), 5)
			end
			if not tools then
				return
			end
			local inc = 0.125 * tools.Field()
			local total = ctx.TotalDealt or 0
			if inc > 0 and total > 0 then
				local amount = total * inc / (1 + inc) * ctx.Query("RevelHeal", 0.5)
				local scaled = math.floor(amount * math.max(0, 1 + BattleStatus.Total(ctx.Status, "HealDealt")))
				local healed = ctx.Heal(ctx.Ally, scaled)
				for _, puppet in tools.Puppets() do
					healed += ctx.Heal(puppet, scaled)
				end
				ctx.Log(string.format("환락의 춤 — 피해 증가분의 절반으로 회복 %d", healed))
			end
			-- 퍼펫이 추가로 두 번 더 공격한다(한 타 평균 피해 × 퍼펫의 가하는 피해 보정)
			local target = if ctx.Main and ctx.Main.Alive then ctx.Main else aliveTargets(ctx)[1]
			local hits = math.max(1, ctx.HitCount or 1)
			if target and total > 0 then
				for _, puppet in tools.Puppets() do
					local mult = math.max(0, 1 + BattleStatus.Total(puppet.Status, "DamageDealt"))
					for _ = 1, 2 do
						if target.Alive then
							ctx.Damage(target, rawOf(ctx, target, total / hits) * mult, "Physical", true, nil, "Curse")
						end
					end
				end
			end
			ctx.Log("환락의 춤 — 출혈 5" .. (if #tools.Puppets() > 0 then ", 퍼펫 추가 공격 2" else ""))
		end,
	},
	-- 모조: 퍼펫을 세우고 [실] 1(상한 2, 「세 번째 줄」 3)
	Mimic = {
		After = function(ctx)
			local tools = ctx.Puppeteer
			if not tools then
				return
			end
			local made, why = tools.Imitate()
			if made > 0 then
				BattleStatus.AddStack(ctx.Status, R.THREAD, 1, math.floor(ctx.Query("ThreadCap", 2)))
			else
				ctx.Log("모조 실패 — " .. (why or "?"))
			end
		end,
	},
	-- 풀기: 묶인 마리오네트를 모두 푼다(스택은 유지)
	Unbind = {
		After = function(ctx)
			local tools = ctx.Puppeteer
			if tools then
				tools.Release()
			end
		end,
	},
}

--=== 공용 (모든 직업) ===--

--[[
	가드와 명상. 요청받은 수치를 그대로 쓴다.

	  가드  이번 턴 받는 피해 70% 감소
	  명상  이번 턴 받는 피해 25% 증가, 스테미나 30 즉시 회복

	"이번 턴"이라 Turns = 1이다. `EndTurn`이 한 번 깎으면 사라진다.
]]
local commonEffects: { [string]: Effect } = {
	Guard = {
		After = function(ctx)
			BattleStatus.AddModifier(ctx.Status, "DamageTaken", -0.7, 1, "가드")
			ctx.Log("가드 — 이번 턴 받는 피해 70% 감소")
		end,
	},
	Meditate = {
		After = function(ctx)
			BattleStatus.AddModifier(ctx.Status, "DamageTaken", 0.25, 1, "호흡")
			local gained = ctx.RestoreStamina(30)
			-- `%%`로 이스케이프해야 한다. `25%`로 두면 string.format이 변환 지시자로 읽는다.
			ctx.Log(string.format("호흡 — 스테미나 +%d, 이번 턴 받는 피해 25%% 증가", gained))
		end,
	},
}

--=== 표 ===--

local effects: { [string]: Effect } = {}

local function register(source: { [string]: Effect })
	for id, effect in source do
		effects[id] = effect
	end
end

register(musicianEffects)
register(duelistEffects)
register(quasarEffects)
register(pulsarEffects)
register(wallPilgrimEffects)
register(wallMasonEffects)
register(wallBreakerEffects)
register(alchemistEffects)
register(berserkerEffects)
register(attunerEffects)
register(azureBladeEffects)
register(floristEffects)
register(puppeteerEffects)
register(commonEffects)

function BattleSkillEffects.Get(skillId: string): Effect?
	return effects[skillId]
end

--[[
	이 직업이 **지금 쓸 수 있는 강화 스킬**의 Id. 조건이 안 차면 nil.

	3번을 갈아 끼우지 않고, 3번 오른쪽에 버튼이 하나 더 생긴다(요청). 그래서
	"바꿔치기"가 아니라 "추가로 열린다"는 뜻의 이름을 쓴다.
]]
function BattleSkillEffects.UpgradeFor(classId: string, status: BattleStatus.State, query: ((string, number) -> number)?): string?
	if classId == "Attuner" then
		-- 칠성이 상한(7, 알코르 카드면 8)에 닿으면
		local need = if query then query(R.STAR .. "Cap", ClassResources.Cap(R.STAR) or 7) else ClassResources.Cap(R.STAR) or 7
		return if BattleStatus.Stack(status, R.STAR) >= need then "Septentriones" else nil
	elseif classId == "Florist" then
		-- flos 14종을 모두 가지면 Floresco 가 열린다
		return if BattleStatus.Stack(status, R.FLOS) >= 14 then "Floresco" else nil
	elseif classId == "AzureBlade" then
		-- 도발은 방어와 다른 특별한 스킬 — 늘 열려 있다
		return "Provoke"
	elseif classId == "Duelist" then
		-- 준비 자세를 잡은 다음 턴에만 연계가 열린다.
		return if BattleStatus.Stack(status, R.READY) >= 1 then "PointBlank" else nil
	elseif classId == "Musician" then
		return if totalNotes(status) >= 16 then "CrescendoAlForte" else nil
	elseif classId == "Alchemist" then
		local bottles = BattleStatus.Stack(status, R.POISON_BOTTLE)
			+ BattleStatus.Stack(status, R.FIRE_BOTTLE)
			+ BattleStatus.Stack(status, R.OIL_BOTTLE)
		return if bottles >= 3 then "Poisoning" else nil
	elseif classId == "Berserker" then
		-- 종막 - 참살: 늘 열려 있다. 규율·혼돈 둘 다 10 이면 진짜, 아니면 약식(상태만 바꿈)
		local full = BattleStatus.Stack(status, R.DISCIPLINE) >= 10 and BattleStatus.Stack(status, R.CHAOS) >= 10
		return if full then "Carnage" else "CarnageSwap"
	elseif classId == "WallBreaker" then
		--[[
			제 살 깎기는 조건이 없다. md가 조건을 적지 않았고, 이것이 이 직업이
			[허물 벽]을 마련하는 유일한 수단이라 항상 열려 있어야 한다.
		]]
		return "SelfCarve"
	end
	return nil
end

--[[
	지금 이 스킬이 화면에 뭐라고 보여야 하는지. 바뀔 게 없으면 nil.

	같은 슬롯에서 **모드만** 달라지는 것에 쓴다. 지금은 퀘이사 붕괴뿐이다
	(차징 중인지 발동 차례인지 버튼에 보여야 한다).
]]
--[[
	같은 자리에서 **다른 스킬로 바뀌는** 것(청의 검사 [집중력]: 1번 → 집중 베기, 3번 → 공간의 이해).
	바뀔 게 없으면 nil. 표시 이름만 바뀌는 `DisplayName` 과 달리 판정·재사용 대기가 통째로 그 스킬 것이 된다.
]]
local FOCUS_SWAPS: { [string]: string } = { ScabbardStrike = "FocusCut", IaidoPeak = "SpaceCut" }

-- 결투사 방어 태세: 1·2번이 결투 신청·강제 결투 응수로 바뀐다
local DUEL_DEFENSE_SWAPS: { [string]: string } = { FrontBackPierce = "DuelChallenge", TripleThrust = "ForcedDuel" }

-- 전쟁광 폭동: 질서 셋 자리가 폭동 셋으로
local RIOT_SWAPS: { [string]: string } = { Tajo = "Slam", Reves = "Upswing", Estocada = "Kaibyaku" }

function BattleSkillEffects.SwapFor(classId: string, status: BattleStatus.State, skillId: string): string?
	if classId == "AzureBlade" and BattleStatus.Stack(status, R.CONCENTRATION) > 0 then
		return FOCUS_SWAPS[skillId]
	elseif classId == "Duelist" and BattleStatus.Stack(status, R.STANCE_ATTACK) <= 0 then
		return DUEL_DEFENSE_SWAPS[skillId]
	elseif classId == "Berserker" and BattleStatus.Stack(status, R.RIOT) > 0 then
		return RIOT_SWAPS[skillId]
	end
	return nil
end

function BattleSkillEffects.DisplayName(skillId: string, status: BattleStatus.State): string?
	if skillId == "Collapse" and BattleStatus.Stack(status, R.CHARGE) > 0 then
		return string.format("붕괴 발동 (차징 %d턴)", math.clamp(BattleStatus.Stack(status, R.CHARGE) - 1, 1, 3))
	end
	return nil
end

-- 효과가 붙어 있는 스킬 Id 전부. 테스트가 스킬 표와 대조하는 데 쓴다.
function BattleSkillEffects.Ids(): { string }
	local ids: { string } = {}
	for id in effects do
		table.insert(ids, id)
	end
	table.sort(ids)
	return ids
end

--[[
	전투를 시작할 때 자원을 채운다. 패시브에 적힌 초기값이다.
]]
function BattleSkillEffects.ApplyStartingStacks(status: BattleStatus.State, classId: string): ()
	for id, amount in ClassResources.StartingStacks(classId) do
		BattleStatus.AddStack(status, id, amount, ClassResources.Cap(id))
	end
	-- 결투사는 공격 태세로 시작한다. 보정값은 키트가 건다(SetStance 주석).
	if classId == "Duelist" then
		BattleSkillEffects.SetStance(status, true)
	end
end

return BattleSkillEffects
