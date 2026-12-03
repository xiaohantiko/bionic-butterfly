"""Independent checks on committed and freshly generated R02 artifacts."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import subprocess
from pathlib import Path

from pypdf import PdfReader

WING_PATH = Path("output/butterfly-v3-flight/first-prototype-r01")
TEMPLATE_PATH = Path("output/pdf/butterfly-r02-four-wing-templates-a3.pdf")
BOOK_PATH = Path("output/pdf/butterfly-r02-four-wing-procurement-and-build.pdf")
MM_TO_PT = 72 / 25.4
EPS = 1e-7


def edges(poly):
    return zip(poly, poly[1:] + poly[:1])


def subtract(a, b):
    return (a[0] - b[0], a[1] - b[1])


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def interpolated(a, b, t):
    return tuple((1 - t) * x + t * y for x, y in zip(a, b))


def projection(p, a, b):
    ab = subtract(b, a)
    return dot(subtract(p, a), ab) / dot(ab, ab)


def point_dist(p, a, b):
    return math.dist(p, interpolated(a, b, max(0, min(1, projection(p, a, b)))))


def crossings(a, b, c, d):
    """Positions along ab where an ab segment crosses cd, including overlap."""
    ab, ac, cd = subtract(b, a), subtract(c, a), subtract(d, c)
    det = cross(ab, cd)
    if abs(det) > EPS:
        t, u = cross(ac, cd) / det, cross(ac, ab) / det
        return [max(0, min(1, t))] if -EPS <= t <= 1 + EPS and -EPS <= u <= 1 + EPS else []
    if abs(cross(ac, ab)) <= EPS:
        lo, hi = sorted(projection(p, a, b) for p in (c, d))
        if lo <= 1 + EPS and hi >= -EPS:
            return [max(0, min(1, t)) for t in (lo, hi)]
    return []


def distance_segments(a, b, c, d):
    return 0 if crossings(a, b, c, d) else min(
        point_dist(a, c, d), point_dist(b, c, d),
        point_dist(c, a, b), point_dist(d, a, b),
    )


def contains(p, poly):
    if any(point_dist(p, a, b) <= EPS for a, b in edges(poly)):
        return True
    x, y = p
    intersections = sum(
        x < a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
        for a, b in edges(poly)
        if min(a[1], b[1]) <= y < max(a[1], b[1])
    )
    return intersections % 2 == 1


def polygon_props(poly):
    """Green's theorem. x is span distance from the hinge, y is aft."""
    doubled_area = sum(cross(a, b) for a, b in edges(poly))
    signed_second_moment = sum(
        cross(a, b) * (a[0] ** 2 + a[0] * b[0] + b[0] ** 2)
        for a, b in edges(poly)
    ) / 12
    return abs(doubled_area) / 2, abs(signed_second_moment)


def rod_check(panel, cut_rows):
    polygon = panel["outline_outboard_aft_mm"]
    perimeter = list(edges(polygon))
    for i, (a, b) in enumerate(perimeter):
        for j in range(i + 2, len(perimeter)):
            if i == 0 and j == len(perimeter) - 1:
                continue
            assert not crossings(a, b, *perimeter[j]), (i, j)
    area, area_inertia = polygon_props(polygon)
    rods = panel["rods_mm"]
    count = len(rods)
    film_kg = area * 1e-6 * 1418 * 12e-6
    film_J = area_inertia * 1e-12 * 1418 * 12e-6
    rods_kg = rods_J = 0.
    for rid, diameter, a, b in rods:
        breaks = sorted([0., 1.] + [t for u, v in perimeter for t in crossings(a, b, u, v)])
        assert all(contains(interpolated(a, b, t), polygon)
                   for t in breaks + [(t + u) / 2 for t, u in zip(breaks, breaks[1:])]), rid
        length = math.dist(a, b)
        mass_kg = (math.pi / 4) * diameter ** 2 * length * 1500 * 1e-9
        mean_x2 = ((a[0] + b[0]) / 2) ** 2 + (a[0] - b[0]) ** 2 / 12
        rods_kg += mass_kg
        rods_J += mass_kg * mean_x2 * 1e-6
        row = cut_rows[rid]
        assert float(row["杆径mm"]) == diameter, rid
        assert float(row["成品mm"]) == round(length, 1), rid
        assert int(row["粗裁mm"]) == math.ceil(length) + 2, rid
        assert int(row["双侧数量"]) == 2, rid
    combined_J = film_J + rods_J
    js_J = panel["film_rods_inertia_kgm2"]
    assert math.isclose(area * 1e-6, panel["single_area_m2"], abs_tol=1e-12)
    assert math.isclose(film_kg * 1000, panel["film_mass_g"], abs_tol=1e-12)
    assert math.isclose(rods_kg * 1000, panel["rods_mass_g"], abs_tol=1e-12)
    assert math.isclose(combined_J, js_J, rel_tol=3e-4)
    components = [{rod[0]} for rod in rods]
    for i, (rid, _, a, b) in enumerate(rods):
        for other, _, c, d in rods[i + 1:]:
            if distance_segments(a, b, c, d) > EPS:
                continue
            first = next(part for part in components if rid in part)
            second = next(part for part in components if other in part)
            if first is not second:
                first.update(second)
                components.remove(second)
    return {"area_cm2": area / 100, "rod_count": count, "film_g": film_kg * 1000,
            "rods_g": rods_kg * 1000, "film_and_rods_g": (film_kg + rods_kg) * 1000,
            "rms_area_radius_m": math.sqrt(area_inertia / area) / 1000,
            "film_and_rods_inertia_kg_m2": combined_J,
            "archive_inertia_relative_difference": abs(combined_J / js_J - 1),
            "rod_centerline_components": [sorted(part) for part in components]}


def verify_template(pages, geometry):
    result = []
    for index, page in enumerate(pages):
        actual = (float(page.mediabox.width) / MM_TO_PT, float(page.mediabox.height) / MM_TO_PT)
        assert math.dist(actual, (420, 297)) < .001
        assert page.cropbox == page.mediabox and page.rotation == 0 and page.user_unit == 1
        outlines, strokes, path = [], [], []
        for args, op in page.get_contents().operations:
            if op == b"cm":
                assert tuple(float(v) for v in args) == (1, 0, 0, 1, 0, 0)
            elif op in (b"m", b"l"):
                point = tuple(float(v) / MM_TO_PT for v in args)
                assert all(0 < v < size for v, size in zip(point, actual))
                if op == b"m":
                    path = [point]
                else:
                    path.append(point)
            elif op == b"h":
                outlines.append(path.copy())
            elif op == b"S" and len(path) == 2:
                strokes.append(path)
        axis_x, sign = ((32, 1), (388, -1))[index]
        assert len(outlines) == 2
        max_coord_error = 0.
        for key, trace in zip(("fore", "hind"), outlines):
            points = geometry["panels"][key]["outline_outboard_aft_mm"]
            assert len(trace) == len(points)
            for got, (x, y) in zip(trace, points):
                max_coord_error = max(max_coord_error, math.dist(got, (axis_x + sign * x, 123 - y)))
        assert max_coord_error < .001
        assert len(strokes) == 16 + 4
        dimension_bars = {axis: [math.dist(a, b) for a, b in strokes
                                 if abs(a[zero] - b[zero]) < EPS and abs(math.dist(a, b) - 50) < .001]
                          for axis, zero in (("x", 1), ("y", 0))}
        assert all(len(v) == 1 for v in dimension_bars.values())
        result.append({"side": ("right", "left")[index], "page_dimensions_mm": actual,
                       "closed_cut_contours": len(outlines), "rod_vector_lines": len(strokes) - 4,
                       "reference_bars_mm": {key: v[0] for key, v in dimension_bars.items()},
                       "peak_contour_coord_error_mm": max_coord_error})
    return result


def scenario_summary(cases):
    participating = [s for s in cases if s["best_with_thrust_and_drive"]]
    best = max(participating, key=lambda s: s["best_with_thrust_and_drive"]["force_z_N"])
    return {"modeled_eligible_scenarios": len(participating),
            "total_scenarios": len(cases),
            "passing_1p2_weight": sum(s["passing_1p2_weight"] for s in cases), "best": best}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("rebuild", type=Path)
    parser.add_argument("refined_json", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    repo, rebuild = args.repo, args.rebuild
    out = args.output_dir
    archive, rerun = repo / WING_PATH, rebuild / WING_PATH
    old = json.loads((archive / "four-wing-r02.json").read_bytes())
    new = json.loads((rerun / "four-wing-r02.json").read_bytes())
    assert old == new
    assert (archive / "four-wing-cuts-r02.csv").read_bytes() == (rerun / "four-wing-cuts-r02.csv").read_bytes()
    cuts = {row["编号"]: row for row in csv.DictReader((rerun / "four-wing-cuts-r02.csv").open(encoding="utf-8-sig"))}
    assert len(cuts) == 16
    details = {k: rod_check(p, cuts) for k, p in new["panels"].items()}
    dimensions = {}
    for side in (-1, 1):
        for panel, value in new["panels"].items():
            dimensions[side, panel] = [(side * (12 + x), y) for x, y in value["outline_outboard_aft_mm"]]
    assert len(dimensions) == 4 and new["panels_total"] == 4
    gaps = [min(distance_segments(a, b, c, d)
                for a, b in edges(dimensions[side, "fore"])
                for c, d in edges(dimensions[side, "hind"])) for side in (-1, 1)]
    span = max(x for p in dimensions.values() for x, y in p) - min(x for p in dimensions.values() for x, y in p)
    assert all(math.isclose(gap, 4., abs_tol=EPS) for gap in gaps) and span == 600
    area_m2 = 2 * sum(item["area_cm2"] for item in details.values()) * 1e-4
    assert math.isclose(area_m2, new["four_panels_total_area_m2"], abs_tol=1e-12)
    exact_J_kg_m2 = sum(item["film_and_rods_inertia_kg_m2"] for item in details.values())
    nominal_side_weight = sum(item["film_and_rods_g"] for item in details.values())
    exact_with_hardware_assumption = exact_J_kg_m2 + (3.2 - nominal_side_weight) * 1e-3 * .035 ** 2
    assert math.isclose(exact_with_hardware_assumption, new["side_inertia_with_remainder_near_root_kgm2"], rel_tol=3e-4)
    template = PdfReader(repo / TEMPLATE_PATH)
    output_template = PdfReader(rebuild / TEMPLATE_PATH)
    combined_book = PdfReader(repo / BOOK_PATH)
    assert len(combined_book.pages) == 9 and len(template.pages) == len(output_template.pages) == 2
    for archived, generated, combined in zip(template.pages, output_template.pages, combined_book.pages[-2:]):
        assert archived.get_contents().get_data() == generated.get_contents().get_data() == combined.get_contents().get_data()
        assert archived.mediabox == generated.mediabox == combined.mediabox
    pdf_geometry = verify_template(template.pages, new)
    model_fine = json.loads(args.refined_json.read_bytes())
    coarse, fine = scenario_summary(new["scenarios"]), scenario_summary(model_fine["scenarios"])
    assert len(new["scenarios"]) == 84 and new["combinations_per_scenario"] == 5625
    assert coarse["passing_1p2_weight"] == fine["passing_1p2_weight"] == 0
    assert new["physical_flight"] == model_fine["physical_flight"] == "UNVERIFIED"
    compare = []
    fields = ["polar", "freq_hz", "single_amplitude_deg", "prescribed_speed_m_s"]
    for b, f in zip(new["scenarios"], model_fine["scenarios"], strict=True):
        assert all(b[k] == f[k] for k in fields)
        z0, z1 = (s["best_with_thrust_and_drive"]["force_z_N"] if s["best_with_thrust_and_drive"] else None
                  for s in (b, f))
        compare.append([*(b[k] for k in fields), z0, z1, z1 - z0 if z0 is not None and z1 is not None else None,
                        b["passing_1p2_weight"], f["passing_1p2_weight"]])
    with (out / "r02-grid-convergence.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow([*fields, "best_baseline_Fz_N", "best_refined_Fz_N", "refined_minus_baseline_Fz_N",
                         "baseline_passes", "refined_passes"])
        writer.writerows(compare)
    report = {
        "status": "artifact_and_model_reproduction_passed",
        "physical_flight": "UNVERIFIED",
        "model_flight_screen": "no_candidate_at_either_resolution",
        "source_commit": subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"], text=True).strip(),
        "python": platform.python_version(),
        "four_panel_geometry": {"span_mm": span, "total_area_m2": area_m2, "each_side_nearest_panel_gap_mm": gaps,
                                "side_film_and_rods_g": nominal_side_weight,
                                "side_inertia_with_hardware_assumption_kg_m2": exact_with_hardware_assumption,
                                "rod_count_four_panels": 2 * len(cuts), "panels": details},
        "template": {"pages": pdf_geometry, "book_pages": len(combined_book.pages),
                     "matching_decoded_streams_and_media_boxes": True},
        "aerodynamic_screen": {"combinations_per_resolution": 472500,
                               "weight_N": new["target_weight_N"], "weight_with_reserve_N": new["reserve_weight_N"],
                               "baseline_grid_80x192": coarse, "refined_grid_160x384": fine,
                               "eligible_scenario_changes": sum((row[4] is None) != (row[5] is None) for row in compare),
                               "max_abs_comparable_scenario_lift_change_N": max(abs(row[6]) for row in compare if row[6] is not None)},
        "archived_sha256": {str(rel): hashlib.sha256((repo / rel).read_bytes()).hexdigest()
                            for rel in (WING_PATH / "four-wing-r02.json", WING_PATH / "four-wing-cuts-r02.csv",
                                        TEMPLATE_PATH, BOOK_PATH)},
        "limits": ["Independent geometry and PDF checks are digital.",
                   "Film and rod masses are nominal and omit hardware and adhesive.",
                   "Clearance is for planar geometry and does not prove moving clearance.",
                   "Lift model uses illustrative polars, prescribed synchronous stroke and imposed twist.",
                   "Resolution check does not validate model assumptions, installed servo behavior, or flight."],
    }
    (out / "r02-wing-verification.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
