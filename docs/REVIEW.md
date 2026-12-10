# Review of the Gemini recommendations

Reviewed 7 December 2026. For the newer nine-screenshot critique, competition findings and selective-undo counterexamples, see [the 10 December audit](GEMINI_REVIEW_2026-12-10.md). Treat the supplied model critique as proposals, not verified engineering evidence.

| Recommendation or claim | Decision and reason |
| --- | --- |
| Public repository, reproducible checks, persistent stores, inspectable queries | Implement. These make the existing evidence reviewable and support the contest requirements. |
| Real infrastructure inputs instead of only a bespoke fixture schema | Implement one bounded adapter for actual Paperless SQLite metadata and original files. Seven application cases already exist to validate it. Kubernetes, Terraform, KMS and object stores are not supported. |
| A score of 95+, easy 15/15, claims about 90% of competitors | Reject. No evidence supports those predictions; judges decide scores. |
| A globally novel CNCF primitive or a missing layer nobody has built | Unverified. Velero supports user-defined restore hooks; that does not establish identical functionality, but it is relevant prior art. Our measured detector matches a plain checker. A graph is not evidence of novelty. |
| A cryptographic recovery twin or graph-attested backup | Reject that terminology for this implementation. Digests do not authenticate the evidence producer or prove recovery. |
| MCP query access | Relate documents a native read-only MCP server. A separate RestoreSet server has no demonstrated user need. Do not imply an agent integration has been implemented or tested. |
| Agent generates exact recovery patches with zero hallucinations | Reject. Evidence agreement cannot establish the uniquely correct fix. No patch generator or automatic recovery execution is present. |
| Hypothetical node change restores the service tree | Only the graph result changes. Source artifacts and applications remain unchanged. The UI must say so. |
| Two-minute demonstration with clear problem and working UI | Accept, using only tested scenarios. Do not narrate a PostgreSQL/KMS/Kubernetes restore that was never run. |
| CNCF Sandbox and industry adoption | Possible future direction, not a current qualification or guarantee. CNCF has a separate review process. No adoption is established. |

Sources checked:

- Official rules and weighted rubric: https://relate.devpost.com/rules
- Native Python persistence/read-only API: https://relatedb.ai/docs/guides/embed/python/
- Native MCP integration: https://relatedb.ai/docs/guides/agents/connect-over-mcp/
- Velero restore hooks: https://velero.io/docs/v1.19/restore-hooks/
- CNCF submission process: https://contribute.cncf.io/projects/submit-project/
- GitHub workflow security: https://docs.github.com/en/actions/reference/security/secure-use
- Demo guidance: https://info.devpost.com/blog/6-tips-for-making-a-hackathon-demo-video
- Our measured gate: ../experiments/paperless_gate/REPORT.md

The Paperless support discussion establishes a reported problem occurrence. Neither that report nor this synthetic experiment establishes demand for RestoreSet, a market size, willingness to pay or a time-saving advantage. Those remain separate gates. We are closing evidence delivery and reproduction gaps; we are not reversing the failed differentiation decision.
