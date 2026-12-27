--!strict
--[[
	BattleSkills — 전투 스킬의 범위와 피해.

	사양 출처: 추가&수정.md `##### 배치 및 전투`, 그리고 사용자가 직접 지정한 범위표.

	원래 이 표는 `Battle3DController`(클라이언트 시험판) 안에 있었다. 서버가 판정을
	가지게 되면서 **양쪽이 같은 정의를 봐야** 하므로 공유로 끌어올렸다. 클라이언트가
	미리보기로 칠하는 칸과 서버가 실제로 때리는 칸이 갈라지면, 이런 시스템에서 가장
	고치기 어려운 종류의 버그가 된다.

	범위는 `BattleGrid.Shape`로 적는다. 기준점(origin)은 **그 라인에서 상대가 실제로
	서 있는 칸**이다. 즉 아래 좌표는 전부 "상대가 있는 칸을 (n,n)이라 할 때" 기준이다.

	  Line   Radius r  (n,n)~(n+r-1,n)   앞으로 r칸
	  Row              (0,n)~(6,n)       라인 전체
	  Cross  Radius 1  (n,n),(n±1,n),(n,n±1)
	  Square Radius 1  (n-1,n-1)~(n+1,n+1)

	--------------------------------------------------------------------------
	직업별 스킬

	원래 이 파일에는 스킬 목록이 **하나뿐**이었다. 그래서 어떤 직업을 골라도 똑같은
	5개(찌르기·라인 관통·쌍베기·십자 참·광역 폭발)를 썼다 — 직업 선택이 전투에
	아무 영향을 주지 않는 상태였다.

	이제 `유저 아이디어(직업).md`의 스킬 1·2·3을 직업마다 그대로 옮겨 담는다.
	적은 직업이 없으므로 예전 5개를 **적 전용 목록**으로 남긴다.

	주의: md에서 "피해량: 없음"인 스킬(자가 버프·아군 버프)은 Damage 0으로 들어간다.
	상태이상 로직이 아직 없어서 지금은 실제로 아무 일도 하지 않는다.
]]

local BattleGrid = require(script.Parent.BattleGrid)
local ClassResources = require(script.Parent.ClassResources)
local EnemyDefinitions = require(script.Parent.EnemyDefinitions)

--[[
	사거리 태그.

	  Melee       근거리. 붙어서 때리거나 자신·아군에게 쓰는 것.
	  Ranged      원거리. 활·빔·투척처럼 떨어져서 닿는 것.
	  Supporting  서포팅. 버프·회복처럼 아군을 대상으로 하는 것(요청).

	격자 규칙(라인)과는 별개다 — 사거리는 **연출과 카드 조건**을 가르는 값이고,
	실제로 어느 칸을 덮는지는 `Shape`가 정한다. 둘을 섞으면 "원거리인데 앞 1칸만
	때린다" 같은 조합을 표현할 수 없다. 아군을 향해 쏘는지는 이 값이 아니라
	`Shape.TargetSide`가 정한다 — Supporting이어도 자기 진영을 찍지 않을 수
	있고(예: 아군 전체 버프는 Shape가 필요 없다), 반대로 Melee인데
	`TargetSide = "Ally"`인 것도 있을 수 있다(예: 자해 스킬).
]]
export type SkillRange = "Melee" | "Ranged" | "Supporting"

export type Skill = {
	Id: string,
	Name: string,
	--[[
		한 줄 설명. 스킬 바에 마우스를 올리면 뜬다.

		`config_editor.html`에서 직접 고친다 — 스킬이 무엇을 하는지가 코드에만
		있으면 밸런스를 만지는 사람이 매번 소스를 열어야 한다.
	]]
	Description: string?,
	-- 적·보스 스킬 한 줄 요약(어디가 맞는지 + 어떻게 하면 되는지). 보스 창이 Description 대신 먼저 보인다.
	Area: string?, -- 보스 설명 창의 범위 그림: 아군 칸 6×3 세 줄(# = 맞는 칸). 대상을 쫓는 기술은 대상이 (4, 2)에 섰을 때, 무작위는 보기 하나
	Damage: number,
	Range: SkillRange,
	Shape: BattleGrid.Shape,
	--[[
		강화 스킬(`upgradeSkills`)만 채운다 — 그 직업 3번 오른쪽에 열리는 스킬임을
		뜻한다. 기본 스킬은 이미 `classSkills[classId]`에 속해 있어 안 채운다.
		편집기가 "직업 능력" 탭에서 어느 직업 자리에 이 강화 스킬을 같이 보여줄지
		이 값 하나로 정한다.
	]]
	ClassId: string?,
	-- 스킬 카드 등급(동·은·금 — 탑 능력 카드의 일반·희귀·필수와 다르다). 직업 스킬만 채운다(아래 CARD_GRADE_OVERRIDE · 직업 안 세기 순 기본값)
	--[[
		**조건부로 범위가 늘어나는 자원.** `ClassResources`의 Id 문자열이다(예:
		음악가 16분음표). 캐스터가 이 자원을 든 개수만큼 `Shape.Stages`가 차례로
		켜진다. `BattleSkills`는 자원 상한·저장소를 모르므로 여기선 이름만
		들고, 실제 개수 세기는 부르는 쪽(`GridBattle`)이 한다 — Radius가 그렇듯
		"얼마나 커지는가"는 스킬 데이터에, "지금 몇인가"는 전투 상태에 둔다.
	]]
	GrowResource: string?,
	-- 자원 몇 개당 한 칸 느는지. 비우면 1개당 한 칸(기본값).
	GrowDivisor: number?,
	--[[
		**모션 단계.** 앞뒤관통처럼 한 번 쓸 때 서로 다른 칸을 순서대로 때리는
		스킬을 위한 것(요청: "모션상 단계... 결투사의 앞뒤관통의 경우에
		써야됨"). `Shape`가 첫 모션이고, 여기 담긴 것들이 그 뒤를 잇는다.

		`Shape.Stages`(조건부 단계)와는 다른 축이다 — 조건부 단계는 자원이
		쌓일수록 **범위가 넓어지는 것**(한 번의 타격)이고, 모션은 **몇 번,
		어디를 차례로 때리는가**(여러 번의 타격)다. 자원 조건과 무관하게 쓸
		때마다 전부 발동하고, **모션마다 `Damage`만큼 따로 입힌다** — 앞뒤관통이
		"9 × 2(합 18)"인 것처럼, `Damage`는 한 모션의 피해량이지 합계가 아니다.
	]]
	Motions: { BattleGrid.Shape }?,
	--[[
		발마다 피해와 범위가 다른 스킬(펄서 수렴 10 → 15 → 25).
		  MotionDamage  i 번째 모션의 피해(`Damage` 는 첫 발)
		  ShotResource  이 자원 수만큼 쏜다(없으면 한 발). 모션 수를 넘으면 마지막 모션을 되풀이한다 — 몇 발인지는 GridBattle.Shots
	]]
	MotionDamage: { number }?,
	ShotResource: string?,
	--[[
		단계마다 타격이 다른 스킬(퀘이사 붕괴·특이점, 2026-12-21). 단계 = GrowCount(GrowResource 스택, 오프셋·나눗셈 적용) + 1.
		  GrowOffset    GrowResource 스택에서 이만큼 먼저 뺀다(붕괴: 차징 스택 1 = 방금 시작이라 2 를 뺀다. 특이점: 질량 300 을 뺀다)
		  StageDamage   단계마다 타격 목록(한 타 = 한 번의 독립 타격 — 특이점 2단계 14 + 14, 3단계 10 + 13 + 15). 타 수 = 목록 길이(GridBattle.Shots)
		  StageStamina  단계마다 스테미나(비우면 BaseStamina) · StartFree 이면 GrowResource 가 0 일 때(차징 시작) 0
	]]
	GrowOffset: number?,
	StageDamage: { { number } }?,
	StageStamina: { number }?,
	StartFree: boolean?,
	--[[
		**재사용 대기 턴.** `유저 아이디어(직업).md`에 스킬마다 "재사용 대기
		N턴"으로 이미 적혀 있던 값인데, 옮겨 담을 자리가 없어 빠져 있었다
		(요청: "직업 능력 탭에서 액티브 스킬 쿨타임 쓰는 칸이 없어"). 비우거나
		0이면 매 턴 다시 쓸 수 있다. 실제로 막는 것(캐스터가 지금 몇 턴
		남았는지 세는 것)은 `GridBattle`의 `Unit.Cooldowns`가 한다 — Radius가
		그렇듯 "얼마나 기다리는가"는 스킬 데이터에, "지금 몇 턴 남았는가"는
		전투 상태에 둔다.
	]]
	Cooldown: number?,
	-- 적(보스) 스킬 방어 규칙. DodgeOnly = 회피만 된다(막음은 실패로). Unavoidable = 회피·가드 모두 안 된다(QTE 없음)
	DodgeOnly: boolean?,
	Unavoidable: boolean?,
	-- 가드만 된다(회피는 막기로 친다). 2026-10-04 사용자: 디버그 평타 말고 다른 공격은 가드만이거나 가드조차 못 하게
	GuardOnly: boolean?,
	--[[
		보스(디버그) 스킬 정보(2026-10-03 사용자: 4페이즈·부위마다 페이즈 해금·보스 스테미나·버프·차징·궁극기).
		  BossKind   "Attack" 공격 · "Buff" 보스 버프 · "Charge" 한 턴 충전 뒤 터짐(부위를 때려 끊는다) · "Ultimate" · "Gimmick" 판 기믹
		  Phase      이 페이즈부터 쓴다(없으면 1)
		  StaminaCost 보스 스테미나 비용 · BossCooldown 다시 쓰기까지 턴
		  HpRatio    아군 지금 체력의 이 비율만큼 피해(체퍼댐) · NoHealTurns 맞으면 이 턴 동안 회복 불가
		  Release    Charge 스킬이 터질 때 쓰는 스킬 Id · BreakRatio 충전을 끊는 데 드는 피해(그 부위 최대 체력 비율)
	]]
	BossKind: string?,
	Phase: number?,
	StaminaCost: number?,
	BossCooldown: number?,
	HpRatio: number?,
	NoHealTurns: number?,
	Release: string?,
	BreakRatio: number?,
	--[[
		2026-10-25 조건부 직업(조율자·청의 검사)이 쓰는 칸.
		  Stamina           스테미나(비우면 1·2·3번 10·15·20, 강화 25)
		  HealthForStamina  스테미나가 모자라면 모자란 만큼 체력으로 낸다(이 효과로는 죽지 않음 — 셉텐트리오네스)
		  HitDamage         한 대상을 여러 번 때릴 때 타마다의 피해(진 발도술 16 · 24). 타마다 독립 타격. 합 = Damage(시험이 확인)
		  MaxTargets        범위 안에서 가까운 적부터 이만큼만 벤다(진 발도술 1, 발도술의 절정 4)
		  Element           피해 속성. "True" = 받는 피해 보정·저항 무시(공간의 이해)
	]]
	Stamina: number?,
	HealthForStamina: boolean?,
	HitDamage: { number }?,
	MaxTargets: number?,
	Element: string?,
	--[[
		속성 꼬리표(2026-11-29 사양 4-1): Fire·Nature·Physical·Water·Dark·Holy·Curse·Arcane 중 하나. 아래 ATTR_BY_ID 표가 모든 스킬에 채운다.
		피해 종류(Element)와 별개 — 저항·기름은 아직 안 본다. 연금술사 던지기는 병 따라 달라진다(GridBattle attrOf).
	]]
	Attr: string?,
	-- 칼리스토(2026-10-31): 피해가 없어도 맞으면 상태를 건다(위협으로 친다 — 예고 칸에 서 있으면 QTE·판정이 돈다)
	Inflicts: boolean?,
	-- 칼리스토: 한 번씩 따로 회피하는 연타 수("5번 회피 기믹"). 예고(Plans)를 이 수만큼 줄 세운다
	Strikes: number?,
	-- 연타 회피 QTE 를 하나로 합친다(칼리스토 신데시·쏟아지는 뭇별 — QteDefinitions CreateChain)
	ChainQte: boolean?,
	-- 2026-11-06 사용자: 연타 회피 기술은 회피 QTE 한 번 + 다단히트 — 묶인 모든 타에 그 한 번의 등급을 똑같이 적용(칼리스토 트로히아). ChainQte 와 같이 쓴다
	SameGrade: boolean?,
	-- 칼리스토 추적 공격의 기믹(2026-11-06 사용자 답 Q3): 조건을 채우고 맞으면 피해 Reduce 만큼 감소(GridBattle callistoGimmickMet — Id 는 조건 이름)
	Gimmick: { Id: string, Name: string, Reduce: number, Text: string }?,
	--[[
		몹 스킬(2026-12-20 몹_사양.md):
		  OnHit  맞히면 거는 것 — Spore [포자] 수 · Bleed [출혈] 수 · Mud [진흙] · CritCut 2턴 동안 [치명타 확률] −(피해 0 스킬은 닿기만 하면 건다)
		  Evade  쓴 뒤 자신이 다음에 맞는 공격 한 번을 이 확률로 피함(GridBattle EndTurn 이 켜고 ResolveSkill 이 한 번에 굴림)
		  Pool   빈 아군 칸 Cells 개를 Turns 턴 막는다(예고 때 걸림 — GridBattle mudPools)
	]]
	OnHit: { Spore: number?, Bleed: number?, Mud: boolean?, CritCut: number? }?,
	Evade: number?,
	Pool: { Cells: number, Turns: number }?,
	-- 샌드웜(2026-12-26): "Devour" 뼈가 가장 많은 아군 줄 하나를 훑어 뼈를 먹음 · "Barrage" [포식] 수만큼 때림(GridBattle wormPlan 이 칸을 정한다)
	Worm: ("Devour" | "Barrage")?,
	-- 카드 전투의 큰 공격(2026-12-27, 회사/발걸음_사양.md): Big = 한 턴 앞서 보여 주는 공격 · Scale = 피해 배율 · Crack = 친 빈칸이 갈라짐 ·
	-- Share = 칸 안에 선 인원이 피해를 나눔(아무도 없으면 모두가 절반씩) · Shove = 맞은 유닛이 한 칸 밀려남
	Big: boolean?,
	Scale: number?,
	Crack: boolean?,
	Share: boolean?,
	Shove: boolean?,
}

-- 기준점 어디서든 판 전체를 덮는 상대 좌표(퀘이사 특이점 3단계 "적 진영 전체" — 격자 밖 칸은 CellsInShape 가 걸러 낸다)
local ALL_CELLS: { { X: number, Y: number } } = {}
for x = -5, 5 do
	for y = -2, 2 do
		table.insert(ALL_CELLS, { X = x, Y = y })
	end
end

-- 적 전용. 적은 직업이 없으므로 이 중에서 무작위로 고른다. 지금은 슬라임 공격 둘뿐이다.
local enemySkills: { Skill } = {
	{
		Id = "SlimeTackle",
		Name = "몸통 박치기",
		Description = "- 앞 두 칸의 아군을 공격함.\n- 맞으면 뒤로 한 칸 밀림. 가드 중이거나 뒤가 막혔으면 버팀.",
		Damage = 12,
		Range = "Melee",
		Shape = { Kind = "Line", Radius = 2 },
		Shove = true,
	},
	{
		Id = "SlimeSpit",
		Name = "산성 침",
		Description = "멀리 있는 적을 공격함.",
		Damage = 9,
		Range = "Ranged",
		Shape = { Kind = "Line", Radius = 3 },
	},
}

--[[
	새 몹의 스킬(2026-12-20 몹_사양.md 2절). 적 정의의 `Skills` 가 Id 로 골라 쓴다 — 목록 번호(SkillIndex)는 그 목록의 번호다.
	피해 = 공격력 + Damage. Damage 0 인 것(하울링·진흙 웅덩이)은 공격력도 안 얹는다.
]]
local mobSkills: { Skill } = {
	{
		Id = "HitAndRun",
		Name = "히트 앤 런",
		Description = "- 앞 한 칸의 아군을 공격함.\n- 닿으면 [포자] 3 부여\n- 쓴 뒤 다음에 맞는 공격 한 번을 25% 확률로 피함.",
		Damage = 9,
		Range = "Melee",
		Shape = { Kind = "Line", Radius = 1 },
		OnHit = { Spore = 3 },
		Evade = 0.25,
	},
	{
		Id = "VineWhip",
		Name = "덩굴 채찍",
		Description = "앞 세 칸의 아군을 공격함.",
		Damage = 13,
		Range = "Ranged",
		Shape = { Kind = "Line", Radius = 3 },
	},
	{
		Id = "VineBite",
		Name = "물어뜯기",
		Description = "- 앞 두 칸의 아군을 공격함.\n- 닿으면 [출혈] 3 부여",
		Damage = 14,
		Range = "Melee",
		Shape = { Kind = "Line", Radius = 2 },
		OnHit = { Bleed = 3 },
	},
	{
		Id = "VineHowl",
		Name = "하울링",
		Description = "- 아군 전체에게 피할 수 없는 포효를 퍼뜨림.\n- 2턴 동안 [치명타 확률] −15%p\n- 재사용 4턴",
		Damage = 0,
		Range = "Ranged",
		Shape = { Kind = "All" },
		Unavoidable = true,
		Inflicts = true,
		Cooldown = 4,
		OnHit = { CritCut = 0.15 },
	},
	{
		Id = "FrogPounce",
		Name = "덮치기",
		Description = "- 앞 두 칸의 아군을 공격함.\n- 맞으면 뒤로 한 칸 밀림. 가드 중이거나 뒤가 막혔으면 버팀.",
		Damage = 18,
		Range = "Melee",
		Shape = { Kind = "Line", Radius = 2 },
		Shove = true,
	},
	{
		Id = "MudSpit",
		Name = "진흙 뱉기",
		Description = "- 앞 세 칸의 아군을 공격함.\n- 닿으면 [진흙] 부여",
		Damage = 10,
		Range = "Ranged",
		Shape = { Kind = "Line", Radius = 3 },
		OnHit = { Mud = true },
	},
	{
		Id = "MudPool",
		Name = "진흙 웅덩이",
		Description = "- 비어 있는 아군 칸 2개를 2턴 동안 막음.\n- 재사용 3턴",
		Damage = 0,
		Range = "Ranged",
		Shape = { Kind = "Single" },
		Cooldown = 3,
		Pool = { Cells = 2, Turns = 2 },
	},
	-- 샌드웜(2026-12-26 사용자: "뼈를 섭취함으로써 공격 스택을 쌓고, 그렇게 쌓은 스택만큼 공격하는 3*4 크기의 몹")
	{
		Id = "SandDevour",
		Name = "뼈 삼키기",
		Description = "- 뼈가 가장 많은 아군 줄 하나를 통째로 공격함.\n- 턴이 끝날 때 그 줄에 남은 뼈를 먹고 하나당 [포식] 1을 얻음.\n- 친 빈칸은 다음 턴까지 갈라짐.",
		Damage = 12,
		Crack = true,
		Range = "Ranged",
		Shape = { Kind = "Row" },
		Worm = "Devour",
	},
	{
		Id = "SandBarrage",
		Name = "몰아치기",
		Description = "- [포식] 수만큼 공격함. 한 번에 2×2칸.\n- 공격마다 아군을 돌아가며 노림.\n- 턴이 끝날 때 [포식]을 모두 소모함.",
		Damage = 1,
		Range = "Melee",
		Shape = { Kind = "Square" },
		Worm = "Barrage",
	},
	-- 왕 슬라임의 큰 공격(2026-12-27, 회사/발걸음_사양.md)
	{
		Id = "KingCrush",
		Name = "깔아뭉개기",
		Description = "- 아군이 많이 선 3×2칸을 공격함.\n- 한 턴 앞서 칸을 보여 줌.\n- 친 빈칸은 다음 턴까지 갈라짐. 갈라진 칸에서 턴을 마치면 최대 체력의 15% 피해를 받음.",
		Damage = 12,
		Scale = 1.7,
		Range = "Melee",
		Shape = { Kind = "Square" },
		Big = true,
		Crack = true,
	},
	{
		Id = "KingShare",
		Name = "덩어리 떨구기",
		Description = "- 2×2칸에 떨어짐. 한 턴 앞서 칸을 보여 줌.\n- 칸 안에 선 아군이 피해를 나눠 받음.\n- 칸이 비어 있으면 아군 모두가 절반씩 받음.",
		Damage = 12,
		Scale = 3.2,
		Range = "Ranged",
		Shape = { Kind = "Square" },
		Big = true,
		Share = true,
	},
	-- 올드룸(자란 프레쉬룸, 몹_사양.md 2-1절)
	{
		Id = "SporeSlam",
		Name = "내려찍기",
		Description = "- 앞 두 칸의 아군을 공격함.\n- 닿으면 [포자] 5 부여",
		Damage = 18,
		Range = "Melee",
		Shape = { Kind = "Line", Radius = 2 },
		OnHit = { Spore = 5 },
	},
	{
		Id = "SporeSweep",
		Name = "휩쓸기",
		Description = "- 맨 앞 열 세 칸의 아군을 공격함.\n- 닿으면 [포자] 3 부여",
		Damage = 13,
		Range = "Melee",
		Shape = { Kind = "Column" },
		OnHit = { Spore = 3 },
	},
	{
		Id = "SporeCloud",
		Name = "포자 구름",
		Description = "- 아군 전체에게 피할 수 없는 포자를 뿌림.\n- [포자] 5 부여\n- 재사용 3턴",
		Damage = 0,
		Range = "Ranged",
		Shape = { Kind = "All" },
		Unavoidable = true,
		Inflicts = true,
		Cooldown = 3,
		OnHit = { Spore = 5 },
	},
}

--[[
	보스 디버그의 부위 스킬(2026-09-29). 겨누는 칸은 모양이 아니라 **예고 때 고른 아군 칸**이다
	(GridBattle 보스 절이 `Unit.Plan.Cells` 로 정한다). Shape 는 설명 글에만 쓴다.
]]
local bossSkills: { Skill } = {
	{
		Id = "BreakpointBeam",
		Name = "중단점 광선",
		Description = "- 아군이 선 줄 하나를 통째로 꿰뚫음.",
		Area = "......|######|......",
		Damage = 12,
		Range = "Ranged",
		Shape = { Kind = "Row" },
		DodgeOnly = true,
		BossKind = "Attack",
		StaminaCost = 15,
	},
	{
		Id = "DeleteCells",
		Name = "글리치",
		Description = "- 매 턴 무늬 5개 중 하나로 아군 칸 12개를 [검수 준비중]으로 예고.\n"
			.. "- 턴 끝에 그 칸이 [검수됨!](검은 칸)이 됨. 검은 칸에도 설 수 있음.\n"
			.. "- [검수 준비중] 칸\n"
			.. "  - 그 칸에서 쓰는 스킬의 피해량 +400%.\n"
			.. "  - 거기서 턴을 마치면 다음 턴 이동 불가.\n"
			.. "- [검수중] (검은 칸 위)\n"
			.. "  - [받는 피해량] +200%.\n"
			.. "  - 턴 끝 최대 체력 4% 고정 피해.\n"
			.. "    - 위 효과로 사망하지 않음.\n"
			.. "  - 2턴 뒤 스테미나 −20.\n"
			.. "- 검은 칸에서 턴을 마치면 다음 턴 [테스터]\n"
			.. "  - [가하는 피해량] +3500%.",
		Area = ".##.##|#.##.#|##.##.",
		-- 피해 0: 회피 QTE 공격이 아니라 선택이다(과부하 도박 — GridBattle 이 턴 끝에 처리)
		Damage = 0,
		Range = "Melee",
		Shape = { Kind = "Single" },
		DodgeOnly = true,
		BossKind = "Gimmick",
		StaminaCost = 0,
	},
	{
		Id = "ForcedPatch",
		Name = "강제 적용",
		Description = "- 아군이 선 열 전체를 침.",
		Area = "...#..|...#..|...#..",
		Damage = 10,
		Range = "Melee",
		Shape = { Kind = "Column" },
		BossKind = "Attack",
		StaminaCost = 15,
	},
	{
		Id = "CoreDump",
		Name = "코어 덤프",
		Description = "- 아군 칸 전부를 침.\n"
			.. "- 버프 칸은 맞지 않음.",
		Area = "######|##.###|####.#",
		Damage = 18,
		Range = "Ranged",
		Shape = { Kind = "All" },
		Unavoidable = true,
		BossKind = "Attack",
		StaminaCost = 35,
		BossCooldown = 3,
	},
	{
		Id = "NullPointer",
		Name = "널 포인터",
		Description = "- 아군이 선 줄과 다른 줄 하나, 두 줄이 통째로 맞음.",
		Area = "######|######|......",
		Damage = 14,
		Range = "Ranged",
		Shape = { Kind = "Row" },
		DodgeOnly = true,
		BossKind = "Attack",
		StaminaCost = 20,
	},
	{
		Id = "MemoryLeak",
		Name = "메모리 누수",
		Description = "- 아군 칸 절반이 체크무늬로 맞음.\n"
			.. "  - 아군이 선 칸은 늘 포함됨.",
		Area = "#.#.#.|.#.#.#|#.#.#.",
		Damage = 10,
		Range = "Ranged",
		Shape = { Kind = "Square", Radius = 1 },
		BossKind = "Attack",
		StaminaCost = 15,
	},

	--=== 2026-10-03: 페이즈마다 부위 하나씩 해금(2·3·4페이즈) + 궁극기 ===--
	-- 중단점 머리
	{
		Id = "StackTrace",
		Name = "스택 추적",
		Description = "- 아군이 선 열(앞뒤 칸 셋)을 꿰뚫음.",
		Area = "...#..|...#..|...#..",
		GuardOnly = true,
		Damage = 14,
		Range = "Ranged",
		Shape = { Kind = "Column" },
		BossKind = "Attack",
		Phase = 2,
		StaminaCost = 20,
	},
	{
		Id = "Watchpoint",
		Name = "감시식",
		Description = "- 보스 버프 [감시식]: 2턴 동안 보스 [가하는 피해량] +40%.",
		Damage = 0,
		Range = "Supporting",
		Shape = { Kind = "Single" },
		BossKind = "Buff",
		Phase = 3,
		StaminaCost = 25,
		BossCooldown = 4,
	},
	{
		Id = "BreakStorm",
		Name = "중단점 폭풍",
		Description = "- 아군 칸 전부에 중단점이 박힘.\n"
			.. "  - 무작위 안전 칸 2개만 맞지 않음(예고에 보임).",
		Area = "######|#.####|####.#",
		Damage = 20,
		Range = "Ranged",
		Shape = { Kind = "All" },
		Unavoidable = true,
		BossKind = "Attack",
		Phase = 4,
		StaminaCost = 40,
		BossCooldown = 3,
	},
	-- 서브코어-삭제
	{
		Id = "ForceQuit",
		Name = "강제 종료",
		Description = "- 아군이 선 칸과 둘레 3×3을 지움.",
		Area = "..###.|..###.|..###.",
		GuardOnly = true,
		Damage = 15,
		Range = "Melee",
		Shape = { Kind = "Square", Radius = 1 },
		BossKind = "Attack",
		Phase = 2,
		StaminaCost = 20,
	},
	{
		Id = "Sudo",
		Name = "루트 권한",
		Description = "- 보스 버프 [루트 권한]: 2턴 동안 보스 공격을 막을 수 없음.",
		Damage = 0,
		Range = "Supporting",
		Shape = { Kind = "Single" },
		BossKind = "Buff",
		Phase = 3,
		StaminaCost = 25,
		BossCooldown = 4,
	},
	{
		Id = "Format",
		Name = "포맷",
		Description = "- [충전] 1턴: 서브코어-삭제에 최대 체력 12% 피해를 주면 끊김.\n- 끊지 못하면 다음 [검수]는 6칸이 아니라 2칸만 남김.\n- 끊으면 서브코어-삭제 1턴 멈춤 · 보스 스테미나 −30.",
		Damage = 0,
		Range = "Supporting",
		Shape = { Kind = "Single" },
		BossKind = "Charge",
		Phase = 4,
		StaminaCost = 35,
		BossCooldown = 5,
		BreakRatio = 0.12,
	},
	-- 서브코어-패치
	{
		Id = "Hotfix",
		Name = "핫픽스",
		Description = "- 보스 스테미나 +40.\n"
			.. "- 보스 부위에 걸린 지속 피해·디버프를 모두 지움.",
		Damage = 0,
		Range = "Supporting",
		Shape = { Kind = "Single" },
		BossKind = "Buff",
		Phase = 2,
		StaminaCost = 10,
		BossCooldown = 4,
	},
	{
		Id = "BugPlant",
		Name = "버그 심기",
		Description = "- 아군이 선 칸 + 무작위 칸 3개를 침.\n"
			.. "- 맞은 칸은 [버그 칸]이 됨.",
		Area = "#.....|...#..|.#...#",
		GuardOnly = true,
		Damage = 12,
		Range = "Ranged",
		Shape = { Kind = "Single" },
		BossKind = "Attack",
		Phase = 3,
		StaminaCost = 20,
	},
	{
		Id = "DependencyHell",
		Name = "의존성 지옥",
		Description = "- 보스 버프 [의존성 지옥]: 2턴 동안 보스 스킬 스테미나 비용 −50%.",
		Damage = 0,
		Range = "Supporting",
		Shape = { Kind = "Single" },
		BossKind = "Buff",
		Phase = 4,
		StaminaCost = 20,
		BossCooldown = 5,
	},
	-- 디버그 코어
	{
		Id = "Overclock",
		Name = "오버클럭",
		Description = "- 보스 버프 [오버클럭]: 3턴 동안 보스 [가하는 피해량] +25% · 스테미나 회복 +20.",
		Damage = 0,
		Range = "Supporting",
		Shape = { Kind = "Single" },
		BossKind = "Buff",
		Phase = 2,
		StaminaCost = 30,
		BossCooldown = 5,
	},
	{
		Id = "KernelPanic",
		Name = "커널 패닉",
		Description = "- [충전] 1턴: 코어에 최대 체력 10% 피해를 주면 끊김.\n"
			.. "  - 코어가 잠겨 있어도 준 피해는 셈.\n"
			.. "- 끊지 못하면 다음 턴 아군 칸 전부 큰 피해.\n"
			.. "- 끊으면 코어 1턴 멈춤 · 보스 스테미나 −30.",
		Area = "######|######|######",
		Damage = 0,
		Range = "Supporting",
		Shape = { Kind = "Single" },
		BossKind = "Charge",
		Phase = 3,
		StaminaCost = 45,
		BossCooldown = 5,
		Release = "KernelPanicBurst",
		BreakRatio = 0.10,
	},
	{
		Id = "KernelPanicBurst",
		Name = "커널 패닉",
		Description = "- 충전이 끝난 커널 패닉. 아군 칸 전부를 침.",
		Area = "######|######|######",
		Damage = 60,
		Range = "Ranged",
		Shape = { Kind = "All" },
		Unavoidable = true,
		BossKind = "Attack",
		StaminaCost = 0,
	},
	{
		Id = "InfiniteRecursion",
		Name = "무한 재귀",
		Description = "- 아군이 선 줄과 열을 동시에(십자) 침.",
		Area = "...#..|######|...#..",
		Damage = 16,
		Range = "Ranged",
		Shape = { Kind = "Cross", Radius = 6 },
		Unavoidable = true, -- 2026-10-04 회피만 → 회피·막기 불가
		BossKind = "Attack",
		Phase = 4,
		StaminaCost = 30,
	},
	{
		Id = "BlueScreen",
		Name = "블루스크린",
		Description = "- 3턴째부터 씀.\n"
			.. "- 아군 칸 전부에 지금 체력의 20% 피해.\n"
			.. "- 맞으면 3턴 동안 어떤 회복도 받지 못함.",
		Area = "######|######|######",
		Damage = 0,
		Range = "Ranged",
		Shape = { Kind = "All" },
		Unavoidable = true,
		BossKind = "Ultimate",
		StaminaCost = 60,
		BossCooldown = 6,
		HpRatio = 0.2, -- 2026-11-06 사용자 "체퍼댐 대폭 너프": 50% → 20%
		NoHealTurns = 3,
	},

	--[[
		히든 보스 칼리스토(2026-10-31 사용자 사양 그대로 — 밸런스는 아직 손대지 않음). 겨누는 칸은 GridBattle "보스: 칼리스토" 절의
		callistoCells 가 예고 때 정한다(Shape 는 설명용). 피해 = 이 Damage × 2(2026-11-08 CALLISTO_DAMAGE_MULT — 설명 글의 숫자는 2배로 적혀 있다. 칼리스토 Power 0 — 디버그 적 공격력 배율도 곱한다).
		괄호 안 연출 메모(블레이드 댄서 칼춤 등)는 사용자가 아케인 리니지에서 따온 레퍼런스.
	]]
	-- 1페이즈 관찰자 칼리스토
	{
		Id = "CallistoSlash",
		GuardOnly = true, -- 2026-11-06 사용자 답: 회피 → 가드 QTE
		Gimmick = { Id = "Struck", Name = "맞받아치기", Reduce = 0.6, Text = "이번 턴 칼리스토에게 스킬 적중" },
		Name = "세시 파라티리시",
		Description = "- 쫓는 대상이 선 줄 6칸에 닿음. 대상이 옮겨도 따라가며, 그 줄의 아군은 모두 맞음.\n"
			.. "- 맞으면 [성위] 2 · [화상] 4.\n"
			.. "- 대상에게 [뭇별]이 있으면 [성위] 대신 [화상] 2를 더(화상 6).\n"
			.. "- 기믹 [맞받아치기]: 이번 턴 칼리스토에게 스킬을 적중시키면 피해 −60% · [성위] 없음.",
		Area = "......|######|......",
		Damage = 15,
		Range = "Melee",
		Shape = { Kind = "Row" },
		BossKind = "Attack",
	},
	{
		Id = "CallistoPhoto",
		Name = "파라티리시",
		Description = "- 쫓는 대상 칸과 그 상하좌우(최대 5칸)에 닿음. 대상이 옮겨도 따라가며, 모양 안 아군은 모두 맞음.\n"
			.. "- [고찰]과 [화상] 4 부여.",
		Area = "...#..|..###.|...#..",
		Damage = 0,
		Range = "Ranged",
		Shape = { Kind = "Cross", Radius = 1 },
		Unavoidable = true,
		Inflicts = true,
		BossKind = "Attack",
	},
	{
		Id = "CallistoTrohia",
		Name = "트로히아",
		Description = "- 쫓는 대상 칸이 중심인 3×3(판 밖은 잘림)에 닿음. 대상이 옮겨도 따라가며, 모양 안 아군은 모두 맞음.\n"
			.. "- 피해 10.\n"
			.. "- 맞으면 [성위] 1.\n"
			.. "- 대상에게 [뭇별]이 있으면 [성위] 대신 [화상] 3.",
		Area = "..###.|..###.|..###.",
		Damage = 5,
		Range = "Melee",
		Shape = { Kind = "Square", Radius = 1 },
		-- 2026-11-08 사용자: "`x3 스킬 이름 (한 번씩 회피)` 있는 스킬들만 한번만 사용하게" — 연타(Strikes 5)를 빼 한 번만 친다(모션은 5연격 그대로)
		BossKind = "Attack",
	},
	{
		Id = "CallistoSymberasma",
		Name = "심베라즈마",
		Description = "- 쫓는 대상 칸과 그 상하좌우(최대 5칸)에 닿음. 대상이 옮겨도 따라가며, 모양 안 아군은 모두 맞음.\n"
			.. "- 대상에게 [고찰]이 있을 때만 씀. [고찰]로 붙잡혀 어디 있든 닿음.\n"
			.. "- [고찰]을 지우고 [심베라즈마](방어력 −20%, 3턴)를 부여.",
		Area = "...#..|..###.|...#..",
		Damage = 0,
		Range = "Melee",
		Shape = { Kind = "Cross", Radius = 1 },
		Unavoidable = true,
		Inflicts = true,
		BossKind = "Attack",
	},
	{
		Id = "CallistoSynthesis",
		Gimmick = { Id = "Stand", Name = "발 묶기", Reduce = 0.5, Text = "이번 턴 이동하지 않음" },
		Name = "신데시 톤 아스트론",
		Description = "- 쫓는 대상이 선 줄 6칸에 닿음. 대상이 옮겨도 따라가며, 그 줄의 아군은 모두 맞음.\n"
			.. "- 피해 24.\n"
			.. "- 대상에게 [성위]가 있으면 피해 +30% · [화상] 5.\n"
			.. "- 기믹 [발 묶기]: 이번 턴 이동하지 않으면 피해 −50%.",
		Area = "......|######|......",
		Damage = 12,
		Range = "Melee",
		Shape = { Kind = "Row" },
		-- 2026-11-08 사용자: "한번만 사용하게" — 3비트 연타(Strikes 3 · ChainQte)를 빼 한 번만 친다(모션은 3연격 그대로)
		BossKind = "Attack",
	},
	{
		Id = "CallistoArktos",
		Name = "미크리 아르크토스 하라시",
		Description = "- 노린 아군이 선 열과 양옆 열(3열 9칸)을 태움.\n"
			.. "- 맞으면 [성위]를 바로 [뭇별]로 바꿈.\n"
			.. "- 이미 [뭇별]이 있으면 대신 80 피해.\n"
			.. "- [작은 곰 자리]: [화상] 5 추가.",
		Area = "..###.|..###.|..###.",
		Damage = 0,
		Range = "Ranged",
		Shape = { Kind = "All" },
		GuardOnly = true,
		Inflicts = true,
		BossKind = "Attack",
	},
	{
		Id = "CallistoAstro",
		Name = "아스트로 세시",
		Description = "- [작은 곰 자리]일 때만 씀.\n"
			.. "- 노린 아군 칸 둘레 3×3(가장자리는 잘림)을 벰.\n"
			.. "- 대상에게 [뭇별]이 있으면 피해 +40%.\n"
			.. "- [성위]를 지닌 채 맞으면 [칼춤 상처](방어력 −15%, 3턴).",
		Area = "..###.|..###.|..###.",
		Damage = 30,
		Range = "Melee",
		Shape = { Kind = "All" },
		Unavoidable = true,
		BossKind = "Ultimate",
	},
	-- 3페이즈 뭇별의 어머니 칼리스토
	{
		Id = "CallistoResonance",
		Name = "공명적 성위",
		Description = "- 쫓는 대상이 선 줄 6칸에 닿음. 대상이 옮겨도 따라가며, 그 줄의 아군은 모두 맞음.",
		Area = "......|######|......",
		Damage = 15,
		Range = "Ranged",
		Shape = { Kind = "Row" },
		BossKind = "Attack",
	},
	{
		Id = "CallistoArtificial",
		GuardOnly = true,
		Gimmick = { Id = "Edge", Name = "로프 기대기", Reduce = 0.5, Text = "맞는 순간 열 1 또는 6에 서 있음" },
		Name = "인위적 별자리",
		Description = "- 쫓는 대상 칸이 중심인 3×3(판 밖은 잘림)에 닿음. 대상이 옮겨도 따라가며, 모양 안 아군은 모두 맞음.\n"
			.. "- 맞으면 [성위] 4.\n"
			.. "- 기믹 [로프 기대기]: 맞는 순간 열 1 또는 6에 서 있으면 피해 −50%.",
		Area = "..###.|..###.|..###.",
		Damage = 20,
		Range = "Ranged",
		Shape = { Kind = "Square", Radius = 1 },
		BossKind = "Attack",
		BossCooldown = 6,
	},
	{
		Id = "CallistoShower",
		Name = "쏟아지는 뭇별",
		Description = "- 쫓는 대상이 선 열 3칸에 닿음. 대상이 옮겨도 따라가며, 그 열의 아군은 모두 맞음.\n"
			.. "- 피해 10.\n"
			.. "- 맞으면 [성위] 1.",
		Area = "...#..|...#..|...#..",
		Damage = 5,
		Range = "Ranged",
		Shape = { Kind = "Column" },
		-- 2026-11-08 사용자: "한번만 사용하게" — 3비트 연타(Strikes 3 · ChainQte)를 빼 한 번만 친다
		BossKind = "Attack",
		BossCooldown = 5, -- 2026-11-06 R3: 2 → 3, 사용자 답 +2 → 5
	},
	{
		Id = "CallistoKenos",
		Name = "케노스 아스테리스모스",
		Description = "- 체력 70%와 30%에서 한 번씩, 2턴에 걸쳐 씀.\n- 첫 턴\n  - 로프 위로 올라감. 피해 없음.\n- 둘째 턴\n  - 내려찍기 피해 80(체력 30%에서는 90), [성위] 4.\n  - 맞으면 이어서 피해 40.\n- 빛 칸(6칸, 체력 30%에서는 4칸)\n  - 피해 없음.\n- 양 끝 열\n  - 내려찍기 피해 −75%, 이어지는 피해 없음.\n- 기믹 [핀 폴]\n  - 두 턴 연속 칼리스토를 스킬로 맞히면 취소됨.\n  - 칼리스토 최대 체력 3% 손실, 다음 턴 기절.",
		Area = "##..##|##..##|##..##",
		Damage = 0,
		Range = "Ranged",
		Shape = { Kind = "All" },
		BossKind = "Gimmick",
	},
	{
		Id = "CallistoKenosDive",
		Name = "케노스 다이브",
		Description = "- 케노스 아스테리스모스의 낙하. 80(강화 90) · 맞으면 [성위] 4.",
		Damage = 40,
		Range = "Ranged",
		Shape = { Kind = "All" },
		Unavoidable = true,
		BossKind = "Attack",
	},
	{
		Id = "CallistoKenosBomb",
		Name = "케노스 파워밤",
		Description = "- 다이브에 맞은 대상에게만. +40.",
		Damage = 20,
		Range = "Melee",
		Shape = { Kind = "All" },
		Unavoidable = true,
		BossKind = "Attack",
	},
	{
		Id = "CallistoSubmerge",
		Name = "뭇별 아래에 잠기리",
		Description = "- 3페이즈 첫 턴에 한 번만 씀.\n"
			.. "- 아군·적 가리지 않는 장판이 10턴 동안 깔림.\n"
			.. "- 장판 위 모두가 매 턴 최대 체력 5% 고정 피해.\n"
			.. "- 칼리스토는 매 턴 최대 체력 10%를 고정으로 잃음([잊혀져가는 성위]).",
		Area = "######|######|######",
		Damage = 0,
		Range = "Ranged",
		Shape = { Kind = "All" },
		Unavoidable = true,
		Inflicts = true,
		BossKind = "Gimmick",
	},
	-- 2페이즈 성위 품은 자 칼리스토(무기: 북두칠성 모양 망치. 3페이즈에서도 이 기술을 모두 쓴다 — 2026-11-07). 사양의 "알리오트"는 조율자와 같이 `알리오스`로, "듀베"는 [두베]로 적는다
	{
		Id = "CallistoBuried",
		Name = "수많은 성위 아래 파묻혀",
		Description = "- 쫓는 대상이 선 줄 6칸에 닿음. 대상이 옮겨도 따라가며, 그 줄의 아군은 모두 맞음.",
		Area = "......|######|......",
		Damage = 10,
		Range = "Melee",
		Shape = { Kind = "Row" },
		BossKind = "Attack",
	},
	{
		Id = "CallistoAlioth",
		Name = "알리오스",
		Description = "- 판 전체(18칸)에 5턴 동안 남는 장판이 깔림. 피할 칸이 없음.\n"
			.. "  - 턴이 지날 때마다 피해 10 · [두베] 1 · [성위] 2.\n"
			.. "- [칠성군]: 쓰면 [성위 - 칠성] 1(`북두칠성` 전까지 이 스킬로 1번).",
		Area = "######|######|######",
		Damage = 5,
		Range = "Ranged",
		Shape = { Kind = "All" },
		BossKind = "Attack",
		BossCooldown = 7, -- 2026-11-06 개선안 5절: 4 → 7
	},
	{
		Id = "CallistoMegrez",
		Gimmick = { Id = "TwinStruck", Name = "쌍둥이 겨누기", Reduce = 0.6, Text = "알코르(없으면 칼리스토)를 스킬로 적중" },
		Name = "메그레즈",
		Description = "- 쫓는 대상 칸과 그 상하좌우(최대 5칸)에 닿음. 대상이 옮겨도 따라가며, 모양 안 아군은 모두 맞음.\n"
			.. "- 대상에게 [알카이드]가 있을 때만 씀.\n"
			.. "- [알카이드] 1스택당 피해 +2%.\n"
			.. "- 맞으면 [두베] 3.\n"
			.. "- 기믹 [쌍둥이 겨누기]: 이번 턴 알코르(없으면 칼리스토)를 스킬로 적중시키면 피해 −60%.\n"
			.. "- [칠성군]: 쓰면 [성위 - 칠성] 1(`북두칠성` 전까지 이 스킬로 1번).",
		Area = "...#..|..###.|...#..",
		Damage = 20,
		Range = "Melee",
		Shape = { Kind = "Cross", Radius = 1 },
		BossKind = "Attack",
		BossCooldown = 5,
	},
	{
		Id = "CallistoAlcor",
		Name = "성위는 떠돌이, 갈 곳 잃은 아이를 바로잡아",
		Description = "- 필드에 `알코르`를 불러내고 대상에게 [미자르].\n"
			.. "  - 그 턴에 `알코르`를 처치하지 못하면 다음 턴 [알카이드] 1.",
		Damage = 0,
		Range = "Ranged",
		Shape = { Kind = "Single" },
		BossKind = "Gimmick",
		BossCooldown = 8,
	},
	{
		Id = "CallistoPhecda",
		Name = "페크다",
		Description = "- 대상 하나를 쫓아 침(옮겨도 따라감).\n"
			.. "- 맞은 대상의 [성위]를 [뭇별]로 바꿈.\n"
			.. "- 이미 [뭇별]이 있으면 피해 +30%.\n"
			.. "- [칠성군]: 쓰면 [성위 - 칠성] 1(`북두칠성` 전까지 이 스킬로 1번).",
		Area = "......|...#..|......",
		Damage = 20,
		Range = "Melee",
		Shape = { Kind = "Single" },
		BossKind = "Attack",
		BossCooldown = 11, -- 2026-11-06 개선안 5절: 8 → 11
	},
	{
		Id = "CallistoMerak",
		Name = "메라크",
		Description = "- 대상 하나를 쫓아 침(옮겨도 따라감).\n"
			.. "- 맞으면 [알카이드] 3 · [두베] 1.\n"
			.. "  - 대상에게 [뭇별]이 있으면 [두베] 4 · [알카이드] 3 추가.\n"
			.. "- [칠성군]: 쓰면 [성위 - 칠성] 1(`북두칠성` 전까지 이 스킬로 1번).",
		Area = "......|...#..|......",
		Damage = 30,
		Range = "Melee",
		Shape = { Kind = "Single" },
		BossKind = "Attack",
		BossCooldown = 6, -- 2026-11-06 개선안 5절: 3 → 6
	},
	{
		Id = "CallistoDipper",
		Name = "북두칠성",
		Description = "- [성위 - 칠성] 7스택이면 다음 턴 이 스킬로 고정([메갈리 아르크토스]). 2·3페이즈 모두 나옴.\n"
			.. "- 판 전체를 침.\n"
			.. "- 대상의 [알카이드] 1스택당 피해 +5%(최대 20%).",
		Area = "######|######|######",
		Damage = 50,
		Range = "Melee",
		Shape = { Kind = "All" },
		BossKind = "Ultimate",
	},
}

--[[
	직업별 스킬 1·2·3. 이름·피해량·범위는 `유저 아이디어(직업).md`를 따른다.
	강화·연계 스킬은 `upgradeSkills`에 따로 있고, 조건이 차면 **3번 오른쪽에 따로**
	버튼이 하나 더 생긴다(3번을 갈아 끼우지 않는다).
]]
-- 기준점에서 x0~x1 × y0~y1 상자(청의 검사 발도술·공간의 이해)
local function box(x0: number, x1: number, y0: number, y1: number): { { X: number, Y: number } }
	local cells = {}
	for x = x0, x1 do
		for y = y0, y1 do
			table.insert(cells, { X = x, Y = y })
		end
	end
	return cells
end

local classSkills: { [string]: { Skill } } = {
	-- 주인공(2026-11-28): 직업·스킬 미정 — 자리 표시 평타 하나. 자기 행 맨 앞의 적 한 칸을 벤다.
	Protagonist = {
		{
			Id = "ProtagonistStrike",
			Name = "평타",
			Description = "- 앞의 적을 공격함.",
			Damage = 14,
			Range = "Melee",
			Shape = { Kind = "Line", Radius = 1 },
		},
	},
	Musician = {
		{
			Id = "Veloce",
			Name = "벨로체",
			Description = "- [음표] 1개당 [가하는 피해량] +2.5%\n"
				.. "- 사용 후 4분음표 2개 획득\n"
				.. "- 사용 후 자신과 무작위 아군에게 [보호막] 4 부여",
			Damage = 28, -- 2026-12-20 상향(옛 18): 715조합 시험에서 맨 아래였다
			Range = "Ranged",
			Shape = { Kind = "Line", Radius = 3 , Cells = { { X = -1, Y = -1 }, { X = -2, Y = -1 }, { X = -3, Y = -1 }, { X = 3, Y = 0 }, { X = 2, Y = 0 }, { X = 1, Y = 0 }, { X = 0, Y = 0 } } },
		},
		{
			Id = "Brillante", Cooldown = 4,
			Name = "브릴란테",
			Description = "- 아군 전체에게 [음표] 수만큼 [브릴란테] 부여\n"
				.. "- 사용 후 8분음표 2개 획득",
			Damage = 0,
			Range = "Supporting",
			Shape = { Kind = "Line", Radius = 1 , Cells = { { X = 1, Y = 1 }, { X = 2, Y = 1 }, { X = 3, Y = 1 }, { X = 4, Y = 1 }, { X = 5, Y = 1 }, { X = 5, Y = 0 }, { X = 4, Y = 0 }, { X = 3, Y = 0 }, { X = 2, Y = 0 }, { X = 1, Y = 0 }, { X = 0, Y = 0 }, { X = 0, Y = -1 }, { X = 1, Y = -1 }, { X = 2, Y = -1 }, { X = 3, Y = -1 }, { X = 4, Y = -1 }, { X = 5, Y = -1 }, { X = -1, Y = -1 }, { X = -2, Y = -1 }, { X = -3, Y = -1 }, { X = -3, Y = 1 }, { X = -2, Y = 1 }, { X = -1, Y = 1 }, { X = 0, Y = 1 }, { X = -1, Y = 0 }, { X = -2, Y = 0 }, { X = -3, Y = 0 } } , TargetSide = "Ally" },
		},
		{
			Id = "Crescendo", Cooldown = 3, -- 2026-11-06 사용자: 크레셴도 쿨타임 3턴 정도로(옛 6)
			Name = "크레셴도",
			Description = "- [음표] 1개당 [가하는 피해량] +3%\n"
				.. "- 사용 후 16분음표 1개 획득\n"
				.. "- [음표]가 최대치면 대신 다음이 적용됨.\n"
				.. "  - [음표]를 전부 비움.\n"
				.. "  - [음표] 1개당 [가하는 피해량] +4%\n"
				.. "  - 사용 후 [박자표] +1",
			Damage = 40, -- 2026-12-20 상향(옛 26): 715조합 시험에서 맨 아래였다
			Range = "Ranged",
			Shape = { Kind = "Cross", Radius = 1 , Cells = { { X = 0, Y = -1 }, { X = 0, Y = 0 }, { X = 0, Y = 1 }, { X = 1, Y = 0 } } },
		},
	},
	--[[
		결투사 3번은 md대로 **준비 자세**(피해 없음)다. 그 자세를 잡은 다음 턴에
		연계 스킬이 오른쪽에 열린다.
	]]
	Duelist = {
		--[[
			사양(`유저 아이디어(직업).md` 스킬 1): "피해량: 9 × 2(합 18)" —
			앞으로 찌르고 뒤돌아 다시 찌르는 **두 모션**이다(요청: "모션상
			단계... 결투사의 앞뒤관통의 경우에 써야됨"). `Damage`는 모션 하나의
			몫(9)이지 합계(18)가 아니다 — `Motions`가 있으면 모션마다 따로 입힌다.

			md의 좌표("(n+2,n) 다음 (n-3,n)")는 문자 그대로 옮기지 않았다 — 이
			문서의 다른 단일 대상 근접기들도 실제로는 `(n+1,n)`(적이 실제로
			선 칸)을 가리키는데, 여기만 그대로 옮기면 첫 타가 적이 선 칸을
			완전히 빗나간다(대미지 0인 채로 "적을 처치" 훅이 도는 테스트가 이걸
			잡아냈다). 예전 `Line Radius 2`(적이 선 칸 + 그다음 칸)가 이미
			맞던 범위이므로, 그 두 칸을 그대로 두 모션으로 나눴다 — 자리는
			그대로, 피해만 한 번에서 두 번(9+9)으로 갈린다.
		]]
		{
			Id = "FrontBackPierce",
			Name = "앞뒤관통",
			Description = "- [집중] 1당 이 스킬의 [가하는 피해량] +2.5%\n"
				.. "- 사용 후 [집중] 1 획득",
			Damage = 6, -- 2026-10-30 사용자: 강화 스킬 최대 70 기준 결투사 전체 ×0.65(옛 9)
			Range = "Melee",
			Shape = { Kind = "Single" , Cells = { { X = 2, Y = 0 }, { X = 1, Y = 0 }, { X = 0, Y = 0 } } }, Motions = { { Kind = "Single", Cells = { { X = -6, Y = 0 }, { X = -3, Y = 0 }, { X = -2, Y = 0 }, { X = -1, Y = 0 }, { X = 0, Y = 0 } } } } },
		{
			Id = "TripleThrust", Cooldown = 4,
			Name = "찔러찔러또찔러",
			Description = "- 적중 시 [출혈] 2 부여\n"
				.. "- 사용 시 [집중] 2 획득\n"
				.. "- [출혈]이 걸린 적에게 이 스킬의 [가하는 피해량] +20%\n"
				.. "- 6 피해를 독립 타격으로 세 번 가함.",
			-- 2026-10-04 연타 규칙: 한 방 22 를 세 번에 나눠 × 1.2. 2026-11-06 다단히트 개정: 모션마다 독립 타격이라 타당 15 × 1.2 / 3 = 6
			Damage = 6, -- 2026-10-30 사용자: 강화 스킬 최대 70 기준 결투사 전체 ×0.65(옛 22)
			Range = "Melee",
			Shape = { Kind = "Line", Radius = 3 , Cells = { { X = 1, Y = 0 }, { X = 0, Y = 0 } } }, Motions = { { Kind = "Single", Cells = { { X = 3, Y = 0 }, { X = 2, Y = 0 }, { X = 1, Y = 0 }, { X = 0, Y = 0 } } }, { Kind = "Single", Cells = { { X = 5, Y = 0 }, { X = 4, Y = 0 }, { X = 3, Y = 0 }, { X = 2, Y = 0 }, { X = 1, Y = 0 }, { X = 0, Y = 0 } } } } },
		{
			Id = "DeepBreath", Cooldown = 6,
			Name = "신경을 곤두세우고 깊은 호흡을 들여",
			Description = "- 사용 시 3턴 동안 다음 효과를 얻음.\n"
				.. "  - [받는 회복량] +30%\n"
				.. "  - [받는 버프 효율] +30%\n"
				.. "  - [받는 피해량] +10%\n"
				.. "  - [가하는 피해량] +20%\n"
				.. "- 사용 시 [집중] 4 획득\n"
				.. "- 사용 전 [집중]이 3 이상이면 [집중] 1 추가 획득\n"
				.. "- 다음 턴에 연계 스킬이 열림.",
			Damage = 0,
			Range = "Supporting",
			Shape = { Kind = "Line", Radius = 1 , TargetSide = "Ally" },
		},
	},
	Quasar = {
		--[[
			2026-12-21 사용자 퀘이사 리워크안. 단계 = 차징한 턴(붕괴) · [질량] 구간(특이점). 피해·범위·스테미나가 단계마다 다르다(StageDamage·StageStamina, 범위는 Shape.Stages).
			차징 스택: 1 = 방금 시작(피해 없음), 턴마다 1 씩(최대 4) — 쓸 때 1턴 차징 = 스택 2.
		]]
		{
			Id = "Collapse",
			Name = "붕괴",
			Description = "- 처음 사용 시 피해를 가하지 않고 차징함. 이때는 스테미나를 쓰지 않음.\n"
				.. "- 차징한 뒤 다시 사용하면 차징한 턴(최대 3)에 따라 단계가 정해짐.\n"
				.. "  - 피해량: 22 / 28 / 34\n"
				.. "  - 스테미나 소모량: 10 / 20 / 30\n"
				.. "- 사용 후 맞힌 적에게 [끌림] 1 부여\n"
				.. "- `차징 1턴`\n"
				.. "  - 이 스킬의 피해량 +10%.\n"
				.. "  - 사용 후 [질량] +100.\n"
				.. "  - 차징 중 피격 시 공격자 한 칸에 `낙하`를 재사용 대기 없이 사용함(턴당 1회).\n"
				.. "- `차징 2턴`\n"
				.. "  - 이 스킬의 피해량 +15%.\n"
				.. "  - 사용 후 [질량] +350.\n"
				.. "  - 차징 중 피격 시 다음 턴부터 2턴간 [가하는 피해량] +10%.\n"
				.. "- `차징 3턴`\n"
				.. "  - 이 스킬의 피해량 +30%.\n"
				.. "  - 사용 후 [질량] +500.\n"
				.. "  - 차징 중 피격 시 다음 턴부터 3턴간 [가하는 피해량] +20%.\n"
				.. "  - 차징 중 [끌림]이 있는 적에게 피격 시 다음 턴에 ([질량] ÷ 10)%의 [방어관통] 획득.\n"
				.. "- 차징 중 `가드`·`호흡` 외의 행동(스킬·이동)을 하면 차징이 취소됨(`특이점`도 취소됨).",
			Damage = 22,
			Range = "Melee",
			-- 차징 스택 2 = 1턴 차징 = 1단계, 3 = 2단계, 4 = 3단계(스택 0·1 도 1단계 범위)
			GrowResource = ClassResources.CHARGE,
			GrowOffset = 2,
			StageDamage = { { 22 }, { 28 }, { 34 } },
			StageStamina = { 10, 20, 30 },
			StartFree = true,
			Shape = { Kind = "Square", Radius = 1, Cells = { { X = 0, Y = 0 } }, Stages = { { { X = 1, Y = 0 } }, { { X = -1, Y = -1 }, { X = -1, Y = 0 }, { X = -1, Y = 1 }, { X = 0, Y = -1 }, { X = 0, Y = 1 }, { X = 1, Y = -1 }, { X = 1, Y = 1 } } } },
		},
		{
			Id = "Singularity", Cooldown = 5,
			Name = "특이점",
			Description = "- [질량]에 따라 단계가 정해짐. [질량]은 소모하지 않음.\n"
				.. "  - 피해량: 18 / 28 / 38\n"
				.. "  - 스테미나 소모량: 10 / 20 / 35\n"
				.. "- [질량] 300~599\n"
				.. "  - 범위 내 [끌림]이 있는 대상에게 [가하는 피해량] +15%.\n"
				.. "  - [가하는 피해량] +([중력])%.\n"
				.. "- [질량] 600~899\n"
				.. "  - 두 번 타격함(14 + 14).\n"
				.. "  - 범위 내 [끌림]이 있는 대상에게 [가하는 피해량] +25%.\n"
				.. "  - [가하는 피해량] +([중력] × 2)%.\n"
				.. "  - `붕괴` 차징 중에 사용하면 [질량] +100, [중력] +2.\n"
				.. "- [질량] 900~1000\n"
				.. "  - 세 번 타격함(10 + 13 + 15).\n"
				.. "  - 범위 내 [끌림]이 있는 대상에게 [가하는 피해량] +35%.\n"
				.. "  - [가하는 피해량] +([중력] × 2)%.\n"
				.. "  - `붕괴` 차징 중에 사용하면 [질량] +300, [중력] +3.\n"
				.. "    - [중력]이 상한이면 3턴간 [중력] 상한을 뚫을 수 있고, 3턴간 [가하는 피해량] +([중력] × 3)%(최대 25%).\n"
				.. "- 스테미나가 부족하면 부족한 만큼 체력을 깎고 사용함.",
			Damage = 18,
			Range = "Melee",
			-- 질량 300~599 는 1단계(보너스만), 600 → 2단계, 900 → 3단계
			GrowResource = ClassResources.MASS,
			GrowOffset = 300,
			GrowDivisor = 300,
			StageDamage = { { 18 }, { 14, 14 }, { 10, 13, 15 } },
			StageStamina = { 10, 20, 35 },
			HealthForStamina = true,
			Shape = { Kind = "Cross", Radius = 1, Cells = { { X = 0, Y = 0 }, { X = -1, Y = 0 }, { X = 1, Y = 0 }, { X = 0, Y = -1 }, { X = 0, Y = 1 } }, Stages = { { { X = -1, Y = -1 }, { X = -1, Y = 1 }, { X = 1, Y = -1 }, { X = 1, Y = 1 } }, ALL_CELLS } },
		},
		{
			Id = "Infall", Cooldown = 4,
			Name = "낙하",
			Description = "- 피해량: 30\n"
				.. "- 스테미나 소모량: 25\n"
				.. "- 사용 후 맞힌 적에게 [끌림] 1 부여\n"
				.. "- 보유 중인 [질량]과 [중력]을 모두 소모하고 이번 전투 동안 다음 효과를 얻음.\n"
				.. "  - [질량] 획득 효율 +(소모한 [질량])%.\n"
				.. "  - [가하는 피해량] +(소모한 [질량] ÷ 50)%(최대 30%).\n"
				.. "  - 모든 스킬의 기본 피해량 +(소모한 [중력] ÷ 2)(최대 5).\n"
				.. "  - 여러 번 쓰면 합쳐짐.",
			Damage = 30,
			Stamina = 25,
			Range = "Melee",
			Shape = { Kind = "Line", Radius = 2, Cells = { { X = 0, Y = 0 }, { X = 1, Y = 0 } } },
		},
	},
	Pulsar = {
		{
			Id = "Magnetosphere", Cooldown = 4,
			Name = "자기권",
			Description = "- 사용 시 [도발] 5, [자기장] 1 획득\n"
				.. "- [공명]이 있을 때 사용하면 [공명] 1 획득",
			Damage = 0,
			Range = "Supporting",
			Shape = { Kind = "Line", Radius = 1 , TargetSide = "Ally" },
		},
		{
			Id = "Converge", Cooldown = 3,
			Name = "수렴",
			Description = "- [공명]을 모두 소모해 그 수만큼 공격함. 없으면 한 번 공격함.\n"
				.. "- 공격할 때마다 세지고 더 깊이 뚫음.\n"
				.. "  - 피해량: 10 / 15 / 25\n"
				.. "- 소모한 [공명] 1당 피해량 +15%\n"
				.. "- [공명]을 3 소모하면 첫 번째 공격이 [감극] 2 부여",
			Damage = 10,
			MotionDamage = { 10, 15, 25 },
			ShotResource = "Resonate",
			Range = "Ranged",
			Shape = { Kind = "Line", Radius = 1, Cells = { { X = 0, Y = 0 } } },
			Motions = {
				{ Kind = "Line", Radius = 3, Cells = { { X = 0, Y = 0 }, { X = 1, Y = 0 }, { X = 2, Y = 0 } } },
				{ Kind = "Line", Radius = 5, Cells = { { X = 0, Y = 0 }, { X = 1, Y = 0 }, { X = 2, Y = 0 }, { X = 3, Y = 0 }, { X = 4, Y = 0 } } },
			},
		},
		{
			Id = "Flare", Cooldown = 3,
			Name = "섬광",
			Description = "- 사용 시 [공명] 1 획득\n"
				.. "- 2턴 동안 적 전체의 [명중률] −30%\n"
				.. "- 적 전체에게 [화상] 3 부여, 자신은 [화상] 1 획득",
			Damage = 0,
			Range = "Ranged",
			Shape = { Kind = "All" },
		},
	},
	WallPilgrim = {
		{
			Id = "Nailing",
			Name = "못질",
			Description = "- 적중 시 [파상풍] 1 · [광신] 3 · [낙인] 1 부여",
			Damage = 26,
			Range = "Melee",
			Shape = { Kind = "Line", Radius = 1 },
		},
		{
			Id = "SplitFlock", Cooldown = 4, -- 2026-10-04 리워크 1 → 4
			Name = "갈라진 신도",
			Description = "- 적중 시 [파상풍] 2 · [광신] 2 · [쇼크] 1 부여\n"
				.. "- 대상의 [낙인] 1당 [가하는 피해량] +5%(최대 +100%)",
			Damage = 22,
			Range = "Melee",
			Shape = { Kind = "Line", Radius = 2 },
		},
		{
			Id = "Chorale", Cooldown = 5, -- 2026-10-04 리워크 2 → 5
			Name = "합창",
			Description = "- 적중 시 [파상풍] 3 · [광신] 4 · [쇼크] 1 · [출혈] 10 부여\n"
				.. "- 대상의 [낙인] 1당 [가하는 피해량] +5%\n"
				.. "- 메인 대상에게 [광신]이 있으면 그 수치(%)만큼 체력 회복",
			Damage = 18,
			Range = "Ranged",
			Shape = { Kind = "Row" },
		},
	},
	WallMason = {
		{
			Id = "ChiselWork",
			Name = "정 다듬기",
			Description = "- 적중 시 [벽] 1 획득",
			Damage = 40, -- 2026-12-20 상향(옛 26): 715조합 시험에서 맨 아래였다
			Range = "Melee",
			Shape = { Kind = "Line", Radius = 1 , Cells = { { X = 0, Y = 0 } } },
		},
		{
			Id = "BreakBackWall", Cooldown = 1,
			Name = "뒷벽 허물기",
			Description = "- 가진 [벽] 1당 [가하는 피해량] +3%",
			Damage = 28, -- 2026-12-20 상향(옛 16): 715조합 시험에서 맨 아래였다
			Range = "Ranged",
			Shape = { Kind = "Line", Radius = 3 , Cells = { { X = 5, Y = 0 }, { X = 4, Y = 0 }, { X = 3, Y = 0 }, { X = 2, Y = 0 }, { X = 1, Y = 0 }, { X = 0, Y = 0 } } },
		},
		{
			Id = "Consecrate", Cooldown = 4,
			Name = "축성",
			Description = "- 사용 시 아군 전체에게 [벽] 4 부여",
			Damage = 0,
			Range = "Melee",
			Shape = { Kind = "Line", Radius = 1 , Cells = { { X = 0, Y = 1 }, { X = 1, Y = 1 }, { X = 2, Y = 1 }, { X = 3, Y = 1 }, { X = 4, Y = 1 }, { X = 5, Y = 1 }, { X = 5, Y = 0 }, { X = 4, Y = 0 }, { X = 3, Y = 0 }, { X = 2, Y = 0 }, { X = 1, Y = 0 }, { X = 0, Y = 0 }, { X = 0, Y = -1 }, { X = 1, Y = -1 }, { X = 2, Y = -1 }, { X = 3, Y = -1 }, { X = 4, Y = -1 }, { X = 5, Y = -1 } } , TargetSide = "Ally" },
		},
	},
	WallBreaker = {
		{
			Id = "Cleave",
			Name = "쪼개기",
			Description = "- 가진 [허물 벽] 1당 [가하는 피해량] +5%",
			Damage = 40, -- 2026-12-20 상향(옛 22): 715조합 시험에서 맨 아래였다
			Range = "Melee",
			Shape = { Kind = "Line", Radius = 1 , Cells = { { X = 1, Y = 0 }, { X = 0, Y = 0 } } },
		},
		{
			Id = "BringDown", Cooldown = 2,
			Name = "무너뜨리기",
			Description = "- 가진 [허물 벽] 1당 [가하는 피해량] +5%",
			Damage = 32, -- 2026-12-20 상향(옛 18): 715조합 시험에서 맨 아래였다
			Range = "Melee",
			Shape = { Kind = "Row" , Cells = { { X = 5, Y = 0 }, { X = 4, Y = 0 }, { X = 3, Y = 0 }, { X = 2, Y = 0 }, { X = 1, Y = 0 }, { X = 0, Y = 0 }, { X = -1, Y = 0 }, { X = -2, Y = 0 }, { X = -3, Y = 0 }, { X = -4, Y = 0 }, { X = -5, Y = 0 } } },
		},
		{
			Id = "TearDown", Cooldown = 4,
			Name = "허물다",
			Description = "- 가진 [허물 벽]을 전부 소모\n"
				.. "  - 소모한 [허물 벽] 1당 [가하는 피해량] +20%",
			Damage = 40, -- 2026-12-20 상향(옛 26): 715조합 시험에서 맨 아래였다
			Range = "Melee",
			Shape = { Kind = "Line", Radius = 1 , Cells = { { X = 1, Y = 0 }, { X = 0, Y = 0 } } },
		},
	},
	Alchemist = {
		{
			Id = "Grind",
			Name = "다지기",
			Description = "- 가진 [약재]를 전부 소모하고, 소모한 수에 따라 버프와 디버프를 얻음.\n"
				.. "- 약재 1 소모\n"
				.. "  - [원액] 1 획득\n"
				.. "- 약재 2 소모\n"
				.. "  - [가하는 피해량]·[받는 피해량] +10%\n"
				.. "  - [원액] 2 획득\n"
				.. "- 약재 3 소모\n"
				.. "  - [가하는 피해량]·[받는 피해량] +15%\n"
				.. "  - [원액] 3 획득\n"
				.. "- 약재 4 소모\n"
				.. "  - [가하는 피해량]·[받는 피해량] +25%\n"
				.. "  - 다음 턴: 가드 시 [받는 피해량] +20%, [받는 회복량] +20%, [가하는 피해량] +15%\n"
				.. "  - [원액] 4 획득\n"
				.. "- 얻은 버프와 디버프는 전투가 끝날 때까지 유지되며 상한이 없음.",
			Damage = 0,
			Range = "Melee",
			Shape = { Kind = "Line", Radius = 1 },
		},
		{
			Id = "Mix",
			Name = "섞기",
			Description = "- 가진 [원액]을 전부 소모\n"
				.. "- 소모한 [원액] 수만큼 [빈 병]도 소모\n"
				.. "  - [빈 병]이 모자라면 있는 만큼만 소모함.\n"
				.. "- 소모한 [원액] 수만큼 [꽉 찬 병]을 획득\n"
				.. "  - 병마다 종류를 따로 정하며, 세 종류의 확률은 같음(각각 33%).",
			Damage = 0,
			Range = "Melee",
			Shape = { Kind = "Line", Radius = 1 },
		},
		{
			Id = "Throw", Cooldown = 5,
			Name = "던지기",
			Description = "- 가진 [꽉 찬 병] 중 하나를 소모함([회복 병]은 제외).\n"
				.. "- 소모한 병의 종류에 따라 부여하는 상태이상이 달라짐.",
			Damage = 40,
			Range = "Ranged",
			Shape = { Kind = "Line", Radius = 1 },
		},
	},
	--[[
		전쟁광(옛 광전사, Id Berserker 그대로) — 2026-12-21 사용자 원안 + 총괄 설계(회사/전쟁광_사양.md).
		기본 셋 = 질서(츠바이핸더). [폭동]이면 BattleSkillEffects.SwapFor 가 같은 자리를 폭동 셋(riotSkills)으로 바꾼다.
		4번 `난무`는 늘 열려 있다(UpgradeFor) — [규율]·[혼돈] 둘 다 10 이면 Carnage, 아니면 약식 CarnageSwap.
		Cells 의 X = 깊이(적 진영 안쪽 +), Y = 행.
	]]
	Berserker = {
		{
			Id = "Tajo",
			Name = "탈류",
			Description = "- [규율] +1.\n"
				.. "- 대상에게 [출혈]이 있으면 [규율] +1.\n"
				.. "- 다음에 쓰는 `헤베스`와 연계됨.",
			Damage = 20,
			Range = "Melee",
			Cooldown = 0,
			Stamina = 10,
			-- 오른쪽 위에서 내려 긋는 사선 베기: 대상과 그 옆 행
			Shape = { Kind = "Line", Radius = 1, Cells = { { X = 0, Y = 0 }, { X = 0, Y = 1 } } },
		},
		{
			Id = "Reves",
			Name = "헤베스",
			Description = "- [규율] +1.\n"
				.. "- 직전에 쓴 스킬이 `탈류`면 연계.\n"
				.. "  - [규율] +1.\n"
				.. "  - [질서] 동안 [가하는 피해량] +5%(최대 30%).\n"
				.. "- 적 2명 이상 적중 시 [규율] +1.",
			Damage = 27,
			Range = "Melee",
			Cooldown = 1,
			Stamina = 15,
			-- 되돌려 긋는 역베기: 대상과 반대쪽 옆 행
			Shape = { Kind = "Line", Radius = 1, Cells = { { X = 0, Y = -1 }, { X = 0, Y = 0 } } },
		},
		{
			Id = "Estocada",
			Name = "에스토카다",
			Description = "- [규율] +2.\n"
				.. "- 연계로 얻은 [가하는 피해량]이 있으면 모두 지우고 이 스킬 [가하는 피해량] +40%.\n"
				.. "- [규율] 1당 이 스킬 [치명타 확률] +3%.\n"
				.. "- 치명타 시 [분노] +2.",
			Damage = 30,
			Range = "Melee",
			Cooldown = 3,
			Stamina = 20,
			-- 찌르기: 대상과 그 뒤 칸 관통
			Shape = { Kind = "Line", Radius = 2, Cells = { { X = 0, Y = 0 }, { X = 1, Y = 0 } } },
		},
	},
	--[[
		조율자(조건부 획득, 2026-10-25 `유저 아이디어(직업).md` 원안 그대로). 별 하나가 스킬 하나.
		  메그레즈 `대상 열 전체`(Column) · 메라크 `대상 행 전체`(Row) · 알리오스 `상대 진형 전체`(All)
	]]
	Attuner = {
		{
			Id = "Megrez",
			Name = "메그레즈",
			Description = "- 사용 시 [칠성] 1 획득\n"
				.. "- 사용 시 맞는 적에게 [융해] 1 부여(이 스킬의 피해에도 반영)\n"
				.. "- 대상의 [융해] 1당 이 스킬의 피해량 +5%(최대 100%)\n"
				.. "- 적중 시 [화상] 3 부여\n"
				.. "- `셉텐트리오네스`를 쓰기 전까지 이 스킬로는 [칠성]을 더 얻지 못함.",
			-- 2026-12-20 사용자: 융해 딜러로 — 스킬 기본 피해 10·22·24·50 → 5·9·12·20
			Damage = 5,
			Range = "Ranged",
			Shape = { Kind = "Column" },
			Cooldown = 0,
			Stamina = 10,
		},
		{
			Id = "Merak",
			Name = "메라크",
			Description = "- 이전 턴에 `메그레즈`를 썼다면 [칠성] 1 획득(그 밖에는 얻지 못함)\n"
				.. "- 사용 시 맞는 적에게 [융해] 2 부여(이 스킬의 피해에도 반영)\n"
				.. "- 대상의 [융해] 1당 이 스킬의 피해량 +10%(최대 200%)\n"
				.. "- 적중 시 [화상] 3 부여\n"
				.. "- `셉텐트리오네스`를 쓰기 전까지 이 스킬로는 [칠성]을 더 얻지 못함.\n"
				.. "- 별의 궤적이 터지며 6연타(5 + 1 × 4 + 2)",
			Damage = 11,
			Range = "Ranged",
			Shape = { Kind = "Row" },
			-- 2026-10-31 사용자: "선이 터지며 5회 다단히트, 보이는 비율은 별이 지나갔을 때가 가장 높음(10 - 2 - 2 - 2 - 2 - 4)"
			HitDamage = { 5, 1, 1, 1, 1, 2 },
			Cooldown = 3,
			Stamina = 20,
		},
		{
			Id = "Alioth",
			Name = "알리오스",
			Description = "- 사용 시 [칠성] 1 획득\n"
				.. "- 사용 시 맞는 적에게 [융해] 5 부여(이 스킬의 피해에도 반영)\n"
				.. "- 대상마다 그 대상의 [융해] 1당 이 스킬의 피해량 +15%(최대 300%)\n"
				.. "- 적중 시 [화상] 5 부여\n"
				.. "- `셉텐트리오네스`를 쓰기 전까지 이 스킬로는 [칠성]을 더 얻지 못함.\n"
				.. "- 별이 10연타(1.4 × 10, 갈수록 빨라짐)",
			Damage = 14,
			Range = "Ranged",
			Shape = { Kind = "All" },
			-- 2026-10-31 사용자: "자유자재로 허공에 팔을 휘두르며 적 전체에 10회 다단히트"
			HitDamage = { 1.4, 1.4, 1.4, 1.4, 1.4, 1.4, 1.4, 1.4, 1.4, 1.4 },
			Cooldown = 5,
			Stamina = 15,
		},
	},
	--[[
		청의 검사(조건부 획득). 피해는 원안(8·10·4/3/3·6/4/4·15)을 같은 비율로 눈금 18~40에 맞췄다(2026-10-25 사용자).
		범위 `(n+1,n+1)~(n+5,n+1)` 의 n+1 은 위아래 한 줄씩(사용자) — 앞 1~5칸 × 3줄.
		[집중력]이 있으면 1번·3번이 `집중 베기`·`공간의 이해`로 바뀐다(`focusSkills`, BattleSkillEffects.SwapFor).
	]]
	AzureBlade = {
		{
			Id = "ScabbardStrike",
			Name = "검집 타격",
			Description = "- 앞의 적을 공격함.\n"
				.. "- [집중력]이 있으면 `집중 베기`로 바뀜.",
			Damage = 27, -- 2026-10-30 사용자: 청의 검사 기본 피해 +50%(옛 18)
			Range = "Melee",
			Shape = { Kind = "Line", Radius = 2, Cells = { { X = 0, Y = 0 }, { X = 1, Y = 0 } } },
			Cooldown = 1,
			Stamina = 10,
		},
		{
			Id = "TrueIaido",
			Name = "진 발도술",
			Description = "- 2연타(16 + 24)",
			Damage = 40, -- 2026-10-30 사용자: 청의 검사 기본 피해 +50%(옛 22)
			Range = "Melee",
			-- 2026-10-30 사용자: 검기 1차 + 납도 때 선 2차(옛 앞 1~5칸 × 3줄 중 가장 앞 하나 · 4/3/3).
			-- 범위는 처음에 "대상 열 전체"였다가 같은 날 "행 전체 타격으로 … 실수했나보네" → 대상 행(내 라인) 전체(Row).
			-- 2연타 비율은 옛 4/3/3 의 첫 타 4 와 나머지 3+3 을 그대로 묶었다.
			Shape = { Kind = "Row" },
			HitDamage = { 16, 24 },
			Cooldown = 2,
			Stamina = 15,
		},
		{
			Id = "IaidoPeak",
			Name = "발도술의 절정",
			Description = "- `진 발도술`처럼 베지만 앞에 있는 적부터 최대 4명을 벰.\n"
				.. "- 3연타(25 + 16 + 16)\n"
				.. "- [집중력]이 있으면 `공간의 이해`로 바뀜.",
			Damage = 57, -- 2026-10-30 사용자: 청의 검사 기본 피해 +50%(옛 32)
			Range = "Melee",
			Shape = { Kind = "Square", Cells = box(0, 4, -1, 1) },
			HitDamage = { 25, 16, 16 },
			MaxTargets = 4,
			Cooldown = 4,
			Stamina = 20,
		},
	},
	--[[
		플로리스트(2026-11-29 `직업사양_플로리스트_퍼펫티어.md`). 모두 자연 속성. 사용 시 flos 를 한 종씩 얻는다(스킬이 끝난 뒤).
		Iris 범위 = 대상 + 위아래 + 뒤 한 칸(ㅏ) — 사용자 답.
	]]
	Florist = {
		{
			Id = "Daphne",
			Name = "Daphne",
			Description = "- 5연타(2.4 × 5)\n"
				.. "- 적중 시 범위 내 모든 적에게 [꽃가루], 2턴 동안 [가하는 피해량] −30%, [그로기] 게이지 +10%\n"
				.. "- 사용 후 `flos - Daphne` 획득",
			Damage = 12,
			Range = "Ranged",
			Shape = { Kind = "Square", Radius = 1 },
			HitDamage = { 2.4, 2.4, 2.4, 2.4, 2.4 },
			Cooldown = 0,
			Stamina = 0,
		},
		{
			Id = "Iris",
			Name = "Iris",
			Description = "- 대상에게 [꽃가루]가 있으면 이 스킬의 피해량 +20%\n"
				.. "- 메인 대상의 [출혈] 1당 이 스킬의 피해량 +2%(최대 20%)\n"
				.. "- 적중 시 범위 내 모든 적에게 [출혈] 5\n"
				.. "- 사용 후 `flos - Iris` 획득",
			Damage = 20,
			Range = "Ranged",
			Shape = { Kind = "Cross", Cells = { { X = 0, Y = 0 }, { X = 0, Y = 1 }, { X = 0, Y = -1 }, { X = 1, Y = 0 } } },
			Cooldown = 3,
			Stamina = 15,
		},
		{
			Id = "Lythrum",
			Name = "Lythrum",
			Description = "- 메인 대상에게 [꽃가루]가 있으면 +25%\n"
				.. "- 메인 대상의 [화상] 1당 +3%(최대 40%)\n"
				.. "- 자신의 [flos]가 4종 이상이면 +30%\n"
				.. "- 적중 시 범위 내 모든 적에게 [묶임]\n"
				.. "- 사용 후 `flos - Lythrum` 획득",
			Damage = 25,
			Range = "Ranged",
			Shape = { Kind = "Row" },
			Cooldown = 5,
			Stamina = 30,
		},
	},
	--[[
		퍼펫티어(2026-11-29 `직업사양_플로리스트_퍼펫티어.md` 2절). 실과 본능은 물리, 나머지는 저주(사양 4-1).
		9×2 · 7×2 처럼 같은 몫을 여러 번 때리는 것은 Motions(모션마다 Damage 만큼 따로), 3×12 는 HitDamage 12 개(합 36 = Damage).
		[실]당 +25%·+30%·+50% 와 [마리오네트] 몫은 BattleSkillEffects(puppeteerEffects).
	]]
	Puppeteer = {
		{
			Id = "ThreadInstinct",
			Name = "실과 본능",
			Description = "- 실을 두 번 할큄(9 × 2)\n"
				.. "- 적중 시 2턴 [출혈]\n"
				.. "- [실] 1당 이 스킬의 피해량 +25%",
			Damage = 9,
			Range = "Melee",
			Shape = { Kind = "Row" },
			Motions = { { Kind = "Row" } },
			Cooldown = 0,
			Stamina = 0,
		},
		{
			Id = "Constrict",
			Name = "옥죄임",
			Description = "- 실을 두 번 할퀴고(7 × 2),\n"
				.. "  범위 내 자신과 가장 가까운 대상을 앞열로 끌어와 2 × 4 + 8 피해(보스는 안 끌림)\n"
				.. "- [실] 1당 이 스킬의 피해량 +30%\n"
				.. "- 마지막 타수는 필드의 [마리오네트] 1당 +10%",
			Damage = 7,
			Range = "Melee",
			Shape = { Kind = "Row" },
			Motions = { { Kind = "Row" } },
			Cooldown = 2,
			Stamina = 15,
		},
		{
			Id = "RevelDance",
			Name = "환락의 춤",
			Description = "- 할큄(3 × 12), 5턴 [출혈]\n"
				.. "- [실] 1당 이 스킬의 피해량 +50%\n"
				.. "- 최종 피해 = 필드의 [마리오네트] 1당 +12.5%. 그 증가분의 절반만큼 자신과 퍼펫의 체력을 회복함\n"
				.. "- 퍼펫이 있으면 퍼펫이 추가로 두 번 더 공격함",
			Damage = 36,
			Range = "Melee",
			Shape = { Kind = "All" },
			HitDamage = { 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3 },
			Cooldown = 4,
			Stamina = 25,
		},
	},
}

--[[
	[집중력] 변형 스킬(청의 검사). 1·3번 자리를 **갈아 끼운다** — 강화 스킬처럼 옆에 버튼이 생기는 것이 아니라
	원안이 "몇몇 스킬을 변형시킴"이라 같은 자리에서 바뀐다. 재사용 대기는 Id 가 달라 따로 센다.
]]
--[[
	전쟁광 [폭동] 셋(버스터 소드). BattleSkillEffects.SwapFor 가 질서 셋 자리를 이것으로 바꾼다(탈류→내려찍기, 헤베스→올려치기, 에스토카다→천지개벽).
]]
local riotSkills: { Skill } = {
	{
		Id = "Slam",
		Name = "내려찍기",
		Description = "- [혼돈] +1.\n"
			.. "- 사용 시 체력 5 소모(이 소모로는 죽지 않음).\n"
			.. "- 대상에게 [출혈]이 있으면 [혼돈] +1.",
		Damage = 24,
		Range = "Melee",
		Cooldown = 0,
		Stamina = 10,
		ClassId = "Berserker",
		-- 내려찍은 충격이 뒤 칸까지
		Shape = { Kind = "Line", Radius = 2, Cells = { { X = 0, Y = 0 }, { X = 1, Y = 0 } } },
	},
	{
		Id = "Upswing",
		Name = "올려치기",
		Description = "- [혼돈] +2.\n"
			.. "- 적중 시 [출혈] +2.",
		Damage = 28,
		Range = "Melee",
		Cooldown = 1,
		Stamina = 15,
		ClassId = "Berserker",
		-- 대상 열을 아래에서 위로 쓸어 올림(세 행)
		Shape = { Kind = "Line", Radius = 1, Cells = { { X = 0, Y = -1 }, { X = 0, Y = 0 }, { X = 0, Y = 1 } } },
	},
	{
		Id = "Kaibyaku",
		Name = "천지개벽",
		Description = "- [혼돈] +3.\n"
			.. "- 가진 [분노]의 절반(올림)을 소모.\n"
			.. "  - 소모 1당 이 스킬 [가하는 피해량] +10%.\n"
			.. "- 사용 시 최대 체력의 10% 소모(이 소모로는 죽지 않음).",
		Damage = 38,
		Range = "Melee",
		Cooldown = 4,
		Stamina = 25,
		ClassId = "Berserker",
		-- 대상이 선 행을 따라 앞으로 5칸(2026-12-24 사용자: "적 행 5칸으로" — 옛 둘레 3×3). 끝에 걸리면 창을 당겨 늘 5칸
		Shape = { Kind = "Line", Radius = 5 },
	},
}

local focusSkills: { Skill } = {
	{
		Id = "FocusCut",
		Name = "집중 베기",
		Description = "- [집중력]이 있을 때 `검집 타격`이 바뀌는 스킬\n"
			.. "- 앞에 있는 적들을 벰.",
		Damage = 33, -- 2026-10-30 사용자: 청의 검사 기본 피해 +50%(옛 22)
		Range = "Melee",
		Shape = { Kind = "Line", Radius = 2, Cells = { { X = 0, Y = 0 }, { X = 1, Y = 0 } } },
		Cooldown = 2,
		Stamina = 10,
		ClassId = "AzureBlade",
	},
	{
		Id = "SpaceCut",
		Name = "공간의 이해",
		Description = "- [집중력]이 있을 때 `발도술의 절정`이 바뀌는 스킬\n"
			.. "- 17번 벰(3.6 × 17).\n"
			.. "- 적의 방어와 상관없는 고정 피해(트루 피해)\n"
			.. "- 이 스킬의 피해량 +200%\n"
			.. "- [집중력]을 전부 소모",
		Damage = 61.2, -- 2026-10-30 사용자: 청의 검사 기본 피해 +50%(옛 34). 2026-11-06 스킬 피해 증가 +200%는 BattleSkillEffects.SpaceCut
		Range = "Melee",
		-- 2026-10-26 사용자: 필드 전체 타격기로(전엔 적 칸 기준 앞뒤 2칸 × 3줄)
		Shape = { Kind = "All" },
		-- 2026-10-30 사용자: 검흔 17개가 "파바바박" 하나씩 터지는 17연타
		HitDamage = { 3.6, 3.6, 3.6, 3.6, 3.6, 3.6, 3.6, 3.6, 3.6, 3.6, 3.6, 3.6, 3.6, 3.6, 3.6, 3.6, 3.6 },
		Element = "True",
		Cooldown = 6,
		Stamina = 20,
		ClassId = "AzureBlade",
	},
}

--[[
	강화·연계 스킬.

	조건이 차면 **3번 스킬 바로 오른쪽에 버튼이 하나 더 생긴다**(요청).
	예전에는 3번을 갈아 끼웠는데, 그러면 원래 3번을 쓸 수 없게 되고 무엇이 바뀐
	건지도 헷갈렸다.
]]
local upgradeSkills: { Skill } = {
	-- 전쟁광 `난무`(늘 열림). [규율]·[혼돈] 둘 다 10 이면 진짜, 아니면 약식(사용자: "그 전에 사용하면 단순히 소량의 피해만 가하고 상태를 변경해")
	{
		Id = "Carnage", Cooldown = 2,
		Name = "난무",
		Description = "- 조건: [규율]·[혼돈] 둘 다 10\n"
			.. "- 20번 벰(2 × 19 + 12).\n"
			.. "- [규율]·[혼돈]을 모두 소모.\n"
			.. "- 가진 [분노]를 모두 소모.\n"
			.. "  - 소모 1당 이 스킬 [가하는 피해량] +10%.\n"
			.. "- 사용 후 상태 변경([질서]↔[폭동]).",
		Damage = 50,
		Range = "Melee",
		Stamina = 30,
		ClassId = "Berserker",
		Shape = { Kind = "All" },
		-- 2026-12-23 사용자: "타수는 20타"
		HitDamage = { 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 12 },
	},
	{
		Id = "CarnageSwap", Cooldown = 2,
		Name = "스왑",
		Description = "- [규율]·[혼돈]이 둘 다 10이 되면 `난무`로 바뀜.\n"
			.. "- 사용 후 상태 변경([질서]↔[폭동]).\n"
			.. "- [분노] +1.",
		Damage = 10,
		Range = "Melee",
		Stamina = 10,
		ClassId = "Berserker",
		Shape = { Kind = "Line", Radius = 1, Cells = { { X = 0, Y = 0 } } },
	},
	-- 결투사. 준비 자세를 잡은 다음 턴에 열린다.
	{
		Id = "PointBlank",
		Name = "마지막까지 빛나는 점을 향해 검 끝을 쏘아라",
		Description = "- 조건: `신경을 곤두세우고 깊은 호흡을 들여`를 쓴 다음 턴\n"
			.. "- [치명타 확률] +20%\n"
			.. "- [집중] 1당 이 스킬의 [가하는 피해량] +5%, [치명타 피해량] +5%\n"
			.. "- 적중 시 [출혈] 4 부여\n"
			.. "- 사용 후 3턴 동안 아군의 패링 확률 +20%\n"
			.. "- 사용 후 3턴 동안 아군의 [받는 피해량] −20%\n"
			.. "- 사용 후 태세를 바꾸고, 바뀐 태세에 따라 효과를 얻음.\n"
			.. "  - 방어 태세\n"
			.. "    - 2턴 동안 [받는 피해량] −20%, [가하는 피해량] −20%\n"
			.. "    - 2턴 동안 패링 확률 +20%\n"
			.. "    - 방어 태세인 동안 치명 피해를 받으면 체력 10으로 버티고, 3턴에 걸쳐 최대 체력의 50%를 회복함.\n"
			.. "    - 태세를 바꾼 뒤에 다시 쓸 수 있음.\n"
			.. "  - 공격 태세\n"
			.. "    - 2턴 동안 [받는 피해량] +20%, [가하는 피해량] +20%, [받는 버프 효율] +30%\n"
			.. "    - [집중] 5 획득",
		-- 2026-10-03 사용자: 3배(32 → 96) → 2026-10-28 사용자: 탱커를 겸하는 서브딜러라 너무 높다 — 45
		Damage = 29, -- 2026-10-30 사용자: 강화 스킬 최대 70 기준 결투사 전체 ×0.65(옛 45)
		Range = "Melee",
		Shape = { Kind = "Row" , Cells = { { X = 5, Y = 0 }, { X = 4, Y = 0 }, { X = 3, Y = 0 }, { X = 2, Y = 0 }, { X = 1, Y = 0 }, { X = 0, Y = 0 } } },
		ClassId = "Duelist",
	},
	--[[
		음악가. 음표 16개 이상에서 열린다.

		사양(`유저 아이디어(직업).md` 스킬 3 강화): 범위는 `(n+3,n) + (n+3,n+1)
		+ (n+3,n-1)`에 "16분음표 3개당 범위가 앞·위·아래로 1칸씩 증가"가 얹힌다.
		앞은 (n+3,n)에서 더 앞으로, 위·아래는 (n+3,n±1)에서 더 위·아래로 —
		원점이 아니라 **그 변에서부터** 자라야 기존 범위에 이어 붙는다.
	]]
	{
		Id = "CrescendoAlForte",
		Name = "Cresc. al forte",
		Description = "- 조건: [음표] 16개 이상\n"
			.. "- [음표]를 전부 소모하고, 소모한 [음표] 1개당 [가하는 피해량] +13%\n"
			.. "- 16분음표 3개당 범위가 넓어짐.\n"
			.. "- 사용 후 2턴 동안 (가진 [음표] 수 − 4)만큼 버프를 얻음(4 이하면 1).",
		Damage = 37, -- 2026-10-04 리워크 34 → 37
		Range = "Ranged",
		Shape = {
			Kind = "Cross",
			-- 16분음표 3개당 한 단계: 이미 덮은 칸마다 앞·위·아래로 한 칸씩(2026-12-26 사용자 "설명대로 위아래로 넓어지게")
			Cells = { { X = 0, Y = -1 }, { X = 0, Y = 0 }, { X = 0, Y = 1 }, { X = 1, Y = 0 } } , Stages = {
				{ { X = 2, Y = 0 }, { X = 1, Y = -1 }, { X = 1, Y = 1 }, { X = 0, Y = -2 }, { X = 0, Y = 2 } },
				{ { X = 3, Y = 0 }, { X = 2, Y = -1 }, { X = 2, Y = 1 }, { X = 1, Y = -2 }, { X = 1, Y = 2 } },
				{ { X = 4, Y = 0 }, { X = 3, Y = -1 }, { X = 3, Y = 1 }, { X = 2, Y = -2 }, { X = 2, Y = 2 } },
				{ { X = 5, Y = 0 }, { X = 4, Y = -1 }, { X = 4, Y = 1 }, { X = 3, Y = -2 }, { X = 3, Y = 2 } },
			} },
		ClassId = "Musician",
		GrowResource = ClassResources.SIXTEENTH,
		GrowDivisor = 3,
	},
	-- 연금술사. 꽉 찬 병 3개 이상에서 열린다.
	{
		Id = "Poisoning", Cooldown = 5,
		Name = "중독",
		Description = "- 조건: [꽉 찬 병] 3개 이상\n"
			.. "- 가진 [꽉 찬 병]을 전부 소모하고, 그중 절반을 돌려받음.\n"
			.. "  - 돌려받는 종류는 소모 전 보유 비율을 따름.\n"
			.. "- 소모한 병의 종류마다 다음을 얻음.\n"
			.. "  - [회복 병]\n"
			.. "    - 체력 60% 회복\n"
			.. "    - [과다 회복] 1 획득\n"
			.. "  - [독 병]\n"
			.. "    - 체력 30% 소모(이 소모로는 죽지 않음)\n"
			.. "    - 10턴 동안 가하는 피해마다 [독] 3 부여\n"
			.. "    - [가하는 피해량] +15%\n"
			.. "  - [화염병]\n"
			.. "    - 체력 5% 소모(이 소모로는 죽지 않음)\n"
			.. "    - 가하는 피해마다 [화상] 5 부여\n"
			.. "    - [가하는 피해량] +10%\n"
			.. "  - [기름 병]\n"
			.. "    - 체력 5% 소모(이 소모로는 죽지 않음)\n"
			.. "    - 공격마다 [기름] 2 부여, [가하는 피해량] +5%\n"
			.. "    - 같은 사용에서 [화염병]도 소모했다면 추가로\n"
			.. "      - 체력 20% 소모(이 소모로는 죽지 않음)\n"
			.. "      - 가하는 피해마다 [화상] 9 추가 부여\n"
			.. "      - [가하는 피해량] +15% 추가\n"
			.. "- 종류와 상관없이 3개 이상 소모하면 추가로\n"
			.. "  - [가하는 피해량] +50%\n"
			.. "  - 대상에게 고정 피해 40(어떤 버프로도 늘지 않음)\n"
			.. "  - 3턴 동안 [받는 피해량] +50%\n"
			.. "- 소모하고 회복하는 체력은 모두 최대 체력 비례임.",
		Damage = 40,
		Range = "Ranged",
		Shape = { Kind = "Line", Radius = 1 },
		ClassId = "Alchemist",
	},
	-- 월 브레이커. 자신을 쳐서 허물 벽을 마련하는 수단이라 항상 열려 있다.
	{
		Id = "SelfCarve", Cooldown = 1,
		Name = "제 살 깎기",
		Description = "- 사용 시 아군을 공격함.\n"
			.. "- 대상 아군 최대 체력의 15%만큼 피해(최대 30)\n"
			.. "- [허물 벽] 3 획득",
		Damage = 0,
		Range = "Melee",
		Shape = { Kind = "Line", Radius = 1 , TargetSide = "Ally" },
		ClassId = "WallBreaker",
	},
	-- 플로리스트. [flos] 14종을 모두 가지면 열린다(사용자 원문).
	{
		Id = "Floresco",
		Name = "Flos - Floresco",
		Description = "- 조건: [flos] 14\n"
			.. "- 스테미나 60 필요. 모자라면 모자란 만큼 체력을 깎고 씀(이 소모로는 죽지 않음).\n"
			.. "- 메인 대상에게 [꽃가루]가 있으면 +30%, 메인 대상의 [화상] 1당 +5%(최대 50%), [출혈] 1당 +3%(최대 30%)\n"
			.. "- 적중 시 범위 내 모든 적에게 [출혈] 7, [꽃가루] 제거, 2턴 동안 [받는 피해량] +30%, [묶임]\n"
			.. "- 적중 시 가장 가까운 적에게 가한 피해량의 5%만큼 아군 전체 회복(최대 40), 3%만큼 아군 전체 [보호막](최대 40)\n"
			.. "- 공격 종료 후 자신의 모든 디버프를 제거하고 [flos]를 0으로 되돌림(버프도 전부 꺼짐).",
		Damage = 30,
		Range = "Ranged",
		Shape = { Kind = "All" },
		Cooldown = 0,
		Stamina = 60,
		HealthForStamina = true,
		ClassId = "Florist",
	},
	-- 퍼펫티어. [마리오네트] 3(필수 「불량품 대량생산」이면 2)인 대상이 있으면 열린다(GridBattle.SkillList).
	{
		Id = "Mimic",
		Name = "모조",
		Description = "- 조건: 필드에 [마리오네트] 3 이상인 대상이 있음\n"
			.. "- 그 대상을 본떠 '퍼펫'을 판의 빈 칸에 세움. [실] 1 획득\n"
			.. "- 퍼펫은 퍼펫티어가 행동하면 같은 번호의 스킬로 공격함(본뜬 대상의 스킬·패시브)\n"
			.. "- 퍼펫: 본뜬 대상 최대 체력의 50%, 받는 버프 효율 −50%, 최종 피해량·회복량 −50%, 모든 스킬 쿨 +1, 스킬마다 [출혈] 1, 스킬 피해가 신앙심으로 증가",
		Damage = 0,
		Range = "Melee",
		Shape = { Kind = "Line", Radius = 1, TargetSide = "Ally" },
		Cooldown = 5,
		Stamina = 20,
		ClassId = "Puppeteer",
	},
	-- 퍼펫티어 풀기: [퍼펫티어]가 있는 동안 호흡 옆에 선다. 묶인 마리오네트를 모두 푼다(스택은 유지).
	{
		Id = "Unbind",
		Name = "풀기",
		Description = "- 조건: [퍼펫티어]를 가진 동안\n"
			.. "- 실에 묶인 [마리오네트]를 모두 해제함(스택은 유지)\n"
			.. "- 최대 체력만 돌아오고 현재 체력은 늘지 않음",
		Damage = 0,
		Range = "Melee",
		Shape = { Kind = "Line", Radius = 1, TargetSide = "Ally" },
		Cooldown = 0,
		Stamina = 0,
		ClassId = "Puppeteer",
	},
	-- 조율자. [칠성] 7에서 열린다(2026-10-25 사용자: 자동 발동이 아니라 버튼).
	{
		Id = "Septentriones",
		Name = "셉텐트리오네스",
		Description = "- 조건: [칠성] 7\n"
			.. "- 스테미나 60 필요. 모자라면 모자란 만큼 체력을 깎고 씀(이 소모로는 죽지 않음).\n"
			.. "- 적중 시 (피해량 ÷ 100)만큼 체력 회복(최대 30)\n"
			.. "- 레이저가 맞을 때마다 [화상] 1, 강타가 맞으면 [화상] 10 부여, 사용 시 맞는 적에게 [융해] 5 부여\n"
			.. "- 대상의 [화상] 1당 이 스킬의 피해량 +10%(최대 400%), 앞 타격이 건 [화상]도 셈.\n"
			.. "- 대상의 [융해] 1당 이 스킬의 피해량 +20%(최대 400%), 위 [화상] 몫과 더해짐.\n"
			.. "- 모두 맞힌 뒤 대상의 [화상]을 한 번 터뜨림.\n"
			.. "- 적중 시 자신이 [화상] 3을 얻음(이 [화상]으로는 죽지 않음).\n"
			.. "- 적중 시 [핵융합 반응] 1 획득\n"
			.. "- 사용 후 [칠성] 초기화\n"
			.. "- 사용 후 3턴 동안 [칠성]을 얻을 수 없음.\n"
			.. "- 별 일곱이 차례로 레이저 7발을 쏜 뒤 북두칠성 꼴로 강타함(1.1 × 7 + 16).",
		Damage = 23.7,
		Range = "Ranged",
		Shape = { Kind = "All" },
		-- 2026-10-31 사용자 컷신: 별이 하나씩 레이저(7) → 북두칠성 꼴로 강타(마지막이 가장 세다)
		HitDamage = { 1.1, 1.1, 1.1, 1.1, 1.1, 1.1, 1.1, 16 }, -- 같은 날 질문 답: 강타가 2/3
		Cooldown = 0,
		Stamina = 60,
		HealthForStamina = true,
		ClassId = "Attuner",
	},
	-- 청의 검사. 방어(가드)와 다른 특별한 스킬 — 늘 열려 있다(패시브 `도발`).
	{
		Id = "Provoke",
		Name = "도발",
		Description = "- 자신에게 [집중력] 1을 줌.\n"
			.. "  - 얻고 2턴이 지나면 사라짐.",
		Damage = 0,
		Range = "Melee",
		Shape = { Kind = "Line", Radius = 1, TargetSide = "Ally" },
		Cooldown = 2,
		Stamina = 0,
		ClassId = "AzureBlade",
	},
}

--[[
	결투사 방어 태세 액티브(2026-11-07 리메이크). 방어 태세에서 1·2번 자리를 갈아 끼운다
	(`BattleSkillEffects.SwapFor` — 청의 검사 [집중력] 변형과 같은 방식).
	Id 는 모션 부서가 `Skills.DuelChallenge`·`Skills.ForcedDuel` 모션으로 쓴다 — 바꾸지 말 것.
	피해량은 사양에 없어 0 이다(대상에게 효과를 건다).
]]
local duelDefenseSkills: { Skill } = {
	{
		Id = "DuelChallenge",
		Name = "결투 신청",
		Description = "- 방어 태세일 때 `앞뒤관통`이 바뀌는 스킬\n"
			.. "- 사용 시 [도발] 5 획득\n"
			.. "- 가장 앞의 적 하나에게 ([도발] × 1)턴 동안 [받는 피해량] +([도발] × 2)%\n"
			.. "- 모든 아군에게 [보호막] (최대 체력 ÷ 20, 최대 10) 부여\n"
			.. "  - [받는 피해량]이 1% 이상인 아군에게는 (최대 체력 ÷ 30, 최대 7)을 더 부여하고, 3턴 동안 [받는 피해량] −30%\n"
			.. "- 이 스킬로 얻은 [보호막]은 공격 태세가 되면 사라짐.",
		Damage = 0,
		Range = "Melee",
		Shape = { Kind = "Row" },
		MaxTargets = 1,
		Cooldown = 3,
		ClassId = "Duelist",
	},
	{
		Id = "ForcedDuel",
		Name = "강제 결투 응수",
		Description = "- 방어 태세일 때 `찔러찔러또찔러`가 바뀌는 스킬\n"
			.. "- 사용 시 [도발] 5 획득\n"
			.. "- 같은 행의 적이 앞 열부터 차례로 스킬 1을 강제로 씀. 맞은 적마다 다음을 부여함.\n"
			.. "  - 받은 피해 × 2%만큼 그로기 게이지 증가(최대 40%)\n"
			.. "  - ([도발] × 2)%만큼 [받는 피해량] 증가\n"
			.. "  - 3턴 동안 [가하는 피해량] −30%\n"
			.. "  - 3턴 동안 가하는 피해량 증가 효과 무효\n"
			.. "- 적에게 [출혈]이 있거나 [받는 피해량]이 30% 이상이면 `결투 신청`이 추가로 발동함.\n"
			.. "- 다음 턴에 [받는 피해량] −20%",
		Damage = 0,
		Range = "Melee",
		Shape = { Kind = "Row" },
		Cooldown = 4,
		ClassId = "Duelist",
	},
}

--[[
	모든 직업이 함께 쓰는 스킬 (요청).

	  가드  이번 턴 받는 피해 70% 감소
	  호흡  이번 턴 받는 피해 25% 증가, 스테미나 30 즉시 회복 (2026-10-03 사용자: '명상' → '호흡'. Id 는 Meditate 그대로)

	직업 목록 뒤에 항상 붙으므로 어떤 직업으로도 쓸 수 있다.
]]
local commonSkills: { Skill } = {
	{
		Id = "Guard",
		Name = "가드",
		Description = "이번 턴 받는 피해가 70% 줄어듦.",
		Damage = 0,
		Range = "Melee",
		Shape = { Kind = "Line", Radius = 1 },
	},
	{
		Id = "Meditate",
		Name = "호흡",
		Description = "이번 턴 받는 피해가 25% 늘지만 스테미나를 30 즉시 회복함.",
		Damage = 0,
		Range = "Melee",
		Shape = { Kind = "Line", Radius = 1 },
	},
}
--[[
	속성 꼬리표 표(사양 4-1). 스킬 Id → 속성. 모든 스킬 목록에 `Attr` 칸으로 채운다(tools/job_base_test 가 빠짐을 검사).
	지속 피해·피해 없는 행동(가드·호흡)도 표기는 한다 — 가드·호흡은 '행동'이라 표기만 물리.
]]
local ATTR_BY_ID: { [string]: string } = {
	-- 주인공 · 공용
	ProtagonistStrike = "Physical", Guard = "Physical", Meditate = "Physical",
	-- 음악가
	Veloce = "Arcane", Crescendo = "Arcane", CrescendoAlForte = "Arcane", Brillante = "Holy",
	-- 결투사
	FrontBackPierce = "Physical", TripleThrust = "Physical", PointBlank = "Physical", DeepBreath = "Physical",
	DuelChallenge = "Holy", ForcedDuel = "Curse",
	-- 퀘이사
	Collapse = "Dark", Singularity = "Dark", Infall = "Physical",
	-- 펄서
	Magnetosphere = "Arcane", Converge = "Arcane", Flare = "Holy",
	-- 월 필그림 · 메이슨 · 브레이커
	Nailing = "Physical", SplitFlock = "Curse", Chorale = "Holy",
	ChiselWork = "Physical", BreakBackWall = "Physical", Consecrate = "Holy",
	Cleave = "Physical", BringDown = "Physical", TearDown = "Physical", SelfCarve = "Physical",
	-- 연금술사(던지기는 병 따라 — 병 없으면 물리)
	Grind = "Nature", Mix = "Water", Throw = "Physical", Poisoning = "Nature",
	-- 광전사
	Tajo = "Physical", Reves = "Physical", Estocada = "Physical", Slam = "Physical", Upswing = "Physical", Kaibyaku = "Physical",
	Carnage = "Physical", CarnageSwap = "Physical",
	-- 조율자
	Megrez = "Fire", Merak = "Fire", Alioth = "Fire", Septentriones = "Fire",
	-- 플로리스트
	Daphne = "Nature", Iris = "Nature", Lythrum = "Nature", Floresco = "Nature",
	-- 퍼펫티어(퍼펫·추가타는 원래 스킬의 꼬리표를 물려받는다)
	ThreadInstinct = "Physical", Constrict = "Curse", RevelDance = "Curse", Mimic = "Curse", Unbind = "Physical",
	-- 청의 검사
	ScabbardStrike = "Physical", TrueIaido = "Physical", IaidoPeak = "Physical", FocusCut = "Physical", Provoke = "Physical",
	SpaceCut = "Arcane",
	-- 적: 슬라임
	SlimeTackle = "Physical", SlimeSpit = "Nature",
	-- 적: 숲·늪 몹
	HitAndRun = "Nature", VineWhip = "Nature", VineBite = "Physical", VineHowl = "Curse",
	FrogPounce = "Physical", MudSpit = "Water", MudPool = "Water",
	SandDevour = "Physical", SandBarrage = "Physical",
	KingCrush = "Physical", KingShare = "Physical",
	SporeSlam = "Nature", SporeSweep = "Nature", SporeCloud = "Nature",
	-- 적: 디버그
	BreakpointBeam = "Arcane", CoreDump = "Arcane", StackTrace = "Arcane", Watchpoint = "Arcane", BreakStorm = "Arcane",
	Sudo = "Arcane", InfiniteRecursion = "Arcane",
	DeleteCells = "Curse", Format = "Curse", BugPlant = "Curse", DependencyHell = "Curse", BlueScreen = "Curse",
	NullPointer = "Dark", ForceQuit = "Dark", ForcedPatch = "Physical", MemoryLeak = "Water", Hotfix = "Holy",
	Overclock = "Fire", KernelPanic = "Fire", KernelPanicBurst = "Fire",
	-- 적: 칼리스토
	CallistoSlash = "Physical", CallistoTrohia = "Physical", CallistoSynthesis = "Physical", CallistoAstro = "Physical",
	CallistoSymberasma = "Physical", CallistoKenos = "Physical", CallistoKenosDive = "Physical", CallistoKenosBomb = "Physical",
	CallistoPhoto = "Fire", CallistoArktos = "Fire",
	CallistoResonance = "Holy", CallistoArtificial = "Holy", CallistoShower = "Holy", CallistoBuried = "Holy",
	CallistoAlioth = "Holy", CallistoMegrez = "Holy", CallistoAlcor = "Holy", CallistoPhecda = "Holy", CallistoMerak = "Holy",
	CallistoDipper = "Holy",
	CallistoSubmerge = "Dark",
}

local function tagAttrs(list: { Skill })
	for _, skill in list do
		skill.Attr = ATTR_BY_ID[skill.Id]
	end
end
for _, list in classSkills do
	tagAttrs(list)
end
for _, list in { upgradeSkills, focusSkills, duelDefenseSkills, commonSkills, enemySkills, mobSkills, bossSkills } do
	tagAttrs(list)
end

local BattleSkills = {}

-- 화면에 쓰는 속성 이름(직업사양_플로리스트_퍼펫티어.md 4-1)
BattleSkills.ATTR_NAMES = {
	Fire = "불", Nature = "자연", Physical = "물리", Water = "물", Dark = "어둠", Holy = "신성", Curse = "저주", Arcane = "마법",
} :: { [string]: string }

-- 스킬의 속성(꼬리표 없으면 물리). 연금술사 던지기는 병 따라 GridBattle 이 따로 정한다
function BattleSkills.AttrOf(skill: Skill): string
	return skill.Attr or "Physical"
end

-- `Shape`(첫 모션)과 `Motions`(그 뒤를 잇는 모션들)를 순서대로 하나의 목록으로. shots = 이번에 나가는 발 수(ShotResource 스킬, 생략하면 전부)
function BattleSkills.AllShapes(skill: Skill, shots: number?): { BattleGrid.Shape }
	local shapes = { skill.Shape }
	for _, motion in skill.Motions or {} do
		table.insert(shapes, motion)
	end
	if not shots then
		return shapes
	end
	local fired = {}
	for index = 1, shots do
		fired[index] = shapes[math.min(index, #shapes)]
	end
	return fired
end

-- 화면에 적을 피해. 발마다 다르면 "10·15·25"
function BattleSkills.DamageText(skill: any): string
	if skill.StageDamage then
		local totals = {}
		for _, hits in skill.StageDamage do
			local sum = 0
			for _, damage in hits do
				sum += damage
			end
			table.insert(totals, tostring(sum))
		end
		return table.concat(totals, " / ")
	end
	return if skill.MotionDamage then table.concat(skill.MotionDamage, "·") else tostring(skill.Damage)
end

--[[
	다단히트(2026-11-06 사용자: "각 타마다 피해량 증가를 받게 하자. 각각이 개별된 타격인거지"):
	한 대상을 여러 번 때리는 스킬은 타 하나하나가 **독립 타격**이다 — 타마다 피해 공식 전체(버프·스킬·받는 피해·치명)를 따로 받는다.
	타마다의 피해를 HitDamage 에 그대로 적는다(합 = Damage). 옛 "합 = 한 방 × 1.2" 환산은 2026-12-23 없앰(사용자).
	  HitDamage    타 수 = 항목 수, 몫 = 그 타의 피해 / 합(카드의 기본 피해 +N 도 이 몫대로 나뉜다)
	  그 밖         한 타, 몫 1 (모션 여러 개인 스킬은 모션마다 `Damage`·`MotionDamage` 가 그 모션 한 타의 몫)
]]
-- 강화 스킬로 나가는가(그로기가 타당 4, 아니면 1). [집중력] 변형도 강화다. 스왑은 조건을 못 채워 약하게 나가는 것이라 아니다
function BattleSkills.IsEnhanced(id: string): boolean
	if id == "CarnageSwap" then
		return false
	end
	for _, list in { upgradeSkills, focusSkills } do
		for _, skill in list do
			if skill.Id == id then
				return true
			end
		end
	end
	return false
end

-- 타마다 skill_base 에 곱할 몫 목록(길이 = 타 수)
function BattleSkills.HitShares(skill: Skill): { number }
	local shares = {}
	local weights = skill.HitDamage
	if weights then
		local sum = 0
		for _, w in weights do
			sum += w
		end
		for _, w in weights do
			table.insert(shares, w / sum)
		end
	else
		shares[1] = 1
	end
	return shares
end

-- 적이 고르는 스킬 목록.
function BattleSkills.Enemy(): { Skill }
	return enemySkills
end

-- 새 몹 스킬 열. 속성 꼬리표 검사가 쓴다.
function BattleSkills.Mobs(): { Skill }
	return mobSkills
end

--[[
	이 적이 고르는 스킬 목록. 정의에 `Skills`(Id 목록)가 있으면 그것, 없으면 슬라임 공격 둘.
	SkillIndex 는 이 목록의 번호다 — 서버·클라이언트가 같은 함수로 본다.
]]
local enemyLists: { [string]: { Skill } } = {}
function BattleSkills.EnemyList(defId: string?): { Skill }
	local ids = if defId then EnemyDefinitions.Get(defId).Skills else nil
	if not ids then
		return enemySkills
	end
	local key = table.concat(ids, ",")
	local list = enemyLists[key]
	if not list then
		list = {}
		for _, id in ids do
			table.insert(list, BattleSkills.ById(id) or enemySkills[1])
		end
		enemyLists[key] = list
	end
	return list
end

-- 그 적이 SkillIndex 번째로 쓰는 스킬(모르는 번호는 첫 스킬로 접는다)
function BattleSkills.OfEnemy(defId: string?, index: any): Skill
	return BattleSkills.ByIndex(BattleSkills.EnemyList(defId), index)
end

-- 보스(디버그·칼리스토) 기술 목록. 속성 꼬리표 검사가 쓴다.
function BattleSkills.Boss(): { Skill }
	return bossSkills
end

-- 강화 스킬 목록. 테스트가 대조하는 데 쓴다.
function BattleSkills.Upgrades(): { Skill }
	return upgradeSkills
end

-- [집중력] 변형 스킬(청의 검사 1·3번 자리를 갈아 끼움). 디버그 패널 직업 정보가 쓴다.
function BattleSkills.Focus(): { Skill }
	return focusSkills
end

-- 결투사 방어 태세 변형 스킬(1·2번 자리를 갈아 끼움)
function BattleSkills.DuelistDefense(): { Skill }
	return duelDefenseSkills
end

-- 모든 직업이 함께 쓰는 스킬(가드·명상).
function BattleSkills.Common(): { Skill }
	return commonSkills
end

--[[
	직업의 스킬 목록. 모르는 직업이면 적 목록으로 접는다 — 빈 목록을 돌려주면
	스킬 바가 통째로 사라지고 왜 그런지 알기 어렵다.
]]
function BattleSkills.ForClass(classId: any): { Skill }
	return classSkills[tostring(classId)] or enemySkills
end

-- 예전 이름. 적 목록을 가리킨다(시험판 `Battle3DController`가 아직 쓴다).
function BattleSkills.All(): { Skill }
	return enemySkills
end

--[[
	번호로 고른다. 범위를 벗어나면 첫 스킬로 접는다(클라이언트가 보낸 값을 믿지 않는다).

	목록을 인자로 받는다 — 직업마다 목록이 다르므로 "어느 목록의 몇 번인지"를
	같이 넘겨야 서버와 클라이언트가 같은 스킬을 가리킨다.
]]
function BattleSkills.ByIndex(list: { Skill }, index: any): Skill
	local number = tonumber(index)
	if not number then
		return list[1]
	end
	return list[math.clamp(math.floor(number), 1, #list)]
end

function BattleSkills.ById(id: string): Skill?
	for _, list in classSkills do
		for _, skill in list do
			if skill.Id == id then
				return skill
			end
		end
	end
	for _, list in { upgradeSkills, focusSkills, riotSkills, duelDefenseSkills, commonSkills, enemySkills, mobSkills, bossSkills } do
		for _, skill in list do
			if skill.Id == id then
				return skill
			end
		end
	end
	return nil
end

-- 사거리 태그를 사람이 읽는 말로. UI가 버튼에 함께 띄운다.
local RANGE_LABELS: { [string]: string } = {
	Melee = "근거리",
	Ranged = "원거리",
	Supporting = "서포팅",
}

function BattleSkills.RangeLabel(skill: Skill): string
	return RANGE_LABELS[skill.Range] or skill.Range
end

--[[
	설명 창에 그릴 범위(2026-12-26 사용자: "범위를 글로 표현하지 말고, 보스 스킬 범위 표시처럼"). 단계·모션마다 한 장, 같은 그림은 한 번만.
	  Rows  6×3 세 줄("..#...|.###..|..#..."). # = 맞는 칸, o = 맞는 칸이면서 대상이 선 칸(아군 스킬은 자신). 화면과 같은 방향(왼쪽 → 적 진영 안쪽)
	  Ally  아군 진영을 겨눈다
	대상은 가운데 행에서 범위가 가장 덜 잘리는 열에 세운다.
]]
export type Area = { Rows: string, Ally: boolean }
function BattleSkills.Areas(skill: Skill): { Area }
	local grid = BattleGrid.New()
	local shapes: { { Shape: BattleGrid.Shape, Grow: number } } = {}
	for _, shape in BattleSkills.AllShapes(skill) do
		for grow = 0, if shape.Stages then #shape.Stages else 0 do
			table.insert(shapes, { Shape = shape, Grow = grow })
		end
	end
	local origin, most = 1, -1
	for x = 1, grid.Width do
		local count = 0
		for _, entry in shapes do
			count += #BattleGrid.CellsInShape(grid, "Enemy", x, 2, entry.Shape, entry.Grow)
		end
		if count > most then
			origin, most = x, count
		end
	end
	local out: { Area }, seen = {}, {}
	for _, entry in shapes do
		local ally = entry.Shape.TargetSide == "Ally"
		local lines = {}
		for y = 1, grid.Height do
			lines[y] = table.create(grid.Width, ".")
		end
		for _, cell in BattleGrid.CellsInShape(grid, "Enemy", origin, 2, entry.Shape, entry.Grow) do
			lines[cell.Y][if ally then grid.Width + 1 - cell.X else cell.X] = "#"
		end
		-- 행 전체·진형 전체는 대상이 어느 열에 서든 같다
		local fixed = not entry.Shape.Cells and (entry.Shape.Kind == "Row" or entry.Shape.Kind == "All")
		local at = if ally then grid.Width + 1 - origin else origin
		if not fixed and lines[2][at] == "#" then
			lines[2][at] = "o"
		end
		local rows = table.concat({ table.concat(lines[1]), table.concat(lines[2]), table.concat(lines[3]) }, "|")
		if not seen[rows] then
			seen[rows] = true
			table.insert(out, { Rows = rows, Ally = ally })
		end
	end
	return out
end

--[[
	스킬이 실제로 덮는 상대 칸 목록.

	origin은 그 라인에서 처음 걸리는 상대 칸이다(사양: "스킬 시작 범위가 적한테 닿은
	시점에서 시작"). 라인에 아무도 없으면 빈 목록 — 없는 상대 자리를 칠하지 않는다.
	단 Row(라인 관통)는 x를 쓰지 않으므로 상대가 없어도 라인 전체가 그대로 범위다.

	**미리보기와 실제 판정이 이 함수를 함께 쓴다.**

	`shape`는 `skill.Shape` 하나만 받는다 — 스킬 하나가 모션을 여럿 가질 수
	있어서(요청: "모션상 단계"), "이 스킬의 범위"가 아니라 "이 모션 하나의
	범위"를 묻는 함수가 됐다. 스킬 전체를 때리려면 `BattleSkills.AllShapes`로
	모션마다 이 함수를 부른다.

	`growCount`는 자원을 캐스터가 몇 개 들고 있는지다 — 그 값을 세는 것(자원
	상한, 캐스터가 누구인지)은 이 파일이 모를 일이라 부르는 쪽이 넘긴다.
	`shape.Stages`가 없는 모션은 넘겨도 무시된다.

	`casterX`는 캐스터 자신이 선 칸이다. `shape.TargetSide == "Ally"`일
	때만 쓴다 — 아군을 겨누는 스킬은 "상대가 처음 걸리는 칸"이 아니라 **캐스터
	자신의 칸**이 기준점이어야 한다(요청: "아군 진형에 스킬 사용"). 안 넘기면
	1번 칸으로 대충 잡는다 — 미리보기처럼 캐스터를 몰라도 대략은 보여야 하는
	자리에서 쓴다.
]]
function BattleSkills.Cells(
	grid: BattleGrid.Grid,
	attackerSide: BattleGrid.Side,
	lane: number,
	shape: BattleGrid.Shape,
	growCount: number?,
	casterX: number?
): { BattleGrid.Cell }
	if shape.TargetSide == "Ally" then
		return BattleGrid.CellsInShape(grid, attackerSide, casterX or 1, lane, shape, growCount)
	end
	local targetSide = BattleGrid.Opposing(attackerSide)
	-- 라인 전체·진형 전체는 x를 쓰지 않으므로 상대가 없어도 그대로 범위다(조율자 알리오스·셉텐트리오네스)
	if shape.Kind == "Row" or (shape.Kind == "All" and not shape.Cells) then
		return BattleGrid.CellsInShape(grid, targetSide, 1, lane, shape, growCount)
	end
	local anchor = select(1, BattleGrid.AnchorColumn(grid, targetSide, lane, shape.Anchor))
	if not anchor then
		return {}
	end
	return BattleGrid.CellsInShape(grid, targetSide, anchor, lane, shape, growCount)
end

--[[
	`skill.GrowResource`를 `rawStack`개 들고 있을 때 몇 칸 자랄지.

	나누는 몫만 여기서 정한다 — 실제 스택 수를 읽는 것(누구의 상태를 볼지)은
	`GridBattle`·클라이언트 미리보기가 각자의 자리에서 한다. 여기 몰아 두는 건
	`GrowDivisor` 나눗셈 규칙이 부르는 쪽마다 따로 적히면 어긋나기 쉬워서다.
]]
function BattleSkills.GrowCount(skill: Skill, rawStack: number): number
	if not skill.GrowResource then
		return 0
	end
	return math.floor(math.max(0, rawStack - (skill.GrowOffset or 0)) / (skill.GrowDivisor or 1))
end

-- 위 칸들 중 실제로 유닛이 있는 것. 대미지 대상이다(아군을 겨누면 아군이 대상이다).
-- `shape`도 `Cells`와 같은 이유로 모션 하나만 받는다 — 스킬 전체는 `AllShapes`로 모아 부른다.
function BattleSkills.Targets(
	grid: BattleGrid.Grid,
	attackerSide: BattleGrid.Side,
	lane: number,
	shape: BattleGrid.Shape,
	growCount: number?,
	casterX: number?
): { string }
	local targetSide = if shape.TargetSide == "Ally" then attackerSide else BattleGrid.Opposing(attackerSide)
	local hit: { string } = {}
	local seen: { [string]: boolean } = {}
	for _, cell in BattleSkills.Cells(grid, attackerSide, lane, shape, growCount, casterX) do
		local occupant = BattleGrid.Occupant(grid, targetSide, cell.X, cell.Y)
		-- (2026-10-02 사용자: 보스 부위의 같은 라인 제한을 없앰 — 범위 칸에 걸치면 맞는다)
		if occupant and not seen[occupant] then
			seen[occupant] = true
			table.insert(hit, occupant)
		end
	end
	return hit
end

return BattleSkills
