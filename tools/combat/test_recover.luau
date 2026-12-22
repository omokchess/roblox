--[[ test_recover.luau — 사용자 공격 모션의 후딜레이 검사(2026-12-22): 마지막 타격 뒤 친 자세로 0.4초 넘게 남는가, 돌아가는 돌진이 버팀 뒤에 오는가.
	돌리는 법: python tools/studio_sync.py && lune run tools/combat/test_recover.luau ]]
local fs, luau = require("@lune/fs"), require("@lune/luau")
-- script.Parent.Motions.A.B → 파일 길(Parent 는 윗폴더), require → 그 파일 읽기
local function node(path: string): any
	return setmetatable({ _p = path }, {
		__index = function(_, k)
			return node(if k == "Parent" then (path:gsub("/[^/]+$", "")) else path .. "/" .. k)
		end,
	})
end
local function load(n: any): any
	local path = n._p .. ".luau"
	return luau.load(luau.compile(fs.readFile(path)), { debugName = path, environment = { script = n, require = load } })()
end
local CM = load(node("src/shared/Combat/CombatMotions"))
local bad = 0
for classId, set in CM.Authored do
	for skillId, m in set.Skills do
		local hit, home
		for _, ev in m.Events or {} do
			if ev.k == "Hit" then
				hit = math.max(hit or 0, ev.t)
			elseif ev.k == "Dash" and ev.to == "Home" then
				home = ev.t
			end
		end
		if hit then
			local stay = m.Duration - hit
			local ok = stay >= 0.4 and (not home or home - hit >= 0.35) and m.Keys[#m.Keys].t <= m.Duration + 1e-3
			bad += if ok then 0 else 1
			print(string.format("%s %-12s %-17s 남음 %.2f초  돌아감 %s", if ok then "  " else "✗ ", classId, skillId, stay, if home then string.format("+%.2f", home - hit) else "-"))
		end
	end
end
assert(bad == 0, bad .. "개 모션에 후딜레이가 없다")
