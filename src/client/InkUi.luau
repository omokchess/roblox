--!strict
--[[
	InkUi — 탑·장비 화면이 같이 쓰는 목판 그림체 조각(글·단추·판·막대·말풍선). 2026-12-19.

	자리는 모두 1280×720 판 기준 픽셀(InkUi.Canvas 가 화면에 맞춰 통째로 키운다).
	붉은색은 지금 고를 수 있는 것·위험에만. 단추는 올리면 흰 바탕에 먹 글자로 뒤집힌다.
]]

local TextService = game:GetService("TextService")
local TweenService = game:GetService("TweenService")

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CardView = require(script.Parent.CardView)
local UiSkin = require(script.Parent.UiSkin)
local AbilityCardDefinitions = require(ReplicatedStorage.Shared.AbilityCardDefinitions)
local BattleSkills = require(ReplicatedStorage.Shared.BattleSkills)
local CardAxes = require(ReplicatedStorage.Shared.CardAxes)
local ClassPassives = require(ReplicatedStorage.Shared.ClassPassives)
local Keywords = require(ReplicatedStorage.Shared.Keywords)

local InkUi = {}

InkUi.INK = Color3.fromRGB(21, 17, 15)
InkUi.PLATE = Color3.fromRGB(32, 26, 22)
InkUi.LIT = Color3.fromRGB(58, 47, 39) -- 고른 판
InkUi.BONE = Color3.fromRGB(235, 226, 205)
InkUi.BODY = Color3.fromRGB(206, 197, 178)
InkUi.MUTED = Color3.fromRGB(172, 163, 146)
InkUi.GOLD = Color3.fromRGB(236, 186, 78)
InkUi.RED = Color3.fromRGB(216, 57, 44)
InkUi.PAPER = Color3.fromRGB(214, 196, 158)
InkUi.PAPER_INK = Color3.fromRGB(40, 26, 17)

local WIDTH, HEIGHT = 1280, 720

function InkUi.Make(class: string, props: { [string]: any }, parent: Instance?): any
	local instance = CardView.Make(class, props)
	if instance:IsA("GuiObject") then
		instance.AutoLocalize = false
		if props.BorderSizePixel == nil then
			instance.BorderSizePixel = 0
		end
	end
	instance.Parent = parent
	return instance
end
local make = InkUi.Make

-- 화면 크기에 맞춰 커지는 1280×720 판. anchor = 화면의 어느 쪽에 붙나(없으면 가운데, (1, 0) = 오른쪽 위) — 화면 비율이 달라도 구석에 붙어 있다
function InkUi.Canvas(gui: GuiBase2d, anchor: Vector2?): Frame
	local at = anchor or Vector2.new(0.5, 0.5)
	local canvas = make("Frame", {
		Name = "Canvas",
		AnchorPoint = at,
		Position = UDim2.fromScale(at.X, at.Y),
		Size = UDim2.fromOffset(WIDTH, HEIGHT),
		BackgroundTransparency = 1,
	}, gui)
	local scale = make("UIScale", {}, canvas)
	local camera = workspace.CurrentCamera
	local function fit()
		local view = camera.ViewportSize
		scale.Scale = math.min(view.X / WIDTH, view.Y / HEIGHT)
	end
	fit()
	camera:GetPropertyChangedSignal("ViewportSize"):Connect(fit)
	return canvas
end

--[[
	글의 [키워드]·`이름` 기호는 화면에 안 나오므로 빼고 잰다. 낱말 사이에서만 줄을 바꾸고, 끝 낱말만 덩그러니 떨어지면 줄 폭을 고르게 좁힌다(사용자 2026-12-19: "줄바꿈 적절하게 해서 글이 잘리지 않게"). 줄 바꾼 글과 줄 수를 돌려준다.
	자동 줄바꿈(TextWrapped)에 맡기지 않고 직접 재서 끊는다 — 몇 줄인지 알아야 칸 높이도 맞춘다.
]]
function InkUi.Wrap(content: string, width: number, size: number, font: Enum.Font): (string, number)
	local limit = width * 0.97 -- 화면 배율에 따라 글자 폭이 조금 달라진다
	local function measure(s: string): number
		return TextService:GetTextSize((s:gsub("[%[%]`]", "")), size, font, Vector2.new(10000, 10000)).X
	end
	local function flow(raw: string, most: number): { string }
		local out, line = {}, ""
		for word in raw:gmatch("%s*%S+") do
			if line ~= "" and measure(line .. word) > most then
				table.insert(out, line)
				line = (word:gsub("^%s+", ""))
			else
				line ..= word
			end
		end
		table.insert(out, line)
		return out
	end
	local lines = {}
	for _, raw in content:split("\n") do
		local rows = flow(raw, limit)
		for cut = 9, 5, -1 do
			local tight = if #rows > 1 and measure(rows[#rows]) < limit * 0.35 then flow(raw, limit * cut / 10) else {}
			if #tight ~= #rows then
				break
			end
			rows = tight
		end
		table.move(rows, 1, #rows, #lines + 1, lines)
	end
	return table.concat(lines, "\n"), #lines
end

-- 칸(w × h)에 다 들어갈 때까지 글자를 줄인다. 줄 바꾼 글과 글자 크기
function InkUi.Fit(content: string, w: number, h: number, size: number, least: number, font: Enum.Font, lineHeight: number?): (string, number)
	while true do
		local wrapped, lines = InkUi.Wrap(content, w, size, font)
		if lines * size * 1.12 * (lineHeight or 1) <= h or size <= least then
			return wrapped, size
		end
		size -= 0.5
	end
end

-- TextWrapped 로 적은 글을 낱말 줄바꿈으로 바꿔 놓는다
local function settle(base: { [string]: any }, w: number, h: number)
	if base.TextWrapped and not base.RichText then
		base.Text, base.TextSize = InkUi.Fit(base.Text, w, h, base.TextSize, 9, base.Font, base.LineHeight)
		base.TextWrapped = false
	end
end

function InkUi.Text(parent: Instance, text: string, x: number, y: number, w: number, h: number, props: { [string]: any }?): TextLabel
	local base: { [string]: any } = {
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.fromOffset(w, h),
		BackgroundTransparency = 1,
		Text = text,
		TextColor3 = InkUi.BODY,
		Font = Enum.Font.GothamMedium,
		TextSize = 15,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextYAlignment = Enum.TextYAlignment.Center,
	}
	for key, value in props or {} do
		base[key] = value
	end
	settle(base, w, h)
	return make("TextLabel", base, parent)
end

function InkUi.Line(parent: Instance, x: number, y: number, w: number, h: number, color: Color3?, transparency: number?): Frame
	return make("Frame", {
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.fromOffset(w, h),
		BackgroundColor3 = color or InkUi.BONE,
		BackgroundTransparency = transparency or 0.6,
	}, parent)
end

-- 범위 그림 6×3: 맞는 칸은 붉게(아군을 겨누면 금색), 대상이 선 칸(o)에 흰 점. 보스 설명·스킬 설명이 같이 쓴다. 너비를 돌려준다
function InkUi.Area(parent: Instance, rows: string, x: number, y: number, cell: number, gap: number, ally: boolean?): (Frame, number)
	local w, dot = 6 * (cell + gap) - gap, math.max(3, math.floor(cell * 0.42))
	local board = make("Frame", { Name = "Area", Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, 3 * (cell + gap) - gap), BackgroundTransparency = 1 }, parent)
	for row, line in rows:split("|") do
		for column = 1, 6 do
			local mark = line:sub(column, column)
			local px, py = (column - 1) * (cell + gap), (row - 1) * (cell + gap)
			InkUi.Line(board, px, py, cell, cell, if mark == "." then InkUi.BONE elseif ally then InkUi.GOLD else InkUi.RED, if mark == "." then 0.86 else 0)
			if mark == "o" then
				InkUi.Line(board, px + (cell - dot) / 2, py + (cell - dot) / 2, dot, dot, InkUi.BONE, 0).ZIndex = 2
			end
		end
	end
	return board, w
end

-- 두 점을 잇는 선(지도의 길)
function InkUi.Link(parent: Instance, x1: number, y1: number, x2: number, y2: number, thick: number, color: Color3, transparency: number): Frame
	local dx, dy = x2 - x1, y2 - y1
	return make("Frame", {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromOffset((x1 + x2) / 2, (y1 + y2) / 2),
		Size = UDim2.fromOffset(math.sqrt(dx * dx + dy * dy), thick),
		Rotation = math.deg(math.atan2(dy, dx)),
		BackgroundColor3 = color,
		BackgroundTransparency = transparency,
	}, parent)
end

-- 글 단추. onClick 이 없으면 누를 수 없는 상태(흐림)
function InkUi.Button(parent: Instance, text: string, x: number, y: number, w: number, h: number, onClick: (() -> ())?, props: { [string]: any }?): TextButton
	local base: { [string]: any } = {
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.fromOffset(w, h),
		BackgroundColor3 = InkUi.PLATE,
		Text = text,
		TextColor3 = if onClick then InkUi.BONE else InkUi.MUTED,
		Font = Enum.Font.GothamBold,
		TextSize = 16,
		AutoButtonColor = false,
		Active = onClick ~= nil,
	}
	for key, value in props or {} do
		base[key] = value
	end
	settle(base, w - 8, h)
	local button = make("TextButton", base, parent)
	make("UIStroke", { Color = InkUi.BONE, Transparency = if onClick then 0.35 else 0.8, Thickness = 1.5, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, button)
	if onClick then
		local back, ink = base.BackgroundColor3, base.TextColor3
		button.MouseEnter:Connect(function()
			button.BackgroundColor3, button.TextColor3 = InkUi.BONE, InkUi.INK
		end)
		button.MouseLeave:Connect(function()
			button.BackgroundColor3, button.TextColor3 = back, ink
		end)
		button.Activated:Connect(onClick)
	end
	return button
end

-- 안에 글·그림을 얹는 큰 단추(고를 거리 하나). 올리면 테두리가 굵어지고 살짝 떠오른다
function InkUi.Plate(parent: Instance, x: number, y: number, w: number, h: number, onClick: (() -> ())?, props: { [string]: any }?): TextButton
	local base: { [string]: any } = {
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.fromOffset(w, h),
		BackgroundColor3 = InkUi.PLATE,
		Text = "",
		AutoButtonColor = false,
		Active = onClick ~= nil,
	}
	for key, value in props or {} do
		base[key] = value
	end
	local plate = make("TextButton", base, parent)
	local stroke = make("UIStroke", { Color = InkUi.BONE, Transparency = 0.6, Thickness = 1.5, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, plate)
	if onClick then
		plate.MouseEnter:Connect(function()
			stroke.Transparency, stroke.Thickness = 0, 2.5
			InkUi.Tween(plate, 0.1, { Position = UDim2.fromOffset(x, y - 6) })
		end)
		plate.MouseLeave:Connect(function()
			stroke.Transparency, stroke.Thickness = 0.6, 1.5
			InkUi.Tween(plate, 0.14, { Position = UDim2.fromOffset(x, y) })
		end)
		plate.Activated:Connect(onClick)
	end
	return plate
end

-- 굴리는 칸. content = 안 내용의 높이
function InkUi.Scroller(parent: Instance, x: number, y: number, w: number, h: number, content: number?): ScrollingFrame
	return make("ScrollingFrame", {
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.fromOffset(w, h),
		CanvasSize = UDim2.fromOffset(0, content or 0),
		BackgroundTransparency = 1,
		ScrollBarThickness = 5,
		ScrollBarImageColor3 = InkUi.BONE,
		ScrollBarImageTransparency = 0.4,
	}, parent)
end

--[[
	누른 자리 옆에 뜨는 할 일 목록. title = 누른 것의 이름, entries = { { 이름, 누르면(없으면 흐림) } }, 바깥을 누르면 close.
	(x, y, w) = 누른 칸의 왼쪽 위와 너비. 오른쪽에 자리가 없으면 왼쪽에 붙는다.
]]
local MENU_W, MENU_H, MENU_PAD, MENU_TOP = 172, 36, 12, 40
function InkUi.Menu(page: Instance, x: number, y: number, w: number, title: string, entries: { { any } }, close: () -> ())
	local shade = make("TextButton", { Name = "MenuShade", Size = UDim2.fromScale(1, 1), BackgroundColor3 = InkUi.INK, BackgroundTransparency = 0.45, Text = "", AutoButtonColor = false, ZIndex = 40 }, page)
	shade.Activated:Connect(close)
	local h = MENU_TOP + #entries * (MENU_H + 6) - 6 + MENU_PAD
	local left = if x + w + 10 + MENU_W <= WIDTH - 20 then x + w + 10 else x - 10 - MENU_W
	local menu = make("Frame", { Name = "Menu", Position = UDim2.fromOffset(left, math.min(y, HEIGHT - 20 - h)), Size = UDim2.fromOffset(MENU_W, h), BackgroundColor3 = InkUi.INK, ZIndex = 41 }, page)
	make("UIStroke", { Color = InkUi.BONE, Thickness = 2 }, menu)
	InkUi.Text(menu, title, MENU_PAD, 6, MENU_W - MENU_PAD * 2, 30, { Font = Enum.Font.GothamBlack, TextSize = 17, TextColor3 = InkUi.BONE })
	for index, entry in entries do
		InkUi.Button(menu, entry[1], MENU_PAD, MENU_TOP + (index - 1) * (MENU_H + 6), MENU_W - MENU_PAD * 2, MENU_H, entry[2], { Name = "Menu_" .. entry[1], TextSize = 15 })
	end
end

function InkUi.Bar(parent: Instance, x: number, y: number, w: number, h: number, ratio: number, color: Color3): Frame
	local back = make("Frame", { Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), BackgroundColor3 = InkUi.INK }, parent)
	make("UIStroke", { Color = InkUi.BONE, Transparency = 0.55, Thickness = 1 }, back)
	return make("Frame", { Size = UDim2.fromScale(math.clamp(ratio, 0, 1), 1), BackgroundColor3 = color }, back)
end

-- 아이콘(UiSkin/BossIcons). 그림이 아직 없으면 글자 하나로
function InkUi.Icon(parent: Instance, key: string, x: number, y: number, size: number, fallback: string, props: { [string]: any }?): GuiObject
	local base: { [string]: any } = { Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(size, size), BackgroundTransparency = 1 }
	for name, value in props or {} do
		base[name] = value
	end
	local image = make("ImageLabel", base)
	if UiSkin.Icon(image, key) then
		image.Parent = parent
		return image
	end
	image:Destroy()
	return InkUi.Text(parent, fallback, x, y, size, size, {
		Font = Enum.Font.GothamBlack,
		TextSize = size * 0.42,
		TextColor3 = base.ImageColor3 or InkUi.BONE,
		TextXAlignment = Enum.TextXAlignment.Center,
		AnchorPoint = base.AnchorPoint,
		ZIndex = base.ZIndex,
	})
end

function InkUi.Tween(instance: Instance, seconds: number, goal: { [string]: any }, delay: number?)
	TweenService:Create(instance, TweenInfo.new(seconds, Enum.EasingStyle.Quart, Enum.EasingDirection.Out, 0, false, delay or 0), goal):Play()
end

--[[
	설명 글: 백틱으로 싼 스킬 이름은 굵게, `~~…~~` 는 취소선(사라지는 효과), 수치는 굵은 색 글씨로.
	수치 색(2026-12-21 사용자 아이디어 11): 고정 수치는 진한 빨강, 퍼센트는 주황. 레벨이 오르는 '옛 값→새 값'은 옛 값을 흐리게.
	color = "#rrggbb" 를 주면 수치를 모두 그 색으로(어두운 판 위 유물 글).
]]
local FIXED_INK, RATE_INK, OLD_INK = "#961c16", "#a8500c", "#8c7a66"
function InkUi.Figures(content: string, color: string?): string
	local function paint(token: string, tint: string?, plain: boolean?): string
		local hex = tint or color or (if token:sub(-1) == "%" then RATE_INK else FIXED_INK)
		return if plain then string.format('<font color="%s">%s</font>', hex, token) else string.format('<font color="%s"><b>%s</b></font>', hex, token)
	end
	local out = {}
	for index, part in content:split("`") do
		local safe = part:gsub("&", "&amp;"):gsub("<", "&lt;"):gsub(">", "&gt;")
		-- '+20→30%' 는 자리표시로 빼 두고 나머지 수치를 칠한 뒤 되돌린다(칠한 태그 안 숫자를 또 칠하지 않게)
		local held: { string } = {}
		safe = safe:gsub("%+?%d+%.?%d*%%?→%d+%.?%d*%%?", function(token: string): string
			table.insert(held, token)
			return "\1" .. string.rep("D", #held) .. "\1"
		end)
		safe = safe:gsub("%+?%d+%.?%d*%%?", function(token: string): string
			return paint(token)
		end)
		for slot, token in held do
			local was, now = token:match("^(.-)→(.*)$")
			local done = paint(was :: string, OLD_INK, true) .. "→" .. paint(now :: string, if color then nil elseif (now :: string):sub(-1) == "%" then RATE_INK else FIXED_INK)
			safe = safe:gsub("\1" .. string.rep("D", slot) .. "\1", function(): string
				return done
			end, 1)
		end
		safe = safe:gsub('−(<font color="#%x+"><b>)', "%1−"):gsub('−(<font color="#%x+">)', "%1−"):gsub("~~(.-)~~", "<s>%1</s>")
		table.insert(out, if index % 2 == 0 and part ~= "" then "<b>" .. safe .. "</b>" else safe)
	end
	return table.concat(out)
end

--[[
	능력 카드 한 장(양피지). 전투 패와 같은 종이에 문양은 먹 한 색으로 찍는다.
	card = AbilityCardDefinitions 의 카드 + Level(지금), opts = { Owner = 직업 이름, Gain = 오르는 레벨(0 = 가진 카드 보기), OnClick }
]]
--[[
	카드 본문 자리. 글이 길면 글자를 줄이기 전에 그림 칸을 0.36h → 0.22h 로 줄여 본문을 위로 올리고,
	그래도 안 들어가면 그때 글자를 하한(폭 250 기준 12, 절대 11)까지 줄인다. 문장마다 줄을 나눠 반 줄씩 띄우고,
	card.Footer(호환 불가 같은 부가 정보)는 본문 밖 아래 꼬리말로.
	돌려주는 값: ArtH, Size(본문 글자), Floor(하한), Fits, Rows = { { Text, Lines, Y, H } }, Footer = { Text, Size, Y, H }?
]]
local BODY_FONT = Enum.Font.GothamMedium
local LINE_GAP = 1.1
local MIN_SIZE = 9 -- 하한(Floor) 안에 안 들어가는 카드만 여기까지 내려간다(넘쳐 나가는 것보다 낫다). 그런 카드는 문구를 줄일 후보
-- 종이 그림(SkillPaper_*)에 이름 밑 가는 선이 0.47h 에 박혀 있다. 글이 길면 그림 칸을 0.30 으로 줄여 이름·등급 줄을 선 위로 올리고 본문을 선 바로 밑(0.49h)에서 시작한다(더 줄여도 선 위로는 못 간다)
local ART_STEPS = { 0.36, 0.30 }

function InkUi.CardLayout(card: any, w: number): any
	local h = math.floor(w * 830 / 512)
	local k = w / 250
	local floor = math.max(11, 12 * k)
	local textW = 0.84 * w * 0.98 -- 굵은 키워드가 조금 더 넓다
	local sentences = CardView.BreakSentences(card.Description or ""):split("\n")
	local footText = card.Footer
	local gap = 0.3 -- 문장 사이(줄 높이 배). 하한까지 줄여도 넘치면 0 으로 붙인다
	local function try(artH: number, size: number): (boolean, any)
		local y = (if artH < 0.36 then 0.49 else artH + 0.17) * h
		local bottom = 0.975 * h
		local footer
		if footText and footText ~= "" then
			local fs = math.max(9, size * 0.8)
			local text, lines = InkUi.Wrap(footText, textW, fs, BODY_FONT)
			local fh = lines * fs * 1.12 + 8
			bottom -= fh
			footer = { Text = text, Size = fs, Y = bottom + 5, H = fh - 6, RuleY = bottom }
		end
		local rows = {}
		for _, sentence in sentences do
			if sentence:match("^%s*$") then
				continue
			end
			-- 항목 글(2026-12-21 사용자 양식): "- 효과" / "  - 딸린 설명". 표시(-)는 따로 찍고 글은 그 오른쪽에서 줄을 바꾼다(내어쓰기)
			local spaces, body = sentence:match("^(%s*)%- (.*)$")
			local depth = if spaces then math.min(1, #spaces // 2) else -1
			local indent = if depth >= 0 then (depth + 1) * size * 0.85 else 0
			-- 필수 카드의 봉랍 리본(종이 그림에 박힘, 위 0.44h~0.57h 오른쪽)을 비켜 그 높이의 글만 폭을 줄인다
			local wide = (if card.Grade == "Essential" and y < 0.57 * h then textW * 0.73 / 0.84 else textW) - indent
			local text, lines = InkUi.Wrap(body or sentence, wide, size, BODY_FONT)
			local rowH = lines * size * 1.12 * LINE_GAP
			if #rows > 0 then
				y += size * (if depth > 0 then gap * 0.25 else gap)
			end
			table.insert(rows, { Text = text, Lines = lines, Y = y, H = rowH, Indent = indent, Marker = depth >= 0, Depth = depth })
			y += rowH
		end
		return y <= bottom, { ArtH = artH, Size = size, Floor = floor, Rows = rows, Footer = footer, Fits = y <= bottom, H = h }
	end
	local size = math.max(13, math.floor(18 * k))
	local layout
	for _, artH in ART_STEPS do
		local ok
		ok, layout = try(artH, size)
		if ok then
			return layout
		end
	end
	while size > MIN_SIZE do
		size = math.max(MIN_SIZE, size - 0.5)
		local ok
		ok, layout = try(ART_STEPS[#ART_STEPS], size)
		if ok then
			return layout
		end
	end
	gap = 0
	local fits, tight = try(ART_STEPS[#ART_STEPS], size)
	if not fits and footText then
		-- 그래도 넘치면 꼬리말을 본문 끝 한 줄로 붙인다(따로 띄울 자리가 없다)
		table.insert(sentences, footText)
		footText = nil
		_, tight = try(ART_STEPS[#ART_STEPS], size)
	end
	return tight
end

local PAPER = { Common = "Bronze", Rare = "Silver", Essential = "Gold" }

-- 덱 축 표시(2026-12-21 사용자 아이디어 6): 카드의 첫 축이 그 직업 네 축 중 몇 번째냐로 항목 머리 모양을 고른다 ◆ ■ ● ○
local AXIS_SHAPES = { "Diamond", "Square", "Dot", "Ring" }
local function axisOf(card: any): (number?, any)
	local tag = card.Tags and card.Tags[1]
	for index, axis in CardAxes.ForClass(card.ClassId or "") do
		if axis.Id == tag then
			return index, axis
		end
	end
	return nil, nil
end

function InkUi.AxisMark(parent: Instance, shape: string, x: number, y: number, s: number, color: Color3): Frame
	local box = make("Frame", {
		Name = "Axis_" .. shape,
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.fromOffset(s, s),
		BackgroundColor3 = color,
		BackgroundTransparency = if shape == "Ring" then 1 else 0,
		Rotation = if shape == "Diamond" then 45 else 0,
	}, parent)
	if shape == "Dot" or shape == "Ring" then
		make("UICorner", { CornerRadius = UDim.new(1, 0) }, box)
	end
	if shape == "Ring" then
		make("UIStroke", { Color = color, Thickness = math.max(1, s * 0.2) }, box)
	end
	return box
end

-- 백틱 이름 = 카드 직업의 스킬 → 패시브(조율자 별 등) → 적 스킬 순으로 찾는다(BattleSkills.All 은 적 목록뿐). 돌려줌: 항목, 종류
local function skillNamed(name: string, classId: string?): (any, string?)
	local kit = ClassPassives.Get(classId or "")
	for _, pair in { { BattleSkills.ForClass(classId or ""), "스킬" }, { if kit then kit.Passives else {}, "패시브" }, { BattleSkills.All(), "스킬" } } do
		for _, entry in pair[1] do
			if entry.Name == name then
				return entry, pair[2]
			end
		end
	end
	return nil, nil
end

local function plainText(text: string): string
	return (text:gsub("~~", ""):gsub("[%[%]`{}]", ""))
end

-- 줄마다 폭에 맞춰 바꾸고 앞의 몇 줄만(쪽지·뒷면)
local function clip(text: string, w: number, size: number, rows: number): (string, number)
	local out, count = {}, 0
	for _, line in plainText(text):split("\n") do
		local wrapped, lines = InkUi.Wrap(line, w, size, Enum.Font.GothamMedium)
		if count + lines > rows then
			break
		end
		table.insert(out, wrapped)
		count += lines
	end
	return table.concat(out, "\n"), count
end

--[[
	풀이 쪽지(2026-12-21 사용자 아이디어 5): 카드에 마우스를 올리면 옆에 이 카드의 덱 축·[키워드]·`스킬` 풀이를 띄운다.
	x, top = 쪽지 왼쪽 위(카드를 담은 틀 기준). 돌려준 틀은 부른 쪽이 지운다
]]
local TIP_W = 236
function InkUi.CardTip(parent: Instance, card: any, x: number, top: number, leftward: boolean?): Frame
	local raw = AbilityCardDefinitions.Get(card.Id)
	local source = if raw then raw.Description else card.Description or ""
	local entries = {}
	local axisIndex, axis = axisOf(card)
	if axisIndex and axis then
		table.insert(entries, { Mark = AXIS_SHAPES[axisIndex], Title = "덱 축 · " .. axis.Name, Body = axis.Blurb })
	end
	local seen = {}
	for name in source:gmatch("`([^`]+)`") do
		if not seen[name] then
			seen[name] = true
			local found, kind = skillNamed(name, card.ClassId)
			if found then
				table.insert(entries, { Title = found.Name .. " · " .. kind, Body = found.Description or "" })
			end
		end
	end
	for _, name in Keywords.Mentioned(source) do
		local keyword = Keywords.ByName(name)
		if keyword then
			table.insert(entries, { Title = keyword.Name, Body = keyword.Description })
		end
	end
	local tip = make("Frame", { Name = "CardTip", Position = UDim2.fromOffset(x, top), Size = UDim2.fromOffset(TIP_W, 40), BackgroundColor3 = InkUi.INK, ZIndex = 30 }, parent)
	make("UIStroke", { Color = InkUi.MUTED, Thickness = 1, Transparency = 0.4 }, tip)
	-- 카드를 키운 높이(약 400)를 넘지 않게: 한 단이 차면 옆 단으로(leftward 면 왼쪽으로 넓힘), 두 단도 차면 '외 N개'
	local y, limit, col, tall = 10, 400, 0, 10
	for index, entry in entries do
		local body, lines = clip(entry.Body, TIP_W - 24, 12, 4)
		if y + 20 + lines * 15 + 8 > limit - 22 and col == 0 then
			col, tall, y = 1, y, 10
		end
		local cx = col * TIP_W
		if y + 20 + lines * 15 + 8 > limit - 22 then
			InkUi.Text(tip, string.format("외 %d개", #entries - index + 1), cx + 12, y, TIP_W - 24, 16, { TextSize = 12, TextColor3 = InkUi.MUTED, ZIndex = 31 })
			y += 20
			break
		end
		local left = cx + (if entry.Mark then 26 else 12)
		if entry.Mark then
			InkUi.AxisMark(tip, entry.Mark, cx + 12, y + 4, if entry.Mark == "Diamond" then 7 else 8, InkUi.GOLD)
		end
		InkUi.Text(tip, entry.Title, left, y, TIP_W - (left - cx) - 10, 18, { Font = Enum.Font.GothamBold, TextSize = 14, TextColor3 = InkUi.BONE, TextTruncate = Enum.TextTruncate.AtEnd, ZIndex = 31 })
		y += 20
		InkUi.Text(tip, body, cx + 12, y, TIP_W - 24, lines * 15, { TextSize = 12, TextColor3 = InkUi.BODY, LineHeight = 1.05, TextYAlignment = Enum.TextYAlignment.Top, ZIndex = 31 })
		y += lines * 15 + 8
	end
	tall = math.max(tall, y)
	InkUi.Text(tip, "오른쪽 클릭: 뒷면(잘 맞는 카드)", 12, tall, TIP_W - 24, 16, { TextSize = 11, TextColor3 = InkUi.MUTED, ZIndex = 31 })
	tip.Size = UDim2.fromOffset(TIP_W * (col + 1), tall + 24)
	if leftward and col == 1 then
		tip.Position = UDim2.fromOffset(x - TIP_W, top)
	end
	return tip
end

--[[
	뒷면(2026-12-21 사용자 아이디어 12): 오른쪽 클릭으로 뒤집으면 같은 직업에서 이 카드와 덱 축을 많이 나누는 카드,
	이 카드가 부르는 스킬을 보여 준다. 함께 들 수 없는 카드는 뺀다
]]
local GRADE_ORDER = { Essential = 1, Rare = 2, Common = 3 }
function InkUi.CardBack(paper: Instance, card: any, w: number, h: number): Frame
	local k = w / 250
	local back = make("Frame", { Name = "Back", Size = UDim2.fromScale(1, 1), BackgroundColor3 = InkUi.PAPER, ZIndex = 20 }, paper)
	make("UIStroke", { Color = InkUi.PAPER_INK, Thickness = 1, Transparency = 0.5 }, back)
	local raw = AbilityCardDefinitions.Get(card.Id) :: any
	local tags = (raw and raw.Tags) or card.Tags or {}
	local blocked: { [string]: boolean } = { [card.Id] = true }
	for _, id in (raw and raw.Excludes) or {} do
		blocked[id] = true
	end
	local scored = {}
	for _, grade in { "Essential", "Rare", "Common" } do
		for _, other in AbilityCardDefinitions.GetPool(card.ClassId, grade :: any) do
			local shared = 0
			for _, tag in other.Tags or {} do
				shared += if table.find(tags, tag) then 1 else 0
			end
			local excludesMe = other.Excludes and table.find(other.Excludes, card.Id)
			if shared > 0 and not blocked[other.Id] and not excludesMe then
				table.insert(scored, { Card = other, Shared = shared })
			end
		end
	end
	table.sort(scored, function(a, b)
		if a.Shared ~= b.Shared then
			return a.Shared > b.Shared
		end
		return (GRADE_ORDER[a.Card.Grade] or 9) < (GRADE_ORDER[b.Card.Grade] or 9)
	end)
	local x, tw = 0.08 * w, 0.84 * w
	local size = math.max(11, 14 * k)
	InkUi.Text(back, "잘 맞는 카드", x, 0.05 * h, tw, 26 * k, { Font = Enum.Font.GothamBlack, TextSize = 19 * k, TextColor3 = InkUi.PAPER_INK, TextXAlignment = Enum.TextXAlignment.Center, ZIndex = 21 })
	local names = {}
	for _, tag in tags do
		local axis = CardAxes.Get(tag, card.ClassId)
		table.insert(names, if axis then axis.Name else tag)
	end
	InkUi.Text(back, "덱 축: " .. table.concat(names, " · "), x, 0.05 * h + 30 * k, tw, 18 * k, { Font = Enum.Font.GothamBold, TextSize = math.max(11, 13 * k), TextColor3 = Color3.fromRGB(98, 74, 54), TextXAlignment = Enum.TextXAlignment.Center, TextTruncate = Enum.TextTruncate.AtEnd, ZIndex = 21 })
	local y = 0.05 * h + 58 * k
	for index = 1, math.min(7, #scored) do
		local other = scored[index].Card
		local axisIndex = axisOf(other)
		if axisIndex then
			InkUi.AxisMark(back, AXIS_SHAPES[axisIndex], x + 2, y + size * 0.32, size * 0.42, InkUi.PAPER_INK)
		end
		local grade = CardView.GRADE_STYLE[other.Grade]
		InkUi.Text(back, string.format("%s  <font color=\"#8c7a66\">%s</font>", other.Name, if grade then grade.Name else ""), x + size * 0.9, y, tw - size * 0.9, size * 1.3, { TextSize = size, RichText = true, TextColor3 = InkUi.PAPER_INK, TextTruncate = Enum.TextTruncate.AtEnd, ZIndex = 21 })
		y += size * 1.45
	end
	if #scored == 0 then
		InkUi.Text(back, "같은 축 카드 없음", x, y, tw, size * 1.3, { TextSize = size, TextColor3 = Color3.fromRGB(118, 98, 80), TextXAlignment = Enum.TextXAlignment.Center, ZIndex = 21 })
		y += size * 1.45
	end
	local skills, seen = {}, {}
	for name in ((raw and raw.Description) or ""):gmatch("`([^`]+)`") do
		if not seen[name] then
			seen[name] = true
			table.insert(skills, name)
		end
	end
	if #skills > 0 then
		y += size * 0.5
		InkUi.Line(back, x, y, tw, 1, InkUi.PAPER_INK, 0.6)
		local text, lines = InkUi.Wrap("부르는 스킬: " .. table.concat(skills, ", "), tw, size, Enum.Font.GothamMedium)
		InkUi.Text(back, text, x, y + 8, tw, lines * size * 1.25, { TextSize = size, TextColor3 = InkUi.PAPER_INK, TextYAlignment = Enum.TextYAlignment.Top, ZIndex = 21 })
	end
	InkUi.Text(back, "오른쪽 클릭: 앞면", x, 0.93 * h, tw, 16 * k, { TextSize = math.max(10, 12 * k), TextColor3 = Color3.fromRGB(118, 98, 80), TextXAlignment = Enum.TextXAlignment.Center, ZIndex = 21 })
	return back
end

function InkUi.Card(parent: Instance, card: any, x: number, y: number, w: number, opts: any): Frame
	local h = math.floor(w * 830 / 512)
	local k = w / 250
	local holder = make("Frame", { Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), BackgroundTransparency = 1 }, parent)
	local layout = InkUi.CardLayout(card, w)
	local paper = make("ImageButton", {
		Name = "Card_" .. card.Id,
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = InkUi.PAPER,
		AutoButtonColor = false,
	}, holder)
	if not UiSkin.Set(paper, "SkillPaper_" .. (PAPER[card.Grade] or "Bronze")) then
		InkUi.Line(paper, 0.06 * w, 0.47 * h, 0.88 * w, 1, InkUi.PAPER_INK, 0.3)
	end
	local art = make("Frame", { Position = UDim2.fromScale(0.16, 0.04), Size = UDim2.fromScale(0.68, layout.ArtH), ClipsDescendants = true }, paper)
	local picture = make("ImageLabel", { Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1 }, art)
	local stamp: Instance = picture
	if not UiSkin.CardPicture(picture, card.Id) then
		picture:Destroy()
		stamp = CardView.PaintArt(art, card)
	end
	art.BackgroundTransparency = 1
	-- 목판으로 찍은 듯 먹과 뼈 두 색으로: 어두운 도형은 먹, 밝을수록 뼈색. 액자 원판(3)과 보석 속(21)은 등급·태그 색이라 늘 먹(층 번호는 CardArt.For)
	for _, shape in stamp:GetDescendants() do
		local key = if shape:IsA("UIStroke") then "Color" elseif shape:IsA("Frame") then "BackgroundColor3" else nil
		if key then
			local color = (shape :: any)[key] :: Color3
			local light = math.max(color.R, color.G, color.B)
			;(shape :: any)[key] = if light < 0.3 or key == "BackgroundColor3" and (shape.ZIndex == 3 and shape.Size.X.Scale > 0.5 or shape.ZIndex == 21) then InkUi.PAPER_INK else InkUi.PAPER_INK:Lerp(InkUi.BONE, math.min(1, light * 1.15))
		end
	end
	local function line(text: string, ly: number, lh: number, size: number, props: { [string]: any }?)
		local base: { [string]: any } = { TextColor3 = InkUi.PAPER_INK, TextSize = size, TextXAlignment = Enum.TextXAlignment.Center, TextWrapped = true }
		for key, value in props or {} do
			base[key] = value
		end
		return InkUi.Text(paper, text, 0.08 * w, ly * h, 0.84 * w, lh * h, base)
	end
	line(card.Name, layout.ArtH + 0.045, 0.075, 19 * k, { Font = Enum.Font.GothamBlack })
	local level = card.Level or 0
	local gain = opts.Gain or 1
	local after = math.min(level + gain, card.MaxLevel)
	line(
		string.format("%s · %s · %s", opts.Owner or "", CardView.GRADE_STYLE[card.Grade].Name, if gain == 0 then string.format("%d / %d레벨", level, card.MaxLevel) elseif level > 0 then string.format("%d → %d레벨", level, after) else string.format("%d레벨", after)),
		layout.ArtH + 0.125,
		0.045,
		math.max(11, 13 * k),
		{ TextColor3 = if level > 0 and gain > 0 then Color3.fromRGB(150, 28, 22) else Color3.fromRGB(98, 74, 54), Font = Enum.Font.GothamBold }
	)
	local axisIndex = axisOf(card)
	for _, row in layout.Rows do
		if row.Marker and row.Depth == 0 and axisIndex then
			local shape = AXIS_SHAPES[axisIndex]
			local s = layout.Size * (if shape == "Diamond" then 0.36 else 0.42)
			InkUi.AxisMark(paper, shape, 0.08 * w + row.Indent - layout.Size * 0.66, row.Y + layout.Size * 0.62 - s / 2, s, InkUi.PAPER_INK)
		elseif row.Marker then
			InkUi.Text(paper, "-", 0.08 * w + row.Indent - layout.Size * 0.7, row.Y, layout.Size * 0.7, layout.Size * 1.2, {
				TextColor3 = InkUi.PAPER_INK,
				TextSize = layout.Size,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextYAlignment = Enum.TextYAlignment.Top,
			})
		end
		InkUi.Text(paper, InkUi.Figures(row.Text), 0.08 * w + (row.Indent or 0), row.Y, 0.84 * w - (row.Indent or 0), row.H, {
			TextColor3 = InkUi.PAPER_INK,
			TextSize = layout.Size,
			RichText = true,
			TextWrapped = false,
			LineHeight = LINE_GAP,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextYAlignment = Enum.TextYAlignment.Top,
		})
	end
	local footer = layout.Footer
	if footer then
		InkUi.Line(paper, 0.1 * w, footer.RuleY, 0.8 * w, 1, InkUi.PAPER_INK, 0.6)
		InkUi.Text(paper, footer.Text, 0.08 * w, footer.Y, 0.84 * w, footer.H, {
			TextColor3 = Color3.fromRGB(118, 98, 80),
			TextSize = footer.Size,
			TextWrapped = false,
			TextXAlignment = Enum.TextXAlignment.Center,
			TextYAlignment = Enum.TextYAlignment.Top,
		})
	end
	-- 마우스를 올리면 읽을 만한 크기(폭 250 이상)로 키운다 — 다섯 장 보상(폭 153)의 작은 글도 13px 넘게. UIScale 이라 글자까지 같이 커진다
	-- opts.TipLeft = 쪽지를 카드 왼쪽에(화면 오른쪽 카드)
	local zoom = make("UIScale", { Scale = 1 }, paper)
	local scale = math.max(1.05, 250 / w)
	local tip: Frame? = nil
	paper.MouseEnter:Connect(function()
		holder.ZIndex = 5
		InkUi.Tween(paper, 0.12, { Position = UDim2.new(0.5, 0, 0.5, -12), Rotation = 0 })
		InkUi.Tween(zoom, 0.12, { Scale = scale })
		if tip then
			tip:Destroy()
		end
		local half = w * scale / 2
		tip = InkUi.CardTip(holder, card, if opts.TipLeft then w / 2 - half - 10 - TIP_W else w / 2 + half + 10, h / 2 - h * scale / 2 - 12, opts.TipLeft)
	end)
	paper.MouseLeave:Connect(function()
		holder.ZIndex = 1
		InkUi.Tween(paper, 0.16, { Position = UDim2.fromScale(0.5, 0.5) })
		InkUi.Tween(zoom, 0.16, { Scale = 1 })
		if tip then
			tip:Destroy()
			tip = nil
		end
	end)
	local back: Frame? = nil
	paper.MouseButton2Click:Connect(function()
		if back then
			back.Visible = not back.Visible
		else
			back = InkUi.CardBack(paper, card, w, h)
		end
	end)
	if opts.OnClick then
		paper.Activated:Connect(opts.OnClick)
	end
	return paper
end

return InkUi
