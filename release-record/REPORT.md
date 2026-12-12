# RestoreSet v0.1.1 completion record

Main and tag: `07ea5d3eee4deded2fd271818073a649ac7ac8e0`.

CI: https://github.com/EdwinJdevops/restoreset/actions/runs/48902138262 — check and release jobs succeeded.

Release: https://github.com/EdwinJdevops/restoreset/releases/tag/v0.1.1 . The downloaded wheel SHA-256 is `3fa3b416e92c4e6ccecf887bd9218e5245fc067267c094f26855ca42b7101411`; it matches GitHub's release digest. A clean environment installed that wheel and passed both installed CLI smoke programs.

## Requested work

| Task | Status | Commands and observed outputs | Files |
|---|---|---|---|
| 1. CLI/help/report | DONE | `restoreset --help` prints the Paperless-specific description; `inspect evidence/evidence.rl` prints `Scope: 12 checks, stored MD5 vs actual file, read-only.` and exits 1. SHA-256/general stores use stored-requirement wording in both text and JSON. | `python/restoreset_cli/cli.py`, `report.py`, `native/test_cli.py` |
| 2. Missing OpenSSH | DONE | Tests patch missing `ssh-keygen` for all three commands: one install-hint line, exit 2. Five positive signing tests use `skipUnless`; all ran on CI with OpenSSH present. | `certificates.py`, `native/test_cli.py`, `native/test_release.py` |
| 3. Shared 12-document demo | DONE | `demo` exits 0; `inspect` exits 1 and prints `12 documents | 9 match | 3 fail`, then `missing, byte-flipped, truncated`. Tests verify one bit changed and exactly half the last file retained. `generate_demo_sample.py --check` passes. | `demo.py`, `data/sample.json`, `data/fixtures.json`, packaged sample, sample generator |
| 4. Workbench copy | DONE | Headless checks find the exact product sentence, sample button and data-derived summary. Rename case retains its original case title; case count comes from the fixture array. Unknown observations get a separate count. | `src/index.html`, `src/app.mjs`, `src/presentation.mjs` |
| 5. README | DONE-REWORDED | First 25 lines contain the measured finding, recorded demo output, live URL, screenshot and CI badge. Generator/matrix test passes and thumbnail miss remains. The example is not labelled as a measured 30-second install: dependency/network timing was not benchmarked. | `README.md`, `scripts/generate_readme.py` |
| 6. v0.1.1/wheel | DONE | CI publication verifies tag and uploaded wheel digest. README install URL points to v0.1.1. Initial publication `fae9f58` was replaced only after exact initial tag/digest and zero-download checks; final publication points to the commit above. | `.github/workflows/ci.yml`, package metadata, `scripts/publish_release.py`, publication guard test |
| 7. Acceptance | DONE | 16 fresh-clone commands match expected exits. Published wheel installs into another clean venv; both smoke programs pass. CI passes 35 native tests, 11 browser/file tests, 19 inventory tests, installed CLI checks and local/live headless checks at 390px and 1280px. | `scripts/acceptance.py`, `scripts/browser-check.mjs`, raw records attached to this branch |
| 8. Layered graph | DONE-REWORDED | Failing documents 10/11/12 appear first. Selecting 11 changes the inspector and highlights witness/ancestor dependencies. Both widths fit without horizontal overflow. Graph transitions measure 200ms; reduced motion measures 0s. The UI calls this dependency impact, rather than claiming measured production-outage blast radius. | `src/app.mjs`, `src/style.css`, browser results |
| 9. Status contrast | DONE | Computed Chromium foreground/background contrast: conflict 8.6686:1, unknown 10.5920:1, match 9.7649:1; all exceed 4.5:1. This is status-pill text contrast, not a whole-site WCAG certification. | CSS, browser check and raw browser results |
| 10. Matching copies | DONE | Demo's actual backup originals feed `locate`; sample selects `backups/2026-12-11/originals/document-10.txt`. Headless import without copy records hides the panel. No static fallback is fabricated. | `demo.py`, `src/app.mjs`, browser check |
| 11. Copy/grep record | DONE | Main's case-insensitive requested grep returns exit 1 with empty output; no matches. Copy check reports one README coverage section. `copy-changes.diff` lists all changed/deleted lines in README/docs/UI/CLI copy; it is kept on this separate branch. | Copy contract, complete diff and removed-file list |

## Cleanup and requested reruns

Thirteen process Markdown files were removed from main. The three author stubs became a three-sentence Why using the measured old-backup and mixed-snapshot results. README has one Scope section, with one Covered line and one Not covered line; the workbench has one dynamic scope line. Original v0.1.0 raw comparison and signed captures retain their historical bytes outside current judge-facing docs.

Failed jobs were rerun as the complete workflow on corrected source. The failure sites—installed scanner hashing, headless graph-paint synchronization and duplicate-release publication—pass in the final CI run. Historical failed revisions remain in Actions history; their results were not relabelled. No P1 feature was reverted. GitHub's open-PR query returned `[]`; implementation changes were pushed directly to main, so there was no PR to merge. This record branch is intentionally not merged into judge-facing main.

## Exact acceptance command

```sh
.venv/bin/python scripts/acceptance.py --expected-commit 07ea5d3eee4deded2fd271818073a649ac7ac8e0 --output /workspace/scratch/1e6ae47c5616/restoreset-v011-acceptance-release
```

Output: `16 fresh-clone commands matched expected exits; inspect=1; tamper=2; signing key discarded.` Each argv, exit, stdout and stderr is in `acceptance/`. `wheel/verification.json` records the independently downloaded release wheel and its clean-venv install/smoke commands. `ci-proof.json` retains exact selected CI output and provider URLs; `browser-results.json` records both live viewports, layout, contrast, transition durations and screenshots' digests.

## Screenshots and entry text

- Main: `docs/assets/workbench-390.png`, `docs/assets/workbench-1280.png`; capture provenance is `docs/assets/capture.json`.
- Main: `docs/PROJECT.md` contains the factual project description and tool disclosure.
- Demo: https://restoreset-workbench-edwin.shadyloom6.chatgpt.site/ .

## Defaults

Linux/Python 3.12; static browser workbench with Relate 1.5.0; the 12-document sample opens first; native demo backup date is synthetic supplied metadata `2026-12-11T00:00:00Z`; locate orders supplied timezone-qualified `captured_at` values; no copy or repair operation runs. Missing/flipped/truncated labels are known mutations in `demo.py`, not inferred physical causes from a checksum mismatch. Existing public hosting was retained for submission; no Render resources or paid services were created. Required factual AI/tool disclosure was retained.

## Remaining external gates

No Devpost submitted-state receipt or personal eligibility attestation was observed. Independent operator advantage, production recovery, customer adoption and CNCF acceptance are not established by automated tests. Those are not marked as completed release tests.
