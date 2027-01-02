--!strict
--[[
	PartyHud — 파티 전투 화면(2026-11-08, 파티전투_사양.md). 그리기와 클릭만 한다 — 서버 통신·무대는 BattleClient.

	  오른쪽 위     행동 순서(위에서 아래로): 유닛 카드 → … → 적. 준비 단계엔 지금 자리로 센 순서(자리를 바꾸면 바로 다시 맨다),
	               실행 중엔 서버가 고정한 순서 + 지금 행동하는 유닛을 금색으로 밝힌다. 빗나갈 유닛에는 '빗나감'
	  아래 띠      (준비 단계에서만, AT): 이름·체력·스테미나·유닛 단추·유도 | 가드|호흡 · 서브클래스 / 1~3스킬 | 초상화+상태이상 · [턴 시작]
	  아래 가운데 글  실행 중 지금 누가 움직이는지

	모양은 BattleHud 와 같다: 먹빛 판 + 뼛빛 1px 선, 각진 모서리. 새 글자 UI 는 모두 AutoLocalize = false.
	QTE 는 파티 전투에서 아예 뜨지 않는다(BattleClient 가 막는다).
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
-- 카드 끌기 입력(Lune 흉내에는 없을 수 있다)
local okInput, UserInputService: any = pcall(function()
	return game:GetService("UserInputService")
end)
if not okInput then
	UserInputService = nil
end

local BattleGrid = require(ReplicatedStorage.Shared.BattleGrid)
local BattleSkills = require(ReplicatedStorage.Shared.BattleSkills)
local AbilityCardDefinitions = require(ReplicatedStorage.Shared.AbilityCardDefinitions)
local ClassPassives = require(ReplicatedStorage.Shared.ClassPassives)
local RelicDefinitions = require(ReplicatedStorage.Shared.RelicDefinitions)
local Keywords = require(ReplicatedStorage.Shared.Keywords)
local BattleHud = require(script.Parent.BattleHud)
local PartyDefinitions = require(ReplicatedStorage.Shared.PartyDefinitions)

local UiSkin = require(script.Parent.UiSkin)
local HandView = require(script.Parent.HandView)

local PartyHud = {}
PartyHud.__index = PartyHud

local INK = Color3.fromRGB(21, 17, 15)
local BONE = Color3.fromRGB(235, 226, 205)
local MUTED = Color3.fromRGB(146, 138, 124)
local GOLD = Color3.fromRGB(236, 186, 78)
local RED = Color3.fromRGB(216, 57, 44)

local GREEN = Color3.fromRGB(104, 178, 88) -- 스테미나(2026-12-05 사용자 "파랑은 저거 초록색으로")

local CARD_W, CARD_H = 144, 48
--[[
	아래 띠 자리(판 왼쪽 위 기준 { x, y, 폭, 높이 }, 판 1000 × 150 — 화면 폭에 꽉 차게 키운다).
	2026-12-05 사용자 그림(보스 기믹 · 가드|호흡 · 서브클래스 · 체력/스테미나 · 1~3스킬 · 초상화+상태이상)을 바탕으로,
	2026-12-06 사용자 "보스 기믹은 보스를 눌렀을 때 보이게 하는거야. 너가 배치를 수정해도 좋으니까 칸을 망치지 않도록":
	전장 칸이 가려지지 않게 화면 아래 얇은 띠 하나로 모았다. 보스 기믹은 따로 그리지 않고 보스를 누르면 뜨는 보스 정보 창(BossPage)으로 대신한다
	(2026-12-06 사용자 "보스 기믹은 그냥 보스 정보 띄우는거로 대체").
]]
local PANEL_W, PANEL_H = 1000, 150
local AT: { [string]: { number } } = {
	Info = { 8, 0, 242, 146 }, -- 왼쪽 판(아래 다섯 줄을 받친다)
	Name = { 20, 6, 218, 22 }, -- 고른 유닛 이름
	Hp = { 20, 32, 218, 18 }, -- 체력(빨강)
	Stamina = { 20, 54, 218, 16 }, -- 스테미나(초록, 2026-12-05 사용자 "파랑은 저거 초록색으로")
	Picks = { 20, 76, 218, 30 }, -- 유닛 바꾸기 ①②③
	Homing = { 20, 110, 104, 28 },
	Actor = { 128, 110, 110, 28 }, -- 퍼펫티어 배우 선택(유도 오른쪽)
	Common = { 258, 6, 168, 50 }, -- 가드 | 호흡
	Upgrade = { 434, 6, 344, 50 }, -- 서브클래스 스킬
	Class = { 258, 64, 520, 82 }, -- 1~3스킬(셋으로 나눈다)
	Right = { 788, 0, 204, 146 }, -- 초상화(위) + 상태이상(아래 한 줄)
	Begin = { 800, -60, 180, 54 }, -- 턴 시작(띠 위)
}
--[[
	카드 전투 = 책상(2026-12-22 사용자 "표지판같은 나무 형식은 유지하되, 책상 위에 있는 것같은 느낌 … 버튼이 칸을 가리지 않도록"):
	화면 아래 전체에 책상(DeskTop)을 깔고 그 위 1000 × DESK_H 안에 모든 것을 놓는다 — 이 밖(전장 칸 위)으로는 아무 단추도 나가지 않는다.
	왼쪽 표지판 = 고른 유닛·초상화·상태이상 · 윗줄 = 행동 칸·리롤·되돌리기·더미·턴 시작, 아랫줄 = 패(온 폭 — 카드가 되도록 안 겹치게).
	화면이 옆으로 넓으면 책상도 DESK_MAX 까지 넓어진다(오른쪽 끝 것들은 _rescale 이 민다).
	유도는 되돌리기 오른쪽 명패(2026-12-26 사용자 "책상쪽에"). 유닛 바꾸기는 패 머리글(이름)이 한다.
]]
local DESK_H, DESK_MAX = 180, 1240
local AT_CARDS: { [string]: { number } } = {
	Info = { 4, 10, 176, 166 },
	Name = { 14, 16, 158, 22 },
	Hp = { 14, 40, 158, 21 },
	Stamina = { 14, 64, 158, 17 },
	Right = { 14, 86, 62, 82 }, -- 초상화
	Chips = { 82, 87, 92, 82 }, -- 상태이상 세 개씩 세 줄(배우 선택이 뜨면 두 줄)
	Actor = { 80, 149, 92, 20 },
	Begin = { 842, 7, 152, 46 },
}

--[[
	스킬 카드(전투 변화 9, 2026-12-11): 이번 턴 손패의 직업 스킬은 양피지 카드로 그린다. 종이는 512×830 이지만 아래 띠가 낮아서
	위쪽(그림·이름·한 줄 정보)만 SKILL_CARD_W × SKILL_CARD_H 로 잘라 보인다(자리표는 tools/card_art/card_skill.py 의 W·H·ART_BOX).
	UiSkin 에 SkillPaper_<등급> 번호가 비어 있으면 카드 대신 지금 버튼 모양. 글은 잉크색(바탕 어둡게 상자 제외).
]]
local SKILL_CARD_W, SKILL_CARD_H = 116, 146
local PAPER_W = 512
local PAPER_ART = { 30, 22, 452, 318 } -- 그림 칸(512×830 기준 x, y, 폭, 높이)
local PAPER_NAME_Y, PAPER_NAME_H = 340, 58
local PAPER_INK = Color3.fromRGB(40, 26, 17)
local PAPER_RED = Color3.fromRGB(150, 28, 22)
local CARD_GAP = 8

-- 카드 전투(회사/카드전투_사양.md): 움직이는 카드는 HandView, 여기서는 그 틀(머리글 · 행동 칸 · 리롤 · 되돌리기 · 더미)
local HEAD_Y, HEAD_H = 62, 17
local BURNT = Color3.fromRGB(44, 24, 12) -- 나무 명패에 지져 쓴 글
local REROLL_NAMES: { [string]: string } = { Kind = "종류 리롤", Grade = "등급 리롤" }
local REROLL_TIPS: { [string]: string } = { Kind = "스킬을 다시", Grade = "등급만 다시" }

-- 직업 색(카드 띠 · 무대 인형 몸 색)
local CLASS_COLORS: { [string]: Color3 } = {
	Attuner = Color3.fromRGB(150, 190, 255),
	AzureBlade = Color3.fromRGB(90, 150, 230),
	Florist = Color3.fromRGB(240, 150, 190),
	Puppeteer = Color3.fromRGB(200, 180, 220),
	Berserker = Color3.fromRGB(210, 80, 70),
	WallPilgrim = Color3.fromRGB(200, 170, 110),
	Alchemist = Color3.fromRGB(130, 200, 120),
	Musician = Color3.fromRGB(230, 170, 210),
	Duelist = Color3.fromRGB(220, 200, 150),
	Quasar = Color3.fromRGB(170, 120, 230),
	Pulsar = Color3.fromRGB(100, 220, 220),
	WallMason = Color3.fromRGB(170, 150, 130),
	WallBreaker = Color3.fromRGB(200, 120, 70),
}

-- 카드·클래스 패시브(별)·유물·기술 Id → 한국어 이름(없으면 nil)
local function nameOfId(id: string): string?
	local card = AbilityCardDefinitions.Get(id)
	if card then
		return card.Name
	end
	local passive = ClassPassives.Passive(id)
	if passive then
		return passive.Name
	end
	local relic = RelicDefinitions.Get((id:gsub("^Relic_", ""))) -- 탑 유물은 카드처럼 실려 온다("Relic_<Id>")
	if relic then
		return relic.Name
	end
	local skill = BattleSkills.ById(id)
	return if skill then skill.Name else nil
end

--[[
	화면에 Id 가 그대로 보이지 않게(2026-11-08 QA: "카드:Pulsar_Beacon 3턴", "[Attuner_Dubhe] 정산 2"): 글 속의
	"카드:Id" 와 "[Id]" 를 한국어 이름으로 바꾼다. 기록 줄·상태 칩이 모두 이 함수 하나를 지난다.
]]
function PartyHud.Readable(text: string): string
	local out = text:gsub("카드:([%w_]+)", function(id: string)
		return nameOfId(id) or id
	end)
	out = out:gsub("%[([%w_]+)%]", function(id: string)
		return "[" .. (nameOfId(id) or id) .. "]"
	end)
	return out
end

function PartyHud.ClassColor(classId: string?): Color3
	return CLASS_COLORS[classId or ""] or BONE
end

--[[
	초상화 그림 이름(UiSkin.Images, tools/ui/draw_portraits.py): Portrait_<직업>. 눈의 십자빛 색 = 역할(공격 빨강 · 서폿 노랑 · 디버퍼 보라 · 탱 파랑).
	결투사는 태세로 바뀐다(2026-12-05 사용자 "결투사는 빨강이랑 파랑이랑 탱, 딜 포지션에 따라"): 공격 태세 Duelist_Attack / 방어 태세 Duelist_Guard
]]
function PartyHud.PortraitKey(member: any): string
	if member.ClassId == "Duelist" then
		local stacks = member.Status and member.Status.Stacks
		return if stacks and (stacks.StanceAttack or 0) > 0 then "Portrait_Duelist_Attack" else "Portrait_Duelist_Guard"
	end
	return "Portrait_" .. tostring(member.ClassId)
end

local function make(class: string, props: { [string]: any }, parent: Instance?): any
	-- UiSkin 에 같은 이름의 그림이 적혀 있으면 네모 판을 그 그림으로
	local skin = class == "Frame" and UiSkin.Has(props.Name)
	local instance = Instance.new(if skin then "ImageLabel" else class)
	for key, value in props do
		(instance :: any)[key] = value
	end
	if skin then
		UiSkin.Set(instance :: any, props.Name)
	end
	if class == "TextLabel" or class == "TextButton" then
		(instance :: any).AutoLocalize = false
	end
	if parent then
		instance.Parent = parent
	end
	return instance
end

local function label(parent: Instance, text: string, pos: UDim2, size: UDim2, props: { [string]: any }?): any
	local base: { [string]: any } = {
		Position = pos,
		Size = size,
		BackgroundTransparency = 1,
		Text = text,
		TextColor3 = BONE,
		Font = Enum.Font.GothamBold,
		TextSize = 13,
		TextXAlignment = Enum.TextXAlignment.Left,
	}
	for key, value in props or {} do
		base[key] = value
	end
	return make("TextLabel", base, parent)
end

--[[
	버튼 누름을 이름으로도 기억해 둔다(self.clicks[버튼 이름]) — Lune 연출 점검(smoke_director)의 흉내 인스턴스에는 Activated 신호가 없어
	거기서는 이 표로 눌러 본다. 스튜디오에서는 신호가 그대로 이어진다.
]]
local function onClick(self: any, button: any, handler: () -> ())
	self.clicks[button.Name] = handler
	local ok, signal = pcall(function()
		return button.Activated
	end)
	if ok then
		signal:Connect(handler)
	end
end

-- 검은 목판 한 장(가장자리가 거친 판). 2026-12-05: 상자·테두리 대신 판 위에 글자와 선만 둔다
local function board(parent: Instance, props: { [string]: any }, skin: string?): any
	props.BackgroundColor3 = props.BackgroundColor3 or INK
	props.BorderSizePixel = 0
	local image = make("ImageLabel", props, parent)
	UiSkin.Set(image, skin or "Dock")
	return image
end

-- 낱말 밑 붓줄
local function brush(parent: Instance, position: UDim2, size: UDim2, color: Color3)
	local line = make("ImageLabel", { Position = position, Size = size, BackgroundColor3 = color, BorderSizePixel = 0, ImageColor3 = color }, parent)
	UiSkin.Set(line, "Brush")
end

-- 파낸 세로 선
local function groove(parent: Instance, x: number, y: number, h: number)
	make("Frame", { Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(2, h), BackgroundColor3 = BONE, BackgroundTransparency = 0.72, BorderSizePixel = 0 }, parent)
end

-- 마우스 올림/뗌(MouseEnter/MouseLeave). tip 이 있으면 설명 줄에 띄우고, fn(true/false) 도 부른다. smoke 용으로 self.hovers[이름] 에 기억
local function onHover(self: any, gui: any, tip: string?, fn: ((boolean) -> ())?)
	local function enter()
		if tip and self.tipLabel then
			self.tipLabel.Text = tip
		end
		if fn then
			fn(true)
		end
	end
	local function leave()
		if tip and self.tipLabel then
			self.tipLabel.Text = ""
		end
		if fn then
			fn(false)
		end
	end
	if fn then
		self.hovers[gui.Name] = function(on: boolean)
			if on then
				enter()
			else
				leave()
			end
		end
	end
	pcall(function()
		gui.MouseEnter:Connect(enter)
		gui.MouseLeave:Connect(leave)
	end)
end

-- 키워드 사전 설명(없으면 빈 글)
local function describe(name: string): string
	local keyword = Keywords.ByName(name)
	return if keyword then keyword.Description else ""
end

--[[
	행동 순서(살아 있는 아군 Id). 준비 단계엔 지금 자리로 센다(PartyDefinitions.ActionOrder — 행 1순위 · 열 2순위),
	그 밖엔 서버가 BeginTurn 에서 고정한 순서(쓰러진 유닛은 뺀다).
]]
function PartyHud.OrderOf(snapshot: any): { string }
	local units = snapshot.Units
	local ids: { string } = {}
	local party = snapshot.Party
	if party and party.Phase ~= "Prepare" then
		for _, id in party.Order do
			local unit = units[id]
			if unit and unit.Alive then
				table.insert(ids, id)
			end
		end
		return ids
	end
	local cards = party and party.Cards
	if cards then
		-- 카드 전투 준비 중: 행동 칸에 넣은 순서(옮기기 칸은 뺀다). 같은 유닛이 여러 번 나올 수 있다
		for _, action in cards.Actions do
			local unit = if action.Unit then units[action.Unit] else nil
			if action.Kind == "Use" and unit and unit.Alive then
				table.insert(ids, action.Unit)
			end
		end
		return ids
	end
	return PartyHud.RosterOf(snapshot)
end

-- 살아 있는 아군(행 1순위 · 열 2순위 자리 순서). 카드 전투에선 유닛 고르기 단추 줄에 쓴다
function PartyHud.RosterOf(snapshot: any): { string }
	local units = snapshot.Units
	local ids: { string } = {}
	local entries = {}
	for id, unit in units do
		if unit.Side == "Ally" and unit.ClassId and unit.Alive and not unit.Summon and unit.X and unit.Y then
			table.insert(entries, { Id = id, X = unit.X, Y = unit.Y })
		end
	end
	for _, entry in PartyDefinitions.ActionOrder(entries) do
		table.insert(ids, entry.Id)
	end
	return ids
end

export type Callbacks = {
	Select: (id: string?) -> (),
	Choose: (id: string, skillId: string?) -> (),
	Homing: (id: string, on: boolean) -> (),
	Begin: () -> (),
	-- 스킬에 마우스를 올리면 그 스킬 범위를 격자에 미리 보여 준다(떼면 nil)
	-- 카드 전투에선 그 카드 유닛(unitId)의 범위를 보인다(없으면 고른 유닛)
	Hover: (skillId: string?, unitId: string?) -> (),
	-- 솔로 HUD 의 설명 말풍선을 그대로 띄우고 거둔다(BattleHud.ShowSkillTip / ShowEffectTip)
	TipSkill: (skill: any?, anchor: GuiObject?) -> (),
	TipEffect: (effect: any?, anchor: GuiObject?) -> (),
	-- 유도 칸: id 를 주면 '적 고르기' 상태로, nil 이면 취소
	HomingPick: (id: string?) -> (),
	-- 퍼펫티어 배우 선택: id 를 주면 '아군 고르기' 상태로, nil 이면 취소
	ActorPick: ((id: string?) -> ())?,
	-- 카드 전투(없으면 그 동작은 막힌다)
	PlayCard: ((key: number) -> ())?,
	MoveCard: ((key: number, to: number) -> ())?,
	KeepCard: ((key: number) -> ())?,
	Reroll: ((what: string) -> ())?,
	ReturnCard: ((index: number) -> ())?,
	UseSkill: ((id: string, skillId: string) -> ())?,
	Undo: (() -> ())?,
}

function PartyHud.new(gui: ScreenGui, callbacks: Callbacks)
	local self = setmetatable({}, PartyHud) :: any
	self.gui = gui
	self.callbacks = callbacks
	self.active = false
	self.shown = {} :: { Instance }
	self.clicks = {} :: { [string]: () -> () }
	self.hovers = {} :: { [string]: (boolean) -> () }
	self.tips = {} :: { [any]: string }
	self.tipLabel = nil :: any
	self.stands = {} :: { [string]: { Clone: Model, Stage: Model, ClassId: string? } }
	self.infoShown = {} :: { any }
	self.info = nil :: any -- 유닛 정보 칸이 읽는 것 { Ui, Units, Members, CardMode }
	self.infoFor = nil :: string? -- 지금 정보 칸에 뜬 유닛
	self.peek = nil :: string? -- 마우스를 올린 카드의 주인
	self.standFailed = false
	self.hand = nil :: any -- 카드 전투 패(HandView, 처음 카드가 올 때 만든다)
	self.conns = {} :: { RBXScriptConnection }

	self.strip = make("Frame", {
		Name = "PartyOrderStrip",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -8, 0, 8), -- 오른쪽 위 구석(2026-12-26 사용자)
		Size = UDim2.fromOffset(CARD_W, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		Visible = false,
	}, gui)
	make("UIListLayout", {
		HorizontalAlignment = Enum.HorizontalAlignment.Right,
		SortOrder = Enum.SortOrder.LayoutOrder,
		Padding = UDim.new(0, -2),
	}, self.strip)

	-- 실행 중엔 아래 판이 없으니 그 자리에(위쪽은 기록 줄·보스 막대가 쓴다)
	self.banner = label(gui, "", UDim2.new(0.5, 0, 1, -36), UDim2.fromOffset(420, 28), {
		Name = "PartyBanner",
		AnchorPoint = Vector2.new(0.5, 1),
		TextXAlignment = Enum.TextXAlignment.Center,
		TextSize = 16,
		TextColor3 = GOLD,
		Visible = false,
	})
	make("UIStroke", { Color = Color3.new(0, 0, 0), Thickness = 1, Transparency = 0.3, ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual }, self.banner)

	-- 책상: 화면 폭 전체, 판(panel) 뒤
	self.desk = make("ImageLabel", { Name = "Desk", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), BackgroundColor3 = Color3.fromRGB(84, 54, 33), BorderSizePixel = 0, Visible = false }, gui)
	if UiSkin.Set(self.desk, "DeskTop") then
		self.desk.ScaleType = Enum.ScaleType.Tile
	end
	self.panel = make("Frame", {
		Name = "PartyPanel",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -6),
		Size = UDim2.fromOffset(PANEL_W, PANEL_H),
		BackgroundTransparency = 1,
		Visible = false,
	}, gui)
	self.panelScale = make("UIScale", {}, self.panel)
	if UserInputService then
		pcall(function()
			table.insert(self.conns, UserInputService.InputChanged:Connect(function(input: InputObject)
				if input.UserInputType == Enum.UserInputType.MouseMovement or input.UserInputType == Enum.UserInputType.Touch then
					if self.hand then
						self.hand:PointerMove(input.Position)
					end
				end
			end))
			table.insert(self.conns, UserInputService.InputEnded:Connect(function(input: InputObject)
				if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
					if self.hand then
						self.hand:PointerUp()
					end
				end
			end))
		end)
	end
	return self
end

function PartyHud:SetActive(on: boolean)
	self.active = on
	if not on then
		self.strip.Visible = false
		self.banner.Visible = false
		self.panel.Visible = false
		self.desk.Visible = false
		self:_clear()
		if self.hand then
			self.hand:Reset()
		end
	end
end

function PartyHud:Destroy()
	for _, conn in self.conns do
		conn:Disconnect()
	end
	table.clear(self.conns)
	self:_clear()
	if self.hand then
		self.hand:Destroy()
		self.hand = nil
	end
	for _, stand in self.stands do
		stand.Clone:Destroy()
	end
	table.clear(self.stands)
	self.strip:Destroy()
	self.banner:Destroy()
	self.desk:Destroy()
	self.panel:Destroy()
end

function PartyHud:_clear()
	table.clear(self.clicks)
	table.clear(self.hovers)
	table.clear(self.tips)
	self:_clearInfo()
	for _, item in self.shown do
		item:Destroy()
	end
	table.clear(self.shown)
	for _, child in self.strip:GetChildren() do
		if not child:IsA("UIListLayout") then
			child:Destroy()
		end
	end
end

-- 아래 띠를 화면 폭에 꽉 차게(2026-12-05 사용자 "못해도 화면을 가득 채울 정도는 돼야"). 세로는 화면의 30%(책상은 35%) 까지(칸을 가리지 않게)
function PartyHud:_rescale(width: number, desk: boolean)
	local camera = workspace.CurrentCamera
	local view = if camera then camera.ViewportSize else Vector2.new(1280, 720)
	local height = if desk then DESK_H else PANEL_H
	local scale = math.max(0.4, math.min(view.X / width, view.Y * (if desk then 0.35 else 0.3) / height))
	if desk then
		width = math.clamp(math.floor(view.X / scale), width, DESK_MAX)
		HandView.PANEL_W, HandView.W, HandView.DECK[1] = width, width - HandView.X - 6, width - 184
		AT_CARDS.Begin[1] = width - 158
		if self.hand then
			self.hand:Resize()
		end
	end
	self.panelScale.Scale = scale
	self.panel.Size = UDim2.fromOffset(width, height)
	self.panel.Position = UDim2.new(0.5, 0, 1, if desk then 0 else -6)
	self.desk.Size = UDim2.new(1, 0, 0, height * scale)
	self.desk.TileSize = UDim2.fromOffset(height * scale * 1024 / 384, height * scale)
end

-- 띠가 화면 바닥에서 차지하는 높이(픽셀) — 기록 한 줄을 그 위에 놓는다(BattleHud:SetLogBottom)
function PartyHud:Height(): number
	return (if self.desk.Visible then DESK_H else PANEL_H + 6) * self.panelScale.Scale
end

--[[
	스냅샷이 올 때마다(그리고 고른 유닛이 바뀔 때마다) 다시 그린다.
	ui = { Selected = 고른 유닛 Id?, Busy = 연출 중인가, Acting = 지금 행동하는 유닛 Id | "Enemy" | nil, Miss = { [유닛 Id] = 빗나감 } }
]]
function PartyHud:Update(snapshot: any, ui: { ActorPicking: string?, Selected: string?, Busy: boolean, Acting: string?, Miss: { [string]: boolean }, StandOf: ((string) -> Model?)?, Threatened: { [string]: boolean }?, EffectsOf: ((string) -> { any })?, Picking: string?, Push: any? })
	self:_clear()
	self.standFailed = false
	self.peek = nil -- 아직 올려져 있으면 패(HandView:Sync)가 다시 알린다
	if not self.active or not snapshot or not snapshot.Party then
		return
	end
	local party = snapshot.Party
	local units = snapshot.Units
	local members: { [string]: any } = {}
	for _, member in party.Members do
		members[member.Id] = member
	end
	local order = PartyHud.OrderOf(snapshot)
	local prep = party.Phase == "Prepare" and not ui.Busy and not snapshot.Turning and snapshot.Outcome == "Ongoing"

	-- 행동 순서
	self.strip.Visible = true
	local actingIndex = if ui.Acting then table.find(order, ui.Acting) else nil
	local foeFirst = snapshot.Coin == "Foe" and snapshot.Turn == 1 -- 동전에서 졌으면 첫 턴은 적부터
	for index, id in order do
		local unit = units[id]
		local active = ui.Acting == id
		local done = (ui.Acting == "Enemy" and not foeFirst) or (actingIndex ~= nil and index < actingIndex)
		local card = board(self.strip, { Name = "Card" .. index, Size = UDim2.fromOffset(CARD_W, CARD_H), LayoutOrder = index * 2 - 1, ImageTransparency = if done then 0.45 else 0 }, "OrderSign")
		label(card, tostring(index), UDim2.fromOffset(24, 2), UDim2.fromOffset(26, CARD_H - 6), {
			Font = Enum.Font.GrenzeGotisch,
			TextSize = 36,
			TextColor3 = if active then RED else BONE,
			TextTransparency = if done then 0.5 else 0,
		})
		label(card, if unit then unit.Name else id, UDim2.fromOffset(52, 7), UDim2.new(1, -84, 0, 20), {
			TextSize = 16,
			TextColor3 = if active then RED else BONE,
			TextTruncate = Enum.TextTruncate.AtEnd,
			TextTransparency = if done then 0.5 else 0,
		})
		local sub = ""
		local subColor = MUTED
		if ui.Miss[id] then
			sub, subColor = "빗나감", RED
		elseif unit and unit.Homing then
			local foe = if unit.HomingTarget then units[unit.HomingTarget] else nil
			sub, subColor = "유도 → " .. (if foe then foe.Name else (if unit.AimY and unit.Y and unit.AimY < unit.Y then "▲" elseif unit.AimY and unit.Y and unit.AimY > unit.Y then "▼" else "·")), GOLD
		elseif unit then
			sub = string.format("%d / %d", math.ceil(unit.Health), unit.MaxHealth)
		end
		label(card, sub, UDim2.fromOffset(52, 27), UDim2.new(1, -84, 0, 16), { TextSize = 13, TextColor3 = subColor, TextTruncate = Enum.TextTruncate.AtEnd })
	end
	-- 적: 맨 끝(먼저 움직이는 턴이면 맨 앞)
	local foe = board(self.strip, { Name = "FoeCard", Size = UDim2.fromOffset(CARD_W, CARD_H), LayoutOrder = if foeFirst then 0 else #order * 2 + 1 }, "OrderSign")
	label(foe, "적", UDim2.new(), UDim2.fromScale(1, 1), {
		Font = Enum.Font.GothamBlack,
		TextSize = 22,
		TextXAlignment = Enum.TextXAlignment.Center,
		TextColor3 = if ui.Acting == "Enemy" then RED else BONE,
	})

	-- 가운데 위 글
	if prep or snapshot.Outcome ~= "Ongoing" then
		self.banner.Visible = false
	else
		self.banner.Visible = true
		local name = if ui.Acting and ui.Acting ~= "Enemy" and units[ui.Acting] then units[ui.Acting].Name else nil
		self.banner.Text = if ui.Acting == "Enemy" then "적의 행동" else name or ""
	end

	-- 아래 띠(준비 단계에서만) — 자리는 AT(맨 위 주석)
	local cardMode = party.Cards ~= nil
	self.panel.Visible = prep
	self.desk.Visible = prep and cardMode
	if not prep then
		return
	end
	local selected = ui.Selected
	if selected and not (units[selected] and units[selected].Alive) then
		selected = nil
	end
	local selMember = if selected then members[selected] else nil
	local selUnit = if selected then units[selected] else nil
	self:_rescale(PANEL_W, cardMode)
	self.info = { Ui = ui, Units = units, Members = members, CardMode = cardMode }
	local at: { [string]: { number } } = if cardMode then AT_CARDS else AT

	local function place(gui: any, spot: { number })
		gui.Position = UDim2.fromOffset(spot[1], spot[2])
		gui.Size = UDim2.fromOffset(spot[3], spot[4])
		table.insert(self.shown, gui)
		return gui
	end

	place(board(self.panel, { Name = "Info" }), at.Info)
	-- 유닛 바꾸기 단추줄(행동 순서대로 ①②③) — 3D 클릭이 안 돼도 고를 수 있다
	local picks = if cardMode then nil else place(make("Frame", { Name = "Picks", BackgroundTransparency = 1 }, self.panel), AT.Picks)
	for index, id in if picks then order else {} do
		local pick = make("TextButton", {
			Name = "Pick" .. index,
			Position = UDim2.fromOffset((index - 1) * 42, 0),
			Size = UDim2.fromOffset(38, AT.Picks[4]),
			AutoButtonColor = false,
			BackgroundColor3 = Color3.fromRGB(43, 32, 24),
			BorderSizePixel = 0,
			Text = tostring(index),
			TextColor3 = if id == selected then RED else BONE,
			Font = Enum.Font.GrenzeGotisch,
			TextSize = 27,
		}, picks)
		onClick(self, pick, function()
			self.callbacks.Select(id)
		end)
	end

	-- 턴 시작(초상화 칸 위)
	local begin = place(make("ImageButton", { Name = "BeginTurn", AutoButtonColor = true, BackgroundColor3 = RED, BorderSizePixel = 0 }, self.panel), at.Begin)
	if not UiSkin.Set(begin, "TurnStart") then
		label(begin, "턴 시작", UDim2.new(), UDim2.fromScale(1, 1), { Font = Enum.Font.GothamBlack, TextSize = 30, TextXAlignment = Enum.TextXAlignment.Center })
	end
	onClick(self, begin, function()
		self.callbacks.Begin()
	end)

	if cardMode then
		self:_cards(party.Cards, members, units, selected, party.Steps, ui.Push)
	end

	-- 유도(책상 위 명패): 누르면 '적 고르기', 적 진형 칸을 누르면 그 적에게 붙는다. 붙은 유닛이면 '유도 적 이름'(누르면 뗀다)
	local left2, per = party.HomingLeft or 0, party.HomingPerTurn or 3
	local attached = selUnit ~= nil and selUnit.Homing == true
	local picking = ui.Picking ~= nil and ui.Picking == selected
	local usable = selUnit ~= nil and (attached or picking or left2 > 0)
	local targetName = if attached and selUnit.HomingTarget and units[selUnit.HomingTarget] then units[selUnit.HomingTarget].Name else nil
	local homing = place(
		make("ImageButton", { Name = "HomingButton", AutoButtonColor = usable, BackgroundColor3 = Color3.fromRGB(170, 126, 84), BorderSizePixel = 0 }, self.panel),
		if cardMode then { HandView.SLOT_X + (party.Cards.ActionMax or 0) * (HandView.SLOT_W + HandView.SLOT_GAP) + 262, 6, 104, 34 } else AT.Homing
	)
	UiSkin.Set(homing, "Plaque")
	homing.Visible = ui.Push == nil -- 비켜설 유닛 고르는 판이 이 자리를 덮는다
	homing.ImageColor3 = if picking or attached then Color3.fromRGB(255, 176, 150) elseif usable then Color3.new(1, 1, 1) else Color3.fromRGB(122, 112, 104)
	for i, text in {
		if attached and targetName then "유도 " .. targetName else "유도",
		if picking then "적을 고른다" elseif attached then "누르면 뗌" else string.format("남은 수 %d / %d", left2, per),
	} do
		label(homing, text, UDim2.fromOffset(4, if i == 1 then 4 else 18), UDim2.new(1, -8, 0, if i == 1 then 14 else 11), { Font = Enum.Font.GothamBlack, TextSize = if i == 1 then 13 else 10, TextColor3 = if picking or attached then PAPER_RED else BURNT, TextXAlignment = Enum.TextXAlignment.Center, TextTruncate = Enum.TextTruncate.AtEnd }):SetAttribute("NoOutline", true)
	end
	onClick(self, homing, function()
		if not selected then
			return
		end
		if picking then
			self.callbacks.HomingPick(nil)
		elseif attached then
			self.callbacks.Homing(selected, false)
		elseif left2 > 0 then
			self.callbacks.HomingPick(selected)
		end
	end)

	self:_unitInfo(self.peek or selected)
	if not (selMember and selUnit) then
		return
	end

	-- 스킬 칸: Class = 1~3스킬, Upgrade = 서브클래스, Common = 가드·호흡. 버튼 이름 Slot<스킬 번호>(smoke_director 가 누른다)
	-- 짜임: 윗줄 = 이름(왼쪽) + 피해(오른쪽), 붓줄 / 아랫줄 = 스테미나(왼쪽) + 범위 그림(오른쪽). 가드·호흡은 이름만
	local basicId = if snapshot.Preview and snapshot.Preview[selected :: string] then snapshot.Preview[selected :: string].SkillId else nil
	local function slot(parent: Instance, index: number, skill: any, x: number, w: number, h: number, size: string)
		local chosen = selUnit.Chosen == skill.Id
		local cooldown = skill.CooldownLeft or 0
		local lacking = (skill.StaminaCost or 0) > (selMember.Stamina or 0)
		local why = if cooldown > 0 then string.format("대기 %d턴", cooldown) elseif skill.Blocked then "카드로 잠김" elseif lacking then "스테미나 부족" else nil
		local button = make("TextButton", { Name = "Slot" .. index, Position = UDim2.fromOffset(x, 0), Size = UDim2.fromOffset(w, h), AutoButtonColor = false, BackgroundTransparency = 1, Text = "" }, parent)
		-- 이 턴에 쓸 행동: 고른 것은 붉게, 고르지 않았으면 기본 공격에 흰 줄
		local default = not selUnit.Chosen and basicId == skill.Id
		local small = size ~= "Class"
		local damage = not small and not why and (skill.Damage or 0) > 0
		local nameH = if small then h - 18 else 30
		local nameW = w - 14 - (if damage then 46 else 0)
		-- 글자 크기는 이름 길이로 고른다(TextScaled 는 판 배율 UIScale 과 엇갈려 작게 나온다). 한 줄에 안 들면 작은 글자로 두 줄
		local fit = math.floor(nameW / math.max(utf8.len(skill.Name) or #skill.Name, 1))
		label(button, skill.Name, UDim2.fromOffset(8, 4), UDim2.fromOffset(nameW, nameH), {
			Font = Enum.Font.GothamBlack,
			TextSize = math.clamp(fit, 12, if small then 17 else 20),
			TextWrapped = true,
			TextTruncate = Enum.TextTruncate.AtEnd,
			TextXAlignment = if small then Enum.TextXAlignment.Center else Enum.TextXAlignment.Left,
			TextYAlignment = Enum.TextYAlignment.Bottom,
			TextColor3 = if chosen then RED else BONE,
			TextTransparency = if why then 0.6 else 0,
		})
		if chosen or default then
			brush(button, UDim2.fromOffset(6, nameH + 5), UDim2.new(1, -14, 0, 5), if chosen then RED else BONE)
		end
		if why then
			label(button, why, UDim2.fromOffset(8, h - 17), UDim2.new(1, -14, 0, 14), { TextSize = 12, TextColor3 = RED, TextXAlignment = if small then Enum.TextXAlignment.Center else Enum.TextXAlignment.Left })
		elseif not small then
			if damage then
				label(button, tostring(skill.Damage), UDim2.new(1, -52, 0, 4), UDim2.fromOffset(44, nameH), {
					TextSize = 24,
					Font = Enum.Font.GothamBlack,
					TextColor3 = if chosen then RED else BONE,
					TextXAlignment = Enum.TextXAlignment.Right,
					TextYAlignment = Enum.TextYAlignment.Bottom,
				})
			end
			if (skill.StaminaCost or 0) > 0 then
				label(button, "스테미나 " .. skill.StaminaCost, UDim2.fromOffset(8, h - 19), UDim2.new(1, -60, 0, 14), { TextSize = 12, TextColor3 = MUTED })
			end
			self:_shapeIcon(button, skill, h - 6)
		end
		local skillId = skill.Id
		onClick(self, button, function()
			-- 이미 고른 스킬을 다시 누르면 고름을 지운다(기본 공격)
			self.callbacks.Choose(selected :: string, if chosen then nil else skillId)
		end)
		-- 마우스를 올리면: 격자에 범위 미리보기 + 솔로 스킬 바와 같은 설명창
		onHover(self, button, nil, function(on: boolean)
			self.callbacks.Hover(if on then skillId else nil, selected)
			self.callbacks.TipSkill(if on then skill else nil, button)
		end)
	end
	-- 스킬 카드: 양피지 위에 그림·이름·한 줄 정보. 누름·마우스 올림은 slot 과 같다(버튼 이름 Slot<번호>)
	local function card(parent: Instance, index: number, skill: any, x: number)
		local chosen = selUnit.Chosen == skill.Id
		local cooldown = skill.CooldownLeft or 0
		local lacking = (skill.StaminaCost or 0) > (selMember.Stamina or 0)
		local why = if cooldown > 0 then string.format("대기 %d턴", cooldown) elseif skill.Blocked then "카드로 잠김" elseif lacking then "스테미나 부족" else nil
		local k = SKILL_CARD_W / PAPER_W
		local button = make("ImageButton", { Name = "Slot" .. index, Position = UDim2.fromOffset(x, 2), Size = UDim2.fromOffset(SKILL_CARD_W, SKILL_CARD_H), AutoButtonColor = false, BackgroundTransparency = 1, ScaleType = Enum.ScaleType.Crop, ClipsDescendants = true }, parent)
		UiSkin.Set(button, "SkillPaper_" .. skill.CardGrade)
		button.ImageRectSize = Vector2.new(PAPER_W, SKILL_CARD_H / k)
		if why then
			button.ImageTransparency = 0.35
		end
		local art = UiSkin.SkillArt[skill.Id]
		if art and art ~= "" then
			make("ImageLabel", { Name = "Art", Image = art, BackgroundTransparency = 1, Position = UDim2.fromOffset(PAPER_ART[1] * k, PAPER_ART[2] * k), Size = UDim2.fromOffset(PAPER_ART[3] * k, PAPER_ART[4] * k), ScaleType = Enum.ScaleType.Fit }, button)
		end
		local function ink(text: string, y: number, h: number, size: number, color: Color3)
			local words = label(button, text, UDim2.fromOffset(PAPER_ART[1] * k, y * k), UDim2.fromOffset(PAPER_ART[3] * k, h * k), {
				Font = Enum.Font.GothamBold,
				TextSize = size,
				TextColor3 = color,
				TextXAlignment = Enum.TextXAlignment.Center,
				TextTruncate = Enum.TextTruncate.AtEnd,
			})
			pcall(function()
				words:SetAttribute("NoOutline", true)
			end)
		end
		local nameFit = math.floor(PAPER_ART[3] * k / math.max(utf8.len(skill.Name) or #skill.Name, 1))
		ink(skill.Name, PAPER_NAME_Y, PAPER_NAME_H, math.clamp(nameFit, 10, 14), if chosen then PAPER_RED else PAPER_INK)
		if chosen then
			brush(button, UDim2.fromOffset(PAPER_ART[1] * k, (PAPER_NAME_Y + PAPER_NAME_H) * k), UDim2.fromOffset(PAPER_ART[3] * k, 3), PAPER_RED)
		end
		local info = if why then why else string.format("%s스테미나 %d", if (skill.Damage or 0) > 0 then "피해 " .. BattleSkills.DamageText(skill) .. "  " else "", skill.StaminaCost or 0)
		ink(info, PAPER_NAME_Y + PAPER_NAME_H + 6, 40, 11, if why then PAPER_RED else PAPER_INK)
		local skillId = skill.Id
		onClick(self, button, function()
			self.callbacks.Choose(selected :: string, if chosen then nil else skillId)
		end)
		onHover(self, button, nil, function(on: boolean)
			self.callbacks.Hover(if on then skillId else nil, selected)
			self.callbacks.TipSkill(if on then skill else nil, button)
		end)
	end
	-- 한 종류의 스킬들을 한 자리에: Class 는 칸마다 판 한 장, 나머지는 판 한 장을 파낸 선으로 가른다
	local kinds: { [string]: { { index: number, skill: any } } } = { Class = {}, Upgrade = {}, Common = {} }
	for index, skill in selMember.Skills do
		-- 스킬 카드 드로우: 이번 턴 손패에 없는 직업 스킬은 안 보인다
		if skill.InHand ~= false then
			table.insert(kinds[skill.Kind] or kinds.Class, { index = index, skill = skill })
		end
	end
	local class = if cardMode then {} else kinds.Class -- 카드 전투에선 직업 스킬 1~3 단추 없음(패가 대신한다)
	local cards = #class > 0
	for _, entry in class do
		cards = cards and UiSkin.Has("SkillPaper_" .. tostring(entry.skill.CardGrade))
	end
	local placed: { [string]: { number } } = AT
	if cards then
		-- 카드 자리만큼 가드|호흡·서브클래스를 오른쪽으로 민다
		local cx = AT.Class[1] + #class * (SKILL_CARD_W + CARD_GAP)
		placed = { Common = { cx, AT.Common[2], AT.Common[3], AT.Common[4] }, Upgrade = { cx + AT.Common[3] + CARD_GAP, AT.Upgrade[2], AT.Class[1] + AT.Class[3] - cx - AT.Common[3] - CARD_GAP, AT.Upgrade[4] } }
		local box = place(make("Frame", { Name = "ClassCards", BackgroundTransparency = 1 }, self.panel), { AT.Class[1], 0, #class * (SKILL_CARD_W + CARD_GAP), SKILL_CARD_H + 4 })
		for k, entry in class do
			card(box, entry.index, entry.skill, (k - 1) * (SKILL_CARD_W + CARD_GAP))
		end
	elseif #class > 0 then
		local gap = 10
		local w = math.floor((AT.Class[3] - gap * (#class - 1)) / #class)
		for k, entry in class do
			local box = place(board(self.panel, { Name = "ClassSkill" .. k }), { AT.Class[1] + (k - 1) * (w + gap), AT.Class[2], w, AT.Class[4] })
			slot(box, entry.index, entry.skill, 0, w, AT.Class[4], "Class")
		end
	end
	-- 카드 전투: 강화 스킬은 패의 플래티넘 카드, 가드·호흡은 패 머리글(_cards)
	for _, kind in if cardMode then {} else { "Upgrade", "Common" } do
		local list, spot = kinds[kind], placed[kind]
		if #list > 0 then
			local box = place(board(self.panel, { Name = kind .. "Skills" }), spot)
			local w = spot[3] / #list
			for k, entry in list do
				if k > 1 then
					groove(box, math.floor((k - 1) * w) - 1, 8, spot[4] - 16)
				end
				slot(box, entry.index, entry.skill, math.floor((k - 1) * w), math.floor(w), spot[4], kind)
			end
		end
	end
end

--[[
	유닛 정보 칸(이름 · 체력 · 스테미나 · 초상화 · 상태이상). 평소엔 고른 유닛, 패·행동 칸 카드에 마우스를 올리면 그 카드의 주인
	(2026-12-26 사용자). 고른 유닛은 그대로라 유도·배우 선택 대상이 바뀌지 않는다.
]]
function PartyHud:_unitInfo(selected: string?)
	self:_clearInfo()
	local ui, units, members, cardMode = self.info.Ui, self.info.Units, self.info.Members, self.info.CardMode
	local selUnit = if selected then units[selected] else nil
	local selMember = if selected then members[selected] else nil
	self.infoFor = selected
	if not (selMember and selUnit and selUnit.Alive) then
		return
	end
	local at: { [string]: { number } } = if cardMode then AT_CARDS else AT
	local function place(gui: any, spot: { number })
		gui.Position = UDim2.fromOffset(spot[1], spot[2])
		gui.Size = UDim2.fromOffset(spot[3], spot[4])
		table.insert(self.infoShown, gui)
		return gui
	end

	-- 퍼펫티어 배우 선택: 마리오네트 자리가 비어 있으면 단추가 뜬다(누르고 아군을 누르면 지목)
	if selMember and selMember.ActorPick and #selMember.ActorPick > 0 and self.callbacks.ActorPick then
		local actorOn = ui.ActorPicking == selected
		local actor = place(make("TextButton", {
			Name = "ActorButton",
			AutoButtonColor = false,
			BackgroundTransparency = 1,
			Text = if actorOn then "아군을 고른다" else "배우 선택",
			TextColor3 = if actorOn then RED else BONE,
			TextXAlignment = Enum.TextXAlignment.Right,
			Font = Enum.Font.GothamBlack,
			TextSize = 18,
		}, self.panel), at.Actor)
		onClick(self, actor, function()
			local pick = self.callbacks.ActorPick :: (string?) -> ()
			pick(if actorOn then nil else selected)
		end)
	end

	-- 이름 · 체력(빨강) · 스테미나(초록) 막대: 수는 막대 안에
	table.insert(self.infoShown, label(self.panel, selUnit.Name, UDim2.fromOffset(at.Name[1], at.Name[2]), UDim2.fromOffset(at.Name[3], at.Name[4]), { Font = Enum.Font.GothamBlack, TextSize = 20, TextTruncate = Enum.TextTruncate.AtEnd }))
	local function bar(name: string, spot: { number }, ratio: number, color: Color3, text: string)
		local track = place(make("Frame", { Name = name, BackgroundColor3 = BONE, BackgroundTransparency = 0.82, BorderSizePixel = 0 }, self.panel), spot)
		make("Frame", { Size = UDim2.fromScale(math.clamp(ratio, 0, 1), 1), BackgroundColor3 = color, BorderSizePixel = 0 }, track)
		local words = label(track, text, UDim2.fromOffset(6, 0), UDim2.new(1, -12, 1, 0), { TextSize = spot[4] - 4 })
		make("UIStroke", { Color = Color3.new(0, 0, 0), Thickness = 1, Transparency = 0.2, ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual }, words)
	end
	bar("HpBar", at.Hp, selUnit.Health / math.max(selUnit.MaxHealth, 1), RED, string.format("체력  %d / %d", math.ceil(selUnit.Health), selUnit.MaxHealth))
	bar("StaminaBar", at.Stamina, (selMember.Stamina or 0) / math.max(selMember.MaxStamina or 1, 1), GREEN, string.format("스테미나  %d / %d", math.floor(selMember.Stamina or 0), selMember.MaxStamina or 0))

	-- 오른쪽 칸: 위 초상화(그림이 올라오기 전엔 무대 인형 스탠딩) · 아래 상태이상 한 줄
	local right = place(if cardMode then make("Frame", { Name = "PortraitBox", BackgroundColor3 = Color3.new(0, 0, 0), BackgroundTransparency = 0.72, BorderSizePixel = 0 }, self.panel) else board(self.panel, { Name = "Right" }), at.Right)
	local portrait = PartyHud.PortraitKey(selMember)
	local picX, picY = if cardMode then 0 else 8, if cardMode then 0 else 6
	local picW, picH = at.Right[3] - picX * 2, at.Right[4] - (if cardMode then 0 else 54)
	if UiSkin.Has(portrait) then
		local image = make("ImageLabel", { Name = "Portrait", Position = UDim2.fromOffset(picX, picY), Size = UDim2.fromOffset(picW, picH), BackgroundTransparency = 1, ScaleType = Enum.ScaleType.Crop }, right)
		UiSkin.Set(image, portrait)
	else
		local stand = make("ViewportFrame", { Name = "Stand", Position = UDim2.fromOffset(picX, picY), Size = UDim2.fromOffset(picW, picH), BackgroundTransparency = 1 }, right)
		self:_fillStand(stand, selected :: string, if ui.StandOf then ui.StandOf(selected) else nil, selMember.ClassId)
	end
	if not cardMode then
		make("Frame", { Position = UDim2.fromOffset(10, picH + 9), Size = UDim2.new(1, -20, 0, 2), BackgroundColor3 = BONE, BackgroundTransparency = 0.72, BorderSizePixel = 0 }, right)
	end
	-- 효과 아이콘: 보호막·상태이상·직업 자원·음표는 솔로 효과 줄과 같은 아이콘+숫자(BattleHud.EffectIcon). 마우스를 올리면 설명
	local effects: { any } = {}
	for _, e in if ui.EffectsOf then ui.EffectsOf(selected) else {} do
		table.insert(effects, e)
	end
	if selUnit.Taunt and selUnit.Taunt > 0 then
		table.insert(effects, { Id = "Taunt", Name = "도발", Glyph = "도", Color = GOLD, Count = selUnit.Taunt, Desc = describe("도발") })
	end
	if selUnit.Homing then
		table.insert(effects, { Id = "HomingMark", Name = "유도", Glyph = "유", Color = GOLD, Desc = "고른 적이 선 행을 겨눈다. 그 적이 차례 전에 쓰러지면 자기 행 → 위 → 아래 행 순으로 겨눈다." })
	end
	if ui.Threatened and ui.Threatened[selected :: string] then
		table.insert(effects, { Id = "ThreatMark", Name = "예고 칸", Glyph = "危", Color = RED, Desc = "적의 공격이 이 칸에 온다. 가드를 고르면 받는 피해가 절반이 된다." })
	end
	local CHIP = if cardMode then 0.7 else 0.82
	local chipW = if at.Chips then at.Chips[3] else at.Right[3] - 16
	local chipRow = make("Frame", { Name = "Chips", Position = UDim2.fromOffset(8, picH + 15), Size = UDim2.fromOffset(math.floor(chipW / CHIP), 40), BackgroundTransparency = 1 }, if at.Chips then self.panel else right)
	local rows = 1
	if at.Chips then
		chipRow.Position = UDim2.fromOffset(at.Chips[1], at.Chips[2])
		table.insert(self.infoShown, chipRow)
		rows = if selMember.ActorPick and #selMember.ActorPick > 0 then 2 else 3
	end
	make("UIScale", { Scale = CHIP }, chipRow)
	local perRow = math.max(1, math.floor(chipW / CHIP / 42))
	for n, e in effects do
		if n > perRow * rows then
			break
		end
		local icon = BattleHud.EffectIcon(chipRow, e, n)
		icon.Position = UDim2.fromOffset((n - 1) % perRow * 42, (n - 1) // perRow * 43)
		onHover(self, icon, nil, function(on: boolean)
			self.callbacks.TipEffect(if on then e else nil, icon)
		end)
	end
end

-- 카드에 마우스를 올린 동안 유닛 정보 칸을 그 주인으로(nil = 고른 유닛으로 되돌림)
function PartyHud:_peek(id: string?)
	self.peek = id
	if id then
		if self.infoFor ~= id then
			self:_unitInfo(id)
		end
		return
	end
	-- 카드 사이 틈을 지날 때 깜빡이지 않게 조금 있다가 되돌린다
	task.delay(0.12, function()
		if not self.peek and self.panel.Parent and self.panel.Visible and self.infoFor ~= self.info.Ui.Selected then
			self:_unitInfo(self.info.Ui.Selected)
		end
	end)
end

function PartyHud:_clearInfo()
	-- 스탠딩 복제본은 뷰포트와 함께 지워지지 않게 먼저 떼어 둔다(같은 유닛이면 다시 쓴다)
	for _, stand in self.stands do
		stand.Clone.Parent = nil
	end
	for _, item in self.infoShown do
		item:Destroy()
	end
	table.clear(self.infoShown)
	self.clicks.ActorButton = nil
	self.infoFor = nil
end

--[[
	카드 전투 화면의 틀: 유닛마다 패 머리글(이름 · 체력 · 가드 · 호흡), 행동 칸, 리롤 두 단추, 되돌리기, 더미.
	카드 자체(뽑기·들기·날기·합치기·리롤·킵 움직임)는 HandView 가 맡고, 여기서는 카드마다 보일 글을 채워 넘긴다.
]]
function PartyHud:_cards(cards: any, members: { [string]: any }, units: any, selected: string?, steps: any?, push: any?)
	local stances = cards.Stances or {}
	local mults = cards.GradeMult or {}
	local full = #cards.Actions >= (cards.ActionMax or 0)
	local function graded(damage: number, grade: string): number
		return math.floor(damage * (mults[grade] or 1) + 0.5)
	end
	local function cardOf(entry: any): any
		local member, view = members[entry.Unit], nil
		for _, item in if member then member.Skills else {} do
			if item.Id == entry.SkillId then
				view = item
			end
		end
		local why: string? = nil
		if stances[entry.Unit] then
			why = "가드·호흡 중"
		elseif view and (view.CooldownLeft or 0) > 0 then
			why = string.format("대기 %d턴", view.CooldownLeft)
		elseif view and view.Blocked then
			why = "카드로 잠김"
		elseif view and (view.StaminaCost or 0) > (member.Stamina or 0) then
			why = "스테미나 부족"
		end
		local motionDamage = if view and view.MotionDamage then {} else nil
		for index, damage in if motionDamage then view.MotionDamage else {} do
			motionDamage[index] = graded(damage, entry.Grade)
		end
		return {
			Key = entry.Key,
			Unit = entry.Unit,
			SkillId = entry.SkillId,
			Grade = entry.Grade,
			Keep = entry.Keep,
			From = entry.From,
			Special = entry.Slot == nil,
			Name = if view then view.Name else (nameOfId(tostring(entry.SkillId)) or "?"),
			Damage = if view then graded(view.Damage or 0, entry.Grade) else 0,
			MotionDamage = motionDamage,
			Stamina = if view then view.StaminaCost or 0 else 0,
			Why = why,
			View = view,
		}
	end
	-- 유닛 순서 = 엔진의 패 순서(Id 순)
	local groups: { any } = {}
	local byUnit: { [string]: any } = {}
	for id, member in members do
		local unit = units[id]
		if unit and unit.Alive and not unit.Summon and member.ClassId then
			local group = { Unit = id, Cards = {} }
			byUnit[id] = group
			table.insert(groups, group)
		end
	end
	table.sort(groups, function(a, b)
		return a.Unit < b.Unit
	end)
	local kept = 0
	for _, entry in cards.Hand do
		kept += if entry.Keep then 1 else 0
		if byUnit[entry.Unit] then
			table.insert(byUnit[entry.Unit].Cards, cardOf(entry))
		end
	end
	local slots: { [number]: any } = {}
	for i, action in cards.Actions do
		if action.Kind == "Use" and action.Key then
			local card = cardOf(action)
			card.Why = nil -- 이미 넣은 카드는 흐리지 않는다
			slots[i] = card
		end
	end

	local frame = make("Frame", { Name = "CardFrame", BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1) }, self.panel)
	table.insert(self.shown, frame)
	local function picture(name: string, skin: string, x: number, y: number, w: number, h: number): any
		local image = make("ImageLabel", { Name = name, Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), BackgroundTransparency = 1 }, frame)
		UiSkin.Set(image, skin)
		return image
	end
	-- 나무 명패 단추. tint 로 물들인다(못 누르면 어둡게)
	local function plate(name: string, x: number, y: number, w: number, h: number, tint: Color3, on: boolean): any
		local button = make("ImageButton", { Name = name, Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), AutoButtonColor = on, BackgroundColor3 = Color3.fromRGB(170, 126, 84), BorderSizePixel = 0 }, frame)
		UiSkin.Set(button, "Plaque")
		button.ImageColor3 = if on then tint else Color3.fromRGB(122, 112, 104)
		return button
	end
	local function burnt(parent: Instance, text: string, pos: UDim2, size: UDim2, props: { [string]: any })
		props.Font, props.TextColor3 = Enum.Font.GothamBlack, props.TextColor3 or BURNT
		label(parent, text, pos, size, props):SetAttribute("NoOutline", true)
	end
	local function centered(parent: Instance, text: string, y: number, h: number, size: number, color: Color3?, fade: number?)
		burnt(parent, text, UDim2.fromOffset(0, y), UDim2.new(1, 0, 0, h), { TextXAlignment = Enum.TextXAlignment.Center, TextSize = size, TextColor3 = color, TextTransparency = fade or 0 })
	end

	-- 유닛 머리글: 이름(누르면 그 유닛을 고른다) · 체력 줄 · 가드 · 호흡
	local counts = {}
	for i, group in groups do
		counts[i] = #group.Cards
	end
	local rects = HandView.Layout(counts)
	for i, group in groups do
		local id, rect, unit, member = group.Unit, rects[i], units[group.Unit], members[group.Unit]
		local color = PartyHud.ClassColor(unit.ClassId)
		-- 고른 유닛의 명패는 밝고 이름이 붉다
		local head = plate("Head" .. i, rect.X, HEAD_Y, rect.W, HEAD_H, if id == selected then Color3.new(1, 1, 1) else Color3.fromRGB(196, 184, 172), true)
		make("Frame", { Position = UDim2.fromOffset(3, 3), Size = UDim2.new(0, 3, 1, -6), BackgroundColor3 = color, BorderSizePixel = 0 }, head)
		local track = make("Frame", { Position = UDim2.new(0, 8, 1, -5), Size = UDim2.new(1, -64, 0, 2), BackgroundColor3 = BURNT, BackgroundTransparency = 0.5, BorderSizePixel = 0 }, head)
		make("Frame", { Size = UDim2.fromScale(math.clamp(unit.Health / math.max(unit.MaxHealth, 1), 0, 1), 1), BackgroundColor3 = PAPER_RED, BorderSizePixel = 0 }, track)
		burnt(head, unit.Name, UDim2.fromOffset(9, 1), UDim2.new(1, -65, 1, -5), { TextSize = 10, TextTruncate = Enum.TextTruncate.AtEnd, TextColor3 = if id == selected then PAPER_RED else BURNT })
		onClick(self, head, function()
			self.callbacks.Select(id)
		end)
		local right = rect.X + rect.W - 3
		for index = #member.Skills, 1, -1 do
			local skill = member.Skills[index]
			if skill.Kind ~= "Common" then
				continue
			end
			right -= 26
			local on = stances[id] == skill.Id
			local button = plate("Stance" .. i .. skill.Id, right, HEAD_Y + 2, 25, HEAD_H - 4, if on then Color3.fromRGB(230, 74, 56) else Color3.fromRGB(116, 100, 88), true)
			label(button, skill.Name, UDim2.new(), UDim2.fromScale(1, 1), { Font = Enum.Font.GothamBlack, TextSize = 9, TextXAlignment = Enum.TextXAlignment.Center })
			onClick(self, button, function()
				local use = self.callbacks.UseSkill
				if use then
					use(id, skill.Id)
				end
			end)
			onHover(self, button, nil, function(over: boolean)
				self.callbacks.TipSkill(if over then skill else nil, button)
			end)
		end
		-- 월 필그림: 옆 아군 대신 맞기 켜고 끄기
		if member.Cover ~= nil then
			right -= 26
			local button = plate("Cover" .. i, right, HEAD_Y + 2, 25, HEAD_H - 4, if member.Cover then Color3.fromRGB(255, 196, 92) else Color3.fromRGB(116, 100, 88), true)
			label(button, "대신", UDim2.new(), UDim2.fromScale(1, 1), { Font = Enum.Font.GothamBlack, TextSize = 9, TextXAlignment = Enum.TextXAlignment.Center })
			onClick(self, button, function()
				local cover = self.callbacks.Cover
				if cover then
					cover(id, not member.Cover)
				end
			end)
		end
	end

	-- 행동 칸(카드 모양 자리). 넣은 카드는 HandView 가 그 위에 앉힌다. 누르면 되가져온다
	local sw, sh = HandView.SLOT_W, HandView.SLOT_H
	for i = 1, cards.ActionMax or 0 do
		local action = cards.Actions[i]
		local x = HandView.SLOT_X + (i - 1) * (sw + HandView.SLOT_GAP)
		local slot = make("ImageButton", { Name = "Action" .. i, Position = UDim2.fromOffset(x, HandView.SLOT_Y), Size = UDim2.fromOffset(sw, sh), AutoButtonColor = false, BackgroundColor3 = INK, BorderSizePixel = 0 }, frame)
		UiSkin.Set(slot, "SlotMark")
		if not action then
			label(slot, tostring(i), UDim2.new(), UDim2.fromScale(1, 1), { Font = Enum.Font.GrenzeGotisch, TextSize = 30, TextXAlignment = Enum.TextXAlignment.Center, TextColor3 = Color3.fromRGB(204, 158, 108), TextTransparency = 0.25 })
		elseif action.Kind == "Reroll" then
			centered(slot, if action.What == "Kind" then "종류" else "등급", 15, 14, 12, GOLD)
			centered(slot, "리롤", 29, 14, 11, BONE)
		elseif slots[i] then
			local card = slots[i]
			if not action.Locked then
				onClick(self, slot, function()
					local back = self.callbacks.ReturnCard
					if back then
						back(i)
					end
				end)
			end
			onHover(self, slot, nil, function(over: boolean)
				self.callbacks.Hover(if over then card.SkillId else nil, card.Unit)
				self.callbacks.TipSkill(if over then card.View else nil, slot)
				self:_peek(if over then card.Unit else nil)
			end)
		end
	end

	-- 리롤 두 단추 + 남은 횟수 점 · 되돌리기 · 킵 안내 · 더미
	local noteX = HandView.SLOT_X + (cards.ActionMax or 0) * (sw + HandView.SLOT_GAP) + 8
	local x = noteX
	local left, max = cards.RerollLeft or 0, cards.RerollMax or 0
	if not push then -- 고르는 중엔 이 줄을 아예 안 만든다(덮어만 두면 판 뒤의 단추가 눌린다)
		for _, what in { "Kind", "Grade" } do
			local on = left > 0 and not full
			local button = plate("Reroll" .. what, x, 6, 88, 34, Color3.new(1, 1, 1), on)
			centered(button, REROLL_NAMES[what], 5, 14, 13)
			centered(button, REROLL_TIPS[what], 19, 10, 8, nil, 0.25)
			onClick(self, button, function()
				local reroll = self.callbacks.Reroll
				if on and reroll then
					reroll(what)
				end
			end)
			x += 93
		end
		local undo = plate("UndoButton", x, 6, 62, 34, Color3.fromRGB(255, 176, 150), cards.CanUndo == true)
		centered(undo, "되돌리기", 0, 33, 12)
		onClick(self, undo, function()
			local back = self.callbacks.Undo
			if cards.CanUndo and back then
				back()
			end
		end)
		for i = 1, max do
			local dot = make("Frame", { Name = "RerollDot" .. i, Position = UDim2.fromOffset(noteX + 3 + (i - 1) * 12, 46), Size = UDim2.fromOffset(8, 8), BackgroundColor3 = if i <= left then GOLD else MUTED, BackgroundTransparency = if i <= left then 0 else 0.6, BorderSizePixel = 0, Rotation = 45 }, frame)
			dot.Parent = frame
		end
		label(frame, string.format("리롤 %d번   고정 %d / %d", left, kept, cards.KeepMax or 0), UDim2.fromOffset(noteX + max * 12 + 6, 43), UDim2.fromOffset(110, 14), { TextSize = 10, TextColor3 = if kept > 0 then GOLD else BONE })
		-- 발걸음(회사/발걸음_사양.md): 남은 만큼 발자국이 찍혀 있고 쓰면 지워진다 · 이동 무르기 · 두 걸음을 리롤 한 번으로
		if steps then
			local sx = noteX + 154
			for i = 1, steps.Max do
				local on = i <= steps.Left
				for _, part in { { 0, 0, 8, 9 }, { 1.5, 10.5, 5, 4.5 } } do
					local mark = make("Frame", { Name = "Step" .. i, Position = UDim2.fromOffset(sx + (i - 1) * 13 + part[1], (if i % 2 == 0 then 39 else 42) + part[2]), Size = UDim2.fromOffset(part[3], part[4]), Rotation = 12, BackgroundColor3 = if on then BONE else INK, BackgroundTransparency = if on then 0 else 0.55, BorderSizePixel = 0 }, frame)
					make("UICorner", { CornerRadius = UDim.new(0.5, 0) }, mark)
				end
			end
			label(frame, if steps.Free then "첫 턴 배치는 공짜" else string.format("발걸음 %d", steps.Left), UDim2.fromOffset(sx + steps.Max * 13 + 4, 43), UDim2.fromOffset(90, 14), { TextSize = 10, TextColor3 = if steps.Left > 0 then BONE else MUTED })
			local undoMove = plate("StepUndo", sx + 138, 41, 58, 17, Color3.fromRGB(255, 176, 150), steps.CanUndo == true)
			centered(undoMove, "이동 무르기", 0, 16, 9)
			onClick(self, undoMove, function()
				if steps.CanUndo and self.callbacks.UndoStep then
					self.callbacks.UndoStep()
				end
			end)
			local canTrade = steps.Left >= steps.Trade
			local trade = plate("StepTrade", sx + 200, 41, 76, 17, Color3.new(1, 1, 1), canTrade)
			centered(trade, string.format("%d걸음 → 리롤 1", steps.Trade), 0, 16, 9)
			onClick(self, trade, function()
				if canTrade and self.callbacks.TradeSteps then
					self.callbacks.TradeSteps()
				end
			end)
		end
	end
	-- 겹친 자리: 누가 비켜설지 고른다(어디로는 칸을 누르거나 WASD). 전장 칸을 가리지 않게 리롤 줄 자리에 놓는다
	if push then
		local cover = board(frame, { Name = "PushBoard", Position = UDim2.fromOffset(noteX - 4, 3), Size = UDim2.fromOffset(436, 56), ZIndex = 5, Active = true })
		label(cover, "이동시킬 유닛", UDim2.fromOffset(8, 0), UDim2.fromOffset(148, 56), { TextSize = 16, TextXAlignment = Enum.TextXAlignment.Center, ZIndex = 6 })
		for i, id in { push.Other, push.Id } do
			local on = push.Who == id
			local pick = plate("PushWho" .. i, 0, 11, 96, 34, if on then Color3.fromRGB(255, 176, 150) else Color3.fromRGB(150, 138, 126), true)
			pick.Parent, pick.Position, pick.ZIndex = cover, UDim2.fromOffset(160 + (i - 1) * 101, 11), 6
			burnt(pick, if units[id] then units[id].Name else id, UDim2.new(), UDim2.fromScale(1, 1), { TextXAlignment = Enum.TextXAlignment.Center, TextSize = 13, TextColor3 = if on then PAPER_RED else BURNT, ZIndex = 7 })
			onClick(self, pick, function()
				if self.callbacks.PushWho then
					self.callbacks.PushWho(id)
				end
			end)
		end
		local cancel = plate("PushCancel", 0, 11, 62, 34, Color3.fromRGB(150, 138, 126), true)
		cancel.Parent, cancel.Position, cancel.ZIndex = cover, UDim2.fromOffset(364, 11), 6
		burnt(cancel, "취소", UDim2.new(), UDim2.fromScale(1, 1), { TextXAlignment = Enum.TextXAlignment.Center, TextSize = 13, ZIndex = 7 })
		onClick(self, cancel, function()
			if self.callbacks.PushWho then
				self.callbacks.PushWho(nil)
			end
		end)
	end
	-- 카드 더미
	local deck = HandView.DECK
	for i = 3, 1, -1 do
		if i == 3 then
			local shade = picture("DeckShadow", "CardGlow", deck[1] - 21, deck[2] - 29, 48, 68)
			shade.ImageColor3, shade.ImageTransparency = Color3.fromRGB(14, 8, 4), 0.35
		end
		picture("Deck" .. i, "CardBack", deck[1] - 18 - (i - 2) * 1.5, deck[2] - 29 - (2 - i) * 1.5, 36, 58.5).Rotation = (i - 1) * 1.6
	end

	-- 움직이는 카드
	local call = self.callbacks
	if not self.hand then
		self.hand = HandView.new(self.panel, {
			Play = function(key: number)
				if call.PlayCard then
					call.PlayCard(key)
				end
			end,
			Move = function(key: number, to: number)
				if call.MoveCard then
					call.MoveCard(key, to)
				end
			end,
			Keep = function(key: number)
				if call.KeepCard then
					call.KeepCard(key)
				end
			end,
			Hover = function(card: any?, gui: any)
				call.Hover(if card then card.SkillId else nil, if card then card.Unit else nil)
				call.TipSkill(if card then card.View else nil, gui)
				self:_peek(if card then card.Unit else nil)
			end,
		})
	end
	self.hand:Sync({ Serial = cards.Serial or 0, Event = cards.Last or "", Groups = groups, Slots = slots, SlotMax = cards.ActionMax or 0, SlotUsed = #cards.Actions })
	-- 누름을 이름으로도(Lune 점검용)
	for index, entry in cards.Hand do
		self.clicks["Hand" .. index] = function()
			if call.PlayCard then
				call.PlayCard(entry.Key)
			end
		end
	end
end

-- 스킬 슬롯의 작은 범위 그림: 적 진영 6×3 에 맞는 칸을 밝힌다(가운데 행에서 쐈을 때)
function PartyHud:_shapeIcon(slot: any, skill: any, bottom: number)
	local skillDef = BattleSkills.ById(skill.Id)
	if not skillDef then
		return
	end
	local ok, cells = pcall(function()
		local grid = BattleGrid.New(BattleGrid.DEFAULT_WIDTH, BattleGrid.DEFAULT_HEIGHT)
		local lit: { [string]: boolean } = {}
		for _, shape in BattleSkills.AllShapes(skillDef) do
			for _, cell in BattleSkills.Cells(grid, "Ally", 2, shape, skill.Grow or 0, 3) do
				if cell.Side == "Enemy" then
					lit[cell.X .. "," .. cell.Y] = true
				end
			end
		end
		return lit
	end)
	if not ok then
		return
	end
	local size = 5
	local holder = make("Frame", { Name = "Shape", AnchorPoint = Vector2.new(1, 1), Position = UDim2.new(1, -10, 0, bottom), Size = UDim2.fromOffset(size * 6 + 5, size * 3 + 2), BackgroundTransparency = 1 }, slot)
	-- 화면에서 적 진영은 [1][2]…[6] 순서(x=1 이 중앙선 쪽 = 왼쪽)
	for y = 1, 3 do
		for x = 1, 6 do
			make("Frame", { Position = UDim2.fromOffset((x - 1) * (size + 1), (y - 1) * (size + 1)), Size = UDim2.fromOffset(size, size), BackgroundColor3 = if cells[x .. "," .. y] then Color3.fromRGB(235, 90, 80) else MUTED, BackgroundTransparency = if cells[x .. "," .. y] then 0 else 0.7, BorderSizePixel = 0 }, holder)
		end
	end
end

-- 스탠딩 뷰포트: 무대 인형(stage)을 복제해 정면 3/4 에서 비춘다. 같은 유닛이면 복제본을 다시 쓴다
function PartyHud:_fillStand(stand: any, id: string, stage: Model?, classId: string?)
	if not stage then
		self.standFailed = true -- 무대 인형이 아직 없다 — 다음 갱신 때 다시(BattleClient 가 NeedsStand 로 본다)
		return
	end
	local held = self.stands[id]
	if not held or held.Stage ~= stage or held.ClassId ~= classId then
		if held then
			held.Clone:Destroy()
			self.stands[id] = nil
		end
		local was = stage.Archivable
		stage.Archivable = true -- 플레이어 캐릭터는 Archivable 이 꺼져 있을 수 있다: 잠깐 켜고 복제
		local clone = stage:Clone()
		stage.Archivable = was
		local parts = 0
		for _, d in if clone then clone:GetDescendants() else {} do
			if d:IsA("BaseScript") or d:IsA("Sound") or d:IsA("BillboardGui") or d:IsA("Highlight") then
				d:Destroy()
			elseif d:IsA("BasePart") then
				d.Anchored = true
				d.CanCollide = false
				parts += 1
			end
		end
		if not clone or parts < 3 then
			-- 복제 실패/덜 불러온 캐릭터: 쓰지 않고 다음 갱신 때 다시 시도
			if clone then
				clone:Destroy()
			end
			self.standFailed = true
			return
		end
		held = { Clone = clone, Stage = stage, ClassId = classId }
		self.stands[id] = held
	end
	local clone = held.Clone
	clone.Parent = stand
	local root = clone:FindFirstChild("HumanoidRootPart")
	local at = if root and root:IsA("BasePart") then root.CFrame else CFrame.new()
	local facing = at.LookVector
	-- 몸(머리·몸통·팔다리)의 위아래 끝으로 키를 재어 전신이 창 세로의 약 76% 를 채우게 한다(무기·이펙트 상자는 빼고). 정면에서 30° 옆
	local minY, maxY = math.huge, -math.huge
	for _, name in { "Head", "Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg" } do
		local part = clone:FindFirstChild(name)
		if part and part:IsA("BasePart") then
			minY = math.min(minY, part.Position.Y - part.Size.Y / 2)
			maxY = math.max(maxY, part.Position.Y + part.Size.Y / 2)
		end
	end
	if minY >= maxY then
		minY, maxY = at.Position.Y - 3, at.Position.Y + 2.5 -- 몸을 못 찾으면(Lune 흉내) 보통 R6 키
	end
	local height = maxY - minY
	local fov = 40
	local distance = (height / 0.76) / 2 / math.tan(math.rad(fov / 2))
	local side = facing:Cross(Vector3.yAxis)
	local target = Vector3.new(at.Position.X, (minY + maxY) / 2, at.Position.Z)
	local cam = make("Camera", { FieldOfView = fov }, stand)
	cam.CFrame = CFrame.lookAt(target + (facing * math.cos(math.rad(30)) + side * math.sin(math.rad(30))) * distance, target)
	stand.CurrentCamera = cam
	stand.Ambient = Color3.fromRGB(200, 200, 210)
	stand.LightColor = Color3.fromRGB(255, 246, 228)
	stand.LightDirection = (facing * 0.6 - side * 0.5 - Vector3.yAxis).Unit
end

-- 스탠딩을 못 만들었나(무대 인형이 없거나 복제 실패) — BattleClient 가 잠시 뒤 다시 그리게 한다
function PartyHud:NeedsStand(): boolean
	return self.standFailed == true
end

return PartyHud
