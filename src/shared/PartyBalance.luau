--!strict
--[[
	PartyBalance — 파티 전투 역할군·직업 고정 스탯·예시 프리셋 (자료만). 2026-11-08.
	사양: 파티전투_사양.md. 규칙 코드는 PartyDefinitions.luau.
	2026-12-20 사용자: "코스트 한계는 일단 없애자." → 직업 코스트 표와 그 근거 글을 뺐다. 직업끼리의 힘은 `python tools/class_sweep.py`(4인 715조합)로 재서 맞춘다.

	파티 전투의 순서(행 y=1→3, 같은 행에선 x=6 뒤열 → x=1 앞열)와 행 공격(자기 행의 적만)이 배치의 핵심이다.
	  - 디버프·버프를 건 유닛은 뒤 순서 유닛보다 먼저 행동해야 이득 → 뒤열(x 큼)·윗행(y 작음)에 둔다.
]]

export type PresetUnit = { ClassId: string, X: number, Y: number, Cards: { { CardId: string, Level: number } } }
export type Preset = { Name: string, Note: string?, Units: { PresetUnit } }

local PartyBalance = {}

-- 직업 Id → 역할군(한국어 한 낱말). 편성할 수 있는 직업 목록이기도 하다(PartyDefinitions.Validate)
PartyBalance.ROLES = {
	Attuner = "딜러",
	AzureBlade = "딜러",
	Berserker = "딜러",
	WallPilgrim = "디버퍼",
	Alchemist = "딜러",
	Musician = "지원",
	Duelist = "탱커",
	Quasar = "탱커",
	Pulsar = "탱커",
	WallMason = "지원",
	WallBreaker = "딜러",
	Florist = "디버퍼",
	Puppeteer = "소환사",
	Protagonist = "주인공",
} :: { [string]: string }

--[[
	직업 고정 스탯(2026-12-18 사용자: "유닛별로 스탯을 고정시켜두고, 아이템같은거로 스탯을 늘릴 수 있게"). 레벨·스탯 포인트는 없다.
	직업마다 합 30, 여섯 스탯 모두 1 이상(2026-12-19 사용자: "합 30. 스탯이 전체적으로 찍혀있긴 해야됨").
	주력 스탯(그 직업의 피해가 타는 스탯)은 10 이상 — 무기 스탯 제한이 전설까지 1~9 다(ItemDefinitions).
]]
PartyBalance.STATS = {
	Musician = { Strength = 1, Intellect = 11, Agility = 3, Vitality = 5, Luck = 7, Faith = 3 },
	Duelist = { Strength = 6, Intellect = 1, Agility = 11, Vitality = 5, Luck = 5, Faith = 2 },
	Quasar = { Strength = 10, Intellect = 2, Agility = 2, Vitality = 12, Luck = 3, Faith = 1 },
	Pulsar = { Strength = 2, Intellect = 10, Agility = 3, Vitality = 12, Luck = 1, Faith = 2 },
	WallPilgrim = { Strength = 10, Intellect = 1, Agility = 2, Vitality = 5, Luck = 2, Faith = 10 },
	WallMason = { Strength = 10, Intellect = 1, Agility = 1, Vitality = 8, Luck = 2, Faith = 8 },
	WallBreaker = { Strength = 14, Intellect = 1, Agility = 2, Vitality = 6, Luck = 2, Faith = 5 },
	Alchemist = { Strength = 1, Intellect = 13, Agility = 2, Vitality = 5, Luck = 7, Faith = 2 },
	Berserker = { Strength = 16, Intellect = 1, Agility = 5, Vitality = 3, Luck = 4, Faith = 1 },
	Attuner = { Strength = 1, Intellect = 3, Agility = 2, Vitality = 3, Luck = 5, Faith = 16 },
	AzureBlade = { Strength = 8, Intellect = 1, Agility = 12, Vitality = 3, Luck = 5, Faith = 1 },
	Florist = { Strength = 1, Intellect = 13, Agility = 2, Vitality = 5, Luck = 2, Faith = 7 },
	Puppeteer = { Strength = 1, Intellect = 3, Agility = 10, Vitality = 10, Luck = 5, Faith = 1 },
	Protagonist = { Strength = 10, Intellect = 2, Agility = 5, Vitality = 6, Luck = 5, Faith = 2 },
} :: { [string]: { [string]: number } }

-- 예시 프리셋 3개(지울 수 없음). Cards 는 AbilityCardDefinitions 의 실제 Id·최대 레벨 안(2026-11-08 lune 으로 검사).
PartyBalance.EXAMPLES = {
	{
		Name = "디버프 폭딜",
		Note = "월 필그림 · 연금술사 · 청의 검사 · 주인공. 주인공은 x=3, y=2 에 서서 평타를 보탠다. 셋 다 가운데 행(y=2)에 한 줄로 세운다. 순서는 x=6 필그림(광신·낙인·파상풍을 먼저 건다) → x=5 연금술사(병 투척으로 지속 피해) → x=4 청의 검사(진 발도술이 행 전체에 들어간다). 앞 유닛이 건 디버프를 뒤 유닛이 바로 받는 것이 이 편성의 전부다. 방패가 없어 적이 y=2 를 노리면 위험하다. 유도 3개: 적이 y=2 에 없을 때 위 행(y=1)을 먼저 보고 없으면 아래 행(y=3)을 보니, 필그림·연금술사·청의 검사에 하나씩 붙여 셋이 같은 행을 함께 겨누게 한다(가운데 행이라 위·아래 어디든 닿는다).",
		Units = {
			{
				ClassId = "Protagonist",
				X = 3,
				Y = 2,
				Cards = {},
			},
			{
				ClassId = "WallPilgrim",
				X = 6,
				Y = 2,
				Cards = {
					{ CardId = "WallPilgrim_E_Stigmata", Level = 2 },
					{ CardId = "WallPilgrim_R_Brand", Level = 3 },
					{ CardId = "WallPilgrim_C_FirstNail", Level = 2 },
					{ CardId = "WallPilgrim_C_Whetted", Level = 3 },
					{ CardId = "WallPilgrim_C_Cleave", Level = 2 },
				},
			},
			{
				ClassId = "Alchemist",
				X = 5,
				Y = 2,
				Cards = {
					{ CardId = "Alchemist_R_Napalm", Level = 3 },
					{ CardId = "Alchemist_R_Accelerant", Level = 3 },
					{ CardId = "Alchemist_R_Chain", Level = 3 },
					{ CardId = "Alchemist_R_Distill", Level = 2 },
					{ CardId = "Alchemist_C_Splash", Level = 3 },
				},
			},
			{
				ClassId = "AzureBlade",
				X = 4,
				Y = 2,
				Cards = {
					{ CardId = "AzureBlade_E_Biased", Level = 1 },
					{ CardId = "AzureBlade_R_SwordWind", Level = 3 },
					{ CardId = "AzureBlade_R_AllOut", Level = 3 },
					{ CardId = "AzureBlade_C_Through", Level = 3 },
					{ CardId = "AzureBlade_C_Point", Level = 3 },
					{ CardId = "AzureBlade_C_Wanderer", Level = 2 },
				},
			},
		},
	},
	{
		Name = "도발 받이",
		Note = "음악가 · 퀘이사 · 펄서 · 주인공. 앞열(x=1)의 펄서(도발 3·반사)와 퀘이사가 추적 공격을 받아 내고, 윗행(y=1) 뒤열 x=6 음악가가 가장 먼저 행동해 브릴란테를 이어질 유닛에 건다. 주인공(x=5, y=2)은 평타로 딜을 보탠다. 아랫행 y=3 은 일부러 비워 둔다.",
		Units = {
			{
				ClassId = "Protagonist",
				X = 5,
				Y = 2,
				Cards = {},
			},
			{
				ClassId = "Musician",
				X = 6,
				Y = 1,
				Cards = {
					{ CardId = "Musician_E_Accompanist", Level = 2 },
					{ CardId = "Musician_R_Sustain", Level = 2 },
					{ CardId = "Musician_R_Tutti", Level = 2 },
					{ CardId = "Musician_C_Prelude", Level = 3 },
					{ CardId = "Musician_C_Refrain", Level = 3 },
					{ CardId = "Musician_C_Eighth", Level = 2 },
				},
			},
			{
				ClassId = "Quasar",
				X = 1,
				Y = 1,
				Cards = {
					-- 2026-12-22 새 카드: 맞아서 붕괴를 키우는 받이 — 덩치·대신 짊어지기로 공격을 끌고, 포획으로 때린 적을 붙잡고,
					-- 광륜 보호막으로 버티다 사건의 지평선(받은 피해를 붕괴 기본 피해에, 상한 125%)으로 받아친다
					{ CardId = "Quasar_E_EventHorizon", Level = 1 },
					{ CardId = "Quasar_R_ShoulderIt", Level = 2 },
					{ CardId = "Quasar_R_ChargeGuard", Level = 2 },
					{ CardId = "Quasar_C_Bulk", Level = 3 },
					{ CardId = "Quasar_C_Halo", Level = 3 },
				},
			},
			{
				ClassId = "Pulsar",
				X = 1,
				Y = 2,
				Cards = {
					{ CardId = "Pulsar_R_Beacon", Level = 3 },
					{ CardId = "Pulsar_R_Shroud", Level = 2 },
					{ CardId = "Pulsar_R_Induction", Level = 2 },
					{ CardId = "Pulsar_C_ReflectUp", Level = 3 },
					{ CardId = "Pulsar_C_Magnetize", Level = 2 },
					{ CardId = "Pulsar_C_Attraction", Level = 3 },
				},
			},
		},
	},
	{
		Name = "조율자 중심",
		Note = "조율자 · 전쟁광 · 펄서 · 주인공. 주인공은 x=4, y=2 로 조율자 알카이드의 같은 행 보너스를 함께 받는다. 셋 모두 가운데 행(y=2)에 세워 조율자 알카이드(같은 행·열 아군 가하는 피해 +20%)를 전원이 받는다. 순서는 x=6 조율자(미자르 +20%·보호막, 두베 전체 보호막, '지키기 위한 별'로 스킬을 쓸 때마다 전원 회복) → x=3 전쟁광(끝없는 전쟁·여세 몰아·종막의 메아리로 난무를 잇고, 피 냄새·물어뜯기로 출혈 다리, 깎인 체력은 조율자가 메움) → x=1 펄서(도발 3으로 받아 내고 감극을 건다). 조율자 딜은 줄이고 회복·보호를 키운 대신 전쟁광의 유리대포를 살리는 구조다. 유도 3개: 적이 y=2 에 없을 때 위 행(y=1)을 먼저 보고 없으면 아래 행(y=3)을 보니, 조율자 하나·전쟁광 둘(천지개벽·올려치기가 칸 단위라 맞는 행이 중요)에 준다. 펄서는 맞는 쪽이므로 유도를 받지 않는다. y=1·y=3 은 일부러 비워 놓았다(조율자의 열 보너스는 안 쓴다).",
		Units = {
			{
				ClassId = "Protagonist",
				X = 4,
				Y = 2,
				Cards = {},
			},
			{
				ClassId = "Attuner",
				X = 6,
				Y = 2,
				Cards = {
					{ CardId = "Attuner_E_GuardStar", Level = 2 },
					{ CardId = "Attuner_R_Binary", Level = 3 },
					{ CardId = "Attuner_R_Polaris", Level = 3 },
					{ CardId = "Attuner_R_Mirage", Level = 3 },
					{ CardId = "Attuner_C_Roof", Level = 3 },
					{ CardId = "Attuner_C_Cluster", Level = 3 },
				},
			},
			{
				ClassId = "Berserker",
				X = 3,
				Y = 2,
				Cards = {
					{ CardId = "Berserker_E_Undying", Level = 1 },
					{ CardId = "Berserker_R_Wrath", Level = 2 },
					{ CardId = "Berserker_R_ScentOfBlood", Level = 3 },
					{ CardId = "Berserker_R_Sweep", Level = 3 },
					{ CardId = "Berserker_C_Bite", Level = 3 },
					{ CardId = "Berserker_C_Boiling", Level = 3 },
				},
			},
			{
				ClassId = "Pulsar",
				X = 1,
				Y = 2,
				Cards = {
					{ CardId = "Pulsar_R_Beacon", Level = 3 },
					{ CardId = "Pulsar_R_Shroud", Level = 2 },
					{ CardId = "Pulsar_R_Induction", Level = 2 },
					{ CardId = "Pulsar_C_ReflectUp", Level = 3 },
					{ CardId = "Pulsar_C_Magnetize", Level = 2 },
					{ CardId = "Pulsar_C_Attraction", Level = 3 },
				},
			},
		},
	},
} :: { Preset }

return PartyBalance
