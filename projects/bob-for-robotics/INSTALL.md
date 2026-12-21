# Install and verify RoboticsBob

Use the **bob-for-robotics.zip** release asset. The application source, both IBM Bob workspaces, saved replays, drawings, tests and synthetic data are all inside. Browser exercises require no account or internet connection. Python, IBM Bob, third-party wheels, optional engineering tools and a compiler are separate.

| Choose a path | What it does | Requirements |
|---|---|---|
| Browser | Explore, answer questions, print or export a worksheet, review 20 paired shifts | Extracted ZIP and a modern browser with local JavaScript |
| Basic Python | Check the files, replay an observation and audit existing results | Python 3.10 or later with its standard library |
| Operations | Generate new simulated maintenance records and warehouse shifts, run the 25 workflow profiles | CPython 3.12, SQLite and three pinned packages |
| Full simulation | Add arm design, CAD, training, fault runs, connector assembly and the combined benchmark | Reference Mac with Apple silicon, CPython 3.12.13, C++17 and the 77-wheel environment |
| On-premises | Run the same local exercises on controlled equipment with site-managed dependencies | [Disconnected workstation instructions](onprem/README.md) |
| IBM Bob | Use project commands and skills in an approved IDE | [Separate workspace setup](BOB.md) |

## Check the download and open the lab

1. Save the ZIP and `SHA256SUMS` from the same release. Check the complete digest against a trusted copy before running downloaded files. From the download directory run `shasum -a 256 -c SHA256SUMS` on macOS or `sha256sum -c SHA256SUMS` on Linux. In Windows PowerShell use `(Get-FileHash .\bob-for-robotics.zip -Algorithm SHA256).Hash` and compare all 64 characters to the first field of `SHA256SUMS`. The release is unsigned.
2. Extract the entire ZIP to a new, short local path. In Windows use **Extract All**. On macOS double-click the ZIP. On Linux use the file manager or `unzip bob-for-robotics.zip`. Keep both hidden `.bob` directories. A repository checkout uses `projects/bob-for-robotics`.
3. Open [Start Here.html](Start%20Here.html). Choose [the workbook](Workbook.html#observation). During the occlusion, the camera last saw the object on A. Its current location is unknown. Later it appears on B. If local scripts are disabled, use [the written lab](LAB.md) and [worked example](examples/worked-review.md) or ask the administrator for an approved browser.
4. For shared devices, give each user a private extraction. Work with synthetic data. Save exports, environments, logs and new results outside the complete package. Anyone using an IDE that adds files should use a second working copy.

## Start with Python

Open a terminal in `bob-for-robotics`. Use one line at a time. On Windows substitute `py -3.12` for `python3`.

```sh
python3 -I -B roboticsbob.py verify
python3 -I -B roboticsbob.py doctor
python3 -I -B roboticsbob.py lab
python3 -I -B roboticsbob.py audit
```

Every command verifies the extracted inventory. The doctor runs five diagnostic pairs. Missing simulation prerequisites do not block the basic exercises. The lab intentionally holds one set of mixed lidar records. The audit should find **1,000 deliveries, 999 confirmed**. It also recalculates the comparison across 20 pairs. A lower count of missed orders came with slower recovery.

## Operations on a smaller computer

Use a new environment outside the package. This smaller install excludes the 3D arm, assembly and combined demo. Its hash list covers selected CPython 3.12 wheels for Apple silicon macOS, Windows x64 and Linux x86-64 or arm64 with glibc 2.34 or later. Only the Mac runtime was tested. Check that the wheels suit your host. Use the [full guide](onprem/README.md) for site review.

On a connected staging computer matching the destination, collect exactly the required wheels. Use your approved package index or mirror. On Windows use `py -3.12` instead of `python3.12`.

```sh
python3.12 -I -B -m pip download --disable-pip-version-check --only-binary=:all: --no-deps --require-hashes -r distribution/operations-hashes.txt -d ../ops-wheels
```

Bring the approved `ops-wheels` directory alongside the extracted project. On macOS or Linux run the following from `bob-for-robotics`.

```sh
python3.12 -m venv ../ops-env
. ../ops-env/bin/activate
```

In Windows PowerShell create the environment and use its interpreter directly. Replace `python` in the next command block with `& $ops`.

```powershell
py -3.12 -m venv ..\ops-env
$ops = (Resolve-Path ..\ops-env\Scripts\python.exe).Path
```

Then install only the local wheels and run a simulated shift. Run the new output commands once per folder name. Record the printed revision for independent verification.

```sh
python -I -B -m pip --isolated install --disable-pip-version-check --no-index --no-deps --only-binary=:all: --require-hashes --find-links ../ops-wheels -r distribution/operations-hashes.txt
python -I -B -m pip --isolated check
python -I -B roboticsbob.py doctor
cd modules/RoboticsBob
python -E -s -B -m enterprise maintenance ../../../repair-lab
python -E -s -B -m enterprise warehouse ../../../shift-lab --seed 42 --benchmark
python -E -s -B -m enterprise verify ../../../shift-lab
python -E -s -B -m enterprise catalog ../../../workflow-lab
cd ../..
```

Expect `CONSISTENT` and production `HOLD`. Inspect `../repair-lab/maintenance/records.json`, `../shift-lab/warehouse/replay.html` and `../workflow-lab/coverage.csv`. The warehouse run should retain the damaged shipment. Review [the dispatch guide](modules/RoboticsBob/docs/warehouse.md) to interpret failures.

## Full simulation on a Mac

The reference machine uses Apple silicon macOS, system Clang with C++17 and CPython 3.12.13. Check `python3.12 --version` and `/usr/bin/clang++ --version`. Use an approved Python with venv, pip and SQLite. Keep `/usr/sbin` on the Mac PATH for MuJoCo. Reserve several gigabytes for dependencies and outputs. The first install command needs an approved index or mirror. For a disconnected host, use [the wheel kit](onprem/README.md) instead. The Mac hashes apply to a single set of binary builds.

```sh
python3.12 -m venv ../rb-env
../rb-env/bin/python -I -B -m pip install --disable-pip-version-check --only-binary=:all: --no-deps --require-hashes -r distribution/macos-arm64-hashes.txt
../rb-env/bin/python -I -B -m pip check
../rb-env/bin/python -I -B roboticsbob.py doctor
../rb-env/bin/python -I -B roboticsbob.py arm ../my-arm
../rb-env/bin/python -I -B roboticsbob.py enterprise ../my-operations --benchmark
```

Each simulation launches verification automatically. Open `../my-arm/operation/replay.html` and `../my-operations/index.html`. Inspect the exceptions as well as the successes. See [engineering variations](modules/RoboticsBob/docs/quickstart.md), [enterprise commands](modules/RoboticsBob/docs/enterprise.md) and [qualification limits](RELEASE.md). The full Linux stack needs site qualification. Windows users can use browser playback and the basic CLI. The full arm pipeline uses POSIX facilities.

## Troubleshooting

- **Package HOLD.** Read the first named path. An added cache, hidden desktop metadata file, edit, missing file or link can invalidate verification. Retain your working files separately. Extract a new clean copy from the verified ZIP and use `-B`. On macOS, `unzip bob-for-robotics.zip -d clean` lets you work in `clean/bob-for-robotics` without opening Finder.
- **No matching wheel or a hash mismatch.** Check the interpreter, operating system and architecture. Obtain the approved wheel set or use the browser lab while your administrator reviews the mismatch. Keep verification enabled.
- **Run failed or folder already exists.** Preserve the directory. Use a new sibling name under an existing writable parent. Compare the Python patch and package versions with the reference installation. A missing report or a partial run earns no credit.
- **Moving or removing a lab.** Close all open files and deactivate the environment. Retain required evidence under local policy. Remove only your own unneeded extraction and its dedicated environment, or install a new release side by side. Recreate the environment after moving machines.
