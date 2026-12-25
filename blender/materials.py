"""
PBR Material library for Blender 4.0+ Cycles & UE5-friendly export.
Uses real Poly Haven 2K maps + custom Vietnamese textures + physical rain wetness & rising-damp shaders.
"""
import bpy
from pathlib import Path

ASSETS_DIR = Path("/home/antigravity/vn-rain-alley-ue5/assets")
PBR_DIR = ASSETS_DIR / "pbr"
CUSTOM_DIR = ASSETS_DIR / "custom"
HDRI_DIR = ASSETS_DIR / "hdri"

_IMG_CACHE = {}


def load_image(path: Path, colorspace="sRGB"):
    key = (str(path), colorspace)
    if key in _IMG_CACHE and _IMG_CACHE[key].name in bpy.data.images:
        return _IMG_CACHE[key]
    img = bpy.data.images.load(str(path), check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    _IMG_CACHE[key] = img
    return img


def find_pbr_map(tid: str, suffix: str):
    tdir = PBR_DIR / tid
    for ext in (".png", ".jpg", ".jpeg"):
        p = tdir / f"{tid}_{suffix}{ext}"
        if p.exists():
            return p
    return None


def _new_mat(name: str):
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
        mat.node_tree.nodes.clear()
        return mat
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    return mat


def make_pbr_material(
    name: str,
    pbr_id: str,
    scale=(1.0, 1.0, 1.0),
    tint=(1.0, 1.0, 1.0, 1.0),
    tint_fac=0.0,
    rough_mult=0.72,
    rough_min=0.08,
    rough_max=0.92,
    normal_strength=1.15,
    metallic=0.0,
    wet_coat=0.35,
    coat_rough=0.14,
    rising_damp_height=0.0,
    damp_darkness=0.52,
    use_box_proj=False,
):
    """Builds a photorealistic wet/weathered PBR material using real Poly Haven 2K maps."""
    mat = _new_mat(name)
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (900, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (550, 0)
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = wet_coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-900, 0)
    mapping = nodes.new("ShaderNodeMapping")
    mapping.location = (-680, 0)
    mapping.inputs["Scale"].default_value = scale
    links.new(tex_coord.outputs["Object" if use_box_proj else "UV"], mapping.inputs["Vector"])

    def add_tex(suffix, cs, loc):
        p = find_pbr_map(pbr_id, suffix)
        if not p:
            return None
        n = nodes.new("ShaderNodeTexImage")
        n.location = loc
        n.image = load_image(p, cs)
        if use_box_proj:
            n.projection = "BOX"
            n.projection_blend = 0.25
        links.new(mapping.outputs["Vector"], n.inputs["Vector"])
        return n

    diff_n = add_tex("diff", "sRGB", (-360, 260))
    ao_n = add_tex("ao", "Non-Color", (-360, 40))
    rough_n = add_tex("rough", "Non-Color", (-360, -200))
    nor_n = add_tex("nor_gl", "Non-Color", (-360, -440))

    # Base color pipeline
    color_out = None
    if diff_n:
        color_out = diff_n.outputs["Color"]
        if ao_n:
            mix_ao = nodes.new("ShaderNodeMix")
            mix_ao.data_type = "RGBA"
            mix_ao.blend_type = "MULTIPLY"
            mix_ao.inputs["Factor"].default_value = 0.65
            mix_ao.location = (-60, 220)
            links.new(color_out, mix_ao.inputs[6])
            links.new(ao_n.outputs["Color"], mix_ao.inputs[7])
            color_out = mix_ao.outputs[2]

        if tint_fac > 0.001:
            mix_t = nodes.new("ShaderNodeMix")
            mix_t.data_type = "RGBA"
            mix_t.blend_type = "MULTIPLY"
            mix_t.inputs["Factor"].default_value = tint_fac
            mix_t.inputs[7].default_value = tint
            mix_t.location = (120, 240)
            links.new(color_out, mix_t.inputs[6])
            color_out = mix_t.outputs[2]
    else:
        bsdf.inputs["Base Color"].default_value = tint

    # Optional rising damp + green-dark moss staining near street level (authentic VN alley walls!)
    damp_fac_out = None
    if rising_damp_height > 0.01 and color_out is not None:
        geom = nodes.new("ShaderNodeNewGeometry")
        geom.location = (-900, 520)
        sep = nodes.new("ShaderNodeSeparateXYZ")
        sep.location = (-700, 520)
        links.new(geom.outputs["Position"], sep.inputs["Vector"])

        noise = nodes.new("ShaderNodeTexNoise")
        noise.location = (-700, 340)
        noise.inputs["Scale"].default_value = 2.4
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.65
        links.new(geom.outputs["Position"], noise.inputs["Vector"])

        # Perturb Z height with noise for organic uneven rising damp line
        n_shift = nodes.new("ShaderNodeMath")
        n_shift.operation = "MULTIPLY"
        n_shift.inputs[1].default_value = 0.55
        n_shift.location = (-500, 380)
        links.new(noise.outputs["Fac"], n_shift.inputs[0])

        z_mod = nodes.new("ShaderNodeMath")
        z_mod.operation = "ADD"
        z_mod.location = (-320, 480)
        links.new(sep.outputs["Z"], z_mod.inputs[0])
        links.new(n_shift.outputs["Value"], z_mod.inputs[1])

        ramp = nodes.new("ShaderNodeMapRange")
        ramp.location = (-120, 480)
        ramp.inputs["From Min"].default_value = 0.05
        ramp.inputs["From Max"].default_value = rising_damp_height + 0.35
        ramp.inputs["To Min"].default_value = 1.0
        ramp.inputs["To Max"].default_value = 0.0
        ramp.clamp = True
        links.new(z_mod.outputs["Value"], ramp.inputs["Value"])
        damp_fac_out = ramp.outputs["Result"]

        # Darken & tint slightly mossy greenish-brown near base of walls
        mix_damp = nodes.new("ShaderNodeMix")
        mix_damp.data_type = "RGBA"
        mix_damp.blend_type = "MULTIPLY"
        mix_damp.inputs[7].default_value = (
            damp_darkness * 0.85,
            damp_darkness * 0.96,
            damp_darkness * 0.78,
            1.0,
        )
        mix_damp.location = (300, 300)
        links.new(damp_fac_out, mix_damp.inputs["Factor"])
        links.new(color_out, mix_damp.inputs[6])
        color_out = mix_damp.outputs[2]

    if color_out is not None:
        links.new(color_out, bsdf.inputs["Base Color"])

    # Roughness pipeline (wet surfaces have reduced roughness)
    if rough_n:
        rmul = nodes.new("ShaderNodeMath")
        rmul.operation = "MULTIPLY"
        rmul.inputs[1].default_value = rough_mult
        rmul.location = (-40, -180)
        links.new(rough_n.outputs["Color"], rmul.inputs[0])

        rclamp = nodes.new("ShaderNodeMapRange")
        rclamp.location = (140, -180)
        rclamp.inputs["From Min"].default_value = 0.0
        rclamp.inputs["From Max"].default_value = 1.0
        rclamp.inputs["To Min"].default_value = rough_min
        rclamp.inputs["To Max"].default_value = rough_max
        rclamp.clamp = True
        links.new(rmul.outputs["Value"], rclamp.inputs["Value"])

        if damp_fac_out is not None:
            # Wet lower walls are shinier
            mix_r = nodes.new("ShaderNodeMix")
            mix_r.data_type = "FLOAT"
            mix_r.inputs[3].default_value = max(0.14, rough_min + 0.08)
            mix_r.location = (340, -160)
            links.new(damp_fac_out, mix_r.inputs["Factor"])
            links.new(rclamp.outputs["Result"], mix_r.inputs[2])
            links.new(mix_r.outputs[0], bsdf.inputs["Roughness"])
        else:
            links.new(rclamp.outputs["Result"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = rough_mult

    # Normal pipeline
    if nor_n:
        nmap = nodes.new("ShaderNodeNormalMap")
        nmap.location = (180, -420)
        nmap.inputs["Strength"].default_value = normal_strength
        links.new(nor_n.outputs["Color"], nmap.inputs["Color"])
        links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def make_wet_road_puddle_material(name="M_AlleyRoad_WetPuddles"):
    """
    Hero wet Vietnamese concrete/asphalt road shader with standing rain puddles,
    mirror-like puddle reflections, and active light-drizzle concentric ripple normals!
    Uses UV0 (0..1 across entire alley road) for puddle_mask, scaled UV for crisp 2K asphalt & ripples.
    """
    mat = _new_mat(name)
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1150, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (820, 0)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.62
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.015
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1150, 0)

    # Tiled mapping for asphalt 2K grain (4m wide x 21m long -> scale ~(2.2, 10.5))
    map_asph = nodes.new("ShaderNodeMapping")
    map_asph.location = (-900, 120)
    map_asph.inputs["Scale"].default_value = (2.4, 11.0, 1.0)
    links.new(tc.outputs["UV"], map_asph.inputs["Vector"])

    # Tiled mapping for raindrop ripples (fine scale across puddles)
    map_rip = nodes.new("ShaderNodeMapping")
    map_rip.location = (-900, -420)
    map_rip.inputs["Scale"].default_value = (3.5, 16.0, 1.0)
    links.new(tc.outputs["UV"], map_rip.inputs["Vector"])

    # Puddle mask (0..1 across road)
    n_pmask = nodes.new("ShaderNodeTexImage")
    n_pmask.location = (-560, 440)
    n_pmask.image = load_image(CUSTOM_DIR / "puddle_mask.png", "Non-Color")
    links.new(tc.outputs["UV"], n_pmask.inputs["Vector"])

    # Real asphalt_02 + concrete_floor_damaged_01
    n_diff = nodes.new("ShaderNodeTexImage")
    n_diff.location = (-560, 160)
    n_diff.image = load_image(find_pbr_map("asphalt_02", "diff"), "sRGB")
    links.new(map_asph.outputs["Vector"], n_diff.inputs["Vector"])

    n_rough = nodes.new("ShaderNodeTexImage")
    n_rough.location = (-560, -100)
    n_rough.image = load_image(find_pbr_map("asphalt_02", "rough"), "Non-Color")
    links.new(map_asph.outputs["Vector"], n_rough.inputs["Vector"])

    n_nor = nodes.new("ShaderNodeTexImage")
    n_nor.location = (-560, -340)
    n_nor.image = load_image(find_pbr_map("asphalt_02", "nor_gl"), "Non-Color")
    links.new(map_asph.outputs["Vector"], n_nor.inputs["Vector"])

    # Raindrop ripple normal map for standing puddles!
    n_rip = nodes.new("ShaderNodeTexImage")
    n_rip.location = (-560, -600)
    n_rip.image = load_image(CUSTOM_DIR / "puddle_ripples_normal.png", "Non-Color")
    links.new(map_rip.outputs["Vector"], n_rip.inputs["Vector"])

    # 1) Albedo: damp concrete (0.58 brightness) -> submerged puddle (0.28 brightness, physically wet dark!)
    damp_col = nodes.new("ShaderNodeMix")
    damp_col.data_type = "RGBA"
    damp_col.blend_type = "MULTIPLY"
    damp_col.inputs["Factor"].default_value = 1.0
    damp_col.inputs[7].default_value = (0.55, 0.56, 0.58, 1.0)
    damp_col.location = (-160, 220)
    links.new(n_diff.outputs["Color"], damp_col.inputs[6])

    wet_col = nodes.new("ShaderNodeMix")
    wet_col.data_type = "RGBA"
    wet_col.blend_type = "MULTIPLY"
    wet_col.inputs["Factor"].default_value = 1.0
    wet_col.inputs[7].default_value = (0.26, 0.27, 0.29, 1.0)
    wet_col.location = (-160, 40)
    links.new(n_diff.outputs["Color"], wet_col.inputs[6])

    mix_col = nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.location = (220, 200)
    links.new(n_pmask.outputs["Color"], mix_col.inputs["Factor"])
    links.new(damp_col.outputs[2], mix_col.inputs[6])
    links.new(wet_col.outputs[2], mix_col.inputs[7])
    links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    # 2) Roughness: damp asphalt (~0.24..0.44) -> standing puddle water (0.012 mirror!)
    damp_r = nodes.new("ShaderNodeMapRange")
    damp_r.location = (-160, -120)
    damp_r.inputs["To Min"].default_value = 0.18
    damp_r.inputs["To Max"].default_value = 0.44
    damp_r.clamp = True
    links.new(n_rough.outputs["Color"], damp_r.inputs["Value"])

    mix_r = nodes.new("ShaderNodeMix")
    mix_r.data_type = "FLOAT"
    mix_r.inputs[3].default_value = 0.012
    mix_r.location = (220, -60)
    links.new(n_pmask.outputs["Color"], mix_r.inputs["Factor"])
    links.new(damp_r.outputs["Result"], mix_r.inputs[2])
    links.new(mix_r.outputs[0], bsdf.inputs["Roughness"])

    # Coat Weight follows puddle mask (1.0 on puddles, 0.35 on damp concrete)
    if "Coat Weight" in bsdf.inputs:
        mix_coat = nodes.new("ShaderNodeMix")
        mix_coat.data_type = "FLOAT"
        mix_coat.inputs[2].default_value = 0.35
        mix_coat.inputs[3].default_value = 1.0
        mix_coat.location = (220, -220)
        links.new(n_pmask.outputs["Color"], mix_coat.inputs["Factor"])
        links.new(mix_coat.outputs[0], bsdf.inputs["Coat Weight"])

    # 3) Normal: asphalt bump outside puddles -> subtle raindrop ripple normal inside puddles!
    nmap_asph = nodes.new("ShaderNodeNormalMap")
    nmap_asph.location = (120, -380)
    nmap_asph.inputs["Strength"].default_value = 1.25
    links.new(n_nor.outputs["Color"], nmap_asph.inputs["Color"])

    nmap_rip = nodes.new("ShaderNodeNormalMap")
    nmap_rip.location = (120, -560)
    nmap_rip.inputs["Strength"].default_value = 0.22  # subtle crisp raindrop ripples!
    links.new(n_rip.outputs["Color"], nmap_rip.inputs["Color"])

    # Blend normals cleanly by blending tangent-space color BEFORE a single NormalMap node (physically clean!)
    # Neutral flat tangent normal = (0.5, 0.5, 1.0)
    mix_rip_strength = nodes.new("ShaderNodeMix")
    mix_rip_strength.data_type = "RGBA"
    mix_rip_strength.inputs["Factor"].default_value = 0.28
    mix_rip_strength.inputs[6].default_value = (0.5, 0.5, 1.0, 1.0)
    mix_rip_strength.location = (-140, -560)
    links.new(n_rip.outputs["Color"], mix_rip_strength.inputs[7])

    mix_nor_col = nodes.new("ShaderNodeMix")
    mix_nor_col.data_type = "RGBA"
    mix_nor_col.location = (220, -450)
    links.new(n_pmask.outputs["Color"], mix_nor_col.inputs["Factor"])
    links.new(n_nor.outputs["Color"], mix_nor_col.inputs[6])
    links.new(mix_rip_strength.outputs[2], mix_nor_col.inputs[7])

    nmap_final = nodes.new("ShaderNodeNormalMap")
    nmap_final.location = (520, -420)
    nmap_final.inputs["Strength"].default_value = 1.15
    links.new(mix_nor_col.outputs[2], nmap_final.inputs["Color"])
    links.new(nmap_final.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def make_custom_image_material(
    name: str,
    albedo_path: Path,
    emissive_path: Path = None,
    emission_strength=0.0,
    roughness=0.35,
    metallic=0.0,
    wet_coat=0.3,
    uv_scale=(1.0, 1.0, 1.0),
):
    mat = _new_mat(name)
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = wet_coat
        bsdf.inputs["Coat Roughness"].default_value = 0.12
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-650, 0)
    mp = nodes.new("ShaderNodeMapping")
    mp.location = (-440, 0)
    mp.inputs["Scale"].default_value = uv_scale
    links.new(tc.outputs["UV"], mp.inputs["Vector"])

    tex = nodes.new("ShaderNodeTexImage")
    tex.location = (-160, 140)
    tex.image = load_image(albedo_path, "sRGB")
    links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if emissive_path and emission_strength > 0:
        etex = nodes.new("ShaderNodeTexImage")
        etex.location = (-160, -180)
        etex.image = load_image(emissive_path, "sRGB")
        links.new(mp.outputs["Vector"], etex.inputs["Vector"])
        links.new(etex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    elif emission_strength > 0:
        links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    return mat


def make_simple_material(name, color, roughness=0.4, metallic=0.0, coat=0.2, emission=None, emission_strength=0.0, alpha=1.0, transmission=0.0):
    mat = _new_mat(name)
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (450, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (150, 0)
    bsdf.inputs["Base Color"].default_value = (*color[:3], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Alpha"].default_value = alpha
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.1
    if "Transmission Weight" in bsdf.inputs and transmission > 0:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if emission is not None and emission_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emission[:3], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_all_materials():
    """Creates and caches the full material palette for the Vietnamese Rainy Alley."""
    mats = {}
    mats["road_wet"] = make_wet_road_puddle_material("M_AlleyRoad_WetPuddles")
    mats["concrete_curb"] = make_pbr_material(
        "M_ConcreteCurb_Moss",
        "concrete_moss",
        scale=(1.2, 1.2, 1.2),
        tint=(0.76, 0.78, 0.75, 1.0),
        tint_fac=0.35,
        rough_mult=0.58,
        rough_min=0.18,
        wet_coat=0.45,
        use_box_proj=True,
    )
    mats["concrete_pole"] = make_pbr_material(
        "M_ConcretePole",
        "concrete_floor_damaged_01",
        scale=(1.5, 1.5, 1.5),
        tint=(0.68, 0.69, 0.67, 1.0),
        tint_fac=0.35,
        rough_mult=0.65,
        wet_coat=0.35,
        rising_damp_height=1.1,
        use_box_proj=True,
    )
    # Walls with authentic rising damp + realistic matte-satin wet plaster (no plastic specular hotspots!)
    mats["wall_yellow"] = make_pbr_material(
        "M_Wall_CafeYellow",
        "beige_wall_001",
        scale=(0.55, 0.55, 0.55),
        tint=(0.86, 0.72, 0.42, 1.0),
        tint_fac=0.72,
        rough_mult=0.88,
        rough_min=0.45,
        normal_strength=1.40,
        wet_coat=0.05,
        coat_rough=0.42,
        rising_damp_height=0.95,
        damp_darkness=0.40,
        use_box_proj=True,
    )
    mats["wall_teal"] = make_pbr_material(
        "M_Wall_OldTeal",
        "blue_plaster_weathered",
        scale=(0.5, 0.5, 0.5),
        tint=(0.68, 0.82, 0.78, 1.0),
        tint_fac=0.48,
        rough_mult=0.90,
        rough_min=0.46,
        normal_strength=1.40,
        wet_coat=0.05,
        coat_rough=0.44,
        rising_damp_height=1.05,
        damp_darkness=0.42,
        use_box_proj=True,
    )
    mats["wall_damaged"] = make_pbr_material(
        "M_Wall_DamagedBrickPlaster",
        "damaged_plaster",
        scale=(0.45, 0.45, 0.45),
        tint=(0.82, 0.78, 0.74, 1.0),
        tint_fac=0.25,
        rough_mult=0.86,
        rough_min=0.42,
        normal_strength=1.55,
        wet_coat=0.06,
        coat_rough=0.40,
        rising_damp_height=1.0,
        damp_darkness=0.42,
        use_box_proj=True,
    )
    mats["wall_grey"] = make_pbr_material(
        "M_Wall_DampGrey",
        "grey_plaster_02",
        scale=(0.5, 0.5, 0.5),
        tint=(0.74, 0.75, 0.73, 1.0),
        tint_fac=0.35,
        rough_mult=0.88,
        rough_min=0.45,
        normal_strength=1.40,
        wet_coat=0.06,
        coat_rough=0.42,
        rising_damp_height=1.1,
        damp_darkness=0.42,
        use_box_proj=True,
    )
    mats["wall_ochre"] = make_pbr_material(
        "M_Wall_EndOchre",
        "beige_wall_001",
        scale=(0.5, 0.5, 0.5),
        tint=(0.82, 0.64, 0.34, 1.0),
        tint_fac=0.78,
        rough_mult=0.90,
        rough_min=0.48,
        normal_strength=1.45,
        wet_coat=0.04,
        coat_rough=0.46,
        rising_damp_height=0.95,
        damp_darkness=0.42,
        use_box_proj=True,
    )
    mats["tin_roof"] = make_pbr_material(
        "M_TinRoof_Rusty",
        "rusty_corrugated_iron",
        scale=(0.9, 0.9, 0.9),
        rough_mult=0.52,
        rough_min=0.14,
        metallic=0.72,
        wet_coat=0.65,
        coat_rough=0.09,
        use_box_proj=True,
    )
    mats["shutter_rust"] = make_pbr_material(
        "M_MetalShutter_Rust",
        "rusted_shutter",
        scale=(0.8, 0.8, 0.8),
        tint=(0.64, 0.74, 0.80, 1.0),
        tint_fac=0.38,
        rough_mult=0.60,
        metallic=0.65,
        wet_coat=0.38,
        use_box_proj=True,
    )
    mats["iron_green"] = make_pbr_material(
        "M_IronGate_GreenRust",
        "green_metal_rust",
        scale=(1.4, 1.4, 1.4),
        rough_mult=0.54,
        metallic=0.62,
        wet_coat=0.42,
        use_box_proj=True,
    )
    mats["wood_dark"] = make_pbr_material(
        "M_Wood_Weathered",
        "wood_planks_dirt",
        scale=(1.2, 1.2, 1.2),
        tint=(0.62, 0.48, 0.36, 1.0),
        tint_fac=0.45,
        rough_mult=0.68,
        rough_min=0.32,
        wet_coat=0.18,
        coat_rough=0.25,
        use_box_proj=True,
    )
    mats["clay_roof"] = make_pbr_material(
        "M_ClayRoofTiles",
        "clay_roof_tiles_02",
        scale=(1.2, 1.2, 1.2),
        rough_mult=0.58,
        wet_coat=0.55,
        coat_rough=0.10,
        use_box_proj=True,
    )
    # Custom Vietnamese textures (balanced lightbox emission = 1.65 so red/yellow/blue text is RAZOR SHARP!)
    mats["sign_cafe"] = make_custom_image_material(
        "M_Sign_CafeLightbox",
        CUSTOM_DIR / "sign_cafe_albedo.png",
        CUSTOM_DIR / "sign_cafe_emissive.png",
        emission_strength=1.65,
        roughness=0.22,
        wet_coat=0.45,
    )
    mats["sign_taphoa"] = make_custom_image_material(
        "M_Sign_TapHoa",
        CUSTOM_DIR / "sign_taphoa_albedo.png",
        roughness=0.42,
        metallic=0.18,
        wet_coat=0.30,
    )
    mats["house_plate"] = make_custom_image_material(
        "M_HousePlate_42_18",
        CUSTOM_DIR / "house_plate_albedo.png",
        roughness=0.22,
        metallic=0.35,
        wet_coat=0.55,
    )
    mats["pole_flyer"] = make_custom_image_material(
        "M_PoleFlyer",
        CUSTOM_DIR / "pole_flyer_albedo.png",
        roughness=0.68,
        wet_coat=0.12,
    )
    mats["gach_bong"] = make_custom_image_material(
        "M_Tile_GachBong",
        CUSTOM_DIR / "gach_bong_albedo.png",
        roughness=0.36,
        wet_coat=0.28,
        uv_scale=(4.0, 5.5, 1.0),
    )
    mats["vn_calendar"] = make_custom_image_material(
        "M_VN_Calendar",
        CUSTOM_DIR / "vn_calendar_albedo.png",
        roughness=0.55,
        wet_coat=0.0,
    )
    mats["cafe_menu"] = make_custom_image_material(
        "M_Cafe_MenuBoard",
        CUSTOM_DIR / "cafe_menu_albedo.png",
        roughness=0.48,
        wet_coat=0.0,
    )
    mats["license_plate"] = make_custom_image_material(
        "M_VN_LicensePlate",
        CUSTOM_DIR / "license_plate_vn.png",
        roughness=0.24,
        metallic=0.30,
        wet_coat=0.55,
    )
    mats["cafe_wainscot"] = make_custom_image_material(
        "M_Cafe_WainscotTile",
        CUSTOM_DIR / "cafe_wainscot_tile.png",
        roughness=0.22,
        wet_coat=0.45,
        uv_scale=(3.5, 1.4, 1.0),
    )

    # Utility & prop materials
    mats["metal_dark"] = make_simple_material("M_Metal_DarkRusty", (0.10, 0.11, 0.12), roughness=0.42, metallic=0.82, coat=0.4)
    mats["metal_chrome"] = make_simple_material("M_Metal_Chrome", (0.76, 0.78, 0.80), roughness=0.14, metallic=0.96, coat=0.45)
    mats["pvc_white"] = make_simple_material("M_PVC_Pipe", (0.62, 0.64, 0.63), roughness=0.38, metallic=0.0, coat=0.35)
    mats["ac_beige"] = make_simple_material("M_AC_Unit", (0.64, 0.62, 0.56), roughness=0.44, metallic=0.15, coat=0.30)
    mats["cable_black"] = make_simple_material("M_Cable_Black", (0.03, 0.03, 0.035), roughness=0.32, metallic=0.05, coat=0.55)
    mats["plastic_red"] = make_simple_material("M_Plastic_RedStool", (0.58, 0.05, 0.04), roughness=0.24, metallic=0.0, coat=0.50)
    mats["plastic_blue"] = make_simple_material("M_Plastic_BlueStool", (0.05, 0.20, 0.50), roughness=0.24, metallic=0.0, coat=0.50)
    mats["moto_body"] = make_simple_material("M_Moto_DarkRed", (0.36, 0.025, 0.03), roughness=0.16, metallic=0.35, coat=0.88)
    mats["moto_shield"] = make_simple_material("M_Moto_CreamShield", (0.78, 0.77, 0.72), roughness=0.22, metallic=0.05, coat=0.72)
    mats["moto_seat"] = make_simple_material("M_Moto_BlackSeat", (0.05, 0.05, 0.055), roughness=0.34, metallic=0.0, coat=0.55)
    mats["moto_tail"] = make_simple_material("M_Moto_TailRed", (0.65, 0.02, 0.02), roughness=0.12, metallic=0.1, coat=0.8)
    mats["terracotta"] = make_simple_material("M_TerracottaPot", (0.42, 0.18, 0.11), roughness=0.68, metallic=0.0, coat=0.22)
    mats["foliage_green"] = make_simple_material("M_Foliage_WetLeaf", (0.07, 0.20, 0.05), roughness=0.26, metallic=0.0, coat=0.55)
    mats["bougainvillea"] = make_simple_material("M_Bougainvillea_Pink", (0.58, 0.05, 0.24), roughness=0.34, metallic=0.0, coat=0.40)
    mats["glass_clear"] = make_simple_material("M_Glass_Wet", (0.86, 0.92, 0.94), roughness=0.08, metallic=0.0, coat=0.6, alpha=0.34)
    mats["coffee_iced"] = make_simple_material("M_IcedCoffee", (0.16, 0.08, 0.03), roughness=0.12, metallic=0.0, coat=0.6)
    mats["wood_shutter_green"] = make_simple_material("M_WoodShutter_VN_Green", (0.09, 0.28, 0.18), roughness=0.55, metallic=0.0, coat=0.15)
    mats["lamp_warm"] = make_simple_material(
        "M_Lamp_WarmGlow", (1.0, 0.82, 0.52), roughness=0.15, emission=(1.0, 0.72, 0.34), emission_strength=18.0
    )
    mats["lamp_sodium"] = make_simple_material(
        "M_Lamp_SodiumGlow", (1.0, 0.76, 0.38), roughness=0.15, emission=(1.0, 0.66, 0.26), emission_strength=24.0
    )
    # Textured warm sheer curtain glow (no blown-out flat white window!)
    mats["window_warm_glow"] = make_custom_image_material(
        "M_Window_InteriorWarm",
        CUSTOM_DIR / "window_curtain_warm.png",
        CUSTOM_DIR / "window_curtain_warm.png",
        emission_strength=2.15,
        roughness=0.28,
        wet_coat=0.35,
    )
    # Translucent backlit drizzle streaks (delicate gossamer rain catching warm streetlights!)
    mats["rain_streak"] = make_simple_material(
        "M_Rain_DrizzleStreak",
        (0.84, 0.90, 0.98),
        roughness=0.06,
        metallic=0.0,
        coat=0.5,
        emission=(0.76, 0.82, 0.92),
        emission_strength=0.28,
        alpha=0.14,
    )
    return mats
