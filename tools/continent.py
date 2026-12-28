# -*- coding: utf-8 -*-
"""continent.py — 대륙 합치기(2026-12-28): 지역마다 옮긴 값(대륙 좌표 = 옛 좌표 + 값). 게임 쪽 같은 표: src/shared/Continent.luau
배치표·짓기 도구는 옛(섬) 좌표를 그대로 쓰고, 스튜디오에 올리거나 찍거나 걸을 때만 이 값을 더한다.
  python tools/continent.py        두 표가 같은지 본다
  python tools/continent.py edge   지역들의 땅 높이를 20 간격으로 재서 continent_edge.json 으로(이음 땅은 빼고 잰다 — land_build.py 가 읽는다)
  python tools/continent.py move   스튜디오에서 지역을 대륙 자리로 옮긴다(이미 옮긴 것은 건너뜀)"""
import os
import sys

OFF = {"설원": (2320, 236), "광산": (-1952, -600), "평원": (-2860, -1572), "탑의성역": (-552, 868), "숲": (4152, -2492), "사막": (-5252, 1216), "화산": (2852, 6092), "늪지대": (-3160, 1200)}
TOP = {"설원": ("설원4", "R_설원3", "R_설원3_지하", "R_설원3_터널", "R_설원3_장식"), "광산": ("광산2",), "평원": ("평원2",), "탑의성역": ("탑의성역3",), "숲": ("숲3",), "사막": ("사막협곡",), "화산": ("지열지대",), "늪지대": ("늪지대3",)}


def of(top):
    """Surface 폴더 이름 → 옮긴 값. 대륙 좌표로 바로 지은 것(이음 땅)은 0"""
    return next((OFF[k] for k, v in TOP.items() if top in v), (0, 0))


MOVE = """
local function shift(root, D)
	if root:GetAttribute("Continent") then return 0 end
	local parts, cfs, models = {}, {}, {}
	local function take(d)
		if d:IsA("BasePart") and not d:IsA("Terrain") then table.insert(parts, d) table.insert(cfs, d.CFrame + D)
		elseif d:IsA("Model") and not d.PrimaryPart then table.insert(models, { d, d.WorldPivot + D }) end
		for _, k in { "RoomCF", "OrigPivot", "P1", "P2", "P3", "P4", "P5", "P6" } do
			local v = d:GetAttribute(k)
			if typeof(v) == "Vector3" or typeof(v) == "CFrame" then d:SetAttribute(k, v + D) end
		end
		local c = d:GetAttribute("ChainPath")
		if c then
			local HS = game:GetService("HttpService")
			local p = HS:JSONDecode(c)
			p.x += D.X p.pin[2] += D.Z p.axis[2] += D.Z
			for _, s in p.segs do s[3] += D.Z if s[1] == "l" then s[5] += D.Z end end
			d:SetAttribute("ChainPath", HS:JSONEncode(p))
		end
	end
	take(root)
	for _, d in root:GetDescendants() do take(d) end
	for i = 1, #parts, 20000 do
		workspace:BulkMoveTo(table.move(parts, i, math.min(#parts, i + 19999), 1, {}), table.move(cfs, i, math.min(#cfs, i + 19999), 1, {}), Enum.BulkMoveMode.FireCFrameChanged)
	end
	for _, m in models do m[1].WorldPivot = m[2] end
	root:SetAttribute("Continent", D)
	return #parts
end
"""


def move():
    from studio_run import Studio
    st = Studio()
    try:
        for k, (dx, dz) in OFF.items():
            for t in TOP[k]:
                print(t, st.run(MOVE + "return shift(workspace.Surface['%s'], Vector3.new(%d, 0, %d))" % (t, dx, dz)).strip(), flush=True)
        dx, dz = OFF["설원"]                                                                  # 마을과, 설원에 흩어 둔 견본 조각(사용자 것 — 모양은 그대로)
        print("설원에 딸린 것", st.run(MOVE + """local n = 0
for _, m in workspace:GetChildren() do
	if m.Name == "Schneereich" or m.Name == "CallistoPreview" or m:IsA("BasePart") and not m:IsA("Terrain") and m.Position.X < -4000 and m.Position.X > -5480 and m.Position.Z < -3400 then n += shift(m, Vector3.new(%d, 0, %d)) end
end
return n""" % (dx, dz)))
    finally:
        st.close()


EDGE = """local P = RaycastParams.new() P.IgnoreWater = true P.FilterType = Enum.RaycastFilterType.Include
local all = {} for _, c in workspace.Surface:GetChildren() do if c.Name ~= "이음땅" then table.insert(all, c) end end P.FilterDescendantsInstances = all
local o = {}
for x = %d, %d, 20 do local r = {} for z = -5000, 4980, 20 do
	local at, y = Vector3.new(x + 10, 1100, z + 10), -99
	for _ = 1, 14 do
		local h = workspace:Raycast(at, Vector3.new(0, -1130, 0), P) if not h then break end
		local n = h.Instance.Name
		if h.Normal.Y > .7 and n ~= "물" and n ~= "늪물" and h.Instance.CanCollide and math.min(h.Instance.Size.X, h.Instance.Size.Z) > 3 and h.Position.Y < 130 then y = math.round(h.Position.Y) break end
		at = h.Position - Vector3.new(0, .3, 0)
	end
	table.insert(r, y) end table.insert(o, r) end
return game:GetService("HttpService"):JSONEncode(o)"""


def edge():
    import json
    from studio_run import Studio
    st, rows = Studio(), []
    for a in range(-4000, 4000, 1000):
        rows += json.loads(st.run(EDGE % (a, a + 980)))
    st.close()
    json.dump(rows, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "continent_edge.json"), "w"))
    print("칸", len(rows), "×", len(rows[0]), "땅", sum(v > -90 for r in rows for v in r))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    import re
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "shared", "Continent.luau"), encoding="utf-8").read()
    game = {n: (int(a), int(b)) for n, a, b in re.findall(r'Name = "(.+?)", Dx = (-?\d+), Dz = (-?\d+)', src)}
    assert game == OFF, "두 표가 다르다"
    print("두 표 같음", len(OFF))
    if sys.argv[1:] == ["move"]:
        move()
    if sys.argv[1:] == ["edge"]:
        edge()
