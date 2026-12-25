"""
Builds the authentic multi-story Vietnamese alley tube houses (nhà ống) on left, right, and end-of-alley:
- Recessed doorways, windows with wooden louvers (cửa chớp) & steel burglar cages (chuồng cọp)
- Warm-lit sidewalk café alcove with accordion iron gate (cửa sắt xếp) & counter/glass case
- 3D corrugated tin awnings (mái tôn) with rusty steel brackets
- Pivoted interactive door at end of alley (SM_Interactive_EndDoor)
- Clean UE5 collision boxes (UCX_)
"""
import math
import bpy
from geom_utils import (
    ensure_collection,
    make_box,
    make_plane_uv,
    make_cylinder,
    make_corrugated_roof,
    make_ucx_collision,
    assign_mat,
)


def _add_louvered_window(name_prefix, center, width, height, facing, mats, col, lit=False, ajar=False):
    """Creates a realistic recessed Vietnamese louvered wooden window (cửa chớp) with steel bars & lintel."""
    cx, cy, cz = center
    # Normal direction sign
    sx = 1.0 if facing == "+X" else (-1.0 if facing == "-X" else 0.0)
    sy = -1.0 if facing == "-Y" else 0.0

    # Concrete upper rain hood (mái hắt cửa sổ) & sill
    if sx != 0:
        make_box(f"{name_prefix}_Hood", (cx + sx * 0.16, cy, cz + height * 0.5 + 0.08), (0.34, width + 0.24, 0.08), mats["concrete_curb"], col, bevel=0.01)
        make_box(f"{name_prefix}_Sill", (cx + sx * 0.09, cy, cz - height * 0.5 - 0.05), (0.20, width + 0.16, 0.07), mats["concrete_curb"], col, bevel=0.01)
        # Outer dark frame
        make_box(f"{name_prefix}_FrameT", (cx + sx * 0.02, cy, cz + height * 0.5), (0.10, width, 0.06), mats["wood_dark"], col)
        make_box(f"{name_prefix}_FrameB", (cx + sx * 0.02, cy, cz - height * 0.5), (0.10, width, 0.06), mats["wood_dark"], col)
        make_box(f"{name_prefix}_FrameL", (cx + sx * 0.02, cy - width * 0.5, cz), (0.10, 0.06, height), mats["wood_dark"], col)
        make_box(f"{name_prefix}_FrameR", (cx + sx * 0.02, cy + width * 0.5, cz), (0.10, 0.06, height), mats["wood_dark"], col)
        # Interior backlit curtain glass + wooden cross mullions (real window depth, zero flat glow!)
        backing_mat = mats["window_warm_glow"] if lit else mats["metal_dark"]
        make_plane_uv(f"{name_prefix}_Glass", (cx + sx * 0.022, cy, cz), width - 0.08, height - 0.08, backing_mat, col, facing=facing)
        make_box(f"{name_prefix}_MullionV", (cx + sx * 0.032, cy, cz), (0.022, 0.032, height - 0.08), mats["wood_dark"], col)
        make_box(f"{name_prefix}_MullionH", (cx + sx * 0.032, cy, cz + 0.08), (0.022, width - 0.08, 0.032), mats["wood_dark"], col)
        # Security iron bars (song sắt)
        for i in range(5):
            by = cy - width * 0.38 + i * (width * 0.76 / 4.0)
            make_cylinder(f"{name_prefix}_Bar_{i}", (cx + sx * 0.055, by, cz), 0.009, height - 0.08, 8, mats["metal_dark"], col)
        # Two green wooden shutter leaves (cửa chớp)
        leaf_w = width * 0.46
        for side_i, sign_y in enumerate((-1, 1)):
            hinge_y = cy + sign_y * (width * 0.48)
            if ajar:
                open_ang = 1.22 * sign_y * sx
                lx = cx + sx * 0.16
                ly = hinge_y + sign_y * (leaf_w * 0.34)
            else:
                open_ang = 0.14 * sign_y * sx
                lx = cx + sx * 0.09
                ly = hinge_y - sign_y * (leaf_w * 0.46)
            make_box(
                f"{name_prefix}_Shutter_{side_i}",
                (lx, ly, cz),
                (0.035, leaf_w, height - 0.08),
                mats["wood_shutter_green"],
                col,
                bevel=0.005,
                rot=(0, 0, open_ang),
            )
    else:  # facing == "-Y"
        make_box(f"{name_prefix}_Hood", (cx, cy + sy * 0.16, cz + height * 0.5 + 0.08), (width + 0.24, 0.34, 0.08), mats["concrete_curb"], col, bevel=0.01)
        make_box(f"{name_prefix}_Sill", (cx, cy + sy * 0.09, cz - height * 0.5 - 0.05), (width + 0.16, 0.20, 0.07), mats["concrete_curb"], col, bevel=0.01)
        make_box(f"{name_prefix}_FrameT", (cx, cy + sy * 0.02, cz + height * 0.5), (width, 0.10, 0.06), mats["wood_dark"], col)
        make_box(f"{name_prefix}_FrameB", (cx, cy + sy * 0.02, cz - height * 0.5), (width, 0.10, 0.06), mats["wood_dark"], col)
        make_box(f"{name_prefix}_FrameL", (cx - width * 0.5, cy + sy * 0.02, cz), (0.06, 0.10, height), mats["wood_dark"], col)
        make_box(f"{name_prefix}_FrameR", (cx + width * 0.5, cy + sy * 0.02, cz), (0.06, 0.10, height), mats["wood_dark"], col)
        backing_mat = mats["window_warm_glow"] if lit else mats["metal_dark"]
        make_plane_uv(f"{name_prefix}_Glass", (cx, cy + sy * 0.022, cz), width - 0.08, height - 0.08, backing_mat, col, facing="-Y")
        make_box(f"{name_prefix}_MullionV", (cx, cy + sy * 0.032, cz), (0.034, 0.024, height - 0.08), mats["wood_dark"], col)
        make_box(f"{name_prefix}_MullionH1", (cx, cy + sy * 0.032, cz + 0.12), (width - 0.08, 0.024, 0.032), mats["wood_dark"], col)
        make_box(f"{name_prefix}_MullionH2", (cx, cy + sy * 0.032, cz - 0.26), (width - 0.08, 0.024, 0.032), mats["wood_dark"], col)
        for i in range(5):
            bx = cx - width * 0.38 + i * (width * 0.76 / 4.0)
            make_cylinder(f"{name_prefix}_Bar_{i}", (bx, cy + sy * 0.055, cz), 0.009, height - 0.08, 8, mats["metal_dark"], col)
        leaf_w = width * 0.46
        for side_i, sign_x in enumerate((-1, 1)):
            if ajar:
                lx = cx + sign_x * (width * 0.52)
                ly = cy + sy * 0.22
                rot_z = -sign_x * 1.18
            else:
                lx = cx + sign_x * (width * 0.24)
                ly = cy + sy * 0.08
                rot_z = -sign_x * 0.15
            make_box(
                f"{name_prefix}_Shutter_{side_i}",
                (lx, ly, cz),
                (leaf_w, 0.035, height - 0.08),
                mats["wood_shutter_green"],
                col,
                bevel=0.005,
                rot=(0, 0, rot_z),
            )


def _add_accordion_gate(name_prefix, x, y_start, y_end, z_bot, z_top, mats, col):
    """Authentic Vietnamese folding steel accordion gate (cửa sắt xếp) with diamond lattice bars."""
    h = z_top - z_bot
    cz = (z_bot + z_top) * 0.5
    span = y_end - y_start
    n_posts = max(4, int(span / 0.14))
    for i in range(n_posts + 1):
        y = y_start + (i / n_posts) * span
        make_box(f"{name_prefix}_U_{i}", (x, y, cz), (0.028, 0.024, h), mats["iron_green"], col, bevel=0.003)
    # Diamond cross slats
    for row_z in (z_bot + 0.45, z_bot + 1.15, z_bot + 1.85):
        if row_z + 0.2 > z_top:
            continue
        for i in range(n_posts):
            ym = y_start + ((i + 0.5) / n_posts) * span
            make_box(f"{name_prefix}_X1_{row_z:.1f}_{i}", (x + 0.015, ym, row_z), (0.008, 0.22, 0.018), mats["metal_dark"], col, rot=(0.68, 0, 0))
            make_box(f"{name_prefix}_X2_{row_z:.1f}_{i}", (x + 0.015, ym, row_z), (0.008, 0.22, 0.018), mats["metal_dark"], col, rot=(-0.68, 0, 0))


def build_buildings(mats):
    col = ensure_collection("02_Buildings")
    col_int = ensure_collection("02b_Interactive")
    col_ucx = ensure_collection("99_UE5_Collisions")

    # =========================================================================
    # LEFT SIDE (X = -2.1, facing +X)
    # =========================================================================

    # --- LEFT HOUSE 1: QUÁN CÀ PHÊ VỈA HÈ (Y = -2.5 .. 6.5, Z = 0..7.8) ---
    # Front wall pillars flanking the open café alcove (opening Y = 1.6 .. 5.0, Z = 0.15 .. 2.75)
    make_box("SM_LeftCafe_WallFrontA", (-2.25, -0.45, 3.9), (0.30, 4.1, 7.8), mats["wall_yellow"], col, bevel=0.015)
    make_box("SM_LeftCafe_WallFrontB", (-2.25, 5.75, 3.9), (0.30, 1.5, 7.8), mats["wall_yellow"], col, bevel=0.015)
    make_box("SM_LeftCafe_WallHeader", (-2.25, 3.3, 5.27), (0.30, 3.4, 5.06), mats["wall_yellow"], col, bevel=0.015)
    # Concrete floor cornice ledge between 1st & 2nd floor
    make_box("SM_LeftCafe_Ledge1", (-2.04, 2.0, 3.25), (0.24, 9.0, 0.14), mats["concrete_curb"], col, bevel=0.01)
    make_box("SM_LeftCafe_Parapet", (-2.06, 2.0, 7.85), (0.28, 9.0, 0.22), mats["concrete_curb"], col, bevel=0.01)

    # Recessed Café Interior Alcove (X = -2.35 .. -4.0, Y = 0.5 .. 6.0, Z = 0.16 .. 3.1)
    make_box("SM_CafeInt_BackWall", (-4.05, 3.25, 1.65), (0.20, 5.7, 3.1), mats["wall_yellow"], col)
    make_box("SM_CafeInt_SideL", (-3.15, 0.50, 1.65), (1.85, 0.20, 3.1), mats["wall_yellow"], col)
    make_box("SM_CafeInt_SideR", (-3.15, 6.00, 1.65), (1.85, 0.20, 3.1), mats["wall_yellow"], col)
    make_box("SM_CafeInt_Ceiling", (-3.15, 3.25, 3.12), (1.90, 5.7, 0.16), mats["wall_grey"], col)

    # Interior Café Wooden Counter & Glass Display Case (tủ kính)
    make_box("SM_CafeInt_Counter", (-3.25, 2.45, 0.62), (0.62, 1.85, 0.92), mats["wood_dark"], col, bevel=0.01)
    make_box("SM_CafeInt_CounterTop", (-3.25, 2.45, 1.09), (0.68, 1.92, 0.04), mats["metal_chrome"], col, bevel=0.005)
    # Glass display cabinet on counter
    make_box("SM_CafeInt_GlassBox", (-3.15, 2.15, 1.38), (0.42, 0.88, 0.54), mats["glass_clear"], col, bevel=0.005)
    for dy in (-0.44, 0.44):
        for dx in (-0.21, 0.21):
            make_box(f"SM_CafeInt_CaseBar_{dx:.1f}_{dy:.1f}", (-3.15 + dx, 2.15 + dy, 1.38), (0.02, 0.02, 0.54), mats["metal_chrome"], col)
    # Shelves & jars on back wall
    make_box("SM_CafeInt_Shelf1", (-3.82, 3.4, 1.55), (0.28, 2.2, 0.04), mats["wood_dark"], col, bevel=0.005)
    make_box("SM_CafeInt_Shelf2", (-3.82, 3.4, 2.05), (0.28, 2.2, 0.04), mats["wood_dark"], col, bevel=0.005)
    for j in range(6):
        make_cylinder(f"SM_CafeInt_Jar_{j}", (-3.80, 2.55 + j * 0.32, 1.70), 0.065, 0.24, 12, mats["glass_clear"] if j % 2 else mats["plastic_red"], col)
    # Red Vietnamese tear-off wall calendar (lịch bloc) on back wall!
    make_plane_uv("SM_CafeInt_Calendar", (-3.93, 4.75, 1.72), 0.42, 0.64, mats["vn_calendar"], col, facing="+X")
    # Hanging tungsten pendant bulb inside café
    make_cylinder("SM_CafeInt_Cord", (-2.90, 3.30, 2.84), 0.006, 0.55, 8, mats["cable_black"], col)
    make_cylinder("SM_CafeInt_Shade", (-2.90, 3.30, 2.56), 0.16, 0.09, 16, mats["iron_green"], col, r_top=0.04)
    make_cylinder("SM_CafeInt_Bulb", (-2.90, 3.30, 2.49), 0.045, 0.075, 12, mats["lamp_warm"], col)

    # Folding iron accordion gate (cửa sắt xếp) pulled partially open on both sides of café opening
    _add_accordion_gate("SM_CafeGate_L", -2.14, 1.62, 2.38, 0.16, 2.74, mats, col)
    _add_accordion_gate("SM_CafeGate_R", -2.14, 4.35, 4.98, 0.16, 2.74, mats, col)
    # Top & bottom steel gate tracks
    make_box("SM_CafeGate_TrackTop", (-2.14, 3.30, 2.75), (0.08, 3.42, 0.06), mats["metal_dark"], col)

    # 3D Corrugated Tin Awning over Café (mái tôn quán cà phê) jutting out to X = -0.55
    make_corrugated_roof("SM_Cafe_TinAwning", (-2.12, 0.35, 2.98), 5.95, 1.55, 0.42, mats["tin_roof"], col, flip_x=False)
    # Rusty steel support brackets & underside beam
    make_box("SM_Cafe_AwningFrontBeam", (-0.62, 3.32, 2.53), (0.05, 5.95, 0.05), mats["metal_dark"], col)
    for bi, by in enumerate((0.55, 2.40, 4.25, 6.10)):
        make_box(f"SM_Cafe_BracketTop_{bi}", (-1.36, by, 2.74), (1.52, 0.04, 0.04), mats["metal_dark"], col, rot=(0, 0.26, 0))
        make_box(f"SM_Cafe_BracketDiag_{bi}", (-1.62, by, 2.38), (1.10, 0.035, 0.035), mats["metal_dark"], col, rot=(0, -0.58, 0))

    # 2nd floor windows on Café house (warm glow inside right window!)
    _add_louvered_window("SM_LeftCafe_Win2A", (-2.10, 1.6, 4.75), 1.15, 1.45, "+X", mats, col, lit=False, ajar=False)
    _add_louvered_window("SM_LeftCafe_Win2B", (-2.10, 4.5, 4.75), 1.15, 1.45, "+X", mats, col, lit=True, ajar=True)

    # --- LEFT HOUSE 2: OLD TEAL 2-STORY TUBE HOUSE (Y = 6.5 .. 13.5, Z = 0..8.6) ---
    make_box("SM_LeftH2_Wall", (-2.25, 10.0, 4.3), (0.30, 7.0, 8.6), mats["wall_teal"], col, bevel=0.015)
    make_box("SM_LeftH2_Ledge", (-2.05, 10.0, 3.35), (0.22, 7.0, 0.14), mats["concrete_curb"], col, bevel=0.01)
    # Ground floor recessed weathered wooden door
    make_box("SM_LeftH2_DoorFrame", (-2.08, 8.6, 1.28), (0.14, 1.24, 2.32), mats["concrete_curb"], col, bevel=0.01)
    make_box("SM_LeftH2_DoorLeaf", (-2.11, 8.6, 1.24), (0.06, 1.08, 2.20), mats["wood_dark"], col, bevel=0.008)
    make_box("SM_LeftH2_DoorHood", (-1.85, 8.6, 2.52), (0.55, 1.65, 0.08), mats["concrete_curb"], col, bevel=0.01)
    # Ground floor small barred window
    _add_louvered_window("SM_LeftH2_Win1", (-2.10, 11.4, 1.65), 1.05, 1.15, "+X", mats, col, lit=True, ajar=False)

    # Iconic 2nd Floor Balcony + Rusted Steel Burglar Cage (chuồng cọp) at Y = 7.4..12.4, Z = 3.4..6.1
    make_box("SM_LeftH2_BalcSlab", (-1.52, 9.9, 3.38), (1.15, 5.1, 0.14), mats["concrete_curb"], col, bevel=0.012)
    make_box("SM_LeftH2_BalcWall", (-0.98, 9.9, 3.85), (0.12, 5.1, 0.88), mats["wall_teal"], col, bevel=0.01)
    make_box("SM_LeftH2_BalcRailCap", (-0.98, 9.9, 4.31), (0.16, 5.15, 0.06), mats["concrete_curb"], col, bevel=0.008)
    # Chuồng cọp steel cage bars above railing
    for i in range(16):
        by = 7.45 + i * (4.9 / 15.0)
        make_cylinder(f"SM_LeftH2_CageV_{i}", (-0.98, by, 5.18), 0.010, 1.72, 6, mats["metal_dark"], col)
    for hz in (4.75, 5.30, 5.85):
        make_box(f"SM_LeftH2_CageH_{hz:.1f}", (-0.98, 9.9, hz), (0.02, 5.05, 0.022), mats["metal_dark"], col)
    # Corrugated tin canopy over balcony
    make_corrugated_roof("SM_LeftH2_BalcTin", (-2.12, 7.30, 6.25), 5.3, 1.38, 0.30, mats["tin_roof"], col, flip_x=False)
    _add_louvered_window("SM_LeftH2_Win2", (-2.10, 9.9, 4.95), 1.55, 1.65, "+X", mats, col, lit=True, ajar=True)

    # --- LEFT HOUSE 3: FAR LEFT CORNER (Y = 13.5 .. 17.5) ---
    make_box("SM_LeftH3_Wall", (-2.25, 15.5, 3.8), (0.30, 4.0, 7.6), mats["wall_damaged"], col, bevel=0.015)
    make_corrugated_roof("SM_LeftH3_Eave", (-2.12, 13.55, 3.15), 3.6, 0.95, 0.26, mats["tin_roof"], col, flip_x=False)

    # =========================================================================
    # RIGHT SIDE (X = +2.1, facing -X)
    # =========================================================================

    # --- RIGHT HOUSE 1: DAMAGED PLASTER & RED BRICK HOUSE (Y = -2.5 .. 5.5, Z = 0..7.5) ---
    make_box("SM_RightH1_Wall", (2.25, 1.5, 3.75), (0.30, 8.0, 7.5), mats["wall_damaged"], col, bevel=0.015)
    make_box("SM_RightH1_Ledge", (2.05, 1.5, 3.25), (0.22, 8.0, 0.14), mats["concrete_curb"], col, bevel=0.01)
    # Green painted iron residential gate (cửa sắt xanh) at Y = 1.6
    make_box("SM_RightH1_GateFrame", (2.08, 1.6, 1.30), (0.14, 1.50, 2.38), mats["concrete_curb"], col, bevel=0.01)
    make_box("SM_RightH1_GateBottom", (2.10, 1.6, 0.72), (0.05, 1.34, 1.18), mats["iron_green"], col, bevel=0.006)
    for i in range(7):
        by = 1.02 + i * 0.19
        make_cylinder(f"SM_RightH1_GateBar_{i}", (2.10, by, 1.85), 0.011, 1.12, 8, mats["iron_green"], col)
    make_corrugated_roof("SM_RightH1_Awning", (2.12, 0.35, 2.75), 3.2, 1.05, 0.28, mats["tin_roof"], col, flip_x=True)
    _add_louvered_window("SM_RightH1_Win2", (2.10, 2.4, 4.75), 1.35, 1.45, "-X", mats, col, lit=True, ajar=False)

    # --- RIGHT HOUSE 2: TIỆM TẠP HÓA CÔ BA (Y = 5.5 .. 12.5, Z = 0..8.2) ---
    make_box("SM_RightTapHoa_Wall", (2.25, 9.0, 4.1), (0.30, 7.0, 8.2), mats["wall_grey"], col, bevel=0.015)
    make_box("SM_RightTapHoa_Ledge", (2.05, 9.0, 3.30), (0.22, 7.0, 0.14), mats["concrete_curb"], col, bevel=0.01)
    # Weathered rolling metal shutter (cửa cuốn cũ đóng hờ) at Y = 7.4..10.4
    make_box("SM_TapHoa_ShutterBox", (1.98, 8.9, 2.55), (0.32, 3.10, 0.34), mats["shutter_rust"], col, bevel=0.01)
    make_box("SM_TapHoa_ShutterDoor", (2.08, 8.9, 1.32), (0.06, 2.94, 2.28), mats["shutter_rust"], col, bevel=0.005)
    # Horizontal shutter corrugation ribs
    for rz in range(14):
        make_box(f"SM_TapHoa_Rib_{rz}", (2.04, 8.9, 0.28 + rz * 0.155), (0.025, 2.90, 0.022), mats["metal_dark"], col)
    # Slanted tin roof awning over Tạp Hóa
    make_corrugated_roof("SM_TapHoa_TinAwning", (2.12, 6.2, 2.92), 5.6, 1.35, 0.34, mats["tin_roof"], col, flip_x=True)
    for bi, by in enumerate((6.5, 8.9, 11.4)):
        make_box(f"SM_TapHoa_Brk_{bi}", (1.46, by, 2.70), (1.30, 0.04, 0.04), mats["metal_dark"], col, rot=(0, -0.25, 0))
    _add_louvered_window("SM_TapHoa_Win2", (2.10, 8.9, 4.95), 1.45, 1.50, "-X", mats, col, lit=False, ajar=True)

    # --- RIGHT HOUSE 3: FAR RIGHT CORNER (Y = 12.5 .. 16.5) ---
    make_box("SM_RightH3_Wall", (2.25, 14.5, 3.8), (0.30, 4.0, 7.6), mats["wall_yellow"], col, bevel=0.015)

    # =========================================================================
    # END OF ALLEY (Y = 16.5, facing -Y) + INTERACTIVE DOOR + L-BEND DEPTH
    # =========================================================================
    # End house front wall with recessed doorway opening at X = -0.65 .. +0.35, Z = 0.14 .. 2.34
    make_box("SM_EndHouse_WallL", (-1.45, 16.65, 3.8), (1.60, 0.30, 7.6), mats["wall_ochre"], col, bevel=0.015)
    make_box("SM_EndHouse_WallR", (1.28, 16.65, 3.8), (1.86, 0.30, 7.6), mats["wall_ochre"], col, bevel=0.015)
    make_box("SM_EndHouse_WallTop", (-0.15, 16.65, 5.0), (1.02, 0.30, 5.2), mats["wall_ochre"], col, bevel=0.015)
    # Dark interior foyer behind interactive door (so opening the door reveals a real warm hall!)
    make_box("SM_EndInt_Floor", (-0.15, 17.85, 0.14), (2.4, 2.2, 0.08), mats["gach_bong"], col)
    make_box("SM_EndInt_Back", (-0.15, 18.95, 1.55), (2.4, 0.2, 2.9), mats["wall_ochre"], col)
    make_box("SM_EndInt_SideL", (-1.30, 17.85, 1.55), (0.2, 2.2, 2.9), mats["wall_ochre"], col)
    make_box("SM_EndInt_SideR", (1.00, 17.85, 1.55), (0.2, 2.2, 2.9), mats["wall_ochre"], col)
    make_box("SM_EndInt_Ceil", (-0.15, 17.85, 2.95), (2.4, 2.2, 0.14), mats["wall_grey"], col)

    # Door frame around opening
    make_box("SM_EndDoor_FrameL", (-0.65, 16.52, 1.24), (0.08, 0.18, 2.24), mats["wood_dark"], col)
    make_box("SM_EndDoor_FrameR", (0.35, 16.52, 1.24), (0.08, 0.18, 2.24), mats["wood_dark"], col)
    make_box("SM_EndDoor_FrameT", (-0.15, 16.52, 2.36), (1.08, 0.18, 0.08), mats["wood_dark"], col)

    # INTERACTIVE DOOR (Pivot precisely at left hinge (-0.61, 16.50, 0.14) for clean 90° rotation in UE5!)
    door_mesh = bpy.data.meshes.new("SM_Interactive_EndDoor")
    import bmesh
    bm = bmesh.new()
    # Build door leaf offset from X = 0 .. +0.94, Y = -0.025 .. +0.025, Z = 0 .. +2.18
    res = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.94, 0.055, 2.18), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0.47, 0.0, 1.09), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, segments=2, affect="EDGES", clamp_overlap=True)
    # Add brass/metal door handle at right side (X = 0.84, Y = -0.055, Z = 1.02)
    h_res = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.03, 0.08, 0.16), verts=h_res["verts"])
    bmesh.ops.translate(bm, vec=(0.84, -0.055, 1.02), verts=h_res["verts"])
    bm.to_mesh(door_mesh)
    bm.free()
    door_obj = bpy.data.objects.new("SM_Interactive_EndDoor", door_mesh)
    door_obj.location = (-0.61, 16.50, 0.14)
    col_int.objects.link(door_obj)
    from geom_utils import box_uv_project
    box_uv_project(door_obj, scale=0.8)
    assign_mat(door_obj, mats["wood_dark"])

    # Sloped clay-tile roof overhang over end house porch (mái ngói nhỏ)
    make_box("SM_EndHouse_ClayRoof", (-0.10, 16.05, 2.86), (3.8, 1.10, 0.12), mats["clay_roof"], col, bevel=0.01, rot=(0.30, 0, 0))
    # Concrete cornice molding & parapet on end house for rich architectural silhouette
    make_box("SM_EndHouse_Ledge2", (-0.15, 16.44, 3.40), (4.2, 0.24, 0.14), mats["concrete_curb"], col, bevel=0.01)
    make_box("SM_EndHouse_Parapet", (-0.15, 16.44, 6.72), (4.3, 0.28, 0.20), mats["concrete_curb"], col, bevel=0.01)
    _add_louvered_window("SM_EndHouse_Win2", (-0.15, 16.50, 4.85), 1.35, 1.45, "-Y", mats, col, lit=True, ajar=True)

    # Iconic Vietnamese Rooftop Stainless Water Tank (bồn nước inox Sơn Hà) on steel stand!
    tx, ty, tz = 0.72, 16.95, 7.65
    make_cylinder("SM_Rooftop_WaterTank", (tx, ty, tz), 0.52, 1.45, 20, mats["metal_chrome"], col, rot=(0, math.pi * 0.5, 0.18))
    for lx in (-0.42, 0.42):
        for ly in (-0.30, 0.30):
            make_box(f"SM_TankLeg_{lx:.1f}_{ly:.1f}", (tx + lx, ty + ly, tz - 0.55), (0.045, 0.045, 0.92), mats["metal_dark"], col)
    # Rooftop Yagi TV Antenna silhouetted against overcast post-rain sky!
    ax, ay = -1.25, 16.75
    make_cylinder("SM_TVAntenna_Mast", (ax, ay, 7.65), 0.018, 2.1, 8, mats["metal_dark"], col)
    make_cylinder("SM_TVAntenna_Boom", (ax, ay, 8.45), 0.010, 1.15, 6, mats["metal_chrome"], col, rot=(0.0, 1.57, 0.45))
    for ei in range(5):
        off = -0.45 + ei * 0.22
        make_cylinder(f"SM_TVAntenna_El_{ei}", (ax + off * 0.9, ay + off * 0.42, 8.45), 0.006, 0.72 - ei * 0.06, 6, mats["metal_chrome"], col, rot=(1.57, 0.0, 0.45))

    # Pale-mint Vietnamese ceramic tile wainscoting (ốp gạch men cao 1.25m) inside café alcove
    make_plane_uv("SM_CafeInt_WainscotBack", (-3.94, 3.25, 0.78), 5.5, 1.24, mats["cafe_wainscot"], col, facing="+X")
    make_plane_uv("SM_CafeInt_WainscotSideL", (-3.15, 0.61, 0.78), 1.65, 1.24, mats["cafe_wainscot"], col, facing="+Y")
    make_plane_uv("SM_CafeInt_WainscotSideR", (-3.15, 5.89, 0.78), 1.65, 1.24, mats["cafe_wainscot"], col, facing="-Y")

    # Background buildings behind the L-bend (Y = 21.5, X = -2..10) so no horizon void is visible!
    make_box("SM_BgAlley_WallBack", (4.5, 21.8, 4.5), (14.0, 0.4, 9.0), mats["wall_teal"], col)
    make_box("SM_BgAlley_WallBehindCam", (0.0, -4.5, 4.5), (6.0, 0.4, 9.0), mats["wall_grey"], col)

    # =========================================================================
    # UE5 CONVEX COLLISION VOLUMES (UCX_)
    # =========================================================================
    make_ucx_collision("AlleyBounds", 1, (-2.30, 7.5, 2.5), (0.5, 21.0, 5.0), col_ucx)   # Left wall blocker (outside café)
    make_ucx_collision("AlleyBounds", 2, (2.25, 7.5, 2.5), (0.4, 21.0, 5.0), col_ucx)    # Right wall blocker
    make_ucx_collision("AlleyBounds", 3, (-1.45, 16.65, 2.5), (1.6, 0.4, 5.0), col_ucx)  # End left
    make_ucx_collision("AlleyBounds", 4, (1.28, 16.65, 2.5), (1.85, 0.4, 5.0), col_ucx)  # End right
    make_ucx_collision("AlleyBounds", 5, (0.0, -3.5, 2.5), (5.0, 0.4, 5.0), col_ucx)     # Behind start

    return col, col_int
