#!/usr/bin/env python3
"""Repository hygiene checks for the LearnFlow Skills repository.

The script is dependency-free and runs in CI and locally. It verifies:

- UTF-8 (no BOM) encoding and LF line endings for every text file
- no merge-conflict markers, NUL bytes, or binary blobs
- no common API keys, tokens, private keys, or hardcoded passwords
- required flagship files and exactly five canonical skills exist
- deprecated duplicate trees and boilerplate paths are removed
- lockfiles are not ignored by the root .gitignore
- skill documentation matches its directory and required scripts
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SKILL_NAMES = (
    "kafka-k8s-setup",
    "postgres-k8s-setup",
    "fastapi-dapr-agent",
    "nextjs-k8s-deploy",
    "docusaurus-deploy",
)

REQUIRED_FILES = (
    ".claude/skills/README.md",
    ".claude/skills/kafka-k8s-setup/SKILL.md",
    ".claude/skills/kafka-k8s-setup/REFERENCE.md",
    ".claude/skills/kafka-k8s-setup/scripts/deploy.sh",
    ".claude/skills/kafka-k8s-setup/scripts/verify.py",
    ".claude/skills/postgres-k8s-setup/SKILL.md",
    ".claude/skills/postgres-k8s-setup/scripts/deploy.sh",
    ".claude/skills/postgres-k8s-setup/scripts/verify.py",
    ".claude/skills/fastapi-dapr-agent/SKILL.md",
    ".claude/skills/fastapi-dapr-agent/scripts/generate.sh",
    ".claude/skills/fastapi-dapr-agent/scripts/verify.py",
    ".claude/skills/nextjs-k8s-deploy/SKILL.md",
    ".claude/skills/nextjs-k8s-deploy/scripts/generate.sh",
    ".claude/skills/nextjs-k8s-deploy/scripts/verify.py",
    ".claude/skills/docusaurus-deploy/SKILL.md",
    ".claude/skills/docusaurus-deploy/scripts/generate.sh",
    ".claude/skills/docusaurus-deploy/scripts/verify.py",
    "README.md",
    "AGENTS.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "LICENSE",
    "requirements-dev.txt",
    "scripts/ci_hygiene.py",
    ".github/workflows/ci.yml",
    ".github/dependabot.yml",
    ".gitattributes",
    ".editorconfig",
    ".gitignore",
    "tests/conftest.py",
    "tests/test_agents.py",
    "tests/test_platform_config.py",
    "tests/test_skills_scripts.py",
    "examples/learnflow-platform/README.md",
    "examples/learnflow-platform/.env.example",
    "examples/learnflow-platform/E2E_TEST_REPORT.md",
    "examples/learnflow-platform/docs/index.html",
    "examples/learnflow-platform/docs/deployment.yaml",
    "examples/learnflow-platform/frontend/package.json",
    "examples/learnflow-platform/frontend/package-lock.json",
    "examples/learnflow-platform/frontend/.dockerignore",
    "examples/learnflow-platform/k8s/namespace.yaml",
    "examples/learnflow-platform/k8s/kafka.yaml",
    "examples/learnflow-platform/k8s/postgres.yaml",
    "examples/learnflow-platform/k8s/triage-agent.yaml",
    "examples/learnflow-platform/k8s/concepts-agent.yaml",
    "examples/learnflow-platform/k8s/code-review-agent.yaml",
    "examples/learnflow-platform/k8s/debug-agent.yaml",
    "examples/learnflow-platform/k8s/frontend.yaml",
)

FORBIDDEN_PATHS = (
    "skills-library",
    "generated-agents",
    "learnflow-app",
    ".vscode/settings.json",
    "examples/learnflow-platform/docs-site",
    "examples/learnflow-platform/docs-dist",
)

SKILL_REQUIRED_FILES = {
    "kafka-k8s-setup": ("SKILL.md", "REFERENCE.md", "scripts/deploy.sh", "scripts/verify.py"),
    "postgres-k8s-setup": ("SKILL.md", "scripts/deploy.sh", "scripts/verify.py"),
    "fastapi-dapr-agent": ("SKILL.md", "scripts/generate.sh", "scripts/verify.py"),
    "nextjs-k8s-deploy": ("SKILL.md", "scripts/generate.sh", "scripts/verify.py"),
    "docusaurus-deploy": ("SKILL.md", "scripts/generate.sh", "scripts/verify.py"),
}

SKIP_DIRS = {
    ".git",
    ".idea",
    ".mypy_cache",
    ".next",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    ".vscode",
    ".docusaurus",
    "__pycache__",
    "coverage",
    "node_modules",
    "venv",
}

STALE_REFERENCE_FILES = (
    "README.md",
    "AGENTS.md",
    ".claude/skills/README.md",
    "examples/learnflow-platform/README.md",
    "examples/learnflow-platform/E2E_TEST_REPORT.md",
    "examples/learnflow-platform/docs/index.html",
)
STALE_REFERENCES = (
    "agents-md-gen",
    "mcp-code-execution",
    "skills-library/",
    "learnflow-app/",
    "docs-dist",
)

SECRET_PATTERNS = (
    ("private key block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    (
        "database URL with inline password",
        re.compile(r"postgres(?:ql)?(?:\+\w+)?://[^:\s/@]+:[^@\s]+@"),
    ),
)

CREDENTIAL_ASSIGNMENT_PATTERNS = (
    (
        "database password assignment",
        re.compile(
            r"""(?i)\b(?:POSTGRES_PASSWORD|PGPASSWORD)\b["']?\s*[:=]\s*["']?([^\s"'`;,#]+)"""
        ),
    ),
    (
        "Helm password value",
        re.compile(r"""(?i)--set(?:-string)?\s+auth\.(?:password|postgresPassword)=([^\s"']+)"""),
    ),
)

PLACEHOLDER_PREFIXES = (
    "$",
    "-",
    "<",
    "{",
    "change",
    "replace",
    "example",
    "test",
    "unit-test",
    "your-",
    "dummy",
    "placeholder",
    "os.getenv",
    "os.environ",
    "process.env",
    "getenv",
)

CONFLICT_PATTERN = re.compile(r"(?m)^(?:<{7}|>{7}|\|{7}) ")
SKILL_FRONTMATTER = re.compile(r"\A---\n(?P<body>.*?)\n---\n", re.DOTALL)


def iter_files() -> list[Path]:
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(name for name in dirnames if name not in SKIP_DIRS)
        for filename in sorted(filenames):
            if filename == "next-env.d.ts":
                continue
            files.append(Path(dirpath) / filename)
    return files


def is_allowed_placeholder(value: str) -> bool:
    lowered = value.lower()
    return any(lowered.startswith(prefix) for prefix in PLACEHOLDER_PREFIXES)


def check_credentials(relative: str, text: str, errors: list[str]) -> None:
    for label, pattern in SECRET_PATTERNS:
        if pattern.search(text):
            errors.append(f"{relative}: possible {label}")
    for line_number, line in enumerate(text.splitlines(), start=1):
        for label, pattern in CREDENTIAL_ASSIGNMENT_PATTERNS:
            match = pattern.search(line)
            if match and not is_allowed_placeholder(match.group(1)):
                errors.append(f"{relative}:{line_number}: possible hardcoded {label}")


def check_text_files(files: list[Path], errors: list[str]) -> int:
    text_count = 0
    for path in files:
        relative = path.relative_to(ROOT).as_posix()
        raw = path.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            errors.append(f"{relative}: UTF-8 BOM is not allowed")
        if b"\x00" in raw:
            errors.append(f"{relative}: binary content (NUL byte) is not allowed")
            continue
        if b"\r" in raw:
            errors.append(f"{relative}: CRLF or CR line endings found (use LF)")
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"{relative}: not valid UTF-8 ({exc.reason} at byte {exc.start})")
            continue

        text_count += 1
        if not text:
            continue
        if CONFLICT_PATTERN.search(text):
            errors.append(f"{relative}: merge-conflict marker found")
        check_credentials(relative, text, errors)
    return text_count


def check_required_paths(errors: list[str]) -> None:
    for relative in REQUIRED_FILES:
        if not (ROOT / relative).is_file():
            errors.append(f"required file missing: {relative}")
    for relative in FORBIDDEN_PATHS:
        if (ROOT / relative).exists():
            errors.append(f"deprecated path still present: {relative}")


def check_skills(errors: list[str]) -> int:
    skills_root = ROOT / ".claude" / "skills"
    if not skills_root.is_dir():
        errors.append("missing directory: .claude/skills")
        return 0
    skill_dirs = sorted(path.name for path in skills_root.iterdir() if path.is_dir())
    if set(skill_dirs) != set(SKILL_NAMES):
        errors.append(
            "expected exactly five canonical skills "
            f"({', '.join(SKILL_NAMES)}), found: {', '.join(skill_dirs) or 'none'}"
        )
    for name in SKILL_NAMES:
        skill_dir = skills_root / name
        for required in SKILL_REQUIRED_FILES[name]:
            if not (skill_dir / required).is_file():
                errors.append(f"skill {name}: missing {required}")
        skill_doc = skill_dir / "SKILL.md"
        if not skill_doc.is_file():
            continue
        content = skill_doc.read_text(encoding="utf-8")
        match = SKILL_FRONTMATTER.match(content)
        if not match:
            errors.append(f"skill {name}: SKILL.md is missing YAML frontmatter")
            continue
        frontmatter = match.group("body")
        if not re.search(rf"(?m)^name:\s*{re.escape(name)}\s*$", frontmatter):
            errors.append(f"skill {name}: frontmatter name does not match directory")
        if not re.search(r"(?m)^description:\s*\S", frontmatter):
            errors.append(f"skill {name}: frontmatter is missing description")
    return len(skill_dirs)


def check_gitignore(errors: list[str]) -> None:
    gitignore = ROOT / ".gitignore"
    if not gitignore.is_file():
        return
    lines = [line.strip() for line in gitignore.read_text(encoding="utf-8").splitlines()]
    for ignored in ("package-lock.json", "yarn.lock", "pnpm-lock.yaml", ".dockerignore"):
        if ignored in lines or f"/{ignored}" in lines:
            errors.append(f".gitignore must not ignore {ignored}")
    if not any(line in ("!.env.example", "!**/.env.example") for line in lines):
        errors.append(".gitignore must explicitly allow .env.example files")


def check_stale_references(errors: list[str]) -> None:
    for relative in STALE_REFERENCE_FILES:
        path = ROOT / relative
        if not path.is_file():
            continue
        content = path.read_text(encoding="utf-8")
        for token in STALE_REFERENCES:
            if token in content:
                errors.append(f"{relative}: stale reference to {token!r}")


def main() -> int:
    errors: list[str] = []
    files = iter_files()
    text_count = check_text_files(files, errors)
    check_required_paths(errors)
    skill_count = check_skills(errors)
    check_gitignore(errors)
    check_stale_references(errors)

    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        print(f"FAIL: Repository hygiene failed with {len(errors)} error(s)")
        return 1

    print(
        "OK: Repository hygiene passed "
        f"({text_count} text files, {skill_count} skills, LF/UTF-8, no secrets)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
