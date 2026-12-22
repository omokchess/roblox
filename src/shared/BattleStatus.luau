--!strict
--[[
	BattleStatus — 유닛 하나가 지고 있는 **상태이상·자원·보정값** 전부.

	사양 출처: `상태이상.md` (지속 피해·보호막 정의), `유저 아이디어(직업).md` (직업 자원)

	--------------------------------------------------------------------------
	왜 따로 뺐나

	`GridBattle`은 원래 Health·Power·Groggy만 알았다. 그래서 어떤 스킬도 "버프를
	건다 / 자원을 쌓는다 / 3턴 뒤에 풀린다"를 표현할 수 없었고, 직업 스킬 절반이
	피해 0인 껍데기로 남아 있었다.

	이 모듈은 그 껍데기를 채우기 위한 것이며, **순수 계산만** 한다. Roblox 타입을
	쓰지 않으므로 Lune 테스트에서 그대로 돌아간다.

	--------------------------------------------------------------------------
	담는 것 네 가지

	  1. 보호막    추가 HP. 피해를 먼저 먹는다.
	  2. 지속 피해 출혈·독·화상·기름. 규칙은 전부 `상태이상.md`에서 왔다.
	  3. 스택      직업 자원. 음표·집중·질량·광신·벽·허물 벽·감극·공명·약재…
	               이름만 다르고 동작이 같아 하나의 표로 다룬다.
	  4. 보정값    기한이 있는 ±%. 같은 종류가 여럿이면 **합산**한다.

	--------------------------------------------------------------------------
	지속 피해 규칙 (`상태이상.md` 그대로)

	  출혈  매 턴 지금 체력의 2% 물리 피해(2026-11-06, 옛 5%). 턴 종료 시 1 감소.
	  독    매 턴 (독 수치)만큼 고정 피해. 턴 종료 시 3 감소.
	  화상  매 턴 최대 체력 × (2% + 0.1% × 화상 수치) 화염 피해(2026-11-06). 턴 종료 시 1 감소.
	  기름  화염 속성으로 받는 피해 50% 증가. (남은 턴 수로 관리)

	**세 가지 모두 이 효과로는 죽지 않는다.** 그래서 `Tick`은 피해량을 돌려주기만
	하고, 체력을 깎는 것은 `GridBattle`이 "죽지 않게" 처리한다.
]]

local BattleStatus = {}

-- 출혈 한 번이 주는 피해: 지금 체력의 2%(옛 5%).
BattleStatus.BLEED_MAX_HEALTH_RATIO = 0.02 -- 2026-11-06 체퍼댐 대폭 너프: 5% → 2%
-- 턴 종료 시 각 지속 피해가 빠지는 양.
BattleStatus.BLEED_DECAY = 1
BattleStatus.POISON_DECAY = 3
BattleStatus.BURN_DECAY = 1
-- 기름이 화염 피해를 키우는 비율.
BattleStatus.OIL_FIRE_BONUS = 0.5

--[[
	피해 속성.

	  Physical  물리. 대부분의 스킬과 출혈.
	  Fire      화염. 기름과 맞물린다.
	  True      고정. 어떤 보정도 받지 않는다(독, 개발용 고정 피해).
]]
export type Element = "Physical" | "Fire" | "True"

--[[
	스킬 속성 꼬리표(2026-11-29 사양 4-1). 피해 종류(Element)와 **별개**다 — 지금은 저항·기름이 보지 않고,
	속성별 가하는/받는 피해량 보정(Modifier.Attr)·카드 훅(info.Attr)만 본다. 저항은 나중.
	지속 피해(화상·출혈·독 틱, 융해 터짐)는 꼬리표가 없다(nil).
]]
export type Attr = "Fire" | "Nature" | "Physical" | "Water" | "Dark" | "Holy" | "Curse" | "Arcane"
BattleStatus.ATTRS = { "Fire", "Nature", "Physical", "Water", "Dark", "Holy", "Curse", "Arcane" }

--[[
	기한이 있는 보정값의 종류.

	모두 **비율**이다(0.2 = 20%).
]]
export type ModifierKind =
	"DamageDealt" -- 주는 피해
	| "DamageTaken" -- 받는 피해
	| "CritChance" -- 치명타 확률
	| "CritDamage" -- 치명타 피해
	| "ParryWindow" -- 패링·방어 판정 폭
	| "Accuracy" -- 명중률
	| "HealTaken" -- 받는 회복량
	| "BuffTaken" -- 받는 버프 효율
	| "AutoParry" -- 자동 패링 확률 (QTE 를 못 막았을 때 이 확률로 패링)
	| "StaminaGain" -- 스테미나 획득량(매 턴 회복·명상)
	| "HealDealt" -- 주는 회복량
	| "ParryForgive" -- 패링 QTE 에서 실수를 이만큼 더 성공으로 봐준다(결투사 간파·집중·연계). 합산
	| "Faith" -- 신앙심(평면 수치). 퍼펫티어 「성사」가 방어력 증가를 이것으로 바꾼다. 효과 신앙심 = 유닛 신앙심 + 이 합
	| "BoostNull" -- 0 보다 크면 이 유닛의 [가하는 피해량] 증가(양수 항)가 0 으로 친다(강제 결투 응수)
	| "Spore" -- [포자] 쌓인 수. 5마다 받는 피해 한 대에 +1(AddSpore·SporeBonus). 2턴을 다시 세므로 안 쌓으면 한꺼번에 사라짐
	| "Mud" -- [진흙]. 있는 동안 한 턴에 한 칸까지만 옮길 수 있음(GridBattle moveBlocked)
	| "Pierce" -- [방어관통](퀘이사, 2026-12-21): 비율. 맞는 적의 [받는 피해량] 감소·보호막을 그만큼 무시(GridBattle damageUnit)
	| "GravityCap" -- [중력] 상한 돌파(퀘이사 특이점): 합이 상한에 더해짐

export type Modifier = {
	Kind: ModifierKind,
	Value: number,
	-- 남은 턴. -1이면 전투가 끝날 때까지.
	Turns: number,
	-- 로그·UI에 띄울 이름. 어떤 스킬이 걸었는지 알아보려고 둔다.
	Source: string,
	-- 있으면 그 속성 타격에만 센다(DamageDealt·DamageTaken 의 "[속성] 가하는/받는 피해량"). 없으면 모든 타격(옛 동작)
	Attr: string?,
}

export type State = {
	Shield: number,
	Bleed: number,
	Poison: number,
	Burn: number,
	-- 화상을 건 연금술사의 저항 무시(맹독성 물질). 연금술사가 걸 때마다 갱신, 화상이 다 타면 지움
	BurnIgnore: number?,
	Oil: number,
	-- 지속 피해(출혈·독·화상·기름)가 걸리지 않는다(칼리스토 2페이즈~). [융해]는 GridBattle 이 잠깐 풀고 터뜨린다
	DotImmune: boolean?,
	Stacks: { [string]: number },
	-- 퍼펫티어 「성사」: 켜져 있으면 새로 거는 [받는 피해량] 감소(방어력 증가, 속성 없음·가드 제외)가 같은 수의 신앙심(Faith 보정)으로 바뀐다
	DefenseToFaith: boolean?,
	-- 다시 걸리지 않는 남은 턴(파상풍 터진 뒤 2턴, 경련 사라진 뒤 3턴). EndTurn 이 줄인다
	Immune: { [string]: number }?,
	Modifiers: { Modifier },
}

-- 지속 피해 한 턴치를 정리한 결과. GridBattle이 이걸 받아 체력을 깎는다.
export type TickResult = {
	-- 속성별 피해량. 이 피해로는 죽지 않는다.
	Physical: number,
	Fire: number,
	True: number,
	-- 로그에 남길 줄. 비어 있으면 이번 턴에 지속 피해가 없었다는 뜻이다.
	Notes: { string },
}

function BattleStatus.New(): State
	return {
		Shield = 0,
		Bleed = 0,
		Poison = 0,
		Burn = 0,
		Oil = 0,
		Stacks = {},
		Modifiers = {},
	}
end

--=== 스택 ===--

--[[
	카드 등급 배율(2026-12-11 사용자 C4: "0.75 / 1.0 / 1.35로 하고, 버프나 그런 것들 수치도 저 공식 따라가도록").
	GridBattle 이 카드 한 장을 해소하는 동안만 Scale 을 그 등급 배율로 두고 끝나면 1 로 되돌린다(해소 중엔 양보하지 않아 다른 전투와 섞이지 않는다).
	따라가는 것: 보정값(아래 SCALED_KINDS) · 보호막 · 출혈·독·화상 · 적에게 거는 상태 스택(SCALED_STACKS) · 회복(GridBattle heal).
	따라가지 않는 것: 직업 자원(분노·음표·칠성 …) · 지속 턴 · 표식·묶임 같은 켜고 끄는 것 · 빼는 양(음수).
	정수 수치는 반올림(동 ×0.75 라도 1 은 1).
]]
BattleStatus.Scale = 1
local SCALED_KINDS: { [string]: boolean } = {
	DamageDealt = true,
	DamageTaken = true,
	CritChance = true,
	CritDamage = true,
	Accuracy = true,
	HealTaken = true,
	BuffTaken = true,
	StaminaGain = true,
	HealDealt = true,
	Faith = true,
	AutoParry = true,
}
-- ClassResources 의 적에게 거는 상태 스택(광신·낙인·파상풍·쇼크·경련·감극·끌림·융해·성위)
local SCALED_STACKS: { [string]: boolean } = {
	Zeal = true,
	Brand = true,
	Tetanus = true,
	Shock = true,
	Spasm = true,
	Depolar = true,
	Pull = true,
	Melt = true,
	Seongwi = true,
}
-- 늘리는 정수 수치에 배율(반올림). 배율 1 이거나 빼는 양이면 그대로
local function scaled(amount: number): number
	if BattleStatus.Scale == 1 or amount <= 0 then
		return amount
	end
	return math.floor(amount * BattleStatus.Scale + 0.5)
end

--[[
	스택을 쌓는다. cap이 있으면 그 값에서 멈춘다.

	**상한을 부르는 쪽이 넘긴다.** 자원마다 상한이 다르고(음표는 박자표에 따라
	4/8/16, 집중은 10, 질량은 20…) 그 규칙은 직업 쪽 관심사이기 때문이다.
	`유저 아이디어(직업).md` 규격의 "스택은 반드시 상한이 있을 것"은 부르는 쪽에서 지킨다.
]]
function BattleStatus.AddStack(state: State, id: string, amount: number, cap: number?): number
	if SCALED_STACKS[id] then
		amount = scaled(amount)
	end
	local next_ = (state.Stacks[id] or 0) + amount
	if cap then
		next_ = math.min(next_, cap)
	end
	state.Stacks[id] = math.max(0, math.floor(next_))
	return state.Stacks[id]
end

function BattleStatus.Stack(state: State, id: string): number
	return state.Stacks[id] or 0
end

--[[
	스택을 쓴다. 가진 만큼만 빠지고, **실제로 쓴 양**을 돌려준다.

	"소모한 스택 1당 피해 +N%"류 스킬이 많아서, 요청량이 아니라 실제 소모량을
	알아야 계산이 맞는다.
]]
function BattleStatus.SpendStack(state: State, id: string, amount: number): number
	local have = state.Stacks[id] or 0
	local spent = math.min(have, math.max(0, math.floor(amount)))
	state.Stacks[id] = have - spent
	return spent
end

-- 스택을 전부 쓴다. 소모한 양을 돌려준다.
function BattleStatus.SpendAll(state: State, id: string): number
	local have = state.Stacks[id] or 0
	state.Stacks[id] = 0
	return have
end

--=== 보정값 ===--

--[[
	보정값을 붙인다. 같은 종류가 이미 있어도 **합쳐지지 않고 따로 쌓인다** —
	기한이 서로 다르기 때문이다. 합산은 조회할 때(`Total`) 한다.
]]
-- attr: "[속성] 가하는/받는 피해량"이면 속성 Id(BattleStatus.ATTRS). 그 속성 타격에만 센다
function BattleStatus.AddModifier(state: State, kind: ModifierKind, value: number, turns: number, source: string, attr: string?): ()
	if SCALED_KINDS[kind] then
		value *= BattleStatus.Scale
	end
	if state.DefenseToFaith and kind == "DamageTaken" and value < 0 and attr == nil and source ~= "가드" then
		-- 방어력 +1%p → 신앙심 +1 (사양 4-7 #14)
		kind, value = "Faith", math.floor(-value * 100 + 0.5)
	end
	table.insert(state.Modifiers, { Kind = kind, Value = value, Turns = turns, Source = source, Attr = attr })
end

-- [포자](숲 몹): 쌓인 수를 보정값 하나에 담고 2턴을 다시 센다. 5마다 받는 피해 +1은 GridBattle.damageUnit 이 SporeBonus 로 더한다
BattleStatus.SPORE_TURNS = 3 -- 걸린 턴 끝에 1 줄어 다음 두 턴을 간다
BattleStatus.SPORE_STEP = 5
function BattleStatus.AddSpore(state: State, amount: number): number
	local total = BattleStatus.Total(state, "Spore") + amount
	BattleStatus.RemoveBySource(state, "포자")
	BattleStatus.AddModifier(state, "Spore", total, BattleStatus.SPORE_TURNS, "포자")
	return total
end

function BattleStatus.SporeBonus(state: State): number
	return math.floor(BattleStatus.Total(state, "Spore") / BattleStatus.SPORE_STEP)
end

--[[
	같은 출처로 걸린 보정값을 모두 뗀다.

	태세(공격/방어)처럼 **하나만 켜져 있어야 하는** 것에 쓴다. 바꿀 때 이전 것을
	떼지 않으면 두 태세가 동시에 걸려 수치가 겹친다.
]]
function BattleStatus.RemoveBySource(state: State, source: string): ()
	local kept: { Modifier } = {}
	for _, modifier in state.Modifiers do
		if modifier.Source ~= source then
			table.insert(kept, modifier)
		end
	end
	state.Modifiers = kept
end

--[[
	그 종류의 보정값 합계. 속성 꼬리표가 붙은 보정값(Modifier.Attr)은 attr 이 같을 때만 센다 —
	attr 를 안 주면(속성 없는 질의) 꼬리표 없는 것만 센다(옛 동작 그대로).
]]
function BattleStatus.Total(state: State, kind: ModifierKind, attr: string?): number
	local total = 0
	for _, modifier in state.Modifiers do
		if modifier.Kind == kind and (modifier.Attr == nil or modifier.Attr == attr) then
			total += modifier.Value
		end
	end
	return total
end

-- [받는 버프 효율] 배율(1 + 합, 0 아래로는 안 내려감). 이로운 수치 보정·보호막을 거는 쪽이 곱한다
function BattleStatus.BuffScale(state: State): number
	return math.max(0, 1 + BattleStatus.Total(state, "BuffTaken"))
end

--[[
	속성 연계 표식(사양 4-2 "속성 표식 자료 한 꼴"). 맞는 쪽 상태에 붙는다: 스택 1(Max) + 기한 있는 [속성] 받는 피해량 보정값(Source = 표식 이름).
	  Turns      지속(다시 걸면 갱신)
	  Taken      속성 → 받는 피해량 비율
	  ConsumeOn  이 속성 스킬에 맞으면 스킬 하나의 타격이 다 끝난 뒤 한 번 제거
	  OnConsume  제거될 때 거는 것(Burn)
	다음 표식은 이 표에 한 줄을 더하면 된다. 지속이 끝나면 스택은 GridBattle.EndTurn 이 비운다(MARK_SOURCES).
]]
export type Mark = { Id: string, Source: string, Turns: number, Taken: { [string]: number }, ConsumeOn: string?, OnConsume: { Burn: number? }? }
BattleStatus.MARKS = {
	Pollen = {
		Id = "Pollen",
		Source = "꽃가루",
		Turns = 3,
		Taken = { Nature = 0.2, Fire = 0.7 },
		ConsumeOn = "Fire",
		OnConsume = { Burn = 3 },
	},
} :: { [string]: Mark }

function BattleStatus.HasMark(state: State, id: string): boolean
	return (state.Stacks[id] or 0) > 0
end

-- 표식을 건다(이미 있으면 기한만 갱신). 이미 있었는지를 돌려준다
function BattleStatus.ApplyMark(state: State, id: string, turns: number?): boolean
	local mark = BattleStatus.MARKS[id]
	local had = BattleStatus.HasMark(state, id)
	BattleStatus.RemoveBySource(state, mark.Source)
	state.Stacks[id] = 1
	for attr, value in mark.Taken do
		BattleStatus.AddModifier(state, "DamageTaken", value, math.max(1, math.floor(turns or mark.Turns)), mark.Source, attr)
	end
	return had
end

function BattleStatus.ClearMark(state: State, id: string): ()
	local mark = BattleStatus.MARKS[id]
	BattleStatus.RemoveBySource(state, mark.Source)
	state.Stacks[id] = 0
end

--=== 보호막 ===--

-- 유닛 하나가 가질 수 있는 보호막 합의 상한(2026-11-08 사용자). 넘친 몫은 버린다
BattleStatus.SHIELD_CAP = 50

function BattleStatus.AddShield(state: State, amount: number): number
	state.Shield = math.clamp(state.Shield + math.floor(scaled(amount)), 0, BattleStatus.SHIELD_CAP)
	return state.Shield
end

--[[
	보호막으로 피해를 먼저 먹는다. (흡수량, 남은 피해)를 돌려준다.
	`상태이상.md`: "(보호막 수치)만큼 추가 HP를 얻는다."
]]
function BattleStatus.Absorb(state: State, amount: number): (number, number)
	local absorbed = math.min(state.Shield, math.max(0, amount))
	state.Shield -= absorbed
	return absorbed, math.max(0, amount - absorbed)
end

--=== 지속 피해 ===--

function BattleStatus.AddBleed(state: State, amount: number): number
	if state.DotImmune and amount > 0 then
		return state.Bleed
	end
	state.Bleed = math.max(0, state.Bleed + math.floor(scaled(amount)))
	return state.Bleed
end

function BattleStatus.AddPoison(state: State, amount: number): number
	if state.DotImmune and amount > 0 then
		return state.Poison
	end
	state.Poison = math.max(0, state.Poison + math.floor(scaled(amount)))
	return state.Poison
end

function BattleStatus.AddBurn(state: State, amount: number, ignore: number?): number
	if state.DotImmune and amount > 0 then
		return state.Burn
	end
	state.Burn = math.min(BattleStatus.BURN_MAX_STACK, math.max(0, state.Burn + math.floor(scaled(amount))))
	if ignore and ignore > 0 then
		state.BurnIgnore = ignore
	end
	return state.Burn
end

-- 기름은 남은 턴으로 관리한다. 여러 번 걸면 더 긴 쪽이 남는다.
function BattleStatus.AddOil(state: State, turns: number): number
	if state.DotImmune and turns > 0 then
		return state.Oil
	end
	state.Oil = math.max(state.Oil, math.floor(turns))
	return state.Oil
end

--[[
	이번 턴의 지속 피해를 정산한다. **체력은 건드리지 않는다** — 돌려준 값을
	`GridBattle`이 "죽지 않게" 적용한다(`상태이상.md`: "이 효과로 사망할 수 없다").

	감소는 여기서 함께 처리한다. 피해를 준 뒤 줄어드는 순서다.
]]
-- health: 지금 체력(출혈은 2026-10-04 리워크로 지금 체력 비례). 없으면 최대 체력
-- bleedRatio: 출혈 비율 바꿈(칼리스토 3% — 2026-11-06 개선안 6절). 없으면 BLEED_MAX_HEALTH_RATIO
function BattleStatus.TickDots(state: State, maxHealth: number, health: number?, bleedRatio: number?): TickResult
	local result: TickResult = { Physical = 0, Fire = 0, True = 0, Notes = {} }

	if state.Bleed > 0 then
		local damage = math.floor((health or maxHealth) * (bleedRatio or BattleStatus.BLEED_MAX_HEALTH_RATIO))
		result.Physical += damage
		table.insert(result.Notes, string.format("출혈 %d (%d 피해)", state.Bleed, damage))
		state.Bleed = math.max(0, state.Bleed - BattleStatus.BLEED_DECAY)
	end

	if state.Poison > 0 then
		-- 독은 수치 그대로가 피해다. 그래서 감소가 3으로 크다.
		result.True += state.Poison
		table.insert(result.Notes, string.format("독 %d (%d 피해)", state.Poison, state.Poison))
		state.Poison = math.max(0, state.Poison - BattleStatus.POISON_DECAY)
	end

	if state.Burn > 0 then
		local damage = math.floor(maxHealth * BattleStatus.BurnRatio(state.Burn))
		result.Fire += damage
		table.insert(result.Notes, string.format("화상 %d (최대 체력 %.1f%% · %d 피해)", state.Burn, BattleStatus.BurnRatio(state.Burn) * 100, damage))
		state.Burn = math.max(0, state.Burn - BattleStatus.BURN_DECAY)
		if state.Burn == 0 then
			state.BurnIgnore = nil
		end
	end

	if state.Oil > 0 then
		state.Oil -= 1
	end

	return result
end

--=== 턴 넘기기 ===--

--[[
	기한이 있는 보정값을 한 턴 깎고, 다 된 것을 버린다.
	Turns == -1은 전투가 끝날 때까지 남는다.
]]
function BattleStatus.TickModifiers(state: State): ()
	local kept: { Modifier } = {}
	for _, modifier in state.Modifiers do
		if modifier.Turns < 0 then
			table.insert(kept, modifier)
		elseif modifier.Turns > 1 then
			modifier.Turns -= 1
			table.insert(kept, modifier)
		end
		-- Turns == 1이면 이번 턴이 마지막이었으므로 버린다.
	end
	state.Modifiers = kept
end

--=== 피해 계산 ===--

--[[
	피해 공식(2026-11-02 사용자 지시, 11-06 확정·칸 안 곱연산 답). **전투의 피해 계산은 전부 이 절에서 나온다.**
	코드 안에서는 모두 비율(0.2 = 20%)로 다룬다 — 지시문의 `/100` 은 "퍼센트 값"이라는 뜻일 뿐이다.

	  1) base = 스킬 기본 피해 × (1 + 무기)
	  2) flat = base × (1 + 가하는 피해량)            버프: 전투 중 얻는 [가하는 피해량] · 카드로 얻는 것
	  3) dmg  = flat × (1 + 스킬 피해 증가) × (1 + 받는 피해량)
	  4) 치명타 = dmg × (2 + 치명타 피해량)           기본 200%. 확률 100% 초과분은 치명타 피해량으로 넘어간다(GridBattle)

	**칸 안도 곱연산**(2026-11-06 사용자: 같은 칸의 보정 하나하나가 각각 (1 + x) 로 곱해진다. 무기 칸·가하는 피해량 칸·스킬 칸은 항목 목록을 받는다).
	단 **받는 피해량(def) 칸은 더한다**: 맞는 쪽의 [받는 피해량] 합 + 속성 저항(음수) + 기름의 화염 +50% + 보스 과부하 — 한 칸에 모두 더한다
	(그래서 화염 저항 90% 인 적이 기름을 쓰면 ×0.1 이 아니라 1 + 0.5 − 0.9 = ×0.6). 치명타 피해량도 한 항(합)이다.

	공식 밖 곱연산(`Mult`): QTE 등급 배율 · 카드의 스킬 배율(기본 피해량 60% 감소 …) · 디버그 배율.
	파상풍(수치 1당 ×0.85)은 가하는 피해량 칸의 한 항(0.85^n − 1)으로 들어간다. 고정 피해(True)는 def 의 [받는 피해량]·저항을 받지 않는다.
	손 계산 예시는 PrototypeTests "피해 공식" 절.
]]

-- 치명타 기본 배율: 200%(2026-11-02 사용자 "dmg × (2 + crit_dmg/100)" — 옛 150%)
BattleStatus.CRIT_MULTIPLIER = 2
-- 무기 공격력 1당 스킬 피해 +1%(2026-11-06 사용자: 글자 그대로. 옛 평면 합이 아니라 전체 피해가 절반 아래로 내려가는 것을 알고 고름)
BattleStatus.WEAPON_PERCENT_PER_POWER = 1
-- 파상풍 한 칸당 주는 피해 곱(2026-10-04 월 필그림 리워크)
BattleStatus.TETANUS_DAMAGE = 0.85 -- 2026-11-06 0.8 → 0.85 (파상풍·쇼크 약화)
-- 월 필그림 디버프 합산 한도(2026-12-20): 셋이 겹쳐 한 적에게 받는 피해 +105%·주는 피해 −80% 까지 가던 것을 묶는다
BattleStatus.PILGRIM_TAKEN_CAP = 0.3 -- [광신] + [쇼크] 가 늘리는 받는 피해량
BattleStatus.PILGRIM_DEALT_CAP = 0.4 -- [광신] × [파상풍] 이 줄이는 가하는 피해량
-- 화상: 최대 체력 × (2% + 0.1% × 화상 수치)(2026-11-06 사용자). 수치 1 이상이면 최소 2.1%
BattleStatus.BURN_BASE_RATIO = 0.02
BattleStatus.BURN_PER_STACK_RATIO = 0.001
-- 화상 최대 스택(`Keywords` 의 "최대 스택 40" 인데 코드가 막지 않아 조율자 화상이 438 까지 쌓였다 — 2026-11-06 조율자 도트 너프). AddBurn 이 막는다
BattleStatus.BURN_MAX_STACK = 40
-- 융해: 대상의 화상 수치 × 융해 수치 × 75% 화염 피해, 융해 1당 최대 75(2026-12-20 사용자: "융해피해 배율은 75로 버프", 옛 50%·60)
BattleStatus.MELT_DAMAGE_RATIO = 0.75
BattleStatus.MELT_DAMAGE_CAP_PER_STACK = 75
-- 융해가 턴 끝에 얹는 화상(2026-12-20 사용자: ×3 → ×1.5, 소수점 버림)
function BattleStatus.MeltBurn(melt: number): number
	return math.floor(melt * 1.5)
end
-- 쇼크: 수치 1당 받는 피해량 +6%(옛 8%, 2026-11-06 약화)
BattleStatus.SHOCK_PER_STACK = 0.06

-- 화상 수치 → 최대 체력 대비 피해 비율
function BattleStatus.BurnRatio(burn: number): number
	if burn <= 0 then
		return 0
	end
	return BattleStatus.BURN_BASE_RATIO + BattleStatus.BURN_PER_STACK_RATIO * burn
end

-- 융해 폭발 피해(화상 수치 × 융해 수치 × 75%, 융해 1당 75 상한)
function BattleStatus.MeltDamage(burn: number, melt: number): number
	return math.min(burn * melt * BattleStatus.MELT_DAMAGE_RATIO, BattleStatus.MELT_DAMAGE_CAP_PER_STACK * melt)
end

export type DamageParts = {
	-- 스킬 기본 피해(스킬 표 값 + 카드의 기본 피해 +)
	Skill: number,
	-- 1) 무기 칸 항목들(비율). 무기 공격력 환산(WeaponRatio) · 스탯 피해 …  각각 (1 + x) 로 곱해진다
	Weapon: { number }?,
	-- 2) 가하는 피해량 칸 항목들. 전투 중 버프 하나하나(DealtTerms) · 카드가 주는 것 · 파상풍 …
	Buffs: { number }?,
	-- 3) 스킬 피해 증가 칸 항목들. 그 스킬 자체의 증가(스택당·대상 조건)
	Skills: { number }?,
	-- 3) 받는 피해량 칸(비율, 합산). TakenRatio
	Def: number?,
	-- 공식 밖 곱연산(기본 1)
	Mult: number?,
	-- 4) 치명타로 터졌는가 · 치명타 피해량(비율, 합)
	Crit: boolean?,
	CritDamage: number?,
}

-- 치명타 한 방의 배율 = 2 + 치명타 피해량
function BattleStatus.CritMultiplier(critDamage: number?): number
	return BattleStatus.CRIT_MULTIPLIER + (critDamage or 0)
end

BattleStatus.RESONATE_DEALT = 0.2

-- 무기 공격력 → 무기 칸 항목
function BattleStatus.WeaponRatio(power: number): number
	return power * BattleStatus.WEAPON_PERCENT_PER_POWER / 100
end

-- 칸 하나: 항목마다 (1 + x) 를 곱한다. 항목 하나가 −100% 아래여도 0 에서 멈춘다(음수 피해 방지)
local function box(terms: { number }?): number
	local product = 1
	for _, x in terms or {} do
		product *= math.max(0, 1 + x)
	end
	return product
end
BattleStatus.Box = box

--[[
	피해 공식 한 번. 위 네 줄 그대로다 — 어느 칸에 무엇을 넣을지는 부르는 쪽(GridBattle)이 정한다.
]]
function BattleStatus.Damage(parts: DamageParts): number
	local dmg = parts.Skill * box(parts.Weapon) * box(parts.Buffs) * box(parts.Skills) * (parts.Mult or 1) * math.max(0, 1 + (parts.Def or 0))
	if parts.Crit then
		dmg *= BattleStatus.CritMultiplier(parts.CritDamage)
	end
	return math.max(0, dmg)
end

--[[
	공격 쪽의 [가하는 피해량] 항목들(전투 중 버프 하나하나). 치명타는 부르는 쪽이 따로 굴린다 — 굴림 결과를 로그에
	남겨야 해서 여기서 숨기면 안 된다.
	tail 이 오면 그 표에 이어 붙인다(칸 항목을 한 표에 모으려고).
]]
-- allow: 이 출처의 [가하는 피해량]만 센다(조율자 알카이드 — "신앙심 말고는 가하는 피해량을 올릴 수 없음")
-- attr: 이번 타격의 속성. 그 속성 꼬리표가 붙은 [가하는 피해량]도 항목(곱)으로 든다
function BattleStatus.DealtTerms(attacker: State, allow: { [string]: boolean }?, into: { number }?, attr: string?): { number }
	local terms = into or {}
	for _, modifier in attacker.Modifiers do
		if
			modifier.Kind == "DamageDealt"
			and (modifier.Attr == nil or modifier.Attr == attr)
			and (allow == nil or allow[modifier.Source])
		then
			table.insert(terms, modifier.Value)
		end
	end
	-- [공명] 1당 +20%(펄서 — 정지 궤도로 자기장을 받은 아군도 얻는다)
	if allow == nil then
		table.insert(terms, (attacker.Stacks.Resonate or 0) * BattleStatus.RESONATE_DEALT)
	end
	return terms
end

local function sourceTotal(status: State, kind: string, sources: { [string]: boolean }): number
	local sum = 0
	for _, modifier in status.Modifiers do
		if modifier.Kind == kind and sources[modifier.Source] then
			sum += modifier.Value
		end
	end
	return sum
end
local ZEAL, ZEAL_SHOCK = { ["광신"] = true }, { ["광신"] = true, ["쇼크"] = true }

-- [파상풍] 수치 1당 주는 피해 ×0.85 — 가하는 피해량 칸의 한 항(2026-10-04 월 필그림 리워크, 2026-11-06 사용자: 칸 안 항목으로)
function BattleStatus.TetanusTerm(attacker: State): number
	-- [광신] 은 DealtTerms 가 이미 곱한다. 둘을 곱해 1 − 한도 밑으로 내려가지 않게 파상풍 쪽을 줄인다
	local floor = (1 - BattleStatus.PILGRIM_DEALT_CAP) / math.max(0.01, 1 + sourceTotal(attacker, "DamageDealt", ZEAL))
	return math.min(0, math.max(BattleStatus.TETANUS_DAMAGE ^ (attacker.Stacks.Tetanus or 0), floor) - 1)
end

--[[
	공격 쪽 보정만 먹인 피해량(무기·스킬 칸이 없는 공격: 적 공격 · 카드 고유 피해).
	[가하는 피해량] 칸(상태 보정값 + 파상풍).
]]
function BattleStatus.OutgoingDamage(attacker: State, base: number, allow: { [string]: boolean }?): number
	local buffs = BattleStatus.DealtTerms(attacker, allow)
	table.insert(buffs, BattleStatus.TetanusTerm(attacker))
	return BattleStatus.Damage({ Skill = base, Buffs = buffs })
end

--[[
	받는 피해량(def) — 맞는 쪽 보정을 **한 칸에 합산**한 비율.

	  [받는 피해량] 보정값 합 + 기름(화염 +50%, `상태이상.md`) + extra(보스 과부하처럼 호출자가 아는 것) − 속성 저항
	  True 속성은 어떤 보정도 받지 않는다(extra 만).
	  resist: 이 속성 저항(0.9 = 90%). ignore 만큼 저항을 깎는다(연금술사 맹독성 물질 — 저항이 있을 때만).
]]
-- attr: 이번 타격의 속성 — "[속성] 받는 피해량" 보정이 같은 칸에 더해진다(True 는 안 받는다)
function BattleStatus.TakenRatio(defender: State, element: Element, resist: number?, ignore: number?, extra: number?, attr: string?): number
	local def = extra or 0
	if element == "True" then
		return def
	end
	def += BattleStatus.Total(defender, "DamageTaken", attr)
	def -= math.max(0, sourceTotal(defender, "DamageTaken", ZEAL_SHOCK) - BattleStatus.PILGRIM_TAKEN_CAP)
	if element == "Fire" and defender.Oil > 0 then
		def += BattleStatus.OIL_FIRE_BONUS
	end
	local r = resist or 0
	if r > 0 then
		r = math.max(0, r - (ignore or 0))
	end
	return def - r
end

-- 맞는 쪽의 [받는 피해량] 감소 보정(음수 항)만의 합(≤ 0). [방어관통]이 이 비율만큼 무시한다
function BattleStatus.TakenCut(defender: State, attr: string?): number
	local cut = 0
	for _, modifier in defender.Modifiers do
		if modifier.Kind == "DamageTaken" and modifier.Value < 0 and (modifier.Attr == nil or modifier.Attr == attr) then
			cut += modifier.Value
		end
	end
	return cut
end

--[[
	방어 쪽 보정을 먹인 피해량. 보호막은 아직 빼지 않는다.
	속성 저항·과부하는 부르는 쪽(GridBattle.damageUnit)이 TakenRatio 로 직접 넣는다.
]]
function BattleStatus.IncomingDamage(defender: State, amount: number, element: Element): number
	return BattleStatus.Damage({ Skill = amount, Def = BattleStatus.TakenRatio(defender, element) })
end

-- UI가 그릴 만큼만 추린 요약.
function BattleStatus.Snapshot(state: State): any
	local modifiers = {}
	for _, modifier in state.Modifiers do
		table.insert(modifiers, {
			Kind = modifier.Kind,
			Value = modifier.Value,
			Turns = modifier.Turns,
			Source = modifier.Source,
			Attr = modifier.Attr,
		})
	end
	local stacks = {}
	for id, amount in state.Stacks do
		-- flos 는 0 이어도 남는 상태라 0 도 싣는다
		if amount > 0 or id == "Flos" then
			stacks[id] = amount
		end
	end
	return {
		Shield = state.Shield,
		Bleed = state.Bleed,
		Poison = state.Poison,
		Burn = state.Burn,
		BurnIgnore = state.BurnIgnore,
		Oil = state.Oil,
		Stacks = stacks,
		Modifiers = modifiers,
		-- 다시 안 걸리는 남은 턴 끝 수(묶임 면역 등 — 상태 아이콘이 보인다)
		Immune = if state.Immune then table.clone(state.Immune) else nil,
	}
end

return BattleStatus
