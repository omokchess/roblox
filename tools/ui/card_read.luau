--[[
	card_read — 모든 카드(최대 레벨 설명)의 본문 글자 크기를 잰다. 돌리기(루트에서): lune run tools/ui/card_read.luau
	하한 = max(11, 12 × 폭/250). 전(옛 Fit, 최소 8)·후(InkUi.CardLayout) 하한 미만 카드 수와 목록을 낸다.
]]
local roblox = require("@lune/roblox")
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
				Footer = if #names > 0 then "함께 들 수 없음: " .. table.concat(names, ", ") else nil,
			})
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
