# RoboticsBob 3.2.0-alpha.1 release notes

This distribution expands access to the existing simulation and engineering software. It preserves the 3.1.0-alpha.1 enterprise engine, 3.0.0-alpha.1 engineering core, synthetic results and original failure cases. Version numbers in the recorded runs identify the component that produced them.

## What you can do

- Start with [the offline home page](Start%20Here.html). The [workbook](Workbook.html) offers five cases, ten self-checks, retries, teaching notes and local exports. The [study](Study.html) compares the 20 paired warehouse shifts. Each pair uses the same demand for both policies.
- Inspect the precomputed arms, mechanical drawings, mock controls, virtual training, failures, maintenance history, shipment receipts and connector replays. The [three enterprise simulations](modules/RoboticsBob/docs/enterprise.md) share a decision framework with 22 additional workflow exercises. The latter test evidence rules only. See [coverage](modules/demonstrations/coverage.csv).
- Verify the full file inventory, run exercises and generate fresh local reports with [the launcher](INSTALL.md). The [on-premises kit](onprem/README.md) stages approved wheels separately for transfer. A three-package installation supports fresh maintenance and warehouse runs. IBM Bob is optional.
- Read the [component inventory](distribution/macos-arm64.cdx.json) and [wheel hashes](distribution/macos-arm64-hashes.txt). These identify the 77 Mac application dependencies, excluding the operating system, Python, compiler, installer and external services. The program ZIP does not redistribute those wheels.

## What was checked

The reference runtime is CPython 3.12.13 on Apple silicon macOS. The saved arm projects and the packaged simulation run were rebuilt with CPython 3.12.16 to carry accessibility fixes in their replay pages. Their motion data and measurements match the earlier builds. Review the [native test ledger](modules/evidence/enterprise/tests.json), [15 evaluation checks](modules/evidence/enterprise/checks.json), [simulation receipt](modules/evidence/enterprise/receipt.json), [engineering assessment](modules/RoboticsBob/docs/readiness.md) and [enterprise assessment](modules/RoboticsBob/docs/enterprise-readiness.md). The included results describe local experiments and historical runs. A package checksum binds file bytes. A local verification receipt confirms consistency against the specified checks. Neither establishes who supplied the archive or validates a physical robot.

Run the additional distribution tests from a clean project with CPython 3.12. The kit tests include installation of a small local fixture in a temporary environment.

```sh
python3.12 -I -B -m unittest discover -s release_tests
python3.12 -I -B -m unittest discover -s onprem
```

## Limits to retain in any review

1. **Maintenance.** The original detector exceeded the higher-load false alarm target. The separate candidate remains offline.
2. **Warehouse.** One damaged shipment stays unconfirmed in the sample shift. The paired adaptive policy improved late or unverified counts but increased average incident recovery time by 11.25 seconds. Savings depend on assumed penalties.
3. **Assembly.** Recovery used intervention. Simulated mechanical insertion does not establish electrical function, calibration or safe motion.
4. **Integrations.** The [integration inventory](modules/RoboticsBob/integrations/audit.csv) distinguishes tested local functions, partial adapters, fixtures and reference material. Authenticated IBM Bob inference, live enterprise services, customer data and hardware acceptance are outside these results.
5. **Deployment.** The release is an unsigned, single-user, experimental package. Site administrators supply the trust and isolation controls. Windows and Linux runtime qualification, full Linux wheel selection and OpenShift image, cluster and network tests remain open. No certification, regulatory finding, permission to process restricted data, or authorization to operate is included.

Use synthetic inputs. Follow the [license scope](modules/RoboticsBob/NOTICE.md), [governance notes](modules/RoboticsBob/docs/governance.md) and [hardware boundaries](modules/RoboticsBob/docs/safety.md). Keep local evidence and records out of public issue reports.
