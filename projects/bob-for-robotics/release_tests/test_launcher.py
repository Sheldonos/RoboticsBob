"""Run from the extracted project using python -I -B -m unittest discover -s release_tests."""

import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

script = Path(__file__).resolve().parents[1] / "roboticsbob.py"
spec = importlib.util.spec_from_file_location("roboticsbob", script)
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)


class Extraction(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.outside = Path(temp.name).resolve()
        self.root = self.outside / "fresh extraction"
        self.file = self.root / ".bob" / "one example.txt"
        self.file.parent.mkdir(parents=True)
        self.file.write_bytes(b"synthetic\n")
        self.inventory = self.root / app.INVENTORY
        self.line = f"{app.digest(self.file)}  .bob/one example.txt\n"
        self.inventory.write_text(self.line, encoding="utf-8")

    def test_hidden_files_and_spaces(self):
        self.assertEqual(app.verify(self.root), (1, app.digest(self.inventory)))

    def test_changed_or_missing(self):
        self.file.write_bytes(b"altered\n")
        with self.assertRaisesRegex(ValueError, "Changed file"):
            app.verify(self.root)
        self.file.unlink()
        with self.assertRaisesRegex(ValueError, "Missing file"):
            app.verify(self.root)

    def test_extra_entries(self):
        extra = self.root / ".DS_Store"
        extra.touch()
        with self.assertRaisesRegex(ValueError, "DS_Store"):
            app.verify(self.root)
        extra.unlink()
        extra.mkdir()
        with self.assertRaisesRegex(ValueError, "Unexpected folder"):
            app.verify(self.root)

    def test_bad_inventory(self):
        for text in (
            "",
            "x",
            self.line * 2,
            self.line.replace(".bob", ".."),
            self.line.replace(".bob", "/tmp"),
            self.line.replace(".bob", "./.bob"),
            self.line.replace("/", "\\"),
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.inventory.write_text(text, encoding="utf-8")
                app.verify(self.root)
        self.inventory.unlink()
        with self.assertRaisesRegex(ValueError, "Missing RELEASE"):
            app.verify(self.root)

    def test_no_exercise_if_package_changed(self):
        self.file.write_bytes(b"change")
        with patch.object(app, "ROOT", self.root), patch.object(app, "local") as execute:
            with contextlib.redirect_stderr(io.StringIO()) as output:
                self.assertEqual(app.main(["lab"]), 2)
            self.assertIn("fresh", output.getvalue())
            execute.assert_not_called()

    def test_destination(self):
        path = self.outside / "new report"
        self.assertEqual(app.destination(self.root, path), path)
        self.assertFalse(path.exists())
        for invalid in (self.root, self.file, self.root / "new", self.file.parent / "new"):
            with self.subTest(path=invalid), self.assertRaises(ValueError):
                app.destination(self.root, invalid)

    def test_package_and_destination_reject_link_aliases(self):
        alias = self.outside / "alias"
        try:
            alias.symlink_to(self.root, target_is_directory=True)
        except OSError as error:
            self.skipTest(f"Symlink creation unavailable on this host: {error}")
        with self.assertRaises(ValueError):
            app.destination(self.root, alias / "nested")
        (self.root / "nested").symlink_to(self.outside, target_is_directory=True)
        with self.assertRaises(ValueError):
            app.verify(self.root)


class Examples(unittest.TestCase):
    def test_exercises(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            app.lab()
        for expected in ("unknown", "run_27", "run_28", "REVIEW", "HOLD"):
            self.assertIn(expected, output.getvalue())

    def test_warehouse_readback(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            app.audit(app.ROOT / "modules/demonstrations")
        for expected in ("999 confirmed", "O-1000", "damage-hold", "120.65", "26.05", "+11.25"):
            self.assertIn(expected, output.getvalue())

    def test_warehouse_rejects_incomplete_pairs(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            (folder / "benchmark").mkdir()
            (folder / "warehouse").mkdir()
            source = app.ROOT / "modules/demonstrations"
            for path in ("kpis.json", "warehouse/orders.csv", "benchmark/summary.json"):
                (folder / path).write_bytes((source / path).read_bytes())
            (folder / "benchmark/shifts.json").write_bytes(b"[]")
            with (
                contextlib.redirect_stdout(io.StringIO()),
                self.assertRaisesRegex(ValueError, "Incomplete"),
            ):
                app.audit(folder)

    def test_doctor_optional_dependencies(self):
        with (
            patch.object(app.metadata, "version", side_effect=app.metadata.PackageNotFoundError),
            contextlib.redirect_stdout(io.StringIO()) as output,
        ):
            app.doctor()
        self.assertIn("Five diagnostic pairs passed", output.getvalue())
        self.assertIn("operations.lock", output.getvalue())
        self.assertIn("cryptography", output.getvalue())

    def test_operations_pins_are_sufficient_for_their_tier(self):
        pins = dict(
            line.split("==")
            for line in (app.ROOT / "distribution/operations.lock").read_text().splitlines()
        )
        with patch.object(app.metadata, "version", side_effect=pins.get):
            full, light = app.prerequisites(), app.prerequisites(operations=True)
        self.assertTrue(any("package version" in need for need in full))
        self.assertFalse(any("package version" in need for need in light))

    def test_simulation_rechecks_the_revision(self):
        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(app, "prerequisites", return_value=[]),
        ):
            folder = Path(temp).resolve() / "new operations"
            first = {"revision": "a" * 64}
            changed = {"revision": "b" * 64}
            with (
                patch.object(
                    app, "local", side_effect=[json.dumps(first), json.dumps(changed)]
                ) as run,
                contextlib.redirect_stdout(io.StringIO()),
                self.assertRaisesRegex(ValueError, "receipt differs"),
            ):
                app.simulate("enterprise", folder, True)
            self.assertEqual(
                run.call_args_list[0].args, ("-m", "enterprise", "demo", str(folder), "--benchmark")
            )
            self.assertEqual(
                run.call_args.args,
                ("-m", "enterprise", "verify", str(folder), "--revision", first["revision"]),
            )

    def test_block_missing_environment_before_writing(self):
        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(app, "prerequisites", return_value=["python"]),
        ):
            folder = Path(temp) / "unused"
            with self.assertRaisesRegex(ValueError, "Needs"):
                app.simulate("arm", folder)
            self.assertFalse(folder.exists())


if __name__ == "__main__":
    unittest.main()
