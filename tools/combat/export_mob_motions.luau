--[[
	export_mob_motions.luau — 몹 모션을 **진짜 연출 코드**(CombatDirector·Mob·Fx/Mob)로 돌려 장면을 JSON 으로 뽑는다. (2026-12-20)
	가속 곡선·섞기·돌진·이펙트를 다시 적지 않으려고 smoke_director.luau 의 가짜 엔진(앞부분)을 그대로 불러 쓴다.
	부품의 CFrame·크기를 그대로 적으므로 블렌더(models/mobs/preview_motion.py)는 놓기만 하면 된다.

	돌리는 법: python tools/studio_sync.py && lune run tools/combat/export_mob_motions.luau (몹) (동작) (장면 수) (처음 초) (끝 초)
	  → models/mobs/render/_motion_<몹>.json   몹 = 모델 원점, 정면 -Z, 아군 셋 = 14칸 앞(전열끼리의 거리)
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local serde = require("@lune/serde")
local process = require("@lune/process")

local source = fs.readFile("tools/combat/smoke_director.luau")
local cut = assert(string.find(source, "--=== 관절 몹", 1, true), "smoke_director 의 앞부분을 못 찾음")
-- Lune 의 CFrame.lookAt 은 앞뒤를 뒤집는다 — 오류만 보는 smoke_director 엔 상관없지만 그림에는 바로잡아야 한다
local BROKEN = "local Instance, CFrame, Vector3 = roblox.Instance, roblox.CFrame, roblox.Vector3"
local at = assert(string.find(source, BROKEN, 1, true), "smoke_director 의 CFrame 줄을 못 찾음")
source = string.sub(source, 1, at - 1)
	.. [[local Instance, Vector3 = roblox.Instance, roblox.Vector3
local CFrame = setmetatable({ lookAt = function(from, to)
	local d = to - from
	return roblox.CFrame.new(from) * roblox.CFrame.fromOrientation(math.atan2(d.Y, math.sqrt(d.X * d.X + d.Z * d.Z)), math.atan2(-d.X, -d.Z), 0)
end }, { __index = roblox.CFrame })]]
	.. string.sub(source, at + #BROKEN, cut - 1)
	.. "\nreturn { game = game, workspace = workspace, client = client, require = fakeRequire, r6 = r6, step = step, failures = failures, CFrame = CFrame, Vector3 = Vector3 }"
-- selene: allow(global_usage)
local env = setmetatable({
	require = function(path)
		return require(path)
	end,
}, { __index = _G })
local S = luau.load(luau.compile(source), { debugName = "smoke_director(앞부분)", environment = env })()
local CFrame, Vector3 = S.CFrame, S.Vector3
local Shared = S.game:GetService("ReplicatedStorage").Shared.Combat
local CombatDirector = S.require(S.client.Combat.CombatDirector)
local MobRigs = S.require(Shared.MobRigs)

local AHEAD = 14 -- 전열 ↔ 전열(BattleArena: 중앙 8 + 반 칸 둘)
local ALL = { VineHowl = true, SporeCloud = true, SporeSweep = true } -- 아군 셋이 다 맞는 기술
local CAST = { MudPool = true } -- 맞는 사람이 없는 기술
local ORDER = {
	"Idle",
	"Windup",
	"HitAndRun",
	"SporeSlam",
	"SporeSweep",
	"SporeCloud",
	"VineWhip",
	"VineBite",
	"VineHowl",
	"FrogPounce",
	"MudSpit",
	"MudPool",
	"Move",
	"Hit",
	"Grow",
	"Born",
	"Death",
}

local function round(x: number): number
	return math.round(x * 1000) / 1000
end
local function place(p): { number }
	local out = {}
	for _, x in { p.CFrame:GetComponents() } do
		table.insert(out, round(x))
	end
	for _, x in { p.Size.X, p.Size.Y, p.Size.Z } do
		table.insert(out, round(x))
	end
	return out
end

local function fxParts(): { any }
	local folder = S.workspace:FindFirstChild("CombatFx")
	return if folder then folder:GetDescendants() else {}
end

local args = process.args
local director = CombatDirector.new()
director:SetCamera(CFrame.new())
director._react = function() end -- 맞는 사람의 반응·이펙트는 빼고 몹만 본다
local function export(id: string)
	local motions = S.require(Shared.Motions:FindFirstChild(id) :: any)
	local actions = {}
	for _, name in ORDER do
		local motion = motions[name] or motions.Skills[name]
		if not motion or (args[2] and args[2] ~= name) then
			continue
		end
		math.randomseed(1)
		local allies = {}
		for i, x in { 0, -6, 6 } do
			allies[i] = "ally" .. i
			local at = Vector3.new(x, 3, -AHEAD)
			director:AddHumanoid(
				allies[i],
				S.r6(),
				"Berserker",
				CFrame.lookAt(at, at + Vector3.new(0, 0, 1)),
				S.require(Shared.WeaponDefinitions).ForClass("Berserker").Id
			)
		end
		director:AddSlime("mob", S.workspace, CFrame.new(), { MotionId = id })
		local mob = director.Actors.mob
		mob.Animator.baseT = 0
		S.require(S.client.Combat.CombatVfx).Clear()

		local hit = nil
		for _, ev in motion.Events or {} do
			if ev.k == "Hit" then
				hit = ev.t
			end
		end
		local D, scenes = motion.Duration, {}
		if args[3] then
			local n, a, b =
				tonumber(args[3]) :: number,
				tonumber(args[4] or "0") :: number,
				tonumber(args[5] or tostring(D)) :: number
			for i = 1, n do
				scenes[i] = a + (b - a) * (i - 0.5) / n
			end
		elseif hit then
			scenes = { hit * 0.35, hit * 0.8, hit - 0.045, hit + 0.02, hit + 0.13, hit + (D - hit) * 0.5 }
		else
			-- 되풀이는 주기와 안 겹치게 고르지 않은 네 때
			scenes = if motion.Loop
				then { D * 0.06, D * 0.2, D * 0.58, D * 0.8 }
				else { D * 0.06, D * 0.2, D * 0.4, D * 0.6, D * 0.8, D }
		end

		if name == "Windup" then
			director:Windup("mob", true)
			S.step(0.3)
		elseif name == "Move" then
			director:SetHome("mob", CFrame.new(0, 0, -6))
		elseif name == "Death" then
			director:Kill("mob")
		elseif CAST[name] then
			director:PlaySkill("mob", name, { {} })
		elseif motions.Skills[name] then
			local victims = {}
			for i = 1, if ALL[name] then 3 else 1 do
				victims[i] = { Id = allies[i], Grade = "Fail" }
			end
			director:PlayEnemyVolley("mob", name, victims)
		elseif name ~= "Idle" then
			director:_play(mob, motion, { {} })
		end

		local track, shots, next = {}, {}, 1
		local frames = math.ceil((D + (if motion.Loop then 0 else 0.3)) * 60)
		for f = 1, frames do
			S.step(1 / 60)
			if director.Actors.mob ~= mob then
				break -- 쓰러져 치워졌다
			end
			local t = f / 60
			local want = next <= #scenes and t >= scenes[next] - 1e-6
			if want or f % 3 == 0 then
				local parts = {}
				for _, e in mob.Rig.Parts do
					parts[e.Part.Name] = place(e.Part)
				end
				table.insert(track, { t = round(t), parts = parts })
				if want then
					next += 1
					local fx, glow, people = {}, {}, {}
					for _, p in fxParts() do
						if not p:IsA("BasePart") then
							continue
						end
						local v = place(p)
						local gui = p:FindFirstChildWhichIsA("BillboardGui")
						if gui then
							local img = gui:FindFirstChildWhichIsA("ImageLabel")
							if img then
								local c = img.ImageColor3
								table.insert(glow, {
									v[1],
									v[2],
									v[3],
									gui.Size.X.Scale * img.Size.X.Scale,
									c.R,
									c.G,
									c.B,
									1 - img.ImageTransparency,
								})
							end
						elseif p.Transparency < 0.98 then
							for _, x in { p.Color.R, p.Color.G, p.Color.B, 1 - p.Transparency } do
								table.insert(v, round(x))
							end
							table.insert(fx, v)
						end
					end
					for i, ally in if ALL[name] or CAST[name] then allies else { allies[1] } do
						local at = director.Actors[ally].Pos.Position
						people[i] = { round(at.X), round(at.Y), round(at.Z) }
					end
					table.insert(shots, {
						t = round(t),
						frame = #track,
						fx = fx,
						glow = glow,
						allies = people,
						at = { round(mob.Pos.X), round(mob.Pos.Y), round(mob.Pos.Z) },
					})
				end
			end
		end
		table.insert(actions, { name = name, hit = hit, duration = D, shots = shots, track = track })
		print(
			string.format(
				"%-13s %-11s 길이 %.2f  Hit %s",
				id,
				name,
				D,
				if hit then string.format("%.2f", hit) else "-"
			)
		)
		S.step(2)
		for _, ally in allies do
			director:Remove(ally)
		end
		director:Remove("mob")
	end
	local rest = {}
	for _, p in MobRigs[id].Parts do
		rest[p.Name] = { At = p.At, Size = p.Size }
	end
	fs.writeFile(
		"models/mobs/render/_motion_" .. id .. ".json",
		serde.encode("json", { mob = id, rest = rest, actions = actions }, false)
	)
end

for _, id in { "Freshroom", "Oldroom", "VineWolf", "FacelessFrog" } do
	if (not args[1] or args[1] == "all" or args[1] == id) and Shared.Motions:FindFirstChild(id) then
		export(id)
	end
end
if #S.failures > 0 then
	print("오류 " .. #S.failures .. "건:", table.concat(S.failures, "\n", 1, math.min(6, #S.failures)))
	process.exit(1)
end
