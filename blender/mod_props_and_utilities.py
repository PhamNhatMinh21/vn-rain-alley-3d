"""
Builds hero Vietnamese alley props, signage, street life, concrete utility pole,
tangled overhead power/telecom cables, AC units, potted plants/bougainvillea, vintage bicycle,
and subtle backlit active light drizzle (mưa lác đác)!
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector
from geom_utils import (
    ensure_collection,
    make_box,
    make_plane_uv,
    make_cylinder,
    make_catenary_cable,
    assign_mat,
    box_uv_project,
)


def _make_plastic_stool(name, loc, mat, col, rot_z=0.0):
    """Iconic molded Vietnamese low plastic street stool (ghế nhựa đẩu)."""
    x, y, z = loc
    # Seat top (slightly beveled square)
    make_box(f"{name}_Seat", (x, y, z + 0.27), (0.24, 0.24, 0.028), mat, col, bevel=0.012, rot=(0, 0, rot_z))
    # 4 slightly splayed legs
    c, s = math.cos(rot_z), math.sin(rot_z)
    for i, (lx, ly) in enumerate(((-0.095, -0.095), (0.095, -0.095), (0.095, 0.095), (-0.095, 0.095))):
        wx = x + lx * c - ly * s
        wy = y + lx * s + ly * c
        make_box(f"{name}_Leg_{i}", (wx, wy, z + 0.135), (0.032, 0.032, 0.27), mat, col, bevel=0.005, rot=(0, 0, rot_z))
    # Lower cross rim
    make_box(f"{name}_Rim1", (x, y, z + 0.11), (0.21, 0.018, 0.026), mat, col, rot=(0, 0, rot_z))
    make_box(f"{name}_Rim2", (x, y, z + 0.11), (0.018, 0.21, 0.026), mat, col, rot=(0, 0, rot_z))


def _make_potted_plant(name, loc, mats, col, seed=1, size=1.0, flowering=False):
    """Terracotta pot with multi-blade wet tropical foliage (lưỡi hổ / cây kiểng / hoa giấy)."""
    rng = random.Random(seed)
    x, y, z = loc
    pot_h = 0.28 * size
    pot_r = 0.15 * size
    make_cylinder(f"{name}_Pot", (x, y, z + pot_h * 0.5), pot_r * 0.78, pot_h, 14, mats["terracotta"], col, r_top=pot_r)
    make_cylinder(f"{name}_Rim", (x, y, z + pot_h - 0.02 * size), pot_r * 1.07, 0.04 * size, 14, mats["terracotta"], col)
    make_cylinder(f"{name}_Soil", (x, y, z + pot_h - 0.03 * size), pot_r * 0.90, 0.02, 12, mats["wood_dark"], col)

    # Organic radiating leaves
    n_leaves = 14 if not flowering else 24
    for i in range(n_leaves):
        ang = (i / n_leaves) * 2.0 * math.pi + rng.uniform(-0.2, 0.2)
        tilt = rng.uniform(0.18, 0.72)
        lh = rng.uniform(0.28, 0.56) * size
        lw = rng.uniform(0.055, 0.095) * size
        lx = x + math.cos(ang) * math.sin(tilt) * lh * 0.48
        ly = y + math.sin(ang) * math.sin(tilt) * lh * 0.48
        lz = z + pot_h + math.cos(tilt) * lh * 0.45
        lmat = mats["bougainvillea"] if (flowering and rng.random() < 0.42) else mats["foliage_green"]
        make_box(
            f"{name}_Leaf_{i}",
            (lx, ly, lz),
            (lw, 0.008, lh),
            lmat,
            col,
            bevel=0.002,
            rot=(tilt, 0.0, ang + math.pi * 0.5),
        )


def _make_vintage_bicycle(name, loc, rot_z, mats, col):
    """Crisp silhouette vintage Vietnamese bicycle (xe đạp cũ) leaning near wall."""
    x, y, z = loc
    # Build in local helper space then parent to empty or transform directly
    parent = bpy.data.objects.new(name, None)
    parent.location = (x, y, z)
    parent.rotation_euler = (0.14, 0.0, rot_z)  # slight realistic lean against wall!
    col.objects.link(parent)

    def add_child(obj):
        obj.parent = parent
        return obj

    # Two wheels (radius 0.32m, wheelbase 1.04m along Y)
    for wi, wy in enumerate((-0.52, 0.52)):
        # Tire torus via bmesh
        mesh = bpy.data.meshes.new(f"{name}_Tire_{wi}")
        bm = bmesh.new()
        n_ring, n_tube = 28, 10
        R, r = 0.32, 0.022
        rings = []
        for ir in range(n_ring):
            th = ir * 2.0 * math.pi / n_ring
            row = []
            for it in range(n_tube):
                ph = it * 2.0 * math.pi / n_tube
                px = math.sin(ph) * r
                py = (R + math.cos(ph) * r) * math.cos(th)
                pz = (R + math.cos(ph) * r) * math.sin(th)
                row.append(bm.verts.new((px, wy + py, 0.34 + pz)))
            rings.append(row)
        for ir in range(n_ring):
            ir2 = (ir + 1) % n_ring
            for it in range(n_tube):
                it2 = (it + 1) % n_tube
                f = bm.faces.new((rings[ir][it], rings[ir2][it], rings[ir2][it2], rings[ir][it2]))
                f.smooth = True
        bm.to_mesh(mesh)
        bm.free()
        tobj = bpy.data.objects.new(f"{name}_Tire_{wi}", mesh)
        col.objects.link(tobj)
        assign_mat(tobj, mats["cable_black"])
        add_child(tobj)

        # Chrome hub & 8 crisp spokes
        add_child(make_cylinder(f"{name}_Hub_{wi}", (0, wy, 0.34), 0.025, 0.09, 10, mats["metal_chrome"], col, rot=(0, math.pi / 2, 0)))
        for sp in range(8):
            ang = sp * math.pi / 8.0
            add_child(make_cylinder(f"{name}_Spoke_{wi}_{sp}", (0, wy, 0.34), 0.0025, 0.60, 4, mats["metal_chrome"], col, rot=(ang, 0, 0)))

    # Diamond frame tubes (vintage dark teal/green rusted metal)
    add_child(make_cylinder(f"{name}_SeatTube", (0, -0.08, 0.56), 0.016, 0.56, 8, mats["iron_green"], col, rot=(0.24, 0, 0)))
    add_child(make_cylinder(f"{name}_DownTube", (0, 0.14, 0.53), 0.016, 0.62, 8, mats["iron_green"], col, rot=(-0.82, 0, 0)))
    add_child(make_cylinder(f"{name}_TopTube", (0, 0.14, 0.74), 0.015, 0.52, 8, mats["iron_green"], col, rot=(1.50, 0, 0)))
    add_child(make_cylinder(f"{name}_Fork", (0, 0.44, 0.59), 0.015, 0.58, 8, mats["iron_green"], col, rot=(0.28, 0, 0)))
    add_child(make_cylinder(f"{name}_ChainStay", (0, -0.28, 0.34), 0.011, 0.48, 8, mats["iron_green"], col, rot=(1.57, 0, 0)))
    add_child(make_cylinder(f"{name}_SeatStay", (0, -0.32, 0.56), 0.010, 0.54, 8, mats["iron_green"], col, rot=(-0.62, 0, 0)))
    # Handlebars & basket
    add_child(make_cylinder(f"{name}_HandleBar", (0, 0.36, 0.96), 0.013, 0.54, 8, mats["metal_chrome"], col, rot=(0, math.pi / 2, 0)))
    add_child(make_box(f"{name}_Basket", (0, 0.56, 0.80), (0.28, 0.22, 0.20), mats["metal_dark"], col, bevel=0.008))
    # Leather saddle & rear rack
    add_child(make_box(f"{name}_Saddle", (0, -0.16, 0.88), (0.14, 0.24, 0.05), mats["wood_dark"], col, bevel=0.015))
    add_child(make_box(f"{name}_Rack", (0, -0.50, 0.70), (0.16, 0.40, 0.025), mats["metal_dark"], col, bevel=0.004))


def build_props_and_utilities(mats):
    col_props = ensure_collection("03_Props_Cafe")
    col_util = ensure_collection("04_Utilities_Cables")
    col_rain = ensure_collection("05_Drizzle_Rain")

    # =========================================================================
    # 1. HERO VIETNAMESE SIGNAGE
    # =========================================================================
    # Glowing Café Lightbox Sign (perpendicular to left wall, cleanly framed inside POV!)
    lb_x, lb_y, lb_z = -1.56, 3.15, 2.26
    make_box("SM_CafeLightbox_Frame", (lb_x, lb_y, lb_z), (0.62, 0.12, 0.90), mats["metal_dark"], col_props, bevel=0.008)
    make_box("SM_CafeLightbox_Arm1", (-1.98, lb_y, lb_z + 0.32), (0.34, 0.04, 0.04), mats["metal_dark"], col_props)
    make_box("SM_CafeLightbox_Arm2", (-1.98, lb_y, lb_z - 0.32), (0.34, 0.04, 0.04), mats["metal_dark"], col_props)
    make_plane_uv("SM_CafeLightbox_FaceFront", (lb_x, lb_y - 0.064, lb_z), 0.58, 0.86, mats["sign_cafe"], col_props, facing="-Y")
    make_plane_uv("SM_CafeLightbox_FaceBack", (lb_x, lb_y + 0.064, lb_z), 0.58, 0.86, mats["sign_cafe"], col_props, facing="+Y")

    # Tạp Hóa Cô Ba Signboard mounted cleanly ABOVE the right tin roof fascia (zero clipping!)
    make_box("SM_TapHoaSign_Back", (0.86, 8.9, 3.08), (0.05, 2.55, 0.68), mats["metal_dark"], col_props, bevel=0.006)
    make_plane_uv("SM_TapHoaSign_Face", (0.83, 8.9, 3.08), 2.50, 0.64, mats["sign_taphoa"], col_props, facing="-X")

    # Café Interior Price Menu Board (BẢNG GIÁ) mounted on café back wall next to calendar
    make_plane_uv("SM_CafeInt_MenuBoard", (-3.93, 5.42, 1.72), 0.54, 0.72, mats["cafe_menu"], col_props, facing="+X")

    # Iconic Blue Enamel House Number Plate (42/18) beside café entrance
    make_box("SM_HousePlate_Back", (-2.08, 1.32, 2.02), (0.02, 0.32, 0.20), mats["metal_dark"], col_props)
    make_plane_uv("SM_HousePlate_Face", (-2.065, 1.32, 2.02), 0.30, 0.19, mats["house_plate"], col_props, facing="+X")

    # =========================================================================
    # 2. SIDEWALK CAFÉ FURNITURE & DRINKS (Y = 1.8 .. 5.2, X = -1.65 .. -1.15)
    # =========================================================================
    # Low sidewalk wooden/metal folding table under the tin awning
    tx, ty, tz = -1.42, 3.65, 0.03
    make_box("SM_CafeTable_Top", (tx, ty, tz + 0.48), (0.48, 0.66, 0.025), mats["wood_dark"], col_props, bevel=0.006)
    for lx in (-0.19, 0.19):
        for ly in (-0.27, 0.27):
            make_cylinder(f"SM_CafeTable_Leg_{lx:.2f}_{ly:.2f}", (tx + lx, ty + ly, tz + 0.24), 0.011, 0.48, 8, mats["metal_dark"], col_props)
    # Iced Coffee (Cà phê sữa đá) glass + straw + stainless phin + iced tea glass
    make_cylinder("SM_Cafe_GlassCoffee", (tx + 0.08, ty - 0.12, tz + 0.565), 0.032, 0.14, 14, mats["glass_clear"], col_props, r_top=0.038)
    make_cylinder("SM_Cafe_LiquidCoffee", (tx + 0.08, ty - 0.12, tz + 0.55), 0.028, 0.10, 12, mats["coffee_iced"], col_props, r_top=0.032)
    make_cylinder("SM_Cafe_Straw", (tx + 0.09, ty - 0.11, tz + 0.62), 0.003, 0.18, 6, mats["plastic_red"], col_props, rot=(0.18, 0.12, 0))
    make_cylinder("SM_Cafe_Phin", (tx - 0.06, ty + 0.10, tz + 0.54), 0.034, 0.085, 14, mats["metal_chrome"], col_props)
    make_cylinder("SM_Cafe_TeaGlass", (tx + 0.09, ty + 0.14, tz + 0.555), 0.030, 0.11, 14, mats["glass_clear"], col_props, r_top=0.034)
    make_box("SM_Cafe_TissueBox", (tx - 0.09, ty - 0.14, tz + 0.535), (0.12, 0.12, 0.085), mats["plastic_blue"], col_props, bevel=0.008)

    # Molded Red & Blue Vietnamese Plastic Stools around the table & along step
    _make_plastic_stool("SM_Stool_Red1", (-1.35, 3.05, 0.02), mats["plastic_red"], col_props, rot_z=0.35)
    _make_plastic_stool("SM_Stool_Red2", (-1.02, 3.72, 0.01), mats["plastic_red"], col_props, rot_z=-0.42)
    _make_plastic_stool("SM_Stool_Blue1", (-1.45, 4.35, 0.02), mats["plastic_blue"], col_props, rot_z=0.18)
    # Two stacked plastic stools tucked under the eave
    _make_plastic_stool("SM_Stool_Stack1", (-1.78, 5.45, 0.13), mats["plastic_red"], col_props, rot_z=0.08)
    _make_plastic_stool("SM_Stool_Stack2", (-1.78, 5.45, 0.24), mats["plastic_blue"], col_props, rot_z=0.14)

    # =========================================================================
    # 3. STREET LIFE PROPS: PLANTS, BOUGAINVILLEA, BICYCLE, MOTORBIKE, CRATES
    # =========================================================================
    # Potted plants along wet curbs
    _make_potted_plant("SM_Plant_L1", (-1.76, 1.05, 0.13), mats, col_props, seed=10, size=1.05)
    _make_potted_plant("SM_Plant_L2", (-1.78, 6.75, 0.12), mats, col_props, seed=14, size=1.15)
    _make_potted_plant("SM_Plant_R1", (1.76, 0.65, 0.13), mats, col_props, seed=18, size=1.0)
    _make_potted_plant("SM_Plant_R2", (1.78, 5.15, 0.12), mats, col_props, seed=22, size=0.95)
    _make_potted_plant("SM_Plant_End1", (-1.20, 16.05, 0.06), mats, col_props, seed=28, size=1.20)
    _make_potted_plant("SM_Plant_End2", (0.95, 16.08, 0.06), mats, col_props, seed=32, size=1.10)

    # Lush cascading Bougainvillea (hoa giấy hồng thẫm) spilling from 2nd floor balcony!
    _make_potted_plant("SM_Balc_Bougainvillea1", (-1.05, 8.2, 4.22), mats, col_props, seed=44, size=1.65, flowering=True)
    _make_potted_plant("SM_Balc_Bougainvillea2", (-1.02, 10.6, 4.22), mats, col_props, seed=48, size=1.55, flowering=True)

    # Vintage bicycle leaning against right damaged-plaster wall
    _make_vintage_bicycle("SM_VintageBicycle", (1.62, 2.35, 0.02), rot_z=0.06, mats=mats, col=col_props)

    # Classic Vietnamese Underbone Motorbike (Honda Wave/Dream) parked along right curb with plate 59-F1 428.19!
    m_parent = bpy.data.objects.new("SM_VN_Motorbike", None)
    m_parent.location = (1.36, 4.85, 0.02)
    m_parent.rotation_euler = (-0.10, 0.0, 0.12)  # Leaning on left kickstand!
    col_props.objects.link(m_parent)

    def m_add(o):
        o.parent = m_parent
        return o

    # Front & rear fat wet rubber tires (wheelbase 1.24m)
    for wi, wy in enumerate((-0.62, 0.62)):
        mesh = bpy.data.meshes.new(f"SM_Moto_Tire_{wi}")
        bm = bmesh.new()
        R, r = 0.27, 0.052
        rings = []
        for ir in range(24):
            th = ir * 2.0 * math.pi / 24
            row = []
            for it in range(10):
                ph = it * 2.0 * math.pi / 10
                px = math.sin(ph) * r
                py = (R + math.cos(ph) * r) * math.cos(th)
                pz = (R + math.cos(ph) * r) * math.sin(th)
                row.append(bm.verts.new((px, wy + py, 0.31 + pz)))
            rings.append(row)
        for ir in range(24):
            ir2 = (ir + 1) % 24
            for it in range(10):
                it2 = (it + 1) % 10
                bm.faces.new((rings[ir][it], rings[ir2][it], rings[ir2][it2], rings[ir][it2])).smooth = True
        bm.to_mesh(mesh)
        bm.free()
        tobj = bpy.data.objects.new(f"SM_Moto_Tire_{wi}", mesh)
        col_props.objects.link(tobj)
        assign_mat(tobj, mats["cable_black"])
        m_add(tobj)
        m_add(make_cylinder(f"SM_Moto_Rim_{wi}", (0, wy, 0.31), 0.18, 0.05, 16, mats["metal_chrome"], col_props, rot=(0, math.pi / 2, 0)))

    # Main underbone dark-red wet lacquer body + engine block + cream leg shield (yếm xe)
    m_add(make_box("SM_Moto_Engine", (0, -0.05, 0.36), (0.24, 0.44, 0.28), mats["metal_dark"], col_props, bevel=0.02))
    m_add(make_box("SM_Moto_BodyRear", (0, -0.34, 0.64), (0.26, 0.82, 0.24), mats["moto_body"], col_props, bevel=0.04, rot=(0.12, 0, 0)))
    m_add(make_box("SM_Moto_FrontNeck", (0, 0.42, 0.68), (0.20, 0.24, 0.56), mats["moto_body"], col_props, bevel=0.03, rot=(-0.28, 0, 0)))
    # Iconic cream-white Honda Wave/Dream leg shield (yếm)
    m_add(make_box("SM_Moto_LegShield", (0, 0.36, 0.58), (0.44, 0.10, 0.46), mats["moto_shield"], col_props, bevel=0.03, rot=(-0.24, 0, 0)))
    # Front fender & headlight cowl + handlebars + 2 mirrors
    m_add(make_box("SM_Moto_FrontFender", (0, 0.60, 0.56), (0.16, 0.36, 0.08), mats["moto_body"], col_props, bevel=0.02, rot=(-0.22, 0, 0)))
    m_add(make_box("SM_Moto_HeadCowl", (0, 0.48, 0.99), (0.34, 0.22, 0.18), mats["moto_body"], col_props, bevel=0.03))
    m_add(make_box("SM_Moto_Headlight", (0, 0.59, 0.99), (0.20, 0.03, 0.11), mats["glass_clear"], col_props))
    m_add(make_cylinder("SM_Moto_Handle", (0, 0.46, 0.99), 0.016, 0.64, 10, mats["cable_black"], col_props, rot=(0, math.pi / 2, 0)))
    for ms in (-1, 1):
        m_add(make_cylinder(f"SM_Moto_MirrorStem_{ms}", (ms * 0.24, 0.46, 1.12), 0.005, 0.22, 6, mats["metal_chrome"], col_props, rot=(0, ms * 0.35, 0)))
        m_add(make_box(f"SM_Moto_MirrorHead_{ms}", (ms * 0.30, 0.46, 1.22), (0.11, 0.025, 0.065), mats["metal_dark"], col_props, bevel=0.01))
    # Contoured black vinyl seat + chrome grab rail + shiny wet chrome exhaust pipe
    m_add(make_box("SM_Moto_Seat", (0, -0.24, 0.78), (0.28, 0.72, 0.12), mats["moto_seat"], col_props, bevel=0.04))
    m_add(make_box("SM_Moto_GrabRail", (0, -0.66, 0.80), (0.24, 0.16, 0.025), mats["metal_chrome"], col_props, bevel=0.008))
    m_add(make_cylinder("SM_Moto_Exhaust", (-0.17, -0.34, 0.35), 0.042, 0.84, 12, mats["metal_chrome"], col_props, rot=(1.42, 0, 0)))
    # Rear fender + ruby taillight + Vietnamese License Plate (59-F1 428.19) facing the camera (-Y)!
    m_add(make_box("SM_Moto_RearFender", (0, -0.78, 0.55), (0.17, 0.05, 0.30), mats["cable_black"], col_props, rot=(0.25, 0, 0)))
    m_add(make_box("SM_Moto_Taillight", (0, -0.76, 0.72), (0.18, 0.06, 0.09), mats["moto_tail"], col_props, bevel=0.01))
    m_add(make_plane_uv("SM_Moto_LicensePlate", (0, -0.82, 0.56), 0.19, 0.145, mats["license_plate"], col_props, facing="-Y", rot_extra=(0.25, 0, 0)))

    # Weathered Round Cast-Iron Manhole Cover (nắp hố ga) in damp alley road
    make_cylinder("SM_Road_Manhole", (0.12, 5.45, 0.006), 0.34, 0.014, 24, mats["metal_dark"], col_props)

    # Extra Vietnamese Café Interior Details: Wall-mounted oscillating fan, Rạng Đông thermos, ice bucket
    make_cylinder("SM_Cafe_WallFanBase", (-3.92, 1.55, 2.25), 0.06, 0.08, 12, mats["pvc_white"], col_props, rot=(0, math.pi / 2, 0))
    make_cylinder("SM_Cafe_WallFanCage", (-3.74, 1.55, 2.28), 0.21, 0.09, 20, mats["metal_chrome"], col_props, rot=(0, math.pi / 2, 0))
    make_cylinder("SM_Cafe_Thermos", (-3.22, 3.05, 1.24), 0.068, 0.30, 14, mats["plastic_red"], col_props)
    make_cylinder("SM_Cafe_ThermosCap", (-3.22, 3.05, 1.40), 0.048, 0.05, 12, mats["pvc_white"], col_props)
    make_cylinder("SM_Cafe_IceBucket", (-3.18, 2.82, 1.20), 0.095, 0.22, 14, mats["plastic_blue"], col_props, r_top=0.115)

    # Stacked blue beverage crates (két nước ngọt) & water bucket by Tạp Hóa
    make_box("SM_TapHoa_Crate1", (1.74, 6.75, 0.28), (0.34, 0.44, 0.30), mats["plastic_blue"], col_props, bevel=0.01)
    make_box("SM_TapHoa_Crate2", (1.73, 6.76, 0.58), (0.34, 0.44, 0.30), mats["plastic_red"], col_props, bevel=0.01, rot=(0, 0, 0.06))
    make_cylinder("SM_TapHoa_Bucket", (1.72, 10.75, 0.28), 0.13, 0.30, 14, mats["plastic_blue"], col_props, r_top=0.16)

    # =========================================================================
    # 4. CONCRETE UTILITY POLE, STREETLAMP, ELECTRIC METERS, AC UNITS, CABLES
    # =========================================================================
    px, py = 1.72, 7.35
    # Tapered concrete utility pole (Z = 0 .. 7.2m)
    make_cylinder("SM_UtilityPole_Shaft", (px, py, 3.6), 0.145, 7.2, 12, mats["concrete_pole"], col_util, r_top=0.095)
    # Climbing pegs
    for i in range(10):
        side = 1 if i % 2 == 0 else -1
        make_box(f"SM_Pole_Peg_{i}", (px, py + side * 0.14, 2.2 + i * 0.42), (0.02, 0.12, 0.018), mats["metal_dark"], col_util)
    # Steel cross-arm for cables & telecom junction box
    make_box("SM_Pole_CrossArm", (px - 0.06, py, 5.10), (0.08, 1.35, 0.08), mats["metal_dark"], col_util)
    make_box("SM_Pole_TelecomBox", (px - 0.16, py, 3.65), (0.20, 0.32, 0.44), mats["ac_beige"], col_util, bevel=0.01)
    # Pasted Vietnamese flyer ("KHOAN CẮT BÊ TÔNG") wrapped on front of pole!
    make_plane_uv("SM_Pole_Flyer1", (px - 0.138, py - 0.02, 1.55), 0.22, 0.28, mats["pole_flyer"], col_util, facing="-X", rot_extra=(0, 0, 0.18))
    make_plane_uv("SM_Pole_Flyer2", (px - 0.02, py - 0.136, 1.38), 0.20, 0.24, mats["pole_flyer"], col_util, facing="-Y", rot_extra=(0, 0, -0.05))

    # Iconic Curved Steel Streetlamp Arm + Sodium Lamp Head reaching over the alley!
    make_cylinder("SM_StreetLamp_Arm", (px - 0.56, py, 5.52), 0.026, 1.25, 10, mats["metal_dark"], col_util, rot=(0, 1.28, 0))
    make_box("SM_StreetLamp_Head", (px - 1.12, py, 5.72), (0.48, 0.22, 0.12), mats["metal_dark"], col_util, bevel=0.02)
    make_box("SM_StreetLamp_Lens", (px - 1.12, py, 5.65), (0.34, 0.16, 0.03), mats["lamp_sodium"], col_util)

    # Porch Lamps (Tạp Hóa & End House)
    for lname, lx, ly, lz, dir_x in [
        ("SM_PorchLamp_TapHoa", 1.82, 8.9, 2.55, -1),
        ("SM_PorchLamp_End", -0.15, 16.22, 2.56, 0),
    ]:
        make_cylinder(f"{lname}_Shade", (lx, ly, lz), 0.13, 0.07, 14, mats["metal_dark"], col_util, r_top=0.03)
        make_cylinder(f"{lname}_Bulb", (lx, ly, lz - 0.04), 0.04, 0.06, 10, mats["lamp_warm"], col_util)

    # Wall-Mounted Electric Meter Boxes (hộp công tơ điện)
    for mi, (mx, my, mz) in enumerate([(-2.02, 6.25, 1.85), (2.02, 5.55, 1.92), (-1.98, 13.8, 1.88)]):
        make_box(f"SM_MeterBox_{mi}", (mx, my, mz), (0.16, 0.28, 0.38), mats["ac_beige"], col_util, bevel=0.008)
        make_box(f"SM_MeterWin_{mi}", (mx + (0.085 if mx < 0 else -0.085), my, mz + 0.05), (0.015, 0.16, 0.14), mats["glass_clear"], col_util)
        make_cylinder(f"SM_MeterConduit_{mi}", (mx, my, mz + 1.05), 0.018, 1.8, 8, mats["cable_black"], col_util)

    # Outdoor AC Units (cục nóng điều hòa) mounted on 2nd floors with brackets & drain pipes
    for ai, (ax, ay, az, sign_x) in enumerate([
        (-1.82, 5.65, 3.92, 1),
        (1.82, 4.15, 3.95, -1),
        (1.82, 11.4, 4.10, -1),
    ]):
        make_box(f"SM_AC_Body_{ai}", (ax, ay, az), (0.34, 0.78, 0.56), mats["ac_beige"], col_util, bevel=0.015)
        make_cylinder(f"SM_AC_FanGrill_{ai}", (ax + sign_x * 0.175, ay - 0.10, az), 0.22, 0.02, 16, mats["metal_dark"], col_util, rot=(0, math.pi / 2, 0))
        # Steel L-brackets underneath
        for dy in (-0.28, 0.28):
            make_box(f"SM_AC_Brk_{ai}_{dy:.1f}", (ax - sign_x * 0.05, ay + dy, az - 0.30), (0.44, 0.04, 0.04), mats["metal_dark"], col_util)
        # Dripping white PVC condensate drain pipe running down wall
        make_cylinder(f"SM_AC_DrainPipe_{ai}", (ax - sign_x * 0.18, ay + 0.42, az * 0.5), 0.016, az, 8, mats["pvc_white"], col_util)

    # Vertical PVC Rainwater Downspouts (ống thoát nước mưa)
    for pi, (rx, ry) in enumerate([(-2.04, 6.45), (-2.04, 13.45), (2.04, 5.45), (2.04, 12.45)]):
        make_cylinder(f"SM_RainPipe_{pi}", (rx, ry, 3.85), 0.046, 7.6, 12, mats["pvc_white"], col_util)

    # =========================================================================
    # 5. ICONIC TANGLED OVERHEAD VIETNAMESE CABLES (bó dây điện / cáp viễn thông)
    # =========================================================================
    rng = random.Random(2026)
    cable_spans = [
        # Main longitudinal bundle along right pole & buildings
        ((1.65, -2.5, 4.95), (1.65, 7.35, 5.10), 0.35, 6),
        ((1.65, 7.35, 5.10), (1.65, 16.5, 4.90), 0.42, 6),
        # Cross-alley messy feeder drops from pole to left houses!
        ((1.65, 7.35, 5.05), (-2.05, 3.5, 4.25), 0.48, 5),
        ((1.65, 7.35, 4.90), (-2.05, 6.2, 4.40), 0.36, 4),
        ((1.65, 7.35, 4.80), (-2.05, 11.2, 4.60), 0.45, 4),
        # High cross-alley cables in foreground & background for strong framing silhouette!
        ((-2.05, 1.8, 5.35), (2.05, 2.8, 5.15), 0.44, 4),
        ((-2.05, 4.8, 4.85), (2.05, 5.2, 4.75), 0.38, 3),
        ((-2.05, 13.0, 5.20), (2.05, 14.2, 4.95), 0.42, 4),
    ]
    c_idx = 0
    for p0, p1, base_sag, count in cable_spans:
        for k in range(count):
            j0 = (p0[0], p0[1] + rng.uniform(-0.18, 0.18), p0[2] + rng.uniform(-0.22, 0.22))
            j1 = (p1[0], p1[1] + rng.uniform(-0.18, 0.18), p1[2] + rng.uniform(-0.22, 0.22))
            sag = base_sag + rng.uniform(-0.12, 0.24)
            rad = rng.uniform(0.009, 0.022)
            make_catenary_cable(f"SM_Cable_{c_idx}", j0, j1, sag, rad, mats["cable_black"], col_util, segments=16)
            c_idx += 1

    # Coiled spare fiber-optic cable loops (cuộn cáp dự phòng) hanging near pole!
    for li, (cx, cy, cz) in enumerate([(1.52, 6.65, 4.62), (1.56, 8.05, 4.55), (-1.75, 6.35, 4.22)]):
        mesh = bpy.data.meshes.new(f"SM_CableCoil_{li}")
        bm = bmesh.new()
        n_ring, n_tube = 24, 8
        R, r = 0.22, 0.024
        rings = []
        for ir in range(n_ring):
            th = ir * 2.0 * math.pi / n_ring
            row = []
            for it in range(n_tube):
                ph = it * 2.0 * math.pi / n_tube
                px = math.sin(ph) * r
                py = (R + math.cos(ph) * r) * math.cos(th)
                pz = (R + math.cos(ph) * r) * math.sin(th)
                row.append(bm.verts.new((px, py, pz)))
            rings.append(row)
        for ir in range(n_ring):
            ir2 = (ir + 1) % n_ring
            for it in range(n_tube):
                it2 = (it + 1) % n_tube
                bm.faces.new((rings[ir][it], rings[ir2][it], rings[ir2][it2], rings[ir][it2])).smooth = True
        bm.to_mesh(mesh)
        bm.free()
        cobj = bpy.data.objects.new(f"SM_CableCoil_{li}", mesh)
        cobj.location = (cx, cy, cz)
        cobj.rotation_euler = (0.15, 0.2, 0.3 * li)
        col_util.objects.link(cobj)
        assign_mat(cobj, mats["cable_black"])

    # Scattered wet fallen tropical leaves along the damp gutters & curbs (organic street realism!)
    rng_l = random.Random(515)
    for li in range(42):
        side = -1 if li % 2 == 0 else 1
        lx = side * rng_l.uniform(1.15, 1.72)
        ly = rng_l.uniform(0.2, 15.8)
        lz = 0.012
        make_box(
            f"SM_FallenLeaf_{li}",
            (lx, ly, lz),
            (rng_l.uniform(0.045, 0.085), rng_l.uniform(0.025, 0.048), 0.003),
            mats["foliage_green"] if li % 3 else mats["wood_dark"],
            col_props,
            rot=(0.0, 0.0, rng_l.uniform(0, 6.28)),
        )

    # =========================================================================
    # 6. ACTIVE LIGHT DRIZZLE (mưa lác đác) — Subtle backlit raindrop streaks!
    # =========================================================================
    # Combine all drizzle streaks into ONE lightweight mesh so scene stays ultra fast!
    rain_mesh = bpy.data.meshes.new("SM_Drizzle_Streaks")
    bm = bmesh.new()
    rng_r = random.Random(909)
    # 280 delicate falling raindrop streaks across the alley, concentrated around lights & camera path
    for i in range(280):
        if i < 120:
            rx = rng_r.uniform(-1.55, 1.55)
            ry = rng_r.uniform(1.0, 11.5)
            rz = rng_r.uniform(0.45, 5.2)
        else:
            rx = rng_r.uniform(-1.6, 1.6)
            ry = rng_r.uniform(-0.2, 15.8)
            rz = rng_r.uniform(0.3, 6.2)
        if rx < -0.60 and 0.35 < ry < 6.3 and rz < 2.65:
            continue
        if rx > 0.75 and 6.2 < ry < 11.8 and rz < 2.65:
            continue
        if ry < 0.85:
            continue
        streak_len = rng_r.uniform(0.11, 0.22)
        streak_r = rng_r.uniform(0.0008, 0.0014)
        # Slight wind slant (~4 degrees)
        v_bot = Vector((rx, ry, rz))
        v_top = Vector((rx + 0.014, ry + 0.008, rz + streak_len))
        # Build tiny 3-sided prism needle
        bverts = []
        tverts = []
        for k in range(3):
            ang = k * 2.0 * math.pi / 3.0
            off = Vector((math.cos(ang) * streak_r, math.sin(ang) * streak_r, 0))
            bverts.append(bm.verts.new(v_bot + off))
            tverts.append(bm.verts.new(v_top + off * 0.7))
        for k in range(3):
            k2 = (k + 1) % 3
            bm.faces.new((bverts[k], bverts[k2], tverts[k2], tverts[k])).smooth = True

    # Dripping water drops falling from the edge of the café corrugated tin awning (X = -0.58)
    for i in range(22):
        dy = rng_r.uniform(0.6, 6.1)
        dz = rng_r.uniform(0.25, 2.48)
        v_bot = Vector((-0.58, dy, dz))
        v_top = Vector((-0.58, dy, dz + rng_r.uniform(0.06, 0.12)))
        r_drop = 0.0032
        bverts, tverts = [], []
        for k in range(4):
            ang = k * math.pi * 0.5
            off = Vector((math.cos(ang) * r_drop, math.sin(ang) * r_drop, 0))
            bverts.append(bm.verts.new(v_bot + off))
            tverts.append(bm.verts.new(v_top + off * 0.5))
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((bverts[k], bverts[k2], tverts[k2], tverts[k])).smooth = True

    bm.to_mesh(rain_mesh)
    bm.free()
    rain_obj = bpy.data.objects.new("SM_Drizzle_Streaks", rain_mesh)
    col_rain.objects.link(rain_obj)
    assign_mat(rain_obj, mats["rain_streak"])

    return col_props, col_util, col_rain
