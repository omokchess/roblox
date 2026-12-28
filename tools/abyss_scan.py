# -*- coding: utf-8 -*-
"""abyss_scan.py — 심연에 구울 것을 스튜디오에서 읽는다(2026-12-28): 밖에서 보이는 건물 부품 · 나무 자리 · 큰 구조물 → tools/abyss_out/things.json. abyss_bake.py 가 부른다."""
import json
import os

from studio_run import Studio

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "abyss_out")
HEAD = """
local roots = { workspace.Schneereich }
for _, c in workspace.Surface:GetChildren() do if c.Name ~= "심연" then table.insert(roots, c) end end
local P = RaycastParams.new() P.FilterType, P.FilterDescendantsInstances, P.IgnoreWater = Enum.RaycastFilterType.Include, roots, true
local D = { Vector3.new(0, 1, 0) }
for i = 0, 5 do local a = i * math.pi / 3 table.insert(D, Vector3.new(math.cos(a), .8, math.sin(a)).Unit) end
local last = os.clock()
local function rest() if os.clock() - last > .3 then task.wait() last = os.clock() end end
local function seen(p)   -- 밖(위 · 비스듬한 여섯 쪽)에서 보이나: 집 안쪽은 걸러진다
	local s, c = p.Size, p.Position
	for _, d in D do
		local o = c + (if d.Y == 1 then Vector3.new(0, s.Y / 2, 0) else Vector3.new(math.sign(d.X) * s.X, s.Y, math.sign(d.Z) * s.Z) * .45) + d * 1.5
		local r = workspace:Raycast(o, d * 500, P)
		if not r or r.Instance:FindFirstAncestorWhichIsA("Model") == p:FindFirstAncestorWhichIsA("Model") and p:IsA("MeshPart") then return true end
	end
end
local function r2(v) return math.round(v * 100) / 100 end
local FK = game.ServerStorage.ForestKit
local function tree(n) return FK:FindFirstChild(n) or n:find("^V_Bloom") or n == "V_Blossom" or n:find("^Y_Cyp") or n:find("^Y_Man") or n:find("^Y_Dead") end
"""
PARTS = HEAD + """
local WORD = { "집_", "폐허", "벽", "축대", "갓돌", "돌기둥", "굵은 기둥", "난간", "마루", "돌단", "처마", "승강", "Brick", "Marble", "Plaster", "Wood", "Basalt", "투기장", "소맷돌", "용암", "유황굴뚝", "용암바닥" }
local NOT = { "흙벽 속", "벽 용암", "안_", "바위", "굴", "실개울" }
local o = {}
for _, root in roots do if root.Name ~= "이음땅" then for _, p in root:QueryDescendants("Part") do
	local s = p.Size
	local a = math.max(s.X, s.Y, s.Z)
	if a >= 7 and s.X + s.Y + s.Z - a - math.min(s.X, s.Y, s.Z) >= 3 and p.Transparency < .5 and p.Position.Y > -230 then
		local ok = false
		for _, w in WORD do if p.Name:find(w, 1, true) then ok = true break end end
		for _, w in NOT do if p.Name:find(w, 1, true) then ok = false break end end
		if ok and seen(p) then
			local c = { p.CFrame:GetComponents() }
			for i, v in c do c[i] = if i < 4 then r2(v) else math.round(v * 1000) / 1000 end
			table.insert(o, table.concat({ r2(s.X), r2(s.Y), r2(s.Z), math.round(p.Color.R * 255), math.round(p.Color.G * 255), math.round(p.Color.B * 255), if p.Material == Enum.Material.Neon or p.Name:find("용암") then 1 else 0, table.concat(c, " ") }, " "))
		end
	end
	rest()
end end end
_G.ABY = table.concat(o, "\\n")
return #o .. " " .. #_G.ABY
"""
TREES = HEAD + """
local o, big = {}, {}
for _, root in roots do for _, m in root:QueryDescendants("Model") do
	if tree(m.Name) then
		local cf, s = m:GetBoundingBox()
		if s.Y >= 14 and cf.Position.Y > -230 then
			local leaf = m:FindFirstChild("LeafA") or m:FindFirstChild("Petal") or m:FindFirstChildWhichIsA("MeshPart")
			if leaf then local c = leaf.Color
			table.insert(o, table.concat({ m.Name, r2(cf.X), r2(cf.Y - s.Y / 2), r2(cf.Z), r2(s.X), r2(s.Y), r2(s.Z), math.round(c.R * 255), math.round(c.G * 255), math.round(c.B * 255) }, " ")) end
		end
	end
	rest()
end end
_G.ABY = table.concat(o, "\\n")
return #o .. " " .. #_G.ABY
"""
NAMES = HEAD + """
local n, big = {}, {}
for _, root in roots do for _, p in root:QueryDescendants("MeshPart") do
	local m, s = p.Parent, p.Size
	local a = math.max(s.X, s.Y, s.Z)
	if m:IsA("Model") and not tree(m.Name) and p.Transparency < .5 and a >= 20 and s.X + s.Y + s.Z - a - math.min(s.X, s.Y, s.Z) >= 14 and p.Position.Y > -230 and not n[m] and seen(p) then n[m] = 1 big[m.Name] = big[m.Name] or { 0, #m:GetChildren(), m:GetExtentsSize(), root.Name } big[m.Name][1] += 1 end
	rest()
end end
local o = {}
for k, v in big do table.insert(o, string.format("%s %d개 조각%d %.0fx%.0fx%.0f %s", k, v[1], v[2], v[3].X, v[3].Y, v[3].Z, v[4])) end
table.sort(o)
return table.concat(o, " · ")
"""


def pull(st, code):
    n, size = map(int, st.run(code).strip().strip('"').split())
    s = "".join(st.run("return _G.ABY:sub(%d, %d)" % (i + 1, i + 60000)).strip('"').replace("\\n", "\n") for i in range(0, size, 60000))
    rows = [q for q in s.split("\n") if q]
    assert len(rows) == n, (len(rows), n)
    return rows


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    st = Studio()
    if "names" in sys.argv:
        print(st.run(NAMES))
    else:
        d = dict(parts=pull(st, PARTS), trees=pull(st, TREES))
        os.makedirs(OUT, exist_ok=True)
        json.dump(d, open(os.path.join(OUT, "things.json"), "w", encoding="utf-8"), ensure_ascii=False)
        print({k: len(v) for k, v in d.items()})
    st.close()
