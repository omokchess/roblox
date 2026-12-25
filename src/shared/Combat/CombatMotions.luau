--!strict
--[[
	CombatMotions — 직업별 전투 모션 묶음을 모아 두는 곳. (2026-09-28)

	한 직업의 묶음(Motions/<직업>.luau)은 이 이름들을 가진다:
	  Idle   대기(되풀이)            Held  마우스로 들려 옮겨지는 동안(붙듦)
	  Drop   칸에 내려놓일 때        Hit   피격(QTE 실패)
	  Guard  방어(QTE 절반 성공)     Dodge 회피·받아넘김(QTE 성공)
	  Skills = { [스킬 Id] = 모션 }  직업 스킬·강화 스킬·가드·명상
	  Fidgets = { 모션, … }  대기 중 불규칙한 간격으로 가끔 하는 버릇(키에 적은 관절만 덮는다 — CombatAnimator:Fidget)
	없는 것은 Common 묶음에서 빌린다.

	**무기 호환**: 묶음은 그 직업 기본 무기 종류(WeaponDefinitions.ClassType)에 맞춰 만든다.
	다른 종류 무기를 들면 `ByType[종류]` 가 있으면 그것을, 없으면 직업 묶음을 그대로 쓴다.
]]

local CombatMotions = {}

local Motions = script.Parent.Motions

CombatMotions.Sets = {
	Common = require(Motions.Common),
	Test = require(Motions.Test),
	Duelist = require(Motions.Duelist),
	Musician = require(Motions.Musician),
	Quasar = require(Motions.Quasar),
	Pulsar = require(Motions.Pulsar),
	WallPilgrim = require(Motions.WallPilgrim),
	WallMason = require(Motions.WallMason),
	WallBreaker = require(Motions.WallBreaker),
	Alchemist = require(Motions.Alchemist),
	Berserker = require(Motions.Berserker),
	Attuner = require(Motions.Attuner),
	AzureBlade = require(Motions.AzureBlade),
	-- 플로리스트(2026-11-29): 전용 세트가 생기기 전까지 연금술사 세트를 쓴다(꽃다발 Bouquet 은 플라스크와 치수·쥐는 법이 같다). 전용 세트가 생기면 이 한 줄을 바꾼다
	Florist = require(Motions.Alchemist),
	-- 퍼펫티어(2026-11-29): 전용 세트가 생기기 전까지 결투사 세트를 쓴다(실 꿴 바늘 Needle 은 레이피어와 치수·쥐는 법이 같다). 전용 세트가 생기면 이 한 줄을 바꾼다
	Puppeteer = require(Motions.Duelist),
	-- 주인공(2026-12-16): 대낫(Scythe)을 든다 — 쥐는 법이 같은 월 브레이커 곡괭이 지팡이(Polearm2H) 세트를 전용 모션이 생길 때까지 빌려 쓴다
	Protagonist = require(Motions.WallBreaker),
	-- 적이지만 사람 모양(히든 보스 칼리스토, 2026-10-31) — 연출이 Humanoid 배우로 다룬다
	Callisto = require(Motions.Callisto),
}
--[[
	사용자가 Eclipse Animator 로 짠 모션(2026-12-15 — "모션을 그냥 내가 짜야겠어"). 애니메이션 플레이스
	(animation/DeProfundis_Animation.rbxl)에서 tools/anim/import_anim_place.luau 가 Motions/Authored/<직업> 으로 옮긴다.
	있는 이름은 코드 모션보다 먼저 쓴다(없는 이름 — 쓰러짐 등 — 은 코드 모션 그대로). 다른 종류 무기를 들면(ByType) 그쪽이 먼저.
]]
CombatMotions.Authored = {
	Musician = require(Motions.Authored.Musician),
	Duelist = require(Motions.Authored.Duelist),
	Quasar = require(Motions.Authored.Quasar),
	Pulsar = require(Motions.Authored.Pulsar),
	WallPilgrim = require(Motions.Authored.WallPilgrim),
}
--[[
	후딜레이(2026-12-22 사용자: "대부분 공격 후에 딜레이가 없어서 남아있질 않는데, 후딜레이를 너가 넣어줘").
	사용자 공격 모션은 친 자세에서 바로 끝난다 → 그 끝 자세로 아래 초만큼 더 버틴다: 앞 1/3 은 몸통이 앞으로 실리고(LEAN°) 나머지는 풀린다.
	제자리로 돌아가는 돌진(Home)·구슬 거두기는 버틴 만큼 미루고, 대기로 돌아가는 섞기도 느리게(BLEND_OUT).
	센 스킬일수록 길게. 모션을 다시 가져와도 그대로 붙는다. 표에 없는 공격(검 끝을 쏘아라·벨로체·수렴·못질)은 사용자 것에 이미 버팀이 있다.
]]
local RECOVER: { [string]: { [string]: number } } = {
	Duelist = { TripleThrust = 0.4, FrontBackPierce = 0.55, ForcedDuel = 0.35 },
	Musician = { Crescendo = 0.35, CrescendoAlForte = 0.5 },
	Quasar = { Infall = 0.4, Collapse = 0.35, Singularity = 0.55 },
	Pulsar = { Flare = 0.45 },
	WallPilgrim = { SplitFlock = 0.35, Chorale = 0.45 },
}
local LEAN, BLEND_OUT = 5, 0.3
for classId, skills in RECOVER do
	for skillId, hold in skills do
		local m = CombatMotions.Authored[classId].Skills[skillId]
		local last = m.Keys[#m.Keys]
		local lean = last.Torso or { 0, 0, 0 }
		for _, k in { { 0, 0, "linear" }, { 0.35, LEAN, "sineOut" }, { 1, LEAN * 0.3, "sineInOut" } } do
			local key = table.clone(last)
			key.t, key.e = m.Duration + hold * k[1], k[3]
			key.Torso = { lean[1] - k[2], lean[2], lean[3] }
			table.insert(m.Keys, key)
		end
		local hit = 0
		for _, ev in m.Events do
			hit = if ev.k == "Hit" then math.max(hit, ev.t) else hit
		end
		for _, ev in m.Events do
			if ev.t > hit and (ev.k == "Orbs" or (ev.k == "Dash" and ev.to == "Home")) then
				ev.t += hold
			end
		end
		m.Duration += hold
		m.BlendOut = BLEND_OUT
	end
end
-- 무기 종류별 묶음(직업과 다른 종류의 무기를 들었을 때)
CombatMotions.ByType = {
	-- 칼리스토 2·3페이즈 북두칠성 망치(대기·맞음·막음·피함·쓰러짐·버릇)
	StarHammer = CombatMotions.Sets.Callisto.Hammer,
	-- 전쟁광 폭동(오른손 버스터 + 등 클레이모어). 질서(WarOrder)는 직업 묶음 그대로. 무기 = WeaponDefinitions.ForState
	WarRiot = CombatMotions.Sets.Berserker.Riot,
}

--[[
	사용자가 스튜디오 애니메이션 편집기로 고친 모션(2026-09-29 요청: "직업별 모션은 내가 짤 수 있게").
	서버(MotionStudioService)가 플레이 시작 때 고친 저장본만 ReplicatedStorage.MotionStudio.<직업>.<이름> 으로 모은다.
	있으면 코드 모션 대신 쓴다. 이름: Idle · Held · Drop · Hit · Guard · Dodge · Death · Skill_<스킬 Id>
	(MotionImport 는 Roblox 형(CFrame·Enum)을 쓰므로 여기서 늦게 부른다 — Lune 도구가 이 모듈을 그냥 읽을 수 있게)
]]
local converted: { [Instance]: any } = setmetatable({}, { __mode = "k" }) :: any
local function authored(classId: string, name: string, base: any): any?
	local rs = if game then game:GetService("ReplicatedStorage") else nil
	local studio = rs and rs:FindFirstChild("MotionStudio")
	local folder = studio and studio:FindFirstChild(classId)
	local seq = folder and folder:FindFirstChild(name)
	if not seq or not seq:IsA("KeyframeSequence") then
		return nil
	end
	local motion = converted[seq]
	if not motion then
		motion = require(script.Parent.MotionImport).FromSequence(seq, base)
		converted[seq] = motion
	end
	return motion
end

-- 직업·무기 종류로 모션 하나를 찾는다(없으면 Common)
function CombatMotions.Get(classId: string, name: string, weaponType: string?): any
	local set = CombatMotions.Sets[classId]
	local typed = weaponType and CombatMotions.ByType[weaponType]
	local mine = CombatMotions.Authored[classId]
	local code = if typed and typed[name] then typed[name]
		elseif mine and mine[name] ~= nil then mine[name]
		elseif set and set[name] then set[name]
		else CombatMotions.Sets.Common[name]
	return authored(classId, name, code) or code
end

-- first 바로 뒤에 같은 유닛이 second 를 쓰면 이어 붙는가(그 묶음의 Links): 이어 붙으면 first 가 시작하고 몇 초 뒤부터 끼어들 수 있는지(Link 사건), 아니면 nil.
-- chained = first 도 앞 스킬에 이어 붙어 나온 것(짧은 이음 모션)
function CombatMotions.LinkAt(classId: string, first: string, second: string, weaponType: string?, chained: boolean?): number?
	local links = CombatMotions.Get(classId, "Links", weaponType)
	local link = links and links[second]
	if not link or link.After ~= first then
		return nil
	end
	local name = if chained and links[first] then links[first].Skill else first
	for _, ev in CombatMotions.Skill(classId, name, weaponType).Events or {} do
		if ev.k == "Link" then
			return ev.t
		end
	end
	return nil
end

-- 스킬 모션. 무기 종류 묶음에 그 스킬이 따로 있으면 그것(전쟁광 폭동의 가드·호흡·참살)
function CombatMotions.Skill(classId: string, skillId: string, weaponType: string?): any
	local set = CombatMotions.Sets[classId]
	local common = CombatMotions.Sets.Common.Skills
	local mine = CombatMotions.Authored[classId]
	local typed = weaponType and CombatMotions.ByType[weaponType]
	local code = if typed and typed.Skills and typed.Skills[skillId] then typed.Skills[skillId]
		elseif mine and mine.Skills and mine.Skills[skillId] then mine.Skills[skillId]
		elseif set and set.Skills and set.Skills[skillId] then set.Skills[skillId]
		else (common[skillId] or common.Default)
	return authored(classId, "Skill_" .. skillId, code) or code
end

return CombatMotions
