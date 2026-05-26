---
name: fastapi-dapr-agent
description: Generate a FastAPI microservice with Dapr sidecar integration
allowed-tools: Bash, Python
---

## When to Use

Use this skill when you need to scaffold a FastAPI microservice that integrates with Dapr for service-to-service communication, pub/sub, state management, and other distributed application patterns.

## How to Use

1. The skill will generate a complete FastAPI application structure with:
   - FastAPI app with health endpoints
   - Dapr integration for pub/sub and service invocation
   - Docker configuration
   - Kubernetes deployment manifests with Dapr annotations
2. Run the generation script to create the project structure.
3. Run the verification script to validate the generated files.

## Scripts

- `scripts/generate.sh`: Generates the FastAPI + Dapr project structure.
- `scripts/verify.py`: Verifies that all required files were created successfully.

## Expected Output

The verification script will print a minimal success or failure message:
- Success: "✓ FastAPI Dapr agent generated successfully"
- Failure: "✗ Generation failed: missing X files"

## Notes

- Generated service includes Dapr annotations for Kubernetes deployment.
- Default app-id is `fastapi-agent` (customizable in the script).
- Includes examples for pub/sub and service invocation patterns.
