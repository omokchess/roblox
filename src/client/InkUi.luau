--!strict
--[[
	InkUi — 탑·장비 화면이 같이 쓰는 목판 그림체 조각(글·단추·판·막대·말풍선). 2026-12-19.

	자리는 모두 1280×720 판 기준 픽셀(InkUi.Canvas 가 화면에 맞춰 통째로 키운다).
	붉은색은 지금 고를 수 있는 것·위험에만. 단추는 올리면 흰 바탕에 먹 글자로 뒤집힌다.
]]

local TextService = game:GetService("TextService")
local TweenService = game:GetService("TweenService")

local CardView = require(script.Parent.CardView)
local UiSkin = require(script.Parent.UiSkin)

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

-- 화면 크기에 맞춰 커지는 1280×720 판
function InkUi.Canvas(gui: ScreenGui): Frame
	local canvas = make("Frame", {
		Name = "Canvas",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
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

-- 설명 글: 백틱은 떼고 수치만 굵은 색 글씨로(기본은 종이 위 붉은 잉크). color = "#rrggbb"
function InkUi.Figures(content: string, color: string?): string
	local open = string.format('<font color="%s"><b>', color or "#961c16")
	local safe = content:gsub("`", ""):gsub("&", "&amp;"):gsub("<", "&lt;"):gsub(">", "&gt;")
	return (safe:gsub("%+?%d+%.?%d*%%?", open .. "%0</b></font>"):gsub("−" .. open, open .. "−"))
end

--[[
	능력 카드 한 장(양피지). 전투 패와 같은 종이에 문양은 먹 한 색으로 찍는다.
	card = AbilityCardDefinitions 의 카드 + Level(지금), opts = { Owner = 직업 이름, Gain = 오르는 레벨(0 = 가진 카드 보기), OnClick }
]]
local PAPER = { Common = "Bronze", Rare = "Silver", Essential = "Gold" }

function InkUi.Card(parent: Instance, card: any, x: number, y: number, w: number, opts: any): Frame
	local h = math.floor(w * 830 / 512)
	local k = w / 250
	local holder = make("Frame", { Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), BackgroundTransparency = 1 }, parent)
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
	local art = make("Frame", { Position = UDim2.fromScale(0.16, 0.04), Size = UDim2.fromScale(0.68, 0.36), ClipsDescendants = true }, paper)
	local stamp = CardView.PaintArt(art, card)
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
	line(card.Name, 0.405, 0.075, 19 * k, { Font = Enum.Font.GothamBlack })
	local level = card.Level or 0
	local gain = opts.Gain or 1
	local after = math.min(level + gain, card.MaxLevel)
	line(
		string.format("%s · %s · %s", opts.Owner or "", CardView.GRADE_STYLE[card.Grade].Name, if gain == 0 then string.format("%d / %d레벨", level, card.MaxLevel) elseif level > 0 then string.format("%d → %d레벨", level, after) else string.format("%d레벨", after)),
		0.485,
		0.045,
		math.max(11, 13 * k),
		{ TextColor3 = if level > 0 and gain > 0 then Color3.fromRGB(150, 28, 22) else Color3.fromRGB(98, 74, 54), Font = Enum.Font.GothamBold }
	)
	-- 필수 카드는 글이 길어 칸에 맞춰 줄인다. 수치가 굵어지는 만큼 폭을 조금 덜 쓰고, 필수는 봉랍 리본도 비킨다
	local about, size = InkUi.Fit((CardView.BreakSentences(card.Description):gsub("`", "")), (if card.Grade == "Essential" then 0.73 else 0.8) * w, 0.425 * h, math.max(13, math.floor(18 * k)), 8, Enum.Font.GothamMedium)
	line(InkUi.Figures(about), 0.54, 0.425, size, { RichText = true, TextWrapped = false, TextXAlignment = Enum.TextXAlignment.Left, TextYAlignment = Enum.TextYAlignment.Top })
	if opts.OnClick then
		paper.MouseEnter:Connect(function()
			holder.ZIndex = 5
			InkUi.Tween(paper, 0.12, { Position = UDim2.new(0.5, 0, 0.5, -12), Size = UDim2.fromScale(1.05, 1.05), Rotation = 0 })
		end)
		paper.MouseLeave:Connect(function()
			holder.ZIndex = 1
			InkUi.Tween(paper, 0.16, { Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 1) })
		end)
		paper.Activated:Connect(opts.OnClick)
	end
	return paper
end

return InkUi
