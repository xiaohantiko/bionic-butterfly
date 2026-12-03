"""R02 independent front/rear membranes per side. Build templates and recompute flight screening."""

import csv
import itertools
import json
import math
from pathlib import Path
import sys

import numpy as np
from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from build_r01 import AUTHOR, DATE, DIM, INK, OUT, OUTLINE, put

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "control"))
from wing_aero_screen import BODY_CDA_M2, BODY_INDUCED_E, POLARS, SERVO_SPEED, SERVO_TORQUE
from wing_aero_screen import profiles, section_areas


SLOPE = 22 / 211
GAP_MM = 4.
OFFSET = GAP_MM * math.hypot(1, SLOPE) / 2
FRONT_RODS = [
    ("F1", 1.0, (0, 1), (279, -44)),
    ("F2", .8, (0, 1), (73, -105)),
    ("F3", .8, (73, -105), (167, -143)),
    ("F4", .8, (167, -143), (241, -108)),
    ("F5", .8, (241, -108), (279, -44)),
    ("F6", .5, (73, -105), (86, -10)),
    ("F7", .5, (167, -143), (154, -22)),
    ("F8", .5, (241, -108), (222, -34)),
    ("F9", .5, (154, -22), (205, 23)),
    ("F10", .5, (92, 9), (205, 23)),
]
REAR_RODS = [
    ("H1", .8, (0, 10), (144, 100)),
    ("H2", .8, (144, 100), (208, 68)),
    ("H3", .8, (0, 10), (208, 31)),
    ("H4", .5, (50, 26), (91, 95)),
    ("H5", .5, (123, 28), (173, 92)),
    ("H6", .5, (200, 32), (215, 61)),
]
PANELS = (("fore", "前翼", FRONT_RODS, (0, 1)), ("hind", "后翼", REAR_RODS, (0, 10)))


def seam_side(point):
    return point[1] - (5 + SLOPE * point[0])


def clip(poly, side):
    """Sutherland-Hodgman clip for ± edge of the reference separator."""
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        fa, fb = side * seam_side(a) - OFFSET, side * seam_side(b) - OFFSET
        if fa >= 0.:
            out.append(a)
        if (fa >= 0.) != (fb >= 0.):
            t = fa / (fa - fb)
            out.append(tuple(a[i] + t * (b[i] - a[i]) for i in range(2)))
    return out


def contains(point, polygon):
    x, y = point
    inside = False
    for (a, b), (c, d) in zip(polygon, polygon[1:] + polygon[:1]):
        cross = (x - a) * (d - b) - (y - b) * (c - a)
        if (abs(cross) < 1e-6 and min(a, c) - 1e-8 <= x <= max(a, c) + 1e-8
                and min(b, d) - 1e-8 <= y <= max(b, d) + 1e-8):
            return True
        if (b > y) != (d > y) and x < a + (y - b) * (c - a) / (d - b):
            inside = not inside
    return inside


def geometry():
    report = {}
    for (key, _, rods, root), sign in zip(PANELS, (-1, 1)):
        contour = clip(OUTLINE, sign)
        assert all(sign * seam_side(pt) >= OFFSET - 1e-6 for pt in contour)
        for ref, _, a, b in rods:
            for t in np.linspace(0., 1., 101):
                assert contains(tuple(a[i] * (1 - t) + t * b[i] for i in range(2)), contour), ref
        area = abs(sum(a[0] * b[1] - b[0] * a[1]
                       for a, b in zip(contour, contour[1:] + contour[:1]))) * .5e-6
        r, d_area, span = section_areas(contour, 144)
        assert abs(sum(d_area) / area - 1) < .001
        rod_mass = rod_inertia = 0.
        for _, d, a, b in rods:
            kg = 1500 * math.pi * (d / 2000.)**2 * math.dist(a, b) / 1000
            rod_mass += kg
            rod_inertia += kg * (a[0]**2 + a[0] * b[0] + b[0]**2) / 3e6
        film_mass = area * 1418 * 12e-6
        m2 = float(sum(r**2 * d_area))
        report[key] = {"outline_outboard_aft_mm": contour, "root_mm": root, "rods_mm": rods,
                       "single_area_m2": area, "rms_area_radius_m": math.sqrt(m2 / area),
                       "film_mass_g": film_mass * 1000., "rods_mass_g": rod_mass * 1000.,
                       "film_rods_inertia_kgm2": m2 * 1418 * 12e-6 + rod_inertia,
                       "spanwise_reach_m": span}
    return report


def panel_load(prepared, polar, bias, twist, lag):
    r, fraction, t, z_proj, _, _, beta, q, u_hat, t_hat, ar = prepared
    gain, cd0, cd_broad = polar
    alpha = math.radians(bias) + math.radians(twist) * fraction * np.cos(t - math.radians(lag)) - beta
    cl = gain * np.sin(2 * alpha)
    cd = cd0 + cd_broad * np.sin(alpha)**2 + cl**2 / (math.pi * BODY_INDUCED_E * ar)
    tangential = q * (cl * u_hat - cd * t_hat)
    z = np.sum(tangential * z_proj, axis=1)
    x = np.sum(q * (-cl * t_hat - cd * u_hat), axis=1)
    moment = np.sum(r * tangential, axis=1)
    return float(np.mean(z)), float(np.mean(x)), moment


def simulate(panels, area):
    rho, ar = 1.17, .6**2 / area
    inertia = sum(p["film_rods_inertia_kgm2"] for p in panels.values())
    shell_g = sum(p["rods_mass_g"] + p["film_mass_g"] for p in panels.values())
    assert shell_g < 3.2
    inertia += (3.2 - shell_g) / 1000 * .035**2  # non-wing structure near root, assumption
    strips = [section_areas(p["outline_outboard_aft_mm"], 80) for p in panels.values()]
    options = list(itertools.product((0, 5, 10, 15, 20), (0, 10, 20, 30, 40), (0, 30, 60)))
    scenarios = []
    weight = .035 * 9.80665
    for (hz, amplitude), polar_name, U in itertools.product(
        ((2.5, 32), (2.5, 40), (2.5, 50), (3., 45)),
        POLARS, (0., 1., 1.5, 2., 2.5, 3., 3.5),
    ):
        prepared = [profiles(*wing, rho, ar, U, hz, amplitude, 0, 192) for wing in strips]
        polar = POLARS[polar_name]
        scores = [[panel_load(p, polar, *o) for o in options] for p in prepared]
        fz = 2 * (np.array([s[0] for s in scores[0]])[:, None] + np.array([s[0] for s in scores[1]])[None, :])
        fx = 2 * (np.array([s[1] for s in scores[0]])[:, None] + np.array([s[1] for s in scores[1]])[None, :])
        fx -= .5 * rho * U**2 * BODY_CDA_M2
        internal_moment = (np.array([s[2] for s in scores[0]])[:, None, :]
                           + np.array([s[2] for s in scores[1]])[None, :, :])
        omega = prepared[0][4][:, 0]
        required = inertia * prepared[0][5][:, 0] - internal_moment
        available = SERVO_TORQUE * np.where(required * omega > 0,
                                            np.maximum(0., 1 - abs(omega) / SERVO_SPEED), 1.)
        eligible = (fx >= 0) & np.all(abs(required) <= available, axis=2)
        best = None
        if np.any(eligible):
            i, j = np.unravel_index(np.argmax(np.where(eligible, fz, -np.inf)), fz.shape)
            best = {"force_z_N": float(fz[i, j]), "net_force_x_N": float(fx[i,j]),
                    "fore_bias_tip_twist_lag_deg": options[i], "hind_bias_tip_twist_lag_deg": options[j]}
        scenarios.append({"freq_hz": hz, "single_amplitude_deg": amplitude,
                          "polar": polar_name, "prescribed_speed_m_s": U,
                          "best_with_thrust_and_drive": best,
                          "passing_1p2_weight": int(np.sum(eligible & (fz >= 1.2 * weight)))})
    return {"physical_flight": "UNVERIFIED", "scenarios": scenarios, "combinations_per_scenario": len(options)**2,
            "assumptions": "Fore and hind root stroke in phase with distinct imposed passive twist; illustrative polars, no wing-wake interaction or 6DoF.",
            "side_inertia_with_remainder_near_root_kgm2": inertia,
            "target_weight_N": weight, "reserve_weight_N": 1.2 * weight}


def template(panels, target):
    w, h = landscape(A3)
    c = canvas.Canvas(str(target), pagesize=(w, h))
    c.setTitle("仿生蝴蝶 R02 四片独立翼 A3 1:1 裁切图")
    c.setAuthor(AUTHOR)
    for side, text, ox, nx in [(1, "右侧：右前翼和右后翼", 32, 334),
                               (-1, "左侧：左前翼和左后翼", 388, 14)]:
        put(c, 16*mm, h - 15*mm, f"R02  {text}  ·  A3 实际尺寸", 17)
        oy = 123*mm

        def xy(p):
            return (ox + side * p[0]) * mm, oy - p[1]*mm

        for key, label, rods, root in PANELS:
            poly = panels[key]["outline_outboard_aft_mm"]
            path = c.beginPath()
            path.moveTo(*xy(poly[0]))
            for pt in poly[1:]:
                path.lineTo(*xy(pt))
            path.close()
            c.setStrokeColor(INK)
            c.setLineWidth(.8)
            c.drawPath(path, stroke=1, fill=0)
            for ref, d, a, b in rods:
                c.setStrokeColor(colors.HexColor("#177C94"))
                c.setLineWidth(.46 if d < .8 else .77)
                c.line(*xy(a), *xy(b))
                mx, my = xy(((a[0]+b[0])/2, (a[1]+b[1])/2))
                put(c, mx + 1.2*mm, my + 1.6*mm, ref, 7, DIM)
            rx, ry = xy(root)
            c.setStrokeColor(colors.HexColor("#C66027"))
            c.circle(rx, ry, 1.4*mm, stroke=1, fill=0)
            x_label, y_label = xy((186, -70) if key == "fore" else (129, 66))
            put(c, x_label - 6*mm, y_label, label, 15)
        notes = ["两条独立闭合轮廓都沿黑实线裁",
                 "每片膜配本片编号的碳杆骨架",
                 "蓝线是杆件中心线",
                 "两片之间的空白保持开缝",
                 "标称平面法向净缝 4 mm",
                 "两个橙圈是独立翼根参考位",
                 "翼根间距 9 mm，按舵盘试配",
                 "机械连接仅在机身翼根区域"]
        for n, line_text in enumerate(notes):
            put(c, nx*mm, (219-8*n)*mm, line_text, 8.8)
        c.setStrokeColor(INK)
        sx, sy = nx*mm, 29*mm
        c.line(sx,sy,sx+50*mm,sy)
        c.line(sx,sy,sx,sy+50*mm)
        c.line(sx+50*mm,sy-1.5*mm,sx+50*mm,sy+1.5*mm)
        c.line(sx-1.5*mm,sy+50*mm,sx+1.5*mm,sy+50*mm)
        put(c, sx, sy-5*mm, "横纵各 50 mm", 9)
        put(c, 16*mm, 10*mm, f"{AUTHOR} · {DATE} · 100% 打印 · 试验用翼", 9, DIM)
        c.showPage()
    c.save()


def main():
    panels = geometry()
    area = 2 * sum(p["single_area_m2"] for p in panels.values())
    results = simulate(panels, area)
    record = {"four_panels_total_area_m2": area, "nominal_span_mm": 600,
              "panels_total": 4, "drives_total": 2, "static_gap_mm": GAP_MM,
              "panels": panels, **results}
    (HERE / "four-wing-r02.json").write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    with (HERE / "four-wing-cuts-r02.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        out = csv.writer(fh)
        out.writerow(["翼片", "编号", "杆径mm", "成品mm", "粗裁mm", "双侧数量"])
        for _, label, rods, _ in PANELS:
            for ref, d, a, b in rods:
                net = math.dist(a,b)
                out.writerow([label, ref, d, round(net, 1), math.ceil(net)+2, 2])
    template(panels, OUT / "butterfly-r02-four-wing-templates-a3.pdf")
    print(f"Area {area:.6f}, per-panel {[(k, v['single_area_m2']) for k,v in panels.items()]}")
    scenarios = results["scenarios"]
    print(f"{len(scenarios)} × {results['combinations_per_scenario']} trials; passes = {sum(r['passing_1p2_weight'] for r in scenarios)}")
    for polar in POLARS:
        best = max((r for r in scenarios if r["polar"] == polar and r["best_with_thrust_and_drive"]),
                   key=lambda r: r["best_with_thrust_and_drive"]["force_z_N"])
        print(polar, best)


if __name__ == "__main__":
    main()
