#!/usr/bin/env python3
"""Read-only verification of the saved Blender fixture; run with Blender Python.

Usage: blender --background --python /absolute/path/to/verify_blender.py

The script opens Butterfly-V3-Bench.blend beside itself, changes only in-memory
frame/property values, and writes blender-validation.json. It never saves the
blend file. Geometry comparisons use original meshes, not display modifiers.
"""

from collections import Counter, defaultdict
from pathlib import Path
import hashlib
import json
import math
import sys
import traceback

import bpy
from mathutils import Vector
from mathutils.kdtree import KDTree


HERE = Path(__file__).resolve().parent
BLEND = HERE / "Butterfly-V3-Bench.blend"
REPORT = HERE / "blender-validation.json"
CAD = HERE.parent / "cad"
sys.path.insert(0, str(CAD))
from mesh_check import stl_faces  # Independent original STL reader, stdlib only.

PART_IDS = ("base", "riser", "plate", "clamp_bar")
TOL_M = 0.0000002  # 0.0002 mm: accommodates Blender's float mesh storage.
EXPECTED_SIZE_MM = {
    "base": [120, 100, 8],
    "riser": [76, 36, 110],
    "plate": [68, 80, 6],
    "clamp_bar": [42, 8, 4],
}
results = []


def check(label, condition, details=None):
    item = {"check": label, "passed": bool(condition)}
    if details is not None:
        item["details"] = details
    results.append(item)
    if not condition:
        raise AssertionError(label + ": " + str(details))


def close(a, b, tolerance=TOL_M):
    return abs(a - b) <= tolerance


def mm(point):
    return [round(float(value) * 1000, 6) for value in point]


def bounds(points):
    points = list(points)
    return ([min(p[axis] for p in points) for axis in range(3)],
            [max(p[axis] for p in points) for axis in range(3)])


def get_parts(scene):
    objects = [obj for obj in scene.objects if obj.get("is_print_part") is True
               or obj.get("is_print_part") == 1]
    check(scene.name + ": exactly four printable objects", len(objects) == 4,
          [obj.name for obj in objects])
    part_ids = [obj.get("part_id") for obj in objects]
    check(scene.name + ": distinct expected part IDs",
          Counter(part_ids) == Counter(PART_IDS), part_ids)
    return {obj["part_id"]: obj for obj in objects}


def triangles(mesh):
    mesh.calc_loop_triangles()
    return [tuple(face.vertices) for face in mesh.loop_triangles]


def verify_mesh(obj, part_id, scene_name):
    label = scene_name + "/" + part_id
    check(label + ": editable local mesh", obj.type == "MESH"
          and obj.data is not None and obj.library is None
          and obj.data.library is None)
    mesh = obj.data
    vertices = [vertex.co.copy() for vertex in mesh.vertices]
    check(label + ": finite nonempty mesh", bool(vertices)
          and all(math.isfinite(value) for point in vertices for value in point))
    actual_bounds = bounds(vertices)
    expected_size = EXPECTED_SIZE_MM[part_id]
    actual_size = [b-a for a, b in zip(*actual_bounds)]
    check(label + ": local dimensions match source millimetres",
          all(close(a, b / 1000) for a, b in zip(actual_size, expected_size)),
          {"actual_size_mm": mm(actual_size), "expected_size_mm": expected_size})

    source_faces = stl_faces(CAD / (part_id + ".stl"))
    source_vertices = list(dict.fromkeys(tuple(float(c)/1000 for c in point)
                                        for face in source_faces for point in face))
    source_bounds = bounds(source_vertices)
    check(label + ": original local origin retained",
          all(close(a, b) for side_a, side_b in zip(actual_bounds, source_bounds)
              for a, b in zip(side_a, side_b)),
          {"actual_bounds_mm": [mm(side) for side in actual_bounds],
           "source_bounds_mm": [mm(side) for side in source_bounds]})
    check(label + ": original vertex count",
          len(vertices) == len(source_vertices),
          {"blend": len(vertices), "stl_unique": len(source_vertices)})

    tree = KDTree(len(vertices))
    for index, point in enumerate(vertices):
        tree.insert(point, index)
    tree.balance()
    source_to_mesh = {}
    max_error = 0.0
    for point in source_vertices:
        _, index, distance = tree.find(Vector(point))
        max_error = max(max_error, distance)
        source_to_mesh[point] = index
    check(label + ": all original vertices preserved",
          max_error <= TOL_M and len(set(source_to_mesh.values())) == len(vertices),
          {"maximum_error_mm": max_error * 1000, "tolerance_mm": TOL_M * 1000})
    faces = triangles(mesh)
    source_face_indices = [tuple(source_to_mesh[tuple(float(c)/1000 for c in point)]
                                 for point in face) for face in source_faces]
    check(label + ": original triangles preserved",
          Counter(tuple(sorted(face)) for face in faces)
          == Counter(tuple(sorted(face)) for face in source_face_indices),
          {"blend_triangles": len(faces), "stl_triangles": len(source_faces)})

    edges = defaultdict(list)
    volume = 0.0
    for index, (a, b, c) in enumerate(faces):
        va, vb, vc = vertices[a], vertices[b], vertices[c]
        cross = (vb - va).cross(vc - va)
        check_label = label + ": nondegenerate triangles"
        if cross.length_squared <= 1e-24:
            check(check_label, False, {"triangle": index})
        volume += va.dot(vb.cross(vc)) / 6
        for u, v in ((a, b), (b, c), (c, a)):
            edges[tuple(sorted((u, v)))].append((index, 1 if u < v else -1))
    check(label + ": nondegenerate triangles", True)
    check(label + ": closed two-face edges",
          all(len(owners) == 2 for owners in edges.values()))
    check(label + ": consistently oriented faces",
          all(sum(sign for _, sign in owners) == 0 for owners in edges.values()))
    adjacency = [set() for _ in faces]
    for owners in edges.values():
        a, b = owners[0][0], owners[1][0]
        adjacency[a].add(b)
        adjacency[b].add(a)
    visited, pending = {0}, [0]
    while pending:
        for neighbor in adjacency[pending.pop()] - visited:
            visited.add(neighbor)
            pending.append(neighbor)
    check(label + ": one connected shell", len(visited) == len(faces))
    check(label + ": positive finite signed volume", math.isfinite(volume) and volume > 0,
          {"volume_mm3": volume * 1e9})
    check(label + ": object scale is identity",
          all(close(value, 1) for value in obj.scale), list(obj.scale))


def expected_assembly_bounds(height_mm=40, explode=0):
    return {
        "base": [[-60, 0, 0], [60, 100, 8]],
        "riser": [[-38, 60, 8], [38, 96, 118]],
        "plate": [[-34, 54 - 18 * explode, height_mm],
                  [34, 60 - 18 * explode, height_mm + 80]],
        "clamp_bar": [[-21, 42 - 36 * explode, height_mm + 36],
                      [21, 46 - 36 * explode, height_mm + 44]],
    }


def activate(scene):
    bpy.context.window.scene = scene
    scene.view_layers[0].update()


def frame(scene, frame_number):
    scene.frame_set(frame_number)
    scene.view_layers[0].update()
    return bpy.context.evaluated_depsgraph_get()


def verify_world(scene, parts, height_mm, explode, label):
    graph = bpy.context.evaluated_depsgraph_get()
    expected = expected_assembly_bounds(height_mm, explode)
    for part_id, obj in parts.items():
        # Apply the evaluated transform to the ORIGINAL mesh, excluding bevels.
        matrix = obj.evaluated_get(graph).matrix_world
        actual = bounds(matrix @ vertex.co for vertex in obj.data.vertices)
        check(label + "/" + part_id + ": world bounds",
              all(close(a, b/1000) for side_a, side_b in zip(actual, expected[part_id])
                  for a, b in zip(side_a, side_b)),
              {"actual_bounds_mm": [mm(side) for side in actual],
               "expected_bounds_mm": expected[part_id]})


def run():
    check("saved blend exists", BLEND.is_file(), str(BLEND))
    before_hash = hashlib.sha256(BLEND.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    check("expected scene names", all(name in bpy.data.scenes
          for name in ("01_Assembly", "02_Parts")), list(bpy.data.scenes.keys()))
    assembly = bpy.data.scenes["01_Assembly"]
    flat = bpy.data.scenes["02_Parts"]
    for scene in (assembly, flat):
        units = scene.unit_settings
        check(scene.name + ": metric millimetre display in metre coordinates",
              units.system == "METRIC" and close(units.scale_length, 1)
              and units.length_unit == "MILLIMETERS",
              {"system": units.system, "scale_length": units.scale_length,
               "length_unit": units.length_unit})
        for part_id, obj in get_parts(scene).items():
            verify_mesh(obj, part_id, scene.name)

    parts = get_parts(assembly)
    check("assembly controller exists", "CTRL_Assembly" in assembly.objects)
    ctrl = assembly.objects["CTRL_Assembly"]
    check("controller is an Empty", ctrl.type == "EMPTY")
    check("default plate height is 40 mm", close(ctrl.get("plate_height_mm", -1), 40))
    activate(assembly)
    for number, explode in ((1, 0), (60, 1), (120, 0)):
        frame(assembly, number)
        check("frame %s: explode property" % number,
              close(ctrl.get("explode", -1), explode), ctrl.get("explode"))
        verify_world(assembly, parts, 40, explode, "frame %s" % number)
    for height in (26, 54):
        ctrl["plate_height_mm"] = height
        ctrl.update_tag()
        frame(assembly, 2)
        frame(assembly, 1)
        verify_world(assembly, parts, height, 0, "plate height %s mm" % height)
    ctrl["plate_height_mm"] = 40
    ctrl.update_tag()
    frame(assembly, 2)
    frame(assembly, 1)
    verify_world(assembly, parts, 40, 0, "reset to default")

    # Flat-parts scene must retain unrotated source geometry with their bottom at Z=0.
    activate(flat)
    frame(flat, 1)
    for part_id, obj in get_parts(flat).items():
        matrix = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world
        actual = bounds(matrix @ vertex.co for vertex in obj.data.vertices)
        check("flat/" + part_id + ": rests on Z=0", close(actual[0][2], 0),
              {"minimum_z_mm": actual[0][2] * 1000})
        actual_size = [b-a for a, b in zip(*actual)]
        check("flat/" + part_id + ": printing orientation dimensions",
              all(close(a, b/1000) for a, b in zip(actual_size, EXPECTED_SIZE_MM[part_id])),
              {"world_size_mm": mm(actual_size)})

    check("blend file was not saved or changed",
          hashlib.sha256(BLEND.read_bytes()).hexdigest() == before_hash)
    return before_hash


failure = None
blend_hash = None
try:
    blend_hash = run()
except Exception as error:
    failure = {"type": type(error).__name__, "message": str(error),
               "traceback": traceback.format_exc()}
report = {
    "status": "PASS_BLENDER_FILE_ONLY" if failure is None else "FAIL",
    "file": str(BLEND),
    "blend_sha256": blend_hash,
    "blender_version": bpy.app.version_string,
    "check_count": len(results),
    "checks": results,
    "failure": failure,
    "scope": "Saved native Blender meshes, units, transforms, animation and adjustable height only",
    "render_visual_inspection": "Reported separately by the model author; not assessed by this script",
    "actual_printing_verified": False,
    "hardware_fit_verified": False,
    "load_or_flight_verified": False,
}
REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"status": report["status"], "check_count": len(results),
                  "report": str(REPORT), "failure": failure}, ensure_ascii=False))
if failure is not None:
    raise SystemExit(1)
