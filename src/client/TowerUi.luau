--!strict
--[[
	TowerUi — 탑 등반 화면(2026-12-19 로그라이크판, 사양: 회사/탑_로그라이크_사양.md).

	왼쪽   지금 테마 일곱 층 지도(아래 → 위). 갈 수 있는 방은 붉은 테두리
	오른쪽  지금 할 일: 갈 방 · 보상 · 쉼터 · 상점 · 사건 · 이어서 싸우기(등반이 없으면 파티 짜기)
	아래   유물 · 파티(누르면 그 유닛이 얻은 카드)
	파티 짜기에서 유닛을 누르면 할 일 목록(배치·옮기기·빼기·정보 보기·장비·닫기)이 뜬다

	서버가 보낸 TowerState 를 통째로 다시 그린다. 규칙·값은 공용 모듈(TowerRun·TowerMap·TowerEvents)로 서버와 똑같이 계산하고,
	누르면 TowerAction 만 보낸다. 싸우는 동안은 숨고, 결과가 오면 다시 열린다.
]]

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local AbilityCardDefinitions = require(Shared.AbilityCardDefinitions)
local BattleGrid = require(Shared.BattleGrid)
local BattleSkills = require(Shared.BattleSkills)
local CharacterDefinitions = require(Shared.CharacterDefinitions)
local EnemyDefinitions = require(Shared.EnemyDefinitions)
local Gear = require(Shared.Gear)
local ItemCatalog = require(Shared.ItemCatalog)
local PartyBalance = require(Shared.PartyBalance)
local PartyDefinitions = require(Shared.PartyDefinitions)
local RelicDefinitions = require(Shared.RelicDefinitions)
local TowerDefinitions = require(Shared.TowerDefinitions)
local TowerEvents = require(Shared.TowerEvents)
local TowerMap = require(Shared.TowerMap)
local TowerRewardDefinitions = require(Shared.TowerRewardDefinitions)
local TowerRun = require(Shared.TowerRun)
local TrialDefinitions = require(Shared.TrialDefinitions)

local BattleStore = require(script.Parent.BattleStore)
local GearUi = require(script.Parent.GearUi)
local InkUi = require(script.Parent.InkUi)
local UnitInfo = require(script.Parent.UnitInfo)

local make, text, button, plate = InkUi.Make, InkUi.Text, InkUi.Button, InkUi.Plate
local BONE, BODY, MUTED, GOLD, RED, INK, PLATE = InkUi.BONE, InkUi.BODY, InkUi.MUTED, InkUi.GOLD, InkUi.RED, InkUi.INK, InkUi.PLATE
local LIT = InkUi.LIT

local BLACK, BOLD = Enum.Font.GothamBlack, Enum.Font.GothamBold
local CENTER, RIGHT, TOP = Enum.TextXAlignment.Center, Enum.TextXAlignment.Right, Enum.TextYAlignment.Top

-- 지도 칸 자리(판 1280×720 기준)와 오른쪽 자리
local MAP_X, MAP_BOTTOM, STEP, LANE, NODE = 118, 640, 80, 92, 48
local X, W = 420, 820
local TOP_Y = 112 -- 오른쪽 내용 첫 줄

-- 방 → 무엇을 얻나(갈 방 줄에 붙는다)
local ROOM_GAIN: { [string]: string } = {
	Battle = string.format("%d 프론 획득 · 카드 한 장", TowerRewardDefinitions.COIN.Battle),
	Elite = string.format("%d 프론 획득 · 희귀 카드 · 유물", TowerRewardDefinitions.COIN.Elite),
	Boss = string.format("%d 프론 획득 · 희귀 카드 · 보스 유물", TowerRewardDefinitions.COIN.Boss),
	Rest = "회복하거나 카드 한 장의 레벨 +1.",
	Shop = "카드 · 유물 구매 혹은 치유.",
	Event = "무작위 사건이 발생함.",
	Treasure = "필수 카드 한 장",
}
local ROOM_LETTER: { [string]: string } = { Battle = "전", Elite = "정", Boss = "왕", Rest = "쉼", Shop = "상", Event = "?", Treasure = "보" }

local TowerUi = {}
TowerUi.__index = TowerUi

function TowerUi.new(remotes: Folder)
	local self = setmetatable({}, TowerUi)
	self.Remotes = remotes :: any
	self.packet = nil :: any
	self.open = false
	self.tab = "Tower"
	self.deck = nil :: string? -- 카드를 보고 있는 유닛
	self.giveUp = false
	self.ended = nil :: any
	self.units = nil :: any
	self.menu = nil :: any -- 누른 유닛의 할 일 목록 { ClassId, X, Y, W }
	self.placing = nil :: string? -- 놓을 칸을 고르는 중인 유닛
	self.info = nil :: string? -- 정보를 보고 있는 유닛
	self.relics = false -- 유물 목록을 보는 중
	self.odds = {} :: { [string]: string } -- 등반 전에 고른 유물 확률(다음 등반에도 남는다)
	self.picking = false -- 유물 확률 화면
	self.gear = { Class = PartyDefinitions.PROTAGONIST_ID }
	self.sig = ""

	local gui = make("ScreenGui", {
		Name = "TowerGui",
		ResetOnSpawn = false,
		IgnoreGuiInset = true,
		DisplayOrder = 30,
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
	}, Players.LocalPlayer:WaitForChild("PlayerGui"))
	self.Gui = gui
	self.toggle = make("TextButton", {
		Name = "TowerToggle",
		Position = UDim2.fromOffset(172, 60),
		Size = UDim2.fromOffset(120, 32),
		BackgroundColor3 = PLATE,
		Text = "탑",
		TextColor3 = BONE,
		Font = BOLD,
		TextSize = 14,
		Visible = false,
	}, gui)
	make("UIStroke", { Color = BONE, Transparency = 0.5, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, self.toggle)
	self.toggle.Activated:Connect(function()
		self:SetOpen(not self.open)
	end)
	-- 뒤 무대를 덮는 먹 바탕. 단추라서 뒤로 눌리지 않고, Modal 이라 1인칭 마우스 잠금도 풀린다
	self.back = make("TextButton", {
		Name = "Back",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = INK,
		BackgroundTransparency = 0, -- 뒤가 비치면 안 된다(2026-12-22 사용자)
		Text = "",
		AutoButtonColor = false,
		Modal = true,
		Visible = false,
	}, gui)
	self.canvas = InkUi.Canvas(self.back)

	self.Remotes.TowerState.OnClientEvent:Connect(function(packet)
		self:_onState(packet)
	end)
	BattleStore.Subscribe(function(state)
		self.fighting = state ~= nil and state.InBattle == true
		self:_syncToggle()
		if self.fighting then
			self:SetOpen(false)
		end
	end)
	self:_gates()
	self:Send({ Op = "Hello" })
	return self
end

function TowerUi:Send(request: { [string]: any })
	self.Remotes.TowerAction:FireServer(request)
end

function TowerUi:_onState(packet: any)
	local before = self.packet
	local fought = before and before.Run and before.Run.Phase == "Battle"
	self.packet = packet
	self.giveUp = false
	local run = packet.Run
	self.ended = if run then nil else packet.Ended or self.ended
	if run then
		self.menu, self.placing = nil, nil
		self.units = nil -- 다음 파티 짜기는 마지막에 데려간 파티에서 시작한다
		self.last = run.Units
	end
	self.toggle.Text = if run then string.format("탑 %d층", run.Floor) else "탑"
	self:_syncToggle()
	if run and run.Phase == "Battle" then
		-- 곧 전장으로 넘어간다. 못 열었으면 Message 가 오고 "이어서 싸우기"가 남는다
		if self.entering and not packet.Message then
			self.entering = false
			self:SetOpen(false)
			return
		end
	elseif (fought or packet.Ended) and not self.fighting then
		self:SetOpen(true)
		return
	end
	self.entering = false
	self:_render()
end

-- units: 파티 편성 창(F2)에서 짠 파티로 시작 화면을 연다
function TowerUi:SetOpen(open: boolean, units: { any }?)
	if open and (not self.packet or self.fighting) then
		return
	end
	self.open = open
	self.deck, self.relics, self.giveUp, self.sig = nil, false, false, ""
	self.menu, self.placing, self.info, self.picking = nil, nil, nil, false
	if units and not self.packet.Run then
		self.ended = nil
		self:_takeUnits(units)
	end
	if open then
		self.tab = "Tower"
	else
		self.ended = nil
	end
	self.back.Visible = open
	self:_syncToggle()
	self:_render()
end

function TowerUi:_syncToggle()
	self.toggle.Visible = self.packet ~= nil and not self.fighting and not self.open
end

-- 월드의 탑 문: CollectionService 태그 "TowerGate" 를 단 파트에 다가가면 열기
function TowerUi:_gates()
	local function add(part: Instance)
		if not part:IsA("BasePart") then
			return
		end
		local prompt = make("ProximityPrompt", { ActionText = "입장", ObjectText = "탑", HoldDuration = 0.3, MaxActivationDistance = 14, RequiresLineOfSight = false }, part)
		prompt.Triggered:Connect(function()
			self:SetOpen(true)
		end)
	end
	for _, part in CollectionService:GetTagged("TowerGate") do
		add(part)
	end
	CollectionService:GetInstanceAddedSignal("TowerGate"):Connect(add)
end

--=== 작은 조각 ===--

local function className(classId: string): string
	return CharacterDefinitions.Get(classId).Name
end

-- 화면에 올릴 카드(지금 레벨·얻은 뒤의 설명)
local function cardView(run: any, classId: string, cardId: string, gain: number): any
	local card = AbilityCardDefinitions.Get(cardId) :: any
	local level = 0
	for _, unit in run.Units do
		for _, entry in unit.Cards do
			if unit.ClassId == classId and entry.CardId == cardId then
				level = entry.Level
			end
		end
	end
	local max = AbilityCardDefinitions.MaxLevelFor(card)
	local about = AbilityCardDefinitions.Describe(card, math.clamp(level + gain, 1, max), if level > 0 and gain > 0 then level else nil)
	local footer: string? = nil
	if card.Excludes and #card.Excludes > 0 then
		local names = {}
		for _, id in card.Excludes do
			local other = AbilityCardDefinitions.Get(id)
			table.insert(names, if other then other.Name else id)
		end
		footer = "호환 불가: " .. table.concat(names, ", ")
	end
	return { Id = card.Id, Name = card.Name, Grade = card.Grade, ClassId = card.ClassId, Tags = card.Tags, Art = card.Art, Level = level, MaxLevel = max, Description = about, Footer = footer }
end

-- 테마 상성 한 줄(RichText)
local ATTR_ORDER = { "Physical", "Fire", "Water", "Nature", "Arcane", "Holy", "Dark", "Curse" }
local function affinityLine(theme: any): string
	local weak, tough = {}, {}
	for _, attr in ATTR_ORDER do
		local value = theme.Affinity[attr]
		if value then
			table.insert(if value > 0 then weak else tough, BattleSkills.ATTR_NAMES[attr])
		end
	end
	if #weak + #tough == 0 then
		return "상성 없음"
	end
	return string.format('<font color="#%s">약점 %s</font>   내성 %s', GOLD:ToHex(), table.concat(weak, " · "), if #tough > 0 then table.concat(tough, " · ") else "없음")
end

-- 직업이 그 테마에서 유리한가(+) 불리한가(−): 피해를 주는 스킬들의 상성 평균
local function edge(classId: string, theme: any): number
	local sum, count = 0, 0
	for _, skill in BattleSkills.ForClass(classId :: any) do
		if skill.Damage > 0 then
			local of = theme.Affinity
			-- 연금술사 던지기는 병을 골라 던지니 가장 잘 듣는 병으로 센다
			sum += if skill.Id == "Throw" then math.max(of.Fire or 0, of.Nature or 0, of.Water or 0) else of[BattleSkills.AttrOf(skill)] or 0
			count += 1
		end
	end
	return if count > 0 then sum / count else 0
end
local function edgeText(classId: string, theme: any): (string, Color3)
	local value = edge(classId, theme)
	if value >= 0.08 then
		return "유리", GOLD
	elseif value <= -0.08 then
		return "불리", RED
	end
	return "", MUTED
end

local function plain(about: string): string
	return (about:gsub("[%[%]`]", ""))
end

-- 편성을 종류별로 모은다: { { Def, Count } } (나오는 순서대로)
local function foes(encounter: any): { { Def: any, Count: number } }
	local out, at = {}, {}
	for _, id in encounter.Enemies do
		if not at[id] then
			at[id] = { Def = EnemyDefinitions.Get(id), Count = 0 }
			table.insert(out, at[id])
		end
		at[id].Count += 1
	end
	return out
end

-- 유물 설명을 적고 높이를 돌려준다. 색은 둘만: 수치는 금색, 대가(Cost) 줄은 붉은색
local COST = "#ef6a58"
local function relicAbout(parent: Instance, id: string, x: number, y: number, w: number, size: number, props: { [string]: any }?): number
	local relic = RelicDefinitions.Get(id) :: any
	local rows, count = RelicDefinitions.Describe(relic):split("\n"), 0
	for index, row in rows do
		local wrapped, lines = InkUi.Wrap(row, w, size, Enum.Font.GothamMedium)
		rows[index] = if relic.Cost and index == #rows then string.format('<font color="%s">%s</font>', COST, plain(wrapped)) else InkUi.Figures(plain(wrapped), "#ecba4e")
		count += lines
	end
	local h = count * math.ceil(size * 1.27)
	local base: { [string]: any } = { TextSize = size, RichText = true, TextYAlignment = TOP, TextColor3 = BONE }
	for key, value in props or {} do
		base[key] = value
	end
	text(parent, table.concat(rows, "\n"), x, y, w, h, base)
	return h
end

-- 보스 유물은 이름도 금색
local function relicName(parent: Instance, id: string, x: number, y: number, w: number, size: number, props: { [string]: any }?)
	local relic = RelicDefinitions.Get(id) :: any
	local base: { [string]: any } = { Font = BLACK, TextSize = size, TextColor3 = if relic.Tier >= 2 then GOLD else BONE }
	for key, value in props or {} do
		base[key] = value
	end
	-- 좁은 칸(상점 줄)에서 긴 이름은 글자를 줄여 한 줄에
	local name, fit = InkUi.Fit(relic.Name, w, size * 1.15, size, 11, base.Font)
	base.TextSize = fit
	text(parent, name, x, y, w, size + 6, base)
end

-- 유물 그림(그림이 없으면 이름 첫 글자)
local function relicIcon(parent: Instance, id: string, x: number, y: number, size: number, props: { [string]: any }?): GuiObject
	local relic = RelicDefinitions.Get(id) :: any
	local base: { [string]: any } = { ImageColor3 = if relic.Tier >= 2 then GOLD else BONE }
	for key, value in props or {} do
		base[key] = value
	end
	return InkUi.Icon(parent, "유물_" .. id, x, y, size, relic.Name:sub(1, 3), base)
end

function TowerUi:_untip()
	if self.tip then
		self.tip:Destroy()
		self.tip = nil
	end
end

-- 올리면 draw 가 그린 판을 띄우고, 벗어나면 지운다
function TowerUi:_hover(gui: GuiObject, draw: () -> Frame)
	gui.MouseEnter:Connect(function()
		self:_untip()
		self.tip = draw()
	end)
	gui.MouseLeave:Connect(function()
		self:_untip()
	end)
end

-- 유물들의 그림·이름·설명을 한 판에(여섯 개마다 한 단, 많아야 세 단). bottom = 판 아래 끝
local TIP_W, TIP_ICON, TIP_PAD = 254, 36, 14
function TowerUi:_relicTip(ids: { string }, x: number, bottom: number): Frame
	local cols = math.clamp(math.ceil(#ids / 6), 1, 3)
	local tip = make("Frame", { Name = "Tip", BackgroundColor3 = INK, ZIndex = 60 }, self.page)
	make("UIStroke", { Color = BONE, Thickness = 1.5 }, tip)
	local y = TIP_PAD
	for first = 1, #ids, cols do
		local tall = TIP_ICON
		for index = first, math.min(first + cols - 1, #ids) do
			local left = TIP_PAD + (index - first) * (TIP_W + TIP_PAD)
			relicIcon(tip, ids[index], left, y, TIP_ICON)
			left += TIP_ICON + 10
			relicName(tip, ids[index], left, y - 3, TIP_W - TIP_ICON - 10, 15)
			tall = math.max(tall, 20 + relicAbout(tip, ids[index], left, y + 20, TIP_W - TIP_ICON - 10, 14))
		end
		y += tall + 12
	end
	local w, h = TIP_PAD + cols * (TIP_W + TIP_PAD), y - 12 + TIP_PAD
	tip.Size = UDim2.fromOffset(w, h)
	tip.Position = UDim2.fromOffset(math.min(x, X + W - w), bottom - h)
	return tip
end

-- 들어오는 움직임: (dx, dy) 만큼 떨어진 곳에서 제자리로
function TowerUi:_slideIn(gui: GuiObject, order: number, dx: number, dy: number)
	if not self.fresh then
		return
	end
	local home = gui.Position
	gui.Position = home + UDim2.fromOffset(dx, dy)
	InkUi.Tween(gui, 0.32, { Position = home }, (order - 1) * 0.06)
end

function TowerUi:_title(body: Instance, title: string)
	text(body, title, X, TOP_Y, 500, 30, { Font = BLACK, TextSize = 24, TextColor3 = BONE })
end

--=== 통째로 다시 그리기 ===--

function TowerUi:_render()
	if not self.open or not self.packet then
		return
	end
	if self.page then
		self.page:Destroy()
	end
	self.tip = nil
	local page = make("Frame", { Name = "Page", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1 }, self.canvas)
	self.page = page
	local run = self.packet.Run
	-- 내용이 바뀌었을 때만 들어오는 움직임을 건다
	local offer = run and run.Offers[1]
	local sig = table.concat({
		self.tab,
		self.deck or "",
		self.info or "",
		tostring(self.relics),
		tostring(self.picking),
		if run then run.Phase .. run.Floor .. "/" .. #run.Offers else "",
		if offer then tostring(offer.Picks[1].CardId or offer.Picks[1].Id) else "",
		tostring(self.ended ~= nil),
	}, "|")
	self.fresh = sig ~= self.sig
	self.sig = sig

	self:_head(page, run)
	if self.tab == "Gear" then
		GearUi.Render(page, self.packet, self.gear, function(request: any)
			self:Send(request)
		end, function()
			self:_render()
		end)
		return
	end
	if not run then
		self:_tower(page)
		if self.info then
			self:_info(page, 572)
		elseif self.ended then
			self:_result(page)
		elseif self.picking then
			self:_odds(page)
		else
			self:_start(page)
		end
		return
	end
	self:_map(page, run)
	self:_relics(page, run)
	self:_party(page, run)
	if self.relics then
		self:_relicList(page, run)
	elseif self.info then
		self:_info(page, 430)
	elseif self.deck then
		self:_deck(page, run)
	elseif run.Phase == "Map" then
		self:_rooms(page, run)
	elseif run.Phase == "Reward" then
		self:_reward(page, run)
	elseif run.Phase == "Battle" then
		self:_battle(page, run)
	elseif run.EventId then
		self:_event(page, run)
	elseif run.Stock then
		self:_shop(page, run)
	else
		self:_rest(page, run)
	end
end

function TowerUi:_head(page: Instance, run: any)
	local inGear = self.tab == "Gear"
	local function corner(label: string, right: number, w: number, onClick: () -> (), color: Color3?)
		button(page, label, right - w, 34, w, 32, onClick, { Name = "Top_" .. label, TextSize = 14, TextColor3 = color or BONE })
	end
	corner("닫기", 1240, 70, function()
		self:SetOpen(false)
	end)
	corner(if inGear then "탑" else "장비", 1160, 70, function()
		self.tab = if inGear then "Tower" else "Gear"
		self:_render()
	end)
	local message = self.packet.Message
	if inGear or not run then
		text(page, if inGear then "장비" else "탑", 40, 24, 300, 50, { Font = BLACK, TextSize = 40, TextColor3 = BONE })
		text(page, message or "", X, 38, 600, 24, { TextColor3 = RED, TextSize = 15 })
		return
	end
	corner(if self.giveUp then "정말 포기하겠습니까?" else "포기하기", 1080, if self.giveUp then 156 else 92, function()
		if self.giveUp then
			self:Send({ Op = "GiveUp" })
		else
			self.giveUp = true
			self:_render()
		end
	end, if self.giveUp then RED else MUTED)
	text(page, if run.Floor == 0 then "탑 입구" else run.Floor .. "층", X, 24, 260, 50, { Font = BLACK, TextSize = 44, TextColor3 = BONE })
	local room = TowerMap.Room(TowerRun.Map(run), run.Floor, run.Lane)
	if room then
		text(page, TowerDefinitions.Theme(run.Floor).Name, X + 150, 28, 160, 20, { TextSize = 15, TextColor3 = MUTED })
		text(page, TowerMap.NAMES[room.Kind], X + 150, 46, 160, 24, { TextSize = 19, TextColor3 = BODY, Font = BOLD })
	end
	InkUi.Icon(page, "프론", X + 310, 32, 34, "●", { ImageColor3 = GOLD })
	text(page, tostring(run.Coin), X + 350, 30, 120, 38, { Font = BLACK, TextSize = 26, TextColor3 = GOLD })
	local trials = run.Trials or {}
	if #trials > 0 then
		local tag = text(page, string.format("시련 %d · 별 %d", #trials, TrialDefinitions.Stars(trials)), X + 415, 32, 108, 36, { Name = "Trials", Font = BOLD, TextSize = 16, TextColor3 = RED, Active = true })
		self:_hover(tag, function()
			return self:_trialTip(trials, X + 430, 74)
		end)
	end
	text(page, message or run.Note or "", X, 80, W, 22, { TextSize = 15, TextColor3 = if message then RED else GOLD })
end

-- 지금까지 고른 시련의 이름·설명
function TowerUi:_trialTip(ids: { string }, x: number, y: number): Frame
	local w, tall = 380, 12
	local tip = make("Frame", { Name = "Tip", Position = UDim2.fromOffset(x, y), BackgroundColor3 = INK, ZIndex = 60 }, self.page)
	make("UIStroke", { Color = BONE, Thickness = 1.5 }, tip)
	for _, id in ids do
		local trial = TrialDefinitions.Get(id) :: any
		text(tip, trial.Name, 14, tall, w - 90, 20, { Font = BOLD, TextSize = 15, TextColor3 = BONE, ZIndex = 61 })
		text(tip, "별 " .. trial.Stars, w - 70, tall, 56, 20, { TextSize = 14, TextColor3 = GOLD, TextXAlignment = RIGHT, ZIndex = 61 })
		text(tip, trial.Description, 14, tall + 20, w - 28, 36, { TextSize = 14, TextWrapped = true, TextYAlignment = TOP, ZIndex = 61 })
		tall += 60
	end
	tip.Size = UDim2.fromOffset(w, tall)
	return tip
end

--=== 왼쪽 지도 ===--

function TowerUi:_map(page: Instance, run: any)
	local map = TowerRun.Map(run)
	local choosing = run.Phase == "Map"
	local act = TowerDefinitions.Act(math.clamp(run.Floor + (if choosing then 1 else 0), 1, TowerMap.FLOORS))
	local first = (act - 1) * TowerMap.ACT + 1
	local last = math.min(TowerMap.FLOORS, first + TowerMap.ACT - 1)
	text(page, TowerDefinitions.THEMES[act].Name, 40, 22, 300, 36, { Font = BLACK, TextSize = 30, TextColor3 = BONE })
	text(page, if first == last then first .. "층" else string.format("%d – %d층", first, last), 40, 58, 300, 20, { TextSize = 14, TextColor3 = MUTED })
	text(page, affinityLine(TowerDefinitions.THEMES[act]), 130, 58, 260, 20, { Name = "Affinity", TextSize = 14, TextColor3 = MUTED, RichText = true })

	-- 탑 전체에서 지금 어디쯤: 테마마다 한 마디(아래 → 위)
	local top = MAP_BOTTOM
	for index = 1, #TowerDefinitions.THEMES do
		local floors = if index == #TowerDefinitions.THEMES then TowerMap.FLOORS - (index - 1) * TowerMap.ACT else TowerMap.ACT
		local h = floors * 10
		local y = top - h
		top = y - 5
		local done = math.clamp((run.Floor - (index - 1) * TowerMap.ACT) / floors, 0, 1)
		InkUi.Line(page, 40, y, 7, h, BONE, 0.82)
		if done > 0 then
			InkUi.Line(page, 40, y + h * (1 - done), 7, h * done, BONE, if index == act then 0 else 0.4)
		end
	end

	local function at(room: any, floor: number): (number, number)
		return MAP_X + (room.Lane - 1) * LANE + NODE / 2, MAP_BOTTOM - (floor - first) * STEP - NODE / 2
	end
	-- 지금 자리에서 닿는 방
	local here = TowerMap.Room(map, run.Floor, run.Lane)
	local reach: { [any]: boolean } = {}
	local front = TowerMap.Next(map, run.Floor, run.Lane)
	for floor = run.Floor + 1, last do
		local above = {}
		for _, room in front do
			if not reach[room] then
				reach[room] = true
				for _, up in TowerMap.Next(map, floor, room.Lane) do
					table.insert(above, up)
				end
			end
		end
		front = above
	end
	for floor = first, last - 1 do
		for _, room in map[floor] do
			for _, up in TowerMap.Next(map, floor, room.Lane) do
				local x1, y1 = at(room, floor)
				local x2, y2 = at(up, floor + 1)
				local now = choosing and room == here
				local live = (room == here or reach[room]) and reach[up]
				InkUi.Link(page, x1, y1, x2, y2, if now then 3 else 1.5, if now then RED else BONE, if now then 0 elseif live then 0.6 else 0.9)
			end
		end
	end
	for floor = first, last do
		text(page, tostring(floor), 62, MAP_BOTTOM - (floor - first) * STEP - NODE, 34, NODE, { TextSize = 14, TextColor3 = if floor == run.Floor then BONE else MUTED, TextXAlignment = RIGHT })
		for _, room in map[floor] do
			local x, y = at(room, floor)
			local go = choosing and floor == run.Floor + 1 and reach[room]
			local isHere = room == here
			local alpha = if isHere or reach[room] then 0 else 0.72
			local size = if room.Kind == "Boss" then NODE + 12 else NODE
			local node = make("TextButton", {
				Name = string.format("Room%d_%d", floor, room.Lane),
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromOffset(x, y),
				Size = UDim2.fromOffset(size, size),
				BackgroundColor3 = if isHere then BONE else INK,
				Text = "",
				AutoButtonColor = false,
				Active = go == true,
				ZIndex = 3,
			}, page)
			local stroke = make("UIStroke", { Color = if go then RED else BONE, Thickness = if go then 3 else 1.5, Transparency = if go then 0 else math.max(alpha, 0.35), ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, node)
			InkUi.Icon(node, "방_" .. room.Kind, 4, 4, size - 8, ROOM_LETTER[room.Kind], { ImageColor3 = if isHere then INK else BONE, ImageTransparency = alpha })
			if go then
				node.MouseEnter:Connect(function()
					stroke.Thickness = 5
				end)
				node.MouseLeave:Connect(function()
					stroke.Thickness = 3
				end)
				node.Activated:Connect(function()
					self:_enter(room)
				end)
			end
		end
	end
end

function TowerUi:_enter(room: any)
	self.entering = true
	self.deck, self.info, self.relics = nil, nil, false -- 보던 목록이 새 방을 가리지 않게
	self:Send({ Op = "Enter", Index = room.Lane })
end

--=== 아래: 유물과 파티 ===--

-- 유물 줄(파티 공용): 칸을 끝까지 채우고 못 들어간 것만 맨 끝 "+n". 왼쪽 단추나 +n 을 누르면 전체 목록(사용자 2026-12-19)
local RELIC_Y, RELIC_SIZE, RELIC_STEP, RELIC_LEFT = 555, 32, 42, X + 86
function TowerUi:_relics(page: Instance, run: any)
	local count = #run.Relics
	if count == 0 then
		return
	end
	local function all()
		self.deck, self.info, self.relics = nil, nil, not self.relics
		self:_render()
	end
	button(page, "유물 " .. count, X, RELIC_Y, 74, RELIC_SIZE, all, { Name = "AllRelics", TextSize = 14, BackgroundColor3 = if self.relics then LIT else PLATE })
	local room = (X + W - RELIC_LEFT) // RELIC_STEP
	local shown = if count > room then room - 1 else count
	for index = 1, shown do
		local id, x = run.Relics[index], RELIC_LEFT + (index - 1) * RELIC_STEP
		local icon = relicIcon(page, id, x, RELIC_Y, RELIC_SIZE)
		icon.Active = true
		self:_hover(icon, function()
			return self:_relicTip({ id }, x, RELIC_Y - 8)
		end)
	end
	if count > shown then
		local x = RELIC_LEFT + shown * RELIC_STEP
		local more = button(page, "+" .. (count - shown), x, RELIC_Y, X + W - x, RELIC_SIZE, all, { Name = "MoreRelics", TextSize = 15 })
		self:_hover(more, function()
			return self:_relicTip(table.move(run.Relics, shown + 1, count, 1, {}), X, RELIC_Y - 8)
		end)
	end
	for _, y in { 550, 593 } do
		InkUi.Line(page, X, y, W, 1, BONE, 0.6)
	end
end

-- 가진 유물 전부(두 줄로, 넘치면 굴린다)
function TowerUi:_relicList(page: Instance, run: any)
	self:_title(page, "유물 " .. #run.Relics)
	button(page, "닫기", X + W - 104, TOP_Y, 104, 32, function()
		self.relics = false
		self:_render()
	end, { Name = "RelicsBack", TextSize = 14 })
	local list = InkUi.Scroller(page, X, TOP_Y + 46, W, 388)
	local w, y = (W - 18 - 12) / 2, 2
	for first = 1, #run.Relics, 2 do
		local boxes, tall = {}, 76
		for index = first, math.min(first + 1, #run.Relics) do
			local id = run.Relics[index]
			local box = plate(list, 2 + (index - first) * (w + 12), y, w, tall, nil, { Name = "Relic_" .. id })
			relicIcon(box, id, 12, 12, 52)
			relicName(box, id, 78, 10, w - 90, 18)
			tall = math.max(tall, 38 + relicAbout(box, id, 78, 38, w - 90, 15) + 12)
			table.insert(boxes, box)
		end
		for _, box in boxes do
			box.Size = UDim2.fromOffset(w, tall)
		end
		y += tall + 10
	end
	list.CanvasSize = UDim2.fromOffset(0, y)
end

function TowerUi:_party(page: Instance, run: any)
	local w = (W - 3 * 12) / 4
	for index, unit in run.Units do
		local picked = self.deck == unit.ClassId
		local box = plate(page, X + (index - 1) * (w + 12), 602, w, 80, function()
			self.deck, self.info, self.relics = if picked then nil else unit.ClassId, nil, false
			self:_render()
		end, { Name = "Unit_" .. unit.ClassId, BackgroundColor3 = if picked then LIT else PLATE })
		local low = unit.Hp < 0.35
		text(box, className(unit.ClassId), 12, 8, w - 80, 22, { Font = BLACK, TextSize = 17, TextColor3 = BONE })
		text(box, string.format("카드 %d", #unit.Cards), w - 82, 8, 70, 22, { TextSize = 13, TextColor3 = MUTED, TextXAlignment = RIGHT })
		InkUi.Bar(box, 12, 40, w - 24, 10, unit.Hp, if low then RED else BODY)
		-- 전투에 들고 들어가는 값 그대로(TowerRun.Members: 탑 안에서는 장비가 안 듣는다)
		local full = Gear.Sheet(unit.ClassId).Health
		text(box, string.format("체력 %d / %d", math.max(1, math.floor(full * unit.Hp + 0.5)), full), 12, 55, w - 24, 18, { TextSize = 13, TextColor3 = if low then RED else MUTED })
	end
end

--=== 지도 단계: 갈 방 ===--

function TowerUi:_rooms(page: Instance, run: any)
	local rooms = TowerRun.NextRooms(run)
	local y = TOP_Y + 8
	for index, room in rooms do
		local row = plate(page, X, y, W, 96, function()
			self:_enter(room)
		end, { Name = "Go" .. room.Lane })
		InkUi.Icon(row, "방_" .. room.Kind, 18, 16, 64, ROOM_LETTER[room.Kind])
		text(row, TowerMap.NAMES[room.Kind], 108, 18, 400, 34, { Font = BLACK, TextSize = 26, TextColor3 = BONE })
		text(row, ROOM_GAIN[room.Kind], 108, 54, 300, 24, { TextSize = 16 })
		local encounter = TowerRun.Peek(run, room)
		if encounter then
			-- 나올 적: 몸 색 조각(큰 놈은 크게) + 이름
			local names, left = {}, W - 22
			for _, foe in foes(encounter) do
				table.insert(names, if foe.Count > 1 then string.format("%s %d", foe.Def.Name, foe.Count) else foe.Def.Name)
				for _ = 1, foe.Count do
					local size = if foe.Def.Scale or foe.Def.Behavior == "Boss" then 34 else 20
					InkUi.Line(row, left - size, 52 - size, size, size, foe.Def.Color, 0)
					left -= size + 6
				end
			end
			-- 층이 오를수록 커지는 체력 배율(부위 보스는 따로 정한 값이라 안 적는다)
			if run.Floor + 1 < TowerMap.FLOORS then
				table.insert(names, string.format("체력 ×%.1f", encounter.HealthScale))
			end
			text(row, table.concat(names, " · "), W - 422, 60, 400, 22, { TextSize = 14, TextColor3 = MUTED, TextXAlignment = RIGHT })
		end
		self:_slideIn(row, index, 26, 0)
		y += 110
	end
end

--=== 보상 ===--

-- 카드를 그림째로 늘어놓는다(한 줄에 cols 장, 넘치면 굴린다). levels = 고르면 오르는 레벨(0 = 보기만)
local function cardGrid(page: Instance, x: number, y: number, w: number, h: number, cols: number, cards: { any }, levels: number, onClick: ((any) -> ())?)
	local gap = 14
	local cw = math.floor((w - 24 - (cols - 1) * gap) / cols)
	local ch = math.floor(cw * 830 / 512)
	local list = InkUi.Scroller(page, x, y, w, h, math.ceil(#cards / cols) * (ch + gap) + gap)
	for index, card in cards do
		InkUi.Card(list, card, 6 + (index - 1) % cols * (cw + gap), gap + (index - 1) // cols * (ch + gap), cw, {
			Owner = className(card.ClassId),
			Gain = levels,
			TipLeft = (index - 1) % cols >= cols / 2,
			OnClick = if onClick then function()
				onClick(card)
			end else nil,
		})
	end
end

local function gain(run: any): number
	return if TowerRun.HasRelic(run, "BrokenCrown") then 2 else 1
end

-- 교대: 위에서 나갈 유닛, 아래에서 들어올 유닛을 누른다. 다음 테마의 상성을 같이 보여 준다
function TowerUi:_swap(page: Instance, run: any, offer: any)
	local theme = TowerDefinitions.Theme(run.Floor + 1)
	self:_title(page, "편성 교체")
	text(page, string.format("다음은 %s   %s", theme.Name, affinityLine(theme)), X + 130, TOP_Y + 4, W - 80, 24, { TextSize = 16, TextColor3 = BODY, RichText = true })
	local function cell(classId: string, x: number, y: number, w: number, on: boolean, note: string, act: (() -> ())?)
		local box = plate(page, x, y, w, 66, act, { Name = "Swap_" .. classId, BackgroundColor3 = if on then BONE else PLATE })
		text(box, className(classId), 12, 10, w - 60, 24, { Font = BLACK, TextSize = 16, TextColor3 = if on then INK elseif act then BONE else MUTED })
		text(box, note, 12, 36, w - 24, 18, { TextSize = 13, TextColor3 = if on then InkUi.PAPER_INK else MUTED })
		local label, color = edgeText(classId, theme)
		text(box, label, w - 58, 10, 46, 24, { Font = BOLD, TextSize = 14, TextColor3 = if on then INK else color, TextXAlignment = RIGHT })
	end
	local y = TOP_Y + 44
	text(page, "제거할 유닛", X, y, 200, 22, { TextSize = 15, TextColor3 = MUTED })
	local w = (W - 3 * 10) / 4
	for index, unit in run.Units do
		local on = self.leaving == unit.ClassId
		cell(unit.ClassId, X + (index - 1) * (w + 10), y + 28, w, on, string.format("카드 %d", #unit.Cards), function()
			self.leaving = if on then nil else unit.ClassId
			self:_render()
		end)
	end
	y += 118
	text(page, "추가할 유닛", X, y, 200, 22, { TextSize = 15, TextColor3 = MUTED })
	text(page, "제거한 유닛이 보유한 카드 수만큼 같은 등급·레벨로 새 카드를 선택합니다.", X + 110, y + 1, W - 110, 20, { TextSize = 14, TextColor3 = MUTED, TextXAlignment = RIGHT })
	for index, pick in offer.Picks do
		cell(pick.ClassId, X + (index - 1) % 4 * (w + 10), y + 28 + (index - 1) // 4 * 74, w, false, PartyBalance.ROLES[pick.ClassId] or "", if self.leaving then function()
			if os.clock() - (self.takenAt or 0) < 0.4 then
				return
			end
			self.takenAt = os.clock()
			self:Send({ Op = "Pick", Index = index, Out = self.leaving })
			self.leaving = nil
		end else nil)
	end
	button(page, "출발", X + W - 190, TOP_Y + 420, 190, 38, function()
		self.leaving = nil
		self:Send({ Op = "Skip" })
	end, { Name = "Skip", TextColor3 = MUTED })
end

-- 카드 고르기: 교대로 들어온 유닛이 나간 유닛의 카드 몫(등급·레벨)을 하나씩 고른다
local GRADE_NAMES = { Essential = "필수", Rare = "희귀", Common = "일반" }
function TowerUi:_trade(page: Instance, run: any, offer: any)
	local slot = offer.Slots[1]
	self:_title(page, string.format("%s 카드 선택", className(offer.ClassId)))
	local left = {}
	for _, s in offer.Slots do
		table.insert(left, string.format("%s Lv%d", GRADE_NAMES[s.Grade] or s.Grade, s.Level))
	end
	text(page, string.format("남은 카드 %d장: %s", #offer.Slots, table.concat(left, " · ")), X + 220, TOP_Y + 6, W - 220, 22, { TextSize = 14, TextColor3 = MUTED, TextXAlignment = RIGHT, TextTruncate = Enum.TextTruncate.AtEnd })
	local note = if offer.Grade ~= slot.Grade then string.format(" (%s 카드가 부족해 %s 카드에서)", GRADE_NAMES[slot.Grade], GRADE_NAMES[offer.Grade]) else ""
	text(page, string.format("%s 카드 한 장을 Lv%d로 고르세요%s", GRADE_NAMES[slot.Grade] or slot.Grade, slot.Level, note), X, TOP_Y + 34, W, 22, { TextSize = 16, TextColor3 = BODY })
	local views = {}
	for _, pick in offer.Picks do
		table.insert(views, cardView(run, pick.ClassId, pick.CardId, slot.Level))
	end
	cardGrid(page, X, TOP_Y + 64, W, 372, 4, views, slot.Level, function(card: any)
		if os.clock() - (self.takenAt or 0) < 0.4 then
			return
		end
		self.takenAt = os.clock()
		for index, pick in offer.Picks do
			if pick.CardId == card.Id then
				self:Send({ Op = "Pick", Index = index })
			end
		end
	end)
end

-- 시련: 셋 중 하나를 고르거나 그냥 간다. 고르면 끝까지 이어지고 50층 전리품이 좋아진다
function TowerUi:_trial(page: Instance, run: any, offer: any)
	self:_title(page, "시련")
	local function loot(extra: number): string
		local luck, chests = TowerRun.LootLuck(run, extra)
		return string.format("상자 %d개 · 전설 %.0f%%", chests, TowerRewardDefinitions.LootChance("Legendary", luck) * 100)
	end
	text(page, "시련은 선택사항입니다.", X + 80, TOP_Y + 4, W - 80, 24, { TextSize = 15, TextColor3 = BODY })
	text(page, string.format("지금 전리품   별 %d   %s", TrialDefinitions.Stars(run.Trials), loot(0)), X, TOP_Y + 36, W, 24, { TextSize = 16, TextColor3 = GOLD })
	for index, pick in offer.Picks do
		local trial = TrialDefinitions.Get(pick.Id) :: any
		local row = plate(page, X, TOP_Y + 72 + (index - 1) * 104, W, 92, function()
			if os.clock() - (self.takenAt or 0) < 0.4 then
				return
			end
			self.takenAt = os.clock()
			self:Send({ Op = "Pick", Index = index })
		end, { Name = "Pick" .. index })
		text(row, trial.Name, 22, 12, 420, 32, { Font = BLACK, TextSize = 24, TextColor3 = BONE })
		text(row, trial.Description, 22, 48, 540, 32, { TextSize = 16, TextWrapped = true })
		text(row, "별 +" .. trial.Stars, W - 242, 12, 220, 32, { Font = BLACK, TextSize = 22, TextColor3 = GOLD, TextXAlignment = RIGHT })
		text(row, loot(trial.Stars), W - 242, 48, 220, 28, { TextSize = 15, TextColor3 = GOLD, TextXAlignment = RIGHT })
		self:_slideIn(row, index, 26, 0)
	end
	button(page, "이대로 출발한다.", X + W - 190, TOP_Y + 396, 190, 38, function()
		self:Send({ Op = "Skip" })
	end, { Name = "Skip", TextColor3 = MUTED })
end

function TowerUi:_reward(page: Instance, run: any)
	local offer = run.Offers[1]
	if offer.Kind == "Swap" then
		self:_swap(page, run, offer)
		return
	elseif offer.Kind == "Trade" then
		self:_trade(page, run, offer)
		return
	elseif offer.Kind == "Trial" then
		self:_trial(page, run, offer)
		return
	end
	local _, chests = TowerRun.LootLuck(run)
	self:_title(
		page,
		if offer.Kind == "Card"
			then (if offer.Grade == "Essential" then "필수 카드" elseif offer.Grade == "Rare" then "희귀 카드" else "카드")
			elseif offer.Kind == "Relic" then (if (offer.Tier or 1) >= 2 then "보스 유물" else "유물")
			else string.format("전리품 %d / %d", chests - #run.Offers + 1, chests)
	)
	-- 주인공 없이 네 명 + 네 번째 의자면 다섯 장
	local count = #offer.Picks
	local gap = if count >= 5 then 13 else 24
	local w = if offer.Kind ~= "Card" then 250 elseif count >= 5 then 153 elseif count >= 4 then 187 else 212
	local x = X + (W - (w * count + gap * (count - 1))) / 2
	local y = TOP_Y + 40
	for index, pick in offer.Picks do
		local left = x + (index - 1) * (w + gap)
		local function take()
			-- 두 번 눌러 다음 보상까지 집지 않게
			if os.clock() - (self.takenAt or 0) < 0.4 then
				return
			end
			self.takenAt = os.clock()
			self:Send({ Op = "Pick", Index = index })
		end
		if offer.Kind == "Card" then
			local paper = InkUi.Card(page, cardView(run, pick.ClassId, pick.CardId, gain(run)), left, y, w, { Owner = className(pick.ClassId), Gain = gain(run), OnClick = take, TipLeft = index > count / 2 })
			if self.fresh then
				-- 더미에서 뽑혀 나오듯 아래 오른쪽에서 기울어 들어와 펴진다
				paper.Position, paper.Rotation = UDim2.new(0.5, 260 - index * 40, 0.5, 420), 24
				InkUi.Tween(paper, 0.42, { Position = UDim2.fromScale(0.5, 0.5), Rotation = 0 }, (index - 1) * 0.09)
			end
			continue
		end
		local box = plate(page, left, y, w, 340, take, { Name = "Pick" .. index })
		if offer.Kind == "Relic" then
			relicIcon(box, pick.Id, (w - 108) / 2, 26, 108)
			relicName(box, pick.Id, 16, 152, w - 32, 20, { TextXAlignment = CENTER })
			relicAbout(box, pick.Id, 20, 194, w - 40, 16, { TextXAlignment = CENTER })
		else
			GearUi.Describe(box, ItemCatalog.Get(pick.Id) :: any, 20, 20, w - 40)
		end
		self:_slideIn(box, index, 0, 30)
	end
	if offer.Kind == "Loot" then
		return
	end
	local price = TowerRun.RerollPrice(run)
	button(page, if price == 0 then "다시 뽑기 · 0 프론" else string.format("다시 뽑기 · %d 프론", price), X + W / 2 - 196, TOP_Y + 396, 190, 38, if run.Coin >= price and TrialDefinitions.Sum(run.Trials, "NoReroll") == 0 then function()
		self:Send({ Op = "Reroll" })
	end else nil, { Name = "Reroll" })
	button(page, "보상 포기", X + W / 2 + 6, TOP_Y + 396, 190, 38, function()
		self:Send({ Op = "Skip" })
	end, { Name = "Skip", TextColor3 = MUTED })
end

--=== 쉼터 · 상점 · 사건 · 싸움 ===--

function TowerUi:_leave(page: Instance, label: string)
	button(page, label, X + W - 190, TOP_Y + 396, 190, 38, function()
		self:Send({ Op = "Choose", Choice = { Kind = "Leave" } })
	end, { Name = "Leave" })
end

function TowerUi:_rest(page: Instance, run: any)
	self:_title(page, "쉼터")
	local y, left = TOP_Y + 40, 236
	local blocked = TowerRun.HasRelic(run, "BlackHeart")
	local heal = TowerRun.RestHeal(run) * 100
	local box = plate(page, X, y, left, 340, if blocked then nil else function()
		self:Send({ Op = "Choose", Choice = { Kind = "Heal" } })
	end, { Name = "Heal" })
	InkUi.Icon(box, "방_Rest", (left - 120) / 2, 44, 120, "휴식함", { ImageTransparency = if blocked then 0.6 else 0 })
	text(box, "휴식", 0, 190, left, 34, { Font = BLACK, TextSize = 24, TextColor3 = if blocked then MUTED else BONE, TextXAlignment = CENTER })
	text(box, if blocked then "검은 숯 유물로 인해\n회복할 수 없습니다." else string.format("유닛 전체 체력 회복. (%d%%)", math.floor(heal + 0.5)), 16, 232, left - 32, 44, { TextSize = 15, TextXAlignment = CENTER, TextYAlignment = TOP, TextWrapped = true })

	local lx, lw = X + left + 24, W - left - 24
	text(page, "선택한 카드의 레벨 +1", lx, y, 400, 24, { Font = BOLD, TextSize = 17, TextColor3 = BONE })
	local rows = {}
	for _, unit in run.Units do
		for _, entry in unit.Cards do
			local card = cardView(run, unit.ClassId, entry.CardId, 1)
			if card.Level < card.MaxLevel then
				table.insert(rows, card)
			end
		end
	end
	cardGrid(page, lx, y + 28, lw, 314, 3, rows, 1, function(card: any)
		self:Send({ Op = "Choose", Choice = { Kind = "Train", ClassId = card.ClassId, CardId = card.Id } })
	end)
	if #rows == 0 then
		text(page, "올릴 카드가 없음", lx, y + 38, 400, 24, { TextColor3 = MUTED })
	end
	self:_leave(page, "출발하기")
end

function TowerUi:_shop(page: Instance, run: any)
	self:_title(page, "상점")
	local y, cw, gap = TOP_Y + 42, 172, 14
	local cards, others = 0, 0
	for index, entry in run.Stock do
		local price = TowerRun.Price(run, entry)
		local can = not entry.Sold and run.Coin >= price
		local buy = if can
			then function()
				self:Send({ Op = "Choose", Choice = { Kind = "Buy", Index = index } })
			end
			else nil
		local tag = if entry.Sold then "재고 소진" else "프론 " .. price
		local ink = if entry.Sold then MUTED elseif can then GOLD else RED
		if entry.Kind == "Card" then
			local x = X + cards * (cw + gap)
			cards += 1
			local paper = InkUi.Card(page, cardView(run, entry.ClassId, entry.CardId, gain(run)), x, y, cw, { Owner = className(entry.ClassId), Gain = gain(run), OnClick = buy })
			if not can then
				make("Frame", { Name = "Shade", Size = UDim2.fromScale(1, 1), BackgroundColor3 = INK, BackgroundTransparency = if entry.Sold then 0.2 else 0.55, ZIndex = 8 }, paper)
			end
			text(page, tag, x, y + cw * 830 / 512 + 8, cw, 24, { Font = BLACK, TextSize = 18, TextColor3 = ink, TextXAlignment = CENTER })
			continue
		end
		local x, h = X + 3 * (cw + gap) + 6, 100
		local w = X + W - x
		local box = plate(page, x, y + others * (h + 12), w, h, buy, { Name = "Buy" .. index })
		others += 1
		local faded = { ImageTransparency = if entry.Sold then 0.6 else 0 }
		if entry.Kind == "Relic" then
			relicIcon(box, entry.Id, 10, 12, 52, faded)
			relicName(box, entry.Id, 72, 9, w - 154, 16, if entry.Sold then { TextColor3 = MUTED } else nil)
			relicAbout(box, entry.Id, 72, 36, w - 84, 14, if entry.Sold then { TextTransparency = 0.5 } else nil)
		else
			InkUi.Icon(box, "방_Rest", 10, 12, 52, "휴식", faded)
			local ink2 = if entry.Sold then MUTED else BONE
			text(box, "치료", 72, 9, w - 154, 22, { Font = BLACK, TextSize = 16, TextColor3 = ink2 })
			text(box, string.format("유닛 전체 체력 회복. (%d%%)", math.floor(TowerRun.ShopHeal(run) * 100 + 0.5)), 72, 36, w - 84, 20, { TextSize = 14, TextColor3 = ink2 })
		end
		text(box, tag, w - 92, 10, 80, 22, { Font = BLACK, TextSize = 15, TextColor3 = ink, TextXAlignment = RIGHT })
	end
	self:_leave(page, "나가기")
end

function TowerUi:_event(page: Instance, run: any)
	local event = TowerEvents.Get(run.EventId)
	if not event then
		self:_leave(page, "지나가기") -- 없어진 사건이 저장돼 있을 때
		return
	end
	text(page, event.Name, X, TOP_Y + 4, W, 40, { Font = BLACK, TextSize = 32, TextColor3 = BONE })
	text(page, event.Text, X, TOP_Y + 60, 660, 100, { TextSize = 18, TextWrapped = true, TextYAlignment = TOP, LineHeight = 1.25 })
	for index, option in event.Options do
		local can = TowerRun.CanChoose(run, option)
		local row = plate(page, X, TOP_Y + 182 + (index - 1) * 78, W, 66, if can then function()
			self.entering = true -- 정예와 싸우는 선택이면 곧 전장으로
			self:Send({ Op = "Choose", Choice = { Kind = "Option", Index = index } })
		end else nil, { Name = "Option" .. index })
		text(row, option.Text, 20, 0, 380, 66, { Font = BOLD, TextSize = 18, TextColor3 = if can then BONE else MUTED })
		text(row, TowerEvents.Describe(option, TowerRun.CoinScale(run)), 400, 0, W - 420, 66, { TextSize = 15, TextColor3 = if can then BODY else MUTED, TextXAlignment = RIGHT, TextWrapped = true })
		self:_slideIn(row, index, 26, 0)
	end
end

function TowerUi:_battle(page: Instance, run: any)
	local encounter = TowerRun.Encounter(run)
	if not encounter then
		return
	end
	self:_title(page, TowerMap.NAMES[run.Fight])
	local y = TOP_Y + 46
	for _, foe in foes(encounter) do
		InkUi.Line(page, X, y + 3, 26, 26, foe.Def.Color, 0)
		text(page, if foe.Count > 1 then string.format("%s %d", foe.Def.Name, foe.Count) else foe.Def.Name, X + 42, y, 260, 32, { Font = BOLD, TextSize = 20, TextColor3 = BONE })
		local about = {}
		for _, passive in if foe.Def.Behavior == "Boss" then {} else foe.Def.Passives or {} do
			table.insert(about, plain(passive.Description))
		end
		text(page, table.concat(about, " "), X + 310, y, W - 310, 32, { TextSize = 15, TextWrapped = true })
		y += 46
		-- 몹이 쓰는 스킬(없으면 슬라임 공격 둘이라 적지 않는다)
		if foe.Def.Skills then
			local moves = {}
			for _, id in foe.Def.Skills do
				local skill = BattleSkills.ById(id)
				if skill then
					local note = plain(skill.Description or ""):gsub("^%- ", ""):gsub("\n%- ", " · "):gsub("\n", " ")
					table.insert(moves, string.format("%s — %s", skill.Name, note))
				end
			end
			text(page, table.concat(moves, "   "), X + 42, y - 10, W - 42, 54, { TextSize = 14, TextWrapped = true, TextYAlignment = TOP, TextColor3 = MUTED })
			y += 56
		end
	end
	button(page, "이어서 전투 진행.", X, y + 22, 260, 60, function()
		self.entering = true
		self:Send({ Op = "Fight" })
	end, { Name = "Fight", TextSize = 22, TextColor3 = RED })
end

-- 유닛 하나가 이번 등반에서 얻은 카드
function TowerUi:_deck(page: Instance, run: any)
	local cards = {}
	for _, unit in run.Units do
		if unit.ClassId == self.deck then
			cards = unit.Cards
		end
	end
	self:_title(page, className(self.deck))
	button(page, "돌아가기", X + W - 104, TOP_Y, 104, 32, function()
		self.deck = nil
		self:_render()
	end, { Name = "DeckBack", TextSize = 14 })
	button(page, "유닛 정보", X + W - 218, TOP_Y, 104, 32, function()
		self.info = self.deck
		self:_render()
	end, { Name = "DeckInfo", TextSize = 14 })
	if #cards == 0 and self.deck ~= PartyDefinitions.PROTAGONIST_ID then
		text(page, "아직 얻은 카드가 없음.", X, TOP_Y + 50, W, 30, { TextColor3 = MUTED, TextSize = 16 })
	end
	local views = {}
	for _, entry in cards do
		table.insert(views, cardView(run, self.deck, entry.CardId, 0))
	end
	cardGrid(page, X, TOP_Y + 42, W, 394, 4, views, 0)
end

--=== 등반이 없을 때 ===--

-- 왼쪽: 탑 전체(아래 → 위, 칸 너비는 모두 같다)
function TowerUi:_tower(page: Instance)
	local highest = self.packet.Highest or 0
	for index, theme in TowerDefinitions.THEMES do
		local first = (index - 1) * TowerMap.ACT + 1
		local last = math.min(TowerMap.FLOORS, first + TowerMap.ACT - 1)
		local y, w = 684 - index * 70, 300
		local seen = highest >= first
		local box = make("Frame", { Position = UDim2.fromOffset(40, y), Size = UDim2.fromOffset(w, 62), BackgroundColor3 = if seen then LIT else PLATE }, page)
		make("UIStroke", { Color = BONE, Thickness = 1.5, Transparency = if seen then 0.3 else 0.8 }, box)
		text(box, theme.Name, 16, 6, w - 100, 30, { Font = BLACK, TextSize = 18, TextColor3 = if seen then BONE else MUTED })
		text(box, affinityLine(theme), 16, 36, w - 24, 18, { TextSize = 12, TextColor3 = MUTED, RichText = true })
		text(box, if first == last then first .. "층" else string.format("%d–%d층", first, last), w - 104, 6, 90, 30, { TextSize = 13, TextColor3 = MUTED, TextXAlignment = RIGHT })
		if seen and highest <= last then
			local at = y + 62 - 62 * (highest - first + 1) / (last - first + 1)
			InkUi.Line(page, 34, at, 312, 2, GOLD, 0)
			text(page, string.format("최고 층 수: %d", highest), 350, at - 10, 116, 20, { TextSize = 13, TextColor3 = GOLD, Font = BOLD })
		end
	end
end

function TowerUi:_result(page: Instance)
	local ended = self.ended
	local x, y = X, TOP_Y + 190
	if ended.Cleared then
		text(page, "클리어", X, TOP_Y - 8, W, 76, { Font = BLACK, TextSize = 64, TextColor3 = GOLD })
		local loot, gap = ended.Loot or {}, 20
		text(page, "전리품 " .. #loot, X, TOP_Y + 76, 300, 26, { Font = BLACK, TextSize = 19, TextColor3 = BONE })
		-- 한 줄에 셋. 시련으로 상자가 더 나오면 굴려 본다
		local w = (W - 24 - gap * 2) / 3
		local list = InkUi.Scroller(page, X, TOP_Y + 108, W, 316, math.ceil(#loot / 3) * 312)
		for index, id in loot do
			local item = ItemCatalog.Get(id)
			if item then
				local box = plate(list, 4 + (index - 1) % 3 * (w + gap), 4 + (index - 1) // 3 * 312, w, 300, nil, { Name = "Loot" .. index })
				GearUi.Describe(box, item, 18, 18, w - 36)
				self:_slideIn(box, index, 0, 30)
			end
		end
		y = TOP_Y + 440
		button(page, "장비 보기", x, y, 200, 54, function()
			self.tab, self.ended = "Gear", nil
			self:_render()
		end, { TextSize = 18 })
		x += 216
	else
		text(page, string.format("등반 종료. (%d층)", math.max(1, ended.Floor)), X, TOP_Y + 60, W, 60, { Font = BLACK, TextSize = 46, TextColor3 = BONE })
		text(page, "탑에서 얻은 카드와 유물은 탑에 남습니다.", X, TOP_Y + 128, W, 28, { TextSize = 18 })
	end
	button(page, "파티 구성하기", x, y, 200, 54, function()
		self.ended = nil
		self:_render()
	end, { TextSize = 18 })
end

-- 고른 유닛의 정보(파티 짜기와 등반 중에 같이 쓴다)
function TowerUi:_info(page: Instance, h: number)
	local classId = self.info :: string
	UnitInfo.Render(page, classId, X, TOP_Y, W, h, {
		{ "돌아가기", function()
			self.info = nil
			self:_render()
		end },
	})
end

function TowerUi:_takeUnits(units: { any })
	self.units = {}
	for _, unit in units do
		table.insert(self.units, { ClassId = unit.ClassId, X = unit.X, Y = unit.Y })
	end
end

function TowerUi:_unitAt(x: number, y: number): any
	for _, unit in self.units do
		if unit.X == x and unit.Y == y then
			return unit
		end
	end
	return nil
end

-- 고른 유닛을 (x, y) 에 놓는다. 파티에 있으면 옮기고(있던 유닛과 자리를 바꾼다), 없으면 빈칸에 넣거나 거기 있던 유닛과 바꾼다
function TowerUi:_put(classId: string, x: number, y: number)
	local there, mine = self:_unitAt(x, y), nil
	for _, unit in self.units do
		if unit.ClassId == classId then
			mine = unit
		end
	end
	if mine then
		if there then
			there.X, there.Y = mine.X, mine.Y
		end
		mine.X, mine.Y = x, y
	elseif there then
		there.ClassId = classId
	elseif #self.units < PartyDefinitions.PARTY_SIZE then
		table.insert(self.units, { ClassId = classId, X = x, Y = y })
	end
	self.placing = nil
end

-- 누른 유닛 옆에 뜨는 할 일 목록
function TowerUi:_unitMenu(page: Instance, inParty: boolean, free: boolean)
	local menu = self.menu
	local function entry(label: string, act: () -> ()): { any }
		return { label, function()
			self.menu = nil
			act()
			self:_render()
		end }
	end
	local entries = {}
	if free then
		table.insert(entries, entry(if inParty then "옮기기" else "배치", function()
			self.placing = menu.ClassId
		end))
	end
	if inParty then
		table.insert(entries, entry("빼기", function()
			for index, unit in self.units do
				if unit.ClassId == menu.ClassId then
					table.remove(self.units, index)
					break
				end
			end
		end))
	end
	table.insert(entries, entry("정보 보기", function()
		self.info = menu.ClassId
	end))
	if free and menu.ClassId ~= PartyDefinitions.PROTAGONIST_ID then
		table.insert(entries, entry("장비", function()
			self.tab, self.gear.Class = "Gear", menu.ClassId
		end))
	end
	table.insert(entries, entry("닫기", function() end))
	InkUi.Menu(page, menu.X, menu.Y, menu.W, className(menu.ClassId), entries, entries[#entries][2])
end

-- 유물 확률(2026-12-26 사용자): 태그마다 +75% · 확정 · 금지 중 하나. 다시 누르면 푼다
function TowerUi:_odds(page: Instance)
	local spent = RelicDefinitions.OddsCost(self.odds) or 0
	self:_title(page, "유물 확률")
	text(page, string.format("남은 포인트 %d / %d", RelicDefinitions.POINTS - spent, RelicDefinitions.POINTS), X + 130, TOP_Y + 3, 260, 26, { TextSize = 16, TextColor3 = if spent < RelicDefinitions.POINTS then GOLD else MUTED })
	button(page, "초기화", X + W - 216, TOP_Y, 104, 32, if spent > 0 then function()
		self.odds = {}
		self:_render()
	end else nil, { Name = "OddsReset", TextSize = 14 })
	button(page, "닫기", X + W - 104, TOP_Y, 104, 32, function()
		self.picking = false
		self:_render()
	end, { Name = "OddsBack", TextSize = 14 })
	local row, bw = 52, 92
	for index, tag in RelicDefinitions.TAGS do
		local y, mine = TOP_Y + 44 + (index - 1) * row, self.odds[tag]
		local box = plate(page, X, y, W, row - 6, nil, { Name = "Tag_" .. index, BackgroundColor3 = if mine then LIT else PLATE })
		text(box, tag, 14, 11, 80, 24, { Font = BLACK, TextSize = 18, TextColor3 = if mine == "Ban" then MUTED else BONE })
		local at = 0
		for _, relic in RelicDefinitions.All() do
			if table.find(relic.Tags, tag) then
				-- 다른 태그 때문에 막힌 유물도 흐리게 보인다
				local icon = relicIcon(box, relic.Id, 96 + at * 36, 7, 32, { ImageTransparency = if RelicDefinitions.Weight(relic, self.odds) == 0 then 0.75 else 0 })
				icon.Active = true
				local tipX, bottom = X + 96 + at * 36, if index <= 3 then y + row + 130 else y - 4
				self:_hover(icon, function()
					return self:_relicTip({ relic.Id }, tipX, bottom)
				end)
				at += 1
			end
		end
		for n, option in RelicDefinitions.ODDS do
			local on = mine == option.Id
			local trial = table.clone(self.odds)
			trial[tag] = if on then nil else option.Id
			local can = (RelicDefinitions.OddsCost(trial) :: number) <= RelicDefinitions.POINTS
			button(box, string.format("%s (%d)", option.Name, option.Cost), W - (4 - n) * (bw + 6) - 4, 7, bw, row - 20, if can then function()
				self.odds = trial
				self:_render()
			end else nil, {
				Name = option.Id .. index,
				TextSize = 14,
				TextColor3 = if on then INK elseif can then BONE else MUTED,
				BackgroundColor3 = if not on then PLATE elseif option.Id == "Ban" then RED else GOLD,
			})
		end
	end
	text(page, "+75%: 등장 확률이 75% 오름.   확정: 거기에 더해, 유물을 고를 때마다 하나 이상 나옴.   금지: 나오지 않음.", X, TOP_Y + 44 + #RelicDefinitions.TAGS * row + 4, W, 24, { TextSize = 14, TextColor3 = MUTED })
end

function TowerUi:_start(page: Instance)
	if not self.units then
		self:_takeUnits(self.last or PartyBalance.EXAMPLES[1].Units)
	end
	local inParty: { [string]: boolean } = {}
	for _, unit in self.units do
		inParty[unit.ClassId] = true
	end
	self:_title(page, "파티")
	text(page, string.format("%d / %d명", #self.units, PartyDefinitions.PARTY_SIZE), X + 76, TOP_Y + 3, 90, 26, { TextSize = 16, TextColor3 = MUTED })

	-- 직업(두 줄 × 일곱)
	local unlocked = self.packet.Classes or {}
	local index, cw, ch = 0, (W - 6 * 8) / 7, 66
	local function open(classId: string, x: number, y: number, w: number)
		self.placing = nil
		self.menu = { ClassId = classId, X = x, Y = y, W = w }
		self:_render()
	end
	local canUse: { [string]: boolean } = {}
	local classes = CharacterDefinitions.All()
	table.insert(classes, 1, CharacterDefinitions.Get(PartyDefinitions.PROTAGONIST_ID)) -- 직업 목록 밖이라 따로. 뺐다가 다시 넣을 수 있게
	for _, class in classes do
		local role = PartyBalance.ROLES[class.Id]
		if not role then
			continue
		end
		local x, y = X + (index % 7) * (cw + 8), TOP_Y + 42 + (index // 7) * (ch + 8)
		index += 1
		local on, free = inParty[class.Id] == true, class.Id == PartyDefinitions.PROTAGONIST_ID or table.find(unlocked, class.Id) ~= nil
		canUse[class.Id] = free
		local box = plate(page, x, y, cw, ch, function()
			open(class.Id, x, y, cw)
		end, { Name = "Class_" .. class.Id, BackgroundColor3 = if on then BONE else PLATE })
		text(box, class.Name, 4, 10, cw - 8, 24, { Font = BLACK, TextSize = 15, TextColor3 = if on then INK elseif free then BONE else MUTED, TextXAlignment = CENTER })
		text(box, if free then role else "보유하고 있지 않음.", 4, 36, cw - 8, 18, { TextSize = 13, TextColor3 = if on then InkUi.PAPER_INK else MUTED, TextXAlignment = CENTER })
	end

	-- 자리: 왼쪽이 뒤, 오른쪽이 적 쪽(전투 화면과 같은 방향)
	local gy, size, gap = TOP_Y + 214, 88, 6
	local gw = BattleGrid.DEFAULT_WIDTH * (size + gap) - gap
	text(page, "뒤", X, gy, 60, 20, { TextSize = 14, TextColor3 = MUTED })
	text(page, "앞", X + gw - 60, gy, 60, 20, { TextSize = 14, TextColor3 = MUTED, TextXAlignment = RIGHT })
	local placing = self.placing
	local full = placing ~= nil and not inParty[placing] and #self.units >= PartyDefinitions.PARTY_SIZE -- 꽉 찼으면 있는 유닛과만 바꾼다
	for x = 1, BattleGrid.DEFAULT_WIDTH do
		for y = 1, BattleGrid.DEFAULT_HEIGHT do
			local unit = self:_unitAt(x, y)
			local px, py = X + (BattleGrid.DEFAULT_WIDTH - x) * (size + gap), gy + 24 + (y - 1) * (size + gap)
			local can = placing ~= nil and (unit ~= nil or not full)
			local cell = button(page, if unit then className(unit.ClassId) else "", px, py, size, size, if can then function()
				self:_put(placing :: string, x, y)
				self:_render()
			end elseif unit and not placing then function()
				open(unit.ClassId, px, py, size)
			end else nil, { Name = string.format("Cell%d_%d", x, y), TextSize = 14, TextWrapped = true, TextColor3 = BONE, BackgroundColor3 = if unit then LIT else PLATE })
			if can then
				local stroke = cell:FindFirstChildOfClass("UIStroke") :: UIStroke
				stroke.Color, stroke.Transparency = RED, 0
			end
		end
	end

	local sx = X + gw + 24
	local sw = X + W - sx
	if placing then
		text(page, className(placing), sx, gy + 24, sw, 34, { Font = BLACK, TextSize = 24, TextColor3 = BONE })
		text(page, if full then "파티가 꽉 찼습니다. 바꿀 유닛을 고르세요." else "놓을 칸을 고르세요.", sx, gy + 62, sw, 48, { TextSize = 16, TextWrapped = true, TextYAlignment = TOP })
		button(page, "그만두기", sx, gy + 118, sw, 44, function()
			self.placing = nil
			self:_render()
		end, { Name = "StopPlacing" })
	else
		local ok, why = PartyDefinitions.Validate(self.units)
		button(page, "등반 시작", sx, gy + 24, sw, 88, if ok then function()
			self:Send({ Op = "Start", Units = self.units, Odds = self.odds })
		end else nil, { Name = "Start", Font = BLACK, TextSize = 30, TextColor3 = if ok then RED else MUTED })
		local spent = RelicDefinitions.OddsCost(self.odds) or 0
		button(page, string.format("유물 확률  %d / %d", spent, RelicDefinitions.POINTS), sx, gy + 124, sw, 48, function()
			self.picking = true
			self:_render()
		end, { Name = "Odds", TextSize = 16, TextColor3 = if spent > 0 then GOLD else BONE })
		if not ok then
			text(page, why or "", sx, gy + 184, sw, 90, { TextSize = 14, TextColor3 = RED, TextWrapped = true, TextYAlignment = TOP })
		end
	end
	if self.menu then
		self:_unitMenu(page, inParty[self.menu.ClassId] == true, canUse[self.menu.ClassId] == true)
	end
end

return TowerUi
