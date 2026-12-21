# RoboticsBob on a disconnected workstation

Use this guide for a lab, school or agency that wants the Python simulations on a locally managed computer. Each person works in a private directory. Pick the smallest setup that answers the research question. See [other installation profiles](../INSTALL.md) for alternatives.

| Task | Bring into the lab | Check |
| --- | --- | --- |
| Review recorded experiments, drawings and incidents | Verified project ZIP and an approved browser | Open **Start Here.html** locally. Use the saved records. External references are optional. |
| Recount warehouse receipts or trace a missing observation | Add CPython 3.12 | Run `python3.12 -I -B roboticsbob.py audit` or `lab`. No third-party packages needed. |
| Generate fresh maintenance, warehouse, assembly and arm simulations | Add a matching wheel kit, the site runtime and a C++17 compiler for the arm | Stage once, install without an index and repeat the acceptance checks below. |

The project ZIP contains the application, fixtures, examples, controls, tests and instructions. Python, third-party wheels, system libraries, build tools, optional CAD programs and IBM Bob itself are separate. The offline paths above require no account, AI model or server. The simulations use synthetic data. They confer no authorization for live operations, sensitive workloads, production use or physical equipment.

## 1. Establish a baseline

Obtain the release and its expected SHA-256 through a trusted distribution process. Compare the archive digest **before** opening HTML, running code or extracting files. A checksum stored beside an untrusted download cannot authenticate its publisher. For example, on macOS run `shasum -a 256 bob-for-robotics.zip`. On Linux use `sha256sum bob-for-robotics.zip`. Compare the complete 64-character value. Keep the archive and approved reference separately.

Extract into a new private location, preserving hidden files. Work from the extracted **bob-for-robotics** folder for every command below. Use a standard account and private sibling directories. Avoid synchronized folders and network shares. Set local permissions and enforce outbound network restrictions on the disconnected host using site controls. No command here configures a firewall.

```sh
umask 077
python3.12 -I -B roboticsbob.py verify
python3.12 -I -B roboticsbob.py audit
```

Expect a complete inventory match and 1,000 simulated deliveries with 999 independent confirmations. Keep the damaged item out of the confirmed count. **Stop here for saved-data research.** These two commands work without installing the advanced stack.

## 2. Prepare the simulation dependencies

Match the staging and destination hosts by operating system, architecture, Python patch, native libraries and supported wheel tags. The kit records platform family, machine and full CPython version. Test native compatibility on a representative machine before transferring anything. Use CPython 3.12 with `venv`, `ensurepip` and SQLite. The arm build needs the system C++17 compiler. On the reference Mac the wheels took about 506 MiB and the installed environment about 2.3 GiB. Allow extra space for copies, temporary files and simulation output.

### Apple silicon Mac

The reference platform uses CPython 3.12.13. The following **download** command belongs on an approved connected staging host or internal package mirror. It is the only step here that may contact a package index. Use an empty destination with a single matching binary wheel per package. An existing set from an approved store can go directly to staging.

```sh
python3.12 -I -B -m pip download --disable-pip-version-check --only-binary=:all: \
  --no-deps --require-hashes -r distribution/macos-arm64-hashes.txt -d ../wheels
python3.12 -I -B onprem/kit.py stage ../wheels ../robotics-kit
```

The kit tool checks all 77 wheels against the release versions and hashes at staging and again at verification. Review the [component inventory](../distribution/macos-arm64.cdx.json). Only use the wheel set for the specified platform. If an artifact is unavailable or fails its hash check, pause and request the exact approved file from the staging administrator. Keep the version and hash checks in place.

### Linux site qualification

This is a porting path. The package does **not** provide a qualified full Linux lock or image. A Linux administrator must select a matching CPU architecture, CPython 3.12 environment, C++17 compiler and native libraries. Resolve [the direct requirements](../modules/RoboticsBob/requirements.txt) and every transitive dependency on an equivalent staging system. Review the full lock, licenses, package provenance and binary hashes through site processes. Supply a flat `../linux.lock` with one exact `name==version` per line and a separate `../wheels` directory of those reviewed Linux-compatible wheels. An exact local `+cpu` version of the pinned Torch release is accepted. Keep pip itself in the site-managed Python installation.

```sh
python3.12 -I -B onprem/kit.py stage ../wheels ../robotics-kit --lock ../linux.lock
```

Staging checks the direct project pins and the full site list against filenames. It does not certify the Linux dependencies, ABI or hardware. Test a full install and all relevant simulations on the intended host class. The [OpenShift Job](../modules/RoboticsBob/docs/openshift.md) is a separate unqualified example with placeholder image references.

## 3. Transfer the approved kit

Review `../robotics-kit/kit.json`. It records package names, versions, filenames, sizes and SHA-256 hashes. Before authorizing transfer, test the install and workflows below on a representative isolated machine. Record the release digest, kit digest, reference host, lock, dependency review and test results in the site change record. Use permitted media and a separately authenticated channel for the approved digests.

Transfer the original project ZIP and the complete `robotics-kit` directory containing only `kit.json` and `wheelhouse/`. Include the site-provisioned runtime separately if needed. Do not copy a virtual environment between machines. Keep the kit read-only and place it next to the extracted project. Repeat step 1 at the destination. Reject missing, extra or changed files, including hidden files accidentally added by a file manager.

## 4. Install at the destination

Use the expected **kit.json** digest from the site record. Enter the lowercase hexadecimal value at the prompt. No credentials belong here.

```sh
printf 'Approved kit.json SHA256? '
read -r DIGEST
python3.12 -I -B onprem/kit.py verify ../robotics-kit --sha256 "$DIGEST"
python3.12 -I -B onprem/kit.py install ../robotics-kit ../rb-env --sha256 "$DIGEST"
```

Run each command only after the previous one succeeds. Installation repeats verification before creating a new private environment. It uses bundled pip, disables index lookup, cache, version checks and dependency resolution, requires hashes for every local wheel and runs `pip check`. Expect `install OK` and the approved digest. The script cannot establish publisher identity or prevent installed third-party code from executing. Use reviewed packages on a host with site-enforced isolation.

## 5. Accept a specific workstation

```sh
../rb-env/bin/python -I -B roboticsbob.py doctor
../rb-env/bin/python -I -B roboticsbob.py enterprise ../site-operations --benchmark
../rb-env/bin/python -I -B roboticsbob.py arm ../site-arm
```

- The diagnostic pairs should pass and the simulation package versions should match. Resolve missing dependencies before proceeding.
- The enterprise command checks a new experiment and its revision. Expect `CONSISTENT`, production `HOLD` and no physical authorization. Open `../site-operations/index.html`. Save the printed revision with the seed and experiment design.
- The arm command verifies its result through analysis. Expect physical `BLOCKED` and production `HOLD`. Open `../site-arm/operation/replay.html`. Keep failed examples and operator interventions in the record.

For a regression review, run the following from a clean extraction. The first command builds and installs one tiny local test wheel in a temporary folder. The second runs the module suites and writes a ledger to a **new** sibling directory. Inspect `../site-tests/tests.json`, including any skips or failures.

```sh
python3.12 -I -B -m unittest discover -s onprem
(
  cd modules/RoboticsBob || exit 1
  ../../../rb-env/bin/python -E -s -B tools/check.py ../../../site-tests
)
```

## 6. Operate, recover and retire

- Keep a private run directory per experiment. Record dataset provenance, host, release and kit digests, seed, output revision, exclusions, failed checks and reviewer. Protect results, logs, exports, browser downloads and backups under local retention rules.
- Use synthetic or approved de-identified fixtures. Keep external links, optional network tools, provider credentials, listeners, IDE extensions and device interfaces outside this workflow. Review [integration and data boundaries](../modules/RoboticsBob/docs/governance.md) before changing scope.
- If a check fails, preserve the affected media and output for investigation. Verify the archive against the approved digest, confirm Python patch and platform, and use fresh directories after resolving the cause. An interrupted environment is incomplete. Keep the last accepted release and kit for rollback.
- For upgrades, repeat staging and acceptance side by side. Retire superseded environments, kit copies and results under the site's disposal policy. The installer creates no system service and does not remove any prior files.
