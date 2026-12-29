"""Opt-in local MCP server for IBM Bob. Runs the bounded enterprise simulations and reads results.

Adds four tools to the eight read-only engineering tools. A caller chooses a listed workflow
and a seed. The operator chooses the results directory when the server starts. No tool accepts
a path, a command or a device target.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import server
from enterprise.suite import BASE, verify
from rb.bob import EngineeringSession
from rb.common import read, require

WORKFLOWS = {
    "maintenance": "Conveyor inspection, repair and verified closure",
    "warehouse": "One 1,000-order shift under fixed and adaptive dispatch",
    "assembly": "Simulated grasp, retry and connector seating",
    "benchmark": "20 paired warehouse shifts using seeds from seed+1000 to seed+1019",
}
NAME = re.compile(r"(maintenance|warehouse|assembly|benchmark)-s(\d{1,10})-(\d{3})")
SEEDS = 2**30
MAX_RUNS = 100
# IBM Bob waits 60 seconds for a tool by default. Stop first and report a clear hold.
TIMEOUT_S = 50
KPIS = (
    "attempted",
    "completed",
    "verified",
    "unverified_completions",
    "failures",
    "recovered",
    "interventions",
    "defects",
    "downtime_s",
    "cost_usd",
    "cost_per_verified_usd",
)
SHIFT = (
    "verified",
    "late_per_1000",
    "missed_per_1000",
    "mean_recovery_s",
    "p95_wait_s",
    "cost_per_verified_usd",
)
LIMITS = {
    "environment": "offline-simulation",
    "physical_authorized": False,
    "production_release": "HOLD",
}


def tool(name, description, properties, read_only=True):
    return {
        "name": "roboticsbob_" + name,
        "description": description,
        "annotations": {
            "readOnlyHint": read_only,
            "destructiveHint": False,
            "idempotentHint": read_only,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "properties": properties,
            "required": list(properties),
            "additionalProperties": False,
        },
    }


RUN = {
    "type": "string",
    "pattern": f"^{NAME.pattern}$",
    "description": "Run name returned by roboticsbob_run_simulation or roboticsbob_list_runs",
}
TOOLS = [
    tool(
        "run_simulation",
        "Run one offline synthetic simulation and save it as a new run. It takes up to "
        f"{TIMEOUT_S} seconds, never overwrites a run and never contacts equipment. "
        + " ".join(f"{k}: {v}." for k, v in WORKFLOWS.items()),
        {
            "workflow": {"type": "string", "enum": list(WORKFLOWS)},
            "seed": {
                "type": "integer",
                "minimum": 0,
                "maximum": SEEDS - 1,
                "description": "Scenario seed. The documented examples use 42.",
            },
        },
        read_only=False,
    ),
    tool(
        "list_runs",
        "List saved simulation runs. An unfinished run has no manifest and is not evidence.",
        {},
    ),
    tool(
        "read_run",
        "Check one saved run, then return its measures, baseline comparison and open issues.",
        {"run": RUN},
    ),
    tool(
        "verify_run",
        "Check one saved run against the revision recorded when it finished.",
        {
            "run": RUN,
            "revision": {
                "type": "string",
                "pattern": "^[0-9a-f]{64}$",
                "description": "Revision kept from the original run, not one read back now",
            },
        },
    ),
]
NAMES = {t["name"]: t for t in TOOLS}


class Hold(ValueError):
    """A refusal whose message is safe and useful to show the user."""


def results_directory(path):
    path = Path(path)
    require(path.is_absolute(), "use an absolute results directory")
    require(not path.is_symlink(), "results directory cannot be a symlink")
    # Runs inside the package would change its verified inventory.
    package = BASE.parents[1] if BASE.parent.name == "modules" else BASE
    require(
        not path.resolve().is_relative_to(package), "use a directory outside the package"
    )
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path.resolve()


def pick(row, keys):
    return {k: row[k] for k in keys if k in row}


def comparison(before, after):
    return {
        k: {"fixed": before[k], "adaptive": after[k]}
        for k in SHIFT
        if k in before and k in after
    }


def findings(out, mode):
    """Report the measured result beside its known shortfall."""
    if mode == "benchmark":
        s = read(out / "benchmark/summary.json")
        rows = s["mean_per_shift"]
        return {
            "pairs": s["pairs"],
            "rejected_seeds": s["rejected_seeds"],
            "guardrails_accepted": s["guardrails_accepted"],
            "mean_per_shift": {
                k: rows[k]
                and {
                    "fixed": rows[k]["baseline"],
                    "adaptive": rows[k]["adaptive"],
                    "change": rows[k]["delta"],
                    "shifts_lower": rows[k]["lower"],
                    "shifts_higher": rows[k]["higher"],
                }
                for k in SHIFT
            },
        }
    s = read(out / mode / "summary.json")
    if mode == "warehouse":
        return {
            "guardrails": s["guardrails"],
            "comparison": comparison(s["baseline_metrics"], s["metrics"]),
        }
    if mode == "maintenance":
        d = read(out / "maintenance/detector-comparison.json")
        m = d["methods"]["conditioned"]
        return {
            **pick(
                s,
                (
                    "verified_closures",
                    "failed_reinspections",
                    "stale_readings_rejected",
                    "duplicate_orders_prevented",
                ),
            ),
            "detector": {
                "false_alarm_pct": round(100 * m["evaluation_false_alarm_rate"], 3),
                "false_alarm_limit_pct": d["calibration_budget_pct"],
                "recall_pct": round(100 * m["evaluation_recall"], 3),
                "limit_met": m["frozen_budget_met"],
            },
        }
    return {
        "quality": s["quality"],
        "recovery": pick(s["recovery"], ("passed", "total")),
    }


class SimulationSession(EngineeringSession):
    def __init__(self, results, timeout=TIMEOUT_S):
        super().__init__()
        self.results = results_directory(results)
        self.timeout = timeout

    def names(self):
        return sorted(p.name for p in self.results.iterdir() if NAME.fullmatch(p.name))

    def locate(self, name):
        if type(name) is not str or not NAME.fullmatch(name):
            raise Hold("Use a run name from roboticsbob_list_runs.")
        out = self.results / name
        if out.is_symlink() or not out.is_dir():
            raise Hold("No saved run has that name. Use roboticsbob_list_runs.")
        if not (out / "manifest.json").is_file():
            raise Hold("That run did not finish. Keep it for diagnosis and start a new run.")
        return out

    def checked(self, name, revision=None):
        out = self.locate(name)
        try:
            result = verify(out, revision)
        except (ValueError, KeyError, TypeError, OSError, IndexError) as exc:
            raise Hold(
                "The saved files, the package version or the supplied revision do not match. "
                "Do not use this run as evidence. Start a new run."
            ) from exc
        if result["mode"] != NAME.fullmatch(name)[1]:
            raise Hold("The run name does not match its saved workflow.")
        return out, result

    def run_simulation(self, workflow, seed):
        if type(workflow) is not str or workflow not in WORKFLOWS:
            raise Hold("Choose a workflow: " + ", ".join(WORKFLOWS) + ".")
        if type(seed) is not int or not 0 <= seed < SEEDS:
            raise Hold(f"Use a whole-number seed from 0 to {SEEDS - 1}.")
        used = self.names()
        if len(used) >= MAX_RUNS:
            raise Hold(
                f"The results directory holds {MAX_RUNS} runs. Ask the operator to archive some."
            )
        prefix = f"{workflow}-s{seed}-"
        last = max((int(NAME.fullmatch(n)[3]) for n in used if n.startswith(prefix)), default=0)
        if last >= 999:
            raise Hold("This workflow and seed has no run numbers left. Use another seed.")
        name = f"{prefix}{last + 1:03}"
        # A separate process keeps simulation output away from the protocol stream.
        argv = [sys.executable, "-B", "-m", "enterprise", workflow]
        argv += [str(self.results / name), "--seed", str(seed)]
        try:
            code = subprocess.run(
                argv,
                cwd=BASE,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=self.timeout,
            ).returncode
        except subprocess.TimeoutExpired as exc:
            raise Hold(
                f"{name} stopped after {self.timeout} seconds and is unfinished. "
                "Run the documented command in a terminal instead."
            ) from exc
        if code:
            raise Hold(f"{name} failed and is not evidence. Ask the operator to check it.")
        return self.read_run(name)

    def list_runs(self):
        rows = []
        for name in self.names():
            workflow, seed, _ = NAME.fullmatch(name).groups()
            done = (self.results / name / "manifest.json").is_file()
            rows.append(
                {
                    "run": name,
                    "workflow": workflow,
                    "seed": int(seed),
                    "state": "finished, not checked" if done else "unfinished",
                }
            )
        return {"runs": rows, "limits": LIMITS}

    def read_run(self, run):
        out, result = self.checked(run)
        report = read(out / "report.json")
        mode = result["mode"]
        kpis = report["kpis"].get(mode)
        return {
            "run": run,
            "status": result["status"],
            "revision": result["revision"],
            "workflow": mode,
            "seed": report["seed"],
            "measures": pick(kpis, KPIS) if kpis else None,
            "findings": findings(out, mode),
            "open_issues": result["issues"],
            "limits": LIMITS,
        }

    def verify_run(self, run, revision):
        if type(revision) is not str or not re.fullmatch("[0-9a-f]{64}", revision):
            raise Hold("Supply the 64-character revision recorded when the run finished.")
        _, result = self.checked(run, revision)
        return {
            "run": run,
            "status": result["status"],
            "revision": result["revision"],
            "files_checked": result["files"],
            "limits": LIMITS,
        }

    def call(self, params):
        try:
            args = params.get("arguments", {})
            item = NAMES[params["name"]]
            if (
                set(params) - {"name", "arguments", "_meta"}
                or type(args) is not dict
                or set(args) != set(item["inputSchema"]["required"])
            ):
                raise Hold("Supply exactly the inputs listed for this tool.")
            packet = getattr(self, params["name"].removeprefix("roboticsbob_"))(**args)
        except Hold as exc:
            return {"isError": True, "content": [{"type": "text", "text": f"HOLD. {exc}"}]}
        except (ValueError, KeyError, TypeError, OSError):
            text = "HOLD. The run could not be read. Do not use it as evidence."
            return {"isError": True, "content": [{"type": "text", "text": text}]}
        return {
            "isError": False,
            "structuredContent": packet,
            "content": [{"type": "text", "text": json.dumps(packet, allow_nan=False)}],
        }

    def reply(self, req):
        if (
            type(req) is dict
            and req.get("jsonrpc") == "2.0"
            and self.state == "ready"
            and type(req.get("id")) in (str, int)
            and req.get("method") == "tools/call"
            and type(req.get("params")) is dict
            and type(req["params"].get("name")) is str
            and req["params"]["name"] in NAMES
        ):
            result = self.call(req["params"])
            return {"jsonrpc": "2.0", "id": req["id"], "result": result}
        response = super().reply(req)
        if response and "tools" in response.get("result", {}):
            response["result"]["tools"].extend(TOOLS)
        return response


def config(results):
    return {
        "mcpServers": {
            "roboticsbob-simulation": {
                "command": sys.executable,
                "args": ["-B", str(Path(__file__).resolve()), "--results", str(results)],
                "alwaysAllow": [],
                "disabled": True,
            }
        }
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--config", action="store_true", help="print a disabled Bob entry")
    a = ap.parse_args()
    try:
        folder = results_directory(a.results)
    except (ValueError, OSError) as exc:
        ap.error(str(exc))
    if a.config:
        print(json.dumps(config(folder), indent=2))
    else:
        server.serve(SimulationSession(folder))
