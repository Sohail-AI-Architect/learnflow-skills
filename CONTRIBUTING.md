# Contributing to LearnFlow Skills

Thanks for improving the skills or the reference platform. Please open an issue
or pull request with a focused change.

## Development setup

Use Python 3.12+ and Node.js 22+.

```bash
git clone https://github.com/Sohail-AI-Architect/learnflow-skills.git
cd learnflow-skills

python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
```

For frontend work:

```bash
cd examples/learnflow-platform/frontend
npm ci
```

## Required checks

Run all checks before opening a pull request. CI runs the same commands in
three separate jobs.

```bash
# 1. Repository hygiene (UTF-8/LF, secrets, layout, stale references)
python scripts/ci_hygiene.py

# 2a. Shell syntax for every skill script
find .claude/skills scripts -name '*.sh' -print0 | xargs -0 -n1 bash -n

# 2b. Skill and agent tests (mocked external services)
pytest -q

# 3. Frontend lint, typecheck, and production build
cd examples/learnflow-platform/frontend
npm ci
npm run lint
npm run typecheck
npm run build
```

## Adding or changing a skill

- Keep the single canonical copy in `.claude/skills/<skill-name>/`.
- Add `SKILL.md` with YAML frontmatter containing `name` (matching the
  directory) and `description`, plus a `When to Use`, `How to Use`, `Scripts`,
  and `Expected Output` section.
- Put bash or Python scripts in `scripts/`. Scripts must exit non-zero on
  failure, print ASCII-only `OK:` or `FAIL:` messages, validate arguments, and
  never include fallback credentials.
- Update `.claude/skills/README.md`, the root `README.md`, and
  `scripts/ci_hygiene.py` if the catalog or required files change.
- Add generator, verifier, or deploy coverage under `tests/`.

## Example platform changes

- Keep the frontend proxy server-side in
  `frontend/src/app/api/learning-path/route.ts`; do not add cluster DNS names
  to browser code or `NEXT_PUBLIC_*` variables.
- Keep `k8s/` manifests aligned with agent names, ports, topics, and the
  `learnflow-secrets` Secret reference for `POSTGRES_PASSWORD`.
- Commit `package-lock.json` whenever dependencies change. Never ignore
  lockfiles.
- Do not commit generated skills output (`generated/`, `.next/`, caches).

## Security

- Do not include real secrets, tokens, or passwords in commits, tests, issue
  reports, or logs. Use placeholder values in tests and `.env.example`.
- If you discover a vulnerability or an exposed secret, follow
  [SECURITY.md](SECURITY.md) instead of opening a public issue.
- Never rewrite Git history or force-push to remove old demo credentials. The
  repository documents that those historical credentials are compromised and
  must be rotated; the current tree must contain no credentials.

## Pull requests

- Keep changes scoped and describe the behavior change.
- Note which checks you ran and the result.
- Update documentation when commands or outputs change.
- CI must pass all three jobs: Repository hygiene, Skills tests & shell checks,
  and Example app checks.

## License

By contributing, you agree that your contributions are licensed under the MIT
License in [LICENSE](LICENSE).
