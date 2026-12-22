--!strict
--[[
	TowerEvents — 탑 사건(글과 결과). 2026-12-18, 사양: 회사/탑_로그라이크_사양.md 5절.

	고르는 줄에는 결과가 **그대로** 붙는다(TowerEvents.Describe) — 모르고 당하는 선택은 두지 않는다.
	결과(Effects)
	  { "Coin", n }        프론 ±n                 { "Heal", r } / { "Hurt", r }  모두 최대 체력의 r 만큼(이걸로 쓰러지지 않음)
	  { "Card", 등급 }     그 등급 카드 셋 중 하나   { "Relic", 티어 }              유물 셋 중 하나
	  { "Train", n }       무작위 카드 n장 +1레벨    { "LoseCard" }                 무작위 카드 한 장을 잃음
	  { "LoseRelic" }      무작위 유물 하나를 잃음   { "Elite" }                    정예와 싸움(이기면 정예 보상)
	  { "Flip", A, B }     반반으로 A 또는 B
	Need = 있어야 고를 수 있는 것: Coin 프론 · Card/Relic 가진 장수
]]

export type Effect = { any }
export type Option = { Text: string, Effects: { Effect }, Need: { [string]: number }? }
export type Event = { Id: string, Name: string, Text: string, Options: { Option } }

local events: { Event } = {
	{
		Id = "BlindFiddler",
		Name = "눈먼 악사",
		Text = "계단참에 앉은 악사가 줄이 남은 바이올린을 켠다.\n연주를 마치니 뭔가를 기다리는 것 같다.",
		Options = {
			{ Text = "프론을 놓고 한 곡을 더 듣는다.", Need = { Coin = 30 }, Effects = { { "Coin", -30 }, { "Train", 2 } } },
			{ Text = "그냥 듣고 일어선다.", Effects = { { "Heal", 0.1 } } },
		},
	},
	{
		Id = "SinkingShrine",
		Name = "가라앉은 사당",
		Text = "물이 무릎까지 찬 방 한가운데에 사당이 잠겨 있다.\n제단 위에 아직 젖지 않는 물건이 보인다.",
		Options = {
			{ Text = "물건을 꺼내본다.", Effects = { { "Hurt", 0.2 }, { "Relic", 1 } } },
			{ Text = "방 안의 물을 마셔본다.", Effects = { { "Heal", 0.2 } } },
			{ Text = "물 속에 일렁이는 동전을 줍는다.", Effects = { { "Coin", 35 } } },
		},
	},
	{
		Id = "TwoDoors",
		Name = "두 개의 문",
		Text = "똑같은 크기, 똑같은 형태의 문이 나란히 놓여있다.\n한쪽에서는 따뜻한 바람이 불어오고, 다른 한쪽에서는 쇠 냄새가 난다.",
		Options = {
			{ Text = "따뜻한 바람이 불어오는 문을 연다.", Effects = { { "Flip", { "Relic", 1 }, { "Hurt", 0.25 } } } },
			{ Text = "쇠 냄새가 나는 문을 연다.", Effects = { { "Coin", 15 } } },
		},
	},
	{
		Id = "WallFace",
		Name = "벽 속의 얼굴",
		Text = "벽돌 사이에 얼굴이 끼어 있다.\n다가가니 눈을 뜨며 잊고싶은 것 하나를 맡아주겠다고 한다.",
		Options = {
			{ Text = "기억 하나를 맡긴다.", Need = { Card = 1 }, Effects = { { "LoseCard" }, { "Card", "Rare" } } },
			{ Text = "입을 막고 지나간다.", Effects = { { "Coin", 20 } } },
		},
	},
	{
		Id = "GaleHunter",
		Name = "길 잃은 바람 사냥꾼",
		Text = "늪에서 온 사냥꾼이 부러진 창을 붕대로 감고 있다.\n위층에서 쫓던 짐승을 놓쳤다며 같이 가겠느냐고 묻는다.",
		Options = {
			{ Text = "함께 올라간다.", Effects = { { "Elite" } } },
			{ Text = "조금의 붕대를 받는다.", Effects = { { "Heal", 0.15 } } },
		},
	},
	{
		Id = "WeighingHand",
		Name = "저울을 든 손",
		Text = "천장에서 내려온 커다란 손이 저울을 들고 있다.\n한쪽 접시는 비어 있고, 다른쪽 접시에는 낡은 유물이 놓여 있다.",
		Options = {
			{ Text = "프론을 바친다.", Need = { Coin = 70 }, Effects = { { "Coin", -70 }, { "Relic", 1 } } },
			{ Text = "피를 바친다.", Effects = { { "Hurt", 0.3 }, { "Relic", 1 } } },
			{ Text = "유물을 바친다.", Need = { Relic = 1 }, Effects = { { "LoseRelic" }, { "Coin", 110 } } },
		},
	},
	{
		Id = "FrozenKitchen",
		Name = "얼어붙은 부엌",
		Text = "솥이 끓던 모습 그대로 얼어 있다.\n부뚜막에는 아직 불씨가 하나 남아 있는 것 같다.",
		Options = {
			{ Text = "솥을 녹여 다같이 나눠 먹는다.", Effects = { { "Heal", 0.3 } } },
			{ Text = "불을 지펴 날을 달군다.", Effects = { { "Train", 1 } } },
		},
	},
	{
		Id = "DiceKeeper",
		Name = "주사위 지기",
		Text = "카지노 조끼를 입은 슬라임이 주사위 컵을 내민다.\n말이 통하지는 않지만, 벽에 규칙이 쓰여있다.",
		Options = {
			{ Text = "올인.", Need = { Coin = 50 }, Effects = { { "Flip", { "Coin", 80 }, { "Coin", -50 } } } },
			{ Text = "조금만 건다.", Need = { Coin = 20 }, Effects = { { "Flip", { "Coin", 30 }, { "Coin", -20 } } } },
			{ Text = "컵을 빼앗는다.", Effects = { { "Elite" } } },
		},
	},
	{
		Id = "OldTrainingHall",
		Name = "텅 빈 수련장",
		Text = "바닥에 수백 개의 발자국이 보인다.\n가장 최근의 것으로 보이는 발자국은 벽을 뚫고 이어진다.",
		Options = {
			{ Text = "지칠 때까지 발자국의 경로를 따라해본다.", Effects = { { "Hurt", 0.15 }, { "Train", 2 } } },
			{ Text = "벽 너머를 살펴본다.", Effects = { { "Card", "Common" } } },
		},
	},
	{
		Id = "SixChairs",
		Name = "여섯 의자",
		Text = "여섯 개의 의자가 둥근 탁자를 중심으로 일정하게 놓여있다.\n다섯 개의 의자에는 먼지가 쌓여있지만, 하나의 의자는 깨끗하게 보인다.",
		Options = {
			{ Text = "깨끗한 의자에 한명이 앉는다.", Effects = { { "Card", "Rare" } } },
			{ Text = "먼지가 쌓인 의자에 한명씩 앉는다.", Effects = { { "Heal", 0.2 }, { "Coin", 10 } } },
		},
	},
	{
		Id = "BlackPuddle",
		Name = "검은 웅덩이",
		Text = "바닥에 심연처럼 어두운 웅덩이가 고여있다.\n웅덩이를 들여다보면 저 너머에서도 들여다보는 느낌이 든다.",
		Options = {
			{ Text = "손을 담가본다.", Effects = { { "Hurt", 0.35 }, { "Relic", 2 } } },
			{ Text = "돌을 던져본다.", Effects = { { "Flip", { "Coin", 60 }, { "Elite" } } } },
			{ Text = "무시하고 지나간다.", Effects = {} },
		},
	},
	{
		Id = "SleepingGuard",
		Name = "잠든 문지기",
		Text = "문지기가 자신의 창에 기댄 채로 자고 있다.\n허리춤의 열쇠 꾸러미가 숨소리에 맞춰 흔들린다.",
		Options = {
			{ Text = "열쇠를 가져간다.", Effects = { { "Flip", { "Card", "Rare" }, { "Elite" } } } },
			{ Text = "옆에 앉아 같이 잔다.", Effects = { { "Heal", 0.25 } } },
		},
	},
}

local byId: { [string]: Event } = {}
for _, event in events do
	byId[event.Id] = event
end

local TowerEvents = {}

function TowerEvents.All(): { Event }
	return events
end

function TowerEvents.Get(id: string): Event?
	return byId[id]
end

local GRADES: { [string]: string } = { Common = "일반", Rare = "희귀", Essential = "필수" }

local function one(effect: Effect, coinScale: number): string
	local kind, value = effect[1], effect[2]
	if kind == "Coin" then
		value = if value > 0 then math.floor(value * coinScale) else value
		return string.format("%s%d 프론", if value >= 0 then "+" else "−", math.abs(value))
	elseif kind == "Heal" then
		return string.format("유닛 전체 체력 %d%% 회복", value * 100)
	elseif kind == "Hurt" then
		return string.format("유닛 전체 체력 %d%% 감소", value * 100)
	elseif kind == "Card" then
		return GRADES[value] .. " 카드 한 장"
	elseif kind == "Relic" then
		return if value >= 2 then "보스 유물 하나" else "유물 하나"
	elseif kind == "Train" then
		return string.format("무작위 카드 %d장 +1레벨", value)
	elseif kind == "LoseCard" then
		return "무작위 카드 한 장을 잃음"
	elseif kind == "LoseRelic" then
		return "무작위 유물 하나를 잃음"
	elseif kind == "Elite" then
		return "정예 전투"
	elseif kind == "Flip" then
		return string.format("%s / %s", one(value, coinScale), one(effect[3], coinScale))
	end
	error("모르는 결과: " .. tostring(kind))
end

-- 고르는 줄에 붙는 결과 글
function TowerEvents.Describe(option: Option, coinScale: number?): string
	if #option.Effects == 0 then
		return "아무 일도 벌어지지 않았다."
	end
	local parts = {}
	for _, effect in option.Effects do
		table.insert(parts, one(effect, coinScale or 1))
	end
	return table.concat(parts, " · ")
end

return TowerEvents
