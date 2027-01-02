--!strict
--[[
	FormationUi — 필드 편성 창(L). 들판에서 데려갈 유닛을 정한다(자리는 첫 턴에). 2027-01-02.
	직업 표는 탑 편성과 같은 것(PartyPicker). 직업 칸에는 필드에서 이어지는 체력이 보인다.
	"이대로 정하기"를 눌러야 저장된다(BattleAction SetParty). 그냥 닫으면 그대로.
	쓰러진 유닛이 있는 동안은 최소 인원 제한이 없다.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local PartyDefinitions = require(ReplicatedStorage.Shared.PartyDefinitions)

local BattleStore = require(script.Parent.BattleStore)
local InkUi = require(script.Parent.InkUi)
local PartyPicker = require(script.Parent.PartyPicker)
local UnitInfo = require(script.Parent.UnitInfo)

local make, text, button = InkUi.Make, InkUi.Text, InkUi.Button
local X, W, TOP_Y = 230, 820, 90
local BLACK = Enum.Font.GothamBlack

local FormationUi = { Gui = nil :: any }
local ui: any = { units = {} }
local state: any = nil
local back: any, canvas: any, page: any = nil, nil, nil

local function render()
	if page then
		page:Destroy()
		page = nil
	end
	if not back.Visible then
		return
	end
	page = make("Frame", { Name = "Page", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1 }, canvas)
	if ui.info then
		UnitInfo.Render(page, ui.info, X, TOP_Y, W, 572, { { "돌아가기", function()
			ui.info = nil
			render()
		end } })
		return
	end
	local unlocked, health, hurt = {}, {} :: { [string]: { number } }, false
	for _, class in state.Classes do
		if class.Open then
			table.insert(unlocked, class.Id)
		end
		health[class.Id] = { class.Health, class.MaxHealth }
		hurt = hurt or class.Health <= 0
	end
	text(page, "편성", X, TOP_Y, 70, 30, { Font = BLACK, TextSize = 24, TextColor3 = InkUi.BONE })
	button(page, "닫기", X + W - 104, TOP_Y, 104, 32, function()
		FormationUi.SetOpen(false)
	end, { Name = "Close", TextSize = 14 })
	PartyPicker.Render(ui, page, {
		X = X,
		Top = TOP_Y,
		W = W,
		Unlocked = unlocked,
		Redraw = render,
		Note = function(classId: string): (string, Color3?)
			local hp = health[classId]
			return if hp[1] <= 0 then "쓰러짐" else string.format("%d / %d", math.ceil(hp[1]), hp[2]), if hp[1] < hp[2] * 0.3 then InkUi.RED else nil
		end,
		Side = function(x: number, y: number, w: number)
			local ok, why = PartyDefinitions.Validate(ui.units, false, hurt)
			if ok then
				ok, why = false, "싸울 수 있는 유닛이 없습니다."
				for _, unit in ui.units do
					if health[unit.ClassId][1] > 0 then
						ok, why = true, nil
					end
				end
			end
			button(page, "이대로 정하기", x, y + 24, w, 88, if ok then function()
				BattleStore.Send({ Kind = "SetParty", Units = ui.units })
				FormationUi.SetOpen(false)
			end else nil, { Name = "Apply", Font = BLACK, TextSize = 24, TextColor3 = if ok then InkUi.RED else InkUi.MUTED })
			local note = why or (if hurt then "쓰러진 유닛이 있어 인원이 모자라도 됩니다." else "")
			text(page, note, x, y + 124, w, 90, { TextSize = 14, TextColor3 = if ok then InkUi.MUTED else InkUi.RED, TextWrapped = true, TextYAlignment = Enum.TextYAlignment.Top })
		end,
	})
end

function FormationUi.SetOpen(open: boolean)
	if open and (not state or state.InBattle) then
		return
	end
	ui.menu, ui.info = nil, nil
	if open then
		PartyPicker.Take(ui, state.Party)
	end
	back.Visible = open
	render()
end

function FormationUi.IsOpen(): boolean
	return back.Visible
end

function FormationUi.Toggle()
	FormationUi.SetOpen(not back.Visible)
end

function FormationUi.Start()
	local gui = make("ScreenGui", { Name = "FormationGui", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = 31, ZIndexBehavior = Enum.ZIndexBehavior.Sibling }, Players.LocalPlayer:WaitForChild("PlayerGui"))
	FormationUi.Gui = gui
	-- 단추라서 뒤로 눌리지 않고, Modal 이라 1인칭 마우스 잠금도 풀린다(TowerUi 와 같다)
	back = make("TextButton", { Name = "Back", Size = UDim2.fromScale(1, 1), BackgroundColor3 = InkUi.INK, Text = "", AutoButtonColor = false, Modal = true, Visible = false }, gui)
	canvas = InkUi.Canvas(back)
	BattleStore.Subscribe(function(new)
		state = new
		if back.Visible then
			if not new or new.InBattle then
				FormationUi.SetOpen(false)
			else
				render()
			end
		end
	end)
end

return FormationUi
