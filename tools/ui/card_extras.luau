--[[
	card_extras — 카드 덧붙이 점검 장면(2026-12-21 사용자 아이디어 2·5·6·11·12): 레벨 올림 '옛→새' 카드, 풀이 쪽지, 뒷면.
	돌리기: lune run tools/ui/card_extras.luau → python tools/ui/gui_shot.py card_extras
]]
local roblox = require("@lune/roblox")
local Env = require("./gui_env")
local load, shared = Env.Load, Env.Shared
local Cards = load(shared.AbilityCardDefinitions)
load(shared.AbilityCards).Register()
local InkUi = load(Env.Client.InkUi)

local gui = roblox.Instance.new("ScreenGui")
local canvas = InkUi.Canvas(gui)
local star = Cards.Get("Attuner_E_BurnStar")
local max = Cards.MaxLevelFor(star)
-- 1 → 2레벨로 올리는 카드(바뀌는 값만 '옛→새')
local view = { Id = star.Id, Name = star.Name, Grade = star.Grade, ClassId = star.ClassId, Tags = star.Tags, Art = star.Art, Level = 1, MaxLevel = max, Description = Cards.Describe(star, 2, 1), Footer = "호환 불가: 지키기 위한 별" }
local paper = InkUi.Card(canvas, view, 20, 20, 250, { Owner = "조율자", Gain = 1 })
InkUi.CardTip(canvas, view, 290, 20)
-- 같은 카드의 뒷면
local holder = InkUi.Card(canvas, view, 560, 20, 250, { Owner = "조율자", Gain = 1 })
InkUi.CardBack(holder, view, 250, math.floor(250 * 830 / 512))
assert(paper)
Env.Shot(gui, "card_extras")
