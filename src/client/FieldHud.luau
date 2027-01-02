--!strict
--[[
	FieldHud — 걸어 다닐 때 늘 떠 있는 화면(PC). 2027-01-02.
	사용자가 고른 시안 C:\claude\UI_도형\10_평소화면.png 의 자리·색 그대로, 편성 카드만 조금 작게.

	왼쪽 위 지역 이름 · 위 가운데 방향 띠 · 오른쪽 위 작은 지도와 할 일 · 왼쪽 아래 편성과 포션 · 오른쪽 아래 골드와 바로 열기.
	값은 BattleState.Party(편성 · 체력) · 플레이어 속성 Gold · Seen(서버 FieldStatus) 에서 온다.
	싸우는 동안과 컷신처럼 카메라를 빼앗긴 동안은 숨는다. 아직 없는 것(할 일 · 편성(인형) 말고 바로 열기 창)은 흐리게 비워 둔다.
]]

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local StarterGui = game:GetService("StarterGui")
local UserInputService = game:GetService("UserInputService")

local BattleStore = require(script.Parent.BattleStore)
local CharacterDefinitions = require(ReplicatedStorage.Shared.CharacterDefinitions)
local Continent = require(ReplicatedStorage.Shared.Continent)
local Explored = require(ReplicatedStorage.Shared.Explored)
local FormationUi = require(script.Parent.FormationUi)
local InkUi = require(script.Parent.InkUi)
local Potions = require(ReplicatedStorage.Shared.Potions)
local UiSkin = require(script.Parent.UiSkin)

local make, text = InkUi.Make, InkUi.Text
local BLACK, BOLD = Enum.Font.GothamBlack, Enum.Font.GothamBold
local RIGHT, CENTER = Enum.TextXAlignment.Right, Enum.TextXAlignment.Center

-- 시안의 색
local INK = Color3.fromRGB(38, 36, 34)
local MID = Color3.fromRGB(120, 116, 110)
local SOFT = Color3.fromRGB(176, 171, 163)
local PAPER = Color3.fromRGB(241, 237, 228)
local WHITE = Color3.fromRGB(252, 251, 248)
local RED = Color3.fromRGB(196, 62, 38)
local GREEN = Color3.fromRGB(94, 138, 92)
local DOWN = Color3.fromRGB(196, 194, 188)
local BLANK = Color3.fromRGB(234, 231, 221) -- 지도의 흰 종이(그림의 바다와 같은 색)

local NAMES = { ["탑의성역"] = "탑의 성역", ["화산"] = "지열지대" }
local SEA_GAP = 520 -- RegionAtmosphere 와 같다
local DEEP = -900 -- 이보다 깊으면 땅 위 지도가 맞지 않는다
local PER_DEGREE = 240 / 90 -- 방향 띠: 90도 = 240
local MAP, MAP_STUDS = 176, 1400 -- 작은 지도 한 변에 들어오는 거리
local LANDMARKS = { { Name = "Tower", X = -152, Z = -599 }, { Name = "Volcano", X = 1380, Z = 1800 } }
local ICON = { ["지도"] = 0, ["할 일"] = 1, ["자루"] = 2, ["인형"] = 3, ["책상"] = 4, Potion1 = 5, Potion2 = 6, Arrow = 7, Peak = 8, Coin = 9 }
local OPENERS = { { "지도", "M" }, { "할 일", "J" }, { "자루", "B" }, { "인형", "L" }, { "책상", "Tab" } }
local CARD_W, CARD_H, CARD_GAP = 90, 112, 6 -- 시안 104 × 130 에서 줄임(사용자: "크기를 조금만 줄이고")

local FieldHud = {}

local function at(x: number, y: number, w: number, h: number): { [string]: any }
	return { Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h) }
end

-- 먹 테두리를 두른 종이 칸(테두리도 UIScale 로 같이 커지게 두 겹)
local function box(parent: Instance, x: number, y: number, w: number, h: number, fill: Color3, line: number?): Frame
	local outer = make("Frame", at(x, y, w, h), parent)
	outer.BackgroundColor3 = INK
	local edge = line or 2
	make("Frame", { Name = "Fill", Position = UDim2.fromOffset(edge, edge), Size = UDim2.new(1, -edge * 2, 1, -edge * 2), BackgroundColor3 = fill }, outer)
	return outer
end

local function round(frame: GuiObject)
	make("UICorner", { CornerRadius = UDim.new(1, 0) }, frame)
end

local function icon(parent: Instance, key: string, x: number, y: number, size: number, transparency: number?): ImageLabel
	local image = make("ImageLabel", at(x - size / 2, y - size / 2, size, size), parent)
	image.BackgroundTransparency = 1
	image.ImageTransparency = transparency or 0
	UiSkin.Set(image, "FieldIcons")
	image.ImageRectSize = Vector2.new(128, 128)
	image.ImageRectOffset = Vector2.new(ICON[key] % 4, ICON[key] // 4) * 128
	return image
end

-- 누르는 키 표
local function keyTag(parent: Instance, key: string, x: number, y: number)
	local w = if #key > 1 then 36 else 22
	local tag = make("Frame", at(x, y, w, 20), parent)
	tag.BackgroundColor3 = INK
	text(tag, key, 0, 0, w, 20, { Font = BOLD, TextSize = 13, TextColor3 = WHITE, TextXAlignment = CENTER })
end

-- 어느 쪽을 보나. 0 = 북(-Z), 90 = 동(+X)
local function heading(look: Vector3): number
	return math.deg(math.atan2(look.X, -look.Z))
end
FieldHud.Heading = heading

-- -180 ~ 180
local function wrap(degrees: number): number
	return (degrees + 180) % 360 - 180
end
FieldHud.Wrap = wrap

function FieldHud.RegionName(position: Vector3): string
	if position.Y < DEEP then
		return if position.Y < -1900 then "심연" else "늪지대"
	end
	local name, _, _, gap = Continent.Locate(position.X, position.Z)
	return if gap > SEA_GAP then "바다" else NAMES[name] or name
end

--[[
	편성 인형: 전투 인형과 같은 모습(BattleClient._makeUnitLook)에 그 직업 무기를 들려 대기 자세로 몇 프레임 세운 뒤 굳혀 창에 넣는다.
	관절은 세계 안에서만 풀리므로 하늘 높이 잠깐 세운다.
]]
local function pose(unit: any, index: number, view: ViewportFrame)
	local client = script.Parent
	local BattleClient = require(client.BattleClient) :: any
	local CombatAnimator = require(client.Combat.CombatAnimator) :: any
	local CombatRig = require(client.Combat.CombatRig) :: any
	local CombatWeapons = require(client.Combat.CombatWeapons) :: any
	local CombatMotions = require(ReplicatedStorage.Shared.Combat.CombatMotions) :: any
	local doll = BattleClient._makeUnitLook({ player = Players.LocalPlayer, folder = workspace.CurrentCamera }, "Hud" .. index, unit.ClassId)
	local root = doll and doll:FindFirstChild("HumanoidRootPart")
	if not doll or not root then
		return
	end
	doll:PivotTo(CFrame.new(index * 40, 5000, 0))
	local rig = CombatRig.new(doll)
	rig:Take()
	local weapons = CombatWeapons.Attach(doll, rig, nil, unit.ClassId)
	local animator = CombatAnimator.new(rig)
	animator:SetBase(CombatMotions.Get(unit.ClassId, "Idle", weapons.Type))
	for _ = 1, 6 do
		animator:Update(1 / 60)
		weapons:Update(1 / 60)
		RunService.RenderStepped:Wait()
	end
	for _, part in doll:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored = true
		end
	end
	if not view.Parent then
		doll:Destroy()
		return
	end
	doll.Parent = view
	local camera = make("Camera", { FieldOfView = 30 }, view)
	local target = root.Position + Vector3.new(0, -0.35, 0)
	camera.CFrame = CFrame.lookAt(target + (root.CFrame * CFrame.Angles(0, math.rad(-28), 0)).LookVector * 11.8, target)
	view.CurrentCamera = camera
end

function FieldHud.Start()
	local player = Players.LocalPlayer
	local gui = make("ScreenGui", { Name = "FieldHud", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = 1, Enabled = false, ZIndexBehavior = Enum.ZIndexBehavior.Sibling }, player:WaitForChild("PlayerGui"))
	local topLeft, top, topRight, bottomLeft, bottomRight = InkUi.Canvas(gui, Vector2.new(0, 0)), InkUi.Canvas(gui, Vector2.new(0.5, 0)), InkUi.Canvas(gui, Vector2.new(1, 0)), InkUi.Canvas(gui, Vector2.new(0, 1)), InkUi.Canvas(gui, Vector2.new(1, 1))
	-- 로블록스 사람 목록은 작은 지도와 같은 자리라 끈다
	task.spawn(pcall, function()
		StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.PlayerList, false)
	end)

	-- 지역 이름 · 낮밤(무대 위 글이라 흰 테두리)
	local outlined = { Font = BLACK, TextSize = 30, TextColor3 = INK, TextStrokeColor3 = PAPER, TextStrokeTransparency = 0.35 }
	local region = text(topLeft, "", 24, 76, 300, 36, outlined)
	local hour = text(topLeft, "", 25, 112, 200, 22, { Font = BOLD, TextSize = 17, TextColor3 = INK, TextStrokeColor3 = PAPER, TextStrokeTransparency = 0.35 })

	-- 방향 띠: 눈금 한 줄(-90 ~ 450도)을 통째로 민다
	local band = make("Frame", at(400, 12, 480, 50), top)
	band.Name, band.BackgroundColor3, band.BackgroundTransparency, band.ClipsDescendants = "Compass", PAPER, 0.25, true
	local strip = make("Frame", at(0, 0, 0, 50), band)
	strip.BackgroundTransparency = 1
	for step = -12, 60 do
		local tall = if step % 6 == 0 then 12 else 6
		InkUi.Line(strip, step * 20 - 1, 48 - tall, 2, tall, INK, 0)
		if step % 12 == 0 then
			text(strip, ({ "북", "동", "남", "서" })[step // 12 % 4 + 1], step * 20 - 20, 10, 40, 24, { Font = BLACK, TextSize = 18, TextColor3 = INK, TextXAlignment = CENTER })
		end
	end
	InkUi.Line(band, 0, 48, 480, 2, INK, 0)
	local marks = {}
	for _, landmark in LANDMARKS do
		local mark: GuiObject
		if landmark.Name == "Tower" then
			mark = make("Frame", { Name = landmark.Name, Size = UDim2.fromOffset(12, 26), AnchorPoint = Vector2.new(0.5, 0), BackgroundColor3 = INK }, band)
		else
			mark = icon(band, "Peak", 0, 0, 46)
			mark.Name, mark.AnchorPoint = landmark.Name, Vector2.new(0.5, 0)
		end
		table.insert(marks, { Gui = mark, X = landmark.X, Z = landmark.Z, Y = if landmark.Name == "Tower" then 8 else -2 })
	end
	icon(top, "Peak", 640, 73, 26)

	-- 작은 지도: 북쪽이 늘 위. 땅 그림을 통째로 민다
	local map = box(topRight, 1084, 20, MAP, MAP, BLANK, 3)
	map.Name = "MiniMap"
	local window = make("Frame", { Position = UDim2.fromOffset(3, 3), Size = UDim2.fromOffset(MAP - 6, MAP - 6), BackgroundTransparency = 1, ClipsDescendants = true }, map)
	local scale = MAP / MAP_STUDS
	local land = make("Frame", { Name = "Land", Size = UDim2.fromOffset(8000 * scale, 10000 * scale), BackgroundTransparency = 1 }, window)
	for row = 0, 1 do
		for column = 0, 1 do
			local tile = make("ImageLabel", at(column * 4000 * scale, row * 5000 * scale, 4000 * scale + 1, 5000 * scale + 1), land)
			tile.BackgroundTransparency = 1
			UiSkin.Set(tile, "FieldMap_" .. row .. column)
		end
	end
	local fog = make("Frame", { Name = "Fog", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 2 }, land)
	local north = make("Frame", at(MAP / 2 - 12, 4, 24, 24), map)
	north.BackgroundColor3, north.ZIndex = INK, 3
	round(north)
	local northFill = make("Frame", { Position = UDim2.fromOffset(2, 2), Size = UDim2.fromOffset(20, 20), BackgroundColor3 = PAPER }, north)
	round(northFill)
	text(north, "북", 0, 0, 24, 24, { Font = BLACK, TextSize = 13, TextColor3 = INK, TextXAlignment = CENTER, ZIndex = 2 })
	local arrow = icon(map, "Arrow", MAP / 2, MAP / 2, 52)
	arrow.ZIndex = 3

	-- 지금 할 일: 아직 할 일이 없다
	local task_ = box(topRight, 1000, 212, 260, 58, PAPER)
	task_.Name = "Task"
	InkUi.Line(task_, 252, 0, 8, 58, SOFT, 0)
	text(task_, "할 일 없음", 16, 0, 220, 58, { Font = BOLD, TextSize = 17, TextColor3 = MID })

	-- 포션 빠른 칸: 1 · 2 로 고르고, 이어서 편성 카드(1 ~ 4)를 고르면 쓴다. 같은 칸이나 X 로 그만둔다
	local fighting, units, stock = true, {} :: { any }, {} :: Potions.Count
	local choosing: number? = nil
	local targets = make("Frame", { Name = "PotionTargets", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 6 }, bottomLeft)
	local hint = text(bottomLeft, "", 20, 702 - CARD_H - 34, 600, 26, { Name = "PotionHint", Font = BOLD, TextSize = 17, TextColor3 = WHITE, TextStrokeTransparency = 0.3 })
	local hintSerial = 0
	local function stopChoosing(why: string?)
		choosing = nil
		targets:ClearAllChildren()
		hint.Text = why or ""
		hintSerial += 1
		local mine = hintSerial
		task.delay(2, function()
			if hintSerial == mine then
				hint.Text = ""
			end
		end)
	end
	local function usePotion(index: number)
		local potion, unit = Potions.LIST[choosing or 0], units[index]
		if potion and unit and Potions.Fits(potion, unit.Health, unit.MaxHealth) then
			BattleStore.Send({ Kind = "UsePotion", Potion = potion.Id, ClassId = unit.ClassId })
			stopChoosing()
		end
	end
	local function choosePotion(k: number)
		local potion = Potions.LIST[k]
		if choosing == k then
			stopChoosing()
			return
		elseif (stock[potion.Id] or 0) <= 0 then
			stopChoosing(potion.Name .. " 없음")
			return
		end
		stopChoosing()
		for index, unit in units do
			if Potions.Fits(potion, unit.Health, unit.MaxHealth) then
				local target = make("TextButton", at(20 + (index - 1) * (CARD_W + CARD_GAP), 702 - CARD_H, CARD_W, CARD_H), targets)
				target.Name, target.Text, target.BackgroundTransparency = "Target" .. index, "", 1
				make("UIStroke", { Color = RED, Thickness = 4, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, target)
				target.Activated:Connect(function()
					usePotion(index)
				end)
			end
		end
		if #targets:GetChildren() == 0 then
			stopChoosing(if potion.Raise then "쓰러진 유닛이 없음" else "체력을 채울 유닛이 없음")
			return
		end
		hintSerial += 1 -- 고르는 동안은 글이 안 사라진다
		choosing = k
		hint.Text = string.format("%s: 누구에게 쓸까요?  (그만두기 X)", potion.Name)
	end
	local DIGITS = { [Enum.KeyCode.One] = 1, [Enum.KeyCode.Two] = 2, [Enum.KeyCode.Three] = 3, [Enum.KeyCode.Four] = 4 }
	UserInputService.InputBegan:Connect(function(input, typing)
		local tower = (player :: any).PlayerGui:FindFirstChild("TowerGui")
		if typing or not gui.Enabled or FormationUi.IsOpen() or (tower and tower.Back.Visible) then
			return
		end
		local digit = DIGITS[input.KeyCode]
		if input.KeyCode == Enum.KeyCode.X and choosing then
			stopChoosing()
		elseif digit and choosing then
			usePotion(digit)
		elseif digit and Potions.LIST[digit] then
			choosePotion(digit)
		end
	end)
	local bottles: { { any } } = {}
	local potions = 20 + 4 * (CARD_W + CARD_GAP) + 14
	for k = 1, 2 do
		local slot = box(bottomLeft, potions + (k - 1) * 66, 644, 58, 58, PAPER)
		bottles[k] = { icon(slot, "Potion" .. k, 29, 30, 52, 0.68), text(slot, "0", 30, 38, 23, 18, { Font = BOLD, TextSize = 14, TextColor3 = MID, TextXAlignment = RIGHT }) }
		keyTag(slot, tostring(k), -3, -8)
		local press = make("TextButton", { Name = "Potion_" .. k, Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Text = "", ZIndex = 5 }, slot)
		press.Activated:Connect(function()
			choosePotion(k)
		end)
	end

	-- 골드
	local purse = box(bottomRight, 1122, 576, 138, 34, PAPER)
	icon(purse, "Coin", 20, 17, 46)
	local gold = text(purse, "", 36, 0, 92, 34, { Font = BLACK, TextSize = 17, TextColor3 = INK, TextXAlignment = RIGHT })
	local function showGold()
		gold.Text = tostring(player:GetAttribute("Gold") or 0)
	end
	showGold()
	player:GetAttributeChangedSignal("Gold"):Connect(showGold)

	-- 바로 열기
	-- 창이 있는 것만 진하고 키로도 열린다. 없는 것은 흐리고 누르면 알림만
	FormationUi.Start()
	local windows: { [string]: () -> () } = { ["인형"] = FormationUi.Toggle }
	UserInputService.InputBegan:Connect(function(input, typing)
		for _, opener in OPENERS do
			local toggle = windows[opener[1]]
			if toggle and not typing and input.KeyCode == (Enum.KeyCode :: any)[opener[2]] then
				toggle()
			end
		end
	end)
	local notice = text(bottomRight, "", 860, 582, 250, 24, { Font = BOLD, TextSize = 15, TextColor3 = WHITE, TextStrokeTransparency = 0.3, TextXAlignment = RIGHT, Visible = false })
	local serial = 0
	for k, opener in OPENERS do
		local card = box(bottomRight, 900 + (k - 1) * 73, 628, 68, 74, PAPER)
		icon(card, opener[1], 34, 30, 58, if windows[opener[1]] then 0 else 0.45)
		text(card, opener[1], 0, 52, 68, 20, { Font = BOLD, TextSize = 14, TextColor3 = if windows[opener[1]] then INK else MID, TextXAlignment = CENTER })
		keyTag(card, opener[2], -3, -8)
		local press = make("TextButton", { Name = "Open_" .. k, Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Text = "", ZIndex = 5 }, card)
		press.Activated:Connect(function()
			if windows[opener[1]] then
				windows[opener[1]]()
				return
			end
			serial += 1
			local mine = serial
			notice.Text, notice.Visible = opener[1] .. " 창은 아직 없음", true
			task.delay(1.6, function()
				if serial == mine then
					notice.Visible = false
				end
			end)
		end)
	end

	-- 편성 네 명
	local party = make("Frame", { Name = "Party", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1 }, bottomLeft)
	local shown, body = "", nil :: Model?
	local function showParty(list: { any })
		local key = ""
		for _, unit in list do
			key ..= string.format("%s %d/%d ", unit.ClassId, unit.Health, unit.MaxHealth)
		end
		if key == shown and body == player.Character then
			return
		end
		shown, body = key, player.Character
		party:ClearAllChildren()
		for index, unit in list do
			local alive = unit.Health > 0
			local card = box(party, 20 + (index - 1) * (CARD_W + CARD_GAP), 702 - CARD_H, CARD_W, CARD_H, if alive then PAPER else DOWN)
			card.Name = "Unit" .. index
			local view = make("ViewportFrame", at(4, 16, CARD_W - 8, CARD_H - 48), card)
			view.BackgroundTransparency = 1
			view.Ambient, view.LightColor = Color3.fromRGB(190, 186, 180), Color3.fromRGB(150, 146, 140)
			if not alive then
				view.ImageColor3, view.Rotation = SOFT, -90
			end
			local order = make("Frame", at(5, 5, 20, 20), card)
			order.BackgroundColor3, order.ZIndex = if alive then INK else SOFT, 2
			round(order)
			text(order, tostring(index), 0, 0, 20, 20, { Font = BOLD, TextSize = 13, TextColor3 = WHITE, TextXAlignment = CENTER })
			-- 지금은 유닛이 다 같은 아바타라 이름이 있어야 누군지 안다
			text(card, CharacterDefinitions.Get(unit.ClassId).Name, 28, 6, CARD_W - 33, 18, { Font = BOLD, TextSize = 12, TextColor3 = if alive then INK else MID, TextXAlignment = RIGHT, ZIndex = 2 })
			local ratio = math.clamp(unit.Health / math.max(unit.MaxHealth, 1), 0, 1)
			local bar = box(card, 7, CARD_H - 29, CARD_W - 14, 9, WHITE, 1.5)
			InkUi.Line(bar, 1.5, 1.5, (CARD_W - 17) * ratio, 6, if ratio < 0.3 then RED else GREEN, 0)
			text(card, if alive then string.format("%d / %d", math.ceil(unit.Health), unit.MaxHealth) else "쓰러짐", 0, CARD_H - 20, CARD_W, 17, { Font = BOLD, TextSize = 13, TextColor3 = if ratio < 0.3 then RED else INK, TextXAlignment = CENTER })
			if player.Character then
				task.spawn(pose, unit, index, view)
			end
		end
	end

	BattleStore.Subscribe(function(state)
		fighting = state == nil or state.InBattle == true
		units, stock = state and state.Party or units, state and state.Potions or stock
		if fighting and choosing then
			stopChoosing()
		end
		for k, potion in Potions.LIST do
			local left = stock[potion.Id] or 0
			bottles[k][1].ImageTransparency = if left > 0 then 0 else 0.68
			bottles[k][2].Text, bottles[k][2].TextColor3 = tostring(left), if left > 0 then INK else MID
		end
	end)

	local ix, iz, seen = math.huge, math.huge, ""
	local function showFog()
		fog:ClearAllChildren()
		local reach = math.ceil(MAP_STUDS / 2 / Explored.CELL) + 1
		local cell = Explored.CELL * scale
		for z = iz - reach, iz + reach do
			local from: number? = nil
			for x = ix - reach, ix + reach + 1 do
				local blank = x <= ix + reach and not Explored.Has(seen, x, z)
				if blank and not from then
					from = x
				elseif not blank and from then
					make("Frame", { Position = UDim2.fromOffset(from * cell, z * cell), Size = UDim2.fromOffset((x - from) * cell + 0.5, cell + 0.5), BackgroundColor3 = BLANK }, fog)
					from = nil
				end
			end
		end
	end

	local since = 1
	RunService.RenderStepped:Connect(function(dt)
		local camera = workspace.CurrentCamera
		local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
		local visible = not fighting and root ~= nil and camera.CameraType == Enum.CameraType.Custom
		gui.Enabled = visible
		if not visible or not root then
			return
		end
		local position = root.Position
		local facing = heading(camera.CFrame.LookVector)
		strip.Position = UDim2.fromOffset(240 - facing % 360 * PER_DEGREE, 0)
		for _, mark in marks do
			local off = wrap(heading(Vector3.new(mark.X - position.X, 0, mark.Z - position.Z)) - facing)
			mark.Gui.Position = UDim2.fromOffset(240 + off * PER_DEGREE, mark.Y)
		end
		land.Position = UDim2.fromOffset((MAP - 6) / 2 - (position.X - Explored.X0) * scale, (MAP - 6) / 2 - (position.Z - Explored.Z0) * scale)
		arrow.Rotation = heading(root.CFrame.LookVector)

		since += dt
		if since < 0.25 then
			return
		end
		since = 0
		region.Text = FieldHud.RegionName(position)
		hour.Text = if Lighting.ClockTime >= 6 and Lighting.ClockTime < 18 then "낮" else "밤"
		land.Visible = position.Y > DEEP
		local nx, nz = Explored.Cell(position.X, position.Z)
		local now = player:GetAttribute("Seen") or Explored.EMPTY
		if nx ~= ix or nz ~= iz or now ~= seen then
			ix, iz, seen = nx, nz, now
			showFog()
		end
		showParty(units)
	end)
end

return FieldHud
