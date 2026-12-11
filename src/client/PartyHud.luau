--!strict
--[[
	PartyHud — 파티 전투 화면(2026-11-08, 파티전투_사양.md). 그리기와 클릭만 한다 — 서버 통신·무대는 BattleClient.

	  위 띠        행동 순서: 유닛 카드 → … → 적. 준비 단계엔 지금 자리로 센 순서(자리를 바꾸면 바로 다시 맨다),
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
local Keywords = require(ReplicatedStorage.Shared.Keywords)
local BattleHud = require(script.Parent.BattleHud)
local PartyDefinitions = require(ReplicatedStorage.Shared.PartyDefinitions)

local UiSkin = require(script.Parent.UiSkin)

local PartyHud = {}
PartyHud.__index = PartyHud

local INK = Color3.fromRGB(21, 17, 15)
local BONE = Color3.fromRGB(235, 226, 205)
local MUTED = Color3.fromRGB(146, 138, 124)
local GOLD = Color3.fromRGB(236, 186, 78)
local RED = Color3.fromRGB(216, 57, 44)

local GREEN = Color3.fromRGB(104, 178, 88) -- 스테미나(2026-12-05 사용자 "파랑은 저거 초록색으로")

local CARD_W, CARD_H = 158, 48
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
	Homing = { 20, 110, 218, 28 }, -- 유도
	Actor = { 128, 110, 110, 28 }, -- 퍼펫티어 배우 선택(유도 오른쪽)
	Common = { 258, 6, 168, 50 }, -- 가드 | 호흡
	Upgrade = { 434, 6, 344, 50 }, -- 서브클래스 스킬
	Class = { 258, 64, 520, 82 }, -- 1~3스킬(셋으로 나눈다)
	Right = { 788, 0, 204, 146 }, -- 초상화(위) + 상태이상(아래 한 줄)
	Begin = { 800, -60, 180, 54 }, -- 턴 시작(띠 위)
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

--[[
	카드 전투(2026-12-11, 회사/카드전투_사양.md): 패 7장 줄 = 판 아래쪽 줄(Class 자리 아래), 행동 칸 줄 = 판 위(턴 시작 왼쪽).
	패 카드는 양피지 위쪽만 잘라 쓴다(그림·이름·한 줄 정보) + 맨 아래 유닛 색 띠에 유닛 이름.
]]
local HAND_AT = { 258, 58 } -- 패 줄 왼쪽 위(판 기준)
local HAND_W, HAND_H, HAND_GAP, HAND_BAND = 71, 88, 4, 14
local ACTION_Y, ACTION_H, ACTION_GAP, ACTION_MAX_W = -54, 46, 6, 118
local ACTION_ROW_W = 460 -- 칸들이 쓸 폭(되돌리기 단추는 그 오른쪽)
local DRAG_START = 8 -- 이만큼(px) 넘게 움직이면 끌기
local GRADE_COLORS: { [string]: Color3 } = {
	Bronze = Color3.fromRGB(176, 112, 64),
	Silver = Color3.fromRGB(200, 205, 215),
	Gold = Color3.fromRGB(236, 186, 78),
}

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

-- 카드·클래스 패시브(별)·기술 Id → 한국어 이름(없으면 nil)
local function nameOfId(id: string): string?
	local card = AbilityCardDefinitions.Get(id)
	if card then
		return card.Name
	end
	local passive = ClassPassives.Passive(id)
	if passive then
		return passive.Name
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
	PlayCard: ((index: number) -> ())?,
	MoveCard: ((from: number, to: number) -> ())?,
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
	self.standClone = nil :: Model?
	self.standId = nil :: string?
	self.standFailed = false
	self.drag = nil :: any -- 패 카드 누름·끌기 상태
	self.prevHand = nil :: { [number]: boolean }? -- 지난 패의 Key 들(합쳐짐 알림)
	self.prevCount = 0
	self.flash = nil :: { Keys: { [number]: boolean }, Until: number }?
	self.conns = {} :: { RBXScriptConnection }

	self.strip = make("Frame", {
		Name = "PartyOrderStrip",
		AnchorPoint = Vector2.new(0.5, 0),
		-- 디버그 빠른 줄(DebugBattlePanel QuickBar: 위 8~42)의 아래
		Position = UDim2.new(0.5, 0, 0, 48),
		Size = UDim2.fromOffset(0, CARD_H),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		Visible = false,
	}, gui)
	make("UIListLayout", {
		FillDirection = Enum.FillDirection.Horizontal,
		VerticalAlignment = Enum.VerticalAlignment.Center,
		SortOrder = Enum.SortOrder.LayoutOrder,
		Padding = UDim.new(0, 5),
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
					self:_dragMove(input.Position)
				end
			end))
			table.insert(self.conns, UserInputService.InputEnded:Connect(function(input: InputObject)
				if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
					self:_dragEnd()
				end
			end))
		end)
	end
	return self
end

-- 끌기: 시작점에서 DRAG_START 넘게 움직이면 카드가 마우스를 따라오고 놓일 자리에 금색 테두리를 보인다
function PartyHud:_dragMove(position: Vector3)
	local drag = self.drag
	if not drag or not drag.Button.Parent then
		return
	end
	if not drag.Moving then
		if (Vector2.new(position.X, position.Y) - drag.Start).Magnitude < DRAG_START then
			return
		end
		drag.Moving = true
		drag.Button.ZIndex = 20
		drag.Mark.Visible = true
	end
	local origin = drag.Holder.AbsolutePosition
	local scale = math.max(self.panelScale.Scale, 0.01)
	local x, y = (position.X - origin.X) / scale, (position.Y - origin.Y) / scale
	drag.Button.Position = UDim2.fromOffset(x - drag.W / 2, y - HAND_H / 2)
	drag.To = math.clamp(math.floor(x / (drag.W + HAND_GAP)) + 1, 1, drag.Count)
	drag.Mark.Position = UDim2.fromOffset((drag.To - 1) * (drag.W + HAND_GAP), 0)
end

-- 뗌: 끌었으면 MoveCard, 아니면(누름) PlayCard
function PartyHud:_dragEnd()
	local drag = self.drag
	self.drag = nil
	if not drag then
		return
	end
	if drag.Button.Parent then
		drag.Button.ZIndex = 1
		drag.Button.Position = UDim2.fromOffset((drag.Index - 1) * (drag.W + HAND_GAP), 0)
		drag.Mark.Visible = false
	end
	if not drag.Moving then
		local play = self.callbacks.PlayCard
		if play then
			play(drag.Index)
		end
	elseif drag.To ~= drag.Index then
		local move = self.callbacks.MoveCard
		if move then
			move(drag.Index, drag.To)
		end
	end
end

function PartyHud:SetActive(on: boolean)
	self.active = on
	if not on then
		self.strip.Visible = false
		self.banner.Visible = false
		self.panel.Visible = false
		self:_clear()
	end
end

function PartyHud:Destroy()
	for _, conn in self.conns do
		conn:Disconnect()
	end
	table.clear(self.conns)
	self:_clear()
	if self.standClone then
		self.standClone:Destroy()
		self.standClone = nil
	end
	self.strip:Destroy()
	self.banner:Destroy()
	self.panel:Destroy()
end

function PartyHud:_clear()
	self.drag = nil
	table.clear(self.clicks)
	table.clear(self.hovers)
	table.clear(self.tips)
	-- 스탠딩 복제본은 뷰포트와 함께 지워지지 않게 먼저 떼어 둔다(같은 유닛이면 다시 쓴다)
	if self.standClone then
		self.standClone.Parent = nil
	end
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

-- 아래 띠를 화면 폭에 꽉 차게(2026-12-05 사용자 "못해도 화면을 가득 채울 정도는 돼야"). 세로는 화면의 30% 까지(칸을 가리지 않게)
function PartyHud:_rescale(width: number)
	local camera = workspace.CurrentCamera
	local view = if camera then camera.ViewportSize else Vector2.new(1280, 720)
	self.panelScale.Scale = math.max(0.4, math.min(view.X / width, view.Y * 0.3 / PANEL_H))
end

-- 띠가 화면 바닥에서 차지하는 높이(픽셀) — 기록 한 줄을 그 위에 놓는다(BattleHud:SetLogBottom)
function PartyHud:Height(): number
	return (PANEL_H + 6) * self.panelScale.Scale
end

--[[
	스냅샷이 올 때마다(그리고 고른 유닛이 바뀔 때마다) 다시 그린다.
	ui = { Selected = 고른 유닛 Id?, Busy = 연출 중인가, Acting = 지금 행동하는 유닛 Id | "Enemy" | nil, Miss = { [유닛 Id] = 빗나감 } }
]]
function PartyHud:Update(snapshot: any, ui: { ActorPicking: string?, Selected: string?, Busy: boolean, Acting: string?, Miss: { [string]: boolean }, Stand: Model?, Threatened: { [string]: boolean }?, Effects: { any }?, Picking: string? })
	self:_clear()
	self.standFailed = false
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

	-- 위 띠
	self.strip.Visible = true
	local actingIndex = if ui.Acting then table.find(order, ui.Acting) else nil
	for index, id in order do
		local unit = units[id]
		local active = ui.Acting == id
		local done = ui.Acting == "Enemy" or (actingIndex ~= nil and index < actingIndex)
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
	-- 끝: 적
	local foe = board(self.strip, { Name = "FoeCard", Size = UDim2.fromOffset(84, CARD_H), LayoutOrder = #order * 2 + 1 }, "OrderSign")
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
	self.panel.Visible = prep
	if not prep then
		return
	end
	local selected = ui.Selected
	if selected and not (units[selected] and units[selected].Alive) then
		selected = nil
	end
	local selMember = if selected then members[selected] else nil
	local selUnit = if selected then units[selected] else nil
	self:_rescale(PANEL_W)

	local function place(gui: any, at: { number })
		gui.Position = UDim2.fromOffset(at[1], at[2])
		gui.Size = UDim2.fromOffset(at[3], at[4])
		table.insert(self.shown, gui)
		return gui
	end

	place(board(self.panel, { Name = "Info" }), AT.Info)
	-- 유닛 바꾸기 단추줄(행동 순서대로 ①②③) — 3D 클릭이 안 돼도 고를 수 있다
	local picks = place(make("Frame", { Name = "Picks", BackgroundTransparency = 1 }, self.panel), AT.Picks)
	for index, id in (if party.Cards then PartyHud.RosterOf(snapshot) else order) do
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
	local begin = place(make("ImageButton", { Name = "BeginTurn", AutoButtonColor = true, BackgroundColor3 = RED, BorderSizePixel = 0 }, self.panel), AT.Begin)
	if not UiSkin.Set(begin, "TurnStart") then
		label(begin, "턴 시작", UDim2.new(), UDim2.fromScale(1, 1), { Font = Enum.Font.GothamBlack, TextSize = 30, TextXAlignment = Enum.TextXAlignment.Center })
	end
	onClick(self, begin, function()
		self.callbacks.Begin()
	end)

	local cardMode = party.Cards ~= nil
	if cardMode then
		self:_cards(party.Cards, members, units, selected)
	end

	-- 유도: [유도 n/3] — 누르면 '적 고르기'(금색), 적 진형 칸을 누르면 그 적에게 붙는다. 붙은 유닛이면 '유도 적 이름'(누르면 뗀다)
	local left2, per = party.HomingLeft or 0, party.HomingPerTurn or 3
	local attached = selUnit ~= nil and selUnit.Homing == true
	local picking = ui.Picking ~= nil and ui.Picking == selected
	local usable = selUnit ~= nil and (attached or picking or left2 > 0)
	local targetName = if attached and selUnit.HomingTarget and units[selUnit.HomingTarget] then units[selUnit.HomingTarget].Name else nil
	local homing = place(make("TextButton", {
		Name = "HomingButton",
		AutoButtonColor = false,
		BackgroundTransparency = 1,
		Text = if picking then "적을 고른다"
			elseif attached then (if targetName then "유도 " .. targetName else "유도")
			else string.format("유도 %d / %d", left2, per),
		TextColor3 = if picking or attached then RED else BONE,
		TextTransparency = if usable then 0 else 0.55,
		TextXAlignment = Enum.TextXAlignment.Left,
		Font = Enum.Font.GothamBlack,
		TextSize = 20,
		TextTruncate = Enum.TextTruncate.AtEnd,
	}, self.panel), AT.Homing)
	-- 단추인 줄 알게 상자(2026-12-07 사용자 "유도 버튼에 박스 넣고"): 어두운 바탕(UiSkin.DarkBoxes)에 테두리, 글은 안쪽으로
	make("UIStroke", { ApplyStrokeMode = Enum.ApplyStrokeMode.Border, Color = if picking or attached then RED else BONE, Thickness = 2, Transparency = if usable then 0.1 else 0.6 }, homing)
	make("UIPadding", { PaddingLeft = UDim.new(0, 8), PaddingRight = UDim.new(0, 8) }, homing)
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
		}, self.panel), AT.Actor)
		onClick(self, actor, function()
			local pick = self.callbacks.ActorPick :: (string?) -> ()
			pick(if actorOn then nil else selected)
		end)
	end

	if not (selMember and selUnit) then
		return
	end

	-- 이름 · 체력(빨강) · 스테미나(초록) 막대: 수는 막대 안에
	table.insert(self.shown, label(self.panel, selUnit.Name, UDim2.fromOffset(AT.Name[1], AT.Name[2]), UDim2.fromOffset(AT.Name[3], AT.Name[4]), { Font = Enum.Font.GothamBlack, TextSize = 20, TextTruncate = Enum.TextTruncate.AtEnd }))
	local function bar(name: string, at: { number }, ratio: number, color: Color3, text: string)
		local track = place(make("Frame", { Name = name, BackgroundColor3 = BONE, BackgroundTransparency = 0.82, BorderSizePixel = 0 }, self.panel), at)
		make("Frame", { Size = UDim2.fromScale(math.clamp(ratio, 0, 1), 1), BackgroundColor3 = color, BorderSizePixel = 0 }, track)
		local words = label(track, text, UDim2.fromOffset(6, 0), UDim2.new(1, -12, 1, 0), { TextSize = at[4] - 4 })
		make("UIStroke", { Color = Color3.new(0, 0, 0), Thickness = 1, Transparency = 0.2, ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual }, words)
	end
	bar("HpBar", AT.Hp, selUnit.Health / math.max(selUnit.MaxHealth, 1), RED, string.format("체력  %d / %d", math.ceil(selUnit.Health), selUnit.MaxHealth))
	bar("StaminaBar", AT.Stamina, (selMember.Stamina or 0) / math.max(selMember.MaxStamina or 1, 1), GREEN, string.format("스테미나  %d / %d", math.floor(selMember.Stamina or 0), selMember.MaxStamina or 0))

	-- 스킬 칸: Class = 1~3스킬, Upgrade = 서브클래스, Common = 가드·호흡. 버튼 이름 Slot<스킬 번호>(smoke_director 가 누른다)
	-- 짜임: 윗줄 = 이름(왼쪽) + 피해(오른쪽), 붓줄 / 아랫줄 = 스테미나(왼쪽) + 범위 그림(오른쪽). 가드·호흡은 이름만
	local basicId = if snapshot.Preview and snapshot.Preview[selected :: string] then snapshot.Preview[selected :: string].SkillId else nil
	local function slot(parent: Instance, index: number, skill: any, x: number, w: number, h: number, size: string)
		-- 카드 전투: 가드·호흡은 켜 둔 자세(Stances)가 붉게
		local chosen = if cardMode then ((party.Cards.Stances or {})[selected :: string] == skill.Id) else selUnit.Chosen == skill.Id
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
			if cardMode then
				-- 카드 전투: 가드·호흡은 자세 켜고 끄기(칸 안 씀), 강화·풀기는 행동 칸 하나
				local use = self.callbacks.UseSkill
				if use then
					use(selected :: string, skillId)
				end
				return
			end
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
				words:SetAttribute("NoDarkBox", true)
			end)
		end
		local nameFit = math.floor(PAPER_ART[3] * k / math.max(utf8.len(skill.Name) or #skill.Name, 1))
		ink(skill.Name, PAPER_NAME_Y, PAPER_NAME_H, math.clamp(nameFit, 10, 14), if chosen then PAPER_RED else PAPER_INK)
		if chosen then
			brush(button, UDim2.fromOffset(PAPER_ART[1] * k, (PAPER_NAME_Y + PAPER_NAME_H) * k), UDim2.fromOffset(PAPER_ART[3] * k, 3), PAPER_RED)
		end
		local info = if why then why else string.format("%s스테미나 %d", if (skill.Damage or 0) > 0 then "피해 " .. skill.Damage .. "  " else "", skill.StaminaCost or 0)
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
	for _, kind in { "Upgrade", "Common" } do
		local list, at = kinds[kind], placed[kind]
		if #list > 0 then
			local box = place(board(self.panel, { Name = kind .. "Skills" }), at)
			local w = at[3] / #list
			for k, entry in list do
				if k > 1 then
					groove(box, math.floor((k - 1) * w) - 1, 8, at[4] - 16)
				end
				slot(box, entry.index, entry.skill, math.floor((k - 1) * w), math.floor(w), at[4], kind)
			end
		end
	end

	-- 오른쪽 칸: 위 초상화(그림이 올라오기 전엔 무대 인형 스탠딩) · 아래 상태이상 한 줄
	local right = place(board(self.panel, { Name = "Right" }), AT.Right)
	local portrait = PartyHud.PortraitKey(selMember)
	local picW, picH = AT.Right[3] - 16, AT.Right[4] - 54
	if UiSkin.Has(portrait) then
		local image = make("ImageLabel", { Name = "Portrait", Position = UDim2.fromOffset(8, 6), Size = UDim2.fromOffset(picW, picH), BackgroundTransparency = 1, ScaleType = Enum.ScaleType.Crop }, right)
		UiSkin.Set(image, portrait)
	else
		local stand = make("ViewportFrame", { Name = "Stand", Position = UDim2.fromOffset(8, 6), Size = UDim2.fromOffset(picW, picH), BackgroundTransparency = 1 }, right)
		self:_fillStand(stand, selected :: string, ui.Stand)
	end
	make("Frame", { Position = UDim2.fromOffset(10, picH + 9), Size = UDim2.new(1, -20, 0, 2), BackgroundColor3 = BONE, BackgroundTransparency = 0.72, BorderSizePixel = 0 }, right)
	-- 효과 아이콘: 보호막·상태이상·직업 자원·음표는 솔로 효과 줄과 같은 아이콘+숫자(BattleHud.EffectIcon). 마우스를 올리면 설명
	local effects: { any } = {}
	for _, e in ui.Effects or {} do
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
	local CHIP = 0.82
	local chipW = AT.Right[3] - 16
	local chipRow = make("Frame", { Name = "Chips", Position = UDim2.fromOffset(8, picH + 15), Size = UDim2.fromOffset(math.floor(chipW / CHIP), 40), BackgroundTransparency = 1 }, right)
	make("UIScale", { Scale = CHIP }, chipRow)
	local perRow = math.max(1, math.floor(chipW / CHIP / 42))
	for n, e in effects do
		if n > perRow then
			break
		end
		local icon = BattleHud.EffectIcon(chipRow, e, n)
		icon.Position = UDim2.fromOffset((n - 1) * 42, 0)
		onHover(self, icon, nil, function(on: boolean)
			self.callbacks.TipEffect(if on then e else nil, icon)
		end)
	end
end

-- 짧게 번쩍(합쳐짐 알림, 0.2초)
local function flashCard(parent: Instance)
	pcall(function()
		local glow = make("Frame", { Name = "MergeFlash", Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.new(1, 1, 1), BackgroundTransparency = 0.35, BorderSizePixel = 0, ZIndex = 10 }, parent)
		game:GetService("TweenService"):Create(glow, TweenInfo.new(0.2), { BackgroundTransparency = 1 }):Play()
		task.delay(0.3, function()
			glow:Destroy()
		end)
	end)
end

--[[
	카드 전투 화면: 패 줄(왼쪽 → 오른쪽, 누르면 PlayCard · 끌면 MoveCard) + 행동 칸 줄(판 위, 넣은 순서) + 되돌리기.
	카드 보기는 그 카드 유닛의 Members[유닛].Skills 에서 SkillId 로 찾는다.
]]
function PartyHud:_cards(cards: any, members: { [string]: any }, units: any, selected: string?)
	local function viewOf(unitId: string?, skillId: string?): any
		local member = if unitId then members[unitId] else nil
		local list = if member then member.Skills else {}
		for _, view in list do
			if view.Id == skillId then
				return view
			end
		end
		return nil
	end
	local function classOf(unitId: string?): string?
		local unit = if unitId then units[unitId] else nil
		return if unit then unit.ClassId else nil
	end
	local function nameOf(unitId: string?): string
		local unit = if unitId then units[unitId] else nil
		return if unit then unit.Name else tostring(unitId)
	end

	-- 합쳐짐 알림: 카드 수가 줄었는데 새 Key 가 생겼으면 그 카드를 번쩍
	local hand = cards.Hand
	local keys: { [number]: boolean } = {}
	for _, card in hand do
		keys[card.Key] = true
	end
	if self.prevHand and #hand < self.prevCount then
		local fresh: { [number]: boolean } = {}
		local any = false
		for _, card in hand do
			if not self.prevHand[card.Key] then
				fresh[card.Key] = true
				any = true
			end
		end
		if any then
			self.flash = { Keys = fresh, Until = os.clock() + 0.5 }
		end
	end
	self.prevHand, self.prevCount = keys, #hand
	local flashing = if self.flash and os.clock() < self.flash.Until then self.flash.Keys else nil

	-- 패 줄
	local handMax = math.max(cards.HandMax or 7, 1)
	local cw = math.min(HAND_W, math.floor((7 * HAND_W + 6 * HAND_GAP - (handMax - 1) * HAND_GAP) / handMax))
	local k = cw / PAPER_W
	local holder = make("Frame", { Name = "Hand", BackgroundTransparency = 1, Position = UDim2.fromOffset(HAND_AT[1], HAND_AT[2]), Size = UDim2.fromOffset(handMax * (cw + HAND_GAP), HAND_H) }, self.panel)
	table.insert(self.shown, holder)
	local mark = make("Frame", { Name = "DropMark", Size = UDim2.fromOffset(cw, HAND_H), BackgroundTransparency = 1, Visible = false, ZIndex = 15 }, holder)
	make("UIStroke", { Color = GOLD, Thickness = 3, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, mark)
	local mults = cards.GradeMult or {}
	for index, card in hand do
		local member = members[card.Unit]
		local view = viewOf(card.Unit, card.SkillId)
		local skillName = if view then view.Name else (nameOfId(tostring(card.SkillId)) or "?")
		local why: string? = nil
		if (cards.Stances or {})[card.Unit] then
			why = "가드·호흡 중"
		elseif view and member then
			if (view.CooldownLeft or 0) > 0 then
				why = string.format("대기 %d턴", view.CooldownLeft)
			elseif view.Blocked then
				why = "잠김"
			elseif (view.StaminaCost or 0) > (member.Stamina or 0) then
				why = "스테미나 부족"
			end
		end
		local papered = UiSkin.Has("SkillPaper_" .. tostring(card.Grade))
		local button = make("ImageButton", {
			Name = "Hand" .. index,
			Position = UDim2.fromOffset((index - 1) * (cw + HAND_GAP), 0),
			Size = UDim2.fromOffset(cw, HAND_H),
			AutoButtonColor = false,
			BackgroundColor3 = Color3.fromRGB(43, 32, 24),
			BackgroundTransparency = if papered then 1 else 0,
			BorderSizePixel = 0,
			ScaleType = Enum.ScaleType.Crop,
			ClipsDescendants = true,
		}, holder)
		local ink = if papered then PAPER_INK else BONE
		if papered then
			UiSkin.Set(button, "SkillPaper_" .. tostring(card.Grade))
			button.ImageRectSize = Vector2.new(PAPER_W, HAND_H / k)
			if why then
				button.ImageTransparency = 0.35
			end
			local art = UiSkin.SkillArt[tostring(card.SkillId)]
			if art and art ~= "" then
				make("ImageLabel", { Name = "Art", Image = art, BackgroundTransparency = 1, Position = UDim2.fromOffset(PAPER_ART[1] * k, PAPER_ART[2] * k), Size = UDim2.fromOffset(PAPER_ART[3] * k, PAPER_ART[4] * k), ScaleType = Enum.ScaleType.Fit }, button)
			end
		else
			make("UIStroke", { Color = GRADE_COLORS[card.Grade] or BONE, Thickness = 2, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, button)
		end
		local function words(text: string, y: number, h: number, size: number, color: Color3, wrapped: boolean?)
			local item = label(button, text, UDim2.fromOffset(PAPER_ART[1] * k, y), UDim2.fromOffset(PAPER_ART[3] * k, h), {
				Font = Enum.Font.GothamBold,
				TextSize = size,
				TextColor3 = color,
				TextXAlignment = Enum.TextXAlignment.Center,
				TextWrapped = wrapped == true,
				TextTruncate = Enum.TextTruncate.AtEnd,
			})
			pcall(function()
				item:SetAttribute("NoDarkBox", true)
			end)
		end
		local nameY = if papered then PAPER_NAME_Y * k else 4
		local nameSize = math.clamp(math.floor(PAPER_ART[3] * k / math.max(utf8.len(skillName) or #skillName, 1)), 8, 11)
		words(skillName, nameY, 12, nameSize, ink)
		local mult = mults[card.Grade] or 1
		local info = if why then why elseif view and (view.Damage or 0) > 0 then string.format("피해 %d", math.floor(view.Damage * mult + 0.5)) else ""
		words(info, nameY + 12, 11, 9, if why then PAPER_RED else ink)
		words(string.format("스테미나 %d", if view then view.StaminaCost or 0 else 0), nameY + 22, 11, 8, ink)
		-- 어느 유닛 것인지: 맨 아래 직업 색 띠 + 이름
		local band = make("Frame", { Name = "Owner", Position = UDim2.fromOffset(0, HAND_H - HAND_BAND), Size = UDim2.fromOffset(cw, HAND_BAND), BackgroundColor3 = PartyHud.ClassColor(classOf(card.Unit)), BorderSizePixel = 0 }, button)
		local owner = label(band, nameOf(card.Unit), UDim2.new(), UDim2.fromScale(1, 1), { TextSize = 10, TextColor3 = INK, TextXAlignment = Enum.TextXAlignment.Center, TextTruncate = Enum.TextTruncate.AtEnd })
		pcall(function()
			owner:SetAttribute("NoDarkBox", true)
		end)
		if card.Unit == selected then
			make("UIStroke", { Color = BONE, Thickness = 1.5, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, band)
		end
		if flashing and flashing[card.Key] then
			flashCard(button)
		end
		-- 누름 · 끌기(입력은 UserInputService 가 이어받는다: _dragMove/_dragEnd)
		local play = self.callbacks.PlayCard
		self.clicks[button.Name] = function()
			if play then
				play(index)
			end
		end
		pcall(function()
			button.InputBegan:Connect(function(input: InputObject)
				if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
					self.drag = { Index = index, Button = button, Holder = holder, Mark = mark, Count = #hand, W = cw, To = index, Moving = false, Start = Vector2.new(input.Position.X, input.Position.Y) }
				end
			end)
		end)
		local unitId, skillId = card.Unit, card.SkillId
		onHover(self, button, nil, function(on: boolean)
			self.callbacks.Hover(if on then skillId else nil, unitId)
			self.callbacks.TipSkill(if on and view then view else nil, button)
		end)
	end

	-- 행동 칸 줄(판 위): 넣은 순서대로
	local count = math.max(cards.ActionMax or 0, 1)
	local w = math.clamp(math.floor((ACTION_ROW_W - (count - 1) * ACTION_GAP) / count), 40, ACTION_MAX_W)
	local row = make("Frame", { Name = "Actions", BackgroundTransparency = 1, Position = UDim2.fromOffset(AT.Common[1], ACTION_Y), Size = UDim2.fromOffset(count * (w + ACTION_GAP) + 76, ACTION_H) }, self.panel)
	table.insert(self.shown, row)
	for i = 1, count do
		local action = cards.Actions[i]
		local slot = make("TextButton", {
			Name = "Action" .. i,
			Position = UDim2.fromOffset((i - 1) * (w + ACTION_GAP), 0),
			Size = UDim2.fromOffset(w, ACTION_H),
			AutoButtonColor = false,
			Text = "",
			BackgroundColor3 = Color3.fromRGB(30, 24, 20),
			BackgroundTransparency = if action then 0.05 else 0.7,
			BorderSizePixel = 0,
		}, row)
		local stroke = make("UIStroke", { Color = BONE, Thickness = 2, Transparency = if action then 0.3 else 0.75, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, slot)
		if not action then
			label(slot, tostring(i), UDim2.new(), UDim2.fromScale(1, 1), { TextSize = 18, TextColor3 = MUTED, TextTransparency = 0.5, TextXAlignment = Enum.TextXAlignment.Center })
		elseif action.Kind == "Move" then
			stroke.Color = MUTED
			label(slot, "옮김", UDim2.new(), UDim2.fromScale(1, 1), { TextSize = 15, TextColor3 = MUTED, TextXAlignment = Enum.TextXAlignment.Center })
		else
			local view = viewOf(action.Unit, action.SkillId)
			make("Frame", { Size = UDim2.fromOffset(5, ACTION_H), BackgroundColor3 = PartyHud.ClassColor(classOf(action.Unit)), BorderSizePixel = 0 }, slot)
			stroke.Color = GRADE_COLORS[action.Grade] or BONE
			stroke.Transparency = 0
			local title = if view then view.Name else (nameOfId(tostring(action.SkillId)) or "?")
			label(slot, title, UDim2.fromOffset(10, 3), UDim2.fromOffset(w - 14, 24), {
				Font = Enum.Font.GothamBlack,
				TextSize = math.clamp(math.floor((w - 14) / math.max(utf8.len(title) or #title, 1)), 11, 15),
				TextTruncate = Enum.TextTruncate.AtEnd,
				TextXAlignment = Enum.TextXAlignment.Left,
			})
			label(slot, nameOf(action.Unit), UDim2.fromOffset(10, 28), UDim2.fromOffset(w - 14, 14), { TextSize = 11, TextColor3 = MUTED, TextTruncate = Enum.TextTruncate.AtEnd })
			local unitId, skillId = action.Unit, action.SkillId
			onHover(self, slot, nil, function(on: boolean)
				self.callbacks.Hover(if on then skillId else nil, unitId)
				self.callbacks.TipSkill(if on and view then view else nil, slot)
			end)
		end
	end
	if #cards.Actions > 0 then
		local undo = make("TextButton", {
			Name = "UndoButton",
			Position = UDim2.fromOffset(count * (w + ACTION_GAP), 0),
			Size = UDim2.fromOffset(70, ACTION_H),
			AutoButtonColor = false,
			BackgroundColor3 = Color3.fromRGB(30, 24, 20),
			BackgroundTransparency = 0.05,
			BorderSizePixel = 0,
			Text = "되돌리기",
			TextColor3 = BONE,
			Font = Enum.Font.GothamBlack,
			TextSize = 14,
		}, row)
		make("UIStroke", { Color = RED, Thickness = 2, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, undo)
		onClick(self, undo, function()
			local undoCallback = self.callbacks.Undo
			if undoCallback then
				undoCallback()
			end
		end)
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
function PartyHud:_fillStand(stand: any, id: string, stage: Model?)
	if not stage then
		self.standFailed = true -- 무대 인형이 아직 없다 — 다음 갱신 때 다시(BattleClient 가 NeedsStand 로 본다)
		return
	end
	if self.standId ~= id or not self.standClone then
		if self.standClone then
			self.standClone:Destroy()
		end
		self.standClone = nil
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
		self.standClone, self.standId = clone, id
	end
	local clone = self.standClone :: Model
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
