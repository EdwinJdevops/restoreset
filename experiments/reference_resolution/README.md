# Offline reference-reconciliation probe

**Research only; not a supported CLI feature.** This replays the existing synthetic Paperless archive without running or modifying Paperless. It joins original-file MD5 values with expected database references and records candidate SHA-256 values. The archive is a trusted repository fixture; this script is not an arbitrary ZIP ingestion service.

```sh
.venv/bin/python experiments/reference_resolution/run_probe.py \
  --archive experiments/paperless_gate/runs/2026-12-07/raw-evidence.zip \
  --output /tmp/restoreset-reference-probe.json
```

The output file must be new. The mixed-backup case links absent `invoice-a.txt` to a same-MD5 candidate `Invoice A renamed.txt`. The unlocated-document control remains unresolved. See the recorded JSON for all seven cases. No files are moved or restored. Candidate matching does not establish identity under adversarial inputs, unique identity among duplicates, completeness, an approved repair or product demand. Existing checksum matching is prior art; global originality is not claimed.

## 11 December bounded research prototype

`bounded_probe.py` reads trusted frozen Paperless SQLite metadata and enumerates a bounded originals tree. It is separate from the supported `restoreset` CLI. A result never authorizes repair or upgrades a broken reference to checks pass.

Generate the synthetic operator kit first, then inspect one generated case:

```sh
.venv/bin/python experiments/operator_trial/trial.py prepare --output operator-kit
.venv/bin/python experiments/reference_resolution/bounded_probe.py \
  --database operator-kit/case-A/db.sqlite3 \
  --originals operator-kit/case-A/originals \
  --output reference-research.json
```

Both output paths must be new. The JSON report must be outside the originals tree. Exit 0 means the research report was written, not that a recovery or repair is approved. Exit 2 means collection/output failed; no successful conclusion is produced.

Default budgets: 124 active documents, 256 original files, 512 inventory entries including directories, 16 path components, 64 MiB per file/database, 512 MiB database plus inventory bytes, and 1024 characters per relative path. These are declared research budgets, not scale or latency benchmarks. The underlying hash reader also enforces its 64 MiB bound. Enumeration is all-or-error within the supplied root; no candidate means none in that successfully enumerated root, not irretrievable loss.

Candidates sharing MD5 but differing in SHA-256 are marked `ambiguous_content`; identical content at multiple paths is `ambiguous_paths`. A sole candidate remains `single_unverified_candidate`. An attacker-supplied MD5 and a single colliding object cannot be authenticated by that metadata: the report explicitly retains `authenticity: not_established` and `repair_authorized: false`. SHA-256 describes observed candidate bytes; it does not supply an independently trusted expected SHA-256.

The gate checks symlinks, traversal/noncanonical paths, directory references, special files, unreadable inputs, document/entry/file/depth/byte budgets, live SQLite sidecars, unsupported storage, empty scope, certain concurrent mutations, unchanged input bytes, output separation and no-clobber/error behavior. It also uses a published real MD5 collision pair. The recorded final run passed 19 tests without skips and replayed all seven captured cases. See [results](runs/2026-12-11-release/results.json).

```sh
.venv/bin/python experiments/reference_resolution/run_boundary_gate.py \
  --archive experiments/paperless_gate/runs/2026-12-07/raw-evidence.zip \
  --output /tmp/restoreset-reference-boundaries
```

The output directory must be new. Archive replay consumes the trusted repository fixture, not arbitrary user ZIP files. This remains a synthetic/replay gate: no new application restore, representative customer backup or operator trial occurred. Parent-path races, hostile database engines, bind mounts, deliberate evidence forgery and atomic snapshot creation remain outside the threat model. Wall-clock completion on slow/network filesystems is not guaranteed. Use local frozen non-sensitive copies.

Collision facts and vectors: Peter Selinger's published MD5 collision demo, https://www.mscs.dal.ca/~selinger/md5collision/ . MD5 security considerations: RFC 6151, https://www.rfc-editor.org/info/rfc6151/ . Retrieved 11 December 2026. The test uses only the raw 128-byte blocks and independently verifies equal MD5 and different SHA-256 values.
