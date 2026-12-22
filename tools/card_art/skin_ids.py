# -*- coding: utf-8 -*-
"""skin_ids.py — 올린 그림 번호를 src/client/UiSkin.luau 에 적는다. 2026-12-22.
  python tools/card_art/skin_ids.py <map.json> <result.log>
map: 올린 이름 → "SkillPaper_Bronze"·"TowerIcons"(Images) 또는 "art:<스킬 Id>"(SkillArt). result: {"이름.png":"rbxassetid://번호"} 줄들(뒤 줄이 이긴다)
"""
import json, re, sys
P = "src/client/UiSkin.luau"
m = json.load(open(sys.argv[1], encoding="utf-8"))
ids = dict(re.findall(r'"([^"]+)\.png":"(rbxassetid://\d+)"', open(sys.argv[2], encoding="utf-8").read()))
s = open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
art = dict(re.findall(r'^\t(\w+) = "(rbxassetid://\d+)",', re.search(r"UiSkin\.SkillArt = \{.*?\} ::", s, re.S).group(0), re.M))
for name, key in m.items():
    if name not in ids:
        continue
    if key.startswith("art:"):
        art[key[4:]] = ids[name]
    else:
        s, n = re.subn(r'(\t%s = )"[^"]*"' % key, lambda x: x.group(1) + '"%s"' % ids[name], s)
        assert n == 1, key
body = "".join('\t%s = "%s",%s' % (k, v, nl) for k, v in sorted(art.items()))
s, n = re.subn(r"UiSkin\.SkillArt = \{.*?\} ::", lambda _: "UiSkin.SkillArt = {" + nl + body + "} ::", s, flags=re.S)
assert n == 1
open(P, "w", encoding="utf-8", newline="").write(s)
print("SkillArt", len(art), "· 번호 없는 이름:", [k for n, k in m.items() if n not in ids])
