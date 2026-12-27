--!strict
--[[
	TrialUi — 조작법 판과 트라이얼(조작 연습). 2026-12-27.
	사용자: "조작법 설명을 몰아서 볼 수 있도록 띄워두고, 그걸 하나씩 할 수 있도록 하는 트라이얼 시스템을 구축하자."

	필드의 [트라이얼] 단추 → 서버가 연습 전투를 연다(BattleService "Trial"). 조작법 전부가 위쪽에 떠 있고, 하나씩 해 보면 표시된다.
	보통 전투에서도 오른쪽 [조작법] 단추로 같은 판을 펴 볼 수 있다(표시 없이 보기만).
	판은 유닛 머리보다 위(화면 위 34% 안)에만 둔다 — 전장 칸을 가리지 않는다. 끝낸 기록은 접속해 있는 동안만 남는다.

	BattleClient 가 명령을 보낼 때 Sent(과제 Id), 스냅샷이 오면 Seen(snapshot) — 서버가 거절(Notice)하지 않았으면 끝낸 것으로 친다.
]]

local Players = game:GetService("Players")

local BattleStore = require(script.Parent.BattleStore)
local InkUi = require(script.Parent.InkUi)

local make, text, button = InkUi.Make, InkUi.Text, InkUi.Button
local BLACK, BOLD, MEDIUM = Enum.Font.GothamBlack, Enum.Font.GothamBold, Enum.Font.GothamMedium

-- Keep = 바로 앞 과제에서 한 것을 이어 쓰므로 다시 채우지 않는다
local GROUPS: { { Name: string, Steps: { { Id: string, Name: string, Text: string, Keep: boolean? } } } } = {
	{
		Name = "이동",
		Steps = {
			{ Id = "Drag", Name = "끌어서 옮기기", Text = "유닛을 누른 채 다른 칸으로 끌기" },
			{ Id = "Click", Name = "눌러서 옮기기", Text = "유닛을 누르고, 옮길 칸 누르기" },
			{ Id = "Key", Name = "키로 옮기기", Text = "유닛을 누르고 W A S D" },
			{ Id = "Undo", Name = "이동 무르기", Text = "옮긴 뒤 Z 또는 [이동 무르기]", Keep = true },
			{ Id = "Push", Name = "밀기", Text = "아군 칸으로 옮긴 뒤, 이동시킬 유닛을 고르고 초록 칸 또는 W A S D" },
		},
	},
	{
		Name = "카드",
		Steps = {
			{ Id = "Play", Name = "카드 쓰기", Text = "카드를 누르거나 숫자키" },
			{ Id = "Return", Name = "카드 되돌리기", Text = "쓴 뒤 Backspace 또는 [되돌리기]", Keep = true },
			{ Id = "Merge", Name = "카드 합치기", Text = "스킬 · 등급이 같은 카드 옆으로 끌기" },
			{ Id = "Keep", Name = "카드 고정", Text = "카드 아래 [고정] 누르기" },
			{ Id = "Reroll", Name = "리롤", Text = "[종류 리롤] 또는 [등급 리롤]" },
			{ Id = "Trade", Name = "발걸음을 리롤로", Text = "[2걸음 → 리롤 1]" },
		},
	},
	{
		Name = "전투",
		Steps = {
			{ Id = "Info", Name = "유닛 정보", Text = "카드에 마우스 올리기" },
			{ Id = "Homing", Name = "유도", Text = "[유도]를 누르고 적 누르기" },
			{ Id = "Guard", Name = "가드 · 호흡", Text = "유닛 이름 옆 [가드] 또는 [호흡]" },
			{ Id = "Dodge", Name = "피하기", Text = "붉은 칸을 모두 비우고 [턴 시작]" },
		},
	},
}
local STEPS = {}
for group, entry in GROUPS do
	for _, step in entry.Steps do
		table.insert(STEPS, { Id = step.Id, Keep = step.Keep, Cards = group > 1 })
	end
end

local W, PAD, COLUMN = 1050, 12, 343
local NAME = 122 -- 이름 칸 너비(그 오른쪽이 설명)
local TOP = 10 -- 판의 위쪽(720 기준). 아래 끝은 trial_test 가 잰다
local NEXT_DELAY = 1 -- 끝낸 결과를 본 뒤 다시 채운다

local TrialUi = {}
TrialUi.__index = TrialUi
TrialUi.STEPS = STEPS

function TrialUi.new(remotes: any)
	local self = setmetatable({}, TrialUi)
	self.Remotes = remotes
	self.done = {} :: { [string]: boolean }
	self.at = 1 -- 지금 과제(STEPS 번호)
	self.sent = nil :: string? -- 답을 기다리는 과제
	self.trial = false -- 트라이얼 중인가
	self.fight = false -- 전투 중인가
	self.open = false
	self.serial = 0

	local gui = make("ScreenGui", { Name = "TrialGui", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = 5, ZIndexBehavior = Enum.ZIndexBehavior.Sibling }, Players.LocalPlayer:WaitForChild("PlayerGui"))
	self.Gui = gui
	self.page = make("Frame", { Name = "Page", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1 }, InkUi.Canvas(gui))
	-- 필드: 탑 단추 옆
	self.enter = button(gui, "트라이얼", 300, 60, 120, 32, function()
		self.Remotes.BattleAction:FireServer({ Kind = "Trial" })
	end, { Name = "TrialEnter", TextSize = 14, Visible = false })
	-- 전투: 판 층 단추(기믹·공격 범위) 위
	self.toggle = button(gui, "조작법", 0, 0, 150, 30, function()
		self.open = not self.open
		self:_render()
	end, { Name = "TrialToggle", AnchorPoint = Vector2.new(1, 1), Position = UDim2.new(1, -12, 0.65, -88), TextSize = 14, Visible = false })
	BattleStore.Subscribe(function(state)
		self.enter.Visible = state ~= nil and state.InBattle ~= true
	end)
	return self
end

function TrialUi:Sent(step: string?)
	self.sent = if self.trial then step else nil
end

-- 카드에 마우스를 올렸다. 늘 하는 일이라 그 과제 차례일 때만 센다
function TrialUi:Hovered()
	if self.trial and STEPS[self.at].Id == "Info" then
		self:_finish("Info")
	end
end

function TrialUi:Seen(snapshot: any?)
	local fight, trial = snapshot ~= nil, snapshot ~= nil and snapshot.Trial == true
	if fight ~= self.fight or trial ~= self.trial then
		self.fight, self.trial, self.sent = fight, trial, nil
		self.open = trial
		self.serial += 1
		self:_render()
		return
	end
	local step = self.sent
	self.sent = nil
	if not step or snapshot.Notice then
		return
	end
	if step == "Merge" then
		-- 자리만 옮긴 것은 합치기가 아니다
		local merged = false
		for _, card in snapshot.Party.Cards.Hand do
			merged = merged or card.From ~= nil
		end
		if not merged then
			return
		end
	end
	self:_finish(step)
end

function TrialUi:_finish(id: string)
	local current = STEPS[self.at].Id == id
	if self.done[id] and not current then
		return
	end
	self.done[id] = true
	if current then
		for k = 1, #STEPS do
			local index = (self.at + k - 1) % #STEPS + 1
			if not self.done[STEPS[index].Id] then
				self:_goto(index, NEXT_DELAY)
				return
			end
		end
	end
	self:_render()
end

-- 과제 하나로 간다. 그 과제를 바로 할 수 있게 서버가 발걸음(카드 과제면 패도)을 다시 채운다
function TrialUi:_goto(index: number, delay: number)
	self.at = index
	self.serial += 1
	self:_render()
	local step, serial = STEPS[index], self.serial
	if step.Keep and delay > 0 then
		return
	end
	task.delay(delay, function()
		if self.trial and self.serial == serial then
			self.Remotes.BattleAction:FireServer({ Kind = "Trial", Cards = step.Cards })
		end
	end)
end

function TrialUi:_render()
	self.toggle.Visible = self.fight
	self.page:ClearAllChildren()
	if not self.fight or not self.open then
		return
	end
	-- 높이는 글 줄 수를 재서 정한다
	local index, tallest = 0, 0
	local rows = {}
	for column, group in GROUPS do
		local y = 56
		for _, step in group.Steps do
			index += 1
			local about, lines = InkUi.Wrap(step.Text, COLUMN - NAME - 36, 12, MEDIUM)
			local h = 8 + lines * 15
			table.insert(rows, { Step = step, Index = index, X = PAD + (column - 1) * COLUMN, Y = y, H = h, Text = about })
			y += h + 1
		end
		tallest = math.max(tallest, y)
	end
	local board = make("Frame", { Name = "TrialBoard", Position = UDim2.fromOffset((1280 - W) / 2, TOP), Size = UDim2.fromOffset(W, tallest + 5), BackgroundColor3 = InkUi.INK, BackgroundTransparency = 0.1, Active = true }, self.page)
	make("UIStroke", { Color = InkUi.BONE, Transparency = 0.6, Thickness = 1.5 }, board)
	local count = 0
	for _, step in STEPS do
		count += if self.done[step.Id] then 1 else 0
	end
	text(board, if self.trial then "트라이얼" else "조작법", PAD, 5, 110, 28, { Font = BLACK, TextSize = 20, TextColor3 = InkUi.BONE })
	if self.trial then
		text(board, string.format("%d / %d", count, #STEPS), 116, 5, 80, 28, { Font = BOLD, TextSize = 15, TextColor3 = if count == #STEPS then InkUi.GOLD else InkUi.BODY })
		text(board, if count == #STEPS then "모두 해 봄. [전투 나가기]로 돌아감" else "줄을 누르면 그 연습부터 함", 186, 5, 300, 28, { TextSize = 13, TextColor3 = InkUi.MUTED })
		button(board, "처음부터", W - 186, 6, 84, 24, function()
			table.clear(self.done)
			self:_goto(1, 0)
		end, { Name = "TrialReset", TextSize = 13 })
	end
	button(board, "접기", W - 94, 6, 82, 24, function()
		self.open = false
		self:_render()
	end, { Name = "TrialClose", TextSize = 13 })
	for column, group in GROUPS do
		text(board, group.Name, PAD + (column - 1) * COLUMN + 8, 34, 100, 20, { Font = BLACK, TextSize = 14, TextColor3 = InkUi.GOLD })
	end
	for _, row in rows do
		local done, now = self.trial and self.done[row.Step.Id] == true, self.trial and row.Index == self.at
		local line = make("TextButton", { Name = "Trial_" .. row.Step.Id, Position = UDim2.fromOffset(row.X, row.Y), Size = UDim2.fromOffset(COLUMN - 8, row.H), BackgroundColor3 = InkUi.LIT, BackgroundTransparency = if now then 0 else 1, Text = "", AutoButtonColor = false, Active = self.trial }, board)
		if now then
			InkUi.Line(line, 0, 0, 3, row.H, InkUi.RED, 0)
		end
		local box = make("Frame", { Position = UDim2.fromOffset(11, 7), Size = UDim2.fromOffset(8, 8), Rotation = 45, BackgroundColor3 = InkUi.GOLD, BackgroundTransparency = if done then 0 else 1, Visible = self.trial }, line)
		make("UIStroke", { Color = if done then InkUi.GOLD else InkUi.MUTED, Thickness = 1.5 }, box)
		local x = if self.trial then 28 else 8
		text(line, row.Step.Name, x, 2, NAME, 19, { Font = BOLD, TextSize = 13, TextColor3 = if done and not now then InkUi.MUTED else InkUi.BONE })
		text(line, row.Text, x + NAME, 5, COLUMN - NAME - 36, row.H - 8, { TextSize = 12, TextColor3 = if done and not now then InkUi.MUTED else InkUi.BODY, TextYAlignment = Enum.TextYAlignment.Top })
		if self.trial then
			line.Activated:Connect(function()
				self:_goto(row.Index, 0)
			end)
		end
	end
end

return TrialUi
