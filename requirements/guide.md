# Requirement and verification contracts

The JSON schemas in [schemas](../schemas) describe the consumer manifest and catalog. The [starter catalog](../templates/project/catalog.json) and the [foundation catalog](../.sef/catalog.json) show a teaching case and the self-assessment respectively.

Give each record a permanent ASCII identifier. `OBJ-` defines a product objective, `CAP-` a capability, `REQ-` a functional, interface, nonfunctional, constraint or derived requirement, `AC-` a measurable criterion and `VC-` a verification case. A derived requirement names its parent. Dependencies can cross capabilities. Mark a requirement proposed until scope is approved and retired when its obligation ends. Preserve past revisions in Git.

For every criterion specify the observable behavior and acceptance tolerance. Cases identify method, environment, preconditions, procedure as argument vector, success marker, oracle, timeout, cleanup and fingerprint inputs. Include test implementation, data and lockfiles that affect the verdict. Product source and architecture references also contribute to the fingerprint. A reusable case can support multiple criteria.

`sef validate` rejects unresolved IDs and paths, duplicate IDs or normalized titles, inconsistent derivation, inactive parents for approved work, dependency cycles and orphan cases. Similar wording or conflicting natural-language requirements with different titles need human review. `sef trace AC-FORMAT` returns both graph directions. `sef impact REQ-FORMAT` finds affected descendants and `sef impact .sef/engineering/produce.py` begins from a changed file. Use `git diff --name-only <old>..<new>` to choose paths for change review. Inspect removed criteria against the earlier catalog revision.

For an interface change, record the proposed behavior and ADR, trace dependents, reproduce the old boundary and negotiate compatibility. Update approved scope only after review. Test both a previous client and the new behavior. A changed acceptance statement or implementation invalidates prior receipts even when the case ID stays the same.

The report includes every criterion, approval state, implementation and architecture path, case and latest evidence state. Only approved criteria contribute to the coverage denominator. Zero approved criteria fails the verification gate. Missing implementation, pending manual observation, unavailable tool, timeout, failure and stale evidence are visible.
