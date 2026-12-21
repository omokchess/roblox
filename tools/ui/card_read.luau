--[[
	card_read — 모든 카드(최대 레벨 설명)의 본문 글자 크기를 잰다. 돌리기(루트에서): lune run tools/ui/card_read.luau
	하한 = max(11, 12 × 폭/250). 전(옛 Fit, 최소 8)·후(InkUi.CardLayout) 하한 미만 카드 수와 목록을 낸다.

	--check (2026-12-21 사용자 아이디어 1·8 — 검사로 막는다): 아래 중 하나라도 있으면 실패(끝 코드 1)
	  · 칸을 넘치는 카드: 폭 187·212 는 모든 카드, 폭 153 은 필수가 아닌 카드(다섯 장 보상엔 필수가 안 나온다)
	  · 항목 양식이 아닌 줄(모든 줄은 "- " 또는 "  - "), 서술어 증감(늘어남·증가함·감소함·줄어듦), 글 안 "함께 들 수 없음"
	  · 조건 틀(회사/카드문구_양식.md B) 밖의 옛 조건 말(쓰면·처치하면·맞으면·이상이면 …)
]]
local roblox = require("@lune/roblox")
local process = require("@lune/process")
local Enum = roblox.Enum
local Env = require("./gui_env")
local load, shared = Env.Load, Env.Shared
local Cards = load(shared.AbilityCardDefinitions)
load(shared.AbilityCards).Register()
local InkUi, CardView = load(Env.Client.InkUi), load(Env.Client.CardView)
local Characters = load(shared.CharacterDefinitions)

local all = {}
for _, class in Characters.All() do
	for _, grade in { "Essential", "Rare", "Common" } do
		for _, card in Cards.GetPool(class.Id, grade) do
			local names = {}
			for _, id in card.Excludes or {} do
				local other = Cards.Get(id)
				table.insert(names, if other then other.Name else id)
			end
			table.insert(all, {
				Id = card.Id, Name = card.Name, Grade = card.Grade, Class = class.Id,
				Description = Cards.Describe(card, Cards.MaxLevelFor(card)),
				Footer = if #names > 0 then "호환 불가: " .. table.concat(names, ", ") else nil,
			})
		end
	end
end

local check = table.find(process.args, "--check") ~= nil
local fails = {}

-- 양식·조건 틀(사다리 값을 넣기 전 원문으로 본다)
local OLD_WORDS = { "늘어남", "증가함", "감소함", "줄어듦", "함께 들 수 없음" }
local OLD_CONDITIONS = { "쓰면", "처치하면", "잡으면", "맞으면", "공격받으면", "적중하면", "맞히면", "이상이면", "이하이면", "전투가 시작되면", "턴이 끝날 때", "턴이 끝나면", "치명타가 나면", "패링하면", "회피하면", "가진 대상에게" }
for _, card in all do
	for _, line in (Cards.Get(card.Id) :: any).Description:split("\n") do
		if not (line:match("^%- ") or line:match("^  %- ")) then
			table.insert(fails, string.format("양식: %s(%s) — 항목이 아닌 줄 '%s'", card.Name, card.Class, line))
		end
		for _, word in OLD_WORDS do
			if line:find(word, 1, true) then
				table.insert(fails, string.format("양식: %s(%s) — '%s'", card.Name, card.Class, word))
			end
		end
		for _, word in OLD_CONDITIONS do
			if line:find(word, 1, true) then
				table.insert(fails, string.format("조건 틀: %s(%s) — '%s'", card.Name, card.Class, word))
			end
		end
	end
end

local bad = 0
for _, w in { 153, 187, 212, 250 } do
	local k = w / 250
	local floor = math.max(11, 12 * k)
	local before, after, unfit = 0, 0, {}
	local worstB, worstA = 99, 99
	for _, card in all do
		local old = (card.Description .. (if card.Footer then "\n" .. card.Footer else "")):gsub("`", "")
		local oldSize = select(2, InkUi.Fit(CardView.BreakSentences(old), (if card.Grade == "Essential" then 0.73 else 0.8) * w, 0.425 * math.floor(w * 830 / 512), math.max(13, math.floor(18 * k)), 8, Enum.Font.GothamMedium))
		if oldSize < floor - 0.01 then before += 1 end
		local layout = InkUi.CardLayout(card, w)
		if not layout.Fits and (w ~= 153 or card.Grade ~= "Essential") and w <= 212 then
			table.insert(fails, string.format("길이: %s(%s) 폭 %d 에서 칸을 넘침", card.Name, card.Class, w))
		end
		if layout.Size < floor - 0.01 then
			after += 1
			table.insert(unfit, string.format("%s(%s) %.1f 칸 안=%s", card.Name, card.Class, layout.Size, tostring(layout.Fits)))
		end
		worstB, worstA = math.min(worstB, oldSize / k), math.min(worstA, layout.Size / k)
	end
	print(string.format("폭 %d: 카드 %d장, 하한 %.1f 미만 전 %d → 후 %d (최소 글자 250환산 전 %.1f 후 %.1f)", w, #all, floor, before, after, worstB, worstA))
	for _, line in unfit do print("   ", line) end
	bad += after
end
print("후 미달 합계", bad)
if check then
	for _, line in fails do
		print("실패", line)
	end
	print(string.format("card_read --check: 실패 %d", #fails))
	if #fails > 0 then
		process.exit(1)
	end
end
