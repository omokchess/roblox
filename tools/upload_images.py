# -*- coding: utf-8 -*-
"""upload_images.py — 폴더의 PNG 를 켜져 있는 Studio(upload_image)로 올리고 번호를 C:/claude/up/result.log 에 잇는다. 한 장 약 3초, 한 번에 20장 아래로, 동시에 하나만(둘이면 뒤엣것이 응답 없이 끊김).
  python tools/upload_images.py <폴더> [처음 끝]   → python tools/upload_check.py (심사 상태) → python tools/card_art/skin_ids.py <map.json> <result.log>
올리기 전: 회사/핸드북_아트.md 안전선 전수 점검, 한두 장 먼저."""
import sys,os,json,threading,http.server,functools
import studio_run as S
d=sys.argv[1]; names=sorted(f for f in os.listdir(d) if f.endswith(".png")); names=names[int(sys.argv[2]):int(sys.argv[3])] if len(sys.argv)>3 else names
srv=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=d))
threading.Thread(target=srv.serve_forever,daemon=True).start()
base="http://localhost:%d/"%srv.server_port
s=S.Studio()
if "--perm" in sys.argv:
    p=json.loads(s.tool("get_permissions")[0]["text"])
    e=p["experience"]; print({k:v for k,v in e.items() if k!="permissions"},{k:v for k,v in p.items() if k!="experience"})
r=s.tool("upload_image",imagePaths=[base+n for n in names]); t=r[0]["text"]; print(t.replace(base,""))
open(r"C:\claude\up\result.log","a",encoding="utf-8").write(t.replace(base,"")+"\n"); s.close()
