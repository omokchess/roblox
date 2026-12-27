--!strict
--[[
	CombatDirector — 전투 **연출 지휘**. (2026-09-28)

	누가 어디 서 있고(배우), 지금 무슨 모션을 하며, 모션의 사건(Hit·Dash·Fx …)이 오면 무엇을
	보여 줄지를 여기서 정한다. 판정은 하지 않는다 — 피해 숫자·죽음은 서버 결과를 받아 보여 준다.

	배우(actor)
	  Humanoid  아바타(R6). CombatRig + CombatWeapons. 자리 = HumanoidRootPart
	  Slime     Slime 모델. 자리 = 바닥 가운데 Pivot
	  Boss      보스 부위(DebugBoss). 자리 = 다면체 가운데(공중). 코어는 차지한 칸들 가운데 위 DebugBoss.Lift,
	            위성(머리·삭제·패치)은 코어 둘레를 함께 돈다(뒤로도 — 멈추지 않고 움직이며 쏜다, 빠르기·방향·궤도면이 불규칙,
	            DebugBoss.Orbit·OrbitRate). 칸 자리는 TileHome 에 둔다
	자리는 연출이 매 프레임 쓴다: 돌진(Dash) 중이면 그 길을, 들려 있으면 커서를, 아니면 집(Home)으로 미끄러진다.

	시간: 매 프레임 dt 를 받아 모든 재생기·이펙트에 나눠 준다. Stop 사건(타격 정지) 동안은 0 을 준다 —
	그래서 모션·돌진·이펙트가 함께 멈췄다 다시 간다.

	사건(모션 Events 의 k)
	  Hit    { i = 몇 번째 타격, fx = 이펙트 이름 }  대상 반응·번쩍·피해 숫자
	  Dash   { to = "Target"|"Home"|"Far"|"Ahead"(지금 자리에서 앞으로 dist), straight = Far 를 제 줄 따라 곧게,
	           frac = Far 까지 남은 길의 이만큼만(연속 블링크), gap = 대상 앞 거리(음수 = 뚫고 지나감), past = Far 일 때 적 진영 끝 너머 거리, d = 걸리는 초,
	           n = 몇 번째 대상(대상 수로 감음), side = 진행 방향 오른쪽으로 비켜 감, bend = 길을 옆으로 휘는 높이,
	           face = "move" 면 가는 쪽을 보고 선다 }
	  Fx     { n = 이펙트 이름 }                     Fx/<직업>.luau 의 함수
	  Trail  { on = true/false, slot = "W"|"O"|nil } 무기 궤적
	  Shake  { a = 세기, d = 초 }
	  Stop   { d = 초 }                              타격 정지
	  Orbs   { mode = "Orbit"|"Gather"|"Shield"|"Spread"|"Crown"|"Sky", at = "Target"|"Enemies" }
	  Hide   { slot = "W", on = true/false }         손에 든 것 숨기기(던진 병)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.Shared.Combat
local CombatMotions = require(Shared.CombatMotions)
local SlimeMotions = require(Shared.Motions.Slime)
local DebugMotions = require(Shared.Motions.Debug)

local EnemyDefinitions = require(game:GetService("ReplicatedStorage").Shared.EnemyDefinitions)
local CombatRig = require(script.Parent.CombatRig)
local CombatAnimator = require(script.Parent.CombatAnimator)
local CombatWeapons = require(script.Parent.CombatWeapons)
local CombatVfx = require(script.Parent.CombatVfx)
local Mob = require(script.Parent.Mob)
local DebugBoss = require(script.Parent.DebugBoss)
local Callisto = require(script.Parent.Callisto)
local Alcor = require(script.Parent.Alcor)
local CallistoMotions = require(Shared.Motions.Callisto)
local FxCommon = require(script.Parent.Fx.Common)

local FX: { [string]: { [string]: any } } = {}
for _, m in script.Parent.Fx:GetChildren() do
	if m:IsA("ModuleScript") and m.Name ~= "Common" then
		FX[m.Name] = require(m) :: any
	end
end

local CombatDirector = {}
CombatDirector.__index = CombatDirector

type Actor = {
	Id: string,
	Kind: "Humanoid" | "Slime" | "Boss",
	-- 슬라임·보스 부위의 모션 묶음(Idle·Windup·Hit·Death·Skills). 사람은 CombatMotions 에서 찾는다
	Motions: any?,
	Model: Model,
	Rig: any,
	Animator: any,
	Weapons: any?,
	ClassId: string,
	WeaponType: string?,
	-- 결투사 방어 태세: 대기 자세를 GuardIdle 로(없으면 Idle)
	Guard: boolean?,
	Home: CFrame,
	Pos: CFrame,
	Chest: number,
	Ground: number,
	Dash: any?,
	-- 대상 앞으로 돌진해 간 자리: 그 모션이 끝나거나 Home 돌진이 올 때까지 여기 머문다(2026-10-02 고침 —
	-- 전엔 돌진이 끝나자마자 집으로 미끄러져 모션 도중에 칸으로 돌아왔다)
	Away: { Cf: CFrame, Play: any }?,
	Held: boolean,
	HeldAt: Vector3?,
	PendingDeath: boolean,
	Dying: boolean,
	Idle: any,
	-- 대기 버릇 모션들(없으면 nil)과 다음 버릇까지 남은 초
	Fidgets: { any }?,
	FidgetIn: number?,
	-- 보스 부위: 부위 이름, 칸 자리(서버 칸들 가운데 바닥), 돌진해 오는 쪽이 멈출 몸 반지름
	BossKey: string?,
	TileHome: CFrame?,
	Reach: number?,
	-- 적 쪽 사람 모양(칼리스토): Humanoid 로 움직이되 적으로 센다(모델은 연출이 만들었으니 치울 때 지운다)
	Foe: boolean?,
	-- 그린 얼굴의 표정 조종기(칼리스토 — Combat/Callisto.FaceOf). 공격·반응·쓰러짐마다 표정을 바꾼다
	Face: any?,
}

-- 칼리스토 스킬마다 짓는 표정(없으면 Attack): 카메라는 한 눈을 감고 겨눔(Aim), 별을 부르면 Cast
local SKILL_MOOD: { [string]: string } = {
	CallistoPhoto = "Aim",
	CallistoSymberasma = "Aim",
	CallistoArktos = "Aim",
	CallistoAlcor = "Cast",
	CallistoArtificial = "Cast",
	CallistoShower = "Cast",
	CallistoSubmerge = "Cast",
	CallistoResonance = "Cast",
	CallistoIntro = "Observe",
	CallistoPageShift = "Cast",
	CallistoPhase2 = "Resolve",
	CallistoPhase3 = "Sorrow",
}

-- 관전용 연출기(Quiet)는 화면을 흔들지 않고, 치울 때 남(내 전투)의 효과까지 지우지 않는다
local QuietVfx = setmetatable({ Shake = function() end }, { __index = CombatVfx })

function CombatDirector.new(opts: { Quiet: boolean? }?)
	local self = setmetatable({}, CombatDirector)
	self.Quiet = opts ~= nil and opts.Quiet == true
	self.Actors = {} :: { [string]: Actor }
	self.Plays = {} :: { any }
	self.StopLeft = 0
	-- 안전장치로 강제로 끝낸 재생 수(0 이어야 정상 — 점검 도구가 본다)
	self.ForcedDone = 0
	self.CameraBase = nil :: CFrame?
	-- 적 진영 맨 뒷줄 가운데(BattleClient 가 칸을 놓고 정한다). 없으면 가장 먼 배우로 어림한다(돌진 to = "Far")
	self.FarEnd = nil :: Vector3?
	-- 적 진영 칸 부품들(BattleClient). 필드 전체를 덮는 이펙트가 칸 경계를 안다(청의 검사 공간의 이해 격자). 없으면 nil
	self.EnemyTiles = nil :: { BasePart }?
	-- 아군 진영 칸 부품들(BattleClient). 칼리스토가 아군 칸 전부를 덮는 기술이 쓴다
	self.AllyTiles = nil :: { BasePart }?
	-- 2026-11-06 칼리스토 개선안: 지금 재생하는 적 공격의 예고 칸(plan.Cells)·케노스 빛 칸(plan.Safe)의 타일. BattleClient 가 공격 직전에 정한다
	self.ThreatTiles = nil :: { BasePart }?
	self.SafeTiles = nil :: { BasePart }?
	self.RopeTiles = nil :: { BasePart }?
	self.Strong = false
	-- 피해 숫자를 띄울 때마다 부른다(id, 피해). BattleClient 가 체력바를 그 순간 깎는다
	self.OnDamage = nil :: ((string, number) -> ())?
	self.ShieldOf = nil :: ((string) -> number)? -- 그 적의 보이는 보호막(남아 있으면 피해 숫자가 파랗다)
	-- 보스 위성 셋이 함께 도는 바퀴의 각(라디안, _bossHomes)
	self.BossOrbit = 0
	-- 컷신 카메라(ctx.Shot — 스킬 연출이 잠시 카메라를 가져간다). { Fn, T, D, Actor, Release? }
	self.Shot = nil :: any
	-- PreSimulation: 애니메이션 단계(Animator 가 관절 Transform 을 다시 쓴다) 다음, 물리 단계 전.
	-- RenderStepped 에서 넣으면 Animator 가 덮어써 몸이 차렷 그대로 보였다.
	self.Connection = RunService.PreSimulation:Connect(function(dt)
		self:_step(dt)
	end)
	return self
end

--=== 배우 ===--

local function flat(v: Vector3): Vector3
	local f = Vector3.new(v.X, 0, v.Z)
	return if f.Magnitude > 1e-3 then f.Unit else Vector3.new(0, 0, -1)
end

-- 사람 배우의 대기 자세. 방어 태세면 GuardIdle(그 직업에 있을 때만), 아니면 Idle
local function idleFor(a: Actor): any
	local guard = if a.Guard then CombatMotions.Get(a.ClassId, "GuardIdle", a.WeaponType) else nil
	return guard or CombatMotions.Get(a.ClassId, "Idle", a.WeaponType)
end

function CombatDirector:AddHumanoid(id: string, character: Model, classId: string, home: CFrame, weaponId: string?)
	self:Remove(id)
	local root = character:FindFirstChild("HumanoidRootPart") :: BasePart
	local rig = CombatRig.new(character)
	rig:Take()
	local weapons = CombatWeapons.Attach(character, rig, weaponId, classId)
	local animator = CombatAnimator.new(rig)
	local idle = CombatMotions.Get(classId, "Idle", weapons.Type)
	animator:SetBase(idle)
	local actor: Actor = {
		Id = id,
		Kind = "Humanoid",
		Model = character,
		Rig = rig,
		Animator = animator,
		Weapons = weapons,
		ClassId = classId,
		WeaponType = weapons.Type,
		Home = home,
		Pos = if root then root.CFrame else home,
		Chest = 0.6,
		Ground = -3,
		Dash = nil,
		Held = false,
		HeldAt = nil,
		PendingDeath = false,
		Dying = false,
		Idle = idle,
		Fidgets = CombatMotions.Get(classId, "Fidgets", weapons.Type),
	}
	self.Actors[id] = actor
	return actor
end

function CombatDirector:AddSlime(id: string, parent: Instance, home: CFrame, def: any?)
	self:Remove(id)
	local model, rig, motions = Mob.Body("Slime_" .. id, def)
	model:PivotTo(home)
	model.Parent = parent
	rig.Pivot = home
	local mob = motions ~= SlimeMotions
	local animator = CombatAnimator.new(rig)
	animator:SetBase(motions.Idle)
	-- 여러 마리가 똑같이 튀지 않게 대기 시작점을 흩는다
	animator.baseT = math.random() * 1.7
	local actor: Actor = {
		Id = id,
		Kind = "Slime",
		Model = model,
		Rig = rig,
		Animator = animator,
		Weapons = nil,
		ClassId = if mob then "Mob" else "Slime",
		WeaponType = nil,
		Home = home,
		Pos = home,
		Chest = if mob then (model:GetAttribute("LabelY") :: number - 1) / 2 else 1.4 * (def and def.Scale or 1),
		Ground = 0,
		Dash = nil,
		Held = false,
		HeldAt = nil,
		PendingDeath = false,
		Dying = false,
		Idle = motions.Idle,
		Motions = motions,
	}
	self.Actors[id] = actor
	return actor
end

-- 보스 부위(디버그). key = 부위 이름(Head·DeleteArm·PatchArm·Core). 이펙트는 Fx/Debug.
-- home = 칸 자리(바닥). 몸은 공중에 뜬다 — 처음 자리는 칸 위, 다음 프레임부터 _bossHome 이 정한다
function CombatDirector:AddBossPart(id: string, key: string, parent: Instance, home: CFrame)
	self:Remove(id)
	local lifted = home + Vector3.new(0, DebugBoss.Lift, 0)
	local rig = DebugBoss.new(key, lifted)
	rig.Model.Parent = parent
	local motions = (DebugMotions :: any)[key] or DebugMotions.Core
	local animator = CombatAnimator.new(rig)
	animator:SetBase(motions.Idle)
	animator.baseT = math.random() * 1.5
	local actor: Actor = {
		Id = id,
		Kind = "Boss",
		Model = rig.Model,
		Rig = rig,
		Animator = animator,
		Weapons = nil,
		ClassId = "Debug",
		WeaponType = nil,
		Home = lifted,
		Pos = lifted,
		Chest = 0,
		Ground = -DebugBoss.Lift - 0.4,
		Dash = nil,
		Held = false,
		HeldAt = nil,
		PendingDeath = false,
		Dying = false,
		Idle = motions.Idle,
		Motions = motions,
		BossKey = key,
		TileHome = home,
		Reach = (DebugBoss.Radius[key] or 2) * 0.9,
	}
	self.Actors[id] = actor
	return actor
end

-- 보스 부위의 공중 자리(매 프레임): 코어는 칸 위 Lift, 위성은 코어 둘레 궤도(코어 뒤로도 돈다).
-- 2026-10-03 사용자: "공전이 끊겨 보이지 않게, 불규칙한 방향으로" — 셋이 한 바퀴(BossOrbit)를 함께 돌되(따로 돌면 부딪친다)
-- 빠르기·방향은 잡음으로 매끈하게 바뀌고, 공격 중에도 멈추지 않는다. 자리 흔들림은 DebugBoss.Orbit 이 더한다
--[[
	2026-10-04 사용자: "플레이어 턴이 왔을 땐 서브코어들이 빠르게 한바퀴 돌고 위치를 고정하고, 그 고정된 위치를 보고
	플레이어가 어떻게 때릴 수 있는지 판단하게. 디버그 턴이 왔을 땐 다시 천천히 돌고."
	SetBossLock(true): 빠른 한 바퀴(LOCK_SPIN 초) → 제 칸(서버가 정한 부위 칸 = 맞힐 수 있는 라인) 위로 LOCK_SETTLE 초 동안 내려앉아 멈춘다.
	SetBossLock(false): 멈춘 자리에서 궤도로 UNLOCK 초 동안 돌아가 공전을 이어 가고, 빠르기는 SLOW 배.
]]
local LOCK_SPIN, LOCK_SETTLE, UNLOCK, SLOW = 1.0, 0.6, 0.9, 0.5
function CombatDirector:SetBossLock(locked: boolean)
	if self.BossLock == locked then
		return
	end
	self.BossLock = locked
	self.BossLockAt = os.clock()
	self.BossSpinFrom = self.BossOrbit or 0
end

local function ease(k: number): number
	k = math.clamp(k, 0, 1)
	return k * k * (3 - 2 * k)
end

function CombatDirector:_bossHomes(dt: number)
	local core: Actor? = nil
	for _, a in self.Actors do
		if a.BossKey == "Core" then
			core = a
		end
	end
	local now = os.clock()
	local since = now - (self.BossLockAt or -100)
	-- 잠금 쪽 섞임(0 = 궤도, 1 = 제 칸 위에 고정)
	local lockMix = 0
	if self.BossLock then
		if since < LOCK_SPIN then
			-- 빠른 한 바퀴(부드럽게 가속·감속)
			self.BossOrbit = (self.BossSpinFrom or 0) + 2 * math.pi * ease(since / LOCK_SPIN)
		else
			lockMix = ease((since - LOCK_SPIN) / LOCK_SETTLE)
		end
	else
		self.BossOrbit = (self.BossOrbit or 0) + DebugBoss.OrbitRate(now) * SLOW * dt
		lockMix = 1 - ease(since / UNLOCK)
		if self.BossLockAt == nil then
			lockMix = 0
		end
	end
	for _, a in self.Actors do
		local key, tile = a.BossKey, a.TileHome
		if not key or not tile or a.Dying then
			continue
		end
		local ground = tile.Y - 0.4
		if key == "Core" then
			a.Home = tile + Vector3.new(0, DebugBoss.Lift, 0)
		elseif core and core.TileHome then
			local theta = (DebugBoss.OrbitPhase[key] or 0) + self.BossOrbit
			local center = core.TileHome + Vector3.new(0, DebugBoss.Lift, 0)
			local orbit = CFrame.new(center * DebugBoss.Orbit(theta, now, key)) * center.Rotation
			if lockMix > 0 then
				-- 제 칸 위(맞힐 수 있는 라인)에 고정 — 코어와 같은 높이
				local fixed = tile + Vector3.new(0, DebugBoss.Lift, 0)
				a.Home = orbit:Lerp(fixed, lockMix)
			else
				a.Home = orbit
			end
			ground = core.TileHome.Y - 0.4
		else
			a.Home = tile + Vector3.new(0, 7, 0)
		end
		a.Ground = ground - a.Pos.Y
	end
end

--[[
	히든 보스 칼리스토(2026-10-31): 블록으로 지은 R6 몸(Combat/Callisto) + 의체 무기(CallistoArms) + 모션 Motions/Callisto.
	사람 배우(Humanoid)와 같이 움직이고(관절 모션·돌진·무기), Foe 라 적으로 센다. home = 서 있을 자리(HumanoidRootPart — 바닥 위 3.4)
]]
function CombatDirector:AddCallisto(id: string, parent: Instance, home: CFrame)
	self:Remove(id)
	local model = Callisto.Build("Callisto_" .. id)
	model:PivotTo(home)
	model.Parent = parent
	local actor = self:AddHumanoid(id, model, "Callisto", home, "CallistoArms")
	Callisto.Blade(model, false) -- 의수 칼날은 넣어 둔 채로 시작(등장 컷신이 시험하고, 기술을 쓸 때만 나온다)
	actor.Foe = true
	actor.Pos = home
	actor.Face = Callisto.FaceOf(model)
	return actor
end

-- 칼리스토 2페이즈 소환체 알코르: 떠 있는 작은 별(Combat/Alcor). 슬라임과 같은 틀(고정 부품 · Pivot), 모션 Motions/Callisto.Alcor
function CombatDirector:AddAlcor(id: string, parent: Instance, home: CFrame)
	self:Remove(id)
	local model = Alcor.Build("Alcor_" .. id)
	model:PivotTo(home)
	model.Parent = parent
	local rig = Alcor.new(model)
	local motions = CallistoMotions.Alcor
	local animator = CombatAnimator.new(rig)
	animator:SetBase(motions.Idle)
	local actor: Actor = {
		Id = id,
		Kind = "Slime",
		Model = model,
		Rig = rig,
		Animator = animator,
		Weapons = nil,
		ClassId = "Alcor",
		WeaponType = nil,
		Home = home,
		Pos = home,
		Chest = 2.6,
		Ground = 0,
		Dash = nil,
		Held = false,
		HeldAt = nil,
		PendingDeath = false,
		Dying = false,
		Idle = motions.Idle,
		Motions = motions,
	}
	self.Actors[id] = actor
	return actor
end

--[[
	사람 배우의 무기를 바꿔 든다(칼리스토 2페이즈: 의체 칼날 → 북두칠성 망치). 대기 자세도 새 무기 종류(CombatMotions.ByType)로.
	quiet: 번쩍임 없이, 연출 중이어도 바탕 자세까지 바꾼다(전쟁광 질서 ↔ 폭동 — 모션이 칼을 바꿔 쥐는 순간 Weapon 사건이 부른다)
]]
function CombatDirector:SwapWeapon(id: string, weaponId: string, quiet: boolean?)
	local a = self.Actors[id]
	if not a or a.Kind ~= "Humanoid" or (a.Weapons and a.Weapons.Def.Id == weaponId) then
		return
	end
	if a.Weapons then
		a.Weapons:Destroy()
	end
	a.Weapons = CombatWeapons.Attach(a.Model, a.Rig, weaponId, a.ClassId)
	a.WeaponType = a.Weapons.Type
	a.Idle = idleFor(a)
	a.Fidgets = CombatMotions.Get(a.ClassId, "Fidgets", a.WeaponType)
	if quiet then
		if not a.HoldId then
			a.Animator:SetBase(if a.Held then self:_motion(a, "Held") else a.Idle)
		end
		return
	end
	if not a.Animator:IsBusy() then
		a.Animator:SetBase(a.Idle)
	end
	CombatVfx.Flash(a.Pos.Position, { Color = Color3.fromRGB(150, 200, 255), Size = 7, Life = 0.4, Brightness = 5 })
end

--[[
	결투사 태세에 맞춰 대기 자세를 바꾼다(방어 태세 = GuardIdle, 공격 태세 = Idle). 연출 중이어도 바탕 자세만 바뀌어 끝난 뒤 이어진다.
	루프 모션을 붙들고 있는 중(Hold)이면 건드리지 않는다.
]]
function CombatDirector:SetGuard(id: string, on: boolean)
	local a = self.Actors[id]
	if not a or a.Kind ~= "Humanoid" or (a.Guard == true) == on then
		return
	end
	a.Guard = on
	a.Idle = idleFor(a)
	if not a.HoldId then
		a.Animator:SetBase(a.Idle)
	end
end

-- 적 하나: 보스 부위면 부위 몸, 사람 모양 적·소환체(defId)면 그 몸, 아니면 슬라임
function CombatDirector:AddEnemy(id: string, part: string?, parent: Instance, home: CFrame, defId: string?)
	if part then
		return self:AddBossPart(id, part, parent, home)
	elseif defId == "Callisto" then
		return self:AddCallisto(id, parent, home)
	elseif defId == "Alcor" then
		return self:AddAlcor(id, parent, home)
	end
	return self:AddSlime(id, parent, home, EnemyDefinitions.Get(defId or "Slime"))
end

function CombatDirector:Has(id: string): boolean
	return self.Actors[id] ~= nil
end

function CombatDirector:Model(id: string): Model?
	local a = self.Actors[id]
	return a and a.Model
end

function CombatDirector:SetHome(id: string, home: CFrame, instant: boolean?)
	local a = self.Actors[id]
	if not a then
		return
	end
	-- 보스 부위는 칸 자리만 기억하고 공중 자리는 _bossHomes 가 정한다
	if a.Kind == "Boss" then
		a.TileHome = home
		return
	end
	local moved = (a.Home.Position - home.Position).Magnitude
	a.Home = home
	if instant then
		a.Pos = home
		a.Away = nil
	elseif a.Foe and moved > 1 and not a.Dash and not a.Dying and not a.Animator:IsBusy() then
		-- 칼리스토: 칸을 옮길 땐 낮게 미끄러지듯 한달음(사람 모양이라 통 튀지 않는다)
		a.Dash = { From = a.Pos, To = home, T = 0, D = 0.32, Ease = "sineInOut", Arc = 0.4 }
	elseif a.Kind == "Slime" and moved > 1 and not a.Dash and not a.Dying then
		-- 슬라임은 미끄러지지 않고 통 튀어서, 몹은 제 걸음(Motions.Move, Arc = 뜨는 높이)으로 옮긴다
		local move = a.Motions and a.Motions.Move
		a.Dash = { From = a.Pos, To = home, T = 0, D = if move then move.Duration else 0.35, Ease = "sineInOut", Arc = if move then move.Arc or 0 else 1.8 }
		if not a.Animator:IsBusy() then
			a.Animator:Play(move or SlimeMotions.Hit, {
				Speed = if move then 1 else 1.4,
				OnEvent = function(ev)
					if move and ev.k == "Fx" then
						self:_fx(a, ev.n, self:_ctx(a), ev, nil)
					end
				end,
			})
		end
	end
end

function CombatDirector:Remove(id: string)
	local a = self.Actors[id]
	if not a then
		return
	end
	self.Actors[id] = nil
	-- 관절을 먼저 되돌리고 무기를 치운다(무기 모터가 먼저 사라지면 되돌리다 오류)
	if a.Kind == "Humanoid" then
		a.Rig:Release()
	end
	if a.Weapons then
		a.Weapons:Destroy()
	end
	if a.Kind ~= "Humanoid" or a.Foe then
		a.Model:Destroy()
	end
end

function CombatDirector:Destroy()
	for id in self.Actors do
		self:Remove(id)
	end
	self.Connection:Disconnect()
	if not self.Quiet then
		CombatVfx.Clear()
	end
end

function CombatDirector:SetCamera(cf: CFrame)
	self.CameraBase = cf
end

--=== 모션 고르기 ===--

function CombatDirector:_motion(a: Actor, name: string): any
	if a.Kind ~= "Humanoid" then
		return (a.Motions or SlimeMotions)[name]
	end
	return CombatMotions.Get(a.ClassId, name, a.WeaponType)
end

function CombatDirector:_skillMotion(a: Actor, skillId: string): any
	if a.Kind ~= "Humanoid" then
		local skills = (a.Motions or SlimeMotions).Skills
		return skills[skillId] or SlimeMotions.Skills[skillId] or select(2, next(skills))
	end
	return CombatMotions.Skill(a.ClassId, skillId, a.WeaponType)
end

--=== 이펙트 ===--

-- 적 진영 가운데(살아 있는 적들의 평균, 없으면 앞 12칸). 진형 전체를 덮는 스킬 연출이 쓴다
function CombatDirector:_enemyCenter(a: Actor): Vector3
	local sum, n = Vector3.zero, 0
	for _, o in self.Actors do
		if (o.Kind ~= "Humanoid" or o.Foe) and not o.Dying then
			sum += o.Home.Position
			n += 1
		end
	end
	if n == 0 then
		return a.Pos.Position + flat(a.Home.LookVector) * 12
	end
	return sum / n
end

function CombatDirector:_targetPoint(id: string): Vector3?
	local t = self.Actors[id]
	if not t then
		return nil
	end
	return t.Pos.Position + Vector3.new(0, t.Chest, 0)
end

-- stage: 단계 스킬의 단계(1 = 기본). 2단계부터 이펙트를 단계마다 35%씩 키우고 Fx 가 ctx.Stage 로 연출을 고른다
local CAMERA_FIXED = true -- 전투 카메라 고정(컷신 카메라 끔). 모션에 Cutscene = true 가 적힌 것만 예외(2026-12-24 난무)
local STAGE_GROW = 0.35
function CombatDirector:_ctx(a: Actor, targets: { string }?, stage: number?, cutscene: boolean?)
	local points = {}
	for _, id in targets or {} do
		local p = self:_targetPoint(id)
		if p then
			table.insert(points, p)
		end
	end
	local forward = flat(a.Home.LookVector)
	local weapons = a.Weapons
	local st = math.max(1, stage or 1)
	local ctx = {
		Vfx = FxCommon.ScaledVfx(if self.Quiet then QuietVfx else CombatVfx, 1 + STAGE_GROW * (st - 1)),
		Stage = st,
		Actor = a,
		Root = a.Pos,
		Forward = forward,
		Weapons = weapons,
		Ground = a.Pos.Y + a.Ground,
		Targets = points,
		Target = points[1] or (a.Pos.Position + forward * 6),
	}
	function ctx.Tip(slot: string?): Vector3?
		return if weapons then weapons:Socket(slot or "W", "Tip") else nil
	end
	function ctx.Base(slot: string?): Vector3?
		return if weapons then weapons:Socket(slot or "W", "Base") else nil
	end
	function ctx.Hand(side: string?): Vector3
		local arm = a.Model:FindFirstChild(if side == "L" then "Left Arm" else "Right Arm") :: BasePart?
		return if arm then (arm.CFrame * CFrame.new(0, -1, 0)).Position else a.Pos.Position
	end
	-- 떠 있는 별 i 의 자리(조율자 — STAR_SOURCES 순서). 없으면 머리 위
	function ctx.Star(i: number): Vector3
		return (weapons and weapons:OrbPosition(i)) or (a.Pos.Position + Vector3.new(0, 3.6, 0))
	end
	ctx.EnemyCenter = self:_enemyCenter(a)
	-- 시전자 편의 살아 있는 배우들(서포트 이펙트를 받는 아군에게만 — 2026-11-07 사용자: "서포트 받는 아군한테만 나오게")
	local foe = a.Kind ~= "Humanoid" or a.Foe == true
	local allies = {}
	for _, o in self.Actors do
		if not o.Dying and (o.Kind ~= "Humanoid" or o.Foe == true) == foe then
			table.insert(allies, o)
		end
	end
	ctx.Allies = allies
	ctx.EnemyTiles = self.EnemyTiles
	ctx.AllyTiles = self.AllyTiles
	ctx.ThreatTiles = self.ThreatTiles
	ctx.SafeTiles = self.SafeTiles
	ctx.RopeTiles = self.RopeTiles
	ctx.Strong = self.Strong
	-- 관전 화면(남의 전투) — 화면 색·소리·카메라 같은 내 화면 효과는 하지 않는다
	ctx.Quiet = self.Quiet
	-- 컷신 카메라: fn(진행도 0~1, 지난 초) → 카메라 CFrame. fn 없이 부르면 전투 카메라로 돌려준다(모션이 끝나도 돌려준다)
	local director = self
	function ctx.Shot(d: number?, fn: ((number, number) -> CFrame)?)
		-- 2026-11-28 사용자: 전투 카메라는 고정 — 컷신 카메라를 끈다(연출 코드는 그대로 부르되 아무 일도 안 일어남). Cutscene 이 적힌 모션만 듣는다
		if director.Quiet or (CAMERA_FIXED and not cutscene) then
			return
		end
		if fn then
			director.Shot = { Fn = fn, T = 0, D = math.max(0.01, d or 1), Actor = a }
		elseif director.Shot then
			director.Shot.Release = director.Shot.Release or 0
		end
	end
	function ctx.Sound(id: number, volume: number?, speed: number?)
		if not director.Quiet then
			FxCommon.Sound(id, volume, speed)
		end
	end
	return ctx
end

function CombatDirector:_fx(a: Actor, name: string?, ctx: any, ev: any, at: Vector3?): boolean
	if not name then
		return false
	end
	local set = FX[a.ClassId]
	local fn = set and set[name]
	if fn then
		local ok, err = pcall(fn, ctx, ev, at)
		if not ok then
			warn("[CombatDirector] 이펙트 오류", a.ClassId, name, err)
		end
		return true
	end
	return false
end

--=== 재생 ===--

-- 스튜디오 점검용 느린 재생 배율(workspace 속성 CombatTimeScale, 0~1). 없으면 1
local function slowScale(): number
	local scale = workspace:GetAttribute("CombatTimeScale")
	return if type(scale) == "number" and scale > 0 then math.min(scale, 1) else 1
end

--[[
	한 배우의 동작 하나를 재생한다. targetsByHit[i] = i번째 Hit 사건이 맞히는 배우 Id 목록.
	돌려주는 play 로 서버 결과를 나중에 붙인다: play:SetResult({ Hits = { { {Id=, Damage=, Killed=} … } … } })
	onHit(i, targets) 는 Hit 사건마다 불린다(대상 반응을 부른 쪽이 정하고 싶을 때).
]]
function CombatDirector:_play(a: Actor, motion: any, targetsByHit: { { string } }?, opts: any?)
	local o = opts or {}
	local play = {
		Actor = a,
		Targets = targetsByHit or {},
		Result = nil :: any,
		Shown = {} :: { [string]: boolean },
		HitsSeen = 0,
		HitCount = 0,
		Done = false,
		OnHit = o.OnHit,
		OnDone = o.OnDone,
		NumberStyle = o.NumberStyle,
		Stage = o.Stage or 1,
		Cutscene = motion.Cutscene == true,
		-- 안전장치: 모션 길이 + 2초가 지나도 안 끝나면 끝난 것으로 본다(연출이 멈춰 턴이 막히지 않게). 느린 재생이면 그만큼 늘린다
		Deadline = os.clock() + ((motion.Duration or 1) + 2) / slowScale(),
	}
	for _, ev in motion.Events or {} do
		-- st = 그 단계부터만 나오는 사건(2026-12-22 특이점 2·3타)
		if ev.k == "Hit" and (ev.st or 1) <= play.Stage then
			play.HitCount += 1
		end
	end
	local director = self
	function play.SetResult(_, result: any)
		play.Result = result
		director:_showNumbers(play)
		-- 받아넘기기로 되돌린 피해: 공격한 쪽 머리 위에 청록 숫자
		if result and (result.Reflect or 0) > 0 then
			local p = director:_targetPoint(a.Id)
			if p then
				CombatVfx.Number(p + Vector3.new(0, 1.6, 0), tostring(result.Reflect), { Color = Color3.fromRGB(120, 230, 255) })
			end
			if result.ReflectKilled then
				director:Kill(a.Id)
			end
		end
	end
	-- 내려놓임처럼 끊어도 되는 연출(Soft)은 같은 배우의 새 연출이 오면 바로 끝낸다(2026-12-22 사용자: 내려놓고 턴을 열면 스킬 모션으로)
	for _, other in self.Plays do
		if other.Soft and other.Actor == a then
			other.Done = true
		end
	end
	table.insert(self.Plays, play)
	if a.Weapons then
		a.Weapons:Stow()
	end
	a.Animator:Play(motion, {
		OnEvent = function(ev)
			self:_event(play, ev)
		end,
		OnDone = function()
			play.Done = true
			if play.OnDone then
				play.OnDone()
			end
		end,
	})
	return play
end

-- i 번째 Hit 사건의 대상. 서버 묶음보다 사건이 많으면(찌르기 3연타 = 모양 1개) 마지막 묶음을 쓴다.
local function groupOf(play: any, i: number): number
	local n = #play.Targets
	if n == 0 then
		return 1
	end
	return math.min(i, n)
end

function CombatDirector:_event(play: any, ev: any)
	if (ev.st or 1) > play.Stage then
		return
	end
	local a: Actor = play.Actor
	local k = ev.k
	if k == "Hit" then
		play.HitsSeen += 1
		local i = ev.i or play.HitsSeen
		local targets = play.Targets[groupOf(play, i)] or {}
		local ctx = self:_ctx(a, targets, play.Stage, play.Cutscene)
		if #targets == 0 then
			-- 빈 곳을 쳐도 휘두른 자리에 이펙트는 나온다
			self:_fx(a, ev.fx, ctx, ev, ctx.Target)
		end
		for _, id in targets do
			local p = self:_targetPoint(id)
			if not self:_fx(a, ev.fx, ctx, ev, p) and p then
				FxCommon.Impact(CombatVfx, p, nil, 0.8)
			end
			local t = self.Actors[id]
			if t and play.OnHit == nil then
				self:_react(t, "Hit")
			end
		end
		if play.OnHit then
			play.OnHit(i, targets)
		end
		if not self.Quiet then
			CombatVfx.Shake(0.12, 0.12)
		end
		self:_showNumbers(play)
	elseif k == "Dash" then
		self:_dash(a, play, ev)
	elseif k == "Fx" then
		self:_fx(a, ev.n, self:_ctx(a, play.Targets[1], play.Stage, play.Cutscene), ev, nil)
	elseif k == "Trail" then
		if a.Weapons then
			a.Weapons:Trail(ev.slot, ev.on ~= false)
		end
	elseif k == "Shake" then
		if not self.Quiet then
			CombatVfx.Shake(ev.a or 0.3, ev.d or 0.25)
		end
	elseif k == "Stop" then
		self.StopLeft = math.max(self.StopLeft, ev.d or 0.06)
	elseif k == "Orbs" then
		if a.Weapons then
			local aim = nil
			if ev.at == "Target" then
				aim = self:_ctx(a, play.Targets[1]).Target
			elseif ev.at == "Enemies" then
				-- 적 진영 가운데(셉텐트리오네스 — 별자리를 적 위에 펼친다)
				aim = self:_enemyCenter(a)
			end
			a.Weapons:SetOrbMode(ev.mode or "Orbit", aim, ev.star)
		end
	elseif k == "Hide" then
		if a.Weapons then
			a.Weapons:Hide(ev.slot or "W", ev.on ~= false)
		end
	elseif k == "Weapon" then
		-- 모션 안에서 칼이 손을 바꾸는 순간(전쟁광 참살): 이 뒤 키는 새 무기 묶음으로 적혀 있다
		self:SwapWeapon(a.Id, ev.id, true)
	elseif k == "Link" then
		-- 이어 쓰는 다음 스킬(Links)만 여기부터 끼어들 수 있다: 칼이 가장 멀리 흐른 순간
		play.Linkable = true
	elseif k == "Free" then
		-- 친 자세로 버티는 끝자락: 여기부터는 새 연출이 끼어들어도 된다(이어 쓰는 스킬 — PlaySkill 의 Links)
		play.Soft = true
	end
end

-- 대상 반응(맞음·막음·피함). 죽어 가는 중이면 무시.
function CombatDirector:_react(t: Actor, name: string)
	if t.Dying then
		return
	end
	local motion = self:_motion(t, name)
	if motion then
		-- 반응 모션에도 이펙트 사건(패링 불꽃·돌벽 …)이 있어 _play 로 돌린다
		self:_play(t, motion, { {} })
	end
	if t.Face then
		t.Face:Set(name, 0.8)
	end
	if name == "Hit" then
		CombatVfx.HitFlash(t.Model)
	end
end

function CombatDirector:_dash(a: Actor, play: any, ev: any)
	local to: CFrame
	if ev.to == "Path" then
		-- 적 진영을 누비는 길(난무): pts = "초 열 줄 초 열 줄 …" — 칸 번호를 진짜 진영에 맞춰(FieldPoint) 한 줄기 곡선으로 달린다. 끝난 자리에 머문다
		local ctx = self:_ctx(a, play.Targets[1])
		local path = { { T = 0, P = a.Pos.Position } }
		for t, u, v in string.gmatch(ev.pts, "(%S+) (%S+) (%S+)") do
			local p = FxCommon.FieldPoint(ctx, tonumber(u) :: number, tonumber(v) :: number)
			table.insert(path, { T = tonumber(t) :: number, P = Vector3.new(p.X, a.Home.Y, p.Z) })
		end
		local last = path[#path]
		a.Dash = { From = a.Pos, To = a.Home.Rotation + last.P, T = 0, D = last.T, Path = path }
		a.Away = { Cf = a.Dash.To, Play = play }
		return
	end
	if ev.to == "Lane" or ev.to == "Face" then
		-- 샌드웜: 예고 칸(ThreatTiles) 쪽으로. Lane = 그 줄로 옮겨 가까운 끝(at 0)~먼 끝(at 1)에서 dist 만큼, Face = 제자리에서 그 칸들을 바라봄
		local forward = flat(a.Home.LookVector)
		local near, far, sum, n = math.huge, -math.huge, Vector3.zero, 0
		for _, tile in self.ThreatTiles or {} do
			local d = (tile.Position - a.Home.Position):Dot(forward)
			near, far = math.min(near, d - 3), math.max(far, d + 3)
			sum += tile.Position
			n += 1
		end
		local mid = if n > 0 then sum / n else a.Home.Position + forward * 24
		if n == 0 then
			near, far = 12, 40
		end
		if ev.to == "Face" then
			to = CFrame.lookAt(a.Home.Position, Vector3.new(mid.X, a.Home.Y, mid.Z))
		else
			local side = mid - a.Home.Position
			side -= forward * side:Dot(forward)
			to = a.Home + Vector3.new(side.X, 0, side.Z) + forward * (near + (far - near) * (ev.at or 0) + (ev.dist or 0))
		end
	elseif ev.to == "Home" then
		play.Home = true
		to = a.Home
	elseif ev.to == "Ahead" then
		-- 지금 자리에서 앞(적 쪽)으로 dist 스터드(발짝 · 도약)
		local forward = flat(a.Home.LookVector)
		local p = a.Pos.Position + forward * (ev.dist or 3)
		local at = Vector3.new(p.X, a.Home.Y, p.Z)
		to = CFrame.lookAt(at, at + forward)
	elseif ev.to == "Far" then
		-- 대상을 꿰뚫고 적 진영 맨 끝 칸 너머까지(past 스터드 더) 간다(2026-10-02 사용자: 결투사 강화 스킬)
		local forward = flat(a.Home.LookVector)
		local targets = play.Targets[1] or {}
		local t = targets[1] and self.Actors[targets[1]]
		-- straight: 대상 쪽으로 비스듬히 말고 제 줄을 따라 곧게(2026-10-26 청의 검사 — "대각선으로 가지 않게")
		local toward = if t and not ev.straight then flat(t.Pos.Position - a.Pos.Position) else forward
		local far = self.FarEnd
		if not far then
			local best = -math.huge
			for _, o in self.Actors do
				local d = (o.Home.Position - a.Pos.Position):Dot(forward)
				if o ~= a and d > best then
					best, far = d, o.Home.Position
				end
			end
		end
		local reach = (if far then (far - a.Pos.Position):Dot(forward) else 12) + (ev.past or 5)
		local pos = a.Pos.Position + toward * (reach / math.max(0.3, toward:Dot(forward)))
		if ev.frac then
			-- 남은 길의 이만큼만 — 1/5, 1/4, 1/3, 1/2, 1 로 이으면 같은 걸음으로 끝까지(연속 블링크)
			pos = a.Pos.Position:Lerp(pos, ev.frac)
		end
		to = CFrame.lookAt(Vector3.new(pos.X, a.Home.Y, pos.Z), Vector3.new(pos.X, a.Home.Y, pos.Z) + forward)
	else
		local targets = play.Targets[1] or {}
		local id = if #targets > 0 then targets[((ev.n or 1) - 1) % #targets + 1] else nil
		local t = id and self.Actors[id]
		local forward = flat(a.Home.LookVector)
		if t then
			local toward = flat(t.Pos.Position - a.Pos.Position)
			-- 큰 몸(보스 다면체)은 몸 반지름만큼 앞에서 멈추고, 뚫고 지나가는 돌진(gap < 0)은 그만큼 더 지나간다
			local gap = ev.gap or 3
			local pos = t.Pos.Position - toward * (gap + (if gap >= 0 then 1 else -1) * (t.Reach or 0))
			if ev.ahead and (pos - a.Pos.Position):Dot(toward) < 0 then
				pos = a.Pos.Position -- 벌써 그보다 가깝다: 물러서지 않는다
			end
			if ev.side then
				pos += toward:Cross(Vector3.yAxis) * ev.side
			end
			local at = Vector3.new(pos.X, a.Home.Y, pos.Z)
			local look = if ev.face == "move" then flat(at - a.Pos.Position) else forward
			to = CFrame.lookAt(at, at + look)
		else
			to = a.Home + forward * (ev.dist or 6)
		end
	end
	-- arc = 포물선 높이(도약해서 내려찍기), bend = 옆으로 휘는 높이(물 흐르듯 비켜 가기)
	a.Dash = { From = a.Pos, To = to, T = 0, D = math.max(0.02, ev.d or 0.15), Ease = ev.e or "quadOut", Arc = ev.arc, Bend = ev.bend }
	a.Away = if ev.to == "Home" then nil else { Cf = to, Play = play }
end

--=== 피해 숫자 ===--

local GRADE_TEXT = { Success = "회피!", Partial = "막음", Fail = nil }

function CombatDirector:_showNumbers(play: any)
	local result = play.Result
	if not result or not result.Hits then
		return
	end
	-- 사건 수와 서버 묶음 수가 다르면 묶음 피해를 사건에 나눠 보여 준다
	local perGroup: { [number]: number } = {}
	for i = 1, play.HitCount do
		local g = groupOf(play, i)
		perGroup[g] = (perGroup[g] or 0) + 1
	end
	for i = 1, play.HitsSeen do
		local g = groupOf(play, i)
		local hits = result.Hits[g] or {}
		local share = perGroup[g] or 1
		local nth = 0
		for j = 1, i do
			if groupOf(play, j) == g then
				nth += 1
			end
		end
		for _, h in hits do
			local key = string.format("%d:%s", i, tostring(h.Id))
			if play.Shown[key] then
				continue
			end
			play.Shown[key] = true
			local p = self:_targetPoint(h.Id)
			if p then
				local dmg = math.floor((h.Damage or 0) / share)
				if nth == share then
					dmg = (h.Damage or 0) - dmg * (share - 1)
				end
				local hit = self.Actors[h.Id]
				local enemy = hit ~= nil and (hit.Kind ~= "Humanoid" or hit.Foe == true)
				local label = tostring(dmg)
				-- 칼리스토 추적 기믹을 채우고 맞았으면 숫자 옆에 감소율(2026-11-06)
				if i == 1 and result.Gimmick and dmg > 0 then
					label = string.format("%d  기믹 −%d%%", dmg, math.floor(result.Gimmick * 100 + 0.5))
				end
				local color = if not enemy then Color3.fromRGB(255, 90, 80) elseif self.ShieldOf and self.ShieldOf(h.Id) > 0 then Color3.fromRGB(120, 190, 255) else Color3.fromRGB(255, 244, 214)
				if h.Note and dmg <= 0 and h.Grade ~= "Success" then
					-- 피해 없는 기술(칼리스토 고찰·던지기): 0 대신 효과 이름
					label = h.Note
					color = Color3.fromRGB(255, 214, 130)
				elseif h.Grade and GRADE_TEXT[h.Grade] and dmg <= 0 then
					label = GRADE_TEXT[h.Grade]
					color = Color3.fromRGB(150, 230, 255)
				elseif h.Grade == "Partial" then
					color = Color3.fromRGB(255, 190, 90)
				end
				if h.Parts then
					-- 가변 연타(펄서 수렴): 모션의 타격은 한 번이라 숫자를 타마다 잇달아 띄운다
					for n, part in h.Parts do
						if part <= 0 then
							continue -- 그 발에는 안 맞았다
						end
						task.delay((n - 1) * 0.12, CombatVfx.Number, p + Vector3.new((n - 1) * 0.5, 1.6 + (n - 1) * 0.5, 0), tostring(part), { Color = color, Big = dmg >= 30 })
					end
				else
					CombatVfx.Number(p + Vector3.new(0, 1.6, 0), label, { Color = color, Big = dmg >= 30 })
				end
				-- 맞는 순간 체력 표시를 깎게 알린다(BattleClient 의 보이는 체력)
				if self.OnDamage and dmg > 0 then
					self.OnDamage(h.Id, dmg)
				end
				-- 스킬 하나가 적에게 준 피해를 더해 화면 오른쪽에 띄운다(BattleClient 가 SkillName 을 붙인 재생만)
				if self.OnTotal and play.SkillName and enemy and dmg > 0 then
					self.OnTotal(play, dmg, h.Crit == true)
				end
			end
		end
	end
end

--=== 밖에서 부르는 것 ===--

-- 지금 skillId 를 쓰면 이어 붙을 앞 스킬의 재생(친 자세로 아직 그 자리에 있는 것)과 이음 자료
function CombatDirector:_linkOf(id: string, skillId: string): (any?, any?)
	local a = self.Actors[id]
	local links = a and a.Kind == "Humanoid" and self:_motion(a, "Links")
	local link = links and links[skillId]
	for _, play in self.Plays do
		if link and play.Actor == a and (play.Linkable or play.Soft) and not play.Home and not play.Done and play.SkillId == link.After then
			return play, link
		end
	end
	return nil, nil
end

-- 맞은 적이 아직 밀리거나 쓰러지는 중이어도 이어 쓰는 스킬은 바로 틀 수 있다(2026-12-24 사용자: 탈류 → 헤베스 → 에스토카다는 "자리 이동 없이 한번에")
function CombatDirector:CanLink(id: string, skillId: string): boolean
	return self:_linkOf(id, skillId) ~= nil
end

-- 스킬: 목록 targetsByHit 는 서버의 모양 묶음 순서와 같다.
-- stage(2026-10-03): 단계 스킬의 단계(1 = 기본, 범위 Stages 가 n 개 켜졌으면 n+1). 이펙트가 단계만큼 커지고 Fx 가 연출을 바꾼다
function CombatDirector:PlaySkill(id: string, skillId: string, targetsByHit: { { string } }, onDone: (() -> ())?, stage: number?)
	local a = self.Actors[id]
	if not a then
		return nil
	end
	-- 이어 쓰는 스킬(전쟁광 탈류 → 헤베스 → 에스토카다): 앞 스킬이 아직 버티는 중이면 그 자세에서 시작하는 모션으로
	local before, link = self:_linkOf(id, skillId)
	local chained = before ~= nil
	if before then
		before.Soft = true
	end
	local motion = self:_skillMotion(a, if chained then link.Skill else skillId)
	local play = self:_play(a, motion, targetsByHit, { OnDone = self:_moodFor(a, skillId, onDone), Stage = stage })
	play.SkillId = skillId
	-- 이어 쓴 스킬들은 총 피해를 한데 센다(2026-12-25 사용자: 대미지 미터기도 끊기지 않게)
	play.TotalKey = if before then before.TotalKey else play
	if chained then
		a.Dash = nil
		a.Away = { Cf = a.Pos, Play = play }
	end
	return play
end

-- 스킬이 아닌 모션 하나를 이름으로 튼다(몹의 Grow·Born). 그 이름의 모션이 없으면 false
function CombatDirector:PlayOnce(id: string, name: string, onDone: (() -> ())?): boolean
	local a = self.Actors[id]
	local motion = a and self:_motion(a, name)
	if not motion then
		return false
	end
	self:_play(a, motion, nil, { OnDone = onDone })
	return true
end

--[[
	기본 자세를 루프 모션으로 바꿔 끼운다(칼리스토 케노스 상공 대기 · 추락 스턴, 2026-11-06). skillId nil 이면 평소 자세로.
	그 모션의 Fx 사건(KenosOrbit)은 루프 첫 진입에서 한 번만 쏜다 — Fx 가 스스로 반복한다(기본 자세는 사건을 안 쏘므로 여기서 직접).
]]
function CombatDirector:Hold(id: string, skillId: string?)
	local a = self.Actors[id]
	if not a or a.HoldId == skillId then
		return
	end
	a.HoldId = skillId
	if not skillId then
		a.Animator:SetBase(a.Idle)
		return
	end
	local motion = self:_skillMotion(a, skillId)
	a.Animator:SetBase(motion)
	for _, ev in motion.Events or {} do
		if ev.k == "Fx" then
			self:_fx(a, ev.n, self:_ctx(a, {}, 1), ev, nil)
		end
	end
end

-- 칼리스토 칼 팔 기술(날이 소매에서 나와 있는 동안 — 카메라 기술·컷신은 날을 넣은 채. 컷신은 제 사건 BladeOut/BladeIn 으로 다룬다)
local CALLISTO_BLADE = { CallistoSlash = true, CallistoTrohia = true, CallistoSynthesis = true, CallistoAstro = true }

-- 그린 얼굴이 있으면 스킬 표정을 짓고, 모션이 끝나면 기본 표정으로(끝 콜백을 감싸 돌려준다).
-- 칼리스토 1페이즈 칼 팔 기술이면 기술 동안만 날이 나왔다가 끝나면 들어간다(날이 팔 축이라 팔을 늘어뜨린 카메라 기술에선 땅에 박히므로)
function CombatDirector:_moodFor(a: Actor, skillId: string, onDone: (() -> ())?): (() -> ())?
	local face = a.Face
	if not face then
		return onDone
	end
	face:Set(SKILL_MOOD[skillId] or "Attack")
	local bladed = a.Weapons ~= nil and a.Weapons.Def.Id == "CallistoArms" and CALLISTO_BLADE[skillId] == true
	if bladed then
		Callisto.Blade(a.Model, true, 0.12)
	end
	return function()
		if not a.Dying then
			face:Set(nil)
			if bladed and a.Weapons and a.Weapons.Def.Id == "CallistoArms" then
				Callisto.Blade(a.Model, false, 0.3)
			end
		end
		if onDone then
			onDone()
		end
	end
end

-- 기본 표정(페이즈마다 — 칼리스토 1 Observe · 2 Resolve · 3 Sorrow)
function CombatDirector:SetMood(id: string, mood: string)
	local a = self.Actors[id]
	if a and a.Face then
		a.Face:SetBase(mood)
	end
end

-- 칼리스토 페이즈 모습(2 = 우주 머리, 3 = 우주 몸 — Combat/Callisto.SetPage). 칼리스토가 아니면 아무 일도 없다
function CombatDirector:SetCallistoPage(id: string, page: number)
	local a = self.Actors[id]
	if a and a.Model then
		Callisto.SetPage(a.Model, page)
	end
end

-- 적이 공격을 예고하는 동안(회피 QTE 중) 웅크려 떤다
function CombatDirector:Windup(id: string, on: boolean)
	local a = self.Actors[id]
	if not a or a.Kind == "Humanoid" then
		return
	end
	local motions = a.Motions or SlimeMotions
	a.Animator:SetBase(if on then motions.Windup else motions.Idle)
end

--[[
	적 공격: 맞는 순간 대상이 등급대로 반응한다(Success 회피 / Partial 막음 / Fail 맞음).
	패링(Success)이면 공격한 쪽이 튕겨 나간다.
]]
function CombatDirector:PlayEnemyAttack(enemyId: string, skillId: string, targetId: string, grade: string, onDone: (() -> ())?)
	local a = self.Actors[enemyId]
	if not a then
		if onDone then
			onDone()
		end
		return nil
	end
	a.Animator:SetBase(a.Idle)
	a.HoldId = nil
	local reaction = if grade == "Success" then "Dodge" elseif grade == "Partial" then "Guard" else "Hit"
	local play
	play = self:_play(a, self:_skillMotion(a, skillId), { { targetId } }, {
		OnDone = self:_moodFor(a, skillId, onDone),
		OnHit = function()
			local t = self.Actors[targetId]
			if t then
				self:_react(t, reaction)
				if grade == "Success" then
					-- 받아넘겼다: 공격자가 움찔
					task.delay(0.05, function()
						if self.Actors[enemyId] then
							CombatVfx.HitFlash(a.Model, { Color = Color3.fromRGB(170, 220, 255) })
						end
					end)
				end
			end
		end,
	})
	return play
end

--[[
	파티 전투의 적 공격: 모션 하나에 맞는 아군이 여럿이다(QTE 가 없어 등급은 늘 Fail — 방어 기술은 엔진이 피해를 줄인다).
	victims = { { Id = 맞는 아군, Grade = "Fail"|"Partial"|"Success" } … }. 맞는 순간 유닛마다 등급대로 반응한다.
]]
function CombatDirector:PlayEnemyVolley(enemyId: string, skillId: string, victims: { { Id: string, Grade: string, Push: CFrame? } }, onDone: (() -> ())?)
	local a = self.Actors[enemyId]
	if not a then
		if onDone then
			onDone()
		end
		return nil
	end
	a.Animator:SetBase(a.Idle)
	a.HoldId = nil
	local ids = {}
	for _, victim in victims do
		table.insert(ids, victim.Id)
	end
	return self:_play(a, self:_skillMotion(a, skillId), { ids }, {
		OnDone = self:_moodFor(a, skillId, onDone),
		OnHit = function()
			for _, victim in victims do
				local t = self.Actors[victim.Id]
				if t then
					self:_react(t, if victim.Grade == "Success" then "Dodge" elseif victim.Grade == "Partial" then "Guard" else "Hit")
					-- 돌진에 밀린 유닛은 맞는 순간 뒤 칸으로 미끄러진다
					if victim.Push then
						self:SetHome(victim.Id, victim.Push)
					end
				end
			end
		end,
	})
end

-- 마우스로 집어 듦
function CombatDirector:Grab(id: string)
	local a = self.Actors[id]
	if not a or a.Held then
		return
	end
	a.Held = true
	a.HeldAt = a.Pos.Position + Vector3.new(0, 2.4, 0)
	if a.Weapons then
		a.Weapons:SetOrbMode("Crown")
	end
	local held = self:_motion(a, "Held")
	if held then
		a.Animator:SetBase(held)
	end
	CombatVfx.Ring(CFrame.new(Vector3.new(a.Pos.X, a.Pos.Y + a.Ground + 0.15, a.Pos.Z)), { R0 = 0.8, R1 = 2.6, Color = Color3.fromRGB(255, 240, 200), Life = 0.3, Width = 0.18, Height = 0.06 })
end

-- 들고 있는 동안 따라갈 자리(칸 위 공중)
function CombatDirector:HoldAt(id: string, position: Vector3)
	local a = self.Actors[id]
	if a and a.Held then
		a.HeldAt = position
	end
end

-- 내려놓음: home 으로 툭 떨어지고 내려놓임 모션
function CombatDirector:Drop(id: string, home: CFrame)
	local a = self.Actors[id]
	if not a or not a.Held then
		return
	end
	a.Held = false
	a.Home = home
	a.Away = nil
	a.Animator:SetBase(a.Idle)
	if a.Weapons then
		a.Weapons:SetOrbMode("Orbit")
	end
	a.Dash = { From = a.Pos, To = home, T = 0, D = 0.08, Ease = "quadIn" }
	local drop = self:_motion(a, "Drop")
	if drop then
		-- 기다리지 않는 연출: 바쁨(IsBusy)에 안 셈 — 턴이 열려 스킬을 쓰면 그 자리에서 끊긴다
		self:_play(a, drop, { {} }).Soft = true
	end
end

-- 떠 있는 별 무기(조율자): 켜진 별 이름 표(nil = 전부)
function CombatDirector:SetLit(id: string, lit: { [string]: boolean }?)
	local a = self.Actors[id]
	if a and a.Weapons then
		a.Weapons:SetLit(lit)
	end
end

function CombatDirector:IsHeld(id: string): boolean
	local a = self.Actors[id]
	return a ~= nil and a.Held
end

-- 서버가 죽었다고 알림: 맞는 연출이 끝난 뒤 쓰러진다
function CombatDirector:Kill(id: string)
	local a = self.Actors[id]
	if a and not a.Dying then
		a.PendingDeath = true
	end
end

-- 누가 아직 이 배우를 때리는 중인가(마지막 Hit 가 안 나왔는가)
function CombatDirector:_involved(id: string): boolean
	for _, play in self.Plays do
		if not play.Done and play.HitsSeen < play.HitCount then
			for _, group in play.Targets do
				for _, t in group do
					if t == id then
						return true
					end
				end
			end
		end
	end
	return false
end

function CombatDirector:IsBusy(): boolean
	for _, play in self.Plays do
		if not play.Done and not play.Soft then
			return true
		end
	end
	for _, a in self.Actors do
		if a.Dash or a.Dying or a.PendingDeath then
			return true
		end
	end
	return false
end

function CombatDirector:_die(a: Actor)
	a.Dying = true
	a.PendingDeath = false
	if a.Face then
		a.Face:Set("Death")
	end
	local death = self:_motion(a, "Death")
	local ctx = self:_ctx(a, nil)
	if death then
		a.Animator:Play(death, {
			OnEvent = function(ev)
				if ev.k == "Fx" then
					self:_fx(a, ev.n, ctx, ev, nil)
				end
			end,
		})
	end
	local fade = 0
	local hold = if death and death.Fade then death.Fade else 0.7 -- 이만큼 뒤부터 사라진다(큰 몸은 쓰러질 틈이 더 있어야 한다)
	local conn: RBXScriptConnection
	conn = RunService.Heartbeat:Connect(function(dt)
		fade += dt
		if a.Kind ~= "Humanoid" and fade > hold then
			a.Rig.Fade = math.clamp((fade - hold) / 0.5, 0, 1)
		end
		if fade > (if a.Foe then 2.4 else hold + 0.6) then
			conn:Disconnect()
			if self.Actors[a.Id] == a then
				self:Remove(a.Id)
			end
		end
	end)
end

--=== 매 프레임 ===--

local EASE = require(Shared.MotionMath).Ease

-- 길 점들을 지나는 매끈한 곡선 위의 자리(에르미트 — 점마다 앞뒤 점을 잇는 빠르기로 지나가고, 처음과 끝에서는 멎어 있다)
local function pathAt(path: { any }, t: number): Vector3
	local function speed(i: number): Vector3
		if i <= 1 or i >= #path then
			return Vector3.zero
		end
		return (path[i + 1].P - path[i - 1].P) / (path[i + 1].T - path[i - 1].T)
	end
	for i = 1, #path - 1 do
		local a, b = path[i], path[i + 1]
		if t < b.T then
			local h = b.T - a.T
			local u = math.clamp((t - a.T) / h, 0, 1)
			local u2, u3 = u * u, u * u * u
			return a.P * (2 * u3 - 3 * u2 + 1) + speed(i) * (h * (u3 - 2 * u2 + u)) + b.P * (3 * u2 - 2 * u3) + speed(i + 1) * (h * (u3 - u2))
		end
	end
	return path[#path].P
end

function CombatDirector:_step(realDt: number)
	-- 스튜디오 점검용 느린 재생: workspace 속성 CombatTimeScale(예: 0.25)
	realDt *= slowScale()
	local dt = realDt
	if self.StopLeft > 0 then
		self.StopLeft -= realDt
		dt = realDt * 0.03
	end
	self:_bossHomes(dt)
	for id, a in self.Actors do
		-- 자리
		if a.Dash then
			local d = a.Dash
			d.T += dt
			local alpha = math.clamp(d.T / d.D, 0, 1)
			local e = (EASE[d.Ease] or EASE.quadOut)(alpha)
			a.Pos = if d.Path then d.To.Rotation + pathAt(d.Path, d.T) else d.From:Lerp(d.To, e)
			if d.Arc then
				a.Pos += Vector3.new(0, math.sin(alpha * math.pi) * d.Arc, 0)
			end
			if d.Bend then
				a.Pos += flat(d.To.Position - d.From.Position):Cross(Vector3.yAxis) * (math.sin(alpha * math.pi) * d.Bend)
			end
			if alpha >= 1 then
				a.Dash = nil
			end
		elseif a.Held and a.HeldAt then
			local goal = CFrame.new(a.HeldAt) * a.Home.Rotation
			local sway = math.sin(os.clock() * 5) * 0.08
			a.Pos = a.Pos:Lerp(goal * CFrame.Angles(0, 0, sway), 1 - math.exp(-realDt * 14))
		elseif a.Away and not a.Away.Play.Done and not a.Dying then
			-- 돌진해 간 자리에 머문다(모션이 Home 으로 돌진하거나 끝날 때까지)
			a.Pos = a.Away.Cf
		elseif not a.Dying then
			a.Away = nil
			a.Pos = a.Pos:Lerp(a.Home, 1 - math.exp(-realDt * 12))
		end
		if a.Kind == "Humanoid" then
			local root = a.Model:FindFirstChild("HumanoidRootPart") :: BasePart?
			if root then
				root.CFrame = a.Pos
			end
		else
			a.Rig.Pivot = a.Pos
		end
		-- 대기 버릇: 가만히 서 있을 때 불규칙한 간격(6~15초)으로 한 번(2026-10-02 사용자: 결투사 깃 다듬기)
		local fidgets = a.Fidgets
		if fidgets and #fidgets > 0 and not a.Held and not a.Dying and not a.Animator:IsBusy() and a.Animator.base == a.Idle._c then
			a.FidgetIn = (a.FidgetIn or 4 + math.random() * 8) - dt
			if (a.FidgetIn :: number) <= 0 then
				a.FidgetIn = 6 + math.random() * 9
				a.Animator:Fidget(fidgets[math.random(#fidgets)], function(ev)
					-- 버릇의 사건: 별 대형 바꾸기 · 이펙트(대상 없음)
					if ev.k == "Orbs" and a.Weapons then
						a.Weapons:SetOrbMode(ev.mode or "Orbit")
					elseif ev.k == "Fx" then
						self:_fx(a, ev.n, self:_ctx(a, {}, 1), ev, nil)
					end
				end)
			end
		end
		-- 모션
		a.Animator:Update(dt)
		if a.Weapons then
			a.Weapons:Update(dt)
		end
		if a.PendingDeath and not a.Dying and not self:_involved(id) and not a.Animator:IsBusy() then
			self:_die(a)
		end
	end
	local now = os.clock()
	for i = #self.Plays, 1, -1 do
		local play = self.Plays[i]
		if not play.Done and (self.Actors[play.Actor.Id] ~= play.Actor or now > play.Deadline) then
			play.Done = true
			if self.Actors[play.Actor.Id] == play.Actor then
				self.ForcedDone += 1
			end
		end
		if play.Done then
			table.remove(self.Plays, i)
		end
	end
	CombatVfx.Step(dt)
	-- 화면 흔들림(컷신 카메라 위에도 더한다)
	local camera = workspace.CurrentCamera
	local base = self:_shotCamera(dt, realDt)
	if camera and base and camera.CameraType == Enum.CameraType.Scriptable then
		local amp = CombatVfx.ShakeAmp
		if amp > 0.001 then
			local t = os.clock() * 40
			camera.CFrame = base
				* CFrame.new(math.noise(t, 0.3) * amp, math.noise(0.7, t) * amp, 0)
				* CFrame.Angles(0, 0, math.noise(t, t * 0.5) * amp * 0.02)
		else
			camera.CFrame = base
		end
	end
end

-- 컷신 카메라(ctx.Shot). 놓으면(Shot() · 그 배우의 모션이 끝남) 0.45초에 걸쳐 전투 카메라로 돌아온다
function CombatDirector:_shotCamera(dt: number, realDt: number): CFrame?
	local base = self.CameraBase
	local s = self.Shot
	if not s or not base then
		return base
	end
	s.T += dt
	local cf = s.Fn(math.clamp(s.T / s.D, 0, 1), s.T)
	local a = s.Actor
	if not s.Release and (self.Actors[a.Id] ~= a or a.Dying or not a.Animator:IsBusy()) then
		s.Release = 0
	end
	if s.Release then
		s.Release += realDt
		local w = math.clamp(s.Release / 0.45, 0, 1)
		cf = cf:Lerp(base, EASE.sineInOut(w))
		if w >= 1 then
			self.Shot = nil
		end
	end
	return cf
end

return CombatDirector
