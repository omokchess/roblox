"""광전사 모션 점검(2026-12-18): 게임과 같은 보간으로 0.01초마다
  ① 날 윤곽 최저점이 땅(-3) 밑인지 ② 날(너비까지)이 몸 상자 속인지 ③ 두 손 자세 사이에서 왼손이 손잡이 자리(y -0.65)에서 얼마나 벗어나는지.
쓰는 법(export 뒤): python berserker_check.py [모션 이름 — 주면 0.02초마다 자세히]   ✕ 가 있으면 끝 코드 1"""
import json
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
# preview_motion 의 보간만 빌려 쓴다(블렌더 없이)
sys.modules.setdefault("bpy", types.ModuleType("bpy"))
sys.modules.setdefault("mathutils", types.SimpleNamespace(Matrix=lambda *a: None, Vector=lambda *a: None))
import preview_motion as pm  # noqa: E402
import berserker2_gen as G  # noqa: E402

B = json.load(open(os.path.join(HERE, "..", "out", "motions.json"), encoding="utf-8"))["Berserker"]
HELD_Y, DROP_H, DROP_T = 2.2, 2.2, 0.08  # 들어 올린 높이(BattleClient HoldAt) · 내려놓을 때 떨어지는 높이·시간(CombatDirector:Drop)
LOOSE = 0.35  # 키 사이 왼손이 이만큼까지 미끄러지는 것은 봐준다(빠른 휘두름 한두 프레임)


def ground(name, t):
    if name == "Held":
        return G.GROUND - HELD_Y
    if name == "Drop":
        return G.GROUND - DROP_H * (1 - min(1, t / DROP_T) ** 2)
    if name == "Skills.BloodCrash" and 0.22 < t < 0.52:  # 도약(Dash arc 3.5)
        u = (t - 0.22) / 0.3
        return G.GROUND - 3.5 * 4 * u * (1 - u)
    return G.GROUND


def audit(name, m, detail=False):
    comp = pm.compile_motion(m)
    keys, dur, loop = comp
    bad, worst_key = 0, 0.0
    if loop:
        keys = keys + [(dur, None, keys[0][2])]
    print(f"== {name} ({dur})")
    for i, (t, e, P) in enumerate(keys):
        two = G.left_miss(P) < 0.5
        if two:
            worst_key = max(worst_key, G.left_miss(P))
        ta = keys[i - 1][0] if i else t
        pair = two and i and G.left_miss(keys[i - 1][2]) < 0.5
        low, low_t, slip, slip_t, hits = 9, t, 0, t, {}
        n = max(1, round((t - ta) / 0.01))
        for k in range(1 if i else n, n + 1):
            tt = ta + (t - ta) * k / n
            Q = pm.sample(comp, min(tt, dur - 1e-6) if loop else tt)
            lo = G.lowest(Q) - ground(name, tt) + G.GROUND
            if lo < low:
                low, low_t = lo, tt
            if pair and G.left_miss(Q) > slip:
                slip, slip_t = G.left_miss(Q), tt
            for h, c in G.body_hits(Q, 0.1).items():
                if c > hits.get(h, (0, 0))[0]:
                    hits[h] = (c, round(tt, 2))
            if detail and k % 2 == 0:
                c = G.weapon_cf(Q, "W")
                print(f"    {tt:.2f} 최저 {lo:6.2f} 왼손 {G.left_miss(Q):.2f} 날 ({c.R[0][1]:5.2f},{c.R[1][1]:5.2f},{c.R[2][1]:5.2f}) {G.body_hits(Q, 0.1) or ''}")
        hits = {h: v for h, v in hits.items() if v[0] > 2}
        flag = (f" ✕땅 {low:.2f}@{low_t:.2f}" if low < G.GROUND - 0.05 else "") + (f" ✕몸 {hits}" if hits else "") + (f" ✕왼손 {slip:.2f}@{slip_t:.2f}" if slip > LOOSE else "")
        bad += bool(flag)
        print(f"  {t:5.2f} {str(e or '-'):10} {'두손' if two else '한손'} 키 최저 {G.lowest(P):6.2f}  사이 최저 {low:6.2f}  왼손 {slip:.2f} 발 {G.feet(P)}{flag}")
    return bad, worst_key


if __name__ == "__main__":
    names = [k for k, m in B.items() if isinstance(m, dict) and "Keys" in m] + ["Fidgets.1"] + ["Skills." + k for k in B["Skills"]]
    only = sys.argv[1:]
    total, key = 0, 0.0
    for n in only or names:
        b, w = audit(n, pm.pick(B, n), bool(only))
        total, key = total + b, max(key, w)
    print(f"걸린 구간 {total} · 두 손 키 자세 손 어긋남 최대 {key:.3f}")
    sys.exit(1 if total else 0)
