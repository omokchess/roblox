--!strict
--[[
	HandView — 카드 전투의 움직이는 카드(2026-12-18). 규칙은 회사/카드전투_사양.md, 자리를 잡는 틀(머리글·칸·리롤 단추)은 PartyHud:_cards.
	사용자: "카드 홀딩, 드로윙 모션이 있어야 해. … 카드가 슬롯까지 가는 이펙트 … 카드가 합쳐질 때에도 이펙트 … 카드를 들고 옮길 때에도
	카드가 움직이는 모션 … 킵 카드, 카드 리롤 등에도 시각적 피드백이 확실하게"

	카드 한 장 = 서버가 준 Key 로 알아보는 화면 조각(face) 하나. 스냅샷이 와도 다시 만들지 않고 새 자리를 목표로 준 뒤 매 프레임 따라가게 한다.
	  · 뽑기    더미에서 한 장씩 날아와 부채꼴로 앉는다. 새 턴이면 지난 카드가 먼저 더미로 돌아간다
	  · 들기    마우스를 올리면 떠올라 커지고 살짝 흔들린다. 끌면 움직이는 쪽으로 기울고 이웃이 자리를 비킨다
	  · 쓰기    누르면(또는 칸 쪽으로 끌어 놓으면) 잔상을 끌며 행동 칸으로 날아가 앉는다
	  · 합치기  두 장이 한 점으로 빨려 들어가 번쩍, 고리와 조각이 튀고 새 카드가 튀어나온다
	  · 리롤    종류 = 카드가 뒤집힌다 / 등급 = 빛이 훑고 지나가며 종이가 바뀐다. 킵·특수 카드는 제자리에서 빛나 버틴다
	  · 킵      금색 띠와 압정이 찍힌다

	좌표는 아래 판(PartyHud PANEL 1000×150) 기준 픽셀. 부모의 UIScale 이 화면 크기로 키운다.
]]

local BattleSkills = require(game:GetService("ReplicatedStorage").Shared.BattleSkills)
local UiSkin = require(script.Parent.UiSkin)

local HandView = {}
HandView.__index = HandView

-- 카드 종이는 512×830(tools/card_art) 전체를 이 크기로
local CW, CH = 64, 104
HandView.CW, HandView.CH = CW, CH
HandView.X, HandView.Y, HandView.W = 212, 43, 622 -- 패 줄
local GROUP_GAP = 8
HandView.SLOT_X, HandView.SLOT_Y, HandView.SLOT_W, HandView.SLOT_H, HandView.SLOT_GAP = 212, -58, 46, 75, 5
local SLOT_SCALE = HandView.SLOT_W / CW
HandView.DECK = { 786, -22 } -- 더미 가운데
local TAB = 14 -- 카드 맨 아래 킵 띠 높이
local HOVER, HELD = 1.5, 1.3 -- 올렸을 때·끌 때 크기
local DRAG_START = 5 -- 판 기준 이만큼 움직이면 끌기
local PLAY_Y = 18 -- 이보다 위에 놓으면 쓰기

local INK = Color3.fromRGB(40, 26, 17)
local RED = Color3.fromRGB(150, 28, 22)
local GOLD = Color3.fromRGB(236, 186, 78)
local WHITE = Color3.new(1, 1, 1)
local GRADE_COLORS: { [string]: Color3 } = {
	Bronze = Color3.fromRGB(176, 112, 64),
	Silver = Color3.fromRGB(200, 205, 215),
	Gold = Color3.fromRGB(236, 186, 78),
	Platinum = Color3.fromRGB(150, 205, 255),
}
HandView.GradeColors = GRADE_COLORS
-- 종이 그림 번호가 비어 있을 때의 종이색
local PAPER_COLORS: { [string]: Color3 } = {
	Bronze = Color3.fromRGB(196, 167, 118),
	Silver = Color3.fromRGB(222, 203, 160),
	Gold = Color3.fromRGB(240, 226, 188),
	Platinum = Color3.fromRGB(226, 233, 244),
}
local GRADE_RANK: { [string]: number } = { Bronze = 1, Silver = 2, Gold = 3, Platinum = 4 }
local GRADE_BELOW: { [string]: string } = { Silver = "Bronze", Gold = "Silver" }

export type Card = {
	Key: number,
	Unit: string,
	SkillId: string?,
	Grade: string,
	Keep: boolean?,
	From: { number }?,
	Special: boolean, -- 플래티넘(특수 스킬)
	Name: string,
	Damage: number,
	Stamina: number,
	Why: string?, -- 못 쓰는 까닭
	View: any,
}
export type Callbacks = {
	Play: (key: number) -> (),
	Move: (key: number, to: number) -> (),
	Keep: (key: number) -> (),
	Hover: (card: Card?, gui: any) -> (),
}

local function make(class: string, props: { [string]: any }, parent: Instance?): any
	local item = Instance.new(class)
	for key, value in props do
		(item :: any)[key] = value
	end
	if class == "TextLabel" or class == "TextButton" then
		(item :: any).AutoLocalize = false
	end
	if parent then
		item.Parent = parent
	end
	return item
end

--[[
	유닛별 카드 수 → 유닛마다 { X = 왼쪽, W = 폭 } 와 카드 간격. 모든 유닛이 같은 간격을 쓴다(카드가 많을수록 더 겹친다)
]]
function HandView.Layout(counts: { number }): ({ { X: number, W: number } }, number)
	-- 카드가 한 장뿐이거나 없어도 머리글(이름 · 가드 · 호흡)이 들어갈 폭은 준다
	local n, gaps = math.max(#counts, 1), 0
	for _, count in counts do
		gaps += math.max(count - 1, 1)
	end
	local free = HandView.W - (n - 1) * GROUP_GAP - n * CW
	local step = math.min(CW + 4, free / math.max(gaps, 1))
	-- 남는 폭은 유닛마다 똑같이 나눠 머리글이 길게 앉게
	local spare = math.min(60, math.max(0, (free - step * gaps) / n))
	local out, x = {}, HandView.X
	for i, count in counts do
		local w = CW + math.max(count - 1, 1) * step + spare
		out[i] = { X = x, W = w }
		x += w + GROUP_GAP
	end
	return out, step
end

function HandView.new(parent: Instance, callbacks: Callbacks)
	local self = setmetatable({}, HandView) :: any
	self.callbacks = callbacks
	self.root = make("Frame", { Name = "HandView", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 5 }, parent)
	self.faces = {} :: { [number]: any } -- Key → face
	self.dying = {} :: { any } -- 사라지는 중
	self.fx = {} :: { any }
	self.timers = {} :: { any }
	self.groups = {} :: { any } -- { Unit, X, W, Faces }
	self.step = CW
	self.clock = 0
	self.serial = -1
	self.hover = nil :: any
	self.drag = nil :: any
	self.pending = nil :: number? -- 서버 답을 기다리는 카드
	self.slotCount = 0
	-- 끄는 동안 카드가 앉을 다음 빈 칸
	self.dropGlow = make("Frame", { Name = "DropGlow", BackgroundColor3 = GOLD, BackgroundTransparency = 0.75, BorderSizePixel = 0, Visible = false, ZIndex = 2 }, self.root)
	make("UIStroke", { Color = GOLD, Thickness = 2, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, self.dropGlow)
	-- 입력: 패 줄 전체를 덮는 투명 단추 하나. 어느 카드인지는 쉬는 자리로 센다(커진 카드 때문에 깜빡이지 않게)
	self.area = make("TextButton", {
		Name = "HandArea",
		Text = "",
		AutoButtonColor = false,
		BackgroundTransparency = 1,
		Position = UDim2.fromOffset(HandView.X, HandView.Y),
		Size = UDim2.fromOffset(HandView.W, CH),
		ZIndex = 90,
	}, self.root)
	pcall(function() -- Lune 흉내에는 입력 신호가 없다
		self.area.InputBegan:Connect(function(input: InputObject)
			if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
				self:Press(self:_local(input.Position))
			elseif input.UserInputType == Enum.UserInputType.MouseButton2 then
				self:PressKeep(self:_local(input.Position))
			end
		end)
		self.area.InputChanged:Connect(function(input: InputObject)
			if input.UserInputType == Enum.UserInputType.MouseMovement and not self.drag then
				local x, y = self:_local(input.Position)
				self:_setHover(self:_at(x, y))
			end
		end)
		self.area.MouseLeave:Connect(function()
			if not self.drag then
				self:_setHover(nil)
			end
		end)
	end)
	self.conn = game:GetService("RunService").RenderStepped:Connect(function(dt: number?)
		self:Step(math.min(dt or 1 / 60, 0.1))
	end)
	return self
end

function HandView:_local(position: Vector3): (number, number)
	local origin = self.root.AbsolutePosition
	local scale = math.max(self.root.AbsoluteSize.X / 1000, 0.01)
	return (position.X - origin.X) / scale, (position.Y - origin.Y) / scale
end

function HandView:Reset()
	self:_setHover(nil)
	self.drag, self.pending = nil, nil
	for _, face in self.faces do
		face.gui:Destroy()
	end
	for _, face in self.dying do
		face.gui:Destroy()
	end
	for _, fx in self.fx do
		fx.gui:Destroy()
	end
	table.clear(self.faces)
	table.clear(self.dying)
	table.clear(self.fx)
	table.clear(self.timers)
	table.clear(self.groups)
	self.dropGlow.Visible = false
	self.serial = -1
end

function HandView:Destroy()
	self:Reset()
	self.conn:Disconnect()
	self.root:Destroy()
end

--=== 카드 얼굴 ===--

local function paint(face: any, card: Card)
	face.card = card
	local sig = string.format("%s|%s|%s|%s|%s|%s|%s", tostring(card.SkillId), card.Grade, card.Name, tostring(card.Damage), tostring(card.Stamina), tostring(card.Why), tostring(card.Keep))
	if face.sig == sig then
		return
	end
	face.sig = sig
	local body = face.body
	body:ClearAllChildren()
	local skin = "SkillPaper_" .. card.Grade
	body.Image = ""
	body.BackgroundTransparency = 0
	body.BackgroundColor3 = PAPER_COLORS[card.Grade] or PAPER_COLORS.Bronze
	if not UiSkin.Set(body, skin) then
		make("Frame", { Position = UDim2.fromScale(0.07, 0.48), Size = UDim2.new(0.86, 0, 0, 1), BackgroundColor3 = INK, BackgroundTransparency = 0.35, BorderSizePixel = 0 }, body)
	end
	body.ImageColor3 = if card.Why then Color3.fromRGB(150, 145, 140) else WHITE
	if card.Why then
		body.BackgroundColor3 = body.BackgroundColor3:Lerp(Color3.fromRGB(90, 84, 78), 0.5)
	end
	-- 등급 테두리 + 위 띠. 합칠 수 있는 짝이 있으면 Step 이 테두리를 밝힌다
	local grade = GRADE_COLORS[card.Grade] or WHITE
	face.edge = make("UIStroke", { Color = grade, Thickness = 2, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, body)
	make("Frame", { Name = "GradeBand", Size = UDim2.new(1, 0, 0, 3), BackgroundColor3 = grade, BorderSizePixel = 0 }, body)
	-- 그림도 보이는 폭에 맞춘다: 겹쳐 있으면 가운데를 크게 잘라 보이고(상징은 그림 가운데에 있다), 다 펴지면 통째로
	local art = UiSkin.SkillArt[tostring(card.SkillId)]
	face.art = nil
	if art and art ~= "" then
		face.art = make("ImageLabel", { Name = "Art", Image = art, ImageTransparency = if card.Why then 0.45 else 0, BackgroundTransparency = 1, Position = UDim2.new(0, 2, 0.035, 0), Size = UDim2.new(0, face.seen - 4, 0.42, 0), ScaleType = Enum.ScaleType.Crop }, body)
	end
	-- 글: 겹쳐서 보이는 폭(face.seen) 안에 놓는다. 올리면 온 폭
	local words = make("Frame", { Name = "Words", BackgroundTransparency = 1, Size = UDim2.fromOffset(face.seen, CH) }, body)
	face.words = words
	local function line(text: string, y: number, h: number, size: number, color: Color3)
		local item = make("TextLabel", {
			BackgroundTransparency = 1,
			Position = UDim2.fromOffset(2, y),
			Size = UDim2.new(1, -4, 0, h),
			Text = text,
			Font = Enum.Font.GothamBold,
			TextSize = size,
			TextColor3 = color,
			TextWrapped = true,
			TextTruncate = Enum.TextTruncate.AtEnd,
		}, words)
		pcall(function()
			item:SetAttribute("NoOutline", true)
		end)
	end
	line(card.Name, 51, 19, 8, INK)
	if card.Why then
		line(card.Why, 70, 18, 7, RED)
	else
		if card.Damage > 0 then
			line(BattleSkills.DamageText(card), 69, 12, 12, RED)
		end
		line(if card.Stamina > 0 then "스테미나 " .. card.Stamina else "", 80, 9, 7, INK)
	end
	-- 맨 아래 띠: 킵 · 킵 중(금색 + 압정) · 특수 카드는 늘 남는다
	local strip = make("Frame", { Name = "Keep", Position = UDim2.new(0, 0, 1, -TAB), Size = UDim2.new(1, 0, 0, TAB), BackgroundColor3 = if card.Special then GRADE_COLORS.Platinum elseif card.Keep then GOLD else INK, BackgroundTransparency = if card.Keep or card.Special then 0 else 0.86, BorderSizePixel = 0 }, body)
	local tab = make("TextLabel", { BackgroundTransparency = 1, Size = UDim2.new(0, face.seen, 1, 0), Text = if card.Special then "계속 남음" elseif card.Keep then "킵 중" else "킵", Font = Enum.Font.GothamBlack, TextSize = if card.Special then 7 else 8, TextColor3 = INK, TextTransparency = if card.Keep or card.Special then 0 else 0.15 }, strip)
	pcall(function()
		tab:SetAttribute("NoOutline", true)
	end)
	face.tab, face.strip = tab, strip
	if card.Keep then
		local pin = make("Frame", { Name = "Pin", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(CW / 2, 2), Size = UDim2.fromOffset(9, 9), BackgroundColor3 = RED, BorderSizePixel = 0 }, body)
		make("UICorner", { CornerRadius = UDim.new(1, 0) }, pin)
		make("UIStroke", { Color = GOLD, Thickness = 1.5 }, pin)
	end
end

-- 겹쳐서 보이는 폭이 바뀌면 글 자리만 고친다
local function seen(face: any, width: number)
	if math.abs(face.seen - width) < 0.5 then
		return
	end
	face.seen = width
	face.words.Size = UDim2.fromOffset(width, CH)
	face.tab.Size = UDim2.new(0, width, 1, 0)
	if face.art then
		face.art.Size = UDim2.new(0, width - 4, 0.42, 0)
	end
end

function HandView:_face(card: Card, x: number, y: number, scale: number): any
	local gui = make("Frame", { Name = "Card" .. card.Key, AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(CW, CH), BackgroundTransparency = 1 }, self.root)
	local face: any = {
		gui = gui,
		body = make("ImageLabel", { Name = "Paper", Size = UDim2.fromScale(1, 1), BorderSizePixel = 0 }, gui),
		scaler = make("UIScale", { Scale = scale }, gui),
		seen = CW,
		x = x, y = y, s = scale, r = 0, sx = 1,
		tx = x, ty = y, ts = scale, tr = 0,
		z = 10,
	}
	paint(face, card)
	return face
end

--=== 움직임 ===--

-- 목표(tx, ty)까지 T 초 동안 날린다. arc = 위로 휘는 높이, lift = 중간에 커지는 만큼, wait = 기다렸다 출발, land = 닿았을 때
local function fly(face: any, T: number, arc: number, lift: number, wait: number, land: (() -> ())?, trail: boolean?)
	face.fly = { t = -wait, T = T, arc = arc, lift = lift, land = land, trail = trail, ghostAt = 0 }
end

function HandView:_after(seconds: number, fn: () -> ())
	table.insert(self.timers, { t = seconds, fn = fn })
end

-- life 초 동안 fn(0~1) 로 그리다 지우는 효과 조각
function HandView:_play(gui: any, life: number, fn: (number) -> ())
	fn(0)
	table.insert(self.fx, { gui = gui, t = 0, life = life, fn = fn })
end

function HandView:_ring(x: number, y: number, color: Color3, size: number)
	local ring = make("Frame", { Name = "Ring", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(x, y), BackgroundTransparency = 1, ZIndex = 80 }, self.root)
	make("UICorner", { CornerRadius = UDim.new(1, 0) }, ring)
	local stroke = make("UIStroke", { Color = color, Thickness = 4 }, ring)
	self:_play(ring, 0.38, function(p)
		local e = 1 - (1 - p) ^ 3
		ring.Size = UDim2.fromOffset(size * (0.25 + 0.75 * e), size * (0.25 + 0.75 * e))
		stroke.Thickness = 4 * (1 - p) + 0.5
		stroke.Transparency = p * p
	end)
end

-- 종이 조각이 사방으로
function HandView:_shards(x: number, y: number, color: Color3, count: number, reach: number)
	for i = 1, count do
		local angle = i / count * math.pi * 2 + (i % 3) * 0.35
		local far = reach * (0.65 + (i * 37 % 10) / 20)
		local bit = make("Frame", { Name = "Shard", AnchorPoint = Vector2.new(0.5, 0.5), BackgroundColor3 = if i % 2 == 0 then color else WHITE, BorderSizePixel = 0, ZIndex = 81 }, self.root)
		self:_play(bit, 0.45, function(p)
			local e = 1 - (1 - p) ^ 3
			bit.Position = UDim2.fromOffset(x + math.cos(angle) * far * e, y + math.sin(angle) * far * e + 18 * p * p)
			bit.Size = UDim2.fromOffset(7 * (1 - p) + 1, 2.5)
			bit.Rotation = math.deg(angle) + 260 * p
			bit.BackgroundTransparency = p * p
		end)
	end
end

-- 카드 위를 하얗게 덮었다 걷는다
function HandView:_flash(face: any, color: Color3)
	local glow = make("Frame", { Name = "Flash", Size = UDim2.fromScale(1, 1), BackgroundColor3 = color, BorderSizePixel = 0, ZIndex = 9 }, face.gui)
	self:_play(glow, 0.28, function(p)
		glow.BackgroundTransparency = 0.1 + 0.9 * p
	end)
end

-- 빛 한 줄기가 왼쪽에서 오른쪽으로 훑는다(등급 리롤)
function HandView:_sweep(face: any, color: Color3)
	local band = make("Frame", { Name = "Sweep", Size = UDim2.fromScale(1, 1), BackgroundColor3 = color, BorderSizePixel = 0, ZIndex = 9 }, face.gui)
	local gradient = make("UIGradient", { Rotation = 20, Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.35, 1), NumberSequenceKeypoint.new(0.5, 0), NumberSequenceKeypoint.new(0.65, 1), NumberSequenceKeypoint.new(1, 1) }) }, band)
	self:_play(band, 0.36, function(p)
		gradient.Offset = Vector2.new(-0.8 + 1.6 * p, 0)
	end)
end

function HandView:_ghost(face: any)
	local ghost = make("Frame", { Name = "Ghost", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(face.x, face.y), Size = UDim2.fromOffset(CW * face.s, CH * face.s), Rotation = face.r, BackgroundColor3 = GRADE_COLORS[face.card.Grade] or WHITE, BorderSizePixel = 0, ZIndex = 4 }, self.root)
	self:_play(ghost, 0.22, function(p)
		ghost.BackgroundTransparency = 0.6 + 0.4 * p
	end)
end

-- 합쳐진 카드가 튀어나온다
function HandView:_burst(face: any)
	local color = GRADE_COLORS[face.card.Grade] or WHITE
	face.gui.Visible = true
	face.s = face.ts * 1.45
	self:_flash(face, WHITE)
	self:_ring(face.tx, face.ty, color, 150)
	self:_shards(face.tx, face.ty, color, if face.card.Grade == "Gold" then 16 else 10, 62)
end

-- 뒤집어 새 얼굴로(종류 리롤)
local function flip(face: any, card: Card, wait: number)
	face.flip = { t = -wait, card = card }
end

--=== 자리 ===--

local function slotAt(index: number): (number, number)
	return HandView.SLOT_X + (index - 1) * (HandView.SLOT_W + HandView.SLOT_GAP) + HandView.SLOT_W / 2, HandView.SLOT_Y + HandView.SLOT_H / 2
end

-- 패 카드마다 목표 자리·크기·기울기. 끄는 카드는 마우스를 따르고 이웃은 그 자리를 비운다
function HandView:_layout()
	local drag = self.drag
	for _, group in self.groups do
		local list = group.Faces
		if drag and drag.Moving and drag.Group == group then
			list = table.clone(list)
			table.remove(list, table.find(list, drag.Face) :: number)
			table.insert(list, drag.To, drag.Face)
		end
		local mid = (#list + 1) / 2
		for i, face in list do
			face.z = 10 + i
			seen(face, if i == #list or face == self.hover then CW else math.min(self.step, CW))
			if drag and drag.Moving and drag.Face == face then
				face.z = 70
				seen(face, CW)
				continue
			end
			local off = i - mid
			face.tx = group.X + CW / 2 + (i - 1) * self.step
			face.ty = HandView.Y + CH / 2 + off * off * 1.1
			face.ts, face.tr = 1, off * 2.2
			if face == self.hover or face.card.Key == self.pending then
				face.z = 60
				face.ts = HOVER
				face.tr = 0
				face.ty = HandView.Y + CH - CH * HOVER / 2
			end
		end
	end
end

-- 쉬는 자리로 센 카드(겹치면 오른쪽 것이 위)
function HandView:_at(x: number, y: number): any
	if y < HandView.Y or y > HandView.Y + CH + 4 then
		return nil
	end
	for _, group in self.groups do
		for i = #group.Faces, 1, -1 do
			local left = group.X + (i - 1) * self.step
			if x >= left and x < left + CW then
				return group.Faces[i]
			end
		end
	end
	return nil
end

function HandView:_setHover(face: any)
	if self.hover == face then
		return
	end
	self.hover = face
	self:_layout()
	self.callbacks.Hover(if face then face.card else nil, if face then face.gui else nil)
end

--=== 입력 ===--

function HandView:_groupOf(face: any): any
	for _, group in self.groups do
		if table.find(group.Faces, face) then
			return group
		end
	end
	return nil
end

function HandView:PressKeep(x: number, y: number)
	local face = self:_at(x, y)
	if face and not face.card.Special then
		self.callbacks.Keep(face.card.Key)
	end
end

function HandView:Press(x: number, y: number)
	local face = self:_at(x, y)
	if not face or self.pending then
		return
	end
	self:_setHover(face)
	if y > HandView.Y + CH - TAB * HOVER and not face.card.Special then
		self.callbacks.Keep(face.card.Key)
		return
	end
	face.s *= 0.94 -- 눌린 느낌
	local group = self:_groupOf(face)
	self.drag = { Face = face, Group = group, X = x, Y = y, To = table.find(group.Faces, face), Moving = false }
end

function HandView:PointerMove(position: Vector3)
	local drag = self.drag
	if not drag then
		return
	end
	local x, y = self:_local(position)
	self:Drag(x, y)
end

function HandView:Drag(x: number, y: number)
	local drag = self.drag
	if not drag.Moving then
		if math.abs(x - drag.X) + math.abs(y - drag.Y) < DRAG_START then
			return
		end
		drag.Moving = true
		self.hover = nil
		self.callbacks.Hover(nil, nil)
	end
	local face = drag.Face
	face.tx, face.ty, face.ts, face.tr = x, y, HELD, 0
	drag.Play = y < PLAY_Y
	if not drag.Play and not face.card.Special then
		local normal = 0
		for _, other in drag.Group.Faces do
			normal += if other.card.Special then 0 else 1
		end
		drag.To = math.clamp(math.floor((x - drag.Group.X - CW / 2) / self.step + 0.5) + 1, 1, math.max(normal, 1))
	end
	self.dropGlow.Visible = drag.Play and self.slotCount < self.slotMax
	self:_layout()
end

function HandView:PointerUp()
	local drag = self.drag
	if not drag then
		return
	end
	self.drag = nil
	self.dropGlow.Visible = false
	local face, group = drag.Face, drag.Group
	local key = face.card.Key
	if not drag.Moving or drag.Play then
		self.pending = key
		self:_layout()
		self:_after(1, function()
			-- 답이 안 오면(보낼 수 없는 때였다) 도로 내려놓는다
			if self.pending == key then
				self.pending = nil
				self:_layout()
			end
		end)
		self.callbacks.Play(key)
		return
	end
	local from = table.find(group.Faces, face) :: number
	if drag.To ~= from then
		-- 서버 답을 기다리는 동안에도 놓은 자리에 앉아 있게
		table.insert(group.Faces, drag.To, table.remove(group.Faces, from))
		self.callbacks.Move(key, drag.To)
	end
	self:_layout()
end

--=== 스냅샷 맞추기 ===--

--[[
	state = { Serial, Event = 마지막에 일어난 일("Draw"·"Play"·"Move"·"Kind"·"Grade"·"Keep"·"Return"·"Undo"),
	  Groups = { { Unit, Cards = { Card } } }(유닛 순서), Slots = { [칸 번호] = Card? }, SlotMax, SlotUsed }
]]
function HandView:Sync(state: any)
	local fresh = state.Serial ~= self.serial
	for _, group in state.Groups do
		for _, card in group.Cards do
			fresh = fresh or self.faces[card.Key] == nil
		end
	end
	if not fresh then
		-- 패는 그대로(유닛 고르기 · 가드 · 거절된 요청): 글만 고친다
		for _, group in state.Groups do
			for _, card in group.Cards do
				paint(self.faces[card.Key], card)
			end
		end
		if self.pending and self.faces[self.pending] then
			self.faces[self.pending].shake = 0.35 -- 서버가 안 받아 준 카드: 고개를 젓는다(까닭은 기록 줄에)
		end
		self.pending = nil
		self:_layout()
		return
	end
	local event = state.Event
	local opening = self.serial == -1 and event ~= "Draw" -- 싸움 도중에 처음 그리면 연출 없이 앉힌다
	self.serial = state.Serial
	self.slotMax, self.slotCount = state.SlotMax, state.SlotUsed
	self.pending, self.drag = nil, nil
	self.dropGlow.Visible = false
	local gx, gy = slotAt(math.min(state.SlotUsed + 1, math.max(state.SlotMax, 1)))
	self.dropGlow.Position = UDim2.fromOffset(gx - HandView.SLOT_W / 2, gy - HandView.SLOT_H / 2)
	self.dropGlow.Size = UDim2.fromOffset(HandView.SLOT_W, HandView.SLOT_H)

	local counts = {}
	for i, group in state.Groups do
		counts[i] = #group.Cards
	end
	local rects, step = HandView.Layout(counts)
	self.step = step

	-- 1) 있던 카드와 새 카드를 가른다
	local old, live = self.faces, {} :: { [number]: any }
	local births: { any } = {}
	local changed: { any } = {}
	self.groups = {}
	local deck = HandView.DECK
	local function claim(card: Card, place: string): any
		local face = old[card.Key]
		if face then
			old[card.Key] = nil
			table.insert(changed, { Face = face, Card = card, Was = face.place })
		else
			face = self:_face(card, deck[1], deck[2], 0.5)
			table.insert(births, { Face = face, Card = card })
		end
		face.place = place
		live[card.Key] = face
		return face
	end
	for i, group in state.Groups do
		local faces = {}
		for n, card in group.Cards do
			faces[n] = claim(card, "Hand")
		end
		self.groups[i] = { Unit = group.Unit, X = rects[i].X, W = rects[i].W, Faces = faces }
	end
	for i, card in state.Slots do
		local face = claim(card, "Slot")
		face.z = 5
		face.tx, face.ty = slotAt(i)
		face.ts, face.tr = SLOT_SCALE, 0
		seen(face, CW)
	end
	self.faces = live
	if self.hover and (self.hover.place ~= "Hand" or not live[self.hover.card.Key]) then
		self.hover = nil
		self.callbacks.Hover(nil, nil)
	end
	self:_layout()

	-- 2) 합치기: 새 카드의 From 에 있는 옛 카드들이 그 자리로 빨려 들어간다(리롤이면 먼저 바뀐 얼굴을 보인 뒤)
	local reroll = event == "Kind" or event == "Grade"
	local swallow = if reroll then 0.5 elseif event == "Draw" then 0.75 else 0.05
	local merging: { [any]: boolean } = {}
	for _, birth in births do
		local face, sources = birth.Face, {}
		for _, key in birth.Card.From or {} do
			local source = old[key]
			if source then
				old[key] = nil
				table.insert(sources, source)
			end
		end
		if #sources == 0 then
			continue
		end
		merging[face] = true
		face.x, face.y, face.gui.Visible = face.tx, face.ty, false
		for _, source in sources do
			if reroll and not source.card.Keep then
				local mid = table.clone(birth.Card)
				mid.Grade, mid.Keep = GRADE_BELOW[birth.Card.Grade] or birth.Card.Grade, source.card.Keep
				self:_reveal(source, mid, event, 0)
			end
			source.tx, source.ty, source.ts, source.tr = face.tx, face.ty, 0.8, 0
			source.z = 55
			fly(source, 0.18, 12, 0.15, swallow, nil, true)
			table.insert(self.dying, source)
			source.dieAt = swallow + 0.18
		end
		self:_after(swallow + 0.18, function()
			self:_burst(face)
		end)
	end

	-- 3) 떠나는 카드: 새 턴이면 더미로, 아니면 사그라든다(합치기를 무른 경우 등)
	local leaving = 0
	for _, face in old do
		leaving += 1
		face.z = 3
		if event == "Draw" then
			face.tx, face.ty, face.ts, face.tr = deck[1], deck[2], 0.5, 0
			fly(face, 0.24, 16, 0, leaving * 0.015, nil)
			face.dieAt = 0.24 + leaving * 0.015
		else
			face.ts, face.dieAt = 0.4, 0.12
		end
		table.insert(self.dying, face)
	end

	-- 4) 새 카드: 합쳐진 것을 무르면 그 자리에서 갈라져 나오고, 나머지는 더미에서 한 장씩
	local dealt = 0
	for _, birth in births do
		local face = birth.Face
		if merging[face] then
			continue
		end
		if opening then
			face.x, face.y, face.s, face.r = face.tx, face.ty, face.ts, face.tr
			continue
		end
		local origin = nil
		for _, gone in self.dying do
			if gone.card.From and table.find(gone.card.From, birth.Card.Key) then
				origin = gone
			end
		end
		if origin then
			face.x, face.y, face.s = origin.x, origin.y, 0.9
			fly(face, 0.2, 8, 0.1, 0)
		else
			dealt += 1
			face.gui.Visible = false
			local merged = birth.Card.From ~= nil
			fly(face, 0.3, 26, 0.2, (if leaving > 0 then 0.28 else 0) + dealt * 0.045, function()
				if merged then
					self:_burst(face) -- 뽑는 길에 이미 합쳐진 카드
				end
			end, true)
		end
	end

	-- 5) 있던 카드: 칸으로·칸에서 날기, 리롤·킵 표시
	for n, entry in changed do
		local face, card, was = entry.Face, entry.Card, entry.Was
		if was == "Hand" and face.place == "Slot" then
			paint(face, card)
			fly(face, 0.28, 30, 0.2, 0, function()
				self:_ring(face.tx, face.ty, GRADE_COLORS[card.Grade] or WHITE, 92)
				self:_shards(face.tx, face.ty, GRADE_COLORS[card.Grade] or WHITE, 7, 34)
				self:_flash(face, WHITE)
				face.s = face.ts * 1.2
			end, true)
		elseif was == "Slot" and face.place == "Hand" then
			paint(face, card)
			fly(face, 0.22, 18, 0.1, 0, nil, true)
		elseif reroll and face.place == "Hand" and not card.Special and not card.Keep then
			self:_reveal(face, card, event, n * 0.03)
		else
			local stamped = card.Keep ~= face.card.Keep
			paint(face, card)
			if reroll and face.place == "Hand" then
				-- 리롤에 안 휘말린다: 제자리에서 버티며 빛난다
				self:_flash(face, if card.Special then GRADE_COLORS.Platinum else GOLD)
				face.shake = 0.3
			elseif stamped and event == "Keep" then
				face.s *= 1.22
				self:_flash(face, if card.Keep then GOLD else Color3.fromRGB(120, 110, 100))
				if card.Keep then
					self:_ring(face.tx, face.ty, GOLD, 110)
					self:_shards(face.tx, HandView.Y + 4, GOLD, 6, 22)
				end
			end
		end
	end
	if self.hover then
		self.callbacks.Hover(self.hover.card, self.hover.gui) -- 판을 다시 그리며 지워진 범위 미리보기를 되살린다
	end
end

-- 리롤 결과 보이기: 종류 = 뒤집기, 등급 = 빛이 훑고 종이가 바뀜(오르면 튀고 내리면 떤다)
function HandView:_reveal(face: any, card: Card, event: string, wait: number)
	if event == "Kind" then
		flip(face, card, wait)
		return
	end
	local rise = (GRADE_RANK[card.Grade] or 0) - (GRADE_RANK[face.card.Grade] or 0)
	self:_after(wait, function()
		self:_sweep(face, GRADE_COLORS[card.Grade] or WHITE)
	end)
	self:_after(wait + 0.18, function()
		paint(face, card)
		if rise > 0 then
			face.s *= 1.2
			self:_shards(face.x, face.y, GRADE_COLORS[card.Grade] or WHITE, 8, 44)
		elseif rise < 0 then
			face.shake = 0.3
		end
	end)
end

--=== 매 프레임 ===--

function HandView:_move(face: any, dt: number)
	local px = face.x
	local path = face.fly
	if path then
		path.t += dt
		if path.t < 0 then
			return
		end
		if not path.from then
			path.from = { face.x, face.y, face.s, face.r }
			face.gui.Visible = true
		end
		local from = path.from
		local p = math.min(path.t / path.T, 1)
		local e = 1 - (1 - p) ^ 3
		local bow = math.sin(p * math.pi)
		face.x = from[1] + (face.tx - from[1]) * e
		face.y = from[2] + (face.ty - from[2]) * e - bow * path.arc
		face.s = from[3] + (face.ts - from[3]) * e + bow * path.lift
		face.r = from[4] + (face.tr - from[4]) * e + bow * math.clamp((face.tx - from[1]) * 0.06, -12, 12)
		if path.trail and path.t >= path.ghostAt and p < 0.95 then
			path.ghostAt = path.t + 0.028
			self:_ghost(face)
		end
		if p >= 1 then
			face.fly = nil
			if path.land then
				path.land()
			end
		end
	else
		local held = self.drag and self.drag.Moving and self.drag.Face == face
		local a = 1 - math.exp(-dt * (if held then 26 else 16))
		face.x += (face.tx - face.x) * a
		face.y += (face.ty - face.y) * a
		face.s += (face.ts - face.s) * a
		-- 움직이는 쪽으로 기운다
		local lean = math.clamp((face.x - px) / math.max(dt, 1 / 240) * 0.014, -16, 16)
		face.r += (face.tr + lean - face.r) * (1 - math.exp(-dt * 14))
	end
	local turn = face.flip
	if turn then
		turn.t += dt
		local p = math.clamp(turn.t / 0.26, 0, 1)
		if p >= 0.5 and turn.card then
			paint(face, turn.card)
			turn.card = nil
			self:_flash(face, WHITE)
		end
		face.sx = math.max(math.abs(1 - 2 * p), 0.03)
		if p >= 1 then
			face.flip, face.sx = nil, 1
		end
	end
	local shake = 0
	if face.shake then
		face.shake -= dt
		shake = math.sin(face.shake * 70) * 5 * math.max(face.shake, 0) / 0.3
		if face.shake <= 0 then
			face.shake = nil
		end
	end
	-- 손에 든 카드는 가만히 있어도 숨 쉬듯 살짝 움직인다
	local breath = 0
	if face.place == "Hand" and not path then
		breath = math.sin(self.clock * 1.7 + face.tx * 0.02) * (if face == self.hover then 1.4 else 0.5)
	end
	local gui = face.gui
	gui.Position = UDim2.fromOffset(face.x + shake, face.y + breath)
	gui.Rotation = face.r + (if face == self.hover then breath * 0.7 else 0)
	gui.ZIndex = face.z
	gui.Size = UDim2.fromOffset(CW * face.sx, CH)
	face.words.Visible = face.sx > 0.7
	face.strip.Visible = face.sx > 0.7 and face.place ~= "Slot"
	face.scaler.Scale = math.max(face.s, 0.01)
	-- 합칠 수 있는 짝: 지금 들거나 올린 카드와 같은 유닛·같은 스킬·같은 등급이면 테두리가 뛴다
	local lead = if self.drag and self.drag.Moving then self.drag.Face else self.hover
	local card = face.card
	local pair = lead ~= nil and lead ~= face and face.place == "Hand" and lead.card.Unit == card.Unit and lead.card.SkillId == card.SkillId and lead.card.Grade == card.Grade and GRADE_RANK[card.Grade] < 3
	if pair ~= face.pair then
		face.pair = pair
		face.edge.Color = if pair then WHITE else GRADE_COLORS[card.Grade] or WHITE
	end
	face.edge.Thickness = if pair then 2.6 + math.sin(self.clock * 9) * 1.1 else 2
end

function HandView:Step(dt: number)
	self.clock += dt
	for i = #self.timers, 1, -1 do
		local timer = self.timers[i]
		timer.t -= dt
		if timer.t <= 0 then
			table.remove(self.timers, i)
			timer.fn()
		end
	end
	for _, face in self.faces do
		self:_move(face, dt)
	end
	for i = #self.dying, 1, -1 do
		local face = self.dying[i]
		face.dieAt -= dt
		if face.dieAt <= 0 then
			face.gui:Destroy()
			table.remove(self.dying, i)
		else
			self:_move(face, dt)
		end
	end
	for i = #self.fx, 1, -1 do
		local fx = self.fx[i]
		fx.t += dt
		if fx.t >= fx.life or fx.gui.Parent == nil then
			fx.gui:Destroy()
			table.remove(self.fx, i)
		else
			fx.fn(fx.t / fx.life)
		end
	end
end

return HandView
