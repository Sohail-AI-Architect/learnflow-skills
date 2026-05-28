#!/usr/bin/env python3
"""Verify FastAPI Dapr agent generation - MCP Code Execution Pattern."""

import os
import sys

REQUIRED_FILES = [
    "main.py",
    "requirements.txt",
    "Dockerfile",
    "deployment.yaml",
]


def main():
    output_dir = sys.argv[1] if len(sys.argv) > 1 else "./generated-agent"

    missing = []
    for f in REQUIRED_FILES:
        if not os.path.exists(os.path.join(output_dir, f)):
            missing.append(f)

    if missing:
        print(f"✗ Generation failed: missing {len(missing)} files: {', '.join(missing)}")
        sys.exit(1)
    else:
        print("✓ FastAPI Dapr agent generated successfully")
        sys.exit(0)


if __name__ == "__main__":
    main()
