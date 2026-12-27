--!strict
--[[
	TowerDefinitions — 탑의 테마와 층마다 나오는 적 편성·배율(자료). 2026-12-19 50층판.

	테마(사용자 2026-12-19): 7층마다 바뀐다 — 평원 · 숲 · 사막 · 늪지대 · 광산 · 설원 · 지열지대, 50층은 탑의 성역.
	  Mood  그 층 싸움터의 하늘·안개(RegionAtmosphere 의 지역 이름)   배경 조각은 클라이언트 ArenaScenery 가 테마 Id 로 짓는다
	  Affinity  그 테마의 적이 스킬 속성마다 더(+) 덜(−) 받는 피해(2026-12-20 사용자 "테마마다 유리한 직업이 다르게"). 지속 피해는 속성이 없다.
	            속성 하나가 약점인 테마가 하나나 둘, 내성인 테마도 하나나 둘이 되게 나눴다. 성역은 상성이 없다
	테마마다 전투·정예 편성 목록이 있고 그중 하나가 나온다. 한 판에 적어도 다섯(2026-12-27 사용자). 보스는 테마마다 정해져 있다.

	배율은 tools/tower_sim.luau 로 잰 값이다(들판은 boss_party_sim 에 적 이름을 쉼표로) — 고치면 다시 잴 것. 2026-12-22: 봇(리롤·킵·시련 안 씀) 완주율 4%(못 피함) ~ 16%(잘 피함). 2026-12-26 보스 체력 올린 뒤 65% 피함에서 약 18%,
	잡몹전 5턴·한 판에 파티 체력 10~13%를 잃음, 보스 6~11턴.
	스킬 자체의 피해(박치기 12·침 9)는 배율을 안 탄다. PowerScale 은 적 공격력(슬라임 6)에만 곱한다.
]]

export type Encounter = {
	Name: string,
	Enemies: { string },
	HealthScale: number,
	PowerScale: number,
	Cells: { { number } }?,
	Affinity: { [string]: number }?,
	-- 시련(TrialDefinitions): 적 모두가 두르는 보호막(최대 체력 비율) · 턴마다 세지는 비율
	Shield: number?,
	Anger: number?,
}

export type Theme = {
	Id: string,
	Name: string,
	Mood: string,
	Affinity: { [string]: number },
	Battles: { { string } },
	Elites: { { string } },
	Boss: { Name: string, Enemies: { string } },
}

local THEMES: { Theme } = {
	{
		Id = "Plains",
		Name = "평원",
		Mood = "평원",
		Affinity = { Physical = 0.33, Dark = 0.33, Holy = -0.33 },
		Battles = {
			{ "Slime", "Slime", "Slime", "Slime", "Slime" },
			{ "SlimeAngry", "Slime", "Slime", "Slime", "Slime" },
			{ "SlimeHard", "Slime", "Slime", "SlimeAngry", "Slime" },
		},
		Elites = {
			{ "SlimeAngry", "SlimeAngry", "Slime", "Slime", "SlimeHard" },
			{ "SlimeHard", "SlimeHard", "Slime", "Slime", "Slime", "SlimeAngry" },
		},
		Boss = { Name = "킹 슬라임", Enemies = { "SlimeKing" } },
	},
	{
		Id = "Forest",
		Name = "숲",
		Mood = "숲",
		Affinity = { Fire = 0.33, Curse = 0.33, Nature = -0.33, Water = -0.33 },
		Battles = {
			{ "Freshroom", "Freshroom", "Freshroom", "Freshroom", "Freshroom" },
			{ "VineWolf", "Freshroom", "Freshroom", "Freshroom", "Freshroom" },
			{ "SlimePoison", "Freshroom", "Freshroom", "SlimePoison", "Freshroom" },
		},
		Elites = {
			{ "VineWolf", "VineWolf", "Freshroom", "Freshroom", "Freshroom" },
			{ "VineWolf", "Freshroom", "Freshroom", "SlimeHealer", "Freshroom", "SlimePoison" },
		},
		Boss = { Name = "엘더우드", Enemies = { "KingMoss" } },
	},
	{
		Id = "Desert",
		Name = "사막",
		Mood = "사막",
		Affinity = { Water = 0.33, Nature = 0.33, Fire = -0.33, Holy = -0.33 },
		Battles = {
			{ "SlimeHard", "SlimeHard", "SlimeFire", "Slime", "Slime" },
			{ "SlimeFire", "SlimeHard", "SlimeFire", "SlimeAngry", "Slime" },
			{ "SlimeAngry", "SlimeFire", "Slime", "SlimeFire", "SlimeHard" },
		},
		Elites = {
			{ "SlimeHard", "SlimeHard", "SlimeAngry", "SlimeFire", "SlimeAngry" },
			{ "SlimeFire", "SlimeFire", "SlimeHard", "SlimeAngry", "SlimeFire", "SlimeHard" },
		},
		Boss = { Name = "샌드웜(유체)", Enemies = { "KingSand" } },
	},
	{
		Id = "Swamp",
		Name = "늪지대",
		Mood = "늪지대",
		Affinity = { Holy = 0.33, Arcane = 0.33, Nature = -0.33, Dark = -0.33 },
		Battles = {
			{ "FacelessFrog", "SlimePoison", "SlimePoison", "SlimePoison", "SlimeHealer" },
			{ "FacelessFrog", "FacelessFrog", "SlimePoison", "SlimePoison", "Slime" },
			{ "SlimePoison", "SlimePoison", "FacelessFrog", "SlimeHealer", "SlimePoison" },
		},
		Elites = {
			{ "FacelessFrog", "FacelessFrog", "FacelessFrog", "SlimeHealer", "SlimePoison" },
			{ "FacelessFrog", "FacelessFrog", "SlimePoison", "SlimePoison", "SlimeHealer", "SlimeHard" },
		},
		Boss = { Name = "거스트 더 몬순", Enemies = { "KingBog" } },
	},
	{
		Id = "Mine",
		Name = "광산",
		Mood = "광산",
		Affinity = { Arcane = 0.33, Nature = 0.33, Physical = -0.33, Curse = -0.33 },
		Battles = {
			{ "SlimeHard", "SlimeHard", "SlimeAngry", "SlimeHealer", "SlimeHard" },
			{ "SlimeAngry", "SlimeHard", "SlimeAngry", "SlimeHard", "SlimeAngry" },
			{ "SlimeHard", "SlimeHard", "SlimeHard", "SlimeHard", "SlimeHard" },
		},
		Elites = {
			{ "SlimeHard", "SlimeHard", "SlimeHard", "SlimeHealer", "SlimeHealer", "SlimeAngry" },
			{ "SlimeHard", "SlimeHard", "SlimeAngry", "SlimeAngry", "SlimeAngry" },
		},
		Boss = { Name = "그리디", Enemies = { "KingOre" } },
	},
	{
		Id = "Snow",
		Name = "설원",
		Mood = "설원",
		Affinity = { Fire = 0.33, Physical = 0.33, Water = -0.33, Arcane = -0.33 },
		Battles = {
			{ "SlimeFrost", "SlimeFrost", "SlimeFrost", "Slime", "Slime" },
			{ "SlimeFrost", "SlimeHard", "SlimeFrost", "SlimeHealer", "SlimeFrost" },
			{ "SlimeFrost", "SlimeFrost", "SlimeAngry", "SlimeAngry", "SlimeHard" },
		},
		Elites = {
			{ "SlimeFrost", "SlimeFrost", "SlimeAngry", "SlimeHealer", "SlimeFrost", "SlimeAngry" },
			{ "SlimeFrost", "SlimeFrost", "SlimeFrost", "SlimeHard", "SlimeHard" },
		},
		Boss = { Name = "그로세 게비터", Enemies = { "KingFrost" } },
	},
	{
		Id = "Volcano",
		Name = "지열지대",
		Mood = "화산",
		Affinity = { Water = 0.33, Curse = 0.33, Fire = -0.33, Physical = -0.33 },
		Battles = {
			{ "SlimeFire", "SlimeFire", "SlimeAngry", "SlimeFire", "SlimeAngry" },
			{ "SlimeHard", "SlimeFire", "SlimeFire", "SlimeAshen", "Slime" },
			{ "SlimeAngry", "SlimeAngry", "SlimeFire", "SlimeHealer", "SlimeClinker" },
			{ "SlimeAshen", "SlimeFire", "SlimeAshen", "SlimeFire", "SlimeMourner" },
			{ "SlimeClinker", "SlimeMourner", "SlimeFire", "SlimeAshen", "SlimeFire" },
		},
		Elites = {
			{ "SlimeFire", "SlimeFire", "SlimeAngry", "SlimeAngry", "SlimeAshen", "SlimeAngry" },
			{ "SlimeHard", "SlimeFire", "SlimeFire", "SlimeHealer", "SlimeClinker", "SlimeAshen" },
			{ "SlimeClinker", "SlimeAshen", "SlimeAshen", "SlimeMourner", "SlimeClinker" },
		},
		Boss = { Name = "히드라", Enemies = { "KingLava" } },
	},
	{
		Id = "Sanctuary",
		Name = "탑의 성역",
		Mood = "탑의성역",
		Affinity = {},
		Battles = {},
		Elites = {},
		-- 탑 관리인이 정해질 때까지 디버그가 대신 선다
		Boss = { Name = "피날레", Enemies = { "Debug" } },
	},
}

local EnemyDefinitions = require(script.Parent.EnemyDefinitions)

local TowerDefinitions = {}

TowerDefinitions.THEMES = THEMES
TowerDefinitions.THEME_FLOORS = 7
TowerDefinitions.HEALTH_BASE = 2.3
TowerDefinitions.HEALTH_GROWTH = 1.05 -- 층마다 × (2026-12-22 사용자 "층이 올라갈수록 체력 배율도 높아지게" — 전엔 1.04)
TowerDefinitions.POWER_BASE = 3
TowerDefinitions.POWER_PER_FLOOR = 0.24
-- 잡몹전(전투·정예)만 더 세게(보스는 그대로): 체력 × · 공격력 배율 +
-- 2026-12-22 사용자 "잡몹전에 긴장감이 없다 — 적들의 스펙을 대대적으로 높이자"
-- 파티가 먼저 행동해 예고된 공격 셋 중 둘은 때리기 전에 죽어 사라졌다 → 공격력보다 체력을 크게 올린다(한 대는 이미 체력의 1/3)
-- 2026-12-27 한 판에 다섯 이상 나오게 되면서 1.6 → 1.1(사용자 승인, 회사/발걸음_사양.md)
TowerDefinitions.BATTLE_HEALTH = 1.1
TowerDefinitions.BATTLE_POWER = 1
-- 들판 몹 자리(MobSpot)의 배율. 매번 가득 찬 체력으로 시작하고 이어지는 싸움이 없어 탑 1층보다 높다
TowerDefinitions.FIELD_HEALTH = 9
TowerDefinitions.FIELD_POWER = 4
TowerDefinitions.ELITE_HEALTH = 1.35
TowerDefinitions.ELITE_POWER = 1.15
TowerDefinitions.BOSS_POWER = 0.55
-- 테마 보스가 제 층에서 갖는 체력(탑 밖 체력은 EnemyDefinitions). 2026-12-26 사용자 "탑에선 별도 수치를 가지게 하자" ·
-- "샌드웜을 기준으로 다른 보스들 체력도 늘려줘 — 탑 순서가 난이도 순"
TowerDefinitions.BOSS_HEALTH = {
	SlimeKing = 900,
	KingMoss = 1200,
	KingSand = 2200, -- + 보호막 50%
	KingBog = 3000,
	KingOre = 3400, -- + 보호막 70%
	KingFrost = 5600,
	KingLava = 7200,
} :: { [string]: number }
-- 들판 몹 자리에 서는 보스의 체력(FIELD_HEALTH 를 곱하기 전). 지열지대 '맹수 우리' 하나뿐
TowerDefinitions.FIELD_BOSS = { KingLava = 180 } :: { [string]: number }
-- 디버그는 부위 체력 합이 6만이라 층 배율을 쓰지 않고 따로 정한다
TowerDefinitions.FINAL_HEALTH = 1
TowerDefinitions.FINAL_POWER = 0.9

-- 몇 번째 테마인가(1~8)
function TowerDefinitions.Act(floor: number): number
	return math.clamp(math.ceil(floor / TowerDefinitions.THEME_FLOORS), 1, #THEMES)
end

function TowerDefinitions.Theme(floor: number): Theme
	return THEMES[TowerDefinitions.Act(floor)]
end

-- 층·방 종류의 편성. roll = 0~1(목록에서 하나 고르기)
function TowerDefinitions.Encounter(floor: number, kind: string, roll: number): Encounter
	local D = TowerDefinitions
	local theme = D.Theme(floor)
	local health = D.HEALTH_BASE * D.HEALTH_GROWTH ^ (floor - 1)
	local power = D.POWER_BASE + D.POWER_PER_FLOOR * (floor - 1)
	if kind == "Boss" then
		local final = theme.Id == "Sanctuary"
		local boss = theme.Boss.Enemies[1]
		return {
			Name = string.format("%d층 %s", floor, theme.Boss.Name),
			Enemies = table.clone(theme.Boss.Enemies),
			HealthScale = if final then D.FINAL_HEALTH else D.BOSS_HEALTH[boss] / EnemyDefinitions.Get(boss).MaxHealth,
			PowerScale = if final then D.FINAL_POWER else power * D.BOSS_POWER,
			Affinity = theme.Affinity,
		}
	end
	health *= D.BATTLE_HEALTH
	power += D.BATTLE_POWER
	local elite = kind == "Elite"
	local list = if elite then theme.Elites else theme.Battles
	return {
		Name = string.format("%d층 %s %s", floor, theme.Name, if elite then "정예전투" else "전투"),
		Enemies = table.clone(list[math.clamp(math.floor(roll * #list) + 1, 1, #list)]),
		HealthScale = health * (if elite then D.ELITE_HEALTH else 1),
		PowerScale = power * (if elite then D.ELITE_POWER else 1),
		Affinity = theme.Affinity,
	}
end

-- 시험이 모든 편성의 적 Id 를 훑어볼 때
function TowerDefinitions.AllEnemies(): { string }
	local out = {}
	for _, theme in THEMES do
		for _, list in { theme.Battles, theme.Elites, { theme.Boss.Enemies } } do
			for _, enemies in list do
				table.move(enemies, 1, #enemies, #out + 1, out)
			end
		end
	end
	return out
end

return TowerDefinitions
