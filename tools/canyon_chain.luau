-- 사막 틀의 사슬 메시 바꾸기(2026-12-26): workspace.CanyonChain(models/canyon_chain.py) → RomanKit 과 이미 놓인 것 모두. 자리·배율 그대로
local new, kit = workspace.CanyonChain, game.ServerStorage.RomanKit
local o, src = nil, {}
for _, p in new:GetDescendants() do
	if p:IsA("BasePart") and p.Name:find("Origin_Marker") then o = p.Position end
end
for _, p in new:GetDescendants() do
	local n = p:IsA("MeshPart") and p.Name:match("^(Z_.+)_Brass$")
	if n then src[n] = { p, p.Position - o } end
end
local count = {}
local function swap(m)
	local s = src[m.Name]
	local b = s and m:FindFirstChild("Brass")
	if not b then return end
	local k = m:GetScale()
	b:ApplyMesh(s[1])
	b.Size = s[1].Size * k
	b.CFrame = m:GetPivot() * CFrame.new(s[2] * k)
	count[m.Name] = (count[m.Name] or 0) + 1
end
for _, m in kit:GetChildren() do swap(m) end
for _, m in workspace.Surface["사막협곡"]:GetDescendants() do
	if m:IsA("Model") then swap(m) end
end
new:Destroy()
return game:GetService("HttpService"):JSONEncode(count)
