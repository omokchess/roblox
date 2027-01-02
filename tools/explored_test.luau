-- explored_test.luau — 걸어 본 땅(Explored) 점검: 표시한 둘레만 켜지고, 대륙 끝에서 안 넘치고, 이상한 저장은 빈 지도로
local loadShared = require("./lune_env")
local E = loadShared("Explored")
local P = loadShared("PlayerProfile")
local s = E.Mark(E.EMPTY, 40, 50, 4)
local n = 0
for z = 0, E.NZ - 1 do
	for x = 0, E.NX - 1 do
		if E.Has(s, x, z) then
			n += 1
			assert((x - 40) ^ 2 + (z - 50) ^ 2 <= 20, "둘레 밖이 켜짐")
		end
	end
end
assert(n == 69 and E.Has(s, 40, 50) and E.Mark(s, 40, 50, 4) == s and E.Clean(s) == s, "표시 " .. n)
local corner = E.Mark(E.EMPTY, 0, 0, 4)
assert(E.Has(corner, 0, 0) and not E.Has(corner, 79, 0) and not E.Has(corner, -1, 0), "끝에서 넘침")
assert(E.Mark(E.EMPTY, -30, 200, 4) == E.EMPTY, "대륙 밖")
assert(E.Clean(nil) == E.EMPTY and E.Clean("x") == E.EMPTY and E.Clean(string.rep("~", #s)) == E.EMPTY, "이상한 저장")
local profile = P.New()
profile.Slots[1].Seen = s
assert(P.Sanitize(profile).Slots[1].Seen == s and P.Migrate({ Version = 3, Account = {}, Slots = { { Name = "옛" } } }).Slots[1].Seen == E.EMPTY, "저장")
print("explored_test 통과")
