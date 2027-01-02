--!strict
--[[
	TowerService — 탑 등반의 서버 쪽(2026-12-18 로그라이크판, 사양: 회사/탑_로그라이크_사양.md).

	규칙은 전부 `TowerRun`(순수 로직)이 정하고, 싸움은 `BattleService` 가 연다. 여기는 둘을 잇고 저장한다.

	리모트
	  클라 → TowerAction { Op, ... }
	      Hello · Start{Units} · Fight · Equip{Uid, ClassId?} · 나머지는 TowerRun.Handle(Enter·Pick·Skip·Reroll·Choose·GiveUp)
	  서버 → TowerState { Run?, Items, Highest, Classes(데려갈 수 있는 직업 Id), Ended?, Message? }
	      Run 은 저장 모양 그대로(PlayerProfile.TowerRun). 지도·값·고를 수 있는지는 화면이 같은 공용 모듈로 계산한다.

	싸우다 나가면 Phase 가 "Battle" 로 저장돼 있어, 다시 들어와 그 싸움을 처음부터 한다(등반은 안 잃는다).
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CharacterDefinitions = require(ReplicatedStorage.Shared.CharacterDefinitions)
local Gear = require(ReplicatedStorage.Shared.Gear)
local PlayerProfile = require(ReplicatedStorage.Shared.PlayerProfile)
local TowerDefinitions = require(ReplicatedStorage.Shared.TowerDefinitions)
local TowerRewardDefinitions = require(ReplicatedStorage.Shared.TowerRewardDefinitions)
local TowerRun = require(ReplicatedStorage.Shared.TowerRun)

-- 마지막 일격을 본 뒤에 보상 화면을 띄운다(BattleService 가 세계로 돌려보내는 때와 같게)
local RESULT_DELAY = 3

local TowerService = {}
TowerService.__index = TowerService

-- profileOf: 저장본(아직 못 읽었으면 nil) · save: 저장
function TowerService.new(remotes: Folder, battles: any, profileOf: (Player) -> PlayerProfile.Profile?, save: (Player) -> ())
	local self = setmetatable({ Remotes = remotes, Battles = battles, ProfileOf = profileOf, Save = save }, TowerService)
	;(remotes :: any).TowerAction.OnServerEvent:Connect(function(player: Player, request: any)
		self:Handle(player, request)
	end)
	return self
end

function TowerService:Publish(player: Player, message: string?, ended: any?)
	local profile = self.ProfileOf(player)
	if not profile or not player.Parent then
		return
	end
	local all = self.Battles:CanDebug(player)
	local classes = {}
	for _, class in CharacterDefinitions.All() do
		if all or CharacterDefinitions.IsUnlocked(class.Id, profile) then
			table.insert(classes, class.Id)
		end
	end
	self.Remotes.TowerState:FireClient(player, {
		Classes = classes,
		Run = profile.TowerRun,
		Items = PlayerProfile.ActiveSlot(profile).Items,
		Highest = profile.Account.HighestFloor,
		Ended = ended,
		Message = message,
	})
end

-- 지금 방의 싸움을 연다(들어갈 때 · 나갔다 와서 이어 할 때)
function TowerService:_fight(player: Player, profile: PlayerProfile.Profile): (boolean, string?)
	local run = profile.TowerRun
	local encounter = run and TowerRun.Encounter(run)
	if not run or not encounter then
		return false, "전투할 대상이 없습니다."
	end
	return self.Battles:StartBattle(player, TowerRun.Members(run), {
		Arena = "Sky",
		Theme = TowerDefinitions.Theme(run.Floor).Id,
		Encounter = encounter,
		Floor = run.Floor,
		OnEnd = function(outcome: string, battle: any)
			self:_fought(player, profile, outcome, battle)
		end,
	})
end

function TowerService:_fought(player: Player, profile: PlayerProfile.Profile, outcome: string, battle: any)
	local run = profile.TowerRun
	if not run then
		return
	end
	local floor, ended = run.Floor, nil
	if outcome == "Victory" then
		local health: { [string]: number } = {}
		for _, unit in battle.Units do
			if unit.Side == "Ally" and unit.ClassId and not unit.Summon then
				health[unit.ClassId] = if unit.Alive then unit.Health / math.max(1, unit.MaxHealth) else 0
			end
		end
		TowerRun.Won(profile, health)
	else
		TowerRun.Lost(profile)
		ended = { Cleared = false, Floor = floor }
	end
	self.Save(player)
	task.delay(RESULT_DELAY, function()
		self:Publish(player, nil, ended)
	end)
end

function TowerService:Handle(player: Player, request: any)
	local profile = self.ProfileOf(player)
	if not profile or type(request) ~= "table" then
		return
	end
	local session = self.Battles.Sessions[player]
	local fighting = session ~= nil and session.Battle ~= nil
	local op = request.Op
	if op == "Hello" then
		self:Publish(player)
		return
	elseif fighting then
		self:Publish(player, "전투중입니다.")
		return
	end
	local before = profile.TowerRun
	local ok, why = false, nil :: string?
	if op == "Start" then
		local units = if type(request.Units) == "table" then request.Units else {}
		for _, unit in units do
			if type(unit) ~= "table" or type(unit.ClassId) ~= "string" or type(unit.X) ~= "number" or type(unit.Y) ~= "number" then
				return
			end
		end
		ok, why = TowerRun.Start(profile, units, Random.new():NextInteger(1, 1e6), self.Battles:CanDebug(player), request.Odds)
	elseif op == "Fight" then
		ok, why = self:_fight(player, profile)
		self:Publish(player, why)
		return
	elseif op == "Equip" then
		ok, why = Gear.Equip(
			PlayerProfile.ActiveSlot(profile).Items,
			tonumber(request.Uid) or 0,
			if type(request.ClassId) == "string" then request.ClassId else nil
		)
	else
		ok, why = TowerRun.Handle(profile, request)
	end
	local run = profile.TowerRun
	if ok and op ~= "Equip" and run and run.Phase == "Battle" then
		-- 자리가 없으면(하늘 전장이 다 참) 까닭을 알리고 "이어서 싸우기"를 남긴다
		_, why = self:_fight(player, profile)
	end
	if ok then
		self.Save(player)
		if op == "Equip" then
			self.Battles:_publish(player) -- 장비가 바뀌면 필드 화면의 체력도
		end
	end
	-- 전리품까지 다 고르면 등반이 사라진다 = 클리어
	local ended = nil
	if before and not run then
		ended = { Cleared = op ~= "GiveUp", Floor = if op == "GiveUp" then before.Floor else TowerRewardDefinitions.MAX_FLOOR, Loot = before.Loot }
	end
	self:Publish(player, why, ended)
end

return TowerService
