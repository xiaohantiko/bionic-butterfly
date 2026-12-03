"""Replay R02 engineering models in a disposable clone and record evidence."""
import argparse
import csv
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy
import pypdf
import reportlab

WING = Path("output/butterfly-v3-flight/first-prototype-r01")
AUDIT = Path("verification/2026-11-17-r02/wing")
MOTION = Path("verification/2026-11-18-dynamics/motion")
RELEASE = Path("verification/2026-11-18-dynamics/flight")
DRIVE = Path("verification/2026-12-03-flight")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def build_geometry(work, sandbox):
    """Rebuild R02, then double only strip count and phase sampling."""
    from reportlab.pdfbase import ttfonts

    rebuilt = sandbox / "rebuild"
    engine = rebuilt / WING
    shutil.copytree(work / WING, engine)
    (rebuilt / "output/pdf").mkdir()
    sys.path.insert(0, str(engine))
    font = os.environ.get("CJK_FONT", "/Library/Fonts/Arial Unicode.ttf")
    original_ttfont = ttfonts.TTFont
    with patch.object(ttfonts, "TTFont", side_effect=lambda name, unused: original_ttfont(name, font)):
        import build_four_wing as model
    model.main()
    panels = model.geometry()
    area = 2 * sum(p["single_area_m2"] for p in panels.values())
    original_sections = model.section_areas
    original_profiles = model.profiles
    def fine_sections(outline, count):
        return original_sections(outline, 2 * count)
    def fine_profiles(*args):
        return original_profiles(*args[:-1], 2 * args[-1])
    with patch.object(model, "section_areas", fine_sections), patch.object(model, "profiles", fine_profiles):
        fine = model.simulate(panels, area)
    fine_file = sandbox / "refined.json"
    write_json(fine_file, fine)
    geometry_out = sandbox / "geometry"
    geometry_out.mkdir()
    subprocess.run([sys.executable, "-B", work / AUDIT / "check_wing.py", work, rebuilt,
                    fine_file, geometry_out], stdout=subprocess.DEVNULL, check=True)
    return read_json(geometry_out / "r02-wing-verification.json"), geometry_out


def run(repo, ref, output):
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="r02-flight-") as folder:
        sandbox = Path(folder)
        work = sandbox / "project"
        subprocess.run(["git", "clone", "--quiet", "--shared", "--no-checkout", repo, work], check=True)
        subprocess.run(["git", "-C", work, "checkout", "--quiet", "--detach", ref], check=True)
        commit = subprocess.check_output(["git", "-C", work, "rev-parse", "HEAD"], text=True).strip()
        scripts = {MOTION / "run_motion.py": ["cases.csv", "trace.csv", "convergence.csv", "summary.json"],
                   RELEASE / "run.py": ["release-cases.csv", "release-trace.csv", "summary.json"],
                   DRIVE / "run.py": ["crank-duty.csv", "sweep.csv", "same-hardware-sensitivity.csv",
                                      "prescribed-crank-planar-track.csv", "summary.json"],
                   DRIVE / "servos.py": ["alternate-servos.csv"]}
        archived = {str(script.parent / name): sha(work / script.parent / name)
                    for script, names in scripts.items() for name in names}
        geometry, geometry_out = build_geometry(work, sandbox)
        for script in scripts:
            subprocess.run([sys.executable, "-B", work / script], stdout=subprocess.DEVNULL, check=True)
        hashes = {name: {"archive": digest, "replay": sha(work / name)}
                  for name, digest in archived.items()}
        write_json(output / "file-hashes.json", hashes)
        wing = geometry["four_panel_geometry"]
        rigid = geometry["aerodynamic_screen"]
        motion = read_json(work / MOTION / "summary.json")
        release = read_json(work / RELEASE / "summary.json")
        drive = read_json(work / DRIVE / "summary.json")
        cases = {row["case"]: row for row in motion["cases"]}
        nominal, jam = cases["reference"], cases["right_stop"]
        board = read_json(work / "hardware/mb05/layout-bench/placement.json")
        massfile = work / "verification/2026-11-17-r02/system/mass-budget.csv"
        with massfile.open(encoding="utf-8-sig") as stream:
            budget = {r["item"]: float(r["planned_mass_g"]) for r in csv.DictReader(stream)}
        bare_estimate = board["width"] * board["height"] * board["thickness_nominal"] / 1000 * 1.85
        planned_g = sum(budget.values())
        replaced_g = planned_g - budget["飞控与机载充电"] + bare_estimate
        with (work / DRIVE / "alternate-servos.csv").open() as stream:
            alternatives = list(csv.DictReader(stream))
        with (work / RELEASE / "release-cases.csv").open() as stream:
            releases = list(csv.DictReader(stream))
        assert len(releases) == release["cases"]
        grounded = sum(float(row["to_z0_s"]) > 0 for row in releases)
        summary = {
            "source_commit": commit, "versions": {"python": platform.python_version(), "numpy": numpy.__version__,
                "pypdf": pypdf.__version__, "reportlab": reportlab.Version},
            "measured_hardware_samples": 0, "frozen_outputs_byte_identical": sum(
                values["archive"] == values["replay"] for values in hashes.values()),
            "frozen_outputs_compared": len(hashes),
            "geometry": {"panels": 4, "span_mm": wing["span_mm"], "total_area_m2": wing["total_area_m2"],
                "rods": wing["rod_count_four_panels"], "minimum_planar_gap_mm": min(wing["each_side_nearest_panel_gap_mm"]),
                "film_and_rods_per_side_g": wing["side_film_and_rods_g"], "a3_template_match": geometry["template"]["matching_decoded_streams_and_media_boxes"]},
            "mass": {"design_budget_g": planned_g, "board_allowance_g": budget["飞控与机载充电"],
                "bench_fr4_density_assumed_g_cm3": 1.85, "bench_board_material_estimate_g": bare_estimate,
                "total_with_assumed_bare_bench_board_g": replaced_g, "populated_board_weight_measured": False},
            "static_screen": {"combinations_each_resolution": rigid["combinations_per_resolution"],
                "results": [{"resolution": name, "passes": rigid[name]["passing_1p2_weight"],
                      "best_eligible_Fz_N": rigid[name]["best"]["best_with_thrust_and_drive"]["force_z_N"]}
                    for name in ("baseline_grid_80x192", "refined_grid_160x384")]},
            "loaded_motion": {"scenarios": len(cases), "passing": motion["passing_scenarios"],
                "trace_rows": motion["trace_rows"], "reference_Fz_N": nominal["mean_Fz_N"], "reference_net_Fx_N": nominal["mean_net_Fx_N"],
                "weight_N": motion["weight_N"], "reserve_target_N": motion["reserve_target_N"],
                "reference_weight_supported_fraction": nominal["force_weight_ratio"],
                "right_stop_peak_torque_multiple": jam["R_peak_drive_Nm"] / nominal["R_peak_drive_Nm"],
                "right_stop_stroke_loss_fraction": 1 - jam["R_root_half_pkpk_deg"] / nominal["R_root_half_pkpk_deg"]},
            "fixed_attitude_release": {"cases": len(releases), "reached_z0": grounded,
                "baseline_from_1m_to_z0_s": release["baseline_to_z0_s"], "baseline_horizontal_m": release["baseline_x_m"]},
            "drives": {"aero_grid": drive["full_aero_grid"], "trimmed": drive["distinct_aero_trims"],
                "trim_and_ratio_cases": drive["drive_screens"], "passed": drive["drive_pass"],
                "lowest_A06_torque_utilization_7v4": drive["best_any"]["torque_use_7v4"],
                "alternative_cases_after_trim": sum(int(row["test_count"]) for row in alternatives),
                "best_utilization_by_servo_and_voltage_and_polar_rows": len(alternatives),
                "alternative_groups_below_085": sum(row["min_utilization"] != "" and float(row["min_utilization"]) <= .85 for row in alternatives),
                "concept_crank": drive["candidate"]},
            "interpretation": "R02 and A06 fail specified model screens. Four-wing built geometry, flight weight, moving clearance, onboard torque, takeoff, stability and endurance have not been measured."}
        write_json(output / "results.json", summary)
        shutil.copyfile(work / MOTION / "cases.csv", output / "motion-cases.csv")
        shutil.copyfile(geometry_out / "r02-grid-convergence.csv", output / "static-grid.csv")
        print(f'{commit}: {summary["frozen_outputs_byte_identical"]}/{len(hashes)} archived files reproduced byte for byte.')
        print("Simulation replay complete. See results.json for flight performance limits.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--ref", default="b14b20f380c2d77c708501c3d0ec8c0dd1f8bce3")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.repo.resolve(), args.ref, args.out.resolve())
