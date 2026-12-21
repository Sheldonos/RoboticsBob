"""Offline RoboticsBob launcher. Run from a clean extraction after checking the ZIP digest."""

import argparse
import csv
import hashlib
import json
import os
import platform
import re
import stat
import subprocess
import sys
import tempfile
from importlib import metadata
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
MODULE = ROOT / "modules" / "RoboticsBob"
INVENTORY = "RELEASE-SHA256SUMS"
START = "Start Here.html"
SETUP = "See onprem/README.md and modules/RoboticsBob/docs/quickstart.md."


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def verify(root):
    """Compare only paths found by walking the actual tree. Never follow inventory paths."""
    files = {}
    directories = set()
    queue = [root]
    while queue:
        for entry in queue.pop().iterdir():
            name = entry.relative_to(root).as_posix()
            info = entry.lstat()
            require(
                not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                f"Reparse point in package {name!r}",
            )
            if stat.S_ISDIR(info.st_mode):
                directories.add(name)
                queue.append(entry)
            else:
                require(stat.S_ISREG(info.st_mode), f"Link or special file {name!r}")
                files[name] = entry

    require(INVENTORY in files, f"Missing {INVENTORY}")
    manifest = files.pop(INVENTORY)
    expected = {}
    for index, line in enumerate(manifest.read_text(encoding="utf-8").splitlines(), 1):
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        require(match, f"Malformed {INVENTORY} line {index}")
        value, name = match.groups()
        require(
            name not in expected
            and name != INVENTORY
            and "\\" not in name
            and not any(p in ("", ".", "..") for p in name.split("/")),
            f"Invalid or duplicate {INVENTORY} path on line {index}",
        )
        expected[name] = value
    require(expected, "Empty release inventory")
    parents = {p.as_posix() for name in expected for p in Path(name).parents if p != Path(".")}
    for kind, names in (
        ("Missing file", expected.keys() - files.keys()),
        ("Unexpected file", files.keys() - expected.keys()),
        ("Unexpected folder", directories - parents),
    ):
        if names:
            raise ValueError(f"{kind} {min(names)!r} ({len(names)} total)")
    for name, value in expected.items():
        require(digest(files[name]) == value, f"Changed file {name!r}")
    return len(files), digest(manifest)


def local(*args, code=0, env=None):
    # Standard-library exercises disable site packages. Simulations use the active
    # environment but ignore PYTHONPATH and the user site directory.
    flags = ["-E", "-B", "-X", "utf8", "-S" if env is None else "-s"]
    result = subprocess.run(
        [sys.executable, *flags, *args],
        cwd=MODULE,
        env=env,
        check=False,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != code:
        reason = (result.stderr or result.stdout).strip()[-500:]
        raise ValueError(f"{args[0]} {args[1]} exited {result.returncode}. {reason}")
    return result.stdout


def lab():
    rows = json.loads(local("robotics.py", "demo"))
    observed = [(r["event"], r["observation"], r["last_seen"], r["current"]) for r in rows]
    require(
        observed == [(1, "seen", "A", "A"), (2, "occluded", "A", "unknown"), (3, "seen", "B", "B")],
        "Unexpected tray history",
    )
    print("What did the camera establish?")
    for event, observation, previous, current in observed:
        print(f"  {event}  {observation:8}  last seen {previous}   current {current}")
    print("Tray A was the last sighting before the gap. The movement remains unexplained.")
    print("\nDo three lidar exports come from the same simulation?")
    for suffix, code, status in (("", 0, "REVIEW"), ("-hold", 2, "HOLD")):
        path = f"examples/reconcile{suffix}.json"
        result = json.loads(local("partner.py", "reconcile", path, code=code))["result"]
        captures = result["captures"]
        require(
            result["status"] == status and (len(set(captures.values())) == 1) == (code == 0),
            f"Unexpected decision for {path}",
        )
        print(f"  {status:6}  " + ", ".join(f"{key} {value}" for key, value in captures.items()))
        print(f"          {result['next']}")
    print("The second HOLD is expected. See modules/RoboticsBob/GUIDE.md.")


def audit(folder):
    """Recalculate selected results from the shipped records with the standard library."""

    def read(name):
        return json.loads((folder / name).read_text(encoding="utf-8"))

    with (folder / "warehouse/orders.csv").open(encoding="utf-8", newline="") as stream:
        orders = list(csv.DictReader(stream))
    totals = read("kpis.json")["warehouse"]
    delivered = [r for r in orders if r["delivered_s"]]
    receipts = [r for r in orders if r["verified_s"]]
    require(
        len({r["order"] for r in orders}) == len(orders) == totals["attempted"] == 1000
        and len(delivered) == totals["completed"]
        and len(receipts) == totals["verified"]
        and all(
            int(r["verified_s"]) >= int(r["delivered_s"]) and r["status"] == "confirmed"
            for r in receipts
        ),
        "Warehouse receipt mismatch",
    )
    print(
        f"Saved adaptive shift (seed 42)    {len(delivered)} delivered, {len(receipts)} confirmed"
    )
    for row in delivered:
        if not row["verified_s"]:
            print(
                f"  {row['order']}  {row['status']}  Keep this delivery out of the confirmed count."
            )

    pairs = read("benchmark/shifts.json")
    summary = read("benchmark/summary.json")
    require(
        len(pairs) == summary["pairs"] == 20
        and summary["orders_per_pair"] == 1000
        and [p["seed"] for p in pairs] == summary["seed_list"] == list(range(1042, 1062)),
        "Incomplete paired shifts",
    )
    print("\n20 paired synthetic shifts       Fixed     Adaptive      Change")
    for key, label in (
        ("missed_per_1000", "Late or unverified per 1,000"),
        ("mean_recovery_s", "Mean recovery, seconds"),
        ("operating_cost_usd", "Before penalties, USD"),
    ):
        fixed, adaptive = (
            mean(row[group][key] for row in pairs) for group in ("baseline_metrics", "metrics")
        )
        change = adaptive - fixed
        saved = summary["mean_per_shift"][key]
        require(
            all(
                round(value, 6) == saved[field]
                for field, value in zip(
                    ("baseline", "adaptive", "delta"), (fixed, adaptive, change)
                )
            ),
            f"Paired comparison mismatch for {key}",
        )
        print(f"{label:29} {fixed:8.2f} {adaptive:12.2f} {change:+11.2f}")
    print("Review slower recovery alongside fewer misses. Source files in modules/demonstrations/.")


def prerequisites(operations=False):
    system = platform.system()
    apple = system == "Darwin" and platform.machine() == "arm64"
    needs = []
    if sys.version_info[:2] != (3, 12) or sys.implementation.name != "cpython":
        needs.append("CPython 3.12")
    if not operations and not apple and system != "Linux":
        needs.append("Apple silicon macOS or a site-tested Linux environment")
    if sys.prefix == sys.base_prefix:
        needs.append("a dedicated virtual environment")
    lock = MODULE / ("requirements-macos-arm64.lock" if apple else "requirements.txt")
    if operations:
        lock = ROOT / "distribution/operations.lock"
    mismatches = []
    for line in lock.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        name, pinned = line.split("==")
        try:
            present = metadata.version(name)
        except metadata.PackageNotFoundError:
            present = None
        if system == "Linux" and name == "torch" and present == pinned + "+cpu":
            continue
        if present != pinned:
            mismatches.append(name)
    if mismatches:
        needs.append(
            f"{len(mismatches)} package version(s) from {lock.name} "
            f"({', '.join(mismatches[:4])}{', ...' if len(mismatches) > 4 else ''})"
        )
    return needs


def compiler_present():
    return any(Path(p).is_file() for p in ("/usr/bin/clang++", "/usr/bin/g++"))


def doctor():
    print(f"Browser     Open {START} locally. No Python or account needed for playback.")
    print(f"Python      {platform.python_version()} on {platform.system()} {platform.machine()}")
    result = local("partner.py", "doctor")
    require(result.count("both examples passed") == 5, "Incomplete diagnostics")
    print("Exercises   Five diagnostic pairs passed. Try the lab and audit commands.")
    print("Optional simulations use the current interpreter. Package checks inspect versions only.")
    for operations, description in (
        (True, "Operations  Maintenance, warehouse and catalog via modules/RoboticsBob"),
        (False, "Full        Arm, assembly and combined enterprise demo"),
    ):
        print(description)
        needs = prerequisites(operations)
        if needs:
            for item in needs:
                print(f"  Needs {item}")
        else:
            print("  Python and package versions match the prerequisites.")
    print(
        "  Arm compiler found. C++17 support untested."
        if compiler_present()
        else "  Arm build also needs /usr/bin/clang++ or /usr/bin/g++ with C++17."
    )
    print(f"  {SETUP}")


def destination(root, path):
    require(not path.is_symlink() and not path.exists(), "Choose a new, unused folder.")
    parent = path.parent.resolve(strict=True)
    require(parent.is_dir(), "Choose an existing parent directory.")
    # samefile detects case variants and aliases on case-insensitive volumes.
    require(
        not any(p.samefile(root) for p in (parent, *parent.parents)),
        "Choose an output folder outside the extracted package.",
    )
    return parent / path.name


def simulate(command, path, benchmark=False):
    out = destination(ROOT, path)
    needs = prerequisites()
    arm = command == "arm"
    if arm and not compiler_present():
        needs.append("system C++17 compiler")
    require(not needs, "Needs " + ", ".join(needs) + ". " + SETUP)
    module = "rb" if arm else "enterprise"
    run_args = ["--benchmark"] if benchmark else []
    print(
        f"Running synthetic {command} demo in {out}. Keep any incomplete run for review.",
        flush=True,
    )
    with tempfile.TemporaryDirectory(prefix="roboticsbob-", dir=out.parent) as scratch:
        env = dict(
            {key: os.environ[key] for key in ("PATH", "LANG", "LC_ALL") if key in os.environ},
            HOME=scratch,
            XDG_CACHE_HOME=scratch,
            TMPDIR=scratch,
            MPLCONFIGDIR=scratch,
            TORCH_HOME=scratch,
            NUMBA_CACHE_DIR=scratch,
        )
        first = json.loads(local("-m", module, "demo", str(out), *run_args, env=env))
        check_args = [] if arm else ["--revision", first["revision"]]
        checked = json.loads(local("-m", module, "verify", str(out), *check_args, env=env))
    require(first == checked, "The verification receipt differs from the demo receipt.")
    if arm:
        require(
            checked["done"][-1] == "analysis"
            and checked["gates"]["physical"] == "BLOCKED"
            and checked["gates"]["production"] == "HOLD",
            "Incomplete engineering demo",
        )
        page = out / "operation/replay.html"
    else:
        require(
            checked["status"] == "CONSISTENT"
            and checked["physical_authorized"] is False
            and checked["production_release"] == "HOLD",
            "Inconsistent operations receipt",
        )
        page = out / "index.html"
    require(page.is_file(), "Missing simulation report")
    print(json.dumps(checked, indent=2))
    print(f"Verified local run. Open {page}")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="RoboticsBob offline exercises and synthetic simulations. "
        "Check the downloaded ZIP against a trusted digest before running.",
        epilog="All commands check the extraction. Hardware and production use remain on hold.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser(
        "verify", help="Check the entire extracted package against RELEASE-SHA256SUMS"
    )
    commands.add_parser(
        "doctor", help="Check offline examples and list optional simulation prerequisites"
    )
    commands.add_parser("lab", help="Trace a hidden object and compare two lidar handoffs")
    commands.add_parser(
        "audit", help="Recount warehouse receipts and compare 20 pairs of saved shifts"
    )
    for name, description in (
        ("arm", "Build and verify a fresh simulated arm"),
        ("enterprise", "Simulate and verify maintenance, dispatch and assembly"),
    ):
        cmd = commands.add_parser(name, help=description + " (advanced)")
        cmd.add_argument(
            "folder", type=Path, help="New folder outside this package under an existing directory"
        )
        if name == "enterprise":
            cmd.add_argument("--benchmark", action="store_true", help="Also run 20 paired shifts")
    args = parser.parse_args(argv)
    try:
        count, revision = verify(ROOT)
    except (OSError, ValueError) as error:
        print(
            f"HOLD  {error}\nUse a fresh, complete extraction including hidden files.",
            file=sys.stderr,
        )
        return 2
    print(f"Package OK  {count} files matched. Inventory SHA-256 {revision}", flush=True)
    try:
        if args.command == "doctor":
            doctor()
        elif args.command == "lab":
            lab()
        elif args.command == "audit":
            audit(ROOT / "modules/demonstrations")
        elif args.command in ("arm", "enterprise"):
            simulate(args.command, args.folder, getattr(args, "benchmark", False))
    except (OSError, ValueError, KeyError, TypeError, IndexError, RuntimeError, csv.Error) as error:
        print(f"HOLD  {error}", file=sys.stderr)
        return 2
    print("Offline simulation only. Hardware and production use remain on hold.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
