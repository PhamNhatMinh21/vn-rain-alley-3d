"""
Exports Unity-native FBX meshes (Y-up, -Z forward, triangulated, clean UV0+UV1)
and copies optimized PBR textures, Cycles Baked GI, HDRI, and 3D rain audio
into unity_project/Assets/VNRainAlley/.
"""
import os
import json
import math
import shutil
from pathlib import Path
import bpy
try:
    from PIL import Image
except ImportError:
    Image = None

PROJECT_ROOT = Path("/home/antigravity/vn-rain-alley-ue5")
BLEND_PATH = PROJECT_ROOT / "blender" / "vn_rain_alley.blend"
ASSETS_DIR = PROJECT_ROOT / "assets"
BAKED_SRC = PROJECT_ROOT / "ue5_project" / "Content" / "RawAssets" / "BakedGI"

UNITY_ROOT = PROJECT_ROOT / "unity_project"
U_ASSETS = UNITY_ROOT / "Assets" / "VNRainAlley"
U_MESH = U_ASSETS / "Meshes"
U_TEX = U_ASSETS / "Textures"
U_AUDIO = U_ASSETS / "Audio"

for d in (U_MESH, U_TEX, U_AUDIO):
    d.mkdir(parents=True, exist_ok=True)


def deselect_all():
    bpy.ops.object.select_all(action="DESELECT")


def prepare_and_join(col_name, target_name, exclude=None):
    exclude = set(exclude or [])
    if col_name not in bpy.data.collections:
        return None
    objs = [o for o in list(bpy.data.collections[col_name].objects) if o.name not in exclude and o.type in ("MESH", "CURVE")]
    mesh_objs = []
    for o in objs:
        deselect_all()
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        if o.parent is not None:
            mw = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = mw
        if o.type == "CURVE":
            bpy.ops.object.convert(target="MESH")
            o = bpy.context.view_layer.objects.active
        elif o.type == "MESH" and o.modifiers:
            for mod in list(o.modifiers):
                try:
                    bpy.ops.object.modifier_apply(modifier=mod.name)
                except Exception:
                    pass
        if o.type == "MESH" and len(o.data.polygons) > 0:
            if not o.data.uv_layers:
                o.data.uv_layers.new(name="UVMap")
            else:
                o.data.uv_layers[0].name = "UVMap"
            mesh_objs.append(o)
    if not mesh_objs:
        return None
    deselect_all()
    for o in mesh_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]
    if len(mesh_objs) > 1:
        bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = target_name
    joined.data.name = target_name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return joined


def export_unity_fbx(obj, out_path: Path):
    if obj is None:
        return
    deselect_all()
    obj.hide_render = False
    obj.hide_viewport = False
    mod = obj.modifiers.new("_Unity_Tri", "TRIANGULATE")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    # Unity native FBX settings: -Z forward, Y up, apply_scale_options='FBX_SCALE_UNITS'
    bpy.ops.export_scene.fbx(
        filepath=str(out_path),
        use_selection=True,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_UNITS",
        bake_space_transform=True,
        axis_forward="Z",
        axis_up="Y",
        object_types={"MESH"},
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",
        use_tspace=True,
        path_mode="STRIP",
        embed_textures=False,
    )
    if mod.name in obj.modifiers:
        obj.modifiers.remove(mod)
    print(f"Unity FBX: {out_path.name} ({out_path.stat().st_size // 1024} KB)")


def copy_unity_assets():
    """Copy PBR textures (compressing huge 2K normal PNGs cleanly so git clone is super fast!), custom signs, Baked GI, HDRI, WAV."""
    # Poly Haven maps
    pbr_root = ASSETS_DIR / "pbr"
    for tdir in sorted(pbr_root.iterdir()):
        if not tdir.is_dir():
            continue
        for f in sorted(tdir.iterdir()):
            if any(f.stem.endswith(s) for s in ("_diff", "_rough", "_ao")):
                shutil.copy2(f, U_TEX / f.name)
            elif f.stem.endswith("_nor_gl"):
                # Keep sharp 1024px PNG for fast git clone + fast Intel Iris Xe VRAM loading (road stays 2048!)
                dst = U_TEX / f.name
                if Image is not None and f.stat().st_size > 2_500_000 and "asphalt" not in f.name:
                    im = Image.open(f)
                    im = im.resize((1024, 1024), Image.LANCZOS)
                    im.save(dst, optimize=True)
                else:
                    shutil.copy2(f, dst)
    # Custom 2K Vietnamese signage, puddle mask, ripples, curtain, license plate, wainscot
    for f in sorted((ASSETS_DIR / "custom").iterdir()):
        if f.suffix.lower() in (".png", ".jpg"):
            shutil.copy2(f, U_TEX / f.name)
    # Overcast HDRI
    for f in sorted((ASSETS_DIR / "hdri").iterdir()):
        if f.suffix.lower() == ".hdr":
            shutil.copy2(f, U_TEX / f.name)
    # Cycles Baked GI maps
    if BAKED_SRC.exists():
        for f in sorted(BAKED_SRC.iterdir()):
            if f.suffix.lower() == ".png":
                shutil.copy2(f, U_TEX / f.name)
    # 3D Rain Audio WAVs
    for f in sorted((ASSETS_DIR / "audio").iterdir()):
        if f.suffix.lower() == ".wav":
            shutil.copy2(f, U_AUDIO / f.name)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
    road_obj = bpy.data.objects.get("SM_AlleyRoad_Main")
    curbs_obj = prepare_and_join("01_Ground", "SM_AlleyCurbs_And_Floor", exclude={"SM_AlleyRoad_Main"})

    lb_names = {
        "SM_CafeLightbox_Frame", "SM_CafeLightbox_Arm1", "SM_CafeLightbox_Arm2",
        "SM_CafeLightbox_FaceFront", "SM_CafeLightbox_FaceBack"
    }
    lb_col = bpy.data.collections.new("03b_LB_Unity")
    bpy.context.scene.collection.children.link(lb_col)
    for n in lb_names:
        o = bpy.data.objects.get(n)
        if o:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            lb_col.objects.link(o)
    lb_obj = prepare_and_join("03b_LB_Unity", "SM_Interactive_CafeLightbox")

    bldg_obj = prepare_and_join("02_Buildings", "SM_AlleyBuildings_Main")
    props_obj = prepare_and_join("03_Props_Cafe", "SM_AlleyProps_StreetLife")
    util_obj = prepare_and_join("04_Utilities_Cables", "SM_AlleyUtilities_PoleCables")
    door_obj = bpy.data.objects.get("SM_Interactive_EndDoor")

    export_unity_fbx(road_obj, U_MESH / "SM_AlleyRoad_Wet.fbx")
    export_unity_fbx(curbs_obj, U_MESH / "SM_AlleyCurbs_And_Floor.fbx")
    export_unity_fbx(bldg_obj, U_MESH / "SM_AlleyBuildings_Main.fbx")
    export_unity_fbx(lb_obj, U_MESH / "SM_Interactive_CafeLightbox.fbx")
    export_unity_fbx(props_obj, U_MESH / "SM_AlleyProps_StreetLife.fbx")
    export_unity_fbx(util_obj, U_MESH / "SM_AlleyUtilities_PoleCables.fbx")
    if door_obj:
        saved = door_obj.location.copy()
        door_obj.location = (0, 0, 0)
        export_unity_fbx(door_obj, U_MESH / "SM_Interactive_EndDoor.fbx")
        door_obj.location = saved

    copy_unity_assets()
    print("UNITY FBX & ASSETS READY!")


if __name__ == "__main__":
    main()
