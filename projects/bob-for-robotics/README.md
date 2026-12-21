# RoboticsBob 3.2.0-alpha.1

Open **[Start Here.html](Start%20Here.html)** in your browser after extracting the entire ZIP. Keep both hidden `.bob` directories. Use the saved cases without installing software. Use the [setup guide](INSTALL.md) for new runs.

| Start with | What you can do |
|---|---|
| [Workbook](Workbook.html) | Complete five practice cases. Check, print or export a response. |
| [Operations lab](modules/Start.html) | Review repairs, fleet dispatch, assembly, costs, 25 profiles and the evidence behind each result. |
| [Engineering desk](modules/Engineering.html) | Compare two arm designs and inspect CAD, simulated controls, training and faults. |
| [Warehouse study](Study.html) | Explore and export 18 measures for 20 pairs of simulated shifts. |
| [Offline handbook](Guide.html) | Search 27 chapters, from setup to engineering details. |
| [Disconnected workstation guide](onprem/README.md) | Stage dependencies, install offline and verify local results. |
| [IBM Bob guide](BOB.md) | Open this folder for the evidence exercise or `modules/RoboticsBob` for the engineering and operations mode. |

From this folder try `python3 -I -B roboticsbob.py lab` and `python3 -I -B roboticsbob.py audit` with Python 3.10 or later. These commands verify the full package before starting. Use fresh sibling folders for output. Keep a separate working copy for notes and IDE changes.

**Simulation only.** See [release limits](RELEASE.md), [MIT license](modules/RoboticsBob/LICENSE) and [scope notice](modules/RoboticsBob/NOTICE.md). This independent project has no physical or production authorization.

## Original robotics evidence lab

[First shift · Robotics observer](DAY_ONE.md) · [Handoff form](templates/shift-handoff.md)

Which tray has the most recent supported sighting?

Order observations by time, retain the occluded interval and distinguish a last-known location from a current observation.

## First run

1. Open [the searchable guide](static/index.html) locally or follow [the lab](LAB.md). Keep the hidden `.bob/` folder. From the extracted project root run `python3 -B lab/run.py` with Python 3.12.
2. Compare the result with [the worked review](examples/worked-review.md). The last sighting before occlusion is on tray A. The later observation supports tray B. Neither observation explains the intervening movement.
3. In IBM Bob open this project root. Select **Robotics evidence · Analyst** and enter `/robotics-review`. The operator runs the terminal check. Paste the observed result for review. Select **Robotics evidence · Reviewer** to save a new Markdown file in `reports/`.

- [/robotics-review](workflows/robotics-review.md) · Compare sources and explain the decision.
- [/robotics-replay](workflows/robotics-replay.md) · Check an independent result and isolate the first mismatch.
- [/robotics-handoff](workflows/robotics-handoff.md) · Prepare a draft for the robotics engineer.

[Prompts](PROMPT_LIBRARY.md) · [Decision record](templates/review.md) · [Connected pilot](CONNECTED_PILOT.md) · [Sources](SOURCES.md)

## Included modules

The root commands review local evidence. Open a module in its own window for its original modes and deeper workflows. Follow its setup instructions before enabling any optional tool. The root lab needs no account.

| Module | Local starting point |
| --- | --- |
| [RoboticsBob object tracking under occlusion](modules/RoboticsBob/README.md) | `python3 -B lab/run.py --case RoboticsBob` |

Independent project · Experimental · Local exercises only. IBM extensions and site approvals are separate. For an optional loopback presentation run `python3 server.py` and open the printed address.
