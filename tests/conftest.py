"""Shared pytest helpers for skill script and example agent tests."""

from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = REPO_ROOT / ".claude" / "skills"
PLATFORM_DIR = REPO_ROOT / "examples" / "learnflow-platform"


def load_module_from_path(path: Path, module_name: str) -> Any:
    """Load a Python module from an arbitrary path under a unique name."""
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def to_posix(path: Path) -> str:
    """Return a path string that both Git Bash and POSIX shells understand."""
    return path.resolve().as_posix()


def find_bash() -> str | None:
    executable = shutil.which("bash")
    if executable:
        return executable
    if os.name == "nt":
        candidates = [
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Git" / "bin" / "bash.exe",
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Git" / "usr" / "bin" / "bash.exe",
            Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Git" / "bin" / "bash.exe",
        ]
        for candidate in candidates:
            if candidate.is_file():
                return str(candidate)
    return None


@pytest.fixture
def bash() -> str:
    executable = find_bash()
    if executable is None:
        pytest.skip("bash is required for skill shell script tests")
    return executable


def run_bash(
    bash: str,
    args: list[str],
    cwd: Path,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    merged = os.environ.copy()
    for name in (
        "POSTGRES_PASSWORD",
        "POSTGRES_USER",
        "POSTGRES_DB",
        "POSTGRES_CHART_VERSION",
        "KAFKA_REPLICAS",
        "KAFKA_CHART_VERSION",
    ):
        merged.pop(name, None)
    if env:
        merged.update(env)
    return subprocess.run(
        [bash, *args],
        cwd=cwd,
        env=merged,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def run_deploy_with_stubs(
    bash: str,
    script: Path,
    cwd: Path,
    args: list[str] | None = None,
    env: dict[str, str] | None = None,
    helm_fails: bool = False,
) -> subprocess.CompletedProcess[str]:
    """Run a deploy script with shell-function stubs for helm and kubectl.

    The stubs log their arguments to ``calls.log`` in ``cwd``. This avoids any
    real cluster, Helm repository, or network access.
    """
    relative_script = os.path.relpath(script, cwd).replace(os.sep, "/")
    wrapper = r'''
set -euo pipefail
helm() {
  if [[ "${1:-}" == "repo" && ( "${2:-}" == "add" || "${2:-}" == "update" ) ]]; then
    return 0
  fi
  if [[ "${HELM_FAIL:-0}" == "1" ]]; then
    return 1
  fi
  printf 'helm' >> calls.log
  printf ' %s' "$@" >> calls.log
  printf '\n' >> calls.log
  return 0
}
kubectl() {
  printf 'kubectl' >> calls.log
  printf ' %s' "$@" >> calls.log
  printf '\n' >> calls.log
  return 0
}
export -f helm kubectl
bash "$1" "${@:2}"
'''
    merged = os.environ.copy()
    for name in (
        "POSTGRES_PASSWORD",
        "POSTGRES_USER",
        "POSTGRES_DB",
        "POSTGRES_CHART_VERSION",
        "KAFKA_REPLICAS",
        "KAFKA_CHART_VERSION",
    ):
        merged.pop(name, None)
    merged["HELM_FAIL"] = "1" if helm_fails else "0"
    if env:
        merged.update(env)
    return subprocess.run(
        [bash, "-c", wrapper, "bash", relative_script, *(args or [])],
        cwd=cwd,
        env=merged,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
