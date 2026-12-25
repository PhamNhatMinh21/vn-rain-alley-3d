"""
Assembles the entire Vietnamese Rainy Alley scene in Blender 4.0+,
sets up post-rain overcast HDRI + practical warm lights + AgX Cycles rendering,
saves vn_rain_alley.blend, and renders multi-angle inspection shots.
"""
import os
import sys
import math
from pathlib import Path
import bpy
from mathutils import Vector

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from materials import build_all_materials, load_image, HDRI_DIR
from mod_ground import build_ground
from mod_buildings import build_buildings
from mod_props_and_utilities import build_props_and_utilities
from geom_utils import ensure_collection

PROJECT_ROOT = SCRIPT_DIR.parent
RENDERS_DIR = PROJECT_ROOT / "renders"
RENDERS_DIR.mkdir(parents=True, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_world_overcast_dusk():
    """Cool blue-grey post-rain overcast sky (5:15 PM) using real Poly Haven HDRI."""
    world = bpy.data.worlds.new("W_PostRainAlley")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (600, 0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (350, 0)
    bg.inputs["Strength"].default_value = 0.42  # moody post-rain dusk so warm lamps POP!

    # Slight cool blue-hour tint on overcast HDRI
    tint = nt.nodes.new("ShaderNodeMix")
    tint.data_type = "RGBA"
    tint.blend_type = "MULTIPLY"
    tint.inputs["Factor"].default_value = 0.55
    tint.inputs[7].default_value = (0.64, 0.78, 1.0, 1.0)
    tint.location = (120, 0)

    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.location = (-200, 0)
    hdr_path = HDRI_DIR / "kloofendal_overcast_puresky_2k.hdr"
    if hdr_path.exists():
        env.image = load_image(hdr_path, "Linear")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-660, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-440, 0)
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(35))

    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], tint.inputs[6])
    nt.links.new(tint.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _add_light(name, ltype, loc, color, energy, radius=0.15, rot=(0, 0, 0), spot_size=1.8, spot_blend=0.55, col=None):
    ldata = bpy.data.lights.new(name=name, type=ltype)
    ldata.color = color
    ldata.energy = energy
    if ltype in ("POINT", "SPOT"):
        ldata.shadow_soft_size = radius
    if ltype == "SPOT":
        ldata.spot_size = spot_size
        ldata.spot_blend = spot_blend
    elif ltype == "AREA":
        ldata.size = radius
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    lobj.location = loc
    lobj.rotation_euler = rot
    col.objects.link(lobj)
    return lobj


def setup_lights():
    col = ensure_collection("06_Lights")

    # 1. Warm hanging bulb inside café alcove (spills golden light onto wet alley!)
    _add_light("L_CafeInterior", "POINT", (-2.85, 3.30, 2.32), (1.0, 0.70, 0.36), 210.0, radius=0.22, col=col)
    # 2. Gentle warm spill below the Café Lightbox sign (no glossy reflection orb on the acrylic sign!)
    l_sign = _add_light("L_CafeSign_Glow", "POINT", (-1.35, 3.35, 1.85), (1.0, 0.76, 0.42), 48.0, radius=0.14, col=col)
    l_sign.visible_glossy = False
    # 3. Hero overhead Sodium Streetlamp on concrete utility pole (casts dramatic wet sheen & puddle reflection!)
    _add_light(
        "L_StreetLamp_Sodium",
        "SPOT",
        (0.60, 7.35, 5.52),
        (1.0, 0.66, 0.28),
        920.0,
        radius=0.30,
        rot=(0.06, -0.10, 0.0),
        spot_size=math.radians(122),
        spot_blend=0.62,
        col=col,
    )
    # 4. Warm porch light over Tạp Hóa Cô Ba signboard
    _add_light("L_TapHoa_Porch", "POINT", (1.45, 8.90, 2.38), (1.0, 0.74, 0.40), 115.0, radius=0.22, col=col)
    # 5. Warm porch beacon at end of alley (leads the eye down the wet alley!)
    _add_light("L_EndHouse_Porch", "POINT", (-0.15, 15.95, 2.46), (1.0, 0.68, 0.34), 165.0, radius=0.24, col=col)
    # 6. Warm foyer light behind interactive end door
    _add_light("L_EndFoyer", "POINT", (-0.15, 17.60, 2.30), (1.0, 0.74, 0.42), 110.0, radius=0.20, col=col)
    # 7. Subtle cool-blue rain-mist rim light from alley exit bend for atmospheric depth
    _add_light("L_FarBend_SkyFill", "AREA", (3.8, 18.8, 4.8), (0.58, 0.76, 1.0), 340.0, radius=2.5, rot=(0.5, -0.5, 0.0), col=col)
    # 8. Soft foreground spill from a nearby off-camera house porch to catch foreground puddles!
    _add_light("L_Fore_PorchSpill", "POINT", (-1.5, -0.8, 2.8), (1.0, 0.76, 0.46), 60.0, radius=0.35, col=col)


def _add_camera(name, loc, target, lens=28.0, fstop=2.8, col=None):
    cdata = bpy.data.cameras.new(name)
    cdata.lens = lens
    cdata.sensor_width = 36.0
    cdata.clip_start = 0.05
    cdata.clip_end = 150.0
    cdata.dof.use_dof = True
    cdata.dof.focus_distance = (Vector(target) - Vector(loc)).length
    cdata.dof.aperture_fstop = fstop

    cobj = bpy.data.objects.new(name, cdata)
    cobj.location = loc
    direction = Vector(target) - Vector(loc)
    cobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(cobj)
    return cobj


def setup_cameras():
    col = ensure_collection("07_Cameras")
    cams = {}
    # Main First-Person POV looking down the wet alley (classic handheld phone 26mm perspective!)
    cams["main_pov"] = _add_camera("Cam_MainPOV", (0.34, -0.55, 1.54), (-0.12, 7.8, 1.62), lens=25.0, fstop=5.6, col=col)
    # Close-up inspecting Cafe Lightbox, stools, iced coffee, calendar, menu, and wet puddle reflection
    cams["cafe_close"] = _add_camera("Cam_CafeClose", (0.98, 0.85, 1.42), (-1.55, 3.35, 1.38), lens=30.0, fstop=4.0, col=col)
    # Mid-alley shot inspecting Utility Pole flyers, Tap Hoa sign, Bougainvillea balcony, End Door
    cams["mid_alley"] = _add_camera("Cam_MidAlley", (-0.52, 4.55, 1.54), (0.30, 10.8, 1.92), lens=26.0, fstop=5.6, col=col)
    bpy.context.scene.camera = cams["main_pov"]
    return cams


def configure_cycles(samples=48, res_x=960, res_y=540):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.sample_clamp_direct = 8.0
    sc.cycles.sample_clamp_indirect = 2.8
    try:
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 3
    sc.cycles.transparent_max_bounces = 6

    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"

    # AgX Filmic color management (photographic highlight roll-off!)
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        sc.view_settings.view_transform = "Filmic"
        sc.view_settings.look = "Medium High Contrast"
    sc.view_settings.exposure = 0.20

    # Subtle compositor glare (realistic wet-air bloom around glowing streetlamp without washing out text!)
    sc.use_nodes = True
    ct = sc.node_tree
    ct.nodes.clear()
    rl = ct.nodes.new("CompositorNodeRLayers")
    rl.location = (-300, 0)
    glare = ct.nodes.new("CompositorNodeGlare")
    glare.location = (0, 0)
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.mix = -0.55
    glare.threshold = 2.2
    glare.size = 7
    comp = ct.nodes.new("CompositorNodeComposite")
    comp.location = (300, 0)
    ct.links.new(rl.outputs["Image"], glare.inputs["Image"])
    ct.links.new(glare.outputs["Image"], comp.inputs["Image"])


def main():
    # Parse optional args after "--"
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    tag = "r1"
    samples = 40
    res_x, res_y = 960, 540
    shots = ["main_pov", "cafe_close", "mid_alley"]
    for a in argv:
        if a.startswith("tag="):
            tag = a.split("=", 1)[1]
        elif a.startswith("samples="):
            samples = int(a.split("=", 1)[1])
        elif a.startswith("res="):
            rx, ry = a.split("=", 1)[1].split("x")
            res_x, res_y = int(rx), int(ry)
        elif a.startswith("shots="):
            shots = a.split("=", 1)[1].split(",")

    clear_scene()
    mats = build_all_materials()
    build_ground(mats)
    build_buildings(mats)
    build_props_and_utilities(mats)
    setup_world_overcast_dusk()
    setup_lights()
    cams = setup_cameras()
    configure_cycles(samples=samples, res_x=res_x, res_y=res_y)

    # Save master .blend file
    blend_path = SCRIPT_DIR / "vn_rain_alley.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print(f"Saved Blender master file: {blend_path}")

    # Render requested shots
    for s in shots:
        if s not in cams:
            continue
        bpy.context.scene.camera = cams[s]
        out_path = RENDERS_DIR / f"{tag}_{s}.png"
        bpy.context.scene.render.filepath = str(out_path)
        print(f"Rendering {s} -> {out_path} ({res_x}x{res_y}, {samples} spp)...")
        bpy.ops.render.render(write_still=True)
        print(f"Finished {out_path}")


if __name__ == "__main__":
    main()
