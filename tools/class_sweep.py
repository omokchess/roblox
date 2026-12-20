# -*- coding: utf-8 -*-
"""
class_sweep.py — class_sweep.luau 를 나눠 돌려 직업마다 "넣었을 때 승수 변화"를 표로 낸다. 2026-12-20. 40초쯤.
  python tools/class_sweep.py            전부
  python tools/class_sweep.py Attuner    그 직업이 든 220조합만(평균 승·턴만)
합격: 모든 직업이 ±1승 안.
"""
import concurrent.futures, os, shutil, subprocess, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LUNE = shutil.which("lune") or os.path.expandvars(
    r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Lune.Lune_Microsoft.Winget.Source_8wekyb3d8bbwe\lune.exe")
only = sys.argv[1:2]
parts = 2 if only else 8


def run(i):
    out = subprocess.run([LUNE, "run", "tools/class_sweep.luau", str(parts), str(i)] + only, cwd=ROOT,
                         capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr[-2000:]
    return out.stdout.split()


with concurrent.futures.ThreadPoolExecutor(parts) as pool:
    rows = [r.split(",") for part in pool.map(run, range(parts)) for r in part]
rows = [(set(r[0].split("+")), int(r[1]), float(r[2])) for r in rows]
mean = lambda xs: sum(xs) / max(1, len(xs))
sys.stdout.reconfigure(encoding="utf-8")
print("조합 %d · 평균 %.2f승 · %.1f턴" % (len(rows), mean([r[1] for r in rows]), mean([r[2] for r in rows])))
if not only:
    table = []
    for c in sorted(set().union(*[r[0] for r in rows])):
        have, rest = [r for r in rows if c in r[0]], [r for r in rows if c not in r[0]]
        table.append((mean([r[1] for r in have]) - mean([r[1] for r in rest]), mean([r[2] for r in have]) - mean([r[2] for r in rest]), c))
    for gap, turns, c in sorted(table, reverse=True):
        print("%-12s %+.2f승 %+.1f턴%s" % (c, gap, turns, "" if abs(gap) <= 1 else "  <- ±1 밖"))
    ranked = sorted(rows, key=lambda r: (-r[1], r[2]))
    for r in ranked[:5] + ranked[-5:]:
        print(" ", r[1], "%.1f" % r[2], "+".join(sorted(r[0])))
