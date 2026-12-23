"""Blender bindings shared by blender_rig.py and blender_sweep.py: scene, cards, world, demo subjects.

Import only inside Blender. Tested with Blender 5.3.1.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import card_planner as cp  # noqa: E402

SUBJECTS = ("bottle", "device", "cylinder", "none")


def script_args() -> list[str]:
    """Arguments after `--`; Blender keeps everything before it for itself."""
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def clear_scene() -> None:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def override_settings(engine: str, samples: int | None, width: int | None, height: int | None,
                      view_transform: str | None) -> None:
    """For a user's .blend: switch engine and change only the settings that were asked for."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES" if engine == "cycles" else "BLENDER_EEVEE"
    if engine == "eevee":
        scene.eevee.use_raytracing = True
    if width:
        scene.render.resolution_x = width
    if height:
        scene.render.resolution_y = height
    if samples:
        if engine == "cycles":
            scene.cycles.samples = samples
        else:
            scene.eevee.taa_render_samples = samples
    if view_transform:
        scene.view_settings.view_transform = view_transform


def set_engine(engine: str, samples: int, width: int, height: int, view_transform: str) -> None:
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = view_transform
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    if engine == "cycles":
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = samples
        scene.cycles.seed = 0
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.01
        scene.cycles.use_denoising = True
    else:
        scene.render.engine = "BLENDER_EEVEE"
        scene.eevee.taa_render_samples = samples
        scene.eevee.use_raytracing = True
        scene.eevee.ray_tracing_method = "SCREEN"
        scene.eevee.ray_tracing_options.resolution_scale = "1"


def add_camera(location, look_at, lens_mm: float):
    data = bpy.data.cameras.new("rr_camera")
    data.lens, data.sensor_width = lens_mm, 36.0
    data.clip_start = 0.01
    cam = link(bpy.data.objects.new("rr_camera", data))
    cam.location = location
    cam.rotation_euler = (Vector(look_at) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    return cam


# ---------------------------------------------------------------- materials

def principled(name: str, **inputs):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    node = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for key, value in inputs.items():
        node.inputs[key.replace("_", " ")].default_value = value
    return mat


def brushed_metal(name: str, roughness: float = 0.32, anisotropy: float = 0.85, axis: str = "Z"):
    """Brushed aluminium with the grain running around `axis` (radial tangent)."""
    mat = principled(name, Base_Color=(0.78, 0.79, 0.80, 1), Metallic=1.0, Roughness=roughness)
    tree = mat.node_tree
    node = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    node.inputs["Anisotropic"].default_value = anisotropy
    tangent = tree.nodes.new("ShaderNodeTangent")
    tangent.direction_type, tangent.axis = "RADIAL", axis
    tree.links.new(tangent.outputs["Tangent"], node.inputs["Tangent"])
    return mat


def _emission_material(name: str, card: dict):
    """Emission = radiance x gradient x feathered edges, read from the card's UVs."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    new, wire = tree.nodes.new, tree.links.new
    output = new("ShaderNodeOutputMaterial")
    emit = new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*card["color"], 1.0)
    wire(emit.outputs[0], output.inputs["Surface"])
    uv = new("ShaderNodeTexCoord")
    split = new("ShaderNodeSeparateXYZ")
    wire(uv.outputs["UV"], split.inputs[0])

    def multiply(a, b):
        node = new("ShaderNodeMath")
        node.operation = "MULTIPLY"
        for socket, value in zip(node.inputs, (a, b)):
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                wire(value, socket)
        return node.outputs[0]

    strength = card["radiance"]
    if card["gradient"]:
        ramp = new("ShaderNodeValToRGB")
        elements = ramp.color_ramp.elements
        stops = card["gradient"]["stops"]
        while len(elements) < len(stops):
            elements.new(0.5)
        for element, (position, value) in zip(elements, stops):
            element.position = position
            element.color = (value, value, value, 1)
        wire(split.outputs["X" if card["gradient"]["axis"] == "u" else "Y"], ramp.inputs[0])
        strength = multiply(ramp.outputs["Color"], strength)
    if card["feather"] > 0:
        for axis in ("X", "Y"):
            for low, high in ((0.0, card["feather"]), (1.0, 1.0 - card["feather"])):
                fade = new("ShaderNodeMapRange")
                fade.interpolation_type = "SMOOTHSTEP"
                fade.inputs["From Min"].default_value = low
                fade.inputs["From Max"].default_value = high
                wire(split.outputs[axis], fade.inputs["Value"])
                strength = multiply(fade.outputs["Result"], strength)
    if isinstance(strength, (int, float)):
        emit.inputs["Strength"].default_value = strength
    else:
        wire(strength, emit.inputs["Strength"])
    return mat


# ---------------------------------------------------------------- cards

def card_axes(normal):
    """(right, up, normal) of a card; u runs along `right` for someone at the product facing the card."""
    n = Vector(normal).normalized()
    hint = Vector((0, 0, 1)) if abs(n.z) < 0.999 else Vector((0, 1, 0))
    right = hint.cross(n).normalized()
    return right, n.cross(right), n


def card_mesh(card: dict):
    right, up, _ = card_axes(card["normal"])
    centre = Vector(card["centre"])
    half_w, half_h = card["width"] / 2, card["height"] / 2
    verts = [centre + right * (sx * half_w) + up * (sy * half_h) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    mesh = bpy.data.meshes.new(card["name"])
    mesh.from_pydata([tuple(v) for v in verts], [], [(0, 1, 2, 3)])
    layer = mesh.uv_layers.new(name="UVMap")
    for loop, uv in zip(layer.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop.uv = uv
    return mesh


def add_card(card: dict):
    """Emissive (or black) mesh card with the ray visibility a reflection card needs."""
    mesh = card_mesh(card)
    mesh.materials.append(_emission_material(card["name"], card))
    obj = link(bpy.data.objects.new(card["name"], mesh))
    obj.visible_camera = False
    obj.visible_shadow = card["casts_shadow"]
    obj.visible_diffuse = not card["reflection_only"]
    obj.visible_glossy = True
    obj.visible_transmission = True
    obj.visible_volume_scatter = False
    return obj


def add_card_as_light(card: dict):
    """EEVEE stand-in: screen tracing cannot see a camera-hidden mesh, but lights still reflect."""
    mean = card["radiance"]
    if card["gradient"]:
        values = [v for _, v in card["gradient"]["stops"]]
        mean *= sum(values) / len(values)
    data = bpy.data.lights.new(card["name"], "AREA")
    data.shape, data.size, data.size_y = "RECTANGLE", card["width"], card["height"]
    data.color = card["color"]
    data.energy = cp.power_for_radiance(mean, card["width"], card["height"])
    data.use_custom_distance, data.cutoff_distance = True, 100.0
    obj = link(bpy.data.objects.new(card["name"], data))
    obj.location = card["centre"]
    obj.rotation_euler = Vector(card["normal"]).to_track_quat("-Z", "Y").to_euler()
    return obj


def exclude_from(cards: list, excluded) -> None:
    """Light-link every card so it neither lights nor reflects in `excluded` (Cycles for meshes)."""
    collection = bpy.data.collections.new("rr_not_receivers")
    collection.objects.link(excluded)
    collection.collection_objects[0].light_linking.link_state = "EXCLUDE"
    for card in cards:
        card.light_linking.receiver_collection = collection


# ---------------------------------------------------------------- world

def set_world(reflection_color, camera_color, hdr: str | None = None, rotation_deg: float = 0.0,
              strength: float = 1.0):
    """World that reflections see one way and the camera sees another. Returns the mapping node."""
    world = bpy.data.worlds.new("rr_world")
    bpy.context.scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()
    new, wire = tree.nodes.new, tree.links.new
    output = new("ShaderNodeOutputWorld")
    reflected = new("ShaderNodeBackground")
    reflected.inputs["Color"].default_value = (*reflection_color, 1)
    reflected.inputs["Strength"].default_value = strength
    mapping = None
    if hdr:
        coords = new("ShaderNodeTexCoord")
        mapping = new("ShaderNodeMapping")
        mapping.inputs["Rotation"].default_value = (0, 0, math.radians(rotation_deg))
        texture = new("ShaderNodeTexEnvironment")
        texture.image = bpy.data.images.load(str(Path(hdr).resolve()), check_existing=True)
        wire(coords.outputs["Generated"], mapping.inputs["Vector"])
        wire(mapping.outputs["Vector"], texture.inputs["Vector"])
        wire(texture.outputs["Color"], reflected.inputs["Color"])
    seen = new("ShaderNodeBackground")
    seen.inputs["Color"].default_value = (*camera_color, 1)
    path = new("ShaderNodeLightPath")
    mix = new("ShaderNodeMixShader")
    wire(path.outputs["Is Camera Ray"], mix.inputs["Fac"])
    wire(reflected.outputs[0], mix.inputs[1])
    wire(seen.outputs[0], mix.inputs[2])
    wire(mix.outputs[0], output.inputs["Surface"])
    return mapping


# ---------------------------------------------------------------- demo subjects

def _lathe(name: str, profile: list[tuple[float, float]], material, segments: int = 192, sharp_deg: float = 35.0):
    """Surface of revolution from (radius, z) pairs."""
    verts, faces = [], []
    for radius, z in profile:
        for i in range(segments):
            a = 2 * math.pi * i / segments
            verts.append((radius * math.cos(a), radius * math.sin(a), z))
    for ring in range(len(profile) - 1):
        for i in range(segments):
            j = (i + 1) % segments
            base, above = ring * segments, (ring + 1) * segments
            faces.append((base + i, base + j, above + j, above + i))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.validate()
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(sharp_deg))
    mesh.materials.append(material)
    return link(bpy.data.objects.new(name, mesh))


def _arc(cx: float, cz: float, r: float, a0: float, a1: float, steps: int = 8):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
             cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / steps))) for i in range(steps + 1)]


def _rounded_box(name: str, size, radius: float, material):
    """Box bevelled with a modifier; the rounded edges are what catch the strip lights."""
    sx, sy, sz = (s / 2 for s in size)
    verts = [(x, y, z) for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.shade_smooth()
    mesh.materials.append(material)
    obj = link(bpy.data.objects.new(name, mesh))
    bevel = obj.modifiers.new("bevel", "BEVEL")
    bevel.width, bevel.segments, bevel.limit_method = radius, 6, "ANGLE"
    bevel.harden_normals = True
    return obj


def build_subject(kind: str) -> list:
    """Fictional products standing on z = 0, centred on the Z axis."""
    if kind == "none":
        return []
    if kind == "cylinder":
        mirror = principled("mirror", Base_Color=(0.9, 0.9, 0.9, 1), Metallic=1.0, Roughness=0.0)
        return [_lathe("cylinder", [(0.04, 0.0), (0.04, 0.2)], mirror, segments=512)]
    if kind == "bottle":
        glass = principled("black_glass", Base_Color=(0.006, 0.006, 0.008, 1), Roughness=0.035, IOR=1.5)
        body = [(0.0, 0.0), (0.032, 0.0)] + _arc(0.032, 0.008, 0.008, -90, 0) + _arc(0.028, 0.125, 0.012, 0, 90) \
            + [(0.014, 0.137), (0.014, 0.146)]
        collar = [(0.0155, 0.146), (0.0165, 0.147), (0.0165, 0.156), (0.0155, 0.157)]
        cap = [(0.019, 0.157)] + _arc(0.017, 0.190, 0.003, 0, 90, 6) + [(0.0, 0.193)]
        return [_lathe("body", body, glass),
                _lathe("collar", [(0.014, 0.146)] + collar + [(0.014, 0.157)], brushed_metal("collar")),
                _lathe("cap", [(0.0, 0.157)] + cap, principled(
                    "cap", Base_Color=(0.83, 0.69, 0.47, 1), Metallic=1.0, Roughness=0.16))]
    if kind == "device":
        shell = principled("shell", Base_Color=(0.02, 0.02, 0.022, 1), Roughness=0.28, IOR=1.5,
                           Coat_Weight=1.0, Coat_Roughness=0.03, Coat_IOR=1.5)
        body = _rounded_box("body", (0.082, 0.014, 0.16), 0.006, shell)
        body.location = (0, 0, 0.108)
        glass = principled("display_glass", Base_Color=(0, 0, 0, 1), Roughness=0.015, IOR=1.5)
        parts = [body]
        screen = _rounded_box("screen", (0.072, 0.001, 0.146), 0.0004, glass)
        screen.location = (0, -0.0072, 0.108)
        parts.append(screen)
        # Original abstract interface: emissive bars just proud of the glass.
        for index, (x, z, w, h, level) in enumerate((
                (-0.008, 0.160, 0.044, 0.006, 0.7), (-0.016, 0.149, 0.028, 0.003, 0.22),
                (0.0, 0.118, 0.060, 0.038, 0.10), (-0.018, 0.085, 0.024, 0.003, 0.5),
                (0.0, 0.074, 0.060, 0.003, 0.16), (0.0, 0.066, 0.060, 0.003, 0.16),
                (0.0, 0.048, 0.060, 0.010, 0.55))):
            ink = principled(f"ui{index}", Base_Color=(0, 0, 0, 1), Roughness=0.015, IOR=1.5,
                             Emission_Color=(0.55, 0.75, 1.0, 1), Emission_Strength=level)
            bar = _rounded_box(f"ui{index}", (w, 0.0002, h), 0.00008, ink)
            bar.location = (x, -0.0078, z)
            parts.append(bar)
        plinth = _lathe("plinth", [(0.0, 0.0)] + _arc(0.066, 0.004, 0.004, -90, 0, 4)
                        + _arc(0.066, 0.024, 0.004, 0, 90, 4) + [(0.0, 0.028)],
                        brushed_metal("plinth", roughness=0.3, anisotropy=0.9))
        parts.append(plinth)
        return parts
    raise ValueError(f"unknown subject {kind!r}")


def add_floor(kind: str):
    """Black gloss acrylic. 'fade' roughens and dims the reflection away from the product."""
    if kind == "none":
        return None
    mat = principled("floor", Base_Color=(0.004, 0.004, 0.005, 1), Roughness=0.04, IOR=1.5)
    if kind == "fade":
        tree = mat.node_tree
        shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
        new, wire = tree.nodes.new, tree.links.new
        coords = new("ShaderNodeTexCoord")
        length = new("ShaderNodeVectorMath")
        length.operation = "LENGTH"
        wire(coords.outputs["Object"], length.inputs[0])
        path = new("ShaderNodeLightPath")
        for socket, near, far in (("Roughness", 0.04, 0.45), ("Specular IOR Level", 0.5, 0.0)):
            ramp = new("ShaderNodeMapRange")
            ramp.interpolation_type = "SMOOTHSTEP"
            ramp.inputs["From Min"].default_value = 0.06
            ramp.inputs["From Max"].default_value = 0.30
            ramp.inputs["To Min"].default_value = near
            ramp.inputs["To Max"].default_value = far
            wire(length.outputs["Value"], ramp.inputs["Value"])
            # Only the camera sees the fade; the product still mirrors an ordinary gloss floor.
            seen = new("ShaderNodeMix")
            seen.data_type = "FLOAT"
            seen.inputs["A"].default_value = near
            wire(path.outputs["Is Camera Ray"], seen.inputs["Factor"])
            wire(ramp.outputs["Result"], seen.inputs["B"])
            wire(seen.outputs["Result"], shader.inputs[socket])
    mesh = bpy.data.meshes.new("floor")
    mesh.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)])
    mesh.materials.append(mat)
    return link(bpy.data.objects.new("floor", mesh))


def render(path: str | Path, transparent: bool = False) -> None:
    scene = bpy.context.scene
    path = Path(path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    scene.render.film_transparent = transparent
    settings = scene.render.image_settings
    settings.file_format = "PNG"
    settings.color_mode = "RGBA" if transparent else "RGB"
    settings.color_depth = "8"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
