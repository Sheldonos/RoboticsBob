"""Assemble a repeatable RoboticsBob ZIP from reviewed Git paths with CPython 3.12."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "projects" / "bob-for-robotics"
INVENTORY = "RELEASE-SHA256SUMS"
OUT = ROOT / "downloads" / "bob-for-robotics.zip"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_files():
    paths = subprocess.check_output(["git", "ls-files", "-z", "--", "."], cwd=PACKAGE)
    paths = {os.fsdecode(p) for p in paths.split(b"\0") if p}
    files = {}
    seen = set()
    for path in sorted(PACKAGE.rglob("*")):
        name = path.relative_to(PACKAGE).as_posix()
        require(not path.is_symlink(), f"Symlink {name}")
        if path.is_dir():
            continue
        require(path.is_file() and name in paths, f"Unexpected file {name}")
        require(not set(path.parts) & {".git", "__pycache__", ".venv", ".ruff_cache"},
                f"Runtime files {name}")
        require(path.suffix.lower() not in {".pyc", ".whl", ".pem", ".key", ".log", ".zip"}
                and not path.name.startswith(".env"), f"Private or build file {name}")
        require(not re.search(r'[\\:*?"<>|\x00-\x1f]', name), f"Unsupported path {name}")
        for part in name.split("/"):
            require(not re.fullmatch(r"(?:con|aux|prn|nul|com\d|lpt\d)(?:\..*)?", part, re.I)
                    and not part.endswith((" ", ".")), f"Windows reserved path {name}")
        require(name.casefold() not in seen, f"Case collision {name}")
        seen.add(name.casefold())
        files[name] = path.read_bytes()
    require(paths == set(files), f"Missing tracked files {paths-set(files)}")
    prefix = "modules/RoboticsBob/"
    for line in files[prefix + "SHA256SUMS"].decode().splitlines():
        digest, name = line.split("  ", 1)
        require(sha(files[prefix + name]) == digest, f"Stale module inventory {name}")
    for name in ("Start Here.html", "Workbook.html", "Study.html", "Guide.html", "roboticsbob.py",
                 "onprem/kit.py", ".bob/custom_modes.yaml", prefix + ".bob/custom_modes.yaml"):
        require(name in files, f"Missing entry point {name}")
    plan = json.loads(files["modules/evidence/enterprise/trial-plan.json"])
    require(plan["inventory_sha256"] == sha(files[prefix + "SHA256SUMS"]), "Stale trial plan")
    require(files["VERSION"].decode().strip() == json.loads(files["registry/provenance.json"])["version"],
            "Version mismatch")
    return files


def archive(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for path, data in sorted(files.items()):
            entry = zipfile.ZipInfo("bob-for-robotics/" + path, (2026, 12, 20, 0, 0, 0))
            entry.create_system = 3
            mode = 0o100755 if path.endswith("/scripts/observe.py") else 0o100644
            entry.external_attr = mode << 16
            z.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return out.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true", help="rewrite inventory, ZIP and checksum files")
    build = parser.parse_args().build
    files = read_files()
    inventory = "".join(f"{sha(data)}  {name}\n" for name, data in sorted(files.items())
                        if name != INVENTORY).encode()
    files[INVENTORY] = inventory
    data = archive(files)
    checksum = sha(data)
    outputs = {
        PACKAGE / INVENTORY: inventory,
        OUT: data,
        ROOT / "SHA256SUMS": f"{checksum}  downloads/{OUT.name}\n".encode(),
        OUT.parent / "SHA256SUMS": f"{checksum}  {OUT.name}\n".encode(),
    }
    for path, expected in outputs.items():
        if build:
            require(not path.is_symlink(), f"Unexpected link {path}")
            path.write_bytes(expected)
        require(path.read_bytes() == expected, f"Stale artifact {path.name}")
    with zipfile.ZipFile(OUT) as z:
        require(z.testzip() is None and len(z.infolist()) == len(files), "ZIP verification failed")
    print(f"{len(files)} files, {len(data)} bytes, SHA-256 {checksum}")


if __name__ == "__main__":
    main()
