"""
Shared geometry, UV, collision (UCX_), and mesh utility helpers for Blender 4.0+ -> UE5 pipeline.
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix


def ensure_collection(name: str, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def assign_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def box_uv_project(obj, scale=1.0):
    """Generates clean world-scale cubic UV projection so PBR textures have zero stretching."""
    me = obj.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv_layer = me.uv_layers.active.data
    verts = me.vertices
    for poly in me.polygons:
        n = poly.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for li in poly.loop_indices:
            co = verts[me.loops[li].vertex_index].co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay and ax >= az:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            uv_layer[li].uv = (u, v)


def make_box(name, center, size, mat=None, col=None, bevel=0.0, uv_scale=0.5, rot=(0, 0, 0)):
    """Creates a clean UV-mapped box with optional bevel for realistic specular edges."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=min(bevel, min(size) * 0.35),
            segments=2,
            affect="EDGES",
            clamp_overlap=True,
        )
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.rotation_euler = rot
    if col is not None:
        col.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    box_uv_project(obj, scale=uv_scale)
    if mat is not None:
        assign_mat(obj, mat)
    return obj


def make_plane_uv(name, center, width, height, mat, col, facing="+X", rot_extra=(0, 0, 0)):
    """Creates a single quad with exact 0..1 upright UV mapping (ideal for Vietnamese signs/plates/posters)."""
    mesh = bpy.data.meshes.new(name)
    hw, hh = width * 0.5, height * 0.5
    if facing == "+X":
        verts = [(0, -hw, -hh), (0, hw, -hh), (0, hw, hh), (0, -hw, hh)]
    elif facing == "-X":
        verts = [(0, hw, -hh), (0, -hw, -hh), (0, -hw, hh), (0, hw, hh)]
    elif facing == "-Y":
        verts = [(-hw, 0, -hh), (hw, 0, -hh), (hw, 0, hh), (-hw, 0, hh)]
    elif facing == "+Y":
        verts = [(hw, 0, -hh), (-hw, 0, -hh), (-hw, 0, hh), (hw, 0, hh)]
    else:  # +Z
        verts = [(-hw, -hh, 0), (hw, -hh, 0), (hw, hh, 0), (-hw, hh, 0)]
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    uv = mesh.uv_layers.new(name="UVMap")
    uv.data[0].uv = (0.0, 0.0)
    uv.data[1].uv = (1.0, 0.0)
    uv.data[2].uv = (1.0, 1.0)
    uv.data[3].uv = (0.0, 1.0)
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.rotation_euler = rot_extra
    col.objects.link(obj)
    assign_mat(obj, mat)
    return obj


def make_cylinder(name, center, radius, depth, segments=16, mat=None, col=None, rot=(0, 0, 0), r_top=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius if r_top is None else r_top,
        depth=depth,
    )
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.rotation_euler = rot
    col.objects.link(obj)
    for p in mesh.polygons:
        p.use_smooth = True
    box_uv_project(obj, scale=0.8)
    if mat:
        assign_mat(obj, mat)
    return obj


def make_corrugated_roof(name, origin, length_y, depth_x, slope_z, mat, col, wave_pitch=0.09, wave_amp=0.016, flip_x=False):
    """Creates real 3D corrugated tin sheet geometry (mái tôn) with authentic sinusoidal ridges."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    ny = max(16, int(length_y / (wave_pitch * 0.25)))
    nx = 6
    verts_grid = []
    for iy in range(ny + 1):
        ty = iy / ny
        y = ty * length_y
        z_wave = math.sin(y * (2.0 * math.pi / wave_pitch)) * wave_amp
        row = []
        for ix in range(nx + 1):
            tx = ix / nx
            x = (-tx * depth_x) if flip_x else (tx * depth_x)
            z = -tx * slope_z + z_wave
            row.append(bm.verts.new((x, y, z)))
        verts_grid.append(row)
    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((
                verts_grid[iy][ix],
                verts_grid[iy][ix + 1],
                verts_grid[iy + 1][ix + 1],
                verts_grid[iy + 1][ix],
            ))
    # Give slight thickness (3mm) via solidify
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = origin
    col.objects.link(obj)
    mod = obj.modifiers.new("Solidify", "SOLIDIFY")
    mod.thickness = 0.008
    for p in mesh.polygons:
        p.use_smooth = True
    box_uv_project(obj, scale=0.6)
    assign_mat(obj, mat)
    return obj


def make_catenary_cable(name, p0, p1, sag, radius, mat, col, segments=18):
    """Creates a realistic sagging overhead cable mesh between p0 and p1."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    curve_data = bpy.data.curves.new(name=name + "_Curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = radius
    curve_data.bevel_resolution = 2
    spline = curve_data.splines.new("POLY")
    spline.points.add(segments)
    for i in range(segments + 1):
        t = i / segments
        pt = v0.lerp(v1, t)
        # Parabolic/catenary sag
        pt.z -= 4.0 * sag * t * (1.0 - t)
        spline.points[i].co = (pt.x, pt.y, pt.z, 1.0)
    c_obj = bpy.data.objects.new(name, curve_data)
    col.objects.link(c_obj)
    assign_mat(c_obj, mat)
    return c_obj


def make_ucx_collision(base_name, index, center, size, col):
    """Creates a UE5-compliant convex collision box named UCX_<BaseName>_<index:02d>."""
    cname = f"UCX_{base_name}_{index:02d}"
    obj = make_box(cname, center, size, mat=None, col=col, bevel=0.0)
    obj.hide_render = True
    obj.display_type = "WIRE"
    return obj
