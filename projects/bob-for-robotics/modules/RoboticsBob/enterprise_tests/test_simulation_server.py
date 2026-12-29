"""Exercise the opt-in simulation tools through the real stdio server and in process."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import simulation_server as sim
from rb.bob import TOOLS as ENGINEERING
from server import TOOLS as DIAGNOSTIC

ENTRY = sim.BASE / "simulation_server.py"


def rpc(method, n=None, params=None):
    row = {"jsonrpc": "2.0", "method": method, "params": params or {}}
    return row if n is None else {**row, "id": n}


def call(n, name, **args):
    return rpc("tools/call", n, {"name": "roboticsbob_" + name, "arguments": args})


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name).resolve() / "results"

    def session(self, **kw):
        s = sim.SimulationSession(self.out, **kw)
        s.reply(rpc("initialize", 1, {"protocolVersion": "2025-06-18"}))
        s.reply(rpc("notifications/initialized"))
        return s

    def ask(self, s, name, **args):
        return s.reply(call(9, name, **args))["result"]

    def held(self, s, name, **args):
        result = self.ask(s, name, **args)
        self.assertIs(result["isError"], True, result)
        self.assertNotIn("structuredContent", result)
        self.assertTrue(result["content"][0]["text"].startswith("HOLD. "))
        self.assertNotIn(str(self.out), result["content"][0]["text"])
        return result["content"][0]["text"]


class Transport(Base):
    def test_stdio_run_read_and_verify(self):
        rows = [
            rpc("initialize", 1, {"protocolVersion": "2025-06-18"}),
            rpc("notifications/initialized"),
            rpc("tools/list", 2),
            call(3, "run_simulation", workflow="maintenance", seed=42),
            call(4, "read_run", run="maintenance-s42-001"),
            call(5, "list_runs"),
            call(6, "design", goal="arm to pick and place a 10 g cube"),
            call(7, "motion"),
        ]
        done = subprocess.run(
            [sys.executable, "-B", str(ENTRY), "--results", str(self.out)],
            cwd=self.out.parent,
            input="".join(json.dumps(r) + "\n" for r in rows),
            text=True,
            capture_output=True,
            timeout=60,
            check=True,
        )
        got = {r["id"]: r for r in map(json.loads, done.stdout.splitlines())}
        self.assertEqual(set(got), {1, 2, 3, 4, 5, 6, 7})
        names = [t["name"] for t in got[2]["result"]["tools"]]
        self.assertEqual(len(names), 12)
        self.assertEqual(
            set(names), {*DIAGNOSTIC, *(t["name"] for t in ENGINEERING), *sim.NAMES}
        )
        ran = got[3]["result"]["structuredContent"]
        self.assertEqual(json.loads(got[3]["result"]["content"][0]["text"]), ran)
        self.assertEqual(ran, got[4]["result"]["structuredContent"])
        self.assertEqual(ran["status"], "CONSISTENT")
        self.assertIs(ran["limits"]["physical_authorized"], False)
        self.assertEqual(ran["limits"]["production_release"], "HOLD")
        self.assertEqual(
            got[5]["result"]["structuredContent"]["runs"][0]["run"], ran["run"]
        )
        self.assertIs(got[6]["result"]["isError"], False)
        self.assertIn("error", got[7])

    def test_disabled_configuration(self):
        argv = [sys.executable, "-B", str(ENTRY), "--config", "--results", str(self.out)]
        done = subprocess.run(argv, text=True, capture_output=True, check=True, timeout=60)
        row = json.loads(done.stdout)["mcpServers"]["roboticsbob-simulation"]
        self.assertIs(row["disabled"], True)
        self.assertEqual(row["alwaysAllow"], [])


class Boundaries(Base):
    def test_annotations_and_schemas(self):
        for t in sim.TOOLS:
            self.assertIs(t["inputSchema"]["additionalProperties"], False)
            self.assertIs(t["annotations"]["destructiveHint"], False)
            self.assertIs(
                t["annotations"]["readOnlyHint"],
                t["name"] != "roboticsbob_run_simulation",
            )

    def test_calls_need_an_initialized_session(self):
        s = sim.SimulationSession(self.out)
        self.assertEqual(s.reply(call(1, "list_runs"))["error"]["code"], -32002)

    def test_results_must_stay_outside_the_package(self):
        link = self.out.parent / "link"
        link.symlink_to(self.out.parent)
        inside = [sim.BASE / "reports/x"]
        if sim.BASE.parent.name == "modules":  # full package, not the source folder alone
            inside.append(sim.BASE.parent / "x")
        for bad in (*inside, Path("relative"), link):
            with self.assertRaises(ValueError):
                sim.results_directory(bad)
        self.assertFalse((sim.BASE / "reports/x").exists())

    def test_bad_inputs_start_nothing(self):
        s = self.session()
        with mock.patch.object(sim.subprocess, "run") as run:
            for args in (
                {"workflow": "demo", "seed": 42},
                {"workflow": "warehouse; ls", "seed": 42},
                {"workflow": ["warehouse"], "seed": 42},
                {"workflow": "warehouse", "seed": -1},
                {"workflow": "warehouse", "seed": 2**30},
                {"workflow": "warehouse", "seed": True},
                {"workflow": "warehouse", "seed": "42"},
                {"workflow": "warehouse"},
                {"workflow": "warehouse", "seed": 42, "out": "/tmp/x"},
            ):
                self.held(s, "run_simulation", **args)
            run.assert_not_called()

    def test_run_names_cannot_leave_the_results_directory(self):
        s = self.session()
        (self.out / "warehouse-s1-001").symlink_to(self.out.parent)
        for bad in ("../x", "/etc", "warehouse-s1-001/..", "warehouse-s1-001", "", 7, None):
            self.held(s, "read_run", run=bad)
            self.held(s, "verify_run", run=bad, revision="0" * 64)

    def test_timeout_and_failure_are_not_evidence(self):
        s = self.session(timeout=0.01)
        self.assertIn("unfinished", self.held(s, "run_simulation", workflow="warehouse", seed=1))
        s = self.session()
        with mock.patch.object(sim.subprocess, "run") as run:
            run.return_value.returncode = 2
            self.assertIn("failed", self.held(s, "run_simulation", workflow="warehouse", seed=2))

    def test_unfinished_run_is_listed_and_held(self):
        s = self.session()
        (self.out / "assembly-s3-001").mkdir()
        (self.out / "notes").mkdir()
        runs = self.ask(s, "list_runs")["structuredContent"]["runs"]
        self.assertEqual([(r["run"], r["state"]) for r in runs], [("assembly-s3-001", "unfinished")])
        self.assertIn("did not finish", self.held(s, "read_run", run="assembly-s3-001"))

    def test_run_limit(self):
        s = self.session()
        with mock.patch.object(sim, "MAX_RUNS", 1), mock.patch.object(sim.subprocess, "run") as run:
            (self.out / "assembly-s3-001").mkdir()
            self.held(s, "run_simulation", workflow="assembly", seed=3)
            run.assert_not_called()


class Results(Base):
    def test_repeat_change_and_revision(self):
        s = self.session()
        a = self.ask(s, "run_simulation", workflow="warehouse", seed=7)["structuredContent"]
        b = self.ask(s, "run_simulation", workflow="warehouse", seed=7)["structuredContent"]
        self.assertEqual([a["run"], b["run"]], ["warehouse-s7-001", "warehouse-s7-002"])
        for key in ("measures", "findings", "open_issues"):
            self.assertEqual(a[key], b[key])
        saved = json.loads((self.out / a["run"] / "warehouse/summary.json").read_text())
        for key, row in a["findings"]["comparison"].items():
            self.assertEqual(row["fixed"], saved["baseline_metrics"][key])
            self.assertEqual(row["adaptive"], saved["metrics"][key])
        good = self.ask(s, "verify_run", run=a["run"], revision=a["revision"])
        self.assertEqual(good["structuredContent"]["status"], "CONSISTENT")
        self.held(s, "verify_run", run=a["run"], revision="0" * 64)
        self.held(s, "verify_run", run=a["run"], revision="latest")
        with (self.out / a["run"] / "warehouse/orders.csv").open("a") as f:
            f.write("changed\n")
        self.held(s, "read_run", run=a["run"])
        self.held(s, "verify_run", run=a["run"], revision=a["revision"])
        # A copied run cannot pass as a different workflow.
        (self.out / b["run"]).rename(self.out / "assembly-s7-001")
        self.held(s, "read_run", run="assembly-s7-001")

    def test_shortfalls_are_reported(self):
        s = self.session()
        m = self.ask(s, "run_simulation", workflow="maintenance", seed=42)["structuredContent"]
        self.assertIs(m["findings"]["detector"]["limit_met"], False)
        self.assertEqual(m["findings"]["detector"]["false_alarm_pct"], 1.6)
        self.assertEqual(m["open_issues"][0]["area"], "maintenance")
        b = self.ask(s, "run_simulation", workflow="benchmark", seed=42)["structuredContent"]
        recovery = b["findings"]["mean_per_shift"]["mean_recovery_s"]
        self.assertEqual((recovery["change"], recovery["shifts_higher"]), (11.25, 3))
        self.assertEqual(b["open_issues"][0]["reason"], "Mean recovery time increased")

    def test_assembly_keeps_the_assisted_retry(self):
        s = self.session()
        a = self.ask(s, "run_simulation", workflow="assembly", seed=42)["structuredContent"]
        self.assertIs(a["findings"]["quality"]["autonomous_kit"], False)
        self.assertEqual(a["open_issues"][0]["reason"], "Assisted retry required")


if __name__ == "__main__":
    unittest.main()
