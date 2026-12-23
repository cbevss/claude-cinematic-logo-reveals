"""Import a logo SVG into Blender, extrude it and sweep a strip light across its face.

    blender -b -t 4 --python-exit-code 1 --python blender_logo_reveal.py -- \
        --svg logo.svg --out out/sweep.png --frame 24

    ... -- --svg logo.svg --out out/frames --animation --frames 48 --resolution 640x360

The face of the logo is an emission shader at the exact brand colour plus a weak glossy layer,
and the view transform is Standard, so the held frame (light off) reproduces the hex values.
The highlight is the reflection of one rectangular area light, placed so that it crosses the
artwork from fully outside to fully outside. Geometry functions have no bpy dependency.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import svgpath  # noqa: E402

# Blender's SVG importer maps one CSS pixel to 1/90 inch (import_svg.py in io_curve_svg).
METRES_PER_SVG_UNIT = 0.0254 / 90.0


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear(colour: str) -> tuple:
    text = colour.lstrip("#")
    if len(text) != 6:
        raise ValueError(f"expected #rrggbb, got {colour!r}")
    return tuple(srgb_to_linear(int(text[i:i + 2], 16) / 255) for i in (0, 2, 4))


def camera_distance(logo_width: float, frame_fill: float, lens: float = 100.0, sensor: float = 36.0) -> float:
    """Distance at which the logo covers `frame_fill` of the frame width (horizontal sensor fit)."""
    if not 0 < frame_fill <= 1:
        raise ValueError("frame fill must be in (0, 1]")
    return logo_width / frame_fill * lens / sensor


def sweep_geometry(width: float, height: float, camera_height: float, light_height: float,
                   band: float) -> dict:
    """Where the strip light must travel for its mirror image to cross the face.

    With the camera on the axis, the face point x reflects the camera ray to x * (1 + Dl/Dc) on a
    plane Dl above the face. A band of width `band` on the face therefore needs a light
    band * (Dc + Dl) / Dc wide, travelling between +/- (width/2 + band) * (1 + Dl/Dc).
    """
    if min(width, height, camera_height, light_height, band) <= 0:
        raise ValueError("all sweep dimensions must be positive")
    scale = 1.0 + light_height / camera_height
    travel = (width / 2 + band) * scale
    return {"scale": scale, "start": -travel, "end": travel,
            "light_width": band * scale, "light_height": height * scale * 1.6}


def area_light_power(radiance: float, width: float, height: float) -> float:
    """Watts for a one-sided Lambertian area light of the given radiance: P = L * pi * A."""
    return radiance * math.pi * width * height


def parse_resolution(text: str) -> tuple:
    w, _, h = text.lower().partition("x")
    if not (w.isdigit() and h.isdigit() and int(w) > 0 and int(h) > 0):
        raise argparse.ArgumentTypeError("resolution must look like 960x540")
    return int(w), int(h)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="blender_logo_reveal.py", description=__doc__.split("\n")[0])
    p.add_argument("--svg", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True, help="PNG for a still, folder for --animation")
    p.add_argument("--width", type=float, default=4.0, help="logo width in scene metres")
    p.add_argument("--depth", type=float, default=0.02, help="total thickness as a fraction of logo width")
    p.add_argument("--bevel", type=float, default=0.0025, help="bevel radius as a fraction of logo width")
    p.add_argument("--fill", type=float, default=0.62, help="share of frame width covered by the logo")
    p.add_argument("--background", default="#101418")
    p.add_argument("--frames", type=int, default=48)
    p.add_argument("--frame", type=int, default=None, help="still frame to render (default middle)")
    p.add_argument("--sweep-start", type=int, default=4)
    p.add_argument("--sweep-end", type=int, default=None, help="default: 8 frames before the end")
    p.add_argument("--band", type=float, default=0.14, help="highlight width as a fraction of logo width")
    p.add_argument("--roughness", type=float, default=0.22)
    p.add_argument("--radiance", type=float, default=5.0)
    p.add_argument("--gloss", type=float, default=0.12, help="strength of the glossy layer")
    p.add_argument("--resolution", type=parse_resolution, default=(960, 540))
    p.add_argument("--samples", type=int, default=48)
    p.add_argument("--animation", action="store_true")
    p.add_argument("--save", type=Path, help="also save the .blend")
    p.add_argument("--report", type=Path, help="write import measurements as JSON")
    return p


def material(bpy, name, colour, emission_scale, gloss, roughness):
    mat = bpy.data.materials.new(name)
    if bpy.app.version < (5, 0, 0):
        mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    add = tree.nodes.new("ShaderNodeAddShader")
    emit = tree.nodes.new("ShaderNodeEmission")
    glossy = tree.nodes.new("ShaderNodeBsdfAnisotropic")  # the Glossy BSDF node
    emit.inputs["Color"].default_value = (*(c * emission_scale for c in colour), 1.0)
    emit.inputs["Strength"].default_value = 1.0
    glossy.inputs["Color"].default_value = (gloss, gloss, gloss, 1.0)
    glossy.inputs["Roughness"].default_value = roughness
    tree.links.new(emit.outputs["Emission"], add.inputs[0])
    tree.links.new(glossy.outputs["BSDF"], add.inputs[1])
    tree.links.new(add.outputs["Shader"], out.inputs["Surface"])
    return mat


def background_world(bpy, scene, colour):
    """Camera rays see the brand background; reflections see black, so the face colour stays exact."""
    world = bpy.data.worlds.new("backdrop")
    if bpy.app.version < (5, 0, 0):
        world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputWorld")
    back = tree.nodes.new("ShaderNodeBackground")
    path = tree.nodes.new("ShaderNodeLightPath")
    back.inputs["Color"].default_value = (*colour, 1.0)
    tree.links.new(path.outputs["Is Camera Ray"], back.inputs["Strength"])
    tree.links.new(back.outputs["Background"], out.inputs["Surface"])
    scene.world = world


def bounds(objects):
    from mathutils import Vector
    points = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    return [(min(p[i] for p in points), max(p[i] for p in points)) for i in range(3)]


def import_logo(bpy, args, doc):
    """Import the normalised SVG and return (mesh objects, report)."""
    from mathutils import Matrix, Vector

    with tempfile.TemporaryDirectory() as folder:
        clean = Path(folder) / "logo.svg"
        clean.write_text(svgpath.normalised_svg(doc, 4), encoding="utf-8")
        before = set(bpy.data.objects)
        bpy.ops.import_curve.svg(filepath=str(clean))
        curves = [o for o in bpy.data.objects if o not in before]
    if len(curves) != len(doc.elements):
        raise RuntimeError(f"importer returned {len(curves)} objects for {len(doc.elements)} elements")
    # Object names follow the path ids, which gives a stable document order.
    by_name = {o.name: o for o in curves}
    curves = [by_name[e.id] for e in doc.elements]
    art = svgpath.union([e.bbox() for e in doc.elements])
    factor = args.width / ((art[2] - art[0]) * METRES_PER_SVG_UNIT)
    extent = bounds(curves)
    centre = Vector(((extent[0][0] + extent[0][1]) / 2, (extent[1][0] + extent[1][1]) / 2, 0))
    move = Matrix.Scale(factor, 4) @ Matrix.Translation(-centre)
    bevel = args.bevel * args.width
    half_depth = max(args.depth * args.width / 2 - bevel, 0.0)
    unit = args.width / (art[2] - art[0])  # metres per SVG user unit
    meshes, report = [], {"elements": [], "importer_scale": factor,
                          "bevel_svg_units": bevel * (art[2] - art[0]) / args.width}
    for order, (obj, element) in enumerate(zip(curves, doc.elements)):
        curve = obj.data
        if element.fill == "none":
            raise RuntimeError(f"{element.id} is stroke-only; expand strokes to outlines before extruding")
        curve.dimensions, curve.fill_mode = "2D", "BOTH"
        # Set in import units and scale the finished mesh: Curve.transform() on the importer's
        # "vector" handles recomputes them point by point and distorts the outline.
        curve.extrude = half_depth / factor
        curve.bevel_resolution = 2
        area = abs(sum(p.signed_area() for p in element.subpaths))
        rim = bevel / unit * sum(p.length() for p in element.subpaths)
        # A negative offset can cross itself at sharp corners and the cap then fails to fill, without
        # any error. Measure the cap; try coarser curves, and drop the bevel as the last resort.
        for resolution, radius in ((24, bevel), (12, bevel), (6, bevel), (24, 0.0)):
            curve.resolution_u = resolution
            curve.bevel_depth = radius / factor
            curve.offset = -radius / factor  # bevel grows the outline by its depth; pull it back
            bpy.context.view_layer.update()
            graph = bpy.context.evaluated_depsgraph_get()
            mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph))
            mesh.transform(move)
            top = max(v.co.z for v in mesh.vertices)
            caps = [f for f in mesh.polygons
                    if f.normal.z > 0.999 and abs(f.center.z - top) < 1e-5 * args.width]
            cap_area = sum(f.area for f in caps) / unit ** 2
            expected = area - (rim if radius else 0.0)
            if abs(cap_area - expected) <= 0.08 * area:
                break
            bpy.data.meshes.remove(mesh)
        else:
            raise RuntimeError(f"{element.id}: the face does not fill; simplify or unite its contours")
        if not radius:
            print(f"warning: {element.id}: bevel dropped, it could not be applied without losing the face")
        solid = bpy.data.objects.new(element.id, mesh)
        solid.location.z = order * 1e-5 * args.width  # separate coplanar overlaps
        bpy.context.scene.collection.objects.link(solid)
        bpy.data.objects.remove(obj)
        colour = hex_to_linear(element.fill if svgpath.is_plain_colour(element.fill) else "#808080")
        mesh.materials.clear()
        mesh.materials.append(material(bpy, element.id + "_face", colour, 1.0, args.gloss, args.roughness))
        mesh.materials.append(material(bpy, element.id + "_side", colour, 0.35, args.gloss, args.roughness))
        front = {f.index for f in caps}
        for polygon in mesh.polygons:
            polygon.material_index = 0 if polygon.index in front else 1
        report["elements"].append({"id": element.id, "vertices": len(mesh.vertices),
                                   "front_area_svg_units": round(cap_area, 2),
                                   "bevelled": bool(radius), "curve_resolution": resolution,
                                   "size_svg_units": [round((max(v.co[i] for v in mesh.vertices)
                                                             - min(v.co[i] for v in mesh.vertices)) / unit, 2)
                                                      for i in (0, 1)]})
        meshes.append(solid)
    bpy.context.view_layer.update()
    extent = bounds(meshes)
    report["size_m"] = [round(hi - lo, 5) for lo, hi in extent]
    report["art_size_svg_units"] = [round(art[2] - art[0], 3), round(art[3] - art[1], 3)]
    return meshes, report


def build_scene(bpy, args, doc):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    meshes, report = import_logo(bpy, args, doc)
    width, height = report["size_m"][0], report["size_m"][1]
    distance = camera_distance(args.width, args.fill)
    camera_data = bpy.data.cameras.new("camera")
    camera_data.lens, camera_data.sensor_width, camera_data.sensor_fit = 100.0, 36.0, "HORIZONTAL"
    camera = bpy.data.objects.new("camera", camera_data)
    camera.location = (0, 0, distance)
    scene.collection.objects.link(camera)
    scene.camera = camera
    light_height = args.width * 0.9
    face = args.depth * args.width / 2
    geo = sweep_geometry(width, height, distance - face, light_height - face, args.band * args.width)
    lamp = bpy.data.lights.new("strip", "AREA")
    lamp.shape, lamp.size, lamp.size_y = "RECTANGLE", geo["light_width"], geo["light_height"]
    lamp.energy = area_light_power(args.radiance, geo["light_width"], geo["light_height"])
    strip = bpy.data.objects.new("strip", lamp)
    strip.location = (geo["start"], 0, light_height)
    scene.collection.objects.link(strip)

    scene.frame_start, scene.frame_end = 1, args.frames
    start = args.sweep_start
    end = args.sweep_end if args.sweep_end is not None else args.frames - 8
    if not 1 <= start < end <= args.frames:
        raise ValueError("need 1 <= sweep start < sweep end <= frames")
    for frame, x in ((start, geo["start"]), (end, geo["end"])):
        strip.location.x = x
        strip.keyframe_insert("location", index=0, frame=frame)
    # Power is zero outside the sweep, so the hold is exactly flat brand colour.
    power = lamp.energy
    for frame, value in ((start - 1, 0.0), (start, power), (end, power), (end + 1, 0.0)):
        lamp.energy = value
        lamp.keyframe_insert("energy", frame=frame)

    background_world(bpy, scene, hex_to_linear(args.background))
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.seed = 1
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = args.resolution
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.dither_intensity = 0.0
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure, scene.view_settings.gamma = 0.0, 1.0
    report.update({"camera_distance": round(distance, 4), "sweep": {k: round(v, 4) for k, v in geo.items()},
                   "sweep_frames": [start, end]})
    return scene, report


def main(argv) -> int:
    args = build_parser().parse_args(argv)
    try:
        import bpy
    except ImportError:
        print("error: run this inside Blender: blender -b --python blender_logo_reveal.py -- ...",
              file=sys.stderr)
        return 2
    try:
        doc = svgpath.load_svg(args.svg)
    except (OSError, ValueError, ET.ParseError) as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    for issue in doc.issues:
        print(f"preflight {issue['level']}: {issue['code']}: {issue['message']}")
    if any(i["level"] == "error" for i in doc.issues):
        return 2
    scene, report = build_scene(bpy, args, doc)
    out = args.out.resolve()
    if args.animation:
        out.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(out / "frame_")
        bpy.ops.render.render(animation=True)
    else:
        out.parent.mkdir(parents=True, exist_ok=True)
        scene.frame_set(args.frame if args.frame is not None else args.frames // 2)
        scene.render.filepath = str(out)
        bpy.ops.render.render(write_still=True)
    if args.save:
        args.save.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.save.resolve()))
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("rendered", args.out)
    return 0


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    code = main(arguments)
    if code:
        sys.exit(code)
