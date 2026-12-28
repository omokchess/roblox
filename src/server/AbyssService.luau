--!strict
--[[
	AbyssService — 뒤집힌 대륙(Surface.심연, 메시 8만)을 깊이 내려간 사람에게만 보낸다(2026-12-29).
	전에는 접속하는 모두에게 통째로 갔다. 틀마다 ModelStreamingMode = PersistentPerPlayer(tools/far_land.py 놓기).
	수렁으로 떨어지는 동안 보내기 시작하므로 관측실 창에 닿을 즈음엔 다 와 있다. 올라오면 거둔다.
]]

local Players = game:GetService("Players")

local DEEP = -700 -- 떨어지는 굴 중턱. 창이 있는 관측실은 -2288

local AbyssService = {}

function AbyssService.Start()
	local surface = workspace:WaitForChild("Surface")
	local abyss = surface:WaitForChild("심연", 60)
	if not abyss then
		return
	end
	local has: { [Player]: boolean } = {}
	Players.PlayerRemoving:Connect(function(player)
		has[player] = nil
	end)
	while true do
		for _, player in Players:GetPlayers() do
			local root = player.Character and player.Character.PrimaryPart
			if root then
				local deep = root.Position.Y < DEEP
				if deep ~= (has[player] == true) then
					has[player] = deep or nil
					for _, m in abyss:GetChildren() do
						if m:IsA("Model") then
							if deep then
								m:AddPersistentPlayer(player)
							else
								m:RemovePersistentPlayer(player)
							end
						end
					end
				end
			end
		end
		task.wait(0.5)
	end
end

return AbyssService
