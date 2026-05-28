# SECURITY_BASELINE.md — Inherited Vulnerability Catalog

> **Author:** Richard (`code-puppy-9f499d`) · **Date:** 2026-05-28
> **Purpose:** Satisfy `GATE_CRITERIA.md` PB-P1-E. Inherited dependabot vulnerabilities are catalogued here so net-new vulns introduced by future `uv.lock` / `package-lock.json` deltas cannot hide in the noise.

## Snapshot at P1 baseline (2026-05-28)

GitHub reports **57 open vulnerabilities** on `t-granlund/mysa-mail` `develop`:

| Severity | Count | Block P1? |
|----------|------:|:---------:|
| Critical | 0     | n/a       |
| High     | 21    | ❌ No     |
| Moderate | 31    | ❌ No     |
| Low      | 5     | ❌ No     |
| **Total**| **57**| **No**   |

These are **inherited debt** present before the wiggum-loop build sessions started. Per `GATE_CRITERIA.md` §3 cross-cutting concerns: "do not block P1 on inherited debt; do block all net-new high/critical CVEs introduced by `uv.lock` or `package-lock.json` deltas during any phase."

## Gate rule for every phase Pn (n ≥ 1)

Before each phase commits to `develop`:

1. `gh api /repos/t-granlund/mysa-mail/dependabot/alerts --paginate -F state=open | jq 'length'` — capture new count.
2. **If count > 57 + (any net-new vulns introduced by this phase), STOP.** Phase fails its gate until each net-new high/critical CVE is either fixed in the same commit, or has a written waiver in the commit message stating: (a) which CVE, (b) why it can't be fixed now, (c) what mitigates it in our local-first context.
3. If count ≤ 57, the phase passes this gate.

**Moderate and Low net-new vulnerabilities** are logged here but do not block phases. A weekly hygiene pass should triage them.

## What's NOT in this file (intentionally)

- **Per-CVE breakdown by CVE-ID.** The full catalog requires walking the Dependabot UI or API; that work is deferred to a separate `chore(security): full inherited CVE inventory` commit, out of scope for P1.
- **Mitigation analysis.** Each vuln's exploitability in our specific stack (local-first FastAPI + SQLite + SvelteKit) needs evaluation; out of scope for P1.
- **A fix plan.** Some of the 21 highs are likely transitive deps without a quick upgrade path. Treating this as a hygiene backlog item, not a P1 blocker.

## How to refresh this baseline

```bash
# Requires gh CLI authenticated
gh api /repos/t-granlund/mysa-mail/dependabot/alerts --paginate \
  -F state=open \
  | jq '[.[] | {severity: .security_vulnerability.severity, package: .security_vulnerability.package.name, cve: .security_advisory.cve_id}]' \
  > security_alerts_$(date +%Y-%m-%d).json

# Then update the snapshot table above with the new counts.
```

## When the inherited count goes DOWN

Update the snapshot table. We don't celebrate it loudly, but a baseline that monotonically shrinks is the right direction.

## Companion documents

- `GATE_CRITERIA.md` §3 cross-cutting concerns — the gate rule
- `BUILD_GOALS.md` PB-P1-E — the precondition this file satisfies
- `requirements.md` §1 — the safety invariants vulns might compromise

---

*Stub baseline. Will be expanded to per-CVE detail in a dedicated security hygiene pass.*
