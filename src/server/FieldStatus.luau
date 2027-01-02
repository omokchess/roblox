--!strict
--[[
	FieldStatus — 필드 화면(FieldHud)이 보는 사람마다의 값을 플레이어 속성으로 알린다. 2027-01-02.
	  Gold = 지금 칸의 골드   Seen = 걸어 본 땅(Explored)
	1초마다 저장본을 그대로 비춘다 — 골드를 바꾸는 쪽은 저장본만 고치면 된다.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Explored = require(ReplicatedStorage.Shared.Explored)
local PlayerProfile = require(ReplicatedStorage.Shared.PlayerProfile)
local SkyArena = require(ReplicatedStorage.Shared.SkyArena)

local RADIUS = 4 -- 걸으면 둘레 몇 칸(한 칸 100)이 드러나나
local DEEP = -900 -- 이보다 깊은 곳(수렁 · 심연)은 땅 위 지도에 남기지 않는다

local FieldStatus = {}

function FieldStatus.Start(profileOf: (Player) -> PlayerProfile.Profile?, save: (Player) -> ())
	while true do
		for _, player in Players:GetPlayers() do
			local profile = profileOf(player)
			if not profile then
				continue
			end
			local slot = PlayerProfile.ActiveSlot(profile)
			local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
			if root and root:IsA("BasePart") and root.Position.Y > DEEP and root.Position.Y < SkyArena.ZONE_Y - 100 then
				local ix, iz = Explored.Cell(root.Position.X, root.Position.Z)
				local seen = Explored.Mark(slot.Seen, ix, iz, RADIUS)
				if seen ~= slot.Seen then
					slot.Seen = seen
					save(player)
				end
			end
			player:SetAttribute("Gold", slot.Gold)
			player:SetAttribute("Seen", slot.Seen)
		end
		task.wait(1)
	end
end

return FieldStatus
