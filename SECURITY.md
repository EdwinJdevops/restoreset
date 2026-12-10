# Security and evidence boundaries

Use trusted, frozen, non-sensitive backup copies locally. This prototype is not hardened to process hostile SQLite databases or hostile filesystems. Do not expose a scan service to the internet. No cloud credentials or original document contents are required by the browser.

The Paperless adapter reads active unencrypted documents with explicit filenames. It rejects live SQLite WAL/journal sidecars, symlink document paths, traversal, special files, unsupported storage, empty scopes and oversized scopes. Limits: 124 active documents, 64 MiB per file and 512 MiB total observed input. These are explicit application budgets, not performance benchmarks. Fixed SQL and parameterized Cypher are used; no recovery commands execute.

Reads notice certain concurrent mutations but do not create an atomic snapshot across database and media. Supply copies made using the application's supported backup process. Root-parent symlink races, untrusted SQLite engines/extensions and deliberate evidence forgery are outside the threat model. SQLite files are opened in read-only mode; incomplete output must not be reused.

MD5 comparisons follow Paperless's existing original-file checksum field. They are not collision-resistant security attestations. SHA-256 records accidental differences under trust in the collector; the artifact publisher can rewrite the graph and its hashes. No signing authority or remote attestation is implemented. Paths, identifiers and digests in an exported manifest may themselves be sensitive: review before sharing.

The browser compares supplied observations, cannot discover omitted requirements, and does not verify source files itself. What-if changes are simulations and never repair a backup. A matching manifest does not prove bootability, completeness, decryptability or disaster recovery readiness. The scanner excludes schema compatibility, archived derivatives, thumbnails and orphan files; run the application's built-in checker as well.

For a suspected security defect, avoid publishing real backup data or credentials in a GitHub issue. Use GitHub's private vulnerability reporting when available; otherwise report a minimal synthetic reproduction without sensitive data. No external endpoint is promised here.

The installed command also accepts trusted Relate stores up to 64 MiB for read-only inspection; this is not a sandbox for malicious database files. HTML exports escape evidence fields and contain no scripts or external resources. Existing report files and evidence directories are not overwritten. A failed scan can leave incomplete output: remove it before retrying with a new directory. The CLI executes no remediation, shell commands or infrastructure changes. Installation needs access to the pinned engine dependency; analysis runs locally afterwards.
