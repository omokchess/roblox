# -*- coding: utf-8 -*-
"""play_shots.py — 모션 전시장(CombatShowcase)을 Studio 에서 느리게 재생하며 연달아 찍는다. (2026-12-24)
  python tools/combat/play_shots.py <폴더> <직업Id> <스킬Id> [느리기 0.12] [초 45]
찍은 뒤 속성을 지우고 멈춘다. 끝에 재생 중 오류 줄을 보여 준다."""
import base64, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from studio_run import Studio  # noqa: E402

out, cls, skill = sys.argv[1:4]
slow, secs = float((sys.argv[4:5] or [.12])[0]), float((sys.argv[5:6] or [45])[0])
os.makedirs(out, exist_ok=True)
SET = "for k, v in {CombatShowcase = %s, CombatShowcaseClass = %s, CombatShowcaseOnly = %s, CombatShowcaseZoom = .55, CombatTimeScale = %s} do workspace:SetAttribute(k, v) end"
CLEAR = "for _, k in {'CombatShowcase', 'CombatShowcaseClass', 'CombatShowcaseOnly', 'CombatShowcaseZoom', 'CombatTimeScale'} do workspace:SetAttribute(k, nil) end"
st = Studio()
try:
    st.run(SET % ("true", repr(cls), repr(skill), slow))
    st.tool("start_stop_play", is_start=True)
    try:
        t0 = None
        for _ in range(40):
            if "yes" in st.run("return workspace:FindFirstChild('CombatShowcase') and 'yes' or 'no'", "Client"):
                t0 = time.time()
                break
            time.sleep(.5)
        assert t0, "전시장이 안 떴다"
        n = 0
        while time.time() - t0 < secs:
            for c in st.tool("screen_capture", capture_id="ScreenCapture_1", datamodel_type="Client"):
                if c["type"] == "image":
                    n += 1
                    open(os.path.join(out, "%02d_%.1f.png" % (n, time.time() - t0)), "wb").write(base64.b64decode(c["data"]))
        print("찍음", n)
        log = "".join(c.get("text", "") for c in st.tool("get_console_output"))
        print("\n".join(l for l in log.splitlines() if "rror" in l or "Combat" in l or "attempt" in l)[:1500] or "오류 없음")
    finally:
        st.tool("start_stop_play", is_start=False)
        for i in range(8):  # 멈춘 직후엔 편집 쪽이 아직 안 받을 때가 있다 — 설정이 남은 채 저장되지 않게 될 때까지
            time.sleep(2)
            try:
                st.run(CLEAR)
                break
            except (Exception, SystemExit):
                if i == 7:
                    raise
finally:
    st.close()
