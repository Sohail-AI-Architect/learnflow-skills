#!/usr/bin/env python3
"""Verify FastAPI Dapr agent generation (MCP Code Execution Pattern)."""

from __future__ import annotations

import os
import sys


REQUIRED_FILES = [
    "main.py",
    "requirements.txt",
    "Dockerfile",
    "deployment.yaml",
    "README.md",
]


def main() -> int:
    target_dir = sys.argv[1] if len(sys.argv) > 1 else "./generated-agent"
    missing = [
        file_name
        for file_name in REQUIRED_FILES
        if not os.path.isfile(os.path.join(target_dir, file_name))
    ]

    if missing:
        print(
            f"FAIL: Generation failed: missing {len(missing)} files: "
            f"{', '.join(missing)}"
        )
        return 1

    print("OK: FastAPI Dapr agent generated successfully")
    return 0


if __name__ == "__main__":
    sys.exit(main())
