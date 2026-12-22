--!strict
--[[
	QuasarCards — 퀘이사(Quasar) 능력 카드 34종.

	출처: `유저 아이디어(직업).md` — 아군이 맞을 것을 대신 받고 한 번에 되돌려주는 딜탱.
	효과 코드: `CardEffects/Quasar.luau` (2026-12-21 리워크 — 회사/퀘이사_리워크_사양.md). 글의 `{n}` 순서 = 코드의 `c.V(n)` 번호.

	수치 앵커 (2026-12-21 리워크)
	  [질량] 최대 1000. 1당 가하는 피해 +0.1% / 받는 피해 −0.025%. 옛 카드의 질량 양·문턱은 ×50.
	  [끌림] 적에게 3턴, 턴 종료 시 한 칸 끌려옴, [중력]을 가진 쪽에게 받는 피해 +15% (옛 적 [중력]을 이어받음)
	  `붕괴` 차징 1~3턴 / `특이점` 단계 = [질량] 구간(600·900) / `낙하` = [질량]·[중력] 전부 소모
	  패시브 초대질량 = [끌림] 공격자에게 ([질량] ÷ 100)% 확률로 받는 피해 −([질량] ÷ 50)%

	--------------------------------------------------------------------------
	덱 빌딩 축 네 가지

	  Anchor    **보유량**. [질량]을 벌고, 갖고 있는 것 자체로 값을 낸다.
	  Charge    **시간**. `붕괴`를 오래 당겨 [끌림]으로 끌어모은다.
	  Overload  **방출**. `특이점` 한 방에 전부 몰아넣는다.
	  Taunt     **대신 맞기**. 아군의 피해를 자기 앞으로 돌린다.

	축끼리 수치를 더하지 않습니다. **자원이 한 방향으로 흐릅니다**:
	  Taunt가 피격을 끌어오면   → Anchor가 그것을 [질량]으로 바꾼다.
	  Anchor가 600·900을 넘기면 → Overload의 단계가 달라진다.
	  Charge가 적을 끌어모으면  → Overload의 넓은 범위가 비로소 의미가 생긴다.
	  `낙하`가 전부 태우면      → 다시 빈손이 되어 Taunt·Charge로 되돌아간다.

	그래서 버티며 조금씩 모아도, 차징으로 판을 짜고 한 방을 노려도 각각 굴러갑니다.
]]

local AbilityCardDefinitions = require(script.Parent.Parent.AbilityCardDefinitions)

type Card = AbilityCardDefinitions.AbilityCard

local CLASS_ID = "Quasar"

local cards: { Card } = {
	--=== 필수 (4) ===--
	{
		Id = "Quasar_E_FierceLight",
		Art = "광속붕괴",
		Name = "거센 빛",
		Description = "- [질량] 획득량 −50%.\n- [질량] 상한: ~~{1000}~~ → {1300}.",
		Levels = { { 1000, 1000 }, { 1300, 1500 } },
		Excludes = { "Quasar_E_LightspeedCollapse" },
		Grade = "Essential",
		ClassId = CLASS_ID,
		Tags = { "Anchor" },
	},
	{
		Id = "Quasar_E_BlackHole",
		Art = "블랙홀",
		Name = "블랙홀",
		Description = "- `초대질량`: ~~[끌림]·확률 조건~~ → 늘 발동.\n  - [받는 피해량] 감소: ~~([질량] ÷ 50)%~~ → {25}%.\n  - {5}% 확률로 피해 무효.",
		Levels = { { 25, 30 }, { 5, 8 } },
		Grade = "Essential",
		ClassId = CLASS_ID,
		Tags = { "Taunt", "Anchor" },
	},
	{
		Id = "Quasar_E_EventHorizon",
		Art = "블랙홀",
		Name = "사건의 지평선",
		Description = "- `붕괴` 차징 중 [받는 피해량] −{50}%.\n- `붕괴` 차징 중 받은 피해 1당 [질량] +1.",
		Levels = { { 50, 60 } },
		Grade = "Essential",
		ClassId = CLASS_ID,
		Tags = { "Taunt", "Charge" },
	},
	{
		Id = "Quasar_E_LightspeedCollapse",
		Art = "광속붕괴",
		Name = "광속 붕괴",
		Description = "- `특이점`: ~~[질량]에 따른 단계~~ → 늘 {3}단계.\n- `특이점` 사용 시 [질량]을 모두 소모함.\n  - 이후 {2}턴 동안 [질량]을 얻지 못함.",
		Levels = { { 3, 3 }, { 2, 1 } },
		Excludes = { "Quasar_E_FierceLight" },
		Grade = "Essential",
		ClassId = CLASS_ID,
		Tags = { "Overload" },
	},

	--=== 희귀 (10) ===--
	{
		Id = "Quasar_R_ChargeGuard",
		Art = "Quasar_R_ChargeGuard",
		Name = "차징 방호",
		Description = "- `붕괴` 차징 중 [받는 피해량] −{30}%.",
		Levels = { { 30, 33, 36, 40, 44, 48 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Charge", "Taunt" },
	},
	{
		Id = "Quasar_R_ShoulderIt",
		MaxLevel = 3,
		Art = "Quasar_R_ShoulderIt",
		Name = "대신 짊어지기",
		Description = "- 아군 대신 피격 시 [질량] +{100}.",
		Levels = { { 100, 150, 200 } },
		Party = true,
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Taunt", "Anchor" },
	},
	{
		Id = "Quasar_R_TidalForce",
		MaxLevel = 2,
		Art = "Quasar_R_TidalForce",
		Name = "조석력",
		Description = "- 턴 종료 시 [끌림]이 있는 적이 {1}칸 더 끌려옴.",
		Levels = { { 1, 2 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Charge" },
	},
	{
		Id = "Quasar_R_Accretion",
		MaxLevel = 3,
		Art = "Quasar_R_Accretion",
		Name = "강착",
		Description = "- 턴 시작 시 인접한 적 하나당 [질량] +{50}.",
		Levels = { { 50, 100, 150 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Anchor", "Taunt" },
	},
	{
		Id = "Quasar_R_Compression",
		Art = "Quasar_R_Compression",
		Name = "압축",
		Description = "- `특이점`으로 처치 시 `특이점` 재사용 대기가 끝남.\n  - [질량] +{150}.",
		Levels = { { 150, 200, 250, 300, 350, 400 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Overload", "Anchor" },
	},
	{
		Id = "Quasar_R_Jet",
		MaxLevel = 2,
		Art = "Quasar_R_Jet",
		Name = "제트",
		Description = "- `특이점` {3}단계 적중 시 [끌림] 부여({2}턴).",
		Levels = { { 3, 3 }, { 2, 3 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Overload", "Charge" },
	},
	{
		Id = "Quasar_R_Redshift",
		Art = "Quasar_R_Redshift",
		Name = "적색편이",
		Description = "- [끌림]이 있는 적에게 피격 시 [받는 피해량] −{15}%.",
		Levels = { { 15, 17, 19, 21, 23, 25 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Charge", "Taunt" },
	},
	{
		Id = "Quasar_R_HighDensity",
		Art = "Quasar_R_HighDensity",
		Name = "고밀도",
		Description = "- [질량] {750} 이상일 때 [받는 피해량] −{12}%.",
		Levels = { { 750, 750, 700, 700, 650, 600 }, { 12, 13, 14, 15, 16, 18 } },
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Anchor" },
	},
	{
		Id = "Quasar_R_Recoil",
		Art = "Quasar_R_Recoil",
		Name = "반발",
		Description = "- 아군 대신 피격 시 다음 공격 스킬 피해량 +{25}%.",
		Levels = { { 25, 28, 31, 34, 37, 40 } },
		Party = true,
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Taunt", "Overload" },
	},
	{
		Id = "Quasar_R_Overcharge",
		MaxLevel = 1,
		Art = "Quasar_R_Overcharge",
		Name = "과충전",
		-- 사다리 없음: c.V(1) = 글의 첫 {숫자}(질량). "3턴"은 코드 상수라 괄호 없이 둔다.
		Description = "- `붕괴`를 3턴 차징 후 사용 시 [질량] +{150}.",
		Grade = "Rare",
		ClassId = CLASS_ID,
		Tags = { "Charge", "Overload" },
	},

	--=== 일반 (20) ===--
	{
		Id = "Quasar_C_FastCharge",
		Art = "Quasar_C_FastCharge",
		Name = "가속 차징",
		Description = "- `붕괴` 차징 중 피격 시 {30}% 확률로 차징 +1턴(턴당 1회).",
		Levels = { { 30, 35, 40, 45, 50, 58 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Charge" },
	},
	{
		Id = "Quasar_C_GravityCrush",
		Art = "블랙홀",
		Name = "중력 압착",
		Description = "- [끌림]이 있는 적에게 공격 적중 시 {25}% 확률로 발동.\n  - 그 적을 1칸 더 끌어오고 고정 피해 10.",
		Levels = { { 25, 30, 35, 40, 45, 52 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Charge", "Overload" },
	},
	{
		Id = "Quasar_C_SeedMass",
		MaxLevel = 4,
		Art = "블랙홀",
		Name = "씨앗 질량",
		Description = "- 전투 시작 시 [질량] +{150}.",
		Levels = { { 150, 200, 250, 300 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Anchor" },
	},
	{
		Id = "Quasar_C_Absorb",
		MaxLevel = 2,
		Art = "블랙홀",
		Name = "흡수",
		Description = "- 피격 시 [질량] +{50}.",
		Levels = { { 50, 100 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Anchor", "Taunt" },
	},
	{
		Id = "Quasar_C_Emit",
		MaxLevel = 2,
		Art = "Quasar_C_Emit",
		Name = "방출",
		Description = "- 공격 적중 시 [질량] +{50}(스킬당 1회).",
		Levels = { { 50, 100 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Anchor", "Overload" },
	},
	{
		Id = "Quasar_C_Bulk",
		Art = "블랙홀",
		Name = "덩치",
		Description = "- 인접한 적이 자신을 노릴 확률 +{20}%.",
		Levels = { { 20, 24, 28, 32, 36, 40 } },
		Party = true,
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Taunt" },
	},
	{
		Id = "Quasar_C_FeedMass",
		MaxLevel = 3,
		Art = "블랙홀",
		Name = "포식 질량",
		Description = "- 처치 시 [질량] +{150}.",
		Levels = { { 150, 200, 250 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Anchor", "Overload" },
	},
	{
		Id = "Quasar_C_Planted",
		MaxLevel = 2,
		Art = "Quasar_C_Planted",
		Name = "고정",
		Description = "- `붕괴` 차징 중 [받는 피해량] −{10}%.\n- `붕괴` 차징 중 턴 시작 시 [질량] +{50}.",
		Levels = { { 10, 15 }, { 50, 100 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Charge", "Anchor" },
	},
	{
		Id = "Quasar_C_Halo",
		Art = "Quasar_C_Halo",
		Name = "광륜",
		Description = "- 턴 시작 시 [질량] 250마다 [보호막] +{2}.",
		Levels = { { 2, 2.5, 3, 3.5, 4, 5 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Taunt" },
	},
	{
		Id = "Quasar_C_Cooling",
		MaxLevel = 4,
		Art = "Quasar_C_Cooling",
		Name = "냉각",
		Description = "- [질량] {750} 이상일 때 `특이점` 사용 시 재사용 대기 −{1}턴.",
		Levels = { { 750, 700, 650, 600 }, { 1, 1, 1, 1 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Overload", "Anchor" },
	},
	{
		Id = "Quasar_C_Shockwave",
		Art = "광속붕괴",
		Name = "충격파",
		-- 3단계 특이점은 적 진영 전체를 맞혀 '맞지 않은 둘레 적'이 없다 → 문턱을 2단계로(2026-12-22)
		Description = "- `특이점` {2}단계 이상일 때, 맞은 적 주변 {1}칸의 다른 적에게 피해 {10}.",
		Levels = { { 2, 2, 2, 2, 2, 2 }, { 1, 1, 1, 1, 1, 1 }, { 10, 14, 18, 22, 26, 30 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Overload" },
	},
	{
		Id = "Quasar_C_TidalSwing",
		MaxLevel = 3,
		Art = "Quasar_C_TidalSwing",
		Name = "조수 간만",
		Description = "- `붕괴`를 3턴 차징 전에 사용 시 차징 {1}턴당 [질량] +{100}.",
		Levels = { { 1, 1, 1 }, { 100, 150, 200 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Charge", "Anchor" },
	},
	{
		Id = "Quasar_C_FallPractice",
		MaxLevel = 4,
		Art = "Quasar_C_FallPractice",
		Name = "낙하 연습",
		Description = "- `낙하`로 처치 시 [질량] +{100}.",
		Levels = { { 100, 150, 200, 250 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Anchor" },
	},
	{
		Id = "Quasar_C_Hull",
		Art = "Quasar_C_Hull",
		Name = "외피",
		Description = "- 전투 시작 시 [보호막] +(최대 체력의 {5}%).",
		Levels = { { 5, 6, 7, 8, 9, 10 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Taunt" },
	},
	{
		Id = "Quasar_C_Tow",
		MaxLevel = 2,
		Art = "Quasar_C_Tow",
		Name = "견인",
		Description = "- `붕괴` 차징 시작 시 적 전체를 {1}칸 끌어옴.",
		Levels = { { 1, 2 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Charge" },
	},
	{
		Id = "Quasar_C_Stagger",
		Art = "Quasar_C_Stagger",
		Name = "휘청임",
		Description = "- `특이점` 적중 시 그 적은 {1}턴 동안 [가하는 피해량] −{20}%.",
		Levels = { { 1, 1, 1, 1, 2, 2 }, { 20, 22, 24, 26, 28, 30 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Overload", "Charge" },
	},
	{
		Id = "Quasar_C_RestMass",
		MaxLevel = 2,
		Art = "블랙홀",
		Name = "정지 질량",
		Description = "- 이동하지 않은 턴: 턴 종료 시 [질량] +{50}.",
		Levels = { { 50, 100 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Anchor", "Charge" },
	},
	{
		Id = "Quasar_C_MirrorFace",
		Art = "Quasar_C_MirrorFace",
		Name = "반사면",
		Description = "- `초대질량` 발동 시 줄인 피해의 {10}%를 공격자에게 돌려줌.",
		Levels = { { 10, 15, 20, 25, 30, 40 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Taunt", "Overload" },
	},
	{
		Id = "Quasar_C_Hold",
		MaxLevel = 2,
		Art = "블랙홀",
		Name = "붙잡기",
		Description = "- [끌림] 지속 +{1}턴.",
		Levels = { { 1, 2 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Charge" },
	},
	{
		Id = "Quasar_C_Afterglow",
		MaxLevel = 3,
		Art = "Quasar_C_Afterglow",
		Name = "여운",
		Description = "- `낙하` 사용 시 소모한 [질량] {50}당 체력 {1} 회복.",
		Levels = { { 50, 50, 50 }, { 1, 2, 3 } },
		Grade = "Common",
		ClassId = CLASS_ID,
		Tags = { "Anchor", "Taunt" },
	},
}

return {
	ClassId = CLASS_ID,
	Cards = cards,
}
