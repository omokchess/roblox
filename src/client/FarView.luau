--!strict
--[[
	FarView — 먼 풍경(workspace.FarWorld, tools/far_land.py)을 켜고 끈다(2026-12-29).
	스트리밍 거리(1500) 밖의 땅과 나무는 이 화면에 없으므로 그 자리에 가볍게 구운 대륙을 보인다. 진짜가 와 있는 가까운 타일은 끈다.
	심연에 내려가 있을 때는 전부 끈다.
]]

local TILE = 500
local NEAR = { ["땅"] = 700, ["물건"] = 1150 } -- 타일 가운데가 이보다 가까우면 진짜가 있다(땅은 진짜보다 3 낮아 겹쳐도 안 보인다)

local FarView = {}

-- 켤까. 물건은 진짜와 겹치면 두 겹으로 보이니 더 멀리서만
function FarView.shown(kind: string, tile: Vector3, eye: Vector3): boolean
	if eye.Y < -900 then
		return false
	end
	local gap = (tile - eye) * Vector3.new(1, 0, 1)
	return gap.Magnitude > (NEAR[kind] or 700)
end

function FarView.Start()
	local far = workspace:WaitForChild("FarWorld", 60)
	if not far then
		return
	end
	local tiles: { { Part: BasePart, At: Vector3, On: boolean } } = {}
	local function add(p: Instance)
		if p:IsA("BasePart") then
			-- 원점이 타일 가운데로 맞춰진 메시라, 제 자리에서 타일을 도로 셈한다
			local at = p.Position
			local mid = Vector3.new((at.X // TILE + 0.5) * TILE, 0, (at.Z // TILE + 0.5) * TILE)
			p.Transparency = 1
			table.insert(tiles, { Part = p, At = mid, On = false })
		end
	end
	far.ChildAdded:Connect(add)
	for _, p in far:GetChildren() do
		add(p)
	end
	while true do
		local camera = workspace.CurrentCamera
		if camera then
			local eye = camera.CFrame.Position
			for _, t in tiles do
				local on = FarView.shown(t.Part.Name, t.At, eye)
				if on ~= t.On then
					t.On = on
					t.Part.Transparency = if on then 0 else 1
				end
			end
		end
		task.wait(0.4)
	end
end

return FarView
