# -*- coding: utf-8 -*-
"""import_fbx.py — FBX 를 화면 조작 없이 Studio 로 가져온다(공식 Studio MCP). (2026-12-23)

  python tools/import_fbx.py models/StatuesA.fbx [더 …]   → Workspace.<파일 이름> 으로 들어온다(그다음 틀로 가르는 스크립트를 돌린다)
한 번만 할 일(2026-12-23 사용자가 끝냄; get_permissions 의 upload_directories 는 비어 보여도 올라간다): Studio 어시스턴트 설정 → MCP 권한 → 로컬 파일 접근에 C:\\claude\\up 폴더를 넣는다. 거기 든 것만 올라간다. 막히면 오류 글에 그렇게 나온다.
큰 파일(약 10MB 부터 로블록스가 'Unknown Error')은 models/split_fbx.py 로 나눠 X_1.fbx X_2.fbx … 를 함께 주면 Workspace.X 하나로 합친다.
파일은 C:\\claude\\up\\fbx 로 복사해 올린다. 하나 20MB 까지. 올린 모델은 본인 계정의 비공개 애셋이 된다."""
import json
import os
import re
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studio_run import Studio  # noqa: E402

UP = r"C:\claude\up"


JOIN = """
local name, want = %s, %d
assert(not workspace:FindFirstChild(name), name .. " 이 이미 있다")
local all, first, at, n = Instance.new("Model"), nil, nil, 0
for i = 1, want do
	local m = assert(workspace:FindFirstChild(name .. "_" .. i), "조각이 없다 " .. i)
	local k
	for _, d in m:GetDescendants() do if d:IsA("BasePart") and d.Name:find("Origin_Marker") then k = d end end
	at = at or k.Position
	for _, d in m:GetDescendants() do
		if d:IsA("BasePart") and (d ~= k or i == 1) then
			if d ~= k then n += 1 end
			d.CFrame += at - (if i == 1 then at else k.Position)
			d.Parent = all
		end
	end
	m:Destroy()
end
all.Name = name
all.Parent = workspace
return name .. " 합침: 메시 " .. n
"""


def text(r):
    return "".join(c.get("text", "") for c in r)


def find(o, key):
    """겹친 json(글자로 싼 것까지)에서 key 를 찾는다."""
    if isinstance(o, str):
        try:
            o = json.loads(o[o.index("{"):])                                      # 앞에 'POST … -> 200 OK' 줄이 붙어 온다
        except ValueError:
            return None
        if isinstance(o, str):
            return None
    for k, v in o.items() if isinstance(o, dict) else enumerate(o) if isinstance(o, list) else ():
        if k == key:
            return v
        r = find(v, key)
        if r is not None:
            return r


def send(st, path, creator):
    name = os.path.splitext(os.path.basename(path))[0]
    assert os.path.getsize(path) < 20e6, "20MB 를 넘는다: " + path
    os.makedirs(os.path.join(UP, "fbx"), exist_ok=True)
    copy = shutil.copy(path, os.path.join(UP, "fbx", os.path.basename(path)))
    r = text(st.tool("open_cloud_invoke", method="POST", endpoint="/assets/v1/assets", scopes=["asset:read", "asset:write"],
                     body=json.dumps({"request": {"assetType": "Model", "displayName": name, "description": "map kit", "creationContext": {"creator": creator}}}),
                     files=[{"name": "fileContent", "path": copy}]))
    op = find(r, "operationId") or (find(r, "path") or "").split("/")[-1]
    if not op:
        raise SystemExit("올리기 실패 %s: %s" % (name, r[:600]))
    return name, op


def take(st, name, op):
    for _ in range(150):                                                                      # 붐비면 5분까지 걸린다(2026-12-24)
        r = text(st.tool("open_cloud_invoke", method="GET", endpoint="/assets/v1/operations/" + op, scopes=["asset:read"]))
        if find(r, "done"):
            break
        time.sleep(2)
    aid = find(r, "assetId")
    if not aid:
        raise SystemExit("애셋이 안 만들어짐 %s: %s" % (name, r[:600]))
    if st.run("return workspace:FindFirstChild(%s) ~= nil" % json.dumps(name)).strip() == "true":
        raise SystemExit("Workspace.%s 이 이미 있다 — 먼저 치울 것(애셋 %s 는 올라감)" % (name, aid))
    st.tool("insert_asset", assetId=str(aid), assetName=name, assetType="Model", datamodel_type="Edit")
    # 넣을 때 편집 카메라 쪽으로 돌려 놓는다(2026-12-23 5.5도 돌아 들어옴) → 원점 표지가 똑바르게 되돌린다
    st.run("local m = workspace:FindFirstChild(%s) for _, k in if m then m:GetDescendants() else {} do if k:IsA('BasePart') and k.Name:find('Origin_Marker') then local o = CFrame.new(k.Position) m:PivotTo(o * k.CFrame.Rotation:Inverse() * o:Inverse() * m:GetPivot()) return 1 end end return 0" % json.dumps(name))
    print(name, "애셋", aid, st.run("local m, n = workspace:FindFirstChild(%s), 0 if not m then return '안 들어옴' end for _, d in m:GetDescendants() do if d:IsA('MeshPart') then n += 1 end end return '메시 ' .. n" % json.dumps(name)))


def main():
    st = Studio()
    try:
        t, i = st.run("return game.CreatorType.Name .. ' ' .. game.CreatorId").split()
        creator = {"groupId" if t == "Group" else "userId": i}
        here = set(st.run("local o = {} for _, c in workspace:GetChildren() do o[#o + 1] = c.Name end return table.concat(o, '\\n')").split("\n"))
        fs = [p for p in sys.argv[1:] if not (re.search(r"_\d+\.fbx$", p) and os.path.splitext(os.path.basename(p))[0] in here)]      # 끊긴 뒤 다시 돌리면 들어온 조각은 건너뛴다
        for i in range(0, len(fs), 3):                                                      # 셋씩 보내 놓고 차례로 받는다(한꺼번에 많이 보내면 Unknown Error)
            for p, (name, op) in [(p, send(st, p, creator)) for p in fs[i:i + 3]]:
                try:
                    take(st, name, op)
                except SystemExit as e:
                    if "애셋이 안 만들어짐" not in str(e):
                        raise
                    print("다시 보냄", name)
                    take(st, *send(st, p, creator))
        for name in {m.group(1) for p in sys.argv[1:] if (m := re.match(r"(.+)_\d+\.fbx$", os.path.basename(p)))}:   # 조각을 원점 표지에 맞춰 하나로
            print(st.run(JOIN % (json.dumps(name), len([p for p in sys.argv[1:] if os.path.basename(p).startswith(name + "_")]))))
    finally:
        st.close()


if __name__ == "__main__":
    assert find('POST x -> 200 OK\n\n{"a":"{\\"operationId\\":\\"x\\"}"}', "operationId") == "x"
    main()
