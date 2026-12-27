--!strict
--[[
	Keywords — 카드·스킬 글에 나오는 **대괄호 낱말**의 사전.

	카드 설명은 오래도록 `[꽉 찬 병]`, `[도발]`, `[가하는 피해량 증가]` 같은 낱말을
	써 왔지만 그것들이 무엇인지는 어디에도 적혀 있지 않았다. 글쓴이의 머릿속에만
	있었고, 그래서 같은 것을 `[받는 피해 증가]`와 `[받는 피해량 증가]`로 나눠 쓰는
	일이 생겼다.

	이 표는 세 가지를 한다.
	  1. 어떤 낱말이 **정식 키워드**인지 정한다 (오타를 테스트가 잡는다)
	  2. 게임 안에서 낱말에 설명을 띄운다
	  3. 편집기가 "이 카드의 수치가 어떤 키워드에 붙는지" 고르게 한다

	--------------------------------------------------------------------------
	카드의 레벨 수치와 어떻게 이어지나

	카드는 `Levels`에 레벨별 값을 들고 `{1}` 자리표시자로 글에 꽂는다. 거기에
	`LevelKeywords`를 붙이면 그 사다리가 **어떤 키워드의 값인지**가 분명해진다.

	  Description   = "가하는 피해량이 {1}% 증가함."
	  Levels        = { { 3, 4, 5, 6, 7, 8 } }
	  LevelKeywords = { "DamageDealt" }

	값은 **카드마다 따로**다(요청). 키워드는 "무엇에 붙는 값인가"만 말하고,
	얼마인지는 카드가 정한다 — 만족감과 절박함이 같은 키워드를 쓰면서 세기가
	다를 수 있어야 하기 때문이다.
]]

--[[
	`Neutral` — 이롭다·해롭다로 못 가르는 것들(요청). 부호로 방향을 가르는
	수치(`가하는 피해량`처럼 음수면 반대로 도는 것들)를 전부 `Buff`로 적어
	두면 음수일 때 거짓말이 된다. "중립 상태이상"으로 표시된다.
]]
export type Kind = "Buff" | "Debuff" | "Status" | "Resource" | "Neutral"

export type Keyword = {
	Id: string,
	-- 글에 실제로 적히는 말. `[이 이름]`으로 쓴다.
	Name: string,
	Kind: Kind,
	Description: string,
	--[[
		수치를 붙일 수 있는 키워드인지. 참이면 편집기가 레벨 사다리를 붙일 수 있다.
		[출혈]처럼 수치 자체가 상태이상 정의에 있는 것은 거짓이다.
	]]
	Scalable: boolean,
	-- 화면에 쓰는 단위. "%" 또는 "" (개수·턴).
	Unit: string,
}

local Keywords = {}

local LIST: { Keyword } = {
	--=== 공용 버프·디버프 ===--
	{
		Id = "DamageDealt",
		Name = "가하는 피해량",
		Kind = "Neutral",
		Description = "가하는 피해가 표기된 수치(%)만큼 늘어남.\n"
			.. "같은 칸 안의 [가하는 피해량]은 서로 곱해짐(1.3 × 1.2).\n"
			.. "계산: 기본 = 스킬 기본 피해 × (1 + 무기%) → 합산 = 기본 × (1 + [가하는 피해량]%) → 최종 = 합산 × (1 + 스킬 피해 증가%) × (1 + [받는 피해량]%)",
		Scalable = true,
		Unit = "%",
		Color = "#ff8a52",
	},
	{
		Id = "DamageTaken",
		Name = "받는 피해량",
		Kind = "Neutral",
		Description = "받는 피해가 표기된 수치(%)만큼 늘어남. 음수면 줄어듦.\n"
			.. "수치끼리는 더해짐. 속성 저항(음수로 더함)과 기름의 화염 +50%도 같은 칸에 더함.\n"
			.. "계산: 최종 피격량 = 공격자의 합산 피해 × (1 + [받는 피해량]% + 속성 보정% − 속성 저항%)",
		Scalable = true,
		Unit = "%",
		Color = "#e05a5a",
	},
	{
		Id = "CritChance",
		Name = "치명타 확률",
		Kind = "Neutral",
		Description = "치명타가 터질 확률이 표기된 수치(%)만큼 늘어남.\n"
			.. "수치끼리는 더해짐. 합이 100%를 넘으면 넘은 만큼 [치명타 피해량]이 늘어남.\n"
			.. "계산: 최종 확률 = 기본 확률% + [치명타 확률]%",
		Scalable = true,
		Unit = "%",
		Color = "#ffd166",
	},
	{
		Id = "CritDamage",
		Name = "치명타 피해량",
		Kind = "Neutral",
		Description = "치명타로 가하는 피해가 표기된 수치(%)만큼 늘어남. 수치끼리는 더해짐.\n"
			.. "계산: 치명타 피해 = 최종 피해 × (200% + [치명타 피해량]%)",
		Scalable = true,
		Unit = "%",
		Color = "#ffb03a",
	},
	{
		Id = "HealDealt",
		Name = "주는 회복량",
		Kind = "Neutral",
		Description = "아군에게 주는 회복이 표기된 수치(%)만큼 늘어남. 수치끼리는 더해짐.\n"
			.. "계산: 최종 회복량 = 기본 회복량 × (1 + [주는 회복량]% + [받는 회복량]%)",
		Scalable = true,
		Unit = "%",
		Color = "#4fd0a0",
	},
	{
		Id = "HealTaken",
		Name = "받는 회복량",
		Kind = "Neutral",
		Description = "자연 회복을 포함해 자신에게 들어오는 모든 회복이 표기된 수치(%)만큼 늘어남. 수치끼리는 더해짐.\n"
			.. "계산: 최종 회복량 = 기본 회복량 × (1 + [주는 회복량]% + [받는 회복량]%)",
		Scalable = true,
		Unit = "%",
		Color = "#6fdc8c",
	},
	{
		Id = "BuffDealt",
		Name = "주는 버프 효율",
		Kind = "Neutral",
		Description = "내가 거는 버프의 효율이 표기된 수치(%)만큼 늘어남. 자신에게 거는 버프도 포함함.\n"
			.. "수치끼리는 더해짐.\n"
			.. "예) [가하는 피해량] +50% 버프를 [주는 버프 효율] 50%로 걸면 +100%가 됨.\n"
			.. "계산: 최종 버프 수치 = 기본 수치 + [주는 버프 효율] + [받는 버프 효율]",
		Scalable = true,
		Unit = "%",
		Color = "#c8d95a",
	},
	{
		Id = "BuffTaken",
		Name = "받는 버프 효율",
		Kind = "Neutral",
		Description = "내가 받는 버프의 효율이 표기된 수치(%)만큼 늘어남. 수치끼리는 더해짐.\n"
			.. "계산: 최종 버프 수치 = 기본 수치 + [주는 버프 효율] + [받는 버프 효율]",
		Scalable = true,
		Unit = "%",
		Color = "#9ee08a",
	},
	{
		Id = "Accuracy",
		Name = "명중률",
		Kind = "Neutral",
		Description = "기본 100%.\n"
			.. "100%가 넘으면 넘은 양의 1/3(소수점 버림)만큼 [치명타 확률]이 늘어남.\n"
			.. "100% 아래면 (100% − 현재 명중률)의 확률로 공격이 빗나감.",
		Scalable = true,
		Unit = "%",
		Color = "#c0d46a",
	},
	{
		Id = "Reflect",
		Name = "반사 피해",
		Kind = "Buff",
		Description = "맞았을 때 공격자에게 고정 피해를 되돌려 줌. 비율 반사와 고정값 반사가 있음.\n"
			.. "계산: 반사 피해 = 최종 피격량 × [반사 피해]%, 고정값이면 지정된 값 그대로\n"
			.. "기술에 반사 공식이 따로 있으면 그 공식을 따름.",
		Scalable = true,
		Unit = "",
		Color = "#a88ce0",
	},
	{
		Id = "Shield",
		Name = "보호막",
		Kind = "Buff",
		Description = "받는 피해의 {100}%를 대신 흡수하고, 흡수한 만큼 줄어듦.\n"
			.. "남은 양은 다음 턴까지 이어짐.\n"
			.. "한 유닛이 가진 보호막은 합쳐서 최대 50임.",
		Scalable = true,
		Unit = "",
		Color = "#5ce0d0",
	},

	--=== 상태이상 (상태이상.md) ===--
	{
		Id = "Bleed",
		Name = "출혈",
		Kind = "Debuff",
		Description = "매 턴 현재 체력의 2%만큼 물리 피해를 입음. 턴이 끝나면 1 줄어듦.\n"
			.. "이 피해로는 죽지 않으며, 피해가 0 아래로 내려가지 않음.\n"
			.. "계산: 최종 [출혈] 피해 = 최대 체력 × 0.05 × (1 − 물리 피해 경감%)",
		Scalable = false,
		Unit = "",
		Color = "#d64252",
	},
	{
		Id = "Poison",
		Name = "독",
		Kind = "Debuff",
		Description = "매 턴 수치만큼 방어를 무시하는 고정 피해를 입음. 턴이 끝나면 3 줄어듦.\n"
			.. "[받는 피해량] 증가의 영향을 받지 않으며, 이 피해로는 죽지 않음.",
		Scalable = true,
		Unit = "",
		Color = "#7ec25a",
	},
	{
		Id = "Burn",
		Name = "화상",
		Kind = "Debuff",
		Description = "매 턴 최대 체력의 (2% + 0.1% × 화상 수치)만큼 화염 피해를 입음(수치가 1 이상이면 최소 2.1%). 턴이 끝나면 1 줄어듦.\n"
			.. "화염 저항의 영향을 받고, 최대 40스택임. 이 피해로는 죽지 않으며, 피해가 0 아래로 내려가지 않음.\n"
			.. "계산: 최종 [화상] 피해 = 최대 체력 × (2% + 0.1% × [화상] 수치) × (1 + [받는 피해량]% − 화염 저항%)",
		Scalable = true,
		Unit = "",
		Color = "#ff7a2f",
	},
	{
		Id = "Gorge",
		Name = "포식",
		Kind = "Buff",
		Description = "샌드웜이 먹은 뼈의 수. 최대 6.\n[몰아치기]가 이 수만큼 공격하고 모두 소모함.\n남아 있으면 턴이 끝날 때마다 [땅울림]으로 아군 모두가 피해를 입음.",
		Scalable = false,
		Unit = "",
		Color = "#e0b46a",
	},
	{
		Id = "Spore",
		Name = "포자",
		Kind = "Debuff",
		Description = "쌓인 수 5마다 받는 피해 한 대에 +1. 배율을 모두 곱한 뒤 더함.\n"
			.. "더 쌓이지 않으면 2턴 뒤 한꺼번에 사라짐. 쌓일 때마다 2턴을 다시 셈.",
		Scalable = false,
		Unit = "",
		Color = "#b7a05a",
	},
	{
		Id = "Mud",
		Name = "진흙",
		Kind = "Debuff",
		Description = "2턴 동안 한 턴에 상하좌우 한 칸까지만 옮길 수 있음.\n"
			.. "턴을 시작한 칸이 기준이라 준비 단계에서 여러 번 끌어도 같음. 자리 바꾸기도 둘 다 지켜야 함.",
		Scalable = false,
		Unit = "",
		Color = "#7a6244",
	},
	{
		Id = "Oil",
		Name = "기름",
		Kind = "Debuff",
		Description = "화염 피해를 50% 더 받음. 화염 피해 경감으로 취급하며, 곱해서 적용됨.",
		Scalable = false,
		Unit = "",
		Color = "#a89b4a",
	},
	{
		Id = "Taunt",
		Name = "도발",
		Kind = "Neutral",
		Description = "아군에게 향할 공격을 자신이 가로챌 확률이 생김. 공격을 한 번 가로챌 때마다 1 줄어듦.\n"
			.. "계산: 가로챌 확률% = ([도발] × 10) × (1 − 원래 대상의 현재 체력 ÷ 최대 체력)",
		Scalable = true,
		Unit = "",
		Color = "#ff6fae",
	},
	{
		Id = "Overheal",
		Name = "과다 회복",
		Kind = "Debuff",
		Description = "받는 회복이 크게 줄어듦. 수치만큼 곱해서 적용하며, 최종 [받는 회복량]은 음수가 되지 않음.\n"
			.. "계산: 최종 회복량 = 기본 회복량 × (1 − 과다 회복% × 8)",
		Scalable = true,
		Unit = "%",
		Color = "#c96fd4",
	},
	{
		Id = "Brand",
		Name = "낙인",
		Kind = "Debuff",
		Description = "- 3턴 유지, 최대 20스택.\n"
			.. "- [받는 회복량] −50%.\n"
			.. "- 월 필그림의 `갈라진 신도`·`합창`이 스택 1당 [가하는 피해량] +5%.",
		Scalable = true,
		Unit = "%",
		Color = "#e0609a",
	},
	-- 2026-10-04 월 필그림 리워크
	{
		Id = "Tetanus",
		Name = "파상풍",
		Kind = "Debuff",
		Description = "- 월 필그림 전용, 최대 10스택.\n"
			.. "- 스택 1당 [가하는 피해량] −15%(곱연산). [광신]과 합쳐 최대 −40%.\n"
			.. "- 스택 1당 5% 확률로 스킬이 실패.\n"
			.. "- 걸릴 때 스택 1당 [쇼크] 1을 얻음.\n"
			.. "- 매 턴 스택만큼 [출혈]을 얻고 1 줄어듦.\n"
			.. "- 스택이 10이 되면 최대 체력의 4% 피해를 받고 초기화. 이후 2턴 동안 면역.",
		Scalable = true,
		Unit = "",
		Color = "#8a6a3a",
	},
	{
		Id = "Shock",
		Name = "쇼크",
		Kind = "Debuff",
		Description = "- 3턴 유지, 최대 10스택.\n"
			.. "- 스택 1당 [받는 피해량] +6%. [광신]과 합쳐 최대 +30%.\n"
			.. "- 스택이 3 이상이면 [경련] 1을 얻음.",
		Scalable = true,
		Unit = "",
		Color = "#e8d84a",
	},
	{
		Id = "Spasm",
		Name = "경련",
		Kind = "Debuff",
		Description = "- 최대 1스택.\n"
			.. "- 걸린 턴에 스킬을 쓰면 최대 체력의 1% 피해를 받고 그로기 게이지가 10% 참.\n"
			.. "- 턴이 끝나면 사라지고, 이후 3턴 동안 걸리지 않음.",
		Scalable = false,
		Unit = "",
		Color = "#62d2e6",
	},
	{
		Id = "Groggy",
		Name = "그로기",
		Kind = "Debuff",
		Description = "한 턴 동안 어떤 행동도 할 수 없음.",
		Scalable = false,
		Unit = "",
		Color = "#b0a8c0",
	},

	--=== 결투사 전용 상태이상 ===--
	{
		Id = "AttackStance",
		Name = "공격 태세",
		Kind = "Status",
		Description = "- 액티브 스킬이 공격 태세용으로 바뀜.\n"
			.. "- 공격을 받을 때 10% 확률로 패링(자동 패링 확률은 전부 합쳐 최대 50%)\n"
			.. "- [받는 피해량] +15%\n"
			.. "- [가하는 피해량] +(20 + [집중] × 2)%\n"
			.. "- [치명타 확률] +15%\n"
			.. "- [치명타 피해량] +([치명타 확률] ÷ 2)%(최대 40%)\n"
			.. "- 모든 타격이 [출혈] 1을 부여함.",
		Scalable = false,
		Unit = "",
		Color = "#b8503c",
	},
	{
		Id = "DefenseStance",
		Name = "방어 태세",
		Kind = "Status",
		Description = "- 액티브 스킬이 방어 태세용으로 바뀜.\n"
			.. "- [받는 피해량] −(15 + [집중] × 1.25)%\n"
			.. "- [가하는 피해량] −(55 − [집중] × 2.5)%\n"
			.. "- [집중]의 자동 패링이 꺼짐.\n"
			.. "  - 대신 공격을 받을 때 (20 + [집중] × 5)% 확률로 패링(자동 패링 확률은 전부 합쳐 최대 50%)\n"
			.. "  - 궁극기·패링 불가 스킬에도 발동함.",
		Scalable = false,
		Unit = "",
		Color = "#4a7ab8",
	},

	--=== 직업 자원 ===--
	{
		Id = "Note",
		Name = "음표",
		Kind = "Resource",
		Description = "- 4분·8분·16분음표로 나뉘며 종류마다 거는 버프가 다름.\n"
			.. "- 어느 음표든 값은 1이며, 종류별로 나누지 않고 한곳에 쌓임.\n"
			.. "- 4분음표(보라)\n"
			.. "  - 아군 스테미나 획득량 +(2 × 개수)%\n"
			.. "  - 아군 [치명타 확률] +(0.5 × 개수)%\n"
			.. "  - 자신의 두 번째 턴마다 아군에게 [보호막] (1 × 개수)\n"
			.. "- 8분음표(분홍)\n"
			.. "  - 아군 [치명타 확률]·[치명타 피해량] +(1 × 개수)%\n"
			.. "  - 적 스테미나 획득량 −(2 × 개수)%\n"
			.. "- 16분음표(옅은 남색)\n"
			.. "  - 아군 [치명타 확률] **−**(0.5 × 개수)%\n"
			.. "  - 아군 [치명타 피해량] +(2 × 개수)%\n"
			.. "  - 아군 [가하는 피해량] +(1.5 × 개수)%",
		Scalable = true,
		Unit = "",
		Color = "#e884b0",
	},
	{
		Id = "Meter",
		Name = "박자표",
		Kind = "Resource",
		Description = "- 1에서 시작해 3까지 오름.\n"
			.. "- 값에 따라 [음표] 최대치가 늘어남.\n"
			.. "  - 값 1: 4개\n"
			.. "  - 값 2: 8개\n"
			.. "  - 값 3: 16개\n"
			.. "- 값 1당 [음표] 획득량 +1.\n"
			.. "- 최대치에서 `크레셴도`를 쓰면 [음표]가 전부 사라지고 값이 1 오름.\n"
			.. "- 값이 3이고 [음표]가 16개 이상이면 `크레셴도`가 `Cresc. al forte`로 강화됨.\n"
			.. "- 연출\n"
			.. "  - 값 1: 플레이어 뒤에 작은 보표 하나\n"
			.. "  - 값 2: 큰 보표 하나\n"
			.. "  - 값 3: 큰 보표 넷\n"
			.. "  - [음표]가 가득 차면 가장 많은 [음표]의 색으로 빛남.",
		Scalable = true,
		Unit = "",
		Color = "#60c6d6",
	},
	{
		Id = "Brillante",
		Name = "브릴란테",
		Kind = "Buff",
		Description = "[치명타 확률]과 [치명타 피해량]이 [브릴란테] × 1.5만큼 늘어남.",
		Scalable = true,
		Unit = "",
		Color = "#f0a6d8",
	},
	{
		Id = "Focus",
		Name = "집중",
		Kind = "Resource",
		Description = "- 최대 8스택, 지속시간 무제한.\n"
			.. "- 스택 1당 [받는 피해량] −1%, [가하는 피해량] +2%.\n"
			.. "- 최대 스택이면 패링 확률 +10%. 간파와 합산됨(자동 패링 확률은 전부 합쳐 최대 50%).\n"
			.. "- 공격 태세에서 4스택 이상일 때 패링도 막기도 못 하면 4스택을 써서 자동 패링함.\n"
			.. "  - 턴당 1회, 궁극기·패링 불가 스킬에도 발동함.",
		Scalable = true,
		Unit = "",
		Color = "#8fb8ff",
	},
	{
		Id = "Rage",
		Name = "분노",
		Kind = "Resource",
		Description = "- 최대 8스택. 턴이 지나도 사라지지 않음.\n"
			.. "- 스택 1당 [가하는 피해량] +5%.",
		Scalable = true,
		Unit = "",
		Color = "#ff5f5f",
	},
	-- 전쟁광(2026-12-21 사용자 원안, 2판 2026-12-22)
	{
		Id = "Order",
		Name = "질서",
		Kind = "Buff",
		Description = "- 최대 1스택. [폭동]으로 바뀌기 전까지 사라지지 않음.\n"
			.. "- `츠바이핸더`를 쥐고, 스킬이 `탈류`·`헤베스`·`에스토카다`로 바뀜.\n"
			.. "- [받는 피해량] −10%, [가하는 피해량] +20%.",
		Scalable = false,
		Unit = "",
		Color = "#c9d4e8",
	},
	{
		Id = "Riot",
		Name = "폭동",
		Kind = "Buff",
		Description = "- 최대 1스택. [질서]로 바뀌기 전까지 사라지지 않음.\n"
			.. "- `버스터 소드`를 쥐고, 스킬이 `내려찍기`·`올려치기`·`천지개벽`으로 바뀜.\n"
			.. "- [받는 피해량] +30%, [가하는 피해량] +40%.",
		Scalable = false,
		Unit = "",
		Color = "#e0603a",
	},
	{
		Id = "Discipline",
		Name = "규율",
		Kind = "Resource",
		Description = "- 최대 10스택. 턴이 지나도 사라지지 않음.\n"
			.. "- [질서]일 때만 효과: 스택 1당 [가하는 피해량] +2%.\n"
			.. "- 10에서 더 얻는 만큼은 [분노]가 됨.",
		Scalable = true,
		Unit = "",
		Color = "#9fb6d8",
	},
	{
		Id = "Chaos",
		Name = "혼돈",
		Kind = "Resource",
		Description = "- 최대 10스택. 턴이 지나도 사라지지 않음.\n"
			.. "- [폭동]일 때만 효과: 스택 1당 [가하는 피해량] +3%, [받는 피해량] +2%.\n"
			.. "- 10에서 더 얻는 만큼은 [분노]가 됨.",
		Scalable = true,
		Unit = "",
		Color = "#d8573f",
	},
	{
		Id = "Opening",
		Name = "빈틈",
		Kind = "Debuff",
		Description = "- 최대 3스택. 턴이 지나도 사라지지 않음.\n"
			.. "- 스택 1당 [받는 피해량] +5%.",
		Scalable = true,
		Unit = "",
		Color = "#e8c66a",
	},
	{
		Id = "Mass",
		Name = "질량",
		Kind = "Resource",
		Description = "- 최대 1000스택. 턴이 지나도 사라지지 않음.\n"
			.. "- 스택 1당 [가하는 피해량] +0.1%, [받는 피해량] −0.025%.\n"
			.. "- 매 턴 시작 시 스택 100당 [중력] +1.\n"
			.. "- 스택 100당 [중력] 상한 +1.",
		Scalable = true,
		Unit = "",
		Color = "#9aa4c8",
	},
	{
		Id = "Gravity",
		Name = "중력",
		Kind = "Buff",
		Description = "- 최대 10스택. 턴이 지나도 사라지지 않음.\n"
			.. "- 매 턴 시작 시 [도발]이 ([중력] ÷ 2)보다 적으면 ([중력] ÷ 2)로 갱신함.\n"
			.. "- 자신과 같은 행에 있지 않은 적이 공격할 때, 그 적의 [가하는 피해량] −([중력])%.",
		Scalable = true,
		Unit = "",
		Color = "#7e76a8",
	},
	{
		Id = "Pull",
		Name = "끌림",
		Kind = "Debuff",
		Description = "- 최대 1스택, 3턴 유지.\n"
			.. "- [중력]을 가진 대상에게 맞으면 [받는 피해량] +15%.\n"
			.. "- 턴이 끝나면 [중력]을 가진 대상이 선 위치와 가장 가까운 쪽으로 한 칸 이동함.",
		Scalable = true,
		Unit = "",
		Color = "#8f86c0",
	},
	{
		Id = "Pierce",
		Name = "방어관통",
		Kind = "Buff",
		Description = "- 1턴 유지.\n"
			.. "- 공격이 맞는 대상의 [받는 피해량] 감소와 [보호막]을 수치(%)만큼 무시함.",
		Scalable = true,
		Unit = "",
		Color = "#d8a35a",
	},
	{
		Id = "Field",
		Name = "자기장",
		Kind = "Buff",
		Description = "- 3턴 유지, 최대 1스택.\n"
			.. "- [받는 피해량] −25%.\n"
			.. "- 맞으면 공격자에게 [감극]을 부여하고 `수렴`으로 반격함.\n"
			.. "  - 반격은 [공명]을 소모하지 않으며, `수렴`의 첫 번째 공격만 나감.",
		Scalable = true,
		Unit = "",
		Color = "#6ad0ff",
	},
	{
		Id = "Depolar",
		Name = "감극",
		Kind = "Debuff",
		Description = "- 2턴 유지, 최대 3스택.\n"
			.. "- 새로 부여될 때마다 지속시간이 갱신됨.\n"
			.. "- 스택 1당 [받는 피해량] +15%.\n"
			.. "- [감극]이 있는 채로 [자기장]이 있는 대상을 공격하면 [감극]을 1 더 얻고, 그 대상은 [공명] 1을 얻음.",
		Scalable = true,
		Unit = "",
		Color = "#b47ae0",
	},
	{
		Id = "Resonate",
		Name = "공명",
		Kind = "Resource",
		Description = "- 최대 3스택. 턴이 지나도 사라지지 않음.\n"
			.. "- 스택 1당 [가하는 피해량] +20%.\n"
			.. "- 펄서의 `수렴`이 모두 소모함.",
		Scalable = true,
		Unit = "",
		Color = "#5ad0b0",
	},
	{
		Id = "Zeal",
		Name = "광신",
		Kind = "Debuff",
		Description = "- 3턴 유지.\n"
			.. "- 스택 1당 [받는 피해량] +3%, [가하는 피해량] −2%.\n"
			.. "- [쇼크]와 합친 [받는 피해량]은 최대 +30%, [파상풍]과 합친 [가하는 피해량]은 최대 −40%.\n"
			.. "- 건 월 필그림의 신앙심 10마다 스택의 효과가 10% 강해짐(최대 +50%, 곱연산).",
		Scalable = true,
		Unit = "",
		Color = "#b25ad0",
	},
	{
		Id = "Wall",
		Name = "벽",
		Kind = "Buff",
		Description = "- 3턴 유지, 최대 5스택.\n"
			.. "- 스택 1당 [받는 피해량] −5%, 자동 회피·패링 확률 +2%(자동 패링·회피 확률은 전부 합쳐 최대 50%).\n"
			.. "- 건 월 메이슨의 신앙심 10마다 스택의 효과가 10% 강해짐(최대 +50%, 곱연산).",
		Scalable = true,
		Unit = "",
		Color = "#c9b184",
	},
	{
		Id = "Ruin",
		Name = "허물 벽",
		Kind = "Resource",
		Description = "- 전투가 끝날 때까지 유지, 최대 5스택.\n"
			.. "- 스택 1당 [가하는 피해량] +5%, [받는 피해량] +3%(더하기).",
		Scalable = true,
		Unit = "",
		Color = "#d08a5a",
	},
	{
		Id = "Herb",
		Name = "약재",
		Kind = "Resource",
		Description = "- 최대 6스택.\n"
			.. "- 스택 1당 [받는 회복량] +1%(더하기).\n"
			.. "- 회복을 두 번 받을 때마다 1 줄어듦. 자연 회복은 세지 않음.",
		Scalable = true,
		Unit = "",
		Color = "#8ecf72",
	},
	{
		Id = "Extract",
		Name = "원액",
		Kind = "Resource",
		Description = "- 최대 4스택.\n"
			.. "- 체력이 10% 이하로 떨어지면 1을 써서 최대 체력의 10%를 회복.\n"
			.. "  - 기본 회복량으로 취급해 [받는 회복량]·[주는 회복량]의 영향을 받음.",
		Scalable = true,
		Unit = "",
		Color = "#5ec8a8",
	},
	{
		Id = "BrokenBottle",
		Name = "깨진 병",
		Kind = "Resource",
		Description = "- 최대 8스택.\n"
			.. "- `던지기`를 쓸 때마다 1 얻음.\n"
			.. "- 스택 1당 [가하는 피해량] +3%.",
		Scalable = true,
		Unit = "",
		Color = "#c9a46a",
	},
	{
		Id = "EmptyBottle",
		Name = "빈 병",
		Kind = "Resource",
		Description = "- 최대 8스택.\n"
			.. "- 전투 시작 시 5를 얻고, 이후 2턴마다 1 얻음.\n"
			.. "- `섞기`에서 [원액]과 같은 수만큼 써서 [꽉 찬 병]을 만듦.",
		Scalable = true,
		Unit = "",
		Color = "#9fb6c4",
	},
	{
		Id = "FullBottle",
		Name = "꽉 찬 병",
		Kind = "Resource",
		Description = "- 한 상태 안에 네 종류가 들어 있음.\n"
			.. "  - 회복 병\n"
			.. "    - 체력이 5% 이하로 떨어지면 1을 써서 최대 체력의 25% 회복.\n"
			.. "    - 기본 회복량으로 취급해 [받는 회복량]·[주는 회복량]의 영향을 받음.\n"
			.. "    - 없으면 발동하지 않음.\n"
			.. "  - 독 병: `던지기`로 맞힌 대상에게 [독] 10 부여.\n"
			.. "  - 화염병: `던지기`로 맞힌 대상에게 [화상] 10 부여.\n"
			.. "  - 기름 병: `던지기`로 맞힌 대상에게 [기름] 5 부여.",
		Scalable = true,
		Unit = "",
		Color = "#6ec4dc",
	},
	{
		Id = "HealBottle",
		Name = "회복 병",
		Kind = "Resource",
		Description = "- 체력이 5% 이하로 떨어지면 1을 써서 최대 체력의 25% 회복.\n"
			.. "  - 기본 회복량으로 취급해 [받는 회복량]·[주는 회복량]의 영향을 받음.\n"
			.. "  - 없으면 발동하지 않음.",
		Scalable = true,
		Unit = "",
		Color = "#7ee0a0",
	},
	{
		Id = "PoisonBottle",
		Name = "독 병",
		Kind = "Resource",
		Description = "`던지기`로 맞힌 대상에게 [독] 10을 부여함.",
		Scalable = true,
		Unit = "",
		Color = "#8cd070",
	},
	{
		Id = "FireBottle",
		Name = "화염병",
		Kind = "Resource",
		Description = "`던지기`로 맞힌 대상에게 [화상] 10을 부여함.",
		Scalable = true,
		Unit = "",
		Color = "#ff9450",
	},
	{
		Id = "OilBottle",
		Name = "기름 병",
		Kind = "Resource",
		Description = "`던지기`로 맞힌 대상에게 [기름] 5를 부여함.",
		Scalable = true,
		Unit = "",
		Color = "#b8a860",
	},

	--=== 조율자 (조건부 획득, 2026-10-25) ===--
	{
		Id = "Star",
		Name = "칠성",
		Kind = "Resource",
		Description = "- 최대 7스택, 턴이 지나도 사라지지 않음.\n"
			.. "- 스택 1당 [가하는 피해량] +3%.\n"
			.. "- 일곱 별(메그레즈·메라크·알리오스·알카이드·미자르·페크다·두베)이 하나씩 줌.\n"
			.. "  - 별마다 `셉텐트리오네스`를 쓰기 전까지 한 번만.\n"
			.. "- 7스택이 되면 `셉텐트리오네스`가 열리고, 쓰면 초기화됨.",
		Scalable = true,
		Unit = "",
		Color = "#ffe9a8",
	},
	{
		Id = "Melt",
		Name = "융해",
		Kind = "Debuff",
		Description = "- 최대 20스택, 특수 화상.\n"
			.. "- 턴이 끝날 때 (융해 × 1.5)만큼 [화상]을 얻음(소수점 버림).\n"
			.. "- 턴이 끝날 때 (대상의 [화상] × 융해 × 75%)만큼 화염 피해를 받고 사라짐.\n"
			.. "  - 융해 1당 피해는 최대 75.\n"
			.. "  - 이 피해로는 죽지 않음.",
		Scalable = true,
		Unit = "",
		Color = "#ff4fa0",
	},
	{
		Id = "Fusion",
		Name = "핵융합 반응",
		Kind = "Neutral",
		Description = "- 최대 1스택, 턴이 지나도 사라지지 않음.\n"
			.. "- [가하는 피해량] +400%, [받는 피해량] +400%.\n"
			.. "- 턴마다 [받는 피해량] 증가는 50%p, [가하는 피해량] 증가는 10%p씩 줄어듦.\n"
			.. "- [칠성] 획득 효율 2배.\n"
			.. "- 다시 얻으면 처음 세기로 돌아감.",
		Scalable = false,
		Unit = "",
		Color = "#9fd8ff",
	},
	{
		Id = "Bind",
		Name = "묶임",
		Kind = "Debuff",
		Description = "- 그 턴 동안 한 칸 옮길 때마다 발걸음이 2개씩 듦. 턴이 끝나면 풀림.\n"
			.. "- 한 번 묶이면 이후 2턴 동안은 다시 묶이지 않음.\n"
			.. "  - 조율자 `미자르`(파티일 때)·칼리스토 `심베라즈마`·디버그 검수가 같은 규칙과 같은 면역을 씀.",
		Scalable = false,
		Unit = "",
		Color = "#b7a4d6",
	},

	--=== 청의 검사 (조건부 획득, 2026-10-25) ===--
	{
		Id = "Concentration",
		Name = "집중력",
		Kind = "Resource",
		Description = "- 최대 1스택. `도발`로 얻음.\n"
			.. "- 몇몇 스킬을 다른 기술로 바꿈.\n"
			.. "  - `검집 타격` → `집중 베기`, `발도술의 절정` → `공간의 이해`\n"
			.. "- 얻고 2턴이 지나면 사라짐.",
		Scalable = true,
		Unit = "",
		Color = "#5aa8ff",
	},

	--=== 히든 보스 칼리스토 (2026-10-31) — 아군에게 걸리는 것 · 칼리스토 버프. "방어력 N% 감소"는 [받는 피해량] +N% 로 셈 ===--
	{
		Id = "Seongwi",
		Name = "성위",
		Kind = "Debuff",
		Description = "- 특수 화상(칼리스토).\n"
			.. "- 1스택당 방어력 1% 감소([받는 피해량] +1%). 최대 15스택.\n"
			.. "- 15스택이 되면 [성위]가 사라지고 [뭇별]을 얻음.",
		Scalable = false,
		Unit = "",
		Color = "#8fb4ff",
	},
	{
		Id = "Mutbyeol",
		Name = "뭇별",
		Kind = "Debuff",
		Description = "- 특수 화상(칼리스토).\n"
			.. "- 방어력 20% 감소([받는 피해량] +20%), 공격력 10% 감소([가하는 피해량] −10%).\n"
			.. "- 얻고 5턴 뒤 사라짐. 다시 얻으면 5턴부터.",
		Scalable = false,
		Unit = "",
		Color = "#c9d6ff",
	},
	{
		Id = "Gochal",
		Name = "고찰",
		Kind = "Debuff",
		Description = "- 특수 도발(칼리스토).\n"
			.. "- 방어력 20% 감소([받는 피해량] +20%).\n"
			.. "- 턴이 끝날 때마다 [화상] 1을 얻음.\n"
			.. "- `심베라즈마`를 쓰면 사라짐.",
		Scalable = false,
		Unit = "",
		Color = "#e0c38a",
	},
	{
		Id = "Symberasma",
		Name = "심베라즈마",
		Kind = "Debuff",
		Description = "- 칼리스토가 멱살을 잡고 찍어 던졌음.\n"
			.. "- 방어력 20% 감소([받는 피해량] +20%). 3턴.",
		Scalable = false,
		Unit = "",
		Color = "#d98a6a",
	},
	{
		Id = "BladeScar",
		Name = "칼춤 상처",
		Kind = "Debuff",
		Description = "- `아스트로 세시`에 [성위]를 지닌 채 맞았음.\n"
			.. "- 방어력 15% 감소([받는 피해량] +15%). 3턴.",
		Scalable = false,
		Unit = "",
		Color = "#b07cff",
	},
	{
		Id = "UrsaMinor",
		Name = "작은 곰 자리",
		Kind = "Buff",
		Description = "- 칼리스토 체력이 50% 미만이면 얻음(1페이즈).\n"
			.. "- `아스트로 세시`를 쓸 수 있음.\n"
			.. "- `미크리 아르크토스 하라시`가 [화상] 5를 더 부여.",
		Scalable = false,
		Unit = "",
		Color = "#7fe3d0",
	},
	-- 칼리스토 2페이즈 성위 품은 자
	{
		Id = "StarDubhe",
		Name = "두베",
		Kind = "Debuff",
		Description = "- 칼리스토가 부여함.\n"
			.. "- 1스택당 방어력 2% 감소([받는 피해량] +2%). 최대 20스택.",
		Scalable = false,
		Unit = "",
		Color = "#9ab0d8",
	},
	{
		Id = "StarAlkaid",
		Name = "알카이드",
		Kind = "Debuff",
		Description = "- 특수 화상(칼리스토). 최대 15스택.\n"
			.. "- 턴 종료 시 (알카이드 스택 × 3)만큼 피해.\n"
			.. "  - 해당 효과로 사망할 수 없음.",
		Scalable = false,
		Unit = "",
		Color = "#ff8a5c",
	},
	{
		Id = "StarMizar",
		Name = "미자르",
		Kind = "Debuff",
		Description = "- 특수 도발(칼리스토).\n"
			.. "- 그 턴에 `알코르`를 처치하지 못하면 다음 턴 [알카이드] 1.\n"
			.. "- `알코르`가 쓰러지면 사라짐.",
		Scalable = false,
		Unit = "",
		Color = "#d6a0ff",
	},
	{
		Id = "StarSeven",
		Name = "성위 - 칠성",
		Kind = "Resource",
		Description = "- 특수 충전(칼리스토). 최대 7스택.\n"
			.. "- [칠성군]이 켜진 동안 북두칠성의 일곱 별이 하나씩 줌.\n"
			.. "  - `알리오스`·`메그레즈`·`페크다`·`메라크`를 쓰거나, [두베]·[알카이드]·[미자르]를 처음 걸 때.\n"
			.. "  - 별마다 `북두칠성`을 쓰기 전까지 한 번만.\n"
			.. "- 7스택이면 다음 턴 `북두칠성`([메갈리 아르크토스]). 쓰면 초기화.",
		Scalable = false,
		Unit = "",
		Color = "#ffe08a",
	},
	{
		Id = "StarBlink",
		Name = "성위 - 점멸",
		Kind = "Buff",
		Description = "- 칼리스토가 스킬을 써서 적중시키지 못하면 얻음([성위 품은 자]).\n"
			.. "- 아직 정해진 효과가 없음.",
		Scalable = false,
		Unit = "",
		Color = "#e8f0ff",
	},
	{
		Id = "StarGuard",
		Name = "별빛 가호",
		Kind = "Buff",
		Description = "- 혼자 싸울 때 칼리스토의 별자리 칸에 올라서면 얻음(체력 20% 회복과 함께).\n"
			.. "- 2턴 동안 받는 피해 30% 감소.",
		Scalable = false,
		Unit = "",
		Color = "#bfe3ff",
	},

	--=== 플로리스트 (2026-11-29) ===--
	{
		Id = "Pollen",
		Name = "꽃가루",
		Kind = "Debuff",
		Description = "- 최대 1스택, 3턴 지속. 다시 걸면 3턴으로 갱신.\n"
			.. "- 자연 속성 스킬에 [받는 피해량] +20%, 불 속성 스킬에 +70%.\n"
			.. "- 불 속성 스킬에 맞으면 사라지고 [화상] 3을 얻음.\n"
			.. "  - 스킬 한 번에 한 번만 사라짐(다단히트의 모든 타격이 +70%를 받음).\n"
			.. "  - 화상·출혈 같은 지속 피해는 스킬이 아니라 꽃가루를 지우지 않음.",
		Scalable = false,
		Unit = "",
		Color = "#f2c94c",
	},
	{
		Id = "Flos",
		Name = "flos",
		Kind = "Resource",
		Description = "- 14종(Daphne · Ficus · Iris · Maackia · Lythrum · Morella · Cocculus · Thymus · Ribes · Abelia · Phedimus · Felicia · Ochana · Lychnis)이 하나의 상태에 합쳐짐. 스택 = 가진 종류 수(최대 14).\n"
			.. "- 0스택이 되어도 사라지지 않음.\n"
			.. "- 종마다 다른 버프가 있음. 14종을 모두 가지면 `Flos - Floresco`가 열림.\n"
			.. "- `Flos - Floresco` 뒤 0으로 돌아가면 버프가 전부 꺼짐.",
		Scalable = false,
		Unit = "",
		Color = "#ff8fb8",
	},
	{
		Id = "Bloom",
		Name = "만개",
		Kind = "Buff",
		Description = "- 최대 1스택. 턴이 지나도 사라지지 않음.\n"
			.. "- 매 턴 가지지 않은 [flos]를 무작위로 하나 얻음.\n"
			.. "- `Flos - Floresco`를 쓴 뒤 [flos]를 하나 더 얻음.\n"
			.. "- 꽃가루가 있고 [화상] 7 이상인 대상을 맞히면 [flos]를 하나 더 얻음.",
		Scalable = false,
		Unit = "",
		Color = "#ff9ec7",
	},

	--=== 퍼펫티어 (2026-11-29) ===--
	{
		Id = "Puppeteer",
		Name = "퍼펫티어",
		Kind = "Buff",
		Description = "- 최대 1스택. [마리오네트]가 하나라도 실에 묶여 있는 동안 퍼펫티어가 가짐.\n"
			.. "- 전투당 1회 [행동 불가]의 효과를 받지 않음.\n"
			.. "- 공격 대상이 되지 않음(적의 단일 지정에서 빠짐). 그러나 광역·예고 칸 공격은 맞음.\n"
			.. "- 있는 동안 `호흡` 옆에 `풀기`가 생긴다 — [마리오네트]를 모두 해제함(스택은 유지).\n"
			.. "- [마리오네트]와 [가하는 피해량]·[명중률] 증가 버프를 나눔(대상이 늘 때마다 절반씩).",
		Scalable = false,
		Unit = "",
		Color = "#d8c9a6",
	},
	{
		Id = "Thread",
		Name = "실",
		Kind = "Buff",
		Description = "- 최대 2스택. `모조`를 쓸 때 얻음.\n"
			.. "- 스택당 [마리오네트]로 지정할 수 있는 대상 +1(총 2명까지). 더 지정할 대상이 없으면 스킬 기본 피해량 +1씩.\n"
			.. "- 스택당 파티 전체의 [가하는 피해량]·방어력 +10%.\n"
			.. "  - 퍼펫티어 자신의 방어력 증가는 「성사」로 신앙심(+1%p당 +1)이 됨.",
		Scalable = false,
		Unit = "",
		Color = "#e8e0d0",
	},
	{
		Id = "Mastery",
		Name = "숙달",
		Kind = "Buff",
		Description = "- 최대 1스택. [마리오네트]가 3개인 아군이 있으면 얻음.\n"
			.. "- 그 수가 늘 때마다 아래 숙달 목록에 이름이 오름. 효과는 없음.",
		Scalable = false,
		Unit = "",
		Color = "#c9b8e8",
	},
	{
		Id = "Marionette",
		Name = "마리오네트",
		Kind = "Debuff",
		Description = "- 최대 3스택. 퍼펫티어의 `배우 선택`으로 붙음. 풀려도 스택은 남음(전투가 끝나면 사라짐).\n"
			.. "- 대상이 스킬을 쓸 때마다 +1, 체력을 다 써서 되돌아올 때 +1.\n"
			.. "- 붙어 있는 동안 [실에 묶임] — 움직일 수 없음. 최대 체력 −50%.\n"
			.. "- 체력이 다하면 죽는 대신 붙기 전 체력으로 돌아가고, 퍼펫티어가 최대 체력의 20% 피해를 입고, 기존 위치로 돌아감(전투당 3회).\n"
			.. "- 3스택이 되면 `모조`가 열림.",
		Scalable = false,
		Unit = "",
		Color = "#b9a3d6",
	},
	{
		Id = "Strung",
		Name = "실에 묶임",
		Kind = "Debuff",
		Description = "- [마리오네트]가 풀릴 때까지 움직일 수 없음(퍼펫티어 자신이 마리오네트이면 없음).\n"
			.. "- 최대 체력이 50% 줄어 있음.",
		Scalable = false,
		Unit = "",
		Color = "#a89cc0",
	},
	{
		Id = "Homing",
		Name = "유도",
		Kind = "Neutral",
		Description = "- 유닛 자리를 옮겨도 범위가 따라감",
		Scalable = false,
		Unit = "",
		Color = "#f0c75e",
	},
}

local byId: { [string]: Keyword } = {}
local byName: { [string]: Keyword } = {}
for _, keyword in LIST do
	-- 설명은 줄마다 '-' 로 시작한다(빠뜨린 줄은 여기서 붙인다)
	local lines = keyword.Description:split("\n")
	for i, line in lines do
		if line ~= "" and not line:match("^%s*%- ") then
			lines[i] = "- " .. line
		end
	end
	keyword.Description = table.concat(lines, "\n")
	byId[keyword.Id] = keyword
	byName[keyword.Name] = keyword
end

function Keywords.All(): { Keyword }
	return LIST
end

function Keywords.Get(id: string): Keyword?
	return byId[id]
end

-- 글에 적힌 이름으로 찾는다. `[가하는 피해량 증가]`의 속 내용이 그대로 들어온다.
function Keywords.ByName(name: string): Keyword?
	return byName[name]
end

--[[
	글에서 `[낱말]`을 전부 뽑는다. 사전에 없는 낱말도 그대로 돌려준다 — 무엇이
	빠졌는지 알아야 사전에 채워 넣을 수 있기 때문이다.
]]
function Keywords.Mentioned(text: string): { string }
	local found: { string } = {}
	local seen: { [string]: boolean } = {}
	for name in text:gmatch("%[([^%]]+)%]") do
		if not seen[name] then
			seen[name] = true
			table.insert(found, name)
		end
	end
	return found
end

return Keywords
