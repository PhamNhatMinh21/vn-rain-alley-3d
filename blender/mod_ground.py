"""
Builds the wet Vietnamese alley road surface (with subtle puddle depressions),
raised mossy concrete curbs/steps (bậc tam cấp), recessed gutters, cast-iron storm grates,
and the retro Vietnamese cement-tiled (gạch bông) café alcove floor.
"""
import math
import bpy
import bmesh
from geom_utils import ensure_collection, make_box, make_plane_uv, assign_mat


def build_ground(mats):
    col = ensure_collection("01_Ground")

    # 1. Subdivided main alley wet road surface (X: -1.78..+1.78, Y: -3.5..18.5)
    # UV0 maps 0..1 exactly to puddle_mask.png!
    mesh = bpy.data.meshes.new("SM_AlleyRoad_Main")
    bm = bmesh.new()
    nx, ny = 36, 120
    x0, x1 = -1.78, 1.78
    y0, y1 = -3.5, 18.5
    grid = []
    for iy in range(ny + 1):
        v = iy / ny
        y = y0 + v * (y1 - y0)
        row = []
        for ix in range(nx + 1):
            u = ix / nx
            x = x0 + u * (x1 - x0)
            # Subtle realistic alley drainage profile: slightly higher edges, gentle wheel-track dips
            crown = 0.018 * ((u - 0.5) * 2.0) ** 2
            micro = 0.004 * math.sin(y * 1.4 + x * 2.1) + 0.003 * math.cos(y * 3.1 - x * 1.7)
            # Slight depression where hero puddles pool (keeps standing water visually recessed)
            p1 = -0.009 * math.exp(-(((u - 0.44) ** 2) / 0.03 + ((v - 0.24) ** 2) / 0.012))
            p2 = -0.011 * math.exp(-(((u - 0.52) ** 2) / 0.045 + ((v - 0.48) ** 2) / 0.018))
            p3 = -0.009 * math.exp(-(((u - 0.46) ** 2) / 0.04 + ((v - 0.72) ** 2) / 0.016))
            z = crown + micro + p1 + p2 + p3
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for iy in range(ny):
        for ix in range(nx):
            f = bm.faces.new((
                grid[iy][ix],
                grid[iy][ix + 1],
                grid[iy + 1][ix + 1],
                grid[iy + 1][ix],
            ))
            f.smooth = True
            coords = [
                (ix / nx, iy / ny),
                ((ix + 1) / nx, iy / ny),
                ((ix + 1) / nx, (iy + 1) / ny),
                (ix / nx, (iy + 1) / ny),
            ]
            for loop, uv in zip(f.loops, coords):
                loop[uv_layer].uv = uv

    bm.to_mesh(mesh)
    bm.free()
    road_obj = bpy.data.objects.new("SM_AlleyRoad_Main", mesh)
    col.objects.link(road_obj)
    assign_mat(road_obj, mats["road_wet"])

    # L-bend continuation road going right at end of alley (Y: 16.5..22.0, X: 1.5..10.5)
    make_box("SM_AlleyRoad_Bend", (5.8, 19.2, -0.04), (9.5, 5.6, 0.08), mats["road_wet"], col, uv_scale=0.12)

    # 2. Recessed drainage gutters on both sides (X = ±1.76)
    make_box("SM_Gutter_Left", (-1.82, 7.5, -0.03), (0.20, 22.0, 0.06), mats["concrete_curb"], col, bevel=0.008)
    make_box("SM_Gutter_Right", (1.82, 7.5, -0.03), (0.20, 22.0, 0.06), mats["concrete_curb"], col, bevel=0.008)

    # 3. Raised concrete curbs / steps (bậc tam cấp) along left & right houses
    # Left side steps
    make_box("SM_Curb_Left_Cafe", (-1.98, 3.25, 0.06), (0.36, 6.5, 0.14), mats["concrete_curb"], col, bevel=0.015)
    make_box("SM_Step_Cafe_Entry", (-2.04, 3.3, 0.14), (0.28, 3.6, 0.10), mats["concrete_curb"], col, bevel=0.012)
    make_box("SM_Curb_Left_House2", (-1.96, 10.0, 0.055), (0.32, 7.0, 0.13), mats["concrete_curb"], col, bevel=0.014)
    make_box("SM_Curb_Left_House3", (-1.96, 15.2, 0.05), (0.32, 3.5, 0.12), mats["concrete_curb"], col, bevel=0.014)

    # Right side steps
    make_box("SM_Curb_Right_H1", (1.96, 2.2, 0.06), (0.34, 6.8, 0.14), mats["concrete_curb"], col, bevel=0.015)
    make_box("SM_Curb_Right_TapHoa", (1.96, 9.0, 0.055), (0.36, 7.0, 0.13), mats["concrete_curb"], col, bevel=0.014)
    make_box("SM_Curb_Right_Far", (1.96, 14.5, 0.05), (0.32, 4.0, 0.12), mats["concrete_curb"], col, bevel=0.014)

    # End house concrete step (in front of interactive door)
    make_box("SM_Step_EndDoor", (-0.15, 16.22, 0.06), (1.85, 0.56, 0.14), mats["concrete_curb"], col, bevel=0.014)

    # 4. Cast-iron slotted storm grates (nắp cống) along the wet gutter
    for idx, (gx, gy) in enumerate([(-1.72, 2.1), (1.72, 5.8), (-1.72, 11.4)]):
        # Outer frame
        make_box(f"SM_DrainFrame_{idx}", (gx, gy, 0.005), (0.30, 0.48, 0.025), mats["metal_dark"], col, bevel=0.004)
        # Slotted iron bars
        for b in range(7):
            by = gy - 0.18 + b * 0.06
            make_box(f"SM_DrainBar_{idx}_{b}", (gx, by, 0.014), (0.24, 0.022, 0.016), mats["metal_dark"], col, bevel=0.003)

    # 5. Cafe interior retro cement tile floor (gạch bông) at X = -2.1..-4.0, Y = 0.5..6.0
    make_plane_uv(
        "SM_CafeFloor_GachBong",
        center=(-3.05, 3.25, 0.16),
        width=1.95,
        height=5.5,
        mat=mats["gach_bong"],
        col=col,
        facing="+Z",
    )
    return col
