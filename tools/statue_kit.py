# -*- coding: utf-8 -*-
"""statue_kit.py — 새 조각상(models/statues_*.py → Statues?.fbx/.json)을 틀로 가른다. (2026-12-23)
  python tools/import_fbx.py models/StatuesA.fbx && python tools/statue_kit.py StatuesA [담을 곳, 기본 RomanKit]
메시 이름 = ST_<틀>_<재질><번호>, 원점 표지 StatOrigin_Marker. 부딪힘은 json 의 안 보이는 상자. 블렌더 (x, y, z) = 로블록스 (-x, z, y)."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from studio_run import Studio  # noqa: E402

BODY = """
local D = game:GetService("HttpService"):JSONDecode([==[%s]==])
local kit = game.ServerStorage[D.kit]
local imp = assert(workspace:FindFirstChild(D.import), "가져온 모델이 없다 " .. D.import)
local marker = assert(imp:FindFirstChild("StatOrigin_Marker", true), "원점 표지가 없다")
local o, models, out = marker.Position, {}, {}
for name, d in D.data do
	local m = Instance.new("Model")
	m.Name, models[name] = name, m
	for _, b in d.boxes do
		local p = Instance.new("Part")
		p.Name, p.Transparency, p.Anchored, p.CastShadow, p.CanTouch = "막이", 1, true, false, false
		p.Size, p.CFrame = Vector3.new(b[4], b[6], b[5]), CFrame.new(-b[1], b[3], b[2]) * CFrame.Angles(0, math.rad(b[7] or 0), 0)
		p.Parent = m
	end
end
for _, p in imp:GetDescendants() do
	if p:IsA("BasePart") and p ~= marker then
		local name, key = p.Name:match("^ST_(.+)_(%%a+)%%d*$")
		local m, s = assert(models[name], "모르는 틀 " .. p.Name), assert(SKIN[key], "모르는 재질 " .. p.Name)
		p.CFrame -= o
		p.Name, p.Color, p.Material, p.Anchored = key, s[1], s[2], true
		p.CanCollide, p.CanQuery, p.CanTouch = false, false, false
		p.CollisionFidelity, p.RenderFidelity = Enum.CollisionFidelity.Box, Enum.RenderFidelity.Automatic
		p.Parent = m
	end
end
for name, m in models do
	local old = kit:FindFirstChild(name)
	if old then old:Destroy() end
	m.WorldPivot = CFrame.new()
	m.Parent = kit
	out[#out + 1] = name .. " " .. tostring(m:GetExtentsSize())
end
imp:Destroy()
return "표지 " .. tostring(marker.Size) .. " · " .. table.concat(out, ", ")
"""


def main(name, kit="RomanKit"):
    lib = open(os.path.join(HERE, "Roman_Kit.luau"), encoding="utf-8").read()
    skin = re.search(r"local SKIN = \{.*?\n\}", lib, re.S).group(0)
    data = json.load(open(os.path.join(HERE, "..", "models", name + ".json"), encoding="utf-8"))
    head = "local RGB, M = Color3.fromRGB, Enum.Material\n" + skin
    st = Studio()
    try:
        print(st.run(head + BODY % json.dumps({"kit": kit, "import": name, "data": data}, ensure_ascii=False)))
    finally:
        st.close()


if __name__ == "__main__":
    main(*sys.argv[1:])
