"""Rebuild the published STM32 bench firmware and run the selected power and control cases."""

import argparse
import csv
from datetime import datetime
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zoneinfo import ZoneInfo

SOURCE = "88bf3048686449b53536610d6ab03a1faee9ad43"
CASES = (
    "normal",
    "boot-high",
    "usb",
    "dip",
    "timeout",
    "bad-crc",
    "lq-batch",
    "held-throttle",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo", type=Path, default=Path(__file__).resolve().parents[3]
    )
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        scratch = Path(folder)
        project = scratch / "project"
        subprocess.run(
            [
                "git",
                "clone",
                "--quiet",
                "--no-local",
                str(args.repo.resolve()),
                str(project),
            ],
            check=True,
        )
        subprocess.run(
            ["git", "checkout", "--quiet", "--detach", SOURCE], cwd=project, check=True
        )
        mb = project / "hardware/mb05"
        subprocess.run([sys.executable, "-B", str(mb / "analog/run.py")], check=True)
        for name in ("soft.csv", "mid.csv", "stiff.csv"):
            shutil.copy2(mb / "analog" / name, output / name)
        sys.path.insert(0, str(project / "verification/2026-12-03-system/electronics"))
        from run import override_test

        parts = {
            item["ref"]: item
            for item in json.loads((mb / "design.json").read_text())["components"]
        }
        usb = override_test(mb, scratch, output, parts)
        subprocess.run(["sh", str(mb / "control/build.sh")], check=True)
        sys.path.insert(0, str(mb / "control"))
        from emulate import trial

        arm = {}
        for case in CASES:
            trace = []
            arm[case] = trial(case, trace=trace)
            if case in {"timeout", "held-throttle"}:
                with (output / ("arm-" + case + ".csv")).open(
                    "w", newline=""
                ) as stream:
                    writer = csv.writer(stream)
                    writer.writerow(
                        ["time_ms", "PWR_REQ", "permitted", "CCR_L_us", "CCR_R_us"]
                    )
                    writer.writerows(trace)
        summary = {
            "run_at": datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(
                timespec="seconds"
            ),
            "source_commit": SOURCE,
            "physical_samples": 0,
            "arm_image_sha256": hashlib.sha256(
                (mb / "control/mb05-scope.bin").read_bytes()
            ).hexdigest(),
            "servo_rail": json.loads((mb / "analog/results.json").read_text()),
            "usb_interlock": usb,
            "arm_cases": arm,
        }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
