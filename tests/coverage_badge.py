"""Measure Linux offline Python line coverage and update or check the README badge."""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import coverage

ROOT = Path(__file__).resolve().parents[1]
BADGE = ROOT / "docs/coverage.svg"


def measure(directory):
    """Collect both suites and their isolated Python children in a fresh directory."""
    config = directory / "coverage.ini"
    database = directory / ".coverage"
    # The virtual environment's coverage.py startup hook works with python -IB.
    env = {**os.environ, "COVERAGE_PROCESS_START": str(config)}
    env.pop("COVERAGE_PROCESS_CONFIG", None)
    for context, args in (
        ("unit", ["-m", "unittest", "discover", "-s", "tests", "-v"]),
        ("protocol", ["tests/validate_templot_mcp.py"]),
    ):
        config.write_text(
            f"[run]\nparallel = True\ndata_file = {database}\ncontext = {context}\n"
            f"include = {ROOT}/setup_templot.py, {ROOT}/tools/*.py\n",
            encoding="utf-8",
        )
        subprocess.run([sys.executable, "-IB", *args], cwd=ROOT, env=env, check=True)

    combined = coverage.Coverage(data_file=str(database), config_file=False)
    combined.combine(strict=True)
    data = combined.get_data()
    for context, entry in (
        ("unit", "setup_templot.py"),
        ("unit", "tools/templot_setup.py"),
        ("protocol", "tools/templot_mcp.py"),
    ):
        data.set_query_context(context)
        if not data.lines(str(ROOT / entry)):
            raise SystemExit(f"Missing subprocess coverage for {entry}")
    data.set_query_contexts(None)
    # Explicitly count all production files, including any never imported.
    files = [ROOT / "setup_templot.py", *sorted((ROOT / "tools").glob("*.py"))]
    return combined.report([str(path) for path in files], precision=1)


def badge(percent):
    label = f"Linux offline Python line coverage {percent:.1f}%"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="152" height="20" role="img" aria-label="{label}">
  <title>{label}</title>
  <rect width="152" height="20" rx="3" fill="#555"/>
  <path d="M102 0h47q3 0 3 3v14q0 3-3 3h-47z" fill="#12699c"/>
  <g fill="#fff" text-anchor="middle" font-family="Verdana,DejaVu Sans,sans-serif" font-size="11">
    <text x="51" y="14">Python coverage</text>
    <text x="127" y="14">{percent:.1f}%</text>
  </g>
</svg>
""".encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="fail if the badge is stale"
    )
    args = parser.parse_args()
    if (
        sys.platform != "linux"
        or sys.version_info[:2] != (3, 12)
        or sys.prefix == sys.base_prefix
        or Path(sys.prefix).resolve() != ROOT / ".venv"
        or coverage.__version__ != "7.13.4"
    ):
        raise SystemExit(
            "Use the project's Linux Python 3.12 .venv with coverage==7.13.4"
        )
    with tempfile.TemporaryDirectory() as directory:
        expected = badge(measure(Path(directory)))
    if args.check:
        if not BADGE.is_file() or BADGE.read_bytes() != expected:
            raise SystemExit(
                "Badge out of date. Run python -IB tests/coverage_badge.py"
            )
        print("Coverage badge matches.")
    else:
        BADGE.write_bytes(expected)
        print("Updated docs/coverage.svg")


if __name__ == "__main__":
    main()
