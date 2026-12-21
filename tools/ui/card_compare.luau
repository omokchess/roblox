--[[
	card_compare — 가장 긴 카드 몇 장을 한 장에 모은 장면(tools/ui/shots/compare_<태그>.json). 돌리기: lune run tools/ui/card_compare.luau 태그
	옛 InkUi(CardLayout 없음)면 꼬리말을 본문 끝에 붙여 옛 모양으로 뜬다. 그 뒤 python tools/ui/gui_shot.py compare_
]]
local roblox = require("@lune/roblox")
local process = require("@lune/process")
local Env = require("./gui_env")
local load, shared = Env.Load, Env.Shared
local Cards = load(shared.AbilityCardDefinitions)
load(shared.AbilityCards).Register()
local InkUi = load(Env.Client.InkUi)
local tag = process.args[1] or "after"

local gui = roblox.Instance.new("ScreenGui")
local canvas = InkUi.Canvas(gui)
local WANT = { { "철벽", 187 }, { "양날의 검", 187 }, { "태우기 위한 별", 187 }, { "피로 물든 화원", 187 }, { "철벽", 250 } }
local x = 10
for _, want in WANT do
	local found
	for _, classId in { "Duelist", "Attuner", "Florist" } do
		for _, grade in { "Essential", "Rare", "Common" } do
			for _, card in Cards.GetPool(classId, grade) do
				if card.Name == want[1] then found = card end
			end
		end
	end
	assert(found, want[1])
	local max = Cards.MaxLevelFor(found)
	local view = { Id = found.Id, Name = found.Name, Grade = found.Grade, Tags = found.Tags, Art = found.Art, Level = max, MaxLevel = max, Description = Cards.Describe(found, max) }
	local names = {}
	for _, id in found.Excludes or {} do
		local other = Cards.Get(id)
		table.insert(names, if other then other.Name else id)
	end
	if #names > 0 then
		local footer = "함께 들 수 없음: " .. table.concat(names, ", ")
		if InkUi.CardLayout then view.Footer = footer else view.Description ..= "\n" .. footer end
	end
	InkUi.Card(canvas, view, x, 20, want[2], { Owner = found.ClassId or "", Gain = 0 })
	x += want[2] + 14
end
Env.Shot(gui, "compare_" .. tag)
