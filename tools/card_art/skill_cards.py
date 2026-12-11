# -*- coding: utf-8 -*-
"""
skill_cards.py — 전투 스킬 카드 그림 한 벌(2026-12-11).

사용자: "카드 드로우는 양피지 질감", "등급별로 카드의 상태가 달라야", "동 은 금 순으로 등급"(탑 능력 카드와 다름),
        "로블록스 캐릭터가 모션을 취하고 있는 그림을 그려서 스킬 이미지에".

스킬마다 아래 SKILLS 표에 손으로 정한 한 순간(모션·시각·카메라·효과)을 적는다 — 수식으로 고르지 않는다.
모션이 리워크로 바뀌면 이 파일을 다시 돌리면 그림도 따라 바뀐다.

돌리는 법:
  python tools/card_art/skill_cards.py               # 표 전부
  python tools/card_art/skill_cards.py Berserker     # 한 직업
  python tools/card_art/skill_cards.py BloodCrash    # 한 스킬
→ tools/card_art/out/art/<스킬 Id>.png (512x360 투명, 게임 그림 칸)
  tools/card_art/out/sheet_<직업>.png (그 직업 카드 미리보기 — 표의 등급 종이에)
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "out")
POSE = os.path.join(OUT, "pose")
BLENDER = "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"
LUNE = "C:/Users/hhksh/AppData/Local/Microsoft/WinGet/Packages/Lune.Lune_Microsoft.Winget.Source_8wekyb3d8bbwe/lune.exe"
sys.path.insert(0, HERE)

# 스킬 Id: 직업 묶음, 모션, 시각(초), 무기 Id, yaw(90 = 게임 옆모습, 0 = 정면), 올려 보는 각, 옆으로 돈 각, 효과(skill_fx.FX), 등급
# 등급 기본값(사용자 답 전): 그 직업 안에서 스킬 세기 — 약 = Bronze, 중 = Silver, 강(필살) = Gold
SKILLS = {
    "BloodCrash": dict(cls="Berserker", motion="Skills.BloodCrash", t=0.5, weapon="Greataxe", yaw=60, elev=12, azim=8,
                       fx="bloodcrash", grade="Gold"),
}


def skill_names():
    """BattleSkills.luau 에서 Id → 이름(미리보기 글자용)"""
    src = open(os.path.join(ROOT, "src", "shared", "BattleSkills.luau"), encoding="utf-8").read()
    return dict(re.findall(r'Id = "(\w+)",\s*\n\s*Name = "([^"]+)"', src))


def render_pose(sid, s):
    os.makedirs(POSE, exist_ok=True)
    head = os.path.join(POSE, sid).replace("\\", "/")
    subprocess.run([BLENDER, "-b", "-P", os.path.join(HERE, "skill_pose.py"), "--", s["cls"], s["motion"], str(s["t"]),
                    s["weapon"], str(s["yaw"]), head, str(s["elev"]), str(s["azim"])],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return head


def main():
    from PIL import Image

    import card_skill as cs
    from skill_fx import FX

    want = set(sys.argv[1:])
    picks = {k: v for k, v in SKILLS.items() if not want or k in want or v["cls"] in want}
    subprocess.run([LUNE, "run", "tools/combat/export_motions.luau"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    names = skill_names()
    os.makedirs(os.path.join(OUT, "art"), exist_ok=True)
    by_cls = {}
    for sid, s in picks.items():
        head = render_pose(sid, s)
        tile = cs.art_tile(cs.ink_art(head, FX.get(s["fx"], lambda *a: None)))
        tile.save(os.path.join(OUT, "art", sid + ".png"))
        by_cls.setdefault(s["cls"], []).append(cs.preview(s["grade"], tile, names.get(sid, sid), ""))
        print("그림", sid)
    for cls, cards in by_cls.items():
        cols = min(4, len(cards))
        rows = (len(cards) + cols - 1) // cols
        sheet = Image.new("RGBA", (cols * (cs.W + 16) + 16, rows * (cs.H + 16) + 16), (34, 28, 24, 255))
        for i, c in enumerate(cards):
            sheet.alpha_composite(c, (16 + (i % cols) * (cs.W + 16), 16 + (i // cols) * (cs.H + 16)))
        sheet.convert("RGB").save(os.path.join(OUT, "sheet_%s.png" % cls))
        print("시트", cls)


if __name__ == "__main__":
    main()
