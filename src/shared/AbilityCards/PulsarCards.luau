--!strict
--[[
	PulsarCards — 펄서(Pulsar) 능력 카드 34종.

	출처: `유저 아이디어(직업).md` — 필드를 깔고 **적이 자신을 치게 만들어** 대가를 받아내는 섭딜.

	수치 앵커
	  자기장 = 3턴, 받는 피해 −25%, 피격 시 공격자에게 [감극] + 반격(공명을 쓰지 않는 수렴 첫 발 10)
	  감극   = 2턴, 최대 3중첩, 중첩 1당 받는 피해 +15%
	  공명   = 최대 3스택, 스택 1당 가하는 피해 +20%. 수렴이 전부 써서 그 수만큼 쏘고 1당 피해 +15%
	  수렴 10 / 15 / 25(3스택이면 합 50 × 1.45)
	  패시브 중성자 = 도발 3 유지

	--------------------------------------------------------------------------
	덱 빌딩 축 네 가지

	  Ward    **필드**. [자기장]을 두르고 맞아 가며 반격한다.
	  Chain   **전이**. [감극]을 쌓고 옮겨 적 쪽 방어를 무너뜨린다.
	  Volley  **연사**. 한 턴에 2스킬을 몇 번 이어 쓰느냐로 화력을 낸다.
	  Aegis   **지원**. 아군에게 버프와 보호를 돌린다.

	축끼리 수치를 더하지 않습니다. **한쪽이 조건을 만들고 다른 쪽이 지불합니다**:
	  Ward가 반격으로 맞받으면      → Chain이 그 자리에서 [감극]을 얻는다.
	  Chain이 3중첩을 채우면      → Volley의 발마다 그 적에게 붙는 값이 열린다.
	  Volley가 [공명]을 쌓으면    → Ward의 사거리와 유지가 달라진다(임계 자속).
	  Aegis가 아군을 지키면       → 중성자로 표적이 자신에게 몰려 Ward가 돌아간다.

	그래서 맞아 가며 반격만 해도, 연사에 다 몰아도, 아군을 살리는 쪽으로 가도 굴러갑니다.
]]

local AbilityCardDefinitions = require(script.Parent.Parent.AbilityCardDefinitions)

type Card = AbilityCardDefinitions.AbilityCard

local CLASS_ID = "Pulsar"

local cards: { Card } = {
	--=== 필수 (4) ===--
	{
		Id = "Pulsar_E_ImperfectLight",
		Art = "Pulsar_E_ImperfectLight",
		Name = "불완전한 빛",
		Description = "- 2스킬이 [공명]과 무관하게 늘 [공명] {3}을 소모한 것처럼 나감.\n- 2스킬 사용 시 피해량 +{15}%(최대 {5}번).\n- 2스킬 사용 시 자신의 명중률 −{10}%(영구).",
		Levels = { { 3, 3 }, { 15, 20 }, { 5, 5 }, { 10, 8 } },
		Grade = "Essential",
		ClassId = CLASS_ID,
		Tags = { "Volley" },
	},
	{
		Id = "Pulsar_E_NuclearPasta",
		Art = "Pulsar_E_NuclearPasta",
		Name = "핵파스타",
		Description = "- 1스킬의 [자기장] 지속: ~~3턴~~ → {2}턴.\n- [자기장]의 반격 피해 +{100}%.\n- [감극] 스택당 수치 ×{2}.",
		Levels = { { 2, 2 }, { 100, 150 }, { 2, 2 } },
		Excludes = { "Pulsar_E_Geostationary" },
		Grade = "Essential",
		ClassId = CLASS_ID,
		Tags = { "Ward", "Chain" },
	},
	{
		Id = "Pulsar_E_DimSupernova",
		Art = "Pulsar_E_DimSupernova",
		Name = "열화된 초신성",
		Description = "- 3스킬의 명중률 감소: {40}%.\n- 3스킬의 [화상] 부여량 +{3}.\n- 3스킬 사용 시 아군 전체에게 [가하는 피해량] +{15}% 버프({2}턴).",
		Levels = { { 40, 50 }, { 3, 5 }, { 15, 20 }, { 2, 2 } },
		Grade = "Essential",
		ClassId = CLASS_ID,
		Tags = { "Aegis" },
	},
	{
		Id = "Pulsar_E_Geostationary",
		Art = "Pulsar_E_Geostationary",
		Name = "정지 궤도",
		Description = "- 1스킬의 [자기장]: ~~자신에게 걸림~~ → 무작위 아군 하나에게 부여됨.\n  - 그 아군 피격 시 자신이 대신 반격함.\n  - 반격 피해 ×{2}.\n- 1스킬 재사용 대기 {3}턴.",
		Levels = { { 2, 2.5 }, { 3, 3 } },
		Excludes = { "Pulsar_E_NuclearPasta" },
		Party = true,
		Grade = "Essential",
		ClassId = CLASS_ID,
		Tags = { "Aegis", "Ward" },
	},

	--=== 희귀 (10) ===--
	{
		Id = "Pulsar_R_CriticalFlux",
		MaxLevel = 3,
		Art = "Pulsar_R_CriticalFlux",
		Name = "임계 자속",
		Description = "- [자기장] 중 [공명] 상한 +{1}.\n- [자기장] 중 [공명]이 상한일 때 [자기장] 지속 +{1}턴.",
		Levels = { { 1, 2, 2 }, { 1, 1, 2 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Ward", "Volley" },
	},
	{
		Id = "Pulsar_R_Lock",
		MaxLevel = 2,
		Art = "Pulsar_R_Lock",
		Name = "고정 극",
		Description = "- 3스킬 적중 시 그 적은 {2}턴 동안 [감극]을 잃지 않음.",
		Levels = { { 2, 3 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Chain", "Aegis" },
	},
	{
		Id = "Pulsar_R_Induction",
		MaxLevel = 2,
		Art = "Pulsar_R_Induction",
		Name = "유도",
		Description = "- [자기장] 중 2스킬의 첫 번째 공격: [감극] +{1}스택.",
		Levels = { { 1, 2 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Ward", "Chain" },
	},
	{
		Id = "Pulsar_R_Arc",
		Art = "Pulsar_R_Arc",
		Name = "방전",
		Description = "- [자기장]의 반격 피해가 인접한 적에게 {50}%로 퍼짐.",
		Levels = { { 50, 55, 60, 65, 70, 80 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Chain" },
	},
	{
		Id = "Pulsar_R_Flywheel",
		MaxLevel = 2,
		Art = "Pulsar_R_Flywheel",
		Name = "플라이휠",
		Description = "- `수렴` 사용 시 [공명] {1}스택이 남음.",
		Levels = { { 1, 2 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Volley" },
	},
	{
		Id = "Pulsar_R_Beacon",
		Art = "Pulsar_R_Beacon",
		Name = "등대 증폭",
		Description = "- 별들의 등대 버프: ~~+{20}%~~ → +{28}%.\n- 별들의 등대 지속 +{1}턴.",
		Levels = { { 20, 20, 20, 20, 20, 20 }, { 28, 30, 32, 34, 36, 40 }, { 1, 1, 1, 1, 2, 2 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Aegis" },
	},
	{
		Id = "Pulsar_R_Recharge",
		MaxLevel = 2,
		Art = "Pulsar_R_Recharge",
		Name = "재충전",
		Description = "- [자기장] 종료 시 재사용 대기 −{1}턴.",
		Levels = { { 1, 2 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Ward" },
	},
	{
		Id = "Pulsar_R_QteMastery",
		Art = "Pulsar_R_QteMastery",
		Name = "정밀 조율",
		Description = "- [감극]이 있는 적에게 `수렴` 피해량 +{15}%.",
		Levels = { { 15, 18, 21, 24, 27, 30 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Volley", "Chain" },
	},
	{
		Id = "Pulsar_R_Grounding",
		Art = "Pulsar_R_Grounding",
		Name = "접지",
		Description = "- [감극] {3}스택인 적에게 [가하는 피해량] +{20}%.",
		Levels = { { 3, 3, 3, 3, 3, 3 }, { 20, 23, 26, 29, 32, 35 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Chain" },
	},
	{
		Id = "Pulsar_R_Shroud",
		MaxLevel = 2,
		Art = "Pulsar_R_Shroud",
		Name = "차폐",
		Description = "- [자기장] 중 [받는 피해량] −{12}%.\n- `가드` 없이 피격 시 [자기장] 지속 −{1}턴.",
		Levels = { { 12, 18 }, { 1, 0 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Ward", "Aegis" },
	},

	--=== 일반 (20) ===--
	{
		Id = "Pulsar_C_ReflectUp",
		Art = "Pulsar_C_ReflectUp",
		Name = "반사 강화",
		Description = "- [자기장]의 반격 피해 +{4}.",
		Levels = { { 4, 5, 6, 7, 8, 10 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Ward" },
	},
	{
		Id = "Pulsar_C_DepolarDamage",
		Art = "Pulsar_C_DepolarDamage",
		Name = "감극 활용",
		Description = "- [감극] 3스택인 적 적중 시 [감극]을 모두 터뜨려 고정 피해: 터뜨린 스택 ×{6}.",
		Levels = { { 6, 7, 8, 9, 10, 12 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Chain" },
	},
	{
		Id = "Pulsar_C_Spin",
		MaxLevel = 4,
		Art = "Pulsar_C_Spin",
		Name = "회전",
		Description = "- [자기장] 중 턴당 스테미나 회복 +{3}.",
		Levels = { { 3, 4, 5, 6 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Ward" },
	},
	{
		Id = "Pulsar_C_Orbit",
		Art = "Pulsar_C_Orbit",
		Name = "궤도",
		Description = "- 2스킬 사용 다음 턴: 스킬 스테미나 소모 −{20}%.",
		Levels = { { 20, 24, 28, 32, 36, 40 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Volley" },
	},
	{
		Id = "Pulsar_C_Afterglow",
		Art = "Pulsar_C_Afterglow",
		Name = "잔광",
		Description = "- 3스킬이 추가로 {6} 피해를 입힘.",
		Levels = { { 6, 8, 10, 12, 14, 16 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Aegis", "Chain" },
	},
	{
		Id = "Pulsar_C_Attraction",
		Art = "Pulsar_C_Attraction",
		Name = "인력",
		Description = "- [자기장] 중 피격 시 {35}% 확률로 공격한 적에게 [감극] +1.",
		Levels = { { 35, 41, 47, 53, 59, 67 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Ward", "Aegis" },
	},
	{
		Id = "Pulsar_C_Magnetize",
		MaxLevel = 3,
		Art = "Pulsar_C_Magnetize",
		Name = "자화",
		Description = "- 전투 시작 시 [자기장] {2}턴.",
		Levels = { { 2, 3, 4 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Ward" },
	},
	{
		Id = "Pulsar_C_Backflow",
		MaxLevel = 2,
		Art = "Pulsar_C_Backflow",
		Name = "역류",
		Description = "- [자기장] 반격으로 처치 시 [공명] +{1}스택.",
		Levels = { { 1, 2 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Chain", "Volley" },
	},
	{
		Id = "Pulsar_C_Residue",
		MaxLevel = 2,
		Art = "Pulsar_C_Residue",
		Name = "잔류",
		Description = "- [감극] 지속 +{1}턴.",
		Levels = { { 1, 2 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Chain" },
	},
	{
		Id = "Pulsar_C_Focused",
		Art = "Pulsar_C_Focused",
		Name = "집속",
		Description = "- 2스킬 피해량 +{10}%.",
		Levels = { { 10, 12, 14, 16, 18, 20 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Volley" },
	},
	{
		Id = "Pulsar_C_GuardLight",
		Art = "Pulsar_C_GuardLight",
		Name = "수호광",
		Description = "- 전투당 1회, 체력 50% 미만일 때 [보호막] +(최대 체력의 {15}%).",
		Levels = { { 15, 18, 21, 24, 27, 31 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Aegis" },
	},
	{
		Id = "Pulsar_C_StaticField",
		Art = "Pulsar_C_StaticField",
		Name = "정지장",
		Description = "- 이동하지 않은 턴: [자기장]의 반격 피해 +{50}%.",
		Levels = { { 50, 55, 60, 65, 70, 80 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Ward" },
	},
	{
		Id = "Pulsar_C_Afterimage",
		Art = "Pulsar_C_Afterimage",
		Name = "잔상",
		Description = "- `섬광` 사용 시 [보호막] +{6}.\n  - [자기장] 중이면 두 배.",
		Levels = { { 6, 7, 8, 9, 10, 12 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Aegis", "Chain" },
	},
	{
		Id = "Pulsar_C_RecoilControl",
		Art = "Pulsar_C_RecoilControl",
		Name = "반동 제어",
		Description = "- 2스킬 {3}번 사용마다 다음 턴 [받는 피해량] −{12}%.",
		Levels = { { 3, 3, 3, 3, 2, 2 }, { 12, 14, 16, 18, 20, 22 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Volley", "Ward" },
	},
	{
		Id = "Pulsar_C_Relay",
		Art = "Pulsar_C_Relay",
		Name = "중계",
		Description = "- [감극]이 걸린 적 처치 시 남은 스택의 {50}%가 가장 가까운 적에게 옮겨짐.",
		Levels = { { 50, 60, 70, 80, 90, 100 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Chain" },
	},
	{
		Id = "Pulsar_C_LightUp",
		Art = "Pulsar_C_LightUp",
		Name = "점등",
		Description = "- 별들의 등대가 아군에게 [보호막] +{6} 추가 부여.",
		Levels = { { 6, 8, 10, 12, 14, 16 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Aegis" },
	},
	{
		Id = "Pulsar_C_Coil",
		Art = "Pulsar_C_Coil",
		Name = "코일",
		Description = "- [공명] {1}스택당 2스킬의 [가하는 피해량] +{4}%(최대 +{12}%).",
		Levels = { { 1, 1, 1, 1, 1, 1 }, { 4, 5, 6, 7, 8, 10 }, { 12, 15, 18, 21, 24, 30 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Volley" },
	},
	{
		Id = "Pulsar_C_Discharge",
		Art = "Pulsar_C_Discharge",
		Name = "방출 조율",
		Description = "- [자기장] 종료 시 주변 {1}칸의 적에게 `수렴` 첫 번째 공격의 {100}% 피해.",
		Levels = { { 1, 1, 1, 1, 1, 1 }, { 100, 110, 120, 130, 140, 160 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Ward", "Chain" },
	},
	{
		Id = "Pulsar_C_FixedAim",
		Art = "Pulsar_C_FixedAim",
		Name = "수렴 강화",
		Description = "- `수렴`이 [공명] 3을 소모하지 않아도 {15}% 확률로 첫 번째 공격에 [감극] +2.",
		Levels = { { 15, 20, 25, 30, 35, 40 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Volley", "Aegis" },
	},
	{
		Id = "Pulsar_C_Trailing",
		Art = "Pulsar_C_Trailing",
		Name = "여광",
		Description = "- [자기장] 종료 후 다음 턴까지 [받는 피해량] 감소의 {50}%가 남음.",
		Levels = { { 50, 55, 60, 65, 70, 80 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Ward" },
	},
}

return {
	ClassId = CLASS_ID,
	Cards = cards,
}
