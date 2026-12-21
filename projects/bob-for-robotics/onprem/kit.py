"""Build, check or install a RoboticsBob dependency kit without consulting an index."""

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "modules" / "RoboticsBob"
DIRECT = MODULE / "requirements.txt"
MAC_LOCK = MODULE / "requirements-macos-arm64.lock"
MAC_HASHES = ROOT / "distribution" / "macos-arm64-hashes.txt"
NAME = r"[a-zA-Z0-9]+(?:[-._]+[a-zA-Z0-9]+)*"
VERSION = r"[0-9][a-zA-Z0-9._+!]*"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def target():
    require(
        sys.implementation.name == "cpython" and sys.version_info[:2] == (3, 12),
        "run with CPython 3.12",
    )
    require(
        sys.platform == "linux"
        or (sys.platform, platform.machine()) == ("darwin", "arm64"),
        "use macOS arm64 or a site-qualified Linux target",
    )
    return {
        "cpython": platform.python_version(),
        "platform": sys.platform,
        "machine": platform.machine(),
    }


def normalize(name):
    return re.sub(r"[-._]+", "-", name).lower()


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_pins(path):
    """No includes, options, expressions, URLs or scripts in site lock files."""
    pins = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(f"({NAME})==({VERSION})", line)
        require(match, f"expected name==version at {path.name}:{number}")
        name = normalize(match[1])
        require(
            name not in pins and name != "pip", f"duplicate or reserved pin: {name}"
        )
        pins[name] = match[2]
    require(pins, f"empty lock: {path.name}")
    return pins


def compare(pins, expected):
    errors = [
        f"{name}=={version}"
        for name, version in expected.items()
        if pins.get(name) != version
    ]
    errors.extend(
        "unexpected " + name for name in sorted(pins.keys() - expected.keys())
    )
    require(not errors, "wheel inventory mismatch: " + ", ".join(errors))


def hashed_pins(data):
    return sorted(
        f"{w['name']}=={w['version']} --hash=sha256:{w['sha256']}"
        for w in data["wheels"].values()
    )


def inventory(directory, lock=None):
    host = target()
    require(
        directory.is_dir() and not directory.is_symlink(), "expected a wheel directory"
    )
    files, pins = {}, {}
    for path in sorted(directory.iterdir()):
        require(
            path.is_file() and not path.is_symlink() and path.suffix == ".whl",
            f"expected a regular .whl file: {path.name!r}",
        )
        fields = path.stem.split("-")
        require(
            len(fields) in (5, 6)
            and re.fullmatch(NAME, fields[0])
            and re.fullmatch(VERSION, fields[1])
            and all(re.fullmatch(r"[a-zA-Z0-9._]+", tag) for tag in fields[2:]),
            f"invalid wheel filename: {path.name!r}",
        )
        name, version = normalize(fields[0]), fields[1]
        require(
            name not in pins and name != "pip", f"duplicate or reserved wheel: {name}"
        )
        pins[name] = version
        files[path.name] = {
            "name": name,
            "version": version,
            "size": path.stat().st_size,
            "sha256": digest(path),
        }
    if host["platform"] == "darwin":
        compare(pins, read_pins(MAC_LOCK))
    if lock is not None:
        compare(pins, read_pins(lock))
    for name, version in read_pins(DIRECT).items():
        if (
            host["platform"] == "linux"
            and name == "torch"
            and pins.get(name) == version + "+cpu"
        ):
            continue
        require(
            pins.get(name) == version, f"missing project requirement: {name}=={version}"
        )
    data = {
        "format": "roboticsbob-wheels-v1",
        "target": host,
        "requirements_sha256": digest(DIRECT),
        "wheels": files,
    }
    if host["platform"] == "darwin":
        require(
            hashed_pins(data)
            == sorted(MAC_HASHES.read_text(encoding="ascii").splitlines()),
            "wheel hashes differ from the release pins",
        )
    return data


def manifest(data):
    return (json.dumps(data, indent=2, sort_keys=True) + "\n").encode("ascii")


def create_new(path, protected):
    require(
        not path.is_symlink() and not path.exists(),
        f"choose a fresh destination: {path}",
    )
    parent = path.parent.resolve(strict=True)
    for base in (ROOT, protected):
        require(
            not any(p.samefile(base) for p in (parent, *parent.parents)),
            f"choose a destination outside {base}",
        )
    path.mkdir(mode=0o700)


def stage(source, kit, lock=None):
    require(
        target()["platform"] != "linux" or lock is not None,
        "Linux staging needs --lock with all site-reviewed pins",
    )
    data = inventory(source, lock)
    create_new(kit, source)
    wheels = kit / "wheelhouse"
    wheels.mkdir(mode=0o700)
    for name, entry in data["wheels"].items():
        with (source / name).open("rb") as src, (wheels / name).open("xb") as dst:
            shutil.copyfileobj(src, dst)
        require(digest(wheels / name) == entry["sha256"], f"copy mismatch: {name}")
    with (kit / "kit.json").open("xb") as out:
        out.write(manifest(data))
    return data


def verify(kit, expected=None):
    require(
        kit.is_dir() and not kit.is_symlink(), "expected the dependency kit directory"
    )
    require(
        {file.name for file in kit.iterdir()} == {"kit.json", "wheelhouse"},
        "unexpected or missing kit entries",
    )
    record = kit / "kit.json"
    require(record.is_file() and not record.is_symlink(), "expected a regular kit.json")
    if expected is not None:
        require(
            re.fullmatch("[0-9a-f]{64}", expected) and digest(record) == expected,
            "kit.json does not match the independent SHA256",
        )
    data = inventory(kit / "wheelhouse")
    actual = hashlib.sha256(manifest(data)).hexdigest()
    require(
        actual == digest(record) and (expected is None or actual == expected),
        "wheel contents, target or requirements differ from kit.json",
    )
    return data


def install(kit, destination, expected):
    require(expected, "provide the approved kit.json SHA256")
    data = verify(kit, expected)
    create_new(destination, kit)
    # Never pass arbitrary text from a lock or manifest to pip. Use only the
    # exact pins and wheel hashes we just reconstructed and checked.
    with tempfile.TemporaryDirectory() as work:
        pins = Path(work) / "requirements.txt"
        pins.write_text("\n".join(hashed_pins(data)) + "\n", encoding="ascii")
        env = {
            "PATH": os.defpath,
            "HOME": work,
            "TMPDIR": work,
            "PIP_CONFIG_FILE": os.devnull,
        }
        options = {"cwd": work, "env": env, "stdin": subprocess.DEVNULL}
        subprocess.run(
            [sys.executable, "-I", "-B", "-m", "venv", str(destination.resolve())],
            check=True,
            **options,
        )
        python = destination.resolve() / "bin" / "python"
        pip = [
            str(python),
            "-I",
            "-B",
            "-m",
            "pip",
            "--isolated",
            "--no-input",
            "--disable-pip-version-check",
            "--no-cache-dir",
        ]
        subprocess.run(
            pip
            + [
                "install",
                "--no-index",
                "--no-deps",
                "--only-binary=:all:",
                "--require-hashes",
                "--find-links",
                (kit / "wheelhouse").resolve().as_uri(),
                "-r",
                str(pins),
            ],
            check=True,
            **options,
        )
        subprocess.run(pip + ["check"], check=True, **options)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    prepare = actions.add_parser("stage", help="copy reviewed wheels into a fresh kit")
    prepare.add_argument("wheels", type=Path)
    prepare.add_argument("kit", type=Path)
    prepare.add_argument(
        "--lock", type=Path, help="full name==version list, required on Linux"
    )
    check = actions.add_parser(
        "verify", help="check kit contents against this project and host"
    )
    check.add_argument("kit", type=Path)
    check.add_argument("--sha256", help="approved kit.json SHA256")
    setup = actions.add_parser(
        "install", help="verify and create a new offline virtual environment"
    )
    setup.add_argument("kit", type=Path)
    setup.add_argument("environment", type=Path)
    setup.add_argument("--sha256", required=True, help="approved kit.json SHA256")
    args = parser.parse_args()
    try:
        if args.action == "stage":
            data = stage(args.wheels, args.kit, args.lock)
        elif args.action == "verify":
            data = verify(args.kit, args.sha256)
        else:
            data = install(args.kit, args.environment, args.sha256)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"STOP: {exc}\n")
    print(f"{args.action} OK ({len(data['wheels'])} wheels)")
    print("kit.json SHA256 ", hashlib.sha256(manifest(data)).hexdigest())


if __name__ == "__main__":
    main()
