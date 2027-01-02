--!strict
--[[
	BattleClient — 서버가 판정한 격자 전투를 **그리고, 입력만 보내는** 클라이언트. (2026-09-28, 옛 BattleClient)

	탑 입장 UI(입장·포기·개발 버튼, 직업 고르기, 보상판, 보유 카드·스탯판)는 전투 입장 코드와 함께 걷어냈다.
	입장은 디버그 패널(`DebugBattlePanel`)·필드 만남 몹·탑(`TowerUi`)이 맡는다.
	남은 것: 격자·유닛 그리기, 스킬 바, QTE, 드래그 이동, 전투 연출(CombatDirector).

	권한 경계
	  서버 → GridState  {Turn, Outcome, Units{X,Y,Health,Groggy,...}, Threats, AutoQte, BattleSeq}
	         BattleState {Arena = {X,Y,Z,Yaw}} — 격자를 어디에 깔지
	  클라 → GridAction {Kind="Move"|"Skill"|"Dodge", ...}

	여기에는 체력·피해·적 위치를 **정하는** 코드가 없다. 오직 QTE 등급만 만든다(입력 타이밍이 여기에만 있다).
	디버그 설정 AutoQte 가 켜져 있으면 QTE 를 띄우지 않고 그 등급을 바로 보낸다.
]]

local Players = game:GetService("Players")
local GuiService = game:GetService("GuiService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local BattleArena = require(ReplicatedStorage.Shared.BattleArena)
local BattleGrid = require(ReplicatedStorage.Shared.BattleGrid)
local BattleSkills = require(ReplicatedStorage.Shared.BattleSkills)
local EnemyDefinitions = require(ReplicatedStorage.Shared.EnemyDefinitions)
local GridBattle = require(ReplicatedStorage.Shared.GridBattle)
local DebugBoss = require(script.Parent.Combat.DebugBoss)
local QteDefinitions = require(ReplicatedStorage.Shared.QteDefinitions)
local ClassResources = require(ReplicatedStorage.Shared.ClassResources)
local WeaponDefinitions = require(ReplicatedStorage.Shared.Combat.WeaponDefinitions)
local TowerDefinitions = require(ReplicatedStorage.Shared.TowerDefinitions)
local Keywords = require(ReplicatedStorage.Shared.Keywords)
-- 전투 연출(모션·무기·이펙트·슬라임). 판정은 하지 않고 서버 결과를 그린다.
local ArenaScenery = require(script.Parent.ArenaScenery)
local BattleStage = require(script.Parent.BattleStage)
local RegionAtmosphere = require(script.Parent.RegionAtmosphere)
-- 스킬 슬롯·공격 버튼·설명 말풍선·QTE 판(그리기만)
local BattleHud = require(script.Parent.BattleHud)
local DamageTotal = require(script.Parent.DamageTotal)
local GimmickAura = require(script.Parent.GimmickAura)
local TrialUi = require(script.Parent.TrialUi)
local UiSkin = require(script.Parent.UiSkin)
-- 내가 싸우는 동안 남의 전투 판은 감춘다
local BattleSpectator = require(script.Parent.BattleSpectator)
local CombatDirector = require(script.Parent.Combat.CombatDirector)
local CombatVfx = require(script.Parent.Combat.CombatVfx)
local CallistoSpace = require(script.Parent.Combat.CallistoSpace)
local BattleStore = require(script.Parent.BattleStore)
local CoinToss = require(script.Parent.CoinToss)
-- 파티 전투 화면(2026-11-08). 못 읽어도 솔로 전투는 그대로 돌게 보호해서 읽는다
local okParty, PartyHud: any = pcall(require, script.Parent.PartyHud)
if not okParty then
	warn("[BattleClient] PartyHud 를 읽지 못했다:", PartyHud)
	PartyHud = nil
end

local BattleClient = {}
BattleClient.__index = BattleClient

local GRID_WIDTH = BattleGrid.DEFAULT_WIDTH
local GRID_HEIGHT = BattleGrid.DEFAULT_HEIGHT

local TILE_IDLE = BattleStage.TILE_IDLE
local TILE_ME = Color3.fromRGB(70, 130, 220)
local TILE_RANGE = Color3.fromRGB(170, 60, 62)
-- 범위 안에 적이 선 칸(실제로 맞는 칸)과 적이 선 칸(범위 밖)
local TILE_RANGE_HIT = Color3.fromRGB(235, 70, 64)
local TILE_OCCUPIED = Color3.fromRGB(150, 120, 170)
local TILE_DROP = Color3.fromRGB(90, 190, 120)
-- 보스 디버그: 버프 칸·버그 칸·검수 준비중 칸(예고)
local TILE_BUFF = BattleStage.BOARD.Buff
local TILE_DEBUFF = BattleStage.BOARD.Debuff
local TILE_HEAL = BattleStage.BOARD.Heal
local TILE_DELETE = BattleStage.BOARD.Pending
-- 칼리스토 예고 범위 색(별빛) · 별자리 칸(추적 공격이 비껴가는 칸 / 솔로면 회복+별빛 가호)
local CALLISTO_RANGE = Color3.fromRGB(120, 175, 255)
local CALLISTO_LURE = Color3.fromRGB(255, 226, 120)

-- 보스 부위 이름표 높이(부위 바닥 기준)
-- 먼 라인(1)일수록 화면에서 위로 올라가 보이므로 서브코어-삭제는 낮게, 머리는 높게 달아 겹치지 않게 한다
-- 보스 부위 이름표 높이(다면체 가운데 기준 — 코어 반지름 6, 위성 2.3)
local BOSS_LABEL = { Head = 5.4, DeleteArm = 3.8, PatchArm = 3.8, Core = 9.5 }

local SLOT_KEYS = {
	[Enum.KeyCode.One] = 1,
	[Enum.KeyCode.Two] = 2,
	[Enum.KeyCode.Three] = 3,
	[Enum.KeyCode.Four] = 4,
	[Enum.KeyCode.Five] = 5,
	[Enum.KeyCode.Six] = 6,
}
-- 카드 전투: 1~7 = 패 카드 번호
local CARD_KEYS = {
	[Enum.KeyCode.One] = 1,
	[Enum.KeyCode.Two] = 2,
	[Enum.KeyCode.Three] = 3,
	[Enum.KeyCode.Four] = 4,
	[Enum.KeyCode.Five] = 5,
	[Enum.KeyCode.Six] = 6,
	[Enum.KeyCode.Seven] = 7,
}

local FLOAT_HEIGHT = 3.4
local CAMERA_PITCH = 35

local function make(class: string, props: { [string]: any }, parent: Instance?): any
	local instance = Instance.new(class)
	for key, value in props do
		(instance :: any)[key] = value
	end
	if parent then
		instance.Parent = parent
	end
	return instance
end

--[[
	`plazaUi`는 광장 버튼(모션 제작·인벤토리)을 든 `BattleController`다. 전투 중엔 그 버튼을 감춰야
	하는데 저쪽이 소유하므로 소유자에게 알린다(`SetBattleActive`).
]]
function BattleClient.new(remotes: Folder, plazaUi: any?)
	local self = setmetatable({}, BattleClient)
	self.Remotes = remotes
	self.plazaUi = plazaUi
	self.player = Players.LocalPlayer
	self.active = false
	self.snapshot = nil :: any
	-- 서버가 정한 전장 자리 {X,Y,Z,Yaw} (BattleState.Arena)
	self.arena = nil :: any
	self.battleSeq = 0
	self.selectedSkill = 1
	self.qte = nil :: any
	self.dragging = false
	self.dragHover = nil :: any
	-- 판 층(2026-10-09): 기믹 칸·공격 범위 레이저를 따로 켜고 끈다(HUD 층 버튼)
	self.layers = { Gimmick = true, Range = true }
	-- 전투 연출. 전투 중에만 있다(_setupBattle / _teardownBattle).
	self.director = nil :: any
	-- 이미 그린 서버 사건 번호(GridBattle Events.Seq)
	self.lastEventSeq = 0
	-- 서버 결과를 기다리는 연출(스킬 / 적 공격). 결과가 오면 피해 숫자를 붙인다.
	self.pendingSkillPlay = nil :: any
	self.pendingAttackPlay = nil :: any
	-- 강제 결투 응수로 나간 적 공격 연출 대기열
	self.forcedAttacks = {} :: { any }
	self.forcedRunning = false
	-- 적 공격 예고가 왔지만 아직 회피 QTE 를 안 띄웠다(앞 연출이 끝나길 기다림)
	self.threatWaiting = false
	-- 연출 중에 받은 스냅샷의 적 자리 갱신을 미뤄둔다 (모션이 끝나야 적이 움직임)
	self.pendingRender = false
	self.arenaOrigin = nil :: Vector3?
	-- 파티 전투(2026-11-08): 스냅샷 PartyMode · 아직 안 튼 행동 대기열 · 행동 사이 틈 · 지금 행동하는 유닛 · 고른 유닛 · 마우스 누른 칸 · 직업 인형
	self.partyMode = false
	self.partyQueue = {} :: { any }
	self.partyGapUntil = 0
	self.partyActing = nil :: string?
	self.partySelected = nil :: string?
	self.partyPress = nil :: any
	self.partyHeld = nil :: string? -- 집어 든 유닛
	self.partyHoldCell = nil :: any
	self.hoverPart = nil :: BasePart?
	self.partyHover = nil :: string?
	self.partyHoverUnit = nil :: string? -- 마우스를 올린 스킬의 주인(카드 전투: 패·행동 칸 카드의 유닛)
	self.partyClick = false
	self.partyPickHover = nil :: string?
	-- 유도를 붙일 유닛 Id(적을 고르는 중일 때)
	self.partyPicking = nil :: string?
	-- 퍼펫티어 `배우 선택` 지목 중인 유닛 Id(아군을 누르면 지목) · 마지막으로 자동 안내한 (턴·유닛)
	self.partyActorPicking = nil :: string?
	self.actorPrompted = "" :: string
	self.partyBusyShown = false
	self.dolls = {} :: { [string]: Model }

	self:_buildUi()

	remotes.GridState.OnClientEvent:Connect(function(snapshot)
		self:_onGridState(snapshot)
	end)
	BattleStore.Subscribe(function(state)
		if state and state.Arena then
			self.arena = state.Arena
		end
	end)

	self.player.CharacterAdded:Connect(function()
		if self.active then
			task.wait(0.4)
			self:_renderUnits()
			-- 캐릭터가 바뀌면 체력바도 다시 붙인다
			if self.hpBar then
				local char = self.player.Character
				local root = char and char:FindFirstChild("HumanoidRootPart")
				if root then
					self.hpBar.Parent = root
				end
			end
		end
	end)

	return self
end

--=== UI ===--

function BattleClient:_buildUi()
	local gui = make("ScreenGui", {
		Name = "TowerBattleGui",
		ResetOnSpawn = false,
		IgnoreGuiInset = true,
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
	}, self.player:WaitForChild("PlayerGui"))
	self.Gui = gui
	UiSkin.Outline(gui) -- 전투 화면 글자 테두리(2026-12-18)

	--[[
		버튼·스킬 설명·QTE 는 BattleHud 가 그린다(2026-09-29 다시 그림: 버튼이 작고 설명이 읽기 힘들다는 요청).
		  나가기   보상 없이 그만둔다
		  태세     결투사. 턴당 한 번, 행동을 쓰지 않는다. 필수 카드가 정했으면 잠긴다(Q)
		  슬롯     1~6 으로 고르고, 공격(Space)으로 QTE 를 연다
	]]
	self.hud = BattleHud.new(gui, {
		Select = function(index: number)
			self.selectedSkill = index
			self:_paintTiles()
		end,
		Attack = function()
			self:_tryAttack()
		end,
		Stance = function()
			self:_toggleStance()
		end,
		Exit = function()
			self.Remotes.BattleAction:FireServer({ Kind = "End" })
		end,
		Layer = function(name: string): boolean
			self.layers[name] = not self.layers[name]
			self:_paintTiles()
			return self.layers[name]
		end,
	})

	-- 파티 전투 화면(위 순서 띠 · 아래 준비 판). 파티 세션일 때만 켠다. 서버 명령: Place · Choose · Homing · BeginTurn
	if PartyHud then
		self.trial = TrialUi.new(self.Remotes)
		self.partyHud = PartyHud.new(gui, {
			Select = function(id: string?)
				self.partySelected = id
				self:_refreshParty()
				self:_paintTiles()
			end,
			Choose = function(id: string, skillId: string?)
				if self:_partyCanEdit() then
					self:_partySend({ Kind = "Choose", Id = id, SkillId = skillId })
				end
			end,
			Homing = function(id: string, on: boolean)
				if self:_partyCanEdit() then
					self:_partySend({ Kind = "Homing", Id = id, On = on }, if on then "Homing" else nil)
				end
			end,
			Begin = function()
				-- 보스 정보 창을 보는 동안엔 턴 시작이 눌리지 않는다(2026-12-07 사용자)
				if self.hud.bossPage:IsOpen() then
					return
				end
				if self:_partyCanEdit() then
					local safe = true
					for _, hits in (self.snapshot.Foresee or {}).Hits or {} do
						safe = safe and hits <= 0
					end
					self:_partySend({ Kind = "BeginTurn" }, if safe then "Dodge" else nil)
				end
			end,
			Hover = function(skillId: string?, unitId: string?)
				self.partyHover = skillId
				self.partyHoverUnit = unitId
				if skillId and unitId then
					self.trial:Hovered()
				end
				self:_paintTiles()
			end,
			-- 카드 전투(회사/카드전투_사양.md): 패 카드 쓰기·옮기기, 카드 아닌 스킬, 되돌리기
			PlayCard = function(key: number)
				if self:_partyCanEdit() then
					self:_partySend({ Kind = "PlayCard", Key = key }, "Play")
				end
			end,
			MoveCard = function(key: number, to: number)
				if self:_partyCanEdit() then
					self:_partySend({ Kind = "MoveCard", Key = key, To = to }, "Merge")
				end
			end,
			KeepCard = function(key: number)
				if self:_partyCanEdit() then
					self:_partySend({ Kind = "KeepCard", Key = key }, "Keep")
				end
			end,
			Reroll = function(what: string)
				if self:_partyCanEdit() then
					self:_partySend({ Kind = "Reroll", What = what }, "Reroll")
				end
			end,
			ReturnCard = function(index: number)
				if self:_partyCanEdit() then
					self:_partySend({ Kind = "ReturnCard", Index = index }, "Return")
				end
			end,
			UseSkill = function(id: string, skillId: string)
				if self:_partyCanEdit() then
					self:_partySend({ Kind = "UseSkill", Id = id, SkillId = skillId }, "Guard")
				end
			end,
			Undo = function()
				if self:_partyCanEdit() then
					self:_partySend({ Kind = "Undo" }, "Return")
				end
			end,
			-- 발걸음(회사/발걸음_사양.md)
			UndoStep = function()
				if self:_partyCanEdit() then
					self:_partySend({ Kind = "UndoStep" }, "Undo")
				end
			end,
			TradeSteps = function()
				if self:_partyCanEdit() then
					self:_partySend({ Kind = "TradeSteps" }, "Trade")
				end
			end,
			Cover = function(id: string, on: boolean)
				if self:_partyCanEdit() then
					self:_partySend({ Kind = "Cover", Id = id, On = on })
				end
			end,
			-- 겹친 자리에서 비켜설 유닛. nil = 취소
			PushWho = function(id: string?)
				if self.partyPush then
					self.partyPush = if id then { Id = self.partyPush.Id, Other = self.partyPush.Other, X = self.partyPush.X, Y = self.partyPush.Y, Who = id } else nil
					self:_refreshParty()
					self:_paintTiles()
				end
			end,
			-- 솔로 스킬 바와 같은 설명 말풍선(BattleHud.ShowSkillTip / ShowEffectTip)
			TipSkill = function(skill: any?, anchor: GuiObject?)
				if skill and anchor then
					self.hud:ShowSkillTip(skill, anchor, "party")
				else
					self.hud:HideSkillTipSoon("party")
				end
			end,
			TipEffect = function(effect: any?, anchor: GuiObject?)
				if effect and anchor then
					self.hud:ShowEffectTip(effect, anchor)
				else
					self.hud:HideEffectTip()
				end
			end,
			-- 퍼펫티어 배우 선택: 유닛을 주면 '아군 고르기'(자신·아군을 누르면 지목), nil 이면 취소
			ActorPick = function(id: string?)
				if id and not self:_partyCanEdit() then
					return
				end
				self.partyActorPicking = id
				self.hud:SetLog(if id then "실로 묶을 아군을 고른다" else "배우 선택을 취소했다")
				self:_refreshParty()
			end,
			-- 유도 칸: 유닛을 주면 '적 고르기'(적을 누르면 붙는다), nil 이면 취소
			HomingPick = function(id: string?)
				if id and not self:_partyCanEdit() then
					return
				end
				self.partyPicking = id
				self.hud:SetLog(if id then "유도할 적을 고른다" else "유도 고르기를 취소했다")
				self:_refreshParty()
				self:_paintTiles()
			end,
		})
	end

	-- (임시) 플레이어 체력 표시. 전투 중에 캐릭터 머리 위에 뜬다.
	self.hpBar = make("BillboardGui", {
		Name = "PlayerHpBar",
		Size = UDim2.fromOffset(200, 30),
		StudsOffset = Vector3.new(0, -3.5, 0),
		AlwaysOnTop = true,
		Enabled = false,
	})
	self.hpLabel = make("TextLabel", {
		Name = "HpLabel",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Color3.fromRGB(18, 18, 22),
		BackgroundTransparency = 0.25,
		BorderSizePixel = 0,
		Text = "",
		TextColor3 = Color3.fromRGB(255, 100, 100),
		Font = Enum.Font.GothamBold,
		TextSize = 14,
		TextXAlignment = Enum.TextXAlignment.Center,
	}, self.hpBar)

	self:_bindInput()
end

--[[
	서버가 보낸 직업 스킬로 스킬 바를 다시 만든다.

	직업이 바뀌면 개수도 이름도 바뀌므로 버튼을 통째로 새로 찍는다. 3~5개짜리
	버튼이라 다시 만드는 비용보다 "목록이 어긋날 수 있다"는 위험이 훨씬 비싸다.
]]
function BattleClient:_refreshSkillBar(snapshot: any)
	local skills = snapshot and snapshot.AllySkills or {}
	if #skills == 0 then
		return
	end

	--[[
		목록이 바뀔 수 있으므로 **직업만 보고 건너뛰면 안 된다.**

		강화 조건이 차면 3번 오른쪽에 버튼이 하나 더 생기고, 조건이 풀리면 사라진다.
		그때 개수와 순서가 바뀌므로 목록 전체를 지문으로 삼는다.
	]]
	local signature = snapshot.AllyClassId .. "|"
	for _, skill in skills do
		signature ..= string.format("%s:%s;", skill.Id, tostring(skill.Kind))
	end
	if self.skillBarSignature == signature then
		self.allySkills = skills
		self.hud:SetSkills(skills, false)
		return
	end

	--[[
		고른 스킬을 **Id로 기억해 두고 되찾는다.**

		강화가 열리면 가드·명상의 번호가 밀린다. 번호만 들고 있으면 그 순간
		고른 것이 다른 스킬로 바뀌어 버린다.
	]]
	local previousId = (self.allySkills or {})[self.selectedSkill]
	local keepId = previousId and previousId.Id or nil

	self.skillBarSignature = signature
	self.skillBarClassId = snapshot.AllyClassId
	self.allySkills = skills

	self.selectedSkill = 1
	if keepId then
		for index, skill in skills do
			if skill.Id == keepId then
				self.selectedSkill = index
				break
			end
		end
	end

	-- 강화가 열리면 최대 6개(직업 3 + 강화 1 + 가드·명상 2). 슬롯 크기는 그대로, 판이 넓어진다
	self.hud:SetSkills(skills, true)
end

-- 결투사 태세 버튼을 스냅샷대로 칠한다
function BattleClient:_refreshStance(snapshot: any)
	self.hud:SetStance(snapshot and snapshot.Stance)
end

-- 지금 움직일 수 없으면 까닭(움직일 수 있으면 nil). 서버(BattleService Move·GridBattle.MoveAlly)와 같은 조건
function BattleClient:_moveBlocked(): string?
	local snapshot = self.snapshot
	if not snapshot then
		return "전투 정보를 기다리는 중"
	end
	if snapshot.AllyStunned then
		return "그로기 — 이번 턴은 움직일 수 없다"
	end
	if snapshot.Boss and (snapshot.Boss.Locked or 0) > 0 then
		return "검수 준비중 칸에서 턴을 마쳐 이번 턴은 움직일 수 없다"
	end
	if self.threatWaiting or self.pendingThreat or #(snapshot.Threats or {}) > 0 then
		return "적 공격을 받는 중에는 움직일 수 없다"
	end
	return nil
end

-- 공격 버튼·Space: 고른 스킬로 QTE 를 연다
function BattleClient:_tryAttack()
	if not self.active or self.qte or self.partyMode then
		return
	end
	-- 재사용 대기 중인 스킬은 서버까지 보내지 않고 여기서 막는다(요청한 쿨타임 기능의 짝).
	local chosen = self:_selectedSkill()
	if chosen and (chosen.CooldownLeft or 0) > 0 then
		return
	end
	-- 카드로 잠겼거나 스테미나가 모자라면 보내지 않는다(그로기로 쉬는 턴은 보내서 턴을 넘긴다)
	local stunned = self.snapshot and self.snapshot.AllyStunned
	if chosen and not stunned and (chosen.Blocked or (chosen.StaminaCost or 0) > ((self.snapshot and self.snapshot.AllyStamina) or 0)) then
		return
	end
	-- 앞 연출이 끝나기 전에는 다음 스킬을 못 쓴다(연출과 판정이 어긋나지 않게)
	if self.director and self.director:IsBusy() then
		return
	end
	self:_startQte("Skill")
end

function BattleClient:_toggleStance()
	local stance = self.snapshot and self.snapshot.Stance
	if not self.active or self.partyMode or not stance or stance.Used or stance.Locked then
		return
	end
	self.Remotes.GridAction:FireServer({ Kind = "Stance" })
end

--[[
	걸린 효과를 아이콘 줄로 보여 준다(2026-09-29 요청: 글씨로만 두지 말고 아이콘, 누르고 있거나 모바일은 눌러서 설명).
	효과 하나 = { Id, Name, Glyph, Color, Count(없으면 nil), Desc }. 모양·설명은 BattleHud 가 그린다.
	음표(4·8·16분)는 한 아이콘에 묶는다(요청).
]]
local NOTE_IDS = { [ClassResources.QUARTER] = true, [ClassResources.EIGHTH] = true, [ClassResources.SIXTEENTH] = true }
-- 키워드 사전의 설명 전부(없으면 nil). 2026-10-03 사용자: 첫 줄("- 최대 10스택.")만 보여서 무엇을 얻는지 몰랐다 →
-- 수치당 얻는 버프·자동 패링 조건까지 사전 글을 통째로 보인다
local function keywordLine(name: string): string?
	local keyword = Keywords.ByName(name)
	return keyword and keyword.Description or nil
end

--[[
	유닛 하나의 효과 아이콘 목록(보호막·상태이상·직업 자원·음표). 솔로 효과 줄과 파티 아래 창이 같은 함수를 쓴다.
	status = BattleStatus.Snapshot 모양, classId = 그 유닛의 직업, solo = 보스전 칸·검수 칩도 넣는가(솔로 플레이어 전용).
]]
local function buildEffects(snapshot: any, status: any, classId: string?, solo: boolean): { any }
	local list = {}
	-- 사전에 있는 상태이상(출혈·독·보호막 …)은 사전 설명을 쓴다. 칸·검수처럼 사전에 없는 것만 아래 글
	local function add(id: string, name: string, glyph: string, color: Color3, count: number?, desc: string)
		table.insert(list, { Id = id, Name = name, Glyph = glyph, Color = color, Count = count, Desc = keywordLine(name) or desc })
	end

	-- 보스전 칸·검수
	local boss = if solo then snapshot.Boss else nil
	if boss then
		if (boss.Tester or 0) > 0 then
			add("Tester", "테스터", "T", Color3.fromRGB(255, 200, 80), nil, "이번 턴 가하는 피해량 +3500% · 치명타 확률 +100% · 받는 피해량 −80% · 방어막 80(이번 턴까지).")
		end
		if boss.Checking then
			add("Checking", "검수중", "검", Color3.fromRGB(235, 235, 235), nil, "검은 칸(검수됨!) 위. 받는 피해량 +200%. 여기서 턴을 마치면 최대 체력 9% 고정 피해(이 피해로는 죽지 않는다), 2턴 뒤 스테미나 20을 잃고 다음 턴 테스터를 얻는다.")
		end
		if boss.Pending then
			add("Pending", "검수 준비중", "준", Color3.fromRGB(255, 60, 200), nil, "이번 턴 가하는 피해량 +400%. 여기서 턴을 마치면 이 칸이 검수됨!이 되고 다음 턴 칸을 움직일 수 없다.")
		end
		if (boss.Locked or 0) > 0 then
			add("Locked", "묶임", "묶", Color3.fromRGB(200, 120, 255), boss.Locked, "검수 준비중 칸에서 턴을 마쳤다. 이번 턴은 칸을 움직일 수 없다.")
		end
		if (boss.LockImmune or 0) > 0 and (boss.Locked or 0) == 0 then
			add("LockImmune", "묶임 면역", "免", Color3.fromRGB(170, 230, 255), boss.LockImmune, string.format("묶임을 당한 뒤라 앞으로 %d턴 동안 검수 준비중 칸에서 턴을 마쳐도 묶이지 않는다.", boss.LockImmune))
		end
		if (boss.StaminaDebt or 0) > 0 then
			add("StaminaDebt", "검수 후유증", "후", Color3.fromRGB(206, 214, 110), boss.StaminaDebt, string.format("%d턴 뒤 스테미나 20을 잃는다.", boss.StaminaDebt))
		end
		if boss.Standing == "Buff" then
			add("BuffCell", "버프 칸", "▲", Color3.fromRGB(70, 225, 255), nil, "이 칸에 서 있는 동안 가하는 피해량 +40%, 받는 피해량 −20%.")
		elseif boss.Standing == "Debuff" then
			add("DebuffCell", "버그 칸", "▼", Color3.fromRGB(200, 110, 240), nil, "이 칸에 서 있는 동안 가하는 피해량 −30%, 받는 피해량 +40%.")
		elseif boss.Standing == "Heal" then
			add("HealCell", "회복 칸", "✚", Color3.fromRGB(110, 240, 130), nil, "턴 끝에 이 칸에 서 있으면 최대 체력 30% 회복(회복 불가 중에도 15%).")
		end
	end
	-- 묶임 면역(조율자 미자르·디버그 검수 공통 — BattleSkillEffects.TryBind). 디버그전은 위 검수 칸 줄이 이미 보여 준다
	local bindImmune = status.Immune and status.Immune[ClassResources.BIND] or 0
	if not boss and bindImmune > 1 and not (status.Stacks and (status.Stacks[ClassResources.BIND] or 0) > 0) then
		add("BindImmune", "묶임 면역", "免", Color3.fromRGB(170, 230, 255), bindImmune - 1, string.format("묶인 뒤라 앞으로 %d턴 동안 다시 묶이지 않는다.", bindImmune - 1))
	end
	if status.Shield > 0 then
		add("Shield", "보호막", "盾", Color3.fromRGB(120, 190, 255), status.Shield, "받는 피해를 이 수치만큼 먼저 막는다.")
	end
	if status.Bleed > 0 then
		add("Bleed", "출혈", "血", Color3.fromRGB(230, 90, 90), status.Bleed, "턴 끝에 피해를 받는다. 이 효과로는 죽지 않는다.")
	end
	if status.Poison > 0 then
		add("Poison", "독", "毒", Color3.fromRGB(150, 220, 120), status.Poison, "턴 끝에 피해를 받는다. 이 효과로는 죽지 않는다.")
	end
	if status.Burn > 0 then
		add("Burn", "화상", "火", Color3.fromRGB(255, 150, 70), status.Burn, string.format("턴 끝에 최대 체력 %d%% 화염 피해. 이 효과로는 죽지 않는다.", status.Burn))
	end
	if status.Oil > 0 then
		add("Oil", "기름", "油", Color3.fromRGB(200, 180, 120), status.Oil, string.format("%d턴 동안 화염 피해 +50%%.", status.Oil))
	end
	-- 몹이 건 상태(보정값으로 저장됨): [포자] 쌓인 수 · [진흙]
	for _, modifier in status.Modifiers or {} do
		if modifier.Kind == "Spore" then
			add("Spore", "포자", "胞", Color3.fromRGB(183, 160, 90), math.floor(modifier.Value), "쌓인 수 5마다 받는 피해 한 대에 +1.")
		elseif modifier.Kind == "Mud" then
			add("Mud", "진흙", "泥", Color3.fromRGB(122, 98, 68), nil, "한 턴에 상하좌우 한 칸까지만 옮길 수 있다.")
		end
	end

	--[[
		직업 자원. 순서를 고정해야 매 턴 자리가 흔들리지 않는다(해시 순회는 실행마다 순서가 달라진다).
		음표는 4·8·16분음표를 아이콘 셋으로 따로(2026-10-04 사용자: 하나로 묶으니 분음표마다 다른 개수가 안 보인다).
	]]
	local ids = {}
	for id in status.Stacks do
		table.insert(ids, id)
	end
	table.sort(ids)
	local noteTotal = 0
	for _, id in ids do
		local count = status.Stacks[id]
		local label = ClassResources.Label(id)
		if NOTE_IDS[id] then
			noteTotal += count
		elseif count > 0 then
			add(id, label, utf8.char(utf8.codepoint(label, 1)), Color3.fromRGB(255, 205, 90), count, keywordLine(label) or (label .. " — 직업 자원."))
		end
	end
	-- 음악가면(또는 음표가 하나라도 있으면) 음표 아이콘 하나에 숫자 셋(2026-10-04 사용자): 오른쪽 아래 4분 · 왼쪽 아래 8분 · 왼쪽 위 16분.
	-- 스킬이 "음표를 얻음"이라 한 아이콘이되, 분음표마다 개수가 달라 셋을 따로 보인다(0 이어도)
	if noteTotal > 0 or classId == "Musician" then
		local q = status.Stacks[ClassResources.QUARTER] or 0
		local e = status.Stacks[ClassResources.EIGHTH] or 0
		local x = status.Stacks[ClassResources.SIXTEENTH] or 0
		table.insert(list, {
			Id = "Notes",
			Name = "음표",
			Glyph = "",
			Color = Color3.fromRGB(255, 170, 220),
			Count = nil,
			-- { 기호, 개수, 모서리, 색 }
			Multi = {
				{ "♩", q, "BR", Color3.fromRGB(255, 205, 235) },
				{ "♪", e, "BL", Color3.fromRGB(255, 140, 205) },
				{ "♬", x, "TL", Color3.fromRGB(230, 90, 185) },
			},
			Desc = (keywordLine("음표") or "음표 — 음악가 자원.") .. string.format("\n4분음표 %d · 8분음표 %d · 16분음표 %d (합 %d)", q, e, x, noteTotal),
		})
	end
	return list
end

function BattleClient:_refreshStatusLine(snapshot: any)
	local status = snapshot and snapshot.AllyStatus
	if not status then
		self.hud:SetEffects({})
		return
	end
	self.hud:SetEffects(buildEffects(snapshot, status, snapshot.AllyClassId, true))
end

--[[
	적 체력 실시간(2026-10-03 사용자: "적의 HP가 실시간으로 줄어드는 게 보이게").
	서버 스냅샷은 스킬을 쓰자마자(맞기 전에) 깎인 체력을 보낸다. 그대로 그리면 맞기도 전에 체력바가 줄고,
	이름표는 연출이 끝난 뒤에야 한꺼번에 줄었다. 그래서 적마다 "보이는 체력"(hpShown)을 따로 두고
	  - 연출 중이 아니면 서버 값 그대로
	  - 연출 중이면 앞 값을 지키다가, 피해 숫자가 뜰 때마다(CombatDirector.OnDamage) 그만큼 깎는다(서버 값 아래로는 안 내려감)
	  - 연출이 끝나면 서버 값으로 맞춘다
	회복으로 서버 값이 더 크면 바로 올린다.
]]
function BattleClient:_hpView(snapshot: any): any
	if not snapshot or not snapshot.Units then
		return snapshot
	end
	self.hpShown = self.hpShown or {}
	self.shieldShown = self.shieldShown or {}
	local busy = self:_busy()
	local units = {}
	for id, u in snapshot.Units do
		if (u.Side == "Enemy" or self.partyMode) and u.Health then
			local shown = self.hpShown[id]
			if not busy or shown == nil or u.Health > shown then
				shown = u.Health
			end
			self.hpShown[id] = shown
			local guard = self.shieldShown[id]
			if not busy or guard == nil or (u.Shield or 0) > guard then
				self.shieldShown[id] = u.Shield or 0
			end
			local shield = if u.Side == "Enemy" then self.shieldShown[id] else u.Shield
			if shown ~= u.Health or shield ~= u.Shield then
				local c = table.clone(u)
				c.Health, c.Shield = shown, shield
				units[id] = c
				continue
			end
		end
		units[id] = u
	end
	local view = table.clone(snapshot)
	view.Units = units
	return view
end

--[[
	적에게 걸린 상태이상을 이름표 아래 칩으로, 특수 상태이상은 몸에 윤곽선으로(2026-12-22 사용자:
	"융해같이 특수 상태이상을 적용시키면 눈에 보이도록"). 윤곽선은 GLOW 순서로 가장 앞의 하나.
]]
local DOT_KEYS = { "Bleed", "Poison", "Burn", "Oil" }
local GLOW = { "Melt", "Opening", "Pull", "Depolar", "Marionette", "Strung", "Brand", "Tetanus", "Shock", "Zeal", "Bind" }

local function enemyMarks(unit: any): { { Name: string, Count: number, Color: Color3, Id: string } }
	local out = {}
	local function add(kid: string, count: number)
		local kw = count > 0 and Keywords.Get(kid)
		if kw then
			table.insert(out, { Id = kid, Name = kw.Name, Count = count, Color = if kw.Color then Color3.fromHex(kw.Color) else Color3.new(1, 1, 1) })
		end
	end
	for _, kid in DOT_KEYS do
		add(kid, unit[kid] or 0)
	end
	local ids = {}
	for kid, count in unit.Stacks or {} do
		if count > 0 then
			table.insert(ids, kid)
		end
	end
	table.sort(ids)
	for _, kid in ids do
		add(kid, unit.Stacks[kid])
	end
	return out
end

-- 적 머리 위 이름표: 이름 · 보이는 체력 · 그로기 · 상태이상 칩
function BattleClient:_setEnemyInfo(id: string, unit: any)
	local model = self.director and self.director:Model(id)
	local label = model and model.PrimaryPart and model.PrimaryPart:FindFirstChild("Info")
	local info = label and label:FindFirstChild("Info")
	if info and info:IsA("TextLabel") then
		local hp = (self.hpShown and self.hpShown[id]) or unit.Health
		local guard = (self.shieldShown and self.shieldShown[id]) or unit.Shield or 0
		info.Text = string.format("%s  %d/%d%s%s%s", unit.Name, hp, unit.MaxHealth, if guard > 0 then string.format("\n보호막 %d", guard) else "", if unit.GrowLeft then string.format("  [성장 %d]", unit.GrowLeft) else "", if unit.Stunned then "  ★그로기" else "")
	end
	local row = label and label:FindFirstChild("Marks")
	if not row or not model then
		return
	end
	local marks = enemyMarks(unit)
	local key = ""
	for _, m in marks do
		key ..= m.Id .. m.Count .. ","
	end
	if row:GetAttribute("Key") == key then
		return
	end
	row:SetAttribute("Key", key)
	for _, child in row:GetChildren() do
		if child:IsA("TextLabel") then
			child:Destroy()
		end
	end
	local glow: Color3? = nil
	for order, m in marks do
		make("TextLabel", {
			Name = m.Id,
			LayoutOrder = order,
			AutomaticSize = Enum.AutomaticSize.X,
			Size = UDim2.fromOffset(0, 16),
			BackgroundColor3 = Color3.fromRGB(21, 17, 15),
			BackgroundTransparency = 0.25,
			BorderSizePixel = 0,
			Text = string.format(" %s %d ", m.Name, m.Count),
			TextColor3 = m.Color,
			Font = Enum.Font.GothamBold,
			TextSize = 11,
		}, row)
	end
	for _, gid in GLOW do
		for _, m in marks do
			if m.Id == gid then
				glow = m.Color
				break
			end
		end
		if glow then
			break
		end
	end
	local outline = model:FindFirstChild("StatusGlow") :: Highlight?
	if glow then
		if not outline then
			outline = make("Highlight", { Name = "StatusGlow", FillTransparency = 0.82, OutlineTransparency = 0.1, DepthMode = Enum.HighlightDepthMode.Occluded }, model)
		end
		(outline :: Highlight).OutlineColor = glow;
		(outline :: Highlight).FillColor = glow
	elseif outline then
		outline:Destroy()
	end
end

-- (임시) 플레이어 체력을 전투 중에 보여 준다.
function BattleClient:_refreshHpLabel(snapshot: any)
	if not self.hpLabel then
		return
	end
	local me = snapshot and snapshot.Units and snapshot.Units.player
	if not me then
		return
	end
	self.hpLabel.Text = string.format("체력 %d / %d", me.Health, me.MaxHealth)
	self.hud:SetVitals(me.Health, me.MaxHealth, snapshot.AllyStamina or 0, snapshot.AllyMaxStamina or 0)
end

-- 지금 고른 스킬. 서버가 준 목록에서 찾는다.
--[[
	스킬 범위가 몇 단계 자랐는지. 서버가 스냅샷 스킬 목록에 실제 값(카드 규칙까지 반영한 `Grow`)을
	실어 보내면 그것을 쓰고, 없으면(옛 서버) 자원 스택으로 어림한다. 미리보기가 판정과 같아야 한다.
]]
function BattleClient:_growCount(skill: any, rawStack: number): number
	for _, entry in self.allySkills or {} do
		if entry.Id == skill.Id and entry.Grow then
			return entry.Grow
		end
	end
	return BattleSkills.GrowCount(skill, rawStack)
end

function BattleClient:_selectedSkill(): any
	local skills = self.allySkills or {}
	local chosen = skills[self.selectedSkill] or skills[1]
	if not chosen then
		return nil
	end
	return BattleSkills.ById(chosen.Id)
end

--[[
	스킬이 맞힐 적을 모양(모션) 묶음별로 미리 구한다. 연출이 누구에게 돌진하고 누가 움찔할지
	정하는 데만 쓴다 — 실제 피해·대상은 서버 사건이 알려 준다(_consumeEvents).
]]
function BattleClient:_predictTargets(skillId: string): { { string } }
	local snapshot = self.snapshot
	local skill = BattleSkills.ById(skillId)
	local me = snapshot and snapshot.Units.player
	local groups: { { string } } = {}
	if not skill or not me or not me.X then
		return groups
	end
	local grid = self:_gridFromSnapshot()
	local rawStack = (
		skill.GrowResource
		and snapshot.AllyStatus
		and snapshot.AllyStatus.Stacks
		and snapshot.AllyStatus.Stacks[skill.GrowResource]
	) or 0
	local growCount = self:_growCount(skill, rawStack)
	for _, shape in BattleSkills.AllShapes(skill) do
		local ids = {}
		for _, id in BattleSkills.Targets(grid, "Ally", me.Y, shape, growCount, me.X) do
			local unit = snapshot.Units[id]
			if unit and unit.Alive and unit.Side == "Enemy" then
				table.insert(ids, id)
			end
		end
		-- 벨 수 있는 수 제한(결투 신청 = 가장 앞의 적 하나): 서버 ResolveSkill 과 같게 앞 열부터, 같으면 내 줄에 가까운 적부터
		if skill.MaxTargets and #ids > skill.MaxTargets then
			table.sort(ids, function(a, b)
				local ua, ub = snapshot.Units[a], snapshot.Units[b]
				local ka = ua.X * 10 + math.abs(ua.Y - me.Y)
				local kb = ub.X * 10 + math.abs(ub.Y - me.Y)
				if ka ~= kb then
					return ka < kb
				end
				return a < b
			end)
			for index = #ids, skill.MaxTargets + 1, -1 do
				table.remove(ids, index)
			end
		end
		table.insert(groups, ids)
	end
	return groups
end

function BattleClient:_onGridState(snapshot: any)
	self.snapshot = snapshot
	if snapshot then
		self.partyMode = snapshot.PartyMode == true
	end
	if self.trial then
		self.trial:Seen(snapshot)
	end
	-- 보스 정보 창이 열려 있으면 체력·예고를 새 스냅샷으로 고쳐 그린다(보스가 없어졌으면 닫는다)
	if self.hud and self.hud:IsBossInfoOpen() then
		if snapshot and snapshot.Boss then
			self.hud:ShowBossInfo(snapshot)
		elseif snapshot and snapshot.Callisto then
			self.hud:ShowCallistoInfo(snapshot)
		else
			self.hud:ShowSoloInfo(snapshot) -- 샌드웜(없으면 닫는다)
		end
	end

	if not snapshot then
		--[[
			전투가 끝났다. 마지막 일격·쓰러짐 연출이 끝난 뒤에 치운다
			(서버는 끝나기 직전 상태를 먼저 보내 준다 — BattleService:_settle).
		]]
		task.spawn(function()
			local waited = 0
			-- 파티 전투는 마지막 행동들이 대기열에 남아 있을 수 있고, 난무 컷신(5.7초)으로 끝낼 수도 있어 넉넉히 기다린다
			while self.director and (self:_busy() or self.director:IsBusy()) and waited < 9 do
				waited += task.wait(0.1)
			end
			if self.snapshot == nil then
				self:_teardownBattle()
			end
		end)
		return
	end

	-- 재시작 등으로 **다른 판**이 왔으면 앞 판을 바로 치우고 새로 깐다(자리가 바뀔 수 있다)
	if self.active and snapshot.BattleSeq and snapshot.BattleSeq ~= self.battleSeq then
		self:_teardownBattle()
	end
	if not self.active then
		self.battleSeq = snapshot.BattleSeq or 0
		self:_setupBattle()
	end

	self:_bossBoard(snapshot)
	-- 디버그전: 플레이어 차례(막을 공격이 없고 기다리는 위협도 없음)면 서브코어가 한 바퀴 돌고 제 칸 위에 멈춘다, 디버그 차례면 다시 천천히 공전
	if self.director and snapshot.Boss then
		local playerTurn = not self.threatWaiting and not self.pendingThreat and #(snapshot.Threats or {}) == 0
		self.director:SetBossLock(playerTurn)
	end
	-- 보스 체력바(부위별 체력·페이즈·스테미나·버프·이번 턴 예고). 체력은 맞는 순간마다 줄어드는 보이는 값(_hpView)
	self.hud:SetBoss(self:_hpView(snapshot))
	self.hud:SetCallisto(self:_hpView(snapshot))
	self:_bossAlerts(snapshot)
	self:_callistoAlerts(snapshot)
	self:_callistoField(snapshot)
	self:_callistoGimmickUi(snapshot)
	if self.partyMode then
		-- 파티 전투: 사건을 먼저 대기열에 넣어야 아래 '연출 중' 판정이 맞다(아직 안 튼 행동의 결과를 미리 그리지 않게)
		self:_consumeEvents(snapshot)
	else
		self:_refreshSkillBar(snapshot)
		self:_refreshStance(snapshot)
		self:_refreshStatusLine(snapshot)
		self:_refreshHpLabel(snapshot)
	end
	-- 연출(스킬·죽음·적 공격) 중이면 적 자리 갱신을 미룬다 — 모션이 끝나야 적이 움직이게
	if self.director and self:_busy() then
		self.pendingRender = true
	else
		self.pendingRender = false
		self:_renderUnits()
		self:_boneField(snapshot)
		self:_paintTiles()
	end
	self:_consumeEvents(snapshot)

	if #snapshot.Log > 0 then
		self.hud:SetLog(if PartyHud then PartyHud.Readable(snapshot.Log[#snapshot.Log]) else snapshot.Log[#snapshot.Log])
	end
	if snapshot.Notice then
		self.hud:SetLog(if PartyHud then PartyHud.Readable(snapshot.Notice) else snapshot.Notice)
	end
	if self.partyMode then
		self:_refreshParty()
	end
	-- 테스터가 막 걸렸으면 화면 가운데 크게 한 번
	local tester = snapshot.Boss and snapshot.Boss.Tester or 0
	if tester > (self.lastTester or 0) then
		self.hud:Flash("테스터", "가하는 피해량 +3500% · 치명 +100% · 받는 피해 −80%", BattleHud.Colors.Gold)
	end
	self.lastTester = tester

	--[[
		서버가 "이 적이 너를 노린다"고 알려주면 회피 QTE를 띄운다.
		바로 띄우지 않고, 내 스킬 연출이 끝난 뒤 적이 웅크려 떠는(예고) 동안 띄운다
		(RenderStepped 의 `_pumpThreat`).
	]]
	local threats = snapshot.Threats or {}
	if #threats > 0 and not self.qte and not self.partyMode then
		self.pendingThreat = threats[1]
		self.threatWaiting = true
		if self.director then
			self.director:Windup(threats[1].Id, true)
		end
	end
end

--[[
	보스 디버그 판(지워진 칸·버프/버그 칸). 지운 칸은 드래그가 피하도록 기억하고,
	새로 지워진 칸엔 조각이 튀고, 버프/버그 칸이 새로 깔리면 서브코어-패치가 손을 든다.
]]
--[[
	아이디어 8(2026-10-03 사용자): 페이즈가 오르면 화면 글자(ERROR → FATAL)로 알리고, 원한·마지막 발악도 한 번씩 띄운다.
	보스 연출(공전·자전·이펙트 크기)은 DebugBoss.Phase 로 페이즈만큼 커진다.
]]
local PHASE_FLASH = {
	[2] = { "2페이즈", "부위마다 새 기술을 쓴다" },
	[3] = { "3페이즈", "부위마다 두 번 행동한다" },
	[4] = { "4페이즈", "가하는 피해 +30%" },
}
--[[
	칼리스토 알림(2026-10-31): 처음 · 페이즈가 바뀔 때 · [작은 곰 자리]를 얻을 때 · 장판을 깔 때 한 번씩 화면 가운데 글.
]]
local CALLISTO_FLASH = Color3.fromRGB(150, 190, 255)
-- 페이즈마다 기본 표정(그린 얼굴 — Combat/Callisto): 1 관찰자 · 2 결의 · 3 슬픔(눈물)
local CALLISTO_PAGE_MOOD = { [1] = "Observe", [2] = "Resolve", [3] = "Sorrow" }

-- 미뤄 둔 컷신: 처음 나타날 때 등장(왼발 → 의수 칼날 시험), 페이즈가 바뀌면 2·3페이즈 컷신 — 연출이 한가해지면 튼다.
-- 페이즈 모습·우주는 컷신이 그 순간에 바꾸고, 끝나면 보이는 페이즈(callistoShown)를 올린다(그 전엔 스냅숏이 앞질러 바꾸지 않게)
function BattleClient:_callistoCutscene()
	local want = self.callistoCutscene
	local director = self.director
	if not want or not director or director:IsBusy() or self.qte then
		return
	end
	if not director:Has(want.Id) then
		return
	end
	self.callistoCutscene = nil
	director:PlaySkill(want.Id, want.Skill, { {} }, function()
		if self.director == director then
			self.callistoShown = math.max(self.callistoShown or 1, want.Page)
			self:_callistoLook(want.Id)
		end
	end)
end

-- 보이는 페이즈대로 칼리스토 표정·모습·무기·배경 우주를 맞춘다(컷신 없이 들어온 경우 — 재접속·중간 합류 — 도 여기서)
function BattleClient:_callistoLook(id: string)
	local director = self.director
	local page = self.callistoShown or 1
	if not director then
		return
	end
	director:SetMood(id, CALLISTO_PAGE_MOOD[page] or "Observe")
	director:SetCallistoPage(id, page)
	if page >= 2 then
		director:SwapWeapon(id, "CallistoHammer")
		if not CallistoSpace.IsShown() then
			CallistoSpace.Show(1)
			CallistoSpace.Spin(if page >= 3 then 1.6 else 0.12, 1)
		end
		CallistoSpace.Galaxy(page >= 3, 2)
	end
	self:_callistoPlatform(id)
end

--[[
	2026-11-06 사용자: "2페이즈에 진입했을 때 전장이 하늘전장이라면, 칼리스토가 밟고 있는 발판을 투명하게 처리한다."
	하늘 전장(arena.Kind == "Sky")이고 보이는 페이즈가 2 이상이면 이 사람 화면에서만(LocalTransparencyModifier) 전장 바닥 판(서버가 지은 SkyArenas/ArenaNN —
	한 장이라 통째로)과 그 가장자리 난간 넷, 칼리스토가 선 칸을 투명하게 — 우주에 떠 있는 느낌. 지상 전장·1페이즈면 그대로. id = nil 이면 전부 되돌린다(전투가 끝날 때).
	아군·다른 적 칸은 그대로(범위 표시가 거기 칠해진다).
	2026-12-19 사용자: "각 테마에 맞춰서 배경도 바뀌게 해줘" — 하늘 전장은 처음부터 테마 배경(ArenaScenery)이 바닥을 대신하므로
	서버가 지은 판·난간(옆 칸 것까지)은 싸우는 내내 안 보이게 하고, 2페이즈가 되면 배경도 걷는다.
]]
function BattleClient:_callistoPlatform(id: string?)
	local arena = self.arena
	local hidden: { [BasePart]: boolean } = {}
	local sky = self.active and arena and arena.Kind == "Sky"
	local floors = workspace:FindFirstChild("SkyArenas")
	for _, part in if sky and floors then floors:GetChildren() else {} do
		if part:IsA("BasePart") then
			hidden[part] = true
		end
	end
	if sky and id and (self.callistoShown or 1) >= 2 then
		ArenaScenery.Hide()
		local unit = self.snapshot and self.snapshot.Units and self.snapshot.Units[id]
		local cells = if unit then (unit.Cells or (if unit.X then { { unit.X, unit.Y } } else {})) else {}
		for _, c in cells do
			local row = self.tiles and self.tiles.Enemy[c[2]]
			local tile = row and row[c[1]]
			if tile then
				hidden[tile] = true
			end
		end
	end
	local before: { [BasePart]: boolean } = self.platformHidden or {}
	for part in before do
		if not hidden[part] and part.Parent then
			part.LocalTransparencyModifier = 0
		end
	end
	for part in hidden do
		part.LocalTransparencyModifier = 1
	end
	self.platformHidden = hidden
	self:_syncTiles()
end

--[[
	2026-11-06 사용자: "배치와 스킬 지정을 마치면 타일을 숨기고, 턴이 시작될 때 다시 표시한다."
	칸(윤곽·글자)이 보이는지 한 곳에서 정한다 — (2026-11-06 사용자: 연출 중 칸 숨김은 롤백 — 칸은 늘 보인다) 보스 디버그의 적 쪽 칸(늘 숨김) · 칼리스토가 선 칸(하늘 전장 2페이즈).
	칸 말고 따로 깔린 표시(위협 레이저·검수 칸 묶음·몸 윤곽)는 건드리지 않는다 — 적 공격 예고는 연출 중에도 보여야 피할 곳을 안다.
]]
function BattleClient:_syncTiles()
	local tiles = self.tiles
	if not tiles then
		return
	end
	local snapshot = self.snapshot
	local keep: { [BasePart]: boolean } = self.platformHidden or {}
	for side, rows in tiles :: any do
		local sideOff = side == "Enemy" and snapshot ~= nil and snapshot.Boss ~= nil
		for _, row in rows do
			for _, part in row do
				local off = sideOff or keep[part] == true
				part.LocalTransparencyModifier = if off then 1 else 0
				local box = part:FindFirstChild("Mark") :: SurfaceGui?
				if box then
					box.Enabled = not off
				end
				local tag = part:FindFirstChild("Tag") :: BillboardGui?
				if tag then
					tag.Enabled = not off
				end
			end
		end
	end
	-- 2026-12-05: 보스 부위마다 큰 칸 하나(부위 정의의 Cells)
	local boss = snapshot and snapshot.Boss
	local parts = boss and EnemyDefinitions.IsValid(boss.Id) and EnemyDefinitions.Get(boss.Id).Parts
	BattleStage.SetPartTiles(tiles, self.layout, GRID_WIDTH, GRID_HEIGHT, self.rayParams, parts or nil, snapshot and snapshot.Units)
end

function BattleClient:_callistoAlerts(snapshot: any)
	local view = snapshot.Callisto
	if not view then
		self.callistoSeen = nil
		return
	end
	-- 배경 우주는 전투 필드 가운데에(이 사람 카메라 아래 — 전투 칸 위에 선 사람에게만)
	CallistoSpace.SetCenter(self.layout.Origin.Position)
	local seen = self.callistoSeen
	if not seen then
		self.callistoSeen = { Page = view.Page, Ursa = view.UrsaMinor, Field = view.Field }
		-- 처음 본 페이즈는 컷신 없이 그대로(1페이즈면 등장 컷신이 따로)
		self.callistoShown = view.Page
		self:_callistoLook(view.UnitId)
		self.hud:Flash(view.PageName, nil, CALLISTO_FLASH)
		if (snapshot.Turn or 1) <= 1 then
			self.callistoCutscene = { Id = view.UnitId, Skill = "CallistoIntro", Page = 1 }
		end
		return
	end
	self:_callistoLook(view.UnitId)
	if view.Page ~= seen.Page then
		seen.Page = view.Page
		self.callistoCutscene = { Id = view.UnitId, Skill = if view.Page >= 3 then "CallistoPhase3" else "CallistoPhase2", Page = view.Page }
		self.hud:Flash(view.PageName, if view.Page >= 3 then "체력을 1%까지 깎으면 끝난다" else nil, CALLISTO_FLASH)
	end
	if view.UrsaMinor and not seen.Ursa then
		self.hud:Flash("작은 곰 자리", "아스트로 세시가 열렸다", Color3.fromRGB(236, 186, 78))
	end
	seen.Ursa = view.UrsaMinor
	if (view.Field or 0) > 0 and (seen.Field or 0) == 0 then
		self.hud:Flash("뭇별 아래에 잠기리", string.format("장판 %d턴 — 매 턴 최대 체력 5%%", view.Field + 1), CALLISTO_FLASH)
	end
	seen.Field = view.Field
	-- 2페이즈
	if view.Chilseong and not seen.Chilseong then
		self.hud:Flash("칠성군", "[성위 - 칠성]을 모은다", Color3.fromRGB(255, 224, 138))
	end
	seen.Chilseong = view.Chilseong
	if view.Dipper and not seen.Dipper then
		self.hud:Flash("메갈리 아르크토스", "[성위 - 칠성] 7 — 다음 턴 북두칠성!", Color3.fromRGB(255, 120, 100))
	end
	seen.Dipper = view.Dipper
	if view.AlcorId and view.AlcorId ~= seen.Alcor then
		self.hud:Flash("알코르", "이번 턴에 처치하지 못하면 [미자르] — 다음 턴 [알카이드] 1", Color3.fromRGB(214, 160, 255))
	end
	seen.Alcor = view.AlcorId
end

--[[
	장판(뭇별 아래에 잠기리)이 남아 있는 동안 양 진영 칸 위에 밤하늘 막 + 별 점. 장판이 끝나면 걷는다(전투가 끝나면 folder 와 함께 사라진다).
]]
--[[
	칼리스토 추적 기믹 칩 · 케노스 피니셔(2026-11-06 밤): 기믹 칩(조건 충족이 바뀔 때마다 서버 스냅샷으로 갱신) · 핀 폴 게이지 ·
	상공 대기 / 스턴 루프(_callistoHold).
]]
function BattleClient:_callistoGimmickUi(snapshot: any)
	local view = snapshot.Callisto
	self.hud:SetGimmick(view and view.Gimmick)
	self.hud:SetPin(view and view.Finisher)
	if not view then
		return
	end
	-- FINISHER · PIN! 컷인은 뺐다(2026-11-07 사용자: "피니셔 안내가 이펙트를 다 가려버려. 그냥 피니셔 안내를 없애버리자." · PIN! 도 "그것도 가려줘")
	if not view.Finisher then
		self.perchDone = false
	end
end

-- 상공 대기(턴 B) · 추락 스턴 동안 칼리스토의 기본 자세를 그 루프 모션으로(Fx 는 루프 첫 진입에서 한 번만 — CombatDirector:Hold). 연출 중엔 미룬다
function BattleClient:_callistoHold()
	local view = self.snapshot and self.snapshot.Callisto
	local director = self.director
	if not view or not director or not director:Has(view.UnitId) then
		return
	end
	local want = nil
	if view.Stunned then
		want = "CallistoKenosStun"
	elseif view.Finisher and view.Finisher.Stage == 2 and not self.perchDone then
		want = "CallistoKenosPerch"
	end
	if want ~= nil and (director:IsBusy() or self.pendingThreat or self.threatWaiting) then
		return
	end
	director:Hold(view.UnitId, want)
end

-- Fx ctx 로 넘길 칸 타일(빛 칸 · 로프 열 1·6 · 예고 칸) — 칸 목록 {x, y} 를 아군 칸 BasePart 목록으로
function BattleClient:_fxTiles(info: any?)
	local director = self.director
	if not director then
		return
	end
	local function tilesOf(cells: { { number } }?): { BasePart }?
		if not cells then
			return nil
		end
		local list = {}
		for _, c in cells do
			local tile = self.tiles.Ally[c[2]] and self.tiles.Ally[c[2]][c[1]]
			if tile then
				table.insert(list, tile)
			end
		end
		return list
	end
	director.ThreatTiles = tilesOf(info and info.Cells)
	director.SafeTiles = tilesOf(info and info.Safe)
	director.RopeTiles = tilesOf(info and info.Rope)
	director.Strong = info ~= nil and info.Strong == true
end

--[[
	샌드웜의 뼈(snapshot.Bones): 칸마다 반쯤 묻힌 뼈 더미. 새로 솟는 뼈는 땅에서 올라오고, 먹히거나 부서진 뼈는 가라앉는다.
	조각 표 = { 크기, 자리, 각도 } — 칸 가운데 기준, 손으로 놓음.
]]
local BONE_PIECES = {
	{ Vector3.new(0.34, 2.2, 0.4), Vector3.new(-1.0, 0.7, -0.5), Vector3.new(8, 0, -24) }, -- 갈비 셋
	{ Vector3.new(0.34, 2.6, 0.4), Vector3.new(-0.2, 0.85, -0.6), Vector3.new(6, 0, -18) },
	{ Vector3.new(0.34, 2.0, 0.4), Vector3.new(0.6, 0.6, -0.5), Vector3.new(10, 0, -28) },
	{ Vector3.new(2.6, 0.36, 0.36), Vector3.new(0.1, 0.2, 0.7), Vector3.new(0, 24, 6) }, -- 긴뼈와 두 끝마디
	{ Vector3.new(0.55, 0.6, 0.7), Vector3.new(-1.1, 0.1, 1.2), Vector3.new(0, 24, 6) },
	{ Vector3.new(0.55, 0.6, 0.7), Vector3.new(1.3, 0.35, 0.2), Vector3.new(0, 24, 6) },
}
function BattleClient:_boneField(snapshot: any)
	local shown: { [string]: Model } = (self :: any).boneModels or {}
	;(self :: any).boneModels = shown
	local want: { [string]: BasePart } = {}
	for _, bone in snapshot.Bones or {} do
		local tile = self.tiles and self.tiles[bone.Side][bone.Y][bone.X]
		if tile then
			want[bone.Side .. bone.X .. "," .. bone.Y] = tile
		end
	end
	local info = TweenInfo.new(0.35, Enum.EasingStyle.Back, Enum.EasingDirection.Out)
	for key, model in shown do
		if not want[key] or not model.Parent then
			shown[key] = nil
			for _, part in model:GetChildren() do
				TweenService:Create(part :: BasePart, TweenInfo.new(0.3), { CFrame = (part :: BasePart).CFrame - Vector3.new(0, 3, 0), Transparency = 1 }):Play()
			end
			task.delay(0.35, model.Destroy, model)
		end
	end
	for key, tile in want do
		if shown[key] then
			continue
		end
		local model = Instance.new("Model")
		model.Name = "Bone"
		local base = CFrame.new(tile.Position + Vector3.new(0, tile.Size.Y / 2, 0))
		for _, piece in BONE_PIECES do
			local part = Instance.new("Part")
			part.Anchored, part.CanCollide, part.CanQuery, part.CanTouch = true, false, false, false
			part.Material = Enum.Material.SmoothPlastic
			part.Color = Color3.fromRGB(226, 214, 184)
			part.Size = piece[1]
			local at = base * CFrame.new(piece[2]) * CFrame.Angles(math.rad(piece[3].X), math.rad(piece[3].Y), math.rad(piece[3].Z))
			part.CFrame = at - Vector3.new(0, 3, 0)
			part.Parent = model
			TweenService:Create(part, info, { CFrame = at }):Play()
		end
		model.Parent = self.folder
		shown[key] = model
	end
	-- 먹은 만큼 샌드웜의 목 마디가 켜진다
	for id, actor in if self.director then self.director.Actors else {} do
		if actor.Rig.SetCharge then
			local unit = snapshot.Units[id]
			actor.Rig:SetCharge(unit and unit.Stacks and unit.Stacks.Gorge or 0)
		end
	end
end

function BattleClient:_callistoField(snapshot: any)
	local view = snapshot.Callisto
	self:_callistoSheet("callistoField", view ~= nil and (view.Field or 0) > 0, { "Ally", "Enemy" }, Color3.fromRGB(40, 54, 140), true)
	-- 알리오스 장판(2페이즈): 아군 칸만, 금빛
	self:_callistoSheet("aliothField", view ~= nil and (view.Aliot or 0) > 0, { "Ally" }, Color3.fromRGB(255, 200, 110), false)
end

-- 칸 위에 얇은 빛 막(+ 별 점) 한 겹. key = self 에 둘 이름, on 이 거짓이면 걷는다
function BattleClient:_callistoSheet(key: string, on: boolean, sides: { string }, color: Color3, specks: boolean)
	local current = (self :: any)[key]
	if not on then
		if current then
			current:Destroy()
			;(self :: any)[key] = nil
		end
		return
	end
	if current and current.Parent or not self.tiles or not self.folder then
		return
	end
	local folder = Instance.new("Folder")
	folder.Name = key
	for _, side in sides do
		for y = 1, GRID_HEIGHT do
			for x = 1, GRID_WIDTH do
				local tile = self.tiles[side][y][x]
				local sheet = Instance.new("Part")
				sheet.Name = "Night"
				sheet.Anchored, sheet.CanCollide, sheet.CanQuery, sheet.CanTouch, sheet.CastShadow = true, false, false, false, false
				sheet.Material = Enum.Material.Neon
				sheet.Color = color
				sheet.Transparency = 0.82
				sheet.Size = Vector3.new(tile.Size.X * 0.98, 0.04, tile.Size.Z * 0.98)
				sheet.CFrame = tile.CFrame + Vector3.new(0, tile.Size.Y / 2 + 0.06, 0)
				sheet.Parent = folder
				if specks and (x + y * 2) % 3 == 0 then
					local speck = Instance.new("Part")
					speck.Name = "Star"
					speck.Anchored, speck.CanCollide, speck.CanQuery, speck.CanTouch, speck.CastShadow = true, false, false, false, false
					speck.Material = Enum.Material.Neon
					speck.Color = Color3.fromRGB(200, 225, 255)
					speck.Size = Vector3.new(0.3, 0.3, 0.3)
					speck.Shape = Enum.PartType.Ball
					speck.CFrame = tile.CFrame + Vector3.new((x % 2 - 0.5) * 1.6, 5 + (y % 3), ((x + y) % 2 - 0.5) * 1.6)
					speck.Parent = folder
				end
			end
		end
	end
	folder.Parent = self.folder
	;(self :: any)[key] = folder
end

function BattleClient:_bossAlerts(snapshot: any)
	local boss = snapshot.Boss
	if not boss then
		self.bossSeen = nil
		DebugBoss.Phase = 1
		return
	end
	DebugBoss.Phase = boss.Phase or 1
	local seen = self.bossSeen
	if not seen then
		-- 전투 처음: 판 변주만 알린다
		self.bossSeen = { Phase = boss.Phase or 1, FirstBroken = boss.FirstBroken, LastStand = boss.LastStand, Variant = boss.Variant }
		for _, v in GridBattle.BOSS_VARIANTS do
			if v.Id == boss.Variant then
				self.hud:Flash("판 변주: " .. v.Name, v.Text, BattleHud.Colors.Gold or Color3.fromRGB(236, 186, 78))
			end
		end
		return
	end
	-- 판 변주는 턴마다 바뀐다(2026-10-03) — 바뀌면 한 번 띄운다
	if boss.Variant ~= seen.Variant then
		seen.Variant = boss.Variant
		for _, v in GridBattle.BOSS_VARIANTS do
			if v.Id == boss.Variant then
				self.hud:Flash("판 변주: " .. v.Name, v.Text, BattleHud.Colors.Gold or Color3.fromRGB(236, 186, 78))
			end
		end
	end
	if (boss.Phase or 1) > seen.Phase then
		local f = PHASE_FLASH[boss.Phase]
		if f then
			self.hud:Flash(f[1], f[2], if boss.Phase >= 4 then BattleHud.Colors.Red else Color3.fromRGB(236, 186, 78))
		end
		seen.Phase = boss.Phase
	end
	if boss.FirstBroken and not seen.FirstBroken then
		seen.FirstBroken = boss.FirstBroken
		local id = "Grudge_" .. boss.FirstBroken
		local def = GridBattle.BOSS_BUFFS[id]
		if def then
			self.hud:Flash("원한 — " .. def.Name, "먼저 부순 부위에 디버그가 반응함", BattleHud.Colors.Red)
		end
	end
	if boss.LastStand and not seen.LastStand then
		seen.LastStand = boss.LastStand
		for _, v in GridBattle.BOSS_LAST_STANDS do
			if v.Id == boss.LastStand then
				self.hud:Flash("마지막 발악: " .. v.Name, v.Text, BattleHud.Colors.Red)
			end
		end
	end
end

function BattleClient:_bossBoard(snapshot: any)
	local board = snapshot.Boss
	local gone: { [string]: boolean } = {}
	for _, d in (board and board.Deleted) or {} do
		gone[d.X .. "," .. d.Y] = true
	end
	local mods = {}
	for _, m in (board and board.Mods) or {} do
		table.insert(mods, string.format("%d,%d,%s", m.X, m.Y, m.Kind))
	end
	table.sort(mods)
	local modSig = table.concat(mods, ";")
	if self.layout and self.goneCells then
		for key in gone do
			if not self.goneCells[key] then
				local x, y = string.match(key, "(%d+),(%d+)")
				local cf = BattleArena.CellWorldCFrame(self.layout, "Ally", tonumber(x) :: number, tonumber(y) :: number, GRID_WIDTH, GRID_HEIGHT, self.rayParams)
				CombatVfx.Burst(cf.Position + Vector3.new(0, 0.6, 0), {
					Count = 14,
					Colors = { TILE_DELETE, Color3.fromRGB(70, 220, 255), Color3.fromRGB(40, 34, 60) },
					Size = 0.5,
					Speed = 16,
					Dir = Vector3.new(0, 1, 0),
					Spread = 60,
					Gravity = 40,
					Life = 0.7,
					Material = Enum.Material.Neon,
				})
				CombatVfx.Flash(cf.Position, { Color = TILE_DELETE, Size = 5, Life = 0.3 })
			end
		end
	end
	if self.bossModSig and modSig ~= self.bossModSig and modSig ~= "" and self.director and self.director:Has("boss_PatchArm") then
		self.director:PlaySkill("boss_PatchArm", "PatchCells", { {} })
	end
	self.goneCells = gone
	self.bossModSig = modSig
	-- 버프·충전 예고(2026-10-03): 피해가 없어 적 공격 연출로는 안 나온다 — 새 예고가 오면 그 부위가 바로 시전 모션
	local played = self.bossCastPlayed or {}
	local seen: { [string]: number } = {}
	for _, id in snapshot.Planned or {} do
		seen[id] = (seen[id] or 0) + 1
		local u = snapshot.Units[id]
		local plan = u and u.Plans and u.Plans[seen[id]]
		local sk = plan and BattleSkills.ById(plan.SkillId)
		if sk and (sk.BossKind == "Buff" or sk.BossKind == "Charge") then
			local key = string.format("%d:%s:%d", snapshot.Turn or 0, id, seen[id])
			if not played[key] and self.director and self.director:Has(id) then
				played[key] = true
				self.director:PlaySkill(id, plan.SkillId, { {} })
			end
		end
	end
	self.bossCastPlayed = played
end

-- 서버 사건(스킬·적 공격 결과)을 기다리던 연출에 붙인다
function BattleClient:_consumeEvents(snapshot: any)
	if self.partyMode then
		self:_consumePartyEvents(snapshot)
		return
	end
	for _, ev in snapshot.Events or {} do
		if ev.Seq <= self.lastEventSeq then
			continue
		end
		self.lastEventSeq = ev.Seq
		if ev.Kind == "Skill" and self.pendingSkillPlay then
			self.pendingSkillPlay:SetResult(ev)
			self.pendingSkillPlay = nil
		elseif ev.Kind == "EnemyAttack" and ev.Forced then
			-- 강제 결투 응수로 나간 공격: QTE 없이 서버가 이미 정했다. 앞 연출이 끝날 때마다 한 명씩 차례로 보여 준다
			table.insert(self.forcedAttacks, ev)
			self:_pumpForced()
		elseif ev.Kind == "EnemyAttack" and self.pendingAttackPlay then
			local merged = self.chainResult
			if merged then
				-- 3연타 QTE(2026-11-06): 비트마다 오는 결과를 모아 한 번에 붙인다(비트 하나가 Hit 묶음 하나)
				table.insert(merged.Hits, ev.Hits[1])
				merged.Reflect = (merged.Reflect or 0) + (ev.Reflect or 0)
				merged.ReflectKilled = merged.ReflectKilled or ev.ReflectKilled
				merged.Gimmick = merged.Gimmick or ev.Gimmick
				self.chainLeft -= 1
				if self.chainLeft <= 0 then
					self.chainResult = nil
					self.pendingAttackPlay:SetResult(merged)
					self.pendingAttackPlay = nil
				end
			else
				self.pendingAttackPlay:SetResult(ev)
				self.pendingAttackPlay = nil
			end
		elseif ev.Kind == "Cast" and self.director and self.director:Has(ev.Actor) then
			-- 공격이 아닌 보스 행동(칼리스토 알코르 소환 · 케노스 도발/탑로프/다이브/끌어내림): 모션만
			self:_fxTiles({ Safe = ev.Safe, Rope = ev.Rope, Strong = ev.Strong })
			if ev.SkillId == "CallistoKenosDive" or ev.SkillId == "CallistoKenosFall" then
				self.perchDone = true
				self.director:Hold(ev.Actor, nil)
			end
			self.director:PlaySkill(ev.Actor, ev.SkillId, { {} })
		end
	end
end

-- 강제 결투 응수 연출 대기열을 앞 열 순서대로 하나씩 보여 준다(앞 연출이 끝나길 기다린다)
function BattleClient:_pumpForced()
	if self.forcedRunning then
		return
	end
	self.forcedRunning = true
	task.spawn(function()
		while #self.forcedAttacks > 0 and self.director do
			local waited = 0
			while self.director and self.director:IsBusy() and waited < 8 do
				waited += task.wait(0.1)
			end
			local ev = table.remove(self.forcedAttacks, 1)
			if self.director and ev and self.director:Has(ev.Actor) then
				local play = self.director:PlayEnemyAttack(ev.Actor, ev.SkillId or "SlimeTackle", "player", ev.Grade)
				if play then
					play:SetResult(ev)
				end
				task.wait(0.2)
			end
		end
		self.forcedRunning = false
	end)
end

-- 예고된 적 공격: 앞 연출이 끝났으면 회피 QTE 를 띄운다
function BattleClient:_pumpThreat()
	if not self.threatWaiting or self.qte or self.dragging then
		return
	end
	if self.director and self.director:IsBusy() then
		return
	end
	self.threatWaiting = false
	-- 회피·가드 불가 공격: QTE 없이 그대로 맞는다(판정은 서버가 강제)
	if self.pendingThreat and self.pendingThreat.Unavoidable then
		self.hud:SetLog(string.format("%s", self.pendingThreat.SkillName or "공격"))
		self.hud:Flash("회피 불가", self.pendingThreat.SkillName, BattleHud.Colors.Red)
		self:_submitGrade("Dodge", "Fail")
		return
	end
	self:_startQte("Dodge")
end

--=== 월드 구성 ===--

function BattleClient:_setupBattle()
	self.active = true
	local character = self.player.Character

	--[[
		격자를 **서버가 정한 자리**(BattleState.Arena)에 깐다. 하늘 전장이면 개인 칸, 필드면 그 자리.
		클라이언트가 자기 위치에 깔면 두 사람의 전장이 겹친다 — 어디에 그릴지는 서버가 정한다.
		서버는 BattleState 를 GridState 보다 먼저 보내므로 보통 자리가 이미 와 있다.
		없으면(드묾) 지금 서 있는 곳.
	]]
	local arena = self.arena
	local root = self:_root()
	local origin = if arena
		then Vector3.new(arena.X, arena.Y, arena.Z)
		else (if root then root.Position - Vector3.new(0, 3, 0) else Vector3.zero)
	local yaw = if arena and arena.Yaw then arena.Yaw else 0

	self.arenaOrigin = origin
	self.layout = BattleArena.NewLayout(CFrame.new(origin) * CFrame.Angles(0, yaw, 0))
	-- 필드에서는 나무·지붕을 맞히지 않게 격자 높이 바로 위에서 땅을 찾는다
	if arena and arena.Kind == "Field" then
		self.layout.RayHeight = 14
	end
	self.folder = make("Folder", { Name = "BattleArena_Client" }, workspace)

	self.rayParams = RaycastParams.new()
	self.rayParams.FilterType = Enum.RaycastFilterType.Exclude
	self.rayParams.FilterDescendantsInstances = { self.folder, character }

	-- 서버가 정한 한 높이의 평평한 돌판(BattleStage). 옛 서버라 높이가 없으면 칸마다 땅을 따른다
	if arena and arena.FlatY then
		self.layout.FlatY = arena.FlatY
	end
	self.tiles = BattleStage.Build(self.folder, self.layout, arena and arena.BaseY, GRID_WIDTH, GRID_HEIGHT, self.rayParams) :: any

	if arena and arena.Kind == "Sky" then
		local id = arena.Theme or "Plains"
		ArenaScenery.Show(id, self.layout.Origin, self.folder)
		for _, theme in TowerDefinitions.THEMES do
			if theme.Id == id then
				RegionAtmosphere.SetOverride(theme.Mood)
			end
		end
		self:_callistoPlatform(nil)
	end

	self.director = CombatDirector.new()
	-- 아군 스킬 하나의 총 피해(화면 오른쪽 가운데, 2026-12-22)
	self.damageTotal = self.damageTotal or DamageTotal.new(self.Gui)
	self.director.OnTotal = function(play: any, dmg: number, crit: boolean)
		self.damageTotal:Add(play.TotalKey or play, play.SkillName, dmg, crit)
	end
	-- 피해 숫자가 뜨는 순간 그 적의 보이는 체력을 깎는다(체력바·이름표)
	self.hpShown = {}
	self.shieldShown = {}
	self.director.ShieldOf = function(id: string): number
		return self.shieldShown[id] or 0
	end
	self.director.OnDamage = function(id: string, dmg: number)
		local unit = self.snapshot and self.snapshot.Units and self.snapshot.Units[id]
		local shown = self.hpShown[id]
		if not unit or (unit.Side ~= "Enemy" and not self.partyMode) or not shown then
			return
		end
		-- 적의 보호막이 먼저 깎인다(아군이 맞은 값은 이미 보호막을 뺀 것)
		if unit.Side == "Enemy" then
			local guard = self.shieldShown[id] or 0
			local eaten = math.min(dmg, math.max(0, guard - (unit.Shield or 0)))
			self.shieldShown[id] = guard - eaten
			dmg -= eaten
		end
		self.hpShown[id] = math.max(unit.Health, shown - dmg)
		self.hud:SetBoss(self:_hpView(self.snapshot))
		self.hud:SetCallisto(self:_hpView(self.snapshot))
		self:_setEnemyInfo(id, unit)
		if self.partyMode then
			self:_updatePartyInfo()
		end
	end
	-- 적 진영 맨 뒷줄 가운데(결투사 강화 스킬이 그 너머까지 꿰뚫고 지나간다)
	local back = Vector3.zero
	for y = 1, GRID_HEIGHT do
		back += self.tiles.Enemy[y][GRID_WIDTH].Position
	end
	self.director.FarEnd = back / GRID_HEIGHT
	local enemyTiles = {}
	for y = 1, GRID_HEIGHT do
		for x = 1, GRID_WIDTH do
			table.insert(enemyTiles, self.tiles.Enemy[y][x])
		end
	end
	self.director.EnemyTiles = enemyTiles
	local allyTiles = {}
	for y = 1, GRID_HEIGHT do
		for x = 1, GRID_WIDTH do
			table.insert(allyTiles, self.tiles.Ally[y][x])
		end
	end
	self.director.AllyTiles = allyTiles
	-- 새 전투의 사건은 여기부터 센다(이전 전투 번호와 섞이지 않게)
	self.lastEventSeq = 0
	self.goneCells = {}
	self.bossModSig = nil
	for _, ev in (self.snapshot and self.snapshot.Events) or {} do
		self.lastEventSeq = math.max(self.lastEventSeq, ev.Seq)
	end
	self.pendingSkillPlay = nil
	self.pendingAttackPlay = nil
	self.forcedAttacks = {}
	self.threatWaiting = false
	self.pendingRender = false
	-- 파티 전투: 대기열·고른 유닛을 비우고 화면을 파티용으로(솔로는 스킬 바 판)
	self.partyQueue = {}
	self.partyPlaying = false
	self.partyGapUntil = 0
	self.partyActing = nil
	self.partySelected = nil
	self.partyPress = nil
	self.partyHeld = nil
	self.partyHover = nil
	self.partyHoverUnit = nil
	self.partyPicking = nil
	self.partyPush = nil
	self.partyBusyShown = false
	self.dolls = {}
	self.hud:SetPartyMode(self.partyMode == true)
	if self.partyHud then
		self.partyHud:SetActive(self.partyMode == true)
	end

	self:_setBattlePose(true)
	self:_lockCamera()
	self.hud:SetActive(true)
	BattleSpectator.SetHidden(true)
	-- 체력바를 캐릭터 머리 위에 붙인다
	if character and self.hpBar then
		local hrp = character:FindFirstChild("HumanoidRootPart")
		if hrp then
			self.hpBar.Parent = hrp
		end
		-- 파티 전투는 유닛마다 이름·체력을 따로 단다(PartyInfo)
		self.hpBar.Enabled = self.partyMode ~= true
	end
	if self.plazaUi then
		self.plazaUi:SetBattleActive(true)
	end
	if self.snapshot and self.snapshot.Coin then
		CoinToss.Show(self.Gui, self.snapshot.Coin == "Foe")
	end
end

function BattleClient:_teardownBattle()
	if not self.active then
		return
	end
	self.active = false
	self.arenaOrigin = nil
	self.bossCamStart = nil
	self.bossCamBase = nil
	self.bossCamFollow = nil
	self.bossCamLast = nil
	if self.director then
		self.director:Destroy()
		self.director = nil
	end
	self.pendingSkillPlay = nil
	self.pendingAttackPlay = nil
	self.forcedAttacks = {}
	self.threatWaiting = false
	self.pendingRender = false
	self.callistoSeen = nil
	self.callistoShown = nil
	self.callistoCutscene = nil
	CallistoSpace.Hide()
	ArenaScenery.Hide()
	RegionAtmosphere.SetOverride(nil)
	self:_callistoPlatform(nil)
	self:_setBattlePose(false)
	self:_showAvatar()
	self:_clearPartyMarks()
	self.partyQueue = {}
	self.partyPlaying = false
	self.partyActing = nil
	self.partyPress = nil
	self.partyHeld = nil
	self.hoverPart = nil
	self.dolls = {}
	if self.partyHud then
		self.partyHud:SetActive(false)
	end
	self.hud:SetPartyMode(false)
	if self.folder then
		self.folder:Destroy()
		self.folder = nil
	end
	self.hud:SetActive(false)
	BattleSpectator.SetHidden(false)
	self.lastTester = 0
	self.hpBar.Enabled = false
	self.hpBar.Parent = nil
	if self.plazaUi then
		self.plazaUi:SetBattleActive(false)
	end
	self:_endQte()
	self:_restoreOccluders()
	local camera = workspace.CurrentCamera
	if camera then
		camera.CameraType = Enum.CameraType.Custom
	end
end

-- 칸의 자리. 아군은 떠 있는 높이(HumanoidRootPart), 적(슬라임)은 칸 윗면(바닥 가운데 기준).
function BattleClient:_home(side: BattleGrid.Side, x: number, y: number): CFrame
	local cf = BattleArena.CellWorldCFrame(self.layout, side, x, y, GRID_WIDTH, GRID_HEIGHT, self.rayParams)
	if side == "Ally" then
		local position = (cf + Vector3.new(0, FLOAT_HEIGHT, 0)).Position
		return CFrame.lookAt(position, position + self.layout.Origin.RightVector)
	end
	return cf + Vector3.new(0, 0.4, 0)
end

--[[
	적(슬라임). 서버 스냅샷에 있는 유닛 수만큼 만든다(1기 가정이 없다).
	모양·움직임은 연출(CombatDirector)이 맡고, 여기서는 이름표만 붙인다.
]]
function BattleClient:_ensureEnemyModel(id: string, name: string, home: CFrame, part: string?, defId: string?): Model?
	local director = self.director
	if not director then
		return nil
	end
	local grown = director:Has(id)
	if grown then
		local existing = director:Model(id)
		-- 자란 몹(프레쉬룸 → 올드룸): DefId 가 바뀌면 옛 몸이 자라는 모션을 마친 뒤 몸을 새로 세운다
		if not existing or existing:GetAttribute("DefId") == defId then
			return existing
		end
		if existing:GetAttribute("Growing") then
			return existing
		elseif not existing:GetAttribute("Grown") and director:PlayOnce(id, "Grow", function()
			existing:SetAttribute("Growing", nil)
			existing:SetAttribute("Grown", true)
			task.defer(self._renderUnits, self) -- 이 순간엔 옛 몸이 아직 프레임을 도는 중이다
		end) then
			existing:SetAttribute("Growing", true)
			return existing
		end
		director:Remove(id)
	end
	local actor = director:AddEnemy(id, part, self.folder, home, defId)
	if grown then
		director:PlayOnce(id, "Born")
	end
	local model = actor.Model
	model:SetAttribute("DefId", defId)
	local billboard = make("BillboardGui", {
		Name = "Info",
		Size = UDim2.fromOffset(if part then 200 else 160, 34 + 18),
		-- 칼리스토는 주교관이 높다(머리 위 1.9)
		StudsOffset = Vector3.new(0, if part then BOSS_LABEL[part] or 8 elseif defId == "Callisto" then 5.4 else model:GetAttribute("LabelY") or 4.2, 0),
		AlwaysOnTop = true,
	}, model.PrimaryPart)
	model:SetAttribute("Label", name)
	make("TextLabel", {
		Name = "Info",
		Size = UDim2.new(1, 0, 0, 34),
		BackgroundTransparency = 1,
		Text = name,
		TextColor3 = Color3.fromRGB(220, 255, 210),
		TextStrokeTransparency = 0.4,
		Font = Enum.Font.GothamBold,
		TextSize = 12,
	}, billboard)
	-- 상태이상 칩 줄(_setEnemyInfo 가 채운다)
	local marks = make("Frame", { Name = "Marks", Position = UDim2.fromOffset(0, 34), Size = UDim2.new(1, 0, 0, 16), BackgroundTransparency = 1 }, billboard)
	make("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, HorizontalAlignment = Enum.HorizontalAlignment.Center, Padding = UDim.new(0, 3), SortOrder = Enum.SortOrder.LayoutOrder }, marks)
	UiSkin.Outline(billboard)
	return model
end

--[[
	스냅샷대로 유닛을 배치한다.

	여기가 이 파일의 핵심이다 — 위치·체력·그로기를 **정하지 않고 반영만** 한다.
	서버가 보낸 X/Y가 곧 진실이므로, 드래그로 옮긴 뒤에도 서버가 되돌리면 되돌아간다.
	실제로 옮기고 쓰러뜨리는 모습은 연출이 맡는다(집 자리를 알려 주면 거기로 미끄러진다).
]]
function BattleClient:_renderUnits()
	local snapshot = self.snapshot
	local director = self.director
	if not snapshot or not self.layout or not director then
		return
	end

	-- 아군 아바타(캐릭터가 바뀌었으면 다시 붙인다)
	local character = self.player.Character
	local me = snapshot.Units.player
	if character and me and me.X and me.Y and (me.Alive or not self.partyMode) and character:FindFirstChild("HumanoidRootPart") then
		local home = self:_home("Ally", me.X, me.Y)
		if director:Model("player") ~= character then
			local classId = snapshot.AllyClassId or "Berserker"
			director:AddHumanoid("player", character, classId, home, WeaponDefinitions.ForState(classId, me.Stacks))
			director:SetHome("player", home, true)
		elseif not director:IsHeld("player") then
			director:SetHome("player", home)
		end
		-- 결투사: 방어 태세면 대기 자세 GuardIdle
		director:SetGuard("player", snapshot.Stance ~= nil and not snapshot.Stance.Attack)
		self:_armWar("player", snapshot.AllyClassId, me)
		-- 조율자: [칠성]을 준 별만 밝게(셉텐트리오네스로 꺼지면 다시 흐려진다)
		if snapshot.AllyClassId == "Attuner" then
			director:SetLit("player", snapshot.AllyStarLit or {})
		end
	end

	-- 파티 전투: 직업 인형 아군을 세운다(첫 유닛은 위의 아바타)
	if self.partyMode then
		self:_renderPartyAllies()
	end
	-- 기믹이 켜진 아군은 윤곽선·불티(2026-12-22)
	for id, unit in snapshot.Units do
		if unit.Side == "Ally" and unit.Alive then
			GimmickAura.Apply(director:Model(id), unit.ClassId or (id == "player" and snapshot.AllyClassId or nil), unit.Stacks)
		end
	end

	local seen: { [string]: boolean } = {}

	-- 1차: 죽은 적을 먼저 처리한다. 사망 연출이 끝나야 살아 있는 적이 움직인다.
	local anyNewKill = false
	for id, unit in snapshot.Units do
		if unit.Side ~= "Enemy" then
			if self.partyMode then
				seen[id] = true -- 파티 전투: 아군 인형은 치우지 않는다(_renderPartyAllies 가 맡는다)
			end
			continue
		end
		seen[id] = true
		if not unit.Alive then
			local a = director.Actors[id]
			if a and not a.Dying and not a.PendingDeath then
				director:Kill(id)
				anyNewKill = true
			end
			continue
		end
	end

	-- 죽은 적이 있으면 사망 연출이 끝난 뒤에 살아 있는 적 자리를 갱신한다.
	if anyNewKill then
		for id in director.Actors do
			if id ~= "player" and not seen[id] then
				director:Remove(id)
			end
		end
		self.pendingRender = true
		return
	end

	-- 2차: 살아 있는 적 자리·이름표 갱신
	for id, unit in snapshot.Units do
		if unit.Side ~= "Enemy" or not unit.Alive then
			continue
		end
		if not unit.X or not unit.Y then
			continue
		end
		local home = if unit.Cells
			then BattleStage.BlockHome(self.layout, unit.Cells, GRID_WIDTH, GRID_HEIGHT, self.rayParams)
			else self:_home(unit.GridSide or "Enemy", unit.X, unit.Y)   -- 알코르 쌍둥이 = 적 편, 아군 진형(GridSide)
		-- 사람 모양 적(칼리스토)은 아군처럼 칸 위 FLOAT_HEIGHT(_home 이 이미 0.4 올렸다)
		if unit.DefId and EnemyDefinitions.IsValid(unit.DefId) and EnemyDefinitions.Get(unit.DefId).Humanoid then
			home += Vector3.new(0, FLOAT_HEIGHT - 0.4, 0)
		end
		self:_ensureEnemyModel(id, unit.Name, home, unit.Part, unit.DefId)
		-- 칼리스토: 보이는 페이즈대로 모습·무기(2·3페이즈 북두칠성 망치, 1페이즈는 의수 칼날)
		if unit.DefId == "Callisto" then
			self:_callistoLook(id)
		end
		director:SetHome(id, home)
		self:_setEnemyInfo(id, unit)
	end

	for id in director.Actors do
		if id ~= "player" and not seen[id] then
			director:Remove(id)
		end
	end
end

--=== 캐릭터 ===--

function BattleClient:_root(): BasePart?
	local character = self.player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

function BattleClient:_moveCharacterTo(x: number, y: number)
	local root = self:_root()
	if not root or not self.layout then
		return
	end
	if self.director and self.director:Has("player") then
		self.director:SetHome("player", self:_home("Ally", x, y))
		return
	end
	local cf = BattleArena.CellWorldCFrame(self.layout, "Ally", x, y, GRID_WIDTH, GRID_HEIGHT, self.rayParams)
	local position = (cf + Vector3.new(0, FLOAT_HEIGHT, 0)).Position
	root.CFrame = CFrame.lookAt(position, position + self.layout.Origin.RightVector)
end

-- 전투 중에는 걷지 못한다. 이동은 드래그로만(사양의 배치 방식).
function BattleClient:_setBattlePose(enabled: boolean)
	local character = self.player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = self:_root()
	if not humanoid or not root then
		return
	end
	humanoid.WalkSpeed = if enabled then 0 else 16
	humanoid.JumpPower = if enabled then 0 else 50
	for _, stateType in { Enum.HumanoidStateType.Jumping, Enum.HumanoidStateType.Freefall } do
		humanoid:SetStateEnabled(stateType, not enabled)
	end
	root.Anchored = enabled
end

--[[
	전투 카메라를 가린 구조물(2026-10-04 사용자): 그 전투를 하는 사람에게만(이 클라이언트에서만) 반투명 + 충돌 끔.
	카메라 → 칸(양쪽 격자 전부) 광선을 쏴서 걸리는 것을 차례로 걷는다. 지형(Terrain)은 못 바꾸므로 거기서 멈춘다.
	LocalTransparencyModifier·CanCollide 는 클라이언트에서만 바뀐다(다른 플레이어·서버는 그대로). 전투가 끝나면 되돌린다.
]]
local OCCLUDE_ALPHA = 0.75
function BattleClient:_restoreOccluders()
	for part, saved in self.occluded or {} do
		if part.Parent then
			part.LocalTransparencyModifier = saved[1]
			part.CanCollide = saved[2]
		end
	end
	self.occluded = {}
end

local function isActor(part: Instance): boolean
	local model = part:FindFirstAncestorOfClass("Model")
	while model do
		if model:FindFirstChildOfClass("Humanoid") or model:FindFirstChildOfClass("AnimationController") then
			return true
		end
		model = model:FindFirstAncestorOfClass("Model")
	end
	return false
end

function BattleClient:_scanOccluders()
	local camera = workspace.CurrentCamera
	if not camera or not self.layout then
		return
	end
	self.occluded = self.occluded or {}
	local skip: { Instance } = { workspace:FindFirstChild("CombatFx") :: Instance }
	if self.folder then
		table.insert(skip, self.folder)
	end
	for _, p in Players:GetPlayers() do
		if p.Character then
			table.insert(skip, p.Character)
		end
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.IgnoreWater = true
	params.FilterDescendantsInstances = skip
	local eye = camera.CFrame.Position
	for _, side in { "Ally", "Enemy" } do
		for x = 1, GRID_WIDTH do
			for y = 1, GRID_HEIGHT do
				local cell = BattleArena.CellWorldCFrame(self.layout, side :: any, x, y, GRID_WIDTH, GRID_HEIGHT, self.rayParams)
				local goal = cell.Position + Vector3.new(0, 2.5, 0)
				for _ = 1, 8 do
					local hit = workspace:Raycast(eye, goal - eye, params)
					local part = hit and hit.Instance
					if not part or not part:IsA("BasePart") then
						break
					end
					if not isActor(part) and not self.occluded[part] then
						self.occluded[part] = { part.LocalTransparencyModifier, part.CanCollide }
						part.LocalTransparencyModifier = math.max(part.LocalTransparencyModifier, OCCLUDE_ALPHA)
						part.CanCollide = false
					end
					table.insert(skip, part)
					params.FilterDescendantsInstances = skip
				end
			end
		end
	end
end

--[[
	칼리스토전 카메라(2026-11-01 사용자: "칼리스토 보스전 시야각은 이렇게 ㄱㄱ" + 스크린샷): 아군 칸 뒤 높은 곳에서 칸의 긴 방향으로
	적 칸을 비스듬히 내려다본다. 칸 판 기준 로컬 스터드(X = 아군 -→ 적 +, Z = 줄, 높이 0 = 판) — 스크린샷의 칸 모서리 22곳에 맞춰 구했다(오차 0.7px, 세로 FOV 70 — 창 크기가 달라도 세로 구도는 그대로라 다시 맞출 일 없음).
	  16:9 에서 가까운 아군 줄 아래 모서리 화면 높이 90% · 먼 적 줄 위 42% · 칸 가로 33~61% · 수평선 20%(위쪽 1/3 은 하늘/배경)
	  Eye 카메라 자리 · Aim 화면 한가운데가 보는 바닥(카메라는 줄 가운데선 오른쪽에서 왼쪽으로 22° 돌아 있다 — 스크린샷대로)
]]
local CALLISTO_CAM = { Eye = Vector3.new(-61, 31, 19), Aim = Vector3.new(7, 0, -8) }
local function callistoPlane(layout: BattleArena.Layout): CFrame
	return layout.Origin + Vector3.new(0, (layout.FlatY or layout.Origin.Y) - layout.Origin.Y, 0)
end

function BattleClient:_lockCamera()
	local camera = workspace.CurrentCamera
	if not camera or not self.layout then
		return
	end
	camera.CameraType = Enum.CameraType.Scriptable
	-- 2026-11-28 사용자: "캠은 이제 일반 전투 캠 위치 고정이야. 보스전 할 때에도." — 칼리스토·디버그 보스 카메라·떠다님·컷신 카메라 모두 끔
	camera.CFrame = BattleArena.FitCameraCFrame(
		self.layout,
		GRID_WIDTH,
		GRID_HEIGHT,
		camera.FieldOfView,
		camera.ViewportSize.X / math.max(camera.ViewportSize.Y, 1),
		CAMERA_PITCH
	)
	-- 화면 흔들림은 연출이 이 자리를 기준으로 더한다
	if self.director then
		self.director:SetCamera(camera.CFrame)
	end
	-- 디버그전: 같은 구도에서 천천히 살짝 흔들린다(RenderStepped 가 매 프레임 _bossCamera 로 옮긴다)
	self.bossCamBase = nil -- 고정 카메라: 보스 카메라·떠다님 없음
	self.bossCamStart = nil
	self:_scanOccluders()
end

--[[
	디버그전 카메라(2026-09-29 요청): 플레이어 오른쪽 위 뒤에서 등을 보고, 캐릭터를 집어 들면 필드 전체(보통 전투 구도),
	놓으면 새 자리 기준으로 부드럽게 돌아온다. 그 위에 아주 느린 흔들림.
	  BOSS_CAM  Back 뒤로 · Side 오른쪽 · Up 위 · Ahead 바라보는 곳(캐릭터 앞, 보스 쪽) — 스터드. 칸 한 칸은 6 스터드
]]
local BOSS_CAM = { Back = 13, Side = 7, Up = 10, Ahead = 10, Speed = 3 }
function BattleClient:_bossCamera(t: number, dt: number?): CFrame
	local goal = self.bossCamBase :: CFrame
	local me = self.snapshot and self.snapshot.Units and self.snapshot.Units.player
	if not self.grabbed and me and me.X and self.layout then
		local home = self:_home("Ally", me.X, me.Y).Position
		local ahead = self:_home("Enemy", 1, me.Y).Position - self:_home("Ally", 1, me.Y).Position
		local forward = Vector3.new(ahead.X, 0, ahead.Z).Unit
		local right = forward:Cross(Vector3.yAxis)
		local eye = home - forward * BOSS_CAM.Back + right * BOSS_CAM.Side + Vector3.yAxis * BOSS_CAM.Up
		goal = CFrame.lookAt(eye, home + forward * BOSS_CAM.Ahead + Vector3.yAxis * 2)
	end
	-- 지수 감쇠로 부드럽게(처음 한 번은 바로)
	self.bossCamFollow = if self.bossCamFollow and dt then self.bossCamFollow:Lerp(goal, 1 - math.exp(-dt * BOSS_CAM.Speed)) else goal
	local cam = self.bossCamFollow :: CFrame
	local offset = Vector3.new(math.sin(t * 0.31) * 0.4, math.sin(t * 0.23 + 1.3) * 0.25, math.cos(t * 0.27) * 0.3)
	local tilt = CFrame.Angles(math.rad(math.sin(t * 0.19) * 0.4), math.rad(math.cos(t * 0.17) * 0.5), math.rad(math.sin(t * 0.21 + 0.6) * 0.4))
	return (cam + cam:VectorToWorldSpace(offset)) * tilt
end

--[[
	칼리스토전 카메라 떠다님(2026-11-02 사용자: "카메라 천천히 움직이는거 넣어야 함"): 같은 구도(bossCamBase)를 중심으로 숨 쉬듯 느리게. 플레이어를 따라가지 않는다.
	  Arc    바라보는 바닥(Aim)을 축으로 좌우 호 ±3.2°(주기 약 70초 — 카메라 옆걸음 ±4스터드)
	  Drift  카메라 몸 기준 위치 떠다님(오른쪽 ±1.6 · 위 ±1.0 · 앞뒤 ±1.8 스터드, 주기 24·33·42초)
	  Tilt   각도 떠다님(위아래 ±0.6° · 좌우 ±0.7° · 기울기 ±0.35°)
	처음 3초에 걸쳐 서서히 켠다(구도가 툭 움직이지 않게). 컷신 카메라(Fx/Callisto)·화면 흔들림은 director:SetCamera 기준 위에서 돌아오므로 그대로 이어진다.
]]
local CALLISTO_DRIFT = { Arc = 3.2, ArcW = 0.09, Drift = Vector3.new(1.6, 1.0, 1.8), Tilt = Vector3.new(0.6, 0.7, 0.35), RampSec = 3 }
function BattleClient:_callistoDrift(t: number): CFrame
	local base = self.bossCamBase :: CFrame
	local d = CALLISTO_DRIFT
	local k = math.clamp(t / d.RampSec, 0, 1)
	k = k * k * (3 - 2 * k)
	local plane = callistoPlane(self.layout :: any)
	local pivot = plane:PointToWorldSpace(CALLISTO_CAM.Aim)
	local arc = CFrame.new(pivot) * CFrame.fromAxisAngle(plane.UpVector, math.rad(math.sin(t * d.ArcW) * d.Arc * k)) * CFrame.new(-pivot)
	local offset = Vector3.new(math.sin(t * 0.26 + 0.4) * d.Drift.X, math.sin(t * 0.19 + 2.1) * d.Drift.Y, math.sin(t * 0.15 + 4.0) * d.Drift.Z) * k
	local tilt = CFrame.Angles(
		math.rad(math.sin(t * 0.17 + 1.0) * d.Tilt.X * k),
		math.rad(math.sin(t * 0.13 + 1.1) * d.Tilt.Y * k),
		math.rad(math.sin(t * 0.11 + 2.2) * d.Tilt.Z * k)
	)
	return arc * base * CFrame.new(offset) * tilt
end

--=== 타일 색칠 ===--

-- 스냅샷을 격자 점유로 되돌린다. 미리보기 계산이 BattleGrid를 그대로 쓰게 하려고.
function BattleClient:_gridFromSnapshot(): BattleGrid.Grid
	local grid = BattleGrid.New(GRID_WIDTH, GRID_HEIGHT)
	local snapshot = self.snapshot
	if not snapshot then
		return grid
	end
	for id, unit in snapshot.Units do
		if unit.Alive and unit.X and unit.Y then
			if unit.Cells then
				BattleGrid.PlaceBlock(grid, id, unit.Side, unit.Cells)
			else
				BattleGrid.Place(grid, id, unit.Side, unit.X, unit.Y)
			end
		end
	end
	return grid
end

function BattleClient:_paintTiles()
	local snapshot = self.snapshot
	if not self.active or not snapshot or not self.tiles then
		return
	end
	if self.partyMode then
		self:_paintPartyTiles()
		return
	end
	local me = snapshot.Units.player
	if not me then
		return
	end

	local grid = self:_gridFromSnapshot()
	local skill = self:_selectedSkill()

	local inRange: { [string]: boolean } = {}
	local hitIds: { [string]: boolean } = {}
	-- 스냅샷이 오기 전에는 고른 스킬이 없다. 그때는 범위만 안 칠하고 나머지는 그린다.
	if me.Y and skill then
		-- 조건부로 늘어나는 범위(예: 음악가 16분음표)도 실제 판정과 같은 값으로 미리 보여준다.
		local rawStack = (
			skill.GrowResource
			and snapshot.AllyStatus
			and snapshot.AllyStatus.Stacks
			and snapshot.AllyStatus.Stacks[skill.GrowResource]
		) or 0
		local growCount = self:_growCount(skill, rawStack)
		-- 앞뒤관통처럼 모션이 여럿이면(요청: "모션상 단계") 모션마다 덮는 칸을 다 칠한다.
		for _, shape in BattleSkills.AllShapes(skill) do
			for _, cell in BattleSkills.Cells(grid, "Ally", me.Y, shape, growCount, me.X) do
				inRange[cell.X .. "," .. cell.Y] = true
			end
			-- 실제로 맞는 적
			for _, id in BattleSkills.Targets(grid, "Ally", me.Y, shape, growCount, me.X) do
				hitIds[id] = true
			end
		end
	end

	--[[
		적이 **예고한** 공격이 덮는 아군 칸(위협 미리보기).

		서버가 준 `Planned` 목록만 본다. 예전에는 살아 있는 적 전부의 SkillIndex를
		그대로 칠했는데, 그러면 그로기로 못 움직이는 적의 공격이나 이미 해소된
		공격까지 위협으로 보였다. 이 칸을 보고 라인을 비켜서는 것이 이 전투의 핵심
		선택이므로 표시가 정확해야 한다.
	]]
	local threatened: { [string]: boolean } = {}
	-- 보스 디버그 예고: 겨눈 칸을 늘 보여 준다(라인·열을 보고 비켜서는 게 공략이다). 칸 삭제는 따로 칠한다
	local deleting: { [string]: boolean } = {}
	local unavoid: { [string]: boolean } = {}
	--[[
		2026-10-03 사용자: "각 부위별로 어디 부분을 때리는지 색깔을 다르게 해서 다 나누고, 부위 아이콘에서 레이저를 발사".
		부위의 계획(두 번 행동이면 둘 다)마다 공격 범위 묶음 하나 — 색 = 부위 색(EnemyDefinitions), 레이저 = 부위 몸에서 묶음 가운데로.
		묶음 이름은 "부위:계획번호" 라 같은 부위의 두 번째 공격도 따로 보인다.
	]]
	local partRanges: { [string]: { any } } = {}
	local partColor: { [string]: Color3 } = {}
	if snapshot.Boss then
		for _, part in EnemyDefinitions.Get(snapshot.Boss.Id).Parts or {} do
			partColor[part.Key] = part.Color or Color3.fromRGB(255, 150, 40)
		end
	end
	local planSeen: { [string]: number } = {}
	-- 칼리스토: 별자리 칸
	local lureAt: { [string]: boolean } = {}
	for _, c in (snapshot.Callisto and snapshot.Callisto.Lure) or {} do
		lureAt[c[1] .. "," .. c[2]] = true
	end
	-- 케노스 아스테리스모스 빛 칸(안전)
	local lightAt: { [string]: boolean } = {}
	local ropeAt: { [string]: boolean } = {}
	local fin = snapshot.Callisto and snapshot.Callisto.Finisher
	for _, c in (fin and fin.Safe) or {} do
		lightAt[c[1] .. "," .. c[2]] = true
	end
	if fin and fin.Stage == 2 then
		for _, c in fin.Rope or {} do
			ropeAt[c[1] .. "," .. c[2]] = true
		end
	end
	for _, enemyId in snapshot.Planned or {} do
		local unit = snapshot.Units[enemyId]
		planSeen[enemyId] = (planSeen[enemyId] or 0) + 1
		local plan = unit and ((unit.Plans and unit.Plans[planSeen[enemyId]]) or (planSeen[enemyId] == 1 and unit.Plan))
		for _, c in (plan and plan.Safe) or {} do
			lightAt[c[1] .. "," .. c[2]] = true
		end
		if unit and unit.Alive and plan then
			local planSkill = BattleSkills.ById(plan.SkillId)
			local damaging = planSkill ~= nil and ((planSkill.Damage or 0) > 0 or planSkill.HpRatio ~= nil or planSkill.Inflicts == true) and not plan.Canceled
			local callisto = unit.DefId == "Callisto"
			-- 칼리스토 행·열 공격(페크다·메라크)은 지금 내가 선 행·열을 칠한다 — 옮길 때마다 다시 그려 실시간으로 따라온다(2026-11-01 질문 4)
			local planCells = plan.Cells
			if callisto and plan.Shape and me and me.X and me.Y then
				-- 십자/X 유도기(2026-11-07): 내 칸이 중심 — 옮길 때마다 모양이 따라온다
				planCells = GridBattle.ShapeCells(plan.Shape, me.X, me.Y, GRID_WIDTH, GRID_HEIGHT)
			elseif callisto and plan.Track and me and me.X and me.Y then
				planCells = {}
				for x = 1, GRID_WIDTH do
					for y = 1, GRID_HEIGHT do
						if (plan.Track == "Row" and y == me.Y) or (plan.Track == "Column" and x == me.X) then
							table.insert(planCells, { x, y })
						end
					end
				end
			end
			if damaging and (unit.Part or callisto) then
				-- 칼리스토 연타는 묶음 하나("×N") · 추적(어디로 옮겨도 따라옴)·행열은 꼬리표로
				local group = if callisto then enemyId .. ":" .. plan.SkillId else unit.Part .. ":" .. planSeen[enemyId]
				local strikes = if callisto and unit.Plans and #unit.Plans > 1 then string.format(" ×%d", #unit.Plans) else ""
				local track = if plan.Track == "Row" then " · 내 행을 따라옴" elseif plan.Track == "Column" then " · 내 열을 따라옴" elseif plan.Seek then " · 옮겨도 따라옴" else ""
				local label = (planSkill :: any).Name .. strikes .. track .. (if planSkill and planSkill.Unavoidable then " · 회피 불가" elseif planSkill and planSkill.GuardOnly then " · 막기만" elseif planSkill and planSkill.DodgeOnly then " · 회피만" else "")
				for _, c in planCells do
					local key = c[1] .. "," .. c[2]
					partRanges[key] = partRanges[key] or {}
					local dup = false
					for _, e in partRanges[key] do
						dup = dup or e.Group == group
					end
					if dup then
						continue
					end
					table.insert(partRanges[key], {
						Group = group,
						Color = if callisto then CALLISTO_RANGE else partColor[unit.Part] or Color3.fromRGB(255, 150, 40),
						Label = label,
						Unavoid = planSkill ~= nil and planSkill.Unavoidable == true,
						Thin = callisto and snapshot.Callisto ~= nil and snapshot.Callisto.Gimmick ~= nil and snapshot.Callisto.Gimmick.SkillId == plan.SkillId and snapshot.Callisto.Gimmick.Met == true,
						Source = enemyId,
					})
				end
			end
			for _, c in planCells do
				if plan.SkillId == "DeleteCells" then
					deleting[c[1] .. "," .. c[2]] = true
				elseif not damaging then
					continue
				elseif planSkill and planSkill.Unavoidable then
					unavoid[c[1] .. "," .. c[2]] = true
				else
					threatened[c[1] .. "," .. c[2]] = true
				end
			end
		elseif unit and unit.Alive and unit.Y then
			local foeSkill = BattleSkills.OfEnemy(unit.DefId, unit.SkillIndex)
			local cells = {}
			for _, shape in if foeSkill.Damage > 0 or foeSkill.Inflicts then BattleSkills.AllShapes(foeSkill) else {} do
				for _, cell in BattleSkills.Cells(grid, "Enemy", unit.Y, shape, nil, unit.X) do
					table.insert(cells, cell)
				end
			end

			--[[
				**나에게 오는 공격만** 칠한다 (요청).

				예전에는 예고된 공격이 덮는 칸을 전부 칠했다. 그러면 내가 라인 1에
				있는데 라인 3이 통째로 주황색이 되어, 정작 위험한지 아닌지가 안 보였다.
				지금 서 있는 칸이 그 범위에 들어갈 때만 칠하므로, 칸이 물들면 곧
				"이번에 맞는다"는 뜻이 된다.
			]]
			local hitsMe = false
			for _, cell in cells do
				if me.X == cell.X and me.Y == cell.Y then
					hitsMe = true
					break
				end
			end
			if hitsMe then
				for _, cell in cells do
					threatened[cell.X .. "," .. cell.Y] = true
				end
			end
		end
	end

	--[[
		누가 맞는지 바로 보이게(2026-09-29). 옆 카메라에서 슬라임이 키가 커서 한 줄 위 칸에 선 것처럼 보여,
		"범위보다 한 칸 위를 때린다"는 착각이 났다. 적이 선 칸은 색을 달리하고, 범위 안에 선 적은 몸에 빨간 윤곽.
	]]
	local occupied: { [string]: string } = {}
	for id, unit in snapshot.Units do
		if unit.Side == "Enemy" and unit.Alive and unit.X and unit.Y then
			for _, c in unit.Cells or { { unit.X, unit.Y } } do
				occupied[c[1] .. "," .. c[2]] = id
			end
		end
	end
	if self.director then
		for id, unit in snapshot.Units do
			local model = self.director:Model(id)
			if not model then
				continue
			end
			-- 2026-11-06 사용자: "너무 밝아서 캐릭터가 잘 안 보인다 … 캐릭터에 하이라이트를 넣고"
			-- 편 구분 윤곽(아군 청백/적 붉은빛), 채움은 거의 투명, 은하 빛에 묻히지 않게 AlwaysOnTop.
			-- 모델에 Highlight 가 둘이면 하나만 그려질 수 있어 대상 표시(TargetMark)가 켜진 동안은 끈다.
			local ring = model:FindFirstChild("UnitMark") :: Highlight?
			if not ring then
				local r = Instance.new("Highlight")
				r.Name = "UnitMark"
				local ally = unit.Side ~= "Enemy"
				r.FillColor = if unit.Summon then Color3.fromRGB(200, 180, 235) elseif ally then Color3.fromRGB(190, 225, 255) else Color3.fromRGB(255, 150, 140)
				r.OutlineColor = if unit.Summon then Color3.fromRGB(205, 175, 245) elseif ally then Color3.fromRGB(235, 245, 255) else Color3.fromRGB(255, 90, 80)
				r.FillTransparency = 1 -- 2026-11-07 채움은 반투명 인상을 줘서 윤곽만
				r.OutlineTransparency = 0.1
				r.DepthMode = Enum.HighlightDepthMode.AlwaysOnTop
				r.Parent = model
				ring = r
			end
			local unitMark = ring :: Highlight
			if unit.Side ~= "Enemy" then
				unitMark.Enabled = unit.Alive
				continue
			end
			local want = unit.Alive and hitIds[id] == true and not self.dragging
			unitMark.Enabled = unit.Alive and not want
			local mark = model:FindFirstChild("TargetMark") :: Highlight?
			if want and not mark then
				local h = Instance.new("Highlight")
				h.Name = "TargetMark"
				h.FillColor = Color3.fromRGB(255, 70, 70)
				-- 보스 부위는 몸이 커서 채우면 온통 빨개진다 — 윤곽 위주로
				h.FillTransparency = if unit.Part then 0.9 else 0.65
				h.OutlineColor = Color3.fromRGB(255, 120, 110)
				h.OutlineTransparency = 0
				h.DepthMode = Enum.HighlightDepthMode.Occluded
				h.Parent = model
				mark = h
			end
			if mark then
				mark.Enabled = want
			end
		end
	end

	-- 2026-10-03 사용자: 보스 디버그 쪽 칸은 아예 없앤다(보이는 것만 — 규칙·칸 차지는 그대로)
	local bossFight = snapshot.Boss ~= nil
	BattleStage.SetSideVisible(self.tiles, "Enemy", not bossFight)
	self:_syncTiles()
	local modAt: { [string]: string } = {}
	for _, m in (snapshot.Boss and snapshot.Boss.Mods) or {} do
		modAt[m.X .. "," .. m.Y] = m.Kind
	end
	local gone = table.clone(self.goneCells or {})
	-- 진흙 웅덩이로 막힌 칸: 지워진 칸과 같은 검은 칸으로 칠하고 남은 턴을 적는다(끌어 놓으면 서버가 이유를 알려 줌)
	local mudAt: { [string]: number } = {}
	for _, m in snapshot.MudPools or {} do
		gone[m.X .. "," .. m.Y] = true
		mudAt[m.X .. "," .. m.Y] = m.Turns
	end
	-- 판 층 고르기(2026-10-09 사용자): 기믹(버프·버그·회복·검수 준비중) / 공격 범위(레이저). 지워진 칸·내 자리는 늘 보인다.
	-- 공격 범위는 판에 칠하지 않는다(같은 날 요청) — 아래 ThreatMarks 레이저 층만
	local gimmick = self.layers.Gimmick

	for y = 1, GRID_HEIGHT do
		for x = 1, GRID_WIDTH do
			local ally = self.tiles.Ally[y][x]
			local isMe = me.X == x and me.Y == y
			local hovered = self.dragHover and self.dragHover.X == x and self.dragHover.Y == y
			local cellKey = x .. "," .. y
			local mod = modAt[cellKey]
			-- 검수 칸(검수됨!·검수 준비중)은 칸 글자 대신 덩어리마다 글자 하나 + 칸 위 효과(아래 GroupMarks, 2026-10-02 요청)
			-- 칼리스토 별자리 칸(★): 파티면 추적 공격이 비껴가고, 솔로면 올라설 때 회복+[별빛 가호] · 턴을 마치면 성위
			local callistoTag = nil
			if ropeAt[cellKey] and not lightAt[cellKey] then
				callistoTag = "로프\n다이브 −75%"
			elseif lightAt[cellKey] then
				callistoTag = "☆ 빛 칸\n안전"
			elseif lureAt[cellKey] then
				local cs = snapshot.Callisto
				local gift = if cs.Party then "공격이 비껴감"
					elseif cs.StarUsed and isMe then "회복함 · 가호"
					else string.format("회복 %d%% · 피해 −%d%% 2턴", math.floor(cs.StarHeal * 100 + 0.5), math.floor(cs.StarGuard * 100 + 0.5))
				callistoTag = if cs.Party then "★ " .. gift else string.format("★ %s\n+성위 %d", gift, cs.LureSeongwi or 2)
			end
			BattleStage.Tag(
				ally,
				if callistoTag and not gone[cellKey] then callistoTag
					elseif mudAt[cellKey] then string.format("진흙 웅덩이\n%d턴 막힘", mudAt[cellKey])
					elseif gone[cellKey] or deleting[cellKey] or not gimmick then nil
					elseif mod == "Buff" then "▲ 버프"
					elseif mod == "Debuff" then "▼ 버그"
					elseif mod == "Heal" then "✚ 회복"
					else nil,
				if ropeAt[cellKey] and not lightAt[cellKey] then Color3.fromRGB(236, 186, 78) -- 로프 칸(열 1·6): 금색
					elseif lightAt[cellKey] then Color3.fromRGB(235, 245, 255)
					elseif lureAt[cellKey] then CALLISTO_LURE
					elseif callistoTag then CALLISTO_RANGE
					elseif mudAt[cellKey] then Color3.fromRGB(176, 140, 92)
					elseif gone[cellKey] then Color3.fromRGB(235, 235, 235)
					elseif deleting[cellKey] then TILE_DELETE
					elseif mod == "Buff" then TILE_BUFF
					elseif mod == "Heal" then TILE_HEAL
					else TILE_DEBUFF
			)
			-- 끌고 있을 때도 칸 색(위협·버프·검수…)은 그대로 두고, 놓을 칸만 초록으로 덮는다(2026-09-29 요청)
			if self.dragging and hovered then
				BattleStage.Paint(ally, TILE_DROP, true)
			elseif gone[cellKey] then
				BattleStage.PaintGone(ally)
			elseif isMe and not self.dragging then
				BattleStage.Paint(ally, TILE_ME, true)
			elseif deleting[cellKey] and gimmick then
				BattleStage.Paint(ally, TILE_DELETE, true)
			elseif ropeAt[cellKey] and not lightAt[cellKey] then
				BattleStage.Paint(ally, Color3.fromRGB(236, 186, 78), true)
			elseif lightAt[cellKey] then
				BattleStage.Paint(ally, Color3.fromRGB(235, 245, 255), true)
			elseif lureAt[cellKey] then
				BattleStage.Paint(ally, CALLISTO_LURE, true)
			elseif mod and gimmick then
				BattleStage.Paint(ally, if mod == "Buff" then TILE_BUFF elseif mod == "Heal" then TILE_HEAL else TILE_DEBUFF, true)
			else
				BattleStage.Paint(ally, TILE_IDLE, false)
			end

			local foe = self.tiles.Enemy[y][x]
			local key = x .. "," .. y
			if bossFight then
				-- 보스 쪽 칸은 숨긴다(아래 SetSideVisible). 맞을 부위는 몸 윤곽(TargetMark)으로 보인다
				continue
			elseif inRange[key] then
				BattleStage.Paint(foe, if occupied[key] and hitIds[occupied[key]] then TILE_RANGE_HIT else TILE_RANGE, true)
			else
				BattleStage.Paint(foe, if occupied[key] then TILE_OCCUPIED else TILE_IDLE, occupied[key] ~= nil)
			end
		end
	end
	-- 검수 칸 묶음 표시(덩어리마다 글자 하나 + 칸 위 효과). 같은 묶음이면 다시 짓지 않는다
	BattleStage.GroupMarks(self.tiles, "Pending", if gimmick then deleting else {})
	BattleStage.GroupMarks(self.tiles, "Gone", gone)
	-- 공격 범위는 따로 한 층(칸 위에 뜬 레이저 둘레 + 묶음 글자) — 버프·검수 칸 위에서도 묻히지 않게(2026-10-03·10-09 요청)
	-- 보스전: 부위마다 색이 다른 범위 + 부위에서 쏘는 레이저 / 보통 적: 주황(공격 범위)·빨강(회피 불가)
	local threatKeys: { [string]: { any } } = {}
	if not self.layers.Range then
		threatKeys = {}
	elseif snapshot.Boss or snapshot.Callisto then
		threatKeys = partRanges
	else
		for key in threatened do
			threatKeys[key] = { { Group = "Threat", Color = Color3.fromRGB(255, 150, 40), Label = "공격 범위" } }
		end
		for key in unavoid do
			threatKeys[key] = { { Group = "Unavoid", Color = Color3.fromRGB(255, 30, 40), Label = "회피 불가", Unavoid = true } }
		end
	end
	local director = self.director
	BattleStage.ThreatMarks(self.tiles, threatKeys, function(id: string): BasePart?
		local model = director and director:Model(id)
		return model and model.PrimaryPart
	end)

	--[[
		슬롯·공격 버튼 칠하기. 재사용 대기·카드 잠김·스테미나 부족을 슬롯마다 보여 준다(값만 있고 화면에
		아무 표시가 없으면 "왜 스킬이 안 나가지" 버그처럼 보인다).
	]]
	if self.hud then
		self.hud:Paint({
			Selected = self.selectedSkill,
			Stamina = (self.snapshot and self.snapshot.AllyStamina) or 0,
			Stunned = (self.snapshot and self.snapshot.AllyStunned) == true,
		})
	end
end

--=== 입력: 드래그 이동 ===--

function BattleClient:_tileUnderCursor(): any?
	local camera = workspace.CurrentCamera
	if not camera or not self.folder then
		return nil
	end
	local location = UserInputService:GetMouseLocation()
	local ray = camera:ViewportPointToRay(location.X, location.Y)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { self.folder }
	local hit = workspace:Raycast(ray.Origin, ray.Direction * 900, params)
	if not hit then
		return nil
	end
	local side, x, y = hit.Instance.Name:match("^Tile_(%a+)_(%d+)_(%d+)$")
	if side ~= "Ally" then
		return nil
	end
	return { X = tonumber(x), Y = tonumber(y) }
end

--[[
	커서 아래 보스 부위(정보 창, 2026-10-02 사용자: "보스를 클릭하면 부위 포함 모든 스킬 설명").
	부위 몸은 광선에 안 맞으므로(CanQuery 꺼짐 — 칸 드래그 광선이 막히지 않게) 부위마다 몸 상자를 화면에 비춰
	커서를 품은 것 가운데 **가장 작은 상자**를 고른다(앞 부위가 뒤 코어보다 작다). 돌려주는 값: 부위 키(Head·Core …)
]]
function BattleClient:_bossPartUnderCursor(): string?
	local director = self.director
	local camera = workspace.CurrentCamera
	local snapshot = self.snapshot
	if not director or not camera or not (snapshot and (snapshot.Boss or snapshot.Callisto)) then
		return nil
	end
	local mouse = UserInputService:GetMouseLocation()
	local best, bestArea = nil, math.huge
	for id, actor in director.Actors do
		local unit = snapshot.Units[id]
		-- 보스 부위, 또는 칼리스토 몸("Callisto" 를 돌려준다)
		local callisto = actor.Foe == true and unit ~= nil and unit.DefId == "Callisto"
		if not (callisto or (actor.Kind == "Boss" and unit and unit.Part)) or not actor.Model or not actor.Model.Parent then
			continue
		end
		local cf, size = actor.Model:GetBoundingBox()
		local minX, minY, maxX, maxY = math.huge, math.huge, -math.huge, -math.huge
		local front = false
		for _, sx in { -0.5, 0.5 } do
			for _, sy in { -0.5, 0.5 } do
				for _, sz in { -0.5, 0.5 } do
					local v, onScreen = camera:WorldToViewportPoint(cf:PointToWorldSpace(size * Vector3.new(sx, sy, sz)))
					front = front or (onScreen and v.Z > 0)
					minX, minY, maxX, maxY = math.min(minX, v.X), math.min(minY, v.Y), math.max(maxX, v.X), math.max(maxY, v.Y)
				end
			end
		end
		local mx, my = mouse.X, mouse.Y
		if front and mx >= minX and mx <= maxX and my >= minY and my <= maxY then
			local area = (maxX - minX) * (maxY - minY)
			if area < bestArea then
				best, bestArea = if callisto then "Callisto" else unit.Part, area
			end
		end
	end
	return best
end

function BattleClient:_bindInput()
	UserInputService.InputBegan:Connect(function(input, processed)
		if processed or not self.active or self.qte then
			return
		end
		-- 보스 정보 창: 부위를 누르면 연다(연출 중에도 — 아군 칸 위를 누른 건 드래그라 빼고),
		-- 열린 채 창 밖을 누르면 닫고 그 누름은 평소대로(드래그) 쓴다
		if input.UserInputType == Enum.UserInputType.MouseButton1 then
			local part = if self.partyPicking or self:_tileUnderCursor() then nil else self:_bossPartUnderCursor()
			if part == "Callisto" then
				self.hud:ShowCallistoInfo(self.snapshot)
				return
			elseif part then
				self.hud:ShowBossInfo(self.snapshot)
				return
			end
			-- AbsolutePosition 은 상단바 아래가 원점(IgnoreGuiInset 이어도) — 마우스 자리에서 상단바 높이를 뺀다
			if self.hud:IsBossInfoOpen() and not self.hud:IsOverBossInfo(UserInputService:GetMouseLocation() - GuiService:GetGuiInset()) then
				self.hud:HideBossInfo()
			end
		elseif input.KeyCode == Enum.KeyCode.Escape and self.hud:IsBossInfoOpen() then
			self.hud:HideBossInfo()
			return
		end
		if input.UserInputType == Enum.UserInputType.MouseButton1 then
			-- 파티 전투: 누른 칸·유닛을 기억해 뒀다가 뗄 때 정한다(_partyRelease). 드래그 집기는 쓰지 않는다
			if self.partyMode then
				local cell, id = self:_partyCursorCell()
				self.partyPress = if cell then { Cell = cell, Id = id, At = os.clock() } else nil
				BattleStage.PressHover()
				-- 화면(GUI)이 먹지 않은 누름만 놓을 때 처리한다 — 유도 단추를 누른 그 클릭의 놓음이 적 고르기 모드를 바로 취소하던 것을 막는다
				self.partyClick = true
				return
			end
			-- 연출(스킬·적 공격) 중에는 집어 들지 않는다
			if self.director and self.director:IsBusy() then
				return
			end
			-- 움직일 수 없는 턴이면 집지도 않는다(서버도 거절한다 — 보이는 자리와 판정 자리가 어긋나지 않게)
			local why = self:_moveBlocked()
			if why then
				self.hud:SetLog(why)
				return
			end
			self.dragging = true
			-- 바로 집지 않는다: 잠깐 누르고 있거나 다른 칸으로 끌 때 집어 든다(클릭마다 들었다 놓는 연출이 나오지 않게)
			self.dragStart = os.clock()
			self.grabbed = false
		elseif self.qte then
			return
		end
	end)

	UserInputService.InputEnded:Connect(function(input)
		if input.UserInputType ~= Enum.UserInputType.MouseButton1 then
			return
		end
		if self.partyMode then
			self:_partyRelease()
			return
		end
		if self.dragging then
			self.dragging = false
			local target = self.dragHover
			self.dragHover = nil
			local me = self.snapshot and self.snapshot.Units.player
			local grabbed = self.grabbed
			self.grabbed = false
			if grabbed and self.director and self.layout then
				-- 놓은 칸에 먼저 내려놓는다(서버가 거절하면 다음 스냅샷이 제자리로 되돌린다)
				local cell = target or (me and me.X and { X = me.X, Y = me.Y })
				if cell then
					self.director:Drop("player", self:_home("Ally", cell.X, cell.Y))
				end
			end
			if target then
				-- 서버에 의도만 보낸다. 실제 위치는 다음 스냅샷이 알려준다.
				self.Remotes.GridAction:FireServer({ Kind = "Move", X = target.X, Y = target.Y })
				-- 내려놓는 연출 중엔 스냅샷 자리를 안 따른다 → 연출이 끝나면 서버 자리로 한 번 더 맞춘다(거절됐으면 제자리로)
				task.delay(0.6, function()
					if self.active then
						self:_renderUnits()
						self:_paintTiles()
					end
				end)
			end
			self:_paintTiles()
		end
	end)

	RunService.RenderStepped:Connect(function()
		if not self.active then
			return
		end
		-- 미뤄둔 적 자리 갱신을 연출이 끝나면 적용한다 (스킬·죽음 모션이 끝나야 적이 움직임)
		if self.pendingRender and self.director and not self:_busy() then
			self.pendingRender = false
			self:_renderUnits()
			self:_paintTiles()
			-- 연출이 끝났으면 보이는 체력을 서버 값에 맞춘다(숫자 나눔 끝수·지속 피해까지)
			self.hud:SetBoss(self:_hpView(self.snapshot))
			self.hud:SetCallisto(self:_hpView(self.snapshot))
		end
		-- 칼리스토 등장·페이즈 전환 컷신(연출이 한가할 때 — 공격 연출과 겹치지 않게)
		self:_callistoCutscene()
		-- 내 차례(연출이 끝났고 막을 공격 · 기다리는 위협이 없음)면 "내 차례까지" 남겨 둔 화면 효과를 거둔다(조율자 셉텐트리오네스 화면 색)
		if
			self.director
			and not self.director:IsBusy()
			and not self.qte
			and not self.threatWaiting
			and not self.pendingThreat
			and #((self.snapshot and self.snapshot.Threats) or {}) == 0
		then
			CombatVfx.MyTurn()
		end
		if self.dragging then
			-- 칸 사이 틈·중앙선에 커서가 가도 이동이 취소되지 않게, 마지막으로 가리킨 칸을 기억한다
			local over = self:_tileUnderCursor()
			if over then
				self.dragHover = over
			end
			self:_paintTiles()
			-- 들린 캐릭터는 가리킨 칸 위 공중을 따라간다
			local hover = self.dragHover
			local me = self.snapshot and self.snapshot.Units.player
			local elsewhere = hover and me and (hover.X ~= me.X or hover.Y ~= me.Y)
			if not self.grabbed and self.director and (elsewhere or os.clock() - (self.dragStart or 0) > 0.18) then
				self.grabbed = true
				self.director:Grab("player")
			end
			if self.grabbed and hover and self.director and self.layout then
				self.director:HoldAt("player", self:_home("Ally", hover.X, hover.Y).Position + Vector3.new(0, 2.2, 0))
			end
		end
		if self.bossCamStart and self.bossCamBase then
			local now = os.clock()
			local cf = if self.snapshot and self.snapshot.Callisto
				then self:_callistoDrift(now - self.bossCamStart)
				else self:_bossCamera(now - self.bossCamStart, now - (self.bossCamLast or now))
			self.bossCamLast = now
			if now - (self.occludeScan or 0) > 1 then
				self.occludeScan = now
				self:_scanOccluders()
			end
			if self.director then
				self.director:SetCamera(cf)
			else
				workspace.CurrentCamera.CFrame = cf
			end
		end
		if self.qte then
			self:_tickQte()
		end
		self:_hoverTile()
		self:_partyDrag()
		self:_pumpThreat()
		self:_pumpParty()
		self:_callistoHold()
	end)

	--[[
		QTE 입력을 `QteDefinitions`가 아는 이름으로 바꿔 넘긴다.
		탭 계열은 "Tap", 방향 계열은 Up/Right/Down/Left다(IsValidInput이 종류별로 가린다).
	]]
	UserInputService.InputBegan:Connect(function(input, processed)
		if processed then
			return
		end
		if input.KeyCode == Enum.KeyCode.Q and not self.qte then
			self:_toggleStance()
			return
		end
		if not self.qte then
			if not self.active then
				return
			end
			-- 파티 전투: 1~6 은 고른 유닛의 스킬. Space·QTE 는 없다
			if self.partyMode then
				if input.KeyCode == Enum.KeyCode.Escape and self.partyPush then
					self.partyPush = nil
					self:_refreshParty()
					self:_paintTiles()
					return
				end
				if input.KeyCode == Enum.KeyCode.Escape and self.partyActorPicking then
					self.partyActorPicking = nil
					self.hud:SetLog("배우 선택을 취소했다")
					self:_refreshParty()
					return
				end
				if input.KeyCode == Enum.KeyCode.Escape and self.partyPicking then
					self.partyPicking = nil
					self.hud:SetLog("유도 고르기를 취소했다")
					self:_refreshParty()
					self:_paintTiles()
					return
				end
				self:_partyHotkey(input)
				return
			end
			-- 1~6 스킬 고르기, Space 공격(QTE 열기)
			local slot = SLOT_KEYS[input.KeyCode]
			if slot and (self.allySkills or {})[slot] then
				self.selectedSkill = slot
				self:_paintTiles()
			elseif input.KeyCode == Enum.KeyCode.Space then
				self:_tryAttack()
			end
			return
		end
		if
			input.UserInputType == Enum.UserInputType.MouseButton1
			or input.KeyCode == Enum.KeyCode.Space
			or input.KeyCode == Enum.KeyCode.E
		then
			self:_qteInput("Tap")
			return
		end
		local directions = {
			[Enum.KeyCode.Up] = "Up",
			[Enum.KeyCode.W] = "Up",
			[Enum.KeyCode.Right] = "Right",
			[Enum.KeyCode.D] = "Right",
			[Enum.KeyCode.Down] = "Down",
			[Enum.KeyCode.S] = "Down",
			[Enum.KeyCode.Left] = "Left",
			[Enum.KeyCode.A] = "Left",
		}
		local direction = directions[input.KeyCode]
		if direction then
			self:_qteInput(direction)
		end
	end)
end

--=== QTE ===--

--[[
	QTE는 클라이언트가 만들고 판정한다 — 입력 시각이 여기에만 있기 때문이다.
	서버로 나가는 것은 **등급 하나**뿐이고, 그 등급이 배율로 쓰인다.
]]
function BattleClient:_startQte(role: QteDefinitions.Role)
	-- 파티 전투에는 QTE 가 없다(2026-11-08 사용자: 배치로 맞고 피하는 전투)
	if self.qte or self.partyMode then
		return
	end
	-- 디버그: QTE 를 건너뛰고 정한 등급을 바로 보낸다
	local auto = self.snapshot and self.snapshot.AutoQte
	if auto and auto ~= "Off" then
		self:_submitGrade(role, auto)
		return
	end
	--[[
		2026-11-06 사용자: "명상, 도발, 가드처럼 피해를 주지 않는 스킬은 QTE를 표시하지 않는다."
		판정 기준 = 스킬 정의 Damage <= 0. 등급은 피해 배율(QteDefinitions.Multiplier "Skill")에만 쓰이고 Partial 이 배율 1 이라
		피해 없는 스킬은 기본 등급 Partial 을 그대로 보낸다(서버는 QTE 를 만들지 않고 등급만 받는다 — 바꿀 곳 없음).
	]]
	if role == "Skill" then
		local chosen = (self.allySkills or {})[self.selectedSkill]
		local def = chosen and BattleSkills.ById(chosen.Id)
		if def and def.Damage <= 0 then
			self:_submitGrade(role, "Partial")
			return
		end
	end
	local rng = Random.new(os.clock() * 1000)
	local beats = if role == "Dodge" and self.pendingThreat then self.pendingThreat.Chain or 1 else 1
	if beats > 1 and not self.pendingThreat.Same then
		-- 칼리스토 신데시·쏟아지는 뭇별: 연타 QTE 하나(화살표 5개 × 비트, 6,000ms)
		self.qte = QteDefinitions.CreateChain(function()
			return rng:NextNumber()
		end, os.clock() * 1000, "tower", beats)
	else
		self.qte = QteDefinitions.Create(role, function()
			return rng:NextNumber()
		end, os.clock() * 1000, "tower", false)
	end
	-- 2026-11-08 '회피 시간' 스탯 삭제 — 회피 QTE 입력 시간은 고정 기본값
	-- 결투사: 실수 몇 개를 더 성공으로 본다(간파·집중 최대·연계)
	self.qte.Forgive = if role == "Dodge" then math.max(0, (self.snapshot and self.snapshot.AllyParryForgive) or 0) else 0
	self.qteStart = os.clock()
	local chosen = self:_selectedSkill()
	local classId = self.snapshot and self.snapshot.AllyClassId or "Berserker"
	self.qteWord = if classId == "Duelist" then "패링" else "회피"
	local title = if role == "Skill"
		then (chosen and chosen.Name or "공격")
		else (self.pendingThreat and self.pendingThreat.SkillName or "적의 공격") .. (if self.qte.BeatSize then " · ⇄ 비트 2 반대" else "")
	local flag = if role == "Dodge" and self.pendingThreat and self.pendingThreat.DodgeOnly then "가드 불가"
		elseif role == "Dodge" and self.pendingThreat and self.pendingThreat.GuardOnly then "회피 불가 · 막기만"
		else nil
	self.hud:QteOpen(self.qte, role, title, self.qteWord, flag)
end

--[[
	QTE 를 **실제 판정값**(`QteDefinitions.VisualState`)으로 그린다. 종류마다 키가 다르다
	(position/targetPosition, outerRadius/targetRadius, count/goal, expectedDirections …) — BattleHud.QteTick.
]]
function BattleClient:_tickQte()
	local challenge = self.qte
	if not challenge then
		return
	end
	local elapsed = (os.clock() - self.qteStart) * 1000
	self.hud:QteTick(challenge, QteDefinitions.VisualState(challenge, elapsed), elapsed)
	if elapsed >= challenge.DurationMs then
		self:_resolveQte()
	end
end

--[[
	입력을 종류에 맞게 먹인다. 시험판(`Battle3DController:_qteInput`)과 같은 계약이다.
	  Mash        누를 때마다 InputCount 증가. 시간이 다 되면 판정
	  Directional 순서를 소비하고 틀리면 Mistakes 증가, 다 넣으면 판정
	  나머지      한 번 누르면 그 시점으로 판정

	이걸 빼먹으면 Mash는 InputCount가 0이라, Directional은 순서를 못 넣어서
	**언제나 실패**한다. 클릭 한 번으로 전부 처리하려 했던 것이 애초에 틀렸다.
]]
function BattleClient:_qteInput(input: string)
	local challenge = self.qte
	if not challenge or not QteDefinitions.IsValidInput(challenge.Type, input) then
		return
	end

	if challenge.Type == "Mash" then
		challenge.InputCount += 1
		return
	end

	if challenge.Type == "Directional" then
		local expected = challenge.ExpectedDirections or {}
		local nextIndex = (challenge.SequenceIndex or 0) + 1
		self.hud:QteMark(nextIndex, QteDefinitions.FeedDirection(challenge, input))
		if nextIndex >= #expected then
			self:_resolveQte()
		end
		return
	end

	self:_resolveQte()
end

function BattleClient:_resolveQte()
	local challenge = self.qte
	if not challenge then
		return
	end
	local elapsed = (os.clock() - self.qteStart) * 1000
	local grade = QteDefinitions.Judge(challenge, elapsed)
	local role = challenge.Role
	local grades = if challenge.BeatSize then QteDefinitions.JudgeChain(challenge) else nil
	self:_endQte()
	self.hud:FlashGrade(role, grade, self.qteWord or "회피")
	self:_submitGrade(role, grade, grades)
end

-- 등급을 서버로 보내고 연출을 시작한다(QTE 를 거쳤든 자동이든)
-- grades = 3연타 QTE 의 비트별 등급(없으면 자동 판정이라 같은 등급으로 채운다)
function BattleClient:_submitGrade(role: QteDefinitions.Role, grade: string, grades: { string }?)
	if role == "Skill" then
		--[[
			번호와 Id를 함께 보낸다. 강화 스킬이 열리고 닫히면 뒤쪽(가드·명상) 번호가
			밀리므로, 서버가 Id를 먼저 보고 정확한 스킬을 집을 수 있게 한다.
		]]
		local chosen = (self.allySkills or {})[self.selectedSkill]
		self.Remotes.GridAction:FireServer({
			Kind = "Skill",
			SkillIndex = self.selectedSkill,
			SkillId = chosen and chosen.Id or nil,
			Grade = grade,
		})
		-- 서버 판정을 기다리지 않고 바로 휘두른다. 피해 숫자는 결과가 오면 붙는다.
		if self.director and chosen then
			-- 붕괴는 차징이 없으면 이번이 "차징"(피해 없음)이다 — 내려치지 않고 힘을 모으는 모션
			local motionId = chosen.Id
			local stacks = self.snapshot and self.snapshot.AllyStatus and self.snapshot.AllyStatus.Stacks
			if motionId == "Collapse" and ((stacks and stacks[ClassResources.CHARGE]) or 0) <= 0 then
				motionId = "CollapseCharge"
			end
			-- 단계 스킬(특이점·붕괴·분쇄·크레셴도 강화): 범위가 몇 단계 켜졌는지로 연출 단계를 고른다(2026-10-03)
			local stage = 1
			local def = BattleSkills.ById(chosen.Id)
			if def and def.GrowResource then
				stage = 1 + self:_growCount(def, (stacks and stacks[def.GrowResource]) or 0)
			end
			self.pendingSkillPlay = self.director:PlaySkill("player", motionId, self:_predictTargets(chosen.Id), nil, stage)
		end
	else
		--[[
			대상은 보내지 않는다. 어느 적의 공격을 막는 중인지는 **서버가 대기열로**
			알고 있고, 여기서 Id를 같이 보내면 어긋날 때 교착이 생긴다(그래서 서버가
			무시하도록 바꿨다). 클라이언트가 넘기는 것은 등급 하나뿐이다.
		]]
		local threat = self.pendingThreat
		self.pendingThreat = nil
		local beats = if threat then threat.Chain or 1 else 1
		if beats > 1 and not grades then
			grades = table.create(beats, grade)
		end
		self.Remotes.GridAction:FireServer({ Kind = "Dodge", Grade = grade, Grades = grades })
		self.chainResult, self.chainLeft = nil, beats
		if beats > 1 then
			self.chainResult = { Hits = {}, Reflect = 0 }
		end
		if self.director and threat then
			-- 예고 칸(범위를 줄인 칼리스토 기술 Fx)·빛 칸·로프(케노스 Fx)의 타일을 Fx ctx 로 넘긴다
			local plan = self.snapshot and self.snapshot.Units[threat.Id] and self.snapshot.Units[threat.Id].Plans
			self:_fxTiles(plan and plan[threat.PlanIndex or 1])
			-- 다이브·파워밤을 쏘면 상공 대기 자세는 끝(이 피니셔가 끝날 때까지 다시 올리지 않는다)
			if threat.SkillId == "CallistoKenosDive" or threat.SkillId == "CallistoKenosBomb" then
				self.perchDone = true
			end
			self.pendingAttackPlay =
				self.director:PlayEnemyAttack(threat.Id, threat.SkillId or "SlimeTackle", "player", grade)
		end
	end
end

function BattleClient:_endQte()
	self.qte = nil
	if self.hud then
		self.hud:QteClose()
	end
end

--=== 파티 전투 (2026-11-08, 파티전투_사양.md) ===--
--[[
	파티 세션(스냅샷 PartyMode): 아군 칸에 유닛 여럿. 서버가 BeginTurn 뒤 행동 하나씩 스냅샷을 보내면 그 사건(Events)을 대기열에 넣고,
	앞 연출이 끝날 때마다 하나씩 튼다(_pumpParty) — 서버가 기다리는 시간은 어림이라 연출이 밀려도 순서·겹침은 여기서 지킨다.
	QTE 는 없다: 솔로 입력(드래그 이동·스킬 바·Space·태세)은 모두 막고, 준비 단계 조작은 PartyHud(스킬·유도·턴 시작)와
	칸 클릭(유닛 고르기 · 끌어서 옮기기/맞바꾸기)으로 한다. 서버 명령: Place · Choose · Homing · BeginTurn.
]]
local PARTY_GAP = 0.25
local PARTY_ORANGE = Color3.fromRGB(255, 150, 40)
local PARTY_SHARE = Color3.fromRGB(120, 210, 255) -- 나눠 맞는 공격(피할 칸이 아니라 모일 칸)
local TILE_SELECT = Color3.fromRGB(236, 186, 78)

--[[
	턴 행동을 트는 중인가: 서버 사건이 대기열에 들어온 뒤 · 대기열이 빌 때까지 · 마지막 연출이 끝날 때까지(partyPlaying) · 행동 사이 짧은 틈.
	2026-12-05 사용자 "유닛 칸을 옮기고나면 잠깐동안 스킬 고르는 창이 사라지는 버그": 전에는 연출기가 움직이기만 하면(내려놓기·맞바꾼
	유닛이 걸어가기) 바쁘다고 쳐 행동 창을 숨겼다 — 이제 준비 단계 자리 옮김 연출은 세지 않는다.
]]
function BattleClient:_busy(): boolean
	local queue = self.partyQueue
	return self.partyPlaying == true or (queue ~= nil and #queue > 0) or os.clock() < (self.partyGapUntil or 0)
end

-- 그 칸에 선 살아 있는 아군 유닛 Id
function BattleClient:_unitIdAt(x: number, y: number): string?
	for id, unit in (self.snapshot and self.snapshot.Units) or {} do
		if unit.Side == "Ally" and unit.ClassId and unit.Alive and not unit.Summon and unit.X == x and unit.Y == y then
			return id
		end
	end
	return nil
end

-- 커서 아래 아군 유닛: 마우스 광선이 유닛 몸(모든 파트)에 맞으면 그 유닛 Id. 이름표·순번 BillboardGui 는 광선에 안 맞는다
function BattleClient:_allyUnderCursor(): string?
	local director, camera, snapshot = self.director, workspace.CurrentCamera, self.snapshot
	if not director or not camera or not snapshot then
		return nil
	end
	local models: { Instance } = {}
	local idOf: { [Instance]: string } = {}
	for id, unit in snapshot.Units do
		if unit.Side == "Ally" and unit.ClassId and unit.Alive and not unit.Summon and id ~= self.partyHeld then
			local model = director:Model(id)
			if model and model.Parent then
				table.insert(models, model)
				idOf[model] = id
			end
		end
	end
	if #models == 0 then
		return nil
	end
	local location = UserInputService:GetMouseLocation()
	local ray = camera:ViewportPointToRay(location.X, location.Y)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = models
	local hit = workspace:Raycast(ray.Origin, ray.Direction * 900, params)
	local node: Instance? = hit and hit.Instance
	while node do
		if idOf[node] then
			return idOf[node]
		end
		node = node.Parent
	end
	return nil
end

-- 아군 칸 타일만 맞히는 광선(인형은 따로 _allyUnderCursor 가 본다)
function BattleClient:_partyTileUnderCursor(): any?
	local camera = workspace.CurrentCamera
	if not camera or not self.tiles then
		return nil
	end
	local list: { Instance } = {}
	for y = 1, GRID_HEIGHT do
		for x = 1, GRID_WIDTH do
			table.insert(list, self.tiles.Ally[y][x])
		end
	end
	local location = UserInputService:GetMouseLocation()
	local ray = camera:ViewportPointToRay(location.X, location.Y)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = list
	local hit = workspace:Raycast(ray.Origin, ray.Direction * 900, params)
	if not hit then
		return nil
	end
	local side, x, y = hit.Instance.Name:match("^Tile_(%a+)_(%d+)_(%d+)$")
	if side ~= "Ally" then
		return nil
	end
	return { X = tonumber(x), Y = tonumber(y) }
end

-- 커서가 가리키는 아군 칸과 그 칸의 유닛(유닛 몸을 가리키면 그 유닛의 칸)
function BattleClient:_partyCursorCell(): (any?, string?)
	local body = self:_allyUnderCursor()
	local unit = body and self.snapshot and self.snapshot.Units[body]
	if unit and unit.X and unit.Y then
		return { X = unit.X, Y = unit.Y }, body
	end
	local tile = self:_partyTileUnderCursor()
	if tile then
		return tile, self:_unitIdAt(tile.X, tile.Y)
	end
	return nil, nil
end

-- 준비 단계에서 조작할 수 있는가
function BattleClient:_partyCanEdit(): boolean
	local snapshot = self.snapshot
	return self.active == true
		and snapshot ~= nil
		and snapshot.Party ~= nil
		and snapshot.Party.Phase == "Prepare"
		and snapshot.Turning ~= true
		and snapshot.Outcome == "Ongoing"
		and not self:_busy()
end

-- step = 이 명령이 통하면 끝나는 트라이얼 과제(TrialUi.STEPS 의 Id)
function BattleClient:_partySend(request: { [string]: any }, step: string?)
	if self.trial then
		self.trial:Sent(step)
	end
	self.Remotes.GridAction:FireServer(request)
end

-- 누른 유닛을 다른 칸으로 끌거나 잠깐 누르고 있으면 집어 든다 → 공중에 뜬 채 들림(Held) 모션으로 커서 칸을 따라간다
-- (2026-12-04 사용자 "캐릭터 띄워졌을 때 모션도 다시 나오게" — 솔로 전투에만 있던 것을 파티에도)
function BattleClient:_partyDrag()
	local press, director = self.partyPress, self.director
	if not self.partyMode or not director then
		return
	end
	if not press or not press.Id or self.partyPicking or self.partyActorPicking or self.partyPush then
		self:_partyLetGo(nil)
		return
	end
	local over = self:_partyCursorCell()
	if not self.partyHeld then
		local moved = over and (over.X ~= press.Cell.X or over.Y ~= press.Cell.Y)
		local unit = self.snapshot and self.snapshot.Units[press.Id]
		if not (moved or os.clock() - press.At > 0.18) or not unit or not unit.ClassId or unit.Summon or not self:_partyCanEdit() or not director:Has(press.Id) then
			return
		end
		self.partyHeld = press.Id
		self.partyHoldCell = press.Cell
		director:Grab(press.Id)
		self:_paintTiles() -- 갈 수 있는 칸을 보여 준다
	end
	self.partyHoldCell = over or self.partyHoldCell
	director:HoldAt(self.partyHeld, self:_home("Ally", self.partyHoldCell.X, self.partyHoldCell.Y).Position + Vector3.new(0, 2.2, 0))
end

--[[
	유닛 옮기기(끌기 · 칸 누르기 · WASD 가 다 여기로). 아군이 선 칸이면 누가 어디로 비켜설지 고르는 모드(partyPush)로 간다.
	서버가 값(발걸음)과 자리를 다시 본다.
]]
function BattleClient:_partyMove(id: string, x: number, y: number, step: string)
	local other = self:_unitIdAt(x, y)
	local steps = self.snapshot and self.snapshot.Party.Steps
	if steps and other and other ~= id then
		local cost = (steps.Reach[id] or {})[x .. "," .. y]
		if cost and cost <= steps.Left then
			self.partyPush = { Id = id, Other = other, Who = other, X = x, Y = y }
			-- 비켜설 칸이 하나도 없으면 고를 것도 없다
			if next(self:_pushCells()) == nil then
				self.partyPush.Who = id
				if next(self:_pushCells()) == nil then
					self.partyPush = nil
					self.hud:SetLog("비켜설 칸이 없다")
				end
			end
			return
		end
	end
	self:_partySend({ Kind = "Place", Id = id, X = x, Y = y }, step)
end

-- 고르는 중인 겹침에서 비켜설 수 있는 칸 { ["x,y"] = { x, y } }(규칙은 GridBattle.StepUnit 과 같다)
function BattleClient:_pushCells(): { [string]: { number } }
	local out: { [string]: { number } } = {}
	local push, snapshot = self.partyPush, self.snapshot
	local mover = push and snapshot and snapshot.Units[push.Id]
	if not mover or not mover.X then
		return out
	end
	local grid = self:_gridFromSnapshot()
	local closed = table.clone(self.goneCells or {})
	for _, m in snapshot.MudPools or {} do
		closed[m.X .. "," .. m.Y] = true
	end
	local reach = if push.Who == push.Other and mover.ClassId == "Berserker" then 2 else 1
	for _, d in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
		for far = 1, reach do
			local x, y = push.X + d[1] * far, push.Y + d[2] * far
			local key = x .. "," .. y
			local there = BattleGrid.Occupant(grid, "Ally", x, y)
			if closed[key] or not BattleGrid.IsEnabled(grid, "Ally", x, y) or (there ~= nil and there ~= push.Id) then
				break
			end
			if there == nil or push.Who == push.Other then
				out[key] = { x, y }
			end
		end
	end
	-- 첫 턴 배치는 멀리서도 맞바꾼다
	if snapshot.Party.Steps.Free and push.Who == push.Other then
		out[mover.X .. "," .. mover.Y] = { mover.X, mover.Y }
	end
	return out
end

-- 비켜설 칸을 골랐다
function BattleClient:_pushTo(cell: { number }?)
	local push = self.partyPush
	local mover = push and self.snapshot and self.snapshot.Units[push.Id]
	if not cell or not mover then
		return
	end
	self.partyPush = nil
	local swap = push.Who == push.Other and cell[1] == mover.X and cell[2] == mover.Y
	self:_partySend({ Kind = "Place", Id = push.Id, X = push.X, Y = push.Y, Push = if swap then nil else { Who = push.Who, X = cell[1], Y = cell[2] } }, "Push")
	self:_refreshParty()
	self:_paintTiles()
end

-- WASD: 화면에서 그 쪽에 가장 가까운 칸 방향(판이 어느 쪽으로 놓였든)
function BattleClient:_stepDirection(key: Enum.KeyCode): { number }?
	local camera = workspace.CurrentCamera
	local tiles = self.tiles and self.tiles.Ally
	if not camera or not tiles then
		return nil
	end
	local look = camera.CFrame.LookVector
	local up = Vector3.new(look.X, 0, look.Z).Unit
	local right = camera.CFrame.RightVector
	local want = if key == Enum.KeyCode.W then up elseif key == Enum.KeyCode.S then -up elseif key == Enum.KeyCode.D then right elseif key == Enum.KeyCode.A then -right else nil
	if not want then
		return nil
	end
	local stepX, stepY = (tiles[1][2].Position - tiles[1][1].Position).Unit, (tiles[2][1].Position - tiles[1][1].Position).Unit
	local best, bestDot = nil, -math.huge
	for _, d in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
		local dot = (stepX * d[1] + stepY * d[2]):Dot(want)
		if dot > bestDot then
			best, bestDot = d, dot
		end
	end
	return best
end

-- 들고 있던 유닛을 cell(nil = 제자리)에 내려놓는다. 서버가 거절하면 0.6초 뒤 서버 자리로 맞춘다
function BattleClient:_partyLetGo(cell: any?)
	local id = self.partyHeld
	if not id then
		return
	end
	self.partyHeld = nil
	self.partyHoldCell = nil
	local unit = self.snapshot and self.snapshot.Units[id]
	local at = cell or (if unit and unit.X then unit else nil)
	if self.director and self.layout and at then
		self.director:Drop(id, self:_home("Ally", at.X, at.Y))
		task.delay(0.6, function()
			if self.active then
				self:_renderUnits()
				self:_paintTiles()
			end
		end)
	end
end

-- 마우스가 가리키는 칸(아군·적)에 테두리. 몸을 가리키면 그 유닛이 선 칸
function BattleClient:_hoverTile()
	local part: BasePart? = nil
	if self.tiles and self.snapshot then
		local cell = self:_partyCursorCell()
		if cell then
			part = self.tiles.Ally[cell.Y][cell.X]
		elseif not self.snapshot.Boss then
			local _, _, foe = self:_enemyUnderCursor()
			part = if foe then self.tiles.Enemy[foe.Y][foe.X] else nil
		end
	end
	if part ~= self.hoverPart then
		self.hoverPart = part
		BattleStage.Hover(part)
	end
end

-- 마우스를 놓았다: 유닛을 끌어 놓았으면 옮기기/맞바꾸기, 그 자리에서 뗐으면 고르기(고른 채 빈 칸을 누르면 거기로 옮김)
function BattleClient:_partyRelease()
	local press = self.partyPress
	self.partyPress = nil
	local clicked = self.partyClick
	self.partyClick = false
	if not self.snapshot or not clicked then
		return
	end
	-- 비켜설 칸 고르는 중: 초록 칸이면 거기로, 다른 곳이면 취소
	if self.partyPush then
		local cell = self:_partyCursorCell()
		local to = if cell then self:_pushCells()[cell.X .. "," .. cell.Y] else nil
		if to and self:_partyCanEdit() then
			self:_pushTo(to)
		else
			self.partyPush = nil
			self:_refreshParty()
			self:_paintTiles()
		end
		return
	end
	-- 배우 선택 중이면 이 클릭은 아군 지목이다(후보가 아닌 곳을 누르면 취소)
	if self.partyActorPicking then
		local owner = self.partyActorPicking
		self.partyActorPicking = nil
		local _, id = self:_partyCursorCell()
		if id and self:_partyCanEdit() then
			self:_partySend({ Kind = "PickActor", Id = owner, TargetId = id })
		else
			self.hud:SetLog("배우 선택을 취소했다")
		end
		self:_refreshParty()
		self:_paintTiles()
		return
	end
	-- 유도할 적 고르기 중이면 이 클릭은 적 고르기다: 적이 선 칸이면 붙이고, 빈 적 칸이면 모드 유지, 그 밖(아군 칸·다른 곳)은 취소
	if self.partyPicking then
		local enemyId, overEnemyTile = self:_enemyUnderCursor()
		if enemyId then
			self:_partyPickEnemy(enemyId)
		elseif overEnemyTile then
			self.hud:SetLog("그 칸에는 적이 없다")
		else
			self.partyPicking = nil
			self.hud:SetLog("유도 고르기를 취소했다")
			self:_refreshParty()
			self:_paintTiles()
		end
		return
	end
	if not press then
		return
	end
	local cell, id = self:_partyCursorCell()
	if self.partyHeld then
		cell = self.partyHoldCell
	end
	if not cell or not self:_partyCanEdit() then
		self:_partyLetGo(nil)
		return
	end
	local moved = cell.X ~= press.Cell.X or cell.Y ~= press.Cell.Y
	self:_partyLetGo(if moved then cell else nil)
	if press.Id and moved then
		self.partySelected = press.Id
		self:_partyMove(press.Id, cell.X, cell.Y, "Drag")
	elseif cell.X == press.Cell.X and cell.Y == press.Cell.Y then
		if id then
			self.partySelected = id
		elseif self.partySelected then
			self:_partyMove(self.partySelected, cell.X, cell.Y, "Click")
		end
	end
	self:_refreshParty()
	self:_paintTiles()
end

-- 커서 아래 적: 적 몸(광선) → 적 칸 순서로 찾는다. 돌려주는 값: 적 Id, 적 칸 위인가, 그 칸
function BattleClient:_enemyUnderCursor(): (string?, boolean, any?)
	local director, camera, snapshot = self.director, workspace.CurrentCamera, self.snapshot
	if not director or not camera or not snapshot or not self.tiles then
		return nil, false
	end
	local location = UserInputService:GetMouseLocation()
	local ray = camera:ViewportPointToRay(location.X, location.Y)
	local models: { Instance } = {}
	local idOf: { [Instance]: string } = {}
	for id, unit in snapshot.Units do
		if unit.Side == "Enemy" and unit.Alive and not unit.Twin then
			local model = director:Model(id)
			if model and model.Parent then
				table.insert(models, model)
				idOf[model] = id
			end
		end
	end
	if #models > 0 then
		local params = RaycastParams.new()
		params.FilterType = Enum.RaycastFilterType.Include
		params.FilterDescendantsInstances = models
		local hit = workspace:Raycast(ray.Origin, ray.Direction * 900, params)
		local node: Instance? = hit and hit.Instance
		while node do
			if idOf[node] then
				local unit = snapshot.Units[idOf[node]]
				return idOf[node], true, if unit.X and unit.Y and unit.GridSide ~= "Ally" then { X = unit.X, Y = unit.Y } else nil
			end
			node = node.Parent
		end
	end
	local list: { Instance } = {}
	for y = 1, GRID_HEIGHT do
		for x = 1, GRID_WIDTH do
			table.insert(list, self.tiles.Enemy[y][x])
		end
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = list
	local hit = workspace:Raycast(ray.Origin, ray.Direction * 900, params)
	if hit then
		local side, x, y = hit.Instance.Name:match("^Tile_(%a+)_(%d+)_(%d+)$")
		if side == "Enemy" then
			for id, unit in snapshot.Units do
				if unit.Side == "Enemy" and unit.Alive and not unit.Twin and unit.GridSide ~= "Ally" then
					for _, c in unit.Cells or { { unit.X, unit.Y } } do
						if c[1] == tonumber(x) and c[2] == tonumber(y) then
							return id, true, { X = tonumber(x), Y = tonumber(y) }
						end
					end
				end
			end
			return nil, true, { X = tonumber(x), Y = tonumber(y) } -- 빈 적 칸
		end
	end
	return nil, false
end

-- 유도를 붙일 유닛(partyPicking)에 고른 적을 대상으로 붙인다
function BattleClient:_partyPickEnemy(enemyId: string)
	local unitId = self.partyPicking
	self.partyPicking = nil
	if unitId and self:_partyCanEdit() then
		self:_partySend({ Kind = "Homing", Id = unitId, On = true, TargetId = enemyId }, "Homing")
	end
	self:_refreshParty()
	self:_paintTiles()
end

-- 숫자키 1~6: 고른 유닛의 스킬 고르기. 카드 전투: 숫자 = 고른 유닛의 몇 번째 카드 쓰기, Backspace = 되돌리기, WASD = 한 칸 옮기기, Z = 이동 무르기
function BattleClient:_partyHotkey(input: InputObject)
	local snapshot = self.snapshot
	if snapshot and snapshot.Party and snapshot.Party.Cards then
		if not self:_partyCanEdit() then
			return
		end
		if input.KeyCode == Enum.KeyCode.Backspace then
			self:_partySend({ Kind = "Undo" }, "Return")
			return
		end
		if input.KeyCode == Enum.KeyCode.Z and snapshot.Party.Steps then
			self:_partySend({ Kind = "UndoStep" }, "Undo")
			return
		end
		-- WASD: 고른 유닛을 한 칸 옮긴다. 비켜설 칸을 고르는 중이면 그 방향으로 비켜선다
		local dir = if snapshot.Party.Steps then self:_stepDirection(input.KeyCode) else nil
		if dir then
			local unit = if self.partySelected then snapshot.Units[self.partySelected] else nil
			if self.partyPush then
				local x, y = self.partyPush.X + dir[1], self.partyPush.Y + dir[2]
				self:_pushTo(self:_pushCells()[x .. "," .. y])
			elseif unit and unit.X then
				local x, y = unit.X + dir[1], unit.Y + dir[2]
				if x >= 1 and x <= GRID_WIDTH and y >= 1 and y <= GRID_HEIGHT then
					self:_partyMove(unit.Id or self.partySelected, x, y, "Key")
					self:_refreshParty()
					self:_paintTiles()
				end
			end
			return
		end
		local left = CARD_KEYS[input.KeyCode]
		for _, card in if left then snapshot.Party.Cards.Hand else {} do
			if card.Unit == self.partySelected then
				left -= 1
				if left == 0 then
					self:_partySend({ Kind = "PlayCard", Key = card.Key }, "Play")
				end
			end
		end
		return
	end
	local slot = SLOT_KEYS[input.KeyCode]
	if not slot or not self.partySelected or not snapshot or not snapshot.Party or not self:_partyCanEdit() then
		return
	end
	for _, member in snapshot.Party.Members do
		if member.Id == self.partySelected and member.Skills[slot] then
			self:_partySend({ Kind = "Choose", Id = member.Id, SkillId = member.Skills[slot].Id })
		end
	end
end

--[[
	맞는 대상이 하나도 없는 유닛(= '빗나감'). 피해 스킬인데 미리보기 모양(유도 반영)에 적이 선 칸이 없을 때.
	지원기·가드처럼 피해가 없는 스킬은 헛치는 게 없다.
]]
function BattleClient:_partyMiss(snapshot: any): { [string]: boolean }
	local miss: { [string]: boolean } = {}
	local occupied: { [string]: boolean } = {}
	for _, unit in snapshot.Units do
		if unit.Side == "Enemy" and unit.Alive and unit.X and unit.Y and unit.GridSide ~= "Ally" then
			for _, c in unit.Cells or { { unit.X, unit.Y } } do
				occupied[c[1] .. "," .. c[2]] = true
			end
		end
	end
	for id, view in snapshot.Preview or {} do
		local skill = BattleSkills.ById(view.SkillId)
		if not skill or (skill.Damage or 0) <= 0 then
			continue
		end
		local hit = false
		for _, motion in view.Motions do
			for _, c in motion do
				if c.Side == "Enemy" and occupied[c.X .. "," .. c.Y] then
					hit = true
				end
			end
		end
		miss[id] = not hit
	end
	return miss
end

-- 파티 화면(위 순서 띠 · 아래 준비 판) 다시 그리기
function BattleClient:_refreshParty()
	local snapshot = self.snapshot
	if not self.partyMode or not snapshot or not snapshot.Party then
		return
	end
	local selected = self.partySelected
	if not selected or not (snapshot.Units[selected] and snapshot.Units[selected].Alive) then
		-- 아무도 안 골랐으면(또는 고른 유닛이 쓰러졌으면) 행동 순서 첫 유닛
		selected = PartyHud and (PartyHud.OrderOf(snapshot)[1] or PartyHud.RosterOf(snapshot)[1]) or nil
		self.partySelected = selected
	end
	-- 퍼펫티어: 준비 단계에 마리오네트 자리가 비어 있으면 턴마다 한 번 지목 모드를 자동으로 연다(첫 턴 포함)
	if self:_partyCanEdit() then
		for _, member in snapshot.Party.Members do
			local key = tostring(snapshot.Turn) .. member.Id
			if member.ActorPick and #member.ActorPick > 0 and self.actorPrompted ~= key then
				self.actorPrompted = key
				self.partyActorPicking = member.Id
				self.partySelected = member.Id
				selected = member.Id
				self.hud:SetLog("실로 묶을 아군을 고른다")
				break
			end
		end
	end
	if not self:_partyCanEdit() then
		self.partyActorPicking = nil
		self.partyPush = nil
	end
	self.partyHoverUnit = nil
	self.partyHover = nil -- 창을 다시 그리면 마우스가 올라 있던 슬롯도 새로 만들어진다
	if self.partyHud then
		-- 예고 칸에 선 유닛(가드 안내)
		local threatened: { [string]: boolean } = {}
		local keys = self:_partyThreatKeys(snapshot, self:_gridFromSnapshot())
		for id, unit in snapshot.Units do
			if unit.Side == "Ally" and unit.ClassId and unit.Alive and not unit.Summon and unit.X and keys[unit.X .. "," .. unit.Y] then
				threatened[id] = true
			end
			-- 밀려서 맞는 것 · 월 필그림이 대신 맞는 것까지 센 엔진 값이 있으면 그것을 쓴다
			if snapshot.Foresee and unit.Side == "Ally" then
				threatened[id] = (snapshot.Foresee.Hits[id] or 0) > 0 or nil
			end
		end
		-- 유닛의 효과 아이콘(솔로 효과 줄과 같은 함수) — 고른 유닛, 또는 마우스를 올린 카드의 주인
		local function effectsOf(id: string): { any }
			for _, member in snapshot.Party.Members do
				if member.Id ~= id then
					continue
				end
				local effects = buildEffects(snapshot, member.Status, member.ClassId, false)
				-- 숙달: 마리오네트 3이 된 아군의 이름이 목록으로 붙는다(효과는 없다)
				for _, e in effects do
					if e.Id == ClassResources.MASTERY and member.Mastery and #member.Mastery > 0 then
						e.Desc = (e.Desc or "") .. "\n숙달 목록: " .. table.concat(member.Mastery, ", ")
					end
				end
				return effects
			end
			return {}
		end
		self.partyHud:Update(snapshot, {
			Selected = selected,
			Busy = self:_busy(),
			Acting = if snapshot.Party.Phase == "Prepare" then nil else self.partyActing,
			Miss = self:_partyMiss(snapshot),
			StandOf = function(id: string): Model?
				return if self.director then self.director:Model(id) else nil
			end,
			EffectsOf = effectsOf,
			Threatened = threatened,
			Picking = self.partyPicking,
			ActorPicking = self.partyActorPicking,
			Push = self.partyPush,
		})
		-- 기록 한 줄은 아래 띠 바로 위
		self.hud:SetLogBottom(self.partyHud:Height() + 6)
	end
	self:_updatePartyInfo()
end

-- 이번 턴 추적 공격이 노리는 아군 Id 표({ [id] = true }) — 예고 때 정한 Plan.TargetId('노림')
function BattleClient:_aimedIds(snapshot: any): { [string]: boolean }
	local aimed: { [string]: boolean } = {}
	for _, enemyId in snapshot.Planned or {} do
		local unit = snapshot.Units[enemyId]
		for _, plan in (unit and (unit.Plans or (unit.Plan and { unit.Plan }))) or {} do
			if plan.Seek and plan.TargetId then
				aimed[plan.TargetId] = true
			end
		end
	end
	return aimed
end

-- 유닛 머리 아래 이름·체력(보이는 체력 — 피해 숫자가 뜨는 순간 줄어든다)
function BattleClient:_updatePartyInfo()
	local snapshot, director = self.snapshot, self.director
	if not self.partyMode or not snapshot or not director then
		return
	end
	local aimed = self:_aimedIds(snapshot)
	for id, unit in snapshot.Units do
		if unit.Side ~= "Ally" or not unit.ClassId then
			continue
		end
		local model = director:Model(id)
		local root = model and model:FindFirstChild("HumanoidRootPart")
		if not root then
			continue
		end
		local gui = root:FindFirstChild("PartyInfo") :: BillboardGui?
		if not gui then
			local made = make("BillboardGui", {
				Name = "PartyInfo",
				Size = UDim2.fromOffset(140, 18),
				StudsOffset = Vector3.new(0, -3.8, 0),
				AlwaysOnTop = true,
				Active = false,
			}, root)
			make("TextLabel", {
				Name = "Text",
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = Color3.fromRGB(18, 18, 22),
				BackgroundTransparency = 0.25,
				BorderSizePixel = 0,
				TextColor3 = if PartyHud then PartyHud.ClassColor(unit.ClassId) else Color3.new(1, 1, 1),
				Font = Enum.Font.GothamBold,
				TextSize = 11,
				TextScaled = false,
				AutoLocalize = false,
			}, made)
			gui = made
		end
		-- 멀리서 볼 때 옆 칸 이름표끼리 겹치지 않게 열 번호가 홀수/짝수인 유닛을 위아래로 비킨다
		;(gui :: BillboardGui).StudsOffset = Vector3.new(0, -3.8 - (if (unit.X or 0) % 2 == 0 then 1.7 else 0), 0)
		local text = (gui :: BillboardGui):FindFirstChild("Text") :: TextLabel
		local shown = (self.hpShown and self.hpShown[id]) or unit.Health
		local steps = snapshot.Party.Steps
		text.Text = string.format("%s%s%s%s  %d/%d", if steps and snapshot.Party.Phase == "Prepare" and steps.Planted[id] then "버팀 · " else "", if aimed[id] then "노림 ▶ " else "", if unit.Strung then "실 ▶ " else "", unit.Name, math.ceil(shown), unit.MaxHealth)
		text.TextColor3 = if aimed[id] then Color3.fromRGB(255, 120, 110) elseif PartyHud then PartyHud.ClassColor(unit.ClassId) else Color3.new(1, 1, 1)
		;(gui :: BillboardGui).Enabled = unit.Alive
	end
end

--[[
	유닛 하나의 모습을 만드는 곳(2026-11-08 사용자: "유닛은 다 그냥 플레이어 스킨 따라가게 하자.(임시로) 후에 유닛별로 장비나 이런거 맞춰줘서 차별성 둘거야").
	임시: 플레이어 스킨 — 플레이어 캐릭터를 복제한 R6 인형 그대로(직업 색칠 없음). 유닛별 장비·외형을 입히려면 여기만 고친다.
	스크립트·소리·이름표·윤곽은 빼고, 복제본에 붙어 온 1번 유닛의 무기 묶음(CombatWeapon)도 뺀다 —
	무기는 CombatDirector.AddHumanoid 가 이 유닛의 ClassId 로 다시 붙인다(모션도 그 직업 세트).
]]
function BattleClient:_makeUnitLook(unitId: string, _classId: string): Model?
	local character = self.player.Character
	if not character or not self.folder then
		return nil
	end
	local was = character.Archivable
	character.Archivable = true
	local doll = character:Clone()
	character.Archivable = was
	if not doll then
		return nil
	end
	local carried = doll:FindFirstChild("CombatWeapon")
	if carried then
		carried:Destroy()
	end
	for _, d in doll:GetDescendants() do
		if d:IsA("BaseScript") or d:IsA("Sound") or d:IsA("ForceField") or d:IsA("BillboardGui") or d:IsA("Highlight") then
			d:Destroy()
		elseif d:IsA("BasePart") then
			d.Anchored = false
			d.CanCollide = false
			d.CanTouch = false
			d.CanQuery = true -- 마우스 광선이 인형 몸에 맞아야 유닛을 고를 수 있다(_allyUnderCursor). 칸 광선은 타일만 겨눈다
		end
	end
	local root = doll:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		root.Anchored = true
	end
	local humanoid = doll:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
		humanoid.PlatformStand = true
	end
	doll.Name = "PartyUnit_" .. unitId
	doll.Parent = self.folder
	return doll
end

-- 전쟁광: 질서 = 클레이모어, 폭동 = 버스터(2026-12-24). 난무면 모션 안에서 벌써 바뀌어 있어 아무 일도 없다
function BattleClient:_armWar(id: string, classId: string?, unit: any)
	if classId == "Berserker" and self.director then
		self.director:SwapWeapon(id, WeaponDefinitions.ForState(classId, unit.Stacks), true)
	end
end

--[[
	파티 아군 인형: 첫 유닛("player")은 _renderUnits 가 아바타로 세운다. 나머지는 직업 색 인형을 칸에 세우고 직업 무기를 든다
	(CombatDirector.AddHumanoid). 쓰러진 유닛은 쓰러짐 연출 뒤 치운다.
]]
function BattleClient:_renderPartyAllies()
	local snapshot, director = self.snapshot, self.director
	if not snapshot or not director or not self.layout then
		return
	end
	self.dolls = self.dolls or {}
	for id, unit in snapshot.Units do
		if unit.Side ~= "Ally" or not unit.ClassId or id == "player" then
			continue
		end
		if not unit.Alive then
			if director:Has(id) then
				director:Kill(id)
			elseif self.dolls[id] then
				self.dolls[id]:Destroy()
				self.dolls[id] = nil
			end
			continue
		end
		if not unit.X or not unit.Y then
			continue
		end
		local home = self:_home("Ally", unit.X, unit.Y)
		if director:Has(id) then
			if not director:IsHeld(id) then
				director:SetHome(id, home)
			end
			self:_armWar(id, unit.ClassId, unit)
		else
			local doll = self.dolls[id] or self:_makeUnitLook(id, unit.ClassId)
			if doll then
				self.dolls[id] = doll
				director:AddHumanoid(id, doll, unit.ClassId, home, WeaponDefinitions.ForState(unit.ClassId, unit.Stacks))
				director:SetHome(id, home, true)
				if unit.Summon then
					self:_styleSummon(doll)
				end
			end
		end
	end
	local me = snapshot.Units.player
	if me and not me.Alive and director:Has("player") then
		director:Kill("player")
	end
	self:_hideFallenAvatar()
	self:_updatePartyInfo()
end

--[[
	소환 유닛(퍼펫, 2026-11-29): 본뜬 대상의 외형(_makeUnitLook 복제 + 직업 무기)을 그대로 쓰되 반투명 + 연보라 윤곽 + 머리 위로 올라가는 실 한 줄로 구별한다.
	무기는 AddHumanoid 가 붙인 뒤라서 호출은 그 뒤에 한다. 실은 뿌리에 용접된 가는 네온 막대(뿌리가 연출로 움직이면 같이 간다).
]]
function BattleClient:_styleSummon(doll: Model)
	for _, d in doll:GetDescendants() do
		if d:IsA("BasePart") and d.Name ~= "PuppetString" then
			d.Transparency = math.max(d.Transparency, 0.55)
		end
	end
	local root = doll:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") and not doll:FindFirstChild("PuppetString") then
		local line = Instance.new("Part")
		line.Name = "PuppetString"
		line.Size = Vector3.new(0.08, 14, 0.08)
		line.Material = Enum.Material.Neon
		line.Color = Color3.fromRGB(232, 224, 208)
		line.Transparency = 0.15
		line.CanCollide = false
		line.CanTouch = false
		line.CanQuery = false
		line.Massless = true
		line.CFrame = root.CFrame * CFrame.new(0, 10.5, 0)
		line.Parent = doll
		local weld = Instance.new("WeldConstraint")
		weld.Part0 = root
		weld.Part1 = line
		weld.Parent = line
	end
end

--[[
	쓰러진 첫 유닛(player): 쓰러짐 연출이 끝나 배우가 치워지면 아바타를 감춘다(다른 유닛 인형은 치워진다).
	이 화면에서만 투명 처리(LocalTransparencyModifier)하고 전투가 끝나면 되돌린다.
]]
function BattleClient:_hideFallenAvatar()
	local snapshot, director = self.snapshot, self.director
	local me = snapshot and snapshot.Units.player
	local character = self.player.Character
	if not me or me.Alive or not director or director:Has("player") or not character or self.avatarHidden then
		return
	end
	self.avatarHidden = true
	for _, d in character:GetDescendants() do
		if d:IsA("BasePart") then
			d.LocalTransparencyModifier = 1
		end
	end
end

function BattleClient:_showAvatar()
	if not self.avatarHidden then
		return
	end
	self.avatarHidden = false
	local character = self.player.Character
	for _, d in if character then character:GetDescendants() else {} do
		if d:IsA("BasePart") then
			d.LocalTransparencyModifier = 0
		end
	end
end

-- 전투가 끝나면(끝·그만두기·재시작) 인형·이름표·순번 표지를 전부 치운다. 이름표는 플레이어 캐릭터에 붙어 있어 따로 지운다
function BattleClient:_clearPartyMarks()
	local character = self.player.Character
	for _, d in if character then character:GetDescendants() else {} do
		if d.Name == "PartyInfo" or d.Name == "OrderMark" then
			d:Destroy()
		end
	end
	for id, doll in self.dolls or {} do
		doll:Destroy()
		self.dolls[id] = nil
	end
	for _, side in { "Ally", "Enemy" } do
		for _, row in (self.tiles and (self.tiles :: any)[side]) or {} do
			for _, part in row do
				BattleStage.OrderMark(part, nil)
				BattleStage.Tag(part, nil)
			end
		end
	end
end

-- 적이 예고한 공격이 덮는 아군 칸(주황 레이저 층). 예고(Plan)가 있으면 그 칸, 없으면 그 적의 스킬 모양을 제 행 기준으로
function BattleClient:_partyThreatKeys(snapshot: any, grid: BattleGrid.Grid): { [string]: { any } }
	local keys: { [string]: { any } } = {}
	local seen: { [string]: number } = {}
	for _, enemyId in snapshot.Planned or {} do
		local unit = snapshot.Units[enemyId]
		seen[enemyId] = (seen[enemyId] or 0) + 1
		if not unit or not unit.Alive then
			continue
		end
		local plan = (unit.Plans and unit.Plans[seen[enemyId]]) or (seen[enemyId] == 1 and unit.Plan) or nil
		local cells: { { number } } = {}
		local fromEngine = snapshot.ThreatCells and snapshot.ThreatCells[enemyId] and snapshot.ThreatCells[enemyId][seen[enemyId]]
		if fromEngine then
			-- 판정과 같은 함수가 계산한 '지금 맞히는 칸'(GridBattle.PlanThreatCells) — 추적 공격은 대상이 옮긴 칸을 따라온다
			cells = fromEngine
		elseif plan then
			local skill = BattleSkills.ById(plan.SkillId)
			local damaging = skill ~= nil and ((skill.Damage or 0) > 0 or skill.HpRatio ~= nil or skill.Inflicts == true) and not plan.Canceled
			if damaging then
				for _, c in plan.Cells do
					table.insert(cells, c)
				end
			end
		elseif unit.Y then
			local foeSkill = BattleSkills.OfEnemy(unit.DefId, unit.SkillIndex)
			for _, shape in if foeSkill.Damage > 0 or foeSkill.Inflicts then BattleSkills.AllShapes(foeSkill) else {} do
				for _, cell in BattleSkills.Cells(grid, "Enemy", unit.Y, shape, nil, unit.X) do
					table.insert(cells, { cell.X, cell.Y })
				end
			end
		end
		for _, c in cells do
			local key = c[1] .. "," .. c[2]
			-- 샌드웜 몰아치기: 겹쳐 맞는 칸은 몇 번 맞는지 적는다
			local share = plan and BattleSkills.ById(plan.SkillId)
			if share and share.Share then
				keys[key] = keys[key] or {}
				table.insert(keys[key], { Group = "Share", Color = PARTY_SHARE, Label = "나눠 맞는 칸" })
				continue
			end
			local times = if keys[key] and plan and plan.SkillId == "SandBarrage" then (keys[key][1].Times or 1) + 1 else 1
			keys[key] = { { Group = if times > 1 then "Threat" .. times else "Threat", Color = PARTY_ORANGE, Label = if times > 1 then "공격 범위 ×" .. times else "공격 범위", Times = times } }
		end
	end
	return keys
end

--[[
	파티 판 칠하기: 고른 유닛 칸(금색) · 그 유닛 스킬의 범위 미리보기(적 쪽 붉게, 맞는 적은 더 진하게 · 헛치면 '빗나감') ·
	칸 위 행동 순번 숫자 · 적이 예고한 공격 범위(주황 레이저 층) · 유닛 윤곽(고른 유닛 금색).
]]
function BattleClient:_paintPartyTiles()
	local snapshot = self.snapshot
	if not snapshot or not self.tiles or not snapshot.Party then
		return
	end
	local grid = self:_gridFromSnapshot()
	local selected = self.partySelected
	local preview = if selected and snapshot.Preview then snapshot.Preview[selected] else nil
	-- 스킬에 마우스를 올렸으면 그 스킬의 범위(고른 유닛의 유도 반영 행 기준)를 대신 보여 준다
	local hovered = self.partyHover
	local hoverId = self.partyHoverUnit or selected -- 카드 전투: 올린 카드의 유닛
	local hoverUnit = if hoverId then snapshot.Units[hoverId] else nil
	if hovered and hoverUnit and hoverUnit.X and hoverUnit.Y then
		local skill = BattleSkills.ById(hovered)
		local grow, shots = 0, nil
		for _, member in snapshot.Party.Members do
			if member.Id == hoverId then
				for _, view in member.Skills do
					if view.Id == hovered then
						grow, shots = view.Grow or 0, view.Shots
					end
				end
			end
		end
		if skill then
			local motions = {}
			local lane = hoverUnit.AimY or hoverUnit.Y
			for _, shape in BattleSkills.AllShapes(skill, shots) do
				local cells = {}
				for _, c in BattleSkills.Cells(grid, "Ally", lane, shape, grow, hoverUnit.X) do
					table.insert(cells, { Side = c.Side, X = c.X, Y = c.Y })
				end
				table.insert(motions, cells)
			end
			preview = { SkillId = hovered, Lane = lane, Motions = motions }
		end
	end

	local enemyRange: { [string]: boolean } = {}
	local allyRange: { [string]: boolean } = {}
	local firstEnemyCell: any = nil
	for _, motion in (preview and preview.Motions) or {} do
		for _, c in motion do
			if c.Side == "Enemy" then
				enemyRange[c.X .. "," .. c.Y] = true
				firstEnemyCell = firstEnemyCell or c
			else
				allyRange[c.X .. "," .. c.Y] = true
			end
		end
	end
	local occupied: { [string]: string } = {}
	local hitIds: { [string]: boolean } = {}
	for id, unit in snapshot.Units do
		if unit.Side == "Enemy" and unit.Alive and unit.X and unit.Y and unit.GridSide ~= "Ally" then
			for _, c in unit.Cells or { { unit.X, unit.Y } } do
				local key = c[1] .. "," .. c[2]
				occupied[key] = id
				if enemyRange[key] then
					hitIds[id] = true
				end
			end
		end
	end

	-- 유닛 윤곽: 아군 청백(고른 유닛은 금색, 적이 노리는 유닛은 붉게), 미리보기에 맞는 적은 붉은 윤곽(유도 대상·고르는 중이면 금색)
	local aimed = self:_aimedIds(snapshot)
	local homed: { [string]: boolean } = {}
	for _, u in snapshot.Units do
		if u.Side == "Ally" and u.HomingTarget then
			homed[u.HomingTarget] = true
		end
	end
	local picking = self.partyPicking ~= nil
	-- 적 고르기 모드에서 커서 아래 적이 차지한 칸(금색 미리 칠하기)
	local pickCells: { [string]: boolean } = {}
	local hoverEnemy = if picking and self.partyPickHover then snapshot.Units[self.partyPickHover] else nil
	if hoverEnemy and hoverEnemy.X and hoverEnemy.Y then
		for _, c in hoverEnemy.Cells or { { hoverEnemy.X, hoverEnemy.Y } } do
			pickCells[c[1] .. "," .. c[2]] = true
		end
	end
	if self.director then
		for id, unit in snapshot.Units do
			local model = self.director:Model(id)
			if not model then
				continue
			end
			local ring = model:FindFirstChild("UnitMark") :: Highlight?
			if not ring then
				local r = Instance.new("Highlight")
				r.Name = "UnitMark"
				local ally = unit.Side ~= "Enemy"
				r.FillColor = if unit.Summon then Color3.fromRGB(200, 180, 235) elseif ally then Color3.fromRGB(190, 225, 255) else Color3.fromRGB(255, 150, 140)
				r.OutlineColor = if unit.Summon then Color3.fromRGB(205, 175, 245) elseif ally then Color3.fromRGB(235, 245, 255) else Color3.fromRGB(255, 90, 80)
				r.FillTransparency = 1
				r.OutlineTransparency = 0.1
				r.DepthMode = if model:GetAttribute("Buried") then Enum.HighlightDepthMode.Occluded else Enum.HighlightDepthMode.AlwaysOnTop
				r.Parent = model
				ring = r
			end
			local unitMark = ring :: Highlight
			if unit.Side ~= "Enemy" then
				unitMark.Enabled = unit.Alive
				unitMark.OutlineColor = if aimed[id] then Color3.fromRGB(255, 90, 80) elseif id == selected then TILE_SELECT elseif unit.Summon then Color3.fromRGB(205, 175, 245) else Color3.fromRGB(235, 245, 255)
				continue
			end
			local want = unit.Alive and hitIds[id] == true and not picking
			unitMark.Enabled = unit.Alive and not want
			unitMark.OutlineColor = if homed[id] or picking then TILE_SELECT else Color3.fromRGB(255, 90, 80)
			local mark = model:FindFirstChild("TargetMark") :: Highlight?
			if want and not mark then
				local h = Instance.new("Highlight")
				h.Name = "TargetMark"
				h.FillColor = Color3.fromRGB(255, 70, 70)
				h.FillTransparency = if unit.Part then 0.9 else 0.65
				h.OutlineColor = Color3.fromRGB(255, 120, 110)
				h.OutlineTransparency = 0
				h.DepthMode = Enum.HighlightDepthMode.Occluded
				h.Parent = model
				mark = h
			end
			if mark then
				mark.Enabled = want
			end
		end
	end

	-- 행동 순번(자리를 바꾸면 바로 다시 매긴다)
	local order = if PartyHud then PartyHud.OrderOf(snapshot) else {}
	local orderAt: { [string]: number } = {}
	for n, id in order do
		local unit = snapshot.Units[id]
		if unit and unit.X and unit.Y then
			orderAt[unit.X .. "," .. unit.Y] = orderAt[unit.X .. "," .. unit.Y] or n -- 같은 유닛이 여러 번이면 첫 순번
		end
	end
	local acting = if snapshot.Party.Phase == "Prepare" then nil else self.partyActing
	local actingIndex = if acting then table.find(order, acting) else nil
	local selectedUnit = if selected then snapshot.Units[selected] else nil

	BattleStage.SetSideVisible(self.tiles, "Enemy", snapshot.Boss == nil)
	self:_syncTiles()
	local missText = nil
	if selected and preview and firstEnemyCell then
		local skill = BattleSkills.ById(preview.SkillId)
		missText = skill ~= nil and (skill.Damage or 0) > 0 and next(hitIds) == nil
	end
	-- 발걸음: 비켜설 칸 / 들고 있는 유닛이 갈 수 있는 칸
	local steps = snapshot.Party.Steps
	local pushAt = if self.partyPush then self:_pushCells() else {}
	local reach = if steps and self.partyHeld then steps.Reach[self.partyHeld] or {} else {}
	local mudAt: { [string]: number } = {}
	for _, m in snapshot.MudPools or {} do
		mudAt[m.X .. "," .. m.Y] = m.Turns
	end
	local covered: { [string]: string } = {}
	for pilgrim, id in if snapshot.Foresee then snapshot.Foresee.Covers else {} do
		local unit = snapshot.Units[pilgrim]
		if unit and unit.X and snapshot.Units[id] then
			covered[unit.X .. "," .. unit.Y] = snapshot.Units[id].Name .. " 대신 맞음"
		end
	end
	-- 적이 때리는 순서(준비 단계)
	local foeOrder: { [string]: number } = {}
	for n, id in if steps and snapshot.Party.Phase == "Prepare" then snapshot.Planned or {} else {} do
		local unit = snapshot.Units[id]
		if unit and unit.Alive and unit.X and unit.GridSide ~= "Ally" then
			foeOrder[unit.X .. "," .. unit.Y] = foeOrder[unit.X .. "," .. unit.Y] or n
		end
	end
	for y = 1, GRID_HEIGHT do
		for x = 1, GRID_WIDTH do
			local key = x .. "," .. y
			local ally = self.tiles.Ally[y][x]
			local cost = reach[key]
			local canGo = cost ~= nil and steps ~= nil and cost <= steps.Left
			BattleStage.Tag(
				ally,
				if mudAt[key] then string.format("진흙 웅덩이\n%d턴 막힘", mudAt[key]) elseif canGo and not steps.Free then "발걸음 " .. cost else covered[key],
				if mudAt[key] then Color3.fromRGB(176, 140, 92) elseif canGo then Color3.fromRGB(200, 255, 190) else Color3.fromRGB(255, 214, 130)
			)
			if mudAt[key] then
				BattleStage.PaintGone(ally)
			elseif pushAt[key] or canGo then
				BattleStage.Paint(ally, TILE_DROP, pushAt[key] ~= nil)
			elseif selectedUnit and selectedUnit.X == x and selectedUnit.Y == y then
				BattleStage.Paint(ally, TILE_SELECT, true)
			elseif allyRange[key] then
				BattleStage.Paint(ally, TILE_DROP, true)
			else
				BattleStage.Paint(ally, TILE_IDLE, false)
			end
			local n = orderAt[key]
			local id = if n then order[n] else nil
			BattleStage.OrderMark(ally, n, id ~= nil and acting == id, actingIndex ~= nil and n ~= nil and n < actingIndex or acting == "Enemy")

			local foe = self.tiles.Enemy[y][x]
			if pickCells[key] then
				BattleStage.Paint(foe, TILE_SELECT, true)
			elseif enemyRange[key] then
				BattleStage.Paint(foe, if occupied[key] and hitIds[occupied[key]] then TILE_RANGE_HIT else TILE_RANGE, true)
			else
				BattleStage.Paint(foe, if occupied[key] then TILE_OCCUPIED else TILE_IDLE, occupied[key] ~= nil)
			end
			BattleStage.Tag(foe, if missText and firstEnemyCell.X == x and firstEnemyCell.Y == y then "빗나감" else nil, Color3.fromRGB(255, 120, 110))
			BattleStage.OrderMark(foe, foeOrder[key], false, false)
		end
	end
	self:_paintForesight(snapshot)

	local threatKeys = if self.layers and self.layers.Range then self:_partyThreatKeys(snapshot, grid) else {}
	local director = self.director
	BattleStage.ThreatMarks(self.tiles, threatKeys, function(id: string): BasePart?
		local model = director and director:Model(id)
		return model and model.PrimaryPart
	end)
end

-- 다음 턴 큰 공격(옅게) · 갈라진 땅 · 밀려날 화살표
function BattleClient:_paintForesight(snapshot: any)
	local ahead: { [string]: boolean } = {}
	local text: string? = nil
	for _, unit in snapshot.Units do
		if unit.Alive and unit.Foretell then
			for _, c in unit.Foretell.Cells do
				ahead[c[1] .. "," .. c[2]] = true
			end
			local skill = BattleSkills.ById(unit.Foretell.SkillId)
			text = "다음 턴 " .. (if skill then skill.Name else "공격")
		end
	end
	BattleStage.GroupMarks(self.tiles, "Foretell", ahead, text)
	local cracks: { [string]: boolean } = {}
	for _, c in snapshot.Cracks or {} do
		cracks[c.X .. "," .. c.Y] = true
	end
	if not self:_busy() then -- 땅은 맞는 순간이 지나고 갈라진다(결과가 연출보다 먼저 보이지 않게)
		BattleStage.GroupMarks(self.tiles, "Crack", cracks)
	end
	BattleStage.ShoveMarks(self.tiles, if snapshot.Foresee then snapshot.Foresee.Shoves else {})
end

-- 서버 사건을 대기열에 넣는다: 아군 스킬(Skill) · 적 공격(EnemyAttack — 같은 적·같은 스킬 연속은 한 번 휘두르고 여럿이 맞는다) · 보스 행동(Cast)
function BattleClient:_consumePartyEvents(snapshot: any)
	self.partyQueue = self.partyQueue or {}
	local queue = self.partyQueue
	for _, ev in snapshot.Events or {} do
		if ev.Seq <= self.lastEventSeq then
			continue
		end
		self.lastEventSeq = ev.Seq
		if ev.Kind == "Skill" then
			table.insert(queue, { Kind = "Skill", Event = ev })
		elseif ev.Kind == "EnemyAttack" then
			local last = queue[#queue]
			if last and last.Kind == "Volley" and last.Actor == ev.Actor and last.SkillId == ev.SkillId and last.Events[1].Strike == ev.Strike then
				table.insert(last.Events, ev)
			else
				table.insert(queue, { Kind = "Volley", Actor = ev.Actor, SkillId = ev.SkillId, Events = { ev } })
			end
		elseif ev.Kind == "Cast" then
			table.insert(queue, { Kind = "Cast", Event = ev })
		elseif ev.Kind == "Ground" then
			table.insert(queue, { Kind = "Ground", Event = ev })
		end
	end
	if #queue > 0 then
		self.partyPlaying = true
	end
end

-- 대기열 맨 앞 행동을 튼다
function BattleClient:_playPartyItem(item: any)
	local director = self.director
	if not director then
		return
	end
	local snapshot = self.snapshot
	local function sideOf(id: string): string?
		local unit = snapshot and snapshot.Units[id]
		return unit and unit.Side
	end
	if item.Kind == "Skill" then
		local ev = item.Event
		if not director:Has(ev.Actor) then
			return
		end
		-- 맞는 모양 묶음별 대상(상대편만 반응한다. 서포트는 받는 아군에게 이펙트가 가고 반응 모션은 없다)
		local foeSide = if sideOf(ev.Actor) == "Enemy" then "Ally" else "Enemy"
		local groups: { { string } } = {}
		for _, hits in ev.Hits do
			local ids = {}
			for _, h in hits do
				if sideOf(h.Id) == foeSide and director:Has(h.Id) then
					table.insert(ids, h.Id)
				end
			end
			table.insert(groups, ids)
		end
		if #groups == 0 then
			groups = { {} }
		end
		local play = director:PlaySkill(ev.Actor, ev.SkillId, groups)
		if play then
			if sideOf(ev.Actor) == "Ally" then
				local skill = BattleSkills.ById(ev.SkillId)
				play.SkillName = if skill then skill.Name else ev.SkillId
			end
			play:SetResult(ev)
		end
		self.partyActing = ev.Actor
		for _, hits in ev.Hits do
			for _, h in hits do
				if h.Killed then
					director:Kill(h.Id)
				end
			end
		end
	elseif item.Kind == "Volley" then
		if not director:Has(item.Actor) then
			return
		end
		local victims, hits = {}, {}
		local reflect, reflectKilled = 0, false
		for _, ev in item.Events do
			local h = ev.Hits and ev.Hits[1] and ev.Hits[1][1]
			if h and director:Has(h.Id) then
				table.insert(victims, { Id = h.Id, Grade = h.Grade or ev.Grade or "Fail", Push = if ev.Push then self:_home("Ally", ev.Push.X, ev.Push.Y) else nil })
				table.insert(hits, h)
				if h.Killed then
					director:Kill(h.Id)
				end
			end
			reflect += ev.Reflect or 0
			reflectKilled = reflectKilled or ev.ReflectKilled == true
		end
		self:_fxTiles(item.Events[1].Cells and { Cells = item.Events[1].Cells })
		director:Windup(item.Actor, false)
		local play = director:PlayEnemyVolley(item.Actor, item.SkillId or "SlimeTackle", victims)
		if play then
			play:SetResult({ Hits = { hits }, Reflect = reflect, ReflectKilled = reflectKilled })
		end
		self.volleyPlay = play
		self.partyActing = "Enemy"
	elseif item.Kind == "Ground" then
		-- 갈라진 땅에 서 있던 유닛
		for _, h in item.Event.Hits do
			local model = director:Model(h.Id)
			local root = model and model.PrimaryPart
			if root then
				CombatVfx.Burst(root.Position - Vector3.new(0, 2.4, 0), { Count = 10, Colors = { Color3.fromRGB(96, 84, 74), Color3.fromRGB(255, 96, 48) }, Size = 0.5, Speed = 18, Dir = Vector3.yAxis, Spread = 40, Gravity = 70, Life = 0.6 })
				CombatVfx.Number(root.Position + Vector3.new(0, 2, 0), tostring(h.Damage), { Color = Color3.fromRGB(255, 110, 70) })
			end
		end
	elseif item.Kind == "Cast" then
		local ev = item.Event
		if director:Has(ev.Actor) then
			self:_fxTiles({ Safe = ev.Safe, Rope = ev.Rope, Strong = ev.Strong, Cells = ev.Cells })
			director:PlaySkill(ev.Actor, ev.SkillId, { {} })
			self.partyActing = "Enemy"
		end
	end
end

-- 매 프레임: 연출이 한가하면 다음 행동을 튼다. 바쁨/한가함이 바뀌면 화면(준비 판 보임·순번 밝힘)을 다시 그린다
function BattleClient:_pumpParty()
	local director, queue = self.director, self.partyQueue
	if not self.partyMode or not director or not queue then
		return
	end
	self:_hideFallenAvatar()
	-- 적 고르기 모드: 커서 아래 적을 금색으로 미리 칠한다(바뀔 때만 다시 그림)
	if self.partyPicking then
		local hoverId = self:_enemyUnderCursor()
		if hoverId ~= self.partyPickHover then
			self.partyPickHover = hoverId
			self:_paintTiles()
		end
	elseif self.partyPickHover then
		self.partyPickHover = nil
		self:_paintTiles()
	end
	-- 스탠딩을 못 만들었으면(무대 인형이 아직 없거나 복제 실패) 0.5초마다 다시 시도
	if self.partyHud and self.partyHud:NeedsStand() and os.clock() >= (self.standRetryAt or 0) then
		self.standRetryAt = os.clock() + 0.5
		self:_refreshParty()
	end
	-- 쓰러짐 연출이 끝나 배우가 치워진 유닛의 인형을 마저 치운다
	for id, doll in self.dolls or {} do
		local unit = self.snapshot and self.snapshot.Units[id]
		if unit and not unit.Alive and not director:Has(id) then
			doll:Destroy()
			self.dolls[id] = nil
		end
	end
	local nextUp = queue[1]
	local linked = nextUp ~= nil and nextUp.Kind == "Skill" and director:CanLink(nextUp.Event.Actor, nextUp.Event.SkillId)
	-- 적이 여럿이면 앞 적이 때린 순간 다음 적이 덤빈다(다섯씩 나오므로 하나씩 기다리면 늘어진다)
	local before = self.volleyPlay
	linked = linked or (nextUp ~= nil and nextUp.Kind == "Volley" and before ~= nil and not before.Done and before.HitCount > 0 and before.HitsSeen >= before.HitCount and before.Actor.Id ~= nextUp.Actor)
	if #queue > 0 and (linked or not director:IsBusy() and os.clock() >= (self.partyGapUntil or 0)) then
		self:_playPartyItem(table.remove(queue, 1))
		self.partyGapUntil = os.clock() + PARTY_GAP
		self.partyBusyShown = self:_busy()
		self:_refreshParty()
		self:_paintTiles()
		return
	end
	-- 대기열이 비고 마지막 연출까지 끝났다 → 턴 재생 끝
	if self.partyPlaying and #queue == 0 and not director:IsBusy() and os.clock() >= (self.partyGapUntil or 0) then
		self.partyPlaying = false
		if self.snapshot then
			self:_boneField(self.snapshot)
		end
	end
	local busy = self:_busy()
	if busy ~= self.partyBusyShown then
		self.partyBusyShown = busy
		self:_refreshParty()
		self:_paintTiles()
	end
end

return BattleClient
