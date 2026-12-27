--!strict

-- 보스 정보 창(BattleHud:ShowBossInfo)에 보이는 부위의 행동 하나. Id 가 있으면 BattleSkills 의 스킬(이름·설명·피해·방어 규칙),
-- 없으면 공격이 아닌 기믹이라 Name·Description 을 여기 적는다. When = 언제 쓰나(턴 박자 — GridBattle 보스 예고와 맞출 것)
-- Phase = 이 페이즈부터 쓴다(정보 창이 "N페이즈 해금"으로 보여 준다)
export type BossMove = { Id: string?, Name: string?, When: string, Description: string?, Phase: number? }

-- 보스 부위 하나. 칸 여러 개를 한 유닛이 차지한다(부위파괴 — 부위마다 체력이 따로다)
export type BossPart = {
	Key: string,
	Name: string,
	Health: number,
	-- 적 진영 칸 {x, y}. 첫 칸이 대표 칸(스냅샷 X·Y)
	Cells: { { number } },
	-- 정보 창: 이 부위가 쓰는 것과 부쉈을 때 일어나는 일(GridBattle.bossPartBroken)
	Moves: { BossMove }?,
	Break: string?,
	-- 예고 범위·레이저 색(2026-10-03 사용자: 부위마다 색을 달리해 어디를 때리는지 나눠 보이게)
	Color: Color3?,
}

export type EnemyDefinition = {
	Id: string,
	Name: string,
	MaxHealth: number,
	Power: number,
	Color: Color3,
	MotionId: string,
	Behavior: "Strike" | "Guard" | "Focus" | "Boss",
	-- 있으면 보스다. 이 부위들이 적 진영을 나눠 차지하고, Core 가 쓰러지면 끝난다(GridBattle 보스 규칙)
	Parts: { BossPart }?,
	-- 정보 창 맨 위 보스 규칙(글머리 줄) — 2026-10-03 부터 패시브·기믹으로 나눠 적는다
	Rules: { string }?,
	-- 정보 창 [패시브]·[기믹] 칸: { 이름, 설명 } (2026-10-03 사용자: 액티브 / 패시브 / 기믹으로 나눠 읽기 편하게)
	Passives: { { Name: string, Description: string, Part: string?, Phase: number? } }?, -- Part = 부위 키(없으면 보스 전체)
	-- 속성 저항(0~1). 부위 유닛에 그대로 붙는다
	Resist: { [string]: number }?,
	Gimmicks: { { Name: string, Description: string, Part: string?, Phase: number? } }?,
	--[[
		사람 모양 적(2026-10-31 칼리스토). 클라이언트가 R6 몸(Combat/<MotionId>.luau)·전용 모션·무기로 그리고, 적 칸을 그대로 보이며
		칸을 옮겨 다닌다. Solo = 편성에 있으면 이것 하나만 세운다(보스).
	]]
	Humanoid: boolean?,
	Solo: boolean?,
	Boss: boolean?, -- 위 가운데 보스 체력바와 정보 창을 쓴다(부위·페이지 없는 보스 — 샌드웜). 체력 50% 에 2페이즈
	-- 2026-11-06 칼리스토 개선안 6절: 이 적에게만 [출혈] 비율(기본 BattleStatus 5%)·턴당 도트 총합 상한(최대 체력 비율, 출혈·화상·독 합산)
	BleedRatio: number?,
	DotCap: number?,
	-- 전투 페이즈(칼리스토). 페이즈마다 이름·체력·무기·행동·패시브. 번호가 빠진 페이즈는 건너뛴다(GridBattle callistoNextPage)
	Pages: { [number]: { Name: string, Health: number, Weapon: string, Moves: { BossMove }, Passives: { { Name: string, Description: string } }, Gimmick: string? } }?,
	-- 정보 창 [이야기] 칸
	Lore: { { Name: string, Description: string } }?,
	-- 그리는 크기(없으면 1)
	Scale: number?,
	--[[
		잡몹의 버릇(탑 슬라임 변종, 2026-12-18). 규칙은 GridBattle 이 읽는다.
		  Shield 시작 보호막(최대 체력 비율) · Anger 턴이 끝날 때마다 가하는 피해량 + · Poison / Burn 맞힐 때 거는 수치 · Frost 맞힌 아군의 가하는 피해량 -(2턴) ·
		  Mend 턴이 끝날 때 적 모두 회복(각자 최대 체력 비율, MendCap = 하나당 상한) · Split 쓰러지면 나뉘는 적 Id(둘) ·
		  Residue 쓰러지면 살아 있는 다른 적 하나(체력 비율 가장 높은 적, 같으면 앞 칸)에 [가하는 피해량] + 를 겹쳐 검
	]]
	Traits: { Shield: number?, Anger: number?, Poison: number?, Burn: number?, Frost: number?, Mend: number?, MendCap: number?, Split: string?, Residue: number?, Grow: { Into: string, Turns: number }?, Bones: number?, Rumble: number? }?,
	-- Traits.Bones = 샌드웜: 공격할 때마다 뼈를 이만큼 두 진영에 나눠 소환하고, 먹은 뼈로 [포식]을 쌓는다(GridBattle wormPlan·wormEndTurn)
	-- 심연에 잠식된 몸(2026-12-19): 슬라임 젤리가 덜 비치고 보라 네온 알맹이·금이 붙는다(Slime.Build)
	Eroded: boolean?,
	-- 차지하는 칸 { 가로, 세로 }(왕 슬라임 2×2). 없으면 한 칸. BattleGrid.PlaceBlock 으로 세우고 제 차례엔 들어가는 다른 자리로 옮긴다
	Block: { number }?,
	-- 이 적이 쓰는 스킬 Id(BattleSkills 의 몹 스킬). 없으면 슬라임 공격 둘(BattleSkills.EnemyList)
	Skills: { string }?,
	-- 세 턴에 한 번 돌아가며 쓰는 큰 공격 Id(카드 전투, 한 턴 앞서 예고 — GridBattle.BigPlan)
	Big: { string }?,
}

local CORE_CELLS = {}
for x = 3, 6 do
	for y = 1, 3 do
		table.insert(CORE_CELLS, { x, y })
	end
end

--[[
	적 정의. (2026-09-28 요청: "지금 있는 적들을 모두 없애고 슬라임 하나만 우선 만들어줘")
	예전 도자기 적 9종(척후병·수문장·가마술사 …)은 지웠다. 모양·모션은 클라이언트
	`Combat/Slime.luau`·`Shared/Combat/Motions/Slime.luau`, 공격은 `BattleSkills` 의 적 스킬.
]]
local definitions: { [string]: EnemyDefinition } = {
	-- 새 몹 셋(2026-12-20 몹_사양.md). 모양·모션은 MobRigs·Mob 이 생기기 전까지 슬라임 상자로 그린다
	Freshroom = {
		Id = "Freshroom",
		Name = "프레쉬룸",
		MaxHealth = 34,
		Power = 6,
		Color = Color3.fromRGB(158, 92, 76),
		MotionId = "Freshroom",
		Behavior = "Strike",
		Skills = { "HitAndRun" },
		Traits = { Grow = { Into = "Oldroom", Turns = 3 } },
		Passives = { { Name = "성장", Description = "3턴간 생존시 올드룸으로 성장함." } },
		Lore = { { Name = "이야기", Description = "숲의 나무에서 갓 태어난 사람 형태의 버섯. 말랑한 손으로 때리는 것밖에 하지 못하지만, 꽤 아프다." } },
	},
	Oldroom = {
		Id = "Oldroom",
		Name = "올드룸",
		MaxHealth = 110,
		Power = 10,
		Color = Color3.fromRGB(110, 78, 66),
		MotionId = "Oldroom",
		Behavior = "Strike",
		Skills = { "SporeSlam", "SporeSweep", "SporeCloud" },
		Lore = { { Name = "이야기", Description = "성장이 끝난 프레쉬룸. 포자 분사 공격을 할 수 있다." } },
	},
	VineWolf = {
		Id = "VineWolf",
		Name = "덩굴늑대",
		MaxHealth = 58,
		Power = 7,
		Color = Color3.fromRGB(98, 90, 78),
		MotionId = "VineWolf",
		Behavior = "Strike",
		Skills = { "VineWhip", "VineBite", "VineHowl" },
		Lore = { { Name = "이야기", Description = "온몸이 덩굴에 감겨 불편하게 움직이는 늑대. 덩굴과 입으로 싸운다." } },
	},
	FacelessFrog = {
		Id = "FacelessFrog",
		Name = "얼굴없는 개구리",
		MaxHealth = 64,
		Power = 7,
		Color = Color3.fromRGB(96, 108, 62),
		MotionId = "FacelessFrog",
		Behavior = "Strike",
		Skills = { "FrogPounce", "MudSpit", "MudPool" },
		Lore = { { Name = "이야기", Description = "두꺼비보다 큰 개구리. 얼굴이 진흙에 덮여있어 얼굴이 보이지 않는다." } },
	},
	Slime = {
		Id = "Slime",
		Name = "슬라임",
		MaxHealth = 44,
		Power = 6,
		Color = Color3.fromRGB(96, 214, 88),
		MotionId = "Slime",
		Behavior = "Strike",
	},
	SlimeHard = {
		Id = "SlimeHard",
		Name = "단단한 슬라임",
		MaxHealth = 40,
		Power = 6,
		Color = Color3.fromRGB(138, 150, 168),
		MotionId = "Slime",
		Behavior = "Guard",
		Traits = { Shield = 0.5 },
		Passives = { { Name = "굳은 껍질", Description = "등장시 최대 체력의 50% 만큼 보호막을 얻음." } },
	},
	SlimeAngry = {
		Id = "SlimeAngry",
		Name = "레이지드 슬라임",
		MaxHealth = 42,
		Power = 6,
		Color = Color3.fromRGB(214, 74, 60),
		MotionId = "Slime",
		Behavior = "Strike",
		Traits = { Anger = 0.35 },
		Passives = { { Name = "이유 모를 분노", Description = "턴이 끝날 때마다 [가하는 피해량] +35%." } },
	},
	SlimePoison = {
		Id = "SlimePoison",
		Name = "포이즌 슬라임",
		MaxHealth = 38,
		Power = 4,
		Color = Color3.fromRGB(150, 92, 196),
		MotionId = "Slime",
		Behavior = "Strike",
		Traits = { Poison = 5 },
		Passives = { { Name = "독 묻은 몸", Description = "공격 적중시 [독] 5 부여." } },
	},
	SlimeFire = {
		Id = "SlimeFire",
		Name = "파이어 슬라임",
		MaxHealth = 38,
		Power = 4,
		Color = Color3.fromRGB(240, 142, 48),
		MotionId = "Slime",
		Behavior = "Strike",
		Traits = { Burn = 5 },
		Passives = { { Name = "끓는 몸", Description = "공격 적중시 [화상] 5 부여." } },
	},
	SlimeHealer = {
		Id = "SlimeHealer",
		Name = "라이프 슬라임",
		MaxHealth = 34,
		Power = 3,
		Color = Color3.fromRGB(244, 168, 196),
		MotionId = "Slime",
		Behavior = "Focus",
		Traits = { Mend = 0.08 },
		Passives = { { Name = "나눠 주는 몸", Description = "턴 종료시 아군 전체에게 최대체력의 8% 만큼 회복시킴." } },
	},
	SlimeKing = {
		Id = "SlimeKing",
		Name = "킹 슬라임",
		MaxHealth = 9000,
		Power = 10,
		Color = Color3.fromRGB(228, 190, 70),
		MotionId = "Slime",
		Behavior = "Strike",
		Scale = 3,
		Big = { "KingCrush" },
		Block = { 2, 2 },
		Traits = { Split = "SlimeSmall" },
		Passives = { { Name = "갈라짐", Description = "사망시 슬라임 두마리 생성." } },
	},
	SlimeFrost = {
		Id = "SlimeFrost",
		Name = "프로스트 슬라임",
		MaxHealth = 42,
		Power = 5,
		Color = Color3.fromRGB(150, 208, 236),
		MotionId = "Slime",
		Behavior = "Strike",
		Traits = { Frost = 0.15 },
		Passives = { { Name = "얼어붙는 몸", Description = "공격 적중시 대상의 [가하는 피해량] −15%." } },
	},
	-- 지열지대에 갇힌 감정의 찌꺼기. 심연에 약간 잠식되어 쓰러지면 남은 적에게 옮겨붙는다
	SlimeAshen = {
		Id = "SlimeAshen",
		Name = "잠식된 파이어 슬라임",
		MaxHealth = 36,
		Power = 4,
		Color = Color3.fromRGB(74, 44, 46),
		MotionId = "Slime",
		Behavior = "Strike",
		Eroded = true,
		Traits = { Burn = 4, Residue = 0.2 },
		Passives = {
			{ Name = "끓는 몸", Description = "공격 적중시 [화상] 4 부여." },
			{ Name = "옮겨붙는 찌꺼기", Description = "사망시 영구적으로 랜덤한 아군이 [가하는 피해량] +20%." },
		},
	},
	SlimeClinker = {
		Id = "SlimeClinker",
		Name = "잠식된 단단한 슬라임",
		MaxHealth = 38,
		Power = 5,
		Color = Color3.fromRGB(58, 56, 66),
		MotionId = "Slime",
		Behavior = "Guard",
		Eroded = true,
		Traits = { Shield = 0.35, Residue = 0.2 },
		Passives = {
			{ Name = "굳은 껍질", Description = "등장시 최대 체력의 35% 만큼 보호막을 얻음." },
			{ Name = "옮겨붙는 찌꺼기", Description = "사망시 영구적으로 랜덤한 아군이 [가하는 피해량] +20%." },
		},
	},
	SlimeMourner = {
		Id = "SlimeMourner",
		Name = "잠식된 프로스트 슬라임",
		MaxHealth = 36,
		Power = 4,
		Color = Color3.fromRGB(60, 66, 92),
		MotionId = "Slime",
		Behavior = "Strike",
		Eroded = true,
		Traits = { Frost = 0.15, Residue = 0.2 },
		Passives = {
			{ Name = "얼어붙는 몸", Description = "공격 적중시 대상의 [가하는 피해량] −15%." },
			{ Name = "옮겨붙는 찌꺼기", Description = "사망시 영구적으로 랜덤한 아군이 [가하는 피해량] +20%." },
		},
	},
	-- 테마 보스(탑 7·14·…·49층). 진짜 보스가 정해질 때까지 쓰는 왕 슬라임 변종
	-- 체력(탑 밖): 2026-12-26 사용자 "샌드웜을 기준으로 다른 보스들 체력도 늘려줘 — 탑 순서가 난이도 순". 보호막까지 더한 몫이
	-- 9000 < 11000 < 샌드웜 19500 < 거스트(회복) < 그리디 32300 < 그로세(아군 피해 −20%) < 히드라. 디버그 6만이 맨 끝
	KingMoss = {
		Id = "KingMoss",
		Name = "엘더우드",
		MaxHealth = 11000,
		Power = 9,
		Color = Color3.fromRGB(92, 138, 70),
		MotionId = "Slime",
		Behavior = "Strike",
		Scale = 3,
		Big = { "KingCrush", "KingShare" },
		Block = { 2, 2 },
		Traits = { Poison = 4, Split = "SlimePoison" },
		Passives = { { Name = "독 묻은 몸", Description = "공격이 닿으면 [독] 4를 검." }, { Name = "갈라짐", Description = "쓰러지면 독 슬라임 둘로 나뉨." } },
	},
	KingSand = {
		Id = "KingSand",
		Name = "샌드웜(유체)",
		MaxHealth = 13000, -- 2026-12-26 사용자 20000 → 13000. 탑에서는 TowerDefinitions.BOSS_HEALTH 로 따로
		Power = 11,
		Color = Color3.fromRGB(222, 182, 118),
		MotionId = "SandWorm",
		Behavior = "Guard",
		Scale = 3,
		Block = { 4, 3 }, -- 2026-12-26 사용자: "3*4 크기" = 세 줄 × 앞뒤 네 칸(판이 세 줄뿐이라 이 방향으로만 들어간다)
		Skills = { "SandDevour", "SandBarrage" },
		Boss = true,
		Traits = { Shield = 0.5, Bones = 3, Rumble = 0.2 },
		Passives = {
			{ Name = "굳은 껍질", Description = "최대 체력 50%의 보호막을 두르고 나타남." },
			{ Name = "묻힌 뼈", Description = "공격할 때마다 뼈 3개를 양 진영의 무작위 빈칸에 나누어 소환함." },
			{
				Name = "포식",
				Description = "- 턴이 끝날 때 자기 진영에서 뼈가 있는 쪽으로 움직여 뼈를 먹음. 하나당 [포식] 1을 얻음. 최대 6.",
			},
			{ Name = "땅울림", Description = "- 턴이 끝날 때 [포식] 1마다 아군 모두에게 공격력 20%의 피해를 줌.\n- 피하거나 막을 수 없음. 그로기면 일어나지 않음." },
			{ Name = "굶주림", Description = "- 체력이 절반 이하면 [뼈 삼키기]와 [몰아치기]를 한 턴에 같이 씀.\n- 그 전에는 번갈아 씀. [포식]이 없으면 [뼈 삼키기]만 씀." },
		},
		Gimmicks = {
			{ Name = "뼈 부수기", Description = "- 아군 진영의 뼈는 그 칸에 서서 턴을 마치면 부서짐.\n- 샌드웜 진영의 뼈는 아군의 공격이 지나가면 부서짐." },
		},
	},
	KingBog = {
		Id = "KingBog",
		Name = "거스트 더 몬순",
		MaxHealth = 16000,
		Power = 10,
		Color = Color3.fromRGB(104, 96, 62),
		MotionId = "Slime",
		Behavior = "Focus",
		Scale = 3,
		Big = { "KingCrush" },
		Block = { 2, 2 },
		Traits = { Mend = 0.04, MendCap = 60, Poison = 3, Split = "SlimeHealer" },
		Passives = { { Name = "썩은 물", Description = "턴이 끝날 때 적 모두 최대 체력의 4%를 회복함. 하나당 최대 60." }, { Name = "독 묻은 몸", Description = "공격이 닿으면 [독] 3을 검." }, { Name = "갈라짐", Description = "쓰러지면 치유 슬라임 둘로 나뉨." } },
	},
	KingOre = {
		Id = "KingOre",
		Name = "그리디",
		MaxHealth = 19000,
		Power = 11,
		Color = Color3.fromRGB(120, 128, 150),
		MotionId = "Slime",
		Behavior = "Guard",
		Scale = 3,
		Big = { "KingCrush", "KingShare" },
		Block = { 2, 2 },
		Traits = { Shield = 0.7, Anger = 0.1, Split = "SlimeHard" },
		Passives = { { Name = "광석 껍질", Description = "최대 체력 70%의 보호막을 두르고 나타남." }, { Name = "분이 안 풀림", Description = "턴이 끝날 때마다 [가하는 피해량] +10%." }, { Name = "갈라짐", Description = "쓰러지면 단단한 슬라임 둘로 나뉨." } },
	},
	KingFrost = {
		Id = "KingFrost",
		Name = "그로세 게비터",
		MaxHealth = 28000,
		Power = 11,
		Color = Color3.fromRGB(186, 226, 246),
		MotionId = "Slime",
		Behavior = "Strike",
		Scale = 3,
		Big = { "KingCrush" },
		Block = { 2, 2 },
		Traits = { Frost = 0.2, Split = "SlimeFrost" },
		Passives = { { Name = "얼어붙는 몸", Description = "공격이 닿으면 2턴 동안 [가하는 피해량] −20%를 검." }, { Name = "갈라짐", Description = "쓰러지면 서리 슬라임 둘로 나뉨." } },
	},
	KingLava = {
		Id = "KingLava",
		Name = "히드라",
		MaxHealth = 33000,
		Power = 12,
		Color = Color3.fromRGB(232, 84, 36),
		MotionId = "Slime",
		Behavior = "Strike",
		Scale = 3,
		Big = { "KingCrush", "KingShare" },
		Block = { 2, 2 },
		Traits = { Burn = 5, Anger = 0.1, Split = "SlimeFire" },
		Passives = { { Name = "끓는 몸", Description = "공격이 닿으면 [화상] 5를 검." }, { Name = "분이 안 풀림", Description = "턴이 끝날 때마다 [가하는 피해량] +10%." }, { Name = "갈라짐", Description = "쓰러지면 불 슬라임 둘로 나뉨." } },
	},
	SlimeSmall = {
		Id = "SlimeSmall",
		Name = "작은 슬라임",
		MaxHealth = 46,
		Power = 6,
		Color = Color3.fromRGB(240, 214, 120),
		MotionId = "Slime",
		Behavior = "Strike",
		Scale = 0.7,
	},
	--[[
		보스 디버그(2026-09-29 요청). 적 진영 18칸을 통째로 차지한 버그 덩어리.
		  앞 두 열(x 1~2): 서브코어-삭제(라인 1) · 중단점 머리(라인 2) · 서브코어-패치(라인 3)
		  뒤 네 열(x 3~6): 코어 — 앞 부위를 부숴야 그 라인이 코어까지 뚫린다(라인 공격은 처음 만나는 칸부터)
		기믹: 서브코어-삭제가 아군 칸을 지운다 · 서브코어-패치가 버프/버그 칸을 깐다(그 칸에 서 있을 때만 효과) ·
		      코어 덤프는 버프 칸만 비켜 간다. 자세한 규칙은 GridBattle 의 보스 절.
	]]
	-- 체력·공격력은 카드 없는 파티 + 장비 기준(2026-12-19). 세기 재기: tools/boss_party_sim.luau
	Debug = {
		Id = "Debug",
		Name = "디버그",
		-- 2026-09-29: 20만 딜은 무기 공격력을 크게 올린 값이었다(사용자) → 부위 합 10만으로 낮춤
		-- 2026-12-19 사용자: "보스 스펙도 낮춰야지" → 레벨·카드 없는 파티(고정 스탯 30 + 장비)에 맞춤. 합 10만 → 6만, 공격력 40 → 20.
		-- tools/boss_party_sim.luau Debug 0.6: 맨몸 1할 · 희귀 4할 · 특별 5할 · 전설 9할
		MaxHealth = 60000, -- 부위 합(디버그 패널 표시용)
		Power = 20,
		Color = Color3.fromRGB(190, 60, 255),
		MotionId = "Debug",
		Behavior = "Boss",
		-- 2026-10-04 리워크: 화염 저항 90%(도트 경감 99% 대신)
		Resist = { Fire = 0.9 },
		Passives = {
			-- 2026-10-03 사용자: 부위마다 액티브·패시브·기믹을 따로 보이게 → Part = 그 부위 키(없으면 보스 전체 탭)
			{ Name = "코어 보호", Part = "Core", Description = "- [디버그 코어]는 다른 부위를 모두 부수기 전까지 쓰러지지 않음.\n  - 체력 1에서 버팀.\n- 코어가 쓰러지면 남은 부위도 함께 무너짐." },
			{ Name = "화염 저항", Description = "- 화염 속성 피해 −90%.\n- 지속 피해는 경감 없음." },
			{ Name = "4페이즈", Description = "- 보스 체력 합 75% · 50% · 25% 아래로 내려갈 때마다 다음 페이즈.\n- 페이즈마다 부위 넷 모두 스킬 하나씩 해금.\n- 1페이즈는 정해진 박자, 2페이즈부터 부위마다 쓸 수 있는 스킬 중에 고름.\n  - 같은 부위가 같은 스킬을 두 번 잇달아 쓰지 않음." },
			{ Name = "최적화", Phase = 2, Description = "- 보스 최대 스테미나 +20 · 스테미나 가득." },
			{ Name = "멀티스레드", Phase = 3, Description = "- 한 턴에 부위마다 두 번 행동." },
			{ Name = "커널 모드", Phase = 4, Description = "- 보스 [가하는 피해량] +30% · 스테미나 회복 +15." },
			{ Name = "적응형 패치", Description = "- 같은 스킬을 잇달아 쓰면 그 스킬로 주는 피해 −15%씩.\n  - 최대 −45%. 다른 스킬을 쓰면 풀림." },
			{ Name = "원한", Description = "- 처음 부순 부위에 따라 남은 디버그가 버프를 얻음(영구)." },
			{ Name = "눈먼 분노", Part = "Head", Description = "- 이 부위를 가장 먼저 부수면 남은 부위의 [가하는 피해량] +20%(영구)." },
			{ Name = "백업 복원", Part = "DeleteArm", Description = "- 이 부위를 가장 먼저 부수면 보스 스테미나 회복 +15(영구)." },
			{ Name = "무결성 붕괴", Part = "PatchArm", Description = "- 이 부위를 가장 먼저 부수면 보스 스킬 비용 −25%(영구)." },
		},
		Gimmicks = {
			{ Name = "보스 스테미나", Description = "- 스킬마다 스테미나를 씀. 매 턴 40 회복(최대 100).\n- 모자라면 그 부위는 쉼.\n- 턴 시작에 15 아래면 [과부하]\n  - 그 턴 공격하지 않음(칸 기믹만).\n  - 보스가 받는 피해 +50%.\n- 깎는 법\n  - 회피 성공 −6 · 패링 −10 · [충전] 끊기 −30." },
			{ Name = "포맷", Part = "DeleteArm", Description = "- [포맷]은 한 턴 충전한 뒤 터짐.\n- 충전 중인 이 부위에 정해진 피해를 주면 끊김.\n  - 끊으면 이 부위 1턴 멈춤 · 보스 스테미나 −30." },
			{ Name = "커널 패닉", Part = "Core", Description = "- [커널 패닉]은 한 턴 충전한 뒤 터짐.\n- 충전 중인 이 부위에 정해진 피해를 주면 끊김.\n  - 끊으면 이 부위 1턴 멈춤 · 보스 스테미나 −30." },
			{ Name = "검수 칸", Part = "DeleteArm", Description = "- 부위가 모두 부서져도 [검수]는 계속됨(이 부위가 부서지면 코어가 이어서).\n- 검은 칸 위 부작용은 부위를 부술 때마다 하나씩 사라짐.\n  - 이 부위 몫: 최대 체력 4% 고정 피해." },
			{ Name = "후유증", Part = "Head", Description = "- 검은 칸 위에 있으면 스테미나 −20 후유증.\n- 이 부위를 부수면 사라짐." },
			{ Name = "취약", Part = "PatchArm", Description = "- 검은 칸 위에 있으면 [받는 피해량] +200%.\n- 이 부위를 부수면 사라짐." },
			{ Name = "회복 불가", Part = "Core", Description = "- [블루스크린]을 맞으면 3턴 동안 어떤 회복도 받지 못함." },
			{ Name = "판 변주", Description = "- 매 턴 하나가 무작위로 바뀜(직전과 다른 것, 체력바에 보임).\n  - 회복 칸 없음 · 버프 칸 넷 · 오래 남는 검은 칸(2턴)\n  - 과열 체질(과부하 기준 30 · 피해 +15%) · 고속 스레드(2페이즈부터 두 번 행동)" },
			{ Name = "버그 자국", Part = "Head", Description = "- [중단점 광선]을 쏘면 다음 턴 그 라인에 버그 칸이 생김.\n- 체력바 [연계 예고]에 보임." },
			{ Name = "확정 검수", Part = "DeleteArm", Description = "- [강제 종료]를 쓰면 다음 [검수]가 그 3×3을 반드시 지움.\n- 체력바 [연계 예고]에 보임." },
			{ Name = "감염", Part = "PatchArm", Description = "- [버그 심기]를 쓰면 다음 턴 코어 공격이 버그 칸까지 번짐.\n- 체력바 [연계 예고]에 보임." },
			{ Name = "마지막 발악", Part = "Core", Description = "- 코어만 남으면 셋 중 하나.\n  - 코어 폭주: 한 턴에 세 번 행동 · 비용 −50%\n  - 블루스크린 연쇄: 재사용 2턴 · 지금 체력 15%\n  - 검수 폭주: 네 칸만 남김 · 검은 칸 2턴" },
		},
		Parts = {
			{
				Key = "Head",
				Name = "중단점 머리",
				Health = 12000,
				Cells = { { 1, 2 }, { 2, 2 } },
				Color = Color3.fromRGB(255, 70, 70),
				Moves = {
					{ Id = "BreakpointBeam", When = "1페이즈 매 턴" },
					{ Id = "StackTrace", When = "2페이즈 해금", Phase = 2 },
					{ Id = "Watchpoint", When = "3페이즈 해금 · 버프", Phase = 3 },
					{ Id = "BreakStorm", When = "4페이즈 해금", Phase = 4 },
				},
				Break = "- 디버그가 1턴 멈칫.\n  - 그 턴엔 어느 부위도 예고하지 않음.\n- 검은 칸 부작용 [스테미나 −20 후유증]이 사라짐.",
			},
			{
				Key = "DeleteArm",
				Name = "서브코어-삭제",
				Health = 10000,
				Cells = { { 1, 1 }, { 2, 1 } },
				Color = Color3.fromRGB(255, 80, 210),
				Moves = {
					{ Id = "DeleteCells", When = "매 턴 · 기믹" },
					{ Id = "ForceQuit", When = "2페이즈 해금", Phase = 2 },
					{ Id = "Sudo", When = "3페이즈 해금 · 버프", Phase = 3 },
					{ Id = "Format", When = "4페이즈 해금 · 충전", Phase = 4 },
				},
				Break = "- [검수]는 코어가 이어서 함(칸은 계속 지워짐).\n- 검은 칸 부작용 [최대 체력 4% 고정 피해]가 사라짐.",
			},
			{
				Key = "PatchArm",
				Name = "서브코어-패치",
				Health = 10000,
				Cells = { { 1, 3 }, { 2, 3 } },
				Color = Color3.fromRGB(70, 235, 110),
				Moves = {
					{
						Name = "패치 적용",
						When = "홀수 턴 · 기믹",
						Description = "- 아군 칸을 새로 칠함.\n  - 검은 칸에는 깔지 않음.\n- 버프 칸 2\n  - [가하는 피해량] +40%, [받는 피해량] −20%.\n- 회복 칸 1\n  - 턴 끝 최대 체력 30% 회복(회복 불가 중에도 15%).\n- 버그 칸 2\n  - [가하는 피해량] −30%, [받는 피해량] +40%.\n- 그 칸에 서 있을 때만 효과.",
					},
					{ Id = "ForcedPatch", When = "1페이즈 짝수 턴" },
					{ Id = "Hotfix", When = "2페이즈 해금 · 버프", Phase = 2 },
					{ Id = "BugPlant", When = "3페이즈 해금", Phase = 3 },
					{ Id = "DependencyHell", When = "4페이즈 해금 · 버프", Phase = 4 },
				},
				Break = "- 버그 칸이 사라짐.\n- 버프·회복 칸은 그대로 굳음.\n- 검은 칸 부작용 [받는 피해량 +200%]가 사라짐.",
			},
			{
				Key = "Core",
				Name = "디버그 코어",
				Health = 28000,
				Cells = CORE_CELLS,
				Color = Color3.fromRGB(150, 110, 255),
				Moves = {
					{ Id = "MemoryLeak", When = "1페이즈 홀수 턴" },
					{ Id = "NullPointer", When = "1페이즈 짝수 턴" },
					{ Id = "CoreDump", When = "1페이즈 4의 배수 턴" },
					{ Id = "BlueScreen", When = "궁극기 · 3턴째부터" },
					{ Id = "Overclock", When = "2페이즈 해금 · 버프", Phase = 2 },
					{ Id = "KernelPanic", When = "3페이즈 해금 · 충전", Phase = 3 },
					{ Id = "InfiniteRecursion", When = "4페이즈 해금", Phase = 4 },
				},
				Break = "- 쓰러뜨리면 승리.",
			},
		},
	},
	--[[
		히든 보스 칼리스토(2026-10-31 사용자 사양 — 밸런스는 사용자도 모른다고 해 사양 숫자 그대로).
		큰곰자리 · 천문학자 · 시인. 사람 모양이라 칸을 옮겨 다니고 적 칸이 보인다.
		규칙은 GridBattle "보스: 칼리스토" 절, 스킬은 BattleSkills 의 Callisto* 스킬.
		페이즈 2(성위 품은 자)는 같은 날 사양을 받아 넣었다 — 1 → 2 → 3.
		공격력 0: 스킬 피해 = 사양 숫자(디버그 패널 적 공격력 배율만 곱한다).
	]]
	Callisto = {
		Id = "Callisto",
		Name = "칼리스토",
		-- 2026-12-19 사용자: "보스 스펙도 낮춰야지" → 5만·20만·30만에서 레벨·카드 없는 파티 기준으로(boss_party_sim: 맨몸 거의 못 이김 · 희귀 3할 · 특별 4할 · 전설 모두)
		MaxHealth = 2000,
		Power = 0,
		Color = Color3.fromRGB(150, 175, 255),
		MotionId = "Callisto",
		Behavior = "Boss",
		Humanoid = true,
		Solo = true,
		-- 월 필그림·조율자 단독 클리어 대책 안 C(2026-11-06): 출혈 · 도트 총합 턴당 최대 체력 3%(출혈 비율은 일반 값 2% 로 내려 따로 두지 않는다 — 2026-11-06 체퍼댐 너프)
		DotCap = 0.03,
		Lore = {
			{ Name = "컨셉", Description = "큰곰자리 · 천문학자 · 시인." },
			{ Name = "이야기", Description = "슈네라이히의 천문학자였고 기물군의 비숍이었음.\n아들 아르카스가 반란을 주동했다는 누명을 쓰고 화형당하는 것을 보았음.\n그 충격으로 기물군을 나와, 아들의 별자리를 만들어 주려고 천문대에 틀어박혔음." },
			{ Name = "조우", Description = "- 성위 3개를 얻으면 천문대 입구가 열림.\n- 천문대 안에서 칼리스토와 대화한 뒤 선택지로 전투.\n- 성위를 조사하러 천문대에 들어간 길임." },
		},
		Passives = {
			{ Name = "그날의 기억", Description = "- 모든 페이즈 공통.\n- 칼리스토는 [화상] 피해를 두 배로 받음." },
		},
		Gimmicks = {
			{ Name = "성위 → 뭇별", Description = "- [성위]가 15스택이 되면 [성위]가 사라지고 [뭇별]을 얻음(5턴).\n- [뭇별]: 방어력 −20% · 공격력 −10%." },
			{ Name = "알코르", Description = "- 2페이즈 소환체. 공격하지 않음.\n- 살아 있는 동안 대상의 [미자르]가 남아 턴마다 [알카이드] 1.\n- 칼리스토가 다음 페이즈로 넘어가면 사라짐." },
		},
		Pages = {
			[1] = {
				Name = "관찰자 칼리스토",
				Health = 2000,
				Weapon = "의체 — 손에서 칼날이 나오고 손목에서 카메라가 나옴",
				Passives = {
					{ Name = "뭇별의 시선", Description = "- 대상에게 [뭇별]이 있으면 칼리스토가 주는 피해 +15%." },
					{ Name = "아들을 위한 자리", Description = "- 체력 50% 미만이면 자신에게 [작은 곰 자리]." },
				},
				-- 행동 박자(사양에 없어 정함): 1번 → 2번 → 3번 자리를 차례로, [작은 곰 자리]면 바퀴 끝에 강화 스킬
				Moves = {
					{ Id = "CallistoPhoto", When = "1번 자리 · 홀수 바퀴" },
					{ Id = "CallistoSlash", When = "1번 자리 · 짝수 바퀴" },
					{ Id = "CallistoSymberasma", When = "2번 자리 · 대상에게 [고찰]이 있으면" },
					{ Id = "CallistoTrohia", When = "2번 자리 · [고찰]이 없으면" },
					{ Id = "CallistoArktos", When = "3번 자리 · [뭇별]이 있거나 [성위] 3 이상" },
					{ Id = "CallistoSynthesis", When = "3번 자리 · 그 밖" },
					{ Id = "CallistoAstro", When = "[작은 곰 자리] · 바퀴 끝(4번 자리)" },
				},
			},
			[2] = {
				Name = "성위 품은 자 칼리스토",
				Health = 6000,
				Weapon = "북두칠성 모양 망치",
				Passives = {
					{ Name = "성위 품은 자", Description = "- 스킬을 써서 적중시키지 못하면 자신에게 [성위 - 점멸]." },
					{ Name = "타들어가는 성위", Description = "- 턴 시작 시 대상의 [화상]을 수치와 상관없이 특수 화상 [알카이드] 1로 바꾸고 [두베] 1 부여." },
					{ Name = "칠성군", Description = "- 체력 65% 미만이면 켜짐.\n- `북두칠성`·`수많은 성위 아래 파묻혀`·`성위는 떠돌이, 갈 곳 잃은 아이를 바로잡아`를 뺀 스킬을 쓰면 자신에게 [성위 - 칠성] 1.\n  - 스킬마다 `북두칠성`을 쓰기 전까지 한 번만.\n- [두베]·[알카이드]·[미자르]를 처음 걸 때도 별마다 한 번씩 [성위 - 칠성] 1(북두칠성 일곱 별)." },
					{ Name = "메갈리 아르크토스", Description = "- [성위 - 칠성]을 7스택 모으면 다음 턴 쓸 스킬을 `북두칠성`으로 고정." },
				},
				-- 행동 박자(사양에 쿨타임만 있어 차례를 정함): 북두칠성 고정 → 소환 → 장판 → 페크다 → 메라크 → 메그레즈 → 평타 (평타 2연속이면 다음 턴은 재사용 1 이하 남은 기술을 바로 — R2)
				Moves = {
					{ Id = "CallistoDipper", When = "[성위 - 칠성] 7스택 다음 턴 · 고정" },
					{ Id = "CallistoAlcor", When = "`알코르`가 없으면 먼저(재사용 6턴)" },
					{ Id = "CallistoAlioth", When = "장판이 없으면(재사용 7턴)" },
					{ Id = "CallistoPhecda", When = "대상에게 [성위] 4 이상이거나 [뭇별](재사용 11턴)" },
					{ Id = "CallistoMerak", When = "재사용 6턴" },
					{ Id = "CallistoMegrez", When = "대상에게 [알카이드]가 있으면(재사용 3턴)" },
					{ Id = "CallistoBuried", When = "평타 · 모두 대기 중이면" },
				},
			},
			[3] = {
				Name = "뭇별의 어머니 칼리스토",
				Health = 10000,
				Weapon = "북두칠성 모양 망치(2페이즈와 같음)",
				Gimmick = "10턴 동안 광역 장판 피해 버티기",
				Passives = {
					{ Name = "잊혀져가는 성위", Description = "- `뭇별 아래에 잠기리`로 받는 피해를 자기 최대 체력의 10%씩 고정으로 받음." },
					{ Name = "시험 종료", Description = "- 칼리스토 체력이 1% 이하가 되면 전투 종료(승리)." },
				},
				Moves = {
					{ Id = "CallistoSubmerge", When = "3페이즈 첫 턴 바로 · 한 번만" },
					{ Id = "CallistoArtificial", When = "재사용 대기가 끝나면 먼저(4턴)" },
					{ Id = "CallistoShower", When = "그다음(3턴)" },
					{ Id = "CallistoKenos", When = "체력 70%·30% 이하에서 1번씩 · 2턴 피니셔(쿨 없음)" },
					{ Id = "CallistoResonance", When = "평타 · 모두 대기 중이면" },
				},
			},
		},
	},
}

local EnemyDefinitions = {}

function EnemyDefinitions.Get(id: string): EnemyDefinition
	return definitions[id] or definitions.Slime
end

-- 전부(이름순). 디버그 패널의 적 편성 목록이 쓴다.
function EnemyDefinitions.All(): { EnemyDefinition }
	local list = {}
	for _, definition in definitions do
		table.insert(list, definition)
	end
	table.sort(list, function(x, y)
		return x.Id < y.Id
	end)
	return list
end

function EnemyDefinitions.IsValid(id: string): boolean
	return definitions[id] ~= nil
end

-- 잡몹 싸움은 한 판에 적어도 CROWD 마리(2026-12-27 사용자). 모자라면 목록을 처음부터 되풀이해 채운다. 보스가 낀 편성은 그대로
EnemyDefinitions.CROWD = 5
function EnemyDefinitions.Crowd(ids: { string }): { string }
	local out = table.clone(ids)
	for _, id in ids do
		local def = EnemyDefinitions.Get(id)
		if def.Block or def.Parts or def.Solo then
			return out
		end
	end
	while #ids > 0 and #out < EnemyDefinitions.CROWD do
		table.insert(out, ids[(#out - #ids) % #ids + 1])
	end
	return out
end

function EnemyDefinitions.FirstEncounter(): { string }
	return { "Slime" }
end

-- 탑 보스 층은 아직 슬라임이 나온다(층 배율로만 세진다). 디버그는 디버그 패널 편성으로 부른다.
function EnemyDefinitions.Boss(): EnemyDefinition
	return definitions.Slime
end

return EnemyDefinitions
