# -*- coding: utf-8 -*-
"""far_land.py — 먼 풍경(2026-12-29): 스트리밍 거리(RADIUS) 밖의 대륙은 접속자에게 안 가므로, 그 자리에 가볍게 구운 대륙을 대신 보인다 → workspace.FarWorld (Surface 밖이라 다른 재는 도구에 안 걸린다)
땅 = continent_scan(scan_all.npy, 10 칸)의 높이와 빛깔을 네모로 묶고 벼랑 옆면은 심연 굽기(land.npz)의 옆면 빛깔로 · 나무와 집 = 자리와 크기만 닮은 상자 몇 개.
500 칸 타일마다 땅 하나 · 물건 하나. 가까우면 src/client/FarView.luau 가 끈다(편집 화면에서는 늘 안 보이게 투명도 1).
화산 큰칼 · 탑 · 세계수처럼 아주 큰 틀(BIG)은 상자로 흉내 내지 않고 진짜를 늘 보낸다(Persistent). 승강기 같은 탈것도 통째로(MOVE).

지역을 고친 뒤 다시(심연 다시 굽기 다음에):
  python tools/far_land.py 굽기 · blender -b -P models/abyss_kit.py -- 0 1 Far · python tools/import_fbx.py models/FarLand_*.fbx · python tools/kalodor_kit.py FarLand · python tools/far_land.py 놓기
geo_studio push 나 abyss_flip 만 했으면 표시만 다시: python tools/far_land.py 표시"""
import json
import os
import sys

import numpy as np

import continent_scan as C

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "abyss_out")
TILE, RADIUS, SINK = 500, 1500, 3
TREE = "^Oak_ ^Giant_ ^Birch_ ^Pine_ ^Palm_ ^Snow_Pine ^Snow_Birch ^V_Bloom_ ^Y_Cyp ^Y_Man ^Y_Dead".split()
SKIP = "^V_Root ^V_Vine ^V_Fw_In ^V_Pit ^V_Ceil".split()                      # 뿌리·덩굴·속은 멀면 안 보인다
COMMON = """
local TREE, SKIP = game.HttpService:JSONDecode('%s'), game.HttpService:JSONDecode('%s')
local function any(n, l) for _, p in l do if n:find(p) then return true end end return false end
local function big(m, s) return math.max(s.X, s.Y, s.Z) >= 60 and s.Y >= 25 and not any(m.Name, TREE) and not any(m.Name, SKIP) end
""" % (json.dumps(TREE), json.dumps(SKIP))
THINGS = """
local rows, n = {}, 0
for _, root in roots do for _, m in root:QueryDescendants("Model") do
	rest()
	local mesh, vol = nil, 0
	local leaf, trunk, lv = nil, nil, 0
	local lo, hi = Vector3.one * 1e9, Vector3.one * -1e9
	for _, p in m:GetChildren() do
		if p:IsA("MeshPart") and p.Transparency < .5 then
			local v = p.Size.X * p.Size.Y * p.Size.Z
			if v > vol then mesh, vol = p, v end
			if p.Name:find("^Wood") or p.Name:find("^Trunk") or p.Name:find("^Bk") then trunk = p
			else
				if v > lv then leaf, lv = p, v end
				lo, hi = lo:Min(p.Position - p.Size / 2), hi:Max(p.Position + p.Size / 2)
			end
		end
	end
	if not mesh then continue end
	local cf, s = m:GetBoundingBox()
	if s.Y < 12 or math.max(s.X, s.Z) < 8 or cf.Y < LOW or any(m.Name, SKIP) or big(m, s) or indoor(cf, s) or not seen(cf, s) then continue end
	local t = any(m.Name, TREE) and leaf ~= nil and trunk ~= nil
	local a, b = (if t then leaf else mesh).Color, (if trunk then trunk else mesh).Color
	local _, yaw = cf:ToEulerAnglesYXZ()
	if t then table.insert(rows, string.format("1,%.0f,%.0f,%.0f,%.0f,%.0f,%.0f,%.0f,%s,%s,0", lo.X, lo.Y, lo.Z, hi.X, hi.Y, hi.Z, cf.Y - s.Y / 2, a:ToHex(), b:ToHex()))
	else table.insert(rows, string.format("0,%.0f,%.0f,%.0f,%.0f,%.0f,%.0f,0,%s,%s,%.2f", cf.X, cf.Y, cf.Z, s.X, s.Y, s.Z, a:ToHex(), b:ToHex(), yaw)) end
end end
_G.FAR = table.concat(rows, ";")
return #_G.FAR
"""
BOX = np.array([[(-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)], [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)], [(1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1)], [(1, -1, 1), (1, -1, -1), (1, 1, -1), (1, 1, 1)], [(-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)]], float) / 2


def rects(key, ok, T):
    """같은 값 칸을 타일 안에서 큰 네모로"""
    done, out = ~ok, []
    for i in range(key.shape[0]):
        for j in np.flatnonzero(~done[i]):
            if done[i, j]:
                continue
            e, f = j + 1, i + 1
            while e < key.shape[1] and e % T and not done[i, e] and key[i, e] == key[i, j]:
                e += 1
            while f < key.shape[0] and f % T and not done[f, j:e].any() and (key[f, j:e] == key[i, j]).all():
                f += 1
            done[i:f, j:e] = True
            out.append((i, f, j, e))
    return out


def rock():
    """100 칸마다 벼랑 옆면의 빛깔(심연 굽기의 옆면을 넓이로 평균, 심연 빛깔 되돌림)"""
    d = np.load(os.path.join(OUT, "land.npz"))
    q, c = d["q"], d["c"].astype(float)
    n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    w = np.linalg.norm(n, axis=1)
    s = (np.abs(n[:, 1]) < .3 * w) & (w > 20) & (d["m"] != len(d["mats"]) - 1)
    m = q[s].mean(1)
    i, j = ((m[:, 0] - C.X0) // 100).astype(int).clip(0, 79), ((m[:, 2] - C.Z0) // 100).astype(int).clip(0, 99)
    c = np.clip((c[s] - np.array((58, 44, 92.)) * .07) / .7626, 0, 255)
    a, k = np.zeros((80, 100, 3)), np.zeros((80, 100))
    np.add.at(a, (i, j), c * w[s, None])
    np.add.at(k, (i, j), w[s])
    for _ in range(12):                                                       # 빈 칸은 이웃 빛깔
        if (k > 0).all():
            break
        e = k == 0
        a2, k2 = sum(np.roll(a, r, (0, 1)) for r in ((0, 1), (0, -1), (1, 0), (-1, 0))), sum(np.roll(k, r, (0, 1)) for r in ((0, 1), (0, -1), (1, 0), (-1, 0)))
        a[e], k[e] = a2[e], k2[e]
    return a / np.maximum(k, 1e-9)[..., None]


def land():
    a = C.load("all")
    y, c, ok = a["y"].astype(float), a["c"].astype(float), a["y"] > -230
    h = np.where(ok, np.round(y / 3), 0).astype(int)
    q = np.round(c / 24).astype(int)
    Q, col = [], []
    X, Z = lambda i: C.X0 + i * 10., lambda j: C.Z0 + j * 10.                 # noqa: E731
    for i, f, j, e in rects((h + 500) * 100000 + q[..., 0] * 400 + q[..., 1] * 20 + q[..., 2], ok, TILE // 10):
        v = h[i, j] * 3 - SINK
        Q.append([(X(i), v, Z(j)), (X(i), v, Z(e)), (X(f), v, Z(e)), (X(f), v, Z(j))])
        col.append(c[i:f, j:e].reshape(-1, 3).mean(0))
    R = rock()
    H = np.where(ok, h * 3 - SINK, -30)
    for ax, sg in ((0, 1), (0, -1), (1, 1), (1, -1)):
        low = np.roll(H, -sg, ax)
        g = ok & (H > low)
        k = (H + 500) * 5000 + low + 500
        k = k if ax == 0 else k.T
        g = g if ax == 0 else g.T
        for r in range(k.shape[0]):                                           # 벼랑 줄을 따라 이어 붙인다
            t = np.flatnonzero(g[r])
            if not len(t):
                continue
            cut = np.flatnonzero((np.diff(t) > 1) | (np.diff(k[r, t]) != 0) | (t[1:] % (TILE // 10) == 0)) + 1
            for s in np.split(t, cut):
                b, e = s[0], s[-1] + 1
                hi, lo = divmod(int(k[r, b]), 5000)
                hi, lo = hi - 500, lo - 500
                p = r + (sg > 0)
                if ax == 0:
                    v = [(X(p), lo, Z(b)), (X(p), lo, Z(e)), (X(p), hi, Z(e)), (X(p), hi, Z(b))]
                    cc = R[min(r // 10, 79), min(b // 10, 99)]
                else:
                    v = [(X(e), lo, Z(p)), (X(b), lo, Z(p)), (X(b), hi, Z(p)), (X(e), hi, Z(p))]
                    cc = R[min(b // 10, 79), min(r // 10, 99)]
                Q.append(v if sg < 0 else v[::-1])
                col.append(cc * (.94 if ax else 1))
    return np.array(Q, float), np.array(col)


def things():
    Q, col = [], []
    hexa = lambda s: np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], float)                        # noqa: E731

    def box(c, s, yaw, rgb, up=1.06):
        k, d = np.cos(yaw), np.sin(yaw)
        v = BOX * s
        Q.extend(np.stack([v[..., 0] * k + v[..., 2] * d, v[..., 1], -v[..., 0] * d + v[..., 2] * k], -1) + c)
        col.extend([np.clip(rgb * f, 0, 255) for f in (up, 1, .96, .92, .9)])
    for r in open(os.path.join(OUT, "far_things.txt"), encoding="utf-8").read().split(";"):
        r = r.split(",")
        v, a, b = np.array(r[1:8], float), hexa(r[8]), hexa(r[9])
        if r[0] == "1":                                                       # 나무: 줄기 하나, 잎 두 층
            lo, hi, s = v[:3], v[3:6], v[3:6] - v[:3]
            m = (lo + hi) / 2
            box(np.array((m[0], (v[6] + lo[1] + s[1] * .3) / 2, m[2])), np.array((max(1.5, s[0] * .09), max(1, lo[1] + s[1] * .3 - v[6]), max(1.5, s[2] * .09))), 0, b)
            box(np.array((m[0], lo[1] + s[1] * .33, m[2])), s * (.82, .42, .82), .3, a)
            box(np.array((m[0], lo[1] + s[1] * .72, m[2])), s * (.5, .42, .5), -.2, a * 1.05)
        else:
            box(v[:3], v[3:6] * (.86, .96, .86), float(r[10]), a)
    return np.array(Q, float), np.array(col)


def bake():
    from abyss_scan import HEAD
    from studio_run import Studio
    st = Studio()
    try:
        n = int(st.run(HEAD + COMMON + THINGS))
        s = "".join(st.run("return _G.FAR:sub(%d, %d)" % (i + 1, i + 90000)).strip().strip('"') for i in range(0, n, 90000))
        assert len(s) == n, (len(s), n)
        open(os.path.join(OUT, "far_things.txt"), "w", encoding="utf-8").write(s)
    finally:
        st.close()
    pack()


def pack():
    (Q, c), (T, k) = land(), things()
    m = np.repeat((0, 1), (len(Q), len(T)))
    q, c = np.concatenate([Q, T]), np.concatenate([c, k]).clip(0, 255)
    t = np.floor((q.mean(1)[:, [0, 2]] - (C.X0, C.Z0)) / TILE).astype(int)
    np.savez(os.path.join(OUT, "far.npz"), q=q.astype("f4"), c=np.round(c).astype("u1"), m=m.astype("u1"), t=t.astype("i2"), tri=np.zeros(len(q), bool), mats=np.array(["Land", "Thing"]), tile=TILE, top=0.)
    print("땅 네모 %d · 물건 네모 %d · 세모 %d · 타일 %d" % (len(Q), len(T), 2 * len(q), len(np.unique(t, axis=0))))


PUT = COMMON + """
local AT = game.HttpService:JSONDecode([==[%s]==])
local kit = game.ServerStorage.RomanKit
local old = workspace:FindFirstChild("FarWorld") if old then old:Destroy() end
local m = Instance.new("Model") m.Name, m.ModelStreamingMode = "FarWorld", Enum.ModelStreamingMode.Persistent
local n = 0
for name, at in AT do for _, p in kit[name]:GetChildren() do if p:IsA("MeshPart") then
	local q = p:Clone()
	q.CFrame = CFrame.new(at[1], 0, at[2]) * p.CFrame
	q.Name = if p.Name:find("Thing") then "물건" else "땅"
	q.Anchored, q.CanCollide, q.CanQuery, q.CanTouch, q.CastShadow, q.Locked, q.DoubleSided = true, false, false, false, false, true, false
	q.Color, q.Transparency, q.RenderFidelity = Color3.new(1, 1, 1), 1, Enum.RenderFidelity.Automatic
	q.Parent = m n += 1
	p.Parent = nil
end end kit[name]:Destroy() end
m.Parent = workspace
return "먼 풍경 " .. n
"""
MARK = COMMON + """
local P, bigs, parts = Enum.ModelStreamingMode.Persistent, 0, 0
for _, r in workspace.Surface:GetChildren() do if r.Name ~= "심연" then for _, k in r:QueryDescendants("Model") do
	if k:FindFirstChildWhichIsA("MeshPart") and big(k, k:GetExtentsSize()) and k:GetPivot().Y > -230 then
		k.ModelStreamingMode = P bigs += 1 parts += #k:QueryDescendants("BasePart")
	end
end end end
local move = 0
for _, tag in { "SnowMastLift", "StopLift", "SnowAirship", "LiftRoot", "MineCart" } do for _, d in game.CollectionService:GetTagged(tag) do
	local k = if d:IsA("Model") then d else d:FindFirstAncestorWhichIsA("Model")
	if k and k:IsDescendantOf(workspace) and k ~= workspace then k.ModelStreamingMode = P move += 1 parts += #k:QueryDescendants("BasePart") end
end end
for _, k in workspace.Surface["심연"]:GetChildren() do k.ModelStreamingMode = Enum.ModelStreamingMode.PersistentPerPlayer end      -- src/server/AbyssService.luau 가 내려가는 사람에게만 보낸다
workspace.StreamingMinRadius, workspace.StreamingTargetRadius = 256, %d
workspace.StreamOutBehavior = Enum.StreamOutBehavior.Opportunistic
return string.format("늘 보내는 큰 틀 %%d · 탈것 %%d (부품 %%d)", bigs, move, parts)
"""


def put(only=False):
    from studio_run import Studio
    d = json.load(open(os.path.join(HERE, "..", "models", "FarLand.json"), encoding="utf-8"))
    st = Studio()
    try:
        if not only:
            print(st.run(PUT % json.dumps({k: v["at"] for k, v in d.items() if k != "_skin"})))
        print(st.run(MARK % RADIUS))
    finally:
        st.close()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"굽기": bake, "싸기": pack, "놓기": put, "표시": lambda: put(True)}[sys.argv[1]]()
