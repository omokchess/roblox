--!strict
--[[
	GridBattle — 격자 전투의 **서버 권위 상태 기계**.

	사양 출처: 추가&수정.md `#### 전투 시스템`, `##### 배치 및 전투`

	  "턴제 시스템은 그대로 가지고 감."
	  "카메라 방식을 Brown Dust(1편)의 방식처럼 고정."
	  "싸우는 건 플레이어 본인의 아바타여야 함."
	  "6*3의 격자를 양 진영에 둔다."
	  "공격 위치는 플레이어가 있는 세로 라인으로 정해진다."
	  "탑은 오직 솔로 플레이로만 등반 가능."

	기존 `BattleService`는 파티 3인·행동 선택·업그레이드 방식인데, 사양이
	"현재 전투 방식을 전면 폐기"라고 못박았다. 그래서 새 규칙을 이 모듈에 담는다.

	**연출과 입력이 전혀 없는 순수 로직이다.**
	  - 난수는 전부 인자로 받은 rng를 쓴다 → 같은 씨앗이면 같은 전투가 재현된다
	  - QTE는 '언제 눌렀나'가 아니라 이미 판정된 **등급(Grade)** 만 받는다
	  - 그래서 Studio 없이 PrototypeTests로 전부 검증된다

	클라이언트(`Battle3DController`)는 이 상태를 그리고 입력만 보낸다. 판정은 서버 몫이다.

	한 턴의 흐름 — **적은 한 턴 먼저 예고한다.**
	  0. (전투 시작 / 지난 턴 끝) EnemyPlan(rng)  적이 옮기고 쓸 스킬을 고른다
	  1. 플레이어 이동      MoveAlly()      예고된 라인을 보고 피할 수 있다
	  2. 스킬 선택 → QTE    ResolveSkill(grade)
	  3. 예고된 공격 해소   PlannedThreats() → ResolveDodge(grade)
	  4. 턴 마무리          EndTurn() → 다시 EnemyPlan(rng)

	예고를 따로 둔 이유: 예전에는 적이 **움직이는 것과 때리는 것이 한 순간**이라,
	플레이어가 라인을 보고 비켜설 틈이 없었다. 회피가 QTE 하나로만 갈려서 사양의
	라인 규칙("공격 위치는 플레이어가 있는 세로 라인으로 정해진다")이 사실상 죽어
	있었다. 이제 예고를 보고 라인을 바꾸는 것이 실제 선택이 된다.
]]

local BattleGrid = require(script.Parent.BattleGrid)
local BattleSkillEffects = require(script.Parent.BattleSkillEffects)
local BattleSkills = require(script.Parent.BattleSkills)
local BattleStatus = require(script.Parent.BattleStatus)
local CardEffects = require(script.Parent.CardEffects)
local ClassResources = require(script.Parent.ClassResources)
local EnemyDefinitions = require(script.Parent.EnemyDefinitions)
local GroggyGauge = require(script.Parent.GroggyGauge)
local PartyDefinitions = require(script.Parent.PartyDefinitions)
local ProgressionDefinitions = require(script.Parent.ProgressionDefinitions)
local QteDefinitions = require(script.Parent.QteDefinitions)
local GimmickState = require(script.Parent.GimmickState)

export type Outcome = "Ongoing" | "Victory" | "Defeat"

export type Unit = {
	-- 속성 저항(0~1, 예: 디버그 { Fire = 0.9 }). damageUnit 이 본다
	Resist: { [string]: number }?,
	Id: string,
	Name: string,
	Side: BattleGrid.Side,
	Health: number,
	MaxHealth: number,
	Power: number,
	Groggy: GroggyGauge.State,
	--[[
		[도발] 스택. **다른 아군에게 갈 공격을 자기 쪽으로 돌린다.**

		라인은 건드리지 않는다 — 라인을 유도하면 회피가 곧 무력화라 이 게임의
		핵심 선택(어느 라인에 설지)이 통째로 죽는다. 도발은 "누구를 때리는가"만 바꾼다.
	]]
	Taunt: number,
	-- 보호막·지속 피해·직업 자원·기한부 보정값. 자세한 건 `BattleStatus` 참고.
	Status: BattleStatus.State,
	--[[
		신앙심(= md의 "기도력"). 월 필그림스 직업이 이 값으로 버프·디버프를 키운다.
		`상태이상.md`: "기도력은 스탯 신앙심의 오타임."
	]]
	Faith: number,
	--[[
		스테미나. 지금은 **쓰는 곳이 없고 명상이 채우는 자원**이다.

		md와 카드들이 "스테미나 소모"를 자주 말하지만, 스킬에 소모량을 붙이는 것은
		밸런스 결정이라 여기서 임의로 정하지 않았다. 값과 매 턴 회복만 굴려 두고,
		소모를 붙일 때 이 필드를 그대로 쓰면 된다.
	]]
	Stamina: number,
	MaxStamina: number,
	-- 적만 쓴다. 이번 턴에 고른 스킬 번호.
	SkillIndex: number,
	Alive: boolean,
	--[[
		스킬 Id → 남은 재사용 대기 턴. 없거나 0이면 바로 쓸 수 있다(요청:
		"직업 능력 탭에서 액티브 스킬 쿨타임 쓰는 칸이 없어" — md에 "재사용
		대기 N턴"으로 이미 적혀 있던 값인데 `BattleSkills.Skill`에 자리가
		없어 옮길 데가 없었다). `EndTurn`이 매 턴 1씩 줄이고,
		`ResolveSkill`이 쓸 때 `skill.Cooldown`만큼 다시 채운다.
	]]
	Cooldowns: { [string]: number },
	-- 보스 부위(EnemyDefinitions.Parts 의 Key)와 차지한 칸들. 보통 적은 nil
	Part: string?,
	Block: { { number } }?,
	-- 보스 부위가 이번 턴에 예고한 행동: 스킬과 겨눈 아군 칸 {x, y}. Plan = Plans[1](예전 코드·스냅샷 호환)
	-- 2026-10-03: 3페이즈부터 부위마다 두 번 행동 → Plans 에 차례로. Safe = 비켜 간 칸, Canceled = 충전이 끊겨 안 나감
	Plan: { SkillId: string, Cells: { { number } } }?,
	Plans: { any }?,
	-- 적 정의 Id(EnemyDefinitions). 클라이언트가 모양을 고른다(칼리스토 = 사람 모양)
	DefId: string?,
	-- 알코르 쌍둥이 표시(아군 진형에 서지만 맞지 않는다)
	Twin: boolean?,
	--[[
		파티 전투(2026-11-08): 아군 유닛마다 따로 가진 것. 유닛을 '조작 중'으로 묶을 때(bindUnit) state 의 같은 이름 칸과 맞바꾼다.
		  ClassId · Stats · Runtime(카드 실행기) · Homing(이번 턴 유도) · Chosen(이번 턴 고른 스킬 Id)
		  LastSkillId · Acted · Attacked · Moved · StanceToggledTurn · BossFx(검수 효과 묶음)
	]]
	ClassId: string?,
	Stats: { [string]: number }?,
	Runtime: any?,
	Homing: boolean?,
	-- 유도가 겨누는 적 Id(없으면 옛 규칙: 자기 행 → 위 → 아래). 2026-11-08 사용자: "유도 고르고 적을 선택하게"
	HomingTarget: string?,
	Chosen: string?,
	-- 이 적의 지속 피해(출혈·독·화상·융해)를 마지막으로 늘린 아군 유닛 Id. 도트로 쓰러뜨리면 그 유닛만 처치 훅을 받는다
	DotOwner: string?,
	LastSkillId: string?,
	Acted: boolean?,
	Attacked: boolean?,
	Moved: boolean?,
	StanceToggledTurn: number?,
	BossFx: any?,
	--[[
		소환 유닛(퍼펫 등, 2026-11-29): 아군 판의 빈 칸 하나를 차지한다. 파티원이 아니라(allyUnits 에 안 든다) 카드·행동 순서·패배 판정에
		안 끼지만 예고 칸에 서 있으면 맞는다. 쓰러지면 사라지고, 전투가 끝나도 사라진다. Owner = 소환한 유닛 Id
	]]
	Summon: boolean?,
	Owner: string?,
	-- 단일 지정 공격(유도·추적·도발 가로채기)에서 뽑히지 않는다. 예고 칸·모양 안에 서 있으면 맞는다. 다른 아군이 모두 쓰러지면 풀린다
	Untargetable: boolean?,
	-- 플로리스트(2026-11-29): 이번 스킬의 메인 대상(스킬이 끝나면 비운다) · 얻은 flos 순서 · 행동 못 하는 남은 턴(로벨리아)
	Main: Unit?,
	FlosOrder: { string }?,
	NoActTurns: number?,
	ChargeBroke: string?,
	PrevSkillId: string?, -- 퀘이사: 이번 스킬이 붕괴 차징을 끊었으면 그 스킬 Id(특이점 차징 중 보너스)
	--[[
		퍼펫티어(2026-11-29): 실에 묶인 마리오네트의 기록(Owner = 퍼펫티어 Id · Origin = 묶이기 전 칸 · Prior = 묶이기 전 체력 · PriorMax = 묶이기 전 최대 체력)
		· 숙달 목록(퍼펫티어) · 퍼펫이 불러진 순서 · 퍼펫 페널티(쿨 +1 …)를 받는가
	]]
	Marionette: { Owner: string, Origin: { X: number, Y: number }, Prior: number, PriorMax: number }?,
	MasteryNames: { string }?,
	Spawn: number?,
	Penalty: boolean?,
	-- 자라는 몹(프레쉬룸): 남은 턴이 0 이 되는 턴 끝에 Into 로 자란다
	Grow: { Into: string, Left: number }?,
	-- 히트 앤 런(몹): 다음에 맞는 공격 한 번을 이 확률로 피한다(없으면 nil). 한 번 굴리면 사라진다
	Evade: number?,
	-- [진흙]: 이번 턴을 시작한 칸(EnemyPlan 이 적는다). 이 칸에서 상하좌우 한 칸까지만 옮길 수 있다
	MudFrom: { X: number, Y: number }?,
	-- 큰 공격의 한 턴 앞 예고(다음 EnemyPlan 이 이것을 그대로 쓴다). 그로기에 걸리면 사라진다
	Foretell: { SkillId: string, Cells: { { number } } }?,
	-- 월 필그림: 옆 아군 대신 맞기를 껐는가
	NoCover: boolean?,
}

--[[
	판 위 장판(2026-11-29 사양 4-7 #1·#2). 2×2(W·H), 아군/적 진형 한쪽에 깔리고 Turns 라운드 끝(EndTurn)에 하나씩 줄어 0 이 되면 사라진다.
	그 위(타격하는·맞는 순간의 칸)에 서 있는 유닛은 Dealt = [가하는 피해량](가하는 피해량 칸의 한 항), Taken = [받는 피해량](받는 피해량 칸에 합산)을 받는다.
	Attr 가 있으면 그 속성 타격에만. 전투가 끝나면 사라진다.
]]
export type Zone = {
	Id: string,
	Side: BattleGrid.Side,
	-- 왼쪽 위 칸
	X: number,
	Y: number,
	W: number,
	H: number,
	Turns: number,
	Dealt: number?,
	Taken: number?,
	Attr: string?,
	Owner: string?,
}

--[[
	보스 칼리스토 상태(2026-10-31). 유닛은 Units[UnitId] 에 그대로 있고(칸 하나, 칸을 옮겨 다님), 여기는 페이즈·행동 박자만.
	  Page 1 관찰자 → (2 사양 없음) → 3 뭇별의 어머니. Cycle/Slot = 1페이즈 바퀴·자리(1·2·3, [작은 곰 자리]면 4 = 강화)
	  Field = 3페이즈 장판 남은 턴, FieldTurn = 장판을 깐 턴(그 턴 끝엔 안 깎는다) · Opened = 3페이즈 첫 턴 장판을 깔았나
	  PowerScale/HealthScale = 편성 배율(칼리스토는 공격력 0 이라 스킬 피해에 곱한다 · 다음 페이즈 체력에 곱한다)
]]
export type CallistoState = {
	UnitId: string,
	Page: number,
	Cycle: number,
	Slot: number,
	Field: number,
	FieldTurn: number?,
	Opened: boolean,
	Cooldowns: { [string]: number },
	PowerScale: number,
	HealthScale: number,
	-- 2페이즈: [성위 - 칠성]을 준 별(북두칠성 전까지 별마다 한 번) · 다음 턴 북두칠성 고정(메갈리 아르크토스) ·
	-- 알리오스 장판 남은 턴 · 알코르 유닛 Id·지금까지 불러낸 수 · 이번 턴 공격이 맞았나(성위 품은 자 — 못 맞히면 점멸)
	StarFrom: { [string]: boolean },
	Dipper: boolean,
	Aliot: number,
	AlcorId: string?,
	-- 2026-11-01(질문 12): 아군 진형 대칭 자리의 알코르(적 쪽 알코르를 잡으면 함께 사라진다 — 맞지 않음)
	AlcorTwinId: string?,
	-- 심베라즈마로 던진 뒤 다음 턴 [묶임](질문 6-A) — 턴 끝(공통 묶임 풀기 뒤)에 건다
	BindNext: boolean?,
	BindUnits: { [string]: boolean }?,
	-- 북두칠성에 실을 [성위 - 점멸] 보너스(질문 10 — 점멸 스택마다 +10%, 북두칠성을 고를 때 스택을 쓴다)
	DipperBonus: number?,
	AlcorCount: number,
	Swing: { Hit: boolean }?,
	-- 이번 턴 별자리 칸 3~4개(추적 공격이 비껴가는 칸 · 솔로면 올라설 때 회복+[별빛 가호]. 여기서 턴을 마치면 [성위] LURE_SEONGWI)
	Lure: { { number } }?,
	-- 이번 턴 솔로 별자리 칸 보상을 받았나(한 턴 한 번)
	StarUsed: boolean?,
	-- 2026-11-06 개선안 3절 R2: 평타를 연달아 쓴 수(2 이면 다음 턴 재사용 1 이하 남은 기술을 바로 쓴다)
	Basics: number?,
	-- 2026-11-07 3페이즈 기술 돌림판: 마지막으로 고른 칸 번호
	Mix: number?,
	-- 2026-11-06 개선안 2절: 알리오스 장판 6칸(예고 때 정함 — 턴 끝 피해는 이 칸 안에 서 있을 때만)
	AliothCells: { { number } }?,
	-- 2026-11-06 궁극기 보장: 이 페이즈에서 지나간 턴 수 · 궁극기(아스트로 세시·북두칠성)를 썼나 · [작은 곰 자리]를 얻은 다음 턴 아스트로 세시
	PageTurns: number?,
	UltUsed: boolean?,
	UltNext: boolean?,
	-- 2026-11-06 밤: 추적 기믹 조건(이번 턴 칼리스토 / 알코르를 스킬로 적중) · 케노스 피니셔(2턴) 진행 {Stage 1 = 턴 A · 2 = 턴 B, Safe, Strong, Pin, Pinned, Failed, DiveDone} ·
	-- 시작한 수 · 끝낸 수 · 추락으로 쉬는 턴
	Struck: boolean?,
	StruckAlcor: boolean?,
	Finisher: { Stage: number, Safe: { { number } }, Strong: boolean, Pin: number, Pinned: boolean, Failed: boolean, DiveDone: boolean? }?,
	FinisherStarts: number?,
	FinisherCount: number?,
	Stun: number?,
	PinnedSeq: number?,
}

--[[
	보스 전투 상태(디버그). 부위 유닛은 Units 에 그대로 있고, 여기에는 판 전체 규칙만 둔다.
]]
export type BossState = {
	Id: string,
	-- 부위 Key → 유닛 Id
	Parts: { [string]: string },
	-- 지워진 아군 칸(CellKey → 자리와 돌아오기까지 남은 턴)
	Deleted: { [string]: { X: number, Y: number, Turns: number } },
	-- 버프/버그 칸(CellKey → "Buff" | "Debuff"). 그 칸에 서 있을 때만 효과가 있다
	Mods: { [string]: string },
	-- 머리가 부서진 다음 예고는 통째로 건너뛴다(멈칫)
	Stagger: number,
	-- 칸 삭제 무늬: 시작 번호와 도는 방향(1 / -1), 지금까지 쓴 횟수
	PresetStart: number?,
	PresetStep: number?,
	PresetCount: number?,
	-- 이번 턴 예고한 무늬 이름(스냅샷·로그)
	PresetName: string?,
	-- 검수(아래 "검수" 설명). 테스터가 남은 턴 · 테스터가 준 방어막(끝나면 남은 만큼 걷는다)
	Tester: number?,
	TesterShield: number?,
	-- 칸을 못 움직이는 턴(검수 준비중 칸에서 턴을 마친 다음 턴) · 다시 안 묶이는 남은 턴 끝 수(LOCK_IMMUNE_TURNS)
	Locked: number?,
	LockImmune: number?,
	-- 지금 공유 묶임 면역(Immune.Bind)이 검수가 스스로 건 것인가(미자르 것과 가른다)
	OwnBindImmune: boolean?,
	-- 검수중이 남긴 스테미나 빚: 남은 턴 뒤 Amount 만큼 깎는다
	StaminaDebt: { { Turns: number, Amount: number } }?,
	-- 2026-10-03 사용자: 4페이즈·보스 스테미나·보스 버프·충전·궁극기(회복 불가)·부위마다 검은 칸 부작용 하나씩 없앰
	Phase: number,
	Stamina: number,
	MaxStamina: number,
	Overheat: number,
	Buffs: { { Id: string, Turns: number } },
	Cooldowns: { [string]: number },
	LastUsed: { [string]: string },
	PartStun: { [string]: number },
	Charge: any?,
	NoHeal: number,
	Removed: { [string]: boolean },
	-- 이번 턴 칸 삭제 예고(주인 부위가 부서져도 코어가 이어 한다)
	DeletePlan: { Cells: { { number } }, Owner: string }?,
	-- 2026-10-03 사용자가 고른 반복 줄이기(1·3·4·5·8·11·14):
	--   Variant 판 변주(전투마다 하나) · FirstBroken 먼저 부순 부위(원한 버프) · LastStand 코어만 남았을 때 발악
	--   Combo 다음 턴 연계(부위 행동이 이어지는 문장) · AdaptSkill/AdaptCount 적응형 패치(같은 스킬 연속 피해 감소)
	Variant: string,
	FixedVariant: boolean?,
	FirstBroken: string?,
	LastStand: string?,
	Combo: { any },
	ComboNotes: { string },
	AdaptSkill: string?,
	AdaptCount: number,
}

export type State = {
	Floor: number,
	-- 탑 테마 상성: 스킬 속성 → 적이 더(+) 덜(−) 받는 비율(Encounter.Affinity)
	Affinity: { [string]: number }?,
	-- 탑 시련: 적 모두가 턴마다 세지는 비율(Encounter.Anger)
	FoeAnger: number?,
	Grid: BattleGrid.Grid,
	Units: { [string]: Unit },
	AllyId: string,
	--[[
		아군의 직업. 이 값이 스킬 목록을 정한다.

		예전에는 없었고 모두가 같은 5개를 썼다 — 직업을 골라도 전투가 똑같았다.
	]]
	AllyClassId: string,
	Turn: number,
	Outcome: Outcome,
	--[[
		아군이 직전에 쓴 스킬 Id. 펄서 [공명]처럼 "같은 스킬을 이어 쓰는가"를
		보는 효과가 있어서 기억해 둔다.
	]]
	LastSkillId: string,
	--[[
		공격을 **예고해 둔** 적들의 Id.

		`EnemyPlan`이 채우고, 그 공격이 해소되거나 턴이 끝나면 비워진다. 이 목록이
		있어야 "예고했지만 아직 안 때린 적"과 "그로기라 예고조차 못 한 적"을 가릴 수
		있다.
	]]
	Planned: { string },
	--[[
		등반 중 모은 능력 카드. `TowerRun.Cards`를 그대로 받는다.

		전투가 카드를 **직접** 들고 있어야 하는 이유: 카드 효과는 턴마다·처치마다
		발동하는데, 그때마다 프로필을 뒤지면 전투 로직이 저장 구조에 묶인다.
		여기 복사해 두면 GridBattle은 여전히 순수 로직으로 남는다.
	]]
	Cards: { CardEffects.Owned },
	--[[
		이번 턴에 스킬을 썼는지. `행동하지 않고 턴을 마치면` 카드가 이 값을 본다.
		`EndTurn`에서 판정하고 그 자리에서 다시 false로 돌린다.
	]]
	Acted: boolean,
	-- 마지막 판정 기록. UI가 그대로 띄운다.
	Log: { string },
	--[[
		연출용 사건 기록(최근 것만). 누가 무엇을 썼고 누구에게 얼마가 들어갔는지를
		클라이언트 연출(CombatDirector)이 받아 피해 숫자·쓰러짐을 보여 준다.
		Seq 가 늘기만 하므로 클라이언트는 본 적 없는 Seq 만 처리한다.
	]]
	Events: { any },
	EventSeq: number,
	--[[
		디버그 전투 설정(`BattleService` 디버그 패널). 보통 전투에서는 nil 이다.
		  God             아군이 피해를 받지 않는다
		  AllyDamageScale 아군 스킬 피해 배율(1 = 그대로)
		  NoCooldown      스킬 재사용 대기를 걸지 않는다
	]]
	Debug: DebugFlags?,
	-- 카드 실행기(CardEffects 2판). 전투마다 새로 만든다.
	Runtime: any,
	-- 이번 턴에 이동했는지(카드 조건 "이동하지 않고")
	Moved: boolean,
	-- 이번 턴에 **피해 스킬**을 썼는지(카드 조건 "공격하지 않고" — 가드·명상·버프 스킬은 공격이 아니다)
	Attacked: boolean,
	-- 결투사: 손으로 태세를 바꾼 턴(턴당 한 번)
	StanceToggledTurn: number,
	-- 아군 스탯(메인+서브 합: Strength·Intellect·Agility·Vitality·Luck·Faith). 피해·치명·판정 폭에 쓴다.
	AllyStats: { [string]: number },
	-- 카드·치명타용 결정적 난수 상태(같은 씨앗이면 같은 전투)
	RandomState: number,
	-- 보스전이면 있다(디버그). 보통 전투는 nil
	Boss: BossState?,
	-- 칼리스토전이면 있다
	Callisto: CallistoState?,
	--[[
		파티 전투(2026-11-08). AllyId 는 '지금 조작 중인 유닛'(솔로는 늘 "player"). PrimaryId 는 가만히 있을 때 가리키는 유닛.
		Round: 한 턴의 진행 — Phase "Prepare"(배치·스킬·유도) → "Acting"(BeginTurn 이후, Order 순서대로) → "Enemy"(아군 행동 끝)
	]]
	PrimaryId: string,
	Party: boolean,
	Round: Round,
	BindDepth: number,
	-- QTE 없는 전투(NewParty — 솔로 New 만 false). 공격 배율이 QTE 등급과 상관없이 ×1.0
	-- (2026-11-08 사용자: "QTE로 얻는 피해량 보너스는 없애줘. 그냥 x1.0인거야.")
	NoQte: boolean?,
	-- 카드 전투 켬(NewParty opts.Draw) — 유닛마다 자기 패·행동 칸·리롤·킵·합치기(아래 "카드 전투" 묶음)
	Draw: boolean?,
	-- 모든 유닛의 패를 유닛 순서로 이어 둔 목록(한 유닛 안: 보통 카드 → 특수 카드)
	Hand: { Card },
	Actions: { CardAction },
	Undo: { { Hand: { Card }, Actions: { CardAction } } },
	-- 화면이 무슨 일로 패가 바뀌었는지 아는 표지(바뀔 때마다 Serial +1)
	CardEvent: { Serial: number, Kind: string },
	-- 이번 턴 가드·호흡(유닛 Id → 스킬 Id). 행동 칸을 쓰지 않는다
	Stances: { [string]: string },
	HandTurn: number,
	CardSeq: number,
	-- 지금 해소 중인 카드 등급(ResolveSkill 피해 배율)
	PlayGrade: string?,
	-- 판 위 장판(GridBattle.PlaceZone)·소환 유닛 번호(GridBattle.Summon). 전투마다 새로 시작한다
	Zones: { Zone },
	-- 진흙 웅덩이(몹 스킬): 막혀 있는 아군 칸과 남은 턴. 턴이 끝날 때 줄고 0 이 되면 칸이 열린다
	MudPools: { { X: number, Y: number, Turns: number } }?,
	-- 발걸음(카드 전투, 회사/발걸음_사양.md): 이번 턴에 쓴 수 · 리롤로 바꾼 수 · 무르기 기록 · 유닛마다 제 발로 옮긴 수
	StepUsed: number?,
	StepTrade: number?,
	StepLog: { any }?,
	StepWalked: { [string]: number }?,
	-- 갈라진 땅: 아군 칸과 갈라진 턴. 다음 턴 끝에 그 위에 서 있으면 다치고, 그때 메워진다
	Cracks: { { X: number, Y: number, Turn: number } }?,
	-- 샌드웜의 뼈(놓인 진영·칸)
	Bones: { { Side: BattleGrid.Side, X: number, Y: number } }?,
	SummonSeq: number?,
	-- 퍼펫티어: 마리오네트 되돌아오기를 쓴 수(전투당 3회) · 가장 최근 피격 판정 등급(간극)
	PuppetReturns: number?,
	LastDefendGrade: string?,
	StunIgnored: number?,
}

export type Round = {
	Phase: "Prepare" | "Acting" | "Enemy",
	Order: { string },
	Next: number,
	-- 카드 전투: Order 와 같은 자리의 행동(카드·가드 …)
	Cards: { CardAction }?,
}

-- 카드 전투 패의 카드 한 장: 낸 유닛·직업 스킬 칸(1~3)·등급. 특수 카드는 Slot 없이 SkillId + 등급 Platinum.
-- Key 는 화면이 같은 카드를 알아보는 번호(합치면 새 번호, From = 방금 합쳐진 카드들의 번호). Keep = 킵
export type Card = { Key: number, Unit: string, Slot: number?, SkillId: string?, Grade: string, Keep: boolean?, From: { number }? }
-- 행동 칸 하나: Use = 카드(Slot·Grade·Key, 특수는 SkillId) 또는 가드·호흡(SkillId), Reroll = 리롤(What). Locked = 리롤 전에 넣어 확정됨
export type CardAction = { Kind: "Use" | "Reroll", Unit: string?, Slot: number?, Grade: string?, Key: number?, SkillId: string?, What: string?, Locked: boolean? }

export type DebugFlags = {
	God: boolean?,
	AllyDamageScale: number?,
	NoCooldown: boolean?,
	Freeze: boolean?, -- 적이 행동하지 않음(허수아비)
}

--[[
	층 정의 대신 쓰는 적 편성(디버그 전투·필드 만남). 없으면 슬라임 둘. 탑은 TowerRun.Encounter 가 골라 준다.
	  Enemies     적 정의 Id 목록(EnemyDefinitions)
	  HealthScale / PowerScale  체력·공격력 배율
	  Cells       적마다 설 칸 {x, y}(적 진영 좌표, 여러 칸 몹은 왼쪽 위). 비었거나 겹치면 기본 배치(라인 돌려 세우기)
	  Healths / Powers  적마다 따로 정한 체력·공격력(배율을 곱하기 전 값, 0 = 정의대로). 페이즈·부위가 있는 보스는 같은 비율로 맞춘다
	  Shield / Anger  적 모두에게 덧붙는 보호막(최대 체력 비율) · 턴마다 세지는 비율(탑 시련)
	  Affinity    적 모두가 스킬 속성마다 더(+) 덜(−) 받는 피해(탑 테마 상성). 싸움 중에 나온 적도 같다
]]
export type Encounter = {
	Name: string?,
	Enemies: { string },
	HealthScale: number?,
	PowerScale: number?,
	Cells: { { number } }?,
	Healths: { number }?,
	Powers: { number }?,
	Affinity: { [string]: number }?,
	Shield: number?,
	Anger: number?,
}

local ALLY_ID = "player"
-- 적 치명타 기본 확률(배율은 아군과 같은 BattleStatus.CRIT_MULTIPLIER = 200%)
local ENEMY_CRIT = 0.05

--[[
	카드 실행기에 넘길 도구 묶음을 만드는 함수. **전방 선언**이다 — 회복·피해 함수가 이 파일 아래쪽에
	있어서(Luau 지역 변수는 선언보다 위에서 안 보인다) 이름만 먼저 잡고 본체는 아래에서 채운다.
]]
local makeEnv: (state: State) -> any
-- 퍼펫티어(2026-11-29): 아래 "퍼펫티어" 절이 채운다. 맞는 데(damageUnit·ResolveSkill)가 위에 있어 먼저 이름만 둔다
local marionetteDown: (state: State, unit: Unit) -> boolean
local marionetteSkillUsed: (state: State, unit: Unit, skill: BattleSkills.Skill) -> ()
local puppeteerFell: (state: State, unit: Unit) -> ()
local summonFell: (state: State, unit: Unit) -> ()
local mimicBlocked: (state: State, owner: Unit) -> string?

-- 치명타: 기본 확률 5%, 기본 배율 200%(2026-11-02 사용자 공식 "dmg × (2 + crit_dmg/100)" — 옛 150%). 배율은 BattleStatus.CritMultiplier
local CRIT_BASE = 0.05

-- 카드 훅을 쏜다(CardEffects 2판)
local function fire(state: State, hook: string, ...: any): number
	return CardEffects.Fire(state.Runtime, hook, ...)
end

-- 카드 규칙 질의(음표 상한 + 등)
local function query(state: State, key: string, base: number): number
	return CardEffects.Query(state.Runtime, key, base)
end

--[[
	파티 전투: 유닛을 '조작 중'으로 묶는다(2026-11-08).
	엔진 곳곳(카드 훅·스킬·피격)은 state.AllyId / AllyClassId / AllyStats / Runtime / LastSkillId / Acted / Attacked / Moved /
	StanceToggledTurn 과 boss 의 검수 효과(Tester·Locked …)를 '그 아군 것'으로 읽는다. 유닛을 바꿔 묶으면 지금 값을 원래 유닛에 되돌려
	적고 새 유닛 값을 올린다. 솔로(유닛 하나)는 바뀌는 게 없다.
]]
local BOSS_FX = { "Tester", "TesterShield", "Locked", "LockImmune", "StaminaDebt", "OwnBindImmune" }

local function saveBound(state: State)
	local cur = state.Units[state.AllyId]
	if not cur then
		return
	end
	cur.ClassId, cur.Stats, cur.Runtime = state.AllyClassId, state.AllyStats, state.Runtime
	cur.LastSkillId, cur.Acted, cur.Attacked = state.LastSkillId, state.Acted, state.Attacked
	cur.Moved, cur.StanceToggledTurn = state.Moved, state.StanceToggledTurn
	local boss: any = state.Boss
	if boss then
		local fx: { [string]: any } = {}
		for _, key in BOSS_FX do
			fx[key] = boss[key]
		end
		cur.BossFx = fx
	end
end

local function bindUnit(state: State, id: string)
	if state.AllyId == id then
		return
	end
	local unit = state.Units[id]
	if not unit then
		return
	end
	saveBound(state)
	state.AllyId = id
	state.AllyClassId = unit.ClassId or state.AllyClassId
	state.AllyStats = unit.Stats or {}
	state.Runtime = unit.Runtime
	state.LastSkillId = unit.LastSkillId or ""
	state.Acted, state.Attacked = unit.Acted == true, unit.Attacked == true
	state.Moved, state.StanceToggledTurn = unit.Moved == true, unit.StanceToggledTurn or 0
	local boss: any = state.Boss
	if boss then
		local fx = unit.BossFx or {}
		for _, key in BOSS_FX do
			boss[key] = fx[key]
		end
	end
end

-- fn 을 id 유닛으로 묶은 채 부르고 원래 유닛으로 돌아온다
-- 적이 가진 지속 피해 수치(출혈·독·화상·융해) 합. 아군 유닛이 행동하는 동안 늘었으면 그 유닛이 건 것이다
local function dotLoad(unit: Unit): number
	local status = unit.Status
	return status.Bleed + status.Poison + status.Burn + BattleStatus.Stack(status, ClassResources.MELT)
end

local function withUnit(state: State, id: string, fn: (...any) -> ...any, ...: any): ...any
	local prev = state.AllyId
	bindUnit(state, id)
	-- 바깥쪽 묶음에서만 본다(안쪽 묶음은 바깥 유닛 몫에 포함)
	local before: { [Unit]: number }? = nil
	if state.BindDepth == 0 then
		before = {}
		for _, unit in state.Units do
			if unit.Side == "Enemy" and unit.Alive then
				before[unit] = dotLoad(unit)
			end
		end
	end
	state.BindDepth += 1
	local results = table.pack(fn(...))
	state.BindDepth -= 1
	if before then
		for unit, load in before do
			if unit.Alive and dotLoad(unit) > load then
				unit.DotOwner = id
			end
		end
	end
	bindUnit(state, prev)
	return table.unpack(results, 1, results.n)
end

-- 살아 있는 아군 유닛(쌍둥이 빼고), Id 순. dead 도 넣으려면 includeDead
local function allyUnits(state: State, includeDead: boolean?): { Unit }
	local list: { Unit } = {}
	for _, unit in state.Units do
		if unit.Side == "Ally" and not unit.Twin and not unit.Summon and (includeDead or unit.Alive) then
			table.insert(list, unit)
		end
	end
	table.sort(list, function(a, b)
		return a.Id < b.Id
	end)
	return list
end

-- 살아 있는 소환 유닛(퍼펫 등), Id 순
local function summonUnits(state: State): { Unit }
	local list: { Unit } = {}
	for _, unit in state.Units do
		if unit.Summon and unit.Alive then
			table.insert(list, unit)
		end
	end
	table.sort(list, function(a, b)
		return a.Id < b.Id
	end)
	return list
end

--[[
	단일 지정 공격이 고를 수 있는 아군(2026-11-29 사양 4-7 #10): [공격 대상이 되지 않음](Unit.Untargetable)을 뺀다.
	다른 아군이 모두 쓰러져 고를 사람이 없으면 풀려 전원이 후보다. 예고 칸·모양 안에 서 있는 유닛은 이 목록과 상관없이 맞는다.
]]
local function targetableAllies(state: State): { Unit }
	local all = allyUnits(state)
	local list: { Unit } = {}
	for _, unit in all do
		if not unit.Untargetable then
			table.insert(list, unit)
		end
	end
	return if #list > 0 then list else all
end

-- 훅을 아군 유닛 전부의 카드 실행기에 쏜다(각자 묶은 채)
local function fireAll(state: State, hook: string, ...: any): number
	local total = 0
	for _, unit in allyUnits(state) do
		total += withUnit(state, unit.Id, function(...)
			return fire(state, hook, ...)
		end, ...) :: number
	end
	return total
end

-- 결정적 난수(카드·치명타). 선형 합동 — 같은 씨앗이면 같은 수열
-- Park–Miller. 곱이 2^53 안에 머문다(예전 1103515245 곱은 double 정밀도를 넘어 수열이 무너졌다).
-- 다단히트 규칙은 BattleSkills.HitShares (타마다 독립 타격, 타마다의 피해 = HitDamage)

-- 조율자(FaithOnlyDamage)가 세는 [가하는 피해량] 출처 — 직업 자체 효과뿐(보정값 Source 이름)
local FAITH_ONLY_SOURCES = { ["칠성"] = true, ["알카이드"] = true, ["미자르"] = true, ["핵융합 반응"] = true }

local function nextRandom(state: State): number
	state.RandomState = (state.RandomState * 48271) % 2147483647
	return state.RandomState / 2147483647
end

--[[
	자원·상태이상 **앞뒤 비교**로 카드 훅(Gain·Spend·Status·Stance)을 쏜다.

	스킬 효과(BattleSkillEffects)는 스택을 곳곳에서 직접 바꾼다. 그 자리마다 훅을 심는 대신, 엔진 입구
	(전투 시작·이동·스킬·피격·턴 끝)에서 전후를 떠서 달라진 만큼만 알린다 — 어디서 바뀌었든 빠짐이 없다.
]]
-- 적에게 새로 걸리면 `Status` 훅이 도는 것들(광신은 스택이다)
local DOT_KINDS = { "Bleed", "Poison", "Burn", "Oil", "Zeal" }

local function dotTuple(status: any): { number }
	return { status.Bleed, status.Poison, status.Burn, status.Oil, status.Stacks[ClassResources.ZEAL] or 0 }
end

local function watchBegin(state: State, noDots: boolean?): any
	local ally = state.Units[state.AllyId]
	local dots = {}
	for id, unit in state.Units do
		if unit.Side == "Enemy" and not noDots then
			dots[id] = dotTuple(unit.Status)
		end
	end
	return { Stacks = if ally then table.clone(ally.Status.Stacks) else {}, Dots = dots }
end

local function watchEnd(state: State, before: any)
	local ally = state.Units[state.AllyId]
	if not state.Runtime or not ally then
		return
	end
	local after = ally.Status.Stacks
	local seen: { [string]: boolean } = {}
	for id, value in after do
		seen[id] = true
		-- "…Pending" 은 소수 적립용 속 칸이다(자원이 아니다)
		if string.sub(id, -7) ~= "Pending" then
			local old = before.Stacks[id] or 0
			if value > old then
				fire(state, "Gain", id, value - old)
			elseif value < old then
				fire(state, "Spend", id, old - value)
			end
		end
	end
	for id, old in before.Stacks do
		if not seen[id] and old > 0 and string.sub(id, -7) ~= "Pending" then
			fire(state, "Spend", id, old)
		end
	end
	local stanceBefore = (before.Stacks[ClassResources.STANCE_ATTACK] or 0) > 0
	local stanceAfter = (after[ClassResources.STANCE_ATTACK] or 0) > 0
	if stanceBefore ~= stanceAfter then
		fire(state, "Stance", stanceAfter)
	end
	for id, olds in before.Dots do
		local unit = state.Units[id]
		if unit then
			local now = dotTuple(unit.Status)
			for index, kind in DOT_KINDS do
				if now[index] > olds[index] then
					fire(state, "Status", { Target = unit, Kind = kind, Amount = now[index] - olds[index] })
				end
			end
		end
	end
end

local GridBattle = {}

GridBattle.ALLY_ID = ALLY_ID

local function pushEvent(state: State, event: any)
	-- 강제 결투 응수: 응수 연출이 스킬 연출 뒤에 오도록 잠시 모아 둔다(ResolveSkill 이 스킬 사건을 넣은 뒤 푼다)
	if (state :: any).EventHold then
		table.insert((state :: any).EventHold, event)
		return
	end
	state.EventSeq += 1
	event.Seq = state.EventSeq
	table.insert(state.Events, event)
	-- 파티 전투: 적 행동 한 번에 (적 × 맞는 유닛) 사건이 한꺼번에 나와 8개로는 모자라다(2026-11-08)
	while #state.Events > 24 do
		table.remove(state.Events, 1)
	end
end

local function newEnemyUnit(id: string, enemy: EnemyDefinitions.EnemyDefinition, health: number, power: number): Unit
	return {
		Id = id,
		Name = enemy.Name,
		Side = "Enemy",
		DefId = enemy.Id,
		Health = health,
		MaxHealth = health,
		Power = power,
		Groggy = GroggyGauge.New(),
		Taunt = 0,
		Status = BattleStatus.New(),
		Faith = 0,
		Stamina = 0,
		MaxStamina = 0,
		SkillIndex = 1,
		Alive = true,
		Cooldowns = {},
		Grow = if enemy.Traits and enemy.Traits.Grow then { Into = enemy.Traits.Grow.Into, Left = enemy.Traits.Grow.Turns } else nil,
	}
end

local function pushLog(state: State, message: string)
	table.insert(state.Log, message)
	-- 무한히 쌓이면 복제 비용이 커진다. 최근 것만 남긴다.
	while #state.Log > 12 do
		table.remove(state.Log, 1)
	end
end

--[[
	여러 칸 몹(EnemyDefinition.Block)을 (x, y)가 왼쪽 위인 w×h 칸에 세운다. 이미 서 있으면 옮긴다 — 안 들어가면 원래 자리에 둔다.
	첫 칸(왼쪽 위)이 대표 칸이다.
]]
local function placeBlockAt(state: State, unit: Unit, w: number, h: number, x: number, y: number): boolean
	local cells: { { number } } = {}
	for dy = 0, h - 1 do
		for dx = 0, w - 1 do
			table.insert(cells, { x + dx, y + dy })
		end
	end
	local old = unit.Block
	BattleGrid.Remove(state.Grid, unit.Id)
	if BattleGrid.PlaceBlock(state.Grid, unit.Id, "Enemy", cells) then
		unit.Block = cells
		return true
	end
	if old then
		BattleGrid.PlaceBlock(state.Grid, unit.Id, "Enemy", old)
	end
	return false
end

--=== 보스: 디버그 ===--
--[[
	디버그(2026-09-29 요청: "플레이어가 선 칸을 일부 제거하는 기믹, 특정 칸 위에 서야만 버프나 디버프,
	보스는 반대편 칸 전체를 차지해서 부위파괴").

	적 진영 18칸을 부위 넷이 나눠 차지한다(EnemyDefinitions.Debug). 앞 두 열은 서브코어-삭제·중단점 머리·서브코어-패치,
	뒤 네 열은 코어. 라인 공격은 그 라인에서 처음 만나는 칸부터라, 앞 부위를 부숴야 그 라인이 코어까지 뚫린다.
	예고(EnemyPlan)는 턴 번호로 돈다 — 무작위가 아니라 읽을 수 있는 박자다.
	  머리      매 턴      중단점 광선(회피만 — 가드 불가): 아군이 선 라인 전체
	  서브코어-삭제   매 턴      검수 예고: 무늬 다섯(DELETE_PRESETS, 12 칸 예고·6 칸 남김) 가운데 이번 턴 무늬의 칸이
	                       "검수 준비중"이 되고, 턴 끝에 "검수됨!"(검은 칸)이 된다. 검은 칸은 한 턴 뒤 돌아온다.
	                       무늬는 전투마다 시작점·방향을 무작위로 정해 규칙적으로 돈다(이웃 무늬끼리 겹치는 칸이 있어 늘 비켜설 데가 있다)
	  서브코어-패치   홀수 턴    버프 칸 둘·버그 칸 둘·회복 칸 하나를 새로 깐다(버프 하나는 머리가 노리는 라인 — 달콤한 함정)
	            짝수 턴    강제 적용: 아군이 선 열 전체
	  코어      매 턴 광역기 — 4의 배수 턴 코어 덤프(회피·가드 불가, 버프 칸만 안전) ·
	            나머지 짝수 턴 널 포인터(회피만, 두 라인) · 홀수 턴 메모리 누수(체크무늬 절반)
	버프·버그·회복 칸은 그 위에 서 있을 때만. 회복 칸은 턴 끝에 최대 체력 HEAL_RATIO 만큼.
	**검수**(2026-09-29 사용자 설계 — 옛 과부하 도박을 바꿈). 검은 칸도 설 수 있다.
	  검수 준비중(예고 칸)  그 위에서 쓰는 스킬 주는 피해 +PENDING_OUT. 거기서 턴을 마치면 다음 턴 칸을 못 움직인다(Locked)
	  검수중(검은 칸 위)    받는 피해 ×CHECKING_IN, 턴 끝 최대 체력 CHECKING_COST 고정 피해, CHECKING_STAMINA_TURNS 턴 뒤 스테미나 −CHECKING_STAMINA
	  테스터(검은 칸에서 턴을 마친 다음 턴)  주는 피해 +TESTER_OUT · 치명 +TESTER_CRIT · 받는 피해 ×TESTER_IN · 방어막 TESTER_SHIELD(1턴)
	그래서 예고 칸에 남으면: 이번 턴 +400% → 다음 턴 검은 칸에 묶여 검수중 → 그다음 턴 테스터.
	보스는 도트(출혈·독·화상)를 BOSS_DOT_CUT 만큼 덜 받는다. 부위는 **그 부위가 선 라인에서만** 맞는다(2026-09-29 요청:
	"안 맞는 위치에선 보스 못 때리게") — BattleSkills.Targets 가 걸러 미리보기와 판정이 같고, damageUnit 이 카드 피해도 막는다.
	부위를 부수면: 머리 → 다음 예고 멈칫 · 서브코어-삭제 → 검수는 코어가 잇는다 · 서브코어-패치 → 버그 칸 사라짐 · 코어 → 전부 쓰러짐(아래 2026-10-03 설명)
]]
local BOSS_DELETE_TURNS = 1
--[[
	칸 삭제 무늬 다섯(2026-09-29 요청: "검은 칸은 5개의 프리셋을 만들어서 매 턴마다 랜덤하거나 규칙적으로 로테이션").
	적는 것은 **남는 칸**(6) — 나머지 12 칸이 지워진다. 칸은 {x, y}: x 1 = 중앙선 쪽(앞), 6 = 맨 뒤 / y 1 = 위, 3 = 아래.
	이 순서로 돌면 이웃 무늬끼리 늘 겹치는 칸이 있다(앞 두 줄 ↔ 뒤 두 줄만 안 겹치는데 둘은 이웃이 아니다).
]]
local DELETE_PRESETS: { { Name: string, Keep: { { number } } } } = {
	{ Name = "앞 두 줄", Keep = { { 1, 1 }, { 1, 2 }, { 1, 3 }, { 2, 1 }, { 2, 2 }, { 2, 3 } } },
	{ Name = "가운데 라인", Keep = { { 1, 2 }, { 2, 2 }, { 3, 2 }, { 4, 2 }, { 5, 2 }, { 6, 2 } } },
	{ Name = "뒤 두 줄", Keep = { { 5, 1 }, { 5, 2 }, { 5, 3 }, { 6, 1 }, { 6, 2 }, { 6, 3 } } },
	{ Name = "번개 무늬", Keep = { { 1, 1 }, { 2, 2 }, { 3, 3 }, { 4, 1 }, { 5, 2 }, { 6, 3 } } },
	{ Name = "양 끝 기둥", Keep = { { 1, 1 }, { 1, 2 }, { 1, 3 }, { 6, 1 }, { 6, 2 }, { 6, 3 } } },
}
GridBattle.DELETE_PRESETS = DELETE_PRESETS
-- 회복 칸: 턴 끝에 최대 체력의 15%
local HEAL_RATIO = 0.3 -- 2026-10-04 사용자: 힐장판 더 세게(15% → 30%, 회복 불가 중에도 반은 들어감 — 아래)
-- 보스 도트 경감 99%
-- 2026-10-04 리워크: 디버그 도트 경감 99% → 0(대신 화염 저항 90% — EnemyDefinitions Resist)
local BOSS_DOT_CUT = 0
-- 화염 피해는 한 번에 이만큼까지만(2026-10-04 리워크)
local FIRE_DAMAGE_CAP = 90000
-- 검수 준비중: 그 칸에서 쓰는 스킬 주는 피해 +400%
local PENDING_OUT = 4.0
-- 검수중: 받는 피해 +200%, 턴 끝 최대 체력 4% 고정 피해(이 효과로는 죽지 않음), 2턴 뒤 스테미나 20
--   (2026-10-02 사용자 너프: 20% → 9%, 죽지 않게)
-- 검수 비용 9% → 4%, 블루스크린 연쇄 35% → 15%(2026-11-06 사용자 "체퍼댐 대폭 너프")
local BLUE_CHAIN_RATIO = 0.15
local CHECKING_IN, CHECKING_COST, CHECKING_STAMINA, CHECKING_STAMINA_TURNS = 3.0, 0.04, 20, 2
-- 테스터: 주는 피해 +3500%, 치명 +100%, 받는 피해 −80%, 방어막 80(1턴) (2026-10-02 사용자: +3000% → +3500%, 2026-10-03: 방어막 200 → 80)
local TESTER_OUT, TESTER_CRIT, TESTER_IN, TESTER_SHIELD = 35.0, 1.0, 0.2, 30 -- 2026-10-04 방어막 80 → 30
-- 묶임 면역(2026-10-03 사용자: 묶임을 한 번 당한 뒤 2턴은 다시 묶이지 않게). 묶이는 순간 3 — 묶인 그 턴 끝과 다음 두 턴 끝에는 안 묶인다
-- (묶인 턴엔 칸을 못 옮겨 예고 칸 위에서 또 끝나기 쉽다 — 예전엔 내내 묶였다)
local LOCK_IMMUNE_TURNS = 3
-- 결투사 패리: 받는 피해 10%, 원래 피해의 45% 를 되돌린다(2026-12-21 사용자 승인 B5: 90 → 45)
local PARRY_KEEP, PARRY_REFLECT = 0.1, 0.45
GridBattle.PARRY_KEEP, GridBattle.PARRY_REFLECT = PARRY_KEEP, PARRY_REFLECT
--[[
	자동 패링(회피) 확률 상한(2026-11-08 사용자 Q13): "전체 자동 패리 확률을 50%로 캡". 한 번의 피격 판정에서 보정값 AutoParry + 카드(info.AutoParry)
	+ 스탯(민첩·운의 AutoDodge)을 합친 값이 이 위로 못 간다. 「네 번의 준비, 한 번의 반격」 확정 패링·집중 4 자동 패링(확률 아님)은 상관없다.
]]
local AUTO_PARRY_CAP = 0.5
GridBattle.AUTO_PARRY_CAP = AUTO_PARRY_CAP
-- 스탯 한 점당 자동 회피·패링 확률(StatDefinitions.PerPoint 의 AutoDodge: 민첩 0.3% · 운 0.05%) / 체력 한 점당 받는 피해 감소와 그 상한
local AGILITY_AUTO_DODGE, LUCK_AUTO_DODGE = 0.003, 0.0005
local VITALITY_TAKEN_CUT, VITALITY_TAKEN_CAP = 0.001, 0.2
-- 이 공격을 QTE 없이 그대로 맞는가(결투사는 회피 불가 공격도 패리할 수 있다)
function GridBattle.IsUnavoidable(state: any, skill: any): boolean
	return skill.Unavoidable == true and state.AllyClassId ~= "Duelist"
end
GridBattle.PENDING_OUT, GridBattle.CHECKING_IN, GridBattle.CHECKING_COST = PENDING_OUT, CHECKING_IN, CHECKING_COST
GridBattle.TESTER_OUT, GridBattle.TESTER_IN, GridBattle.TESTER_SHIELD = TESTER_OUT, TESTER_IN, TESTER_SHIELD
-- 버프 칸: 주는 피해 +40%, 받는 피해 ×0.8 / 버그 칸: 주는 피해 −30%, 받는 피해 ×1.4
local BUFF_OUT, BUFF_IN = 0.4, 0.8
local DEBUFF_OUT, DEBUFF_IN = -0.3, 1.4

--[[
	2026-10-03 사용자 요청으로 더한 것 — 핵심은 "반복성을 통한 지루함을 최대한 줄이는 것".
	  4페이즈   보스 체력 합 75·50·25% 아래로 갈 때마다. 페이즈마다 부위 넷 모두 스킬 하나씩 해금(BattleSkills Phase).
	            1페이즈는 정해진 박자(배우는 단계), 2페이즈부터 부위마다 쓸 수 있는 스킬 중 가중 무작위(같은 스킬 연속 금지 — 그것뿐이면 쉰다).
	            페이즈 진입 버프: 2 최적화(최대 스테미나 +20, 가득) · 3 멀티스레드(부위마다 두 번 행동) · 4 커널 모드(피해 +30%·회복 +15)
	  스테미나  스킬마다 비용(StaminaCost), 매 턴 BOSS_STAMINA_REGEN 회복. 모자라면 그 부위는 쉰다.
	            턴 시작에 BOSS_OVERHEAT_AT 아래면 과부하 — 공격 없이 칸 기믹만, 보스가 받는 피해 ×BOSS_OVERHEAT_TAKEN.
	            플레이어가 깎는다: 회피 성공 −6 · 패리 −10 · 충전 끊기 −30 (뇌지컬: 보스 스테미나를 말려 과부하를 만든다)
	  보스 버프 감시식·루트 권한·오버클럭·의존성 지옥·커널 모드(BOSS_BUFFS). 방어력 증가·자힐은 없다(사용자).
	  충전      포맷·커널 패닉 — 한 턴 충전, 그 부위에 BreakRatio 만큼 피해를 주면 끊긴다(다음 턴 터지기 전까지 두 턴 기회).
	  궁극기    블루스크린 — 3턴째부터, 아군 칸 전부 지금 체력 50%(회피·막기 불가), 맞으면 3턴 회복 불가.
	  검수 칸   부위가 모두 부서져도 계속(서브코어-삭제가 부서지면 코어가 이어 한다). 검은 칸 부작용은 부위를 부술 때마다 하나씩 사라진다:
	            머리 → 스테미나 후유증 · 서브코어-삭제 → 최대 체력 4% 고정 피해 · 서브코어-패치 → 받는 피해 +200%.
]]
local BOSS_STAMINA_MAX, BOSS_STAMINA_START, BOSS_STAMINA_REGEN = 100, 80, 40
local BOSS_OVERHEAT_AT, BOSS_OVERHEAT_TAKEN = 15, 1.5
local BOSS_DRAIN_DODGE, BOSS_DRAIN_PARRY, BOSS_DRAIN_BREAK = 6, 10, 30
local BOSS_ULT_FROM_TURN = 3
local BOSS_PHASE_AT = { 0.75, 0.5, 0.25 }
GridBattle.BOSS_PHASE_AT = BOSS_PHASE_AT
GridBattle.BOSS_OVERHEAT_AT, GridBattle.BOSS_ULT_FROM_TURN = BOSS_OVERHEAT_AT, BOSS_ULT_FROM_TURN
-- 보스 버프: Damage 가하는 피해 +비율, Regen 스테미나 회복 +, CostCut 스킬 비용 −비율, NoGuard 막기(가드) 무시
local BOSS_BUFFS: { [string]: any } = {
	Watchpoint = { Name = "감시식", Turns = 2, Damage = 0.4 },
	Sudo = { Name = "루트 권한", Turns = 2, NoGuard = true },
	Overclock = { Name = "오버클럭", Turns = 3, Damage = 0.25, Regen = 20 },
	DependencyHell = { Name = "의존성 지옥", Turns = 2, CostCut = 0.5 },
	KernelMode = { Name = "커널 모드", Turns = math.huge, Damage = 0.3, Regen = 15 },
	-- 먼저 부순 부위에 따라 남은 보스가 얻는 원한 버프(아이디어 4 — 부수는 순서로 공략이 갈린다)
	Grudge_Head = { Name = "눈먼 분노", Turns = math.huge, Damage = 0.2 },
	Grudge_DeleteArm = { Name = "백업 복원", Turns = math.huge, Regen = 15 },
	Grudge_PatchArm = { Name = "무결성 붕괴", Turns = math.huge, CostCut = 0.25 },
	-- 판 변주 · 마지막 발악이 거는 것
	Variant_HotBlood = { Name = "과열 체질", Turns = math.huge, Damage = 0.15 },
	LastOverdrive = { Name = "코어 폭주", Turns = math.huge, CostCut = 0.5 },
}
--[[
	판 변주(아이디어 5): 보스전마다 규칙 하나를 무작위로 건다(전투 시작 로그·체력바·정보 창에 보인다).
	마지막 발악(아이디어 14): 코어만 남으면 셋 중 하나.
]]
local BOSS_VARIANTS: { { Id: string, Name: string, Text: string } } = {
	{ Id = "NoHealCell", Name = "회복 칸 없음", Text = "이번 판은 회복 칸이 깔리지 않음." },
	{ Id = "DoubleBuff", Name = "버프 칸 넷", Text = "이번 판은 버프 칸이 넷 깔림." },
	{ Id = "LongBlack", Name = "오래 남는 검은 칸", Text = "이번 판은 검은 칸이 2턴 남음." },
	{ Id = "HotBlood", Name = "과열 체질", Text = "과부하 기준 30 · 보스 가하는 피해 +15%." },
	{ Id = "FastThread", Name = "고속 스레드", Text = "2페이즈부터 부위마다 두 번 행동." },
}
GridBattle.BOSS_VARIANTS = BOSS_VARIANTS
local LAST_STANDS: { { Id: string, Name: string, Text: string } } = {
	{ Id = "Overdrive", Name = "코어 폭주", Text = "코어가 한 턴에 세 번 행동 · 스킬 비용 −50%." },
	{ Id = "BlueChain", Name = "블루스크린 연쇄", Text = "블루스크린 재사용 2턴 · 대신 지금 체력 15%." },
	{ Id = "Purge", Name = "검수 폭주", Text = "검수가 네 칸만 남기고 · 검은 칸이 2턴 남음." },
}
GridBattle.BOSS_LAST_STANDS = LAST_STANDS
-- 적응형 패치(아이디어 3): 같은 스킬을 잇달아 쓰면 보스가 받는 그 스킬 피해 −15%씩(최대 −45%)
local ADAPT_CUT, ADAPT_MAX = 0.15, 3
GridBattle.ADAPT_CUT = ADAPT_CUT
GridBattle.BOSS_BUFFS = BOSS_BUFFS
-- 부위마다 고를 수 있는 스킬(칸 기믹 DeleteCells·패치 적용은 따로 돈다). 해금 페이즈는 BattleSkills 의 Phase
local PART_POOL: { [string]: { string } } = {
	Head = { "BreakpointBeam", "StackTrace", "Watchpoint", "BreakStorm" },
	DeleteArm = { "ForceQuit", "Sudo", "Format" },
	PatchArm = { "ForcedPatch", "Hotfix", "BugPlant", "DependencyHell" },
	Core = { "MemoryLeak", "NullPointer", "CoreDump", "Overclock", "KernelPanic", "InfiniteRecursion", "BlueScreen" },
}
local PART_ORDER = { "Core", "Head", "PatchArm", "DeleteArm" }
local KIND_WEIGHT: { [string]: number } = { Attack = 3, Buff = 2, Charge = 2, Ultimate = 4 }

local function bossBuffTotal(boss: BossState, field: string): number
	local total = 0
	for _, b in boss.Buffs do
		local v = (BOSS_BUFFS[b.Id] or {})[field]
		if type(v) == "number" then
			total += v
		elseif v == true then
			total += 1
		end
	end
	return total
end

--[[
	판 변주 뽑기. 2026-10-03 사용자: 판 변주가 늘 [회복 칸 없음]만 나왔다(전투 난수 씨앗이 층 번호라 1층은 늘 같은 것) →
	매 턴 보스가 계획을 세울 때 새로 뽑는다(직전과 다른 것). 과열 체질 버프는 그 변주일 때만 붙는다.
	FixedVariant 이면(시험) 그대로 둔다.
]]
local function rollVariant(state: State)
	local boss = state.Boss :: BossState
	if boss.FixedVariant then
		return
	end
	local pool = {}
	for _, v in BOSS_VARIANTS do
		if v.Id ~= boss.Variant then
			table.insert(pool, v)
		end
	end
	local v = pool[math.floor(nextRandom(state) * #pool) + 1]
	for i = #boss.Buffs, 1, -1 do
		if boss.Buffs[i].Id == "Variant_HotBlood" then
			table.remove(boss.Buffs, i)
		end
	end
	boss.Variant = v.Id
	if v.Id == "HotBlood" then
		table.insert(boss.Buffs, { Id = "Variant_HotBlood", Turns = math.huge })
	end
	pushLog(state, string.format("판 변주 — [%s] %s", v.Name, v.Text))
end

-- 칼리스토가 주는 모든 피해 배율(2026-11-08 사용자: "긴장감이 없다" — 2배 → 2026-12-19 레벨·카드가 빠져 도로 1배). 체력 배율은 그대로. callistoBase·알카이드·두베 …가 곱하는 PowerScale 에 처음부터 들어간다
local CALLISTO_DAMAGE_MULT = 1
GridBattle.CallistoDamage = CALLISTO_DAMAGE_MULT -- 보스 설명 창이 실제 피해를 적을 때 쓴다

local function spawnBoss(state: State, def: EnemyDefinitions.EnemyDefinition, healthScale: number, powerScale: number)
	local boss: BossState = {
		Id = def.Id,
		Parts = {},
		Deleted = {},
		Mods = {},
		Stagger = 0,
		Phase = 1,
		Stamina = BOSS_STAMINA_START,
		MaxStamina = BOSS_STAMINA_MAX,
		Overheat = 0,
		Buffs = {},
		Cooldowns = {},
		LastUsed = {},
		PartStun = {},
		Charge = nil,
		NoHeal = 0,
		Removed = {},
		DeletePlan = nil,
		Variant = "",
		Combo = {},
		ComboNotes = {},
		AdaptCount = 0,
	}
	for _, part in def.Parts or {} do
		local id = "boss_" .. part.Key
		local health = math.max(1, math.floor(part.Health * healthScale))
		state.Units[id] = {
			Id = id,
			Name = part.Name,
			Side = "Enemy",
			Health = health,
			MaxHealth = health,
			Power = math.max(1, math.floor(def.Power * powerScale)),
			Groggy = GroggyGauge.New(),
			Taunt = 0,
			Status = BattleStatus.New(),
			Faith = 0,
			Stamina = 0,
			MaxStamina = 0,
			SkillIndex = 1,
			Alive = true,
			Cooldowns = {},
			Part = part.Key,
			Block = part.Cells,
			Resist = def.Resist,
		}
		BattleGrid.PlaceBlock(state.Grid, id, "Enemy", part.Cells)
		boss.Parts[part.Key] = id
	end
	state.Boss = boss
	rollVariant(state)
end

-- 아군이 선 칸의 효과("Buff" | "Debuff" | "Heal" | nil)
local function standingMod(state: State): string?
	local boss = state.Boss
	local cell = BattleGrid.CellOf(state.Grid, state.AllyId)
	if not boss or not cell then
		return nil
	end
	return boss.Mods[BattleGrid.CellKey("Ally", cell.X, cell.Y)]
end

-- (2026-10-02 사용자: 보스 부위가 선 라인에 있어야만 때리는 규칙을 없앰 — 아래 함수는 쓰지 않는다)
local function _bossLaneOk(state: State, unit: Unit): boolean
	if not unit.Block then
		return true
	end
	local cell = BattleGrid.CellOf(state.Grid, state.AllyId)
	if not cell then
		return false
	end
	for _, c in unit.Block do
		if c[2] == cell.Y then
			return true
		end
	end
	return false
end

-- 살아 있는 부위(없으면 nil)
local function bossPart(state: State, key: string): Unit?
	local boss = state.Boss
	local unit = boss and state.Units[boss.Parts[key] or ""]
	return if unit and unit.Alive then unit else nil
end

-- 코어인데 다른 부위가 아직 살아 있나(그동안 코어는 체력 1 아래로 안 내려간다 — 2026-10-02 사용자)
local function coreLocked(state: State, unit: Unit): boolean
	local boss = state.Boss
	if not boss or unit.Part ~= "Core" then
		return false
	end
	for key, id in boss.Parts do
		local other = state.Units[id]
		if key ~= "Core" and other and other.Alive then
			return true
		end
	end
	return false
end
GridBattle.CoreLocked = coreLocked

-- 부위가 부서졌다(damageUnit·DebugSetHealth 가 쓰러뜨린 직후)
-- 2026-10-03 사용자: 검수 칸은 남기고, 부위마다 검은 칸 부작용을 하나씩 없앤다
local function bossPartBroken(state: State, unit: Unit)
	local boss = state.Boss
	if not boss or not unit.Part then
		return
	end
	unit.Plan = nil
	unit.Plans = nil
	if boss.Charge and boss.Charge.Part == unit.Part then
		boss.Charge = nil
	end
	-- 먼저 부순 부위 → 남은 보스의 원한 버프(코어 빼고 첫 파괴만)
	if unit.Part ~= "Core" and not boss.FirstBroken then
		boss.FirstBroken = unit.Part
		local id = "Grudge_" .. unit.Part
		if BOSS_BUFFS[id] then
			table.insert(boss.Buffs, { Id = id, Turns = math.huge })
			pushLog(state, string.format("원한 — %s 먼저 부서졌다: 디버그가 [%s]를 얻는다", unit.Name, BOSS_BUFFS[id].Name))
		end
	end
	-- 코어만 남았다 → 마지막 발악(셋 중 하나)
	if unit.Part ~= "Core" and not boss.LastStand then
		local others = 0
		for key, id in boss.Parts do
			local u = state.Units[id]
			if key ~= "Core" and key ~= unit.Part and u and u.Alive then
				others += 1
			end
		end
		if others == 0 then
			local pick = LAST_STANDS[math.floor(nextRandom(state) * #LAST_STANDS) + 1]
			boss.LastStand = pick.Id
			if pick.Id == "Overdrive" then
				table.insert(boss.Buffs, { Id = "LastOverdrive", Turns = math.huge })
			end
			pushLog(state, string.format("마지막 발악 — [%s] %s", pick.Name, pick.Text))
		end
	end
	if unit.Part == "Head" then
		boss.Stagger = 1
		boss.Removed.Stamina = true
		boss.StaminaDebt = {}
		pushLog(state, "중단점 머리 파괴 — 디버그가 한 턴 멈칫한다 · 검은 칸 스테미나 후유증이 사라졌다")
	elseif unit.Part == "DeleteArm" then
		boss.Removed.Cost = true
		pushLog(state, "서브코어-삭제 파괴 — 검수는 코어가 이어 한다 · 검은 칸 고정 피해가 사라졌다")
	elseif unit.Part == "PatchArm" then
		for key, kind in boss.Mods do
			if kind == "Debuff" then
				boss.Mods[key] = nil
			end
		end
		boss.Removed.Hurt = true
		pushLog(state, "서브코어-패치 파괴 — 버그 칸이 사라지고 버프·회복 칸은 굳었다 · 검은 칸 받는 피해 증가가 사라졌다")
	elseif unit.Part == "Core" then
		for _, id in boss.Parts do
			local other = state.Units[id]
			if other and other.Alive then
				other.Health = 0
				other.Alive = false
				other.Plan = nil
				other.Plans = nil
				BattleGrid.Remove(state.Grid, id)
			end
		end
		pushLog(state, "디버그 코어 파괴 — 디버그가 무너진다")
	end
end

-- 충전을 끊었다(damageUnit 이 충전한 부위에 피해를 쌓아 BreakRatio 를 넘겼을 때)
local function breakCharge(state: State)
	local boss = state.Boss :: BossState
	local charge = boss.Charge
	if not charge or charge.Broken then
		return
	end
	charge.Broken = true
	boss.Stamina = math.max(0, boss.Stamina - BOSS_DRAIN_BREAK)
	boss.PartStun[charge.Part] = 1
	for _, id in boss.Parts do
		local u = state.Units[id]
		for _, plan in (u and u.Plans) or {} do
			if plan.Release then
				plan.Canceled = true
			end
		end
	end
	local skill = BattleSkills.ById(charge.SkillId)
	pushLog(state, string.format("%s 충전을 끊었다 — 1턴 멈춤 · 보스 스테미나 −%d", if skill then skill.Name else "?", BOSS_DRAIN_BREAK))
end

-- 아군이 검은 칸(검수됨!) 위에 있나
local function onChecked(state: State): boolean
	local boss = state.Boss
	local cell = BattleGrid.CellOf(state.Grid, state.AllyId)
	return boss ~= nil and cell ~= nil and boss.Deleted[BattleGrid.CellKey("Ally", cell.X, cell.Y)] ~= nil
end

-- 아군이 이번 턴 끝에 검은 칸이 될 칸(검수 준비중) 위에 있나
local function onPending(state: State): boolean
	local boss = state.Boss
	local plan = boss and boss.DeletePlan
	local cell = BattleGrid.CellOf(state.Grid, state.AllyId)
	if not plan or not cell then
		return false
	end
	for _, c in plan.Cells do
		if c[1] == cell.X and c[2] == cell.Y then
			return true
		end
	end
	return false
end

-- 켜진(지워지지 않은) 아군 칸 {x, y} 전부
local function enabledAllyCells(state: State): { { number } }
	local cells = {}
	for x = 1, state.Grid.Width do
		for y = 1, state.Grid.Height do
			if BattleGrid.IsEnabled(state.Grid, "Ally", x, y) then
				table.insert(cells, { x, y })
			end
		end
	end
	return cells
end

--[[
	추적(Seek)·대상 기준 공격의 대상 아군(2026-11-08 파티, 사용자 답 Q8): 살아 있는 아군 중 무작위로 원래 대상을 뽑고,
	[도발]이 있는 다른 아군(가장 높은 쪽, 같으면 Id 순)이 확률로 가로챈다.
	  가로챌 확률% = ([도발] × 10) × (1 − 원래 대상의 현재 체력 ÷ 최대 체력)
	예고 때 한 번만 정해 Plan.TargetId 에 적는다(해소 때 다시 굴리지 않는다). 산 아군이 하나뿐이면 rng 를 쓰지 않는다(솔로 재현).
]]
local function pickTarget(state: State, rng: () -> number): Unit?
	local list = targetableAllies(state)
	if #list <= 1 then
		return list[1]
	end
	local intended = list[math.floor(rng() * #list) + 1]
	local best: Unit? = nil
	for _, u in list do
		if u ~= intended and u.Taunt > 0 and (not best or u.Taunt > best.Taunt) then
			best = u
		end
	end
	if best then
		local chance = math.clamp(best.Taunt * 10 / 100, 0, 1) * (1 - math.clamp(intended.Health / math.max(intended.MaxHealth, 1), 0, 1))
		if rng() < chance then
			pushLog(state, string.format("%s 도발 — %s 대신 노려진다", best.Name, intended.Name))
			return best
		end
	end
	return intended
end

-- 단일 지정 공격(추적 등)이 노릴 아군. [공격 대상이 되지 않음]은 빠진다(다른 아군이 다 쓰러지면 풀림). 시험·2단계가 쓴다
function GridBattle.PickTarget(state: State, rng: () -> number): Unit?
	return pickTarget(state, rng)
end

-- pool 에서 조건에 맞는 칸 하나를 무작위로 뽑아 빼낸다
local function takeCell(pool: { { number } }, rng: () -> number, ok: ((c: { number }) -> boolean)?): { number }?
	local fits = {}
	for index, c in pool do
		if not ok or ok(c) then
			table.insert(fits, index)
		end
	end
	if #fits == 0 then
		return nil
	end
	return table.remove(pool, fits[math.floor(rng() * #fits) + 1])
end

-- 서브코어-패치: 버프 칸 둘(하나는 머리가 노리는 라인), 버그 칸 둘, 회복 칸 하나를 새로 깐다
local function patchCells(state: State, rng: () -> number, beamLane: number?, keepNext: { [string]: boolean }?)
	local boss = state.Boss :: BossState
	boss.Mods = {}
	-- 검은 칸에는 깔지 않는다
	local pool = {}
	for _, c in enabledAllyCells(state) do
		if not boss.Deleted[BattleGrid.CellKey("Ally", c[1], c[2])] then
			table.insert(pool, c)
		end
	end
	-- 이번 턴 끝 칸 삭제에서 살아남는 칸(없으면 조건 없음)
	local stays = function(c: { number }): boolean
		return keepNext == nil or next(keepNext) == nil or keepNext[c[1] .. "," .. c[2]] == true
	end
	local inLane = function(c: { number }): boolean
		return (beamLane == nil or c[2] == beamLane) and stays(c)
	end
	local offLane = function(c: { number }): boolean
		return (beamLane == nil or c[2] ~= beamLane) and stays(c)
	end
	local picks: { { any } } = { { "Buff", inLane }, { "Heal", offLane }, { "Buff", offLane }, { "Debuff", nil }, { "Debuff", nil } }
	if boss.Variant == "NoHealCell" then
		table.remove(picks, 2)
	elseif boss.Variant == "DoubleBuff" then
		table.insert(picks, { "Buff", offLane })
		table.insert(picks, { "Buff", nil })
	end
	for _, pick in picks do
		local c = takeCell(pool, rng, pick[2]) or takeCell(pool, rng, stays) or takeCell(pool, rng)
		if c then
			boss.Mods[BattleGrid.CellKey("Ally", c[1], c[2])] = pick[1]
		end
	end
	pushLog(state, "패치 적용 — 버프·버그·회복 칸이 바뀌었다")
end

-- 보스 체력 합 비율(부위 넷)
local function bossHealthRatio(state: State): number
	local boss = state.Boss :: BossState
	local hp, max = 0, 0
	for _, id in boss.Parts do
		local u = state.Units[id]
		if u then
			hp += math.max(0, u.Health)
			max += u.MaxHealth
		end
	end
	return if max > 0 then hp / max else 0
end
GridBattle.BossHealthRatio = bossHealthRatio

-- 페이즈 올리기(내려가지 않는다). 들어갈 때 특수 버프
local function updateBossPhase(state: State)
	local boss = state.Boss :: BossState
	local ratio = bossHealthRatio(state)
	local want = 1
	for i, at in BOSS_PHASE_AT do
		if ratio < at then
			want = i + 1
		end
	end
	while boss.Phase < want do
		boss.Phase += 1
		if boss.Phase == 2 then
			boss.MaxStamina += 20
			boss.Stamina = boss.MaxStamina
			pushLog(state, "2페이즈 — [최적화] 최대 스테미나 +20 · 스테미나 가득 · 부위마다 새 스킬 해금")
		elseif boss.Phase == 3 then
			pushLog(state, "3페이즈 — [멀티스레드] 부위마다 한 턴에 두 번 행동 · 새 스킬 해금")
		elseif boss.Phase == 4 then
			table.insert(boss.Buffs, { Id = "KernelMode", Turns = math.huge })
			pushLog(state, "4페이즈 — [커널 모드] 보스 가하는 피해 +30% · 스테미나 회복 +15 · 새 스킬 해금")
		end
	end
end

local function bossCost(boss: BossState, skill: BattleSkills.Skill): number
	return math.floor((skill.StaminaCost or 0) * (1 - math.min(0.9, bossBuffTotal(boss, "CostCut"))))
end

local function buffActive(boss: BossState, id: string): boolean
	for _, b in boss.Buffs do
		if b.Id == id then
			return true
		end
	end
	return false
end

-- 이 부위가 지금 이 스킬을 쓸 수 있나(해금·비용·재사용·버프 중복·충전 하나만·궁극기 3턴)
local function bossCanUse(state: State, skillId: string): boolean
	local boss = state.Boss :: BossState
	local skill = BattleSkills.ById(skillId)
	if not skill then
		return false
	end
	if (skill.Phase or 1) > boss.Phase or (boss.Cooldowns[skillId] or 0) > 0 or bossCost(boss, skill) > boss.Stamina then
		return false
	end
	if skill.BossKind == "Buff" and BOSS_BUFFS[skillId] and buffActive(boss, skillId) then
		return false
	end
	if skill.BossKind == "Charge" and boss.Charge then
		return false
	end
	if skill.BossKind == "Ultimate" and state.Turn < BOSS_ULT_FROM_TURN then
		return false
	end
	if skillId == "Hotfix" and boss.Stamina > boss.MaxStamina - 30 then
		return false
	end
	return true
end

-- 1페이즈: 읽을 수 있는 정해진 박자(배우는 단계). 궁극기만 3턴째부터 끼어든다
local function phaseOneSkill(state: State, key: string): string?
	local turn = state.Turn
	if key == "Head" then
		return "BreakpointBeam"
	elseif key == "PatchArm" then
		return if turn % 2 == 0 then "ForcedPatch" else nil
	elseif key == "Core" then
		if bossCanUse(state, "BlueScreen") then
			return "BlueScreen"
		end
		return if turn % 4 == 0 then "CoreDump" elseif turn % 2 == 0 then "NullPointer" else "MemoryLeak"
	end
	return nil
end

-- 2페이즈부터: 쓸 수 있는 것 중 가중 무작위. 바로 전에 쓴 것·이번 턴에 이미 쓴 것은 고르지 않는다 —
-- 그것밖에 없으면 차라리 쉰다(같은 스킬 반복 금지, 2026-10-03 사용자: 반복성 줄이기)
local function pickBossSkill(state: State, key: string, rng: () -> number, usedNow: { [string]: boolean }): string?
	local boss = state.Boss :: BossState
	local options = {}
	for _, id in PART_POOL[key] or {} do
		if not usedNow[id] and boss.LastUsed[key] ~= id and bossCanUse(state, id) then
			table.insert(options, id)
		end
	end
	local total = 0
	for _, id in options do
		total += KIND_WEIGHT[(BattleSkills.ById(id) :: any).BossKind or "Attack"] or 1
	end
	if total <= 0 then
		return nil
	end
	local roll = rng() * total
	for _, id in options do
		roll -= KIND_WEIGHT[(BattleSkills.ById(id) :: any).BossKind or "Attack"] or 1
		if roll <= 0 then
			return id
		end
	end
	return options[#options]
end

-- 스킬이 겨눌 아군 칸(켜진 칸만). Safe = 비켜 간 칸(중단점 폭풍)
local function bossCells(state: State, skillId: string, rng: () -> number, ally: BattleGrid.Cell): ({ { number } }, { { number } }?)
	local boss = state.Boss :: BossState
	local grid = state.Grid
	local all = enabledAllyCells(state)
	local cells = {}
	local function where(ok: (c: { number }) -> boolean)
		for _, c in all do
			if ok(c) then
				table.insert(cells, c)
			end
		end
	end
	if skillId == "BreakpointBeam" then
		where(function(c)
			return c[2] == ally.Y
		end)
	elseif skillId == "ForcedPatch" or skillId == "StackTrace" then
		where(function(c)
			return c[1] == ally.X
		end)
	elseif skillId == "CoreDump" then
		where(function(c)
			return boss.Mods[BattleGrid.CellKey("Ally", c[1], c[2])] ~= "Buff"
		end)
	elseif skillId == "NullPointer" then
		local other = ally.Y
		while other == ally.Y do
			other = math.floor(rng() * grid.Height) + 1
		end
		where(function(c)
			return c[2] == ally.Y or c[2] == other
		end)
	elseif skillId == "MemoryLeak" then
		local parity = (ally.X + ally.Y) % 2
		where(function(c)
			return (c[1] + c[2]) % 2 == parity
		end)
	elseif skillId == "ForceQuit" then
		where(function(c)
			return math.abs(c[1] - ally.X) <= 1 and math.abs(c[2] - ally.Y) <= 1
		end)
	elseif skillId == "InfiniteRecursion" then
		where(function(c)
			return c[1] == ally.X or c[2] == ally.Y
		end)
	elseif skillId == "BugPlant" then
		local pool = {}
		for _, c in all do
			if c[1] == ally.X and c[2] == ally.Y then
				table.insert(cells, c)
			else
				table.insert(pool, c)
			end
		end
		for _ = 1, 3 do
			local c = takeCell(pool, rng)
			if c then
				table.insert(cells, c)
			end
		end
	elseif skillId == "BreakStorm" then
		local pool = table.clone(all)
		local safe = {}
		for _ = 1, 2 do
			local c = takeCell(pool, rng)
			if c then
				table.insert(safe, c)
			end
		end
		return pool, safe
	elseif skillId == "BlueScreen" or skillId == "KernelPanicBurst" then
		cells = all
	end
	return cells, nil
end

-- 보스 버프를 건다(이미 있으면 남은 턴을 새로)
local function addBossBuff(state: State, id: string)
	local boss = state.Boss :: BossState
	local def = BOSS_BUFFS[id]
	if not def then
		return
	end
	for _, b in boss.Buffs do
		if b.Id == id then
			b.Turns = def.Turns
			return
		end
	end
	table.insert(boss.Buffs, { Id = id, Turns = def.Turns })
end

-- 보스 예고. 부위는 움직이지 않는다. 1페이즈는 박자대로, 2페이즈부터 고른다(위 설명)
local function bossPlan(state: State, rng: () -> number, planned: { Unit })
	local boss = state.Boss :: BossState
	for _, id in boss.Parts do
		local unit = state.Units[id]
		if unit then
			unit.Plan = nil
			unit.Plans = nil
		end
	end
	boss.DeletePlan = nil
	updateBossPhase(state)
	-- 판 변주는 턴마다 바뀐다(첫 턴은 전투 시작에 뽑은 것)
	if state.Turn ~= 1 then
		rollVariant(state)
	end
	if boss.Stagger > 0 then
		boss.Stagger -= 1
		pushLog(state, "디버그가 멈칫했다 — 이번 턴은 예고가 없다")
		return
	end
	local anyAlly = allyUnits(state)[1]
	if not anyAlly or not BattleGrid.CellOf(state.Grid, anyAlly.Id) then
		return
	end
	-- 파티: 부위마다 이번 턴 노릴 아군을 하나 정한다(도발 최대 → rng). 솔로는 늘 그 하나
	local targetMemo: { [string]: { Unit: Unit, Cell: BattleGrid.Cell } } = {}
	local function targetFor(key: string?): (Unit?, BattleGrid.Cell?)
		local k = key or ""
		local t = targetMemo[k]
		if not t then
			local u = pickTarget(state, rng)
			local cell = u and BattleGrid.CellOf(state.Grid, u.Id)
			if not u or not cell then
				return nil, nil
			end
			t = { Unit = u, Cell = cell }
			targetMemo[k] = t
		end
		return t.Unit, t.Cell
	end
	local grid = state.Grid
	local turn = state.Turn

	-- 계획 하나를 부위에 단다(같은 부위에 두 번째면 Plans 뒤에)
	local function attach(unit: Unit, plan: any)
		unit.Plans = unit.Plans or {}
		table.insert(unit.Plans :: { any }, plan)
		unit.Plan = (unit.Plans :: { any })[1]
		if #(unit.Plans :: { any }) == 1 then
			table.insert(planned, unit)
		end
		table.insert(state.Planned, unit.Id)
	end
	local function stunned(unit: Unit): boolean
		if GroggyGauge.IsStunned(unit.Groggy) then
			pushLog(state, string.format("%s 그로기 — 행동 불가", unit.Name))
			return true
		end
		if (boss.PartStun[unit.Part or ""] or 0) > 0 then
			pushLog(state, string.format("%s 멈춤 — 이번 턴 쉰다", unit.Name))
			return true
		end
		return false
	end
	-- 이번 턴 행동이 만드는 다음 턴 연계(끝에서 boss.Combo 로 넘긴다)
	local nextCombo, nextNotes = {}, {}
	-- 스킬 하나를 계획한다(스테미나·재사용·버프·충전 처리). 못 하면 false
	local function useSkill(unit: Unit, skillId: string): boolean
		local skill = BattleSkills.ById(skillId)
		if not skill then
			return false
		end
		local targetUnit, ally = targetFor(unit.Part)
		if not targetUnit or not ally then
			return false
		end
		local cells, safe = bossCells(state, skillId, rng, ally)
		local kind = skill.BossKind or "Attack"
		if (kind == "Attack" or kind == "Ultimate") and #cells == 0 then
			return false
		end
		boss.Stamina -= bossCost(boss, skill)
		if (skill.BossCooldown or 0) > 0 then
			boss.Cooldowns[skillId] = if skillId == "BlueScreen" and boss.LastStand == "BlueChain" then 2 else skill.BossCooldown :: number
		end
		boss.LastUsed[unit.Part or ""] = skillId
		-- 연계(버그 연쇄): 지난 턴 버그 심기 뒤 코어 공격은 버그 칸까지 번진다
		if unit.Part == "Core" and kind == "Attack" then
			for _, combo in boss.Combo do
				if combo.Kind == "Spread" then
					local have = {}
					for _, c in cells do
						have[c[1] .. "," .. c[2]] = true
					end
					for key, mod in boss.Mods do
						local x, y = string.match(key, "(%d+),(%d+)")
						local cx, cy = tonumber(x) :: number, tonumber(y) :: number
						if mod == "Debuff" and not have[cx .. "," .. cy] and BattleGrid.IsEnabled(grid, "Ally", cx, cy) then
							table.insert(cells, { cx, cy })
						end
					end
				end
			end
		end
		-- 다음 턴 연계(부위 행동이 문장처럼 이어진다 — 아이디어 1)
		if skillId == "BreakpointBeam" and bossPart(state, "PatchArm") then
			table.insert(nextCombo, { Kind = "Taint", Lane = ally.Y })
			table.insert(nextNotes, string.format("오염 추적: 다음 턴 서브코어-패치가 라인 %d 에 버그 칸", ally.Y))
		elseif skillId == "ForceQuit" then
			table.insert(nextCombo, { Kind = "Recall", X = ally.X, Y = ally.Y })
			table.insert(nextNotes, "강제 회수: 다음 검수가 이 3×3 을 반드시 지운다")
		elseif skillId == "BugPlant" and bossPart(state, "Core") then
			table.insert(nextCombo, { Kind = "Spread" })
			table.insert(nextNotes, "버그 연쇄: 다음 턴 코어 공격이 버그 칸까지 번진다")
		end
		local plan = { SkillId = skillId, Cells = cells, Kind = kind, Safe = safe, TargetId = targetUnit.Id }
		if kind == "Buff" then
			if BOSS_BUFFS[skillId] then
				addBossBuff(state, skillId)
				pushLog(state, string.format("%s — [%s] (%s)", unit.Name, skill.Name, BOSS_BUFFS[skillId].Name))
			elseif skillId == "Hotfix" then
				boss.Stamina = math.min(boss.MaxStamina, boss.Stamina + 40)
				for _, id in boss.Parts do
					local u = state.Units[id]
					if u and u.Alive then
						u.Status = BattleStatus.New()
					end
				end
				pushLog(state, string.format("%s — [핫픽스] 보스 스테미나 +40 · 부위 상태이상 해제", unit.Name))
			end
		elseif kind == "Charge" then
			boss.Charge = {
				Part = unit.Part,
				SkillId = skillId,
				Need = math.floor(unit.MaxHealth * (skill.BreakRatio or 0.1)),
				Dealt = 0,
				Stage = "Charging",
				Broken = false,
			}
			pushLog(state, string.format("%s — [%s] 충전 시작! %s에 %d 피해를 주면 끊긴다", unit.Name, skill.Name, unit.Name, boss.Charge.Need))
		end
		attach(unit, plan)
		return true
	end

	-- 과부하: 턴 시작 스테미나가 바닥이면 공격 없이 칸 기믹만
	boss.Overheat = if boss.Stamina < (if boss.Variant == "HotBlood" then 30 else BOSS_OVERHEAT_AT) then 1 else 0
	if boss.Overheat > 0 then
		pushLog(state, string.format("디버그 과부하 — 스테미나 %d · 이번 턴 공격하지 않음 · 받는 피해 +%d%%", boss.Stamina, math.floor((BOSS_OVERHEAT_TAKEN - 1) * 100 + 0.5)))
	end

	-- 충전 단계: 지난 턴 충전한 것이 끊기지 않았으면 이번 턴 터진다
	local release: string? = nil
	local charge = boss.Charge
	if charge then
		if charge.Broken then
			boss.Charge = nil
			charge = nil
		elseif charge.Stage == "Charging" then
			charge.Stage = "Release"
			release = charge.Part
		end
	end

	-- 칸 기믹 1: 검수(서브코어-삭제, 없으면 코어가 이어 한다). 포맷이 터지면 남는 칸이 둘뿐
	local arm = bossPart(state, "DeleteArm")
	local owner = arm or bossPart(state, "Core")
	local keepNext: { [string]: boolean } = {}
	if owner and not (arm and stunned(arm)) then
		if not boss.PresetStart then
			boss.PresetStart = math.floor(rng() * #DELETE_PRESETS) + 1
			boss.PresetStep = if rng() < 0.5 then 1 else -1
			boss.PresetCount = 0
		end
		local index = (boss.PresetStart - 1 + (boss.PresetCount :: number) * (boss.PresetStep :: number)) % #DELETE_PRESETS + 1
		local preset = DELETE_PRESETS[index]
		local keep = table.clone(preset.Keep)
		local formatted = charge and charge.SkillId == "Format" and charge.Stage == "Release"
		if boss.LastStand == "Purge" then
			while #keep > 4 do
				table.remove(keep, math.floor(rng() * #keep) + 1)
			end
		end
		-- 연계(강제 회수): 지난 턴 강제 종료 자리 3×3 은 이번 검수에서 반드시 지운다
		for _, combo in boss.Combo do
			if combo.Kind == "Recall" then
				for i = #keep, 1, -1 do
					local c = keep[i]
					if math.abs(c[1] - combo.X) <= 1 and math.abs(c[2] - combo.Y) <= 1 and #keep > 1 then
						table.remove(keep, i)
					end
				end
			end
		end
		if formatted then
			while #keep > 2 do
				table.remove(keep, math.floor(rng() * #keep) + 1)
			end
			pushLog(state, "포맷! — 이번 검수는 두 칸만 남긴다")
		end
		for _, c in keep do
			keepNext[c[1] .. "," .. c[2]] = true
		end
		local cells = {}
		for x = 1, grid.Width do
			for y = 1, grid.Height do
				if not keepNext[x .. "," .. y] then
					table.insert(cells, { x, y })
				end
			end
		end
		boss.PresetCount = (boss.PresetCount :: number) + 1
		boss.PresetName = if formatted then preset.Name .. " (포맷)" else preset.Name
		boss.DeletePlan = { Cells = cells, Owner = owner.Id }
		attach(owner, { SkillId = "DeleteCells", Cells = cells, Kind = "Gimmick" })
	end

	-- 칸 기믹 2: 패치 적용(서브코어-패치, 홀수 턴)
	local patch = bossPart(state, "PatchArm")
	local headCell: BattleGrid.Cell? = nil
	if bossPart(state, "Head") then
		local _, cell = targetFor("Head")
		headCell = cell
	end
	local headLane: number? = if headCell then headCell.Y else nil
	if patch and turn % 2 == 1 and not GroggyGauge.IsStunned(patch.Groggy) and (boss.PartStun.PatchArm or 0) <= 0 then
		patchCells(state, rng, headLane, keepNext)
	end

	-- 연계(오염 추적): 지난 턴 머리가 쏜 라인에 버그 칸 둘(서브코어-패치가 살아 있을 때)
	for _, combo in boss.Combo do
		if combo.Kind == "Taint" and patch then
			local n = 0
			for x = 1, grid.Width do
				local key = BattleGrid.CellKey("Ally", x, combo.Lane)
				if n < 2 and BattleGrid.IsEnabled(grid, "Ally", x, combo.Lane) and not boss.Deleted[key] and boss.Mods[key] ~= "Buff" then
					boss.Mods[key] = "Debuff"
					n += 1
				end
			end
			if n > 0 then
				pushLog(state, string.format("연계 — 오염 추적: 라인 %d 에 버그 칸", combo.Lane))
			end
		end
	end

	-- 검수 칸(이번 턴 끝에 지워질 칸) 위에는 회복·버프 칸을 두지 않는다(2026-10-09 사용자: 검수 칸 위 회복 칸은 버그).
	-- 패치는 홀수 턴에만 다시 까니 짝수 턴 새 검수와 겹친 옛 칸을 여기서 걷는다. 버그 칸은 원래 아무 데나 깔린다
	for _, c in (boss.DeletePlan and boss.DeletePlan.Cells) or {} do
		local key = BattleGrid.CellKey("Ally", c[1], c[2])
		if boss.Mods[key] == "Heal" or boss.Mods[key] == "Buff" then
			boss.Mods[key] = nil
		end
	end

	if boss.Overheat > 0 then
		boss.Combo, boss.ComboNotes = {}, {}
		return
	end

	-- 행동: 코어 → 머리 → 서브코어-패치 → 서브코어-삭제(스테미나를 이 순서로 쓴다). 3페이즈부터 두 번
	local actions = if boss.Phase >= 3 or (boss.Variant == "FastThread" and boss.Phase >= 2) then 2 else 1
	for _, key in PART_ORDER do
		local unit = bossPart(state, key)
		if not unit or stunned(unit) then
			continue
		end
		local usedNow: { [string]: boolean } = {}
		local n = if key == "Core" and boss.LastStand == "Overdrive" then 3 else actions
		for k = 1, n do
			local id: string? = nil
			if k == 1 and release == key and charge then
				-- 충전이 터진다(비용은 충전 때 냈다)
				local chargeSkill = BattleSkills.ById(charge.SkillId)
				local releaseId = chargeSkill and chargeSkill.Release
				if releaseId then
					local relUnit, relCell = targetFor(key)
					if not relUnit or not relCell then
						continue
					end
					local cells = bossCells(state, releaseId, rng, relCell)
					attach(unit, { SkillId = releaseId, Cells = cells, Kind = "Attack", Release = true, TargetId = relUnit.Id })
					pushLog(state, string.format("%s — 충전 완료! 이번 턴 [%s]가 터진다(아직 끊을 수 있다)", unit.Name, (BattleSkills.ById(releaseId) :: any).Name))
					usedNow[releaseId] = true
					continue
				end
			end
			if boss.Phase == 1 then
				id = if k == 1 then phaseOneSkill(state, key) else nil
				if id and not bossCanUse(state, id) then
					id = nil
				end
			else
				id = pickBossSkill(state, key, rng, usedNow)
			end
			if not id then
				break
			end
			usedNow[id] = true
			useSkill(unit, id)
		end
	end
	boss.Combo, boss.ComboNotes = nextCombo, nextNotes
end

-- 턴 끝: 검은 칸 시간이 흐르고, 이번 턴 예고된 칸(검수 준비중)이 검은 칸(검수됨!)이 된다. 칸은 끄지 않는다(설 수 있다)
local function bossEndTurn(state: State)
	local boss = state.Boss
	if not boss then
		return
	end
	for key, d in boss.Deleted do
		d.Turns -= 1
		if d.Turns <= 0 then
			boss.Deleted[key] = nil
		end
	end
	if boss.DeletePlan then
		for _, c in boss.DeletePlan.Cells do
			local key = BattleGrid.CellKey("Ally", c[1], c[2])
			boss.Deleted[key] = { X = c[1], Y = c[2], Turns = if boss.Variant == "LongBlack" or boss.LastStand == "Purge" then 2 else BOSS_DELETE_TURNS }
			boss.Mods[key] = nil
		end
		pushLog(state, string.format("검수됨! — %s 무늬만 남았다", boss.PresetName or "?"))
		boss.DeletePlan = nil
	end
	for _, id in boss.Parts do
		local unit = state.Units[id]
		if unit then
			unit.Plan = nil
			unit.Plans = nil
		end
	end
	-- 보스 쪽 시간: 버프·재사용·부위 멈춤·회복 불가가 한 턴 흐르고, 터진 충전은 끝, 스테미나 회복
	for i = #boss.Buffs, 1, -1 do
		local b = boss.Buffs[i]
		b.Turns -= 1
		if b.Turns <= 0 then
			table.remove(boss.Buffs, i)
		end
	end
	for id, left in boss.Cooldowns do
		boss.Cooldowns[id] = math.max(0, left - 1)
	end
	for key, left in boss.PartStun do
		boss.PartStun[key] = math.max(0, left - 1)
	end
	boss.NoHeal = math.max(0, boss.NoHeal - 1)
	if boss.Charge and boss.Charge.Stage == "Release" then
		boss.Charge = nil
	end
	boss.Overheat = 0
	boss.Stamina = math.min(boss.MaxStamina, math.max(0, boss.Stamina) + BOSS_STAMINA_REGEN + bossBuffTotal(boss, "Regen"))
end

--[[
	적이 이번 턴에 쓰는 스킬. 보스 부위는 예고(Plan)의 스킬, 보통 적은 고른 번호.
	판정(위협·회피)·서버 대기열이 모두 이것을 본다.
]]
-- 보스 부위의 index 번째 계획(없으면 첫 계획)
local function planAt(enemy: Unit, index: number?): any
	return (enemy.Plans and enemy.Plans[index or 1]) or enemy.Plan
end
GridBattle.PlanAt = planAt

function GridBattle.EnemySkill(enemy: Unit, index: number?): BattleSkills.Skill
	local plan = planAt(enemy, index)
	if plan then
		local skill = BattleSkills.ById(plan.SkillId)
		if skill then
			return skill
		end
	end
	return BattleSkills.OfEnemy(enemy.DefId, enemy.SkillIndex)
end

--[[
	층 하나에 대한 전투를 만든다.

	적은 편성(encounter)에서 가져오고, 체력·공격력에 편성 배율을 곱한다.
	배치는 사양의 6×3 격자다. 적이 여럿이면 라인을 갈라 세워, 라인 회피가 실제로
	의미를 갖게 한다(같은 라인에 몰아 두면 한 번에 쓸린다).
]]
export type PartyMember = {
	ClassId: string,
	X: number,
	Y: number,
	Cards: { CardEffects.Owned }?,
	Name: string?,
	Health: number?,
	-- 전투를 시작하는 체력(탑은 다친 채로 다음 방에 간다). 없으면 Health 가득
	StartHealth: number?,
	Power: number?,
	Stats: { [string]: number }?,
	Faith: number?,
	Stamina: number?,
}

--[[
	파티 전투(2026-11-08): 아군 유닛 여럿으로 전투를 세운다. members[1] 은 Id "player", 그 뒤는 "ally2", "ally3" …
	opts.SkipValidate: 구성 검사를 건너뛴다(솔로 New 가 쓴다). 실패하면 error.
]]
function GridBattle.NewParty(floor: number, members: { PartyMember }, encounter: Encounter?, opts: { SkipValidate: boolean?, Qte: boolean?, Draw: boolean? }?): State
	if not (opts and opts.SkipValidate) then
		local ok, reason = PartyDefinitions.Validate(members, true)
		if not ok then
			error("[GridBattle.NewParty] " .. tostring(reason), 2)
		end
	end
	assert(#members >= 1, "파티에 유닛이 없습니다")
	local first = members[1]
	-- 편성을 안 주면 슬라임 둘(시험·디버그). 탑은 늘 TowerRun.Encounter 가 고른 편성을 준다
	local grid = BattleGrid.New()
	local enemyIds = if encounter and #encounter.Enemies > 0 then encounter.Enemies else { "Slime", "Slime" }
	local healthScale = if encounter and encounter.HealthScale then encounter.HealthScale else 1
	local powerScale = if encounter and encounter.PowerScale then encounter.PowerScale else 1

	local state: State = {
		Floor = floor,
		Grid = grid,
		Units = {},
		AllyId = ALLY_ID,
		PrimaryId = ALLY_ID,
		Party = #members > 1,
		NoQte = not (opts and opts.Qte),
		Draw = opts ~= nil and opts.Draw == true,
		Hand = {},
		Actions = {},
		Undo = {},
		Stances = {},
		HandTurn = 0,
		CardEvent = { Serial = 0, Kind = "" },
		CardSeq = 0,
		Round = { Phase = "Prepare", Order = {}, Next = 1 },
		BindDepth = 0,
		AllyClassId = first.ClassId or "Berserker",
		Turn = 1,
		Outcome = "Ongoing",
		LastSkillId = "",
		Planned = {},
		Cards = first.Cards or {},
		Acted = false,
		Log = {},
		Events = {},
		EventSeq = 0,
		Runtime = nil,
		Moved = false,
		Attacked = false,
		StanceToggledTurn = 0,
		AllyStats = first.Stats or {},
		RandomState = (floor * 7919 + 1) % 2147483648,
		Zones = {},
	}

	for index, member in members do
		local id = if index == 1 then ALLY_ID else "ally" .. index
		local stamina = member.Stamina or 60
		local unit: Unit = {
			Id = id,
			Name = member.Name or member.ClassId,
			Side = "Ally",
			Health = math.clamp(member.StartHealth or math.huge, 1, member.Health or 60),
			MaxHealth = member.Health or 60,
			Power = member.Power or 0,
			Groggy = GroggyGauge.New(),
			Taunt = 0,
			Status = BattleStatus.New(),
			Faith = member.Faith or 0,
			Stamina = stamina,
			MaxStamina = stamina,
			SkillIndex = 1,
			Alive = true,
			Cooldowns = {},
			ClassId = member.ClassId or "Berserker",
			Stats = if index == 1 then state.AllyStats else (member.Stats or {}),
			Homing = false,
			LastSkillId = "",
			Acted = false,
			Attacked = false,
			Moved = false,
			StanceToggledTurn = 0,
		}
		state.Units[id] = unit
		-- 패시브로 들고 시작하는 자원(음악가 박자표, 연금술사 약재·빈 병 등).
		BattleSkillEffects.ApplyStartingStacks(unit.Status, unit.ClassId :: string)
		local placed, reason = BattleGrid.Place(grid, id, "Ally", member.X, member.Y)
		if not placed then
			error("[GridBattle.NewParty] " .. tostring(reason), 2)
		end
	end

	-- 적마다 따로 정한 값(Healths·Powers)을 배율로 바꾼다
	local function scaled(values: { number }?, index: number, base: number, scale: number): number
		local own = values and values[index]
		return if own and own > 0 and base > 0 then scale * own / base else scale
	end

	-- 보스가 편성에 있으면 보스 하나만 세운다(적 진영을 통째로 차지한다)
	local bossDef: EnemyDefinitions.EnemyDefinition? = nil
	for index, enemyId in enemyIds do
		local enemy = EnemyDefinitions.Get(enemyId)
		if enemy.Parts and EnemyDefinitions.IsValid(enemyId) then
			bossDef = enemy
			healthScale = scaled(encounter and encounter.Healths, index, enemy.MaxHealth, healthScale)
			powerScale = scaled(encounter and encounter.Powers, index, enemy.Power, powerScale)
			break
		end
	end
	if bossDef then
		spawnBoss(state, bossDef, healthScale, powerScale)
		for _, part in if encounter and encounter.Shield then GridBattle.AliveEnemies(state) else {} do
			part.Status.Shield = math.floor(part.MaxHealth * (encounter :: any).Shield)
		end
	end
	-- 혼자 서는 보스(칼리스토)가 편성에 있으면 그것 하나만
	for _, enemyId in enemyIds do
		if EnemyDefinitions.IsValid(enemyId) and EnemyDefinitions.Get(enemyId).Solo then
			enemyIds = { enemyId }
			break
		end
	end

	for index, enemyId in (if bossDef then {} else enemyIds) do
		local enemy = EnemyDefinitions.Get(enemyId)
		local id = string.format("enemy%d", index)
		local ownHealth = scaled(encounter and encounter.Healths, index, enemy.MaxHealth, healthScale)
		local ownPower = scaled(encounter and encounter.Powers, index, enemy.Power, powerScale)
		local health = math.max(1, math.floor(enemy.MaxHealth * ownHealth + 1e-6))
		local callistoDef = enemy.Id == "Callisto" and enemy.Pages ~= nil
		if callistoDef then
			state.Callisto = {
				UnitId = id,
				Page = 1,
				Cycle = 1,
				Slot = 1,
				Field = 0,
				Opened = false,
				Cooldowns = {},
				PowerScale = ownPower * CALLISTO_DAMAGE_MULT,
				HealthScale = ownHealth,
				StarFrom = {},
				Dipper = false,
				Aliot = 0,
				AlcorCount = 0,
			}
		end
		-- 칼리스토는 공격력 0(스킬 피해 = 사양 숫자 × 배율 — callistoBase)
		local unit = newEnemyUnit(id, enemy, health, if callistoDef then 0 else math.max(1, math.floor(enemy.Power * ownPower + 1e-6)))
		state.Units[id] = unit
		local shield = (enemy.Traits and enemy.Traits.Shield or 0) + (encounter and encounter.Shield or 0)
		if shield > 0 then
			unit.Status.Shield = math.floor(health * shield) -- 두르고 나오는 껍질은 상한(SHIELD_CAP 50, 전투 중에 얻는 보호막)을 안 받는다
		end
		-- 라인을 돌려가며 세운다. 1번 적은 가운데, 그다음은 위/아래.
		-- (예전 식은 1번을 맨 위 줄에 세워 주석과 달랐다 — 적이 한 마리면 아군 줄과 어긋났다)
		local slot = (index - 1) % grid.Height
		local middle = math.ceil(grid.Height / 2)
		local lane = math.clamp(middle + (if slot % 2 == 1 then -1 else 1) * math.ceil(slot / 2), 1, grid.Height)
		local column = math.floor((index - 1) / grid.Height) + 1
		-- 편성이 칸을 정해 줬으면 그 칸(비어 있을 때만). 아니면 위의 기본 배치
		local wanted = encounter and encounter.Cells and encounter.Cells[index]
		local placed = false
		if enemy.Block then
			placed = wanted ~= nil and placeBlockAt(state, unit, enemy.Block[1], enemy.Block[2], math.floor(wanted[1]), math.floor(wanted[2]))
			-- 여러 칸 몹(왕 슬라임 2×2): 앞에서부터 들어가는 자리
			for x = 1, grid.Width do
				for y = 1, grid.Height do
					placed = placed or placeBlockAt(state, unit, enemy.Block[1], enemy.Block[2], x, y)
				end
			end
		else
			placed = wanted ~= nil and BattleGrid.Place(grid, id, "Enemy", math.floor(wanted[1]), math.floor(wanted[2]))
		end
		if not placed then
			placed = BattleGrid.Place(grid, id, "Enemy", math.min(column, grid.Width), lane)
		end
		-- 편성 칸과 기본 칸이 겹쳤으면 앞에서부터 빈 칸
		local x = 1
		while not placed and x <= grid.Width do
			for y = 1, grid.Height do
				placed = BattleGrid.Place(grid, id, "Enemy", x, y)
				if placed then
					break
				end
			end
			x += 1
		end
	end

	state.Affinity = encounter and encounter.Affinity
	state.FoeAnger = encounter and encounter.Anger
	if bossDef then
		pushLog(state, string.format("%s — 보스 %s", encounter and encounter.Name or "시험 전투", bossDef.Name))
	else
		pushLog(state, string.format("%s — 적 %d", encounter and encounter.Name or "시험 전투", #enemyIds))
	end

	--[[
		카드의 `전투 시작 시` 효과. 적을 세운 **뒤에** 쏜다 — 도발처럼 적이 있어야
		뜻이 있는 것이 있고, 로그도 층 안내 다음에 오는 편이 읽기 좋다.

		이어서 1턴 몫의 `매 턴` 효과도 한 번 쏜다. 이게 없으면 조건부 보정값
		("체력 30% 아래면 피해 +12%")이 1턴에는 통째로 빠진 채 시작한다.
	]]
	local env = makeEnv(state)
	for index, member in members do
		local unit = state.Units[if index == 1 then ALLY_ID else "ally" .. index]
		unit.Runtime = CardEffects.NewRuntime(state, member.Cards, env, unit.ClassId)
	end
	state.Runtime = state.Units[ALLY_ID].Runtime
	local started = 0
	for _, unit in allyUnits(state) do
		started += withUnit(state, unit.Id, function(): number
			local watch = watchBegin(state)
			local n = fire(state, "BattleStart") + fire(state, "TurnStart", state.Turn)
			watchEnd(state, watch)
			return n
		end) :: number
	end
	if started > 0 then
		pushLog(state, string.format("능력 카드 %d개 발동", started))
	end
	return state
end

-- 솔로 전투(유닛 하나짜리 파티). 예전과 똑같이 돈다
function GridBattle.New(
	floor: number,
	allyName: string,
	allyHealth: number,
	allyPower: number,
	allyClassId: string?,
	allyFaith: number?,
	allyStamina: number?,
	allyCards: { CardEffects.Owned }?,
	encounter: Encounter?,
	allyStats: { [string]: number }?
): State
	return GridBattle.NewParty(floor, {
		{
			ClassId = allyClassId or "Berserker",
			X = 1,
			Y = 2,
			Cards = allyCards,
			Name = allyName,
			Health = allyHealth,
			Power = allyPower,
			Stats = allyStats,
			Faith = allyFaith,
			Stamina = allyStamina,
		},
	}, encounter, { SkipValidate = true, Qte = true })
end

--=== 조회 ===--

function GridBattle.Unit(state: State, id: string): Unit?
	return state.Units[id]
end

function GridBattle.Ally(state: State): Unit
	return state.Units[state.AllyId]
end

function GridBattle.AliveEnemies(state: State): { Unit }
	local alive: { Unit } = {}
	for _, unit in state.Units do
		if unit.Side == "Enemy" and unit.Alive and not unit.Twin then
			table.insert(alive, unit)
		end
	end
	-- 순서를 고정한다. 해시 순회는 실행마다 달라서 재현이 깨진다.
	table.sort(alive, function(a, b)
		return a.Id < b.Id
	end)
	return alive
end

function GridBattle.CellOf(state: State, id: string): BattleGrid.Cell?
	return BattleGrid.CellOf(state.Grid, id)
end

--[[
	지금 아군이 쓸 수 있는 스킬 목록. **번호의 유일한 기준이다.**

	  1~3  직업 스킬
	  4    강화·연계 (조건이 찼을 때만. 요청: 3번 오른쪽에 따로 생긴다)
	  그 뒤 가드 · 명상 (모든 직업 공용)

	서버와 클라이언트가 같은 함수를 보므로 번호가 어긋나지 않는다. 강화가 열리고
	닫힐 때 가드·명상의 번호가 밀리는데, 그 때문에 `ResolveSkill`은 번호보다
	**Id를 먼저** 믿는다.
]]
function GridBattle.SkillList(state: State): { BattleSkills.Skill }
	local list: { BattleSkills.Skill } = {}
	local status = GridBattle.Ally(state).Status
	for _, skill in BattleSkills.ForClass(state.AllyClassId) do
		-- 같은 자리에서 바뀌는 스킬(청의 검사 [집중력])
		local swapId = BattleSkillEffects.SwapFor(state.AllyClassId, status, skill.Id)
		table.insert(list, swapId and BattleSkills.ById(swapId) or skill)
	end

	local upgradeId = BattleSkillEffects.UpgradeFor(state.AllyClassId, status, function(key, base)
		return query(state, key, base)
	end)
	-- 퍼펫티어: [마리오네트] 3(필수면 2) 인 대상이 있으면 모조가 4번에 열린다
	if upgradeId == nil and state.AllyClassId == "Puppeteer" and #GridBattle.MimicSources(state, GridBattle.Ally(state)) > 0 then
		upgradeId = "Mimic"
	end
	if upgradeId then
		local upgrade = BattleSkills.ById(upgradeId)
		if upgrade then
			table.insert(list, upgrade)
		end
	end

	for _, skill in BattleSkills.Common() do
		table.insert(list, skill)
	end
	-- [퍼펫티어]를 가진 동안 호흡 옆에 풀기
	if state.AllyClassId == "Puppeteer" and status.Stacks[ClassResources.PUPPETEER] ~= nil and status.Stacks[ClassResources.PUPPETEER] > 0 then
		local unbind = BattleSkills.ById("Unbind")
		if unbind then
			table.insert(list, unbind)
		end
	end
	return list
end

--=== 도발 ===--

--[[
	[도발] 상한. 이 값에서 다른 아군에게 갈 공격을 100% 가로챈다.

	카드가 한 번에 1~5씩 주므로 20이면 서너 턴 쌓아야 최대가 된다.
]]
GridBattle.TAUNT_MAX = 20

-- 턴이 끝날 때 빠지는 양.
GridBattle.TAUNT_DECAY = 2

--[[
	도발을 쌓는다. 카드·스킬이 부르는 유일한 진입점이다.

	여기서 상한을 강제하므로, 부르는 쪽이 상한을 몰라도 규격("스택은 반드시 상한이
	있을 것")이 깨지지 않는다.
]]
function GridBattle.AddTaunt(state: State, id: string, amount: number): number
	local unit = state.Units[id]
	if not unit or not unit.Alive then
		return 0
	end
	unit.Taunt = math.clamp(unit.Taunt + math.floor(amount), 0, GridBattle.TAUNT_MAX)
	return unit.Taunt
end

-- 이 유닛이 남의 공격을 가로챌 확률. 0~1.
function GridBattle.TauntChance(state: State, id: string): number
	local unit = state.Units[id]
	if not unit or not unit.Alive then
		return 0
	end
	return math.clamp(unit.Taunt / GridBattle.TAUNT_MAX, 0, 1)
end

--[[
	공격이 실제로 누구에게 갈지 정한다.

	원래 대상이 아닌 아군 중 [도발]이 가장 높은 쪽이 확률로 가로챈다. **라인은 보지
	않는다** — 도발은 대상만 바꾸는 효과다.

	탑은 솔로라 지금은 아군이 하나뿐이고, 그때는 원래 대상을 그대로 돌려준다.
	파티가 붙으면 이 함수 하나만 거치면 도발이 그대로 동작한다.
]]
function GridBattle.RedirectTarget(state: State, intendedId: string, rng: () -> number): string
	local intended = state.Units[intendedId]
	if not intended or intended.Side ~= "Ally" then
		return intendedId
	end

	local best: Unit? = nil
	local targetable = targetableAllies(state)
	for _, unit in state.Units do
		if
			unit.Side == "Ally"
			and unit.Alive
			and unit.Id ~= intendedId
			and unit.Taunt > 0
			and (not unit.Untargetable or table.find(targetable, unit))
		then
			-- 동점이면 Id 순으로 고른다. 해시 순회는 실행마다 달라서 재현이 깨진다.
			if not best or unit.Taunt > best.Taunt or (unit.Taunt == best.Taunt and unit.Id < best.Id) then
				best = unit
			end
		end
	end

	if not best then
		return intendedId
	end
	if rng() < GridBattle.TauntChance(state, best.Id) then
		pushLog(state, string.format("%s 도발 — 공격을 대신 받는다", best.Name))
		return best.Id
	end
	return intendedId
end

--=== 태세 (결투사) ===--

--[[
	결투사의 태세 전환. 턴마다 한 번, **행동을 쓰지 않는다**(설계 문서: "필요하면 공격 태세로, 버텨야 하면
	방어 태세로 바꿔 가며 싸운다" — 전환 자체는 자원을 쓰지 않는다).
	철벽(공격 태세 없음)·광검(방어 태세 없음)·양날(매 턴 강제 전환)이면 손으로 못 바꾼다(`StanceLocked` 질의).
]]
function GridBattle.ToggleStance(state: State): (boolean, string?)
	if state.Outcome ~= "Ongoing" or state.AllyClassId ~= "Duelist" then
		return false, "태세가 없는 직업입니다."
	end
	if query(state, "StanceLocked", 0) >= 1 then
		return false, "필수 카드가 태세를 정해 두었습니다."
	end
	if state.StanceToggledTurn == state.Turn then
		return false, "이번 턴에는 이미 태세를 바꿨습니다."
	end
	local ally = GridBattle.Ally(state)
	local watch = watchBegin(state)
	local attack = BattleStatus.Stack(ally.Status, ClassResources.STANCE_ATTACK) <= 0
	BattleSkillEffects.SetStance(ally.Status, attack)
	state.StanceToggledTurn = state.Turn
	pushLog(state, if attack then "공격 태세로 바꿨다" else "방어 태세로 바꿨다")
	watchEnd(state, watch)
	return true, nil
end

--=== 이동 ===--

--[[
	아군을 자기 진영 안에서 옮긴다(사양: "매 턴마다 해당 격자 내에서 움직이며").
	진영을 넘어가는 이동은 BattleGrid.Move가 막는다.
]]
-- 지금 조작 중인 유닛이 못 움직이는 까닭(없으면 nil)
local function moveBlocked(state: State): string?
	local ally = GridBattle.Ally(state)
	if GroggyGauge.IsStunned(ally.Groggy) then
		return "그로기 상태에서는 움직일 수 없습니다."
	end
	if state.Boss and (state.Boss.Locked or 0) > 0 then
		return "검수 준비중 칸에서 턴을 마쳐 이번 턴은 움직일 수 없습니다."
	end
	-- 카드 전투의 [묶임]은 막지 않고 발걸음이 두 배로 든다(StepReach)
	if not state.Draw and BattleStatus.Stack(ally.Status, ClassResources.BIND) > 0 then
		return "[묶임] — 이번 턴은 움직일 수 없습니다."
	end
	if ally.Marionette and ally.Marionette.Owner ~= ally.Id then
		return "[실에 묶임] — 마리오네트는 풀릴 때까지 움직일 수 없습니다."
	end
	return nil
end

-- 옮긴 뒤 처리(이동 기록 · 카드 Move 훅 · 칼리스토 별자리 칸)
local function afterMove(state: State, fromX: number, fromY: number, x: number, y: number)
	state.Moved = true
	local watch = watchBegin(state)
	fire(state, "Move", { FromX = fromX, FromY = fromY, ToX = x, ToY = y })
	if state.Callisto then
		GridBattle.CallistoStar(state)
	end
	watchEnd(state, watch)
end

-- [진흙]: 이번 턴을 시작한 칸에서 상하좌우 한 칸까지만 옮길 수 있다(여러 번 끌어도 시작 칸 기준)
local function mudStep(unit: Unit, x: number, y: number): string?
	local from = unit.MudFrom
	if from and BattleStatus.Total(unit.Status, "Mud") > 0 and math.abs(from.X - x) + math.abs(from.Y - y) > 1 then
		return "[진흙] — 한 턴에 상하좌우 한 칸까지만 옮길 수 있습니다."
	end
	return nil
end

function GridBattle.MoveAlly(state: State, x: number, y: number): (boolean, string?)
	if state.Outcome ~= "Ongoing" then
		return false, "전투가 끝났습니다."
	end
	local blocked = moveBlocked(state) or mudStep(GridBattle.Ally(state), x, y)
	if blocked then
		return false, blocked
	end
	local from = BattleGrid.CellOf(state.Grid, state.AllyId)
	local ok, reason = BattleGrid.Move(state.Grid, state.AllyId, x, y)
	if ok and from and (from.X ~= x or from.Y ~= y) then
		afterMove(state, from.X, from.Y, x, y)
	end
	return ok, reason
end

--=== 보스: 칼리스토 — 페이즈 넘김(damageUnit 이 부른다. 나머지 규칙은 "적 턴" 앞의 칼리스토 절) ===--

-- 3페이즈 [시험 종료]: 체력이 이 비율 이하면 전투가 끝난다(쓰러진다)
local CALLISTO_END_RATIO = 0.01

local function callistoOf(state: State, unit: Unit): CallistoState?
	local c = state.Callisto
	if c and c.UnitId == unit.Id then
		return c
	end
	return nil
end

--[[
	1페이즈 체력이 다하면 쓰러지지 않고 다음 페이즈로 넘어간다(damageUnit 이 체력 1에서 붙든다).
	2페이즈는 사양이 아직 없어 건너뛴다 — EnemyDefinitions.Callisto.Pages 에 [2] 가 생기면 그대로 들른다.
	이번 턴에 남은 예고는 그대로 둔다(대기열이 계획 번호로 집는다 — 지우면 슬라임 스킬로 접힌다).
]]
-- 알코르 쌍둥이(아군 진형) 지우기 — 적 쪽 알코르가 쓰러지거나 페이즈가 넘어갈 때
local function removeAlcorTwin(state: State)
	local c = state.Callisto
	local twin = c and c.AlcorTwinId and state.Units[c.AlcorTwinId]
	if twin and twin.Alive then
		twin.Alive, twin.Health = false, 0
		BattleGrid.Remove(state.Grid, twin.Id)
	end
	if c then
		c.AlcorTwinId = nil
	end
end

local function callistoNextPage(state: State, unit: Unit, c: CallistoState)
	local pages = EnemyDefinitions.Get("Callisto").Pages or {}
	local nextPage = c.Page + 1
	while not pages[nextPage] and nextPage < 3 do
		nextPage += 1
	end
	local page = pages[nextPage]
	if not page then
		return
	end
	-- 2페이즈 것 정리(알코르는 조용히 사라진다 — 처치 카드 훅 없이)
	local alcor = c.AlcorId and state.Units[c.AlcorId]
	if alcor and alcor.Alive then
		alcor.Alive, alcor.Health = false, 0
		BattleGrid.Remove(state.Grid, alcor.Id)
	end
	removeAlcorTwin(state)
	c.AlcorId, c.StarFrom, c.Dipper, c.Aliot, c.Swing, c.DipperBonus = nil, {}, false, 0, nil, nil
	BattleStatus.SpendAll(unit.Status, ClassResources.SEVEN)
	BattleStatus.SpendAll(unit.Status, ClassResources.BLINK)
	c.Page = nextPage
	-- 2026-11-08 사용자: 2페이즈부터 [융해] 말고 모든 지속 피해 면역 — 걸린 것은 지우고 새로 걸리지도 않는다
	unit.Status.DotImmune = true
	unit.Status.Bleed, unit.Status.Poison, unit.Status.Burn, unit.Status.Oil = 0, 0, 0, 0
	BattleStatus.SpendAll(unit.Status, ClassResources.TETANUS)
	pushLog(state, string.format("%s — 지속 피해 면역([융해] 제외)", unit.Name))
	c.Cycle, c.Slot, c.Opened, c.Cooldowns = 1, 1, false, {}
	c.PageTurns, c.UltUsed, c.UltNext, c.Basics, c.Mix = 0, false, nil, 0, 0
	local health = math.max(1, math.floor(page.Health * c.HealthScale))
	unit.MaxHealth, unit.Health = health, health
	-- 1페이즈 것 정리: 작은 곰 자리 · 아군 고찰(심베라즈마가 3페이즈엔 없다)
	BattleStatus.SpendAll(unit.Status, ClassResources.URSA_MINOR)
	for _, ally in allyUnits(state, true) do
		BattleStatus.SpendAll(ally.Status, ClassResources.GOCHAL)
		BattleStatus.RemoveBySource(ally.Status, "고찰")
		BattleStatus.SpendAll(ally.Status, ClassResources.MIZAR)
	end
	pushLog(state, string.format("%s — %d페이즈 %s (체력 %d)", unit.Name, nextPage, page.Name, health))
	pushEvent(state, { Kind = "Page", Actor = unit.Id, Page = nextPage, Name = page.Name })
end

--=== 대미지 ===--

--[[
	피해를 넣는다. 순서가 중요하다.

	  1. 받는 피해 보정 (+기름이면 화염 피해 50% 증가)
	  2. 보호막 흡수 — `상태이상.md`: "(보호막 수치)만큼 추가 HP를 얻는다"
	  3. 남은 만큼 체력 차감

	canKill이 false면 체력 1에서 멈춘다. `상태이상.md`가 출혈·독·화상에 대해
	"이 효과로 사망할 수 없다"고 못박았고, 연금술사 자해도 같은 규칙을 쓴다.
]]
--[[
	적이 쓰러졌을 때 카드의 `적을 처치하면` 효과를 받는 쪽(디버그 처치·체력 0 도 같은 규칙).
	조작 중인 유닛이 있으면 그 유닛. 솔로(아군 1)는 그 하나. 파티에서 조작 중 유닛이 없으면(턴 끝·반사·디버그 …)
	그 적에게 지속 피해를 마지막으로 건 유닛(DotOwner)에게만, 모르면 아무에게도 주지 않는다.
]]
--=== 판 위 장판 · 소환 · 끌어오기·밀기 (2026-11-29 사양 4-7) ===--

local function inZone(zone: Zone, cell: BattleGrid.Cell?): boolean
	return cell ~= nil
		and cell.Side == zone.Side
		and cell.X >= zone.X
		and cell.X < zone.X + zone.W
		and cell.Y >= zone.Y
		and cell.Y < zone.Y + zone.H
end

-- 유닛이 선 칸을 덮은 장판들의 보정 합. field = "Dealt"(가하는) | "Taken"(받는). attr = 이번 타격의 속성(없으면 속성 한정 장판은 안 센다)
local function zoneSum(state: State, unitId: string, field: string, attr: string?): number
	local cell = BattleGrid.CellOf(state.Grid, unitId)
	local sum = 0
	for _, zone in state.Zones do
		local value = (zone :: any)[field]
		if value and (zone.Attr == nil or zone.Attr == attr) and inZone(zone, cell) then
			sum += value
		end
	end
	return sum
end

--[[
	스킬 한 번의 속성(사양 4-1). 스킬 표의 `Attr`, 연금술사 던지기만 던질 병 따라(없으면 물리).
	지속 피해는 꼬리표가 없으므로(nil) 이 함수를 거치지 않는다.
]]
local function attrOf(skill: BattleSkills.Skill, caster: Unit?): string
	if skill.Id == "Throw" and caster then
		return BattleSkillEffects.ThrowAttr(caster.Status)
	end
	return BattleSkills.AttrOf(skill)
end

--[[
	속성 연계 표식(BattleStatus.MARKS — 꽃가루). 걸면 훅 `MarkApplied`{Target, Mark, Refreshed, Main}, 소모되면 아군 전체에 `MarkConsumed`{Target, Mark, Attr, Source}.
	지속은 카드 질의 `<표식 Id>Turns`(수국)가 고친다. 소모는 consumeMarks 가 스킬 하나에 한 번(지속 피해는 스킬이 아니라 안 부른다).
]]
local function applyMark(state: State, unit: Unit, id: string): boolean
	local mark = BattleStatus.MARKS[id]
	local turns = math.floor(query(state, id .. "Turns", mark.Turns))
	local had = BattleStatus.ApplyMark(unit.Status, id, turns)
	local caster = state.Units[state.AllyId]
	fire(state, "MarkApplied", { Target = unit, Mark = id, Refreshed = had, Main = if caster then caster.Main else nil })
	return had
end

local function consumeMarks(state: State, units: { Unit }, attr: string, caster: Unit)
	for _, unit in units do
		for id, mark in BattleStatus.MARKS do
			if mark.ConsumeOn == attr and BattleStatus.HasMark(unit.Status, id) then
				BattleStatus.ClearMark(unit.Status, id)
				local burn = mark.OnConsume and mark.OnConsume.Burn
				if burn then
					BattleStatus.AddBurn(unit.Status, burn)
				end
				pushLog(state, string.format("%s — %s 소모%s", unit.Name, mark.Source, if burn then string.format(" · 화상 %d", burn) else ""))
				fireAll(state, "MarkConsumed", { Target = unit, Mark = id, Attr = attr, Source = caster })
			end
		end
	end
end

-- 전투가 끝나면 장판·소환 유닛이 사라진다. (상태이상·자원은 유닛과 함께 전투 상태에만 있어 다음 전투로 넘어가지 않는다)
local function finishBattle(state: State)
	state.Zones = {}
	for _, unit in summonUnits(state) do
		unit.Alive = false
		BattleGrid.Remove(state.Grid, unit.Id)
	end
end

local function creditKill(state: State, unit: Unit)
	fireAll(state, "AllyKill", { Target = unit }) -- 누가 잡았든 파티 모두(별들의 등대)
	if state.BindDepth > 0 then
		fire(state, "Kill", { Target = unit })
	elseif #allyUnits(state) <= 1 then
		fireAll(state, "Kill", { Target = unit })
	else
		local owner = state.Units[unit.DotOwner or ""]
		if owner and owner.Alive then
			withUnit(state, owner.Id, function()
				fire(state, "Kill", { Target = unit })
			end)
		end
	end
end

local function traitsOf(unit: Unit): any
	return unit.DefId and EnemyDefinitions.Get(unit.DefId).Traits
end

-- 나뉜 적 하나의 체력(쓰러진 적의 최대 체력 비율)
local SPLIT_HEALTH = 0.23
-- 쓰러진 적이 둘로 나뉜다(왕 슬라임). 쓰러진 칸부터 가까운 빈 칸에 선다. 새 적은 다음 예고부터 움직인다
local function splitEnemy(state: State, unit: Unit, at: { X: number, Y: number }?)
	local traits = traitsOf(unit)
	if not traits or not traits.Split or not at then
		return
	end
	local from, small = EnemyDefinitions.Get(unit.DefId :: string), EnemyDefinitions.Get(traits.Split)
	local cells = {}
	for x = 1, state.Grid.Width do
		for y = 1, state.Grid.Height do
			table.insert(cells, { X = x, Y = y, D = math.abs(x - at.X) + math.abs(y - at.Y) })
		end
	end
	table.sort(cells, function(a, b)
		if a.D ~= b.D then
			return a.D < b.D
		end
		return a.X * 10 + a.Y < b.X * 10 + b.Y
	end)
	-- 여러 칸 왕은 있던 칸 안에서 갈라진다
	if unit.Block and not unit.Part then
		cells = {}
		for _, c in unit.Block do
			table.insert(cells, { X = c[1], Y = c[2], D = 0 })
		end
	end
	for index = 1, 2 do
		local id = unit.Id .. (if index == 1 then "a" else "b")
		local health = math.max(1, math.floor(unit.MaxHealth * SPLIT_HEALTH))
		for _, cell in cells do
			if BattleGrid.Place(state.Grid, id, "Enemy", cell.X, cell.Y) then
				state.Units[id] = newEnemyUnit(id, small, health, math.max(1, math.floor(unit.Power * small.Power / from.Power)))
				break
			end
		end
	end
	pushLog(state, string.format("%s — %s 둘로 나뉨", unit.Name, small.Name))
end

-- 조건에 맞는 뼈를 치우고 그 수를 돌려준다. note = 기록에 남길 글(%d = 수)
local function takeBones(state: State, match: (any) -> boolean, note: string?): number
	local kept, taken = {}, 0
	for _, bone in state.Bones or {} do
		if match(bone) then
			taken += 1
		else
			table.insert(kept, bone)
		end
	end
	if taken > 0 then
		state.Bones = kept
		if note then
			pushLog(state, string.format(note, taken))
		end
	end
	return taken
end

-- 뼈 count 개를 하나씩 무작위 진영의 빈칸에 놓는다(그 진영에 빈칸이 없으면 반대쪽)
local function spawnBones(state: State, count: number)
	local grid = state.Grid
	local bones = state.Bones or {}
	state.Bones = bones
	local made = 0
	for _ = 1, count do
		local first: BattleGrid.Side = if nextRandom(state) < 0.5 then "Ally" else "Enemy"
		for _, side in { first, BattleGrid.Opposing(first) } do
			local empty = {}
			for x = 1, grid.Width do
				for y = 1, grid.Height do
					local used = BattleGrid.Occupant(grid, side, x, y) ~= nil or not BattleGrid.IsEnabled(grid, side, x, y)
					for _, bone in bones do
						used = used or (bone.Side == side and bone.X == x and bone.Y == y)
					end
					if not used then
						table.insert(empty, { Side = side, X = x, Y = y })
					end
				end
			end
			if #empty > 0 then
				table.insert(bones, empty[math.floor(nextRandom(state) * #empty) + 1])
				made += 1
				break
			end
		end
	end
	pushLog(state, string.format("묻힌 뼈 — 뼈 %d개가 솟음", made))
end

-- 쓰러진 잠식 슬라임의 찌꺼기가 살아 있는 다른 적 하나(체력 비율이 가장 높은 적, 같으면 앞 칸)에게 옮겨붙는다
local function residueEnemy(state: State, unit: Unit)
	local traits = traitsOf(unit)
	if not traits or not traits.Residue then
		return
	end
	local best: Unit?, bestRatio, bestX, bestY = nil, -1, 0, 0
	for _, foe in GridBattle.AliveEnemies(state) do
		local cell = BattleGrid.CellOf(state.Grid, foe.Id)
		local ratio = foe.Health / math.max(foe.MaxHealth, 1)
		local x, y = if cell then cell.X else 99, if cell then cell.Y else 99
		if ratio > bestRatio + 1e-9 or (math.abs(ratio - bestRatio) <= 1e-9 and (x < bestX or (x == bestX and y < bestY))) then
			best, bestRatio, bestX, bestY = foe, ratio, x, y
		end
	end
	if best then
		BattleStatus.AddModifier(best.Status, "DamageDealt", traits.Residue, -1, "찌꺼기")
		pushLog(state, string.format("%s — 찌꺼기가 %s에게 옮겨붙음 ([가하는 피해량] +%d%%)", unit.Name, best.Name, math.floor(traits.Residue * 100 + 0.5)))
	end
end

--[[
	프레쉬룸 → 올드룸(몹_사양.md 2-1절). 자리·체력 비율·걸린 상태이상은 그대로, 체력·공격력은 층 배율을 먹여 새로 정한다.
	유닛 Id 는 그대로 DefId·이름만 바뀐다 — 클라이언트는 DefId 가 바뀐 것을 보고 몸을 새로 세운다. 사건 Grow(Actor = 유닛 Id)를 남긴다.
]]
local function growEnemy(state: State, unit: Unit)
	local grow = unit.Grow :: { Into: string, Left: number }
	local from, into = EnemyDefinitions.Get(unit.DefId :: string), EnemyDefinitions.Get(grow.Into)
	local ratio = unit.Health / math.max(unit.MaxHealth, 1)
	local healthScale = unit.MaxHealth / from.MaxHealth
	local powerScale = unit.Power / from.Power
	unit.MaxHealth = math.max(1, math.floor(into.MaxHealth * healthScale))
	unit.Health = math.max(1, math.floor(unit.MaxHealth * ratio + 0.5))
	unit.Power = math.max(1, math.floor(into.Power * powerScale))
	unit.DefId, unit.Name = into.Id, into.Name
	unit.Grow, unit.SkillIndex, unit.Cooldowns, unit.Evade = nil, 1, {}, nil
	pushLog(state, string.format("%s — %s 로 자람", from.Name, into.Name))
	pushEvent(state, { Kind = "Grow", Actor = unit.Id, From = from.Id, To = into.Id })
end

-- 이번 타격에 얹는 것(퀘이사): [끌림]이 [중력] 든 공격자에게 맞을 때 받는 피해량 + · [방어관통]. ResolveSkill 이 타격마다 켜고 끈다
local function setHitMods(state: State, takenBonus: number, pierce: number)
	local loose: any = state
	loose.TakenBonus, loose.Pierce = takenBonus, pierce
end

local function damageUnit(
	state: State,
	unit: Unit,
	amount: number,
	element: BattleStatus.Element?,
	canKill: boolean?,
	ignore: number?,
	-- 이 타격의 속성(사양 4-1). 있으면 그 속성의 [받는 피해량] 보정·장판이 받는 피해량 칸에 든다. 지속 피해는 nil
	attr: string?
): number
	local kind: BattleStatus.Element = element or "Physical"
	-- 아군 진형의 알코르 쌍둥이는 맞지 않는다(적 쪽 알코르와 함께 사라질 뿐)
	if unit.Twin then
		return 0
	end
	local bossNow = if unit.Part then state.Boss else nil
	--[[
		받는 피해량(def, 2026-11-02 피해 공식): 맞는 쪽 보정을 **한 칸에 합산**한다 — [받는 피해량] 합 + 기름(화염 +50%) +
		보스 과부하(+BOSS_OVERHEAT_TAKEN−1) − 속성 저항. 속성 저항(2026-10-04 리워크)은 유닛 Resist[속성](디버그 화염 90%).
		ignore = 연금술사 맹독성 물질(그가 건 화상의 BurnIgnore)만큼 저항에서 뺀다 — 다른 직업 피해엔 없음.
		화염 피해는 한 번에 FIRE_DAMAGE_CAP 까지만.
	]]
	local overheat = if bossNow and bossNow.Overheat > 0 then BOSS_OVERHEAT_TAKEN - 1 else 0
	local zoneTaken = if kind == "True" then 0 else zoneSum(state, unit.Id, "Taken", attr)
	if kind ~= "True" and attr and unit.Side == "Enemy" and state.Affinity then
		zoneTaken += state.Affinity[attr] or 0
	end
	local loose: any = state
	local pierce: number = if kind == "True" then 0 else loose.Pierce or 0
	local def = BattleStatus.TakenRatio(unit.Status, kind, unit.Resist and unit.Resist[kind], ignore, overheat, attr) + zoneTaken
	if kind ~= "True" then
		def += loose.TakenBonus or 0
		-- [방어관통]: 맞는 쪽의 [받는 피해량] 감소를 그 비율만큼 무시한다
		def -= BattleStatus.TakenCut(unit.Status, attr) * pierce
	end
	local scaled = BattleStatus.Damage({ Skill = amount, Def = def })
	if kind == "Fire" then
		scaled = math.min(scaled, FIRE_DAMAGE_CAP)
	end
	-- [포자]: 한 대(스킬 타격)마다 쌓인 수 5당 +1. 배율을 다 곱한 뒤에 더하고, 다 피해서 0 이면 더하지 않는다
	if attr ~= nil and scaled > 0 then
		scaled += BattleStatus.SporeBonus(unit.Status)
	end
	-- 충전 끊기: 충전한 부위가 받은 피해를 쌓는다(코어가 잠겨 체력이 안 깎여도 센다)
	if bossNow and bossNow.Charge and not bossNow.Charge.Broken and bossNow.Charge.Part == unit.Part and scaled > 0 then
		bossNow.Charge.Dealt += scaled
		if bossNow.Charge.Dealt >= bossNow.Charge.Need then
			breakCharge(state)
		end
	end
	if (state.Debug and state.Debug.God and unit.Side == "Ally") or ((unit :: any).SafeUntil or 0) >= state.Turn then
		scaled = 0
	end
	if unit.Side == "Enemy" then
		scaled = math.floor(scaled) -- 체력처럼 보호막도 정수로 깎는다
	end
	-- [방어관통]: 보호막도 그 비율만큼 건너뛴다
	local bypass = scaled * pierce
	local absorbed, remaining = BattleStatus.Absorb(unit.Status, scaled - bypass)
	remaining += bypass
	if absorbed > 0 then
		pushLog(state, string.format("%s 보호막이 %d 막았다", unit.Name, math.floor(absorbed)))
	end

	local dealt = math.max(0, math.floor(remaining))
	local locked = coreLocked(state, unit)
	-- 칼리스토는 마지막 페이즈 전엔 쓰러지지 않고 다음 페이즈로
	local callisto = callistoOf(state, unit)
	local floorHealth = if canKill == false or locked or (callisto and callisto.Page < 3) then 1 else 0
	if locked and unit.Health - dealt < 1 then
		pushLog(state, "다른 부위가 남아 있어 디버그 코어는 부서지지 않는다")
	end
	unit.Health = math.max(floorHealth, unit.Health - dealt)
	if callisto and unit.Alive then
		if callisto.Page < 3 and unit.Health <= 1 then
			callistoNextPage(state, unit, callisto)
		elseif callisto.Page >= 3 and unit.Health <= unit.MaxHealth * CALLISTO_END_RATIO then
			unit.Health = 0
			pushLog(state, "시험 종료 — 칼리스토 체력 1% 이하")
		end
	end
	--[[
		아군이 쓰러지기 직전 — 카드(재기·불굴)가 막을 수 있다. Cancel 이면 Health 로 버틴다.
	]]
	-- 마리오네트는 체력이 다하면 죽는 대신 묶이기 전 체력으로 되돌아온다(퍼펫티어가 대가를 치른다)
	if unit.Marionette and unit.Health <= 0 and unit.Alive then
		marionetteDown(state, unit)
	end
	if unit.Side == "Ally" and not unit.Twin and unit.Health <= 0 and unit.Alive then
		local save = { Cancel = false, Health = 1 }
		withUnit(state, unit.Id, fire, state, "Lethal", save)
		-- 다른 아군의 카드가 대신 버티게 할 수 있다(에델바이스)
		if not save.Cancel then
			fireAll(state, "AllyLethal", save, unit)
		end
		if save.Cancel then
			unit.Health = math.clamp(math.floor(save.Health), 1, unit.MaxHealth)
		end
	end

	--[[
		카드의 `피해를 받으면` 효과. 격노처럼 맞을 때마다 자원을 버는 카드가 쓴다.
		실제로 체력이 깎였을 때만 — 보호막이 전부 막았으면 맞은 것이 아니다.
	]]
	if unit.Side == "Ally" and not unit.Twin and dealt == 0 and absorbed > 0 and unit.Alive then
		-- 보호막이 전부 막았다(봉오리의 누적 받은 피해는 보호막이 받은 몫도 센다)
		withUnit(state, unit.Id, fire, state, "Absorbed", { Amount = absorbed })
	end
	if unit.Side == "Ally" and not unit.Twin and dealt > 0 and unit.Alive then
		withUnit(state, unit.Id, fire, state, "Damaged", { Amount = dealt, Absorbed = absorbed, Element = kind, Attr = attr })
		-- 파티 전체가 듣는 판(미모사·flos - Phedimus: 누가 체력이 깎였는지)
		fireAll(state, "AllyHurt", { Unit = unit, Amount = dealt, Element = kind, Attr = attr })
	end

	if unit.Health <= 0 and unit.Alive then
		local fellAt = BattleGrid.CellOf(state.Grid, unit.Id)
		unit.Alive = false
		BattleGrid.Remove(state.Grid, unit.Id)
		pushLog(state, string.format("%s 쓰러짐", unit.Name))
		-- 카드의 `적을 처치하면` 효과.
		if unit.Side == "Enemy" then
			creditKill(state, unit)
			-- 누가 잡았든 파티 전체가 듣는다(안개꽃: 꽃가루가 걸린 적이 쓰러짐)
			fireAll(state, "EnemyFell", { Target = unit })
		elseif unit.Summon then
			summonFell(state, unit)
		elseif not unit.Twin then
			fireAll(state, "AllyFell", { Unit = unit })
			if unit.ClassId == "Puppeteer" or unit.Marionette then
				puppeteerFell(state, unit)
			end
		end
		if unit.DefId == "Alcor" then
			removeAlcorTwin(state)
		end
		bossPartBroken(state, unit)
		splitEnemy(state, unit, fellAt)
		residueEnemy(state, unit)
	end
	-- 적의 보호막이 받은 몫도 준 피해다(2026-12-26: 보호막 두른 샌드웜에게 피해 0 으로 뜨고, 피해에 비례하는 뒤 타격·회복이 안 나갔다)
	return if unit.Side == "Enemy" then math.floor(absorbed + remaining) else dealt
end

local function healUnit(unit: Unit, amount: number): number
	local scaled = amount * (1 + BattleStatus.Total(unit.Status, "HealTaken"))
	local before = unit.Health
	unit.Health = math.min(unit.MaxHealth, unit.Health + math.floor(scaled))
	return unit.Health - before
end

-- 회복하고, 아군이 실제로 회복했으면 카드 훅(Healed)을 쏜다
local function heal(state: State, unit: Unit, amount: number): number
	-- 보스 궁극기(블루스크린)를 맞은 뒤 몇 턴은 아군이 어떤 회복도 못 받는다
	local isAlly = unit.Side == "Ally" and not unit.Twin
	if isAlly and state.Boss and state.Boss.NoHeal > 0 then
		return 0
	end
	-- 카드 등급 배율(해소 중인 카드가 있을 때만 1 이 아니다)
	local gained = healUnit(unit, if amount > 0 then amount * BattleStatus.Scale else amount)
	if gained > 0 and isAlly then
		withUnit(state, unit.Id, fire, state, "Healed", { Amount = gained })
	end
	return gained
end

--[[
	자원을 준다(직업 규칙대로). 음표는 박자표 상한(+카드가 늘린 만큼)에서, 나머지는 자원 상한(+카드)에서 멈춘다.
]]
local function gainResource(state: State, unit: Unit, id: string, amount: number): number
	if amount <= 0 then
		return 0
	end
	amount = amount * query(state, id .. "Gain", 1)
	local status = unit.Status
	if table.find(ClassResources.NOTE_IDS, id) then
		local meter = math.max(1, BattleStatus.Stack(status, ClassResources.METER))
		local cap = ClassResources.NoteCap(meter) + query(state, "NoteCapBonus", 0)
		local total = 0
		for _, noteId in ClassResources.NOTE_IDS do
			total += BattleStatus.Stack(status, noteId)
		end
		local room = math.max(0, cap - total)
		local gained = math.min(math.floor(amount), room)
		if gained > 0 then
			BattleStatus.AddStack(status, id, gained)
		end
		return gained
	end
	local cap = ClassResources.Cap(id)
	if cap then
		cap = query(state, id .. "Cap", cap)
	end
	local before = BattleStatus.Stack(status, id)
	BattleStatus.AddStack(status, id, math.floor(amount), cap)
	return BattleStatus.Stack(status, id) - before
end

makeEnv = function(state: State): any
	return {
		Ally = function()
			return state.Units[state.AllyId]
		end,
		Allies = function()
			return GridBattle.Allies(state)
		end,
		Enemies = function()
			return GridBattle.AliveEnemies(state)
		end,
		Gain = function(id: string, amount: number): number
			return gainResource(state, state.Units[state.AllyId], id, amount)
		end,
		Heal = function(unit: Unit, amount: number): number
			return heal(state, unit, amount)
		end,
		-- attr: 추가타는 원래 스킬의 `info.Attr` 를 그대로 넘긴다(사양 4-1). 지속 피해류는 비운다
		Damage = function(unit: Unit, amount: number, element: BattleStatus.Element?, canKill: boolean?, ignore: number?, attr: string?): number
			return damageUnit(state, unit, amount, element, canKill, ignore, attr)
		end,
		Log = function(message: string)
			pushLog(state, message)
		end,
		Rng = function(): number
			return nextRandom(state)
		end,
		CellOf = function(id: string)
			return BattleGrid.CellOf(state.Grid, id)
		end,
		Threatened = function(): boolean
			return #GridBattle.PlannedThreats(state) > 0
		end,
		-- 적을 끌어당긴다(중력). ids 가 있으면 그 적만
		Pull = function(columns: number, ids: { [string]: boolean }?): number
			return GridBattle.PullEnemies(state, columns, ids)
		end,
		-- [끌림] 이동: 이 적을 아군 anchor 가 선 쪽으로 한 칸(퀘이사 키트 TurnEnd)
		PullToward = function(enemy: Unit, anchor: Unit): boolean
			return GridBattle.PullTowardAlly(state, enemy.Id, anchor.Id)
		end,
		-- 속성 연계 표식을 건다(이미 있었는지) · 속성 타격으로 맞힌 것으로 쳐 표식을 소모한다(Lychnis 불꽃) · 장판
		Mark = function(unit: Unit, id: string): boolean
			return applyMark(state, unit, id)
		end,
		MarkHit = function(unit: Unit, attr: string)
			consumeMarks(state, { unit }, attr, state.Units[state.AllyId])
		end,
		PlaceZone = function(spec: any): Zone?
			spec.Owner = spec.Owner or state.AllyId
			return GridBattle.PlaceZone(state, spec, nil)
		end,
		RemoveZone = function(id: string?): number
			return GridBattle.RemoveZone(state, id)
		end,
		-- 이 유닛이 선 칸이 그 Id 의 장판 안인지
		InZone = function(unit: Unit, id: string): boolean
			local cell = BattleGrid.CellOf(state.Grid, unit.Id)
			for _, zone in state.Zones do
				if zone.Id == id and inZone(zone, cell) then
					return true
				end
			end
			return false
		end,
		-- 퍼펫티어(조작 중인 유닛 기준): 내 퍼펫들 · 내가 묶은 마리오네트들 · 퍼펫티어 상태 맞추기
		Puppets = function(): { Unit }
			return GridBattle.Summons(state, state.AllyId)
		end,
		Marionettes = function(): { Unit }
			return GridBattle.Marionettes(state, state.AllyId)
		end,
		PuppeteerSync = function()
			GridBattle.PuppeteerSync(state, state.AllyId)
		end,
		-- 지목할 아군이 없는가(마리오네트 자리가 가득 찼다)
		ActorFull = function(): boolean
			return #GridBattle.ActorCandidates(state, state.AllyId) == 0
		end,
		-- 스킬 하나를 공짜로 쓴다(스테미나·재사용 대기·행동 없음, 피해 ×scale — 태우기 위한 별의 두베)
		CastFree = function(skillId: string, scale: number): boolean
			return (GridBattle.ResolveSkill(state, 1, "Partial", nil, skillId, { Scale = scale }))
		end,
	}
end

GridBattle.GainResource = gainResource

-- 아군 전체(솔로면 자기 하나). "아군 전체" 효과가 도는 목록이다.
function GridBattle.Allies(state: State): { Unit }
	return allyUnits(state)
end

local function refreshOutcome(state: State)
	if state.Outcome ~= "Ongoing" then
		return
	end
	-- 10번: 주인공 유닛이 쓰러지면 즉시 패배(버티기 카드·마리오네트 되돌아옴이 먼저 막으므로 Alive=false 가 된 뒤에만 여기 온다)
	local protagonistDown = false
	for _, unit in state.Units do
		if unit.ClassId == PartyDefinitions.PROTAGONIST_ID and unit.Side == "Ally" and not unit.Summon and not unit.Twin and not unit.Alive then
			protagonistDown = true
		end
	end
	if protagonistDown or #allyUnits(state) == 0 then
		state.Outcome = "Defeat"
		pushLog(state, if protagonistDown then "주인공 쓰러짐 — 패배" else "패배")
		finishBattle(state)
		return
	end
	local foes = 0
	for _, enemy in GridBattle.AliveEnemies(state) do
		if enemy.DefId ~= "Alcor" then
			foes += 1
		end
	end
	if foes == 0 then
		state.Outcome = "Victory"
		pushLog(state, "층 클리어")
		finishBattle(state)
	end
end

--[[
	[디버그] 유닛 체력을 바로 정한다. 0 이면 쓰러뜨리고(처치 카드 훅이 돈다) 승패를 다시 본다.
	`BattleService` 디버그 명령(즉시 승리·패배·처치·회복)만 쓴다.
]]
-- 디버그·점검: 부위(또는 유닛)에 피해를 그대로 준다(방어·잠금·충전 끊기 규칙은 damageUnit 그대로)
function GridBattle.DebugHitPart(state: State, unitId: string, amount: number): number
	local unit = state.Units[unitId]
	if not unit or not unit.Alive then
		return 0
	end
	local dealt = damageUnit(state, unit, amount, "True", true)
	refreshOutcome(state)
	return dealt
end

function GridBattle.DebugSetHealth(state: State, unitId: string, value: number)
	local unit = state.Units[unitId]
	if not unit or not unit.Alive then
		return
	end
	local target = math.clamp(math.floor(value), 0, unit.MaxHealth)
	if target <= 0 then
		unit.Health = 0
		unit.Alive = false
		BattleGrid.Remove(state.Grid, unit.Id)
		pushLog(state, string.format("[디버그] %s 쓰러짐", unit.Name))
		if unit.Side == "Enemy" then
			creditKill(state, unit)
		end
		if unit.DefId == "Alcor" then
			removeAlcorTwin(state)
		end
		bossPartBroken(state, unit)
	else
		unit.Health = target
	end
	refreshOutcome(state)
end

-- 싸우는 중에 적을 하나 더 세운다. 앞 열부터 들어가는 자리를 찾고, 다음 예고부터 움직인다
function GridBattle.DebugSpawn(state: State, enemyId: string, healthScale: number, powerScale: number): (boolean, string?)
	local enemy = EnemyDefinitions.Get(enemyId)
	if state.Boss or state.Callisto or enemy.Parts or enemy.Solo then
		return false, "혼자 싸우는 보스는 다른 적과 함께 세울 수 없습니다."
	end
	local number = 1
	while state.Units["enemy" .. number] do
		number += 1
	end
	local id = "enemy" .. number
	local health = math.max(1, math.floor(enemy.MaxHealth * healthScale + 1e-6))
	local unit = newEnemyUnit(id, enemy, health, math.max(1, math.floor(enemy.Power * powerScale + 1e-6)))
	unit.Status.Shield = math.floor(health * (enemy.Traits and enemy.Traits.Shield or 0))
	local block = enemy.Block or { 1, 1 }
	for x = 1, state.Grid.Width do
		for _, y in { 2, 1, 3 } do
			local placed = if enemy.Block then placeBlockAt(state, unit, block[1], block[2], x, y) else BattleGrid.Place(state.Grid, id, "Enemy", x, y)
			if placed then
				state.Units[id] = unit
				pushLog(state, string.format("[디버그] %s 나타남", enemy.Name))
				return true, nil
			end
		end
	end
	return false, string.format("%s — 들어갈 빈 칸이 없습니다.", enemy.Name)
end

--=== 아군 공격 ===--

--[[
	아군이 스킬을 쓴다. QTE **등급만** 받는다 — 언제 눌렀는지는 클라이언트가 판정해
	보내는 것이 아니라, 서버가 만든 챌린지에 대한 결과를 받는 구조다.

	사양: 공격 라인은 아군이 선 세로 라인이다. 마우스 조준이 없다.
]]
--[[
	rng는 연금술사 `섞기`처럼 결과가 갈리는 효과에만 쓴다. 넘기지 않으면 0.5로
	고정돼 결정적으로 동작한다 — 기존 테스트가 그대로 통과하도록 두려는 것이다.
]]
--[[
	아군 스킬이 맞힌 유닛을 칼리스토 규칙에 알린다(2026-11-06 밤): 이번 턴 칼리스토/알코르 적중(추적 기믹 조건) · 핀 폴 집계
	(피니셔 턴 A·B 연속으로 칼리스토에게 스킬 QTE Success → 다이브 취소).
]]
local function callistoSkillHit(state: State, hits: { Unit }, grade: string, free: boolean)
	local c = state.Callisto
	if not c then
		return
	end
	for _, u in hits do
		if u.Id == c.UnitId then
			c.Struck = true
			local f = c.Finisher
			if f and not free and grade == "Success" and not f.Failed and not f.Pinned then
				if f.Stage == 1 and f.Pin == 0 then
					f.Pin = 1
					pushLog(state, "핀 폴 1/2")
				elseif f.Stage == 2 and f.Pin == 1 then
					f.Pin = 2
					f.Pinned = true
					c.PinnedSeq = (c.PinnedSeq or 0) + 1
					for _, plan in u.Plans or {} do
						plan.Canceled = true
					end
					pushLog(state, "핀 폴 2/2 — 다이브를 끌어내렸다!")
				end
			end
		elseif u.Id == c.AlcorId then
			c.StruckAlcor = true
		end
	end
end

--[[
	유도(2026-11-08 사용자: "유도 스킬을 원하는 유닛한테 붙이면, 자신의 행에 적이 없을 때 바로 위, 혹은 아래 행을 탐지"):
	유도가 붙은 유닛은 자기 행(y)에 산 적(보스 부위 칸 포함)이 없으면 y-1 행에 적이 있을 때 그 행, 없으면 y+1 행에 있을 때 그 행을 겨눈다.
	셋 다 비었으면 자기 행 그대로(헛침). 범위 모양은 그 행 기준으로 그대로. **판정(ResolveSkill)과 미리보기(PreviewCells)가 이 함수를 같이 쓴다.**
]]
local function laneHasEnemy(state: State, y: number): boolean
	return BattleGrid.FirstOccupiedColumn(state.Grid, "Enemy", y) ~= nil
end

local function homingLane(state: State, y: number, homing: boolean?, targetId: string?): number
	if not homing then
		return y
	end
	-- 고른 적이 살아 있으면 그 적이 선 행(자기 행에 적이 있어도, 행 거리 제한 없음). 쓰러졌으면 옛 규칙
	local target = if targetId then state.Units[targetId] else nil
	if target and target.Alive and target.Side == "Enemy" then
		local at = BattleGrid.CellOf(state.Grid, target.Id)
		if at then
			return at.Y
		end
	end
	if laneHasEnemy(state, y) then
		return y
	end
	if y > 1 and laneHasEnemy(state, y - 1) then
		return y - 1
	end
	if y < state.Grid.Height and laneHasEnemy(state, y + 1) then
		return y + 1
	end
	return y
end

-- 이 모양(모션)이 겨눌 행. 아군을 겨누는 모양(TargetSide Ally)은 유도와 상관없이 자기 행
local function aimLane(state: State, y: number, shape: BattleGrid.Shape, homing: boolean?, targetId: string?): number
	if shape.TargetSide == "Ally" then
		return y
	end
	return homingLane(state, y, homing, targetId)
end

-- 공개: 유닛 id 가 (homing 생략 = 그 유닛의 지금 유도 여부) 쏠 때 겨누는 행
function GridBattle.AimLane(state: State, id: string, homing: boolean?): number?
	local unit, cell = state.Units[id], BattleGrid.CellOf(state.Grid, id)
	if not unit or not cell then
		return nil
	end
	if homing == nil then
		homing = unit.Homing == true
	end
	return homingLane(state, cell.Y, homing, unit.HomingTarget)
end

-- ShotResource 스킬(펄서 수렴)이 이번에 나가는 발 수. 그런 스킬이 아니면 nil
function GridBattle.Shots(state: State, skill: BattleSkills.Skill): number?
	-- 단계마다 타수가 다른 스킬(퀘이사 특이점 1·2·3타)
	if skill.StageDamage then
		return #skill.StageDamage[math.min(#skill.StageDamage, GridBattle.AllyGrowCount(state, skill) + 1)]
	end
	if not skill.ShotResource then
		return nil
	end
	local stacks = BattleStatus.Stack(GridBattle.Ally(state).Status, skill.ShotResource)
	return math.max(1, math.floor(query(state, skill.Id .. "Shots", stacks)))
end

--[[
	[자기장]을 두른 아군이 맞았다: 공격자에게 [감극] 1(이미 걸려 있었으면 2, 두른 아군은 [공명] 1) → 펄서가 [공명]을 쓰지 않는 수렴으로 반격.
	정지 궤도로 다른 아군이 두르고 있으면 펄서가 대신 쏜다. state.Counters 가 있으면 반격만 모아 뒀다 flushCounters 가 쏜다(연출에서 적의 한 동작이 안 끊기게).
]]
local function fieldStruck(state: State, holder: Unit, enemy: Unit)
	if state.Outcome ~= "Ongoing" or not enemy.Alive or not BattleSkillEffects.HasField(holder.Status) then
		return
	end
	local caster: Unit? = nil
	for _, unit in allyUnits(state) do
		if unit.ClassId == "Pulsar" and (unit == holder or not caster) then
			caster = unit
		end
	end
	if not caster then
		return
	end
	local repeated = BattleStatus.Stack(enemy.Status, ClassResources.DEPOLAR) > 0
	withUnit(state, caster.Id, function()
		local stacks = BattleSkillEffects.ApplyDepolar(
			enemy.Status,
			if repeated then 2 else 1,
			math.floor(query(state, "DepolarTurns", 2)),
			query(state, "DepolarPer", 0.15)
		)
		pushLog(state, string.format("자기장 — %s 감극 %d", enemy.Name, stacks))
	end)
	if repeated and holder.Alive then
		withUnit(state, holder.Id, gainResource, state, holder, ClassResources.RESONATE, 1)
	end
	local function shoot()
		if caster.Alive and enemy.Alive then
			withUnit(state, caster.Id, GridBattle.ResolveSkill, state, 1, "Partial", function()
				return nextRandom(state)
			end, "Converge", { Scale = 1, Counter = enemy.Id })
		end
	end
	local waiting = (state :: any).Counters
	if waiting then
		table.insert(waiting, shoot)
	else
		shoot()
	end
end

local function flushCounters(state: State)
	local waiting = (state :: any).Counters
	;(state :: any).Counters = nil
	for _, shoot in waiting or {} do
		shoot()
	end
end

-- 차징(붕괴)을 끊지 않는 스킬. 특이점은 끊는다(2026-12-22 사용자 Q2) — 끊기 전 차징 중이었는지는 ally.ChargeBroke 로 남겨 특이점 보너스가 본다
local CHARGE_KEEP: { [string]: boolean } = { Collapse = true, Guard = true, Meditate = true }

function GridBattle.ResolveSkill(
	state: State,
	skillIndex: any,
	grade: QteDefinitions.Grade,
	rng: (() -> number)?,
	skillId: string?,
	-- 공짜 시전(카드가 턴 끝에 쓰는 스킬 — 태우기 위한 별의 두베 → 메그레즈): 스테미나·재사용 대기·행동을 쓰지 않고 피해 ×Scale
	-- Counter = 이 적에게 하는 반격(펄서 자기장): 첫 모션만, 그 적이 선 칸에
	free: { Scale: number, Counter: string? }?
): (boolean, string?)
	if state.Outcome ~= "Ongoing" then
		return false, "전투가 끝났습니다."
	end
	local ally = GridBattle.Ally(state)
	if GroggyGauge.IsStunned(ally.Groggy) and not free then
		return false, "그로기 상태입니다."
	end
	if (ally.NoActTurns or 0) > 0 and not free then
		return false, string.format("행동할 수 없습니다 (%d턴 남음).", ally.NoActTurns :: number)
	end
	local cell = BattleGrid.CellOf(state.Grid, state.AllyId)
	if not cell then
		return false, "격자에 없습니다."
	end

	--[[
		쓸 수 있는 목록에서 고른다. 강화가 열려 있으면 4번이 그 자리다.

		**skillId가 오면 그것을 먼저 믿는다.** 강화가 열리고 닫힐 때 가드·명상의
		번호가 한 칸씩 밀리는데, 그 사이에 도착한 요청이 번호만 보고 엉뚱한 스킬을
		쏘면 안 된다. 물론 목록에 없는 Id는 무시한다(클라이언트를 그대로 믿지 않는다).
	]]
	local allySkills = GridBattle.SkillList(state)
	local skill = BattleSkills.ByIndex(allySkills, skillIndex)
	if type(skillId) == "string" then
		for _, candidate in allySkills do
			if candidate.Id == skillId then
				skill = candidate
				break
			end
		end
	end
	if free and type(skillId) == "string" then
		skill = BattleSkills.ById(skillId) or skill
	end
	for index, candidate in allySkills do
		if candidate.Id == skill.Id then
			ally.SkillIndex = index
			break
		end
	end

	-- 재사용 대기 중이면 아예 못 쓴다. 여기서 막아야 그 뒤의 자원 소모·공명 처리도 같이 막힌다.
	local cooldownLeft = ally.Cooldowns[skill.Id] or 0
	if cooldownLeft > 0 and not free then
		return false,
			string.format("%s은(는) 아직 재사용 대기 중입니다 (%d턴 남음).", skill.Name, cooldownLeft)
	end

	--[[
		스테미나(사양 `##### 플레이어`: 1레벨 60, 매 턴 8 회복). 직업 스킬 1·2·3번이 10·15·20, 강화·연계 25,
		가드·명상은 0(명상은 30 채운다). 카드가 배율을 바꾼다(`StaminaCost` 질의).
	]]
	-- 철벽처럼 공격 스킬을 막는 카드
	if skill.Damage > 0 and query(state, "NoAttackSkills", 0) >= 1 then
		return false, "필수 카드 때문에 공격 스킬을 쓸 수 없습니다."
	end
	-- 모조: 본뜰 대상·빈 칸이 없으면 쓸 수 없다(스테미나·재사용 대기를 쓰기 전에)
	if skill.Id == "Mimic" and not free then
		local why = mimicBlocked(state, ally)
		if why then
			return false, why
		end
	end

	local staminaCost = if free then 0 else GridBattle.StaminaCost(state, skill)
	local noCost = state.Debug and state.Debug.NoCooldown
	-- 셉텐트리오네스(HealthForStamina)는 모자란 스테미나를 체력으로 낸다
	if ally.Stamina < staminaCost and not noCost and not skill.HealthForStamina then
		return false, string.format("스테미나가 부족합니다 (%d/%d).", math.floor(ally.Stamina), staminaCost)
	end

	-- 이 스킬의 속성(던지기는 병 따라 — 병이 쓰이기 전에 정한다)
	local attr = attrOf(skill, ally)
	local watch = watchBegin(state)
	if not free then
		-- 펄서 [공명]은 자기권·섬광이 쌓고 수렴이 쓴다. 턴마다 줄어드는 것은 펄서 키트(CardEffects/Pulsar)가 한다.
		-- 전쟁광 연계(탈류→헤베스, 내려찍기 되풀이)는 바로 앞 스킬을 본다
		ally.PrevSkillId = state.LastSkillId
		state.LastSkillId = skill.Id
		-- 스킬을 썼다. `행동하지 않고 턴을 마치면` 카드가 이번 턴에는 발동하지 않는다.
		state.Acted = true
		-- 퀘이사: 붕괴 차징 중에 가드·호흡·붕괴 말고 다른 스킬을 쓰면 차징이 끊긴다
		ally.ChargeBroke = nil
		if BattleStatus.Stack(ally.Status, ClassResources.CHARGE) > 0 and not CHARGE_KEEP[skill.Id] then
			ally.ChargeBroke = skill.Id
			BattleStatus.SpendAll(ally.Status, ClassResources.CHARGE)
			pushLog(state, string.format("%s — 차징이 끊겼다", skill.Name))
		end
		if not noCost then
			local short = math.max(0, staminaCost - ally.Stamina)
			ally.Stamina = math.max(0, ally.Stamina - staminaCost)
			if short > 0 and skill.HealthForStamina then
				local paid = damageUnit(state, ally, short * query(state, skill.Id .. "HealthCost", 1), "True", false)
				pushLog(state, string.format("%s — 스테미나 %d 모자라 체력 %d", skill.Name, short, paid))
			end
		end
		if skill.Damage > 0 then
			state.Attacked = true
		end
		-- 카드가 쿨을 바꾼다(<스킬 Id>Cooldown — 불량품 대량생산·단 하나의 걸작). 퍼펫은 모든 스킬 쿨 +1(페널티)
		local cooldown = query(state, skill.Id .. "Cooldown", skill.Cooldown or 0)
		if ally.Summon and ally.Penalty then
			cooldown += 1
		end
		if cooldown > 0 and not noCost then
			ally.Cooldowns[skill.Id] = cooldown
			-- 전쟁광 난무: 진짜·약식이 쿨을 함께 쓴다
			local twin = BattleSkillEffects.COOLDOWN_TWIN[skill.Id]
			if twin then
				ally.Cooldowns[twin] = cooldown
			end
		end
	end

	local multiplier = if state.NoQte then 1.0 else QteDefinitions.Multiplier("Skill", grade)
	-- 카드 전투: 낸 카드의 등급(동·은·금) 배율 — 카드가 턴 끝에 쓰는 공짜 시전은 빼고
	if state.PlayGrade and not free then
		multiplier *= GridBattle.GRADE_MULT[state.PlayGrade] or 1
	end
	local growCount = GridBattle.AllyGrowCount(state, skill)
	-- 단계마다 타격이 다른 스킬(붕괴·특이점): 이번 단계의 타격 목록(타 하나 = 모션 하나)
	local stageHits: { number }? = if skill.StageDamage then skill.StageDamage[math.min(#skill.StageDamage, growCount + 1)] else nil

	--[[
		앞뒤관통처럼 모션이 여럿이면(요청: "모션상 단계") 모션마다 범위를 따로
		구한다 — 같은 칸이라도 모션마다 겹칠 수 있어(예: 두 모션이 같은 대상을
		또 때리는 경우) 목록을 모션별로 나눠 들고 있는다. 상태이상 효과
		(`context.Targets`)는 "누구를 맞췄는가"만 보면 되므로 합집합 한 번이면
		되고, 피해는 모션마다 따로 준다(아래 2단계).
	]]
	local motionHitUnits: { { Unit } } = {}
	local hitUnits: { Unit } = {}
	local seenUnit: { [string]: boolean } = {}
	local homing = ally.Homing == true
	local counter = free and free.Counter
	for _, shape in BattleSkills.AllShapes(skill, if counter then 1 else GridBattle.Shots(state, skill)) do
		local targets = if counter
			then { counter }
			else BattleSkills.Targets(state.Grid, "Ally", aimLane(state, cell.Y, shape, homing, ally.HomingTarget), shape, growCount, cell.X)
		-- 샌드웜 진영의 뼈: 공격이 지나간 자리(맞는 칸과 그 줄의 앞쪽)에 있으면 부서진다
		if state.Bones and not counter and skill.Damage > 0 then
			for _, c in BattleSkills.Cells(state.Grid, "Ally", aimLane(state, cell.Y, shape, homing, ally.HomingTarget), shape, growCount, cell.X) do
				if c.Side == "Enemy" then
					takeBones(state, function(bone)
						return bone.Side == "Enemy" and bone.Y == c.Y and bone.X <= c.X
					end, "공격에 뼈 %d개가 부서짐")
				end
			end
		end
		local aliveHits: { Unit } = {}
		for _, targetId in targets do
			local target = state.Units[targetId]
			if target and target.Alive then
				table.insert(aliveHits, target)
				if not seenUnit[targetId] then
					seenUnit[targetId] = true
					table.insert(hitUnits, target)
				end
			end
		end
		table.insert(motionHitUnits, aliveHits)
	end
	--[[
		벨 수 있는 적 수(청의 검사 진 발도술 1 · 발도술의 절정 4): 앞(중앙선 쪽, x 작은 쪽)에 있는 적부터,
		같으면 내 줄에 가까운 적부터. 모든 모션에 같은 명단을 쓴다.
	]]
	if skill.MaxTargets and #hitUnits > skill.MaxTargets then
		table.sort(hitUnits, function(a, b)
			local ca, cb = BattleGrid.CellOf(state.Grid, a.Id), BattleGrid.CellOf(state.Grid, b.Id)
			local aimY = homingLane(state, cell.Y, homing, ally.HomingTarget)
			local ka = if ca then ca.X * 10 + math.abs(ca.Y - aimY) else 999
			local kb = if cb then cb.X * 10 + math.abs(cb.Y - aimY) else 999
			if ka ~= kb then
				return ka < kb
			end
			return a.Id < b.Id
		end)
		local keep: { [string]: boolean } = {}
		for index = 1, skill.MaxTargets do
			keep[hitUnits[index].Id] = true
		end
		for index = #hitUnits, skill.MaxTargets + 1, -1 do
			table.remove(hitUnits, index)
		end
		for _, aliveHits in motionHitUnits do
			for index = #aliveHits, 1, -1 do
				if not keep[aliveHits[index].Id] then
					table.remove(aliveHits, index)
				end
			end
		end
	end

	callistoSkillHit(state, hitUnits, grade, free ~= nil)

	--[[
		메인 대상(2026-11-29 플로리스트 "메인 대상"): 맞는 적 중 앞(중앙선 쪽, x 작은 쪽)에 있고, 같으면 내 줄에 가까운 적.
		MaxTargets 정렬·유도와 같은 기준이다. 스킬이 끝나면 비운다. 훅은 `Main`(정보) 또는 H.Ally(c).Main 으로 본다.
	]]
	local main: Unit? = nil
	do
		local aimY = homingLane(state, cell.Y, homing, ally.HomingTarget)
		local bestKey = math.huge
		for _, target in hitUnits do
			local targetCell = BattleGrid.CellOf(state.Grid, target.Id)
			local key = if targetCell then targetCell.X * 10 + math.abs(targetCell.Y - aimY) else 999
			if key < bestKey or (key == bestKey and main ~= nil and target.Id < main.Id) then
				main, bestKey = target, key
			end
		end
	end
	ally.Main = main
	local dealtBy: { [string]: number } = {}

	local context: BattleSkillEffects.Context = {
		Counter = counter ~= nil,
		Main = main,
		Dealt = dealtBy,
		Mark = function(unit, id)
			return applyMark(state, unit, id)
		end,
		Puppeteer = GridBattle.PuppeteerTools(state, ally),
		Ally = ally,
		Status = ally.Status,
		Targets = hitUnits,
		Allies = allyUnits(state),
		Grade = grade,
		Rng = rng or function()
			return 0.5
		end,
		StatusOf = function(unit)
			return unit.Status
		end,
		Damage = function(unit, amount, element, canKill, ignore, extraAttr)
			return damageUnit(state, unit, amount, element, canKill, ignore, extraAttr)
		end,
		Heal = function(unit, amount)
			return heal(state, unit, amount)
		end,
		RestoreStamina = function(amount)
			local before = ally.Stamina
			ally.Stamina = math.min(ally.MaxStamina, ally.Stamina + math.floor(amount))
			return ally.Stamina - before
		end,
		Log = function(message)
			pushLog(state, message)
		end,
		PullEnemies = function(columns)
			return GridBattle.PullEnemies(state, columns)
		end,
		-- 직업 규칙대로 자원을 준다(음표 상한·카드가 늘린 상한). 실제로 얹힌 양
		Gain = function(id, amount)
			return gainResource(state, ally, id, amount)
		end,
		-- 카드 규칙 질의(음표 획득량 +, 브릴란테 지속 + …)
		Query = function(key, base)
			return query(state, key, base)
		end,
		-- 살아 있는 적 전부(열화된 초신성 — 섬광이 적 전체)
		Enemies = function()
			return GridBattle.AliveEnemies(state)
		end,
		Turn = state.Turn,
		ForceAttacks = function(units)
			local anyState: any = state
			anyState.EventHold = anyState.EventHold or {}
			anyState.Counters = anyState.Counters or {}
			local list: { Unit } = {}
			for _, unit in units do
				-- 보스 부위·칼리스토·알코르는 "스킬 1" 이 없다 — 강제로 쓰게 할 수 없다
				if unit.Alive and unit.Side == "Enemy" and not unit.Part and unit.DefId ~= "Alcor" and not callistoOf(state, unit) then
					table.insert(list, unit)
				end
			end
			-- 앞 열(중앙선 쪽, x 작은 쪽)부터 차례로
			table.sort(list, function(a, b)
				local ca, cb = BattleGrid.CellOf(state.Grid, a.Id), BattleGrid.CellOf(state.Grid, b.Id)
				local ka, kb = if ca then ca.X else 99, if cb then cb.X else 99
				if ka ~= kb then
					return ka < kb
				end
				return a.Id < b.Id
			end)
			local results = {}
			for _, unit in list do
				if state.Outcome ~= "Ongoing" or not ally.Alive then
					break
				end
				if not unit.Alive then
					continue
				end
				local ok, _, taken = GridBattle.ResolveDodge(state, unit.Id, "Partial", nil, BattleSkills.Enemy()[1])
				if ok then
					table.insert(results, { Enemy = unit, Taken = taken or 0 })
				end
			end
			return results
		end,
	}

	local effect = BattleSkillEffects.Get(skill.Id)

	-- 카드: 스킬 직전(주는 피해 +비율·치명 +확률·치명 피해·기본 피해 +)
	-- Bonus 는 더하는 비율, Mult 는 곱하는 배율(반주자 "기본 피해량 60% 감소" 같은 것)
	-- Attr = 스킬 속성, IsSkill = 직접 타격(스킬)이다(사양 4-2 — 훅은 그대로고 정보에 속성이 실린다)
	local info = { Skill = skill, Targets = hitUnits, Grade = grade, Bonus = 0, Mult = 1, Crit = 0, CritDamage = 0, Flat = 0, Free = free ~= nil, Counter = counter ~= nil, Attr = attr, IsSkill = true, Main = main }
	fire(state, "BeforeSkill", info)
	if free then
		info.Mult *= free.Scale
	end
	--[[
		조율자 알카이드(2026-10-25 사용자: "외부만 막고 신앙심 2%"): 카드·버프의 [가하는 피해량]과 힘·민첩·지력 피해가
		먹지 않고, 신앙심 1당 +2% 가 대신 붙는다. 직업 자체 효과(칠성·알카이드·미자르·핵융합 반응)는 보정값 출처로 거른다.
	]]
	local faithOnly = query(state, "FaithOnlyDamage", 0) >= 1
	if faithOnly then
		info.Bonus = 0
	end
	-- 기믹이 켜진 동안(화면 윤곽선·불티와 같은 조건) 스킬 피해 +(GimmickState, 2026-12-22)
	if not free and not counter then
		info.Bonus += GimmickState.Bonus(state.AllyClassId, ally.Status.Stacks)
	end
	-- 검수: 테스터(검은 칸에서 버틴 다음 턴) · 검수 준비중 칸 위
	if state.Boss and (state.Boss.Tester or 0) > 0 then
		info.Bonus += TESTER_OUT
		info.Crit += TESTER_CRIT
	end
	if state.Boss and onPending(state) then
		info.Bonus += PENDING_OUT
	end
	-- 보스전 버프/버그 칸: 그 칸에 서서 쓸 때만
	local mod = standingMod(state)
	if mod == "Buff" then
		info.Bonus += BUFF_OUT
	elseif mod == "Debuff" then
		info.Bonus += DEBUFF_OUT
	end
	-- 보스 패시브 [적응형 패치](아이디어 3): 같은 스킬을 잇달아 쓰면 그 스킬 피해 −15%씩(최대 −45%). 다른 스킬을 쓰면 풀린다
	if state.Boss and not counter then
		local boss = state.Boss
		if boss.AdaptSkill == skill.Id then
			boss.AdaptCount = math.min(ADAPT_MAX, boss.AdaptCount + 1)
		else
			boss.AdaptSkill, boss.AdaptCount = skill.Id, 0
		end
		if boss.AdaptCount > 0 and skill.Damage > 0 then
			info.Mult *= 1 - ADAPT_CUT * boss.AdaptCount
			pushLog(state, string.format("적응형 패치 — 같은 스킬 %d연속: 피해 −%d%%", boss.AdaptCount + 1, math.floor(ADAPT_CUT * boss.AdaptCount * 100 + 0.5)))
		end
	end

	-- 1) 피해 계산 전. 자원을 쓰고 배율을 받는다.
	local skillBonus = 1
	if effect and effect.Before then
		skillBonus = effect.Before(context)
	end

	--[[
		2) 피해. 주는 피해 보정(태세·허물 벽·다지기…)을 함께 먹인다.

		**피해 0인 스킬은 때리지 않는다.** 예전에는 `ally.Power + skill.Damage`가
		0보다 크면 무조건 때렸는데, 무기 공격력이 얹히니 브릴란테·자기권·축성 같은
		버프 스킬이 20 넘는 피해를 주고 적을 죽이기까지 했다.
		skillBonus가 0인 것(붕괴 차징)도 같이 걸러진다.
	]]
	local total = 0
	local hitCount = 0
	-- 연출용: 모양(모션) 묶음마다 누구에게 얼마가 들어갔는지
	local eventHits: { { any } } = {}
	for index in motionHitUnits do
		eventHits[index] = {}
	end
	local crits = 0
	if skill.Damage > 0 and skillBonus > 0 then
		--[[
			스탯(사양 `### 스탯`): 근거리는 힘 5%·민첩 3%, 원거리는 지력 7% 가 피해에 붙는다.
			치명타: 기본 5% + 운 0.7%/점 + 보정. 배율 200% + 운 1.2%/점 + 보정(= 2 + 치명타 피해량). 100% 넘는 확률은 치명타 피해량으로 넘긴다.
		]]
		local stats = state.AllyStats
		-- 무기 칸 항목: 무기 공격력 + 스탯 피해(힘·민첩·지력은 각각 한 항, 조율자는 신앙심 한 항) — 칸 안은 곱연산이라 항목마다 따로 둔다
		local weapon = { BattleStatus.WeaponRatio(ally.Power * query(state, "WeaponPowerScale", 1)) }
		if faithOnly then
			table.insert(weapon, GridBattle.FaithOf(ally) * query(state, "FaithDamagePer", 0.02))
		elseif ally.Summon then
			-- 퍼펫: 스킬 피해가 퍼펫티어의 신앙심으로 증가한다(사양 4-7 #15 — 기존 FaithDamagePer 를 다시 쓴다)
			local owner = state.Units[ally.Owner or ""]
			table.insert(weapon, (if owner then GridBattle.FaithOf(owner) else 0) * query(state, "FaithDamagePer", 0.02))
		elseif skill.Range == "Ranged" then
			table.insert(weapon, (stats.Intellect or 0) * 0.07)
		else
			table.insert(weapon, (stats.Strength or 0) * 0.05)
			table.insert(weapon, (stats.Agility or 0) * 0.03)
		end
		--[[
			피해 공식(2026-11-02 사용자 지시, BattleStatus "피해 계산" 절) — 각 칸에 들어가는 것(칸 안은 항목마다 (1+x) 곱):
			  스킬 기본 피해  skill.Damage + 카드의 기본 피해 +(info.Flat)
			  무기            무기 공격력 × 1%(WeaponRatio) · 스탯 피해(힘 · 민첩 · 지력 / 조율자는 신앙심 2%) — 캐릭터에 붙은 영구 몫
			  가하는 피해량   상태 보정값 [가하는 피해량] 하나하나(조율자는 직업 자체 출처만) · 카드·보스전 칸이 주는 info.Bonus · 카드의 대상별 BeforeHit 보정 · 파상풍 0.85^n
			  스킬 피해 증가  스킬 효과가 정하는 것: Before 가 돌려준 배율 − 1(소모 스택당 +N% …) · 대상별 TargetBonus(낙인·화상 스택당 …)
			  공식 밖 곱연산  QTE 등급 multiplier · info.Mult(카드 "기본 피해량 60% 감소"·무료 스킬·적응형 패치) · 디버그 배율
		]]
		local buffs = BattleStatus.DealtTerms(ally.Status, if faithOnly then FAITH_ONLY_SOURCES else nil, nil, attr)
		table.insert(buffs, info.Bonus)
		-- 판 위 장판: 내가 선 칸의 [가하는 피해량]
		table.insert(buffs, zoneSum(state, ally.Id, "Dealt", attr))
		table.insert(buffs, BattleStatus.TetanusTerm(ally.Status))
		local outside = multiplier * math.max(0, info.Mult)
		if state.Debug and state.Debug.AllyDamageScale then
			outside *= state.Debug.AllyDamageScale
		end
		local critChance = CRIT_BASE + BattleStatus.Total(ally.Status, "CritChance") + info.Crit + (stats.Luck or 0) * 0.007
		local critDamage = BattleStatus.Total(ally.Status, "CritDamage") + info.CritDamage + (stats.Luck or 0) * 0.012
		if critChance > 1 then
			critDamage += critChance - 1
			critChance = 1
		end
		--[[
			모션마다 `base`만큼 **따로** 입힌다(요청: "모션마다 따로 대미지") —
			앞뒤관통의 "9 × 2(합 18)"처럼, `skill.Damage`는 모션 하나의 몫이다.
			같은 대상이 두 모션에 다 걸리면 두 번 맞는다(앞 모션에 쓰러졌으면 건너뛴다).
		]]
		-- 다단히트(2026-11-06 사용자): 타 하나하나가 독립 타격 — 타마다 공식 전체와 치명타를 따로 받는다. 타 하나의 skill_base 는
		-- HitDamage 에 적은 그 타의 피해다(BattleSkills.HitShares). 모션 여러 개가 같은 대상을 때려도 나누지 않는다(모션마다 따로).
		-- 치명타도 타마다 따로 굴리고 Hit 훅도 타마다 쏜다
		local shares = BattleSkills.HitShares(skill)
		local repeats = #shares
		-- 히트 앤 런: 이 스킬이 처음 닿는 순간 한 번 굴려 피하면 이 스킬의 모든 타격이 빗나간다(맞든 피하든 한 번으로 사라짐)
		local evaded: { [string]: boolean } = {}
		for index, aliveHits in motionHitUnits do
			local motionDamage = if stageHits then stageHits[math.min(index, #stageHits)] elseif skill.MotionDamage then skill.MotionDamage[math.min(index, #skill.MotionDamage)] else skill.Damage
			for _, target in aliveHits do
				if not target.Alive then
					continue
				end
				local sum, anyCrit = 0, false
				for hitIndex = 1, repeats do
					if not target.Alive then
						break
					end
					if target.Evade then
						local chance = target.Evade
						target.Evade = nil
						evaded[target.Id] = (if rng then rng() else nextRandom(state)) < chance
						pushLog(state, string.format("%s — 히트 앤 런: %s", target.Name, if evaded[target.Id] then "피했다" else "피하지 못했다"))
					end
					if evaded[target.Id] then
						continue
					end
					local hitInfo = { Target = target, Skill = skill, Bonus = 0, Attr = attr, IsSkill = true, Main = main }
					fire(state, "BeforeHit", hitInfo)
					-- 스킬이 대상마다 더하는 피해(낙인 스택당 등) — 스킬 피해 증가 칸. 카드의 대상별 보정(hitInfo.Bonus)은 가하는 피해량 칸
					local targetBonus = if effect and effect.TargetBonus then effect.TargetBonus(context, target) else 0
					local roll = if rng then rng() else nextRandom(state)
					local crit = roll < critChance
					if crit then
						crits += 1
						anyCrit = true
					end
					local hitBuffs = table.clone(buffs)
					table.insert(hitBuffs, hitInfo.Bonus)
					local amount = BattleStatus.Damage({
						Skill = (motionDamage + info.Flat) * shares[hitIndex],
						Weapon = weapon,
						Buffs = hitBuffs,
						Skills = { skillBonus - 1, targetBonus },
						Mult = outside,
						Crit = crit,
						CritDamage = critDamage,
					})
					-- [끌림] 적은 [중력] 든 공격자에게 받는 피해 +15% · [방어관통]은 이번 타격에만
					setHitMods(
						state,
						if BattleSkillEffects.HasPull(target.Status) and BattleStatus.Stack(ally.Status, ClassResources.GRAVITY) > 0 then BattleSkillEffects.PULL_TAKEN else 0,
						math.clamp(BattleStatus.Total(ally.Status, "Pierce"), 0, 1)
					)
					local dealt = damageUnit(state, target, amount, (skill.Element or "Physical") :: any, true, nil, attr)
					setHitMods(state, 0, 0)
					total += dealt
					sum += dealt
					hitCount += 1
					-- 맞으면 그로기가 찬다. 패리만큼은 아니지만 누적되면 스턴이 난다.
					GroggyGauge.AddFrom(target.Groggy, if BattleSkills.IsEnhanced(skill.Id) then "EnhancedHit" else "Hit")
					dealtBy[target.Id] = (dealtBy[target.Id] or 0) + dealt
					fire(state, "Hit", { Target = target, Damage = dealt, Crit = crit, Skill = skill, Attr = attr, IsSkill = true, Main = main })
					if effect and effect.EachHit then
						effect.EachHit(context, target, hitIndex, index)
					end
				end
				table.insert(eventHits[index], { Id = target.Id, Damage = sum, Crit = anyCrit, Evaded = evaded[target.Id] or nil })
			end
		end
		-- 여러 발이 연출 한 동작에 다 나가는 스킬(수렴): 대상마다 합치고 발마다의 피해는 Parts(그 발에 안 맞았으면 0)
		if skill.MotionDamage or (stageHits and #stageHits > 1) then
			local merged: { any } = {}
			local byId: { [string]: any } = {}
			for index, hits in eventHits do
				for _, hit in hits do
					local entry = byId[hit.Id]
					if not entry then
						entry = { Id = hit.Id, Damage = 0, Crit = false, Parts = table.create(#eventHits, 0) }
						byId[hit.Id] = entry
						table.insert(merged, entry)
					end
					entry.Damage += hit.Damage
					entry.Crit = entry.Crit or hit.Crit
					entry.Evaded = entry.Evaded or hit.Evaded
					entry.Parts[index] = hit.Damage
				end
			end
			eventHits = { merged }
		end
		pushLog(state, string.format("%s ×%.1f — %d명에게 %d 피해", skill.Name, multiplier, hitCount, total))
	else
		-- 피해가 없는 스킬(버프·자원)이다. 대상이 없어도 효과는 나간다.
		pushLog(state, skill.Name)
	end

	-- 속성 연계 표식 소모(꽃가루: 불 스킬에 맞으면 제거 + 화상 3). 스킬 하나의 타격이 다 끝난 뒤 한 번 — 다단히트도 모든 타격이 표식의 보정을 받는다
	if hitCount > 0 then
		consumeMarks(state, hitUnits, attr, ally)
	end

	-- 3) 피해 계산 후. 자원을 얻고 상태이상을 건다. (종베기처럼 최종 피해를 보는 효과가 있다)
	context.TotalDealt = total
	context.HitCount = hitCount
	if effect and effect.After then
		effect.After(context)
	end

	local kills = 0
	for _, target in hitUnits do
		if not target.Alive then
			kills += 1
		end
	end
	if not free then
		marionetteSkillUsed(state, ally, skill)
	end
	fire(state, "AfterSkill", { Skill = skill, Hits = eventHits, Kills = kills, Grade = grade, Crits = crits, Total = total, Attr = attr, IsSkill = true, Targets = hitUnits, Main = main, Free = free ~= nil, Counter = counter ~= nil })
	ally.Main = nil

	for _, list in eventHits do
		for _, hit in list do
			local unit = state.Units[hit.Id]
			hit.Killed = unit ~= nil and not unit.Alive
		end
	end
	local anyState: any = state
	local held = anyState.EventHold
	anyState.EventHold = nil
	pushEvent(state, {
		Kind = "Skill",
		Actor = ally.Id,
		SkillId = skill.Id,
		Grade = grade,
		Hits = eventHits,
	})
	for _, event in held or {} do
		pushEvent(state, event)
	end

	watchEnd(state, watch)
	refreshOutcome(state)
	if held then
		flushCounters(state)
	end
	return true, nil
end

--[[
	이 스킬 한 번의 스테미나. 직업 스킬 1·2·3번 10·15·20, 강화·연계 25, 가드·명상 0.
	스킬 표에 `Stamina` 가 있으면 그것. 카드가 `StaminaCost` 질의로 고친다(반올림).
	BaseStamina = 카드가 고치기 전 값(유닛 정보 화면도 쓴다).
]]
function GridBattle.BaseStamina(classId: any, skill: BattleSkills.Skill): number
	local base = (skill :: any).Stamina
	if base == nil then
		base = 0
		for index, candidate in BattleSkills.ForClass(classId) do
			if candidate.Id == skill.Id then
				base = ({ 10, 15, 20 })[index] or 20
			end
		end
		for _, candidate in BattleSkills.Upgrades() do
			if candidate.Id == skill.Id then
				base = 25
			end
		end
	end
	return base
end

function GridBattle.StaminaCost(state: State, skill: BattleSkills.Skill): number
	local base = GridBattle.BaseStamina(state.AllyClassId, skill)
	-- 단계마다 스테미나가 다른 스킬(퀘이사 붕괴 10/20/30 · 특이점 10/20/35). 붕괴는 차징을 시작할 때 0
	if skill.StageStamina then
		if skill.StartFree and BattleStatus.Stack(GridBattle.Ally(state).Status, skill.GrowResource or "") <= 0 then
			base = 0
		else
			base = skill.StageStamina[math.min(#skill.StageStamina, GridBattle.AllyGrowCount(state, skill) + 1)]
		end
	end
	-- 모든 스킬(StaminaCost) → 이 스킬만(<Id>StaminaCost, 궤도처럼 한 스킬을 보는 카드) 순서로 고친다
	local cost = query(state, "StaminaCost", base)
	cost = query(state, skill.Id .. "StaminaCost", cost)
	return math.max(0, math.floor(cost + 0.5))
end

--[[
	적을 아군 쪽으로 끌어당긴다(퀘이사 붕괴). 실제로 옮겨진 수를 돌려준다.

	x가 작을수록 중앙선에 가깝다(BattleArena 주석). 그래서 x를 1씩 줄이면 끌려온다.
]]
function GridBattle.PullEnemies(state: State, columns: number, ids: { [string]: boolean }?): number
	local moved = 0
	for _, enemy in GridBattle.AliveEnemies(state) do
		local cell = BattleGrid.CellOf(state.Grid, enemy.Id)
		if cell and cell.X > 1 and columns > 0 and (ids == nil or ids[enemy.Id]) then
			local goal = math.max(1, cell.X - columns)
			if BattleGrid.Move(state.Grid, enemy.Id, goal, cell.Y) then
				moved += 1
			end
		end
	end
	return moved
end

--=== 새 직업이 쓰는 엔진 기능 (2026-11-29 사양 4-7) ===--

local function cellFree(state: State, side: BattleGrid.Side, x: number, y: number): boolean
	return BattleGrid.InBounds(state.Grid, x, y)
		and BattleGrid.IsEnabled(state.Grid, side, x, y)
		and BattleGrid.Occupant(state.Grid, side, x, y) == nil
end

--[[
	판 위 장판 한 장을 깐다(사양 4-7 #1·#2). spec:
	  Id        장판 이름(같은 Id 를 다시 깔면 앞 것을 지운다 — 꽃밭이 한 장씩만 있게)
	  Side      "Ally"(아군 진형) | "Enemy"(적 진형)
	  Turns     남은 라운드 끝 수(EndTurn 마다 −1, 0 이면 사라짐). 준비 단계에 깔고 Turns=1 이면 그 라운드 끝(적 행동 뒤)에 사라진다
	  Dealt / Taken  위에 선 유닛의 [가하는 피해량] / [받는 피해량](비율 0.2 = +20%). Attr 가 있으면 그 속성 타격에만
	  X, Y      왼쪽 위 칸(생략하면 고른다) · W, H = 2, 2 가 기본
	  Cover     자리를 고를 때 "그 진형의 살아 있는 유닛을 한 명 이상 덮는 자리"를 먼저(플로리스트 Thymus 아군 · Cocculus 적)
	  Owner     깐 유닛 Id
	rng 를 안 주면 전투 난수(결정적)를 쓴다. 판에 2×2 가 들어갈 자리가 없으면 nil.
]]
function GridBattle.PlaceZone(
	state: State,
	spec: {
		Id: string,
		Side: BattleGrid.Side,
		Turns: number,
		Dealt: number?,
		Taken: number?,
		Attr: string?,
		X: number?,
		Y: number?,
		W: number?,
		H: number?,
		Cover: boolean?,
		Owner: string?,
	},
	rng: (() -> number)?
): Zone?
	local width, height = spec.W or 2, spec.H or 2
	local grid = state.Grid
	local x, y = spec.X, spec.Y
	if not (x and y) then
		local all: { { number } } = {}
		local covering: { { number } } = {}
		for cx = 1, grid.Width - width + 1 do
			for cy = 1, grid.Height - height + 1 do
				table.insert(all, { cx, cy })
				for _, unit in state.Units do
					local cell = BattleGrid.CellOf(grid, unit.Id)
					if
						unit.Alive
						and cell
						and cell.Side == spec.Side
						and cell.X >= cx
						and cell.X < cx + width
						and cell.Y >= cy
						and cell.Y < cy + height
					then
						table.insert(covering, { cx, cy })
						break
					end
				end
			end
		end
		local pool = if spec.Cover and #covering > 0 then covering else all
		if #pool == 0 then
			return nil
		end
		local roll = if rng then rng() else nextRandom(state)
		local pick = pool[math.min(#pool, math.floor(roll * #pool) + 1)]
		x, y = pick[1], pick[2]
	end
	local kept: { Zone } = {}
	for _, zone in state.Zones do
		if zone.Id ~= spec.Id then
			table.insert(kept, zone)
		end
	end
	local zone: Zone = {
		Id = spec.Id,
		Side = spec.Side,
		X = x :: number,
		Y = y :: number,
		W = width,
		H = height,
		Turns = math.max(1, math.floor(spec.Turns)),
		Dealt = spec.Dealt,
		Taken = spec.Taken,
		Attr = spec.Attr,
		Owner = spec.Owner,
	}
	table.insert(kept, zone)
	state.Zones = kept
	return zone
end

-- 장판을 지운다(Id 생략 = 전부). 지운 수
function GridBattle.RemoveZone(state: State, id: string?): number
	local kept: { Zone } = {}
	for _, zone in state.Zones do
		if id ~= nil and zone.Id ~= id then
			table.insert(kept, zone)
		end
	end
	local removed = #state.Zones - #kept
	state.Zones = kept
	return removed
end

-- 그 유닛이 선 칸의 장판 보정 합. field = "Dealt" | "Taken", attr = 타격 속성(UI·카드 조회용)
function GridBattle.ZoneMod(state: State, unitId: string, field: string, attr: string?): number
	return zoneSum(state, unitId, field, attr)
end

--[[
	소환 유닛을 세운다(퍼펫, 사양 4-7 #3). spec: Owner(소환한 유닛 Id) · Name · Health(= 최대 체력) · Power · ClassId(기본 "Summon") ·
	Near(그 유닛에 가장 가까운 빈 칸에 — 생략하면 Owner) · X, Y(자리를 정해 줄 때, 비어 있어야 함).
	아군 판의 빈 칸 하나를 차지한다. 빈 칸이 없으면 (nil, 까닭) — 소환 실패. 파티원이 아니다(allyUnits 에 안 든다): 예고 칸이면 맞고
	쓰러지면 사라지며, 전투가 끝나면 사라진다. 수 상한은 부르는 쪽이 `GridBattle.Summons` 로 센다.
]]
function GridBattle.Summon(
	state: State,
	spec: { Owner: string, Name: string, Health: number, Power: number?, ClassId: string?, Near: string?, X: number?, Y: number? }
): (Unit?, string?)
	if state.Outcome ~= "Ongoing" then
		return nil, "전투가 끝났습니다."
	end
	local grid = state.Grid
	local cx, cy = spec.X, spec.Y
	if cx and cy then
		if not cellFree(state, "Ally", cx, cy) then
			return nil, "그 칸이 비어 있지 않습니다."
		end
	else
		local near = BattleGrid.CellOf(grid, spec.Near or spec.Owner)
		local bestD = math.huge
		for x = 1, grid.Width do
			for y = 1, grid.Height do
				if cellFree(state, "Ally", x, y) then
					local d = if near then math.abs(x - near.X) + math.abs(y - near.Y) else 0
					if d < bestD then
						bestD, cx, cy = d, x, y
					end
				end
			end
		end
		if not (cx and cy) then
			return nil, "빈 칸이 없어 소환할 수 없다."
		end
	end
	local seq = (state.SummonSeq or 0) + 1
	state.SummonSeq = seq
	local id = "summon" .. seq
	local health = math.max(1, math.floor(spec.Health))
	local unit: Unit = {
		Id = id,
		Name = spec.Name,
		Side = "Ally",
		Health = health,
		MaxHealth = health,
		Power = spec.Power or 0,
		Groggy = GroggyGauge.New(),
		Taunt = 0,
		Status = BattleStatus.New(),
		Faith = 0,
		Stamina = 0,
		MaxStamina = 0,
		SkillIndex = 1,
		Alive = true,
		Cooldowns = {},
		ClassId = spec.ClassId or "Summon",
		Stats = {},
		Summon = true,
		Owner = spec.Owner,
	}
	state.Units[id] = unit
	BattleGrid.Place(grid, id, "Ally", cx :: number, cy :: number)
	pushLog(state, string.format("%s 소환", spec.Name))
	return unit, nil
end

-- 살아 있는 소환 유닛(ownerId 를 주면 그 유닛이 소환한 것만), Id 순
function GridBattle.Summons(state: State, ownerId: string?): { Unit }
	local list: { Unit } = {}
	for _, unit in summonUnits(state) do
		if ownerId == nil or unit.Owner == ownerId then
			table.insert(list, unit)
		end
	end
	return list
end

-- [공격 대상이 되지 않음]을 켜고 끈다(퍼펫티어). 규칙은 targetableAllies 주석
function GridBattle.SetUntargetable(state: State, id: string, on: boolean)
	local unit = state.Units[id]
	if unit then
		unit.Untargetable = if on then true else nil
	end
end

--[[
	끌어오기·밀기의 방향(사양 4-7 #5): anchor 에서 본 target 이 위·아래·앞·뒤 중 어느 쪽으로 더 먼가 —
	|dx| 와 |dy| 중 큰 쪽, 같으면 위·아래(y) 먼저. 돌려주는 값: (세로 축인가, 그 축의 부호 ±1). 같은 칸이면 nil.
]]
local function pullAxis(target: BattleGrid.Cell, anchor: BattleGrid.Cell): (boolean?, number?)
	local dx, dy = target.X - anchor.X, target.Y - anchor.Y
	if dx == 0 and dy == 0 then
		return nil, nil
	end
	local vertical = math.abs(dy) >= math.abs(dx)
	return vertical, if vertical then (if dy > 0 then 1 else -1) else (if dx > 0 then 1 else -1)
end

--[[
	끌어오기(배우 선택, 사양 4-7 #5): target 을 anchor 곁으로 끌어온다. 두 유닛은 같은 진형이어야 한다.
	target 이 anchor 의 위·아래·앞·뒤 중 더 먼 쪽 축을 고르고, anchor 에 그 방향으로 붙은 칸으로 옮긴다.
	그 칸이 차 있으면 그 방향 쪽 빈 칸 중 anchor 에 가장 가까운 칸(지금보다 가까워질 때만) — 빈 칸이 없으면 옮기지 않는다.
	자신을 지목하면 이동 없음. 돌려주는 값: 옮겼는가.
]]
function GridBattle.PullUnit(state: State, targetId: string, anchorId: string): boolean
	local grid = state.Grid
	local target, anchor = BattleGrid.CellOf(grid, targetId), BattleGrid.CellOf(grid, anchorId)
	if targetId == anchorId or not target or not anchor or target.Side ~= anchor.Side then
		return false
	end
	local vertical, sign = pullAxis(target, anchor)
	if vertical == nil or sign == nil then
		return false
	end
	local side = target.Side
	local gx, gy = anchor.X, anchor.Y
	if vertical then
		gy += sign
	else
		gx += sign
	end
	if gx == target.X and gy == target.Y then
		return false -- 이미 붙어 있다
	end
	local goalX, goalY = gx, gy
	if not cellFree(state, side, gx, gy) then
		local currentD = math.abs(target.X - anchor.X) + math.abs(target.Y - anchor.Y)
		local bestD, bestFar = math.huge, math.huge
		goalX, goalY = -1, -1
		for x = 1, grid.Width do
			for y = 1, grid.Height do
				local onSide = if vertical then (y - anchor.Y) * sign > 0 else (x - anchor.X) * sign > 0
				if onSide and cellFree(state, side, x, y) then
					local d = math.abs(x - anchor.X) + math.abs(y - anchor.Y)
					local far = math.abs(x - target.X) + math.abs(y - target.Y)
					if d < bestD or (d == bestD and far < bestFar) then
						bestD, bestFar, goalX, goalY = d, far, x, y
					end
				end
			end
		end
		if goalX < 0 or bestD >= currentD then
			return false
		end
	end
	return (BattleGrid.Move(grid, targetId, goalX, goalY))
end

--[[
	밀기: target 을 anchor 에서 먼 쪽(끌어오기와 같은 축 규칙)으로 최대 steps 칸(기본 1) 민다. 막힌 칸·차 있는 칸·판 끝에서 멈춘다.
	옮긴 칸 수를 돌려준다. 여러 칸 유닛(보스 부위)은 안 밀린다.
]]
function GridBattle.PushUnit(state: State, targetId: string, anchorId: string, steps: number?): number
	local grid = state.Grid
	local target, anchor = BattleGrid.CellOf(grid, targetId), BattleGrid.CellOf(grid, anchorId)
	if targetId == anchorId or not target or not anchor or target.Side ~= anchor.Side then
		return 0
	end
	local vertical, sign = pullAxis(target, anchor)
	if vertical == nil or sign == nil then
		return 0
	end
	local moved = 0
	local x, y = target.X, target.Y
	for _ = 1, math.max(0, math.floor(steps or 1)) do
		local nx, ny = if vertical then x else x + sign, if vertical then y + sign else y
		if not cellFree(state, target.Side, nx, ny) or not BattleGrid.Move(grid, targetId, nx, ny) then
			break
		end
		x, y = nx, ny
		moved += 1
	end
	return moved
end

--[[
	옥죄임이 적을 끌어오는 규칙(사양 4-7 #6): 같은 행에서 적 판 앞열(x=1) 쪽으로, 빈 칸이 이어지는 만큼 당긴다.
	보스(부위)·칼리스토·여러 칸 적은 안 끌린다. 당긴 칸 수를 돌려준다.
]]
function GridBattle.PullToFront(state: State, enemyId: string): number
	local unit = state.Units[enemyId]
	local cell = BattleGrid.CellOf(state.Grid, enemyId)
	if not unit or not unit.Alive or unit.Side ~= "Enemy" or not cell or unit.Part or callistoOf(state, unit) then
		return 0
	end
	local x = cell.X
	while x > 1 and cellFree(state, cell.Side, x - 1, cell.Y) do
		x -= 1
	end
	if x < cell.X and BattleGrid.Move(state.Grid, enemyId, x, cell.Y) then
		return cell.X - x
	end
	return 0
end

--[[
	[끌림](퀘이사) 이동: 적 enemyId 를 아군 anchorId 가 선 행 쪽으로 한 칸, 이미 같은 행이거나 막혀 있으면 중앙선 쪽으로 한 칸(빈 칸일 때만).
	보스·칼리스토·여러 칸 적·[묶임]은 안 끌린다. 옮겼는가.
]]
function GridBattle.PullTowardAlly(state: State, enemyId: string, anchorId: string): boolean
	local unit = state.Units[enemyId]
	local from, anchor = BattleGrid.CellOf(state.Grid, enemyId), BattleGrid.CellOf(state.Grid, anchorId)
	if not unit or not unit.Alive or unit.Side ~= "Enemy" or not from or not anchor or unit.Part or callistoOf(state, unit) then
		return false
	end
	if BattleStatus.Stack(unit.Status, ClassResources.BIND) > 0 then
		return false
	end
	if anchor.Y ~= from.Y then
		local y = from.Y + (if anchor.Y > from.Y then 1 else -1)
		if cellFree(state, "Enemy", from.X, y) and BattleGrid.Move(state.Grid, enemyId, from.X, y) then
			return true
		end
	end
	if from.X > 1 and cellFree(state, "Enemy", from.X - 1, from.Y) then
		return (BattleGrid.Move(state.Grid, enemyId, from.X - 1, from.Y))
	end
	return false
end

--=== 파티 전투 (2026-11-08) ===--
--[[
	파티 전투의 준비/실행 API. 사양: 파티전투_사양.md. QTE 가 없다(사용자 확정) —
	아군 행동 등급은 늘 Success(×1.2), 적 행동은 예고 칸에 선 유닛만 맞고 등급은 Fail(×1.0), 방어를 고른 유닛은 Partial(×0.5).

	한 턴: EnemyPlan(예고) → [준비] PlaceUnit · SetUnitSkill · SetHoming → BeginTurn → ResolveUnitSkill(순서대로) →
	       ResolveEnemyPhase → EndTurn. 솔로(유닛 하나)는 이 API 없이 예전 ResolveSkill/ResolveDodge 로도 그대로 돈다.
]]

--[[
	카드 전투 2판(2026-12-18). 사양: 회사/카드전투_사양.md
	사용자: "개별적으로 카드 부여를 하는 전투를 하고, 카드 슬롯을 써서 턴당 두번까지 카드 리롤을 돌릴 수 있게 하자. … 종류 리롤이랑 등급 리롤 …
	  특수 스킬 카드는 플레티넘 고정에, 종류 리롤을 돌려도 리롤에 휘말리지 않도록. 카드 킵 기능을 만들고, 턴이 지나면 모든 카드가 다시 뽑히게
	  하자.(특수 스킬 카드(강화 3스킬 등은 턴이 지나도 남아있게)) 카드 킵은 카드 두개까지"
	· 패는 유닛마다 HAND_PER_UNIT 장. 매 턴 다시 뽑는다 — 킵한 카드(파티 전체 KEEP_MAX 장, 그 유닛 장수에 든다)와 특수 카드만 남는다.
	  한 장 = 직업 스킬 칸 1·2·3(3:2:2, 재사용 대기 중인 칸은 빼고) → 등급 동·은·금(3:2:1).
	· 리롤: 행동 칸 하나, 턴당 REROLL_MAX 번. 킵·특수 카드를 뺀 파티의 남은 카드 전부. Kind = 스킬만, Grade = 등급만 다시.
	  리롤하면 그 전에 넣은 칸은 확정(Locked), 되돌리기 기록도 비운다 — 결과를 미리 보고 무르지 못하게.
	· 특수 카드(서브클래스·강화·연계·풀기): 등급 Platinum 고정, 쓸 수 있는 동안 쓸 때까지 남는다. 합치기·리롤·킵 대상이 아니다.
	· 한 유닛 패에서 같은 칸·같은 등급이 나란히 붙으면 언제든 한 등급 위로(금이 끝). 옮기기는 같은 유닛 패 안에서만, 칸을 안 쓴다.
	· 행동 칸 ACTION_SLOTS(사용자 C1 "항상 4칸"). 넣은 순서 = 행동 순서(C7).
	· 가드·호흡(C5): 유닛마다 켜고 끈다(state.Stances). 칸은 안 쓰지만 그 턴엔 그 유닛 카드를 못 낸다. 턴이 시작하면 카드보다 먼저 자세를 잡는다.
	· 등급 효과(C4): 그 카드의 피해와 버프·디버프·보호막·도트·회복 수치 × GRADE_MULT(BattleStatus.Scale 주석).
]]
GridBattle.HAND_PER_UNIT = 3
GridBattle.KEEP_MAX = 2
GridBattle.REROLL_MAX = 2
GridBattle.SKILL_WEIGHTS = { 3, 2, 2 } -- 직업 스킬 칸 1·2·3(넷째 칸부터는 마지막 값)
GridBattle.GRADE_WEIGHTS = { { "Bronze", 3 }, { "Silver", 2 }, { "Gold", 1 } }
-- Platinum = 특수 스킬 카드. 그 스킬 수치 그대로(×1) — 1판에서 강화 스킬을 칸에 넣던 때와 같은 세기
GridBattle.GRADE_MULT = { Bronze = 0.75, Silver = 1.0, Gold = 1.35, Platinum = 1.0 } :: { [string]: number }
GridBattle.ACTION_SLOTS = 4
-- 칸을 쓰지 않는 자세 스킬
local STANCE_SKILLS: { [string]: boolean } = { Guard = true, Meditate = true }
local GRADE_NEXT: { [string]: string } = { Bronze = "Silver", Silver = "Gold" }

-- 가중치 표에서 하나(무게 합에 rng 한 번)
local function weighted(weights: { number }, roll: number): number
	local total = 0
	for _, w in weights do
		total += w
	end
	local at = roll * total
	for index, w in weights do
		at -= w
		if at < 0 then
			return index
		end
	end
	return #weights
end

-- 직업 스킬 n 개 중 칸 번호 하나. ready[i] = false 인 칸(재사용 대기)은 안 나온다(다 대기면 원래 비율로)
local function drawSlot(rng: () -> number, n: number, ready: { boolean }?): number
	local weights, total = {}, 0
	for i = 1, n do
		weights[i] = if ready and not ready[i] then 0 else GridBattle.SKILL_WEIGHTS[math.min(i, #GridBattle.SKILL_WEIGHTS)]
		total += weights[i]
	end
	return if total > 0 then weighted(weights, rng()) else drawSlot(rng, n)
end

local function drawGrade(rng: () -> number): string
	local weights = {}
	for i, entry in GridBattle.GRADE_WEIGHTS do
		weights[i] = entry[2]
	end
	return GridBattle.GRADE_WEIGHTS[weighted(weights, rng())][1]
end

-- 카드 한 장: 직업 스킬 n 개 중 칸 번호, 등급
function GridBattle.DrawCard(rng: () -> number, n: number, ready: { boolean }?): (number, string)
	local slot = drawSlot(rng, n, ready)
	return slot, drawGrade(rng)
end

-- 카드를 내는 파티원(살아 있는 아군, 쌍둥이·소환 빼고)
local function cardUnits(state: State): { Unit }
	local list = {}
	for _, unit in allyUnits(state) do
		if #BattleSkills.ForClass(unit.ClassId :: any) > 0 then
			table.insert(list, unit)
		end
	end
	return list
end

-- 행동 칸 수(사용자 C1: 항상 4칸)
function GridBattle.ActionMax(_state: State): number
	return GridBattle.ACTION_SLOTS
end

-- 카드의 스킬: 그 유닛의 지금 목록에서 그 칸(청의 검사 [집중력]처럼 같은 자리에서 바뀐 스킬까지), 특수 카드는 그 스킬. 유닛이 없으면 nil
local function cardSkill(state: State, card: { Unit: string?, Slot: number?, SkillId: string? }): BattleSkills.Skill?
	if not (card.Unit and state.Units[card.Unit]) then
		return nil
	end
	if card.Slot then
		return (withUnit(state, card.Unit, GridBattle.SkillList, state) :: any)[card.Slot]
	end
	return if card.SkillId then BattleSkills.ById(card.SkillId) else nil
end

-- 패가 바뀌었다(화면 연출용 표지)
local function cardEvent(state: State, kind: string)
	state.CardEvent = { Serial = state.CardEvent.Serial + 1, Kind = kind }
end

-- 나란히 붙은 같은 유닛·같은 칸·같은 등급을 합친다(왼쪽부터, 합친 카드가 또 이웃과 맞으면 이어서). 특수 카드는 Slot 이 없어 안 합친다
function GridBattle.SettleHand(state: State)
	local hand = state.Hand
	for _, card in hand do
		card.From = nil -- 이번에 합쳐진 것만 적는다
	end
	local i = 1
	while i < #hand do
		local left, right = hand[i], hand[i + 1]
		local up = GRADE_NEXT[left.Grade]
		if up and left.Slot and left.Unit == right.Unit and left.Slot == right.Slot and left.Grade == right.Grade then
			state.CardSeq += 1
			local from = left.From or { left.Key }
			for _, key in right.From or { right.Key } do
				table.insert(from, key)
			end
			hand[i] = { Key = state.CardSeq, Unit = left.Unit, Slot = left.Slot, Grade = up, Keep = left.Keep or right.Keep, From = from }
			table.remove(hand, i + 1)
			i = math.max(1, i - 1)
		else
			i += 1
		end
	end
end

-- 지금 쓸 수 있는 특수 스킬(직업 스킬 칸 밖, 가드·호흡 빼고, 재사용 대기 끝난 것)
local function specialSkills(state: State, unit: Unit): { string }
	local count, out = #BattleSkills.ForClass(unit.ClassId :: any), {}
	for index, skill in GridBattle.UnitSkillList(state, unit.Id) do
		if index > count and not STANCE_SKILLS[skill.Id] and (unit.Cooldowns[skill.Id] or 0) <= 0 then
			table.insert(out, skill.Id)
		end
	end
	return out
end

-- 그 유닛 직업 스킬 칸마다 재사용 대기가 끝났나
local function readySlots(state: State, unit: Unit): { boolean }
	local ready = {}
	local list = GridBattle.UnitSkillList(state, unit.Id)
	for i = 1, #BattleSkills.ForClass(unit.ClassId :: any) do
		ready[i] = (unit.Cooldowns[list[i].Id] or 0) <= 0
	end
	return ready
end

-- 새 턴의 패: 유닛마다 킵한 카드 + 새 카드로 HAND_PER_UNIT 장, 그 뒤에 특수 카드. 행동 칸을 비운다(EnemyPlan 이 매 턴 부른다)
function GridBattle.DrawHands(state: State, rng: () -> number)
	if not state.Draw or state.HandTurn == state.Turn then
		return
	end
	local old = state.Hand
	local hand: { Card } = {}
	local merged: { [number]: { number } } = {}
	for _, unit in cardUnits(state) do
		-- 한 유닛씩 채운다: 뽑다가 합쳐지면 그만큼 더 뽑는다
		local mine: { Card } = {}
		local specials: { [string]: Card } = {}
		for _, card in old do
			if card.Unit == unit.Id then
				if card.Keep then
					table.insert(mine, card)
				elseif card.SkillId then
					specials[card.SkillId] = card
				end
			end
		end
		local count, ready = #BattleSkills.ForClass(unit.ClassId :: any), readySlots(state, unit)
		state.Hand = mine
		while #mine < GridBattle.HAND_PER_UNIT do
			local slot, grade = GridBattle.DrawCard(rng, count, ready)
			state.CardSeq += 1
			table.insert(mine, { Key = state.CardSeq, Unit = unit.Id, Slot = slot, Grade = grade })
			GridBattle.SettleHand(state)
			for _, card in mine do
				if card.From then
					merged[card.Key] = card.From
				end
			end
		end
		for _, skillId in specialSkills(state, unit) do
			local card = specials[skillId]
			if not card then
				state.CardSeq += 1
				card = { Key = state.CardSeq, Unit = unit.Id, SkillId = skillId, Grade = "Platinum" }
			end
			table.insert(mine, card)
		end
		table.move(mine, 1, #mine, #hand + 1, hand)
	end
	for _, card in hand do
		card.From = merged[card.Key]
	end
	state.Hand = hand
	state.Actions, state.Undo, state.Stances, state.HandTurn = {}, {}, {}, state.Turn
	state.StepUsed, state.StepTrade, state.StepLog, state.StepWalked = 0, 0, {}, {}
	cardEvent(state, "Draw")
end

local function rerollsUsed(state: State): number
	local used = 0
	for _, action in state.Actions do
		used += if action.Kind == "Reroll" then 1 else 0
	end
	return used
end

-- 화면용: 패·행동 칸(카드마다 지금 스킬 Id)
local function cardsView(state: State): any
	local hand = {}
	for _, card in state.Hand do
		local skill = cardSkill(state, card)
		table.insert(hand, { Key = card.Key, Unit = card.Unit, Slot = card.Slot, Grade = card.Grade, SkillId = skill and skill.Id, Keep = card.Keep, From = card.From })
	end
	local actions = {}
	for _, action in state.Actions do
		local skill = cardSkill(state, action)
		table.insert(actions, {
			Kind = action.Kind,
			Unit = action.Unit,
			Slot = action.Slot,
			Grade = action.Grade,
			Key = action.Key,
			SkillId = action.SkillId or (skill and skill.Id),
			What = action.What,
			Locked = action.Locked,
		})
	end
	return {
		Hand = hand,
		HandMax = GridBattle.HAND_PER_UNIT,
		KeepMax = GridBattle.KEEP_MAX,
		RerollMax = GridBattle.REROLL_MAX + (state.StepTrade or 0),
		RerollLeft = GridBattle.REROLL_MAX + (state.StepTrade or 0) - rerollsUsed(state),
		CanUndo = #state.Undo > 0,
		Serial = state.CardEvent.Serial,
		Last = state.CardEvent.Kind,
		Actions = actions,
		ActionMax = GridBattle.ActionMax(state),
		GradeMult = table.clone(GridBattle.GRADE_MULT),
		-- 유닛 Id → 이번 턴 자세(Guard/Meditate). 칸을 쓰지 않는다
		Stances = table.clone(state.Stances),
	}
end
GridBattle.CardsView = cardsView

-- 그 유닛이 쓸 수 있는 스킬 목록(SkillList 와 같은 기준)
function GridBattle.UnitSkillList(state: State, id: string): { BattleSkills.Skill }
	return withUnit(state, id, GridBattle.SkillList, state) :: any
end

-- 행동 순서(살아 있는 아군 Id): 행(y) 위 → 아래, 같은 행에선 열(x) 큰 쪽(화면 왼쪽) → 작은 쪽
function GridBattle.ActionOrder(state: State): { string }
	local entries: { { Id: string, X: number, Y: number } } = {}
	for _, unit in allyUnits(state) do
		local cell = BattleGrid.CellOf(state.Grid, unit.Id)
		if cell then
			table.insert(entries, { Id = unit.Id, X = cell.X, Y = cell.Y })
		end
	end
	local ids: { string } = {}
	for _, entry in PartyDefinitions.ActionOrder(entries) do
		table.insert(ids, entry.Id)
	end
	return ids
end

local function prepareError(state: State): string?
	if state.Outcome ~= "Ongoing" then
		return "전투가 끝났습니다."
	end
	if state.Round.Phase ~= "Prepare" then
		return "턴이 시작되어 지금은 바꿀 수 없습니다."
	end
	return nil
end

local function partyAlly(state: State, id: string): Unit?
	local unit = state.Units[id]
	if unit and unit.Side == "Ally" and not unit.Twin and unit.Alive then
		return unit
	end
	return nil
end

--[[
	유닛을 칸에 놓는다(준비 단계). 빈 칸이면 옮기기(MoveAlly — BattleGrid.Move), 같은 편 유닛이 있으면 자리 바꾸기.
	막힌 칸·적 쪽(알코르 쌍둥이 등)·격자 밖은 거절. 그로기·묶임·검수 잠금인 유닛은 못 움직인다(MoveAlly 와 같은 규칙).
	카드 전투는 발걸음을 쓴다(StepUnit). push = 겹쳤을 때 비켜설 유닛과 그 칸.
]]
function GridBattle.PlaceUnit(state: State, id: string, x: number, y: number, push: { Who: string, X: number, Y: number }?): (boolean, string?)
	local err = prepareError(state)
	if err then
		return false, err
	end
	local unit = partyAlly(state, id)
	if not unit then
		return false, "그런 아군이 없습니다."
	end
	local grid = state.Grid
	if not BattleGrid.InBounds(grid, x, y) then
		return false, "격자 밖입니다."
	end
	if not BattleGrid.IsEnabled(grid, "Ally", x, y) then
		for _, pool in state.MudPools or {} do
			if pool.X == x and pool.Y == y then
				return false, string.format("진흙 웅덩이로 막힌 칸입니다. %d턴 뒤에 열립니다.", pool.Turns)
			end
		end
		return false, "이 전투에서 막혀 있는 칸입니다."
	end
	local from = BattleGrid.CellOf(grid, id)
	if not from then
		return false, "격자에 없습니다."
	end
	if from.X == x and from.Y == y then
		return true, nil
	end
	if state.Draw then
		return GridBattle.StepUnit(state, id, x, y, push)
	end
	local occupantId = BattleGrid.Occupant(grid, "Ally", x, y)
	if occupantId == nil then
		-- 거절 이유(막힌 칸·[진흙] …)까지 돌려준다 — `:: any` 로 감싸면 첫 값만 남는다
		local moved, reason = withUnit(state, id, GridBattle.MoveAlly, state, x, y)
		return moved :: boolean, reason :: string?
	end
	local other = partyAlly(state, occupantId)
	if not other then
		return false, "그 칸에는 놓을 수 없습니다."
	end
	for _, who in { id, occupantId } do
		local blocked = withUnit(state, who, moveBlocked, state) :: string?
		if not blocked then
			local goal = if who == id then { x, y } else { from.X, from.Y }
			blocked = mudStep(state.Units[who], goal[1], goal[2])
		end
		if blocked then
			return false, string.format("%s: %s", state.Units[who].Name, blocked)
		end
	end
	-- 자리 바꾸기: 둘 다 BattleGrid.Place 로 옮긴다(먼저 한 유닛을 비워 자리를 만든다)
	BattleGrid.Remove(grid, id)
	BattleGrid.Place(grid, occupantId, "Ally", from.X, from.Y)
	BattleGrid.Place(grid, id, "Ally", x, y)
	withUnit(state, id, afterMove, state, from.X, from.Y, x, y)
	withUnit(state, occupantId, afterMove, state, x, y, from.X, from.Y)
	return true, nil
end

--=== 발걸음 (2026-12-27 사용자, 회사/발걸음_사양.md) ===--
--[[
	카드 전투의 이동: 파티가 턴마다 발걸음 STEPS 개를 나눠 쓴다. 한 칸에 하나(상하좌우, 아군이 선 칸은 지나갈 수 있다). 첫 턴 배치는 공짜.
	  겹침   아군이 선 칸으로 들어가면 둘 중 하나가 옆 칸으로 한 칸 비켜선다(push — 누가 어디로인지는 고른 대로). 비켜서는 칸은 공짜.
	  묶임   그 유닛이 움직이는 칸마다 발걸음이 두 배(비켜설 때는 하나)
	  직업   청의 검사: 턴마다 첫 한 칸 공짜 · 전쟁광: 겹친 아군을 두 칸까지 민다 · 월 필그림: EnemyVictims
	무르기는 카드 되돌리기와 따로 쌓인다. 칸과 함께 그 유닛의 상태도 옮기기 전으로 되돌린다(움직이면 끊기는 차징 등).
]]
GridBattle.STEPS = 3
GridBattle.STEP_TRADE = 2 -- 리롤 한 번 값
GridBattle.PLANTED = 0.2 -- 버티고 선 자세: 안 움직인 유닛의 [가하는 피해량]
GridBattle.FOE_DAMAGE = 1.3 -- 카드 전투에서 적 공격이 주는 피해
GridBattle.CRACK_HURT = 0.15 -- 갈라진 땅: 최대 체력 비율

local function isBound(unit: Unit): boolean
	return BattleStatus.Stack(unit.Status, ClassResources.BIND) > 0
end

function GridBattle.StepsLeft(state: State): number
	return GridBattle.STEPS - (state.StepUsed or 0)
end

-- 그 유닛이 칸마다 가는 데 드는 발걸음 { ["x,y"] = 수 }. 못 가는 칸은 없다. 아군이 선 칸은 값이 있다(들어가면 겹친다)
function GridBattle.StepReach(state: State, id: string): { [string]: number }
	local grid, unit = state.Grid, state.Units[id]
	local from = BattleGrid.CellOf(grid, id)
	local out: { [string]: number } = {}
	if not from or withUnit(state, id, moveBlocked, state) then
		return out
	end
	local each = if isBound(unit) then 2 else 1
	local gift = if unit.ClassId == "AzureBlade" and ((state.StepWalked or {})[id] or 0) == 0 then 1 else 0
	local seen = { [from.X .. "," .. from.Y] = true }
	local queue = { { from.X, from.Y, 0 } }
	local at = 1
	while queue[at] do
		local x, y, far = queue[at][1], queue[at][2], queue[at][3] + 1
		at += 1
		for _, d in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
			local nx, ny = x + d[1], y + d[2]
			local key = nx .. "," .. ny
			if not seen[key] and BattleGrid.IsEnabled(grid, "Ally", nx, ny) then
				seen[key] = true
				local who = BattleGrid.Occupant(grid, "Ally", nx, ny)
				if who == nil or partyAlly(state, who) then
					table.insert(queue, { nx, ny, far })
					if not mudStep(unit, nx, ny) then
						out[key] = if state.Turn == 1 then 0 else math.max(0, far - gift) * each
					end
				end
			end
		end
	end
	return out
end

-- 자료 표를 통째로 베낀다. 유닛·전투 상태를 가리키는 값은 그대로 둔다
local function copyData(value: any, memo: { [any]: any }): any
	if type(value) ~= "table" or value.Health ~= nil or value.Units ~= nil then
		return value
	end
	if memo[value] then
		return memo[value]
	end
	local out = {}
	memo[value] = out
	for k, v in value do
		out[k] = copyData(v, memo)
	end
	return out
end

-- 지금 그 유닛의 상태를 떠 두고, 되돌리는 함수를 준다
local function keepUnit(state: State, id: string): () -> ()
	local unit = state.Units[id]
	local memo = {}
	local status, health, stamina, taunt = copyData(unit.Status, memo), unit.Health, unit.Stamina, unit.Taunt
	local moved, runtime, mems = false, nil :: any, {}
	withUnit(state, id, function()
		moved, runtime = state.Moved, state.Runtime
		for index, card in if runtime then runtime.Cards else {} do
			mems[index] = copyData(card.Mem, memo)
		end
	end)
	return function()
		local live: any = unit.Status
		table.clear(live)
		for k, v in status do
			live[k] = v
		end
		unit.Health, unit.Stamina, unit.Taunt = health, stamina, taunt
		for index, mem in mems do
			runtime.Cards[index].Mem = mem
		end
		withUnit(state, id, function()
			state.Moved = moved
		end)
	end
end

function GridBattle.StepUnit(state: State, id: string, x: number, y: number, push: { Who: string, X: number, Y: number }?): (boolean, string?)
	local grid, unit = state.Grid, state.Units[id]
	local from = BattleGrid.CellOf(grid, id) :: BattleGrid.Cell
	local blocked = withUnit(state, id, moveBlocked, state) :: string?
	if blocked then
		return false, blocked
	end
	local cost = GridBattle.StepReach(state, id)[x .. "," .. y]
	if not cost then
		return false, mudStep(unit, x, y) or "그 칸으로 가는 길이 없습니다."
	end
	local goals: { [string]: { number } } = { [id] = { x, y } }
	local occupantId = BattleGrid.Occupant(grid, "Ally", x, y)
	if occupantId then
		local other = partyAlly(state, occupantId)
		if not other then
			return false, "그 칸에는 놓을 수 없습니다."
		end
		local who = if push then push.Who else occupantId
		if who ~= id and who ~= occupantId then
			return false, "겹친 두 유닛 가운데 하나만 비켜설 수 있습니다."
		end
		local gx, gy = if push then push.X else from.X, if push then push.Y else from.Y
		local dx, dy = gx - x, gy - y
		local far = math.abs(dx) + math.abs(dy)
		if push or state.Turn > 1 then -- 첫 턴의 맞바꾸기는 거리와 상관없다
			local reach = if who == occupantId and unit.ClassId == "Berserker" then 2 else 1
			if (dx ~= 0 and dy ~= 0) or far < 1 or far > reach then
				return false, string.format("비켜설 칸은 상하좌우 %d칸 안이어야 합니다.", reach)
			end
			for k = 1, far do
				local cx, cy = x + math.sign(dx) * k, y + math.sign(dy) * k
				local there = BattleGrid.Occupant(grid, "Ally", cx, cy)
				if not BattleGrid.IsEnabled(grid, "Ally", cx, cy) or (there ~= nil and there ~= id) then
					return false, "비켜설 칸이 막혀 있습니다."
				end
			end
		end
		if who == id then
			if gx == from.X and gy == from.Y then
				return false, "제자리입니다."
			end
			local mud = mudStep(unit, gx, gy)
			if mud then
				return false, mud
			end
		else
			-- 그로기인 아군도 밀어서 구할 수 있다. 실에 묶였거나 검수로 잠긴 유닛은 안 된다
			local stuck = withUnit(state, who, moveBlocked, state) :: string?
			if stuck and not GroggyGauge.IsStunned(other.Groggy) then
				return false, string.format("%s: %s", other.Name, stuck)
			end
			cost += if isBound(other) and state.Turn > 1 then 1 else 0
		end
		goals[who] = { gx, gy }
	end
	if cost > GridBattle.StepsLeft(state) then
		return false, string.format("발걸음이 모자랍니다. %d개가 들고 %d개 남았습니다.", cost, GridBattle.StepsLeft(state))
	end
	local entry = { Id = id, Cost = cost, Back = {} }
	for who, goal in goals do
		local cell = BattleGrid.CellOf(grid, who) :: BattleGrid.Cell
		if cell.X ~= goal[1] or cell.Y ~= goal[2] then
			table.insert(entry.Back, { Id = who, X = cell.X, Y = cell.Y, Restore = keepUnit(state, who) })
		end
	end
	for _, back in entry.Back do
		BattleGrid.Remove(grid, back.Id)
	end
	for _, back in entry.Back do
		BattleGrid.Place(grid, back.Id, "Ally", goals[back.Id][1], goals[back.Id][2])
	end
	for _, back in entry.Back do
		withUnit(state, back.Id, afterMove, state, back.X, back.Y, goals[back.Id][1], goals[back.Id][2])
	end
	state.StepUsed = (state.StepUsed or 0) + cost
	local walked, log = state.StepWalked or {}, state.StepLog or {}
	state.StepWalked, state.StepLog = walked, log
	walked[id] = (walked[id] or 0) + 1
	table.insert(log, entry)
	return true, nil
end

-- 남은 발걸음 STEP_TRADE 개를 리롤 한 번으로
function GridBattle.TradeSteps(state: State): (boolean, string?)
	local err = prepareError(state)
	if err or not state.Draw then
		return false, err or "카드 전투가 아닙니다."
	end
	if GridBattle.StepsLeft(state) < GridBattle.STEP_TRADE then
		return false, string.format("발걸음이 %d개 있어야 리롤로 바꿀 수 있습니다.", GridBattle.STEP_TRADE)
	end
	state.StepUsed = (state.StepUsed or 0) + GridBattle.STEP_TRADE
	state.StepTrade = (state.StepTrade or 0) + 1
	local log = state.StepLog or {}
	state.StepLog = log
	table.insert(log, { Trade = true, Cost = GridBattle.STEP_TRADE })
	return true, nil
end

-- 무를 수 있는 마지막 기록의 번호. 바꾼 리롤을 이미 썼으면 그건 건너뛴다
local function lastStep(state: State): number?
	local log = state.StepLog or {}
	for index = #log, 1, -1 do
		if not log[index].Trade or rerollsUsed(state) < GridBattle.REROLL_MAX + (state.StepTrade or 0) then
			return index
		end
	end
	return nil
end

function GridBattle.UndoStep(state: State): (boolean, string?)
	local err = prepareError(state)
	if err then
		return false, err
	end
	local index = lastStep(state)
	if not index then
		return false, "무를 이동이 없습니다."
	end
	local entry = table.remove(state.StepLog :: { any }, index)
	state.StepUsed = (state.StepUsed or 0) - entry.Cost
	if entry.Trade then
		state.StepTrade = (state.StepTrade or 0) - 1
		return true, nil
	end
	for _, back in entry.Back do
		BattleGrid.Remove(state.Grid, back.Id)
	end
	for _, back in entry.Back do
		BattleGrid.Place(state.Grid, back.Id, "Ally", back.X, back.Y)
		back.Restore()
	end
	local walked: any = state.StepWalked
	walked[entry.Id] -= 1
	return true, nil
end

-- 월 필그림 대신 맞기 켜고 끄기
function GridBattle.SetCover(state: State, id: string, on: boolean): (boolean, string?)
	local err = prepareError(state)
	local unit = partyAlly(state, id)
	if err or not unit or unit.ClassId ~= "WallPilgrim" then
		return false, err or "월 필그림이 아닙니다."
	end
	unit.NoCover = not on
	return true, nil
end

-- 화면용
local function stepsView(state: State): any
	local reach, planted = {}, {}
	for _, unit in allyUnits(state) do
		reach[unit.Id] = GridBattle.StepReach(state, unit.Id)
		local moved = withUnit(state, unit.Id, function()
			return state.Moved
		end)
		planted[unit.Id] = if state.Turn > 1 and not moved then true else nil
	end
	return {
		Left = GridBattle.StepsLeft(state),
		Max = GridBattle.STEPS,
		Free = state.Turn == 1, -- 첫 턴 배치
		Trade = GridBattle.STEP_TRADE,
		CanUndo = lastStep(state) ~= nil,
		Reach = reach,
		Planted = planted,
	}
end
GridBattle.StepsView = stepsView

--=== 퍼펫티어 (2026-11-29 `직업사양_플로리스트_퍼펫티어.md` 2절 · 4-7 기본안) ===--
--[[
	마리오네트(아군 유닛의 `Marionette` 기록): 퍼펫티어의 `배우 선택`(PickActor)이 붙인다 — 묶이기 전 칸·체력·최대 체력을 적고 곁으로 끌어온 뒤(PullUnit)
	최대 체력을 줄인다. 체력이 다하면(damageUnit → marionetteDown) 죽는 대신 묶이기 전 체력·칸으로 되돌아오고, 퍼펫티어가 최대 체력의 20%를 잃는다(전투당 3회).
	스택([마리오네트] 최대 3)은 묶여 있는 동안 스킬을 쓸 때마다 +1, 되돌아올 때 +1 — 풀려도(Release) 남고 전투가 끝나면 사라진다.
	[퍼펫티어](Stacks) = 묶인 마리오네트가 하나라도 있는 동안. 그동안 퍼펫티어는 [공격 대상이 되지 않음](Untargetable)이고 `풀기`가 열린다.
	퍼펫(소환 유닛)은 GridBattle.Summon 이 세운다. 퍼펫티어가 행동한 직후 같은 번호의 스킬로 행동한다(PuppetsAct).
	카드 훅(퍼펫티어의 카드 실행기로 쏜다): PuppeteerGain · ActorPicked{Unit} · MarionetteSkill{Unit, Skill} · MarionetteReturned{Unit, Damage} ·
	Released{Unit} · Mimic{Source} (퍼펫을 세우기 전) · PuppetSummoned{Puppet, Source} · PuppetFell{Unit} · Pulled{Target}
	규칙 질의(퍼펫티어의 카드): MarionetteCap(2) · MarionetteCut(0.5) · MarionetteStart(0) · ReturnHurtRatio(0.2) · ThreadCap(2) · MimicNeed(3) ·
	MimicCooldown(5 — 쿨 질의 <스킬 Id>Cooldown) · PuppetCap(2) · PuppetsPerMimic(1) · PuppetHealthMul(1) · PuppetPenalty(1) · PuppetCut(0.5) ·
	PuppetBuffCut(0.5) · PuppetAttackBonus(0) · PuppetBleed(1) · StunIgnore(1)
]]
local R = ClassResources
local RETURN_LIMIT = 3
local SHARE_SOURCE = "마리오네트 공유"

-- 신앙심 효과 = 유닛 신앙심 + [신앙심] 보정(「성사」가 방어력 증가를 바꾼 것)
function GridBattle.FaithOf(unit: Unit): number
	return (unit.Faith or 0) + BattleStatus.Total(unit.Status, "Faith")
end

local function fireOwner(state: State, ownerId: string?, hook: string, info: any)
	local owner = if ownerId then state.Units[ownerId] else nil
	if owner and owner.Alive and not owner.Summon then
		withUnit(state, owner.Id, fire, state, hook, info)
	end
end

local function ownerQuery(state: State, owner: Unit, key: string, base: number): number
	return withUnit(state, owner.Id, query, state, key, base) :: number
end

-- 이 퍼펫티어가 지금 묶고 있는 마리오네트(살아 있는, Id 순)
local function marionettesOf(state: State, ownerId: string): { Unit }
	local list: { Unit } = {}
	for _, unit in allyUnits(state) do
		if unit.Marionette and unit.Marionette.Owner == ownerId then
			table.insert(list, unit)
		end
	end
	return list
end

function GridBattle.Marionettes(state: State, ownerId: string): { Unit }
	return marionettesOf(state, ownerId)
end

-- 지정할 수 있는 마리오네트 수: 기본 1 + [실] 스택(총 2명까지 — 「세 번째 줄」이면 3)
local function marionetteLimit(state: State, owner: Unit): number
	local cap = math.floor(ownerQuery(state, owner, "MarionetteCap", 2))
	return math.max(1, math.min(cap, 1 + BattleStatus.Stack(owner.Status, R.THREAD)))
end

function GridBattle.MarionetteLimit(state: State, ownerId: string): number
	local owner = state.Units[ownerId]
	return if owner then marionetteLimit(state, owner) else 0
end

-- 판 위 모든 마리오네트 스택 합(환락의 춤·옥죄임의 "필드 총 [마리오네트]")
local function fieldMarionette(state: State): number
	local total = 0
	for _, unit in allyUnits(state) do
		total += BattleStatus.Stack(unit.Status, R.MARIONETTE)
	end
	return total
end

function GridBattle.FieldMarionette(state: State): number
	return fieldMarionette(state)
end

-- 퍼펫티어 유닛들(살아 있는 것)
local function puppeteers(state: State): { Unit }
	local list: { Unit } = {}
	for _, unit in allyUnits(state) do
		if unit.ClassId == "Puppeteer" then
			table.insert(list, unit)
		end
	end
	return list
end

-- [숙달]: 마리오네트 3인 아군이 있으면 얻고, 그 수가 늘 때마다 이름을 목록에 올린다(효과 없음)
local function refreshMastery(state: State)
	for _, owner in puppeteers(state) do
		local names = owner.MasteryNames or {}
		owner.MasteryNames = names
		for _, unit in allyUnits(state) do
			if BattleStatus.Stack(unit.Status, R.MARIONETTE) >= 3 and not table.find(names, unit.Name) then
				table.insert(names, unit.Name)
				fireOwner(state, owner.Id, "MasteryAdded", { Unit = unit })
			end
		end
		owner.Status.Stacks[R.MASTERY] = if #names > 0 then 1 else 0
	end
end

local function addMarionetteStack(state: State, unit: Unit, amount: number)
	local cap = ClassResources.Cap(R.MARIONETTE) or 3
	BattleStatus.AddStack(unit.Status, R.MARIONETTE, amount, cap)
	refreshMastery(state)
end

-- 이로운 [가하는 피해량]·[명중률] 보정의 합(공유 몫은 뺀다)
local function sharedTotal(status: BattleStatus.State, kind: BattleStatus.ModifierKind): number
	local total = 0
	for _, modifier in status.Modifiers do
		if modifier.Kind == kind and modifier.Source ~= SHARE_SOURCE and modifier.Attr == nil and modifier.Value > 0 then
			total += modifier.Value
		end
	end
	return total
end

--[[
	버프 공유(사양 4-7 #12): 퍼펫티어 ↔ 각 마리오네트가 [가하는 피해량]·[명중률] 이로운 보정을 서로 복사한다 — 복사분 × 공유율
	(마리오네트 1명 100% · 2명 50% · 3명 25%). 이번 턴 몫(1턴)으로 걸고 매번 지우고 다시 건다. 마리오네트끼리는 나누지 않는다.
]]
local function syncShare(state: State, owner: Unit)
	BattleStatus.RemoveBySource(owner.Status, SHARE_SOURCE)
	local ms = marionettesOf(state, owner.Id)
	for _, unit in ms do
		BattleStatus.RemoveBySource(unit.Status, SHARE_SOURCE)
	end
	local count = 0
	for _, unit in ms do
		if unit ~= owner then
			count += 1
		end
	end
	if count == 0 then
		return
	end
	local rate = ({ 1, 0.5, 0.25 })[math.min(count, 3)]
	local kinds: { BattleStatus.ModifierKind } = { "DamageDealt", "Accuracy" }
	-- 먼저 합을 다 구하고 나서 건다(방금 건 몫이 되돌아 복사되지 않게)
	local fromOwner: { [string]: number } = {}
	local toOwner: { [string]: number } = {}
	for _, kind in kinds do
		fromOwner[kind] = sharedTotal(owner.Status, kind) * rate
		toOwner[kind] = 0
	end
	local own: { [Unit]: { [string]: number } } = {}
	for _, unit in ms do
		if unit ~= owner then
			own[unit] = {}
			for _, kind in kinds do
				own[unit][kind] = sharedTotal(unit.Status, kind) * rate
				toOwner[kind] += own[unit][kind]
			end
		end
	end
	for _, kind in kinds do
		if fromOwner[kind] > 0 then
			for _, unit in ms do
				if unit ~= owner then
					BattleStatus.AddModifier(unit.Status, kind, fromOwner[kind], 1, SHARE_SOURCE)
				end
			end
		end
		if toOwner[kind] > 0 then
			BattleStatus.AddModifier(owner.Status, kind, toOwner[kind], 1, SHARE_SOURCE)
		end
	end
end

--[[
	퍼펫티어 상태를 맞춘다: [퍼펫티어](묶인 마리오네트가 있는 동안) · 대상 제외 · [실에 묶임] · [숙달] · 「성사」 · 버프 공유 ·
	전투당 1회 행동 불가(그로기 기절) 무시. 마리오네트가 붙고 풀리고 되돌아올 때, 턴 시작 때 부른다.
]]
function GridBattle.PuppeteerSync(state: State, ownerId: string)
	local owner = state.Units[ownerId]
	if not owner or owner.Summon or owner.ClassId ~= "Puppeteer" then
		return
	end
	owner.Status.DefenseToFaith = true -- 「성사(聖糸)」
	local ms = marionettesOf(state, ownerId)
	local had = BattleStatus.Stack(owner.Status, R.PUPPETEER) > 0
	local active = #ms > 0
	owner.Status.Stacks[R.PUPPETEER] = if active then 1 else 0
	GridBattle.SetUntargetable(state, ownerId, active)
	for _, unit in ms do
		unit.Status.Stacks[R.STRUNG] = if unit ~= owner then 1 else 0
	end
	refreshMastery(state)
	syncShare(state, owner)
	if active and not had then
		fireOwner(state, ownerId, "PuppeteerGain", {})
	end
	-- [퍼펫티어] 동안 전투당 1회(카드가 더 늘린다) [행동 불가]의 효과를 받지 않는다
	if active and owner.Alive then
		local allowed = math.floor(ownerQuery(state, owner, "StunIgnore", 1))
		local candidates: { Unit } = { owner }
		if ownerQuery(state, owner, "StunShare", 0) >= 1 then
			for _, unit in ms do
				if unit ~= owner then
					table.insert(candidates, unit)
				end
			end
		end
		for _, unit in candidates do
			if GroggyGauge.IsStunned(unit.Groggy) and (state.StunIgnored or 0) < allowed then
				state.StunIgnored = (state.StunIgnored or 0) + 1
				unit.Groggy.StunTurns = 0
				unit.Groggy.Value = 0
				pushLog(state, string.format("%s — [퍼펫티어] 행동 불가를 무시했다", unit.Name))
			end
		end
	end
end

-- 가장 가까운 빈 칸(아군 진형)으로 옮긴다. 제 자리가 비어 있으면 거기로
local function moveNearest(state: State, id: string, x: number, y: number)
	local grid = state.Grid
	local here = BattleGrid.CellOf(grid, id)
	if here and here.X == x and here.Y == y then
		return
	end
	local bestX, bestY, bestD = nil, nil, math.huge
	for cx = 1, grid.Width do
		for cy = 1, grid.Height do
			if cellFree(state, "Ally", cx, cy) then
				local d = math.abs(cx - x) + math.abs(cy - y)
				if d < bestD then
					bestX, bestY, bestD = cx, cy, d
				end
			end
		end
	end
	if bestX and bestY then
		BattleGrid.Move(grid, id, bestX, bestY)
	end
end

-- 배우 선택으로 고를 수 있는 아군 Id(자신 포함, 이미 묶인 마리오네트·퍼펫 제외). 자리가 다 찼으면 빈 목록
function GridBattle.ActorCandidates(state: State, ownerId: string): { string }
	local owner = state.Units[ownerId]
	local list: { string } = {}
	if not owner or not owner.Alive or owner.Summon or owner.ClassId ~= "Puppeteer" then
		return list
	end
	if #marionettesOf(state, ownerId) >= marionetteLimit(state, owner) then
		return list
	end
	for _, unit in allyUnits(state) do
		-- 10번: 주인공은 마리오네트로 못 건다(되돌아오기가 패배를 면제하는 것을 막는다)
		if not unit.Marionette and unit.ClassId ~= PartyDefinitions.PROTAGONIST_ID then
			table.insert(list, unit.Id)
		end
	end
	return list
end

--[[
	배우 선택(패시브, 준비 단계): 퍼펫티어(ownerId)가 자신 혹은 아군 한 명을 지목한다 — 실로 묶어 곁으로 끌어온(PullUnit — 방향 규칙은 거기) 뒤
	[마리오네트]를 부여한다. 묶이기 전 칸·체력·최대 체력을 적어 두고 최대 체력을 50% 줄인다(현재 체력은 min). 자신을 지목하면 이동·묶임 없음.
]]
function GridBattle.PickActor(state: State, ownerId: string, targetId: string): (boolean, string?)
	local err = prepareError(state)
	if err then
		return false, err
	end
	local owner = state.Units[ownerId]
	if not owner or not owner.Alive or owner.Summon or owner.ClassId ~= "Puppeteer" then
		return false, "퍼펫티어가 아닙니다."
	end
	if not table.find(GridBattle.ActorCandidates(state, ownerId), targetId) then
		return false, "지목할 수 없는 대상입니다."
	end
	local target = state.Units[targetId]
	state.StepLog = {} -- 체력·칸이 함께 바뀌므로 앞서 옮긴 것은 더 못 무른다
	local cell = BattleGrid.CellOf(state.Grid, targetId)
	if not cell then
		return false, "격자에 없습니다."
	end
	target.Marionette = { Owner = ownerId, Origin = { X = cell.X, Y = cell.Y }, Prior = target.Health, PriorMax = target.MaxHealth }
	if targetId ~= ownerId then
		GridBattle.PullUnit(state, targetId, ownerId)
	end
	local cut = ownerQuery(state, owner, "MarionetteCut", 0.5)
	target.MaxHealth = math.max(1, math.floor(target.MaxHealth * (1 - cut)))
	target.Health = math.min(target.Health, target.MaxHealth)
	local start = math.floor(ownerQuery(state, owner, "MarionetteStart", 0))
	if start > BattleStatus.Stack(target.Status, R.MARIONETTE) then
		addMarionetteStack(state, target, start - BattleStatus.Stack(target.Status, R.MARIONETTE))
	end
	GridBattle.PuppeteerSync(state, ownerId)
	pushLog(state, string.format("%s — 실로 묶어 [마리오네트]", target.Name))
	fireOwner(state, ownerId, "ActorPicked", { Unit = target })
	return true, nil
end

-- 마리오네트 기록을 지운다(최대 체력만 돌아오고 현재 체력은 늘지 않는다 — 사양 4-7 #9)
local function releaseOne(unit: Unit)
	local record = unit.Marionette
	if not record then
		return
	end
	unit.Marionette = nil
	unit.MaxHealth = math.max(unit.MaxHealth, record.PriorMax)
	unit.Status.Stacks[R.STRUNG] = 0
end

-- 풀기: 묶인 마리오네트를 모두 푼다(스택은 유지). 푼 수
function GridBattle.Release(state: State, ownerId: string): number
	local owner = state.Units[ownerId]
	if not owner then
		return 0
	end
	local ms = marionettesOf(state, ownerId)
	for _, unit in ms do
		releaseOne(unit)
		BattleStatus.RemoveBySource(unit.Status, SHARE_SOURCE)
	end
	GridBattle.PuppeteerSync(state, ownerId)
	for _, unit in ms do
		fireOwner(state, ownerId, "Released", { Unit = unit })
	end
	if #ms > 0 then
		pushLog(state, string.format("풀기 — 마리오네트 %d 해제(스택 유지)", #ms))
	end
	return #ms
end

--[[
	체력이 다했다(damageUnit 이 마리오네트에게 부른다): 죽는 대신 묶이기 전 체력·칸으로 되돌아오고 [마리오네트] +1,
	퍼펫티어가 최대 체력의 20%(질의 ReturnHurtRatio)를 잃는다. 전투당 3번까지 — 넘으면 풀리고 그대로 쓰러진다. 되돌아왔으면 true.
]]
marionetteDown = function(state: State, unit: Unit): boolean
	local record = unit.Marionette
	if not record then
		return false
	end
	local owner = state.Units[record.Owner]
	if not owner or not owner.Alive or (state.PuppetReturns or 0) >= RETURN_LIMIT then
		releaseOne(unit)
		if owner and owner.Alive then
			GridBattle.PuppeteerSync(state, owner.Id)
		end
		return false
	end
	state.PuppetReturns = (state.PuppetReturns or 0) + 1
	releaseOne(unit)
	unit.Health = math.clamp(record.Prior, 1, unit.MaxHealth)
	if unit ~= owner then
		moveNearest(state, unit.Id, record.Origin.X, record.Origin.Y)
	end
	addMarionetteStack(state, unit, 1)
	GridBattle.PuppeteerSync(state, owner.Id)
	pushLog(state, string.format("%s — 마리오네트 되돌아옴(%d/%d회) · 체력 %d", unit.Name, state.PuppetReturns, RETURN_LIMIT, math.floor(unit.Health)))
	local hurt = math.floor(owner.MaxHealth * ownerQuery(state, owner, "ReturnHurtRatio", 0.2))
	local dealt = if hurt > 0 then damageUnit(state, owner, hurt, "True", true) else 0
	fireOwner(state, owner.Id, "MarionetteReturned", { Unit = unit, Damage = dealt })
	return true
end

-- 마리오네트가 스킬을 썼다: [마리오네트] +1(가드·호흡·풀기는 세지 않는다)
marionetteSkillUsed = function(state: State, unit: Unit, skill: BattleSkills.Skill)
	local record = unit.Marionette
	if not record or skill.Id == "Guard" or skill.Id == "Meditate" or skill.Id == "Unbind" then
		return
	end
	addMarionetteStack(state, unit, 1)
	fireOwner(state, record.Owner, "MarionetteSkill", { Unit = unit, Skill = skill })
end

local function removeSummon(state: State, unit: Unit)
	if unit.Alive then
		unit.Alive = false
		BattleGrid.Remove(state.Grid, unit.Id)
		pushLog(state, string.format("%s 사라짐", unit.Name))
	end
end

-- 퍼펫티어가 쓰러졌다(그 마리오네트는 풀리고 퍼펫은 사라진다) · 마리오네트가 쓰러졌다(기록을 지운다)
puppeteerFell = function(state: State, unit: Unit)
	if unit.Marionette then
		local ownerId = unit.Marionette.Owner
		releaseOne(unit)
		local owner = state.Units[ownerId]
		if owner and owner.Alive then
			GridBattle.PuppeteerSync(state, ownerId)
		end
	end
	if unit.ClassId == "Puppeteer" then
		for _, other in marionettesOf(state, unit.Id) do
			releaseOne(other)
			BattleStatus.RemoveBySource(other.Status, SHARE_SOURCE)
		end
		for _, puppet in GridBattle.Summons(state, unit.Id) do
			removeSummon(state, puppet)
		end
		unit.Status.Stacks[R.PUPPETEER] = 0
		unit.Untargetable = nil
	end
end

summonFell = function(state: State, unit: Unit)
	fireOwner(state, unit.Owner, "PuppetFell", { Unit = unit })
end

--=== 모조·퍼펫 ===--

-- 본뜰 수 있는 대상(스택이 MimicNeed(3, 필수면 2) 이상인 아군, 퍼펫티어 직업은 제외): 스택 많은 순 → Id 순
function GridBattle.MimicSources(state: State, owner: Unit): { Unit }
	local need = math.floor(ownerQuery(state, owner, "MimicNeed", 3))
	local list: { Unit } = {}
	for _, unit in allyUnits(state) do
		if unit.ClassId ~= "Puppeteer" and BattleStatus.Stack(unit.Status, R.MARIONETTE) >= need then
			table.insert(list, unit)
		end
	end
	table.sort(list, function(a, b)
		local sa, sb = BattleStatus.Stack(a.Status, R.MARIONETTE), BattleStatus.Stack(b.Status, R.MARIONETTE)
		if sa ~= sb then
			return sa > sb
		end
		return a.Id < b.Id
	end)
	return list
end

local function anyFreeAllyCell(state: State): boolean
	for x = 1, state.Grid.Width do
		for y = 1, state.Grid.Height do
			if cellFree(state, "Ally", x, y) then
				return true
			end
		end
	end
	return false
end

mimicBlocked = function(state: State, owner: Unit): string?
	if #GridBattle.MimicSources(state, owner) == 0 then
		return "본뜰 [마리오네트] 대상이 없습니다."
	end
	local mine = GridBattle.Summons(state, owner.Id)
	-- 상한에 닿았으면 가장 오래된 퍼펫이 무너지며 자리를 내준다
	if not anyFreeAllyCell(state) and #mine < math.floor(ownerQuery(state, owner, "PuppetCap", 2)) then
		return "빈 칸이 없어 퍼펫을 세울 수 없습니다."
	end
	if not anyFreeAllyCell(state) and #mine == 0 then
		return "빈 칸이 없어 퍼펫을 세울 수 없습니다."
	end
	return nil
end

-- 퍼펫 하나를 세운다(사양 2절 `모조`). 세운 퍼펫(없으면 nil, 까닭)
local function spawnPuppet(state: State, owner: Unit, source: Unit): (Unit?, string?)
	local cap = math.max(1, math.floor(ownerQuery(state, owner, "PuppetCap", 2)))
	local mine = GridBattle.Summons(state, owner.Id)
	table.sort(mine, function(a, b)
		return (a.Spawn or 0) < (b.Spawn or 0)
	end)
	while #mine >= cap do
		removeSummon(state, table.remove(mine, 1) :: Unit) -- 가장 오래된 퍼펫이 무너진다
	end
	local sourceMax = if source.Marionette then source.Marionette.PriorMax else source.MaxHealth
	local health = math.max(1, math.floor(sourceMax * 0.5 * ownerQuery(state, owner, "PuppetHealthMul", 1)))
	local puppet, why = GridBattle.Summon(state, {
		Owner = owner.Id,
		Name = "퍼펫 " .. source.Name,
		Health = health,
		Power = source.Power,
		ClassId = source.ClassId,
		Near = source.Id,
	})
	if not puppet then
		return nil, why
	end
	puppet.Spawn = state.SummonSeq
	puppet.Stamina, puppet.MaxStamina = 60, 60
	puppet.Faith = 0
	-- 페널티(사양): 최종 피해량·회복량 −50%, 받는 버프 효율 −50%, 모든 스킬 쿨 +1. 필수 「단 하나의 걸작」이면 모두 없다
	local penalty = ownerQuery(state, owner, "PuppetPenalty", 1) > 0
	puppet.Penalty = penalty
	if penalty then
		local cut = ownerQuery(state, owner, "PuppetCut", 0.5)
		BattleStatus.AddModifier(puppet.Status, "DamageDealt", -cut, -1, "퍼펫")
		BattleStatus.AddModifier(puppet.Status, "HealDealt", -cut, -1, "퍼펫")
		BattleStatus.AddModifier(puppet.Status, "BuffTaken", -ownerQuery(state, owner, "PuppetBuffCut", 0.5), -1, "퍼펫")
	end
	-- 걸작의 공격력 +50% 는 조율자·플로리스트를 본뜨면 없다(사양 4-8 ①. 2026-12-20 코스트 폐지 전엔 "코스트 3 이하")
	local attackBonus = ownerQuery(state, owner, "PuppetAttackBonus", 0)
	if attackBonus > 0 and source.ClassId ~= "Attuner" and source.ClassId ~= "Florist" then
		BattleStatus.AddModifier(puppet.Status, "DamageDealt", attackBonus, -1, "퍼펫")
	end
	puppet.Runtime = CardEffects.NewRuntime(state, {}, makeEnv(state), source.ClassId)
	withUnit(state, puppet.Id, function()
		fire(state, "BattleStart")
		fire(state, "TurnStart", state.Turn)
	end)
	return puppet, nil
end

--[[
	모조(스킬 효과가 부른다): 본뜰 대상을 골라(스택 많은 순) 퍼펫을 `PuppetsPerMimic` 마리(필수 1 이면 2) 세운다. 세운 수, 못 했으면 까닭.
]]
function GridBattle.Imitate(state: State, owner: Unit): (number, string?)
	local sources = GridBattle.MimicSources(state, owner)
	local source = sources[1]
	if not source then
		return 0, "본뜰 [마리오네트] 대상이 없습니다."
	end
	fireOwner(state, owner.Id, "Mimic", { Source = source })
	local want = math.max(1, math.floor(ownerQuery(state, owner, "PuppetsPerMimic", 1)))
	local made = 0
	local lastWhy: string? = nil
	for _ = 1, want do
		local puppet, why = spawnPuppet(state, owner, source)
		if not puppet then
			lastWhy = why
			break
		end
		made += 1
		fireOwner(state, owner.Id, "PuppetSummoned", { Puppet = puppet, Source = source })
	end
	if made > 0 then
		pushLog(state, string.format("모조 — %s 을(를) 본뜬 퍼펫 %d", source.Name, made))
	end
	return made, lastWhy
end

--[[
	퍼펫의 행동: 퍼펫티어가 skillIndex 번 스킬(1~3)을 썼으면 퍼펫도 자기(본뜬 직업) 목록의 같은 번호 스킬로 공격한다. 강화 스킬은 쓰지 않는다.
	그 스킬을 못 쓰면 1번, 그것도 못 쓰면 호흡. 스킬마다 퍼펫 자신에게 [출혈] 1(질의 PuppetBleed — 걸작 2).
]]
function GridBattle.PuppetsAct(state: State, owner: Unit, skillIndex: number, rng: (() -> number)?)
	for _, puppet in GridBattle.Summons(state, owner.Id) do
		if state.Outcome ~= "Ongoing" then
			return
		end
		if not puppet.Alive then
			continue
		end
		puppet.Stamina = puppet.MaxStamina
		puppet.Acted = false
		withUnit(state, puppet.Id, function()
			local list = GridBattle.SkillList(state)
			local tries: { string } = {}
			for _, index in { skillIndex, 1 } do
				local skill = if index >= 1 and index <= 3 then list[index] else nil
				if skill and not table.find(tries, skill.Id) then
					table.insert(tries, skill.Id)
				end
			end
			table.insert(tries, "Meditate")
			for _, skillId in tries do
				local ok = GridBattle.ResolveSkill(state, 1, "Success", rng, skillId)
				if ok then
					if skillId ~= "Meditate" then
						local bleed = math.floor(ownerQuery(state, owner, "PuppetBleed", 1))
						if bleed > 0 then
							BattleStatus.AddBleed(puppet.Status, bleed)
						end
					end
					return
				end
			end
		end)
	end
end

-- 스킬 효과(BattleSkillEffects.puppeteerEffects)가 쓰는 도구 묶음. 퍼펫티어만 받는다
function GridBattle.PuppeteerTools(state: State, ally: Unit): any?
	if ally.ClassId ~= "Puppeteer" or ally.Summon then
		return nil
	end
	return {
		Release = function(): number
			return GridBattle.Release(state, ally.Id)
		end,
		Imitate = function(): (number, string?)
			return GridBattle.Imitate(state, ally)
		end,
		PullFront = function(enemy: Unit): number
			local moved = GridBattle.PullToFront(state, enemy.Id)
			withUnit(state, ally.Id, fire, state, "Pulled", { Target = enemy, Moved = moved })
			return moved
		end,
		Field = function(): number
			return fieldMarionette(state)
		end,
		-- 자신과 가장 가까운 적(앞열 쪽, 같으면 내 줄에 가까운 쪽)
		Nearest = function(units: { Unit }): Unit?
			local mine = BattleGrid.CellOf(state.Grid, ally.Id)
			local best: Unit? = nil
			local bestKey = math.huge
			for _, unit in units do
				local cell = BattleGrid.CellOf(state.Grid, unit.Id)
				local key = if cell then cell.X * 10 + (if mine then math.abs(cell.Y - mine.Y) else 0) else 999
				if key < bestKey or (key == bestKey and best ~= nil and unit.Id < best.Id) then
					best, bestKey = unit, key
				end
			end
			return best
		end,
		Puppets = function(): { Unit }
			return GridBattle.Summons(state, ally.Id)
		end,
		-- 마리오네트 자리가 가득 찼거나 지목할 아군이 없는가(실 스택당 기본 피해량 +1 — 사양 실)
		NoMoreTargets = function(): boolean
			return #GridBattle.ActorCandidates(state, ally.Id) == 0
		end,
	}
end

-- 이 유닛이 이번 턴 스킬을 못 쓰는 까닭(없으면 nil). 지금 조작 중인 유닛 기준
local function skillBlocked(state: State, skill: BattleSkills.Skill): string?
	local ally = GridBattle.Ally(state)
	local left = ally.Cooldowns[skill.Id] or 0
	if left > 0 then
		return string.format("%s은(는) 아직 재사용 대기 중입니다 (%d턴 남음).", skill.Name, left)
	end
	if skill.Damage > 0 and query(state, "NoAttackSkills", 0) >= 1 then
		return "필수 카드 때문에 공격 스킬을 쓸 수 없습니다."
	end
	if skill.Id == "Mimic" then
		local why = mimicBlocked(state, ally)
		if why then
			return why
		end
	end
	local cost = GridBattle.StaminaCost(state, skill)
	local noCost = state.Debug and state.Debug.NoCooldown
	if ally.Stamina < cost and not noCost and not skill.HealthForStamina then
		return string.format("스테미나가 부족합니다 (%d/%d).", math.floor(ally.Stamina), cost)
	end
	return nil
end

-- 유닛마다 이번 턴 스킬 하나(skillId nil = 지우기 → 기본 공격). 쿨타임·스테미나·직업 기술 목록 검사
function GridBattle.SetUnitSkill(state: State, id: string, skillId: string?): (boolean, string?)
	local err = prepareError(state)
	if err then
		return false, err
	end
	if state.Draw then
		return false, "카드 전투에서는 패의 카드를 행동 칸에 넣습니다."
	end
	local unit = partyAlly(state, id)
	if not unit then
		return false, "그런 아군이 없습니다."
	end
	if skillId == nil then
		unit.Chosen = nil
		return true, nil
	end
	for _, skill in GridBattle.UnitSkillList(state, id) do
		if skill.Id == skillId then
			local why = withUnit(state, id, skillBlocked, state, skill) :: string?
			if why then
				return false, why
			end
			unit.Chosen = skillId
			return true, nil
		end
	end
	return false, "이 유닛이 쓸 수 없는 스킬입니다."
end

--=== 카드 전투: 쓰기·옮기기·킵·리롤·되돌리기(준비 단계) ===--

local function cardPrepare(state: State, noSlot: boolean?): string?
	if not state.Draw then
		return "카드 전투가 아닙니다."
	end
	local err = prepareError(state)
	if err then
		return err
	end
	if not noSlot and #state.Actions >= GridBattle.ActionMax(state) then
		return "행동 칸이 다 찼습니다."
	end
	return nil
end

-- 되돌리기용으로 지금 패와 행동 칸을 떠 둔다
local function remember(state: State)
	local hand = {}
	for i, card in state.Hand do
		hand[i] = table.clone(card)
	end
	table.insert(state.Undo, { Hand = hand, Actions = table.clone(state.Actions) })
end

local function findCard(state: State, key: number): (Card?, number)
	for index, card in state.Hand do
		if card.Key == key then
			return card, index
		end
	end
	return nil, 0
end

-- 그 유닛 보통 카드가 패 목록에서 차지한 구간(처음 번호, 장수). 없으면 특수 카드 앞(또는 목록 끝)
local function unitSpan(state: State, id: string): (number, number)
	local first, count, anchor = nil :: number?, 0, #state.Hand + 1
	for index, card in state.Hand do
		if card.Unit == id then
			if card.Slot then
				first = first or index
				count += 1
			else
				anchor = math.min(anchor, index)
			end
		end
	end
	return first or anchor, count
end

-- 패의 카드를 다음 행동 칸에 넣는다. 빈자리 양옆이 같은 카드·같은 등급이면 합쳐진다
function GridBattle.PlayCard(state: State, key: number): (boolean, string?)
	local why = cardPrepare(state)
	if why then
		return false, why
	end
	local card, index = findCard(state, key)
	local unit = card and partyAlly(state, card.Unit)
	local skill = card and cardSkill(state, card)
	if not card or not unit or not skill then
		return false, "쓸 수 없는 카드입니다."
	end
	if state.Stances[card.Unit] then
		return false, "가드·호흡 중인 유닛의 카드는 낼 수 없습니다."
	end
	local blocked = withUnit(state, card.Unit, skillBlocked, state, skill) :: string?
	if blocked then
		return false, blocked
	end
	-- 이번 턴 먼저 넣은 같은 유닛 카드까지 쳐서: 재사용 대기가 있는 스킬은 한 번만, 스테미나는 합쳐서
	local cost = withUnit(state, card.Unit, GridBattle.StaminaCost, state, skill) :: number
	for _, action in state.Actions do
		if action.Kind == "Use" and action.Unit == card.Unit then
			local queued = cardSkill(state, action)
			if queued then
				if queued.Id == skill.Id and (skill.Cooldown or 0) > 0 and not (state.Debug and state.Debug.NoCooldown) then
					return false, string.format("%s은(는) 재사용 대기가 있어 한 턴에 한 번만 쓸 수 있습니다.", skill.Name)
				end
				cost += withUnit(state, card.Unit, GridBattle.StaminaCost, state, queued) :: number
			end
		end
	end
	if unit.Stamina < cost and not skill.HealthForStamina and not (state.Debug and state.Debug.NoCooldown) then
		return false, string.format("먼저 넣은 카드까지 치면 스테미나가 부족합니다 (%d/%d).", math.floor(unit.Stamina), cost)
	end
	remember(state)
	table.insert(state.Actions, { Kind = "Use", Unit = card.Unit, Slot = card.Slot, SkillId = card.SkillId, Grade = card.Grade, Key = card.Key })
	table.remove(state.Hand, index)
	GridBattle.SettleHand(state)
	cardEvent(state, "Play")
	return true, nil
end

-- 카드를 그 유닛 패 안의 to 번째 자리로(칸 안 씀). 붙은 같은 카드·같은 등급은 합쳐진다
function GridBattle.MoveCard(state: State, key: number, to: number): (boolean, string?)
	local why = cardPrepare(state, true)
	if why then
		return false, why
	end
	local card, index = findCard(state, key)
	if not card or not card.Slot then
		return false, "옮길 수 없는 카드입니다."
	end
	local first, count = unitSpan(state, card.Unit)
	if to < 1 or to > count or first + to - 1 == index then
		return false, "옮길 수 없는 자리입니다."
	end
	remember(state)
	table.insert(state.Hand, first + to - 1, table.remove(state.Hand, index) :: Card)
	GridBattle.SettleHand(state)
	cardEvent(state, "Move")
	return true, nil
end

-- 킵 켜고 끄기: 파티 전체 KEEP_MAX 장. 킵한 카드는 다음 턴에도 남고 리롤에 안 휘말린다
function GridBattle.KeepCard(state: State, key: number): (boolean, string?)
	local why = cardPrepare(state, true)
	if why then
		return false, why
	end
	local card = findCard(state, key)
	if not card or not card.Slot then
		return false, "특수 스킬 카드는 고정하지 않아도 남습니다."
	end
	if not card.Keep then
		local kept = 0
		for _, other in state.Hand do
			kept += if other.Keep then 1 else 0
		end
		if kept >= GridBattle.KEEP_MAX then
			return false, string.format("카드는 %d장까지 고정할 수 있습니다.", GridBattle.KEEP_MAX)
		end
	end
	card.Keep = if card.Keep then nil else true
	cardEvent(state, "Keep")
	return true, nil
end

-- 리롤: 행동 칸 하나, 턴당 REROLL_MAX 번. what = "Kind"(스킬만 다시) | "Grade"(등급만 다시)
function GridBattle.Reroll(state: State, what: string, rng: () -> number): (boolean, string?)
	local why = cardPrepare(state)
	if why then
		return false, why
	end
	if what ~= "Kind" and what ~= "Grade" then
		return false, "없는 리롤입니다."
	end
	local rerollMax = GridBattle.REROLL_MAX + (state.StepTrade or 0)
	if rerollsUsed(state) >= rerollMax then
		return false, string.format("이번 턴 리롤 %d번을 다 썼습니다.", rerollMax)
	end
	local targets: { Card } = {}
	for _, card in state.Hand do
		if card.Slot and not card.Keep then
			table.insert(targets, card)
		end
	end
	if #targets == 0 then
		return false, "리롤할 카드가 없습니다."
	end
	for _, card in targets do
		if what == "Grade" then
			card.Grade = drawGrade(rng)
		else
			local unit = state.Units[card.Unit]
			card.Slot = drawSlot(rng, #BattleSkills.ForClass(unit.ClassId :: any), readySlots(state, unit))
		end
	end
	table.insert(state.Actions, { Kind = "Reroll", What = what })
	for _, action in state.Actions do
		action.Locked = true
	end
	state.Undo = {}
	GridBattle.SettleHand(state)
	cardEvent(state, what)
	return true, nil
end

-- 행동 칸의 카드를 그 유닛 패로 되가져온다(리롤로 확정된 칸은 안 됨)
function GridBattle.ReturnCard(state: State, index: number): (boolean, string?)
	local why = cardPrepare(state, true)
	if why then
		return false, why
	end
	local action = state.Actions[index]
	if not action or action.Kind ~= "Use" or not action.Unit then
		return false, "되가져올 카드가 없습니다."
	end
	if action.Locked then
		return false, "리롤하기 전에 넣은 카드는 되가져올 수 없습니다."
	end
	remember(state)
	table.remove(state.Actions, index)
	local first, count = unitSpan(state, action.Unit)
	local at = first + count
	if not action.Slot then
		-- 특수 카드는 그 유닛 묶음 맨 뒤
		while state.Hand[at] and state.Hand[at].Unit == action.Unit do
			at += 1
		end
	end
	table.insert(state.Hand, at, { Key = action.Key :: number, Unit = action.Unit, Slot = action.Slot, SkillId = action.SkillId, Grade = action.Grade :: string })
	GridBattle.SettleHand(state)
	cardEvent(state, "Return")
	return true, nil
end

-- 가드·호흡 켜고 끄기(칸 안 씀). 나머지 스킬은 모두 패의 카드로만
function GridBattle.UseSkill(state: State, id: string, skillId: string): (boolean, string?)
	local why = cardPrepare(state, true)
	if why then
		return false, why
	end
	if not STANCE_SKILLS[skillId] then
		return false, "스킬은 패의 카드로만 씁니다."
	end
	if state.Stances[id] == skillId then
		state.Stances[id] = nil
		return true, nil
	end
	if not partyAlly(state, id) then
		return false, "그런 아군이 없습니다."
	end
	for _, action in state.Actions do
		if action.Kind == "Use" and action.Unit == id then
			return false, "이번 턴 행동 칸에 넣은 유닛은 가드·호흡을 할 수 없습니다(칸을 눌러 빼면 됨)."
		end
	end
	for _, skill in GridBattle.UnitSkillList(state, id) do
		if skill.Id == skillId then
			local blocked = withUnit(state, id, skillBlocked, state, skill) :: string?
			if blocked then
				return false, blocked
			end
			state.Stances[id] = skillId
			return true, nil
		end
	end
	return false, "이 유닛이 쓸 수 없는 스킬입니다."
end

-- 마지막 쓰기·옮기기·되가져오기를 무른다(패와 행동 칸이 그 전으로). 리롤은 못 무른다
function GridBattle.UndoAction(state: State): (boolean, string?)
	local why = cardPrepare(state, true)
	if why then
		return false, why
	end
	local before = table.remove(state.Undo)
	if not before then
		return false, "되돌릴 것이 없습니다(리롤은 되돌릴 수 없습니다)."
	end
	state.Hand, state.Actions = before.Hand, before.Actions
	cardEvent(state, "Undo")
	return true, nil
end

-- 트라이얼(조작 연습): 발걸음·유도를 다시 채운다. cards 면 패와 행동 칸도 새로 — 첫 유닛의 패는 카드 하나만 끌면 합쳐지게 놓는다
function GridBattle.PracticeRefill(state: State, rng: () -> number, cards: boolean)
	if prepareError(state) then
		return
	end
	state.StepUsed, state.StepTrade, state.StepLog, state.StepWalked = 0, 0, {}, {}
	for _, unit in allyUnits(state) do
		unit.Homing, unit.HomingTarget = false, nil
	end
	if not cards then
		return
	end
	state.Hand, state.HandTurn = {}, 0
	GridBattle.DrawHands(state, rng)
	local first = unitSpan(state, state.Hand[1].Unit)
	for i, slot in { 1, 2, 1 } do
		state.Hand[first + i - 1].Slot, state.Hand[first + i - 1].Grade = slot, "Bronze"
	end
end

-- 이번 턴 남은 유도 수
function GridBattle.HomingLeft(state: State): number
	local used = 0
	for _, unit in allyUnits(state) do
		if unit.Homing then
			used += 1
		end
	end
	return PartyDefinitions.HOMING_PER_TURN - used
end

-- 유도를 붙이거나 뗀다. 매 턴 HOMING_PER_TURN 개, 다음 턴 초기화(EndTurn)
function GridBattle.SetHoming(state: State, id: string, on: boolean, targetEnemyId: string?): (boolean, string?)
	local err = prepareError(state)
	if err then
		return false, err
	end
	local unit = partyAlly(state, id)
	if not unit then
		return false, "그런 아군이 없습니다."
	end
	if on and not unit.Homing and GridBattle.HomingLeft(state) <= 0 then
		return false, string.format("이번 턴 유도 %d개를 모두 썼습니다.", PartyDefinitions.HOMING_PER_TURN)
	end
	if on and targetEnemyId ~= nil then
		local target = state.Units[targetEnemyId]
		if not target or target.Side ~= "Enemy" or not target.Alive or target.Twin then
			return false, "유도로 고를 수 없는 적입니다."
		end
	end
	unit.Homing = on
	unit.HomingTarget = if on then targetEnemyId else nil
	return true, nil
end

-- 턴 시작: 행동 순서를 고정한다(이후 배치·스킬·유도 변경 금지)
function GridBattle.BeginTurn(state: State): (boolean, string?, { string }?)
	local err = prepareError(state)
	if err then
		return false, err, nil
	end
	local order = GridBattle.ActionOrder(state)
	local cards: { CardAction }? = nil
	if state.Draw then
		-- 카드 전투: 행동 칸에 넣은 순서대로(한 유닛이 여러 번 나올 수 있다)
		local list = {}
		order, cards = {}, list
		-- 가드·호흡 자세가 먼저(카드 순서보다 앞)
		for _, unit in allyUnits(state) do
			local stance = state.Stances[unit.Id]
			if stance then
				table.insert(order, unit.Id)
				table.insert(list, { Kind = "Use", Unit = unit.Id, SkillId = stance })
			end
		end
		for _, action in state.Actions do
			if action.Kind == "Use" and action.Unit and partyAlly(state, action.Unit) then
				table.insert(order, action.Unit)
				table.insert(list, action)
			end
		end
	end
	state.Round = { Phase = if #order > 0 then "Acting" else "Enemy", Order = order, Next = 1, Cards = cards }
	local names = {}
	for _, id in order do
		table.insert(names, state.Units[id].Name)
	end
	pushLog(state, "턴 시작 — 행동 순서: " .. table.concat(names, " → "))
	-- 퍼펫티어: 마리오네트와 버프를 나눈다(턴 시작 시점의 몫)
	for _, unit in allyUnits(state) do
		if unit.ClassId == "Puppeteer" then
			GridBattle.PuppeteerSync(state, unit.Id)
		end
	end
	-- 버티고 선 자세: 이번 턴에 안 움직인 유닛은 이번 턴 [가하는 피해량] +20%(첫 턴은 자리를 잡는 턴이라 없다)
	for _, unit in if state.Draw and state.Turn > 1 then allyUnits(state) else {} do
		withUnit(state, unit.Id, function()
			if not state.Moved then
				BattleStatus.AddModifier(unit.Status, "DamageDealt", GridBattle.PLANTED, 1, "버티고 선 자세")
			end
		end)
	end
	-- 배치가 끝나고 행동이 시작되는 때(장판 위에 선 자리가 정해졌다): 해바라기·제비꽃
	BattleStatus.Scale = 1 -- 혹시 지난 해소가 오류로 끊겼어도 새 턴은 1 에서
	local once, seen = {}, {}
	for _, id in order do
		if not seen[id] then
			seen[id] = true
			table.insert(once, id)
		end
	end
	fireAll(state, "ActStart", once)
	return true, nil, order
end

-- 다음에 행동할 유닛 Id(쓰러진 유닛은 건너뛴다). 다 했으면 nil
function GridBattle.NextActor(state: State): string?
	local round = state.Round
	if round.Phase ~= "Acting" then
		return nil
	end
	while round.Next <= #round.Order and not state.Units[round.Order[round.Next]].Alive do
		round.Next += 1
	end
	if round.Next > #round.Order then
		round.Phase = "Enemy"
		return nil
	end
	return round.Order[round.Next]
end

-- 다음 차례가 카드로 넣은 행동이면 (유닛 Id, 스킬 Id) — 이어 쓰는 연출의 박자를 잡을 때 본다(BattleService). 없으면 nil
function GridBattle.NextSkill(state: State): (string?, string?)
	local id = GridBattle.NextActor(state)
	local entry = id and state.Round.Cards and state.Round.Cards[state.Round.Next]
	if not id or not entry then
		return nil, nil
	end
	local skill = if entry.Slot then GridBattle.UnitSkillList(state, id)[entry.Slot] else nil
	return id, if skill then skill.Id else entry.SkillId
end

--[[
	유닛 하나의 행동. **순서대로만**(다음 차례가 아니면 거절). QTE 없음 — 등급은 늘 Success.
	고른 스킬(SetUnitSkill)을 쓰고, 못 쓰거나 안 골랐으면 기본 공격(직업 스킬 1번). 그것도 못 쓰면(스테미나·그로기 …) 건너뛴다.
	돌려주는 값: ok(순서가 지나갔나), 건너뛴 까닭(행동했으면 nil), acted
]]
function GridBattle.ResolveUnitSkill(state: State, id: string, rng: any?): (boolean, string?, boolean?)
	if state.Outcome ~= "Ongoing" then
		return false, "전투가 끝났습니다.", false
	end
	if state.Round.Phase ~= "Acting" then
		return false, "턴이 시작되지 않았습니다.", false
	end
	local nextId = GridBattle.NextActor(state)
	if nextId == nil then
		return false, "행동할 유닛이 없습니다.", false
	end
	if nextId ~= id then
		return false, string.format("아직 이 유닛의 차례가 아닙니다 (다음: %s).", state.Units[nextId].Name), false
	end
	local random: (() -> number)? = if type(rng) == "function" then rng else nil
	local unit = state.Units[id]
	local skipReason: string? = nil
	local acted = false
	withUnit(state, id, function()
		local list = GridBattle.SkillList(state)
		local entry = state.Round.Cards and state.Round.Cards[state.Round.Next]
		if entry then
			-- 카드 전투: 넣은 행동만(대신 쓰는 기본 공격 없음). 카드는 지금 그 칸의 스킬, 피해 × 등급 배율
			local skill = if entry.Slot then list[entry.Slot] else nil
			state.PlayGrade = entry.Grade
			BattleStatus.Scale = if entry.Grade then GridBattle.GRADE_MULT[entry.Grade] or 1 else 1
			local ok, why = GridBattle.ResolveSkill(state, 1, "Success", random, if skill then skill.Id else entry.SkillId)
			BattleStatus.Scale = 1
			state.PlayGrade = nil
			acted = ok
			skipReason = if ok then nil else why
			return
		end
		local tries: { string } = {}
		if unit.Chosen then
			table.insert(tries, unit.Chosen)
		end
		-- 안 골랐거나 못 쓰면 기본 공격 = 목록에서 적을 치는 첫 기술(2026-11-08 총괄: 1번이 지원기인 직업 — 펄서 자기권·연금술사 갈기 — 이 그걸 쓰지 않게)
		local basic = list[1]
		for _, skill in list do
			if skill.Range ~= "Supporting" and not (skill.Shape and skill.Shape.TargetSide == "Ally") then
				basic = skill
				break
			end
		end
		if basic and basic.Id ~= unit.Chosen then
			table.insert(tries, basic.Id)
		end
		for _, skillId in tries do
			local ok, why = GridBattle.ResolveSkill(state, 1, "Success", random, skillId)
			if ok then
				acted = true
				return
			end
			skipReason = skipReason or why
		end
	end)
	if not acted then
		pushLog(state, string.format("%s — 행동하지 못했다 (%s)", unit.Name, skipReason or "?"))
	end
	-- 퍼펫: 퍼펫티어 바로 뒤에 같은 번호의 스킬로 행동한다(공격 외 행동이면 1번, 스킬을 못 쓰면 호흡)
	if unit.ClassId == "Puppeteer" and unit.Alive and state.Outcome == "Ongoing" then
		local index = if acted and unit.SkillIndex <= 3 then unit.SkillIndex else 1
		GridBattle.PuppetsAct(state, unit, index, random)
	end
	state.Round.Next += 1
	GridBattle.NextActor(state)
	return true, if acted then nil else skipReason, acted
end

-- 이 유닛이 이번 턴 방어 상태인가: 가드를 골랐거나, 결투사 방어 태세(공격 태세가 꺼짐)
function GridBattle.IsDefending(state: State, id: string): boolean
	local unit = state.Units[id]
	if not unit then
		return false
	end
	local chosen: { string } = { unit.Chosen :: any }
	if state.Draw then
		table.insert(chosen, state.Stances[id] :: any)
		for _, action in state.Actions do
			if action.Kind == "Use" and action.Unit == id then
				local skill = cardSkill(state, action)
				table.insert(chosen, action.SkillId or (skill and skill.Id) :: any)
			end
		end
	end
	for _, skillId in chosen do
		if skillId == "Guard" then
			return true
		end
		for _, skill in BattleSkills.DuelistDefense() do
			if skill.Id == skillId then
				return true
			end
		end
	end
	return unit.ClassId == "Duelist" and BattleStatus.Stack(unit.Status, ClassResources.STANCE_ATTACK) <= 0
end

-- QTE 없는 맞음 등급: 방어 상태(가드를 골랐거나 결투사 방어 태세)면 Partial(×0.5), 아니면 Fail(×1.0 전부).
-- 2026-11-08 사용자: "가드는 상황에 따라서 살리려면 필요할 수도 있어서 다시 부활시켜줘." — 총괄이 잠깐 뺐던 절반 감소를 되살림.
-- 가드 기술 자체의 받는 피해 −70% 와 겹친다(가드 고른 유닛 = ×0.5 × 0.3 = ×0.15).
function GridBattle.DefendGrade(state: State, id: string): QteDefinitions.Grade
	return if GridBattle.IsDefending(state, id) then "Partial" else "Fail"
end

--[[
	이 예고에 맞을 아군 Id 목록(적 차례와 준비 화면이 같이 쓴다).
	  나눠 맞는 공격(Share): 칸에 아무도 없으면 산 아군 모두
	  월 필그림: 옆 칸 아군이 맞을 공격을 한 턴에 한 번 대신 맞는다. used 에 쓴 유닛을 적는다
]]
function GridBattle.EnemyVictims(state: State, enemy: Unit, index: number, used: { [string]: string }): { string }
	local victims = GridBattle.ThreatenedAllies(state, enemy, index)
	local skill = GridBattle.EnemySkill(enemy, index)
	if skill.Share and #victims == 0 then
		for _, ally in allyUnits(state) do
			table.insert(victims, ally.Id)
		end
		return victims
	end
	if not state.Draw or skill.Damage <= 0 or skill.Share then
		return victims
	end
	for _, pilgrim in allyUnits(state) do
		if pilgrim.ClassId ~= "WallPilgrim" or pilgrim.NoCover or used[pilgrim.Id] or table.find(victims, pilgrim.Id) or GroggyGauge.IsStunned(pilgrim.Groggy) then
			continue
		end
		local at = BattleGrid.CellOf(state.Grid, pilgrim.Id)
		for slot, id in victims do
			local cell = BattleGrid.CellOf(state.Grid, id)
			if at and cell and state.Units[id].ClassId ~= "WallPilgrim" and not state.Units[id].Summon and math.abs(at.X - cell.X) + math.abs(at.Y - cell.Y) == 1 then
				used[pilgrim.Id] = id
				victims[slot] = pilgrim.Id
				break
			end
		end
	end
	return victims
end

-- 돌진(Shove)에 맞은 유닛이 밀려날 칸: 적에게서 먼 쪽으로 한 칸. 판 끝이거나 뒤가 막혔으면(받쳐 주는 아군 포함) nil
function GridBattle.ShoveCell(state: State, id: string): { number }?
	local cell = BattleGrid.CellOf(state.Grid, id)
	if cell and BattleGrid.IsEnabled(state.Grid, "Ally", cell.X + 1, cell.Y) and not BattleGrid.Occupant(state.Grid, "Ally", cell.X + 1, cell.Y) then
		return { cell.X + 1, cell.Y }
	end
	return nil
end

-- 뒤에 선 유닛부터(앞 유닛이 물러설 자리가 나게)
local function backFirst(state: State, ids: { string }): { string }
	local list = table.clone(ids)
	table.sort(list, function(a, b)
		local ca, cb = BattleGrid.CellOf(state.Grid, a), BattleGrid.CellOf(state.Grid, b)
		local xa, xb = if ca then ca.X else 0, if cb then cb.X else 0
		return xa > xb or (xa == xb and a < b)
	end)
	return list
end

--[[
	지금 자리 그대로 적 차례가 오면 벌어질 일(준비 화면): 누가 몇 번 맞나 · 누가 어디로 밀리나 · 월 필그림이 누구 대신 맞나.
	밀린 자리에서 다음 공격을 맞는 것까지 센다. 판을 잠깐 옮겨 보고 되돌린다. 회피 확률·이번 턴 아군 카드가 바꿀 일은 모른다.
]]
function GridBattle.Foresee(state: State): { Hits: { [string]: number }, Load: { [string]: number }, Shoves: { any }, Covers: { [string]: string } }
	-- Load = 맞을 공격의 기본 위력 합(방어·보정·치명 전, 봇이 자리를 고를 때 본다)
	local out = { Hits = {} :: { [string]: number }, Load = {} :: { [string]: number }, Shoves = {} :: { any }, Covers = {} :: { [string]: string } }
	if state.Outcome ~= "Ongoing" then
		return out
	end
	local home: { [string]: { number } } = {}
	local seen: { [string]: number } = {}
	for order, enemyId in state.Planned do
		seen[enemyId] = (seen[enemyId] or 0) + 1
		local enemy = state.Units[enemyId]
		if not enemy or not enemy.Alive then
			continue
		end
		local victims = GridBattle.EnemyVictims(state, enemy, seen[enemyId], out.Covers)
		local skill = GridBattle.EnemySkill(enemy, seen[enemyId])
		local part = if not skill.Share then 1 elseif #GridBattle.ThreatenedAllies(state, enemy, seen[enemyId]) > 0 then 1 / #victims else 0.5
		for _, id in victims do
			out.Hits[id] = (out.Hits[id] or 0) + 1
			out.Load[id] = (out.Load[id] or 0) + (if skill.Damage > 0 then (enemy.Power + skill.Damage) * (skill.Scale or 1) * part else 0)
		end
		if state.Draw and skill.Shove then
			for _, id in backFirst(state, victims) do
				local cell = BattleGrid.CellOf(state.Grid, id) :: BattleGrid.Cell
				local to = if GridBattle.DefendGrade(state, id) == "Fail" then GridBattle.ShoveCell(state, id) else nil
				table.insert(out.Shoves, { Id = id, By = enemyId, Order = order, X = cell.X, Y = cell.Y, ToX = to and to[1], ToY = to and to[2] })
				if to then
					home[id] = home[id] or { cell.X, cell.Y }
					BattleGrid.Place(state.Grid, id, "Ally", to[1], to[2])
				end
			end
		end
	end
	for id in home do
		BattleGrid.Remove(state.Grid, id)
	end
	for id, cell in home do
		BattleGrid.Place(state.Grid, id, "Ally", cell[1], cell[2])
	end
	return out
end

-- 갈라진 땅: 지난 턴에 갈라진 칸에 서 있으면 다치고(이 피해로는 쓰러지지 않는다) 땅이 메워진다. EndTurn 이 부른다
function GridBattle.SettleCracks(state: State)
	local kept, hits = {}, {}
	for _, crack in state.Cracks or {} do
		if crack.Turn >= state.Turn then
			table.insert(kept, crack)
			continue
		end
		local id = BattleGrid.Occupant(state.Grid, "Ally", crack.X, crack.Y)
		local unit = if id then partyAlly(state, id) else nil
		if unit then
			local taken = damageUnit(state, unit, unit.MaxHealth * GridBattle.CRACK_HURT, "True", false)
			table.insert(hits, { Id = unit.Id, Damage = taken })
			pushLog(state, string.format("%s — 갈라진 땅에 빠져 %d 피해", unit.Name, taken))
		end
	end
	state.Cracks = kept
	if #hits > 0 then
		pushEvent(state, { Kind = "Ground", Hits = hits })
	end
end

--[[
	적 행동을 한 번에 해소한다(파티 전투 — QTE 없음). 예고한 순서대로, 예고 칸에 선 아군 유닛 전부에게
	ResolveDodgeFor(Fail / 방어 유닛은 Partial). 자동 패링·회피 확률(BeforeTaken)은 그대로 굴러간다.
	돌려주는 값: { Enemy, Index, Target(아군 Id), Taken, Grade } 목록. rng 는 쓰지 않는다(엔진 난수) — 자리만 둔 인자.
]]
function GridBattle.ResolveEnemyPhase(
	state: State,
	_rng: (() -> number)?
): { { Enemy: Unit, Index: number, Target: string, Taken: number, Grade: string } }
	local results = {}
	local seen: { [string]: number } = {}
	local covers: { [string]: string } = {}
	for _, enemyId in table.clone(state.Planned) do
		seen[enemyId] = (seen[enemyId] or 0) + 1
		local index = seen[enemyId]
		local enemy = state.Units[enemyId]
		if state.Outcome ~= "Ongoing" then
			break
		end
		if enemy and enemy.Alive then
			local covered = table.clone(covers)
			local victims = GridBattle.EnemyVictims(state, enemy, index, covers)
			for pilgrimId, id in covers do
				if not covered[pilgrimId] then
					pushLog(state, string.format("%s — %s 대신 맞음", state.Units[pilgrimId].Name, state.Units[id].Name))
				end
			end
			-- 맞는 순서도 행동 순서와 같게. 단 마리오네트는 그 퍼펫티어보다 먼저 맞는다(「간극」이 마리오네트의 회피를 본다)
			local order = GridBattle.ActionOrder(state)
			local rank: { [string]: number } = {}
			for _, victimId in victims do
				rank[victimId] = table.find(order, victimId) or 99
			end
			for _, victimId in victims do
				local marionette = state.Units[victimId].Marionette
				if marionette and marionette.Owner ~= victimId and rank[marionette.Owner] then
					rank[marionette.Owner] = math.max(rank[marionette.Owner], rank[victimId] + 0.5)
				end
			end
			table.sort(victims, function(a, b)
				return rank[a] < rank[b] or (rank[a] == rank[b] and a < b)
			end)
			local evadedFor: { [string]: boolean } = {}
			;(state :: any).Counters = {}
			local plan: any = enemy.Plans and enemy.Plans[index]
			local planSkill = plan and BattleSkills.ById(plan.SkillId)
			local worm = planSkill ~= nil and (planSkill.Worm ~= nil or planSkill.Big == true) and not plan.Canceled and not GroggyGauge.IsStunned(enemy.Groggy)
			if planSkill and planSkill.Share then
				plan.Share = if #GridBattle.ThreatenedAllies(state, enemy, index) > 0 then 1 / #victims else 0.5
			end
			-- 큰 공격이 친 빈칸은 갈라진다(누가 맞아 주면 멀쩡하다)
			local cracks = state.Cracks or {}
			for _, c in if state.Draw and worm and planSkill.Crack then GridBattle.PlanThreatCells(state, enemy, index) else {} do
				if BattleGrid.IsEnabled(state.Grid, "Ally", c[1], c[2]) and not BattleGrid.Occupant(state.Grid, "Ally", c[1], c[2]) then
					table.insert(cracks, { X = c[1], Y = c[2], Turn = state.Turn })
				end
			end
			state.Cracks = cracks
			local shoved: { [string]: boolean } = {}
			local seq = state.EventSeq
			for _, victimId in victims do
				if state.Outcome ~= "Ongoing" or not enemy.Alive then
					break
				end
				local victim = state.Units[victimId]
				local grade = GridBattle.DefendGrade(state, victimId)
				-- 「간극」: 마리오네트가 이 공격을 회피했는데 자신은 못 했다면 퍼펫티어가 대신 회피한다
				if evadedFor[victimId] and victim.ClassId == "Puppeteer" and not victim.Summon and grade ~= "Success" then
					grade = "Success"
					pushLog(state, string.format("%s — 「간극」: 마리오네트를 따라 피했다", victim.Name))
				end
				state.LastDefendGrade = nil
				local ok, _, taken = GridBattle.ResolveDodgeFor(state, enemyId, victimId, grade, index)
				if ok and state.LastDefendGrade == "Success" and victim.Marionette and victim.Marionette.Owner ~= victimId then
					evadedFor[victim.Marionette.Owner] = true
				end
				if ok then
					table.insert(results, { Enemy = enemy, Index = index, Target = victimId, Taken = taken or 0, Grade = grade })
				end
				shoved[victimId] = ok and grade == "Fail" and state.LastDefendGrade ~= "Success" and victim.Alive or nil
			end
			-- 돌진: 맞은 유닛을 한 칸 민다. 가드했거나 피했거나 뒤가 막혔으면 버틴다
			for _, id in if state.Draw and GridBattle.EnemySkill(enemy, index).Shove then backFirst(state, victims) else {} do
				local to = if shoved[id] then GridBattle.ShoveCell(state, id) else nil
				if to then
					BattleGrid.Place(state.Grid, id, "Ally", to[1], to[2])
					for _, ev in state.Events do
						if ev.Seq > seq and ev.Kind == "EnemyAttack" and ev.Actor == enemyId and ev.TargetId == id then
							ev.Push = { X = to[1], Y = to[2] }
						end
					end
				end
			end
			-- 샌드웜: 화면이 어느 칸을 몇 번째로 치는지 안다. 아무도 안 맞아도 헛치는 연출은 나온다
			if worm then
				local hit = false
				for _, ev in state.Events do
					if ev.Seq > seq and ev.Kind == "EnemyAttack" and ev.Actor == enemyId then
						ev.Strike, ev.Cells, hit = index, plan.Cells, true
					end
				end
				if not hit then
					pushEvent(state, { Kind = "Cast", Actor = enemyId, SkillId = plan.SkillId, Strike = index, Cells = plan.Cells })
				end
			end
			flushCounters(state)
		end
	end
	return results
end

-- 안 골랐을 때 쓰는 기본 공격 Id(ResolveUnitSkill 과 같은 기준: 목록에서 적을 치는 첫 기술, 지원기 제외). 준비 화면 미리보기용
function GridBattle.BasicSkillId(state: State, id: string): string?
	return withUnit(state, id, function()
		local list = GridBattle.SkillList(state)
		local basic = list[1]
		for _, skill in list do
			if skill.Range ~= "Supporting" and not (skill.Shape and skill.Shape.TargetSide == "Ally") then
				basic = skill
				break
			end
		end
		return basic and basic.Id
	end) :: string?
end

--[[
	미리보기: 유닛이 (skillId 생략 = 고른 스킬 → 기본 공격) 쓸 때 칠할 칸 — 판정(ResolveSkill)과 같은 aimLane 을 쓴다.
	homing 생략 = 그 유닛의 지금 유도 여부. 돌려주는 값: { SkillId, Lane(첫 모양이 겨누는 행), Motions = 모양마다 { {Side,X,Y} } }
]]
function GridBattle.PreviewCells(state: State, id: string, skillId: string?, homing: boolean?): any
	local unit, cell = state.Units[id], BattleGrid.CellOf(state.Grid, id)
	if not unit or not cell then
		return nil
	end
	return withUnit(state, id, function()
		local list = GridBattle.SkillList(state)
		local skill = list[1]
		local want = skillId or unit.Chosen
		if want then
			for _, candidate in list do
				if candidate.Id == want then
					skill = candidate
				end
			end
		end
		local on = if homing == nil then unit.Homing == true else homing
		local grow = GridBattle.AllyGrowCount(state, skill)
		local motions = {}
		local lane = cell.Y
		for index, shape in BattleSkills.AllShapes(skill, GridBattle.Shots(state, skill)) do
			local shapeLane = aimLane(state, cell.Y, shape, on, unit.HomingTarget)
			if index == 1 then
				lane = shapeLane
			end
			local cells = {}
			for _, c in BattleSkills.Cells(state.Grid, "Ally", shapeLane, shape, grow, cell.X) do
				table.insert(cells, { Side = c.Side, X = c.X, Y = c.Y })
			end
			table.insert(motions, cells)
		end
		return { SkillId = skill.Id, Lane = lane, Motions = motions }
	end)
end

--=== 보스: 칼리스토 ===--
--[[
	히든 보스 칼리스토(2026-10-31 사용자 사양 — "밸런스는 모르니 사양 그대로"). 정의 EnemyDefinitions.Callisto, 스킬 BattleSkills Callisto*.
	사람 모양: 적 칸 하나에 서서 매 턴 칸을 옮겨 다닌다(줄 공격이면 아군이 선 줄로). 디버그와 달리 부위·판 기믹이 없다.

	아군에게 거는 것(ClassResources · Keywords). "방어력 N% 감소"는 [받는 피해량] +N%, "공격력 N% 감소"는 [가하는 피해량] −N%.
	  [성위]   특수 화상. 1스택당 받는 피해 +1%(보정값 "성위"를 스택에 맞춰 다시 건다), 15스택이면 사라지고 [뭇별]
	  [뭇별]   특수 화상. 받는 피해 +20% · 가하는 피해 −10%, 5턴(보정값 기한 = 스택 숫자). 다시 얻으면 5턴부터
	  [고찰]   특수 도발. 받는 피해 +20%, 턴 끝마다 화상 1. `심베라즈마`가 지운다(1페이즈를 넘기면 지운다)
	  [심베라즈마]·[칼춤 상처]  받는 피해 +20% · +15%. 사양에 기한이 없어 DEBUFF_TURNS 로 정함
	칼리스토 자신: [작은 곰 자리](1페이즈 체력 50% 미만 — 턴 끝에 본다) · 그날의 기억(화상 피해 ×2 — EndTurn 지속 피해)

	행동 박자(사양에 없어 정함 — EnemyDefinitions Pages[].Moves 의 When 과 맞출 것)
	  1페이즈  1번 → 2번 → 3번 자리를 한 턴에 하나씩, [작은 곰 자리]면 바퀴 끝에 4번(아스트로 세시)
	           1번 = 홀수 바퀴 파라티리시 / 짝수 바퀴 세시 파라티리시 · 2번 = 고찰이 있으면 심베라즈마 아니면 트로히아 ·
	           3번 = 뭇별이 있거나 성위 6 이상이면 미크리 아르크토스 하라시 아니면 신데시 톤 아스트론
	  2페이즈  북두칠성 고정(메갈리 아르크토스) → 알코르가 없으면 소환 → 장판이 없으면 알리오스 → 페크다(성위 4↑·뭇별) → 메라크 →
	           메그레즈(알카이드가 있으면) → 평타 수많은 성위 아래 파묻혀. 재사용 대기는 사양 숫자
	  3페이즈  첫 턴 뭇별 아래에 잠기리(장판 10턴) → 인위적 별자리(재사용 4) → 쏟아지는 뭇별(재사용 2) → 둘 다 대기 중이면 공명적 성위
	연타(Strikes)는 예고를 그 수만큼 줄 세워 한 번씩 따로 회피한다(대기열이 계획 번호로 집는다).

	2페이즈 성위 품은 자(2026-10-31 같은 날 사양)
	  [두베]     1스택당 받는 피해 +2%(최대 20, 보정값 "두베")         [알카이드]  특수 화상, 턴 끝 스택 × 3 피해(최대 15, 이 효과로 안 죽음)
	  [미자르]   알코르가 살아 있는 동안 턴 끝마다 알카이드 1           알코르      적 칸에 서는 소환체(공격 없음, 체력 = 2페이즈 체력 × ALCOR_RATIO)
	  알리오스 장판  아군 필드 5턴, 턴 끝마다 피해 5 · 두베 1 · 성위 2
	  타들어가는 성위  턴 시작(= 턴 끝 마지막)에 아군 화상을 수치와 상관없이 알카이드 1 + 두베 1 로 바꿈
	  성위 품은 자  그 턴 공격이 한 번도 맞지 않으면 자신에게 [성위 - 점멸](효과는 사양 대기 — 쌓기만)
	  칠성군(체력 65% 미만)  북두칠성 일곱 별이 하나씩 [성위 - 칠성] 1 — 스킬 넷(알리오스·메그레즈·페크다·메라크)을 쓸 때 +
	           [두베]·[알카이드]·[미자르]를 걸 때. 별마다 북두칠성 전까지 한 번(조율자 칠성과 같은 짜임 — 스킬 넷만으로는 7에 못 닿는다)
	  메갈리 아르크토스  칠성 7 이면 다음 턴 북두칠성으로 고정, 쓰면 칠성·별 초기화
]]
local SEONGWI_MAX = 15
local MUTBYEOL_TURNS = 5
local CALLISTO_DEBUFF_TURNS = 3
local URSA_RATIO = 0.5
local FIELD_TURNS = 10
-- 장판: 아군 최대 체력 5% · 칼리스토 최대 체력 10%(잊혀져가는 성위) 고정 피해
local FIELD_ALLY, FIELD_SELF = 0.05, 0.10
-- 뭇별의 시선(1페이즈): 뭇별이 있는 대상에게 주는 피해 +15%
local GAZE_BONUS = 0.15
-- 2페이즈: 칠성군 켜지는 체력 · 알코르 체력(2페이즈 체력의 비율 — 사양에 없어 정함) · 알리오스 장판 턴 · 칠성 상한
local CHILSEONG_RATIO = 0.65
-- 궁극기를 반드시 쓰는 페이즈 턴(1페이즈 4번째(첫 바퀴 끝) · 2페이즈 6번째)
local ULT_FORCE_TURN_P1, ULT_FORCE_TURN_P2 = 4, 6
local ALCOR_RATIO = 0.1
local ALIOTH_TURNS = 5
local SEVEN_MAX = 7
-- 칠성군: [성위 - 칠성]을 주는 스킬(북두칠성·평타·소환은 빠진다)
local SEVEN_SKILLS = { CallistoAlioth = true, CallistoMegrez = true, CallistoPhecda = true, CallistoMerak = true }
--[[
	겨누는 방식(2026-10-31 사용자: "턴 중에 플레이어가 칸을 바꿔도 공격이 그 칸으로 이동하게" · "별 칸은 3~4개만").
	  Seek       추적 — 노린 아군이 어디로 옮겨도 따라가 맞는다. 별자리 칸 3~4개가 깔린다:
	               파티  노린 아군이 별자리 칸 위면 별 밖의 다른 아군을 찾아간다(callistoSeek)
	               솔로  찾아갈 사람이 없어 그대로 맞지만, 올라서는 순간 최대 체력 STAR_HEAL 회복 + [별빛 가호](이번 턴 받는 피해 −STAR_GUARD)
	  All        아군 칸 전부(별자리 칸 없음 — 장판·던지기·궁극기) · TrackRow/TrackColumn  맞는 순간 서 있는 행·열
	별자리 칸에서 턴을 마치면 [성위] LURE_SEONGWI — 별 밑에 숨은 값.
]]
local CALLISTO_FORM: { [string]: string } = {
	CallistoSlash = "Seek",
	CallistoPhoto = "Seek",
	CallistoTrohia = "Seek",
	CallistoSymberasma = "Seek", -- 2026-11-07 십자 유도기(고찰 붙잡힌 대상을 쫓음)
	CallistoSynthesis = "Seek",
	CallistoArktos = "All",
	CallistoAstro = "All",
	CallistoResonance = "Seek",
	CallistoArtificial = "Seek",
	CallistoShower = "Seek",
	CallistoSubmerge = "All",
	CallistoBuried = "Seek",
	CallistoAlioth = "All",
	CallistoMegrez = "Seek",
	CallistoPhecda = "Seek", -- 2026-11-07 사용자: 알리오스는 전체 광역, 다른 스킬 둘은 유도기(총괄 판단: 페크다·메라크)
	CallistoMerak = "Seek",
	CallistoDipper = "All",
	CallistoKenos = "All",
}
GridBattle.CALLISTO_FORM = CALLISTO_FORM

-- 피해 없는 기술에 맞은 유닛에게 "0" 대신 띄울 효과 글(2026-11-08 사용자: 0 이 뜨는 게 이상하다). 사건 Hits 의 Note 로 간다
local CALLISTO_NOTE: { [string]: string } = {
	CallistoPhoto = "[고찰]",
	CallistoSymberasma = "던짐",
	CallistoArktos = "[뭇별]",
}
--[[
	2026-11-07 사용자: "전체 범위를 가진 스킬들중 전체기가 아니어도 될 것 같은걸 각각 십자, X자 범위로 해서 유도기로 만들어줘".
	Seek 유도기 가운데 모양이 있는 것: 쫓는 대상 칸 기준 모양(십자 3개 / 줄·열·3×3·단일 9개, 판 밖은 잘림). 대상이 움직이면 모양도 따라가고
	맞는 건 그 모양 안에 선 아군 모두. 전체로 남은 것: 잠기리·알리오스·북두칠성·케노스(+ 고정 칸 렌즈 9칸·아스트로 세시 3×3).
]]
local CALLISTO_SHAPE: { [string]: string } = {
	-- 십자 유지 3개(2026-11-07 총괄 정정)
	CallistoPhoto = "Cross",
	CallistoSymberasma = "Cross",
	CallistoMegrez = "Cross",
	-- 나머지 아홉은 3a62a86 이전 원래 모양 — 대상 기준으로만 칠하고 맞는다(판 전체 아님)
	CallistoSlash = "Row",
	CallistoSynthesis = "Row",
	CallistoResonance = "Row",
	CallistoBuried = "Row",
	CallistoTrohia = "Square",
	CallistoArtificial = "Square",
	CallistoShower = "Column",
	CallistoPhecda = "Single",
	CallistoMerak = "Single",
}
GridBattle.CALLISTO_SHAPE = CALLISTO_SHAPE

-- (cx, cy) 기준 모양 칸(판 밖 잘림): Cross 십자 5 · X X자 5 · Row 선 행 · Column 선 열 · Square 3×3 · Single 1칸
local function shapeCells(kind: string, cx: number, cy: number, width: number, height: number): { { number } }
	local cells = {}
	for x = 1, width do
		for y = 1, height do
			local dx, dy = math.abs(x - cx), math.abs(y - cy)
			local inside = if kind == "Cross" then dx + dy <= 1
				elseif kind == "X" then dx == dy and dx <= 1
				elseif kind == "Row" then y == cy
				elseif kind == "Column" then x == cx
				elseif kind == "Square" then dx <= 1 and dy <= 1
				else dx == 0 and dy == 0
			if inside then
				table.insert(cells, { x, y })
			end
		end
	end
	return cells
end
GridBattle.ShapeCells = shapeCells
-- 별자리 칸에서 턴을 마치면 얻는 [성위]
local LURE_SEONGWI = 2
GridBattle.LURE_SEONGWI = LURE_SEONGWI
-- 솔로 별자리 칸: 올라서면 최대 체력의 STAR_HEAL 회복 · [별빛 가호] 이번 턴 받는 피해 −STAR_GUARD(사양에 수치 없음 — 정함)
local STAR_HEAL, STAR_GUARD = 0.2, 0.3
local STAR_GUARD_TURNS = 2 -- 2026-11-01 질문 1-C
GridBattle.STAR_HEAL, GridBattle.STAR_GUARD = STAR_HEAL, STAR_GUARD

local function stackOf(unit: Unit, id: string): number
	return BattleStatus.Stack(unit.Status, id)
end

-- [성위] 스택만큼 받는 피해 보정을 다시 건다
local function syncSeongwi(unit: Unit)
	BattleStatus.RemoveBySource(unit.Status, "성위")
	local n = stackOf(unit, ClassResources.SEONGWI)
	if n > 0 then
		BattleStatus.AddModifier(unit.Status, "DamageTaken", n * 0.01, -1, "성위")
	end
end

-- 기한 있는 디버프 하나(같은 이름이면 새로 건다). 스택 = 남은 턴(상태 아이콘 숫자)
local function timedDebuff(unit: Unit, id: string, source: string, turns: number, mods: { { any } })
	BattleStatus.RemoveBySource(unit.Status, source)
	for _, m in mods do
		BattleStatus.AddModifier(unit.Status, m[1], m[2], turns, source)
	end
	unit.Status.Stacks[id] = turns
end

local function giveMutbyeol(state: State, unit: Unit)
	BattleStatus.SpendAll(unit.Status, ClassResources.SEONGWI)
	syncSeongwi(unit)
	timedDebuff(unit, ClassResources.MUTBYEOL, "뭇별", MUTBYEOL_TURNS, { { "DamageTaken", 0.2 }, { "DamageDealt", -0.1 } })
	pushLog(state, unit.Name .. " — [뭇별] (방어력 −20% · 공격력 −10%, 5턴)")
end

local function addSeongwi(state: State, unit: Unit, n: number)
	if n <= 0 then
		return
	end
	BattleStatus.AddStack(unit.Status, ClassResources.SEONGWI, n)
	if stackOf(unit, ClassResources.SEONGWI) >= SEONGWI_MAX then
		giveMutbyeol(state, unit)
	else
		syncSeongwi(unit)
	end
end

local function setGochal(unit: Unit, on: boolean)
	BattleStatus.RemoveBySource(unit.Status, "고찰")
	BattleStatus.SpendAll(unit.Status, ClassResources.GOCHAL)
	if on then
		unit.Status.Stacks[ClassResources.GOCHAL] = 1
		BattleStatus.AddModifier(unit.Status, "DamageTaken", 0.2, -1, "고찰")
	end
end

-- 칠성군(2·3페이즈 체력 65% 미만): 알리오스·메그레즈·페크다·메라크를 쓸 때마다 [성위 - 칠성] 1(2026-11-01 질문 11-A — 스킬마다 한 번
-- 제한 없음, 같은 스킬로 여러 번). 7 이면 다음 턴 북두칠성 고정
local function sevenStar(state: State, c: CallistoState, unit: Unit, _star: string)
	if c.Page < 2 or c.Dipper or not unit.Alive or unit.Health >= unit.MaxHealth * CHILSEONG_RATIO then
		return
	end
	BattleStatus.AddStack(unit.Status, ClassResources.SEVEN, 1, SEVEN_MAX)
	local n = stackOf(unit, ClassResources.SEVEN)
	pushLog(state, string.format("칠성군 — 별 하나가 빛난다 ([성위 - 칠성] %d/%d)", n, SEVEN_MAX))
	if n >= SEVEN_MAX then
		c.Dipper = true
		pushLog(state, "메갈리 아르크토스 — 다음 턴 북두칠성")
	end
end

-- [두베] 스택만큼 받는 피해 보정(1스택당 +2%)을 다시 건다
local function addDubhe(_state: State, _c: CallistoState, _unit: Unit, ally: Unit, n: number)
	BattleStatus.AddStack(ally.Status, ClassResources.DUBHE, n, ClassResources.Cap(ClassResources.DUBHE))
	BattleStatus.RemoveBySource(ally.Status, "두베")
	local stacks = stackOf(ally, ClassResources.DUBHE)
	if stacks > 0 then
		BattleStatus.AddModifier(ally.Status, "DamageTaken", stacks * 0.02, -1, "두베")
	end
end

local function addAlkaid(_state: State, _c: CallistoState, _unit: Unit, ally: Unit, n: number)
	BattleStatus.AddStack(ally.Status, ClassResources.ALKAID, n, ClassResources.Cap(ClassResources.ALKAID))
end

local function alcorAlive(state: State, c: CallistoState): Unit?
	local alcor = c.AlcorId and state.Units[c.AlcorId]
	return if alcor and alcor.Alive then alcor else nil
end

-- 성위는 떠돌이, 갈 곳 잃은 아이를 바로잡아: 적 칸 빈 곳에 알코르(공격 없음)를 세우고 아군에게 [미자르]
local function summonAlcor(state: State, c: CallistoState, unit: Unit, ally: Unit, rng: () -> number)
	local page = (EnemyDefinitions.Get("Callisto").Pages or {})[2]
	local health = math.max(1, math.floor((if page then page.Health else 8000) * c.HealthScale * ALCOR_RATIO))
	c.AlcorCount += 1
	local id = "alcor" .. c.AlcorCount
	state.Units[id] = {
		Id = id,
		Name = "알코르",
		Side = "Enemy",
		DefId = "Alcor",
		Health = health,
		MaxHealth = health,
		Power = 0,
		Groggy = GroggyGauge.New(),
		Taunt = 0,
		Status = BattleStatus.New(),
		Faith = 0,
		Stamina = 0,
		MaxStamina = 0,
		SkillIndex = 1,
		Alive = true,
		Cooldowns = {},
	}
	local placed = false
	for _ = 1, 24 do
		if BattleGrid.Place(state.Grid, id, "Enemy", math.floor(rng() * state.Grid.Width) + 1, math.floor(rng() * state.Grid.Height) + 1) then
			placed = true
			break
		end
	end
	for x = 1, state.Grid.Width do
		for y = 1, state.Grid.Height do
			if not placed then
				placed = BattleGrid.Place(state.Grid, id, "Enemy", x, y)
			end
		end
	end
	c.AlcorId = id
	-- 아군 진형 대칭 자리(같은 x·y — 가운데 선을 사이에 두고 마주봄)에 쌍둥이 알코르. 내가 서 있으면 가장 가까운 빈 칸
	removeAlcorTwin(state)
	local at = BattleGrid.CellOf(state.Grid, id)
	if at then
		local twinId = id .. "_twin"
		local twin = table.clone(state.Units[id])
		twin.Id, twin.Twin, twin.Status, twin.Groggy = twinId, true, BattleStatus.New(), GroggyGauge.New()
		local best, bestD = nil, math.huge
		for x = 1, state.Grid.Width do
			for y = 1, state.Grid.Height do
				local d = math.abs(x - at.X) + math.abs(y - at.Y)
				if d < bestD and not BattleGrid.Occupant(state.Grid, "Ally", x, y) then
					best, bestD = { x, y }, d
				end
			end
		end
		if best then
			state.Units[twinId] = twin
			BattleGrid.Place(state.Grid, twinId, "Ally", best[1], best[2])
			c.AlcorTwinId = twinId
		end
	end
	BattleStatus.AddStack(ally.Status, ClassResources.MIZAR, 1, 1)
	pushLog(state, string.format("%s — 알코르를 불러냈다 (체력 %d, 아군 진형에 쌍둥이) · %s에게 [미자르]", unit.Name, health, ally.Name))
end

--[[
	2026-11-06 개선안 3절 R2: 평타 2연속이면 다음 턴은 재사용 대기가 1 이하 남은 기술을 대기 해제하고 쓴다.
	평타(수많은 성위 아래 파묻혀·공명적 성위)가 아니면 연속 수를 0 으로.
]]
-- 쿨타임이 +2 늘어(2026-11-06) 평타 3연속이 다시 나와 R2 가 풀어 주는 남은 쿨을 1 → 2 이하로 넓혔다
local R2_RELIEF = 2
local function callistoBasics(c: CallistoState, id: string?)
	if id == nil then
		if (c.Basics or 0) >= 2 then
			for key, left in c.Cooldowns do
				if left <= R2_RELIEF then
					c.Cooldowns[key] = 0
				end
			end
		end
	else
		c.Basics = if id == "CallistoBuried" or id == "CallistoResonance" then (c.Basics or 0) + 1 else 0
	end
end

-- 2페이즈 우선순위(위에서부터 쓸 수 있는 첫 기술) · 3페이즈 돌림판 순서
local P2_CHAIN = { "CallistoAlcor", "CallistoAlioth", "CallistoPhecda", "CallistoMerak", "CallistoMegrez" }
local P3_MIX = { "CallistoArtificial", "CallistoShower", "CallistoAlioth", "CallistoMerak", "CallistoAlcor", "CallistoPhecda", "CallistoMegrez" }

-- 이번 턴 쓸 스킬(행동 박자 — 위 설명). 고르면서 바퀴·자리·재사용 대기를 넘긴다
local function callistoPick(state: State, c: CallistoState, unit: Unit, ally: Unit): string
	if c.Page >= 2 then
		callistoBasics(c, nil)
	end
	c.PageTurns = (c.PageTurns or 0) + 1
	--[[
		궁극기 보장(2026-11-06 사용자: "궁극기 쓰는 걸 본 적이 없다"). 아스트로 세시는 [작은 곰 자리](체력 50%)가 있어야, 북두칠성은 [성위 - 칠성] 7 이
		있어야 나와서 빨리 잡으면 한 번도 안 나왔다. 1페이즈는 [작은 곰 자리]를 얻은 다음 턴(늦어도 4번째 턴), 2페이즈는 6번째 턴까지 못 썼으면 반드시 쓴다.
		(3페이즈의 궁극기 구실은 첫 턴 뭇별 아래에 잠기리 — 이미 반드시 쓴다)
	]]
	if c.Page == 1 and not c.UltUsed and (c.UltNext or c.PageTurns >= ULT_FORCE_TURN_P1) then
		c.UltNext, c.UltUsed = nil, true
		BattleStatus.AddStack(unit.Status, ClassResources.URSA_MINOR, 1, 1)
		return "CallistoAstro"
	end
	if c.Page >= 2 and not c.UltUsed and not c.Dipper and c.PageTurns >= ULT_FORCE_TURN_P2 then
		c.Dipper = true
		pushLog(state, "메갈리 아르크토스 — 일곱 별이 다 차기 전에 북두칠성이 떨어진다")
	end
	--[[
		2페이즈 이상: 3페이즈는 2페이즈 기술을 전부 함께 쓴다(2026-11-07 사용자: "3페이즈에선 2페이즈때 썼던 패턴들을 다 쓸 수 있게도 해줘").
		3페이즈 차례 = 잠기리(첫 턴) → 북두칠성(고정되면) → 돌림판[인위적 별자리 · 쏟아지는 뭇별 · 알리오스 · 메라크 · 알코르 · 페크다 · 메그레즈] → 평타.
		3페이즈는 케노스 두 번(4턴)을 빼면 5~6번밖에 못 골라서 한 줄 우선순위로 하면 앞 몇 개만 반복한다 — 돌림판으로 한 번씩 돌게 한다
		(쓸 수 없는 칸[쿨타임·조건]은 건너뜀). 2페이즈는 옛 우선순위 그대로.
		재사용 대기는 한 장부를 같이 쓰고, 칠성·북두칠성·궁극기 보장(6번째 턴)도 2페이즈와 같은 규칙. 평타는 3페이즈에서 두 가지를 번갈아.
	]]
	if c.Page >= 2 then
		local cd = c.Cooldowns
		local id
		if c.Page >= 3 and not c.Opened then
			c.Opened = true
			id = "CallistoSubmerge"
		elseif c.Dipper then
			-- 메갈리 아르크토스: 고정된 북두칠성 — 쓰면 칠성·별 초기화
			id = "CallistoDipper"
			c.UltUsed = true
			c.Dipper, c.StarFrom = false, {}
			c.DipperBonus = 0.1 * stackOf(unit, ClassResources.BLINK)
			BattleStatus.SpendAll(unit.Status, ClassResources.BLINK)
			BattleStatus.SpendAll(unit.Status, ClassResources.SEVEN)
		else
			local function ready(k: string): boolean
				if (cd[k] or 0) > 0 then
					return false
				elseif k == "CallistoAlcor" then
					return not alcorAlive(state, c)
				elseif k == "CallistoAlioth" then
					return c.Aliot <= 0
				elseif k == "CallistoPhecda" then
					return stackOf(ally, ClassResources.SEONGWI) >= 4 or stackOf(ally, ClassResources.MUTBYEOL) > 0
				elseif k == "CallistoMegrez" then
					return stackOf(ally, ClassResources.ALKAID) > 0
				end
				return true
			end
			local list = if c.Page >= 3 then P3_MIX else P2_CHAIN
			for i = 0, #list - 1 do
				local at = ((if c.Page >= 3 then c.Mix or 0 else 0) + i) % #list + 1
				if ready(list[at]) then
					id = list[at]
					if c.Page >= 3 then
						c.Mix = at
					end
					break
				end
			end
			if not id then
				id = if c.Page >= 3 and c.PageTurns % 2 == 0 then "CallistoResonance" else "CallistoBuried"
			end
		end
		local skill = BattleSkills.ById(id)
		if skill and skill.BossCooldown then
			cd[id] = skill.BossCooldown
		end
		if SEVEN_SKILLS[id] then
			sevenStar(state, c, unit, id)
		end
		callistoBasics(c, id)
		return id
	end
	local id
	if c.Slot >= 4 then
		id = "CallistoAstro"
		c.UltUsed = true
	elseif c.Slot == 1 then
		id = if c.Cycle % 2 == 1 then "CallistoPhoto" else "CallistoSlash"
	elseif c.Slot == 2 then
		id = if stackOf(ally, ClassResources.GOCHAL) > 0 then "CallistoSymberasma" else "CallistoTrohia"
	else
		local ripe = stackOf(ally, ClassResources.MUTBYEOL) > 0 or stackOf(ally, ClassResources.SEONGWI) >= 3 -- 2026-11-06 R1: 6 → 3
		id = if ripe then "CallistoArktos" else "CallistoSynthesis"
	end
	if c.Slot == 3 and stackOf(unit, ClassResources.URSA_MINOR) > 0 then
		c.Slot = 4
	elseif c.Slot >= 3 then
		c.Slot, c.Cycle = 1, c.Cycle + 1
	else
		c.Slot += 1
	end
	return id
end

local function allCells(state: State): { { number } }
	local cells = {}
	for x = 1, state.Grid.Width do
		for y = 1, state.Grid.Height do
			table.insert(cells, { x, y })
		end
	end
	return cells
end

local function hasCell(list: { { number } }, x: number, y: number): boolean
	for _, c in list do
		if c[1] == x and c[2] == y then
			return true
		end
	end
	return false
end

-- list 의 칸 가운데 (x, y) 에서 맨해튼 d 칸 안에 있는 게 있나
local function nearAny(list: { { number } }, x: number, y: number, d: number): boolean
	for _, c in list do
		if math.abs(c[1] - x) + math.abs(c[2] - y) <= d then
			return true
		end
	end
	return false
end

--[[
	별자리 칸 3~4개: 아군이 선 칸과 그 바로 옆은 빼고(옮겨야 닿게) 서로 붙지 않게 흩는다. 자리가 모자라면 붙여서라도,
	그래도 모자라면 아군 바로 옆까지 쓴다(아군이 선 칸은 끝까지 뺀다).
]]
local function pickStars(state: State, rng: () -> number): { { number } }
	local taken = {}
	for _, a in GridBattle.Allies(state) do
		local at = BattleGrid.CellOf(state.Grid, a.Id)
		if at then
			table.insert(taken, { at.X, at.Y })
		end
	end
	local pool, spare = {}, {}
	for x = 1, state.Grid.Width do   -- 알코르 쌍둥이처럼 아군 진형에 선 것의 칸도 뺀다
		for y = 1, state.Grid.Height do
			local who = BattleGrid.Occupant(state.Grid, "Ally", x, y)
			if who and not (state.Units[who] and state.Units[who].Side == "Ally") then
				table.insert(taken, { x, y })
			end
		end
	end
	for _, c in allCells(state) do
		if not nearAny(taken, c[1], c[2], 1) then
			table.insert(pool, c)
		elseif not nearAny(taken, c[1], c[2], 0) then
			table.insert(spare, c)
		end
	end
	for _, list in { pool, spare } do
		for i = #list, 2, -1 do
			local j = math.floor(rng() * i) + 1
			list[i], list[j] = list[j], list[i]
		end
	end
	local want = if rng() < 0.5 then 3 else 4
	local stars = {}
	for _, c in pool do
		if #stars < want and not nearAny(stars, c[1], c[2], 1) then
			table.insert(stars, c)
		end
	end
	for _, list in { pool, spare } do
		for _, c in list do
			if #stars < want and not hasCell(stars, c[1], c[2]) then
				table.insert(stars, c)
			end
		end
	end
	return stars
end

--[[
	추적 공격이 찾아갈 아군 Id(2026-10-31 사용자: "파티에선 별 칸으로 옮기면 다른 플레이어를 찾아가게").
	노린 아군이 별자리 칸 위면 별 밖에 선 다른 아군 중 가장 가까운 쪽(같으면 Id 순) — 별 밖에 아무도 없으면(솔로면 늘) 노린 아군 그대로.
]]
local function callistoSeek(state: State, plan: any): string
	local stars = (state.Callisto and state.Callisto.Lure) or {}
	local target = plan.TargetId or plan.Target or state.PrimaryId
	local at = BattleGrid.CellOf(state.Grid, target)
	if not at or not hasCell(stars, at.X, at.Y) then
		return target
	end
	local best, bestD = nil, math.huge
	for _, a in targetableAllies(state) do
		local c = BattleGrid.CellOf(state.Grid, a.Id)
		if a.Id ~= target and c and not hasCell(stars, c.X, c.Y) then
			local d = math.abs(c.X - at.X) + math.abs(c.Y - at.Y)
			if d < bestD then
				best, bestD = a.Id, d
			end
		end
	end
	return best or target
end

--[[
	칼리스토 이동(2026-11-01 질문 5-A — 비숍 대각선 말고 아무 빈 칸으로). 행을 노리는 스킬이면 그 행의 빈 칸을 먼저 고른다.
]]
local function callistoMove(state: State, rng: () -> number, unit: Unit, wantRow: number?)
	local from = BattleGrid.CellOf(state.Grid, unit.Id)
	if not from or BattleStatus.Stack(unit.Status, ClassResources.BIND) > 0 then -- 8번: 묶인 적은 제자리
		return
	end
	local options, preferred = {}, {}
	for x = 1, state.Grid.Width do
		for y = 1, state.Grid.Height do
			if not (x == from.X and y == from.Y) and not BattleGrid.Occupant(state.Grid, "Enemy", x, y) then
				table.insert(options, { x, y })
				if wantRow and y == wantRow then
					table.insert(preferred, { x, y })
				end
			end
		end
	end
	local pool = if #preferred > 0 then preferred else options
	if #pool > 0 then
		local pick = pool[math.floor(rng() * #pool) + 1]
		BattleGrid.Move(state.Grid, unit.Id, pick[1], pick[2])
	end
end

--[[
	2026-11-06 개선안 1·2절: 추적을 끄고 예고 때 칸을 정하는 기술. (칸 목록, 빛 칸 목록?)을 돌려준다 — 없으면 판 전체 형태.
	  렌즈 노린 아군 열과 양옆 열(9) · 아스트로 세시 둘레 3×3 · (알리오스·북두칠성은 2026-11-07 판 전체 — 알리오스는 사용자 "전체광역기로", 페크다·메라크는 유도기) ·
	  케노스 빛 칸 6칸(앞 열1~2 · 가운데 3~4 · 뒤 5~6 중 무작위)을 뺀 12칸이 위험 칸
]]
local function callistoZone(state: State, _rng: () -> number, id: string, here: { X: number, Y: number }): ({ { number } }?, { { number } }?)
	local width, height = state.Grid.Width, state.Grid.Height
	local cells = {}
	if id == "CallistoArktos" then
		local x0 = math.clamp(here.X - 1, 1, math.max(1, width - 2))
		for x = x0, math.min(width, x0 + 2) do
			for y = 1, height do
				table.insert(cells, { x, y })
			end
		end
	elseif id == "CallistoAstro" then
		for x = math.max(1, here.X - 1), math.min(width, here.X + 1) do
			for y = math.max(1, here.Y - 1), math.min(height, here.Y + 1) do
				table.insert(cells, { x, y })
			end
		end
	-- 북두칠성은 2026-11-07 사용자: "북두칠성 스킬이 전체 타격기면 좋겠어" — 국자 7칸을 빼고 CALLISTO_FORM "All"(판 전체)로 돌아간다
	else
		return nil, nil
	end
	return cells, nil
end

--[[
	케노스 아스테리스모스 피니셔(2026-11-06 밤 기획 B절). 체력 70%·30% 이하에서 1번씩(쿨 없음, 30% 는 강화판) 두 턴:
	  턴 A 시작 도발(Cast — 피해 없음) → 끝 탑로프(Cast) → 턴 B 예고 다이브·파워밤 두 개 → 끝 다이브(핀 폴이면 끌어내림).
	판정 우선순위 핀 폴(취소) → 빛 칸(무피해) → 로프(열 1·6: 다이브 −75% · 파워밤·성위 없음) → 일반(다이브 40/45 + 성위 4 → 파워밤 +20)
]]
local FINISHER_RATIO_1, FINISHER_RATIO_2 = 0.7, 0.3
local FINISHER_PIN_LOSS = 0.03
local FINISHER_ROPE_CUT = 0.75
local FINISHER_DIVE, FINISHER_DIVE_STRONG = 40, 45
local GIMMICK_MIN_TAKEN = 0.15 -- 기믹·가드·가호가 겹쳐도 받는 피해는 원래의 15% 밑으로 안 내려간다

-- 빛 칸: 6칸(앞/가운데/뒤 두 열 중 하나) 또는 강화판 4칸(2열 × 2행 무작위)
local function finisherSafe(state: State, rng: () -> number, strong: boolean): { { number } }
	local width, height = state.Grid.Width, state.Grid.Height
	local safe = {}
	if strong then
		local x0 = math.floor(rng() * (width - 1)) + 1
		local y0 = math.floor(rng() * (height - 1)) + 1
		for x = x0, x0 + 1 do
			for y = y0, y0 + 1 do
				table.insert(safe, { x, y })
			end
		end
	else
		local band = math.max(1, width // 3)
		local first = math.floor(rng() * 3) * band + 1
		for x = first, first + band - 1 do
			for y = 1, height do
				table.insert(safe, { x, y })
			end
		end
	end
	return safe
end

-- 로프 칸(양 끝 열)
local function ropeCells(state: State): { { number } }
	local rope = {}
	for _, x in { 1, state.Grid.Width } do
		for y = 1, state.Grid.Height do
			table.insert(rope, { x, y })
		end
	end
	return rope
end

local function allyOnRope(state: State): boolean
	local at = BattleGrid.CellOf(state.Grid, state.AllyId)
	return at ~= nil and (at.X == 1 or at.X == state.Grid.Width)
end

--[[
	피니셔 한 턴의 예고(callistoPlan 이 3페이즈에서 먼저 부른다). 돌려주는 값 = 이번 턴 예고를 이걸로 끝냈나.
	  추락 스턴 중이면 쉰다 · 진행 중 턴 B 면 다이브·파워밤 · 조건이 차면 턴 A 도발(Cast)
]]
local function callistoFinisherPlan(state: State, rng: () -> number, unit: Unit, c: CallistoState, planned: { Unit }, target: Unit): boolean
	if (c.Stun or 0) > 0 then
		c.Stun -= 1
		pushLog(state, unit.Name .. " — 추락한 충격으로 이번 턴 움직이지 못한다")
		return true
	end
	local f = c.Finisher
	if not f then
		local count = c.FinisherCount or 0
		if not c.Opened or count >= 2 or unit.Health > unit.MaxHealth * (if count == 0 then FINISHER_RATIO_1 else FINISHER_RATIO_2) then
			return false
		end
		f = { Stage = 1, Safe = {}, Strong = count == 1, Pin = 0, Pinned = false, Failed = false }
		f.Safe = finisherSafe(state, rng, f.Strong)
		c.Finisher = f
		c.FinisherStarts = (c.FinisherStarts or 0) + 1
		c.Lure = nil
		pushLog(state, string.format("%s — 케노스 아스테리스모스%s! (도발 → 탑로프 → 다이브) · 빛 칸 %d칸", unit.Name, if f.Strong then " 강화" else "", #f.Safe))
		pushEvent(state, { Kind = "Cast", Actor = unit.Id, SkillId = "CallistoKenos", Safe = f.Safe, Strong = f.Strong })
		return true
	end
	-- 턴 B: 위험 칸 = 빛 칸을 뺀 나머지
	local danger = {}
	for _, cell in allCells(state) do
		if not hasCell(f.Safe, cell[1], cell[2]) then
			table.insert(danger, cell)
		end
	end
	local rope = ropeCells(state)
	c.Lure = nil
	local plans = {}
	for k, id in { "CallistoKenosDive", "CallistoKenosBomb" } do
		table.insert(plans, { SkillId = id, Cells = danger, Safe = f.Safe, Rope = rope, Strong = f.Strong, Strike = k, Target = target.Id, TargetId = target.Id })
		table.insert(state.Planned, unit.Id)
	end
	unit.Plans = plans
	unit.Plan = plans[1]
	table.insert(planned, unit)
	pushLog(state, string.format("%s — 상공에서 다이브 예고 (빛 칸 %d칸 · 로프 열 1·%d)", unit.Name, #f.Safe, state.Grid.Width))
	return true
end

--[[
	칼리스토 예고: 칸을 옮기고(줄 공격이면 아군이 선 줄의 앞쪽 세 칸 가운데, 아니면 아무 빈 칸) 스킬을 고르고,
	연타면 그 수만큼 예고를 줄 세운다.
]]
local function callistoPlan(state: State, rng: () -> number, unit: Unit, c: CallistoState, planned: { Unit })
	-- 파티: 이번 공격이 노릴 아군(도발 최대 → rng, 예고 때 정해 Plan.TargetId 로 보인다). 솔로는 늘 그 하나
	local ally = pickTarget(state, rng)
	local here = if ally then BattleGrid.CellOf(state.Grid, ally.Id) else nil
	unit.Plans, unit.Plan = nil, nil
	if not ally or not ally.Alive or not here then
		return
	end
	if c.Page >= 3 and callistoFinisherPlan(state, rng, unit, c, planned, ally) then
		return
	end
	local id = callistoPick(state, c, unit, ally)
	local skill = BattleSkills.ById(id)
	if not skill then
		return
	end
	if id == "CallistoAlcor" then
		-- 소환은 공격이 아니라 곧바로 일어난다(플레이어 차례에 알코르를 잡을 수 있게). 연출은 "Cast" 사건
		summonAlcor(state, c, unit, ally, rng)
		pushEvent(state, { Kind = "Cast", Actor = unit.Id, SkillId = id, Summon = c.AlcorId })
		return
	end
	local zone, safe = callistoZone(state, rng, id, here)
	if c.Page >= 2 then
		c.Swing = { Hit = false }
		if id == "CallistoAlioth" then
			c.Aliot = ALIOTH_TURNS
			c.AliothCells = nil -- 판 전체 장판(2026-11-07) — 턴 끝 피해는 서 있는 곳과 상관없이 모두에게
			pushLog(state, string.format("알리오스 — 판 전체에 장판 %d턴", ALIOTH_TURNS))
		end
	end
	local form = CALLISTO_FORM[id] or "All"
	callistoMove(state, rng, unit, if form == "TrackRow" then here.Y else nil)
	local count = math.max(1, skill.Strikes or 1)
	-- 추적이면 별자리 칸을 깐다. 칸은 늘 판 전체(추적·행열은 맞는 순간 정해진다 — EnemyThreatensAlly)
	-- 별 칸은 모든 공격에(질문 3-A — 판 전체·행열도). 추적은 파티면 다른 아군을 찾아가고, 판 전체·행열은 파티면 별 위 사람이 빠진다
	-- 케노스는 빛 칸이 별 칸 구실을 한다(별 칸·솔로 회복·가호 없음)
	c.Lure = if id == "CallistoKenos" then nil else pickStars(state, rng)
	c.StarUsed = nil
	local shape = CALLISTO_SHAPE[id]
	local cells = if shape then shapeCells(shape, here.X, here.Y, state.Grid.Width, state.Grid.Height) else zone or allCells(state)
	local track = if form == "TrackRow" and zone == nil then "Row" elseif form == "TrackColumn" then "Column" else nil
	local plans = {}
	for k = 1, count do
		table.insert(plans, { SkillId = id, Cells = cells, Track = track, Strike = k, Seek = form == "Seek" or nil, Shape = shape, Shelter = (form ~= "Seek" and zone == nil) or nil, Safe = safe, Target = ally.Id, TargetId = ally.Id })
		table.insert(state.Planned, unit.Id)
	end
	unit.Plans = plans
	unit.Plan = plans[1]
	table.insert(planned, unit)
	pushLog(state, string.format("%s — %s 예고%s", unit.Name, skill.Name, if #plans > 1 then string.format(" (%d연타)", #plans) else ""))
end

--[[
	칼리스토 공격 한 번의 위력(회피·막기·치명·받는 피해 보정 전). fixed 가 있으면 그 값을 고정 피해로 그대로(장판).
]]
-- 추적 공격 기믹(BattleSkills Gimmick)의 조건을 지금 채웠나
local function callistoGimmickMet(state: State, c: CallistoState, gimmick: { Id: string }): boolean
	local id = gimmick.Id
	if id == "Struck" then
		return c.Struck == true
	elseif id == "Stand" then
		return not state.Moved
	elseif id == "TwinStruck" then
		return if alcorAlive(state, c) then c.StruckAlcor == true else c.Struck == true
	elseif id == "Edge" then
		return allyOnRope(state)
	end
	return false
end

local function callistoBase(c: CallistoState, ally: Unit, skill: BattleSkills.Skill): (number, number?)
	if skill.Id == "CallistoSubmerge" then
		return 0, ally.MaxHealth * FIELD_ALLY
	end
	if skill.Id == "CallistoKenosDive" then
		return (if c.Finisher and c.Finisher.Strong then FINISHER_DIVE_STRONG else FINISHER_DIVE) * c.PowerScale, nil
	end
	local mutbyeol = stackOf(ally, ClassResources.MUTBYEOL) > 0
	local base = skill.Damage
	-- 신데시 톤 아스트론(성위가 있으면)·페크다(뭇별이 있으면) +30%
	local plus30 = (skill.Id == "CallistoSynthesis" and stackOf(ally, ClassResources.SEONGWI) > 0) or (skill.Id == "CallistoPhecda" and mutbyeol)
	if plus30 then
		base *= 1.3
	elseif skill.Id == "CallistoArktos" then
		base = if mutbyeol then 40 else 0
	elseif skill.Id == "CallistoAstro" and mutbyeol then
		base *= 1.4
	elseif skill.Id == "CallistoMegrez" then
		base *= 1 + 0.02 * stackOf(ally, ClassResources.ALKAID)
	elseif skill.Id == "CallistoDipper" then
		-- 알카이드(최대 +20%) · 점멸(질문 10 — 고를 때 쓴 스택마다 +10%)
		base *= (1 + math.min(0.2, 0.05 * stackOf(ally, ClassResources.ALKAID))) * (1 + (c.DipperBonus or 0))
	end
	if c.Page == 1 and mutbyeol then
		base *= 1 + GAZE_BONUS
	end
	return base * c.PowerScale, nil
end

--[[
	맞은 뒤 효과(ResolveDodge 가 피해를 넣은 다음). 회피(Success)한 공격은 아무것도 안 건다 —
	피해 없는 회피 불가 스킬(사진·멱살·렌즈·장판)은 늘 걸린다(결투사가 패리해도).
]]
local function callistoOnHit(state: State, c: CallistoState, unit: Unit, ally: Unit, skill: BattleSkills.Skill, grade: string, first: boolean)
	local landed = grade ~= "Success" or (skill.Inflicts == true and skill.Damage <= 0)
	if not landed or not ally.Alive then
		return
	end
	local id = skill.Id
	local mutbyeol = stackOf(ally, ClassResources.MUTBYEOL) > 0
	local seongwi = stackOf(ally, ClassResources.SEONGWI)
	if c.Swing and grade ~= "Success" then
		c.Swing.Hit = true
	end
	if id == "CallistoMegrez" then
		addDubhe(state, c, unit, ally, 3)
	elseif id == "CallistoPhecda" then
		if not mutbyeol and seongwi > 0 then
			giveMutbyeol(state, ally)
		end
	elseif id == "CallistoMerak" then
		addAlkaid(state, c, unit, ally, if mutbyeol then 6 else 3)
		addDubhe(state, c, unit, ally, if mutbyeol then 4 else 1)
	elseif id == "CallistoSlash" then
		if mutbyeol then
			BattleStatus.AddBurn(ally.Status, 6)
		else
			-- 맞받아치기 기믹을 채웠으면 [성위] 안 걸림(2026-11-06 사용자 답)
			if not (skill.Gimmick and callistoGimmickMet(state, c, skill.Gimmick)) then
				addSeongwi(state, ally, 2)
			end
			BattleStatus.AddBurn(ally.Status, 4)
		end
	elseif id == "CallistoPhoto" then
		setGochal(ally, true)
		BattleStatus.AddBurn(ally.Status, 4)
		pushLog(state, ally.Name .. " — [고찰] (방어력 −20%, 턴마다 화상 1)")
	elseif id == "CallistoTrohia" then
		if mutbyeol then
			BattleStatus.AddBurn(ally.Status, 3)
		else
			addSeongwi(state, ally, 1)
		end
	elseif id == "CallistoSymberasma" then
		setGochal(ally, false)
		timedDebuff(ally, ClassResources.SYMBERASMA, "심베라즈마", CALLISTO_DEBUFF_TURNS, { { "DamageTaken", 0.2 } })
		pushLog(state, ally.Name .. " — 고찰이 지워지고 [심베라즈마] (방어력 −20%)")
		-- 사양 "멱살을 잡고 찍은 뒤 내던진다": 아군을 3칸 넘게 떨어진 칸으로 던지고, 다음 턴 [묶임](질문 6-A — 묶임 공통 규칙·면역)
		c.BindNext = true
		c.BindUnits = c.BindUnits or {}
		c.BindUnits[ally.Id] = true
		local at = BattleGrid.CellOf(state.Grid, ally.Id)
		if at then
			local far = {}
			for _, cell in allCells(state) do
				if math.abs(cell[1] - at.X) + math.abs(cell[2] - at.Y) >= 3 and not BattleGrid.Occupant(state.Grid, "Ally", cell[1], cell[2]) then
					table.insert(far, cell)
				end
			end
			if #far > 0 then
				local to = far[math.floor(nextRandom(state) * #far) + 1]
				BattleGrid.Move(state.Grid, ally.Id, to[1], to[2])
			end
		end
	elseif id == "CallistoSynthesis" then
		if seongwi > 0 then
			BattleStatus.AddBurn(ally.Status, 5)
		end
	elseif id == "CallistoArktos" then
		if not mutbyeol and seongwi > 0 then
			giveMutbyeol(state, ally)
		end
		if stackOf(unit, ClassResources.URSA_MINOR) > 0 then
			BattleStatus.AddBurn(ally.Status, 5)
		end
	elseif id == "CallistoAstro" then
		if seongwi > 0 then
			timedDebuff(ally, ClassResources.BLADE_SCAR, "칼춤 상처", CALLISTO_DEBUFF_TURNS, { { "DamageTaken", 0.15 } })
		end
	elseif id == "CallistoArtificial" then
		addSeongwi(state, ally, 4)
	elseif id == "CallistoKenosDive" then
		if not allyOnRope(state) then
			addSeongwi(state, ally, 4)
		end
	elseif id == "CallistoShower" then
		addSeongwi(state, ally, 1)
	elseif id == "CallistoSubmerge" then
		-- 아군 몫(최대 체력 5%)은 ResolveDodge 가 이미 넣었다. 칼리스토 몫(10%)과 남은 장판 턴
		c.Field = FIELD_TURNS - 1
		c.FieldTurn = state.Turn
		-- 칼리스토 몫은 공격당 한 번(맞은 아군이 여럿이어도)
		local lost = if first then damageUnit(state, unit, unit.MaxHealth * FIELD_SELF, "True", true) else 0
		pushLog(state, string.format("뭇별 아래에 잠기리 — 장판 %d턴 · 칼리스토도 %d 잃음(잊혀져가는 성위)", FIELD_TURNS, lost))
	end
end

--[[
	솔로에서 별자리 칸에 올라서면(2026-10-31 사용자): 최대 체력 STAR_HEAL 회복 + [별빛 가호] 이번 턴 받는 피해 −STAR_GUARD. 한 턴 한 번.
	파티면 이 보상 대신 추적 공격이 다른 아군을 찾아간다(callistoSeek). MoveAlly 가 부른다.
]]
function GridBattle.CallistoStar(state: State)
	local c = state.Callisto
	local ally = state.Units[state.AllyId]
	local at = BattleGrid.CellOf(state.Grid, state.AllyId)
	if not c or c.StarUsed or not c.Lure or not ally or not ally.Alive or not at or not hasCell(c.Lure, at.X, at.Y) then
		return
	end
	if #GridBattle.Allies(state) > 1 then
		return
	end
	c.StarUsed = true
	local gained = heal(state, ally, ally.MaxHealth * STAR_HEAL)
	timedDebuff(ally, ClassResources.STAR_GUARD, "별빛 가호", STAR_GUARD_TURNS, { { "DamageTaken", -STAR_GUARD } })
	pushLog(state, string.format("별자리 칸 — 체력 %d 회복 · [별빛 가호] %d턴 받는 피해 −%d%%", gained, STAR_GUARD_TURNS, math.floor(STAR_GUARD * 100 + 0.5)))
end

--[[
	칼리스토 턴 끝(EndTurn — 지속 피해·보정값 기한을 깎은 뒤): 고찰 화상 · 남은 턴 숫자 맞추기 · 재사용 대기 ·
	장판(깐 턴 끝은 건너뜀) · [작은 곰 자리].
]]
local function callistoEndTurn(state: State, c: CallistoState)
	local unit = state.Units[c.UnitId]
	-- 파티(2026-11-08): 아군에게 쌓이는 것은 아군마다 돈다. 솔로는 한 명이라 예전 순서 그대로
	local allies = allyUnits(state, true)
	if not unit or #allies == 0 then
		return
	end
	-- 기믹 조건(이번 턴 적중)은 턴이 끝나면 비운다
	c.Struck, c.StruckAlcor = nil, nil
	-- 케노스 피니셔: 턴 A 끝 탑로프 · 턴 B 끝 끌어내림(핀 폴) 또는 다이브 마무리
	local f = c.Finisher
	if f then
		if f.Stage == 1 then
			f.Stage = 2
			if f.Pin < 1 then
				f.Failed = true
			end
			pushEvent(state, { Kind = "Cast", Actor = unit.Id, SkillId = "CallistoKenosClimb", Safe = f.Safe, Rope = ropeCells(state), Strong = f.Strong })
		else
			if f.Pinned then
				local lost = damageUnit(state, unit, unit.MaxHealth * FINISHER_PIN_LOSS, "True", true)
				c.Stun = 1
				pushLog(state, string.format("핀 폴 — 칼리스토가 추락해 %d 잃고 다음 턴 스턴", lost))
				pushEvent(state, { Kind = "Cast", Actor = unit.Id, SkillId = "CallistoKenosFall" })
			elseif not f.DiveDone then
				pushEvent(state, { Kind = "Cast", Actor = unit.Id, SkillId = "CallistoKenosDive", Safe = f.Safe, Rope = ropeCells(state), Strong = f.Strong })
			end
			c.Finisher = nil
			c.FinisherCount = (c.FinisherCount or 0) + 1
		end
	end
	for _, ally in allies do
		if ally.Alive and stackOf(ally, ClassResources.GOCHAL) > 0 then
			BattleStatus.AddBurn(ally.Status, 1)
		end
	end
	-- 별자리 칸(유도): 거기서 턴을 마쳤으면 [성위] — 피한 값
	for _, ally in allies do
		local at = BattleGrid.CellOf(state.Grid, ally.Id)
		if c.Lure and at and ally.Alive and hasCell(c.Lure, at.X, at.Y) and #GridBattle.Allies(state) <= 1 then   -- 파티면 없음(질문 2-C)
			addSeongwi(state, ally, LURE_SEONGWI)
			pushLog(state, string.format("별자리 칸 — %s [성위] %d", ally.Name, LURE_SEONGWI))
		end
	end
	c.Lure = nil
	for _, ally in allies do
		for id, source in { [ClassResources.MUTBYEOL] = "뭇별", [ClassResources.SYMBERASMA] = "심베라즈마", [ClassResources.BLADE_SCAR] = "칼춤 상처", [ClassResources.STAR_GUARD] = "별빛 가호" } do
			local left = 0
			for _, m in ally.Status.Modifiers do
				if m.Source == source then
					left = math.max(left, m.Turns)
				end
			end
			ally.Status.Stacks[id] = left
		end
	end
	for id, n in c.Cooldowns do
		c.Cooldowns[id] = math.max(0, n - 1)
	end
	if c.Field > 0 and c.FieldTurn ~= state.Turn and unit.Alive then
		c.Field -= 1
		local hurtTotal, names = 0, {}
		for _, ally in allies do
			local hurt = if ally.Alive then damageUnit(state, ally, ally.MaxHealth * FIELD_ALLY, "True", true) else 0
			hurtTotal += hurt
			table.insert(names, ally.Name)
		end
		local lost = damageUnit(state, unit, unit.MaxHealth * FIELD_SELF, "True", true)
		pushLog(state, string.format("뭇별 아래에 잠기리 — %s %d · 칼리스토 %d (장판 %d턴 남음)", table.concat(names, "·"), hurtTotal, lost, c.Field))
		pushEvent(state, { Kind = "Field", Actor = unit.Id, Ally = hurtTotal, Self = lost, Left = c.Field })
	end
	if c.Page == 1 and unit.Alive and stackOf(unit, ClassResources.URSA_MINOR) == 0 and unit.Health < unit.MaxHealth * URSA_RATIO then
		BattleStatus.AddStack(unit.Status, ClassResources.URSA_MINOR, 1, 1)
		c.UltNext = not c.UltUsed
		pushLog(state, "아들을 위한 자리 — 칼리스토가 [작은 곰 자리]를 얻었다")
	end
	-- [알카이드]: 턴 끝 스택 × 3 피해(특수 화상 — 이 효과로는 죽지 않는다). 페이즈가 바뀌어도 남는다
	for _, ally in allies do
		local alkaid = stackOf(ally, ClassResources.ALKAID)
		if alkaid > 0 and ally.Alive then
			local burnt = damageUnit(state, ally, alkaid * 3 * c.PowerScale, "True", false)
			pushLog(state, string.format("%s — 알카이드 %d (%d 피해)", ally.Name, alkaid, burnt))
		end
		-- 질문 13-A: [알카이드]·[두베]는 턴마다 1 씩 준다(두베는 받는 피해 보정도 다시)
		if alkaid > 0 then
			BattleStatus.SpendStack(ally.Status, ClassResources.ALKAID, 1)
		end
		if stackOf(ally, ClassResources.DUBHE) > 0 then
			BattleStatus.SpendStack(ally.Status, ClassResources.DUBHE, 1)
			addDubhe(state, c, unit, ally, 0)
		end
	end
	-- 심베라즈마로 던져졌으면 다음 턴 묶임(공통 묶임 풀기는 이 턴 끝 앞에서 이미 했다). BindUnits 가 있으면 그 아군만
	if c.BindNext then
		c.BindNext = nil
		local who = c.BindUnits
		c.BindUnits = nil
		for _, ally in allies do
			if ally.Alive and (who == nil or who[ally.Id]) and BattleSkillEffects.TryBind(ally.Status) then
				pushLog(state, ally.Name .. " — 내던져져 [묶임] (다음 턴 움직일 수 없다)")
			end
		end
	end
	if c.Page < 2 or not unit.Alive then
		c.Swing = nil
		return
	end
	-- 알리오스 장판: 턴이 지날 때마다 피해 5 · 두베 1 · 성위 2
	local anyAlive = false
	for _, ally in allies do
		anyAlive = anyAlive or ally.Alive
	end
	if c.Aliot > 0 and anyAlive then
		c.Aliot -= 1
		for _, ally in allies do
			if not ally.Alive then
				continue
			end
			-- 2026-11-06 개선안 2절: 장판 6칸 안에 서 있을 때만
			local standing = BattleGrid.CellOf(state.Grid, ally.Id)
			if not c.AliothCells or (standing and hasCell(c.AliothCells, standing.X, standing.Y)) then
				local hurt = damageUnit(state, ally, 5 * c.PowerScale, "Physical", true)
				addDubhe(state, c, unit, ally, 1)
				addSeongwi(state, ally, 2)
				pushLog(state, string.format("알리오스 장판 — %s %d · [두베] 1 · [성위] 2 (%d턴 남음)", ally.Name, hurt, c.Aliot))
			else
				pushLog(state, string.format("알리오스 장판 — %s 장판 밖에 서 있어 피함 (%d턴 남음)", ally.Name, c.Aliot))
			end
		end
		if c.Aliot <= 0 then
			c.AliothCells = nil
		end
	end
	for _, ally in allies do
		-- 미자르: 알코르를 그 턴에 잡지 못했으면 다음 턴 알카이드 1(알코르가 쓰러졌으면 사라진다)
		if stackOf(ally, ClassResources.MIZAR) > 0 then
			if alcorAlive(state, c) then
				addAlkaid(state, c, unit, ally, 1)
				pushLog(state, "미자르 — 알코르가 살아 있다 · [알카이드] 1")
			else
				BattleStatus.SpendAll(ally.Status, ClassResources.MIZAR)
			end
		end
		-- 타들어가는 성위: 다음 턴 시작에 화상을 수치와 상관없이 알카이드 1 + 두베 1 로
		if ally.Alive and ally.Status.Burn > 0 then
			ally.Status.Burn, ally.Status.BurnIgnore = 0, nil
			addAlkaid(state, c, unit, ally, 1)
			addDubhe(state, c, unit, ally, 1)
			pushLog(state, "타들어가는 성위 — 화상이 [알카이드] 1 · [두베] 1 로")
		end
	end
	-- 성위 품은 자: 이번 턴 공격이 한 번도 맞지 않았으면 [성위 - 점멸]
	if c.Swing and not c.Swing.Hit then
		BattleStatus.AddStack(unit.Status, ClassResources.BLINK, 1)
		pushLog(state, string.format("성위 품은 자 — 빗나갔다 · [성위 - 점멸] %d", stackOf(unit, ClassResources.BLINK)))
	end
	c.Swing = nil
end

--=== 적 턴 ===--

--[[
	진흙 웅덩이(몹 스킬 Pool): 빈 아군 칸을 pool.Cells 개, pool.Turns 턴 막는다. 칸은 난수로 고르되
	막은 뒤 안전 칸이 (산 아군 + 1)보다 적어지면 그 칸은 도로 열고 다른 칸을 본다 — 그만큼 덜 막는다.
]]
local function mudPools(state: State, rng: () -> number, enemy: Unit, pool: { Cells: number, Turns: number })
	local grid = state.Grid
	local empty: { { number } } = {}
	for x = 1, grid.Width do
		for y = 1, grid.Height do
			local deleted = state.Boss ~= nil and state.Boss.Deleted[BattleGrid.CellKey("Ally", x, y)] ~= nil
			if BattleGrid.IsEnabled(grid, "Ally", x, y) and BattleGrid.Occupant(grid, "Ally", x, y) == nil and not deleted then
				table.insert(empty, { x, y })
			end
		end
	end
	local pools = state.MudPools or {}
	state.MudPools = pools
	local made = 0
	while made < pool.Cells and #empty > 0 do
		local c = table.remove(empty, math.floor(rng() * #empty) + 1) :: { number }
		BattleGrid.SetEnabled(grid, "Ally", c[1], c[2], false)
		if GridBattle.SafeCellsEnough(state) then
			table.insert(pools, { X = c[1], Y = c[2], Turns = pool.Turns })
			made += 1
		else
			BattleGrid.SetEnabled(grid, "Ally", c[1], c[2], true)
		end
	end
	pushLog(state, string.format("%s — 진흙 웅덩이 %d칸 (%d턴)", enemy.Name, made, pool.Turns))
end

--[[
	샌드웜 예고(2026-12-26): [뼈 삼키기](줄 하나) ↔ [몰아치기](먹은 뼈 수만큼 2×2)를 번갈아. 먹은 게 없으면 삼키기만.
	2페이즈(체력 절반 이하)는 둘을 한 턴에 같이 쓴다.
	칸을 옮기는 건 턴 끝(wormEndTurn)이다 — 예고 때 옮기면 방금 솟은 자기 진영 뼈를 부술 틈이 없다.
]]
GridBattle.WORM_HUNGER = 0.5 -- 샌드웜 2페이즈: 체력이 이 비율 이하
local function wormPlan(state: State, rng: () -> number, enemy: Unit, planned: { Unit })
	local grid = state.Grid
	local gorge = BattleStatus.Stack(enemy.Status, ClassResources.GORGE)
	local last = if enemy.Plans then (enemy.Plans[1] :: any).SkillId else nil
	local hungry = enemy.Health <= enemy.MaxHealth * GridBattle.WORM_HUNGER
	local barrage = gorge > 0 and (hungry or last == "SandDevour")
	local allies = {}
	for _, ally in allyUnits(state) do
		if ally.Alive and BattleGrid.CellOf(grid, ally.Id) then
			table.insert(allies, ally)
		end
	end
	enemy.Plans, enemy.Plan = nil, nil
	if #allies == 0 then
		return
	end
	table.insert(planned, enemy)
	local plans: { any } = {}
	enemy.SkillIndex = if barrage and not hungry then 2 else 1
	enemy.Plans = plans
	-- 다음에 삼킬 줄은 몰아치는 턴에 미리 정해 보여 준다(Foretell). 앞서 정한 줄이 있으면 그 줄을 삼킨다
	local told = enemy.Foretell
	enemy.Foretell = nil
	if told and (hungry or not barrage) then
		table.insert(plans, { SkillId = "SandDevour", Strike = 1, Cells = told.Cells })
		table.insert(state.Planned, enemy.Id)
	end
	local ahead = state.Draw and barrage
	if (hungry or not barrage) and not told or ahead then
		local score: { number } = {}
		for y = 1, grid.Height do
			score[y] = rng() * 0.5
		end
		for _, bone in state.Bones or {} do
			score[bone.Y] += if bone.Side == "Ally" then 1 else 0
		end
		for _, ally in allies do
			score[(BattleGrid.CellOf(grid, ally.Id) :: BattleGrid.Cell).Y] += 0.1 -- 뼈가 같으면 사람이 많은 줄
		end
		local lane = 1
		for y = 2, grid.Height do
			lane = if score[y] > score[lane] then y else lane
		end
		local cells = {}
		for x = 1, grid.Width do
			table.insert(cells, { x, lane })
		end
		if ahead then
			enemy.Foretell = { SkillId = "SandDevour", Cells = cells }
		end
		if (hungry or not barrage) and not told then
			table.insert(plans, { SkillId = "SandDevour", Strike = 1, Cells = cells })
			table.insert(state.Planned, enemy.Id)
		end
	end
	if barrage then
		-- 아군을 돌아가며 노린다. 안전 칸이 (산 아군 + 1)보다 적어지면 앞서 때린 자리를 또 때린다
		local start = math.floor(rng() * #allies)
		for k = 1, gorge do
			local at = BattleGrid.CellOf(grid, allies[(start + k - 1) % #allies + 1].Id) :: BattleGrid.Cell
			local x0 = math.clamp(at.X - math.floor(rng() * 2), 1, grid.Width - 1)
			local y0 = math.clamp(at.Y - math.floor(rng() * 2), 1, grid.Height - 1)
			local plan = { SkillId = "SandBarrage", Strike = #plans + 1, Cells = { { x0, y0 }, { x0 + 1, y0 }, { x0, y0 + 1 }, { x0 + 1, y0 + 1 } } }
			table.insert(plans, plan)
			table.insert(state.Planned, enemy.Id)
			if #plans > 1 and not GridBattle.SafeCellsEnough(state) then
				plan.Cells = plans[#plans - 1].Cells
			end
		end
	end
	enemy.Plan = plans[1]
end

--[[
	샌드웜 턴 끝(적 공격이 다 끝난 뒤): 아군이 밟고 선 뼈 부서짐 → 공격 몫(삼킨 줄의 뼈를 먹음 / [포식] 소모) → 자기 진영에서 뼈를 가장 많이
	덮는 자리로 움직여 먹음 → 공격했으면 뼈를 새로 소환. 새 뼈는 다음 턴 끝에야 먹으므로 그동안 부술 수 있다.
]]
local function wormEndTurn(state: State)
	for _, enemy in GridBattle.AliveEnemies(state) do
		local traits = traitsOf(enemy)
		if not (traits and traits.Bones) then
			continue
		end
		local grid = state.Grid
		takeBones(state, function(bone)
			return bone.Side == "Ally" and BattleGrid.Occupant(grid, "Ally", bone.X, bone.Y) ~= nil
		end, "발밑의 뼈 %d개를 부숨")
		local stunned = GroggyGauge.IsStunned(enemy.Groggy)
		local attacked = not stunned and table.find(state.Planned, enemy.Id) ~= nil
		local eaten, struck = 0, 0
		local attacks: { [string]: boolean } = {} -- 이번 턴에 쓴 공격(2페이즈는 둘)
		for _, plan in if attacked then enemy.Plans or {} else {} :: { any } do
			attacks[plan.SkillId] = true
			if plan.SkillId == "SandDevour" then
				eaten += takeBones(state, function(bone)
					return bone.Side == "Ally" and hasCell(plan.Cells, bone.X, bone.Y)
				end)
			else
				struck += 1
			end
		end
		if struck > 0 then
			BattleStatus.SpendStack(enemy.Status, ClassResources.GORGE, struck)
		end
		local size = EnemyDefinitions.Get(enemy.DefId :: string).Block
		if size and not stunned and BattleStatus.Stack(enemy.Status, ClassResources.BIND) <= 0 then
			local best, bestCount = nil, 0
			for x = 1, grid.Width - size[1] + 1 do
				local count = 0
				for _, bone in state.Bones or {} do
					count += if bone.Side == "Enemy" and bone.X >= x and bone.X < x + size[1] then 1 else 0
				end
				if count > bestCount then
					best, bestCount = x, count
				end
			end
			if best and placeBlockAt(state, enemy, size[1], size[2], best, 1) then
				eaten += takeBones(state, function(bone)
					return bone.Side == "Enemy" and BattleGrid.Occupant(grid, "Enemy", bone.X, bone.Y) == enemy.Id
				end)
			end
		end
		if eaten > 0 then
			local now = BattleStatus.AddStack(enemy.Status, ClassResources.GORGE, eaten, ClassResources.Cap(ClassResources.GORGE))
			pushLog(state, string.format("%s — 뼈 %d개를 먹음 · [포식] %d", enemy.Name, eaten, now))
		end
		-- 땅울림: 뱃속에 든 뼈([포식])만큼 아군 모두가 피할 수 없이 아프다 — 뼈를 먹게 두면 안 되는 까닭
		local rumble = if stunned then 0 else math.floor(enemy.Power * (traits.Rumble or 0) * BattleStatus.Stack(enemy.Status, ClassResources.GORGE) * (if state.Draw then GridBattle.FOE_DAMAGE else 1) + 0.5)
		if rumble > 0 then
			pushLog(state, string.format("땅울림 — 아군 모두 %d 피해", rumble))
			local hits = {}
			for _, ally in allyUnits(state) do
				if ally.Alive then
					local taken = damageUnit(state, ally, rumble, "Physical", true)
					table.insert(hits, { Id = ally.Id, Damage = taken, Killed = not ally.Alive })
				end
			end
			pushEvent(state, { Kind = "Skill", Actor = enemy.Id, SkillId = "SandQuake", Hits = { hits } }) -- 화면은 스킬처럼 튼다(모션·숫자)
			if state.Outcome ~= "Ongoing" then
				return
			end
		end
		for _ in attacks do
			spawnBones(state, traits.Bones)
		end
	end
end

-- 큰 공격이 덮을 칸: 나눠 맞는 공격은 아무 데나 2×2, 그 밖은 아군이 가장 많이 선 3×2(같으면 난수)
function GridBattle.BigPlan(state: State, rng: () -> number, skillId: string): { SkillId: string, Cells: { { number } } }
	local grid = state.Grid
	local share = (BattleSkills.ById(skillId) :: any).Share
	local w, h = if share then 2 else 3, 2
	local best, bestScore = {}, -1
	for x = 1, grid.Width - w + 1 do
		for y = 1, grid.Height - h + 1 do
			local cells, score = {}, rng() * 0.5
			for dx = 0, w - 1 do
				for dy = 0, h - 1 do
					table.insert(cells, { x + dx, y + dy })
					score += if not share and BattleGrid.Occupant(grid, "Ally", x + dx, y + dy) then 1 else 0
				end
			end
			if score > bestScore then
				best, bestScore = cells, score
			end
		end
	end
	return { SkillId = skillId, Cells = best }
end

--[[
	적이 움직이고 **다음에 쓸 스킬을 예고한다.** 아직 때리지는 않는다.

	사양: "매 턴마다 해당 격자 내에서 움직이며". 매 턴 자리와 스킬이 바뀌어야
	라인 회피가 살아 있는 선택이 된다.

	이 함수가 플레이어 행동 **전에** 돌아야 한다. 예고를 보고 라인을 비켜서는 것이
	이 전투의 핵심 선택이기 때문이다.

	rng는 인자로 받는다 — 서버가 씨앗을 쥐고 있어야 재현·검증이 된다.
]]
function GridBattle.EnemyPlan(state: State, rng: () -> number): { Unit }
	local planned: { Unit } = {}
	state.Planned = {}
	if state.Outcome ~= "Ongoing" then
		return planned
	end
	GridBattle.DrawHands(state, rng)
	if state.Debug and state.Debug.Freeze then
		for _, enemy in GridBattle.AliveEnemies(state) do
			enemy.Plans, enemy.Plan = nil, nil
		end
		return planned
	end

	if state.Boss then
		bossPlan(state, rng, planned)
	end
	for _, enemy in GridBattle.AliveEnemies(state) do
		if enemy.Part or enemy.DefId == "Alcor" then
			-- 보스 부위는 bossPlan 이, 알코르(칼리스토 소환체)는 행동하지 않는다
			continue
		elseif GroggyGauge.IsStunned(enemy.Groggy) then
			enemy.Plans, enemy.Plan, enemy.Foretell = nil, nil, nil
			pushLog(state, string.format("%s 그로기 — 행동 불가", enemy.Name))
		elseif callistoOf(state, enemy) then
			callistoPlan(state, rng, enemy, state.Callisto :: CallistoState, planned)
		elseif enemy.DefId and (traitsOf(enemy) or {}).Bones then
			wormPlan(state, rng, enemy, planned)
		else
			-- 빈 칸을 찾을 때까지 몇 번만 시도한다. 격자가 꽉 찰 일이 없어 금방 끝난다.
			-- [도발]은 여기에 개입하지 않는다. 라인 선택은 순수하게 유지한다.
			local width = state.Grid.Width
			-- 8번(B1): [묶임] 적은 칸을 옮기지 않는다(rng 도 안 쓴다 — 묶이지 않은 적의 난수 순서 유지는 포기, 묶인 판만 달라짐)
			local pinned = BattleStatus.Stack(enemy.Status, ClassResources.BIND) > 0
			local size = if enemy.DefId then EnemyDefinitions.Get(enemy.DefId).Block else nil
			for _ = 1, if pinned then 0 else 8 do
				if size then
					-- 여러 칸 몹: 2×2 가 들어가는 왼쪽 위 칸을 고른다
					local x = math.floor(rng() * (state.Grid.Width - size[1] + 1)) + 1
					local y = math.floor(rng() * (state.Grid.Height - size[2] + 1)) + 1
					if placeBlockAt(state, enemy, size[1], size[2], x, y) then
						break
					end
					continue
				end
				local x = math.floor(rng() * width) + 1
				local y = math.floor(rng() * state.Grid.Height) + 1
				if BattleGrid.Move(state.Grid, enemy.Id, x, y) then
					break
				end
			end
			-- 왕 슬라임의 큰 공격: 세 턴에 한 번, 한 턴 앞서 칸을 정해 보여 준다(Foretell)
			local big = if state.Draw and enemy.DefId then EnemyDefinitions.Get(enemy.DefId).Big else nil
			if big then
				local told = enemy.Foretell
				enemy.Plans, enemy.Plan, enemy.Foretell = nil, nil, nil
				if told then
					enemy.Plans = { { SkillId = told.SkillId, Strike = 1, Cells = told.Cells } }
					enemy.Plan = (enemy.Plans :: any)[1]
					table.insert(planned, enemy)
					table.insert(state.Planned, enemy.Id)
					continue
				elseif state.Turn % 3 == 2 then
					enemy.Foretell = GridBattle.BigPlan(state, rng, big[state.Turn // 3 % #big + 1])
				end
			end
			-- 쿨이 도는 스킬은 뺀다(슬라임은 쿨이 없어 옛 난수 한 번 그대로)
			local list = BattleSkills.EnemyList(enemy.DefId)
			local open = {}
			for index, skill in list do
				if (enemy.Cooldowns[skill.Id] or 0) <= 0 then
					table.insert(open, index)
				end
			end
			enemy.SkillIndex = open[math.floor(rng() * math.max(#open, 1)) + 1] or 1
			local cooldown = list[enemy.SkillIndex].Cooldown
			if cooldown then
				enemy.Cooldowns[list[enemy.SkillIndex].Id] = cooldown
			end
			table.insert(planned, enemy)
			table.insert(state.Planned, enemy.Id)
		end
	end
	-- 8번(B1): 적 [묶임]은 이 예고가 끝나면 풀린다(EndTurn 은 아군만 풀어 스택이 영구로 남았다). 면역 턴은 그대로 줄어든다
	for _, enemy in GridBattle.AliveEnemies(state) do
		BattleStatus.SpendAll(enemy.Status, ClassResources.BIND)
	end
	-- 진흙 웅덩이는 예고가 다 정해진 뒤에 놓는다(안전 칸을 세려면 모든 예고가 필요하다)
	for _, enemy in planned do
		local pool = GridBattle.EnemySkill(enemy).Pool
		if pool and enemy.Alive then
			mudPools(state, rng, enemy, pool)
		end
	end
	-- [진흙]: 이번 턴을 시작한 칸을 적어 둔다(준비 단계에서 여러 번 끌어도 이 칸에서 한 칸까지)
	for _, ally in GridBattle.Allies(state) do
		local cell = BattleGrid.CellOf(state.Grid, ally.Id)
		ally.MudFrom = if cell and BattleStatus.Total(ally.Status, "Mud") > 0 then { X = cell.X, Y = cell.Y } else nil
	end
	return planned
end

--[[
	예고해 둔 공격 중 **지금 아군에게 닿는 것**만 골라낸다.

	플레이어가 이동한 **뒤에** 부른다. 예고된 라인에서 비켜섰으면 그 공격은
	여기서 빠진다 — 그게 위치로 피한다는 뜻이다.
]]
--[[
	이 예고가 **지금** 맞히는 아군 칸 {x, y} 목록. 판정(EnemyThreatensAlly)과 화면(Snapshot.ThreatCells)이 이 함수 하나를 같이 쓴다.
	  추적(Seek)  예고 때 정한 대상 아군(Plan.TargetId — 별 칸이면 다른 아군)을 따라간다: 모양이 있으면 그 아군이 선 지금 칸 둘레, 없으면 그 한 칸.
              준비 단계에서 대상이 칸을 옮기면 예고 칸도 같이 옮겨 간다(예전엔 예고 때 칸이 화면에 남아 맞는 칸과 어긋났다).
	  그 밖       예고 칸 고정(파티면 별 칸 위는 빠지고, 파워밤은 로프 열 제외)
	  예고 없음   적 스킬 모양을 그 적의 행 기준으로
]]
-- 이 적이 공격하는 줄들: 보통은 선 줄 하나, 여러 칸 몹(왕 슬라임)은 차지한 줄 모두
local function enemyLanes(enemy: Unit, cell: BattleGrid.Cell): { number }
	if not enemy.Block or enemy.Part then
		return { cell.Y }
	end
	local lanes: { number } = {}
	for _, c in enemy.Block do
		if not table.find(lanes, c[2]) then
			table.insert(lanes, c[2])
		end
	end
	table.sort(lanes)
	return lanes
end

function GridBattle.PlanThreatCells(state: State, enemy: Unit, index: number?): { { number } }
	local out: { { number } } = {}
	local cell = BattleGrid.CellOf(state.Grid, enemy.Id)
	if not cell then
		return out
	end
	local width, height = state.Grid.Width, state.Grid.Height
	local plan = planAt(enemy, index)
	if plan then
		local foeSkill = GridBattle.EnemySkill(enemy, index)
		if plan.Canceled or (foeSkill.Damage <= 0 and not foeSkill.HpRatio and not foeSkill.Inflicts) then
			return out
		end
		if plan.Seek then
			local center = BattleGrid.CellOf(state.Grid, callistoSeek(state, plan))
			if not center then
				return out
			end
			if plan.Shape then
				return shapeCells(plan.Shape, center.X, center.Y, width, height)
			end
			table.insert(out, { center.X, center.Y })
			return out
		end
		local lure = state.Callisto and state.Callisto.Lure
		local sheltered = plan.Shelter and #GridBattle.Allies(state) > 1 and lure ~= nil
		for _, c in plan.Cells do
			local skip = (sheltered and hasCell(lure :: any, c[1], c[2])) or (plan.SkillId == "CallistoKenosBomb" and (c[1] == 1 or c[1] == width))
			if not skip then
				table.insert(out, { c[1], c[2] })
			end
		end
		return out
	end
	local skill = GridBattle.EnemySkill(enemy)
	-- 피해도 거는 것도 없는 행동(진흙 웅덩이)은 닿는 칸이 없다
	if skill.Damage <= 0 and not skill.Inflicts then
		return out
	end
	local growCount = skill.GrowResource
			and BattleSkills.GrowCount(skill, BattleStatus.Stack(enemy.Status, skill.GrowResource))
		or 0
	local seenCell: { [string]: boolean } = {}
	for _, lane in enemyLanes(enemy, cell) do
		for _, shape in BattleSkills.AllShapes(skill) do
			for _, c in BattleSkills.Cells(state.Grid, "Enemy", lane, shape, growCount, cell.X) do
				local key = c.X .. "," .. c.Y
				if c.Side ~= "Enemy" and not seenCell[key] then
					seenCell[key] = true
					table.insert(out, { c.X, c.Y })
				end
			end
		end
	end
	return out
end

-- 이 예고가 닿는 아군 Id 목록(파티: 예고 칸에 선 유닛 전부). 솔로는 0~1개
function GridBattle.ThreatenedAllies(state: State, enemy: Unit, index: number?): { string }
	local hit: { string } = {}
	-- 파티 전투면 산 아군 전부, 솔로(옛 시험이 AllyId 를 바꿔 가며 보는 것 포함)는 지금 조작 중인 유닛만
	local candidates = if state.Party then allyUnits(state) else { state.Units[state.AllyId] }
	for _, summon in summonUnits(state) do
		table.insert(candidates, summon)
	end
	for _, ally in candidates do
		if ally.Alive and GridBattle.EnemyThreatensAlly(state, enemy, index, ally.Id) then
			table.insert(hit, ally.Id)
		end
	end
	return hit
end

function GridBattle.PlannedThreatList(state: State): { { Unit: Unit, Index: number, Targets: { string } } }
	local threats = {}
	if state.Outcome ~= "Ongoing" then
		return threats
	end
	-- 같은 부위가 두 번 행동하면 Planned 에 두 번 있다 — 몇 번째인지가 계획 번호
	local seen: { [string]: number } = {}
	for _, enemyId in state.Planned do
		seen[enemyId] = (seen[enemyId] or 0) + 1
		local enemy = state.Units[enemyId]
		if enemy and enemy.Alive then
			local victims = GridBattle.ThreatenedAllies(state, enemy, seen[enemyId])
			if #victims > 0 then
				table.insert(threats, { Unit = enemy, Index = seen[enemyId], Targets = victims })
			end
		end
	end
	return threats
end

--[[
	공통 안전 칸 검사기(전투 변화 2절): 예고가 다 정해진 뒤, 어느 예고에도 안 걸리고 지워진(검은 칸)·막힌 칸도 아닌 **아군 칸** 목록.
	추적(Seek) 예고는 대상을 따라가 칸으로 못 피하므로(B3) 센 칸에서 뺀다 — 즉사급엔 추적을 안 붙인다는 기본안.
	`GridBattle.SafeCellsEnough`: 안전 칸 ≥ 산 아군 수 + 1 인가(1·4·12 가 같이 쓴다).
]]
function GridBattle.SafeCells(state: State): { { number } }
	local bad: { [string]: boolean } = {}
	local seen: { [string]: number } = {}
	for _, enemyId in state.Planned do
		seen[enemyId] = (seen[enemyId] or 0) + 1
		local enemy = state.Units[enemyId]
		local plan = if enemy and enemy.Alive then planAt(enemy, seen[enemyId]) else nil
		if enemy and enemy.Alive and not (plan and (plan.Seek or GridBattle.EnemySkill(enemy, seen[enemyId]).Share)) then
			for _, c in GridBattle.PlanThreatCells(state, enemy, seen[enemyId]) do
				bad[BattleGrid.CellKey("Ally", c[1], c[2])] = true
			end
		end
	end
	local safe: { { number } } = {}
	for x = 1, state.Grid.Width do
		for y = 1, state.Grid.Height do
			local key = BattleGrid.CellKey("Ally", x, y)
			local deleted = state.Boss ~= nil and state.Boss.Deleted[key] ~= nil
			if BattleGrid.IsEnabled(state.Grid, "Ally", x, y) and not bad[key] and not deleted then
				table.insert(safe, { x, y })
			end
		end
	end
	return safe
end

function GridBattle.SafeCellsEnough(state: State): (boolean, number, number)
	local have, need = #GridBattle.SafeCells(state), #allyUnits(state) + 1
	return have >= need, have, need
end

function GridBattle.PlannedThreats(state: State): { Unit }
	local units = {}
	for _, t in GridBattle.PlannedThreatList(state) do
		table.insert(units, t.Unit)
	end
	return units
end

--[[
	적 하나의 공격이 아군에게 닿는지. 닿으면 회피/패리 QTE를 띄울 차례다.
	사양의 라인 규칙을 그대로 쓰므로, 아군이 다른 라인에 있으면 그냥 빗나간다.
]]
function GridBattle.EnemyThreatensAlly(state: State, enemy: Unit, index: number?, victimId: string?): boolean
	local victim = victimId or state.AllyId
	local cell = BattleGrid.CellOf(state.Grid, enemy.Id)
	if not cell then
		return false
	end
	-- 보스 부위: 예고 때 고른 칸에 서 있으면 맞는다(피해 없는 행동·끊긴 충전은 위협이 아니다)
	local plan = planAt(enemy, index)
	if plan then
		local here = BattleGrid.CellOf(state.Grid, victim)
		local foeSkill = GridBattle.EnemySkill(enemy, index)
		if not here or plan.Canceled or (foeSkill.Damage <= 0 and not foeSkill.HpRatio and not foeSkill.Inflicts) then
			return false
		end
		-- 맞는 칸은 PlanThreatCells 가 정한다(화면 예고와 같은 함수)
		for _, c in GridBattle.PlanThreatCells(state, enemy, index) do
			if c[1] == here.X and c[2] == here.Y then
				return true
			end
		end
		return false
	end
	local skill = GridBattle.EnemySkill(enemy)
	if skill.Damage <= 0 and not skill.Inflicts then
		return false
	end
	local growCount = skill.GrowResource
			and BattleSkills.GrowCount(skill, BattleStatus.Stack(enemy.Status, skill.GrowResource))
		or 0
	-- 모션이 여럿이면 그중 하나라도 나를 걸면 위협이다. 여러 칸 몹은 차지한 줄 모두에서 보되 한 번만 맞는다.
	for _, lane in enemyLanes(enemy, cell) do
		for _, shape in BattleSkills.AllShapes(skill) do
			for _, targetId in BattleSkills.Targets(state.Grid, "Enemy", lane, shape, growCount, cell.X) do
				if targetId == victim then
					return true
				end
			end
		end
	end
	return false
end

--[[
	적 공격에 대한 회피/패리 결과를 적용한다.

	사양: 패리 성공 시 상대 그로기가 오른다(QteDefinitions.PARRY_GROGGY_GAIN).
	Dodge 배율은 Success 0 / Partial 0.5 / Fail 1.0 — 즉 성공하면 아예 안 맞는다.
]]
--[[
	퀘이사 [중력]: 자신과 같은 행에 있지 않은 적이 공격할 때 그 적의 [가하는 피해량] −([중력])% (모든 공격, 누구를 치든).
	[중력]을 든 아군이 여럿이면 가장 센 것 하나. 여러 줄을 차지한 적은 그 줄 어디에 아군이 있어도 "같은 행"이다.
]]
local function gravityCut(state: State, enemy: Unit): number
	local at = BattleGrid.CellOf(state.Grid, enemy.Id)
	if not at then
		return 0
	end
	local lanes = enemyLanes(enemy, at)
	local cut = 0
	for _, unit in allyUnits(state) do
		local gravity = BattleStatus.Stack(unit.Status, ClassResources.GRAVITY)
		local cell = BattleGrid.CellOf(state.Grid, unit.Id)
		if gravity > 0 and cell and not table.find(lanes, cell.Y) then
			cut = math.max(cut, gravity / 100)
		end
	end
	return cut
end

--[[
	붕괴 차징 중에 맞았다(퀘이사): 차징 단계 s = 차징 스택(최대 3). 그 턴 첫 피격에만(턴당 1회):
	  ① 공격자 한 칸에 `낙하`를 재사용 대기·스테미나 없이(Counter — 질량·중력을 쓰는 낙하의 소모 효과는 나가지 않는다)
	  ② s ≥ 2: 다음 턴부터 s 턴간 [가하는 피해량] +10%(2)·+20%(3) — 같은 효과는 갱신
	  ③ s = 3 이고 공격자에게 [끌림]이 있으면 다음 턴 1턴 ([질량] ÷ 10)% [방어관통]
	반격은 state.Counters 가 있으면 모아 뒀다 flushCounters 가 쏜다(fieldStruck 과 같다).
]]
local function quasarStruck(state: State, holder: Unit, enemy: Unit)
	local level = math.min(3, BattleStatus.Stack(holder.Status, ClassResources.CHARGE))
	local loose: any = holder
	if state.Outcome ~= "Ongoing" or level <= 0 or holder.ClassId ~= "Quasar" or loose.StruckTurn == state.Turn then
		return
	end
	loose.StruckTurn = state.Turn
	if level >= 2 then
		BattleStatus.RemoveBySource(holder.Status, "붕괴 차징")
		BattleStatus.AddModifier(holder.Status, "DamageDealt", if level >= 3 then 0.2 else 0.1, level + 1, "붕괴 차징")
	end
	if level >= 3 and BattleSkillEffects.HasPull(enemy.Status) then
		BattleStatus.RemoveBySource(holder.Status, "붕괴 차징 관통")
		BattleStatus.AddModifier(holder.Status, "Pierce", math.min(1, BattleStatus.Stack(holder.Status, ClassResources.MASS) / 1000), 2, "붕괴 차징 관통")
	end
	local function shoot()
		if holder.Alive and enemy.Alive then
			withUnit(state, holder.Id, GridBattle.ResolveSkill, state, 1, "Partial", function()
				return nextRandom(state)
			end, "Infall", { Scale = 1, Counter = enemy.Id })
		end
	end
	local waiting = (state :: any).Counters
	if waiting then
		table.insert(waiting, shoot)
	else
		shoot()
	end
end

local function resolveDodgeBound(
	state: State,
	enemyId: string,
	grade: QteDefinitions.Grade,
	planIndex: number?,
	forceSkill: BattleSkills.Skill?
): (boolean, string?, number?)
	if state.Outcome ~= "Ongoing" then
		return false, "전투가 끝났습니다."
	end
	local enemy = state.Units[enemyId]
	if not enemy or not enemy.Alive or enemy.Side ~= "Enemy" then
		return false, "그런 적이 없습니다."
	end

	local ally = GridBattle.Ally(state)
	if not ally.Alive then
		return false, "쓰러진 유닛입니다."
	end
	local skill = forceSkill or GridBattle.EnemySkill(enemy, planIndex)
	-- 적 기술의 속성(사양 4-1) — 맞는 쪽 [속성 받는 피해량]·'[속성] 스킬에 피격 시' 카드가 본다
	local attr = BattleSkills.AttrOf(skill)
	-- 같은 예고가 아군 여럿에게 닿을 때 칼리스토 자기 몫(장판 자해 등)은 한 번만: 이 예고를 이미 다른 아군이 맞았나
	local hitPlan: any = if forceSkill then nil else planAt(enemy, planIndex)
	local firstVictim = true
	if hitPlan then
		for id in (hitPlan.Done or {}) do
			if id ~= ally.Id then
				firstVictim = false
			end
		end
		hitPlan.Done = hitPlan.Done or {}
		hitPlan.Done[ally.Id] = true
	end
	--[[
		2026-10-04 월 필그림 리워크 — 적이 스킬을 쓸 때:
		  [경련] 걸린 턴에 쓰면 최대 체력 3% 피해 + 그로기 게이지 10%(공격은 그대로 나간다)
		  [파상풍] 수치 1당 5% 확률로 스킬 실패(공격이 안 나간다)
	]]
	if BattleStatus.Stack(enemy.Status, ClassResources.SPASM) > 0 then
		damageUnit(state, enemy, enemy.MaxHealth * 0.01, "True", false)
		if enemy.Groggy then
			GroggyGauge.Add(enemy.Groggy, GroggyGauge.MAX * 0.1)
		end
		pushLog(state, enemy.Name .. " — 경련(최대 체력 1%, 그로기 10%)")
	end
	local tetanus = BattleStatus.Stack(enemy.Status, ClassResources.TETANUS)
	if tetanus > 0 and nextRandom(state) < tetanus * query(state, "TetanusFail", 0.05) then -- 쇠약 카드가 올린다
		pushLog(state, string.format("%s — 파상풍으로 %s 실패", enemy.Name, skill.Name))
		return true, nil, 0
	end
	local watch = if forceSkill then nil else watchBegin(state)
	--[[
		카드: 맞기 직전(배율·자동 패링 확률). 자동 패링은 QTE 를 못 막았을 때 확률로 패링으로 바꾼다
		(보정값 `AutoParry` + 카드). 궁극기·패링 불가 공격은 아직 적에게 없다.
	]]
	local before = {
		Attacker = enemy,
		Skill = skill,
		Attr = attr,
		IsSkill = true,
		Grade = grade,
		Mult = 1,
		AutoParry = BattleStatus.Total(ally.Status, "AutoParry"),
		-- 체력 스탯: 받는 피해 감소(옛 '회피 시간' 몫을 바꿈, 2026-11-08)
		StatMult = 1 - math.min((state.AllyStats.Vitality or 0) * VITALITY_TAKEN_CUT, VITALITY_TAKEN_CAP),
		-- 결투사: 궁극기·패링 불가(가드만 되는) 스킬인가 — 확정 패링·집중 자동 패링이 건너뛴다. Forced = 강제 결투 응수로 나간 공격
		Unparryable = skill.GuardOnly == true or skill.BossKind == "Ultimate" or skill.HpRatio ~= nil,
		Forced = forceSkill ~= nil,
		-- 카드가 true 로 켜면 아래 "막을 수 없는" 판정(가드만·막기 불가)을 건너뛴다 — 궁극기·패링 불가에도 먹는 자동 패링
		ForceParry = false,
		-- 적 치명타: 기본 5% · 200%(= 2 + 적의 치명타 피해량). 카드가 끈다(Crit = 0)거나 배율을 깎는다.
		-- 월 메이슨 버팀목: [벽] 5 이상인 아군은 누구든 치명타를 안 받는다(벽은 월 메이슨만 준다. 옛 카드 훅은 월 메이슨 자신만 막았다)
		Crit = if BattleStatus.Stack(ally.Status, ClassResources.WALL) >= 5 then 0 else ENEMY_CRIT + BattleStatus.Total(enemy.Status, "CritChance"),
		CritMult = BattleStatus.CritMultiplier(BattleStatus.Total(enemy.Status, "CritDamage")),
	}
	if state.Boss and (state.Boss.Tester or 0) > 0 then
		before.Mult *= TESTER_IN
	end
	-- 검수중 받는 피해 증가(서브코어-패치를 부수면 사라진다)
	if state.Boss and onChecked(state) and not state.Boss.Removed.Hurt then
		before.Mult *= CHECKING_IN
	end
	-- 보스전 버프/버그 칸: 받는 피해
	local mod = standingMod(state)
	if mod == "Buff" then
		before.Mult *= BUFF_IN
	elseif mod == "Debuff" then
		before.Mult *= DEBUFF_IN
	end
	fire(state, "BeforeTaken", before)
	grade = before.Grade
	local autoParried = before.Auto == true and grade == "Success"
	local forceParry = before.ForceParry == true and grade == "Success"
	-- 결투사는 회피가 없고 패리만 한다(2026-10-02 사용자): 패리(성공)는 피해를 PARRY_KEEP 만 받고 나머지를 공격한 쪽에
	-- 되돌린다. 회피·가드 불가 공격도 패리는 된다(가드는 안 됨)
	local parryOnly = state.AllyClassId == "Duelist"
	if skill.Unavoidable and not parryOnly then
		-- 회피·가드 불가: QTE·카드·자동 패링과 상관없이 그대로 맞는다(자리를 비켜서는 것만 답)
		grade = "Fail"
		autoParried = false
	else
		-- 합친 자동 패링 확률(보정값 + 카드 + 민첩·운 스탯)은 최대 AUTO_PARRY_CAP
		local autoChance = math.min(
			before.AutoParry + (state.AllyStats.Agility or 0) * AGILITY_AUTO_DODGE + (state.AllyStats.Luck or 0) * LUCK_AUTO_DODGE,
			AUTO_PARRY_CAP
		)
		if grade ~= "Success" and autoChance > 0 and nextRandom(state) < autoChance then
			grade = "Success"
			autoParried = true
			forceParry = true
			pushLog(state, "자동 패링")
		end
		-- 회피만 가능(가드 불가): 막음(Partial)은 실패로 친다. 보스 [루트 권한] 동안은 모든 보스 공격이 그렇다
		local noGuard = enemy.Part ~= nil and state.Boss ~= nil and bossBuffTotal(state.Boss, "NoGuard") > 0
		-- 가드만(회피 불가): 회피(성공)는 막기(부분)로 친다
		if skill.GuardOnly and grade == "Success" and not forceParry then
			grade = "Partial"
			pushLog(state, skill.Name .. " — 피할 수 없는 공격(막기만)")
		end
		if (skill.DodgeOnly or skill.Unavoidable or noGuard) and grade == "Partial" and not forceParry then
			grade = "Fail"
			pushLog(state, skill.Name .. " — 막을 수 없는 공격")
		end
	end
	local parried = parryOnly and grade == "Success"
	local multiplier = (if parried then PARRY_KEEP else QteDefinitions.Multiplier("Dodge", grade)) * math.max(0, before.Mult) * before.StatMult
	-- 칼리스토 추적 기믹(2026-11-06 사용자 답 Q3) · 피니셔 로프: 가드·별빛 가호와 곱하되 받는 피해는 원래의 GIMMICK_MIN_TAKEN 밑으로 안 내려간다
	local gimmickCut: number? = nil
	local foeCallisto = callistoOf(state, enemy)
	if foeCallisto and multiplier > 0 then
		if skill.Gimmick and callistoGimmickMet(state, foeCallisto, skill.Gimmick) then
			local def = math.max(0, 1 + BattleStatus.TakenRatio(ally.Status, "Physical", ally.Resist and ally.Resist.Physical, nil, nil, attr))
			local keep = math.max(1 - skill.Gimmick.Reduce, math.min(1, GIMMICK_MIN_TAKEN / math.max(multiplier * def, 0.0001)))
			multiplier *= keep
			gimmickCut = 1 - keep
			pushLog(state, string.format("기믹 [%s] — 피해 −%d%%", skill.Gimmick.Name, math.floor(gimmickCut * 100 + 0.5)))
		end
		if skill.Id == "CallistoKenosDive" then
			if foeCallisto.Finisher then
				foeCallisto.Finisher.DiveDone = true
			end
			if allyOnRope(state) then
				multiplier *= 1 - FINISHER_ROPE_CUT
				pushLog(state, "로프 브레이크 — 다이브 −75%")
			end
		end
	end
	if grade ~= "Success" and multiplier > 0 and before.Crit > 0 and nextRandom(state) < before.Crit then
		multiplier *= math.max(1, before.CritMult)
		pushLog(state, enemy.Name .. " 치명타")
	end
	-- 공격 한 방의 위력. 칼리스토는 공격력 0 에 사양 조건(성위·뭇별)을 먹인 값, 장판은 고정 피해(fixed)
	local callisto = callistoOf(state, enemy)
	local base: number = if skill.Damage <= 0 and skill.OnHit then 0 else enemy.Power + skill.Damage
	local fixed: number? = nil
	if callisto then
		base, fixed = callistoBase(callisto, ally, skill)
	end
	base *= (skill.Scale or 1) * ((hitPlan and hitPlan.Share) or 1) * (if state.Draw then GridBattle.FOE_DAMAGE else 1)
	--[[
		피해 공식(2026-11-02, BattleStatus "피해 계산" 절)을 적도 같이 쓴다: 스킬 기본 피해 = 공격력 + 스킬 피해, 무기·스킬 칸은 없다.
		가하는 피해량 칸 = 적에게 걸린 주는 피해 보정(광신·섬광·중력) + 보스 버프(감시식·오버클럭·커널 모드). 파상풍은 이 칸의 한 항. 공식 밖 곱연산 =
		받는 쪽 배율(회피 등급·카드·검수·버프 칸·치명타). 받는 피해량(def)은 damageUnit 이 맞는 아군 쪽 것을 넣는다.
	]]
	local boss = if enemy.Part then state.Boss else nil
	local buffs = BattleStatus.DealtTerms(enemy.Status, nil, nil, attr)
	table.insert(buffs, zoneSum(state, enemy.Id, "Dealt", attr))
	table.insert(buffs, if boss then bossBuffTotal(boss, "Damage") else 0)
	table.insert(buffs, BattleStatus.TetanusTerm(enemy.Status))
	-- 퀘이사 [중력]: 자신과 같은 행에 있지 않은 적이 공격할 때 그 적의 [가하는 피해량] −([중력])%
	table.insert(buffs, -gravityCut(state, enemy))
	-- 강제 결투 응수: 가하는 피해량 증가 항은 0 으로 친다(감소 항은 그대로)
	if BattleStatus.Total(enemy.Status, "BoostNull") > 0 then
		for index, term in buffs do
			buffs[index] = math.min(0, term)
		end
	end
	local incoming = BattleStatus.Damage({ Skill = base, Buffs = buffs, Mult = multiplier })
	-- 공격 자체의 위력(회피·막기·치명·보호막·무적을 따지기 전) — 조율자 두베가 "14 이상의 피해"를 이것으로도 센다
	local raw = BattleStatus.Damage({ Skill = base, Buffs = buffs, Mult = math.max(0, before.Mult) })
	local element: BattleStatus.Element = "Physical"
	if skill.HpRatio then
		-- 체퍼댐(궁극기): 지금 체력의 비율. 버프 칸·검수 배율은 안 먹는다(받는 쪽 등급·패리만)
		local ratio = if boss and boss.LastStand == "BlueChain" then BLUE_CHAIN_RATIO else skill.HpRatio
		incoming = ally.Health * ratio * (if parried then PARRY_KEEP else QteDefinitions.Multiplier("Dodge", grade))
		raw = ally.Health * ratio
		element = "True"
	end
	if fixed then
		-- 칼리스토 장판(뭇별 아래에 잠기리): 최대 체력 비례 고정 피해 — 회피·막기·보정 없음
		incoming, raw, element = fixed, fixed, "True"
	end
	local taken = damageUnit(state, ally, incoming, element, true, nil, attr)
	local traits = if taken > 0 then traitsOf(enemy) else nil
	if traits then
		BattleStatus.AddPoison(ally.Status, traits.Poison or 0)
		BattleStatus.AddBurn(ally.Status, traits.Burn or 0)
		if traits.Frost then
			BattleStatus.RemoveBySource(ally.Status, "서리")
			BattleStatus.AddModifier(ally.Status, "DamageDealt", -traits.Frost, 2, "서리")
		end
	end
	-- 몹 스킬이 맞히면 거는 것(피해 0 인 스킬은 닿기만 하면 건다)
	local onHit = skill.OnHit
	if onHit and (taken > 0 or skill.Damage <= 0) then
		if onHit.Spore then
			pushLog(state, string.format("%s — [포자] %d", ally.Name, BattleStatus.AddSpore(ally.Status, onHit.Spore)))
		end
		if onHit.Bleed then
			BattleStatus.AddBleed(ally.Status, onHit.Bleed)
		end
		if onHit.Mud then
			BattleStatus.RemoveBySource(ally.Status, "진흙")
			BattleStatus.AddModifier(ally.Status, "Mud", 1, 3, "진흙") -- 걸린 턴 끝에 1 줄어 다음 두 턴을 간다
			pushLog(state, string.format("%s — [진흙] 한 턴에 한 칸까지만 움직일 수 있다", ally.Name))
		end
		if onHit.CritCut then
			BattleStatus.RemoveBySource(ally.Status, skill.Name)
			BattleStatus.AddModifier(ally.Status, "CritChance", -onHit.CritCut, 3, skill.Name)
		end
	end
	if callisto then
		callistoOnHit(state, callisto, enemy, ally, skill, grade, firstVictim)
	end
	if boss and skill.NoHealTurns and taken > 0 then
		boss.NoHeal = math.max(boss.NoHeal, skill.NoHealTurns)
		pushLog(state, string.format("%s — %d턴 동안 회복 불가", skill.Name, skill.NoHealTurns))
	end
	-- 뇌지컬: 잘 피하면 보스 스테미나가 깎인다
	if boss and grade == "Success" then
		boss.Stamina = math.max(0, boss.Stamina - (if parried then BOSS_DRAIN_PARRY else BOSS_DRAIN_DODGE))
	end
	local parryBack = 0
	if parried and enemy.Alive then
		local full = BattleStatus.Damage({ Skill = base, Buffs = buffs, Mult = math.max(0, before.Mult) })
		parryBack = damageUnit(state, enemy, full * PARRY_REFLECT, "Physical", true)
	end

	if grade == "Success" then
		-- 결투사만 패리(받아넘기기)로 취급 — 적 그로기를 채운다(사양).
		-- 나머지 직업은 회피로 피해만 없앤다.
		if state.AllyClassId == "Duelist" then
			GroggyGauge.Add(enemy.Groggy, QteDefinitions.PARRY_GROGGY_GAIN)
			pushLog(
				state,
				string.format(
					"%s의 %s를 받아넘겼다 — 피해 90%% 감소·%d 되돌림 (적 그로기 +%d)",
					enemy.Name,
					skill.Name,
					parryBack,
					QteDefinitions.PARRY_GROGGY_GAIN
				)
			)
		else
			pushLog(state, string.format("%s의 %s를 회피했다", enemy.Name, skill.Name))
		end
	else
		pushLog(state, string.format("%s의 %s — %d 피해", enemy.Name, skill.Name, taken))
	end

	state.LastDefendGrade = grade
	fire(state, "Defend", { Attacker = enemy, Grade = grade, Auto = autoParried, Skill = skill, Raw = raw, Attr = attr })
	if taken > 0 then
		fire(state, "Taken", { Attacker = enemy, Damage = taken, Skill = skill, Attr = attr, IsSkill = true })
	end

	-- 아군 그로기 없음(2026-10-09 사용자: 플레이어한테 걸리는 그로기 삭제)

	pushEvent(state, {
		Kind = "EnemyAttack",
		Actor = enemy.Id,
		SkillId = skill.Id,
		Target = ally.Id,
		TargetId = ally.Id,
		Grade = grade,
		Hits = { { {
			Id = ally.Id,
			Damage = taken,
			Grade = grade,
			Killed = not ally.Alive,
			-- 기술 자체가 피해 없음(보호막·회피로 0 이 된 것이 아님)이면 효과 글
			Note = if callisto and base == 0 and not fixed and grade ~= "Success" then CALLISTO_NOTE[skill.Id] else nil,
		} } },
		Gimmick = gimmickCut,
		Reflect = parryBack,
		ReflectKilled = not enemy.Alive,
		Forced = forceSkill ~= nil or nil,
	})

	if watch then
		watchEnd(state, watch)
	end
	refreshOutcome(state)
	if grade ~= "Success" and incoming > 0 then
		fieldStruck(state, ally, enemy)
		quasarStruck(state, ally, enemy)
	end
	return true, nil, taken
end

--[[
	파티: id 아군이 맞는다(예고 칸에 선 유닛마다 한 번씩 부른다). grade 는 호출한 쪽이 정한다 —
	파티 전투는 QTE 가 없어 ResolveEnemyPhase 가 Fail(전부)/Partial(방어 선택 유닛)을 넣는다.
]]
function GridBattle.ResolveDodgeFor(
	state: State,
	enemyId: string,
	allyId: string,
	grade: QteDefinitions.Grade,
	planIndex: number?,
	forceSkill: BattleSkills.Skill?
): (boolean, string?, number?)
	local victim = state.Units[allyId]
	if not victim or victim.Side ~= "Ally" or victim.Twin then
		return false, "그런 아군이 없습니다."
	end
	-- 통째로 `:: any` 로 감싸면 첫 값만 남아 피해가 늘 0 으로 보고됐다(2026-12-27)
	local ok, why, taken = withUnit(state, allyId, resolveDodgeBound, state, enemyId, grade, planIndex, forceSkill)
	return ok :: boolean, why :: string?, taken :: number?
end

-- 솔로 호환: 지금 조작 중인 유닛(state.AllyId)이 맞는다
function GridBattle.ResolveDodge(
	state: State,
	enemyId: string,
	grade: QteDefinitions.Grade,
	planIndex: number?,
	-- 강제 결투 응수: 이 스킬을 지금 쓰게 한다(예고 없이). 스킬 안에서 도는 것이라 앞뒤 비교(watch)는 바깥 스킬이 한다
	forceSkill: BattleSkills.Skill?
): (boolean, string?, number?)
	return resolveDodgeBound(state, enemyId, grade, planIndex, forceSkill)
end

--[[
	검수 턴 끝 처리(EndTurn). 칸이 바뀌기 **전에** 어디 서 있었는지 본다.
	  1. 지난 턴에 걸린 것이 한 턴 흐른다(테스터·묶임·스테미나 빚)
	  2. 검은 칸 갱신(bossEndTurn)
	  3. 검은 칸에서 마쳤으면 검수중 값(최대 체력 4% 고정 피해 — 죽지 않음·스테미나 빚) → 다음 턴 테스터
	  4. 검수 준비중 칸에서 마쳤으면 다음 턴 묶임
]]
local function bossTurnPre(state: State, boss: BossState): { Checked: boolean, Pending: boolean }
	local ally = GridBattle.Ally(state)
	local checked, pending = onChecked(state), onPending(state)
	if (boss.Tester or 0) > 0 then
		boss.Tester = (boss.Tester :: number) - 1
		if boss.Tester == 0 and (boss.TesterShield or 0) > 0 then
			BattleStatus.AddShield(ally.Status, -math.min(ally.Status.Shield, boss.TesterShield :: number))
			boss.TesterShield = 0
		end
	end
	if (boss.Locked or 0) > 0 then
		boss.Locked = (boss.Locked :: number) - 1
	end
	if (boss.LockImmune or 0) > 0 then
		boss.LockImmune = (boss.LockImmune :: number) - 1
	end
	local debts = boss.StaminaDebt or {}
	boss.StaminaDebt = debts
	for i = #debts, 1, -1 do
		local debt = debts[i]
		debt.Turns -= 1
		if debt.Turns <= 0 then
			ally.Stamina = math.max(0, ally.Stamina - debt.Amount)
			pushLog(state, string.format("검수중 후유증 — 스테미나 %d 잃음", debt.Amount))
			table.remove(debts, i)
		end
	end
	return { Checked = checked, Pending = pending }
end

local function bossTurnPost(state: State, boss: BossState, marks: { Checked: boolean, Pending: boolean })
	local ally = GridBattle.Ally(state)
	local checked, pending = marks.Checked, marks.Pending
	local debts = boss.StaminaDebt or {}
	boss.StaminaDebt = debts
	if checked and ally.Alive then
		-- 부작용은 부위를 부술 때마다 하나씩 사라진다(서브코어-삭제 → 고정 피해, 머리 → 스테미나 후유증)
		local notes = {}
		if not boss.Removed.Cost then
			-- 고정 피해지만 이 효과로는 죽지 않는다(canKill false → 체력 1 아래로 안 깎음)
			local lost = damageUnit(state, ally, ally.MaxHealth * CHECKING_COST, "True", false)
			table.insert(notes, string.format("체력 %d 잃음", lost))
		end
		if not boss.Removed.Stamina then
			table.insert(debts, { Turns = CHECKING_STAMINA_TURNS, Amount = CHECKING_STAMINA })
			table.insert(notes, string.format("%d턴 뒤 스테미나 %d", CHECKING_STAMINA_TURNS, CHECKING_STAMINA))
		end
		pushLog(state, "검수중" .. (if #notes > 0 then " — " .. table.concat(notes, " · ") else " — 부작용 없음"))
		if ally.Alive then
			boss.Tester = 1
			boss.TesterShield = TESTER_SHIELD
			BattleStatus.AddShield(ally.Status, TESTER_SHIELD)
			pushLog(state, string.format("테스터! 다음 턴 주는 피해 +3500%% · 치명 +100%% · 받는 피해 −80%% · 방어막 %d", TESTER_SHIELD))
		end
	end
	if pending and ally.Alive then
		-- 묶임 면역은 조율자 미자르 묶임과 함께 쓴다(BattleSkillEffects.TryBind — 한 규칙). 검수가 스스로 건 면역은
		-- 제 카운터(LockImmune)로만 세고, 공유 면역(Immune.Bind)은 미자르가 건 것일 때만 본다(OwnBindImmune)
		local immune = BattleSkillEffects.BindImmune(ally.Status)
		if not immune then
			boss.OwnBindImmune = false
		end
		if (boss.LockImmune or 0) > 0 or (immune and not boss.OwnBindImmune) then
			pushLog(state, "검수 준비중 칸에서 턴을 마쳤지만 묶임 면역 — 움직일 수 있음")
		else
			boss.Locked = 1
			boss.LockImmune = LOCK_IMMUNE_TURNS
			-- 턴 끝에 묶이므로 이 EndTurn 의 면역 감소를 한 번 더 본다(미자르가 묶인 턴과 그 뒤 두 턴을 건너뛰게)
			BattleSkillEffects.SetImmune(ally.Status, ClassResources.BIND, LOCK_IMMUNE_TURNS + 1)
			boss.OwnBindImmune = true
			pushLog(state, "검수 준비중 칸에서 턴을 마쳤다 — 다음 턴 움직일 수 없다")
		end
	end
end

-- 검수 턴 끝: 아군마다(조작 묶음) 앞 단계 → 칸 갱신 한 번 → 뒤 단계
local function bossTurnEffects(state: State, boss: BossState)
	local allies = allyUnits(state, true)
	local marks: { [string]: { Checked: boolean, Pending: boolean } } = {}
	for _, a in allies do
		marks[a.Id] = withUnit(state, a.Id, bossTurnPre, state, boss) :: any
	end
	bossEndTurn(state)
	for _, a in allies do
		withUnit(state, a.Id, bossTurnPost, state, boss, marks[a.Id])
	end
end

--[[
	턴을 마무리한다.

	  1. 지속 피해 (출혈·독·화상) — `상태이상.md`. 이 피해로는 죽지 않는다.
	  2. 기한부 보정값을 한 턴 깎는다.
	  3. 그로기·도발 감소.
	  4. 직업 자원 자동 회복 (연금술사 약재·빈 병).

	사양: 스턴은 STUN_TURNS만큼 지속되고, 풀리면 게이지가 0으로 돌아간다.
]]
function GridBattle.EndTurn(state: State)
	if state.Outcome ~= "Ongoing" then
		return
	end
	-- 앞뒤 비교(자원 훅)는 아군마다 자기 것을 본다. 적 도트 비교는 첫 아군 하나만(같은 일을 여럿에게 두 번 알리지 않게)
	local watches: { [string]: any } = {}
	for index, a in allyUnits(state) do
		watches[a.Id] = withUnit(state, a.Id, watchBegin, state, index > 1)
	end
	-- 보스전 회복 칸: 턴 끝에 그 위에 서 있으면 최대 체력의 HEAL_RATIO
	for _, a in allyUnits(state) do
		withUnit(state, a.Id, function()
			if state.Boss and standingMod(state) == "Heal" then
				local ally = GridBattle.Ally(state)
				if ally.Alive then
					-- 회복 불가(블루스크린) 중에도 회복 칸은 반만큼 들어간다(2026-10-04 힐장판 강화)
					local gained
					if state.Boss.NoHeal > 0 then
						gained = healUnit(ally, ally.MaxHealth * HEAL_RATIO * 0.5)
					else
						gained = heal(state, ally, ally.MaxHealth * HEAL_RATIO)
					end
					if gained > 0 then
						pushLog(state, string.format("회복 칸 — 체력 %d 회복", gained))
					end
				end
			end
		end)
	end
	local boss = state.Boss
	if boss then
		bossTurnEffects(state, boss)
	end
	-- 카드: 턴 끝(행동했는지·이동했는지). "공격하지 않고 턴을 마치면" 이 여기다.
	-- [묶임]은 공통 상태이상(2026-11-01 질문 16): 묶인 턴이 끝나면 누구든 푼다(전엔 조율자 키트만 풀어 다른 직업은 묶인 채였다).
	-- 이 턴 적 차례에 새로 걸린 묶임(심베라즈마)은 아래 칼리스토 턴 끝에서 건다 — 다음 턴 묶임
	for _, a in GridBattle.Allies(state) do
		BattleStatus.SpendAll(a.Status, ClassResources.BIND)
	end
	for _, a in allyUnits(state) do
		withUnit(state, a.Id, function()
			fire(state, "TurnEnd", { Acted = state.Acted, Moved = state.Moved, Attacked = state.Attacked })
		end)
	end
	wormEndTurn(state)
	GridBattle.SettleCracks(state)
	local dotSpent: { [string]: number } = {}
	local dotCleared: { Unit } = {}
	for _, unit in state.Units do
		if unit.Alive then
			--[[
				지속 피해. `TickDots`는 피해량만 돌려주고 감소까지 처리한다.
				죽지 않아야 하므로 canKill=false로 넣는다.
			]]
			-- [파상풍]: 매 턴 수치만큼 [출혈]을 받고 1 줄어든다(이번 턴 출혈에 바로 들어간다)
			local tet = BattleStatus.Stack(unit.Status, ClassResources.TETANUS)
			if tet > 0 then
				BattleStatus.AddBleed(unit.Status, tet)
				BattleStatus.SpendStack(unit.Status, ClassResources.TETANUS, 1)
			end
			local burnIgnore = unit.Status.BurnIgnore -- 다 타면 TickDots 가 지우므로 먼저 받아 둔다
			local hadBurn, hadBleed = unit.Status.Burn > 0, unit.Status.Bleed > 0
			local callistoDef = if callistoOf(state, unit) then EnemyDefinitions.Get("Callisto") else nil
			local tick = BattleStatus.TickDots(unit.Status, unit.MaxHealth, unit.Health, callistoDef and callistoDef.BleedRatio)
			-- 보스 부위는 도트를 BOSS_DOT_CUT(99%) 덜 받는다
			if unit.Part and BOSS_DOT_CUT > 0 then
				local keep = 1 - BOSS_DOT_CUT
				tick.Physical *= keep
				tick.Fire *= keep
				tick.True *= keep
			end
			-- 칼리스토 [그날의 기억]: 화상 피해를 두 배로 받는다
			if callistoDef then
				tick.Fire *= 2
				-- 2026-11-06 개선안 6절 안 C: 턴당 도트 총합(출혈·화상·독, ×2 적용 뒤)은 최대 체력의 DotCap 까지
				local cap = callistoDef.DotCap
				local sum = tick.Physical + tick.Fire + tick.True
				if cap and sum > unit.MaxHealth * cap then
					local keep = unit.MaxHealth * cap / sum
					tick.Physical *= keep
					tick.Fire *= keep
					tick.True *= keep
				end
			end
			local total = 0
			total += damageUnit(state, unit, tick.Physical, "Physical", false)
			total += damageUnit(state, unit, tick.Fire, "Fire", false, burnIgnore)
			total += damageUnit(state, unit, tick.True, "True", false)
			dotSpent[unit.Id] = total -- 융해 폭발이 DotCap 남은 몫을 셀 때 쓴다
			if #tick.Notes > 0 then
				-- 보스 부위는 깎인 실제 피해를 적는다(원래 줄은 경감 전 수치)
				local note = if unit.Part and BOSS_DOT_CUT > 0
					then string.format("지속 피해 %d (도트 %d%% 경감)", total, math.floor(BOSS_DOT_CUT * 100 + 0.5))
					else table.concat(tick.Notes, " · ")
				pushLog(state, string.format("%s — %s", unit.Name, note))
			end

			BattleStatus.TickModifiers(unit.Status)
			-- 리워크 디버프 정리: 면역 턴 줄이기 → 경련은 턴이 끝나면 사라지고 3턴 면역 →
			-- 쇼크·낙인은 지속(보정값)이 끝나면 스택도 비운다
			local immune = unit.Status.Immune
			if immune then
				for id, left in immune do
					immune[id] = if left > 1 then left - 1 else nil
				end
			end
			if BattleStatus.SpendAll(unit.Status, ClassResources.SPASM) > 0 then
				BattleSkillEffects.SetImmune(unit.Status, ClassResources.SPASM, 3)
			end
			for id, source in { [ClassResources.SHOCK] = "쇼크", [ClassResources.BRAND] = "낙인", [ClassResources.POLLEN] = "꽃가루", [ClassResources.PULL] = "끌림" } do
				if BattleStatus.Stack(unit.Status, id) > 0 then
					local alive = false
					for _, modifier in unit.Status.Modifiers do
						if modifier.Source == source then
							alive = true
						end
					end
					if not alive then
						BattleStatus.SpendAll(unit.Status, id)
					end
				end
			end
			GroggyGauge.TickTurn(unit.Groggy)
			-- 적의 화상·출혈이 다 타서 풀렸다(낙화)
			if unit.Side == "Enemy" and ((hadBurn and unit.Status.Burn == 0) or (hadBleed and unit.Status.Bleed == 0)) then
				table.insert(dotCleared, unit)
			end
			-- 도발은 유지비다. 매 턴 빠지므로 계속 쌓아야 유지된다.
			unit.Taunt = math.max(0, unit.Taunt - GridBattle.TAUNT_DECAY)
			-- 쿨타임 감소. 0 밑으로는 안 내려간다.
			for id, remaining in unit.Cooldowns do
				unit.Cooldowns[id] = math.max(0, remaining - 1)
			end
		end
	end

	table.sort(dotCleared, function(a, b)
		return a.Id < b.Id
	end)
	for _, unit in dotCleared do
		fireAll(state, "DotCleared", { Target = unit })
	end

	--[[
		[융해](조율자, 특수 화상): (수치 × 1.5, 버림) 화상을 얻고 (화상 수치 × 융해 수치 × 75%, 최대 융해 × 75) 화염 피해를 받은 뒤 사라진다(2026-12-20 — 화염 저항·기름·꽃가루·받는 피해량이 먹는다).
		2026-10-25 사용자: ×1000 그대로, 이 효과로는 죽지 않음 → 2026-10-28 사용자: ×100 으로 너프. 보스 부위는 다른 지속 피해와 같은 BOSS_DOT_CUT(지금 0)을 받는다.
		먼저 전부 걷고 나서 터뜨린다 — 옮겨 붙는 카드(적색거성)가 남의 융해를 같은 턴에 또 터뜨리지 않게, 순서도 Id 순.
	]]
	local melting = {}
	for _, unit in GridBattle.AliveEnemies(state) do
		local melt = BattleStatus.SpendAll(unit.Status, ClassResources.MELT)
		if melt > 0 then
			table.insert(melting, { Unit = unit, Melt = melt })
		end
	end
	for _, entry in melting do
		local unit, melt = entry.Unit, entry.Melt
		-- 칼리스토 2페이즈~는 지속 피해 면역이지만 융해만은 통한다 — 면역을 잠깐 풀어 화상을 얹고, 터뜨린 뒤 화상은 비운다
		local immune = unit.Status.DotImmune
		unit.Status.DotImmune = nil
		BattleStatus.AddBurn(unit.Status, BattleStatus.MeltBurn(melt))
		-- 화상은 이번에 얹은 MeltBurn 까지 센다
		local burst = BattleStatus.MeltDamage(unit.Status.Burn, melt) * (if unit.Part then 1 - BOSS_DOT_CUT else 1)
		-- 2026-11-06 조율자 도트 너프: 융해 폭발도 도트다 — DotCap 적은 이번 턴 틱이 쓰고 남은 몫까지만
		local meltCap = if unit.DefId then EnemyDefinitions.Get(unit.DefId).DotCap else nil
		if meltCap then
			burst = math.min(burst, math.max(0, unit.MaxHealth * meltCap - (dotSpent[unit.Id] or 0)))
		end
		local dealt = damageUnit(state, unit, burst, "Fire", false, nil, "Fire")
		if immune then
			unit.Status.DotImmune, unit.Status.Burn, unit.Status.BurnIgnore = immune, 0, nil
		end
		pushLog(state, string.format("%s — 융해 %d 폭발 (%d 피해 · 화상 +%d)", unit.Name, melt, dealt, BattleStatus.MeltBurn(melt)))
		fireAll(state, "MeltBurst", { Target = unit, Melt = melt, Damage = dealt })
	end

	-- 잡몹의 버릇: 성난 슬라임은 세지고, 치유 슬라임은 적 모두를 고친다
	for _, unit in GridBattle.AliveEnemies(state) do
		local traits = traitsOf(unit)
		local anger = (traits and traits.Anger or 0) + (state.FoeAnger or 0)
		if anger > 0 then
			BattleStatus.AddModifier(unit.Status, "DamageDealt", anger, -1, "버릇")
		end
		if traits and traits.Mend then
			local healed = 0
			for _, foe in GridBattle.AliveEnemies(state) do
				healed += healUnit(foe, math.min(foe.MaxHealth * traits.Mend, traits.MendCap or math.huge))
			end
			if healed > 0 then
				pushLog(state, string.format("%s — 적 모두 회복 (%d)", unit.Name, healed))
			end
		end
	end

	-- 자라는 몹: 남은 턴이 줄고 0 이 되면 그 자리에서 자란다(그로기여도 자람)
	for _, unit in GridBattle.AliveEnemies(state) do
		local grow = unit.Grow
		if grow then
			grow.Left -= 1
			if grow.Left <= 0 then
				growEnemy(state, unit)
			end
		end
	end

	-- 칼리스토: 고찰 화상 · 남은 턴 숫자 · 재사용 대기 · 장판 · 작은 곰 자리
	if state.Callisto then
		callistoEndTurn(state, state.Callisto)
	end

	-- 직업 자원 자동 회복. 아군만 해당한다(적은 직업이 없다).
	for _, a in allyUnits(state) do
		withUnit(state, a.Id, function()
			local ally = GridBattle.Ally(state)
			for id, amount in ClassResources.TurnGain(state.AllyClassId, state.Turn) do
				gainResource(state, ally, id, amount)
			end
			--[[
				스테미나는 사양대로 매 턴 고정 8씩 찬다
				(`ProgressionDefinitions.StaminaRegen`, 받는 버프 효율이 반영된다).
			]]
			local regen = ProgressionDefinitions.StaminaRegen(BattleStatus.Total(ally.Status, "BuffTaken"))
				* math.max(0, 1 + BattleStatus.Total(ally.Status, "StaminaGain"))
			ally.Stamina = math.min(ally.MaxStamina, ally.Stamina + math.floor(regen + 0.5))
		end)
	end

	--[[
		예고를 비운다. 이번 턴 몫은 이미 해소됐으므로, 남겨 두면 다음 턴에 같은
		공격이 한 번 더 나간다.
	]]
	-- 히트 앤 런: 쓴 적은 다음에 맞는 공격 한 번을 피할 수 있게 된다
	for _, enemyId in state.Planned do
		local enemy = state.Units[enemyId]
		local evade = if enemy and enemy.Alive and not enemy.Part then GridBattle.EnemySkill(enemy).Evade else nil
		if evade then
			enemy.Evade = evade
		end
	end
	state.Planned = {}
	-- 진흙 웅덩이: 턴이 끝나면 한 턴씩 줄고 0 이 되면 칸이 열린다
	local keptPools = {}
	for _, pool in state.MudPools or {} do
		pool.Turns -= 1
		if pool.Turns > 0 then
			table.insert(keptPools, pool)
		else
			BattleGrid.SetEnabled(state.Grid, "Ally", pool.X, pool.Y, true)
		end
	end
	state.MudPools = keptPools
	-- 판 위 장판: 라운드 끝(적 행동 뒤)마다 한 턴 줄고, 0 이 되면 사라진다. 새 턴 시작(TurnStart)에 깔린 장판은 아래에서 오므로 이번에 안 줄어든다
	local keptZones: { Zone } = {}
	for _, zone in state.Zones do
		zone.Turns -= 1
		if zone.Turns > 0 then
			table.insert(keptZones, zone)
		end
	end
	state.Zones = keptZones
	state.Turn += 1
	-- 새 턴: 아군마다 행동 기록을 지우고 카드 실행기를 새 턴으로 — `행동하지 않고 턴을 마치면` 은 위 TurnEnd 에서 이미 판정했다.
	--[[
		카드의 `매 턴` 효과. **턴 번호를 올린 뒤**에 쏜다 — 여기서 거는 조건부
		보정값은 1턴짜리라, 새 턴이 시작한 시점에 붙어야 그 턴 내내 유효하다.
		직전 `TickModifiers`가 지난 턴 몫을 이미 걷어 갔으므로 겹치지도 않는다.
	]]
	for _, a in allyUnits(state, true) do
		withUnit(state, a.Id, function()
			state.Acted, state.Attacked, state.Moved = false, false, false
			CardEffects.NewTurn(state.Runtime)
			a.Homing, a.Chosen, a.HomingTarget = false, nil, nil
			if a.Alive then
				fire(state, "TurnStart", state.Turn)
				if watches[a.Id] then
					watchEnd(state, watches[a.Id])
				end
			end
		end)
	end
	-- 퍼펫(소환 유닛): 새 턴의 카드 훅·스테미나(퍼펫은 스테미나를 매 턴 채운다 — 사양에 별도 제한 없음)
	for _, puppet in summonUnits(state) do
		puppet.Stamina = puppet.MaxStamina
		withUnit(state, puppet.Id, function()
			CardEffects.NewTurn(state.Runtime)
			fire(state, "TurnStart", state.Turn)
		end)
	end
	state.Round = { Phase = "Prepare", Order = {}, Next = 1 }

	refreshOutcome(state)
end

--[[
	클라이언트로 보낼 만큼만 추린 스냅샷.
	상태 표를 통째로 보내면 서버 내부 구조가 그대로 새어 나간다.
]]
--[[
	아군 스킬이 지금 몇 단계 자랐는지(범위 Stages). 자원 스택을 나눈 몫에 카드 질의(`<스킬>Grow`,
	예: 광속 붕괴는 특이점을 늘 끝 단계로)를 건다. 판정(ResolveSkill)과 스냅샷이 같이 써서
	클라이언트 범위 미리보기가 실제 판정과 어긋나지 않게 한다.
]]
function GridBattle.AllyGrowCount(state: State, skill: BattleSkills.Skill): number
	local ally = GridBattle.Ally(state)
	local growCount = skill.GrowResource
			and BattleSkills.GrowCount(skill, BattleStatus.Stack(ally.Status, skill.GrowResource))
		or 0
	return math.floor(query(state, skill.Id .. "Grow", growCount))
end

local function bossSnapshot(state: State): any
	local boss = state.Boss :: BossState
	local deleted, mods = {}, {}
	for _, d in boss.Deleted do
		table.insert(deleted, { X = d.X, Y = d.Y, Turns = d.Turns })
	end
	for key, kind in boss.Mods do
		local x, y = string.match(key, "(%d+),(%d+)")
		table.insert(mods, { X = tonumber(x), Y = tonumber(y), Kind = kind })
	end
	return {
		Id = boss.Id,
		Deleted = deleted,
		Mods = mods,
		Standing = standingMod(state),
		Preset = boss.PresetName,
		-- 검수: 서 있는 칸(검은 칸 / 예고 칸)과 걸린 효과
		Checking = onChecked(state),
		Pending = onPending(state),
		Tester = boss.Tester or 0,
		Locked = boss.Locked or 0,
		-- 묶임 면역: 이번 턴 끝을 포함해 앞으로 안 묶이는 턴 끝 수(HUD 아이콘)
		LockImmune = math.max(0, (boss.LockImmune or 0) - 1),
		StaminaDebt = boss.StaminaDebt and boss.StaminaDebt[1] and boss.StaminaDebt[1].Turns or 0,
		-- 2026-10-03: 페이즈·스테미나·버프·충전·회복 불가·없앤 부작용(HUD 체력바·정보 창)
		Phase = boss.Phase,
		PhaseAt = BOSS_PHASE_AT,
		HealthRatio = bossHealthRatio(state),
		Stamina = math.max(0, boss.Stamina),
		MaxStamina = boss.MaxStamina,
		Overheat = boss.Overheat > 0,
		NoHeal = boss.NoHeal,
		Buffs = (function()
			local list = {}
			for _, b in boss.Buffs do
				local def = BOSS_BUFFS[b.Id] or {}
				table.insert(list, { Id = b.Id, Name = def.Name or b.Id, Turns = if b.Turns == math.huge then -1 else b.Turns })
			end
			return list
		end)(),
		Charge = if boss.Charge
			then { Part = boss.Charge.Part, SkillId = boss.Charge.SkillId, Need = boss.Charge.Need, Dealt = math.floor(boss.Charge.Dealt), Stage = boss.Charge.Stage, Broken = boss.Charge.Broken }
			else nil,
		Removed = table.clone(boss.Removed),
		DeleteCells = if boss.DeletePlan then boss.DeletePlan.Cells else nil,
		UltFromTurn = BOSS_ULT_FROM_TURN,
		Variant = boss.Variant,
		FirstBroken = boss.FirstBroken,
		LastStand = boss.LastStand,
		ComboNotes = table.clone(boss.ComboNotes),
		AdaptSkill = boss.AdaptSkill,
		AdaptCount = boss.AdaptCount,
	}
end

-- 조작 중인 유닛의 스킬 바(스냅샷용). 번호의 기준은 SkillList
local function skillViews(state: State): { any }
	local ally = GridBattle.Ally(state)
	local classCount = #BattleSkills.ForClass(state.AllyClassId)
	local common: { [string]: boolean } = {}
	for _, skill in BattleSkills.Common() do
		common[skill.Id] = true
	end
	local allySkills = {}
	local resolved = GridBattle.SkillList(state)
	for index, skill in resolved do
		local override = BattleSkillEffects.DisplayName(skill.Id, ally.Status)
		--[[
			종류를 함께 보낸다.
			  Class    직업 스킬 1~3
			  Upgrade  강화·연계 (3번 오른쪽)
			  Common   가드·명상
		]]
		local kind = "Class"
		if common[skill.Id] then
			kind = "Common"
		elseif index > classCount then
			kind = "Upgrade"
		end

		table.insert(allySkills, {
			Index = index,
			Id = skill.Id,
			Name = override or skill.Name,
			-- 스킬 바에서 마우스를 올렸을 때 띄울 설명과 범위.
			Description = skill.Description or "",
			Areas = BattleSkills.Areas(skill),
			Damage = skill.Damage,
			MotionDamage = skill.MotionDamage, -- 발마다 피해(BattleSkills.DamageText)
			-- 속성과, 탑 테마 상성으로 적이 더(+) 덜(−) 받는 비율
			Attr = BattleSkills.ATTR_NAMES[attrOf(skill, ally)],
			Edge = state.Affinity and state.Affinity[attrOf(skill, ally)] or 0,
			-- 근거리 / 원거리 (요청).
			RangeKind = skill.Range,
			RangeLabel = BattleSkills.RangeLabel(skill),
			Kind = kind,
			Upgraded = kind == "Upgrade" or override ~= nil,
			-- 쿨타임. UI가 이걸로 스킬 바를 잠그거나 "N턴 남음"을 띄운다.
			Cooldown = skill.Cooldown or 0,
			CooldownLeft = ally.Cooldowns[skill.Id] or 0,
			StaminaCost = GridBattle.StaminaCost(state, skill),
			Blocked = skill.Damage > 0 and query(state, "NoAttackSkills", 0) >= 1,
			-- 범위 미리보기용 실제 성장 단계(카드가 바꾼 것까지). 클라이언트는 이 값을 먼저 쓴다
			Grow = GridBattle.AllyGrowCount(state, skill),
			Shots = GridBattle.Shots(state, skill),
		})
	end

	return allySkills
end

function GridBattle.Snapshot(state: State): any
	local units = {}
	for id, unit in state.Units do
		local cell = BattleGrid.CellOf(state.Grid, id)
		units[id] = {
			Id = unit.Id,
			Name = unit.Name,
			Side = unit.Side,
			Health = unit.Health,
			MaxHealth = unit.MaxHealth,
			Power = unit.Power,
			Alive = unit.Alive,
			Groggy = unit.Groggy.Value,
			Stunned = GroggyGauge.IsStunned(unit.Groggy),
			Taunt = unit.Taunt,
			SkillIndex = unit.SkillIndex,
			-- 적에게 걸린 것도 보여야 한다(광신·감극·화상 등).
			Shield = unit.Status.Shield,
			Bleed = unit.Status.Bleed,
			Poison = unit.Status.Poison,
			Burn = unit.Status.Burn,
			Oil = unit.Status.Oil,
			-- 스택 상태이상(광신·낙인·파상풍·쇼크·경련 …) — 2026-10-04 보스 체력바에 부위마다 띄운다
			Stacks = BattleStatus.Snapshot(unit.Status).Stacks,
			X = cell and cell.X or nil,
			Y = cell and cell.Y or nil,
			-- 놓인 진형(알코르 쌍둥이 = 적 편이지만 아군 진형) · 쌍둥이 표시
			GridSide = cell and cell.Side or nil,
			Twin = unit.Twin,
			-- 퍼펫티어: 실에 묶인 마리오네트인가(마리오네트 스택은 Stacks)
			Strung = unit.Marionette ~= nil and unit.Marionette.Owner ~= unit.Id or nil,
			-- 소환 유닛(퍼펫 등)·[공격 대상이 되지 않음]
			Summon = unit.Summon,
			Owner = unit.Owner,
			Untargetable = unit.Untargetable,
			-- 보스 부위: 부위 이름·차지한 칸·예고(겨눈 칸)
			Part = unit.Part,
			Cells = if unit.Alive then unit.Block else nil,
			Plan = unit.Plan,
			Plans = unit.Plans,
			Foretell = unit.Foretell,
			-- 적 정의 Id: 클라이언트가 모양을 고른다(칼리스토 = 사람 모양)
			DefId = unit.DefId,
			-- 자라는 몹의 남은 턴(이름표·상태 표시)
			GrowLeft = if unit.Grow then unit.Grow.Left else nil,
			-- 파티 전투(아군만): 직업·이번 턴 유도·고른 스킬·유도가 겨누는 행
			ClassId = if unit.Side == "Ally" and not unit.Twin then unit.ClassId else nil,
			Homing = if unit.Side == "Ally" and not unit.Twin then unit.Homing == true else nil,
			Chosen = unit.Chosen,
			AimY = if unit.Side == "Ally" and not unit.Twin and cell then homingLane(state, cell.Y, unit.Homing, unit.HomingTarget) else nil,
			HomingTarget = if unit.Side == "Ally" and not unit.Twin and unit.Homing then unit.HomingTarget else nil,
		}
	end
	-- 칼리스토전: 페이즈·장판·박자(체력바·정보 창)
	local callisto = state.Callisto
	local callistoView = nil
	if callisto then
		local page = (EnemyDefinitions.Get("Callisto").Pages or {})[callisto.Page]
		local unit = state.Units[callisto.UnitId]
		callistoView = {
			UnitId = callisto.UnitId,
			Page = callisto.Page,
			PageName = page and page.Name or "",
			Field = callisto.Field,
			Cycle = callisto.Cycle,
			Slot = callisto.Slot,
			UrsaMinor = unit ~= nil and stackOf(unit, ClassResources.URSA_MINOR) > 0,
			Cooldowns = table.clone(callisto.Cooldowns),
			-- 2페이즈: 칠성(0~7)·점멸·알리오스 장판 남은 턴·살아 있는 알코르·다음 턴 북두칠성·칠성군 켜짐
			Seven = if unit then stackOf(unit, ClassResources.SEVEN) else 0,
			Blink = if unit then stackOf(unit, ClassResources.BLINK) else 0,
			Aliot = callisto.Aliot,
			-- 케노스 피니셔(진행 중이면): 클라가 핀 폴 게이지·컷인·로프/빛 칸을 그린다. Seq = 시작한 수(컷인을 한 번만)
			Finisher = if callisto.Finisher
				then {
					Stage = callisto.Finisher.Stage,
					Safe = table.clone(callisto.Finisher.Safe),
					Strong = callisto.Finisher.Strong,
					Pin = callisto.Finisher.Pin,
					Pinned = callisto.Finisher.Pinned,
					Failed = callisto.Finisher.Failed,
					Rope = ropeCells(state),
				}
				else nil,
			FinisherSeq = callisto.FinisherStarts or 0,
			PinnedSeq = callisto.PinnedSeq or 0,
			Stunned = (callisto.Stun or 0) > 0,
			-- 이번 턴 예고에 붙은 추적 기믹(칩): 조건을 지금 채웠나
			Gimmick = (function()
				local plan = unit and unit.Alive and unit.Plans and unit.Plans[1]
				local skill = plan and not plan.Canceled and BattleSkills.ById(plan.SkillId)
				local g = skill and skill.Gimmick
				if not g then
					return nil
				end
				return { SkillId = skill.Id, Name = g.Name, Reduce = g.Reduce, Text = g.Text, Met = callistoGimmickMet(state, callisto, g) }
			end)(),
			AliothCells = if callisto.AliothCells then table.clone(callisto.AliothCells) else nil,
			AlcorId = if alcorAlive(state, callisto) then callisto.AlcorId else nil,
			Dipper = callisto.Dipper,
			Chilseong = callisto.Page >= 2 and unit ~= nil and unit.Health < unit.MaxHealth * CHILSEONG_RATIO,
			-- 별자리 칸(추적 공격이 비껴감 / 솔로면 올라서면 회복+별빛 가호 — 여기서 턴을 마치면 성위)
			Lure = if callisto.Lure then table.clone(callisto.Lure) else nil,
			LureSeongwi = LURE_SEONGWI,
			Party = #GridBattle.Allies(state) > 1,
			StarHeal = STAR_HEAL,
			StarGuard = STAR_GUARD,
			StarUsed = callisto.StarUsed == true,
		}
	end
	--[[
		아군 스킬 목록을 함께 보낸다.

		클라이언트가 `BattleSkills.All()`로 직접 만들면 직업과 무관한 목록이 뜬다
		(그래서 어떤 직업을 골라도 스킬 바가 똑같았다). **무엇을 쓸 수 있는지도
		서버가 정한다.**
	]]
	local ally = GridBattle.Ally(state)
	local allyStatus = ally.Status

	--[[
		쓸 수 있는 스킬 그대로 내려보낸다. `SkillList`가 유일한 기준이므로 클라이언트
		버튼 번호와 서버 판정이 어긋날 수 없다.
	]]
	local allySkills = skillViews(state)

	return {
		Floor = state.Floor,
		Turn = state.Turn,
		Outcome = state.Outcome,
		Affinity = state.Affinity,
		Units = units,
		AllyClassId = state.AllyClassId,
		AllySkills = allySkills,
		-- 자원·보호막·지속 피해. UI가 이걸로 상태 표시를 그린다.
		AllyStatus = BattleStatus.Snapshot(allyStatus),
		AllyStamina = ally.Stamina,
		AllyMaxStamina = ally.MaxStamina,
		-- 결투사 태세 버튼: 지금 태세, 이번 턴에 바꿨는지, 필수 카드가 잠갔는지
		Stance = if state.AllyClassId == "Duelist"
			then {
				Attack = BattleStatus.Stack(allyStatus, ClassResources.STANCE_ATTACK) > 0,
				Used = state.StanceToggledTurn == state.Turn,
				Locked = query(state, "StanceLocked", 0) >= 1,
			}
			else nil,
		-- 조율자: [칠성]을 준 별(연출이 그 별만 밝게 켠다)
		AllyStarLit = if state.AllyClassId == "Attuner" then table.clone((ally :: any).StarLit or {}) else nil,
		-- 아군 그로기(회피 실패로 찬다. 가득 차면 다음 턴을 쉰다)
		AllyGroggy = ally.Groggy.Value,
		AllyStunned = GroggyGauge.IsStunned(ally.Groggy),
		-- 패링 QTE 에서 실수를 이만큼 더 성공으로 본다(결투사 간파·집중 최대·연계). 클라이언트가 QteDefinitions.Judge 에 넣는다
		AllyParryForgive = math.floor(BattleStatus.Total(ally.Status, "ParryForgive")),
		--[[
			공격을 예고한 적들. 클라이언트가 이걸로 위협 칸을 칠한다.

			예고한 적만 담으므로, 그로기로 못 움직인 적의 칸은 칠해지지 않는다 —
			예전에는 유닛의 SkillIndex를 그대로 보고 칠해서 이미 지난 공격이나
			행동 불가인 적의 공격까지 표시됐다.
		]]
		Planned = table.clone(state.Planned),
		-- 예고마다 지금 맞히는 칸 { [적 Id] = { [몇 번째 계획] = { {x, y} … } } } — 화면은 이걸 그대로 칠한다(판정과 같은 PlanThreatCells)
		ThreatCells = (function()
			local byEnemy: { [string]: { [number]: { { number } } } } = {}
			local seen: { [string]: number } = {}
			for _, enemyId in state.Planned do
				seen[enemyId] = (seen[enemyId] or 0) + 1
				local enemy = state.Units[enemyId]
				if enemy and enemy.Alive then
					byEnemy[enemyId] = byEnemy[enemyId] or {}
					byEnemy[enemyId][seen[enemyId]] = GridBattle.PlanThreatCells(state, enemy, seen[enemyId])
				end
			end
			return byEnemy
		end)(),
		-- 보스전 판: 지워진 아군 칸 {X, Y, Turns}, 버프/버그 칸 {X, Y, Kind}, 지금 선 칸의 효과
		Boss = if state.Boss then bossSnapshot(state) else nil,
		Callisto = callistoView,
		-- 파티 전투: 단계(Prepare/Acting/Enemy) · 행동 순서와 다음 차례 · 남은 유도 · 유닛마다 스킬 바/자원/상태
		Party = (function()
			local members = {}
			for _, a in allyUnits(state, true) do
				local view = withUnit(state, a.Id, function()
					return {
						Id = a.Id,
						ClassId = a.ClassId,
						Skills = skillViews(state),
						Status = BattleStatus.Snapshot(a.Status),
						Stamina = a.Stamina,
						MaxStamina = a.MaxStamina,
						Standing = standingMod(state),
						Defending = GridBattle.IsDefending(state, a.Id),
						-- 퍼펫티어: 배우 선택으로 고를 수 있는 아군 Id(비면 지목창 없음) · 숙달 목록(이름만, 효과 없음)
						ActorPick = if a.ClassId == "Puppeteer" then GridBattle.ActorCandidates(state, a.Id) else nil,
						Mastery = a.MasteryNames,
						Cover = if a.ClassId == "WallPilgrim" and state.Draw then not a.NoCover else nil,
					}
				end)
				table.insert(members, view)
			end
			return {
				Phase = state.Round.Phase,
				Order = table.clone(state.Round.Order),
				Next = state.Round.Next,
				HomingLeft = GridBattle.HomingLeft(state),
				HomingPerTurn = PartyDefinitions.HOMING_PER_TURN,
				Members = members,
				-- 카드 전투: 패·행동 칸(회사/카드전투_사양.md 의 화면 약속)
				Cards = if state.Draw then cardsView(state) else nil,
				Steps = if state.Draw then GridBattle.StepsView(state) else nil,
			}
		end)(),
		-- 진흙 웅덩이로 막힌 아군 칸 {X, Y, Turns}: 화면이 막힌 칸으로 칠한다
		MudPools = (function()
			local list = {}
			for _, pool in state.MudPools or {} do
				table.insert(list, { X = pool.X, Y = pool.Y, Turns = pool.Turns })
			end
			return list
		end)(),
		-- 갈라진 땅 {X, Y} · 지금 자리로 적 차례가 오면 벌어질 일(맞는 수·밀림·대신 맞기)
		Cracks = if state.Cracks then table.clone(state.Cracks) else nil,
		Foresee = if state.Draw and state.Round.Phase == "Prepare" then GridBattle.Foresee(state) else nil,
		-- 샌드웜의 뼈 {Side, X, Y}
		Bones = if state.Bones then table.clone(state.Bones) else nil,
		-- 판 위 장판(2×2): 화면이 칸을 칠한다
		Zones = (function()
			local list = {}
			for _, zone in state.Zones do
				table.insert(list, table.clone(zone))
			end
			return list
		end)(),
		Log = table.clone(state.Log),
		Events = table.clone(state.Events),
	}
end

return GridBattle
