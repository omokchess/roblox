# -*- coding: utf-8 -*-
"""door_play.py — 플레이로 들어가 한 지역의 건물 문을 모두 드나들어 본다: 문 앞에 서기 → 들어가기 → 안에 섰나 → 1인칭·바닥 → 나가기.
  python tools/door_play.py 평원2"""
import sys
import time

from studio_run import Studio

CODE = """local P = game.Players.LocalPlayer local o = {}
for _, d in game.CollectionService:GetTagged("BuildingDoor") do
	if d:IsDescendantOf(workspace.Surface["%s"]) and tostring(d.Position) == "%s" then
		local r, h = P.Character.HumanoidRootPart, P.Character.Humanoid
		local pr = d.DoorPrompt:FindFirstChildOfClass("ProximityPrompt")
		local function go()                                                                       -- 표시가 화면에 보여야 눌린다: 카메라를 문으로 돌린다
			game:GetService("RunService"):BindToRenderStep("ZZ", 3000, function()
				local at = d.DoorPrompt.WorldPosition
				workspace.CurrentCamera.CFrame = CFrame.lookAt(r.Position + Vector3.new(0, 2, 0) - (at - r.Position).Unit * 4, at)
			end)
			task.wait(0.5) pr:InputHoldBegin() task.wait(0.1) pr:InputHoldEnd()
			game:GetService("RunService"):UnbindFromRenderStep("ZZ") task.wait(1.5)
		end
		r.CFrame = d.CFrame * CFrame.new(0, 3 - d.Size.Y / 2, -5) task.wait(0.8)
		local a = d.CFrame:PointToObjectSpace(r.Position) go()
		local ins, b, f = P:GetAttribute("Indoors"), d.CFrame:PointToObjectSpace(r.Position), h.FloorMaterial.Name go()
		local out, c, g = P:GetAttribute("Indoors"), d.CFrame:PointToObjectSpace(r.Position), h.FloorMaterial.Name
		local ok = ins == d:GetAttribute("Label") and b.Z > 0 and f ~= "Air" and out == nil and c.Z < 0 and g ~= "Air" and math.abs(b.Y - c.Y) < 2.5
		table.insert(o, string.format("%%s %%s · 앞 (%%.1f %%.1f %%.1f) → 안 (%%.1f %%.1f %%.1f) %%s → 밖 (%%.1f %%.1f %%.1f) %%s", ok and "O" or "X", tostring(d:GetAttribute("Label")), a.X, a.Y, a.Z, b.X, b.Y, b.Z, f, c.X, c.Y, c.Z, g))
	end
end return table.concat(o, "\\n")"""

st = Studio()
try:
    st.play()
    names = st.run("""local o = {} for _, d in game.CollectionService:GetTagged("BuildingDoor") do
		if d:IsDescendantOf(workspace.Surface["%s"]) then table.insert(o, tostring(d.Position)) end end return table.concat(o, "|")""" % sys.argv[1], "Server").strip().split("|")
    r = []                                                                                   # 이름이 같은 문이 있어 자리로 가린다
    for n in names:                                                                          # 먼 곳은 흘려 받으므로 서버가 먼저 문 앞에 세운다
        st.run("""for _, d in game.CollectionService:GetTagged("BuildingDoor") do
			if d:IsDescendantOf(workspace.Surface["%s"]) and tostring(d.Position) == "%s" then
				local p = game.Players:GetPlayers()[1] p.Character:PivotTo(d.CFrame * CFrame.new(0, 3 - d.Size.Y / 2, -6)) end end task.wait(2.5)""" % (sys.argv[1], n), "Server")
        r.append(st.run(CODE % (sys.argv[1], n), "Client").strip() or "X 못 찾음 " + n)
        print(r[-1], flush=True)
    r = "\n".join(r)
    print("시작 자리", st.run("local p = game.Players:GetPlayers()[1] p:LoadCharacter() task.wait(3) local h = p.Character.Humanoid return tostring(p.Character:GetPivot().Position) .. ' ' .. h.FloorMaterial.Name", "Server"))
finally:
    st.tool("start_stop_play", is_start=False)
    st.close()
sys.exit("\nX" in "\n" + r)
