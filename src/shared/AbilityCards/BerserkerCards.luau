--!strict
--[[
	BerserkerCards — 전쟁광(옛 광전사, Id Berserker 그대로) 능력 카드 34종.

	기본 정체성: [질서](`탈류`·`헤베스`·`에스토카다`) ↔ [폭동](`내려찍기`·`올려치기`·`천지개벽`), 4번 `종막 - 참살`.
	2026-12-22 글을 새 스킬로 옮김(분쇄→내려찍기, 종베기→천지개벽). 효과 코드는 CardEffects/Berserker, 사양은 회사/전쟁광_사양.md.

	이 직업의 핵심은 **체력이 곧 자원**이라는 것입니다.
	따라서 카드도 "체력을 얼마나, 어떻게 태울지"를 고르게 만듭니다.

	수치 기준은 `AbilityCardDefinitions` 위쪽 주석을 따릅니다. [분노] 최대 8스택을 앵커로 삼았습니다.

	--------------------------------------------------------------------------
	덱 빌딩 축 네 가지

	  Rage    **축적**. [분노]를 모아 한 번에 태운다.
	  Frenzy  **횟수**. 추가 행동·다중 타격으로 한 턴에 더 많이 때린다.
	  Blood   **지불**. 체력을 내주고 화력과 흡혈을 산다.
	  Brink   **구간**. 체력이 낮을 때만 열리는 값을 쓴다.

	축끼리 수치를 더하지 않습니다. **한 축의 대가가 다른 축의 조건이 됩니다**:
	  Blood가 체력을 깎으면      → Brink의 저체력 구간이 열린다.
	  Rage가 스택을 태우면       → Frenzy가 그 순간에 한 번 더 휘두르게 한다.
	  Frenzy가 처치를 만들면     → Blood와 Rage가 처치에서 자원을 회수한다.
	  Brink가 벼랑에 서면        → Blood의 지불이 싸진다(고통 감내).

	그래서 자해 없이 [분노]만 모아도, 체력을 태워 벼랑에서 굴러도, 처치를 연쇄해
	턴을 늘려도 각각 다른 덱이 됩니다.

	필수 조합이 만드는 방향
	  피의 대가 + 벼랑 끝 → 극단 폭딜 (죽기 직전이 가장 강합니다)
	  흡혈귀 + 광란       → 지속 전투형 (때리며 회복합니다)
	  불사 + 아무거나     → 생존 폭딜
]]

local AbilityCardDefinitions = require(script.Parent.Parent.AbilityCardDefinitions)

type Card = AbilityCardDefinitions.AbilityCard

local CLASS_ID = "Berserker"

local cards: { Card } = {
	--=== 필수 (4) ===--
	{
		Id = "Berserker_E_BloodPrice",
		Art = "광전사가_광광",
		Name = "피의 대가",
		Description = "- `천지개벽`: 적 1명당 체력 소모 ~~{5}~~ → 10.\n- 사용 전 바친 체력 {2}당 기본 피해 +{3}.\n  - 바칠 양 {10}~{30}, 체력 {1}이 돼도 다 받음.",
		Levels = { { 5, 5 }, { 2, 1 }, { 3, 3 }, { 10, 5 }, { 30, 40 }, { 1, 1 } },
		Excludes = { "Berserker_E_Vampire" },
		Grade = "Essential",
		ClassId = CLASS_ID,
		Tags = { "Blood" },
	},
	{
		Id = "Berserker_E_Brink",
		Art = "Berserker_E_Brink",
		Name = "벼랑 끝",
		Description = "- [받는 회복량] −{35}%.\n- 자신의 [받는 피해량]이 {25}%를 넘을 수 없음.\n- ~~모든 [받는 피해량] 감소~~ → 그 {2}배만큼 [가하는 피해량] 증가.",
		-- 2026-10-04 리워크: 1.5배·2배 → 2배·3배
		Levels = { { 35, 50 }, { 25, 50 }, { 2, 3 } },
		Grade = "Essential",
		ClassId = CLASS_ID,
		Tags = { "Brink" },
	},
	{
		Id = "Berserker_E_Vampire",
		Art = "광전사가_광광",
		Name = "흡혈",
		Description = "- 최대 체력 +{10}%.\n- 가한 피해량의 {25}%만큼 체력을 회복함.\n- 대신 [분노]를 얻을 수 없음.",
		Levels = { { 10, 20 }, { 25, 35 } },
		Excludes = { "Berserker_E_BloodPrice" },
		Grade = "Essential",
		ClassId = CLASS_ID,
		Tags = { "Blood", "Frenzy" },
	},
	{
		Id = "Berserker_E_Undying",
		Art = "Berserker_E_Undying",
		Name = "불굴",
		Description = "- 전투당 1회, 피격으로 체력 {1} 이하가 될 때 체력 {1}로 버팀.\n  - 다음 턴부터 [가하는 피해량] +잃은 체력 비율.",
		-- 2026-10-04 리워크: 고정 30%·최대 체력 10당 3% → 잃은 체력 비율(사용자)
		Levels = { { 1, 10 }, { 1, 10 } },
		Grade = "Essential",
		ClassId = CLASS_ID,
		Tags = { "Brink", "Rage" },
	},

	--=== 희귀 (10) ===--
	{
		Id = "Berserker_R_Frenzy",
		MaxLevel = 1,
		Art = "Berserker_R_Frenzy",
		Name = "광란",
		Description = "- 처치 시 무작위 적을 한 번 더 벰.\n  - 기본 피해 {30}, [출혈] +{2}, 턴당 {3}회.",
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Frenzy" },
	},
	{
		Id = "Berserker_R_Wrath",
		MaxLevel = 2,
		Art = "Berserker_R_Wrath",
		Name = "격노",
		Description = "- 피격 시 얻는 [분노] +{1}.",
		Levels = { { 1, 2 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Rage" },
	},
	{
		Id = "Berserker_R_ScentOfBlood",
		Art = "광전사가_광광",
		Name = "처형",
		Description = "- 체력이 절반 이하인 적에게 [가하는 피해량] +{20}%.",
		Levels = { { 20, 30, 40, 50, 60, 70 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Blood" },
	},
	{
		Id = "Berserker_R_Reckless",
		MaxLevel = 4,
		Art = "Berserker_R_Reckless",
		Name = "무모",
		Description = "- 전열(1~2열)에 서 있으면 [받는 피해량] +{20}%, [가하는 피해량] +{20}%.",
		Levels = { { 20, 30, 40, 50 }, { 20, 30, 40, 50 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Brink", "Rage" },
	},
	{
		Id = "Berserker_R_SecondWind",
		Art = "Berserker_R_SecondWind",
		Name = "재기",
		Description = "- 전투당 1회, 체력 {25}% 이하일 때 최대 체력의 {25}%만큼 회복함.\n  - 불굴보다 먼저 발동함.",
		Levels = { { 25, 25, 25, 25, 25, 25 }, { 25, 28, 31, 34, 37, 40 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Brink" },
	},
	{
		Id = "Berserker_R_Sweep",
		Art = "Berserker_R_Sweep",
		Name = "휩쓸기",
		Description = "- [분노] 최대일 때 `내려찍기`가 주 대상 둘레 3 x 3으로 번짐.\n  - 번진 적에게는 주 대상 최종 피해량의 {50}%.",
		Levels = { { 50, 60, 70, 80, 90, 100 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Rage", "Frenzy" },
	},
	{
		Id = "Berserker_R_PainTolerance",
		Art = "Berserker_R_PainTolerance",
		Name = "견딤",
		Description = "- 체력 {25}% 이하일 때 [받는 피해량] −{30}%.",
		Levels = { { 25, 27, 29, 31, 33, 35 }, { 30, 32, 34, 36, 38, 40 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Blood", "Brink" },
	},
	{
		Id = "Berserker_R_Momentum",
		MaxLevel = 5,
		Art = "Berserker_R_Momentum",
		Name = "가속",
		Description = "- 공격 스킬을 쓰는 턴이 이어질 때마다 스테미나 소모 −{10}%.\n  - `가드`·`호흡` 사용 시 초기화됨.",
		Levels = { { 10, 15, 20, 25, 30 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Frenzy" },
	},
	{
		Id = "Berserker_R_Scars",
		Art = "Berserker_R_Scars",
		Name = "상흔",
		Description = "- 잃은 체력 {10}%마다 [받는 피해량] −{4}%.\n  - 최대 −{40}%.",
		Levels = { { 10, 9, 8, 7, 6, 5 }, { 4, 4, 5, 5, 6, 6 }, { 40, 40, 40, 40, 40, 40 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Brink", "Blood" },
	},
	{
		Id = "Berserker_R_Roar",
		MaxLevel = 1,
		Art = "Berserker_R_Roar",
		Name = "히스테릭",
		Description = "- [가하는 피해량] +([받는 피해량] 증가량).",
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Rage" },
	},

	--=== 일반 (20) ===--
	{
		Id = "Berserker_C_Ember",
		MaxLevel = 3,
		Art = "Berserker_C_Ember",
		Name = "불씨",
		Description = "- 전투 시작 시 [분노] +{1}.",
		Levels = { { 1, 2, 3 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Rage" },
	},
	{
		Id = "Berserker_C_Bite",
		Art = "광전사가_광광",
		Name = "물어뜯기",
		Description = "- 공격 적중 시 [출혈] +{1}.",
		Levels = { { 1, 2, 3, 4, 5, 6 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Blood" },
	},
	{
		Id = "Berserker_C_Ram",
		Art = "Berserker_C_Ram",
		Name = "들이받기",
		Description = "- [출혈] {8} 이상인 적에게 공격 적중 시 [분노] +1.\n  - 턴당 1회.",
		Levels = { { 8, 7, 6, 5, 4, 3 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Frenzy" },
	},
	{
		Id = "Berserker_C_Grudge",
		MaxLevel = 5,
		Art = "Berserker_C_Grudge",
		Name = "앙심",
		Description = "- 이전 턴에 자신을 공격한 적에게 [가하는 피해량] +{12}%.",
		Levels = { { 12, 14, 16, 18, 20 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Rage" },
	},
	{
		Id = "Berserker_C_ThickBlood",
		Art = "광전사가_광광",
		Name = "짙은 피",
		Description = "- 자해로 인한 체력 소모 −{20}%.",
		Levels = { { 20, 22, 24, 26, 28, 30 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Blood" },
	},
	{
		Id = "Berserker_C_Trance",
		Art = "Berserker_C_Trance",
		Name = "무아",
		Description = "- 체력 {30}% 미만일 때 디버프 효과 −{25}%(특수 상태이상 제외).\n  - 곱해서 계산됨.",
		Levels = { { 30, 30, 30, 30, 30, 30 }, { 25, 30, 35, 40, 45, 50 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Brink" },
	},
	{
		Id = "Berserker_C_Swing",
		Art = "Berserker_C_Swing",
		Name = "휘두르기",
		Description = "- `천지개벽`의 피해량 +{15}%.",
		Levels = { { 15, 18, 21, 24, 27, 30 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Frenzy" },
	},
	{
		Id = "Berserker_C_Boiling",
		Art = "Berserker_C_Boiling",
		Name = "끓어오름",
		Description = "- [분노]가 최대치가 되면 체력을 {6} 회복함(턴당 1회).",
		Levels = { { 6, 7, 8, 9, 10, 12 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Rage" },
	},
	{
		Id = "Berserker_C_Devour",
		Art = "광전사가_광광",
		Name = "포식",
		Description = "- 처치 시 최대 체력의 {5}%를 회복함.",
		Levels = { { 5, 6, 7, 8, 9, 10 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Blood", "Frenzy" },
	},
	{
		Id = "Berserker_C_Numb",
		MaxLevel = 1,
		Art = "Berserker_C_Numb",
		Name = "무감각",
		Description = "- 피격 시 `가드`를 쓰지 않았으면 [받는 피해량] −{15}%.",
		Levels = { { 15 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Rage", "Brink" },
	},
	{
		Id = "Berserker_C_Headbutt",
		Art = "Berserker_C_Headbutt",
		Name = "박치기",
		Description = "- `내려찍기` 적중 시 {15}% 확률로 적을 {1}턴 기절시킴.",
		Levels = { { 15, 20, 25, 30, 35, 40 }, { 1, 1, 1, 1, 1, 1 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Frenzy" },
	},
	{
		Id = "Berserker_C_RageFuel",
		MaxLevel = 1,
		Art = "Berserker_C_RageFuel",
		Name = "화풀이",
		Description = "- 스킬 사용 시 [분노] −{1}.\n- 대신 `다혈질`로 얻는 [분노] +{1}.",
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Blood", "Rage" },
	},
	{
		Id = "Berserker_C_DeathWish",
		MaxLevel = 3,
		Art = "Berserker_C_DeathWish",
		Name = "집중",
		Description = "- 체력 절반 이하일 때 처치 시 모든 스킬의 재사용 대기 −1턴.\n  - [분노] +{1}.",
		Levels = { { 1, 2, 3 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Brink" },
	},
	{
		Id = "Berserker_C_UnstoppingArm",
		MaxLevel = 1,
		Art = "Berserker_C_UnstoppingArm",
		Name = "자랑",
		Description = "- 스킬 사용 시 같은 행·열에 다른 아군이 있으면 자해 피해 {1}을 입음.\n  - 이 피해로 사망하지 않고, `불굴`·`재기`도 발동하지 않음.",
		Party = true,
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Frenzy", "Rage" },
	},
	{
		Id = "Berserker_C_BloodPact",
		MaxLevel = 1,
		Art = "광전사가_광광",
		Name = "피의 맹약",
		Description = "- 최대 체력 −{20}%(영구).\n- 대신 [분노] 최대치 +{5}.",
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Blood", "Rage" },
	},
	{
		Id = "Berserker_C_Stubborn",
		MaxLevel = 3,
		Art = "Berserker_C_Stubborn",
		Name = "고집",
		Description = "- 전투당 {1}회, 피격 시 체력이 30% 미만이 되면 [분노] +{2}.",
		Levels = { { 1, 2, 3 }, { 2, 2, 3 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Brink" },
	},
	{
		Id = "Berserker_C_Overkill",
		Art = "Berserker_C_Overkill",
		Name = "과잉 살상",
		Description = "- 처치 시 남은 피해의 {20}%가 다음 공격에 더해짐.",
		Levels = { { 20, 30, 40, 50, 60, 70 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Frenzy" },
	},
	{
		Id = "Berserker_C_Callus",
		MaxLevel = 4,
		Art = "Berserker_C_Callus",
		Name = "굳은살",
		Description = "- 같은 적에게 연속으로 피격 시 이번 전투 동안 그 적에게서 [받는 피해량] −{10}%.\n  - 스택되지 않음.",
		Levels = { { 10, 15, 20, 25 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Brink" },
	},
	{
		Id = "Berserker_C_BloodVessel",
		Art = "광전사가_광광",
		Name = "자존심",
		Description = "- 전투당 {1}회, 회복을 받으면 [분노] +{1}.",
		Levels = { { 1, 2, 3, 4, 5, 6 }, { 1, 1, 1, 1, 2, 2 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Blood", "Rage" },
	},
	{
		Id = "Berserker_C_NoRetreat",
		Art = "Berserker_C_NoRetreat",
		Name = "잠깐의 준비",
		Description = "- `가드` 사용 직후 [가하는 피해량] +{15}%.",
		Levels = { { 15, 17, 19, 21, 23, 25 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Rage", "Frenzy" },
	},
}

return {
	ClassId = CLASS_ID,
	Cards = cards,
}
