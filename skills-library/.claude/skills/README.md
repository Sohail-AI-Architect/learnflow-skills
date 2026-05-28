# Skills Library

This directory contains reusable, cross-compatible skills for AI agents.
Each skill follows the **MCP Code Execution Pattern**, using local scripts to perform heavy lifting
while returning minimal output to the agent, preserving context tokens for higher-level reasoning.

## Available Skills

| Skill | Description |
|-------|-------------|
| `kafka-k8s-setup` | Deploy Apache Kafka on Kubernetes via Helm |
| `postgres-k8s-setup` | Deploy PostgreSQL on Kubernetes via Helm |
| `fastapi-dapr-agent` | Generate a FastAPI microservice with Dapr sidecar integration |
| `nextjs-k8s-deploy` | Deploy a Next.js application to Kubernetes |
| `docusaurus-deploy` | Deploy a Docusaurus documentation site to Kubernetes |

## MCP Code Execution Pattern

Each skill consists of:
- **SKILL.md**: Instructions for the agent on when and how to use the skill
- **scripts/**: Executable scripts that perform the actual work
  - `generate.sh` or `deploy.sh`: Creates or deploys resources
  - `verify.py`: Verifies the deployment or generation was successful

Scripts return minimal output (e.g., "✓ Success" or "✗ Failure: details") to save context tokens.
