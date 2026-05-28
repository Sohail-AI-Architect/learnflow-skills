#!/usr/bin/env python3
"""Verify Docusaurus deployment - MCP Code Execution Pattern."""

import subprocess
import sys

NAMESPACE = "docs"


def main():
    try:
        result = subprocess.run(
            ["kubectl", "get", "pods", "-n", NAMESPACE, "-o", "json"],
            capture_output=True, text=True, check=True
        )
        import json
        pods = json.loads(result.stdout)["items"]
        total = len(pods)
        running = sum(
            1 for p in pods
            if p["status"]["phase"] == "Running"
            and all(
                cs["ready"]
                for cs in p["status"].get("containerStatuses", [])
            )
        )

        if running == total and total > 0:
            print("✓ Docusaurus docs deployed")
            sys.exit(0)
        else:
            print(f"✗ Docs deployment failed: {running}/{total} pods running")
            sys.exit(1)

    except Exception as e:
        print(f"✗ Verification error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
