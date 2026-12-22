"""탑에 나오는 글을 md 로 뽑고, 사용자가 고친 md 를 소스에 되돌려 넣는다(2026-12-23 사용자 "AI티 나는거 수정좀 하게").

  python tools/tower_text.py export <폴더>   → 탑_글.md · 탑_카드글.md · 탑_글.json(원문과 자리)
  python tools/tower_text.py apply <폴더> [--write]   바뀐 것만 보여 준다. --write 면 소스에 넣는다
한 항목 = [번호] 로 시작해 빈 줄까지. 둘을 묶은 항목은 첫 줄이 이름, 나머지가 설명.
"""
import glob, json, os, re, sys

SCREEN = "src/client/TowerUi.luau"
GROUPS = {"(머리)": "방을 고를 때 붙는 말", "_head": "맨 위 줄", "_map": "탑 지도", "_relics": "유물 줄", "_relicList": "유물 전체 목록", "_party": "파티 줄",
    "_rooms": "갈 방 고르기", "_swap": "보스 뒤 교대", "_trade": "교대한 유닛의 카드 고르기", "_trial": "시련 고르기", "_trialTip": "시련 쪽지", "_reward": "보상 고르기",
    "_rest": "쉼터", "_shop": "상점", "_event": "사건", "_battle": "전투 중", "_deck": "유닛 정보", "_info": "유닛 정보(파티 짜기)", "_tower": "탑 층 목록", "_result": "끝 화면", "_unitMenu": "유닛 메뉴",
    "_start": "파티 짜기", "_gates": "탑 입구", "affinityLine": "상성", "edgeText": "유리·불리", "_leave": "나가기", "_onState": "탑 단추", "new": "탑 단추", "cardView": "카드"}
LIT = re.compile(r'"((?:[^"\\\n]|\\.)*)"')
KO = re.compile("[가-힣]")


def blank(text):  # 주석을 같은 길이의 빈칸으로(자리를 지킨다). 문자열 안의 -- 는 그대로
    out = re.compile(r'"(?:[^"\\\n]|\\.)*"|--\[\[.*?\]\]|--[^\n]*', re.S)
    return out.sub(lambda m: m[0] if m[0][0] == '"' else re.sub(r"[^\n]", " ", m[0]), text)


def literals(path):
    code = blank(open(path, encoding="utf-8", newline="").read())
    for m in LIT.finditer(code):
        line = code[code.rfind("\n", 0, m.start()) + 1:m.start()]
        if KO.search(m[1]) and not re.search(r"(error|assert|warn|print)\($", line.strip()) and not re.search(r"\b(Mood|Art|Icon) = $|\berror\(|\bassert\(", line):
            key = re.search(r"(\w+) = (?:string\.format\()?$", line)
            yield {"file": path, "at": m.start(), "raw": m[1], "key": key[1] if key else "", "code": code}


def shown(raw):
    return raw.replace("\\n", "\n").replace('\\"', '"')


def raw(text):
    return text.replace('"', '\\"').replace("\n", "\\n")


def pairs(items):  # Name 바로 뒤의 Description/Text 는 한 항목
    out = []
    for it in items:
        if out and it["key"] in ("Description", "Text") and len(out[-1]) == 1 and out[-1][0]["key"] == "Name" and "{" not in re.sub(r'"[^"\n]*"|\{[^{}]*\}', "", it["code"][out[-1][0]["at"]:it["at"]]):
            out[-1].append(it)
        else:
            out.append([it])
    return out


class Book:
    def __init__(self, letter, title):
        self.letter, self.lines, self.items, self.n = letter, [title], {}, 0

    def head(self, text):
        self.lines.append("\n" + text)

    def add(self, parts, note=""):
        self.n += 1
        tag = f"{self.letter}{self.n:03d}"
        self.items[tag] = [{k: p[k] for k in ("file", "at", "raw")} for p in parts]
        self.lines.append(f"\n[{tag}] " + "\n".join(shown(p["raw"]) for p in parts) + note)


HELP = """
고치는 법
- 글만 고치면 됩니다. 앞의 [번호]와 항목 사이 빈 줄은 그대로 두세요. 고친 뒤 파일을 저장하고 말해 주시면 바뀐 것만 게임에 넣습니다.
- 이름과 설명이 붙은 항목은 첫 줄이 이름, 그 아래가 설명입니다.
- %d · %s · {1} · {25} 같은 표시는 게임이 수치를 넣는 자리입니다. 지우지 말고 위치만 옮기세요. %% 는 화면에 % 하나로 나옵니다.
"""


def export(folder):
    book = Book("T", "# 탑 글 (화면 · 사건 · 유물 · 시련 · 장비 · 적)\n" + HELP)
    def section(title, items):
        book.head("## " + title)
        for p in pairs(items):
            book.add(p)
    events = list(literals("src/shared/TowerEvents.luau"))
    book.head("## 사건")
    cut = events[0]["code"].index("local byId")
    for p in pairs([e for e in events if e["at"] < cut]):
        if p[0]["key"] == "Name":
            book.head("### " + shown(p[0]["raw"]))
        book.add(p)
    section("사건 선택지에 붙는 결과", [e for e in events if e["at"] > cut])
    section("유물", literals("src/shared/RelicDefinitions.luau"))
    section("시련", literals("src/shared/TrialDefinitions.luau"))
    section("층 이름과 보스 이름", literals("src/shared/TowerDefinitions.luau"))
    section("방 이름", literals("src/shared/TowerMap.luau"))
    book.head("## 탑 화면")
    groups = {}
    for it in literals(SCREEN):
        if it["raw"].endswith("_") or re.search(r"_\w+$", it["raw"]) or len(it["raw"]) == 1 and it["at"] < it["code"].index("function TowerUi.new"):
            continue  # 그림 이름표와 방 머리글자
        name = re.findall(r"^(?:local )?function (?:TowerUi[.:])?(\w+)", it["code"][:it["at"]], re.M)
        groups.setdefault(GROUPS.get(name[-1] if name else "(머리)", name[-1] if name else ""), []).append(it)
    for title, items in groups.items():
        book.head("### " + title)
        for it in items:
            book.add([it])
    section("탑 안내 글(누른 뒤 뜨는 말)", [i for f in ("src/shared/TowerRun.luau", "src/server/TowerService.luau", "src/shared/PartyDefinitions.luau", "src/shared/Gear.luau") for i in literals(f)])
    section("장비 화면", [i for i in literals("src/client/GearUi.luau") if not i["raw"].endswith("_")])
    section("유닛 정보 화면", literals("src/client/UnitInfo.luau"))
    section("장비 이름(약한 것부터 강한 것까지 일곱 개씩 한 묶음)", literals("src/shared/ItemCatalog.luau"))
    foes = list(literals("src/shared/EnemyDefinitions.luau"))
    cut = foes[0]["code"].index("\tDebug = {")
    section("적(이름 · 특성 · 이야기)", [f for f in foes if f["at"] < cut])

    cards = Book("C", "# 탑 능력 카드 글\n" + HELP + "- 같은 카드의 {수치}는 1레벨 값입니다. 글을 고쳐도 수치의 개수와 값은 그대로 두세요. 수치 자체를 바꾸고 싶으면 따로 말해 주세요.\n- [집중]처럼 대괄호로 싼 낱말은 게임이 풀이를 띄우는 키워드이고, ~~10~~ 은 취소선입니다.")
    names = {}
    for m in re.finditer(r'Id = "(\w+)",\s*Name = "([^"]+)"', blank(open("src/shared/CharacterDefinitions.luau", encoding="utf-8").read())):
        names[m[1]] = m[2]
    for path in sorted(glob.glob("src/shared/AbilityCards/*Cards.luau")):
        path = path.replace("\\", "/")
        cid = os.path.basename(path)[:-len("Cards.luau")]
        cards.head(f"## {names.get(cid, cid)}")
        grade = None
        for p in pairs(literals(path)):
            m = re.findall(r'Id = "\w+_([ERC])_\w+"', p[0]["code"][:p[0]["at"]])
            if m and m[-1] != grade:
                grade = m[-1]
                cards.head("### " + {"E": "필수", "R": "희귀", "C": "일반"}[grade])
            cards.add(p)
    os.makedirs(folder, exist_ok=True)
    for name, b in (("탑_글.md", book), ("탑_카드글.md", cards)):
        open(os.path.join(folder, name), "w", encoding="utf-8", newline="\n").write("\n".join(b.lines) + "\n")
        print(name, b.n)
    json.dump({**book.items, **cards.items}, open(os.path.join(folder, "탑_글.json"), "w", encoding="utf-8"), ensure_ascii=False)


SLOT = re.compile(r"%[-+.\d]*[dsf%]|\{[\d.]+\}")


def apply(folder, write):
    items, edits, bad = json.load(open(os.path.join(folder, "탑_글.json"), encoding="utf-8")), {}, 0
    seen = set()
    for name in ("탑_글.md", "탑_카드글.md"):
        body = open(os.path.join(folder, name), encoding="utf-8-sig").read().replace("\r", "")
        for m in re.finditer(r"^\[([TC]\d+)\] ?(.*?)(?=\n[ \t]*\n|\n*\Z)", body, re.M | re.S):
            tag, parts = m[1], items[m[1]]
            seen.add(tag)
            new = m[2].split("\n", 1) if len(parts) == 2 else [m[2]]
            if len(new) != len(parts):
                print("!!", tag, "설명 줄이 없음"); bad += 1; continue
            for p, text in zip(parts, new):
                # 줄 끝 공백은 편집기가 지울 수 있다 — 그것만 다르면 안 바뀐 것
                if text.rstrip() == shown(p["raw"]).rstrip():
                    continue
                if sorted(SLOT.findall(text)) != sorted(SLOT.findall(shown(p["raw"]))):
                    print("!!", tag, "수치 자리가 다름:", shown(p["raw"]), "→", text); bad += 1; continue
                print(tag, shown(p["raw"]).replace("\n", " / "), "→", text.replace("\n", " / "))
                edits.setdefault(p["file"], []).append((p["at"], p["raw"], raw(text)))
    for tag in items.keys() - seen:
        print("!!", tag, "번호가 사라짐(그대로 둠)")
    for path, list_ in edits.items():
        text = open(path, encoding="utf-8", newline="").read()
        for at, old, new in sorted(list_, reverse=True):
            spots = [m.start() for m in re.finditer(re.escape(f'"{old}"'), text)]
            if not spots:
                print("!! 소스가 그새 바뀜:", path, old); bad += 1; continue
            s = min(spots, key=lambda x: abs(x - at))  # 뽑은 뒤 소스가 조금 밀렸어도 가장 가까운 같은 글
            text = text[:s] + f'"{new}"' + text[s + len(old) + 2:]
        if write:
            open(path, "w", encoding="utf-8", newline="").write(text)
    print(f"바뀜 {sum(map(len, edits.values()))} · 문제 {bad}" + ("" if write else " (아직 안 넣음)"))
    return edits, bad


if __name__ == "__main__":
    export(sys.argv[2]) if sys.argv[1] == "export" else apply(sys.argv[2], "--write" in sys.argv)
