#!/usr/bin/env python3
"""Verify a PostgreSQL deployment in Kubernetes (MCP Code Execution Pattern)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from typing import Any


DEFAULT_NAMESPACE = "postgres"


def count_ready_pods(pods: list[dict[str, Any]]) -> tuple[int, int]:
    """Return (ready, total) for pods that are Running with all containers ready."""
    ready = 0
    for pod in pods:
        status = pod.get("status") or {}
        container_statuses = status.get("containerStatuses") or []
        if (
            status.get("phase") == "Running"
            and container_statuses
            and all(container.get("ready", False) for container in container_statuses)
        ):
            ready += 1
    return ready, len(pods)


def main() -> int:
    namespace = os.getenv("LEARNFLOW_VERIFY_NAMESPACE", DEFAULT_NAMESPACE)
    try:
        result = subprocess.run(
            ["kubectl", "get", "pods", "-n", namespace, "-o", "json"],
            capture_output=True,
            text=True,
            check=True,
        )
        pods = json.loads(result.stdout).get("items", [])
        ready, total = count_ready_pods(pods)

        if total > 0 and ready == total:
            print("OK: PostgreSQL deployed successfully")
            return 0

        print(f"FAIL: Deployment failed: {ready}/{total} pods running")
        return 1
    except FileNotFoundError:
        print("FAIL: Verification error: kubectl not found")
        return 1
    except subprocess.CalledProcessError as exc:
        print(f"FAIL: Verification error: kubectl exited with code {exc.returncode}")
        return 1
    except (ValueError, TypeError, AttributeError):
        print("FAIL: Verification error: invalid kubectl JSON output")
        return 1
    except Exception as exc:  # noqa: BLE001 - CLI boundary must return a clean failure
        print(f"FAIL: Verification error: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
