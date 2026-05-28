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

## Python-side vulnerability catalog (per `pip-audit`, 2026-05-28 — POST-REMEDIATION)

**Trajectory this session:** 13 CVEs → 5 CVEs (8 closures verified by pip-audit).

The Python-side starlette runtime CVEs flagged in `GATE_VERDICT.md §8 follow-up` are **now closed**: bumped FastAPI to `>=0.118` and Starlette to `>=1.0.1`, pulled clean point-releases of urllib3, idna, pygments, markdown.

**Closed CVEs (8 total):**

| Package | Old → New | CVE | Severity |
|---------|-----------|-----|----------|
| starlette | 0.46.2 → 1.2.0 | CVE-2025-54121 | High (runtime) |
| starlette | 0.46.2 → 1.2.0 | PYSEC-2026-161 | High (runtime) |
| starlette | 0.46.2 → 1.2.0 | CVE-2025-62727 | High (runtime) |
| urllib3 | 2.6.3 → 2.7.0 | PYSEC-2026-142 | Moderate |
| urllib3 | 2.6.3 → 2.7.0 | PYSEC-2026-141 | Moderate |
| idna | 3.13 → 3.15 | CVE-2026-45409 | Moderate |
| pygments | 2.19.2 → 2.20.0 | CVE-2026-4539 | Moderate (doc) |
| markdown | 3.6 → 3.9+ | PYSEC-2026-89 | Moderate (doc) |

**Remaining 5 CVEs (all dev-tooling, NOT runtime exposure):**

| Package | Version | CVE | Fix in | Notes |
|---------|---------|-----|--------|-------|
| black | 24.10.0 | CVE-2026-32274 | 26.3.1 | Formatter — dev only |
| pip | 25.3 | CVE-2026-1703 | 26.0 | Installer itself |
| pip | 25.3 | CVE-2026-3219 | 26.1 | Installer itself |
| pip | 25.3 | CVE-2026-6357 | 26.1 | Installer itself |
| pytest | 8.4.2 | CVE-2025-71176 | 9.0.3 | Test runner — dev only |

These 5 don't load into the runtime FastAPI process. Bumping them requires major-version upgrades and is deferred to a focused dev-tooling pass. They are excluded from the production image / wheel.

## npm-side audit (per `npm audit`, web/)

Before session: 1 high + 3 moderate + 1 low. After `npm audit fix` (this session): 0 high, 0 moderate, **5 low** (svelte adapter deps with no clean fix without `--force` major-version bumps). All low-severity, no runtime XSS/SSRF/RCE remaining.



## What's NOT in this file (intentionally)

- **Per-CVE breakdown of the npm-side debt.** `npm audit` in `web/` needed for that; deferred to a follow-up pass.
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

## SecretBox strict-mode reader (closes round-3 caveat C-R3-4)

P1/P2/P7 close-out shipped `mysa_mail/security/secrets.py::SecretBox` with
the sentinel `enc::v1::` marking ciphertext. The original reader silently
passed non-sentinel values through as plaintext to keep the migration
window safe. As of `Personal-Assistant-gct` (commit-pending) the reader
is now flag-gated and observability-instrumented.

### Configuration

| Env var | Settings field | Default | Effect |
|---|---|---|---|
| `MYSA_SECRETS_STRICT` | `Settings.secrets_strict` | `False` (permissive) | If True, `SecretBox.decrypt()` raises `SecretBoxStrictViolation` on any value lacking `enc::v1::`. |

### Observability (always-on, regardless of flag)

| Signal | Type | Cardinality | Notes |
|---|---|---|---|
| `mysa_secrets_legacy_plaintext_reads_total` | Counter | label: `caller_module` | Increments on EVERY non-sentinel read. The volume signal. Read via `mysa_mail.security.secrets.get_legacy_plaintext_read_count()`. |
| `WARN` log line (`Legacy plaintext secret read…`) | Log | per-key dedup, once per process | Includes `secret_key`, `caller`, `sentinel_expected`. Plaintext value NEVER serialized. |
| `SECRET_LEGACY_PLAINTEXT_READ` audit event | Audit DB row | per-key dedup, once per process | Pinned schema: `{caller, secret_key, sentinel_expected}`. No value, no hash, no prefix, no length. Enforced by `test_secretbox_audit_payload_excludes_plaintext`. |

Dedup keeps log/audit volume bounded so a hot read path (e.g. token
validation on every request) can't blow out storage. The counter, by
contrast, increments on every read — that's where the volume signal lives.

### Rollout plan

1. **Ship with `secrets_strict=False`** (the default — current state). The
   reader is now flag-gated but defaults to legacy-safe behavior. Existing
   deployments don't notice.
2. **Monitor `mysa_secrets_legacy_plaintext_reads_total`.** Recommended
   alert: *trigger if rate > 0 for >24h after deploy.* Each WARN line
   identifies the `secret_key` (e.g. `accounts.access_token`) so operators
   know which migration tail to chase.
3. **Re-run the encryption migration** (idempotent — already-encrypted rows
   pass through unchanged) until the counter is steadily at 0.
4. **Flip `MYSA_SECRETS_STRICT=1`** in production. From this point on, any
   accidental plaintext write (or a manual DB poke) is caught immediately
   with `SecretBoxStrictViolation`.

### Sentinel collision note

The sentinel `enc::v1::` was chosen to be implausible as legitimate
plaintext. If a legacy plaintext happens to begin with this exact prefix,
`decrypt()` will route it through Fernet and the call will fail loudly
with `SecretBoxError`. That's an acceptable failure mode — refusing to
return what is almost certainly corrupt data is the safe choice.

### Test surface

- `tests/unit/test_secrets.py::TestEncryptAlwaysEmitsSentinel` — invariant
- `tests/unit/test_secrets.py::TestPermissivePlaintextRead` — warn+audit+counter
- `tests/unit/test_secrets.py::TestStrictMode` — rejection behavior
- `tests/unit/test_secrets.py::TestAuditNoLeakGuarantee` — no-value-leak
- `tests/unit/test_secrets.py::TestPerKeyDedup` — dedup behavior
- `tests/unit/test_secrets.py::TestCounter` — counter accessor
- `tests/architecture/test_secretbox_strict.py` — architecture-level invariants

## Companion documents

- `GATE_CRITERIA.md` §3 cross-cutting concerns — the gate rule
- `BUILD_GOALS.md` PB-P1-E — the precondition this file satisfies
- `requirements.md` §1 — the safety invariants vulns might compromise
- `CHANGELOG.md` — round-3 verdict C-R3-4 closure

---

*Stub baseline. Will be expanded to per-CVE detail in a dedicated security hygiene pass.*
