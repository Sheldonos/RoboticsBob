# RoboticsBob

Build a simulated robot arm, follow a repair from alert to inspection, or find the unconfirmed order in a 1,000-delivery warehouse shift. RoboticsBob includes interactive replays, practice cases, the source code and the records behind each result.

**[Download the complete ZIP](https://github.com/Sheldonos/RoboticsBob/releases/download/v3.2.0-alpha.1/bob-for-robotics.zip)** · [Checksum](https://github.com/Sheldonos/RoboticsBob/releases/download/v3.2.0-alpha.1/SHA256SUMS) · [Release notes](projects/bob-for-robotics/RELEASE.md) · [On-premises setup](projects/bob-for-robotics/onprem/README.md)

1. [Verify the ZIP](projects/bob-for-robotics/INSTALL.md) and extract it. Keep both hidden `.bob` folders. A Git checkout starts in `projects/bob-for-robotics`.
2. Open **Start Here.html** locally in a browser. Choose an exercise or go straight to the lab. Playback, the workbook and the research view work offline without Python, IBM Bob, a server, an account or a robot.
3. To run fresh simulations, follow the [installation guide](projects/bob-for-robotics/INSTALL.md). Select the smallest environment for your task.

![RoboticsBob start page with the PicoSCARA diagram and audience paths](docs/start.png)

## Choose a starting point

| Audience | Try this after extraction | What to look for |
|---|---|---|
| Students and teachers | Open `Workbook.html` and choose the observation case. | Identify where the camera lost sight of the object. Check both answers and print or save a worksheet. |
| Workers and supervisors | Open `modules/Start.html` and select maintenance. | Trace a repeated alert and a failed repair. Use the [shift handoff](projects/bob-for-robotics/templates/shift-handoff.md). |
| Engineers and developers | Open `modules/Engineering.html`. | Compare two arm designs, CAD files, mock controls and fault replays. [Build a variation](projects/bob-for-robotics/modules/RoboticsBob/docs/quickstart.md). |
| Researchers | Open `Study.html`. | Compare 18 measures across 20 paired shifts. Filter seeds and export the selected [records](projects/bob-for-robotics/modules/demonstrations/benchmark/paired.csv). |
| Government, institutional and IT teams | Open `Guide.html` and choose **Disconnected workstation**. | Review the [Mac dependency inventory](projects/bob-for-robotics/distribution/macos-arm64.cdx.json), stage a wheel kit and repeat the acceptance checks on a site-managed workstation. |

## Run the included checks

From `bob-for-robotics`, run the following with Python 3.10 or later. On Windows use `py -3.12` in place of `python3`.

```sh
python3 -I -B roboticsbob.py verify
python3 -I -B roboticsbob.py doctor
python3 -I -B roboticsbob.py lab
python3 -I -B roboticsbob.py audit
```

The first exercise checks a camera observation and two lidar exports. The audit independently counts **1,000 simulated deliveries and 999 confirmations**. The missing confirmation is intentional.

For new runs, the three-package operations profile covers maintenance, warehouse dispatch and workflow evidence. The full environment adds CAD, training, assembly and engineering simulation. The tested full platform is Apple silicon macOS with CPython 3.12.13 and C++17. System tools and third-party dependencies are installed separately. Linux and Windows have not been runtime-qualified. The [OpenShift example](projects/bob-for-robotics/modules/RoboticsBob/docs/openshift.md) is a template.

## Explore the full project

- [IBM Bob setup](projects/bob-for-robotics/BOB.md) covers the two independent workspaces, including 24 skills and 17 commands in the engineering module. The client and model access are optional and separate.
- [Enterprise simulations](projects/bob-for-robotics/modules/RoboticsBob/docs/enterprise.md) include maintenance, warehouse and assembly. Another 22 profiles test shared decision rules. [All 25 profiles](projects/bob-for-robotics/modules/demonstrations/coverage.csv)
- [Engineering source](projects/bob-for-robotics/modules/RoboticsBob) · [Integration inventory](projects/bob-for-robotics/modules/RoboticsBob/integrations/audit.csv) · [Regression record](projects/bob-for-robotics/modules/evidence/enterprise/tests.json) · [Rebuild the ZIP](tools/README.md)

**3.2.0-alpha.1 is an independent simulation release.** It retains the 3.1 enterprise and 3.0 engineering engines. All included scenarios use synthetic data. Live integrations, authenticated IBM Bob evaluations, restricted-data handling, physical operation, fabrication and production use remain unqualified. There is no IBM certification or government authorization.

The [MIT license](projects/bob-for-robotics/modules/RoboticsBob/LICENSE) covers project-owner code. Read the [scope notice](projects/bob-for-robotics/modules/RoboticsBob/NOTICE.md) for other materials.
