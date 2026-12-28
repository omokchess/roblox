# -*- coding: utf-8 -*-
"""canyon_float.py — 사막에서 아무 데도 닿지 않고 떠 있는 것을 찾는다(2026-12-26). geo_float.py 와 달리 틀의 진짜 조각 크기를 Studio 에서 읽어 본다.
  python tools/canyon_float.py [틈 .2] [나온 폴더 canyon_out] [맵 이름 사막협곡]     (맵이 올라간 Studio 가 켜져 있어야 한다, 20초쯤)
  늪: python tools/canyon_float.py .2 mire_out 늪지대3"""
import collections
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import continent  # noqa: E402
from geo_float import touch  # noqa: E402
from studio_run import Studio  # noqa: E402

KITS = """local o, OFF = {}, Vector3.new(@DX@, @DY@, @DZ@)
for _, m in workspace.Surface["%s"]:GetDescendants() do
	if m:IsA("Model") and m.Name:match("^%%u%%l*_") then
		for _, p in m:GetDescendants() do
			if p:IsA("BasePart") and p.Transparency < 0.95 then
				table.insert(o, table.concat({ m.Name, tostring(m:GetPivot().Position), p.Size.X, p.Size.Y, p.Size.Z, (p.CFrame - OFF):GetComponents() }, "|"))
			end
		end
	end
end
return #o .. "\\n" .. table.concat(o, "\\n", math.min(#o + 1, %d), math.min(#o, %d))"""


def kits(place):
    (dx, dz), (st, out, a) = continent.of(place), (Studio(), [], 1)
    code = KITS.replace("@DX@", str(dx)).replace("@DZ@", str(dz)).replace("@DY@", str(continent.up(place)))
    try:
        while True:
            n, *rows = st.run(code % (place, a, a + 249)).strip().split("\n")
            out += [r.split("|") for r in rows if r.count("|") == 16]
            a += 250
            if a > int(n):
                assert len(out) == int(n), "틀 조각을 덜 읽었다 %d/%s" % (len(out), n)
                return out
    finally:
        st.close()


def main():
    gap, cell = float(sys.argv[1]) if sys.argv[1:] else .2, 16
    rows = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), (sys.argv[2:] or ["canyon_out"])[0], "parts.json"), encoding="utf-8"))
    box = [(np.array(r[6][:3], float), np.array(r[6][3:], float).reshape(3, 3), np.array(r[5], float) / 2 + gap / 2) for r in rows if r[7] < .95]
    name, up, last = [(r[0], r[1]) for r in rows if r[7] < .95], [], {}
    up.extend(range(len(box)))
    for k in kits((sys.argv[3:] or ["사막협곡"])[0]):
        v = [float(q) for q in k[2:]]
        i = last.setdefault((k[0], k[1]), len(box))                                          # 같은 소품의 조각은 한 몸
        up.append(i)
        box.append((np.array(v[3:6]), np.array(v[6:]).reshape(3, 3), np.array(v[:3]) / 2 + gap / 2))
        name.append(("틀", k[0]))
    ext, cen = np.array([np.abs(M) @ e for _, M, e in box]), np.array([c for c, _, _ in box])
    lo, hi = cen - ext, cen + ext
    axis = [abs(np.abs(M).max(0) - 1).max() < 1e-3 for _, M, _ in box]

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    grid = collections.defaultdict(list)
    for i in range(len(box)):
        a, b = np.floor(lo[i] / cell).astype(int), np.floor(hi[i] / cell).astype(int)
        for c in np.ndindex(*(b - a + 1)):
            grid[tuple(a + c)].append(i)
    for g in map(np.array, grid.values()):
        for n, i in enumerate(g[:-1]):
            o = g[n + 1:]
            for j in o[((lo[i] <= hi[o]) & (lo[o] <= hi[i])).all(1)]:
                a, b = root(i), root(j)
                if a != b and ((axis[i] and axis[j]) or touch(box[i], box[j])):
                    up[a] = b
    c = collections.defaultdict(list)
    for i in range(len(box)):
        c[root(i)].append(i)
    bad = sorted(c.values(), key=len, reverse=True)[1:]
    print("부품 %d · 떠 있는 무리 %d" % (len(box), len(bad)))
    for g in bad:
        print("  !", name[g[0]][0], " · ".join(sorted({name[i][1] for i in g})[:4]), cen[g].mean(0).round(1))
    return len(bad)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(1 if main() else 0)
