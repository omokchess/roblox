# -*- coding: utf-8 -*-
"""continent_scan.py — 대륙을 위에서 10 칸 간격으로 잰다(2026-12-28): 땅 높이 · 색 · 재질 · 어느 지역인가. 이음 땅과 심연이 읽는다.
  python tools/continent_scan.py          지역만(이음 땅 빼고) → scan_region.npz : land_build.py
  python tools/continent_scan.py all      전부 → scan_all.npz : abyss_flip.py
  python tools/continent_scan.py 그림      → scratch/scan_*.png"""
import base64
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
X0, Z0, NX, NZ, C = -4000, -5000, 800, 1000, 10
CODE = """
local P = RaycastParams.new() P.IgnoreWater = true P.FilterType = Enum.RaycastFilterType.Include
local top, all = {}, { workspace.Schneereich }
top[workspace.Schneereich] = 9
for _, c in workspace.Surface:GetChildren() do if c.Name ~= "심연" and c.Name ~= "밑 채움" and (%s or c.Name ~= "이음땅") then table.insert(all, c) end end
P.FilterDescendantsInstances = all
local ID = { ["이음땅"] = 1, ["평원2"] = 2, ["탑의성역3"] = 3, ["숲3"] = 4, ["사막협곡"] = 5, ["지열지대"] = 6, ["늪지대3"] = 7, ["광산2"] = 8 }
local rows = buffer.create(%d * %d * 9)
local o = 0
local SKIP = { ["물"] = true, ["늪물"] = true }
for x = %d, %d, 10 do for z = -5000, 4990, 10 do
	local at = Vector3.new(x + 5.3, 1200, z + 5.3)
	local y, part, wet = -999, nil, 0
	for _ = 1, 30 do
		local h = workspace:Raycast(at, Vector3.new(0, -1700, 0), P) if not h then break end
		local i = h.Instance
		if SKIP[i.Name] then wet = 1 end
		if h.Normal.Y > .7 and not SKIP[i.Name] and i.ClassName == "Part" and math.min(i.Size.X, i.Size.Z) > 5.5 and i.Transparency < .5 then y, part = h.Position.Y, i break end
		at = h.Position - Vector3.new(0, .3, 0)
	end
	buffer.writef32(rows, o, y)
	if part then
		local c, r = part.Color, part
		while r.Parent ~= workspace.Surface and r.Parent ~= workspace do r = r.Parent end
		buffer.writeu8(rows, o + 4, c.R * 255) buffer.writeu8(rows, o + 5, c.G * 255) buffer.writeu8(rows, o + 6, c.B * 255)
		buffer.writeu8(rows, o + 7, ((part.Material.Value / 16) // 1) %% 256)
		buffer.writeu8(rows, o + 8, (ID[r.Name] or 9) + wet * 16)
	end
	o += 9
end end
return buffer.tostring(game:GetService("EncodingService"):Base64Encode(rows))
"""


def scan(full):
    from studio_run import Studio
    st, out = Studio(), []
    try:
        for a in range(X0, X0 + NX * C, 80):
            s = st.run(CODE % ("true" if full else "false", 8, NZ, a, a + 70)).strip().strip('"')
            out.append(np.frombuffer(base64.b64decode(s), np.dtype([("y", "<f4"), ("c", "u1", 3), ("m", "u1"), ("r", "u1")])).reshape(8, NZ))
    finally:
        st.close()
    a = np.concatenate(out)
    if not full:                                                                             # 이음 땅은 들어 올리기 전 높이로 셈하고 마지막에 올린다
        from continent import LIFT
        up = dict(zip((2, 3, 4, 5, 6, 7, 8, 9), (LIFT[k] for k in ("평원", "탑의성역", "숲", "사막", "화산", "늪지대", "광산", "설원"))))
        for k, h in up.items():
            a["y"][(a["r"] % 16 == k) & (a["y"] > -900)] -= h
    return a


def load(name):
    return np.load(os.path.join(HERE, "scan_%s.npy" % name))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    full = "all" in sys.argv
    if "그림" not in sys.argv:
        a = scan(full)
        np.save(os.path.join(HERE, "scan_%s.npy" % ("all" if full else "region")), a)
        print("땅 칸", int((a["y"] > -900).sum()), "높이", a["y"][a["y"] > -900].min(), a["y"].max())
    else:
        from PIL import Image
        a = load("all" if full else "region")
        dst = sys.argv[-1]
        im = a["c"].astype(float).copy()
        y = a["y"]
        sh = np.clip(1 + (y - np.roll(y, 1, 0)) * .03 + (y - np.roll(y, 1, 1)) * .03, .55, 1.4)
        im *= sh[..., None]
        im[y < -900] = (52, 92, 116)
        Image.fromarray(np.clip(im, 0, 255).astype(np.uint8).transpose(1, 0, 2)).resize((NX * 2, NZ * 2), 0).save(dst)
