# Security Policy

## Supported versions

Security fixes are applied to the `main` branch. No long-term support branches
are maintained for this skills repository.

## Reporting a vulnerability

Please do not open a public issue for a vulnerability, leaked secret, or
suspected credential exposure. Use GitHub's private vulnerability reporting
for this repository:

https://github.com/Sohail-AI-Architect/learnflow-skills/security/advisories/new

Include the affected file or commit, the potential impact, and reproduction
steps if applicable. Do not include real production credentials. You can
expect an initial response within a reasonable timeframe; fixes and rotations
will be coordinated privately where needed.

## Secret handling policy

- Never commit passwords, API keys, tokens, private keys, certificates, or
  kubeconfig files.
- Supply secrets through environment variables, a secret manager, or
  Kubernetes Secrets referenced by `secretKeyRef`. `.env.example` files contain
  placeholders only.
- The postgres skill requires `POSTGRES_PASSWORD` from the environment. It has
  no fallback value.
- `scripts/ci_hygiene.py` runs in CI and fails on common secret formats,
  hardcoded database password assignments, invalid encodings, and deprecated
  repository paths.
- If a secret is committed, revoke and rotate it immediately. Removing it in a
  later commit does not remove it from Git history or caches.

## Historical demo credentials

Earlier revisions of this repository contained a plaintext demo PostgreSQL
password in manifests, scripts, and the E2E report. That password was removed
from the current tree, but it remains reachable in Git history and must be
treated as compromised. Never reuse it in any environment. Current manifests
use the `learnflow-secrets` Secret referenced by the `POSTGRES_PASSWORD` key.
This cleanup intentionally does not rewrite history or force-push.

## Scope

In scope: the skills in `.claude/skills/`, the reference platform in
`examples/learnflow-platform/`, tests, scripts, CI configuration, and
documentation. Vulnerabilities in third-party charts, container images, or
dependencies should be reported upstream as well as here if they affect this
repository's defaults.
