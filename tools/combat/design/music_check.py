"""음악가 키 자세 점검(2026-12-11 모션 리워크): 키마다 ① 발·활·바이올린이 땅(y -3) 밑으로 파고드는지
② 활대가 머리·몸통 상자를 뚫는지 ③ 키 사이 손이 한 박에 너무 멀리 가는지(뜻하지 않은 휙) 를 센다.
키 자세만 본다(키 사이 보간은 views.sh 사진으로). 쓰는 법(export 뒤): python music_check.py [motions.json]"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from posecalc import solve, wpoint, mv, tr, sub, dist  # noqa: E402

GROUND = -3.0
SINK = 0.12  # 이만큼까지는 신발 바닥이 땅에 묻힌 것으로 봐준다(R6 다리를 벌려 무릎 굽힘을 흉내 낼 때)
JOINTS = ["Root", "Torso", "Head", "RArm", "LArm", "RLeg", "LLeg", "W", "O"]
BOW = [(0, -0.3 + 2.95 * i / 30, 0) for i in range(31)]
VIOLIN = [(x, y, 0) for y in (-1.55, -1.16, -0.53, 0.6) for x in (-0.39, 0, 0.39)]


def inside(cf, size, p, shrink=0.08):
    q = mv(tr(cf.R), sub(p, cf.p))
    return all(abs(q[i]) < size[i] / 2 - shrink for i in range(3))


def check(name, key, stance):
    P = dict(stance)
    P.update({j: key[j] for j in JOINTS if j in key})
    w = solve(P)
    bad = []
    for leg in ("RLeg", "LLeg"):
        low = w[leg].pt((0, -1, 0))[1]  # 발바닥 가운데(모서리는 다리를 기울이면 늘 조금 묻힌다 — 대기 자세도)
        if low < GROUND - SINK:
            bad.append(f"{leg} 땅 {low - GROUND:+.2f}")
    bow = [wpoint(P, "W", p) for p in BOW]
    vio = [wpoint(P, "O", p) for p in VIOLIN]
    if min(p[1] for p in bow) < GROUND:
        bad.append(f"활 땅 {min(p[1] for p in bow) - GROUND:+.2f}")
    if min(p[1] for p in vio) < GROUND:
        bad.append(f"바이올린 땅 {min(p[1] for p in vio) - GROUND:+.2f}")
    for part, size in (("Head", (2, 1, 1)), ("Torso", (2, 2, 1))):
        n = sum(inside(w[part], size, p) for p in bow)
        if n:
            bad.append(f"활이 {part} 속 {n}점")
    return bad, w["RArm"].pt((0, -1, 0))


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "out", "motions.json")
    d = json.load(open(path, encoding="utf-8"))["Musician"]
    stance = d["Stance"]
    motions = [(k, m) for k, m in d.items() if isinstance(m, dict) and "Keys" in m]
    motions += [("Skills." + k, m) for k, m in d["Skills"].items()]
    total = 0
    for name, m in motions:
        prev = None
        for k in m["Keys"]:
            bad, h = check(name, k, stance)
            if prev is not None:
                dt = k["t"] - prev[0]
                v = dist(h, prev[1]) / max(dt, 1e-3)
                if v > 40:
                    bad.append(f"손 {v:.0f} 스터드/초")
            prev = (k["t"], h)
            if bad:
                total += 1
                print(f"{name} t={k['t']}: " + " · ".join(bad))
    print(f"걸린 키 {total}")
    return total


if __name__ == "__main__":
    # 스스로 점검: 가만히 선 자세는 땅 위
    assert check("t", {}, {})[0] == [], check("t", {}, {})
    main()
