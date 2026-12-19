--!strict
--[[
	TowerEvents — 탑 사건(글과 결과). 2026-12-18, 사양: 회사/탑_로그라이크_사양.md 5절.

	고르는 줄에는 결과가 **그대로** 붙는다(TowerEvents.Describe) — 모르고 당하는 선택은 두지 않는다.
	결과(Effects)
	  { "Coin", n }        주화 ±n                 { "Heal", r } / { "Hurt", r }  모두 최대 체력의 r 만큼(이걸로 쓰러지지 않음)
	  { "Card", 등급 }     그 등급 카드 셋 중 하나   { "Relic", 티어 }              유물 셋 중 하나
	  { "Train", n }       무작위 카드 n장 +1레벨    { "LoseCard" }                 무작위 카드 한 장을 잃음
	  { "LoseRelic" }      무작위 유물 하나를 잃음   { "Elite" }                    정예와 싸움(이기면 정예 보상)
	  { "Flip", A, B }     반반으로 A 또는 B
	Need = 있어야 고를 수 있는 것: Coin 주화 · Card/Relic 가진 장수
]]

export type Effect = { any }
export type Option = { Text: string, Effects: { Effect }, Need: { [string]: number }? }
export type Event = { Id: string, Name: string, Text: string, Options: { Option } }

local events: { Event } = {
	{
		Id = "BlindFiddler",
		Name = "눈먼 악사",
		Text = "계단참에 앉은 악사가 줄 하나 남은 바이올린을 켠다.\n곡이 끝나면 다음 곡의 값을 묻는다.",
		Options = {
			{ Text = "주화를 놓고 끝까지 듣는다", Need = { Coin = 30 }, Effects = { { "Coin", -30 }, { "Train", 2 } } },
			{ Text = "한 곡만 듣고 일어선다", Effects = { { "Heal", 0.1 } } },
		},
	},
	{
		Id = "SinkingShrine",
		Name = "가라앉은 사당",
		Text = "물이 무릎까지 찬 방 한가운데에 사당이 잠겨 있다.\n제단 위의 물건은 아직 젖지 않았다.",
		Options = {
			{ Text = "손을 넣어 꺼낸다", Effects = { { "Hurt", 0.2 }, { "Relic", 1 } } },
			{ Text = "물을 떠 마신다", Effects = { { "Heal", 0.2 } } },
			{ Text = "바닥의 동전만 줍는다", Effects = { { "Coin", 35 } } },
		},
	},
	{
		Id = "TwoDoors",
		Name = "두 개의 문",
		Text = "똑같이 생긴 문이 둘 있다.\n한쪽에서는 따뜻한 바람이, 다른 쪽에서는 쇠 냄새가 난다. 어느 쪽인지는 자꾸 바뀐다.",
		Options = {
			{ Text = "아무 문이나 연다", Effects = { { "Flip", { "Relic", 1 }, { "Hurt", 0.25 } } } },
			{ Text = "문을 두고 벽을 따라 돈다", Effects = { { "Coin", 15 } } },
		},
	},
	{
		Id = "WallFace",
		Name = "벽 속의 얼굴",
		Text = "벽돌 사이에 얼굴이 끼어 있다.\n눈을 뜨더니, 잊고 싶은 것이 있으면 대신 맡아 주겠다고 한다.",
		Options = {
			{ Text = "기억 하나를 맡긴다", Need = { Card = 1 }, Effects = { { "LoseCard" }, { "Card", "Rare" } } },
			{ Text = "입을 막고 지나간다", Effects = { { "Coin", 20 } } },
		},
	},
	{
		Id = "GaleHunter",
		Name = "길 잃은 바람 사냥꾼",
		Text = "늪에서 온 사냥꾼이 부러진 창을 붕대로 감고 있다.\n위층에서 쫓던 짐승을 놓쳤다며 같이 가겠느냐고 묻는다.",
		Options = {
			{ Text = "함께 쫓는다", Effects = { { "Elite" } } },
			{ Text = "붕대를 나눠 쓴다", Effects = { { "Heal", 0.15 } } },
		},
	},
	{
		Id = "WeighingHand",
		Name = "저울을 든 손",
		Text = "천장에서 내려온 커다란 손이 저울을 들고 있다.\n한쪽 접시는 비어 있고, 다른 쪽에는 낡은 유물이 놓여 있다.",
		Options = {
			{ Text = "주화를 올린다", Need = { Coin = 70 }, Effects = { { "Coin", -70 }, { "Relic", 1 } } },
			{ Text = "피를 올린다", Effects = { { "Hurt", 0.3 }, { "Relic", 1 } } },
			{ Text = "유물을 올린다", Need = { Relic = 1 }, Effects = { { "LoseRelic" }, { "Coin", 110 } } },
		},
	},
	{
		Id = "FrozenKitchen",
		Name = "얼어붙은 부엌",
		Text = "솥이 끓던 모습 그대로 얼어 있다.\n부뚜막에는 아직 불씨가 하나 남아 있다.",
		Options = {
			{ Text = "솥을 녹여 나눠 먹는다", Effects = { { "Heal", 0.3 } } },
			{ Text = "불씨로 날을 달군다", Effects = { { "Train", 1 } } },
		},
	},
	{
		Id = "DiceKeeper",
		Name = "주사위 지기",
		Text = "카지노 조끼를 입은 슬라임이 주사위 컵을 내민다.\n말은 못 하지만 규칙은 벽에 적혀 있다.",
		Options = {
			{ Text = "크게 건다", Need = { Coin = 50 }, Effects = { { "Flip", { "Coin", 80 }, { "Coin", -50 } } } },
			{ Text = "작게 건다", Need = { Coin = 20 }, Effects = { { "Flip", { "Coin", 30 }, { "Coin", -20 } } } },
			{ Text = "컵을 빼앗는다", Effects = { { "Elite" } } },
		},
	},
	{
		Id = "OldTrainingHall",
		Name = "텅 빈 수련장",
		Text = "바닥에 발자국이 수백 겹 패어 있다.\n마지막 발자국은 벽을 뚫고 나갔다.",
		Options = {
			{ Text = "지칠 때까지 따라 밟는다", Effects = { { "Hurt", 0.15 }, { "Train", 2 } } },
			{ Text = "벽 너머를 살핀다", Effects = { { "Card", "Common" } } },
		},
	},
	{
		Id = "SixChairs",
		Name = "여섯 의자",
		Text = "둥근 탁자에 의자가 여섯. 다섯은 먼지가 쌓였고 하나는 따뜻하다.\n누군가 방금까지 앉아 있었다.",
		Options = {
			{ Text = "따뜻한 의자에 앉는다", Effects = { { "Card", "Rare" } } },
			{ Text = "먼지 쌓인 의자에 기도한다", Effects = { { "Heal", 0.2 }, { "Coin", 10 } } },
		},
	},
	{
		Id = "BlackPuddle",
		Name = "검은 웅덩이",
		Text = "바닥에 고인 것이 심연에서 샌 물인지 그림자인지 알 수 없다.\n들여다보면 웅덩이 쪽에서도 들여다본다.",
		Options = {
			{ Text = "손을 담근다", Effects = { { "Hurt", 0.35 }, { "Relic", 2 } } },
			{ Text = "돌을 던져 넣는다", Effects = { { "Flip", { "Coin", 60 }, { "Elite" } } } },
			{ Text = "물러선다", Effects = {} },
		},
	},
	{
		Id = "SleepingGuard",
		Name = "잠든 문지기",
		Text = "문지기가 창에 기대 자고 있다.\n허리춤의 열쇠 꾸러미가 숨소리에 맞춰 흔들린다.",
		Options = {
			{ Text = "열쇠를 푼다", Effects = { { "Flip", { "Card", "Rare" }, { "Elite" } } } },
			{ Text = "옆에 앉아 같이 잔다", Effects = { { "Heal", 0.25 } } },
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

local function one(effect: Effect): string
	local kind, value = effect[1], effect[2]
	if kind == "Coin" then
		return string.format("주화 %s%d", if value >= 0 then "+" else "−", math.abs(value))
	elseif kind == "Heal" then
		return string.format("모두 체력 %d%% 회복", value * 100)
	elseif kind == "Hurt" then
		return string.format("모두 체력 %d%% 잃음", value * 100)
	elseif kind == "Card" then
		return GRADES[value] .. " 카드 하나"
	elseif kind == "Relic" then
		return if value >= 2 then "보스 유물 하나" else "유물 하나"
	elseif kind == "Train" then
		return string.format("무작위 카드 %d장 +1레벨", value)
	elseif kind == "LoseCard" then
		return "무작위 카드 한 장을 잃음"
	elseif kind == "LoseRelic" then
		return "무작위 유물 하나를 잃음"
	elseif kind == "Elite" then
		return "정예와 전투"
	elseif kind == "Flip" then
		return string.format("반반: %s / %s", one(value), one(effect[3]))
	end
	error("모르는 결과: " .. tostring(kind))
end

-- 고르는 줄에 붙는 결과 글
function TowerEvents.Describe(option: Option): string
	if #option.Effects == 0 then
		return "아무 일 없음"
	end
	local parts = {}
	for _, effect in option.Effects do
		table.insert(parts, one(effect))
	end
	return table.concat(parts, " · ")
end

return TowerEvents
