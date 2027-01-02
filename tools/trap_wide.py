# -*- coding: utf-8 -*-
"""trap_wide.py — 넓은 구덩이 찾기(trap_scan.py 의 짝). 대륙을 4 칸으로 재되 다리·굴 밑까지 네 층을 재서, 대륙 한가운데로 걸어 돌아올 수 없는 넓은 땅을 찾는다(2027-01-02).
  블렌더 파이썬으로:  tools/trap_wide.py 재기 찾기   → %TEMP%/wide_h.npy · wide.json (재기 7분)
  확인 = 1 칸 자료(trap_scan 재기)와 여기 둘 다 못 나온다고 한 곳만 실제 몸으로 걸어 보고, 갇히는 곳을 trap_ok.json 에 적는다 → trap_fill.py
  밑확인 = 지붕 밑(지하 · 굴 · 던전)의 못 나온다고 한 자리를 그 층 높이에서 걸어 본다 → 갇히는 곳을 적기만 한다"""
import base64
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trap_scan import NONE, NX, NZ, S, TMP, UP, X0, Z0  # noqa: E402

C, K, T = 4, 4, 400
SCAN = """local function params(water, hitc) local p = RaycastParams.new() p.RespectCanCollide, p.IgnoreWater, p.FilterType = true, not water, Enum.RaycastFilterType.Exclude p.FilterDescendantsInstances = { workspace.Surface:FindFirstChild("심연") } return p end
local wet, dry, ES, out = params(true), params(false), game:GetService("EncodingService"), {}
for _, t in { %s } do
	local b, n = buffer.create(%d), 0
	for x = t[1], t[1] + 396, 4 do for z = t[2], t[2] + 396, 4 do
		local at, k, first = Vector3.new(x + 2.03, 1500, z + 2.03), 0, true
		for _ = 1, 14 do
			local h = workspace:Raycast(at, Vector3.new(0, -400 - at.Y, 0), wet)
			if not h then break end
			local y, water = h.Position.Y, h.Material == Enum.Material.Water
			local ok = first
			if not first then                                                                  -- 위로 쏘아 5 넘게 비고 천장 밑면에 닿으면 진짜 빈 층(돌 속이면 밑면이 안 맞는다)
				local u = workspace:Raycast(h.Position + Vector3.new(0, .2, 0), Vector3.new(0, 1500, 0), dry)
				ok = u ~= nil and u.Distance >= 5
			end
			first = false
			if ok then buffer.writei16(b, (n * 4 + k) * 2, math.round((y - (water and 2 or 0)) * 16)) k += 1 if k == 4 then break end end
			if water then break end
			at = h.Position - Vector3.new(0, .1, 0)
		end
		for i = k, 3 do buffer.writei16(b, (n * 4 + i) * 2, -30000) end
		n += 1
	end end
	table.insert(out, buffer.tostring(ES:Base64Encode(ES:CompressBuffer(b, Enum.CompressionAlgorithm.Zstd, 9))))
end
return table.concat(out, "\\n")"""


def flood(H, seed, back):
    """칸·층 그래프에서 퍼지기"""
    seen, up = seed.copy(), int(UP * S)
    f = np.argwhere(seen)
    h = H.astype(np.int32)
    while len(f):
        nxt = []
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            i, k = f[:, 0] + d[0], f[:, 1] + d[1]
            ok = (i >= 0) & (i < H.shape[0]) & (k >= 0) & (k < H.shape[1])
            i, k, y = i[ok], k[ok], h[f[ok, 0], f[ok, 1], f[ok, 2]]
            for l in range(K):
                b = h[i, k, l]
                m = (b > NONE) & ((y - b if back else b - y) <= up) & ~seen[i, k, l]
                # 아래층으로 내려가려면 그 위 천장이 지금 선 높이보다 높아야 한다(다리 위에서 다리 밑으로 꺼지지 않게). 거꾸로도 같다
                if l:
                    m &= h[i, k, l - 1] > (b if back else y) + (0 if back else 3 * S)
                seen[i[m], k[m], l] = True
                nxt.append(np.stack([i[m], k[m], np.full(m.sum(), l)], 1))
        f = np.concatenate(nxt)
        q = np.unique(f[:, 0].astype(np.int64) * 65536 * K + f[:, 1] * K + f[:, 2])                # 두 층에서 같은 칸에 닿은 겹침을 뺀다(안 빼면 끝없이 불어난다)
        f = np.stack([q // (65536 * K), q % (65536 * K) // K, q % K], 1)
    return seen


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    f = os.path.join(TMP, "wide_h.npy")
    if "재기" in sys.argv:
        import zstandard
        from studio_run import Studio
        st, H = Studio(), np.full((NX // C, NZ // C, K), NONE, np.int16)
        tiles = [(x, z) for x in range(X0, X0 + NX, T) for z in range(Z0, Z0 + NZ, T)]
        m = T // C
        try:
            for n in range(0, len(tiles), 5):
                part = tiles[n:n + 5]
                for (x, z), v in zip(part, st.run(SCAN % (", ".join("{ %d, %d }" % t for t in part), m * m * K * 2)).split("\n"), strict=True):
                    a, b = (x - X0) // C, (z - Z0) // C
                    H[a:a + m, b:b + m] = np.frombuffer(zstandard.ZstdDecompressor().decompress(base64.b64decode(v), m * m * K * 2), "<i2").reshape(m, m, K)
                if n % 100 == 0:
                    print(n, len(tiles), flush=True)
        finally:
            st.close()
        np.save(f, H)
    if "찾기" in sys.argv:
        from geo_traps import label
        H = np.load(f)
        seed = np.zeros(H.shape, bool)
        a, b = (-300 - X0) // C, (700 - Z0) // C                                            # 마른 들 역참
        seed[a - 2:a + 3, b - 2:b + 3, 0] = True
        home = flood(H, seed, True)
        go = flood(H, home, False)
        bad = (H > NONE) & ~home & go
        rows = []
        for g in label(bad.any(2)):
            i, k = np.unravel_index(g, bad.shape[:2])
            y = H[i, k][bad[i, k]] / S
            rows.append([int(np.median(i)) * C + X0, int(np.median(k)) * C + Z0, len(g) * C * C, float(y.min()), float(y.max()), g.tolist()])
        rows.sort(key=lambda r: -r[2])
        json.dump(rows, open(os.path.join(TMP, "wide.json"), "w"))
        print("돌아오는 칸 %d · 못 돌아오는 칸 %d · 묶음 %d" % (home.sum(), bad.sum(), len(rows)))
        for r in rows[:60]:
            print(r[:5], end=" ")
    if "확인" in sys.argv:
        import trap_scan as T1
        from geo_traps import label
        from studio_run import Studio
        h0 = np.load(os.path.join(TMP, "trap_h.npy"))
        h = T1.body(h0)
        seed = np.zeros(h.shape, bool)
        a, b = -300 - X0, 700 - Z0
        seed[a - 10:a + 10, b - 10:b + 10] = abs(h[a - 10:a + 10, b - 10:b + 10] - np.median(h[a - 10:a + 10, b - 10:b + 10])) < 32
        home = T1.flood(h, seed, True)
        bad = (h > NONE) & ~home & T1.flood(h, home, False)
        w = np.zeros((NX // C, NZ // C), bool)
        for r in json.load(open(os.path.join(TMP, "wide.json"))):
            w.ravel()[r[5]] = True
        both = bad.reshape(NX // C, C, NZ // C, C).mean((1, 3)) > .5
        st, rows, walk = Studio(), [], T1.WALK.replace("i < 20000", "i < 90000")
        try:
            for g in label(both & w):
                if len(g) < 6:
                    continue
                i, k = np.unravel_index(g, w.shape)
                n = np.argsort(abs(i - np.median(i)) + abs(k - np.median(k)))[0]
                x, z = int(i[n]) * C + 1, int(k[n]) * C + 1
                q = dict(b=[x + X0 - 90, x + X0 + 90, z + Z0 - 90, z + Z0 + 90], s=[[x + X0, z + Z0, float(h0[x, z]) / S]])
                v = st.run(walk % json.dumps([q])).split("|")
                if v[0] != "갇힘":
                    continue
                one = np.zeros(h.shape, bool)
                one[x, z] = True
                one = T1.flood(h, one, False)                                                # 그 자리에서 닿는 곳 전부 = 구덩이
                edge = np.zeros(h.shape, bool)
                for d, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
                    edge |= np.roll(one, d, ax)
                f = np.flatnonzero(one)
                rim = float(h[edge & ~one].min()) / S
                rows.append([x + X0, z + Z0, float(h.ravel()[f].min()) / S, rim, len(f), f.tolist() if len(f) < 40000 else [], *v])
                print(rows[-1][:5], v)
        finally:
            st.close()
        json.dump([r for r in rows if r[5]], open(os.path.join(TMP, "trap_ok.json"), "w", encoding="utf-8"), ensure_ascii=False)
    if "밑확인" in sys.argv:
        import trap_scan as T1
        from geo_traps import label
        from studio_run import Studio
        H = np.load(f)
        seed = np.zeros(H.shape, bool)
        a, b = (-300 - X0) // C, (700 - Z0) // C
        seed[a - 2:a + 3, b - 2:b + 3, 0] = True
        home = flood(H, seed, True)
        bad = (H > NONE) & ~home
        ask = []
        for l in range(1, K):                                                                # 층마다 묶음 하나에 세 곳까지
            for g in label(bad[:, :, l]):
                i, k = np.unravel_index(g, bad.shape[:2])
                for n in {0, len(g) // 2, len(g) - 1}:
                    x, z, y = int(i[n]) * C + X0 + 1.5, int(k[n]) * C + Z0 + 1.5, float(H[i[n], k[n], l]) / S
                    ask.append(dict(b=[x - 30, x + 30, z - 30, z + 30], s=[[x, z, y]]))
        st, got = Studio(), []
        try:
            for n in range(0, len(ask), 100):
                got += [v.split("|") for v in st.run(T1.WALK % json.dumps(ask[n:n + 100])).split("\n")]
        finally:
            st.close()
        print("지붕 밑 자리", len(ask), {s: sum(v[0] == s for v in got) for s in ("갇힘", "나감", "안 들어감")})
        for q, v in zip(ask, got):
            if v[0] == "갇힘":
                print([round(c) for c in q["s"][0]], v[1:])
