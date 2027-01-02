--!strict
--[[
	UiSkin — 전투 UI 그림 번호표(2026-12-04 사용자 "UI 나중에 이미지 넣을거니까 유동성 있게").

	그림을 바꾸려면 여기 번호만 바꾼다: 이름 = "rbxassetid://번호". 비어 있으면 그림 없이 색과 글자로 나온다.
	지금 그림은 tools/ui/draw_ui.py 로 그린 임시본(목판화). 같은 이름·비율로 그려 끼우면 그대로 맞는다.

	이 표에 이름을 새로 적으면 BattleHud·PartyHud 에서 Name 이 같은 네모 판(Frame)에도 그 그림이 깔린다
	(Slice 에 같은 이름으로 적으면 9칸 늘리기).
]]

local BossIcons = require(script.Parent.BossIcons)
local CardArtSheets = require(game:GetService("ReplicatedStorage").Shared.CardArtSheets)
local RelicDefinitions = require(game:GetService("ReplicatedStorage").Shared.RelicDefinitions)

local UiSkin = {}

UiSkin.Images = {
	BossPage = "rbxassetid://128815764575340", -- 보스 설명 창 바탕: 나무 간판 780×900
	Dock = "rbxassetid://85085079873185", -- 크기가 변하는 판의 나무 무늬(아래 Tile): 전투 아래 판
	OrderSign = "rbxassetid://123540998978782", -- 행동 순서: 화살표 표지판, 높이 48
	WordTip = "rbxassetid://85085079873185", -- 낱말 설명 장
	SignRim = "rbxassetid://85075619939165", -- 판 테두리·네 모서리 못(9칸 늘리기)
	SkillTip = "rbxassetid://85085079873185", -- 스킬 말풍선
	GlossBox = "rbxassetid://85085079873185", -- 말풍선 옆 낱말 풀이
	BossPlate_Callisto = "rbxassetid://135005090570650", -- 보스 삽화 420×420
	BossPlate_Debug = "rbxassetid://134004383786006",
	BossTitle_Callisto = "rbxassetid://130169044933458", -- 보스 이름 264×70
	BossTitle_Debug = "rbxassetid://81652248326429", -- 196×70
	TurnStart = "rbxassetid://137701092881195", -- 턴 시작 도장 240×72
	Brush = "rbxassetid://101779869946492", -- 고른 낱말 밑 붓줄(흰색 — 게임에서 물들인다)
	-- 스킬 카드 양피지 512×830(tools/card_art/out/CardPaper_<등급>.png) — 번호는 총괄이 올린다. 비어 있으면 카드 대신 지금 버튼 모양
	SkillPaper_Bronze = "rbxassetid://136517143768675",
	SkillPaper_Silver = "rbxassetid://100347298350399",
	SkillPaper_Gold = "rbxassetid://109603251215696",
	SkillPaper_Platinum = "rbxassetid://79312697617945", -- 특수 스킬 카드(강화·연계)
	-- 전투 책상(2026-12-22, tools/ui/draw_desk.py)
	DeskTop = "rbxassetid://121462877059866", -- 책상 바닥 1024×384(가로로 이어 붙는다)
	CardGlow = "rbxassetid://134270275644045", -- 흰 카드 실루엣(가운데 128×208, 둘레 16 흐림): 그림자·빛남·잔상을 물들여 쓴다
	SlotMark = "rbxassetid://124868056909542", -- 책상에 파낸 행동 칸
	CardBack = "rbxassetid://138232953810067", -- 카드 더미 뒷면
	KeepPin = "rbxassetid://114477358631362", -- 킵한 카드를 책상에 박은 압정
	KeepStamp = "rbxassetid://128996689779577", -- '고정' 도장 192×128(흰색 — 게임에서 물들인다)
	Plaque = "rbxassetid://122045129270453", -- 작은 나무 명패(단추·머리글)
	Rope = "rbxassetid://95674684022704", -- 표지판을 매단 밧줄
	PropCandle = "rbxassetid://80886680363868", -- 책상 소품
	DmgBrush = "rbxassetid://92149572643756", -- 총 피해 뒤 먹 붓질 768×256
	DmgDigits = "rbxassetid://84331323893523", -- 총 피해 숫자 0~9(200×256 다섯 칸 두 줄)
	-- 필드 화면(2027-01-02, tools/ui/draw_field.py): 먹 지도 네 장(<줄><칸>, 한 장 = 4000 × 5000) · 작은 그림 한 장(128px 4칸 줄, 순서는 FieldHud)
	FieldMap_00 = "rbxassetid://90904787272295",
	FieldMap_01 = "rbxassetid://131689873077092",
	FieldMap_10 = "rbxassetid://95950443216695",
	FieldMap_11 = "rbxassetid://88458360787656",
	FieldIcons = "rbxassetid://105223667641170",
	TowerIcons = "rbxassetid://135406567889194", -- 탑 방·주화·유물 아이콘 한 장(tools/ui/out/TowerIcons.png, 128px 8칸 줄)
} :: { [string]: string }

-- 스킬 카드 그림 512×360(tools/card_art/out/art/<스킬 Id>.png): 스킬 Id = "rbxassetid://번호". 없으면 그림 칸을 비워 둔다
UiSkin.SkillArt = {
	Alioth = "rbxassetid://119933500798620",
	BloodCrash = "rbxassetid://92821203904103",
	BreakBackWall = "rbxassetid://108159017213668",
	Brillante = "rbxassetid://128631118111538",
	BringDown = "rbxassetid://99783323718380",
	Burst = "rbxassetid://139082706772282",
	Carnage = "rbxassetid://84787053106855",
	CarnageSwap = "rbxassetid://122089391695107",
	ChiselWork = "rbxassetid://76781107138356",
	Chorale = "rbxassetid://136213622372853",
	Cleave = "rbxassetid://125531010567061",
	Collapse = "rbxassetid://86726834560886",
	Consecrate = "rbxassetid://118011893205615",
	Constrict = "rbxassetid://78728538107409",
	Converge = "rbxassetid://72340680377044",
	Crescendo = "rbxassetid://76716850370715",
	CrescendoAlForte = "rbxassetid://125857524656049",
	Daphne = "rbxassetid://133582093385024",
	DeepBreath = "rbxassetid://137283734536370",
	DoubleSlash = "rbxassetid://134288827297263",
	DuelChallenge = "rbxassetid://111712038700237",
	Estocada = "rbxassetid://134149383043865",
	Flare = "rbxassetid://86361578306911",
	Floresco = "rbxassetid://98950407205734",
	FocusCut = "rbxassetid://122425396478630",
	ForcedDuel = "rbxassetid://99632984393217",
	FrontBackPierce = "rbxassetid://130345809707153",
	Grind = "rbxassetid://81192450489179",
	IaidoPeak = "rbxassetid://109208354902870",
	Infall = "rbxassetid://121092261794130",
	Iris = "rbxassetid://115182356571441",
	Kaibyaku = "rbxassetid://85558981146823",
	Lythrum = "rbxassetid://82835963116712",
	Magnetosphere = "rbxassetid://116835777057128",
	Megrez = "rbxassetid://82129018670429",
	Merak = "rbxassetid://106847749703130",
	Mimic = "rbxassetid://104426086412860",
	Mix = "rbxassetid://95190047723844",
	Nailing = "rbxassetid://138430597848743",
	PointBlank = "rbxassetid://79284225871383",
	Poisoning = "rbxassetid://99299563090269",
	ProtagonistStrike = "rbxassetid://98582004982748",
	Provoke = "rbxassetid://92696909776109",
	RevelDance = "rbxassetid://102878876277130",
	Reves = "rbxassetid://77392170650932",
	ScabbardStrike = "rbxassetid://88914158348143",
	SelfCarve = "rbxassetid://92085786796972",
	Septentriones = "rbxassetid://86417625265840",
	Singularity = "rbxassetid://115220512786296",
	Slam = "rbxassetid://103466035232728",
	SpaceCut = "rbxassetid://89249759114074",
	SplitFlock = "rbxassetid://133932498024525",
	Tajo = "rbxassetid://137561441842216",
	TearDown = "rbxassetid://88950110137816",
	ThreadInstinct = "rbxassetid://93473286340929",
	Throw = "rbxassetid://134761799818679",
	TripleThrust = "rbxassetid://120679940658796",
	TrueIaido = "rbxassetid://125929153494019",
	Unbind = "rbxassetid://91750170235827",
	Upswing = "rbxassetid://97847471943678",
	Veloce = "rbxassetid://139638737196689",
} :: { [string]: string }

-- 탑 능력 카드 그림 시트(1024, 칸 자리는 CardArtSheets — tools/card_art/pack_sheets.py). 시트가 없는 카드는 CardArt 도형으로 나온다
UiSkin.CardSheets = {
	Alchemist_1 = "rbxassetid://71639465942567",
	Alchemist_2 = "rbxassetid://103411001276668",
	Alchemist_3 = "rbxassetid://125218669562484",
	Attuner_1 = "rbxassetid://74218673128622",
	Attuner_2 = "rbxassetid://119091425416884",
	Attuner_3 = "rbxassetid://139617052623972",
	AzureBlade_1 = "rbxassetid://83694570664841",
	AzureBlade_2 = "rbxassetid://102743110691211",
	AzureBlade_3 = "rbxassetid://120385281216725",
	Berserker_1 = "rbxassetid://139042767254394",
	Berserker_2 = "rbxassetid://114180259141398",
	Berserker_3 = "rbxassetid://75216381232319",
	Duelist_1 = "rbxassetid://118368680469570",
	Duelist_2 = "rbxassetid://104161932953025",
	Duelist_3 = "rbxassetid://130598621839883",
	Florist_1 = "rbxassetid://112369809259079",
	Florist_2 = "rbxassetid://113233841095039",
	Florist_3 = "rbxassetid://102918059072338",
	Musician_1 = "rbxassetid://91365236585623",
	Musician_2 = "rbxassetid://79988514131785",
	Musician_3 = "rbxassetid://73251779869041",
	Pulsar_1 = "rbxassetid://131551844098258",
	Pulsar_2 = "rbxassetid://138484042213153",
	Pulsar_3 = "rbxassetid://124078306701891",
	Puppeteer_1 = "rbxassetid://130930294218287",
	Puppeteer_2 = "rbxassetid://81294955977817",
	Puppeteer_3 = "rbxassetid://139614657126461",
	Quasar_1 = "rbxassetid://92371597104088",
	Quasar_2 = "rbxassetid://80625524924369",
	Quasar_3 = "rbxassetid://97333680088624",
	WallBreaker_1 = "rbxassetid://100740062854773",
	WallBreaker_2 = "rbxassetid://89281430402493",
	WallBreaker_3 = "rbxassetid://80925586893947",
	WallMason_1 = "rbxassetid://84518575697672",
	WallMason_2 = "rbxassetid://118831697822749",
	WallMason_3 = "rbxassetid://98379442721883",
	WallPilgrim_1 = "rbxassetid://97356091373993",
	WallPilgrim_2 = "rbxassetid://88519074141319",
	WallPilgrim_3 = "rbxassetid://130773703367416",
} :: { [string]: string }

function UiSkin.CardPicture(image: ImageLabel, cardId: string): boolean
	local cell = CardArtSheets[cardId]
	local sheet = cell and UiSkin.CardSheets[cell.Sheet]
	if not sheet then
		return false
	end
	image.Image = sheet
	image.ImageRectOffset = Vector2.new(cell.X, cell.Y)
	image.ImageRectSize = Vector2.new(340, 256)
	image.ScaleType = Enum.ScaleType.Crop
	return true
end

-- 9칸 늘리기: { 늘어날 가운데 네모(그림 픽셀), 그림 1픽셀이 화면에서 차지하는 크기 }
UiSkin.Slice = {
	OrderSign = { Rect.new(60, 40, 380, 104), 1 / 3 },
	SignRim = { Rect.new(48, 48, 240, 240), 1 / 3 },
	Plaque = { Rect.new(18, 18, 270, 102), 1 / 5 },
} :: { [string]: { any } }

--[[
	크기가 글 길이·스킬 수에 따라 변하는 판(2026-12-05 사용자: 늘린 그림이 깨져 보임).
	나무 무늬(512×208, 널 4장)를 늘리지 않고 이어 붙이고, 테두리·못(SignRim)은 위에 한 겹 얹는다(자식 "Rim").
	그래서 이 판들에는 여백·줄 세우기(UIPadding·UIListLayout)를 바로 달지 말고 한 겹 안쪽 Frame 에 단다.
	자기 그림으로 바꾸면 여기서 이름을 빼면 된다(그러면 그림 한 장을 그대로 깐다).
]]
UiSkin.Tile = { Dock = true, SkillTip = true, GlossBox = true, WordTip = true } :: { [string]: boolean }

-- 번호가 적혀 있나
function UiSkin.Has(name: string?): boolean
	local id = name and UiSkin.Images[name]
	return id ~= nil and id ~= ""
end

-- 그림을 깐다(바탕색은 숨김). 번호가 없으면 아무것도 안 하고 false
function UiSkin.Set(image: ImageLabel | ImageButton, name: string): boolean
	if not UiSkin.Has(name) then
		return false
	end
	local label = image :: ImageLabel
	label.Image = UiSkin.Images[name]
	label.BackgroundTransparency = 1
	if UiSkin.Tile[name] then
		label.ScaleType = Enum.ScaleType.Tile
		label.TileSize = UDim2.fromOffset(512, 208)
		if UiSkin.Has("SignRim") and not label:FindFirstChild("Rim") then
			local rim = Instance.new("ImageLabel")
			rim.Name = "Rim"
			rim.Size = UDim2.fromScale(1, 1)
			rim.ZIndex = label.ZIndex
			UiSkin.Set(rim, "SignRim")
			rim.Parent = label
		end
		return true
	end
	local slice = UiSkin.Slice[name]
	if slice then
		label.ScaleType = Enum.ScaleType.Slice
		label.SliceCenter = slice[1]
		label.SliceScale = slice[2]
	end
	return true
end

-- TowerIcons 안 자리(0부터): 방 일곱 · 주화 · 유물(RelicDefinitions 순서). 그림 만들기 tools/ui/draw_tower_icons.py, 순서 점검 tools/ui/tower_shot.luau
UiSkin.TowerIcon = {} :: { [string]: number }
for i, key in { "방_Battle", "방_Elite", "방_Boss", "방_Rest", "방_Shop", "방_Event", "방_Treasure", "주화" } do
	UiSkin.TowerIcon[key] = i - 1
end
for i, relic in RelicDefinitions.All() do
	UiSkin.TowerIcon["유물_" .. relic.Id] = 7 + i
end

-- 보스 기술·패시브·기믹 아이콘. Images 에 ["Icon_<이름>"] 이 있으면 그 그림, 없으면 BossIcons 한 장에서 잘라 쓴다
function UiSkin.Icon(image: ImageLabel, key: string): boolean
	if UiSkin.Set(image, "Icon_" .. key) then
		return true
	end
	local tower = UiSkin.TowerIcon[key]
	if tower and UiSkin.Set(image, "TowerIcons") then
		image.ImageRectSize = Vector2.new(128, 128)
		image.ImageRectOffset = Vector2.new(tower % 8, tower // 8) * 128
		return true
	end
	local n = BossIcons.Index[key]
	local sheet = if n and n >= 64 then BossIcons.Status else BossIcons.Sheet
	if not n or sheet == "" then
		return false
	end
	n %= 64
	local cell = BossIcons.Cell
	image.Image = sheet
	image.ImageRectSize = Vector2.new(cell, cell)
	image.ImageRectOffset = Vector2.new(n % BossIcons.Cols, n // BossIcons.Cols) * cell
	return true
end

--[[
	전투 글자 테두리(2026-12-18 사용자 "글자마다 있는 검정색 박스는 없애자"). 2026-12-07 의 어두운 네모 대신
	root 아래 바탕 없는 밝은 글자에 얇은 검은 테두리만 둘러 무대 위에서도 읽히게 한다(지금 있는 것 + 나중에 생기는 것).
	이미 테두리가 있거나 어두운(종이 위 잉크) 글자, 속성 NoOutline = true 인 글자는 그대로.
]]
local function outline(t: Instance)
	if not (t:IsA("TextLabel") or t:IsA("TextButton")) or t:GetAttribute("NoOutline") then
		return
	end
	local label = t :: TextLabel
	local color = label.TextColor3
	if label.BackgroundTransparency < 0.5 or label.TextStrokeTransparency < 1 or math.max(color.R, color.G, color.B) < 0.4 then
		return
	end
	label.TextStrokeColor3 = Color3.fromRGB(10, 8, 8)
	label.TextStrokeTransparency = 0.25
	-- 글이 흐려지면 테두리도 같이
	label:GetPropertyChangedSignal("TextTransparency"):Connect(function()
		label.TextStrokeTransparency = 0.25 + 0.75 * label.TextTransparency
	end)
end

function UiSkin.Outline(root: Instance)
	pcall(function() -- 모의 실행(tools/combat/smoke_director)의 가짜 인스턴스엔 이 신호들이 없다
		for _, d in root:GetDescendants() do
			outline(d)
		end
		root.DescendantAdded:Connect(function(d)
			-- 만드는 쪽이 부모를 먼저 달고 속성을 나중에 채우는 경우가 있어 한 박자 뒤에 본다
			task.defer(outline, d)
		end)
	end)
end

return UiSkin
