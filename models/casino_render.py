# -*- coding: utf-8 -*-
"""
casino_render.py — 2026-11-30 아트. 경매장(지하 카지노) 2판 1인칭 사진(눈 = 바닥 + 4.5, 렌즈 18). 작업대 렌더 — 유리·창유리·빛 표지는 숨김(Studio 에서 비침).
  "$BL" -b -P models/casino_render.py      → models/render/casino_<시점>.png
  python models/casino_render.py sheet     → models/render/casino_sheet.png
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "render")
E = 4.5
ZU, ZL1, ZL2, ZG = -28.0, 0.4 - 9 * 0.8875, 0.4 - 12 * 0.8875, 0.4


def zfc(y):
    return ZL2 - (y - 2.8) / 1.2 * 0.8875


V = [  # (꼬리, 카메라, 바라볼 점)
    ("gate_out", (0, -26, ZG + E), (0, 0, 6.0)),
    ("gate_door", (0, -10.5, ZG + E), (0, 3, -3.5)),
    ("stair_a", (0, -0.2, ZG - 4 * 0.8875 + E), (0, 14, -8.5)),
    ("landing1", (-2, 8.0, ZL1 + E), (6, 24, ZL1 + 2.5)),
    ("landing2", (9.5, -3.5, ZL2 + E), (19, 3, ZL2 + 3.0)),
    ("stair_c", (20, 7.0, zfc(7.0) + E), (20, 30, ZU + 3.0)),
    ("hall_in", (20, 27.5, ZU + E), (2, 50, ZU + 3.0)),
    ("hall_mid", (0, 33.0, ZU + E), (0, 63, ZU + 6.0)),
    ("cashier", (0, 35.5, ZU + E), (0, 27, ZU + 4.0)),
    ("roulette", (-6.4, 38.0, ZU + E), (-10.9, 43.5, ZU + 2.6)),
    ("cards", (-5.8, 49.5, ZU + E), (-11.0, 53.0, ZU + 2.4)),
    ("slots", (-17.5, 42.0, ZU + E), (-24.0, 44.5, ZU + 2.8)),
    ("bar", (-14.5, 50.5, ZU + E), (-16.5, 62, ZU + 4.5)),
    ("stage", (17, 48.5, ZU + E), (17, 61, ZU + 4.0)),
    ("wheel", (0, 51.5, ZU + E), (0, 63, ZU + 7.0)),
    ("auction_in", (27.5, 44, ZU + E), (50, 44, ZU + 3.5)),
    ("lectern", (43.0, 41.0, ZU + E), (48.6, 40.0, ZU + 4.4)),
    ("seats", (42.5, 47.5, ZU + E), (28, 36, ZU + 1.5)),
]


def sheet():
    from PIL import Image, ImageDraw
    tw, th, cols = 420, 280, 3
    rows = (len(V) + cols - 1) // cols
    im = Image.new("RGB", (cols * tw, rows * (th + 18)), (24, 26, 30))
    d = ImageDraw.Draw(im)
    for n, (tail, _, _) in enumerate(V):
        i, j = n % cols, n // cols
        p = os.path.join(OUT, "casino_%s.png" % tail)
        y = j * (th + 18)
        if os.path.exists(p):
            im.paste(Image.open(p).convert("RGB").resize((tw - 4, th)), (i * tw + 2, y + 18))
        d.text((i * tw + 6, y + 3), tail, fill=(255, 210, 120))
    out = os.path.join(OUT, "casino_sheet.png")
    im.save(out)
    print("sheet →", out)


def render():
    import bpy
    from mathutils import Vector
    sys.path.insert(0, HERE)
    import build_steam_town as T
    import build_steam_under as U
    T.L.clear_scene()
    for prefix, fn in (("CasGate", U.JOBS[0][2]), ("CasUnder", U.JOBS[1][2])):
        g = T.G(prefix)
        fn(g)
        for k in T.PAL:
            ob = g[k].finish()
            if not ob.data.polygons:
                bpy.data.objects.remove(ob, do_unlink=True)
                continue
            ob.hide_render = k in ("WinGlass", "Glass", "Vent", "LampPt", "Pane", "Cut")
    snow = T.L.material("SnowCap", T.PAL)
    for x0, x1, y0, y1 in ((-300, -11.6, -300, 300), (11.6, 300, -300, 300), (-11.6, 11.6, -300, -11.6), (-11.6, 11.6, 11.6, 300)):
        bpy.ops.mesh.primitive_plane_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, -0.02))
        p = bpy.context.active_object
        p.scale = (x1 - x0, y1 - y0, 1)
        p.data.materials.append(snow)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    sh = scene.display.shading
    sh.light, sh.color_type = "STUDIO", "MATERIAL"
    sh.show_cavity = True
    sh.background_type = "VIEWPORT"
    sh.background_color = (0.62, 0.72, 0.82)
    scene.render.resolution_x, scene.render.resolution_y = 840, 560
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    os.makedirs(OUT, exist_ok=True)
    for tail, loc, look in V:
        sh.show_shadows = tail == "gate_out"
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 18
        cam.data.clip_start, cam.data.clip_end = 0.1, 3000.0
        scene.render.filepath = os.path.join(OUT, "casino_%s.png" % tail)
        bpy.ops.render.render(write_still=True)
    print("done →", OUT)


argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
if argv[:1] == ["sheet"]:
    sheet()
else:
    render()
