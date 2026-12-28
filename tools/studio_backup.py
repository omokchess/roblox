# -*- coding: utf-8 -*-
"""studio_backup.py — ServerStorage 의 옛 백업 폴더를 컴퓨터의 .rbxm 파일로 옮긴다(2026-12-29: 서버가 켜질 때 안 쓰는 옛 맵 20만 개까지 읽어 접속이 안 됐다).
  python tools/studio_backup.py 뽑기            NAMES 전부 → backup/studio_옛것/<이름>.rbxm. 디스크의 파일을 도로 읽어 개수·종류·자리를 원본과 맞춰 본다(스튜디오는 안 바뀐다)
  python tools/studio_backup.py 빼기            맞춰 본 것(확인.json)만 스튜디오에서 뺀다
  python tools/studio_backup.py 되돌리기 <이름>   파일을 ServerStorage 로 도로 넣는다"""
import base64
import json
import os
import subprocess
import sys

from studio_run import Studio

HERE = os.path.dirname(os.path.abspath(__file__))
LUNE = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Lune.Lune_Microsoft.Winget.Source_8wekyb3d8bbwe\lune.exe")
DIR = os.path.join(HERE, "..", "backup", "studio_옛것")
DONE = os.path.join(DIR, "확인.json")
NAMES = """설원_옛것_20261228 평원숲_옛것_20261228 TerrainBackup 늪_옛것_20261227 Snow_Town2_Backup 화산_옛것_20261223 Jeolhwa_Shrink Jeolhwa_Removed 탑의성역_옛것_20261228
ZFight_OldKits_20261024 Jeolhwa_v2_backup 사막_옛것_20261226 탑의성역_옛것 Snow_Old ZFight_OldKits Snow_HQ_Backup 광산_옛것_20261227 Snow_Field4_Backup ForestOldKit BeforeBlockWorldGeneratedFlora
Snow_Rooms_Old Jeolhwa_ClearedFlora Snow_HQ_Backup_1130 Snow_Casino_Backup Snow_Obs_Backup_1130 Snow_CasinoPit_Backup Snow_Casino_Backup_1130 Snow_Obs_Backup Snow_Obs_Backup_1207 Swamp_Swapped
조각상_옛것_20261223 Ramps_옛것 Snow_SelRuin_Old 설원지하_옛것_20261229""".split()                       # 사용자가 만든 것(사용자가만든것_보관 · UserMadeBackup · RBX_ANIMSAVES · Eclipse)과 틀(…Kit)은 그대로 둔다
SIGN = """
local function sign(root)                        -- 개수 · 종류마다 개수 · 자리와 크기와 빛깔의 합
	local all, kinds, sum = root:GetDescendants(), {}, 0
	table.insert(all, root)
	for _, d in all do
		kinds[d.ClassName] = (kinds[d.ClassName] or 0) + 1
		if d:IsA("BasePart") then
			local p, s, c = d.Position, d.Size, d.Color
			sum += p.X * 3 + p.Y * 5 + p.Z * 7 + s.X * 11 + s.Y * 13 + s.Z * 17 + c.R * 19 + c.G * 23 + c.B * 29 + d.Transparency * 31
		end
	end
	local k = {} for n, v in kinds do table.insert(k, n .. "=" .. v) end table.sort(k)
	return #all, table.concat(k, ","), sum
end
"""


CHUNK = 72000                                    # 연결이 한 번에 돌려주는 글자가 10만까지


def pull(st, q):
    n = int(st.run('_G.bk = game:GetService("SerializationService"):SerializeInstancesAsync({ game.ServerStorage[%s] }) return buffer.len(_G.bk)' % q))
    out = []
    for a in range(0, n, CHUNK):
        k = min(CHUNK, n - a)
        out.append(base64.b64decode(st.run('local c = buffer.create(%d) buffer.copy(c, 0, _G.bk, %d, %d) return buffer.tostring(game:GetService("EncodingService"):Base64Encode(c))' % (k, a, k)).strip().strip('"')))
        assert len(out[-1]) == k
    st.run("_G.bk = nil")
    return b"".join(out)


def push(st, data):
    st.run("_G.bk = buffer.create(%d)" % len(data))
    for a in range(0, len(data), CHUNK):
        st.run('local b = game:GetService("EncodingService"):Base64Decode(buffer.fromstring("%s")) buffer.copy(_G.bk, %d, b)' % (base64.b64encode(data[a:a + CHUNK]).decode(), a))
    return st.run('local g = game:GetService("SerializationService"):DeserializeInstancesAsync(_G.bk) _G.bk = nil for _, r in g do r.Parent = game.ServerStorage end return #g[1]:GetDescendants()')


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(DIR, exist_ok=True)
    done = json.load(open(DONE, encoding="utf-8")) if os.path.exists(DONE) else {}
    st = Studio()
    try:
        for n in sys.argv[2:] or NAMES:
            f, q = os.path.join(DIR, n + ".rbxm"), json.dumps(n, ensure_ascii=False)
            if sys.argv[1] == "뽑기" and n not in done:
                data = pull(st, q)
                open(f, "wb").write(data)
                a = st.run(SIGN + "local a, b, c = sign(game.ServerStorage[%s]) return string.format('%%d|%%s|%%.3f', a, b, c)" % q).strip().strip('"')
                b = subprocess.run([LUNE, "run", os.path.join(HERE, "backup_sign.luau"), f], capture_output=True, encoding="utf-8")
                b = b.stdout.strip() or b.stderr
                x, y = a.split("|"), b.split("|")
                ok = x[:2] == y[:2] and abs(float(x[2]) - float(y[2])) <= 1e-6 * max(1, abs(float(x[2])))
                print(n, "맞음" if ok else "다름\n  %s\n  %s" % (a, b[:600]), x[0], "%.1fMB" % (len(data) / 1e6), flush=True)
                if ok:
                    done[n] = a
                    json.dump(done, open(DONE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            elif sys.argv[1] == "빼기" and n in done and os.path.exists(f):
                print(n, st.run(SIGN + 'local r = game.ServerStorage:FindFirstChild(%s) if not r then return "없음" end if sign(r) ~= %s then return "그새 바뀜: 안 뺌" end r:Destroy() return "뺌"' % (q, done[n].split("|")[0])), flush=True)
            elif sys.argv[1] == "되돌리기":
                print(n, push(st, open(f, "rb").read()))
    finally:
        st.close()
