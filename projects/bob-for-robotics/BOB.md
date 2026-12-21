# IBM Bob workspaces

IBM Bob is optional. Its use may involve services outside your computer. For a disconnected evaluation, use the browser, Python CLI and staged wheels. This project does not bundle a model, an IBM Bob installer or a hosted account. Check your organization's deployment and data policy before using an IDE, assistant or extension. Keep all optional connectors disabled on a disconnected machine.

Start from a copy of the verified extraction. Two independent folders contain hidden `.bob` directories. Keep both intact. Open only one project at a time and follow its own `AGENTS.md`. Keep a clean copy for `roboticsbob.py` because a saved report changes the file inventory.

## Classroom or shift review

Open **bob-for-robotics**. Select **Robotics evidence · Analyst** and try `/robotics-review`. The human operator runs `python3 -B lab/run.py` and supplies the result. Compare the observations to [the worked review](examples/worked-review.md). Use `/robotics-replay` to challenge a conclusion and `/robotics-handoff` for a draft. The **Robotics evidence · Reviewer** can save a new Markdown file in `reports/`. See [the first shift](DAY_ONE.md).

## Engineering and operations

Open **bob-for-robotics/modules/RoboticsBob** by itself. Select **RoboticsBob**. Check that the module has 24 skills and the 17 commands below. Confirm which commands the client actually displays. If the mode is absent, check the selected directory, hidden files and approved client configuration. You can still run the [local CLI](INSTALL.md).

| Task | Commands | Suggested starting point |
|---|---|---|
| Diagnose simulation exports | `/roboticsbob-start`, `/roboticsbob-match`, `/roboticsbob-inspect`, `/roboticsbob-trace`, `/roboticsbob-reconcile`, `/roboticsbob-compare`, `/roboticsbob-handoff` | Use paired synthetic examples in [the field guide](modules/RoboticsBob/GUIDE.md). |
| Design, evaluate and verify | `/roboticsbob-plan`, `/roboticsbob-demo`, `/roboticsbob-build`, `/roboticsbob-policy`, `/roboticsbob-verify` | Ask which assumptions the two-link arm needs to lift a 10 g cube. Review the [design guide](modules/RoboticsBob/docs/quickstart.md). |
| Simulate operations | `/roboticsbob-enterprise`, `/roboticsbob-maintenance`, `/roboticsbob-warehouse`, `/roboticsbob-assembly`, `/roboticsbob-outcomes` | Ask why 1,000 deliveries resulted in 999 confirmed orders. Use [the operator guide](modules/RoboticsBob/docs/enterprise.md). |

For a new run, activate the appropriate environment in the project terminal first. Review each command and destination. Keep automatic approvals empty. The included MCP entry is disabled by default. No live connection, hardware control, tenant operation or model evaluation is required. The original 18 paired client trials remain unscored. See [trial methodology](modules/RoboticsBob/TRIALS.md) before recording any new observations.
