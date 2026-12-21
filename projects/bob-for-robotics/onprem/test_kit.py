"""Run from the package root via python3.12 -I -B -m unittest discover -s onprem."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import kit


class KitTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="rb kit ")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.wheels = self.root / "wheels"
        self.wheels.mkdir()
        self.target = self.root / "site kit"
        self.env = self.root / "environment"
        self.lock = self.root / "lock"
        self.lock.write_text("rb-example==1.0\n")
        for attr in ("DIRECT", "MAC_LOCK"):
            self.enterContext(patch.object(kit, attr, self.lock))
        self.host = self.enterContext(
            patch.object(kit, "target", return_value={"platform": "darwin"})
        )
        self.wheel = self.wheels / "rb_example-1.0-py3-none-any.whl"
        info = "rb_example-1.0.dist-info/"
        with ZipFile(self.wheel, "w") as wheel:
            wheel.writestr("rb_example.py", "RESULT = 42\n")
            wheel.writestr(
                info + "METADATA",
                "Metadata-Version: 2.1\nName: rb-example\nVersion: 1.0\n",
            )
            wheel.writestr(
                info + "WHEEL",
                "Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
            )
            wheel.writestr(
                info + "RECORD",
                "".join(
                    f"{entry},,\n" for entry in wheel.namelist() + [info + "RECORD"]
                ),
            )

        hashes = self.root / "macos-hashes.txt"
        hashes.write_text(f"rb-example==1.0 --hash=sha256:{kit.digest(self.wheel)}\n")
        self.enterContext(patch.object(kit, "MAC_HASHES", hashes))

    def stage(self):
        kit.stage(self.wheels, self.target)
        return kit.digest(self.target / "kit.json")

    def test_install_tiny_wheel_with_bundled_pip(self):
        revision = self.stage()
        kit.install(self.target, self.env, revision)
        result = subprocess.check_output(
            [
                self.env / "bin/python",
                "-I",
                "-B",
                "-c",
                "import rb_example; print(rb_example.RESULT)",
            ]
        )
        self.assertEqual(result.strip(), b"42")

    def test_pip_uses_only_verified_pins_and_local_files(self):
        revision = self.stage()
        runs = []

        def capture(command, **options):
            runs.append(command)
            self.assertTrue(options["check"])
            self.assertNotIn("PIP_INDEX_URL", options["env"])
            if "install" in command:
                pins = Path(command[command.index("-r") + 1]).read_text()
                self.assertEqual(
                    pins, f"rb-example==1.0 --hash=sha256:{kit.digest(self.wheel)}\n"
                )

        with patch.object(subprocess, "run", side_effect=capture):
            kit.install(self.target, self.env, revision)
        self.assertEqual(len(runs), 3)
        self.assertTrue(
            {
                "--no-index",
                "--no-deps",
                "--only-binary=:all:",
                "--require-hashes",
                "--isolated",
            }.issubset(runs[1])
        )
        self.assertIn((self.target / "wheelhouse").resolve().as_uri(), runs[1])
        self.assertEqual(runs[2][-1], "check")

    def test_tampered_wheel_rejected_before_creating_environment(self):
        revision = self.stage()
        (self.target / "wheelhouse" / self.wheel.name).write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "differ"):
            kit.install(self.target, self.env, revision)
        self.assertFalse(self.env.exists())

    def test_substituted_wheel_rejected_before_staging(self):
        self.wheel.write_bytes(b"substituted")
        with self.assertRaisesRegex(ValueError, "release pins"):
            self.stage()
        self.assertFalse(self.target.exists())

    def test_digest_required_even_if_consistent(self):
        self.stage()
        for digest in (None, "0" * 64):
            with self.assertRaisesRegex(ValueError, "SHA256"):
                kit.install(self.target, self.env, digest)
        self.assertFalse(self.env.exists())

    def test_rewritten_record_and_wrong_target_rejected(self):
        revision = self.stage()
        self.host.return_value = {"platform": "linux"}
        with self.assertRaisesRegex(ValueError, "differ"):
            kit.verify(self.target, revision)
        (self.target / "kit.json").write_text("{}\n")
        with self.assertRaisesRegex(ValueError, "SHA256"):
            kit.verify(self.target, revision)

    def test_missing_duplicate_and_extra_input(self):
        self.lock.write_text("rb-example==1.0\nother==2\n")
        with self.assertRaisesRegex(ValueError, "other==2"):
            self.stage()
        (self.wheels / "rb.example-1.0-py3-none-any.whl").touch()
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.stage()
        (self.wheels / "a.tar.gz").touch()
        with self.assertRaisesRegex(ValueError, "regular"):
            self.stage()
        self.assertFalse(self.target.exists())

    def test_symlinks_and_added_files_rejected(self):
        self.stage()
        wheel = self.target / "wheelhouse" / self.wheel.name
        wheel.unlink()
        wheel.symlink_to(self.wheel)
        with self.assertRaisesRegex(ValueError, "regular"):
            kit.verify(self.target)
        (self.target / "extra").touch()
        with self.assertRaisesRegex(ValueError, "unexpected"):
            kit.verify(self.target)

    def test_never_overwrite_or_write_into_input(self):
        revision = self.stage()
        self.env.mkdir()
        for destination in (self.env, self.target / "new", kit.ROOT / "new"):
            with self.assertRaisesRegex(ValueError, "destination"):
                kit.install(self.target, destination, revision)
        with self.assertRaisesRegex(ValueError, "fresh"):
            self.stage()
        kit.verify(self.target, revision)

    def test_site_lock_and_direct_dependencies(self):
        self.host.return_value = {"platform": "linux"}
        with self.assertRaisesRegex(ValueError, "--lock"):
            self.stage()
        with self.assertRaisesRegex(ValueError, "expected"):
            self.lock.write_text("--extra-index-url anything\n")
            kit.stage(self.wheels, self.target, self.lock)
        site = self.root / "site.lock"
        site.write_text("rb-example==1.0\n")
        self.lock.write_text("rb-example==2.0\n")
        with self.assertRaisesRegex(ValueError, "requirement"):
            kit.stage(self.wheels, self.target, site)
        self.lock.write_text("rb-example==1.0\n")
        kit.stage(self.wheels, self.target, site)
        kit.verify(self.target)


if __name__ == "__main__":
    unittest.main()
