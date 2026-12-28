"""snow_mound.py — 설원 마을 둔덕(Town3.바위)의 가지런한 계단을 덩어리 바위로 바꾼다(2026-12-28 "계단으로 대충 때운 곳도 자연스럽게 지형 느낌으로").
자리와 높이는 손으로 놓은 옛 둔덕 그대로다(tools/snow_mounds.json = 옛 부품). 얕은 단은 버리고 크기가 다른 바위를 높은 곳부터 앉힌다.
python tools/snow_mound.py        옛 부품은 ServerStorage.설원_옛것_20261228.둔덕계단 으로"""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
G0, C = 58.6, 4
SIZE = [(16, 10), (10, 16), (14, 14), (22, 12), (9, 9), (12, 20), (10, 12), (18, 16)]
TONE = ["58615f", "5d6664", "525b59", "646d6b"]


def field(rows):
    h = {}
    for s, x, y, z, w, t, d, *_ in rows:
        for i in range(math.ceil((x - w / 2) / C), math.floor((x + w / 2) / C) + 1):
            for k in range(math.ceil((z - d / 2) / C), math.floor((z + d / 2) / C) + 1):
                h[i, k] = max(h.get((i, k), 0), y + t / 2 - G0)
    return h


def rocks(name, rows):
    """[x, 윗면, z, 폭, 깊이, 기울기 rx, rz, 색]"""
    R, h, left, out = random.Random("둔덕" + name), field(rows), None, []
    left = {c for c, v in h.items() if v > 6}
    while left:
        i, k = max(left, key=lambda c: (round(h[c]), -c[0] * 7 % 13, c))
        w, d = R.choice(SIZE)
        w, d = round(w / C / 2), round(d / C / 2)
        i, k = i + R.randint(-w + 1, w - 1), k + R.randint(-d + 1, d - 1)
        cells = [(a, b) for a in range(i - w, i + w + 1) for b in range(k - d, k + d + 1)]
        ok = [c for c in cells if c in h]
        x0, x1, z0, z1 = min(c[0] for c in ok), max(c[0] for c in ok), min(c[1] for c in ok), max(c[1] for c in ok)      # 옛 둔덕 밖으로 나가지 않는다
        got = [c for c in cells if c in left and x0 <= c[0] <= x1 and z0 <= c[1] <= z1]
        if not got:
            continue
        v = sum(h[c] for c in got) / len(got)
        top = v * R.uniform(.62, 1.3) + max(0, v - 10) * .5                                          # 이웃끼리 높이가 크게 어긋나 단으로 읽히지 않는다
        left -= set(got)
        W, D = (x1 - x0) * C + 3 + R.uniform(0, 2), (z1 - z0) * C + 3 + R.uniform(0, 2)
        out.append([(x0 + x1) / 2 * C, top, (z0 + z1) / 2 * C, W, D, R.uniform(-6, 6), R.uniform(-6, 6), R.choice(TONE)])
    return out


LUA = '''
local rows = game:GetService("HttpService"):JSONDecode([==[%s]==])
local town = workspace.Schneereich["마을"].Town3
local f, old = town["바위"], game:GetService("ServerStorage")["설원_옛것_20261228"]
local keep = old:FindFirstChild("둔덕계단")
if not keep then
	keep = Instance.new("Folder") keep.Name = "둔덕계단" keep.Parent = old
	for _, p in f:GetChildren() do p.Parent = keep end
end
f:ClearAllChildren()
local function part(n, size, cf, mat, col)
	local p = Instance.new("Part") p.Name, p.Size, p.CFrame, p.Material, p.Color = n, size, cf, mat, col
	p.Anchored, p.TopSurface, p.BottomSurface = true, 0, 0 p.Parent = f
end
for i, r in rows do
	local cf = CFrame.new(r[1], 58.6 + r[2], r[3]) * CFrame.Angles(math.rad(r[6]), 0, math.rad(r[7]))
	part("둔덕 바위", Vector3.new(r[4], r[2] + 5, r[5]), cf * CFrame.new(0, -(r[2] + 5) / 2, 0), Enum.Material.Slate, Color3.fromHex(r[8]))
	part("둔덕 눈", Vector3.new(r[4] + .5, 1.1, r[5] + .5), cf * CFrame.new(0, .45 + i %% 4 * .06, 0), Enum.Material.Snow, Color3.fromHex("ecf0f6"))
end
-- 옛 단 위에 얹혀 있던 얇은 돌은 함께 치우고, 나무는 새 바위 위에 다시 앉힌다
local rp = RaycastParams.new() rp.FilterType = Enum.RaycastFilterType.Include
rp.FilterDescendantsInstances = { f, workspace.Surface["R_설원3"], workspace.Surface["설원4"]["땅"], town["판"] }
local gone, seat = 0, 0
local function under(p) local r = workspace:Raycast(Vector3.new(p.X, 160, p.Z), Vector3.new(0, -200, 0), rp) return r end
local lift = keep:FindFirstChild("얹힌 돌") or Instance.new("Folder") lift.Name = "얹힌 돌" lift.Parent = keep
for _, p in town["돌"]:GetDescendants() do
	if p:IsA("BasePart") and p.Position.Y - p.Size.Y / 2 > 59.6 then
		local r = under(p.Position)
		if r and (r.Instance.Parent == f or p.Position.Y - p.Size.Y / 2 > r.Position.Y + 1.2) and not p.Name:find("눈") then p.Parent = lift gone += 1 end
	end
end
for _, p in town["돌"]:GetDescendants() do
	if p:IsA("BasePart") and p.Name:find("눈") then
		local near = workspace:GetPartBoundsInBox(p.CFrame * CFrame.new(0, -p.Size.Y / 2 - .3, 0), Vector3.new(p.Size.X * .6, .5, p.Size.Z * .6))
		if #near == 0 or (#near == 1 and near[1] == p) then p.Parent = lift gone += 1 end
	end
end
local names = {}
for _, m in workspace:GetDescendants() do
	if m:IsA("Model") and (m.Name:find("^Snow_") or m.Name:find("Pine") or m.Name:find("Tree")) and not m:FindFirstAncestorWhichIsA("Model") == false then
		local cf, s = m:GetBoundingBox()
		if cf.X > -3050 and cf.X < -2150 and cf.Z > -3790 and cf.Z < -3290 then
			local r, y = under(cf.Position), cf.Y - s.Y / 2
			if r and math.abs(r.Position.Y - y) > 1.5 and r.Instance.Parent == f then m:PivotTo(m:GetPivot() + Vector3.new(0, r.Position.Y - y - .6, 0)) seat += 1 names[m.Name] = (names[m.Name] or 0) + 1 end
		end
	end
end
return `바위 {#rows} · 치운 돌 {gone} · 다시 앉힌 나무 {seat} ` .. game:GetService("HttpService"):JSONEncode(names)
'''


if __name__ == "__main__":
    g = json.load(open(os.path.join(HERE, "snow_mounds.json")))
    out = [[round(v, 2) if isinstance(v, float) else v for v in r] for n in sorted(g) for r in rocks(n, g[n])]
    for n in g:                                                                                   # 자기 점검: 옛 자리를 벗어나지 않는다
        x0, x1 = min(a[1] - a[4] / 2 for a in g[n]) - 5, max(a[1] + a[4] / 2 for a in g[n]) + 5
        assert all(x0 <= r[0] - r[3] / 2 and r[0] + r[3] / 2 <= x1 for r in rocks(n, g[n])), n
    print(len(out), {n: len(rocks(n, g[n])) for n in g})
    if "dry" not in sys.argv:
        import studio_run
        st = studio_run.Studio()
        print(st.run(LUA % json.dumps(out)))
        st.close()
