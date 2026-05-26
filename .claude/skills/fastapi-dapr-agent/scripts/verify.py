#!/usr/bin/env python3
import os
import sys

def main():
    target_dir = sys.argv[1] if len(sys.argv) > 1 else "./fastapi-dapr-agent"

    required_files = [
        "app/main.py",
        "requirements.txt",
        "Dockerfile",
        "k8s/deployment.yaml",
        "README.md"
    ]

    missing_files = []
    for file_path in required_files:
        full_path = os.path.join(target_dir, file_path)
        if not os.path.exists(full_path):
            missing_files.append(file_path)

    if not missing_files:
        print("✓ FastAPI Dapr agent generated successfully")
    else:
        print(f"✗ Generation failed: missing {len(missing_files)} files ({', '.join(missing_files)})")

if __name__ == "__main__":
    main()
