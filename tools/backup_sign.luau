-- studio_backup.py 가 부른다: 디스크의 .rbxm 을 읽어 개수 | 종류마다 개수 | 자리·크기·빛깔의 합(스튜디오 쪽 sign 과 같은 식)
local fs, process, roblox = require("@lune/fs"), require("@lune/process"), require("@lune/roblox")
local got = roblox.deserializeModel(fs.readFile(process.args[1]))
assert(#got == 1)
local all, kinds, sum = got[1]:GetDescendants(), {}, 0
table.insert(all, got[1])
for _, d in all do
	kinds[d.ClassName] = (kinds[d.ClassName] or 0) + 1
	if d:IsA("BasePart") then
		local p, s, c = d.CFrame.Position, d.Size, d.Color
		sum += p.X * 3 + p.Y * 5 + p.Z * 7 + s.X * 11 + s.Y * 13 + s.Z * 17 + c.R * 19 + c.G * 23 + c.B * 29 + d.Transparency * 31
	end
end
local k = {}
for n, v in kinds do
	table.insert(k, n .. "=" .. v)
end
table.sort(k)
print(string.format("%d|%s|%.3f", #all, table.concat(k, ","), sum))
