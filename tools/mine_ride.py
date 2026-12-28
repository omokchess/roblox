# -*- coding: utf-8 -*-
"""mine_ride.py — 광산 큰 승강기를 플레이로 타 본다: 층 단추를 진짜로 눌러 1F → 층마다 → 1F. 칸·사람 높이, 문이 열렸나, 못 가는 B6, 안 이어진 층 잇기를 잰다.
  python tools/mine_ride.py <사진 폴더> [층,…] [버벅]   ·  지하 = 지하 승강기를 B6 → B5 → B3 → 1F 로 잇고 타기   (한 번에 1분쯤: 2F,8F / 1F,B6 처럼 나눠 돌린다. B6 = 안 이어진 층을 잇는 시험)"""
import base64
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mine_build as B  # noqa: E402
from studio_run import Studio  # noqa: E402

out, want = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "2F,5F,8F,1F").split(",")
os.makedirs(out, exist_ok=True)
st = Studio()
SMALL = want == ["지하"]
L = "local L=workspace.Surface['광산2']['승강기']['" + ("지하 승강기" if SMALL else "큰 승강기") + "'] local r=L.Cab.LiftRoot local me=game.Players:GetPlayers()[1].Character.HumanoidRootPart "
STATE = L + "local g={} for _,m in L:GetChildren() do if m.Name:find('^Gate_') and not m:FindFirstChildWhichIsA('BasePart').CanCollide then g[#g+1]=m.Name end end return string.format('칸 %.1f · 사람 %.1f(칸 가운데서 %.1f) · 열린 문 %s · 덮개 %s', r.Position.Y - @H@, me.Position.Y-3, (Vector3.new(me.Position.X,0,me.Position.Z)-Vector3.new(r.Position.X,0,r.Position.Z)).Magnitude, table.concat(g,','), tostring(L:FindFirstChild('Hatch') and L.Hatch:FindFirstChildWhichIsA('BasePart').CanCollide))"
cu, cv = B.W(538) - 1952, B.Z(320) - 600                                                  # 대륙 자리(tools/continent.py)


def shot(name, cam, at):
    for q in st.tool("screen_capture", capture_id="ScreenCapture_1", datamodel_type="Client", camera_position=cam, look_at_position=at):
        if q["type"] == "image":
            open(os.path.join(out, name + ".png"), "wb").write(base64.b64decode(q["data"]))


def press(name):
    """단추 쪽을 보게 한 뒤(게임 카메라 그대로) 화면의 그 자리를 누른다"""
    x, y = st.run(L + "local b=L.Cab.Buttons['%s'] local c=workspace.CurrentCamera c.CameraType=Enum.CameraType.Scriptable c.CFrame=CFrame.lookAt(b.Position+Vector3.new(7,1,1),b.Position) task.wait(.1) c.CameraType=Enum.CameraType.Custom task.wait(.6) local v=c:WorldToViewportPoint(b.Position) return math.floor(v.X)..' '..math.floor(v.Y - game:GetService('GuiService'):GetGuiInset().Y)" % name, "Client").split()
    st.tool("user_mouse_input", datamodel_type="Client", actions=[dict(action="moveTo", x=int(x), y=int(y)), dict(action="wait", wait_time_ms=300), dict(action="mouseButtonClick", mouse_button="left")])


def small():
    """지하 승강기: 안쪽(아래)에서 층마다 이은 뒤 단추로 오르내린다"""
    base = st.run(L + "return r.Position.Y-8", "Server").strip()
    state = lambda: st.run(STATE.replace("@H@", base), "Server")  # noqa: E731
    print("처음", state(), flush=True)
    y = 8
    for f in ("B6", "B5", "B3"):
        st.run("local L=workspace.Surface['광산2']['승강기']['지하 승강기'] local p=L.Call_%s.Position game.Players:GetPlayers()[1].Character:PivotTo(CFrame.new(p.X,%f,p.Z-5))" % (f, B.FL[f] + 4), "Server")
        time.sleep(2.5)
        st.run("local p=workspace.Surface['광산2']['승강기']['지하 승강기'].Call_%s.ProximityPrompt p:InputHoldBegin() task.wait(.8) p:InputHoldEnd()" % f, "Client")
        time.sleep(abs(y - B.FL[f]) / 45 + 3)
        y = B.FL[f]
        print("부름", f, state(), flush=True)
    st.run(L + "me.Parent:PivotTo(CFrame.new(r.Position.X,%f,r.Position.Z))" % (y + 4), "Server")
    time.sleep(2)
    for f in ("1F", "B6", "B5", "1F"):
        x, v = st.run(L + "local b=L.Cab.Buttons['%s'] local c=workspace.CurrentCamera local d=(r.Position-b.Position)*Vector3.new(1,0,1) c.CameraType=Enum.CameraType.Scriptable c.CFrame=CFrame.lookAt(b.Position+d.Unit*6+Vector3.new(0,1,0),b.Position) task.wait(.1) c.CameraType=Enum.CameraType.Custom task.wait(.6) local v=c:WorldToViewportPoint(b.Position) return math.floor(v.X)..' '..math.floor(v.Y - game:GetService('GuiService'):GetGuiInset().Y)" % f, "Client").split()
        st.tool("user_mouse_input", datamodel_type="Client", actions=[dict(action="moveTo", x=int(x), y=int(v)), dict(action="wait", wait_time_ms=300), dict(action="mouseButtonClick", mouse_button="left")])
        time.sleep(abs(y - B.FL[f]) / 45 + 3)
        y = B.FL[f]
        print("탐", f, state(), flush=True)


def main():
    st.tool("start_stop_play", is_start=True)
    time.sleep(11)
    try:
        st.run("game.Players:GetPlayers()[1].Character:PivotTo(CFrame.new(%f,12,%f))" % (cu, cv), "Server")
        time.sleep(3)
        st.run("for _, g in game.Players.LocalPlayer.PlayerGui:GetChildren() do if g:IsA('ScreenGui') then g.Enabled = false end end", "Client")
        if SMALL:
            return small()
        base = st.run(L + "return r.Position.Y-8", "Server").strip()
        state = lambda: st.run(STATE.replace("@H@", base), "Server")  # noqa: E731
        print("처음", state(), flush=True)
        y = 8
        shot("button", [B.W(540), 13, B.Z(311)], [B.W(526), 11, B.Z(309)])
        for f in [f for f in want if f != "B6"]:
            press(f)
            t = abs(B.FL[f] - y) / 50 + 1.6
            if "버벅" in sys.argv:                                                          # 달리는 동안 화면을 0.7초씩 네 번 멎게 한다: 바닥을 뚫고 떨어지지 않아야 한다
                st.run("for _=1,4 do local t=os.clock() while os.clock()-t<.7 do end task.wait(.25) end", "Client")
            time.sleep(t / 2)
            print("  가는 길", state(), flush=True)
            time.sleep(t / 2 + .6)
            y = B.FL[f]
            print(f, state(), flush=True)
            shot("ride_" + f, [cu + 9, y + 9, cv + 9], [cu - 40, y + 2, cv - 14])
            shot("out_" + f, [cu - 34, y + 13, cv + 44], [cu - 4, y + 12, cv])                       # 밖에서 본 칸과 탑
        print("바퀴", st.run(L + "return tostring(L.Wheels:FindFirstChildWhichIsA('Model'):GetPivot().Rotation)..' 줄 '..tostring(L.Cable.Size)", "Client"))
        shot("top", [cu - 62, 580, cv + 62], [cu - 14, 552, cv])
        if "B6" not in want:
            return
        press("B6")
        time.sleep(2)
        print("안 이어진 B6 를 눌러 봄", state(), flush=True)
        st.run("game.Players:GetPlayers()[1].Character:PivotTo(CFrame.new(%f,%f,%f))" % (B.W(518) - 1952, B.FL["B6"] + 4, cv - 6), "Server")
        time.sleep(3)
        st.run("local p=workspace.Surface['광산2']['승강기']['큰 승강기'].Call_B6.ProximityPrompt p:InputHoldBegin() task.wait(.6) p:InputHoldEnd()", "Client")
        time.sleep((y - B.FL["B6"]) / 50 + 3)
        print("B6 에서 이은 뒤", state(), flush=True)
        shot("B6_call", [B.W(480), B.FL["B6"] + 14, cv - 20], [B.W(526), B.FL["B6"] + 6, cv])
        print('단추', st.run(L + "return tostring(L.Call_B6.ProximityPrompt.Enabled)..' '..L.Call_B6.ProximityPrompt.ActionText", 'Server'))
    finally:
        st.tool("start_stop_play", is_start=False)
        st.close()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
