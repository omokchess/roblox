--!strict
--[[
	직업 정의.

	출처: `유저 아이디어(직업).md`. 기준 직업은 **음악가**이고, 체력·스킬 위력은
	그 문서의 눈금(피해 18~40)을 그대로 쓴다.

	광전사만 이전 로스터에서 남았다. 나머지 9종(기사·수호자·사수·비전술사·성직자·
	연금술사·음유시인·암살자·공예가)은 문서의 직업들로 교체됐다.
]]

export type SkillDefinition = {
	Id: string,
	Name: string,
	Description: string,
	Power: number,
	CooldownTurns: number,
	Target: "Enemy" | "Self" | "Ally" | "Team",
	Effect: "Damage" | "DamageShield" | "Shield" | "Heal" | "Recoil" | "Poison" | "TeamBuff" | "Execute" | "TeamShield",
	MotionId: string,
}

export type CharacterDefinition = {
	Id: string,
	Name: string,
	Role: string,
	Description: string,
	MaxHealth: number,
	MoveSpeed: number,
	BasicPower: number,
	BasicMotionId: string,
	Skill: SkillDefinition,
	Color: Color3,
	--[[
		조건부 획득 직업(2026-10-25 조율자·청의 검사). 잠겨 있으면 탑 입장·직업 고르기에서 못 고른다.
		  Hall   특수 전직관(슈네라이히 정리안 tools/snow_plan3.py)
		획득 조건은 아직 미정 — 정해지면 `CharacterDefinitions.MeetsUnlock` 에 채운다.
	]]
	Conditional: boolean?,
	Hall: string?,
}

local definitions: { [string]: CharacterDefinition } = {
	Musician = {
		Id = "Musician",
		Name = "음악가",
		Role = "딜러 / 버퍼",
		Description = "스킬로 음표를 모아 아군에게 치명타·피해량 버프를 쌓는다.",
		MaxHealth = 92,
		MoveSpeed = 1.1,
		BasicPower = 13,
		BasicMotionId = "BasicSlash",
		Skill = {
			Id = "Brillante",
			Name = "브릴란테",
			Description = "아군 전체에게 음표 수만큼 브릴란테를 부여한다.",
			Power = 20,
			CooldownTurns = 3,
			Target = "Team",
			Effect = "TeamBuff",
			MotionId = "Guard",
		},
		Color = Color3.fromRGB(196, 130, 232),
	},
	Duelist = {
		Id = "Duelist",
		Name = "결투사",
		Role = "서브딜러 / 세미탱커",
		Description = "공격 태세와 방어 태세를 오가며 패링으로 싸운다.",
		MaxHealth = 110,
		MoveSpeed = 1.12,
		BasicPower = 11, -- 2026-10-30 사용자: 강화 스킬 최대 70 기준 결투사 전체 ×0.65(옛 17)
		BasicMotionId = "BasicSlash",
		Skill = {
			Id = "PointBlank",
			Name = "마지막까지 빛나는 점을 향해 검 끝을 쏘아라",
			Description = "29 피해를 주고 태세를 변경한다. 집중 1당 피해가 2.5% 오른다.",
			Power = 29, -- 2026-10-03 3배(96) → 2026-10-28 사용자: 45 → 2026-10-30 강화 스킬 최대 70 기준 ×0.65: 29
			CooldownTurns = 3,
			Target = "Enemy",
			Effect = "Damage",
			MotionId = "HeavySlash",
		},
		Color = Color3.fromRGB(220, 226, 236),
	},
	Quasar = {
		Id = "Quasar",
		Name = "퀘이사",
		Role = "딜탱",
		Description = "아군의 공격을 대신 받아 질량으로 바꾸고 한 번에 되돌려준다.",
		MaxHealth = 140,
		MoveSpeed = 0.86,
		BasicPower = 15,
		BasicMotionId = "HeavySlash",
		Skill = {
			Id = "Singularity",
			Name = "특이점",
			Description = "질량을 전부 태워 내려친다. 소모한 스택 1당 피해가 5% 오른다.",
			Power = 36,
			CooldownTurns = 4,
			Target = "Enemy",
			Effect = "Damage",
			MotionId = "HeavySlash",
		},
		Color = Color3.fromRGB(150, 120, 240),
	},
	Pulsar = {
		Id = "Pulsar",
		Name = "펄서",
		Role = "서브딜러",
		Description = "자기장을 두르고 적의 공격을 반사하며 안정적으로 딜을 넣는다.",
		MaxHealth = 84,
		MoveSpeed = 1.05,
		BasicPower = 16,
		BasicMotionId = "RangedShot",
		Skill = {
			Id = "Magnetosphere",
			Name = "자기권",
			Description = "3턴 동안 받는 피해가 20% 줄고, 피격 시 반사 피해 8을 준다.",
			Power = 20,
			CooldownTurns = 5,
			Target = "Self",
			Effect = "Shield",
			MotionId = "Guard",
		},
		Color = Color3.fromRGB(96, 198, 214),
	},
	WallPilgrim = {
		Id = "WallPilgrim",
		Name = "월 필그림",
		Role = "디버퍼",
		Description = "광신을 겹겹이 쌓아 적의 방어와 화력을 깎아낸다.",
		MaxHealth = 96,
		MoveSpeed = 0.98,
		BasicPower = 14,
		BasicMotionId = "BasicSlash",
		Skill = {
			Id = "Chorale",
			Name = "합창",
			Description = "대상 행 전체에 18 피해와 광신을 부여한다.",
			Power = 18,
			CooldownTurns = 4,
			Target = "Enemy",
			Effect = "Poison",
			MotionId = "HeavySlash",
		},
		Color = Color3.fromRGB(178, 150, 110),
	},
	WallMason = {
		Id = "WallMason",
		Name = "월 메이슨",
		Role = "서브딜러",
		Description = "아군 전체에 벽을 두르고, 그 벽을 화력으로 환산한다.",
		MaxHealth = 102,
		MoveSpeed = 0.92,
		BasicPower = 15,
		BasicMotionId = "BasicSlash",
		Skill = {
			Id = "Consecrate",
			Name = "축성",
			Description = "아군 전체에게 벽 3스택을 부여한다.",
			Power = 18,
			CooldownTurns = 4,
			Target = "Team",
			Effect = "TeamShield",
			MotionId = "Guard",
		},
		Color = Color3.fromRGB(150, 172, 196),
	},
	WallBreaker = {
		Id = "WallBreaker",
		Name = "월 브레이커",
		Role = "딜러",
		Description = "아군을 갈아 넣어 허물 벽을 쌓고 단일 화력으로 터뜨린다.",
		MaxHealth = 88,
		MoveSpeed = 1.06,
		BasicPower = 19,
		BasicMotionId = "HeavySlash",
		Skill = {
			Id = "TearDown",
			Name = "허물다",
			Description = "허물 벽을 전부 태워 꽂는다. 소모한 스택 1당 피해가 12% 오른다.",
			Power = 41,
			CooldownTurns = 4,
			Target = "Enemy",
			Effect = "Recoil",
			MotionId = "HeavySlash",
		},
		Color = Color3.fromRGB(198, 96, 78),
	},
	Alchemist = {
		Id = "Alchemist",
		Name = "연금술사",
		Role = "딜러",
		Description = "혼자 도핑하고 혼자 딜을 넣는 유리대포다. 병을 만들어 던진다.",
		MaxHealth = 85,
		MoveSpeed = 1.02,
		BasicPower = 12,
		BasicMotionId = "RangedShot",
		Skill = {
			Id = "Throw",
			Name = "던지기",
			Description = "꽉 찬 병 하나를 던져 40 피해와 그 병의 상태이상을 부여한다.",
			Power = 40,
			CooldownTurns = 3,
			Target = "Enemy",
			Effect = "Poison",
			MotionId = "RangedShot",
		},
		Color = Color3.fromRGB(126, 206, 132),
	},
	Berserker = {
		Id = "Berserker",
		Name = "광전사",
		Role = "유리대포",
		Description = "체력을 대가로 강한 피해를 짧은 주기로 가한다.",
		MaxHealth = 100,
		MoveSpeed = 1.05,
		BasicPower = 18,
		BasicMotionId = "HeavySlash",
		Skill = {
			Id = "BloodCrash",
			Name = "핏빛 분쇄",
			Description = "40 피해를 주고 자신의 체력 10을 소모한다.",
			Power = 40,
			CooldownTurns = 2,
			Target = "Enemy",
			Effect = "Recoil",
			MotionId = "HeavySlash",
		},
		Color = Color3.fromRGB(190, 70, 65),
	},
	--[[
		조건부 획득 직업. 기본 체력은 원안에 없다 — 전투 체력은 레벨·스탯(ProgressionDefinitions)으로 정해지고
		이 값은 화면 표시용이라 비슷한 역할의 직업 옆에 맞춰 둔다(조율자 = 음악가 결, 청의 검사 = 결투사 결).
	]]
	Attuner = {
		Id = "Attuner",
		Name = "조율자",
		Role = "딜러 / 서포터",
		Description = "북두칠성의 일곱 별을 하나씩 모아 셉텐트리오네스로 터뜨린다. 화상·융해로 태우거나 아군을 지킨다.",
		MaxHealth = 90,
		MoveSpeed = 1.0,
		BasicPower = 13,
		BasicMotionId = "RangedShot",
		Skill = {
			Id = "Septentriones",
			Name = "셉텐트리오네스",
			Description = "칠성 7에서 열린다. 상대 진형 전체에 50 피해, 화상 10·융해 5, 핵융합 반응.",
			Power = 50,
			CooldownTurns = 0,
			Target = "Enemy",
			Effect = "Damage",
			MotionId = "RangedShot",
		},
		Color = Color3.fromRGB(255, 226, 140),
		Conditional = true,
		Hall = "슈네라이히 천문대",
	},
	AzureBlade = {
		Id = "AzureBlade",
		Name = "청의 검사",
		Role = "메인 딜러",
		Description = "자기 키만 한 대태도를 검집에 넣고 다니는 방랑 검사. 빠른 재사용과 발도술로 벤다.",
		MaxHealth = 100,
		MoveSpeed = 1.1,
		BasicPower = 26, -- 2026-10-30 사용자: 기본 피해 +50%(옛 17)
		BasicMotionId = "BasicSlash",
		Skill = {
			Id = "TrueIaido",
			Name = "진 발도술",
			Description = "엄청난 속도로 검을 뽑아 가장 앞의 적을 4/3/3 으로 벤다.",
			Power = 33, -- 2026-10-30 기본 피해 +50%(옛 22)
			CooldownTurns = 2,
			Target = "Enemy",
			Effect = "Damage",
			MotionId = "BasicSlash",
		},
		Color = Color3.fromRGB(80, 150, 235),
		Conditional = true,
		Hall = "슈네라이히 대장간",
	},
	--[[
		플로리스트(2026-11-29 `직업사양_플로리스트_퍼펫티어.md`): 꽃 모티브 디버핑 딜러. 코스트 5(PartyBalance). 체력 110(사양 4-6).
		획득 조건은 미정이라 조건부(Conditional)로 두고 전직관은 비운다 — 정해지면 Hall 과 MeetsUnlock 을 채운다.
	]]
	Florist = {
		Id = "Florist",
		Name = "플로리스트",
		Role = "디버핑 딜러",
		Description = "꽃가루·출혈·화상으로 적을 시들게 하고, 피로 물든 화원으로 파티를 먹인다. flos 14종을 모으면 Floresco 로 한 번에 터뜨린다.",
		MaxHealth = 110,
		MoveSpeed = 1.0,
		BasicPower = 13,
		BasicMotionId = "RangedShot",
		Skill = {
			Id = "Floresco",
			Name = "Flos - Floresco",
			Description = "flos 14종에서 열린다. 적 진형 전체에 30 피해, 출혈 7·묶임, 아군 전체 회복·보호막.",
			Power = 30,
			CooldownTurns = 0,
			Target = "Enemy",
			Effect = "Damage",
			MotionId = "RangedShot",
		},
		Color = Color3.fromRGB(240, 150, 190),
		Conditional = true,
	},
	--[[
		퍼펫티어(2026-11-29 `직업사양_플로리스트_퍼펫티어.md` 2절): 인형술사 소환사. 코스트 3, 체력 70(물몸 — 사양 4-6). 무기는 실(임시).
		획득 조건은 미정이라 조건부(Conditional)로 두고 전직관은 비운다.
	]]
	Puppeteer = {
		Id = "Puppeteer",
		Name = "퍼펫티어",
		Role = "소환사",
		Description = "아군을 꼭두각시로 삼아 실로 묶고, 사람형 유닛을 본떠 퍼펫을 세운다. 본체는 물몸이다.",
		MaxHealth = 70,
		MoveSpeed = 1.0,
		BasicPower = 12,
		BasicMotionId = "BasicSlash",
		Skill = {
			Id = "Mimic",
			Name = "모조",
			Description = "[마리오네트] 3인 대상이 있으면 열린다. 그 대상을 본떠 퍼펫을 세운다.",
			Power = 0,
			CooldownTurns = 5,
			Target = "Self",
			Effect = "TeamBuff",
			MotionId = "BasicSlash",
		},
		Color = Color3.fromRGB(200, 180, 220),
		Conditional = true,
	},
	--[[
		주인공(2026-11-28): 플레이어가 직접 싸우는 0코스트 유닛 — 파티 편성에 늘 들어간다. 직업·스킬은 미정이라 평타 하나뿐.
		`order`(고를 수 있는 직업 목록)에는 넣지 않는다 — 편성 화면이 자동으로 넣고 빼지 못하게 한다.
	]]
	Protagonist = {
		Id = "Protagonist",
		Name = "주인공",
		Role = "플레이어",
		Description = "플레이어의 캐릭터. 직업과 스킬은 아직 정해지지 않았다.",
		MaxHealth = 100,
		MoveSpeed = 1.0,
		BasicPower = 14,
		BasicMotionId = "BasicSlash",
		Skill = {
			Id = "ProtagonistStrike",
			Name = "평타",
			Description = "앞의 적을 벤다.",
			Power = 14,
			CooldownTurns = 0,
			Target = "Enemy",
			Effect = "Damage",
			MotionId = "BasicSlash",
		},
		Color = Color3.fromRGB(238, 238, 244),
	},
}

local order = {
	"Musician",
	"Duelist",
	"Quasar",
	"Pulsar",
	"WallPilgrim",
	"WallMason",
	"WallBreaker",
	"Alchemist",
	"Berserker",
	"Attuner",
	"AzureBlade",
	"Florist",
	"Puppeteer",
}

local CharacterDefinitions = {}

CharacterDefinitions.DEFAULT_ID = "Berserker"

function CharacterDefinitions.Get(id: string): CharacterDefinition
	return definitions[id] or definitions.Berserker
end

function CharacterDefinitions.All(): { CharacterDefinition }
	local result = {}
	for _, id in order do
		table.insert(result, definitions[id])
	end
	return result
end

--[[
	아직 정의가 없는 새 직업의 전투 체력(사양 4-6). 직업 정의를 만들 때 MaxHealth 에 이 값을 옮기고 이 표에서 지운다.
]]
local plannedHealth: { [string]: number } = {}

--[[
	전투가 쓰는 직업 기본 체력(2026-11-29): 정의의 MaxHealth(없으면 위 계획표, 그것도 없으면 Get 의 기본 직업).
	BattleService 가 ProgressionDefinitions.MaxHealthWithStats(level, stats, 이 값)에 넣는다.
]]
function CharacterDefinitions.BattleHealth(id: string): number
	local definition = definitions[id]
	if definition then
		return definition.MaxHealth
	end
	return plannedHealth[id] or CharacterDefinitions.Get(id).MaxHealth
end

function CharacterDefinitions.IsValid(id: string): boolean
	return definitions[id] ~= nil
end

--[[
	획득 조건을 채웠는지. **조건이 아직 미정**이라 늘 거짓이다 — 정해지면 여기에 채운다
	(예: 탑 n층 돌파, 천문대·대장간 의뢰 완료). 지금은 디버그로만 연다(계정의 UnlockedClasses).
]]
function CharacterDefinitions.MeetsUnlock(_id: string, _profile: any): boolean
	return false
end

-- 고를 수 있는지. 조건부 직업은 계정에 열린 기록(UnlockedClasses)이 있거나 조건을 채웠을 때만.
function CharacterDefinitions.IsUnlocked(id: string, profile: any?): boolean
	local definition = definitions[id]
	if not definition then
		return false
	end
	if not definition.Conditional then
		return true
	end
	local unlocked = profile and profile.Account and profile.Account.UnlockedClasses
	return (unlocked ~= nil and unlocked[id] == true) or CharacterDefinitions.MeetsUnlock(id, profile)
end

return CharacterDefinitions
