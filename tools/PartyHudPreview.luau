--!nocheck
-- PartyHudPreview.luau — 편집 모드에서 파티 전투 아래 판(PartyHud)을 가짜 스냅샷으로 띄워 본다. (2026-10-02)
-- 끄기: game.StarterGui.BossInfoPreview:Destroy()  보고: /bossinfo
local HS = game:GetService("HttpService")
local ok, err = pcall(function()
	local old = game.StarterGui:FindFirstChild("BossInfoPreview")
	if old then
		old:Destroy()
	end
	local gui = Instance.new("ScreenGui")
	gui.Name = "BossInfoPreview"
	gui.IgnoreGuiInset = true
	gui.ResetOnSpawn = false
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling -- 전투 화면(TowerBattleGui)과 같게
	gui.Parent = game.StarterGui
	-- 편집 모드 require 는 한 번 읽은 모듈을 붙잡아 둔다(StudioSync 로 고친 글이 안 보임) → 소스를 새로 읽어 쓴다
	local cache = {}
	local function fresh(mod)
		if cache[mod] then
			return cache[mod]
		end
		local f = assert(loadstring(mod.Source, mod:GetFullName()))
		setfenv(f, setmetatable({
			script = mod,
			require = function(m)
				if typeof(m) == "Instance" and m:IsA("ModuleScript") then
					return fresh(m)
				end
				return require(m)
			end,
		}, { __index = getfenv(0) }))
		cache[mod] = f()
		return cache[mod]
	end
	local Client = game.StarterPlayer.StarterPlayerScripts.Client
	local Shared = game:GetService("ReplicatedStorage").Shared
	local GridBattle = fresh(Shared.GridBattle)
	local PartyHud = fresh(Client.PartyHud)
	local function member(classId, x, y)
		return { ClassId = classId, X = x, Y = y, Cards = {}, Name = fresh(Shared.CharacterDefinitions).Get(classId).Name, Health = 600, Power = 14, Stamina = 200 }
	end
	local state = GridBattle.NewParty(1, { member("WallPilgrim", 6, 2), member("Musician", 5, 2), member("AzureBlade", 4, 2) }, { Name = "미리보기", Enemies = { "Slime", "Slime", "Slime" }, HealthScale = 4, PowerScale = 0.4 })
	local snap = GridBattle.Snapshot(state)
	snap.PartyMode, snap.Threats, snap.Preview = true, {}, {}
	local none = function() end
	local hud = PartyHud.new(gui, { Select = none, Choose = none, Homing = none, Begin = none, Hover = none, TipSkill = none, TipEffect = none, HomingPick = none })
	hud:SetActive(true)
	local id = snap.Party.Members[2].Id
	snap.Units[id].Chosen = snap.Party.Members[2].Skills[2].Id
	hud:Update(snap, { Selected = id, Busy = false, Miss = {}, Effects = {} })
	return #gui:GetDescendants()
end)
HS:PostAsync("http://127.0.0.1:34999/bossinfo", tostring(ok) .. " " .. tostring(err))
