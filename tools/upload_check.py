# -*- coding: utf-8 -*-
"""upload_check.py [n] — result.log 에 적힌 그림들(n 이 있으면 마지막 n 장만)의 로블록스 심사 상태(Approved 가 아닌 것은 이름을 찍는다)"""
import sys,json,re
import studio_run as S
ids={}
for l in open(r"C:\claude\up\result.log",encoding="utf-8"):
    for n,i in re.findall(r'"([^"]+)\.png":"rbxassetid://(\d+)"',l): ids.pop(n,0); ids[n]=i
ids=dict(list(ids.items())[-int(sys.argv[1]):]) if len(sys.argv)>1 and sys.argv[1].isdigit() else ids
s=S.Studio()
if "--schema" in sys.argv:
    print([json.dumps(t["inputSchema"],ensure_ascii=False)[:1800] for t in s.ask("tools/list",{})["tools"] if t["name"]=="open_cloud_invoke"])
c={}
for n,i in ids.items():
    t=s.tool("open_cloud_invoke",method="GET",endpoint="/assets/v1/assets/"+i,scopes=["asset:read"])[0]["text"]
    m=re.search(r'moderationState\\?"\s*:\s*\\?"(\w+)',t); k=m.group(1) if m else t[:300]
    c.setdefault(k,[]).append(n)
print({k:(len(v),v if k!="Approved" else "") for k,v in c.items()}); s.close()
