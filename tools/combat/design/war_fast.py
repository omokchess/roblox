"""war_gen.py 를 모션마다 나눠 동시에 돌리고 한 번에 갈아 끼운다(전체 3분 반 → 40초쯤).
쓰는 법: python tools/combat/design/war_fast.py [Order.Tajo …]   (이름이 없으면 전부. 글·박자를 새로 쓰는 큰 고침은 war_gen.py 로)"""
import concurrent.futures as F
import contextlib
import io
import sys

import war_gen as G


def one(name):
    G.ONLY[:] = [name]
    for d in (G.BLOCKS, G.FULL, G.KEYED, G.G["WORST"], G.G["STRIKES"]):
        d.clear()
    for v in (*G.BADS.values(), G.G["BAD"], G.G["JUMPS"], G.STILL, G.EVEN):
        v.clear()
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        G.main()
    return dict(G.BLOCKS), dict(G.FULL), b.getvalue()


if __name__ == "__main__":
    import pickle, os
    names = sys.argv[1:] or list(pickle.load(open(os.path.join(G.HERE, "..", "out", "war_full.pkl"), "rb")))
    names.sort(key=lambda n: "Carnage" not in n)
    with F.ProcessPoolExecutor(8) as ex:
        for n, (blocks, full, text) in zip(names, ex.map(one, names)):
            G.BLOCKS.update(blocks)
            G.FULL.update(full)
            bad = [x for x in text.split("\n") if not x.endswith("없음") and "모션마다" not in x and x.strip()]
            print("── %s %s" % (n, "" if len(bad) > 1 + n.endswith(".Carnage") else "깨끗"))
            print("\n".join("   " + x[:170] for x in bad))
    G.put()
