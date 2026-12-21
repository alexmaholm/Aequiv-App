"""Build the Aequiv reference figure with MPFB and render it like the reference.

Run headless:
  Blender -b -P build_figure.py -- '<json params>'
Params (all optional): phenotype overrides, hair, out_dir, shorts_bottom, shorts_top.
"""
import json
import math
import os
import sys

import subprocess

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from definition import bake_definition_map
from muscles import sculpt_muscles  # noqa: E402
from faceless import build_head, make_faceless, outline  # noqa: E402
import conform  # noqa: E402
import project  # noqa: E402
import armlines  # noqa: E402
import chest  # noqa: E402
import legs  # noqa: E402
import arms  # noqa: E402
import plates  # noqa: E402
from forearm import shorten_forearms  # noqa: E402
from bl_ext.blender_org.mpfb.services.humanservice import HumanService as H

DEFAULTS = {
    "phenotype": {
        "gender": 1.0, "age": 0.5, "muscle": 1.0, "weight": 0.5,
        "proportions": 0.75, "height": 0.6, "cupsize": 0.5, "firmness": 0.5,
        "race": {"asian": 0.0, "caucasian": 1.0, "african": 0.0},
    },
    # Detail targets on top of the macros: abs, chest, V-taper, shoulders, jaw (ref-front.jpg).
    "targets": {
        "stomach-tone-incr": 1.0,
        "torso-muscle-pectoral-incr": 0.6,
        "torso-vshape-incr": 0.1,
        "l-upperarm-shoulder-muscle-incr": 0.3,
        "r-upperarm-shoulder-muscle-incr": 0.3,
        "measure-shoulder-dist-decr": 0.4,
        "hip-scale-horiz-decr": 0.35,
        "chin-width-incr": 0.3,
        "chin-prominent-incr": 0.3,
        "l-upperleg-muscle-incr": 0.7, "r-upperleg-muscle-incr": 0.7,
        "l-lowerleg-muscle-incr": 0.5, "r-lowerleg-muscle-incr": 0.5,
    },
    "hair": "",  # buzz cut is built from the scalp in make_outfit
    "eyebrows": "eyebrow001",
    "skin": "young_caucasian_male",
    # Shorts span, as fractions of body height measured from the floor (read off ref-front.jpg).
    "shorts_bottom": 0.446,
    "shorts_top": 0.588,
    "out_dir": os.path.dirname(os.path.abspath(__file__)) + "/out",
    "background": "0xd3d1cc",  # studio grey sampled from ref-front.jpg
    "camera_tilt_deg": 4.0,  # slight downward view so the floor shadow shows, as in the reference
    "side_arm_out_deg": 9.0,
    "leg_in_deg": 3.0,  # pose only; the rig keeps its rest stance  # ref-side.jpg has the arms hanging
    "width": 896,
    "height": 1200,
    # Figure top/bottom in the reference image, in pixels (ref-front.jpg).
    "ref_top_px": 75,
    "ref_bottom_px": 1148,
}


def params():
    p = json.loads(json.dumps(DEFAULTS))
    if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1:
        user = json.loads(sys.argv[sys.argv.index("--") + 1])
        p["phenotype"].update(user.pop("phenotype", {}))
        p.update(user)
    here = os.path.dirname(os.path.abspath(__file__))
    for stage in ("body", "head"):  # head is fitted after body, so it wins where they overlap
        fit_path = os.path.join(here, f"fit_result_{stage}.json")
        if p.get("use_fit", True) and os.path.exists(fit_path):
            fitted = json.load(open(fit_path))
            if "targets" in fitted:
                p["targets"].update(fitted["targets"])
                p.update(fitted.get("pose", {}))
            else:
                apply_fit(p, fitted["params"])
    tune_path = os.environ.get("TUNE") or os.path.join(here, "tune.json")
    if p.get("use_tune", True) and os.path.exists(tune_path):
        apply_fit(p, {k: v for k, v in json.load(open(tune_path)).items() if not k.startswith("_")})
    return p


POSE_KEYS = ("clavicle_drop_deg", "arm_extra_deg", "leg_in_deg", "side_arm_out_deg",
             "forearm_out_deg", "spine_pitch_deg", "neck_pitch_deg", "hand_turn_deg", "head_pitch_deg",
             "foot_out_deg")


def apply_fit(p, fitted):
    """Merge fit.py's result: pose angles as-is, signed target values into incr/decr targets."""
    from bl_ext.blender_org.mpfb.services.targetservice import TargetService as TS
    for name, value in fitted.items():
        if name in POSE_KEYS:
            p[name] = value
            continue
        paired = TS.target_full_path(f"l-{name}-incr") is not None
        for prefix in (("l-", "r-") if paired else ("",)):
            for suffix in ("-incr", "-decr"):
                p["targets"].pop(f"{prefix}{name}{suffix}", None)
            if abs(value) > 1e-3:
                p["targets"][f"{prefix}{name}{'-incr' if value > 0 else '-decr'}"] = abs(value)


def build_human(p):
    info = H._create_default_human_info_dict()
    info["name"] = "AequivAthlete"
    info["phenotype"].update(p["phenotype"])
    info["targets"] = [{"target": t, "value": v} for t, v in p["targets"].items()]
    info["rig"] = "mixamo"
    info["eyes"] = "high-poly/high-poly.mhclo"
    info["eyebrows"] = f"{p['eyebrows']}/{p['eyebrows']}.mhclo"
    info["eyelashes"] = "eyelashes01/eyelashes01.mhclo"
    info["teeth"] = "teeth_base/teeth_base.mhclo"
    info["hair"] = f"{p['hair']}/{p['hair']}.mhclo" if p["hair"] else ""
    info["skin_mhmat"] = f"{p['skin']}/{p['skin']}.mhmat"
    info["skin_material_type"] = "ENHANCED_SSS"
    settings = H.get_default_deserialization_settings()
    settings.update(subdiv_levels=1, load_clothes=False)
    basemesh = H.deserialize_from_dict(info, settings)
    # Shape keys clamp at slider_max (1.0); fitted values may go a little past it.
    keys = basemesh.data.shape_keys.key_blocks
    for t, v in p["targets"].items():
        if t in keys and v > 1.0:
            keys[t].slider_max = max(v, 1.0)
            keys[t].value = v
    return basemesh


def shell_from_group(basemesh, group_name, name, thickness, material, z_range=None):
    """Copy the posed body, keep one vertex group, and thicken it outward.

    The copy keeps the body's weights and Armature modifier, so it follows the rig.
    """
    bpy.ops.object.select_all(action="DESELECT")
    basemesh.select_set(True)
    bpy.context.view_layer.objects.active = basemesh
    bpy.ops.object.duplicate()
    shell = bpy.context.active_object
    shell.name = name
    if shell.data.shape_keys:
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    for mod in list(shell.modifiers):
        if mod.type == "MASK":
            shell.modifiers.remove(mod)

    group = shell.vertex_groups[group_name].index
    bm = bmesh.new()
    bm.from_mesh(shell.data)
    deform = bm.verts.layers.deform.active
    # The tights helper is a full bodysuit: also drop anything skinned to the arms or hands,
    # which can sit at shorts height in the A-pose.
    limbs = [g.index for g in shell.vertex_groups if "Arm" in g.name or "Hand" in g.name]
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v[deform].get(group, 0.0) < 0.5
                               or any(v[deform].get(i, 0.0) > 0.1 for i in limbs)], context="VERTS")
    if z_range:
        # Cut with planes so the hem is a straight line, not a jagged edge loop.
        for z, clear_inner in ((z_range[0], True), (z_range[1], False)):
            geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, z), plane_no=(0, 0, 1),
                                   clear_inner=clear_inner, clear_outer=not clear_inner)
    bm.to_mesh(shell.data)
    bm.free()
    assert len(shell.data.vertices) > 50, f"{name} came out empty: check {group_name} / z_range"

    solid = shell.modifiers.new("Thickness", "SOLIDIFY")
    solid.thickness = thickness
    solid.offset = 1.0
    shell.data.materials.clear()
    shell.data.materials.append(material)
    return shell


def flat_material(name, rgb, roughness):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def shorts_material(z_hem, z_top):
    """Dark boxer-brief cloth: bump-only hem lip + stitch line, waistband, soft folds.
    Driven by the rest-pose position stored in the "rest_pos" attribute, so the folds stay on the cloth when posed."""
    mat = flat_material("ShortsCloth", (0.18, 0.18, 0.165), 0.85)
    nt = mat.node_tree
    n, ln = nt.nodes, nt.links

    def node(kind, **inputs):
        nd = n.new(kind)
        for k, v in inputs.items():
            nd.inputs[k].default_value = v
        return nd

    def math(op, a, b=None):
        nd = n.new("ShaderNodeMath")
        nd.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                nd.inputs[i].default_value = v
            else:
                ln.new(v, nd.inputs[i])
        return nd.outputs[0]

    def line(coord, centre, width, sign):
        # Gaussian ridge (sign +1) or groove (sign -1) centred `centre` metres from the edge.
        d = math("MULTIPLY", math("SUBTRACT", coord, centre), 1.0 / width)
        return math("MULTIPLY", math("POWER", 2.718, math("MULTIPLY", math("MULTIPLY", d, d), -1.0)), sign)

    rest = n.new("ShaderNodeAttribute")
    rest.attribute_name = "rest_pos"
    pos = rest.outputs["Vector"]
    xyz = n.new("ShaderNodeSeparateXYZ")
    ln.new(pos, xyz.inputs[0])
    x, z = xyz.outputs[0], xyz.outputs[2]
    u = math("SUBTRACT", z, z_hem)   # height above the leg-opening hem
    v = math("SUBTRACT", z_top, z)   # depth below the waist edge

    # Soft folds: horizontal waves above the hem (fading out), diagonal noise around the crotch.
    ln_in = n.new("ShaderNodeCombineXYZ")
    ln.new(math("MULTIPLY", x, 30.0), ln_in.inputs[0])
    ln.new(math("MULTIPLY", z, 30.0), ln_in.inputs[2])
    warp = node("ShaderNodeTexNoise", **{"Scale": 1.0, "Detail": 1.0, "Roughness": 0.5})
    ln.new(ln_in.outputs[0], warp.inputs["Vector"])
    wave = node("ShaderNodeTexWave", **{"Scale": 30.0, "Distortion": 7.0, "Detail": 1.0})
    wave.wave_type, wave.bands_direction, wave.wave_profile = "BANDS", "Z", "SIN"
    ln.new(pos, wave.inputs["Vector"])
    hem_fade = math("MULTIPLY", math("MINIMUM", math("MAXIMUM", math("SUBTRACT", 1.0, math("MULTIPLY", u, 8.0)), 0.0), 1.0),
                    math("MINIMUM", math("MAXIMUM", math("MULTIPLY", math("SUBTRACT", u, 0.03), 60.0), 0.0), 1.0))
    folds = math("MULTIPLY", math("SUBTRACT", wave.outputs["Fac"], 0.5), math("MULTIPLY", hem_fade, 0.25))

    # Crotch whiskers: diagonal folds rising from the crotch toward the hips (ref-front.jpg),
    # sin() across lines u - 0.9|x| = const, masked to a soft patch around the crotch.
    ax = math("ABSOLUTE", x)
    diag = math("SUBTRACT", u, math("MULTIPLY", ax, 0.9))
    whisk = math("SINE", math("MULTIPLY", diag, 6.2832 / 0.035))
    wn = node("ShaderNodeTexNoise", **{"Scale": 6.0, "Detail": 1.0, "Roughness": 0.5})
    ln.new(pos, wn.inputs["Vector"])
    cx = math("POWER", 2.718, math("MULTIPLY", math("MULTIPLY", math("SUBTRACT", ax, 0.06), math("SUBTRACT", ax, 0.06)), -250.0))
    dz = math("SUBTRACT", u, 0.12)
    cz = math("POWER", 2.718, math("MULTIPLY", math("MULTIPLY", dz, dz), -150.0))
    crotch = math("MULTIPLY", math("MULTIPLY", whisk, wn.outputs["Fac"]), math("MULTIPLY", math("MULTIPLY", cx, cz), 0.4))

    h = folds
    for term in (line(u, 0.018, 0.0025, -0.6),     # hem seam
                 line(v, 0.040, 0.0030, -1.0),     # waistband seam
                                  crotch):
        h = math("ADD", h, term)
    bump = node("ShaderNodeBump", Strength=0.45, Distance=0.006)
    ln.new(h, bump.inputs["Height"])
    ln.new(bump.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    return mat


def make_outfit(basemesh, p):
    # Evaluated mesh: shape-key targets applied, helper geometry masked out.
    evaluated = basemesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    zs = [(basemesh.matrix_world @ v.co).z for v in evaluated.to_mesh().vertices]
    evaluated.to_mesh_clear()
    height = max(zs) - min(zs)
    shell_from_group(basemesh, "body", "AequivAthlete.shorts", 0.003,  # skin-tight, like the reference
                     shorts_material(min(zs) + p["shorts_bottom"] * height, min(zs) + p["shorts_top"] * height),
                     z_range=(p["shorts_bottom"] * height, p["shorts_top"] * height))
    shorts = bpy.data.objects["AequivAthlete.shorts"]
    rest = shorts.data.attributes.new("rest_pos", "FLOAT_VECTOR", "POINT")
    rest.data.foreach_set("vector", [c for v in shorts.data.vertices for c in shorts.matrix_world @ v.co])
    # The buzz cut is a baked hair mask + bump on the body (see definition.py), not a shell.
    return height


def clay_material():
    mat = bpy.data.materials.new("Clay")
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.575, 0.547, 0.497, 1)
    bsdf.inputs["Roughness"].default_value = 0.6
    return mat


def body_clay_material(basemesh, height, map_path):
    """Clay with baked muscle grooves (R) as bump; body UVs only."""
    mat = clay_material()
    mat.name = "ClayBody"
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bake_definition_map(basemesh, height, map_path)
    tex.interpolation = "Cubic"
    split = nodes.new("ShaderNodeSeparateColor")
    links.new(tex.outputs["Color"], split.inputs["Color"])
    depth = nodes.new("ShaderNodeMath")
    depth.operation = "MULTIPLY"
    links.new(split.outputs["Red"], depth.inputs[0])
    depth.inputs[1].default_value = -0.9  # grooves cut in; height in centimetres (Bump distance 0.01)
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = float(os.environ.get("BUMP", "0.3"))
    bump.inputs["Distance"].default_value = 0.010
    links.new(depth.outputs[0], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], nodes["Principled BSDF"].inputs["Normal"])
    return mat


def use_gpu(scene):
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for dev in prefs.devices:
            dev.use = True
        scene.cycles.device = "GPU"
    except (KeyError, TypeError) as err:  # no Metal: CPU still renders, just slower
        print(f"GPU unavailable, using CPU: {err}")


def setup_stage(p, height):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 128
    scene.cycles.use_denoising = True
    use_gpu(scene)
    scene.render.resolution_x = p["width"]
    scene.render.resolution_y = p["height"]
    scene.render.film_transparent = True  # background is composited afterwards
    scene.view_settings.view_transform = "AgX"
    world = bpy.data.worlds.new("Studio") if not scene.world else scene.world
    scene.world = world
    world.use_nodes = True
    # Camera sees a light studio grey; the figure gets only dim ambient, so the area lights shape it.
    nodes, links = world.node_tree.nodes, world.node_tree.links
    seen = nodes["Background"]
    seen.inputs["Color"].default_value = (0.62, 0.62, 0.6, 1)
    seen.inputs["Strength"].default_value = 1.0
    ambient = nodes.new("ShaderNodeBackground")
    ambient.inputs["Color"].default_value = (0.62, 0.62, 0.6, 1)
    ambient.inputs["Strength"].default_value = 0.17
    mix = nodes.new("ShaderNodeMixShader")
    light_path = nodes.new("ShaderNodeLightPath")
    links.new(light_path.outputs["Is Camera Ray"], mix.inputs["Fac"])
    links.new(ambient.outputs["Background"], mix.inputs[1])
    links.new(seen.outputs["Background"], mix.inputs[2])
    links.new(mix.outputs["Shader"], nodes["World Output"].inputs["Surface"])

    bpy.ops.mesh.primitive_plane_add(size=20)
    bpy.context.active_object.is_shadow_catcher = True

    for name, loc, energy, size in [
        ("Key", (-2.8, -1.8, height * 1.75), 115, 1.8),
        ("Fill", (2.4, -2.4, height * 0.9), 24, 3.0),
        ("Rim", (0.0, 2.5, height * 1.3), 50, 2.0),
    ]:
        light = bpy.data.lights.new(name, "AREA")
        light.energy = energy
        light.size = size
        obj = bpy.data.objects.new(name, light)
        obj.location = loc
        scene.collection.objects.link(obj)
        direction = obj.location.copy()
        direction.z -= height * 0.55
        obj.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()

    # Frame the figure exactly as tall and as placed as in the reference.
    frac = (p["ref_bottom_px"] - p["ref_top_px"]) / p["height"]
    ortho = height / frac
    center_px = (p["ref_top_px"] + p["ref_bottom_px"]) / 2
    cam_z = height / 2 + (center_px - p["height"] / 2) / p["height"] * ortho
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ortho
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam, cam_z


def rotate_about_y(bone, degrees):
    """Rotate a pose bone about the world front axis through its head (the figure faces -Y)."""
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    pb = arm.pose.bones[bone]
    head = pb.head.copy()
    pb.matrix = (Matrix.Translation(head) @ Matrix.Rotation(math.radians(degrees), 4, "Y")
                 @ Matrix.Translation(-head) @ pb.matrix)
    bpy.context.view_layer.update()


def rotate_about_x(bone, degrees):
    """Pitch a pose bone about the world lateral axis through its head (+ leans forward)."""
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    pb = arm.pose.bones[bone]
    head = pb.head.copy()
    pb.matrix = (Matrix.Translation(head) @ Matrix.Rotation(math.radians(-degrees), 4, "X")
                 @ Matrix.Translation(-head) @ pb.matrix)
    bpy.context.view_layer.update()


def turn_hand(bone, degrees):
    """Spin a hand about its own length, so the palm faces the camera as in ref-front.jpg."""
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    pb = arm.pose.bones[bone]
    head, axis = pb.head.copy(), (pb.tail - pb.head).normalized()
    pb.matrix = (Matrix.Translation(head) @ Matrix.Rotation(math.radians(degrees), 4, axis)
                 @ Matrix.Translation(-head) @ pb.matrix)
    bpy.context.view_layer.update()


def close_fingers(side, amount):
    """Swing index, ring and pinky toward the middle finger: the rest hand is spread wide."""
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    bones = arm.pose.bones
    middle = bones[f"mixamorig:{side}HandMiddle1"]
    want_dir = (middle.tail - middle.head).normalized()
    for finger in ("Index", "Ring", "Pinky"):
        pb = bones[f"mixamorig:{side}Hand{finger}1"]
        cur = (pb.tail - pb.head).normalized()
        aim = cur.rotation_difference(cur.lerp(want_dir, amount).normalized()).to_matrix().to_4x4()
        head = pb.head.copy()
        pb.matrix = Matrix.Translation(head) @ aim @ Matrix.Translation(-head) @ pb.matrix
        bpy.context.view_layer.update()
    thumb = bones[f"mixamorig:{side}HandThumb1"]  # lay the thumb along the index finger
    cur = (thumb.tail - thumb.head).normalized()
    index = bones[f"mixamorig:{side}HandIndex1"]
    aim = cur.rotation_difference(cur.lerp((index.tail - index.head).normalized(), 0.4).normalized())
    head = thumb.head.copy()
    thumb.matrix = Matrix.Translation(head) @ aim.to_matrix().to_4x4() @ Matrix.Translation(-head) @ thumb.matrix
    bpy.context.view_layer.update()


def light_from_side():
    """ref-side.jpg is lit from the camera's side and slightly behind, not from the front rig."""
    for name, x, y in (("Key", 2.8, 1.2), ("Fill", 2.6, -2.2), ("Rim", -0.5, 2.6)):
        obj = bpy.data.objects[name]
        obj.location.x, obj.location.y = x, y
        aim = obj.location.copy()
        aim.z *= 0.45
        obj.rotation_euler = (-Vector((x, y, aim.z))).to_track_quat("-Z", "Y").to_euler()


# Relaxed curl per joint in degrees, a little more for each finger toward the pinky (ref-front.jpg).
CURL = {"Index": (4, 7, 4), "Middle": (6, 10, 6), "Ring": (8, 13, 8), "Pinky": (11, 16, 10),
        "Thumb": (0, 6, 8)}


def curl_fingers(side):
    """Bend every finger joint toward the palm; the palm side is where the thumb sits."""
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    bones = arm.pose.bones
    hand = bones[f"mixamorig:{side}Hand"]
    palm = (bones[f"mixamorig:{side}HandIndex1"].head - hand.head).cross(
        bones[f"mixamorig:{side}HandPinky1"].head - hand.head).normalized()
    if (bones[f"mixamorig:{side}HandThumb3"].tail - hand.head).dot(palm) < 0:
        palm = -palm
    for finger, angles in CURL.items():
        for joint, degrees in enumerate(angles, 1):
            pb = bones[f"mixamorig:{side}Hand{finger}{joint}"]
            head = pb.head.copy()
            axis = (pb.tail - pb.head).cross(palm).normalized()
            pb.matrix = Matrix.Translation(head) @ Matrix.Rotation(math.radians(degrees), 4, axis) @ Matrix.Translation(-head) @ pb.matrix
            bpy.context.view_layer.update()


def pose_for_view(p, view):
    """Reference pose: the rig's rest pose stays untouched, this only poses the render."""
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    for side, sign in (("Left", 1.0), ("Right", -1.0)):
        rotate_about_y(f"mixamorig:{side}Shoulder", sign * p.get("clavicle_drop_deg", 0.0))
    rotate_about_x("mixamorig:Spine1", p.get("spine_pitch_deg", 0.0))
    rotate_about_x("mixamorig:Neck", p.get("neck_pitch_deg", 0.0))
    rotate_about_x("mixamorig:Head", p.get("head_pitch_deg", 0.0))
    if view == "front":
        for side, sign in (("Left", 1.0), ("Right", -1.0)):
            rotate_about_y(f"mixamorig:{side}Arm", sign * p.get("arm_extra_deg", 0.0))
            rotate_about_y(f"mixamorig:{side}ForeArm", sign * p.get("forearm_out_deg", 0.0))
            turn_hand(f"mixamorig:{side}Hand", sign * p.get("hand_turn_deg", 0.0))
        flatten_forearms()
        bring_legs_in(p["leg_in_deg"])
        for side, sign in (("Left", 1.0), ("Right", -1.0)):
            turn_foot_out(f"mixamorig:{side}Foot", sign * p.get("foot_out_deg", 0.0))
    else:
        drop_arms(p["side_arm_out_deg"])
    for side in ("Left", "Right"):
        close_fingers(side, 0.95)
        curl_fingers(side)


def flatten_forearms():
    """Keep the forearm in the upper arm's frontal plane, so the front view shows its true length."""
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    for side in ("Left", "Right"):
        upper, pb = arm.pose.bones[f"mixamorig:{side}Arm"], arm.pose.bones[f"mixamorig:{side}ForeArm"]
        cur = (pb.tail - pb.head).normalized()
        want = Vector((cur.x, (upper.tail - upper.head).normalized().y, cur.z)).normalized()
        head = pb.head.copy()
        pb.matrix = Matrix.Translation(head) @ cur.rotation_difference(want).to_matrix().to_4x4() @ Matrix.Translation(-head) @ pb.matrix
        bpy.context.view_layer.update()


def bring_legs_in(degrees):
    """Adduct both thighs about the world front axis; the reference stands with feet closer."""
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    for side, sign in (("Left", 1.0), ("Right", -1.0)):
        pb = arm.pose.bones[f"mixamorig:{side}UpLeg"]
        head = pb.head.copy()
        spin = Matrix.Rotation(math.radians(sign * degrees), 4, "Y")
        pb.matrix = Matrix.Translation(head) @ spin @ Matrix.Translation(-head) @ pb.matrix
    bpy.context.view_layer.update()


def turn_foot_out(bone, degrees):
    """Toe a foot outward about the world up axis through the ankle."""
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    pb = arm.pose.bones[bone]
    head = pb.head.copy()
    spin = Matrix.Rotation(math.radians(degrees), 4, "Z")
    pb.matrix = Matrix.Translation(head) @ spin @ Matrix.Translation(-head) @ pb.matrix
    bpy.context.view_layer.update()


def drop_arms(out_degrees):
    """Hang both arms by the sides: upper arm aimed out_degrees from vertical, hands by the thighs."""
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    out = math.radians(out_degrees)
    for side, sign in (("Left", 1.0), ("Right", -1.0)):
        # Absolute aim, not a delta from the rest A-pose: the rest angle moves with every shape change.
        for bone, forward in ((f"mixamorig:{side}Arm", -0.18), (f"mixamorig:{side}ForeArm", 0.32)):
            pb = arm.pose.bones[bone]
            want = Vector((sign * math.sin(out), -forward, -math.cos(out))).normalized()
            aim = (pb.tail - pb.head).rotation_difference(want).to_matrix().to_4x4()
            head = pb.head.copy()
            pb.matrix = Matrix.Translation(head) @ aim @ Matrix.Translation(-head) @ pb.matrix
            bpy.context.view_layer.update()


def place_camera(cam, cam_z, view, p):
    tilt = math.radians(p["camera_tilt_deg"])
    dist = 6.0
    rise = dist * math.sin(tilt)
    if view == "front":
        cam.location = (0.0, -dist * math.cos(tilt), cam_z + rise)
        cam.rotation_euler = (math.radians(90) - tilt, 0.0, 0.0)
    else:  # the figure's left side, facing screen-left like ref-side.jpg
        cam.location = (dist * math.cos(tilt), 0.0, cam_z + rise)
        cam.rotation_euler = (math.radians(90) - tilt, 0.0, math.radians(90))


def render(cam, cam_z, view, path, p):
    place_camera(cam, cam_z, view, p)
    raw = path.replace(".png", "_rgba.png")
    bpy.context.scene.render.filepath = raw
    bpy.ops.render.render(write_still=True)
    # Studio backdrop with a soft vignette, like the reference, under the shadow-catcher alpha.
    w, h = p["width"], p["height"]
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", f"color=c={p['background']}:s={w}x{h},vignette=angle=0.22",
                    "-i", raw, "-filter_complex", "[0][1]overlay=format=auto", "-frames:v", "1", path],
                   check=True)


def main():
    p = params()
    os.makedirs(p["out_dir"], exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    basemesh = build_human(p)
    height = make_outfit(basemesh, p)
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    shorts = [bpy.data.objects["AequivAthlete.shorts"]]
    print(f"MUSCLES peak={sculpt_muscles(basemesh, rig, shorts, prepare=make_faceless):.4f} m")
    shorten_forearms(basemesh, rig, 0.88)
    armlines.carve(basemesh, rig)
    legs.shape(basemesh)
    conform.apply([basemesh, *shorts], height)
    cam, cam_z = setup_stage(p, height)
    print(f"FIGURE height={height:.3f}")
    shape = outline(rig, cam, cam_z, p, place_camera, pose_for_view)
    if os.environ.get("STAGE_ONLY"):      # the body just before the head is built, so headtest.py can try a new head in a minute
        import pickle
        pickle.dump(shape, open(f"{p['out_dir']}/stage_shape.pkl", "wb"))
        bpy.ops.wm.save_as_mainfile(filepath=f"{p['out_dir']}/stage_prehead.blend")
        return
    build_head(basemesh, shape)
    chest.shape(basemesh, rig, cam, cam_z, p, place_camera, pose_for_view)

    out = p["out_dir"]
    clay = clay_material()
    body_clay = body_clay_material(basemesh, height, f"{out}/definition_map.exr")
    skip = {"AequivAthlete.shorts", "Plane"}
    for obj in [o for o in bpy.data.objects if o.type == "MESH" and o.name not in skip]:
        obj.data.materials.clear()
        obj.data.materials.append(body_clay if obj == basemesh else clay)
    for view in ("front", "side"):
        pose_for_view(p, view)
        place_camera(cam, cam_z, view, p)
        project.project(basemesh, cam, view)
    project.apply(body_clay, float(os.environ.get("PROJ", "1.3")))
    armlines.shade(body_clay)
    shorts = bpy.data.objects["AequivAthlete.shorts"]
    pose_for_view(p, "front")
    place_camera(cam, cam_z, "front", p)
    project.project(shorts, cam, "front")
    project.apply(shorts.data.materials[0], float(os.environ.get("CLOTH", "1.0")), views=("front",), cloth=True)
    arms.thicken(basemesh, rig)
    plates.build(basemesh, rig)           # last, so the old painted shading can be faded where the new volumes lie
    bpy.ops.wm.save_as_mainfile(filepath=f"{out}/aequiv_athlete.blend")
    pose_for_view(p, "front")
    render(cam, cam_z, "front", f"{out}/front_clay.png", p)
    light_from_side()
    pose_for_view(p, "side")
    render(cam, cam_z, "side", f"{out}/side_clay.png", p)


if __name__ == "__main__":
    main()
