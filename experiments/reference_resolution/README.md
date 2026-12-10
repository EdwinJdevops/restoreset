# Offline reference-reconciliation probe

**Research only; not a supported CLI feature.** This replays the existing synthetic Paperless archive without running or modifying Paperless. It joins original-file MD5 values with expected database references and records candidate SHA-256 values. The archive is a trusted repository fixture; this script is not an arbitrary ZIP ingestion service.

```sh
.venv/bin/python experiments/reference_resolution/run_probe.py \
  --archive experiments/paperless_gate/runs/2026-12-07/raw-evidence.zip \
  --output /tmp/restoreset-reference-probe.json
```

The output file must be new. The mixed-backup case links absent `invoice-a.txt` to a same-MD5 candidate `Invoice A renamed.txt`. The unlocated-document control remains unresolved. See the recorded JSON for all seven cases. No files are moved or restored. Candidate matching does not establish identity under adversarial inputs, unique identity among duplicates, completeness, an approved repair or product demand. Existing checksum matching is prior art; global originality is not claimed.
