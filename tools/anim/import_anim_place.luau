--[[
	import_anim_place.luau — 애니메이션 플레이스에서 Eclipse 로 짠 모션을 게임 모션으로 옮긴다. (2026-12-15)

	돌리는 법(프로젝트 루트):
	  python tools/studio_sync.py && lune run tools/anim/import_anim_place.luau <직업Id> [플레이스 경로]
	결과: src/shared/Combat/Motions/Authored/<직업Id>.luau — 생성 파일. 손으로 고치지 말고 Eclipse 에서 고쳐 다시 가져온다.
	      처음 가져오는 직업이면 CombatMotions.Authored 에 한 줄 더한다(도구가 알려 준다).

	읽는 곳: workspace.Rigs.<직업>.AnimSaves 밑 KeyframeSequence(Eclipse 저장본 — 1/120 초로 구운 표준 R6 관절값,
	         EclipsePoseSpace Canonical). 옛 RBX_ANIMSAVES(지은 그대로의 모션)는 읽지 않는다.
	이름: 첫 낱말 = Idle·GuardIdle·Held·Drop·Hit·Guard·Dodge·Death·Skill_<스킬 Id>. 오타는 글자 2개까지 가장 가까운 이름으로
	      (Idel → Idle). 같은 곳으로 가는 저장본이 둘이면 Eclipse 수정 시각이 늦은 것.
	바꾸기: MotionImport.FromSequence(편집기 가져오기와 같은 길 — 쿼터니언 채널) → 키 줄이기(게임 보간으로 다시 뽑아
	        0.5°·0.005 스터드 안이면 뺀다). 되풀이·섞기 길이는 코드 모션 것을 따른다(Eclipse 되풀이 표시는 믿지 않는다).
	사건: 저장본에 KeyframeMarker 가 있으면 그것. 없으면 코드 모션 사건을 길이 비율로 옮기되, Hit 은 무기 끝이 가장 빠른
	      순간(가장 센 긋기·찌르기)에 맞추고 나머지 사건은 시작·Hit·끝 사이 구간별 비율로(Hit 앞뒤 간격이 비율대로 남는다).
	대기를 가져오면 버릇(Fidgets)은 끈다 — 코드 버릇은 옛 대기 자세에 맞춘 것이라 덮으면 깨진다.
]]
local fs = require("@lune/fs")
local roblox = require("@lune/roblox")
local process = require("@lune/process")

local CFrame = roblox.CFrame

local classId = process.args[1]
local placePath = process.args[2] or "animation/DeProfundis_Animation.rbxl"
assert(classId, "직업 Id 를 적을 것: lune run tools/anim/import_anim_place.luau Musician")

local G = require("./lune_game")()
local Shared = G.game:GetService("ReplicatedStorage").Shared
local MotionImport = G.require(Shared.Combat.MotionImport)
local MotionMath = G.require(Shared.Combat.MotionMath)
local CombatMotions = G.require(Shared.Combat.CombatMotions)
local BattleSkills = G.require(Shared.BattleSkills)
local set = CombatMotions.Sets[classId]
assert(set, "모르는 직업: " .. classId)
local Common = CombatMotions.Sets.Common

local place = roblox.deserializePlace(fs.readFile(placePath))
local rig = place:GetService("Workspace").Rigs:FindFirstChild(classId)
assert(rig, "플레이스에 인형이 없다: Rigs." .. classId)
local saves = rig:FindFirstChild("AnimSaves")
assert(saves, "인형에 AnimSaves 가 없다 — Eclipse 로 저장한 게 없다")

--=== 이름 → 자리 ===--
-- 마커 한글 이름 → 효과(Fx 이름). "직업:이름" 이 먼저
local USER_FX = {
	["사라지는 이펙트"] = "Blink",
	["다시 생기는 이펙트"] = "Blink",
	["Quasar:칼 생성"] = "SingularityBlade", -- 1타: 대상 위에 검이 생겨 꽂힘
}
--[[
	사용자가 말로 정한 덧붙임(다시 가져와도 남는다). 시각은 첫 "딜" 기준 초.
	  Hold = { 언제("end" = 끝, 숫자 = 딜+초), 늘릴 초 } — 그 자세를 그대로 버티고, 뒤의 키·사건은 그만큼 밀린다
	  Drop = 코드 모션에서 가져오지 않을 Fx 이름 · Add = 덧붙일 사건({ 초, 사건 }, st = 그 단계부터)
]]
local AFTER: { [string]: any } = {
	-- 2026-12-22 "찌르고 나서 좀 더 버티게 해줘"
	["Duelist.PointBlank"] = { Hold = { 0.04, 0.5 } },
	-- 2026-12-22 "첫 타에는 위에서 아래로 칼이 꽂히고, 둘째 타에선 적 열 끝에서 첫 열로 쭉 칼날이 한번 쓸고,
	-- 세번째 타격에선 적 두번째 열에 첫번째 행에서 쾅 하고 칼날로 검이 찍게"
	["Quasar.Singularity"] = {
		Hold = { "end", 0.85 },
		Drop = { SummonSword = true, DropSword = true, SingularityBeam = true },
		Add = {
			{ 0.12, { k = "Fx", n = "SingularitySweep", st = 2 } },
			{ 0.35, { k = "Hit", i = 2, fx = "SingularityCut", st = 2 } },
			{ 0.351, { k = "Stop", d = 0.05, st = 2 } },
			{ 0.42, { k = "Fx", n = "SingularitySlam", st = 3 } },
			{ 0.7, { k = "Hit", i = 3, fx = "SingularityCut", st = 3 } },
			{ 0.701, { k = "Stop", d = 0.08, st = 3 } },
			{ 0.702, { k = "Shake", a = 0.5, d = 0.3, st = 3 } },
		},
	},
}
local BASE_NAMES = { "Idle", "GuardIdle", "Held", "Drop", "Hit", "Guard", "Dodge", "Death" }
local skillIds, seenId = {}, {}
local function addId(id)
	if not seenId[id] then
		seenId[id] = true
		table.insert(skillIds, id)
	end
end
for _, s in BattleSkills.ForClass(classId) do
	addId(s.Id)
end
for _, s in BattleSkills.Common() do
	addId(s.Id)
end
for id in set.Skills or {} do
	addId(id)
end
for _, s in BattleSkills.Upgrades() do
	if s.ClassId == classId then
		addId(s.Id)
	end
end

local function distance(a: string, b: string): number
	local prev = {}
	for j = 0, #b do
		prev[j] = j
	end
	for i = 1, #a do
		local cur = { [0] = i }
		for j = 1, #b do
			local cost = if a:sub(i, i) == b:sub(j, j) then 0 else 1
			cur[j] = math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
		end
		prev = cur
	end
	return prev[#b]
end

-- 글자 2개까지 가장 가까운 하나(같은 거리가 둘이면 못 고른다)
local function closest(word: string, list: { string }): string?
	local best, bestD, tie = nil, 3, false
	for _, name in list do
		local d = distance(word:lower(), name:lower())
		if d < bestD then
			best, bestD, tie = name, d, false
		elseif d == bestD then
			tie = true
		end
	end
	return if tie then nil else best
end

-- 저장본 이름 → { kind = "Base"|"Skill", key = 이름 }
local function target(seqName: string): { kind: string, key: string }?
	local word = seqName:match("^(%S+)") or ""
	local skill = word:match("^[Ss]kill_(.+)$")
	if skill then
		local id = closest(skill, skillIds)
		return if id then { kind = "Skill", key = id } else nil
	end
	local key = closest(word, BASE_NAMES)
	return if key then { kind = "Base", key = key } else nil
end

--=== 무기 끝 빠르기(Hit 맞추기) ===--
local joints = {}
for _, d in rig:GetDescendants() do
	if d:IsA("Motor6D") and d.Part0 and d.Part1 then
		table.insert(joints, d)
	end
end
local root = rig:FindFirstChild("HumanoidRootPart")
local gripW = rig:FindFirstChild("GripW", true)
-- 끝 = 쉬는 자세에서 GripW 로부터 가장 먼 무기 부품(없으면 오른손)
local tipPart, tipOffset = rig:FindFirstChild("Right Arm"), CFrame.new(0, -1, 0)
if gripW then
	local far = 0
	for _, p in gripW.Parent:GetDescendants() do
		if p:IsA("BasePart") then
			local rel = gripW.CFrame:ToObjectSpace(p.CFrame)
			if rel.Position.Magnitude > far then
				far = rel.Position.Magnitude
				tipPart, tipOffset = gripW, rel
			end
		end
	end
end

local function poseTracks(seq: any): { [string]: { { t: number, cf: any } } }
	local frames = {}
	for _, k in seq:GetChildren() do
		if k:IsA("Keyframe") then
			table.insert(frames, k)
		end
	end
	table.sort(frames, function(a, b)
		return a.Time < b.Time
	end)
	local byName = {}
	for _, k in frames do
		for _, d in k:GetDescendants() do
			if d:IsA("Pose") and d.Weight > 0 then
				byName[d.Name] = byName[d.Name] or {}
				table.insert(byName[d.Name], { t = k.Time, cf = d.CFrame })
			end
		end
	end
	return byName
end

local function sampleTrack(track, t: number)
	if not track then
		return CFrame.new()
	end
	if t <= track[1].t then
		return track[1].cf
	end
	for i = 2, #track do
		local b = track[i]
		if t <= b.t then
			local a = track[i - 1]
			return a.cf:Lerp(b.cf, (t - a.t) / math.max(1e-6, b.t - a.t))
		end
	end
	return track[#track].cf
end

-- 1/60 초마다 무기 끝 빠르기의 봉우리들 {t, v}(가장 센 것의 60% 이상만)
local function speedPeaks(seq: any, duration: number): { { t: number, v: number } }
	local byName = poseTracks(seq)
	local dt = 1 / 60
	local rows, prev = {}, nil
	for i = 0, math.floor(duration / dt) do
		local t = i * dt
		local cf = { [root] = CFrame.new() }
		for _ = 1, 6 do
			for _, j in joints do
				if cf[j.Part0] and not cf[j.Part1] then
					cf[j.Part1] = cf[j.Part0] * j.C0 * sampleTrack(byName[j.Part1.Name], t) * j.C1:Inverse()
				end
			end
		end
		local tip = cf[tipPart] and (cf[tipPart] * tipOffset).Position
		if tip and prev then
			table.insert(rows, { t = t, v = (tip - prev).Magnitude / dt })
		end
		prev = tip
	end
	local top = 0
	for _, r in rows do
		top = math.max(top, r.v)
	end
	local peaks = {}
	for i = 2, #rows - 1 do
		local r = rows[i]
		if r.v >= rows[i - 1].v and r.v >= rows[i + 1].v and r.v >= top * 0.6 then
			table.insert(peaks, r)
		end
	end
	return peaks
end

-- 코드 모션 사건을 새 길이로: 시작·Hit·끝을 닻으로 한 구간별 비율. Hit 닻은 비율로 옮긴 자리에서 가장 가까운 봉우리
-- (그래서 Hit 앞 정지·포르테 같은 사건도 Hit 과의 간격을 비율대로 지킨다)
local function retime(events: { any }, oldDur: number, newDur: number, peaks: { any }, ordered: boolean?): ({ any }, { string })
	local scale = newDur / math.max(1e-4, oldDur)
	local anchors, notes, used = { { 0, 0 } }, {}, {}
	local hits = {}
	for _, ev in events do
		if ev.k == "Hit" then
			table.insert(hits, ev.t)
		end
	end
	table.sort(hits)
	if ordered and #hits ~= #peaks then
		table.insert(notes, string.format("딜 표시 %d개 ↔ 코드 Hit %d개(남는 것은 비율로)", #peaks, #hits))
	end
	for i, old in hits do
		local guess, last = old * scale, anchors[#anchors]
		if ordered then
			local p = peaks[i]
			if p and p.t > last[2] and old > last[1] then
				table.insert(anchors, { old, p.t })
				table.insert(notes, string.format("Hit%d → 딜 %.2f", i, p.t))
			end
			continue
		end
		local best, bestD = nil, math.huge
		for i, p in peaks do
			if not used[i] and p.t > last[2] and old > last[1] and math.abs(p.t - guess) < bestD then
				best, bestD = i, math.abs(p.t - guess)
			end
		end
		if best then
			used[best] = true
			table.insert(anchors, { old, peaks[best].t })
			table.insert(notes, string.format("Hit %.2f→%.2f(무기 끝 가장 빠름)", guess, peaks[best].t))
		end
	end
	if oldDur > anchors[#anchors][1] then
		table.insert(anchors, { oldDur, newDur })
	end
	local function warp(t: number): number
		for i = 2, #anchors do
			local a, b = anchors[i - 1], anchors[i]
			if t <= b[1] then
				return a[2] + (t - a[1]) * (b[2] - a[2]) / math.max(1e-4, b[1] - a[1])
			end
		end
		return newDur
	end
	local out = {}
	for _, ev in events do
		local e = table.clone(ev)
		e.t = math.clamp(warp(ev.t), 0, newDur)
		table.insert(out, e)
	end
	table.sort(out, function(x, y)
		return x.t < y.t
	end)
	return out, notes
end

--=== 키 줄이기 ===--
local QTOL = math.cos(math.rad(0.5) / 2)
local PTOL = 0.005

local function nq(x, y, z, w)
	local n = math.sqrt(x * x + y * y + z * z + w * w)
	return x / n, y / n, z / n, w / n
end

-- 게임(MotionMath.Sample)처럼 성분별 직선으로 a→b 를 섞은 값이 k 와 가까운가
local function closeEnough(k, a, b): boolean
	local alpha = (k.t - a.t) / math.max(1e-6, b.t - a.t)
	for name, v in k do
		if type(v) ~= "table" then
			continue
		end
		local va, vb = a[name], b[name]
		local n = #v
		local qStart = if n == 7 then 4 elseif n == 4 and name:sub(-1) == "Q" then 1 else nil
		if n == 7 then
			for i = 1, 3 do
				if math.abs(va[i] + (vb[i] - va[i]) * alpha - v[i]) > PTOL then
					return false
				end
			end
		end
		if qStart then
			local s = qStart - 1
			local x, y, z, w = nq(
				va[s + 1] + (vb[s + 1] - va[s + 1]) * alpha,
				va[s + 2] + (vb[s + 2] - va[s + 2]) * alpha,
				va[s + 3] + (vb[s + 3] - va[s + 3]) * alpha,
				va[s + 4] + (vb[s + 4] - va[s + 4]) * alpha
			)
			local px, py, pz, pw = nq(v[s + 1], v[s + 2], v[s + 3], v[s + 4])
			if math.abs(x * px + y * py + z * pz + w * pw) < QTOL then
				return false
			end
		elseif n ~= 7 then
			for i = 1, n do
				if math.abs(va[i] + (vb[i] - va[i]) * alpha - v[i]) > 0.01 then
					return false
				end
			end
		end
	end
	return true
end

local function reduce(keys: { any }): { any }
	if #keys <= 2 then
		return keys
	end
	local kept = { keys[1] }
	local anchor = 1
	local j = 3
	while j <= #keys do
		local ok = true
		for m = anchor + 1, j - 1 do
			if not closeEnough(keys[m], keys[anchor], keys[j]) then
				ok = false
				break
			end
		end
		if ok then
			j += 1
		else
			anchor = j - 1
			table.insert(kept, keys[anchor])
			j = anchor + 2
		end
	end
	table.insert(kept, keys[#keys])
	return kept
end

-- 점검: 줄인 키를 게임처럼(MotionMath.Compile·Sample) 다시 뽑아 촘촘한 원래 키와 가장 크게 어긋난 각도(도)·자리(스터드)
local function worstError(dense: { any }, m: any): (number, number)
	local c = MotionMath.Compile({ Keys = m.Keys, Duration = m.Duration, Loop = m.Loop })
	local wa, wp = 0, 0
	for _, k in dense do
		if m.Loop and k.t >= m.Duration - 1e-4 then
			continue
		end
		local p = MotionMath.Sample(c, k.t)
		for name, v in k do
			if type(v) ~= "table" or #v < 4 then
				continue
			end
			local s = #v - 4
			local got = p[name]
			local x, y, z, w = nq(got[s + 1], got[s + 2], got[s + 3], got[s + 4])
			local dot = math.abs(x * v[s + 1] + y * v[s + 2] + z * v[s + 3] + w * v[s + 4])
			wa = math.max(wa, math.deg(2 * math.acos(math.min(1, dot))))
			if #v == 7 then
				wp = math.max(wp, math.abs(got[1] - v[1]), math.abs(got[2] - v[2]), math.abs(got[3] - v[3]))
			end
		end
	end
	return wa, wp
end

--=== Luau 로 적기 ===--
local function num(x: number): string
	local s = string.format("%.4f", x):gsub("0+$", ""):gsub("%.$", "")
	return if s == "-0" then "0" else s
end

local function value(v: any): string
	if type(v) == "number" then
		return num(v)
	elseif type(v) == "string" then
		return string.format("%q", v)
	elseif type(v) == "boolean" then
		return tostring(v)
	end
	error("못 적는 값: " .. typeof(v))
end

local CHANNEL_ORDER = { "Torso", "RootQ", "TorsoQ", "HeadQ", "RArmQ", "LArmQ", "RLegQ", "LLegQ", "WQ", "OQ" }
local function keyLine(k): string
	local parts = { "t = " .. num(k.t) }
	if k.e then
		table.insert(parts, "e = " .. value(k.e))
	end
	for _, name in CHANNEL_ORDER do
		local v = k[name]
		if v then
			local nums = {}
			for _, x in v do
				table.insert(nums, num(x))
			end
			table.insert(parts, name .. " = { " .. table.concat(nums, ", ") .. " }")
		end
	end
	for name in k do
		assert(name == "t" or name == "e" or table.find(CHANNEL_ORDER, name), "모르는 채널: " .. name)
	end
	return "{ " .. table.concat(parts, ", ") .. " },"
end

local function eventLine(ev): string
	local names = {}
	for key in ev do
		if key ~= "t" and key ~= "k" then
			table.insert(names, key)
		end
	end
	table.sort(names)
	local parts = { "t = " .. num(ev.t), "k = " .. value(ev.k) }
	for _, key in names do
		table.insert(parts, key .. " = " .. value(ev[key]))
	end
	return "{ " .. table.concat(parts, ", ") .. " },"
end

local function motionText(m, indent: string, label: string, key: string): string
	local lines = { indent .. "-- " .. label, indent .. key .. " = {" }
	local inner = indent .. "\t"
	table.insert(lines, inner .. "Duration = " .. num(m.Duration) .. ",")
	if m.Loop then
		table.insert(lines, inner .. "Loop = true,")
	end
	for _, f in { "BlendIn", "BlendOut", "Hold" } do
		if m[f] ~= nil then
			table.insert(lines, inner .. f .. " = " .. value(m[f]) .. ",")
		end
	end
	table.insert(lines, inner .. "Authored = true,")
	table.insert(lines, inner .. "Keys = {")
	for _, k in m.Keys do
		table.insert(lines, inner .. "\t" .. keyLine(k))
	end
	table.insert(lines, inner .. "},")
	table.insert(lines, inner .. "Events = {")
	for _, ev in m.Events do
		table.insert(lines, inner .. "\t" .. eventLine(ev))
	end
	table.insert(lines, inner .. "},")
	table.insert(lines, indent .. "},")
	return table.concat(lines, "\n")
end

--=== 가져오기 ===--
local picked: { [string]: { seq: any, tg: any } } = {}
local report = {}
for _, seq in saves:GetChildren() do
	if not seq:IsA("KeyframeSequence") then
		continue
	end
	local tg = target(seq.Name)
	if not tg then
		table.insert(report, "  건너뜀(이름을 모름): " .. seq.Name)
		continue
	end
	local id = tg.kind .. ":" .. tg.key
	local had = picked[id]
	local stamp = seq:GetAttribute("EclipseAnimationModified") or 0
	if had then
		local older = if (had.seq:GetAttribute("EclipseAnimationModified") or 0) >= stamp then seq else had.seq
		table.insert(report, string.format("  겹침: %s — '%s' 를 버림(수정 시각이 이르다)", tg.key, older.Name))
		if older == seq then
			continue
		end
	end
	picked[id] = { seq = seq, tg = tg }
end

local base, skills = {}, {}
local totalKeys = 0
local ids = {}
for id in picked do
	table.insert(ids, id)
end
table.sort(ids)
for _, id in ids do
	local seq, tg = picked[id].seq, picked[id].tg
	local code = if tg.kind == "Skill"
		then (set.Skills and set.Skills[tg.key]) or Common.Skills[tg.key]
		else set[tg.key] or Common[tg.key]
	local m = MotionImport.FromSequence(seq, code)
	m.Loop = if code then code.Loop == true else seq.Loop
	local after = AFTER[classId .. "." .. tg.key] or {}
	local deal1 = nil
	for _, ev in m.Events do
		if ev.k == "딜" then
			deal1 = math.min(deal1 or math.huge, ev.t)
		end
	end
	-- 버팀: 그 자리의 키를 늘릴 초만큼 뒤에 한 번 더(같은 자세), 뒤 키·표시는 밀린다. 사건은 코드 사건을 옮긴 뒤 민다
	local holdAt, holdAdd = nil, 0
	if after.Hold then
		local at = if after.Hold[1] == "end" then m.Keys[#m.Keys].t else assert(deal1, "딜 표시 없음") + after.Hold[1]
		holdAdd = after.Hold[2]
		local idx = #m.Keys
		for i, key in m.Keys do
			if key.t >= at - 1e-4 then
				idx = i
				break
			end
		end
		holdAt = m.Keys[idx].t
		for i = idx + 1, #m.Keys do
			m.Keys[i].t += holdAdd
		end
		local copy = table.clone(m.Keys[idx])
		copy.t, copy.e = holdAt + holdAdd, "linear"
		table.insert(m.Keys, idx + 1, copy)
		m.Duration += holdAdd
		for _, ev in m.Events do
			if ev.t > holdAt + 1e-4 then
				ev.t += holdAdd
			end
		end
	end
	local dense = m.Keys
	m.Keys = reduce(m.Keys)
	totalKeys += #m.Keys
	local errA, errP = worstError(dense, m)
	assert(errA < 1 and errP < 0.01, string.format("%s: 줄인 키가 원래와 %.2f° · %.3f 어긋남", seq.Name, errA, errP))
	local notes = {}
	if #m.Events == 0 and code and code.Events and #code.Events > 0 then
		m.Events, notes = retime(code.Events, code.Duration, m.Duration, speedPeaks(seq, m.Duration))
		table.insert(notes, 1, "사건은 코드 모션에서 비율로")
	elseif #m.Events > 0 then
		-- 사용자 표시(2026-12-22 결투사·퀘이사·펄서): Eclipse 마커에 한글로 뜻을 적는다. "딜" = 피해 순간 → 코드 Hit 을 차례로
		-- 그 자리에 두고 나머지 코드 사건은 그 사이 비율로. USER_FX 는 이미 있는 효과로, 모르는 한글 표시는 Mark(게임은 무시)로 남긴다.
		local deals, extra, user = {}, {}, false
		for _, ev in m.Events do
			if ev.k == "딜" then
				user = true
				table.insert(deals, { t = ev.t })
			elseif string.find(ev.k, "[\128-\255]") then
				user = true
				local fx = USER_FX[classId .. ":" .. ev.k] or USER_FX[ev.k]
				table.insert(extra, if fx then { t = ev.t, k = "Fx", n = fx } else { t = ev.t, k = "Mark", n = ev.k })
			end
		end
		if user and code and code.Events then
			local replaced = {}
			for _, ev in extra do
				replaced[ev.n] = ev.k == "Fx" or nil
			end
			local kept = {}
			for _, ev in code.Events do
				if not (ev.k == "Fx" and (replaced[ev.n] or (after.Drop and after.Drop[ev.n]))) then
					table.insert(kept, ev)
				end
			end
			local peaks = if #deals > 0 then deals else speedPeaks(seq, m.Duration)
			m.Events, notes = retime(kept, code.Duration, m.Duration - holdAdd, peaks, #deals > 0)
			for _, ev in m.Events do
				if holdAt and ev.t > holdAt + 1e-4 then
					ev.t += holdAdd
				end
			end
			for _, add in after.Add or {} do
				local ev = table.clone(add[2])
				ev.t = deal1 + add[1]
				table.insert(m.Events, ev)
			end
			if holdAt then
				table.insert(notes, string.format("%.2f 에서 %.2f초 버팀", holdAt, holdAdd))
			end
			if after.Add then
				table.insert(notes, string.format("사건 %d개 덧붙임(단계별)", #after.Add))
			end
			for _, ev in extra do
				table.insert(m.Events, ev)
				table.insert(notes, string.format("'%s' %.2f → %s %s", ev.n, ev.t, ev.k, if ev.k == "Mark" then "(효과 없음 — 만들 것)" else ""))
			end
			table.sort(m.Events, function(x, y)
				return x.t < y.t
			end)
			table.insert(notes, 1, "사건은 코드 모션을 딜 표시에 맞춰")
		else
			table.insert(notes, "사건은 저장본 표시 그대로")
		end
	end
	local label = string.format(
		"%s ← '%s'  길이 %.2f초(코드 %s)  키 %d(구운 %d, 어긋남 %.2f°·%.3f)%s",
		tg.key,
		seq.Name,
		m.Duration,
		if code then string.format("%.2f", code.Duration) else "없음",
		#m.Keys,
		#dense,
		errA,
		errP,
		if #notes > 0 then "  " .. table.concat(notes, ", ") else ""
	)
	table.insert(report, "  " .. label)
	if tg.kind == "Skill" then
		skills[tg.key] = { m = m, label = label }
	else
		base[tg.key] = { m = m, label = label }
	end
end

local out = {
	"--[[",
	"\t생성 파일 — 손으로 고치지 말 것. Eclipse 로 고쳐 저장한 뒤 다시 가져온다:",
	"\t  python tools/studio_sync.py && lune run tools/anim/import_anim_place.luau " .. classId,
	"\t원본: " .. placePath .. " 의 Rigs." .. classId .. ".AnimSaves (CombatMotions.Authored 가 코드 모션보다 먼저 쓴다)",
	"]]",
	"return {",
}
if base.Idle then
	table.insert(out, "\t-- 대기를 새로 짰으므로 코드 버릇(옛 대기 자세에 맞춘 것)은 끈다")
	table.insert(out, "\tFidgets = {},")
end
for _, key in BASE_NAMES do
	if base[key] then
		table.insert(out, motionText(base[key].m, "\t", base[key].label, key))
	end
end
local skillKeys = {}
for key in skills do
	table.insert(skillKeys, key)
end
table.sort(skillKeys)
if #skillKeys > 0 then
	table.insert(out, "\tSkills = {")
	for _, key in skillKeys do
		table.insert(out, motionText(skills[key].m, "\t\t", skills[key].label, key))
	end
	table.insert(out, "\t},")
end
table.insert(out, "}")
table.insert(out, "")

local dir = "src/shared/Combat/Motions/Authored"
if not fs.isDir(dir) then
	fs.writeDir(dir)
end
local file = dir .. "/" .. classId .. ".luau"
fs.writeFile(file, table.concat(out, "\n"))
print(string.format("저장: %s — 모션 %d개, 키 %d개", file, #ids, totalKeys))
for _, line in report do
	print(line)
end
if not fs.readFile("src/shared/Combat/CombatMotions.luau"):find("Motions.Authored." .. classId, 1, true) then
	print("CombatMotions.Authored 에 한 줄 더할 것: " .. classId .. " = require(Motions.Authored." .. classId .. "),")
end
