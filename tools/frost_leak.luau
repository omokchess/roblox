-- 설원 동굴 새는 곳 검사: 방마다 격자로 서서 사방으로 선을 쏜다. 아무것도 안 맞으면 밖이 보이는 틈, 아래로 안 맞으면 바닥 구멍
local top = workspace.Surface["설원동굴"]
local rp = RaycastParams.new()
rp.FilterType = Enum.RaycastFilterType.Include
rp.FilterDescendantsInstances = { top, workspace.Surface["R_설원3_터널"] }
local dirs = {}
for a = 0, 330, 30 do
	for _, e in { -20, 0, 25, 55 } do
		table.insert(dirs, CFrame.Angles(0, math.rad(a), 0) * CFrame.Angles(math.rad(e), 0, 0).LookVector)
	end
end
table.insert(dirs, Vector3.yAxis)
local n, hole, leak = 0, {}, {}
for _, f in top["몸"]["바닥과 천장"]:GetChildren() do
	if (f.Name == "동굴 바닥" or f.Name == "바위 턱") and f.Size.X > 4 and f.Size.Z > 4 then
		n += 1
		local at = f.Position + Vector3.new(0, f.Size.Y / 2 + 6, 0)
		if not workspace:Raycast(at, Vector3.new(0, -14, 0), rp) then
			table.insert(hole, tostring(at))
		end
		if n % 3 == 0 then
			for _, d in dirs do
				if not workspace:Raycast(at, d * 2500, rp) then
					table.insert(leak, string.format("(%d,%d,%d)→(%.1f,%.1f,%.1f)", at.X, at.Y, at.Z, d.X, d.Y, d.Z))
				end
			end
		end
	end
end
return string.format("선 자리 %d · 바닥 구멍 %d · 새는 선 %d\n", n, #hole, #leak) .. table.concat(hole, "\n", 1, math.min(5, #hole)) .. "\n" .. table.concat(leak, "\n", 1, math.min(25, #leak))
