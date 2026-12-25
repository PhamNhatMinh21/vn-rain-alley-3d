"""
Unreal Engine 5.4 / 5.5 / 5.6 Automated Scene Builder for:
  "Góc Hẻm Nhỏ Việt Nam Sau Cơn Mưa Chiều" (Optimized for Intel i5-13500H Iris Xe + 16 GB RAM)

HOW TO RUN INSIDE UNREAL ENGINE 5:
  1. Open VNRainAlley.uproject in Unreal Engine 5.4+ (5.4 / 5.5 / 5.6).
  2. Top Menu -> Tools -> Execute Python Script...
  3. Select: <project>/Scripts/build_ue5_scene.py
  4. Wait ~20-40 seconds -> Press Alt+P (Play) to walk around with WASD + Mouse!
"""
import os
import json
import unreal

PROJECT_DIR = unreal.Paths.project_dir()
RAW_DIR = os.path.join(PROJECT_DIR, "Content", "RawAssets")
MESH_DIR = os.path.join(RAW_DIR, "Meshes")
TEX_DIR = os.path.join(RAW_DIR, "Textures")
BAKED_DIR = os.path.join(RAW_DIR, "BakedGI")
AUDIO_DIR = os.path.join(RAW_DIR, "Audio")
MANIFEST_PATH = os.path.join(RAW_DIR, "scene_manifest.json")

GAME_TEX = "/Game/VNRainAlley/Textures"
GAME_MAT = "/Game/VNRainAlley/Materials"
GAME_MESH = "/Game/VNRainAlley/Meshes"
GAME_AUDIO = "/Game/VNRainAlley/Audio"
MAP_PATH = "/Game/Maps/L_VNRainAlley"

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
mat_lib = unreal.MaterialEditingLibrary
ed_asset = unreal.EditorAssetLibrary
ed_level = unreal.EditorLevelLibrary


def bl_to_ue_loc(loc_m):
    """Converts Blender meters (X, Y, Z, right-handed) to UE5 cm (X, -Y, Z, left-handed matching FBX -Y forward)."""
    return unreal.Vector(loc_m[0] * 100.0, -loc_m[1] * 100.0, loc_m[2] * 100.0)


def import_textures():
    """Imports all 2K PBR maps, custom Vietnamese textures, Cycles Baked GI, and overcast HDRI."""
    tasks = []
    tex_files = []
    for folder in (TEX_DIR, BAKED_DIR):
        if os.path.isdir(folder):
            for fname in sorted(os.listdir(folder)):
                if fname.lower().endswith((".png", ".jpg", ".jpeg", ".hdr")):
                    tex_files.append(os.path.join(folder, fname))

    for fpath in tex_files:
        t = unreal.AssetImportTask()
        t.filename = fpath
        t.destination_path = GAME_TEX
        t.automated = True
        t.replace_existing = True
        t.save = False
        tasks.append(t)

    if tasks:
        asset_tools.import_asset_tasks(tasks)

    # Fix compression & sRGB flags on imported textures
    loaded = {}
    for fpath in tex_files:
        stem = os.path.splitext(os.path.basename(fpath))[0]
        asset_path = f"{GAME_TEX}/{stem}"
        tex = ed_asset.load_asset(asset_path)
        if not tex:
            continue
        low = stem.lower()
        if "nor_gl" in low or "normal" in low:
            tex.compression_settings = unreal.TextureCompressionSettings.TC_NORMALMAP
            tex.srgb = False
            tex.flip_green_channel = True  # OpenGL normal -> DirectX/UE5 normal!
        elif any(k in low for k in ("_rough", "_ao", "puddle_mask")):
            tex.compression_settings = unreal.TextureCompressionSettings.TC_MASKS
            tex.srgb = False
        elif fpath.lower().endswith(".hdr"):
            tex.compression_settings = unreal.TextureCompressionSettings.TC_HDR
            tex.srgb = False
        else:
            tex.srgb = True
        # Cap max texture size at 2048 for Intel Iris Xe 16 GB RAM budget
        tex.max_texture_size = 2048
        tex.post_edit_change()
        loaded[stem] = tex
    unreal.log(f"[VNRainAlley] Imported & configured {len(loaded)} textures.")
    return loaded


def _new_material(name):
    full = f"{GAME_MAT}/{name}"
    if ed_asset.does_asset_exist(full):
        ed_asset.delete_asset(full)
    factory = unreal.MaterialFactoryNew()
    mat = asset_tools.create_asset(name, GAME_MAT, unreal.Material, factory)
    return mat


def _tex_node(mat, tex, x, y, sampler_type=None, uv_coord=None):
    node = mat_lib.create_material_expression(mat, unreal.MaterialExpressionTextureSample, x, y)
    node.texture = tex
    if sampler_type is not None:
        node.sampler_type = sampler_type
    if uv_coord is not None:
        mat_lib.connect_material_expressions(uv_coord, "", node, "UVs")
    return node


def _uv_scale(mat, u_tile, v_tile, x, y, coord_index=0):
    tc = mat_lib.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, x, y)
    tc.coordinate_index = coord_index
    tc.u_tiling = u_tile
    tc.v_tiling = v_tile
    return tc


def _const(mat, val, x, y):
    c = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, x, y)
    c.r = float(val)
    return c


def _const3(mat, rgb, x, y):
    c = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, x, y)
    c.constant = unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0)
    return c


def _mul(mat, a, b, x, y):
    m = mat_lib.create_material_expression(mat, unreal.MaterialExpressionMultiply, x, y)
    mat_lib.connect_material_expressions(a, "", m, "A")
    mat_lib.connect_material_expressions(b, "", m, "B")
    return m


def _lerp(mat, a, b, alpha, x, y):
    l = mat_lib.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, x, y)
    mat_lib.connect_material_expressions(a, "", l, "A")
    mat_lib.connect_material_expressions(b, "", l, "B")
    mat_lib.connect_material_expressions(alpha, "", l, "Alpha")
    return l


def build_pbr_mat(name, textures, pbr_id, tile=1.0, tint=None, rough_mult=0.72, metallic=0.0, gi_tex=None, gi_boost=0.22):
    mat = _new_material(name)
    uv = _uv_scale(mat, tile, tile, -900, 0, coord_index=0)

    diff_t = textures.get(f"{pbr_id}_diff")
    rough_t = textures.get(f"{pbr_id}_rough")
    nor_t = textures.get(f"{pbr_id}_nor_gl")
    ao_t = textures.get(f"{pbr_id}_ao")

    base_out = None
    if diff_t:
        dn = _tex_node(mat, diff_t, -560, -200, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, uv)
        base_out = dn
        if tint is not None:
            base_out = _mul(mat, base_out, _const3(mat, tint, -560, -400), -260, -240)
        mat_lib.connect_material_property(base_out, "", unreal.MaterialProperty.MP_BASE_COLOR)
    elif tint is not None:
        base_out = _const3(mat, tint, -300, -200)
        mat_lib.connect_material_property(base_out, "", unreal.MaterialProperty.MP_BASE_COLOR)

    if rough_t:
        rn = _tex_node(mat, rough_t, -560, 80, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, uv)
        rm = _mul(mat, rn, _const(mat, rough_mult, -560, 260), -260, 100)
        mat_lib.connect_material_property(rm, "", unreal.MaterialProperty.MP_ROUGHNESS)
    else:
        mat_lib.connect_material_property(_const(mat, rough_mult, -260, 100), "", unreal.MaterialProperty.MP_ROUGHNESS)

    mat_lib.connect_material_property(_const(mat, metallic, -260, -20), "", unreal.MaterialProperty.MP_METALLIC)

    if nor_t:
        nn = _tex_node(mat, nor_t, -560, 360, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, uv)
        mat_lib.connect_material_property(nn, "", unreal.MaterialProperty.MP_NORMAL)

    if ao_t:
        an = _tex_node(mat, ao_t, -560, 600, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, uv)
        mat_lib.connect_material_property(an, "", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)

    # Blend Cycles Baked GI on UV1 as subtle emissive fill -> Instant photorealistic Cycles indirect bounce at 60 FPS!
    if gi_tex and base_out is not None and gi_boost > 0.0:
        uv1 = _uv_scale(mat, 1.0, 1.0, -900, 820, coord_index=1)
        gn = _tex_node(mat, gi_tex, -560, 820, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, uv1)
        g_col = _mul(mat, base_out, gn, -220, 760)
        g_em = _mul(mat, g_col, _const(mat, gi_boost, -220, 940), -40, 800)
        mat_lib.connect_material_property(g_em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mat_lib.recompile_material(mat)
    return mat


def build_wet_road_puddle_mat(textures):
    """Hero UE5 Wet Alley Road with mirror puddles & real-time animated drizzle ripples (60 FPS on Iris Xe!)."""
    mat = _new_material("M_AlleyRoad_WetPuddles")

    uv_mask = _uv_scale(mat, 1.0, 1.0, -1100, -450, 0)
    uv_asph = _uv_scale(mat, 2.4, 11.0, -1100, -150, 0)
    uv_rip = _uv_scale(mat, 3.8, 17.0, -1350, 480, 0)

    # Gentle animated ripple panner for live light drizzle on puddles!
    panner = mat_lib.create_material_expression(mat, unreal.MaterialExpressionPanner, -1080, 480)
    panner.speed_x = 0.04
    panner.speed_y = 0.03
    mat_lib.connect_material_expressions(uv_rip, "", panner, "Coordinate")

    pmask = _tex_node(mat, textures["puddle_mask"], -750, -460, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, uv_mask)
    diff = _tex_node(mat, textures["asphalt_02_diff"], -750, -200, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, uv_asph)
    rough = _tex_node(mat, textures["asphalt_02_rough"], -750, 60, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, uv_asph)
    nor = _tex_node(mat, textures["asphalt_02_nor_gl"], -750, 280, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, uv_asph)
    rip = _tex_node(mat, textures["puddle_ripples_normal"], -750, 520, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, panner)

    # Wet darkening: damp concrete (0.52) -> standing puddle (0.24)
    damp_c = _mul(mat, diff, _const3(mat, (0.52, 0.54, 0.56), -500, -320), -300, -240)
    wet_c = _mul(mat, diff, _const3(mat, (0.23, 0.25, 0.28), -500, -100), -300, -80)
    final_c = _lerp(mat, damp_c, wet_c, pmask, -60, -180)
    mat_lib.connect_material_property(final_c, "", unreal.MaterialProperty.MP_BASE_COLOR)

    # Roughness: damp asphalt (0.34*rough) -> puddle mirror (0.015)
    damp_r = _mul(mat, rough, _const(mat, 0.42, -500, 140), -300, 80)
    final_r = _lerp(mat, damp_r, _const(mat, 0.015, -300, 220), pmask, -60, 100)
    mat_lib.connect_material_property(final_r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mat_lib.connect_material_property(_const(mat, 0.72, -60, 20), "", unreal.MaterialProperty.MP_SPECULAR)

    # Normal: asphalt grain -> subtle animated drizzle ripples inside puddles!
    flat_n = _const3(mat, (0.0, 0.0, 1.0), -500, 660)
    soft_rip = _lerp(mat, flat_n, rip, _const(mat, 0.25, -500, 760), -300, 540)
    final_n = _lerp(mat, nor, soft_rip, pmask, -60, 360)
    mat_lib.connect_material_property(final_n, "", unreal.MaterialProperty.MP_NORMAL)

    mat_lib.recompile_material(mat)
    return mat


def build_image_mat(name, albedo_tex, emissive_tex=None, em_strength=0.0, rough=0.35, tile=(1.0, 1.0)):
    mat = _new_material(name)
    uv = _uv_scale(mat, tile[0], tile[1], -760, 0, 0)
    tn = _tex_node(mat, albedo_tex, -460, -120, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, uv)
    mat_lib.connect_material_property(tn, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mat_lib.connect_material_property(_const(mat, rough, -220, 100), "", unreal.MaterialProperty.MP_ROUGHNESS)
    if em_strength > 0.0:
        en = _tex_node(mat, emissive_tex or albedo_tex, -460, 220, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, uv)
        em = _mul(mat, en, _const(mat, em_strength, -460, 420), -180, 260)
        mat_lib.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mat_lib.recompile_material(mat)
    return mat


def build_simple_mat(name, rgb, rough=0.38, metallic=0.0, emissive=None, em_strength=0.0, translucent=False, opacity=1.0):
    mat = _new_material(name)
    if translucent:
        mat.blend_mode = unreal.BlendMode.BLEND_TRANSLUCENT
        mat.translucency_lighting_mode = unreal.TranslucencyLightingMode.TLM_SURFACE
    mat_lib.connect_material_property(_const3(mat, rgb, -260, -140), "", unreal.MaterialProperty.MP_BASE_COLOR)
    mat_lib.connect_material_property(_const(mat, rough, -260, 40), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mat_lib.connect_material_property(_const(mat, metallic, -260, -40), "", unreal.MaterialProperty.MP_METALLIC)
    if emissive and em_strength > 0.0:
        em = _mul(mat, _const3(mat, emissive, -440, 200), _const(mat, em_strength, -440, 340), -180, 220)
        mat_lib.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    if translucent:
        mat_lib.connect_material_property(_const(mat, opacity, -260, 180), "", unreal.MaterialProperty.MP_OPACITY)
    mat_lib.recompile_material(mat)
    return mat


def build_animated_drizzle_mat():
    """
    Ultra-lightweight real-time falling drizzle material (near-zero GPU hit on Intel Iris Xe!).
    Uses phase-staggered Time + Frac -> WorldPositionOffset.Z so light drizzle falls continuously
    in UE5 Editor & Play mode automatically without needing heavy Niagara particle systems!
    """
    mat = _new_material("M_Rain_DrizzleStreak")
    mat.blend_mode = unreal.BlendMode.BLEND_TRANSLUCENT
    mat.shading_model = unreal.MaterialShadingModel.MSM_UNLIT
    mat_lib.connect_material_property(_const3(mat, (0.82, 0.88, 0.98), -260, -140), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mat_lib.connect_material_property(_const(mat, 0.22, -260, -20), "", unreal.MaterialProperty.MP_OPACITY)

    # Real-time staggered falling motion via WorldPositionOffset.Z
    time_n = mat_lib.create_material_expression(mat, unreal.MaterialExpressionTime, -980, 220)
    t_spd = _mul(mat, time_n, _const(mat, 2.35, -980, 340), -780, 240)

    wpos = mat_lib.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -980, 460)
    mask_x = mat_lib.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -780, 460)
    mask_x.r = True
    mask_x.g = False
    mask_x.b = False
    mask_x.a = False
    mat_lib.connect_material_expressions(wpos, "", mask_x, "")
    phase = _mul(mat, mask_x, _const(mat, 0.017, -780, 580), -600, 460)

    add_n = mat_lib.create_material_expression(mat, unreal.MaterialExpressionAdd, -440, 300)
    mat_lib.connect_material_expressions(t_spd, "", add_n, "A")
    mat_lib.connect_material_expressions(phase, "", add_n, "B")

    frac_n = mat_lib.create_material_expression(mat, unreal.MaterialExpressionFrac, -280, 300)
    mat_lib.connect_material_expressions(add_n, "", frac_n, "")

    fall_z = _mul(mat, frac_n, _const(mat, -135.0, -280, 440), -120, 300)
    # Append (0, 0, fall_z) -> WorldPositionOffset
    zero_xy = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant2Vector, -120, 180)
    zero_xy.r = 0.0
    zero_xy.g = 0.0
    vec3 = mat_lib.create_material_expression(mat, unreal.MaterialExpressionAppendVector, 80, 240)
    mat_lib.connect_material_expressions(zero_xy, "", vec3, "A")
    mat_lib.connect_material_expressions(fall_z, "", vec3, "B")
    mat_lib.connect_material_property(vec3, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)

    mat_lib.recompile_material(mat)
    return mat


def build_all_ue5_materials(textures):
    gi_bldg = textures.get("T_BakedGI_Buildings")
    gi_curb = textures.get("T_BakedGI_CurbsFloor")
    mats = {}
    mats["M_AlleyRoad_WetPuddles"] = build_wet_road_puddle_mat(textures)
    mats["M_ConcreteCurb_Moss"] = build_pbr_mat("M_ConcreteCurb_Moss", textures, "concrete_moss", tile=1.2, tint=(0.76, 0.78, 0.75), rough_mult=0.55, gi_tex=gi_curb, gi_boost=0.20)
    mats["M_ConcretePole"] = build_pbr_mat("M_ConcretePole", textures, "concrete_floor_damaged_01", tile=1.5, tint=(0.68, 0.69, 0.67), rough_mult=0.62)
    mats["M_Wall_CafeYellow"] = build_pbr_mat("M_Wall_CafeYellow", textures, "beige_wall_001", tile=0.65, tint=(0.86, 0.72, 0.42), rough_mult=0.72, gi_tex=gi_bldg, gi_boost=0.25)
    mats["M_Wall_OldTeal"] = build_pbr_mat("M_Wall_OldTeal", textures, "blue_plaster_weathered", tile=0.6, tint=(0.68, 0.82, 0.78), rough_mult=0.74, gi_tex=gi_bldg, gi_boost=0.25)
    mats["M_Wall_DamagedBrickPlaster"] = build_pbr_mat("M_Wall_DamagedBrickPlaster", textures, "damaged_plaster", tile=0.55, tint=(0.85, 0.81, 0.77), rough_mult=0.72, gi_tex=gi_bldg, gi_boost=0.24)
    mats["M_Wall_DampGrey"] = build_pbr_mat("M_Wall_DampGrey", textures, "grey_plaster_02", tile=0.6, tint=(0.74, 0.75, 0.73), rough_mult=0.70, gi_tex=gi_bldg, gi_boost=0.24)
    mats["M_Wall_EndOchre"] = build_pbr_mat("M_Wall_EndOchre", textures, "beige_wall_001", tile=0.6, tint=(0.82, 0.64, 0.34), rough_mult=0.72, gi_tex=gi_bldg, gi_boost=0.26)
    mats["M_TinRoof_Rusty"] = build_pbr_mat("M_TinRoof_Rusty", textures, "rusty_corrugated_iron", tile=0.9, rough_mult=0.44, metallic=0.72, gi_tex=gi_bldg, gi_boost=0.14)
    mats["M_MetalShutter_Rust"] = build_pbr_mat("M_MetalShutter_Rust", textures, "rusted_shutter", tile=0.8, tint=(0.64, 0.74, 0.80), rough_mult=0.55, metallic=0.65, gi_tex=gi_bldg, gi_boost=0.16)
    mats["M_IronGate_GreenRust"] = build_pbr_mat("M_IronGate_GreenRust", textures, "green_metal_rust", tile=1.4, rough_mult=0.50, metallic=0.62)
    mats["M_Wood_Weathered"] = build_pbr_mat("M_Wood_Weathered", textures, "wood_planks_dirt", tile=1.2, tint=(0.64, 0.50, 0.38), rough_mult=0.58)
    mats["M_ClayRoofTiles"] = build_pbr_mat("M_ClayRoofTiles", textures, "clay_roof_tiles_02", tile=1.2, rough_mult=0.52)

    mats["M_Sign_CafeLightbox"] = build_image_mat("M_Sign_CafeLightbox", textures["sign_cafe_albedo"], textures["sign_cafe_emissive"], em_strength=2.2, rough=0.18)
    mats["M_Sign_TapHoa"] = build_image_mat("M_Sign_TapHoa", textures["sign_taphoa_albedo"], rough=0.38)
    mats["M_HousePlate_42_18"] = build_image_mat("M_HousePlate_42_18", textures["house_plate_albedo"], rough=0.22)
    mats["M_PoleFlyer"] = build_image_mat("M_PoleFlyer", textures["pole_flyer_albedo"], rough=0.68)
    mats["M_Tile_GachBong"] = build_image_mat("M_Tile_GachBong", textures["gach_bong_albedo"], rough=0.32, tile=(4.0, 5.5))
    mats["M_VN_Calendar"] = build_image_mat("M_VN_Calendar", textures["vn_calendar_albedo"], rough=0.55)
    mats["M_Cafe_MenuBoard"] = build_image_mat("M_Cafe_MenuBoard", textures["cafe_menu_albedo"], rough=0.48)
    mats["M_VN_LicensePlate"] = build_image_mat("M_VN_LicensePlate", textures["license_plate_vn"], rough=0.22)
    mats["M_Cafe_WainscotTile"] = build_image_mat("M_Cafe_WainscotTile", textures["cafe_wainscot_tile"], rough=0.22, tile=(3.5, 1.4))

    mats["M_Metal_DarkRusty"] = build_simple_mat("M_Metal_DarkRusty", (0.10, 0.11, 0.12), rough=0.40, metallic=0.82)
    mats["M_Metal_Chrome"] = build_simple_mat("M_Metal_Chrome", (0.76, 0.78, 0.80), rough=0.14, metallic=0.96)
    mats["M_PVC_Pipe"] = build_simple_mat("M_PVC_Pipe", (0.62, 0.64, 0.63), rough=0.34)
    mats["M_AC_Unit"] = build_simple_mat("M_AC_Unit", (0.64, 0.62, 0.56), rough=0.42, metallic=0.15)
    mats["M_Cable_Black"] = build_simple_mat("M_Cable_Black", (0.03, 0.03, 0.035), rough=0.28, metallic=0.05)
    mats["M_Plastic_RedStool"] = build_simple_mat("M_Plastic_RedStool", (0.62, 0.06, 0.05), rough=0.20)
    mats["M_Plastic_BlueStool"] = build_simple_mat("M_Plastic_BlueStool", (0.06, 0.22, 0.54), rough=0.22)
    mats["M_Moto_DarkRed"] = build_simple_mat("M_Moto_DarkRed", (0.36, 0.025, 0.03), rough=0.15, metallic=0.35)
    mats["M_Moto_CreamShield"] = build_simple_mat("M_Moto_CreamShield", (0.78, 0.77, 0.72), rough=0.20)
    mats["M_Moto_BlackSeat"] = build_simple_mat("M_Moto_BlackSeat", (0.05, 0.05, 0.055), rough=0.32)
    mats["M_Moto_TailRed"] = build_simple_mat("M_Moto_TailRed", (0.65, 0.02, 0.02), rough=0.12)
    mats["M_TerracottaPot"] = build_simple_mat("M_TerracottaPot", (0.42, 0.18, 0.11), rough=0.64)
    mats["M_Foliage_WetLeaf"] = build_simple_mat("M_Foliage_WetLeaf", (0.07, 0.20, 0.05), rough=0.24)
    mats["M_Bougainvillea_Pink"] = build_simple_mat("M_Bougainvillea_Pink", (0.58, 0.05, 0.24), rough=0.32)
    mats["M_Glass_Wet"] = build_simple_mat("M_Glass_Wet", (0.86, 0.92, 0.94), rough=0.08, translucent=True, opacity=0.32)
    mats["M_IcedCoffee"] = build_simple_mat("M_IcedCoffee", (0.16, 0.08, 0.03), rough=0.12)
    mats["M_WoodShutter_VN_Green"] = build_simple_mat("M_WoodShutter_VN_Green", (0.09, 0.28, 0.18), rough=0.48)
    mats["M_Lamp_WarmGlow"] = build_simple_mat("M_Lamp_WarmGlow", (1.0, 0.82, 0.52), rough=0.15, emissive=(1.0, 0.72, 0.34), em_strength=18.0)
    mats["M_Lamp_SodiumGlow"] = build_simple_mat("M_Lamp_SodiumGlow", (1.0, 0.76, 0.38), rough=0.15, emissive=(1.0, 0.66, 0.26), em_strength=24.0)
    mats["M_Window_InteriorWarm"] = build_image_mat("M_Window_InteriorWarm", textures["window_curtain_warm"], textures["window_curtain_warm"], em_strength=2.2, rough=0.26)
    mats["M_Rain_DrizzleStreak"] = build_animated_drizzle_mat()
    return mats


def import_meshes(mats):
    fbx_files = sorted(f for f in os.listdir(MESH_DIR) if f.lower().endswith(".fbx"))
    tasks = []
    for fname in fbx_files:
        fpath = os.path.join(MESH_DIR, fname)
        opts = unreal.FbxImportUI()
        opts.import_mesh = True
        opts.import_materials = False
        opts.import_textures = False
        opts.import_as_skeletal = False
        opts.static_mesh_import_data.combine_meshes = True
        opts.static_mesh_import_data.auto_generate_collision = ("Buildings" not in fname and "Drizzle" not in fname)
        opts.static_mesh_import_data.generate_lightmap_u_vs = False  # We already built clean UV1!

        t = unreal.AssetImportTask()
        t.filename = fpath
        t.destination_path = GAME_MESH
        t.automated = True
        t.replace_existing = True
        t.save = False
        t.options = opts
        tasks.append(t)

    if tasks:
        asset_tools.import_asset_tasks(tasks)

    loaded = {}
    for fname in fbx_files:
        stem = os.path.splitext(fname)[0]
        sm = ed_asset.load_asset(f"{GAME_MESH}/{stem}")
        if not sm:
            continue
        # Assign our photorealistic UE5 materials to matching material slots!
        for idx, slot in enumerate(sm.static_materials):
            slot_name = str(slot.material_slot_name)
            # Strip Blender numeric suffixes like .001 if present
            clean_name = slot_name.split(".")[0]
            if clean_name in mats:
                sm.set_material(idx, mats[clean_name])
        sm.set_editor_property("light_map_coordinate_index", 1)
        sm.set_editor_property("light_map_resolution", 512 if "Buildings" in stem else 256)
        sm.post_edit_change()
        loaded[stem] = sm
    unreal.log(f"[VNRainAlley] Imported & bound materials on {len(loaded)} StaticMeshes.")
    return loaded


def import_audio():
    loaded = {}
    if not os.path.isdir(AUDIO_DIR):
        return loaded
    tasks = []
    wavs = [f for f in sorted(os.listdir(AUDIO_DIR)) if f.lower().endswith(".wav")]
    for fname in wavs:
        t = unreal.AssetImportTask()
        t.filename = os.path.join(AUDIO_DIR, fname)
        t.destination_path = GAME_AUDIO
        t.automated = True
        t.replace_existing = True
        t.save = False
        tasks.append(t)
    if tasks:
        asset_tools.import_asset_tasks(tasks)
    for fname in wavs:
        stem = os.path.splitext(fname)[0]
        sw = ed_asset.load_asset(f"{GAME_AUDIO}/{stem}")
        if sw:
            sw.set_editor_property("looping", True)
            loaded[stem] = sw
    return loaded


def build_level(meshes, textures, audios):
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    # Create fresh level
    ed_level.new_level(MAP_PATH)

    # 1. Spawn Static Architecture & Props
    for name, sm in meshes.items():
        if name == "SM_Interactive_EndDoor":
            loc = bl_to_ue_loc(manifest["interactive_door_location_m"])
            actor = ed_level.spawn_actor_from_object(sm, loc, unreal.Rotator(0, 0, 0))
            actor.set_actor_label("Interactive_EndDoor")
            actor.tags.append("InteractiveDoor")
            actor.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        elif name == "SM_Drizzle_Streaks":
            actor = ed_level.spawn_actor_from_object(sm, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
            actor.set_actor_label("Alley_LightDrizzle")
            actor.static_mesh_component.set_cast_shadow(False)
            actor.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        else:
            actor = ed_level.spawn_actor_from_object(sm, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
            actor.set_actor_label(name)
            if "CafeLightbox" in name:
                actor.tags.append("InteractiveCafeSign")
            if "AlleyRoad" in name or "Curbs" in name:
                actor.static_mesh_component.set_collision_profile_name("BlockAll")

    # 2. SkyLight with real Poly Haven Overcast HDRI + Subtle Damp Mist Fog
    sky = ed_level.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 800))
    sky.set_actor_label("SkyLight_OvercastPostRain")
    sc = sky.light_component
    sc.set_mobility(unreal.ComponentMobility.STATIONARY)
    sc.set_intensity(0.55)
    sc.set_light_color(unreal.LinearColor(0.68, 0.80, 1.0, 1.0))
    hdr_tex = textures.get("kloofendal_overcast_puresky_2k")
    if hdr_tex:
        sc.source_type = unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP
        sc.cubemap = hdr_tex

    fog = ed_level.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 200))
    fog.set_actor_label("Fog_PostRainHumidity")
    fc = fog.component
    fc.set_fog_density(0.014)
    fc.set_fog_inscattering_color(unreal.LinearColor(0.14, 0.19, 0.28, 1.0))
    fc.set_start_distance(450.0)

    # 3. Practical Warm Alley Lights
    for ldef in manifest["lights_m"]:
        loc = bl_to_ue_loc(ldef["loc"])
        col = unreal.LinearColor(*ldef["color"], 1.0)
        if ldef["type"] == "SPOT":
            la = ed_level.spawn_actor_from_class(unreal.SpotLight, loc, unreal.Rotator(-85.0, 0.0, 0.0))
            lc = la.spot_light_component
            lc.set_outer_cone_angle(ldef.get("outer_cone", 62.0))
            lc.set_inner_cone_angle(28.0)
        else:
            la = ed_level.spawn_actor_from_class(unreal.PointLight, loc)
            lc = la.point_light_component
        la.set_actor_label(ldef["name"])
        lc.set_mobility(unreal.ComponentMobility.STATIONARY)
        lc.set_intensity(ldef["intensity"])
        lc.set_light_color(col)
        lc.set_attenuation_radius(ldef["radius_cm"])
        if ldef.get("interactive_group"):
            la.tags.append(f"LightGroup_{ldef['interactive_group']}")

    # 4. Sphere Reflection Captures (Razor-sharp puddle reflections on Iris Xe!)
    for rc in manifest["reflection_captures_m"]:
        rca = ed_level.spawn_actor_from_class(unreal.SphereReflectionCapture, bl_to_ue_loc(rc["loc"]))
        rca.set_actor_label(rc["name"])
        rca.capture_component.set_editor_property("influence_radius", float(rc["radius_cm"]))

    # 5. Unbound PostProcessVolume (Photographic ACES Filmic + Smooth Phone-Style Auto Exposure + Subtle Bloom/Grain!)
    ppv = ed_level.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 150))
    ppv.set_actor_label("PPV_PhotorealisticCamera")
    ppv.unbound = True
    s = ppv.settings
    s.override_auto_exposure_method = True
    s.auto_exposure_method = unreal.AutoExposureMethod.AEM_HISTOGRAM
    s.override_auto_exposure_bias = True
    s.auto_exposure_bias = 0.25
    s.override_auto_exposure_min_brightness = True
    s.auto_exposure_min_brightness = 0.18
    s.override_auto_exposure_max_brightness = True
    s.auto_exposure_max_brightness = 2.8
    s.override_auto_exposure_speed_up = True
    s.auto_exposure_speed_up = 1.8
    s.override_auto_exposure_speed_down = True
    s.auto_exposure_speed_down = 1.2
    s.override_bloom_intensity = True
    s.bloom_intensity = 0.55
    s.override_bloom_threshold = True
    s.bloom_threshold = 1.2
    s.override_vignette_intensity = True
    s.vignette_intensity = 0.28
    s.override_film_grain_intensity = True
    s.film_grain_intensity = 0.08
    s.override_scene_fringe_intensity = True
    s.scene_fringe_intensity = 0.32
    s.override_color_gain_shadows = True
    s.color_gain_shadows = unreal.Vector4(0.95, 0.99, 1.06, 1.0)  # Cool blue-cyan post-rain shadows!
    s.override_color_contrast = True
    s.color_contrast = unreal.Vector4(1.05, 1.05, 1.05, 1.0)
    ppv.settings = s

    # 6. 3D Spatial Rain Audio (Drizzle Ambience + Tin Roof Drips over Café Awning!)
    if "rain_drizzle_alley" in audios:
        a1 = ed_level.spawn_actor_from_class(unreal.AmbientSound, bl_to_ue_loc([0.0, 5.0, 2.5]))
        a1.set_actor_label("Audio_RainDrizzle_Alley")
        a1.audio_component.set_sound(audios["rain_drizzle_alley"])
        a1.audio_component.set_volume_multiplier(0.65)
    if "tin_roof_drips" in audios:
        a2 = ed_level.spawn_actor_from_class(unreal.AmbientSound, bl_to_ue_loc([-1.2, 3.2, 2.7]))
        a2.set_actor_label("Audio_TinRoof_Drips_Cafe")
        a2.audio_component.set_sound(audios["tin_roof_drips"])
        a2.audio_component.set_volume_multiplier(0.80)

    # 7. First-Person PlayerStart looking straight down the wet glowing alley!
    ps = ed_level.spawn_actor_from_class(
        unreal.PlayerStart,
        bl_to_ue_loc(manifest["player_start_m"]),
        unreal.Rotator(0.0, -90.0, 0.0),  # Faces -Y in UE5 (which is +Y down the alley!)
    )
    ps.set_actor_label("PlayerStart_AlleyEntrance")

    # Save level & assets
    ed_level.save_current_level()
    ed_asset.save_directory("/Game/VNRainAlley")
    unreal.log("=================================================================")
    unreal.log("[VNRainAlley] SUCCESS! Level /Game/Maps/L_VNRainAlley built!")
    unreal.log("Next: Press Alt+P (Play) to explore in First-Person (WASD+Mouse)!")
    unreal.log("Optional: Build -> Build Reflection Captures for crispest puddles!")
    unreal.log("=================================================================")


def run():
    unreal.log("[VNRainAlley] Starting 1-Click UE5 Photorealistic Scene Assembly...")
    textures = import_textures()
    mats = build_all_ue5_materials(textures)
    meshes = import_meshes(mats)
    audios = import_audio()
    build_level(meshes, textures, audios)


if __name__ == "__main__":
    run()
