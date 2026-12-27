# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.
"""Draw web/shirt.webp, the shirt that the website dyes in the colours of each team.

Two panels of cloth are cut, sewn around a body and left to fall, which gives the folds. A few
pictures then keep apart what the website needs: how much light each spot gets, where it shines,
and which parts have the second colour.

The picture only has to be made again to change the cut or the light. It takes a few minutes:

    pip install bpy pillow numpy
    python tools/shirt.py
"""

from __future__ import annotations

import math
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy

# isort: split
import bmesh  # these two only exist once Blender is loaded
import numpy as np
from mathutils import Vector, geometry
from PIL import Image, ImageFilter

TARGET = Path(__file__).resolve().parent.parent / "web" / "shirt.webp"
WIDTH, HEIGHT = 236, 400  # of a layer, in pixels

# Lengths are in metres.
STEP = 0.011  # between two points of the cloth
HEM, ARMPIT, SHOULDER = -0.10, 0.365, 0.655
HALF_WIDTH = 0.283
BINDING = 0.017  # the band around the neck and the arms
SIDE = 0.055  # the stripe on each flank
FRAMES = 70

# The body, from the hips to the neck: height, half width, half depth, how far back.
BODY = [
    (-0.30, 0.182, 0.120, 0.0),
    (-0.10, 0.200, 0.128, 0.0),
    (0.00, 0.196, 0.124, 0.0),
    (0.12, 0.176, 0.112, 0.0),
    (0.22, 0.176, 0.112, -0.004),
    (0.34, 0.196, 0.126, -0.010),
    (0.44, 0.207, 0.128, -0.010),
    (0.51, 0.209, 0.116, -0.002),
    (0.555, 0.198, 0.098, 0.006),
    (0.585, 0.171, 0.080, 0.012),
    (0.610, 0.121, 0.066, 0.016),
    (0.632, 0.084, 0.060, 0.016),
    (0.665, 0.068, 0.057, 0.012),
    (0.74, 0.064, 0.056, 0.004),
]


def make_body(around: int = 64) -> bpy.types.Object:
    shape = bmesh.new()
    rings = []
    for height, width, depth, back in BODY:
        ring = []
        for index in range(around):
            angle = 2 * math.pi * index / around
            x, y = math.cos(angle), math.sin(angle)
            # A chest is not quite an ellipse, there is something of a rectangle in it.
            square = (abs(x) ** 2.4 + abs(y) ** 2.4) ** (-1 / 2.4)
            ring.append(shape.verts.new((width * square * x, back + depth * square * y, height)))
        rings.append(ring)
    for low, high in pairwise(rings):
        for index in range(around):
            after = (index + 1) % around
            shape.faces.new((low[index], low[after], high[after], high[index]))
    body = add("body", shape)
    body.modifiers.new("collision", "COLLISION")
    body.collision.thickness_outer = 0.006
    body.collision.cloth_friction = 6
    # A small turn on the way down gives the cloth some life.
    for frame, degrees in ((1, 0), (0.45 * FRAMES, 0), (0.7 * FRAMES, 8), (FRAMES, 2.8)):
        body.rotation_euler.z = math.radians(degrees)
        body.keyframe_insert("rotation_euler", index=2, frame=round(frame))
    return body


# The pattern. Only the right half is drawn, since the left one mirrors it.


def bezier(*points, count: int = 40) -> list[tuple[float, float]]:
    t = np.linspace(0, 1, count + 1)[:, None]
    weights = np.hstack([(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t**3])
    return [tuple(point) for point in weights @ np.array(points)]


def spaced(line: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """The same line with a point every STEP, so that both panels can be sewn together."""
    lengths = np.cumsum([0, *(math.dist(a, b) for a, b in pairwise(line))])
    wanted = np.linspace(0, lengths[-1], max(1, round(lengths[-1] / STEP)) + 1)
    axes = [np.interp(wanted, lengths, [point[axis] for point in line]) for axis in (0, 1)]
    return [(float(x), float(z)) for x, z in zip(*axes, strict=True)]


def pattern(front: bool) -> dict[str, list[tuple[float, float]]]:
    neck = 0.508 if front else 0.606
    arm, collar = (0.176, SHOULDER - 0.026), (0.088, SHOULDER)
    lines = {
        "hem": [(0, HEM - 0.014), (0.14, HEM - 0.008), (HALF_WIDTH + 0.012, HEM)],
        "side": [(HALF_WIDTH + 0.012, HEM), (HALF_WIDTH - 0.004, 0.10), (HALF_WIDTH, ARMPIT)],
        "arm": bezier((HALF_WIDTH, ARMPIT), (0.195, ARMPIT + 0.008), (0.166, 0.48), arm),
        "shoulder": [arm, collar],
        "neck": bezier(collar, (0.082, neck + 0.045), (0.050, neck), (0, neck)),
    }
    return {name: spaced(line) for name, line in lines.items()}


def distance(point, line) -> float:
    def to_segment(a, b) -> float:
        along = (b[0] - a[0], b[1] - a[1])
        length = along[0] ** 2 + along[1] ** 2
        part = ((point[0] - a[0]) * along[0] + (point[1] - a[1]) * along[1]) / length
        part = min(1, max(0, part))
        return math.hypot(point[0] - a[0] - part * along[0], point[1] - a[1] - part * along[1])

    return min(to_segment(a, b) for a, b in pairwise(line))


def is_inside(point, outline) -> bool:
    x, z = point
    crossings = 0
    for (x1, z1), (x2, z2) in pairwise(outline):
        if (z1 > z) != (z2 > z) and x < (x2 - x1) * (z - z1) / (z2 - z1) + x1:
            crossings += 1
    return crossings % 2 == 1


def make_shirt() -> bpy.types.Object:
    cloth = bmesh.new()
    marks = {name: cloth.verts.layers.float.new(name) for name in ("binding", "side", "hem")}
    seams: dict[tuple, list] = {}
    for front in (True, False):
        lines = pattern(front)
        half = [point for line in lines.values() for point in line[:-1]] + [lines["neck"][-1]]
        outline = half + [(-x, z) for x, z in reversed(half) if x > 1e-6]
        closed = [*outline, outline[0]]
        points = list(outline)
        row = STEP * math.sqrt(3) / 2
        for line in range(1, int((SHOULDER - HEM) / row) + 2):
            for column in range(-40, 41):
                point = ((column + line % 2 / 2) * STEP, HEM - 0.014 + line * row)
                if is_inside(point, closed) and distance(point, closed) > 0.55 * STEP:
                    points.append(point)
        edges = [(index, (index + 1) % len(outline)) for index in range(len(outline))]
        flat, _, faces, *_ = geometry.delaunay_2d_cdt(
            [Vector(point) for point in points], edges, [list(range(len(outline)))], 1, 1e-6
        )
        verts = [cloth.verts.new((x, -0.165 if front else 0.165, z)) for x, z in flat]
        for vert, (x, z) in zip(verts, flat, strict=True):
            point = (abs(x), z)
            vert[marks["binding"]] = min(distance(point, lines[name]) for name in ("neck", "arm"))
            vert[marks["side"]] = distance(point, lines["side"])
            vert[marks["hem"]] = distance(point, lines["hem"])
        for face in faces:
            cloth.faces.new([verts[index] for index in (face if front else reversed(face))])
        there = {(round(x, 5), round(z, 5)): vert for vert, (x, z) in zip(verts, flat, strict=True)}
        for x, z in lines["side"] + lines["shoulder"]:
            for place in ((round(x, 5), round(z, 5)), (round(-x, 5), round(z, 5))):
                seams.setdefault(place, []).append(there[place])
    for front, back in seams.values():
        if not cloth.edges.get((front, back)):
            cloth.edges.new((front, back))  # an edge without a face is a thread that pulls
    shirt = add("shirt", cloth)

    fabric = shirt.modifiers.new("cloth", "CLOTH")
    settings, collisions = fabric.settings, fabric.collision_settings
    settings.quality = 12
    settings.mass = 0.18
    settings.tension_stiffness = settings.compression_stiffness = 12
    settings.shear_stiffness = 4
    settings.bending_stiffness = 0.35
    settings.use_sewing_springs = True
    settings.sewing_force_max = 12
    collisions.collision_quality = 6
    collisions.distance_min = 0.005
    collisions.use_self_collision = True
    collisions.self_distance_min = 0.003
    fabric.point_cache.frame_end = FRAMES
    return shirt


def drape(shirt: bpy.types.Object) -> bpy.types.Object:
    for frame in range(1, FRAMES + 1):
        bpy.context.scene.frame_set(frame)
    worn = shirt.evaluated_get(bpy.context.evaluated_depsgraph_get())
    cloth = bmesh.new()
    cloth.from_mesh(bpy.data.meshes.new_from_object(worn))
    bpy.data.objects.remove(shirt)
    threads = [edge for edge in cloth.edges if not edge.link_faces]
    for thread in threads:
        middle = (thread.verts[0].co + thread.verts[1].co) / 2
        thread.verts[0].co = thread.verts[1].co = middle
    bmesh.ops.delete(cloth, geom=threads, context="EDGES")
    bmesh.ops.remove_doubles(cloth, verts=cloth.verts, dist=0.0008)
    draped = add("draped", cloth)
    smooth = draped.modifiers.new("smooth", "SMOOTH")
    smooth.factor, smooth.iterations = 0.5, 9
    finer = draped.modifiers.new("finer", "SUBSURF")
    finer.levels = finer.render_levels = 2
    draped.modifiers.new("thickness", "SOLIDIFY").thickness = 0.003
    return draped


def add(name: str, shape: bmesh.types.BMesh) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    shape.to_mesh(mesh)
    shape.free()
    for face in mesh.polygons:
        face.use_smooth = True
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(thing)
    return thing


# The pictures


def set_the_scene() -> None:
    scene = bpy.context.scene
    lights = [
        ((-1.5, -1.25, 1.5), 0.4, 50),  # the window, on the left
        ((1.7, -0.7, 0.5), 0.8, 3.5),
        ((1.0, 1.4, 1.2), 0.5, 16),  # from behind, for the outline
    ]
    for place, size, power in lights:
        light = bpy.data.lights.new("light", "AREA")
        light.size, light.energy = size, power
        look(bpy.data.objects.new("light", light), Vector(place), Vector((0, 0, 0.3)))
    scene.world = bpy.data.worlds.new("world")
    scene.world.use_nodes = True
    angle = math.radians(-18)
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.data.lens = 112
    place = Vector((2.75 * math.sin(angle), -2.75 * math.cos(angle), 0.40))
    look(camera, place, Vector((0, 0, 0.292)))
    scene.camera = camera
    scene.render.engine = "CYCLES"
    scene.render.film_transparent = True
    scene.render.resolution_x, scene.render.resolution_y = 840, 940
    scene.view_settings.view_transform = "Standard"


def look(thing: bpy.types.Object, place: Vector, target: Vector) -> None:
    thing.location = place
    thing.rotation_euler = (target - place).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(thing)


def dress(shirt: bpy.types.Object, picture: str) -> None:
    """Cloth for "light" and "shine", or plain colours for "parts"."""
    material = bpy.data.materials.new(picture)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()

    def node(kind: str, inputs: dict, **settings) -> bpy.types.NodeSocket:
        made = tree.nodes.new(f"ShaderNode{kind}")
        for name, value in settings.items():
            setattr(made, name, value)
        for key, value in inputs.items():
            if isinstance(value, bpy.types.NodeSocket):
                tree.links.new(value, made.inputs[key])
            else:
                made.inputs[key].default_value = value
        return made.outputs[0] if kind != "Attribute" else made.outputs["Fac"]

    def within(mark: str, reach: float, soft: float, high: float) -> bpy.types.NodeSocket:
        far = node("Attribute", {}, attribute_name=mark)
        edge = {"Value": far, "From Min": reach - soft, "From Max": reach + soft}
        return node(
            "MapRange", {**edge, "To Min": high, "To Max": 0}, interpolation_type="SMOOTHSTEP"
        )

    if picture == "parts":
        parts = {"Red": within("binding", BINDING, 1e-4, 1), "Green": within("side", SIDE, 1e-4, 1)}
        surface = node("Emission", {"Color": node("CombineColor", parts)})
    else:
        # The binding is thicker, and the hem is folded.
        relief = [within("binding", BINDING, 0.0015, 0.0022), within("hem", 0.022, 0.0012, 0.0012)]
        height = node("Math", dict(enumerate(relief)), operation="ADD")
        cloth = {"Roughness": 0.52, "Normal": node("Bump", {"Height": height, "Distance": 1})}
        if picture == "light":
            cloth |= {"Base Color": (0.8, 0.8, 0.8, 1), "Specular IOR Level": 0}
        else:
            cloth |= {"Base Color": (0, 0, 0, 1), "Specular IOR Level": 0.45, "Sheen Weight": 0.15}
        surface = node("BsdfPrincipled", cloth)
    tree.links.new(surface, tree.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    shirt.data.materials.clear()
    shirt.data.materials.append(material)


def photograph(shirt: bpy.types.Object, folder: Path) -> dict[str, np.ndarray]:
    scene = bpy.context.scene
    photos = {}
    for picture in ("light", "shine", "parts"):
        dress(shirt, picture)
        cloth = picture != "parts"
        scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
        scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.17 * cloth
        scene.cycles.samples = 160 if cloth else 16
        scene.cycles.use_denoising = cloth
        scene.render.filepath = str(folder / f"{picture}.png")
        bpy.ops.render.render(write_still=True)
        photos[picture] = np.asarray(Image.open(scene.render.filepath)).astype(float)
    return photos


def linear(values: np.ndarray) -> np.ndarray:
    values = values / 255
    return np.where(values <= 0.04045, values / 12.92, ((values + 0.055) / 1.055) ** 2.4)


def spread(layer: np.ndarray, shape: np.ndarray) -> np.ndarray:
    """Carry the light past the outline, or a smaller picture would have a dark edge."""

    def blur(values: np.ndarray, radius: float) -> np.ndarray:
        image = Image.fromarray(np.clip(values, 0, 255).astype("uint8"))
        return np.asarray(image.filter(ImageFilter.GaussianBlur(radius))).astype(float)

    known = shape > 250
    filled, result = known.copy(), np.where(known, layer, 0)
    for radius in (1.5, 3, 6, 12, 24, 48):
        weight = blur(known * 255.0, radius) / 255
        new = ~filled & (weight > 0.04)
        result[new] = blur(layer * known, radius)[new] / weight[new]
        filled |= new
    return np.clip(result, 0, 255)


def lay_out(photos: dict[str, np.ndarray]) -> Image.Image:
    """Five layers side by side, in the order of LAYERS in web/shirts.js."""
    shape = photos["light"][..., 3]
    # The cloth sent back 80% of the light. A little contrast makes the folds easier to see.
    light = 1.06 * (linear(spread(photos["light"][..., 0], shape)) / 0.8) ** 1.25
    shine = linear(spread(photos["shine"][..., 0], shape)) * 2
    layers = [
        255 * np.clip(light / 1.5, 0, 1) ** (1 / 2.2),
        255 * np.clip(shine, 0, 1) ** (1 / 2.2),
        photos["parts"][..., 0],
        photos["parts"][..., 1],
        shape,
    ]
    rows, columns = np.where(shape > 8)
    box = (columns.min() - 6, rows.min() - 6, columns.max() + 7, rows.max() + 7)
    sheet = Image.new("L", (WIDTH * len(layers), HEIGHT))
    for index, layer in enumerate(layers):
        image = Image.fromarray(layer.astype("uint8")).crop(box)
        sheet.paste(image.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS), (index * WIDTH, 0))
    return sheet.convert("RGB")


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.frame_end = FRAMES
    body = make_body()
    shirt = drape(make_shirt())
    body.hide_render = True
    set_the_scene()
    with TemporaryDirectory() as folder:
        sheet = lay_out(photograph(shirt, Path(folder)))
    sheet.save(TARGET, quality=90, method=6)
    print(f"{TARGET.name}: {sheet.width} x {sheet.height}, {TARGET.stat().st_size} bytes")


if __name__ == "__main__":
    main()
