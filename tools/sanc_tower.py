# -*- coding: utf-8 -*-
"""sanc_tower.py — 새 탑 꼭대기에서 도는 것: 푸른 코어 · 부서진 돌고리 셋 · 벽 조각 열넷(2026-12-28). 탑 몸통은 sanc_dress.tower 가 놓는다.

  python tools/sanc_tower.py      Surface.탑의성역3.탑빛 을 새로 세운다(geo_studio push 와 상관없이 남는다). 틀을 새로 가져왔으면 push 보다 먼저 돌린다(먼 거리 정밀도를 틀에 건다). 코어와 도는 스크립트는 옛 성역 보관분에서 베낀다"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import studio_run  # noqa: E402

# (틀, 도는 반지름, 도는 빠르기, 처음 각, 궤도 기울기, 제자리 돌기)
ORBIT = [("Ring_A", 0, 0, 0, 0, .10), ("Ring_B", 0, 0, 0, 0, -.07), ("Ring_C", 0, 0, 0, 0, .045),
         ("Chunk_A", 26, .11, .3, .5, .12), ("Chunk_B", 30, .10, 1.9, .5, -.15), ("Chunk_C", 27, .12, 3.6, .5, .10), ("Chunk_B", 33, .10, 5.0, .5, .14),
         ("Chunk_A", 88, .035, .4, .22, .05), ("Chunk_C", 94, .03, 1.3, .22, -.06), ("Chunk_B", 84, .036, 2.2, .22, .08), ("Chunk_A", 98, .028, 3.3, .22, -.05), ("Chunk_C", 90, .034, 4.1, .22, .06), ("Chunk_B", 96, .03, 5.3, .22, -.07),
         ("Chunk_C", 62, .05, .9, -.6, .07), ("Chunk_A", 65, .045, 2.6, -.6, -.06), ("Chunk_B", 63, .05, 4.4, -.6, .08)]
CODE = """
local SS, top = game:GetService("ServerStorage"), workspace.Surface["탑의성역3"]
local old = SS["탑의성역_옛것_20261228"]["Ruins2_탑의성역"].Tower
if top:FindFirstChild("탑빛") then top["탑빛"]:Destroy() end
local f = Instance.new("Folder") f.Name = "탑빛"
local at = CFrame.new(400, 657, -1467)
for _, m in SS.RomanKit:GetChildren() do                             -- 멀리서도 모양이 뭉개지지 않게(탑만)
	if m.Name:sub(1, 5) == "V_Tw_" then for _, p in m:GetDescendants() do if p:IsA("MeshPart") then p.RenderFidelity = Enum.RenderFidelity.Precise end end end
end
for _, n in { "Core", "CoreShell" } do local c = old[n]:Clone() c.CFrame = at c.Parent = f end
for _, l in f.Core:GetDescendants() do if l:IsA("Light") then l.Range, l.Brightness = 60, 2 end end
local o = Instance.new("Folder") o.Name = "Orbit" o.Parent = f
for i, r in game:GetService("HttpService"):JSONDecode(%s) do
	local src = SS.RomanKit["V_Tw_" .. r[1]]
	local m = Instance.new("Model") m.Name = r[1] .. i
	for _, p in src:GetDescendants() do if p:IsA("BasePart") and p.Transparency < 1 then local q = p:Clone() q.Anchored, q.CanCollide, q.CanQuery, q.CanTouch = true, false, false, false q.Parent = m end end
	m.WorldPivot = src:GetPivot()                                    -- 고리는 틀의 원점(고리 가운데)으로 돈다
	for k, v in { R = r[2], S = r[3], P = r[4], T = r[5], SP = r[6] } do m:SetAttribute(k, v) end
	local a = r[4]
	m:PivotTo(CFrame.new(at.Position + CFrame.Angles(r[5], 0, 0) * Vector3.new(math.cos(a) * r[2], 0, math.sin(a) * r[2])) * CFrame.Angles(i * .9, i * 1.7, i * .4))
	m.Parent = o
end
local s = old.Spin:Clone() s.Parent = f
f.Parent = top
local lo, hi = o:FindFirstChild("Ring_C3"):GetBoundingBox()
return #o:GetChildren() .. " 조각 · 고리 가운데 " .. tostring(lo.Position) .. " · 크기 " .. tostring(hi)
"""
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    st = studio_run.Studio()
    try:
        print(st.run(CODE % studio_run.quote(json.dumps(ORBIT))))
        print(st.run("local m=game.ServerStorage.RomanKit['V_Tw_Ring_A'] return m.ClassName..' '..tostring(m:GetPivot())"))
    finally:
        st.close()
