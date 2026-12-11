# Four-command comparison, v0.1.0

`run.py` constructs the seven captured recovery combinations from the trusted repository archive's `snapshots/` and adds `orphan_original`. The Paperless source is pinned to unmodified v2.20.15, commit `05e48b23166df7c7afe6f329b460b0511a89496c`. Every checker is actually executed; each directory retains command argv/cwd/exit, raw stdout/stderr, input hashes and RestoreSet's JSON output. `results.json` retains the setup contracts and tracked-upstream diff.

## Reproduce

Install the project and the documented Paperless Python/system prerequisites. This sequence uses Linux/Python 3.12 and uv:

```sh
git clone --branch v2.20.15 --depth 1 https://github.com/paperless-ngx/paperless-ngx.git ../paperless-comparison
(cd ../paperless-comparison && uv sync --frozen --no-dev --no-default-groups)
.venv/bin/python experiments/comparison/run.py \
  --upstream ../paperless-comparison \
  --app-python ../paperless-comparison/.venv/bin/python \
  --restoreset .venv/bin/restoreset \
  --restic .tools/restic \
  --output /tmp/restoreset-four-command-comparison
```

The output directory must be new. The supplied restic executable must be installed first; this run used the official 0.18.1 Linux amd64 release asset. `scripts/bootstrap_restic.py` downloads that asset, verifies its recorded SHA-256 and extracts `.tools/restic` without root access.

```sh
.venv/bin/python scripts/bootstrap_restic.py
```

## Exactly what was compared

- `sha256sum -c` uses a component manifest generated from the selected source snapshots before intentional corruption/removal/addition. Old database and new media can both match their component hashes while their references disagree. Extra unlisted files are not checked by `-c`.
- Each restic repository is initialized and populated **after** the case's mutation. `restic check --read-data` checks that stored repository's integrity, not whether the application inputs were semantically consistent before backup. A clean result is expected for an intact repository containing a broken application bundle.
- RestoreSet reads the database references and originals and reports orphan originals separately. Orphan counts do not change referenced-original exit status.
- Paperless runs `src/manage.py document_sanity_checker` against a separate copy so application diagnostics cannot mutate the common inputs. This command logs errors/warnings while returning exit 0; matrix error/warning columns count actual `[ERROR]`/`[WARNING]` lines. Counts are log-line counts, not distinct-document counts.
- `inputs_unchanged` compares all common input bytes before and after the read-only comparisons. `upstream_tracked_diff` must be empty.

`missing_thumbnail` retains the failure to detect a fault outside RestoreSet's original-file scope. `old_db_old_media` remains internally consistent despite missing a later recovery goal; none of these four commands infers an external goal from an older coherent snapshot. The independent target measurement remains in the earlier application experiment.

`setup-attempt/` preserves the initial Paperless execution failure: resolving the virtual-environment interpreter symlink selected the base interpreter without Django. The runner now preserves the venv interpreter path and refuses to produce a detection matrix when Paperless fails to execute. Those failed setup outputs are excluded from the successful matrix.

`scripts/generate_readme.py --check` and `native/test_comparison.py` check that README cells agree with raw outputs. Editing a raw JSON classification without matching command output fails the generator. These checks are provenance consistency, not independent authentication of the capture host.
