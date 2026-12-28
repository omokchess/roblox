# -*- coding: utf-8 -*-
"""
studio_run.py — 켜져 있는 Roblox Studio(본게임)에 화면 조작 없이 바로 넣는다. 2026-12-20 사용자 요청.
스튜디오에 들어 있는 공식 StudioMCP.exe 와 말한다. 스튜디오 아래쪽이 "MCP Ready" 여야 한다(MCP off 면 눌러서 "Studio를 MCP 서버로 사용"을 켠다).

  python tools/studio_run.py run <파일.luau>        편집 중인 플레이스에서 돌리고 print·return 을 보여 준다(커맨드 바와 같다)
  python tools/studio_run.py do "<루아우 한 줄>"
  python tools/studio_run.py sync [--dry]           src/ 를 그대로 반영(다른 것만). Studio 에서 직접 고친 판이 있으면 아무것도 안 바꾸고 멈춘다
  python tools/studio_run.py play | stop | log | save
  python tools/studio_run.py shot <그림.png> [카메라 x y z 보는곳 x y z]   재생 중이면 플레이어 화면
  python tools/studio_run.py server|client "<루아우>"   재생 중인 서버 / 클라이언트에서

본게임 플레이스(PLACE)에만 붙는다 — 애니메이션 플레이스가 열려 있어도 건드리지 않는다.
"""
import base64, hashlib, json, os, queue, re, subprocess, sys, threading, time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PLACE = 82467213386748
# mcp.bat 은 스튜디오가 판올림할 때마다 새 경로로 고쳐 쓴다 — 거기서 exe 를 읽어 바로 띄운다(cmd 를 거치면 끝낼 때 exe 가 남는다)
BAT = os.path.expandvars(r"%LOCALAPPDATA%\Roblox\mcp.bat")


class Studio:
    def __init__(self):
        exe = re.search(r'"([^"]+StudioMCP\.exe)"', open(BAT).read()).group(1)
        self.p = subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.q, self.n = queue.Queue(), 0
        threading.Thread(target=lambda: [self.q.put(l) for l in self.p.stdout], daemon=True).start()
        self.ask("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "studio_run", "version": "1"}})
        self.send({"method": "notifications/initialized"})
        self.id, seen = None, []
        for _ in range(75):  # 붙는 데 보통 3~5초, 앞 연결이 막 끊긴 뒤엔 30초 넘게 걸리기도 한다
            if self.ask("tools/list", {})["tools"]:
                seen = json.loads(self.tool("list_roblox_studios")[0]["text"])["studios"]
                here = [s for s in seen if s.get("placeId") == PLACE]
                if here:
                    self.id = here[0]["id"]
                    return
            time.sleep(1)
        self.close()
        raise SystemExit("본게임 스튜디오를 못 찾음(열린 것: %s). 켜져 있고 아래쪽이 MCP Ready 인지 볼 것" % [s["name"] for s in seen])

    def send(self, m):
        self.p.stdin.write((json.dumps(dict(m, jsonrpc="2.0")) + "\n").encode())
        self.p.stdin.flush()

    def ask(self, method, params, wait=320):
        self.n += 1
        self.send({"id": self.n, "method": method, "params": params})
        while True:
            m = json.loads(self.q.get(timeout=wait))
            if m.get("id") == self.n and "method" not in m:
                if "error" in m:
                    raise SystemExit("스튜디오 연결 오류: %s" % m["error"])
                return m["result"]

    def tool(self, name, **args):
        if getattr(self, "id", None):
            args["studio_id"] = self.id
        r = self.ask("tools/call", {"name": name, "arguments": args})
        if r.get("isError"):
            raise SystemExit("%s 실패: %s" % (name, " ".join(c.get("text", "") for c in r["content"])))
        return r["content"]

    def run(self, code, where="Edit"):
        # print 를 모아 돌려준다(첫 줄에 붙여 줄 번호가 안 밀린다)
        head = "local __o = {} local function print(...) local t = table.pack(...) for i = 1, t.n do t[i] = tostring(t[i]) end table.insert(__o, table.concat(t, ' ')) end local __r = (function() "
        tail = "\nend)() if __r ~= nil then table.insert(__o, tostring(__r)) end local __s = table.concat(__o, '\\n') return utf8.len(__s) and __s or (__s:gsub('[\\128-\\255]', '?'))"  # 한글을 바이트로 자르면 응답이 안 돌아와 멈춘다(2026-12-28)
        return "".join(c.get("text", "") for c in self.tool("execute_luau", code=head + code + tail, datamodel_type=where))

    def play(self, wait=16):
        """플레이로 들어가 캐릭터가 설 때까지 기다린다. 뜨는 동안 긴 코드를 보내면 응답이 안 돌아오므로 짧게 물어본다"""
        import time
        self.tool("start_stop_play", is_start=True)
        time.sleep(wait)
        for _ in range(20):
            if "yes" in self.run("local p = game.Players:GetPlayers()[1] return p and p.Character and 'yes' or 'no'", "Server"):
                return time.sleep(2)
            time.sleep(2)
        raise SystemExit("캐릭터가 안 나온다")

    def close(self):
        self.p.stdin.close()
        self.p.terminate()


def quote(s):
    n = 1
    while "]" + "=" * n + "]" in s:
        n += 1
    return "[%s[\n%s]%s]" % ("=" * n, s, "=" * n)


AT = """local function at(path, n) local node = game:GetService(path[1]) for i = 2, n or #path do node = node and node:FindFirstChild(path[i]) end return node end
"""


def lf(b):
    return b.replace(b"\r\n", b"\n")


def sync(st, dry, only=(), force=False):
    subprocess.run([sys.executable, "tools/studio_sync.py"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    items = json.load(open(os.path.join(ROOT, "tools/sync.json"), encoding="utf-8"))
    if only:  # sync Combat/Motions/Authored ... — 다른 작업이 고치는 중인 파일을 빼고 일부만 올릴 때(2026-12-22)
        items = [i for i in items if any(o in i["file"] for o in only)]
    items.append({"file": "tools/studio_only/PlayerService.luau", "path": ["ServerScriptService", "PlayerService"], "class": "Script", "chain": [], "base": 1})
    items.append({"file": "tools/studio_only/PlayerClient.luau", "path": ["StarterPlayer", "StarterPlayerScripts", "PlayerClient"], "class": "LocalScript", "chain": [], "base": 2})
    remove = json.load(open(os.path.join(ROOT, "tools/sync_remove.json"), encoding="utf-8"))
    now = json.loads(st.run(AT + """local HS, ES = game:GetService("HttpService"), game:GetService("EncodingService")
local function hash(s) return (ES:ComputeStringHash((s:gsub("\\r\\n", "\\n")), Enum.HashAlgorithm.Sha1):gsub(".", function(c) return string.format("%%02x", c:byte()) end)) end
local out, gone = {}, {}
for i, path in HS:JSONDecode(%s) do local s = at(path) out[i] = s and (s:IsA("LuaSourceContainer") and s.ClassName .. " " .. hash(s.Source) or s.ClassName) or "" end
for i, path in HS:JSONDecode(%s) do gone[i] = at(path) ~= nil end
return HS:JSONEncode({ out, gone })""" % (quote(json.dumps([i["path"] for i in items])), quote(json.dumps(remove)))))
    todo, hand = [], []
    for it, have in zip(items, now[0]):
        src = lf(open(os.path.join(ROOT, it["file"]), "rb").read())
        if have == it["class"] + " " + hashlib.sha1(src).hexdigest():
            continue
        if " " in have:
            old = have.split()[1]
            log = subprocess.run(["git", "log", "--format=%h", "--", it["file"]], cwd=ROOT, capture_output=True, text=True).stdout.split()
            if not any(hashlib.sha1(lf(subprocess.run(["git", "show", h + ":" + it["file"]], cwd=ROOT, capture_output=True).stdout)).hexdigest() == old for h in log):
                hand.append(it["file"])
        todo.append((it, src.decode("utf-8"), have))
    gone = [p for p, there in zip(remove, now[1]) if there]
    for it, _, have in todo:
        print("바꿈" if have else "새로", "/".join(it["path"]))
    for p in gone:
        print("지움", "/".join(p))
    if hand and not force:  # --force: Studio 판이 지금 작업의 바탕임을 확인했을 때만
        raise SystemExit("멈춤 — Studio 에만 있는 판(저장소 이력에 없음). 먼저 가져오거나 커밋할 것: %s" % hand)
    if dry:
        return
    for it, src, _ in todo:
        st.run(AT + """local HS = game:GetService("HttpService")
local it = HS:JSONDecode(%s)
local src = %s
local node = game:GetService(it.path[1])
for i = 2, #it.path - 1 do
	local child = node:FindFirstChild(it.path[i])
	if not child then
		child = Instance.new(i > it.base and it.chain[i - it.base] or "Folder")
		child.Name = it.path[i]
		child.Parent = node
	end
	node = child
end
local name = it.path[#it.path]
local old = node:FindFirstChild(name)
local new = old
if not old or old.ClassName ~= it.class then
	new = Instance.new(it.class)
	new.Name = name
	for _, c in old and old:GetChildren() or {} do c.Parent = new end
	if old then old:Destroy() end
end
if #src < 200000 then
	new.Source = src
	new.Parent = node
else
	new.Parent = node
	game:GetService("ScriptEditorService"):UpdateSourceAsync(new, function() return src end)
end
assert(new.Source == src, "넣은 글이 다르다: " .. name)""" % (quote(json.dumps(it)), quote(src)))
    for p in gone:
        st.run(AT + "at(game:GetService('HttpService'):JSONDecode(%s)):Destroy()" % quote(json.dumps(p)))
    print("반영 끝: 바꿈·새로 %d, 지움 %d (저장은 save)" % (len(todo), len(gone)))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cmd, rest = (sys.argv + ["", ""])[1], sys.argv[2:]
    if cmd not in ("run", "do", "sync", "play", "stop", "log", "save", "shot", "server", "client"):
        raise SystemExit(__doc__)
    st = Studio()
    try:
        if cmd == "run":
            print(st.run(open(rest[0], encoding="utf-8").read()))
        elif cmd == "do":
            print(st.run(rest[0]))
        elif cmd in ("server", "client"):
            print(st.run(rest[0], cmd.capitalize()))
        elif cmd == "sync":
            sync(st, "--dry" in rest, [r for r in rest if r and not r.startswith("--")], "--force" in rest)
        elif cmd in ("play", "stop"):
            print(st.tool("start_stop_play", is_start=cmd == "play")[0].get("text"))
        elif cmd == "log":
            print(st.tool("get_console_output")[0].get("text"))
        elif cmd == "save":
            print(st.tool("save_place")[0].get("text"))
        elif cmd == "shot":
            cam = [float(v) for v in rest[1:]]
            more = {"camera_position": cam[:3], "look_at_position": cam[3:]} if cam else {}
            playing = "Mode: Edit" not in st.tool("get_studio_state")[0]["text"]
            for c in st.tool("screen_capture", capture_id="ScreenCapture_1", datamodel_type="Client" if playing else "Edit", **more):
                if c["type"] == "image":
                    open(rest[0], "wb").write(base64.b64decode(c["data"]))
                    print("저장", rest[0])
                else:
                    print(c.get("text"))
    finally:
        st.close()
