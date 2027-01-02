--!strict
--[[
	BattleService — 격자 전투의 **입장과 세션**을 맡는 서버 권위 서비스. (2026-09-28)

	요청: "지금 전투 입장 관련 코드들은 싹다 없애줘(테스트용이랑 고대 대탑 입장 등, 전투 관련 코드는 남겨둘 것).
	       전투 입장 코드 너가 다시 짜줘. 디버깅 목적으로 짜는거니까, 웬만한 기능은 다 넣어주고.
	       레벨업 UI같은 것도 너가 그려줘."

	예전 `TowerService`(탑 입장·등반실·재접속 이어하기·개발용 OP 입장)는 지웠다. 전투 판정 쪽
	(GridAction: 이동·스킬·회피 대기열)은 그대로 옮겨 왔다 — 판정은 여전히 `GridBattle` 이 한다.

	--------------------------------------------------------------------------
	입장 길
	  1. F2 패널의 "전투 시작"  → 설정(적 편성·배율·전장)과 편성대로 시험 싸움. 카드를 넣어 볼 수 있다
	  2. 필드 만남 몹·들판 보스 자리 → 닿은 그 자리에서. 마지막 편성 + 장비로 싸운다
	  3. 탑(`TowerService`) → 하늘 전장에서 방 하나의 싸움. 끝나면 `Spec.OnEnd` 로 알린다
	탑의 카드는 탑 안에서만 쓴다(2026-12-18 사용자) — 2번은 카드를 빼고 연다. 레벨·스탯 포인트는 없앴다.

	전장
	  Sky    하늘 전장 칸(`SkyArena`) 하나를 배정. 남과 겹치지 않는다. 끝나면 원래 자리로 돌려보낸다
	  Field  지금 서 있는 곳(또는 만난 몹 자리)에 격자를 깐다. 지형 높이는 칸마다 맞춘다

	권한: Studio, 또는 이 게임의 주인(CreatorId). 서버가 판정한다 — 리모트는 누구나 쏠 수 있다.

	리모트
	  클라 → BattleAction {Kind=...}   서버 → BattleState (세션 전체, 표 하나)
	  클라 → GridAction   {Kind="Move"|"Skill"|"Dodge"}   서버 → GridState (GridBattle.Snapshot)
]]

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local AbilityCardDefinitions = require(ReplicatedStorage.Shared.AbilityCardDefinitions)
local BattleGrid = require(ReplicatedStorage.Shared.BattleGrid)
local BattleArena = require(ReplicatedStorage.Shared.BattleArena)
local BattleStatus = require(ReplicatedStorage.Shared.BattleStatus)
local CardEffects = require(ReplicatedStorage.Shared.CardEffects)
local CharacterDefinitions = require(ReplicatedStorage.Shared.CharacterDefinitions)
local ClassResources = require(ReplicatedStorage.Shared.ClassResources)
local CombatMotions = require(ReplicatedStorage.Shared.Combat.CombatMotions)
local WeaponDefinitions = require(ReplicatedStorage.Shared.Combat.WeaponDefinitions)
local EnemyDefinitions = require(ReplicatedStorage.Shared.EnemyDefinitions)
local Gear = require(ReplicatedStorage.Shared.Gear)
local FieldHealth = require(ReplicatedStorage.Shared.FieldHealth)
local GeoRules = require(ReplicatedStorage.Shared.GeoRules)
local GridBattle = require(ReplicatedStorage.Shared.GridBattle)
local GroggyGauge = require(ReplicatedStorage.Shared.GroggyGauge)
local PartyDefinitions = require(ReplicatedStorage.Shared.PartyDefinitions)
local Potions = require(ReplicatedStorage.Shared.Potions)
local PartyPresetStore = require(script.Parent.PartyPresetStore)
local SlimeMotions = require(ReplicatedStorage.Shared.Combat.Motions.Slime)
local PlayerProfile = require(ReplicatedStorage.Shared.PlayerProfile)
local SkyArena = require(ReplicatedStorage.Shared.SkyArena)
local TowerDefinitions = require(ReplicatedStorage.Shared.TowerDefinitions)

local VALID_GRADES: { [string]: boolean } = { Success = true, Partial = true, Fail = true }
local AUTO_QTE: { [string]: boolean } = { Off = true, Success = true, Partial = true, Fail = true }
-- 디버그 패널이 적는 적 체력·공격력의 상한
local MAX_FOE_STAT = 10000000
local MAX_ENEMIES = BattleGrid.DEFAULT_WIDTH * BattleGrid.DEFAULT_HEIGHT
-- 필드 만남 몹: 한 사람당 최대 수, 닿았다고 보는 거리
local MAX_ENCOUNTERS = 6
local TOUCH_RANGE = 5
-- 들판 몹 자리(태그 MobSpot) 속성 기본값
local SPOT_RESPAWN = 180
local SPOT_LEASH = 220
-- 시작에 실패했을 때 다시 시도하기까지(초)
local SPOT_RETRY = 5

-- 닿았나(필드 만남 몹과 몹 자리가 같이 쓴다). offset = 내 위치 − 몹 위치
local function touches(offset: Vector3): boolean
	return GeoRules.Touches(offset.X, offset.Y, offset.Z, TOUCH_RANGE)
end
-- 격자 가운데에서 아군·적 전열 칸까지(BattleArena: 중앙선 8 / 2 + 칸 반 3)
local FRONT_OFFSET = 7
-- 하늘 전장이 끝나면 쓰러짐 연출을 보여 준 뒤 돌려보낸다
local RETURN_DELAY = 3

export type Config = {
	Enemies: { string },
	Cells: { { number } },
	Healths: { number }, -- 적마다 따로 정한 체력·공격력(0 = 정의대로)
	Powers: { number },
	Freeze: boolean, -- 적이 행동하지 않음
	HealthScale: number,
	PowerScale: number,
	Arena: string, -- "Sky" | "Field"
	God: boolean,
	AllyDamageScale: number,
	NoCooldown: boolean,
	AutoQte: string, -- 클라이언트가 QTE 를 건너뛸 때 쓸 등급 ("Off" 면 직접)
	WeaponPower: number, -- 0 이면 직업 기본 무기(BasicPower)
}

export type ArenaInfo = {
	Kind: string,
	X: number,
	Y: number,
	Z: number,
	Yaw: number,
	Slot: number?,
	FlatY: number?,
	BaseY: number?,
	Theme: string?, -- 하늘 전장 배경(ArenaThemes 의 Id)
}

-- 싸움 하나를 여는 조건. 적을 안 정하면 F2 설정의 편성·배율
export type Spec = {
	FieldAt: CFrame?, -- 이 자리에서(필드). 없으면 Arena, 그것도 없으면 설정대로
	Arena: string?,
	Theme: string?,
	Enemies: { string }?,
	Mob: boolean?, -- 들판 몹 자리(배율은 TowerDefinitions.FIELD_*)
	Encounter: { Name: string, Enemies: { string }, HealthScale: number, PowerScale: number }?, -- 통째로 정한 편성(탑). F2 시험 설정(무적 등)도 안 먹인다
	Floor: number?,
	OnEnd: ((outcome: string, battle: GridBattle.State) -> ())?, -- 이기거나 지면 한 번. 그만두거나 나가면 안 부른다
	Trial: boolean?, -- 트라이얼(무적, 첫 턴 공짜 배치 없이 시작)
	Carry: PlayerProfile.Slot?, -- 필드에서 만난 싸움: 남은 체력을 이 칸에 적고, 동전으로 먼저 움직일 쪽을 정한다
}

export type Session = {
	Config: Config,
	Battle: GridBattle.State?,
	Threats: { any },
	Rng: Random,
	Arena: ArenaInfo?,
	ReturnCFrame: CFrame?,
	BattleSeq: number,
	SpectatePacket: any?,
	-- 파티 전투(2026-11-08): 이 전투가 파티 세션인가 · 턴 시작 뒤 서버가 순서대로 해소하는 중인가
	PartyMode: boolean?,
	LastParty: any?, -- 마지막으로 연 파티 편성 요청(재시작용)
	Turning: boolean?,
	OnEnd: ((string, GridBattle.State) -> ())?,
	Tower: boolean?, -- 지금 싸움이 탑의 싸움인가
	Trial: boolean?, -- 지금 싸움이 트라이얼인가
	Carry: PlayerProfile.Slot?, -- 끝나면 남은 체력을 적을 칸(필드에서 만난 싸움만)
	Coin: string?, -- 동전이 정한 먼저 움직이는 쪽 "Ally" | "Foe"(필드에서 만난 싸움만, 첫 턴에만 쓴다)
	FoeStruck: boolean?, -- 이번 턴 적이 이미 움직였나(예고를 지운다)
	-- 파티 명령이 거절된 까닭(다음 스냅샷에 실어 화면 기록 줄에 띄운다)
	Notice: string?,
}

-- 트라이얼(조작 연습): 붙어 선 네 명과 잘 안 쓰러지는 슬라임 하나(둘이면 발걸음 셋으로 다 못 피하는 판이 많다). 과제 목록은 클라이언트 TrialUi
local TRIAL_UNITS = {
	{ ClassId = "WallMason", X = 3, Y = 1, Cards = {} },
	{ ClassId = "Pulsar", X = 2, Y = 2, Cards = {} },
	{ ClassId = "Musician", X = 3, Y = 2, Cards = {} },
	{ ClassId = "Quasar", X = 2, Y = 3, Cards = {} },
}
local TRIAL_FOES = { Name = "트라이얼", Enemies = { "Slime" }, HealthScale = 200, PowerScale = 0.2 }

local BattleService = {}
BattleService.__index = BattleService

-- 2026-10-30 사용자: "내가 테스트 돌릴 땐 QTE 자동 성공, 무적, 쿨0턴, 적 체력 10배 상시로" — Studio 에서만 처음부터 켠다
-- (퍼블리시된 서버는 IsStudio 가 거짓이라 그대로). F2 패널에서 끌 수 있다.
local STUDIO_TEST = RunService:IsStudio()

local function defaultConfig(): Config
	return {
		Enemies = { "Slime" },
		Cells = {},
		Healths = {},
		Powers = {},
		Freeze = false,
		HealthScale = if STUDIO_TEST then 10 else 1,
		PowerScale = 1,
		Arena = "Sky",
		God = STUDIO_TEST,
		AllyDamageScale = 1,
		NoCooldown = STUDIO_TEST,
		AutoQte = if STUDIO_TEST then "Success" else "Off",
		WeaponPower = 0,
	}
end

--[[
	returnHome: 전투가 끝난 사람을 세계로 돌려보낼 때(하늘 전장에서 원래 자리를 모를 때) 부르는 함수.
	보통은 전투 직전 자리(ReturnCFrame)로 돌려보내고, 그게 없을 때만 스폰으로 보낸다.
	profileOf: 저장본 — 장비·필드 편성·이어지는 체력·연 직업(아직 못 읽었으면 nil — 장비 없이, 기본 편성, 늘 가득). save: 저장본을 고친 뒤 저장 예약.
]]
function BattleService.new(remotes: Folder, returnHome: ((Player) -> ())?, profileOf: ((Player) -> PlayerProfile.Profile?)?, save: ((Player) -> ())?)
	local self = setmetatable({}, BattleService)
	self.Remotes = remotes
	self.ReturnHome = returnHome
	self.ProfileOf = profileOf
	self.Save = save
	self.Sessions = {} :: { [Player]: Session }
	-- 하늘 전장 칸 배정(두 방향: 칸 → 사람, 사람 → 칸)
	self.Slots = {} :: { [number]: Player }
	self.PlayerSlot = {} :: { [Player]: number }
	self:_buildSkyArenas()

	local encounters = workspace:FindFirstChild("BattleEncounters")
	if encounters then
		encounters:Destroy()
	end
	encounters = Instance.new("Folder")
	encounters.Name = "BattleEncounters"
	encounters.Parent = workspace
	self.Encounters = encounters
	-- 몹 자리: 사람마다 따로 보이고(마커), 싸운 뒤 쉰다(서버가 정함)
	self.SpotMarkers = setmetatable({}, { __mode = "k" }) :: { [Player]: { [Instance]: BasePart } }
	self.SpotRest = setmetatable({}, { __mode = "k" }) :: { [Player]: { [Instance]: number } }
	self.SpotOf = setmetatable({}, { __mode = "k" }) :: { [Instance]: Instance }

	-- 만남 몹에 닿았는지 · 들판 보스 자리에 들어왔는지 0.2초마다 본다(Touched 는 고정 파트끼리 안 뜨고, 스치기만 해도 여러 번 뜬다)
	self.BossInside = setmetatable({}, { __mode = "k" }) :: { [Player]: { [Instance]: boolean } }
	task.spawn(function()
		while self.Encounters.Parent do
			self:_syncSpots()
			self:_checkEncounters()
			self:_checkBossTriggers()
			task.wait(0.2)
		end
	end)
	return self
end

--=== 권한 ===--

--[[
	2026-09-29 요청: "F2에서 쓸 수 있는 모든 행동 권한을 모든 유저가" — 아직 템도 없어 게임을 파악해 보는 게 중요하다.
	디버그 행동은 전부 그 사람 자기 세션(자기 전투·레벨·카드)에만 걸리므로 모두에게 연다.
	정식 출시 전에 false 로 돌리면 예전처럼 Studio·게임 주인만.
]]
local OPEN_DEBUG_TO_ALL = true

function BattleService:CanDebug(player: Player): boolean
	if OPEN_DEBUG_TO_ALL or RunService:IsStudio() then
		return true
	end
	return game.CreatorType == Enum.CreatorType.User and player.UserId == game.CreatorId
end

--=== 하늘 전장 ===--

--[[
	하늘에 전장 바닥을 SLOT_COUNT 개 지어 둔다. 전투 중엔 캐릭터를 고정하지만 끝난 뒤 잠깐은
	풀어 주므로 발판이 있어야 떨어지지 않는다. 난간은 반투명(카메라 시야를 가리지 않게).
]]
function BattleService:_buildSkyArenas()
	for _, name in { "SkyArenas", "TowerChambers" } do
		local previous = workspace:FindFirstChild(name)
		if previous then
			previous:Destroy()
		end
	end
	local folder = Instance.new("Folder")
	folder.Name = "SkyArenas"
	folder.Parent = workspace
	for index = 1, SkyArena.SLOT_COUNT do
		local origin = SkyArena.SlotOrigin(index)
		local floor = Instance.new("Part")
		floor.Name = string.format("Arena%02d", index)
		floor.Anchored = true
		floor.Size = Vector3.new(SkyArena.FLOOR_LENGTH, SkyArena.FLOOR_THICKNESS, SkyArena.FLOOR_WIDTH)
		-- 윗면이 정확히 ZONE_Y. 격자 타일이 이 면을 레이캐스트로 찾는다.
		floor.Position = Vector3.new(origin.X, origin.Y - SkyArena.FLOOR_THICKNESS / 2, origin.Z)
		floor.Color = Color3.fromRGB(38, 32, 52)
		floor.Material = Enum.Material.Slate
		-- 2026-12-27: 싸우는 내내 배경(ArenaScenery)이 대신하므로 늘 안 보인다. 켜 두면 필드에서 하늘에 떠 있는 조각 줄로 보였다
		floor.Transparency, floor.CastShadow = 1, false
		floor.TopSurface = Enum.SurfaceType.Smooth
		floor.Parent = folder
		local rails = {
			{ Vector3.new(SkyArena.FLOOR_LENGTH, 8, 2), Vector3.new(0, 4, SkyArena.FLOOR_WIDTH / 2) },
			{ Vector3.new(SkyArena.FLOOR_LENGTH, 8, 2), Vector3.new(0, 4, -SkyArena.FLOOR_WIDTH / 2) },
			{ Vector3.new(2, 8, SkyArena.FLOOR_WIDTH), Vector3.new(SkyArena.FLOOR_LENGTH / 2, 4, 0) },
			{ Vector3.new(2, 8, SkyArena.FLOOR_WIDTH), Vector3.new(-SkyArena.FLOOR_LENGTH / 2, 4, 0) },
		}
		for railIndex, spec in rails do
			local rail = Instance.new("Part")
			rail.Name = string.format("Arena%02dRail%d", index, railIndex) -- 2026-11-06: 어느 전장 난간인지 이름으로 안다(클라가 2페이즈에 투명하게)
			rail.Anchored = true
			rail.Size = spec[1]
			rail.Position = Vector3.new(origin.X, origin.Y, origin.Z) + spec[2]
			rail.Color = Color3.fromRGB(120, 96, 170)
			rail.Material = Enum.Material.Neon
			rail.Transparency, rail.CastShadow = 1, false
			rail.Parent = folder
		end
	end
end

function BattleService:_allocateSlot(player: Player): number?
	local existing = self.PlayerSlot[player]
	if existing then
		return existing
	end
	for index = 1, SkyArena.SLOT_COUNT do
		if not self.Slots[index] then
			self.Slots[index] = player
			self.PlayerSlot[player] = index
			return index
		end
	end
	return nil
end

function BattleService:_freeSlot(player: Player)
	local index = self.PlayerSlot[player]
	if index then
		self.Slots[index] = nil
		self.PlayerSlot[player] = nil
	end
end

local function rootOf(player: Player): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

-- 캐릭터·전장·만남 몹을 빼고 아래로 쏴 땅 높이를 찾는다
--[[
	전장을 평평한 한 판으로(2026-09-29). 칸 자리 땅을 모두 재서 판 높이(FlatY)와 받침 바닥(BaseY)을 정한다.
	서버가 한 번 정해 BattleState.Arena 로 보내므로 싸우는 사람과 구경하는 사람이 같은 판을 그린다.
]]
function BattleService:_levelArena(arena: any)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local ignore: { Instance } = { self.Encounters }
	for _, other in Players:GetPlayers() do
		if other.Character then
			table.insert(ignore, other.Character)
		end
	end
	params.FilterDescendantsInstances = ignore
	local layout = BattleArena.NewLayout(CFrame.new(arena.X, arena.Y, arena.Z) * CFrame.Angles(0, arena.Yaw or 0, 0))
	layout.RayHeight = if arena.Kind == "Field" then 14 else 30
	local top, bottom = BattleArena.StageHeight(layout, BattleGrid.DEFAULT_WIDTH, BattleGrid.DEFAULT_HEIGHT, params)
	arena.FlatY = top + 0.05
	arena.BaseY = bottom
end

function BattleService:_groundY(position: Vector3): number
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local ignore: { Instance } = { self.Encounters }
	for _, other in Players:GetPlayers() do
		if other.Character then
			table.insert(ignore, other.Character)
		end
	end
	params.FilterDescendantsInstances = ignore
	local hit = workspace:Raycast(position + Vector3.new(0, 30, 0), Vector3.new(0, -200, 0), params)
	return if hit then hit.Position.Y else position.Y - 3
end

--=== 세션 ===--

function BattleService:_slot(player: Player): PlayerProfile.Slot?
	local profile = self.ProfileOf and self.ProfileOf(player)
	return if profile then PlayerProfile.ActiveSlot(profile) else nil
end

-- 쓸 수 있는 직업인가(조건부 직업은 열었거나 디버그 권한이 있어야)
function BattleService:_canUse(player: Player, classId: string): boolean
	return self:CanDebug(player) or CharacterDefinitions.IsUnlocked(classId, self.ProfileOf and self.ProfileOf(player))
end

function BattleService:_session(player: Player): Session
	local session = self.Sessions[player]
	if not session then
		session = {
			Config = defaultConfig(),
			Battle = nil,
			Threats = {},
			Rng = Random.new(os.clock() * 1000 + player.UserId),
			Arena = nil,
			ReturnCFrame = nil,
			BattleSeq = 0,
			PartyMode = false,
			Turning = false,
		}
		self.Sessions[player] = session
	end
	return session
end

--=== 보내기 ===--

function BattleService:_publish(player: Player, message: string?)
	local session = self:_session(player)
	local config = session.Config

	local classes = {}
	-- 주인공(고를 수 있는 직업 목록 밖): 안 넣어도 된다(2026-12-19). 창이 직업 목록에서 거른다(Protagonist = true)
	local hero = CharacterDefinitions.Get("Protagonist")
	table.insert(classes, { Id = hero.Id, Name = hero.Name, Role = hero.Role, Color = hero.Color, BasicPower = hero.BasicPower, Conditional = false, Protagonist = true })
	for _, definition in CharacterDefinitions.All() do
		table.insert(classes, {
			Id = definition.Id,
			Name = definition.Name,
			Role = definition.Role,
			Color = definition.Color,
			BasicPower = definition.BasicPower,
			-- 조건부 획득(조율자·청의 검사): 디버그 패널에 자물쇠를 그린다. 디버그 권한이 있으면 그대로 고를 수 있다
			Conditional = definition.Conditional == true,
			Hall = definition.Hall,
		})
	end

	-- 편성 창: 쓸 수 있는가 · 필드에서 이어지는 체력
	local slot = self:_slot(player)
	for _, class in classes :: { any } do
		class.Open = self:_canUse(player, class.Id)
		class.MaxHealth = Gear.Sheet(class.Id, if slot then slot.Items else {}).Health
		class.Health = FieldHealth.Of(if slot then slot.Hp else {}, class.Id, class.MaxHealth)
	end
	self.Remotes.BattleState:FireClient(player, {
		CanDebug = self:CanDebug(player),
		Config = config,
		Classes = classes,
		EnemyTypes = (function()
			local list = {}
			for _, enemy in EnemyDefinitions.All() do
				table.insert(list, { Id = enemy.Id, Name = enemy.Name, MaxHealth = enemy.MaxHealth, Power = enemy.Power })
			end
			return list
		end)(),
		InBattle = session.Battle ~= nil,
		InTower = session.Battle ~= nil and session.Tower == true,
		Arena = session.Arena,
		BattleSeq = session.BattleSeq,
		Encounters = self:_encounterCount(player),
		Party = self:_fieldParty(player),
		Potions = if slot then slot.Potions else {},
		Message = message,
	})
end

--[[
	전투 스냅샷. threats 는 이번에 아군을 노리는 적(회피 QTE 대기열의 맨 앞 하나).
	**항상 표 하나** — 경로마다 모양이 다르면 클라이언트가 그걸 다 갈라야 한다.
]]
function BattleService:_publishBattle(player: Player, threats: { any }?)
	local session = self:_session(player)
	if not session.Battle then
		self.Remotes.GridState:FireClient(player, nil)
		self:_publishSpectate(player, nil)
		return
	end
	local snapshot = GridBattle.Snapshot(session.Battle)
	snapshot.Threats = threats or {}
	snapshot.AutoQte = session.Config.AutoQte
	snapshot.BattleSeq = session.BattleSeq
	if session.PartyMode then
		-- 파티 전투: 화면이 파티 UI 로 갈리는 표지 · 턴 진행 중 · 유닛마다 이번 스킬의 범위 미리보기(유도 반영)
		snapshot.PartyMode = true
		snapshot.Turning = session.Turning == true
		snapshot.Trial = session.Trial or nil
		snapshot.Preview = self:_partyPreview(session.Battle)
		snapshot.Coin = session.Coin
		if session.FoeStruck then
			snapshot.Planned, snapshot.ThreatCells = {}, {}
		end
		snapshot.Notice = session.Notice
		session.Notice = nil
	end
	self.Remotes.GridState:FireClient(player, snapshot)
	self:_publishSpectate(player, snapshot)
end

--[[
	관전(2026-09-29 요청: 다른 플레이어가 전투하는 모습이 보이게).
	싸우는 사람의 전투는 그 사람 클라이언트에서만 그려져 남에게는 아무것도 안 보였다(슬라임·칸은 클라이언트 것,
	관절 움직임도 복제되지 않음). 그래서 스냅샷에서 **보는 데 필요한 것만** 추려 다른 모두에게 보낸다.
	받는 쪽(BattleSpectator)이 같은 연출기로 칸·슬라임·싸우는 사람 인형을 그린다. snapshot 이 nil 이면 끝.
]]
local function spectatePacket(player: Player, session: Session, snapshot: any): any
	local units = {}
	for id, u in snapshot.Units do
		units[id] = {
			Name = u.Name, Side = u.Side, X = u.X, Y = u.Y, GridSide = u.GridSide, Alive = u.Alive,
			Health = u.Health, MaxHealth = u.MaxHealth, Stunned = u.Stunned,
			-- 파티: 아군 유닛마다 직업(관전 화면이 유닛마다 인형을 세운다)
			ClassId = u.ClassId,
			-- 전쟁광: 폭동이면 버스터를 든다(WeaponDefinitions.ForState)
			Stacks = u.Stacks and { Riot = u.Stacks.Riot },
			-- 소환 유닛(퍼펫, 2026-11-29): 관전 화면도 같은 반투명 인형으로 그린다
			Summon = u.Summon, Owner = u.Owner,
			-- 보스 부위(디버그): 관전하는 쪽도 같은 몸을 그린다
			Part = u.Part, Cells = u.Cells,
		}
	end
	-- 보스 판(구경하는 쪽도 칸마다 무슨 칸인지 보이게): 버프·버그·회복, 검은 칸, 이번 턴 예고 칸
	local board = nil
	if snapshot.Boss then
		-- 이번 턴 검수 예고 칸(서브코어-삭제가 부서지면 코어가 잇는다 — 판 상태에서 바로 읽는다)
		local pending = snapshot.Boss.DeleteCells or {}
		board = { Deleted = snapshot.Boss.Deleted, Mods = snapshot.Boss.Mods, Pending = pending }
	end
	return {
		UserId = player.UserId,
		Seq = session.BattleSeq,
		Arena = session.Arena,
		Board = board,
		ClassId = snapshot.AllyClassId,
		-- 칼리스토 페이즈(관전 화면 모습 · 전투 칸 위에 선 구경꾼의 배경 우주)
		CallistoPage = snapshot.Callisto and snapshot.Callisto.Page,
		Units = units,
		Events = snapshot.Events,
		Outcome = snapshot.Outcome,
	}
end

function BattleService:_publishSpectate(player: Player, snapshot: any?)
	local session = self.Sessions[player]
	local packet = if snapshot and session and session.Arena
		then spectatePacket(player, session, snapshot)
		else { UserId = player.UserId, Seq = session and session.BattleSeq or 0 }
	if session then
		session.SpectatePacket = if snapshot then packet else nil
	end
	-- 시험: workspace 속성 SpectateSelf = true 면 싸우는 사람에게도 보내 옆에 관전 화면을 한 벌 더 그린다(혼자 확인용)
	local selfTest = workspace:GetAttribute("SpectateSelf") == true
	for _, other in Players:GetPlayers() do
		if other ~= player or selfTest then
			self.Remotes.BattleSpectate:FireClient(other, packet)
		end
	end
end

--=== 설정 ===--

local function clampNumber(value: any, lo: number, hi: number, fallback: number): number
	local n = tonumber(value)
	if not n or n ~= n then
		return fallback
	end
	return math.clamp(n, lo, hi)
end

-- 클라이언트가 보낸 설정 조각을 **검사해서** 받는다. 모르는 칸·틀린 값은 버린다.
function BattleService:_applyConfig(player: Player, patch: any): string?
	if typeof(patch) ~= "table" then
		return nil
	end
	local session = self:_session(player)
	local config = session.Config

	if type(patch.Enemies) == "table" then
		local list = {}
		for _, id in patch.Enemies do
			if type(id) == "string" and EnemyDefinitions.IsValid(id) and #list < MAX_ENEMIES then
				table.insert(list, id)
			end
		end
		if #list > 0 then
			config.Enemies = list
			config.Healths, config.Powers = {}, {}
			-- 칸 지정이 적 수보다 많으면 자른다
			while #config.Cells > #list do
				table.remove(config.Cells)
			end
		end
	end
	if type(patch.Cells) == "table" then
		local cells = {}
		local used: { [string]: boolean } = {}
		for _, cell in patch.Cells do
			if type(cell) == "table" and #cells < #config.Enemies then
				local x = math.floor(clampNumber(cell[1], 1, BattleGrid.DEFAULT_WIDTH, 1))
				local y = math.floor(clampNumber(cell[2], 1, BattleGrid.DEFAULT_HEIGHT, 1))
				local key = x .. "," .. y
				if not used[key] then
					used[key] = true
					table.insert(cells, { x, y })
				end
			end
		end
		config.Cells = cells
	end
	-- 디버그 패널의 적 편성: { { Id, X, Y, Health?, Power? } } 를 통째로 바꾼다(체력·공격력 0 = 정의대로)
	if type(patch.Foes) == "table" then
		local ids, cells, healths, powers = {}, {}, {}, {}
		for _, foe in patch.Foes do
			if type(foe) == "table" and type(foe.Id) == "string" and EnemyDefinitions.IsValid(foe.Id) and #ids < MAX_ENEMIES then
				table.insert(ids, foe.Id)
				table.insert(cells, { math.floor(clampNumber(foe.X, 1, BattleGrid.DEFAULT_WIDTH, 1)), math.floor(clampNumber(foe.Y, 1, BattleGrid.DEFAULT_HEIGHT, 1)) })
				table.insert(healths, math.floor(clampNumber(foe.Health, 0, MAX_FOE_STAT, 0)))
				table.insert(powers, math.floor(clampNumber(foe.Power, 0, MAX_FOE_STAT, 0)))
			end
		end
		if #ids > 0 then
			config.Enemies, config.Cells, config.Healths, config.Powers = ids, cells, healths, powers
		end
	end
	if type(patch.Freeze) == "boolean" then
		config.Freeze = patch.Freeze
	end
	if patch.HealthScale ~= nil then
		config.HealthScale = clampNumber(patch.HealthScale, 0.001, 50, config.HealthScale)
	end
	if patch.PowerScale ~= nil then
		config.PowerScale = clampNumber(patch.PowerScale, 0, 50, config.PowerScale)
	end
	if patch.Arena == "Sky" or patch.Arena == "Field" then
		config.Arena = patch.Arena
	end
	if type(patch.God) == "boolean" then
		config.God = patch.God
	end
	if patch.AllyDamageScale ~= nil then
		config.AllyDamageScale = clampNumber(patch.AllyDamageScale, 0, 100, config.AllyDamageScale)
	end
	if type(patch.NoCooldown) == "boolean" then
		config.NoCooldown = patch.NoCooldown
	end
	if type(patch.AutoQte) == "string" and AUTO_QTE[patch.AutoQte] then
		config.AutoQte = patch.AutoQte
	end
	if patch.WeaponPower ~= nil then
		config.WeaponPower = math.floor(clampNumber(patch.WeaponPower, 0, 5000, config.WeaponPower))
	end

	-- 전투 중이면 판정 쪽 디버그 깃발은 바로 먹인다(편성·직업은 다음 전투부터)
	if session.Battle and not session.Tower then
		session.Battle.Debug = {
			God = config.God,
			AllyDamageScale = config.AllyDamageScale,
			NoCooldown = config.NoCooldown,
			Freeze = config.Freeze,
			AutoDodge = config.AutoQte ~= "Off",
		}
	end
	return nil
end

--=== 전투 시작·끝 ===--

-- 싸움 하나를 연다. members: 파티(_buildParty · TowerRun.Members 가 만든 GridBattle.PartyMember 목록)
function BattleService:StartBattle(player: Player, members: { GridBattle.PartyMember }, spec: Spec): (boolean, string?)
	local session = self:_session(player)
	local root = rootOf(player)
	if not root then
		return false, "캐릭터가 없습니다."
	end
	if session.Battle then
		return false, "이미 전투 중입니다."
	end
	local config = session.Config
	local fieldAt = spec.FieldAt

	-- 전장
	local arenaKind = if fieldAt then "Field" else spec.Arena or config.Arena
	if arenaKind == "Sky" then
		local slot = self:_allocateSlot(player)
		if not slot then
			return false, "하늘 전장이 모두 찼습니다. 필드 전장을 쓰세요."
		end
		local origin = SkyArena.SlotOrigin(slot)
		session.Arena = { Kind = "Sky", X = origin.X, Y = origin.Y, Z = origin.Z, Yaw = 0, Slot = slot, Theme = spec.Theme }
		-- 방금 끝난 싸움의 하늘 칸에 아직 서 있으면 적어 둔 돌아갈 자리를 그대로 쓴다
		if root.Position.Y < SkyArena.ZONE_Y - 100 then
			session.ReturnCFrame = root.CFrame
		end
		local stand = SkyArena.SlotStand(slot)
		local position = Vector3.new(stand.X, stand.Y + 4, stand.Z)
		local character = player.Character :: Model
		character:PivotTo(CFrame.lookAt(position, Vector3.new(origin.X + 20, position.Y, origin.Z)))
	else
		-- 필드로 가면 잡아 둔 하늘 칸은 놓는다
		self:_freeSlot(player)
		-- 격자 가운데: 만남 몹이면 몹 쪽 전열이 몹 자리에 오게, 아니면 내 앞
		local center: Vector3
		local facing: Vector3
		if fieldAt then
			facing = fieldAt.LookVector
			center = fieldAt.Position - facing * FRONT_OFFSET
		else
			local look = Vector3.new(root.CFrame.LookVector.X, 0, root.CFrame.LookVector.Z)
			facing = if look.Magnitude > 0.01 then look.Unit else Vector3.new(1, 0, 0)
			center = root.Position + facing * FRONT_OFFSET
		end
		local y = self:_groundY(center)
		-- 오른쪽(+X, 적 진영)이 facing 을 보게: CFrame.Angles(0, yaw, 0).RightVector = (cos, 0, −sin)
		local yaw = math.atan2(-facing.Z, facing.X)
		session.Arena = { Kind = "Field", X = center.X, Y = y, Z = center.Z, Yaw = yaw, Slot = nil }
		session.ReturnCFrame = nil
	end
	self:_levelArena(session.Arena)

	-- 들판 몹 자리의 보스는 제 체력(FIELD_BOSS)으로 싸운다(탑 밖 보스 체력에 들판 배율까지 곱하면 못 이긴다)
	local fieldHealths: { number } = {}
	for index, id in if spec.Mob then spec.Enemies or {} else {} do
		fieldHealths[index] = TowerDefinitions.FIELD_BOSS[id] or 0
	end
	local encounter: any = spec.Encounter
		or {
			Name = if spec.Enemies then (if spec.Mob then "들판 몹" else "들판 보스") elseif fieldAt then "필드 만남" else "시험 전투",
			Enemies = table.clone(spec.Enemies or config.Enemies),
			HealthScale = if spec.Mob then TowerDefinitions.FIELD_HEALTH else config.HealthScale,
			PowerScale = if spec.Mob then TowerDefinitions.FIELD_POWER else config.PowerScale,
			Cells = table.clone(config.Cells),
			-- 따로 정한 값은 패널이 짠 편성에만 붙는다(들판 몹·보스는 제 적 목록을 준다)
			Healths = if spec.Mob then fieldHealths elseif spec.Enemies then nil else table.clone(config.Healths),
			Powers = if spec.Enemies then nil else table.clone(config.Powers),
		}
	local built, result = pcall(GridBattle.NewParty, spec.Floor or 1, members, encounter, { Draw = true })
	if not built then
		-- 전장을 이미 깔았으니 되돌린다(하늘 칸을 놓고 원래 자리로)
		self:_freeSlot(player)
		session.Arena = nil
		local back = session.ReturnCFrame
		session.ReturnCFrame = nil
		if back and player.Character then
			player.Character:PivotTo(back)
		end
		return false, tostring(result)
	end
	local battle: GridBattle.State = result :: any
	session.PartyMode = true
	session.Trial = spec.Trial == true
	session.Tower = spec.Encounter ~= nil and not session.Trial
	session.OnEnd = spec.OnEnd
	session.Carry = spec.Carry
	session.Coin = if spec.Carry then (if session.Rng:NextInteger(0, 1) == 1 then "Foe" else "Ally") else nil
	session.FoeStruck = false
	session.Turning = false
	if session.Trial then
		battle.Debug = { God = true, AllyDamageScale = 1, NoCooldown = false, Freeze = false, AutoDodge = false }
		battle.Turn = 2 -- 첫 턴은 배치가 공짜라 발걸음을 익힐 수 없다
	elseif not session.Tower and not session.Carry then -- 탑과 들판 싸움엔 F2 시험 설정(무적 등)을 안 먹인다
		battle.Debug = { God = config.God, AllyDamageScale = config.AllyDamageScale, NoCooldown = config.NoCooldown, Freeze = config.Freeze, AutoDodge = config.AutoQte ~= "Off" }
	end
	session.Battle = battle
	session.Threats = {}
	session.BattleSeq += 1
	-- 첫 턴부터 예고가 보여야 라인을 보고 자리를 잡는다
	GridBattle.EnemyPlan(battle, function()
		return session.Rng:NextNumber()
	end)
	if session.Trial then
		self:_refillTrial(session, true)
	end
	self:_publish(player, string.format("전투를 시작합니다 (%s).", encounter.Name))
	self:_publishBattle(player)
	return true, nil
end

-- 트라이얼: 다음 과제를 할 수 있게 발걸음(과 패)을 다시 채운다
function BattleService:_refillTrial(session: Session, cards: boolean)
	if session.Trial and session.Battle and not session.Turning then
		GridBattle.PracticeRefill(session.Battle, function()
			return session.Rng:NextNumber()
		end, cards)
	end
end

-- 전투를 치운다. 하늘 전장이었으면 잠시 뒤 원래 자리로.
--[[
	필드에서 만난 싸움이 끝나면(이기든 지든 그만두든 나가든) 남은 체력을 저장 칸에 적는다.
	지면(주인공이 쓰러지거나 모두 쓰러짐) 주인공의 죽음 = 저승인데 저승 지도가 아직 없다.
	ponytail: 저승이 생길 때까지 모두 나은 채 처음 자리로 돌려보낸다
]]
function BattleService:_carryHealth(player: Player, session: Session)
	local slot, battle = session.Carry, session.Battle
	session.Carry = nil
	if not slot or not battle then
		return
	end
	if battle.Outcome == "Defeat" then
		slot.Hp = {}
		if self.ReturnHome then
			task.delay(RETURN_DELAY, function()
				if player.Parent and not session.Battle then
					self.ReturnHome(player)
				end
			end)
		end
	else
		slot.Hp = FieldHealth.After(slot.Hp, battle.Units)
	end
	if self.Save then
		self.Save(player)
	end
end

-- 편성한 유닛에게 포션 한 병
function BattleService:UsePotion(player: Player, id: any, classId: any): string?
	local slot = self:_slot(player)
	if not slot then
		return "저장본을 아직 읽지 못했습니다."
	elseif self:_session(player).Battle then
		return "전투 중에는 쓸 수 없습니다."
	end
	for _, member in self:_fieldMembers(player) or {} do
		if member.ClassId == classId then
			local why = Potions.Use(slot.Potions, slot.Hp, id, member.ClassId, member.Health)
			if not why and self.Save then
				self.Save(player)
			end
			return why
		end
	end
	return "편성에 없는 유닛입니다."
end

-- 여관에서 쉬기: 모두 낫고 쓰러진 유닛도 일어난다
function BattleService:Rest(player: Player)
	local slot = self:_slot(player)
	if not slot or self:_session(player).Battle then
		return
	end
	slot.Hp = {}
	slot.Potions = Potions.Clean(nil) -- 얻는 경로가 생길 때까지 여관에서 채운다
	if self.Save then
		self.Save(player)
	end
	self:_publish(player)
end

function BattleService:_closeBattle(player: Player, delay: number)
	local session = self:_session(player)
	self:_carryHealth(player, session)
	session.Battle = nil
	session.OnEnd = nil
	session.Tower, session.Trial = false, false
	session.PartyMode = false
	session.Turning = false
	session.Threats = {}
	self:_publishBattle(player)
	local arena = session.Arena
	session.Arena = nil
	if arena and arena.Kind == "Sky" then
		local seq = session.BattleSeq
		task.delay(delay, function()
			-- 그 사이 새 전투를 시작했으면(재시작) 그 전투가 칸을 이어 쓴다 — 건드리지 않는다
			if not player.Parent or session.BattleSeq ~= seq or session.Battle then
				return
			end
			self:_freeSlot(player)
			local back = session.ReturnCFrame
			session.ReturnCFrame = nil
			local character = player.Character
			if back and character then
				character:PivotTo(back)
			elseif self.ReturnHome then
				self.ReturnHome(player)
			end
		end)
	end
end

function BattleService:_settle(player: Player): boolean
	local session = self:_session(player)
	local battle = session.Battle
	if not battle then
		return false
	end
	if battle.Outcome == "Victory" or battle.Outcome == "Defeat" then
		-- 마지막 일격을 그릴 수 있게 끝나기 직전 상태를 먼저 보낸다
		self:_publishBattle(player)
		local onEnd = session.OnEnd
		self:_closeBattle(player, RETURN_DELAY)
		self:_publish(player, if battle.Outcome == "Victory" then "이겼습니다." else "졌습니다.")
		if onEnd then
			onEnd(battle.Outcome, battle)
		end
		return true
	end
	return false
end

--=== 적 공격 대기열 ===--

-- 이번 턴에 아군을 실제로 노린 적을 줄 세운다(라인이 어긋난 적은 빠진다 — 비켜서면 빗나간다)
function BattleService:_queueThreats(player: Player)
	local session = self:_session(player)
	local battle = session.Battle
	if not battle then
		return
	end
	local threats = {}
	-- 보스 부위는 한 턴에 두 번 행동할 수 있다(3페이즈~) — 몇 번째 계획인지(PlanIndex)를 같이 줄 세운다
	for _, t in GridBattle.PlannedThreatList(battle) do
		local enemy = t.Unit
		local foeSkill = GridBattle.EnemySkill(enemy, t.Index)
		-- 2026-11-06 칼리스토 개선안 4절: 연타 QTE 를 하나로 합치는 기술(ChainQte)은 같은 적의 이어지는 예고를 맨 앞 줄 하나(Chain = 비트 수)로 묶는다
		local head = threats[#threats]
		if foeSkill.ChainQte and head and head.Id == enemy.Id and head.SkillId == foeSkill.Id and head.Chain then
			head.Chain += 1
			table.insert(threats, { Id = enemy.Id, PlanIndex = t.Index, Name = enemy.Name, SkillId = foeSkill.Id, SkillName = foeSkill.Name, Unavoidable = false, Tail = true })
			continue
		end
		table.insert(threats, {
			Id = enemy.Id,
			PlanIndex = t.Index,
			Name = enemy.Name,
			SkillId = foeSkill.Id,
			SkillName = foeSkill.Name,
			-- 보스 스킬 방어 규칙(회피만 / 회피·가드 불가). 판정은 서버가 강제하고, 클라이언트는 QTE 표시만 바꾼다
			DodgeOnly = foeSkill.DodgeOnly == true,
			GuardOnly = foeSkill.GuardOnly == true,
			Unavoidable = GridBattle.IsUnavoidable(battle, foeSkill),
			Chain = if foeSkill.ChainQte and not GridBattle.IsUnavoidable(battle, foeSkill) then 1 else nil,
			Same = foeSkill.SameGrade == true, -- 트로히아: QTE 한 번의 등급을 모든 타에
		})
	end
	session.Threats = threats
	self:_pumpThreats(player)
end

-- 남은 적이 있으면 하나만 내려보내고, 다 끝났으면 턴을 마무리하고 다음 턴 예고
function BattleService:_pumpThreats(player: Player)
	local session = self:_session(player)
	local battle = session.Battle
	if not battle then
		return
	end
	local queue = session.Threats
	if #queue > 0 then
		self:_publishBattle(player, { queue[1] })
		return
	end
	GridBattle.EndTurn(battle)
	if self:_settle(player) then
		return
	end
	GridBattle.EnemyPlan(battle, function()
		return session.Rng:NextNumber()
	end)
	self:_publishBattle(player)
end

--=== 파티 전투 (2026-11-08, 파티전투_사양.md) ===--
--[[
	파티 세션: BattleAction StartParty 로 연다. 한 턴은 클라이언트가 GridAction 으로 준비하고(Place · Choose · Homing)
	BeginTurn 을 보내면 서버가 순서대로 해소한다 — 유닛 하나씩 ResolveUnitSkill → 매번 스냅샷을 보내고 연출 길이만큼 기다린다 →
	ResolveEnemyPhase → EndTurn → EnemyPlan → 준비 단계 스냅샷. QTE 는 없다(등급은 엔진이 정한다).
	연출 길이는 모션 Duration 으로 어림한다. 클라이언트는 연출을 대기열로 받아 겹치지 않게 틀므로 어림이 틀려도 순서는 지켜진다.
]]
local MIN_ACTION_SECONDS = 0.35
local ACTION_PAD = 0.7
local MAX_ACTION_SECONDS = 8
-- 이어 쓰는 스킬(전쟁광 탈류 → 헤베스 → 에스토카다)은 이을 수 있는 순간보다 이만큼 먼저 보낸다(네트워크 지연 몫). 클라이언트는 받아 두었다가 그 순간에 튼다
local LINK_LEAD = 0.45

-- StartParty 요청의 Party → GridBattle.PartyMember 목록. 틀리면 (nil, 사유)
-- cards: 편성의 카드를 들고 싸우나(F2 시험 싸움만 — 카드는 탑 안에서만 쓴다)
function BattleService:_buildParty(player: Player, party: any, cards: boolean, short: boolean?): ({ GridBattle.PartyMember }?, string?)
	local session = self:_session(player)
	if typeof(party) ~= "table" or typeof(party.Units) ~= "table" then
		return nil, "파티 정보가 없습니다."
	end
	local members: { GridBattle.PartyMember } = {}
	for _, unit in party.Units do
		if typeof(unit) ~= "table" or type(unit.ClassId) ~= "string" or not CharacterDefinitions.IsValid(unit.ClassId) then
			return nil, string.format("알 수 없는 직업입니다 (%s).", tostring(if typeof(unit) == "table" then unit.ClassId else unit))
		end
		local class = CharacterDefinitions.Get(unit.ClassId)
		if class.Conditional and not self:_canUse(player, class.Id) then
			return nil, string.format("%s — 아직 얻지 못한 직업입니다(조건부 획득).", class.Name)
		end
	end
	-- 카드·구성 검사는 프리셋 저장과 같은 함수 하나(PartyPresetStore.CleanUnits)
	local clean, why = PartyPresetStore.CleanUnits(PartyPresetStore.RealDeps(nil), party.Units, short)
	if not clean then
		return nil, why
	end
	-- 주인공이 있으면 첫 유닛("player" Id = 플레이어 자신의 캐릭터)이다. 없으면 편성 차례 그대로
	for index, unit in clean do
		if unit.ClassId == PartyDefinitions.PROTAGONIST_ID then
			table.insert(clean, 1, table.remove(clean, index) :: any)
			break
		end
	end
	local slot = self:_slot(player)
	local items = if slot then slot.Items else {}
	for _, unit in clean do
		local sheet = Gear.Sheet(unit.ClassId, items)
		local owned: { CardEffects.Owned } = {}
		for _, entry in if cards then unit.Cards else {} do
			local card = AbilityCardDefinitions.Get(entry.CardId) :: AbilityCardDefinitions.AbilityCard
			table.insert(owned, { CardId = card.Id, Grade = card.Grade, Level = entry.Level })
		end
		table.insert(members, {
			ClassId = unit.ClassId,
			X = unit.X,
			Y = unit.Y,
			Cards = owned,
			Name = CharacterDefinitions.Get(unit.ClassId).Name,
			Health = sheet.Health,
			Power = if session.Config.WeaponPower > 0 then session.Config.WeaponPower else sheet.Power,
			Stats = sheet.Stats,
			Faith = sheet.Faith,
		})
	end
	return members, nil
end

--[[
	BattleAction StartParty {Party = {Units = {{ClassId, X, Y, Cards = {{CardId, Level}}}}}, Config? = SetConfig 조각}
	구성(같은 직업 · 칸)을 PartyDefinitions.Validate 로 검사해 거절하면 BattleState.Message 로 까닭을 보낸다.
	이미 전투 중이면 닫고 다시 연다(Restart 와 같다).
]]
function BattleService:StartParty(player: Player, request: any): (boolean, string?)
	local session = self:_session(player)
	if typeof(request.Config) == "table" then
		self:_applyConfig(player, request.Config)
	end
	local members, why = self:_buildParty(player, request.Party, true)
	if not members then
		return false, why
	end
	if session.Battle then
		self:_closeBattle(player, 0)
	end
	session.LastParty = request.Party -- 재시작이 같은 편성으로 다시 연다
	return self:StartBattle(player, members, {})
end

-- 들판에 데려가는 유닛: 편성 창에서 정한 것(최소 인원은 정할 때만 따진다). 없거나 더는 못 쓰는 편성이면 기본 편성
function BattleService:_fieldMembers(player: Player): ({ GridBattle.PartyMember }?, string?)
	local slot = self:_slot(player)
	local party = PartyDefinitions.FieldParty({ Units = slot and slot.Party or {} }, function(classId)
		return self:_canUse(player, classId)
	end)
	return self:_buildParty(player, party, false, true)
end

-- 편성 창에서 정한 편성. 쓰러진 유닛이 있는 동안은 세 명이 안 돼도 된다
function BattleService:SetParty(player: Player, units: any): string?
	local slot = self:_slot(player)
	if not slot then
		return "저장본을 아직 읽지 못했습니다."
	elseif self:_session(player).Battle then
		return "전투 중에는 편성을 바꿀 수 없습니다."
	end
	local members, why = self:_buildParty(player, { Units = units }, false, FieldHealth.AnyDown(slot.Hp))
	if not members then
		return why
	end
	local party = {}
	for _, member in members do
		table.insert(party, { ClassId = member.ClassId, X = member.X, Y = member.Y })
	end
	slot.Party = party
	if self.Save then
		self.Save(player)
	end
	return nil
end

-- 필드 화면에 보일 편성: 싸울 때 순서대로 { ClassId, X, Y, Health, MaxHealth }(체력 0 = 쓰러짐)
function BattleService:_fieldParty(player: Player): { any }
	local members = self:_fieldMembers(player)
	local slot = self:_slot(player)
	local list = {}
	for _, member in PartyDefinitions.ActionOrder(members or {} :: any) do
		table.insert(list, { X = member.X, Y = member.Y, ClassId = member.ClassId, Health = FieldHealth.Of(if slot then slot.Hp else {}, member.ClassId, member.Health), MaxHealth = member.Health })
	end
	return list
end

-- 필드 몹 접촉·보스 자리가 여는 싸움: 편성 창에서 정한 편성, 카드 없이 장비만
-- mob = 들판 몹 자리: 시험 설정(F2) 배율 대신 TowerDefinitions.FIELD_* 를 쓴다
function BattleService:StartFieldBattle(player: Player, fieldAt: CFrame?, enemyIds: { string }?, mob: boolean?): (boolean, string?)
	local members, why = self:_fieldMembers(player)
	if not members then
		return false, why
	end
	-- 들판에서 만난 싸움만 체력이 이어진다(F2 로 여는 시험 싸움은 늘 가득)
	local slot = if fieldAt then self:_slot(player) else nil
	if slot then
		members = FieldHealth.Ready(slot.Hp, members)
		if #members == 0 then
			return false, "편성한 유닛이 모두 쓰러져 있습니다. 여관에서 쉬어야 합니다."
		end
	end
	return self:StartBattle(player, members :: { GridBattle.PartyMember }, { FieldAt = fieldAt, Enemies = enemyIds, Mob = mob, Carry = slot })
end

-- 준비 화면 미리보기: 살아 있는 아군마다 이번에 쓸 스킬(고른 것 → 기본 공격)이 칠할 칸(유도 반영)
function BattleService:_partyPreview(battle: GridBattle.State): any
	local preview = {}
	-- 카드 전투: 유닛마다 행동 칸에 넣은 첫 행동(없으면 칠하지 않음)
	local first: { [string]: string } = {}
	if battle.Draw then
		for _, action in GridBattle.CardsView(battle).Actions do
			if action.Kind == "Use" and action.Unit and action.SkillId and not first[action.Unit] then
				first[action.Unit] = action.SkillId
			end
		end
	end
	for _, unit in GridBattle.Allies(battle) do
		local skillId = if battle.Draw then first[unit.Id] else unit.Chosen or GridBattle.BasicSkillId(battle, unit.Id)
		local ok, view = false, nil
		if skillId then
			ok, view = pcall(GridBattle.PreviewCells, battle, unit.Id, skillId, nil)
		end
		if ok and view then
			preview[unit.Id] = view
		end
	end
	return preview
end

local function motionSeconds(motion: any, fallback: number): number
	return if type(motion) == "table" and type(motion.Duration) == "number" then motion.Duration else fallback
end

-- 적 스킬 모션 길이(칼리스토 → 슬라임 → 어림)
local function enemyMotionSeconds(unit: any, skillId: string): number
	if unit and unit.DefId == "Callisto" then
		local ok, motion = pcall(CombatMotions.Skill, "Callisto", skillId)
		return motionSeconds(if ok then motion else nil, 2.2)
	end
	return motionSeconds(SlimeMotions.Skills[skillId], 2)
end

-- 적 공격에서 때리는 순간까지의 초
local function volleyLead(skillId: string): number
	for _, ev in (SlimeMotions.Skills[skillId] or {} :: any).Events or {} do
		if ev.k == "Hit" then
			return ev.t
		end
	end
	return 1
end

local function weaponType(unit: any): string?
	return unit and unit.ClassId and WeaponDefinitions.Get(WeaponDefinitions.ForState(unit.ClassId, unit.Stacks)).Type
end

-- 방금 한 행동(since 뒤 사건)에 다음 행동이 이어 붙으면 다음을 보낼 때까지의 초. 이어 붙지 않으면 nil
-- (2026-12-25 사용자: 이어 쓰는데 자리로 돌아간다 — 모션 길이만큼 다 기다린 뒤 보내 이을 때를 놓치고 있었다)
function BattleService:_linkSeconds(battle: GridBattle.State, since: number, chained: boolean): number?
	local id, nextSkill = GridBattle.NextSkill(battle)
	local last = battle.Events[#battle.Events]
	if not id or not nextSkill or not last or last.Seq <= since or last.Kind ~= "Skill" or last.Actor ~= id then
		return nil
	end
	local unit = battle.Units[id]
	local at = CombatMotions.LinkAt(unit.ClassId or "", last.SkillId, nextSkill, weaponType(unit), chained)
	return at and math.max(at - LINK_LEAD, 0)
end

-- since 번호 뒤에 쌓인 사건을 연출하는 데 드는 초: 스킬 = 직업 모션, 적 공격 = 같은 적·같은 스킬 연속은 한 번(맞는 유닛이 여럿이어도 한 모션)
function BattleService:_eventsSeconds(battle: GridBattle.State, since: number): number
	local total, lastKey, last = 0, nil, 0
	for _, ev in battle.Events do
		if ev.Seq <= since then
			continue
		end
		if ev.Kind == "Skill" then
			local unit = battle.Units[ev.Actor]
			local ok, motion = pcall(CombatMotions.Skill, if unit then unit.ClassId or "" else "", ev.SkillId, weaponType(unit))
			total += motionSeconds(if ok then motion else nil, 1.6) + ACTION_PAD
			lastKey = nil
		elseif ev.Kind == "EnemyAttack" then
			local key = tostring(ev.Actor) .. ":" .. tostring(ev.SkillId)
			if key ~= lastKey then
				-- 앞 적이 때린 순간 다음 적이 덤빈다(BattleClient._pumpParty) — 마지막 것만 끝까지 기다린다
				total += volleyLead(ev.SkillId)
				last = enemyMotionSeconds(battle.Units[ev.Actor], ev.SkillId) + 0.5
				lastKey = key
			end
		end
	end
	return math.clamp(total + last, MIN_ACTION_SECONDS, MAX_ACTION_SECONDS)
end

-- 턴 시작: 행동 순서대로 한 명씩 해소(매번 발행하고 연출만큼 기다림) → 적 행동 → 턴 끝 → 다음 예고 → 준비 단계
function BattleService:_runPartyTurn(player: Player)
	local session = self:_session(player)
	local battle = session.Battle
	if not battle or not session.PartyMode or session.Turning then
		return
	end
	local ok, why = GridBattle.BeginTurn(battle)
	if not ok then
		session.Notice = why
		self:_publishBattle(player)
		return
	end
	session.Turning = true
	local seq = session.BattleSeq
	local function stale(): boolean
		return session.Battle ~= battle or session.BattleSeq ~= seq or player.Parent == nil
	end
	local function random(): number
		return session.Rng:NextNumber()
	end
	self:_publishBattle(player)
	task.spawn(function()
		local done, err = pcall(function()
			task.wait(0.4)
			-- 적 차례. 싸움이 끝났으면 true
			local function foes(): boolean
				local since = battle.EventSeq
				GridBattle.ResolveEnemyPhase(battle, random)
				session.FoeStruck = true
				if self:_settle(player) then
					return true
				end
				self:_publishBattle(player)
				task.wait(self:_eventsSeconds(battle, since))
				return stale()
			end
			-- 동전이 적 편이면 첫 턴만 적이 먼저 움직인다
			local foeFirst = session.Coin == "Foe" and battle.Turn == 1
			if foeFirst and foes() then
				return
			end
			local chained, ahead = false, 0
			while not stale() and battle.Outcome == "Ongoing" do
				local id = GridBattle.NextActor(battle)
				if not id then
					break
				end
				local since = battle.EventSeq
				if not GridBattle.ResolveUnitSkill(battle, id, random) then
					break
				end
				if self:_settle(player) then
					return
				end
				self:_publishBattle(player)
				local link = self:_linkSeconds(battle, since, chained)
				chained = link ~= nil
				if link then
					task.wait(link)
					ahead += LINK_LEAD
				else
					task.wait(self:_eventsSeconds(battle, since) + ahead) -- 당겨 보낸 몫을 여기서 갚는다
					ahead = 0
				end
			end
			if stale() or battle.Outcome ~= "Ongoing" then
				return
			end
			if not foeFirst and foes() then
				return
			end
			GridBattle.EndTurn(battle)
			session.FoeStruck = false
			if self:_settle(player) then
				return
			end
			GridBattle.EnemyPlan(battle, random)
			session.Turning = false
			self:_publishBattle(player)
		end)
		if not done then
			warn("[BattleService] 파티 턴 진행 오류:", err)
		end
		-- 오류로 멈췄으면 준비 단계로 되돌려 입력이 막히지 않게
		if session.Battle == battle and session.Turning and session.BattleSeq == seq then
			session.Turning = false
			session.FoeStruck = false
			battle.Round = { Phase = "Prepare", Order = {}, Next = 1 }
			self:_publishBattle(player)
		end
	end)
end

-- 파티 세션의 GridAction. Place{Id,X,Y,Push?} · UndoStep · TradeSteps · Cover{Id,On} · Choose{Id,SkillId|nil} · Homing{Id,On} · PickActor{Id=퍼펫티어,TargetId} · BeginTurn. 해소 중(Turning)에는 아무것도 못 바꾼다
-- 카드 전투(회사/카드전투_사양.md): PlayCard{Key} · MoveCard{Key,To} · KeepCard{Key} · Reroll{What} · ReturnCard{Index} · UseSkill{Id,SkillId} · Undo
local CARD_KINDS = { PlayCard = true, MoveCard = true, KeepCard = true, Reroll = true, ReturnCard = true, UseSkill = true, Undo = true, UndoStep = true, TradeSteps = true }
function BattleService:_handlePartyAction(player: Player, session: Session, battle: GridBattle.State, kind: string, request: any)
	if kind == "BeginTurn" then
		self:_runPartyTurn(player)
		return
	end
	if CARD_KINDS[kind] then
		if session.Turning then
			self:_publishBattle(player)
			return
		end
		local ok, why
		local key = math.floor(tonumber(request.Key) or 0)
		if kind == "PlayCard" then
			ok, why = GridBattle.PlayCard(battle, key)
		elseif kind == "MoveCard" then
			ok, why = GridBattle.MoveCard(battle, key, math.floor(tonumber(request.To) or 0))
		elseif kind == "KeepCard" then
			ok, why = GridBattle.KeepCard(battle, key)
		elseif kind == "Reroll" then
			ok, why = GridBattle.Reroll(battle, tostring(request.What), function()
				return session.Rng:NextNumber()
			end)
		elseif kind == "ReturnCard" then
			ok, why = GridBattle.ReturnCard(battle, math.floor(tonumber(request.Index) or 0))
		elseif kind == "UseSkill" then
			ok, why = GridBattle.UseSkill(battle, tostring(request.Id), tostring(request.SkillId))
		elseif kind == "UndoStep" then
			ok, why = GridBattle.UndoStep(battle)
		elseif kind == "TradeSteps" then
			ok, why = GridBattle.TradeSteps(battle)
		else
			ok, why = GridBattle.UndoAction(battle)
		end
		if not ok then
			session.Notice = why
		end
		self:_publishBattle(player)
		return
	end
	local id = if type(request.Id) == "string" then request.Id else nil
	if session.Turning or not id then
		self:_publishBattle(player)
		return
	end
	local ok, why = true, nil
	if kind == "Place" then
		-- 겹쳤을 때: Push = {Who, X, Y}(비켜설 유닛과 그 칸)
		local push = if type(request.Push) == "table"
			then { Who = tostring(request.Push.Who), X = math.floor(tonumber(request.Push.X) or 0), Y = math.floor(tonumber(request.Push.Y) or 0) }
			else nil
		ok, why = GridBattle.PlaceUnit(battle, id, math.floor(tonumber(request.X) or 0), math.floor(tonumber(request.Y) or 0), push)
	elseif kind == "Cover" then
		ok, why = GridBattle.SetCover(battle, id, request.On == true)
	elseif kind == "Choose" then
		ok, why = GridBattle.SetUnitSkill(battle, id, if type(request.SkillId) == "string" then request.SkillId else nil)
	elseif kind == "PickActor" then
		-- 퍼펫티어 패시브 `배우 선택`(2026-11-29): 자신 혹은 아군 한 명을 지목해 [마리오네트]로 묶는다(준비 단계)
		ok, why = GridBattle.PickActor(battle, id, if type(request.TargetId) == "string" then request.TargetId else "")
	elseif kind == "Homing" then
		ok, why = GridBattle.SetHoming(battle, id, request.On == true, if type(request.TargetId) == "string" then request.TargetId else nil)
	else
		return
	end
	if not ok then
		session.Notice = why
	end
	self:_publishBattle(player)
end

--=== 리모트: GridAction (전투 판정 — 예전 TowerService 에서 그대로 옮김) ===--

function BattleService:HandleGridAction(player: Player, request: any)
	if typeof(request) ~= "table" then
		return
	end
	local session = self:_session(player)
	local battle = session.Battle
	if not battle then
		return
	end
	local kind = tostring(request.Kind)

	if session.PartyMode then
		self:_handlePartyAction(player, session, battle, kind, request)
		return
	end

	if kind == "Move" then
		-- 스킬을 쓴 뒤(적 공격을 받는 중)에는 못 움직인다 — 끝날 칸을 바꿔 검수 칸·공격 범위를 속이지 못하게
		if #session.Threats > 0 or battle.Acted then
			self:_publishBattle(player)
			return
		end
		local ok, why = GridBattle.MoveAlly(battle, tonumber(request.X) or 1, tonumber(request.Y) or 1)
		if not ok then
			session.Notice = why
		end
		self:_publishBattle(player)
	elseif kind == "Stance" then
		-- 결투사 태세 전환: 턴당 한 번, 행동을 쓰지 않는다
		if #session.Threats > 0 then
			return
		end
		local ok, message = GridBattle.ToggleStance(battle)
		if not ok and message then
			self:_publish(player, message)
		end
		self:_publishBattle(player)
	elseif kind == "Skill" then
		local grade = tostring(request.Grade)
		if not VALID_GRADES[grade] or #session.Threats > 0 then
			return
		end
		-- rng: 연금술사 `섞기` 처럼 결과가 갈리는 효과용. SkillId 는 번호가 밀려도 정확한 스킬을 집게.
		GridBattle.ResolveSkill(battle, request.SkillIndex, grade :: any, function()
			return session.Rng:NextNumber()
		end, if type(request.SkillId) == "string" then request.SkillId else nil)
		if self:_settle(player) then
			return
		end
		self:_queueThreats(player)
	elseif kind == "Dodge" then
		local grade = tostring(request.Grade)
		if not VALID_GRADES[grade] or #session.Threats == 0 then
			return
		end
		-- 대상은 서버가 고른다(대기열 맨 앞). 클라이언트 Id 를 믿으면 어긋날 때 턴이 멈춘다.
		local pending = table.remove(session.Threats, 1)
		local function gradeOf(beat: number): string
			local given = if type(request.Grades) == "table" then tostring(request.Grades[beat]) else nil
			return if given and VALID_GRADES[given] and not pending.Same then given else grade
		end
		GridBattle.ResolveDodge(battle, pending.Id, gradeOf(1) :: any, pending.PlanIndex)
		-- 3연타 QTE: 이어지는 비트(Tail)를 비트별 등급(Grades)으로 마저 해소한다. Grades 가 모자라거나 틀리면 Grade 로 채운다
		for beat = 2, pending.Chain or 1 do
			local nextThreat = session.Threats[1]
			if not nextThreat or not nextThreat.Tail then
				break
			end
			table.remove(session.Threats, 1)
			GridBattle.ResolveDodge(battle, nextThreat.Id, gradeOf(beat) :: any, nextThreat.PlanIndex)
		end
		if self:_settle(player) then
			return
		end
		self:_pumpThreats(player)
	end
end

--=== 리모트: BattleAction (입장·디버그) ===--

-- 디버그 권한 없이도 되는 것: 상태 받기, 시험 싸움 열기, 전투 포기
local PUBLIC: { [string]: boolean } = {
	Hello = true,
	SetParty = true,
	UsePotion = true,
	End = true,
	Start = true,
	SetConfig = true,
	SpawnEncounter = true,
	ClearEncounters = true,
	Restart = true,
	StartParty = true,
	Trial = true,
}

function BattleService:HandleAction(player: Player, request: any)
	if typeof(request) ~= "table" then
		return
	end
	local kind = tostring(request.Kind)
	if not PUBLIC[kind] and not self:CanDebug(player) then
		self:_publish(player, "디버그 권한이 없습니다.")
		return
	end
	local session = self:_session(player)
	local battle = session.Battle
	local message: string? = nil
	if session.Tower and (kind == "Start" or kind == "StartParty" or kind == "Restart") then
		self:_publish(player, "탑에서 싸우는 중입니다.")
		return
	end

	if kind == "Hello" then
		message = nil
	elseif kind == "SetConfig" then
		message = self:_applyConfig(player, request.Config)
	elseif kind == "UsePotion" then
		message = self:UsePotion(player, request.Potion, request.ClassId)
	elseif kind == "SetParty" then
		message = self:SetParty(player, request.Units)
	elseif kind == "Start" then
		local ok, reason = self:StartFieldBattle(player)
		if not ok then
			message = reason
		else
			return
		end
	elseif kind == "Trial" then
		-- 싸움이 없으면 트라이얼을 열고, 트라이얼 중이면 발걸음·패를 다시 채운다
		if battle then
			if session.Trial then
				self:_refillTrial(session, request.Cards == true)
				self:_publishBattle(player)
			end
			return
		end
		local members, why = self:_buildParty(player, { Units = TRIAL_UNITS }, false)
		local ok, reason = false, why
		if members then
			ok, reason = self:StartBattle(player, members, { Arena = "Sky", Encounter = TRIAL_FOES, Trial = true })
		end
		if ok then
			return
		end
		message = reason
	elseif kind == "StartParty" then
		local ok, reason = self:StartParty(player, request)
		if not ok then
			message = reason
		else
			return
		end
	elseif kind == "Restart" then
		local lastParty = if session.PartyMode then session.LastParty else nil
		if battle then
			self:_closeBattle(player, 0)
		end
		local ok, reason
		if lastParty then
			ok, reason = self:StartParty(player, { Party = lastParty })
		else
			ok, reason = self:StartFieldBattle(player)
		end
		if not ok then
			message = reason
		else
			return
		end
	elseif kind == "End" then
		if battle then
			self:_closeBattle(player, 0.2)
			message = "전투를 그만뒀습니다."
		end
	elseif kind == "Win" or kind == "Lose" then
		if not battle then
			return
		end
		if kind == "Win" then
			for _, enemy in GridBattle.AliveEnemies(battle) do
				GridBattle.DebugSetHealth(battle, enemy.Id, 0)
			end
		else
			for _, ally in GridBattle.Allies(battle) do
				GridBattle.DebugSetHealth(battle, ally.Id, 0)
			end
		end
		session.Threats = {}
		if not self:_settle(player) then
			self:_publishBattle(player)
		end
		return
	elseif kind == "KillEnemy" or kind == "SetHealth" then
		-- 대상: 적 Id(Id) 또는 파티의 아군 유닛 Id(UnitId — 없으면 Id)
		local targetId = if type(request.UnitId) == "string" then request.UnitId else request.Id
		if not battle or type(targetId) ~= "string" then
			return
		end
		local unit = battle.Units[targetId]
		if not unit then
			return
		end
		-- 최대 체력·공격력도 같이 바꿀 수 있다(적 줄의 숫자 칸)
		if request.Max ~= nil then
			unit.MaxHealth = math.floor(clampNumber(request.Max, 1, MAX_FOE_STAT, unit.MaxHealth))
			unit.Health = math.min(unit.Health, unit.MaxHealth)
		end
		if request.Power ~= nil then
			unit.Power = math.floor(clampNumber(request.Power, 0, MAX_FOE_STAT, unit.Power))
		end
		local value = if kind == "KillEnemy" then 0 else clampNumber(request.Value, 0, unit.MaxHealth, unit.Health)
		GridBattle.DebugSetHealth(battle, targetId, value)
		-- 쓰러진 적의 공격은 대기열에서 뺀다
		for index = #session.Threats, 1, -1 do
			local target = battle.Units[session.Threats[index].Id]
			if not target or not target.Alive then
				table.remove(session.Threats, index)
			end
		end
		if not self:_settle(player) then
			self:_publishBattle(player, if #session.Threats > 0 then { session.Threats[1] } else nil)
		end
		return
	elseif kind == "HealAll" then
		if not battle then
			return
		end
		for id, unit in battle.Units do
			if unit.Alive and (unit.Side == "Ally" or request.Enemies == true) then
				GridBattle.DebugSetHealth(battle, id, unit.MaxHealth)
				unit.Groggy = GroggyGauge.New()
			end
		end
		self:_publishBattle(player)
		return
	elseif kind == "GiveStack" then
		if not battle or type(request.Id) ~= "string" then
			return
		end
		-- 파티: UnitId 유닛에(없거나 아군이 아니면 1번), 허용 자원은 그 유닛 직업 것
		local ally = GridBattle.Ally(battle)
		local picked = if type(request.UnitId) == "string" then battle.Units[request.UnitId] else nil
		if picked and picked.Side == "Ally" and picked.Alive then
			ally = picked
		end
		local amount = math.floor(clampNumber(request.Amount, -99, 99, 1))
		local id = request.Id
		local allowed = false
		for _, resource in ClassResources.ForClass(ally.ClassId or battle.AllyClassId) do
			allowed = allowed or resource == id
		end
		if not allowed then
			return
		end
		if amount >= 0 then
			local cap = ClassResources.Cap(id)
			if table.find(ClassResources.NOTE_IDS, id) then
				local total = 0
				for _, noteId in ClassResources.NOTE_IDS do
					total += BattleStatus.Stack(ally.Status, noteId)
				end
				local room = ClassResources.NoteCap(BattleStatus.Stack(ally.Status, ClassResources.METER)) - total
				amount = math.min(amount, math.max(room, 0))
			end
			BattleStatus.AddStack(ally.Status, id, amount, cap)
		else
			BattleStatus.SpendStack(ally.Status, id, -amount)
		end
		self:_publishBattle(player)
		return
	elseif kind == "SpawnEnemy" then
		if not battle or type(request.Id) ~= "string" or not EnemyDefinitions.IsValid(request.Id) then
			return
		end
		local ok, why = GridBattle.DebugSpawn(battle, request.Id, session.Config.HealthScale, session.Config.PowerScale)
		self:_publishBattle(player)
		message = if ok then nil else why
	elseif kind == "ApplyStatus" then
		if not battle then
			return
		end
		local amount = math.floor(clampNumber(request.Amount, 0, 999, 1))
		local targets = {}
		if request.Target == "One" then
			local picked = if type(request.UnitId) == "string" then battle.Units[request.UnitId] else nil
			if picked and picked.Alive then
				table.insert(targets, picked)
			end
		elseif request.Target == "Ally" then
			local picked = if type(request.UnitId) == "string" then battle.Units[request.UnitId] else nil
			table.insert(targets, if picked and picked.Side == "Ally" and picked.Alive then picked else GridBattle.Ally(battle))
		elseif request.Target == "AllAllies" then
			for _, ally in GridBattle.Allies(battle) do
				table.insert(targets, ally)
			end
		else
			for _, enemy in GridBattle.AliveEnemies(battle) do
				table.insert(targets, enemy)
			end
		end
		for _, unit in targets do
			local status = unit.Status
			local what = tostring(request.Status)
			if what == "Bleed" then
				BattleStatus.AddBleed(status, amount)
			elseif what == "Poison" then
				BattleStatus.AddPoison(status, amount)
			elseif what == "Burn" then
				BattleStatus.AddBurn(status, amount)
			elseif what == "Oil" then
				BattleStatus.AddOil(status, amount)
			elseif what == "Shield" then
				BattleStatus.AddShield(status, amount)
			elseif what == "Groggy" then
				unit.Groggy.Value = math.clamp(unit.Groggy.Value + amount, 0, 100)
			elseif what == "Taunt" then
				unit.Taunt += amount
			elseif what == "Clear" then
				-- 걸린 것만 걷는다(직업 자원·[포식] 같은 스택은 그대로)
				status.Bleed, status.Poison, status.Burn, status.Oil, status.Shield = 0, 0, 0, 0, 0
				unit.Taunt, unit.Groggy = 0, GroggyGauge.New()
			end
		end
		self:_publishBattle(player)
		return
	elseif kind == "ClearCooldowns" then
		if battle then
			for _, ally in GridBattle.Allies(battle) do
				table.clear(ally.Cooldowns)
			end
			self:_publishBattle(player)
		end
		return
	elseif kind == "SkipTurn" then
		-- 행동하지 않고 턴을 넘긴다(예고된 적 공격은 그대로 온다)
		-- 파티 세션은 [턴 시작](BeginTurn)으로만 턴이 돈다
		if battle and not session.PartyMode and #session.Threats == 0 and battle.Outcome == "Ongoing" then
			self:_queueThreats(player)
		end
		return
	elseif kind == "SpawnEncounter" then
		message = self:_spawnEncounter(player)
	elseif kind == "ClearEncounters" then
		for _, part in self.Encounters:GetChildren() do
			if part:GetAttribute("Owner") == player.UserId then
				part:Destroy()
			end
		end
	else
		return
	end
	self:_publish(player, message)
end

--=== 필드 만남 몹 ===--

function BattleService:_encounterCount(player: Player): number
	local count = 0
	for _, part in self.Encounters:GetChildren() do
		if part:GetAttribute("Owner") == player.UserId then
			count += 1
		end
	end
	return count
end

--[[
	내 앞 14스터드에 만남 몹을 세운다. 서버에는 보이지 않는 자리 표시만 두고(속성: 적·수·주인),
	모양(슬라임)과 흔들림은 클라이언트 `EncounterView` 가 그린다 — 전투 슬라임과 같은 틀이다.
]]
function BattleService:_spawnEncounter(player: Player): string?
	local root = rootOf(player)
	if not root then
		return nil
	end
	if self:_encounterCount(player) >= MAX_ENCOUNTERS then
		return string.format("만남 몹은 %d마리까지입니다.", MAX_ENCOUNTERS)
	end
	local look = Vector3.new(root.CFrame.LookVector.X, 0, root.CFrame.LookVector.Z)
	look = if look.Magnitude > 0.01 then look.Unit else Vector3.new(0, 0, -1)
	local spot = root.Position + look * 14
	local y = self:_groundY(spot)
	local marker = Instance.new("Part")
	marker.Name = "Encounter"
	marker.Anchored = true
	marker.CanCollide = false
	marker.CanQuery = false
	marker.CanTouch = false
	marker.Transparency = 1
	marker.Size = Vector3.new(4, 3, 4)
	-- 몹은 나를 본다
	marker.CFrame = CFrame.lookAt(Vector3.new(spot.X, y + 1.5, spot.Z), Vector3.new(root.Position.X, y + 1.5, root.Position.Z))
	marker:SetAttribute("Owner", player.UserId)
	marker:SetAttribute("EnemyId", self:_session(player).Config.Enemies[1] or "Slime")
	marker:SetAttribute("Count", #self:_session(player).Config.Enemies)
	marker.Parent = self.Encounters
	return "만남 몹을 세웠습니다 — 닿으면 전투"
end

--[[
	들판 몹 자리(태그 MobSpot, 보이지 않는 파트). 속성 Enemies("SlimeAshen,SlimeFire" 처럼 쉼표) · Respawn(초, 180) · Leash(이 거리 안에서만 보임, 220).
	그 사람이 Leash 안에 있고 쉬는 중이 아니면 그 사람 몫의 마커(Owner·Spot 속성)를 BattleEncounters 에 세운다 — EncounterView 가 주인에게만 그린다.
	닿으면 `_checkEncounters` 가 싸움을 열고 그 사람 몫만 Respawn 초 쉰다.
]]
function BattleService:_syncSpots()
	local now = os.clock()
	for _, spot in CollectionService:GetTagged("MobSpot") do
		if not spot:IsA("BasePart") then
			continue
		end
		local enemies = EnemyDefinitions.Crowd(GeoRules.ParseEnemies(spot:GetAttribute("Enemies"), EnemyDefinitions.IsValid))
		local leashValue = spot:GetAttribute("Leash")
		local leash = if type(leashValue) == "number" then leashValue else SPOT_LEASH
		for _, player in Players:GetPlayers() do
			local markers = self.SpotMarkers[player] or {}
			self.SpotMarkers[player] = markers
			local rest = self.SpotRest[player]
			local root = rootOf(player)
			local shown = #enemies > 0
				and root ~= nil
				and GeoRules.SpotShown((root.Position - spot.Position).Magnitude, leash, now, if rest then rest[spot] else nil)
			local marker = markers[spot]
			if marker and not marker.Parent then
				marker = nil
				markers[spot] = nil
			end
			if shown and not marker then
				-- 보이지 않는 자리 파트가 바닥 광선을 막지 않게
				spot.CanQuery = false
				local y = self:_groundY(spot.Position)
				marker = Instance.new("Part")
				marker.Name = "Encounter"
				marker.Anchored = true
				marker.CanCollide = false
				marker.CanQuery = false
				marker.CanTouch = false
				marker.Transparency = 1
				marker.Size = Vector3.new(4, 3, 4)
				marker.CFrame = CFrame.new(spot.Position.X, y + 1.5, spot.Position.Z) * spot.CFrame.Rotation
				marker:SetAttribute("Owner", player.UserId)
				marker:SetAttribute("Spot", true)
				marker:SetAttribute("EnemyId", enemies[1])
				marker:SetAttribute("Count", #enemies)
				marker.Parent = self.Encounters
				markers[spot] = marker
				self.SpotOf[marker] = spot
			elseif not shown and marker then
				marker:Destroy()
				markers[spot] = nil
			end
		end
	end
end

function BattleService:_checkEncounters()
	for _, marker in self.Encounters:GetChildren() do
		if not marker:IsA("BasePart") then
			continue
		end
		local spot = if marker:GetAttribute("Spot") then self.SpotOf[marker] else nil
		if marker:GetAttribute("Spot") and not (spot and spot.Parent) then
			marker:Destroy()
			continue
		end
		local owner = Players:GetPlayerByUserId(marker:GetAttribute("Owner") or 0)
		if not owner then
			marker:Destroy()
			continue
		end
		local session = self.Sessions[owner]
		local root = rootOf(owner)
		if not root or (session and session.Battle) then
			continue
		end
		local offset = root.Position - marker.Position
		if touches(offset) then
			-- 몹이 나를 보는 방향 = 적 진영에서 아군 쪽. 전장은 내가 몹을 보게(내 → 몹) 편다.
			local toMob = Vector3.new(-offset.X, 0, -offset.Z)
			toMob = if toMob.Magnitude > 0.01 then toMob.Unit else -marker.CFrame.LookVector
			local at = CFrame.lookAt(marker.Position, marker.Position + toMob)
			marker:Destroy()
			local enemies = if spot then EnemyDefinitions.Crowd(GeoRules.ParseEnemies(spot:GetAttribute("Enemies"), EnemyDefinitions.IsValid)) else nil
			local ok, reason = self:StartFieldBattle(owner, at, enemies, spot ~= nil)
			if not ok then
				self:_publish(owner, reason)
			end
			if spot then
				local respawn = spot:GetAttribute("Respawn")
				local rest = self.SpotRest[owner] or {}
				self.SpotRest[owner] = rest
				rest[spot] = os.clock() + (if not ok then SPOT_RETRY elseif type(respawn) == "number" then respawn else SPOT_RESPAWN)
			end
		end
	end
end

--[[
	들판 보스 자리(2026-10-31 사용자: "보스룸이라고 표시하기보다 지형 하나를 놓고 들어갔을 때 보스가 등장하게").
	태그 BossTrigger 파트(Snow_Field 의 얼어붙은 호수 등) — 속성 EnemyId(보스 적 Id, 비면 아무 일 없음) · Radius(가운데에서 수평 거리).
	자리 밖에서 안으로 들어오는 순간 그 보스와 필드 전장을 연다(가운데를 보게). 싸운 뒤엔 자리를 벗어났다 다시 들어와야 또 열린다.
]]
function BattleService:_checkBossTriggers()
	for _, trigger in CollectionService:GetTagged("BossTrigger") do
		local enemyId = trigger:GetAttribute("EnemyId")
		if not trigger:IsA("BasePart") or type(enemyId) ~= "string" or not EnemyDefinitions.IsValid(enemyId) then
			continue
		end
		local radius = trigger:GetAttribute("Radius") or 100
		for _, player in Players:GetPlayers() do
			local root = rootOf(player)
			if not root then
				continue
			end
			local offset = root.Position - trigger.Position
			local flat = Vector3.new(offset.X, 0, offset.Z)
			local inside = flat.Magnitude <= radius and math.abs(offset.Y) < 40
			local seen = self.BossInside[player] or {}
			self.BossInside[player] = seen
			local was = seen[trigger]
			seen[trigger] = inside or nil
			local session = self.Sessions[player]
			if inside and not was and not (session and session.Battle) then
				local toCenter = if flat.Magnitude > 1 then -flat.Unit else Vector3.new(root.CFrame.LookVector.X, 0, root.CFrame.LookVector.Z).Unit
				local front = root.Position + toCenter * 14
				local ok, reason = self:StartFieldBattle(player, CFrame.lookAt(front, front + toCenter), { enemyId })
				if not ok then
					self:_publish(player, reason)
				end
			end
		end
	end
end

--=== 접속 ===--

function BattleService:Hello(player: Player)
	self:_publish(player)
	-- 늦게 들어온 사람도 지금 벌어지는 남의 전투를 본다
	for other, session in self.Sessions do
		if other ~= player and session.Battle and session.SpectatePacket then
			self.Remotes.BattleSpectate:FireClient(player, session.SpectatePacket)
		end
	end
end

function BattleService:Remove(player: Player)
	local session = self.Sessions[player]
	if session and session.Battle then
		self:_carryHealth(player, session) -- 나가기로 다친 것을 물릴 수 없게
		session.Battle = nil
		self:_publishSpectate(player, nil)
	end
	self.Sessions[player] = nil
	self.SpotMarkers[player] = nil
	self.SpotRest[player] = nil
	self:_freeSlot(player)
	for _, part in self.Encounters:GetChildren() do
		if part:GetAttribute("Owner") == player.UserId then
			part:Destroy()
		end
	end
end

return BattleService
