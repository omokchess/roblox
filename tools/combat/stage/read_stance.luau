--[[ 애니메이션 플레이스 사본에서 "Stance 기본자세" 를 읽어 tools/combat/stage/stance.json 으로(2026-12-26).
  lune run tools/combat/stage/read_stance.luau <플레이스 사본>
  값 = MotionImport 와 같은 뜻의 {x, y, z, qx, qy, qz, qw}: 관절은 캐릭터 공간 회전, W·O 는 모터 Transform ]]
local fs, roblox, serde = require("@lune/fs"), require("@lune/roblox"), require("@lune/serde")
local CF = roblox.CFrame
local g = roblox.deserializePlace(fs.readFile(require("@lune/process").args[1]))
local R0 = CF.new(0, 0, 0, -1, 0, 0, 0, 0, 1, 0, 1, 0)
local RR = CF.new(0, 0, 0, 0, 0, 1, 0, 1, 0, -1, 0, 0)
local LL = CF.new(0, 0, 0, 0, 0, -1, 0, 1, 0, 1, 0, 0)
local C = { Torso = { "Root", R0 }, Head = { "Head", R0 }, ["Right Arm"] = { "RArm", RR }, ["Left Arm"] = { "LArm", LL }, ["Right Leg"] = { "RLeg", RR }, ["Left Leg"] = { "LLeg", LL }, GripW = { "W", CF.new() }, GripO = { "O", CF.new() } }
local out = {}
for _, rig in g:GetService("Workspace").Rigs:GetChildren() do
	local s = rig:FindFirstChild("AnimSaves")
	for _, seq in if s then s:GetChildren() else {} do
		if not seq.Name:find("^Stance") then
			continue
		end
		local pose = {}
		for _, p in seq:GetChildren()[1]:GetDescendants() do
			local c = p:IsA("Pose") and C[p.Name]
			if c then
				local cf = c[2] * p.CFrame * c[2]:Inverse()
				local x, y, z, m00, m01, m02, m10, m11, m12, m20, m21, m22 = cf:GetComponents()
				pose[c[1]] = { x, y, z, m00, m01, m02, m10, m11, m12, m20, m21, m22 }
			end
		end
		out[rig.Name] = pose
	end
end
fs.writeFile("tools/combat/stage/stance.json", serde.encode("json", out, false))
print("읽음")
